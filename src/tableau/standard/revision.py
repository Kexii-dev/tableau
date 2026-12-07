"""Indice de révision (modèle §3, Révision)."""

from __future__ import annotations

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


class Indices:
    def __init__(self, regle: RegleRevision) -> None:
        self.regle = regle
        self.gabarit = Gabarit(regle.format)

    def lire(self, indice: str) -> tuple[int, int]:
        v = self.gabarit.lire(indice, {"majeur": r"[0-9]+", "mineur": r"[0-9]+"})
        if v is None:
            raise ErreurIndice(f"indice {indice!r} hors format {self.regle.format!r}")
        return int(v["majeur"]), int(v["mineur"])

    def formater(self, majeur: int, mineur: int) -> str:
        return self.gabarit.formater({"majeur": majeur, "mineur": mineur})

    def suivant(self, existants: Iterable[str], evenement: Evenement | str) -> str | None:
        """Propose l'indice suivant.

        Retourne `None` pour un brouillon postérieur à une validation quand le
        standard ne leur donne pas d'indice publié (« en cours, basé sur 1.1 »).
        """
        evenement = Evenement(evenement)
        lus = sorted(self.lire(i) for i in existants)
        dernier = lus[-1] if lus else None
        r = self.regle
        valide = dernier is not None and dernier[0] >= r.premier_majeur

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
