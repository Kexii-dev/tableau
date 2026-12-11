"""Rendu SVG d'une page : cadre, grille, cartouche, symboles, boîtes noires, liaisons (autoconnecting), renvois.

Le même rendu sert à l'éditeur (chaque objet porte `data-type`, `data-id`, sa position
`data-x` / `data-y` et selon le cas `data-rotation`, `data-miroir`, `data-variante` (A à H, comme EPLAN ; un
symbole placé porte aussi `data-variantes`, celles que son symbole admet), `data-direction`,
`data-largeur` / `data-hauteur` ; chaque port porte `data-port`) et à l'impression.

Une boîte noire (`data-type="boite_noire"`) est un rectangle en trait mixte, comme dans EPLAN ;
ses points de connexion d'appareil (`data-type="point_appareil"`, `data-cote`) portent leur
désignation à l'intérieur du bord, écrite verticalement sur les bords haut et bas. Dans une boîte d'automate,
un point de connexion automate porte aussi son adresse et son mnémonique (`data-automate` : id de la
fonction, `data-adresse`, `data-mnemonique`) ; un point de connexion automate dessiné seul les porte sous son repère. Une définition de câble
(`data-type="definition_cable"`, `data-x2` / `data-y2`) est un trait oblique portant le repère et le type
du câble ; chaque liaison coupée porte la désignation de son conducteur (`data-conducteur`). Un symbole de blindage
(`data-type="blindage"`, `data-x2` / `data-y2`, `data-raccord`, `data-direction`) est un ovale allongé autour des
liaisons, avec son point de blindage (point plein) à un bout. Dans l'éditeur seulement, un bord de macro
(`data-type="bord_macro"`, `data-nom`, `data-variante`, `data-macro` : fenetre ou symbole, `data-px` / `data-py` :
point d'insertion, `data-attribution` : affectation manuelle des objets) est un rectangle vert en trait mixte ; un texte ou graphique d'une boîte noire porte
`data-boite`. Les textes calculés (repères, renvois, image
des contacts, noms de potentiel, champs du cartouche) ne sont jamais saisis.

Une boîte d'automate posée sur une page de type `vue_ensemble` est la **vue d'ensemble automate**
(`data-vue-ensemble`) : chaque point y porte aussi son texte de fonction et le renvoi à sa représentation
multipolaire, qui renvoie en retour à la vue d'ensemble. Toute autre boîte noire posée sur une page
`vue_ensemble` est la **vue d'ensemble de l'appareil** (bobine et contacts, broches d'une fiche) : chaque
point y porte le renvoi à la représentation multipolaire de sa fonction. Un **renvoi de paire**
(`data-representation="paire"`) porte le renvoi à la représentation câblée de sa fonction, qui lui renvoie en
retour. Tout texte qui renvoie à une page porte le nom de
la page visée (`data-lien-page`) et la boîte qu'il occupe en mm (`data-lien-boite`) : renvois d'interruption,
image des contacts, renvois croisés, renvois de la vue d'ensemble, colonnes de page des rapports (`lien: page`
du formulaire). L'export PDF en fait des liens cliquables et l'éditeur un saut de page.

Un symbole **unifilaire** (page de type `unifilaire`) porte en travers de son premier trait une barre
oblique et le nombre de conducteurs qu'il représente (`data-conducteurs`), comme EPLAN ; sa fonction porte
les renvois croisés vers sa représentation multipolaire, qui renvoie en retour à l'unifilaire. Une page de
type `garde` (`g.garde`) n'a ni grille ni schéma : son formulaire y écrit le titre du projet, ses champs et
le logo du standard. Le **dessin libre** (`data-type="objet"`, `data-objet` : type) se pose sur toute page :
texte, note, cadre (trait mixte), ligne, rectangle, cercle, ellipse et polyligne, avec épaisseur et style
de trait.

Un projet modifié depuis sa dernière révision figée porte ses **nuages de révision**
(`data-type="nuage"`, `data-indice`) : un feston rouge autour de chaque zone changée, avec l'indice en
cours, et la **marque de modification** dans le cartouche (`page.modification`), comme les
Revisionswolken d'EPLAN. Ils se masquent par le réglage du projet et se voient dans le PDF.

Une page d'implantation dessine sa vue de face à l'échelle dans un groupe `g.implantation` (`data-echelle`,
`data-origine-x`, `data-origine-y` : coordonnées réelles = (page − origine) × échelle) : armoire, plaque de
montage, rails et goulottes (`data-type="objet_implantation"`, `data-objet` : type), accessoires de rail
(`data-type="accessoire_implantation"`), appareils placés (`data-type="implantation"`, `data-rotation`) avec
leur repère ; positions `data-x` / `data-y` en mm réels. Traits et textes gardent leur taille sur le papier ; cotes facultatives (`Page.cotes`).
Dans l'éditeur, les dégagements de montage des appareils (`g.degagements`, hachure bleue autour de l'appareil) et, sur
chaque appareil, `data-degagements` (vus sur la page : haut bas gauche droite) et `data-degagements-source`.
"""

from __future__ import annotations

import json
import math
import re
from html import escape
from typing import Any

from sqlalchemy.orm import object_session

from tableau.bibliotheque.svg import contenu_sur
from tableau.constats import dans_les_langues, deux_points, msg, traduit
from tableau.db.depot_schemas import (
    SchemaCalcule,
    cadre,
    cibles_liaison,
    directions_liaison,
    nom_page,
    point_du_port,
    representation_noeud,
)
from tableau.db.projets import StatutRevision, structure_de, texte_structure
from tableau.db.schemas import BoiteNoire, ObjetImplantation, Page, PlacementImplantation, PlacementSymbole
from tableau.schemas.geometrie import HAUTEUR_CARTOUCHE, VARIANTES_SANS_MIROIR, direction, transform_svg, transformer, variante
from tableau.standard.schema import ALIGNEMENTS_BLOC, POSITIONS_BLOC, propriete_affichable
from tableau.traduction import affichable

_VIEWBOX = re.compile(r'viewBox="([-\d.\s]+)"')

STYLE = """
.cadre{fill:none;stroke:#000;stroke-width:.5}
.grille{font:3px sans-serif;fill:#000;text-anchor:middle}
.sym{fill:none;stroke:#000;stroke-width:.35;stroke-linecap:round}
.sym text{stroke:none;fill:#000;font-family:sans-serif}
.fil{fill:none;stroke:#000;stroke-width:.35}
.fil.barre-phase{stroke-width:.8;stroke-linecap:square}
.nom-barre-phase{font:bold 2.5px sans-serif;fill:#000}
.pont{fill:none;stroke:#000;stroke-width:.6;stroke-linecap:round}
.cible-noeud{font:1.6px sans-serif;fill:#00488c}
.bout-libre{fill:#c92a2a;stroke:none}
.pont-fil{stroke-width:.35}
.pont circle{fill:#000;stroke:none}
.noeud{fill:#000}
.noeud-t{fill:none;stroke:#000;stroke-width:.5}
.rep{font:3.5px sans-serif;fill:#000}
.mar{font:2.2px sans-serif;fill:#333}
.fct{font:2.5px sans-serif;fill:#000}
.renvoi{font:2.5px sans-serif;fill:#00488c}
.pot{font:2.5px sans-serif;fill:#8a1c00}
.cart{font:2.5px sans-serif;fill:#000}
.cart .lib{fill:#555;font-size:2px}
.port{fill:transparent;stroke:none}
.cadre-emplacement{fill:none;stroke:#000;stroke-width:.35;stroke-dasharray:6 1.5 1 1.5}
.cadre-structure{fill:none;stroke:#000;stroke-width:.5;stroke-dasharray:8 1.5 1 1.5 1 1.5}
.boite-noire{fill:none;stroke:#000;stroke-width:.35;stroke-dasharray:6 1.5 1 1.5}
.point-appareil{fill:#000}
.cable{stroke:#000;stroke-width:.35}
.cable-rep{font:3px sans-serif;fill:#000}
.blindage{fill:none;stroke:#000;stroke-width:.25}
.point-blindage{fill:#000}
.bord-macro{fill:none;stroke:#0a7a3e;stroke-width:.3;stroke-dasharray:4 1 1 1}
.bord-macro-ref{stroke:#7a5a0a;stroke-dasharray:1 1}
.bord-macro-nom{font:2.5px sans-serif;fill:#0a7a3e}
.insertion-macro{fill:none;stroke:#0a7a3e;stroke-width:.25}
.conducteur{font:2.2px sans-serif;fill:#5a2d82}
.rapport text{font-family:sans-serif;fill:#000}
.rapport .titre{font-weight:bold}
.rapport .ent{font-weight:bold}
.rapport line{stroke:#000;stroke-width:.2}
.rapport .fin{stroke-width:.1;stroke:#888}
.rapport .suite{font-style:italic;fill:#555}
.cadre-rapport{fill:none;stroke:none;pointer-events:all}
.impl text{font-family:sans-serif;fill:#000}
.impl .armoire{fill:none;stroke:#000}
.impl .plaque{fill:#f3f3f1;stroke:#000}
.impl .rail{fill:#d9dadc;stroke:#000}
.impl .goulotte{fill:#ececec;stroke:#000}
.impl .jeu_barres{fill:#b87333;fill-opacity:.06;stroke:#8a5a2b}
.impl .barre{fill:#d98e4a;stroke:#000}
.impl .support-barres{fill:#e9e9e6;stroke:#000}
.impl text.pole-txt{fill:#5a3a1a}
.impl .appareil{fill:#fff;stroke:#000}
.impl .accessoire{fill:#cfd3d6;stroke:#000}
.impl .porte{fill:#f7f6f2;stroke:#000}
.impl .decoupe{fill:#fff;stroke:#000}
.impl .entree_cable{fill:#fff;stroke:#000}
.impl .passage{fill:#fdf1e3;stroke:#d07a1c}
.impl .plage{fill:#2f8f9d;fill-opacity:.08;stroke:#2f8f9d}
.impl text.plage-txt{fill:#2f8f9d}
.impl .zone_interdite{fill:url(#hachure-zone-interdite);stroke:#b03a2e}
.impl text.zone-txt{fill:#b03a2e}
.impl .usinages{pointer-events:none}
.impl .usinage{fill:#fff;stroke:#1f4e9c}
.impl .usinage.trou{stroke:#c0392b}
.impl .usinage.taraudage{stroke:#1e8449}
.impl .zone-gabarit{fill:url(#hachure-zone-interdite);stroke:#b03a2e;fill-opacity:.6}
.impl .degagements{pointer-events:none}
.impl .degagement{fill:url(#hachure-degagement);fill-rule:evenodd;stroke:#4f7fb3;stroke-dasharray:2 1.5}
.impl .chemin{fill:rgba(125,60,200,.06);stroke:none}
.impl .chemin-axe{stroke:#7d3cc8;fill:none}
.impl text.chemin-txt{fill:#7d3cc8}
.impl .cote{stroke:#00488c;fill:none}
.impl text.cote-txt{fill:#00488c}
.impl .legende-armoire{pointer-events:none}
.impl text.legende-entete{font-weight:bold}
.topo text{font:2.5px sans-serif;fill:#7a1f1f}
.topo .topo-chemin{fill:none;stroke:#7a1f1f;stroke-width:.6;stroke-linecap:round;stroke-linejoin:round}
.topo .topo-chemin.genere{stroke:#c8641e;stroke-dasharray:2 1.2;stroke-width:.4}
.topo .topo-prise{fill:none;stroke:transparent;stroke-width:3}
.topo .topo-prise-point{fill:transparent;stroke:none}
.topo .topo-point{fill:#7a1f1f;stroke:none}
.topo .topo-structure{fill:#fff;stroke:#7a1f1f;stroke-width:.4}
.topo .topo-cible{fill:#fff;stroke:#1f4e9c;stroke-width:.4}
.topo text.topo-cible-txt{fill:#1f4e9c}
.unifilaire{fill:none;stroke:#000;stroke-linecap:round}
.unifilaire text{stroke:none;fill:#000}
.conducteurs{font:2.5px sans-serif;fill:#000}
.dessin{fill:none;stroke:#000;stroke-linecap:round;stroke-linejoin:round}
.garde text{font-family:sans-serif;fill:#000}
.garde .titre{font-weight:bold}
.garde .lib{fill:#555}
.garde line{stroke:#000;stroke-width:.3}
.nuage{fill:none;stroke:#c8102e;stroke-width:.4}
.nuage text{stroke:none;fill:#c8102e;font:3px sans-serif;font-weight:bold}
"""


def _contenu(geometrie: str) -> str:
    """Contenu d'un SVG de bibliothèque (symbole, variante, image des contacts, logo), réécrit depuis son arbre par la
    liste blanche : jamais le texte source, qui pourrait porter du HTML actif (l'éditeur insère la page par innerHTML)."""
    return contenu_sur(geometrie)


_TEXTE_SVG = re.compile(r"<text\b([^>]*)>")
_ATTR_X = re.compile(r'\sx="([-0-9.eE]+)"')
_ANCRES_MIROIR = {"start": "end", "end": "start"}


def _contenu_miroir(geometrie: str) -> str:
    """Contenu d'un symbole retourné en miroir (variante E à H sans dessin propre) : les textes du dessin sont
    retournés une seconde fois autour de leur point d'ancrage et leur alignement inversé, pour rester lisibles,
    comme les textes d'une variante miroir d'EPLAN."""
    def texte(m: re.Match) -> str:
        attrs = m.group(1)
        x = float(mx.group(1)) if (mx := _ATTR_X.search(attrs)) else 0.0
        ancre = re.search(r'\stext-anchor="(\w+)"', attrs)
        if ancre:
            attrs = attrs.replace(ancre.group(0), f' text-anchor="{_ANCRES_MIROIR.get(ancre.group(1), ancre.group(1))}"')
        else:
            attrs += ' text-anchor="end"'
        if " transform=" in attrs:  # texte déjà transformé : le retourner autour de son ancrage, transformation gardée
            return f'<g transform="matrix(-1 0 0 1 {2 * x:g} 0)"><text{attrs}>'
        return f'<text{attrs} transform="matrix(-1 0 0 1 {2 * x:g} 0)">'

    contenu = _contenu(geometrie)
    if "<text" not in contenu:
        return contenu
    contenu = _TEXTE_SVG.sub(texte, contenu)
    # Fermer les groupes ouverts autour des textes déjà transformés.
    return re.sub(r'(<g transform="matrix\(-1 0 0 1 [-0-9.eE]+ 0\)"><text\b[^>]*>.*?</text>)', r"\1</g>", contenu, flags=re.S)


def _boite(geometrie: str) -> tuple[float, float, float, float]:
    m = _VIEWBOX.search(geometrie)
    if not m:
        return (0, 0, 10, 10)
    x, y, w, h = (float(v) for v in m.group(1).split())
    return x, y, w, h


def _texte(x: float, y: float, contenu: str, classe: str, ancre: str = "start", **attrs: Any) -> str:
    extra = "".join(f' {k.replace("_", "-")}="{escape(str(v))}"' for k, v in attrs.items())
    return f'<text x="{x:g}" y="{y:g}" class="{classe}" text-anchor="{ancre}"{extra}>{escape(contenu)}</text>'


LARGEUR_CARACTERE = 0.55
"""Largeur moyenne d'un caractère, en part de la taille du texte (même estimation que `_couper`)."""
LARGEUR_CARACTERE_MAX = 0.75
"""Largeur d'un caractère large (capitales M, W, D…), en part de la taille : pour placer un texte après un autre
sans risque de chevauchement."""
HAUTEUR_IMAGE_CONTACTS = 2.4
"""Hauteur (mm) du dessin « image des contacts » d'un contact, à la hauteur d'une ligne de l'image des contacts."""


def boite_texte(x: float, y: float, texte: str, taille: float, ancre: str = "start", dx: float = 0.0, dy: float = 0.0,
                rotation: float = 0) -> tuple[float, float, float, float]:
    """Rectangle (x0, y0, x1, y1) occupé par un texte, en mm sur la page. `dx`/`dy` : translation du groupe qui
    le porte ; `rotation` : rotation autour de son point d'ancrage (-90 : écrit de bas en haut)."""
    larg = LARGEUR_CARACTERE * taille * len(texte)
    x0 = {"start": x, "middle": x - larg / 2, "end": x - larg}[ancre]
    b = (x0, y - taille * 0.85, x0 + larg, y + taille * 0.25)
    if rotation:
        a = math.radians(rotation)
        co, si = math.cos(a), math.sin(a)
        pts = [(x + (px - x) * co - (py - y) * si, y + (px - x) * si + (py - y) * co)
               for px, py in ((b[0], b[1]), (b[2], b[1]), (b[0], b[3]), (b[2], b[3]))]
        b = (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))
    return (b[0] + dx, b[1] + dy, b[2] + dx, b[3] + dy)


_LIEN_DETECTE = re.compile(r"^(?:https?://|mailto:|www\.)\S+$", re.IGNORECASE)


def lien_detecte(texte: str | None) -> str | None:
    """Texte qui est lui-même un hyperlien (site ou courriel), comme EPLAN reconnaît un hyperlien saisi en valeur
    de propriété, sur la page comme dans les rapports : `https://…`, `http://…`, `www.…`, `mailto:…`."""
    t = (texte or "").strip()
    if not t or not _LIEN_DETECTE.match(t):
        return None
    return "https://" + t if t.lower().startswith("www.") else t


def _texte_renvoi(x: float, y: float, texte: str, classe: str, ancre: str = "start", *, page: Any = None,
                  taille: float = 2.5, dx: float = 0.0, dy: float = 0.0, rotation: float = 0, url: str | None = None,
                  **attrs: Any) -> str:
    """Texte qui renvoie à une page : il porte le nom de la page visée (`data-lien-page`) et la boîte qu'il
    occupe en mm (`data-lien-boite`), dont l'export PDF fait un lien cliquable et l'éditeur un saut de page.

    `url` : hyperlien vers un site, un courriel ou un document (`data-lien-url`), comme l'hyperlien d'EPLAN ;
    lien du PDF, Ctrl+clic dans l'éditeur."""
    point = None
    if page is not None and not isinstance(page, str):  # un renvoi calculé : sa page et le point de l'objet visé
        page, point = page.page, page.point
    if not page and not url:
        return _texte(x, y, texte, classe, ancre, **attrs)
    boite = boite_texte(x, y, texte, taille, ancre, dx, dy, rotation)
    lien = ({"data_lien_page": page} if page else {"data_lien_url": url}) | {"data_lien_boite": " ".join(f"{v:g}" for v in boite)}
    if page and point is not None:  # le saut du PDF zoome sur l'objet visé (réglage `zoom` de l'export)
        lien |= {"data_lien_point": f"{point[0]:g} {point[1]:g}"}
    return _texte(x, y, texte, classe, ancre, **lien, **attrs)


def _texte_propriete(x: float, y: float, texte: str, classe: str, ancre: str = "start", *, taille: float = 2.5,
                     **attrs: Any) -> str:
    """Valeur de propriété écrite sur la page (cartouche, page de garde, en-tête et cellules de rapport) : un
    hyperlien saisi en valeur est cliquable (`lien_detecte`)."""
    return _texte_renvoi(x, y, texte, classe, ancre, taille=taille, url=lien_detecte(texte), **attrs)


def _renvois_cote_a_cote(liste, x: float, y: float, ancre: str, dx: float = 0.0, dy: float = 0.0, taille: float = 2.5) -> str:
    """Renvois écrits à la suite (`/21.3 /22.1`), chacun cliquable vers sa page."""
    if not liste:
        return _texte(x, y, "?", "renvoi", ancre)
    car = LARGEUR_CARACTERE * taille
    total = car * (sum(len(r.texte) for r in liste) + len(liste) - 1)
    pos = x if ancre != "end" else x - total
    morceaux = []
    for r in liste:
        morceaux.append(_texte_renvoi(pos, y, r.texte, "renvoi", "start", page=r, taille=taille, dx=dx, dy=dy))
        pos += car * (len(r.texte) + 1)
    return "".join(morceaux)


def _pos(o) -> str:
    """Position de l'objet pour l'éditeur (il ne la déduit pas du dessin)."""
    return f' data-x="{o.x:g}" data-y="{o.y:g}"'


def valeurs_cartouche(page: Page, sc: SchemaCalcule) -> dict[str, str]:
    """Contexte des sources de champ (`projet.titre`, `page.page_x_sur_n`, `structure.+`…)."""
    from tableau.db.revisions_pages import indice_page, texte_signature

    projet = sc.projet
    revisions = [r for r in projet.revisions if r.statut is StatutRevision.FIGEE]
    derniere = revisions[-1] if revisions else (projet.revisions[-1] if projet.revisions else None)
    rang, total = sc.rang_page.get(page.id, (1, 1))
    langue = projet.langue_sortie
    v: dict[str, Any] = {
        "organisation.nom": projet.profil.organisation.nom,
        "projet.titre": projet.titre, "projet.code": projet.code,
        "page.numero": page.numero, "page.nom": dans_les_langues(page.nom, langue),
        "page.nom_complet": nom_page(page), "page.page_x_sur_n": f"{rang}/{total}", "page.nombre": str(total),
        "page.type": page.type, "structure.texte": texte_structure(page),
        "page.echelle": _texte_echelle(page) if page.type in ("implantation", "topologie") else None,
        "revision.indice": (derniere.indice or f"({derniere.base_indice or '-'})") if derniere else None,
        "revision.date": derniere.date_revision.isoformat() if derniere else None,
        "revision.historique": "; ".join(f"{r.indice} {r.description}" for r in revisions if r.indice) or None,
        "revision.description": derniere.description if derniere else None,
        "revision.statut": derniere.statut.value if derniere else None,
        # Marque de modification de la page (Änderungsvermerk d'EPLAN) : l'indice en cours si la page a
        # changé depuis la dernière révision figée, vide sinon.
        "page.modification": (sc.nuages.get(page.id) or {}).get("indice"),
        "page.modifiee": "oui" if page.id in sc.nuages else None,
        "page.nb_modifications": str(len((sc.nuages.get(page.id) or {}).get("zones", []))) if page.id in sc.nuages else None,
    }
    for aspect, r in structure_de(page).items():
        v[f"structure.{aspect}"] = r.code
        v[f"structure.{aspect}.description"] = dans_les_langues(r.description, langue)
    for k, val in projet.proprietes.items():
        v[f"projet.{k}"] = val
    if derniere is not None:  # vérifié et validé de la révision du projet (distincts des visas)
        v["revision.verifie_par"], v["revision.verifie_le"] = derniere.verifie_par, derniere.verifie_le
        v["revision.valide_par"], v["revision.valide_le"] = derniere.valide_par, derniere.valide_le
        v["revision.verifie"] = texte_signature(derniere.verifie_par, derniere.verifie_le)
        v["revision.valide"] = texte_signature(derniere.valide_par, derniere.valide_le)
    # Révision de la page (indice propre à la page, comme la révision de page d'EPLAN) : sa dernière révision
    # de page figée, avec sa vérification et sa validation.
    entrees = sc.revisions_pages.get(page.id) or []
    if entrees:
        e = entrees[-1]
        v["page.revision.indice"] = indice_page(entrees) or e.affichage
        v["page.revision.date"] = e.revision.date_revision.isoformat()
        v["page.revision.description"] = e.description_affichee
        v["page.revision.motif"] = e.motif
        v["page.revision.projet"] = e.revision.indice or ""
        v["page.revision.historique"] = "; ".join(f"{x.indice} {x.description_affichee}" for x in entrees if x.indice) or None
        v["page.revision.verifie_par"], v["page.revision.verifie_le"] = e.verifie_par, e.verifie_le
        v["page.revision.valide_par"], v["page.revision.valide_le"] = e.valide_par, e.valide_le
        v["page.revision.verifie"] = texte_signature(e.verifie_par, e.verifie_le)
        v["page.revision.valide"] = texte_signature(e.valide_par, e.valide_le)
    # Vérifié / validé saisis dans les propriétés de la page (« Geprüft von », « Freigegeben von » d'EPLAN), à
    # tout moment, sans révision figée.
    # Date et auteur de la dernière modification de la page (« Bearbeitet am / von » d'EPLAN), tenus à jour par
    # tout changement de la page ou d'un objet posé dessus ; lus une fois par page et par calcul.
    if page.id not in sc.modifications_pages and (session := object_session(page)) is not None:
        from tableau.db.resume_projets import derniere_modification_page

        sc.modifications_pages[page.id] = derniere_modification_page(session, page)
    quand, par = sc.modifications_pages.get(page.id, (page.modifie_le, page.modifie_par))
    v["page.modifie_le"], v["page.modifie_par"] = (quand.date().isoformat() if quand else None), par
    v["page.verifie_par"], v["page.verifie_le"] = page.verifie_par, page.verifie_le
    v["page.valide_par"], v["page.valide_le"] = page.valide_par, page.valide_le
    v["page.verifie"] = texte_signature(page.verifie_par, page.verifie_le)
    v["page.valide"] = texte_signature(page.valide_par, page.valide_le)
    for k, val in page.proprietes.items():
        v[f"page.{k}"] = val
    if derniere is not None:
        for code, visa in derniere.visas.items():
            v[f"visa.{code}"] = f"{visa['par']} {visa['le']}"
    return {k: "" if x is None else str(x) for k, x in v.items()}


def rendre_page(page: Page, sc: SchemaCalcule, editeur: bool = False) -> str:
    c = cadre(page)
    from tableau.db.depot_schemas import _gabarit_cartouche

    gabarit = _gabarit_cartouche(page.projet, page.cartouche)
    moteur_reperage = None
    out: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {c.largeur:g} {c.hauteur:g}" '
        f'width="{c.largeur:g}mm" height="{c.hauteur:g}mm" data-page="{page.id}">',
        f"<style>{STYLE}</style>",
        f'<rect width="{c.largeur:g}" height="{c.hauteur:g}" fill="#fff"/>',
        f'<rect class="cadre" x="{c.x0:g}" y="{c.y0:g}" width="{c.x1 - c.x0:g}" height="{c.y1 - c.y0:g}"/>',
        f'<line class="cadre" x1="{c.x0:g}" y1="{c.y_cartouche:g}" x2="{c.x1:g}" y2="{c.y_cartouche:g}"/>',
    ]
    # Grille : libellés des colonnes en haut, des lignes à gauche. Une page de garde n'en a pas (EPLAN).
    grille = page.type != "garde"
    lc, hl = c.largeur_colonne(), c.hauteur_ligne()
    if grille:
        for i, col in enumerate(c.colonnes):
            x = c.x0 + i * lc
            if i:
                out.append(f'<line class="cadre" x1="{x:g}" y1="{c.y0:g}" x2="{x:g}" y2="{c.y0 + 3:g}"/>')
            out.append(_texte(x + lc / 2, c.y0 - 1.5, col, "grille", "middle"))
        for j, lig in enumerate(c.lignes):
            y = c.y0 + j * hl
            out.append(_texte(c.x0 - 4, y + hl / 2 + 1, lig, "grille", "middle"))
    if editeur and grille:
        out.append('<g class="trame" opacity=".25">')
        pas = 5.0
        x = c.x0
        while x <= c.x1:
            out.append(f'<line x1="{x:g}" y1="{c.y0:g}" x2="{x:g}" y2="{c.y_cartouche:g}" stroke="#9ab" stroke-width=".05"/>')
            x += pas
        y = c.y0
        while y <= c.y_cartouche:
            out.append(f'<line x1="{c.x0:g}" y1="{y:g}" x2="{c.x1:g}" y2="{y:g}" stroke="#9ab" stroke-width=".05"/>')
            y += pas
        out.append("</g>")

    # Cartouche : champs liés aux données.
    valeurs = valeurs_cartouche(page, sc)
    langue = page.projet.langue_sortie
    champs = list(gabarit.champs)
    if champs:
        n_col = min(6, len(champs))
        largeur = (c.x1 - c.x0) / n_col
        hauteur = HAUTEUR_CARTOUCHE / ((len(champs) + n_col - 1) // n_col)
        for k, ch in enumerate(champs):
            x = c.x0 + (k % n_col) * largeur
            y = c.y_cartouche + (k // n_col) * hauteur
            libelle = dans_les_langues(ch.libelle, langue, defaut=ch.code)
            out.append(f'<rect class="cadre" x="{x:g}" y="{y:g}" width="{largeur:g}" height="{hauteur:g}" stroke-width=".2"/>')
            out.append(f'<g class="cart" data-champ="{escape(ch.code)}">{_texte(x + 1, y + 2.5, libelle, "lib")}'
                       f'{_texte_propriete(x + 1, y + hauteur - 1.2, valeurs.get(ch.source, ""), "val")}</g>')

    # Page de rapport : contenu généré (formulaire), ou recalculé dans la langue de sortie du PDF.
    if contenu_rapport := sc.rapports_sortie.get(page.id) or page.contenu:
        out.append(_rapport(contenu_rapport, c, page.projet.langue_sortie))

    # Page de garde : titre, champs du projet et logo, mis en page par le formulaire du standard.
    if page.type == "garde" and sc.gardes.get(page.id):
        out.append(_garde(sc.gardes[page.id], c, page.projet.langue_sortie))

    # Dessin libre (graphique), sur toute page.
    for o in page.objets:
        out.append(_objet_graphique(o, valeurs, editeur, sc.integres_sortie.get(o.id)))

    # Implantation : vue de face à l'échelle.
    if page.type == "implantation" or page.objets_implantation or page.placements_implantation:
        out.append(_implantation(page, c, editeur))

    # Topologie : réseau de chemins de routage entre armoires et appareils de terrain.
    if page.objets_topologie:
        out.append(_topologie(page, editeur))

    # Liaisons (autoconnecting) et points de définition. Un segment dont toutes les connexions sont portées par une
    # même barre de phase se dessine en trait de barre (épais), la désignation de la barre une fois par page.
    potentiel_ligne = {}
    connexions_ligne: dict[Any, str] = {}
    barre_ligne: dict[Any, str] = {}
    traits_barre: dict[str, list[Any]] = {}
    for k, s in enumerate(sc.segments.get(page.id, [])):
        p = sc.potentiel_segment.get((page.id, k))
        barre = barre_du_segment(sc, page.id, k)
        if barre is not None:
            traits_barre.setdefault(barre, []).append(s)
        if s.ligne is not None:  # ligne de liaison dessinée : tracée avec son objet, plus bas
            potentiel_ligne[s.ligne] = p
            connexions_ligne[s.ligne] = _connexions_segment(sc, page.id, k) if editeur else ""
            if barre is not None:
                barre_ligne[s.ligne] = barre
            continue
        titre = f"<title>{escape(p.libelle)}</title>" if p else ""
        # Éditeur : le potentiel du segment (menu contextuel « Liaison / potentiel » : propriétés, surligner).
        pot = f' data-potentiel="{p.numero}"' if editeur and p is not None else ""
        pot = (_connexions_segment(sc, page.id, k) if editeur else "") + pot  # menu contextuel : échanger source et cible
        classe = "fil" if barre is None else f'fil barre-phase" data-barre="{escape(barre)}'
        out.append(f'<line class="{classe}" x1="{s.x1:g}" y1="{s.y1:g}" x2="{s.x2:g}" y2="{s.y2:g}"{pot}>{titre}</line>')
    for li in page.lignes_liaison:
        out.append(_ligne_liaison(li, potentiel_ligne, editeur, barre_ligne.get(li.id), connexions_ligne.get(li.id, "")))
    for barre, traits in traits_barre.items():
        out.append(_nom_barre_phase(barre, traits))
    noeuds = _representation_noeuds(page)
    for s in page.liaisons:
        dirs = directions_liaison(s)
        cibles = cibles_liaison(s)
        rep = representation_noeud(s, noeuds) if s.type != "angle" else None  # propre au nœud, sinon le projet
        if rep == "point":  # point de connexion (CEI 60617)
            out.append(f'<circle class="noeud" cx="{s.x:g}" cy="{s.y:g}" r=".7"/>')
        elif s.type == "t":  # dérivation dessinée en T (EPLAN : « mit Zielfestlegung »)
            out.append(_noeud_en_t(s, dirs))
        if cibles:  # ordre de câblage choisi au nœud : 1re et 2e cible numérotées, comme les variantes d'EPLAN
            pas = {"droite": (1.6, -0.6), "gauche": (-1.6, -0.6), "bas": (0.6, 2.2), "haut": (0.6, -1.2)}
            for n, d in enumerate(cibles, 1):
                out.append(_texte(s.x + pas[d][0], s.y + pas[d][1], str(n) if len(cibles) > 1 else "→", "cible-noeud",
                                  "end" if d == "gauche" else "start"))
        if editeur:
            bras = {"droite": (2, 0), "gauche": (-2, 0), "bas": (0, 2), "haut": (0, -2)}
            traits = "".join(f'<line x1="{s.x:g}" y1="{s.y:g}" x2="{s.x + bras[d][0]:g}" y2="{s.y + bras[d][1]:g}"/>' for d in dirs)
            out.append(f'<g data-type="liaison" data-id="{s.id}"{_pos(s)} data-rotation="{s.rotation}" data-variante="{variante(s.rotation)}" '
                       f'data-variantes="{" ".join(VARIANTES_SANS_MIROIR)}" data-noeud="{s.type}" data-bras="{" ".join(dirs)}" '
                       f'data-representation="{s.representation or ""}" '
                       f'data-cibles="{",".join(cibles)}" class="liaison" stroke="#00488c" stroke-width=".3">{traits}'
                       f'<circle cx="{s.x:g}" cy="{s.y:g}" r="1.6" fill="transparent" stroke="none"/></g>')
    for dp in page.definitions:
        p = next((sc.potentiel_segment.get((page.id, k)) for k, s in enumerate(sc.segments.get(page.id, [])) if s.contient(dp.x, dp.y)), None)
        texte = (p.libelle if p else None) or dp.nom or dp.tension or dp.role or ""
        out.append(f'<g data-type="definition" data-id="{dp.id}"{_pos(dp)}><circle cx="{dp.x:g}" cy="{dp.y:g}" r=".6" fill="#8a1c00"/>'
                   f'{_texte(dp.x + 1, dp.y - 1, texte, "pot")}</g>')
    for dl in page.definitions_liaison:
        texte = " ".join(str(x) for x in (dl.numero, dl.couleur, f"{dl.section:g} mm²" if dl.section else None,
                                          f"P{dl.paire}" if dl.paire else None, "ext." if dl.externe else None,
                                          "⇄" if dl.inverse and editeur else None) if x)  # sens échangé : écran seulement
        auto = (' data-automatique="true"' if dl.automatique else "") + (' data-externe="true"' if dl.externe else "") \
            + (' data-inverse="true"' if dl.inverse else "") + (' data-garder-fil="true"' if dl.garder_fil else "")
        if editeur and (seg := sc.segment_definition.get(dl.id)) is not None:
            auto += _connexions_segment(sc, *seg)
        etiquette = _texte(dl.x + 1, dl.y - 1, texte, "mar")
        if dl.garder_fil and editeur:  # garder un fil (E-08-048) : « ≠ » (pas de pont), écran seulement ; infobulle par l'éditeur
            etiquette = etiquette.removesuffix("</text>") + f'<tspan class="garder-fil">{" " if texte else ""}≠</tspan></text>'
        out.append(f'<g data-type="definition_liaison" data-id="{dl.id}"{_pos(dl)}{auto}>{etiquette}</g>')

    # Définitions de câble : trait, repère et type ; désignation du conducteur sur chaque liaison coupée.
    for d in page.definitions_cable:
        out.append(_cable(d, page, sc, editeur))
    # Blindages : ovale allongé autour des liaisons coupées, point de blindage à un bout.
    for b in page.blindages:
        out.append(_blindage(b, page, editeur))

    # Interruptions : flèche, clé et renvois.
    fleches = {"droite": "0,-1.5 3,0 0,1.5", "gauche": "0,-1.5 -3,0 0,1.5", "bas": "-1.5,0 0,3 1.5,0", "haut": "-1.5,0 0,-3 1.5,0"}
    for i in page.interruptions:
        (xc, yc, ancre), (xr, yr) = disposition_interruption(i.direction, i.cle)
        renvois = _renvois_cote_a_cote(sc.renvois_interruption.get(i.id, []), xr, yr, ancre, i.x, i.y)
        mode = (' data-source-etoile="true"' if i.source_etoile else "") + (' data-tous-renvois="true"' if i.tous_renvois else "")
        out.append(f'<g data-type="interruption" data-id="{i.id}"{_pos(i)} data-direction="{i.direction}" data-cle="{escape(i.cle)}"{mode} '
                   f'transform="translate({i.x:g} {i.y:g})">'
                   f'<polyline class="fil" points="{fleches[i.direction]}"/>'
                   f'<circle r="2" fill="transparent"/>'
                   f'{_texte(xc, yc, i.cle, "pot", ancre)}{renvois}</g>')

    # Ponts de bornes (Brücken d'EPLAN) entre bornes représentées sur la page.
    for pd in sc.ponts.get(page.id, []):
        out.append(_pont(pd))
    for rp in sc.renvois_pont.get(page.id, []):
        out.append(_renvoi_pont(rp))

    # Symboles.
    for p in page.placements:
        out.append(_symbole(p, sc, editeur))
    for b in page.boites_noires:
        out.append(_boite_noire(b, sc, editeur))

    # Bords de macro (Makrokasten d'EPLAN) et points de coupure (« Verbindung unterbrechen ») : objets d'édition, ni imprimés
    # ni exportés.
    if editeur:
        for pc in page.coupures:
            out.append(_coupure(pc))
        for bm in page.bords_macro:
            out.append(_bord_macro(bm))

    # Nuages de révision, par-dessus le schéma (Revisionswolken d'EPLAN).
    if page.id in sc.nuages:
        out.append(_nuages(sc.nuages[page.id], c))
    out.append("</svg>")
    del moteur_reperage
    return "\n".join(out)


def disposition_interruption(direction: str, cle: str, taille: float = 2.5) -> tuple[tuple[float, float, str], tuple[float, float]]:
    """Place la clé et les renvois d'une interruption dans son repère (point de raccordement en 0, 0 ; flèche de
    3 mm vers `direction`, 3 mm de large) : ((x, y, ancre) de la clé, (x, y) des renvois, même ancre).

    Comme EPLAN, les textes se lisent à côté de la flèche, sans la toucher ni se chevaucher :
    - flèche horizontale : au-delà de la pointe, la clé au-dessus de l'axe de la liaison, les renvois dessous ;
    - flèche verticale : à droite de la flèche, à sa hauteur, la clé puis les renvois sur la même ligne (empilés
      au-dessus de la flèche, ils se collaient l'un sur l'autre contre la liaison)."""
    if direction in ("droite", "gauche"):
        x, ancre = (4.0, "start") if direction == "droite" else (-4.0, "end")
        return (x, -1.0, ancre), (x, 3.2)
    y = (1.5 if direction == "bas" else -1.5) + taille * 0.3  # ligne de base : texte centré sur la flèche
    # Largeur majorée : une clé est souvent en capitales (`+24VDC`), plus larges que la moyenne.
    return (3.0, y, "start"), (3.0 + LARGEUR_CARACTERE_MAX * taille * len(cle) + 1.5, y)


def _coupure(c) -> str:
    """Point de coupure, à l'écran seulement : petite croix en pointillé sur la liaison supprimée (EPLAN ne le dessine
    pas à l'impression ; l'éditeur doit le montrer pour qu'on puisse le sélectionner)."""
    x, y = c.x, c.y
    return (f'<g data-type="coupure" data-id="{c.id}"{_pos(c)} class="coupure">'
            f'<line x1="{x - 1:g}" y1="{y - 1:g}" x2="{x + 1:g}" y2="{y + 1:g}"/>'
            f'<line x1="{x - 1:g}" y1="{y + 1:g}" x2="{x + 1:g}" y2="{y - 1:g}"/>'
            f'<circle cx="{x:g}" cy="{y:g}" r="1.6" fill="transparent" stroke="none"/></g>')


def _bord_macro(b) -> str:
    """Bord de macro : rectangle en trait mixte, le nom et la variante de la macro en haut à gauche, le point
    d'insertion marqué d'une croix cerclée (la poignée d'EPLAN)."""
    px, py = b.insertion_x, b.insertion_y
    manuel = ' data-attribution="1"' if b.attribution_manuelle else ""  # affectation manuelle des objets
    d = b.description or {}
    description = dans_les_langues(d, b.page.projet.langue_sortie)  # « Beschreibung » : nom de la macro créée
    if description:
        manuel += f' data-description="{escape(description)}"'
    return (f'<g data-type="bord_macro" data-id="{b.id}"{_pos(b)} data-largeur="{b.largeur:g}" data-hauteur="{b.hauteur:g}" '
            f'data-nom="{escape(b.nom)}" data-variante="{b.variante}" data-macro="{b.type}" data-usage="{b.usage}" '
            f'data-px="{px:g}" data-py="{py:g}"{manuel}>'
            f'<rect class="bord-macro{" bord-macro-ref" if b.usage == "referencant" else ""}" x="{b.x:g}" y="{b.y:g}" '
            f'width="{b.largeur:g}" height="{b.hauteur:g}"/>'
            # prise sur le bord seulement : l'intérieur laisse sélectionner ce que le bord contient
            f'<rect x="{b.x:g}" y="{b.y:g}" width="{b.largeur:g}" height="{b.hauteur:g}" fill="none" stroke="transparent" '
            f'stroke-width="1.5" pointer-events="stroke"/>'
            f'{_texte(b.x + 1, b.y + 3, f"{b.nom} ({b.variante})" + (" symbole" if b.type == "symbole" else "")
                     + (" ↗" if b.usage == "referencant" else ""), "bord-macro-nom")}'
            f'<g class="insertion-macro"><circle cx="{px:g}" cy="{py:g}" r="1.2"/>'
            f'<line x1="{px - 2:g}" y1="{py:g}" x2="{px + 2:g}" y2="{py:g}"/><line x1="{px:g}" y1="{py - 2:g}" x2="{px:g}" y2="{py + 2:g}"/></g>'
            f'</g>')


def _arcs_nuage(x1: float, y1: float, x2: float, y2: float, rayon: float) -> str:
    """Festons d'un côté du nuage : des demi-cercles bombés vers l'extérieur (le tour se parcourt dans
    le sens des aiguilles d'une montre, `sweep=1`)."""
    longueur = math.hypot(x2 - x1, y2 - y1)
    n = max(1, round(longueur / (2 * rayon)))
    pas = longueur / n
    ux, uy = (x2 - x1) / longueur, (y2 - y1) / longueur
    r = pas / 2
    return "".join(f"A{r:g} {r:g} 0 0 1 {x1 + ux * pas * (k + 1):g} {y1 + uy * pas * (k + 1):g}" for k in range(n))


def _nuages(nuage: dict, c) -> str:
    """Nuage de révision autour de chaque zone modifiée, avec l'indice à côté (comme EPLAN).

    Une page modifiée sans zone localisable (page ajoutée vide, instantané d'un format antérieur aux
    zones) ne porte que sa marque de modification dans le cartouche."""
    from tableau.db.nuages import MARGE

    indice = nuage.get("indice") or ""
    morceaux = [f'<g class="nuage" data-type="nuage" data-indice="{escape(indice)}" '
                f'data-zones="{len(nuage.get("zones", []))}">']
    for boite in nuage.get("zones", []):
        x0, y0, x1, y1 = (float(v) for v in boite)
        x0, y0 = max(c.x0 - 1, x0 - MARGE), max(c.y0 - 1, y0 - MARGE)
        x1, y1 = min(c.x1 + 1, x1 + MARGE), min(c.y_cartouche + 1, y1 + MARGE)
        rayon = min(3.0, max(1.2, (x1 - x0) / 6, (y1 - y0) / 6))
        chemin = (f"M{x0:g} {y0:g}" + _arcs_nuage(x0, y0, x1, y0, rayon) + _arcs_nuage(x1, y0, x1, y1, rayon)
                  + _arcs_nuage(x1, y1, x0, y1, rayon) + _arcs_nuage(x0, y1, x0, y0, rayon) + "Z")
        morceaux.append(f'<path d="{chemin}"/>')
        if indice:  # à gauche au-dessus du nuage : les textes d'une fonction sont à sa droite
            morceaux.append(_texte(x0 - 0.8, y0 - 0.8, indice, "ind", "end"))
    morceaux.append("</g>")
    return "".join(morceaux)


def _objet_graphique(o, valeurs: dict[str, str] | None = None, editeur: bool = False, donnees: dict | None = None) -> str:
    """Dessin libre : texte, note, cadre (trait mixte), ligne, rectangle, cercle, ellipse, polyligne, texte spécial.

    Un texte spécial (« Sondertext » d'EPLAN, `data-objet="special"`, `data-special` : sa source) écrit la valeur à
    jour de sa source (`valeurs` : celles du cartouche) ; vide, l'éditeur montre la source entre chevrons.

    Chaque objet porte sa position (`data-x`, `data-y`) et, selon le cas, `data-x2` / `data-y2`,
    `data-points`, `data-largeur` / `data-hauteur` : l'éditeur les reprend tels quels."""
    from tableau.db.schemas import EPAISSEUR_TRAIT, TIRETS

    if o.type == "rapport":  # rapport intégré : le tableau de son formulaire, dans son cadre
        return _rapport_integre(o, editeur, donnees)
    trait = o.epaisseur or EPAISSEUR_TRAIT
    tirets = TIRETS.get(o.style or "continu")
    style = f' stroke-width="{trait:g}"' + (f' stroke-dasharray="{tirets}"' if tirets else "")
    extra = f' data-objet="{o.type}"' \
        + (f' data-largeur="{o.largeur:g}"' if o.largeur is not None else "") \
        + (f' data-hauteur="{o.hauteur:g}"' if o.hauteur is not None else "") \
        + (f' data-x2="{o.x2:g}" data-y2="{o.y2:g}"' if o.x2 is not None else "") \
        + (f' data-points="{" ".join(f"{px:g},{py:g}" for px, py in o.points)}"' if o.points else "") \
        + (f' data-style="{o.style}"' if o.style else "") + (f' data-epaisseur="{trait:g}"' if o.epaisseur else "") \
        + (f' data-boite="{o.boite_id}"' if o.boite_id else "") \
        + (f' data-taille="{o.taille_texte:g}"' if o.taille_texte else "") \
        + (f' data-angle="{o.angle:g}"' if o.angle else "") + (' data-rempli="1"' if o.rempli else "") \
        + (f' data-alignement="{o.alignement}"' if o.alignement else "") \
        + (f' data-fleches="{o.fleches}"' if o.fleches else "") \
        + (f' data-ilots="{"|".join(" ".join(f"{px:g},{py:g}" for px, py in c) for c in o.ilots)}"' if o.ilots else "")
    if o.rempli:  # surface remplie (« Fläche füllen » d'EPLAN) : de la couleur du trait ; trouée par ses îlots
        style += ' style="fill:#000;fill-rule:evenodd"' if o.ilots else ' style="fill:#000"'
    w, h = o.largeur or 0, o.hauteur or 0
    if o.type == "special":  # texte spécial : la valeur de sa source, à jour
        saisi = texte = (valeurs or {}).get(o.contenu or "", "") or (f"‹{o.contenu}›" if editeur else "")
        extra += f' data-special="{escape(o.contenu or "")}"'
    else:
        saisi = o.texte(o.page.projet.langue_sortie)  # texte multilingue : la langue du projet, à défaut le texte saisi
        texte = affichable(saisi)  # parties exclues de la traduction sans accolades ; l'éditeur reprend le texte saisi
    if saisi != texte:
        extra += f' data-source="{escape(saisi)}"'
    # Hyperlien (EPLAN) : celui saisi sur le texte (`data-lien`, repris par l'éditeur), sinon le texte lui-même
    # s'il en est un.
    if o.lien:
        extra += f' data-lien="{escape(o.lien)}"'
    url = o.lien or lien_detecte(texte)
    debut = f'<g data-type="objet" data-id="{o.id}"{_pos(o)}{extra}>'
    if o.type == "cadre":  # emplacement : rectangle en trait mixte portant son nom
        corps = (f'<rect class="cadre-emplacement" x="{o.x:g}" y="{o.y:g}" width="{w or 50:g}" height="{h or 30:g}"/>'
                 + (_texte_renvoi(o.x + 1, o.y + 3.5, texte, "rep", taille=3.5, url=url) if texte else ""))
    elif o.type == "structure":  # cadre de structure (Strukturkasten) : trait mixte, sa structure en haut à gauche
        corps = (f'<rect class="cadre-structure" x="{o.x:g}" y="{o.y:g}" width="{w or 50:g}" height="{h or 30:g}"/>'
                 + _texte_renvoi(o.x + 1, o.y + 3.5, o.contenu or "", "rep", taille=3.5))
    elif o.type in ("texte", "note", "special"):
        # Hauteur et angle du texte (EPLAN : « Schrifthöhe », « Winkel », sens trigonométrique) : la taille en style
        # (elle l'emporte sur la classe), la rotation autour du point d'ancrage (y du SVG vers le bas : angle opposé).
        taille = o.taille_texte or (2.2 if o.type == "note" else 3.5)
        attrs: dict[str, Any] = {}
        if o.taille_texte:
            attrs["style"] = f"font-size:{o.taille_texte:g}px"
        if o.angle:
            attrs["transform"] = f"rotate({-o.angle:g} {o.x:g} {o.y:g})"
        # Alignement sur le point d'ancrage (EPLAN : gauche, centre, droite) : l'ancre du texte SVG, que l'export DXF
        # reprend en alignement du TEXT.
        ancre = {"centre": "middle", "droite": "end"}.get(o.alignement or "", "start")
        corps = _texte_renvoi(o.x, o.y, texte or "", "mar" if o.type == "note" else "rep", ancre, url=url,
                              taille=taille, rotation=-(o.angle or 0), **attrs)
    elif o.type == "ligne":
        corps = f'<line class="dessin" x1="{o.x:g}" y1="{o.y:g}" x2="{o.x2:g}" y2="{o.y2:g}"{style}/>'
    elif o.type == "rectangle":
        corps = f'<rect class="dessin" x="{o.x:g}" y="{o.y:g}" width="{w:g}" height="{h:g}"{style}/>'
    elif o.type == "cercle":
        corps = f'<circle class="dessin" cx="{o.x + w / 2:g}" cy="{o.y + w / 2:g}" r="{w / 2:g}"{style}/>'
    elif o.type == "ellipse":
        corps = (f'<ellipse class="dessin" cx="{o.x + w / 2:g}" cy="{o.y + h / 2:g}" rx="{w / 2:g}" ry="{h / 2:g}"{style}/>')
    elif o.ilots and o.ferme:  # polygone à îlots : un chemin composé (contour, puis chaque îlot), rempli en pair-impair
        d = " ".join("M" + " L".join(f"{px:g},{py:g}" for px, py in c) + " Z"
                     for c in [o.sommets, *o.ilots])
        corps = f'<path class="dessin" d="{d}" fill-rule="evenodd"{style}/>'
    else:  # polyligne (fermée : polygone)
        points = " ".join(f"{px:g},{py:g}" for px, py in o.sommets)
        balise = "polygon" if o.ferme else "polyline"
        corps = f'<{balise} class="dessin" points="{points}"{style}/>'
    if o.fleches and o.type in ("ligne", "polyligne") and not o.ferme:
        corps += _fleches(o.sommets, o.fleches, trait)
    return debut + corps + "</g>"


def _fleches(sommets: list[tuple[float, float]], fleches: str, trait: float) -> str:
    """Pointes de flèche pleines au début et / ou à la fin d'une ligne (« Pfeil » de la ligne d'EPLAN), dans l'axe
    du segment d'extrémité : 2,5 mm de long (davantage pour un trait épais), un tiers de large de chaque côté. Des
    triangles remplis : le PDF et le DXF (solide) les reprennent tels quels."""
    longueur = max(2.5, 6 * trait)
    morceaux = []
    bouts = ([(sommets[0], sommets[1])] if fleches in ("debut", "deux") else []) \
        + ([(sommets[-1], sommets[-2])] if fleches in ("fin", "deux") else [])
    for (px, py), (qx, qy) in bouts:
        dx, dy = px - qx, py - qy
        n = math.hypot(dx, dy)
        if n < 1e-9:
            continue
        ux, uy = dx / n, dy / n
        bx, by = px - ux * longueur, py - uy * longueur
        lx, ly = -uy * longueur / 3, ux * longueur / 3
        morceaux.append(f'<path class="fleche" d="M{px:g},{py:g} L{bx + lx:.3f},{by + ly:.3f} L{bx - lx:.3f},{by - ly:.3f} Z" '
                        'style="fill:#000;stroke:none"/>')
    return "".join(morceaux)


def _garde(contenu: dict, c, langue: str = "fr") -> str:
    """Page de garde (Deckblatt d'EPLAN) : pas de grille ni de schéma, le titre du projet et les champs du
    formulaire au milieu de la page, le logo du standard en haut à droite."""
    from tableau.db.depot_rapports import MARGE_INTERIEURE

    hl, t = contenu["hauteur_ligne"], contenu["taille_texte"]
    x0, x1 = c.x0 + MARGE_INTERIEURE, c.x1 - MARGE_INTERIEURE
    out = ['<g class="garde" data-type="garde">']
    logo = contenu.get("logo")
    if logo:
        lx, ly, lw, lh = _boite(logo)
        hauteur = 20.0
        largeur = hauteur * (lw / lh) if lh else hauteur
        echelle = hauteur / lh if lh else 1
        out.append(f'<g class="logo" transform="translate({x1 - largeur:g} {c.y0 + MARGE_INTERIEURE:g}) scale({echelle:g}) '
                   f'translate({-lx:g} {-ly:g})">{_contenu(logo)}</g>')
    y = c.y0 + (c.y_cartouche - c.y0) * 0.3
    out.append(_texte(x0, y, contenu["titre"], "titre", font_size=f"{t * 3:g}"))
    out.append(f'<line x1="{x0:g}" y1="{y + t:g}" x2="{x1:g}" y2="{y + t:g}"/>')
    y += t * 3
    for libelle, valeur in contenu["champs"]:
        out.append(_texte(x0, y, f"{libelle}{deux_points(langue).rstrip()}", "lib", font_size=f"{t * 1.2:g}"))
        out.append(_texte_propriete(x0 + 60, y, valeur, "val", taille=t * 1.2, font_size=f"{t * 1.2:g}"))
        y += hl * 1.4
    out.append("</g>")
    return "".join(out)


def _couper(texte: str, largeur: float, taille: float) -> str:
    """Tronque un texte trop long pour sa colonne (largeur moyenne d'un caractère : 0,55 × taille)."""
    n = max(1, int(largeur / (0.55 * taille)))
    return texte if len(texte) <= n else texte[: max(1, n - 1)] + "…"


_VIEWBOX_DESSIN = re.compile(r'viewBox="([-\d.e ]+)"')


def _dessin_rapport(svg: str, x: float, y: float, largeur: float, hauteur: float) -> str:
    """Dessin SVG d'une page de rapport (plan de perçage : SVG en mm), ramené dans la zone (x, y, largeur, hauteur)
    sans déformation, centré : un `<svg>` imbriqué qui garde la viewBox du dessin."""
    m = _VIEWBOX_DESSIN.search(svg)
    debut, fin = svg.find(">") + 1, svg.rfind("</svg>")
    if m is None or debut <= 0 or fin < debut or largeur <= 0 or hauteur <= 0:
        return ""
    return (f'<svg class="dessin-rapport" x="{x:g}" y="{y:g}" width="{largeur:g}" height="{hauteur:g}" viewBox="{m.group(1)}" '
            f'preserveAspectRatio="xMidYMid meet">{svg[debut:fin]}</svg>')


def _rapport(contenu: dict, c, langue: str = "fr") -> str:
    """Page de rapport : titre, en-tête (libellé : valeur), tableau à colonnes de largeurs relatives."""
    from tableau.db.depot_rapports import HAUTEUR_TITRE, MARGE_INTERIEURE

    hl, t = contenu["hauteur_ligne"], contenu["taille_texte"]
    x0, x1 = c.x0 + MARGE_INTERIEURE, c.x1 - MARGE_INTERIEURE
    y = c.y0 + MARGE_INTERIEURE
    k, n = contenu.get("suite", [1, 1])
    titre = contenu["titre"] + (f" ({k}/{n})" if n > 1 else "")
    out = ['<g class="rapport" data-type="rapport">', _texte(x0, y + 5, titre, "titre", font_size=f"{t * 1.6:g}")]
    y += HAUTEUR_TITRE
    for libelle, valeur in contenu["entete"]:
        out.append(_texte(x0, y + hl * 0.7, f"{libelle}{deux_points(langue).rstrip()}", "lib", font_size=f"{t:g}"))
        out.append(_texte_propriete(x0 + 40, y + hl * 0.7, valeur, "val", taille=t, font_size=f"{t:g}"))
        y += hl
    if contenu["entete"]:
        y += 2
    if contenu.get("dessin"):  # page dessinée (plan de perçage) : le dessin à l'échelle de la zone, hors du style du tableau
        out.append("</g>")
        out.append(_dessin_rapport(contenu["dessin"], x0, y, x1 - x0, c.y_cartouche - MARGE_INTERIEURE - y))
        return "".join(out)
    out.append(_tableau_rapport(contenu, x0, x1, y, contenu["lignes"]))
    out.append("</g>")
    return "".join(out)


def _tableau_rapport(contenu: dict, x0: float, x1: float, y: float, lignes: list, suite: str | None = None,
                     sections: dict[int, str] | None = None) -> str:
    """Tableau d'un rapport entre `x0` et `x1` à partir de `y` : titres de colonnes, puis `lignes` (colonnes de
    largeurs relatives) ; `suite` : dernière ligne, écrite sur toute la largeur (rapport intégré tronqué : ce qui
    manque) ; `sections` : rang d'une ligne → titre écrit sur toute la largeur juste avant elle (rapport intégré à
    plusieurs groupes : le titre de chaque groupe). Partagé par la page de rapport et le rapport intégré."""
    pleines: list[float] = []
    """Hauts des lignes écrites sur toute la largeur : les traits verticaux des colonnes ne les traversent pas."""
    hl, t = contenu["hauteur_ligne"], contenu["taille_texte"]
    out: list[str] = []
    colonnes = contenu["colonnes"]
    total = sum(col["largeur"] for col in colonnes) or 1
    bords = [x0]
    for col in colonnes:
        bords.append(bords[-1] + (x1 - x0) * col["largeur"] / total)

    def cellule(j: int, texte: str, yy: float, classe: str) -> str:
        a, b = bords[j], bords[j + 1]
        al = colonnes[j]["alignement"]
        x, ancre = {"gauche": (a + 1, "start"), "centre": ((a + b) / 2, "middle"), "droite": (b - 1, "end")}[al]
        # Colonne qui porte un nom de page (sommaire, liste de liaisons…) : la cellule renvoie à cette page.
        page = texte if classe == "val" and colonnes[j].get("lien") == "page" and texte else None
        url = lien_detecte(texte) if classe == "val" and not page else None  # hyperlien saisi en valeur de propriété
        return _texte_renvoi(x, yy + hl * 0.7, _couper(texte, b - a - 2, t), classe, ancre, page=page, taille=t, url=url,
                             font_size=f"{t:g}")

    out.append(f'<line x1="{x0:g}" y1="{y:g}" x2="{x1:g}" y2="{y:g}"/>')
    out += [cellule(j, col["entete"], y, "ent") for j, col in enumerate(colonnes)]
    y += hl
    out.append(f'<line x1="{x0:g}" y1="{y:g}" x2="{x1:g}" y2="{y:g}"/>')
    haut = y
    for i, valeurs in enumerate(lignes):
        if sections and i in sections:  # titre du groupe qui commence ici
            out.append(_texte(x0 + 1, y + hl * 0.7, _couper(sections[i], x1 - x0 - 2, t), "ent section", font_size=f"{t:g}"))
            pleines.append(y)
            y += hl
            out.append(f'<line class="fin" x1="{x0:g}" y1="{y:g}" x2="{x1:g}" y2="{y:g}"/>')
        # Une ligne : un groupe repérable (`data-ligne`), son fond sert à la mettre en évidence dans l'éditeur.
        out.append(f'<g class="ligne-rapport" data-ligne="{i}"><rect class="fond-ligne" fill="none" stroke="none" x="{x0:g}" y="{y:g}" '
                   f'width="{x1 - x0:g}" height="{hl:g}"/>')
        out += [cellule(j, v, y, "val") for j, v in enumerate(valeurs)]
        out.append("</g>")
        y += hl
        out.append(f'<line class="fin" x1="{x0:g}" y1="{y:g}" x2="{x1:g}" y2="{y:g}"/>')
    if suite:
        out.append(_texte(x0 + 1, y + hl * 0.7, _couper(suite, x1 - x0 - 2, t), "suite", font_size=f"{t:g}"))
        y += hl
        out.append(f'<line class="fin" x1="{x0:g}" y1="{y:g}" x2="{x1:g}" y2="{y:g}"/>')
        out += [f'<line class="fin" x1="{b:g}" y1="{y - hl:g}" x2="{b:g}" y2="{y:g}"/>' for b in (x0, x1)]
        y -= hl
    for k, b in enumerate(bords):  # traits des colonnes, interrompus par les lignes écrites sur toute la largeur
        debut = haut - hl
        for plein in (pleines if 0 < k < len(bords) - 1 else []):
            if plein > debut:
                out.append(f'<line class="fin" x1="{b:g}" y1="{debut:g}" x2="{b:g}" y2="{plein:g}"/>')
            debut = plein + hl
        if y > debut:
            out.append(f'<line class="fin" x1="{b:g}" y1="{debut:g}" x2="{b:g}" y2="{y:g}"/>')
    return "".join(out)


def _rapport_integre(o, editeur: bool = False, donnees: dict | None = None) -> str:
    """Rapport intégré (« eingebettete Auswertung » d'EPLAN) : le tableau de son formulaire dans son cadre (`o.x`,
    `o.y`, `o.largeur`, `o.hauteur`), d'après son contenu calculé (`o.donnees`). Seules les lignes qui tiennent sont
    écrites ; quand il en manque, la dernière le dit (`data-manquantes` : combien). Le cadre lui-même n'est pas tracé
    (EPLAN ne dessine que le formulaire) : un rectangle sans trait reçoit le pointeur dans l'éditeur, qui le montre en
    pointillé. Jamais calculé (objet importé sans contenu) : son formulaire, « à actualiser ». `donnees` : contenu
    recalculé dans la langue de sortie d'un PDF, à la place du contenu gardé."""
    from tableau.constats import rendre
    from tableau.db.depot_rapports import TAILLE_RAPPORT_INTEGRE, hauteur_titre_integre, lignes_visibles

    langue = o.page.projet.langue_sortie
    w, h = o.largeur or TAILLE_RAPPORT_INTEGRE[0], o.hauteur or TAILLE_RAPPORT_INTEGRE[1]
    d = donnees or o.donnees
    montrees, total = lignes_visibles(d, h)
    extra = (f' data-objet="rapport" data-largeur="{w:g}" data-hauteur="{h:g}" data-formulaire="{escape(o.contenu or "")}"'
             + (f' data-filtre="{escape(o.filtre)}"' if o.filtre else "")
             + f' data-lignes="{total}"' + (f' data-manquantes="{total - montrees}"' if montrees < total else ""))
    out = [f'<g data-type="objet" data-id="{o.id}"{_pos(o)}{extra}>',
           f'<rect class="cadre-rapport" x="{o.x:g}" y="{o.y:g}" width="{w:g}" height="{h:g}"/>',
           '<g class="rapport rapport-integre">']
    if not d:
        out.append(_texte(o.x + 1, o.y + 4, rendre("rapports.integre.a_actualiser", {"formulaire": o.contenu or ""}, langue), "titre",
                          font_size="2.5"))
        return "".join(out) + "</g></g>"
    hl, t = d["hauteur_ligne"], d["taille_texte"]
    x0, x1, y = o.x, o.x + w, o.y
    out.append(_texte(x0, y + hl * 0.8, _couper(d["titre"], w, t * 1.3), "titre", font_size=f"{t * 1.3:g}"))
    y += hauteur_titre_integre(d)
    for libelle, valeur in d["entete"]:
        out.append(_texte(x0, y + hl * 0.7, f"{libelle}{deux_points(langue).rstrip()}", "lib", font_size=f"{t:g}"))
        out.append(_texte_propriete(x0 + min(40.0, w / 3), y + hl * 0.7, valeur, "val", taille=t, font_size=f"{t:g}"))
        y += hl
    if d["entete"]:
        y += 1
    suite = rendre("rapports.integre.suite", {"n": total - montrees}, langue) if montrees < total else None
    sections = {int(rang): titre for rang, titre in d.get("sections") or []}
    out.append(_tableau_rapport(d, x0, x1, y, d["lignes"][:montrees], suite, sections))
    return "".join(out) + "</g></g>"


def _pont(pd) -> str:
    """Pont dessiné : trait entre les points des deux bornes (droit s'ils sont alignés, sinon d'équerre),
    un point plein à chaque bout. Le pont enfichable ou à vis est plus épais que le pont câblé (`fil`)."""
    (x1, y1), (x2, y2) = pd.de, pd.vers
    sommets = [(x1, y1)] + ([] if abs(x1 - x2) < 0.01 or abs(y1 - y2) < 0.01 else [(x2, y1)]) + [(x2, y2)]
    points = " ".join(f"{x:g},{y:g}" for x, y in sommets)
    return (f'<g data-type="pont" data-id="{pd.pont_id}" class="pont pont-{pd.type}"><title>{escape(pd.texte)}</title>'
            f'<polyline points="{points}"/><circle cx="{x1:g}" cy="{y1:g}" r=".6"/><circle cx="{x2:g}" cy="{y2:g}" r=".6"/></g>')


def _representation_noeuds(page: Page) -> str:
    """Réglage du projet (standard) : dérivations en T dessinées en `point` ou en `t`."""
    from tableau.db.depot_projets import moteur_projet

    try:
        return moteur_projet(page.projet).standard.liaisons.noeuds
    except Exception:  # noqa: BLE001 — projet sans standard lisible : la représentation par défaut
        return "point"


def _noeud_en_t(s, dirs: list[str]) -> str:
    """Dérivation en T dessinée en T : la barre (les deux bras opposés) et la jambe, en trait renforcé autour du nœud."""
    v = {"droite": (1, 0), "gauche": (-1, 0), "bas": (0, 1), "haut": (0, -1)}
    jambe = next(d for d in dirs if {"droite": "gauche", "gauche": "droite", "bas": "haut", "haut": "bas"}[d] not in dirs)
    barre = [d for d in dirs if d != jambe]
    (ax, ay), (bx, by), (jx, jy) = v[barre[0]], v[barre[1]], v[jambe]
    r = 1.4
    d = (f"M{s.x + ax * r:g} {s.y + ay * r:g}L{s.x + bx * r:g} {s.y + by * r:g}"
         f"M{s.x:g} {s.y:g}L{s.x + jx * r:g} {s.y + jy * r:g}")
    return f'<path class="noeud-t" d="{d}"/>'


def barre_du_segment(sc: SchemaCalcule, page_id: Any, k: int) -> str | None:
    """Désignation de la barre de phase (`BP1`) qui porte toutes les connexions passant par le segment `k` de la page ;
    None si une connexion au moins est un fil (segment partagé avec un fil : il reste un fil) ou s'il n'en passe aucune."""
    connexions = sc.connexions_segment.get((page_id, k)) or []
    barres = {getattr(c, "barre", None) if c.type == "barre" else None for c in connexions}
    return next(iter(barres)) if len(barres) == 1 and None not in barres else None


def _nom_barre_phase(barre: str, traits: list[Any]) -> str:
    """Désignation de la barre de phase, une fois par page : sous le milieu de son plus long trait horizontal (le dessus
    porte déjà les textes de potentiel et de liaison) ; à gauche du plus long trait vertical s'il n'y en a pas."""
    horizontaux = [s for s in traits if abs(s.y1 - s.y2) < 1e-6]
    s = max(horizontaux or traits, key=lambda s: abs(s.x2 - s.x1) + abs(s.y2 - s.y1))
    mx, my = (s.x1 + s.x2) / 2, (s.y1 + s.y2) / 2
    if horizontaux:
        return _texte(mx, my + 3.0, barre, "nom-barre-phase", "middle", **{"data-barre": barre})
    return _texte(mx - 1.2, my + 0.9, barre, "nom-barre-phase", "end", **{"data-barre": barre})


def _connexions_segment(sc: SchemaCalcule, page_id: Any, k: int) -> str:
    """Attribut `data-connexions` (éditeur) : les connexions qui passent par le segment, `[[de, vers], …]` dans leur
    sens (échanger source et cible depuis le menu contextuel)."""
    connexions = sc.connexions_segment.get((page_id, k), [])
    cs = [[c.a.designation, c.b.designation] for c in connexions]
    # Garder un fil (E-08-048) : connexions entre deux bornes d'un même bornier, `[[de, vers, gardé], …]`.
    ponts = [[c.a.designation, c.b.designation, c.garder_fil] for c in connexions if c.d_office or c.garder_fil]
    return (f' data-connexions="{escape(json.dumps(cs, ensure_ascii=False))}"' if cs else "") \
        + (f' data-ponts-bornier="{escape(json.dumps(ponts, ensure_ascii=False))}"' if ponts else "")


def _ligne_liaison(li, potentiels, editeur: bool, barre: str | None = None, connexions: str = "") -> str:
    """Ligne de liaison dessinée : un trait (oblique s'il le faut) ; dans l'éditeur, une prise plus large et,
    à un bout posé sur aucun point de connexion, un rond rouge (la ligne ne relie rien). `barre` : désignation de la
    barre de phase qui porte ses connexions (trait de barre)."""
    p = potentiels.get(li.id)
    libre = li.id not in potentiels
    titre = f"<title>{escape(p.libelle)}</title>" if p else ""
    attrs = f' data-x2="{li.x2:g}" data-y2="{li.y2:g}"' + (' data-libre="true"' if libre else "") \
        + (f' data-potentiel="{p.numero}"' if editeur and p is not None else "") + connexions
    classe = "fil" if barre is None else f'fil barre-phase" data-barre="{escape(barre)}'
    if li.points:  # ligne coudée : une polyligne de ses sommets
        sommets = " ".join(f"{x:g},{y:g}" for x, y in li.sommets)
        attrs += f' data-points="{" ".join(f"{x:g},{y:g}" for x, y in li.sommets[1:-1])}"'
        trace = f'<polyline class="{classe}" points="{sommets}">{titre}</polyline>'
        prise = f'<polyline points="{sommets}" fill="none" stroke="transparent" stroke-width="1.5"/>' if editeur else ""
    else:
        trait = f'x1="{li.x1:g}" y1="{li.y1:g}" x2="{li.x2:g}" y2="{li.y2:g}"'
        trace = f'<line class="{classe}" {trait}>{titre}</line>'
        prise = f'<line {trait} stroke="transparent" stroke-width="1.5"/>' if editeur else ""
    bouts = "".join(f'<circle class="bout-libre" cx="{x:g}" cy="{y:g}" r=".8"/>' for x, y in ((li.x1, li.y1), (li.x2, li.y2))) \
        if editeur and libre else ""
    return f'<g data-type="ligne_liaison" data-id="{li.id}"{_pos(li)}{attrs}>{trace}{prise}{bouts}</g>'


def _renvoi_pont(rp) -> str:
    """Renvoi d'un pont dont l'autre borne est sur une autre page : court trait de pont depuis le point de la borne,
    puis la désignation de l'autre borne et le renvoi vers sa page (lien du PDF, saut de page de l'éditeur)."""
    x, y = rp.point
    if rp.direction == "gauche":  # texte aligné à droite, au bout du trait
        x2, y2, tx, ty, rot, ancre = x - 3, y, x - 3.8, y + 0.9, 0, "end"
    else:
        x2, y2, tx, ty, rot, ancre = x, y + 3, x + 0.9, y + 3.8, 90, "start"
    texte = f"{rp.vers} {rp.renvoi.texte}"
    lien = _texte_renvoi(tx, ty, texte, "renvoi", ancre, page=rp.renvoi, rotation=rot,
                         **({"transform": f"rotate(90 {tx:g} {ty:g})"} if rot else {}))
    return (f'<g data-type="pont" data-id="{rp.pont_id}" data-renvoi="true" class="pont pont-{rp.type}">'
            f'<title>{escape(rp.vers)} {escape(rp.renvoi.texte)}</title>'
            f'<line x1="{x:g}" y1="{y:g}" x2="{x2:g}" y2="{y2:g}"/><circle cx="{x:g}" cy="{y:g}" r=".6"/></g>{lien}')


def renvois_masques(representation) -> bool:
    """Affichage des renvois croisés de la représentation réglé sur `jamais` (« Querverweisanzeige » d'EPLAN)."""
    return getattr(representation, "affichage_renvois", None) == "jamais"


def renvois_affiches(representation, sc: SchemaCalcule) -> list:
    """Renvois croisés écrits à côté de la représentation (placement, automate, unifilaire, renvoi de paire, vue
    d'ensemble), sauf si son affichage des renvois est `jamais`. L'image des contacts n'en dépend pas (EPLAN :
    réglage « Kontaktspiegel » à part)."""
    if renvois_masques(representation):
        return []
    rid = representation.id
    return [*sc.renvois_placement.get(rid, []), *sc.renvois_point_automate.get(rid, []), *sc.renvois_unifilaire.get(rid, []),
            *sc.renvois_paire.get(rid, []), *sc.renvois_vue_ensemble.get(rid, [])]


def _texte_affiche(valeur, langue: str) -> str:
    """Valeur d'une propriété telle qu'écrite sur la page : un texte multilingue dans la langue du projet, une liste
    jointe par des espaces, sinon son texte."""
    if valeur is None or valeur == "":
        return ""
    if isinstance(valeur, dict):
        from tableau.db.nomenclature import texte_langue

        return texte_langue({k: str(v) for k, v in valeur.items() if v not in (None, "")}, langue) or ""
    if isinstance(valeur, (list, tuple)):
        return " ".join(str(v) for v in valeur if v not in (None, ""))
    if isinstance(valeur, bool):
        return "oui" if valeur else "non"
    if isinstance(valeur, float):
        return f"{valeur:g}"
    return str(valeur)


def _morceaux_texte(texte: str) -> list[str]:
    """Lignes d'un texte de propriété : saut de ligne, ou `¶` comme le saut de ligne des textes d'EPLAN."""
    return [x for x in re.split(r"[\n\r¶]+", texte or "") if x.strip()]


def valeur_propriete(f, cle: str, langue: str) -> str:
    """Valeur d'une propriété libre de la fonction (`proprietes`), à défaut de son appareil, écrite comme sur la page."""
    v = (f.proprietes or {}).get(cle)
    if v in (None, "", {}, []):
        v = (f.appareil.proprietes or {}).get(cle)
    return _texte_affiche(v, langue)


def lignes_fonction(f, page: Page, representation, sc: SchemaCalcule, *, court: bool = False, article: bool = True,
                    proprietes=None) -> list[tuple[str, str, Any]]:
    """Lignes du bloc de propriétés d'une représentation (`(texte, classe, renvoi)`), dans l'ordre de `proprietes`
    (`PROPRIETES_AFFICHABLES` et `prop.<nom>` ; défaut : le réglage `affichage.proprietes` du standard), comme
    l'onglet « Anzeige » d'EPLAN. Une propriété vide n'écrit rien.

    `court` : la désignation seule (`:2`) pour le repère d'une borne qui suit la première de sa suite ;
    `article` : la référence d'article peut s'écrire (réglage `article` du symbole ou des bornes)."""
    ap = f.appareil
    langue = page.projet.langue_sortie
    if proprietes is None:
        proprietes = reglage_affichage(page.projet).proprietes
    lignes: list[tuple[str, str, Any]] = []
    for cle in proprietes:
        if cle == "repere":
            meme = structure_de(ap) == {a: r for a, r in structure_de(page).items() if a != "&"}  # le type de document ne qualifie que la page
            if court and f.designation:
                libelle = f":{f.designation}"
            else:
                libelle = (ap.identifiant if meme else ap.repere) + (f":{f.designation}" if f.designation else "")
            lignes.append((libelle, "rep", None))
        elif cle == "adresse":
            for t in (f.adresse, f.mnemonique):  # point de connexion automate dessiné seul
                if t:
                    lignes.append((t, "mar", None))
        elif cle == "article":
            if article and f.articles and representation.principal:
                lignes.append((f.articles[0].article.reference, "mar", None))
        elif cle == "renvois":
            for r in renvois_affiches(representation, sc):
                lignes.append((r.texte, "renvoi", r))
        elif cle == "libelle":
            texte = _texte_affiche(f.libelle, langue) or (_texte_affiche(ap.libelle, langue) if f.est_principale else "")
            lignes += [(x, "fct", None) for x in _morceaux_texte(affichable(texte))]
        elif cle == "technique":
            lignes += [(x, "fct", None) for x in _morceaux_texte(valeur_propriete(f, "technique", langue))]
        elif cle == "points":
            marquages = " ".join(p.marquage for p in f.points if p.marquage)
            if marquages:
                lignes.append((marquages, "mar", None))
        elif cle.startswith("prop."):
            lignes += [(x, "fct", None) for x in _morceaux_texte(valeur_propriete(f, cle[5:], langue))]
        elif cle.startswith("bloc."):
            lignes += [(x, "fct", None) for x in _morceaux_texte(valeur_bloc(f, page, cle[5:]))]
    return lignes


def contexte_bloc(f, page: Page) -> dict[str, Any]:
    """Ce que lit l'expression d'une propriété de bloc (`RACINES_BLOC`), dans la langue du projet."""
    ap, projet = f.appareil, page.projet
    langue = projet.langue_sortie
    art = f.articles[0].article if f.articles else None
    prop = {**(ap.proprietes or {}), **{k: v for k, v in (f.proprietes or {}).items() if v not in (None, "", {}, [])}}
    return {"repere": ap.repere + (f":{f.designation}" if f.designation else ""), "identifiant": ap.identifiant,
            "designation": f.designation, "libelle": _texte_affiche(f.libelle, langue) or _texte_affiche(ap.libelle, langue) or None,
            "technique": valeur_propriete(f, "technique", langue) or None,
            "article": art.reference if art is not None else None, "fabricant": art.fabricant if art is not None else None,
            "adresse": f.adresse, "mnemonique": f.mnemonique,
            "points": " ".join(p.marquage for p in f.points if p.marquage) or None, "prop": prop,
            "appareil": {"libelle": _texte_affiche(ap.libelle, langue) or None, "proprietes": dict(ap.proprietes or {}),
                         "structure": texte_structure(ap)},
            "fonction": {"nom": f.nom, "proprietes": dict(f.proprietes or {})},
            "page": {"numero": page.numero, "proprietes": dict(page.proprietes or {})},
            "projet": {"code": projet.code, "titre": projet.titre, "proprietes": dict(projet.proprietes or {})}}


def valeur_bloc(f, page: Page, nom: str) -> str:
    """Texte d'une propriété de bloc du standard (`affichage.blocs`) pour la fonction ; vide si le bloc est inconnu,
    si l'expression ne donne rien ou échoue sur cette fonction (une erreur de données n'empêche pas le dessin)."""
    from tableau.expressions import ErreurExpression, chaine, evaluer_valeur

    bloc = next((b for b in reglage_affichage(page.projet).blocs if b.nom == nom), None)
    if bloc is None:
        return ""
    decimal = "," if page.projet.langue_sortie in ("fr", "de") else "."
    try:
        v = evaluer_valeur(bloc.valeur, contexte_bloc(f, page), decimal=decimal)
    except (ErreurExpression, ValueError, TypeError, ArithmeticError):
        return ""
    return "" if v in (None, "") else chaine(v, decimal)


PAS_LIGNE = 3.0
"""Écart (mm) entre deux lignes du bloc de propriétés."""
ANCRES = {"gauche": "start", "centre": "middle", "droite": "end"}
"""Alignement des lignes du bloc → ancrage du texte SVG (repris tel quel par le PDF et le DXF)."""


def largeur_lignes(lignes) -> float:
    """Largeur (mm) du bloc de propriétés : sa plus longue ligne (`LARGEUR_CARACTERE`)."""
    return max((LARGEUR_CARACTERE * TAILLES_TEXTE.get(c, 2.5) * len(t) for t, c, _ in lignes), default=0.0)


def _textes_fonction(f, page: Page, representation, sc: SchemaCalcule, x: float, y: float, *, court: bool = False,
                     article: bool = True, vertical: bool = False, proprietes=None, alignement: str = "gauche",
                     lignes=None) -> list[str]:
    """Bloc de propriétés (repère sans la structure quand c'est celle de la page, comme EPLAN ; texte de fonction,
    caractéristiques techniques, adresse, désignations des points, article, renvois, propriétés libres :
    `lignes_fonction`) et image des contacts.

    (x, y) : point d'ancrage de la première ligne ; `alignement` (`gauche`, `centre`, `droite`) : celui des lignes
    sur ce point (le bloc commence au point, y est centré ou y finit). `vertical` : textes écrits de bas en haut, côte
    à côte vers la droite, (x, y) étant le coin bas gauche du premier."""
    if lignes is None:
        lignes = lignes_fonction(f, page, representation, sc, court=court, article=article, proprietes=proprietes)
    if vertical:  # chaque ligne tournée de -90° autour de son point, la suivante à sa droite
        morceaux = []
        tx = x + TAILLES_TEXTE["rep"] * 0.85
        for k, (texte, classe, renvoi) in enumerate(lignes):
            if k:
                tx += 3
            rot = f"rotate(-90 {tx:g} {y:g})"
            if renvoi is not None:
                morceaux.append(_texte_renvoi(tx, y, texte, classe, page=renvoi, rotation=-90, transform=rot))
            else:
                morceaux.append(_texte(tx, y, texte, classe, transform=rot))
        return morceaux
    ancre = ANCRES.get(alignement, "start")
    largeur = largeur_lignes(lignes)
    gauche = x - {"start": 0.0, "middle": largeur / 2, "end": largeur}[ancre]
    morceaux = []
    for k, (texte, classe, renvoi) in enumerate(lignes):
        if k:
            y += PAS_LIGNE
        morceaux.append(_texte_renvoi(x, y, texte, classe, ancre, page=renvoi) if renvoi is not None
                        else _texte(x, y, texte, classe, ancre))
    # Image des contacts (Kontaktspiegel) sous les textes de la fonction principale, au bord gauche du bloc.
    x = round(gauche, 4)
    for e in sc.miroirs.get(representation.id, []):
        y += 2.8
        tx = x
        if e.image:  # variante « image des contacts » du symbole (EPLAN) : le contact dessiné devant ses désignations
            bx, by, bw, bh = _boite(e.image)
            s = HAUTEUR_IMAGE_CONTACTS / bh if bh else 1.0
            morceaux.append(f'<g class="image-contacts" transform="translate({x:g} {y - 2.2:g}) scale({s:g}) '
                            f'translate({-bx:g} {-by:g})">{_contenu(e.image)}</g>')
            tx = round(x + bw * s + 0.6, 4)
        morceaux.append(_texte_renvoi(tx, y, f"{'-'.join(e.marquages)} {e.renvoi.texte if e.renvoi else '…'}", "renvoi",
                                      page=e.renvoi))
    return morceaux


TAILLES_TEXTE = {"rep": 3.5, "mar": 2.2, "fct": 2.5, "renvoi": 2.5, "pot": 2.5, "cable-rep": 3.0, "conducteur": 2.2, "conducteurs": 2.5,
                 "cible-noeud": 1.6, "bord-macro-nom": 2.5}
"""Hauteur (mm) des textes de propriétés, par classe (`STYLE`)."""


def _oui(valeur) -> bool | None:
    """Réglage oui/non d'un texte de placement (`PlacementSymbole.textes`, valeurs texte pour l'export XML)."""
    if valeur is None or valeur == "":
        return None
    return str(valeur).strip().lower() in ("oui", "true", "1", "yes", "ja")


def _nombre(valeur) -> float:
    try:
        return float(valeur)
    except (TypeError, ValueError):
        return 0.0


_AFFICHAGE_BORNES: dict[tuple, Any] = {}


def reglage_affichage(projet) -> Any:
    """Réglage `affichage` du standard du projet (gardé par version et empreinte : le rendu le lit par symbole)."""
    v = projet.version_standard
    cle = (v.id, v.empreinte)
    if cle not in _AFFICHAGE_BORNES:
        from tableau.db.depot_projets import moteur_projet

        _AFFICHAGE_BORNES[cle] = moteur_projet(projet).standard.affichage
    return _AFFICHAGE_BORNES[cle]


def affichage_bornes(projet) -> Any:
    """Réglage `affichage.bornes` du standard du projet."""
    return reglage_affichage(projet).bornes


TYPES_BORNE = ("borne", "broche_male", "broche_femelle")
"""Fonctions écrites comme des bornes (`affichage.bornes`) : bornes et broches de fiche, rangées en suite comme elles."""


def _est_borne(p) -> bool:
    return getattr(p.fonction, "type", None) in TYPES_BORNE


def suite_de_bornes(p: PlacementSymbole) -> bool:
    """Vrai si la borne placée suit, sur la page, une autre borne du même bornier dans une suite contiguë (comme
    EPLAN, qui n'écrit le repère du bornier qu'à la première) : même appareil, même rotation, alignée sur la même
    ligne (ou colonne) à moins de 15 mm, sans autre symbole entre les deux."""
    if not _est_borne(p):
        return False
    horizontal = p.rotation in (0, 180)  # symbole vertical : bornes côte à côte de gauche à droite
    for q in p.page.placements:
        if q is p or q.rotation != p.rotation or q.fonction.appareil_id != p.fonction.appareil_id or not _est_borne(q):
            continue
        if horizontal:
            if abs(q.y - p.y) > 0.01 or not (0 < p.x - q.x <= 15):
                continue
            entre = [o for o in p.page.placements if o is not p and o is not q and abs(o.y - p.y) < 5 and q.x < o.x < p.x]
        else:
            if abs(q.x - p.x) > 0.01 or not (0 < p.y - q.y <= 15):
                continue
            entre = [o for o in p.page.placements if o is not p and o is not q and abs(o.x - p.x) < 5 and q.y < o.y < p.y]
        if all(o.fonction.appareil_id == p.fonction.appareil_id and _est_borne(o) for o in entre):
            return True
    return False


def disposition_textes(p, textes: dict | None = None) -> dict[str, Any]:
    """Disposition des textes de la fonction d'un symbole placé (« Eigenschaftsanordnung » d'EPLAN) : `court`
    (désignation seule), `article`, `vertical`, décalage `dx`, `dy` (mm) depuis la place par défaut. Une borne suit
    le réglage `affichage.bornes` du standard ; chaque symbole placé peut le changer (`PlacementSymbole.textes` :
    `article`, `vertical` oui/non, `dx`, `dy`), comme l'agencement des propriétés posé à la main dans EPLAN.
    `textes` : ces réglages au lieu de ceux du symbole."""
    textes = (getattr(p, "textes", None) or {}) if textes is None else textes
    borne = isinstance(p, PlacementSymbole) and _est_borne(p)
    general = reglage_affichage(p.page.projet)
    reglage = general.bornes if borne else None
    article = _oui(textes.get("article"))
    vertical = _oui(textes.get("vertical"))
    proprietes = liste_proprietes(textes.get("proprietes"))
    position = textes.get("position") if textes.get("position") in POSITIONS_BLOC else general.position
    alignement = textes.get("alignement") if textes.get("alignement") in ALIGNEMENTS_BLOC else general.alignement
    return {
        "court": bool(borne and reglage.repere == "premiere" and suite_de_bornes(p)),
        "article": article if article is not None else (reglage.article if borne else True),
        "vertical": vertical if vertical is not None else (reglage.vertical if borne else False),
        "dx": _nombre(textes.get("dx")), "dy": _nombre(textes.get("dy")),
        "proprietes": proprietes if proprietes is not None else list(general.proprietes),
        "position": position,
        "alignement": alignement or {"droite": "gauche", "gauche": "droite"}.get(position, "centre"),
    }


SEPARATEUR_PROPRIETES = ";"
"""Séparateur des propriétés affichées gardées dans `PlacementSymbole.textes["proprietes"]` (`repere;libelle;prop.U`) :
les réglages des textes restent des textes (export XML)."""


def liste_proprietes(valeur) -> list[str] | None:
    """Propriétés affichées réglées sur un symbole (texte `repere;libelle` ou liste) ; `None` : celles du standard.
    Un texte vide (`""` gardé comme `-`) n'en affiche aucune."""
    if valeur is None:
        return None
    if isinstance(valeur, str):
        if valeur == "-":
            return []
        valeur = valeur.split(SEPARATEUR_PROPRIETES)
    return [c.strip() for c in valeur if str(c).strip() and propriete_affichable(str(c).strip())]


def place_bloc(boite: tuple[float, float, float, float], lignes, position: str, alignement: str, nb_miroirs: int = 0
               ) -> tuple[float, float]:
    """Point d'ancrage (x, y) de la première ligne du bloc de propriétés autour du symbole de boîte `boite`, comme
    le bloc de propriétés d'EPLAN : à droite (défaut), à gauche, au-dessus ou au-dessous, les lignes alignées dans
    le bloc (`alignement`)."""
    xmin, ymin, xmax, ymax = boite
    largeur = largeur_lignes(lignes)
    if position == "gauche":
        bord = xmin - 1.5 - largeur
        y = ymin + 3.5
    elif position in ("haut", "bas"):
        bord = (xmin + xmax) / 2 - largeur / 2
        premiere = TAILLES_TEXTE.get(lignes[0][1], 2.5) if lignes else 2.5
        hauteur = PAS_LIGNE * max(len(lignes) - 1, 0) + 2.8 * nb_miroirs
        y = ymin - 1.5 - hauteur - 0.6 if position == "haut" else ymax + 1.5 + premiere * 0.85
    else:
        bord, y = xmax + 1.5, ymin + 3.5
    x = bord + {"gauche": 0.0, "centre": largeur / 2, "droite": largeur}.get(alignement, 0.0)
    return round(x, 4), round(y, 4)


def textes_du_placement(p: PlacementSymbole, sc: SchemaCalcule, disposition: dict[str, Any] | None = None) -> str:
    """Groupe des textes de la fonction d'un symbole placé (`data-textes` : l'id du symbole), à sa place réglée
    (ou à `disposition`, pour essayer une autre place : « Décaler les textes »)."""
    d = disposition or disposition_textes(p)
    boite = boite_symbole(p)
    lignes = lignes_fonction(p.fonction, p.page, p, sc, court=d["court"], article=d["article"], proprietes=d["proprietes"])
    if d["vertical"]:
        x, y = boite[2] + 1.5, boite[3]
    else:
        x, y = place_bloc(boite, lignes, d["position"], d["alignement"], len(sc.miroirs.get(p.id, [])))
    morceaux = _textes_fonction(p.fonction, p.page, p, sc, round(x + d["dx"], 4), round(y + d["dy"], 4),
                                vertical=d["vertical"], alignement=d["alignement"], lignes=lignes)
    attrs = "".join(f' data-textes-{k}="{d[k]:g}"' for k in ("dx", "dy") if d[k])
    attrs += ' data-textes-vertical="true"' if d["vertical"] else ""
    reglages = p.textes or {}  # réglages propres au symbole (sinon : le standard), pour le dialogue de l'éditeur
    attrs += "".join(f' data-reglage-{k}="{"oui" if _oui(reglages[k]) else "non"}"' for k in ("article", "vertical")
                     if _oui(reglages.get(k)) is not None)
    attrs += "".join(f' data-reglage-{k}="{escape(str(reglages[k]))}"' for k in ("proprietes", "position", "alignement")
                     if reglages.get(k))
    return f'<g data-textes="{p.id}"{attrs}>' + "".join(morceaux) + "</g>"


def boite_symbole(p: PlacementSymbole) -> tuple[float, float, float, float]:
    """Rectangle (xmin, ymin, xmax, ymax) du symbole placé, en mm sur la page (boîte du graphique de sa variante)."""
    v = variante(p.rotation, p.miroir)
    dessin = p.symbole.dessin(v)
    if dessin is not None:
        bx, by, bw, bh = _boite(dessin)
        coins = [(round(p.x + x, 4), round(p.y + y, 4)) for x, y in ((bx, by), (bx + bw, by + bh))]
    else:
        bx, by, bw, bh = _boite(p.symbole.geometrie)
        coins = [transformer(x, y, p.x, p.y, p.rotation, p.miroir) for x, y in ((bx, by), (bx + bw, by), (bx, by + bh), (bx + bw, by + bh))]
    return (min(x for x, _ in coins), min(y for _, y in coins), max(x for x, _ in coins), max(y for _, y in coins))


def _cable(d, page: Page, sc: SchemaCalcule, editeur: bool) -> str:
    """Trait de définition de câble, comme EPLAN : repère et type (article) au début du trait, désignation
    du conducteur affecté à chaque liaison coupée, près du croisement."""
    f = d.fonction
    ap = f.appareil
    meme = structure_de(ap) == {a: r for a, r in structure_de(page).items() if a != "&"}
    article = next((af.article.reference for af in f.articles), "")
    debut = min(((d.x1, d.y1), (d.x2, d.y2)))  # le bout de gauche (ou du haut)
    morceaux = [f'<g data-type="definition_cable" data-id="{d.id}"{_pos(d)} data-x2="{d.x2:g}" data-y2="{d.y2:g}" '
                f'data-cable="{ap.id}" data-appareil="{escape(ap.repere)}">',
                f'<line class="cable" x1="{d.x1:g}" y1="{d.y1:g}" x2="{d.x2:g}" y2="{d.y2:g}"/>']
    if editeur:
        morceaux.append(f'<line x1="{d.x1:g}" y1="{d.y1:g}" x2="{d.x2:g}" y2="{d.y2:g}" stroke="transparent" stroke-width="2"/>')
    morceaux.append(_texte(debut[0] - 1, debut[1] - 1.2, ap.identifiant if meme else ap.repere, "cable-rep", "end"))
    if article:
        morceaux.append(_texte(debut[0] - 1, debut[1] + 2.4, article, "mar", "end"))
    for x in sc.croisements.get(d.id, []):
        textes = [c.conducteur for c in x.connexions if c.conducteur]
        if textes:
            morceaux.append(f'<g data-conducteur="{escape("/".join(textes))}">{_texte(x.x + 0.8, x.y - 0.8, "/".join(textes), "conducteur")}</g>')
    morceaux.append("</g>")
    return "".join(morceaux)


def _blindage(b, page: Page, editeur: bool) -> str:
    """Symbole de blindage, comme EPLAN : un ovale allongé de (x1, y1) à (x2, y2) autour des liaisons qu'il coupe,
    la désignation du blindage (repère du câble devant, s'il est d'une autre structure que la page) près du
    début, et le point de blindage (point plein) au bout `raccord`, d'où part sa liaison vers le PE."""
    import math

    f = b.fonction
    ap = f.appareil
    meme = structure_de(ap) == {a: r for a, r in structure_de(page).items() if a != "&"}
    cx, cy = (b.x1 + b.x2) / 2, (b.y1 + b.y2) / 2
    rx = math.hypot(b.x2 - b.x1, b.y2 - b.y1) / 2
    angle = math.degrees(math.atan2(b.y2 - b.y1, b.x2 - b.x1))
    raccord = f' data-raccord="{b.raccord}"' if b.raccord else ""
    morceaux = [f'<g data-type="blindage" data-id="{b.id}"{_pos(b)} data-x2="{b.x2:g}" data-y2="{b.y2:g}" data-cable="{ap.id}" '
                f'data-appareil="{escape(ap.repere)}" data-blindage="{escape(f.designation or "")}"{raccord} data-direction="{b.direction}">',
                f'<ellipse class="blindage" cx="{cx:g}" cy="{cy:g}" rx="{rx:g}" ry="1.5" '
                f'transform="rotate({round(angle, 4):g} {cx:g} {cy:g})"/>']
    if editeur:
        morceaux.append(f'<line x1="{b.x1:g}" y1="{b.y1:g}" x2="{b.x2:g}" y2="{b.y2:g}" stroke="transparent" stroke-width="3"/>')
    debut = min(((b.x1, b.y1), (b.x2, b.y2)))
    texte = f"{ap.identifiant if meme else ap.repere}:{f.designation or ''}"
    morceaux.append(_texte(debut[0] - 1, debut[1] - 2, texte, "conducteur", "end"))
    if (pt := b.point) is not None:
        morceaux.append(f'<circle class="point-blindage" data-port="blindage" cx="{pt[0]:g}" cy="{pt[1]:g}" r=".6"/>')
    morceaux.append("</g>")
    return "".join(morceaux)


def _boite_noire(b: BoiteNoire, sc: SchemaCalcule, editeur: bool) -> str:
    from tableau.db.nomenclature import texte_langue

    f = b.fonction
    vue = b.page.type == "vue_ensemble"  # vue d'ensemble : le texte de fonction d'un point automate s'écrit aussi
    automate_boite = f.type == "boite_automate"
    langue = b.page.projet.langue_sortie
    remplissage = ' style="fill:transparent"' if editeur else ""  # cliquable à l'intérieur dans l'éditeur
    morceaux = [f'<g data-type="boite_noire" data-id="{b.id}"{_pos(b)} data-largeur="{b.largeur:g}" data-hauteur="{b.hauteur:g}" '
                f'data-fonction="{f.id}" data-appareil="{escape(f.appareil.repere)}"' + (' data-vue-ensemble="true"' if vue else "")
                + (' data-representation="paire"' if b.type_representation == "paire" and not vue else "")
                + (f' data-renvois="{b.affichage_renvois}"' if b.affichage_renvois else "") + ">",
                f'<rect class="boite-noire" x="{b.x:g}" y="{b.y:g}" width="{b.largeur:g}" height="{b.hauteur:g}"{remplissage}/>']
    for pa in b.points:
        x, y = pa.x, pa.y
        pf = pa.point.fonction
        automate = pf.id != f.id and automate_boite  # boîte d'automate : un point de connexion automate de la carte
        # Point multipolaire : l'adresse, le mnémonique et le texte de fonction s'écrivent au premier pôle seulement.
        premier = automate and (len(pf.points) <= 1 or pa.point is min(pf.points, key=lambda p: p.ordre))
        if automate and premier:
            libelle = " ".join(t for t in (pa.point.marquage, pf.adresse, pf.mnemonique,
                                           texte_langue(pf.libelle, langue) if vue else None) if t)
        else:
            libelle = pa.point.marquage
        renvois = sc.renvois_point_automate.get(pa.id, []) if automate else sc.renvois_vue_ensemble.get(pa.id, [])
        if renvois_masques(b):  # « Querverweisanzeige : nie » de la boîte
            renvois = []
        if pa.cote in ("haut", "bas"):  # désignation verticale, lue de bas en haut, à l'intérieur du bord
            haut = pa.cote == "haut"
            tx, ty = x + 2.2, y + 1 if haut else y - 1
            ancre = "end" if haut else "start"
            texte = _texte(tx, ty, libelle, "mar", ancre, transform=f"rotate(-90 {tx:g} {ty:g})")
            for k, r in enumerate(renvois):
                rx = tx + (3.2 + 2.8 * k) * (1 if haut else -1)
                texte += _texte_renvoi(rx, ty, r.texte, "renvoi", ancre, page=r, rotation=-90,
                                       transform=f"rotate(-90 {rx:g} {ty:g})")
        else:
            gauche = pa.cote == "gauche"
            tx, ancre = (x + 1, "start") if gauche else (x - 1, "end")
            texte = _texte(tx, y + 0.8, libelle, "mar", ancre)
            for k, r in enumerate(renvois):
                texte += _texte_renvoi(tx, y + 3.6 + 2.8 * k, r.texte, "renvoi", ancre, page=r)
        cible = f'<circle cx="{x:g}" cy="{y:g}" r="1.4" fill="transparent"/>' if editeur else ""
        extra = (f' data-automate="{pf.id}" data-adresse="{escape(pf.adresse or "")}" data-mnemonique="{escape(pf.mnemonique or "")}"'
                 if automate else "")
        morceaux.append(f'<g data-type="point_appareil" data-id="{pa.id}"{_pos(pa)} data-cote="{pa.cote}" '
                        f'data-designation="{escape(pa.point.marquage)}"{extra}><circle class="point-appareil" cx="{x:g}" cy="{y:g}" r=".35"/>'
                        f'{texte}{cible}</g>')
    if editeur:
        morceaux.append(f'<rect class="poignee" data-poignee="taille" x="{b.x + b.largeur - 1:g}" y="{b.y + b.hauteur - 1:g}" '
                        f'width="2" height="2"/>')
    morceaux.append(f'<g data-textes="{b.id}">' + "".join(_textes_fonction(f, b.page, b, sc, b.x + b.largeur + 1.5, b.y + 3.5))
                    + "</g>")
    morceaux.append("</g>")
    return "".join(morceaux)


def _symbole(p: PlacementSymbole, sc: SchemaCalcule, editeur: bool) -> str:
    f = p.fonction
    ap = f.appareil
    v = variante(p.rotation, p.miroir)
    dessin = p.symbole.dessin(v)  # graphique propre à la variante (EPLAN), déjà orienté : ni rotation ni miroir
    if dessin is not None:
        bx, by, bw, bh = _boite(dessin)
        coins = [(round(p.x + x, 4), round(p.y + y, 4)) for x, y in ((bx, by), (bx + bw, by + bh))]
        trace = f'<g class="sym" transform="translate({p.x:g} {p.y:g})">{_contenu(dessin)}</g>'
    else:
        bx, by, bw, bh = _boite(p.symbole.geometrie)
        coins = [transformer(x, y, p.x, p.y, p.rotation, p.miroir) for x, y in ((bx, by), (bx + bw, by), (bx, by + bh), (bx + bw, by + bh))]
        contenu = _contenu_miroir(p.symbole.geometrie) if p.miroir else _contenu(p.symbole.geometrie)
        trace = f'<g class="sym" transform="{transform_svg(p.x, p.y, p.rotation, p.miroir)}">{contenu}</g>'
    xmax = max(x for x, _ in coins)
    ymin = min(y for _, y in coins)
    ymax = max(y for _, y in coins)
    xmin = min(x for x, _ in coins)
    from tableau.db.depot_schemas import conducteurs_unifilaire

    unifilaire = (f' data-unifilaire="true" data-conducteurs="{conducteurs_unifilaire(p):d}"'
                  if p.symbole.representation == "unifilaire" else "")
    morceaux = [f'<g data-type="placement" data-id="{p.id}"{_pos(p)} data-rotation="{p.rotation}" '
                f'data-miroir="{"true" if p.miroir else "false"}" data-variante="{v}" '
                f'data-variantes="{" ".join(p.symbole.admises)}" data-fonction="{f.id}" data-symbole="{escape(p.symbole.code)}" '
                f'data-appareil="{escape(ap.repere)}"{unifilaire}'
                + (f' data-representation="{p.type_representation}"' if p.type_representation != "principale" else "")
                + (f' data-renvois="{p.affichage_renvois}"' if p.affichage_renvois else "") + ">",
                f'<rect class="zone" x="{xmin:g}" y="{ymin:g}" width="{xmax - xmin:g}" height="{ymax - ymin:g}" fill="transparent"/>' if editeur else "",
                trace]
    # Marquages des ports (calculés depuis les points de connexion de la fonction).
    for port in p.symbole.ports:
        x, y = transformer(port.x, port.y, p.x, p.y, p.rotation, p.miroir)
        pt = point_du_port(p, port.nom)
        marquage = (pt.marquage if pt else port.nom)
        morceaux.append(_texte(x + 0.8, y + (2.4 if y >= ymax - 0.01 else -0.8), marquage, "mar"))
        if editeur:
            morceaux.append(f'<circle class="port" data-port="{escape(port.nom)}" '
                            f'data-direction="{direction(port.direction, p.rotation, p.miroir)}" cx="{x:g}" cy="{y:g}" r="1.4"/>')
    if p.symbole.representation == "unifilaire":
        morceaux.append(_barre_conducteurs(p))
    morceaux.append(textes_du_placement(p, sc))
    morceaux.append("</g>")
    return "".join(morceaux)


DEHORS = {"haut": (0.0, -1.0), "bas": (0.0, 1.0), "gauche": (-1.0, 0.0), "droite": (1.0, 0.0)}


def _barre_conducteurs(p: PlacementSymbole) -> str:
    """Représentation unifilaire : barre oblique en travers du trait, portant le nombre de conducteurs
    représentés (comme EPLAN sur un symbole unifilaire). Un seul conducteur : pas de barre."""
    from tableau.db.depot_schemas import conducteurs_unifilaire

    n = conducteurs_unifilaire(p)
    if n < 2 or not p.symbole.ports:
        return ""
    port = p.symbole.ports[0]
    x, y = transformer(port.x, port.y, p.x, p.y, p.rotation, p.miroir)
    vx, vy = DEHORS[direction(port.direction, p.rotation, p.miroir)]
    cx, cy = x + vx * 2.5, y + vy * 2.5
    ux, uy = vy, -vx  # perpendiculaire au trait
    bx, by = (vx + ux) / math.sqrt(2) * 1.8, (vy + uy) / math.sqrt(2) * 1.8
    # Le nombre s'écrit à gauche d'un trait vertical, au-dessus d'un trait horizontal : le marquage du
    # point de connexion, lui, est écrit de l'autre côté.
    tx, ty = (cx - 2.4, cy) if vx == 0 else (cx, cy - 2.4)
    return (f'<g class="unifilaire" data-conducteurs="{n:d}" stroke-width=".35">'
            f'<line x1="{cx - bx:g}" y1="{cy - by:g}" x2="{cx + bx:g}" y2="{cy + by:g}"/>'
            f'{_texte(tx, ty + 0.9, str(n), "conducteurs", "middle")}</g>')


# --- topologie ---------------------------------------------------------------------------------------


def _topologie(page: Page, editeur: bool) -> str:
    """Réseau de topologie de la page (mm sur la page) dans un groupe `g.topo` : chemins de routage (trait, désignation
    et longueur de routage en m ; un chemin généré en tirets), points de routage (disque ; point de routage de
    structure : carré avec sa structure), cibles (losange avec le repère de l'appareil). Chaque objet :
    `data-type="objet_topologie"`, `data-objet` (point, chemin, cible), `data-x`, `data-y`, chemin : `data-points`."""
    from tableau.db.depot_topologie import longueur_routage, nom

    ordre = {"chemin": 0, "point": 1, "cible": 2}
    out = ['<g class="topo">']
    for o in sorted(page.objets_topologie, key=lambda o: (ordre[o.type], o.designation, o.x, o.y)):
        tete = (f'<g data-type="objet_topologie" data-id="{o.id}" data-objet="{o.type}" data-x="{o.x:g}" data-y="{o.y:g}"'
                f' data-designation="{escape(nom(o))}"')
        if o.type == "chemin":
            pts = " ".join(f"{px:g},{py:g}" for px, py in o.sommets)
            genere = bool((o.proprietes or {}).get("genere"))
            (ax, ay), (bx, by) = _milieu(o.sommets)
            mx, my = (ax + bx) / 2, (ay + by) / 2
            vertical = abs(by - ay) > abs(bx - ax)
            type_chemin = (o.proprietes or {}).get("type_chemin")
            libelle = f"{o.designation} {round(longueur_routage(o), 2):g} m" + (f" {type_chemin}" if type_chemin else "")
            out.append(f'{tete} data-points="{pts}"' + (' data-genere="1"' if genere else "") + ">"
                       + (f'<polyline class="topo-prise" points="{pts}"/>' if editeur else "")
                       + f'<polyline class="topo-chemin{" genere" if genere else ""}" points="{pts}"/>'
                       + _texte(mx + (1.5 if vertical else 0), my - (0 if vertical else 1.2), libelle, "topo-txt",
                                "start" if vertical else "middle") + "</g>")
        elif o.type == "point" and o.structure is not None:
            out.append(f'{tete} data-structure="{escape(o.structure.texte)}">'
                       f'<rect class="topo-structure" x="{o.x - 2.5:g}" y="{o.y - 2.5:g}" width="5" height="5"/>'
                       + _texte(o.x + 3.5, o.y - 1, o.structure.texte, "topo-txt", font_weight="bold")
                       + _texte(o.x + 3.5, o.y + 2.2, o.designation, "topo-txt") + "</g>")
        elif o.type == "point":
            out.append(f'{tete}>' + (f'<circle class="topo-prise-point" cx="{o.x:g}" cy="{o.y:g}" r="3"/>' if editeur else "")
                       + f'<circle class="topo-point" cx="{o.x:g}" cy="{o.y:g}" r="1.4"/>'
                       + _texte(o.x + 1.8, o.y - 1.4, o.designation, "topo-txt") + "</g>")
        else:
            losange = f"{o.x:g},{o.y - 2.5:g} {o.x + 2.5:g},{o.y:g} {o.x:g},{o.y + 2.5:g} {o.x - 2.5:g},{o.y:g}"
            out.append(f'{tete}><polygon class="topo-cible" points="{losange}"/>'
                       + _texte(o.x + 3.5, o.y + 0.9, nom(o), "topo-cible-txt") + "</g>")
    out.append("</g>")
    return "".join(out)


def _milieu(sommets: list[tuple[float, float]]) -> tuple[tuple[float, float], tuple[float, float]]:
    """Segment d'une polyligne qui porte son milieu (pour y écrire son libellé)."""
    longueurs = [math.dist(a, b) for a, b in zip(sommets, sommets[1:], strict=False)]
    moitie, cumul = sum(longueurs) / 2, 0.0
    for (a, b), d in zip(zip(sommets, sommets[1:], strict=False), longueurs, strict=False):
        cumul += d
        if cumul >= moitie:
            return a, b
    return sommets[0], sommets[-1]


# --- implantation ------------------------------------------------------------------------------------


def _texte_echelle(page: Page) -> str:
    from tableau.db.depot_implantation import texte_echelle

    return texte_echelle(page)


def _implantation(page: Page, c, editeur: bool) -> str:
    """Vue de face à l'échelle : coordonnées réelles (mm) dans un groupe mis à l'échelle ; traits et textes
    restent à leur taille papier (multipliés par l'échelle)."""
    from tableau.db.depot_implantation import NOMS, echelle, mode_legende, numeros_legende, repere_place, vue

    e = echelle(page)
    ox, oy = c.x0, c.y0
    trait = 0.35 * e
    v = vue(page)
    out = [f'<g class="impl" data-echelle="{e:g}" data-origine-x="{ox:g}" data-origine-y="{oy:g}" '
           f'transform="translate({ox:g} {oy:g}) scale({1 / e:g})"' + (f' data-vue="{v}"' if v != "face" else "") + ">"]
    if v != "face":  # vue de porte ou de côté : nommée en haut à gauche de la zone de dessin
        out.append(_texte(0, -1.5 * e, traduit(msg("implantation.titre_vue", vue=msg(f"implantation.nom_vue.{v}")), page.projet.langue_sortie), "irep", font_size=f"{3 * e:g}"))
    ordre = {"armoire": 0, "porte": 1, "plaque": 2, "plage": 2.5, "zone_interdite": 3, "decoupe": 4, "goulotte": 5, "rail": 6, "jeu_barres": 6, "chemin": 7,
             "entree_cable": 8, "passage": 9}
    if any(o.type == "zone_interdite" for o in page.objets_implantation) or any(_a_zones(q) for q in page.placements_implantation):
        out.append(f'<defs><pattern id="hachure-zone-interdite" width="{3 * e:g}" height="{3 * e:g}" patternUnits="userSpaceOnUse" '
                   f'patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="{3 * e:g}" stroke="#b03a2e" '
                   f'stroke-width="{trait / 2:g}"/></pattern></defs>')
    for o in sorted(page.objets_implantation, key=lambda o: (ordre[o.type], o.designation)):
        out.append(_objet_implantation(o, e, trait, page.cotes, NOMS))
    for a in sorted(page.accessoires_implantation, key=lambda a: (a.y, a.x)):
        out.append(_accessoire_implantation(a, e, trait, NOMS))
    if editeur:
        out.append(_degagements_implantation(page, e, trait))
    numeros = numeros_legende(page)  # légende d'armoire : le numéro de position remplace le repère
    for q in sorted(page.placements_implantation, key=lambda q: (q.y, q.x)):
        n = numeros.get(q.id)
        out.append(_appareil_place(q, e, trait, str(n) if n is not None else repere_place(q, page), editeur, n))
    if editeur:  # densité de puissance : par-dessus les appareils, translucide
        out.append(_densite_implantation(page))
    out.append(_usinages_implantation(page, e, trait))
    if page.cotes:  # cotation automatique des appareils d'un rail (chaîne de cotes par suite d'appareils jointifs)
        for r in sorted((o for o in page.objets_implantation if o.type == "rail"), key=lambda o: o.designation):
            out.append(_cotes_rail(r, e, trait))
        out.append(_cotes_hors_rail(page, e, trait))
    for o in sorted(page.objets_implantation, key=lambda o: o.designation):
        if mode_legende(o) == "fenetre":
            out.append(_legende_fenetre(o, e, trait))
    out.append("</g>")
    return "".join(out)


ECART_SUITE = 1.0
"""Écart (mm) au-delà duquel deux occupants voisins d'un rail ne sont plus jointifs : une nouvelle chaîne de cotes."""


def suites_rail(r: ObjetImplantation) -> list[list[tuple[float, float]]]:
    """Suites d'occupants jointifs d'un rail (appareils et accessoires), chacune en (début, fin) le long du rail (mm)."""
    from tableau.db.depot_implantation import occupants

    bornes = sorted(((q.x, q.x + q.largeur) if r.horizontal else (q.y, q.y + q.hauteur)) for q in occupants(r))
    suites: list[list[tuple[float, float]]] = []
    for d, f in bornes:
        if suites and d - suites[-1][-1][1] <= ECART_SUITE:
            suites[-1].append((d, f))
        else:
            suites.append([(d, f)])
    return suites


def _cotes_rail(r: ObjetImplantation, e: float, trait: float) -> str:
    """Cotation automatique d'un rail, comme EPLAN pour les rails et les borniers : une cote chaînée (incrémentale) par
    suite d'appareils jointifs, du premier au dernier, reprise après chaque vide ; une cote par occupant. Au-dessus d'un
    rail horizontal (au-dessus de ses appareils), à gauche d'un rail vertical."""
    from tableau.db.depot_implantation import occupants

    qs = occupants(r)
    if not qs:
        return ""
    t = 2.2 * e
    out = ['<g class="cotes-rail" data-rail="' + escape(r.designation) + '">']
    if r.horizontal:
        yy = min(q.y for q in qs) - 3 * e
    else:
        xx = min(q.x for q in qs) - 3 * e
    for suite in suites_rail(r):
        points = [suite[0][0], *(f for _d, f in suite)]
        if r.horizontal:
            d = f"M{points[0]:g} {yy:g}H{points[-1]:g}" + "".join(f"M{p:g} {yy - e:g}V{yy + e:g}" for p in points)
        else:
            d = f"M{xx:g} {points[0]:g}V{points[-1]:g}" + "".join(f"M{xx - e:g} {p:g}H{xx + e:g}" for p in points)
        out.append(f'<path class="cote" stroke-width="{trait / 2:g}" d="{d}"/>')
        for (debut, fin) in suite:
            valeur = f"{round(fin - debut, 1):g}"
            if r.horizontal:
                out.append(_texte((debut + fin) / 2, yy - 0.8 * e, valeur, "cote-txt", "middle", font_size=f"{min(t, (fin - debut) * 0.8):g}"))
            else:
                tx, ty = xx - 0.8 * e, (debut + fin) / 2
                out.append(_texte(tx, ty, valeur, "cote-txt", "middle", font_size=f"{min(t, (fin - debut) * 0.8):g}",
                                  transform=f"rotate(-90 {tx:g} {ty:g})"))
    out.append("</g>")
    return "".join(out)


SURFACES_COTES = ("plaque", "porte", "armoire")
"""Surfaces de montage dont l'origine (coin bas gauche) sert de référence aux cotes des appareils hors rail, dans cet
ordre de préférence : la plaque, la porte, sinon l'armoire."""


def surface_de(page: Page, q: PlacementImplantation) -> ObjetImplantation | None:
    """Surface de montage d'un appareil placé : la plus petite surface (plaque, porte, armoire) contenant son centre."""
    cx, cy = q.x + q.largeur / 2, q.y + q.hauteur / 2
    surfaces = [o for o in page.objets_implantation if o.type in SURFACES_COTES
                and o.x <= cx <= o.x + o.largeur and o.y <= cy <= o.y + o.hauteur]
    return min(surfaces, key=lambda o: (SURFACES_COTES.index(o.type), o.largeur * o.hauteur, o.designation), default=None)


def cotes_hors_rail(page: Page) -> list[tuple[ObjetImplantation, list[float], list[float]]]:
    """Cotes ordonnées des appareils posés hors rail, par surface de montage : abscisses (bord gauche et droit de chaque
    appareil) et ordonnées (bord bas et haut) depuis le coin bas gauche de la surface, au dixième, sans doublon."""
    groupes: dict = {}
    for q in page.placements_implantation:
        if q.rail_id is not None:
            continue
        s = surface_de(page, q)
        if s is None:
            continue
        xs, ys = groupes.setdefault(s.id, (s, set(), set()))[1:]
        bas = s.y + s.hauteur
        xs.update((round(q.x - s.x, 1), round(q.x + q.largeur - s.x, 1)))
        ys.update((round(bas - q.y - q.hauteur, 1), round(bas - q.y, 1)))
    return [(s, sorted(xs), sorted(ys)) for s, xs, ys in sorted(groupes.values(), key=lambda g: g[0].designation)]


def _cotes_hors_rail(page: Page, e: float, trait: float) -> str:
    """Cotation automatique des appareils posés hors rail (sur la plaque, la porte) : comme EPLAN, le premier point de
    mesure est sur la surface de montage ; cotes ordonnées depuis son coin bas gauche (l'origine du plan de perçage),
    les abscisses sous la surface, les ordonnées à sa droite (la gauche porte déjà la cote de hauteur de la surface)."""
    morceaux = []
    t = 2.2 * e
    for s, xs, ys in cotes_hors_rail(page):
        x0, bas = s.x, s.y + s.hauteur
        out = [f'<g class="cotes-hors-rail" data-surface="{escape(s.designation)}">']
        yy = bas + 4 * e
        d = f"M{x0:g} {yy:g}H{x0 + max(xs):g}" + "".join(f"M{x0 + v:g} {yy - e:g}V{yy + e:g}" for v in [0, *xs])
        out.append(f'<path class="cote" stroke-width="{trait / 2:g}" d="{d}"/>')
        for v in [0, *xs]:
            tx, ty = x0 + v + 0.35 * t, yy + 1.5 * e
            out.append(_texte(tx, ty, f"{v:g}", "cote-txt", font_size=f"{t:g}", transform=f"rotate(90 {tx:g} {ty:g})"))
        xx = s.x + s.largeur + 4 * e
        d = f"M{xx:g} {bas:g}V{bas - max(ys):g}" + "".join(f"M{xx - e:g} {bas - v:g}H{xx + e:g}" for v in [0, *ys])
        out.append(f'<path class="cote" stroke-width="{trait / 2:g}" d="{d}"/>')
        for v in [0, *ys]:
            out.append(_texte(xx + 1.5 * e, bas - v + 0.35 * t, f"{v:g}", "cote-txt", font_size=f"{t:g}"))
        out.append("</g>")
        morceaux.append("".join(out))
    return "".join(morceaux)


def _degagements_implantation(page: Page, e: float, trait: float) -> str:
    """Dégagements de montage des appareils placés (« Einbauabstände » d'EPLAN, bouton de la vue) : la bande autour de
    chaque appareil, hachurée en bleu et bordée d'un tireté, sous les appareils (un voisin posé dedans la recouvre). Un
    groupe à part (`g.degagements`) que l'éditeur montre ou cache (Affichage › Dégagements de montage) ; affichage de
    l'éditeur seulement, pas imprimé."""
    from tableau.db.depot_implantation import zone_degagement

    zones = [(q, z) for q in sorted(page.placements_implantation, key=lambda q: (q.y, q.x)) if (z := zone_degagement(q))]
    if not zones:
        return ""
    out = [f'<g class="degagements"><defs><pattern id="hachure-degagement" width="{2.5 * e:g}" height="{2.5 * e:g}" '
           f'patternUnits="userSpaceOnUse" patternTransform="rotate(-45)"><line x1="0" y1="0" x2="0" y2="{2.5 * e:g}" '
           f'stroke="#4f7fb3" stroke-width="{trait / 2:g}"/></pattern></defs>']
    for q, (x0, y0, x1, y1) in zones:
        x, y, w, h = q.x, q.y, q.largeur, q.hauteur
        d = f"M{x0:g} {y0:g}H{x1:g}V{y1:g}H{x0:g}Z M{x:g} {y:g}V{y + h:g}H{x + w:g}V{y:g}Z"
        out.append(f'<path class="degagement" data-id="{q.id}" d="{d}" stroke-width="{trait / 2:g}" '
                   f'stroke-dasharray="{2 * e:g} {1.5 * e:g}"/>')
    out.append("</g>")
    return "".join(out)


def _densite_implantation(page: Page) -> str:
    """Densité de puissance des appareils placés (« Verlustleistungsdichte », vue thermique d'EPLAN) : chaque appareil
    ayant une puissance dissipée, teinté selon son niveau (1 vert à 5 rouge, relatif au plus dense de la page). Un groupe
    à part (`g.densite-puissance`) que l'éditeur montre ou cache (Affichage › Densité de puissance) ; pas imprimé."""
    from sqlalchemy.orm import object_session

    from tableau.db.depot_thermique import densites

    session = object_session(page)
    ds = densites(session, page) if session is not None else []
    if not ds:
        return ""
    places = {str(q.id): q for q in page.placements_implantation}
    out = ['<g class="densite-puissance" hidden="">']
    for d in ds:
        q = places[d["id"]]
        out.append(f'<rect class="niveau-{d["niveau"]}" data-id="{q.id}" data-densite="{d["densite"]:g}" data-puissance="{d["puissance"]:g}" '
                   f'x="{q.x:g}" y="{q.y:g}" width="{q.largeur:g}" height="{q.hauteur:g}"><title>{escape(d["repere"])} : '
                   f'{d["puissance"]:g} W, {d["densite"]:g} W/dm²</title></rect>')
    out.append("</g>")
    return "".join(out)


def _attributs_degagements(q: PlacementImplantation) -> str:
    """Dégagements de montage d'un appareil placé, pour l'éditeur (aimant, dialogue) : `data-degagements`, vus sur la
    page (haut bas gauche droite, rotation comprise ; absent sans dégagement), `data-degagements-source`, ceux du
    placement ou de l'article avant rotation, et `data-degagements-propres` si ce sont ceux du placement."""
    from tableau.db.depot_implantation import COTES, degagements_effectifs, degagements_source

    dg, source = degagements_effectifs(q), degagements_source(q)
    attrs = f' data-degagements="{" ".join(f"{dg[k]:g}" for k in COTES)}"' if any(dg.values()) else ""
    attrs += f' data-degagements-source="{" ".join(f"{source[k]:g}" for k in COTES)}"'
    return attrs + (' data-degagements-propres="1"' if q.degagements is not None else "")


def _a_zones(q: PlacementImplantation) -> bool:
    from tableau.db.depot_implantation import article_de

    art = article_de(q.fonction, q.rang_article or 0)
    return bool(art is not None and (art.percage or {}).get("zones"))


def _usinages_implantation(page: Page, e: float, trait: float) -> str:
    """Usinages des gabarits de perçage (Pro Panel) sur la page d'implantation, par-dessus les appareils, comme les
    Bohrbilder qu'EPLAN montre en vue de face : trous, taraudages, découpes (rondes, rectangulaires, contours libres)
    et zones interdites des articles. Les découpes et zones posées à la main sont déjà dessinées (objets)."""
    from sqlalchemy.orm import object_session

    from tableau.db.depot_usinage import pour_page

    session = object_session(page)
    if session is None or not (page.placements_implantation or any(
            o.type in ("rail", "goulotte") and o.article is not None and o.article.percage for o in page.objets_implantation)):
        return ""
    usinages, zones = pour_page(session, page)
    morceaux = []
    for z in zones:
        if z.origine != "gabarit" or z.sur_page is None:
            continue
        x0, y0, x1, y1 = z.sur_page
        morceaux.append(f'<rect class="zone-gabarit" data-source="{escape(z.source)}" x="{x0:g}" y="{y0:g}" width="{x1 - x0:g}" '
                        f'height="{y1 - y0:g}" stroke-width="{trait / 2:g}" stroke-dasharray="{2 * e:g} {e:g}"/>')
    for u in usinages:
        if u.origine != "gabarit" or u.sur_page is None:
            continue
        cx, cy, points = u.sur_page
        attributs = f'class="usinage {u.type}" data-type="{u.type}" data-source="{escape(u.source)}" stroke-width="{trait / 2:g}"'
        if points:
            d = "M" + "L".join(f"{px:g} {py:g}" for px, py in points) + "Z"
            morceaux.append(f'<path {attributs} d="{d}"/>')
        elif u.rond:
            morceaux.append(f'<circle {attributs} cx="{cx:g}" cy="{cy:g}" r="{(u.diametre or 0) / 2:g}"/>')
        else:
            # tourné de 90 ou 270 sur la page : largeur et hauteur sont déjà échangées par le gabarit
            w, h = u.largeur or 0, u.hauteur or 0
            rx = f' rx="{u.rayon:g}"' if u.rayon else ""
            morceaux.append(f'<rect {attributs} x="{cx - w / 2:g}" y="{cy - h / 2:g}" width="{w:g}" height="{h:g}"{rx}/>')
    if not morceaux:
        return ""
    return f'<g class="usinages" data-usinages="{len(morceaux)}">' + "".join(morceaux) + "</g>"


POLES_BARRES = ("L1", "L2", "L3", "N", "PE")
"""Nom des barres d'un jeu de barres, dans l'ordre des pôles."""


def _objet_implantation(o: ObjetImplantation, e: float, trait: float, cotes: bool | None, noms: dict[str, str]) -> str:
    x, y, w, h = o.x, o.y, o.largeur, o.hauteur
    t = 2.5 * e
    largeur_trait = trait * (2 if o.type == "armoire" else 1)
    morceaux = [f'<g data-type="objet_implantation" data-id="{o.id}"{_pos(o)} data-objet="{o.type}" data-echelle="{e:g}" '
                f'data-largeur="{w:g}" data-hauteur="{h:g}" data-designation="{escape(o.designation)}"'
                + (f' data-article="{escape(o.article.cle)}"' if o.article else "") + '>',
                _forme_objet(o, largeur_trait)]
    if o.type == "rail":  # profil chapeau : deux bords repliés
        for k in (0.2, 0.8):
            if o.horizontal:
                yy = y + h * k
                morceaux.append(f'<line x1="{x:g}" y1="{yy:g}" x2="{x + w:g}" y2="{yy:g}" stroke="#000" stroke-width="{trait / 2:g}"/>')
            else:
                xx = x + w * k
                morceaux.append(f'<line x1="{xx:g}" y1="{y:g}" x2="{xx:g}" y2="{y + h:g}" stroke="#000" stroke-width="{trait / 2:g}"/>')
    elif o.type == "jeu_barres":  # jeu de barres (Sammelschienensystem) : supports, puis une barre par pôle, nommée
        from tableau.db.depot_barres import rectangles_barres, rectangles_supports

        for sx, sy, sw, sh in rectangles_supports(o):
            morceaux.append(f'<rect class="support-barres" x="{sx:g}" y="{sy:g}" width="{sw:g}" height="{sh:g}" stroke-width="{trait / 2:g}"/>')
        barres = rectangles_barres(o)
        for k, (bx, by, bw, bh) in enumerate(barres):
            morceaux.append(f'<rect class="barre" data-pole="{k + 1}" x="{bx:g}" y="{by:g}" width="{bw:g}" height="{bh:g}" stroke-width="{trait / 2:g}"/>')
            nom = POLES_BARRES[k] if len(barres) > 1 else ""
            tp = min(t, 0.8 * min(bw, bh))
            if nom and o.horizontal:
                morceaux.append(_texte(bx + bw - 1.5 * e, by + bh / 2 + tp * 0.35, nom, "pole-txt", "end", font_size=f"{tp:g}"))
            elif nom:
                morceaux.append(_texte(bx + bw / 2, by + bh - 1.5 * e, nom, "pole-txt", "middle", font_size=f"{tp:g}"))
    elif o.type == "decoupe" and (o.proprietes or {}).get("forme") == "ronde":  # croix d'axes du perçage
        r = w / 2
        morceaux.append(f'<path class="decoupe-croix" d="M{x - 0.2 * r:g} {y + r:g}H{x + w + 0.2 * r:g}M{x + r:g} {y - 0.2 * r:g}V{y + h + 0.2 * r:g}" '
                        f'stroke="#000" stroke-width="{trait / 2:g}" stroke-dasharray="{2 * e:g} {1 * e:g}"/>')
    elif o.type == "decoupe" and (o.proprietes or {}).get("forme") == "contour":  # contour libre : sans croix
        pass
    elif o.type in ("zone_interdite", "plage"):  # zone interdite (hachurée), plage de routage (teintée) : bord tireté
        pass
    elif o.type == "passage":  # passage de câblage (Verdrahtungsdurchbruch) : ouverture, flèche de traversée
        morceaux.append(f'<path class="passage-fleche" d="M{x + w * 0.2:g} {y + h / 2:g}H{x + w * 0.8:g}M{x + w * 0.65:g} {y + h * 0.3:g}'
                        f'L{x + w * 0.8:g} {y + h / 2:g}L{x + w * 0.65:g} {y + h * 0.7:g}" fill="none" stroke="#d07a1c" '
                        f'stroke-width="{trait / 2:g}"/>')
    elif o.type == "entree_cable":  # entrée de câble (presse-étoupe) : cercle et son centre
        morceaux.append(f'<circle class="entree-centre" cx="{x + w / 2:g}" cy="{y + h / 2:g}" r="{min(w, h) / 6:g}" fill="#000"/>')
    elif o.type == "decoupe":  # découpe (Ausbruch) : croix de perçage
        morceaux.append(f'<path class="decoupe-croix" d="M{x:g} {y:g}L{x + w:g} {y + h:g}M{x + w:g} {y:g}L{x:g} {y + h:g}" '
                        f'stroke="#000" stroke-width="{trait / 2:g}" stroke-dasharray="{2 * e:g} {1 * e:g}"/>')
    elif o.type == "chemin":  # chemin de routage (Pro Panel) : trait mixte violet sur l'axe, sans matière
        if o.horizontal:
            d = f"M{x:g} {y + h / 2:g}H{x + w:g}"
        else:
            d = f"M{x + w / 2:g} {y:g}V{y + h:g}"
        morceaux.append(f'<path class="chemin-axe" d="{d}" stroke-width="{trait:g}" stroke-dasharray="{6 * e:g} {1.5 * e:g} {1 * e:g} {1.5 * e:g}"/>')
    elif o.type == "goulotte":  # couvercle : trait d'axe
        if o.horizontal:
            morceaux.append(f'<line x1="{x:g}" y1="{y + h / 2:g}" x2="{x + w:g}" y2="{y + h / 2:g}" stroke="#888" '
                            f'stroke-width="{trait / 2:g}" stroke-dasharray="{4 * e:g} {2 * e:g}"/>')
        else:
            morceaux.append(f'<line x1="{x + w / 2:g}" y1="{y:g}" x2="{x + w / 2:g}" y2="{y + h:g}" stroke="#888" '
                            f'stroke-width="{trait / 2:g}" stroke-dasharray="{4 * e:g} {2 * e:g}"/>')
    # Désignation : en haut à gauche d'une armoire ou d'une plaque, au début d'un rail ou d'une goulotte.
    taille = min(t, 0.8 * min(w, h)) if o.type in ("rail", "goulotte") else t
    if o.type == "chemin":  # désignation à côté du trait, au début
        tx, ty = (x + 1.5 * e, y - 0.8 * e) if o.horizontal else (x + w + 0.8 * e, y + t)
        morceaux.append(_texte(tx, ty, o.designation, "chemin-txt", font_size=f"{0.8 * t:g}"))
    elif o.type == "jeu_barres":  # jeu de barres : désignation au-dessus de son début (à gauche s'il est vertical)
        if o.horizontal:
            morceaux.append(_texte(x, y - 0.8 * e, o.designation, "irep", font_size=f"{0.8 * t:g}"))
        else:
            tx, ty = x - 0.8 * e, y
            morceaux.append(_texte(tx, ty, o.designation, "irep", "end", font_size=f"{0.8 * t:g}", transform=f"rotate(-90 {tx:g} {ty:g})"))
    elif o.type in ("rail", "goulotte") and not o.horizontal:
        tx, ty = x + w / 2 + taille * 0.35, y + 1.5 * e
        morceaux.append(_texte(tx, ty, o.designation, "irep", "end", font_size=f"{taille:g}", transform=f"rotate(-90 {tx:g} {ty:g})"))
    elif o.type in ("rail", "goulotte"):
        morceaux.append(_texte(x + 1.5 * e, y + h / 2 + taille * 0.35, o.designation, "irep", font_size=f"{taille:g}"))
    elif o.type == "decoupe":  # découpe : sans texte (l'appareil posé dessus la nomme)
        pass
    elif o.type == "passage":  # passage de câblage : désignation au-dessus
        morceaux.append(_texte(x, y - 0.8 * e, o.designation, "irep", font_size=f"{0.8 * t:g}"))
    elif o.type == "entree_cable":  # entrée de câble : désignation à droite
        morceaux.append(_texte(x + w + 0.8 * e, y + h / 2 + 0.35 * t, o.designation, "irep", font_size=f"{t:g}"))
    elif o.type in ("zone_interdite", "plage"):  # zone interdite, plage de routage : désignation dans son coin haut gauche
        taille = min(t, 0.6 * h, 0.9 * w / max(len(o.designation), 1) / 0.6)
        morceaux.append(_texte(x + 0.8 * e, y + taille + 0.5 * e, o.designation, "zone-txt" if o.type == "zone_interdite" else "plage-txt",
                               font_size=f"{taille:g}"))
    else:  # armoire : sous son bord bas ; plaque, porte : dans son coin bas gauche
        libelle = o.designation + (f" {o.article.reference}" if o.article else "")
        ty = y + h + 1.5 * e + t * 0.8 if o.type == "armoire" else y + h - 1.5 * e
        morceaux.append(_texte(x + 1.5 * e, ty, libelle, "irep", font_size=f"{t:g}"))
    if cotes:
        morceaux.append(_cotes(o, e, trait))
    morceaux.append("</g>")
    return "".join(morceaux)


def _forme_objet(o: ObjetImplantation, largeur_trait: float) -> str:
    """Tracé d'un objet d'implantation : rectangle ; cercle d'une découpe ronde ; polygone d'une découpe en contour
    libre ; rectangle hachuré à bord tireté d'une zone interdite au perçage."""
    x, y, w, h = o.x, o.y, o.largeur, o.hauteur
    forme = (o.proprietes or {}).get("forme") if o.type == "decoupe" else None
    if forme == "ronde":
        return f'<circle class="decoupe" data-forme="ronde" cx="{x + w / 2:g}" cy="{y + h / 2:g}" r="{w / 2:g}" stroke-width="{largeur_trait:g}"/>'
    if forme == "contour" and (pts := (o.proprietes or {}).get("points")):
        d = "M" + "L".join(f"{x + float(p[0]):g} {y + float(p[1]):g}" for p in pts) + "Z"
        return (f'<path class="decoupe" data-forme="contour" d="{d}" stroke-width="{largeur_trait:g}"/>'
                f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="transparent" stroke="none"/>')
    if o.type == "entree_cable":
        return (f'<circle class="entree_cable" cx="{x + w / 2:g}" cy="{y + h / 2:g}" r="{min(w, h) / 2:g}" '
                f'stroke-width="{largeur_trait:g}"/><rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="transparent" stroke="none"/>')
    if o.type == "passage":
        return (f'<rect class="passage" x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" stroke-width="{largeur_trait:g}" '
                f'stroke-dasharray="{3 * largeur_trait:g} {1.5 * largeur_trait:g}"/>')
    if o.type == "jeu_barres":  # enveloppe du jeu de barres : teintée, bord fin tireté (les barres se dessinent dessus)
        return (f'<rect class="jeu_barres" x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" stroke-width="{largeur_trait / 2:g}" '
                f'stroke-dasharray="{4 * largeur_trait:g} {2 * largeur_trait:g}"/>')
    if o.type == "plage":  # plage de routage (Verlegebereich) : teintée, bord en trait mixte
        return (f'<rect class="plage" x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" stroke-width="{largeur_trait:g}" '
                f'stroke-dasharray="{6 * largeur_trait:g} {2 * largeur_trait:g} {1 * largeur_trait:g} {2 * largeur_trait:g}"/>')
    if o.type == "zone_interdite":
        from tableau.db.depot_implantation import interdit_placement, portee_zone

        zone = (f'<rect class="zone_interdite" data-portee="{portee_zone(o)}" x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" '
                f'stroke-width="{largeur_trait:g}" stroke-dasharray="{4 * largeur_trait:g} {2 * largeur_trait:g}"/>')
        if interdit_placement(o):  # zone verrouillée (placement interdit) : barrée d'une croix, comme un emplacement condamné
            zone += (f'<path class="zone-verrouillee" d="M{x:g} {y:g}L{x + w:g} {y + h:g}M{x + w:g} {y:g}L{x:g} {y + h:g}" '
                     f'stroke="#b03a2e" stroke-width="{largeur_trait:g}"/>')
        return zone
    return f'<rect class="{o.type}" x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" stroke-width="{largeur_trait:g}"/>'


def _cotes(o: ObjetImplantation, e: float, trait: float) -> str:
    """Cotes : largeur et hauteur d'une armoire ou d'une plaque (au-dessus et à gauche), longueur d'un rail ou
    d'une goulotte (le long de son bord)."""
    x, y, w, h = o.x, o.y, o.largeur, o.hauteur
    t = 2.2 * e
    d = (8 if o.type == "armoire" else 4) * e
    out = []

    def horizontale(yy: float, x1: float, x2: float, texte: str) -> None:
        out.append(f'<path class="cote" stroke-width="{trait / 2:g}" d="M{x1:g} {yy:g}H{x2:g}M{x1:g} {yy - e:g}V{yy + e:g}'
                   f'M{x2:g} {yy - e:g}V{yy + e:g}"/>')
        out.append(_texte((x1 + x2) / 2, yy - 0.8 * e, texte, "cote-txt", "middle", font_size=f"{t:g}"))

    def verticale(xx: float, y1: float, y2: float, texte: str) -> None:
        out.append(f'<path class="cote" stroke-width="{trait / 2:g}" d="M{xx:g} {y1:g}V{y2:g}M{xx - e:g} {y1:g}H{xx + e:g}'
                   f'M{xx - e:g} {y2:g}H{xx + e:g}"/>')
        tx, ty = xx - 0.8 * e, (y1 + y2) / 2
        out.append(_texte(tx, ty, texte, "cote-txt", "middle", font_size=f"{t:g}", transform=f"rotate(-90 {tx:g} {ty:g})"))

    if o.type in ("armoire", "plaque", "porte", "decoupe", "zone_interdite", "plage"):
        horizontale(y - d, x, x + w, f"{w:g}")
        verticale(x - d, y, y + h, f"{h:g}")
    elif o.horizontal:
        horizontale(y - 2 * e, x, x + w, f"{w:g}")
    else:
        verticale(x - 2 * e, y, y + h, f"{h:g}")
    return "".join(out)


def _legende_fenetre(o: ObjetImplantation, e: float, trait: float) -> str:
    """Légende de fenêtre d'une plaque (« Fensterlegende » de la légende d'armoire d'EPLAN) : un tableau posé sur la page
    d'implantation, à sa position (mm réels ; à droite de la plaque par défaut), aux tailles papier (textes de 2,5 mm,
    lignes de 5 mm) : titre, puis position, repère, article et désignation de chaque appareil numéroté de la plaque. Dans
    la langue du projet ; textes trop longs coupés à leur colonne."""
    from tableau.db.depot_implantation import article_de, position_legende, positions_legende
    from tableau.db.nomenclature import texte_langue

    langue = o.page.projet.langue_sortie
    x0, y0 = position_legende(o)
    t, ligne = 2.5 * e, 5.0 * e
    colonnes = [("implantation.legende.position", 12.0), ("implantation.legende.repere", 32.0),
                ("implantation.legende.article", 38.0), ("implantation.legende.designation", 60.0)]
    largeur = sum(c[1] for c in colonnes) * e
    lignes = []
    for n, q in positions_legende(o):
        art = article_de(q.fonction, q.rang_article or 0)
        libelle = texte_langue(q.fonction.appareil.libelle, langue) or (texte_langue(art.designation, langue) if art else "")
        lignes.append((str(n), q.fonction.repere + (f" ({(q.rang_article or 0) + 1})" if q.rang_article else ""),
                       art.reference if art else "", libelle or ""))
    hauteur = ligne * (len(lignes) + 2)
    out = [f'<g class="legende-armoire" data-plaque="{o.id}" data-designation="{escape(o.designation)}" data-lignes="{len(lignes)}">',
           f'<rect class="legende-cadre" x="{x0:g}" y="{y0:g}" width="{largeur:g}" height="{hauteur:g}" fill="#fff" stroke="#000" '
           f'stroke-width="{trait:g}"/>',
           _texte(x0 + e, y0 + ligne - 1.4 * e, msg("implantation.legende.titre", designation=o.designation).texte(langue),
                  "legende-titre", font_size=f"{t * 1.1:g}", font_weight="bold")]
    yy = y0 + ligne
    rangees = [tuple(msg(c[0]).texte(langue) for c in colonnes), *lignes]
    for i, valeurs in enumerate(rangees):
        out.append(f'<line x1="{x0:g}" y1="{yy:g}" x2="{x0 + largeur:g}" y2="{yy:g}" stroke="#000" stroke-width="{trait / (1 if i < 2 else 2):g}"/>')
        xx = x0
        for (_cle, w), v in zip(colonnes, valeurs, strict=True):
            out.append(_texte(xx + e, yy + ligne - 1.4 * e, _couper(v, (w - 2) * e, t), "legende-txt" if i else "legende-entete",
                              font_size=f"{t:g}"))
            xx += w * e
        yy += ligne
    xx = x0
    for _cle, w in colonnes[:-1]:
        xx += w * e
        out.append(f'<line x1="{xx:g}" y1="{y0 + ligne:g}" x2="{xx:g}" y2="{y0 + hauteur:g}" stroke="#000" stroke-width="{trait / 2:g}"/>')
    out.append("</g>")
    return "".join(out)


def _accessoire_implantation(a, e: float, trait: float, noms: dict[str, str]) -> str:
    """Accessoire de rail (butée d'extrémité, plaque d'extrémité, séparateur) : petit rectangle barré d'une
    diagonale, sans repère écrit (il est étroit ; le navigateur et la liste le nomment), comme dans EPLAN."""
    x, y, w, h = a.x, a.y, a.largeur, a.hauteur
    return (f'<g data-type="accessoire_implantation" data-id="{a.id}"{_pos(a)} data-objet="{a.type}" data-echelle="{e:g}" '
            f'data-largeur="{w:g}" data-hauteur="{h:g}" data-rail="{a.rail_id}" '
            f'data-designation="{escape(a.designation)}" data-nom="{escape(noms[a.type])}">'
            f'<rect class="accessoire" x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" stroke-width="{trait:g}"/>'
            f'<line x1="{x:g}" y1="{y + h:g}" x2="{x + w:g}" y2="{y:g}" stroke="#000" stroke-width="{trait / 2:g}"/></g>')


def _attributs_poles(q: PlacementImplantation) -> str:
    """Appareil posé sur un jeu de barres : pôles pris (`data-poles-pris`, `L2-L3`), choisis (`data-poles-barres`, vide :
    par défaut) et pôles du jeu (`data-poles-jeu`), pour le dialogue de l'éditeur."""
    if q.rail is None or q.rail.type != "jeu_barres":
        return ""
    from tableau.db.depot_barres import decrire_poles, poles

    d = decrire_poles(q)
    return (f' data-poles-pris="{d["poles_pris"]}" data-poles-barres="{d["poles_barres"] or ""}"'
            f' data-poles-jeu="{poles(q.rail)}"')


def _appareil_place(q: PlacementImplantation, e: float, trait: float, repere: str, editeur: bool, position: int | None = None) -> str:
    """Appareil placé : rectangle aux dimensions de l'article (échangées à 90 et 270), repère au centre
    (vertical si l'appareil est étroit) ou, si sa plaque a une légende d'armoire, son numéro de position ; un appareil
    tourné porte un trait sur le côté qui était son haut."""
    x, y, w, h = q.x, q.y, q.largeur, q.hauteur
    f = q.fonction
    rotation = q.rotation or 0
    morceaux = [f'<g data-type="implantation" data-id="{q.id}"{_pos(q)} data-echelle="{e:g}" data-largeur="{w:g}" '
                f'data-hauteur="{h:g}" data-rotation="{rotation:d}" data-fonction="{f.id}" data-appareil="{escape(f.appareil.repere)}"'
                + (f' data-rail="{q.rail_id}"' if q.rail_id else "")
                + (f' data-adaptateur="{escape(q.adaptateur.cle)}"' if q.adaptateur is not None else "") + _attributs_poles(q)
                + (f' data-position="{position}"' if position is not None else "")
                + (_attributs_degagements(q) if editeur else "") + ">",
                f'<rect class="appareil" x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" stroke-width="{trait:g}"/>']
    if rotation:  # trait sur le côté qui était le haut de l'article : l'appareil se lit tourné
        d = min(w, h) * 0.18
        bords = {90: (x + w - d, y + d, x + w - d, y + h - d), 180: (x + d, y + h - d, x + w - d, y + h - d),
                 270: (x + d, y + d, x + d, y + h - d)}
        x1, y1, x2, y2 = bords[rotation]
        morceaux.append(f'<line class="haut-appareil" x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}" stroke="#000" '
                        f'stroke-width="{trait / 2:g}"/>')
    t = 2.5 * e
    longueur = 0.6 * t * len(repere)
    cx, cy = x + w / 2, y + h / 2
    if longueur <= w * 0.95 or w >= h:
        taille = min(t, w * 0.95 / (0.6 * len(repere)) if repere else t, h * 0.8)
        morceaux.append(_texte(cx, cy + taille * 0.35, repere, "irep", "middle", font_size=f"{taille:g}"))
    else:  # étroit : repère vertical, lu de bas en haut
        taille = min(t, w * 0.8, h * 0.95 / (0.6 * len(repere)) if repere else t)
        tx, ty = cx + taille * 0.35, cy
        morceaux.append(_texte(tx, ty, repere, "irep", "middle", font_size=f"{taille:g}", transform=f"rotate(-90 {tx:g} {ty:g})"))
    morceaux.append("</g>")
    return "".join(morceaux)
