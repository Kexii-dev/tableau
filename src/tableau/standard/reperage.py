"""Repérage des appareils (IEC 81346 ou autre convention, selon le standard).

Le repère produit (`-K5`) est un attribut contrôlé, jamais une clé. Il ne dépend
pas du folio quand `politique_deplacement` vaut `conserve`.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from tableau.constats import Constat, avertissement, erreur, msg
from tableau.standard.gabarit import Gabarit, Jeton, Litteral
from tableau.standard.schema import LettreClasse, RegleReperage

# Motifs de lecture par défaut, selon le nom du jeton.
MOTIFS_REPERE = {
    "lettre": r"[A-Z]{1,3}",
    "n": r"[0-9]+",
    "blatt": r"[0-9]+",
    "seite": r"[0-9]+",
    "folio": r"[0-9]+",
    "colonne": r"[0-9]+",
}


@dataclass(frozen=True, slots=True)
class Repere:
    texte: str
    lettre: str
    n: int
    autres: dict[str, str]
    parent: str | None = None
    """Repère **subordonné** (IEC 81346, plusieurs niveaux de l'aspect produit : `-W1-X1`) : le repère du niveau au-dessus
    (`-W1`) ; `lettre` et `n` sont ceux du dernier niveau (`-X1`)."""
    marque: bool = False
    """Repère **marqué** « ? » (`-?F23`, « Nummerieren mit Merker "?" » du mode d'insertion d'EPLAN) : un repère à
    revoir, que la numérotation d'ensemble des repères (mode `manquants`) reprend."""


NIVEAUX_MAX = 32
"""Niveaux de sous-repères lus au plus (`-W1-X1` : deux niveaux) ; au-delà, le repère est hors syntaxe."""

CHIFFRES_MAX = 18
"""Chiffres d'un numéro de repère au plus (il tient dans un entier 64 bits) ; au-delà, le repère est hors syntaxe."""

LONGUEUR_MAX = 1000
"""Longueur d'un repère au plus ; au-delà, le repère est hors syntaxe (lecture bornée, quel que soit le texte reçu)."""

MARQUE = "?"
"""Marque d'un repère à revoir, juste après le préfixe produit (`-?F23`), comme le « Merker "?" » d'EPLAN."""


class Reperage:
    def __init__(self, regle: RegleReperage, lettres: Iterable[LettreClasse]) -> None:
        self.regle = regle
        self.lettres = {l.lettre: l for l in lettres}
        self.gabarit_produit = Gabarit(regle.syntaxe_produit)
        self.gabarit_renvoi = Gabarit(regle.syntaxe_renvoi)
        self.anciennes = {s.code: Gabarit(s.gabarit) for s in regle.syntaxes_anciennes}
        self._par_categorie: dict[str, str] = {}
        self._par_definition: dict[str, str] = {}
        for l in self.lettres.values():
            for c in l.categories_articles:
                self._par_categorie.setdefault(c, l.lettre)
            for d in l.definitions:
                self._par_definition.setdefault(d, l.lettre)

    # --- lecture et contrôle --------------------------------------------

    @staticmethod
    def _lire(gabarit: Gabarit, texte: str) -> Repere | None:
        valeurs = gabarit.lire(texte, MOTIFS_REPERE)
        if valeurs is None or "lettre" not in valeurs or "n" not in valeurs or len(valeurs["n"]) > CHIFFRES_MAX:
            return None
        autres = {k: v for k, v in valeurs.items() if k not in ("lettre", "n")}
        return Repere(texte, valeurs["lettre"], int(valeurs["n"]), autres)

    def lire(self, texte: str) -> Repere | None:
        """Repère d'appareil, ou repère subordonné (`-W1-X1` : chaque niveau suit la syntaxe, préfixe produit en tête)
        si le standard l'admet (`sous_reperes`). Un repère marqué « ? » (`-?F23`) se lit comme `-F23`, avec `marque`.
        Un repère démesuré (plus de `LONGUEUR_MAX` caractères, de `NIVEAUX_MAX` niveaux, ou un numéro de plus de
        `CHIFFRES_MAX` chiffres) est hors syntaxe : None."""
        if len(texte) > LONGUEUR_MAX:
            return None
        p = self.regle.prefixes.produit
        if p and p + MARQUE in texte:
            r = self.lire(texte.replace(p + MARQUE, p))
            return None if r is None else Repere(texte, r.lettre, r.n, r.autres, r.parent, True)
        r = self._lire(self.gabarit_produit, texte)
        if r is not None or not self.regle.sous_reperes:
            return r
        if not p or not self.regle.syntaxe_produit.startswith(p):
            return None
        i = texte.rfind(p)
        if i <= 0:
            return None
        parent, dernier = texte[:i], texte[i:]
        r = self._lire(self.gabarit_produit, dernier)
        if r is None:
            return None
        # Le parent est lu niveau par niveau, du dernier au premier (sans récursion : la profondeur est bornée).
        reste, niveaux = parent, 2
        while self._lire(self.gabarit_produit, reste) is None:
            j = reste.rfind(p)
            niveaux += 1
            if j <= 0 or niveaux > NIVEAUX_MAX or self._lire(self.gabarit_produit, reste[j:]) is None:
                return None
            reste = reste[:j]
        return Repere(texte, r.lettre, r.n, r.autres, parent)

    def sous_repere(self, parent: str, nom: str) -> str | None:
        """Repère subordonné de `nom` (`X1` ou `-X1`) sous `parent` (`-W1`) : `-W1-X1`, ou None si le standard ne
        l'admet pas ou que le résultat sort de la syntaxe."""
        if not self.regle.sous_reperes:
            return None
        p = self.regle.prefixes.produit
        texte = parent + (nom if nom.startswith(p) else p + nom)
        lu = self.lire(texte)
        return texte if lu is not None and lu.parent == parent else None

    def verifier(self, texte: str) -> list[Constat]:
        r = self.lire(texte)
        if r is None:
            return [erreur("reperage.syntaxe", msg("reperage.syntaxe.repere_hors", syntaxe_produit=self.regle.syntaxe_produit), texte)]
        if r.lettre not in self.lettres:
            return [erreur("reperage.lettre", msg("reperage.lettre", lettre=r.lettre), texte)]
        if r.marque:
            return [avertissement("reperage.marque", msg("reperage.marque"), texte)]
        return []

    def marquer(self, texte: str) -> str:
        """`-F23` → `-?F23` (dernier niveau d'un repère subordonné : `-W1-?X1`)."""
        p = self.regle.prefixes.produit
        i = texte.rfind(p) if p else -1
        return (texte[:i + len(p)] + MARQUE + texte[i + len(p):]) if i >= 0 else MARQUE + texte

    def jeton_prefixe(self) -> str | None:
        """Jeton de la syntaxe placé avant la lettre (`-{blatt}{lettre}{n}` : `blatt`), la « Vorziffer » d'EPLAN."""
        avant = self.regle.syntaxe_produit.split("{lettre}")[0]


        jetons = re.findall(r"\{(\w+)\}", avant)
        return jetons[-1] if jetons else None

    def verifier_lettre_categorie(self, texte: str, categorie: str) -> list[Constat]:
        r = self.lire(texte)
        attendue = self._par_categorie.get(categorie)
        if r is None or attendue is None or r.lettre == attendue:
            return []
        return [
            avertissement(
                "reperage.lettre_categorie",
                msg("reperage.lettre_categorie", lettre=r.lettre, categorie=categorie, attendue=attendue),
                texte,
            )
        ]

    def verifier_unicite(self, reperes: Iterable[str]) -> list[Constat]:
        vus: dict[str, int] = {}
        for t in reperes:
            vus[t] = vus.get(t, 0) + 1
        return [
            erreur("reperage.doublon", msg("reperage.doublon.repere_present_fois", n=n, portee_unicite=self.regle.portee_unicite), t)
            for t, n in vus.items()
            if n > 1
        ]

    # --- proposition -----------------------------------------------------

    def lettre_pour_categorie(self, categorie: str) -> str | None:
        return self._par_categorie.get(categorie)

    def lettre_pour_definition(self, code: str, type_: str | None = None) -> str | None:
        """Lettre affectée à une définition de fonction (par son code, sinon son type) dans la table des lettres."""
        return self._par_definition.get(code) or (self._par_definition.get(type_) if type_ else None)

    def formater(self, lettre: str, n: int, **autres: object) -> str:
        return self.gabarit_produit.formater({"lettre": lettre, "n": n, **autres})

    def jetons_manquants(self, autres: Mapping[str, object] | None = None) -> set[str]:
        """Jetons de la syntaxe produit, autres que la lettre et le compteur (folio `{blatt}`, colonne), sans valeur
        dans `autres` : un repère ne peut pas être proposé sans eux (`formater` lèverait `ErreurGabarit`)."""
        autres = autres or {}
        return {j for j in self.gabarit_produit.jetons_obligatoires - {"lettre", "n"}
                if autres.get(j) is None or autres.get(j) == ""}

    def proposer(self, lettre: str, existants: Iterable[str], **autres: object) -> str:
        """Prochain repère libre pour `lettre`, selon la politique de numérotation. Avec une syntaxe qui porte le folio
        (`-{blatt}{lettre}{n}`), le compteur est celui des repères du même folio (`autres`), comme EPLAN."""
        if lettre not in self.lettres:
            raise ValueError(f"lettre {lettre!r} absente de la table")
        existants = set(existants)
        pris = {r.n for t in existants if (r := self.lire(t)) is not None and r.lettre == lettre and r.parent is None
                and _memes_jetons(r.autres, autres)}
        n = _numero_libre(pris, self.regle.numerotation)
        while (nouveau := self.formater(lettre, n, **autres)) in existants:
            n += 1
        return nouveau

    # --- désignations ----------------------------------------------------

    def designation_complete(
        self, produit: str, fonction: str | None = None, emplacement: str | None = None
    ) -> str:
        p = self.regle.prefixes
        return "".join(
            [
                f"{p.fonction}{fonction}" if fonction else "",
                f"{p.emplacement}{emplacement}" if emplacement else "",
                produit,
            ]
        )

    def designation_point(self, produit: str, *marquages: str) -> str:
        """`-K5` + `A1` → `-K5:A1` ; `-A1` + `X4`, `I1` → `-A1:X4:I1`."""
        return produit + "".join(f"{self.regle.prefixes.borne}{m}" for m in marquages)

    def renvoi(self, folio: int | str, colonne: int | str | None) -> str:
        """Texte du renvoi (`/21.3`). Sans colonne (objet hors du cadre, comme EPLAN : « pas de colonne »), le jeton
        `{colonne}` tombe avec le séparateur littéral qui le précède : `/21`, `(21)` pour `({folio}.{colonne})`."""
        if colonne is None or colonne == "":
            elements: list = []
            for e in self.gabarit_renvoi.elements:
                if isinstance(e, Jeton) and e.nom == "colonne":
                    if len(elements) > 1 and isinstance(elements[-1], Litteral):
                        elements.pop()
                    continue
                elements.append(e)
            return self.gabarit_renvoi._formater(tuple(elements), {"folio": folio, "colonne": ""})
        return self.gabarit_renvoi.formater({"folio": folio, "colonne": colonne})

    # --- conversion des anciens repères ----------------------------------

    def convertir(self, anciens: Iterable[str], syntaxe: str) -> tuple[dict[str, str], list[Constat]]:
        """Convertit des repères d'une ancienne syntaxe (par exemple `21K5` → `-K5`).

        En cas de collision (`21K5` et `41K5`), le premier garde son numéro et les
        suivants reçoivent le prochain numéro libre : c'est une **proposition**,
        signalée par un avertissement, à valider par un humain.
        """
        if syntaxe not in self.anciennes:
            raise ValueError(f"syntaxe ancienne inconnue : {syntaxe!r}")
        gabarit = self.anciennes[syntaxe]
        correspondances: dict[str, str] = {}
        constats: list[Constat] = []
        lus: list[tuple[str, Repere]] = []
        for texte in anciens:
            r = self._lire(gabarit, texte)
            if r is None:
                constats.append(erreur("reperage.conversion", msg("reperage.conversion.repere_hors", syntaxe=syntaxe), texte))
                continue
            if r.lettre not in self.lettres:
                constats.append(
                    avertissement("reperage.conversion", msg("reperage.conversion.lettre_absente", lettre=r.lettre), texte)
                )
            lus.append((texte, r))

        pris: dict[str, set[int]] = {}
        for _, r in lus:
            pris.setdefault(r.lettre, set()).add(r.n)
        attribues: dict[str, set[int]] = {}
        for texte, r in lus:
            deja = attribues.setdefault(r.lettre, set())
            n = r.n
            if n in deja:
                n = _numero_libre(pris[r.lettre] | deja, "premier_libre")
                pris[r.lettre].add(n)
                nouveau = self.formater(r.lettre, n)
                constats.append(
                    avertissement(
                        "reperage.collision",
                        msg("reperage.collision", nouveau=nouveau),
                        texte,
                    )
                )
            deja.add(n)
            correspondances[texte] = self.formater(r.lettre, n)
        return correspondances, constats


def _memes_jetons(lus: Mapping[str, str], voulus: Mapping[str, object]) -> bool:
    """Le repère lu porte les mêmes jetons (folio…) que ceux voulus ; un jeton absent de la syntaxe ne compte pas."""
    for k, v in voulus.items():
        if k not in lus:
            continue
        a, b = str(lus[k]), str(v)
        if a != b and not (a.isdigit() and b.isdigit() and int(a) == int(b)):
            return False
    return True


def _numero_libre(pris: set[int], politique: str, debut: int = 1) -> int:
    if politique == "suivant_max":
        return max(pris, default=debut - 1) + 1
    n = debut
    while n in pris:
        n += 1
    return n
