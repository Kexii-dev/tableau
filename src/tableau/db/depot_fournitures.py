"""Articles du projet sans appareil et navigateur de nomenclature, comme EPLAN (écarts E-13-080 et E-13-077).

**Fourniture** (« Projektartikel » d'EPLAN) : un article du profil et sa quantité, attachés au projet et à aucun
appareil — pièces à fournir avec la livraison, petit matériel d'installation (vis, étiquettes, câble acheté au mètre).
Comme dans EPLAN, elle n'a ni repère ni structure (sa colonne « Betriebsmittelkennzeichen » est vide) et s'ajoute par
la sélection d'articles du navigateur de nomenclature (« Projektartikel hinzufügen », plusieurs à la fois). Un même
article n'est fourniture qu'une fois par projet : on en change la quantité. Elle se compte à la pièce ; un article de
câble (non confectionné) se compte en mètres, comme un câble du schéma. Elle sort dans la nomenclature du projet
entier, pas dans celle d'une structure (`nomenclature.calculer`).

**Navigateur de nomenclature** (« Stückliste-Navigator » d'EPLAN) : `lire_navigateur` rend les articles employés par
le projet sous deux formes, celles des deux vues d'EPLAN :

- `articles` (vue arbre, par article) : un nœud par article, avec sa quantité totale et ses **emplois** — les
  appareils (fonctions principales), ponts de bornier, objets d'implantation, barres de phase et fournitures qui le
  portent ;
- `lignes` (vue liste, par appareil) : une ligne par emploi, la colonne `repere` vide pour une fourniture.

Chaque emploi dit son `genre` : `appareil` (article d'une fonction : quantité modifiable ici, article échangé par les
commandes de l'appareil), `fourniture` (quantité et article modifiables, suppression) ou `calcule` (pont, objet
d'implantation, barre de phase, câble compté en mètres, composant d'un ensemble, accessoire : lecture seule ici, il se
modifie là où il vit). Les lignes sont celles de la nomenclature (`nomenclature.calculer`) : ce que le navigateur
montre est ce que les rapports comptent ; s'y ajoutent, comme dans EPLAN (« Betriebsmittel ohne Artikel »), les
appareils sans article (`sans_article`).

Contrôle `fourniture.article_abandonne` (comme `appareil.article_abandonne`, 007024 d'EPLAN). Un article inconnu du
profil ou une quantité qui n'est pas un nombre positif sont refusés à la saisie ; à l'import XML, une fourniture dont
l'article manque au profil cible est laissée de côté et signalée (`import.article_absent`).
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from tableau.constats import Constat, avertissement, msg
from tableau.db import journal as _journal  # noqa: F401  (branche le journal automatique)
from tableau.db.depot import ErreurDepot
from tableau.db.depot_projets import _article
from tableau.db.projets import Appareil, ArticleFonction, Projet, texte_structure
from tableau.db.schemas import Fourniture

INCHANGE: Any = object()
QUANTITE_MAX = 1_000_000


def fournitures_du_projet(session: Session, projet: Projet) -> list[Fourniture]:
    """Fournitures du projet, triées par article (EPLAN les range par ordre alphabétique dans l'arbre)."""
    return sorted(session.scalars(select(Fourniture).where(Fourniture.projet_id == projet.id)), key=lambda f: f.article.cle)


def lire_quantite(valeur: Any) -> float:
    """Quantité saisie (`3`, `"2,5"`) : un nombre positif, sinon refus."""
    try:
        if isinstance(valeur, bool):
            raise ValueError
        q = float(str(valeur).strip().replace(",", "."))
    except (TypeError, ValueError):
        q = 0.0
    if not 0 < q < QUANTITE_MAX:  # NaN compris (toute comparaison est fausse)
        raise ErreurDepot(msg("refus.fournitures.quantite", valeur=str(valeur)))
    return q


def fourniture_par_article(session: Session, projet: Projet, article: str) -> Fourniture:
    """Fourniture du projet désignée par son article (`fabricant:reference`, ou la référence seule si elle est unique)."""
    cle = str(article or "").strip()
    trouvees = [f for f in fournitures_du_projet(session, projet)
                if f.article.cle == cle or (":" not in cle and f.article.reference.lower() == cle.lower())]
    if len(trouvees) != 1:
        raise ErreurDepot(msg("refus.fournitures.inconnue", article=cle))
    return trouvees[0]


def _libre(session: Session, projet: Projet, article, sauf: Fourniture | None = None) -> None:
    for f in fournitures_du_projet(session, projet):
        if f is not sauf and f.article_id == article.id:
            raise ErreurDepot(msg("refus.fournitures.existe", article=article.cle))


def ajouter_fourniture(session: Session, projet: Projet, article: Any, quantite: Any = 1) -> Fourniture:
    """Ajoute au projet un article sans appareil (« Projektartikel hinzufügen » d'EPLAN)."""
    cle = str(article or "").strip()
    if not cle:
        raise ErreurDepot(msg("refus.fournitures.article"))
    art = _article(session, projet.profil, cle)
    _libre(session, projet, art)
    f = Fourniture(projet=projet, article=art, quantite=lire_quantite(quantite))
    session.add(f)
    session.flush()
    return f


def ajouter_fournitures(session: Session, projet: Projet, articles: Iterable[Any]) -> list[Fourniture]:
    """Plusieurs articles d'un coup (la sélection multiple du dialogue d'EPLAN) : des clés, ou `{article, quantite}`.
    Tout ou rien : un refus n'en ajoute aucun (la transaction de l'appelant est défaite)."""
    sortie = []
    for x in articles or []:
        if isinstance(x, dict):
            q = x.get("quantite")
            sortie.append(ajouter_fourniture(session, projet, x.get("article"), 1 if q in (None, "") else q))
        else:
            sortie.append(ajouter_fourniture(session, projet, x))
    if not sortie:
        raise ErreurDepot(msg("refus.fournitures.article"))
    return sortie


def modifier_fourniture(session: Session, f: Fourniture, article: Any = INCHANGE, quantite: Any = INCHANGE) -> None:
    """Quantité, ou échange de l'article (« Artikel austauschen » d'EPLAN : la quantité reste)."""
    if article is not INCHANGE:
        cle = str(article or "").strip()
        if not cle:
            raise ErreurDepot(msg("refus.fournitures.article"))
        art = _article(session, f.projet.profil, cle)
        _libre(session, f.projet, art, sauf=f)
        f.article = art
    if quantite is not INCHANGE:
        f.quantite = lire_quantite(quantite)
    session.flush()


def supprimer_fourniture(session: Session, f: Fourniture) -> None:
    session.delete(f)
    session.flush()


def unite_fourniture(article) -> str | None:
    """`m` pour un article de câble non confectionné (acheté au mètre), sinon rien : des pièces."""
    from tableau.db.depot_cables import article_est_cable, article_est_confectionne

    return "m" if article_est_cable(article) and not article_est_confectionne(article) else None


def decrire(f: Fourniture, langue: str | None = None, defaut: str | None = None) -> dict[str, Any]:
    from tableau.db.nomenclature import texte_langue

    a = f.article
    return {"id": str(f.id), "article": a.cle, "fabricant": a.fabricant.code, "reference": a.reference,
            "designation": texte_langue(a.designation, langue or f.projet.langue_sortie, defaut), "categorie": a.categorie,
            "quantite": f.quantite, "unite": unite_fourniture(a), "abandonne": bool(a.abandonne), "remplacant": a.remplacant}


def lire_fournitures(session: Session, projet: Projet) -> list[dict[str, Any]]:
    """Fournitures du projet : `id`, `article`, `fabricant`, `reference`, `designation` (langue de sortie), `categorie`,
    `quantite`, `unite` (`m` pour un câble), `abandonne`, `remplacant`."""
    defaut = projet.version_standard.contenu["organisation"]["langue_defaut"]
    return [decrire(f, projet.langue_sortie, defaut) for f in fournitures_du_projet(session, projet)]


def controler_fournitures(session: Session, projet: Projet) -> list[Constat]:
    """`fourniture.article_abandonne` : fourniture dont l'article est abandonné (avec son remplacement s'il est connu)."""
    c: list[Constat] = []
    for f in fournitures_du_projet(session, projet):
        a = f.article
        if a.abandonne:
            texte = (msg("fourniture.article_abandonne.remplacant", article=a.cle, remplacant=a.remplacant) if a.remplacant
                     else msg("fourniture.article_abandonne", article=a.cle))
            c.append(avertissement("fourniture.article_abandonne", texte, a.cle))
    return c


# --- quantité d'un article d'appareil (édition en place du navigateur) ---------------------------------------------------


def regler_quantite_article(session: Session, af: ArticleFonction, quantite: Any) -> None:
    """Quantité d'un article d'une fonction (« Artikel bearbeiten », champ « Stückzahl », du navigateur d'EPLAN)."""
    af.quantite = lire_quantite(quantite)
    session.flush()


# --- navigateur de nomenclature ------------------------------------------------------------------------------------------

_CHAMPS_ARTICLE = ("article", "fabricant", "fabricant_nom", "reference", "designation", "categorie", "numero_position",
                   "abandonne", "remplacant", "fournisseur", "reference_fournisseur", "prix", "devise")


def lire_navigateur(session: Session, projet: Projet) -> dict[str, Any]:
    """Données du navigateur de nomenclature : `lignes` (vue liste, par appareil : une par emploi d'un article),
    `articles` (vue arbre, par article : `quantites` par unité — `""` : pièces — et `emplois`, les `cle` de ses lignes),
    `sans_article` (appareils sans article) et `constats` de la nomenclature (objets `Constat`). Voir le module."""
    from tableau.db.nomenclature import calculer

    n = calculer(session, projet)
    # Emploi modifiable d'une ligne d'appareil : l'`ArticleFonction` de même fonction (repère) et de même article.
    directs: dict[tuple[str, str], list[ArticleFonction]] = {}
    appareils: dict[str, Appareil] = {}
    for ap in projet.appareils:
        for f in ap.principales:
            appareils[f.repere] = ap
            for af in f.articles:
                directs.setdefault((f.repere, af.article.cle), []).append(af)
    fournitures = {f.article.cle: f for f in fournitures_du_projet(session, projet)}
    lignes: list[dict[str, Any]] = []
    for i, l in enumerate(n.lignes):
        d = {"cle": str(i), "repere": l.repere, "structure": l.structure, "libelle": l.libelle, "type": l.type,
             "article": l.article, "fabricant": l.fabricant, "fabricant_nom": l.fabricant_nom, "reference": l.reference,
             "designation": l.designation, "categorie": l.categorie, "quantite": l.quantite, "unite": l.unite,
             "numero_position": l.numero_position, "abandonne": l.abandonne, "remplacant": l.remplacant,
             "fournisseur": l.fournisseur, "reference_fournisseur": l.reference_fournisseur, "prix": l.prix, "devise": l.devise,
             "montant": l.montant, "fourniture": l.fourniture, "genre": "calcule", "id": None, "appareil": None}
        ap = None if l.fourniture else appareils.get(l.repere)
        if ap is not None:
            d["appareil"] = str(ap.id)
        if l.fourniture and l.type == "article" and l.article in fournitures:
            d.update(genre="fourniture", id=str(fournitures[l.article].id))
        elif ap is not None and l.type == "article" and l.unite is None:  # un câble en mètres se règle par sa longueur
            candidats = directs.get((l.repere, l.article or ""), [])
            if candidats:
                d.update(genre="appareil", id=str(candidats.pop(0).id))
        lignes.append(d)
    articles: dict[str, dict[str, Any]] = {}
    for d in lignes:
        a = articles.get(d["article"])
        if a is None:
            a = articles[d["article"]] = {**{k: d[k] for k in _CHAMPS_ARTICLE}, "quantites": {}, "emplois": []}
        unite = d["unite"] or ""
        a["quantites"][unite] = round(a["quantites"].get(unite, 0) + d["quantite"], 4)
        a["emplois"].append(d["cle"])
    sans = sorted(({"appareil": str(ap.id), "repere": ap.repere, "structure": texte_structure(ap)}
                   for ap in projet.appareils if ap.cable_id is None and not any(f.articles for f in ap.principales)),
                  key=lambda x: x["repere"])
    return {"lignes": lignes,
            "articles": sorted(articles.values(), key=lambda a: (a["fabricant"] or "", a["reference"] or "")),
            "sans_article": sans, "constats": list(n.constats)}


__all__ = ["INCHANGE", "ajouter_fourniture", "ajouter_fournitures", "controler_fournitures", "decrire", "fourniture_par_article",
           "fournitures_du_projet", "lire_fournitures", "lire_navigateur", "lire_quantite", "modifier_fourniture",
           "regler_quantite_article", "supprimer_fourniture", "unite_fourniture"]
