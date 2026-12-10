"""Sources de données des gabarits d'export : noms disponibles dans les expressions.

Chaque type de gabarit (`GabaritExport.type`) déclare ses **racines** (valeurs
uniques : `projet`, `structure`…) et ses **collections** (parcourues par un
`tableau` de feuille ; l'élément courant s'appelle `ligne`). Les champs de chaque
racine sont documentés dans `docs/architecture/format-profil.md`.

Un module externe peut déclarer un nouveau type avec `declarer_source`.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class DefinitionSource:
    code: str
    racines: frozenset[str]
    collections: frozenset[str]
    principale: str
    """Collection écrite par les formats à un seul tableau (csv)."""


SOURCES: dict[str, DefinitionSource] = {}


def declarer_source(code: str, racines: set[str], collections: set[str], principale: str) -> DefinitionSource:
    d = DefinitionSource(code, frozenset(racines | {"date", "options", "profil"}), frozenset(collections), principale)
    SOURCES[code] = d
    return d


declarer_source("nomenclature", {"projet", "structure", "revision", "totaux"}, {"lignes", "revisions", "constats"}, "lignes")
declarer_source(
    "schema",
    {"projet", "structure", "revision"},
    {"connexions", "extremites", "bornes", "rangee", "borniers", "appareils", "potentiels", "cables", "conducteurs", "fiches", "broches", "automates",
     "points_automate", "implantation", "objets_implantation", "legende", "thermique", "dissipation", "poids", "fils_routes", "usinages",
     "chemins_topologie", "routes_topologie", "jeux_barres", "barres_phase"},
    "connexions",
)
declarer_source("projet", {"projet", "structure", "revision", "comparaison"}, {"pages", "revisions", "revisions_pages", "differences"},
                "pages")
