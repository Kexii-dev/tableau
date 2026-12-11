"""Nomenclature calculée (rapport « liste d'articles » d'EPLAN).

Une **position** est une fonction principale portant des articles (`-K1`, `-X1:3`, la définition de
bornier `-X1` et ses accessoires, la définition de câble `-W1`), ou un pont de bornes portant un
article (`-X1:1/2`). Elle donne une ligne par article, puis une ligne par composant d'un ensemble et
par accessoire de la liste fixe de l'article. Un **câble** se compte en mètres, comme dans EPLAN :
quantité = longueur du câble (`proprietes["longueur"]`) × quantité de l'article, unité `m` ; un **câble
confectionné** (longueur fixe, fiches comprises) se compte à la pièce, et ses fiches ne comptent pas à part
(EPLAN : les fiches du module « In Stückliste unterdrücken »). Les objets
d'implantation portant un article (pages d'implantation) sont aussi des positions, repérées par la structure
de leur page et leur désignation (`=A1+S01 R1`) : un rail ou une goulotte en mètres (sa longueur), une
plaque de montage ou une armoire à la pièce. Les **fournitures** (articles du projet sans appareil, « Projektartikel »
d'EPLAN, `tableau.db.depot_fournitures`) ferment la nomenclature : une position par fourniture, sans repère
(`fourniture` vrai), avec sa structure de rattachement s'il y en a une et sa remarque (`remarque`), à la pièce, ou en
mètres pour un article de câble, de rail, de goulotte ou de barre (`depot_fournitures.unite_fourniture`). La
nomenclature du projet entier les compte toutes ; celle d'une structure (`+S01`) compte les fournitures rattachées à
cette structure ou à un de ses niveaux inférieurs (même règle que les appareils), pas celles du projet entier.
`regrouper` additionne les quantités par article (liste d'articles récapitulative).

**Numéro de position** (« Positionsnummer » d'EPLAN, colonne `numero_position`) : sans numérotation enregistrée,
1, 2, 3… dans l'ordre de la nomenclature, le même numéro pour un même article (« gleiche Nummer für gleiche Geräte »
d'EPLAN). `numeroter_positions` est le dialogue « Positionsnummerierung » d'EPLAN : valeur de départ, pas, même
numéro pour un même article (sinon un numéro par repère et article), reprise de la numérotation à chaque structure
(complète, `=` ou `+`), tout renuméroter ou seulement les positions sans numéro, aperçu (`simuler`) et numéros saisis
à la main (`numeros`, la colonne cible modifiable de l'aperçu d'EPLAN). Les numéros attribués sont enregistrés dans
`Projet.positions` (clé de position → numéro) : une position ajoutée ensuite reçoit, au calcul, le premier numéro libre
de son groupe (départ, puis pas, en passant les numéros pris) ; `effacer_positions` revient aux numéros calculés.

Rien n'est stocké : la nomenclature se recalcule depuis les appareils.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy.orm import Session

from tableau.constats import Constat, avertissement, dans_les_langues, msg
from tableau.db.bibliotheque import Article, OffreFournisseur, StatutOffre
from tableau.db.depot_bibliotheque import article_par_cle
from tableau.db.depot import ErreurDepot
from tableau.db.projets import Appareil, Projet, codes_dans_structure, dans_structure, structure_de, texte_structure


def texte_langue(textes: dict[str, str] | None, langue: str, defaut: str | None = None) -> str | None:
    """Texte multilingue dans la langue voulue, sinon la langue par défaut, sinon la première ; tel qu'il
    s'affiche (parties exclues de la traduction sans leurs accolades `{{…}}`, comme EPLAN)."""
    from tableau.traduction import affichable

    if not textes:
        return None
    return affichable(dans_les_langues(textes, langue, defaut))


@dataclass
class LigneNomenclature:
    structure: str
    repere: str
    type: str
    """`article`, `composant` (d'un ensemble) ou `accessoire`."""
    quantite: float
    unite: str | None = None
    """`m` pour un câble (quantité = longueur) ; vide : pièces."""
    article: str | None = None
    fabricant: str | None = None
    fabricant_nom: str | None = None
    fabricant_court: str | None = None
    reference: str | None = None
    designation: str | None = None
    categorie: str | None = None
    version_article: int | None = None
    identifiants: dict[str, str] = field(default_factory=dict)
    libelle: str | None = None
    """Libellé de l'appareil."""
    proprietes: dict[str, Any] = field(default_factory=dict)
    """Propriétés libres de l'appareil."""
    fournisseur: str | None = None
    fournisseur_nom: str | None = None
    fournisseur_court: str | None = None
    reference_fournisseur: str | None = None
    prix: float | None = None
    devise: str | None = None
    abandonne: bool = False
    """Article abandonné (« Auslaufartikel » d'EPLAN)."""
    remplacant: str | None = None
    """Article de remplacement d'un article abandonné."""
    numero_position: int | None = None
    """Numéro de position (« Positionsnummer » d'EPLAN) : le même pour un même article."""
    rang: int = 1
    """Rang de la ligne dans sa position (1 = première)."""
    nb_lignes_position: int = 1
    fourniture: bool = False
    """Article du projet sans appareil (colonne « Projektartikel » d'EPLAN) : pas de repère."""
    remarque: str | None = None
    """Remarque libre de la fourniture (« à livrer en vrac ») ; vide pour les autres lignes."""
    reperes: list[str] = field(default_factory=list)

    @property
    def premiere(self) -> bool:
        return self.rang == 1

    @property
    def montant(self) -> float | None:
        return None if self.prix is None else round(self.prix * self.quantite, 4)

    def en_dict(self) -> dict[str, Any]:
        d = {k: getattr(self, k) for k in self.__dataclass_fields__}
        d.update(premiere=self.premiere, composee=self.nb_lignes_position > 1, montant=self.montant,
                 reperes=", ".join(self.reperes) or self.repere)
        return d


@dataclass
class Nomenclature:
    lignes: list[LigneNomenclature]
    constats: list[Constat]

    def totaux(self) -> dict[str, float]:
        t: dict[str, float] = {}
        for l in self.lignes:
            if l.article:
                t[l.article] = t.get(l.article, 0) + l.quantite
        return dict(sorted(t.items()))


def _offre(article: Article) -> OffreFournisseur | None:
    actives = sorted((o for o in article.offres if o.statut == StatutOffre.ACTIVE), key=lambda o: o.fournisseur.code)
    return actives[0] if actives else None


def _ligne(base: dict[str, Any], article: Article, quantite: float, type_: str, langue: str, defaut: str) -> LigneNomenclature:
    l = LigneNomenclature(quantite=quantite, type=type_, **base)
    l.article, l.fabricant, l.fabricant_nom, l.reference = article.cle, article.fabricant.code, article.fabricant.nom, article.reference
    l.fabricant_court = article.fabricant.code_court or article.fabricant.nom
    l.designation = texte_langue(article.designation, langue, defaut)
    l.categorie, l.version_article = article.categorie, article.version
    l.abandonne, l.remplacant = bool(article.abandonne), article.remplacant
    for i in article.identifiants:
        l.identifiants.setdefault(i.schema, i.valeur)
    offre = _offre(article)
    if offre is not None:
        l.fournisseur, l.fournisseur_nom = offre.fournisseur.code, offre.fournisseur.nom
        l.fournisseur_court = offre.fournisseur.code_court or offre.fournisseur.nom
        l.reference_fournisseur, l.prix, l.devise = offre.reference_fournisseur, offre.prix, offre.devise
    return l


def calculer(session: Session, projet: Projet, appareils: Iterable[Appareil] | None = None, structure: str | None = None,
             regrouper: bool = False) -> Nomenclature:
    """Nomenclature du projet, ou des seuls appareils donnés, ou de ceux de la structure `structure`
    (`+S01` : le lieu de montage S01 et ses niveaux inférieurs, voir `dans_structure`)."""
    from tableau.db.depot_projets import fonction_externe, lire_structure

    langue = projet.langue_sortie
    defaut = projet.version_standard.contenu["organisation"]["langue_defaut"]
    profil = projet.profil
    cache: dict[str, Article | None] = {}

    def article(cle: str) -> Article | None:
        if cle not in cache:
            cache[cle] = article_par_cle(session, profil, cle)
        return cache[cle]

    choisis = list(appareils) if appareils is not None else list(projet.appareils)
    if structure:
        filtre = lire_structure(structure)
        choisis = [a for a in choisis if dans_structure(a, filtre)]
    choisis.sort(key=lambda a: a.repere)
    lignes: list[LigneNomenclature] = []
    constats: list[Constat] = []
    def position(ap: Appareil | None, repere: str, articles: list[tuple[Article, float]], base: dict[str, Any] | None = None,
                 metres: float | None = None) -> None:
        from tableau.db.depot_cables import article_est_cable, article_est_confectionne, lire_longueur

        if base is None:
            base = dict(structure=texte_structure(ap), repere=repere, libelle=texte_langue(ap.libelle, langue, defaut),
                        proprietes=dict(ap.proprietes))
        position: list[LigneNomenclature] = []
        for art, quantite in articles:
            ligne = _ligne(base, art, quantite, "article", langue, defaut)
            if metres is not None:  # rail, goulotte : compté en mètres (longueur posée)
                ligne.quantite, ligne.unite = round(metres * quantite, 4), "m"
            elif ap is not None and article_est_cable(art) and not article_est_confectionne(art):  # câble : compté en mètres (longueur du câble)
                longueur = lire_longueur(ap.proprietes.get("longueur"))
                if longueur is None:
                    constats.append(avertissement("nomenclature.longueur", msg("nomenclature.longueur"), repere))
                else:
                    ligne.quantite, ligne.unite = round(longueur * quantite, 4), "m"
            position.append(ligne)
            for type_, liste in (("composant", art.composition), ("accessoire", art.accessoires)):
                for x in liste or []:
                    a = article(x["article"])
                    if a is None:
                        constats.append(avertissement("nomenclature.article", msg(f"nomenclature.article.{type_}", article=x["article"]), repere))
                        continue
                    position.append(_ligne(base, a, quantite * float(x.get("quantite", 1)), type_, langue, defaut))
        for rang, l in enumerate(position, 1):
            l.rang, l.nb_lignes_position = rang, len(position)
            l.reperes = [l.repere] if l.repere else []
        lignes.extend(position)

    for ap in choisis:
        if ap.cable_id is not None:
            continue  # fiche d'un câble confectionné : comptée avec le câble (EPLAN : « In Stückliste unterdrücken »)
        for f in sorted(ap.principales, key=lambda f: f.ordre):
            # Accessoires alignables d'une borne (plaque d'extrémité, butée dans la rangée) : avec les articles de la borne.
            alignables: dict[str, float] = {}
            for x in f.proprietes.get("accessoires") or []:
                alignables[x["article"]] = alignables.get(x["article"], 0) + 1
            articles = [(af.article, af.quantite) for af in f.articles]
            # Adaptateur de jeu de barres de chaque placement de la fonction posé sur des barres : avec l'appareil.
            for q in f.implantations:
                if q.adaptateur is not None and q.rail is not None and q.rail.type == "jeu_barres":
                    articles.append((q.adaptateur, 1))
            for cle, n in alignables.items():
                a = article(cle)
                if a is None:
                    constats.append(avertissement("nomenclature.article", msg("nomenclature.article.accessoire", article=cle), f.repere))
                else:
                    articles.append((a, n))
            if articles and not fonction_externe(f):  # fonction externe : hors de la nomenclature (EPLAN)
                position(ap, f.repere, articles)
        # Ponts de bornes portant un article (peigne, pont enfichable) : une position par pont.
        for p in sorted(ap.ponts, key=lambda p: (p.borne_a.ordre, p.borne_b.ordre)):
            if p.article is not None:
                position(ap, f"{p.borne_a.repere}/{p.borne_b.designation}", [(p.article, p.quantite)])
    if appareils is None:
        # Objets d'implantation portant un article : plaque, armoire (pièce), rail, goulotte (mètres).
        from tableau.db.depot_implantation import NOMS, positions_nomenclature

        filtre = lire_structure(structure) if structure else {}
        for page, o in positions_nomenclature(session, projet, filtre):
            structure_page = "".join(r.texte for a, r in structure_de(page).items() if a != "&")
            repere = f"{structure_page} {o.designation}".strip()
            base = dict(structure=structure_page, repere=repere, libelle=f"{NOMS[o.type]} {o.designation}", proprietes={})
            if o.type == "jeu_barres":  # une barre par pôle, à la longueur du jeu ; ses supports, à la pièce
                from tableau.db.depot_barres import article_support, poles, supports

                if o.article is not None:
                    position(None, repere, [(o.article, poles(o))], base, round(o.longueur / 1000, 4))
                support = article_support(session, o)
                if support is not None:
                    position(None, repere, [(support, supports(o))], base)
                continue
            position(None, repere, [(o.article, 1)], base, round(o.longueur / 1000, 4) if o.type in ("rail", "goulotte") else None)
        # Barres de phase portant un article (peigne de phase) : une position par barre, dans la structure de ses appareils.
        from tableau.db.depot_barres import barres_du_projet, lire_barres

        barres = [b for b in barres_du_projet(session, projet) if b.article is not None]
        if barres:
            decrites = {x["id"]: x for x in lire_barres(session, projet)}
            for b in barres:
                x = decrites[str(b.id)]
                if filtre and x["appareils_ids"] and not any(dans_structure(a, filtre) for a in projet.appareils
                                                              if str(a.id) in x["appareils_ids"]):
                    continue
                repere = f"{x['structure']} {b.designation}".strip()
                base = dict(structure=x["structure"], repere=repere, libelle=f"barre de phase {b.designation}", proprietes={})
                position(None, repere, [(b.article, b.quantite)], base)
        # Fournitures (articles du projet sans appareil), sans repère : toutes au projet entier ; à une structure, celles
        # qui lui sont rattachées (ou à un de ses niveaux inférieurs), comme les appareils.
        from tableau.db.depot_fournitures import fournitures_du_projet, unite_fourniture

        from tableau.db.depot_fournitures import completer_structure

        for f in fournitures_du_projet(session, projet):
            if filtre and not (f.structure and codes_dans_structure(completer_structure(session, projet, lire_structure(f.structure),
                                                                                         filtre), filtre)):
                continue
            base = dict(structure=f.structure, repere="", libelle=None, proprietes={}, fourniture=True,
                        remarque=f.remarque or None)
            if unite_fourniture(f.article):  # au mètre : la quantité est la longueur ; accessoires et composants une fois
                position(None, "", [(f.article, 1)], base, f.quantite)
            else:
                position(None, "", [(f.article, f.quantite)], base)
    if projet.positions:  # numérotation enregistrée : avant le regroupement (la ligne regroupée garde le numéro de la première)
        attribuer_positions(lignes, ReglagePositions.lire(projet.positions), _numeros(projet.positions))
    if regrouper:
        lignes = _regrouper(lignes)
    if not projet.positions:
        numeros: dict[str | None, int] = {}
        for l in lignes:
            l.numero_position = numeros.setdefault(l.article, len(numeros) + 1)
    return Nomenclature(lignes, constats)


# --- numérotation des positions (« Positionsnummerierung » d'EPLAN) ----------------------------------------------

REPRISES = ("aucune", "structure", "=", "+")
"""Reprise de la numérotation (« Neubeginn der Nummerierung » d'EPLAN) : jamais, à chaque structure complète
(`=A1+S01`), à chaque fonction (`=`) ou à chaque lieu de montage (`+`)."""
MODES_POSITIONS = ("tout", "manquants")
"""`tout` : renuméroter toutes les positions ; `manquants` : garder les numéros enregistrés, numéroter les autres."""


@dataclass
class ReglagePositions:
    depart: int = 1
    pas: int = 1
    identiques: bool = True
    """Même numéro pour un même article (« Gleiche Nummer für gleiche Geräte ») ; faux : un numéro par position."""
    reprise: str = "aucune"

    def __post_init__(self) -> None:
        for nom in ("depart", "pas"):
            v = getattr(self, nom)
            if isinstance(v, str) and v.strip().isdigit():
                v = int(v)
                setattr(self, nom, v)
            if isinstance(v, bool) or not isinstance(v, int) or v < (0 if nom == "depart" else 1):
                raise ErreurDepot(msg("refus.positions.depart", valeur=v) if nom == "depart" else msg("refus.positions.pas", valeur=v))
        if self.reprise not in REPRISES:
            raise ErreurDepot(msg("refus.positions.reprise", valeur=self.reprise, liste=", ".join(REPRISES)))
        self.identiques = bool(self.identiques)

    @classmethod
    def lire(cls, d: dict[str, Any] | None) -> ReglagePositions:
        d = d or {}
        return cls(**{k: d[k] for k in ("depart", "pas", "identiques", "reprise") if k in d})

    def en_dict(self) -> dict[str, Any]:
        return {"depart": self.depart, "pas": self.pas, "identiques": self.identiques, "reprise": self.reprise}


def _numeros(positions: dict[str, Any] | None) -> dict[str, int]:
    return {str(k): int(v) for k, v in ((positions or {}).get("numeros") or {}).items()}


def groupe_position(l: LigneNomenclature, reprise: str) -> str:
    """Groupe de numérotation de la ligne : la numérotation repart à chaque groupe."""
    if reprise == "aucune":
        return ""
    if reprise == "structure":
        return l.structure or ""
    from tableau.db.depot_projets import lire_structure

    try:
        return lire_structure(l.structure).get(reprise, "")
    except ErreurDepot:
        return l.structure or ""


def _repere_complet(l: LigneNomenclature) -> str:
    """Repère de la ligne avec sa structure (`=A1+S01-K1`), qu'il la porte déjà ou non."""
    return l.repere if l.structure and l.repere.startswith(l.structure) else f"{l.structure}{l.repere}"


def cle_position(l: LigneNomenclature, reglage: ReglagePositions) -> str:
    """Clé sous laquelle le numéro de la ligne est enregistré : l'article dans son groupe (même numéro pour un même
    article), sinon la position (structure, repère) et l'article."""
    if reglage.identiques:
        return f"{groupe_position(l, reglage.reprise)}|{l.article or ''}"
    return f"{_repere_complet(l)}|{l.article or ''}"


def attribuer_positions(lignes: list[LigneNomenclature], reglage: ReglagePositions, figes: dict[str, int]) -> dict[str, int]:
    """Numéro de position de chaque ligne : celui de `figes` (numéro enregistré ou saisi), sinon le suivant de son
    groupe (départ, puis pas, en passant les numéros figés du groupe). Rend clé → numéro."""
    groupes: dict[str, list[LigneNomenclature]] = {}
    for l in lignes:
        groupes.setdefault(groupe_position(l, reglage.reprise), []).append(l)
    attribues: dict[str, int] = {}
    for membres in groupes.values():
        pris = {figes[k] for l in membres if (k := cle_position(l, reglage)) in figes}
        suivant = reglage.depart
        for l in membres:
            k = cle_position(l, reglage)
            if k not in attribues:
                if k in figes:
                    attribues[k] = figes[k]
                else:
                    while suivant in pris:
                        suivant += reglage.pas
                    attribues[k], suivant = suivant, suivant + reglage.pas
            l.numero_position = attribues[k]
    return attribues


@dataclass
class NumerotationPositions:
    reglage: ReglagePositions
    positions: list[dict[str, Any]]
    """Une entrée par clé : `cle`, `article`, `reperes`, `avant` (numéro actuel), `apres`."""
    simule: bool

    def en_dict(self) -> dict[str, Any]:
        return {"reglage": self.reglage.en_dict(), "positions": self.positions, "simule": self.simule,
                "changements": sum(1 for p in self.positions if p["avant"] != p["apres"])}


def numeroter_positions(session: Session, projet: Projet, reglage: ReglagePositions | None = None, mode: str = "tout",
                        simuler: bool = False, numeros: dict[str, Any] | None = None) -> NumerotationPositions:
    """Numérote les positions de la nomenclature du projet (« Positionsnummerierung » d'EPLAN) et enregistre les
    numéros (`Projet.positions`). `mode` : `MODES_POSITIONS` ; `manquants` garde les numéros enregistrés sous le même
    réglage. `numeros` : numéros saisis à la main par clé de position (colonne cible modifiable de l'aperçu d'EPLAN).
    `simuler` : l'aperçu, rien n'est écrit."""
    if mode not in MODES_POSITIONS:
        raise ErreurDepot(msg("refus.positions.mode", valeur=mode, liste=", ".join(MODES_POSITIONS)))
    reglage = reglage or ReglagePositions()
    actuelle = calculer(session, projet)
    avant: dict[str, int | None] = {}
    for l in actuelle.lignes:
        avant.setdefault(cle_position(l, reglage), l.numero_position)
    figes = _numeros(projet.positions) if mode == "manquants" else {}
    for k, v in (numeros or {}).items():
        try:
            n = int(str(v).strip())
        except ValueError:
            n = -1
        if n < 0:
            raise ErreurDepot(msg("refus.positions.numero", cle=k, valeur=v))
        if k not in avant:
            raise ErreurDepot(msg("refus.positions.cle", cle=k))
        figes[k] = n
    attribues = attribuer_positions(actuelle.lignes, reglage, figes)
    reperes: dict[str, list[str]] = {}
    articles: dict[str, str | None] = {}
    for l in actuelle.lignes:
        k = cle_position(l, reglage)
        articles.setdefault(k, l.article)
        r = _repere_complet(l)
        if r not in reperes.setdefault(k, []):
            reperes[k].append(r)
    positions = [{"cle": k, "article": articles[k], "reperes": reperes[k], "avant": avant.get(k), "apres": n}
                 for k, n in attribues.items()]
    if not simuler:
        projet.positions = {**reglage.en_dict(), "numeros": attribues}
        session.flush()
    return NumerotationPositions(reglage, positions, simuler)


def effacer_positions(session: Session, projet: Projet) -> None:
    """Oublie les numéros enregistrés : les numéros de position redeviennent calculés (1, 2… dans l'ordre)."""
    projet.positions = None
    session.flush()


def reglage_positions(projet: Projet) -> dict[str, Any]:
    """Réglage de la dernière numérotation (ou le réglage par défaut) et nombre de numéros enregistrés."""
    return {**ReglagePositions.lire(projet.positions).en_dict(), "enregistres": len(_numeros(projet.positions))}


def _regrouper(lignes: list[LigneNomenclature]) -> list[LigneNomenclature]:
    """Une ligne par article **et par unité**, quantités additionnées, repères listés (et remarques des fournitures
    réunies, séparées par « ; ») : un câble compté en mètres
    (longueur saisie) et le même câble compté en pièces (longueur manquante) restent deux lignes, comme EPLAN ne
    totalise que des quantités de même unité."""
    groupes: dict[tuple[str | None, str | None], LigneNomenclature] = {}
    for l in lignes:
        cle = (l.article, l.unite)
        g = groupes.get(cle)
        if g is None:
            g = groupes[cle] = LigneNomenclature(**{k: getattr(l, k) for k in l.__dataclass_fields__ if k != "reperes"},
                                                 reperes=list(l.reperes))
            g.rang = g.nb_lignes_position = 1
        else:
            g.quantite += l.quantite
            g.fourniture = g.fourniture and l.fourniture
            if l.remarque and l.remarque not in (g.remarque or "").split(" ; "):
                g.remarque = f"{g.remarque} ; {l.remarque}" if g.remarque else l.remarque
            g.reperes += [r for r in l.reperes if r not in g.reperes]
    return sorted(groupes.values(), key=lambda l: (l.fabricant or "", l.reference or "", l.unite or ""))
