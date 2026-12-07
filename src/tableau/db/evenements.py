"""Signalement en direct des modifications d'un autre utilisateur, comme le mode multi-utilisateur
d'EPLAN (objets modifiés ou réservés par un autre signalés, vue actualisée).

**D'où viennent les événements.** Le journal (`tableau.db.journal`, `before_flush`) passe ici chaque
entrée qu'il écrit, avec son objet : on en tire le projet, la page et les appareils touchés. Les
verrous pris ou rendus (table `verrou`, hors journal) sont notés au même moment. Rien ne part avant
le **commit** : une écriture refusée (droit, verrou, vérification en ligne) ou annulée (simulation)
ne signale rien. Un commit donne un événement par projet touché :

    {"type": "modification", "projet": id, "auteur": "pj", "client": id d'onglet | null,
     "pages": [ids], "appareils": [ids], "objets": [{"entite", "id", "action"}], "nombre": n,
     "tronque": bool, "horodatage": iso}
    {"type": "verrou", "projet": id, "portee": "page", "cible": id, "detenteur": "pj" | null,
     "action": "pris" | "rendu", "auteur": "pj", "client": …}
    {"type": "profil", "projet": id, "profil": id, "auteur": "dr", "client": …}

Le dernier vient d'une écriture de la **bibliothèque d'un profil** (profil rechargé à côté, `tableau profil charger`) :
chaque projet de ce profil le reçoit, pour que l'éditeur ouvert relise les macros (état « périmée » des macros
insérées) sans attendre un rechargement de la page.

**Diffusion.** `DIFFUSEUR` est une file en mémoire du processus : chaque abonné (flux
`GET /projets/{id}/evenements` de l'API, Server-Sent Events) reçoit les événements de son projet.
L'API tourne en **un seul processus** (`tableau api` lance un seul worker uvicorn) : c'est suffisant.

**Plusieurs processus (PostgreSQL).** Au commit, chaque événement part aussi en `NOTIFY` sur le canal
`tableau_evenements` : NOTIFY est transactionnel (envoyé seulement si le commit réussit) et ne demande
rien de plus que le pilote déjà utilisé. Un processus d'API qui a des abonnés écoute ce canal
(`LISTEN`, fil `Ecouteur`) et relaie ce qui vient des autres processus : les écritures de la ligne
de commande, ou d'une seconde instance de l'API, sont donc signalées aussi. Charge utile limitée
(8000 octets dans PostgreSQL) : au-delà de `MAX_OBJETS` objets, la liste est tronquée (`tronque`),
le client recharge tout.

**Plusieurs processus (SQLite).** SQLite n'a pas de NOTIFY : chaque commit inscrit ses événements dans
la table `evenement` (`tableau.db.modeles.Evenement`), dans sa transaction (rien si elle échoue), avec
la même charge utile. Un processus d'API qui a des abonnés relève cette file (fil `Releveur`, toutes
les `INTERVALLE` secondes, une requête sur l'index de la clé) et relaie ce qui vient des autres
processus : une commande `tableau` lancée à côté de l'API est donc signalée aussi. La file se purge au
fil des commits (`RETENTION`).
"""

from __future__ import annotations

import asyncio
import json
import logging
import threading
import time
import uuid
from collections.abc import Iterable
from datetime import timedelta
from typing import Any

from sqlalchemy import delete, event, insert, inspect, select, text
from sqlalchemy.orm import Session

from tableau.db.base import maintenant
from tableau.db.modeles import Evenement, Verrou

EN_ATTENTE = "evenements_en_attente"
CANAL = "tableau_evenements"
MAX_OBJETS = 40
INTERVALLE = 1.0
"""Secondes entre deux relevés de la file `evenement` (SQLite)."""
ARRET_SANS_ABONNE = 30.0
"""Secondes sans abonné après lesquelles le relevé de la file (SQLite) s'arrête."""
RETENTION = timedelta(minutes=10)
"""Âge au-delà duquel un événement de la file (SQLite) est purgé."""
PROCESSUS = uuid.uuid4().hex
"""Identité de ce processus : un `NOTIFY` venu de lui-même n'est pas relayé une seconde fois."""

journal = logging.getLogger("tableau.evenements")


# --- collecte (pendant la transaction) ------------------------------------------------------


class _Attente:
    def __init__(self) -> None:
        self.projets: dict[str, dict[str, Any]] = {}
        self.verrous: list[dict[str, Any]] = []
        self.profils: set[str] = set()

    def projet(self, pid: str) -> dict[str, Any]:
        return self.projets.setdefault(pid, {"pages": set(), "appareils": set(), "objets": [], "nombre": 0})

    def __bool__(self) -> bool:
        return bool(self.projets or self.verrous or self.profils)


def _attente(session: Session) -> _Attente:
    a = session.info.get(EN_ATTENTE)
    if a is None:
        a = session.info[EN_ATTENTE] = _Attente()
    return a


def _situer(session: Session, obj) -> tuple[uuid.UUID | None, uuid.UUID | None, set[uuid.UUID]]:
    """(projet, page, appareils) d'une entité écrite."""
    from tableau.db.projets import Appareil
    from tableau.db.schemas import Page
    from tableau.db.verrous import appareils_de, cibles_de

    with session.no_autoflush:
        cibles = dict(cibles_de(obj))
        projet, page = cibles.get("projet"), cibles.get("page")
        if isinstance(obj, Page):
            page = obj.id
        elif page is None:  # objet neuf rattaché par sa relation : page_id pas encore posé
            for nom in ("page", "boite", "rail"):
                parent = getattr(obj, nom, None)
                if isinstance(parent, Page):
                    page = parent.id
                elif parent is not None and (page := getattr(parent, "page_id", None)) is None \
                        and isinstance(getattr(parent, "page", None), Page):
                    page = parent.page.id
                if page is not None:
                    break
        if page is not None and projet is None and (pg := session.get(Page, page)) is not None:
            projet = pg.projet_id
        appareils = appareils_de(session, obj)
        if projet is None:  # objet de projet hors page et hors appareil (repère de structure…) : son projet_id
            from tableau.db.projets import Projet

            pid = getattr(obj, "projet_id", None)
            parent = getattr(obj, "projet", None)  # objet neuf : projet_id pas encore posé
            projet = pid if isinstance(pid, uuid.UUID) else parent.id if isinstance(parent, Projet) else None
        if projet is None:
            for aid in appareils:
                if (ap := session.get(Appareil, aid)) is not None:
                    projet = ap.projet_id
                    break
    return projet, page, appareils


def noter(session: Session, paires: Iterable) -> None:
    """Appelé par le journal : (objet, entrée de journal) de chaque écriture de ce flush."""
    attente = None
    for obj, entree in paires:
        projet, page, appareils = _situer(session, obj)
        if projet is None:
            continue  # bibliothèque, standard, utilisateurs : hors d'un projet
        attente = attente or _attente(session)
        p = attente.projet(str(projet))
        if page is not None:
            p["pages"].add(str(page))
        p["appareils"].update(str(a) for a in appareils)
        p["nombre"] += 1
        if len(p["objets"]) < MAX_OBJETS:
            p["objets"].append({"entite": entree.entite, "id": entree.entite_id, "action": entree.action})


@event.listens_for(Session, "before_flush")
def _noter_verrous(session: Session, _contexte, _instances) -> None:
    """Verrous pris, repris par un autre ou rendus (une simple prolongation ne se signale pas) ; profils dont la
    bibliothèque change (macros, symboles, articles…)."""
    for o in (*session.new, *session.dirty, *session.deleted):
        if type(o).__module__ == "tableau.db.bibliotheque" and hasattr(o, "profil_id"):
            pid = o.profil_id or getattr(getattr(o, "profil", None), "id", None)
            if pid is not None:
                _attente(session).profils.add(str(pid))
    for v, action in [*((o, "pris") for o in session.new), *((o, "pris") for o in session.dirty),
                      *((o, "rendu") for o in session.deleted)]:
        if not isinstance(v, Verrou):
            continue
        if action == "pris" and v not in session.new and not inspect(v).attrs.detenteur.history.has_changes():
            continue
        _attente(session).verrous.append({
            "type": "verrou", "projet": str(v.projet_id), "portee": v.portee, "cible": str(v.cible_id),
            "detenteur": v.detenteur if action == "pris" else None, "action": action,
        })


def _evenements(session: Session, attente: _Attente) -> list[dict[str, Any]]:
    auteur, client = session.info.get("acteur"), session.info.get("client")
    t = maintenant().isoformat()
    sortie = [{"type": "modification", "projet": pid, "auteur": auteur, "client": client,
               "pages": sorted(p["pages"]), "appareils": sorted(p["appareils"]), "objets": p["objets"],
               "nombre": p["nombre"], "tronque": p["nombre"] > len(p["objets"]), "horodatage": t}
              for pid, p in attente.projets.items()]
    sortie += [v | {"auteur": auteur, "client": client, "horodatage": t} for v in attente.verrous]
    if attente.profils:
        from tableau.db.projets import Projet

        with session.no_autoflush:
            lignes = session.execute(select(Projet.id, Projet.profil_id).where(
                Projet.profil_id.in_([uuid.UUID(p) for p in attente.profils]))).all()
        sortie += [{"type": "profil", "projet": str(pid), "profil": str(prof), "auteur": auteur, "client": client,
                    "horodatage": t} for pid, prof in lignes]
    return sortie


def _charge_utile(ev: dict[str, Any]) -> str:
    """JSON du NOTIFY, sous la limite de PostgreSQL (8000 octets) : on ôte d'abord le détail."""
    ev = ev | {"origine": PROCESSUS}
    texte = json.dumps(ev, separators=(",", ":"))
    if len(texte.encode()) > 7500:
        ev |= {"objets": [], "appareils": [], "pages": ev.get("pages", [])[:50], "tronque": True}
        texte = json.dumps(ev, separators=(",", ":"))
    return texte


@event.listens_for(Session, "before_commit")
def _avant_commit(session: Session) -> None:
    """Dans la transaction même (envoyé seulement si elle réussit) : NOTIFY avec PostgreSQL, file `evenement`
    avec SQLite. Au commit de la transaction racine seulement, pas d'un point de sauvegarde (`begin_nested`)."""
    if session.in_nested_transaction():  # point de sauvegarde : seule la transaction racine compte
        return
    if session.new or session.dirty or session.deleted:
        session.flush()
    attente = session.info.get(EN_ATTENTE)
    if not attente:
        return
    dialecte = session.get_bind().dialect.name
    if dialecte not in ("postgresql", "sqlite"):
        return
    evs = _evenements(session, attente)
    session.info[EN_ATTENTE + ".prets"] = evs
    if not evs:  # profil sans projet : rien à signaler
        return
    if dialecte == "postgresql":
        for ev in evs:
            session.execute(text("SELECT pg_notify(:canal, :charge)"), {"canal": CANAL, "charge": _charge_utile(ev)})
        return
    t = maintenant()
    session.execute(delete(Evenement).where(Evenement.horodatage < t - RETENTION)
                    .execution_options(synchronize_session=False))
    session.execute(insert(Evenement), [{"horodatage": t, "origine": PROCESSUS, "charge": _charge_utile(ev)} for ev in evs])


@event.listens_for(Session, "after_commit")
def _apres_commit(session: Session) -> None:
    if session.in_nested_transaction():  # point de sauvegarde : seule la transaction racine compte
        return
    attente = session.info.pop(EN_ATTENTE, None)
    prets = session.info.pop(EN_ATTENTE + ".prets", None)
    if not attente:
        return
    for ev in prets if prets is not None else _evenements(session, attente):
        DIFFUSEUR.publier(ev)


@event.listens_for(Session, "after_rollback")
def _apres_annulation(session: Session) -> None:
    if session.in_nested_transaction():  # point de sauvegarde : seule la transaction racine compte
        return
    session.info.pop(EN_ATTENTE, None)
    session.info.pop(EN_ATTENTE + ".prets", None)


# --- diffusion (dans le processus) ----------------------------------------------------------


class Abonnement:
    """File d'un abonné (un flux SSE), vidée dans sa boucle asyncio. Une file pleine (client trop
    lent) jette la suite et lève `deborde` : le client recharge alors tout."""

    TAILLE = 500

    def __init__(self, diffuseur: Diffuseur, projet: str, boucle: asyncio.AbstractEventLoop) -> None:
        self.diffuseur, self.projet, self.boucle = diffuseur, projet, boucle
        self.file: asyncio.Queue[dict[str, Any]] = asyncio.Queue()
        self.deborde = False

    def _mettre(self, ev: dict[str, Any]) -> None:
        if self.file.qsize() >= self.TAILLE:
            self.deborde = True
        else:
            self.file.put_nowait(ev)

    def deposer(self, ev: dict[str, Any]) -> None:
        """Appelable de n'importe quel fil (les écritures de l'API tournent dans des fils)."""
        try:
            self.boucle.call_soon_threadsafe(self._mettre, ev)
        except RuntimeError:  # boucle fermée : l'abonné est parti
            self.fermer()

    async def suivant(self, attente: float) -> dict[str, Any] | None:
        try:
            return await asyncio.wait_for(self.file.get(), attente)
        except TimeoutError:
            return None

    def fermer(self) -> None:
        self.diffuseur.retirer(self)


ARRET = "_arret"  # fin des flux à l'arrêt du serveur (`Diffuseur.arreter`)


class Diffuseur:
    def __init__(self) -> None:
        self._abonnes: set[Abonnement] = set()
        self._verrou = threading.Lock()

    def abonner(self, projet: str, boucle: asyncio.AbstractEventLoop | None = None) -> Abonnement:
        a = Abonnement(self, str(projet), boucle or asyncio.get_running_loop())
        with self._verrou:
            self._abonnes.add(a)
        return a

    def retirer(self, a: Abonnement) -> None:
        with self._verrou:
            self._abonnes.discard(a)

    def abonnes(self, projet: str | None = None) -> int:
        with self._verrou:
            return sum(1 for a in self._abonnes if projet is None or a.projet == str(projet))

    def arreter(self) -> None:
        """Arrêt du serveur : chaque flux en direct se termine (événement interne `ARRET`, jamais envoyé). Sans cela,
        Python 3.12+ attend la fin des connexions et le serveur ne s'arrêtait pas tant qu'un éditeur était ouvert,
        même au second Ctrl+C. L'éditeur se reconnecte seul quand le serveur revient."""
        with self._verrou:
            cibles = list(self._abonnes)
        for a in cibles:
            a.deposer({"type": ARRET})

    def publier(self, ev: dict[str, Any]) -> None:
        with self._verrou:
            cibles = [a for a in self._abonnes if a.projet == ev.get("projet")]
        for a in cibles:
            a.deposer(ev)


DIFFUSEUR = Diffuseur()


# --- PostgreSQL : écoute des autres processus ----------------------------------------------


class Ecouteur(threading.Thread):
    """`LISTEN tableau_evenements` sur une connexion dédiée ; relaie au `DIFFUSEUR` ce qui vient
    d'un autre processus. Se reconnecte après une coupure."""

    def __init__(self, url) -> None:
        super().__init__(name="tableau-ecouteur", daemon=True)
        self.conninfo = url.set(drivername="postgresql").render_as_string(hide_password=False)
        self.arret = threading.Event()
        self.pret = threading.Event()

    def run(self) -> None:
        import psycopg

        while not self.arret.is_set():
            try:
                with psycopg.connect(self.conninfo, autocommit=True) as cx:
                    cx.execute(f"LISTEN {CANAL}")
                    self.pret.set()
                    while not self.arret.is_set():
                        for n in cx.notifies(timeout=1.0):
                            relayer(n.payload)
            except Exception as exc:  # coupure réseau, base redémarrée : on réessaie
                journal.warning("écoute des événements interrompue : %s", exc)
                self.pret.clear()
                self.arret.wait(2.0)


def relayer(charge: str) -> bool:
    """Relaie un NOTIFY reçu (faux s'il vient de ce processus ou s'il est illisible)."""
    try:
        ev = json.loads(charge)
    except ValueError:
        return False
    if not isinstance(ev, dict) or ev.pop("origine", None) == PROCESSUS:
        return False
    DIFFUSEUR.publier(ev)
    return True


# --- SQLite : relevé de la file des autres processus ------------------------------------------


class Releveur(threading.Thread):
    """Relève la file `evenement` (SQLite) toutes les `INTERVALLE` secondes et relaie au `DIFFUSEUR` ce qui
    vient d'un autre processus. Part du dernier événement présent au démarrage (le passé n'est pas rejoué)."""

    def __init__(self, moteur) -> None:
        super().__init__(name="tableau-releveur", daemon=True)
        self.moteur = moteur
        self.arret = threading.Event()
        self.pret = threading.Event()
        self.dernier: int | None = None
        self.demande = time.monotonic()
        """Dernière demande d'écoute (`ecouter`) : le relevé ne s'arrête pas juste avant un abonnement."""

    def relever(self) -> int:
        """Un relevé : relaie les nouveaux événements, renvoie leur nombre (ceux de ce processus compris)."""
        with self.moteur.connect() as cx:
            if self.dernier is None:
                self.dernier = cx.execute(select(Evenement.id).order_by(Evenement.id.desc()).limit(1)).scalar() or 0
                return 0
            lignes = cx.execute(select(Evenement.id, Evenement.charge).where(Evenement.id > self.dernier)
                                .order_by(Evenement.id).limit(500)).all()
        for ident, charge in lignes:
            self.dernier = ident
            relayer(charge)
        return len(lignes)

    def run(self) -> None:
        while not self.arret.is_set():
            try:
                self.relever()
                self.pret.set()
            except Exception as exc:  # base verrouillée un instant, fichier déplacé : on réessaie
                journal.warning("relevé des événements interrompu : %s", exc)
            if not DIFFUSEUR.abonnes() and time.monotonic() - self.demande > ARRET_SANS_ABONNE:
                return  # plus personne à prévenir : `ecouter` relancera le relevé au prochain abonné
            self.arret.wait(INTERVALLE)


_ecouteurs: dict[str, Ecouteur | Releveur] = {}
_ecouteurs_verrou = threading.Lock()


def ecouter(moteur) -> Ecouteur | Releveur | None:
    """Démarre (une fois par base) l'écoute des autres processus : `LISTEN` avec PostgreSQL, relevé de la file
    `evenement` avec SQLite (sauf base en mémoire, propre à un processus)."""
    dialecte = moteur.dialect.name
    if dialecte not in ("postgresql", "sqlite") or (dialecte == "sqlite" and moteur.url.database in (None, "", ":memory:")):
        return None
    cle = moteur.url.render_as_string(hide_password=True)
    with _ecouteurs_verrou:
        e = _ecouteurs.get(cle)
        if isinstance(e, Releveur):
            e.demande = time.monotonic()
        if e is None or not e.is_alive():
            e = _ecouteurs[cle] = Ecouteur(moteur.url) if dialecte == "postgresql" else Releveur(moteur)
            if isinstance(e, Releveur):
                try:
                    e.relever()  # point de départ pris tout de suite : rien de ce qui suit n'est perdu
                except Exception as exc:
                    journal.warning("relevé des événements impossible : %s", exc)
            e.start()
    return e


# --- lecture filtrée par structure ------------------------------------------------------------


def filtrer_evenement(session: Session, e: dict[str, Any]) -> dict[str, Any] | None:
    """Événement tel que le lecteur d'une session filtrée (`tableau.db.acces.restreindre_lecture`) peut le voir :
    pages, appareils et objets illisibles retirés, compte refait sur ce qui reste ; `None` si rien ne reste (une
    modification de la seule partie cachée ne se signale pas), ou pour le verrou d'une cible cachée."""
    from tableau.db.acces import ErreurDroit
    from tableau.db.projets import Appareil
    from tableau.db.schemas import Page

    def visible(modele, ident) -> bool:
        try:
            return session.get(modele, uuid.UUID(str(ident))) is not None
        except (ValueError, ErreurDroit):
            return False

    if e.get("type") == "verrou":
        modele = {"page": Page, "appareil": Appareil}.get(e.get("portee"))
        return e if modele is None or visible(modele, e.get("cible")) else None
    if e.get("type") != "modification":
        return e
    pages = [p for p in e.get("pages", []) if visible(Page, p)]
    appareils = [a for a in e.get("appareils", []) if visible(Appareil, a)]
    if not pages and not appareils:
        return None
    gardes = {*pages, *appareils}
    objets = [o for o in e.get("objets", []) if o.get("id") in gardes]
    return e | {"pages": pages, "appareils": appareils, "objets": objets,
                "nombre": len(objets) if not e.get("tronque") else max(len(objets), 1), "tronque": bool(e.get("tronque"))}


__all__ = ["CANAL", "DIFFUSEUR", "Abonnement", "Diffuseur", "Ecouteur", "PROCESSUS", "Releveur", "ecouter", "filtrer_evenement", "noter", "relayer"]
