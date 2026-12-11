"""Macros, comme dans EPLAN : insertion (avec numérotation à l'insertion), **mise à jour des macros
insérées** et création depuis une page.

- **Insertion** (`inserer_macro`) : le contenu de la macro (appareils, symboles placés, boîtes noires,
  symboles de liaison, interruptions, points de définition, objets graphiques ; câbles avec leurs traits
  et l'affectation de leurs conducteurs ; fiches et leurs broches ; cartes d'automate avec réglages,
  adresses, mnémoniques et textes de fonction ; objets et appareils placés d'une page d'implantation)
  est **copié** dans le projet, les variables remplacées (objets de remplacement, jeux de valeurs).
  Les adresses automate de la macro sont reprises, ou laissées vides (`adresses="vider"`), comme l'option
  d'EPLAN à l'insertion ; les mnémoniques peuvent utiliser les variables (`{moteur}_marche`). Sur une
  page d'implantation, le point d'insertion et les coordonnées sont en mm réels ; un objet d'implantation
  dont la désignation est prise dans le projet est renuméroté (`R1` → `R3`). Une macro de fenêtre se
  pose sur une page, au point d'insertion (coordonnées relatives) ; une macro de page crée ses pages.
  Un identifiant déjà pris dans la même structure (ou le projet, selon la portée du standard) est
  renuméroté (`proposer_identifiant`) ; les représentations de la macro suivent leur appareil.
  Tout se fait dans une transaction imbriquée : un refus ne laisse rien.
- **Mise à jour** (`actualiser_insertion`, « Makros aktualisieren ») : une insertion garde son lien vers la
  macro (`InsertionMacro` : variante, jeu, valeurs, structure, page et point d'insertion, version et
  empreinte de la macro, objets créés). Elle est **périmée** quand l'empreinte de la macro du profil a
  changé depuis. La mise à jour repose le contenu de la macro à jour au même endroit, en gardant ce qui
  appartient au projet : repères attribués, renumérotations faites à l'insertion, valeurs des variables,
  position et pages. Un appareil est conservé, refait (même repère), ajouté ou supprimé ; une valeur
  changée dans le projet depuis l'insertion est gardée ou écrasée (`modifications`). `simulation` joue
  puis annule tout.
- **Bord de macro** (Makrokasten d'EPLAN, `BordMacro`) : un rectangle dessiné sur la page, avec le nom de la
  macro, sa variante et son **point d'insertion** ; `creer_macro_depuis_bords` fait la macro d'un nom, une
  variante par bord. **Macro de symbole** (type `symbole`) : une seule représentation ; la **macro de boîte
  noire** emporte la boîte, ses points, ses textes et graphiques libres. Les **blindages** et les **fiches d'un
  câble confectionné** passent par les macros (fiches non décrites créées comme par `creer_cable`).
- **Création** (`creer_macro`, « Macro erstellen ») : depuis une zone d'une page (macro de fenêtre ou de symbole)
  ou une page entière (macro de page), produit la macro (coordonnées relatives au point d'insertion, articles par clé),
  à écrire dans un fichier du profil (`ecrire_macro`). Les traits de câble entièrement dans la zone
  emportent leur câble et les affectations de ses conducteurs dont les deux bouts sont dans la macro ;
  sur une page d'implantation, la zone (en mm réels) emporte les objets et appareils placés qu'elle contient.
"""

from __future__ import annotations

import uuid
from collections.abc import Collection, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from sqlalchemy import select
from sqlalchemy.orm import Session

from tableau.constats import Nombre, joindre, msg, traduit
from tableau.bibliotheque import schema as sb
from tableau.bibliotheque.schema import FENETRES
from tableau.bibliotheque.macros import ErreurMacro, resoudre, transformer_point, transformer_rectangle, transformer_variante
from tableau.db import journal as _journal  # noqa: F401  (branche le journal automatique)
from tableau.db.base import maintenant
from tableau.db.depot import ErreurDepot
from tableau.db.depot_bibliotheque import macro_par_code
from tableau.db.depot_boites_noires import ajouter_point_appareil, fonction_de, poser_boite_noire
from tableau.db.depot_projets import (
    INCHANGE,
    ajouter_appareil,
    ajouter_article,
    ajouter_bornes,
    ajouter_fonction,
    appareils_meme_structure,
    lire_structure,
    moteur_projet,
    proposer_identifiant,
)
from tableau.db.depot_implantation import fonctions_placables
from tableau.ecriture_yaml import texte_yaml
from tableau.standard.reperage import MARQUE
from tableau.db.depot_schemas import (
    ajouter_interruption,
    ajouter_liaison,
    ajouter_objet,
    couper_liaison,
    creer_page,
    definir_liaison,
    definir_potentiel,
    dessiner_liaison,
    nom_page,
    pages,
    placer,
    supprimer,
)
from tableau.db.projets import ASPECTS, TYPES_BROCHE, TYPES_POINT_AUTOMATE, Appareil, Fonction, Pont, Projet, structure_de
from tableau.db.schemas import (
    AccessoireImplantation,
    Blindage,
    BoiteNoire,
    BordMacro,
    DefinitionCable,
    DefinitionLiaison,
    DefinitionPotentiel,
    InsertionMacro,
    Interruption,
    LigneLiaison,
    ObjetGraphique,
    ObjetImplantation,
    ObjetTopologie,
    Page,
    PlacementImplantation,
    PlacementSymbole,
    PointCoupure,
    SymboleLiaison,
)
from tableau.schemas.geometrie import aligner, variante as lettre_variante

ADRESSES = ("reprendre", "vider")
"""Adresses automate à l'insertion : reprises de la macro, ou laissées vides (option d'EPLAN)."""


@dataclass
class RapportMacro:
    macro: str
    type: str
    variante: str
    jeu: str | None
    pages: list[Page] = field(default_factory=list)
    """Pages créées (macro de page) ou page d'insertion (macro de fenêtre)."""
    appareils: list[Appareil] = field(default_factory=list)
    renumerotations: list[tuple[str, str]] = field(default_factory=list)
    """(repère de la macro, repère attribué) pour chaque appareil renuméroté à l'insertion."""
    objets: int = 0
    """Représentations et objets posés."""
    insertion: InsertionMacro | None = None
    """Lien gardé vers la macro du profil (mise à jour des macros insérées)."""
    rotation: int = 0
    miroir: bool = False
    representation: str | None = None
    """Type de page de la variante insérée (vide : toute page de schéma)."""
    autres: list[dict[str, Any]] = field(default_factory=list)
    """Autres représentations de la macro (variantes d'un autre type de page) : à insérer liées à celle-ci, comme EPLAN
    propose l'implantation d'une macro de schéma."""
    poses: list[Any] = field(default_factory=list)
    """Objets posés sur la page (collage du presse-papiers : l'éditeur les sélectionne)."""
    avertissements: list[str] = field(default_factory=list)
    """Ce qui n'a pas été fait comme demandé, sans refus (bord demandé pour une macro sans bord gardé), en `Texte`."""
    par_identifiant: dict[str, Appareil] = field(default_factory=dict)
    """Appareil du projet de chaque appareil de la macro (identifiant de la macro → appareil), créé ou repris
    (`existants`) : la copie de pages (`depot_pages.copier_pages`) s'en sert pour reprendre, page après page, les
    appareils déjà copiés."""

    def en_dict(self) -> dict[str, Any]:
        return {"macro": self.macro, "type": self.type, "variante": self.variante, "jeu": self.jeu,
                "rotation": self.rotation, "miroir": self.miroir, "representation": self.representation, "autres_representations": self.autres,
                "liee": str(self.insertion.liee_a_id) if self.insertion is not None and self.insertion.liee_a_id else None,
                "insertion": str(self.insertion.id) if self.insertion is not None else None,
                "pages": [{"id": str(p.id), "nom_complet": nom_page(p)} for p in self.pages],
                "appareils": [{"id": str(a.id), "repere": a.repere} for a in self.appareils],
                "renumerotations": [{"avant": a, "apres": n} for a, n in self.renumerotations], "objets": self.objets,
                "avertissements": [traduit(a) for a in self.avertissements]}

    def resume(self) -> str:
        """Résumé de l'insertion (`Texte` : se lit en français, se traduit à l'affichage)."""
        parties = [msg("cli.macro.inserer.resume", macro=self.macro, variante=self.variante,
                       jeu=msg("cli.macro.inserer.jeu", jeu=self.jeu) if self.jeu else "", appareils=len(self.appareils),
                       objets=self.objets, pages=", ".join(nom_page(p) for p in self.pages))]
        if self.renumerotations:
            parties.append(msg("cli.macro.renumerotes", liste=", ".join(f"{a} → {n}" for a, n in self.renumerotations)))
        parties += self.avertissements
        return joindre(parties, msg("cli.point_virgule")) if len(parties) > 1 else parties[0]


def _texte(structure: Mapping[str, str]) -> str:
    return "".join(f"{a}{structure[a]}" for a in ASPECTS if a in structure)


def _fusion(base: Mapping[str, str], relative: str | None) -> dict[str, str]:
    """Les aspects de la structure relative remplacent ceux de la structure d'insertion."""
    return {**base, **lire_structure(relative)}


def _pris(projet: Projet, structure: Mapping[str, str], identifiant: str) -> bool:
    if moteur_projet(projet).reperage.regle.portee_unicite == "projet":
        return any(a.identifiant == identifiant for a in projet.appareils)
    return any(a.identifiant == identifiant for a in appareils_meme_structure(projet, _texte(structure)))


def _fonction(ap: Appareil, nom: str | None, designation: str | None, definition: str | None = None) -> Fonction:
    if nom is None and designation is None and definition is None:
        return fonction_de(ap)
    f = next((f for f in sorted(ap.fonctions, key=lambda f: f.ordre)
              if (nom is None or f.nom == nom) and f.designation == designation
              and (definition is None or (f.definition is not None and f.definition.code == definition))), None)
    if f is None:
        raise ErreurDepot(msg("refus.macros.fonction", valeur=nom or '', valeur2=':' + designation if designation else '', valeur3=' (' + definition + ')' if definition else '', repere=ap.repere))
    return f


MODES_NUMEROTATION = ("si_pris", "inchanges", "numeroter", "marquer")
TYPES_NUMEROTES = ("appareils", "borniers", "fiches", "cables")


@dataclass(frozen=True)
class Numerotation:
    """Mode d'insertion des repères (fenêtre « Einfügemodus » d'EPLAN, à l'insertion d'une copie ou d'une macro,
    numerationgui_d_einfuegemodus de l'aide de la plateforme 2.9) :

    - `si_pris` (défaut de tableau) : le repère de la macro est gardé, renuméroté s'il est déjà pris ;
    - `inchanges` (« Nicht verändern ») : le repère est gardé, même pris (le doublon est signalé) ;
    - `numeroter` (« Nummerieren ») : renuméroté au premier compteur libre de sa lettre (`-F1` → `-F23`) ;
    - `marquer` (« Nummerieren mit Merker "?" ») : renuméroté et marqué (`-F1` → `-?F23`).

    `types` : catégories d'appareils numérotées (le « Nummerierungsformat » d'EPLAN dit lesquelles) ; les autres
    gardent leur repère. `prefixe` (« Bevorzugt Vorziffern nummerieren ») : pour une syntaxe à jeton devant la lettre
    (`-{blatt}{lettre}{n}`), c'est ce jeton qui avance (`3M1` → `4M1`) et non le compteur (`3M2`)."""

    mode: str = "si_pris"
    types: frozenset[str] = frozenset(TYPES_NUMEROTES)
    prefixe: bool = False

    def __post_init__(self) -> None:
        if self.mode not in MODES_NUMEROTATION:
            raise ErreurDepot(msg("refus.macros.numerotation", mode=self.mode, liste=", ".join(MODES_NUMEROTATION)))
        if not set(self.types) <= set(TYPES_NUMEROTES):
            raise ErreurDepot(msg("refus.macros.numerotation.types", valeur=", ".join(sorted(set(self.types) - set(TYPES_NUMEROTES))),
                                  liste=", ".join(TYPES_NUMEROTES)))


def _renumeroter(projet: Projet, structure: Mapping[str, str], ap: Appareil, num: Numerotation) -> str:
    """Repère de l'appareil collé en mode `numeroter` ou `marquer` : premier compteur libre de sa lettre dans la
    portée d'unicité (lui-même exclu), ou premier préfixe libre (`prefixe`)."""
    reperage = moteur_projet(projet).reperage
    lu = reperage.lire(ap.identifiant)
    if lu is None:
        raise ErreurDepot(msg("refus.macros.appareil", identifiant=ap.identifiant))
    if reperage.regle.portee_unicite == "projet":
        voisins = [x for x in projet.appareils if x is not ap]
    else:
        voisins = [x for x in appareils_meme_structure(projet, _texte(structure)) if x is not ap]
    p = reperage.regle.prefixes.produit
    pris = {x.identifiant for x in voisins} | {x.identifiant.replace(p + MARQUE, p) for x in voisins if p}
    jeton = reperage.jeton_prefixe() if num.prefixe else None
    if jeton is not None and str(lu.autres.get(jeton, "")).isdigit():
        v = int(lu.autres[jeton]) + 1
        while (nouveau := reperage.formater(lu.lettre, lu.n, **(lu.autres | {jeton: v}))) in pris:
            v += 1
    else:
        nouveau = reperage.proposer(lu.lettre, pris, **lu.autres)
    return reperage.marquer(nouveau) if num.mode == "marquer" else nouveau


def _appareil(session: Session, projet: Projet, a: sb.AppareilMacro, base: Mapping[str, str],
              rapport: RapportMacro, adresses: str = "reprendre", impose: str | None = None,
              manuel: bool = False, numerotation: Numerotation | None = None, page: Page | None = None) -> Appareil:
    """`impose` : repère imposé (mise à jour d'une insertion : l'appareil refait garde son repère et sa
    marque de repère posé à la main). Un repère venu de la macro n'est pas « posé à la main » : la
    numérotation d'ensemble des repères peut le reprendre. `numerotation` : mode d'insertion des repères
    (`Numerotation`, défaut `si_pris`). `page` : page d'insertion, qui donne le folio d'un repère renuméroté quand la
    syntaxe en porte un (`-{blatt}{lettre}{n}`) ; sans page (macro de page), celui du repère de la macro."""
    num = numerotation or Numerotation()
    structure = {k: v for k, v in _fusion(base, a.structure).items() if k != "&"}
    identifiant = impose or a.identifiant
    if impose is None and num.mode == "si_pris" and _pris(projet, structure, identifiant):  # numérotation à l'insertion, comme EPLAN
        lu = moteur_projet(projet).reperage.lire(identifiant)
        if lu is None:
            raise ErreurDepot(msg("refus.macros.appareil", identifiant=identifiant))
        if lu.parent is None:  # un repère subordonné (`-W1-X1`) suit son câble (`_lier_fiches`)
            identifiant = proposer_identifiant(session, projet, structure, lettre=lu.lettre, page=page, valeurs=lu.autres)
            rapport.renumerotations.append((_texte(structure) + a.identifiant, _texte(structure) + identifiant))
    ap = ajouter_appareil(session, projet, identifiant, structure, a.article, libelle=a.libelle,
                          proprietes=a.proprietes, definition=a.definition, manuel=manuel)
    if a.article is None and a.definition is None and any(f.principale for f in a.fonctions):
        # La macro nomme elle-même la fonction principale (contact copié seul) : pas de fonction « appareil » vide en plus.
        for vide in [f for f in ap.fonctions if f.definition is None and not f.points]:
            ap.fonctions.remove(vide)
    if "longueur" in a.proprietes:  # longueur de câble, souvent donnée par une variable : contrôlée à l'insertion
        from tableau.db.depot_cables import est_cable, lire_longueur

        lg = lire_longueur(a.proprietes["longueur"])
        if est_cable(ap) and (lg is None or lg <= 0):
            raise ErreurDepot(msg("refus.macros.appareil.2", identifiant=a.identifiant, longueur=a.proprietes['longueur']))
    for x in a.articles:
        ajouter_article(session, fonction_de(ap), x.article, x.quantite)
    for f in a.fonctions:
        ajouter_fonction(session, ap, f.definition, f.nom, f.designation, f.principale, f.marquages)
    for bm in a.bornes:
        ajouter_bornes(session, ap, bm.article, bm.nombre, bm.debut)
    if a.broches:
        from tableau.db.depot_fiches import ajouter_broches

        for br in a.broches:
            ajouter_broches(session, ap, br.type, br.nombre, br.debut, br.definition)
    if a.automate is not None or a.points_automate:
        _carte(session, ap, a, adresses)
    if impose is None and num.mode in ("numeroter", "marquer"):
        from tableau.db.depot_boites_noires import categorie_imbrication

        lu = moteur_projet(projet).reperage.lire(ap.identifiant)
        if lu is not None and lu.parent is None and categorie_imbrication(ap) in num.types:  # un repère subordonné suit son câble
            nouveau = _renumeroter(projet, structure, ap, num)
            if nouveau != ap.identifiant:
                rapport.renumerotations.append((_texte(structure) + ap.identifiant, _texte(structure) + nouveau))
                ap.identifiant = nouveau
    return ap


def _carte(session: Session, ap: Appareil, a: sb.AppareilMacro, adresses: str) -> None:
    """Carte d'automate de la macro : réglages, points ajoutés, adresses (reprises ou vidées), mnémoniques,
    textes de fonction et voies."""
    from tableau.db.depot_automates import (
        INCHANGE,
        ajouter_points_automate,
        modifier_point_automate,
        points_automate_de,
        regler_carte,
    )

    if a.automate is not None:
        r = a.automate
        regler_carte(session, ap, **{nom: getattr(r, nom) for nom in ("station", "chassis", "emplacement", "adresse_depart", "format",
                                                                      "cpu", "cpus")
                                     if getattr(r, nom) is not None})
    for pa in a.points_automate:
        if pa.type is not None:
            ajouter_points_automate(session, ap, pa.type, designations=[pa.designation])
        f = next((f for f in points_automate_de(ap) if f.designation == pa.designation), None)
        if f is None:
            raise ErreurDepot(msg("refus.macros.carte", repere=ap.repere, designation=pa.designation))
        texte = pa.texte if isinstance(pa.texte, str) else INCHANGE
        modifier_point_automate(session, f, adresse=pa.adresse if pa.adresse is not None and adresses == "reprendre" else INCHANGE,
                                mnemonique=pa.mnemonique if pa.mnemonique is not None else INCHANGE,
                                texte=texte if pa.texte is not None else INCHANGE, voie=pa.voie if pa.voie is not None else INCHANGE,
                                bus=pa.bus if pa.bus is not None else INCHANGE,
                                adresse_station=pa.adresse_station if pa.adresse_station is not None else INCHANGE,
                                poles=pa.poles if pa.poles is not None else INCHANGE,
                                **{k: getattr(pa, k) for k in ("systeme", "sens", "maitre", "reseau_physique", "interface",
                                                               "principal") if getattr(pa, k) is not None})
        if isinstance(pa.texte, dict):
            f.libelle = dict(pa.texte)
    if adresses == "vider":
        for f in points_automate_de(ap):
            f.adresse = None
    session.flush()


def _contenu(session: Session, page: Page, c: sb.ContenuMacro, dx: float, dy: float, par_id: Mapping[str, Appareil],
             rapport: RapportMacro | None = None, poses: list | None = None, rotation: int = 0) -> int:
    """Pose le contenu d'une variante (ou d'une page) de macro. `poses` recueille les objets créés, pour
    qu'une mise à jour de l'insertion sache quoi remplacer. `rotation` : rotation de la macro, appliquée ici au seul
    contenu d'implantation (le schéma est déjà tourné par `transformer_variante`)."""
    def appareil(ref: str) -> Appareil:
        if ref not in par_id:
            raise ErreurDepot(msg("refus.macros.appareil.3", ref=ref))
        return par_id[ref]

    def note(o):
        if poses is not None:
            poses.append(o)
        return o

    n = 0
    for p in c.placements:
        pose = note(placer(session, page, _fonction(appareil(p.appareil), p.fonction, p.designation, p.definition), p.x + dx, p.y + dy,
                           p.symbole, p.rotation, p.miroir, p.conducteurs, type_representation="paire" if p.paire else None))
        pose.affichage_renvois = p.renvois
        n += 1
    for b in c.boites_noires:
        boite = note(poser_boite_noire(session, page, _fonction(appareil(b.appareil), b.fonction, b.designation, b.definition), b.x + dx,
                                       b.y + dy, b.cote, largeur=b.largeur, hauteur=b.hauteur, points=b.points is None,
                                       type_representation="paire" if b.paire else None))
        boite.affichage_renvois = b.renvois
        for pt in b.points or []:
            ajouter_point_appareil(session, boite, pt.designation, pt.cote, pt.position,
                                   fonction=_fonction(boite.fonction.appareil, pt.fonction, None) if pt.fonction else None)
        for o in b.objets:  # textes et graphiques libres de la boîte noire, relatifs à son coin
            note(_poser_objet(session, page, o, boite.x, boite.y, boite))
        n += 1 + len(b.objets)
    for li in c.liaisons:
        noeud = note(ajouter_liaison(session, page, li.type, li.x + dx, li.y + dy, li.rotation))
        noeud.cibles = li.cibles  # dans les directions du symbole sans rotation, comme en base
        noeud.representation = li.representation
    for li in c.lignes_liaison:  # après les symboles et les liaisons : ses bouts s'y accrochent
        note(dessiner_liaison(session, page, li.x1 + dx, li.y1 + dy, li.x2 + dx, li.y2 + dy,
                              [[px + dx, py + dy] for px, py in li.points] if li.points else None))
    for i in c.interruptions:
        note(ajouter_interruption(session, page, i.cle, i.x + dx, i.y + dy, i.direction, i.source_etoile, i.tous_renvois))
    for d in c.potentiels:  # sur une liaison : après les symboles et les liaisons
        note(definir_potentiel(session, page, d.x + dx, d.y + dy, d.nom, d.nature, d.role, d.tension, d.couleur, d.section))
    for k in c.coupures:  # sur une liaison de l'autoconnecting : après les symboles et les liaisons
        note(couper_liaison(session, page, k.x + dx, k.y + dy))
    for d in c.definitions_liaison:
        note(definir_liaison(session, page, d.x + dx, d.y + dy, d.numero, d.couleur, d.section, d.type_conducteur, d.paire,
                             d.externe, d.section_alternative, d.inverse, d.garder_fil))
    for o in c.objets:
        note(_poser_objet(session, page, o, dx, dy))
    if c.traits_cable or c.blindages:
        from tableau.db.depot_cables import conducteur_par_designation, poser_blindage, poser_cable

        for t in c.traits_cable:
            note(poser_cable(session, page, appareil(t.appareil), t.x1 + dx, t.y1 + dy, t.x2 + dx, t.y2 + dy))
        for bl in c.blindages:  # symbole de blindage et son point de blindage
            w = appareil(bl.appareil)
            cible = conducteur_par_designation(w, bl.conducteur) if bl.conducteur else w
            note(poser_blindage(session, page, cible, bl.x1 + dx, bl.y1 + dy, bl.x2 + dx, bl.y2 + dy, bl.raccord, bl.direction))
    n += _implantation(session, page, c, dx, dy, appareil, rapport, note, rotation)
    n += _topologie(session, page, c, dx, dy, rapport, note)
    return (n + len(c.liaisons) + len(c.lignes_liaison) + len(c.interruptions) + len(c.potentiels) + len(c.definitions_liaison) + len(c.coupures) + len(c.objets)
            + len(c.traits_cable) + len(c.blindages))


def nom_macro(macro: sb.Macro) -> dict[str, str] | str:
    """Nom de la macro pour un message, comme EPLAN nomme une macro par sa description plutôt que par son fichier :
    multilingue (lu dans la langue du message), à défaut son code."""
    noms = {k: v for k, v in (macro.nom or {}).items() if v}
    return noms or macro.code


def _poser_objet(session: Session, page: Page, o: sb.ObjetMacro, dx: float, dy: float, boite: BoiteNoire | None = None):
    return ajouter_objet(session, page, o.type, o.x + dx, o.y + dy, o.contenu, o.largeur, o.hauteur,
                         None if o.x2 is None else o.x2 + dx, None if o.y2 is None else o.y2 + dy,
                         [[px + dx, py + dy] for px, py in (o.points or [])] or None, o.epaisseur, o.style, o.ferme, boite,
                         o.textes, o.lien, o.taille_texte, o.angle, o.rempli, o.alignement,
                         [[[px + dx, py + dy] for px, py in c] for c in o.ilots] if o.ilots else None, o.fleches,
                         o.filtre)


def _completer_fiches(session: Session, projet: Projet, appareils: list[sb.AppareilMacro]) -> list[sb.AppareilMacro]:
    """Câble confectionné de la macro : chaque fiche de son article que la macro ne décrit pas (`cable` et
    `fiche_cable`) est ajoutée, comme à la création du câble (`creer_cable`). Son identifiant dans la macro est le
    prochain libre de la lettre des fiches : il ne dépend que de la macro, une mise à jour la retrouve."""
    from tableau.db.depot_cables import article_est_confectionne
    from tableau.db.depot_projets import _article

    resultat = list(appareils)
    moteur = moteur_projet(projet)
    for a in appareils:
        if not a.article:
            continue
        art = _article(session, projet.profil, a.article)
        if art is None or not article_est_confectionne(art):
            continue
        decrites = {x.fiche_cable for x in resultat if x.cable == a.identifiant}
        for fiche in art.fiches or []:
            if fiche["nom"] in decrites:
                continue
            lettre = moteur.reperage.lettre_pour_categorie("fiche")
            identifiant = moteur.reperage.sous_repere(a.identifiant, fiche["nom"])
            if not identifiant:  # le folio éventuel de la syntaxe (`{blatt}`) : celui du câble
                lu = moteur.reperage.lire(a.identifiant)
                autres = dict(lu.autres) if lu is not None else {}
                if moteur.reperage.jetons_manquants(autres):
                    raise ErreurDepot(msg("refus.projets.proposer_identifiant.folio", syntaxe=moteur.reperage.regle.syntaxe_produit,
                                          liste=", ".join(sorted(moteur.reperage.jetons_manquants(autres)))))
                identifiant = moteur.reperage.proposer(lettre, [x.identifiant for x in resultat], **autres)
            resultat.append(sb.AppareilMacro(identifiant=identifiant, structure=a.structure, article=fiche["article"],
                                             cable=a.identifiant, fiche_cable=fiche["nom"]))
    return resultat


def _lier_fiches(session: Session, appareils: list[sb.AppareilMacro], par_id: Mapping[str, Appareil]) -> None:
    """Rattache les fiches au câble confectionné de la macro (`Appareil.cable`, `fiche_cable`)."""
    from tableau.db.depot_cables import _article_du_cable, est_cable

    for a in appareils:
        if a.cable is None:
            continue
        w = par_id.get(a.cable)
        if w is None or not est_cable(w):
            raise ErreurDepot(msg("refus.macros.lier_fiches", identifiant=a.identifiant, cable=a.cable))
        art = _article_du_cable(w)
        if art is None or a.fiche_cable not in {x["nom"] for x in art.fiches or []}:
            raise ErreurDepot(msg("refus.macros.lier_fiches.2", identifiant=a.identifiant, fiche_cable=a.fiche_cable, repere=w.repere))
        x = par_id[a.identifiant]
        x.cable, x.fiche_cable = w, a.fiche_cable
        if x.identifiant.startswith(a.cable) and w.identifiant != a.cable:  # repère subordonné : il suit le câble renuméroté
            lu = moteur_projet(w.projet).reperage.lire(x.identifiant)
            if lu is not None and lu.parent == a.cable:
                x.identifiant = w.identifiant + x.identifiant[len(a.cable):]
    from tableau.db.depot_fiches import apparier_fiches

    for a in appareils:  # fiches de plusieurs appareils : la fiche mâle appariée à la fiche femelle
        if a.fiche_appariee is None:
            continue
        femelle = par_id.get(a.fiche_appariee)
        if femelle is None:
            raise ErreurDepot(msg("refus.macros.lier_fiches.3", identifiant=a.identifiant, fiche_appariee=a.fiche_appariee))
        apparier_fiches(session, par_id[a.identifiant], femelle)
    from tableau.db.depot_automates import points_automate_de, relier_ports

    for a in appareils:  # liaisons de bus entre les cartes de la macro
        for lb in a.liaisons_bus:
            carte = par_id[a.identifiant]
            autre, port = lb.vers.rsplit(":", 1)
            if autre not in par_id:
                raise ErreurDepot(msg("refus.macros.lier_fiches.4", identifiant=a.identifiant, port=lb.port, autre=autre))
            pa = next((f for f in points_automate_de(carte) if f.designation == lb.port), None)
            pb = next((f for f in points_automate_de(par_id[autre]) if f.designation == port), None)
            if pa is None or pb is None:
                raise ErreurDepot(msg("refus.macros.lier_fiches.5", identifiant=a.identifiant, port=lb.port, vers=lb.vers))
            cable = None
            if lb.cable is not None:
                cable = par_id.get(lb.cable)
                if cable is None:
                    raise ErreurDepot(msg("refus.macros.lier_fiches.6", identifiant=a.identifiant, port=lb.port, cable=lb.cable))
            relier_ports(session, pa, pb, cable)
    session.flush()


def _topologie(session: Session, page: Page, c: sb.ContenuMacro, dx: float, dy: float, rapport: RapportMacro | None,
               note=lambda o: o) -> int:
    """Réseau de topologie d'une macro : points et cibles d'abord, puis les chemins, accrochés par leur rang. Une
    désignation prise dans le projet est renumérotée ; une structure inconnue ou qui a déjà son point de routage de
    structure donne un point simple ; une cible dont l'appareil est absent du projet ou y a déjà sa cible devient un
    point de routage (le réseau reste relié)."""
    if not c.objets_topologie:
        return 0
    from tableau.db import depot_topologie as dt

    projet = page.projet
    existants = dt.objets_du_projet(session, projet)
    pris = {o.designation for o in existants}
    structures = {o.structure.texte for o in existants if o.structure is not None}
    cibles = {o.appareil_id for o in existants if o.appareil_id}
    poses: dict[int, Any] = {}

    def designation(o) -> str | None:
        return o.designation if o.designation and o.designation not in pris else None

    def renumerote(o, x) -> None:
        pris.add(x.designation)
        if o.designation and x.designation != o.designation and rapport is not None:
            rapport.renumerotations.append((o.designation, x.designation))

    for k, o in enumerate(c.objets_topologie):
        if o.type == "chemin":
            continue
        x = None
        if o.type == "cible":
            ap = next((a for a in projet.appareils if a.repere == o.appareil), None)
            if ap is not None and ap.id not in cibles:
                x = dt.ajouter_cible(session, page, ap, o.x + dx, o.y + dy)
                cibles.add(ap.id)
        if x is None:
            structure = None
            if o.type == "point" and o.structure and o.structure not in structures and any(s.texte == o.structure for s in projet.structures):
                structure = o.structure
                structures.add(structure)
            x = dt.ajouter_point(session, page, o.x + dx, o.y + dy, designation(o) if o.type == "point" else None, structure,
                                 o.longueur if o.type == "point" else None, couper=False)
            renumerote(o if o.type == "point" else sb.ObjetTopologieMacro(type="point", x=0, y=0), x)
        poses[k] = note(x)
    for o in c.objets_topologie:
        if o.type != "chemin":
            continue
        if any(b is not None and b not in poses for b in (o.depart, o.arrivee)):
            raise ErreurDepot(msg("refus.macros.topologie"))
        x = dt.ajouter_chemin(session, page, [[px + dx, py + dy] for px, py in o.points or []],
                              poses.get(o.depart) if o.depart is not None else None,
                              poses.get(o.arrivee) if o.arrivee is not None else None, designation(o), o.longueur, o.type_chemin,
                              o.section, points_auto=False)
        renumerote(o, x)
        note(x)
    return len(c.objets_topologie)


def _implantation(session: Session, page: Page, c: sb.ContenuMacro, dx: float, dy: float, appareil,
                  rapport: RapportMacro | None, note=lambda o: o, rotation: int = 0) -> int:
    """Objets d'implantation (renumérotés si leur désignation est prise) puis appareils placés, en mm réels.
    `rotation` : la macro tournée entière autour du point d'insertion (dx, dy), une fois tout posé (les dimensions
    des appareils viennent de leurs articles)."""
    if not c.objets_implantation and not c.appareils_implantation:
        return 0
    from tableau.db import depot_implantation as di

    if rotation:
        poses: list = []
        noter = note

        def note(o):
            poses.append(o)
            return noter(o)

    objets = {}
    pris = {o.designation for o in [*di._objets_du_projet(session, page.projet), *di._accessoires_du_projet(session, page.projet)]}
    for o in c.objets_implantation:
        voulue = o.designation if o.designation and o.designation not in pris else None
        x = note(di.ajouter_objet(session, page, o.type, o.x + dx, o.y + dy, o.longueur, o.largeur, o.hauteur, o.article, o.vertical, voulue,
                                  forme=o.forme, points=o.points if o.forme == "contour" else None))
        pris.add(x.designation)
        if o.type == "chemin" and (o.z is not None or o.z2 is not None):
            di.regler_chemin(session, x, o.z if o.z is not None else di.INCHANGE, o.z2 if o.z2 is not None else di.INCHANGE)
        if o.type == "jeu_barres" and o.barres:
            from tableau.db.depot_barres import REGLAGES_JEU, regler_jeu_barres

            regler_jeu_barres(session, x, **{k: v for k, v in o.barres.items() if k in REGLAGES_JEU})
        if o.type == "passage":
            di.regler_passage(session, x, **{k: getattr(o, k) for k in di.REGLAGES_PASSAGE if getattr(o, k) is not None})
        if o.type == "plage" and (o.z is not None or o.z2 is not None):
            di.regler_plage(session, x, **{k: getattr(o, k) for k in di.REGLAGES_PLAGE if getattr(o, k) is not None})
        if o.type == "zone_interdite" and o.portee is not None:  # zone verrouillée (placement) ou les deux
            di.regler_zone(session, x, o.portee)
        if o.legende is not None:  # légende d'armoire de la plaque (sa légende de fenêtre reprend sa place par défaut)
            di.regler_legende(session, x, o.legende)
        if o.type == "armoire" and o.thermique:  # conception thermique du champ, portée par l'armoire
            from tableau.db.depot_thermique import REGLAGES, regler_thermique

            regler_thermique(session, x, **{k: o.thermique[k] for k in REGLAGES if k in o.thermique})
        for acc in o.accessoires:  # accessoires du rail : butées, plaques d'extrémité, séparateurs
            voulu = acc.designation if acc.designation and acc.designation not in pris else None
            position = None if acc.position is None else acc.position + (dx if x.horizontal else dy)
            source = x if acc.de == "rail" else _source_macro(appareil, acc.de) if acc.de else None
            a = note(di.ajouter_accessoire(session, x, acc.type, position, acc.article, acc.largeur, voulu, source))
            pris.add(a.designation)
            if acc.designation and a.designation != acc.designation and rapport is not None:
                rapport.renumerotations.append((acc.designation, a.designation))
        if o.designation:
            objets[o.designation] = x
            if x.designation != o.designation and rapport is not None:
                rapport.renumerotations.append((o.designation, x.designation))
    for q in c.appareils_implantation:
        ap = appareil(q.appareil)
        placables = di.fonctions_placables(ap)
        f = next((f for f in placables if q.designation is None or f.designation == q.designation), None)
        if f is None:
            raise ErreurDepot(msg("refus.macros.implantation", repere=ap.repere, valeur=':' + q.designation if q.designation else ''))
        if q.rail is not None and q.rail not in objets:
            raise ErreurDepot(msg("refus.macros.implantation.2", rail=q.rail))
        pose = di.placer_fonction(session, page, f, q.x + dx, q.y + dy, objets[q.rail] if q.rail else None, q.rotation, q.article)
        if q.degagements is not None:  # dégagements propres au placement copié
            pose.degagements = q.degagements.model_dump(mode="json")
        if q.adaptateur is not None and di.sur_jeu_barres(pose):  # adaptateur de jeu de barres
            from tableau.db.depot_barres import regler_adaptateur

            regler_adaptateur(session, pose, q.adaptateur)
        if q.poles and di.sur_jeu_barres(pose):  # pôles du jeu de barres pris par l'appareil
            from tableau.db.depot_barres import regler_poles

            regler_poles(session, pose, q.poles)
        note(pose)
    if rotation:
        _tourner_implantation(session, poses, rotation, dx, dy)
    return (len(c.objets_implantation) + len(c.appareils_implantation)
            + sum(len(o.accessoires) for o in c.objets_implantation))


def _tourner_implantation(session: Session, poses: list, rotation: int, ox: float, oy: float) -> None:
    """Contenu d'implantation posé, tourné entier autour du point d'insertion (ox, oy) : chaque rectangle (objet,
    accessoire, appareil placé) tourne autour du point, un rail horizontal devient vertical à 90 et 270° (il garde ses
    appareils et ses accessoires), un appareil placé tourne de la rotation de la macro (sens du SVG, horaire, soit
    une rotation trigonométrique de -rotation), les sommets d'une
    découpe en contour et les profondeurs d'un chemin de routage (début, fin) suivent."""
    for o in poses:
        x0, y0 = o.x, o.y
        o.x, o.y, o.largeur, o.hauteur = transformer_rectangle(o.x, o.y, o.largeur, o.hauteur, rotation, ox, oy)
        if isinstance(o, PlacementImplantation):
            # La macro tourne dans le sens du SVG (horaire à l'écran, comme les positions ci-dessus) ; la rotation
            # d'un appareil placé se compte dans le sens trigonométrique vu de face : elle diminue d'autant.
            o.rotation = ((o.rotation or 0) - rotation) % 360
        elif isinstance(o, ObjetImplantation):
            props = dict(o.proprietes or {})
            if props.get("points"):  # découpe en contour : sommets relatifs au coin
                props["points"] = [[round(px - o.x, 2) + 0.0, round(py - o.y, 2) + 0.0] for px, py in
                                   (transformer_point(x0 + float(p[0]), y0 + float(p[1]), rotation, ox, oy) for p in props["points"])]
            if o.type == "chemin" and ("z" in props or "z2" in props):
                # le début du chemin était son coin haut gauche : s'il est passé au bout, début et fin s'échangent
                dx, dy = transformer_point(x0, y0, rotation, ox, oy)
                if abs((dx - o.x) if o.horizontal else (dy - o.y)) > 1e-6:
                    props["z"], props["z2"] = props.get("z2"), props.get("z")
                    props = {k: v for k, v in props.items() if v is not None}
            o.proprietes = props
    session.flush()


def _source_macro(appareil, de: str):
    """Fonction d'un appareil de la macro (`-K1` : sa fonction placable ; `-X1:3` : la borne 3), source d'un
    accessoire posé depuis la liste d'accessoires de son article."""
    from tableau.db import depot_implantation as di

    nom, _, designation = de.partition(":")
    ap = appareil(nom)
    f = next((f for f in di.fonctions_placables(ap) if not designation or f.designation == designation), None)
    if f is None:
        raise ErreurDepot(msg("refus.macros.source_macro", de=de))
    return f


def _points_macro(ap: Appareil, ref: str) -> set:
    """Points de connexion désignés par `-X1:3` dans la macro : ceux de la borne ou de la broche 3 de l'appareil, à
    défaut ceux de marquage 3."""
    x = ref.rsplit(":", 1)[1]
    ids = {pt.id for f in ap.fonctions if f.designation == x and f.type in ("borne", *TYPES_BROCHE, *TYPES_POINT_AUTOMATE)
           for pt in f.points}
    return ids or {pt.id for f in ap.fonctions for pt in f.points if pt.marquage == x}


def _affectations(session: Session, projet: Projet, affectations: list[sb.AffectationMacro], par_id: Mapping[str, Appareil]) -> None:
    """Affecte les conducteurs des câbles de la macro aux connexions désignées par leurs bouts, une fois tout posé."""
    from tableau.db.depot_cables import _affecter, conducteur_par_designation
    from tableau.db.depot_schemas import calculer_schema

    sc = calculer_schema(session, projet)
    for x in affectations:
        refs = {}
        for ref in (x.cable, x.de.rsplit(":", 1)[0], x.vers.rsplit(":", 1)[0]):
            if ref not in par_id:
                raise ErreurDepot(msg("refus.macros.affectations.3", ref=ref))
        cable = par_id[x.cable]
        cc = sc.cables.get(cable.id)
        if cc is None:
            raise ErreurDepot(msg("refus.macros.affectations", repere=cable.repere))
        for cle, ref in (("de", x.de), ("vers", x.vers)):
            refs[cle] = _points_macro(par_id[ref.rsplit(":", 1)[0]], ref)
        c = next((c for c in cc.coupees if (c.a.id in refs["de"] and c.b.id in refs["vers"])
                  or (c.b.id in refs["de"] and c.a.id in refs["vers"])), None)
        if c is None:
            raise ErreurDepot(msg("refus.macros.affectations.2", de=x.de, vers=x.vers, cable=x.cable))
        _affecter(session, conducteur_par_designation(cable, x.conducteur), c, x.automatique)


def _variante_pour(macro: sb.Macro, variante: str | None, page: Page | None) -> str | None:
    """Variante choisie, ou à défaut la première de la représentation de la page (type de page), puis la première
    sans représentation, puis la première (comme EPLAN, qui prend la représentation du type de la page)."""
    if variante is not None or page is None or macro.type == "page":
        return variante
    for voulu in (page.type, None):
        v = next((x for x in macro.variantes if x.representation == voulu), None)
        if v is not None:
            return v.code
    return None


def _autres_representations(macro: sb.Macro, v: sb.VarianteMacro, page: Page | None) -> list[dict[str, Any]]:
    """Variantes de la macro d'un autre type de page que celle insérée (une seule par type, la première)."""
    if page is None or macro.type == "page":
        return []
    ici = v.representation or page.type
    vus, autres = {ici}, []
    for x in macro.variantes:
        rep = x.representation or "multipolaire"
        if x.code != v.code and rep not in vus:
            vus.add(rep)
            autres.append({"variante": x.code, "representation": rep})
    return autres


def _appareils_lies(session: Session, liee: InsertionMacro) -> dict[str, Appareil]:
    """Appareils de l'insertion liée, par identifiant dans la macro (ceux supprimés depuis manquent)."""
    par_id: dict[str, Appareil] = {}
    for e in liee.appareils:
        try:
            ap = session.get(Appareil, uuid.UUID(str(e["id"])))
        except ValueError:
            ap = None
        if ap is not None:
            par_id[str(e["macro"])] = ap
    return par_id


def inserer_macro(session: Session, page_ou_projet: Page | Projet, code: str, x: float = 0, y: float = 0,
                  variante: str | None = None, jeu: str | None = None, valeurs: Mapping[str, str] | None = None,
                  structure: str | None = None, numero: str | int | None = None, adresses: str = "reprendre",
                  rotation: int = 0, liee: InsertionMacro | None = None, miroir: bool = False,
                  bord: bool = False, *, contenu: sb.Macro | None = None,
                  existants: Mapping[str, Appareil] | None = None,
                  numerotation: Numerotation | None = None, numeros: list[str] | None = None) -> RapportMacro:
    """Insère la macro `code` du profil du projet.

    - Macro de fenêtre : sur la page donnée, au point (x, y) ; les appareils prennent la structure de la
      page (sans `&`), ou `structure`.
    - Macro de page : crée ses pages dans le projet, de structure `structure` (à défaut celle de la page
      donnée), numérotées à partir de `numero` (à défaut, à la suite de la dernière page de cette
      structure) plus leur numéro relatif moins un ; x et y sont ignorés.

    `variante` : code de la variante de représentation (défaut : la première de la représentation de la page,
    comme EPLAN) ; `jeu` : jeu de valeurs ; `valeurs` : valeurs saisies (priment sur le jeu et les défauts) ;
    `adresses` : adresses automate de la macro reprises (`reprendre`) ou laissées vides (`vider`) ; `rotation` :
    macro de fenêtre, de symbole ou d'implantation tournée entière autour du point d'insertion (0, 90, 180, 270 ; sens
    du SVG) ; `miroir` : macro de fenêtre ou de symbole retournée entière (axe vertical passant par le point
    d'insertion), avant la rotation. Une macro de page ne se tourne ni ne se retourne.

    `bord` : le bord de macro (Makrokasten) est posé aussi, autour du contenu, en usage `referencant` (« insérer aussi
    le bord de macro » d'EPLAN) ; il fait partie de l'insertion (la mise à jour le remplace). Une macro sans bord
    gardé (`cadre`) n'en pose pas, et le rapport le dit (`avertissements`).

    `liee` : insertion de la même macro dont on pose une **autre représentation** (l'implantation d'une macro de
    schéma, comme les variantes par type de page d'EPLAN) : aucun appareil n'est créé, les objets posés visent
    les appareils de l'insertion liée, avec ses valeurs de variables. Rien n'est écrit en cas de refus.

    `contenu` : macro déjà lue, hors du profil (le presse-papiers de l'éditeur, `coller`) : aucun lien d'insertion n'est
    gardé, ses textes ne sont pas des variables. `existants` : appareils du projet repris tels quels (identifiant de la
    macro → appareil), sans en créer ni renuméroter (coller ce qui a été coupé). `numerotation` : mode d'insertion des repères
    (`Numerotation`, fenêtre « Einfügemodus » d'EPLAN). `numeros` : macro de page, numéro de chaque page créée (dans
    l'ordre des pages de la macro), au lieu de `numero` plus le numéro relatif (copie de pages, numéros libres : `10a`)."""
    if adresses not in ADRESSES:
        raise ErreurDepot(msg("refus.macros.inserer_macro", liste=', '.join(ADRESSES)))
    page = page_ou_projet if isinstance(page_ou_projet, Page) else None
    projet = page.projet if page is not None else page_ou_projet
    mdb = macro_par_code(session, projet.profil, code) if contenu is None else None
    macro = mdb.lire() if contenu is None else contenu
    if liee is not None:
        if liee.code != code or liee.projet_id != projet.id:
            raise ErreurDepot(msg("refus.macros.inserer_macro.5", code=code))
        if macro.type == "page":
            raise ErreurDepot(msg("refus.macros.inserer_macro.6"))
        jeu, valeurs = liee.jeu, dict(liee.valeurs or {}) | dict(valeurs or {})
    variante = _variante_pour(macro, variante, page)
    try:
        appareils, v = resoudre(macro, variante, jeu, valeurs, strict=contenu is None)
        v = transformer_variante(v, rotation, miroir)
    except ErreurMacro as exc:
        raise ErreurDepot(str(exc)) from None
    if page is not None and macro.type != "page" and v.representation is not None and v.representation != page.type:
        genre = "d'implantation" if v.representation == "implantation" else v.representation
        raise ErreurDepot(msg("refus.macros.inserer_macro.2", code=v.code, code2=code, representation=v.representation, nom_page=nom_page(page), genre=genre))
    if liee is not None and liee.variante == v.code:
        raise ErreurDepot(msg("refus.macros.inserer_macro.3", code=v.code))
    appareils = _completer_fiches(session, projet, appareils) if liee is None else []
    if macro.type in FENETRES and page is not None:
        from tableau.db.depot_schemas import verifier_modifiable

        verifier_modifiable(page)
    if macro.type in FENETRES and page is None:
        raise ErreurDepot(msg("refus.macros.inserer_macro.4", valeur=msg("refus.commun.symbole") if macro.type == "symbole" else msg("refus.commun.fenetre"), code=code))
    if structure is not None:
        base = lire_structure(structure)
    else:
        base = {a: r.code for a, r in structure_de(page).items()} if page is not None else {}
    rapport = RapportMacro(macro.code, macro.type, v.code, jeu, rotation=int(rotation or 0) % 360, miroir=bool(miroir),
                           representation=v.representation,
                           autres=[a for a in _autres_representations(macro, v, page) if liee is None or a["variante"] != liee.variante])
    poses: list[Any] = []
    relatifs: list[int] = []
    with session.begin_nested():
        par_id: dict[str, Appareil] = _appareils_lies(session, liee) if liee is not None else {}
        for a in appareils:
            if existants and a.identifiant in existants:
                par_id[a.identifiant] = existants[a.identifiant]
                continue
            par_id[a.identifiant] = ap = _appareil(session, projet, a, base, rapport, adresses, numerotation=numerotation,
                                                   page=page if macro.type in FENETRES else None)
            rapport.appareils.append(ap)
        _lier_fiches(session, appareils, par_id)
        if macro.type in FENETRES:
            rapport.pages.append(page)
            dx, dy = (round(x, 1), round(y, 1)) if page.type == "implantation" else (aligner(x), aligner(y))
            rapport.objets += _contenu(session, page, v, dx, dy, par_id, rapport, poses, rapport.rotation)
            if bord and _poser_bord(session, page, macro, v, dx, dy, poses) is None:
                rapport.avertissements.append(msg("macros.sans_bord", nom=nom_macro(macro), code=macro.code))
        else:
            if numero is None:
                texte = _texte(base)
                nums = [int(p.numero) for p in pages(session, projet) if p.numero.isdigit()
                        and _texte({a: r.code for a, r in structure_de(p).items()}) == texte]
                debut = max(nums, default=0) + 1
            else:
                try:
                    debut = int(numero)
                except ValueError:
                    raise ErreurDepot(msg("refus.macros.inserer_macro.7", numero=numero)) from None
            numero = str(debut)
            if numeros is not None and len(numeros) != len(v.pages):
                raise ErreurDepot(msg("refus.macros.inserer_macro.numeros", n=len(numeros), pages=len(v.pages)))
            for i, pm in enumerate(sorted(v.pages, key=lambda p: p.numero)):
                pg = creer_page(session, projet, numeros[i] if numeros is not None else str(debut + pm.numero - 1), pm.nom, _fusion(base, pm.structure), pm.type, pm.cartouche,
                                pm.echelle, pm.formulaire, pm.vue)
                rapport.pages.append(pg)
                relatifs.append(pm.numero)
                rapport.objets += _contenu(session, pg, pm, 0, 0, par_id, rapport, poses)
        session.flush()
        if v.affectations:
            _affectations(session, projet, v.affectations, par_id)
            session.flush()
        rapport.par_identifiant = dict(par_id)
        if mdb is None:  # presse-papiers : pas de lien vers une macro du profil
            rapport.poses = list(poses)
            return rapport
        rapport.insertion = _enregistrer(session, projet, mdb, rapport, appareils, par_id, poses, relatifs,
                                         variante=v.code, jeu=jeu, valeurs=valeurs, structure=structure,
                                         adresses=adresses, x=x, y=y, numero=numero if macro.type == "page" else None,
                                         rotation=rapport.rotation, miroir=rapport.miroir, liee_a=liee)
        if liee is not None:  # l'insertion liée garde la correspondance des appareils, sans les posséder
            rapport.insertion.appareils = [{**e, "lie": True} for e in liee.appareils]
            rapport.appareils = list(par_id.values())
    return rapport


# --- macros de symbole dans la sélection de symboles ----------------------------------------------


def _representation_symbole(contenu: Mapping[str, Any]) -> tuple[str, dict[str, Any]] | None:
    """La représentation unique de la première variante d'une macro de symbole (contenu brut du profil)."""
    v = (contenu.get("variantes") or [{}])[0]
    reps = [("placement", p) for p in v.get("placements") or []] + [("boite", b) for b in v.get("boites_noires") or []]
    return reps[0] if len(reps) == 1 else None


def macros_symbole_pour(session: Session, fonction: Fonction, index: list | None = None) -> list[dict[str, Any]]:
    """Macros de symbole du profil proposées pour la fonction dans la sélection de symboles, comme EPLAN montre les
    macros de symbole (.ems) avec les symboles : celles dont le symbole convient à la fonction, ou dont la boîte noire
    représente un appareil de même définition ou de même article. `index` : macros de symbole déjà lues
    (`index_macros_symbole`)."""
    from tableau.db.depot_schemas import symboles_pour

    if index is None:
        index = index_macros_symbole(session, fonction.appareil.projet)
    if not index:
        return []
    codes = {sy.code for sy in symboles_pour(session, fonction)}
    definition = fonction.definition.code if fonction.definition is not None else None
    articles = {af.article.cle for g in fonction.appareil.fonctions if g.est_principale for af in g.articles}
    proposees = []
    for m in index:
        genre, rep = m["representation"]
        if genre == "placement":
            ok = rep.get("symbole") in codes if rep.get("symbole") else bool(codes) and m["definition"] == definition
        else:
            ok = (definition is not None and m["definition"] == definition) or (m["article"] is not None and m["article"] in articles)
        if ok:
            proposees.append({"code": m["code"], "nom": m["nom"], "representation": genre, "symbole": rep.get("symbole")})
    return proposees


def index_macros_symbole(session: Session, projet: Projet) -> list[dict[str, Any]]:
    """Macros de symbole du profil du projet, lues une fois (pour proposer celles de chaque fonction)."""
    from tableau.db.bibliotheque import Macro as MacroDb

    index = []
    for m in session.scalars(select(MacroDb).where(MacroDb.profil_id == projet.profil_id, MacroDb.type == "symbole")
                             .order_by(MacroDb.code)):
        rep = _representation_symbole(m.contenu or {})
        if rep is None:
            continue
        a = next((x for x in (m.contenu or {}).get("appareils") or [] if x.get("identifiant") == rep[1].get("appareil")), {})
        index.append({"code": m.code, "nom": dict(m.nom or {}), "representation": rep, "definition": a.get("definition"),
                      "article": a.get("article")})
    return index


def poser_macro_symbole(session: Session, page: Page, fonction: Fonction, code: str, x: float, y: float,
                        rotation: int = 0, variante: str | None = None, valeurs: Mapping[str, str] | None = None,
                        miroir: bool = False):
    """Représente une fonction **existante** par une macro de symbole choisie dans la sélection de symboles : sa
    représentation (symbole orienté, ou boîte noire avec ses points, textes et graphiques) est posée en (x, y) pour
    la fonction, sans créer d'appareil. `rotation` tourne la macro entière (0, 90, 180, 270), `miroir` la retourne."""
    from tableau.db.depot_schemas import verifier_schema

    verifier_schema(page)
    mdb = macro_par_code(session, page.projet.profil, code)
    macro = mdb.lire()
    if macro.type != "symbole":
        raise ErreurDepot(msg("refus.macros.poser_macro_symbole", code=code))
    try:
        _, v = resoudre(macro, _variante_pour(macro, variante, page), None, valeurs, strict=False)
        v = transformer_variante(v, rotation, miroir)
    except ErreurMacro as exc:
        raise ErreurDepot(str(exc)) from None
    dx, dy = aligner(x), aligner(y)
    if v.placements:
        p = v.placements[0]
        return placer(session, page, fonction, p.x + dx, p.y + dy, p.symbole, p.rotation, p.miroir, p.conducteurs)
    b = v.boites_noires[0]
    boite = poser_boite_noire(session, page, fonction, b.x + dx, b.y + dy, b.cote, largeur=b.largeur, hauteur=b.hauteur,
                              points=b.points is None)
    for pt in b.points or []:
        ajouter_point_appareil(session, boite, pt.designation, pt.cote, pt.position,
                               fonction=_fonction(fonction.appareil, pt.fonction, None) if pt.fonction else None)
    for o in b.objets:
        _poser_objet(session, page, o, boite.x, boite.y, boite)
    return boite


# --- lien vers la macro : enregistrement de l'insertion ------------------------------------------


def _donnees(a: sb.AppareilMacro) -> dict[str, Any]:
    """L'appareil tel que la macro le décrit, variables remplacées : ce qui sert à voir, plus tard, ce que
    la macro a changé (et ce que le projet a changé depuis)."""
    return a.model_dump(mode="json", exclude_defaults=True)


def _lignes_appareils(appareils: list[sb.AppareilMacro], par_id: Mapping[str, Appareil]) -> list[dict[str, Any]]:
    return [{"macro": a.identifiant, "id": str(par_id[a.identifiant].id), "repere": par_id[a.identifiant].repere,
             "donnees": _donnees(a)} for a in appareils if a.identifiant in par_id]


def _lignes_objets(poses: list[Any]) -> list[list[str]]:
    return [[o.__tablename__, str(o.id)] for o in poses]


def _poser_bord(session: Session, page: Page, macro: sb.Macro, v: sb.VarianteMacro, dx: float, dy: float, poses: list) -> BordMacro | None:
    """Bord de macro posé avec la macro (« insérer aussi le bord de macro » d'EPLAN) : le bord gardé dans la variante
    (`cadre`, déjà tourné et retourné comme elle), son point d'insertion au point d'insertion, en usage `referencant`
    (il montre une macro définie ailleurs : la génération l'ignore, la mise à jour le remplace)."""
    if v.cadre is None or macro.type not in FENETRES:
        return None
    c = v.cadre
    b = BordMacro(page=page, nom=macro.code, variante=v.code, type=macro.type, description=dict(macro.nom or {}),
                  x=round(c.x + dx, 4), y=round(c.y + dy, 4), largeur=c.largeur, hauteur=c.hauteur, insertion_x=dx,
                  insertion_y=dy, usage="referencant")
    session.add(b)
    session.flush()
    poses.append(b)
    return b


def _enregistrer(session: Session, projet: Projet, mdb, rapport: RapportMacro, appareils: list[sb.AppareilMacro],
                 par_id: Mapping[str, Appareil], poses: list[Any], relatifs: list[int], **champs: Any) -> InsertionMacro:
    """Garde le lien de la zone insérée vers sa macro (« Makros aktualisieren » d'EPLAN)."""
    page = rapport.pages[0] if rapport.pages else None
    ins = InsertionMacro(
        projet=projet, page=page, code=mdb.code, type=mdb.type, version=mdb.version, empreinte=mdb.empreinte,
        inseree_le=maintenant(), valeurs=dict(champs.pop("valeurs") or {}),
        appareils=_lignes_appareils(appareils, par_id), objets=_lignes_objets(poses),
        pages=[{"id": str(p.id), "numero": p.numero, "macro": n} for p, n in zip(rapport.pages, relatifs)],
        **{k: v for k, v in champs.items() if k != "valeurs"})
    session.add(ins)
    session.flush()
    return ins


# --- mise à jour des macros insérées (« Makros aktualisieren ») ----------------------------------

MODIFICATIONS = ("conserver", "ecraser")
"""Modification faite dans le projet depuis l'insertion : gardée (défaut) ou écrasée par la macro à jour."""

ETATS = ("a_jour", "perimee", "introuvable")

_OBJETS = {c.__tablename__: c for c in (PlacementSymbole, BoiteNoire, SymboleLiaison, LigneLiaison, Interruption, DefinitionPotentiel,
                                        DefinitionLiaison, PointCoupure, ObjetGraphique, DefinitionCable, Blindage, ObjetImplantation,
                                        PlacementImplantation, AccessoireImplantation, ObjetTopologie, BordMacro)}


@dataclass
class RapportActualisation:
    insertion: InsertionMacro
    macro: str
    etat: str
    """`a_jour` (rien à faire), `actualisee` ou `simulation` (rien n'est écrit)."""
    version_avant: int
    version_apres: int
    modifications: str = "conserver"
    variante_avant: str | None = None
    """Variante et jeu de valeurs de l'insertion avant et après (échange de variante, autre jeu de valeurs)."""
    jeu_avant: str | None = None
    variante: str | None = None
    jeu: str | None = None
    conserves: list[str] = field(default_factory=list)
    """Repères des appareils gardés tels quels (repère du projet conservé)."""
    refaits: list[str] = field(default_factory=list)
    """Repères des appareils refaits (la macro a changé leur article, leurs fonctions…) : repère gardé."""
    ajoutes: list[str] = field(default_factory=list)
    supprimes: list[str] = field(default_factory=list)
    gardees: list[str] = field(default_factory=list)
    """Modifications faites dans le projet depuis l'insertion et gardées (`=A1+S01-K1 : libellé`)."""
    ecrasees: list[str] = field(default_factory=list)
    non_replacees: list[str] = field(default_factory=list)
    """Représentations du projet qu'un appareil refait n'a pas pu reprendre (fonction ou page disparue)."""
    pages_ajoutees: list[str] = field(default_factory=list)
    pages_supprimees: list[str] = field(default_factory=list)
    pages_conservees: list[str] = field(default_factory=list)
    """Pages que la macro n'a plus mais où le projet a posé d'autres objets : gardées (détachées de l'insertion)."""
    objets_remplaces: int = 0
    objets_poses: int = 0
    renumerotations: list[tuple[str, str]] = field(default_factory=list)
    conflits: list[dict[str, Any]] = field(default_factory=list)
    """Champs changés à la fois dans le projet et dans la macro (libellé, chaque propriété) : `cle` (à donner dans
    `choix`), `appareil`, `champ`, valeurs `projet`, `macro` et `avant` (posée à l'insertion), `choix` appliqué."""
    affectations_reprises: list[str] = field(default_factory=list)
    """Conducteurs de câble affectés à un appareil refait, gardés sur ses nouveaux points."""
    affectations_perdues: list[str] = field(default_factory=list)
    """Conducteurs de câble affectés à un point qu'un appareil refait n'a plus."""
    bords_reaffectes: list[str] = field(default_factory=list)
    """Bords de macro à affectation manuelle qui visaient le contenu refait : leur affectation suit les objets reposés."""
    bords_perdus: list[str] = field(default_factory=list)
    """Bords de macro à affectation manuelle dont des objets refaits n'ont pas de successeur (« nom (variante) : n »)."""
    donnees_perdues: list[str] = field(default_factory=list)
    """Données du projet sur les fonctions d'un appareil refait que la macro à jour n'a plus (borne disparue avec sa réserve,
    son texte ou son adresse : `=A1+S01-X1:3` ; pont vers une borne disparue : `=A1+S01-X1:2–3`) : non reprises."""

    def en_dict(self) -> dict[str, Any]:
        return {"insertion": str(self.insertion.id), "macro": self.macro, "etat": self.etat,
                "variante_avant": self.variante_avant, "variante": self.variante,
                "jeu_avant": self.jeu_avant, "jeu": self.jeu,
                "conflits": self.conflits, "affectations_reprises": self.affectations_reprises,
                "affectations_perdues": self.affectations_perdues,
                "bords_reaffectes": self.bords_reaffectes, "bords_perdus": self.bords_perdus,
                "donnees_perdues": self.donnees_perdues,
                "version_avant": self.version_avant, "version_apres": self.version_apres,
                "modifications": self.modifications, "conserves": self.conserves, "refaits": self.refaits,
                "ajoutes": self.ajoutes, "supprimes": self.supprimes, "gardees": self.gardees,
                "ecrasees": self.ecrasees, "non_replacees": self.non_replacees,
                "pages_ajoutees": self.pages_ajoutees, "pages_supprimees": self.pages_supprimees,
                "pages_conservees": self.pages_conservees,
                "objets_remplaces": self.objets_remplaces, "objets_poses": self.objets_poses,
                "renumerotations": [{"avant": a, "apres": n} for a, n in self.renumerotations]}

    def resume(self) -> str:
        """Résumé de l'actualisation (`Texte` : se lit en français, se traduit à l'affichage)."""
        if self.etat == "a_jour":
            return msg("cli.macro.actualiser.a_jour", macro=self.macro, version=self.version_avant)
        parties = [msg("cli.macro.actualiser.resume", macro=self.macro,
                       etat=msg("cli.macro.actualiser.simulee") if self.etat == "simulation" else msg("cli.macro.actualiser.mise_a_jour"),
                       avant=self.version_avant, apres=self.version_apres, conserves=len(self.conserves), refaits=len(self.refaits),
                       ajoutes=len(self.ajoutes), supprimes=len(self.supprimes))]
        parties.append(msg("cli.macro.actualiser.objets", remplaces=self.objets_remplaces, poses=self.objets_poses))
        if self.variante_avant != self.variante:
            parties.append(msg("cli.macro.actualiser.variante", avant=self.variante_avant or "—", apres=self.variante or "—"))
        if self.jeu_avant != self.jeu:
            parties.append(msg("cli.macro.actualiser.jeu", avant=self.jeu_avant or "—", apres=self.jeu or "—"))
        if self.pages_ajoutees or self.pages_supprimees:
            parties.append(msg("cli.macro.actualiser.pages", ajoutees=len(self.pages_ajoutees), supprimees=len(self.pages_supprimees)))
        for liste, gabarit in ((self.gardees, "cli.macro.actualiser.gardees"), (self.ecrasees, "cli.macro.actualiser.ecrasees"),
                               (self.non_replacees, "cli.macro.actualiser.non_replacees"),
                               (self.pages_conservees, "cli.macro.actualiser.pages_conservees")):
            if liste:
                parties.append(msg(gabarit, liste=", ".join(liste)))
        if self.affectations_reprises:
            parties.append(msg("cli.macro.actualiser.affectations_reprises", n=len(self.affectations_reprises)))
        for liste, gabarit in ((self.affectations_perdues, "cli.macro.actualiser.affectations_perdues"),
                               (self.bords_reaffectes, "cli.macro.actualiser.bords_reaffectes"),
                               (self.bords_perdus, "cli.macro.actualiser.bords_perdus"),
                               (self.donnees_perdues, "cli.macro.actualiser.donnees_perdues")):
            if liste:
                parties.append(msg(gabarit, liste=", ".join(liste)))
        if self.renumerotations:
            parties.append(msg("cli.macro.renumerotes", liste=", ".join(f"{a} → {n}" for a, n in self.renumerotations)))
        return joindre(parties, msg("cli.point_virgule"))


def insertions(session: Session, projet: Projet) -> list[InsertionMacro]:
    """Macros insérées du projet, de la plus récente à la plus ancienne. Les insertions faites avant la
    table `insertion_macro` n'ont pas de lien : elles n'y figurent pas."""
    return list(session.scalars(select(InsertionMacro).where(InsertionMacro.projet_id == projet.id)
                                .order_by(InsertionMacro.inseree_le.desc())))


def macro_de(session: Session, ins: InsertionMacro):
    """La macro du profil, ou `None` si elle n'y est plus."""
    try:
        return macro_par_code(session, ins.projet.profil, ins.code)
    except ErreurDepot:
        return None


def etat_insertion(session: Session, ins: InsertionMacro) -> str:
    """`a_jour`, `perimee` (la macro du profil a changé depuis) ou `introuvable`."""
    m = macro_de(session, ins)
    if m is None:
        return "introuvable"
    return "a_jour" if m.empreinte == ins.empreinte else "perimee"


def _existe(session: Session, modele, ident: Any) -> bool:
    try:
        return session.get(modele, uuid.UUID(str(ident))) is not None
    except ValueError:
        return False


def _page_de(session: Session, ident: Any) -> Page | None:
    try:
        return session.get(Page, uuid.UUID(str(ident)))
    except ValueError:
        return None


def _supprimer_contenu(session: Session, ins: InsertionMacro) -> int:
    """Retire les objets posés par l'insertion encore présents (dans l'ordre inverse : les appareils placés
    avant leur rail)."""
    n = 0
    for table, ident in reversed(list(ins.objets)):
        modele = _OBJETS.get(table)
        if modele is None:
            continue
        try:
            o = session.get(modele, uuid.UUID(str(ident)))
        except ValueError:
            o = None
        if o is None:
            continue  # supprimé à la main depuis : rien à remplacer
        supprimer(session, o)
        n += 1
    return n


CHOIX = ("projet", "macro")
"""Choix d'une valeur changée à la fois dans le projet et dans la macro : celle du projet, ou celle de la macro."""

_ABSENTE = object()


def _textes_appareil(libelle: Any, proprietes: Mapping[str, Any], langue: str) -> dict[str, Any]:
    return {"libelle": {} if libelle is None else ({langue: libelle} if isinstance(libelle, str) else dict(libelle)),
            "proprietes": dict(proprietes or {})}


def _valeurs_appareil(ap: Appareil) -> dict[str, Any]:
    """Libellé et propriétés de l'appareil dans le projet."""
    return {"libelle": dict(ap.libelle or {}), "proprietes": dict(ap.proprietes or {})}


def _reprendre(session: Session, ap: Appareil, ident: str, a: sb.AppareilMacro, pose: Mapping[str, Any],
               projet_vals: Mapping[str, Any], mode: str, choix: Mapping[str, str], rapport: RapportActualisation) -> None:
    """Libellé et propriétés de l'appareil, **champ par champ** (le libellé, chaque propriété), comme le dialogue de mise
    à jour des macros : la valeur de la macro à jour l'emporte quand le projet ne l'a pas changée depuis l'insertion ;
    une valeur changée dans le projet et que la macro n'a pas changée reste. Changée des deux côtés (et différemment),
    c'est un **conflit** : le `choix` donné pour ce champ (`{identifiant}:libelle`, `{identifiant}:proprietes.{nom}` →
    `projet` ou `macro`) décide, sinon `mode` (`conserver` : le projet, défaut d'EPLAN ; `ecraser` : la macro).
    `projet_vals` : libellé et propriétés du projet (ceux d'avant, pour un appareil refait)."""
    langue = ap.projet.langue
    voulu = _textes_appareil(a.libelle, a.proprietes, langue)
    b = sb.AppareilMacro.model_validate(pose)
    ancien = _textes_appareil(b.libelle, b.proprietes, langue)
    champs: list[tuple[str, str, Any, Any, Any]] = [("libelle", "libellé", voulu["libelle"], ancien["libelle"], projet_vals["libelle"])]
    for k in sorted(set(voulu["proprietes"]) | set(ancien["proprietes"]) | set(projet_vals["proprietes"])):
        champs.append((f"proprietes.{k}", f"propriété {k}", voulu["proprietes"].get(k, _ABSENTE),
                       ancien["proprietes"].get(k, _ABSENTE), projet_vals["proprietes"].get(k, _ABSENTE)))
    resultat = {"libelle": voulu["libelle"], "proprietes": {}}
    for champ, nom, v, avant, p in champs:
        if p == avant or v == p:
            final = v  # le projet n'y a pas touché (ou a fait le même changement) : la macro à jour
        elif v == avant:
            final = p  # seul le projet l'a changée : elle reste
        else:
            cle = f"{ident}:{champ}"
            cote = choix.get(cle) or ("projet" if mode == "conserver" else "macro")
            final = p if cote == "projet" else v
            rapport.conflits.append({"cle": cle, "appareil": ap.repere, "champ": champ,
                                     "projet": None if p is _ABSENTE else p, "macro": None if v is _ABSENTE else v,
                                     "avant": None if avant is _ABSENTE else avant, "choix": cote})
            (rapport.gardees if cote == "projet" else rapport.ecrasees).append(f"{ap.repere} : {nom}")
        if champ == "libelle":
            resultat["libelle"] = final
        elif final is not _ABSENTE:
            resultat["proprietes"][champ.removeprefix("proprietes.")] = final
    if resultat["libelle"] != dict(ap.libelle or {}):
        ap.libelle = resultat["libelle"]
    if resultat["proprietes"] != dict(ap.proprietes or {}):
        ap.proprietes = resultat["proprietes"]
    session.flush()


def _cles_points(ap: Appareil) -> dict[uuid.UUID, tuple]:
    """Points de connexion de l'appareil, par ce qui les retrouve sur l'appareil refait : type, nom et désignation de
    la fonction, désignation du point."""
    return {pt.id: (f.type, f.nom, f.designation, pt.marquage) for f in ap.fonctions for pt in f.points}


def _reaffecter(session: Session, anciens: Mapping[uuid.UUID, tuple], ap: Appareil, rapport: RapportActualisation) -> None:
    """Conducteurs de câble affectés à une connexion d'un appareil refait (câble hors de la macro, ou de la macro mais
    conservé) : l'affectation suit les points de l'appareil refait (même fonction, même point), au lieu d'être perdue.
    Celle dont un point a disparu de l'appareil est signalée (`affectations_perdues`)."""
    from sqlalchemy import or_

    from tableau.db.projets import AffectationConducteur

    if not anciens:
        return
    nouveaux: dict[tuple, uuid.UUID] = {}
    for pid, cle in _cles_points(ap).items():
        nouveaux.setdefault(cle, pid)
    ids = list(anciens)
    for a in session.scalars(select(AffectationConducteur).where(or_(AffectationConducteur.point_a_id.in_(ids),
                                                                      AffectationConducteur.point_b_id.in_(ids)))):
        bouts = []
        for pid in (a.point_a_id, a.point_b_id):
            bouts.append(nouveaux.get(anciens[pid]) if pid in anciens else pid)
        nom = f"{a.conducteur.appareil.repere}:{a.conducteur.designation or a.conducteur.nom} ({a.texte})"
        if None in bouts:
            rapport.affectations_perdues.append(nom)
            continue
        a.point_a_id, a.point_b_id = bouts
        rapport.affectations_reprises.append(nom)
    session.flush()


def _cles_fonctions(ap: Appareil) -> dict[uuid.UUID, tuple]:
    """Fonctions de l'appareil, par ce qui les retrouve sur l'appareil refait : nom et désignation (`etage`, `2`), et rang
    parmi les fonctions de même nom et désignation (étages d'une borne à plusieurs niveaux)."""
    rangs: dict[tuple, int] = {}
    cles: dict[uuid.UUID, tuple] = {}
    for f in sorted(ap.fonctions, key=lambda f: f.ordre):
        base = (f.nom, f.designation)
        cles[f.id] = (*base, rangs.get(base, 0))
        rangs[base] = rangs.get(base, 0) + 1
    return cles


def _donnees_fonctions(ap: Appareil) -> dict[str, Any]:
    """Ce que le projet a pu ajouter sur les fonctions d'un appareil qui va être refait : textes, propriétés (réserve,
    propriétés saisies), adresses et mnémoniques d'automate, ponts du bornier."""
    cles = _cles_fonctions(ap)
    fonctions = {cles[f.id]: {"libelle": dict(f.libelle or {}), "proprietes": dict(f.proprietes or {}),
                              "adresse": f.adresse, "mnemonique": f.mnemonique, "repere": f.repere}
                 for f in ap.fonctions}
    ponts = [{"a": cles.get(p.borne_a_id), "b": cles.get(p.borne_b_id), "type": p.type, "article_id": p.article_id,
              "quantite": p.quantite, "proprietes": dict(p.proprietes or {}),
              "nom": f"{p.borne_a.repere}–{p.borne_b.designation or p.borne_b.nom}"} for p in ap.ponts]
    return {"fonctions": fonctions, "ponts": ponts}


def _avant_macro(pose: Mapping[str, Any], f_cle: tuple, langue: str, adresses: str) -> dict[str, Any]:
    """Valeurs que la macro, à l'insertion, donnait à la fonction (point d'automate : adresse, mnémonique, texte).
    Un champ absent : la macro ne le définissait pas."""
    nom, designation, rang = f_cle
    pa = next((p for p in pose.get("points_automate") or [] if p.get("designation") == designation), None) if rang == 0 else None
    if pa is None:
        return {}
    avant: dict[str, Any] = {}
    if "adresse" in pa or adresses == "vider":
        avant["adresse"] = None if adresses == "vider" else pa.get("adresse")
    if "mnemonique" in pa:
        avant["mnemonique"] = pa["mnemonique"]
    if "texte" in pa:
        avant["libelle"] = {langue: pa["texte"]} if isinstance(pa["texte"], str) else dict(pa["texte"] or {})
    return avant


def _vide(v: Any) -> bool:
    return v is None or v == "" or v == {}


def _reprendre_fonctions(session: Session, ap: Appareil, anciennes: Mapping[str, Any], pose: Mapping[str, Any], adresses: str,
                         rapport: RapportActualisation) -> None:
    """Remet sur l'appareil refait ce que le projet avait ajouté à ses fonctions (« Makros aktualisieren » d'EPLAN garde les
    données du projet), par nom et désignation de fonction : texte, adresse et mnémonique d'automate (gardés quand le projet
    les a changés depuis l'insertion, sinon ceux de la macro à jour), propriétés que la macro ne définit pas (réserve,
    propriétés saisies) et ponts du bornier. Ce qui n'a plus de fonction (borne disparue) est signalé (`donnees_perdues`)."""
    langue = ap.projet.langue
    cles = _cles_fonctions(ap)
    nouvelles = {cles[f.id]: f for f in ap.fonctions}
    cles_par_nom: dict[str | None, set[str]] = {}
    for (nom, _d, _r), f in nouvelles.items():
        cles_par_nom.setdefault(nom, set()).update(f.proprietes or {})
    for cle, p in anciennes["fonctions"].items():
        avant = _avant_macro(pose, cle, langue, adresses)
        f = nouvelles.get(cle)
        if f is None:  # fonction ou borne disparue : ses données du projet sont perdues
            defaut = cles_par_nom.get(cle[0]) or (set().union(*cles_par_nom.values()) if cles_par_nom else set())
            projet_a_ajoute = (any(p[k] != avant[k] if k in avant else not _vide(p[k]) for k in ("libelle", "adresse", "mnemonique"))
                               or bool(set(p["proprietes"]) - defaut))
            if projet_a_ajoute:
                rapport.donnees_perdues.append(p["repere"])
            continue
        for champ in ("libelle", "adresse", "mnemonique"):
            v, ancien = getattr(f, champ), p[champ]
            if champ == "libelle":
                v = dict(v or {})
            garde = (ancien != avant[champ]) if champ in avant else not _vide(ancien)
            if garde and ancien != v:
                setattr(f, champ, ancien)
        extra = {k: x for k, x in p["proprietes"].items() if k not in (f.proprietes or {})}
        if extra:
            f.proprietes = {**(f.proprietes or {}), **extra}
    for pt in anciennes["ponts"]:
        a, b = nouvelles.get(pt["a"]), nouvelles.get(pt["b"])
        if a is None or b is None:
            rapport.donnees_perdues.append(pt["nom"])
            continue
        ap.ponts.append(Pont(borne_a=a, borne_b=b, type=pt["type"], article_id=pt["article_id"], quantite=pt["quantite"],
                             proprietes=pt["proprietes"]))
    session.flush()


def actualiser_insertion(session: Session, ins: InsertionMacro, modifications: str = "conserver",
                         simulation: bool = False, forcer: bool = False,
                         choix: Mapping[str, str] | None = None, *, variante: str | None = None,
                         jeu: Any = INCHANGE, valeurs: Mapping[str, Any] | None = None) -> RapportActualisation:
    """Met l'insertion à jour sur la macro du profil (« Makros aktualisieren » d'EPLAN).

    Le contenu posé par l'insertion est remplacé par celui de la macro à jour. **Ce qui appartient au
    projet est gardé** : le point d'insertion et les pages (numéro, structure, nom), les repères attribués
    et les renumérotations faites à l'insertion, la variante, le jeu et les valeurs des variables. Un
    appareil dont la macro a changé l'article, les fonctions, les bornes, les broches ou la carte
    d'automate est **refait**, mais garde son repère ; un appareil que la macro ne décrit plus est
    supprimé, un nouveau est créé et numéroté à l'insertion. `modifications` : une valeur changée dans le
    projet depuis l'insertion est gardée (`conserver`, défaut) ou écrasée par la macro (`ecraser`) ; `choix` décide
    champ par champ (`{identifiant}:libelle` ou `{identifiant}:proprietes.{nom}` → `projet` ou `macro`), comme le
    dialogue de mise à jour : une simulation donne les `conflits` et leurs clés. Les conducteurs de câble affectés à
    un appareil refait restent affectés (mêmes points sur l'appareil refait).

    `simulation` : tout est joué puis annulé, le rapport dit ce qui changerait. Rien n'est écrit en cas
    de refus (transaction imbriquée).

    **Échanger la variante** (« Variante tauschen » d'EPLAN) : `variante`, une autre variante de la macro de même
    représentation (type de page). **Changer de jeu de valeurs** (« Wertesatz auswählen » d'un objet de remplacement
    posé) : `jeu` (nom d'un jeu de la macro ; `None` ou `""` : aucun, les valeurs par défaut) remplace aussi les valeurs
    saisies à l'insertion, sauf si `valeurs` (valeurs des variables, qui priment le jeu) est donné. Le contenu est alors
    reposé même si la macro n'a pas changé, avec les mêmes règles (repères et changements du projet gardés)."""
    if modifications not in MODIFICATIONS:
        raise ErreurDepot(msg("refus.macros.actualiser_insertion", liste=', '.join(MODIFICATIONS)))
    choix = dict(choix or {})
    for cle, cote in choix.items():
        if cote not in CHOIX or ":" not in str(cle):
            raise ErreurDepot(msg("refus.macros.actualiser_insertion.4", cle=cle, liste=' ou '.join(CHOIX)))
    projet = ins.projet
    mdb = macro_de(session, ins)
    if mdb is None:
        raise ErreurDepot(msg("refus.macros.actualiser_insertion.2", code=ins.code, code2=projet.profil.code))
    rapport = RapportActualisation(ins, ins.code, "a_jour", ins.version, mdb.version, modifications,
                                   variante_avant=ins.variante, jeu_avant=ins.jeu, variante=ins.variante, jeu=ins.jeu)
    macro = mdb.lire()
    nouvelle_variante = ins.variante if variante in (None, "") else str(variante)
    nouveau_jeu = ins.jeu if jeu is INCHANGE else (str(jeu) if jeu not in (None, "") else None)
    if valeurs is not None:
        nouvelles_valeurs = {str(k): str(x) for k, x in valeurs.items() if x not in (None, "")}
    else:
        nouvelles_valeurs = dict(ins.valeurs or {}) if nouveau_jeu == ins.jeu else {}
    echange = (nouvelle_variante, nouveau_jeu, nouvelles_valeurs) != (ins.variante, ins.jeu, dict(ins.valeurs or {}))
    if echange:
        _verifier_echange(macro, ins, nouvelle_variante, nouveau_jeu)
    if mdb.empreinte == ins.empreinte and not forcer and not echange:
        return rapport
    if mdb.type != ins.type:
        raise ErreurDepot(msg("refus.macros.actualiser_insertion.3", code=ins.code, type=mdb.type))
    try:
        appareils, v = resoudre(macro, nouvelle_variante, nouveau_jeu, nouvelles_valeurs)
        v = transformer_variante(v, ins.rotation or 0, bool(ins.miroir))
    except ErreurMacro as exc:
        raise ErreurDepot(str(exc)) from None
    appareils = _completer_fiches(session, projet, appareils)
    rapport.etat = "simulation" if simulation else "actualisee"
    nested = session.begin_nested()
    try:
        ins.jeu, ins.valeurs = nouveau_jeu, nouvelles_valeurs
        _actualiser(session, projet, ins, mdb, appareils, v, rapport, choix)
        rapport.variante, rapport.jeu = v.code, nouveau_jeu
    except Exception:
        nested.rollback()
        session.expire_all()
        raise
    if simulation:
        nested.rollback()
        session.expire_all()
    else:
        nested.commit()
    return rapport


def choix_insertion(session: Session, ins: InsertionMacro, langue: str | None = None) -> dict[str, Any]:
    """Ce qu'on peut changer sur une macro posée (objet de remplacement d'EPLAN) : les variantes de même représentation
    (échange de variante), les jeux de valeurs et les variables (nom, description, valeur courante). Vide si la macro
    n'est plus dans le profil."""
    from tableau.bibliotheque.macros import valeurs_macro
    from tableau.constats import dans_les_langues

    mdb = macro_de(session, ins)
    if mdb is None:
        return {"variantes": [], "jeux": [], "variables": []}
    macro = mdb.lire()
    try:
        rep = macro.variante(ins.variante).representation or None
    except ValueError:
        rep = None
    variantes = [] if ins.liee_a_id is not None else [
        {"code": x.code, "description": dans_les_langues(x.nom, langue) if x.nom else ""}
        for x in macro.variantes if (x.representation or None) == rep]
    try:
        courantes = valeurs_macro(macro, ins.jeu, ins.valeurs)
    except ErreurMacro:
        courantes = dict(ins.valeurs or {})
    return {"variantes": variantes,
            "jeux": [{"nom": j.nom, "description": dans_les_langues(j.description, langue) if j.description else ""}
                     for j in macro.jeux],
            "variables": [{"nom": x.nom, "description": dans_les_langues(x.description, langue) if x.description else "",
                           "defaut": x.defaut, "valeur": courantes.get(x.nom)} for x in macro.variables]}


def _verifier_echange(macro: sb.Macro, ins: InsertionMacro, variante: str | None, jeu: str | None) -> None:
    """Variante et jeu demandés : de la macro ; une variante échangée garde la représentation (type de page) de
    l'ancienne, comme l'échange de variante d'EPLAN ; une insertion liée (autre représentation) suit la sienne."""
    try:
        nouvelle = macro.variante(variante)
        if jeu is not None:
            macro.jeu(jeu)
    except ValueError as exc:
        raise ErreurDepot(str(exc)) from None
    if variante == ins.variante:
        return
    if ins.liee_a_id is not None:
        raise ErreurDepot(msg("refus.macros.echanger.liee", code=ins.code))
    try:
        ancienne = macro.variante(ins.variante)
    except ValueError:
        return  # ancienne variante disparue de la macro : toute variante convient
    if (ancienne.representation or None) != (nouvelle.representation or None):
        raise ErreurDepot(msg("refus.macros.echanger.representation", code=ins.code, variante=nouvelle.code,
                              representation=nouvelle.representation or "—", avant=ancienne.representation or "—"))


def _actualiser(session: Session, projet: Projet, ins: InsertionMacro, mdb, appareils: list[sb.AppareilMacro],
                v: sb.VarianteMacro, rapport: RapportActualisation, choix: Mapping[str, str] | None = None) -> None:
    from tableau.db.depot_projets import supprimer_appareil
    from tableau.db.depot_schemas import verifier_modifiable

    page = _page_de(session, ins.page_id) if ins.page_id else None
    if ins.type in FENETRES:
        if page is None:
            raise ErreurDepot(msg("refus.macros.actualiser", code=ins.code))
        verifier_modifiable(page)
    base = lire_structure(ins.structure) if ins.structure else (
        {a: r.code for a, r in structure_de(page).items()} if page is not None else {})

    # 1. Le contenu posé par l'insertion s'en va (ce qui a été supprimé à la main n'est pas replacé ; le bord de macro
    # posé avec elle est reposé s'il est encore là).
    avec_bord = any(t == BordMacro.__tablename__ and _existe(session, BordMacro, i) for t, i in ins.objets)
    suivis = _bords_suivis(session, ins, page) if page is not None else []
    rapport.objets_remplaces = _supprimer_contenu(session, ins)

    # 2. Appareils : conservés (repère gardé), refaits, ajoutés, supprimés. Une insertion liée (autre représentation)
    # n'en possède aucun : elle reprend ceux de l'insertion liée.
    pose_rapport = RapportMacro(mdb.code, ins.type, v.code, ins.jeu)
    lie = ins.liee_a_id is not None or any(e.get("lie") for e in ins.appareils)
    if lie:
        par_id = _appareils_lies(session, ins.liee_a) if ins.liee_a is not None else _appareils_lies(session, ins)
        appareils = []
    poses = {} if lie else {str(e["macro"]): e for e in ins.appareils}
    if not lie:
        par_id = {}
    for a in appareils:
        e = poses.pop(a.identifiant, None)
        ap = None
        if e is not None:
            try:
                ap = session.get(Appareil, uuid.UUID(str(e["id"])))
            except ValueError:
                ap = None
        if ap is None:  # nouvel appareil de la macro, ou appareil supprimé du projet depuis
            par_id[a.identifiant] = ap = _appareil(session, projet, a, base, pose_rapport, ins.adresses,
                                                   page=page if ins.type in FENETRES else None)
            rapport.ajoutes.append(ap.repere)
            continue
        if _sans_textes(e.get("donnees") or {}) == _sans_textes(_donnees(a)):
            _reprendre(session, ap, a.identifiant, a, e.get("donnees") or {}, _valeurs_appareil(ap), rapport.modifications,
                       choix or {}, rapport)
            par_id[a.identifiant] = ap
            rapport.conserves.append(ap.repere)
            continue
        # L'appareil est refait (article, fonctions, bornes… changés dans la macro) : il garde son repère, ses
        # représentations hors insertion sont remises en place, ses textes changés dans le projet et les conducteurs de
        # câble affectés à ses connexions restent.
        repere, manuel, gardees = ap.identifiant, ap.repere_manuel, _representations(ap)
        textes, points, donnees = _valeurs_appareil(ap), _cles_points(ap), _donnees_fonctions(ap)
        supprimer_appareil(session, ap)
        par_id[a.identifiant] = ap = _appareil(session, projet, a, base, pose_rapport, ins.adresses, impose=repere,
                                               manuel=manuel)
        _reprendre(session, ap, a.identifiant, a, e.get("donnees") or {}, textes, rapport.modifications, choix or {}, rapport)
        _reprendre_fonctions(session, ap, donnees, e.get("donnees") or {}, ins.adresses, rapport)
        _reaffecter(session, points, ap, rapport)
        _reposer(session, ap, gardees, rapport)
        rapport.refaits.append(ap.repere)
    for e in poses.values():  # appareils que la macro ne décrit plus
        try:
            ap = session.get(Appareil, uuid.UUID(str(e["id"])))
        except ValueError:
            ap = None
        if ap is None:
            continue
        rapport.supprimes.append(ap.repere)
        supprimer_appareil(session, ap)
    session.flush()
    _lier_fiches(session, appareils, par_id)

    # 3. Le contenu de la macro à jour est reposé, au même endroit (tourné comme à l'insertion).
    nouveaux: list[Any] = []
    lignes_pages: list[dict[str, Any]] = []
    if ins.type in FENETRES:
        dx, dy = (round(ins.x, 1), round(ins.y, 1)) if page.type == "implantation" else (aligner(ins.x), aligner(ins.y))
        rapport.objets_poses += _contenu(session, page, v, dx, dy, par_id, pose_rapport, nouveaux, ins.rotation or 0)
        if avec_bord:
            _poser_bord(session, page, mdb.lire(), v, dx, dy, nouveaux)
        session.flush()
        _reaffecter_bords(suivis, nouveaux, rapport)
    else:
        rapport.objets_poses += _actualiser_pages(session, projet, ins, v, base, par_id, pose_rapport, nouveaux, lignes_pages,
                                                  rapport)
    session.flush()
    if v.affectations:
        _affectations(session, projet, v.affectations, par_id)
        session.flush()
    rapport.renumerotations = list(pose_rapport.renumerotations)

    # 4. Le lien suit la macro.
    ins.version, ins.empreinte, ins.variante = mdb.version, mdb.empreinte, v.code
    if lie:
        ins.appareils = [{"macro": k, "id": str(ap.id), "repere": ap.repere, "lie": True} for k, ap in par_id.items()]
    else:
        ins.appareils = _lignes_appareils(appareils, par_id)
    ins.objets = _lignes_objets(nouveaux)
    if ins.type == "page":
        ins.pages = lignes_pages
        ins.page = _page_de(session, lignes_pages[0]["id"]) if lignes_pages else None
    session.flush()


def _ancrage(o) -> tuple[float, float] | None:
    """Point d'ancrage d'un objet de page (x, y, ou le début d'une ligne), pour retrouver son successeur."""
    for cx, cy in (("x", "y"), ("x1", "y1")):
        if getattr(o, cx, None) is not None and getattr(o, cy, None) is not None:
            return round(float(getattr(o, cx)), 2), round(float(getattr(o, cy)), 2)
    return None


def _bords_suivis(session: Session, ins: InsertionMacro, page: Page) -> list[tuple[BordMacro, list, list]]:
    """Bords de macro de la page à affectation manuelle qui visent des objets de l'insertion (sauf le bord posé par
    elle) : (bord, affectations hors insertion, [(rang dans l'insertion, table, ancrage)] des objets visés), relevés
    avant que la mise à jour retire le contenu."""
    rangs = {(str(t), str(i)): k for k, (t, i) in enumerate(ins.objets)}
    suivis = []
    for b in page.bords_macro:
        if not b.attribution_manuelle or not b.objets or (BordMacro.__tablename__, str(b.id)) in rangs:
            continue
        gardes, vises = [], []
        for t, i in b.objets:
            if (str(t), str(i)) not in rangs:
                gardes.append([t, i])
                continue
            modele = OBJETS_BORD.get(t)
            o = _page_objet(session, modele, i) if modele is not None else None
            if o is not None:  # supprimé à la main depuis : il était déjà sorti de l'affectation
                vises.append((rangs[(str(t), str(i))], t, _ancrage(o)))
        if vises:
            suivis.append((b, gardes, vises))
    return suivis


def _page_objet(session: Session, modele, ident: Any):
    try:
        return session.get(modele, uuid.UUID(str(ident)))
    except ValueError:
        return None


def _reaffecter_bords(suivis: list, nouveaux: list, rapport: RapportActualisation) -> None:
    """L'affectation manuelle d'un bord suit le contenu refait par la mise à jour, comme EPLAN garde les objets d'un
    Makrokasten : chaque objet visé retrouve son successeur (même genre d'objet, même point d'ancrage ; à défaut, l'objet
    de même genre au même rang dans l'insertion). Ce qui n'a pas de successeur est dit dans le rapport."""
    for b, gardes, vises in suivis:
        pris: set[int] = set()
        liste, perdus = list(gardes), 0
        for rang, table, ancrage in vises:
            k = next((j for j, o in enumerate(nouveaux) if j not in pris and o.__tablename__ == table
                      and ancrage is not None and _ancrage(o) == ancrage), None)
            if k is None and rang < len(nouveaux) and rang not in pris and nouveaux[rang].__tablename__ == table:
                k = rang
            if k is None:
                perdus += 1
                continue
            pris.add(k)
            liste.append([table, str(nouveaux[k].id)])
        b.objets = liste
        nom = f"{b.nom} ({b.variante})"
        if perdus:
            rapport.bords_perdus.append(f"{nom} : {perdus}")
        else:
            rapport.bords_reaffectes.append(nom)


def _representations(ap: Appareil) -> list[dict[str, Any]]:
    """Les représentations de l'appareil posées **hors** de l'insertion (celles de l'insertion sont déjà
    retirées) : elles appartiennent au projet et sont remises en place quand l'appareil est refait."""
    desc: list[dict[str, Any]] = []
    for f in ap.fonctions:
        cle = [f.nom, f.designation]
        for p in f.placements:
            desc.append({"quoi": "placement", "f": cle, "page": str(p.page_id), "x": p.x, "y": p.y,
                         "symbole": p.symbole.code, "rotation": p.rotation, "miroir": p.miroir,
                         "representation": p.type_representation, "renvois": p.affichage_renvois, "textes": dict(p.textes or {})})
        for b in f.boites_noires:
            desc.append({"quoi": "boite", "f": cle, "page": str(b.page_id), "x": b.x, "y": b.y,
                         "largeur": b.largeur, "hauteur": b.hauteur, "representation": b.type_representation,
                         "renvois": b.affichage_renvois, "points": [[pa.designation, pa.cote, pa.position]
                                    + ([pa.point.fonction.nom] if pa.point.fonction_id != b.fonction_id else [])
                                    for pa in b.points],
                         "objets": [_objet_macro(o, b.x, b.y).model_dump(mode="json") for o in b.objets]})
        for d in f.definitions_cable:
            desc.append({"quoi": "cable", "f": cle, "page": str(d.page_id), "x1": d.x1, "y1": d.y1, "x2": d.x2, "y2": d.y2})
        for d in f.blindages:
            desc.append({"quoi": "blindage", "f": cle, "page": str(d.page_id), "x1": d.x1, "y1": d.y1, "x2": d.x2, "y2": d.y2,
                         "raccord": d.raccord, "direction": d.direction})
        for q in f.implantations:
            desc.append({"quoi": "implantation", "f": cle, "page": str(q.page_id), "x": q.x, "y": q.y,
                         "rotation": q.rotation or 0, "rail": str(q.rail_id) if q.rail_id else None,
                         "rang": q.rang_article or 0, "adaptateur": q.adaptateur.cle if q.adaptateur is not None else None,
                         "poles": q.poles_masque or None})
    return desc


def _poles_macro(q, objets_impl) -> str | None:
    """Pôles choisis d'un appareil posé sur un jeu de barres de la macro (`L2-L3`, `L1+N`) ; None : par défaut, ou hors
    jeu."""
    from tableau.db.depot_barres import poles_choisis, texte_poles

    choix = poles_choisis(q)
    if choix and q.rail is not None and q.rail in objets_impl and q.rail.type == "jeu_barres":
        return texte_poles(choix)
    return None


def _type_repose(d: Mapping[str, Any], page: Page) -> str | None:
    """Type de représentation remis en place : renvoi de paire gardé, vue d'ensemble donnée par la page."""
    return "paire" if d.get("representation") == "paire" and page.type != "vue_ensemble" else None


def _reposer(session: Session, ap: Appareil, desc: list[dict[str, Any]], rapport: RapportActualisation) -> None:
    """Remet les représentations du projet sur l'appareil refait, par nom et désignation de fonction.
    Celle qui n'a plus de fonction, plus de page ou plus de symbole est signalée, pas replacée."""
    from tableau.db import depot_implantation as di
    from tableau.db.depot_cables import poser_blindage, poser_cable

    for d in desc:
        pg = _page_de(session, d["page"])
        f = next((g for g in ap.fonctions if [g.nom, g.designation] == d["f"]), None)
        if pg is None or f is None:
            rapport.non_replacees.append(f"{ap.repere} ({d['f'][0] or ''}{':' + d['f'][1] if d['f'][1] else ''})")
            continue
        try:
            if d["quoi"] == "placement":
                pose = placer(session, pg, f, d["x"], d["y"], d["symbole"], d["rotation"], d["miroir"],
                              type_representation=_type_repose(d, pg))
                pose.affichage_renvois = d.get("renvois")
                if d.get("textes"):  # disposition des textes (article, vertical, décalage)
                    pose.textes = dict(d["textes"])
            elif d["quoi"] == "boite":
                b = poser_boite_noire(session, pg, f, d["x"], d["y"], largeur=d["largeur"], hauteur=d["hauteur"], points=False,
                                      type_representation=_type_repose(d, pg))
                b.affichage_renvois = d.get("renvois")
                for designation, cote, position, *autre in d["points"]:  # autre : fonction du point (plusieurs fonctions)
                    autre_f = next((g for g in ap.fonctions if g.nom == autre[0]), None) if autre else None
                    ajouter_point_appareil(session, b, designation, cote, position, fonction=autre_f)
                for o in d.get("objets") or []:
                    _poser_objet(session, pg, sb.ObjetMacro.model_validate(o), b.x, b.y, b)
            elif d["quoi"] == "cable":
                poser_cable(session, pg, ap, d["x1"], d["y1"], d["x2"], d["y2"])
            elif d["quoi"] == "blindage":
                poser_blindage(session, pg, f, d["x1"], d["y1"], d["x2"], d["y2"], d["raccord"], d["direction"])
            else:
                rail = session.get(ObjetImplantation, uuid.UUID(d["rail"])) if d["rail"] else None
                pose = di.placer_fonction(session, pg, f, d["x"], d["y"], rail, d.get("rotation", 0), d.get("rang", 0))
                if d.get("adaptateur") and di.sur_jeu_barres(pose):  # adaptateur de jeu de barres gardé
                    from tableau.db.depot_bibliotheque import article_par_cle

                    pose.adaptateur = article_par_cle(session, pg.projet.profil, d["adaptateur"])
                if d.get("poles") and di.sur_jeu_barres(pose):  # pôles du jeu de barres gardés
                    from tableau.db.depot_barres import recentrer

                    pose.poles_masque = int(d["poles"])
                    recentrer(pose, pose.rail)
        except ErreurDepot:
            rapport.non_replacees.append(f"{ap.repere} ({d['quoi']})")
    session.flush()


def _sans_textes(d: Mapping[str, Any]) -> dict[str, Any]:
    """L'appareil de la macro sans ses textes : ce qui, en changeant, oblige à refaire l'appareil."""
    return {k: x for k, x in d.items() if k not in ("libelle", "proprietes")}


def _actualiser_pages(session: Session, projet: Projet, ins: InsertionMacro, v: sb.VarianteMacro, base: Mapping[str, str],
                      par_id: Mapping[str, Appareil], pose_rapport: RapportMacro, nouveaux: list[Any],
                      lignes: list[dict[str, Any]], rapport: RapportActualisation) -> int:
    """Macro de page : les pages déjà créées sont gardées (numéro, structure, nom) et leur contenu remplacé ;
    la macro qui gagne une page en crée une, celle qui en perd une la supprime si elle est vide (`supprimer_page`) ;
    une page où le projet a posé autre chose que le contenu de la macro est gardée, détachée de l'insertion, et
    signalée (`pages_conservees`)."""
    from tableau.db.depot_schemas import CONTENUS_PAGE, supprimer_page, verifier_modifiable

    anciennes = {int(e.get("macro") or 0): e for e in ins.pages}
    debut = int(ins.numero) if ins.numero and ins.numero.isdigit() else 1
    n = 0
    for pm in sorted(v.pages, key=lambda p: p.numero):
        e = anciennes.pop(pm.numero, None)
        pg = _page_de(session, e["id"]) if e else None
        if pg is None:
            pg = creer_page(session, projet, str(debut + pm.numero - 1), pm.nom, _fusion(base, pm.structure), pm.type, pm.cartouche,
                            pm.echelle, pm.formulaire, pm.vue)
            rapport.pages_ajoutees.append(nom_page(pg))
        else:
            verifier_modifiable(pg)
        lignes.append({"id": str(pg.id), "numero": pg.numero, "macro": pm.numero})
        n += _contenu(session, pg, pm, 0, 0, par_id, pose_rapport, nouveaux)
    for e in anciennes.values():  # pages que la macro n'a plus : son contenu est déjà parti (`_supprimer_contenu`)
        pg = _page_de(session, e["id"])
        if pg is None:
            continue
        session.expire(pg)
        if any(getattr(pg, nom) for nom in CONTENUS_PAGE):
            rapport.pages_conservees.append(nom_page(pg))  # le projet y a posé autre chose : on ne détruit rien
            continue
        rapport.pages_supprimees.append(nom_page(pg))
        supprimer_page(session, pg)
    session.flush()
    return n


def actualiser_insertions(session: Session, projet: Projet, modifications: str = "conserver",
                          simulation: bool = False) -> list[RapportActualisation]:
    """Met à jour toutes les insertions périmées du projet (les introuvables sont laissées de côté)."""
    rapports = []
    for ins in insertions(session, projet):
        if etat_insertion(session, ins) != "perimee":
            continue
        rapports.append(actualiser_insertion(session, ins, modifications, simulation))
    return rapports


def oublier_insertion(session: Session, ins: InsertionMacro) -> None:
    """Détache l'insertion de sa macro (« ne plus mettre à jour ») : le contenu posé reste, tel quel."""
    session.delete(ins)
    session.flush()


# --- objets de remplacement posés (Platzhalterobjekt d'EPLAN) ----------------------------------------------------------

def remplacement(session: Session, ins: InsertionMacro, cache: dict[str, bool] | None = None) -> bool:
    """L'insertion est-elle un **objet de remplacement** posé (Platzhalterobjekt d'EPLAN) ? Oui pour une macro de fenêtre
    ou de symbole dont la macro du profil a des jeux de valeurs ou des variables : son ancre se montre sur la page
    d'insertion, au point d'insertion, et porte le choix du jeu (« Wertesatz zuweisen »). `cache` : code → réponse,
    pour lire chaque macro une seule fois."""
    if ins.type not in FENETRES or ins.page_id is None:
        return False
    if cache is not None and ins.code in cache:
        return cache[ins.code]
    mdb = macro_de(session, ins)
    oui = mdb is not None and bool((mdb.contenu or {}).get("jeux") or (mdb.contenu or {}).get("variables"))
    if cache is not None:
        cache[ins.code] = oui
    return oui


def remplacements_page(session: Session, page: Page) -> list[InsertionMacro]:
    """Objets de remplacement posés sur la page (ancres), dans l'ordre de lecture (haut en bas, gauche à droite)."""
    cache: dict[str, bool] = {}
    return sorted((i for i in page.insertions if remplacement(session, i, cache)), key=lambda i: (i.y, i.x))


def objets_associes(session: Session, ins: InsertionMacro) -> list[tuple[str, str]]:
    """Objets posés par l'insertion encore présents (« Zugehörige Objekte auswählen » d'EPLAN) : (table, identifiant),
    dans l'ordre de la pose ; un objet supprimé depuis n'y est plus."""
    return [(table, ident) for table, ident in ins.objets if table in _OBJETS and _existe(session, _OBJETS[table], ident)]


# --- rattacher à sa macro un contenu posé avant le lien ---------------------------------------------------------------

_ORDRE_OBJETS = [c.__tablename__ for c in (PlacementSymbole, BoiteNoire, SymboleLiaison, LigneLiaison, Interruption,
                                           DefinitionPotentiel, DefinitionLiaison, PointCoupure, ObjetGraphique, DefinitionCable, Blindage,
                                           ObjetImplantation, PlacementImplantation, AccessoireImplantation, ObjetTopologie,
                                           BordMacro)]
"""Ordre des objets d'une insertion, celui de la pose (les appareils placés après leur rail, le bord en dernier)."""
_TOLERANCE = 0.6
"""Écart (mm) admis entre une représentation de la macro et celle du projet qu'elle retrouve."""


@dataclass
class RapportRattachement:
    insertion: InsertionMacro | None
    macro: str
    variante: str
    x: float
    y: float
    appareils: dict[str, str] = field(default_factory=dict)
    """Identifiant dans la macro → repère du projet retrouvé."""
    non_retrouves: list[str] = field(default_factory=list)
    """Appareils de la macro sans appareil du projet : la première mise à jour les créera."""
    objets: int = 0
    simule: bool = False

    def en_dict(self) -> dict[str, Any]:
        return {"insertion": str(self.insertion.id) if self.insertion is not None and not self.simule else None,
                "macro": self.macro, "variante": self.variante, "x": self.x, "y": self.y, "appareils": self.appareils,
                "non_retrouves": self.non_retrouves, "objets": self.objets, "simule": self.simule}

    def resume(self) -> str:
        """Résumé du rattachement (`Texte` : se lit en français, se traduit à l'affichage)."""
        texte = msg("cli.macro.rattacher.resume", simulation=msg("cli.simulation") if self.simule else "", macro=self.macro,
                    variante=self.variante, x=Nombre(self.x), y=Nombre(self.y), objets=self.objets, appareils=len(self.appareils))
        if self.non_retrouves:
            return joindre([texte, msg("cli.macro.rattacher.non_retrouves", liste=", ".join(self.non_retrouves))], msg("cli.point_virgule"))
        return texte


def _symbole_de(o) -> str | None:
    s = getattr(o, "symbole", None)
    return getattr(s, "code", None)


def _recaler(v: sb.VarianteMacro, objets: list) -> tuple[float, float] | None:
    """Point d'insertion qui pose la macro sur les objets du projet : le décalage le plus fréquent entre une représentation
    de la macro et une représentation du projet de même symbole (à défaut une boîte noire, puis un texte libre)."""
    from collections import Counter

    for macro, projet, meme in (
            (v.placements, [o for o in objets if isinstance(o, PlacementSymbole)],
             lambda m, o: m.symbole is None or m.symbole == _symbole_de(o)),
            (v.boites_noires, [o for o in objets if isinstance(o, BoiteNoire)], lambda _m, _o: True),
            (v.objets, [o for o in objets if isinstance(o, ObjetGraphique) and o.boite_id is None],
             lambda m, o: m.type == o.type and (m.contenu or "") == (o.contenu or ""))):
        decalages = Counter((round(o.x - m.x, 1), round(o.y - m.y, 1)) for m in macro for o in projet if meme(m, o))
        if decalages:
            return decalages.most_common(1)[0][0]
    return None


def rattacher_insertion(session: Session, page: Page, code: str | None = None, objets: list | None = None, *,
                        variante: str | None = None, x: float | None = None, y: float | None = None,
                        jeu: str | None = None, valeurs: Mapping[str, str] | None = None, rotation: int = 0,
                        miroir: bool = False, bord: BordMacro | None = None, simuler: bool = False) -> RapportRattachement:
    """Rattache à la macro `code` du profil un contenu de la page posé **avant le lien** (copie, macro insérée avant la
    table des insertions, saisie à la main d'après la macro), pour que « Makros aktualisieren » le mette à jour ensuite.

    `objets` : les objets de la page qui forment l'insertion ; avec `bord` (bord de macro posé autour d'eux, comme le
    Makrokasten d'EPLAN qui identifie une macro placée), son nom, sa variante, son point d'insertion et son contenu
    servent par défaut, et le bord fait partie de l'insertion. Sans `x`, `y`, le point d'insertion est **recalé** sur
    les objets (décalage le plus fréquent entre les symboles de la macro et ceux de la sélection). Chaque appareil de la
    macro est retrouvé par sa représentation au même endroit, à défaut par son identifiant parmi les appareils de la
    sélection ; un appareil non retrouvé est signalé (la mise à jour le créera).

    L'insertion n'a pas d'empreinte : elle est **périmée**, et sa mise à jour reposera le contenu de la macro à jour en
    gardant repères et textes du projet (ce qui y diffère de la macro passe pour une modification du projet, gardée par
    défaut, écrasée avec `ecraser`). Macro de page : refusée (ses pages se rattachent par une nouvelle insertion).
    Un objet déjà d'une insertion est refusé."""
    from tableau.db.depot_schemas import verifier_modifiable

    verifier_modifiable(page)
    projet = page.projet
    if bord is not None:
        if bord.page_id != page.id:
            raise ErreurDepot(msg("refus.macros.rattacher.bord"))
        code = code or bord.nom
        variante = variante or bord.variante
        if x is None and y is None and bord.insertion_x is not None:
            x, y = bord.insertion_x, bord.insertion_y
        if objets is None:
            objets = [*contenu_bord(session, bord), bord]
        elif bord not in objets:
            objets = [*objets, bord]
    if not code:
        raise ErreurDepot(msg("refus.macros.rattacher.code"))
    objets = list(dict.fromkeys(objets or []))
    if not objets:
        raise ErreurDepot(msg("refus.macros.rattacher.vide"))
    for o in objets:
        if type(o).__tablename__ not in _ORDRE_OBJETS or getattr(o, "page_id", None) != page.id:
            raise ErreurDepot(msg("refus.macros.rattacher.objet"))
    pris = {(t, str(i)) for ins in insertions(session, projet) for t, i in ins.objets}
    if any((type(o).__tablename__, str(o.id)) in pris for o in objets):
        raise ErreurDepot(msg("refus.macros.rattacher.deja"))
    mdb = macro_par_code(session, projet.profil, code)
    if mdb.type not in FENETRES:
        raise ErreurDepot(msg("refus.macros.rattacher.page", code=code))
    macro = mdb.lire()
    variante = _variante_pour(macro, variante, page)
    try:
        appareils, v = resoudre(macro, variante, jeu, valeurs)
        v = transformer_variante(v, rotation, miroir)
    except ErreurMacro as exc:
        raise ErreurDepot(str(exc)) from None
    if bord is not None and v.cadre is None:
        objets = [o for o in objets if o is not bord]  # la mise à jour ne saurait pas le reposer : il reste hors de l'insertion
        if not objets:
            raise ErreurDepot(msg("refus.macros.rattacher.vide"))
    if x is None or y is None:
        recale = _recaler(v, objets)
        if recale is None:
            raise ErreurDepot(msg("refus.macros.rattacher.point", code=code))
        x, y = recale
    dx, dy = (round(x, 1), round(y, 1)) if page.type == "implantation" else (aligner(x), aligner(y))

    # Appareils : la représentation de la macro au même endroit, de même symbole ; à défaut, le même identifiant.
    par_id: dict[str, Appareil] = {}
    reps = [o for o in objets if isinstance(o, (PlacementSymbole, BoiteNoire))]
    for m in [*v.placements, *v.boites_noires]:
        if m.appareil in par_id:
            continue
        for o in reps:
            if (abs(o.x - (m.x + dx)) <= _TOLERANCE and abs(o.y - (m.y + dy)) <= _TOLERANCE
                    and (not isinstance(o, PlacementSymbole) or getattr(m, "symbole", None) in (None, _symbole_de(o)))):
                par_id[m.appareil] = o.fonction.appareil
                break
    dans_selection = {o.fonction.appareil.identifiant: o.fonction.appareil for o in reps}
    for a in appareils:
        if a.identifiant not in par_id and a.identifiant in dans_selection:
            par_id[a.identifiant] = dans_selection[a.identifiant]
    rapport = RapportRattachement(None, mdb.code, v.code, float(x), float(y), simule=simuler,
                                  appareils={k: ap.repere for k, ap in par_id.items()},
                                  non_retrouves=[a.identifiant for a in appareils if a.identifiant not in par_id],
                                  objets=len(objets))
    if simuler:
        return rapport
    ordonnes = sorted(objets, key=lambda o: _ORDRE_OBJETS.index(type(o).__tablename__))
    ins = InsertionMacro(
        projet=projet, page=page, code=mdb.code, type=mdb.type, version=mdb.version, empreinte="",
        inseree_le=maintenant(), valeurs=dict(valeurs or {}), appareils=_lignes_appareils(appareils, par_id),
        objets=_lignes_objets(ordonnes), pages=[], variante=v.code, jeu=jeu, structure=None, adresses="reprendre",
        x=float(x), y=float(y), rotation=int(rotation or 0) % 360, miroir=bool(miroir))
    session.add(ins)
    if bord is not None and bord in objets:
        bord.usage = "referencant"  # il montre désormais la macro du profil, comme le bord posé avec une macro
    session.flush()
    rapport.insertion = ins
    return rapport


# --- créer une macro depuis une page ------------------------------------------------------------


def _entier(v: Any) -> Any:
    if isinstance(v, float) and v.is_integer():
        return int(v)
    if isinstance(v, dict):
        return {k: _entier(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_entier(x) for x in v]
    return v


def _bornes(ap: Appareil, representees: set) -> list[sb.BornesMacro]:
    """Bornes du bornier dont un étage est représenté, regroupées par suites de même article."""
    from tableau.db.depot_borniers import bornes_du_bornier

    suites: list[sb.BornesMacro] = []
    for g in bornes_du_bornier(ap):
        if not any(f.id in representees for f in g):
            continue
        art = g[0].articles[0].article.cle if g[0].articles else None
        if art is None or not (g[0].designation or "").isdigit():
            raise ErreurDepot(msg("refus.macros.bornes", repere=g[0].repere))
        n = int(g[0].designation)
        der = suites[-1] if suites else None
        if der is not None and der.article == art and (der.debut or 1) + der.nombre == n:
            suites[-1] = der.model_copy(update={"nombre": der.nombre + 1})
        else:
            suites.append(sb.BornesMacro(article=art, nombre=1, debut=n))
    return suites


NOMS_BROCHES = {"broche_male": "male", "broche_femelle": "femelle", "broche_paire": "paire"}


def _broches(ap: Appareil) -> tuple[list[sb.BrochesMacro], set]:
    """Broches ajoutées à la main (sans modèle d'article), en suites de même type et même définition ; et les
    fonctions ainsi reprises. Une broche de désignation non numérique reste une fonction de la macro."""
    suites: list[sb.BrochesMacro] = []
    reprises = set()
    for f in sorted(ap.fonctions, key=lambda f: f.ordre):
        if f.type not in TYPES_BROCHE or f.gabarit_id is not None or not (f.designation or "").isdigit():
            continue
        if any(pt.marquage != f.designation for pt in f.points):
            continue
        n, type_ = int(f.designation), NOMS_BROCHES[f.type]
        der = suites[-1] if suites else None
        if der is not None and der.type == type_ and der.definition == f.definition.code and (der.debut or 1) + der.nombre == n:
            suites[-1] = der.model_copy(update={"nombre": der.nombre + 1})
        else:
            suites.append(sb.BrochesMacro(type=type_, nombre=1, debut=n, definition=f.definition.code))
        reprises.add(f.id)
    return suites, reprises


def _automate(ap: Appareil) -> tuple[sb.AutomateMacro | None, list[sb.PointAutomateMacro], set]:
    """Réglages de la carte, points de connexion automate (ajoutés à la main, ou saisis : adresse, mnémonique,
    texte de fonction, voie) ; et les fonctions ainsi reprises."""
    from tableau.db.depot_automates import boite_automate_de, est_cpu, noms_cpu, points_automate_de, reglages, signal

    if boite_automate_de(ap) is None and not points_automate_de(ap):
        return None, [], set()
    r = {k: v for k, v in reglages(ap).items() if v is not None} | ({"cpu": True} if est_cpu(ap) else {}) \
        | ({"cpus": noms_cpu(ap)} if noms_cpu(ap) else {})
    points, reprises = [], set()
    for f in points_automate_de(ap):
        ajoute = f.gabarit_id is None
        voie = (f.proprietes or {}).get("voie")
        modele = f.gabarit.voie if f.gabarit is not None else None
        p = f.proprietes or {}
        poles_modele = [g.marquage for g in f.gabarit.points] if f.gabarit is not None and f.gabarit.points else [f.designation]
        pls = [pt.marquage for pt in sorted(f.points, key=lambda x: x.ordre)]
        poles = pls if pls != poles_modele and len(pls) > 1 else None
        port = {k: p.get(k) for k in ("systeme", "sens", "reseau_physique", "interface") if p.get(k)} \
            | {k: True for k in ("maitre", "principal") if p.get(k)}
        if not ajoute and not (f.adresse or f.mnemonique or f.libelle or f.bus or f.adresse_station or poles or port
                               or (voie is not None and voie != modele)):
            continue
        if not f.designation:
            continue
        texte = dict(f.libelle) if f.libelle else None
        points.append(sb.PointAutomateMacro(designation=f.designation, type=signal(f) if ajoute else None, adresse=f.adresse,
                                            mnemonique=f.mnemonique, texte=texte, bus=f.bus, adresse_station=f.adresse_station,
                                            voie=voie if voie is not None and voie != modele else None, poles=poles, **port))
        if ajoute:
            reprises.add(f.id)
    return (sb.AutomateMacro(**r) if r else None), points, reprises


def _appareil_macro(ap: Appareil, page: Page, representees: set, appareils: list[Appareil] = ()) -> sb.AppareilMacro:
    base = {a: r.code for a, r in structure_de(page).items() if a != "&"}
    propre = {a: r.code for a, r in structure_de(ap).items()}
    relative = _texte({a: c for a, c in propre.items() if base.get(a) != c}) or None
    bornier = any(f.type == "borne" for f in ap.fonctions)
    principale = fonction_de(ap) if ap.principales else None
    article, articles, definition = None, [], None
    if not bornier and principale is not None:
        if principale.articles:
            article = principale.articles[0].article.cle
            articles = [sb.ArticleMacro(article=af.article.cle, quantite=float(af.quantite)) for af in principale.articles[1:]]
        elif principale.definition is not None:
            definition = principale.definition.code
    broches, broches_reprises = _broches(ap)
    automate, points_automate, points_repris = _automate(ap)
    fonctions = []
    for f in ap.fonctions:
        if f.gabarit_id is not None or f.type in ("borne", "definition_bornier") or f.definition is None:
            continue
        if f is principale and (definition is not None or bornier):
            continue
        if f.id in broches_reprises or f.id in points_repris:
            continue
        fonctions.append(sb.FonctionMacro(definition=f.definition.code, nom=f.nom, designation=f.designation, principale=f.est_principale,
                                          marquages={pt.point_logique: pt.marquage for pt in f.points
                                                     if pt.point_logique and pt.marquage != pt.point_logique}))
    from tableau.db.depot_boites_noires import identifiant_propre

    # Appareil imbriqué dans une boîte noire de la macro : son dernier niveau (-H1) ; l'insertion le réimbrique.
    identifiant = identifiant_propre(ap) if ap.imbrique_dans is not None and ap.imbrique_dans in appareils else ap.identifiant
    return sb.AppareilMacro(identifiant=identifiant, structure=relative, article=article, articles=articles, definition=definition,
                            libelle=dict(ap.libelle) or None, proprietes=dict(ap.proprietes), fonctions=fonctions,
                            bornes=_bornes(ap, representees) if bornier else [], broches=broches, automate=automate,
                            points_automate=points_automate,
                            # liaisons de bus vers les cartes de la macro (et leur câble, s'il en est)
                            liaisons_bus=[sb.LiaisonBusMacro(port=l.port_a.designation, vers=f"{l.port_b.appareil.identifiant}:"
                                                             f"{l.port_b.designation}",
                                                             cable=l.cable.identifiant if l.cable is not None and l.cable in appareils
                                                             else None)
                                          for f in ap.fonctions for l in f.liaisons_bus_a
                                          if l.port_b.appareil in appareils and l.port_a.designation and l.port_b.designation],
                            # fiche d'un câble confectionné de la macro : rattachée à son câble à l'insertion
                            cable=ap.cable.identifiant if ap.cable is not None and ap.cable in appareils else None,
                            fiche_cable=ap.fiche_cable if ap.cable is not None and ap.cable in appareils else None,
                            # fiche mâle appariée à une fiche femelle de la macro : appariées à l'insertion
                            fiche_appariee=ap.fiche_appariee.identifiant
                            if ap.fiche_appariee is not None and ap.fiche_appariee in appareils else None)


def creer_macro(session: Session, page: Page, code: str | None = None, zone: tuple[float, float, float, float] | None = None,
                nom: str | None = None, *, insertion: tuple[float, float] | None = None, variante: str = "A",
                type_: str | None = None, boite: BoiteNoire | None = None, description: Mapping[str, str] | None = None,
                objets: Collection[uuid.UUID] | None = None, representees_en_plus: Collection[uuid.UUID] = ()) -> dict[str, Any]:
    """Macro tirée de la page (« Macro erstellen » d'EPLAN), prête à écrire dans un fichier du profil.

    Avec `zone` (x1, y1, x2, y2) : macro de fenêtre des objets dont le point d'ancrage est dans la zone
    (une boîte noire, un trait de câble ou un blindage entièrement), coordonnées relatives au **point
    d'insertion** (`insertion`, la poignée d'EPLAN ; défaut : le coin haut gauche de la zone) ; la zone est
    gardée comme bord de la macro (`cadre`). Sans zone : macro de page de la page entière. `type_="symbole"` :
    macro de symbole (une seule représentation) ; `boite` : macro de boîte noire, la boîte seule avec ses
    points, ses textes et ses graphiques (macro de symbole, point d'insertion au coin de la boîte). Les
    appareils représentés sont repris avec leurs articles (par clé) ; les numéros de liaison posés par la
    numérotation automatique ne sont pas repris. L'orientation d'un symbole s'écrit par sa lettre de
    variante (`variante: B`), comme EPLAN. `objets` : affectation manuelle d'un bord de macro (« Manuelle
    Objektzuordnung » d'EPLAN) : la macro prend ces objets de la page (identifiants), dedans ou hors de la zone, et rien
    d'autre ; la zone reste le bord gardé dans la macro. `representees_en_plus` : fonctions représentées ailleurs (autres
    pages d'une copie de pages) dont les bornes d'un bornier de la macro sont reprises aussi."""
    dans_boite: list[PlacementSymbole] = []
    if boite is not None:
        from tableau.db.depot_boites_noires import symboles_de_boite

        if boite.page_id != page.id:
            raise ErreurDepot(msg("refus.macros.creer_macro.5"))
        zone = (boite.x, boite.y, boite.x + boite.largeur, boite.y + boite.hauteur)
        insertion = insertion or (boite.x, boite.y)
        # Boîte noire de plusieurs fonctions dont des symboles sont posés dedans : macro de fenêtre (une macro de
        # symbole n'a qu'une représentation), la boîte et ses symboles.
        dans_boite = symboles_de_boite(boite)
        type_ = "fenetre" if dans_boite else "symbole"
    type_ = type_ or ("fenetre" if zone is not None else "page")
    if type_ not in sb.TYPES_MACRO or (type_ == "page") != (zone is None):
        raise ErreurDepot(msg("refus.macros.creer_macro"))
    if variante not in [chr(c) for c in range(ord("A"), ord("Q"))]:
        raise ErreurDepot(msg("refus.macros.creer_macro.2", variante=variante))
    if zone is not None:
        x1, x2 = sorted((zone[0], zone[2]))
        y1, y2 = sorted((zone[1], zone[3]))
        x0, y0 = (aligner(x1), aligner(y1)) if insertion is None else (aligner(insertion[0]), aligner(insertion[1]))
    else:
        x0 = y0 = 0.0

    def dedans(x: float, y: float) -> bool:
        return zone is None or (x1 - 1e-6 <= x <= x2 + 1e-6 and y1 - 1e-6 <= y <= y2 + 1e-6)

    choisis = None if objets is None else set(objets)

    def pris(o, *points: tuple[float, float]) -> bool:
        """L'objet est-il dans la macro : affecté à la main, ou (sans affectation manuelle) tous ses points dans la zone."""
        return o.id in choisis if choisis is not None else all(dedans(px, py) for px, py in points)

    if boite is not None:
        placements, boites, traits, blindages, objets_impl, places_impl = dans_boite, [boite], [], [], [], []
    else:
        placements = [p for p in page.placements if pris(p, (p.x, p.y))]
        boites = [b for b in page.boites_noires if pris(b, (b.x, b.y), (b.x + b.largeur, b.y + b.hauteur))]
        traits = [d for d in page.definitions_cable if pris(d, (d.x1, d.y1), (d.x2, d.y2))]
        blindages = [d for d in page.blindages if pris(d, (d.x1, d.y1), (d.x2, d.y2))]
        objets_impl = [o for o in page.objets_implantation if pris(o, (o.x, o.y), (o.x + o.largeur, o.y + o.hauteur))]
        places_impl = [q for q in page.placements_implantation if pris(q, (q.x, q.y), (q.x + q.largeur, q.y + q.hauteur))]
    objets_topo = [] if boite is not None else _topologie_macro([o for o in page.objets_topologie if pris(o, *o.sommets)], x0, y0)
    representees = {r.fonction_id for r in [*placements, *boites, *places_impl]} | set(representees_en_plus)
    appareils = sorted({r.fonction.appareil for r in [*placements, *boites, *traits, *blindages, *places_impl]}, key=lambda a: a.repere)
    doublons = {a.identifiant for a in appareils if sum(b.identifiant == a.identifiant for b in appareils) > 1}
    if doublons:
        raise ErreurDepot(msg("refus.macros.creer_macro.3", liste=sorted(doublons)))

    def r(v: float, o: float) -> float:
        return round(v - o, 4)

    def ambigue(f: Fonction) -> str | None:
        """Définition de la fonction, si son nom et sa désignation ne la distinguent pas (broche mâle 1, femelle 1)."""
        memes = [g for g in f.appareil.fonctions if g.nom == f.nom and g.designation == f.designation]
        return f.definition.code if len(memes) > 1 and f.definition is not None else None

    def blindage_de(d: Blindage) -> str | None:
        """Désignation du blindage, si le câble en a plusieurs."""
        autres = [g for g in d.fonction.appareil.fonctions if g.type == "blindage"]
        return d.fonction.designation if len(autres) > 1 else None

    def autre_fonction(b: BoiteNoire, pa) -> str | None:
        """Nom de la fonction du point, quand ce n'est pas celle de la boîte (boîte noire de plusieurs fonctions) ;
        une boîte d'automate ou une vue d'ensemble retrouve ses points par leur désignation."""
        f = pa.point.fonction
        if f is b.fonction or b.fonction.type == "boite_automate" or b.page.type == "vue_ensemble":
            return None
        return f.nom

    libres = [o for o in page.objets if o.boite_id is None] if boite is None else []
    contenu = sb.ContenuMacro(
        placements=[sb.PlacementMacro(appareil=p.fonction.appareil.identifiant, fonction=p.fonction.nom, designation=p.fonction.designation,
                                      definition=ambigue(p.fonction), symbole=p.symbole.code, x=r(p.x, x0), y=r(p.y, y0),
                                      rotation=p.rotation, miroir=p.miroir, conducteurs=p.conducteurs,
                                      paire=p.type_representation == "paire" and p.page.type != "vue_ensemble",
                                      renvois=p.affichage_renvois)
                    for p in sorted(placements, key=lambda p: (p.y, p.x))],
        boites_noires=[sb.BoiteNoireMacro(appareil=b.fonction.appareil.identifiant, fonction=b.fonction.nom, designation=b.fonction.designation,
                                          definition=ambigue(b.fonction), x=r(b.x, x0), y=r(b.y, y0), largeur=b.largeur, hauteur=b.hauteur,
                                          points=[sb.PointBoiteMacro(designation=pa.designation, cote=pa.cote, position=pa.position,
                                                                     fonction=autre_fonction(b, pa)) for pa in b.points],
                                          objets=[_objet_macro(o, b.x, b.y) for o in sorted(b.objets, key=lambda o: (o.y, o.x))],
                                          paire=b.type_representation == "paire" and b.page.type != "vue_ensemble",
                                          renvois=b.affichage_renvois)
                       for b in sorted(boites, key=lambda b: (b.y, b.x))],
        liaisons=[sb.LiaisonMacro(type=s.type, x=r(s.x, x0), y=r(s.y, y0), rotation=s.rotation, cibles=s.cibles,
                                    representation=s.representation)
                  for s in sorted(page.liaisons, key=lambda s: (s.y, s.x)) if pris(s, (s.x, s.y)) and boite is None],
        lignes_liaison=[sb.LigneLiaisonMacro(x1=r(li.x1, x0), y1=r(li.y1, y0), x2=r(li.x2, x0), y2=r(li.y2, y0),
                                             points=[(r(px, x0), r(py, y0)) for px, py in li.points] if li.points else None)
                        for li in sorted(page.lignes_liaison, key=lambda li: (li.y1, li.x1))
                                        if pris(li, *li.sommets) and boite is None],
        interruptions=[sb.InterruptionMacro(cle=i.cle, x=r(i.x, x0), y=r(i.y, y0), direction=i.direction,
                                            source_etoile=bool(i.source_etoile), tous_renvois=bool(i.tous_renvois))
                       for i in sorted(page.interruptions, key=lambda i: (i.y, i.x)) if pris(i, (i.x, i.y)) and boite is None],
        potentiels=[sb.PotentielMacro(x=r(d.x, x0), y=r(d.y, y0), nom=d.nom, nature=d.nature, role=d.role, tension=d.tension,
                                      couleur=d.couleur, section=d.section)
                    for d in sorted(page.definitions, key=lambda d: (d.y, d.x)) if pris(d, (d.x, d.y)) and boite is None],
        definitions_liaison=[sb.DefinitionLiaisonMacro(x=r(d.x, x0), y=r(d.y, y0), numero=d.numero, couleur=d.couleur, section=d.section,
                                                       type_conducteur=d.type_conducteur, paire=d.paire, externe=d.externe,
                                                       section_alternative=d.section_alternative, inverse=bool(d.inverse),
                                                       garder_fil=bool(d.garder_fil))
                             for d in sorted(page.definitions_liaison, key=lambda d: (d.y, d.x))
                             if pris(d, (d.x, d.y)) and not d.automatique and boite is None],
        coupures=[sb.CoupureMacro(x=r(k.x, x0), y=r(k.y, y0))
                  for k in sorted(page.coupures, key=lambda k: (k.y, k.x)) if pris(k, (k.x, k.y)) and boite is None],
        objets=[_objet_macro(o, x0, y0) for o in sorted(libres, key=lambda o: (o.y, o.x)) if pris(o, (o.x, o.y))],
        traits_cable=[sb.TraitCableMacro(appareil=d.fonction.appareil.identifiant, x1=r(d.x1, x0), y1=r(d.y1, y0), x2=r(d.x2, x0),
                                         y2=r(d.y2, y0)) for d in sorted(traits, key=lambda d: (d.y1, d.x1))],
        blindages=[sb.BlindageMacro(appareil=d.fonction.appareil.identifiant, conducteur=blindage_de(d), x1=r(d.x1, x0), y1=r(d.y1, y0),
                                    x2=r(d.x2, x0), y2=r(d.y2, y0), raccord=d.raccord, direction=d.direction)
                   for d in sorted(blindages, key=lambda d: (d.y1, d.x1))],
        objets_implantation=[_objet_implantation(o, x0, y0, {a.identifiant for a in appareils})
                             for o in sorted(objets_impl, key=lambda o: (o.y, o.x))],
        objets_topologie=objets_topo,
        appareils_implantation=[sb.AppareilImplantationMacro(
            appareil=q.fonction.appareil.identifiant, x=r(q.x, x0), y=r(q.y, y0), rotation=q.rotation or 0,
            designation=q.fonction.designation if len(fonctions_placables(q.fonction.appareil)) > 1 else None,
            rail=q.rail.designation if q.rail is not None and q.rail in objets_impl else None, article=q.rang_article or 0,
            degagements=sb.Degagements(**q.degagements) if q.degagements is not None else None,
            adaptateur=q.adaptateur.cle if q.adaptateur is not None and q.rail is not None and q.rail in objets_impl else None,
            poles=_poles_macro(q, objets_impl))
            for q in sorted(places_impl, key=lambda q: (q.y, q.x))],
    )
    if type_ == "symbole" and len(contenu.placements) + len(contenu.boites_noires) != 1:
        raise ErreurDepot(msg("refus.macros.creer_macro.4", valeur=len(contenu.placements) + len(contenu.boites_noires)))
    if type_ == "symbole":  # rien d'autre que la représentation, ses textes et ses graphiques
        contenu = sb.ContenuMacro(placements=contenu.placements, boites_noires=contenu.boites_noires, objets=contenu.objets)
        appareils = [r_.fonction.appareil for r_ in [*placements, *boites] if r_.fonction_id in representees][:1]
    champs = contenu.model_dump()
    affectations = _affectations_macro([*traits, *blindages], appareils) if type_ != "symbole" else []
    if zone is not None:
        cadre = sb.CadreMacro(x=r(x1, x0), y=r(y1, y0), largeur=round(x2 - x1, 4), hauteur=round(y2 - y1, 4))
        v = sb.VarianteMacro(code=variante, affectations=affectations, cadre=cadre, **champs,
                             representation=page.type if page.type != "multipolaire" else None)
    else:
        document = page.document.code if page.document is not None else None
        v = sb.VarianteMacro(code=variante, affectations=affectations,
                             pages=[sb.PageMacro(numero=1, type=page.type, nom=dict(page.nom), cartouche=page.cartouche,
                                                 structure=f"&{document}" if document else None,
                                                 echelle=page.echelle if page.type in ("implantation", "topologie") else None,
                                                 vue=page.vue if page.type == "implantation" else None,
                                                 formulaire=page.formulaire if page.type == "garde" else None, **champs)])
    code = code or f"page-{page.numero}".replace(".", "-")
    noms = dict(description) if description else ({page.projet.langue: nom} if nom else dict(page.nom))
    m = sb.Macro(code=code, type=type_, nom=noms, appareils=[_appareil_macro(a, page, representees, appareils) for a in appareils],
                 variantes=[v])
    d = m.model_dump(mode="json", exclude_defaults=True)
    d["variantes"] = [{"code": variante, **{k: x for k, x in vd.items() if k != "code"}} for vd in d["variantes"]]
    for vd in d["variantes"]:
        for c in vd.get("pages") or [vd]:
            _lettres_de_variante(c)
    return _entier({"code": m.code, "type": m.type, **{k: x for k, x in d.items() if k not in ("code", "type")}})


def _lettres_de_variante(c: dict[str, Any]) -> None:
    """Orientation des symboles et des symboles de liaison écrite par sa lettre de variante (A à H), comme EPLAN,
    au lieu de `rotation` et `miroir` (la lecture de la macro les retrouve ; l'empreinte n'en dépend pas)."""
    for p in c.get("placements") or []:
        rotation, miroir = p.pop("rotation", 0), p.pop("miroir", False)
        if rotation or miroir:
            p["variante"] = lettre_variante(rotation, miroir)
    for li in c.get("liaisons") or []:
        rotation = li.pop("rotation", 0)
        if rotation:
            li["variante"] = lettre_variante(rotation, False)


def _objet_macro(o: ObjetGraphique, x0: float, y0: float) -> sb.ObjetMacro:
    def r(v: float, base: float) -> float:
        return round(v - base, 4)

    return sb.ObjetMacro(type=o.type, x=r(o.x, x0), y=r(o.y, y0), largeur=o.largeur, hauteur=o.hauteur, contenu=o.contenu,
                         textes=dict(o.textes) if o.textes else None,
                         x2=None if o.x2 is None else r(o.x2, x0), y2=None if o.y2 is None else r(o.y2, y0),
                         points=[(r(px, x0), r(py, y0)) for px, py in (o.points or [])] or None,
                         epaisseur=o.epaisseur, style=o.style, ferme=o.ferme, lien=o.lien, taille_texte=o.taille_texte,
                         angle=o.angle, rempli=o.rempli, alignement=o.alignement, fleches=o.fleches,
                         filtre=o.filtre,
                         ilots=[[(r(px, x0), r(py, y0)) for px, py in c] for c in o.ilots] if o.ilots else None)


def _topologie_macro(objets: list, x0: float, y0: float) -> list[sb.ObjetTopologieMacro]:
    """Objets du réseau de topologie pris dans une macro : points et cibles d'abord (les chemins les visent par leur
    rang) ; un chemin dont un bout n'est pas pris le garde libre."""
    ordre = {"point": 0, "cible": 1, "chemin": 2}
    objets = sorted(objets, key=lambda o: (ordre[o.type], o.y, o.x, o.designation))
    rang = {o.id: k for k, o in enumerate(objets)}
    sortie = []
    for o in objets:
        pr = o.proprietes or {}
        sortie.append(sb.ObjetTopologieMacro(
            type=o.type, designation=o.designation or None, x=round(o.x - x0, 4), y=round(o.y - y0, 4),
            points=[(round(px - x0, 4), round(py - y0, 4)) for px, py in o.points or []] if o.type == "chemin" else None,
            depart=rang.get(o.depart_id), arrivee=rang.get(o.arrivee_id),
            structure=o.structure.texte if o.structure is not None else None,
            appareil=o.appareil.repere if o.appareil is not None else None, longueur=o.longueur,
            type_chemin=pr.get("type_chemin") or None, section=pr.get("section")))
    return sortie


def _objet_implantation(o, x0: float, y0: float, identifiants: set[str] = frozenset()) -> sb.ObjetImplantationMacro:
    from tableau.db import depot_implantation as di

    article = o.article.cle if o.article is not None else None
    x, y = round(o.x - x0, 4), round(o.y - y0, 4)
    if o.type == "jeu_barres":  # jeu de barres : longueur et réglages (le profil se déduit des pôles et de l'entraxe)
        from tableau.db.depot_barres import REGLAGES_JEU

        props = {k: v for k, v in (o.proprietes or {}).items() if k in REGLAGES_JEU and v is not None}
        return sb.ObjetImplantationMacro(type=o.type, designation=o.designation, x=x, y=y, article=article,
                                         longueur=o.largeur if o.horizontal else o.hauteur, vertical=not o.horizontal,
                                         barres=props or None)
    if o.type in ("rail", "goulotte", "chemin"):
        longueur, profil = (o.largeur, o.hauteur) if o.horizontal else (o.hauteur, o.largeur)
        accessoires = [sb.AccessoireRailMacro(type=a.type, designation=a.designation,
                                              position=round((a.x - x0) if o.horizontal else (a.y - y0), 4),
                                              largeur=a.largeur if o.horizontal else a.hauteur,
                                              article=a.article.cle if a.article is not None else None,
                                              de=_de_macro(a, o, identifiants))
                       for a in sorted(o.accessoires, key=lambda a: (a.y, a.x))] if o.type == "rail" else []
        props = (o.proprietes or {}) if o.type == "chemin" else {}  # chemin de routage : profondeurs
        return sb.ObjetImplantationMacro(type=o.type, designation=o.designation, x=x, y=y, longueur=longueur, largeur=profil,
                                         article=article, vertical=not o.horizontal, accessoires=accessoires,
                                         z=props.get("z"), z2=props.get("z2"))
    if o.type == "passage":  # passage de câblage : profondeurs, capacité, longueur supplémentaire
        props = o.proprietes or {}
        return sb.ObjetImplantationMacro(type=o.type, designation=o.designation, x=x, y=y, largeur=o.largeur, hauteur=o.hauteur,
                                         article=article, **{k: props.get(k) for k in ("z", "z2", "capacite", "longueur_supplementaire")})
    if o.type == "plage":  # plage de routage : profondeurs du pavé
        props = o.proprietes or {}
        return sb.ObjetImplantationMacro(type=o.type, designation=o.designation, x=x, y=y, largeur=o.largeur, hauteur=o.hauteur,
                                         z=props.get("z"), z2=props.get("z2"))
    forme = (o.proprietes or {}).get("forme") if o.type == "decoupe" else None  # découpe ronde ou contour libre (Pro Panel)
    points = [tuple(p) for p in o.proprietes["points"]] if forme == "contour" else None
    portee = di.portee_zone(o) if o.type == "zone_interdite" and di.portee_zone(o) != "percage" else None
    return sb.ObjetImplantationMacro(type=o.type, designation=o.designation, x=x, y=y, largeur=o.largeur, hauteur=o.hauteur, article=article,
                                     forme=forme if forme in ("ronde", "contour") else None, points=points, portee=portee,
                                     legende=di.mode_legende(o),
                                     thermique=dict((o.proprietes or {}).get("thermique") or {}) or None if o.type == "armoire" else None)


def _de_macro(a, rail, identifiants: set[str]) -> str | None:
    """Source d'un accessoire dans la macro : `rail` (liste de l'article de son rail), l'appareil de la macro
    (`-K1`, `-X1:3`), ou rien (accessoire posé à la main, ou source hors de la macro)."""
    if a.source_objet is not None:
        return "rail" if a.source_objet is rail else None
    f = a.source_fonction
    if f is None or f.appareil.identifiant not in identifiants:
        return None
    return f.appareil.identifiant + (f":{f.designation}" if f.designation and len(fonctions_placables(f.appareil)) > 1 else "")


def _affectations_macro(traits, appareils: list[Appareil]) -> list[sb.AffectationMacro]:
    """Affectations des conducteurs des câbles tracés dans la sélection, quand les deux bouts de la connexion
    sont des points d'appareils de la macro (`-X1:3` : borne, broche ou point automate 3 ; `-K1:A1` : point A1)."""
    from tableau.db.depot_cables import conducteurs_de

    etiquettes = {}
    for ap in appareils:
        for f in ap.fonctions:
            for pt in f.points:
                x = f.designation if f.type in ("borne", *TYPES_BROCHE, *TYPES_POINT_AUTOMATE) and f.designation else pt.marquage
                if x:
                    etiquettes[pt.id] = f"{ap.identifiant}:{x}"
    resultat, vus = [], set()
    for d in traits:
        cable = d.fonction.appareil
        if cable.id in vus:
            continue
        vus.add(cable.id)
        for f in conducteurs_de(cable):
            a = f.affectation
            if a is None or a.point_a_id not in etiquettes or a.point_b_id not in etiquettes:
                continue
            resultat.append(sb.AffectationMacro(cable=cable.identifiant, conducteur=f.designation, de=etiquettes[a.point_a_id],
                                                vers=etiquettes[a.point_b_id], automatique=a.automatique))
    return resultat


def ecrire_macro(chemin: str | Path, macro: dict[str, Any]) -> None:
    """Écrit la macro dans un fichier YAML de bibliothèque (clé `macros:`) ; une macro de même code
    déjà présente dans le fichier est remplacée, les autres sont gardées."""
    chemin = Path(chemin)
    contenu: dict[str, Any] = {}
    if chemin.exists():
        contenu = yaml.safe_load(chemin.read_text(encoding="utf-8")) or {}
        if not isinstance(contenu, dict):
            raise ErreurDepot(msg("refus.macros.ecrire_macro", chemin=chemin))
    liste = [m for m in contenu.get("macros") or [] if m.get("code") != macro["code"]]
    contenu["macros"] = [*liste, macro]
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(texte_yaml(contenu), encoding="utf-8")


# --- bords de macro (Makrokasten d'EPLAN) -------------------------------------------------------------

VARIANTES_MACRO = tuple(chr(c) for c in range(ord("A"), ord("Q")))


def _verifier_bord(nom: str, variante: str, type_: str, largeur: float, hauteur: float, usage: str = "definissant") -> None:
    import re

    from tableau.db.schemas import TYPES_BORD_MACRO, USAGES_BORD_MACRO

    if usage not in USAGES_BORD_MACRO:
        raise ErreurDepot(msg("refus.macros.verifier_bord", liste=', '.join(USAGES_BORD_MACRO)))
    from tableau.standard.schema import CODE

    if not nom or not re.fullmatch(CODE, nom) or len(nom) > 60:
        raise ErreurDepot(msg("refus.macros.verifier_bord.2", nom=nom))
    if variante not in VARIANTES_MACRO:
        raise ErreurDepot(msg("refus.macros.verifier_bord.3", variante=variante))
    if type_ not in TYPES_BORD_MACRO:
        raise ErreurDepot(msg("refus.macros.verifier_bord.4", liste=', '.join(TYPES_BORD_MACRO)))
    if largeur <= 0 or hauteur <= 0:
        raise ErreurDepot(msg("refus.macros.verifier_bord.5"))


def poser_bord_macro(session: Session, page: Page, x: float, y: float, largeur: float, hauteur: float, nom: str,
                     variante: str = "A", type_: str = "fenetre", description: Mapping[str, str] | str | None = None,
                     insertion: tuple[float, float] | None = None, usage: str = "definissant") -> BordMacro:
    """Dessine un bord de macro (Makrokasten d'EPLAN) : le rectangle (x, y, largeur, hauteur) qui délimite une macro
    de fenêtre ou de symbole, son nom (code de la macro), sa variante (A à P) et son point d'insertion (défaut :
    le coin haut gauche). Les coordonnées sont alignées sur la grille. `usage` : `definissant` (le bord définit la
    variante, la génération le reprend) ou `referencant` (il montre une macro définie ailleurs, la génération
    l'ignore), comme l'usage du bord de macro d'EPLAN."""
    from tableau.db.depot_schemas import verifier_modifiable

    verifier_modifiable(page)
    variante = (variante or "A").upper()
    _verifier_bord(nom, variante, type_, largeur, hauteur, usage)
    x, y = aligner(x), aligner(y)
    px, py = (x, y) if insertion is None else (aligner(insertion[0]), aligner(insertion[1]))
    if isinstance(description, str):
        description = {page.projet.langue: description} if description else {}
    b = BordMacro(page=page, nom=nom, variante=variante, type=type_, description=dict(description or {}), x=x, y=y,
                  largeur=round(float(largeur), 4), hauteur=round(float(hauteur), 4), insertion_x=px, insertion_y=py, usage=usage)
    session.add(b)
    session.flush()
    return b


def modifier_bord_macro(session: Session, bord: BordMacro, *, nom: str | None = None, variante: str | None = None,
                        type_: str | None = None, description: Mapping[str, str] | str | None = None,
                        largeur: float | None = None, hauteur: float | None = None,
                        insertion: tuple[float, float] | None = None, usage: str | None = None,
                        attribution_manuelle: bool | None = None) -> None:
    """Change le nom, la variante, le type, la description, la taille, le point d'insertion ou l'usage du bord.
    `attribution_manuelle` : la case d'EPLAN ; la décocher abandonne l'affectation manuelle des objets.

    Renommé sans description donnée, le bord perd la sienne : celle d'un bord inséré est le nom de la macro d'origine,
    que la macro créée depuis le bord ne doit pas reprendre (deux « Départ relais » dans la liste des macros)."""
    from tableau.db.depot_schemas import verifier_modifiable

    verifier_modifiable(bord.page)
    if nom is not None and nom != bord.nom and description is None:
        description = {}
    nom = bord.nom if nom is None else nom
    variante = bord.variante if variante is None else variante.upper()
    type_ = bord.type if type_ is None else type_
    largeur = bord.largeur if largeur is None else largeur
    hauteur = bord.hauteur if hauteur is None else hauteur
    usage = bord.usage if usage is None else usage
    _verifier_bord(nom, variante, type_, largeur, hauteur, usage)
    bord.nom, bord.variante, bord.type, bord.usage = nom, variante, type_, usage
    bord.largeur, bord.hauteur = round(float(largeur), 4), round(float(hauteur), 4)
    if description is not None:
        if isinstance(description, str):
            description = {bord.page.projet.langue: description.strip()} if description.strip() else {}
        bord.description = dict(description)
    if insertion is not None:
        bord.insertion_x, bord.insertion_y = aligner(insertion[0]), aligner(insertion[1])
    if attribution_manuelle is False:
        bord.attribution_manuelle, bord.objets = False, []
    elif attribution_manuelle:
        bord.attribution_manuelle = True
    session.flush()


OBJETS_BORD = {c.__tablename__: c for c in (PlacementSymbole, BoiteNoire, SymboleLiaison, LigneLiaison, Interruption, DefinitionPotentiel,
                                            DefinitionLiaison, PointCoupure, ObjetGraphique, DefinitionCable, Blindage, ObjetImplantation,
                                            PlacementImplantation, ObjetTopologie)}
"""Objets qu'on peut affecter à la main à un bord de macro (ceux qu'une macro emporte)."""

MODES_AFFECTATION = ("ajouter", "retirer", "remplacer")


def _objets_zone(page: Page, x1: float, y1: float, x2: float, y2: float) -> list:
    """Objets de la page qu'un bord de macro contient (mêmes règles que `creer_macro` : point d'ancrage dans la zone, une
    boîte noire, un trait de câble, un blindage, une ligne de liaison ou un objet d'implantation entièrement)."""
    def dedans(x: float, y: float) -> bool:
        return x1 - 1e-6 <= x <= x2 + 1e-6 and y1 - 1e-6 <= y <= y2 + 1e-6

    return ([p for p in page.placements if dedans(p.x, p.y)]
            + [b for b in page.boites_noires if dedans(b.x, b.y) and dedans(b.x + b.largeur, b.y + b.hauteur)]
            + [s for s in page.liaisons if dedans(s.x, s.y)]
            + [li for li in page.lignes_liaison if all(dedans(px, py) for px, py in li.sommets)]
            + [i for i in page.interruptions if dedans(i.x, i.y)]
            + [d for d in page.definitions if dedans(d.x, d.y)]
            + [k for k in page.coupures if dedans(k.x, k.y)]
            + [d for d in page.definitions_liaison if dedans(d.x, d.y) and not d.automatique]
            + [o for o in page.objets if o.boite_id is None and dedans(o.x, o.y)]
            + [d for d in page.definitions_cable if dedans(d.x1, d.y1) and dedans(d.x2, d.y2)]
            + [d for d in page.blindages if dedans(d.x1, d.y1) and dedans(d.x2, d.y2)]
            + [o for o in page.objets_implantation if dedans(o.x, o.y) and dedans(o.x + o.largeur, o.y + o.hauteur)]
            + [q for q in page.placements_implantation if dedans(q.x, q.y) and dedans(q.x + q.largeur, q.y + q.hauteur)]
            + [o for o in page.objets_topologie if all(dedans(px, py) for px, py in o.sommets)])


def objets_affectes(session: Session, bord: BordMacro) -> list:
    """Objets affectés à la main au bord, encore présents sur sa page (un objet supprimé depuis n'y est plus)."""
    resultat = []
    for table, ident in bord.objets or []:
        modele = OBJETS_BORD.get(table)
        try:
            o = session.get(modele, uuid.UUID(str(ident))) if modele is not None else None
        except ValueError:
            o = None
        if o is not None and o.page_id == bord.page_id:
            resultat.append(o)
    return resultat


def contenu_bord(session: Session, bord: BordMacro) -> list:
    """Ce que le bord met dans sa macro (« Sélectionner les objets associés » d'EPLAN) : les objets affectés à la main
    (affectation manuelle), sinon ce qu'il contient."""
    if bord.attribution_manuelle:
        return objets_affectes(session, bord)
    return _objets_zone(bord.page, bord.x, bord.y, bord.x + bord.largeur, bord.y + bord.hauteur)


def affecter_objets_bord(session: Session, bord: BordMacro, objets: list, mode: str = "ajouter") -> list:
    """Affecte des objets de la page au bord (« Objekte dem Makrokasten zuordnen » d'EPLAN) : l'affectation manuelle
    s'active, et le bord ne met plus dans sa macro que les objets affectés, dedans ou hors du bord. `mode` : `ajouter`
    (défaut, comme la commande d'EPLAN), `retirer`, ou `remplacer` (la liste devient celle donnée). Rend le contenu."""
    from tableau.db.depot_schemas import verifier_modifiable

    verifier_modifiable(bord.page)
    if mode not in MODES_AFFECTATION:
        raise ErreurDepot(msg("refus.macros.affecter_objets_bord", liste=', '.join(MODES_AFFECTATION)))
    for o in objets:
        if type(o).__tablename__ not in OBJETS_BORD:
            raise ErreurDepot(msg("refus.macros.affecter_objets_bord.2", tablename__=type(o).__tablename__))
        if o.page_id != bord.page_id:
            raise ErreurDepot(msg("refus.macros.affecter_objets_bord.3"))
        if isinstance(o, ObjetGraphique) and o.boite_id is not None:
            raise ErreurDepot(msg("refus.macros.affecter_objets_bord.4"))
    actuels = [] if mode == "remplacer" or not bord.attribution_manuelle else objets_affectes(session, bord)
    ids = {o.id for o in objets}
    if mode == "retirer":
        liste = [o for o in actuels if o.id not in ids]
    else:
        liste = actuels + [o for o in objets if o.id not in {x.id for x in actuels}]
    bord.attribution_manuelle = True
    bord.objets = [[type(o).__tablename__, str(o.id)] for o in liste]
    session.flush()
    return liste


def abandonner_affectation_bord(session: Session, bord: BordMacro) -> None:
    """Abandonne l'affectation manuelle (« Manuelle Zuordnung verwerfen » d'EPLAN) : le bord contient de nouveau ce qui
    est dedans."""
    from tableau.db.depot_schemas import verifier_modifiable

    verifier_modifiable(bord.page)
    bord.attribution_manuelle = False
    bord.objets = []
    session.flush()


def bords_macro(session: Session, projet: Projet, nom: str | None = None) -> list[BordMacro]:
    """Bords de macro du projet (de nom `nom`), dans l'ordre des pages puis des variantes."""
    rang = {p.id: i for i, p in enumerate(pages(session, projet))}
    q = select(BordMacro).join(Page).where(Page.projet_id == projet.id)
    if nom is not None:
        q = q.where(BordMacro.nom == nom)
    return sorted(session.scalars(q), key=lambda b: (b.nom, b.variante, rang.get(b.page_id, 0), b.y, b.x))


def creer_macro_bord(session: Session, bord: BordMacro) -> dict[str, Any]:
    """La macro du seul bord : son contenu (ou, en affectation manuelle, les objets qui lui sont affectés), coordonnées
    relatives à son point d'insertion, sa variante."""
    objets = [o.id for o in objets_affectes(session, bord)] if bord.attribution_manuelle else None
    return creer_macro(session, bord.page, bord.nom, (bord.x, bord.y, bord.x + bord.largeur, bord.y + bord.hauteur),
                       insertion=(bord.insertion_x, bord.insertion_y), variante=bord.variante, type_=bord.type,
                       description=bord.description or None, objets=objets)


def creer_macro_depuis_bords(session: Session, projet: Projet, nom: str) -> dict[str, Any]:
    """Macro de nom `nom` depuis les bords de macro du projet, comme la génération des macros d'EPLAN : chaque bord
    donne une variante (sa lettre) ; plusieurs bords de même nom font les variantes d'une même macro. Les
    appareils sont ceux de toutes les variantes (un appareil décrit autrement dans deux variantes est refusé)."""
    bords = [b for b in bords_macro(session, projet, nom) if b.usage == "definissant"]  # un bord référençant ne définit rien
    if not bords:
        raise ErreurDepot(msg("refus.macros.creer_macro_depuis_bords", nom=nom))
    if len({b.type for b in bords}) > 1:
        raise ErreurDepot(msg("refus.macros.creer_macro_depuis_bords.2", nom=nom, liste=', '.join(sorted({b.type for b in bords}))))
    vues = [b.variante for b in bords]
    if doubles := sorted({v for v in vues if vues.count(v) > 1}):
        raise ErreurDepot(msg("refus.macros.creer_macro_depuis_bords.3", nom=nom, liste=', '.join(doubles)))
    macro: dict[str, Any] | None = None
    appareils: dict[str, dict[str, Any]] = {}
    variantes = []
    for b in bords:
        m = creer_macro_bord(session, b)
        macro = macro or m
        if b.description and not macro.get("nom"):
            macro["nom"] = dict(b.description)
        for a in m.get("appareils", []):
            if a["identifiant"] in appareils and appareils[a["identifiant"]] != a:
                raise ErreurDepot(msg("refus.macros.creer_macro_depuis_bords.4", nom=nom, identifiant=a['identifiant'], variante=b.variante))
            appareils.setdefault(a["identifiant"], a)
        variantes.extend(m["variantes"])
    assert macro is not None
    macro["appareils"] = sorted(appareils.values(), key=lambda a: a["identifiant"])
    if not macro["appareils"]:
        macro.pop("appareils")
    macro["variantes"] = sorted(variantes, key=lambda v: v["code"])
    return macro


def _macro_connue(session: Session, page: Page, nom: str) -> bool:
    """La macro `nom` existe-t-elle dans le profil du projet, ou par un bord définissant du projet ?"""
    from tableau.db.bibliotheque import Macro as MacroDb

    if session.scalar(select(MacroDb.id).where(MacroDb.profil_id == page.projet.profil_id, MacroDb.code == nom)) is not None:
        return True
    return session.scalar(select(BordMacro.id).join(Page).where(Page.projet_id == page.projet_id, BordMacro.nom == nom,
                                                                 BordMacro.usage == "definissant").limit(1)) is not None


def controler_bords_macro(page: Page) -> list:
    """Contrôles des bords de macro de la page (vérifiables en ligne) : nom et variante en double dans le projet,
    bord vide, macro de symbole qui n'a pas une seule représentation."""
    from sqlalchemy.orm import object_session

    from tableau.constats import avertissement, erreur

    if not page.bords_macro:
        return []
    session = object_session(page)
    c = []
    for b in sorted(page.bords_macro, key=lambda b: (b.nom, b.variante)):
        ou = msg("macro.objet_bord", page=nom_page(page), nom=b.nom, variante=b.variante)
        if b.usage == "referencant":  # il montre une macro définie ailleurs : dans le profil, ou par un bord définissant
            if session is not None and not _macro_connue(session, page, b.nom):
                c.append(avertissement("macro.bord_reference", msg("macro.bord_reference", nom=b.nom), ou))
            continue
        if session is not None:
            autres = session.scalars(select(BordMacro).join(Page).where(
                Page.projet_id == page.projet_id, BordMacro.nom == b.nom, BordMacro.variante == b.variante, BordMacro.id != b.id,
                BordMacro.usage == "definissant")).all()
            if autres:
                c.append(erreur("macro.bord_double", msg("macro.bord_double",
                                                         nom=b.nom, variante=b.variante, liste=', '.join(sorted({nom_page(x.page) for x in autres}))), ou))
        x2, y2 = b.x + b.largeur, b.y + b.hauteur

        def dedans(x: float, y: float) -> bool:
            return b.x - 1e-6 <= x <= x2 + 1e-6 and b.y - 1e-6 <= y <= y2 + 1e-6

        if b.attribution_manuelle and session is not None:  # le bord ne contient que les objets qui lui sont affectés
            affectes = objets_affectes(session, b)
            representations = [o for o in affectes if isinstance(o, (PlacementSymbole, BoiteNoire))]
            autres_objets = [o for o in affectes if not isinstance(o, (PlacementSymbole, BoiteNoire))]
        else:
            representations = ([p for p in page.placements if dedans(p.x, p.y)]
                               + [q for q in page.boites_noires if dedans(q.x, q.y) and dedans(q.x + q.largeur, q.y + q.hauteur)])
            autres_objets = ([o for o in page.objets if dedans(o.x, o.y)] + [s for s in page.liaisons if dedans(s.x, s.y)]
                             + [li for li in page.lignes_liaison if dedans(li.x1, li.y1) and dedans(li.x2, li.y2)]
                             + [q for q in page.placements_implantation if dedans(q.x, q.y)])
        if not representations and not autres_objets:
            c.append(avertissement("macro.bord_vide", msg("macro.bord_vide", nom=b.nom, variante=b.variante), ou))
        elif b.type == "symbole" and len(representations) != 1:
            c.append(erreur("macro.bord_symbole", msg("macro.bord_symbole", nom=b.nom, variante=b.variante, n=len(representations)), ou))
    return c


__all__ = ["CHOIX", "ETATS", "MODES_AFFECTATION", "MODIFICATIONS", "OBJETS_BORD", "VARIANTES_MACRO", "abandonner_affectation_bord",
           "affecter_objets_bord", "contenu_bord", "objets_affectes", "RapportActualisation", "RapportMacro", "actualiser_insertion",
           "index_macros_symbole", "macros_symbole_pour", "poser_macro_symbole",
           "actualiser_insertions", "bords_macro", "controler_bords_macro", "creer_macro", "creer_macro_bord", "creer_macro_depuis_bords",
           "modifier_bord_macro", "poser_bord_macro", "ecrire_macro", "etat_insertion", "inserer_macro", "insertions", "macro_de", "oublier_insertion",
           "RapportRattachement", "rattacher_insertion"]
