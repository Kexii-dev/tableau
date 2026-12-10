"""Jeux de barres et liaisons par barre de phase, comme EPLAN Pro Panel (écarts E-16-174 et E-16-162 de la grille).

**Jeu de barres** (« Sammelschienensystem ») : objet d'implantation `jeu_barres` d'une vue de face (désignation `JB1`),
de **longueur variable** comme un rail. Il réunit `poles` barres parallèles (1 à 5 : L1, L2, L3, N, PE) à l'`entraxe`
donné (60 mm par défaut, les systèmes 40, 60, 100 et 185 mm du commerce), chacune de `barre_hauteur` × `barre_epaisseur`
(30 × 10 mm par défaut ; avec un article : sa hauteur et sa profondeur, la barre se décrit couchée comme un rail),
portées par des **supports** (« Sammelschienenträger » : leur nombre saisi, sinon un à chaque bout et un tous les
`ECART_SUPPORTS` mm). Son enveloppe vue de face fait la longueur × ((pôles − 1) × entraxe + hauteur d'une barre).

- **Articles** : la barre (`ObjetImplantation.article`, comptée **pôles × longueur**, en mètres), le support
  (`proprietes.article_support`, compté à la pièce) et, par appareil posé, son **adaptateur** (« Sammelschienenadapter »,
  `PlacementImplantation.adaptateur`, compté avec l'appareil).
- **Appareils posés sur les barres** : un appareil placé dont le centre tombe sur le jeu de barres s'y accroche comme à
  un rail (`PlacementImplantation.rail`) et glisse le long ; déplacer ou tourner le jeu de barres l'emmène. Son
  adaptateur se choisit à la pose ou après (`regler_adaptateur`).
- **Pôles pris** (comme l'adaptateur de Pro Panel, posé sur les barres qu'il raccorde) : un appareil prend un ensemble
  de pôles du jeu, consécutifs ou non (`PlacementImplantation.poles_masque`, un bit par pôle ; `L1`, `L2-L3`, `L1-L3`,
  `L1+N`, `L1+L3+N`). Il se centre en travers sur leur **étendue**, du premier au dernier (`axe_travers`) : son
  adaptateur couvre toutes les barres de cette étendue, comme dans Pro Panel (L1+N se centre entre L1 et N, sur L2-L3).
  Sans choix (`poles_effectifs`) : le nombre de pôles de l'appareil (attribut `nb_poles` de son article, sinon de son
  adaptateur) à partir de L1 s'il est plus petit que celui du jeu, sinon centré sur tout le jeu. Choix à la pose ou
  après (`regler_poles`).
- **Pertes** (conception thermique, E-16-189) : `pertes_jeu_barres` — courant d'emploi `courant` (A) ; par mètre de
  barre, `P_dissipee_m` de l'article ramenée au carré du rapport des courants (`I_admissible`), sinon `R' · I²` avec la
  résistance linéique de l'article (`resistance_lineique`, mΩ/m) ou celle du cuivre pour la section de la barre ;
  comptées sur les pôles chargés (trois au plus : le neutre et le PE ne portent pas le courant d'emploi).
- **Contrôles** : `implantation.jeu_barres` (appareil qui dépasse des barres), `implantation.jeu_barres_poles`
  (pôles choisis au-delà de ceux du jeu, ou moins de pôles pris que l'appareil n'en a ; un pôle répété est refusé à la
  saisie), `implantation.adaptateur`
  (appareil posé sur les barres sans adaptateur : information).

**Liaison par barre de phase** (« Phasenschienenverbindung » : peigne de phase entre disjoncteurs) : `BarrePhase`
(désignation `BP1`) réunit des points de connexion. Elle se **convertit depuis les connexions du schéma** : on donne
des appareils (toutes les connexions qui vont de l'un à l'autre) ou des connexions (`de|vers`) ; leurs bouts deviennent
les points de la barre. Toute connexion dont les deux bouts sont des points d'une même barre est de **genre `barre`**
(`Connexion.type`, `Connexion.barre`) : ni routée (Pro Panel, topologie), ni numérotée, ni étiquetée comme un fil, ni
proposée à un câble ; la liste des liaisons la garde, avec son genre. La barre porte son **article** (le peigne), compté
dans la nomenclature. La supprimer rend les connexions au câblage. Contrôles `barre_phase.vide` (plus aucune connexion
du schéma entre ses points) et `barre_phase.article` (sans article : information).
"""

from __future__ import annotations

import uuid
from collections.abc import Iterable
from math import ceil
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from tableau.constats import Constat, Nombre, avertissement, info, msg
from tableau.db import journal as _journal  # noqa: F401  (branche le journal automatique)
from tableau.db.depot import ErreurDepot
from tableau.db.depot_implantation import (
    INCHANGE,
    JEU_BARRES_DEFAUT,
    TOLERANCE,
    _mm,
    dimensions,
    nom_occupant,
    occupants,
    pages_implantation,
    sur_jeu_barres,
    verifier_implantation,
)
from tableau.db.depot_projets import _article
from tableau.db.projets import Appareil, PointConnexion, Projet, dans_structure, texte_structure
from tableau.db.schemas import BarrePhase, ObjetImplantation, PlacementImplantation

POLES_MAX = 5
"""L1, L2, L3, N, PE."""
ECART_SUPPORTS = 500.0
"""Écart (mm) entre deux supports d'un jeu de barres dont le nombre de supports n'est pas saisi."""
RHO_CUIVRE = 0.0206
"""Résistivité du cuivre à 65 °C environ (Ω·mm²/m) : barre en service, quand l'article ne donne pas de résistance."""
POLES_CHARGES = 3
"""Pôles comptés pour les pertes (les phases) ; au-delà : neutre et PE, sans courant d'emploi."""
REGLAGES_JEU = ("poles", "entraxe", "barre_hauteur", "barre_epaisseur", "supports", "article_support", "courant")


# --- jeu de barres ----------------------------------------------------------------------------------------------------


def verifier_jeu(o: Any) -> ObjetImplantation:
    if not isinstance(o, ObjetImplantation) or o.type != "jeu_barres":
        raise ErreurDepot(msg("refus.barres.pas_un_jeu", designation=getattr(o, "designation", "?")))
    return o


def _props(o: ObjetImplantation) -> dict[str, Any]:
    return {**JEU_BARRES_DEFAUT, **{k: v for k, v in (o.proprietes or {}).items() if v is not None}}


def poles(o: ObjetImplantation) -> int:
    return int(_props(o)["poles"])


def supports_auto(longueur: float) -> int:
    """Supports d'un jeu de barres sans nombre saisi : un à chaque bout, un tous les `ECART_SUPPORTS` mm."""
    return max(2, ceil(max(longueur, 0) / ECART_SUPPORTS - 1e-9) + 1)


def supports(o: ObjetImplantation) -> int:
    n = (o.proprietes or {}).get("supports")
    return int(n) if n else supports_auto(o.longueur)


def profil_jeu(poles_: int, entraxe: float, barre_hauteur: float) -> float:
    """Largeur vue de face de l'enveloppe du jeu de barres (en travers des barres)."""
    return _mm((poles_ - 1) * entraxe + barre_hauteur)


def rectangles_barres(o: ObjetImplantation) -> list[tuple[float, float, float, float]]:
    """Une barre par pôle, vue de face : (x, y, largeur, hauteur) en mm réels, dans l'ordre des pôles (de haut en bas
    d'un jeu horizontal, de gauche à droite d'un jeu vertical)."""
    p = _props(o)
    h, pas = float(p["barre_hauteur"]), float(p["entraxe"])
    if o.horizontal:
        return [(o.x, _mm(o.y + k * pas), o.largeur, h) for k in range(int(p["poles"]))]
    return [(_mm(o.x + k * pas), o.y, h, o.hauteur) for k in range(int(p["poles"]))]


LARGEUR_SUPPORT = 20.0
"""Largeur dessinée d'un support, le long des barres (mm)."""


def rectangles_supports(o: ObjetImplantation) -> list[tuple[float, float, float, float]]:
    """Supports vus de face : (x, y, largeur, hauteur), répartis d'un bout à l'autre du jeu de barres."""
    n = supports(o)
    l = min(LARGEUR_SUPPORT, o.longueur / max(n, 1))
    pas = (o.longueur - l) / (n - 1) if n > 1 else 0.0
    if o.horizontal:
        return [(_mm(o.x + k * pas), o.y, l, o.hauteur) for k in range(n)]
    return [(o.x, _mm(o.y + k * pas), o.largeur, l) for k in range(n)]


def _nombre(valeur: Any, nom: str, minimum: float, maximum: float, entier: bool = False) -> float:
    try:
        v = float(str(valeur).replace(",", "."))
    except (TypeError, ValueError):
        v = None
    if v is None or not (minimum <= v <= maximum) or (entier and v != int(v)):
        raise ErreurDepot(msg("refus.barres.nombre", nom=nom, minimum=Nombre(minimum), maximum=Nombre(maximum), valeur=str(valeur)))
    return int(v) if entier else _mm(v)


def recaler_jeu_barres(o: ObjetImplantation, article_change: bool = False) -> None:
    """Remet l'enveloppe du jeu de barres à ses réglages, son axe gardé ; ce qui est posé dessus reste centré.
    `article_change` : la hauteur et l'épaisseur d'une barre suivent le nouvel article (ses dimensions de profilé)."""
    props = dict(o.proprietes or {})
    if article_change:
        d = (o.article.dimensions or {}) if o.article is not None else {}
        if d.get("hauteur"):
            props["barre_hauteur"] = _mm(float(d["hauteur"]))
        if d.get("profondeur"):
            props["barre_epaisseur"] = _mm(float(d["profondeur"]))
        o.proprietes = props
    p = _props(o)
    profil = profil_jeu(int(p["poles"]), float(p["entraxe"]), float(p["barre_hauteur"]))
    if o.horizontal:
        o.y, o.hauteur = _mm(o.y + (o.hauteur - profil) / 2), profil
    else:
        o.x, o.largeur = _mm(o.x + (o.largeur - profil) / 2), profil
    for q in occupants(o):
        recentrer(q, o)


def regler_jeu_barres(session: Session, o: ObjetImplantation, **valeurs: Any) -> None:
    """Règle un jeu de barres : `poles` (1 à 5), `entraxe` (mm), `barre_hauteur`, `barre_epaisseur` (mm), `supports`
    (nombre ; vide : automatique), `article_support` (clé d'un article du profil ; vide : aucun), `courant` (courant
    d'emploi, A, pour les pertes ; vide : non compté). Une valeur vide rend le réglage à son défaut."""
    verifier_jeu(o)
    verifier_implantation(o.page)
    inconnus = sorted(set(valeurs) - set(REGLAGES_JEU))
    if inconnus:
        raise ErreurDepot(msg("refus.barres.reglage", nom=inconnus[0], liste=", ".join(REGLAGES_JEU)))
    props = dict(o.proprietes or {})
    bornes = {"poles": (1, POLES_MAX, True), "entraxe": (5, 1000, False), "barre_hauteur": (1, 500, False),
              "barre_epaisseur": (0.5, 200, False), "supports": (2, 500, True), "courant": (0, 100000, False)}
    for nom, v in valeurs.items():
        if v is INCHANGE:
            continue
        if v in (None, ""):
            props.pop(nom, None)
        elif nom == "article_support":
            props[nom] = _article(session, o.page.projet.profil, str(v).strip()).cle
        else:
            props[nom] = _nombre(v, nom, *bornes[nom])
    p = {**JEU_BARRES_DEFAUT, **props}
    if int(p["poles"]) > 1 and float(p["entraxe"]) < float(p["barre_hauteur"]):
        raise ErreurDepot(msg("refus.barres.entraxe", entraxe=Nombre(p["entraxe"]), hauteur=Nombre(p["barre_hauteur"])))
    o.proprietes = props
    recaler_jeu_barres(o)
    session.flush()


def article_support(session: Session, o: ObjetImplantation):
    """Article des supports du jeu de barres (None : sans article, ou article disparu du profil)."""
    from tableau.db.depot_bibliotheque import article_par_cle

    cle = (o.proprietes or {}).get("article_support")
    return article_par_cle(session, o.page.projet.profil, cle) if cle else None


def _grandeur(article, nom: str) -> float | None:
    from tableau.db.depot_routage import _grandeur as g

    return g(article, nom) if article is not None else None


def section_barre(o: ObjetImplantation) -> float:
    """Section d'une barre (mm²) : attribut `section` de l'article, sinon hauteur × épaisseur."""
    p = _props(o)
    return _grandeur(o.article, "section") or float(p["barre_hauteur"]) * float(p["barre_epaisseur"])


def pertes_jeu_barres(o: ObjetImplantation) -> dict[str, Any] | None:
    """Pertes du jeu de barres (W) à son courant d'emploi, sans facteur de simultanéité ; None sans courant saisi.

    Par mètre de barre : `P_dissipee_m` de l'article (W/m à `I_admissible`) × (I / I admissible)² ; sinon `R' · I²`,
    `R'` étant `resistance_lineique` de l'article (mΩ/m) ou ρ(cuivre, 65 °C) / section. `methode` dit laquelle."""
    courant = (o.proprietes or {}).get("courant")
    if courant in (None, ""):
        return None
    courant = float(courant)
    p_m, i_adm, r_lin = (_grandeur(o.article, k) for k in ("P_dissipee_m", "I_admissible", "resistance_lineique"))
    if p_m is not None and i_adm:
        par_metre, methode = p_m * (courant / i_adm) ** 2, "article"
    elif r_lin is not None:
        par_metre, methode = r_lin / 1000 * courant ** 2, "resistance"
    else:
        par_metre, methode = RHO_CUIVRE / section_barre(o) * courant ** 2, "section"
    charges = min(poles(o), POLES_CHARGES)
    metres = o.longueur / 1000
    return {"courant": courant, "par_metre": round(par_metre, 3), "poles_charges": charges, "longueur_m": round(metres, 4),
            "methode": methode, "puissance": round(par_metre * metres * charges, 2)}


def decrire_jeu_barres(o: ObjetImplantation) -> dict[str, Any]:
    """Réglages d'un jeu de barres pour l'API et les rapports."""
    p = _props(o)
    pertes = pertes_jeu_barres(o)
    return {"poles": int(p["poles"]), "entraxe": float(p["entraxe"]), "barre_hauteur": float(p["barre_hauteur"]),
            "barre_epaisseur": float(p["barre_epaisseur"]), "supports": supports(o),
            "supports_auto": not (o.proprietes or {}).get("supports"), "article_support": (o.proprietes or {}).get("article_support"),
            "courant": (o.proprietes or {}).get("courant"), "section_barre": round(section_barre(o), 2),
            "longueur_barres_m": round(o.longueur / 1000 * int(p["poles"]), 4),
            "pertes": pertes["puissance"] if pertes else None}


# --- pôles pris par un appareil posé sur les barres -------------------------------------------------------------------

NOMS_POLES = ("L1", "L2", "L3", "N", "PE")
"""Nom de chaque pôle d'un jeu de barres, dans l'ordre (de haut en bas d'un jeu horizontal, de gauche à droite d'un jeu
vertical)."""


def masque_poles(numeros: Iterable[int]) -> int:
    """Masque d'un ensemble de pôles (1 : L1 → bit 0… 5 : PE → bit 4), tel qu'il est stocké."""
    return sum(1 << (k - 1) for k in set(numeros))


def numeros_poles(masque: int | None) -> tuple[int, ...] | None:
    """Pôles (1 : L1… 5 : PE, croissants) d'un masque stocké ; None : aucun choix."""
    if not masque:
        return None
    return tuple(k for k in range(1, POLES_MAX + 1) if int(masque) >> (k - 1) & 1)


def texte_poles(numeros: Iterable[int]) -> str:
    """Écriture d'un ensemble de pôles : `L1`, une plage consécutive `L2-L3`, `L1-L3`, `N-PE`, sinon les pôles joints
    par `+` (`L1+N`, `L1+L3+N`)."""
    n = sorted(set(numeros))
    nom = lambda k: NOMS_POLES[k - 1] if 1 <= k <= POLES_MAX else str(k)  # noqa: E731
    if len(n) == 1:
        return nom(n[0])
    if n == list(range(n[0], n[-1] + 1)):
        return f"{nom(n[0])}-{nom(n[-1])}"
    return "+".join(nom(k) for k in n)


def lire_poles(valeur: Any) -> tuple[int, ...] | None:
    """Pôles saisis, croissants : un pôle (`L1`, `3`, `N`), une plage consécutive (`L2-L3`, `2-3`), un ensemble joint
    par `+` (ou `,`, `;`, `/`) de pôles ou de plages (`L1+N`, `L1+L3+N`, `L1-L2+N`) ; vide ou `auto` : None (par
    défaut). Refus : pôle inconnu, plage à l'envers, pôle répété (`L1+L1`, `L1-L3+L2`)."""
    texte = str(valeur if valeur is not None else "").strip().upper().replace(" ", "")
    if texte in ("", "AUTO"):
        return None
    refus = ErreurDepot(msg("refus.barres.poles", valeur=str(valeur), liste=", ".join(NOMS_POLES)))

    def numero(morceau: str) -> int:
        k = NOMS_POLES.index(morceau) + 1 if morceau in NOMS_POLES else (int(morceau) if morceau.isdigit() else 0)
        if not 1 <= k <= POLES_MAX:
            raise refus
        return k

    for sep in ("+", "/", ";"):
        texte = texte.replace(sep, ",")
    numeros: list[int] = []
    for element in texte.replace("–", "-").replace("..", "-").split(","):  # pôles, ou plages « L1-L3 »
        bornes = [numero(m) for m in element.split("-")]
        if len(bornes) > 2 or bornes[0] > bornes[-1]:
            raise refus
        numeros += range(bornes[0], bornes[-1] + 1)
    if len(set(numeros)) != len(numeros):  # pôle répété
        raise ErreurDepot(msg("refus.barres.poles_repete", valeur=str(valeur)))
    return tuple(sorted(numeros))


def poles_appareil(q: PlacementImplantation, article: Any = None) -> int | None:
    """Nombre de pôles de l'appareil placé : attribut `nb_poles` de son article (celui donné, sinon celui du placement),
    sinon de son adaptateur ; None s'il n'est pas connu."""
    from tableau.db.depot_implantation import article_de

    if article is None and getattr(q, "fonction", None) is not None:
        article = article_de(q.fonction, q.rang_article or 0)
    for a in (article, getattr(q, "adaptateur", None)):
        n = _grandeur(a, "nb_poles")
        if n and n >= 1:
            return int(n)
    return None


def poles_choisis(q: PlacementImplantation) -> tuple[int, ...] | None:
    """Pôles choisis pour l'appareil placé (croissants) ; None : par défaut."""
    return numeros_poles(getattr(q, "poles_masque", None))


def poles_effectifs(q: PlacementImplantation, o: ObjetImplantation | None = None, article: Any = None) -> tuple[int, ...] | None:
    """Pôles pris par l'appareil posé sur le jeu de barres `o` (son porteur par défaut), croissants : ceux choisis ;
    sans choix, les `n` premiers si l'appareil a `n` pôles connus, moins que le jeu ; None : centré sur tout le jeu."""
    o = o if o is not None else q.rail
    choix = poles_choisis(q)
    if choix:
        return choix
    n = poles_appareil(q, article)
    return tuple(range(1, n + 1)) if n and o is not None and n < poles(o) else None


def axe_travers(o: ObjetImplantation, q: PlacementImplantation, article: Any = None) -> float:
    """Position en travers du jeu de barres (y d'un jeu horizontal, x d'un vertical) du centre de l'appareil : milieu
    des pôles qu'il prend s'ils se suivent (`L2-L3`) ; sur son premier pôle s'ils ne se suivent pas (`L1+N` : aligné sur
    L1, comme l'adaptateur réel, décision du 10/12) ; milieu du jeu sans pôles."""
    choix = poles_effectifs(q, o, article)
    if choix is None:
        return o.y + o.hauteur / 2 if o.horizontal else o.x + o.largeur / 2
    p = _props(o)
    premier, dernier = min(choix), max(choix)
    centre = (premier + dernier) / 2 if dernier - premier + 1 == len(choix) else premier
    milieu = float(p["barre_hauteur"]) / 2 + (centre - 1) * float(p["entraxe"])
    return (o.y if o.horizontal else o.x) + milieu


def recentrer(q: Any, o: ObjetImplantation) -> None:
    """Recentre en travers du jeu de barres ce qui est posé dessus : un appareil sur ses pôles, le reste au milieu."""
    if isinstance(q, PlacementImplantation):
        axe = axe_travers(o, q)
    else:
        axe = o.y + o.hauteur / 2 if o.horizontal else o.x + o.largeur / 2
    if o.horizontal:
        q.y = _mm(axe - q.hauteur / 2)
    else:
        q.x = _mm(axe - q.largeur / 2)


def regler_poles(session: Session, q: PlacementImplantation, valeur: Any) -> None:
    """Pôles du jeu de barres pris par l'appareil posé dessus (`L2-L3`, `2-3`, `L1`, `L1+N` ; vide ou `auto` : par
    défaut) ; l'appareil se recentre sur eux (`axe_travers`). Refusé hors d'un jeu de barres, au-delà de ses pôles, ou écriture
    invalide (pôle répété)."""
    verifier_implantation(q.page)
    choix = lire_poles(valeur)
    if not sur_jeu_barres(q):
        if choix is None:
            q.poles_masque = None
            session.flush()
            return
        raise ErreurDepot(msg("refus.barres.poles_hors_jeu", nom=nom_occupant(q)))
    if choix is not None and choix[-1] > poles(q.rail):
        raise ErreurDepot(msg("refus.barres.poles_depasse", poles=texte_poles(choix), designation=q.rail.designation,
                              n=poles(q.rail)))
    q.poles_masque = masque_poles(choix) if choix is not None else None
    recentrer(q, q.rail)
    session.flush()


def decrire_poles(q: PlacementImplantation) -> dict[str, Any]:
    """Pôles d'un appareil placé pour l'API : choisis (`poles_barres`, None : par défaut), pris (`poles_pris`, None :
    centré sur tout le jeu, ou hors jeu de barres)."""
    if not sur_jeu_barres(q):
        return {"poles_barres": None, "poles_pris": None}
    choix, choisis = poles_effectifs(q), poles_choisis(q)
    return {"poles_barres": texte_poles(choisis) if choisis else None,
            "poles_pris": texte_poles(choix) if choix else texte_poles(range(1, poles(q.rail) + 1))}


def regler_adaptateur(session: Session, q: PlacementImplantation, article: Any) -> None:
    """Adaptateur de jeu de barres de l'appareil placé (clé d'un article du profil ; vide : aucun). L'appareil doit
    être posé sur un jeu de barres."""
    verifier_implantation(q.page)
    cle = str(article).strip() if article not in (None, "") else ""
    if cle and not sur_jeu_barres(q):
        raise ErreurDepot(msg("refus.barres.adaptateur", nom=nom_occupant(q)))
    q.adaptateur = _article(session, q.page.projet.profil, cle) if cle else None
    session.flush()


def jeux_du_projet(session: Session, projet: Projet, filtre: dict[str, str] | None = None) -> list[ObjetImplantation]:
    return [o for page in pages_implantation(session, projet) if not filtre or dans_structure(page, filtre)
            for o in sorted(page.objets_implantation, key=lambda o: o.designation) if o.type == "jeu_barres"]


def lignes_jeux(session: Session, projet: Projet, filtre: dict[str, str] | None, langue: str, defaut: str | None) -> list[dict]:
    """Collection de rapport `jeux_barres` : une ligne par jeu de barres (réglages, articles, appareils posés, pertes)."""
    from tableau.db.depot_schemas import nom_page
    from tableau.db.nomenclature import texte_langue

    sortie = []
    for o in jeux_du_projet(session, projet, filtre):
        sup = article_support(session, o)
        pertes = pertes_jeu_barres(o) or {}
        sortie.append({
            "designation": o.designation, "structure": texte_structure(o.page), "page": nom_page(o.page),
            "lieu": o.page.lieu.texte if o.page.lieu is not None else None,
            "longueur": o.longueur, "longueur_m": round(o.longueur / 1000, 4),
            "orientation": "horizontale" if o.horizontal else "verticale", **decrire_jeu_barres(o),
            "article": o.article.cle if o.article is not None else None,
            "reference": o.article.reference if o.article is not None else None,
            "libelle_article": texte_langue(o.article.designation, langue, defaut) if o.article is not None else None,
            "reference_support": sup.reference if sup is not None else None,
            "appareils": ", ".join(nom_occupant(q) for q in sorted(o.appareils, key=lambda q: (q.x, q.y))),
            "nombre_appareils": len(o.appareils),
            "adaptateurs": ", ".join(sorted({q.adaptateur.cle for q in o.appareils if q.adaptateur is not None})),
            "pertes_par_metre": pertes.get("par_metre"), "methode_pertes": pertes.get("methode"),
        })
    return sortie


# --- liaisons par barre de phase -----------------------------------------------------------------------------------


def barres_du_projet(session: Session, projet: Projet) -> list[BarrePhase]:
    return sorted(session.scalars(select(BarrePhase).where(BarrePhase.projet_id == projet.id)), key=lambda b: _cle_tri(b.designation))


def _cle_tri(designation: str) -> tuple:
    tete = designation.rstrip("0123456789")
    return (tete, int(designation[len(tete):] or 0), designation)


def barre_par_designation(session: Session, projet: Projet, designation: str) -> BarrePhase:
    b = next((b for b in barres_du_projet(session, projet) if b.designation == str(designation).strip()), None)
    if b is None:
        raise ErreurDepot(msg("refus.barres.inconnue", designation=designation))
    return b


def _designation(session: Session, projet: Projet, voulue: Any, sauf: BarrePhase | None = None) -> str:
    prises = {b.designation for b in barres_du_projet(session, projet) if b is not sauf}
    if voulue not in (None, ""):
        voulue = str(voulue).strip()
        if not voulue or len(voulue) > 60 or voulue in prises:
            raise ErreurDepot(msg("refus.barres.designation", voulue=voulue))
        return voulue
    n = 1
    while f"BP{n}" in prises:
        n += 1
    return f"BP{n}"


def appliquer(session: Session, sc) -> None:
    """Marque les connexions du schéma calculé portées par une barre de phase : genre `barre`, désignation de la barre
    (appelé par `calculer_schema`, avant les câbles : une barre ne prend pas de conducteur)."""
    barres = barres_du_projet(session, sc.projet)
    if not barres:
        return
    de_la_barre: dict[str, str] = {}
    for b in barres:
        for i in b.points or []:
            de_la_barre[str(i)] = b.designation
    for c in sc.resultat.connexions:
        if c.type != "liaison":
            continue
        a, b = de_la_barre.get(str(c.a.id)), de_la_barre.get(str(c.b.id))
        if a is not None and a == b:
            c.type, c.barre = "barre", a


def _points_vivants(session: Session, b: BarrePhase) -> list[PointConnexion]:
    sortie = []
    for i in b.points or []:
        try:
            pt = session.get(PointConnexion, uuid.UUID(str(i)))
        except ValueError:
            pt = None
        if pt is not None and pt.fonction is not None and pt.fonction.appareil.projet_id == b.projet_id:
            sortie.append(pt)
    return sortie


def _candidates(sc, appareils: Iterable[Appareil] | None, connexions: Iterable[Any] | None) -> list:
    """Connexions du schéma à convertir : celles données (`de|vers`, ou `{de, vers}`), ou toutes celles qui vont d'un
    des appareils donnés à un autre. Seules les connexions câblées par un fil comptent (ni pont, ni conducteur de câble) ;
    celles qu'une barre porte déjà sont rendues aussi (le refus les nomme)."""
    libres = [c for c in sc.resultat.connexions if c.type in ("liaison", "barre") and not c.cable]
    if connexions:
        cles = set()
        for x in connexions:
            de, vers = (x.get("de"), x.get("vers")) if isinstance(x, dict) else str(x).partition("|")[::2]
            cles.add(frozenset((str(de or "").strip(), str(vers or "").strip())))
        trouvees = [c for c in libres if frozenset((c.a.designation, c.b.designation)) in cles]
        if len({frozenset((c.a.designation, c.b.designation)) for c in trouvees}) < len(cles):
            connues = {frozenset((c.a.designation, c.b.designation)) for c in trouvees}
            manque = next(k for k in cles if k not in connues)
            raise ErreurDepot(msg("refus.barres.connexion", connexion=" → ".join(sorted(manque))))
        return trouvees
    reperes = {a.repere for a in appareils or []}
    return [c for c in libres if c.a.appareil in reperes and c.b.appareil in reperes and c.a.appareil != c.b.appareil]


def creer_barre_phase(session: Session, projet: Projet, appareils: Iterable[Appareil] | None = None,
                      connexions: Iterable[Any] | None = None, article: str | None = None,
                      designation: str | None = None, quantite: Any = 1) -> BarrePhase:
    """Convertit des connexions du schéma en une liaison par barre de phase (« Phasenschienenverbindung erzeugen ») :
    les connexions données, ou toutes celles qui relient entre eux les appareils donnés (deux au moins). Leurs bouts
    deviennent les points de la barre ; un point ne tient qu'à une barre."""
    from tableau.db.depot_schemas import calculer_schema

    appareils = list(appareils or [])
    if not connexions and len({a.id for a in appareils}) < 2:
        raise ErreurDepot(msg("refus.barres.appareils"))
    designation = _designation(session, projet, designation)
    sc = calculer_schema(session, projet, nuages=False)
    trouvees = _candidates(sc, appareils, connexions)
    if not trouvees:
        raise ErreurDepot(msg("refus.barres.aucune_connexion"))
    points = list(dict.fromkeys(str(x.id) for c in trouvees for x in (c.a, c.b)))
    pris = {str(i): b.designation for b in barres_du_projet(session, projet) for i in b.points or []}
    for c in trouvees:
        for x in (c.a, c.b):
            if str(x.id) in pris:
                raise ErreurDepot(msg("refus.barres.point_pris", point=x.designation, designation=pris[str(x.id)]))
    b = BarrePhase(projet=projet, designation=designation, points=points, proprietes={},
                   article=_article(session, projet.profil, str(article).strip()) if article else None,
                   quantite=_quantite(quantite))
    session.add(b)
    session.flush()
    return b


def _quantite(valeur: Any) -> float:
    try:
        q = float(str(valeur).replace(",", "."))
    except (TypeError, ValueError):
        q = 0
    if not 0 < q < 100000:
        raise ErreurDepot(msg("refus.barres.quantite", valeur=str(valeur)))
    return q


def modifier_barre_phase(session: Session, b: BarrePhase, article: Any = INCHANGE, designation: Any = INCHANGE,
                         quantite: Any = INCHANGE, ajouter: Iterable[Appareil] | None = None,
                         retirer: Iterable[Appareil] | None = None) -> None:
    """Article (vide : aucun), désignation, quantité ; `ajouter` : appareils dont les connexions avec ceux de la barre
    la rejoignent ; `retirer` : appareils dont les points la quittent (leurs connexions redeviennent des fils)."""
    if article is not INCHANGE:
        b.article = _article(session, b.projet.profil, str(article).strip()) if article not in (None, "") else None
    if designation is not INCHANGE:
        b.designation = _designation(session, b.projet, designation, sauf=b)
    if quantite is not INCHANGE:
        b.quantite = _quantite(quantite)
    vivants = _points_vivants(session, b)
    points = [str(p.id) for p in vivants]
    retirer = list(retirer or [])
    if retirer:
        dehors = {a.id for a in retirer}
        points = [str(p.id) for p in vivants if p.fonction.appareil_id not in dehors]
        if not points:
            raise ErreurDepot(msg("refus.barres.vide", designation=b.designation))
    ajouter = list(ajouter or [])
    if ajouter:
        from tableau.db.depot_schemas import calculer_schema

        b.points = points
        session.flush()
        sc = calculer_schema(session, b.projet, nuages=False)
        membres = {p.fonction.appareil.repere for p in vivants if str(p.id) in points}
        nouveaux = {a.repere for a in ajouter}
        pris = {str(i): x.designation for x in barres_du_projet(session, b.projet) if x is not b for i in x.points or []}
        trouvees = [c for c in sc.resultat.connexions if c.type == "liaison" and not c.cable and c.a.appareil != c.b.appareil
                    and {c.a.appareil, c.b.appareil} <= (membres | nouveaux) and {c.a.appareil, c.b.appareil} & nouveaux]
        if not trouvees:
            raise ErreurDepot(msg("refus.barres.aucune_connexion"))
        for c in trouvees:
            for x in (c.a, c.b):
                if str(x.id) in pris:
                    raise ErreurDepot(msg("refus.barres.point_pris", point=x.designation, designation=pris[str(x.id)]))
                if str(x.id) not in points:
                    points.append(str(x.id))
    if points != list(b.points or []):
        b.points = points
    session.flush()


def supprimer_barre_phase(session: Session, b: BarrePhase) -> None:
    """Retire la barre : ses connexions redeviennent des fils (routés, numérotés, listés)."""
    session.delete(b)
    session.flush()


def lire_barres(session: Session, projet: Projet, sc=None) -> list[dict[str, Any]]:
    """Barres de phase du projet : désignation, article, points et appareils réunis, connexions portées (avec leur
    potentiel), nombre de pôles (potentiels distincts)."""
    from tableau.db.depot_schemas import calculer_schema, designation_point, moteur_projet

    barres = barres_du_projet(session, projet)
    if not barres:
        return []
    sc = sc or calculer_schema(session, projet, nuages=False)
    moteur = moteur_projet(projet)
    sortie = []
    for b in barres:
        vivants = _points_vivants(session, b)
        portees = [c for c in sc.resultat.connexions if c.type == "barre" and getattr(c, "barre", None) == b.designation]
        appareils = sorted({p.fonction.appareil for p in vivants}, key=lambda a: a.repere)
        sortie.append({
            "id": str(b.id), "designation": b.designation, "article": b.article.cle if b.article is not None else None,
            "reference": b.article.reference if b.article is not None else None, "quantite": b.quantite,
            "structure": texte_structure(appareils[0]) if appareils else "",
            "points": sorted(designation_point(moteur, p.fonction, p) for p in vivants),
            "appareils": [a.repere for a in appareils], "appareils_ids": [str(a.id) for a in appareils],
            "connexions": [{"de": c.a.designation, "vers": c.b.designation, "potentiel": c.potentiel.libelle} for c in portees],
            "poles": len({c.potentiel.numero for c in portees}),
        })
    return sortie


def lignes_barres(session: Session, projet: Projet, garde, langue: str, defaut: str | None, sc=None) -> list[dict]:
    """Collection de rapport `barres_phase` : une ligne par barre de phase dont un appareil est dans le filtre."""
    from tableau.db.nomenclature import texte_langue

    sortie = []
    for x, b in zip(lire_barres(session, projet, sc), barres_du_projet(session, projet), strict=True):
        if x["appareils"] and not any(garde(r) for r in x["appareils"]):
            continue
        sortie.append({**{k: v for k, v in x.items() if k not in ("id", "appareils_ids", "connexions")},
                       "points": ", ".join(x["points"]), "appareils": ", ".join(x["appareils"]),
                       "nombre_appareils": len(x["appareils"]), "connexions": len(x["connexions"]),
                       "potentiels": ", ".join(dict.fromkeys(c["potentiel"] for c in x["connexions"])),
                       "libelle_article": texte_langue(b.article.designation, langue, defaut) if b.article is not None else None})
    return sortie


# --- contrôles -------------------------------------------------------------------------------------------------------


def controler_page_barres(page) -> list[Constat]:
    """Vérifiables en ligne : `implantation.jeu_barres` (appareil qui dépasse du jeu de barres),
    `implantation.jeu_barres_poles` (pôles pris au-delà de ceux du jeu, ou moins que ceux de l'appareil) et
    `implantation.adaptateur` (appareil posé sur les barres sans adaptateur : information)."""
    from tableau.db.depot_schemas import nom_page

    c: list[Constat] = []
    ou = nom_page(page)
    for o in sorted((o for o in page.objets_implantation if o.type == "jeu_barres"), key=lambda o: o.designation):
        rd, rf = (o.x, o.x + o.largeur) if o.horizontal else (o.y, o.y + o.hauteur)
        for q in sorted(o.appareils, key=lambda q: (q.x, q.y)):
            debut, fin = (q.x, q.x + q.largeur) if o.horizontal else (q.y, q.y + q.hauteur)
            if debut < rd - TOLERANCE or fin > rf + TOLERANCE:
                c.append(avertissement("implantation.jeu_barres", msg("implantation.jeu_barres", nom=nom_occupant(q),
                                                                      designation=o.designation), ou))
            choix, n_app = poles_effectifs(q, o), poles_appareil(q)
            if choix is not None and choix[-1] > poles(o):
                c.append(avertissement("implantation.jeu_barres_poles", msg(
                    "implantation.jeu_barres_poles", nom=nom_occupant(q), poles=texte_poles(choix), designation=o.designation,
                    n=poles(o)), ou))
            elif n_app and n_app > (len(choix) if choix is not None else poles(o)):
                c.append(avertissement("implantation.jeu_barres_poles", msg(
                    "implantation.jeu_barres_poles.appareil", nom=nom_occupant(q), n=n_app,
                    poles=texte_poles(choix if choix is not None else range(1, poles(o) + 1)), designation=o.designation), ou))
            if q.adaptateur is None:
                c.append(info("implantation.adaptateur", msg("implantation.adaptateur", nom=nom_occupant(q),
                                                             designation=o.designation), ou))
    return c


def controler_barres(session: Session, projet: Projet, sc=None) -> list[Constat]:
    """`barre_phase.vide` : barre dont plus aucune connexion du schéma ne relie les points ; `barre_phase.article` :
    barre sans article (information : rien n'est compté dans la nomenclature)."""
    c: list[Constat] = []
    for x in lire_barres(session, projet, sc):
        if not x["connexions"]:
            c.append(avertissement("barre_phase.vide", msg("barre_phase.vide", designation=x["designation"]), x["designation"]))
        if x["article"] is None:
            c.append(info("barre_phase.article", msg("barre_phase.article", designation=x["designation"]), x["designation"]))
    return c


__all__ = ["ECART_SUPPORTS", "NOMS_POLES", "POLES_MAX", "axe_travers", "decrire_poles", "lire_poles", "masque_poles",
           "numeros_poles", "poles_appareil", "poles_choisis", "poles_effectifs", "recentrer", "regler_poles", "texte_poles", "REGLAGES_JEU", "appliquer", "article_support", "barre_par_designation",
           "barres_du_projet", "controler_barres", "controler_page_barres", "creer_barre_phase", "decrire_jeu_barres",
           "jeux_du_projet", "lignes_barres", "lignes_jeux", "lire_barres", "modifier_barre_phase", "pertes_jeu_barres",
           "poles", "recaler_jeu_barres", "rectangles_barres", "rectangles_supports", "regler_adaptateur",
           "regler_jeu_barres", "section_barre", "supports", "supports_auto", "supprimer_barre_phase", "verifier_jeu"]
