"""Couleurs, ordre et sections des conducteurs (modèle §1, RègleConducteur)."""

from __future__ import annotations

from tableau.constats import Constat, erreur, msg
from tableau.expressions import ErreurExpression, evaluer
from tableau.standard.schema import (
    Conducteurs,
    Couleur,
    Nature,
    RegleConducteur,
    RegleSection,
)

# Codes de couleur de l'IEC 60757 : une norme, pas une valeur d'organisation.
COULEURS_IEC60757: tuple[Couleur, ...] = tuple(
    Couleur(code=c, libelle={"fr": fr, "de": de, "en": en}, base_iec60757=c)
    for c, fr, de, en in [
        ("BK", "noir", "schwarz", "black"),
        ("BN", "brun", "braun", "brown"),
        ("RD", "rouge", "rot", "red"),
        ("OG", "orange", "orange", "orange"),
        ("YE", "jaune", "gelb", "yellow"),
        ("GN", "vert", "grün", "green"),
        ("BU", "bleu", "blau", "blue"),
        ("VT", "violet", "violett", "violet"),
        ("GY", "gris", "grau", "grey"),
        ("WH", "blanc", "weiss", "white"),
        ("PK", "rose", "rosa", "pink"),
        ("GD", "or", "gold", "gold"),
        ("TQ", "turquoise", "türkis", "turquoise"),
        ("SR", "argent", "silber", "silver"),
        ("GNYE", "vert-jaune", "grün-gelb", "green-yellow"),
    ]
)

# Sections normalisées de l'IEC 60228 (mm²), utilisées par défaut par `ceil_norm`.
SECTIONS_IEC60228: tuple[float, ...] = (
    0.14, 0.25, 0.34, 0.5, 0.75, 1, 1.5, 2.5, 4, 6, 10, 16, 25, 35, 50, 70, 95, 120, 150, 185, 240, 300,
)


class ErreurSection(ValueError):
    pass


def ceil_norm(valeur: float, sections: tuple[float, ...] | list[float] = SECTIONS_IEC60228) -> float:
    """Plus petite section normalisée supérieure ou égale à `valeur`."""
    for s in sorted(sections):
        if s >= valeur - 1e-9:
            return s
    raise ErreurSection(f"aucune section normalisée ≥ {valeur:g} mm² (max {max(sections):g})")


class ReglesConducteurs:
    def __init__(self, conducteurs: Conducteurs) -> None:
        self.conducteurs = conducteurs
        self.couleurs: dict[str, Couleur] = {c.code: c for c in COULEURS_IEC60757}
        self.couleurs.update({c.code: c for c in conducteurs.couleurs_supplementaires})
        self.regles: dict[tuple[str, str], RegleConducteur] = {
            (r.nature, r.role): r for r in conducteurs.regles
        }

    def regle(self, nature: Nature, role: str) -> RegleConducteur | None:
        return self.regles.get((nature, role))

    def couleur(self, nature: Nature, role: str) -> str | None:
        r = self.regle(nature, role)
        return r.couleur if r else None

    def trier(self, nature: Nature, roles: list[str]) -> list[str]:
        """Trie des rôles selon l'ordre du standard (par exemple L1 < L2 < L3 < N < PE)."""
        inconnus = [r for r in roles if (nature, r) not in self.regles]
        if inconnus:
            raise ValueError(f"rôles sans règle pour {nature} : {inconnus}")
        return sorted(roles, key=lambda r: self.regles[(nature, r)].ordre)

    def verifier_ordre(self, nature: Nature, roles: list[str], objet: str | None = None) -> list[Constat]:
        """Contrôle « ordre des conducteurs du symbole ≠ standard »."""
        connus = [r for r in roles if (nature, r) in self.regles]
        attendu = self.trier(nature, connus)
        if connus != attendu:
            return [
                erreur(
                    "conducteurs.ordre",
                    msg("conducteurs.ordre.ordre_lieu", liste=' → '.join(connus), liste2=' → '.join(attendu)),
                    objet,
                )
            ]
        return []

    def section(self, nature: Nature, courant: float) -> float:
        """Section par défaut (mm²) pour un courant (A), selon la règle rapide du standard."""
        regle = self.conducteurs.sections.get(nature)
        if regle is None:
            raise ErreurSection(f"aucune règle de section pour {nature}")
        return calculer_section(regle, courant)


def calculer_section(regle: RegleSection, courant: float) -> float:
    if courant <= 0:
        raise ErreurSection(f"courant invalide : {courant!r}")
    if regle.table is not None:
        for palier in sorted(regle.table, key=lambda p: p.i_max):
            if courant <= palier.i_max + 1e-9:
                return palier.section
        raise ErreurSection(
            f"courant {courant:g} A au-delà de la table (max {max(p.i_max for p in regle.table):g} A)"
        )
    sections = tuple(regle.sections_normalisees or SECTIONS_IEC60228)
    assert regle.formule is not None
    try:
        return float(evaluer(regle.formule, {"I": courant}, {"ceil_norm": lambda v: ceil_norm(v, sections)}))
    except ErreurExpression as exc:
        raise ErreurSection(str(exc)) from exc
