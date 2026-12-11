"""Articles du projet sans appareil et navigateur de nomenclature, comme EPLAN (écarts E-13-080 et E-13-077).

**Fourniture** (« Projektartikel » d'EPLAN) : un article du profil et sa quantité, attachés au projet et à aucun
appareil — pièces à fournir avec la livraison, petit matériel d'installation (vis, étiquettes, câble acheté au mètre).
Comme dans EPLAN, elle n'a pas de repère (sa colonne « Betriebsmittelkennzeichen » est vide) et s'ajoute par la
sélection d'articles du navigateur de nomenclature (« Projektartikel hinzufügen », plusieurs à la fois).

- **Structure** (facultative) : une fourniture peut être rattachée à une structure du projet, en général un lieu de
  montage (`+S01`, `=A1+S01`). Sans structure, elle tient au projet entier. Avec, elle sort aussi dans la nomenclature
  de cette structure (`nomenclature.calculer(..., structure="+S01")`, même règle que les appareils : niveaux inférieurs
  compris) et toujours dans celle du projet entier. La structure se lit avec `lire_structure` (mal formée : refus),
  s'écrit dans l'ordre des aspects (`+S01=A1` → `=A1+S01`) et doit désigner des repères du projet (ou un niveau
  supérieur de l'un d'eux) ; le type de document (`&`) n'est pas admis, comme pour un appareil. Elle est gardée par son
  texte : un repère renommé est suivi (`suivre_repere_renomme`), un repère cité ne se supprime pas
  (`depot_organiser.usages_repere`).
- **Unicité** : un même article n'est fourniture qu'une fois **par structure** (la structure vide compte comme une
  valeur) : on en change la quantité. Une fourniture se désigne donc par son article et sa structure
  (`fourniture_par_article`).
- **Remarque** libre (« à livrer en vrac »), reprise dans la ligne de nomenclature (`remarque`).
- **Unité** (`unite_fourniture`, seule source de la règle) : à la pièce ; en mètres (`m`, quantité décimale) pour un
  article de câble non confectionné, comme un câble du schéma, et pour un rail, une goulotte ou une barre de cuivre
  (`CATEGORIES_AU_METRE` : les profilés que la nomenclature compte déjà à la longueur posée en implantation).

**Navigateur de nomenclature** (« Stückliste-Navigator » d'EPLAN) : `lire_navigateur` rend les articles employés par
le projet sous deux formes, celles des deux vues d'EPLAN :

- `articles` (vue arbre, par article) : un nœud par article, avec sa quantité totale et ses **emplois** — les
  appareils (fonctions principales), ponts de bornier, objets d'implantation, barres de phase et fournitures qui le
  portent ;
- `lignes` (vue liste, par appareil) : une ligne par emploi, la colonne `repere` vide pour une fourniture, sa
  `structure` et sa `remarque` renseignées.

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

from tableau.constats import Constat, avertissement, joindre, msg
from tableau.db import journal as _journal  # noqa: F401  (branche le journal automatique)
from tableau.db.depot import ErreurDepot
from tableau.db.depot_projets import _article
from tableau.db.projets import ASPECTS, ASPECTS_APPAREIL, Appareil, ArticleFonction, Projet, texte_structure
from tableau.db.schemas import Fourniture

INCHANGE: Any = object()
QUANTITE_MAX = 1_000_000
REMARQUE_MAX = 2000
CATEGORIES_AU_METRE = ("mecanique/rail", "mecanique/goulotte", "mecanique/barre")
"""Catégories d'articles comptés en mètres : rail, goulotte, barre de cuivre — les profilés que la nomenclature compte
à la longueur posée quand ils sont des objets d'implantation (une sous-catégorie, `mecanique/rail/din35`, en est)."""


def fournitures_du_projet(session: Session, projet: Projet) -> list[Fourniture]:
    """Fournitures du projet, triées par article (EPLAN les range par ordre alphabétique dans l'arbre), puis par
    structure (celle du projet entier d'abord)."""
    return sorted(session.scalars(select(Fourniture).where(Fourniture.projet_id == projet.id)),
                  key=lambda f: (f.article.cle, f.structure))


def texte_de_structure(valeurs: dict[str, str]) -> str:
    """Codes par aspect → texte dans l'ordre des aspects (`{"+": "S01", "=": "A1"}` → `=A1+S01`)."""
    return "".join(f"{a}{valeurs[a]}" for a in ASPECTS if a in valeurs)


def lire_structure_fourniture(projet: Projet | None, valeur: Any) -> str:
    """Structure saisie pour une fourniture, réécrite dans l'ordre des aspects ; vide : le projet entier. Refus :
    texte mal formé (`lire_structure`), aspect `&` (type de document, réservé aux pages), repère inconnu du projet
    (chaque aspect doit désigner un repère du projet ou un niveau supérieur de l'un d'eux). `projet` absent : la forme
    seule est contrôlée (import XML : les repères viennent du fichier)."""
    from tableau.db.depot_projets import _CODE_STRUCTURE, lire_structure

    texte = str(valeur or "").strip()
    if not texte:
        return ""
    valeurs = lire_structure(texte)
    for aspect, code in valeurs.items():
        if aspect not in ASPECTS_APPAREIL:
            raise ErreurDepot(msg("refus.projets.appliquer_structure", aspect=aspect, liste=" ".join(ASPECTS_APPAREIL)))
        if not _CODE_STRUCTURE.match(code):
            raise ErreurDepot(msg("refus.projets.repere_structure.2", code=code))
        if projet is not None and not any(r.aspect == aspect and (r.code == code or r.code.startswith(code + "."))
                                          for r in projet.structures):
            raise ErreurDepot(msg("refus.fournitures.structure_inconnue", structure=f"{aspect}{code}"))
    normalisee = texte_de_structure(valeurs)
    if len(normalisee) > 200:
        raise ErreurDepot(msg("refus.projets.lire_structure", texte=texte))
    return normalisee


def lire_remarque(valeur: Any) -> str:
    """Remarque saisie : texte libre sur une ligne, espaces de bord retirés ; vide : aucune."""
    texte = " ".join(str(valeur or "").split())
    if len(texte) > REMARQUE_MAX:
        raise ErreurDepot(msg("refus.fournitures.remarque", n=REMARQUE_MAX))
    return texte


def ou_fourniture(structure: str) -> Any:
    """Où tient la fourniture, pour un message : sa structure, ou « projet entier » (texte traduit avec le message)."""
    return structure or msg("fournitures.projet_entier")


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


def fourniture_par_article(session: Session, projet: Projet, article: str, structure: Any = None) -> Fourniture:
    """Fourniture du projet désignée par son article (`fabricant:reference`, ou la référence seule si elle est unique)
    et sa structure : `structure` vide (`""`) désigne celle du projet entier, `+S01` celle de ce lieu. `structure`
    absente (`None`) : l'article suffit s'il n'est fourniture qu'une fois, sinon refus (désignation ambiguë)."""
    cle = str(article or "").strip()
    trouvees = [f for f in fournitures_du_projet(session, projet)
                if f.article.cle == cle or (":" not in cle and f.article.reference.lower() == cle.lower())]
    if structure is not None:
        from tableau.db.depot_projets import lire_structure

        voulue = texte_de_structure(lire_structure(str(structure).strip()))
        trouvees = [f for f in trouvees if f.structure == voulue]
        if len(trouvees) != 1:
            raise ErreurDepot(msg("refus.fournitures.inconnue_structure", article=cle, structure=ou_fourniture(voulue)))
    elif len(trouvees) > 1:
        raise ErreurDepot(msg("refus.fournitures.ambigue", article=cle,
                              liste=joindre(ou_fourniture(f.structure) for f in trouvees)))
    elif not trouvees:
        raise ErreurDepot(msg("refus.fournitures.inconnue", article=cle))
    return trouvees[0]


def _libre(session: Session, projet: Projet, article, structure: str, sauf: Fourniture | None = None) -> None:
    """Un article une seule fois par structure (la structure vide compte comme une valeur)."""
    for f in fournitures_du_projet(session, projet):
        if f is not sauf and f.article_id == article.id and f.structure == structure:
            raise ErreurDepot(msg("refus.fournitures.existe_structure", article=article.cle, structure=structure) if structure
                              else msg("refus.fournitures.existe", article=article.cle))


def ajouter_fourniture(session: Session, projet: Projet, article: Any, quantite: Any = 1, structure: Any = None,
                       remarque: Any = None) -> Fourniture:
    """Ajoute au projet un article sans appareil (« Projektartikel hinzufügen » d'EPLAN), rattaché ou non à une
    structure (`+S01` ; vide : le projet entier), avec ou sans remarque."""
    cle = str(article or "").strip()
    if not cle:
        raise ErreurDepot(msg("refus.fournitures.article"))
    art = _article(session, projet.profil, cle)
    lieu = lire_structure_fourniture(projet, structure)
    _libre(session, projet, art, lieu)
    f = Fourniture(projet=projet, article=art, quantite=lire_quantite(quantite), structure=lieu, remarque=lire_remarque(remarque))
    session.add(f)
    session.flush()
    return f


def ajouter_fournitures(session: Session, projet: Projet, articles: Iterable[Any], structure: Any = None,
                        remarque: Any = None) -> list[Fourniture]:
    """Plusieurs articles d'un coup (la sélection multiple du dialogue d'EPLAN) : des clés, ou
    `{article, quantite, structure, remarque}` ; `structure` et `remarque` valent pour les articles qui ne donnent pas
    les leurs. Tout ou rien : un refus n'en ajoute aucun (la transaction de l'appelant est défaite)."""
    sortie = []
    for x in articles or []:
        if isinstance(x, dict):
            q = x.get("quantite")
            sortie.append(ajouter_fourniture(session, projet, x.get("article"), 1 if q in (None, "") else q,
                                             x["structure"] if x.get("structure") is not None else structure,
                                             x["remarque"] if x.get("remarque") is not None else remarque))
        else:
            sortie.append(ajouter_fourniture(session, projet, x, structure=structure, remarque=remarque))
    if not sortie:
        raise ErreurDepot(msg("refus.fournitures.article"))
    return sortie


def modifier_fourniture(session: Session, f: Fourniture, article: Any = INCHANGE, quantite: Any = INCHANGE,
                        structure: Any = INCHANGE, remarque: Any = INCHANGE) -> None:
    """Quantité, échange de l'article (« Artikel austauschen » d'EPLAN : la quantité reste), structure de rattachement
    (vide : le projet entier) ou remarque (vide : effacée). L'article reste unique dans sa structure. Tout ou rien :
    un refus ne change rien."""
    art, lieu = f.article, f.structure
    if article is not INCHANGE:
        cle = str(article or "").strip()
        if not cle:
            raise ErreurDepot(msg("refus.fournitures.article"))
        art = _article(session, f.projet.profil, cle)
    if structure is not INCHANGE:
        lieu = lire_structure_fourniture(f.projet, structure)
    nouvelle_quantite = lire_quantite(quantite) if quantite is not INCHANGE else f.quantite
    nouvelle_remarque = lire_remarque(remarque) if remarque is not INCHANGE else f.remarque
    if art is not f.article or lieu != f.structure:
        _libre(session, f.projet, art, lieu, sauf=f)
    f.article, f.structure, f.quantite, f.remarque = art, lieu, nouvelle_quantite, nouvelle_remarque
    session.flush()


def suivre_repere_renomme(session: Session, projet: Projet, aspect: str, ancien: str, nouveau: str) -> None:
    """Les fournitures rattachées au repère de structure renommé le suivent (elles le désignent par son texte)."""
    from tableau.db.depot_projets import lire_structure

    for f in fournitures_du_projet(session, projet):
        if not f.structure:
            continue
        valeurs = lire_structure(f.structure)
        if valeurs.get(aspect) == ancien:
            valeurs[aspect] = nouveau
            f.structure = texte_de_structure(valeurs)


def supprimer_fourniture(session: Session, f: Fourniture) -> None:
    session.delete(f)
    session.flush()


def completer_structure(session: Session, projet: Projet, codes: dict[str, str], aspects: Iterable[str]) -> dict[str, str]:
    """Structure d'une fourniture complétée des aspects qu'elle ne dit pas, quand le projet les fixe : `+S01` vaut
    `=A1+S01` si le lieu de montage S01 n'existe que sous l'installation A1 (appareils et pages qui y sont). Un aspect
    qui prend plusieurs valeurs, ou aucune, reste absent (la fourniture ne sort alors pas dans ce filtre)."""
    from tableau.db.projets import codes_dans_structure, structure_de

    manquants = [a for a in aspects if a not in codes]
    if not manquants or not codes:
        return codes
    valeurs: dict[str, set[str | None]] = {a: set() for a in manquants}
    from tableau.db.schemas import Page

    pages = session.scalars(select(Page).where(Page.projet_id == projet.id))
    for objet in [*projet.appareils, *pages]:
        o = {a: r.code for a, r in structure_de(objet).items()}
        if codes_dans_structure(o, codes):
            for a in manquants:
                valeurs[a].add(o.get(a))
    complets = dict(codes)
    for a, v in valeurs.items():
        if len(v) == 1 and None not in v:
            complets[a] = v.pop()
    return complets


def unite_fourniture(article) -> str | None:
    """Unité de la quantité d'une fourniture : `m` pour un article acheté au mètre — câble non confectionné, rail,
    goulotte, barre de cuivre (`CATEGORIES_AU_METRE`) —, sinon rien : des pièces. Seule source de cette règle : la
    nomenclature, le navigateur, l'API et la ligne de commande la lisent ici."""
    from tableau.db.depot_cables import article_est_cable, article_est_confectionne

    if article_est_cable(article) and not article_est_confectionne(article):
        return "m"
    categorie = article.categorie or ""
    return "m" if any(categorie == c or categorie.startswith(c + "/") for c in CATEGORIES_AU_METRE) else None


def decrire(f: Fourniture, langue: str | None = None, defaut: str | None = None) -> dict[str, Any]:
    from tableau.db.nomenclature import texte_langue

    a = f.article
    return {"id": str(f.id), "article": a.cle, "fabricant": a.fabricant.code, "reference": a.reference,
            "designation": texte_langue(a.designation, langue or f.projet.langue_sortie, defaut), "categorie": a.categorie,
            "quantite": f.quantite, "unite": unite_fourniture(a), "structure": f.structure, "remarque": f.remarque,
            "abandonne": bool(a.abandonne), "remplacant": a.remplacant}


def lire_fournitures(session: Session, projet: Projet) -> list[dict[str, Any]]:
    """Fournitures du projet : `id`, `article`, `fabricant`, `reference`, `designation` (langue de sortie), `categorie`,
    `quantite`, `unite` (`m` pour un câble, un rail, une goulotte, une barre), `structure` (vide : projet entier),
    `remarque`, `abandonne`, `remplacant`."""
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
    fournitures = {(f.article.cle, f.structure): f for f in fournitures_du_projet(session, projet)}
    lignes: list[dict[str, Any]] = []
    for i, l in enumerate(n.lignes):
        d = {"cle": str(i), "repere": l.repere, "structure": l.structure, "libelle": l.libelle, "type": l.type,
             "article": l.article, "fabricant": l.fabricant, "fabricant_nom": l.fabricant_nom, "reference": l.reference,
             "designation": l.designation, "categorie": l.categorie, "quantite": l.quantite, "unite": l.unite,
             "numero_position": l.numero_position, "abandonne": l.abandonne, "remplacant": l.remplacant,
             "fournisseur": l.fournisseur, "reference_fournisseur": l.reference_fournisseur, "prix": l.prix, "devise": l.devise,
             "montant": l.montant, "fourniture": l.fourniture, "remarque": l.remarque, "genre": "calcule", "id": None,
             "appareil": None}
        ap = None if l.fourniture else appareils.get(l.repere)
        if ap is not None:
            d["appareil"] = str(ap.id)
        if l.fourniture and l.type == "article" and (l.article, l.structure) in fournitures:
            d.update(genre="fourniture", id=str(fournitures[l.article, l.structure].id))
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


__all__ = ["CATEGORIES_AU_METRE", "INCHANGE", "ajouter_fourniture", "ajouter_fournitures", "controler_fournitures", "decrire",
           "fourniture_par_article", "fournitures_du_projet", "lire_fournitures", "lire_navigateur", "lire_quantite",
           "lire_remarque", "lire_structure_fourniture", "modifier_fourniture", "regler_quantite_article",
           "suivre_repere_renomme", "supprimer_fourniture", "texte_de_structure", "unite_fourniture"]
