"""Instantané figé d'un projet et comparaison de deux instantanés (Révision).

L'instantané est un document JSON : il garde la version exacte du standard et des articles
utilisés. Le diff liste les objets ajoutés, modifiés et supprimés (appareils par repère
complet, pages par nom).

Chaque page garde aussi ses **zones** : la boîte occupée par chacun de ses objets, en millimètres
sur la page (`cle@x0,y0,x1,y1`). Elles ne sont pas comparées champ à champ — elles servent à
**localiser** les modifications, c'est-à-dire à dessiner les nuages de révision
(`tableau.db.nuages`), comme les Revisionswolken d'EPLAN.

Le numéro de format (`FORMAT`) protège les instantanés déjà figés : deux instantanés de formats
différents ne sont comparés que sur les clés qu'ils ont en commun, de sorte qu'une clé ajoutée au
format ne crée pas de faux écart.
"""

from __future__ import annotations

import re
from typing import Any

from sqlalchemy.orm import Session

from tableau.constats import msg
from tableau.db.projets import Appareil, Projet

FORMAT = 6

_VIEWBOX = re.compile(r'viewBox="([-\d.\se]+)"')


def _appareil(a: Appareil, barres: dict[Any, list[str]] | None = None) -> dict[str, Any]:
    d = {
        "repere": a.repere,
        "libelle": a.libelle,
        "proprietes": a.proprietes,
        "fonctions": [
            {"nom": f.nom, "designation": f.designation, "principale": f.est_principale,
             "articles": [{"article": x.article.cle, "version": x.article.version, "quantite": x.quantite} for x in f.articles],
             "points": [p.marquage for p in f.points], "proprietes": f.proprietes,
             # automate (boîte et point de connexion) : absent des instantanés antérieurs, pas de faux écart
             **{k: v for k, v in (("adresse", f.adresse), ("mnemonique", f.mnemonique), ("station", f.station),
                                  ("chassis", f.chassis), ("emplacement", f.emplacement), ("bus", f.bus),
                                  ("adresse_station", f.adresse_station)) if v}}
            for f in a.fonctions
        ],
        "ponts": sorted(f"{p.borne_a.designation}-{p.borne_b.designation}/{p.type}" + (f"/{p.article.cle}" if p.article else "")
                        for p in a.ponts),
    }
    affectations = sorted(f"{f.designation}={f.affectation.texte}" for f in a.fonctions if f.affectation is not None)
    if affectations:  # absent des instantanés antérieurs aux câbles : pas de faux écart
        d["affectations"] = affectations
    if a.cable is not None:  # fiche d'un câble confectionné
        d["cable"] = f"{a.cable.repere}/{a.fiche_cable}"
    if a.fiche_appariee is not None:  # fiche mâle appariée à une fiche femelle (absent avant : pas de faux écart)
        d["fiche_appariee"] = a.fiche_appariee.repere
    if a.imbrique_dans is not None:  # imbriqué dans la boîte noire d'un autre appareil (absent avant : pas de faux écart)
        d["imbrique_dans"] = a.imbrique_dans.repere
    liaisons = sorted(f"{l.port_a.designation}>{l.port_b.repere}" + (f"/{l.cable.repere}" if l.cable is not None else "")
                      for f in a.fonctions for l in f.liaisons_bus_a)
    if liaisons:  # liaisons de bus des ports de la carte (absent avant la topologie de bus : pas de faux écart)
        d["liaisons_bus"] = liaisons
    if barres and barres.get(a.id):  # barres de phase qui tiennent à ses points (absent avant : pas de faux écart)
        d["barres_phase"] = sorted(barres[a.id])
    return d


def _barres_phase(session: Session, projet: Projet) -> dict[Any, list[str]]:
    """Appareil → ses points tenus par une barre de phase (`BP1/1` et l'article de la barre)."""
    from tableau.db.depot_barres import _points_vivants, barres_du_projet

    sortie: dict[Any, list[str]] = {}
    for b in barres_du_projet(session, projet):
        for pt in _points_vivants(session, b):
            sortie.setdefault(pt.fonction.appareil_id, []).append(
                f"{b.designation}/{pt.marquage}" + (f"/{b.article.cle}" if b.article is not None else ""))
    return sortie


def _boite_symbole(geometrie: str) -> tuple[float, float, float, float]:
    m = _VIEWBOX.search(geometrie or "")
    if not m:
        return (0.0, 0.0, 10.0, 10.0)
    x, y, w, h = (float(v) for v in m.group(1).split())
    return x, y, w, h


def _zones(page) -> list[str]:
    """Boîte occupée par chaque objet de la page, en mm sur la page : `cle@x0,y0,x1,y1`.

    La clé nomme l'objet (`placement|=A1+S01-K1|bobine`) : un objet déplacé garde sa clé et change de
    boîte, un objet ajouté ou supprimé n'existe que d'un côté. Les objets d'implantation sont donnés
    dans le repère réel : l'échelle et l'origine du cadre les ramènent sur la page."""
    from tableau.db.depot_implantation import echelle
    from tableau.db.depot_schemas import cadre
    from tableau.schemas.geometrie import transformer, variante

    c = cadre(page)
    e = echelle(page)
    vus: dict[str, int] = {}
    zones: list[str] = []

    def poser(cle: str, x0: float, y0: float, x1: float, y1: float, reel: bool = False) -> None:
        if reel:  # implantation : coordonnées réelles → page
            x0, x1 = c.x0 + x0 / e, c.x0 + x1 / e
            y0, y1 = c.y0 + y0 / e, c.y0 + y1 / e
        vus[cle] = vus.get(cle, 0) + 1
        if vus[cle] > 1:
            cle = f"{cle}#{vus[cle]}"
        zones.append(f"{cle}@{min(x0, x1):g},{min(y0, y1):g},{max(x0, x1):g},{max(y0, y1):g}")

    for s in page.placements:
        dessin = s.symbole.dessin(variante(s.rotation, s.miroir))  # dessin propre à la variante : déjà orienté
        bx, by, bw, bh = _boite_symbole(dessin or s.symbole.geometrie)
        coins = [(s.x + x, s.y + y) if dessin else transformer(x, y, s.x, s.y, s.rotation, s.miroir)
                 for x, y in ((bx, by), (bx + bw, by), (bx, by + bh), (bx + bw, by + bh))]
        poser(f"placement|{s.fonction.appareil.repere}|{s.fonction.nom}",
              min(x for x, _ in coins), min(y for _, y in coins), max(x for x, _ in coins), max(y for _, y in coins))
    for b in page.boites_noires:
        poser(f"boite_noire|{b.fonction.appareil.repere}|{b.fonction.nom}", b.x, b.y, b.x + b.largeur, b.y + b.hauteur)
    for d in page.definitions_cable:
        poser(f"definition_cable|{d.fonction.appareil.repere}", d.x1, d.y1, d.x2, d.y2)
    for b in page.blindages:
        poser(f"blindage|{b.fonction.repere}", min(b.x1, b.x2), min(b.y1, b.y2) - 2, max(b.x1, b.x2), max(b.y1, b.y2) + 2)
    for s in page.liaisons:
        poser(f"liaison|{s.type}|{s.x:g},{s.y:g}", s.x - 2, s.y - 2, s.x + 2, s.y + 2)
    for li in page.lignes_liaison:
        xs, ys = [x for x, _ in li.sommets], [y for _, y in li.sommets]
        poser(f"ligne_liaison|{li.x1:g},{li.y1:g}/{li.x2:g},{li.y2:g}", min(xs), min(ys), max(xs), max(ys))
    for i in page.interruptions:
        poser(f"interruption|{i.cle}", i.x - 5, i.y - 4, i.x + 5, i.y + 4)
    for d in page.definitions:
        poser(f"definition|{d.x:g},{d.y:g}", d.x - 2, d.y - 4, d.x + 12, d.y + 2)
    for k in page.coupures:  # point de coupure : non imprimé, mais il change les connexions
        poser(f"coupure|{k.x:g},{k.y:g}", k.x - 2, k.y - 2, k.x + 2, k.y + 2)
    for d in page.definitions_liaison:
        poser(f"definition_liaison|{d.x:g},{d.y:g}", d.x - 2, d.y - 4, d.x + 12, d.y + 2)
    for o in page.objets:
        x1, y1 = o.x, o.y
        x2 = o.x + (o.largeur or 0) if o.largeur is not None else (o.x2 if o.x2 is not None else o.x + 20)
        y2 = o.y + (o.hauteur or o.largeur or 0) if o.largeur is not None else (o.y2 if o.y2 is not None else o.y + 4)
        for px, py in (o.points or []):
            x1, y1, x2, y2 = min(x1, px), min(y1, py), max(x2, px), max(y2, py)
        if o.type in ("texte", "note", "special"):  # la position est la ligne de base du texte
            y1 -= 4
        poser(f"objet|{o.type}|{o.x:g},{o.y:g}", x1, y1, x2, y2)
    for o in page.objets_implantation:
        poser(f"objet_implantation|{o.designation}", o.x, o.y, o.x + o.largeur, o.y + o.hauteur, reel=True)
    for q in page.placements_implantation:
        poser(f"implantation|{q.fonction.repere}" + (f"|{q.rang_article}" if q.rang_article else ""),
              q.x, q.y, q.x + q.largeur, q.y + q.hauteur, reel=True)
    for a in page.accessoires_implantation:
        poser(f"accessoire_implantation|{a.designation}", a.x, a.y, a.x + a.largeur, a.y + a.hauteur, reel=True)
    for o in page.objets_topologie:  # réseau de topologie, en mm sur la page
        xs, ys = [x for x, _ in o.sommets], [y for _, y in o.sommets]
        nom = o.designation or (o.appareil.repere if o.appareil is not None else "")
        poser(f"objet_topologie|{nom}", min(xs) - 2, min(ys) - 2, max(xs) + 2, max(ys) + 2)
    return sorted(zones)


def _pages(session: Session, projet: Projet) -> dict[str, Any]:
    from tableau.db.depot_schemas import nom_page, pages

    resultat = {}
    for p in pages(session, projet):
        page = {
            "nom": p.nom,
            "type": p.type,
            "placements": sorted(f"{x.fonction.repere}/{x.fonction.nom}@{x.x:g},{x.y:g}" for x in p.placements),
            "liaisons": sorted(f"{x.type}@{x.x:g},{x.y:g}/{x.rotation}" + (f">{x.cibles}" if x.cibles else "")
                              + (f"#{x.representation}" if x.representation else "") for x in p.liaisons),
            "interruptions": sorted(i.cle for i in p.interruptions),
        }
        if p.boites_noires:  # absent des instantanés antérieurs aux boîtes noires : pas de faux écart
            page["boites_noires"] = sorted(
                f"{b.fonction.repere}/{b.fonction.nom}@{b.x:g},{b.y:g}/{b.largeur:g}x{b.hauteur:g}["
                + " ".join(f"{pa.point.marquage}:{pa.cote}{pa.position:g}" for pa in b.points) + "]"
                + ("/paire" if b.type_representation == "paire" else "")  # renvoi de paire (pas de faux écart sinon)
                + (f"/renvois {b.affichage_renvois}" if b.affichage_renvois else "")
                for b in p.boites_noires)
        if p.echelle:  # absents des instantanés antérieurs à l'implantation : pas de faux écart
            page["echelle"] = p.echelle
        if p.vue:  # vue de porte ou de côté ; absente des instantanés antérieurs : pas de faux écart
            page["vue"] = p.vue
        if p.objets_implantation:
            page["objets_implantation"] = sorted(
                f"{o.designation}/{o.type}@{o.x:g},{o.y:g}/{o.largeur:g}x{o.hauteur:g}" + (f"/{o.article.cle}" if o.article else "")
                + _profondeurs_chemin(o)  # chemin de routage : profondeurs, section utile
                for o in p.objets_implantation)
        if p.placements_implantation:
            page["implantation"] = sorted(
                f"{q.fonction.repere}" + (f"#{q.rang_article + 1}" if q.rang_article else "")  # article supplémentaire
                + f"@{q.x:g},{q.y:g}/{q.largeur:g}x{q.hauteur:g}"
                + (f"/{q.rotation:g}°" if q.rotation else "")  # absente des instantanés antérieurs : pas de faux écart
                + (f"/{q.rail.designation}" if q.rail else "")
                + (f"/ad {q.adaptateur.cle}" if q.adaptateur is not None else "")  # adaptateur de jeu de barres (absent avant)
                + _poles_instantane(q)  # pôles choisis du jeu de barres (absents avant)
                # dégagements propres au placement (absents des instantanés antérieurs : pas de faux écart)
                + ("/dg " + " ".join(f"{float(q.degagements.get(k) or 0):g}" for k in ("haut", "bas", "gauche", "droite"))
                   if q.degagements is not None else "")
                for q in p.placements_implantation)
        if p.accessoires_implantation:
            page["accessoires_implantation"] = sorted(
                f"{a.designation}/{a.type}@{a.x:g},{a.y:g}/{a.largeur:g}x{a.hauteur:g}/{a.rail.designation}"
                + (f"/{a.article.cle}" if a.article else "")
                + (f"<{a.source.designation if a.source_objet else a.source.repere}" if a.source is not None else "")
                for a in p.accessoires_implantation)
        if p.objets_topologie:  # réseau de topologie ; absent des instantanés antérieurs : pas de faux écart
            page["objets_topologie"] = sorted(
                f"{o.type}/{o.designation or (o.appareil.repere if o.appareil is not None else '')}@"
                + (" ".join(f"{px:g},{py:g}" for px, py in o.sommets))
                + (f"/{o.structure.texte}" if o.structure is not None else "")
                + (f"/{o.longueur:g} m" if o.longueur is not None else "")
                + "".join(f"/{k} {v}" for k, v in sorted((o.proprietes or {}).items()) if v not in (None, "", False))
                for o in p.objets_topologie)
        if p.formulaire:  # page de garde ; absente des instantanés antérieurs : pas de faux écart
            page["formulaire"] = p.formulaire
        if p.objets:  # dessin libre
            page["objets"] = sorted(
                f"{o.type}@{o.x:g},{o.y:g}" + (f"/{o.largeur:g}x{o.hauteur:g}" if o.largeur is not None else "")
                + (f"/{o.x2:g},{o.y2:g}" if o.x2 is not None else "")
                + ("/" + " ".join(f"{px:g},{py:g}" for px, py in o.points) if o.points else "")
                + (f"/{o.style}" if o.style else "") + (f"/{o.epaisseur:g}" if o.epaisseur else "")
                # hauteur, angle, remplissage (absents avant : pas de faux écart)
                + (f"/h{o.taille_texte:g}" if o.taille_texte else "") + (f"/a{o.angle:g}" if o.angle else "")
                + ("/rempli" if o.rempli else "")
                + (f"/{o.alignement}" if o.alignement else "")  # alignement (absent avant : pas de faux écart)
                + (f"/fleches {o.fleches}" if o.fleches else "")  # flèches (idem)
                + "".join("/ilot " + " ".join(f"{px:g},{py:g}" for px, py in c) for c in o.ilots or [])  # îlots (idem)
                + (f" {o.contenu}" if o.contenu else "")
                + (f" [{o.filtre}]" if o.filtre else "")  # rapport intégré : son filtre (absent avant : pas de faux écart)
                + (f" <{o.lien}>" if o.lien else "")  # hyperlien (absent avant : pas de faux écart)
                for o in p.objets)
        if any(o.textes for o in p.objets):  # textes libres traduits (absents avant : pas de faux écart)
            page["objets_textes"] = sorted(
                f"{o.type}@{o.x:g},{o.y:g}/" + ";".join(f"{k}={v}" for k, v in sorted(o.textes.items()))
                for o in p.objets if o.textes)
        if p.definitions_cable:
            page["definitions_cable"] = sorted(f"{d.fonction.appareil.repere}@{d.x1:g},{d.y1:g}/{d.x2:g},{d.y2:g}" for d in p.definitions_cable)
        if p.blindages:
            page["blindages"] = sorted(f"{b.fonction.repere}@{b.x1:g},{b.y1:g}/{b.x2:g},{b.y2:g}/{b.raccord or '-'}/{b.direction}"
                                       for b in p.blindages)
        # Clés du format 6 : elles ne sont comparées qu'entre instantanés de même format.
        if p.placements:
            # Ce qu'un symbole placé porte en plus de sa position : symbole (multipolaire ou unifilaire),
            # rotation, miroir, nombre de conducteurs d'une représentation unifilaire, textes posés.
            page["placements_rendu"] = sorted(
                f"{x.fonction.repere}/{x.fonction.nom}/{x.symbole.code}" + (f"/{x.rotation}°" if x.rotation else "")
                + ("/miroir" if x.miroir else "") + (f"/{x.conducteurs}c" if x.conducteurs else "")
                + ("/paire" if x.type_representation == "paire" else "")
                + (f"/renvois {x.affichage_renvois}" if x.affichage_renvois else "")  # absent avant : pas de faux écart
                + ("/" + ";".join(f"{k}={v}" for k, v in sorted(x.textes.items())) if x.textes else "")
                for x in p.placements)
        if p.definitions:  # points de définition de potentiel
            page["definitions"] = sorted(
                f"@{d.x:g},{d.y:g}/" + "/".join(str(v) for v in (d.nom, d.role, d.tension, d.nature, d.couleur, d.section) if v)
                for d in p.definitions)
        if p.lignes_liaison:  # absent des instantanés antérieurs aux lignes de liaison : pas de faux écart
            page["lignes_liaison"] = sorted(f"{li.x1:g},{li.y1:g}/{li.x2:g},{li.y2:g}"
                                            + ("/" + ";".join(f"{x:g},{y:g}" for x, y in li.sommets[1:-1]) if li.points else "")
                                            for li in p.lignes_liaison)
        if p.definitions_liaison:
            page["definitions_liaison"] = sorted(
                f"@{d.x:g},{d.y:g}/" + "/".join(str(v) for v in (d.numero, d.couleur, d.section, d.type_conducteur,
                                                                           d.section_alternative) if v)
                + (f"/paire {d.paire}" if d.paire else "") + ("/externe" if d.externe else "") + ("/auto" if d.automatique else "")
                + ("/inverse" if d.inverse else "")
                + ("/garder_fil" if d.garder_fil else "")
                for d in p.definitions_liaison)
        if p.coupures:  # points de coupure ; absent des instantanés antérieurs : pas de faux écart
            page["coupures"] = sorted(f"{k.x:g},{k.y:g}" for k in p.coupures)
        if p.interruptions:  # la position d'une interruption ne se lit pas dans `interruptions` (clé seule)
            page["interruptions_position"] = sorted(f"{i.cle}@{i.x:g},{i.y:g}/{i.direction}" for i in p.interruptions)
        if p.insertions:  # macros insérées rattachées à la page
            page["insertions"] = sorted(f"{i.code}/{i.variante}/{i.jeu or '-'}@{i.x:g},{i.y:g}" + (f"/{i.rotation}°" if i.rotation else "")
                                        + ("/miroir" if i.miroir else "") + ("/liee" if i.liee_a_id else "") for i in p.insertions)
        if p.cotes:
            page["cotes"] = True
        if p.cartouche:
            page["cartouche"] = p.cartouche
        if p.proprietes:
            page["proprietes"] = p.proprietes
        if p.rapport is not None:
            page["rapport"] = p.rapport.formulaire
        page["zones"] = _zones(p)
        resultat[nom_page(p)] = page
    return resultat


def instantane(session: Session, projet: Projet) -> dict[str, Any]:
    v = projet.version_standard
    barres = _barres_phase(session, projet)
    from tableau.db.depot_fournitures import fournitures_du_projet

    # Clé : l'article, suivi de la structure de rattachement s'il y en a une (un article une fois par structure).
    fournitures = {f"{f.article.cle} {f.structure}".rstrip(): {"quantite": f.quantite, **({"remarque": f.remarque} if f.remarque else {})}
                   for f in fournitures_du_projet(session, projet)}
    return {
        **({"fournitures": fournitures} if fournitures else {}),  # absent sans fourniture : pas de faux écart
        "format": FORMAT,
        "projet": {"code": projet.code, "titre": projet.titre, "langue": projet.langue, "proprietes": projet.proprietes,
                   **({"schema_controle": projet.schema_controle} if projet.schema_controle else {})},
        "standard": {"profil": projet.profil.code, "version": v.numero, "empreinte": v.empreinte},
        "structures": sorted(r.texte for r in projet.structures),
        "appareils": sorted((_appareil(a, barres) for a in projet.appareils), key=lambda x: x["repere"]),
        "pages": _pages(session, projet),
    }


HORS_DIFF = frozenset({"zones"})
"""Clés gardées pour localiser les modifications, jamais listées comme un écart."""


def _differences(avant: dict[str, Any], apres: dict[str, Any], ignorer=HORS_DIFF, communes: bool = False) -> dict[str, list[Any]]:
    """Champs qui diffèrent. `communes` (formats d'instantané différents) : seules les clés présentes
    des deux côtés sont comparées, pour qu'une clé ajoutée au format ne fasse pas un faux écart."""
    cles = (set(avant) & set(apres)) if communes else (set(avant) | set(apres))
    return {k: [avant.get(k), apres.get(k)] for k in sorted(cles - set(ignorer)) if avant.get(k) != apres.get(k)}


def _comparer_collection(diff: dict[str, list[Any]], avant: dict[str, dict], apres: dict[str, dict], prefixe: str,
                         communes: bool = False) -> None:
    for k in sorted(apres.keys() - avant.keys()):
        diff["ajoutes"].append({"objet": f"{prefixe}{k}"})
    for k in sorted(avant.keys() - apres.keys()):
        diff["supprimes"].append({"objet": f"{prefixe}{k}"})
    for k in sorted(avant.keys() & apres.keys()):
        champs = _differences(avant[k], apres[k], communes=communes)
        if champs:
            diff["modifies"].append({"objet": f"{prefixe}{k}", "champs": champs})


def comparer(avant: dict[str, Any] | None, apres: dict[str, Any]) -> dict[str, Any]:
    diff: dict[str, Any] = {"ajoutes": [], "modifies": [], "supprimes": []}
    if avant is None:
        diff["premiere"] = True
        return diff
    communes = avant.get("format") != apres.get("format")
    for cle in ("standard", "projet"):
        champs = _differences(avant[cle], apres[cle], communes=communes)
        if champs:
            diff["modifies"].append({"objet": cle, "champs": champs})
    _comparer_collection(diff, {a["repere"]: a for a in avant["appareils"]}, {a["repere"]: a for a in apres["appareils"]}, "",
                         communes)
    _comparer_collection(diff, avant.get("pages", {}), apres.get("pages", {}), "page ", communes)
    _comparer_collection(diff, avant.get("fournitures", {}), apres.get("fournitures", {}), "fourniture ", communes)
    for cle in ("ajoutes", "supprimes"):
        diff[cle].sort(key=lambda d: d["objet"])
    return diff


NATURES = {"ajoutes": "ajoute", "modifies": "modifie", "supprimes": "supprime"}
_FAMILLES = {"projet": "projet", "standard": "standard"}


def _famille(objet: str) -> str:
    if objet in _FAMILLES:
        return _FAMILLES[objet]
    if objet.startswith("fourniture "):
        return "fourniture"
    return "page" if objet.startswith("page ") else "appareil"


def _texte_valeur(v: Any) -> str:
    if v is None:
        return ""
    if isinstance(v, list):
        return f"{len(v)} élément(s)"
    if isinstance(v, dict):
        return ", ".join(f"{k}={x}" for k, x in sorted(v.items()))
    return str(v)


LONGUEUR_ELEMENT = 70
"""Les éléments d'une liste sont tronqués : un rapport reste lisible."""


def _court(v: Any) -> str:
    """Un élément de liste en clair : un objet nommé (fonction, appareil) se dit par son nom."""
    if isinstance(v, dict):
        nommé = [str(v[k]) for k in ("repere", "nom", "designation") if v.get(k)]
        texte = "/".join(nommé) if nommé else ", ".join(f"{k}={x}" for k, x in sorted(v.items()))
    else:
        texte = str(v)
    return texte if len(texte) <= LONGUEUR_ELEMENT else texte[:LONGUEUR_ELEMENT - 1] + "…"


def _resume_liste(liste: list, maximum: int = 4) -> str:
    """Résumé lisible d'une liste d'éléments, tronquée."""
    if not liste:
        return ""
    return ", ".join(_court(x) for x in liste[:maximum]) + (f" (+{len(liste) - maximum})" if len(liste) > maximum else "")


def lignes_diff(diff: dict[str, Any] | None) -> list[dict[str, Any]]:
    """Lignes lisibles d'une comparaison : une par objet ajouté ou supprimé, une par champ modifié.

    C'est la forme qu'attendent le rapport de comparaison, la ligne de commande et l'API."""
    if not diff or diff.get("premiere"):
        return []
    lignes: list[dict[str, Any]] = []
    for cle in ("ajoutes", "supprimes"):
        for d in diff.get(cle, []):
            lignes.append({"nature": NATURES[cle], "famille": _famille(d["objet"]), "objet": d["objet"],
                           "champ": "", "avant": "", "apres": ""})
    for d in diff.get("modifies", []):
        for champ, (avant, apres) in sorted(d.get("champs", {}).items()):
            if isinstance(avant, list) or isinstance(apres, list):
                # Liste d'objets d'une page ou de fonctions d'un appareil : ce qui sort, ce qui entre.
                a, b = avant or [], apres or []
                texte_a = _resume_liste([x for x in a if x not in b])
                texte_b = _resume_liste([x for x in b if x not in a])
            else:
                texte_a, texte_b = _texte_valeur(avant), _texte_valeur(apres)
            lignes.append({"nature": "modifie", "famille": _famille(d["objet"]), "objet": d["objet"],
                           "champ": champ, "avant": texte_a, "apres": texte_b})
    lignes.sort(key=lambda l: (l["famille"], l["objet"], l["champ"]))
    return lignes


def etat(session: Session, projet: Projet, indice: str | None = None) -> tuple[dict[str, Any], str]:
    """État comparable du projet : l'instantané d'une révision **figée** (`indice`), ou l'état courant.

    Comme la comparaison de projets d'EPLAN, qui porte sur deux états enregistrés ou sur le projet ouvert."""
    from tableau.db.depot import ErreurDepot
    from tableau.db.depot_projets import revision_par_indice
    from tableau.db.projets import StatutRevision

    if indice in (None, "", "courant"):
        return instantane(session, projet), msg("cli.revision.comparer.etat_courant", code=projet.code)
    r = revision_par_indice(projet, indice)
    from tableau.db.acces import ErreurDroit, lecture_partielle

    if r.statut is StatutRevision.FIGEE and lecture_partielle(session, projet.id):
        raise ErreurDroit(msg("acces.revision_entiere", acteur=session.info.get("lecteur") or session.info.get("acteur")))
    if r.statut is not StatutRevision.FIGEE or not r.instantane:
        raise ErreurDepot(msg("refus.instantane.etat", indice=indice, code=projet.code))
    return r.instantane, f"{projet.code} {r.indice}"


def resume_diff(diff: dict[str, Any] | None) -> str:
    """Résumé du diff (`Texte` : se lit en français, se traduit à l'affichage)."""
    if not diff:
        return msg("cli.revision.diff.aucun")
    if diff.get("premiere"):
        return msg("cli.revision.diff.premiere")
    return msg("cli.revision.diff.resume", ajouts=len(diff["ajoutes"]), modifications=len(diff["modifies"]),
               suppressions=len(diff["supprimes"]))


def _poles_instantane(q) -> str:
    """Pôles choisis du jeu de barres : une plage consécutive s'écrit comme avant le masque (`/pl 3+1` : premier pôle
    et nombre, pas de faux écart avec les instantanés antérieurs), un ensemble non consécutif par ses noms (`/pl L1+N`)."""
    from tableau.db.depot_barres import poles_choisis, texte_poles

    choix = poles_choisis(q)
    if not choix:
        return ""
    if list(choix) == list(range(choix[0], choix[-1] + 1)):
        return f"/pl {choix[0]}+{len(choix)}"
    return f"/pl {texte_poles(choix)}"


def _profondeurs_chemin(o) -> str:
    """Chemin de routage : `z`, `z2`, `section_utile` réglés ; découpe ronde : `forme=ronde` ; contour libre :
    `forme=contour` et ses sommets (les autres objets n'en ont pas : rien)."""
    if o.type == "decoupe" and (o.proprietes or {}).get("forme") == "contour":
        return "/forme=contour,points=" + ";".join(f"{float(p[0]):g},{float(p[1]):g}" for p in o.proprietes.get("points") or [])
    if o.type == "decoupe" and (o.proprietes or {}).get("forme"):
        return f"/forme={o.proprietes['forme']}"
    if o.type == "passage" and o.proprietes:  # passage de câblage : profondeurs, capacité, longueur supplémentaire
        return "/" + ",".join(f"{k}={o.proprietes[k]:g}" for k in ("z", "z2", "capacite", "longueur_supplementaire")
                              if o.proprietes.get(k) is not None)
    if o.type == "jeu_barres" and o.proprietes:  # jeu de barres : pôles, entraxe, barre, supports, courant
        return "/" + ",".join(f"{k}={o.proprietes[k]}" for k in ("poles", "entraxe", "barre_hauteur", "barre_epaisseur", "supports",
                                                                   "article_support", "courant") if o.proprietes.get(k) is not None)
    if o.type == "plage" and o.proprietes:  # plage de routage : profondeurs du pavé
        return "/" + ",".join(f"{k}={o.proprietes[k]:g}" for k in ("z", "z2") if o.proprietes.get(k) is not None)
    if o.type == "zone_interdite" and (o.proprietes or {}).get("portee"):  # zone verrouillée (absente avant : pas d'écart)
        return f"/portee={o.proprietes['portee']}"
    if o.type in ("plaque", "porte") and (o.proprietes or {}).get("legende"):  # légende d'armoire et sa position
        return "/legende=" + ",".join(f"{o.proprietes[k]}" for k in ("legende", "legende_x", "legende_y")
                                      if o.proprietes.get(k) is not None)
    if o.type == "armoire" and (o.proprietes or {}).get("thermique"):  # conception thermique (absente avant : pas d'écart)
        th = o.proprietes["thermique"]
        return "/thermique=" + ",".join(f"{k}={th[k]}" for k in sorted(th))
    if o.type != "chemin" or not o.proprietes:
        return ""
    return "/" + ",".join(f"{k}={o.proprietes[k]:g}" for k in ("z", "z2", "section_utile") if o.proprietes.get(k) is not None)
