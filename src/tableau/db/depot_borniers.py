"""Borniers, comme dans EPLAN : ponts, réserve, numérotation, déplacement, éditeur et plan de bornier.

Un bornier est un appareil (`-X1`) ; sa **définition de bornier** (fonction de type
`definition_bornier`) porte ses accessoires, et chaque **borne** est une fonction principale
désignée (`-X1:1`). Une borne à plusieurs niveaux a une fonction par étage (même désignation,
`proprietes["niveau"]`) ; ses étages se suivent dans l'ordre (`ordre`) et la suivent partout.

**Borne principale et bornes auxiliaires** (Hauptklemme / Nebenklemme d'EPLAN) : une borne à
plusieurs étages, ou à plusieurs points de raccordement dessinés par plusieurs symboles, est faite de
plusieurs fonctions de même désignation. Une seule est la **borne principale** : c'est la fonction
principale (`est_principale`), elle porte l'article, compte dans la nomenclature et l'implantation, et
le plan de bornier l'indique ; les autres sont des **bornes auxiliaires** (fonctions non principales,
sans article). Comme dans EPLAN, une borne principale « se comporte comme une fonction principale ».
Une borne auxiliaire peut être un autre étage (`niveau` distinct) ou une autre partie du même étage
(mêmes `niveau`, autres points). Contrôles : `borne.sans_principale`, `borne.principales`,
`borne.article_auxiliaire`.

**Côtés d'une borne** : EPLAN distingue le côté extérieur et le côté intérieur d'une borne. Ici, le
point de connexion de rang 1 d'un étage est le côté **extérieur**, celui de rang 2 le côté
**intérieur** (ordre des points du modèle de fonctions de l'article).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from sqlalchemy.orm import Session

from tableau.db import journal as _journal  # noqa: F401  (branche le journal automatique)
from tableau.constats import Constat, avertissement, erreur, msg
from tableau.db.depot import ErreurDepot
from tableau.db.depot_projets import _article, definition_du_bornier
from tableau.db.projets import TYPES_PONT, Appareil, ArticleFonction, Fonction, Pont


def est_borne(f: Fonction) -> bool:
    return f.type == "borne"


def bornes_du_bornier(bornier: Appareil) -> list[list[Fonction]]:
    """Bornes du bornier dans leur ordre ; chaque borne est la liste de ses fonctions (étages, bornes
    auxiliaires), qui se suivent et ont la même désignation.

    Une fonction de même désignation que la précédente rejoint sa borne si elle est auxiliaire, ou si
    elle est principale à un étage que la borne n'a pas encore ; sinon (deuxième principale au même
    étage) elle commence une autre borne, et le contrôle des désignations signale le doublon."""
    groupes: list[list[Fonction]] = []
    for f in sorted(bornier.fonctions, key=lambda f: f.ordre):
        if not est_borne(f):
            continue
        g = groupes[-1] if groupes else None
        if (g is not None and f.designation is not None and g[0].designation == f.designation
                and (not f.est_principale
                     or f.proprietes.get("niveau") not in {x.proprietes.get("niveau") for x in g if x.est_principale})):
            g.append(f)
        else:
            groupes.append([f])
    return groupes


def principale_de(borne: Iterable[Fonction]) -> Fonction | None:
    """Borne principale (Hauptklemme) d'une borne : sa première fonction principale."""
    return next((f for f in borne if f.est_principale), None)


def borne_de(fonction: Fonction) -> list[Fonction]:
    """Étages de la borne à laquelle appartient la fonction."""
    if not est_borne(fonction):
        raise ErreurDepot(msg("refus.borniers.borne_de", repere=fonction.repere, nom=fonction.nom))
    return next(g for g in bornes_du_bornier(fonction.appareil) if fonction in g)


def borne_par_repere(projet, repere: str, niveau: int | None = None, nom: str | None = None) -> Fonction:
    """`=A1+S01-X1:3` ou `-X1:3` → l'étage de la borne (le premier, ou celui du `niveau` donné, ou la
    fonction de ce `nom` : une borne auxiliaire du même étage)."""
    from tableau.db.depot_projets import appareil_par_repere

    if ":" not in repere:
        raise ErreurDepot(msg("refus.borniers.borne_par_repere", repere=repere))
    bornier, designation = repere.rsplit(":", 1)
    ap = appareil_par_repere(projet, bornier)
    etages = [f for f in sorted(ap.fonctions, key=lambda f: f.ordre) if est_borne(f) and f.designation == designation]
    if niveau is not None:
        etages = [f for f in etages if f.proprietes.get("niveau") == niveau]
    if nom is not None:
        etages = [f for f in etages if f.nom == nom]
    if not etages:
        raise ErreurDepot(msg("refus.borniers.borne_inconnue", repere=repere,
                              niveau=msg("refus.borniers.borne_inconnue.niveau", niveau=niveau) if niveau is not None else "",
                              fonction=msg("refus.borniers.borne_inconnue.fonction", nom=nom) if nom is not None else ""))
    return etages[0]


def est_reserve(borne: Iterable[Fonction]) -> bool:
    return any(f.proprietes.get("reserve") for f in borne)


# --- ponts ---------------------------------------------------------------------------------------


def _bornes_du_pont(p: Pont) -> set:
    """Identifiants des deux bornes d'un pont, posé ou pas encore écrit (son `borne_a_id` vient au flush)."""
    return {p.borne_a_id if p.borne_a_id is not None else p.borne_a.id,
            p.borne_b_id if p.borne_b_id is not None else p.borne_b.id}


def controler_pont(a: Fonction, b: Fonction, type_: str, quantite: float) -> None:
    """Règles d'un pont, à la saisie (`ajouter_pont`) comme à l'import XML : type connu, deux bornes différentes d'un
    même bornier et d'un même niveau, quantité positive, pas déjà pontées. Refus : `ErreurDepot`."""
    if type_ not in TYPES_PONT:
        raise ErreurDepot(msg("refus.borniers.ajouter_pont", type_=type_, liste=', '.join(TYPES_PONT)))
    for f in (a, b):
        if not est_borne(f):
            raise ErreurDepot(msg("refus.borniers.ajouter_pont.7", repere=f.repere, nom=f.nom))
    if a.appareil is not b.appareil:
        raise ErreurDepot(msg("refus.borniers.ajouter_pont.2", repere=a.repere, repere2=b.repere))
    if a is b:
        raise ErreurDepot(msg("refus.borniers.ajouter_pont.3"))
    if a.proprietes.get("niveau") != b.proprietes.get("niveau"):
        raise ErreurDepot(msg("refus.borniers.ajouter_pont.4", repere=a.repere, repere2=b.repere))
    if not quantite > 0:  # NaN compris
        raise ErreurDepot(msg("refus.borniers.ajouter_pont.5"))
    if any(_bornes_du_pont(p) == {a.id, b.id} for p in a.appareil.ponts):
        raise ErreurDepot(msg("refus.borniers.ajouter_pont.6", repere=a.repere, repere2=b.repere))


def ajouter_pont(session: Session, a: Fonction, b: Fonction, type_: str = "enfichable", article: str | None = None,
                 quantite: float = 1) -> Pont:
    """Pont entre deux bornes d'un même bornier, au même niveau (pont enfichable, à vis, ou câblé `fil`)."""
    controler_pont(a, b, type_, quantite)
    bornier = a.appareil
    art = _article(session, bornier.projet.profil, article)
    p = Pont(borne_a=a, borne_b=b, type=type_, article=art, quantite=quantite)
    bornier.ponts.append(p)
    session.flush()
    return p


def supprimer_pont(session: Session, pont: Pont) -> None:
    pont.bornier.ponts.remove(pont)
    session.delete(pont)
    session.flush()


# --- réserve, numérotation, déplacement -------------------------------------------------------------


def marquer_reserve(session: Session, fonction: Fonction, reserve: bool = True) -> list[Fonction]:
    """Marque la borne (tous ses étages) réserve, ou retire la marque. Une borne de réserve n'est pas
    signalée « non raccordée »."""
    borne = borne_de(fonction)
    for f in borne:
        proprietes = {k: v for k, v in f.proprietes.items() if k != "reserve"}
        f.proprietes = {**proprietes, "reserve": True} if reserve else proprietes
    session.flush()
    return borne


def numeroter_bornes(session: Session, bornier: Appareil, debut: int = 1, garder_reserves: bool = False) -> list[tuple[str | None, str]]:
    """Renumérote les bornes dans leur ordre, à partir de `debut` (« Klemmen nummerieren » d'EPLAN).

    `garder_reserves` : les bornes de réserve gardent leur désignation et ne prennent pas de numéro ;
    les numéros qu'elles portent sont sautés. Rend les couples (ancienne, nouvelle désignation)."""
    groupes = bornes_du_bornier(bornier)
    gardees = {g[0].designation for g in groupes if garder_reserves and est_reserve(g)}
    changements: list[tuple[str | None, str]] = []
    n = debut
    for g in groupes:
        if garder_reserves and est_reserve(g):
            continue
        while str(n) in gardees:
            n += 1
        ancienne = g[0].designation
        for f in g:
            f.designation = str(n)
        if ancienne != str(n):
            changements.append((ancienne, str(n)))
        n += 1
    session.flush()
    return changements


def deplacer_borne(session: Session, fonction: Fonction, position: int) -> None:
    """Déplace la borne (avec ses étages) au rang `position` (1 = première) du bornier."""
    bornier = fonction.appareil
    groupes = bornes_du_bornier(bornier)
    borne = borne_de(fonction)
    if position < 1 or position > len(groupes):
        raise ErreurDepot(msg("refus.borniers.deplacer_borne", n=len(groupes)))
    groupes.remove(borne)
    groupes.insert(position - 1, borne)
    autres = [f for f in sorted(bornier.fonctions, key=lambda f: f.ordre) if not est_borne(f)]
    for ordre, f in enumerate([*autres, *(f for g in groupes for f in g)]):
        f.ordre = ordre
    session.flush()
    session.expire(bornier, ["fonctions"])


# --- borne principale et bornes auxiliaires -------------------------------------------------------


def definir_borne_principale(session: Session, fonction: Fonction) -> list[Fonction]:
    """Fait de la fonction la borne principale de sa borne (case « Hauptklemme » d'EPLAN) : les autres
    fonctions de la borne deviennent auxiliaires, et leurs articles passent à la nouvelle principale
    (l'article d'une borne est porté par sa borne principale). Rend la borne."""
    borne = borne_de(fonction)
    articles = [(af.article, af.quantite) for f in borne if f is not fonction for af in f.articles]
    for f in borne:
        if f is not fonction:
            f.est_principale = False
            f.articles.clear()
    fonction.est_principale = True
    if articles and not fonction.articles:
        fonction.articles = [ArticleFonction(article=a, quantite=q, ordre=i) for i, (a, q) in enumerate(articles)]
    session.flush()
    return borne


def controler_bornes(ap: Appareil) -> list[Constat]:
    """Bornes principales et auxiliaires d'un bornier : une borne a une et une seule borne principale,
    et une borne auxiliaire ne porte pas d'article (il ne serait pas compté)."""
    c: list[Constat] = []
    for borne in bornes_du_bornier(ap):
        repere = borne[0].repere
        principales = [f for f in borne if f.est_principale]
        if not principales:
            c.append(erreur("borne.sans_principale", msg("borne.sans_principale", valeur=borne[0].designation or '?'), repere))
        elif len(principales) > 1:
            c.append(erreur("borne.principales", msg("borne.principales", valeur=borne[0].designation or '?', n=len(principales)), repere))
        for f in borne:
            if not f.est_principale and f.articles:
                c.append(avertissement("borne.article_auxiliaire",
                                       msg("borne.article_auxiliaire", nom=f.nom, valeur=borne[0].designation or '?'), repere))
    return c


# --- édition en masse des articles de borne -----------------------------------------------------


def selection_de_bornes(bornier: Appareil, texte: str | None) -> list[list[Fonction]]:
    """Bornes désignées par une sélection : `1-4,7,PE` (plages dans l'ordre du bornier, de la première à
    la dernière désignation nommée, bornes comprises) ; vide ou `*` : toutes les bornes."""
    groupes = bornes_du_bornier(bornier)
    if not texte or texte.strip() == "*":
        return groupes
    rang = {}
    for i, g in enumerate(groupes):
        rang.setdefault(g[0].designation, i)

    def trouver(d: str) -> int:
        d = d.strip()
        if d not in rang:
            raise ErreurDepot(msg("refus.borniers.trouver", repere=bornier.repere, d=d))
        return rang[d]

    choisis: list[int] = []
    for morceau in (m.strip() for m in texte.split(",")):
        if not morceau:
            continue
        if "-" in morceau[1:]:
            k = morceau.index("-", 1)
            i, j = sorted((trouver(morceau[:k]), trouver(morceau[k + 1:])))
            choisis += range(i, j + 1)
        else:
            choisis.append(trouver(morceau))
    return [groupes[i] for i in sorted(set(choisis))]


def _representee(f: Fonction) -> bool:
    return bool(f.representations or f.implantations)


def changer_article_bornes(session: Session, bornes: Iterable[Fonction | list[Fonction]], article: str) -> list[list[Fonction]]:
    """Donne un article à plusieurs bornes à la fois, comme l'édition des propriétés de plusieurs bornes
    du navigateur de bornier d'EPLAN. `bornes` : des fonctions de borne (une suffit par borne) ou des
    bornes (listes de fonctions).

    L'article remplace celui de chaque borne : il est porté par la borne principale, et chaque fonction
    de la borne se relie à la fonction du modèle de l'article de même rang (définition, borne principale
    ou auxiliaire, points de connexion ; un marquage resté celui de l'ancien modèle prend le nouveau).

    **Les étages suivent l'article**, comme dans EPLAN (les étages d'une borne sont les fonctions du modèle de fonctions
    de son article) : un article à plus d'étages ajoute à la borne les fonctions qui lui manquent (non placées, de même
    désignation, réserve comprise) ; un article à moins d'étages retire les fonctions en trop, si elles ne sont ni
    représentées (schéma, implantation) ni pontées — sinon rien n'est changé et la raison est donnée. Une fonction
    gardée doit avoir autant de points de connexion que celle du modèle. Rend les bornes changées."""
    from tableau.db.depot_projets import _fonctions_de_l_article

    groupes: list[list[Fonction]] = []
    for x in bornes:
        g = list(x) if isinstance(x, list) else borne_de(x)
        if not any(g is h or g == h for h in groupes):
            groupes.append(g)
    if not groupes:
        raise ErreurDepot(msg("refus.borniers.changer_article_bornes"))
    profil = groupes[0][0].appareil.projet.profil
    art = _article(session, profil, article)
    modele = sorted((g for g in art.fonctions if g.definition is not None and g.definition.type == "borne"), key=lambda g: g.ordre)
    if not modele or len(modele) != len(art.fonctions):
        raise ErreurDepot(msg("refus.borniers.changer_article_bornes.2", article=article))
    for g in groupes:  # tout vérifier avant d'écrire
        for f, m in zip(g, modele):
            if len(f.points) != len(m.points):
                raise ErreurDepot(msg("refus.borniers.changer_article_bornes.3", repere=f.repere, nom=f.nom, n=len(f.points), nom2=m.nom, article=article, n2=len(m.points)))
        ponts = {i for p in g[0].appareil.ponts for i in (p.borne_a_id, p.borne_b_id)}
        for f in g[len(modele):]:
            niveau = f" (niveau {f.proprietes['niveau']})" if f.proprietes.get("niveau") else ""
            if _representee(f):
                raise ErreurDepot(msg("refus.borniers.changer_article_bornes.4", repere=f.repere, nom=f.nom, niveau=niveau, article=article, n=len(modele), n2=len(g)))
            if f.id in ponts:
                raise ErreurDepot(msg("refus.borniers.changer_article_bornes.5", repere=f.repere, nom=f.nom, niveau=niveau, article=article, n=len(modele), n2=len(g)))
    principale_modele = next((m for m in modele if m.est_principale), modele[0])
    changes: list[list[Fonction]] = []
    for g in groupes:
        bornier = g[0].appareil
        for f, m in zip(g, modele):
            for pt, mp in zip(sorted(f.points, key=lambda p: p.ordre), sorted(m.points, key=lambda p: p.ordre)):
                if pt.gabarit_point is None or pt.marquage == pt.gabarit_point.marquage:
                    pt.marquage = mp.marquage
                pt.gabarit_point, pt.point_logique, pt.nature = mp, mp.point_logique, mp.nature
            f.gabarit, f.definition, f.nom = m, m.definition, m.nom
            if m.niveau:
                f.proprietes = {**f.proprietes, "niveau": m.niveau}
            f.est_principale = m is principale_modele
            f.articles.clear()
        for f in g[len(modele):]:  # étages en trop (vérifiés : ni représentés ni pontés)
            bornier.fonctions.remove(f)
        if len(modele) > len(g):  # étages manquants : tirés du modèle de l'article
            reserve = est_reserve(g)
            nouvelles = _fonctions_de_l_article(art, g[0].designation)[len(g):]
            dernier = max(f.ordre for f in g)
            for f in bornier.fonctions:  # les nouveaux étages suivent la borne dans l'ordre du bornier
                if f.ordre > dernier:
                    f.ordre += len(nouvelles)
            for i, x in enumerate(nouvelles, 1):
                x.articles.clear()
                x.est_principale = modele[len(g) + i - 1] is principale_modele
                if reserve:
                    x.proprietes = {**x.proprietes, "reserve": True}
                x.ordre = dernier + i
                bornier.fonctions.append(x)
            g = [*g, *nouvelles]
        else:
            g = g[:len(modele)]
        principale_de(g).articles = [ArticleFonction(article=art, quantite=1, ordre=0)]
        changes.append(g)
    session.flush()
    return changes


CHAMPS_BORNES = ("texte", "reserve", "proprietes", "article", "points")
"""Propriétés des bornes modifiables en masse (`modifier_bornes`)."""
PROPRIETES_BORNE_RESERVEES = ("niveau", "reserve", "section", "voie")
"""Propriétés tenues par le programme (étage, réserve) : pas en propriété libre."""


def modifier_bornes(session: Session, bornes: Iterable[Fonction | list[Fonction]], valeurs: Mapping[str, Any]) -> list[list[Fonction]]:
    """Édition en masse des propriétés de plusieurs bornes, comme la fenêtre de propriétés de plusieurs bornes choisies
    dans le navigateur de bornier ou « Klemmleiste bearbeiten » d'EPLAN : une valeur saisie s'écrit sur toutes les
    bornes choisies (tous leurs étages), les champs absents ne changent pas.

    - `texte` : texte de fonction (« Funktionstext ») dans la langue du projet (vide : effacé) ;
    - `reserve` : borne de réserve (vrai, faux) ;
    - `proprietes` : propriétés libres `{nom: valeur}` (valeur vide : retirée) ;
    - `article` : l'article des bornes (`changer_article_bornes` : les étages suivent l'article) ;
    - `points` : désignations de **tous** les points de connexion de chaque borne, dans l'ordre (étages, puis points de
      l'étage), comme la propriété « Anschlussbezeichnungen (alle) » d'EPLAN : une liste, ou un texte séparé par `¶`, `;`
      ou des sauts de ligne (`1¶2`) ; autant de désignations que la borne a de points.

    **Tout ou rien** : tout est vérifié avant la première écriture ; un refus pendant l'écriture (droit, verrou d'un
    autre, vérification en ligne au commit) annule le tout, dans la transaction de l'appelant. Rend les bornes."""
    groupes: list[list[Fonction]] = []
    for x in bornes:
        g = list(x) if isinstance(x, list) else borne_de(x)
        if not any(g == h for h in groupes):
            groupes.append(g)
    if not groupes:
        raise ErreurDepot(msg("refus.borniers.modifier_bornes"))
    inconnus = [k for k in valeurs if k not in CHAMPS_BORNES]
    if inconnus:
        raise ErreurDepot(msg("refus.borniers.modifier_bornes.2", liste=', '.join(inconnus), liste2=', '.join(CHAMPS_BORNES)))
    if not valeurs:
        raise ErreurDepot(msg("refus.borniers.modifier_bornes.3"))
    texte = valeurs.get("texte")
    if "texte" in valeurs and texte is not None and not isinstance(texte, str):
        raise ErreurDepot(msg("refus.borniers.modifier_bornes.4"))
    if texte and len(texte) > 300:
        raise ErreurDepot(msg("refus.borniers.modifier_bornes.5"))
    reserve = valeurs.get("reserve")
    if "reserve" in valeurs and not isinstance(reserve, bool):
        raise ErreurDepot(msg("refus.borniers.modifier_bornes.6"))
    proprietes = valeurs.get("proprietes")
    if proprietes is not None:
        if not isinstance(proprietes, Mapping) or not all(isinstance(k, str) and k.strip() for k in proprietes):
            raise ErreurDepot(msg("refus.borniers.modifier_bornes.8"))
        reservees = [k for k in proprietes if k in PROPRIETES_BORNE_RESERVEES]
        if reservees:
            raise ErreurDepot(msg("refus.borniers.modifier_bornes.9", liste=', '.join(reservees)))
    if "article" in valeurs and not valeurs["article"]:
        raise ErreurDepot(msg("refus.borniers.modifier_bornes.7"))
    designations = lire_designations_points(valeurs["points"]) if "points" in valeurs else None
    if valeurs.get("article"):  # vérifie (et refuse) avant toute autre écriture
        groupes = changer_article_bornes(session, groupes, str(valeurs["article"]))
    if designations is not None:  # chaque borne doit avoir autant de points que de désignations saisies
        for g in groupes:
            n = sum(len(f.points) for f in g)
            if n != len(designations):
                raise ErreurDepot(msg("refus.borniers.modifier_bornes.points", borne=g[0].designation or "?", n=n,
                                      m=len(designations)))
    langue = groupes[0][0].appareil.projet.langue
    for g in groupes:
        for f in g:
            if "texte" in valeurs:
                textes = {k: v for k, v in (f.libelle or {}).items() if k != langue}
                if texte:
                    textes[langue] = texte
                f.libelle = textes
            if "reserve" in valeurs:
                autres = {k: v for k, v in f.proprietes.items() if k != "reserve"}
                f.proprietes = {**autres, "reserve": True} if reserve else autres
            if proprietes is not None:
                f.proprietes = {k: v for k, v in {**f.proprietes, **proprietes}.items() if v not in (None, "")}
        if designations is not None:
            for pt, d in zip([pt for f in g for pt in f.points], designations, strict=True):
                pt.marquage = d
    session.flush()
    return groupes


def lire_designations_points(valeur) -> list[str]:
    """Désignations des points d'une borne saisies d'un bloc (« Anschlussbezeichnungen (alle) » d'EPLAN) : une liste, ou
    un texte séparé par `¶` (comme EPLAN), `;` ou des sauts de ligne. Aucune vide."""
    if isinstance(valeur, str):
        liste = valeur.replace("\r", "").replace("\n", "¶").replace(";", "¶").split("¶")
    elif isinstance(valeur, (list, tuple)):
        liste = [str(x) for x in valeur]
    else:
        raise ErreurDepot(msg("refus.borniers.modifier_bornes.points_format"))
    liste = [x.strip() for x in liste]
    if not liste or any(not x for x in liste) or any(len(x) > 60 for x in liste):
        raise ErreurDepot(msg("refus.borniers.modifier_bornes.points_format"))
    return liste


# --- éditeur et plan de bornier ---------------------------------------------------------------------


def _cibles(sc, point_id, raccordes: bool = False) -> list[str]:
    """Désignations à l'autre bout des connexions câblées d'un point (hors ponts). `raccordes` : un câble réglé
    « Angeschlossene Geräte als Quelle und Ziel verwenden » montre les appareils raccordés au-delà d'une broche
    (`depot_cables.autre_bout_raccorde`), comme la fenêtre de bornier et le plan de bornes d'EPLAN."""
    from tableau.db.depot_cables import autre_bout_raccorde

    cibles = []
    for c in sc.resultat.connexions:
        if c.type == "pont" or point_id not in (c.a.id, c.b.id):
            continue
        autre = c.b if c.a.id == point_id else c.a
        cibles += [b.designation for b in autre_bout_raccorde(sc, c, autre)] if raccordes else [autre.designation]
    return cibles


def lire_bornier(session: Session, bornier: Appareil, sc=None) -> dict[str, Any]:
    """Bornier tel que le montre l'éditeur de bornier : une ligne par étage, dans l'ordre des bornes.

    Côté extérieur : point de rang 1 ; côté intérieur : point de rang 2 (voir l'en-tête du module). Un câble réglé
    « Angeschlossene Geräte als Quelle und Ziel verwenden » montre, au lieu d'une broche, les appareils raccordés au-delà
    de la fiche (comme EPLAN, aussi dans le plan de bornes). `texte` : texte de fonction de l'étage."""
    from tableau.db.depot_schemas import calculer_schema
    from tableau.db.nomenclature import texte_langue

    if sc is None:
        sc = calculer_schema(session, bornier.projet)
    langue = bornier.projet.langue
    ponts_de: dict[Any, list[dict[str, Any]]] = {}
    for p in bornier.ponts:
        for ici, la in ((p.borne_a, p.borne_b), (p.borne_b, p.borne_a)):
            ponts_de.setdefault(ici.id, []).append({"id": str(p.id), "type": p.type, "vers": la.repere, "vers_borne": la.designation,
                                                    "vers_id": str(la.id), "article": p.article.cle if p.article else None})
    lignes = []
    for rang, borne in enumerate(bornes_du_bornier(bornier), 1):
        for f in borne:
            art = f.articles[0].article if f.articles else None
            points = list(f.points)
            pots = sorted({p.libelle for pt in points if (p := sc.potentiel_point(pt.id)) is not None})
            lignes.append({
                "id": str(f.id), "rang": rang, "borne": f.designation, "designation": f.repere, "niveau": f.proprietes.get("niveau"),
                "nom": f.nom, "article": art.cle if art else None, "reference": art.reference if art else None,
                "largeur_mm": (art.dimensions or {}).get("largeur") if art else None,
                "principale": f.est_principale, "fonction": f.nom,
                "reserve": bool(f.proprietes.get("reserve")), "represente": bool(f.placements),
                "potentiel": ", ".join(pots) or None,
                "texte": texte_langue(f.libelle, langue),
                "exterieur": _cibles(sc, points[0].id, True) if len(points) > 0 else [],
                "interieur": _cibles(sc, points[1].id, True) if len(points) > 1 else [],
                "ponts": sorted(ponts_de.get(f.id, []), key=lambda x: x["vers"]),
            })
    d = definition_du_bornier(bornier)
    return {
        "id": str(bornier.id), "repere": bornier.repere,
        "definition": None if d is None else {
            "id": str(d.id), "definition": d.definition.code if d.definition else None,
            "articles": [{"article": af.article.cle, "quantite": af.quantite} for af in d.articles]},
        "bornes": lignes,
        "ponts": [{"id": str(p.id), "type": p.type, "de": p.borne_a.repere, "vers": p.borne_b.repere,
                   "article": p.article.cle if p.article else None} for p in bornier.ponts],
    }


__all__ = [
    "CHAMPS_BORNES", "ajouter_pont", "borne_de", "borne_par_repere", "bornes_du_bornier", "changer_article_bornes", "controler_bornes",
    "definir_borne_principale", "deplacer_borne", "est_borne", "est_reserve", "lire_bornier", "marquer_reserve", "modifier_bornes", "numeroter_bornes",
    "principale_de", "selection_de_bornes", "supprimer_pont",
]
