"""Câbles, comme dans EPLAN : définition de câble, conducteurs, traits sur les pages, affectation des
conducteurs aux connexions (« Kabel bearbeiten / Adern zuordnen »).

- Un **câble** est un appareil (`-W1`) dont la fonction principale est la **définition de câble**
  (type `definition_cable`) : elle porte l'article du câble. Ses **conducteurs** (types `conducteur`
  et `blindage`) viennent du modèle de fonctions de l'article : désignation = couleur ou numéro
  (`BK`, `1`, `GNYE`, `SH`), section dans `proprietes["section"]`. La **longueur** est une propriété
  du câble (`proprietes["longueur"]`, en m) : la nomenclature compte le câble en mètres.
- Sur une page, une **définition de câble** est un trait (souvent oblique) tracé en travers des
  liaisons (`DefinitionCable`) ; les connexions dont le chemin graphique passe par un segment coupé
  appartiennent au câble. Une connexion coupée sur deux pages (renvoi) reste une seule connexion.
- Un conducteur **qualifie** une connexion logique (il n'est pas une borne du graphe) : une affectation
  (`AffectationConducteur`) relie un conducteur aux deux points de connexion de la connexion. La
  couleur (désignation du conducteur) et la section du conducteur priment alors sur celles du point
  de définition de liaison et du potentiel.
- **Rôle d'un conducteur** (type de potentiel d'EPLAN) : `proprietes["role"]`, du modèle de fonctions de
  l'article (`role: N` sur le conducteur bleu d'un câble 5G) ; sans rôle, un conducteur vert-jaune (couleur
  du rôle PE du standard) a le rôle PE, le blindage le rôle SH. Le **rôle d'une connexion** est celui de son
  potentiel (PE aussi pour une broche PE de fiche). Un conducteur de rôle R ne va qu'à une connexion de
  rôle R ; une connexion de rôle R prend d'abord un conducteur de rôle R, à défaut un conducteur sans rôle
  (sauf le PE : il lui faut un conducteur PE). Contrôles : `cable.pe` (erreur), `cable.role`.
- **Affectation automatique** : les conducteurs libres vont aux connexions coupées non affectées, comme
  EPLAN (« Kabel bearbeiten / Adern zuordnen ») : vers une fiche du câble confectionné, le conducteur de son
  brochage ; vers une broche de fiche, le conducteur de même désignation ; puis dans l'**ordre
  d'affectation** du câble (`proprietes["ordre_affectation"]`) : `source` (défaut, comme EPLAN : groupées
  par appareil source, dans l'ordre de ses bornes ou de ses points de connexion), ou `trait` (ordre des
  croisements dans le sens du tracé, du début du trait vers sa fin, page après page).
- **Blindage dessiné** (Schirm d'EPLAN, `Blindage`) : un symbole de blindage en travers des liaisons du
  câble (elles appartiennent au câble, comme sous un trait) avec un **point de blindage** à un bout ; la
  liaison qui part du point de blindage, vers une borne ou un point au potentiel PE, est la connexion du
  blindage : le conducteur `blindage` lui est affecté sans saisie (`cable.blindage` : point non raccordé,
  potentiel autre que PE). Un blindage non dessiné s'affecte encore à la main.
- **Câble confectionné** (vorkonfektioniertes Kabel d'EPLAN) : l'article du câble liste ses fiches
  (`fiches: [{nom: X1, article: …}]`) et le brochage de ses conducteurs (`debut: X1:1`, `fin: X2:1`,
  Aderanfang / Aderende). À la création, les fiches sont créées depuis leurs articles et rattachées au câble
  (`Appareil.cable`, `fiche_cable`) ; l'affectation suit le brochage (`cable.brochage` sinon). Dans la
  nomenclature, le câble confectionné compte à la pièce et ses fiches ne comptent pas à part.
- **Fiches** : une connexion qui aboutit à une broche de fiche est coupée et affectée comme une connexion
  vers une borne. L'affectation automatique donne d'abord à une connexion vers une broche le conducteur
  libre de même désignation (conducteur 3 sur la broche 3, câble à conducteurs numérotés), puis procède
  dans l'ordre du trait ; le plan de câble montre la fiche et la broche à chaque bout.
- **Source et cible** du câble : les appareils au bout des connexions coupées, du côté haut (trait
  plutôt horizontal) ou gauche (trait plutôt vertical) du trait pour la source, de l'autre pour la cible.
- **Changement d'article** (« Kabel bearbeiten » d'EPLAN, `changer_article_cable`) : conducteurs repris par
  désignation ou envoyés au choix sur une position du nouvel article (`correspondances`, les flèches d'EPLAN) ; un
  câble confectionné garde, crée, retire ou détache ses fiches selon le nouvel article. `echanger_conducteurs`
  échange les connexions de deux conducteurs.
"""

from __future__ import annotations

import math
import uuid
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Literal

from sqlalchemy.orm import Session, object_session

from tableau.constats import avertissement, dans_la_langue, erreur, info, msg
from tableau.db import journal as _journal  # noqa: F401  (branche le journal automatique)
from tableau.db.depot import ErreurDepot
from tableau.db.depot_projets import _article, ajouter_appareil, moteur_projet
from tableau.db.projets import AffectationConducteur, Appareil, ArticleFonction, Fonction, PointConnexion, Projet, texte_structure
from tableau.db.schemas import DIRECTIONS, Blindage, DefinitionCable, Page
from tableau.schemas import graphe
from tableau.schemas.geometrie import aligner

TYPES_CONDUCTEUR = ("conducteur", "blindage")
MODES = ("manquants", "tout")
ORDRES = ("source", "trait", "broches")
"""Ordre d'affectation automatique : `source` (comme EPLAN, l'appareil source décide), `trait` (sens du tracé) ou
`broches` (ordre des broches de la fiche cible, réglage « Kabelverbindungen immer nach Steckerreihenfolge sortieren »)."""
RACCORDS = ("debut", "fin")
TOLERANCE = 0.01


# --- câble et conducteurs -----------------------------------------------------------------------


def est_cable(appareil: Appareil) -> bool:
    return any(f.type == "definition_cable" for f in appareil.fonctions)


def definition_de_cable(appareil: Appareil) -> Fonction:
    f = next((f for f in appareil.fonctions if f.type == "definition_cable"), None)
    if f is None:
        raise ErreurDepot(msg("refus.cables.definition_de_cable", repere=appareil.repere))
    return f


def conducteurs_de(appareil: Appareil) -> list[Fonction]:
    """Conducteurs et blindage, dans l'ordre du modèle de fonctions de l'article."""
    return sorted((f for f in appareil.fonctions if f.type in TYPES_CONDUCTEUR), key=lambda f: f.ordre)


def article_est_cable(article) -> bool:
    return any(g.definition.type == "definition_cable" for g in article.fonctions)


def lire_longueur(valeur: Any) -> float | None:
    """`12.5`, `"12,5"`, `"12,5 m"` → 12.5 ; illisible ou vide → None."""
    if valeur in (None, ""):
        return None
    if isinstance(valeur, (int, float)):
        v = float(valeur)
    else:
        texte = str(valeur).strip().removesuffix("m").strip().replace(",", ".")
        try:
            v = float(texte)
        except ValueError:
            return None
    return v if math.isfinite(v) else None  # `nan`, `inf` : illisibles


def article_est_confectionne(article) -> bool:
    """Câble confectionné : article de câble qui liste ses fiches (vorkonfektioniertes Kabel d'EPLAN)."""
    return bool(getattr(article, "fiches", None)) and article_est_cable(article)


def ordre_affectation(cable: Appareil) -> str:
    return cable.proprietes.get("ordre_affectation") or "source"


def pe_multiples(cable: Appareil) -> bool:
    """Plusieurs conducteurs PE admis (« Mehrere PE-Adern zulässig » d'EPLAN) : réglage du câble, sinon de son article,
    sinon vrai quand l'article a lui-même plusieurs conducteurs PE."""
    if "pe_multiples" in cable.proprietes:
        return bool(cable.proprietes["pe_multiples"])
    art = _article_du_cable(cable) if est_cable(cable) else None
    if art is not None and getattr(art, "pe_multiples", False):
        return True
    pe = couleurs_pe(moteur_projet(cable.projet))
    return sum(1 for f in conducteurs_de(cable) if f.type == "conducteur" and role_conducteur(f, pe) == "PE") > 1


def indice_paire(valeur: Any) -> str | None:
    """Indice de paire (Paarindex d'EPLAN) → groupe : la partie avant le point (`2.1` → `2`) ; vide → None."""
    if valeur in (None, ""):
        return None
    return str(valeur).split(".", 1)[0]


def blindage_externe(f: Fonction) -> bool:
    """Blindage de type de représentation « externe » (EPLAN) : relié aux deux bouts, sa connexion est externe."""
    return f.type == "blindage" and bool(f.proprietes.get("externe"))


def appareils_raccordes(objet: Appareil | Fonction) -> bool:
    """« Angeschlossene Geräte als Quelle und Ziel verwenden » d'EPLAN (propriété 20621), réglage d'un câble ou d'un
    blindage : la source et la cible sautent les broches et montrent les appareils raccordés au-delà de la fiche."""
    return bool(objet.proprietes.get("appareils_raccordes"))


def blindage_exterieur(f: Fonction, conducteurs: list[Fonction]) -> bool:
    """Blindage extérieur (global, autour de tous les conducteurs) : aucun conducteur du câble ne le cite comme son
    blindage de paire (`blinde_par`)."""
    return not any(g.proprietes.get("blinde_par") == f.designation for g in conducteurs if g is not f)


def _verifier_ordre(ordre: str | None) -> None:
    if ordre is not None and ordre not in ORDRES:
        raise ErreurDepot(msg("refus.cables.verifier_ordre", liste=', '.join(ORDRES)))


def creer_cable(session: Session, projet: Projet, article: str, identifiant: str | None = None,
                structure: str | Mapping[str, str] | None = None, longueur: float | str | None = None,
                libelle: Mapping[str, str] | str | None = None, ordre: str | None = None) -> Appareil:
    """Crée un câble depuis un article de câble : définition de câble (porte l'article) et conducteurs du
    modèle de fonctions. Sans identifiant, le prochain repère libre de la lettre de l'article (`-W1`).
    `ordre` : ordre d'affectation automatique (`source`, défaut, ou `trait`).

    Câble confectionné : ses fiches sont créées depuis leurs articles, dans la structure du câble, avec le
    prochain repère libre de fiche (`-X1`), et rattachées au câble ; sa longueur est celle de l'article."""
    art = _article(session, projet.profil, article)
    if not article_est_cable(art):
        raise ErreurDepot(msg("refus.cables.creer_cable", article=article))
    _verifier_ordre(ordre)
    proprietes: dict[str, Any] = {}
    if longueur not in (None, ""):
        valeur = lire_longueur(longueur)
        if valeur is None or valeur <= 0:
            raise ErreurDepot(msg("refus.cables.creer_cable.2", longueur=longueur))
        proprietes["longueur"] = valeur
    elif article_est_confectionne(art) and (g := art.attributs.get("longueur")) and g.get("valeur") is not None:
        proprietes["longueur"] = float(g["valeur"])
    if ordre is not None:
        proprietes["ordre_affectation"] = ordre
    w = ajouter_appareil(session, projet, identifiant, structure, article, libelle=libelle, proprietes=proprietes)
    _creer_fiches(session, w, art.fiches or [])
    return w


def _creer_fiches(session: Session, w: Appareil, fiches: list[Mapping[str, Any]]) -> list[Appareil]:
    """Fiches d'un câble confectionné, créées depuis leurs articles et rattachées au câble (`fiche_cable` : leur nom
    dans l'article), dans la structure du câble."""
    from tableau.db.depot_fiches import creer_fiche

    projet = w.projet
    reperage = moteur_projet(projet).reperage
    pris = {a.repere for a in projet.appareils}
    creees = []
    for x in fiches:
        # Repère subordonné au câble (`-W1-X1`, le « DT subordonné » d'EPLAN) si le standard l'admet et qu'il est libre.
        sous = reperage.sous_repere(w.identifiant, x["nom"])
        if sous is not None and texte_structure(w) + sous in pris:
            sous = None
        fiche = creer_fiche(session, projet, x["article"], identifiant=sous, structure=texte_structure(w))
        fiche.cable, fiche.fiche_cable = w, x["nom"]
        if sous is not None:
            fiche.repere_manuel = False
        creees.append(fiche)
    session.flush()
    return creees


INCHANGE: Any = object()


def modifier_cable(session: Session, cable: Appareil, ordre: str | None = None, pe_multiples: bool | None = None,
                   entree: Any = INCHANGE, longueur_exterieure: Any = INCHANGE, raccordes: bool | None = None,
                   section_alt: Any = INCHANGE, automatique: bool | None = None) -> None:
    """Règle l'ordre d'affectation automatique du câble (`source`, `trait` ou `broches`), plusieurs conducteurs PE admis
    (`pe_multiples`), et pour un câble vers le terrain son **entrée dans l'armoire** (`entree` : désignation d'un objet
    d'implantation `entree_cable` ou `decoupe`, d'une vue de face ou de côté ; plusieurs, séparées par `;`, pour un câble
    qui passe par plusieurs lieux de montage : une par bout dans un lieu, deux par lieu traversé ; vide : aucune) et sa
    **longueur extérieure** (m, hors des armoires, saisie ; vide : effacée). `raccordes` : « Angeschlossene Geräte als Quelle und Ziel verwenden » d'EPLAN, la source
    et la cible sautent les broches (`appareils_raccordes`). `section_alt` : section ou diamètre alternatif (`14 AWG`, voir
    `lire_section_alternative` ; vide : effacée). `automatique=False` : câble généré rendu manuel (« In manuelle Kabel
    umwandeln » d'EPLAN : la suppression des câbles automatiques le laisse) ; `True` le remarque automatique."""
    definition_de_cable(cable)
    _verifier_ordre(ordre)
    proprietes = dict(cable.proprietes)
    if ordre is not None:
        proprietes["ordre_affectation"] = ordre
    if pe_multiples is not None:
        proprietes["pe_multiples"] = bool(pe_multiples)
    if entree is not INCHANGE:
        if entree in (None, ""):
            proprietes.pop("entree_armoire", None)
        else:
            liste = lire_entrees(entree)
            for e in liste:
                entree_par_designation(session, cable.projet, e)
            if len(set(liste)) != len(liste):
                raise ErreurDepot(msg("refus.cables.modifier_cable.entree_double", entree=";".join(liste)))
            if liste:
                proprietes["entree_armoire"] = ";".join(liste)
            else:
                proprietes.pop("entree_armoire", None)
    if longueur_exterieure is not INCHANGE:
        if longueur_exterieure in (None, ""):
            proprietes.pop("longueur_exterieure", None)
        else:
            proprietes["longueur_exterieure"] = verifier_longueur(longueur_exterieure)
    if raccordes is not None:
        if raccordes:
            proprietes["appareils_raccordes"] = True
        else:
            proprietes.pop("appareils_raccordes", None)
    if section_alt is not INCHANGE:
        _ecrire_section_alternative(proprietes, section_alt)
    if automatique is not None:
        if automatique:
            proprietes["automatique"] = True
        else:
            proprietes.pop("automatique", None)
    cable.proprietes = proprietes
    session.flush()


def lire_entrees(texte: Any) -> list[str]:
    """Entrées d'un câble saisies : désignations séparées par `;` (ou `,`), espaces retirés, vides ignorées."""
    return [e.strip() for e in str(texte or "").replace(",", ";").split(";") if e.strip()]


def entrees_du_cable(cable: Appareil | None) -> list[str]:
    """Entrées dans les armoires d'un câble vers le terrain (`entree_armoire`), dans l'ordre saisi."""
    return lire_entrees((cable.proprietes or {}).get("entree_armoire")) if cable is not None else []


TYPES_ENTREE = ("entree_cable", "decoupe")
"""Objets d'implantation par lesquels un câble vers le terrain entre dans l'armoire : entrée de câble (presse-étoupe,
plaque d'entrée) ou découpe d'une paroi."""


def entree_par_designation(session: Session, projet: Projet, designation: str):
    """Objet d'implantation d'entrée de câble du projet, par sa désignation (`E1`)."""
    from tableau.db.depot_implantation import _objets_du_projet

    o = next((o for o in _objets_du_projet(session, projet) if o.designation == designation and o.type in TYPES_ENTREE), None)
    if o is None:
        raise ErreurDepot(msg("refus.cables.entree_par_designation", designation=designation, liste=' ou '.join(TYPES_ENTREE)))
    return o


def verifier_longueur(valeur: Any) -> float:
    """Longueur de câble saisie (`12,5`, `"12,5 m"`) : nombre positif en m, sinon refus."""
    v = lire_longueur(valeur)
    if v is None or v <= 0:
        raise ErreurDepot(msg("refus.cables.verifier_longueur", valeur=valeur))
    return v


def regler_longueur(session: Session, cable: Appareil, longueur: Any) -> None:
    """Longueur du câble (m) ; vide : effacée. Saisie à la main : le routage ne la remplace plus (il signale l'écart) ;
    effacée, le prochain routage du lieu proposera la sienne (`tableau.db.depot_routage`)."""
    definition_de_cable(cable)
    proprietes = dict(cable.proprietes)
    proprietes.pop("longueur_routee", None)
    if longueur in (None, ""):
        proprietes.pop("longueur", None)
    else:
        proprietes["longueur"] = verifier_longueur(longueur)
    cable.proprietes = proprietes
    session.flush()


UNITE_SECTION_ALTERNATIVE = "AWG"
"""Unité par défaut de la section alternative (un nombre saisi seul : `14` → `14 AWG`)."""


def lire_section_alternative(valeur: Any) -> tuple[str, str] | None:
    """Section ou diamètre alternatif saisi (« Alternativer Querschnitt / Durchmesser » d'EPLAN) : `14 AWG`, `AWG 14`,
    `250 kcmil`, `1/0 AWG`, `0,8 mm` → (valeur, unité) ; un nombre seul prend l'unité AWG ; vide → None ; illisible :
    refus. La valeur reste un texte (`1/0`, `4/0` en AWG), l'unité est libre (AWG, kcmil, mm…)."""
    if valeur in (None, ""):
        return None
    morceaux = str(valeur).replace(" ", " ").split()
    if not morceaux or len(morceaux) > 2:
        raise ErreurDepot(msg("refus.cables.section_alternative", valeur=valeur))
    if len(morceaux) == 1:  # `14AWG`, `14`
        texte = morceaux[0]
        i = len(texte)
        while i and not (texte[i - 1].isdigit() or texte[i - 1] in "/.,"):
            i -= 1
        morceaux = [texte[:i], texte[i:]] if texte[i:] else [texte]
    if len(morceaux) == 2 and not any(ch.isdigit() for ch in morceaux[0]):
        morceaux.reverse()  # `AWG 14`
    nombre, unite = morceaux[0].replace(",", "."), morceaux[1] if len(morceaux) == 2 else UNITE_SECTION_ALTERNATIVE
    if not nombre or not any(ch.isdigit() for ch in nombre) or any(not (ch.isdigit() or ch in "/.") for ch in nombre) \
            or any(ch.isdigit() for ch in unite) or len(unite) > 20:
        raise ErreurDepot(msg("refus.cables.section_alternative", valeur=valeur))
    return nombre, unite


def texte_section_alternative(valeur: Any) -> str | None:
    """Section alternative saisie, normalisée en un texte `valeur unité` (`AWG 14` → `14 AWG`) ; vide → None. Forme
    gardée au point de définition de liaison (colonne `section_alternative`)."""
    lu = lire_section_alternative(valeur)
    return None if lu is None else f"{lu[0]} {lu[1]}"


def section_alternative(objet: Appareil | Fonction) -> dict[str, str] | None:
    """Section alternative d'un câble ou d'un conducteur : `valeur`, `unite` et `texte` (`14 AWG`), ou None."""
    p = objet.proprietes or {}
    if p.get("section_alternative") in (None, ""):
        return None
    valeur, unite = str(p["section_alternative"]), str(p.get("section_alternative_unite") or UNITE_SECTION_ALTERNATIVE)
    return {"valeur": valeur, "unite": unite, "texte": f"{valeur} {unite}"}


def _ecrire_section_alternative(proprietes: dict[str, Any], valeur: Any) -> None:
    lu = lire_section_alternative(valeur)
    proprietes.pop("section_alternative", None)
    proprietes.pop("section_alternative_unite", None)
    if lu is not None:
        proprietes["section_alternative"], proprietes["section_alternative_unite"] = lu


def regler_conducteur(session: Session, conducteur: Fonction, section_alt: Any = INCHANGE) -> None:
    """Réglages d'un conducteur de câble saisis à la main : sa **section alternative** (`14 AWG` ; vide : effacée), comme
    la section ou le diamètre alternatif d'EPLAN, hors gestion des articles (le changement d'article la garde)."""
    if conducteur.type not in TYPES_CONDUCTEUR:
        raise ErreurDepot(msg("refus.cables.conducteur_attendu", repere=conducteur.repere))
    if section_alt is not INCHANGE:
        proprietes = dict(conducteur.proprietes)
        _ecrire_section_alternative(proprietes, section_alt)
        conducteur.proprietes = proprietes
    session.flush()


PROPRIETES_MODELE = ("section", "role", "paire", "blinde_par", "debut", "fin")
"""Propriétés d'un conducteur tirées du modèle de fonctions de l'article (brochage d'un câble confectionné compris) :
réécrites au changement d'article, comme « Kabelverbindungen zuordnen / Alle neu zuordnen » d'EPLAN."""

ROLES_FIXES = ("PE", "SH")
"""Rôles qu'un conducteur affecté ne quitte pas quand on le réaffecte à la main (EPLAN : un conducteur PE ou un blindage
ne va pas sur une position d'un autre type de potentiel)."""


def _conducteur_utilise(f: Fonction) -> bool:
    """Conducteur posé : affecté à une connexion, ou blindage dessiné (EPLAN : une connexion placée ne se supprime pas)."""
    return f.affectation is not None or bool(f.blindages)


def _texte_conducteur(cable: Appareil, f: Fonction) -> str:
    texte = f"{cable.repere}:{f.designation or f.nom}"
    return texte + (f" ({f.affectation.texte})" if f.affectation is not None and f.affectation.texte else "")


def role_modele(g, pe: set[str]) -> str | None:
    """Rôle d'un conducteur du modèle de fonctions d'un article, comme `role_conducteur` d'un conducteur posé."""
    if g.role:
        return str(g.role)
    if g.definition.type == "blindage":
        return "SH"
    return "PE" if g.designation in pe else None


def _article_de_fiche(fiche: Appareil) -> str | None:
    return next((af.article.cle for g in fiche.fonctions if g.type == "definition_fiche" for af in g.articles), None)


def _fiche_posee(fiche: Appareil) -> bool:
    """Fiche dessinée (une broche ou sa définition représentée) ou enfichée : elle ne se retire pas d'elle-même."""
    return (any(f.representations for f in fiche.fonctions) or fiche.fiche_appariee_id is not None
            or bool(fiche.fiches_males))


def _plan_article(cable: Appareil, article, correspondances: Mapping[str, str] | None = None):
    """Plan du changement d'article (voir `verifier_article_cable`) : rapport, conducteurs (conducteur, clé du modèle ou
    None, action `repris`, `hors_article` ou `retire`) et fiches (à retirer, à détacher, à créer)."""
    if not article_est_cable(article):
        raise ErreurDepot(msg("refus.cables.plan_article", cle=article.cle))
    ancien = _article_du_cable(cable)
    pe = couleurs_pe(moteur_projet(cable.projet))
    modele = {g.designation or g.nom: g for g in article.fonctions if g.definition.type in TYPES_CONDUCTEUR}
    conducteurs = conducteurs_de(cable)
    corr = {str(k): str(v) for k, v in (correspondances or {}).items() if v not in (None, "")}
    existants = {f.designation or f.nom for f in conducteurs}
    if inconnus := [k for k in corr if k not in existants]:
        raise ErreurDepot(msg("refus.cables.plan_article.2", repere=cable.repere, liste=', '.join(inconnus)))
    if inconnus := [v for v in corr.values() if v not in modele]:
        raise ErreurDepot(msg("refus.cables.plan_article.3", cle=article.cle, liste=', '.join(inconnus), liste2=' '.join(modele)))
    if doubles := sorted({v for v in corr.values() if list(corr.values()).count(v) > 1}):
        raise ErreurDepot(msg("refus.cables.plan_article.4", liste=', '.join(doubles)))
    pris_par_correspondance = set(corr.values())
    rapport: dict[str, Any] = {"cable": cable.repere, "avant": ancien.cle if ancien is not None else None, "apres": article.cle,
                               "repris": [], "renommes": [], "crees": [], "retires": [], "hors_article": [], "conflits": [],
                               "fiches_reprises": [], "fiches_creees": [], "fiches_retirees": [], "fiches_detachees": [],
                               "longueur": None}
    plan: list[tuple[Fonction, str | None, str]] = []
    vus: set[str] = set()
    for f in conducteurs:
        cle = f.designation or f.nom
        cible = corr[cle] if cle in corr else (cle if cle not in pris_par_correspondance else None)
        g = modele.get(cible) if cible is not None and cible not in vus else None
        if g is not None and g.definition.type == f.type and len(g.points) == len(f.points):
            rf, rg = role_conducteur(f, pe), role_modele(g, pe)
            if cible != cle and _conducteur_utilise(f) and rf != rg and (rf in ROLES_FIXES or rg in ROLES_FIXES):
                rapport["conflits"].append(f"{_texte_conducteur(cable, f)} : rôle {rf or '—'}, la position {cible} de l'article "
                                           f"{article.cle} a le rôle {rg or '—'}")
                continue
            vus.add(cible)
            if cible != cle:  # réaffecté : compté une fois, sous « réaffectés » (pas aussi sous « repris »)
                rapport["renommes"].append(f"{cle} → {cible}")
            else:
                rapport["repris"].append(cible)
            plan.append((f, cible, "repris"))
        elif g is not None and _conducteur_utilise(f):
            rapport["conflits"].append(f"{_texte_conducteur(cable, f)} : le conducteur {cible} de l'article {article.cle} n'a pas "
                                       "la même forme (type ou nombre de points)")
        elif _conducteur_utilise(f):
            rapport["hors_article"].append(_texte_conducteur(cable, f))
            plan.append((f, None, "hors_article"))
        else:
            rapport["retires"].append(cle)
            plan.append((f, None, "retire"))
    for f, _, action in plan:  # un conducteur gardé hors modèle ne garde pas une désignation donnée à un autre
        if action == "hors_article" and (f.designation or f.nom) in vus:
            rapport["conflits"].append(f"{_texte_conducteur(cable, f)} : sa position {f.designation or f.nom} va à un autre "
                                       "conducteur — le réaffecter aussi, ou le désaffecter")
    rapport["crees"] = [cle for cle in modele if cle not in vus]

    # Câble confectionné : les fiches suivent l'article (EPLAN : elles font partie de l'article du câble).
    nouvelles = {x["nom"]: x for x in (article.fiches or [])} if article_est_confectionne(article) else {}
    a_retirer, a_detacher, a_creer = [], [], []
    for x in sorted(cable.fiches_cable, key=lambda x: (x.fiche_cable or "", x.repere)):
        voulue = nouvelles.get(x.fiche_cable or "")
        if voulue is not None and _article_de_fiche(x) == voulue["article"]:
            rapport["fiches_reprises"].append(x.repere)
            continue
        if _fiche_posee(x):  # dessinée ou enfichée : gardée, détachée du câble (comme à la suppression du câble)
            a_detacher.append(x)
            rapport["fiches_detachees"].append(x.repere)
        else:
            a_retirer.append(x)
            rapport["fiches_retirees"].append(x.repere)
    gardees = {x.fiche_cable for x in cable.fiches_cable if x.repere in rapport["fiches_reprises"]}
    a_creer = [x for nom, x in nouvelles.items() if nom not in gardees]
    rapport["fiches_creees"] = [x["nom"] for x in a_creer]
    if article_est_confectionne(article) and (g := (article.attributs or {}).get("longueur")) and g.get("valeur") is not None:
        rapport["longueur"] = float(g["valeur"])  # longueur de l'article confectionné
    return rapport, plan, (a_retirer, a_detacher, a_creer)


def verifier_article_cable(cable: Appareil, article, correspondances: Mapping[str, str] | None = None) -> dict[str, Any]:
    """Ce que le changement d'article d'un câble fait aux conducteurs, calculé sans rien écrire, comme l'échange de
    l'article dans « Kabel bearbeiten » d'EPLAN : les conducteurs se **reprennent par désignation** (couleur ou numéro)
    et même type — ils gardent leur affectation et prennent section, rôle, indice de paire, blindage de paire et
    brochage du nouveau modèle ; les conducteurs du nouvel article qui manquent sont créés (libres) ; ceux que le nouvel
    article n'a pas sont retirés s'ils sont libres, gardés hors modèle s'ils sont affectés ou dessinés (EPLAN : une
    connexion placée reste, sans modèle de fonction ; contrôle `cable.hors_article`). Un conducteur affecté de même
    désignation mais d'un autre type ou d'un autre nombre de points ne peut pas être repris : conflit, rien ne s'écrira.

    **Réaffectation choisie** (les flèches de la liste des connexions de « Kabel bearbeiten » d'EPLAN) :
    `correspondances` `{conducteur du câble: conducteur du nouvel article}` envoie un conducteur, avec sa connexion, sur
    une autre position du modèle (`1` → `BK`) ; il en prend la désignation. Une position ne reçoit qu'un conducteur ; un
    conducteur PE ou un blindage affecté ne va pas sur une position d'un autre rôle, ni l'inverse (conflit), comme EPLAN.

    **Câble confectionné** (avant ou après) : ses fiches suivent l'article — gardées si le nouvel article a une fiche de
    même nom et de même article, créées si elles manquent, sinon retirées (ou détachées du câble, gardées, si elles sont
    dessinées ou enfichées) ; la longueur devient celle de l'article confectionné.

    Rapport : `cable`, `avant`, `apres`, `repris` (même désignation), `renommes` (réaffectés : `1 → BK`, comptés là
    seulement), `crees`, `retires`, `hors_article`, `conflits`,
    `fiches_reprises`, `fiches_creees`, `fiches_retirees`, `fiches_detachees`, `longueur`."""
    return _plan_article(cable, article, correspondances)[0]


def changer_article_cable(session: Session, cable: Appareil, article: str, appliquer: bool = True,
                          correspondances: Mapping[str, str] | None = None) -> dict[str, Any]:
    """Donne un autre article au câble, comme EPLAN (`verifier_article_cable` dit ce qui est repris, réaffecté, créé,
    retiré ou gardé hors modèle, et ce que deviennent les fiches d'un câble confectionné) : la définition de câble porte
    le nouvel article ; affectations des conducteurs repris et traits restent. Rien n'est écrit s'il y a un conflit
    (refusé avec la raison), ni si `appliquer` est faux ; le rapport dit `ecrit`."""
    from tableau.db.depot_projets import _fonctions_de_l_article, supprimer_appareil

    art = _article(session, cable.projet.profil, article)
    definition = definition_de_cable(cable)
    rapport, plan, (a_retirer, a_detacher, a_creer) = _plan_article(cable, art, correspondances)
    if rapport["conflits"]:
        raise ErreurDepot(msg("refus.cables.article_refuse", repere=cable.repere, cle=art.cle,
                              liste=" ; ".join(map(str, rapport["conflits"]))))
    rapport["ecrit"] = appliquer
    if not appliquer:
        return rapport
    modele = {g.designation or g.nom: g for g in art.fonctions if g.definition.type in TYPES_CONDUCTEUR}
    rang = {cle: i for i, cle in enumerate(g.designation or g.nom for g in art.fonctions)}
    modele_def = next(g for g in art.fonctions if g.definition.type == "definition_cable")
    definition.gabarit = modele_def
    definition.articles.clear()
    session.flush()
    definition.articles = [ArticleFonction(article=art, quantite=1, ordre=0)]
    garder_fin = 1 + len(art.fonctions)
    for f, cle, action in plan:
        if action == "repris":
            g = modele[cle]
            proprietes = {k: v for k, v in f.proprietes.items() if k not in PROPRIETES_MODELE}
            for k in PROPRIETES_MODELE:
                if getattr(g, k) is not None:
                    proprietes[k] = getattr(g, k)
            f.gabarit, f.definition, f.proprietes, f.nom = g, g.definition, proprietes, g.nom
            f.designation = g.designation or f.designation
            f.ordre = rang[cle]
            for pt, mp in zip(sorted(f.points, key=lambda p: p.ordre), sorted(g.points, key=lambda p: p.ordre)):
                pt.gabarit_point = mp
        elif action == "hors_article":  # gardé, sans modèle de fonction (contrôle `cable.hors_article`)
            f.gabarit = None
            for pt in f.points:
                pt.gabarit_point = None
            f.ordre, garder_fin = garder_fin, garder_fin + 1
        else:
            cable.fonctions.remove(f)  # conducteur libre que le nouvel article n'a pas : retiré
    session.flush()
    nouveaux = {f.gabarit.id: f for f in _fonctions_de_l_article(art) if f.gabarit is not None}
    for cle in rapport["crees"]:
        f = nouveaux[modele[cle].id]
        f.ordre = rang[cle]
        f.articles = []
        cable.fonctions.append(f)
    session.flush()
    for x in a_detacher:
        x.cable, x.fiche_cable = None, None
    for x in a_retirer:
        supprimer_appareil(session, x)
    session.flush()
    session.expire(cable, ["fiches_cable"])
    creees = _creer_fiches(session, cable, a_creer)
    rapport["fiches_creees"] = [x.repere for x in creees]
    if rapport["longueur"] is not None:
        proprietes = {k: v for k, v in cable.proprietes.items() if k != "longueur_routee"}
        cable.proprietes = {**proprietes, "longueur": rapport["longueur"]}
    session.flush()
    return rapport


def echanger_conducteurs(session: Session, a: Fonction, b: Fonction) -> None:
    """Échange les connexions de deux conducteurs d'un même câble, comme les flèches et l'échange de la liste des
    connexions de « Kabel bearbeiten » d'EPLAN : chacun prend la connexion de l'autre (un conducteur libre prend celle de
    l'autre, qui devient libre). Les affectations deviennent manuelles. Refusé : conducteurs de câbles différents, aucun
    des deux affecté, blindage raccordé par son point de blindage dessiné, conducteur dont le rôle ne convient pas à la
    connexion qu'il recevrait (PE, N, blindage…)."""
    for f in (a, b):
        if f.type not in TYPES_CONDUCTEUR:
            raise ErreurDepot(msg("refus.cables.echanger_conducteurs.4", repere=f.repere, nom=f.nom))
        if f.type == "blindage" and any(x.raccord for x in f.blindages):
            raise ErreurDepot(msg("refus.cables.echanger_conducteurs.5", repere=f.repere))
    if a.appareil_id != b.appareil_id:
        raise ErreurDepot(msg("refus.cables.echanger_conducteurs", repere=a.repere, repere2=b.repere))
    if a is b:
        raise ErreurDepot(msg("refus.cables.echanger_conducteurs.2"))
    if a.affectation is None and b.affectation is None:
        raise ErreurDepot(msg("refus.cables.echanger_conducteurs.3", repere=a.repere, repere2=b.repere))
    cable = a.appareil
    sc, cc = _calcul(session, cable)
    pe = couleurs_pe(moteur_projet(cable.projet))
    for f, autre in ((a, b), (b, a)):
        c = cc.affectations.get(autre.id)
        if autre.affectation is not None and c is not None and not convient(f, c, pe, sc):
            raise ErreurDepot(msg("refus.cables.echanger_conducteurs.6", repere=f.repere, valeur=role_conducteur(f, pe) or '—', texte=c.texte, valeur2=role_connexion(c, pe, sc) or msg("refus.commun.sans_role")))
    xa, xb = a.affectation, b.affectation
    if xa is not None and xb is not None:
        (xa.point_a_id, xa.point_b_id, xa.texte), (xb.point_a_id, xb.point_b_id, xb.texte) = (
            (xb.point_a_id, xb.point_b_id, xb.texte), (xa.point_a_id, xa.point_b_id, xa.texte))
        xa.automatique = xb.automatique = False
    else:
        x, vers = (xa, b) if xa is not None else (xb, a)
        texte, pa, pb = x.texte, x.point_a_id, x.point_b_id
        session.delete(x)
        session.flush()
        session.expire(a, ["affectation"])
        session.expire(b, ["affectation"])
        session.add(AffectationConducteur(conducteur=vers, point_a_id=pa, point_b_id=pb, texte=texte, automatique=False))
    session.flush()


def controler_hors_article(ap: Appareil, d: Fonction) -> list:
    """`cable.hors_article` : conducteur d'un câble que le modèle de fonctions de son article n'a pas (gardé, affecté,
    après un changement d'article ; EPLAN : connexion qui ne recouvre aucun modèle de fonction)."""
    art = next((af.article for af in d.articles), None)
    if art is None:
        return []
    modele = {g.designation or g.nom for g in art.fonctions if g.definition.type in TYPES_CONDUCTEUR}
    return [avertissement("cable.hors_article", msg("cable.hors_article", conducteur=f.designation or f.nom, article=art.cle),
                          ap.repere)
            for f in conducteurs_de(ap) if (f.designation or f.nom) not in modele]


def controler_cable(ap: Appareil) -> list:
    """Contrôles propres à un câble (vérifiables en ligne) : fiches d'un câble confectionné présentes, entrée dans
    l'armoire connue, conducteurs du modèle de fonctions de l'article."""
    d = next((f for f in ap.fonctions if f.type == "definition_cable"), None)
    if d is None:
        return []
    c = []
    if (liste := entrees_du_cable(ap)) and (session := object_session(ap)) is not None:
        from tableau.db.depot_implantation import _objets_du_projet

        connues = {o.designation for o in _objets_du_projet(session, ap.projet) if o.type in TYPES_ENTREE}
        c += [avertissement("cable.entree", msg("cable.entree", entree=e), ap.repere) for e in liste if e not in connues]
    c += controler_hors_article(ap, d)
    art = next((af.article for af in d.articles), None)
    if art is None or not article_est_confectionne(art):
        return c
    presentes = {f.fiche_cable for f in ap.fiches_cable}
    return c + [avertissement("cable.confection", msg("cable.confection", x=x['nom'], x2=x['article']), ap.repere)
                for x in art.fiches if x["nom"] not in presentes]


# --- rôles des conducteurs -------------------------------------------------------------------------


def role_conducteur(f: Fonction, pe: set[str]) -> str | None:
    """Rôle (type de potentiel d'EPLAN) : celui du modèle de fonctions, sinon PE pour un conducteur vert-jaune,
    SH pour le blindage ; None : conducteur sans rôle, qui va à toute connexion qui n'est pas PE."""
    if f.proprietes.get("role"):
        return str(f.proprietes["role"])
    if f.type == "blindage":
        return "SH"
    return "PE" if f.designation in pe else None


def role_connexion(c: graphe.Connexion, pe: set[str], sc=None) -> str | None:
    """Rôle d'une connexion : PE (potentiel PE, ou broche PE de fiche), sinon le rôle de son potentiel."""
    return "PE" if est_pe(c, pe, sc) else (c.potentiel.role or None)


def convient(f: Fonction, c: graphe.Connexion, pe: set[str], sc=None) -> bool:
    """Le conducteur peut-il porter la connexion ? Même rôle, ou conducteur sans rôle sur une connexion qui
    n'est pas PE."""
    rf, rc = role_conducteur(f, pe), role_connexion(c, pe, sc)
    if rf is None:
        return rc != "PE"
    return rf == rc


def _choisir(libres: list[Fonction], c: graphe.Connexion, pe: set[str], sc) -> Fonction | None:
    """Premier conducteur libre qui convient, ceux du rôle de la connexion d'abord."""
    rc = role_connexion(c, pe, sc)
    convenables = [f for f in libres if convient(f, c, pe, sc)]
    return next((f for f in convenables if role_conducteur(f, pe) == rc), None) or next(iter(convenables), None)


# --- traits de définition de câble et blindages ----------------------------------------------------


def _coordonnees(x1: float, y1: float, x2: float, y2: float) -> tuple[float, float, float, float]:
    x1, y1, x2, y2 = (aligner(v) for v in (x1, y1, x2, y2))
    if abs(x1 - x2) < TOLERANCE and abs(y1 - y2) < TOLERANCE:
        raise ErreurDepot(msg("refus.cables.coordonnees"))
    return x1, y1, x2, y2


def poser_cable(session: Session, page: Page, cable: Appareil, x1: float, y1: float, x2: float, y2: float) -> DefinitionCable:
    """Trace la définition de câble de `cable` sur la page, de (x1, y1) à (x2, y2), en travers des liaisons."""
    from tableau.db.depot_schemas import verifier_schema

    verifier_schema(page)
    if cable.projet_id != page.projet_id:
        raise ErreurDepot(msg("refus.cables.poser_cable", repere=cable.repere))
    f = definition_de_cable(cable)
    d = DefinitionCable(page=page, fonction=f, **dict(zip(("x1", "y1", "x2", "y2"), _coordonnees(x1, y1, x2, y2))))
    session.add(d)
    session.flush()
    _reimbriquer(session, page)
    return d


def _reimbriquer(session: Session, page: Page) -> None:
    """Un câble tracé dans une boîte noire s'y imbrique, comme EPLAN (`depot_boites_noires.imbriquer`)."""
    from tableau.db.depot_schemas import reimbriquer

    reimbriquer(session, page)


def point_de_blindage(f: Fonction):
    """Point de connexion du blindage (celui du point de blindage dessiné), ou None."""
    return next(iter(sorted(f.points, key=lambda pt: pt.ordre)), None)


def _verifier_raccord(raccord: str | None, direction: str | None) -> None:
    if raccord not in (None, *RACCORDS):
        raise ErreurDepot(msg("refus.cables.verifier_raccord", liste=', '.join(RACCORDS)))
    if direction is not None and direction not in DIRECTIONS:
        raise ErreurDepot(msg("refus.cables.verifier_raccord.2", liste=', '.join(DIRECTIONS)))


def blindage_par_nom(cable: Appareil, nom: str | None = None) -> Fonction:
    """Blindage du câble par son **nom** (sa désignation, `SH`, `SH1`), comme le nom de blindage d'EPLAN qui réunit les
    symboles d'un même blindage dessiné sur plusieurs pages ; sans nom, le seul blindage du câble, sinon son blindage
    extérieur."""
    definition_de_cable(cable)
    blindages = [f for f in conducteurs_de(cable) if f.type == "blindage"]
    if not blindages:
        raise ErreurDepot(msg("refus.cables.blindage_par_nom.2", repere=cable.repere))
    if nom:
        f = next((f for f in blindages if f.designation == nom), None)
        if f is None:
            raise ErreurDepot(msg("refus.cables.blindage_par_nom.3", repere=cable.repere, nom=nom, liste=', '.join(b.designation or '?' for b in blindages)))
        return f
    if len(blindages) == 1:
        return blindages[0]
    conducteurs = conducteurs_de(cable)
    exterieurs = [f for f in blindages if blindage_exterieur(f, conducteurs)]
    if len(exterieurs) == 1:
        return exterieurs[0]
    raise ErreurDepot(msg("refus.cables.blindage_par_nom", repere=cable.repere, liste=', '.join(b.designation or '?' for b in blindages)))


def poser_blindage(session: Session, page: Page, blindage: Fonction | Appareil, x1: float, y1: float, x2: float, y2: float,
                   raccord: str | None = "fin", direction: str = "bas", nom: str | None = None) -> Blindage:
    """Dessine le symbole de blindage du câble (ou de son conducteur `blindage`) de (x1, y1) à (x2, y2), en
    travers des liaisons, avec son point de blindage au bout `raccord` (`debut`, `fin` ou None) tourné vers
    `direction`. Le blindage reçoit son point de connexion (désigné comme lui, `SH`) s'il n'en a pas.

    `nom` : le blindage du câble (`SH1`) ; plusieurs symboles d'un même nom, sur une page ou plusieurs, sont le **même
    blindage** (blindage réparti, comme EPLAN) : chaque point de blindage raccordé porte le blindage (blindage relié aux
    deux bouts)."""
    from tableau.db.depot_schemas import verifier_schema

    verifier_schema(page)
    if isinstance(blindage, Appareil):
        f = blindage_par_nom(blindage, nom)
    else:
        f = blindage
        if f.type != "blindage":
            raise ErreurDepot(msg("refus.cables.poser_blindage.2", repere=f.repere, nom=f.nom))
    if f.appareil.projet_id != page.projet_id:
        raise ErreurDepot(msg("refus.cables.poser_blindage", repere=f.appareil.repere))
    _verifier_raccord(raccord, direction)
    if not f.points:
        f.points.append(PointConnexion(marquage=f.designation or "SH", point_logique="blindage", nature="pe", ordre=0))
    b = Blindage(page=page, fonction=f, raccord=raccord, direction=direction,
                 **dict(zip(("x1", "y1", "x2", "y2"), _coordonnees(x1, y1, x2, y2))))
    session.add(b)
    session.flush()
    _reimbriquer(session, page)
    return b


def regler_blindage(session: Session, b: Blindage, raccord: str | None | Literal[False] = False, direction: str | None = None,
                    externe: bool | None = None, raccordes: bool | None = None) -> None:
    """Change le bout qui porte le point de blindage (`debut`, `fin`, None : aucun) et sa direction. `externe` et
    `raccordes` sont des réglages du blindage (sa fonction, commune à tous ses symboles) : `regler_blindage_fonction`."""
    _verifier_raccord(None if raccord is False else raccord, direction)
    if raccord is not False:
        b.raccord = raccord
    if direction is not None:
        b.direction = direction
    regler_blindage_fonction(session, b.fonction, externe, raccordes)
    session.flush()


def regler_blindage_fonction(session: Session, f: Fonction, externe: bool | None = None, raccordes: bool | None = None) -> None:
    """Réglages d'un blindage, comme EPLAN : **type de représentation « externe »** (`externe` : un blindage relié aux
    deux bouts rend sa connexion externe, hors de la liste de liaisons, du navigateur des connexions et des contrôles,
    `blindage_externe`) et « Angeschlossene Geräte als Quelle und Ziel verwenden » (`raccordes`, comme le câble :
    `appareils_raccordes`, réglé pour le blindage seul). None : inchangé ; faux : retiré."""
    if f.type != "blindage":
        raise ErreurDepot(msg("refus.cables.regler_blindage_fonction", repere=f.repere, nom=f.nom))
    proprietes = dict(f.proprietes)
    for cle, v in (("externe", externe), ("appareils_raccordes", raccordes)):
        if v is not None:
            if v:
                proprietes[cle] = True
            else:
                proprietes.pop(cle, None)
    f.proprietes = proprietes
    session.flush()


def deplacer_trait(session: Session, d: DefinitionCable | Blindage, x1: float | None = None, y1: float | None = None,
                   x2: float | None = None, y2: float | None = None) -> None:
    """Change les extrémités du trait (ou du blindage) ; une extrémité non donnée reste en place."""
    d.x1, d.y1, d.x2, d.y2 = _coordonnees(*(v if v is not None else getattr(d, k)
                                           for k, v in (("x1", x1), ("y1", y1), ("x2", x2), ("y2", y2))))
    session.flush()
    _reimbriquer(session, d.page)


def translater_trait(session: Session, d: DefinitionCable | Blindage, x: float, y: float) -> None:
    """Déplace le trait entier : son début va en (x, y)."""
    dx, dy = aligner(x) - d.x1, aligner(y) - d.y1
    deplacer_trait(session, d, d.x1 + dx, d.y1 + dy, d.x2 + dx, d.y2 + dy)


# --- calcul ------------------------------------------------------------------------------------------


@dataclass
class Croisement:
    """Un segment de liaison coupé par un trait de câble."""

    x: float
    y: float
    rang: float
    """Position le long de l'axe principal du trait (x, ou y pour un trait plutôt vertical)."""
    segment: tuple[uuid.UUID, int]
    connexions: list[graphe.Connexion]


@dataclass
class CableCalcule:
    appareil: Appareil
    definition: Fonction
    conducteurs: list[Fonction]
    coupees: list[graphe.Connexion] = field(default_factory=list)
    """Connexions coupées par les traits (et les blindages) du câble, dans l'ordre des pages et des traits."""
    affectations: dict[uuid.UUID, graphe.Connexion | None] = field(default_factory=dict)
    """Conducteur → connexion affectée (None : la connexion n'existe plus)."""
    source_a: dict[graphe.Connexion, bool] = field(default_factory=dict)
    """Connexion coupée → le bout `a` est-il du côté source du trait ?"""
    sens_trait: dict[graphe.Connexion, tuple] = field(default_factory=dict)
    """Connexion coupée → rang dans le sens du tracé (page, trait, position du début vers la fin du trait)."""
    blindes: dict[uuid.UUID, list[graphe.Connexion]] = field(default_factory=dict)
    """Blindage dessiné → connexions de ses points de blindage (affectées sans saisie ; deux pour un blindage relié aux
    deux bouts, dessiné sur deux pages)."""

    @property
    def repere(self) -> str:
        return self.appareil.repere

    def conducteur_de(self, c: graphe.Connexion) -> Fonction | None:
        return next((f for f in self.conducteurs if self.affectations.get(f.id) is c
                     or any(x is c for x in self.blindes.get(f.id, []))), None)

    def bouts(self, c: graphe.Connexion) -> tuple[graphe.Borne, graphe.Borne]:
        """(côté source, côté cible) d'une connexion du câble."""
        return (c.a, c.b) if self.source_a.get(c, True) else (c.b, c.a)

    def appareils(self, cote: Literal["source", "cible"]) -> list[str]:
        vus: dict[str, None] = {}
        blindes = [x for liste in self.blindes.values() for x in liste]  # la liaison du point de blindage n'est ni source ni cible
        for c in [*self.coupees, *(x for x in self.affectations.values() if x is not None and all(x is not b for b in blindes))]:
            vus.setdefault(self.bouts(c)[0 if cote == "source" else 1].appareil)
        return list(vus)


def couleurs_pe(moteur) -> set[str]:
    """Couleurs du rôle PE dans les règles de conducteur du standard (vert-jaune à défaut)."""
    return {r.couleur for r in moteur.conducteurs.conducteurs.regles if r.role == "PE"} or {"GNYE"}


def est_pe(c: graphe.Connexion, pe: set[str], sc=None) -> bool:
    """Connexion de terre : potentiel PE (rôle ou couleur), ou bout sur une broche PE de fiche (avec `sc`)."""
    if c.potentiel.role == "PE" or (c.potentiel.couleur is not None and c.potentiel.couleur in pe):
        return True
    if sc is not None:
        from tableau.db.depot_fiches import est_broche_pe

        return any(est_broche_pe(sc.broches_points.get(b.id)) for b in (c.a, c.b))
    return False


def _intersection(d, sg) -> tuple[float, float] | None:
    """Point où le trait coupe le segment de liaison (hors de ses extrémités), ou None."""
    px, py, rx, ry = d.x1, d.y1, d.x2 - d.x1, d.y2 - d.y1
    qx, qy, sx, sy = sg.x1, sg.y1, sg.x2 - sg.x1, sg.y2 - sg.y1
    den = rx * sy - ry * sx
    if abs(den) < 1e-9:
        return None  # parallèles
    t = ((qx - px) * sy - (qy - py) * sx) / den
    u = ((qx - px) * ry - (qy - py) * rx) / den
    longueur = (sx * sx + sy * sy) ** 0.5
    marge = TOLERANCE / longueur if longueur else 1
    if not (-1e-9 <= t <= 1 + 1e-9 and marge < u < 1 - marge):
        return None
    return round(px + t * rx, 4), round(py + t * ry, 4)


def _horizontal(d) -> bool:
    """Trait plutôt horizontal (il coupe des liaisons verticales) ?"""
    return abs(d.x2 - d.x1) >= abs(d.y2 - d.y1)


def _cote(d, x: float, y: float) -> bool:
    """Le point est-il du côté source du trait (en haut d'un trait plutôt horizontal, à gauche sinon) ?"""
    if _horizontal(d):
        dx, dy = (d.x2 - d.x1, d.y2 - d.y1) if d.x2 >= d.x1 else (d.x1 - d.x2, d.y1 - d.y2)
        return dx * (y - d.y1) - dy * (x - d.x1) < 0
    dx, dy = (d.x2 - d.x1, d.y2 - d.y1) if d.y2 >= d.y1 else (d.x1 - d.x2, d.y1 - d.y2)
    return dx * (y - d.y1) - dy * (x - d.x1) > 0


def _bout_vers_a(sc, c: graphe.Connexion, seg: tuple[uuid.UUID, int]) -> tuple[float, float]:
    """Extrémité du segment coupé qui mène vers le bout `a` de la connexion (le long de son chemin)."""
    chemin = sc.chemins.get(c) or []
    sg = sc.segments[seg[0]][seg[1]]
    bouts = ((sg.x1, sg.y1), (sg.x2, sg.y2))
    i = chemin.index(seg) if seg in chemin else -1
    if i > 0 and chemin[i - 1][0] == seg[0]:
        sp = sc.segments[seg[0]][chemin[i - 1][1]]
        for b in bouts:
            if any(abs(b[0] - x) < TOLERANCE and abs(b[1] - y) < TOLERANCE for x, y in ((sp.x1, sp.y1), (sp.x2, sp.y2))):
                return b
    elif i > 0:  # on arrive d'une autre page par une interruption
        return bouts[0] if isinstance(sg.a, tuple) and sg.a[0] == "interruption" else bouts[1]
    elif i == 0:
        ports = set(sc.ports_du_point.get(c.a.id, []))
        return bouts[0] if sg.a in ports else bouts[1]
    return bouts[0]


def broche_du_cable(sc, borne: graphe.Borne, cable: Appareil) -> str | None:
    """`X1:3` quand le bout est une broche d'une fiche du câble confectionné `cable`, sinon None."""
    f = sc.broches_points.get(borne.id)
    if f is None or f.appareil.cable_id != cable.id or not f.appareil.fiche_cable or not f.designation:
        return None
    return f"{f.appareil.fiche_cable}:{f.designation}"


def brochage(f: Fonction) -> list[str]:
    """Broches du conducteur dans l'article du câble confectionné (`X1:1`, `X2:1`)."""
    return [v for k in ("debut", "fin") if (v := f.proprietes.get(k))]


def calculer_cables(sc, moteur, ou) -> None:
    """Câbles du schéma calculé : connexions coupées, conducteurs affectés, blindages dessinés, constats.
    Appelé par `calculer_schema` ; remplit `sc.cables`, `sc.croisements` et les champs câble des connexions."""
    pe = couleurs_pe(moteur)
    par_points = {frozenset((c.a.id, c.b.id)): c for c in sc.resultat.connexions}
    cables: dict[uuid.UUID, CableCalcule] = {}
    for ap in sorted(sc.projet.appareils, key=lambda a: a.repere):
        if sc.cables_retenus is not None and ap.id not in sc.cables_retenus:
            continue  # calcul restreint de la vérification en ligne
        d = next((f for f in ap.fonctions if f.type == "definition_cable"), None)
        if d is not None:
            cables[ap.id] = CableCalcule(ap, d, conducteurs_de(ap))
    sc.cables = cables
    if not cables:
        return

    # Traits et blindages : segments coupés, dans l'ordre des pages puis du trait.
    proprietaire: dict[graphe.Connexion, CableCalcule] = {}
    for ip, page in enumerate(sc.pages):
        segments = sc.segments.get(page.id, [])
        traits = [*sorted(page.definitions_cable, key=lambda d: (d.y1, d.x1)), *sorted(page.blindages, key=lambda d: (d.y1, d.x1))]
        for it, d in enumerate(traits):
            cc = cables.get(d.fonction.appareil_id)
            if cc is None:
                continue
            croisements: list[Croisement] = []
            for k, sg in enumerate(segments):
                p = _intersection(d, sg)
                if p is None:
                    continue
                connexions = sorted(sc.connexions_segment.get((page.id, k), []), key=lambda c: (c.a.ordre, c.b.ordre))
                croisements.append(Croisement(p[0], p[1], p[0] if _horizontal(d) else p[1], (page.id, k), connexions))
            croisements.sort(key=lambda x: x.rang)
            sc.croisements[d.id] = croisements
            if not croisements:
                if isinstance(d, Blindage):
                    sc.constats.append(avertissement("cable.blindage", msg("cable.blindage.blindage_hors",
                                                                           repere=cc.repere, designation=d.fonction.designation),
                                                     ou(page, d.x1)))
                else:
                    sc.constats.append(avertissement("cable.trait", msg("cable.trait", repere=cc.repere), ou(page, d.x1)))
            for x in croisements:
                for c in x.connexions:
                    autre = proprietaire.get(c)
                    if autre is not None and autre is not cc:
                        sc.constats.append(avertissement("cable.double", msg("cable.double.connexion_coupee",
                                                                             repere=autre.repere, repere2=cc.repere), c.texte))
                        continue
                    if c in cc.source_a:
                        continue
                    proprietaire[c] = cc
                    cc.coupees.append(c)
                    cc.sens_trait[c] = (ip, it, (x.x - d.x1) * (d.x2 - d.x1) + (x.y - d.y1) * (d.y2 - d.y1))
                    bx, by = _bout_vers_a(sc, c, x.segment)
                    cc.source_a[c] = _cote(d, bx, by)

    # Points de blindage dessinés : la connexion qui part du point est celle du blindage.
    par_point: dict[uuid.UUID, list[graphe.Connexion]] = {}
    for c in sc.resultat.connexions:
        if c.type != "pont":
            par_point.setdefault(c.a.id, []).append(c)
            par_point.setdefault(c.b.id, []).append(c)
    for cc in cables.values():
        for f in cc.conducteurs:
            dessines = [b for b in f.blindages if b.raccord] if f.type == "blindage" else []
            if not dessines:
                continue
            pt = point_de_blindage(f)
            conns = par_point.get(pt.id, []) if pt is not None else []
            if not conns:
                b = dessines[0]
                sc.constats.append(avertissement("cable.blindage", msg("cable.blindage.point_blindage", repere=cc.repere, designation=f.designation),
                                                 ou(b.page, b.point[0])))
                continue
            cc.blindes[f.id] = conns[:len(dessines)]  # blindage réparti : un point de blindage par symbole raccordé
            for c in cc.blindes[f.id]:
                cc.source_a[c] = c.a.id == pt.id
            if blindage_externe(f) and len(cc.blindes[f.id]) > 1:
                sc.connexions_externes.update(cc.blindes[f.id])  # EPLAN : relié aux deux bouts, la connexion devient externe

    # Affectations.
    for cc in cables.values():
        for c in cc.coupees:
            c.cable = cc.repere
        roles = {r for f in cc.conducteurs if f.type == "conducteur" and (r := role_conducteur(f, pe)) not in (None, "PE")}
        for f in cc.conducteurs:
            designation = f"{cc.repere}:{f.designation}"
            if f.id in cc.blindes:
                c = cc.blindes[f.id][0]
                for autre in cc.blindes[f.id][1:]:  # autre bout du blindage réparti : même conducteur
                    if autre.conducteur is None:
                        autre.cable, autre.conducteur, autre.couleur_conducteur = cc.repere, f.designation, f.designation
            else:
                a = f.affectation
                if a is None:
                    continue
                c = par_points.get(a.points)
                if c is None:
                    cc.affectations[f.id] = None
                    sc.constats.append(avertissement("cable.orpheline", msg("cable.orpheline", designation=f.designation, texte=a.texte),
                                                     cc.repere))
                    continue
            cc.affectations[f.id] = c
            if c.conducteur is not None:
                sc.constats.append(avertissement("cable.double", msg("cable.double.connexion_portee",
                                                                     cable=c.cable, conducteur=c.conducteur, designation=designation), c.texte))
                continue
            if c not in cc.source_a:
                sc.constats.append(avertissement("cable.hors_cable", msg("cable.hors_cable", designation=f.designation), c.texte))
                cc.source_a[c] = True
            c.cable, c.conducteur = cc.repere, f.designation
            c.couleur_conducteur = f.designation  # « couleur/numéro » du conducteur, comme EPLAN
            section = f.proprietes.get("section")
            c.section_conducteur = float(section) if section is not None else None
            demandee = c.section_demandee
            if c.section_conducteur is not None and demandee is not None and c.section_conducteur < demandee - 1e-9:
                sc.constats.append(avertissement("cable.section", msg("cable.section",
                                                                      designation=designation, section_conducteur=c.section_conducteur, demandee=demandee), c.texte))
            if f.type == "blindage":
                if f.id in cc.blindes and not est_pe(c, pe, sc) and c not in sc.connexions_externes:
                    sc.constats.append(avertissement("cable.blindage", msg("cable.blindage.blindage_relie",
                                                                           designation=designation, libelle=c.potentiel.libelle), c.texte))
                continue
            rf, rc = role_conducteur(f, pe), role_connexion(c, pe, sc)
            if rc == "PE" and rf != "PE":
                sc.constats.append(erreur("cable.pe", msg("cable.pe.connexion_pe", designation=designation, liste=', '.join(sorted(pe))),
                                          c.texte))
            elif rf == "PE" and rc != "PE":
                sc.constats.append(avertissement("cable.pe", msg("cable.pe.conducteur_reserve",
                                                                 designation=designation, libelle=c.potentiel.libelle), c.texte))
            elif rf is not None and rf != rc:
                sc.constats.append(avertissement("cable.role", msg("cable.role.conducteur_reserve",
                                                                   designation=designation, rf=rf, libelle=c.potentiel.libelle), c.texte))
            elif rf is None and rc in roles:
                sc.constats.append(avertissement("cable.role", msg("cable.role.connexion_conducteur",
                                                                   rc=rc, designation=designation, repere=cc.repere), c.texte))
            if brochage(f) or any(brochage(g) for g in cc.conducteurs):
                for bout in (c.a, c.b):
                    broche = broche_du_cable(sc, bout, cc.appareil)
                    if broche is not None and broche not in brochage(f):
                        sc.constats.append(erreur("cable.brochage", msg("cable.brochage",
                                                                        designation=designation, broche=broche, valeur=' → '.join(brochage(f)) or msg("commun.aucun")), c.texte))

        sc.constats += _controler_paires_blindages(sc, cc, pe)

        # Connexions coupées sans conducteur.
        libres = [f for f in cc.conducteurs if f.type == "conducteur" and f.id not in cc.affectations]
        for c in cc.coupees:
            if c.conducteur is not None or c in sc.connexions_externes:  # connexion externe : hors des contrôles (EPLAN)
                continue
            nombre = sum(1 for f in libres if convient(f, c, pe, sc))
            if nombre:
                sc.constats.append(info("cable.non_affecte", msg("cable.non_affecte", repere=cc.repere, nombre=nombre), c.texte))
            else:
                cle = "cable.conducteur_manquant.pe" if est_pe(c, pe, sc) else "cable.conducteur_manquant"
                sc.constats.append(avertissement("cable.conducteur_manquant", msg(cle, repere=cc.repere, n=len(cc.conducteurs)), c.texte))
        sc.constats += controler_cable(cc.appareil)


def _controler_paires_blindages(sc, cc: CableCalcule, pe: set[str]) -> list:
    """Paires, blindages de paire et PE multiples d'un câble calculé :

    - `cable.pe_multiples` (message 003013 d'EPLAN, « Mehrere PE-Adern geschnitten ») : plus d'une connexion PE coupée
      par un câble qui n'admet pas plusieurs conducteurs PE ;
    - `cable.paire` : connexions de même indice de paire portées par des conducteurs de paires différentes (ou sans
      paire), conducteurs d'une même paire sur des connexions d'indices différents (paire séparée) ;
    - `cable.blindage_paire` : symbole d'un blindage de paire en travers d'une connexion dont le conducteur n'est pas
      dans ce blindage."""
    c = []
    connexions_pe = [x for x in cc.coupees if est_pe(x, pe, sc)]
    if len(connexions_pe) > 1 and not pe_multiples(cc.appareil):
        c.append(avertissement("cable.pe_multiples", msg("cable.pe_multiples", repere=cc.repere, n=len(connexions_pe)), cc.repere))
    porteur = {x: f for f in cc.conducteurs if (x := cc.affectations.get(f.id)) is not None}
    groupes: dict[str, list[graphe.Connexion]] = {}
    for x in cc.coupees:
        if (k := indice_paire(getattr(x, "paire", None))) is not None:
            groupes.setdefault(k, []).append(x)
    for k, cs in groupes.items():
        paires = {indice_paire(porteur[x].proprietes.get("paire")) for x in cs if x in porteur}
        if len(cs) > 1 and (len(paires) > 1 or None in paires):
            c.append(avertissement("cable.paire", msg("cable.paire.connexions", repere=cc.repere, paire=k,
                                                      liste=", ".join(porteur[x].designation or "?" for x in cs if x in porteur)), cc.repere))
    par_paire: dict[str, set[str]] = {}
    for x, f in porteur.items():
        if (k := indice_paire(f.proprietes.get("paire"))) is not None and (kx := indice_paire(getattr(x, "paire", None))) is not None:
            par_paire.setdefault(k, set()).add(kx)
    for k, indices in sorted(par_paire.items()):
        if len(indices) > 1:
            c.append(avertissement("cable.paire", msg("cable.paire.conducteurs", repere=cc.repere, paire=k,
                                                      liste=", ".join(sorted(indices))), cc.repere))
    for f in cc.conducteurs:
        if f.type != "blindage" or blindage_exterieur(f, cc.conducteurs):
            continue
        dedans = {g.id for g in cc.conducteurs if g.proprietes.get("blinde_par") == f.designation}
        for b in f.blindages:
            for cr in sc.croisements.get(b.id, []):
                for x in cr.connexions:
                    g = porteur.get(x)
                    if g is not None and g.type == "conducteur" and g.id not in dedans:
                        c.append(avertissement("cable.blindage_paire", msg("cable.blindage_paire", designation=f"{cc.repere}:{g.designation}",
                                                                           blindage=f.designation), x.texte))
    return c


# --- affectation des conducteurs ------------------------------------------------------------------


def _calcul(session: Session, cable: Appareil):
    from tableau.db.depot_schemas import calculer_schema

    sc = calculer_schema(session, cable.projet)
    return sc, sc.cables[cable.id]


def _affecter(session: Session, f: Fonction, c: graphe.Connexion, automatique: bool) -> AffectationConducteur:
    if f.affectation is not None:
        session.delete(f.affectation)
        session.flush()
        session.expire(f, ["affectation"])
    a = AffectationConducteur(conducteur=f, point_a_id=c.a.id, point_b_id=c.b.id, texte=c.texte, automatique=automatique)
    session.add(a)
    session.flush()
    return a


def _ordonner(cc: CableCalcule, connexions: list[graphe.Connexion], ordre: str, sc=None) -> list[graphe.Connexion]:
    """Connexions dans l'ordre d'affectation. `source` (comme EPLAN) : groupées par appareil source (dans
    l'ordre où le trait les rencontre), puis dans l'ordre des bornes ou des points de connexion de l'appareil
    source ; `trait` : dans le sens du tracé, du début du trait vers sa fin ; `broches` : vers une fiche, dans
    l'ordre de ses broches (fiche cible d'abord), le reste dans l'ordre `source`."""
    if ordre == "trait":
        return sorted(connexions, key=lambda c: cc.sens_trait.get(c, (0, 0, 0)))
    if ordre == "broches" and sc is not None:
        # Ordre des broches de la fiche cible (EPLAN : « Kabelverbindungen immer nach Steckerreihenfolge sortieren ») :
        # connexions vers une fiche groupées par fiche, dans l'ordre de ses broches ; les autres ensuite, ordre `source`.
        par_source = _ordonner(cc, connexions, "source")
        fiches: dict[uuid.UUID, int] = {}

        def broche(c: graphe.Connexion):
            for bout in (cc.bouts(c)[1], cc.bouts(c)[0]):
                if (b := sc.broches_points.get(bout.id)) is not None:
                    return b
            return None

        for c in par_source:
            if (b := broche(c)) is not None:
                fiches.setdefault(b.appareil_id, len(fiches))
        rang = {c: i for i, c in enumerate(par_source)}

        def cle_broche(c: graphe.Connexion):
            b = broche(c)
            if b is None:
                return (1, 0, 0, rang[c])
            return (0, fiches[b.appareil_id], b.ordre, rang[c])

        return sorted(connexions, key=cle_broche)
    rang_point: dict[uuid.UUID, tuple[int, int]] = {}
    for ap in cc.appareil.projet.appareils:
        for f in ap.fonctions:
            for pt in f.points:
                rang_point[pt.id] = (f.ordre, pt.ordre)
    groupes: dict[str, int] = {}
    for c in cc.coupees:
        groupes.setdefault(cc.bouts(c)[0].appareil, len(groupes))
    rang = {c: i for i, c in enumerate(cc.coupees)}

    def cle(c: graphe.Connexion):
        source = cc.bouts(c)[0]
        return groupes.get(source.appareil, len(groupes)), rang_point.get(source.id, (0, 0)), rang.get(c, 0)

    return sorted(connexions, key=cle)


def affecter_conducteurs(session: Session, cable: Appareil, mode: Literal["manquants", "tout"] = "manquants",
                         ordre: str | None = None) -> list[AffectationConducteur]:
    """Affectation automatique, comme EPLAN : chaque connexion coupée sans conducteur reçoit le premier
    conducteur libre qui convient (même rôle : vert-jaune pour une connexion PE, bleu N pour une connexion
    N…). D'abord, vers une fiche du câble confectionné, le conducteur de son brochage ; vers une broche de
    fiche, le conducteur de même désignation ; puis dans l'ordre d'affectation (`ordre`, à défaut celui du
    câble : `source` ou `trait`). `tout` retire d'abord les affectations automatiques ; les affectations
    manuelles restent."""
    if mode not in MODES:
        raise ErreurDepot(msg("refus.cables.affecter_conducteurs", liste=', '.join(MODES)))
    _verifier_ordre(ordre)
    definition_de_cable(cable)
    if mode == "tout":
        for f in conducteurs_de(cable):
            if f.affectation is not None and f.affectation.automatique:
                session.delete(f.affectation)
        session.flush()
        for f in conducteurs_de(cable):
            session.expire(f, ["affectation"])
    sc, cc = _calcul(session, cable)
    pe = couleurs_pe(moteur_projet(cable.projet))
    libres = [f for f in cc.conducteurs if f.type == "conducteur" and f.affectation is None]
    a_faire = _ordonner(cc, [c for c in cc.coupees if c.conducteur is None], ordre or ordre_affectation(cable), sc)
    choix: dict[graphe.Connexion, Fonction] = {}

    def prendre(c: graphe.Connexion, f: Fonction | None) -> None:
        if f is not None and c not in choix:
            libres.remove(f)
            choix[c] = f

    # Câble confectionné : le brochage de l'article.
    for c in a_faire:
        broches = [b for bout in (c.a, c.b) if (b := broche_du_cable(sc, bout, cable)) is not None]
        prendre(c, next((f for f in libres if broches and set(broches) <= set(brochage(f))), None))
    # Vers une broche de fiche, le conducteur de même désignation que la broche.
    for c in a_faire:
        broches = [b.designation for bout in (c.a, c.b) if (b := sc.broches_points.get(bout.id)) is not None and b.designation]
        prendre(c, next((f for d in broches for f in libres if f.designation == d and convient(f, c, pe, sc)), None))
    # Paires (Paarindex) : les connexions de même indice de paire prennent les conducteurs d'une même paire libre.
    groupes: dict[str, list[graphe.Connexion]] = {}
    for c in a_faire:
        if c not in choix and (k := indice_paire(getattr(c, "paire", None))) is not None:
            groupes.setdefault(k, []).append(c)
    for cs in groupes.values():
        paires: dict[str, list[Fonction]] = {}
        for f in libres:
            if (k := indice_paire(f.proprietes.get("paire"))) is not None:
                paires.setdefault(k, []).append(f)
        for fs in paires.values():
            pris: list[Fonction] = []
            for c in cs:
                f = next((f for f in fs if f not in pris and convient(f, c, pe, sc)), None)
                if f is None:
                    break
                pris.append(f)
            if len(pris) == len(cs):
                for c, f in zip(cs, pris, strict=True):
                    prendre(c, f)
                break
    # Le reste dans l'ordre : les conducteurs libres se suivent, une paire torsadée reste ensemble.
    for c in a_faire:
        if c not in choix:
            prendre(c, _choisir(libres, c, pe, sc))  # rien qui convienne : constat `cable.conducteur_manquant`
    return [_affecter(session, choix[c], c, True) for c in a_faire if c in choix]


def connexion_par_designations(sc, de: str, vers: str) -> graphe.Connexion:
    """Connexion entre deux désignations (`=A1+S01-X1:1` ou `-X1:1` si c'est sans ambiguïté), dans un sens ou l'autre.
    Deux points de même désignation sur un appareil (deux `-G1:+`, comme EPLAN) se distinguent par leur rang :
    `-G1:+#2` est le second."""
    from sqlalchemy.orm import object_session

    from tableau.db.depot_schemas import rang_designation

    session = object_session(sc.projet)

    def va(b: graphe.Borne, texte: str) -> bool:
        texte, _, rang = texte.partition("#")
        if not (b.designation == texte or (texte.startswith("-") and b.designation.endswith(texte))):
            return False
        if not rang:
            return True
        pt = session.get(PointConnexion, b.id) if session is not None else None
        return pt is not None and rang.isdigit() and rang_designation(pt) == int(rang)

    trouvees = [c for c in sc.resultat.connexions if (va(c.a, de) and va(c.b, vers)) or (va(c.a, vers) and va(c.b, de))]
    if len(trouvees) != 1:
        doubles = "" if not trouvees or "#" in de + vers else " (désignations de point en double : préciser le rang, `-G1:+#2`)"
        raise ErreurDepot(msg("refus.cables.connexion_par_designations", valeur=msg("refus.commun.ambigue") if trouvees else msg("refus.commun.inconnue"), de=de, vers=vers, doubles=doubles))
    return trouvees[0]


def connexion_par_points(sc, a: uuid.UUID, b: uuid.UUID) -> graphe.Connexion:
    c = next((c for c in sc.resultat.connexions if {c.a.id, c.b.id} == {a, b}), None)
    if c is None:
        raise ErreurDepot(msg("refus.cables.connexion_par_points"))
    return c


def affecter_conducteur(session: Session, conducteur: Fonction, de: str | uuid.UUID, vers: str | uuid.UUID) -> AffectationConducteur:
    """Affecte à la main un conducteur (ou le blindage non dessiné) à une connexion coupée par le câble, donnée
    par ses deux bouts (désignations ou points de connexion). Le conducteur quitte sa connexion précédente ;
    un autre conducteur du câble qui portait la connexion la quitte."""
    if conducteur.type not in TYPES_CONDUCTEUR:
        raise ErreurDepot(msg("refus.cables.affecter_conducteur", repere=conducteur.repere, nom=conducteur.nom))
    if conducteur.type == "blindage" and any(b.raccord for b in conducteur.blindages):
        raise ErreurDepot(msg("refus.cables.affecter_conducteur.2", repere=conducteur.repere))
    cable = conducteur.appareil
    sc, cc = _calcul(session, cable)
    c = (connexion_par_points(sc, de, vers) if isinstance(de, uuid.UUID) and isinstance(vers, uuid.UUID)
         else connexion_par_designations(sc, str(de), str(vers)))
    if c not in cc.coupees:
        raise ErreurDepot(msg("refus.cables.affecter_conducteur.3", texte=c.texte, repere=cable.repere))
    autre = cc.conducteur_de(c)
    if autre is not None and autre is not conducteur:
        if autre.affectation is None:
            raise ErreurDepot(msg("refus.cables.affecter_conducteur.4", texte=c.texte, repere=autre.repere))
        session.delete(autre.affectation)
        session.flush()
        session.expire(autre, ["affectation"])
    return _affecter(session, conducteur, c, False)


def desaffecter(session: Session, conducteur: Fonction) -> None:
    if conducteur.affectation is None:
        raise ErreurDepot(msg("refus.cables.desaffecter", repere=conducteur.repere))
    session.delete(conducteur.affectation)
    session.flush()
    session.expire(conducteur, ["affectation"])


def conducteur_par_designation(cable: Appareil, designation: str) -> Fonction:
    f = next((f for f in conducteurs_de(cable) if f.designation == designation), None)
    if f is None:
        raise ErreurDepot(msg("refus.cables.conducteur_par_designation", designation=designation, repere=cable.repere, liste=' '.join(x.designation or '?' for x in conducteurs_de(cable))))
    return f


# --- lecture (panneau du câble, rapports) -----------------------------------------------------------


def _article_du_cable(cable: Appareil):
    return next((af.article for af in definition_de_cable(cable).articles), None)


def au_dela_des_broches(sc, cc: CableCalcule, borne: graphe.Borne) -> list[graphe.Borne]:
    """Bornes raccordées à une broche de fiche au-delà de la fiche (« Angeschlossene Geräte als Quelle und Ziel
    verwenden » d'EPLAN) : les autres bouts des connexions qui partent des broches de son potentiel (la broche, sa
    contrepartie appariée ou enfichée), hors des connexions du câble lui-même. Une borne qui n'est pas une broche, ou
    une broche raccordée à rien d'autre : elle-même."""
    if borne.id not in sc.broches_points:
        return [borne]
    pot = sc.potentiel_point(borne.id)
    if pot is None:
        return [borne]
    groupe = {b.id for b in pot.bornes if b.id in sc.broches_points}
    du_cable = {id(c) for c in [*cc.coupees, *(x for x in cc.affectations.values() if x is not None),
                                *(x for liste in cc.blindes.values() for x in liste)]}
    sortie: dict[Any, graphe.Borne] = {}
    for c in sc.resultat.connexions:
        if id(c) in du_cable or c.potentiel.numero != pot.numero:
            continue
        for x, y in ((c.a, c.b), (c.b, c.a)):
            if x.id in groupe and y.id not in groupe:
                sortie.setdefault(y.id, y)
    return sorted(sortie.values(), key=lambda b: b.ordre) or [borne]


def _cables_raccordes(sc) -> dict[int, CableCalcule]:
    """Connexion d'un câble réglé « Angeschlossene Geräte als Quelle und Ziel verwenden » (le câble, ou le blindage pour
    ses connexions de blindage) → ce câble ; calculé une fois par schéma calculé."""
    index = getattr(sc, "_cables_raccordes", None)
    if index is None:
        index = {}
        for cc in sc.cables.values():
            blindes = {id(x) for liste in cc.blindes.values() for x in liste}
            if appareils_raccordes(cc.appareil):
                for c in [*cc.coupees, *(x for x in cc.affectations.values() if x is not None)]:
                    if id(c) not in blindes:
                        index[id(c)] = cc
            for f in cc.conducteurs:
                if f.type == "blindage" and appareils_raccordes(f):
                    for c in cc.blindes.get(f.id, []):
                        index[id(c)] = cc
        sc._cables_raccordes = index
    return index


def autre_bout_raccorde(sc, c: graphe.Connexion, autre: graphe.Borne) -> list[graphe.Borne]:
    """Autre bout d'une connexion tel que le montrent la fenêtre de bornier, le plan de bornes, la fenêtre de fiche et
    le plan de fiche : si la connexion est portée par un câble (ou un blindage) réglé « Angeschlossene Geräte als Quelle
    und Ziel verwenden » (propriété 20621 d'EPLAN, qui agit aussi sur « Klemmleiste bearbeiten », « Stecker bearbeiten »,
    le plan de bornes et le plan de fiche), une broche à l'autre bout est sautée pour les appareils raccordés au-delà de
    la fiche ; sinon l'autre bout lui-même."""
    cc = _cables_raccordes(sc).get(id(c))
    if cc is None:
        return [autre]
    return au_dela_des_broches(sc, cc, autre)


def lire_cable(session: Session, cable: Appareil, sc=None) -> dict[str, Any]:
    """Câble avec ses conducteurs (rôle, brochage) et leurs connexions (de : côté source, vers : côté cible),
    ses traits, ses blindages dessinés et, pour un câble confectionné, ses fiches.

    Avec « Angeschlossene Geräte als Quelle und Ziel verwenden » (`appareils_raccordes` du câble, ou du blindage pour
    ses connexions, comme EPLAN), la source et la cible sautent les broches : `de`, `vers`, `de_appareil`,
    `vers_appareil` et les listes `source` et `cible` montrent les appareils raccordés au-delà de la fiche ; la fiche et
    la broche restent dans `de_fiche`, `de_broche`, `vers_fiche`, `vers_broche`. La liste de liaisons et le navigateur
    des connexions montrent toujours les broches."""
    from tableau.db.depot_schemas import calculer_schema, nom_page

    sc = sc or calculer_schema(session, cable.projet)
    cc = sc.cables[cable.id]
    article = _article_du_cable(cable)
    attributs = article.attributs if article is not None else {}
    pe = couleurs_pe(moteur_projet(cable.projet))

    def grandeur(*cles):
        for k in cles:
            g = attributs.get(k)
            if g:
                return g.get("valeur") if g.get("valeur") is not None else g.get("min")
        return None

    raccordes = appareils_raccordes(cable)
    blindages_raccordes = {f.id for f in cc.conducteurs if f.type == "blindage" and appareils_raccordes(f)}

    def bouts(c: graphe.Connexion, sauter: bool) -> tuple[list[graphe.Borne], list[graphe.Borne]]:
        de, vers = cc.bouts(c)
        return (au_dela_des_broches(sc, cc, de), au_dela_des_broches(sc, cc, vers)) if sauter else ([de], [vers])

    def connexion(c: graphe.Connexion | None, sauter: bool | None = None) -> dict[str, Any] | None:
        if c is None:
            return None
        de, vers = cc.bouts(c)
        bd, bv = sc.broches_points.get(de.id), sc.broches_points.get(vers.id)
        lde, lvers = bouts(c, raccordes if sauter is None else sauter)
        return {"de": ", ".join(b.designation for b in lde), "vers": ", ".join(b.designation for b in lvers),
                "de_appareil": ", ".join(dict.fromkeys(b.appareil for b in lde)),
                "vers_appareil": ", ".join(dict.fromkeys(b.appareil for b in lvers)),
                "de_fiche": bd.appareil.repere if bd else None, "de_broche": bd.designation if bd else None,
                "vers_fiche": bv.appareil.repere if bv else None, "vers_broche": bv.designation if bv else None,
                "a": str(c.a.id), "b": str(c.b.id), "numero": c.numero, "potentiel": c.potentiel.libelle, "texte": c.texte}

    conducteurs = []
    for rang, f in enumerate(cc.conducteurs, 1):
        a = f.affectation
        c = cc.affectations.get(f.id)
        dessine = f.id in cc.blindes
        sauter = f.id in blindages_raccordes if f.type == "blindage" else raccordes
        conducteurs.append({"id": str(f.id), "rang": rang, "designation": f.designation, "type": f.type, "nom": f.nom,
                            "section": f.proprietes.get("section"), "section_alternative": section_alternative(f),
                            "role": role_conducteur(f, pe),
                            "debut": f.proprietes.get("debut"), "fin": f.proprietes.get("fin"),
                            "paire": f.proprietes.get("paire"), "blinde_par": f.proprietes.get("blinde_par"),
                            "exterieur": blindage_exterieur(f, cc.conducteurs) if f.type == "blindage" else None,
                            "externe": blindage_externe(f) if f.type == "blindage" else None,
                            "appareils_raccordes": appareils_raccordes(f) if f.type == "blindage" else None,
                            "connexions_blindage": [connexion(x, sauter) for x in cc.blindes.get(f.id, [])[1:]],
                            "affecte": a is not None or dessine, "automatique": a.automatique if a and not dessine else None,
                            "dessine": dessine, "orpheline": a is not None and not dessine and c is None,
                            "texte": c.texte if dessine else (a.texte if a else None), "connexion": connexion(c, sauter)})
    traits = [{"id": str(d.id), "page": str(d.page_id), "nom_page": nom_page(d.page), "x1": d.x1, "y1": d.y1, "x2": d.x2, "y2": d.y2}
              for d in cc.definition.definitions_cable]
    blindages = [{"id": str(b.id), "conducteur": f.designation, "page": str(b.page_id), "nom_page": nom_page(b.page),
                  "x1": b.x1, "y1": b.y1, "x2": b.x2, "y2": b.y2, "raccord": b.raccord, "direction": b.direction}
                 for f in cc.conducteurs if f.type == "blindage" for b in f.blindages]
    from tableau.db.depot_fiches import chaine_appariement

    fiches = [{"id": str(x.id), "repere": x.repere, "nom": x.fiche_cable,
               "article": next((af.article.cle for g in x.fonctions if g.type == "definition_fiche" for af in g.articles), None),
               "enfichee": [a.repere for a in chaine_appariement(x) if a is not x]}
              for x in sorted(cable.fiches_cable, key=lambda x: (x.fiche_cable or "", x.repere))]
    lieux = {ap.repere: texte_structure(ap) for ap in cable.projet.appareils}
    source, cible = cc.appareils("source"), cc.appareils("cible")
    if raccordes:  # les broches sautées : les appareils raccordés au-delà des fiches
        vus: dict[str, dict[str, None]] = {"source": {}, "cible": {}}
        blindes = [x for liste in cc.blindes.values() for x in liste]
        for c in [*cc.coupees, *(x for x in cc.affectations.values() if x is not None and all(x is not b for b in blindes))]:
            for cote, liste in zip(("source", "cible"), bouts(c, True), strict=True):
                for b in liste:
                    vus[cote].setdefault(b.appareil)
        source, cible = list(vus["source"]), list(vus["cible"])
    return {
        "id": str(cable.id), "repere": cable.repere, "identifiant": cable.identifiant,
        "libelle": dans_la_langue(cable.libelle),
        "article": article.cle if article else None, "type": article.reference if article else None,
        "longueur": lire_longueur(cable.proprietes.get("longueur")), "section": grandeur("section"),
        "section_alternative": section_alternative(cable), "automatique": bool(cable.proprietes.get("automatique")),
        "nb_conducteurs": len([f for f in cc.conducteurs if f.type == "conducteur"]),
        "diametre": grandeur("diametre_exterieur", "diametre"),
        "ordre_affectation": ordre_affectation(cable), "pe_multiples": pe_multiples(cable), "appareils_raccordes": raccordes,
        "entree": cable.proprietes.get("entree_armoire"),
        "longueur_exterieure": lire_longueur(cable.proprietes.get("longueur_exterieure")),
        "confectionne": article is not None and article_est_confectionne(article), "fiches": fiches,
        "source": source, "cible": cible,
        "source_lieu": list(dict.fromkeys(lieux.get(r, "") for r in source)), "cible_lieu": list(dict.fromkeys(lieux.get(r, "") for r in cible)),
        "conducteurs": conducteurs, "traits": traits, "blindages": blindages,
        "coupees": [{**connexion(c), "conducteur": c.conducteur, "paire": getattr(c, "paire", None)}
                    for c in (_ordonner(cc, cc.coupees, "broches", sc) if ordre_affectation(cable) == "broches" else cc.coupees)],
    }


# --- « Artikel erzeugen » : article de câble confectionné tiré du schéma --------------------------------------


def fiches_du_cable(session: Session, cable: Appareil, sc=None) -> list[tuple[str, Appareil]]:
    """Fiches d'un câble, (nom dans l'article, fiche) : celles rattachées au câble confectionné, et celles dont une
    broche est au bout d'une connexion du câble (sur le schéma). Le nom est celui de la fiche dans l'article du câble,
    sinon le dernier niveau de son repère (`-W1-X1` ou `-X1` → `X1`)."""
    from tableau.db.depot_schemas import calculer_schema

    reperage = moteur_projet(cable.projet).reperage
    prefixe = reperage.regle.prefixes.produit
    sc = sc if sc is not None else calculer_schema(session, cable.projet)
    cc = sc.cables[cable.id]
    fiches: dict[uuid.UUID, Appareil] = {x.id: x for x in sorted(cable.fiches_cable, key=lambda x: (x.fiche_cable or "", x.repere))}
    for c in [*cc.coupees, *(x for x in cc.affectations.values() if x is not None)]:
        for bout in cc.bouts(c):
            if (b := sc.broches_points.get(bout.id)) is not None:
                fiches.setdefault(b.appareil_id, b.appareil)
    sortie: list[tuple[str, Appareil]] = []
    for x in fiches.values():
        nom = x.fiche_cable if x.cable_id == cable.id and x.fiche_cable else None
        if nom is None:
            lu = reperage.lire(x.identifiant)
            dernier = x.identifiant[len(lu.parent):] if lu is not None and lu.parent else x.identifiant
            nom = dernier.removeprefix(prefixe) or dernier
        base, n = nom, 2
        while any(nom == autre for autre, _ in sortie):
            nom, n = f"{base}_{n}", n + 1
        sortie.append((nom, x))
    return sortie


def article_depuis_cable(session: Session, cable: Appareil, reference: str, fabricant: str | None = None,
                         designation: Mapping[str, str] | str | None = None, categorie: str = "cable/confectionne"):
    """« Artikel erzeugen » d'EPLAN pour un câble confectionné : l'article (module) tiré du câble du schéma — sa
    définition de câble et ses conducteurs (désignation, section, rôle, paire, blindage de paire), ses fiches (leurs
    articles) et le **brochage** de chaque conducteur lu sur le schéma (broche de la fiche au bout de sa connexion :
    `debut` côté source, `fin` côté cible), sa longueur. Rend l'article du profil (`tableau.bibliotheque.schema.Article`),
    validé, à écrire dans le dossier du profil (`ecrire_article`) puis à charger ; rien n'est écrit en base."""
    from pydantic import ValidationError

    from tableau.bibliotheque.schema import Article as ArticleProfil
    from tableau.db.depot_fiches import definition_de_fiche
    from tableau.db.depot_schemas import calculer_schema

    definition = definition_de_cable(cable)
    sc = calculer_schema(session, cable.projet)
    cc = sc.cables[cable.id]
    art = _article_du_cable(cable)
    fiches = fiches_du_cable(session, cable, sc)
    if not fiches:
        raise ErreurDepot(msg("refus.cables.article_depuis_cable", repere=cable.repere))
    noms = {x.id: nom for nom, x in fiches}
    liste_fiches = []
    for nom, x in fiches:
        d = definition_de_fiche(x)
        cle = next((af.article.cle for af in d.articles), None) if d is not None else None
        if cle is None:
            raise ErreurDepot(msg("refus.cables.article_depuis_cable.3", repere=x.repere))
        liste_fiches.append({"nom": nom, "article": cle})
    fonctions: list[dict[str, Any]] = [{"definition": definition.definition.code if definition.definition else "definition_cable",
                                        "nom": definition.nom or "cable", "principale": True}]
    for f in cc.conducteurs:
        g: dict[str, Any] = {"definition": f.definition.code if f.definition else f.type, "nom": f.nom or f.designation,
                             "designation": f.designation}
        for k in ("section", "role", "paire", "blinde_par"):
            if f.proprietes.get(k) not in (None, ""):
                g[k] = f.proprietes[k]
        bouts = {"debut": f.proprietes.get("debut"), "fin": f.proprietes.get("fin")}
        c = cc.affectations.get(f.id)
        if c is not None:
            for k, bout in zip(("debut", "fin"), cc.bouts(c), strict=True):
                b = sc.broches_points.get(bout.id)
                if b is not None and b.appareil_id in noms and b.designation:
                    bouts[k] = f"{noms[b.appareil_id]}:{b.designation}"
        g.update({k: v for k, v in bouts.items() if v})
        fonctions.append(g)
    if not any("debut" in g for g in fonctions) and any("fin" in g for g in fonctions):
        for g in fonctions:  # câble confectionné d'un seul côté : le brochage est au début (Aderanfang, comme EPLAN)
            if "fin" in g:
                g["debut"] = g.pop("fin")
    attributs = dict(art.attributs) if art is not None else {}
    longueur = lire_longueur(cable.proprietes.get("longueur"))
    if longueur is not None:
        attributs["longueur"] = {"valeur": longueur, "unite": "m"}
    if designation is None:
        designation = dict(cable.libelle) if cable.libelle else (dict(art.designation) if art is not None else {})
    elif isinstance(designation, str):
        designation = {cable.projet.langue: designation}
    fab = fabricant or (art.fabricant.code if art is not None else None)
    if not fab:
        raise ErreurDepot(msg("refus.cables.article_depuis_cable.2"))
    donnees = {"fabricant": fab, "reference": reference, "designation": designation, "categorie": categorie,
               "attributs": attributs, "fiches": liste_fiches, "fonctions": fonctions}
    if pe_multiples(cable):
        donnees["pe_multiples"] = True
    try:
        return ArticleProfil.model_validate(donnees)
    except ValidationError as exc:
        e = exc.errors()[0]
        raise ErreurDepot(msg("refus.cables.article_depuis_cable.4", fab=fab, reference=reference, liste='.'.join(map(str, e['loc'])), msg=e['msg'])) from None


__all__ = [
    "INCHANGE", "MODES", "ORDRES", "TYPES_ENTREE", "affecter_conducteur", "appareils_raccordes", "au_dela_des_broches", "autre_bout_raccorde",
    "blindage_exterieur", "blindage_externe", "blindage_par_nom", "controler_hors_article", "regler_blindage_fonction",
    "article_depuis_cable", "entree_par_designation", "fiches_du_cable", "indice_paire", "pe_multiples", "affecter_conducteurs", "article_est_cable", "article_est_confectionne",
    "calculer_cables", "changer_article_cable", "conducteur_par_designation", "conducteurs_de", "connexion_par_designations",
    "controler_cable", "convient", "creer_cable", "definition_de_cable", "deplacer_trait", "desaffecter", "echanger_conducteurs", "est_cable",
    "lire_cable", "lire_longueur", "modifier_cable", "ordre_affectation", "point_de_blindage", "poser_blindage", "poser_cable",
    "regler_blindage", "regler_longueur", "role_conducteur", "role_connexion", "role_modele", "translater_trait", "verifier_article_cable",
    "verifier_longueur",
]
