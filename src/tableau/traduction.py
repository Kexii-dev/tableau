"""Dictionnaire de traduction (Übersetzung d'EPLAN) : le noyau, sans base ni fichier.

Un texte du schéma est saisi dans une langue ; le dictionnaire donne ses traductions dans les
autres langues du projet. La clé est le **texte source normalisé** (espaces compactés, casse
repliée) : « Moteur de pompe », « moteur de pompe » et « Moteur  de  pompe » sont la même entrée,
comme la recherche insensible à la casse du dictionnaire d'EPLAN.

Un dictionnaire est un ensemble d'entrées `(langue source, texte source) → {langue cible: texte}`.

**Segments**, comme le réglage « Segment » de la traduction d'EPLAN :

- `entree` (« Gesamter Eintrag ») : le texte entier est une seule clé ; un point n'y termine pas de phrase ;
- `phrase` (« Satz ») : le texte est découpé en phrases (`.`, `!` ou `?` suivi d'un espace ou d'un saut de
  ligne), chacune cherchée entière, sans repli sur les mots ;
- `mot` (« Wort ») : chaque phrase est cherchée entière, sinon mot par mot (coupure aux espaces, sauts de
  ligne et ponctuation, et aux séparateurs supplémentaires du réglage, `-` ou `/`) ; un mot sans chiffre ni
  lettre, ou un nombre, reste tel quel.

Un segment absent du dictionnaire laisse le texte **non traduit** (EPLAN laisse la phrase non traduite dès
qu'un mot manque) ; il va dans la liste des segments manquants, celle qu'on exporte pour la faire traduire.
Une phrase est aussi cherchée sans son signe de fin (« Satzendezeichen entfernen » d'EPLAN), remis ensuite.

**Textes non traduisibles**, comme EPLAN :

- une partie de texte entre doubles accolades (`{{+A1}} Moteur`, « Von der Übersetzung ausgeschlossen »
  d'EPLAN) est reprise telle quelle dans chaque traduction, sans les accolades ; un texte qui n'a rien
  d'autre à traduire (`{{SIMATIC S7-1500}}`) est non traduisible : ni traduit, ni signalé, ni exporté ;
- une entrée du dictionnaire marquée `ne_pas_traduire` (liste « Nicht zu übersetzende Wörter » d'EPLAN) est
  reprise telle quelle dans toutes les langues et n'est jamais un segment manquant.

Les accolades ne s'affichent pas : `affichable` les retire (dessin, rapports, PDF).

**Casse**, comme les réglages de la traduction d'EPLAN :

- « Gross-/Kleinschreibung beachten » (`casse`, désactivé par défaut) : un segment n'est trouvé que si sa casse est
  celle de l'entrée du dictionnaire ; sans, la recherche ignore la casse (plus de mots trouvés) ;
- casse de la sortie (`sortie`) : `dictionnaire` (défaut : celle des traductions du dictionnaire), `majuscules`,
  `minuscules`, ou `initiale` (première lettre de chaque traduction en majuscule). Les parties `{{…}}` et les mots à
  ne pas traduire restent tels quels.

**Mots-clés à paramètre**, comme EPLAN : une entrée dont le texte source porte des paramètres `%0`, `%1`… (« Moteur
%0 », « Borne à %0 points ») vaut pour tout texte où un nombre tient la place de chaque paramètre (« Moteur 3 » →
« Motor 3 ») ; le nombre (entier ou décimal, virgule ou point) est repris à la place du même paramètre dans la
traduction. L'entrée exacte (« Moteur 3 ») passe avant ; entre plusieurs entrées à paramètre, la plus précise (le plus
de texte fixe). Un segment de plus de 10 chiffres garde ses chiffres (aucun paramètre), comme EPLAN. La liste des
segments manquants exporte « Moteur %0 » pour « Moteur 3 » et « Moteur 4 » (`gabarit_parametres`).
"""

from __future__ import annotations

import csv
import io
import re
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass, field

COLONNE_LANGUE = "langue"
COLONNE_SOURCE = "texte"
SEGMENTS = ("entree", "phrase", "mot")
"""Réglage « Segment » de la traduction d'EPLAN : entrée entière, phrase, mot."""
EXCLUSION = re.compile(r"\{\{(.*?)\}\}", re.S)
"""Partie de texte exclue de la traduction (`{{…}}`)."""
FIN_DE_PHRASE = re.compile(r"(?<=[.!?])\s+")
SIGNES_FIN = ".!?"
PONCTUATION = ",;:.!?()[]\"«»"
CASSES_SORTIE = ("dictionnaire", "majuscules", "minuscules", "initiale")
"""Casse des textes traduits, comme EPLAN : celle du dictionnaire, tout en majuscules, en minuscules, initiale."""
PARAMETRE = re.compile(r"%(\d{1,2})")
"""Paramètre d'un mot-clé du dictionnaire (`%0`, `%1`… ; EPLAN en admet jusqu'à 100)."""
NOMBRE = re.compile(r"\d+(?:[.,]\d+)?")
"""Nombre qui tient la place d'un paramètre : entier ou décimal (virgule ou point)."""
CHIFFRES_MAX = 10
"""Au-delà de 10 chiffres dans un segment, ses chiffres restent tels quels (pas de paramètre), comme EPLAN."""


def a_parametres(texte: str) -> bool:
    """Texte source d'un mot-clé à paramètre (`Moteur %0`)."""
    return bool(PARAMETRE.search(texte))


def _chiffres(texte: str) -> int:
    return sum(c.isdigit() for c in texte)


def gabarit_parametres(texte: str) -> tuple[str, list[str]]:
    """`("Moteur %0", ["3"])` pour « Moteur 3 » : les nombres remplacés par des paramètres, dans l'ordre, comme la liste
    des mots manquants exportée par EPLAN. Sans nombre, ou au-delà de `CHIFFRES_MAX` chiffres : le texte tel quel."""
    valeurs = NOMBRE.findall(texte)
    if not valeurs or _chiffres(texte) > CHIFFRES_MAX:
        return texte, []
    n = iter(range(len(valeurs)))
    return NOMBRE.sub(lambda _m: f"%{next(n)}", texte), valeurs


def remplir_parametres(texte: str, valeurs: dict[str, str]) -> str:
    """Les paramètres `%n` d'une traduction remplacés par les nombres lus (un paramètre inconnu reste tel quel)."""
    return PARAMETRE.sub(lambda m: valeurs.get(m.group(1), m.group(0)), texte)


def _motif_parametres(source: str) -> str:
    """Expression régulière d'un mot-clé à paramètre : texte fixe littéral (espaces souples), chaque `%n` un nombre ; un
    même paramètre répété doit valoir le même nombre."""
    def fixe(t: str) -> str:
        return r"\s+".join(re.escape(x) for x in t.split(" "))

    motif, vus, debut = [], set(), 0
    for m in PARAMETRE.finditer(source):
        motif.append(fixe(source[debut:m.start()]))
        n = m.group(1)
        motif.append(f"(?P=p{n})" if n in vus else f"(?P<p{n}>{NOMBRE.pattern})")
        vus.add(n)
        debut = m.end()
    motif.append(fixe(source[debut:]))
    return "".join(motif)


def _espaces(texte: str) -> str:
    return unicodedata.normalize("NFC", " ".join(texte.split()))


def normaliser(texte: str) -> str:
    """Clé d'un texte source : espaces compactés, casse repliée, forme Unicode NFC."""
    return unicodedata.normalize("NFC", " ".join(texte.split())).casefold()


def affichable(texte: str | None) -> str | None:
    """Texte tel qu'il s'affiche : les parties exclues de la traduction sans leurs accolades."""
    return EXCLUSION.sub(r"\1", texte) if texte and "{{" in texte else texte


def morceaux(texte: str) -> list[tuple[str, bool]]:
    """`(morceau, exclu)` dans l'ordre : parties à traduire et parties exclues (sans accolades)."""
    resultat: list[tuple[str, bool]] = []
    debut = 0
    for m in EXCLUSION.finditer(texte):
        if m.start() > debut:
            resultat.append((texte[debut:m.start()], False))
        resultat.append((m.group(1), True))
        debut = m.end()
    if debut < len(texte):
        resultat.append((texte[debut:], False))
    return resultat


def _a_traduire(t: str) -> bool:
    return any(c.isalpha() for c in t)


def non_traduisible(texte: str | None) -> bool:
    """Texte entièrement exclu de la traduction : rien à traduire hors des `{{…}}`."""
    return bool(texte) and "{{" in texte and not any(_a_traduire(m) for m, exclu in morceaux(texte) if not exclu)


@dataclass(frozen=True, slots=True)
class Entree:
    langue: str
    """Langue du texte source."""
    source: str
    textes: dict[str, str]
    """Langue cible → texte traduit."""
    ne_pas_traduire: bool = False
    """Mot à ne pas traduire (« Nicht zu übersetzende Wörter » d'EPLAN) : repris tel quel dans toutes les langues."""

    @property
    def cle(self) -> str:
        return normaliser(self.source)


@dataclass(frozen=True, slots=True)
class Resultat:
    """Traduction d'un texte dans une langue : `texte` (`None` si un segment manque) et segments manquants."""

    texte: str | None
    manquants: tuple[str, ...] = ()


@dataclass
class Dictionnaire:
    """Entrées indexées par `(langue source, clé normalisée)`."""

    entrees: dict[tuple[str, str], Entree] = field(default_factory=dict)
    casse: bool = False
    """Respecter la casse (« Gross-/Kleinschreibung beachten » d'EPLAN) : sinon, la recherche l'ignore."""
    sortie: str = "dictionnaire"
    """Casse des traductions (`CASSES_SORTIE`)."""
    _parametres: dict[str, list[tuple[re.Pattern, int, Entree]]] | None = field(default=None, repr=False, compare=False)
    """Mots-clés à paramètre par langue source : (motif, longueur du texte fixe, entrée), le plus précis d'abord."""

    @classmethod
    def depuis(cls, entrees: Iterable[Entree]) -> Dictionnaire:
        d = cls()
        for e in entrees:
            d.entrees.setdefault((e.langue, e.cle), e)
        return d

    def __len__(self) -> int:
        return len(self.entrees)

    def langues(self) -> list[str]:
        vues: set[str] = set()
        for (langue, _), e in self.entrees.items():
            vues.add(langue)
            vues |= set(e.textes)
        return sorted(vues)

    def chercher(self, texte: str, langue: str) -> Entree | None:
        e = self.entrees.get((langue, normaliser(texte)))
        if e is not None and self.casse and _espaces(e.source) != _espaces(texte):
            return None  # même mot, autre casse : pas trouvé quand la casse compte
        return e

    def _index_parametres(self) -> dict[str, list[tuple[re.Pattern, int, Entree]]]:
        if self._parametres is None:
            index: dict[str, list[tuple[re.Pattern, int, Entree]]] = {}
            drapeaux = 0 if self.casse else re.IGNORECASE
            for (langue, _), e in self.entrees.items():
                source = _espaces(e.source)
                if a_parametres(source):
                    fixe = len(PARAMETRE.sub("", source))
                    index.setdefault(langue, []).append((re.compile(_motif_parametres(source), drapeaux), fixe, e))
            for liste in index.values():
                liste.sort(key=lambda x: -x[1])
            self._parametres = index
        return self._parametres

    def chercher_parametres(self, texte: str, langue: str) -> tuple[Entree, dict[str, str]] | None:
        """Mot-clé à paramètre qui vaut pour `texte` (« Moteur %0 » pour « Moteur 3 ») et les nombres lus (`{"0": "3"}`) ;
        `None` sans nombre, au-delà de `CHIFFRES_MAX` chiffres ou sans mot-clé qui convienne."""
        if not any(c.isdigit() for c in texte) or _chiffres(texte) > CHIFFRES_MAX:
            return None
        cherche = _espaces(texte)
        for motif, _fixe, e in self._index_parametres().get(langue, ()):
            m = motif.fullmatch(cherche)
            if m is not None:
                return e, {k[1:]: v for k, v in m.groupdict().items()}
        return None

    def trouve(self, texte: str, langue: str) -> Entree | None:
        """L'entrée exacte, sinon le mot-clé à paramètre qui vaut pour le texte."""
        e = self.chercher(texte, langue)
        if e is None and (p := self.chercher_parametres(texte, langue)) is not None:
            e = p[0]
        return e

    def regle(self, casse: bool = False, sortie: str = "dictionnaire") -> Dictionnaire:
        """Le même dictionnaire avec les réglages de casse donnés (les entrées sont partagées)."""
        if sortie not in CASSES_SORTIE:
            raise ValueError(f"casse de sortie {sortie!r} : {', '.join(CASSES_SORTIE)}")
        return Dictionnaire(self.entrees, bool(casse), sortie)

    def _casse(self, texte: str) -> str:
        if self.sortie == "majuscules":
            return texte.upper()
        if self.sortie == "minuscules":
            return texte.lower()
        return texte

    # --- traduction par segments ---------------------------------------------------------------

    def _cle(self, texte: str, langue: str, cible: str, fin: bool) -> str | None:
        """Traduction d'un segment ; `fin` : chercher aussi sans le signe de fin de phrase, remis ensuite."""
        e = self.chercher(texte, langue)
        if e is not None:
            return texte if e.ne_pas_traduire else self._casse(e.textes.get(cible) or "") or None
        if (p := self.chercher_parametres(texte, langue)) is not None:
            e, valeurs = p
            if e.ne_pas_traduire:
                return texte
            return self._casse(remplir_parametres(e.textes.get(cible) or "", valeurs)) or None
        if fin and len(texte) > 1 and texte[-1] in SIGNES_FIN:
            r = self._cle(texte[:-1].rstrip(), langue, cible, False)
            return r + texte[-1] if r is not None else None
        return None

    def _mots(self, phrase: str, langue: str, cible: str, separateurs: str) -> tuple[str | None, list[str]]:
        coupures = re.escape(PONCTUATION + separateurs)
        sortie, manquants = [], []
        for jeton in re.split(rf"(\s+|[{coupures}])", phrase):
            if not jeton or jeton.isspace() or not _a_traduire(jeton) or jeton in separateurs:
                sortie.append(jeton)
                continue
            r = self._cle(jeton, langue, cible, False)
            if r is None:
                manquants.append(jeton)
            sortie.append(r or jeton)
        return (None if manquants else "".join(sortie)), manquants

    def traduire_texte(self, source: str, langue: str, cible: str, segment: str = "entree",
                       separateurs: str = "") -> Resultat:
        """Traduit `source` (langue `langue`) en `cible`, segment par segment ; les parties `{{…}}` restent."""
        sortie: list[str] = []
        manquants: list[str] = []
        for texte, exclu in morceaux(source):
            if exclu or not _a_traduire(texte):
                sortie.append(texte)
                continue
            coeur = texte.strip()
            avant, apres = texte[:len(texte) - len(texte.lstrip())], texte[len(texte.rstrip()):]
            if segment == "entree":
                r = self._cle(coeur, langue, cible, True)
                if r is None:
                    manquants.append(coeur)
                sortie.append(avant + (r or coeur) + apres)
                continue
            phrases = FIN_DE_PHRASE.split(coeur)
            blancs = FIN_DE_PHRASE.findall(coeur) + [""]
            traduit = []
            for phrase, blanc in zip(phrases, blancs, strict=True):
                r = self._cle(phrase, langue, cible, True) if _a_traduire(phrase) else phrase
                if r is None and segment == "mot":
                    r, absents = self._mots(phrase, langue, cible, separateurs)
                    manquants += absents
                elif r is None:
                    manquants.append(phrase)
                traduit.append((r or phrase) + blanc)
            sortie.append(avant + "".join(traduit) + apres)
        if manquants:
            return Resultat(None, tuple(dict.fromkeys(manquants)))
        texte = "".join(sortie)
        if self.sortie == "initiale":  # première lettre de la traduction en majuscule (hors partie exclue)
            premier = next((m for m in morceaux(source) if m[0].strip()), None)
            if premier is not None and not premier[1]:
                i = next((k for k, ch in enumerate(texte) if ch.isalpha()), None)
                if i is not None:
                    texte = texte[:i] + texte[i].upper() + texte[i + 1:]
        return Resultat(texte)

    def traduire(self, textes: dict[str, str], langue_source: str, langues: Iterable[str],
                 segment: str = "entree", separateurs: str = "") -> dict[str, str]:
        """Complète un texte multilingue : les langues déjà remplies ne sont jamais écrasées.

        Renvoie les seules traductions **ajoutées** (vide si rien n'est trouvé)."""
        return self.completer(textes, langue_source, langues, segment, separateurs)[0]

    def completer(self, textes: dict[str, str], langue_source: str, langues: Iterable[str],
                  segment: str = "entree", separateurs: str = "") -> tuple[dict[str, str], list[str]]:
        """Comme `traduire`, avec les segments manquants (sans doublon, dans l'ordre)."""
        source = textes.get(langue_source)
        if not source or non_traduisible(source):
            return {}, []
        ajouts: dict[str, str] = {}
        manquants: dict[str, None] = {}
        for cible in langues:
            if cible == langue_source or textes.get(cible):
                continue
            r = self.traduire_texte(source, langue_source, cible, segment, separateurs)
            if r.texte is not None:
                ajouts[cible] = r.texte
            manquants.update(dict.fromkeys(r.manquants))
        return ajouts, list(manquants)

    def connues(self, segment: str, langue: str) -> dict[str, str]:
        """Traductions connues d'un segment, cherché aussi sans son signe de fin de phrase (remis ensuite)."""
        e = self.chercher(segment, langue)
        if e is not None:
            return {c: v for c, v in e.textes.items() if v}
        if (p := self.chercher_parametres(segment, langue)) is not None:
            return {c: remplir_parametres(v, p[1]) for c, v in p[0].textes.items() if v}
        if len(segment) > 1 and segment[-1] in SIGNES_FIN:
            return {c: v + segment[-1] for c, v in self.connues(segment[:-1].rstrip(), langue).items()}
        return {}

    def segments(self, source: str, langue: str, segment: str = "entree", separateurs: str = "") -> list[str]:
        """Segments d'un texte tels qu'EPLAN les met dans la liste des mots manquants (parties exclues et mots
        à ne pas traduire laissés de côté)."""
        resultat: list[str] = []
        for texte, exclu in morceaux(source):
            if exclu or not _a_traduire(texte):
                continue
            coeur = texte.strip()
            if segment == "entree":
                resultat.append(coeur)
                continue
            for phrase in FIN_DE_PHRASE.split(coeur):
                if not _a_traduire(phrase):
                    continue
                if segment == "phrase" or self.trouve(phrase, langue) is not None:
                    resultat.append(phrase)
                    continue
                coupures = re.escape(PONCTUATION + separateurs)
                resultat += [j for j in re.split(rf"\s+|[{coupures}]", phrase) if j and _a_traduire(j)]
        return [s for s in dict.fromkeys(resultat)
                if not ((e := self.trouve(s, langue)) is not None and e.ne_pas_traduire)]


# --- export et import csv (comme l'export/import du dictionnaire d'EPLAN) ---------------------


def exporter_csv(lignes: Iterable[tuple[str, str, dict[str, str]]], langues: Iterable[str],
                 delimiteur: str = ";") -> str:
    """csv à traduire : `langue;texte;<langue cible>…`, une ligne par texte source.

    `lignes` donne `(langue source, texte source, traductions connues)`."""
    cibles = list(langues)
    sortie = io.StringIO()
    ecrivain = csv.writer(sortie, delimiter=delimiteur, lineterminator="\n")
    ecrivain.writerow([COLONNE_LANGUE, COLONNE_SOURCE, *cibles])
    for langue, source, connues in lignes:
        ecrivain.writerow([langue, _cellule(source), *(_cellule(connues.get(c, "")) for c in cibles)])
    return sortie.getvalue()


_FORMULE = ("=", "+", "-", "@", "\t", "\r")
"""Débuts de cellule qu'un tableur prend pour une formule (« -K1 », « =HYPERLINK(…) »)."""


def _comme_formule(texte: str) -> bool:
    """Vrai si le texte, apostrophes de tête mises à part, commence comme une formule (`=x`, `'=x`, `''-K1`…)."""
    return texte.lstrip("'").startswith(_FORMULE)


def _cellule(texte: str) -> str:
    """Texte écrit dans le csv : précédé d'une apostrophe s'il commence comme une formule, pour que le tableur
    l'affiche tel quel au lieu de l'évaluer (injection de formule) ; `importer_csv` retire cette apostrophe.

    Un texte qui porte déjà des apostrophes devant le signe de formule (`'=x`) en reçoit une de plus (`''=x`) :
    l'import n'en retire qu'une, l'aller-retour est exact."""
    return f"'{texte}" if _comme_formule(texte) else texte


def _lire_cellule(texte: str) -> str:
    texte = texte.strip()
    return texte[1:] if texte.startswith("'") and _comme_formule(texte[1:]) else texte


class ErreurDictionnaire(ValueError):
    pass


def importer_csv(contenu: str, delimiteur: str | None = None) -> list[Entree]:
    """Lit un csv d'export complété. Les colonnes après `texte` sont les langues cibles ;
    une cellule vide est ignorée (le texte reste à traduire)."""
    if delimiteur is None:
        premiere = contenu.splitlines()[0] if contenu.strip() else ""
        delimiteur = ";" if premiere.count(";") >= premiere.count(",") else ","
    lecteur = csv.reader(io.StringIO(contenu), delimiter=delimiteur)
    try:
        return _lire_entrees(lecteur)
    except csv.Error as exc:  # cellule au-delà de la limite du module csv (131 072 caractères)…
        raise ErreurDictionnaire(f"ligne {lecteur.line_num} : csv illisible ({exc})") from exc


def _lire_entrees(lecteur) -> list[Entree]:
    try:
        entete = [c.strip().lstrip("﻿") for c in next(lecteur)]
    except StopIteration as exc:
        raise ErreurDictionnaire("fichier vide") from exc
    if len(entete) < 3 or entete[0] != COLONNE_LANGUE or entete[1] != COLONNE_SOURCE:
        raise ErreurDictionnaire(
            f"en-tête attendu : {COLONNE_LANGUE};{COLONNE_SOURCE};<langue>… (lu : {';'.join(entete)})")
    cibles = entete[2:]
    entrees: list[Entree] = []
    for n, ligne in enumerate(lecteur, start=2):
        if not any(c.strip() for c in ligne):
            continue
        if len(ligne) < 2:
            raise ErreurDictionnaire(f"ligne {n} : deux colonnes au moins attendues")
        langue, source = ligne[0].strip(), _lire_cellule(ligne[1])
        if not langue or not source:
            raise ErreurDictionnaire(f"ligne {n} : langue et texte source obligatoires")
        textes = {c: _lire_cellule(ligne[i + 2]) for i, c in enumerate(cibles)
                  if i + 2 < len(ligne) and ligne[i + 2].strip()}
        entrees.append(Entree(langue, source, textes))
    return entrees


MODES_EXISTANTES = ("completer", "ecraser", "garder")
"""Traductions déjà présentes à l'import (« Vorhandene Übersetzungen » d'EPLAN) : `completer` (défaut : les langues du
fichier remplacent les mêmes langues, les autres restent), `ecraser` (toutes les langues du mot-clé, même absentes du
fichier, sont remplacées par celles du fichier), `garder` (une traduction présente n'est jamais changée ; seules les
langues manquantes sont ajoutées)."""


@dataclass
class BilanImport:
    ajoutees: int = 0
    completees: int = 0
    ignorees: int = 0
    """Mots-clés nouveaux laissés de côté (`nouvelles=False`)."""


def fusionner_import(existantes: dict[tuple[str, str], dict], entrees: Iterable[Entree], nouvelles: bool = True,
                     mode: str = "completer") -> BilanImport:
    """Verse les `entrees` lues d'un csv dans `existantes` (`(langue, clé)` → `{"langue", "source", "textes"}`, modifié
    sur place), comme les options d'import du dictionnaire d'EPLAN : « Neue Übersetzungen anhängen » (`nouvelles`) et
    le traitement des traductions présentes (`mode`, `MODES_EXISTANTES`)."""
    if mode not in MODES_EXISTANTES:
        raise ErreurDictionnaire(f"mode {mode!r} : {', '.join(MODES_EXISTANTES)}")
    bilan = BilanImport()
    for e in entrees:
        if not e.textes:
            continue
        cle = (e.langue, e.cle)
        if cle in existantes:
            avant = dict(existantes[cle].get("textes") or {})
            if mode == "ecraser":
                apres = dict(e.textes)
            elif mode == "garder":
                apres = {**e.textes, **{k: v for k, v in avant.items() if v}}
            else:
                apres = {**avant, **e.textes}
            if apres != avant:
                existantes[cle]["textes"] = apres
                bilan.completees += 1
        elif nouvelles:
            existantes[cle] = {"langue": e.langue, "source": e.source, "textes": dict(e.textes)}
            bilan.ajoutees += 1
        else:
            bilan.ignorees += 1
    return bilan


__all__ = ["EXCLUSION", "MODES_EXISTANTES", "PARAMETRE", "SEGMENTS", "BilanImport", "Dictionnaire", "Entree",
           "ErreurDictionnaire", "Resultat", "a_parametres", "affichable", "exporter_csv", "fusionner_import",
           "gabarit_parametres", "importer_csv", "morceaux", "non_traduisible", "normaliser",
           "remplir_parametres"]
