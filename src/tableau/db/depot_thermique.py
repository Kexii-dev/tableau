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

Écarts assumés (grille 16, E-16-187) : pas de densité de puissance ni de carte de chaleur, pas de lien avec un logiciel
de climatisation, pas de barres (pertes I²R) ni de fils routés dans le total. Comme EPLAN, ce sont des valeurs
indicatives : le fabricant de l'armoire vérifie la solution de climatisation.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from tableau.constats import Constat, Nombre, avertissement, msg
from tableau.db.depot import ErreurDepot
from tableau.db.depot_implantation import (
    INCHANGE,
    appareils_du_lieu,
    fonctions_placables,
    pages_implantation,
    placements_article,
    unites,
    verifier_implantation,
    vue,
)
from tableau.db.projets import Appareil, Projet, dans_structure, structure_de, texte_structure
from tableau.db.schemas import ObjetImplantation, Page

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


def bilans(session: Session, projet: Projet, filtre: dict[str, str] | None = None) -> list[dict[str, Any]]:
    """Bilan thermique de chaque champ (lieu de montage ayant des pages d'implantation) : appareils comptés, puissance
    dissipée totale et, si l'armoire a ses trois dimensions, échauffement, température intérieure et refroidissement."""
    from tableau.db.depot_schemas import nom_page

    champs = _champs(session, projet)
    codes = {lieu: pages[0].lieu.code for lieu, pages in champs if lieu is not None}

    def champ_de(ap: Appareil) -> Any:
        """Le champ le plus précis dont le lieu contient l'appareil (`+S01.R1` avant `+S01`)."""
        code = _code_lieu(ap)
        meilleurs = [(len(c), lieu) for lieu, c in codes.items() if code is not None and (code == c or code.startswith(c + "."))]
        return max(meilleurs, key=lambda x: x[0])[1] if meilleurs else None

    sortie = []
    for lieu, pages in champs:
        if filtre and not dans_structure(pages[0], filtre):
            continue
        armoire = armoire_du_champ(pages)
        r = reglages(armoire)
        appareils, sans_valeur = [], []
        for ap in appareils_du_lieu(projet, pages[0]):
            if lieu is not None and champ_de(ap) != lieu:
                continue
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
                                      "puissance": round(p * q * facteur, 2)})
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
    return c


def lignes(session: Session, projet: Projet, filtre: dict[str, str]) -> tuple[list[dict], list[dict]]:
    """Collections de rapport `thermique` (une ligne par champ, sans le détail) et `dissipation` (une ligne par appareil
    compté, avec le lieu) ; champs dans le filtre de structure (`+`)."""
    champs, details = [], []
    for b in bilans(session, projet, filtre):
        champs.append({k: v for k, v in b.items() if k not in ("appareils", "sans_valeur", "propres")}
                      | {"appareils": len(b["appareils"]), "sans_valeur": ", ".join(b["sans_valeur"])})
        details += [{**a, "lieu": b["lieu"], "armoire": b["armoire"]} for a in b["appareils"]]
    return champs, details


__all__ = ["DEFAUTS", "INSTALLATIONS", "NOMS_INSTALLATION", "K_TOLE", "REGLAGES", "armoire_du_champ", "bilans", "controler_thermique", "lignes",
           "lire_simultaneite", "puissance_article", "reglages", "regler_simultaneite", "regler_thermique",
           "simultaneite_appareil", "surface_effective"]
