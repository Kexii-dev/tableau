"""Nuages de révision et marques de modification, comme les Revisionswolken d'EPLAN.

Dès qu'un projet porte une révision figée, toute modification d'une page laisse une **marque de
modification** (dans le cartouche) et un **nuage de révision** dessiné autour de la zone changée,
avec l'indice en cours **de la page** (révision de page, `tableau.db.revisions_pages`). Les nuages
s'affichent ou se masquent (réglage du projet, `Projet.nuages_revision`), se voient dans le PDF, et
**disparaissent au passage à l'indice suivant** : ils ne sont rien d'autre que l'écart entre la dernière révision figée et l'état
courant, de sorte qu'une révision fraîchement figée n'en montre aucun.

Les zones viennent des instantanés (`tableau.db.instantane`, clé `zones` de chaque page) :
boîte de chaque objet en millimètres sur la page. Un objet ajouté, supprimé ou déplacé donne une
zone ; une propriété d'appareil changée donne une zone autour de chacune de ses représentations,
comme EPLAN nuage un appareil dont l'article change. Les zones voisines sont fusionnées : un
nuage par région modifiée, pas un par objet.

Un instantané d'un format antérieur aux zones (format < 6) ne localise rien : la page porte alors
sa marque de modification, sans nuage.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.orm import Session

from tableau.db.projets import Projet, StatutRevision

MARGE = 2.5
"""Débord du nuage autour de la zone modifiée (mm)."""
FUSION = 12.0
"""Deux zones distantes de moins de cela sont réunies sous un même nuage (mm)."""

Boite = tuple[float, float, float, float]


def _lire_zones(page: dict[str, Any] | None) -> dict[str, Boite]:
    resultat: dict[str, Boite] = {}
    for z in (page or {}).get("zones", []):
        cle, _, boite = str(z).rpartition("@")
        try:
            x0, y0, x1, y1 = (float(v) for v in boite.split(","))
        except ValueError:  # pragma: no cover - instantané abîmé
            continue
        resultat[cle] = (x0, y0, x1, y1)
    return resultat


def _union(a: Boite, b: Boite) -> Boite:
    return (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))


def _proches(a: Boite, b: Boite, distance: float = FUSION) -> bool:
    return (a[0] - distance <= b[2] and b[0] - distance <= a[2]
            and a[1] - distance <= b[3] and b[1] - distance <= a[3])


def fusionner(boites: list[Boite], distance: float = FUSION) -> list[Boite]:
    """Réunit les zones voisines : un nuage par région modifiée (comme EPLAN, qui en dessine un par
    zone et non un par objet)."""
    restantes = list(boites)
    groupes: list[Boite] = []
    while restantes:
        courant = restantes.pop()
        change = True
        while change:
            change = False
            for autre in list(restantes):
                if _proches(courant, autre, distance):
                    courant = _union(courant, autre)
                    restantes.remove(autre)
                    change = True
        groupes.append(courant)
    return sorted(groupes)


def zones_modifiees(avant: dict[str, Any] | None, apres: dict[str, Any] | None,
                    reperes: frozenset[str] = frozenset()) -> list[Boite]:
    """Zones changées d'une page entre deux instantanés de page.

    `reperes` : appareils modifiés ailleurs que sur la page (propriétés, articles, fonctions) ;
    leurs représentations sur la page sont nuagées aussi."""
    za, zb = _lire_zones(avant), _lire_zones(apres)
    if avant is None:  # page ajoutée : tout son contenu est nouveau
        return fusionner(list(zb.values()))
    if "zones" not in avant:  # instantané d'un format antérieur : rien à localiser (marque seule)
        return []
    boites: list[Boite] = []
    for cle in zb.keys() - za.keys():
        boites.append(zb[cle])
    for cle in za.keys() - zb.keys():
        boites.append(za[cle])
    for cle in za.keys() & zb.keys():
        if za[cle] != zb[cle]:  # déplacé ou redimensionné : la zone couvre l'avant et l'après
            boites.append(_union(za[cle], zb[cle]))
        elif reperes and _repere_de(cle) in reperes:
            boites.append(zb[cle])
    return fusionner(boites)


def _repere_de(cle: str) -> str | None:
    """Repère d'appareil porté par une clé de zone (`placement|=A1+S01-K1|bobine` → `=A1+S01-K1`)."""
    morceaux = cle.split("|")
    if len(morceaux) < 2 or morceaux[0] in ("liaison", "objet", "definition", "definition_liaison", "interruption"):
        return None
    return morceaux[1]


def indice_en_cours(projet: Projet) -> str:
    """Indice qui marque les modifications : celui de la révision ouverte, sinon `*` (modifié hors révision)."""
    derniere = projet.revisions[-1] if projet.revisions else None
    if derniere is not None and derniere.statut is StatutRevision.BROUILLON:
        return derniere.indice or (f"({derniere.base_indice})" if derniere.base_indice else "*")
    return "*"


def derniere_figee(projet: Projet):
    return next((r for r in reversed(projet.revisions) if r.statut is StatutRevision.FIGEE and r.instantane), None)


def nuages_actifs(projet: Projet) -> bool:
    """Les nuages s'affichent par défaut ; `nuages_revision` à faux les masque (réglage de projet)."""
    return projet.nuages_revision is not False


def pages_modifiees(liste_pages, avant: dict[str, Any] | None, apres: dict[str, Any]) -> dict[uuid.UUID, dict[str, Any]]:
    """Pages changées entre deux instantanés du projet : page → `{zones, champs}`.

    Sans instantané `avant` (première révision), toutes les pages le sont. C'est la même mesure pour les
    nuages de révision et pour l'indice de page donné au figeage (`tableau.db.revisions_pages`) : une page
    nuagée est une page qui recevra son indice suivant."""
    from tableau.db.depot_schemas import nom_page
    from tableau.db.instantane import comparer

    if avant is None:
        return {p.id: {"champs": ["page"], "zones": [[round(v, 3) for v in b]
                                                     for b in zones_modifiees(None, apres.get("pages", {}).get(nom_page(p)))]}
                for p in liste_pages}
    diff = comparer(avant, apres)
    reperes = frozenset(d["objet"] for d in diff["modifies"] if not d["objet"].startswith("page ")
                        and d["objet"] not in ("projet", "standard"))
    champs_page: dict[str, list[str]] = {}
    for d in diff["modifies"]:
        if d["objet"].startswith("page "):
            champs_page[d["objet"][5:]] = sorted(d.get("champs", {}))
    pages_avant = avant.get("pages", {})
    resultat: dict[uuid.UUID, dict[str, Any]] = {}
    for p in liste_pages:
        nom = nom_page(p)
        si_avant = pages_avant.get(nom)
        boites = zones_modifiees(si_avant, apres.get("pages", {}).get(nom), reperes)
        champs = champs_page.get(nom, []) if si_avant is not None else ["page"]
        if not boites and not champs:
            continue
        resultat[p.id] = {"champs": champs, "zones": [[round(v, 3) for v in b] for b in boites]}
    return resultat


def nuages_du_projet(session: Session, projet: Projet, courant: dict[str, Any] | None = None) -> dict[uuid.UUID, dict[str, Any]]:
    """Nuages de révision du projet : page → `{indice, zones, champs}`.

    Vide tant qu'aucune révision n'est figée (rien à quoi comparer), et vide de nouveau dès que la
    révision suivante est figée. L'indice est celui **de la page** (révision de page) : l'indice qu'elle
    recevra au figeage de la révision ouverte, `*` hors révision ouverte."""
    from tableau.db.depot_schemas import pages
    from tableau.db.instantane import instantane
    from tableau.db.revisions_pages import historique, indice_page_en_cours

    precedente = derniere_figee(projet)
    if precedente is None:
        return {}
    apres = courant if courant is not None else instantane(session, projet)
    liste = pages(session, projet)
    modifiees = pages_modifiees(liste, precedente.instantane, apres)
    if not modifiees:
        return {}
    hist = historique(projet, liste)
    return {pid: {"indice": indice_page_en_cours(projet, hist.get(pid, [])), **n} for pid, n in modifiees.items()}


__all__ = ["FUSION", "MARGE", "derniere_figee", "fusionner", "indice_en_cours", "nuages_actifs", "nuages_du_projet",
           "pages_modifiees", "zones_modifiees"]
