"""Numérotation automatique des repères d'appareil, comme « Betriebsmittel nummerieren » d'EPLAN.

Le **format** du repère reste celui du standard (`reperage.syntaxe_produit`) ; la commande choisit
seulement l'ordre de parcours et le compteur (`numerotation_reperes` du standard) :

- `ordre: page` : compteur remis à zéro à chaque page — pour une syntaxe qui porte le folio (`-{blatt}{lettre}{n}`) ;
- `ordre: structure` : un compteur par structure (`=A1+S01`), comme `portee_unicite: structure` ;
- `ordre: lecture` : un seul compteur par lettre sur tout le projet.

Dans chaque groupe, les appareils sont pris dans l'**ordre de lecture** : page du projet, puis de haut
en bas, puis de gauche à droite, d'après leur première représentation (symbole, boîte noire, trait de
câble, appareil implanté). Les appareils sans représentation viennent après, par repère.

Modes, comme le dialogue d'EPLAN :

- `tout` : tous les appareils de la portée ;
- `manquants` : seulement les repères **à attribuer** — hors syntaxe du standard (`-K`, repris d'un
  autre système), en double dans la portée d'unicité, ou marqués « ? » (`-?F23`, collés en « Numéroter avec
  marque "?" ») ; la marque tombe avec le nouveau numéro.

Dans les deux modes, un repère **posé à la main** est conservé si le standard le demande
(`conserver_manuels`, « manuell vergebene BMK beibehalten »), ainsi que les lettres de `exclure_lettres`.
Les repères conservés gardent leur numéro : le compteur les saute.

La commande **simule** (aucune écriture) ou **applique** ; elle rend toujours le rapport des
changements, pour l'aperçu avant application.

Le repère complet d'un appareil (`=A1+S01-K1`) est calculé depuis sa structure et son identifiant, et
celui d'une fonction (`-X1:1`) depuis celui de son appareil : renommer l'appareil suffit. Les
affectations de conducteurs désignent leurs connexions par les identifiants des points de connexion,
pas par le repère ; le lien d'une macro insérée désigne ses appareils par leur identifiant dans la
macro, le repère qu'il garde n'étant qu'un rappel — il est rafraîchi ici.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass, field
from typing import Any, Literal

from sqlalchemy import select
from sqlalchemy.orm import Session

from tableau.constats import Constat, avertissement, msg
from tableau.db import journal as _journal  # noqa: F401  (branche le journal automatique)
from tableau.db.depot import ErreurDepot
from tableau.db.depot_projets import lire_structure, moteur_projet, sous_reperes_de, suivre_sous_reperes
from tableau.db.projets import Appareil, Projet, dans_structure, texte_structure
from tableau.db.schemas import InsertionMacro, Page
from tableau.standard.gabarit import ErreurGabarit

MODES = ("manquants", "tout")

JETONS_FOLIO = ("blatt", "seite", "folio")
"""Noms admis du jeton « numéro de folio » dans la syntaxe de repère."""


@dataclass(frozen=True, slots=True)
class Changement:
    """Un repère attribué par la numérotation (`avant` → `apres`, repères complets)."""

    id: str
    structure: str
    avant: str
    apres: str
    page: str | None

    def en_dict(self) -> dict[str, Any]:
        return {"id": self.id, "structure": self.structure, "avant": self.avant, "apres": self.apres, "page": self.page}


@dataclass
class RapportNumerotation:
    """Ce que la numérotation a fait — ou ferait, en simulation (aperçu avant application)."""

    mode: str
    ordre: str
    simulation: bool
    structure: str | None = None
    pages: list[str] | None = None
    """Pages choisies (numérotation d'une sélection de pages), sinon None."""
    appareils: list[str] | None = None
    """Appareils choisis (numérotation d'une sélection du navigateur), sinon None."""
    changements: list[Changement] = field(default_factory=list)
    conserves: list[str] = field(default_factory=list)
    """Repères laissés tels quels (posés à la main, lettre exclue, ou déjà bons en mode `manquants`)."""
    constats: list[Constat] = field(default_factory=list)

    def en_dict(self) -> dict[str, Any]:
        return {"mode": self.mode, "ordre": self.ordre, "simulation": self.simulation, "structure": self.structure,
                "pages": self.pages, "appareils": self.appareils,
                "changements": [c.en_dict() for c in self.changements], "conserves": list(self.conserves),
                "constats": [c.en_donnees() for c in self.constats]}


# --- ordre de lecture ------------------------------------------------------------------------


def _ancrages(page: Page) -> Iterator[tuple[Any, float, float]]:
    """Représentations d'appareil de la page, avec leur point d'ancrage (fonction, x, y)."""
    for r in page.placements:
        yield r.fonction, r.x, r.y
    for r in page.boites_noires:
        yield r.fonction, r.x, r.y
    for r in page.definitions_cable:
        yield r.fonction, min(r.x1, r.x2), min(r.y1, r.y2)
    for r in page.placements_implantation:
        yield r.fonction, r.x, r.y


def ordre_de_lecture(session: Session, projet: Projet) -> dict[uuid.UUID, tuple[int, float, float]]:
    """Appareil → clé de lecture (rang de la page dans le projet, y, x) de sa première représentation."""
    from tableau.db.depot_schemas import pages

    cles: dict[uuid.UUID, tuple[int, float, float]] = {}
    for rang, page in enumerate(pages(session, projet)):
        for fonction, x, y in _ancrages(page):
            if fonction is None:
                continue
            cle = (rang, float(y or 0), float(x or 0))
            ancienne = cles.get(fonction.appareil_id)
            if ancienne is None or cle < ancienne:
                cles[fonction.appareil_id] = cle
    return cles


# --- numérotation ------------------------------------------------------------------------------


def _lettre(moteur, ap: Appareil) -> str | None:
    """Lettre de classe du repère ; à défaut celle de la catégorie d'un article de l'appareil."""
    lu = moteur.reperage.lire(ap.identifiant)
    if lu is not None:
        return lu.lettre
    for f in ap.fonctions:
        for af in f.articles:
            lettre = moteur.reperage.lettre_pour_categorie(af.article.categorie.split("/")[0])
            if lettre is not None:
                return lettre
    return None


def _portee(moteur, ap: Appareil) -> str:
    """Portée d'unicité du repère : la structure de l'appareil, ou tout le projet."""
    return "" if moteur.reperage.regle.portee_unicite == "projet" else texte_structure(ap)


def _groupe(regle, ap: Appareil, rang_page: int | None, lettre: str) -> tuple:
    """Groupe du compteur : par page, par structure, ou un seul pour tout le projet."""
    if regle.ordre == "page":
        return (rang_page, lettre)
    if regle.ordre == "structure":
        return (texte_structure(ap), lettre)
    return (lettre,)


def _valeurs_page(page: Page | None, x: float, y: float = 0.0) -> dict[str, object]:
    """Jetons de folio et de colonne, pour une syntaxe de repère qui en porte (`-{blatt}{lettre}{n}`) ; la colonne est
    le chemin du cadre (sa ligne en sens de report horizontal, NFPA)."""
    if page is None:
        return {}
    from tableau.db.depot_schemas import cadre

    valeurs: dict[str, object] = dict.fromkeys(JETONS_FOLIO, page.numero)
    try:
        valeurs["colonne"] = cadre(page).chemin(x, y)
    except (ErreurDepot, ValueError, IndexError):  # cartouche absent du standard
        pass
    return valeurs


def numeroter_reperes(
    session: Session,
    projet: Projet,
    structure: str | Mapping[str, str] | None = None,
    mode: Literal["manquants", "tout"] = "tout",
    simuler: bool = False,
    pages: Iterable[Page] | None = None,
    appareils: Iterable[Appareil] | None = None,
) -> RapportNumerotation:
    """Numérote les repères d'appareil du projet, ou de la structure donnée (`+S01`).

    **Numérotation d'une sélection**, comme EPLAN depuis le navigateur ou une sélection de pages :
    `pages` limite aux appareils représentés sur ces pages, `appareils` aux appareils donnés ; les
    filtres se cumulent (structure, pages et appareils). Les appareils hors sélection gardent leur
    repère et leur place : le compteur les saute.

    Rend le rapport des changements ; avec `simuler`, rien n'est écrit — c'est l'aperçu du dialogue
    d'EPLAN, à appliquer ensuite."""
    if mode not in MODES:
        raise ErreurDepot(msg("refus.reperes.numeroter_reperes", liste=', '.join(MODES)))
    from tableau.db.depot_schemas import nom_page
    from tableau.db.depot_schemas import pages as pages_du_projet

    moteur = moteur_projet(projet)
    regle = moteur.numerotation_reperes
    filtre = lire_structure(structure) if isinstance(structure, str) or structure is None else dict(structure)
    texte_filtre = "".join(f"{a}{c}" for a, c in filtre.items()) or None
    rapport = RapportNumerotation(mode=mode, ordre=regle.ordre, simulation=simuler, structure=texte_filtre)
    choisis: set[uuid.UUID] | None = None
    if pages is not None:
        pages = list(pages)
        rapport.pages = [nom_page(pg) for pg in pages]
        choisis = {f.appareil_id for pg in pages for f, _, _ in _ancrages(pg) if f is not None}
    if appareils is not None:
        appareils = list(appareils)
        rapport.appareils = [ap.repere for ap in appareils]
        ids = {ap.id for ap in appareils}
        choisis = ids if choisis is None else choisis & ids

    lecture = ordre_de_lecture(session, projet)
    liste_pages = pages_du_projet(session, projet)
    exclues = set(regle.exclure_lettres)

    # Tous les appareils du projet comptent pour l'unicité, même hors du filtre de structure.
    pris: dict[str, list[str]] = {}
    for ap in projet.appareils:
        pris.setdefault(_portee(moteur, ap), []).append(ap.identifiant)
    doublons = {(p, i) for p, liste in pris.items() for i in liste if liste.count(i) > 1}

    def ordonner(ap: Appareil) -> tuple:
        cle = lecture.get(ap.id)
        return (0, *cle, "") if cle is not None else (1, 0, 0.0, 0.0, ap.repere)

    # Mode `manquants` : d'un groupe de doublons, le premier dans l'ordre de lecture garde son repère (l'original, déjà
    # câblé et référencé) ; seuls les autres sont renumérotés.
    gardes: dict[tuple[str, str], uuid.UUID] = {}
    for ap in sorted(projet.appareils, key=ordonner):
        gardes.setdefault((_portee(moteur, ap), ap.identifiant), ap.id)

    a_numeroter: list[tuple[Appareil, str, int | None]] = []
    retenus = (x for x in projet.appareils if dans_structure(x, filtre) and (choisis is None or x.id in choisis))
    for ap in sorted(retenus, key=ordonner):
        lu = moteur.reperage.lire(ap.identifiant)
        if lu is not None and lu.parent is not None:  # repère subordonné (`-W1-X1`) : il suit son parent
            rapport.conserves.append(ap.repere)
            continue
        lettre = _lettre(moteur, ap)
        if lettre is None:
            rapport.constats.append(avertissement(
                "numerotation_reperes.lettre",
                msg("numerotation_reperes.lettre.lettre_classe"), ap.repere))
            rapport.conserves.append(ap.repere)
            continue
        if lettre in exclues or (regle.conserver_manuels and ap.repere_manuel):
            rapport.conserves.append(ap.repere)
            continue
        cle_portee = (_portee(moteur, ap), ap.identifiant)
        if (mode == "manquants" and lu is not None and not lu.marque  # repère marqué « ? » : à attribuer
                and (cle_portee not in doublons or gardes.get(cle_portee) == ap.id)):
            rapport.conserves.append(ap.repere)
            continue
        cle = lecture.get(ap.id)
        a_numeroter.append((ap, lettre, cle[0] if cle is not None else None))

    # Les repères conservés tiennent leur place : le compteur les saute. Ceux à renuméroter la libèrent.
    renumerotes = {ap.id for ap, _, _ in a_numeroter}
    occupes: dict[str, set[str]] = {p: set() for p in pris}
    for ap in projet.appareils:
        if ap.id not in renumerotes:
            occupes[_portee(moteur, ap)].add(ap.identifiant)

    compteurs: dict[tuple, int] = {}
    for ap, lettre, rang in a_numeroter:
        page = liste_pages[rang] if rang is not None else None
        cle = lecture.get(ap.id)
        valeurs = _valeurs_page(page, cle[2] if cle is not None else 0.0, cle[1] if cle is not None else 0.0)
        groupe, portee = _groupe(regle, ap, rang, lettre), _portee(moteur, ap)
        n = compteurs.get(groupe, regle.debut)
        try:
            while True:
                propose = moteur.reperage.formater(lettre, n, **valeurs)
                n += regle.pas
                if propose not in occupes[portee]:
                    break
        except ErreurGabarit as exc:
            rapport.constats.append(avertissement(
                "numerotation_reperes.syntaxe", msg("numerotation_reperes.syntaxe", erreur=exc), ap.repere))
            rapport.conserves.append(ap.repere)
            occupes[portee].add(ap.identifiant)
            continue
        compteurs[groupe] = n
        occupes[portee].add(propose)
        if propose == ap.identifiant:
            rapport.conserves.append(ap.repere)
            continue
        rapport.changements.append(Changement(
            id=str(ap.id), structure=texte_structure(ap), avant=ap.repere, apres=texte_structure(ap) + propose,
            page=nom_page(page) if page is not None else None))
        enfants = sous_reperes_de(ap)
        for e in enfants:  # repères subordonnés : ils suivent (`-W1-X1` → `-W5-X1`)
            rapport.changements.append(Changement(
                id=str(e.id), structure=texte_structure(e), avant=e.repere,
                apres=texte_structure(e) + propose + e.identifiant[len(ap.identifiant):], page=None))
            if e.repere in rapport.conserves:
                rapport.conserves.remove(e.repere)
        if not simuler:
            ancien = ap.identifiant
            ap.identifiant = propose
            ap.repere_manuel = False
            suivre_sous_reperes(ap, ancien, enfants)
    if not simuler and rapport.changements:
        session.flush()
        _rafraichir_insertions(session, projet)
        session.flush()
    if not simuler:
        from tableau.db.controles import controler_doublons

        rapport.constats += controler_doublons(session, projet)  # selon la portée d'unicité du standard
    return rapport


def _rafraichir_insertions(session: Session, projet: Projet) -> None:
    """Les macros insérées gardent le repère de chaque appareil posé : il suit la renumérotation."""
    for ins in session.scalars(select(InsertionMacro).where(InsertionMacro.projet_id == projet.id)):
        lignes, change = [], False
        for e in ins.appareils:
            ligne = dict(e)
            try:
                ap = session.get(Appareil, uuid.UUID(str(ligne.get("id"))))
            except (TypeError, ValueError):
                ap = None
            if ap is not None and ligne.get("repere") != ap.repere:
                ligne["repere"], change = ap.repere, True
            lignes.append(ligne)
        if change:
            ins.appareils = lignes


def echanger_reperes(session: Session, a: Appareil, b: Appareil) -> tuple[str, str]:
    """Échange les repères complets de deux appareils (« BMK tauschen » d'EPLAN, Gerät › Extras) : chaque fonction de
    l'un prend le repère de l'autre (structure et identifiant), sans passer par un repère provisoire. Les repères
    subordonnés suivent leur appareil (`-K1-X1` devient `-K2-X1`, dans la nouvelle structure) ; les deux repères
    deviennent posés à la main (la numérotation d'ensemble ne défait pas l'échange). Refusé pour un même appareil, deux
    projets, ou un appareil imbriqué dans une boîte noire (son repère est celui de la boîte). Rend les deux nouveaux
    repères (de `a`, de `b`)."""
    from tableau.db.projets import COLONNES_ASPECT, ASPECTS_APPAREIL

    if a is b or a.id == b.id:
        raise ErreurDepot(msg("refus.reperes.echanger.meme"))
    if a.projet_id != b.projet_id:
        raise ErreurDepot(msg("refus.reperes.echanger.projets"))
    for ap in (a, b):
        if ap.imbrique_dans_id is not None:
            raise ErreurDepot(msg("refus.reperes.echanger.imbrique", repere=ap.repere))
    colonnes = [COLONNES_ASPECT[x] for x in ASPECTS_APPAREIL]
    enfants = {id(ap): (sous_reperes_de(ap), ap.identifiant) for ap in (a, b)}
    if b in enfants[id(a)][0] or a in enfants[id(b)][0]:  # l'un est un repère subordonné de l'autre
        raise ErreurDepot(msg("refus.reperes.echanger.subordonne", a=a.repere, b=b.repere))
    avant = {id(ap): ({c: getattr(ap, c) for c in colonnes}, ap.identifiant) for ap in (a, b)}
    for ap, autre in ((a, b), (b, a)):
        structure, identifiant = avant[id(autre)]
        for c, r in structure.items():
            setattr(ap, c, r)
        ap.identifiant = identifiant
        ap.repere_manuel = True
    for ap in (a, b):
        liste, ancien = enfants[id(ap)]
        for e in liste:  # repères subordonnés : identifiant et structure de leur appareil
            for c in colonnes:
                setattr(e, c, getattr(ap, c))
        suivre_sous_reperes(ap, ancien, liste)
    session.flush()
    _rafraichir_insertions(session, a.projet)
    session.flush()
    return a.repere, b.repere


__all__ = ["MODES", "Changement", "RapportNumerotation", "echanger_reperes", "numeroter_reperes", "ordre_de_lecture"]


# --- nouveau repère d'un appareil existant -------------------------------------------------------------


def nouveau_repere(session: Session, ap: Appareil) -> str:
    """« Neues BMK ermitteln » d'EPLAN (Ctrl+N dans le champ du repère) : l'identifiant au prochain compteur libre de sa
    lettre, dans sa structure (ou le projet, selon `portee_unicite`), pour un appareil qui a déjà un repère. Le repère
    actuel compte comme pris : la proposition en diffère. Une syntaxe qui porte le folio garde celui du repère actuel,
    sinon celui de la page de la première représentation. Rien n'est écrit : l'appelant renomme s'il le veut."""
    from tableau.db.depot_projets import proposer_identifiant

    moteur = moteur_projet(ap.projet)
    lettre = _lettre(moteur, ap)
    if lettre is None:
        raise ErreurDepot(msg("refus.reperes.nouveau_repere", repere=ap.repere))
    lu = moteur.reperage.lire(ap.identifiant)
    valeurs = dict(lu.autres) if lu is not None and lu.autres else {}
    page, x, y = None, 0.0, 0.0
    if not valeurs:
        r = next((r for f in sorted(ap.fonctions, key=lambda f: f.ordre) for r in f.representations), None)
        if r is not None:
            page, x, y = r.page, float(r.x or 0), float(r.y or 0)
    return proposer_identifiant(session, ap.projet, texte_structure(ap), lettre=lettre, page=page, valeurs=valeurs, x=x, y=y)
