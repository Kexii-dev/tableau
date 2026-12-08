"""Indice de révision (modèle §3, Révision)."""

from __future__ import annotations

import re
from collections.abc import Iterable
from enum import StrEnum

from tableau.standard.gabarit import Gabarit
from tableau.standard.schema import RegleRevision


class Evenement(StrEnum):
    BROUILLON = "brouillon"
    """Nouvel état de travail."""
    VALIDATION = "validation"
    """Modification validée (visas)."""
    REFONTE = "refonte"
    """Passage explicite au majeur suivant."""


class ErreurIndice(ValueError):
    pass


def lettres_vers_nombre(texte: str, lettres: str) -> int:
    """`A` → 1, `Z` → 26, `AA` → 27 (avec l'alphabet `lettres`), comme les colonnes d'un tableur ; `0` → 0."""
    if texte == "0":
        return 0
    n = 0
    for c in texte:
        n = n * len(lettres) + lettres.index(c) + 1
    return n


def nombre_vers_lettres(n: int, lettres: str) -> str:
    """Inverse de `lettres_vers_nombre` : 1 → `A`, 27 → `AA` ; 0 → `0`."""
    if n <= 0:
        return "0"
    morceaux = []
    while n > 0:
        n, r = divmod(n - 1, len(lettres))
        morceaux.append(lettres[r])
    return "".join(reversed(morceaux))


class Indices:
    """Indice de révision selon la règle du standard : compteurs en chiffres ou en lettres (élément compteur
    d'EPLAN), `{mineur}` facultatif."""

    def __init__(self, regle: RegleRevision) -> None:
        self.regle = regle
        self.gabarit = Gabarit(regle.format)
        self.avec_mineur = "mineur" in self.gabarit.jetons

    def _motif(self, lettres: str) -> str:
        return rf"0|[{re.escape(lettres)}]+" if lettres else r"[0-9]+"

    def lire(self, indice: str) -> tuple[int, int]:
        r = self.regle
        v = self.gabarit.lire(indice, {"majeur": self._motif(r.lettres_majeur), "mineur": self._motif(r.lettres_mineur)})
        if v is None:
            raise ErreurIndice(f"indice {indice!r} hors format {self.regle.format!r}")

        def nombre(cle: str, lettres: str) -> int:
            if cle not in v:
                return 0
            return lettres_vers_nombre(v[cle], lettres) if lettres else int(v[cle])

        return nombre("majeur", r.lettres_majeur), nombre("mineur", r.lettres_mineur)

    def formater(self, majeur: int, mineur: int) -> str:
        r = self.regle

        def texte(n: int, lettres: str) -> int | str:
            return nombre_vers_lettres(n, lettres) if lettres else n

        return self.gabarit.formater({"majeur": texte(majeur, r.lettres_majeur), "mineur": texte(mineur, r.lettres_mineur)})

    def suivant(self, existants: Iterable[str], evenement: Evenement | str) -> str | None:
        """Propose l'indice suivant.

        Retourne `None` pour un brouillon postérieur à une validation quand le
        standard ne leur donne pas d'indice publié (« en cours, basé sur 1.1 »).
        Sans `{mineur}` dans le format, un brouillon n'a jamais d'indice publié et chaque validation passe au majeur
        suivant (A, B, C).
        """
        evenement = Evenement(evenement)
        lus = sorted(self.lire(i) for i in existants)
        dernier = lus[-1] if lus else None
        r = self.regle
        valide = dernier is not None and dernier[0] >= r.premier_majeur

        if not self.avec_mineur:
            if evenement is Evenement.BROUILLON:
                return None
            if evenement is Evenement.REFONTE and not valide:
                raise ErreurIndice("refonte impossible avant la première validation")
            return self.formater(dernier[0] + 1 if valide else r.premier_majeur, 0)

        if evenement is Evenement.BROUILLON:
            if not valide:
                mineur = dernier[1] + 1 if dernier else 1
                return self.formater(r.majeur_brouillon, mineur)
            if r.brouillon_apres_validation == "sans_indice":
                return None
            return self.formater(dernier[0], dernier[1] + 1)

        if evenement is Evenement.VALIDATION:
            if not valide:
                return self.formater(r.premier_majeur, 0)
            return self.formater(dernier[0], dernier[1] + 1)

        if not valide:
            raise ErreurIndice("refonte impossible avant la première validation")
        return self.formater(dernier[0] + 1, 0)
