"""Gestion des pages du projet, comme le navigateur de pages d'EPLAN (lot « pages »).

- **Propriétés de page** (`modifier_page`, « Seiteneigenschaften ») : après la création, numéro, structure (repères
  `==`, `=`, `++`, `+`, `&`, `#`), type, cadre (cartouche), formulaire d'une page de garde, échelle et vue d'une
  page d'implantation, description et propriétés libres se changent. Le nom complet reste unique dans le projet ;
  verrous et page de rapport comme toute écriture de page (`verifier_modifiable`). Le type ne change que sur une page
  qui ne porte que du dessin libre (ou rien) : un symbole posé n'a de sens que dans le type de page où il a été posé
  (bibliothèque multipolaire, unifilaire, vue d'ensemble, implantation), et EPLAN ne convertit pas non plus le contenu.
  Les renvois croisés, « page x/N » et l'ordre des pages se recalculent à la lecture (`calculer_schema`).

- **Les appareils de la page suivent sa structure** (EPLAN : changer un repère identifiant de la page renomme les
  appareils de la page). Un appareil suit quand il a la structure de la page (hors `&`) et que toutes ses
  représentations de schéma (symboles, boîtes noires, traits de câble, blindages) sont sur les pages déplacées ; ses
  placements d'implantation suivent l'appareil. Un appareil représenté aussi ailleurs garde sa structure (sinon les
  autres pages changeraient de repère sans qu'on les touche). Un repère complet déjà pris dans la structure d'arrivée
  est refusé, avant toute écriture (`suivre=False` : les appareils ne bougent pas).

- **Numéroter les pages** (`planifier_numerotation`, `numeroter_pages`, « Seiten nummerieren ») : une sélection ou
  tout le projet, valeur de départ et pas, par structure (« strukturorientiert », défaut) ou à la suite ; garder
  l'intervalle (pages 1, 2, 3, 8 depuis 2 → 2, 3, 4, 9 ; le pas est alors ignoré), garder le texte (`A1` → `A5` ;
  sinon `5`) ; sous-pages (`10a`, `10.1` : même numéro principal) gardées (`10a`, `10b` → `3a`, `3b`), numérotées à la
  suite dans leur style (`3a`, `3b`, `3c` ; `3.1`, `3.2`) ou changées en pages principales (`3`, `4`). L'aperçu donne
  avant → après et marque les noms qui tomberaient sur une autre page (`conflit`) : rien n'est écrit tant qu'il en
  reste un, comme l'aperçu d'EPLAN qui n'accepte la numérotation que sans astérisque. Il marque aussi les pages qui
  changeraient de nom mais ne peuvent pas être écrites (`bloquee` : verrou d'un autre utilisateur, droit ; mêmes
  vérifications qu'à l'écriture, `raison_bloquee`) : la validation serait refusée en bloc, l'éditeur ne la propose
  donc pas et offre de retirer ces pages. Une page verrouillée dont le nom ne change pas ne gêne pas (elle n'est
  pas écrite). L'aperçu du déplacement fait de même ; la copie n'écrit pas les pages copiées. Les pages de rapport se
  numérotent par leur rapport (structure et premier numéro) : elles sont laissées de côté.

- **Copier des pages** (`planifier_copie`, `copier_pages`, « Seiten kopieren » puis « Einfügen » avec la fenêtre
  « Struktur anpassen ») : chaque page est tirée comme une macro de page (`creer_macro`) et insérée comme elle
  (`inserer_macro`, contenu hors du profil, sans lien d'insertion) : appareils repris avec articles, fonctions et
  points ; un repère déjà pris dans la structure d'arrivée est renuméroté comme à l'insertion d'une macro, un repère
  libre (la structure a changé) est gardé, ou selon le mode d'insertion choisi (fenêtre « Einfügemodus »). Un
  appareil représenté sur plusieurs pages copiées n'est créé qu'une fois (la copie reprend, page après page, les
  appareils déjà copiés, avec toutes les bornes représentées sur les pages copiées). Structure d'arrivée : les
  aspects donnés remplacent ceux de chaque page (`=A2` : les pages de `=A1+S01` vont en `=A2+S01`) ; numéros :
  donnés page par page, ou à partir d'un premier numéro et d'un pas, ou « nom de page automatique » (à la suite de
  la plus haute page de la structure d'arrivée).
  **Entre projets** (`source`, lot B9) : les pages d'un autre projet du même profil (même bibliothèque d'articles et
  de symboles) se copient de même dans le projet, comme EPLAN copie des pages d'un projet ouvert dans un autre ; le
  projet source n'est que lu. Le déplacement reste dans un projet (EPLAN ne coupe pas d'un projet vers un autre).

- **Déplacer des pages** (`deplacer_pages`, couper puis coller dans l'arborescence) : la même fenêtre, sans copie :
  la structure et, au besoin, le numéro changent ; les numéros sont gardés s'ils sont libres à l'arrivée.

Toutes ces écritures sont une seule opération à annuler (une requête de l'éditeur, une commande de la ligne de
commande).
"""

from __future__ import annotations

import re
import uuid
from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy.orm import Session

from tableau.constats import msg
from tableau.db.depot import ErreurDepot
from tableau.db.depot_projets import appliquer_structure, lire_structure
from tableau.db.depot_schemas import (
    CONTENUS_PAGE,
    _formulaire_garde,
    _gabarit_cartouche,
    nom_page,
    pages as pages_du_projet,
    renommer_page,
    verifier_modifiable,
)
from tableau.db.projets import ASPECTS, ASPECTS_APPAREIL, Appareil, Projet, structure_de, texte_structure
from tableau.db.schemas import TYPES_PAGE, Page

INCHANGE: Any = object()
LONGUEUR_NUMERO = 20
"""Longueur de la colonne `page.numero`."""
SOUS_PAGES = ("garder", "numeroter", "principales")
"""Sous-pages à la numérotation : gardées, numérotées à la suite dans leur style, changées en pages principales."""
TYPES_MODIFIABLES = tuple(t for t in TYPES_PAGE if t != "rapport")
CONTENUS_TYPE = tuple(c for c in CONTENUS_PAGE if c != "objets")
"""Contenu qui fixe le type d'une page (tout sauf le dessin libre)."""


def _texte(valeurs: Mapping[str, str]) -> str:
    return "".join(f"{a}{valeurs[a]}" for a in ASPECTS if valeurs.get(a))


def _valeurs(page: Page) -> dict[str, str]:
    return {a: r.code for a, r in structure_de(page).items()}


def _sans_document(valeurs: Mapping[str, str]) -> dict[str, str]:
    return {a: c for a, c in valeurs.items() if a != "&"}


def _verifier_numero(numero: Any) -> str:
    n = str(numero if numero is not None else "").strip()
    if not n:
        raise ErreurDepot(msg("refus.schemas.creer_page"))
    if len(n) > LONGUEUR_NUMERO or "/" in n or any(c in n for c in "\n\r\t"):
        raise ErreurDepot(msg("refus.pages.numero", numero=n, n=LONGUEUR_NUMERO))
    return n


def _lire_cible(structure: str | Mapping[str, str] | None) -> dict[str, str]:
    valeurs = lire_structure(structure) if isinstance(structure, str) or structure is None else dict(structure)
    for a in valeurs:
        if a not in ASPECTS:
            raise ErreurDepot(msg("refus.projets.appliquer_structure", aspect=a, liste=" ".join(ASPECTS)))
    return valeurs


def _verifier_pages(pages: Iterable[Page], projet: Projet) -> list[Page]:
    liste = list(dict.fromkeys(pages))
    for p in liste:
        if p.projet_id != projet.id:
            raise ErreurDepot(msg("refus.pages.autre_projet", page=nom_page(p)))
    return liste


# --- appareils qui suivent la structure de leurs pages -----------------------------------------------------------


def _pages_de_schema(ap: Appareil) -> set:
    """Pages où l'appareil est représenté en schéma (symboles, boîtes noires, traits de câble, blindages)."""
    return {r.page_id for f in ap.fonctions for r in [*f.placements, *f.boites_noires, *f.definitions_cable, *f.blindages]}


def appareils_suiveurs(pages: Collection[Page]) -> dict[Appareil, Page]:
    """Appareils « de ces pages » : de la structure de leur page (hors `&`), représentés en schéma sur ces seules pages,
    et sur des pages de même structure. Rend appareil → une de ses pages."""
    ids = {p.id for p in pages}
    par_id = {p.id: p for p in pages}
    trouves: dict[Appareil, Page] = {}
    vus: set = set()
    for p in pages:
        for nom in ("placements", "boites_noires", "definitions_cable", "blindages"):
            for r in getattr(p, nom):
                ap = r.fonction.appareil
                if ap.id in vus:
                    continue
                vus.add(ap.id)
                ou = _pages_de_schema(ap)
                if not ou <= ids:
                    continue
                propre = {a: r_.code for a, r_ in structure_de(ap).items()}
                if all(_sans_document(_valeurs(par_id[i])) == propre for i in ou):
                    trouves[ap] = p
    return trouves


def _faire_suivre(session: Session, projet: Projet, suiveurs: Mapping[Appareil, Page], avant: Mapping[uuid.UUID, dict[str, str]]) -> list[tuple[str, str]]:
    """Après le changement de structure des pages : chaque appareil suiveur prend la nouvelle structure de sa page.
    Vérifie d'abord qu'aucun repère complet n'est déjà pris ; rend (ancien repère, nouveau)."""
    bouges: dict[Appareil, dict[str, str]] = {}
    for ap, p in suiveurs.items():
        nouvelle = _sans_document(_valeurs(p))
        if nouvelle != _sans_document(avant[p.id]):
            bouges[ap] = nouvelle
    if not bouges:
        return []
    restent = {texte_structure(a) + a.identifiant for a in projet.appareils if a not in bouges}
    cibles = [_texte(v) + ap.identifiant for ap, v in bouges.items()]
    pris = sorted({c for c in cibles if c in restent or cibles.count(c) > 1})
    if pris:
        raise ErreurDepot(msg("refus.pages.appareil_pris", liste=", ".join(pris)))
    faits = []
    for ap, v in sorted(bouges.items(), key=lambda x: x[0].repere):
        ancien = ap.repere
        appliquer_structure(session, ap, projet, v, aspects=ASPECTS_APPAREIL)
        faits.append((ancien, _texte(v) + ap.identifiant))
    session.flush()
    return faits


# --- propriétés de page ------------------------------------------------------------------------------------------


@dataclass
class RapportPage:
    """Ce qu'a fait `modifier_page` ou `deplacer_pages`."""

    pages: list[Page] = field(default_factory=list)
    appareils: list[tuple[str, str]] = field(default_factory=list)
    """(ancien repère, nouveau) des appareils qui ont suivi la structure de leur page."""

    def en_dict(self) -> dict[str, Any]:
        return {"pages": [{"id": str(p.id), "nom_complet": nom_page(p)} for p in self.pages],
                "appareils": [{"avant": a, "apres": n} for a, n in self.appareils]}


def _changer_type(session: Session, page: Page, type_: str, formulaire: Any) -> None:
    if type_ not in TYPES_MODIFIABLES:
        raise ErreurDepot(msg("refus.schemas.creer_page.2", type_=type_, liste=", ".join(TYPES_MODIFIABLES)))
    if type_ != page.type and any(getattr(page, c) for c in CONTENUS_TYPE):
        raise ErreurDepot(msg("refus.pages.type_contenu", page=nom_page(page), avant=page.type, apres=type_))
    page.type = type_
    if type_ == "garde":
        voulu = None if formulaire is INCHANGE or not formulaire else formulaire
        page.formulaire = _formulaire_garde(page.projet, voulu or page.formulaire)
    else:
        if formulaire not in (INCHANGE, None, ""):
            raise ErreurDepot(msg("refus.schemas.creer_page.3"))
        page.formulaire = None
    if type_ != "implantation":
        page.vue = None
        if type_ != "topologie":
            page.echelle = None
        elif not page.echelle:  # page devenue plan de topologie : 1:100 par défaut
            from tableau.db.depot_topologie import ECHELLE_DEFAUT

            page.echelle = ECHELLE_DEFAUT


def modifier_page(session: Session, page: Page, *, numero: Any = INCHANGE, structure: Any = INCHANGE, nom: Any = INCHANGE,
                  type_: Any = INCHANGE, cartouche: Any = INCHANGE, formulaire: Any = INCHANGE, echelle: Any = INCHANGE,
                  vue: Any = INCHANGE, proprietes: Any = INCHANGE, suivre: bool = True) -> RapportPage:
    """Propriétés de la page (voir le module). `structure` : la structure complète de la page (`=A1+S01&EFS`, vide :
    aucune) ; `proprietes` : propriétés libres fusionnées (une valeur vide retire la propriété) ; `suivre` : les
    appareils de la page suivent un changement de structure. Rien n'est écrit en cas de refus."""
    verifier_modifiable(page)
    projet = page.projet
    avant = {page.id: _valeurs(page)}
    nouveau_numero = page.numero if numero is INCHANGE else _verifier_numero(numero)
    valeurs = avant[page.id] if structure is INCHANGE else _lire_cible(structure or None)
    nom_complet = _texte(valeurs) + "/" + nouveau_numero
    if nom_complet != nom_page(page) and any(nom_page(x) == nom_complet for x in pages_du_projet(session, projet) if x is not page):
        raise ErreurDepot(msg("refus.schemas.creer_page.4", nom_complet=nom_complet))
    if proprietes is not INCHANGE and proprietes is not None and (
            not isinstance(proprietes, Mapping) or not all(isinstance(k, str) and k.strip() for k in proprietes)):
        raise ErreurDepot(msg("refus.pages.proprietes"))
    if proprietes not in (INCHANGE, None):
        from tableau.db.depot_projets import proprietes_controlees

        proprietes = proprietes_controlees(projet, "page", proprietes)
    if cartouche is not INCHANGE and cartouche:
        code_cartouche = _gabarit_cartouche(projet, cartouche).code
    else:
        code_cartouche = page.cartouche
    nouveau_type = page.type if type_ in (INCHANGE, None, "") else str(type_)
    if nouveau_type != "implantation":
        if echelle not in (INCHANGE, None, "") and nouveau_type != "topologie":
            raise ErreurDepot(msg("refus.schemas.creer_page.5"))
        if vue not in (INCHANGE, None, "", "face"):
            raise ErreurDepot(msg("refus.schemas.creer_page.6"))
    suiveurs = appareils_suiveurs([page]) if suivre and valeurs != avant[page.id] else {}
    with session.begin_nested():
        if type_ not in (INCHANGE, None, "") or (formulaire is not INCHANGE and page.type == "garde"):
            _changer_type(session, page, nouveau_type, formulaire)
        elif formulaire not in (INCHANGE, None, ""):
            raise ErreurDepot(msg("refus.schemas.creer_page.3"))
        page.cartouche = code_cartouche
        if nouveau_type == "implantation":
            from tableau.db.depot_implantation import lire_echelle, lire_vue

            if echelle is not INCHANGE:
                e = lire_echelle(echelle) if echelle not in (None, "") else None
                page.echelle = None if e == 1 else e
            if vue is not INCHANGE:
                page.vue = lire_vue(vue) if vue not in (None, "") else None
        if nouveau_type == "topologie" and echelle is not INCHANGE:  # échelle du plan : longueur automatique des chemins
            from tableau.db.depot_implantation import lire_echelle

            e = lire_echelle(echelle) if echelle not in (None, "") else None
            page.echelle = None if e == 1 else e
        page.numero = nouveau_numero
        if valeurs != avant[page.id]:
            appliquer_structure(session, page, projet, valeurs, aspects=ASPECTS)
        if nom is not INCHANGE:
            renommer_page(session, page, nom)
        if proprietes not in (INCHANGE, None):
            page.proprietes = {k: v for k, v in {**(page.proprietes or {}), **proprietes}.items() if v not in (None, "")}
        session.flush()
        rapport = RapportPage([page])
        rapport.appareils = _faire_suivre(session, projet, suiveurs, avant)
    return rapport


# --- numéroter les pages -----------------------------------------------------------------------------------------

_NUMERO = re.compile(r"^(\D*?)(\d+)(.*)$")


@dataclass
class LignePage:
    """Une ligne d'aperçu (numérotation, copie, déplacement) : la page, son nom avant, le nom après."""

    page: Page
    structure: str
    numero: str
    conflit: bool = False
    bloquee: str | None = None
    """Pourquoi la page ne pourra pas être écrite (verrou d'un autre utilisateur, page de rapport, droit), ou rien."""

    @property
    def apres(self) -> str:
        return f"{self.structure}/{self.numero}"

    @property
    def change(self) -> bool:
        return self.apres != nom_page(self.page)

    def en_dict(self) -> dict[str, Any]:
        return {"id": str(self.page.id), "avant": nom_page(self.page), "apres": self.apres, "structure": self.structure,
                "numero": self.numero, "conflit": self.conflit, "change": self.change, "bloquee": self.bloquee}


def raison_bloquee(page: Page) -> str | None:
    """Pourquoi l'écriture de la page serait refusée, ou rien : les mêmes vérifications qu'à l'écriture (verrou d'un
    autre utilisateur sur la page ou le projet, page de rapport, droit d'écrire la page dans sa structure). L'aperçu
    les fait d'avance, pour ne pas montrer une numérotation que la validation refuserait."""
    from sqlalchemy.orm import object_session

    from tableau.db.acces import verifier_droit
    from tableau.droits import droit_pour_table

    try:
        verifier_modifiable(page)
        if (session := object_session(page)) is not None:
            verifier_droit(session, droit_pour_table(Page.__tablename__), objet=page)
    except ErreurDepot as e:
        return str(e)
    return None


def _bloquees(lignes: list[LignePage]) -> list[LignePage]:
    """Marque les lignes dont la page change de nom mais ne pourra pas être écrite (`raison_bloquee`)."""
    for x in lignes:
        x.bloquee = raison_bloquee(x.page) if x.change else None
    return lignes


def _decouper(numero: str) -> tuple[str, int | None, str]:
    """`A10b` → ("A", 10, "b") ; `X` → ("X", None, "")."""
    m = _NUMERO.match(numero)
    if m is None:
        return numero, None, ""
    return m.group(1), int(m.group(2)), m.group(3)


def _suffixe(style: str, rang: int) -> str:
    """Sous-page n° `rang` (1, 2…) dans le style d'un suffixe (`a`, `A`, `.1`, `-1`)."""
    if re.fullmatch(r"[a-z]", style):
        return chr(ord("a") + (rang - 1) % 26) * (1 + (rang - 1) // 26)
    if re.fullmatch(r"[A-Z]", style):
        return chr(ord("A") + (rang - 1) % 26) * (1 + (rang - 1) // 26)
    m = re.fullmatch(r"(\D+)\d+", style)
    if m:
        return f"{m.group(1)}{rang}"
    return style


def _conflits(lignes: list[LignePage], autres: Iterable[Page]) -> list[LignePage]:
    """Marque les lignes dont le nom d'arrivée est celui d'une page qui reste, ou d'une autre ligne."""
    pris = {nom_page(p) for p in autres}
    noms = [x.apres for x in lignes]
    for x in lignes:
        x.conflit = x.apres in pris or noms.count(x.apres) > 1
    return lignes


def _choisir(session: Session, projet: Projet, pages: Iterable[Page] | None) -> list[Page]:
    tous = pages_du_projet(session, projet)
    if pages is None:
        return [p for p in tous if p.rapport_id is None]
    voulus = {p.id for p in _verifier_pages(pages, projet)}
    return [p for p in tous if p.id in voulus and p.rapport_id is None]


def planifier_numerotation(session: Session, projet: Projet, pages: Iterable[Page] | None = None, debut: int = 1, pas: int = 1,
                           garder_intervalle: bool = False, garder_texte: bool = True, sous_pages: str = "garder",
                           par_structure: bool = True) -> list[LignePage]:
    """Aperçu de « Numéroter les pages » (voir le module) : une ligne par page, dans l'ordre des pages."""
    try:
        debut, pas = int(debut), int(pas)
    except (TypeError, ValueError):
        raise ErreurDepot(msg("refus.pages.debut_pas")) from None
    if debut < 0 or pas < 1:
        raise ErreurDepot(msg("refus.pages.debut_pas"))
    if sous_pages not in SOUS_PAGES:
        raise ErreurDepot(msg("refus.pages.sous_pages", valeur=sous_pages, liste=", ".join(SOUS_PAGES)))
    choisies = _choisir(session, projet, pages)
    lignes: list[LignePage] = []
    compteurs: dict[str, int] = {}
    premiers: dict[str, int] = {}
    derniers: dict[str, tuple] = {}  # par structure (ou projet) : (groupe, numéro attribué, rang de sous-page, style)
    for p in choisies:
        structure = texte_structure(p)
        cle = structure if par_structure else ""
        prefixe, principal, suffixe = _decouper(p.numero)
        groupe = (prefixe, principal) if principal is not None else None
        etat = derniers.get(cle)
        if sous_pages != "principales" and groupe is not None and etat is not None and etat[0] == groupe:
            n, rang, style = etat[1], etat[2] + 1, etat[3] or suffixe  # sous-page de la page principale précédente
        else:
            if garder_intervalle and principal is not None:
                premiers.setdefault(cle, principal)
                n = debut + principal - premiers[cle]
                if cle in compteurs and n <= compteurs[cle]:
                    n = compteurs[cle] + 1
            else:
                n = debut if cle not in compteurs else compteurs[cle] + (1 if garder_intervalle else pas)
            rang, style = (1 if suffixe else 0), suffixe
        compteurs[cle] = n
        derniers[cle] = (groupe, n, rang, style)
        if sous_pages == "principales":
            fin = ""
        elif sous_pages == "numeroter" and suffixe:
            fin = _suffixe(style, max(rang, 1))
        else:
            fin = suffixe
        lignes.append(LignePage(p, structure, f"{prefixe if garder_texte else ''}{n}{fin}"))
    ids = {x.page.id for x in lignes}
    return _bloquees(_conflits(lignes, [p for p in pages_du_projet(session, projet) if p.id not in ids]))


def numeroter_pages(session: Session, projet: Projet, pages: Iterable[Page] | None = None, **options: Any) -> list[LignePage]:
    """Numérote les pages comme `planifier_numerotation` les montre ; refusé si un nom tombe sur une autre page."""
    lignes = planifier_numerotation(session, projet, pages, **options)
    _ecrire_noms(session, lignes)
    return lignes


def _ecrire_noms(session: Session, lignes: list[LignePage], suivre: bool = False) -> list[tuple[str, str]]:
    """Écrit les noms d'arrivée (numéro, structure) d'un aperçu sans conflit. Rend les appareils qui ont suivi. Seules
    les pages dont le nom change sont écrites (et vérifiées : une page verrouillée qui garde son nom ne gêne pas)."""
    conflits = [x.apres for x in lignes if x.conflit]
    if conflits:
        raise ErreurDepot(msg("refus.pages.conflit", liste=", ".join(dict.fromkeys(conflits))))
    lignes = [x for x in lignes if x.change]
    for x in lignes:
        verifier_modifiable(x.page)
        if len(x.numero) > LONGUEUR_NUMERO:
            raise ErreurDepot(msg("refus.pages.numero", numero=x.numero, n=LONGUEUR_NUMERO))
    if not lignes:
        return []
    projet = lignes[0].page.projet
    avant = {x.page.id: _valeurs(x.page) for x in lignes}
    bougees = [x.page for x in lignes if lire_structure(x.structure) != avant[x.page.id]]
    suiveurs = appareils_suiveurs(bougees) if suivre and bougees else {}
    with session.begin_nested():
        for x in lignes:
            x.page.numero = x.numero
            valeurs = lire_structure(x.structure)
            if valeurs != avant[x.page.id]:
                appliquer_structure(session, x.page, projet, valeurs, aspects=ASPECTS)
        session.flush()
        return _faire_suivre(session, projet, suiveurs, avant)


# --- copier et déplacer des pages --------------------------------------------------------------------------------


def _cible_de(page: Page, remplace: Mapping[str, str]) -> str:
    return _texte({**_valeurs(page), **remplace})


def _plus_haut(projet_pages: Iterable[Page], structure: str) -> int:
    nums = [_decouper(p.numero)[1] for p in projet_pages if texte_structure(p) == structure]
    return max((n for n in nums if n is not None), default=0)


def _projet_source(projet: Projet, source: Projet | None) -> Projet:
    """Projet d'où viennent les pages copiées : le projet lui-même, ou un autre projet du même profil."""
    if source is None or source.id == projet.id:
        return projet
    if source.profil_id != projet.profil_id:
        raise ErreurDepot(msg("refus.pages.autre_profil", source=source.code, projet=projet.code))
    return source


def _planifier(session: Session, projet: Projet, pages: Iterable[Page], structure: str | Mapping[str, str] | None, numero: Any,
               pas: int, numeros: list[str] | None, garder: bool, restent: Iterable[Page],
               source: Projet | None = None) -> list[LignePage]:
    source = _projet_source(projet, source)
    sources = _verifier_pages(pages, source)
    if not sources:
        raise ErreurDepot(msg("refus.pages.aucune"))
    remplace = _lire_cible(structure or None)
    try:
        pas = int(pas)
    except (TypeError, ValueError):
        raise ErreurDepot(msg("refus.pages.debut_pas")) from None
    if pas < 1:
        raise ErreurDepot(msg("refus.pages.debut_pas"))
    if numeros is not None and len(numeros) != len(sources):
        raise ErreurDepot(msg("refus.pages.numeros", n=len(numeros), pages=len(sources)))
    restent = list(restent)
    rangs = {x.id: i for i, x in enumerate(pages_du_projet(session, source))}
    ordre = sorted(sources, key=lambda p: rangs[p.id])
    if numeros is not None:  # donnés dans l'ordre des pages passées, comme la table de la fenêtre
        ordre = sources
    lignes: list[LignePage] = []
    suivant: dict[str, int] = {}
    if numero not in (None, ""):
        try:
            depart = int(str(numero).strip())
        except ValueError:
            raise ErreurDepot(msg("refus.macros.inserer_macro.7", numero=numero)) from None
    else:
        depart = None
    for i, p in enumerate(ordre):
        cible = _cible_de(p, remplace)
        if numeros is not None:
            n = _verifier_numero(numeros[i])
        elif depart is not None:
            k = suivant.get(cible, depart)
            n, suivant[cible] = str(k), k + pas
        elif garder and not any(nom_page(q) == f"{cible}/{p.numero}" for q in restent):
            n = p.numero
        else:
            k = suivant.get(cible, _plus_haut(restent, cible) + 1)
            n, suivant[cible] = str(k), k + pas
        lignes.append(LignePage(p, cible, n))
    return _conflits(lignes, restent)


def planifier_copie(session: Session, projet: Projet, pages: Iterable[Page], structure: str | Mapping[str, str] | None = None,
                    numero: Any = None, pas: int = 1, numeros: list[str] | None = None,
                    source: Projet | None = None) -> list[LignePage]:
    """Aperçu de la copie (fenêtre « Struktur anpassen ») : une ligne par page copiée, nom d'arrivée et conflit ;
    `source` : projet des pages copiées s'il n'est pas `projet` (même profil)."""
    return _planifier(session, projet, pages, structure, numero, pas, numeros, False, pages_du_projet(session, projet),
                      source)


def planifier_deplacement(session: Session, projet: Projet, pages: Iterable[Page], structure: str | Mapping[str, str] | None = None,
                          numero: Any = None, pas: int = 1, numeros: list[str] | None = None) -> list[LignePage]:
    """Aperçu du déplacement (couper, coller) : les numéros restent s'ils sont libres à l'arrivée."""
    sources = _verifier_pages(pages, projet)
    ids = {p.id for p in sources}
    return _bloquees(_planifier(session, projet, sources, structure, numero, pas, numeros, True,
                                [p for p in pages_du_projet(session, projet) if p.id not in ids]))


def deplacer_pages(session: Session, projet: Projet, pages: Iterable[Page], structure: str | Mapping[str, str] | None = None,
                   numero: Any = None, pas: int = 1, numeros: list[str] | None = None, suivre: bool = True) -> RapportPage:
    """Couper, coller : les pages prennent la structure et les numéros de l'aperçu ; leurs appareils suivent."""
    lignes = planifier_deplacement(session, projet, pages, structure, numero, pas, numeros)
    faits = _ecrire_noms(session, lignes, suivre=suivre)
    return RapportPage([x.page for x in lignes], faits)


@dataclass
class RapportCopie:
    pages: list[tuple[Page, Page]] = field(default_factory=list)
    """(page source, copie)."""
    appareils: list[Appareil] = field(default_factory=list)
    renumerotations: list[tuple[str, str]] = field(default_factory=list)
    objets: int = 0

    def en_dict(self) -> dict[str, Any]:
        return {"pages": [{"source": str(a.id), "id": str(b.id), "avant": nom_page(a), "nom_complet": nom_page(b)} for a, b in self.pages],
                "appareils": [{"id": str(a.id), "repere": a.repere} for a in self.appareils],
                "renumerotations": [{"avant": a, "apres": n} for a, n in self.renumerotations], "objets": self.objets}


def _origine(page: Page) -> dict[str, Appareil]:
    """Identifiant d'appareil dans la macro de la page → appareil d'origine (comme `extraire` du presse-papiers)."""
    from tableau.db.depot_boites_noires import identifiant_propre

    origine: dict[str, Appareil] = {}
    for nom in ("placements", "boites_noires", "definitions_cable", "blindages", "placements_implantation"):
        for o in getattr(page, nom):
            ap = o.fonction.appareil
            origine.setdefault(ap.identifiant, ap)
            origine.setdefault(identifiant_propre(ap), ap)
    return origine


def copier_pages(session: Session, projet: Projet, pages: Iterable[Page], structure: str | Mapping[str, str] | None = None,
                 numero: Any = None, pas: int = 1, numeros: list[str] | None = None, appareils: str = "nouveaux",
                 types: Collection[str] | None = None, prefixe: bool = False, source: Projet | None = None) -> RapportCopie:
    """Copie les pages avec leur contenu (voir le module) ; `source` : projet des pages s'il n'est pas `projet` (copie
    entre projets du même profil). `appareils` : mode d'insertion des repères — `nouveaux`
    (défaut : renumérotés s'ils sont pris), `inchanges`, `numeroter`, `marquer` (fenêtre « Einfügemodus » d'EPLAN) ;
    `types`, `prefixe` : comme `coller`. Rien n'est écrit en cas de refus."""
    from tableau.bibliotheque.schema import Macro
    from tableau.db.depot_macros import TYPES_NUMEROTES, Numerotation, creer_macro, inserer_macro

    modes = {"nouveaux": "si_pris", "inchanges": "inchanges", "numeroter": "numeroter", "marquer": "marquer"}
    if appareils not in modes:
        raise ErreurDepot(msg("presse_papiers.mode", mode=appareils, liste=", ".join(modes)))
    numerotation = Numerotation(modes[appareils], frozenset(TYPES_NUMEROTES if types is None else types), bool(prefixe))
    lignes = planifier_copie(session, projet, pages, structure, numero, pas, numeros, source)
    conflits = [x.apres for x in lignes if x.conflit]
    if conflits:
        raise ErreurDepot(msg("refus.pages.conflit", liste=", ".join(dict.fromkeys(conflits))))
    for x in lignes:
        if x.page.rapport_id is not None:
            raise ErreurDepot(msg("refus.pages.copier_rapport", page=nom_page(x.page)))
    representees = {r.fonction_id for x in lignes for nom in ("placements", "boites_noires", "placements_implantation")
                    for r in getattr(x.page, nom)}
    rapport = RapportCopie()
    copies: dict[uuid.UUID, Appareil] = {}
    with session.begin_nested():
        for x in lignes:
            source = x.page
            origine = _origine(source)
            d = creer_macro(session, source, code="copie-de-page", representees_en_plus=representees)
            for v in d.get("variantes") or []:
                for pm in v.get("pages") or []:
                    pm.pop("structure", None)  # la structure d'arrivée est celle de la ligne (`&` compris)
            macro = Macro.model_validate(d)
            existants = {ident: copies[ap.id] for ident, ap in origine.items() if ap.id in copies}
            r = inserer_macro(session, projet, macro.code, contenu=macro, structure=x.structure or "", numeros=[x.numero],
                              existants=existants, numerotation=numerotation)
            for ident, ap in origine.items():
                if ident in r.par_identifiant:
                    copies.setdefault(ap.id, r.par_identifiant[ident])
            copie = r.pages[0]
            copie.proprietes = dict(source.proprietes or {})
            copie.cotes = source.cotes
            rapport.pages.append((source, copie))
            rapport.appareils += r.appareils
            rapport.renumerotations += r.renumerotations
            rapport.objets += r.objets
        session.flush()
    return rapport
