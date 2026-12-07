"""Vues d'ensemble de tout appareil et renvois de paires, comme EPLAN.

Une fonction a une **représentation câblée** (`principale` : multipolaire, ou unifilaire sur une page
unifilaire), et peut être dessinée en plus (`TYPES_REPRESENTATION`, le « Darstellungsart » d'EPLAN) :

- **Vue d'ensemble** (Übersichtsdarstellung) : sur une page de type `vue_ensemble`, un symbole de la
  fonction, ou une **boîte noire de vue d'ensemble** qui représente l'appareil entier avec les points de
  toutes ses fonctions (bobine et contacts d'un contacteur, broches d'une fiche : la vue « Stecker » d'ensemble).
  Chaque fonction de la vue d'ensemble renvoie à sa représentation multipolaire, et celle-ci à la vue
  d'ensemble (`SchemaCalcule.renvois_vue_ensemble`), cliquables dans le PDF et dans l'éditeur. La vue
  d'ensemble automate (`depot_automates`) en est le cas des cartes : elle garde ses propres renvois.
- **Renvoi de paire** (Paarverweis) : la fonction dessinée une seconde fois sur une page multipolaire
  (bobine ou contact d'un disjoncteur moteur dessiné près de ce qu'il commande). Le renvoi de paire renvoie
  à la représentation câblée, qui lui renvoie en retour ; il n'y a pas de renvoi vers la fonction
  principale de l'appareil (EPLAN : « Eine Referenz zur Hauptfunktion existiert in diesem Fall nicht »).

Ni l'une ni l'autre ne compte : pas de connexion ni de potentiel (leurs liaisons ne sont que dessinées),
pas de seconde ligne de nomenclature, pas d'entrée dans l'image des contacts. Une fonction qui a deux
représentations câblées multipolaires est une erreur (`schema.representation_doublon`) : la seconde doit
être un renvoi de paire.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from sqlalchemy.orm import Session

from tableau.constats import Constat, avertissement, erreur, msg
from tableau.db.depot import ErreurDepot
from tableau.db.projets import Appareil, Fonction, PointConnexion
from tableau.db.schemas import BoiteNoire, Page, PlacementSymbole

NOMS_TYPES = {"principale": "principale", "paire": "renvoi de paire", "vue_ensemble": "vue d'ensemble"}


def points_vue_ensemble(appareil: Appareil) -> list[PointConnexion]:
    """Points de la vue d'ensemble de l'appareil : ceux de toutes ses fonctions, dans leur ordre, une fois par
    marquage (une paire de broches, ou une broche mâle et une femelle de même désignation, n'en montre qu'un)."""
    vus: dict[str, PointConnexion] = {}
    for f in sorted(appareil.fonctions, key=lambda f: f.ordre):
        for pt in sorted(f.points, key=lambda p: p.ordre):
            vus.setdefault(pt.marquage, pt)
    return list(vus.values())


def fonction_vue_ensemble(session: Session, appareil: Appareil) -> Fonction:
    """Fonction que porte la boîte de vue d'ensemble : la définition de fiche d'une fiche, sinon la première
    fonction principale de l'appareil."""
    from tableau.db.depot_fiches import assurer_definition_fiche, est_fiche

    if est_fiche(appareil):
        f = assurer_definition_fiche(session, appareil)
        if f is not None:
            return f
    if not appareil.principales:
        raise ErreurDepot(msg("refus.vues_ensemble.fonction_vue_ensemble", repere=appareil.repere))
    return appareil.principales[0]


def poser_vue_ensemble(session: Session, appareil: Appareil, page: Page, x: float = 40, y: float = 60, cote: str = "haut",
                       pas: float | None = None, designations: Iterable[str] = ()) -> BoiteNoire:
    """Pose la vue d'ensemble de l'appareil sur une page de type `vue_ensemble` : une boîte noire avec les points
    de toutes ses fonctions (ou ceux de `designations`). Une carte d'automate reçoit sa vue d'ensemble automate."""
    from tableau.db.depot_automates import est_carte
    from tableau.db.depot_automates import poser_vue_ensemble as vue_automate
    from tableau.db.depot_boites_noires import PAS_POINTS, poser_boite_noire

    if page.type != "vue_ensemble":
        raise ErreurDepot(msg("refus.vues_ensemble.poser_vue_ensemble", type=page.type))
    if appareil.projet_id != page.projet_id:
        raise ErreurDepot(msg("refus.vues_ensemble.poser_vue_ensemble.2", repere=appareil.repere))
    designations = [d.strip() for d in designations if d and d.strip()]
    if est_carte(appareil):
        return vue_automate(session, appareil, page, x, y, cote, 10.0 if pas is None else pas, designations)
    if not points_vue_ensemble(appareil) and not designations:
        raise ErreurDepot(msg("refus.vues_ensemble.poser_vue_ensemble.3", repere=appareil.repere))
    return poser_boite_noire(session, page, fonction_vue_ensemble(session, appareil), x, y, cote,
                             PAS_POINTS if pas is None else pas, designations=designations)


# --- renvois de paires : repère affiché, affichage des renvois ----------------------------------------


def _designations(f: Fonction) -> list[str]:
    return sorted(pt.marquage for pt in f.points)


def fonction_paire(appareil: Appareil, modele: Fonction, nom: str | None = None) -> Fonction:
    """Fonction de `appareil` que représente un renvoi de paire dessiné avec le symbole de `modele`, comme EPLAN
    (« BMK (Anzeige) » saisi sur le symbole) : même définition de fonction et mêmes désignations des points de
    connexion. `nom` choisit parmi plusieurs (fonction nommée, ou de même désignation)."""
    # Une boîte noire peut représenter une fonction sans définition : sa paire est alors une fonction sans définition.
    candidates = [f for f in appareil.fonctions if f.definition_id == modele.definition_id]
    if nom:
        choisies = [f for f in candidates if nom in (f.nom, f.designation)]
        if not choisies:
            raise ErreurDepot(msg("refus.vues_ensemble.fonction_paire.2", repere=appareil.repere, nom=nom, repere2=modele.repere, nom2=modele.nom))
        candidates = choisies
    else:
        memes = [f for f in candidates if _designations(f) == _designations(modele)]
        if not memes:
            raise ErreurDepot(msg("refus.vues_ensemble.fonction_paire.3", repere=appareil.repere, valeur=', '.join(_designations(modele)) or msg("refus.commun.sans_point"), repere2=modele.repere, nom=modele.nom))
        candidates = memes
    if len(candidates) > 1:
        raise ErreurDepot(msg("refus.vues_ensemble.fonction_paire", repere=appareil.repere, liste=', '.join(f.nom for f in candidates)))
    return candidates[0]


def rattacher_paire(session: Session, placement: PlacementSymbole | BoiteNoire, appareil: Appareil, nom: str | None = None) -> Fonction:
    """Fait d'un symbole placé le **renvoi de paire d'une fonction d'un autre repère**, comme EPLAN : on saisit sur
    le symbole le repère affiché (« BMK (Anzeige) ») de l'appareil à renvoyer et on choisit le type de représentation
    « Paarverweis ». Le symbole représente alors la fonction de cet appareil de même définition et de mêmes
    désignations de points (`fonction_paire`) ; il ne porte plus la fonction d'avant, qui reste non placée si rien
    d'autre ne la représente. Page multipolaire seulement. Rend la fonction représentée.

    Une **boîte noire** se rattache de même (EPLAN admet « BMK (Anzeige) » et « Paarverweis » sur une Black Box) : sa
    fonction devient celle de l'appareil affiché, et chacun de ses points de connexion d'appareil suit : il représente
    le point de même désignation (même rang pour une désignation en double) de la fonction correspondante de
    l'appareil affiché (`fonction_paire` pour les points des autres fonctions de l'appareil de la boîte). Refusé, sans
    rien changer, si un point n'a pas de correspondant."""
    from tableau.db.depot_schemas import reattribuer_principal, reimbriquer, type_representation_pour, verifier_modifiable

    if not isinstance(placement, (PlacementSymbole, BoiteNoire)):
        raise ErreurDepot(msg("refus.vues_ensemble.rattacher_paire"))
    verifier_modifiable(placement.page)
    if appareil.projet_id != placement.page.projet_id:
        raise ErreurDepot(msg("refus.vues_ensemble.rattacher_paire.2", repere=appareil.repere))
    type_ = type_representation_pour(placement.page, "paire")
    avant = placement.fonction
    cible = fonction_paire(appareil, avant, nom)
    if isinstance(placement, BoiteNoire):
        nouveaux = _points_paire(placement, appareil, avant, cible)
        for pa, pt in nouveaux:
            pa.point = pt
    elif placement.symbole.definition_id != cible.definition_id:
        raise ErreurDepot(msg("refus.vues_ensemble.rattacher_paire.3", code=placement.symbole.code, repere=cible.repere, nom=cible.nom))
    placement.fonction = cible
    placement.type_representation = type_
    placement.principal = False
    session.flush()
    session.expire(avant, ["placements"])
    session.expire(cible, ["placements"])
    reattribuer_principal(avant)
    reattribuer_principal(cible)
    session.flush()
    reimbriquer(session, placement.page)
    return cible


def _points_paire(boite: BoiteNoire, appareil: Appareil, avant: Fonction, cible: Fonction) -> list[tuple[Any, Any]]:
    """(point de la boîte, point de l'appareil affiché qu'il représentera) ; refus si un point manque."""
    correspondances: dict[Any, Fonction] = {avant.id: cible}
    out = []
    for pa in sorted(boite.points, key=lambda x: x.ordre):
        f = pa.point.fonction
        if f.id not in correspondances:
            correspondances[f.id] = fonction_paire(appareil, f)
        g = correspondances[f.id]
        memes = [pt for pt in sorted(f.points, key=lambda x: x.ordre) if pt.marquage == pa.point.marquage]
        rang = next(i for i, pt in enumerate(memes) if pt.id == pa.point_id)
        siens = [pt for pt in sorted(g.points, key=lambda x: x.ordre) if pt.marquage == pa.point.marquage]
        if rang >= len(siens):
            raise ErreurDepot(msg("refus.vues_ensemble.rattacher_paire.point", designation=pa.point.marquage or "?", repere=g.repere,
                                  nom=g.nom))
        out.append((pa, siens[rang]))
    return out


def regler_affichage_renvois(session: Session, representation, valeur: str | None) -> None:
    """Affichage des renvois croisés d'un symbole placé ou d'une boîte noire, comme la propriété « Querverweisanzeige »
    d'EPLAN (20021) : `automatique` (défaut, vide), `jamais` (renvois masqués : renvoi de paire, renvois croisés,
    renvois de vue d'ensemble), `toujours`. L'image des contacts n'en dépend pas."""
    from tableau.db.depot_schemas import verifier_modifiable
    from tableau.db.schemas import AFFICHAGES_RENVOIS

    if not isinstance(representation, (PlacementSymbole, BoiteNoire)):
        raise ErreurDepot(msg("refus.vues_ensemble.regler_affichage_renvois"))
    v = (valeur or "").strip() or "automatique"
    if v not in AFFICHAGES_RENVOIS:
        raise ErreurDepot(msg("refus.vues_ensemble.regler_affichage_renvois.2", valeur=valeur, liste=', '.join(AFFICHAGES_RENVOIS)))
    verifier_modifiable(representation.page)
    representation.affichage_renvois = None if v == "automatique" else v
    session.flush()


# --- calcul -------------------------------------------------------------------------------------------


def _multipolaires(reps: Iterable, fid) -> list:
    """Représentations câblées multipolaires de la fonction (ni unifilaire, ni renvoi de paire, ni vue d'ensemble)."""
    from tableau.db.depot_schemas import est_cablee, est_unifilaire

    return [r for r in reps if r.fonction_id == fid and est_cablee(r) and not est_unifilaire(r)]


def controler_representations(ap: Appareil) -> list[Constat]:
    """Contrôle local (vérifiable en ligne) : une fonction n'a qu'une représentation câblée multipolaire ; la
    seconde se dessine en renvoi de paire. Les broches ont leur propre règle (`fiche.represente_plusieurs_fois`) ;
    une boîte d'automate se répartit sur plusieurs pages (comme EPLAN), chacune avec une partie des points."""
    from tableau.db.depot_fiches import est_broche

    c: list[Constat] = []
    for f in ap.fonctions:
        if est_broche(f) or f.type == "boite_automate":
            continue
        n = len(_multipolaires(f.representations, f.id))
        if n > 1:
            c.append(erreur("schema.representation_doublon", msg("schema.representation_doublon", n=n), f"{f.repere} ({f.nom})"))
    return c


def _place(representation, f: Fonction) -> tuple[Any, float] | None:
    """Clé de rendu et abscisse de la fonction `f` dans la représentation : la représentation elle-même pour un
    symbole ou une boîte de la fonction, le premier point de `f` dans une boîte de vue d'ensemble d'appareil."""
    if representation.fonction_id == f.id:
        return representation.id, representation.x
    pa = next((pa for pa in getattr(representation, "points", ()) if pa.point.fonction_id == f.id), None)
    return None if pa is None else (pa.id, pa.x)


def calculer_vues_ensemble(sc, renvoi) -> None:
    """Renvois croisés vue d'ensemble ↔ multipolaire et renvoi de paire ↔ représentation câblée (appelé par
    `calculer_schema`), et leurs constats. Les cartes d'automate gardent les renvois de leur vue d'ensemble
    automate (`depot_automates.calculer_renvois_automate`)."""
    from tableau.db.depot_schemas import type_representation

    cartes = set(sc.automates)
    fonctions = {f.id: f for ap in sc.projet.appareils for f in ap.fonctions}
    for ap in sorted(sc.projet.appareils, key=lambda a: a.repere):
        sc.constats += controler_representations(ap)
    for fid, reps in sc.representations.items():
        f = fonctions.get(fid)
        if f is None or f.appareil_id in cartes:
            continue
        multi = _multipolaires(reps, fid)
        vues = [(r, place) for r in reps if type_representation(r) == "vue_ensemble" and (place := _place(r, f)) is not None]
        paires = [r for r in reps if type_representation(r) == "paire" and r.fonction_id == fid]
        for r, (cle, x) in vues:
            sc.renvois_vue_ensemble.setdefault(cle, []).extend(renvoi(m.page, m.x, r.page, m.y) for m in multi)
            for m in multi:
                sc.renvois_vue_ensemble.setdefault(m.id, []).append(renvoi(r.page, x, m.page))
        for p in paires:
            sc.renvois_paire.setdefault(p.id, []).extend(renvoi(m.page, m.x, p.page, m.y) for m in multi)
            for m in multi:
                sc.renvois_paire.setdefault(m.id, []).append(renvoi(p.page, p.x, m.page, p.y))
        ou = f"{f.repere} ({f.nom})"
        if len(vues) > 1:
            sc.constats.append(erreur("schema.vue_ensemble_doublon", msg("schema.vue_ensemble_doublon", n=len(vues)), ou))
        if vues and not multi and f.points:
            sc.constats.append(avertissement("schema.vue_ensemble_seule", msg("schema.vue_ensemble_seule"), ou))
        if paires and not multi:
            sc.constats.append(avertissement("schema.paire_seule", msg("schema.paire_seule"), ou))


# --- lecture ------------------------------------------------------------------------------------------


def lire_representations(session: Session, appareil: Appareil, sc=None) -> dict[str, Any]:
    """Représentations de l'appareil, fonction par fonction : page, type (principale, renvoi de paire, vue
    d'ensemble) et renvois calculés (CLI, API, éditeur)."""
    from tableau.db.depot_schemas import calculer_schema, nom_page, type_representation

    if sc is None:
        sc = calculer_schema(session, appareil.projet)
    fonctions = []
    for f in sorted(appareil.fonctions, key=lambda f: f.ordre):
        lignes = []
        for r in sc.representations.get(f.id, []):
            place = _place(r, f)
            if place is None:
                continue
            cle = place[0]
            renvois = [*sc.renvois_placement.get(cle, []), *sc.renvois_paire.get(cle, []), *sc.renvois_vue_ensemble.get(cle, []),
                       *sc.renvois_unifilaire.get(cle, []), *sc.renvois_point_automate.get(cle, [])]
            lignes.append({"id": str(r.id), "type": "placement" if isinstance(r, PlacementSymbole) else "boite_noire",
                           "page": nom_page(r.page), "page_id": str(r.page_id), "representation": type_representation(r),
                           "principal": bool(r.principal) and r.fonction_id == f.id,
                           "renvois": [x.texte for x in renvois]})
        fonctions.append({"id": str(f.id), "nom": f.nom, "designation": f.designation, "repere": f.repere,
                          "representations": lignes})
    return {"id": str(appareil.id), "repere": appareil.repere, "fonctions": fonctions}


__all__ = [
    "NOMS_TYPES", "calculer_vues_ensemble", "controler_representations", "fonction_paire", "fonction_vue_ensemble",
    "lire_representations", "points_vue_ensemble", "poser_vue_ensemble", "rattacher_paire", "regler_affichage_renvois",
]
