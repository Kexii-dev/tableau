"""Presse-papiers de l'éditeur, comme Couper, Copier, Coller et Dupliquer d'EPLAN.

Copier une sélection d'objets de page en fait un **extrait** : une macro de fenêtre tirée de la page (`creer_macro`,
avec l'affectation des objets choisis) et ce qu'il faut pour la recoller (profil, projet, page, type de page,
appareils d'origine). L'extrait est du JSON : l'éditeur le garde (presse-papiers interne, et presse-papiers du
système en texte), on le colle sur une autre page, dans un autre projet du même profil.

Coller pose l'extrait **comme une macro** (`inserer_macro` sur la macro lue, sans lien d'insertion) : au point du
pointeur (le coin haut gauche de la sélection y vient), appareils repris avec leurs articles, fonctions et points, un
repère déjà pris dans la structure de la page **renuméroté** comme à l'insertion d'une macro (`proposer_identifiant` ;
le rapport dit `-K1 → -K3`), ou selon le **mode d'insertion** choisi (fenêtre « Einfügemodus » d'EPLAN : ne pas
modifier, numéroter, numéroter avec marque « ? » ; `coller`). Ce qui relie les objets entre eux est gardé : symboles de liaison, lignes de liaison,
points de définition, traits de câble et affectations des conducteurs dont les deux bouts sont dans la sélection ;
une boîte noire emporte ses points, ses textes et ses graphiques. Les appareils d'un extrait **coupé** dans le même
projet sont repris tels quels (`appareils: "existants"`) : on déplace le symbole, le repère ne change pas.

Points de boîte noire seuls, bords de macro et accessoires d'implantation ne passent pas par le presse-papiers (une
macro ne les porte pas) : ils sont comptés dans `ignores`.
"""

from __future__ import annotations

import uuid
from collections.abc import Collection, Mapping
from typing import Any

from sqlalchemy import inspect
from sqlalchemy.orm import Session

from tableau.constats import msg
from tableau.db.depot import ErreurDepot
from tableau.db.depot_macros import RapportMacro, creer_macro, inserer_macro
from tableau.db.projets import Appareil
from tableau.db.schemas import Page
from tableau.schemas.geometrie import aligner

FORMAT = "tableau/presse-papiers"
VERSION = 1
COPIABLES = ("placements", "boites_noires", "liaisons", "lignes_liaison", "interruptions", "definitions", "coupures",
             "definitions_liaison", "objets", "definitions_cable", "blindages", "objets_implantation", "placements_implantation",
             "objets_topologie")
"""Collections de la page que le presse-papiers emporte (celles d'une macro de fenêtre)."""
AUTRES = ("bords_macro", "accessoires_implantation")
CONTENUS = ("placements", "boites_noires", "liaisons", "lignes_liaison", "interruptions", "potentiels", "definitions_liaison", "coupures",
            "objets", "traits_cable", "blindages", "objets_implantation", "appareils_implantation", "objets_topologie")
"""Listes d'une variante de macro : les objets de l'extrait."""


def _points(o) -> list[tuple[float, float]]:
    """Points d'un objet de page : ancrage, autres bouts, coin opposé."""
    pts = []
    if hasattr(o, "sommets"):
        pts += list(o.sommets)
    for cx, cy in (("x", "y"), ("x1", "y1"), ("x2", "y2")):
        vx, vy = getattr(o, cx, None), getattr(o, cy, None)
        if vx is not None and vy is not None:
            pts.append((float(vx), float(vy)))
    if getattr(o, "largeur", None) is not None and getattr(o, "hauteur", None) is not None and getattr(o, "x", None) is not None:
        pts.append((float(o.x) + float(o.largeur), float(o.y) + float(o.hauteur)))
    return pts


def objets_choisis(page: Page, ids: Collection[uuid.UUID]) -> tuple[list[Any], list[Any]]:
    """(objets copiables, autres objets) de la page parmi `ids`."""
    voulus = set(ids)
    copiables = [o for nom in COPIABLES for o in getattr(page, nom) if o.id in voulus
                 and not (nom == "objets" and o.boite_id is not None) and not (nom == "definitions_liaison" and o.automatique)]
    vus = {o.id for o in copiables}
    autres = [o for nom in (*COPIABLES, *AUTRES) for o in getattr(page, nom) if o.id in voulus and o.id not in vus]
    from tableau.db.schemas import PointAppareil

    autres += [pa for b in page.boites_noires for pa in b.points if pa.id in voulus and isinstance(pa, PointAppareil)]
    return copiables, autres


def _nombre(macro: Mapping[str, Any]) -> int:
    return sum(len(v.get(c) or []) for v in macro.get("variantes") or [] for c in CONTENUS)


def extraire(session: Session, page: Page, ids: Collection[uuid.UUID]) -> dict[str, Any]:
    """Extrait des objets `ids` de la page (Copier) : JSON à recoller (`coller`)."""
    copiables, autres = objets_choisis(page, ids)
    if not copiables:
        raise ErreurDepot(msg("presse_papiers.rien"))
    points = [pt for o in copiables for pt in _points(o)]
    x1, y1 = min(p[0] for p in points), min(p[1] for p in points)
    x2, y2 = max(p[0] for p in points), max(p[1] for p in points)
    macro = creer_macro(session, page, code="presse-papiers", zone=(x1, y1, max(x2, x1 + 1), max(y2, y1 + 1)), insertion=(x1, y1), type_="fenetre",
                        objets={o.id for o in copiables}, description={page.projet.langue: "presse-papiers"})
    v = macro["variantes"][0]
    v.pop("cadre", None)  # pas de bord de macro à recoller
    if not any(v.get(c) for c in CONTENUS if c != "objets"):
        v.pop("representation", None)  # textes et dessin libre seuls : sur toute page
    from tableau.db.depot_boites_noires import identifiant_propre

    origine: dict[str, str] = {}
    for o in copiables:
        f = getattr(o, "fonction", None)
        if f is not None:
            origine.setdefault(f.appareil.identifiant, str(f.appareil.id))
            origine.setdefault(identifiant_propre(f.appareil), str(f.appareil.id))
    noms = {a["identifiant"] for a in macro.get("appareils") or []}
    _fonctions_seules(macro, copiables)
    return {"format": FORMAT, "version": VERSION, "profil": page.projet.profil.code, "projet": str(page.projet_id),
            "page": str(page.id), "type_page": page.type, "macro": macro,
            "appareils": {k: x for k, x in origine.items() if k in noms}, "objets": _nombre(macro),
            "ignores": len(autres), "x": aligner(x1), "y": aligner(y1), "largeur": round(x2 - x1, 4),
            "hauteur": round(y2 - y1, 4)}


def _fonctions_seules(macro: dict[str, Any], copiables: list[Any]) -> None:
    """Appareil dont la sélection ne représente pas la fonction principale (un contact copié sans sa bobine) : il est
    recollé avec les seules fonctions copiées, la première principale, sans article (l'article est porté par la
    fonction principale, comme dans EPLAN, et n'est pas compté une seconde fois)."""
    from tableau.db.depot_boites_noires import fonction_de

    representees: dict[Appareil, list] = {}
    for o in copiables:
        f = getattr(o, "fonction", None)
        if f is not None and not getattr(o, "boite_id", None):
            liste = representees.setdefault(f.appareil, [])
            if f not in liste:
                liste.append(f)
    par_nom = {}
    for ap, fonctions in representees.items():
        par_nom.setdefault(ap.identifiant, (ap, fonctions))
    for a in macro.get("appareils") or []:
        if not a.get("article") or a.get("bornes") or a["identifiant"] not in par_nom:
            continue
        ap, fonctions = par_nom[a["identifiant"]]
        principale = fonction_de(ap) if ap.principales else None
        if principale is None or principale in fonctions or any(f.definition is None for f in fonctions):
            continue
        vues = {(x.get("nom"), x.get("designation")) for x in a.get("fonctions") or []}
        ajoutees = [{"definition": f.definition.code, "nom": f.nom, "designation": f.designation,
                     "marquages": {pt.point_logique: pt.marquage for pt in f.points
                                   if pt.point_logique and pt.marquage and pt.marquage != pt.point_logique}}
                    for f in fonctions if (f.nom, f.designation) not in vues]
        toutes = [*ajoutees, *(a.get("fonctions") or [])]
        for i, x in enumerate(toutes):
            x["principale"] = i == 0
        a.update(article=None, articles=[], definition=None, fonctions=toutes)


def _lire(extrait: Any):
    from tableau.bibliotheque.schema import Macro

    if not isinstance(extrait, Mapping) or extrait.get("format") != FORMAT or not isinstance(extrait.get("macro"), Mapping):
        raise ErreurDepot(msg("presse_papiers.illisible"))
    if extrait.get("version") != VERSION:
        raise ErreurDepot(msg("presse_papiers.version", version=str(extrait.get("version"))))
    try:
        return Macro.model_validate(extrait["macro"])
    except ValueError:
        raise ErreurDepot(msg("presse_papiers.illisible")) from None


MODES = ("nouveaux", "existants", "inchanges", "numeroter", "marquer")
"""Valeurs de `appareils` de `coller` : les trois derniers sont ceux de la fenêtre « Einfügemodus » d'EPLAN."""


def coller(session: Session, page: Page, extrait: Mapping[str, Any], x: float, y: float,
           appareils: str = "nouveaux", types: Collection[str] | None = None, prefixe: bool = False) -> RapportMacro:
    """Pose l'extrait sur la page, son coin haut gauche en (x, y) (mm réels sur une implantation). `appareils` (mode
    d'insertion, comme la fenêtre « Einfügemodus » d'EPLAN) :

    - `nouveaux` (défaut) : appareils créés, renumérotés si leur repère est pris ;
    - `existants` : coller ce qui a été coupé dans le même projet : les appareils d'origine encore là sont repris ;
    - `inchanges` (« Nicht verändern ») : le repère reste ; sans repère de structure propre, l'appareil prend la
      structure de la page. Un appareil d'origine du même projet au même repère complet est repris (même repère =
      même appareil, comme EPLAN : une seconde représentation principale est signalée), sinon un appareil est créé
      au même repère (le doublon est signalé) ;
    - `numeroter` (« Nummerieren ») : chaque appareil reçoit le premier compteur libre de sa lettre (`-F1` → `-F23`) ;
    - `marquer` (« Nummerieren mit Merker "?" ») : de même, marqué « ? » (`-F1` → `-?F23`).

    `types` (« Nummerierungsformat ») : catégories numérotées (`appareils`, `borniers`, `fiches`, `cables` ; défaut :
    toutes) ; `prefixe` (« Bevorzugt Vorziffern nummerieren ») : le jeton devant la lettre avance plutôt que le
    compteur (`Numerotation`)."""
    from tableau.db.depot_macros import TYPES_NUMEROTES, Numerotation, _fusion, _texte

    if appareils not in MODES:
        raise ErreurDepot(msg("presse_papiers.mode", mode=appareils, liste=", ".join(MODES)))
    numerotation = Numerotation({"inchanges": "inchanges", "numeroter": "numeroter", "marquer": "marquer"}.get(appareils, "si_pris"),
                                frozenset(TYPES_NUMEROTES if types is None else types), bool(prefixe))
    macro = _lire(extrait)
    if extrait.get("profil") != page.projet.profil.code:
        raise ErreurDepot(msg("presse_papiers.profil", source=str(extrait.get("profil")), cible=page.projet.profil.code))
    source = extrait.get("type_page")
    representation = macro.variantes[0].representation if macro.variantes else None
    if (source == "implantation") != (page.type == "implantation") or (representation and representation != page.type):
        raise ErreurDepot(msg("presse_papiers.type_page", source=str(source), cible=page.type))
    existants: dict[str, Appareil] = {}
    if appareils in ("existants", "inchanges") and extrait.get("projet") == str(page.projet_id):
        from tableau.db.projets import structure_de, texte_structure

        base = {k: r.code for k, r in structure_de(page).items()}
        cibles = {a.identifiant: _texte({k: v for k, v in _fusion(base, a.structure).items() if k != "&"}) + a.identifiant
                  for a in macro.appareils}
        for ident, aid in (extrait.get("appareils") or {}).items():
            try:
                ap = session.get(Appareil, uuid.UUID(str(aid)))
            except ValueError:
                ap = None
            if ap is None or ap.projet_id != page.projet_id or inspect(ap).deleted:
                continue
            if appareils == "existants" or texte_structure(ap) + ap.identifiant == cibles.get(ident):
                existants[ident] = ap
    if appareils == "nouveaux":
        macro = _bornes_a_la_suite(session, page, macro, existants)
    return inserer_macro(session, page, macro.code, x, y, contenu=macro, existants=existants, numerotation=numerotation)


def _bornes_a_la_suite(session: Session, page: Page, macro, existants: dict[str, Appareil]):
    """Bornes collées dans un projet qui a déjà leur bornier (même repère complet) : ajoutées à ce bornier, à la suite
    de ses bornes (`-X1:4` copiée → `-X1:5`), comme EPLAN, au lieu d'un nouveau bornier `-X2`. Le bornier va dans
    `existants` ; la macro retournée désigne les nouvelles bornes."""
    from tableau.bibliotheque.schema import Macro
    from tableau.db.depot_macros import _fusion, _texte
    from tableau.db.depot_projets import ajouter_bornes
    from tableau.db.projets import structure_de, texte_structure

    base = {k: r.code for k, r in structure_de(page).items()}
    par_repere = {texte_structure(a) + a.identifiant: a for a in page.projet.appareils
                  if any(f.type == "borne" for f in a.fonctions)}
    renommees: dict[str, dict[str, str]] = {}
    for a in macro.appareils:
        if not a.bornes or a.identifiant in existants:
            continue
        bornier = par_repere.get(_texte({k: v for k, v in _fusion(base, a.structure).items() if k != "&"}) + a.identifiant)
        if bornier is None:
            continue
        noms: dict[str, str] = {}
        for bm in a.bornes:
            nouvelles = list(dict.fromkeys(f.designation for f in ajouter_bornes(session, bornier, bm.article, bm.nombre)))
            noms |= {str((bm.debut or 1) + i): n for i, n in enumerate(nouvelles)}
        existants[a.identifiant] = bornier
        renommees[a.identifiant] = noms
    if not renommees:
        return macro
    d = macro.model_dump(mode="json")

    def borne(ref: str) -> str:
        app, sep, des = ref.rpartition(":")
        return f"{app}:{renommees[app].get(des, des)}" if sep and app in renommees else ref

    for v in d.get("variantes") or []:
        for liste in ("placements", "boites_noires", "appareils_implantation"):
            for o in v.get(liste) or []:
                if o.get("appareil") in renommees and o.get("designation") is not None:
                    o["designation"] = renommees[o["appareil"]].get(o["designation"], o["designation"])
        for x in v.get("affectations") or []:
            x["de"], x["vers"] = borne(x["de"]), borne(x["vers"])
    return Macro.model_validate(d)


def supprimer_objets(session: Session, objets: list[Any]) -> int:
    """Supprime les objets de la page (Couper) ; un objet déjà emporté par un autre (point d'une boîte supprimée) est
    passé."""
    from tableau.db.depot_schemas import supprimer

    n = 0
    for o in objets:
        if inspect(o).deleted or inspect(o).was_deleted:
            continue
        supprimer(session, o)
        n += 1
    session.flush()
    return n
