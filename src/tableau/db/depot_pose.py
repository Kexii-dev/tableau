"""Pose « symbole d'abord », comme EPLAN : on choisit un symbole (sélection de symboles, centre d'insertion), on le pose,
et la fonction et l'appareil sont créés à la pose, avec le repère proposé par la **numérotation en ligne**
(« Online-Nummerierung ») ou saisi dans la boîte de propriétés.

- **Lettre de classe** du repère proposé : celle que la table des lettres du standard affecte à la définition de
  fonction du symbole (`lettres[].definitions`, code ou type), sinon celle des articles du profil dont le modèle de
  fonctions utilise cette définition (fonction principale d'abord, puis la plus fréquente ; ex æquo : ordre
  alphabétique), sinon celle de l'article posé. Sans lettre, le repère est à donner.
- **Numéro** : le suivant libre dans la structure de la page (ou le projet, selon `portee_unicite`), avec le folio et
  la colonne du point de pose quand la syntaxe en porte (`proposer_identifiant`). Réglage du standard
  `numerotation_reperes.a_la_pose` : `numero` (défaut) ou `marque` (`-?K3`, attribué plus tard par la numérotation
  des repères manquants), comme le réglage « à l'insertion d'un symbole » d'EPLAN ; « laisser vide » n'existe pas
  (restes.md § d : toute fonction appartient à un appareil repéré).
- **Repère existant** : le symbole devient une fonction de cet appareil, comme EPLAN — une fonction encore non
  représentée de même définition (modèle de fonctions de l'article) si l'appareil en a une, sinon une fonction
  auxiliaire ajoutée (contact d'un relais déjà posé).
- **Article** (centre d'insertion) : l'appareil est créé avec l'article (lettre de sa catégorie) et la fonction posée
  est celle de l'article que le symbole représente, sinon la première non représentée qui a un symbole pour la page.

Tout se fait dans une seule écriture : appareil, fonction et représentation s'annulent en une opération (Ctrl+Z).
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from tableau.constats import msg
from tableau.db.bibliotheque import Article, DefinitionFonction, GabaritFonction, Symbole
from tableau.db.depot import ErreurDepot
from tableau.db.projets import ASPECTS, ASPECTS_APPAREIL, Appareil, Fonction, structure_de
from tableau.db.schemas import Page, PlacementSymbole


@dataclass
class Proposition:
    """Repère proposé à la pose : `repere` complet (`=A1+S01-K3`), `identifiant` (`-K3`), `structure` (`=A1+S01`),
    `lettre`, `existe` (vrai : le symbole irait à cet appareil existant)."""

    repere: str
    identifiant: str
    structure: str
    lettre: str | None
    existe: bool = False

    def en_dict(self) -> dict:
        return {"repere": self.repere, "identifiant": self.identifiant, "structure": self.structure,
                "lettre": self.lettre, "existe": self.existe}


def symbole_par_code(session: Session, page: Page, code: str) -> Symbole:
    sy = session.scalar(select(Symbole).where(Symbole.profil_id == page.projet.profil_id, Symbole.code == code))
    if sy is None:
        raise ErreurDepot(msg("refus.pose.symbole", symbole=code))
    return sy


def lettre_categorie(reperage, categorie: str | None) -> str | None:
    """Lettre d'une catégorie d'article : la catégorie entière, puis chacun de ses niveaux du plus fin au plus large
    (`commande/voyant` : `voyant` → H, `relais/interface` : `relais` → K)."""
    parties = [x for x in (categorie or "").split("/") if x]
    for c in [categorie or "", *reversed(parties)]:
        if c and (l := reperage.lettre_pour_categorie(c)) is not None:
            return l
    return None


def lettre_pour_definition(session: Session, projet, definition: DefinitionFonction) -> str | None:
    """Lettre de classe d'un appareil créé par la pose d'un symbole de cette définition (voir le module)."""
    from tableau.db.depot_projets import moteur_projet

    reperage = moteur_projet(projet).reperage
    if (l := reperage.lettre_pour_definition(definition.code, definition.type)) is not None:
        return l
    principales: Counter[str] = Counter()
    toutes: Counter[str] = Counter()
    lignes = session.execute(select(Article.categorie, GabaritFonction.est_principale)
                             .join(GabaritFonction, GabaritFonction.article_id == Article.id)
                             .where(Article.profil_id == projet.profil_id, GabaritFonction.definition_id == definition.id))
    for categorie, principale in lignes:
        if (l := lettre_categorie(reperage, categorie)) is None:
            continue
        toutes[l] += 1
        if principale:
            principales[l] += 1
    for c in (principales, toutes):
        if c:
            return sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
    return None


def structure_page(page: Page, x: float | None = None, y: float | None = None) -> dict[str, str]:
    """Structure que prend un appareil créé sur la page : celle de la page, sans le type de document (`&`) ; posé en
    (x, y) dans un **cadre de structure** (« Strukturkasten » d'EPLAN, objet graphique `structure`), celle du cadre
    l'emporte, aspect par aspect (le plus petit cadre qui contient le point, s'ils s'emboîtent)."""
    from tableau.db.depot_projets import lire_structure

    valeurs = {a: r.code for a, r in structure_de(page).items() if a in ASPECTS_APPAREIL}
    if x is None or y is None:
        return valeurs
    cadres = [o for o in page.objets if o.type == "structure" and o.largeur and o.hauteur
              and o.x <= x <= o.x + o.largeur and o.y <= y <= o.y + o.hauteur]
    if cadres:
        cadre = min(cadres, key=lambda o: o.largeur * o.hauteur)
        try:
            valeurs |= {a: c for a, c in lire_structure(cadre.contenu).items() if a in ASPECTS_APPAREIL}
        except ErreurDepot:
            pass  # cadre illisible (écrit à la main) : la structure de la page
    return {a: valeurs[a] for a in ASPECTS if a in valeurs}


def _texte_structure(valeurs: dict[str, str]) -> str:
    return "".join(f"{a}{valeurs[a]}" for a in ASPECTS if a in valeurs)


def _lire_repere(page: Page, repere: str, x: float | None = None, y: float | None = None) -> tuple[dict[str, str], str]:
    """Structure et identifiant d'un repère saisi : `=A1+S01-K3`, `-K3` ou `K3` (préfixe ajouté) ; sans structure, celle
    de la page."""
    from tableau.db.depot_projets import decouper_repere, moteur_projet

    texte = repere.strip()
    prefixe = moteur_projet(page.projet).reperage.regle.prefixes.produit
    if not texte:
        raise ErreurDepot(msg("refus.pose.repere_vide"))
    if prefixe and prefixe not in texte:
        texte = prefixe + texte
    structure, identifiant = decouper_repere(page.projet, texte)
    return structure or structure_page(page, x, y), identifiant


def appareil_existant(session: Session, page: Page, structure: dict[str, str], identifiant: str) -> Appareil | None:
    """Appareil du projet de ce repère complet, s'il existe (et que l'utilisateur peut le lire)."""
    from tableau.db.acces import lecture_partielle, lisible

    texte = _texte_structure(structure) + identifiant
    liste = [a for a in page.projet.appareils if a.repere == texte]
    if liste and lecture_partielle(session, page.projet_id):
        liste = [a for a in liste if lisible(session, a)]
    return liste[0] if liste else None


def _lettre(session: Session, page: Page, sy: Symbole | None, art: Article | None, lettre: str | None) -> str | None:
    from tableau.db.depot_projets import moteur_projet

    if lettre:
        return lettre
    if art is not None:
        l = lettre_categorie(moteur_projet(page.projet).reperage, art.categorie)
        if l is not None:
            return l
    return lettre_pour_definition(session, page.projet, sy.definition) if sy is not None else None


def proposer_repere(session: Session, page: Page, symbole: str | None = None, article: str | None = None,
                    x: float = 0.0, y: float = 0.0, lettre: str | None = None) -> Proposition:
    """Repère proposé par la numérotation en ligne pour un symbole (ou un article) posé en (x, y) sur la page."""
    from tableau.db.depot_projets import _article, moteur_projet, proposer_identifiant

    if not symbole and not article:
        raise ErreurDepot(msg("refus.pose.quoi"))
    sy = symbole_par_code(session, page, symbole) if symbole else None
    art = _article(session, page.projet.profil, article) if article else None
    l = _lettre(session, page, sy, art, lettre)
    if l is None:
        raise ErreurDepot(msg("refus.pose.lettre", definition=sy.definition.code if sy is not None else article))
    structure = structure_page(page, x, y)
    identifiant = proposer_identifiant(session, page.projet, structure, art, l, page=page, x=x, y=y)
    moteur = moteur_projet(page.projet)
    if moteur.numerotation_reperes.a_la_pose == "marque":
        identifiant = moteur.reperage.marquer(identifiant)
    return Proposition(_texte_structure(structure) + identifiant, identifiant, _texte_structure(structure), l)


def _represente(f: Fonction) -> bool:
    return any(p.type_representation == "principale" for p in f.placements) or bool(f.boites_noires)


def _fonction_libre(ap: Appareil, sy: Symbole) -> Fonction | None:
    """Fonction de l'appareil de la définition du symbole, pas encore représentée (modèle de fonctions de l'article)."""
    return next((f for f in sorted(ap.fonctions, key=lambda f: f.ordre)
                 if f.definition_id == sy.definition_id and not _represente(f)), None)


def _fonction_a_poser(session: Session, ap: Appareil, sy: Symbole | None, page: Page, creee: bool) -> tuple[Fonction, str | None]:
    """Fonction de l'appareil que la pose représente, et le symbole à poser (None : celui proposé pour la fonction)."""
    from tableau.db.depot_projets import ajouter_fonction
    from tableau.db.depot_schemas import symboles_page

    if sy is not None:
        f = _fonction_libre(ap, sy)
        if f is None and creee and len(ap.fonctions) == 1 and ap.fonctions[0].definition_id is None:
            f = ap.fonctions[0]  # article sans modèle de fonctions : sa fonction prend la définition du symbole
            f.definition = sy.definition
        if f is None:
            f = ajouter_fonction(session, ap, sy.definition.code)
        return f, sy.code
    libres = sorted((f for f in ap.fonctions if not _represente(f) and symboles_page(session, f, page)),
                    key=lambda f: (not f.est_principale, f.ordre))
    if not libres:
        raise ErreurDepot(msg("refus.pose.article_sans_symbole", repere=ap.repere, type=page.type))
    return libres[0], None


def poser_symbole(session: Session, page: Page, x: float, y: float, symbole: str | None = None, repere: str | None = None,
                  article: str | None = None, lettre: str | None = None, texte: str | None = None,
                  variante: str | None = None, rotation: int | None = 0, miroir: bool | None = False,
                  conducteurs: int | None = None, type_representation: str | None = None) -> PlacementSymbole:
    """Pose un symbole sans appareil préalable (voir le module) : `symbole` (code) et/ou `article` ; `repere` saisi
    (défaut : proposé par la numérotation en ligne ; existant : le symbole s'ajoute à cet appareil), `lettre` (si la
    définition n'en donne pas), `texte` : texte de fonction (langue du projet). Le reste comme `depot_schemas.placer`."""
    from tableau.db.depot_projets import _article, ajouter_appareil
    from tableau.db.depot_schemas import placer, verifier_schema

    verifier_schema(page)
    if not symbole and not article:
        raise ErreurDepot(msg("refus.pose.quoi"))
    sy = symbole_par_code(session, page, symbole) if symbole else None
    art = _article(session, page.projet.profil, article) if article else None
    ap = None
    if repere:
        structure, identifiant = _lire_repere(page, repere, x, y)
        ap = appareil_existant(session, page, structure, identifiant)
        if ap is not None and art is not None:
            raise ErreurDepot(msg("refus.pose.article_existant", repere=ap.repere))
    creee = ap is None
    if ap is None:
        proposition = None
        try:
            proposition = proposer_repere(session, page, symbole, article, x, y, lettre)
        except ErreurDepot:
            if not repere:
                raise
        if not repere:
            structure, identifiant = structure_page(page, x, y), proposition.identifiant
        manuel = proposition is None or identifiant != proposition.identifiant
        ap = ajouter_appareil(session, page.projet, identifiant, structure, article,
                              _lettre(session, page, sy, art, lettre),
                              definition=sy.definition.code if sy is not None and art is None else None,
                              manuel=manuel, page=page)
    f, code = _fonction_a_poser(session, ap, sy, page, creee)
    if texte is not None and texte.strip():
        if len(texte.strip()) > 300:
            raise ErreurDepot(msg("refus.pose.texte"))
        f.libelle = {**(f.libelle or {}), page.projet.langue: texte.strip()}
    return placer(session, page, f, x, y, code, rotation, miroir, conducteurs, variante, type_representation)


def apercu_symbole(session: Session, page: Page, x: float, y: float, symbole: str | None = None, article: str | None = None,
                   variante: str | None = None, rotation: int | None = 0, miroir: bool | None = False) -> PlacementSymbole:
    """Pose d'essai, pour les repères d'alignement de l'éditeur (`points_pose`) : un appareil provisoire, sans repère
    proposé ni contrôle. **Seulement dans une session jamais validée.**"""
    from tableau.db.depot_projets import _article, _fonctions_de_l_article, _points_de_definition
    from tableau.db.depot_schemas import placer

    sy = symbole_par_code(session, page, symbole) if symbole else None
    art = _article(session, page.projet.profil, article) if article else None
    ap = Appareil(projet=page.projet, identifiant="-APERCU", proprietes={})
    session.add(ap)
    if art is not None:
        ap.fonctions = _fonctions_de_l_article(art)
    elif sy is not None:
        ap.fonctions = [Fonction(nom=sy.definition.code, definition=sy.definition, est_principale=True, ordre=0,
                                 points=_points_de_definition(sy.definition))]
    session.flush()
    f, code = _fonction_a_poser(session, ap, sy, page, True)
    return placer(session, page, f, x, y, code, rotation, miroir, None, variante)


__all__ = ["Proposition", "apercu_symbole", "appareil_existant", "lettre_pour_definition", "poser_symbole",
           "proposer_repere", "structure_page", "symbole_par_code"]
