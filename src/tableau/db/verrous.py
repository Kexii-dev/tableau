"""Verrous d'écriture sur un projet, une page ou un appareil (modèle §9), comme ceux d'EPLAN.

EPLAN verrouille ce qui est ouvert en écriture : le projet entier en monoposte, les objets
ouverts (pages, appareils) en multi-utilisateur ; un verrou abandonné (poste éteint) se reprend.
Même principe ici :

* un verrou porte sur un **projet**, une **page** ou un **appareil** isolé (bornier, câble et fiche
  sont des appareils), avec son **détenteur** et l'heure de prise. EPLAN réserve de même l'objet
  qu'on modifie : ses propriétés restent lisibles par les autres, pas modifiables, jusqu'à la fin de
  l'édition (eplan.help, *Datensperren* du mode multi-utilisateur) ;
* le verrou d'un appareil couvre tout ce qui en dépend : ses fonctions, points, articles, bornes,
  ponts, conducteurs et leurs affectations, les liaisons de bus de ses ports, et ses représentations **sur toutes les pages**
  (symboles, boîtes noires, traits de câble, blindages, implantation : chaque article placé et les
  accessoires de rail posés depuis la liste d'accessoires de ses articles) ;
* il **expire** (`DUREE_DEFAUT`, prolongé à chaque écriture du détenteur) : passé ce délai, un
  autre le reprend sans rien forcer — c'est le verrou abandonné ;
* `verrou.forcer` permet de reprendre un verrou **vivant** d'un autre (administration) ;
* toute écriture d'une entité de projet est refusée si le projet ou sa page est verrouillé par un
  autre : le contrôle est posé dans le journal (`before_flush`), donc impossible à oublier, et
  `verifier_modifiable` le rappelle à la pose d'un objet de schéma, pour un refus plus parlant.

Prendre ou rendre un verrou n'est pas une modification du projet : `Verrou` est hors du journal
et se manipule depuis une session de lecture (l'éditeur verrouille une page avant d'écrire).
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from tableau.constats import msg
from tableau.db.base import horodatage, maintenant
from tableau.db.depot import ErreurDepot
from tableau.db.modeles import Verrou

DUREE_DEFAUT = timedelta(minutes=30)
DUREE_MAX = timedelta(hours=24)
"""Un verrou se prend pour une journée au plus : il se prolonge en le reprenant, il n'immobilise pas le projet pour des
années."""


def duree_minutes(minutes: float | None) -> timedelta | None:
    """Durée de verrou saisie en minutes (None : la durée par défaut) ; hors de 1 min à `DUREE_MAX` : refus."""
    if minutes is None:
        return None
    if not (1 <= minutes <= DUREE_MAX.total_seconds() / 60):  # nan compris
        raise ErreurDepot(msg("refus.verrous.duree", minutes=minutes, valeur=int(DUREE_MAX.total_seconds() // 60)))
    return timedelta(minutes=minutes)
PORTEES = ("projet", "page", "appareil")


class ErreurVerrou(ErreurDepot):
    """Objet verrouillé par un autre (c'est une erreur de dépôt : refus propre partout).
    `detenteur` nomme qui le tient (l'éditeur l'affiche en lecture seule), `cible` ce qui est verrouillé
    (« page =A1+S01/1 ») et `pris_le` depuis quand (l'éditeur l'affiche en heure locale)."""

    def __init__(self, message: str, detenteur: str | None = None, cible: str | None = None, pris_le=None,
                 portee: str | None = None, cible_id: uuid.UUID | None = None) -> None:
        super().__init__(message)
        self.detenteur = detenteur
        self.cible = cible
        self.pris_le = pris_le
        self.portee = portee
        """`projet`, `page` ou `appareil` : avec `cible_id`, de quoi reprendre le verrou (dialogue de conflit de l'éditeur)."""
        self.cible_id = cible_id


@dataclass(frozen=True, slots=True)
class Detention:
    portee: str
    cible_id: uuid.UUID
    detenteur: str
    depuis: str
    expire: bool


def _cible(objet) -> tuple[str, uuid.UUID, uuid.UUID]:
    """(portée, id de la cible, id du projet) d'un projet, d'une page ou d'un appareil."""
    from tableau.db.projets import Appareil, Projet
    from tableau.db.schemas import Page

    if isinstance(objet, Projet):
        return "projet", objet.id, objet.id
    if isinstance(objet, Page):
        return "page", objet.id, objet.projet_id
    if isinstance(objet, Appareil):
        return "appareil", objet.id, objet.projet_id
    raise ErreurVerrou(msg("refus.verrous.cible", name__=type(objet).__name__))


def expire(v: Verrou, le=None) -> bool:
    t = le or maintenant()
    expire_le = v.expire_le if v.expire_le.tzinfo else v.expire_le.replace(tzinfo=t.tzinfo)
    return expire_le <= t


def verrou_de(session: Session, portee: str, cible_id: uuid.UUID) -> Verrou | None:
    return session.scalar(select(Verrou).where(Verrou.portee == portee, Verrou.cible_id == cible_id))


def verrous_du_projet(session: Session, projet) -> list[Verrou]:
    return list(session.scalars(select(Verrou).where(Verrou.projet_id == projet.id).order_by(Verrou.pris_le)))


CIBLES_FEMININES = ("verrou.cible.page", "verrou.cible.fiche")
"""Noms de cible au féminin : « page … verrouillée », accord du message en français."""


def feminin(quoi) -> bool:
    """La cible nommée par `nom_cible` est-elle au féminin (accord en français) ?"""
    return getattr(quoi, "gabarit", None) in CIBLES_FEMININES


def _texte(v: Verrou, quoi: str, suite: str = "") -> str:
    gabarit = "refus.verrous.verrouillee" if feminin(quoi) else "refus.verrous.verrouille"
    return msg(gabarit, quoi=quoi, detenteur=v.detenteur, depuis=f"{v.pris_le:%Y-%m-%d %H:%M}", suite=suite)


def prendre(session: Session, objet, acteur: str | None = None, duree: timedelta | None = None,
            forcer: bool = False, note: str | None = None) -> Verrou:
    """Prend (ou prolonge) le verrou. Refuse si un autre le détient et qu'il n'a pas expiré ;
    `forcer` exige le droit `verrou.forcer`."""
    from tableau.db.acces import verifier_droit

    acteur = acteur or session.info.get("acteur") or ""
    if not acteur:
        raise ErreurVerrou(msg("refus.verrous.prendre"))
    portee, cible_id, projet_id = _cible(objet)
    verifier_droit(session, "projet.ecrire", "verrouiller en écriture", objet)  # un lecteur ne verrouille pas
    duree = duree or DUREE_DEFAUT
    if duree > DUREE_MAX:
        duree_minutes(duree.total_seconds() / 60)  # refus (les saisies passent par `duree_minutes`)
    t = maintenant()
    v = verrou_de(session, portee, cible_id)
    if v is not None and v.detenteur != acteur and not expire(v, t):
        if not forcer:
            quoi = nom_cible(session, portee, cible_id)
            raise ErreurVerrou(_texte(v, quoi, msg("refus.verrous.verrouille.reprise")), v.detenteur, quoi, v.pris_le, portee, cible_id)
        verifier_droit(session, "verrou.forcer", _texte(v, nom_cible(session, portee, cible_id)), objet)
    if v is None:
        v = Verrou(portee=portee, cible_id=cible_id, projet_id=projet_id, detenteur=acteur,
                   pris_le=t, expire_le=t + duree, note=note)
        session.add(v)
    else:
        if v.detenteur != acteur:
            v.pris_le = t
        v.detenteur, v.expire_le = acteur, t + duree
        if note is not None:
            v.note = note
    session.flush()
    return v


def liberer(session: Session, objet, acteur: str | None = None, forcer: bool = False) -> bool:
    """Rend le verrou. Un verrou d'un autre ne se rend qu'expiré, ou avec `verrou.forcer`."""
    from tableau.db.acces import verifier_droit

    acteur = acteur or session.info.get("acteur") or ""
    portee, cible_id, _ = _cible(objet)
    v = verrou_de(session, portee, cible_id)
    if v is None:
        return False
    if v.detenteur != acteur and not expire(v):
        if not forcer:
            quoi = nom_cible(session, portee, cible_id)
            raise ErreurVerrou(_texte(v, quoi, msg("refus.verrous.verrouille.rendre")), v.detenteur, quoi, v.pris_le,
                               portee, cible_id)
        verifier_droit(session, "verrou.forcer", _texte(v, nom_cible(session, portee, cible_id)), objet)
    session.delete(v)
    session.flush()
    return True


def liberer_tout(session: Session, projet, acteur: str | None = None) -> int:
    """Rend tous les verrous du projet détenus par l'acteur (fin de séance)."""
    acteur = acteur or session.info.get("acteur") or ""
    verrous = [v for v in verrous_du_projet(session, projet) if v.detenteur == acteur]
    for v in verrous:
        session.delete(v)
    session.flush()
    return len(verrous)


def nettoyer_expires(session: Session) -> int:
    """Efface les verrous expirés (entretien ; la reprise se fait aussi toute seule)."""
    n = session.execute(delete(Verrou).where(Verrou.expire_le <= maintenant())).rowcount or 0
    session.flush()
    return n


def genre_appareil(ap) -> str:
    """`bornier`, `cable`, `fiche` ou `appareil` : pour nommer la cible d'un verrou."""
    from tableau.db.depot_cables import est_cable
    from tableau.db.depot_fiches import est_fiche

    if est_cable(ap):
        return "cable"
    if est_fiche(ap):
        return "fiche"
    if any(f.type in ("borne", "definition_bornier") for f in ap.fonctions):
        return "bornier"
    return "appareil"


GABARITS_CIBLE = {"appareil": "verrou.cible.appareil", "bornier": "verrou.cible.bornier", "cable": "verrou.cible.cable",
                  "fiche": "verrou.cible.fiche"}
"""Nom d'un appareil verrouillé selon son genre (`genre_appareil`), au catalogue des textes."""


def nom_cible(session: Session, portee: str, cible_id: uuid.UUID) -> str:
    """Nom de la cible d'un verrou (« page =A1+S01/1 », « câble -W1 »…), un `Texte` du catalogue : il se lit dans
    la langue de l'interface (dialogue de conflit de l'éditeur)."""
    from tableau.db.projets import Appareil, Projet
    from tableau.db.schemas import Page

    from tableau.db.depot_schemas import nom_page

    with session.no_autoflush:
        if portee == "projet":
            p = session.get(Projet, cible_id)
            return msg("verrou.cible.projet", nom=p.code if p else "")
        if portee == "appareil":
            ap = session.get(Appareil, cible_id)
            return msg(GABARITS_CIBLE[genre_appareil(ap) if ap else "appareil"], nom=ap.repere if ap else "")
        pg = session.get(Page, cible_id)
        return msg("verrou.cible.page", nom=nom_page(pg) if pg else "")


# --- contrôle à l'écriture ---------------------------------------------------------------


def _etat(session: Session) -> dict[tuple[str, uuid.UUID], Verrou]:
    """Verrous vivants, lus une fois par flux d'écriture (sans autoflush : on est dans un flush)."""
    t = maintenant()
    with session.no_autoflush:
        return {(v.portee, v.cible_id): v for v in session.scalars(select(Verrou)) if not expire(v, t)}


_PARENTS = ("page", "projet", "appareil", "fonction", "boite_noire", "rapport", "cable", "insertion",
            "placement", "conducteur", "borne", "objet")


def cibles_de(objet, profondeur: int = 4) -> list[tuple[str, uuid.UUID]]:
    """Cibles de verrou d'une entité écrite : son projet, sa page, ou celles de son parent."""
    cibles: list[tuple[str, uuid.UUID]] = []
    if (pid := getattr(objet, "projet_id", None)) is not None:
        cibles.append(("projet", pid))
    if (gid := getattr(objet, "page_id", None)) is not None:
        cibles.append(("page", gid))
    if cibles or profondeur <= 0:
        return cibles
    for nom in _PARENTS:
        parent = getattr(objet, nom, None)
        if parent is not None and hasattr(parent, "__tablename__"):
            return cibles_de(parent, profondeur - 1)
    return cibles


_LIENS_FONCTION = ("fonction_id", "conducteur_id", "borne_a_id", "borne_b_id", "source_fonction_id", "port_a_id", "port_b_id")
"""Liens vers une fonction ; `source_fonction_id` : accessoire de rail posé depuis la liste d'accessoires de
l'article d'un appareil (il dépend de cet appareil, comme dans EPLAN où l'accessoire est un article de l'appareil) ;
`port_a_id`, `port_b_id` : liaison de bus entre deux ports de bus (elle dépend des deux cartes)."""
_LIENS_APPAREIL = ("appareil_id", "bornier_id")


def appareils_de(session: Session, objet, profondeur: int = 3) -> set[uuid.UUID]:
    """Appareils dont dépend une entité écrite : l'appareil lui-même, celui d'une fonction, d'un
    point, d'un article, d'un pont, d'une affectation de conducteur, d'un symbole ou d'une boîte
    noire posés sur une page (y compris les objets et points d'une boîte noire)."""
    from tableau.db.projets import Appareil, Fonction

    if isinstance(objet, Appareil):
        return {objet.id} if objet.id else set()
    ids: set[uuid.UUID] = set()
    with session.no_autoflush:
        for nom in _LIENS_APPAREIL:
            if (v := getattr(objet, nom, None)) is not None:
                ids.add(v)
        for nom in _LIENS_FONCTION:
            if (v := getattr(objet, nom, None)) is not None and (f := session.get(Fonction, v)) is not None:
                ids.add(f.appareil_id)
        if not ids and profondeur > 0:
            # FK pas encore posée (objet neuf rattaché par sa relation), ou parent intermédiaire
            for nom in ("fonction", "conducteur", "appareil", "bornier", "boite", "point", "source_fonction", "port_a", "port_b"):
                parent = getattr(objet, nom, None)
                if parent is not None and hasattr(parent, "__tablename__"):
                    ids |= appareils_de(session, parent, profondeur - 1)
            if (bid := getattr(objet, "boite_id", None)) is not None:
                from tableau.db.schemas import BoiteNoire

                if (b := session.get(BoiteNoire, bid)) is not None:
                    ids |= appareils_de(session, b, profondeur - 1)
    return ids


def verifier_cibles(session: Session, cibles, acteur: str, objets=()) -> None:
    """Refuse si l'une des cibles (portée, id) est verrouillée par un autre. Le verrou d'une page
    entraîne celui de son projet ; les `objets` écrits passent aussi par le verrou de l'appareil
    dont ils dépendent (cherché seulement s'il existe un verrou d'appareil vivant)."""
    cibles = {c for c in cibles if c[1] is not None}
    if not cibles and not objets:
        return
    vivants = _etat(session)
    if not vivants:
        return
    if objets and any(p == "appareil" for p, _ in vivants):
        for o in objets:
            cibles.update(("appareil", i) for i in appareils_de(session, o))
    from tableau.db.schemas import Page

    with session.no_autoflush:
        for portee, cible_id in list(cibles):
            if portee == "page":
                page = session.get(Page, cible_id)
                if page is not None:
                    cibles.add(("projet", page.projet_id))
    for portee, cible_id in sorted(cibles, key=lambda c: (c[0] != "appareil", c[0])):
        v = vivants.get((portee, cible_id))
        if v is not None and v.detenteur != acteur:
            quoi = nom_cible(session, portee, cible_id)
            raise ErreurVerrou(_texte(v, quoi), v.detenteur, quoi, v.pris_le, portee, cible_id)


def verifier_libre(session: Session, objet, acteur: str | None = None) -> None:
    """Refuse si le projet, la page ou l'appareil (et son projet) est verrouillé par un autre."""
    acteur = acteur or session.info.get("acteur") or ""
    portee, cible_id, projet_id = _cible(objet)
    cibles = [("projet", projet_id)] + ([(portee, cible_id)] if portee != "projet" else [])
    verifier_cibles(session, cibles, acteur)


def detentions(session: Session, projet) -> list[Detention]:
    t = maintenant()
    return [
        Detention(v.portee, v.cible_id, v.detenteur, horodatage(v.pris_le), expire(v, t))
        for v in verrous_du_projet(session, projet)
    ]


__all__ = [
    "DUREE_DEFAUT", "Detention", "ErreurVerrou", "PORTEES", "appareils_de", "cibles_de", "detentions", "expire",
    "genre_appareil", "liberer",
    "feminin", "liberer_tout", "nettoyer_expires", "nom_cible", "prendre", "verifier_cibles", "verifier_libre",
    "verrou_de", "verrous_du_projet",
]
