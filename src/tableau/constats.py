"""Constats produits par les contrôles (modèle §5).

Un constat avertit sans bloquer, sauf à la publication d'une version du standard,
où toute erreur bloque.

`regle` est le code d'une règle du catalogue du noyau (`tableau.regles`) : c'est par lui qu'un
**schéma de vérification** du standard (`tableau.standard.moteur.Controles`) éteint un contrôle
ou en change la gravité, comme les Prüflaufschemata d'EPLAN.

**Langue des messages**, comme EPLAN qui affiche les messages du contrôle dans la langue de
l'interface : un message est composé par `msg(gabarit, **parametres)` depuis le catalogue des
textes (`textes_controles/<langue>.yaml`). Le résultat, `Texte`, se lit comme le texte français
(`Constat.message` : clé des messages traités, ligne de commande, tests) et garde gabarit et
paramètres pour se lire dans une autre langue (`Constat.texte(langue)`). Les paramètres sont des
données du projet (repères, codes, nombres, libellés dans la langue du projet) : ils ne se traduisent
pas, sauf un paramètre qui est lui-même un `Texte` (message imbriqué), traduit dans la même langue.

La langue d'affichage par défaut est `LANGUE` (variable de contexte) : la ligne de commande la pose
depuis `--langue` ou `LANG`, l'API depuis `?langue=` ou `Accept-Language`.
"""

from __future__ import annotations

import string
from collections.abc import Iterable
from contextvars import ContextVar
from dataclasses import dataclass, field
from enum import StrEnum
from functools import cache
from pathlib import Path
from typing import Any

import yaml

LANGUES = ("fr", "de", "en")
"""Langues du catalogue des textes des messages ; le français est la langue source."""
LANGUE: ContextVar[str] = ContextVar("langue_messages", default="fr")
"""Langue d'affichage des messages (interface) : `Constat.texte()` et `Constat.ligne()` sans langue."""
DOSSIER_TEXTES = Path(__file__).parent / "textes_controles"
JOINDRE = "commun.joindre"
"""Gabarit réservé de `joindre` (liste jointe) : il n'a pas de texte au catalogue."""


@cache
def catalogue(langue: str) -> dict[str, str]:
    """Textes des gabarits dans une langue (`{}` pour une langue absente du catalogue)."""
    chemin = DOSSIER_TEXTES / f"{langue}.yaml"
    if langue not in LANGUES or not chemin.exists():
        return {}
    return yaml.safe_load(chemin.read_text(encoding="utf-8")) or {}


def champs(texte: str) -> set[str]:
    """Paramètres d'un texte de gabarit (`{nom}`, `{nom!r}`, `{nom:g}`)."""
    return {nom for _, nom, _, _ in string.Formatter().parse(texte) if nom}


def langue_de(valeur: str | None) -> str | None:
    """Langue du catalogue désignée par `de`, `de-CH`, `de_CH.UTF-8` ou un en-tête Accept-Language
    (`de-CH,de;q=0.9,fr;q=0.8` : la première, par préférence) ; `None` si aucune n'est au catalogue."""
    if not valeur:
        return None
    choix = []
    for i, partie in enumerate(valeur.split(",")):
        code, _, poids = partie.strip().partition(";q=")
        try:
            q = float(poids) if poids else 1.0
        except ValueError:
            q = 0.0
        choix.append((-q, i, code.strip().replace("_", "-").split("-")[0].split(".")[0].lower()))
    return next((code for _, _, code in sorted(choix) if code in LANGUES), None)


SEPARATEUR_DECIMAL = {"fr": ",", "de": ",", "en": "."}
"""Séparateur décimal de chaque langue d'affichage (virgule en français et en allemand, point en anglais), comme EPLAN
suit les réglages régionaux ; le texte source d'un message (sa clé, `str` d'un `Texte`) garde le point."""


class Nombre(float):
    """Nombre d'un message qui s'écrit comme `{:g}` (« 5 », « 2.5 », pas « 5.0 ») : à passer en paramètre au lieu
    d'un texte déjà formaté (`f"{x:g}"`), pour que l'affichage le mette au séparateur décimal de la langue."""

    __slots__ = ()

    def __format__(self, spec: str) -> str:
        return float.__format__(self, spec or "g")

    def __str__(self) -> str:
        return format(self, "g")


class _Decimal(float):
    """Nombre rendu dans une langue d'affichage : son séparateur décimal (`SEPARATEUR_DECIMAL`)."""

    sep: str
    g: bool

    def __new__(cls, v: float, sep: str) -> _Decimal:
        x = super().__new__(cls, v)
        x.sep, x.g = sep, isinstance(v, Nombre)
        return x

    def __format__(self, spec: str) -> str:
        # Sans spécification : `{:g}` pour un `Nombre`, sinon l'écriture de `str(float)` (« 2.5 », « 5.0 ») ; pas
        # `float.__format__(self, "")`, qui repasserait par `__str__`.
        texte = float.__format__(self, spec) if spec else float.__format__(self, "g") if self.g else float.__repr__(self)
        return texte.replace(".", self.sep)

    def __str__(self) -> str:
        return self.__format__("")


def nombre_texte(v: float | int, langue: str | None = None) -> str:
    """Nombre écrit comme `{:g}`, au séparateur décimal de la langue (défaut : `LANGUE`) : « 5,5 » en français et en
    allemand, « 5.5 » en anglais."""
    return format(_Decimal(v, SEPARATEUR_DECIMAL.get(langue or LANGUE.get(), ".")), "g")


def _valeur(v: Any) -> Any:
    """Paramètre tel qu'il se garde : texte, nombre, booléen, `None` ou `Texte` ; une exception dont le message
    est un `Texte` (refus imbriqué) garde ce `Texte` ; un texte multilingue (`{"fr": …, "de": …}`, nom d'une macro)
    se garde et se lit dans la langue du message ; le reste en texte."""
    if isinstance(v, BaseException) and v.args and isinstance(v.args[0], Texte):
        return v.args[0]
    if isinstance(v, dict) and v and all(k in LANGUES and isinstance(x, str) for k, x in v.items()):
        return dict(v)
    return v if v is None or isinstance(v, (str, int, float, bool)) else str(v)


def _en(v: Any, langue: str, local: bool) -> Any:
    if isinstance(v, dict):  # texte multilingue : la langue, à défaut le français, puis la première (triée)
        return dans_les_langues(v, langue)
    if isinstance(v, Texte):
        return v.texte(langue) if local else str.__str__(v)
    if local and isinstance(v, float):
        return _Decimal(v, SEPARATEUR_DECIMAL.get(langue, "."))
    return v


def rendre(gabarit: str, parametres: dict[str, Any], langue: str = "fr", local: bool = True) -> str:
    """Texte du gabarit dans la langue (à défaut d'un texte dans la langue, le français) ; un paramètre
    `Texte` se lit dans la même langue. `local` : les nombres au séparateur décimal de la langue (affichage) ;
    sinon au point (texte source d'un message, sa clé)."""
    if gabarit == JOINDRE:
        return str(_en(parametres["sep"], langue, local)).join(str(_en(e, langue, local)) for e in parametres["elements"])
    texte = catalogue(langue).get(gabarit) or catalogue("fr")[gabarit]
    return texte.format(**{k: _en(v, langue, local) for k, v in parametres.items()})


class Texte(str):
    """Message composé depuis un gabarit : se lit comme le texte français, se traduit par `texte`."""

    gabarit: str
    parametres: dict[str, Any]

    def __new__(cls, gabarit: str, parametres: dict[str, Any]) -> Texte:
        t = super().__new__(cls, rendre(gabarit, parametres, "fr", local=False))
        t.gabarit = gabarit
        t.parametres = {k: ([_valeur(e) for e in v] if k == "elements" and gabarit == JOINDRE else _valeur(v))
                        for k, v in parametres.items()}
        return t

    def __reduce__(self):
        return (Texte, (self.gabarit, self.parametres))

    def texte(self, langue: str | None = None) -> str:
        """Le message dans la langue, nombres au séparateur décimal de la langue (« Ø 5,5 » en français)."""
        langue = langue or LANGUE.get()
        for x in dict.fromkeys((langue, "fr")):
            try:
                return rendre(self.gabarit, self.parametres, x)
            except (KeyError, IndexError, ValueError, TypeError):
                pass  # texte de la langue incomplet : le français, plutôt qu'aucun message
        return str.__str__(self)


def msg(gabarit: str, /, **parametres: Any) -> Texte:
    """Message du catalogue des textes : `msg("borne.principales", valeur="-X1:3", n=2)`."""
    return Texte(gabarit, parametres)


def tr(gabarit: str, /, **parametres: Any) -> str:
    """Message du catalogue rendu dans la langue d'affichage (`LANGUE`), nombres au séparateur décimal de la
    langue : les sorties de la ligne de commande (`print(tr("cli.projet.creer.cree", code=…))`)."""
    return msg(gabarit, **parametres).texte()


def dans_les_langues(textes: dict[str, str] | None, *langues: str | None, defaut: Any = "") -> Any:
    """Texte multilingue (`{"fr": …, "de": …}`) dans la première des `langues` qui en a un (les `None` ignorées), à
    défaut le français, puis le premier texte non vide dans l'ordre alphabétique des langues ; sans texte : `defaut`.
    Jamais « le premier » dans l'ordre du dictionnaire : sous PostgreSQL (JSONB), les clés reviennent triées (« de »
    avant « fr »), pas dans l'ordre d'écriture comme sous SQLite (revue du 21/11 b, n° 32)."""
    if not textes:
        return defaut
    for langue in (*langues, "fr"):
        if langue and (t := textes.get(langue)):
            return t
    return next((textes[k] for k in sorted(textes) if textes[k]), defaut)


def dans_la_langue(textes: dict[str, str] | None, langue: str | None = None, defaut: str = "") -> str:
    """Texte multilingue dans la langue d'affichage (`LANGUE`), à défaut le français, puis le premier dans l'ordre
    des langues (`dans_les_langues`)."""
    return dans_les_langues(textes, langue or LANGUE.get(), defaut=defaut)


def deux_points(langue: str | None = None) -> str:
    """Les deux-points qui séparent un objet de son message : espace avant en français (« objet : message »),
    aucune en allemand et en anglais (« Objekt: Meldung »), comme la typographie de chaque langue."""
    return " : " if (langue or LANGUE.get()) == "fr" else ": "


def traduit(texte: Any, langue: str | None = None) -> str:
    """`texte` dans la langue s'il est un `Texte`, sinon tel quel (en texte)."""
    return texte.texte(langue) if isinstance(texte, Texte) else str(texte)


def texte_erreur(exc: BaseException, langue: str | None = None) -> str:
    """Texte d'une exception (un refus du dépôt) dans la langue, si son message est un `Texte`."""
    return traduit(exc.args[0], langue) if exc.args and isinstance(exc.args[0], Texte) else str(exc)


def joindre(elements: Iterable[Any], sep: str = ", ") -> Texte:
    """Liste de textes jointe par `sep`, chaque élément (et `sep` lui-même) traduit s'il est un `Texte` :
    `joindre([msg("fiche.type.broche_male"), …])`."""
    return Texte(JOINDRE, {"sep": sep, "elements": list(elements)})


def et(elements: Iterable[Any]) -> Texte:
    """Comme `" et ".join(elements)`, dans la langue d'affichage (« und », « and »)."""
    return joindre(elements, msg("commun.et"))


def _donnees(v: Any) -> Any:
    if isinstance(v, Texte):
        return {"gabarit": v.gabarit, "parametres": parametres_en_donnees(v.parametres)}
    return [_donnees(e) for e in v] if isinstance(v, list) else v


def parametres_en_donnees(parametres: dict[str, Any]) -> dict[str, Any]:
    """Paramètres sérialisables (JSON) : un `Texte` imbriqué devient `{"gabarit", "parametres"}`."""
    return {k: _donnees(v) for k, v in parametres.items()}


class Gravite(StrEnum):
    INFO = "info"
    AVERTISSEMENT = "avertissement"
    ERREUR = "erreur"


@dataclass(frozen=True, slots=True)
class Constat:
    """`message` : le texte français (clé des messages traités) ; `gabarit` et `parametres` : de quoi
    l'afficher dans une autre langue (`None` pour un message sans gabarit, par exemple le texte d'une
    exception : il se lit tel quel dans toutes les langues)."""

    gravite: Gravite
    regle: str
    message: str
    objet: str | None = None
    gabarit: str | None = field(default=None, compare=False)
    parametres: dict[str, Any] | None = field(default=None, compare=False)

    def __post_init__(self) -> None:
        if self.gabarit is None and isinstance(self.message, Texte):
            object.__setattr__(self, "gabarit", self.message.gabarit)
            object.__setattr__(self, "parametres", self.message.parametres)

    def texte(self, langue: str | None = None) -> str:
        """Message dans la langue (défaut : `LANGUE`) ; sans gabarit, le message tel quel."""
        if isinstance(self.message, Texte):
            return self.message.texte(langue)
        langue = langue or LANGUE.get()
        if self.gabarit is not None:
            try:
                return rendre(self.gabarit, self.parametres or {}, langue)
            except (KeyError, IndexError, ValueError, TypeError):
                pass
        return self.message

    def ligne(self, langue: str | None = None) -> str:
        """Comme `str`, le message dans la langue d'affichage."""
        cible = f" [{traduit(self.objet, langue)}]" if self.objet else ""
        return f"{self.gravite.value}: {self.regle}{cible}{deux_points(langue)}{self.texte(langue)}"

    def en_donnees(self, langue: str | None = None) -> dict[str, Any]:
        """Constat pour l'API : le message source (français), son gabarit et ses paramètres, et `texte`,
        le message dans la langue demandée (défaut : `LANGUE`)."""
        return {"gravite": self.gravite.value, "regle": self.regle, "message": str.__str__(self.message),
                "objet": traduit(self.objet, langue) if self.objet else self.objet, "gabarit": self.gabarit,
                "parametres": parametres_en_donnees(self.parametres or {}), "texte": self.texte(langue)}

    def __str__(self) -> str:
        return self.ligne("fr")


def erreur(regle: str, message: str, objet: str | None = None) -> Constat:
    return Constat(Gravite.ERREUR, regle, message, objet)


def avertissement(regle: str, message: str, objet: str | None = None) -> Constat:
    return Constat(Gravite.AVERTISSEMENT, regle, message, objet)


def info(regle: str, message: str, objet: str | None = None) -> Constat:
    return Constat(Gravite.INFO, regle, message, objet)


def a_des_erreurs(constats: list[Constat]) -> bool:
    return any(c.gravite is Gravite.ERREUR for c in constats)
