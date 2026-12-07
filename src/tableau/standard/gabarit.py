"""Gabarits à jetons, utilisés par le repérage et le nom des potentiels.

Syntaxe :
- `{nom}` : jeton ;
- `{nom:02}` : jeton numérique complété par des zéros sur 2 chiffres au moins ;
- `[ ... ]` : partie optionnelle, omise si l'un de ses jetons est absent ;
- `\\{`, `\\}`, `\\[`, `\\]`, `\\\\` : caractères littéraux.

Exemple : `{fonction}-{reseau}-{site}[_{complement}]-{nr:02}`.

Un gabarit sait **formater** (valeurs → texte) et **lire** (texte → valeurs) ;
la lecture a besoin d'un motif (expression régulière) par jeton.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from functools import cached_property

NOM_JETON = re.compile(r"[a-z_][a-z0-9_]*")


class ErreurGabarit(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class Litteral:
    texte: str


@dataclass(frozen=True, slots=True)
class Jeton:
    nom: str
    largeur: int | None = None


@dataclass(frozen=True, slots=True)
class Optionnel:
    elements: tuple[Litteral | Jeton | Optionnel, ...]


Element = Litteral | Jeton | Optionnel


def _analyser(source: str) -> tuple[Element, ...]:
    pile: list[list[Element]] = [[]]
    tampon: list[str] = []
    i = 0

    def vider() -> None:
        if tampon:
            pile[-1].append(Litteral("".join(tampon)))
            tampon.clear()

    while i < len(source):
        c = source[i]
        if c == "\\":
            if i + 1 >= len(source):
                raise ErreurGabarit(f"échappement incomplet en fin de gabarit : {source!r}")
            tampon.append(source[i + 1])
            i += 2
            continue
        if c == "{":
            fin = source.find("}", i)
            if fin < 0:
                raise ErreurGabarit(f"accolade non fermée dans {source!r}")
            contenu = source[i + 1 : fin]
            nom, _, spec = contenu.partition(":")
            if not NOM_JETON.fullmatch(nom):
                raise ErreurGabarit(f"nom de jeton invalide {nom!r} dans {source!r}")
            largeur = None
            if spec:
                if not re.fullmatch(r"0\d+", spec):
                    raise ErreurGabarit(f"spécification {spec!r} invalide pour {{{nom}}} (attendu : 02, 03…)")
                largeur = int(spec)
            vider()
            pile[-1].append(Jeton(nom, largeur))
            i = fin + 1
            continue
        if c == "}":
            raise ErreurGabarit(f"accolade fermante isolée dans {source!r}")
        if c == "[":
            vider()
            pile.append([])
            i += 1
            continue
        if c == "]":
            if len(pile) == 1:
                raise ErreurGabarit(f"crochet fermant isolé dans {source!r}")
            vider()
            groupe = pile.pop()
            if not any(isinstance(e, (Jeton, Optionnel)) for e in groupe):
                raise ErreurGabarit(f"partie optionnelle sans jeton dans {source!r}")
            pile[-1].append(Optionnel(tuple(groupe)))
            i += 1
            continue
        tampon.append(c)
        i += 1

    if len(pile) != 1:
        raise ErreurGabarit(f"crochet non fermé dans {source!r}")
    vider()
    return tuple(pile[0])


def _jetons(elements: tuple[Element, ...]) -> list[Jeton]:
    resultat: list[Jeton] = []
    for e in elements:
        if isinstance(e, Jeton):
            resultat.append(e)
        elif isinstance(e, Optionnel):
            resultat.extend(_jetons(e.elements))
    return resultat


def _vide(valeur: object) -> bool:
    return valeur is None or valeur == ""


class Gabarit:
    def __init__(self, source: str) -> None:
        self.source = source
        self.elements = _analyser(source)
        noms = [j.nom for j in _jetons(self.elements)]
        doublons = {n for n in noms if noms.count(n) > 1}
        if doublons:
            raise ErreurGabarit(f"jeton répété {sorted(doublons)} dans {source!r}")

    def __repr__(self) -> str:
        return f"Gabarit({self.source!r})"

    @cached_property
    def jetons(self) -> dict[str, Jeton]:
        return {j.nom: j for j in _jetons(self.elements)}

    @cached_property
    def jetons_obligatoires(self) -> set[str]:
        return {e.nom for e in self.elements if isinstance(e, Jeton)}

    # --- formatage -------------------------------------------------------

    def formater(self, valeurs: Mapping[str, object]) -> str:
        manquants = {n for n in self.jetons_obligatoires if _vide(valeurs.get(n))}
        if manquants:
            raise ErreurGabarit(f"valeur manquante pour {sorted(manquants)} dans {self.source!r}")
        return self._formater(self.elements, valeurs)

    def _formater(self, elements: tuple[Element, ...], valeurs: Mapping[str, object]) -> str:
        morceaux: list[str] = []
        for e in elements:
            match e:
                case Litteral(texte=t):
                    morceaux.append(t)
                case Jeton(nom=n, largeur=w):
                    morceaux.append(_formater_valeur(valeurs[n], w))
                case Optionnel(elements=sous):
                    noms = {j.nom for j in _jetons(sous)}
                    if all(not _vide(valeurs.get(n)) for n in noms):
                        morceaux.append(self._formater(sous, valeurs))
        return "".join(morceaux)

    # --- lecture ---------------------------------------------------------

    def motif(self, motifs: Mapping[str, str], flags: int = 0) -> re.Pattern[str]:
        """Expression régulière complète ; `motifs` donne le motif de chaque jeton."""
        return re.compile(self._motif(self.elements, motifs), flags)

    def _motif(self, elements: tuple[Element, ...], motifs: Mapping[str, str]) -> str:
        parties: list[str] = []
        for e in elements:
            match e:
                case Litteral(texte=t):
                    parties.append(re.escape(t))
                case Jeton(nom=n, largeur=w):
                    m = motifs.get(n) or (rf"\d{{{w},}}" if w else r"[A-Za-z0-9]+")
                    parties.append(f"(?P<{n}>{m})")
                case Optionnel(elements=sous):
                    parties.append(f"(?:{self._motif(sous, motifs)})?")
        return "".join(parties)

    def lire(self, texte: str, motifs: Mapping[str, str], flags: int = 0) -> dict[str, str] | None:
        """Décompose `texte` selon le gabarit. Retourne None s'il ne correspond pas."""
        m = self.motif(motifs, flags).fullmatch(texte)
        if m is None:
            return None
        return {k: v for k, v in m.groupdict().items() if v is not None}


def _formater_valeur(valeur: object, largeur: int | None) -> str:
    if largeur is None:
        return str(valeur)
    if isinstance(valeur, bool):
        raise ErreurGabarit(f"valeur booléenne pour un jeton numérique : {valeur!r}")
    if isinstance(valeur, int):
        return f"{valeur:0{largeur}d}"
    texte = str(valeur)
    if texte.isdigit():
        return texte.zfill(largeur)
    raise ErreurGabarit(f"valeur non numérique {valeur!r} pour un jeton de largeur {largeur}")
