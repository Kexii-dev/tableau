"""Câbles automatiques, comme « Kabel automatisch erzeugen » d'EPLAN : une seule commande **génère** les câbles depuis
les connexions, les **numérote** et leur **choisit un article**, dans cet ordre.

**Quelles connexions** (EPLAN : les connexions d'association « câble », celles qui partent d'un point de connexion de
câble). tableau n'a pas cette propriété ; le même besoin s'exprime par le **lieu de montage** : une connexion dont les
deux bouts sont dans des lieux de montage différents (`+S01` → `+FELD`) sort de l'armoire et passe dans un câble. Avec
une liste de connexions choisies (`connexions`), toutes celles-là sont prises, quel que soit leur lieu. Ne sont jamais
prises, comme EPLAN : les connexions déjà dans un câble (coupées par un trait ou portées par un conducteur), les ponts,
les connexions externes ; les blindages ne sont pas générés.

**Regroupement** (« Hauptfunktionen zwischen identischen Zielen zusammenfassen », coché par défaut chez EPLAN) : les
connexions entre les deux mêmes appareils vont dans un même câble. Un **câble existant** entre ces deux appareils
(mêmes source et cible) qui a assez de conducteurs libres qui conviennent est complété (« Nur vorhandene Kabel
vervollständigen » : seulement cela, aucun câble neuf) ; sinon un câble neuf est créé.

**Article** (« Automatische Kabelauswahl », simplifiée) : l'article donné, sinon le plus petit article de câble du
profil (non confectionné) qui a assez de conducteurs : PE pour les connexions PE, les autres pour le reste, section au
moins celle demandée par la connexion ; un article sans PE est préféré quand aucune connexion n'est PE (EPLAN : un câble
avec PE seulement à défaut), puis sans blindage, puis le moins de conducteurs. La tension n'est pas comparée.

**Numérotation** : le câble neuf prend le prochain repère libre de la lettre de son article (`-W3`), dans la structure de
la page où il est tracé ; la numérotation des repères (type « câbles ») le renumérote ensuite à volonté.

**Graphisme** : un trait de définition de câble oblique en travers des connexions du câble, sur la page où elles sont le
plus nombreuses (un seul trait quand elles sont parallèles et alignées, sinon un court trait par connexion), vérifié :
le trait ne coupe que ces connexions. Puis les conducteurs sont affectés (affectation automatique du câble). Une
connexion qu'aucun trait ne peut couper seule est laissée (rapport `laissees`).

**Câble automatique** : le câble généré porte `proprietes["automatique"]` ; « Supprimer les câbles automatiques »
(`supprimer_cables_automatiques`) les retire (traits et conducteurs compris), sans toucher aux câbles manuels ni à ceux
convertis en manuels (`modifier_cable(automatique=False)`, « In manuelle Kabel umwandeln »). Les traits ajoutés à un
câble existant complété restent à lui (pas de marque sur un trait : il n'a pas de propriétés).
"""

from __future__ import annotations

import uuid
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy.orm import Session

from tableau.constats import msg
from tableau.db import journal as _journal  # noqa: F401  (branche le journal automatique)
from tableau.db.depot import ErreurDepot
from tableau.db.depot_cables import (
    TYPES_CONDUCTEUR,
    _intersection,
    affecter_conducteurs,
    article_est_cable,
    article_est_confectionne,
    connexion_par_designations,
    convient,
    couleurs_pe,
    creer_cable,
    est_pe,
    poser_cable,
    role_conducteur,
    role_modele,
)
from tableau.db.depot_projets import _article, lire_structure, moteur_projet, supprimer_appareil
from tableau.db.projets import Appareil, Projet, texte_structure
from tableau.db.schemas import Page
from tableau.schemas import graphe
from tableau.schemas.geometrie import PAS_GRILLE, aligner


@dataclass
class RapportGeneration:
    """Ce que la génération a fait : câbles créés et complétés, connexions laissées."""

    crees: list[dict[str, Any]] = field(default_factory=list)
    completes: list[dict[str, Any]] = field(default_factory=list)
    laissees: list[dict[str, str]] = field(default_factory=list)
    """Connexions retenues mais non câblées : `connexion`, `raison`."""

    def en_dict(self) -> dict[str, Any]:
        return {"crees": self.crees, "completes": self.completes, "laissees": self.laissees}


def _lieu(ap: Appareil | None) -> str | None:
    if ap is None:
        return None
    return lire_structure(texte_structure(ap)).get("+")


def connexions_a_cabler(sc, appareils: dict[str, Appareil], pages: set[uuid.UUID] | None,
                        choisies: list[graphe.Connexion] | None) -> list[graphe.Connexion]:
    """Connexions qui génèrent un câble (voir l'en-tête du module), dans l'ordre du schéma."""
    def libre(c: graphe.Connexion) -> bool:
        return (c.type == "liaison" and c.cable is None and c.conducteur is None and c not in sc.connexions_externes
                and c.a.appareil != c.b.appareil)

    if choisies is not None:
        return [c for c in choisies if libre(c)]
    retenues = []
    for c in sc.resultat.connexions:
        if not libre(c):
            continue
        if pages is not None and not any(p in pages for p, _ in sc.chemins.get(c, [])):
            continue
        la, lb = _lieu(appareils.get(c.a.appareil)), _lieu(appareils.get(c.b.appareil))
        if la is not None and lb is not None and la != lb:
            retenues.append(c)
    return retenues


# --- choix de l'article -----------------------------------------------------------------------------------------------


def _besoin(connexions: list[graphe.Connexion], pe: set[str], sc) -> tuple[int, int, float]:
    """(connexions PE, autres connexions, section demandée la plus forte)."""
    n_pe = sum(1 for c in connexions if est_pe(c, pe, sc))
    sections = [s for c in connexions if (s := c.section_demandee) is not None]
    return n_pe, len(connexions) - n_pe, max(sections, default=0.0)


def _capacite(article, pe: set[str]) -> tuple[int, int, bool, float]:
    """(conducteurs PE, autres conducteurs sans rôle fixe, blindé, plus petite section) d'un article de câble."""
    n_pe = n_autres = 0
    blinde = False
    sections = []
    for g in article.fonctions:
        if g.definition.type not in TYPES_CONDUCTEUR:
            continue
        if g.definition.type == "blindage":
            blinde = True
            continue
        if g.section is not None:
            sections.append(float(g.section))
        if role_modele(g, pe) == "PE":
            n_pe += 1
        else:
            n_autres += 1
    return n_pe, n_autres, blinde, min(sections, default=0.0)


def choisir_article(session: Session, projet: Projet, connexions: list[graphe.Connexion], sc) -> Any | None:
    """Plus petit article de câble du profil qui porte ces connexions (voir l'en-tête du module), ou None."""
    from sqlalchemy import select

    from tableau.db.bibliotheque import Article, DefinitionFonction, GabaritFonction

    pe = couleurs_pe(moteur_projet(projet))
    besoin_pe, besoin_autres, section = _besoin(connexions, pe, sc)
    candidats = []
    de_cable = (select(GabaritFonction.article_id).join(DefinitionFonction, GabaritFonction.definition_id == DefinitionFonction.id)
                .where(DefinitionFonction.type == "definition_cable"))
    requete = select(Article).where(Article.profil_id == projet.profil_id, Article.id.in_(de_cable))
    for a in session.scalars(requete):
        if article_est_confectionne(a):
            continue
        n_pe, n_autres, blinde, plus_petite = _capacite(a, pe)
        if n_pe < besoin_pe or n_autres < besoin_autres or (section and plus_petite and plus_petite < section - 1e-9):
            continue
        candidats.append(((n_pe > 0) != (besoin_pe > 0), blinde, n_pe + n_autres, a.cle, a))
    candidats.sort(key=lambda x: x[:4])
    return candidats[0][-1] if candidats else None


# --- tracé du trait ---------------------------------------------------------------------------------------------------


def _coupe(sc, page_id: uuid.UUID, trait: tuple[float, float, float, float]) -> set[graphe.Connexion] | None:
    """Connexions que couperait le trait sur la page (None : il passe sur une extrémité de segment)."""
    t = _Trait(*(aligner(v) for v in trait))
    coupees: set[graphe.Connexion] = set()
    for k, sg in enumerate(sc.segments.get(page_id, [])):
        if _intersection(t, sg) is not None:
            coupees.update(sc.connexions_segment.get((page_id, k), []))
    return coupees


@dataclass
class _Trait:
    x1: float
    y1: float
    x2: float
    y2: float


def _segments_propres(sc, c: graphe.Connexion, groupe: set[graphe.Connexion]) -> list[tuple[uuid.UUID, int, Any]]:
    """Segments droits du chemin de la connexion qui ne portent que des connexions du groupe."""
    sortie = []
    for page_id, k in sc.chemins.get(c, []):
        sg = sc.segments[page_id][k]
        if sg.coudes or not set(sc.connexions_segment.get((page_id, k), [])) <= groupe:
            continue
        if abs(sg.x1 - sg.x2) < 1e-6 or abs(sg.y1 - sg.y2) < 1e-6:
            sortie.append((page_id, k, sg))
    return sortie


def _trait_commun(sc, page_id, connexions: list[graphe.Connexion], segs: dict) -> tuple | None:
    """Un seul trait oblique en travers de connexions parallèles (segments tous verticaux ou tous horizontaux qui se
    recouvrent), qui ne coupe qu'elles."""
    voulues = set(connexions)
    for vertical in (True, False):
        choix = []
        for c in connexions:
            s = [sg for p, _, sg in segs[c] if p == page_id and (abs(sg.x1 - sg.x2) < 1e-6) == vertical]
            if not s:
                break
            choix.append(max(s, key=lambda sg: abs(sg.x2 - sg.x1) + abs(sg.y2 - sg.y1)))
        else:
            if vertical:
                bas, haut = max(min(sg.y1, sg.y2) for sg in choix), min(max(sg.y1, sg.y2) for sg in choix)
                travers = [sg.x1 for sg in choix]
            else:
                bas, haut = max(min(sg.x1, sg.x2) for sg in choix), min(max(sg.x1, sg.x2) for sg in choix)
                travers = [sg.y1 for sg in choix]
            if haut - bas < 2 * PAS_GRILLE:
                continue
            for f in (0.5, 0.35, 0.65, 0.25, 0.75):
                m = aligner(bas + f * (haut - bas))
                if not bas < m - PAS_GRILLE / 2 or not m + PAS_GRILLE / 2 < haut:
                    continue
                a, b = min(travers) - 2 * PAS_GRILLE, max(travers) + 2 * PAS_GRILLE
                trait = (a, m + PAS_GRILLE, b, m - PAS_GRILLE) if vertical else (m - PAS_GRILLE, a, m + PAS_GRILLE, b)
                if _coupe(sc, page_id, trait) == voulues:
                    return trait
    return None


def _trait_court(sc, c: graphe.Connexion, segs: list, groupe: set[graphe.Connexion]) -> tuple[uuid.UUID, tuple] | None:
    """Un court trait oblique en travers d'un segment de la connexion, qui ne coupe que des connexions du groupe."""
    for page_id, _, sg in segs:
        vertical = abs(sg.x1 - sg.x2) < 1e-6
        long = abs(sg.y2 - sg.y1) if vertical else abs(sg.x2 - sg.x1)
        if long < 2 * PAS_GRILLE:
            continue
        for f in (0.5, 0.35, 0.65, 0.25, 0.75):
            if vertical:
                x, y = sg.x1, aligner(min(sg.y1, sg.y2) + f * long)
                trait = (x - PAS_GRILLE, y + PAS_GRILLE, x + PAS_GRILLE, y - PAS_GRILLE)
            else:
                x, y = aligner(min(sg.x1, sg.x2) + f * long), sg.y1
                trait = (x - PAS_GRILLE, y - PAS_GRILLE, x + PAS_GRILLE, y + PAS_GRILLE)
            coupees = _coupe(sc, page_id, trait)
            if coupees and c in coupees and coupees <= groupe:
                return page_id, trait
    return None


def _tracer(sc, connexions: list[graphe.Connexion]) -> tuple[list[tuple[uuid.UUID, tuple]], list[graphe.Connexion]]:
    """Traits à poser pour couper ces connexions : (page, trait) ; et les connexions qu'aucun trait ne coupe seules."""
    groupe = set(connexions)
    segs = {c: _segments_propres(sc, c, groupe) for c in connexions}
    rang = {p.id: i for i, p in enumerate(sc.pages)}
    par_page: dict[uuid.UUID, list[graphe.Connexion]] = {}
    for c in connexions:
        for p in dict.fromkeys(p for p, _, _ in segs[c]):
            par_page.setdefault(p, []).append(c)
    traits: list[tuple[uuid.UUID, tuple]] = []
    restantes = list(connexions)
    for page_id in sorted(par_page, key=lambda p: (-len(par_page[p]), rang.get(p, 0))):
        sur_page = [c for c in par_page[page_id] if c in restantes]
        if len(sur_page) > 1 and (trait := _trait_commun(sc, page_id, sur_page, segs)) is not None:
            traits.append((page_id, trait))
            restantes = [c for c in restantes if c not in sur_page]
        if not restantes:
            break
    laissees = []
    for c in restantes:
        if any(c in coupe for coupe in (_coupe(sc, p, t) or set() for p, t in traits)):
            continue
        pose = _trait_court(sc, c, segs[c], groupe)
        if pose is None:
            laissees.append(c)
        else:
            traits.append(pose)
    return traits, laissees


# --- la commande ------------------------------------------------------------------------------------------------------


def _existant(sc, groupe: list[graphe.Connexion], bouts: frozenset[str], pe: set[str]):
    """Câble existant entre les deux mêmes appareils, avec assez de conducteurs libres qui conviennent."""
    for cc in sc.cables.values():
        if frozenset(cc.appareils("source")) | frozenset(cc.appareils("cible")) != bouts:
            continue
        libres = [f for f in cc.conducteurs if f.type == "conducteur" and f.affectation is None]
        pris: list = []
        for c in groupe:
            f = next((f for f in libres if f not in pris and convient(f, c, pe, sc)), None)
            if f is None:
                break
            pris.append(f)
        else:
            return cc
    return None


def generer_cables(session: Session, projet: Projet, pages: Iterable[Page] | None = None,
                   connexions: Iterable[tuple[str, str]] | None = None, article: str | None = None,
                   seulement_completer: bool = False) -> RapportGeneration:
    """Génère les câbles des connexions retenues (voir l'en-tête du module) : de tout le projet, des pages données, ou
    des connexions choisies (paires de désignations `de`, `vers`, comme `tableau cable affecter`). `article` : article de
    câble imposé (sinon choisi). `seulement_completer` : n'ajoute qu'à des câbles existants, n'en crée aucun."""
    from tableau.db.depot_schemas import calculer_schema, nom_page

    art = _article(session, projet.profil, article) if article else None
    if art is not None and not article_est_cable(art):
        raise ErreurDepot(msg("refus.cables.creer_cable", article=article))
    sc = calculer_schema(session, projet)
    appareils = {ap.repere: ap for ap in projet.appareils}
    choisies = None
    if connexions is not None:
        choisies = [connexion_par_designations(sc, de, vers) for de, vers in connexions]
    ids_pages = {p.id for p in pages} if pages is not None else None
    retenues = connexions_a_cabler(sc, appareils, ids_pages, choisies)
    pe = couleurs_pe(moteur_projet(projet))
    rapport = RapportGeneration()

    groupes: dict[frozenset[str], list[graphe.Connexion]] = {}
    for c in retenues:
        groupes.setdefault(frozenset((c.a.appareil, c.b.appareil)), []).append(c)
    pages_par_id = {p.id: p for p in sc.pages}
    a_affecter: list[Appareil] = []
    for bouts, groupe in groupes.items():
        def laisser(cs, cle):
            for c in cs:
                rapport.laissees.append({"connexion": c.texte, "raison": msg(cle)})

        traits, sans_trait = _tracer(sc, groupe)
        laisser(sans_trait, "cable.generation.sans_trait")
        groupe = [c for c in groupe if c not in sans_trait]
        if not groupe:
            continue
        cc = _existant(sc, groupe, bouts, pe)
        if cc is not None:
            w = cc.appareil
            rapport.completes.append({"id": str(w.id), "repere": w.repere, "connexions": [c.texte for c in groupe]})
        elif seulement_completer:
            laisser(groupe, "cable.generation.aucun_existant")
            continue
        else:
            choisi = art or choisir_article(session, projet, groupe, sc)
            if choisi is None:
                laisser(groupe, "cable.generation.aucun_article")
                continue
            page = pages_par_id[traits[0][0]]
            w = creer_cable(session, projet, choisi.cle, structure=texte_structure(page) or None)
            w.proprietes = {**w.proprietes, "automatique": True}
            rapport.crees.append({"id": str(w.id), "repere": w.repere, "article": choisi.cle,
                                  "connexions": [c.texte for c in groupe]})
        for page_id, (x1, y1, x2, y2) in traits:
            d = poser_cable(session, pages_par_id[page_id], w, x1, y1, x2, y2)
            (rapport.completes[-1] if cc is not None else rapport.crees[-1]).setdefault("pages", []).append(nom_page(d.page))
        a_affecter.append(w)
    session.flush()
    for w in a_affecter:
        affecter_conducteurs(session, w, "manquants")
    return rapport


def cables_automatiques(projet: Projet) -> list[Appareil]:
    return sorted((ap for ap in projet.appareils if (ap.proprietes or {}).get("automatique")
                   and any(f.type == "definition_cable" for f in ap.fonctions)), key=lambda a: a.repere)


def supprimer_cables_automatiques(session: Session, projet: Projet, cables: Iterable[Appareil] | None = None) -> list[str]:
    """« Automatisch erzeugte Kabel löschen » d'EPLAN : retire les câbles générés (tout le projet, ou ceux donnés qui
    sont automatiques), avec leurs traits et leurs conducteurs ; les câbles manuels restent. Rend leurs repères."""
    choisis = cables_automatiques(projet)
    if cables is not None:
        ids = {w.id for w in cables}
        choisis = [w for w in choisis if w.id in ids]
    reperes = [w.repere for w in choisis]
    for w in choisis:
        supprimer_appareil(session, w)
    return reperes


__all__ = ["RapportGeneration", "cables_automatiques", "choisir_article", "connexions_a_cabler", "generer_cables",
           "role_conducteur", "supprimer_cables_automatiques"]
