"""Export PDF du projet, comme l'export PDF d'EPLAN : une page PDF par page du projet, au format du cartouche
(A3 paysage…), dans l'ordre des pages, avec des **signets** rangés comme l'arborescence des pages d'EPLAN
(« Seitenbaum sortiert nach ») : par **structure** (défaut : un signet par niveau de structure, `=A1 Installation`
› `+S01 Coffret` › `&EFS`, puis la page `21 Titre`), par **type de page** (`type` : `Multipolaire` › `=A1+S01/21
Titre`) ou à plat (`plat` : un signet `=A1+S01&EFS/21 Titre` par page).

Chaque page est rendue en SVG (`tableau.schemas.rendu`, rendu d'impression), convertie par CairoSVG,
puis les pages sont assemblées par pypdf. Extra : `pdf` (cairosvg, pypdf ; cairo est une bibliothèque système).

**PDF navigable** : les textes qui renvoient à une page portent dans le SVG le nom de la page visée
(`data-lien-page`) et la boîte qu'ils occupent, en mm (`data-lien-boite`) : renvois d'interruption, image des
contacts, renvois croisés des représentations, renvois de la vue d'ensemble automate et colonnes de page des
rapports (sommaire, liste de liaisons). L'export en fait des liens internes `/Link` vers la page visée,
quand elle fait partie de l'export. Chaque zone de saut porte une **info-bulle** (`/Contents`, « Quickinfo » des
zones de saut du PDF d'EPLAN 2027) : le nom complet de la page visée, ou l'adresse de l'hyperlien. Le repère du SVG est en mm, origine en haut à gauche ; celui du PDF en
points, origine en bas à gauche : l'échelle se lit sur la boîte média de la page produite.

**Hyperliens** (EPLAN : un hyperlien saisi sur un texte, ou une valeur de propriété qui en est un, est un lien
du PDF exporté) : les textes qui portent `data-lien-url` deviennent des liens vers le site ou le courriel
(action `/URI`) ou vers le document, chemin relatif au PDF ou absolu (action `/Launch`).

**Zoom au saut** (« Zoom verwenden » et « Zoomstufe » de l'export PDF d'EPLAN, désactivé par défaut, 120 mm proposés) :
avec `zoom` (mm), un renvoi vers un objet de la page visée (symbole, interruption, boîte noire : `data-lien-point`)
ouvre une vue de cette hauteur centrée sur l'objet (destination `/FitR`) au lieu de la page entière ; un lien vers
une page (sommaire, colonnes de page des rapports) montre toujours la page entière.

**Signets par appareil** (l'arborescence des appareils du PDF d'EPLAN, en plus de celle des pages ; désactivés par
défaut, `appareils`) : sous un signet « Appareils », un signet par repère (`=A1+S01-K1 Relais`), et sous lui un signet
par représentation exportée (symbole, boîte noire : `=A1+S01/2.3` ; appareil placé : sa page d'implantation), qui ouvre
sa page, zoomée sur elle avec `zoom`.

**Documents liés** (« Extern verknüpfte Dokumente in Ausgabeverzeichnis kopieren » de l'export PDF d'EPLAN :
`exporter_pdf_documents`) : le PDF et les documents visés par ses hyperliens vers un fichier, dans un zip ; chaque
document est copié sous `documents/` et le lien du PDF devient relatif vers lui. Un chemin relatif se lit dans le
dossier des documents (`documents/` du dossier du profil, ou celui donné) sans pouvoir en sortir ; un chemin absolu
n'est lu que si l'appelant le permet (ligne de commande), jamais par l'API. Un document introuvable garde son lien et
est signalé.

**Relecture** (commentaires d'EPLAN) : chaque page du PDF porte l'identifiant de sa page (`/PieceInfo /Tableau`) ;
`tableau.db.commentaires.importer_pdf` reprend les annotations d'un relecteur comme commentaires, page par page.

**Mode de couleur** (« Ausgabe : Farbig, Schwarz-Weiss, Graustufen » d'EPLAN : `couleur`) : en couleur (défaut), en
noir et blanc (tout en noir sur blanc) ou en gris (gris de même luminance) ; les images en pixels gardent leurs
couleurs, comme dans EPLAN (`tableau.exports.couleurs`).

**PDF/A** (« Archivierungsformat PDF/A » d'EPLAN : `pdfa`) : PDF/A-2b, polices incorporées, profil ICC sRGB, métadonnées
XMP (`tableau.exports.pdfa`) ; comme EPLAN, les documents liés ne sont pas copiés dans ce format.
"""

from __future__ import annotations

import io
import re
import zipfile
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from html import unescape
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlparse

from sqlalchemy.orm import Session

from tableau.constats import msg
from tableau.db.depot import ErreurDepot
from tableau.db.projets import LANGUE_SORTIE, Projet, dans_structure

_LIEN = re.compile(r'data-lien-(page|url)="([^"]*)"\s+data-lien-boite="([-\d.e ]+)"(?:\s+data-lien-point="([-\d.e ]+)")?')
ZOOM_DEFAUT = 120.0
"""Hauteur (mm) de la vue après un saut, proposée par défaut (« Zoomstufe » d'EPLAN : 120 mm)."""
SIGNETS = ("structure", "type", "plat")
"""Rangement des signets (« Seitenbaum sortiert nach » de l'export PDF d'EPLAN) : par structure (défaut), par type
de page, ou à plat."""
NOMS_TYPES_PAGE = {
    "fr": {"multipolaire": "Schéma multipolaire", "unifilaire": "Schéma unifilaire", "vue_ensemble": "Vue d'ensemble",
           "graphique": "Graphique", "implantation": "Implantation", "topologie": "Topologie", "garde": "Page de garde", "rapport": "Rapport"},
    "de": {"multipolaire": "Schaltplan mehrpolig", "unifilaire": "Schaltplan einpolig", "vue_ensemble": "Übersicht",
           "graphique": "Grafik", "implantation": "Montageaufbau", "topologie": "Topologie", "garde": "Titelblatt / Deckblatt", "rapport": "Auswertung"},
    "en": {"multipolaire": "Schematic multi-line", "unifilaire": "Schematic single-line", "vue_ensemble": "Overview",
           "graphique": "Graphics", "implantation": "Panel layout", "topologie": "Topology", "garde": "Title page / cover sheet", "rapport": "Report"},
}
"""Noms des types de page dans les signets, dans la langue du projet (noms d'EPLAN en allemand et en anglais)."""
_VIEWBOX = re.compile(r'viewBox="([-\d.\s]+)"')


def _outils():
    try:
        import cairosvg
        import pypdf
    except (ImportError, OSError) as exc:  # pragma: no cover - dépend de l'installation
        raise ErreurDepot(f"export PDF : installer l'extra `pdf` (cairosvg, pypdf) et la bibliothèque cairo ({exc})") from exc
    return cairosvg, pypdf


def liens_du_svg(svg: str) -> list[tuple[str, tuple[float, float, float, float]]]:
    """Renvois du SVG : (nom de la page visée, boîte (x0, y0, x1, y1) en mm sur la page)."""
    return [(cible, boite) for genre, cible, boite, _point in _liens(svg) if genre == "page"]


def points_des_liens(svg: str) -> list[tuple[float, float] | None]:
    """Point visé (mm, sur la page cible) de chaque renvoi de `liens_du_svg`, dans le même ordre ; `None` : la page."""
    return [point for genre, _cible, _boite, point in _liens(svg) if genre == "page"]


def hyperliens_du_svg(svg: str) -> list[tuple[str, tuple[float, float, float, float]]]:
    """Hyperliens du SVG : (site, courriel ou document, boîte (x0, y0, x1, y1) en mm sur la page)."""
    return [(cible, boite) for genre, cible, boite, _point in _liens(svg) if genre == "url"]


def _liens(svg: str) -> list[tuple[str, str, tuple[float, float, float, float], tuple[float, float] | None]]:
    liens = []
    for genre, cible, boite, point in _LIEN.findall(svg):
        x0, y0, x1, y1 = (float(v) for v in boite.split())
        px, py = (float(v) for v in point.split()) if point else (None, None)
        liens.append((genre, unescape(cible), (x0, y0, x1, y1), (px, py) if point else None))
    return liens


def _dimensions(svg: str) -> tuple[float, float]:
    m = _VIEWBOX.search(svg)
    _, _, largeur, hauteur = (float(v) for v in m.group(1).split()) if m else (0, 0, 1, 1)
    return largeur, hauteur


def exporter_pdf(session: Session, projet: Projet, structure: str | None = None, noms: Iterable[str] | None = None,
                 liens: bool = True, nuages: bool | None = None, signets: str = "structure",
                 zoom: float | None = None, appareils: bool = False,
                 documents: Callable[[str], str | None] | None = None, pdfa: bool = False,
                 langue: str | None = None, couleur: str = "couleur") -> bytes:
    """PDF des pages du projet, filtrées par structure (`+S01`) ou par nom (`=A1+S01/21`).

    Avec `liens` (défaut), les renvois, les lignes du sommaire et les hyperliens sont cliquables (PDF navigable).
    `nuages` : dessiner (ou non) les nuages de révision ; par défaut, le réglage du projet. `signets` : `structure`
    (défaut), `type` ou `plat` (`SIGNETS`). `zoom` : hauteur (mm) de la vue après le saut d'un renvoi vers un objet
    (« Zoom verwenden » d'EPLAN) ; sans : la page entière. `appareils` : signets supplémentaires par appareil, vers
    chacune de ses représentations. `documents` : appelé pour chaque hyperlien vers un fichier, rend sa nouvelle cible
    (document copié à côté du PDF) ou `None` pour garder le lien tel quel (`exporter_pdf_documents`). `pdfa` : PDF/A-2b
    pour l'archivage (« Archivierungsformat PDF/A » d'EPLAN, `tableau.exports.pdfa`). `langue` : langue de sortie
    (« PDF-Ausgabesprache » d'EPLAN), l'une des langues du projet (`langues_du_projet`) ; les textes multilingues
    (pages, appareils, fonctions, textes libres, cartouche, signets) s'y dessinent, à défaut de traduction dans la
    langue du projet ; défaut : la langue du projet. Les pages de rapport sont recalculées dans cette langue, sans
    être écrites (`_rapports_dans_la_langue`) ; un rapport figé garde son contenu. `couleur` : mode de couleur de la
    sortie (« Ausgabe » d'EPLAN) : `couleur` (défaut), `noir_blanc` ou `gris` (`tableau.exports.couleurs`)."""
    from tableau.db.traduction import langues_du_projet

    if langue is not None and langue != projet.langue:
        if langue not in langues_du_projet(projet):
            raise ErreurDepot(msg("refus.pdf.langue", langue=langue, liste=", ".join(langues_du_projet(projet))))
        jeton = LANGUE_SORTIE.set(langue)
        try:
            return _exporter_pdf(session, projet, structure, noms, liens, nuages, signets, zoom, appareils, documents, pdfa,
                                 couleur)
        finally:
            LANGUE_SORTIE.reset(jeton)
    return _exporter_pdf(session, projet, structure, noms, liens, nuages, signets, zoom, appareils, documents, pdfa, couleur)


def _rapports_dans_la_langue(session: Session, projet: Projet, sc, choisies: set) -> None:
    """Contenu des pages de rapport exportées, recalculé dans la langue de sortie (EPLAN sort les rapports dans la
    langue de sortie du PDF) sans rien écrire : `sc.rapports_sortie`. Un rapport figé garde son contenu (il ne suit
    plus le projet), comme un rapport dont le recalcul ne donne plus le même nombre de pages (le projet a changé
    depuis la génération : à actualiser) ou échoue. Les rapports intégrés des pages exportées sont recalculés de même
    (`sc.integres_sortie`)."""
    from tableau.db.depot_rapports import calculer, rapports

    for rapport in rapports(session, projet):
        pages = sorted(rapport.pages, key=lambda p: p.ordre)
        if rapport.fige or not any(p.id in choisies for p in pages):
            continue
        try:
            contenus = calculer(session, rapport)
        except ErreurDepot:
            continue
        if len(contenus) == len(pages):
            sc.rapports_sortie.update((p.id, c) for p, c in zip(pages, contenus, strict=True))
    from tableau.db.depot_rapports import calculer_integre, rapports_integres

    for o in rapports_integres(session, projet):  # rapports intégrés des pages exportées, de même
        if o.page_id in choisies:
            try:
                sc.integres_sortie[o.id] = calculer_integre(session, projet, o.contenu or "", o.filtre)
            except ErreurDepot:
                continue


def _exporter_pdf(session, projet, structure, noms, liens, nuages, signets, zoom, appareils, documents, pdfa,
                  couleur="couleur") -> bytes:
    from tableau.db.depot_projets import lire_structure
    from tableau.db.commentaires import marquer_page_pdf
    from tableau.db.depot_schemas import calculer_schema, nom_page
    from tableau.exports.couleurs import convertir_svg, verifier_mode
    from tableau.schemas.rendu import rendre_page

    couleur = verifier_mode(couleur)
    if signets not in SIGNETS:
        raise ErreurDepot(f"export PDF : signets {signets!r} inconnus ({', '.join(SIGNETS)})")
    if zoom is not None and not zoom > 0:
        raise ErreurDepot(f"export PDF : zoom {zoom!r} : hauteur en mm attendue (par exemple {ZOOM_DEFAUT:g})")
    cairosvg, pypdf = _outils()
    sc = calculer_schema(session, projet, nuages=nuages)
    filtre = lire_structure(structure)
    choisies = [p for p in sc.pages if dans_structure(p, filtre)]
    if noms is not None:
        voulus = set(noms)
        choisies = [p for p in choisies if nom_page(p) in voulus or p.numero in voulus]
    if not choisies:
        raise ErreurDepot("export PDF : aucune page")
    if projet.langue_sortie != projet.langue:
        _rapports_dans_la_langue(session, projet, sc, {p.id for p in choisies})
    sortie = pypdf.PdfWriter()
    rangs: dict[str, int] = {}
    rangs_id: dict = {}
    poser: list[tuple[int, str, list, list, list]] = []
    tailles: dict[int, tuple[float, float]] = {}
    noeuds: dict[tuple, object] = {}
    for page in choisies:
        svg = rendre_page(page, sc)
        pdf = cairosvg.svg2pdf(bytestring=convertir_svg(svg, couleur).encode("utf-8"))
        lecteur = pypdf.PdfReader(io.BytesIO(pdf))
        rang = len(sortie.pages)
        for p in lecteur.pages:
            sortie.add_page(p)
        marquer_page_pdf(sortie.pages[rang], page.id)  # l'import des commentaires du PDF relu retrouve la page
        rangs.setdefault(nom_page(page), rang)
        rangs_id.setdefault(page.id, rang)
        tailles[rang] = _dimensions(svg)
        if liens:
            poser.append((rang, svg, liens_du_svg(svg), hyperliens_du_svg(svg), points_des_liens(svg)))
        _signet(sortie, noeuds, page, rang, signets, projet.langue_sortie)
    if appareils:
        _signets_appareils(sortie, projet, {p.id: p for p in choisies}, rangs_id, tailles, zoom)
    for rang, svg, trouves, externes, points in poser:
        _poser_liens(pypdf, sortie, rang, svg, trouves, rangs, points if zoom else None, zoom, tailles)
        _poser_hyperliens(sortie, rang, svg, externes, documents)
    titre = f"{projet.code} {projet.titre}".strip()
    sortie.add_metadata({"/Title": titre, "/Creator": "tableau"})
    sortie.page_mode = "/UseOutlines"
    if pdfa:
        from tableau.exports.pdfa import rendre_pdfa

        rendre_pdfa(sortie, titre)
    tampon = io.BytesIO()
    sortie.write(tampon)
    return tampon.getvalue()


def _signet(sortie, noeuds: dict, page, rang: int, signets: str, langue: str) -> None:
    """Signet de la page, rangé comme l'arborescence des pages d'EPLAN : sous un signet par niveau de structure
    (aspect `==`, `=`, `++`, `+`, `&`, `#` renseigné, avec sa description), ou sous son type de page. Un nœud de
    l'arborescence mène à sa première page."""
    from tableau.db.depot_schemas import nom_page
    from tableau.db.nomenclature import texte_langue
    from tableau.db.projets import structure_de

    titre = texte_langue(page.nom, langue)
    if signets == "plat":
        sortie.add_outline_item(f"{nom_page(page)} {titre}".strip() if titre else nom_page(page), rang)
        return
    if signets == "type":
        noms = NOMS_TYPES_PAGE.get(langue) or NOMS_TYPES_PAGE["fr"]
        chemin = [(("type", page.type), noms.get(page.type, page.type))]
        feuille = f"{nom_page(page)} {titre}".strip() if titre else nom_page(page)
    else:
        chemin, cle = [], ()
        for _aspect, r in structure_de(page).items():
            cle = (*cle, r.texte)
            desc = texte_langue(r.description, langue)
            chemin.append((cle, f"{r.texte} {desc}".strip() if desc else r.texte))
        feuille = f"{page.numero} {titre}".strip() if titre else page.numero
    parent = None
    for cle, texte in chemin:
        if cle not in noeuds:
            noeuds[cle] = sortie.add_outline_item(texte, rang, parent=parent)
        parent = noeuds[cle]
    sortie.add_outline_item(feuille, rang, parent=parent)


def est_document(cible: str) -> bool:
    """Hyperlien vers un fichier : un chemin (relatif ou absolu, `C:\\…` compris) ou une URI `file:`."""
    return cible.lower().startswith("file:") or not re.match(r"^[a-z][a-z0-9+.-]+:", cible, re.IGNORECASE)


def _poser_hyperliens(sortie, rang: int, svg: str, trouves, documents: Callable[[str], str | None] | None = None) -> None:
    """Annotations `/Link` des hyperliens de la page : `/URI` vers un site, un courriel ou un `file:` ; `/Launch`
    vers un document désigné par son chemin (relatif au PDF ou absolu), comme les hyperliens d'EPLAN. `documents` : un
    lien vers un fichier copié à côté du PDF devient un `/Launch` relatif vers la copie."""
    from pypdf.generic import ArrayObject, DictionaryObject, FloatObject, NameObject, NumberObject, TextStringObject

    if not trouves:
        return
    largeur, _hauteur = _dimensions(svg)
    if not largeur:
        return
    boite = sortie.pages[rang].mediabox
    echelle = float(boite.width) / largeur
    haut = float(boite.top)
    for cible, (x0, y0, x1, y1) in trouves:
        rect = (x0 * echelle, haut - y1 * echelle, x1 * echelle, haut - y0 * echelle)
        if documents is not None and est_document(cible) and (copie := documents(cible)) is not None:
            cible = copie
        if re.match(r"^[a-z][a-z0-9+.-]+:", cible, re.IGNORECASE):
            action = DictionaryObject({NameObject("/S"): NameObject("/URI"), NameObject("/URI"): TextStringObject(cible)})
        else:
            action = DictionaryObject({NameObject("/S"): NameObject("/Launch"), NameObject("/F"): TextStringObject(cible.replace("\\", "/"))})
        annotation = DictionaryObject({
            NameObject("/Type"): NameObject("/Annot"), NameObject("/Subtype"): NameObject("/Link"),
            NameObject("/Rect"): ArrayObject([FloatObject(v) for v in rect]),
            NameObject("/Border"): ArrayObject([NumberObject(0), NumberObject(0), NumberObject(0)]),
            NameObject("/A"): action,
            NameObject("/Contents"): TextStringObject(cible),  # info-bulle de la zone de saut (EPLAN 2027)
        })
        sortie.add_annotation(page_number=rang, annotation=annotation)


def _poser_liens(pypdf, sortie, rang: int, svg: str, trouves, rangs: dict[str, int], points=None,
                 zoom: float | None = None, tailles: dict[int, tuple[float, float]] | None = None) -> None:
    """Annotations `/Link` de la page : la boîte en mm devient un rectangle en points, origine en bas à
    gauche. Un renvoi vers une page absente de l'export est laissé tel quel. Avec `points` et `zoom`, le saut vers un
    objet montre une vue de `zoom` mm de haut centrée sur lui (`_vue_zoom`)."""
    from pypdf.annotations import Link
    from pypdf.generic import Fit, NameObject, TextStringObject

    if not trouves:
        return
    largeur, _hauteur = _dimensions(svg)
    boite = sortie.pages[rang].mediabox
    if not largeur:
        return
    echelle = float(boite.width) / largeur
    haut = float(boite.top)
    for k, (nom, (x0, y0, x1, y1)) in enumerate(trouves):
        cible = rangs.get(nom)
        if cible is None or cible == rang:
            continue
        rect = (x0 * echelle, haut - y1 * echelle, x1 * echelle, haut - y0 * echelle)
        point = points[k] if points else None
        vue = _vue_zoom(sortie.pages[cible].mediabox, (tailles or {}).get(cible), point, zoom) if point and zoom else None
        lien = Link(rect=rect, target_page_index=cible, border=[0, 0, 0],
                    **({"fit": Fit.fit_rectangle(*vue)} if vue else {}))
        lien[NameObject("/Contents")] = TextStringObject(nom)  # info-bulle de la zone de saut : la page visée (EPLAN 2027)
        sortie.add_annotation(page_number=rang, annotation=lien)


def _vue_zoom(boite, taille: tuple[float, float] | None, point: tuple[float, float], zoom: float
              ) -> tuple[float, float, float, float] | None:
    """Rectangle (gauche, bas, droite, haut, en points PDF) de `zoom` mm de haut, aux proportions de la page, centré sur
    le point visé (mm, origine en haut à gauche) et gardé dans la page ; `None` si la page tient déjà dans la vue."""
    if not taille or not taille[0] or not taille[1]:
        return None
    largeur_mm, hauteur_mm = taille
    if zoom >= hauteur_mm:
        return None
    echelle = float(boite.width) / largeur_mm
    h = zoom
    w = zoom * largeur_mm / hauteur_mm
    cx = min(max(point[0], w / 2), largeur_mm - w / 2)
    cy = min(max(point[1], h / 2), hauteur_mm - h / 2)
    haut = float(boite.top)
    gauche = float(boite.left)
    return (gauche + (cx - w / 2) * echelle, haut - (cy + h / 2) * echelle,
            gauche + (cx + w / 2) * echelle, haut - (cy - h / 2) * echelle)


TITRE_APPAREILS = {"fr": "Appareils", "de": "Betriebsmittel", "en": "Devices"}
"""Signet racine de l'arborescence des appareils, dans la langue du projet."""


def _signets_appareils(sortie, projet: Projet, pages: dict, rangs: dict, tailles: dict[int, tuple[float, float]],
                       zoom: float | None) -> None:
    """Arborescence des appareils : un signet par repère, sous lui un signet par représentation exportée (symbole, boîte
    noire : page et colonne ; appareil placé : sa page d'implantation), qui ouvre sa page (zoomée sur la représentation
    avec `zoom`). Un appareil sans représentation exportée n'a pas de signet."""
    from pypdf.generic import Fit

    from tableau.db.depot_schemas import cadre, nom_page
    from tableau.db.nomenclature import texte_langue

    racine = None
    cadres: dict = {}
    for ap in sorted(projet.appareils, key=lambda a: a.repere):
        reps: list[tuple[int, float, float, str, tuple[float, float] | None]] = []
        for f in ap.fonctions:
            for r in [*f.placements, *f.boites_noires]:
                if r.page_id not in rangs:
                    continue
                page = pages[r.page_id]
                if page.id not in cadres:
                    cadres[page.id] = cadre(page)
                reps.append((rangs[r.page_id], r.y, r.x, f"{nom_page(page)}.{cadres[page.id].chemin(r.x, r.y)}", (r.x, r.y)))
            for q in f.implantations:
                if q.page_id in rangs:
                    reps.append((rangs[q.page_id], 0, 0, nom_page(pages[q.page_id]), None))
        if not reps:
            continue
        reps = sorted(dict.fromkeys(reps))
        if racine is None:
            racine = sortie.add_outline_item(TITRE_APPAREILS.get(projet.langue_sortie, TITRE_APPAREILS["fr"]), reps[0][0], is_open=False)
        libelle = texte_langue(ap.libelle, projet.langue_sortie)
        noeud = sortie.add_outline_item(f"{ap.repere} {libelle}".strip() if libelle else ap.repere, reps[0][0],
                                        parent=racine, is_open=False)
        vus: set = set()
        for rang, _y, _x, texte, point in reps:
            if (rang, texte) in vus:
                continue  # deux représentations dans la même colonne : un signet
            vus.add((rang, texte))
            vue = _vue_zoom(sortie.pages[rang].mediabox, tailles.get(rang), point, zoom) if point and zoom else None
            sortie.add_outline_item(texte, rang, parent=noeud, fit=Fit.fit_rectangle(*vue) if vue else Fit.fit())


DOSSIER_DOCUMENTS = "documents"
"""Sous-dossier du zip (et du dossier du profil) où vont les documents liés."""
DOCUMENTS_MAX = 200 * 1024 * 1024
"""Octets de documents copiés au plus dans un zip."""


@dataclass
class RapportDocuments:
    """Documents liés de l'export : copiés (`documents/nom` → cible du lien), absents (introuvables) et refusés (hors du
    dossier des documents, chemin absolu non permis, trop gros)."""

    copies: dict[str, str] = field(default_factory=dict)
    absents: list[str] = field(default_factory=list)
    refuses: list[str] = field(default_factory=list)
    fichiers: dict[str, Path] = field(default_factory=dict, repr=False)

    def en_dict(self) -> dict:
        return {"copies": [{"fichier": k, "lien": v} for k, v in self.copies.items()], "absents": self.absents,
                "refuses": self.refuses}


def _chemin_document(cible: str) -> str:
    if cible.lower().startswith("file:"):
        u = urlparse(cible)
        chemin = unquote(u.path)
        if re.match(r"^/[A-Za-z]:", chemin):  # file:///C:/…
            chemin = chemin[1:]
        return chemin
    return cible


def exporter_pdf_documents(session: Session, projet: Projet, structure: str | None = None,
                           noms: Iterable[str] | None = None, dossier: str | Path | None = None,
                           absolus: bool = False, **options) -> tuple[bytes, RapportDocuments]:
    """Zip du PDF du projet et des **documents liés** (« Extern verknüpfte Dokumente in Ausgabeverzeichnis kopieren »
    d'EPLAN) : chaque document visé par un hyperlien vers un fichier est copié sous `documents/` et le lien du PDF
    devient relatif vers sa copie (`documents/notice.pdf`), si bien que le zip décompressé garde ses liens.

    Un chemin relatif se lit dans `dossier` (défaut : `documents/` du dossier du profil) sans pouvoir en sortir ; un
    chemin absolu (ou `file:`) n'est lu qu'avec `absolus` (ligne de commande ; jamais par l'API). Un document introuvable
    ou refusé garde son lien et est rapporté. `options` : celles de `exporter_pdf`."""
    if dossier is None and projet.profil.dossier:
        dossier = Path(projet.profil.dossier) / DOSSIER_DOCUMENTS
    base = Path(dossier).resolve() if dossier is not None else None
    rapport = RapportDocuments()
    par_source: dict[Path, str] = {}
    total = 0

    def copier(cible: str) -> str | None:
        nonlocal total
        if cible in rapport.copies.values():
            return next(k for k, v in rapport.copies.items() if v == cible)
        chemin = _chemin_document(cible).replace("\\", "/")
        p = Path(chemin)
        if p.is_absolute() or re.match(r"^[A-Za-z]:/", chemin):
            if not absolus:
                rapport.refuses.append(cible)
                return None
            source = p.resolve()
        else:
            if base is None:
                rapport.absents.append(cible)
                return None
            source = (base / p).resolve()
            if not source.is_relative_to(base):
                rapport.refuses.append(cible)
                return None
        if not source.is_file():
            rapport.absents.append(cible)
            return None
        if source in par_source:
            rapport.copies.setdefault(par_source[source], cible)
            return par_source[source]
        taille = source.stat().st_size
        if total + taille > DOCUMENTS_MAX:
            rapport.refuses.append(cible)
            return None
        total += taille
        nom, n = source.name, 1
        pris = {PurePosixPath(k).name.casefold() for k in rapport.fichiers}
        while nom.casefold() in pris:
            n += 1
            nom = f"{source.stem}-{n}{source.suffix}"
        relatif = f"{DOSSIER_DOCUMENTS}/{nom}"
        rapport.fichiers[relatif] = source
        rapport.copies[relatif] = cible
        par_source[source] = relatif
        return relatif

    if options.get("pdfa"):  # EPLAN : « les documents liés sont ignorés dans ce format »
        raise ErreurDepot(msg("refus.pdf.pdfa_documents"))
    options["liens"] = True
    pdf = exporter_pdf(session, projet, structure, noms, documents=copier, **options)
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(nom_fichier_pdf(projet, structure), pdf)
        for relatif, source in rapport.fichiers.items():
            z.write(source, relatif)
    rapport.absents = list(dict.fromkeys(rapport.absents))
    rapport.refuses = list(dict.fromkeys(rapport.refuses))
    return tampon.getvalue(), rapport


def nom_fichier_pdf(projet: Projet, structure: str | None = None, langue: str | None = None) -> str:
    """`P1_S01.pdf` ; dans une autre langue que celle du projet : `P1_S01-de.pdf`."""
    import re

    base = re.sub(r'[<>:"/\\|?*\x00-\x1f=+&#]+', "_", f"{projet.code}{structure or ''}").strip(" ._") or "projet"
    suffixe = f"-{langue}" if langue and langue != projet.langue else ""
    return f"{base}{suffixe}.pdf"
