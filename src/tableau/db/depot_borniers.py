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
**intérieur** (ordre des points du modèle de fonctions de l'article). La commande « Permuter intérieur / extérieur »
d'EPLAN (`permuter_cotes`) inverse les deux côtés d'une borne : propriété `cotes_permutes` de ses étages.

**Catégorie de borne** (« Klemmenkategorie » d'EPLAN : passage, sectionnable, commutation, diode…) : propriété
`categorie` des étages ; sans elle, la catégorie se lit dans la catégorie de l'article (`borne/terre` → `terre`), sinon
`passage`. Une **borne sectionnable** (Trennklemme) peut être **ouverte** (« Klemme geöffnet ») : ses points ne sont plus
reliés entre eux, le potentiel ne passe plus d'un côté à l'autre ; le **verrou de commutation** (« Schaltsperre »)
interdit de l'ouvrir ou de la fermer tant qu'il est posé.

**Accessoires alignables** (« aneinanderreihbares Zubehör » d'EPLAN : plaque d'extrémité, butée, cloison) : ils prennent
place dans la rangée, avant ou après une borne, et sont portés, comme dans EPLAN, par sa borne principale (propriété
`accessoires`, liste de `{article, position}`) : borne et accessoires forment un bloc qui se déplace ensemble. L'article
doit être un accessoire (catégorie `accessoire/…`, ou attribut `alignable` vrai). Ils comptent dans la nomenclature, sont
montrés par l'éditeur de bornier et le plan de bornes (une ligne chacun), et un pont enfichable ou à vis ne passe pas
par-dessus (contrôle de faisabilité des ponts, comme EPLAN : ni accessoire intercalé, ni borne de terre).

**Schémas de numérotation** (`numeroter_bornes`, `ajouter_bornes`) : préfixe et pas, bornes de terre gardées, ou table de
désignations remises dans l'ordre (`L1;L2;L3;N;PE`, plages `1-12`, `A1-A8`), comme les schémas de numérotation d'EPLAN.

**Trier et décaler** (`trier_bornes`, `decaler_bornes`) : le bouton « Sortieren » d'EPLAN (numérique, alphanumérique,
selon la page) remet les bornes dans un ordre sans toucher leurs désignations ; « Verschieben » décale les désignations
d'une borne et de toutes les suivantes d'un écart, sans toucher l'ordre (après un tri, une borne placée avant qu'un
numéro décalé rattrape est poussée elle aussi). Une borne à étages reste d'un bloc. Il n'y a ni
position d'appareil ni code de tri séparés (E-08-035) : l'ordre est `Fonction.ordre`, et « supprimer le tri » d'EPLAN
n'a donc pas d'équivalent.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from typing import Any

from sqlalchemy.orm import Session

from tableau.db import journal as _journal  # noqa: F401  (branche le journal automatique)
from tableau.constats import Constat, avertissement, erreur, msg
from tableau.db.depot import ErreurDepot
from tableau.db.depot_projets import _article, definition_du_bornier
from tableau.db.projets import TYPES_PONT, Appareil, ArticleFonction, Fonction, Pont

CATEGORIES_BORNE = ("passage", "sectionnable", "commutation", "diode", "fusible", "terre", "neutre", "potentiel", "capteur")
"""Catégories de borne (« Klemmenkategorie » d'EPLAN). `sectionnable` et `commutation` peuvent être ouvertes."""
CATEGORIES_OUVRABLES = ("sectionnable", "commutation")
POSITIONS_ACCESSOIRE = ("avant", "apres")
TYPES_PONT_ADJACENTS = ("enfichable", "a_vis")
"""Ponts posés sur des bornes voisines de la rangée (peigne, pont à vis ou à étrier) : pas d'accessoire intercalé, pas de
borne de terre (EPLAN, conditions d'un pont)."""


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


def controler_pont(a: Fonction, b: Fonction, type_: str, quantite: float, faisabilite: bool = False) -> None:
    """Règles d'un pont, à la saisie (`ajouter_pont`) comme à l'import XML : type connu, deux bornes différentes d'un
    même bornier et d'un même niveau, quantité positive, pas déjà pontées. `faisabilite` (à la saisie seulement, pour
    ne pas refuser l'import d'un projet existant) : un pont posé sur la rangée ne va ni sur une borne de terre ni
    par-dessus un accessoire alignable. Refus : `ErreurDepot`."""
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
    if faisabilite and type_ in TYPES_PONT_ADJACENTS:  # pont posé sur la rangée : ni borne de terre, ni accessoire intercalé (EPLAN)
        for f in (a, b):
            if categorie_de(borne_de(f)) == "terre":
                raise ErreurDepot(msg("refus.borniers.ajouter_pont.terre", repere=f.repere, type_=type_))
        ligne = rangee(a.appareil)
        rangs = [i for i, (genre, x) in enumerate(ligne) if genre == "borne" and (a in x or b in x)]
        if len(rangs) == 2 and any(genre == "accessoire" for genre, _ in ligne[rangs[0] + 1:rangs[1]]):
            raise ErreurDepot(msg("refus.borniers.ajouter_pont.accessoire", repere=a.repere, repere2=b.repere, type_=type_))


def commuter_pont(session: Session, pont: Pont, ouvert: bool) -> Pont:
    """Pont commutable (« Schaltbrücke » d'EPLAN) : ouvert, il ne relie plus les deux bornes ; fermé, il les relie."""
    if pont.type != "commutable":
        raise ErreurDepot(msg("refus.borniers.commuter_pont", type_=pont.type))
    autres = {k: v for k, v in (pont.proprietes or {}).items() if k != "ouvert"}
    pont.proprietes = {**autres, "ouvert": True} if ouvert else autres
    session.flush()
    return pont


def ajouter_pont(session: Session, a: Fonction, b: Fonction, type_: str = "enfichable", article: str | None = None,
                 quantite: float = 1) -> Pont:
    """Pont entre deux bornes d'un même bornier, au même niveau : enfichable, à vis (à étrier), câblé (`fil`), général
    ou commutable (les cinq types de ponts d'EPLAN)."""
    controler_pont(a, b, type_, quantite, faisabilite=True)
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


# --- ponts créés d'office (E-08-048) -------------------------------------------------------------------

TYPES_POTENTIEL_TERRE = ("PE", "PEN")
"""Types de potentiel des bornes reliées par une liaison directe sans fil (règle d'EPLAN)."""


def _vrai(valeur: Any) -> bool | None:
    """Oui/non saisi (booléen, `oui`, `non`, `true`, `false`, 1, 0) ; autre chose : `None` (non saisi)."""
    if isinstance(valeur, bool):
        return valeur
    if isinstance(valeur, (int, float)) and valeur in (0, 1):
        return bool(valeur)
    if isinstance(valeur, str) and valeur.strip().lower() in ("oui", "true", "1", "non", "false", "0"):
        return valeur.strip().lower() in ("oui", "true", "1")
    return None


def apte_pont_etrier(borne: Iterable[Fonction], categorie: str | None = None) -> bool:
    """Borne apte au pont à étrier (« Sattelbrücke » d'EPLAN, que la logique des points de connexion d'EPLAN donne par
    point). tableau ne modélise pas cette logique (E-08-008) ; la capacité se lit, dans l'ordre :

    1. propriété `pont_etrier` (oui/non) d'un étage de la borne (propriété libre, saisie dans l'éditeur ou en masse) ;
    2. attribut `pont_etrier` (oui/non) de l'article de la borne principale (catalogue) ;
    3. sinon, vrai, sauf pour une borne de terre (catégorie `terre`) : une borne de passage, sectionnable, de neutre…
       reçoit un pont à étrier tant qu'aucune donnée ne dit le contraire ; un pont posé sur la rangée ne va pas sur une
       borne de terre (`controler_pont`)."""
    borne = list(borne)
    for f in borne:
        v = _vrai(f.proprietes.get("pont_etrier"))
        if v is not None:
            return v
    p = principale_de(borne)
    art = p.articles[0].article if p is not None and p.articles else None
    if art is not None:
        v = _vrai((art.attributs or {}).get("pont_etrier"))
        if v is not None:
            return v
    return (categorie or categorie_de(borne)) != "terre"


def appliquer_ponts_d_office(sc) -> None:
    """Pont créé d'office (E-08-048, règle d'EPLAN) : une liaison du schéma entre deux bornes différentes d'un même
    bornier, au même niveau, n'est pas un fil à câbler :

    - deux étages de type de potentiel PE ou PEN → **liaison directe** sans fil (type `directe`, « direkte Verbindung »
      sans cible d'EPLAN) : ni fil, ni pont ;
    - bornes **voisines** dans la rangée (consécutives, sans accessoire alignable intercalé) et toutes deux aptes au pont à
      étrier (`apte_pont_etrier`) → **pont à étrier** (type `pont`, `pont="a_vis"`) ;
    - sinon → **pont câblé** (type `pont`, `pont="fil"`).

    Appelé par `calculer_schema` après les points de définition de liaison, les barres de phase et les câbles : la règle
    est rejouée à chaque calcul, sans rien stocker ; les projets existants sont donc convertis par le recalcul, et la
    conversion est idempotente. Restent des liaisons : une connexion externe, portée par une barre de phase ou par un
    conducteur de câble (un câble l'emporte, comme une définition explicite), entre deux côtés d'une même borne ou entre
    deux niveaux différents (un pont relie deux bornes au même niveau, `controler_pont`), ou qui porte « garder un fil »
    (point de définition de liaison `garder_fil`, `depot_liaisons.garder_fil`)."""
    from sqlalchemy.orm import object_session

    from tableau.db.projets import PointConnexion

    session = object_session(sc.projet)
    if session is None:
        return
    rangs: dict[Any, dict[Any, tuple[int, list[Fonction]]]] = {}
    """Bornier → étage → (rang dans la rangée, borne)."""
    categories: dict[int, str] = {}

    def place(f: Fonction) -> tuple[int, list[Fonction]] | None:
        if f.appareil_id not in rangs:
            rangs[f.appareil_id] = {x.id: (i, g) for i, (genre, g) in enumerate(rangee(f.appareil)) if genre == "borne" for x in g}
        return rangs[f.appareil_id].get(f.id)

    def categorie(g: list[Fonction]) -> str:
        if id(g) not in categories:
            categories[id(g)] = categorie_de(g)
        return categories[id(g)]

    for c in sc.resultat.connexions:
        if c.type != "liaison" or c.garder_fil or c.barre or c.cable or c.conducteur or c in sc.connexions_externes:
            continue
        pa, pb = session.get(PointConnexion, c.a.id), session.get(PointConnexion, c.b.id)
        if pa is None or pb is None:
            continue
        fa, fb = pa.fonction, pb.fonction
        if not (est_borne(fa) and est_borne(fb)) or fa.appareil_id != fb.appareil_id or fa.appareil_id is None:
            continue
        if fa.proprietes.get("niveau") != fb.proprietes.get("niveau"):
            continue
        la, lb = place(fa), place(fb)
        if la is None or lb is None or la[1] is lb[1]:
            continue
        (ia, ga), (ib, gb) = la, lb
        c.d_office = True
        if (type_potentiel_de(fa, categorie(ga)) in TYPES_POTENTIEL_TERRE
                and type_potentiel_de(fb, categorie(gb)) in TYPES_POTENTIEL_TERRE):
            c.type = "directe"
            continue
        voisines = abs(ia - ib) == 1
        c.type = "pont"
        c.pont = "a_vis" if voisines and apte_pont_etrier(ga, categorie(ga)) and apte_pont_etrier(gb, categorie(gb)) else "fil"


def ponts_d_office(sc, bornier: Appareil) -> list[tuple[Fonction, Fonction, Any]]:
    """Ponts et liaisons directes créés d'office sur ce bornier : (étage a, étage b, connexion)."""
    from sqlalchemy.orm import object_session

    from tableau.db.projets import PointConnexion

    session = object_session(bornier)
    sortie = []
    for c in sc.resultat.connexions:
        if not c.d_office:
            continue
        pa, pb = session.get(PointConnexion, c.a.id), session.get(PointConnexion, c.b.id)
        if pa is not None and pb is not None and pa.fonction.appareil_id == bornier.id:
            sortie.append((pa.fonction, pb.fonction, c))
    return sortie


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


MAX_SCHEMA = 2000
"""Désignations au plus dans un schéma de numérotation."""


def lire_schema_numerotation(texte: str | Iterable[str]) -> list[str]:
    """Table de désignations d'un schéma de numérotation (« Nummerierungsschema » d'EPLAN : une désignation par ligne,
    remises dans l'ordre). Un texte est découpé aux `;`, `,`, `¶` et sauts de ligne ; une plage `1-12` ou `A1-A8` (même
    préfixe, nombres croissants) donne ses désignations une à une ; `\\-` garde un tiret littéral."""
    morceaux = [str(x) for x in texte] if not isinstance(texte, str) else \
        texte.replace("\r", "").replace("¶", "\n").replace(";", "\n").replace(",", "\n").split("\n")
    out: list[str] = []
    for m in (x.strip() for x in morceaux):
        if not m:
            continue
        plage = re.fullmatch(r"([^\d-]*)(\d+)-\1?(\d+)", m)
        if plage and "\\-" not in m:
            prefixe, a, b = plage.group(1), int(plage.group(2)), int(plage.group(3))
            if b < a or b - a >= MAX_SCHEMA:
                raise ErreurDepot(msg("refus.borniers.schema.plage", plage=m))
            out += [f"{prefixe}{n}" for n in range(a, b + 1)]
        else:
            out.append(m.replace("\\-", "-"))
        if len(out) > MAX_SCHEMA:
            raise ErreurDepot(msg("refus.borniers.schema.taille", n=MAX_SCHEMA))
    if not out or any(len(x) > 20 for x in out):
        raise ErreurDepot(msg("refus.borniers.schema.vide"))
    if len(set(out)) != len(out):
        double = next(x for x in out if out.count(x) > 1)
        raise ErreurDepot(msg("refus.borniers.schema.double", designation=double))
    return out


def numeroter_bornes(session: Session, bornier: Appareil, debut: int = 1, garder_reserves: bool = False, prefixe: str = "",
                     pas: int = 1, garder_terre: bool = False, schema: str | Iterable[str] | None = None,
                     bornes: Iterable[Fonction | list[Fonction]] | None = None) -> list[tuple[str | None, str]]:
    """Renumérote les bornes dans leur ordre (« Klemmen nummerieren » d'EPLAN), selon un schéma de numérotation.

    - numéros : `prefixe` puis `debut`, `debut + pas`… (`X1`, `X2` ; pas de 10 : 10, 20…) ;
    - `schema` : table de désignations remises dans l'ordre (`lire_schema_numerotation` : `L1;L2;L3;N;PE`, `1-12`), à la
      place des numéros ; elle doit en avoir assez pour les bornes à numéroter ;
    - `garder_reserves` : les bornes de réserve gardent leur désignation et ne prennent pas de numéro ;
    - `garder_terre` : de même pour les bornes de catégorie `terre` (PE) ;
    - `bornes` : seulement ces bornes (les autres gardent leur désignation).
    Une désignation gardée n'est pas redonnée (numéros sautés ; dans un schéma : refus). Rend les couples
    (ancienne, nouvelle désignation)."""
    if not isinstance(pas, int) or pas < 1:
        raise ErreurDepot(msg("refus.borniers.numeroter.pas"))
    if prefixe and (len(prefixe) > 10 or prefixe.strip() != prefixe or ":" in prefixe):
        raise ErreurDepot(msg("refus.borniers.numeroter.prefixe", prefixe=prefixe))
    groupes = bornes_du_bornier(bornier)
    choisies = None if bornes is None else _groupes(bornes)

    def numerotee(g) -> bool:
        if choisies is not None and not any(g == h for h in choisies):
            return False
        return not ((garder_reserves and est_reserve(g)) or (garder_terre and categorie_de(g) == "terre"))

    gardees = {g[0].designation for g in groupes if not numerotee(g)}
    a_numeroter = [g for g in groupes if numerotee(g)]
    if schema is not None:
        table = lire_schema_numerotation(schema)
        if len(table) < len(a_numeroter):
            raise ErreurDepot(msg("refus.borniers.schema.court", n=len(table), m=len(a_numeroter)))
        prise = next((d for d in table[:len(a_numeroter)] if d in gardees), None)
        if prise is not None:
            raise ErreurDepot(msg("refus.borniers.schema.gardee", designation=prise))
        nouvelles = table[:len(a_numeroter)]
    else:
        nouvelles, n = [], debut
        for _ in a_numeroter:
            while f"{prefixe}{n}" in gardees:
                n += pas
            nouvelles.append(f"{prefixe}{n}")
            n += pas
    changements: list[tuple[str | None, str]] = []
    for g, d in zip(a_numeroter, nouvelles):
        ancienne = g[0].designation
        for f in g:
            f.designation = d
        if ancienne != d:
            changements.append((ancienne, d))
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


# --- tri et décalage des bornes ------------------------------------------------------------------

CRITERES_TRI = ("numerique", "alphanumerique", "page")
"""Critères du bouton « Sortieren » d'EPLAN repris ici (éditeur de bornier, éditeur de fiche)."""


def cle_naturelle(texte: str | None) -> tuple:
    """`2` avant `10`, `A2` avant `A10` : morceaux numériques comparés comme des nombres."""
    return tuple((0, int(x), "") if x.isdigit() else (1, 0, x) for x in re.split(r"(\d+)", texte or "") if x)


def cles_lecture(session: Session, projet, fonctions: Iterable[Fonction]) -> dict[Any, tuple[int, float, float]]:
    """Fonction → clé de lecture (rang de la page, y, x) de sa première représentation, dans l'ordre de lecture de la
    numérotation des repères (`depot_reperes.ordre_de_lecture`). Une fonction non représentée n'a pas de clé."""
    from tableau.db.depot_reperes import _ancrages
    from tableau.db.depot_schemas import pages

    voulues = {f.id for f in fonctions}
    cles: dict[Any, tuple[int, float, float]] = {}
    for rang, page in enumerate(pages(session, projet)):
        for fonction, x, y in _ancrages(page):
            if fonction is None or fonction.id not in voulues:
                continue
            cle = (rang, float(y or 0), float(x or 0))
            if fonction.id not in cles or cle < cles[fonction.id]:
                cles[fonction.id] = cle
    return cles


def ordre_trie(elements: list, designation, critere: str, lecture=None) -> list:
    """Éléments (bornes, broches) remis dans l'ordre d'un critère d'EPLAN, tri stable :

    - `numerique` : les éléments dont la désignation commence par un chiffre sont remis en ordre numérique **à leurs
      places** ; les autres gardent la leur (`4, 12, A2, PE, 1` → `1, 4, A2, PE, 12`) ;
    - `alphanumerique` : les nombres d'abord, croissants, puis les textes (`1, 4, 12, A2, PE`) ;
    - `page` : ordre graphique (clé de lecture `lecture(element)`) ; les éléments non représentés d'abord, dans leur ordre.
    """
    if critere not in CRITERES_TRI:
        raise ErreurDepot(msg("refus.borniers.trier.critere", critere=critere, liste=", ".join(CRITERES_TRI)))
    if critere == "numerique":
        places = [i for i, e in enumerate(elements) if (designation(e) or "")[:1].isdigit()]
        tries = sorted((elements[i] for i in places), key=lambda e: cle_naturelle(designation(e)))
        out = list(elements)
        for i, e in zip(places, tries):
            out[i] = e
        return out
    if critere == "alphanumerique":
        return sorted(elements, key=lambda e: (0 if (designation(e) or "")[:1].isdigit() else 1, cle_naturelle(designation(e))))
    return sorted(elements, key=lambda e: (0, ()) if lecture(e) is None else (1, lecture(e)))


def _reordonner(session: Session, appareil: Appareil, suite: list[Fonction], est_membre) -> None:
    """Réécrit `ordre` : les fonctions qui ne sont pas membres (définition…) d'abord, puis `suite`."""
    autres = [f for f in sorted(appareil.fonctions, key=lambda f: f.ordre) if not est_membre(f)]
    for ordre, f in enumerate([*autres, *suite]):
        f.ordre = ordre
    session.flush()
    session.expire(appareil, ["fonctions"])


def trier_bornes(session: Session, bornier: Appareil, critere: str,
                 bornes: Iterable[Fonction | list[Fonction]] | None = None) -> list[list[Fonction]]:
    """Trie les bornes du bornier (bouton « Sortieren » de l'éditeur de bornier d'EPLAN) selon `critere` (`ordre_trie`) ;
    une borne à étages reste d'un bloc, ses accessoires alignables la suivent. Avec `bornes`, seules ces bornes sont
    triées, entre les places qu'elles occupent ; les autres ne bougent pas. Rend les bornes dans le nouvel ordre."""
    groupes = bornes_du_bornier(bornier)
    choisies = groupes if bornes is None else _groupes(bornes)
    places = [i for i, g in enumerate(groupes) if any(g == h for h in choisies)]
    lecture = None
    if critere == "page":
        cles = cles_lecture(session, bornier.projet, (f for i in places for f in groupes[i]))
        lecture = lambda g: min((cles[f.id] for f in g if f.id in cles), default=None)  # noqa: E731
    tries = ordre_trie([groupes[i] for i in places], lambda g: g[0].designation, critere, lecture)
    for i, g in zip(places, tries):
        groupes[i] = g
    _reordonner(session, bornier, [f for g in groupes for f in g], est_borne)
    return groupes


DESIGNATION_NUMEROTEE = re.compile(r"(.*?)(\d+)")


def decaler_bornes(session: Session, bornier: Appareil, ecart: int,
                   bornes: Iterable[Fonction | list[Fonction]] | None = None) -> list[tuple[str, str]]:
    """« Verschieben » d'EPLAN (déplacer avec un écart) : les désignations de la première borne choisie et de toutes les
    bornes qui la suivent jusqu'au bout du bornier, **dans l'ordre affiché du bornier** (rangée, ordre de tri), avancent
    de `ecart` (négatif : reculent), ce qui ouvre ou ferme un trou dans la numérotation ; l'ordre des bornes ne change
    pas. Seule la partie numérique finale change (`X7` → `X9`) ; une désignation sans nombre final (`PE`) est gardée.

    Après un tri (« selon la page » met les bornes non placées en tête), une borne placée **avant** la première choisie
    peut porter un numéro que le décalage atteint (18 en tête, 17 → 18) : en avançant (écart positif), elle est poussée
    elle aussi, de proche en proche, pour que le trou s'ouvre sans doublon. En reculant, une telle borne n'est pas
    touchée et le décalage est refusé (le trou à fermer n'est pas libre). Refus aussi si une désignation devient
    négative. Sans `bornes` : depuis la première borne. Rend les couples (ancienne, nouvelle désignation)."""
    if not isinstance(ecart, int) or ecart == 0:
        raise ErreurDepot(msg("refus.borniers.decaler.ecart"))
    groupes = bornes_du_bornier(bornier)
    choisies = None if bornes is None else _groupes(bornes)
    debut = 0 if choisies is None else min(i for i, g in enumerate(groupes) if any(g == h for h in choisies))

    def nouvelle(g: list[Fonction]) -> str | None:
        d = g[0].designation or ""
        m = DESIGNATION_NUMEROTEE.fullmatch(d)
        if m is None:
            return None
        n = int(m.group(2)) + ecart
        if n < 0:
            raise ErreurDepot(msg("refus.borniers.decaler.negatif", designation=d, ecart=ecart))
        return f"{m.group(1)}{str(n).zfill(len(m.group(2)))}"  # `01` → `03`

    decalees = [g for g in groupes[debut:] if nouvelle(g) is not None]
    avant = [g for g in groupes[:debut] if nouvelle(g) is not None] if ecart > 0 else []
    while True:  # bornes placées avant, rattrapées par un numéro décalé : poussées à leur tour
        visees = {nouvelle(g) for g in decalees}
        poussees = [g for g in avant if g[0].designation in visees]
        if not poussees:
            break
        decalees += poussees
        avant = [g for g in avant if not any(g is p for p in poussees)]
    changements = [(g, g[0].designation or "", nouvelle(g)) for g in decalees]
    touchees = {id(g) for g in decalees}
    gardees = {g[0].designation for g in groupes if id(g) not in touchees}
    for _, d, n in changements:
        if n in gardees:
            raise ErreurDepot(msg("refus.borniers.decaler.prise", designation=d, nouvelle=n, repere=bornier.repere))
    for g, _, n in changements:
        for f in g:
            f.designation = n
    session.flush()
    rang = {id(g): i for i, g in enumerate(groupes)}
    return [(d, n) for g, d, n in sorted(changements, key=lambda x: rang[id(x[0])]) if d != n]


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


CHAMPS_BORNES = ("texte", "reserve", "proprietes", "article", "points", "categorie", "ouverte", "verrou", "adresse_automate",
                 "type_potentiel")
"""Propriétés des bornes modifiables en masse (`modifier_bornes`)."""
PROPRIETES_BORNE_RESERVEES = ("niveau", "reserve", "section", "voie", "categorie", "ouverte", "verrou", "cotes_permutes",
                              "accessoires", "adresse_automate", "type_potentiel")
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
      ou des sauts de ligne (`1¶2`) ; autant de désignations que la borne a de points ;
    - `categorie` : catégorie de borne (`CATEGORIES_BORNE` ; vide : celle de l'article) ;
    - `ouverte` : borne sectionnable ou de commutation ouverte (« Klemme geöffnet ») : refusé pour une autre catégorie,
      ou si le verrou de commutation est posé (et n'est pas retiré dans la même saisie) ;
    - `verrou` : verrou de commutation (« Schaltsperre ») ;
    - `adresse_automate` : adresse automate saisie (« angeschlossene SPS-Adresse ») ; vide : recherchée ;
    - `type_potentiel` : type de potentiel de tous les étages (`TYPES_POTENTIEL` ; vide : celui de la catégorie) ; pour
      un seul étage, `regler_type_potentiel`.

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
    categorie = valeurs.get("categorie")
    if categorie not in (None, "") and categorie not in CATEGORIES_BORNE:
        raise ErreurDepot(msg("refus.borniers.categorie", categorie=categorie, liste=", ".join(CATEGORIES_BORNE)))
    for cle in ("ouverte", "verrou"):
        if cle in valeurs and not isinstance(valeurs[cle], bool):
            raise ErreurDepot(msg("refus.borniers.booleen", cle=cle))
    adresse = valeurs.get("adresse_automate")
    if adresse is not None and (not isinstance(adresse, str) or len(adresse) > 40):
        raise ErreurDepot(msg("refus.borniers.adresse_automate"))
    type_potentiel = lire_type_potentiel(valeurs["type_potentiel"]) if "type_potentiel" in valeurs else None
    if valeurs.get("article"):  # vérifie (et refuse) avant toute autre écriture
        groupes = changer_article_bornes(session, groupes, str(valeurs["article"]))
    if designations is not None:  # chaque borne doit avoir autant de points que de désignations saisies
        for g in groupes:
            n = sum(len(f.points) for f in g)
            if n != len(designations):
                raise ErreurDepot(msg("refus.borniers.modifier_bornes.points", borne=g[0].designation or "?", n=n,
                                      m=len(designations)))
    for g in groupes:  # catégorie et état de commutation : vérifiés avant toute écriture
        cat = categorie if "categorie" in valeurs else None
        cat = cat or (categorie_de(g) if "categorie" not in valeurs else _categorie_par_article(g))
        # Le verrou déjà posé bloque la commutation, sauf s'il est retiré dans la même saisie ; posé avec elle, il la suit.
        verrou = any(f.proprietes.get("verrou") for f in g) and valeurs.get("verrou") is not False
        if valeurs.get("ouverte") and cat not in CATEGORIES_OUVRABLES:
            raise ErreurDepot(msg("refus.borniers.ouverte", borne=g[0].designation or "?", categorie=cat))
        if "ouverte" in valeurs and verrou and valeurs["ouverte"] != any(f.proprietes.get("ouverte") for f in g):
            raise ErreurDepot(msg("refus.borniers.verrou", borne=g[0].designation or "?"))
    langue = groupes[0][0].appareil.projet.langue
    for g in groupes:
        for f in g:
            for cle in ("categorie", "adresse_automate"):
                if cle in valeurs:
                    autres = {k: v for k, v in f.proprietes.items() if k != cle}
                    f.proprietes = {**autres, cle: valeurs[cle]} if valeurs[cle] else autres
            if "categorie" in valeurs and "ouverte" not in valeurs and categorie_de(g) not in CATEGORIES_OUVRABLES:
                f.proprietes = {k: v for k, v in f.proprietes.items() if k != "ouverte"}
            for cle in ("ouverte", "verrou"):
                if cle in valeurs:
                    autres = {k: v for k, v in f.proprietes.items() if k != cle}
                    f.proprietes = {**autres, cle: True} if valeurs[cle] else autres
            if "type_potentiel" in valeurs:
                _ecrire_type_potentiel(f, type_potentiel)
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


# --- type de potentiel des étages ----------------------------------------------------------------------

TYPES_POTENTIEL = ("L", "N", "PE", "PEN", "M", "plus", "moins", "SH")
"""Types de potentiel d'un étage de borne (« Potenzialtyp » d'EPLAN : L, N, PE, PEN, M, +, -, SH) ; absent : indéfini."""
ALIAS_TYPES_POTENTIEL = {"+": "plus", "-": "moins", "l+": "plus", "l-": "moins"}
TYPE_POTENTIEL_INDEFINI = "indefini"
"""Type commun d'une borne dont les étages diffèrent (ou n'en ont pas), comme l'éditeur de bornier d'EPLAN."""
TYPE_PAR_CATEGORIE = {"terre": "PE", "neutre": "N"}
"""Type par défaut d'un étage sans saisie, tiré de la catégorie de sa borne (EPLAN le tire de la logique des points de
connexion de la définition de fonction, que tableau ne modélise pas : E-08-008)."""
ROLE_PAR_TYPE = {"N": "N", "PE": "PE", "PEN": "PEN", "plus": "plus", "moins": "moins"}
"""Type saisi → rôle donné au potentiel calculé qui n'en a pas (rôles du standard : `conducteurs.yaml`)."""
ROLES_ADMIS = {"N": {"N", "PEN"}, "PE": {"PE", "PEN"}, "PEN": {"PEN", "PE", "N"}, "plus": {"plus"}, "moins": {"moins", "M"},
               "M": {"M", "moins"}}
"""Rôles de potentiel compatibles avec un type d'étage ; `L` : rôle `L…` (L1, L2, L3) ; `SH` : pas de contrôle."""


def lire_type_potentiel(valeur: Any) -> str | None:
    """`PE`, `pe`, `+`, `plus`… → type de `TYPES_POTENTIEL` ; vide ou `indefini` → None ; sinon refus."""
    if valeur in (None, "") or str(valeur).strip().lower() in ("", TYPE_POTENTIEL_INDEFINI, "indéfini"):
        return None
    texte = str(valeur).strip()
    if texte.lower() in ALIAS_TYPES_POTENTIEL:
        return ALIAS_TYPES_POTENTIEL[texte.lower()]
    for t in TYPES_POTENTIEL:
        if t.lower() == texte.lower():
            return t
    raise ErreurDepot(msg("refus.borniers.type_potentiel", valeur=valeur, liste=", ".join(TYPES_POTENTIEL)))


def _ecrire_type_potentiel(f: Fonction, type_: str | None) -> None:
    autres = {k: v for k, v in f.proprietes.items() if k != "type_potentiel"}
    f.proprietes = {**autres, "type_potentiel": type_} if type_ else autres


def type_potentiel_saisi(f: Fonction) -> str | None:
    """Type de potentiel saisi sur l'étage (propriété `type_potentiel`), ou None."""
    t = (f.proprietes or {}).get("type_potentiel")
    return t if t in TYPES_POTENTIEL else None


def type_potentiel_de(f: Fonction, categorie: str | None = None) -> str | None:
    """Type de potentiel d'un étage : saisi, sinon tiré de la catégorie de sa borne (`terre` → PE, `neutre` → N), sinon
    None (indéfini)."""
    saisi = type_potentiel_saisi(f)
    if saisi is not None:
        return saisi
    if categorie is None:
        categorie = categorie_de(borne_de(f)) if est_borne(f) else None
    return TYPE_PAR_CATEGORIE.get(categorie or "")


def type_potentiel_borne(borne: Iterable[Fonction]) -> str:
    """Type commun des étages d'une borne, ou `indefini` s'ils diffèrent (éditeur de bornier d'EPLAN)."""
    borne = list(borne)
    categorie = categorie_de(borne)
    types = {type_potentiel_de(f, categorie) for f in borne}
    return types.pop() if len(types) == 1 and None not in types else TYPE_POTENTIEL_INDEFINI


def regler_type_potentiel(session: Session, etages: Iterable[Fonction], valeur: Any) -> list[Fonction]:
    """Type de potentiel des étages donnés (pas de toute la borne : chaque étage d'une borne à plusieurs niveaux a le
    sien, comme dans EPLAN) ; vide : celui de la catégorie. Rend les étages."""
    etages = list(dict.fromkeys(etages))
    if not etages:
        raise ErreurDepot(msg("refus.borniers.modifier_bornes"))
    for f in etages:
        if not est_borne(f):
            raise ErreurDepot(msg("refus.borniers.borne_de", repere=f.repere, nom=f.nom))
    type_ = lire_type_potentiel(valeur)
    for f in etages:
        _ecrire_type_potentiel(f, type_)
    session.flush()
    return etages


def role_admis(type_: str, role: str | None) -> bool:
    """Le rôle du potentiel calculé convient-il au type de l'étage ? Rôle inconnu ou absent : oui."""
    if not role or type_ == "SH":
        return True
    if type_ == "L":
        return role.upper().startswith("L") and role not in ("L+", "L-")
    connus = {"N", "PE", "PEN", "plus", "moins", "M"}
    if role not in connus and not role.upper().startswith("L"):
        return True  # rôle propre au standard (signal…) : pas de contrôle
    return role in ROLES_ADMIS.get(type_, {role})


def appliquer_types_potentiel(sc, places: Mapping[Any, Any]) -> None:
    """Types de potentiel des étages représentés, branchés sur le calcul des potentiels (`calculer_schema`) :

    - un potentiel **sans rôle** prend celui du type **saisi** de ses étages de borne (N, PE, PEN, plus, moins), s'ils
      s'accordent (la couleur suit le rôle, par la règle du standard) ; le type tiré de la catégorie ne donne pas de rôle ;
    - avertissement `borne.type_potentiel` quand le type d'un étage (saisi ou de sa catégorie) ne convient pas au rôle de
      son potentiel (étage PE sur un potentiel L1), ou quand deux étages d'un même potentiel ont des types incompatibles."""
    from sqlalchemy.orm import object_session

    session = object_session(sc.projet)
    par_potentiel: dict[int, list[tuple[Fonction, str, bool]]] = {}
    potentiels: dict[int, Any] = {}
    categories: dict[Any, str] = {}
    """Étage → catégorie de sa borne, calculée une fois par bornier (pas une fois par étage)."""
    for fid in places:
        f = session.get(Fonction, fid)
        if f is None or not est_borne(f):
            continue
        type_ = type_potentiel_saisi(f)
        if type_ is None:
            if f.id not in categories:
                for g in bornes_du_bornier(f.appareil):
                    cat = categorie_de(g)
                    categories.update((x.id, cat) for x in g)
            type_ = TYPE_PAR_CATEGORIE.get(categories.get(f.id, ""))
        if type_ is None:
            continue
        vus = set()
        for pt in f.points:
            p = sc.potentiel_point(pt.id)
            if p is None or id(p) in vus:
                continue
            vus.add(id(p))
            potentiels[id(p)] = p
            par_potentiel.setdefault(id(p), []).append((f, type_, type_potentiel_saisi(f) is not None))
    for k, etages in par_potentiel.items():
        p = potentiels[k]
        if not p.role:
            roles = {ROLE_PAR_TYPE[t] for _, t, saisi in etages if saisi and t in ROLE_PAR_TYPE}
            if len(roles) == 1:
                p.role = roles.pop()
        types = sorted({t for _, t, _ in etages if t != "SH"})
        for f, t, _ in etages:
            if not role_admis(t, p.role):
                sc.constats.append(avertissement("borne.type_potentiel", msg("borne.type_potentiel", repere=f.repere, type=t,
                                                                              potentiel=p.libelle, role=p.role), f.repere))
        if len(types) > 1 and not all(role_admis(a, ROLE_PAR_TYPE.get(b, b if b != "L" else "L1"))
                                      for a in types for b in types):
            sc.constats.append(avertissement("borne.type_potentiel", msg("borne.type_potentiel.melange", potentiel=p.libelle,
                                                                          liste=", ".join(types)), p.libelle))


# --- catégorie, borne sectionnable, côtés -------------------------------------------------------------


def categorie_de(borne: Iterable[Fonction]) -> str:
    """Catégorie d'une borne (de ses étages) : propriété `categorie`, sinon tirée de la catégorie de l'article de la borne
    principale (`borne/terre` → `terre`), sinon `passage`."""
    borne = list(borne)
    for f in borne:
        if f.proprietes.get("categorie") in CATEGORIES_BORNE:
            return f.proprietes["categorie"]
    return _categorie_par_article(borne)


def _categorie_par_article(borne: list[Fonction]) -> str:
    """Catégorie tirée de l'article de la borne principale (`borne/terre` → `terre`), sinon `passage`."""
    p = principale_de(borne)
    art = p.articles[0].article if p is not None and p.articles else None
    if art is not None and art.categorie:
        for morceau in reversed(art.categorie.split("/")):
            if morceau in CATEGORIES_BORNE:
                return morceau
    return "passage"


def est_ouverte(f: Fonction) -> bool:
    """Étage d'une borne sectionnable ouverte : ses points ne sont pas reliés entre eux."""
    return bool(f.proprietes.get("ouverte"))


def _points_cotes(f: Fonction) -> tuple[Any, Any]:
    """(point extérieur, point intérieur) d'un étage : rang 1 et 2, inversés si les côtés sont permutés."""
    points = sorted(f.points, key=lambda p: p.ordre)
    ext = points[0] if len(points) > 0 else None
    inte = points[1] if len(points) > 1 else None
    return (inte, ext) if f.proprietes.get("cotes_permutes") else (ext, inte)


def _groupes(bornes: Iterable[Fonction | list[Fonction]]) -> list[list[Fonction]]:
    groupes: list[list[Fonction]] = []
    for x in bornes:
        g = list(x) if isinstance(x, list) else borne_de(x)
        if not any(g == h for h in groupes):
            groupes.append(g)
    if not groupes:
        raise ErreurDepot(msg("refus.borniers.modifier_bornes"))
    return groupes


def permuter_cotes(session: Session, bornes: Iterable[Fonction | list[Fonction]]) -> list[list[Fonction]]:
    """« Intérieur / extérieur permuter » d'EPLAN : les cibles intérieures et extérieures des bornes choisies (tous leurs
    étages) changent de côté ; une seconde permutation les remet."""
    groupes = _groupes(bornes)
    for g in groupes:
        for f in g:
            autres = {k: v for k, v in f.proprietes.items() if k != "cotes_permutes"}
            f.proprietes = autres if f.proprietes.get("cotes_permutes") else {**autres, "cotes_permutes": True}
    session.flush()
    return groupes


# --- accessoires alignables ---------------------------------------------------------------------------


def est_alignable(article) -> bool:
    """Article qui peut prendre place dans la rangée d'un bornier (plaque d'extrémité, butée, cloison…) : accessoire
    (catégorie `accessoire/…`) ou attribut `alignable` vrai, comme la case « aneinanderreihbar » d'EPLAN."""
    alignable = (article.attributs or {}).get("alignable")
    if alignable is not None:
        return alignable in (True, "oui", "true", "1", 1)
    return (article.categorie or "").split("/")[0] == "accessoire"


def accessoires_de(borne: Iterable[Fonction]) -> list[dict[str, Any]]:
    """Accessoires alignables d'une borne (portés par sa borne principale), dans l'ordre de saisie."""
    p = principale_de(borne)
    return list(p.proprietes.get("accessoires") or []) if p is not None else []


def ajouter_accessoire(session: Session, bornes: Iterable[Fonction | list[Fonction]], article: str, position: str = "apres",
                       nombre: int = 1) -> list[list[Fonction]]:
    """Ajoute un accessoire alignable (`nombre` pièces) avant ou après chaque borne choisie, comme l'éditeur de bornier
    d'EPLAN (plusieurs bornes marquées : l'accessoire va à chacune). Il est porté par la borne principale."""
    if position not in POSITIONS_ACCESSOIRE:
        raise ErreurDepot(msg("refus.borniers.accessoire.position", position=position))
    if not 1 <= nombre <= 50:
        raise ErreurDepot(msg("refus.borniers.accessoire.nombre"))
    groupes = _groupes(bornes)
    art = _article(session, groupes[0][0].appareil.projet.profil, article)
    if not est_alignable(art):
        raise ErreurDepot(msg("refus.borniers.accessoire.alignable", article=art.cle, categorie=art.categorie))
    for g in groupes:
        p = principale_de(g)
        if p is None:
            raise ErreurDepot(msg("borne.sans_principale", valeur=g[0].designation or "?"))
        liste = list(p.proprietes.get("accessoires") or [])
        if len(liste) + nombre > 50:
            raise ErreurDepot(msg("refus.borniers.accessoire.nombre"))
        nouveaux = [{"article": art.cle, "position": position}] * nombre
        p.proprietes = {**p.proprietes, "accessoires": liste + nouveaux}
    session.flush()
    return groupes


def retirer_accessoire(session: Session, fonction: Fonction, index: int) -> dict[str, Any]:
    """Retire l'accessoire de rang `index` (0 = premier) de la borne (supprimer de l'éditeur de bornier d'EPLAN)."""
    borne = borne_de(fonction)
    p = principale_de(borne)
    liste = accessoires_de(borne)
    if not 0 <= index < len(liste):
        raise ErreurDepot(msg("refus.borniers.accessoire.index", repere=borne[0].repere, n=len(liste)))
    retire = liste.pop(index)
    autres = {k: v for k, v in p.proprietes.items() if k != "accessoires"}
    p.proprietes = {**autres, "accessoires": liste} if liste else autres
    session.flush()
    return retire


def deplacer_accessoire(session: Session, fonction: Fonction, index: int, cible: Fonction, position: str | None = None
                        ) -> dict[str, Any]:
    """Détache l'accessoire de rang `index` de sa borne et l'attache à la borne `cible` (même bornier), avant ou après
    elle (`position` ; défaut : la même), comme le glisser-déposer d'un accessoire dans l'éditeur de bornier d'EPLAN."""
    if cible.appareil is not fonction.appareil:
        raise ErreurDepot(msg("refus.borniers.accessoire.bornier", repere=cible.repere))
    borne_de(cible)  # refus si la cible n'est pas une borne
    retire = retirer_accessoire(session, fonction, index)
    ajouter_accessoire(session, [cible], retire["article"], position or retire.get("position", "apres"))
    return retire


def rangee(bornier: Appareil) -> list[tuple[str, Any]]:
    """Rangée du bornier dans l'ordre : `("borne", [étages])` et `("accessoire", (borne, index, accessoire))`."""
    out: list[tuple[str, Any]] = []
    for g in bornes_du_bornier(bornier):
        acc = list(enumerate(accessoires_de(g)))
        out += [("accessoire", (g, i, a)) for i, a in acc if a.get("position") == "avant"]
        out.append(("borne", g))
        out += [("accessoire", (g, i, a)) for i, a in acc if a.get("position") != "avant"]
    return out


# --- adresse automate derrière une borne --------------------------------------------------------------


def index_automate(projet) -> dict[Any, str]:
    """Point de connexion automate adressé (entrée-sortie) → son adresse."""
    from tableau.db.projets import TYPES_POINT_AUTOMATE, TYPES_POINT_AUTOMATE_SANS_ADRESSE

    index: dict[Any, str] = {}
    for ap in projet.appareils:
        for f in ap.fonctions:
            if f.adresse and f.type in TYPES_POINT_AUTOMATE and f.type not in TYPES_POINT_AUTOMATE_SANS_ADRESSE:
                for pt in f.points:
                    index[pt.id] = f.adresse
    return index


def adresse_automate(sc, etage: Fonction, index: Mapping[Any, str]) -> str | None:
    """Adresse automate derrière un étage de borne (« angeschlossene SPS-Adresse » d'EPLAN) : la propriété saisie
    `adresse_automate` l'emporte ; sinon la recherche : cibles du côté intérieur d'abord, puis du côté extérieur ; puis,
    au-delà des bornes, fiches et ponts, les points automate du même potentiel (intérieur d'abord). Aucune : `None`."""
    saisie = etage.proprietes.get("adresse_automate")
    if saisie:
        return str(saisie)
    ext, inte = _points_cotes(etage)
    points = [p for p in (inte, ext) if p is not None]
    for pt in points:
        for c in sc.resultat.connexions:
            if c.type in ("pont", "directe") or pt.id not in (c.a.id, c.b.id):
                continue
            autre = c.b if c.a.id == pt.id else c.a
            if autre.id in index:
                return index[autre.id]
    for pt in points:
        pot = sc.potentiel_point(pt.id)
        if pot is None:
            continue
        trouvees = sorted((x.ordre, index[x.id]) for x in pot.bornes if x.id in index)
        if trouvees:
            return trouvees[0][1]
    return None


# --- éditeur et plan de bornier ---------------------------------------------------------------------


def _cibles(sc, point_id, raccordes: bool = False) -> list[str]:
    """Désignations à l'autre bout des connexions câblées d'un point (hors ponts et liaisons directes). `raccordes` : un câble réglé
    « Angeschlossene Geräte als Quelle und Ziel verwenden » montre les appareils raccordés au-delà d'une broche
    (`depot_cables.autre_bout_raccorde`), comme la fenêtre de bornier et le plan de bornes d'EPLAN."""
    from tableau.db.depot_cables import autre_bout_raccorde

    cibles = []
    for c in sc.resultat.connexions:
        if c.type in ("pont", "directe") or point_id not in (c.a.id, c.b.id):
            continue
        autre = c.b if c.a.id == point_id else c.a
        cibles += [b.designation for b in autre_bout_raccorde(sc, c, autre)] if raccordes else [autre.designation]
    return cibles


def lire_bornier(session: Session, bornier: Appareil, sc=None) -> dict[str, Any]:
    """Bornier tel que le montre l'éditeur de bornier : une ligne par étage, dans l'ordre des bornes.

    Côté extérieur : point de rang 1 ; côté intérieur : point de rang 2 (voir l'en-tête du module), inversés si la borne a
    ses côtés permutés. Un câble réglé « Angeschlossene Geräte als Quelle und Ziel verwenden » montre, au lieu d'une broche,
    les appareils raccordés au-delà de la fiche (comme EPLAN, aussi dans le plan de bornes). `texte` : texte de fonction
    de l'étage ; `categorie`, `ouverte`, `verrou` : catégorie et état de commutation ; `adresse_automate` : adresse automate
    derrière l'étage. `accessoires` (sur la ligne de la borne principale, et la liste d'ensemble) : accessoires
    alignables de la borne, avant ou après elle."""
    from tableau.db.depot_projets import _article
    from tableau.db.depot_schemas import calculer_schema
    from tableau.db.nomenclature import texte_langue

    if sc is None:
        sc = calculer_schema(session, bornier.projet)
    langue = bornier.projet.langue_sortie
    defaut = bornier.projet.version_standard.contenu["organisation"]["langue_defaut"]
    index = index_automate(bornier.projet)
    ponts_de: dict[Any, list[dict[str, Any]]] = {}
    for p in bornier.ponts:
        for ici, la in ((p.borne_a, p.borne_b), (p.borne_b, p.borne_a)):
            ponts_de.setdefault(ici.id, []).append({"id": str(p.id), "type": p.type, "vers": la.repere, "vers_borne": la.designation,
                                                    "vers_id": str(la.id), "article": p.article.cle if p.article else None,
                                                    "ouvert": bool((p.proprietes or {}).get("ouvert"))})
    # Ponts créés d'office depuis le schéma (E-08-048) : sans identifiant ni article, on ne les supprime pas ici (on
    # supprime la liaison du schéma) ; un pont saisi entre les mêmes étages l'emporte.
    saisis = {frozenset((p.borne_a_id, p.borne_b_id)) for p in bornier.ponts}
    d_office = []
    for fa, fb, c in ponts_d_office(sc, bornier):
        if frozenset((fa.id, fb.id)) in saisis or c.type != "pont":
            continue  # liaison directe PE/PEN : ni fil ni pont (EPLAN : liaison directe sans cible)
        saisis.add(frozenset((fa.id, fb.id)))
        d_office.append((fa, fb, c.pont))
        for ici, la in ((fa, fb), (fb, fa)):
            ponts_de.setdefault(ici.id, []).append({"id": None, "type": c.pont, "vers": la.repere, "vers_borne": la.designation,
                                                    "vers_id": str(la.id), "article": None, "ouvert": False, "d_office": True})
    articles: dict[str, Any] = {}

    def accessoire(g, i, a) -> dict[str, Any]:
        if a["article"] not in articles:
            try:
                articles[a["article"]] = _article(session, bornier.projet.profil, a["article"])
            except ErreurDepot:
                articles[a["article"]] = None
        art = articles[a["article"]]
        return {"borne_id": str(principale_de(g).id), "borne": g[0].designation, "index": i, "article": a["article"],
                "position": a.get("position", "apres"), "reference": art.reference if art else None,
                "designation": texte_langue(art.designation, langue, defaut) if art else None,
                "largeur_mm": (art.dimensions or {}).get("largeur") if art else None}

    lignes, tous_accessoires = [], []
    for rang, borne in enumerate(bornes_du_bornier(bornier), 1):
        categorie = categorie_de(borne)
        acc = [accessoire(borne, i, a) for i, a in enumerate(accessoires_de(borne))]
        tous_accessoires += acc
        for f in borne:
            art = f.articles[0].article if f.articles else None
            points = list(f.points)
            ext, inte = _points_cotes(f)
            pots = sorted({p.libelle for pt in points if (p := sc.potentiel_point(pt.id)) is not None})
            lignes.append({
                "id": str(f.id), "rang": rang, "borne": f.designation, "designation": f.repere, "niveau": f.proprietes.get("niveau"),
                "nom": f.nom, "article": art.cle if art else None, "reference": art.reference if art else None,
                "largeur_mm": (art.dimensions or {}).get("largeur") if art else None,
                "principale": f.est_principale, "fonction": f.nom,
                "reserve": bool(f.proprietes.get("reserve")), "represente": bool(f.placements),
                "potentiel": ", ".join(pots) or None,
                "texte": texte_langue(f.libelle, langue),
                "exterieur": _cibles(sc, ext.id, True) if ext is not None else [],
                "interieur": _cibles(sc, inte.id, True) if inte is not None else [],
                "cotes_permutes": bool(f.proprietes.get("cotes_permutes")),
                "categorie": categorie, "ouverte": est_ouverte(f), "verrou": bool(f.proprietes.get("verrou")),
                "adresse_automate": adresse_automate(sc, f, index),
                "type_potentiel": type_potentiel_de(f, categorie), "type_potentiel_saisi": type_potentiel_saisi(f) is not None,
                "type_potentiel_borne": type_potentiel_borne(borne),
                "accessoires": acc if f is principale_de(borne) else [],
                "ponts": sorted(ponts_de.get(f.id, []), key=lambda x: x["vers"]),
            })
    d = definition_du_bornier(bornier)
    return {
        "id": str(bornier.id), "repere": bornier.repere,
        "definition": None if d is None else {
            "id": str(d.id), "definition": d.definition.code if d.definition else None,
            "articles": [{"article": af.article.cle, "quantite": af.quantite} for af in d.articles]},
        "bornes": lignes,
        "accessoires": tous_accessoires,
        "ponts": [{"id": str(p.id), "type": p.type, "de": p.borne_a.repere, "vers": p.borne_b.repere,
                   "article": p.article.cle if p.article else None, "ouvert": bool((p.proprietes or {}).get("ouvert"))}
                  for p in bornier.ponts]
                 + [{"id": None, "type": t, "de": fa.repere, "vers": fb.repere, "article": None, "ouvert": False, "d_office": True}
                    for fa, fb, t in d_office],
    }


__all__ = [
    "CATEGORIES_BORNE", "CHAMPS_BORNES", "TYPES_POTENTIEL", "appliquer_types_potentiel", "lire_type_potentiel",
    "regler_type_potentiel", "type_potentiel_borne", "type_potentiel_de", "type_potentiel_saisi", "accessoires_de", "adresse_automate", "ajouter_accessoire", "ajouter_pont", "categorie_de",
    "commuter_pont", "deplacer_accessoire", "apte_pont_etrier", "appliquer_ponts_d_office", "ponts_d_office", "est_alignable", "est_ouverte", "index_automate", "lire_schema_numerotation",
    "permuter_cotes", "rangee", "retirer_accessoire", "borne_de", "borne_par_repere", "bornes_du_bornier", "changer_article_bornes", "controler_bornes",
    "definir_borne_principale", "deplacer_borne", "est_borne", "est_reserve", "lire_bornier", "marquer_reserve", "modifier_bornes", "numeroter_bornes",
    "principale_de", "selection_de_bornes", "supprimer_pont",
]
