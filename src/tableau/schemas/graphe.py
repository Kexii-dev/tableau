"""Calcul des connexions et des potentiels (modèle §4, Connexion et Potentiel), sans base de données.

Entrées : les **bornes** (points de connexion des fonctions représentées), les
**jonctions** (nœuds et interruptions) et les **fils** saisis. Les interruptions de
même clé sont une seule jonction logique, même sur des folios différents.

Sorties :
- **potentiels** : composantes connexes du graphe des fils ; nom donné par une
  définition de potentiel, sinon `{tension} {source}` (gabarit du standard), sinon la
  clé d'une interruption ;
- **connexions** de borne à borne : un fil direct donne une connexion ; les bornes
  réunies par une jonction sont chaînées dans l'ordre de lecture du schéma (folio,
  puis de haut en bas, puis de gauche à droite), ou dans l'ordre que donne `ordonner`
  (ordre de câblage choisi au nœud : la chaîne garde alors son sens, de l'origine vers les cibles) ;
- **constats** : définitions contradictoires, clés d'interruption différentes sur un
  même potentiel.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Hashable, Iterable
from dataclasses import dataclass, field

from tableau.constats import Constat, avertissement, erreur, msg


@dataclass(frozen=True, slots=True)
class Borne:
    """Un point de connexion d'une fonction représentée (`-K1:A1`)."""

    id: Hashable
    designation: str
    appareil: str
    ordre: tuple
    """Clé d'ordre de lecture : (rang du folio, y, x)."""
    source: bool = False
    """Sortie d'une alimentation ou d'une protection : sert au nom automatique du potentiel."""


@dataclass(frozen=True, slots=True)
class DefPotentiel:
    nom: str | None = None
    nature: str | None = None
    role: str | None = None
    tension: str | None = None
    couleur: str | None = None
    section: float | None = None
    ou: str = ""


@dataclass
class Potentiel:
    numero: int
    bornes: list[Borne]
    nom: str | None = None
    nature: str | None = None
    role: str | None = None
    tension: str | None = None
    couleur: str | None = None
    section: float | None = None
    cles: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)

    @property
    def libelle(self) -> str:
        return self.nom or f"P{self.numero}"

    @property
    def designations(self) -> list[str]:
        """Désignations des bornes, sans doublon (les deux côtés d'une borne de passage n'en font qu'une)."""
        return list(dict.fromkeys(b.designation for b in self.bornes))

    @property
    def valeur_tension(self) -> tuple[float, str | None] | None:
        return lire_tension(self.tension or self.nom)


@dataclass(eq=False, slots=True)
class Connexion:
    """Connexion logique de borne à borne. Ses valeurs propres viennent des points de définition de
    liaison posés sur son chemin graphique ; la couleur et la section du potentiel sont le défaut."""

    a: Borne
    b: Borne
    potentiel: Potentiel
    type: str = "liaison"
    """`liaison` (née du schéma), `pont` (pont entre deux bornes d'un bornier : saisi et câblé, ou créé d'office depuis
    une liaison du schéma), `directe` (liaison directe sans fil entre deux bornes PE/PEN d'un même bornier, « direkte
    Verbindung » d'EPLAN) ou `barre` (liaison du schéma portée par une barre de phase : ni fil ni conducteur,
    `tableau.db.depot_barres`)."""
    pont: str | None = None
    """Type d'un pont (`fil` : câblé ; `a_vis` : à étrier), pour une connexion de type `pont`."""
    d_office: bool = False
    """Pont ou liaison directe créé d'office depuis une liaison du schéma entre deux bornes d'un même bornier
    (`tableau.db.depot_borniers.appliquer_ponts_d_office`, E-08-048)."""
    garder_fil: bool = False
    """Liaison gardée comme fil à câbler entre deux bornes d'un même bornier (point de définition de liaison
    `garder_fil`) : pas de pont créé d'office."""
    barre: str | None = None
    """Désignation de la barre de phase qui porte la connexion (`BP1`)."""
    numero: str | None = None
    type_conducteur: str | None = None
    section_alternative: str | None = None
    """Section ou diamètre alternatif (`14 AWG`), du point de définition de liaison."""
    paire: str | None = None
    """Indice de paire (Paarindex d'EPLAN), du point de définition de liaison : les connexions de même indice d'un câble
    prennent les conducteurs d'une même paire."""
    couleur_definie: str | None = None
    section_definie: float | None = None
    cable: str | None = None
    """Repère du câble dont un trait de définition coupe la connexion (`=A1+S01-W1`)."""
    conducteur: str | None = None
    """Désignation du conducteur de câble affecté (`BK`, `3`, `GNYE`)."""
    couleur_conducteur: str | None = None
    section_conducteur: float | None = None

    @property
    def cle(self) -> tuple[str, str]:
        return (self.a.designation, self.b.designation)

    @property
    def section_demandee(self) -> float | None:
        """Section du point de définition de liaison, à défaut du potentiel (sans le conducteur de câble)."""
        return self.section_definie if self.section_definie is not None else self.potentiel.section

    @property
    def couleur(self) -> str | None:
        """Couleur du conducteur de câble affecté, sinon du point de définition de liaison, sinon du potentiel."""
        return self.couleur_conducteur or self.couleur_definie or self.potentiel.couleur

    @property
    def section(self) -> float | None:
        return self.section_conducteur if self.section_conducteur is not None else self.section_demandee

    @property
    def texte(self) -> str:
        return f"{self.a.designation} → {self.b.designation}"


@dataclass
class ResultatGraphe:
    potentiels: list[Potentiel]
    connexions: list[Connexion]
    constats: list[Constat]
    potentiel_de: dict[Hashable, Potentiel]
    """Sommet (borne, nœud, clé d'interruption) → potentiel."""


_TENSION = re.compile(r"([+-]?\d+(?:[.,]\d+)?)\s*V\s*(AC|DC|UC)?", re.IGNORECASE)


def lire_tension(texte: str | None) -> tuple[float, str | None] | None:
    """`+24VDC` → (24, "DC") ; `230 V AC` → (230, "AC") ; `0VDC` → (0, "DC")."""
    if not texte:
        return None
    m = _TENSION.search(texte)
    if m is None:
        return None
    return abs(float(m.group(1).replace(",", "."))), (m.group(2) or "").upper() or None


class _Union:
    def __init__(self) -> None:
        self.parent: dict[Hashable, Hashable] = {}

    def trouver(self, x: Hashable) -> Hashable:
        self.parent.setdefault(x, x)
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def unir(self, a: Hashable, b: Hashable) -> None:
        ra, rb = self.trouver(a), self.trouver(b)
        if ra != rb:
            self.parent[rb] = ra


def calculer(
    bornes: Iterable[Borne],
    fils: Iterable[tuple[Hashable, Hashable]],
    definitions: Iterable[tuple[Hashable, DefPotentiel]] = (),
    cles: dict[Hashable, str] | None = None,
    nom_auto: Callable[[str, str], str] | None = None,
    liaisons: Iterable[tuple[Hashable, Hashable]] = (),
    ponts: Iterable[tuple[Hashable, Hashable]] = (),
    ordonner: Callable[[set[Hashable], set[Hashable]], list[Hashable] | None] | None = None,
) -> ResultatGraphe:
    """`fils` : paires d'extrémités ; une extrémité est l'`id` d'une borne ou celui d'une jonction.
    `definitions` : (extrémité d'un fil défini, définition). `cles` : jonction d'interruption → clé.
    `liaisons` : bornes reliées à l'intérieur d'un appareil (les deux côtés d'une borne de passage,
    un pont enfichable) : même potentiel, sans connexion de câblage.
    `ponts` : ponts câblés entre deux bornes : même potentiel et une connexion de type `pont`.
    `ordonner(jonctions, bornes)` : ordre de câblage des bornes d'un groupe de jonctions, ou `None` pour
    l'ordre de lecture."""
    bornes_par_id = {b.id: b for b in bornes}
    cles = dict(cles or {})
    u = _Union()
    for b in bornes_par_id:
        u.trouver(("b", b))
    # Interruptions de même clé : une seule jonction logique.
    def sommet(x: Hashable) -> Hashable:
        if x in bornes_par_id:
            return ("b", x)
        if x in cles:
            return ("i", cles[x])
        return ("j", x)

    fils = [(sommet(a), sommet(b)) for a, b in fils]
    ponts = [(a, b) for a, b in ponts if a in bornes_par_id and b in bornes_par_id]
    touches = {s for f in fils for s in f} | {("b", x) for p in ponts for x in p}
    for a, b in fils:
        u.unir(a, b)
    for a, b in ponts:
        u.unir(("b", a), ("b", b))
    for a, b in liaisons:
        if a in bornes_par_id and b in bornes_par_id:
            u.unir(sommet(a), sommet(b))
    definitions = [(sommet(x), d) for x, d in definitions]

    groupes: dict[Hashable, list[Hashable]] = {}
    for s in list(u.parent):
        groupes.setdefault(u.trouver(s), []).append(s)

    constats: list[Constat] = []
    potentiels: list[Potentiel] = []
    potentiel_de: dict[Hashable, Potentiel] = {}
    composantes = sorted(groupes.values(), key=lambda g: min((bornes_par_id[s[1]].ordre for s in g if s[0] == "b"), default=(9e9,)))
    for sommets in composantes:
        membres = [bornes_par_id[s[1]] for s in sommets if s[0] == "b"]
        if not any(s in touches for s in sommets):
            continue  # aucun fil : bornes non raccordées (même reliées dans un appareil), pas de potentiel
        p = Potentiel(len(potentiels) + 1, sorted(membres, key=lambda b: b.ordre))
        p.cles = sorted({s[1] for s in sommets if s[0] == "i"})
        p.sources = sorted({b.appareil for b in membres if b.source})
        racine = u.trouver(sommets[0])
        defs = [d for s, d in definitions if u.trouver(s) == racine]
        for champ in ("nom", "nature", "role", "tension", "couleur", "section"):
            valeurs = sorted({getattr(d, champ) for d in defs if getattr(d, champ) not in (None, "")}, key=str)
            if len(valeurs) > 1:
                constats.append(erreur("potentiel.contradiction", msg("potentiel.contradiction", champ=champ, liste=', '.join(map(str, valeurs))),
                                       ", ".join(sorted({d.ou for d in defs}))))
            if valeurs:
                setattr(p, champ, valeurs[0])
        if p.nom is None and p.tension and nom_auto is not None and p.sources:
            p.nom = nom_auto(p.tension, p.sources[0])
        if p.nom is None and p.cles:
            p.nom = p.cles[0]
        if len(p.cles) > 1:
            constats.append(avertissement("potentiel.cles", msg("potentiel.cles", liste=', '.join(p.cles)), p.libelle))
        potentiels.append(p)
        for s in sommets:
            potentiel_de[s[1] if s[0] != "i" else ("cle", s[1])] = p

    connexions = _connexions(fils, bornes_par_id, u, potentiel_de, ordonner)
    for a, b in ponts:
        x, y = sorted((bornes_par_id[a], bornes_par_id[b]), key=lambda b: b.ordre)
        connexions.append(Connexion(x, y, potentiel_de[x.id], "pont", pont="fil"))
    connexions.sort(key=lambda c: (c.potentiel.numero, c.a.ordre, c.b.ordre))
    return ResultatGraphe(potentiels, connexions, constats, potentiel_de)


def _connexions(fils, bornes_par_id, u, potentiel_de, ordonner=None) -> list[Connexion]:
    """Fil borne-borne → connexion ; bornes reliées par des jonctions → chaîne dans l'ordre de lecture (ou
    dans l'ordre choisi aux nœuds)."""
    vues: set[tuple] = set()
    connexions: list[Connexion] = []

    def ajouter(a: Borne, b: Borne, oriente: bool = False) -> None:
        if a.id == b.id:
            return
        cle = tuple(sorted((str(a.id), str(b.id))))
        if cle in vues:
            return
        vues.add(cle)
        if not oriente and b.ordre < a.ordre:
            a, b = b, a
        connexions.append(Connexion(a, b, potentiel_de[a.id]))

    # Groupes de jonctions reliées entre elles par des fils (sans passer par une borne).
    uj = _Union()
    for a, b in fils:
        for s in (a, b):
            if s[0] != "b":
                uj.trouver(s)
        if a[0] != "b" and b[0] != "b":
            uj.unir(a, b)
    attachees: dict[Hashable, set[Hashable]] = {}
    for a, b in fils:
        if a[0] == "b" and b[0] == "b":
            ajouter(bornes_par_id[a[1]], bornes_par_id[b[1]])
        elif a[0] == "b" or b[0] == "b":
            borne, jonction = (a, b) if a[0] == "b" else (b, a)
            attachees.setdefault(uj.trouver(jonction), set()).add(borne[1])
    membres: dict[Hashable, set[Hashable]] = {}
    if ordonner is not None:
        for s in list(uj.parent):
            membres.setdefault(uj.trouver(s), set()).add(s)
    for racine, groupe in attachees.items():
        ordre = ordonner(membres.get(racine, set()), groupe) if ordonner is not None else None
        chaine = [bornes_par_id[i] for i in ordre] if ordre else sorted((bornes_par_id[i] for i in groupe), key=lambda b: b.ordre)
        for x, y in zip(chaine, chaine[1:]):
            ajouter(x, y, bool(ordre))
    return sorted(connexions, key=lambda c: (c.potentiel.numero, c.a.ordre, c.b.ordre))
