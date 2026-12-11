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

**Portée** (« Verbindungsdefinitionspunkte platzieren » d'EPLAN sur des pages choisies) : `pages` limite la
numérotation aux connexions qui passent par ces pages ; les points ne sont posés que sur leurs tronçons de ces pages,
et le mode `tout` ne retire que les points automatiques de ces pages. **Aperçu** (`simuler`, fenêtre « Ergebnis
anzeigen » d'EPLAN) : tout est joué dans un point de sauvegarde puis annulé ; le rapport dit, connexion par connexion,
le numéro avant et après. **Nombre de points** (`points` de la règle, « Platzierung » d'EPLAN) : un par connexion, un
par tronçon, un par page ou aux deux bouts. **Remise à zéro du compteur** (`remise_a_zero` d'un format,
« Zählerrücksetzbereich ») : par structure, page ou colonne de la source.
"""

from __future__ import annotations

import re
import uuid
from fnmatch import fnmatchcase
from typing import Literal

from sqlalchemy.orm import Session

from tableau.constats import msg
from tableau.db.depot import ErreurDepot
from tableau.db.depot_projets import moteur_projet
from tableau.db.depot_schemas import SchemaCalcule, cadre, calculer_schema, nom_page, pages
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


def _segment(sc: SchemaCalcule, c: graphe.Connexion, numerotees: set[graphe.Connexion],
             chemin=None) -> tuple[uuid.UUID, int] | None:
    """Premier segment du chemin qui n'appartient qu'à cette connexion ; à défaut, le premier dont
    aucune connexion n'a encore de numéro (elles recevront le même)."""
    chemin = sc.chemins.get(c) or [] if chemin is None else chemin
    for seg in chemin:
        if all(x is c for x in sc.connexions_segment[seg]):
            return seg
    for seg in chemin:
        if not any(x in numerotees for x in sc.connexions_segment[seg]):
            return seg
    return None


def _segments_a_poser(sc: SchemaCalcule, c: graphe.Connexion, numerotees: set[graphe.Connexion], points: str,
                      choisies: set | None) -> list[tuple[uuid.UUID, int]]:
    """Tronçons où poser le numéro de `c` selon le nombre de points voulu (`points` de la règle) ; seulement sur les
    pages choisies. Les tronçons propres à la connexion d'abord ; un tronçon partagé (dérivation) seulement à défaut."""
    chemin = [seg for seg in sc.chemins.get(c) or [] if choisies is None or seg[0] in choisies]
    if not chemin:
        return []
    propres = [seg for seg in chemin if all(x is c for x in sc.connexions_segment[seg])]
    if points == "connexion" or not propres:
        seg = _segment(sc, c, numerotees, chemin)
        return [seg] if seg is not None else []
    if points == "segment":
        return propres
    if points == "page":
        premiers: dict = {}
        for seg in propres:
            premiers.setdefault(seg[0], seg)
        return list(premiers.values())
    return list(dict.fromkeys((propres[0], propres[-1])))  # extremites


class Numerotation(list):
    """Points de définition posés par la numérotation ; `bornes` : désignations de borne écrasées par le numéro de
    leur liaison, (repère avant, repère après) ; `interruptions` : clés d'interruption écrasées (avant, après) ;
    `interruptions_gardees` : clés gardées parce que le numéro est déjà la clé d'autres interruptions ;
    `changements` : connexions numérotées (`de`, `vers`, `avant`, `apres`, `page` de la source) ; `points` : les points
    posés en données simples (`page`, `x`, `y`, `numero`), lisibles même après l'aperçu ; `simulation` : aperçu, rien
    n'est écrit ; `pages` : noms des pages choisies (None : tout le projet)."""

    bornes: list[tuple[str, str]]
    interruptions: list[tuple[str, str]]
    interruptions_gardees: list[tuple[str, str]]

    def __init__(self, poses=()) -> None:
        super().__init__(poses)
        self.bornes = []
        self.interruptions = []
        self.interruptions_gardees = []
        self.changements: list[dict] = []
        self.points: list[dict] = []
        self.simulation = False
        self.pages: list[str] | None = None

    def en_dict(self) -> dict:
        return {"simulation": self.simulation, "pages": self.pages, "poses": self.points, "changements": self.changements,
                "bornes": [{"avant": a, "apres": n} for a, n in self.bornes],
                "interruptions": [{"avant": a, "apres": n} for a, n in self.interruptions],
                "interruptions_gardees": [{"cle": a, "numero": n} for a, n in self.interruptions_gardees]}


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


def numeroter_liaisons(session: Session, projet: Projet, mode: Literal["manquants", "tout"] = "manquants",
                       pages_choisies=None, simuler: bool = False) -> Numerotation:
    """Numérote les connexions sans numéro (`manquants`, idempotent) ou, après avoir retiré les points
    automatiques, toutes celles qui n'ont pas de numéro manuel (`tout`). Retourne les points posés.

    Les **groupes de formats** du standard (Formatgruppen d'EPLAN : liaisons vers un automate, des bornes, des fiches,
    potentiel PE, appareils choisis) sont traités dans leur ordre, chacun avec son schéma, son gabarit et ses
    compteurs ; les liaisons qu'aucun groupe ne prend reçoivent le format général, en dernier. Avec `ecraser_bornes`,
    la désignation d'une borne prend le numéro de la première liaison qui y est raccordée.

    `pages_choisies` (pages du projet) : seules les connexions qui y passent, points posés sur ces pages. `simuler` :
    aperçu, rien n'est écrit (point de sauvegarde annulé) ; le rapport est le même."""
    if mode not in MODES:
        raise ErreurDepot(msg("refus.liaisons.numeroter_liaisons", liste=', '.join(MODES)))
    if not simuler:
        return _numeroter(session, projet, mode, pages_choisies)
    point = session.begin_nested()
    try:
        r = _numeroter(session, projet, mode, pages_choisies)
    finally:
        point.rollback()
    r.simulation = True
    r[:] = []  # les points de l'aperçu n'existent pas : seules leurs données (`points`) restent
    return r


def _numeroter(session: Session, projet: Projet, mode: str, pages_choisies) -> Numerotation:
    liste = pages(session, projet)
    choisies = None if pages_choisies is None else {pg.id for pg in pages_choisies}
    avant: dict[tuple, str] = {}
    if mode == "tout":  # numéros d'avant, pour le rapport (les points automatiques vont être retirés)
        avant = {(c.a.id, c.b.id): c.numero for c in calculer_schema(session, projet, nuages=False).resultat.connexions if c.numero}
        for pg in liste:
            if choisies is not None and pg.id not in choisies:
                continue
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

    def choisie(c: graphe.Connexion) -> bool:
        return choisies is None or any(seg[0] in choisies for seg in sc.chemins.get(c) or [])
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
        if c in numerotees or c.type in ("barre", "directe") or c.type in regle.exclure_types or (c.potentiel.role and c.potentiel.role in regle.exclure_roles) \
                or not choisie(c):
            continue
        k = next(k for k, g in enumerate(formats) if _dans_groupe(session, g, c, fonctions, est_terre))
        par_groupe[k].append(c)
    poses = Numerotation()
    poses.pages = None if pages_choisies is None else [nom_page(pg) for pg in pages_choisies]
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
            segs = _segments_a_poser(sc, c, numerotees, regle.points, choisies)
            if not segs:
                continue  # sans chemin graphique (pont câblé) : rien où poser le numéro
            valeurs = _valeurs(session, sc, c)
            numero = par_portee.get(portee(g, c)) if g.type in PORTEES_PARTAGEES else None
            if numero is None:
                criteres = g.remise_effective  # plage de remise à zéro du compteur (page : la page même, pas son nom)
                cle = tuple(valeurs[k] for k in criteres) + ((c.a.ordre[0],) if "page" in criteres else ())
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
            for seg in segs:
                pid, k = seg
                mx, my = sc.segments[pid][k].milieu
                d = DefinitionLiaison(page=par_id[pid], x=mx, y=my, numero=numero, automatique=True)
                session.add(d)
                poses.append(d)
                poses.points.append({"page": str(pid), "nom_page": nom_page(par_id[pid]), "x": mx, "y": my, "numero": numero})
                for x in sc.connexions_segment[seg]:
                    if x not in numerotees:
                        numerotees.add(x)
                        numeros.setdefault(x, numero)
                        poses.changements.append({"de": x.a.designation, "vers": x.b.designation, "avant": avant.get((x.a.id, x.b.id)),
                                                  "apres": numero, "page": nom_page(sc.pages[x.a.ordre[0]])})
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


# --- navigateur des connexions et navigateur des interruptions (EPLAN : « Verbindungen », « Unterbrechungspunkte ») ---


def _definitions_par_segment(sc: SchemaCalcule) -> dict[tuple, list[DefinitionLiaison]]:
    par_id = {d.id: d for pg in sc.pages for d in pg.definitions_liaison}
    sortie: dict[tuple, list[DefinitionLiaison]] = {}
    for did, seg in sc.segment_definition.items():
        if did in par_id:
            sortie.setdefault(seg, []).append(par_id[did])
    return sortie


def place_connexion(sc: SchemaCalcule, c: graphe.Connexion, definitions: dict | None = None) -> dict:
    """Où est dessinée une connexion, pour le navigateur des connexions : `pages` traversées (dans l'ordre de la source
    vers la cible), `cible` (page et milieu de son premier tronçon : « Gehe zu Grafik »), `definitions` (ses points de
    définition de liaison : id, page, automatique)."""
    definitions = _definitions_par_segment(sc) if definitions is None else definitions
    chemin = sc.chemins.get(c) or []
    par_id = {pg.id: pg for pg in sc.pages}
    pages_vues = list(dict.fromkeys(pid for pid, _ in chemin))
    cible = None
    if chemin:
        pid, k = chemin[0]
        x, y = sc.segments[pid][k].milieu
        cible = {"page": str(pid), "x": x, "y": y}
    defs = list(dict.fromkeys(d for seg in chemin for d in definitions.get(seg, [])))
    return {"pages": [{"id": str(pid), "nom_page": nom_page(par_id[pid])} for pid in pages_vues], "cible": cible,
            "definitions": [{"id": str(d.id), "page": str(d.page_id), "automatique": d.automatique} for d in defs]}


def connexion_par_bouts(sc: SchemaCalcule, de: str, vers: str) -> graphe.Connexion:
    """Connexion du navigateur désignée par ses deux bouts (désignations complètes `=A1+S01-K1:13` ou sans la
    structure `-K1:13`), dans un sens ou dans l'autre."""
    def egal(b: graphe.Borne, x: str) -> bool:
        return b.designation == x or b.designation.endswith(x) and x.startswith("-") and b.designation[: -len(x)].count("-") == 0

    for c in sc.connexions_listees():
        if egal(c.a, de) and egal(c.b, vers) or egal(c.a, vers) and egal(c.b, de):
            return c
    raise ErreurDepot(msg("refus.liaisons.connexion_inconnue", de=de, vers=vers))


CHAMPS_CONNEXION = ("numero", "couleur", "section", "type_conducteur", "section_alternative")


def modifier_connexion(session: Session, projet: Projet, de: str, vers: str, **valeurs) -> list[DefinitionLiaison]:
    """Propriétés d'une connexion modifiées depuis le navigateur des connexions, comme EPLAN : les valeurs données
    (`numero`, `couleur`, `section`, `type_conducteur`, `section_alternative` (`14 AWG`) ; vide : effacée) sont écrites sur **tous ses points de
    définition de liaison** ; sans point, un point est posé au milieu de son premier tronçon propre (« an eindeutigen
    Stellen »). Un point qui reçoit un numéro devient manuel (la renumérotation `tout` le garde) ; un point qui ne
    porte plus rien est retiré. Un point posé sur un tronçon partagé (dérivation) vaut aussi pour les autres connexions
    de ce tronçon, comme sur le dessin. Retourne les points écrits."""
    from tableau.db.depot_schemas import verifier_schema

    inconnus = set(valeurs) - set(CHAMPS_CONNEXION)
    if inconnus:
        raise ErreurDepot(msg("refus.liaisons.modifier_connexion", liste=", ".join(CHAMPS_CONNEXION),
                              liste2=", ".join(sorted(inconnus))))
    lues: dict = {}
    for champ, v in valeurs.items():
        if champ == "section":
            if v in (None, ""):
                lues[champ] = None
            else:
                try:
                    lues[champ] = float(str(v).replace(",", "."))
                except ValueError:
                    raise ErreurDepot(msg("refus.liaisons.modifier_connexion.section")) from None
                if lues[champ] <= 0:
                    raise ErreurDepot(msg("refus.liaisons.modifier_connexion.section"))
        elif champ == "section_alternative":
            from tableau.db.depot_cables import texte_section_alternative

            lues[champ] = texte_section_alternative(None if v is None else str(v).strip() or None)
        else:
            v = None if v is None else str(v).strip() or None
            lues[champ] = v.upper() if v and champ == "couleur" else v
    if lues.get("couleur") and lues["couleur"] not in moteur_projet(projet).conducteurs.couleurs:
        raise ErreurDepot(msg("refus.schemas.definir_liaison", couleur=lues["couleur"]))
    sc = calculer_schema(session, projet, nuages=False)
    c = connexion_par_bouts(sc, de, vers)
    if not lues:
        return []
    definitions = _definitions_par_segment(sc)
    chemin = sc.chemins.get(c) or []
    points = list(dict.fromkeys(d for seg in chemin for d in definitions.get(seg, [])))
    if not points:
        if not any(v not in (None, "") for v in lues.values()):
            return []
        seg = _segment(sc, c, set())
        if seg is None:
            raise ErreurDepot(msg("refus.liaisons.modifier_connexion.sans_trace", de=c.a.designation, vers=c.b.designation))
        page = next(pg for pg in sc.pages if pg.id == seg[0])
        verifier_schema(page)
        mx, my = sc.segments[seg[0]][seg[1]].milieu
        d = DefinitionLiaison(page=page, x=round(mx, 4), y=round(my, 4))
        session.add(d)
        points = [d]
    ecrits = []
    for d in points:
        verifier_schema(d.page)
        for champ, v in lues.items():
            setattr(d, champ, v)
        if "numero" in lues:
            d.automatique = False
        if not any((d.numero, d.couleur, d.section, d.type_conducteur, d.paire, d.externe, d.section_alternative, d.inverse,
                    d.garder_fil)):
            d.page.definitions_liaison.remove(d)
            session.delete(d)
            continue
        ecrits.append(d)
    session.flush()
    return ecrits


def echanger_source_cible(session: Session, projet: Projet, de: str, vers: str) -> graphe.Connexion:
    """Échange la source et la cible d'une connexion (« Quelle und Ziel vertauschen » d'EPLAN) : le sens est gardé sur
    la connexion par la propriété `inverse` d'un point de définition de liaison posé à la main sur un tronçon **propre**
    à la connexion (un tronçon partagé échangerait aussi les autres connexions de la dérivation), créé au tiers de son
    plus long tronçon s'il n'y en a pas ; échanger à nouveau la retire (le point qui ne porte plus rien est retiré).

    Tout ce qui dépend d'un bout suit : la connexion (liste de liaisons, navigateur, XML, numérotation) est recalculée
    dans le nouveau sens ; le tracé imposé ou dessiné d'un fil routé (`TraceRoutage`) change de clé (`vers|de`) et est
    parcouru à l'envers (passages, points, porteurs, alignement des bouts) ; le texte « de → vers » d'une affectation de
    conducteur de câble suit (l'affectation désigne les deux points sans ordre). Un pont saisi (`ajouter_pont`) ou une
    liaison par barre de phase n'a pas de sens propre : refusé ; un pont ou une liaison directe créé d'office depuis une
    liaison dessinée (E-08-048) garde le sens de sa liaison et s'échange comme elle. Rend la connexion dans son nouveau sens."""
    from tableau.db.depot_schemas import verifier_schema

    sc = calculer_schema(session, projet, nuages=False)
    c = connexion_par_bouts(sc, de, vers)
    if (c.type != "liaison" and not c.d_office) or c.barre:  # un pont créé d'office vient d'une liaison dessinée : il a un sens
        raise ErreurDepot(msg("refus.liaisons.echanger.type", de=c.a.designation, vers=c.b.designation))
    ancien = (c.a.designation, c.b.designation)
    definitions = _definitions_par_segment(sc)
    chemin = sc.chemins.get(c) or []
    sur_chemin = list(dict.fromkeys(d for seg in chemin for d in definitions.get(seg, [])))
    if any(d.inverse for d in sur_chemin):  # déjà échangée : on revient au sens calculé
        for d in sur_chemin:
            if d.inverse:
                verifier_schema(d.page)
                d.inverse = False
                if not any((d.numero, d.couleur, d.section, d.type_conducteur, d.paire, d.externe, d.section_alternative,
                            d.garder_fil)):
                    d.page.definitions_liaison.remove(d)
                    session.delete(d)
    else:
        propres = [seg for seg in chemin if all(x is c for x in sc.connexions_segment[seg])]
        if not propres:
            raise ErreurDepot(msg("refus.liaisons.echanger.sans_troncon", de=c.a.designation, vers=c.b.designation))
        d = next((d for seg in propres for d in definitions.get(seg, []) if not d.automatique), None)
        if d is None:
            pid, k = propres[0]
            page = next(pg for pg in sc.pages if pg.id == pid)
            s = sc.segments[pid][k].sommets
            (x1, y1), (x2, y2) = max(zip(s, s[1:]), key=lambda ab: abs(ab[1][0] - ab[0][0]) + abs(ab[1][1] - ab[0][1]))
            d = DefinitionLiaison(page=page, x=round(x1 + (x2 - x1) / 3, 4), y=round(y1 + (y2 - y1) / 3, 4))
            session.add(d)
        verifier_schema(d.page)
        d.inverse = True
    session.flush()
    _suivre_les_bouts(session, projet, ancien)
    session.flush()
    session.expire_all()
    nouveau = connexion_par_bouts(calculer_schema(session, projet, nuages=False), *ancien)
    return nouveau


def garder_fil(session: Session, projet: Projet, de: str, vers: str, garder: bool = True) -> graphe.Connexion:
    """Garder un fil (E-08-048) : une liaison dessinée entre deux bornes d'un même bornier, que la règle d'EPLAN change
    d'office en pont ou en liaison directe (`appliquer_ponts_d_office`), reste une liaison à câbler (liste de liaisons,
    numérotation). Gardé par la propriété `garder_fil` d'un point de définition de liaison posé à la main sur un tronçon
    **propre** à la connexion, créé au tiers de son plus long tronçon s'il n'y en a pas (même pose que
    `echanger_source_cible`) ; `garder=False` la retire (le point qui ne porte plus rien est retiré). Refusé pour une
    connexion qui n'est pas entre deux bornes d'un même bornier. Rend la connexion recalculée."""
    from tableau.db.depot_schemas import verifier_schema

    sc = calculer_schema(session, projet, nuages=False)
    c = connexion_par_bouts(sc, de, vers)
    if not (c.d_office or c.garder_fil):
        raise ErreurDepot(msg("refus.liaisons.garder_fil.type", de=c.a.designation, vers=c.b.designation))
    definitions = _definitions_par_segment(sc)
    chemin = sc.chemins.get(c) or []
    sur_chemin = list(dict.fromkeys(d for seg in chemin for d in definitions.get(seg, [])))
    if not garder:
        for d in sur_chemin:
            if d.garder_fil:
                verifier_schema(d.page)
                d.garder_fil = False
                if not any((d.numero, d.couleur, d.section, d.type_conducteur, d.paire, d.externe, d.section_alternative,
                            d.inverse)):
                    d.page.definitions_liaison.remove(d)
                    session.delete(d)
    elif not c.garder_fil:
        propres = [seg for seg in chemin if all(x is c for x in sc.connexions_segment[seg])]
        if not propres:
            raise ErreurDepot(msg("refus.liaisons.garder_fil.sans_troncon", de=c.a.designation, vers=c.b.designation))
        d = next((d for seg in propres for d in definitions.get(seg, []) if not d.automatique), None)
        if d is None:
            pid, k = propres[0]
            page = next(pg for pg in sc.pages if pg.id == pid)
            s = sc.segments[pid][k].sommets
            (x1, y1), (x2, y2) = max(zip(s, s[1:]), key=lambda ab: abs(ab[1][0] - ab[0][0]) + abs(ab[1][1] - ab[0][1]))
            d = DefinitionLiaison(page=page, x=round(x1 + (x2 - x1) / 3, 4), y=round(y1 + (y2 - y1) / 3, 4))
            session.add(d)
        verifier_schema(d.page)
        d.garder_fil = True
    session.flush()
    session.expire_all()
    return connexion_par_bouts(calculer_schema(session, projet, nuages=False), c.a.designation, c.b.designation)


def _suivre_les_bouts(session: Session, projet: Projet, ancien: tuple[str, str]) -> None:
    """Ce qui est mémorisé par bout pour la connexion `ancien` (de, vers) passe dans l'autre sens : tracé routé imposé ou
    dessiné (clé `de|vers[#n]`, parcours inversé) et texte des affectations de conducteurs."""
    from sqlalchemy import select

    from tableau.db.projets import AffectationConducteur, Appareil, Fonction
    from tableau.db.schemas import TraceRoutage

    de, vers = ancien
    base = f"{de}|{vers}"
    for t in session.scalars(select(TraceRoutage).where(TraceRoutage.projet_id == projet.id)):
        if t.cle != base and not t.cle.startswith(base + "#"):
            continue
        t.cle = f"{vers}|{de}" + t.cle[len(base):]
        t.passages = list(reversed(t.passages or []))
        if t.porteurs:
            t.porteurs = list(reversed(t.porteurs))
        if t.points:
            t.points = _points_inverses(t.points)
    texte = f"{de} → {vers}"
    for a in session.scalars(select(AffectationConducteur).join(Fonction, AffectationConducteur.conducteur_id == Fonction.id)
                             .join(Appareil, Fonction.appareil_id == Appareil.id)
                             .where(Appareil.projet_id == projet.id, AffectationConducteur.texte == texte)):
        a.texte = f"{vers} → {de}"


def _points_inverses(points: list) -> list:
    """Points d'un tracé parcourus à l'envers : l'alignement du départ devient celui de l'arrivée (direction retournée),
    la direction d'alignement d'un point de passage aussi."""
    def oppose(v):
        return [-float(x) for x in v] if isinstance(v, (list, tuple)) else v

    sortie = []
    for p in reversed(points):
        p = list(p)
        if len(p) > 3 and isinstance(p[3], dict):
            o = dict(p[3])
            depart, arrivee = o.pop("aligne_depart", None), o.pop("aligne_arrivee", None)
            if arrivee is not None:
                o["aligne_depart"] = oppose(arrivee)
            if depart is not None:
                o["aligne_arrivee"] = oppose(depart)
            if "aligne" in o:
                o["aligne"] = oppose(o["aligne"])
            p[3] = o
        sortie.append(p)
    return sortie


def interruptions_du_projet(session: Session, projet: Projet) -> list[dict]:
    """Navigateur des interruptions (« Unterbrechungspunkte » d'EPLAN) : chaque interruption avec son nom (clé), sa
    page, son point, son potentiel, le nombre d'interruptions du même nom et ses renvois (selon la forme du standard :
    toutes, étoile, paires) ; `seule` : sans vis-à-vis (signalée par les contrôles)."""
    sc = calculer_schema(session, projet, nuages=False)
    nombre: dict[str, int] = {}
    for pg in sc.pages:
        for i in pg.interruptions:
            nombre[i.cle] = nombre.get(i.cle, 0) + 1
    sortie = []
    for pg in sc.pages:
        pot_de: dict = {}
        for k, sg in enumerate(sc.segments.get(pg.id, [])):
            for port in (sg.a, sg.b):
                if isinstance(port, tuple) and port[0] == "interruption" and (pg.id, k) in sc.potentiel_segment:
                    pot_de.setdefault(port[1], sc.potentiel_segment[(pg.id, k)])
        for i in sorted(pg.interruptions, key=lambda i: (i.y, i.x)):
            p = pot_de.get(i.id)
            renvois = sc.renvois_interruption.get(i.id, [])
            sortie.append({"id": str(i.id), "cle": i.cle, "page": str(pg.id), "nom_page": nom_page(pg), "x": i.x, "y": i.y,
                           "direction": i.direction, "potentiel": p.libelle if p is not None else None,
                           "numero_potentiel": p.numero if p is not None else None, "nombre": nombre[i.cle],
                           "renvois": [r.texte for r in renvois], "seule": not renvois})
    return sortie


def _cle_naturelle(texte: str) -> tuple:
    return tuple((0, int(x), "") if x.isdigit() else (1, 0, x) for x in re.split(r"(\d+)", texte) if x)


def arbre_connexions(session: Session, projet: Projet, sc: SchemaCalcule | None = None) -> list[dict]:
    """Vue arbre du navigateur des connexions (« Verbindungen » d'EPLAN) : par structure, puis par appareil, chaque
    connexion **sous sa source et sous sa cible** (une seule fois quand les deux bouts sont sur le même appareil).
    Structures et repères en ordre naturel (`-K2` avant `-K10`), connexions dans l'ordre de lecture ; les connexions
    externes n'y sont pas, comme dans la vue liste. Rend `[{structure, appareils: [{repere, connexions}]}]`."""
    sc = sc or calculer_schema(session, projet, nuages=False)
    structures = {ap.repere: texte_structure(ap) for ap in projet.appareils}
    par_appareil: dict[str, list[graphe.Connexion]] = {}
    for c in sorted(sc.connexions_listees(), key=lambda c: (c.a.ordre, c.b.ordre)):
        for repere in dict.fromkeys((c.a.appareil, c.b.appareil)):
            par_appareil.setdefault(repere, []).append(c)
    arbre: dict[str, list[dict]] = {}
    for repere in sorted(par_appareil, key=_cle_naturelle):
        arbre.setdefault(structures.get(repere, ""), []).append({"repere": repere, "connexions": par_appareil[repere]})
    return [{"structure": st, "appareils": arbre[st]} for st in sorted(arbre, key=_cle_naturelle)]


__all__ = ["CHAMPS_CONNEXION", "MODES", "Numerotation", "arbre_connexions", "connexion_par_bouts", "echanger_source_cible", "garder_fil",
           "interruptions_du_projet", "modifier_connexion",
           "numeroter_liaisons", "place_connexion", "reseaux"]
