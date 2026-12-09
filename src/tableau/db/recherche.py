"""Rechercher et remplacer dans un projet, comme « Suchen » et « Ersetzen » d'EPLAN.

**Rechercher** (`rechercher`) parcourt les textes du projet courant : repères d'appareil (identifiant, sans la
structure, comme l'option « Betriebsmittelkennzeichen » d'EPLAN) et clés d'interruption, textes de fonction et
d'appareil (chaque langue), propriétés libres des appareils, des fonctions, des pages et du projet, adresses et
mnémoniques des points automate, textes du dessin libre (chaque langue), numéros de liaison, noms de potentiel,
descriptions des pages et des révisions. Les catégories (`CATEGORIES`) choisissent où chercher, comme les cases
« Suchen in » d'EPLAN ; les pages (`pages`) restreignent la recherche aux objets posés sur ces pages (et aux appareils
qui y ont une représentation).

Le terme cherché est une sous-chaîne, sans distinction de casse par défaut (`casse` : la casse compte), ou un mot
entier (`mot_entier`) ; les jokers d'EPLAN y valent : `*` (plusieurs caractères hors espace), `?` (un caractère),
et un caractère entre crochets (`[*]`, `[?]`) se lit tel quel. La lecture filtrée par les droits s'applique : un objet
illisible n'est pas trouvé.

Chaque résultat (`Resultat`, liste « Suchergebnisse » d'EPLAN) dit l'objet (type, id, nom : repère ou page), la
propriété (`champ` : `identifiant`, `libelle.fr`, `proprietes.tension`, `contenu`, `numero`…), sa valeur, et où le
voir : page et objet à sélectionner sur la page (`cible`) ; l'éditeur y saute. Les résultats suivent l'ordre du
projet : projet et révisions, puis les pages dans l'ordre (objets de haut en bas, de gauche à droite), puis les
appareils sans représentation. Comme la liste des résultats d'EPLAN, elle se trie autrement (`trier`, `TRIS` : par
objet, propriété, valeur ou page, à l'endroit ou à l'envers) et s'exporte en CSV (`en_csv` : objet, propriété,
valeur, page, modifiable ; `;` et UTF-8 avec BOM, comme les autres CSV de tableau, pour Excel).

**Remplacer** (`remplacer`) écrit le remplacement dans les résultats choisis (`ids`) ou dans tous, en une seule
écriture (une opération annulable, Ctrl+Z ; `tableau annuler`). Seul le terme trouvé change, dans la langue où il est
trouvé : les autres langues ne bougent pas (comme EPLAN, qui ne traduit pas le texte remplacé). Chaque objet passe
par les droits de l'acteur et les verrous (projet, page, appareil) ; un objet refusé reste tel quel et est listé avec
la raison : droit, verrou d'un autre, révision (une révision figée ne change plus ; une révision ouverte se règle dans
Projet › Révisions, hors de l'annulation), page de rapport (générée), repère refusé par le standard ou déjà pris,
valeur vide ou trop longue.
"""

from __future__ import annotations

import re
import uuid
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy.orm import Session

from tableau.constats import Texte, msg, traduit
from tableau.db.depot import ErreurDepot
from tableau.db.projets import Appareil, Fonction, Projet, StatutRevision
from tableau.db.schemas import Interruption, Page

CATEGORIES = ("repere", "libelle", "proprietes", "automate", "texte", "liaison", "potentiel", "page", "revision")
"""Où chercher (« Suchen in » d'EPLAN) : repères (identifiant d'appareil, clé d'interruption), textes de fonction et
d'appareil, propriétés libres, adresses et mnémoniques automate, dessin libre, numéros de liaison, noms de potentiel,
descriptions de page, descriptions de révision."""
MAX_RESULTATS = 5000
"""Résultats au plus d'une recherche (la liste dit qu'elle est tronquée)."""
TYPES_TEXTE = ("texte", "note", "cadre")
"""Dessin libre qui porte un texte."""


@dataclass
class Resultat:
    """Une valeur trouvée : l'objet, la propriété, sa valeur et où le voir."""

    type: str
    """`appareil`, `fonction`, `interruption`, `objet`, `definition_liaison`, `definition_potentiel`, `page`, `projet`,
    `revision`."""
    objet: Any
    champ: str
    categorie: str
    valeur: str
    nom: str
    page: Page | None = None
    cible: Any = None
    """Objet à sélectionner sur `page` (symbole, boîte noire, objet posé)."""
    raison: Texte | None = None
    """Raison pour laquelle la valeur ne se remplace pas (révision, page de rapport), connue dès la recherche."""
    rang: tuple = field(default=())

    @property
    def id(self) -> str:
        return f"{self.type}:{self.objet.id}:{self.champ}"

    def en_dict(self, langue: str | None = None) -> dict[str, Any]:
        from tableau.db.depot_schemas import nom_page

        c = self.cible
        return {
            "id": self.id, "type": self.type, "objet": str(self.objet.id), "champ": self.champ, "categorie": self.categorie,
            "valeur": self.valeur, "nom": self.nom,
            "page": str(self.page.id) if self.page is not None else None,
            "nom_page": nom_page(self.page) if self.page is not None else None,
            "cible": str(c.id) if c is not None else None, "cible_type": _type_cible(c),
            "x": getattr(c, "x", None) if c is not None else None, "y": getattr(c, "y", None) if c is not None else None,
            "modifiable": self.raison is None, "raison": traduit(self.raison, langue) if self.raison is not None else None,
        }


def _type_cible(c) -> str | None:
    """Type de l'objet sur la page (`data-type` du rendu SVG)."""
    if c is None:
        return None
    return {"placement_symbole": "placement", "boite_noire": "boite_noire", "objet_graphique": "objet",
            "definition_liaison": "definition_liaison", "definition_potentiel": "definition", "interruption": "interruption"
            }.get(c.__tablename__, c.__tablename__)


@dataclass
class Recherche:
    resultats: list[Resultat]
    tronquee: bool = False


# --- motif ----------------------------------------------------------------------------------------------------


def motif(terme: str, casse: bool = False, mot_entier: bool = False) -> re.Pattern:
    """Expression du terme cherché : jokers `*` (caractères hors espace) et `?` (un caractère), `[x]` littéral."""
    terme = str(terme or "")
    if not terme.strip():
        raise ErreurDepot(msg("refus.recherche.terme"))
    morceaux = []
    i = 0
    while i < len(terme):
        c = terme[i]
        if c == "[" and (j := terme.find("]", i + 2)) > 0:
            morceaux.append(re.escape(terme[i + 1:j]))
            i = j + 1
            continue
        morceaux.append(r"\S*" if c == "*" else "." if c == "?" else re.escape(c))
        i += 1
    expr = "".join(morceaux)
    if mot_entier:
        expr = rf"(?<!\w)(?:{expr})(?!\w)"
    return re.compile(expr, 0 if casse else re.IGNORECASE)


def _trouve(m: re.Pattern, valeur: str) -> bool:
    return any(x.group(0) for x in m.finditer(valeur)) if valeur else False


# --- parcours ---------------------------------------------------------------------------------------------------


def _textes(d) -> Iterator[tuple[str, str]]:
    """(clé, texte) d'un dictionnaire de textes (multilingue ou propriétés) : les valeurs textuelles seulement, dans
    l'ordre des clés (le même sous SQLite et PostgreSQL)."""
    for k in sorted(d or {}):
        v = d[k]
        if isinstance(v, str) and v:
            yield str(k), v


def _representation(f: Fonction, pages: set | None):
    """Représentation d'une fonction à montrer : la principale d'abord, sur les pages choisies s'il y en a."""
    reps = sorted(f.representations, key=lambda r: (not r.principal, r.type_representation != "principale"))
    if pages is not None:
        reps = [r for r in reps if r.page_id in pages]
    return reps[0] if reps else None


def _representation_appareil(ap: Appareil, pages: set | None):
    for f in sorted(ap.fonctions, key=lambda f: (not f.est_principale, f.ordre)):
        if (r := _representation(f, pages)) is not None:
            return r
    return None


def _candidats(session: Session, projet: Projet, categories: set[str], pages: set | None) -> Iterator[Resultat]:
    """Toutes les valeurs textuelles des catégories, avant le filtre du terme."""
    from tableau.db.depot_schemas import nom_page, pages as pages_du_projet

    if pages is None:
        if "proprietes" in categories:
            for k, v in _textes(projet.proprietes):
                yield Resultat("projet", projet, f"proprietes.{k}", "proprietes", v, projet.code)
        if "revision" in categories:
            for r in sorted(projet.revisions, key=lambda r: r.numero):
                raison = msg("recherche.refus.revision_figee" if r.statut != StatutRevision.BROUILLON
                             else "recherche.refus.revision_ouverte")
                if r.description:
                    yield Resultat("revision", r, "description", "revision", r.description,
                                   msg("recherche.nom.revision", indice=r.indice or r.numero), raison=raison)
    liste_pages = [pg for pg in pages_du_projet(session, projet) if pages is None or pg.id in pages]
    for pg in liste_pages:
        rapport = pg.rapport_id is not None
        if "page" in categories:
            for k, v in _textes(pg.nom):
                yield Resultat("page", pg, f"nom.{k}", "page", v, nom_page(pg), pg,
                               raison=msg("recherche.refus.page_rapport") if rapport else None)
        if "proprietes" in categories:
            for k, v in _textes(pg.proprietes):
                yield Resultat("page", pg, f"proprietes.{k}", "proprietes", v, nom_page(pg), pg)
        if rapport:  # contenu généré par le rapport : ni cherché ni remplacé (régénéré par « actualiser »)
            continue
        if "texte" in categories:
            for o in pg.objets:
                if o.type not in TYPES_TEXTE:
                    continue
                if o.contenu:
                    yield Resultat("objet", o, "contenu", "texte", o.contenu, nom_page(pg), pg, o)
                for k, v in _textes(o.textes):
                    yield Resultat("objet", o, f"textes.{k}", "texte", v, nom_page(pg), pg, o)
        if "liaison" in categories:
            for d in pg.definitions_liaison:
                if d.numero:
                    yield Resultat("definition_liaison", d, "numero", "liaison", d.numero, nom_page(pg), pg, d)
        if "potentiel" in categories:
            for d in pg.definitions:
                if d.nom:
                    yield Resultat("definition_potentiel", d, "nom", "potentiel", d.nom, nom_page(pg), pg, d)
        if "repere" in categories:
            for it in pg.interruptions:
                if it.cle:
                    yield Resultat("interruption", it, "cle", "repere", it.cle, nom_page(pg), pg, it)
    if not categories & {"repere", "libelle", "proprietes", "automate"}:
        return
    for ap in sorted(projet.appareils, key=lambda a: a.repere):
        r_ap = _representation_appareil(ap, pages)
        if pages is not None and r_ap is None:
            continue
        lieu = (r_ap.page if r_ap is not None else None, r_ap)
        if "repere" in categories:
            yield Resultat("appareil", ap, "identifiant", "repere", ap.identifiant, ap.repere, *lieu)
        if "libelle" in categories:
            for k, v in _textes(ap.libelle):
                yield Resultat("appareil", ap, f"libelle.{k}", "libelle", v, ap.repere, *lieu)
        if "proprietes" in categories:
            for k, v in _textes(ap.proprietes):
                yield Resultat("appareil", ap, f"proprietes.{k}", "proprietes", v, ap.repere, *lieu)
        for f in ap.fonctions:
            r_f = _representation(f, pages)
            if pages is not None and r_f is None:
                continue
            lieu_f = (r_f.page, r_f) if r_f is not None else lieu
            nom = f.repere + (f" ({f.nom})" if not f.designation and len(ap.fonctions) > 1 else "")
            if "libelle" in categories:
                for k, v in _textes(f.libelle):
                    yield Resultat("fonction", f, f"libelle.{k}", "libelle", v, nom, *lieu_f)
            if "proprietes" in categories:
                for k, v in _textes(f.proprietes):
                    yield Resultat("fonction", f, f"proprietes.{k}", "proprietes", v, nom, *lieu_f)
            if "automate" in categories:
                for champ in ("adresse", "mnemonique"):
                    if v := getattr(f, champ):
                        yield Resultat("fonction", f, champ, "automate", v, nom, *lieu_f)


def _rang(r: Resultat, rangs: dict) -> tuple:
    """Ordre de la liste : projet et révisions, puis les pages dans l'ordre (objets de haut en bas, de gauche à
    droite), puis ce qui n'est sur aucune page."""
    if r.type in ("projet", "revision"):
        return (0, 0, 0.0, 0.0, r.nom, r.champ)
    if r.page is None:
        return (2, 0, 0.0, 0.0, r.nom, r.champ)
    c = r.cible
    return (1, rangs.get(r.page.id, 0), float(getattr(c, "y", 0) or 0) if c is not None else -1.0,
            float(getattr(c, "x", 0) or 0) if c is not None else -1.0, r.nom, r.champ)


TRIS = ("lieu", "nom", "champ", "valeur", "page")
"""Ordres de la liste des résultats : `lieu` (ordre du projet, par défaut), objet, propriété, valeur, page ; préfixe
`-` : à l'envers (`-valeur`)."""


def _cle_naturelle(texte: str) -> tuple:
    """Clé de tri sans casse où les nombres se suivent par valeur (`-K2` avant `-K10`)."""
    return tuple((0, int(x), "") if x.isdigit() else (1, 0, x) for x in re.split(r"(\d+)", texte.casefold()) if x)


def trier(resultats: list[Resultat], tri: str | None = None) -> list[Resultat]:
    """Résultats dans l'ordre `tri` (`TRIS`, `-` devant : à l'envers) ; l'ordre du projet départage les égalités."""
    tri = (tri or "lieu").strip()
    envers = tri.startswith("-")
    cle = tri.lstrip("-")
    if cle not in TRIS:
        raise ErreurDepot(msg("refus.recherche.tri", tri=tri, liste=", ".join(TRIS)))
    def valeur(r: Resultat) -> tuple:
        if cle == "page":
            return (r.page is None, r.rang[:2] if r.page is not None else ())
        return () if cle == "lieu" else _cle_naturelle(str(getattr(r, cle) or ""))

    liste = sorted(resultats, key=lambda r: r.rang)  # stable : l'ordre du projet départage
    liste.sort(key=valeur, reverse=envers)  # la page suit l'ordre des pages du projet, pas leur nom
    return liste


def libelle_champ(champ: str, langue: str | None = None) -> str:
    """Nom lisible d'un champ de résultat, comme la liste de l'éditeur : « Texte (fr) », « Propriété (tension) »,
    « Repère » ; un champ inconnu reste tel quel."""
    from tableau.constats import catalogue

    nom, _, suite = champ.partition(".")
    if f"recherche.champ.{nom}" not in catalogue("fr"):
        return champ
    texte = msg(f"recherche.champ.{nom}").texte(langue)
    return f"{texte} ({suite})" if suite else texte


def en_csv(resultats: Iterable[Resultat], langue: str | None = None) -> str:
    """Liste des résultats en CSV (`;`, UTF-8 avec BOM) : objet, propriété, page, valeur, modifiable ou raison."""
    import csv
    import io

    from tableau.db.depot_schemas import nom_page

    tampon = io.StringIO()
    w = csv.writer(tampon, delimiter=";", lineterminator="\r\n")
    w.writerow([x.texte(langue) for x in (msg("recherche.csv.nom"), msg("recherche.csv.champ"), msg("recherche.csv.valeur"),
                                          msg("recherche.csv.page"), msg("recherche.csv.raison"))])
    for r in resultats:
        w.writerow([r.nom, libelle_champ(r.champ, langue), r.valeur, nom_page(r.page) if r.page is not None else "",
                    traduit(r.raison, langue) if r.raison is not None else ""])
    return "\ufeff" + tampon.getvalue()


def rechercher(session: Session, projet: Projet, terme: str, *, casse: bool = False, mot_entier: bool = False,
               categories: Iterable[str] | None = None, pages: Iterable[Page] | None = None,
               limite: int = MAX_RESULTATS, tri: str | None = None) -> Recherche:
    """Valeurs du projet où se trouve `terme` (voir le module). `categories` : sous-ensemble de `CATEGORIES` (toutes
    par défaut) ; `pages` : pages où chercher (tout le projet par défaut) ; `tri` : ordre de la liste (`TRIS`)."""
    from tableau.db.acces import lecture_partielle, lisible
    from tableau.db.depot_schemas import pages as pages_du_projet

    m = motif(terme, casse, mot_entier)
    cats = set(CATEGORIES) if not categories else set(categories)
    if inconnues := sorted(cats - set(CATEGORIES)):
        raise ErreurDepot(msg("refus.recherche.categories", inconnues=", ".join(inconnues), liste=", ".join(CATEGORIES)))
    ids_pages = None if pages is None else {pg.id for pg in pages}
    partielle = lecture_partielle(session, projet.id)
    rangs = {pg.id: k for k, pg in enumerate(pages_du_projet(session, projet))}
    trouves = []
    tronquee = False
    with session.no_autoflush:
        for r in _candidats(session, projet, cats, ids_pages):
            if not _trouve(m, r.valeur):
                continue
            if partielle and not lisible(session, r.objet):
                continue
            if len(trouves) >= limite:
                tronquee = True
                break
            r.rang = _rang(r, rangs)
            trouves.append(r)
    return Recherche(trier(trouves, tri), tronquee)


# --- remplacer ----------------------------------------------------------------------------------------------------


@dataclass
class Remplacement:
    remplaces: list[tuple[Resultat, str]] = field(default_factory=list)
    """(résultat, nouvelle valeur)."""
    refuses: list[tuple[Resultat, Texte | str]] = field(default_factory=list)

    def en_dict(self, langue: str | None = None) -> dict[str, Any]:
        return {"remplaces": [{**r.en_dict(langue), "avant": r.valeur, "apres": v} for r, v in self.remplaces],
                "refuses": [{**r.en_dict(langue), "raison": traduit(x, langue)} for r, x in self.refuses]}


def _longueur_max(objet, colonne: str) -> int | None:
    col = objet.__table__.c.get(colonne)
    return getattr(col.type, "length", None) if col is not None else None


def _refus_ecriture(session: Session, objet, acteur: str) -> Texte | str | None:
    """Raison pour laquelle l'acteur ne peut pas écrire `objet` (droit, verrou d'un autre), sinon `None`."""
    from tableau.db.acces import ErreurDroit, verifier_droit
    from tableau.db.verrous import ErreurVerrou, cibles_de, verifier_cibles
    from tableau.droits import droit_pour_table

    try:
        verifier_droit(session, droit_pour_table(objet.__tablename__), objet=objet)
    except ErreurDroit as exc:
        return exc.args[0] if exc.args else msg("recherche.refus.droit")
    try:
        verifier_cibles(session, set(cibles_de(objet)), acteur, [objet])
    except ErreurVerrou as exc:
        return exc.args[0] if exc.args else msg("recherche.refus.verrou")
    return None


def _ecrire_dict(objet, nom: str, cle: str, valeur: str) -> None:
    d = dict(getattr(objet, nom) or {})
    if valeur:
        d[cle] = valeur
    else:
        d.pop(cle, None)
    setattr(objet, nom, d)


def _appliquer(session: Session, r: Resultat, nouveau: str) -> Texte | None:
    """Écrit `nouveau` dans la propriété du résultat ; rend la raison d'un refus (rien n'est écrit), sinon `None`."""
    from tableau.db.depot_projets import modifier_appareil

    o, champ = r.objet, r.champ
    nom, _, cle = champ.partition(".")
    if cle:  # libelle.fr, proprietes.tension, textes.de, nom.fr
        _ecrire_dict(o, nom, cle, nouveau)
        return None
    if isinstance(o, Appareil) and champ == "identifiant":
        nouveau = nouveau.strip()
        if not nouveau:
            return msg("recherche.refus.vide")
        if any(a is not o and a.identifiant == nouveau and a.repere == o.repere.removesuffix(o.identifiant) + nouveau
               for a in o.projet.appareils):
            return msg("recherche.refus.repere_pris", repere=o.repere.removesuffix(o.identifiant) + nouveau)
        try:
            modifier_appareil(session, o, identifiant=nouveau)
        except ErreurDepot as exc:
            return exc.args[0] if exc.args else msg("recherche.refus.repere")
        return None
    if isinstance(o, Interruption) and not nouveau.strip():
        return msg("recherche.refus.vide")
    if (n := _longueur_max(o, champ)) is not None and len(nouveau) > n:
        return msg("recherche.refus.longueur", n=n)
    setattr(o, champ, nouveau or None)
    return None


def remplacer(session: Session, projet: Projet, terme: str, par: str, *, casse: bool = False, mot_entier: bool = False,
              categories: Iterable[str] | None = None, pages: Iterable[Page] | None = None,
              ids: Iterable[str] | None = None) -> Remplacement:
    """Remplace `terme` par `par` dans les résultats de la recherche (les `ids` choisis seulement, s'ils sont donnés ;
    un id qui n'est plus un résultat est ignoré), en une seule écriture : une opération annulable si la requête
    l'est. Les objets refusés (droit, verrou, révision, page de rapport, repère refusé…) restent tels quels."""
    m = motif(terme, casse, mot_entier)
    par = str(par if par is not None else "")
    choisis = None if ids is None else {str(i) for i in ids}
    trouves = rechercher(session, projet, terme, casse=casse, mot_entier=mot_entier, categories=categories, pages=pages,
                         limite=10 ** 9).resultats
    if choisis is not None:
        trouves = [r for r in trouves if r.id in choisis]
    acteur = session.info.get("acteur") or ""
    rapport = Remplacement()
    refus_objet: dict[uuid.UUID, Texte | str | None] = {}
    for r in trouves:
        if r.raison is not None:
            rapport.refuses.append((r, r.raison))
            continue
        if r.objet.id not in refus_objet:
            refus_objet[r.objet.id] = _refus_ecriture(session, r.objet, acteur)
        if (raison := refus_objet[r.objet.id]) is not None:
            rapport.refuses.append((r, raison))
            continue
        actuelle = _valeur_actuelle(r)
        nouveau = m.sub(lambda _x: par, actuelle)
        if nouveau == actuelle:
            continue
        if (raison := _appliquer(session, r, nouveau)) is not None:
            rapport.refuses.append((r, raison))
            continue
        rapport.remplaces.append((r, nouveau))
    session.flush()
    return rapport


def _valeur_actuelle(r: Resultat) -> str:
    """Valeur de la propriété au moment d'écrire (un remplacement précédent du même objet a pu la changer)."""
    nom, _, cle = r.champ.partition(".")
    if cle:
        return str((getattr(r.objet, nom) or {}).get(cle) or "")
    return str(getattr(r.objet, r.champ) or "")


def resultats_par_id(ids: Iterable[str]) -> list[str]:
    """Ids de résultats bien formés (`type:uuid:champ`) ; refus sinon."""
    propres = []
    for i in ids:
        morceaux = str(i).split(":", 2)
        try:
            uuid.UUID(morceaux[1])
        except (IndexError, ValueError):
            raise ErreurDepot(msg("refus.recherche.resultat", id=str(i))) from None
        propres.append(str(i))
    return propres


__all__ = ["CATEGORIES", "MAX_RESULTATS", "TRIS", "Recherche", "en_csv", "trier", "Remplacement", "Resultat", "motif", "rechercher", "remplacer",
           "resultats_par_id"]
