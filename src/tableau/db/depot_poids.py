"""Poids total d'une armoire (« Gesamtgewicht » d'EPLAN Pro Panel, action `XCabCalculateEnclosureTotalWeightAction`,
propriété 36108 du placement de l'armoire).

Comme EPLAN, le total est **calculé** (pas saisi) pour chaque armoire du projet, en additionnant le poids des articles
de ce qui est monté dedans. Choix de tableau :

- **Armoire = champ** : le lieu de montage des pages d'implantation (`+S01`), comme la conception thermique
  (`depot_thermique`) ; son armoire est la première posée sur une page de vue de face du lieu.
- **Poids d'un article** = attribut `poids` (kg ; `g` converti), celui qu'écrit l'import des catalogues EPLAN
  (`P_ARTICLE_WEIGHT`) et BMEcat ; un article sans poids est listé (`sans_valeur`) pour qu'on sache le total incomplet.
- **Comptés** : les appareils **placés** (vue de face ou de porte : un appareil non placé n'est pas encore dans
  l'armoire), avec la quantité de l'article dans la fonction ; les objets d'implantation portant un article (armoire,
  plaque, rails, goulottes) de toutes les pages du lieu ; les accessoires de rail (butées). Un profilé (rail,
  goulotte) compte au prorata de sa longueur posée rapportée à la longueur de la barre de son article (sa largeur :
  `TS35-7.5` de 2 m pesant 0,6 kg → 0,15 kg pour 500 mm), comme EPLAN calcule la longueur des articles de longueur
  variable.
- **Pas comptés** (écart assumé, grille 16, E-16-192) : les fils routés et les câbles (pas de poids linéique dans la
  bibliothèque), les barres cuivre (absentes).
"""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from tableau.db.depot_implantation import fonctions_placables, placements_article, unites
from tableau.db.depot_thermique import _champs, appareils_du_champ, armoire_du_champ
from tableau.db.projets import Projet, dans_structure, texte_structure

PROFILES = ("rail", "goulotte")
SANS_ARTICLE = ("chemin", "zone_interdite", "plage")


def poids_article(article) -> float | None:
    """Poids de l'article (kg) : attribut `poids` en kg (ou sans unité), en g converti ; None sans valeur lisible."""
    g = (article.attributs or {}).get("poids") if article is not None else None
    if not isinstance(g, dict):
        return None
    v = g.get("valeur") if g.get("valeur") is not None else g.get("min")
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    unite = g.get("unite")
    if unite in (None, "kg"):
        return v
    return v / 1000 if unite == "g" else None


def _kg(v: float) -> float:
    return round(v, 3)


def bilans(session: Session, projet: Projet, filtre: dict[str, str] | None = None) -> list[dict[str, Any]]:
    """Poids de chaque armoire (champ : lieu de montage ayant des pages d'implantation) : total (kg), détail des
    appareils placés et des objets d'implantation comptés, éléments sans poids."""
    from tableau.db.depot_schemas import nom_page

    champs = _champs(session, projet)
    sortie = []
    for lieu, pages in champs:
        if filtre and not dans_structure(pages[0], filtre):
            continue
        armoire = armoire_du_champ(pages)
        appareils, objets, sans_valeur = [], [], []
        for ap in appareils_du_champ(projet, champs, lieu, pages):
            for f in fonctions_placables(ap):
                quantites = {i: af.quantite or 1 for i, af in enumerate(f.articles)}
                for rang, art in unites(f):
                    if not placements_article(f, rang, "montage"):
                        continue
                    p = poids_article(art)
                    if p is None:
                        sans_valeur.append(f.repere)
                        continue
                    q = quantites.get(rang, 1)
                    appareils.append({"repere": f.repere, "article": art.cle, "reference": art.reference,
                                      "poids_unitaire": p, "quantite": q, "poids": _kg(p * q)})
        for page in pages:
            for o in [*sorted((o for o in page.objets_implantation if o.type not in SANS_ARTICLE), key=lambda o: o.designation),
                      *sorted(page.accessoires_implantation, key=lambda a: a.designation)]:
                art = o.article
                if art is None:
                    continue
                p = poids_article(art)
                if p is None:
                    sans_valeur.append(o.designation)
                    continue
                facteur, longueur = 1.0, None
                barre = float((art.dimensions or {}).get("largeur") or 0)
                if o.type in PROFILES and getattr(o, "longueur", None) and barre > 0:
                    longueur = float(o.longueur)
                    facteur = longueur / barre
                elif o.type == "jeu_barres" and barre > 0:  # une barre par pôle, au prorata de la longueur du jeu
                    from tableau.db.depot_barres import poles

                    longueur = float(o.longueur)
                    facteur = longueur / barre * poles(o)
                objets.append({"designation": o.designation, "type": o.type, "page": nom_page(page), "article": art.cle,
                               "reference": art.reference, "poids_unitaire": p, "longueur": longueur,
                               "poids": _kg(p * facteur)})
        total = _kg(sum(a["poids"] for a in appareils) + sum(o["poids"] for o in objets))
        page0 = pages[0]
        sortie.append({
            "lieu": page0.lieu.texte if page0.lieu is not None else None, "structure": texte_structure(page0),
            "armoire": armoire.designation if armoire is not None else None,
            "armoire_id": str(armoire.id) if armoire is not None else None,
            "page": nom_page(armoire.page) if armoire is not None else nom_page(page0),
            "poids": total, "poids_appareils": _kg(sum(a["poids"] for a in appareils)),
            "poids_objets": _kg(sum(o["poids"] for o in objets)),
            "appareils": appareils, "objets": objets, "sans_valeur": sorted(set(sans_valeur)),
        })
    return sortie


def lignes(session: Session, projet: Projet, filtre: dict[str, str]) -> list[dict[str, Any]]:
    """Collection de rapport `poids` : une ligne par armoire (sans le détail), dans le filtre de structure (`+`)."""
    return [{k: v for k, v in b.items() if k not in ("appareils", "objets", "sans_valeur")}
            | {"appareils": len(b["appareils"]), "objets": len(b["objets"]), "sans_valeur": ", ".join(b["sans_valeur"])}
            for b in bilans(session, projet, filtre)]


__all__ = ["PROFILES", "bilans", "lignes", "poids_article"]
