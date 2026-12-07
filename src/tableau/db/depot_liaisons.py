"""Numérotation des liaisons, comme « Verbindungen nummerieren » d'EPLAN.

Le numéro d'une liaison est porté par un **point de définition de liaison** posé sur son chemin
graphique. La numérotation pose des points `automatique=True` au milieu d'un segment du chemin de
chaque connexion sans numéro (de préférence un segment qui n'appartient qu'à elle, en partant de la
source `a`) ; les numéros sont alors stockés, comme dans EPLAN, et ne bougent plus tant qu'on ne
renumérote pas tout. Les points posés à la main (`automatique=False`) ne sont jamais touchés.

Schémas (`liaisons.numerotation.type` du standard) :
- `connexion` : un numéro par connexion, compteur `{n}` sur le projet ;
- `reseau` : le même numéro pour toutes les connexions d'un **réseau** (« Netz » d'EPLAN) : les connexions reliées par
  leurs points de connexion ; un réseau s'arrête aux bornes, aux broches et aux points des fonctions (les deux côtés
  d'une borne sont deux réseaux), sauf **extension de réseau** (« Netzerweiterung », `extension_reseau` du standard :
  `bornes`, `fiches`, ou des codes de définition de fonction au-delà desquels le réseau continue) ;
- `signal` : le même numéro pour toutes les connexions d'un **signal** ; dans tableau, un potentiel ne passe que par des
  bornes, des broches, des ponts et les points d'un même point logique (aucune fonction ne « transmet » le potentiel
  comme le fait la logique de points d'EPLAN pour un fusible ou un contact), il se confond donc avec le signal
  d'EPLAN : la portée `signal` numérote comme `potentiel` ;
- `potentiel` : le même numéro pour toutes les connexions d'un potentiel, compteur par potentiel ;
- `page_colonne` : page et colonne de la source, compteur `{n}` par page et colonne ;
- `depart_arrivee` : numéro formé du point de départ et du point d'arrivée de la connexion, comme les formats
  « Quelle / Ziel » d'EPLAN (`{depart}/{arrivee}` → `-K1:13/-X1:2`) ; `{n}` n'y sert qu'en cas de doublon.

**Groupes de formats** (`liaisons.numerotation.groupes`, Formatgruppen d'EPLAN) : un format par portée (liaisons
vers un automate, des bornes, des fiches, potentiel PE, appareils choisis), traités dans l'ordre, le format général
en dernier. **Écrasement des désignations de borne** (`ecraser_bornes`) : la borne prend le numéro de sa liaison ;
**écrasement des interruptions** (`ecraser_interruptions`) : la clé des interruptions prend le numéro de la liaison
qui y passe, toutes les interruptions de même clé ensemble (une clé déjà prise par d'autres interruptions est gardée :
elle réunirait deux potentiels).

Le départ est le bout `a` de la connexion : la première borne dans l'ordre de lecture, ou l'origine quand
l'ordre de câblage est choisi au nœud.
"""

from __future__ import annotations

import uuid
from fnmatch import fnmatchcase
from typing import Literal

from sqlalchemy.orm import Session

from tableau.constats import msg
from tableau.db.depot import ErreurDepot
from tableau.db.depot_projets import moteur_projet
from tableau.db.depot_schemas import SchemaCalcule, cadre, calculer_schema, pages
from tableau.db.projets import TYPES_BROCHE, TYPES_POINT_AUTOMATE, PointConnexion, Projet, texte_structure
from tableau.db.schemas import DefinitionLiaison
from tableau.schemas import graphe
from tableau.standard.gabarit import ErreurGabarit, Gabarit
from tableau.standard.schema import PORTEES_PARTAGEES, GroupeFormat

MODES = ("manquants", "tout")


def _bout(session: Session, b: graphe.Borne) -> tuple[str, str, str]:
    """(désignation sans la structure, identifiant de l'appareil, marquage) d'un bout de connexion : `-K1:13`,
    `-K1`, `13` ; pour une borne `-X1:2`, `-X1`, `2`."""
    pt = session.get(PointConnexion, b.id)
    ap = pt.fonction.appareil if pt is not None else None
    if ap is None:
        return b.designation, b.appareil, ""
    point = b.designation[len(ap.repere):].lstrip(":") if b.designation.startswith(ap.repere) else (pt.marquage or "")
    return ap.identifiant + (f":{point}" if point else ""), ap.identifiant, point


def _valeurs(session: Session, sc: SchemaCalcule, c: graphe.Connexion) -> dict[str, object]:
    page = sc.pages[c.a.ordre[0]]
    cd = cadre(page)
    _, y, x = c.a.ordre
    arrivee = sc.pages[c.b.ordre[0]]
    (depart, depart_ap, depart_pt), (vers, vers_ap, vers_pt) = _bout(session, c.a), _bout(session, c.b)
    # `colonne` : le chemin du cadre (sa ligne en sens de report horizontal, NFPA), comme les renvois croisés
    return {"page": page.numero, "colonne": cd.chemin(x, y), "ligne": cd.ligne(y), "potentiel": c.potentiel.libelle,
            "structure": texte_structure(page), "depart": depart, "arrivee": vers, "depart_appareil": depart_ap,
            "arrivee_appareil": vers_ap, "depart_point": depart_pt, "arrivee_point": vers_pt, "arrivee_page": arrivee.numero,
            "arrivee_colonne": cadre(arrivee).chemin(c.b.ordre[2], c.b.ordre[1])}


def _segment(sc: SchemaCalcule, c: graphe.Connexion, numerotees: set[graphe.Connexion]) -> tuple[uuid.UUID, int] | None:
    """Premier segment du chemin qui n'appartient qu'à cette connexion ; à défaut, le premier dont
    aucune connexion n'a encore de numéro (elles recevront le même)."""
    chemin = sc.chemins.get(c) or []
    for seg in chemin:
        if all(x is c for x in sc.connexions_segment[seg]):
            return seg
    for seg in chemin:
        if not any(x in numerotees for x in sc.connexions_segment[seg]):
            return seg
    return None


class Numerotation(list):
    """Points de définition posés par la numérotation ; `bornes` : désignations de borne écrasées par le numéro de
    leur liaison, (repère avant, repère après) ; `interruptions` : clés d'interruption écrasées (avant, après) ;
    `interruptions_gardees` : clés gardées parce que le numéro est déjà la clé d'autres interruptions."""

    bornes: list[tuple[str, str]]
    interruptions: list[tuple[str, str]]
    interruptions_gardees: list[tuple[str, str]]

    def __init__(self, poses=()) -> None:
        super().__init__(poses)
        self.bornes = []
        self.interruptions = []
        self.interruptions_gardees = []


def reseaux(sc: SchemaCalcule, extension=(), fonctions=None) -> dict[graphe.Connexion, int]:
    """Réseau (« Netz » d'EPLAN) de chaque connexion : connexions reliées par leurs points de connexion (un pont câblé
    en est une) ; un réseau s'arrête aux fonctions (les deux côtés d'une borne, d'une broche sont deux réseaux), sauf
    au-delà des fonctions de l'**extension de réseau** (« Netzerweiterung ») : `bornes` (tous les points de la borne),
    `fiches` (les points de la broche et de sa contrepartie de même désignation dans les fiches appariées), ou un code
    de définition de fonction. Rend connexion → numéro de réseau (1, 2… dans l'ordre des connexions)."""
    from tableau.db.depot_fiches import racine_appariement

    parent: dict = {}

    def trouver(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def unir(a, b):
        ra, rb = trouver(a), trouver(b)
        if ra != rb:
            parent[rb] = ra

    extension = set(extension or ())
    for c in sc.resultat.connexions:
        unir(("p", c.a.id), ("p", c.b.id))
        if not extension or fonctions is None:
            continue
        for b in (c.a, c.b):
            f = fonctions(b)
            if f is None:
                continue
            if f.type == "borne" and "bornes" in extension or (f.definition is not None and f.definition.code in extension):
                unir(("p", b.id), ("f", f.id))
            elif f.type in TYPES_BROCHE and "fiches" in extension:
                unir(("p", b.id), ("x", racine_appariement(f.appareil).id, f.designation))
    numeros: dict = {}
    return {c: numeros.setdefault(trouver(("p", c.a.id)), len(numeros) + 1) for c in sc.resultat.connexions}


def _fonction_du_point(session: Session, b: graphe.Borne):
    pt = session.get(PointConnexion, b.id)
    return pt.fonction if pt is not None else None


def _dans_groupe(session: Session, g: GroupeFormat, c: graphe.Connexion, fonctions, pe=None) -> bool:
    """La liaison `c` est-elle de la portée du groupe de formats `g` ? `pe(c)` : liaison de terre (portée `pe`)."""
    if g.portee == "generale":
        return True
    if g.portee == "pe":
        return pe(c) if pe is not None else (c.potentiel.role or "").upper() == "PE"
    bouts = [f for f in (fonctions(c.a), fonctions(c.b)) if f is not None]
    if g.portee == "automate":
        return any(f.type in TYPES_POINT_AUTOMATE for f in bouts)
    if g.portee == "bornes":
        return any(f.type == "borne" for f in bouts)
    if g.portee == "fiches":
        return any(f.type in TYPES_BROCHE for f in bouts)
    return any(fnmatchcase(f.appareil.identifiant, m) or fnmatchcase(f.appareil.repere, m) for f in bouts for m in g.appareils)


def numeroter_liaisons(session: Session, projet: Projet, mode: Literal["manquants", "tout"] = "manquants") -> Numerotation:
    """Numérote les connexions sans numéro (`manquants`, idempotent) ou, après avoir retiré les points
    automatiques, toutes celles qui n'ont pas de numéro manuel (`tout`). Retourne les points posés.

    Les **groupes de formats** du standard (Formatgruppen d'EPLAN : liaisons vers un automate, des bornes, des fiches,
    potentiel PE, appareils choisis) sont traités dans leur ordre, chacun avec son schéma, son gabarit et ses
    compteurs ; les liaisons qu'aucun groupe ne prend reçoivent le format général, en dernier. Avec `ecraser_bornes`,
    la désignation d'une borne prend le numéro de la première liaison qui y est raccordée."""
    if mode not in MODES:
        raise ErreurDepot(msg("refus.liaisons.numeroter_liaisons", liste=', '.join(MODES)))
    liste = pages(session, projet)
    if mode == "tout":
        for pg in liste:
            for d in list(pg.definitions_liaison):
                if d.automatique:
                    pg.definitions_liaison.remove(d)
                    session.delete(d)
        session.flush()
    sc = calculer_schema(session, projet)
    regle = moteur_projet(projet).numerotation_liaisons
    formats = regle.formats()
    gabarits = [Gabarit(g.gabarit_effectif) for g in formats]

    cache: dict = {}

    def fonctions(b: graphe.Borne):
        if b.id not in cache:
            cache[b.id] = _fonction_du_point(session, b)
        return cache[b.id]

    from tableau.db.depot_cables import couleurs_pe, est_pe

    couleurs_terre = couleurs_pe(moteur_projet(projet))

    def est_terre(c: graphe.Connexion) -> bool:
        """Liaison de terre, comme le groupe « PE » d'EPLAN (type de potentiel PE) : potentiel PE par son rôle ou
        par sa couleur (vert-jaune du standard), ou bout sur une broche PE de fiche (même règle que les câbles), ou sur un point
        de nature PE (borne de terre)."""
        if est_pe(c, couleurs_terre, sc):
            return True
        return any(pt is not None and (pt.nature or "").lower() == "pe"  # point PE (borne de terre, PE d'appareil)
                   for pt in (session.get(PointConnexion, b.id) for b in (c.a, c.b)))

    connexions = sorted(sc.resultat.connexions, key=lambda c: (c.a.ordre, c.b.ordre))
    reseau = reseaux(sc, regle.extension_reseau, fonctions) if any(g.type == "reseau" for g in formats) else {}

    def portee(g: GroupeFormat, c: graphe.Connexion):
        """Clé de la portée où les connexions partagent un numéro (réseau, signal, potentiel), ou None."""
        if g.type in ("potentiel", "signal"):
            return ("potentiel", id(c.potentiel))
        if g.type == "reseau":
            return ("reseau", reseau[c])
        return None

    utilises = {c.numero for c in connexions if c.numero}
    numerotees = {c for c in connexions if c.numero}
    numeros: dict[graphe.Connexion, str] = {c: c.numero for c in connexions if c.numero}
    par_groupe: list[list[graphe.Connexion]] = [[] for _ in formats]
    for c in connexions:
        if c in numerotees or c.type in regle.exclure_types or (c.potentiel.role and c.potentiel.role in regle.exclure_roles):
            continue
        k = next(k for k, g in enumerate(formats) if _dans_groupe(session, g, c, fonctions, est_terre))
        par_groupe[k].append(c)
    poses = Numerotation()
    par_id = {pg.id: pg for pg in liste}

    for g, gabarit, groupe in zip(formats, gabarits, par_groupe):
        par_portee: dict[object, str] = {}
        if g.type in PORTEES_PARTAGEES:
            for c in connexions:
                if c.numero:
                    par_portee.setdefault(portee(g, c), c.numero)
        compteurs: dict[object, int] = {}
        for c in groupe:
            if c in numerotees:
                continue  # numérotée avec une autre connexion du même segment
            seg = _segment(sc, c, numerotees)
            if seg is None:
                continue  # sans chemin graphique (pont câblé) : rien où poser le numéro
            valeurs = _valeurs(session, sc, c)
            numero = par_portee.get(portee(g, c)) if g.type in PORTEES_PARTAGEES else None
            if numero is None:
                cle = (valeurs["page"], valeurs["colonne"], c.a.ordre[0]) if g.type == "page_colonne" else None
                n = compteurs.get(cle, g.debut)
                precedent = None
                try:
                    while True:
                        numero = gabarit.formater({**valeurs, "n": n})
                        n += 1
                        if numero not in utilises or numero == precedent:
                            break  # libre, ou gabarit sans {n} : le doublon sera signalé
                        precedent = numero
                except ErreurGabarit as exc:
                    raise ErreurDepot(msg("refus.liaisons.numeroter_liaisons.2", exc=exc)) from exc
                compteurs[cle] = n
                par_portee[portee(g, c)] = numero
            utilises.add(numero)
            pid, k = seg
            mx, my = sc.segments[pid][k].milieu
            d = DefinitionLiaison(page=par_id[pid], x=mx, y=my, numero=numero, automatique=True)
            session.add(d)
            poses.append(d)
            for x in sc.connexions_segment[seg]:
                numerotees.add(x)
                numeros.setdefault(x, numero)
    session.flush()
    if regle.ecraser_bornes:
        poses.bornes = _ecraser_bornes(session, connexions, numeros, fonctions)
    if regle.ecraser_interruptions:
        _ecraser_interruptions(session, sc, liste, connexions, numeros, poses)
    return poses


def _ecraser_interruptions(session: Session, sc: SchemaCalcule, liste, connexions, numeros: dict, poses: Numerotation) -> None:
    """Clé de chaque groupe d'interruptions (même clé) remplacée par le numéro de la première liaison (graphiquement) qui
    passe par l'une d'elles, comme l'écrasement des désignations de borne. Une clé déjà portée par d'autres
    interruptions est gardée (les deux groupes seraient réunis, et leurs potentiels avec) et signalée."""
    rang = {c: i for i, c in enumerate(connexions)}
    par_cle: dict[str, list] = {}
    for pg in liste:
        for i in pg.interruptions:
            par_cle.setdefault(i.cle, []).append(i)
    numero_de: dict[str, tuple[int, str]] = {}
    for pg in liste:
        for k, sg in enumerate(sc.segments.get(pg.id, [])):
            for port in (sg.a, sg.b):
                if not (isinstance(port, tuple) and port[0] == "interruption"):
                    continue
                cle = next((i.cle for i in pg.interruptions if i.id == port[1]), None)
                for c in sc.connexions_segment.get((pg.id, k), []):
                    if cle is not None and numeros.get(c) and (cle not in numero_de or rang[c] < numero_de[cle][0]):
                        numero_de[cle] = (rang[c], numeros[c])
    prises = set(par_cle)
    for cle, (_, numero) in sorted(numero_de.items(), key=lambda x: x[1][0]):
        if numero == cle:
            continue
        if numero in prises:
            poses.interruptions_gardees.append((cle, numero))
            continue
        for i in par_cle[cle]:
            i.cle = numero
        prises.discard(cle)
        prises.add(numero)
        poses.interruptions.append((cle, numero))
    session.flush()


def _ecraser_bornes(session: Session, connexions, numeros: dict, fonctions) -> list[tuple[str, str]]:
    """Désignation de chaque borne raccordée remplacée par le numéro de la première liaison (graphiquement) qui y
    arrive, comme l'option « Klemmenbezeichnungen überschreiben » d'EPLAN. Tous les étages de la borne le prennent."""
    from tableau.db.depot_borniers import borne_de

    faites: set = set()
    changements: list[tuple[str, str]] = []
    for c in connexions:
        numero = numeros.get(c)
        if not numero:
            continue
        for b in (c.a, c.b):
            f = fonctions(b)
            if f is None or f.type != "borne" or f.id in faites:
                continue
            etages = borne_de(f)
            faites.update(x.id for x in etages)
            if f.designation == numero:
                continue
            avant = f.repere
            for x in etages:
                x.designation = numero
            changements.append((avant, f.repere))
    session.flush()
    return changements


__all__ = ["MODES", "Numerotation", "numeroter_liaisons", "reseaux"]
