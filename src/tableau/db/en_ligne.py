"""Vérification en ligne pendant la saisie, comme l'« Online-Prüfung » d'EPLAN.

Les schémas de vérification d'EPLAN marquent chaque règle « hors ligne » (au contrôle du projet)
et/ou « en ligne » (à la saisie). Même principe ici : une règle du schéma du projet réglée avec
`mode: [en_ligne]` (ou les deux) est vérifiée **à chaque écriture**, sur la **portée touchée
seulement**, sans recalculer le projet :

* le journal (`tableau.db.journal`, point commun de toutes les écritures) note avant chaque flush
  les objets touchés (`noter`) ;
* au commit, `verifier` en tire les appareils et les pages concernés (un appareil touché, ses
  fonctions, ses articles, ses points ; une page touchée, ce qui y est posé) et n'y calcule que les
  règles que le catalogue dit vérifiables en ligne (`tableau.regles.VERIFIABLES_EN_LIGNE`) ;
* un constat de gravité `erreur` **refuse la saisie** (`ErreurEnLigne`, le commit n'a pas lieu),
  comme l'option « empêcher » d'EPLAN, sauf s'il est marqué traité (`tableau.db.messages`) ;
  un avertissement ou une info est accepté et **signalé** : la liste reste dans
  `session.info[CONSTATS]` après le commit (CLI : affichée après la commande ; API : en-tête
  `X-Tableau-Constats` ; éditeur : bandeau et marque sur l'objet fautif).

Certaines **règles globales** se vérifient aussi en ligne, sur un **périmètre** tiré de l'écriture et
jamais sur le projet entier (`tableau.regles.EN_LIGNE_GLOBALES`) :

* potentiels, liaisons et câbles (`EN_LIGNE_SCHEMA`) : le schéma est calculé sur les seules pages
  touchées (celles où les appareils touchés sont représentés comprises), leurs voisines par un renvoi
  d'interruption, et toutes les pages des câbles qui y sont dessinés ; seuls ces câbles sont calculés,
  et seuls les constats qui citent une page ou un appareil du périmètre sont gardés. Un potentiel qui
  traverse d'autres pages n'y est vu qu'en partie : le contrôle du projet reste la référence. Rien
  n'est calculé si l'écriture ne touche aucune page de schéma (propriété d'un appareil non placé…) ;
* doublons entre cartes d'automate (`EN_LIGNE_AUTOMATE`) : la carte touchée est comparée aux cartes
  de sa station et de ses bus ;
* un **renommage de structure** (`=A1` → `=A2`) change le repère de tous ses appareils sans les
  toucher : ils sont revérifiés pour les règles du repère (syntaxe, lettre, doublon), en une passe.

Restent hors ligne les règles qui demandent le projet entier : point non raccordé, renvoi orphelin,
clés de potentiel, topologie de bus, nomenclature…
"""

from __future__ import annotations

import re
import uuid
from collections.abc import Iterable

from sqlalchemy import event, inspect
from sqlalchemy.orm import Session

from tableau.constats import Constat, Gravite, msg
from tableau.db.depot import ErreurDepot

TOUCHES = "en_ligne.touches"
CONSTATS = "en_ligne.constats"
"""Clé de `session.info` : constats en ligne du dernier commit (non traités), à signaler."""


class ErreurEnLigne(ErreurDepot):
    """Saisie refusée par une règle en ligne de gravité `erreur` (le commit n'a pas eu lieu)."""


class _Touches:
    __slots__ = ("objets", "appareils", "pages", "codes_changes")

    def __init__(self) -> None:
        self.objets: list = []
        """Objets créés ou modifiés (résolus au commit, quand leurs liens sont posés)."""
        self.codes_changes: set[uuid.UUID] = set()
        """Repères de structure renommés (leur code a changé)."""
        self.appareils: set[uuid.UUID] = set()
        self.pages: set[uuid.UUID] = set()
        """Identifiants relevés sur les objets supprimés (ils ne sont plus lisibles au commit)."""


def noter(session: Session, nouveaux: Iterable, modifies: Iterable, supprimes: Iterable) -> None:
    """Appelé par le journal avant chaque flush : retient ce que l'écriture touche."""
    t = session.info.get(TOUCHES)
    if t is None:
        t = session.info[TOUCHES] = _Touches()
    t.objets.extend(nouveaux)
    t.objets.extend(modifies)
    from tableau.db.projets import RepereStructure

    for obj in modifies:
        if isinstance(obj, RepereStructure) and inspect(obj).attrs.code.history.has_changes():
            t.codes_changes.add(obj.id)
    for obj in supprimes:
        ap, page = _ids_supprime(obj)
        if ap is not None:
            t.appareils.add(ap)
        if page is not None:
            t.pages.add(page)


def _ids_supprime(obj) -> tuple[uuid.UUID | None, uuid.UUID | None]:
    """Appareil et page d'un objet supprimé : un appareil supprimé n'a plus rien à vérifier, une
    fonction supprimée fait revérifier son appareil, un symbole supprimé sa page."""
    from tableau.db.projets import Appareil, Fonction

    if isinstance(obj, Appareil):
        return None, None
    from tableau.db.projets import LiaisonBus

    if isinstance(obj, LiaisonBus):  # liaison de bus retirée : la carte du port A (celle qui la contrôle)
        f = obj.port_a
        return (f.appareil_id if f is not None else None), None
    ap = obj.appareil_id if isinstance(obj, Fonction) else None
    if ap is None and isinstance(getattr(obj, "fonction_id", None), uuid.UUID):
        f = getattr(obj, "fonction", None)
        ap = f.appareil_id if f is not None else None
    page = getattr(obj, "page_id", None)
    return ap, page if isinstance(page, uuid.UUID) else None


def _portee(session: Session, t: _Touches):
    """Appareils, pages et structures renommées touchés, par projet."""
    from tableau.db.projets import Appareil, Fonction, LiaisonBus, RepereStructure
    from tableau.db.schemas import Page

    appareils: dict[uuid.UUID, Appareil] = {}
    pages: dict[uuid.UUID, Page] = {}
    structures: dict[uuid.UUID, RepereStructure] = {}
    for obj in t.objets:
        etat = inspect(obj)
        if etat.deleted or etat.detached or etat.was_deleted:
            continue
        if isinstance(obj, RepereStructure):
            if obj.id in t.codes_changes:
                structures[obj.id] = obj
            continue
        if isinstance(obj, Appareil):
            appareils[obj.id] = obj
        elif isinstance(obj, Fonction):
            if obj.appareil is not None:
                appareils[obj.appareil.id] = obj.appareil
        elif isinstance(f := getattr(obj, "fonction", None), Fonction) and f.appareil is not None:
            appareils[f.appareil.id] = f.appareil
        elif isinstance(obj, LiaisonBus):  # liaison de bus : les cartes de ses deux ports
            for f in (obj.port_a, obj.port_b):
                if f is not None and f.appareil is not None:
                    appareils[f.appareil.id] = f.appareil
        if isinstance(obj, Page):
            pages[obj.id] = obj
        elif isinstance(p := getattr(obj, "page", None), Page):
            pages[p.id] = p
    for i in t.appareils - appareils.keys():
        if (ap := session.get(Appareil, i)) is not None:
            appareils[i] = ap
    for i in t.pages - pages.keys():
        if (p := session.get(Page, i)) is not None:
            pages[i] = p
    par_projet: dict[uuid.UUID, tuple[list, list, list]] = {}
    for ap in appareils.values():
        par_projet.setdefault(ap.projet_id, ([], [], []))[0].append(ap)
    for p in pages.values():
        par_projet.setdefault(p.projet_id, ([], [], []))[1].append(p)
    for r in structures.values():
        par_projet.setdefault(r.projet_id, ([], [], []))[2].append(r)
    return par_projet


def constats_locaux(session: Session, projet, appareils: Iterable, pages: Iterable) -> list[Constat]:
    """Constats des règles de portée locale, sur ces appareils et ces pages seulement (mêmes messages
    que le contrôle du projet, pour qu'un message traité le reste)."""
    from tableau.db.controles import controler_appareils
    from tableau.db.depot_automates import controler_carte
    from tableau.db.depot_cables import controler_cable
    from tableau.db.depot_fiches import controler_appariement, controler_broches
    from tableau.db.depot_implantation import controler_page_implantation
    from tableau.db.depot_projets import moteur_projet
    from tableau.db.depot_schemas import constats_lignes_liaison, controler_placements
    from tableau.db.depot_vues_ensemble import controler_representations

    moteur = moteur_projet(projet)
    appareils = sorted(appareils, key=lambda a: a.repere)
    pages = {p.id: p for p in pages}
    c = controler_appareils(session, projet, appareils)
    for ap in appareils:
        c += controler_broches(ap)
        c += controler_appariement(ap)
        c += controler_representations(ap)
        c += controler_cable(ap)
        c += controler_carte(moteur, ap)
        for f in ap.fonctions:  # un point retiré à une fonction placée : le port de son symbole
            for pl in f.placements:
                pages.setdefault(pl.page_id, pl.page)
    from tableau.db.depot_macros import controler_bords_macro

    for page in pages.values():
        c += controler_page_implantation(page) if page.type == "implantation" else controler_placements(page)
        c += constats_lignes_liaison(page)
        c += controler_bords_macro(page)
    from tableau.db.depot_3d import controler_lieux

    c += controler_lieux(session, [p for p in pages.values() if p.type == "implantation"])  # modèle 3D du lieu de montage
    return c


def _appareils_des_structures(session: Session, projet, structures: Iterable) -> list:
    """Appareils d'une ou de plusieurs structures (toute colonne d'aspect), avec leurs fonctions, en deux requêtes."""
    from sqlalchemy import or_, select
    from sqlalchemy.orm import selectinload

    from tableau.db.projets import COLONNES_ASPECT, Appareil

    ids = [r.id for r in structures]
    colonnes = [getattr(Appareil, f"{c}_id") for c in COLONNES_ASPECT.values() if hasattr(Appareil, f"{c}_id")]
    if not ids or not colonnes:
        return []
    return list(session.scalars(select(Appareil).where(Appareil.projet_id == projet.id, or_(*(c.in_(ids) for c in colonnes)))
                                .options(selectinload(Appareil.fonctions))).unique())


def perimetre_schema(session: Session, appareils: Iterable, pages: Iterable):
    """Périmètre du calcul restreint des règles globales du schéma : `(pages, câbles, pages vérifiées, repères)`.

    Pages vérifiées : les pages de schéma touchées et celles où les appareils touchés sont représentés. Pages
    calculées : celles-ci, leurs voisines par un renvoi d'interruption (même clé) et toutes les pages des câbles
    qui y sont dessinés (ou touchés). Repères : les appareils touchés et ceux représentés sur les pages vérifiées."""
    from sqlalchemy import select

    from tableau.db.schemas import Interruption, Page

    verifiees: dict[uuid.UUID, Page] = {p.id: p for p in pages if p.type != "implantation"}
    cables: set[uuid.UUID] = set()
    reperes: set[str] = set()
    for ap in appareils:
        reperes.add(ap.repere)
        for f in ap.fonctions:
            for r in (*f.placements, *f.boites_noires, *f.definitions_cable, *f.blindages):
                verifiees.setdefault(r.page_id, r.page)
            if f.type == "definition_cable":
                cables.add(ap.id)
    if not verifiees:
        return None
    calcul = dict(verifiees)
    for page in verifiees.values():
        for f in (*(pl.fonction for pl in page.placements), *(b.fonction for b in page.boites_noires)):
            reperes.add(f.appareil.repere)
        for d in (*page.definitions_cable, *page.blindages):
            cables.add(d.fonction.appareil_id)
            reperes.add(d.fonction.appareil.repere)
    cles = {i.cle for p in verifiees.values() for i in p.interruptions}
    if cles:
        projet_id = next(iter(verifiees.values())).projet_id
        for i in session.scalars(select(Interruption).join(Page, Interruption.page_id == Page.id)
                                 .where(Page.projet_id == projet_id, Interruption.cle.in_(cles))):
            calcul.setdefault(i.page_id, i.page)
    from tableau.db.projets import Appareil

    for cid in cables:
        cable = session.get(Appareil, cid)
        for f in cable.fonctions:
            for r in (*f.definitions_cable, *f.blindages, *f.placements, *f.boites_noires):
                calcul.setdefault(r.page_id, r.page)
    return list(calcul.values()), cables, verifiees, reperes


_SEPARATEURS = re.compile(r"\s*(?:→|,|;)\s*")


def _cite(objet: str | None, noms_pages: set[str], reperes: set[str]) -> bool:
    """Le constat cite-t-il une page vérifiée (`=A1+S01/2.3`) ou un appareil du périmètre (`=A1+S01-K1:13`) ?"""
    for morceau in _SEPARATEURS.split(objet or ""):
        if morceau.split(":")[0] in reperes or morceau.rsplit(".", 1)[0] in noms_pages or morceau in noms_pages:
            return True
    return False


def _precharger(session: Session, projet) -> list:
    """Appareils du projet, leurs fonctions, leurs points et leurs représentations en quelques requêtes (au lieu
    d'une par objet) : le calcul restreint parcourt encore la liste des appareils (vues d'ensemble, câbles, image
    des contacts) même s'il ne lit que les pages du périmètre."""
    from sqlalchemy import select
    from sqlalchemy.orm import selectinload

    from tableau.db.projets import Appareil, Fonction
    from tableau.db.schemas import Page

    fonctions = selectinload(Appareil.fonctions)
    return [*session.scalars(select(Appareil).where(Appareil.projet_id == projet.id).options(
        selectinload(Appareil.ponts),
        fonctions.selectinload(Fonction.points), fonctions.selectinload(Fonction.placements),
        fonctions.selectinload(Fonction.boites_noires), fonctions.selectinload(Fonction.definitions_cable),
        fonctions.selectinload(Fonction.blindages), fonctions.selectinload(Fonction.articles),
        fonctions.selectinload(Fonction.definition))).unique(),
        *session.scalars(select(Page).where(Page.projet_id == projet.id))]


def constats_schema(session: Session, projet, appareils: Iterable, pages: Iterable) -> list[Constat]:
    """Règles globales du schéma (potentiels, liaisons, câbles) sur le périmètre de l'écriture, jamais sur le projet."""
    from tableau.db.depot_schemas import calculer_schema, nom_page
    from tableau.regles import EN_LIGNE_SCHEMA

    perimetre = perimetre_schema(session, appareils, pages)
    if perimetre is None:
        return []
    calcul, cables, verifiees, reperes = perimetre
    gardes = _precharger(session, projet)  # gardés en mémoire pendant le calcul (la session ne les retient pas)
    sc = calculer_schema(session, projet, perimetre=(calcul, cables))
    del gardes
    noms = {nom_page(p) for p in verifiees.values()}
    return [c for c in sc.constats if c.regle in EN_LIGNE_SCHEMA
            and (c.regle.startswith("cable.") or _cite(c.objet, noms, reperes))]


def constats_cartes(session: Session, projet, appareils: Iterable) -> list[Constat]:
    """Doublons entre cartes d'automate, pour les cartes touchées (comparées à leur station et à leurs bus)."""
    from tableau.db.depot_automates import cartes_voisines, doublons_cartes

    touchees = {ap.id for ap in appareils}
    voisines = cartes_voisines(session, projet, appareils)
    if not voisines:
        return []
    return [c for c, cartes_ in doublons_cartes(voisines) if cartes_ & touchees]


def verifier_projet(session: Session, projet, appareils: Iterable, pages: Iterable,
                    structures: Iterable = ()) -> list[Constat]:
    """Constats en ligne (schéma de vérification du projet appliqué, en mode `en_ligne`), non traités."""
    from tableau.db.controles import controler_reperes, controles_du_projet
    from tableau.db.messages import non_traites
    from tableau.regles import EN_LIGNE_AUTOMATE, EN_LIGNE_SCHEMA

    controles = controles_du_projet(projet)[0]
    if not controles.regles_en_ligne:
        return []
    appareils, pages = list(appareils), list(pages)
    c = constats_locaux(session, projet, appareils, pages)
    if controles.regles_en_ligne & EN_LIGNE_SCHEMA:
        c += constats_schema(session, projet, appareils, pages)
    if controles.regles_en_ligne & EN_LIGNE_AUTOMATE:
        c += constats_cartes(session, projet, appareils)
    if structures:
        c += controler_reperes(session, projet, _appareils_des_structures(session, projet, structures))
    retenus, vus = [], set()
    for x in controles.appliquer(c, mode="en_ligne"):
        cle = (x.gravite, x.regle, x.message, x.objet)
        if cle not in vus:
            vus.add(cle)
            retenus.append(x)
    return non_traites(session, projet, retenus) if retenus else []


def verifier(session: Session) -> list[Constat]:
    """Vérification en ligne de ce que la transaction a touché ; une erreur refuse la saisie."""
    from tableau.db.projets import Projet

    t = session.info.pop(TOUCHES, None)
    if t is None:
        return []
    constats: list[Constat] = []
    for projet_id, (appareils, pages, structures) in _portee(session, t).items():
        projet = session.get(Projet, projet_id)
        if projet is not None:
            constats += verifier_projet(session, projet, appareils, pages, structures)
    bloquants = [c for c in constats if c.gravite is Gravite.ERREUR]
    if bloquants:
        b = bloquants[0]
        refus = (msg("en_ligne.refus_objet", objet=b.objet, message=b.message) if b.objet
                 else msg("en_ligne.refus", message=b.message))
        raise ErreurEnLigne(refus,
                            bloquants + [c for c in constats if c.gravite is not Gravite.ERREUR])
    return constats


@event.listens_for(Session, "before_commit")
def _avant_commit(session: Session) -> None:
    if session.in_nested_transaction():  # point de sauvegarde : seule la transaction racine compte
        return
    session.info[CONSTATS] = []
    if TOUCHES not in session.info and not (session.new or session.dirty or session.deleted):
        return
    session.flush()
    session.info[CONSTATS] = verifier(session)


@event.listens_for(Session, "after_rollback")
def _apres_annulation(session: Session) -> None:
    if session.in_nested_transaction():  # point de sauvegarde : seule la transaction racine compte
        return
    session.info.pop(TOUCHES, None)


def constats_signales(session: Session) -> list[Constat]:
    """Constats en ligne du dernier commit (avertissements et infos acceptés)."""
    return list(session.info.get(CONSTATS, []))


__all__ = ["CONSTATS", "ErreurEnLigne", "constats_cartes", "constats_locaux", "constats_schema", "perimetre_schema", "constats_signales", "noter", "verifier", "verifier_projet"]
