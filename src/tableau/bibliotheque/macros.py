"""Variables des macros : objets de remplacement et jeux de valeurs (Platzhalterobjekt, Wertesätze d'EPLAN).

Un texte de la macro (identifiant, libellé, propriétés, article, clé d'interruption, potentiel,
textes…) peut contenir `{variable}`. La valeur vient, par ordre de priorité, des valeurs saisies à
l'insertion, du jeu de valeurs choisi, puis de la valeur par défaut de la variable.

Une **valeur numérique** peut aussi venir d'une variable (`nombre: "{n}"`, `adresse_depart: "{adresse}"`,
`section: "{section}"`, longueur de câble `proprietes: {longueur: "{longueur}"}`), comme dans EPLAN où
l'objet de remplacement porte aussi les valeurs des propriétés numériques. Une fois les variables
remplacées, la valeur est **convertie** (virgule décimale admise) et **contrôlée** (entier, positif…) :
une valeur qui n'est pas un nombre valable refuse l'insertion. Une propriété d'appareil faite d'une seule
variable devient un nombre quand sa valeur en est un.

La substitution est simple : seul `{nom}` (nom de variable : `a-z`, `0-9`, `_`) est remplacé ; les
autres accolades et crochets restent tels quels (un texte libre peut en contenir).
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from pydantic import ValidationError

from tableau.bibliotheque.schema import AppareilMacro, Macro, VarianteMacro

VARIABLE = re.compile(r"\{([a-z_][a-z0-9_]*)\}")
NOMBRE = re.compile(r"\s*[-+]?(\d+([.,]\d*)?|[.,]\d+)\s*")


class ErreurMacro(ValueError):
    pass


def _textes(v: Any):
    if isinstance(v, str):
        yield v
    elif isinstance(v, dict):
        for x in v.values():
            yield from _textes(x)
    elif isinstance(v, list):
        for x in v:
            yield from _textes(x)


def variables_utilisees(macro: Macro) -> set[str]:
    """Noms de variables cités dans les appareils et les variantes."""
    donnees = [a.model_dump(mode="json") for a in macro.appareils] + [v.model_dump(mode="json") for v in macro.variantes]
    return {m for t in _textes(donnees) for m in VARIABLE.findall(t)}


def substituer(v: Any, valeurs: Mapping[str, str], strict: bool = True) -> Any:
    """Remplace `{nom}` dans toutes les chaînes de `v` (dictionnaires et listes compris, pas leurs clés).
    `strict` : une variable sans valeur est une erreur ; sinon elle reste telle quelle."""
    if isinstance(v, str):
        def remplacer(m: re.Match) -> str:
            if m.group(1) in valeurs:
                return str(valeurs[m.group(1)])
            if strict:
                raise ErreurMacro(f"variable {{{m.group(1)}}} sans valeur")
            return m.group(0)
        return VARIABLE.sub(remplacer, v)
    if isinstance(v, dict):
        return {k: substituer(x, valeurs, strict) for k, x in v.items()}
    if isinstance(v, list):
        return [substituer(x, valeurs, strict) for x in v]
    return v


def valeurs_macro(macro: Macro, jeu: str | None = None, valeurs: Mapping[str, str] | None = None) -> dict[str, str]:
    """Valeurs des variables : défauts, puis jeu de valeurs, puis valeurs saisies."""
    declarees = {v.nom for v in macro.variables}
    resultat = {v.nom: v.defaut for v in macro.variables if v.defaut is not None}
    if jeu is not None:
        try:
            resultat.update(macro.jeu(jeu).valeurs)
        except ValueError as exc:
            raise ErreurMacro(str(exc)) from None
    for k, x in (valeurs or {}).items():
        if k not in declarees:
            raise ErreurMacro(f"variable {k!r} inconnue de la macro {macro.code} ({sorted(declarees)})")
        resultat[k] = x
    return resultat


def resoudre(macro: Macro, variante: str | None = None, jeu: str | None = None,
             valeurs: Mapping[str, str] | None = None, strict: bool = True) -> tuple[list[AppareilMacro], VarianteMacro]:
    """Appareils et variante de la macro, variables remplacées."""
    try:
        v = macro.variante(variante)
    except ValueError as exc:
        raise ErreurMacro(str(exc)) from None
    vals = valeurs_macro(macro, jeu, valeurs)
    manquantes = sorted(n for n in variables_utilisees(macro) if n not in vals)
    if manquantes and strict:
        raise ErreurMacro(f"macro {macro.code} : valeur manquante pour {', '.join('{' + n + '}' for n in manquantes)}")
    appareils = [valider(AppareilMacro, _proprietes_numeriques(a.model_dump(mode="json"), vals, strict), macro.code, a.identifiant)
                 for a in macro.appareils]
    return appareils, valider(VarianteMacro, substituer(v.model_dump(mode="json"), vals, strict), macro.code, f"variante {v.code}")


ROTATIONS = (0, 90, 180, 270)
_DIRECTIONS = ("haut", "droite", "bas", "gauche")
_BRAS = {"angle": ("droite", "bas"), "t": ("gauche", "droite", "bas"), "double": ("gauche", "droite", "bas", "haut")}
"""Bras des symboles de liaison sans rotation (comme `BASE_LIAISON` de l'éditeur)."""


def _r(x: float, y: float, r: int, m: bool = False) -> tuple[float, float]:
    """Point retourné (miroir : axe vertical passant par l'origine, le point d'insertion) puis tourné de `r` degrés
    autour de l'origine, dans le sens du SVG (comme `geometrie.transformer`)."""
    if m:
        x = -x
    x, y = {0: (x, y), 90: (-y, x), 180: (-x, -y), 270: (y, -x)}[r]
    return round(x + 0.0, 4), round(y + 0.0, 4)


def _dir(d: str, r: int, m: bool = False) -> str:
    if m and d in ("gauche", "droite"):
        d = "droite" if d == "gauche" else "gauche"
    return _DIRECTIONS[(_DIRECTIONS.index(d) + r // 90) % 4]


def _boite(x: float, y: float, w: float, h: float, r: int, m: bool = False) -> tuple[float, float, float, float]:
    """Rectangle (coin haut gauche, largeur, hauteur) transformé : nouveau coin haut gauche et dimensions."""
    (ax, ay), (bx, by) = _r(x, y, r, m), _r(x + w, y + h, r, m)
    return min(ax, bx), min(ay, by), abs(bx - ax), abs(by - ay)


def _objet(o: dict[str, Any], r: int, m: bool, ox: float = 0.0, oy: float = 0.0) -> None:
    """Objet graphique de la macro transformé ; `ox`, `oy` : origine de ses coordonnées (coin d'une boîte noire)."""
    x, y = o["x"] + ox, o["y"] + oy
    if o.get("largeur") is not None and o.get("type") in ("cadre", "structure", "rectangle", "cercle", "ellipse"):
        w = o["largeur"]
        h = o.get("hauteur") if o.get("hauteur") is not None else w
        nx, ny, nw, nh = _boite(x, y, w, h, r, m)
        o["largeur"], o["hauteur"] = nw, (nh if o.get("hauteur") is not None else None)
    else:
        nx, ny = _r(x, y, r, m)
    if o.get("x2") is not None:
        o["x2"], o["y2"] = _r(o["x2"] + ox, o["y2"] + oy, r, m)
    if o.get("points"):
        o["points"] = [list(_r(px + ox, py + oy, r, m)) for px, py in o["points"]]
    if o.get("ilots"):
        o["ilots"] = [[list(_r(px + ox, py + oy, r, m)) for px, py in c] for c in o["ilots"]]
    o["x"], o["y"] = nx, ny
    if m and o.get("type") in ("texte", "note", "special"):  # texte retourné : son alignement s'inverse (EPLAN), il reste lisible
        o["alignement"] = {None: "droite", "gauche": "droite", "droite": None}.get(o.get("alignement"), o.get("alignement"))


def _orientation(rotation: int, miroir: bool, r: int, m: bool) -> tuple[int, bool]:
    """Orientation d'un symbole (tourné de `rotation` après son miroir) dans la macro retournée (`m`) puis tournée de
    `r` : R(r)·M^m·R(rotation)·M^miroir = R(r ± rotation)·M^(m xor miroir)."""
    return (r + (-rotation if m else rotation)) % 360, bool(m) != bool(miroir)


def _liaison(li: dict[str, Any], r: int, m: bool) -> None:
    """Symbole de liaison transformé. Il ne se retourne pas en miroir (variantes A à D seulement) : on prend la
    rotation qui donne les mêmes bras que le symbole retourné. L'ordre de câblage choisi (`cibles`, dans les
    directions du symbole sans rotation) suit ses bras."""
    bras, rot = _BRAS[li["type"]], int(li.get("rotation") or 0)
    if not m:
        nouvelle = (rot + r) % 360
    else:
        voulus = {_dir(_dir(b, rot), r, m) for b in bras}
        candidates = [x for x in ROTATIONS if {_dir(b, x) for b in bras} == voulus]
        prefere = (r - rot) % 360  # comme un symbole : la rotation retournée
        nouvelle = prefere if prefere in candidates else candidates[0]
    if li.get("cibles"):
        reelles = [_dir(_dir(c.strip(), rot), r, m) for c in li["cibles"].split(",") if c.strip()]
        li["cibles"] = ",".join(_DIRECTIONS[(_DIRECTIONS.index(d) - nouvelle // 90) % 4] for d in reelles)
    li["rotation"] = nouvelle


def transformer_variante(v: VarianteMacro, rotation: int = 0, miroir: bool = False) -> VarianteMacro:
    """La variante de macro **retournée** (miroir autour de l'axe vertical passant par le point d'insertion) puis
    **tournée** entière autour de son point d'insertion (par pas de 90°, dans le sens du SVG), comme une macro tournée
    ou retournée à l'insertion dans EPLAN quand la variante voulue n'existe pas (« transformée sur la base des
    symboles ») : positions, orientation des symboles et des symboles de liaison, côtés des boîtes noires et de leurs
    points, sens des interruptions et des blindages, coudes et sommets, bord de macro.

    Une macro de page ne se tourne ni ne se retourne (ses pages gardent leur orientation). Le contenu d'implantation
    n'est pas transformé ici : les dimensions de ses appareils viennent des articles, il est tourné une fois posé
    (`depot_macros`) ; il ne se retourne pas (un appareil placé ne se retourne pas)."""
    r = int(rotation or 0) % 360
    m = bool(miroir)
    if r not in ROTATIONS:
        raise ErreurMacro(f"rotation d'une macro : {', '.join(map(str, ROTATIONS))} (degrés)")
    if r == 0 and not m:
        return v
    if v.pages:
        raise ErreurMacro("une macro de page ne se tourne ni ne se retourne (ses pages gardent leur orientation)")
    if m and (v.objets_implantation or v.appareils_implantation):
        raise ErreurMacro("une macro d'implantation ne se retourne pas (un appareil placé ne se retourne pas) : la tourner")
    d = v.model_dump(mode="json")
    for p in d["placements"]:
        p["x"], p["y"] = _r(p["x"], p["y"], r, m)
        p["rotation"], p["miroir"] = _orientation(p["rotation"], p["miroir"], r, m)
    for b in d["boites_noires"]:
        x0, y0, w, h = b["x"], b["y"], b.get("largeur"), b.get("hauteur")
        if w is None or h is None:
            raise ErreurMacro(f"boîte noire de {b['appareil']} sans largeur ou hauteur : la macro ne se tourne ni ne se retourne")
        b["x"], b["y"], b["largeur"], b["hauteur"] = _boite(x0, y0, w, h, r, m)
        b["cote"] = _dir(b["cote"], r, m)
        for pt in b.get("points") or []:
            px, py = {"haut": (pt["position"], 0), "bas": (pt["position"], h), "gauche": (0, pt["position"]),
                      "droite": (w, pt["position"])}[pt["cote"]]
            ax, ay = _r(x0 + px, y0 + py, r, m)
            pt["cote"] = _dir(pt["cote"], r, m)
            pt["position"] = round(ax - b["x"] if pt["cote"] in ("haut", "bas") else ay - b["y"], 4)
        for o in b.get("objets") or []:
            _objet(o, r, m, x0, y0)
            o["x"], o["y"] = round(o["x"] - b["x"], 4), round(o["y"] - b["y"], 4)
            if o.get("x2") is not None:
                o["x2"], o["y2"] = round(o["x2"] - b["x"], 4), round(o["y2"] - b["y"], 4)
            if o.get("points"):
                o["points"] = [[round(px - b["x"], 4), round(py - b["y"], 4)] for px, py in o["points"]]
    for li in d["liaisons"]:
        li["x"], li["y"] = _r(li["x"], li["y"], r, m)
        _liaison(li, r, m)
    for li in d["lignes_liaison"]:
        li["x1"], li["y1"] = _r(li["x1"], li["y1"], r, m)
        li["x2"], li["y2"] = _r(li["x2"], li["y2"], r, m)
        if li.get("points"):
            li["points"] = [list(_r(px, py, r, m)) for px, py in li["points"]]
    for i in d["interruptions"]:
        i["x"], i["y"] = _r(i["x"], i["y"], r, m)
        i["direction"] = _dir(i["direction"], r, m)
    for x in [*d["potentiels"], *d["definitions_liaison"], *(d.get("coupures") or [])]:
        x["x"], x["y"] = _r(x["x"], x["y"], r, m)
    for o in d["objets"]:
        _objet(o, r, m)
    for o in d.get("objets_topologie") or []:  # réseau de topologie : positions et sommets
        o["x"], o["y"] = _r(o["x"], o["y"], r, m)
        if o.get("points"):
            o["points"] = [list(_r(px, py, r, m)) for px, py in o["points"]]
    for t in [*d["traits_cable"], *d["blindages"]]:
        t["x1"], t["y1"] = _r(t["x1"], t["y1"], r, m)
        t["x2"], t["y2"] = _r(t["x2"], t["y2"], r, m)
        if "direction" in t:
            t["direction"] = _dir(t["direction"], r, m)
    if d.get("cadre"):
        c = d["cadre"]
        c["x"], c["y"], c["largeur"], c["hauteur"] = _boite(c["x"], c["y"], c["largeur"], c["hauteur"], r, m)
    return VarianteMacro.model_validate(d)


def tourner_variante(v: VarianteMacro, rotation: int) -> VarianteMacro:
    """La variante tournée entière autour de son point d'insertion (`transformer_variante` sans miroir)."""
    return transformer_variante(v, rotation)


def transformer_rectangle(x: float, y: float, w: float, h: float, rotation: int, ox: float, oy: float) -> tuple[float, float, float, float]:
    """Rectangle d'implantation (coin haut gauche, mm réels) tourné autour du point (ox, oy) : coin et dimensions."""
    nx, ny, nw, nh = _boite(x - ox, y - oy, w, h, int(rotation or 0) % 360)
    return round(nx + ox, 4), round(ny + oy, 4), round(nw, 4), round(nh, 4)


def transformer_point(x: float, y: float, rotation: int, ox: float, oy: float) -> tuple[float, float]:
    """Point d'implantation tourné autour du point (ox, oy)."""
    nx, ny = _r(x - ox, y - oy, int(rotation or 0) % 360)
    return round(nx + ox, 4), round(ny + oy, 4)


def nombre(texte: str) -> int | float | None:
    """`"12"` → 12, `"2,5"` → 2.5 ; autre chose → None."""
    if not NOMBRE.fullmatch(texte):
        return None
    t = texte.strip().replace(",", ".")
    try:
        return int(t)
    except ValueError:
        return float(t)


def _proprietes_numeriques(donnees: dict[str, Any], valeurs: Mapping[str, str], strict: bool) -> dict[str, Any]:
    """Variables remplacées ; une propriété faite d'une seule variable devient un nombre si sa valeur en est un
    (longueur de câble `{longueur}` → 12.5)."""
    seules = {k for k, x in (donnees.get("proprietes") or {}).items() if isinstance(x, str) and VARIABLE.fullmatch(x.strip())}
    resultat = substituer(donnees, valeurs, strict)
    for k in seules:
        x = resultat["proprietes"][k]
        if isinstance(x, str) and (n := nombre(x)) is not None:
            resultat["proprietes"][k] = n
    return resultat


def _message(e: Mapping[str, Any]) -> str:
    ctx = e.get("ctx") or {}
    return {"int_parsing": "entier attendu", "int_from_float": "entier attendu", "float_parsing": "nombre attendu",
            "greater_than_equal": f"au moins {ctx.get('ge')}", "greater_than": f"plus grand que {ctx.get('gt')}",
            }.get(e["type"], e["msg"])


def valider(modele, donnees: dict[str, Any], code: str, ou: str):
    """Valide l'appareil ou la variante, variables remplacées : une valeur numérique venue d'une variable qui
    n'est pas un nombre valable est refusée avec un message qui dit où."""
    try:
        return modele.model_validate(donnees)
    except ValidationError as exc:
        par_cle: dict[str, str] = {}
        for e in exc.errors():
            branche = [str(x) for x in e["loc"] if str(x).startswith(("constrained-", "function-")) or str(x) in ("int", "float", "str")]
            loc = ".".join(str(x) for x in e["loc"] if str(x) not in branche)
            if branche and not any("int" in b or "float" in b for b in branche):
                continue  # la branche « variable » d'une valeur numérique : le message utile est celui du nombre
            par_cle.setdefault(loc, f"{loc} = {e.get('input')!r} : {_message(e)}")
        messages = list(par_cle.values()) or [str(exc)]
        raise ErreurMacro(f"macro {code} ({ou}) : valeur refusée, {'; '.join(messages)}") from None


__all__ = ["ROTATIONS", "VARIABLE", "ErreurMacro", "nombre", "tourner_variante", "transformer_variante", "transformer_point",
           "transformer_rectangle", "resoudre", "substituer", "valeurs_macro", "valider", "variables_utilisees"]
