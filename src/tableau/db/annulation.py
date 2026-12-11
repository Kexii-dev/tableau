"""Annuler / Rétablir, comme EPLAN : chaque écriture de l'éditeur est une **opération annulable**, gardée dans une
pile par projet et par utilisateur (`OperationAnnulation`).

**Ce qui est gardé.** Une requête d'écriture marquée annulable (l'éditeur envoie l'en-tête `X-Tableau-Annulable`,
l'API pose `session.info[DEMANDE]`) note, au premier flush qui touche chaque entité tracée (`Trace`), son état avant
(toutes ses colonnes) ; au commit, son état après. Un objet créé puis supprimé dans la même requête, ou rendu à son
état, ne compte pas. Rien n'est gardé si la requête touche autre chose qu'un seul projet (bibliothèque du profil,
utilisateurs), crée ou supprime un projet, ou touche une révision (figée : elle ne s'annule pas). Le libellé
(« Déplacer -K1 ») est tiré de ce qui change : verbe (`cle`, ou celui que donne l'éditeur), repère de l'appareil
touché, sinon type d'objet, sinon nombre d'objets.

**Annuler** remet chaque objet dans son état avant (recréé avec le même identifiant, remis, ou supprimé) ;
**rétablir**, dans son état après. Les deux passent par le journal, les droits et les verrous comme toute écriture
(une page verrouillée par un autre refuse l'annulation : 409). Avant d'écrire, chaque objet doit être dans l'état que
l'opération a laissé (annuler) ou trouvé (rétablir) : sinon un autre l'a changé depuis, c'est un **conflit** — rien
n'est fait, la pile de cet utilisateur est vidée jusqu'à cette opération comprise (comme EPLAN, qui vide la liste
d'annulation quand un autre modifie le projet), et le conflit nomme qui a changé quoi.

**Pile.** On n'annule que ses propres opérations, de la plus récente à la plus ancienne ; une nouvelle opération vide
ce qui était à rétablir ; au plus `PROFONDEUR` opérations par projet et par utilisateur. Des écritures successives d'un
même geste (déplacer ou supprimer plusieurs objets, couper) portent le même `groupe` (en-tête `X-Tableau-Groupe`) :
une seule opération.

**Hors de l'éditeur** (lot 7 des restes). Les commandes d'écriture de la ligne de commande (`tableau … --acteur NOM`)
et les imports qui écrivent dans un projet existant (fusion XML, DXF, AutomationML…) rejoignent la **même pile** que
l'éditeur : une commande est une opération (`origine` `cli` dans son libellé), annulable par `tableau annuler`, ou
depuis l'éditeur par le même utilisateur (même acteur), puisque la pile est celle de l'utilisateur, d'où que viennent
ses écritures. Une API appelée par un script peut faire de même en envoyant `X-Tableau-Annulable`.

**Grosses opérations.** Ce qui crée un projet (import XML, projet de base, `projet creer`) n'est pas annulable : rien
n'est noté dès qu'un projet neuf paraît dans la session. Une opération de plus de `MAX_OBJETS` objets ou dont l'état
gardé dépasse `TAILLE_MAX` octets (JSON) n'est pas gardée (`session.info[NON_GARDEE]` dit pourquoi) : elle reste
écrite, comme une écriture sans en-tête. Le rejeu charge les objets par paquets (`PAQUET`) et n'écrit (flush) qu'une
fois par table, sauf pour les tables qui se réfèrent à elles-mêmes (objet par objet, parents d'abord).

**Lecture filtrée** (lot 4). Annuler ou rétablir une opération dont un objet n'est plus lisible par l'utilisateur
(rôles limités à des structures, droits retirés depuis) est refusé comme un conflit (`OperationIllisible`), sans
nommer l'objet ; la pile est vidée jusqu'à elle. Le contrôle porte sur l'état avant le rejeu et sur l'état rejoué
(point de sauvegarde : rien n'est écrit si un objet rejoué tombe hors de la partie lisible).
"""

from __future__ import annotations

import copy
import json
import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import JSON, Date, DateTime, Enum, Uuid, delete, event, func, inspect, select
from sqlalchemy.orm import Session

from tableau.constats import msg
from tableau.db.base import Base, Trace
from tableau.db.depot import ErreurDepot
from tableau.db.journal import CHAMPS_TECHNIQUES, _json
from tableau.db.modeles import OperationAnnulation

DEMANDE = "annulation.demande"
"""`session.info` : `{"cle": verbe | None, "groupe": id | None, "client": id | None[, "origine": "cli"]}` — requête
annulable."""
SUIVI = "annulation.suivi"
REJEU = "annulation.rejeu"
"""`session.info` : annulation ou rétablissement en cours (rien n'est gardé comme nouvelle opération)."""
HORS = "annulation.hors"
"""`session.info` : vrai, cette transaction n'est pas annulable (projet créé ou supprimé, révision) : plus rien n'est noté."""
NON_GARDEE = "annulation.non_gardee"
"""`session.info` : `{"raison": "taille", "n": objets, "octets": n}` — le dernier commit n'a pas été gardé, trop gros."""
PROFONDEUR = 100
MAX_OBJETS = 50_000
"""Objets d'une opération au plus (au-delà, elle n'est pas gardée)."""
TAILLE_MAX = 64 * 1024 * 1024
"""Octets au plus de l'état gardé d'une opération (JSON) : une ligne de `operation_annulation`."""
PAQUET = 500
"""Objets chargés par requête au rejeu (`IN` borné, PostgreSQL comme SQLite)."""
EXCLUES = frozenset({"revision", "revision_page"})
"""Tables dont un changement rend la requête non annulable (une révision figée ne se défait pas)."""
IGNOREES = CHAMPS_TECHNIQUES | {"id"}
POSITION = frozenset({"x", "y", "x1", "y1", "x2", "y2", "points", "z", "z2"})
ORIENTATION = frozenset({"rotation", "miroir", "variante", "direction", "cibles"})
TYPES_PAGE = {"placement_symbole": "placement", "symbole_liaison": "liaison", "ligne_liaison": "ligne_liaison",
              "interruption": "interruption", "definition_potentiel": "definition", "definition_liaison": "definition_liaison",
              "point_coupure": "coupure",
              "objet_graphique": "objet", "boite_noire": "boite_noire", "point_appareil": "point_appareil",
              "definition_cable": "definition_cable", "blindage": "blindage", "placement_implantation": "implantation",
              "objet_implantation": "objet_implantation", "accessoire_implantation": "accessoire_implantation",
              "bord_macro": "bord_macro", "commentaire": "commentaire", "objet_topologie": "objet_topologie", "page": "page"}
"""Tables des objets d'une page (et la page) → type d'objet de l'éditeur (`sel_<type>` de ses textes)."""


class ErreurAnnulation(ErreurDepot):
    """Rien à annuler ou à rétablir (422)."""


class ConflitAnnulation(ErreurDepot):
    """Un objet de l'opération a été changé depuis par un autre (409)."""

    def __init__(self, texte, operation: OperationAnnulation, auteur: str | None) -> None:
        super().__init__(texte)
        self.operation = operation
        self.auteur = auteur


class OperationIllisible(ConflitAnnulation):
    """Un objet de l'opération n'est plus lisible par l'utilisateur (lecture filtrée) : traité comme un conflit (409),
    sans nommer l'objet."""

    def __init__(self, operation: OperationAnnulation) -> None:
        super().__init__(msg("annulation.illisible"), operation, None)


# --- état d'une entité ----------------------------------------------------------------------------------------


def _modeles() -> dict[str, type]:
    return {m.local_table.name: m.class_ for m in Base.registry.mappers if issubclass(m.class_, Trace)}


def _etat(obj: Trace, ancien: bool = False) -> dict[str, Any]:
    """Toutes les colonnes de l'entité, en JSON ; `ancien` : les valeurs d'avant ce flush."""
    etat = inspect(obj)
    sortie = {}
    for a in etat.mapper.column_attrs:
        h = etat.attrs[a.key].history
        if ancien and h.deleted:
            v = h.deleted[0]
        elif ancien and h.unchanged:
            v = h.unchanged[0]
        else:
            v = getattr(obj, a.key)
        sortie[a.key] = _json(copy.deepcopy(v))
    return sortie


def _utiles(etat: dict[str, Any] | None) -> dict[str, Any] | None:
    return None if etat is None else {k: v for k, v in etat.items() if k not in IGNOREES}


def _valeur(colonne, v: Any) -> Any:
    """Valeur JSON gardée → valeur de la colonne."""
    if v is None:
        return None
    t = colonne.type
    if isinstance(t, Uuid):
        return uuid.UUID(v) if isinstance(v, str) else v
    if isinstance(t, Enum) and t.enum_class is not None:
        return t.enum_class(v)
    if isinstance(t, DateTime):
        return datetime.fromisoformat(v) if isinstance(v, str) else v
    if isinstance(t, Date):
        return date.fromisoformat(v) if isinstance(v, str) else v
    if isinstance(t, JSON):
        return copy.deepcopy(v)
    return v


def _comparables(colonnes, etat: dict[str, Any]) -> dict[str, Any]:
    """Colonnes comparées pour un conflit : hors traçabilité et dates (relues de la base sous une autre forme)."""
    return {k: v for k, v in etat.items() if k not in IGNOREES and k in colonnes
            and not isinstance(colonnes[k].type, (DateTime, Date))}


# --- suivi pendant la requête -----------------------------------------------------------------------------------


def _hors_pile(session: Session) -> bool:
    """Vrai (et `HORS` posé) si ce flush crée ou supprime un projet, ou touche une révision : la transaction n'est pas
    annulable, rien n'est plus noté (un import de tout un projet ne garde pas l'état de chaque objet)."""
    for obj in (*session.new, *session.deleted):
        if isinstance(obj, Trace) and obj.__tablename__ in ("projet", *EXCLUES):
            return True
    return any(isinstance(obj, Trace) and obj.__tablename__ in EXCLUES for obj in session.dirty)


@event.listens_for(Session, "before_flush")
def _suivre(session: Session, _contexte, _instances) -> None:
    if session.info.get(DEMANDE) is None or session.info.get(REJEU) or session.info.get(HORS):
        return
    from tableau.db.evenements import _situer

    if _hors_pile(session):
        session.info[HORS] = True
        session.info.pop(SUIVI, None)
        return
    suivi = session.info.setdefault(SUIVI, {})
    with session.no_autoflush:
        for obj in session.new:
            if isinstance(obj, Trace) and id(obj) not in suivi:
                suivi[id(obj)] = {"obj": obj, "avant": None}
        for obj in (*session.dirty, *session.deleted):
            if not isinstance(obj, Trace) or id(obj) in suivi:
                continue
            projet, page, appareils = _situer(session, obj)
            if obj.__tablename__ == "projet":
                projet = obj.id
            suivi[id(obj)] = {"obj": obj, "avant": _etat(obj, ancien=True), "projet": projet, "page": page,
                              "appareils": appareils}


def _changements(session: Session) -> tuple[list[dict[str, Any]], set]:
    from tableau.db.evenements import _situer

    suivi = session.info.pop(SUIVI, None) or {}
    changements, projets = [], set()
    for e in suivi.values():
        obj = e["obj"]
        st = inspect(obj)
        if st.transient or st.pending or (st.detached and not st.was_deleted):
            continue
        apres = None if (st.deleted or st.was_deleted) else _etat(obj)
        avant = e["avant"]
        if avant is None and apres is None:
            continue
        if avant is not None and apres is not None and _utiles(avant) == _utiles(apres):
            continue
        if "projet" not in e:
            e["projet"], e["page"], e["appareils"] = _situer(session, obj)
            if obj.__tablename__ == "projet":
                e["projet"] = obj.id
        projets.add(e["projet"])
        changements.append({"entite": obj.__tablename__, "id": str((avant or apres)["id"]), "avant": avant, "apres": apres,
                            "page": str(e["page"]) if e["page"] else None,
                            "appareils": sorted(str(a) for a in e["appareils"])})
    return changements, projets


def _annulable(changements: list[dict[str, Any]], projets: set) -> bool:
    if not changements or len(projets) != 1 or None in projets:
        return False
    for c in changements:
        if c["entite"] in EXCLUES:
            return False
        if c["entite"] == "projet" and (c["avant"] is None or c["apres"] is None):
            return False
    return True


def _cles_changees(c: dict[str, Any]) -> set[str]:
    avant, apres = _utiles(c["avant"]) or {}, _utiles(c["apres"]) or {}
    return {k for k in set(avant) | set(apres) if avant.get(k) != apres.get(k)}


def libelle(session: Session, changements: list[dict[str, Any]], cle: str | None = None) -> dict[str, Any]:
    """Libellé d'une opération : `cle` (verbe), `objet` (repère d'appareil) ou `type` (objet de page) ou `n`."""
    sur_page = [c for c in changements if c["entite"] in TYPES_PAGE and c["entite"] != "page"] or \
               [c for c in changements if c["entite"] == "page"] or changements
    if cle is None:
        if all(c["avant"] is None for c in sur_page):
            cle = "ajouter"
        elif all(c["apres"] is None for c in sur_page):
            cle = "supprimer"
        elif all(c["avant"] is not None and c["apres"] is not None for c in sur_page):
            cles = set().union(*(_cles_changees(c) for c in sur_page))
            cle = "deplacer" if cles and cles <= POSITION else "pivoter" if cles and cles <= ORIENTATION else "modifier"
        else:
            cle = "modifier"
    sortie: dict[str, Any] = {"cle": cle}
    appareils = {a for c in sur_page for a in c.get("appareils") or []}
    ids = {c["id"] for c in sur_page}
    if len(appareils) == 1:
        sortie["objet"] = _identifiant(session, next(iter(appareils)), changements)
        sortie["_appareil"] = next(iter(appareils))  # lecture filtrée : repère caché si l'appareil ne se lit plus
    if "objet" not in sortie or sortie["objet"] is None:
        sortie.pop("objet", None)
        sortie.pop("_appareil", None)
        if len(ids) == 1:
            sortie["type"] = TYPES_PAGE.get(sur_page[0]["entite"], sur_page[0]["entite"])
            etat = sur_page[0]["apres"] or sur_page[0]["avant"]
            if sur_page[0]["entite"] == "page":
                sortie["objet"] = etat.get("numero")
            elif etat.get("designation"):  # objet d'implantation : sa désignation (R1, G2)
                sortie["objet"] = etat["designation"]
        else:
            sortie["n"] = len(ids)
    return sortie


def _identifiant(session: Session, appareil: str, changements: list[dict[str, Any]]) -> str | None:
    from tableau.db.projets import Appareil

    for c in changements:
        if c["entite"] == "appareil" and c["id"] == appareil:
            return (c["apres"] or c["avant"]).get("identifiant")
    with session.no_autoflush:
        ap = session.get(Appareil, uuid.UUID(appareil))
    return ap.identifiant if ap is not None else None


def _fusionner(anciens: list[dict[str, Any]], nouveaux: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Changements de deux écritures du même geste : état avant de la première, après de la seconde."""
    par_cle = {(c["entite"], c["id"]): dict(c) for c in anciens}
    for c in nouveaux:
        cle = (c["entite"], c["id"])
        if cle in par_cle:
            p = par_cle[cle]
            p["apres"] = c["apres"]
            p["appareils"] = sorted(set(p.get("appareils") or []) | set(c.get("appareils") or []))
            p["page"] = p.get("page") or c.get("page")
            if p["avant"] is None and p["apres"] is None:
                del par_cle[cle]
        else:
            par_cle[cle] = c
    return list(par_cle.values())


@event.listens_for(Session, "before_commit")
def _garder(session: Session) -> None:
    """Au commit de la requête annulable : l'opération rejoint la pile de son auteur (dans la même transaction).
    Un point de sauvegarde (`begin_nested`) ne compte pas : seul le commit de la transaction racine garde."""
    if session.in_nested_transaction():  # point de sauvegarde : seule la transaction racine compte
        return
    demande = session.info.get(DEMANDE)
    session.info.pop(NON_GARDEE, None)
    if demande is None or session.info.get(REJEU) or session.info.get(HORS):
        session.info.pop(SUIVI, None)
        return
    if session.new or session.dirty or session.deleted:
        session.flush()
    if session.info.get(HORS):
        session.info.pop(SUIVI, None)
        return
    changements, projets = _changements(session)
    if not _annulable(changements, projets):
        return
    octets = len(json.dumps(changements, separators=(",", ":"))) if len(changements) <= MAX_OBJETS else None
    if octets is None or octets > TAILLE_MAX:
        session.info[NON_GARDEE] = {"raison": "taille", "n": len(changements), "octets": octets}
        return
    projet = next(iter(projets))
    acteur = session.info.get("acteur")
    pile = select(OperationAnnulation).where(OperationAnnulation.projet_id == projet, OperationAnnulation.acteur == acteur)
    with session.no_autoflush:
        derniere = session.scalars(pile.order_by(OperationAnnulation.sequence.desc()).limit(1)).first()
    groupe = demande.get("groupe")
    if groupe and derniere is not None and derniere.etat == "faite" and derniere.groupe == groupe:
        derniere.changements = _fusionner(derniere.changements, changements)
        cle = demande.get("cle") or (derniere.libelle or {}).get("cle_donnee")
        derniere.libelle = libelle(session, derniere.changements, cle) | ({"cle_donnee": cle} if cle else {}) \
            | _origine(demande)
        if not derniere.changements:
            session.delete(derniere)
        return
    session.execute(delete(OperationAnnulation).where(OperationAnnulation.projet_id == projet, OperationAnnulation.acteur == acteur,
                                                      OperationAnnulation.etat == "annulee"))
    page = next((c["page"] for c in changements if c["entite"] in TYPES_PAGE and c["page"]), None) \
        or next((c["page"] for c in changements if c["page"]), None)
    cle = demande.get("cle")
    nouvelle = OperationAnnulation(
        projet_id=projet, acteur=acteur, sequence=(derniere.sequence + 1) if derniere is not None else 1, etat="faite",
        libelle=libelle(session, changements, cle) | ({"cle_donnee": cle} if cle else {}) | _origine(demande),
        page_id=uuid.UUID(page) if page else None, groupe=groupe, client=demande.get("client"), changements=changements)
    session.add(nouvelle)
    session.flush()
    with session.no_autoflush:
        trop = list(session.scalars(select(OperationAnnulation.id).where(
            OperationAnnulation.projet_id == projet, OperationAnnulation.acteur == acteur)
            .order_by(OperationAnnulation.sequence.desc()).offset(PROFONDEUR)))
    if trop:
        session.execute(delete(OperationAnnulation).where(OperationAnnulation.id.in_(trop)))


def _origine(demande: dict[str, Any]) -> dict[str, Any]:
    """`origine` du libellé : `cli` pour une commande (l'éditeur le montre : « Annuler : Fusionner 12 objets (ligne
    de commande) »)."""
    return {"origine": demande["origine"]} if demande.get("origine") else {}


@event.listens_for(Session, "after_commit")
def _apres_commit(session: Session) -> None:
    if session.in_nested_transaction():  # point de sauvegarde : seule la transaction racine compte
        return
    for cle in (HORS, REJEU, SUIVI):
        session.info.pop(cle, None)


@event.listens_for(Session, "after_rollback")
def _oublier(session: Session) -> None:
    if session.in_nested_transaction():  # point de sauvegarde : seule la transaction racine compte
        return
    for cle in (HORS, REJEU, SUIVI):
        session.info.pop(cle, None)


# --- pile ------------------------------------------------------------------------------------------------------


def _a_annuler(session: Session, projet_id, acteur: str) -> OperationAnnulation | None:
    return session.scalars(select(OperationAnnulation).where(
        OperationAnnulation.projet_id == projet_id, OperationAnnulation.acteur == acteur, OperationAnnulation.etat == "faite")
        .order_by(OperationAnnulation.sequence.desc()).limit(1)).first()


def _a_retablir(session: Session, projet_id, acteur: str) -> OperationAnnulation | None:
    return session.scalars(select(OperationAnnulation).where(
        OperationAnnulation.projet_id == projet_id, OperationAnnulation.acteur == acteur, OperationAnnulation.etat == "annulee")
        .order_by(OperationAnnulation.sequence.asc()).limit(1)).first()


INTERNES = frozenset({"cle_donnee", "_appareil"})
"""Clés du libellé gardées pour le serveur, jamais montrées."""


def _libelle_lu(session: Session, lib: dict[str, Any] | None, page_id) -> dict[str, Any]:
    """Libellé montré : sans les clés internes ; en lecture filtrée, sans le repère si la page ou l'appareil touché
    n'est plus lisible (le libellé ne révèle pas un lieu caché)."""
    from tableau.db.acces import vue_de

    lib = lib or {}
    sortie = {k: v for k, v in lib.items() if k not in INTERNES}
    vue = vue_de(session)
    if vue is not None and vue.partielle and (
            (page_id is not None and uuid.UUID(str(page_id)) in vue.pages_cachees)
            or (lib.get("_appareil") and uuid.UUID(lib["_appareil"]) in vue.appareils_caches)):
        sortie.pop("objet", None)
    return sortie


def _page_lue(session: Session, page_id) -> str | None:
    from tableau.db.acces import vue_de

    vue = vue_de(session)
    if page_id is None or (vue is not None and vue.partielle and uuid.UUID(str(page_id)) in vue.pages_cachees):
        return None
    return str(page_id)


def _resume(op: OperationAnnulation | None, session: Session) -> dict[str, Any] | None:
    if op is None:
        return None
    return {"id": str(op.id), "libelle": _libelle_lu(session, op.libelle, op.page_id),
            "page": _page_lue(session, op.page_id), "horodatage": _json(op.horodatage)}


def historique(session: Session, projet_id, acteur: str | None) -> dict[str, Any]:
    """Haut de la pile de l'acteur : ce qu'Annuler et Rétablir feraient (libellés des menus), et sa profondeur."""
    if not acteur:
        return {"annuler": None, "retablir": None, "profondeur": 0, "max": PROFONDEUR}
    n = session.scalar(select(func.count()).select_from(OperationAnnulation).where(
        OperationAnnulation.projet_id == projet_id, OperationAnnulation.acteur == acteur, OperationAnnulation.etat == "faite"))
    return {"annuler": _resume(_a_annuler(session, projet_id, acteur), session),
            "retablir": _resume(_a_retablir(session, projet_id, acteur), session),
            "profondeur": n or 0, "max": PROFONDEUR}


def _charger(session: Session, changements: list[dict[str, Any]]) -> dict[tuple[str, str], Any]:
    """Objets actuels des changements, chargés par paquets de `PAQUET` par table : (entité, id) → objet (absent :
    supprimé depuis)."""
    modeles = _modeles()
    par_table: dict[str, list[uuid.UUID]] = {}
    for c in changements:
        if c["entite"] in modeles:
            par_table.setdefault(c["entite"], []).append(uuid.UUID(c["id"]))
    trouves: dict[tuple[str, str], Any] = {}
    with session.no_autoflush:
        for entite, ids in par_table.items():
            modele = modeles[entite]
            for i in range(0, len(ids), PAQUET):
                for obj in session.scalars(select(modele).where(modele.id.in_(ids[i:i + PAQUET]))):
                    trouves[(entite, str(obj.id))] = obj
    return trouves


def _conflit(session: Session, op: OperationAnnulation, attendu: str,
             actuels: dict[tuple[str, str], Any] | None = None) -> tuple[dict[str, Any], str | None] | None:
    """Premier objet qui n'est pas dans l'état `attendu` (`avant` ou `apres`) de l'opération, et qui l'a changé."""
    modeles = _modeles()
    if actuels is None:
        actuels = _charger(session, op.changements)
    colonnes_de: dict[str, dict[str, Any]] = {}
    for c in op.changements:
        modele = modeles.get(c["entite"])
        if modele is None:
            return c, None
        cible = c[attendu]
        obj = actuels.get((c["entite"], c["id"]))
        if cible is None:
            if obj is not None:
                return c, obj.modifie_par
            continue
        if obj is None:
            return c, None
        if c["entite"] not in colonnes_de:
            colonnes_de[c["entite"]] = {a.key: a.columns[0] for a in inspect(modele).column_attrs}
        colonnes = colonnes_de[c["entite"]]
        actuel = _comparables(colonnes, _etat(obj))
        voulu = _comparables(colonnes, cible)
        if c["avant"] is not None and c["apres"] is not None:  # seules les colonnes que l'opération a changées
            changees = _cles_changees(c)
            actuel = {k: v for k, v in actuel.items() if k in changees}
            voulu = {k: v for k, v in voulu.items() if k in changees}
        if actuel != voulu:
            return c, obj.modifie_par
    return None


def _dependant_hors_operation(session: Session, op: OperationAnnulation, vers: str) -> tuple[str, Any, str | None] | None:
    """Premier objet tracé qui se réfère (clé étrangère) à un objet que le rejeu supprimerait, sans figurer lui-même
    dans l'opération : (table, id, auteur). Supprimer emporterait (cascade de l'ORM ou `ondelete`) ou modifierait ce
    qu'un autre a rattaché depuis — la page créée où un autre a posé -K1 : c'est un conflit, rien n'est supprimé."""
    depuis = "apres" if vers == "avant" else "avant"
    a_supprimer: dict[str, list[uuid.UUID]] = {}
    for c in op.changements:
        if c[depuis] is not None and c[vers] is None:
            a_supprimer.setdefault(c["entite"], []).append(uuid.UUID(c["id"]))
    if not a_supprimer:
        return None
    dans_op = {(c["entite"], c["id"]) for c in op.changements}
    modeles = _modeles()
    with session.no_autoflush:
        for table in Base.metadata.sorted_tables:
            if table.name not in modeles:  # tables non tracées (journal, pile d'annulation…) : pas des dépendants
                continue
            for fk in table.foreign_keys:
                ids = a_supprimer.get(fk.column.table.name)
                if not ids or fk.column.name != "id":
                    continue
                for i in range(0, len(ids), PAQUET):
                    for rid, auteur in session.execute(select(table.c.id, table.c.modifie_par)
                                                       .where(fk.parent.in_(ids[i:i + PAQUET]))):
                        if (table.name, str(rid)) not in dans_op:
                            return table.name, rid, auteur
    return None


def _ordre(entite: str) -> int:
    tables = list(Base.metadata.sorted_tables)
    return next((i for i, t in enumerate(tables) if t.name == entite), len(tables))


def _auto_reference(entite: str) -> list[str]:
    """Colonnes de la table qui se réfèrent à elle-même (appareil principal, fonction parente…)."""
    table = Base.metadata.tables.get(entite)
    if table is None:
        return []
    return [fk.parent.name for fk in table.foreign_keys if fk.column.table is table]


def _ordre_dans_table(liste: list[dict[str, Any]], etat: str) -> list[dict[str, Any]]:
    """Lignes d'une table qui se réfère à elle-même, parents d'abord (selon l'état `etat` de chaque ligne)."""
    if not liste:
        return liste
    colonnes = _auto_reference(liste[0]["entite"])
    if not colonnes:
        return liste
    restants = {c["id"]: c for c in liste}
    sortie: list[dict[str, Any]] = []
    while restants:
        prets = [c for c in restants.values()
                 if not any((v := (c[etat] or {}).get(k)) and str(v) in restants and str(v) != c["id"] for k in colonnes)]
        if not prets:  # cycle : l'ordre gardé
            prets = list(restants.values())
        for c in prets:
            sortie.append(c)
            del restants[c["id"]]
    return sortie


def _par_table(changements: list[dict[str, Any]], inverse: bool) -> list[list[dict[str, Any]]]:
    tables: dict[str, list[dict[str, Any]]] = {}
    for c in changements:
        tables.setdefault(c["entite"], []).append(c)
    return [tables[t] for t in sorted(tables, key=lambda t: -_ordre(t) if inverse else _ordre(t))]


def _marque(session: Session, etat) -> bool:
    """Objet déjà marqué à supprimer dans ce flush (par une cascade de l'ORM)."""
    return etat in session._deleted  # noqa: SLF001  (`session.deleted` recopie l'ensemble à chaque appel)


def _appliquer(session: Session, changements: list[dict[str, Any]], vers: str,
               actuels: dict[tuple[str, str], Any] | None = None) -> None:
    """Met chaque objet dans son état `vers` (`avant` : annuler, `apres` : rétablir) : objets recréés (parents
    d'abord), remis, puis supprimés (enfants d'abord). Un flush par table (objet par objet dans une table qui se
    réfère à elle-même)."""
    modeles = _modeles()
    depuis = "apres" if vers == "avant" else "avant"
    if actuels is None:
        actuels = _charger(session, changements)
    recrees = [c for c in changements if c[depuis] is None and c[vers] is not None]
    remis = [c for c in changements if c[depuis] is not None and c[vers] is not None]
    supprimes = [c for c in changements if c[depuis] is not None and c[vers] is None]
    for lot in _par_table(recrees, inverse=False):
        modele = modeles[lot[0]["entite"]]
        colonnes = {a.key: a.columns[0] for a in inspect(modele).column_attrs}
        un_par_un = bool(_auto_reference(lot[0]["entite"]))
        for c in _ordre_dans_table(lot, vers):
            obj = modele()
            for k, v in c[vers].items():
                if k in colonnes:
                    setattr(obj, k, _valeur(colonnes[k], v))
            session.add(obj)
            if un_par_un:
                session.flush()
        session.flush()
    for c in remis:
        modele = modeles[c["entite"]]
        colonnes = {a.key: a.columns[0] for a in inspect(modele).column_attrs}
        obj = actuels.get((c["entite"], c["id"])) or session.get(modele, uuid.UUID(c["id"]))
        for k in _cles_changees(c):
            if k in colonnes:
                setattr(obj, k, _valeur(colonnes[k], c[vers].get(k)))
    session.flush()
    for lot in _par_table(supprimes, inverse=True):
        modele = modeles[lot[0]["entite"]]
        un_par_un = bool(_auto_reference(lot[0]["entite"]))
        for c in reversed(_ordre_dans_table(lot, depuis)):  # enfants d'abord
            obj = actuels.get((c["entite"], c["id"]))
            if obj is None:
                obj = session.get(modele, uuid.UUID(c["id"]))
            # (`session.deleted` se recalcule à chaque appel : l'état de l'objet, pour des milliers d'objets)
            if obj is not None and not (etat := inspect(obj)).was_deleted and not etat.deleted \
                    and etat.key is not None and not _marque(session, etat):
                session.delete(obj)
                if un_par_un:
                    session.flush()
        session.flush()
    session.expire_all()


def _controler_lecture(session: Session, op: OperationAnnulation, objets) -> None:
    """Refus (`OperationIllisible`) si l'utilisateur ne lit plus le projet, ou, s'il ne le lit qu'en partie
    (rôles limités à des structures), un des objets."""
    from tableau.db.acces import lecture_partielle, lisible
    from tableau.db.projets import Projet

    with session.no_autoflush:
        projet = session.get(Projet, op.projet_id)
        if projet is None or not lisible(session, projet):
            raise OperationIllisible(op)
        if not lecture_partielle(session, op.projet_id):
            return
        for obj in objets:
            if obj is not None and obj.__tablename__ != "projet" and not lisible(session, obj):
                raise OperationIllisible(op)


def _rejouer(session: Session, op: OperationAnnulation, vers: str, etat: str) -> OperationAnnulation:
    attendu = "apres" if vers == "avant" else "avant"
    actuels = _charger(session, op.changements)
    trouve = _conflit(session, op, attendu, actuels)
    if trouve is not None:
        c, auteur = trouve
        texte = msg("annulation.conflit_auteur", auteur=auteur) if auteur else msg("annulation.conflit")
        raise ConflitAnnulation(texte, op, auteur)
    if (dependant := _dependant_hors_operation(session, op, vers)) is not None:
        auteur = dependant[2]
        texte = msg("annulation.conflit_auteur", auteur=auteur) if auteur else msg("annulation.conflit")
        raise ConflitAnnulation(texte, op, auteur)
    _controler_lecture(session, op, actuels.values())
    session.info[REJEU] = True  # jusqu'au commit : rien de cette requête ne devient une opération
    point = session.begin_nested()
    try:
        _appliquer(session, op.changements, vers, actuels)
        apres = _charger(session, [c for c in op.changements if c[vers] is not None])
        _controler_lecture(session, op, apres.values())
    except BaseException:
        point.rollback()
        session.expire_all()
        raise
    point.commit()
    op.etat = etat
    return op


def annuler(session: Session, projet_id, acteur: str) -> OperationAnnulation:
    op = _a_annuler(session, projet_id, acteur)
    if op is None:
        raise ErreurAnnulation(msg("annulation.rien_a_annuler"))
    return _rejouer(session, op, "avant", "annulee")


def retablir(session: Session, projet_id, acteur: str) -> OperationAnnulation:
    op = _a_retablir(session, projet_id, acteur)
    if op is None:
        raise ErreurAnnulation(msg("annulation.rien_a_retablir"))
    return _rejouer(session, op, "apres", "faite")


def oublier_jusqua(session: Session, op: OperationAnnulation) -> int:
    """Conflit : l'opération et tout ce qui est plus ancien dans la pile de son auteur ne s'annulent plus ; ce qui était
    à rétablir non plus."""
    n = session.execute(delete(OperationAnnulation).where(
        OperationAnnulation.projet_id == op.projet_id, OperationAnnulation.acteur == op.acteur,
        (OperationAnnulation.sequence <= op.sequence) | (OperationAnnulation.etat == "annulee"))).rowcount
    return n or 0


# --- pile entière et libellés hors de l'éditeur ----------------------------------------------------------------

VERBES = ("ajouter", "supprimer", "deplacer", "pivoter", "modifier", "coller", "couper", "dupliquer", "renommer",
          "fusionner", "importer", "numeroter", "copier", "echanger", "nouvelle_fonction")
"""Verbes des libellés (`annulation.verbe.<cle>` au catalogue, `op_<cle>` dans l'éditeur) ; un autre : « Modifier »."""


def operations(session: Session, projet_id, acteur: str | None) -> list[dict[str, Any]]:
    """Pile entière de l'acteur dans ce projet, de la plus récente à la plus ancienne (`etat` : `faite`, à annuler ;
    `annulee`, à rétablir), sans lire l'état gardé des objets (`changements`, qui peut être gros)."""
    if not acteur:
        return []
    o = OperationAnnulation
    lignes = session.execute(select(o.id, o.sequence, o.etat, o.libelle, o.page_id, o.horodatage).where(
        o.projet_id == projet_id, o.acteur == acteur).order_by(o.sequence.desc())).all()
    return [{"id": str(i), "sequence": n, "etat": etat, "libelle": _libelle_lu(session, lib, page),
             "page": _page_lue(session, page), "horodatage": _json(h)} for i, n, etat, lib, page, h in lignes]


def texte_operation(lib: dict[str, Any]):
    """Libellé dans la langue d'affichage (ligne de commande), comme l'éditeur : « Déplacer -K1 », « Fusionner 12
    objets (ligne de commande) »."""
    cle = lib.get("cle")
    verbe = msg(f"annulation.verbe.{cle if cle in VERBES else 'modifier'}")
    type_ = lib.get("type")
    if type_ == "page":
        quoi = msg("annulation.quoi.page", page=lib.get("objet") or "")
    elif lib.get("objet"):
        quoi = lib["objet"]
    elif type_:
        quoi = msg(f"annulation.type.{type_}") if type_ in set(TYPES_PAGE.values()) else msg("annulation.type.autre")
    elif lib.get("n"):
        quoi = msg("annulation.quoi.n", n=lib["n"])
    else:
        quoi = None
    texte = msg("annulation.libelle", verbe=verbe, quoi=quoi) if quoi is not None else verbe
    return msg("annulation.libelle_cli", texte=texte) if lib.get("origine") == "cli" else texte
