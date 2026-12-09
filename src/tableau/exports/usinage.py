"""Exports de fabrication des usinages (Pro Panel, étape 3), comme les sorties NC et les gabarits de perçage d'EPLAN Pro
Panel : plan de perçage, DXF par pièce, CSV générique. Les usinages viennent de `tableau.db.depot_usinage`.

- **Plan de perçage** (SVG, mm) d'une pièce : contour, usinages numérotés, **cotes ordonnées** depuis l'origine (coin
  bas gauche de la pièce) le long du bas (x) et de la gauche (y), comme une cotation de fabrication ; ce que montre
  l'éditeur et que la CLI écrit (`--svg`).
- **DXF** d'une pièce (R2000, mm, origine au coin bas gauche, y vers le haut) : calque `CONTOUR` (rectangle de la
  pièce), `TROUS` (cercles), `TARAUDAGES` (cercle du diamètre nominal), `DECOUPES` (cercles ; rectangles, coins
  arrondis compris ; contours libres en LWPOLYLINE fermée) ; rien d'autre (ni texte, ni cote, ni zone interdite) :
  c'est le fichier qu'une machine ou une FAO relit, comme l'export DXF des données NC d'EPLAN. Toutes les pièces d'un
  lieu : une archive zip. Pour une **machine** au format `dxf`, ses réglages `dxf` (onglets « Bohrungen » et
  « Gewinde » d'EPLAN) ajoutent un point au centre et le texte du diamètre (préfixe + mm) des trous et taraudages, et
  écrivent un taraudage à son trou de noyau (DIN 13-1) plutôt qu'au nominal.
- **CSV** générique (séparateur `;`, point décimal, UTF-8, une ligne par usinage) : `lieu`, `piece`, `numero`, `type`,
  `x`, `y` (centre), `diametre`, `largeur`, `hauteur`, `rayon`, `filetage`, `profondeur` (vide : débouchant),
  `source`, `sommets` (contour libre : `x y` de chaque sommet, séparés par `|`, dans l'ordre du contour ; `largeur`
  et `hauteur` sont alors celles de sa boîte), `remplace` (découpe de remplacement d'un profilé hors d'une zone
  interdite, ou exception de perçage de la machine) et `programme` (sous-programme de la machine).
- **Machine** (Pro Panel, suite) : exportés pour une machine (`machine`), les usinages suivent ses **exceptions de
  perçage** (`usinage.machines` du standard, les « Bohrausnahmen » d'EPLAN) : remplacés par un autre usinage, ou
  confiés à un sous-programme (calque DXF `PROGRAMME_<nom>`, colonne `programme`).
- Le **plan de perçage** montre aussi les **zones interdites** au perçage de la pièce (rectangles hachurés, nommés).

Les **formats des machines** sont écrits par les post-processeurs de `tableau.exports.machines` (G-code ISO 6983,
gabarit de lignes à adapter, CSV et DXF dans le repère de la machine) ; les formats fermés de Rittal Perforex BC / LC
et de Steinhauer (.CNC) ne sont pas écrits (non documentés publiquement).
"""

from __future__ import annotations

import csv
import io
import re
import zipfile
from html import escape

from tableau.constats import msg
from tableau.db.depot_usinage import CALQUES, Piece, Usinages

COULEURS_DXF = {"CONTOUR": 7, "TROUS": 1, "TARAUDAGES": 3, "DECOUPES": 5}
COLONNES_CSV = ("lieu", "piece", "numero", "type", "x", "y", "diametre", "largeur", "hauteur", "rayon", "filetage",
                "profondeur", "source", "sommets", "remplace", "programme")
LEGENDE = {"fr": "{n} usinage(s) · cotes en mm depuis l'origine (coin bas gauche), centre des usinages",
           "de": "{n} Bearbeitung(en) · Masse in mm ab Nullpunkt (Ecke links unten), Mitte der Bearbeitungen",
           "en": "{n} machining operation(s) · dimensions in mm from the origin (bottom left corner), centre of each"}
COULEURS_SVG = {"trou": "#c0392b", "taraudage": "#1e8449", "decoupe_ronde": "#1f4e9c", "decoupe_rectangulaire": "#1f4e9c",
                "decoupe_contour": "#1f4e9c"}
COULEUR_ZONE = "#b03a2e"


def _nom(texte: str) -> str:
    return re.sub(r'[<>:"/\\|?*\x00-\x1f=+&#\s]+', "_", texte).strip(" ._") or "piece"


def nom_fichier(u: Usinages, piece: Piece | None, extension: str) -> str:
    lieu = u.page.lieu.texte if u.page.lieu else ""
    base = _nom(f"{u.page.projet.code}{lieu}-{piece.code}" if piece is not None else f"{u.page.projet.code}{lieu}-usinages")
    return f"{base}.{extension}"


# --- CSV ---------------------------------------------------------------------------------------------------------


def _n(v) -> str:
    return "" if v is None else f"{float(v):g}"


def exporter_csv(u: Usinages, piece: str | None = None) -> bytes:
    """CSV générique des usinages du lieu (ou d'une pièce)."""
    tampon = io.StringIO()
    w = csv.writer(tampon, delimiter=";", lineterminator="\n")
    w.writerow(COLONNES_CSV)
    lieu = u.page.lieu.texte if u.page.lieu else ""
    for pc in u.pieces:
        if piece is not None and pc.code != piece:
            continue
        for x in pc.usinages:
            largeur, hauteur = x.largeur, x.hauteur
            if x.points:
                dx, dy = x.demi
                largeur, hauteur = round(2 * dx, 2), round(2 * dy, 2)
            sommets = "|".join(f"{_n(px)} {_n(py)}" for px, py in x.points) if x.points else ""
            w.writerow([lieu, pc.code, x.numero, x.type, _n(x.x), _n(x.y), _n(x.diametre), _n(largeur), _n(hauteur),
                        _n(x.rayon), x.filetage or "", _n(x.profondeur), x.source, sommets, _remplace(x), x.programme or ""])
    return tampon.getvalue().encode("utf-8")


def _remplace(x) -> str:
    """Colonne `remplace` : ce que l'usinage remplace — `zone Z1 @ x y` (découpe de remplacement d'un profilé, à sa
    position d'origine) ou `machine M : taraudage M20` (exception de perçage de la machine)."""
    r = x.remplace
    if not r:
        return ""
    if r.get("motif") == "zone":
        return f"zone {r.get('zone')} @ {_n(r.get('x'))} {_n(r.get('y'))}"
    return f"machine {r.get('machine')} : {r.get('type')} {r.get('cote')}"


# --- DXF ---------------------------------------------------------------------------------------------------------


def _rectangle(msp, x0: float, y0: float, x1: float, y1: float, rayon: float | None, calque: str) -> None:
    if not rayon:
        msp.add_lwpolyline([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], close=True, dxfattribs={"layer": calque})
        return
    r, b = rayon, 0.41421356237  # renflement d'un quart de cercle : tan(90° / 4)
    pts = [(x0 + r, y0, 0), (x1 - r, y0, b), (x1, y0 + r, 0), (x1, y1 - r, b), (x1 - r, y1, 0), (x0 + r, y1, b),
           (x0, y1 - r, 0), (x0, y0 + r, b)]
    msp.add_lwpolyline(pts, format="xyb", close=True, dxfattribs={"layer": calque})


def _diametre_dxf(x, reglages) -> float:
    """Diamètre écrit d'un trou ou d'un taraudage : celui de l'usinage, ou le trou de noyau d'un taraudage."""
    if x.type == "taraudage" and reglages is not None and reglages.taraudage == "noyau" and x.filetage:
        from tableau.exports.machines import diametre_noyau

        if (d := diametre_noyau(x.filetage)) is not None:
            return d
    return x.diametre or 0


def piece_en_dxf(u: Usinages, pc: Piece, reglages=None):
    """DXF d'une pièce ; `reglages` (`DxfUsinage` d'une machine) : repère au centre et texte du diamètre des trous et
    taraudages, taraudage au diamètre nominal ou au trou de noyau."""
    from tableau.exports.dxf import VERSION_DXF, _cadrer, _outil

    ezdxf = _outil()
    from ezdxf import units

    doc = ezdxf.new(VERSION_DXF, setup=False)
    doc.units = units.MM
    doc.header["$MEASUREMENT"] = 1
    for nom, couleur in COULEURS_DXF.items():
        doc.layers.add(nom, color=couleur)
    doc.header["$PROJECTNAME"] = f"{u.page.projet.code} {pc.code}"[:200]
    zx, zy = pc.zero  # zéro de la machine (export pour une machine), sinon le coin bas gauche
    _cadrer(doc, 0.0 - zx, 0.0 - zy, pc.largeur - zx, pc.hauteur - zy)
    msp = doc.modelspace()
    _rectangle(msp, 0.0 - zx, 0.0 - zy, pc.largeur - zx, pc.hauteur - zy, None, "CONTOUR")
    for x in pc.usinages:
        calque = CALQUES[x.type]
        if x.programme:  # exception de perçage confiée à un sous-programme de la machine : son calque le nomme
            calque = _nom(f"PROGRAMME_{x.programme}")[:250]
            if calque not in doc.layers:
                doc.layers.add(calque, color=6)
        if x.points:  # contour libre : polyligne fermée
            msp.add_lwpolyline(x.points, close=True, dxfattribs={"layer": calque})
        elif x.rond:
            d = _diametre_dxf(x, reglages)
            msp.add_circle((x.x, x.y), d / 2, dxfattribs={"layer": calque})
            if reglages is not None and x.type in ("trou", "taraudage"):
                if reglages.centres:
                    msp.add_point((x.x, x.y), dxfattribs={"layer": calque})
                if reglages.textes:
                    t = msp.add_text(f"{reglages.prefixe}{d:g}", height=reglages.hauteur_texte, dxfattribs={"layer": calque})
                    t.set_placement((x.x, x.y), align=_centre_milieu())
        else:
            x0, y0, x1, y1 = x.boite
            _rectangle(msp, x0, y0, x1, y1, x.rayon, calque)
    return doc


def _centre_milieu():
    from ezdxf.enums import TextEntityAlignment

    return TextEntityAlignment.MIDDLE_CENTER


def exporter_dxf(u: Usinages, piece: str, reglages=None) -> bytes:
    from tableau.exports.dxf import _octets

    return _octets(piece_en_dxf(u, u.piece(piece), reglages))


def exporter_zip(u: Usinages) -> bytes:
    """Un DXF par pièce du lieu de montage, et le CSV de toutes, dans une archive zip."""
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w", zipfile.ZIP_DEFLATED) as z:
        for pc in u.pieces:
            z.writestr(nom_fichier(u, pc, "dxf"), exporter_dxf(u, pc.code))
        z.writestr(nom_fichier(u, None, "csv"), exporter_csv(u))
    return tampon.getvalue()


# --- plan de perçage (SVG) ---------------------------------------------------------------------------------------


def _etaler(valeurs: list[float], pas: float) -> list[float]:
    """Positions des textes de cotes : dans l'ordre, au moins `pas` l'une de l'autre."""
    sortie: list[float] = []
    for v in valeurs:
        sortie.append(max(v, sortie[-1] + pas) if sortie else v)
    return sortie


def _langue(langue: str | None) -> str:
    from tableau.constats import LANGUE

    return (langue or LANGUE.get() or "fr")[:2]


def plan_svg(u: Usinages, piece: str, langue: str | None = None) -> str:
    """Plan de perçage d'une pièce (SVG en mm) : contour, usinages numérotés, cotes ordonnées depuis l'origine."""
    pc = u.piece(piece)
    w, h = pc.largeur, pc.hauteur
    fs = min(max(max(w, h) / 75, 3.0), 14.0)
    ml, mb, mt, mr = 8 * fs, 8 * fs, 4.5 * fs, 3 * fs
    largeur, hauteur = ml + w + mr, mt + h + mb
    trait = fs / 12

    def X(v: float) -> float:
        return round(ml + v, 3)

    def Y(v: float) -> float:
        return round(mt + h - v, 3)

    def texte(x, y, contenu, taille=fs, ancre="start", couleur="#000", rotation=None) -> str:
        rot = f' transform="rotate({rotation} {x:g} {y:g})"' if rotation is not None else ""
        return (f'<text x="{x:g}" y="{y:g}" font-size="{taille:g}" text-anchor="{ancre}" fill="{couleur}"'
                f' font-family="Arial, Helvetica, sans-serif"{rot}>{escape(str(contenu))}</text>')

    lieu = u.page.lieu.texte if u.page.lieu else ""
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {largeur:g} {hauteur:g}" width="{largeur:g}mm" '
           f'height="{hauteur:g}mm" data-piece="{escape(pc.code)}" data-usinages="{len(pc.usinages)}">',
           f'<rect x="0" y="0" width="{largeur:g}" height="{hauteur:g}" fill="#fff"/>',
           texte(ml, mt - 2.2 * fs, f"{lieu} {pc.nom().texte(langue)} · {w:g} × {h:g} mm".strip(), 1.3 * fs),
           texte(ml, mt - 0.8 * fs, LEGENDE.get(_langue(langue), LEGENDE["fr"]).format(n=len(pc.usinages)), 0.8 * fs, couleur="#555"),
           f'<rect x="{X(0)}" y="{Y(h)}" width="{w:g}" height="{h:g}" fill="#f4f4f0" stroke="#000" stroke-width="{2 * trait:g}"/>']
    # Zones interdites au perçage : rectangles hachurés, nommés (sous les usinages).
    if pc.zones:
        out.append(f'<defs><pattern id="hachure-zone" width="{fs:g}" height="{fs:g}" patternUnits="userSpaceOnUse" '
                   f'patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="{fs:g}" stroke="{COULEUR_ZONE}" '
                   f'stroke-width="{trait:g}"/></pattern></defs>')
    for z in pc.zones:
        out.append(f'<rect class="zone-interdite" x="{X(z.x0):g}" y="{Y(z.y1):g}" width="{z.x1 - z.x0:g}" '
                   f'height="{z.y1 - z.y0:g}" fill="url(#hachure-zone)" fill-opacity="0.6" stroke="{COULEUR_ZONE}" '
                   f'stroke-width="{trait:g}" stroke-dasharray="{fs / 2:g} {fs / 4:g}" data-source="{escape(z.source)}"/>')
        out.append(texte(X(z.x0) + 0.3 * fs, Y(z.y1) + 1.0 * fs, z.nom or z.source, 0.75 * fs, couleur=COULEUR_ZONE))
    # Repères des usinages : contour, croix d'axes, numéro.
    for x in pc.usinages:
        c = COULEURS_SVG[x.type]
        cx, cy = X(x.x), Y(x.y)
        dx, dy = x.demi
        if x.points:
            d = "M" + "L".join(f"{X(px):g} {Y(py):g}" for px, py in x.points) + "Z"
            out.append(f'<path d="{d}" fill="#fff" stroke="{c}" stroke-width="{1.5 * trait:g}" '
                       f'data-numero="{x.numero}" data-type="{x.type}"/>')
        elif x.rond:
            out.append(f'<circle cx="{cx:g}" cy="{cy:g}" r="{dx:g}" fill="#fff" stroke="{c}" stroke-width="{1.5 * trait:g}" '
                       f'data-numero="{x.numero}" data-type="{x.type}"/>')
            if x.type == "taraudage":  # filetage : cercle intérieur interrompu
                out.append(f'<circle cx="{cx:g}" cy="{cy:g}" r="{0.82 * dx:g}" fill="none" stroke="{c}" '
                           f'stroke-width="{trait:g}" stroke-dasharray="{dx:g} {0.4 * dx:g}"/>')
        else:
            rx = f' rx="{x.rayon:g}"' if x.rayon else ""
            out.append(f'<rect x="{cx - dx:g}" y="{cy - dy:g}" width="{2 * dx:g}" height="{2 * dy:g}"{rx} fill="#fff" '
                       f'stroke="{c}" stroke-width="{1.5 * trait:g}" data-numero="{x.numero}" data-type="{x.type}"/>')
        k = max(dx, dy) + 0.3 * fs
        out.append(f'<path d="M{cx - k:g} {cy:g}H{cx + k:g}M{cx:g} {cy - k:g}V{cy + k:g}" stroke="{c}" '
                   f'stroke-width="{trait:g}" stroke-dasharray="{fs / 2:g} {fs / 5:g}"/>')
        out.append(texte(cx + dx + 0.25 * fs, cy - dy - 0.2 * fs, x.numero, 0.85 * fs, couleur=c))
    # Cotes ordonnées depuis l'origine : x le long du bas, y le long de la gauche (valeurs uniques, au dixième).
    # Contour libre : coté par ses sommets (ce que la découpe demande), pas par le centre de sa boîte.
    xs = sorted({0.0, float(w), *(round(v, 1) for x in pc.usinages for v in ([p[0] for p in x.points] if x.points else [x.x]))})
    ys = sorted({0.0, float(h), *(round(v, 1) for x in pc.usinages for v in ([p[1] for p in x.points] if x.points else [x.y]))})
    base_x, base_y = Y(0) + 1.2 * fs, X(0) - 1.2 * fs
    for v, t in zip(xs, _etaler([X(v) for v in xs], 1.15 * fs), strict=True):
        out.append(f'<path d="M{X(v):g} {Y(0) + 0.3 * fs:g}V{base_x:g}L{t:g} {base_x + 0.8 * fs:g}V{base_x + 1.1 * fs:g}" '
                   f'fill="none" stroke="#00488c" stroke-width="{trait:g}"/>')
        out.append(texte(t + 0.35 * fs, base_x + 1.3 * fs, f"{v:g}", 0.9 * fs, "end", "#00488c", -90))
    for v, t in zip(ys, _etaler([-Y(v) for v in ys], 1.15 * fs), strict=True):
        t = -t
        out.append(f'<path d="M{X(0) - 0.3 * fs:g} {Y(v):g}H{base_y:g}L{base_y - 0.8 * fs:g} {t:g}H{base_y - 1.1 * fs:g}" '
                   f'fill="none" stroke="#00488c" stroke-width="{trait:g}"/>')
        out.append(texte(base_y - 1.3 * fs, t + 0.32 * fs, f"{v:g}", 0.9 * fs, "end", "#00488c"))
    # Origine : coin bas gauche.
    out.append(f'<circle cx="{X(0):g}" cy="{Y(0):g}" r="{0.45 * fs:g}" fill="#00488c"/>')
    out.append("</svg>")
    return "".join(out)


def gabarit_pdf(u: Usinages, piece: str | None = None, langue: str | None = None) -> tuple[bytes, int]:
    """Gabarit de perçage en PDF à l'échelle 1:1 (« Bohrbild exportieren » d'EPLAN, sortie PDF) : une page par pièce
    (ou la seule `piece`), à la taille du plan de perçage (pièce, marges et cotes, en mm), à imprimer sans mise à
    l'échelle (« taille réelle ») et à poser sur la tôle. Rend (PDF, nombre de pages). Extra `pdf` (cairosvg,
    pypdf)."""
    from tableau.db.depot import ErreurDepot
    from tableau.exports.pdf import _outils

    pieces = [u.piece(piece)] if piece else u.pieces
    if not pieces:
        raise ErreurDepot(msg("refus.usinage.aucune_piece"))
    cairosvg, pypdf = _outils()
    sortie = pypdf.PdfWriter()
    for pc in pieces:
        pdf = cairosvg.svg2pdf(bytestring=plan_svg(u, pc.code, langue).encode("utf-8"))
        for p in pypdf.PdfReader(io.BytesIO(pdf)).pages:
            sortie.add_page(p)
    lieu = u.page.lieu.texte if u.page.lieu else ""
    sortie.add_metadata({"/Title": f"{u.page.projet.code}{lieu} – " + ", ".join(pc.code for pc in pieces),
                         "/Creator": "tableau"})
    tampon = io.BytesIO()
    sortie.write(tampon)
    return tampon.getvalue(), len(pieces)


__all__ = ["COLONNES_CSV", "exporter_csv", "exporter_dxf", "exporter_zip", "gabarit_pdf", "nom_fichier", "piece_en_dxf",
           "plan_svg"]
