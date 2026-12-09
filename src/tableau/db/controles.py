"""Contrôles d'un projet (modèle §5), calculés à la demande.

Ils **avertissent sans bloquer** ; seule la validation d'une révision refuse les erreurs.
L'objet d'un constat est le repère complet de l'appareil (`=A1+S01-K1`).
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from tableau.constats import Constat, Gravite, avertissement, erreur, info, msg
from tableau.db.depot_projets import moteur_projet
from tableau.db.projets import TYPES_BROCHE, Appareil, Fonction, Projet, StatutRevision
from tableau.db.schemas import Page


def controler_appareils(session: Session, projet: Projet, appareils: Iterable[Appareil] | None = None) -> list[Constat]:
    """Contrôles des appareils du projet ; `appareils` les restreint à ceux-là (vérification en ligne :
    le repère en double se cherche alors parmi les appareils de même identifiant)."""
    moteur = moteur_projet(projet)
    liste = projet.appareils if appareils is None else list(appareils)
    c: list[Constat] = []
    for ap in liste:
        c += controler_appareil(moteur, ap)
    return c + controler_doublons(session, projet, None if appareils is None else liste)


def controler_doublons(session: Session, projet: Projet, appareils: list[Appareil] | None = None) -> list[Constat]:
    """Repères en double ; `appareils` : seulement ceux-là (vérification en ligne : le doublon se cherche parmi les
    appareils de même identifiant, une requête). Avec la portée d'unicité `projet` du standard, l'identifiant seul
    compte (=A1-K1 et =A2-K1 sont en double), comme pour la numérotation et les macros."""
    par_projet = moteur_projet(projet).reperage.regle.portee_unicite == "projet"

    def cle(ap: Appareil) -> str:
        return ap.identifiant if par_projet else ap.repere

    if appareils is None:
        cibles = voisins = list(projet.appareils)
    else:
        identifiants = {ap.identifiant for ap in appareils}
        voisins = list(session.scalars(select(Appareil).where(Appareil.projet_id == projet.id,
                                                              Appareil.identifiant.in_(identifiants)))) if identifiants else []
        cibles = list(appareils)
    tous = Counter(cle(ap) for ap in voisins)
    reperes = {ap.repere: tous[cle(ap)] for ap in cibles}
    return [erreur("reperage.doublon", msg("reperage.doublon.repere_present", n=n), r)
            for r, n in sorted(reperes.items()) if n > 1]


def controler_reperes(session: Session, projet: Projet, appareils: list[Appareil]) -> list[Constat]:
    """Règles du seul repère (syntaxe, lettre, doublon) : vérification en ligne d'un **renommage de structure**,
    qui change le repère de tous les appareils de la structure sans toucher à leurs fonctions ni à leurs articles."""
    from tableau.db.depot_projets import fonction_externe

    moteur = moteur_projet(projet)
    c: list[Constat] = []
    for ap in appareils:
        if ap.fonctions and all(fonction_externe(f) for f in ap.fonctions):
            continue
        c += [erreur(x.regle, x.message, ap.repere) for x in moteur.reperage.verifier(ap.identifiant)]
    return c + controler_doublons(session, projet, appareils)


def controler_appareil(moteur, ap: Appareil) -> list[Constat]:
    """Contrôles propres à un appareil : syntaxe et lettre du repère, fonctions principales, articles. Un appareil dont
    toutes les fonctions sont de représentation « externe » n'est pas contrôlé, comme EPLAN."""
    from tableau.db.depot_projets import fonction_externe

    if ap.fonctions and all(fonction_externe(f) for f in ap.fonctions):
        return []
    c: list[Constat] =[erreur(x.regle, x.message, ap.repere) for x in moteur.reperage.verifier(ap.identifiant)]
    for f in ap.principales:
        for af in f.articles:
            categorie = af.article.categorie.split("/")[0]
            c += [avertissement(x.regle, x.message, ap.repere)
                  for x in moteur.reperage.verifier_lettre_categorie(ap.identifiant, categorie)]
    designees = Counter(f.designation for f in ap.principales)
    if designees[None] > 1:
        c.append(erreur("appareil.principales", msg("appareil.principales", designees=designees[None]), ap.repere))
    # Deux fonctions principales de borne de même désignation n'ont pas le même niveau (un étage chacune) ;
    # qu'une borne n'ait qu'une borne principale est le contrôle `borne.principales`.
    cles = Counter((f.designation, f.proprietes.get("niveau")) if f.definition is not None and f.definition.type == "borne"
                   else (f.designation,) for f in ap.principales if f.designation is not None)
    for cle, n in cles.items():
        if n > 1:
            niveau = msg("appareil.niveau", niveau=cle[1]) if len(cle) == 2 and cle[1] is not None else ""
            c.append(erreur("appareil.designation", msg("appareil.designation", cle=cle[0], niveau=niveau), ap.repere))
    if not any(f.articles for f in ap.principales):
        c.append(info("appareil.article", msg("appareil.article"), ap.repere))
    # Article abandonné (contrôle 007024 d'EPLAN) : signalé sur l'appareil, avec son remplacement s'il est connu.
    abandonnes = {af.article.cle: af.article.remplacant for f in ap.fonctions for af in f.articles if af.article.abandonne}
    for cle, remplacant in sorted(abandonnes.items()):
        texte = (msg("appareil.article_abandonne.remplacant", article=cle, remplacant=remplacant) if remplacant
                 else msg("appareil.article_abandonne", article=cle))
        c.append(avertissement("appareil.article_abandonne", texte, ap.repere))
    c += controler_points_double(moteur, ap)
    c += controler_modeles_double(moteur, ap)
    from tableau.db.depot_boites_noires import controler_imbrication

    c += controler_imbrication(ap)
    if any(f.definition is not None and f.definition.type == "borne" for f in ap.fonctions):
        from tableau.db.depot_borniers import controler_bornes

        c += controler_bornes(ap)
    return c


def controler_points_double(moteur, ap: Appareil) -> list[Constat]:
    """Désignations de point de connexion en double sur un appareil (P007004 d'EPLAN) : deux points qui
    s'affichent pareil (`-G1:+`), dans une fonction ou dans deux fonctions de l'appareil. EPLAN les admet et
    les signale par ce message, réglable dans le schéma de vérification ; les points restent distincts par
    leur rang dans la fonction. Une fonction désignée (borne `-X1:1`, broche, point automate, conducteur)
    distingue ses points par sa désignation, comme le repère de borne ou de broche d'EPLAN."""
    from tableau.db.depot_schemas import designation_point

    groupes: dict[tuple[str | None, str], list] = {}
    for f in sorted(ap.fonctions, key=lambda f: f.ordre):
        if f.definition is not None and f.definition.type in ("borne", *TYPES_BROCHE):
            continue  # les points d'une borne ou d'une broche sont la borne ou la broche elle-même
        for pt in sorted(f.points, key=lambda p: p.ordre):
            groupes.setdefault((f.designation, designation_point(moteur, f, pt)), []).append(f)
    c: list[Constat] = []
    for (_, affichee), fonctions in groupes.items():
        if len(fonctions) < 2:
            continue
        noms = list(dict.fromkeys(f.nom for f in fonctions))
        detail = msg("appareil.point_double.fonctions", liste=", ".join(noms)) if len(noms) > 1 else ""
        c.append(avertissement("appareil.point_double", msg("appareil.point_double", designation=affichee, n=len(fonctions),
                                                            fonctions=detail), ap.repere))
    return c


def controler_modeles_double(moteur, ap: Appareil) -> list[Constat]:
    """Modèles de fonction en double (P007016 d'EPLAN, « Das Gerät besitzt doppelte Funktionsschablonen ») : deux
    fonctions de l'appareil tirées du modèle de fonctions de son article qui portent les mêmes désignations de points
    (deux contacts à fermeture `13 14`). Les modèles sans désignation de point ne comptent pas (comme EPLAN), ni les
    fonctions désignées (bornes, broches, points automate, conducteurs) qui se distinguent par leur désignation."""
    groupes: dict[tuple, list[Fonction]] = {}
    for f in sorted(ap.fonctions, key=lambda f: f.ordre):
        if f.gabarit_id is None or f.designation is not None or not f.points:
            continue
        cle = tuple(sorted(pt.marquage for pt in f.points))
        groupes.setdefault(cle, []).append(f)
    return [avertissement("appareil.modele_double", msg("appareil.modele_double", liste=", ".join(f.nom for f in fs),
                                                        points=" ".join(cle)), ap.repere)
            for cle, fs in groupes.items() if len(fs) > 1]


def controles_du_projet(projet: Projet, schema: str | None = None):
    """Schéma de vérification du projet (`Projet.schema_controle`), ou celui que `schema` nomme.

    Renvoie `(Controles, constats)` : un code inconnu donne un constat `controles.schema` et le
    schéma par défaut du standard, comme EPLAN qui retombe sur son schéma par défaut."""
    voulu = schema if schema is not None else projet.schema_controle
    return moteur_projet(projet).controles_tolerant(voulu)


def controler_projet(session: Session, projet: Projet, schema: str | None = None,
                     pages: Iterable[Page] | None = None, appareils: Iterable[Appareil] | None = None) -> list[Constat]:
    """Contrôles du projet, filtrés par son schéma de vérification (`--schema` pour en essayer un autre).

    `pages` : la portée du contrôle (« Prüfen » d'EPLAN sur des pages choisies dans le navigateur de pages) : seuls
    restent les constats qui touchent l'une de ces pages (`PorteeConstats`) ; les constats du projet entier (standard,
    révision, projet vide) et ceux sans page en sont exclus. Le calcul reste celui du projet entier (un repère en
    double se voit même si l'autre appareil est hors de la portée).

    `appareils` : la portée par appareil (« Klemmleiste prüfen » d'EPLAN, lancé depuis l'éditeur de bornier) : seuls
    restent les constats dont l'objet est l'un de ces appareils ou l'un de leurs points (`-X1`, `-X1:3`). Avec `pages`,
    un constat doit toucher les deux portées."""
    uniques = _controler_projet(session, projet, schema)
    if pages is None and appareils is None:
        return uniques
    portee = PorteeConstats(session, projet)
    if pages is not None:
        ids = {pg.id for pg in pages}
        uniques = [c for c in uniques if portee.pages(c) & ids]
    if appareils is not None:
        reperes = {ap.repere for ap in appareils}
        uniques = [c for c in uniques if portee.appareil(c.objet) in reperes]
    return uniques


def _controler_projet(session: Session, projet: Projet, schema: str | None = None) -> list[Constat]:
    from tableau.db.depot_schemas import controler_schema
    from tableau.db.traduction import controler_traductions

    moteur = moteur_projet(projet)
    controles, c = controles_du_projet(projet, schema)
    c += controler_appareils(session, projet)
    c += controler_schema(session, projet, filtrer=False)
    c += controler_traductions(session, projet)
    if not projet.appareils:
        c.append(info("projet.vide", msg("projet.vide"), projet.code))
    active = projet.profil.version_active
    if active is not None and active.id != projet.version_standard_id:
        c.append(info("projet.standard", msg("projet.standard", numero=projet.version_standard.numero, numero2=active.numero), projet.code))
    etapes = [v.code for v in moteur.standard.revision.visas]
    for r in projet.revisions:
        if r.statut is StatutRevision.FIGEE:
            manquants = [e for e in etapes if e not in r.visas]
            if manquants:
                c.append(avertissement("revision.visa", msg("revision.visa",
                                                            valeur=r.indice or r.base_indice or r.numero, liste=', '.join(manquants)), projet.code))
    uniques, vus = [], set()
    for x in controles.appliquer(c, mode="hors_ligne"):
        cle = (x.gravite, x.regle, x.message, x.objet)
        if cle not in vus:
            vus.add(cle)
            uniques.append(x)
    return uniques


class PorteeConstats:
    """Rattache un constat à ses pages et à son appareil, d'après son objet (comme le saut de l'éditeur, `cibleObjet`) :
    le nom complet d'une page (`=A1+S01/3`, ou suivi d'un point : `=A1+S01/3.4`) donne cette page ; un repère
    d'appareil (`=A1+S01-K1`, suivi de `:` ou d'une espace : `-K1:13`, `-K1 (…)`, le plus long qui convient) donne
    toutes les pages où l'appareil est représenté (symboles, boîtes noires, câbles, blindages, implantation)."""

    def __init__(self, session: Session, projet: Projet) -> None:
        from tableau.db.depot_schemas import nom_page, pages

        self.noms = {nom_page(pg): pg.id for pg in pages(session, projet)}
        self.reperes: dict[str, set] = {}
        for ap in projet.appareils:
            ids = set()
            for f in ap.fonctions:
                for x in (*f.placements, *f.boites_noires, *f.definitions_cable, *f.blindages, *f.implantations):
                    ids.add(x.page_id)
            self.reperes.setdefault(ap.repere, set()).update(ids)  # repère en double : les pages des deux

    def page(self, objet: str | None):
        """Page nommée par l'objet (le nom le plus long qui convient), sinon `None`."""
        if not objet:
            return None
        if objet in self.noms:
            return self.noms[objet]
        noms = [n for n in self.noms if objet.startswith(n + ".")]
        return self.noms[max(noms, key=len)] if noms else None

    def appareil(self, objet: str | None) -> str | None:
        """Repère de l'appareil visé par l'objet (le plus long qui convient), sinon `None`."""
        if not objet:
            return None
        if objet in self.reperes:
            return objet
        r = [x for x in self.reperes if objet.startswith((x + ":", x + " "))]
        return max(r, key=len) if r else None

    def pages(self, c: Constat) -> set:
        """Pages que le constat touche (vide : constat du projet entier ou objet inconnu)."""
        p = self.page(c.objet)
        if p is not None:
            return {p}
        ap = self.appareil(c.objet)
        return set(self.reperes[ap]) if ap is not None else set()


def pages_de_portee(session: Session, projet: Projet, structure: str | None = None,
                    noms: Iterable[str] | None = None) -> list[Page]:
    """Pages d'une portée de contrôle : celles sous la structure (`+S01`, niveaux inférieurs compris) et/ou nommées
    (`=A1+S01/3`, ou `3` si le numéro est unique)."""
    from tableau.db.depot_projets import lire_structure
    from tableau.db.depot_schemas import page_par_nom, pages
    from tableau.db.projets import dans_structure

    choisies = pages(session, projet)
    if structure:
        filtre = lire_structure(structure)
        choisies = [pg for pg in choisies if dans_structure(pg, filtre)]
    if noms is not None:
        voulues = {page_par_nom(session, projet, n).id for n in noms}
        choisies = [pg for pg in choisies if pg.id in voulues]
    return choisies


def resume(constats: list[Constat]) -> str:
    """Bilan des constats (`Texte` : se lit en français, se traduit à l'affichage)."""
    n = Counter(c.gravite for c in constats)
    return msg("cli.bilan", e=n[Gravite.ERREUR], a=n[Gravite.AVERTISSEMENT], i=n[Gravite.INFO])
