"""Propriétés définies par l'utilisateur (« Benutzerdefinierte Eigenschaften » d'EPLAN).

Le standard déclare des propriétés libres par leur nom (`Standard.proprietes`) : type, nom affiché, objets qui les
portent, liste de choix. Ce module contrôle et convertit une valeur saisie (texte d'un dialogue, d'une commande ou de
l'API) vers son type :

* `texte` : rognée ;
* `nombre` : décimal (`2,5` ou `2.5`), gardé en nombre (entier s'il n'a pas de partie décimale) ;
* `entier` : entier ;
* `booleen` : `true`/`false`, `oui`/`non`, `ja`/`nein`, `yes`/`no`, `1`/`0` ;
* `date` : `AAAA-MM-JJ` (gardée ainsi), `JJ.MM.AAAA` ou `JJ/MM/AAAA` admis.

Une liste de choix stricte (`saisie_libre: false`) refuse une valeur qui n'en est pas une. Une valeur vide (`None`,
`""`) n'est pas contrôlée : elle retire la propriété. Une erreur lève `ValueError` avec un texte du catalogue
(`msg`), que le dépôt change en refus.
"""

from __future__ import annotations

import datetime as dt
import re
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any

from tableau.constats import dans_les_langues, msg

if TYPE_CHECKING:
    from tableau.standard.schema import DefinitionPropriete, Standard

VRAI = {"true", "oui", "ja", "yes", "1", "vrai", "x"}
FAUX = {"false", "non", "nein", "no", "0", "faux"}


def convertir_valeur(d: DefinitionPropriete, valeur: Any) -> Any:
    """Valeur convertie au type de la définition et contrôlée par sa liste de choix, ou `ValueError`."""
    n = _au_type(d, valeur)
    if d.choix and not d.saisie_libre and n not in {_au_type(d, c) for c in d.choix}:
        raise ValueError(msg("refus.proprietes.choix", nom=d.nom, valeur=valeur, liste=", ".join(d.choix)))
    return n


def _au_type(d: DefinitionPropriete, valeur: Any) -> Any:
    if d.type == "booleen":
        if isinstance(valeur, bool):
            return valeur
        t = str(valeur).strip().lower()
        if t in VRAI:
            return True
        if t in FAUX:
            return False
        raise ValueError(msg("refus.proprietes.booleen", nom=d.nom, valeur=valeur))
    if d.type in ("nombre", "entier"):
        if isinstance(valeur, bool):
            raise ValueError((msg("refus.proprietes.entier", nom=d.nom, valeur=valeur) if d.type == "entier" else msg("refus.proprietes.nombre", nom=d.nom, valeur=valeur)))
        if isinstance(valeur, (int, float)):
            n = valeur
        else:
            t = str(valeur).strip().replace(" ", "").replace("'", "")
            if not re.fullmatch(r"[+-]?\d+([.,]\d+)?", t):
                raise ValueError((msg("refus.proprietes.entier", nom=d.nom, valeur=valeur) if d.type == "entier" else msg("refus.proprietes.nombre", nom=d.nom, valeur=valeur)))
            n = float(t.replace(",", "."))
        if d.type == "entier":
            if float(n) != int(n):
                raise ValueError(msg("refus.proprietes.entier", nom=d.nom, valeur=valeur))
            n = int(n)
        elif float(n) == int(n):
            n = int(n)
        else:
            n = float(n)
    elif d.type == "date":
        if isinstance(valeur, dt.date):
            n = valeur.isoformat()
        else:
            t = str(valeur).strip()
            n = None
            for forme in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y"):
                try:
                    n = dt.datetime.strptime(t, forme).date().isoformat()
                    break
                except ValueError:
                    continue
            if n is None:
                raise ValueError(msg("refus.proprietes.date", nom=d.nom, valeur=valeur))
    else:
        n = str(valeur).strip()
    return n


def definitions(standard: Standard) -> dict[str, DefinitionPropriete]:
    return {d.nom: d for d in standard.proprietes}


def controler_proprietes(standard: Standard, objet: str, proprietes: Mapping[str, Any],
                         est_cable: bool = False) -> dict[str, Any]:
    """Propriétés à écrire sur un objet (`projet`, `page`, `appareil`), converties d'après leur définition. Une
    propriété sans définition passe telle quelle ; une valeur vide aussi (elle retire la propriété). Refus
    (`ValueError`) : valeur hors type ou hors liste, propriété définie pour d'autres objets."""
    defs = definitions(standard)
    if not defs:
        return dict(proprietes)
    sortes = {objet} | ({"cable"} if est_cable else set())
    sortie: dict[str, Any] = {}
    for nom, valeur in proprietes.items():
        d = defs.get(str(nom).strip())
        if d is None or valeur is None or (isinstance(valeur, str) and not valeur.strip()):
            sortie[nom] = valeur
            continue
        if d.objets and not (sortes & set(d.objets)):
            raise ValueError(msg("refus.proprietes.objet", nom=d.nom, objet=objet, liste=", ".join(d.objets)))
        sortie[nom] = convertir_valeur(d, valeur)
    return sortie


def description_definitions(standard: Standard, langue: str, langue_defaut: str | None = None) -> list[dict[str, Any]]:
    """Les définitions pour un dialogue (éditeur, API) : nom affiché et catégorie dans la langue demandée."""

    def texte(t: Mapping[str, str]) -> str:
        return dans_les_langues(dict(t), langue, langue_defaut)

    return [{"nom": d.nom, "libelle": texte(d.libelle) or d.nom, "description": texte(d.description) if d.description else "",
             "type": d.type, "objets": list(d.objets), "categorie": texte(d.categorie) if d.categorie else "",
             "choix": list(d.choix), "saisie_libre": d.saisie_libre} for d in standard.proprietes]


__all__ = ["controler_proprietes", "convertir_valeur", "definitions", "description_definitions"]
