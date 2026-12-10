"""Conception thermique d'une armoire (« Thermische Auslegung » d'EPLAN Pro Panel) : puissance dissipée totale et
échauffement de l'air intérieur.

Comme EPLAN (« Gesamtverlustleistung berechnen ») :

- **Champ climatisé = lieu de montage** (`+S01`) : EPLAN porte la propriété de champ sur une armoire ou une plaque ; ici
  le champ est le lieu des pages d'implantation, et ses réglages sont portés par **son armoire** (premier objet `armoire`
  d'une page de vue de face du lieu, `proprietes["thermique"]`).
- **Puissance dissipée d'un appareil** = attribut `P_dissipee` de l'article (W, « Verlustleistung » importée des EDZ
  `P_ARTICLE_POWERDISSIPATION`) × quantité de l'article dans la fonction × **facteur de simultanéité** (« Gleichzeitig-
  keitsfaktor ») : celui de l'appareil (`Appareil.proprietes["simultaneite"]`), sinon celui du champ (1 par défaut : le
  cas le plus chargé ; EPLAN met 0 au projet, ce qui ne compte rien tant qu'on ne l'a pas réglé). Seuls les articles
  **placés** (vue de face ou de porte) comptent, comme dans EPLAN où l'appareil doit être dans le champ ; un appareil
  placé sans valeur est listé (`sans_valeur`) pour qu'on sache le total incomplet.
- **Échauffement** (IEC/TR 60890, méthode de Rittal Therm que lance EPLAN) : surface effective `A` de l'armoire selon
  son **installation** (sept cas de la norme : seule, accolée, adossée au mur…), coefficient de transmission `k` de la
  tôle d'acier (5,5 W/m²K) ; échauffement `ΔT = P / (k · A)`, température intérieure `Ti = Te + ΔT` ; puissance de
  refroidissement à prévoir `Q = P − k · A · (Ti max − Te)` si elle est positive. Dimensions : celles de l'article de
  l'armoire (largeur, hauteur, profondeur), sinon pas d'échauffement (la puissance reste donnée).
- **Contrôle** `implantation.thermique` : température intérieure au-dessus de la température admise.
- **Densité de puissance** (« Verlustleistungsdichte », vue thermique d'EPLAN, lot V5-2) : puissance dissipée de chaque
  appareil placé rapportée à la surface de son placement (W/dm²), en **cinq niveaux** relatifs à la plus forte densité
  de la page (niveau 5 : plus de 80 % du maximum) ; l'éditeur colore les appareils (Affichage › Densité de puissance),
  le bilan donne le point chaud (densité maximale et son repère). Choix : niveaux relatifs à la page plutôt que des
  seuils fixes en W/dm², pour que la vue montre toujours où sont les points chauds d'une armoire peu ou très chargée.
- **Répartition des pertes** (« Verlustleistungsverteilung », message P026099 d'EPLAN) : l'armoire est coupée en une
  moitié haute et une moitié basse ; contrôle `implantation.thermique_repartition` quand une moitié dissipe 25 % de plus
  que l'autre, seulement quand l'armoire a des réglages thermiques propres (comme EPLAN, qui ne compte rien tant que le
  facteur de simultanéité du projet n'est pas réglé : sans cela, toute armoire chargée en haut serait signalée) ; le
  bilan donne les deux moitiés et la hauteur du centre de dissipation (mm depuis le bas de l'armoire).

Écarts assumés (grille 16, E-16-187) : pas de lien avec un logiciel de climatisation (RiTherm, propriétaire), pas de
flux d'air ni de zones climatisées (données étendues Rittal), pas de fils routés dans le total.

**Jeux de barres** (E-16-189) : chaque jeu de barres d'une vue de face du champ dont le **courant d'emploi** est saisi
ajoute ses pertes au total (`tableau.db.depot_barres.pertes_jeu_barres` : W par mètre de barre × longueur × pôles
chargés, × facteur de simultanéité du champ) ; sans courant, il est listé dans `sans_valeur`. Il ne compte ni dans la
densité de puissance ni dans la répartition haut / bas (elles portent sur les appareils placés). Comme EPLAN, ce sont des valeurs indicatives : le fabricant de l'armoire vérifie la solution de climatisation.
"""

from __future__ import annotations

from math import ceil
from typing import Any

from sqlalchemy.orm import Session

from tableau.constats import Constat, Nombre, avertissement, msg
from tableau.db.depot import ErreurDepot
from tableau.db.depot_implantation import (
    INCHANGE,
    appareils_du_lieu,
    article_de,
    famille_vue,
    fonctions_placables,
    pages_implantation,
    placements_article,
    unites,
    verifier_implantation,
    vue,
)
from tableau.db.projets import Appareil, Projet, dans_structure, structure_de, texte_structure
from tableau.db.schemas import ObjetImplantation, Page, PlacementImplantation

INSTALLATIONS = ("libre", "mural", "extremite_libre", "extremite_murale", "milieu_libre", "milieu_mural", "milieu_mural_couvert")
"""Installation de l'armoire (IEC/TR 60890, tableau des surfaces effectives) : seule et libre de tous côtés, seule
contre un mur, en bout de rangée (libre ou contre un mur), au milieu d'une rangée (libre, contre un mur, contre un mur
et toit couvert)."""
NOMS_INSTALLATION = {
    "libre": "thermique.installation.libre", "mural": "thermique.installation.mural",
    "extremite_libre": "thermique.installation.extremite_libre", "extremite_murale": "thermique.installation.extremite_murale",
    "milieu_libre": "thermique.installation.milieu_libre", "milieu_mural": "thermique.installation.milieu_mural",
    "milieu_mural_couvert": "thermique.installation.milieu_mural_couvert",
}
"""Gabarit du nom de chaque installation (catalogue de textes)."""
K_TOLE = 5.5
"""Coefficient de transmission thermique de la tôle d'acier peinte (W/m²K)."""
DEFAUTS: dict[str, Any] = {"installation": "libre", "t_ext": 35.0, "t_int_max": 40.0, "simultaneite": 1.0}
"""Réglages d'un champ sans valeurs propres : armoire seule, 35 °C dehors (moyenne journalière maximale de l'air ambiant
de l'IEC 61439-1), 40 °C admis dedans, facteur de simultanéité 1."""
REGLAGES = tuple(DEFAUTS)


def surface_effective(installation: str, largeur: float, hauteur: float, profondeur: float) -> float:
    """Surface effective de refroidissement `A` (m²) d'une armoire de `largeur` × `hauteur` × `profondeur` (m) selon son
    installation (IEC/TR 60890 ; DIN VDE 0660-507) : 1,4 pour le toit, 1,8 pour une paroi libre (0,9 × 2 faces), le
    fond, une paroi couverte ou la face d'un mur comptent moins ou pas."""
    w, h, d = largeur, hauteur, profondeur
    return {
        "libre": 1.8 * h * (w + d) + 1.4 * w * d,
        "mural": 1.4 * w * (h + d) + 1.8 * d * h,
        "extremite_libre": 1.4 * d * (h + w) + 1.8 * w * h,
        "extremite_murale": 1.4 * h * (w + d) + 1.4 * w * d,
        "milieu_libre": 1.8 * w * h + 1.4 * w * d + d * h,
        "milieu_mural": 1.4 * w * (h + d) + d * h,
        "milieu_mural_couvert": 1.4 * w * h + 0.7 * w * d + d * h,
    }[installation]


def _nombre(valeur: Any, cle: str, minimum: float | None = None, maximum: float | None = None) -> float:
    try:
        v = float(str(valeur).replace(",", ".").strip())
    except ValueError:
        raise ErreurDepot(msg("refus.thermique.nombre", cle=cle, valeur=valeur)) from None
    if (minimum is not None and v < minimum) or (maximum is not None and v > maximum) or v != v:
        raise ErreurDepot(msg("refus.thermique.plage", cle=cle, valeur=valeur, min=Nombre(minimum), max=Nombre(maximum)))
    return v


def lire_simultaneite(valeur: Any) -> float:
    return _nombre(valeur, "simultaneite", 0, 1)


def reglages(armoire: ObjetImplantation | None) -> dict[str, Any]:
    """Réglages thermiques du champ : ceux de l'armoire, les manquants par défaut."""
    propres = ((armoire.proprietes or {}).get("thermique") or {}) if armoire is not None else {}
    return {k: propres.get(k, v) for k, v in DEFAUTS.items()}


def regler_thermique(session: Session, armoire: ObjetImplantation, installation: Any = INCHANGE, t_ext: Any = INCHANGE,
                     t_int_max: Any = INCHANGE, simultaneite: Any = INCHANGE) -> None:
    """Réglages thermiques du champ (lieu de montage) portés par son armoire ; une valeur vide (None, "") rend le défaut."""
    verifier_implantation(armoire.page)
    if armoire.type != "armoire":
        raise ErreurDepot(msg("refus.thermique.armoire", designation=armoire.designation))
    propres = dict((armoire.proprietes or {}).get("thermique") or {})
    for cle, valeur in (("installation", installation), ("t_ext", t_ext), ("t_int_max", t_int_max), ("simultaneite", simultaneite)):
        if valeur is INCHANGE:
            continue
        if valeur is None or str(valeur).strip() == "":
            propres.pop(cle, None)
        elif cle == "installation":
            v = str(valeur).strip().lower()
            if v not in INSTALLATIONS:
                raise ErreurDepot(msg("refus.thermique.installation", valeur=valeur, liste=", ".join(INSTALLATIONS)))
            propres[cle] = v
        elif cle == "simultaneite":
            propres[cle] = lire_simultaneite(valeur)
        else:
            propres[cle] = _nombre(valeur, cle, -60, 120)
    props = dict(armoire.proprietes or {})
    if propres:
        props["thermique"] = propres
    else:
        props.pop("thermique", None)
    armoire.proprietes = props
    session.flush()


def regler_simultaneite(session: Session, appareil: Appareil, valeur: Any) -> None:
    """Facteur de simultanéité propre à un appareil (0 à 1) ; vide : celui du champ."""
    props = dict(appareil.proprietes or {})
    if valeur is None or str(valeur).strip() == "":
        props.pop("simultaneite", None)
    else:
        props["simultaneite"] = lire_simultaneite(valeur)
    appareil.proprietes = props
    session.flush()


def simultaneite_appareil(appareil: Appareil) -> float | None:
    v = (appareil.proprietes or {}).get("simultaneite")
    return float(v) if v is not None else None


def puissance_article(article) -> float | None:
    """Puissance dissipée de l'article (W) : attribut `P_dissipee` (« Verlustleistung »)."""
    from tableau.db.depot_routage import _grandeur

    return _grandeur(article, "P_dissipee")


def _champs(session: Session, projet: Projet) -> list[tuple[Any, list[Page]]]:
    """Pages d'implantation groupées par lieu de montage (le champ climatisé), dans l'ordre des pages."""
    groupes: dict[Any, list[Page]] = {}
    for page in pages_implantation(session, projet):
        groupes.setdefault(page.lieu_id, []).append(page)
    return list(groupes.items())


def armoire_du_champ(pages: list[Page]) -> ObjetImplantation | None:
    """Armoire du champ : la première posée sur une page de vue de face du lieu."""
    for page in pages:
        if vue(page) == "face":
            for o in sorted(page.objets_implantation, key=lambda o: o.designation):
                if o.type == "armoire":
                    return o
    return None


def _code_lieu(ap: Appareil) -> str | None:
    r = structure_de(ap).get("+")
    return r.code if r is not None else None


def appareils_du_champ(projet: Projet, champs: list[tuple[Any, list[Page]]], lieu: Any, pages: list[Page]) -> list[Appareil]:
    """Appareils du champ (lieu de montage `lieu`, de pages `pages`) : ceux de son lieu qui ne sont pas dans un champ
    plus précis (`+S01.R1` est compté dans son propre champ, pas dans `+S01`)."""
    codes = {li: pg[0].lieu.code for li, pg in champs if li is not None}

    def champ_de(ap: Appareil) -> Any:
        code = _code_lieu(ap)
        meilleurs = [(len(c), li) for li, c in codes.items() if code is not None and (code == c or code.startswith(c + "."))]
        return max(meilleurs, key=lambda x: x[0])[1] if meilleurs else None

    return [ap for ap in appareils_du_lieu(projet, pages[0]) if lieu is None or champ_de(ap) == lieu]


NIVEAUX_DENSITE = 5
"""Niveaux de la vue de densité de puissance (comme EPLAN) : 1 (faible) à 5 (point chaud)."""
SEUIL_REPARTITION = 0.25
"""Écart des pertes entre la moitié haute et la moitié basse de l'armoire au-delà duquel le contrôle avertit (EPLAN : 25 %)."""


def puissance_placement(q: PlacementImplantation, facteur_champ: float = 1.0) -> float | None:
    """Puissance dissipée (W) de l'appareil placé : `P_dissipee` de son article × quantité × facteur de simultanéité
    (celui de l'appareil, sinon `facteur_champ`) ; None sans valeur."""
    f = q.fonction
    rang = q.rang_article or 0
    art = article_de(f, rang)
    p = puissance_article(art) if art is not None else None
    if p is None:
        return None
    quantite = (f.articles[rang].quantite or 1) if rang < len(f.articles) else 1
    propre = simultaneite_appareil(f.appareil)
    return p * quantite * (propre if propre is not None else facteur_champ)


def _facteur_page(session: Session, page: Page) -> float:
    """Facteur de simultanéité du champ de la page : celui de l'armoire de son lieu de montage."""
    pages = [p for p in pages_implantation(session, page.projet) if p.lieu_id == page.lieu_id]
    return float(reglages(armoire_du_champ(pages))["simultaneite"])


def densites(session: Session, page: Page) -> list[dict[str, Any]]:
    """Densité de puissance des appareils placés de la page (vue de face ou de porte) ayant une puissance dissipée :
    puissance (W), surface du placement (dm²), densité (W/dm²) et niveau 1 à 5 relatif à la plus forte de la page."""
    if famille_vue(page) != "montage":
        return []
    facteur = _facteur_page(session, page)
    sortie = []
    for q in sorted(page.placements_implantation, key=lambda q: (q.y, q.x)):
        p = puissance_placement(q, facteur)
        surface = q.largeur * q.hauteur / 10000  # mm² → dm²
        if p is None or surface <= 0:
            continue
        sortie.append({"id": str(q.id), "repere": q.fonction.repere, "puissance": round(p, 2), "surface": round(surface, 3),
                       "densite": round(p / surface, 2)})
    maximum = max((d["densite"] for d in sortie), default=0)
    for d in sortie:
        d["niveau"] = max(1, min(NIVEAUX_DENSITE, ceil(NIVEAUX_DENSITE * d["densite"] / maximum - 1e-9))) if maximum > 0 else 1
    return sortie


def repartition(session: Session, pages: list[Page], armoire: ObjetImplantation | None, facteur: float) -> dict[str, Any] | None:
    """Pertes de la moitié haute et de la moitié basse de l'armoire (appareils placés sur ses pages de vue de face,
    comptés par le centre de leur placement) et hauteur du centre de dissipation (mm depuis le bas de l'armoire)."""
    if armoire is None:
        return None
    milieu, bas = armoire.y + armoire.hauteur / 2, armoire.y + armoire.hauteur
    haut_w = bas_w = moment = 0.0
    for page in pages:
        if vue(page) != "face":
            continue
        for q in page.placements_implantation:
            p = puissance_placement(q, facteur)
            if not p:
                continue
            cy = q.y + q.hauteur / 2
            if cy < milieu:
                haut_w += p
            else:
                bas_w += p
            moment += p * (bas - cy)
    total = haut_w + bas_w
    if total <= 0:
        return None
    fort, faible = max(haut_w, bas_w), min(haut_w, bas_w)
    return {"haut": round(haut_w, 2), "bas": round(bas_w, 2), "centre": round(moment / total, 1),
            "desequilibre": fort >= faible * (1 + SEUIL_REPARTITION) and fort > 0,
            "ecart": round((fort / faible - 1) * 100, 1) if faible > 0 else None}


def bilans(session: Session, projet: Projet, filtre: dict[str, str] | None = None) -> list[dict[str, Any]]:
    """Bilan thermique de chaque champ (lieu de montage ayant des pages d'implantation) : appareils comptés, puissance
    dissipée totale et, si l'armoire a ses trois dimensions, échauffement, température intérieure et refroidissement."""
    from tableau.db.depot_schemas import nom_page

    champs = _champs(session, projet)
    sortie = []
    for lieu, pages in champs:
        if filtre and not dans_structure(pages[0], filtre):
            continue
        armoire = armoire_du_champ(pages)
        r = reglages(armoire)
        appareils, sans_valeur = [], []
        for ap in appareils_du_champ(projet, champs, lieu, pages):
            propre = simultaneite_appareil(ap)
            facteur = propre if propre is not None else float(r["simultaneite"])
            for f in fonctions_placables(ap):
                quantites = {i: af.quantite or 1 for i, af in enumerate(f.articles)}
                for rang, art in unites(f):
                    if not placements_article(f, rang, "montage"):
                        continue
                    p = puissance_article(art)
                    if p is None:
                        sans_valeur.append(f.repere)
                        continue
                    q = quantites.get(rang, 1)
                    appareils.append({"repere": f.repere, "appareil": ap.repere, "article": art.cle, "reference": art.reference,
                                      "p_unitaire": p, "quantite": q, "facteur": facteur, "facteur_propre": propre is not None,
                                      "puissance": round(p * q * facteur, 2), "genre": "appareil"})
        from tableau.db.depot_barres import pertes_jeu_barres

        for o in sorted((o for pg in pages if vue(pg) == "face" for o in pg.objets_implantation if o.type == "jeu_barres"),
                        key=lambda o: o.designation):
            pertes = pertes_jeu_barres(o)  # pertes des barres : W par mètre × pôles chargés, au courant d'emploi
            if pertes is None:
                sans_valeur.append(o.designation)
                continue
            facteur = float(r["simultaneite"])
            appareils.append({"repere": o.designation, "appareil": o.designation,
                              "article": o.article.cle if o.article is not None else None,
                              "reference": o.article.reference if o.article is not None else None,
                              "p_unitaire": round(pertes["par_metre"] * pertes["poles_charges"], 3), "quantite": pertes["longueur_m"],
                              "facteur": facteur, "facteur_propre": False, "puissance": round(pertes["puissance"] * facteur, 2),
                              "genre": "jeu_barres"})
        total = round(sum(a["puissance"] for a in appareils), 2)
        d = (armoire.article.dimensions or {}) if armoire is not None and armoire.article is not None else {}
        largeur, hauteur, profondeur = (float(d[k]) if d.get(k) else None for k in ("largeur", "hauteur", "profondeur"))
        if armoire is not None and largeur is None:  # armoire sans article : ses cotes de face, pas de profondeur
            largeur, hauteur = armoire.largeur, armoire.hauteur
        surface = echauffement = t_int = refroidissement = None
        if largeur and hauteur and profondeur:
            surface = round(surface_effective(r["installation"], largeur / 1000, hauteur / 1000, profondeur / 1000), 3)
            echauffement = round(total / (K_TOLE * surface), 1)
            t_int = round(float(r["t_ext"]) + echauffement, 1)
            refroidissement = round(max(0.0, total - K_TOLE * surface * (float(r["t_int_max"]) - float(r["t_ext"]))), 1)
        page0 = pages[0]
        chaud = max((d for p in pages for d in densites(session, p)), key=lambda d: d["densite"], default=None)
        sortie.append({
            "lieu": page0.lieu.texte if page0.lieu is not None else None, "structure": texte_structure(page0),
            "armoire": armoire.designation if armoire is not None else None, "armoire_id": str(armoire.id) if armoire is not None else None,
            "page": nom_page(armoire.page) if armoire is not None else nom_page(page0),
            "article": armoire.article.cle if armoire is not None and armoire.article is not None else None,
            "largeur": largeur, "hauteur": hauteur, "profondeur": profondeur,
            **r, "propres": sorted(((armoire.proprietes or {}).get("thermique") or {}) if armoire is not None else {}),
            "k": K_TOLE, "surface": surface, "puissance": total, "echauffement": echauffement, "t_int": t_int,
            "refroidissement": refroidissement, "depasse": t_int is not None and t_int > float(r["t_int_max"]),
            "appareils": appareils, "sans_valeur": sorted(set(sans_valeur)),
            "densite_max": chaud["densite"] if chaud else None, "point_chaud": chaud["repere"] if chaud else None,
            "repartition": repartition(session, pages, armoire, float(r["simultaneite"])),
        })
    return sortie


def controler_thermique(session: Session, projet: Projet) -> list[Constat]:
    """`implantation.thermique` : champ dont la température intérieure calculée dépasse la température admise."""
    c = []
    for b in bilans(session, projet):
        if b["depasse"]:
            c.append(avertissement("implantation.thermique", msg(
                "implantation.thermique", armoire=b["armoire"] or "", t_int=Nombre(b["t_int"]), t_int_max=Nombre(b["t_int_max"]),
                puissance=Nombre(b["puissance"]), refroidissement=Nombre(b["refroidissement"])), b["lieu"] or b["page"]))
        rep = b["repartition"]
        if rep and rep["desequilibre"] and b["propres"]:  # seulement si la conception thermique de l'armoire est réglée
            c.append(avertissement("implantation.thermique_repartition", msg(
                "implantation.thermique_repartition", armoire=b["armoire"] or "", haut=Nombre(rep["haut"]), bas=Nombre(rep["bas"]),
                centre=Nombre(rep["centre"])), b["lieu"] or b["page"]))
    return c


def lignes(session: Session, projet: Projet, filtre: dict[str, str]) -> tuple[list[dict], list[dict]]:
    """Collections de rapport `thermique` (une ligne par champ, sans le détail) et `dissipation` (une ligne par appareil
    compté, avec le lieu) ; champs dans le filtre de structure (`+`)."""
    champs, details = [], []
    for b in bilans(session, projet, filtre):
        rep = b["repartition"] or {}
        champs.append({k: v for k, v in b.items() if k not in ("appareils", "sans_valeur", "propres", "repartition")}
                      | {"appareils": len(b["appareils"]), "sans_valeur": ", ".join(b["sans_valeur"]),
                         "pertes_haut": rep.get("haut"), "pertes_bas": rep.get("bas"), "centre_dissipation": rep.get("centre")})
        details += [{**a, "lieu": b["lieu"], "armoire": b["armoire"]} for a in b["appareils"]]
    return champs, details


__all__ = ["DEFAUTS", "INSTALLATIONS", "NOMS_INSTALLATION", "K_TOLE", "NIVEAUX_DENSITE", "REGLAGES", "SEUIL_REPARTITION",
           "appareils_du_champ", "armoire_du_champ", "bilans", "controler_thermique", "densites", "lignes", "puissance_placement", "repartition",
           "lire_simultaneite", "puissance_article", "reglages", "regler_simultaneite", "regler_thermique",
           "simultaneite_appareil", "surface_effective"]
