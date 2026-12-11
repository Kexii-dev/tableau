"""Gestion des utilisateurs, des rôles et des droits (modèle §9), comme celle d'EPLAN.

Trois idées, reprises d'EPLAN :

1. **Un utilisateur, des rôles, des droits.** Un rôle est un ensemble de codes du catalogue
   `tableau.droits` ; un utilisateur réunit les droits de ses rôles.
2. **La gestion des droits s'active.** Tant qu'aucun utilisateur actif ne porte le droit
   `administration`, elle est inactive et tout acteur libre écrit comme avant (reprise des bases
   existantes, dont les acteurs déjà inscrits au journal). Dès qu'un administrateur existe, un
   acteur inconnu ou désactivé **ne peut plus écrire** : c'est le choix d'EPLAN, qui refuse un
   utilisateur non déclaré plutôt que de lui ouvrir un compte au vol.
3. **Un seul point d'application.** Le journal (`before_flush`) interroge `verifier_ecriture`
   pour chaque entité écrite : aucune opération ne peut oublier de vérifier un droit. Les actions
   sensibles (figer, viser, supprimer, publier) ajoutent par-dessus un appel explicite à
   `verifier_droit`.

L'acteur est passé au lancement (`--acteur`) en ligne de commande et dans l'API sans
authentification ; avec `tableau api --authentification mot_de_passe`, c'est l'utilisateur connecté
de chaque requête (`tableau.db.connexions`, `tableau.api_connexion`).

**Portée d'une affectation.** Un rôle se donne pour tout, pour un **projet**, ou pour un **repère de
structure** d'un projet (`=A1`, `=A1+S01` : la structure et ses niveaux inférieurs, `=A1.2` compris).
À l'écriture, le journal résout la portée de chaque objet écrit (`portee_de`) : son projet, et les
structures qui le situent — celle de la page où il est posé, celles des appareils dont il dépend, la
sienne pour une page, un appareil ou un repère de structure (avant et après un déplacement). Le droit
est accordé si un rôle pour tout le porte, ou un rôle du projet, ou, pour **chacune** de ces structures,
un rôle limité à une structure qui la couvre. Un objet du projet sans structure (le projet lui-même, une
révision, un rapport) demande un rôle du projet entier. Les droits hors projet (`administration`,
bibliothèque, standard) ne se donnent que pour tout (`DROITS_GLOBAUX`).

En lecture (API, commandes de lecture de la CLI), un utilisateur connu sans `projet.lire` pour tout ne voit
que les projets où un rôle le lui donne, et dans un projet qu'il ne lit que par des rôles limités à des
structures, la seule partie lisible (`restreindre_lecture`, `VueLecture` : voir « lecture filtrée » plus bas).
Les affectations d'avant la migration 0034 n'ont pas de portée : elles valent pour tout.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterable
from dataclasses import dataclass, field

from sqlalchemy import and_, event, inspect, not_, or_, select
from sqlalchemy.orm import Session, with_loader_criteria

from tableau.constats import msg
from tableau.db.depot import ErreurDepot
from tableau.db.modeles import AffectationRole, Role, Utilisateur
from tableau.droits import CATALOGUE, DROITS_GLOBAUX, ROLES_PAR_DEFAUT, TOUS, droit_pour_table, inconnus


class ErreurDroit(ErreurDepot):
    """Action refusée faute de droit (c'est une erreur de dépôt : refus propre partout)."""


class ErreurDernierAdministrateur(ErreurDroit):
    """L'écriture retirerait le dernier administrateur actif : la gestion des droits se désactiverait en silence et
    chaque compte recevrait tous les droits. Refusée (409 côté API), quel que soit le chemin."""


@dataclass(frozen=True, slots=True)
class Portee:
    """Droits d'un rôle affecté pour un projet (`structure` vide) ou pour une structure de ce projet."""

    droits: frozenset[str]
    projet_id: uuid.UUID
    projet: str
    """Code du projet (messages)."""
    structure: str | None = None
    filtre: dict[str, str] | None = None
    """`=A1+S01` → {"=": "A1", "+": "S01"} (`depot_projets.lire_structure`)."""

    @property
    def texte(self) -> str:
        return f"{self.projet} {self.structure}" if self.structure else self.projet


@dataclass(frozen=True, slots=True)
class Acces:
    """Ce que l'acteur d'une session a le droit de faire : `droits` pour tout, `portees` pour un projet ou
    une structure."""

    acteur: str
    gestion_active: bool
    utilisateur: Utilisateur | None
    droits: frozenset[str]
    portees: tuple[Portee, ...] = field(default=())

    def a(self, droit: str) -> bool:
        """Droit accordé **pour tout**."""
        return droit in self.droits

    def a_quelque_part(self, droit: str) -> bool:
        return self.a(droit) or any(droit in p.droits for p in self.portees)

    def droits_projet(self, projet_id: uuid.UUID | None) -> frozenset[str]:
        """Droits pour tout et ceux d'un rôle du projet ou d'une de ses structures (l'éditeur s'y règle ;
        le serveur vérifie chaque écriture objet par objet)."""
        return self.droits.union(*(p.droits - DROITS_GLOBAUX for p in self.portees if p.projet_id == projet_id))

    def peut(self, session: Session, droit: str, objet, anciennes: Iterable[dict[str, str]] = ()) -> bool:
        """Droit accordé pour cet objet : pour tout, pour son projet, ou pour chacune de ses structures
        (`anciennes` : structures d'avant un déplacement, notées au premier flush)."""
        if self.a(droit):
            return True
        if droit in DROITS_GLOBAUX or not any(droit in p.droits for p in self.portees):
            return False
        projet_id, structures = portee_de(session, objet)
        structures = [*structures, *anciennes]
        if projet_id is None:
            return False
        candidates = [p for p in self.portees if droit in p.droits and p.projet_id == projet_id]
        if any(p.filtre is None for p in candidates):
            return True
        return bool(candidates and structures) and all(
            any(couvre(p.filtre, s) for p in candidates) for s in structures)

    def projets_lisibles(self) -> set[uuid.UUID] | None:
        """`None` : tous les projets ; sinon ceux où un rôle donne `projet.lire`."""
        if self.a("projet.lire"):
            return None
        return {p.projet_id for p in self.portees if "projet.lire" in p.droits}

    @property
    def initiales(self) -> str | None:
        return self.utilisateur.initiales if self.utilisateur else None


def _affectations_en_base(session: Session, utilisateur_id: uuid.UUID | None = None):
    """Affectations **écrites en base** (dans la transaction) : (utilisateur, actif, projet, code du projet,
    structure, droits du rôle). Les droits ne se lisent jamais dans l'état non écrit de la session : un
    utilisateur qui s'affecte un rôle, ou élargit le sien, dans l'écriture même qu'on vérifie, ne s'accorde
    rien (le flush vérifié n'est pas encore en base)."""
    from tableau.db.projets import Projet

    ta, tr, tu, tp = AffectationRole.__table__, Role.__table__, Utilisateur.__table__, Projet.__table__
    requete = (select(tu.c.id, tu.c.actif, ta.c.projet_id, tp.c.code, ta.c.structure, tr.c.droits)
               .select_from(ta.join(tr, ta.c.role_id == tr.c.id).join(tu, ta.c.utilisateur_id == tu.c.id)
                            .outerjoin(tp, ta.c.projet_id == tp.c.id)))
    if utilisateur_id is not None:
        requete = requete.where(tu.c.id == utilisateur_id)
    return session.connection().execute(requete).all()


def gestion_active(session: Session) -> bool:
    """Vrai dès qu'un utilisateur actif porte le droit `administration` pour tout (en base)."""
    return any(actif and projet_id is None and "administration" in (droits or [])
               for _, actif, projet_id, _, _, droits in _affectations_en_base(session))


def acces(session: Session, acteur: str | None = None) -> Acces:
    """Droits de l'acteur de la session, **calculés une fois** et gardés dans `session.info` :
    ils valent pour toute la session, comme la connexion d'un utilisateur à EPLAN. Déclarer le
    premier administrateur reste donc possible dans une session ouverte avant lui."""
    acteur = acteur or session.info.get("acteur") or ""
    cache = session.info.get("acces")
    if isinstance(cache, Acces) and cache.acteur == acteur:
        return cache
    a = _calculer(session, acteur)
    session.info["acces"] = a
    return a


def _calculer(session: Session, acteur: str) -> Acces:
    from tableau.db.depot_projets import lire_structure

    with session.no_autoflush:  # appelé depuis `before_flush`
        utilisateur = session.scalar(select(Utilisateur).where(Utilisateur.identifiant == acteur))
        active = gestion_active(session)
        if not active:
            return Acces(acteur, False, utilisateur, TOUS)
        tu = Utilisateur.__table__
        ligne = session.connection().execute(select(tu.c.id, tu.c.actif).where(tu.c.identifiant == acteur)).first()
        if utilisateur is None or ligne is None or not ligne.actif:
            return Acces(acteur, True, None, frozenset())
        droits: set[str] = set()
        portees = []
        for _, _, projet_id, code, structure, droits_role in _affectations_en_base(session, ligne.id):
            if projet_id is None:
                droits.update(droits_role or [])
            else:
                portees.append(Portee(frozenset(droits_role or []), projet_id, code, structure,
                                      lire_structure(structure) if structure else None))
    return Acces(acteur, True, utilisateur, frozenset(droits), tuple(portees))


# --- portée d'un objet écrit ------------------------------------------------------------------


def couvre(filtre: dict[str, str], structure: dict[str, str]) -> bool:
    """Vrai si, pour chaque aspect du filtre, la structure a le même code ou un niveau inférieur
    (`=A1` couvre `=A1` et `=A1.2`, pas `=A10`), comme `projets.dans_structure`."""
    return all((c := structure.get(a)) is not None and (c == code or c.startswith(code + "."))
               for a, code in filtre.items())


def _structure(session: Session, objet) -> dict[str, str]:
    """Structure d'une page ou d'un appareil, {aspect: code}, y compris pour un objet neuf dont seule la clé
    étrangère est posée."""
    from tableau.db.projets import COLONNES_ASPECT, RepereStructure

    resultat = {}
    for aspect, colonne in COLONNES_ASPECT.items():
        r = getattr(objet, colonne, None) if hasattr(objet, colonne) else None
        if r is None and (rid := getattr(objet, f"{colonne}_id", None)) is not None:
            r = session.get(RepereStructure, rid)
        if r is not None:
            resultat[aspect] = r.code
    return resultat


def _ancienne_structure(session: Session, objet) -> dict[str, str] | None:
    """Structure d'avant la modification en cours (un déplacement), `None` si elle n'a pas changé."""
    from tableau.db.projets import COLONNES_ASPECT, RepereStructure

    etat = inspect(objet)
    if etat.transient or etat.pending:
        return None
    ancienne, change = dict(_structure(session, objet)), False
    for aspect, colonne in COLONNES_ASPECT.items():
        for nom in (colonne, f"{colonne}_id"):
            if nom not in etat.attrs:
                continue
            h = etat.attrs[nom].history
            if not h.has_changes():
                continue
            change = True
            avant = h.deleted[0] if h.deleted else (h.unchanged[0] if h.unchanged else None)
            if isinstance(avant, uuid.UUID):
                avant = session.get(RepereStructure, avant)
            if avant is None:
                ancienne.pop(aspect, None)
            else:
                ancienne[aspect] = avant.code
            break
    return ancienne if change else None


def portee_de(session: Session, objet) -> tuple[uuid.UUID | None, list[dict[str, str]]]:
    """(projet, structures) d'un objet écrit : son projet (`None` hors projet) et les structures qui le
    situent — la sienne pour une page, un appareil ou un repère de structure, celle de la page où il est
    posé, celles des appareils dont il dépend (avant et après un déplacement)."""
    from tableau.db.projets import Appareil, Projet, RepereStructure
    from tableau.db.schemas import Page
    from tableau.db.verrous import appareils_de, cibles_de

    with session.no_autoflush:
        if isinstance(objet, Projet):
            return objet.id, []
        porteurs: list = []
        projet_id = getattr(objet, "projet_id", None) or getattr(getattr(objet, "projet", None), "id", None)
        if isinstance(objet, RepereStructure):
            structures = [{objet.aspect: objet.code}]
            etat = inspect(objet)
            if not etat.pending and etat.attrs.code.history.deleted:
                structures.append({objet.aspect: etat.attrs.code.history.deleted[0]})
            return projet_id, structures
        if isinstance(objet, (Page, Appareil)):
            porteurs.append(objet)
        page = getattr(objet, "page", None) if hasattr(objet, "page_id") else None
        if page is None and (pid := getattr(objet, "page_id", None)) is not None:
            page = session.get(Page, pid)
        if isinstance(page, Page):
            porteurs.append(page)
            projet_id = projet_id or page.projet_id or getattr(page.projet, "id", None)
        if not isinstance(objet, Page):
            for aid in appareils_de(session, objet):
                if (ap := session.get(Appareil, aid)) is not None and ap is not objet:
                    porteurs.append(ap)
                    projet_id = projet_id or ap.projet_id
        if projet_id is None:
            for portee, ident in cibles_de(objet):
                if portee == "projet":
                    projet_id = ident
                elif portee == "page" and (pg := session.get(Page, ident)) is not None:
                    projet_id = pg.projet_id
                if projet_id is not None:
                    break
        structures = []
        for p in porteurs:
            structures.append(_structure(session, p))
            if (avant := _ancienne_structure(session, p)) is not None:
                structures.append(avant)
        return projet_id, structures


def _lieu(session: Session, objet) -> str:
    """Où se situe un objet refusé, pour le message : page, appareil, repère de structure ou projet."""
    from tableau.db.depot_schemas import nom_page
    from tableau.db.projets import Appareil, Projet, RepereStructure
    from tableau.db.schemas import Page

    with session.no_autoflush:
        if isinstance(objet, Page):
            return nom_page(objet)
        if isinstance(objet, Appareil):
            return objet.repere
        if isinstance(objet, RepereStructure):
            return objet.texte
        if isinstance(objet, Projet):
            return objet.code
        page = getattr(objet, "page", None) if hasattr(objet, "page_id") else None
        if isinstance(page, Page):
            return nom_page(page)
        projet_id, structures = portee_de(session, objet)
        if structures:
            return "".join(f"{a}{c}" for a, c in structures[0].items())
        projet = session.get(Projet, projet_id) if projet_id else None
        return projet.code if projet else objet.__tablename__


def verifier_droit(session: Session, droit: str, quoi: str | None = None, objet=None,
                   anciennes: Iterable[dict[str, str]] = ()) -> None:
    """Refuse l'action si l'acteur n'a pas le droit. Sans gestion des droits active, passe. Avec `objet`,
    un rôle limité à son projet ou à sa structure suffit."""
    a = acces(session)
    if a.a(droit):
        return
    if objet is not None and a.peut(session, droit, objet, anciennes):
        return
    if a.utilisateur is None:
        raise ErreurDroit(msg("acces.inconnu", acteur=a.acteur))
    libelle = msg(f"droit.{droit}") if droit in CATALOGUE else droit
    if objet is not None and a.a_quelque_part(droit) and droit not in DROITS_GLOBAUX:
        portees = ", ".join(p.texte for p in a.portees if droit in p.droits)
        if not lisible(session, objet):  # ne pas nommer ce que l'acteur ne peut pas lire
            raise ErreurDroit(msg("acces.hors_portee_masque", droit=droit, acteur=a.acteur, libelle=libelle,
                                  portees=portees))
        raise ErreurDroit(msg("acces.hors_portee", droit=droit, acteur=a.acteur, libelle=libelle,
                              lieu=_lieu(session, objet), portees=portees))
    if quoi:
        raise ErreurDroit(msg("acces.refuse_quoi", droit=droit, acteur=a.acteur, libelle=libelle, quoi=quoi))
    raise ErreurDroit(msg("acces.refuse", droit=droit, acteur=a.acteur, libelle=libelle))


def verifier_ecriture(session: Session, table: str, quoi: str | None = None, objet=None) -> None:
    """Droit exigé pour écrire dans `table` (point d'application du journal)."""
    verifier_droit(session, droit_pour_table(table), quoi, objet)


DIFFERES = "droits_differes"


def verifier_objet_ecrit(session: Session, droit: str, quoi: str, objet) -> None:
    """Droit d'écrire `objet`, appelé par le journal à chaque flush. Un refus **de portée** (l'acteur a le
    droit pour une autre structure ou un autre projet) d'un objet neuf ou modifié est remis au commit : un
    flush intermédiaire voit un appareil créé avant que sa structure soit posée. Au commit, l'objet est
    revu dans son état final, avec les structures qu'il avait avant (un déplacement compte des deux côtés)."""
    try:
        verifier_droit(session, droit, quoi, objet)
    except ErreurDroit:
        a = acces(session)
        if objet in session.deleted or a.utilisateur is None or droit in DROITS_GLOBAUX \
                or not a.a_quelque_part(droit):
            raise
        differes = session.info.setdefault(DIFFERES, [])
        neuf = inspect(objet).pending or any(o is objet and n for o, _, _, _, n in differes)
        anciennes = []
        if not neuf:  # un objet neuf de la transaction n'a pas d'avant (ses flushs intermédiaires ne comptent pas)
            from tableau.db.projets import Appareil
            from tableau.db.schemas import Page

            with session.no_autoflush:
                porteurs = [objet] if isinstance(objet, (Page, Appareil)) else []
                anciennes = [x for p in porteurs if (x := _ancienne_structure(session, p)) is not None]
        differes.append((objet, droit, quoi, anciennes, neuf))


@event.listens_for(Session, "before_commit")
def _verifier_differes(session: Session) -> None:
    if not session.info.get(DIFFERES):
        return
    session.flush()
    differes = session.info.pop(DIFFERES, [])
    for objet, droit, quoi, anciennes, _ in differes:
        etat = inspect(objet)
        if etat.deleted or etat.detached or etat.transient:
            continue
        verifier_droit(session, droit, quoi, objet, anciennes)


@event.listens_for(Session, "after_rollback")
def _oublier_differes(session: Session) -> None:
    if session.in_nested_transaction():  # point de sauvegarde annulé : les contrôles notés avant lui restent dus
        return
    session.info.pop(DIFFERES, None)


# --- lecture filtrée ------------------------------------------------------------------------
#
# Lecture par structure (lot 4 des restes), dans l'esprit des « définitions de zones de travail » d'EPLAN
# (« Definierte Bearbeitungsbereiche » : un filtre sur les repères de structure, les navigateurs ne montrent que la
# zone). Un utilisateur qui ne lit un projet que par des rôles limités à des structures voit ce projet **en partie** :
# la session de lecture ajoute à chaque requête ORM (`do_orm_execute`, `with_loader_criteria`) des critères qui
# écartent ce qui n'est pas lisible, si bien que tout ce qui se calcule de la session (schéma, rendu, renvois,
# navigateurs, rapports, exports, contrôles, résumé de l'accueil) se calcule sur la seule partie lisible.
#
# Règle de lecture, la même que celle de l'écriture (refus par défaut) :
# - une page ou un appareil est lisible si sa structure est couverte par l'une des structures du rôle (`couvre`) ;
#   une page ou un appareil sans structure ne l'est pas ;
# - un objet posé sur une page ou rattaché à des appareils (symbole, boîte noire, définition de câble, liaison,
#   fonction, point, borne, pont, affectation de conducteur…) est lisible si **toutes** ses structures le sont :
#   sa page et chacun de ses appareils (un symbole d'un appareil de `=A2` posé sur une page de `=A1` est caché) ;
# - une page de rapport n'est pas lisible : son contenu (`Page.contenu`) a été calculé sur le projet entier ; les
#   rapports calculés à la demande (nomenclature, exports, PDF) le sont sur la partie lisible ;
# - un repère de structure est lisible s'il est couvert par une structure du rôle (ou en est un niveau supérieur),
#   ou s'il situe une page ou un appareil lisible ;
# - le projet lui-même (code, titre, propriétés, révisions sans leur diff) reste lisible : il faut l'ouvrir ; les
#   résultats mémorisés sur tout un lieu (routage, tracés imposés) et les instantanés de révision ne le sont pas.
#
# Un objet illisible est **absent** (404, comme un objet inconnu) : rien ne révèle son existence. La session
# d'écriture n'est pas filtrée (le journal doit voir tout ce qu'une écriture touche, pour refuser tout ou rien),
# mais les objets qu'une requête désigne sont contrôlés (`lisible`) et un refus ne nomme pas un lieu illisible.


@dataclass(frozen=True, slots=True)
class VueLecture:
    """Ce qu'une session de lecture cache : projets illisibles, et pour les projets lus en partie, pages,
    appareils et repères de structure illisibles."""

    projets_lisibles: frozenset[uuid.UUID] | None
    filtres: dict[uuid.UUID, tuple[dict[str, str], ...]]
    """Projets lus en partie → structures des rôles qui donnent `projet.lire`."""
    pages_cachees: frozenset[uuid.UUID] = frozenset()
    appareils_caches: frozenset[uuid.UUID] = frozenset()
    reperes_visibles: frozenset[uuid.UUID] = frozenset()
    insertions_cachees: frozenset[uuid.UUID] = frozenset()
    """Macros insérées hors d'une page lisible, ou dont un appareil, une page ou la structure ne l'est pas."""

    @property
    def partielle(self) -> bool:
        return bool(self.filtres)

    def options(self) -> list:
        return _options_vue(self)


def filtres_lecture(a: Acces) -> dict[uuid.UUID, tuple[dict[str, str], ...]]:
    """Projets que l'acteur ne lit qu'en partie : ni `projet.lire` pour tout, ni rôle du projet entier."""
    if a.a("projet.lire"):
        return {}
    par_projet: dict[uuid.UUID, list[dict[str, str] | None]] = {}
    for p in a.portees:
        if "projet.lire" in p.droits:
            par_projet.setdefault(p.projet_id, []).append(p.filtre)
    return {pid: tuple(f for f in fs if f is not None) for pid, fs in par_projet.items() if all(f is not None for f in fs)}


def calculer_vue(session: Session, a: Acces) -> VueLecture | None:
    """Vue de lecture de l'acteur (`None` : tout est lisible). Lue en base par des requêtes Core, sans charger un
    objet illisible dans la session (il resterait dans sa table d'identité)."""
    from tableau.db.depot_projets import lire_structure
    from tableau.db.projets import COLONNES_ASPECT, Appareil, RepereStructure
    from tableau.db.schemas import InsertionMacro, Page

    if not a.gestion_active:
        return None
    # Un acteur inconnu ou désactivé (`--acteur` mal saisi) n'a aucun droit : il ne lit rien, comme un compte sans rôle.
    lisibles = a.projets_lisibles()
    filtres = filtres_lecture(a)
    if lisibles is None and not filtres:
        return None
    pages_cachees: set[uuid.UUID] = set()
    appareils_caches: set[uuid.UUID] = set()
    reperes_visibles: set[uuid.UUID] = set()
    insertions_cachees: set[uuid.UUID] = set()
    connexion = session.connection()
    tr, tp, ta = RepereStructure.__table__, Page.__table__, Appareil.__table__
    for projet_id, fs in filtres.items():
        reperes = {i: (asp, code) for i, asp, code in connexion.execute(
            select(tr.c.id, tr.c.aspect, tr.c.code).where(tr.c.projet_id == projet_id))}
        for i, (asp, code) in reperes.items():
            if any(asp in f and (code == f[asp] or code.startswith(f[asp] + ".") or f[asp].startswith(code + "."))
                   for f in fs):
                reperes_visibles.add(i)

        def structure(ligne, aspects) -> dict[str, str]:
            st = {}
            for asp in aspects:
                rid = getattr(ligne, f"{COLONNES_ASPECT[asp]}_id")
                if rid is not None and rid in reperes:
                    st[asp] = reperes[rid][1]
            return st

        def ids_structure(ligne, aspects) -> list[uuid.UUID]:
            return [rid for asp in aspects if (rid := getattr(ligne, f"{COLONNES_ASPECT[asp]}_id")) is not None]

        aspects_page = list(COLONNES_ASPECT)
        aspects_appareil = [x for x in COLONNES_ASPECT if x != "&"]
        colonnes = [tp.c[f"{COLONNES_ASPECT[x]}_id"] for x in aspects_page]
        for ligne in connexion.execute(select(tp.c.id, tp.c.rapport_id, tp.c.type, *colonnes)
                                       .where(tp.c.projet_id == projet_id)):
            st = structure(ligne, aspects_page)
            if ligne.rapport_id is None and ligne.type != "rapport" and st and any(couvre(f, st) for f in fs):
                reperes_visibles.update(ids_structure(ligne, aspects_page))
            else:
                pages_cachees.add(ligne.id)
        colonnes = [ta.c[f"{COLONNES_ASPECT[x]}_id"] for x in aspects_appareil]
        for ligne in connexion.execute(select(ta.c.id, *colonnes).where(ta.c.projet_id == projet_id)):
            st = structure(ligne, aspects_appareil)
            if st and any(couvre(f, st) for f in fs):
                reperes_visibles.update(ids_structure(ligne, aspects_appareil))
            else:
                appareils_caches.add(ligne.id)
        ti = InsertionMacro.__table__
        for ligne in connexion.execute(select(ti.c.id, ti.c.page_id, ti.c.structure, ti.c.appareils, ti.c.pages)
                                       .where(ti.c.projet_id == projet_id)):
            try:
                st = lire_structure(ligne.structure) if ligne.structure else None
            except ErreurDepot:
                st = {}
            if (ligne.page_id is None or ligne.page_id in pages_cachees
                    or (st is not None and not any(couvre(f, st) for f in fs))
                    or any(_uuid(x) in appareils_caches for x in ligne.appareils or [])
                    or any(_uuid(x) in pages_cachees for x in ligne.pages or [])):
                insertions_cachees.add(ligne.id)
    return VueLecture(frozenset(lisibles) if lisibles is not None else None, filtres, frozenset(pages_cachees),
                      frozenset(appareils_caches), frozenset(reperes_visibles), frozenset(insertions_cachees))


def _uuid(x) -> uuid.UUID | None:
    try:
        return x if isinstance(x, uuid.UUID) else uuid.UUID(str(x))
    except ValueError:
        return None


def _hors(colonne, valeurs):
    """`colonne` hors de `valeurs` (liste ou sous-requête) ; une colonne vide reste dedans (NULL NOT IN → faux)."""
    condition = colonne.not_in(valeurs)
    return or_(colonne.is_(None), condition) if colonne.nullable else condition


def _options_vue(vue: VueLecture) -> list:
    from tableau.db import schemas as sc
    from tableau.db.projets import (
        AffectationConducteur,
        Appareil,
        ArticleFonction,
        Fonction,
        LiaisonBus,
        PointConnexion,
        Pont,
        Projet,
        RepereStructure,
        Revision,
        RevisionPage,
    )
    from tableau.db.modeles import Verrou

    options = []

    def critere(modele, condition) -> None:
        options.append(with_loader_criteria(modele, condition))

    if vue.projets_lisibles is not None:
        critere(Projet, Projet.id.in_(vue.projets_lisibles))
        for modele in (Appareil, sc.Page, RepereStructure, Revision, sc.Rapport, sc.ModeleRapport, sc.InsertionMacro, sc.RoutageLieu,
                       sc.TraceRoutage, sc.BarrePhase, sc.Fourniture, Verrou, LiaisonBus):
            critere(modele, modele.projet_id.in_(vue.projets_lisibles))
        tpg = sc.Page.__table__
        critere(sc.Commentaire, sc.Commentaire.page_id.in_(select(tpg.c.id).where(tpg.c.projet_id.in_(vue.projets_lisibles))))
    if not vue.partielle:
        return options
    hp, ha = sorted(vue.pages_cachees), sorted(vue.appareils_caches)
    partiels = sorted(vue.filtres)
    tf, tb, tpt = Fonction.__table__, sc.BoiteNoire.__table__, PointConnexion.__table__
    fonctions_cachees = select(tf.c.id).where(tf.c.appareil_id.in_(ha))
    boites_cachees = select(tb.c.id).where(or_(tb.c.page_id.in_(hp), tb.c.fonction_id.in_(fonctions_cachees)))
    points_caches = select(tpt.c.id).where(tpt.c.fonction_id.in_(fonctions_cachees))
    critere(sc.Page, sc.Page.id.not_in(hp))
    critere(Appareil, Appareil.id.not_in(ha))
    critere(Fonction, Fonction.appareil_id.not_in(ha))
    for modele in (PointConnexion, ArticleFonction):
        critere(modele, _hors(modele.fonction_id, fonctions_cachees))
    for modele in (sc.PlacementSymbole, sc.BoiteNoire, sc.Blindage, sc.DefinitionCable, sc.PlacementImplantation):
        critere(modele, and_(_hors(modele.page_id, hp), _hors(modele.fonction_id, fonctions_cachees)))
    for modele in (sc.BordMacro, sc.DefinitionLiaison, sc.DefinitionPotentiel, sc.Interruption, sc.LigneLiaison, sc.PointCoupure,
                   sc.ObjetImplantation, sc.SymboleLiaison, sc.Commentaire):
        critere(modele, _hors(modele.page_id, hp))
    # Réseau de topologie : la cible d'un appareil caché l'est aussi.
    critere(sc.ObjetTopologie, and_(_hors(sc.ObjetTopologie.page_id, hp), _hors(sc.ObjetTopologie.appareil_id, ha)))
    critere(sc.AccessoireImplantation, and_(_hors(sc.AccessoireImplantation.page_id, hp),
                                            _hors(sc.AccessoireImplantation.source_fonction_id, fonctions_cachees)))
    critere(sc.ObjetGraphique, and_(_hors(sc.ObjetGraphique.page_id, hp),
                                    _hors(sc.ObjetGraphique.boite_id, boites_cachees)))
    critere(sc.PointAppareil, and_(_hors(sc.PointAppareil.boite_id, boites_cachees),
                                   _hors(sc.PointAppareil.point_id, points_caches)))
    critere(AffectationConducteur, and_(_hors(AffectationConducteur.conducteur_id, fonctions_cachees),
                                        _hors(AffectationConducteur.point_a_id, points_caches),
                                        _hors(AffectationConducteur.point_b_id, points_caches)))
    critere(Pont, and_(Pont.bornier_id.not_in(ha), _hors(Pont.borne_a_id, fonctions_cachees),
                       _hors(Pont.borne_b_id, fonctions_cachees)))
    critere(LiaisonBus, and_(_hors(LiaisonBus.port_a_id, fonctions_cachees), _hors(LiaisonBus.port_b_id, fonctions_cachees),
                             _hors(LiaisonBus.cable_id, ha)))
    # Objets d'un projet lu en partie qui n'ont pas de page lisible, ou qui résument tout un lieu : cachés.
    critere(sc.InsertionMacro, sc.InsertionMacro.id.not_in(sorted(vue.insertions_cachees)))
    for modele in (sc.RoutageLieu, sc.TraceRoutage, sc.RoutageTopologie, sc.BarrePhase, sc.Fourniture):
        critere(modele, modele.projet_id.not_in(partiels))
    trv = Revision.__table__
    critere(RevisionPage, or_(RevisionPage.revision_id.not_in(select(trv.c.id).where(trv.c.projet_id.in_(partiels))),
                              and_(RevisionPage.page_id.is_not(None), RevisionPage.page_id.not_in(hp))))
    critere(RepereStructure, or_(RepereStructure.projet_id.not_in(partiels),
                                 RepereStructure.id.in_(sorted(vue.reperes_visibles))))
    critere(Verrou, not_(or_(and_(Verrou.portee == "page", Verrou.cible_id.in_(hp)),
                             and_(Verrou.portee == "appareil", Verrou.cible_id.in_(ha)))))
    return options


VUE = "vue_lecture"


def vue_de(session: Session) -> VueLecture | None:
    return session.info.get(VUE)


def restreindre_lecture(session: Session, demandeur: str | None) -> set[uuid.UUID] | None:
    """Limite une session de lecture à ce que `demandeur` peut lire : les projets lisibles (rendus ; `None` :
    tous), et dans un projet qu'il ne lit que par des structures, la partie lisible (`VueLecture`). Tout objet
    illisible est écarté des requêtes de la session ; un objet d'un autre projet qui serait chargé malgré tout
    est refusé (`ErreurDroit`). Tout demandeur nommé est filtré, même inconnu de la base ou désactivé (il ne lit
    alors rien, comme un compte sans rôle) ; sans gestion des droits, ou pour la lecture anonyme d'un poste local
    (mode `aucune` sans acteur), tout reste lisible."""
    if not demandeur:
        return None
    a = _calculer(session, demandeur)
    vue = calculer_vue(session, a)
    if vue is None:
        return None
    lisibles = set(vue.projets_lisibles) if vue.projets_lisibles is not None else None
    if lisibles is not None:
        session.info["projets_lisibles"] = lisibles
    session.info["lecteur"] = demandeur
    session.info["pages_projet"] = {}
    session.info[VUE] = vue
    session.info.pop("vue_options", None)
    return lisibles


def peut_lire(session: Session, projet_id: uuid.UUID) -> bool:
    lisibles = session.info.get("projets_lisibles")
    return lisibles is None or projet_id in lisibles


def lecture_partielle(session: Session, projet_id: uuid.UUID | None = None) -> bool:
    """Vrai si la session lit ce projet (ou l'un des projets, sans `projet_id`) en partie seulement : session de
    lecture filtrée, ou session d'écriture d'un acteur qui n'a que des rôles limités à des structures."""
    vue = vue_de(session)
    if vue is not None:
        return bool(vue.filtres) and (projet_id is None or projet_id in vue.filtres)
    a = acces(session)
    if not a.gestion_active or a.utilisateur is None:
        return False
    filtres = filtres_lecture(a)
    return bool(filtres) and (projet_id is None or projet_id in filtres)


def exiger_lecture_entiere(session: Session, projet) -> None:
    """Refuse (`ErreurDroit`, 403) une opération qui porte sur **tout** le projet (traduction, numérotation, import,
    fusion, macro des bords d'un nom, projet de base…) à un acteur qui ne le lit qu'en partie. La session d'écriture
    n'est pas filtrée : sans ce contrôle, une simulation (rien d'écrit, donc rien vérifié par le journal) ou le
    rapport d'une écriture rendrait les textes et repères des structures qu'il ne lit pas."""
    if lecture_partielle(session, projet.id):
        a = acces(session, session.info.get("lecteur") if vue_de(session) is not None else None)
        raise ErreurDroit(msg("acces.lecture_entiere", acteur=a.acteur, projet=projet.code))


def lisible(session: Session, objet) -> bool:
    """L'acteur de la session peut-il lire cet objet ? (Une session de lecture filtrée ne charge pas d'objet
    illisible ; une session d'écriture, non filtrée, contrôle ainsi les objets qu'une requête désigne.)"""
    from tableau.db.projets import Projet
    from tableau.db.schemas import Page

    vue = vue_de(session)
    a = acces(session, session.info.get("lecteur") if vue is not None else None)
    if not a.gestion_active or (a.utilisateur is None and vue is None):
        return True  # le lecteur d'une vue, lui, est filtré même inconnu de la base : il ne lit rien
    with session.no_autoflush:
        structures = []
        if isinstance(objet, Projet):
            projet_id = objet.id
        else:
            projet_id, structures = portee_de(session, objet)
        lisibles = a.projets_lisibles()
        if projet_id is None or isinstance(objet, Projet):
            return projet_id is None or lisibles is None or projet_id in lisibles
        if lisibles is not None and projet_id not in lisibles:
            return False
        if projet_id not in filtres_lecture(a):
            return True
        if not structures and not isinstance(objet, Page):
            return True  # objet du projet lui-même (révision, rapport…) : lisible avec le projet
        if isinstance(objet, Page) and (objet.rapport_id is not None or objet.type == "rapport"):
            return False
        page = objet if isinstance(objet, Page) else (getattr(objet, "page", None) if hasattr(objet, "page_id") else None)
        if isinstance(page, Page) and (page.rapport_id is not None or page.type == "rapport"):
            return False
        return a.peut(session, "projet.lire", objet)


@event.listens_for(Session, "do_orm_execute")
def _filtrer_lecture(etat) -> None:
    vue = etat.session.info.get(VUE)
    if vue is None or not etat.is_select or etat.is_column_load:
        return
    options = etat.session.info.get("vue_options")
    if options is None:
        options = etat.session.info["vue_options"] = vue.options()
    etat.statement = etat.statement.options(*options)


@event.listens_for(Session, "loaded_as_persistent")
def _controler_lecture(session: Session, instance) -> None:
    """Filet de sécurité : les critères de la vue écartent déjà tout objet illisible ; un objet illisible qui
    serait chargé malgré tout (requête hors ORM, cas oublié) est refusé plutôt que montré."""
    lisibles = session.info.get("projets_lisibles")
    vue = session.info.get(VUE)
    if lisibles is None and (vue is None or not vue.partielle):
        return
    from tableau.db.projets import Appareil, Projet
    from tableau.db.schemas import Page

    if vue is not None and vue.partielle and (
            (isinstance(instance, Page) and instance.id in vue.pages_cachees)
            or (isinstance(instance, Appareil) and instance.id in vue.appareils_caches)):
        raise ErreurDroit(msg("acces.lecture_refusee", acteur=session.info.get("lecteur", "")))
    if vue is not None and vue.partielle:
        from sqlalchemy.orm.attributes import set_committed_value

        from tableau.db.projets import Revision

        if isinstance(instance, Revision) and instance.projet_id in vue.filtres:
            # L'instantané et le diff d'une révision figée résument le projet entier : illisibles en partie.
            set_committed_value(instance, "instantane", None)
            set_committed_value(instance, "diff", None)
    if lisibles is None:
        return
    if isinstance(instance, Projet):
        projet_id = instance.id
    else:
        projet_id = instance.__dict__.get("projet_id")
        if projet_id is None and (page_id := instance.__dict__.get("page_id")) is not None:
            projet_id = _projet_de_page(session, page_id)
    if projet_id is not None and projet_id not in lisibles:
        raise ErreurDroit(msg("acces.lecture_refusee", acteur=session.info.get("lecteur", "")))


def _projet_de_page(session: Session, page_id: uuid.UUID) -> uuid.UUID | None:
    from tableau.db.schemas import Page

    cache = session.info.setdefault("pages_projet", {})
    if page_id not in cache:
        cache[page_id] = session.connection().scalar(select(Page.projet_id).where(Page.id == page_id))
    return cache[page_id]


# --- garde du dernier administrateur ---------------------------------------------------------
#
# La gestion des droits s'éteint dès qu'aucun utilisateur actif ne porte plus `administration` pour tout : chaque
# compte reçoit alors tous les droits (`_calculer`). Aucune écriture ne doit y conduire : retrait d'une affectation,
# retrait du droit d'un rôle, désactivation ou suppression d'un utilisateur, changement de rôle. Le contrôle se fait
# à chaque flush qui touche un utilisateur, un rôle ou une affectation (avant : état écrit en base ; après : état
# écrit par ce flush), quel que soit le chemin (API, ligne de commande, dépôt). Les écouteurs sont posés par
# `tableau.db.journal` (importé avant tout flush : un écouteur `before_flush` ajouté pendant un flush le casserait).

_AVANT = "gestion_active_avant_flush"


def noter_gestion(session: Session) -> None:
    """`before_flush` : la gestion des droits est-elle active avant ce flush ?"""
    session.info[_AVANT] = gestion_active(session)


def garder_administrateur(session: Session) -> None:
    """`after_flush` : refuse le flush qui a retiré le dernier administrateur actif."""
    if session.info.pop(_AVANT, False) and not gestion_active(session):
        raise ErreurDernierAdministrateur(msg("refus.acces.dernier_administrateur"))


# --- utilisateurs et rôles ----------------------------------------------------------------


def assurer_roles_par_defaut(session: Session) -> list[Role]:
    """Crée les rôles livrés (lecteur, projeteur, responsable, administrateur) s'ils manquent."""
    crees = []
    for code, (nom, droits) in ROLES_PAR_DEFAUT.items():
        if session.scalar(select(Role).where(Role.code == code)) is None:
            r = Role(code=code, nom=nom, droits=sorted(droits))
            session.add(r)
            crees.append(r)
    session.flush()
    return crees


def role_par_code(session: Session, code: str, obligatoire: bool = True) -> Role | None:
    r = session.scalar(select(Role).where(Role.code == code))
    if r is None and obligatoire:
        raise ErreurDroit(msg("refus.acces.role_par_code", code=code))
    return r


def creer_role(session: Session, code: str, nom: str, droits: Iterable[str]) -> Role:
    if role_par_code(session, code, obligatoire=False) is not None:
        raise ErreurDroit(msg("refus.acces.creer_role", code=code))
    droits = sorted(set(droits))
    if mauvais := inconnus(droits):
        raise ErreurDroit(msg("refus.acces.creer_role.2", liste=', '.join(mauvais)))
    r = Role(code=code, nom=nom or code, droits=droits)
    session.add(r)
    session.flush()
    return r


def regler_role(session: Session, role: Role, nom: str | None = None, droits: Iterable[str] | None = None) -> Role:
    if nom:
        role.nom = nom
    if droits is not None:
        droits = sorted(set(droits))
        if mauvais := inconnus(droits):
            raise ErreurDroit(msg("refus.acces.regler_role", liste=', '.join(mauvais)))
        role.droits = droits
    session.flush()
    return role


def supprimer_role(session: Session, role: Role) -> None:
    if role.affectations:
        noms = ", ".join(a.utilisateur.identifiant for a in role.affectations)
        raise ErreurDroit(msg("refus.acces.supprimer_role", code=role.code, noms=noms))
    session.delete(role)
    session.flush()


def utilisateur_par_identifiant(session: Session, identifiant: str, obligatoire: bool = True) -> Utilisateur | None:
    u = session.scalar(select(Utilisateur).where(Utilisateur.identifiant == identifiant))
    if u is None and obligatoire:
        raise ErreurDroit(msg("refus.acces.utilisateur_par_identifiant", identifiant=identifiant))
    return u


def creer_utilisateur(session: Session, identifiant: str, nom: str, initiales: str | None = None,
                      courriel: str | None = None, roles: Iterable[str] = ()) -> Utilisateur:
    if not identifiant.strip():
        raise ErreurDroit(msg("refus.acces.creer_utilisateur"))
    if utilisateur_par_identifiant(session, identifiant, obligatoire=False) is not None:
        raise ErreurDroit(msg("refus.acces.creer_utilisateur.2", identifiant=identifiant))
    assurer_roles_par_defaut(session)
    u = Utilisateur(identifiant=identifiant.strip(), nom=nom or identifiant, initiales=initiales, courriel=courriel)
    session.add(u)
    session.flush()
    for code in roles:
        affecter_role(session, u, role_par_code(session, code))
    session.flush()
    return u


def regler_utilisateur(session: Session, utilisateur: Utilisateur, nom: str | None = None,
                       initiales: str | None = None, courriel: str | None = None,
                       actif: bool | None = None) -> Utilisateur:
    if nom:
        utilisateur.nom = nom
    if initiales is not None:
        utilisateur.initiales = initiales or None
    if courriel is not None:
        utilisateur.courriel = courriel or None
    if actif is not None:
        if not actif and utilisateur.identifiant == session.info.get("acteur"):
            raise ErreurDroit(msg("refus.acces.regler_utilisateur"))
        utilisateur.actif = actif
        if not actif:  # un utilisateur désactivé est déconnecté partout
            from sqlalchemy import delete

            from tableau.db.modeles import SessionConnexion

            session.execute(delete(SessionConnexion).where(SessionConnexion.utilisateur_id == utilisateur.id))
    session.flush()
    return utilisateur


def delier_oidc(session: Session, utilisateur: Utilisateur) -> tuple[str | None, str | None]:
    """Défait le lien de l'utilisateur avec son compte du fournisseur d'identité (`iss`, `sub`) : après un changement
    de realm ou un compte recréé chez le fournisseur, la prochaine connexion OIDC le relie de nouveau (par sa
    revendication). Ses sessions ouvertes sont fermées. Retourne l'ancien couple (None, None : il n'était pas lié).
    Le droit `administration` est vérifié par le journal, comme toute modification d'un utilisateur."""
    ancien = (utilisateur.oidc_emetteur, utilisateur.oidc_sujet)
    if ancien == (None, None):
        return ancien
    utilisateur.oidc_emetteur = utilisateur.oidc_sujet = None
    session.flush()
    from sqlalchemy import delete

    from tableau.db.modeles import SessionConnexion

    session.execute(delete(SessionConnexion).where(SessionConnexion.utilisateur_id == utilisateur.id))
    return ancien


def structure_normalisee(projet, structure: str | None) -> str | None:
    """Repère de structure d'une affectation, réécrit dans l'ordre des aspects (`+S01=A1` → `=A1+S01`) ;
    chaque aspect doit désigner un repère du projet (ou un niveau supérieur de l'un d'eux)."""
    from tableau.db.depot_projets import lire_structure
    from tableau.db.projets import ASPECTS

    if not structure or not structure.strip():
        return None
    filtre = lire_structure(structure.strip())
    if not filtre:
        raise ErreurDroit(msg("acces.structure_illisible", structure=structure))
    for aspect, code in filtre.items():
        if not any(r.aspect == aspect and (r.code == code or r.code.startswith(code + "."))
                   for r in projet.structures):
            raise ErreurDroit(msg("acces.structure_inconnue", structure=f"{aspect}{code}", projet=projet.code))
    return "".join(f"{a}{filtre[a]}" for a in ASPECTS if a in filtre)


def _meme_portee(a: AffectationRole, role: Role, projet, structure: str | None) -> bool:
    return (a.role_id == role.id and (a.projet_id or getattr(a.projet, "id", None)) == (projet.id if projet else None)
            and (a.structure or None) == structure)


def affecter_role(session: Session, utilisateur: Utilisateur, role: Role, projet=None,
                  structure: str | None = None) -> AffectationRole:
    """Donne le rôle pour tout, pour `projet`, ou pour un repère de `structure` de ce projet."""
    if structure and projet is None:
        raise ErreurDroit(msg("acces.structure_sans_projet"))
    structure = structure_normalisee(projet, structure) if projet is not None else None
    existante = next((a for a in utilisateur.affectations if _meme_portee(a, role, projet, structure)), None)
    if existante is not None:
        return existante
    a = AffectationRole(utilisateur=utilisateur, role=role, projet=projet, structure=structure)
    session.add(a)
    session.flush()
    return a


def retirer_role(session: Session, utilisateur: Utilisateur, role: Role, projet=None,
                 structure: str | None = None) -> None:
    structure = structure_normalisee(projet, structure) if projet is not None else None
    a = next((x for x in utilisateur.affectations if _meme_portee(x, role, projet, structure)), None)
    if a is None:
        raise ErreurDroit(msg("acces.role_absent", utilisateur=utilisateur.identifiant, role=role.code,
                              portee=texte_portee(projet, structure)))
    retirer_affectation(session, a)


def retirer_affectation(session: Session, a: AffectationRole) -> None:
    a.utilisateur.affectations.remove(a)
    session.delete(a)
    session.flush()


def texte_portee(projet, structure: str | None) -> str:
    """« tout », « projet P1 » ou « P1 =A1 » (messages, ligne de commande)."""
    if projet is None:
        return msg("acces.portee.tout")
    if structure:
        return msg("acces.portee.structure", projet=projet.code, structure=structure)
    return msg("acces.portee.projet", projet=projet.code)


def affectation_par_id(session: Session, ident: str) -> AffectationRole:
    try:
        a = session.get(AffectationRole, uuid.UUID(str(ident)))
    except ValueError:
        a = None
    if a is None:
        raise ErreurDroit(msg("acces.affectation_inconnue", id=ident))
    return a


def utilisateurs(session: Session) -> list[Utilisateur]:
    return list(session.scalars(select(Utilisateur).order_by(Utilisateur.identifiant)))


def roles(session: Session) -> list[Role]:
    return list(session.scalars(select(Role).order_by(Role.code)))


__all__ = [
    "Acces", "ErreurDernierAdministrateur", "ErreurDroit", "Portee", "VueLecture", "acces", "affectation_par_id", "affecter_role", "calculer_vue", "couvre",
    "exiger_lecture_entiere", "filtres_lecture", "lecture_partielle", "lisible", "peut_lire", "vue_de",
    "portee_de", "restreindre_lecture", "retirer_affectation", "structure_normalisee", "texte_portee", "assurer_roles_par_defaut", "creer_role",
    "creer_utilisateur", "gestion_active", "regler_role", "regler_utilisateur",
    "retirer_role", "role_par_code", "roles", "supprimer_role", "utilisateur_par_identifiant",
    "utilisateurs", "verifier_droit", "verifier_ecriture",
]
