"""Pages et représentation graphique (modèle v0.2), et calcul du schéma d'un projet.

Types de page (`TYPES_PAGE`), comme EPLAN : `multipolaire` (un trait par pôle), `unifilaire` (un seul
trait, symboles de la bibliothèque unifilaire, nombre de conducteurs sur une barre oblique), `vue_ensemble`
(automate), `graphique` (dessin libre seul), `implantation` (vue de face à l'échelle), `garde` (données du
projet mises en page par un formulaire, sans grille ni schéma) et `rapport` (pages générées). Une fonction
représentée des deux façons porte les **renvois croisés** unifilaire ↔ multipolaire (`renvois_unifilaire`),
comme la vue d'ensemble automate.

Les liaisons naissent de l'autoconnecting (`tableau.schemas.autoconnexion`) : rien n'est
stocké entre deux points alignés ; une ligne de liaison dessinée (`LigneLiaison`) relie en plus deux points
quelconques. L'ordre de câblage d'un symbole de liaison suit l'ordre de lecture, ou les cibles choisies au nœud. Potentiels, connexions, renvois, image des contacts et
« page x/N » se recalculent à chaque lecture.
"""

from __future__ import annotations

import math
import re
import uuid
from collections import deque
from collections.abc import Hashable, Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from tableau.constats import Constat, avertissement, dans_les_langues, erreur, et, info, msg
from tableau.db import journal as _journal  # noqa: F401
from tableau.db.bibliotheque import Symbole
from tableau.db.depot import ErreurDepot
from tableau.db.depot_projets import appliquer_structure, fonction_externe, lire_structure, moteur_projet, repere_structure
from tableau.db.projets import (
    ASPECTS,
    ASPECTS_APPAREIL,
    Appareil,
    Fonction,
    TYPES_BROCHE,
    TYPES_POINT_AUTOMATE,
    TYPES_TRAVERSANTS,
    PointConnexion,
    Projet,
    structure_de,
    texte_structure,
)
from tableau.db.schemas import (
    FLECHES,
    STYLES_TRAIT,
    TYPES_LIAISON,
    TYPES_OBJET_GRAPHIQUE,
    TYPES_PAGE,
    TYPES_REPRESENTATION,
    AccessoireImplantation,
    Blindage,
    BoiteNoire,
    BordMacro,
    DefinitionCable,
    DefinitionLiaison,
    DefinitionPotentiel,
    Interruption,
    LigneLiaison,
    ObjetGraphique,
    ObjetImplantation,
    ObjetTopologie,
    Page,
    PlacementImplantation,
    PlacementSymbole,
    PointAppareil,
    PointCoupure,
    SymboleLiaison,
)
from tableau.schemas import graphe
from tableau.schemas.autoconnexion import PointGraphique, Segment, coupe, point_sous, points_traverses_polyligne, relier, relier_lignes, segment_sous
from tableau.schemas.geometrie import VARIANTES_SANS_MIROIR, Cadre, aligner, direction, orientation, transformer, variante
from tableau.schemas.geometrie import variante as variante_de

TYPES_SOURCE = {"alimentation"}
TYPES_SOURCE_SORTIE = {"pole_puissance", "protection"}
ATTRIBUTS_TENSION_BOBINE = ("U_bobine", "Uc", "U_commande", "Ucoil")


# --- pages ---------------------------------------------------------------------------------


def _gabarit_cartouche(projet: Projet, code: str | None):
    cartouches = moteur_projet(projet).standard.cartouches
    if not cartouches:
        raise ErreurDepot(msg("refus.schemas.gabarit_cartouche"))
    if code is None:
        return cartouches[0]
    g = next((c for c in cartouches if c.code == code), None)
    if g is None:
        raise ErreurDepot(msg("refus.schemas.gabarit_cartouche.2", code=code, valeur=[c.code for c in cartouches]))
    return g


def cadre_gabarit(projet: Projet, code: str | None) -> Cadre:
    g = _gabarit_cartouche(projet, code)
    return Cadre.depuis_gabarit(g.format, g.orientation, g.grille.colonnes, g.grille.lignes, g.sens_report == "horizontal")


def cadre(page: Page) -> Cadre:
    return cadre_gabarit(page.projet, page.cartouche)


def verifier_modifiable(page: Page) -> None:
    """Une page de rapport ne porte que son contenu généré (`tableau.db.depot_rapports`).

    C'est aussi le point d'accroche des verrous : la page (et son projet) doit être libre, ou
    verrouillée par l'acteur de la session (modèle §9)."""
    from sqlalchemy.orm import object_session

    from tableau.db.verrous import verifier_libre

    session = object_session(page)
    if session is not None:
        verifier_libre(session, page)
    if page.rapport_id is not None or page.rapport is not None:
        raise ErreurDepot(msg("refus.schemas.verifier_modifiable", nom_page=nom_page(page)))


def verifier_schema(page: Page) -> None:
    """Pose d'un objet de schéma : refusée sur une page de rapport et sur une page de garde, qui ne porte
    que son formulaire (comme dans EPLAN, où une page de garde n'a ni grille ni schéma). Le dessin libre,
    lui, se pose sur toute page."""
    verifier_modifiable(page)
    if page.type == "garde":
        raise ErreurDepot(msg("refus.schemas.verifier_schema", nom_page=nom_page(page)))


def _cle_numero(numero: str) -> tuple:
    """Tri naturel des numéros de page, comme EPLAN : `10` < `10a` < `10b` < `11` (chiffres comparés en nombre, lettres
    en texte, partie par partie : `2.10` après `2.9`)."""
    return tuple(tuple((0, int(x), "") if x.isdigit() else (1, 0, x) for x in re.findall(r"\d+|\D+", p))
                 for p in numero.replace("-", ".").split("."))


def cle_page(page: Page) -> tuple:
    """Ordre des pages : structure (dans l'ordre des aspects et des repères), puis numéro."""
    rangs = []
    for a in ASPECTS:
        r = getattr(page, {"==": "groupe", "=": "installation", "++": "implantation", "+": "lieu", "#": "libre", "&": "document"}[a])
        rangs.append((r.ordre, r.code) if r is not None else (-1, ""))
    return (*rangs, _cle_numero(page.numero))


def pages(session: Session, projet: Projet) -> list[Page]:
    return sorted(session.scalars(select(Page).where(Page.projet_id == projet.id)), key=cle_page)


def nom_page(page: Page) -> str:
    """`=A1+S01&EFS/21`."""
    return f"{texte_structure(page)}/{page.numero}"


def creer_page(session: Session, projet: Projet, numero: str, nom: Mapping[str, str] | str = "", structure: str | Mapping[str, str] | None = None,
               type_: str = "multipolaire", cartouche: str | None = None, echelle: float | str | None = None,
               formulaire: str | None = None, vue: str | None = None) -> Page:
    """Crée une page ; une page d'implantation a une échelle (`1:5` ou 5 ; 1:1 par défaut, comme EPLAN) et une
    vue (face par défaut, porte, gauche, droite) ;
    une page de garde a le formulaire du standard qui la met en page (à défaut le premier `usage: garde`)."""
    numero = str(numero).strip()
    if not numero:
        raise ErreurDepot(msg("refus.schemas.creer_page"))
    if type_ not in TYPES_PAGE:
        raise ErreurDepot(msg("refus.schemas.creer_page.2", type_=type_, liste=', '.join(TYPES_PAGE)))
    if formulaire is not None and type_ != "garde":
        raise ErreurDepot(msg("refus.schemas.creer_page.3"))
    code_formulaire = _formulaire_garde(projet, formulaire) if type_ == "garde" else None
    g = _gabarit_cartouche(projet, cartouche)
    valeurs = lire_structure(structure) if isinstance(structure, str) or structure is None else dict(structure)
    nom_complet = "".join(f"{a}{valeurs[a]}" for a in ASPECTS if a in valeurs) + f"/{numero}"
    if any(nom_page(x) == nom_complet for x in pages(session, projet)):
        raise ErreurDepot(msg("refus.schemas.creer_page.4", nom_complet=nom_complet))
    if echelle not in (None, "") and type_ not in ("implantation", "topologie"):
        raise ErreurDepot(msg("refus.schemas.creer_page.5"))
    if vue not in (None, "", "face") and type_ != "implantation":
        raise ErreurDepot(msg("refus.schemas.creer_page.6"))
    p = Page(projet=projet, numero=numero, type=type_, cartouche=g.code, formulaire=code_formulaire,
             nom={projet.langue: nom} if isinstance(nom, str) else dict(nom))
    if echelle not in (None, ""):
        from tableau.db.depot_implantation import lire_echelle

        p.echelle = lire_echelle(echelle)
        if p.echelle == 1:
            p.echelle = None
    elif type_ == "topologie":  # plan de situation : 1:100 par défaut (une des échelles de topologie d'EPLAN)
        from tableau.db.depot_topologie import ECHELLE_DEFAUT

        p.echelle = ECHELLE_DEFAUT
    if vue not in (None, ""):
        from tableau.db.depot_implantation import lire_vue

        p.vue = lire_vue(vue)
    session.add(p)
    appliquer_structure(session, p, projet, valeurs, aspects=ASPECTS)
    session.flush()
    return p


def renommer_page(session: Session, page: Page, nom: Mapping[str, str] | str | None) -> Page:
    """Change la description (le nom) d'une page : un texte, dans la langue du projet (les autres langues restent), ou
    un nom multilingue. Vide : effacé. Le numéro et la structure ne changent pas. Une page de rapport est nommée par
    son rapport : refusé."""
    if page.rapport_id is not None:
        raise ErreurDepot(msg("refus.schemas.renommer_page", nom_complet=nom_page(page)))
    langue = page.projet.langue
    if isinstance(nom, Mapping):
        nouveau = {str(k): str(v).strip() for k, v in nom.items() if str(v or "").strip()}
    else:
        texte = str(nom or "").strip()
        nouveau = {k: v for k, v in (page.nom or {}).items() if k != langue}
        if texte:
            nouveau[langue] = texte
    page.nom = nouveau
    session.flush()
    return page


def _formulaire_garde(projet: Projet, code: str | None) -> str:
    """Formulaire de page de garde du standard : celui demandé, ou le premier `usage: garde`."""
    from tableau.db.depot_rapports import formulaire as lire_formulaire

    if code:
        return lire_formulaire(projet, code, "garde").code
    gardes = [f for f in moteur_projet(projet).standard.formulaires if f.usage == "garde"]
    if not gardes:
        raise ErreurDepot(msg("refus.schemas.formulaire_garde"))
    return gardes[0].code


def page_par_nom(session: Session, projet: Projet, nom: str) -> Page:
    """`=A1+S01/21`, ou `21` si le numéro est unique dans le projet."""
    from tableau.db.acces import lecture_partielle, lisible

    liste = pages(session, projet)
    if lecture_partielle(session, projet.id):
        liste = [p for p in liste if lisible(session, p)]  # une page cachée est inconnue, même pour une écriture
    trouves = [p for p in liste if nom_page(p) == nom] or [p for p in liste if p.numero == nom]
    if len(trouves) != 1:
        raise ErreurDepot(msg("refus.schemas.page_par_nom", valeur=msg("refus.commun.ambigue") if trouves else msg("refus.commun.inconnue"), nom=nom))
    return trouves[0]


# --- objets de la page ----------------------------------------------------------------------


def symboles_pour(session: Session, fonction: Fonction, representation: str | None = None) -> list[Symbole]:
    """Symboles de la définition de la fonction ; `representation` (`multipolaire` ou `unifilaire`) ne garde
    que ceux de cette bibliothèque, comme EPLAN sépare symboles multipolaires et unifilaires."""
    if fonction.definition_id is None:
        return []
    liste = list(session.scalars(select(Symbole).where(Symbole.definition_id == fonction.definition_id).order_by(Symbole.code)))
    return [s for s in liste if representation is None or s.representation == representation]


def symbole_adapte(candidats: list[Symbole], fonction: Fonction) -> Symbole:
    """Symbole proposé d'office parmi les candidats, comme la sélection de symboles d'EPLAN qui retient ceux dont les
    points de connexion conviennent à la fonction : d'abord un symbole qui a, pour chaque point logique, autant de ports
    que la fonction a de points (deux « + » : deux ports « + »), puis un qui les représente tous, sinon le premier."""
    from collections import Counter

    voulus = Counter(pt.point_logique for pt in fonction.points if pt.point_logique)

    def ports(sy: Symbole) -> Counter:
        return Counter(p.point_logique for p in sy.ports)

    if voulus:
        for test in (lambda c: all(c[k] == n for k, n in voulus.items()), lambda c: all(c[k] >= n for k, n in voulus.items())):
            trouve = next((sy for sy in candidats if test(ports(sy))), None)
            if trouve is not None:
                return trouve
    return candidats[0]


def symboles_proposes(session: Session, fonction: Fonction) -> list[Symbole]:
    """Symboles de la fonction, celui proposé d'office (`symbole_adapte`) en tête de chaque représentation : la
    sélection de symboles de l'éditeur le présélectionne (deux « + » : le symbole à deux « + »), comme EPLAN."""
    liste = symboles_pour(session, fonction)
    tete = {}
    for rep in dict.fromkeys(sy.representation for sy in liste):
        tete[rep] = symbole_adapte([sy for sy in liste if sy.representation == rep], fonction)
    return sorted(liste, key=lambda sy: sy is not tete[sy.representation])


def symboles_page(session: Session, fonction: Fonction, page: Page) -> list[Symbole]:
    """Symboles de la fonction posables sur la page : unifilaires sur une page unifilaire, multipolaires ailleurs ;
    sur une page de vue d'ensemble, d'abord les **symboles de vue d'ensemble** de la bibliothèque (représentation
    `vue_ensemble`, comme les symboles d'ensemble d'EPLAN), puis les multipolaires qui en tiennent lieu."""
    if page.type == "vue_ensemble":
        return symboles_pour(session, fonction, "vue_ensemble") + symboles_pour(session, fonction, "multipolaire")
    return symboles_pour(session, fonction, representation_page(page))


def representation_page(page: Page) -> str:
    """Bibliothèque de symboles d'une page : `unifilaire` sur une page unifilaire, `multipolaire` ailleurs."""
    return "unifilaire" if page.type == "unifilaire" else "multipolaire"


def conducteurs_unifilaire(placement: PlacementSymbole) -> int:
    """Nombre de conducteurs d'une représentation unifilaire : celui saisi, sinon le nombre de fonctions de
    même définition de l'appareil (ses pôles), au moins 1 — comme le nombre de conducteurs qu'EPLAN écrit
    sur la barre oblique d'un symbole unifilaire."""
    if placement.conducteurs:
        return placement.conducteurs
    f = placement.fonction
    if f.definition_id is None:
        return 1
    return max(1, sum(1 for autre in f.appareil.fonctions if autre.definition_id == f.definition_id))


def _rotation(rotation: int) -> int:
    if rotation not in (0, 90, 180, 270):
        raise ErreurDepot(msg("refus.schemas.rotation"))
    return rotation


def orientation_variante(lettre: str) -> tuple[int, bool]:
    """(rotation, miroir) d'une variante saisie (A à H), ou `ErreurDepot`."""
    try:
        return orientation(lettre)
    except ValueError as exc:
        raise ErreurDepot(str(exc)) from None


def _orientation(rotation, miroir, lettre: str | None) -> tuple[int, bool]:
    """Orientation saisie par la variante ou par (rotation, miroir) — pas les deux en désaccord."""
    if lettre in (None, ""):
        return _rotation(int(rotation or 0)), bool(miroir)
    r, m = orientation_variante(lettre)
    if (rotation is not None and int(rotation) % 360 != r) or (miroir is not None and bool(miroir) != m):
        raise ErreurDepot(msg("refus.schemas.orientation", lettre=lettre))
    return r, m


def verifier_variante(symbole: Symbole, rotation: int, miroir: bool) -> str:
    """La variante (rotation, miroir) du symbole, s'il l'admet ; sinon `ErreurDepot` (règle
    `schema.variante` côté contrôle), comme EPLAN qui ne propose que les variantes du symbole."""
    v = variante(rotation, miroir)
    admises = symbole.admises
    if v not in admises:
        raise ErreurDepot(msg("refus.schemas.variante_non_admise", code=symbole.code, v=v,
                              miroir=msg("refus.schemas.variante_non_admise.miroir") if miroir else "",
                              liste=" ".join(admises)))
    return v


def placer(session: Session, page: Page, fonction: Fonction, x: float, y: float, symbole: str | None = None,
           rotation: int | None = 0, miroir: bool | None = False, conducteurs: int | None = None,
           variante: str | None = None, type_representation: str | None = None) -> PlacementSymbole:
    """Représente une fonction sur la page. La première représentation câblée est la principale.

    `type_representation` (`TYPES_REPRESENTATION`) : `principale` (défaut) ou `paire` (renvoi de paire, sur
    une page multipolaire) ; sur une page `vue_ensemble`, la représentation est toujours une vue d'ensemble.

    Le type de la page choisit la bibliothèque de symboles, comme EPLAN : une page `unifilaire` ne reçoit
    que des symboles unifilaires, les autres pages que des symboles multipolaires. `conducteurs` écrit le
    nombre de conducteurs sur la barre oblique d'une représentation unifilaire (à défaut : les pôles).
    L'orientation se donne par la `variante` (A à H, comme EPLAN) ou par `rotation` et `miroir` ; le
    symbole doit l'admettre."""
    rotation, miroir = _orientation(rotation or None, miroir or None, variante)
    verifier_schema(page)
    if fonction.appareil.projet_id != page.projet_id:
        raise ErreurDepot(msg("refus.schemas.placer", repere=fonction.repere))
    voulue = representation_page(page)
    candidats = symboles_page(session, fonction, page)
    if symbole is None:
        if not candidats:
            autres = symboles_pour(session, fonction)
            raise ErreurDepot(msg("refus.schemas.aucun_symbole", voulue=voulue, nom=fonction.nom, repere=fonction.repere,
                                  autres=msg("refus.schemas.aucun_symbole.autres", n=len(autres)) if autres else ""))
        sy = symbole_adapte(candidats, fonction)
    else:
        sy = next((s for s in candidats if s.code == symbole), None)
        if sy is None:
            connu = next((s for s in symboles_pour(session, fonction) if s.code == symbole), None)
            if connu is not None:
                raise ErreurDepot(msg("refus.schemas.placer.5", symbole=symbole, representation=connu.representation, type=page.type, voulue=voulue, valeur=[s.code for s in candidats]))
            raise ErreurDepot(msg("refus.schemas.placer.2", symbole=symbole, nom=fonction.nom, valeur=[s.code for s in candidats]))
    verifier_variante(sy, rotation, miroir)
    if conducteurs is not None:
        if sy.representation != "unifilaire":
            raise ErreurDepot(msg("refus.schemas.placer.3"))
        if int(conducteurs) < 1:
            raise ErreurDepot(msg("refus.schemas.placer.4"))
    type_ = type_representation_pour(page, type_representation)
    p = PlacementSymbole(page=page, fonction=fonction, symbole=sy, x=aligner(x), y=aligner(y), rotation=_rotation(rotation),
                         miroir=miroir, conducteurs=int(conducteurs) if conducteurs is not None else None,
                         type_representation=type_,
                         principal=type_ == "principale" and not any(r.principal for r in fonction.representations))
    session.add(p)
    session.flush()
    reimbriquer(session, page)
    return p


def remplacer_symbole(session: Session, placement: PlacementSymbole, code: str) -> bool:
    """Remplace le symbole d'une représentation posée (« Symbol austauschen » d'EPLAN) : la fonction, la position, le
    type de représentation et les textes restent ; seul le dessin change. Comme EPLAN, le nouveau symbole doit
    représenter la même fonction (un symbole de sa définition, de la bibliothèque du type de la page) et ne pas avoir
    plus de points de connexion que l'ancien. La variante est gardée si le nouveau symbole l'admet, sinon A ; les lignes
    de liaison accrochées à un port de même nom suivent. Renvoie `True` si la variante a dû revenir à A."""
    page = placement.page
    verifier_modifiable(page)
    ancien = placement.symbole
    if code == ancien.code:
        return False
    candidats = symboles_page(session, placement.fonction, page)
    nouveau = next((s for s in candidats if s.code == code), None)
    if nouveau is None:
        raise ErreurDepot(msg("refus.schemas.remplacer_symbole", symbole=code, nom=placement.fonction.nom,
                              valeur=[s.code for s in candidats if s.code != ancien.code]))
    if len(nouveau.ports) > len(ancien.ports):
        raise ErreurDepot(msg("refus.schemas.remplacer_symbole.ports", symbole=code, n=len(nouveau.ports),
                              ancien=ancien.code, m=len(ancien.ports)))
    v = variante_de(placement.rotation, placement.miroir)
    retour_a = v not in nouveau.admises
    with lignes_qui_suivent(page):
        placement.symbole = nouveau
        if retour_a:
            placement.rotation, placement.miroir = 0, False
        if nouveau.representation != "unifilaire":
            placement.conducteurs = None
        session.flush()
    reimbriquer(session, page)
    return retour_a


def reimbriquer(session: Session, page: Page) -> None:
    """Après une pose, un déplacement ou une suppression : l'imbrication des appareils dans les boîtes noires est
    recalculée, comme EPLAN (`depot_boites_noires.imbriquer`)."""
    from tableau.db.depot_boites_noires import imbriquer

    imbriquer(session, page.projet)


def type_representation(representation) -> str:
    """Type de représentation (`TYPES_REPRESENTATION`) : une représentation posée sur une page `vue_ensemble` est
    toujours une vue d'ensemble, comme dans EPLAN où le type de page le décide."""
    page = getattr(representation, "page", None)
    if page is not None and page.type == "vue_ensemble":
        return "vue_ensemble"
    return getattr(representation, "type_representation", None) or "principale"


def est_cablee(representation) -> bool:
    """Représentation câblée (`principale`) : elle porte connexions et potentiels ; un renvoi de paire et une vue
    d'ensemble ne sont que dessinés (EPLAN n'en tire aucune connexion)."""
    return type_representation(representation) == "principale"


def type_representation_pour(page: Page, voulu: str | None) -> str:
    """Type d'une représentation posée sur la page : `vue_ensemble` sur une page de vue d'ensemble ; ailleurs
    `principale` ou `paire`. Un renvoi de paire ne se pose que sur une page multipolaire (EPLAN : pas de
    renvoi de paire vers une représentation unifilaire)."""
    if voulu not in (None, "") and voulu not in TYPES_REPRESENTATION:
        raise ErreurDepot(msg("refus.schemas.type_representation_pour", voulu=voulu, liste=', '.join(TYPES_REPRESENTATION)))
    if page.type == "vue_ensemble":
        if voulu not in (None, "", "vue_ensemble"):
            raise ErreurDepot(msg("refus.schemas.type_representation_pour.4", nom_page=nom_page(page)))
        return "vue_ensemble"
    if voulu == "vue_ensemble":
        raise ErreurDepot(msg("refus.schemas.type_representation_pour.2", nom_page=nom_page(page), type=page.type))
    if voulu == "paire" and page.type != "multipolaire":
        raise ErreurDepot(msg("refus.schemas.type_representation_pour.3", nom_page=nom_page(page), type=page.type))
    return voulu or "principale"


def reattribuer_principal(fonction: Fonction) -> None:
    """La représentation qui porte l'article et l'image des contacts (`principal`) : la première représentation
    câblée de la fonction (symbole, puis boîte noire, dans l'ordre de pose) ; aucune si elle n'en a pas."""
    reps = fonction.representations
    garde = next((r for r in reps if r.principal and est_cablee(r)), None) or next((r for r in reps if est_cablee(r)), None)
    for r in fonction.representations:
        r.principal = r is garde


def regler_representation(session: Session, representation, type_: str) -> None:
    """Change le type d'une représentation (`principale` ↔ `paire`) ; la représentation principale de la fonction
    est réattribuée (comme EPLAN : « Darstellungsart » dans les propriétés du symbole)."""
    if not isinstance(representation, (PlacementSymbole, BoiteNoire)):
        raise ErreurDepot(msg("refus.schemas.regler_representation"))
    verifier_modifiable(representation.page)
    representation.type_representation = type_representation_pour(representation.page, type_)
    reattribuer_principal(representation.fonction)
    session.flush()


def regler_conducteurs(session: Session, placement: PlacementSymbole, conducteurs) -> None:
    """Nombre de conducteurs écrit sur la barre oblique d'une représentation unifilaire (vide : calculé)."""
    if placement.symbole.representation != "unifilaire":
        raise ErreurDepot(msg("refus.schemas.regler_conducteurs"))
    if conducteurs in (None, ""):
        placement.conducteurs = None
    else:
        try:
            n = int(conducteurs)
        except (TypeError, ValueError):
            raise ErreurDepot(msg("refus.schemas.regler_conducteurs.3")) from None
        if n < 1:
            raise ErreurDepot(msg("refus.schemas.regler_conducteurs.2"))
        placement.conducteurs = n
    session.flush()


def _rotation_liaison(rotation, lettre: str | None) -> int:
    """Un symbole de liaison n'admet que les variantes A à D (pas de miroir : il est symétrique)."""
    if lettre in (None, ""):
        return _rotation(int(rotation or 0))
    r, m = orientation_variante(lettre)
    if m:
        raise ErreurDepot(msg("refus.schemas.rotation_liaison", lettre=lettre, liste=' '.join(VARIANTES_SANS_MIROIR)))
    if rotation and int(rotation) % 360 != r:
        raise ErreurDepot(msg("refus.schemas.rotation_liaison.2", lettre=lettre))
    return r


def ajouter_liaison(session: Session, page: Page, type_: str, x: float, y: float, rotation: int = 0,
                    variante: str | None = None, cibles=None, representation: str | None = None) -> SymboleLiaison:
    """Symbole de liaison : `angle` (droite et bas, sans rotation), `t` (gauche, droite et bas) ou `double`
    (double dérivation, Doppelabzweig d'EPLAN : les quatre bras) ; variantes A à D seulement. `cibles` : ordre de
    câblage choisi au nœud (`regler_cibles`) ; `representation` : `point` ou `t` propre au nœud
    (`regler_representation_noeud`)."""
    verifier_schema(page)
    if type_ not in TYPES_LIAISON:
        raise ErreurDepot(msg("refus.schemas.ajouter_liaison", liste=', '.join(TYPES_LIAISON)))
    rep = _lire_representation(type_, representation)
    s = SymboleLiaison(page=page, type=type_, x=aligner(x), y=aligner(y), rotation=_rotation_liaison(rotation, variante))
    s.cibles = _lire_cibles(s, cibles)
    s.representation = rep
    session.add(s)
    session.flush()
    return s


def cibles_liaison(s: SymboleLiaison) -> list[str]:
    """Cibles du nœud dans l'ordre, en directions de la page (vide : ordre de lecture)."""
    return [direction(d, s.rotation) for d in (s.cibles or "").split(",") if d]


def origine_liaison(s: SymboleLiaison) -> str | None:
    """Bras d'où vient la liaison quand les cibles sont choisies (le point sans numéro d'EPLAN)."""
    cibles = cibles_liaison(s)
    reste = [d for d in directions_liaison(s) if d not in cibles]
    return reste[0] if cibles and reste else None


def _lire_cibles(s: SymboleLiaison, cibles) -> str | None:
    """`droite,bas` (ou une liste), en directions de la page : 1re puis 2e cible d'un T, la cible d'un angle ;
    stockées dans les directions du symbole sans rotation."""
    if cibles in (None, "", []):
        return None
    liste = [c.strip() for c in cibles.split(",")] if isinstance(cibles, str) else [str(c).strip() for c in cibles]
    liste = [c for c in liste if c]
    bras = directions_liaison(s)
    attendu = len(bras) - 1
    if len(liste) != attendu or len(set(liste)) != attendu or any(c not in bras for c in liste):
        raise ErreurDepot(msg("refus.schemas.cibles_liaison", type=s.type, attendu=attendu, liste=", ".join(bras),
                              ordre=msg({1: "refus.schemas.cibles_liaison.1", 2: "refus.schemas.cibles_liaison.2"}
                                        .get(attendu, "refus.schemas.cibles_liaison.3"))))
    inverse = (360 - s.rotation) % 360
    return ",".join(direction(c, inverse) for c in liste)


def regler_cibles(session: Session, s: SymboleLiaison, cibles) -> None:
    """Ordre de câblage choisi au nœud, comme les variantes du T d'EPLAN avec indication des cibles : la
    liaison va de l'origine (le bras restant) à la 1re cible, puis de la 1re à la 2e cible. Vide : ordre de
    lecture du schéma."""
    verifier_schema(s.page)
    s.cibles = _lire_cibles(s, cibles)
    session.flush()


REPRESENTATIONS_NOEUD = ("point", "t")


def _lire_representation(type_: str, representation: str | None) -> str | None:
    if representation in (None, "", "projet"):
        return None
    if representation not in REPRESENTATIONS_NOEUD:
        raise ErreurDepot(msg("refus.schemas.lire_representation", liste=', '.join(REPRESENTATIONS_NOEUD)))
    if type_ != "t":
        raise ErreurDepot(msg("refus.schemas.lire_representation.2", type_=type_))
    return representation


def regler_representation_noeud(session: Session, s: SymboleLiaison, representation: str | None) -> None:
    """Représentation propre à une dérivation en T, comme la propriété « Als Punkt darstellen » du symbole de liaison
    d'EPLAN : `point`, `t`, ou vide (`projet`) pour suivre le réglage du projet (`liaisons.noeuds` du standard)."""
    verifier_schema(s.page)
    s.representation = _lire_representation(s.type, representation)
    session.flush()


def representation_noeud(s: SymboleLiaison, defaut: str) -> str:
    """Représentation effective d'un symbole de liaison : la sienne, sinon `defaut` (le réglage du projet) ; une double
    dérivation est toujours un point."""
    if s.type == "double":
        return "point"
    return s.representation or defaut


def ajouter_interruption(session: Session, page: Page, cle: str, x: float, y: float, direction_: str = "gauche",
                         source_etoile: bool = False, tous_renvois: bool = False) -> Interruption:
    """Pose une interruption ; `source_etoile` et `tous_renvois` : voir `partenaires_interruption`."""
    verifier_schema(page)
    if not cle.strip():
        raise ErreurDepot(msg("refus.schemas.ajouter_interruption"))
    if direction_ not in ("haut", "bas", "gauche", "droite"):
        raise ErreurDepot(msg("refus.schemas.ajouter_interruption.2"))
    i = Interruption(page=page, cle=cle.strip(), x=aligner(x), y=aligner(y), direction=direction_,
                     source_etoile=bool(source_etoile), tous_renvois=bool(tous_renvois))
    session.add(i)
    session.flush()
    return i


def _sur_une_liaison(session: Session, page: Page, x: float, y: float) -> None:
    verifier_schema(page)
    if segment_sous(segments_page(session, page), x, y) is None:
        raise ErreurDepot(msg("refus.schemas.sur_une_liaison"))


def _sur_une_liaison_auto(page: Page, x: float, y: float, sauf: PointCoupure | None = None) -> None:
    """Un point de coupure se pose sur une liaison de l'autoconnecting (pas sur une ligne dessinée), entre ses deux
    bouts, comme la commande « Verbindung unterbrechen » d'EPLAN qui se clique sur la ligne d'autoconnecting."""
    verifier_schema(page)
    autres = [(c.x, c.y) for c in page.coupures if c is not sauf]
    s = segment_sous(relier(points_graphiques(page), autres), x, y)
    if s is None or not coupe(s, [(x, y)]):
        raise ErreurDepot(msg("refus.schemas.couper_liaison"))


def couper_liaison(session: Session, page: Page, x: float, y: float) -> PointCoupure:
    """Pose un point de coupure (« Verbindung unterbrechen » d'EPLAN) sur une liaison de l'autoconnecting : la liaison
    disparaît et l'autoconnecting ne relie plus ces deux points. Sans dessin à l'impression."""
    x, y = aligner(x), aligner(y)
    _sur_une_liaison_auto(page, x, y)
    c = PointCoupure(page=page, x=x, y=y)
    session.add(c)
    session.flush()
    return c


def controler_coupures(page: Page) -> list[Constat]:
    """`liaison.coupure_orpheline` : point de coupure qui ne se trouve plus sur aucune liaison de l'autoconnecting
    (symbole déplacé ou supprimé après la pose) ; il ne coupe plus rien, mais couperait la prochaine liaison tirée là.
    Rien n'est supprimé : on le déplace ou on l'efface à la main. Liaisons calculées sans les coupures : deux points
    de coupure sur la même liaison ne sont pas orphelins."""
    if not page.coupures:
        return []
    segments = relier(points_graphiques(page))
    c = []
    for p in sorted(page.coupures, key=lambda p: (p.y, p.x)):
        if not any(coupe(s, [(p.x, p.y)]) for s in segments):
            c.append(avertissement("liaison.coupure_orpheline",
                                   msg("liaison.coupure_orpheline", page=nom_page(page), x=f"{p.x:g}", y=f"{p.y:g}"),
                                   nom_page(page)))
    return c


def _verifier_potentiel(projet: Projet, nature: str | None, role: str | None, couleur: str | None, section) -> None:
    moteur = moteur_projet(projet)
    if nature is not None and nature not in ("AC", "DC"):
        raise ErreurDepot(msg("refus.schemas.verifier_potentiel"))
    if role is not None and nature is not None and moteur.conducteurs.regle(nature, role) is None:
        raise ErreurDepot(msg("refus.schemas.verifier_potentiel.2", role=role, nature=nature))
    if couleur is not None and couleur not in moteur.conducteurs.couleurs:
        raise ErreurDepot(msg("refus.schemas.verifier_potentiel.3", couleur=couleur))
    if section is not None and section <= 0:
        raise ErreurDepot(msg("refus.schemas.verifier_potentiel.4"))


def definir_potentiel(session: Session, page: Page, x: float, y: float, nom: str | None = None, nature: str | None = None,
                      role: str | None = None, tension: str | None = None, couleur: str | None = None,
                      section: float | None = None) -> DefinitionPotentiel:
    _verifier_potentiel(page.projet, nature, role, couleur, section)
    if not any((nom, nature, role, tension, couleur, section)):
        raise ErreurDepot(msg("refus.schemas.definir_potentiel"))
    x, y = aligner(x), aligner(y)
    _sur_une_liaison(session, page, x, y)
    d = DefinitionPotentiel(page=page, x=x, y=y, nom=nom, nature=nature, role=role, tension=tension, couleur=couleur, section=section)
    session.add(d)
    session.flush()
    return d


PAIRE = re.compile(r"[A-Za-z0-9]+(\.[A-Za-z0-9]+)?")
"""Indice de paire (Paarindex d'EPLAN) : `1`, `1.1` ; seule la partie avant le point compte."""


def definir_liaison(session: Session, page: Page, x: float, y: float, numero: str | None = None, couleur: str | None = None,
                    section: float | None = None, type_conducteur: str | None = None, paire: str | None = None,
                    externe: bool = False, section_alternative: str | None = None, inverse: bool = False,
                    garder_fil: bool = False) -> DefinitionLiaison:
    """Point de définition de liaison : numéro, couleur, section, type de conducteur, indice de paire (Paarindex
    d'EPLAN : les connexions de même indice d'un câble prennent les conducteurs d'une même paire) et type de
    représentation « externe » de la connexion (`externe`, comme EPLAN : hors de la liste de liaisons, du navigateur
    des connexions et des contrôles de câble, toujours dans le bornier). `section_alternative` : section ou diamètre
    alternatif de la connexion (`14 AWG`, « Alternativer Querschnitt / Durchmesser » d'EPLAN), normalisé."""
    from tableau.db.depot_cables import texte_section_alternative

    moteur = moteur_projet(page.projet)
    section_alternative = texte_section_alternative(section_alternative)
    if couleur is not None and couleur not in moteur.conducteurs.couleurs:
        raise ErreurDepot(msg("refus.schemas.definir_liaison", couleur=couleur))
    if paire is not None and not PAIRE.fullmatch(paire):
        raise ErreurDepot(msg("refus.schemas.definir_liaison.2", paire=paire))
    if not any((numero, couleur, section, type_conducteur, paire, externe, section_alternative, inverse, garder_fil)):
        raise ErreurDepot(msg("refus.schemas.definir_liaison.3"))
    x, y = aligner(x), aligner(y)
    _sur_une_liaison(session, page, x, y)
    d = DefinitionLiaison(page=page, x=x, y=y, numero=numero, couleur=couleur, section=section, type_conducteur=type_conducteur,
                          paire=paire, externe=bool(externe), section_alternative=section_alternative, inverse=bool(inverse),
                          garder_fil=bool(garder_fil))
    session.add(d)
    session.flush()
    return d


ACCROCHE_LIGNE = 2.0
"""Distance (mm) à laquelle un bout de ligne de liaison s'accroche au point de connexion le plus proche."""


def _bout_ligne(page: Page, x: float, y: float) -> tuple[float, float]:
    """Bout d'une ligne de liaison : sur le point de connexion le plus proche (à `ACCROCHE_LIGNE` près), comme
    l'accrochage d'EPLAN ; à défaut, sur la grille."""
    proches = [(math.hypot(p.x - x, p.y - y), p) for p in points_graphiques(page)]
    proches = [(d, p) for d, p in proches if d <= ACCROCHE_LIGNE]
    if proches:
        p = min(proches, key=lambda dp: dp[0])[1]
        return round(p.x, 4), round(p.y, 4)
    return aligner(x), aligner(y)


def _coudes(points) -> list[list[float]] | None:
    """Coudes d'une ligne de liaison (`[[x, y], …]`), alignés sur la grille ; deux coudes confondus n'en font qu'un."""
    lus: list[list[float]] = []
    for p in _points_polyligne(points):
        if not lus or lus[-1] != p:
            lus.append(p)
    return lus or None


def _verifier_ligne(a: tuple[float, float], b: tuple[float, float], coudes: list[list[float]] | None) -> list[list[float]] | None:
    """Coudes sans sommet répété au bout ; une ligne réduite à un point est refusée."""
    coudes = [c for c in (coudes or [])]
    while coudes and tuple(coudes[0]) == tuple(a):
        coudes.pop(0)
    while coudes and tuple(coudes[-1]) == tuple(b):
        coudes.pop()
    if a == b and not coudes:
        raise ErreurDepot(msg("refus.schemas.verifier_ligne"))
    return coudes or None


def dessiner_liaison(session: Session, page: Page, x1: float, y1: float, x2: float, y2: float, points=None) -> LigneLiaison:
    """Ligne de liaison dessinée à la main entre deux points de connexion, alignés ou non (« Verbindung
    zeichnen » d'EPLAN, en plus de l'autoconnecting), droite ou **coudée** : `points`, les coudes entre le premier
    et le second bout (`[[x, y], …]`). Chaque bout s'accroche au point de connexion le plus proche ; un bout posé
    sur aucun point est signalé (`schema.ligne_liaison`)."""
    verifier_schema(page)
    (x1, y1), (x2, y2) = _bout_ligne(page, x1, y1), _bout_ligne(page, x2, y2)
    coudes = _verifier_ligne((x1, y1), (x2, y2), _coudes(points))
    ligne = LigneLiaison(page=page, x1=x1, y1=y1, x2=x2, y2=y2, points=coudes)
    session.add(ligne)
    session.flush()
    return ligne


INCHANGE = object()


def deplacer_ligne_liaison(session: Session, ligne: LigneLiaison, x1: float | None = None, y1: float | None = None,
                           x2: float | None = None, y2: float | None = None, points=INCHANGE) -> None:
    """Déplace un bout (ou les deux) d'une ligne de liaison ; il s'accroche au point de connexion le plus proche.
    `points` : nouveaux coudes (`[]` : ligne droite) ; absent, les coudes restent."""
    verifier_schema(ligne.page)
    a = _bout_ligne(ligne.page, ligne.x1 if x1 is None else x1, ligne.y1 if y1 is None else y1) if x1 is not None or y1 is not None \
        else (ligne.x1, ligne.y1)
    b = _bout_ligne(ligne.page, ligne.x2 if x2 is None else x2, ligne.y2 if y2 is None else y2) if x2 is not None or y2 is not None \
        else (ligne.x2, ligne.y2)
    coudes = ligne.points if points is INCHANGE else _coudes(points)
    ligne.points = _verifier_ligne(a, b, coudes)
    (ligne.x1, ligne.y1), (ligne.x2, ligne.y2) = a, b
    session.flush()


def _bouts_accroches(page: Page) -> list[tuple[LigneLiaison, int, Hashable, float, float]]:
    """Bouts des lignes de liaison posés sur un point de connexion : (ligne, bout 1 ou 2, point, x, y)."""
    if page is None or not page.lignes_liaison:
        return []
    points = points_graphiques(page)
    accroches = []
    for li in page.lignes_liaison:
        s = li.sommets
        for bout, (x, y), vers in ((1, s[0], s[1]), (2, s[-1], s[-2])):
            p = point_sous(points, x, y, vers)
            if p is not None:
                accroches.append((li, bout, p.id, x, y))
    return accroches


def _suivre(page: Page, accroches) -> None:
    """Les bouts accrochés suivent leur point déplacé (comme les liaisons d'EPLAN suivent le symbole déplacé) ; le
    coude voisin garde l'équerre du tronçon. Un bout qui retomberait sur l'autre bout d'une ligne droite reste."""
    if not accroches:
        return
    nouveaux = {p.id: p for p in points_graphiques(page)}
    for li, bout, pid, x, y in accroches:
        q = nouveaux.get(pid)
        if q is None or (abs(q.x - x) < 1e-6 and abs(q.y - y) < 1e-6):
            continue
        nx, ny = round(q.x, 4), round(q.y, 4)
        coudes = [list(c) for c in (li.points or [])]
        if coudes:
            c = coudes[0] if bout == 1 else coudes[-1]
            if abs(c[1] - y) < 1e-6 and abs(c[0] - x) >= 1e-6:  # tronçon horizontal : il le reste
                c[1] = ny
            elif abs(c[0] - x) < 1e-6 and abs(c[1] - y) >= 1e-6:  # tronçon vertical : il le reste
                c[0] = nx
        autre = (li.x2, li.y2) if bout == 1 else (li.x1, li.y1)
        if not coudes and (nx, ny) == autre:
            continue
        if bout == 1:
            li.x1, li.y1 = nx, ny
        else:
            li.x2, li.y2 = nx, ny
        try:
            li.points = _verifier_ligne((li.x1, li.y1), (li.x2, li.y2), coudes)
        except ErreurDepot:
            li.points = coudes or None


class lignes_qui_suivent:
    """Contexte d'une modification de la page qui peut bouger des points de connexion (déplacement, rotation,
    taille d'une boîte noire, point d'appareil) : les lignes de liaison dessinées dont un bout y est accroché
    suivent."""

    def __init__(self, page: Page | None) -> None:
        self.page = page

    def __enter__(self):
        self.accroches = _bouts_accroches(self.page)
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if exc_type is None and self.accroches:
            _suivre(self.page, self.accroches)
            from sqlalchemy.orm import object_session

            if (s := object_session(self.page)) is not None:
                s.flush()


TAILLE_DEFAUT_OBJET = (50.0, 30.0)
"""Boîte par défaut d'un cadre, d'un rectangle ou d'une ellipse posé sans taille (mm)."""


def _points_polyligne(points) -> list[list[float]]:
    lus = []
    for p in points or []:
        try:
            px, py = p
            lus.append([aligner(float(px)), aligner(float(py))])
        except (TypeError, ValueError) as exc:
            raise ErreurDepot(msg("refus.schemas.points_polyligne", p=p)) from exc
    return lus


def lire_ilots(type_: str, ferme: bool, ilots) -> list[list[list[float]]] | None:
    """Îlots d'une polyligne fermée : contours intérieurs lus (trois sommets distincts au moins chacun), ou refus.
    Le remplissage est en pair-impair : un îlot est un trou dans la surface, un îlot dans un îlot est rempli."""
    if not ilots:
        return None
    if type_ != "polyligne" or not ferme:
        raise ErreurDepot(msg("refus.schemas.ilots_polyligne", type_=type_))
    lus = []
    for contour in ilots:
        sommets = _points_polyligne(contour)
        if len(sommets) > 1 and sommets[0] == sommets[-1]:
            sommets.pop()
        if len({tuple(p) for p in sommets}) < 3:
            raise ErreurDepot(msg("refus.schemas.ilots_sommets", n=len(sommets)))
        lus.append(sommets)
    return lus


TYPES_TEXTE = ("texte", "note", "cadre")
"""Objets graphiques qui portent un texte libre (multilingue)."""

TYPES_FORMAT_TEXTE = ("texte", "note", "special")
"""Objets graphiques écrits comme un texte : hauteur, angle et alignement."""

RE_SOURCE_SPECIALE = re.compile(r"(organisation|projet|page|structure|revision|visa)(\.[^\s{}]+)+")
"""Source d'un texte spécial : celles des champs du cartouche (`rendu.valeurs_cartouche`)."""


def lire_source_speciale(valeur) -> str:
    """Source d'un texte spécial (« Sondertext » d'EPLAN) : `page.numero`, `page.page_x_sur_n`, `projet.titre`,
    `projet.<propriété>`, `structure.+`, `revision.indice`… ; refus d'une source mal formée."""
    v = str(valeur or "").strip()
    if len(v) > 80 or not RE_SOURCE_SPECIALE.fullmatch(v):
        raise ErreurDepot(msg("refus.schemas.texte_special", valeur=v))
    return v


def lire_structure_cadre(session: Session, projet: Projet, texte: str | None) -> str:
    """Structure d'un cadre de structure (« Strukturkasten » d'EPLAN) : un ou plusieurs aspects d'appareil
    (`=A2+S02`, pas de `&`), repères créés au besoin ; rend le texte normalisé (aspects dans l'ordre d'écriture)."""
    valeurs = lire_structure(texte)
    if not valeurs:
        raise ErreurDepot(msg("refus.schemas.cadre_structure"))
    for aspect in valeurs:
        if aspect not in ASPECTS_APPAREIL:
            raise ErreurDepot(msg("refus.projets.appliquer_structure", aspect=aspect, liste=" ".join(ASPECTS_APPAREIL)))
    for aspect, code in valeurs.items():
        repere_structure(session, projet, aspect, code)
    return "".join(f"{a}{valeurs[a]}" for a in ASPECTS if a in valeurs)


def lire_textes(textes) -> dict[str, str]:
    """Texte multilingue saisi : `{langue: texte}`, langues et textes non vides, espaces de bord retirés."""
    if textes is None:
        return {}
    if not isinstance(textes, dict):
        raise ErreurDepot(msg("refus.schemas.lire_textes"))
    return {str(k).strip(): str(v).strip() for k, v in textes.items() if str(k).strip() and v is not None and str(v).strip()}


def modifier_texte(session: Session, objet: ObjetGraphique, contenu: str | None = None,
                   textes: dict[str, str] | None = None) -> ObjetGraphique:
    """Change le texte d'un texte libre : `contenu` (langue du projet ; sa traduction dans cette langue suit)
    et/ou `textes` (langues données remplacées, une langue vide retirée)."""
    verifier_modifiable(objet.page)
    langue = objet.page.projet.langue
    if objet.type == "structure":  # cadre de structure : sa structure, pas un texte
        if textes:
            raise ErreurDepot(msg("refus.schemas.modifier_texte", type=objet.type))
        if contenu is not None:
            objet.contenu = lire_structure_cadre(session, objet.page.projet, contenu)
        session.flush()
        return objet
    if objet.type == "special":  # texte spécial : sa source, pas un texte
        if textes:
            raise ErreurDepot(msg("refus.schemas.modifier_texte", type=objet.type))
        if contenu is not None:
            objet.contenu = lire_source_speciale(contenu)
        session.flush()
        return objet
    if objet.type == "rapport":  # rapport intégré : son formulaire, pas un texte (il se recalcule)
        if textes:
            raise ErreurDepot(msg("refus.schemas.modifier_texte", type=objet.type))
        if contenu is not None:
            from tableau.db.depot_rapports import regler_rapport_integre

            regler_rapport_integre(session, objet, contenu)
        return objet
    if objet.type not in TYPES_TEXTE and (contenu or textes):
        raise ErreurDepot(msg("refus.schemas.modifier_texte", type=objet.type))
    multilingue = dict(objet.textes or {})
    if textes is not None:
        if not isinstance(textes, dict):
            raise ErreurDepot(msg("refus.schemas.modifier_texte.2"))
        for k, v in textes.items():
            if v is None or not str(v).strip():
                multilingue.pop(str(k), None)
            else:
                multilingue[str(k).strip()] = str(v).strip()
        if langue in multilingue and contenu is None:
            contenu = multilingue[langue]
    if contenu is not None:
        if objet.type in ("texte", "note") and not contenu.strip():
            raise ErreurDepot(msg("refus.schemas.modifier_texte.3", type=objet.type))
        objet.contenu = contenu
        if multilingue:
            multilingue[langue] = contenu
    objet.textes = multilingue or None
    session.flush()
    return objet


LONGUEUR_LIEN = 500


def lire_lien(valeur) -> str | None:
    """Hyperlien saisi (« Hyperlink » d'EPLAN : le champ « Dokument ») : un site (`https://…`, `http://…`, `www.…`
    complété en `https://`), une adresse de courriel (`mailto:…`, ou `nom@domaine` complété) ou un document (chemin
    d'un fichier, relatif au PDF ou absolu, ou `file:…`). Vide : pas de lien. Un schéma qui exécute du code
    (`javascript:`, `data:`…) est refusé."""
    if valeur is None:
        return None
    v = str(valeur).strip()
    if not v:
        return None
    if len(v) > LONGUEUR_LIEN:
        raise ErreurDepot(msg("refus.schemas.lire_lien", valeur=LONGUEUR_LIEN))
    if any(c in v for c in "\n\r\t\0"):
        raise ErreurDepot(msg("refus.schemas.lire_lien.2"))
    bas = v.lower()
    if bas.startswith("www."):
        return "https://" + v
    schema = re.match(r"^([a-z][a-z0-9+.-]*):", bas)
    if schema and len(schema.group(1)) > 1:  # `C:\…` : lettre de lecteur, un document
        if schema.group(1) not in SCHEMAS_LIEN:
            raise ErreurDepot(msg("refus.schemas.lire_lien.3", group=schema.group(1), liste=', '.join(SCHEMAS_LIEN)))
        return v
    if re.fullmatch(r"[^@\s/]+@[^@\s/]+\.[^@\s/]+", v):
        return "mailto:" + v
    return v


SCHEMAS_LIEN = ("http", "https", "mailto", "file", "ftp")
"""Schémas d'hyperlien admis ; sans schéma, le lien est le chemin d'un document."""


def regler_lien(session: Session, objet: ObjetGraphique, lien) -> ObjetGraphique:
    """Pose, change ou retire (vide) l'hyperlien d'un texte, d'une note ou d'un cadre."""
    verifier_modifiable(objet.page)
    valeur = lire_lien(lien)
    if valeur and objet.type not in TYPES_TEXTE:
        raise ErreurDepot(msg("refus.schemas.regler_lien", type=objet.type))
    objet.lien = valeur
    session.flush()
    return objet


TYPES_REMPLIS = ("rectangle", "cercle", "ellipse", "polyligne")
"""Formes fermées dont la surface peut être remplie (une polyligne seulement fermée), comme EPLAN."""


def verifier_format(type_: str, ferme: bool, taille_texte, angle, rempli) -> tuple[float | None, float | None, bool]:
    """Hauteur et angle d'un texte ou d'une note, surface remplie d'une forme fermée : valeurs lues, ou refus si l'objet
    ne les porte pas. L'angle est ramené dans [0, 360[ ; 0 : vide (horizontal)."""
    if taille_texte in ("", None):
        taille_texte = None
    else:
        try:
            taille_texte = float(str(taille_texte).replace(",", "."))
        except ValueError:
            raise ErreurDepot(msg("refus.schemas.verifier_format", valeur=taille_texte)) from None
        if not taille_texte > 0:
            raise ErreurDepot(msg("refus.schemas.verifier_format", valeur=taille_texte))
    if angle in ("", None):
        angle = None
    else:
        try:
            angle = round(float(str(angle).replace(",", ".")) % 360, 4)
        except ValueError:
            raise ErreurDepot(msg("refus.schemas.verifier_format.2", valeur=angle)) from None
        angle = angle or None
    if (taille_texte is not None or angle is not None) and type_ not in TYPES_FORMAT_TEXTE:
        raise ErreurDepot(msg("refus.schemas.verifier_format.3", type_=type_))
    rempli = bool(rempli)
    if rempli and not (type_ in TYPES_REMPLIS and (type_ != "polyligne" or ferme)):
        raise ErreurDepot(msg("refus.schemas.verifier_format.4", type_=type_))
    return taille_texte, angle, rempli


ALIGNEMENTS = ("gauche", "centre", "droite")
"""Alignement d'un texte ou d'une note sur son point d'ancrage, comme l'alignement horizontal des textes d'EPLAN
(gauche : le texte commence au point ; centre ; droite : il y finit)."""


def verifier_alignement(type_: str, alignement) -> str | None:
    """Alignement lu (`centre`, `droite`) ; gauche ou vide : `None` (le défaut) ; refus d'une valeur inconnue ou d'un
    objet qui n'est pas un texte ni une note."""
    if alignement in ("", None, "gauche"):
        return None
    if alignement not in ALIGNEMENTS:
        raise ErreurDepot(msg("refus.schemas.verifier_format.5", valeur=alignement))
    if type_ not in TYPES_FORMAT_TEXTE:
        raise ErreurDepot(msg("refus.schemas.verifier_format.6", type_=type_))
    return alignement


INCHANGE_FORMAT: Any = object()


def regler_format(session: Session, objet: ObjetGraphique, taille_texte: Any = None, angle: Any = None,
                  rempli: bool | None = None, inchange: Any = None, alignement: Any = None) -> ObjetGraphique:
    """Change la hauteur, l'angle, l'alignement d'un texte ou d'une note, ou le remplissage d'une forme fermée ;
    `inchange` : la valeur qui laisse un réglage tel quel (les autres, vides, l'effacent ; l'alignement vide : à
    gauche)."""
    verifier_modifiable(objet.page)
    t = objet.taille_texte if taille_texte is inchange else taille_texte
    a = objet.angle if angle is inchange else angle
    r = objet.rempli if rempli is inchange or rempli is None else rempli
    objet.taille_texte, objet.angle, objet.rempli = verifier_format(objet.type, objet.ferme, t, a, r)
    objet.alignement = verifier_alignement(objet.type, objet.alignement if alignement is inchange else alignement)
    session.flush()
    return objet


def lire_fleches(type_: str, ferme: bool, fleches: str | None) -> str | None:
    """Flèches d'une ligne ou d'une polyligne ouverte (`FLECHES` ; vide ou `aucune` : aucune), refusées ailleurs."""
    if fleches in (None, "", "aucune"):
        return None
    if fleches not in FLECHES:
        raise ErreurDepot(msg("refus.schemas.fleches", liste=", ".join(FLECHES)))
    if type_ not in ("ligne", "polyligne") or ferme:
        raise ErreurDepot(msg("refus.schemas.fleches.type", type_=type_))
    return fleches


def regler_fleches(session: Session, objet: ObjetGraphique, fleches: str | None) -> ObjetGraphique:
    """Change les flèches d'une ligne ou d'une polyligne ouverte (vide : aucune)."""
    verifier_modifiable(objet.page)
    objet.fleches = lire_fleches(objet.type, objet.ferme, fleches)
    session.flush()
    return objet


def ajouter_objet(session: Session, page: Page, type_: str, x: float, y: float, contenu: str | None = None,
                  largeur: float | None = None, hauteur: float | None = None, x2: float | None = None,
                  y2: float | None = None, points=None, epaisseur: float | None = None, style: str | None = None,
                  ferme: bool = False, boite: BoiteNoire | None = None, textes: dict[str, str] | None = None,
                  lien: str | None = None, taille_texte: float | None = None, angle: float | None = None,
                  rempli: bool = False, alignement: str | None = None, ilots=None,
                  fleches: str | None = None, filtre: str | None = None) -> ObjetGraphique:
    """Dessin libre : texte, note, cadre, ligne, rectangle, cercle, ellipse, polyligne.

    Type `rapport` : **rapport intégré** (« eingebettete Auswertung » d'EPLAN) — `contenu` le code d'un formulaire de
    rapport du standard, `filtre` le filtre de structure des données (`+S01`), `largeur` et `hauteur` le cadre
    (180 × 60 mm par défaut) ; son contenu est calculé tout de suite (`depot_rapports.actualiser_integre`).

    `fleches` : flèche au début, à la fin ou aux deux bouts d'une ligne ou d'une polyligne ouverte (`lire_fleches`).

    `ilots` : contours intérieurs d'une polyligne fermée (`[[[x, y], …], …]`, trois sommets au moins chacun), surface
    trouée remplie en pair-impair (`lire_ilots`).

    `taille_texte` (mm) et `angle` (degrés, sens trigonométrique) d'un texte ou d'une note, `rempli` d'une forme
    fermée : comme la hauteur, l'angle et « Fläche füllen » des éléments graphiques d'EPLAN (`verifier_format`) ;
    `alignement` d'un texte ou d'une note sur son point d'ancrage (`gauche`, `centre`, `droite`, `ALIGNEMENTS`).

    `lien` : hyperlien d'un texte, d'une note ou d'un cadre (site, courriel ou document, `lire_lien`), comme
    l'hyperlien d'EPLAN.

    `textes` : texte multilingue (`{"fr": …, "de": …}`) d'un texte, d'une note ou d'un cadre, à côté du texte
    saisi `contenu` (langue du projet) ; sans `contenu`, celui de la langue du projet, sinon le premier.

    Comme dans EPLAN, le graphique se pose sur **toute** page (une page de type `graphique` n'en est que
    le cas pur) ; seule une page de rapport, qui est générée, le refuse. Avec `boite` : texte ou graphique
    libre de la boîte noire (sur sa page) ; il la suit quand elle bouge et disparaît avec elle."""
    verifier_modifiable(page)
    if boite is not None and boite.page_id != page.id:
        raise ErreurDepot(msg("refus.schemas.ajouter_objet"))
    if type_ not in TYPES_OBJET_GRAPHIQUE:
        raise ErreurDepot(msg("refus.schemas.ajouter_objet.2", liste=', '.join(TYPES_OBJET_GRAPHIQUE)))
    if style is not None and style not in STYLES_TRAIT:
        raise ErreurDepot(msg("refus.schemas.ajouter_objet.3", liste=', '.join(STYLES_TRAIT)))
    if epaisseur is not None and epaisseur <= 0:
        raise ErreurDepot(msg("refus.schemas.ajouter_objet.4"))
    textes = lire_textes(textes)
    if textes and type_ not in TYPES_TEXTE:
        raise ErreurDepot(msg("refus.schemas.ajouter_objet.5", type_=type_))
    if textes and not contenu:
        contenu = dans_les_langues(textes, page.projet.langue)
    lien = lire_lien(lien)
    if lien and type_ not in TYPES_TEXTE:
        raise ErreurDepot(msg("refus.schemas.ajouter_objet.6", type_=type_))
    if lien and type_ in ("texte", "note") and not (contenu or "").strip():
        contenu = lien  # EPLAN : sans texte saisi, l'hyperlien s'affiche lui-même
    x, y = aligner(x), aligner(y)
    if type_ in ("texte", "note") and not (contenu or "").strip():
        raise ErreurDepot(msg("refus.schemas.ajouter_objet.7", type_=type_))
    if type_ == "structure":
        contenu = lire_structure_cadre(session, page.projet, contenu)
    if type_ == "special":  # texte spécial : la source d'une propriété, écrite à jour au rendu
        contenu = lire_source_speciale(contenu)
    if type_ == "rapport":  # rapport intégré : un formulaire du standard et un filtre de structure
        from tableau.db.depot_rapports import TAILLE_RAPPORT_INTEGRE, lire_rapport_integre

        contenu, filtre = lire_rapport_integre(page.projet, contenu, filtre)
        largeur = largeur if largeur is not None else TAILLE_RAPPORT_INTEGRE[0]
        hauteur = hauteur if hauteur is not None else TAILLE_RAPPORT_INTEGRE[1]
        if largeur <= 0 or hauteur <= 0:
            raise ErreurDepot(msg("refus.schemas.ajouter_objet.11", type_=type_))
    elif filtre:
        raise ErreurDepot(msg("refus.rapports.integre.type", type=type_))
    if type_ == "ligne":
        if x2 is None or y2 is None:
            raise ErreurDepot(msg("refus.schemas.ajouter_objet.9"))
        x2, y2 = aligner(x2), aligner(y2)
        if (x2, y2) == (x, y):
            raise ErreurDepot(msg("refus.schemas.ajouter_objet.10"))
    else:
        x2 = y2 = None
    sommets = _points_polyligne(points) if type_ == "polyligne" else []
    if type_ == "polyligne" and not sommets:
        raise ErreurDepot(msg("refus.schemas.ajouter_objet.8"))
    if type_ in ("cadre", "structure", "rectangle", "cercle", "ellipse"):
        largeur = largeur if largeur is not None else TAILLE_DEFAUT_OBJET[0]
        hauteur = largeur if type_ == "cercle" else (hauteur if hauteur is not None else TAILLE_DEFAUT_OBJET[1])
        if largeur <= 0 or hauteur <= 0:
            raise ErreurDepot(msg("refus.schemas.ajouter_objet.11", type_=type_))
    ferme = bool(ferme) and type_ == "polyligne"
    taille_texte, angle, rempli = verifier_format(type_, ferme, taille_texte, angle, rempli)
    alignement = verifier_alignement(type_, alignement)
    ilots = lire_ilots(type_, ferme, ilots)
    fleches = lire_fleches(type_, ferme, fleches)
    o = ObjetGraphique(page=page, type=type_, x=x, y=y, contenu=contenu, textes=textes or None, largeur=largeur, hauteur=hauteur, x2=x2, y2=y2,
                       points=sommets or None, epaisseur=epaisseur, style=style, ferme=ferme,
                       boite=boite, lien=lien, taille_texte=taille_texte, angle=angle, rempli=rempli,
                       alignement=alignement, ilots=ilots, fleches=fleches, filtre=filtre)
    session.add(o)
    session.flush()
    if type_ == "rapport":
        from tableau.db.depot_rapports import actualiser_integre

        actualiser_integre(session, o)
    return o


def deplacer(session: Session, objet, x: float, y: float) -> None:
    """Déplace un objet de la page ; un point de définition reste sur une liaison, comme à la création ;
    un point de connexion d'appareil va sur le bord le plus proche de sa boîte noire. Les lignes de liaison
    dessinées accrochées aux points de connexion de l'objet suivent."""
    if isinstance(objet, ObjetTopologie):  # réseau de topologie : les chemins accrochés suivent
        from tableau.db.depot_topologie import deplacer as deplacer_topologie

        deplacer_topologie(session, objet, x, y)
        return
    if isinstance(objet, (LigneLiaison, AccessoireImplantation, ObjetImplantation, PlacementImplantation, ObjetGraphique,
                          DefinitionPotentiel, DefinitionLiaison, PointCoupure, BordMacro, PointAppareil)):
        _deplacer(session, objet, x, y)  # un point d'appareil fait suivre ses lignes lui-même
        return
    with lignes_qui_suivent(objet.page):
        _deplacer(session, objet, x, y)


def _deplacer(session: Session, objet, x: float, y: float) -> None:
    if isinstance(objet, PointAppareil):
        from tableau.db.depot_boites_noires import deplacer_point_appareil

        deplacer_point_appareil(session, objet, x=x, y=y)
        return
    if isinstance(objet, (AccessoireImplantation, ObjetImplantation, PlacementImplantation)):
        from tableau.db.depot_implantation import deplacer as deplacer_implantation

        deplacer_implantation(session, objet, x, y)
        return
    if isinstance(objet, (DefinitionCable, Blindage)):
        from tableau.db.depot_cables import translater_trait

        translater_trait(session, objet, x, y)
        return
    if isinstance(objet, LigneLiaison):  # les deux bouts et les coudes suivent ; les bouts s'accrochent aux points
        dx, dy = aligner(x) - objet.x1, aligner(y) - objet.y1
        deplacer_ligne_liaison(session, objet, objet.x1 + dx, objet.y1 + dy, objet.x2 + dx, objet.y2 + dy,
                               [[px + dx, py + dy] for px, py in (objet.points or [])])
        return
    x, y = aligner(x), aligner(y)
    if isinstance(objet, (DefinitionPotentiel, DefinitionLiaison)):
        _sur_une_liaison(session, objet.page, x, y)
    if isinstance(objet, PointCoupure):
        _sur_une_liaison_auto(objet.page, x, y, sauf=objet)
    if isinstance(objet, ObjetGraphique):  # dessin libre : le second point et les sommets suivent
        _translater_objet(objet, x - objet.x, y - objet.y)
    if isinstance(objet, BoiteNoire):  # ses textes et graphiques libres la suivent, les symboles et les boîtes posés dedans
        from tableau.db.depot_boites_noires import boites_de_boite, symboles_de_boite

        dx, dy = x - objet.x, y - objet.y
        for o in objet.objets:
            _translater_objet(o, dx, dy)
        for p in symboles_de_boite(objet):
            p.x, p.y = round(p.x + dx, 4), round(p.y + dy, 4)
        for b in boites_de_boite(objet):
            for o in b.objets:
                _translater_objet(o, dx, dy)
            b.x, b.y = round(b.x + dx, 4), round(b.y + dy, 4)
    if isinstance(objet, BordMacro):  # le point d'insertion suit le bord
        objet.insertion_x = round(objet.insertion_x + x - objet.x, 4)
        objet.insertion_y = round(objet.insertion_y + y - objet.y, 4)
    if not isinstance(objet, ObjetGraphique):
        objet.x, objet.y = x, y
    session.flush()
    if isinstance(objet, (PlacementSymbole, BoiteNoire)):
        reimbriquer(session, objet.page)


def _translater_objet(o: ObjetGraphique, dx: float, dy: float) -> None:
    o.x, o.y = round(o.x + dx, 4), round(o.y + dy, 4)
    if o.x2 is not None:
        o.x2, o.y2 = round(o.x2 + dx, 4), round((o.y2 or 0) + dy, 4)
    if o.points:
        o.points = [[round(px + dx, 4), round(py + dy, 4)] for px, py in o.points]
    if o.ilots:
        o.ilots = [[[round(px + dx, 4), round(py + dy, 4)] for px, py in c] for c in o.ilots]


def tourner(session: Session, objet, rotation: int | None = None, miroir: bool | None = None,
            variante: str | None = None) -> None:
    """Change l'orientation : `variante` (A à H, comme EPLAN) ou `rotation` et `miroir`. Les lignes de liaison
    accrochées aux ports d'un symbole tourné suivent."""
    if isinstance(objet, PlacementSymbole):
        with lignes_qui_suivent(objet.page):
            _tourner(session, objet, rotation, miroir, variante)
        return
    _tourner(session, objet, rotation, miroir, variante)


def _tourner(session: Session, objet, rotation: int | None = None, miroir: bool | None = None,
             variante: str | None = None) -> None:
    if isinstance(objet, PlacementImplantation):  # appareil placé en implantation : dimensions échangées, rail retrouvé
        from tableau.db.depot_implantation import tourner as tourner_implantation

        if miroir is not None or variante not in (None, ""):
            raise ErreurDepot(msg("refus.schemas.tourner.2"))
        if rotation is not None:
            tourner_implantation(session, objet, rotation)
        return
    if isinstance(objet, SymboleLiaison):
        if miroir is not None:
            raise ErreurDepot(msg("refus.schemas.tourner.3"))
        if rotation is not None or variante not in (None, ""):
            objet.rotation = _rotation_liaison(rotation, variante)
        session.flush()
        return
    if not isinstance(objet, PlacementSymbole):
        raise ErreurDepot(msg("refus.schemas.tourner"))
    if variante not in (None, ""):
        r, m = _orientation(rotation, miroir, variante)
    else:
        r = objet.rotation if rotation is None else _rotation(int(rotation))
        m = objet.miroir if miroir is None else bool(miroir)
    # Point de transformation propre à la variante (EPLAN) : le point de base de la rotation et du miroir reste
    # en place sur la page ; sans point déclaré, c'est le point d'insertion.
    tx, ty = objet.symbole.transformation(variante_de(objet.rotation, objet.miroir))
    nx, ny = objet.symbole.transformation(verifier_variante(objet.symbole, r, m))
    objet.rotation, objet.miroir = r, m
    if (tx, ty) != (nx, ny):
        objet.x, objet.y = round(objet.x + tx - nx, 4), round(objet.y + ty - ny, 4)
    session.flush()


def supprimer(session: Session, objet, contenu: bool = False) -> None:
    """Supprime un objet de la page. Une boîte noire emporte ses points, ses textes et ses graphiques ; avec `contenu`,
    aussi ce qui est posé dedans — symboles et boîtes noires dont le point d'insertion est dans la boîte —, comme EPLAN
    quand on supprime la boîte avec son contenu (les fonctions restent, non placées). Les appareils imbriqués qui n'y
    sont plus reprennent leur dernier niveau de repère."""
    if isinstance(objet, BoiteNoire) and contenu:
        from tableau.db.depot_boites_noires import boites_de_boite, symboles_de_boite

        page = objet.page
        dedans = [*symboles_de_boite(objet), *boites_de_boite(objet)]
        _supprimer(session, objet)
        for o in dedans:
            _supprimer(session, o)
        reimbriquer(session, page)
        return
    page = getattr(objet, "page", None)
    _supprimer(session, objet)
    if isinstance(objet, (PlacementSymbole, BoiteNoire, DefinitionCable, Blindage)) and page is not None:
        reimbriquer(session, page)


CONTENUS_PAGE = ("bords_macro", "boites_noires", "placements", "liaisons", "lignes_liaison", "interruptions", "definitions",
                 "coupures", "definitions_liaison", "objets", "definitions_cable", "blindages", "accessoires_implantation",
                 "placements_implantation", "objets_implantation", "objets_topologie")
"""Collections d'objets d'une page (une boîte noire d'abord : ses textes et graphiques partent avec elle)."""


def supprimer_page(session: Session, page: Page) -> int:
    """Supprime la page **avec son contenu** (fusion XML qui écrase une page, comme EPLAN) : chaque objet comme à la
    main (`supprimer` : principale reportée, appareils imbriqués remis), les fonctions restent, non placées. Page de
    rapport, verrouillée ou figée : refusée (`verifier_modifiable`). Rend le nombre d'objets supprimés."""
    verifier_modifiable(page)
    n = 0
    for nom in CONTENUS_PAGE:
        while reste := [o for o in getattr(page, nom) if not (nom == "objets" and o.boite_id is not None)]:
            o = reste[0]
            supprimer(session, o)
            session.expire(page)
            if o in getattr(page, nom):  # garde-fou : un objet qui ne part pas ne fait pas tourner la boucle
                raise ErreurDepot(msg("refus.schemas.supprimer_page", nom=nom_page(page)))
            n += 1
    session.delete(page)
    session.flush()
    return n


def _supprimer(session: Session, objet) -> None:
    if isinstance(objet, PointAppareil):
        from tableau.db.depot_boites_noires import supprimer_point_appareil

        supprimer_point_appareil(session, objet)
        return
    if isinstance(objet, (AccessoireImplantation, ObjetImplantation, PlacementImplantation)):
        from tableau.db.depot_implantation import supprimer as supprimer_implantation

        supprimer_implantation(session, objet)
        return
    if isinstance(objet, ObjetTopologie):
        from tableau.db.depot_topologie import supprimer as supprimer_topologie

        supprimer_topologie(session, objet)
        return
    representation = isinstance(objet, (PlacementSymbole, BoiteNoire))
    if representation and objet.principal:
        autre = next((p for p in objet.fonction.representations if p is not objet and est_cablee(p)), None)
        if autre is not None:
            autre.principal = True
    page = objet.page
    fonction = objet.fonction if representation or isinstance(objet, (DefinitionCable, Blindage)) else None
    session.delete(objet)
    session.flush()
    session.expire(page)
    if fonction is not None:
        session.expire(fonction, ["placements", "boites_noires", "definitions_cable", "blindages"])


# --- points graphiques et autoconnecting ---------------------------------------------------------


def position_port(p: PlacementSymbole, nom: str) -> tuple[float, float]:
    port = next((x for x in p.symbole.ports if x.nom == nom), None)
    if port is None:
        raise ErreurDepot(msg("refus.schemas.position_port", nom=nom, code=p.symbole.code, valeur=[x.nom for x in p.symbole.ports]))
    return transformer(port.x, port.y, p.x, p.y, p.rotation, p.miroir)


def directions_liaison(s: SymboleLiaison) -> list[str]:
    return [direction(d, s.rotation) for d in TYPES_LIAISON[s.type]]


def points_graphiques(page: Page) -> list[PointGraphique]:
    """Points de connexion de la page : ports des symboles, points de connexion d'appareil des boîtes
    noires, symboles de liaison, interruptions, points de blindage.

    Identifiants : ("port", placement, port), ("appareil", point d'appareil), ("liaison", symbole, direction),
    ("interruption", id), ("blindage", symbole de blindage)."""
    points: list[PointGraphique] = []
    for p in page.placements:
        for port in p.symbole.ports:
            x, y = transformer(port.x, port.y, p.x, p.y, p.rotation, p.miroir)
            points.append(PointGraphique(("port", p.id, port.nom), x, y, direction(port.direction, p.rotation, p.miroir)))
    for b in page.boites_noires:
        for pa in b.points:
            points.append(PointGraphique(("appareil", pa.id), pa.x, pa.y, pa.cote))
    for s in page.liaisons:
        for d in directions_liaison(s):
            points.append(PointGraphique(("liaison", s.id, d), s.x, s.y, d))
    for i in page.interruptions:
        points.append(PointGraphique(("interruption", i.id), i.x, i.y, i.direction))
    for bl in page.blindages:  # point de blindage (Schirmanschluss) au bout du symbole de blindage
        if (pos := bl.point) is not None:
            points.append(PointGraphique(("blindage", bl.id), pos[0], pos[1], bl.direction))
    return points


def coupures_page(page: Page) -> list[tuple[float, float]]:
    """Positions des points de coupure de la page (`PointCoupure`)."""
    return [(c.x, c.y) for c in page.coupures]


def lignes_page(page: Page) -> list[tuple]:
    """Lignes de liaison dessinées : `(id, x1, y1, x2, y2, coudes)`."""
    return [(li.id, li.x1, li.y1, li.x2, li.y2, li.points or ())
            for li in sorted(page.lignes_liaison, key=lambda li: (li.y1, li.x1, li.y2, li.x2))]


def liaisons_page(page: Page) -> tuple[list[Segment], list[tuple[uuid.UUID, list[int]]]]:
    """Liaisons de la page : celles de l'autoconnecting, puis celles des lignes de liaison dessinées ; et les
    lignes dont un bout n'est sur aucun point de connexion."""
    points = points_graphiques(page)
    segs = relier(points, coupures_page(page))
    dessinees, libres = relier_lignes(points, lignes_page(page), segs)
    return segs + dessinees, libres


def segments_page(session: Session, page: Page) -> list[Segment]:
    return liaisons_page(page)[0]


def constats_lignes_liaison(page: Page, libres=None) -> list[Constat]:
    """Lignes de liaison dessinées dont un bout n'est sur aucun point de connexion (`schema.ligne_liaison`), ou qui
    passent sur un point de connexion sans le raccorder (`schema.ligne_sur_point`) ; vérifiables en ligne."""
    if not page.lignes_liaison:
        return []
    points = None
    if libres is None:
        points = points_graphiques(page)
        libres = relier_lignes(points, lignes_page(page), relier(points, coupures_page(page)))[1]
    k = cadre(page)
    par_id = {li.id: li for li in page.lignes_liaison}
    c = []
    for lid, bouts in libres:
        li = par_id[lid]
        texte = et(f"({x:g}, {y:g})" for n, x, y in ((1, li.x1, li.y1), (2, li.x2, li.y2)) if n in bouts)
        c.append(avertissement("schema.ligne_liaison", msg("schema.ligne_liaison", texte=texte), nom_page(page) + f".{k.chemin(li.x1, li.y1)}"))
    points = points if points is not None else points_graphiques(page)
    for li in sorted(page.lignes_liaison, key=lambda li: (li.y1, li.x1, li.y2, li.x2)):
        for p in points_traverses_polyligne(points, li.sommets):
            c.append(avertissement("schema.ligne_sur_point", msg("schema.ligne_sur_point", point=_nom_point(page, p)),
                                   nom_page(page) + f".{k.chemin(p.x, p.y)}"))
    return c


def _nom_point(page: Page, p: PointGraphique) -> str:
    """Nom d'un point graphique pour un message : `-S1:2` (point d'un appareil), sinon sa position `(x, y)`."""
    genre = p.id[0]
    if genre == "port":
        pl = next((x for x in page.placements if x.id == p.id[1]), None)
        pt = point_du_port(pl, p.id[2]) if pl is not None else None
        if pt is not None:
            return designation_point(moteur_projet(page.projet), pl.fonction, pt)
        if pl is not None:
            return f"{pl.fonction.appareil.repere}:{p.id[2]}"
    elif genre == "appareil":
        pa = next((x for b in page.boites_noires for x in b.points if x.id == p.id[1]), None)
        if pa is not None:
            return designation_point(moteur_projet(page.projet), pa.point.fonction, pa.point)
    return f"({p.x:g}, {p.y:g})"


# --- calcul ------------------------------------------------------------------------------------


@dataclass
class Renvoi:
    texte: str
    """`/21.3`, précédé de la structure de la page cible si elle diffère."""
    page: str
    colonne: str
    point: tuple[float, float] | None = None
    """Point de l'objet visé sur sa page (mm) : le saut du PDF y zoome (« Zoom verwenden » de l'export PDF d'EPLAN)."""


@dataclass
class EntreeMiroir:
    """Une ligne de l'image des contacts sous une fonction principale."""

    fonction: str
    definition: str | None
    marquages: list[str]
    renvoi: Renvoi | None
    image: str | None = None
    """Variante « image des contacts » du symbole du contact (SVG), comme EPLAN ; vide : texte seul."""


@dataclass(frozen=True)
class PontDessine:
    """Pont de bornes dessiné sur une page (comme EPLAN) : trait entre les points des deux bornes."""

    pont_id: uuid.UUID
    type: str
    de: tuple[float, float]
    vers: tuple[float, float]
    texte: str
    """`-X1:1 – -X1:2 (enfichable)`, en infobulle."""


@dataclass(frozen=True)
class RenvoiPont:
    """Renvoi d'un pont dont l'autre borne est représentée sur une autre page : un court trait au point de la
    borne, la désignation de l'autre borne et le renvoi croisé vers sa page (cliquable)."""

    pont_id: uuid.UUID
    type: str
    point: tuple[float, float]
    direction: str
    """Sens du court trait (perpendiculaire à la liaison du point)."""
    vers: str
    """Désignation de l'autre borne (`-X1:2`, sans la structure quand c'est celle de la page)."""
    renvoi: Renvoi


def _ponts_dessines(projet: Projet, places: Mapping[uuid.UUID, list], renvoi=None
                    ) -> tuple[dict[uuid.UUID, list[PontDessine]], dict[uuid.UUID, list[RenvoiPont]]]:
    """Ponts à dessiner, par page : pour chaque pont dont les deux bornes ont un symbole placé sur une même
    page, un trait entre leurs points de connexion de même rang (le premier que les deux symboles
    représentent : côté extérieur d'abord), de la paire de symboles la plus proche. Un pont dont les
    bornes ne sont représentées que sur des pages différentes porte, au point de chaque borne, un **renvoi**
    vers l'autre (désignation et page.colonne), comme un renvoi croisé d'EPLAN."""

    def ports(p: PlacementSymbole, f: Fonction) -> dict[int, tuple[float, float, str]]:
        rang = {pt.id: i for i, pt in enumerate(sorted(f.points, key=lambda pt: pt.ordre))}
        out: dict[int, tuple[float, float, str]] = {}
        for port in p.symbole.ports:
            pt = point_du_port(p, port.nom)
            if pt is not None and pt.id in rang:
                out.setdefault(rang[pt.id], (*transformer(port.x, port.y, p.x, p.y, p.rotation, p.miroir),
                                             direction(port.direction, p.rotation, p.miroir)))
        return out

    resultat: dict[uuid.UUID, list[PontDessine]] = {}
    renvois: dict[uuid.UUID, list[RenvoiPont]] = {}
    for ap in projet.appareils:
        for pont in ap.ponts:
            a, b = pont.borne_a, pont.borne_b
            symboles_a = [p for p in places.get(a.id, []) if isinstance(p, PlacementSymbole) and est_cablee(p)]
            symboles_b = [p for p in places.get(b.id, []) if isinstance(p, PlacementSymbole) and est_cablee(p)]
            paires = [(abs(pa.x - pb.x) + abs(pa.y - pb.y), pa, pb) for pa in symboles_a for pb in symboles_b if pa.page_id == pb.page_id]
            dessine = False
            for page_id in dict.fromkeys(pa.page_id for _, pa, _ in paires):
                meilleures = sorted((x for x in paires if x[1].page_id == page_id), key=lambda x: x[0])
                for _, pa, pb in meilleures:
                    qa, qb = ports(pa, a), ports(pb, b)
                    communs = sorted(qa.keys() & qb.keys())
                    if communs:
                        texte = f"{a.repere} – {b.repere} ({pont.type})"
                        resultat.setdefault(page_id, []).append(PontDessine(pont.id, pont.type, qa[communs[0]][:2], qb[communs[0]][:2], texte))
                        dessine = True
                        break
            if dessine or renvoi is None or not symboles_a or not symboles_b:
                continue
            # Bornes sur des pages différentes : un renvoi au bout du pont, sur chaque page.
            pa = next((p for p in symboles_a if p.principal), symboles_a[0])
            pb = next((p for p in symboles_b if p.principal), symboles_b[0])
            qa, qb = ports(pa, a), ports(pb, b)
            communs = sorted(qa.keys() & qb.keys())
            for ici, q, la, autre in ((pa, qa, pb, b), (pb, qb, pa, a)):
                if not q:
                    continue
                x, y, d = q[communs[0]] if communs else q[min(q)]
                sens = "gauche" if d in ("haut", "bas") else "bas"  # à gauche : les textes du symbole sont à sa droite
                meme = structure_de(autre.appareil) == {k: r for k, r in structure_de(ici.page).items() if k != "&"}
                vers = autre.repere[len(texte_structure(autre.appareil)):] if meme else autre.repere  # comme le repère d'un symbole
                renvois.setdefault(ici.page_id, []).append(RenvoiPont(pont.id, pont.type, (x, y), sens, vers,
                                                                      renvoi(la.page, la.x, ici.page, la.y)))
    return resultat, renvois


@dataclass
class SchemaCalcule:
    projet: Projet
    pages: list[Page]
    resultat: graphe.ResultatGraphe
    bornes: dict[uuid.UUID, graphe.Borne]
    """Point de connexion → borne calculée."""
    segments: dict[uuid.UUID, list[Segment]] = field(default_factory=dict)
    """Page → liaisons (autoconnecting)."""
    potentiel_segment: dict[tuple[uuid.UUID, int], graphe.Potentiel] = field(default_factory=dict)
    renvois_interruption: dict[uuid.UUID, list[Renvoi]] = field(default_factory=dict)
    renvois_placement: dict[uuid.UUID, list[Renvoi]] = field(default_factory=dict)
    miroirs: dict[uuid.UUID, list[EntreeMiroir]] = field(default_factory=dict)
    renvois_point_automate: dict[uuid.UUID, list[Renvoi]] = field(default_factory=dict)
    """Représentation d'un point de connexion automate (point de connexion d'appareil d'une boîte d'automate,
    ou symbole placé) → renvois vers son autre représentation : vue d'ensemble ↔ multipolaire."""
    renvois_unifilaire: dict[uuid.UUID, list[Renvoi]] = field(default_factory=dict)
    """Représentation d'une fonction → renvois vers son autre représentation : unifilaire ↔ multipolaire."""
    renvois_vue_ensemble: dict[uuid.UUID, list[Renvoi]] = field(default_factory=dict)
    """Vue d'ensemble d'un appareil (symbole, boîte, ou point de connexion d'appareil de la boîte) ↔ représentation
    multipolaire de la fonction (`depot_vues_ensemble`), dans les deux sens."""
    renvois_paire: dict[uuid.UUID, list[Renvoi]] = field(default_factory=dict)
    """Renvoi de paire (Paarverweis) ↔ représentation câblée de la même fonction, dans les deux sens."""
    gardes: dict[uuid.UUID, dict] = field(default_factory=dict)
    """Page de garde → son contenu, relu du projet par son formulaire à chaque calcul."""
    rapports_sortie: dict[uuid.UUID, dict] = field(default_factory=dict)
    """Page de rapport → son contenu recalculé dans la langue de sortie d'un PDF (`exporter_pdf`, `langue`), sans être
    écrit ; vide hors d'une telle sortie (le contenu généré de la page)."""
    integres_sortie: dict[uuid.UUID, dict] = field(default_factory=dict)
    """Rapport intégré (objet graphique) → son contenu recalculé dans la langue de sortie d'un PDF, de même."""
    constats: list[Constat] = field(default_factory=list)
    rang_page: dict[uuid.UUID, tuple[int, int]] = field(default_factory=dict)
    """Page → (rang, nombre de pages du projet)."""
    chemins: dict[graphe.Connexion, list[tuple[uuid.UUID, int]]] = field(default_factory=dict)
    """Connexion → segments empruntés (page, rang du segment), dans l'ordre de a vers b ; vide pour un pont."""
    connexions_segment: dict[tuple[uuid.UUID, int], list[graphe.Connexion]] = field(default_factory=dict)
    """Segment (page, rang) → connexions dont le chemin passe par lui."""
    segment_definition: dict[uuid.UUID, tuple[uuid.UUID, int]] = field(default_factory=dict)
    """Point de définition de liaison → segment qui le porte."""
    ports_du_point: dict[uuid.UUID, list[tuple]] = field(default_factory=dict)
    """Point de connexion → ses points graphiques (ports, points de connexion d'appareil)."""
    cables: dict[uuid.UUID, object] = field(default_factory=dict)
    """Câble (appareil) → `depot_cables.CableCalcule` : connexions coupées, conducteurs affectés."""
    cables_retenus: set[uuid.UUID] | None = None
    """Calcul restreint (vérification en ligne) : les seuls câbles calculés ; None : tous."""
    connexions_externes: set = field(default_factory=set)
    """Connexions **externes** (EPLAN : type de représentation « externe ») : celles d'un blindage externe relié aux deux
    bouts. Elles ne vont ni dans la liste de liaisons, ni dans le navigateur des connexions, ni dans les contrôles."""

    def connexions_listees(self) -> list[graphe.Connexion]:
        """Connexions de la liste de liaisons et du navigateur des connexions : toutes sauf les externes."""
        return [c for c in self.resultat.connexions if c not in self.connexions_externes]
    fiches: dict[uuid.UUID, list] = field(default_factory=dict)
    """Fiche (appareil) → ses broches (fonctions), dans l'ordre (`depot_fiches`)."""
    broches_points: dict[uuid.UUID, object] = field(default_factory=dict)
    """Point de connexion d'une broche → la broche (fonction), pour relier câbles et fiches."""
    automates: dict[uuid.UUID, list] = field(default_factory=dict)
    """Carte d'automate (appareil) → ses points de connexion automate (fonctions), dans l'ordre (`depot_automates`)."""
    liaisons_bus_schema: list = field(default_factory=list)
    """Liaisons de bus déduites des lignes du schéma (`depot_automates.liaisons_schema`, comme EPLAN)."""
    representations: dict[uuid.UUID, list] = field(default_factory=dict)
    """Fonction → ses représentations (symboles placés, boîtes noires ; boîtes d'automate pour un point automate)."""
    croisements: dict[uuid.UUID, list] = field(default_factory=dict)
    """Trait de définition de câble → `depot_cables.Croisement` (segments coupés, dans l'ordre du trait)."""
    nuages: dict[uuid.UUID, dict] = field(default_factory=dict)
    modifications_pages: dict[uuid.UUID, tuple] = field(default_factory=dict)
    """Page → (date, auteur) de sa dernière modification, lus au besoin par le cartouche (`page.modifie_le`)."""
    """Page → nuages de révision (`tableau.db.nuages`) : indice, zones modifiées, champs changés."""
    revisions_pages: dict[uuid.UUID, list] = field(default_factory=dict)
    """Page → ses révisions de page figées (`tableau.db.revisions_pages`), pour le cartouche."""
    ponts: dict[uuid.UUID, list[PontDessine]] = field(default_factory=dict)
    """Page → ponts de bornes à dessiner : ceux dont les deux bornes sont représentées sur la page."""
    renvois_pont: dict[uuid.UUID, list[RenvoiPont]] = field(default_factory=dict)
    """Page → renvois des ponts dont l'autre borne n'est représentée que sur une autre page."""

    def potentiel_point(self, point_id: uuid.UUID) -> graphe.Potentiel | None:
        return self.resultat.potentiel_de.get(point_id)

    def segments_connexion(self, c: graphe.Connexion) -> dict[uuid.UUID, list[Segment]]:
        """Chemin graphique d'une connexion, par page."""
        par_page: dict[uuid.UUID, list[Segment]] = {}
        for pid, k in self.chemins.get(c, []):
            par_page.setdefault(pid, []).append(self.segments[pid][k])
        return par_page


def designation_point(moteur, fonction: Fonction, point: PointConnexion) -> str:
    """`-K1:A1` ; pour une borne ou une broche de fiche, sa désignation (`-X1:1`, `-X2:3`)."""
    if fonction.definition is not None and fonction.definition.type in ("borne", *TYPES_BROCHE) and fonction.designation:
        return fonction.repere
    return moteur.reperage.designation_point(fonction.appareil.repere, point.marquage)


def points_meme_designation(point: PointConnexion) -> list[PointConnexion]:
    """Points de l'appareil qui s'affichent comme `point` (désignations en double, comme EPLAN : deux `-G1:+`),
    dans l'ordre des fonctions puis des points ; une fonction désignée (borne, broche, point automate, conducteur)
    distingue les siens par sa désignation."""
    f = point.fonction
    return [pt for g in sorted(f.appareil.fonctions, key=lambda g: g.ordre) if g.designation == f.designation
            for pt in sorted(g.points, key=lambda p: p.ordre) if pt.marquage == point.marquage]


def rang_designation(point: PointConnexion) -> int:
    """Rang (1, 2…) du point parmi ceux de même désignation affichée de son appareil : la clé qui distingue deux
    `-G1:+` là où le texte seul ne suffit pas (`-G1:+#2` en ligne de commande)."""
    return next(i for i, pt in enumerate(points_meme_designation(point), 1) if pt is point)


def point_du_port(placement: PlacementSymbole, port_nom: str) -> PointConnexion | None:
    """Point de connexion représenté par un port : le n-ième port d'un point logique va au n-ième point
    de ce point logique (deux bornes « + » d'une alimentation), sinon le point de même désignation."""
    port = next((x for x in placement.symbole.ports if x.nom == port_nom), None)
    if port is None:
        return None
    f = placement.fonction
    rang = [x.nom for x in placement.symbole.ports if x.point_logique == port.point_logique].index(port.nom)
    memes = [pt for pt in f.points if pt.point_logique == port.point_logique]
    if memes:
        return memes[rang] if rang < len(memes) else None
    return next((pt for pt in f.points if pt.marquage == port.nom), None)


def _source(f: Fonction, pt: PointConnexion) -> bool:
    t = f.definition.type if f.definition is not None else None
    return t in TYPES_SOURCE or (t in TYPES_SOURCE_SORTIE and pt.point_logique == "sortie")


def segment_de(segments: list[Segment], x: float, y: float) -> int | None:
    """Rang du segment qui porte le point (x, y) ; à un angle, celui dont il n'est pas une extrémité."""
    contenants = [k for k, sg in enumerate(segments) if sg.contient(x, y)]
    interieurs = [k for k in contenants if not any(abs(x - ex) < 0.01 and abs(y - ey) < 0.01
                                                   for ex, ey in ((segments[k].x1, segments[k].y1), (segments[k].x2, segments[k].y2)))]
    return (interieurs or contenants or [None])[0]


def _chemin(adjacence: Mapping[Hashable, list[tuple[Hashable, tuple | None]]], departs: list[Hashable],
            arrivees: set[Hashable]) -> list[tuple[uuid.UUID, int]] | None:
    """Parcours en largeur des points graphiques, de l'un des ports de a à l'un des ports de b, sans
    traverser d'autre port ni point d'appareil (un appareil n'est pas un conducteur). Retourne les
    segments empruntés."""
    precedent: dict[Hashable, tuple[Hashable, tuple | None] | None] = {d: None for d in departs}
    file = deque(departs)
    while file:
        u = file.popleft()
        for v, seg in adjacence.get(u, ()):
            if v in precedent:
                continue
            precedent[v] = (u, seg)
            if v in arrivees:
                chemin = []
                while precedent[v] is not None:
                    v, seg = precedent[v]
                    if seg is not None:
                        chemin.append(seg)
                return chemin[::-1]
            if v[0] not in ("port", "appareil", "blindage"):
                file.append(v)
    return None


def constat_variante(p: PlacementSymbole, ou: str) -> Constat | None:
    """Variante du symbole placé que le symbole n'admet plus (bibliothèque changée depuis le placement)."""
    if (v := variante(p.rotation, p.miroir)) in p.symbole.admises:
        return None
    return erreur("schema.variante", msg("schema.variante",
                                         v=v, repere=p.fonction.repere, nom=p.fonction.nom, code=p.symbole.code, liste=' '.join(p.symbole.admises)), ou)


def constat_port(p: PlacementSymbole, port: str, ou: str) -> Constat:
    return erreur("schema.port", msg("schema.port", port=port, code=p.symbole.code, repere=p.fonction.repere, nom=p.fonction.nom), ou)


def controler_placements(page: Page) -> list[Constat]:
    """Contrôles propres aux symboles placés d'une page (vérifiables en ligne) : variante admise par
    le symbole, point de connexion de chaque port. Mêmes constats que `calculer_schema`."""
    if not page.placements:
        return []
    k = cadre(page)
    c: list[Constat] = []
    for p in sorted(page.placements, key=lambda p: (p.y, p.x)):
        ou = nom_page(page) + f".{k.chemin(p.x, p.y)}"
        if (x := constat_variante(p, ou)) is not None:
            c.append(x)
        c += [constat_port(p, port.nom, ou) for port in p.symbole.ports if point_du_port(p, port.nom) is None]
    return c


def partenaires_interruption(groupe: list[Interruption]) -> dict[uuid.UUID, set[uuid.UUID]]:
    """Interruptions de même clé (dans l'ordre des pages, puis de gauche à droite) → celles auxquelles chacune renvoie,
    comme EPLAN (« Querverweisarten » des interruptions) :

    - **étoile** : une interruption est cochée « source d'étoile » ; les autres renvoient à elle seule, elle les liste
      toutes (plusieurs sources : la première compte, le contrôle `schema.interruption_etoile` signale les autres) ;
    - **chaîne** (sans source) : par paires dans l'ordre, la première avec la deuxième, la troisième avec la quatrième…
      Une dernière interruption sans partenaire (nombre impair) renvoie à celle qui la précède ;
    - « afficher tous les renvois » (`tous_renvois`) sur une interruption : elle liste toutes les autres, quel que soit
      le mode (EPLAN le propose pour la première flèche d'une chaîne)."""
    ids = [i.id for i in groupe]
    source = next((i.id for i in groupe if i.source_etoile), None)
    res: dict[uuid.UUID, set[uuid.UUID]] = {}
    for k, i in enumerate(groupe):
        autres = {j for j in ids if j != i.id}
        if i.tous_renvois or i.id == source:
            res[i.id] = autres
        elif source is not None:
            res[i.id] = {source}
        elif k % 2 == 0 and k + 1 < len(groupe):
            res[i.id] = {ids[k + 1]}
        else:
            res[i.id] = {ids[k - 1]} if k > 0 else set()
    return res


def calculer_schema(session: Session, projet: Projet, nuages: bool | None = None,
                    perimetre: tuple[Iterable[Page], set[uuid.UUID]] | None = None) -> SchemaCalcule:
    """`nuages` : calcule (ou non) les nuages de révision ; par défaut, le réglage du projet.

    `perimetre` : `(pages, câbles)`, calcul restreint de la vérification en ligne (`tableau.db.en_ligne`) : seules
    ces pages sont lues et seuls ces câbles sont calculés ; ni nuages de révision, ni révisions de page."""
    moteur = moteur_projet(projet)
    liste = pages(session, projet) if perimetre is None else sorted(perimetre[0], key=cle_page)
    rang = {p.id: i for i, p in enumerate(liste)}
    cadres = {p.id: cadre(p) for p in liste}
    constats: list[Constat] = []

    def ou(page: Page, x: float | None = None, y: float | None = None) -> str:
        return nom_page(page) + (f".{cadres[page.id].chemin(x, y)}" if x is not None else "")

    def renvoi(cible: Page, x: float, depuis: Page | None = None, y: float | None = None) -> Renvoi:
        # Objet hors du cadre : renvoi sans colonne (page seule), comme EPLAN, au lieu de la colonne la plus proche.
        col = "" if cadres[cible.id].hors_cadre(x, y) else cadres[cible.id].chemin(x, y)
        texte = moteur.reperage.renvoi(cible.numero, col)
        if depuis is not None and texte_structure(cible) != texte_structure(depuis):
            texte = texte_structure(cible) + texte
        return Renvoi(texte, nom_page(cible), col, (float(x), float(y)) if y is not None else None)

    bornes: dict[uuid.UUID, graphe.Borne] = {}
    fils: list[tuple] = []
    definitions: list[tuple] = []
    cles: dict[tuple, str] = {}
    places: dict[uuid.UUID, list[PlacementSymbole | BoiteNoire]] = {}
    """Fonction → représentations (symboles placés et boîtes noires)."""
    segments: dict[uuid.UUID, list[Segment]] = {}
    sommet_segment: dict[tuple[uuid.UUID, int], object] = {}
    ports_du_point: dict[uuid.UUID, list[tuple]] = {}
    valeurs_graphiques: dict[tuple, object] = {}
    """Point graphique → sommet du graphe (point de connexion, nœud, interruption), pour l'ordre au nœud."""

    for page in liste:
        ports: dict[tuple, object] = {}
        for p in sorted(page.placements, key=lambda p: (p.y, p.x)):
            places.setdefault(p.fonction_id, []).append(p)
            if (c := constat_variante(p, ou(page, p.x, p.y))) is not None:  # bibliothèque changée depuis le placement
                constats.append(c)
            cablee = est_cablee(p)
            for port in p.symbole.ports:
                pt = point_du_port(p, port.nom)
                if pt is None:
                    constats.append(constat_port(p, port.nom, ou(page, p.x, p.y)))
                    ports[("port", p.id, port.nom)] = ("orphelin", p.id, port.nom)
                    continue
                if not cablee:  # renvoi de paire, vue d'ensemble : dessinés, sans connexion (comme EPLAN)
                    ports[("port", p.id, port.nom)] = ("dessin", p.id, port.nom)
                    continue
                ports[("port", p.id, port.nom)] = pt.id
                ports_du_point.setdefault(pt.id, []).append(("port", p.id, port.nom))
                x, y = transformer(port.x, port.y, p.x, p.y, p.rotation, p.miroir)
                ordre = (rang[page.id], y, x)
                if pt.id not in bornes or ordre < bornes[pt.id].ordre:
                    bornes[pt.id] = graphe.Borne(pt.id, designation_point(moteur, p.fonction, pt), p.fonction.appareil.repere,
                                                 ordre, _source(p.fonction, pt))
        for b in sorted(page.boites_noires, key=lambda b: (b.y, b.x)):
            places.setdefault(b.fonction_id, []).append(b)
            cablee = est_cablee(b)
            for pa in b.points:
                pt = pa.point
                f = pt.fonction  # celle de la boîte, un point automate de la carte, une fonction de l'appareil (vue d'ensemble)
                if f.id != b.fonction_id and b not in places.setdefault(f.id, []):
                    places[f.id].append(b)
                if not cablee:
                    ports[("appareil", pa.id)] = ("dessin", pa.id)
                    continue
                ports[("appareil", pa.id)] = pt.id
                ports_du_point.setdefault(pt.id, []).append(("appareil", pa.id))
                ordre = (rang[page.id], pa.y, pa.x)
                if pt.id not in bornes or ordre < bornes[pt.id].ordre:
                    bornes[pt.id] = graphe.Borne(pt.id, designation_point(moteur, f, pt), f.appareil.repere, ordre, _source(f, pt))
        for bl in page.blindages:  # point de blindage : le point de connexion du blindage du câble
            from tableau.db.depot_cables import point_de_blindage

            pos, pt = bl.point, point_de_blindage(bl.fonction)
            if pos is None or pt is None:
                continue
            ports[("blindage", bl.id)] = pt.id
            ports_du_point.setdefault(pt.id, []).append(("blindage", bl.id))
            ordre = (rang[page.id], pos[1], pos[0])
            if pt.id not in bornes or ordre < bornes[pt.id].ordre:
                bornes[pt.id] = graphe.Borne(pt.id, designation_point(moteur, bl.fonction, pt), bl.fonction.appareil.repere, ordre, False)
        for s in page.liaisons:
            for d in directions_liaison(s):
                ports[("liaison", s.id, d)] = ("n", s.id)
        for i in page.interruptions:
            ports[("interruption", i.id)] = ("i", i.id)
            cles[("i", i.id)] = i.cle
        segs, libres = liaisons_page(page)
        segments[page.id] = segs
        constats += constats_lignes_liaison(page, libres)
        valeurs_graphiques.update(ports)
        for k, sg in enumerate(segs):
            a, b = ports[sg.a], ports[sg.b]
            fils.append((a, b))
            sommet_segment[(page.id, k)] = a
        for d in page.definitions:
            k = next((k for k, sg in enumerate(segs) if sg.contient(d.x, d.y)), None)
            if k is None:
                constats.append(avertissement("schema.definition", msg("schema.definition"), ou(page, d.x, d.y)))
                continue
            definitions.append((sommet_segment[(page.id, k)], graphe.DefPotentiel(d.nom, d.nature, d.role, d.tension, d.couleur,
                                                                                  d.section, ou(page, d.x, d.y))))

    # Reliés à l'intérieur de l'appareil : les points d'une borne ou d'une paire de broches, et les points
    # d'un même point logique ; une broche mâle et une broche femelle de même désignation (une paire).
    liaisons_internes = []
    moities: dict[tuple[uuid.UUID, str], list[uuid.UUID]] = {}
    for fid in places:
        f = session.get(Fonction, fid)
        if f.designation and (f.type in ("broche_male", "broche_femelle") or (
                f.type == "broche_paire" and (f.appareil.fiche_appariee is not None or f.appareil.fiches_males))):
            # Fiches appariées (fiche mâle et fiche femelle de repères différents, ou chaîne de fiches avec une fiche
            # intermédiaire) : une seule liaison par désignation.
            from tableau.db.depot_fiches import racine_appariement

            moities.setdefault((racine_appariement(f.appareil).id, f.designation), []).extend(
                pt.id for pt in f.points if pt.id in bornes)
        groupes: dict[str, list[uuid.UUID]] = {}
        if f.definition is not None and f.definition.type in TYPES_TRAVERSANTS:
            if not f.proprietes.get("ouverte"):  # borne sectionnable ouverte (« Klemme geöffnet ») : côtés séparés
                groupes["borne"] = [pt.id for pt in f.points]
        else:
            for pt in f.points:
                if pt.point_logique:
                    groupes.setdefault(pt.point_logique, []).append(pt.id)
        for ids in groupes.values():
            ids = [i for i in ids if i in bornes]
            liaisons_internes += list(zip(ids, ids[1:]))
    for ids in moities.values():
        liaisons_internes += list(zip(ids, ids[1:]))

    # Ponts entre bornes : même potentiel ; un pont câblé (`fil`) est aussi une connexion.
    liaisons_ponts, ponts_fil = _ponts(projet, bornes)
    liaisons_internes += liaisons_ponts

    ordonner = _ordre_aux_noeuds(liste, segments, valeurs_graphiques, bornes, rang)
    resultat = graphe.calculer(bornes.values(), fils, definitions, cles,
                               lambda tension, source: moteur.nom_potentiel(tension, source), liaisons_internes, ponts_fil,
                               ordonner)
    constats += resultat.constats
    sc = SchemaCalcule(projet, liste, resultat, bornes, segments=segments, constats=constats, ports_du_point=ports_du_point,
                       representations=places, cables_retenus=perimetre[1] if perimetre is not None else None)
    for (pid, k), a in sommet_segment.items():
        p = resultat.potentiel_de.get(("cle", cles[a]) if isinstance(a, tuple) and a[0] == "i" else a)
        if p is not None:
            sc.potentiel_segment[(pid, k)] = p

    from tableau.db.depot_borniers import appliquer_types_potentiel

    appliquer_types_potentiel(sc, places)  # types de potentiel des étages de borne : rôle du potentiel, contrôle
    for p in resultat.potentiels:
        if p.couleur is None and p.nature and p.role:
            r = moteur.conducteurs.regle(p.nature, p.role)
            if r is not None:
                p.couleur = r.couleur

    for i, page in enumerate(liste, 1):
        sc.rang_page[page.id] = (i, len(liste))

    _liaisons(sc, moteur, ports_du_point, ou)
    from tableau.db.depot_barres import appliquer as appliquer_barres_phase

    appliquer_barres_phase(session, sc)  # connexions portées par une barre de phase : genre `barre`, hors câblage
    from tableau.db.depot_cables import calculer_cables
    from tableau.db.depot_fiches import indexer_broches

    indexer_broches(sc)
    calculer_cables(sc, moteur, ou)
    from tableau.db.depot_borniers import appliquer_ponts_d_office

    appliquer_ponts_d_office(sc)  # liaison entre deux bornes d'un même bornier : pont ou liaison directe (E-08-048)
    from tableau.db.depot_fiches import calculer_fiches

    cablees = {fid: [r for r in reps if est_cablee(r)] for fid, reps in places.items()}
    """Fonction → ses représentations câblées (ni renvoi de paire, ni vue d'ensemble)."""
    calculer_fiches(sc, cablees)
    from tableau.db.depot_automates import calculer_automates

    calculer_automates(sc, places)

    # Ponts de bornes dessinés (bornes représentées sur une même page).
    sc.ponts, sc.renvois_pont = _ponts_dessines(projet, places, renvoi)

    # Renvois des interruptions : étoile ou chaîne, comme EPLAN (`partenaires_interruption`).
    par_cle: dict[str, list[tuple[Page, Interruption]]] = {}
    for page in liste:
        for i in sorted(page.interruptions, key=lambda i: (i.x, i.y)):
            par_cle.setdefault(i.cle, []).append((page, i))
    for cle, groupe in par_cle.items():
        for page, i in [(p, i) for p, i in groupe if i.source_etoile][1:]:
            constats.append(avertissement("schema.interruption_etoile", msg("schema.interruption_etoile", cle=cle),
                                          ou(page, i.x, i.y)))
        partenaires = partenaires_interruption([i for _, i in groupe])
        for page, i in groupe:
            sc.renvois_interruption[i.id] = [renvoi(p2, i2.x, page, i2.y) for p2, i2 in groupe if i2.id in partenaires[i.id]]
            if len(groupe) == 1:
                constats.append(avertissement("schema.interruption", msg("schema.interruption", cle=cle), ou(page, i.x, i.y)))

    # Renvois croisés et image des contacts (hors borniers), entre symboles placés et boîtes noires.
    images_definition: dict[tuple, str | None] = {}  # image des contacts d'une fonction non posée, par définition
    for ap in projet.appareils:
        if any(f.type in ("borne", "definition_bornier", "definition_fiche", *TYPES_BROCHE, "boite_automate", *TYPES_POINT_AUTOMATE)
               for f in ap.fonctions):
            continue  # bornier, fiche, carte d'automate : pas d'image des contacts
        principale = next((f for f in ap.fonctions if f.est_principale and cablees.get(f.id)), None)
        if principale is None:
            continue
        p0 = next((p for p in cablees[principale.id] if p.principal), cablees[principale.id][0])
        miroir: list[EntreeMiroir] = []
        for f in ap.fonctions:
            if f.est_principale:
                continue
            pl = cablees.get(f.id)  # un renvoi de paire ne renvoie pas à la fonction principale (EPLAN)
            r = None
            image = None
            if pl:
                pp = next((p for p in pl if p.principal), pl[0])
                r = renvoi(pp.page, pp.x, p0.page, pp.y)
                for p in pl:
                    sc.renvois_placement[p.id] = [renvoi(p0.page, p0.x, p.page, p0.y)]
                # Variante « image des contacts » du symbole posé (EPLAN), s'il en a une.
                image = getattr(getattr(pp, "symbole", None), "image_contacts", None)
            elif f.definition_id is not None:
                # Fonction non posée (modèle de fonctions de l'article) : le dessin du symbole qui la représenterait,
                # celui proposé d'office par la sélection de symboles, sans renvoi.
                cle_image = (f.definition_id, tuple(sorted(pt.point_logique or "" for pt in f.points)))
                if cle_image not in images_definition:
                    candidats = symboles_pour(session, f, "multipolaire")
                    images_definition[cle_image] = symbole_adapte(candidats, f).image_contacts if candidats else None
                image = images_definition[cle_image]
            miroir.append(EntreeMiroir(f.nom, f.definition.type if f.definition else None, [pt.marquage for pt in f.points], r,
                                       image))
        if miroir:
            sc.miroirs[p0.id] = miroir

    # Renvois croisés entre la vue d'ensemble automate et la représentation multipolaire des points.
    from tableau.db.depot_automates import calculer_renvois_automate

    calculer_renvois_automate(sc, renvoi)

    # Vues d'ensemble de tout appareil et renvois de paires.
    from tableau.db.depot_vues_ensemble import calculer_vues_ensemble

    calculer_vues_ensemble(sc, renvoi)

    # Renvois croisés entre schéma unifilaire et schéma multipolaire, et contenu des pages de garde.
    _renvois_unifilaire(sc, renvoi)
    _gardes(session, sc)

    # Points non raccordés, tension de bobine.
    raccordes = {b.id for p in resultat.potentiels for b in p.bornes}
    for pid, b in bornes.items():
        if pid not in raccordes:
            pt = session.get(PointConnexion, pid)
            if not pt.fonction.proprietes.get("reserve"):
                constats.append(avertissement("schema.non_raccorde", msg("schema.non_raccorde", designation=b.designation), b.appareil))
    for ap in projet.appareils:
        tension = _tension_bobine(ap)
        if tension is None:
            continue
        for f in ap.fonctions:
            if f.definition is None or f.definition.type != "bobine":
                continue
            for pt in f.points:
                p = resultat.potentiel_de.get(pt.id)
                v = p.valeur_tension if p is not None else None
                if v is None or v[0] == 0:
                    continue
                if not _compatible(tension, v):
                    constats.append(erreur("schema.tension_bobine", msg("schema.tension_bobine",
                                                                        texte_tension=_texte_tension(tension), libelle=p.libelle),
                                           ap.repere))

    # Nuages de révision : écart entre la dernière révision figée et l'état courant (comme EPLAN,
    # qui nuage les modifications tant que l'indice n'est pas passé au suivant).
    if perimetre is not None:
        return sc
    from tableau.db.nuages import nuages_actifs, nuages_du_projet

    if nuages if nuages is not None else nuages_actifs(projet):
        sc.nuages = nuages_du_projet(session, projet)
    from tableau.db.revisions_pages import historique

    sc.revisions_pages = historique(projet, sc.pages)
    return sc


def est_unifilaire(representation) -> bool:
    """Représentation unifilaire : un symbole unifilaire posé sur une page de type `unifilaire`."""
    return (isinstance(representation, PlacementSymbole) and representation.page.type == "unifilaire"
            and representation.symbole.representation == "unifilaire")


def _renvois_unifilaire(sc: SchemaCalcule, renvoi) -> None:
    """Renvois croisés entre la représentation unifilaire d'une fonction et sa représentation multipolaire,
    comme les renvois d'EPLAN entre les deux représentations d'une même fonction : l'unifilaire renvoie à la
    page où la fonction est câblée pôle par pôle, et celle-ci renvoie à l'unifilaire.

    Constats : fonction représentée plusieurs fois en unifilaire, fonction seulement en unifilaire, et —
    dès que l'appareil a de l'unifilaire — fonction sans unifilaire."""
    for fid, representations in sc.representations.items():
        unifilaires = [r for r in representations if est_unifilaire(r)]
        autres = [r for r in representations if not est_unifilaire(r) and est_cablee(r) and r.fonction_id == fid]
        if not unifilaires:
            continue
        for r in unifilaires:
            sc.renvois_unifilaire[r.id] = [renvoi(a.page, a.x, r.page, a.y) for a in autres]
        for r in autres:
            sc.renvois_unifilaire[r.id] = [renvoi(u.page, u.x, r.page, u.y) for u in unifilaires]
        f = unifilaires[0].fonction
        if len(unifilaires) > 1:
            sc.constats.append(erreur("unifilaire.doublon", msg("unifilaire.doublon", n=len(unifilaires)),
                                      f"{f.repere} ({f.nom})"))
        if not autres:
            sc.constats.append(avertissement("unifilaire.sans_multipolaire", msg("unifilaire.sans_multipolaire"), f"{f.repere} ({f.nom})"))
    # Pas de constat « sans unifilaire » : un symbole unifilaire représente tous les pôles d'un appareil,
    # et EPLAN n'exige nulle part que ce qui est dessiné en multipolaire le soit aussi en unifilaire.


def _gardes(session: Session, sc: SchemaCalcule) -> None:
    """Contenu des pages de garde, relu du projet à chaque calcul (elles ne sont pas figées comme un rapport)."""
    from tableau.db.depot_rapports import calculer_garde

    for page in sc.pages:
        if page.type != "garde":
            continue
        if not page.formulaire:
            sc.constats.append(avertissement("garde.formulaire", msg("garde.formulaire"), nom_page(page)))
            continue
        try:
            contenu = calculer_garde(session, page)
        except ErreurDepot as exc:
            sc.constats.append(erreur("garde.formulaire", str(exc), nom_page(page)))
            continue
        if contenu is not None:
            sc.gardes[page.id] = contenu


def _liaisons(sc: SchemaCalcule, moteur, ports_du_point: Mapping[uuid.UUID, list[tuple]], ou) -> None:
    """Chemin graphique de chaque connexion, puis points de définition de liaison appliqués aux connexions
    dont le chemin passe par leur segment (comme EPLAN : Verbindungsdefinitionspunkt)."""
    adjacence: dict[Hashable, list[tuple[Hashable, tuple | None]]] = {}

    def relier_(a: Hashable, b: Hashable, seg: tuple | None) -> None:
        adjacence.setdefault(a, []).append((b, seg))
        adjacence.setdefault(b, []).append((a, seg))

    par_cle: dict[str, list[Hashable]] = {}
    for page in sc.pages:
        for k, sg in enumerate(sc.segments.get(page.id, [])):
            relier_(sg.a, sg.b, (page.id, k))
        for s in page.liaisons:
            bras = [("liaison", s.id, d) for d in directions_liaison(s)]
            for x, y in zip(bras, bras[1:]):
                relier_(x, y, None)
        for i in page.interruptions:
            par_cle.setdefault(i.cle, []).append(("interruption", i.id))
    for groupe in par_cle.values():
        for x, y in zip(groupe, groupe[1:]):
            relier_(x, y, None)

    for c in sc.resultat.connexions:
        if c.type != "liaison":
            continue
        chemin = _chemin(adjacence, ports_du_point.get(c.a.id, []), set(ports_du_point.get(c.b.id, [])))
        if chemin:
            sc.chemins[c] = chemin
            for seg in chemin:
                sc.connexions_segment.setdefault(seg, []).append(c)

    definitions: dict[graphe.Connexion, list[DefinitionLiaison]] = {}
    for page in sc.pages:
        for d in sorted(page.definitions_liaison, key=lambda d: (d.automatique, d.y, d.x)):  # manuelles d'abord
            k = segment_de(sc.segments.get(page.id, []), d.x, d.y)
            if k is None:
                sc.constats.append(avertissement("schema.definition_liaison", msg("schema.definition_liaison"), ou(page, d.x, d.y)))
                continue
            sc.segment_definition[d.id] = (page.id, k)
            for c in sc.connexions_segment.get((page.id, k), []):
                definitions.setdefault(c, []).append(d)
    for c, defs in definitions.items():
        defs.sort(key=lambda d: d.automatique)  # la valeur d'un point manuel l'emporte
        for champ, attribut in (("numero", "numero"), ("couleur", "couleur_definie"), ("section", "section_definie"),
                                ("type_conducteur", "type_conducteur"), ("paire", "paire"),
                                ("section_alternative", "section_alternative")):
            valeurs = list(dict.fromkeys(getattr(d, champ) for d in defs if getattr(d, champ) not in (None, "")))
            if len(valeurs) > 1:
                sc.constats.append(erreur("liaison.contradiction", msg("liaison.contradiction",
                                                                       champ=champ, liste=', '.join(map(str, valeurs))), c.texte))
            if valeurs:
                setattr(c, attribut, valeurs[0])
        if any(d.externe for d in defs):  # type de représentation « externe » posé sur la connexion (EPLAN)
            sc.connexions_externes.add(c)
        if any(d.garder_fil for d in defs):  # garder un fil : pas de pont créé d'office (E-08-048)
            c.garder_fil = True
        if any(d.inverse for d in defs):  # source et cible échangées, après les autres règles de sens (EPLAN)
            c.a, c.b = c.b, c.a
            if c in sc.chemins:
                sc.chemins[c] = list(reversed(sc.chemins[c]))

    # Connexion vers une fonction de représentation « externe » : externe aussi (EPLAN : le type de représentation
    # d'une connexion dépend de celui de ses cibles).
    externes = {pt.id for ap in sc.projet.appareils for f in ap.fonctions if fonction_externe(f) for pt in f.points}
    if externes:
        sc.connexions_externes.update(c for c in sc.resultat.connexions if c.a.id in externes or c.b.id in externes)

    # Numéros en double (voulus au sein d'un potentiel quand on numérote par potentiel).
    par_numero: dict[str, list[graphe.Connexion]] = {}
    for c in sc.resultat.connexions:
        if c.numero:
            par_numero.setdefault(c.numero, []).append(c)
    for numero, cs in par_numero.items():
        if len(cs) < 2 or (moteur.numerotation_liaisons.par_potentiel and len({id(c.potentiel) for c in cs}) == 1):
            continue
        sc.constats.append(avertissement("liaison.doublon", msg("liaison.doublon", numero=numero, n=len(cs)),
                                         "; ".join(c.texte for c in cs)))


def _ordre_aux_noeuds(liste: list[Page], segments: Mapping[uuid.UUID, list[Segment]], valeurs: Mapping[tuple, object],
                      bornes: Mapping[uuid.UUID, graphe.Borne], rang: Mapping[uuid.UUID, int]):
    """Ordre de câblage des bornes réunies par des jonctions, quand un symbole de liaison du groupe a ses cibles
    choisies (variantes du T d'EPLAN avec indication des cibles) : parcours du schéma depuis le premier nœud
    ordonné (ordre de lecture), bornes du côté de l'origine, puis de la 1re cible, puis de la 2e ; aux nœuds
    sans cibles, les bras dans l'ordre de lecture. Sans nœud ordonné : `None` (ordre de lecture du schéma)."""
    noeuds = {s.id: s for page in liste for s in page.liaisons}
    if not any(s.cibles for s in noeuds.values()):
        return None
    voisins: dict[tuple, list[tuple]] = {}
    position: dict[tuple, tuple] = {}
    for page in liste:
        for sg in segments.get(page.id, []):
            voisins.setdefault(sg.a, []).append(sg.b)
            voisins.setdefault(sg.b, []).append(sg.a)
            position[sg.a] = (rang[page.id], sg.y1, sg.x1)
            position[sg.b] = (rang[page.id], sg.y2, sg.x2)
    par_cle: dict[str, list[tuple]] = {}
    cle_de: dict[tuple, str] = {}
    for page in liste:
        for i in page.interruptions:
            par_cle.setdefault(i.cle, []).append(("interruption", i.id))
            cle_de[("interruption", i.id)] = i.cle

    def bras(s: SymboleLiaison) -> list[tuple]:
        """Bras du nœud : origine puis cibles s'il est ordonné, sinon dans l'ordre de lecture de ce qu'ils touchent."""
        if s.cibles:
            return [("liaison", s.id, d) for d in (origine_liaison(s), *cibles_liaison(s))]
        tous = [("liaison", s.id, d) for d in directions_liaison(s)]
        return sorted(tous, key=lambda b: min((position.get(v, (9e9,)) for v in voisins.get(b, [])), default=(9e9,)))

    def ordonner(jonctions, groupe) -> list | None:
        ordonnes = sorted((noeuds[v[1][1]] for v in jonctions
                           if v[0] == "j" and isinstance(v[1], tuple) and v[1][0] == "n" and v[1][1] in noeuds and noeuds[v[1][1]].cibles),
                          key=lambda s: (rang[s.page_id], s.y, s.x))
        if not ordonnes:
            return None
        vus: set[tuple] = set()

        def sortir(g: tuple) -> list:
            res = []
            for w in sorted(voisins.get(g, []), key=lambda w: position.get(w, (9e9,))):
                res += entrer(w)
            return res

        def entrer(w: tuple) -> list:
            if w in vus:
                return []
            vus.add(w)
            v = valeurs.get(w)
            if isinstance(v, uuid.UUID):
                return [v] if v in bornes else []
            if w[0] == "liaison" and w[1] in noeuds:
                s = noeuds[w[1]]
                tous = bras(s)
                vus.update(tous)
                return [x for b in tous if b != w for x in sortir(b)]
            if w[0] == "interruption":
                autres = par_cle.get(cle_de.get(w, ""), [w])
                vus.update(autres)
                return sortir(w) + [x for o in autres if o != w for x in sortir(o)]
            return []

        s0 = ordonnes[0]
        origine, *cibles = bras(s0)
        vus.update((origine, *cibles))
        chaine = list(reversed(sortir(origine))) + [x for c in cibles for x in sortir(c)]
        retenus = [i for i in dict.fromkeys(chaine) if i in groupe]
        reste = sorted((i for i in groupe if i not in retenus), key=lambda i: bornes[i].ordre)
        return retenus + reste

    return ordonner


def point_pont(f: Fonction, representes) -> PointConnexion | None:
    """Point d'une borne où arrive un pont câblé : le premier point représenté (dans l'ordre des points)."""
    return next((pt for pt in f.points if pt.id in representes), None)


def _ponts(projet: Projet, bornes: Mapping[uuid.UUID, graphe.Borne]) -> tuple[list[tuple], list[tuple]]:
    """Liaisons internes dues aux ponts (tous types, sauf un pont commutable ouvert), et paires de points des ponts câblés.

    Les bornes reliées par des ponts forment un groupe : tous leurs points représentés sont reliés,
    même si une borne intermédiaire n'est pas représentée."""
    groupes: dict[uuid.UUID, uuid.UUID] = {}

    def racine(x: uuid.UUID) -> uuid.UUID:
        while groupes.setdefault(x, x) != x:
            x = groupes[x]
        return x

    fonctions: dict[uuid.UUID, Fonction] = {}
    fil: list[tuple] = []
    for ap in projet.appareils:
        for p in ap.ponts:
            if p.type == "commutable" and (p.proprietes or {}).get("ouvert"):
                continue  # pont commutable ouvert : ne relie pas
            fonctions[p.borne_a_id], fonctions[p.borne_b_id] = p.borne_a, p.borne_b
            groupes[racine(p.borne_b_id)] = racine(p.borne_a_id)
            if p.type == "fil":
                a, b = point_pont(p.borne_a, bornes), point_pont(p.borne_b, bornes)
                if a is not None and b is not None:
                    fil.append((a.id, b.id))
    par_groupe: dict[uuid.UUID, list[uuid.UUID]] = {}
    for fid, f in fonctions.items():
        points = sorted(f.points, key=lambda pt: pt.ordre)
        if f.proprietes.get("ouverte"):  # borne ouverte : le pont ne relie que son premier point, pas les deux côtés
            points = points[:1]
        par_groupe.setdefault(racine(fid), []).extend(pt.id for pt in points if pt.id in bornes)
    liaisons = [paire for ids in par_groupe.values() for paire in zip(ids, ids[1:])]
    return liaisons, fil


def _tension_bobine(ap: Appareil) -> dict | None:
    for f in ap.principales:
        for af in f.articles:
            for cle in ATTRIBUTS_TENSION_BOBINE:
                g = af.article.attributs.get(cle)
                if g and g.get("unite") == "V":
                    return g
    return None


def _compatible(g: dict, v: tuple[float, str | None]) -> bool:
    valeur, nature = v
    if g.get("nature") and nature and g["nature"] != "UC" and g["nature"] != nature:
        return False
    if g.get("min") is not None:
        return g["min"] <= valeur <= g["max"]
    try:
        return abs(float(g.get("valeur")) - valeur) < 1e-6
    except (TypeError, ValueError):
        return True


def _texte_tension(g: dict) -> str:
    v = f"{g['min']:g}..{g['max']:g}" if g.get("min") is not None else f"{g.get('valeur')}"
    return " ".join(x for x in (v, "V", g.get("nature")) if x)


def controler_schema(session: Session, projet: Projet, filtrer: bool = True) -> list[Constat]:
    """Contrôles du schéma du projet. `filtrer` applique le schéma de vérification du projet
    (mis à `False` par `controler_projet`, qui filtre l'ensemble une seule fois)."""
    sc = calculer_schema(session, projet)
    c = list(sc.constats)
    if sc.pages:
        for ap in projet.appareils:
            if ap.fonctions and not any(f.representations or f.definitions_cable or f.blindages for f in ap.fonctions):
                c.append(info("schema.non_represente", msg("schema.non_represente"), ap.repere))
    from tableau.db.depot_implantation import controler_implantation
    from tableau.db.depot_macros import controler_bords_macro

    c += controler_implantation(session, projet)
    from tableau.db.depot_routage import controler_routage

    c += controler_routage(session, projet, sc)  # Pro Panel : routage des fils mémorisé (périmé, non routable, remplissage)
    from tableau.db import depot_topologie

    c += depot_topologie.controler_reseau(session, projet)  # topologie : chemin ou point de routage relié à rien
    c += depot_topologie.controler_routage(session, projet, sc)  # routage du réseau mémorisé (périmé, non routable)
    from tableau.db.depot_barres import controler_barres

    c += controler_barres(session, projet, sc)  # barres de phase : sans connexion, sans article
    from tableau.db.depot_fournitures import controler_fournitures

    c += controler_fournitures(session, projet)  # articles du projet sans appareil : article abandonné
    from tableau.db.depot_rapports import controler_decoupage, controler_rapports_integres

    c += controler_decoupage(session, projet)  # rapport découpé : appareils sans le repère, dans aucun bloc
    c += controler_rapports_integres(session, projet)  # rapports intégrés : cadre trop petit, formulaire absent
    from tableau.schemas.textes import constats_textes

    for page in sc.pages:
        c += controler_bords_macro(page)
        c += controler_coupures(page)  # point de coupure resté sans liaison (symbole déplacé ou supprimé)
        c += constats_textes(page, sc)  # textes qui se chevauchent ou qu'un trait traverse
    if filtrer:
        from tableau.db.controles import controles_du_projet

        controles, prealables = controles_du_projet(projet)
        return prealables + controles.appliquer(c)
    return c


def potentiels_du_projet(session: Session, projet: Projet, sc: SchemaCalcule | None = None) -> list[dict[str, Any]]:
    """Navigateur des potentiels (comme le « Potential-Navigator » d'EPLAN) : un potentiel par ligne,
    avec sa nature, son rôle, sa couleur, sa section, ses bornes et les pages où il passe, plus les
    points de définition de potentiel qui le nomment (pour y sauter dans l'éditeur)."""
    sc = sc or calculer_schema(session, projet)
    rangs = {pg.id: i for i, pg in enumerate(sc.pages)}
    definitions: dict[int, list[dict[str, Any]]] = {}
    for page in sc.pages:
        segs = sc.segments.get(page.id) or []
        for d in page.definitions:
            k = next((k for k, sg in enumerate(segs) if sg.contient(d.x, d.y)), None)
            p = sc.potentiel_segment.get((page.id, k)) if k is not None else None
            if p is not None:
                definitions.setdefault(p.numero, []).append(
                    {"id": str(d.id), "page": str(page.id), "nom_page": nom_page(page), "nom": d.nom})
    resultat: list[dict[str, Any]] = []
    for p in sc.resultat.potentiels:
        bornes, pages_vues = [], {}
        for b in p.bornes:
            page = sc.pages[b.ordre[0]] if b.ordre and b.ordre[0] < len(sc.pages) else None
            if any(x["designation"] == b.designation for x in bornes):
                continue  # les deux côtés d'une borne de passage n'en font qu'une
            bornes.append({"designation": b.designation, "appareil": b.appareil, "source": b.source,
                           "page": str(page.id) if page is not None else None,
                           "nom_page": nom_page(page) if page is not None else None})
            if page is not None:
                pages_vues[page.id] = page
        for e in definitions.get(p.numero, []):
            pages_vues.setdefault(uuid.UUID(e["page"]), next(pg for pg in sc.pages if str(pg.id) == e["page"]))
        resultat.append({
            "numero": p.numero, "nom": p.libelle, "tension": p.tension, "nature": p.nature, "role": p.role,
            "couleur": p.couleur, "section": p.section, "sources": list(p.sources), "cles": list(p.cles),
            "bornes": bornes, "definitions": definitions.get(p.numero, []),
            "pages": [{"id": str(pg.id), "nom_page": nom_page(pg)}
                      for pg in sorted(pages_vues.values(), key=lambda x: rangs.get(x.id, 0))],
        })
    return resultat


CHAMPS_POTENTIEL = ("nom", "nature", "role", "tension", "couleur", "section")
"""Propriétés d'un potentiel écrites sur son point de définition (`role` : le type de potentiel d'EPLAN, L, N, PE…)."""


def potentiel_par_cle(sc: SchemaCalcule, cle) -> graphe.Potentiel:
    """Potentiel désigné par son numéro du navigateur (`3`, `P3`), son nom, ou la désignation d'une de ses bornes
    (`=A1+S01-K1:A1`, ou `-K1:A1` si elle est unique)."""
    texte = str(cle).strip()
    potentiels = sc.resultat.potentiels
    numero = texte[1:] if texte[:1] in ("P", "p") and texte[1:].isdigit() else texte
    if numero.isdigit():
        trouve = [p for p in potentiels if p.numero == int(numero)]
    else:
        trouve = [p for p in potentiels if p.libelle == texte] or [p for p in potentiels if texte in p.designations] \
            or [p for p in potentiels if any(d.endswith(texte) for d in p.designations)]
    if len(trouve) != 1:
        raise ErreurDepot(msg("refus.schemas.potentiel_par_cle", valeur=msg("refus.commun.ambigu") if trouve else msg("refus.commun.inconnu"), texte=texte))
    return trouve[0]


def definitions_du_potentiel(sc: SchemaCalcule, p: graphe.Potentiel) -> list[DefinitionPotentiel]:
    """Points de définition de potentiel posés sur les liaisons du potentiel, dans l'ordre des pages."""
    out = []
    for page in sc.pages:
        segs = sc.segments.get(page.id) or []
        for d in sorted(page.definitions, key=lambda d: (d.y, d.x)):
            k = next((k for k, sg in enumerate(segs) if sg.contient(d.x, d.y)), None)
            if k is not None and sc.potentiel_segment.get((page.id, k)) is p:
                out.append(d)
    return out


def modifier_potentiel(session: Session, projet: Projet, cle, **valeurs) -> list[DefinitionPotentiel]:
    """Modifie un potentiel depuis le navigateur des potentiels, comme EPLAN : les propriétés données (`nom`,
    `nature`, `role` ou `type`, `tension`, `couleur`, `section` ; vide : effacée) sont écrites sur **ses points de
    définition de potentiel** (tous, pour qu'ils ne se contredisent pas) ; sans point, un point est posé au milieu
    de sa première liaison. Un point qui ne porte plus rien est retiré. Retourne les points écrits."""
    if "type" in valeurs:
        valeurs.setdefault("role", valeurs.pop("type"))
    inconnus = set(valeurs) - set(CHAMPS_POTENTIEL)
    if inconnus:
        raise ErreurDepot(msg("refus.schemas.modifier_potentiel", liste=', '.join(CHAMPS_POTENTIEL), liste2=', '.join(sorted(inconnus))))
    lues: dict[str, Any] = {}
    for champ, v in valeurs.items():
        if champ == "section":
            if v in (None, ""):
                lues[champ] = None
            else:
                try:
                    lues[champ] = float(str(v).replace(",", "."))
                except ValueError:
                    raise ErreurDepot(msg("refus.schemas.modifier_potentiel.3")) from None
        else:
            v = None if v is None else str(v).strip() or None
            lues[champ] = v.upper() if v and champ in ("nature", "couleur") else v
    sc = calculer_schema(session, projet, nuages=False)
    p = potentiel_par_cle(sc, cle)
    points = definitions_du_potentiel(sc, p)
    if not points:
        if not any(v not in (None, "") for v in lues.values()):
            return []
        place = next(((page, sg) for page in sc.pages for k, sg in enumerate(sc.segments.get(page.id) or [])
                      if sc.potentiel_segment.get((page.id, k)) is p), None)
        if place is None:
            raise ErreurDepot(msg("refus.schemas.modifier_potentiel.2", libelle=p.libelle))
        page, sg = place
        verifier_schema(page)
        mx, my = sg.milieu  # sur la liaison même quand elle est coudée (milieu de son plus long tronçon)
        d = DefinitionPotentiel(page=page, x=round(mx, 4), y=round(my, 4))
        session.add(d)
        points = [d]
    ecrits = []
    for d in points:
        verifier_schema(d.page)
        futur = {c: lues.get(c, getattr(d, c)) for c in CHAMPS_POTENTIEL}
        _verifier_potentiel(projet, futur["nature"], futur["role"], futur["couleur"], futur["section"])
        for c, v in futur.items():
            setattr(d, c, v)
        if not any(v not in (None, "") for v in futur.values()):
            d.page.definitions.remove(d)
            session.delete(d)
            continue
        ecrits.append(d)
    session.flush()
    return ecrits


__all__ = [
    "CHAMPS_POTENTIEL", "SchemaCalcule", "ajouter_interruption", "partenaires_interruption", "ajouter_liaison", "ajouter_objet", "cadre", "calculer_schema",
    "cibles_liaison", "conducteurs_unifilaire", "couper_liaison", "lignes_qui_suivent", "constats_lignes_liaison", "controler_schema", "creer_page", "definir_liaison",
    "definir_potentiel", "deplacer", "deplacer_ligne_liaison", "dessiner_liaison", "liaisons_page", "origine_liaison", "regler_cibles",
    "regler_representation_noeud", "representation_noeud",
    "est_unifilaire", "lire_lien", "lire_textes", "modifier_texte", "regler_lien", "nom_page", "orientation_variante", "page_par_nom", "pages", "placer", "points_graphiques", "position_port",
    "modifier_potentiel", "potentiel_par_cle", "potentiels_du_projet", "regler_conducteurs",
    "representation_page", "segment_de", "symboles_page", "segments_page", "supprimer", "symboles_pour", "tourner", "verifier_schema",
    "verifier_variante",
]
