"""Catalogue des droits du noyau (gestion des droits, comme celle d'EPLAN).

EPLAN coche des droits par domaine dans la gestion des droits (*Rechteverwaltung*) et les
réunit en **groupes d'utilisateurs** ; un utilisateur appartient à un ou plusieurs groupes et
réunit leurs droits. Ici, le vocabulaire est le même : un **rôle** est un ensemble de codes de
droits, un **utilisateur** porte un ou plusieurs rôles.

Le catalogue est écrit comme celui des règles de contrôle (`tableau.regles`) : il dit *quels*
droits existent, pas *qui* les a ; ce dernier point est en base (table `role`). Un rôle
référençant un code inconnu est refusé à l'écriture.

**La gestion des droits est inactive tant qu'aucun administrateur actif n'est déclaré**, comme
la case « activer la gestion des droits » d'EPLAN : une base existante continue d'accepter
n'importe quel acteur libre. Dès qu'un utilisateur actif porte le droit `administration`, la
gestion s'active : tout acteur d'une écriture doit alors être un utilisateur connu et actif
(sinon l'écriture est refusée — EPLAN refuse de même un utilisateur non déclaré).
"""

from __future__ import annotations

from dataclasses import dataclass

DOMAINES = ("projet", "revision", "bibliotheque", "standard", "verrou", "administration")
"""Domaines de droits, dans l'esprit des rubriques de la gestion des droits d'EPLAN."""


@dataclass(frozen=True, slots=True)
class Droit:
    code: str
    domaine: str
    libelle: dict[str, str]
    sensible: bool = False
    """Action sensible : figer, viser, vérifier, valider, supprimer, publier, forcer un verrou, administrer."""


def _d(code: str, domaine: str, fr: str, de: str, sensible: bool = False) -> Droit:
    return Droit(code, domaine, {"fr": fr, "de": de}, sensible)


CATALOGUE: dict[str, Droit] = {
    d.code: d
    for d in (
        _d("projet.lire", "projet", "Lire les projets", "Projekte lesen"),
        _d("projet.ecrire", "projet", "Modifier les projets (pages, appareils, câbles…)",
           "Projekte bearbeiten (Seiten, Betriebsmittel, Kabel…)"),
        _d("projet.creer", "projet", "Créer un projet", "Projekt anlegen"),
        _d("projet.supprimer", "projet", "Supprimer un projet", "Projekt löschen", True),
        _d("revision.figer", "revision", "Figer une révision", "Revision abschliessen", True),
        _d("revision.viser", "revision", "Apposer un visa sur une révision", "Revision freigeben", True),
        _d("revision.verifier", "revision", "Vérifier une révision ou une page (vérifié par / le)",
           "Revision oder Seite prüfen (geprüft von / am)", True),
        _d("revision.valider", "revision", "Valider une révision ou une page (validé par / le)",
           "Revision oder Seite freigeben (freigegeben von / am)", True),
        _d("bibliotheque.ecrire", "bibliotheque", "Modifier la bibliothèque (articles, symboles, macros, dictionnaire)",
           "Stammdaten bearbeiten (Artikel, Symbole, Makros, Wörterbuch)"),
        _d("standard.ecrire", "standard", "Charger un profil et ses versions de standard",
           "Profil und Normversionen laden"),
        _d("standard.publier", "standard", "Publier une version du standard", "Normversion freigeben", True),
        _d("verrou.forcer", "verrou", "Reprendre le verrou d'un autre utilisateur",
           "Sperre eines anderen Benutzers übernehmen", True),
        _d("administration", "administration", "Gérer les utilisateurs, les rôles et les droits",
           "Benutzer, Rollen und Rechte verwalten", True),
    )
}

TOUS = frozenset(CATALOGUE)

ROLES_PAR_DEFAUT: dict[str, tuple[str, frozenset[str]]] = {
    "lecteur": ("Lecteur", frozenset({"projet.lire"})),
    "projeteur": ("Projeteur", frozenset({"projet.lire", "projet.ecrire", "projet.creer", "revision.figer"})),
    "responsable": ("Responsable", frozenset({
        "projet.lire", "projet.ecrire", "projet.creer", "projet.supprimer", "revision.figer", "revision.viser",
        "revision.verifier", "revision.valider", "bibliotheque.ecrire", "standard.ecrire", "standard.publier", "verrou.forcer",
    })),
    "administrateur": ("Administrateur", TOUS),
}
"""Rôles proposés à l'initialisation, dans l'esprit des groupes livrés avec EPLAN."""

DROITS_GLOBAUX = frozenset({"administration", "bibliotheque.ecrire", "standard.ecrire", "standard.publier"})
"""Droits hors projet : un rôle donné pour un projet ou une structure ne les accorde pas (ils ne valent que
pour tout). Les autres (lire, écrire, figer, viser, vérifier, valider, forcer un verrou…) suivent la portée."""

DROIT_PAR_TABLE_DEFAUT = "projet.ecrire"

_TABLES_STANDARD = {"organisation", "equipe", "profil", "version_standard"}
_TABLES_BIBLIOTHEQUE = {
    "bibliotheque", "fabricant", "fournisseur", "article", "identifiant_article", "offre_fournisseur",
    "definition_fonction", "gabarit_fonction", "gabarit_point", "symbole", "port_symbole", "macro",
    "entree_dictionnaire", "modele_3d",
}
_TABLES_ADMINISTRATION = {"utilisateur", "role", "affectation_role"}


def droit_pour_table(table: str) -> str:
    """Droit exigé pour écrire dans une table : c'est le point d'application unique des droits
    (le journal l'interroge à chaque écriture, personne ne peut l'oublier)."""
    if table in _TABLES_ADMINISTRATION:
        return "administration"
    if table in _TABLES_STANDARD:
        return "standard.ecrire"
    if table in _TABLES_BIBLIOTHEQUE:
        return "bibliotheque.ecrire"
    return DROIT_PAR_TABLE_DEFAUT


def par_domaine() -> dict[str, list[Droit]]:
    return {d: [x for x in CATALOGUE.values() if x.domaine == d] for d in DOMAINES}


def inconnus(codes) -> list[str]:
    return sorted(set(codes) - TOUS)


__all__ = ["CATALOGUE", "DOMAINES", "DROITS_GLOBAUX", "Droit", "ROLES_PAR_DEFAUT", "TOUS", "droit_pour_table", "inconnus", "par_domaine"]
