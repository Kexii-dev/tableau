"""Import d'un projet entier depuis son fichier d'échange XML (`tableau.exports.xml_projet`), comme l'import
de projet d'EPLAN : le projet est **recréé sous un autre code**, dans le même profil ou dans un autre.

- **Bibliothèque** : les articles sont cherchés par clé (`fabricant:référence`) dans le profil cible ; un
  article absent n'est pas posé et devient un **constat** (la fonction, le pont ou l'objet d'implantation
  reste, sans cet article), comme EPLAN signale les articles absents de sa base. Les définitions de
  fonction et les symboles sont indispensables (type d'une fonction, dessin d'un symbole placé) : un code
  absent du profil **refuse** l'import.
- **Cohérence** : identifiant du fichier en double ou inconnu, structure non déclarée, page en double, rail
  qui n'est pas un objet d'implantation de la page, langue absente du profil… **refusent** l'import, sans
  rien écrire. Le code du projet ne doit pas être pris dans le profil cible.
- **Standard** : le projet est créé sur la version active du standard du profil cible ; une autre version
  ou un autre profil que celui du fichier est signalé.
- **Révisions** (si le fichier en porte) : recréées figées, instantané, diff, visas, vérifié et validé et
  révisions de page compris ; les constats marqués traités (`messages`, avec leur portée) et les liens des
  macros insérées sont repris.
- Droits et verrous : ceux de toute écriture (créer un projet demande `projet.creer`), vérification en
  ligne au commit comprise. `ecrire=False` : simulation, tout est joué puis annulé.

Le contrôle de fond de l'import est l'aller-retour : exporter le projet recréé redonne le même fichier
(au code près), et son instantané (`tableau.db.instantane`) est celui de l'original.
"""

from __future__ import annotations

import json
import logging
import math
import uuid
import xml.etree.ElementTree as ET
from datetime import date, datetime
from typing import Any

from sqlalchemy import String, event, inspect, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from tableau.constats import Constat, Gravite, Texte, msg
from tableau.db.depot import ErreurDepot, profil_par_code, version_active
from tableau.db.depot_bibliotheque import article_par_cle
from tableau.db.depot_borniers import controler_pont
from tableau.db.depot_projets import lire_structure, projet_par_code
from tableau.db.projets import (
    ASPECTS,
    COLONNES_ASPECT,
    AffectationConducteur,
    Appareil,
    ArticleFonction,
    Fonction,
    PointConnexion,
    LiaisonBus,
    Pont,
    Projet,
    RepereStructure,
    Revision,
    RevisionPage,
    StatutRevision,
    structure_de,
    texte_structure,
)
from tableau.db.traduction import SANS_SAISIE


def _constat(gravite: str, regle: str, objet: str, texte: Texte) -> dict[str, Any]:
    """Constat du rapport d'import ou de fusion, en données comme ceux de l'API : `message` (texte source, français),
    `gabarit`, `parametres` et `texte`, le message dans la langue d'affichage (ligne de commande, requête)."""
    return Constat(Gravite(gravite), regle, texte, objet).en_donnees()


_journal = logging.getLogger(__name__)


class _Refus(Exception):
    pass


ENTIER_MIN, ENTIER_MAX = -(2**31), 2**31 - 1
"""Entiers admis à l'import : ceux d'une colonne `INTEGER` sous PostgreSQL (32 bits signés ; 64 bits sous SQLite).
Au-delà, le fichier est refusé au lieu d'un dépassement à l'écriture."""

ERREURS_DE_DONNEES = (SQLAlchemyError, ValueError, TypeError, KeyError, IndexError, AttributeError, ArithmeticError,
                      RecursionError)
"""Exceptions qu'un fichier incohérent peut encore faire lever malgré les contrôles de l'import (contrainte de la base,
JSON d'une forme inattendue, valeur trop longue pour sa colonne…) : dernier filet, elles refusent l'import
(`ErreurDepot`, rien d'écrit) au lieu d'une erreur 500 ; la cause reste chaînée et journalisée."""


def _court(v: Any, n: int = 40) -> str:
    """Valeur citée dans un refus, abrégée (un attribut du fichier peut faire des milliers de caractères)."""
    t = str(v)
    return t if len(t) <= n else t[:n] + "…"


def _longueurs(session: Session, _contexte: Any = None, _instances: Any = None) -> None:
    """Avant chaque écriture de l'import : une chaîne plus longue que sa colonne (`String(n)`) est refusée ici,
    comme sur tous les moteurs ; PostgreSQL la refuserait au flush, SQLite la garderait sans rien dire."""
    for objet in list(session.new) + list(session.dirty):
        mapper = inspect(objet).mapper
        for colonne in mapper.columns:
            n = getattr(colonne.type, "length", None)
            if not isinstance(colonne.type, String) or not n:
                continue
            v = getattr(objet, mapper.get_property_by_column(colonne).key, None)
            if isinstance(v, str) and len(v) > n:
                raise _Refus(msg("refus.xml.trop_long", quoi=f"{colonne.table.name}.{colonne.name}", valeur=_court(v),
                                 max=n))


def _refus_inattendu(exc: BaseException, cle: str) -> ErreurDepot:
    """Refus de l'import ou de la fusion pour une exception levée par les données hors des contrôles prévus."""
    _journal.warning("import XML refusé sur une exception inattendue", exc_info=exc)
    detail = str(getattr(exc, "orig", None) or exc).strip().splitlines()
    return ErreurDepot(msg(cle, exc=msg("refus.xml.donnees", nature=type(exc).__name__,
                                        detail=_court(detail[0] if detail else "", 200))))


def _parmi(v: str | None, admises, quoi: str) -> str:
    """Valeur d'une énumération (contrainte CHECK de la base) : hors liste, refus."""
    if v not in admises:
        raise _Refus(msg("refus.xml.valeur_admise", quoi=quoi, valeur=_court(v), liste=", ".join(admises)))
    return v


def _positif(v: float | None, quoi: str) -> float | None:
    """Dimension strictement positive (contrainte CHECK `> 0`) ; absente : None."""
    if v is not None and not v > 0:
        raise _Refus(msg("refus.xml.positif", quoi=quoi, valeur=v))
    return v


def _rotation(v: str | None, quoi: str) -> int:
    """Rotation d'un placement : 0, 90, 180 ou 270 (contrainte CHECK)."""
    r = _int(v, quoi)
    if r not in (0, 90, 180, 270):
        raise _Refus(msg("refus.xml.rotation", quoi=quoi, rotation=r))
    return r


def _segment(quoi: str, x1: float, y1: float, x2: float, y2: float) -> None:
    """Segment de longueur non nulle (contrainte CHECK `x1 <> x2 OR y1 <> y2`)."""
    if x1 == x2 and y1 == y2:
        raise _Refus(msg("refus.xml.longueur_nulle", quoi=quoi))


def _bool(v: str | None, defaut: bool | None = False) -> bool | None:
    if v is None:
        return defaut
    if v in ("true", "1", "oui"):
        return True
    if v in ("false", "0", "non"):
        return False
    raise _Refus(msg("refus.xml.booleen", valeur=v))


def _float(v: str | None, quoi: str = "", obligatoire: bool = False) -> float | None:
    if v is None:
        if obligatoire:
            raise _Refus(msg("refus.xml.valeur_manquante", quoi=quoi))
        return None
    try:
        f = float(v)
    except ValueError:
        f = math.nan
    if not math.isfinite(f):  # `nan`, `inf` : ni JSON valide, ni JSONB sous PostgreSQL
        raise _Refus(msg("refus.xml.nombre", quoi=quoi, valeur=v))
    return f


def _vue(v: str | None) -> str | None:
    """Vue d'une page d'implantation (absente : face)."""
    from tableau.db.schemas import VUES_IMPLANTATION

    if v in (None, "", "face"):
        return None
    if v not in VUES_IMPLANTATION:
        raise _Refus(msg("refus.xml.vue", valeur=v))
    return v


def _int(v: str | None, quoi: str = "", defaut: int | None = 0) -> int | None:
    if v is None:
        return defaut
    try:
        n = int(v)
    except ValueError:  # pas un entier, ou plus de 4300 chiffres
        raise _Refus(msg("refus.xml.entier", quoi=quoi, valeur=_court(v))) from None
    if not ENTIER_MIN <= n <= ENTIER_MAX:
        raise _Refus(msg("refus.xml.entier_limites", quoi=quoi, valeur=_court(v), min=ENTIER_MIN, max=ENTIER_MAX))
    return n


def _date(v: str | None, quoi: str):
    if v is None:
        return None
    try:
        return datetime.fromisoformat(v)
    except ValueError:
        raise _Refus(msg("refus.xml.date", quoi=quoi, valeur=v)) from None


def _affichage_renvois(x, nom: str) -> str | None:
    """Affichage des renvois croisés d'un symbole ou d'une boîte (« Querverweisanzeige ») ; absent : automatique."""
    from tableau.db.schemas import AFFICHAGES_RENVOIS

    v = x.get("affichage-renvois")
    if v in (None, "", "automatique"):
        return None
    if v not in AFFICHAGES_RENVOIS:
        raise _Refus(msg("refus.xml.renvois", balise=x.tag, nom=nom, valeur=v))
    return v


def _lien(x, nom: str) -> str | None:
    from tableau.db.depot_schemas import lire_lien

    try:
        return lire_lien(x.get("lien"))
    except ErreurDepot as exc:
        raise _Refus(msg("refus.xml.objet", nom=nom, exc=exc)) from None


def _alignement(x, nom: str) -> str | None:
    """Alignement d'un texte ou d'une note (`gauche`, `centre`, `droite` ; absent : à gauche)."""
    v = x.get("alignement")
    if v in (None, "", "gauche"):
        return None
    if v not in ("centre", "droite"):
        raise _Refus(msg("refus.xml.alignement", nom=nom, valeur=v))
    return v


def _jour(v: str | None, quoi: str):
    if not v:
        return None
    try:
        return date.fromisoformat(v)
    except ValueError:
        raise _Refus(msg("refus.xml.date", quoi=quoi, valeur=v)) from None


def _non_fini(texte: str) -> float:
    raise ValueError(f"nombre non fini : {texte}")


def _flottant_fini(texte: str) -> float:
    f = float(texte)
    if not math.isfinite(f):  # `1e999`
        raise ValueError(f"nombre non fini : {texte}")
    return f


def _json_fini(texte: str) -> Any:
    """JSON standard : `NaN`, `Infinity`, `-Infinity` (que `json.loads` admet) et `1e999` refusés, comme `_float`
    (ni JSON valide, ni JSONB sous PostgreSQL)."""
    return json.loads(texte, parse_constant=_non_fini, parse_float=_flottant_fini)


def _dict(e: ET.Element, conteneur: str, cle: str) -> dict[str, Any]:
    c = e.find(conteneur)
    if c is None:
        return {}
    d: dict[str, Any] = {}
    for x in c:
        k = x.get(cle)
        if k is None:
            raise _Refus(msg("refus.xml.attribut", balise=conteneur, attribut=cle))
        texte = x.text or ""
        if x.get("type") == "json":
            try:
                d[k] = _json_fini(texte)
            except (ValueError, RecursionError):
                raise _Refus(msg("refus.xml.json", balise=conteneur, cle=k)) from None
        else:
            d[k] = texte
    return d


def _json(e: ET.Element, tag: str, defaut: Any = None) -> Any:
    x = e.find(tag)
    if x is None:
        return defaut
    try:
        return _json_fini(x.text or "null")
    except (ValueError, RecursionError):
        raise _Refus(msg("refus.xml.json.2", balise=tag)) from None


def _filtre_integre(x: ET.Element, nom: str) -> str | None:
    """Filtre de structure d'un rapport intégré (`<objet type="rapport" filtre="+S01">`) ; refusé ailleurs."""
    from tableau.db.depot_projets import lire_structure

    filtre = (x.get("filtre") or "").strip() or None
    if filtre is None:
        return None
    if x.get("type") != "rapport" or len(filtre) > 200:
        raise _Refus(msg("refus.xml.rapport_integre", nom=nom))
    try:
        lire_structure(filtre)
    except ErreurDepot:
        raise _Refus(msg("refus.xml.rapport_integre", nom=nom)) from None
    return filtre


def _donnees_integre(x: ET.Element, nom: str) -> dict | None:
    """Contenu calculé d'un rapport intégré (`<donnees>` JSON) : gardé s'il a la forme attendue (le rendu le lit),
    sinon laissé vide (« à actualiser »), plutôt que de refuser tout le fichier ; refusé hors d'un rapport intégré."""
    d = _json(x, "donnees")
    if d is None:
        return None
    if x.get("type") != "rapport":
        raise _Refus(msg("refus.xml.rapport_integre", nom=nom))
    try:
        correct = (isinstance(d, dict) and isinstance(d["titre"], str) and float(d["hauteur_ligne"]) > 0
                   and float(d["taille_texte"]) > 0
                   and all(isinstance(e, list) and len(e) == 2 and all(isinstance(v, str) for v in e) for e in d["entete"])
                   and all(isinstance(c, dict) and isinstance(c["entete"], str) and float(c["largeur"]) >= 0
                           and c["alignement"] in ("gauche", "centre", "droite") for c in d["colonnes"])
                   and all(isinstance(l, list) and len(l) == len(d["colonnes"]) and all(isinstance(v, str) for v in l)
                           for l in d["lignes"])
                   and all(isinstance(x, list) and len(x) == 2 and isinstance(x[0], int) and isinstance(x[1], str)
                           for x in d.get("sections") or []))
    except (KeyError, TypeError, ValueError):
        correct = False
    return d if correct else None


def _poles_xml(e: ET.Element) -> dict[str, int | None]:
    """Pôles du jeu de barres pris par un appareil placé (`poles="L2-L3"`, `poles="L1+N"` ; absent : par défaut)."""
    from tableau.db.depot_barres import lire_poles, masque_poles

    try:
        choix = lire_poles(e.get("poles"))
    except ErreurDepot as err:
        raise _Refus(err.args[0]) from None
    return {"poles_masque": masque_poles(choix)} if choix else {}


def _degagements_xml(e: ET.Element) -> dict[str, float] | None:
    """Dégagements de montage propres à un appareil placé (`<degagements>` JSON : haut, bas, gauche, droite)."""
    from tableau.db.depot_implantation import lire_degagements

    v = _json(e, "degagements")
    if v is None:
        return None
    try:
        return lire_degagements(v)
    except ErreurDepot as err:
        raise _Refus(err.args[0]) from None


def _texte(e: ET.Element, tag: str) -> str | None:
    x = e.find(tag)
    return None if x is None else (x.text or "")


def _requis(e: ET.Element, nom: str) -> str:
    v = e.get(nom)
    if v is None:
        raise _Refus(msg("refus.xml.attribut", balise=e.tag, attribut=nom))
    return v


def _representation(e: ET.Element, nom: str) -> str | None:
    """Représentation propre d'une dérivation en T (`point` ou `t`) ; absente : le réglage du projet."""
    v = e.get("representation") or None
    if v is not None and (v not in ("point", "t") or e.get("type") != "t"):
        raise _Refus(msg("refus.xml.representation_t", nom=nom, valeur=v))
    return v


def _type_representation(e: ET.Element, page) -> str:
    """Type de représentation d'un symbole ou d'une boîte noire : `principale` par défaut, toujours `vue_ensemble`
    sur une page de vue d'ensemble (comme à la saisie)."""
    from tableau.db.schemas import TYPES_REPRESENTATION

    v = e.get("type-representation") or "principale"
    if v not in TYPES_REPRESENTATION:
        raise _Refus(msg("refus.xml.type_representation", balise=e.tag, valeur=v))
    return "vue_ensemble" if page.type == "vue_ensemble" else v


class _Import:
    def __init__(self, session: Session, profil, version) -> None:
        self.session = session
        self.profil = profil
        self.version = version
        self.objets: dict[str, Any] = {}  # identifiant du fichier → objet créé
        self.constats: list[dict[str, str]] = []
        self.articles: dict[str, Any] = {}
        self.definitions: dict[str, Any] = {}
        self.symboles: dict[str, Any] = {}
        self.structures: dict[tuple[str, str], RepereStructure] = {}
        self.comptes: dict[str, int] = {}
        self.fusion = False
        """Fusion dans un projet existant (`fusionner_xml`) : appareils de même repère repris, pages renumérotées."""
        self.appareils_existants: dict[tuple[tuple[tuple[str, str], ...], str], Appareil] = {}
        self.repris: dict[str, int] = {}
        """Fusion : éléments du fichier qui sont des objets du projet existant (appareils, fonctions, points…)."""
        self.sautes: set[str] = set()
        """Fusion : identifiants du fichier non repris (rapports et leurs pages, générés dans le projet cible)."""
        self.pages_existantes = "refuser"
        """Fusion, page du fichier dont le nom est déjà pris : `refuser` (rien d'écrit), `ajouter` (renumérotée) ou
        `ecraser` (la page du projet est remplacée)."""

    # bibliothèque -------------------------------------------------------------------------------

    def article(self, cle: str | None, ou: str):
        """Article du profil cible par clé ; absent : `None` et un constat (l'objet reste, sans article)."""
        if cle is None:
            return None
        if cle not in self.articles:
            self.articles[cle] = article_par_cle(self.session, self.profil, cle)
        if self.articles[cle] is None:
            self.constats.append(_constat("avertissement", "import.article_absent", ou,
                                          msg("import.article_absent", cle=cle, profil=self.profil.code)))
        return self.articles[cle]

    def definition(self, code: str | None):
        from tableau.db.bibliotheque import DefinitionFonction

        if code is None:
            return None
        if code not in self.definitions:
            self.definitions[code] = self.session.scalar(select(DefinitionFonction).where(
                DefinitionFonction.profil_id == self.profil.id, DefinitionFonction.code == code))
        if self.definitions[code] is None:
            raise _Refus(msg("refus.xml.definition", code=code, profil=self.profil.code))
        return self.definitions[code]

    def symbole(self, code: str):
        from tableau.db.bibliotheque import Symbole

        if code not in self.symboles:
            self.symboles[code] = self.session.scalar(select(Symbole).where(Symbole.profil_id == self.profil.id,
                                                                            Symbole.code == code))
        if self.symboles[code] is None:
            raise _Refus(msg("refus.xml.symbole", code=code, profil=self.profil.code))
        return self.symboles[code]

    # objets ---------------------------------------------------------------------------------------

    def reprendre(self, e: ET.Element, objet) -> Any:
        """Fusion : l'élément du fichier est un objet du projet existant (rien de créé)."""
        ident = e.get("id")
        if ident is not None:
            if ident in self.objets:
                raise _Refus(msg("refus.xml.identifiant_double", ident=ident))
            self.objets[ident] = objet
        self.repris[e.tag] = self.repris.get(e.tag, 0) + 1
        return objet

    def poser(self, e: ET.Element, objet) -> Any:
        ident = e.get("id")
        objet.id = uuid.uuid4()
        if ident is not None:
            if ident in self.objets:
                raise _Refus(msg("refus.xml.identifiant_double", ident=ident))
            self.objets[ident] = objet
        self.session.add(objet)
        self.comptes[e.tag] = self.comptes.get(e.tag, 0) + 1
        return objet

    def ref(self, ident: str | None, type_, quoi: str, obligatoire: bool = True):
        if ident is not None and ident in self.sautes and not obligatoire:
            return None
        if ident is None:
            if obligatoire:
                raise _Refus(msg("refus.xml.reference", quoi=quoi))
            return None
        o = self.objets.get(ident)
        if o is None or not isinstance(o, type_):
            raise _Refus(msg("refus.xml.reference.2", quoi=quoi, ident=ident))
        return o

    def structure(self, objet, texte: str | None, aspects=ASPECTS) -> None:
        valeurs = lire_structure(texte)
        for a, code in valeurs.items():
            if a not in aspects:
                raise _Refus(msg("refus.xml.aspect_admis", texte=texte, aspect=a))
            r = self.structures.get((a, code))
            if r is None:
                raise _Refus(msg("refus.xml.structure_non_declaree", structure=f"{a}{code}"))
            setattr(objet, COLONNES_ASPECT[a], r)


def _cle_appareil(structure: str | None, identifiant: str) -> tuple[tuple[tuple[str, str], ...], str]:
    """Repère complet d'un appareil (structure et identifiant), pour retrouver le même appareil à la fusion."""
    return tuple(sorted(lire_structure(structure).items())), identifiant


def _numero_suivant(noms: set[str], structure: str) -> str:
    """Numéro de page libre après le plus grand numéro entier de l'emplacement (sa structure)."""
    numeros = [int(n.rpartition("/")[2]) for n in noms if n.rpartition("/")[0] == structure and n.rpartition("/")[2].isdigit()]
    k = max(numeros, default=0) + 1
    while f"{structure}/{k}" in noms:
        k += 1
    return str(k)


def _gabarit(imp: _Import, texte: str | None, article_cle: str | None = None):
    if not texte:
        return None
    cle, _, ordre = texte.rpartition("#")
    a = imp.articles.get(cle) if cle in imp.articles else article_par_cle(imp.session, imp.profil, cle)
    if a is None:
        return None
    try:
        rang = int(ordre)
    except ValueError:
        raise _Refus(msg("refus.xml.gabarit", texte=texte)) from None
    return next((g for g in a.fonctions if g.ordre == rang), None)


def _appareils(imp: _Import, racine: ET.Element, projet: Projet) -> None:
    from tableau.db.projets import ASPECTS_APPAREIL

    affectations = []
    repris: set[Any] = set()  # fusion : fonctions du projet existant, dont le fichier ne change rien
    for ea in racine.findall("appareils/appareil"):
        existant = imp.appareils_existants.get(_cle_appareil(ea.get("structure"), _requis(ea, "identifiant"))) \
            if imp.fusion else None
        if existant is not None:  # même repère complet : le même appareil, comme EPLAN (le repère fait l'appareil)
            ap = imp.reprendre(ea, existant)
            if _dict(ea, "proprietes", "nom") != (ap.proprietes or {}) or _dict(ea, "libelle", "langue") != (ap.libelle or {}):
                imp.constats.append(_constat("info", "import.fusion_appareil", ap.repere,
                                             msg("import.fusion_appareil", repere=ap.repere)))
        else:
            ap = imp.poser(ea, Appareil(projet=projet, identifiant=_requis(ea, "identifiant"),
                                        repere_manuel=bool(_bool(ea.get("repere-manuel"))),
                                        libelle=_dict(ea, "libelle", "langue"), proprietes=_dict(ea, "proprietes", "nom"),
                                        notes=_texte(ea, "notes")))
            imp.structure(ap, ea.get("structure"), ASPECTS_APPAREIL)
        for ef in ea.findall("fonction"):
            ou = f"{ea.get('structure') or ''}{ap.identifiant}" + (f":{ef.get('designation')}" if ef.get("designation") else "")
            g0 = None if existant is None else next(
                (g for g in existant.fonctions if g.nom == ef.get("nom") and g.designation == ef.get("designation")), None)
            if g0 is not None:  # fonction déjà dans l'appareil : reprise, ses points par marquage
                imp.reprendre(ef, g0)
                repris.add(g0)
                for x in ef.findall("point"):
                    pt = next((q for q in g0.points if q.marquage == x.get("marquage")), None)
                    if pt is None:
                        raise _Refus(msg("refus.xml.point_absent", ou=ou, point=x.get("marquage")))
                    imp.reprendre(x, pt)
                continue
            f = imp.poser(ef, Fonction(appareil=ap, nom=_requis(ef, "nom"), designation=ef.get("designation"),
                                       definition=imp.definition(ef.get("definition")),
                                       est_principale=bool(_bool(ef.get("principale"))), ordre=_int(ef.get("ordre"), "ordre"),
                                       libelle=_dict(ef, "libelle", "langue"), proprietes=_dict(ef, "proprietes", "nom"),
                                       adresse=ef.get("adresse"), mnemonique=ef.get("mnemonique"), station=ef.get("station"),
                                       chassis=ef.get("chassis"), emplacement=ef.get("emplacement"), bus=ef.get("bus"),
                                       adresse_station=ef.get("adresse-station")))
            for x in ef.findall("article"):
                art = imp.article(_requis(x, "cle"), ou)
                if art is not None:
                    imp.poser(x, ArticleFonction(fonction=f, article=art, quantite=_float(x.get("quantite"), "quantite") or 1,
                                                 ordre=_int(x.get("ordre"), "ordre")))
            g = _gabarit(imp, ef.get("gabarit"))
            f.gabarit = g
            for x in ef.findall("point"):
                gp = None
                if g is not None and x.get("gabarit") is not None:
                    rang = _int(x.get("gabarit"), "gabarit")
                    gp = next((p for p in g.points if p.ordre == rang), None)
                imp.poser(x, PointConnexion(fonction=f, marquage=_requis(x, "marquage"), point_logique=x.get("point-logique"),
                                            nature=_requis(x, "nature"), ordre=_int(x.get("ordre"), "ordre"),
                                            gabarit_point=gp))
            for x in ef.findall("affectation"):
                affectations.append((f, x))
    for ea in racine.findall("appareils/appareil"):
        ap = imp.objets[ea.get("id")]
        if ea.get("cable") and ap.cable is None:  # fiche d'un câble confectionné
            ap.cable, ap.fiche_cable = imp.ref(ea.get("cable"), Appareil, "<appareil> cable"), ea.get("fiche-cable")
        if ea.get("fiche-appariee") and ap.fiche_appariee is None:  # fiche mâle appariée à une fiche femelle d'un autre repère
            ap.fiche_appariee = imp.ref(ea.get("fiche-appariee"), Appareil, "<appareil> fiche-appariee")
        if ea.get("imbrique-dans") and ap.imbrique_dans is None:  # appareil imbriqué dans la boîte noire d'un autre (-U1-H1)
            ap.imbrique_dans = imp.ref(ea.get("imbrique-dans"), Appareil, "<appareil> imbrique-dans")
        ponts_du_projet = list(ap.ponts) if imp.fusion else []  # fusion : ponts déjà écrits
        for x in ea.findall("pont"):
            a = imp.ref(x.get("a"), Fonction, "<pont> a")
            b = imp.ref(x.get("b"), Fonction, "<pont> b")
            if a.appareil is not ap or b.appareil is not ap:
                raise _Refus(msg("refus.xml.pont", a=x.get("a"), b=x.get("b")))
            if imp.fusion and any({p.borne_a_id, p.borne_b_id} == {a.id, b.id} for p in ponts_du_projet):
                continue  # fusion : ce pont est déjà dans le projet
            type_, quantite = x.get("type") or "enfichable", _float(x.get("quantite"), "quantite") or 1
            try:  # les règles de la saisie (`ajouter_pont`)
                controler_pont(a, b, type_, quantite)
            except ErreurDepot as exc:
                raise _Refus(msg("refus.xml.pont_regle", a=x.get("a"), b=x.get("b"), exc=exc)) from None
            imp.poser(x, Pont(bornier=ap, borne_a=a, borne_b=b, type=type_,
                              article=imp.article(x.get("article"), f"pont {x.get('a')}"),
                              quantite=quantite, proprietes=_dict(x, "proprietes", "nom")))
        for x in ea.findall("liaison-bus"):  # liaison de bus entre deux ports (topologie de bus)
            a = imp.ref(x.get("a"), Fonction, "<liaison-bus> a")
            b = imp.ref(x.get("b"), Fonction, "<liaison-bus> b")
            if a.appareil is not ap:
                raise _Refus(msg("refus.xml.liaison_bus", a=x.get("a"), b=x.get("b")))
            if imp.fusion and any(lb.port_b is b for lb in a.liaisons_bus_a):
                continue  # fusion : cette liaison de bus est déjà dans le projet
            imp.poser(x, LiaisonBus(projet=projet, port_a=a, port_b=b,
                                    cable=imp.ref(x.get("cable"), Appareil, "<liaison-bus> cable", obligatoire=False),
                                    proprietes=_dict(x, "proprietes", "nom")))
    for f, x in affectations:
        if f in repris:
            continue
        de = imp.ref(x.get("de"), PointConnexion, f"<{x.tag}> de", obligatoire=False)
        vers = imp.ref(x.get("vers"), PointConnexion, f"<{x.tag}> vers", obligatoire=False)
        # Une affectation orpheline (sa connexion avait disparu) le reste : ses bouts n'existent pas.
        imp.poser(x, AffectationConducteur(conducteur=f, point_a_id=de.id if de else uuid.uuid4(),
                                           point_b_id=vers.id if vers else uuid.uuid4(), texte=x.get("texte") or "",
                                           automatique=bool(_bool(x.get("automatique")))))


def _pages(imp: _Import, racine: ET.Element, projet: Projet) -> None:
    from tableau.db.depot_schemas import nom_page
    from tableau.db.schemas import (
        COTES,
        FLECHES,
        TYPES_ACCESSOIRE_IMPLANTATION,
        TYPES_BORD_MACRO,
        TYPES_LIAISON,
        TYPES_OBJET_IMPLANTATION,
        USAGES_BORD_MACRO,
        TYPES_PAGE,
        AccessoireImplantation,
        Blindage,
        BoiteNoire,
        BordMacro,
        DefinitionCable,
        DefinitionLiaison,
        DefinitionPotentiel,
        Interruption,
        LigneLiaison,
        ObjetGraphique,
        ObjetImplantation,
        Page,
        PlacementImplantation,
        PlacementSymbole,
        PointAppareil,
        PointCoupure,
        Rapport,
        SymboleLiaison,
    )

    from tableau.db.depot_rapports import RACINE_MODELES, lire_decoupage, lire_modeles
    from tableau.db.schemas import ModeleRapport

    # modèles de rapports : ceux du fichier, sauf (fusion) ceux dont le nom est déjà pris dans le projet cible
    modeles_poses = {m.nom: m for m in imp.session.scalars(
        select(ModeleRapport).where(ModeleRapport.projet_id == projet.id))} if imp.fusion else {}
    em = racine.find(RACINE_MODELES)
    for k, lu in enumerate(lire_modeles(em) if em is not None else [], len(modeles_poses) + 1):
        if lu["nom"] not in modeles_poses:
            modeles_poses[lu["nom"]] = imp.poser(em, ModeleRapport(projet=projet, ordre=k, **lu))
    for x in racine.findall("rapports/rapport"):
        if imp.fusion:  # fusion : les rapports se génèrent dans le projet cible (« Actualiser »), pas recopiés
            imp.sautes.add(x.get("id"))
            continue
        imp.poser(x, Rapport(projet=projet, formulaire=_requis(x, "formulaire"), filtre=x.get("filtre"),
                             structure=x.get("structure"), numero=_requis(x, "numero"), ordre=_int(x.get("ordre"), "ordre"),
                             decoupage=lire_decoupage(x.get("decoupage")), modele=modeles_poses.get(x.get("modele")),
                             fige=x.get("fige") == "true", genere_le=_date(x.get("genere-le"), "genere-le")))
    existantes = list(imp.session.scalars(select(Page).where(Page.projet_id == projet.id))) if imp.fusion else []
    # Réseau de topologie déjà dans le projet (fusion) : désignations, structures et appareils pris.
    topologie: dict[str, set] = {"designations": set(), "structures": set(), "appareils": set()}
    for page in existantes:
        for ot in page.objets_topologie:
            topologie["designations"].add(ot.designation)
            topologie["structures"].add(ot.structure_id)
            topologie["appareils"].add(ot.appareil_id)
    noms: set[str] = {nom_page(x) for x in existantes}
    par_nom = {nom_page(x): x for x in existantes}  # fusion qui écrase : pages du projet que le fichier remplace
    ordre0 = max((x.ordre or 0 for x in existantes), default=0) + 1 if imp.fusion else 0
    for ep in racine.findall("pages/page"):
        type_ = ep.get("type") or "multipolaire"
        if type_ not in TYPES_PAGE:
            raise _Refus(msg("refus.xml.type_page", numero=ep.get("numero"), type_=type_))
        if imp.fusion and (type_ == "rapport" or ep.get("rapport") in imp.sautes):
            imp.sautes.add(ep.get("id"))
            imp.repris["page de rapport non reprise"] = imp.repris.get("page de rapport non reprise", 0) + 1
            continue
        p = imp.poser(ep, Page(projet=projet, numero=_requis(ep, "numero"), type=type_, cartouche=_requis(ep, "cartouche"),
                               ordre=_int(ep.get("ordre"), "ordre"), formulaire=ep.get("formulaire"),
                               echelle=_float(ep.get("echelle"), "echelle"), cotes=_bool(ep.get("cotes"), None),
                               vue=_vue(ep.get("vue")),
                               nom=_dict(ep, "nom", "langue"), proprietes=_dict(ep, "proprietes", "nom"),
                               contenu=_json(ep, "contenu"),
                               rapport=imp.ref(ep.get("rapport"), Rapport, "<page> rapport", obligatoire=False),
                               verifie_par=ep.get("verifie-par"), verifie_le=_jour(ep.get("verifie-le"), "page"),
                               valide_par=ep.get("valide-par"), valide_le=_jour(ep.get("valide-le"), "page")))
        imp.structure(p, ep.get("structure"))
        nom = nom_page(p)
        if imp.fusion:
            p.ordre = ordre0 + (p.ordre or 0)
        if nom in noms and imp.fusion and imp.pages_existantes == "ajouter":
            # Comme l'insertion d'une macro de page d'EPLAN sans écraser : après le plus grand numéro de l'emplacement.
            avant = nom
            p.numero = _numero_suivant(noms, texte_structure(p))
            nom = nom_page(p)
            imp.constats.append(_constat("info", "import.page_renumerotee", nom,
                                         msg("import.page_renumerotee", avant=avant, nom=nom)))
        if nom in noms and imp.fusion and imp.pages_existantes == "ecraser" and nom in par_nom:
            # Comme EPLAN quand les pages copiées ou insérées portent le nom d'une page du projet : elle est écrasée
            # (son contenu supprimé, ses fonctions restent non placées) ; la page du fichier prend sa place.
            from tableau.db.depot_schemas import supprimer_page

            ancienne = par_nom.pop(nom)
            numero, p.numero = p.numero, f"~{uuid.uuid4().hex[:12]}"  # le temps de supprimer l'ancienne (nom unique, 20 car.)
            p.ordre = ancienne.ordre
            try:
                n = supprimer_page(imp.session, ancienne)
            except ErreurDepot as exc:
                raise _Refus(str(exc)) from None
            p.numero = numero
            noms.discard(nom)
            imp.constats.append(_constat("avertissement", "import.page_ecrasee", nom,
                                         msg("import.page_ecrasee", nom=nom, n=n)))
        if nom in noms:
            raise _Refus(msg("refus.xml.page_double.fusion" if imp.fusion else "refus.xml.page_double", nom=nom))
        noms.add(nom)

        def f(x, quoi):
            return imp.ref(x.get("fonction"), Fonction, f"<{x.tag}> fonction")

        def n(x, k, quoi=""):
            return _float(x.get(k), f"{x.tag} {k}", obligatoire=True)

        def o(x, k):
            return _float(x.get(k), f"{x.tag} {k}")

        def d(x, k, obligatoire=True):  # dimension (largeur, hauteur, épaisseur…) : positive
            return _positif(n(x, k) if obligatoire else o(x, k), f"{x.tag} {k}")

        def seg(x):  # segment x1, y1 → x2, y2 de longueur non nulle
            v = n(x, "x1"), n(x, "y1"), n(x, "x2"), n(x, "y2")
            _segment(f"<{x.tag}> sur {nom}", *v)
            return dict(zip(("x1", "y1", "x2", "y2"), v))

        for x in ep:
            t = x.tag
            if t == "symbole":
                imp.poser(x, PlacementSymbole(page=p, fonction=f(x, "symbole"), symbole=imp.symbole(_requis(x, "symbole")),
                                              x=n(x, "x"), y=n(x, "y"), rotation=_rotation(x.get("rotation"), "symbole rotation"),
                                              miroir=bool(_bool(x.get("miroir"))), principal=bool(_bool(x.get("principal"), True)),
                                              conducteurs=_positif(_int(x.get("conducteurs"), "conducteurs", None), "conducteurs"),
                                              type_representation=_type_representation(x, p),
                                              affichage_renvois=_affichage_renvois(x, nom),
                                              textes=_dict(x, "textes", "nom")))
            elif t == "boite-noire":
                b = imp.poser(x, BoiteNoire(page=p, fonction=f(x, "boîte noire"), x=n(x, "x"), y=n(x, "y"),
                                            largeur=d(x, "largeur"), hauteur=d(x, "hauteur"),
                                            principal=bool(_bool(x.get("principal"), True)),
                                            type_representation=_type_representation(x, p),
                                            affichage_renvois=_affichage_renvois(x, nom)))
                for pa in x.findall("point-appareil"):
                    imp.poser(pa, PointAppareil(boite=b, point=imp.ref(pa.get("point"), PointConnexion, f"<{pa.tag}> point"),
                                                cote=_parmi(_requis(pa, "cote"), COTES, f"<{pa.tag}> cote"),
                                                position=n(pa, "position"),
                                                ordre=_int(pa.get("ordre"), "ordre")))
            elif t == "liaison":
                if x.get("type") not in TYPES_LIAISON:
                    raise _Refus(msg("refus.xml.type_liaison", nom=nom, type_=x.get("type")))
                imp.poser(x, SymboleLiaison(page=p, type=_requis(x, "type"), x=n(x, "x"), y=n(x, "y"),
                                            rotation=_rotation(x.get("rotation"), "liaison rotation"), cibles=x.get("cibles") or None,
                                            representation=_representation(x, nom)))
            elif t == "ligne-liaison":
                sommets = [[n(s, "x"), n(s, "y")] for s in x.findall("sommet")]
                imp.poser(x, LigneLiaison(page=p, **seg(x), points=sommets or None))
            elif t == "interruption":
                imp.poser(x, Interruption(page=p, cle=_requis(x, "cle"), x=n(x, "x"), y=n(x, "y"),
                                          direction=x.get("direction") or "gauche",
                                          source_etoile=bool(_bool(x.get("source-etoile"))),
                                          tous_renvois=bool(_bool(x.get("tous-renvois")))))
            elif t == "definition-potentiel":
                imp.poser(x, DefinitionPotentiel(page=p, x=n(x, "x"), y=n(x, "y"), nom=x.get("nom"), nature=x.get("nature"),
                                                 role=x.get("role"), tension=x.get("tension"), couleur=x.get("couleur"),
                                                 section=o(x, "section")))
            elif t == "coupure":
                imp.poser(x, PointCoupure(page=p, x=n(x, "x"), y=n(x, "y")))
            elif t == "definition-liaison":
                imp.poser(x, DefinitionLiaison(page=p, x=n(x, "x"), y=n(x, "y"), numero=x.get("numero"), couleur=x.get("couleur"),
                                               section=o(x, "section"), type_conducteur=x.get("type-conducteur"),
                                               paire=x.get("paire"), automatique=bool(_bool(x.get("automatique"))),
                                               externe=bool(_bool(x.get("externe"))),
                                               section_alternative=x.get("section-alternative"),
                                               inverse=bool(_bool(x.get("inverse"))),
                                               garder_fil=bool(_bool(x.get("garder-fil")))))
            elif t == "definition-cable":
                imp.poser(x, DefinitionCable(page=p, fonction=f(x, "définition de câble"), **seg(x)))
            elif t == "blindage":
                imp.poser(x, Blindage(page=p, fonction=f(x, "blindage"), **seg(x), raccord=x.get("raccord"),
                                      direction=x.get("direction") or "bas"))
            elif t == "objet":
                sommets = [[n(s, "x"), n(s, "y")] for s in x.findall("sommet")]
                ilots = [[[n(s, "x"), n(s, "y")] for s in i.findall("sommet")] for i in x.findall("ilot")]
                if any(len(c) < 3 for c in ilots):
                    raise _Refus(msg("refus.schemas.ilots_sommets", n=min(len(c) for c in ilots)))
                imp.poser(x, ObjetGraphique(page=p, type=_requis(x, "type"), x=n(x, "x"), y=n(x, "y"), largeur=o(x, "largeur"),
                                            hauteur=o(x, "hauteur"), x2=o(x, "x2"), y2=o(x, "y2"), points=sommets or None,
                                            epaisseur=d(x, "epaisseur", False), style=x.get("style"), ferme=bool(_bool(x.get("ferme"))),
                                            contenu=_texte(x, "contenu"), textes=_dict(x, "textes", "langue") or None,
                                            lien=_lien(x, nom), taille_texte=d(x, "taille-texte", False), angle=o(x, "angle"),
                                            rempli=bool(_bool(x.get("rempli"))),
                                            alignement=_alignement(x, nom), ilots=ilots or None,
                                            fleches=x.get("fleches") if x.get("fleches") in FLECHES else None,
                                            filtre=_filtre_integre(x, nom), donnees=_donnees_integre(x, nom),
                                            boite=imp.ref(x.get("boite"), BoiteNoire, "<objet> boite", obligatoire=False)))
            elif t == "bord-macro":
                if (x.get("type") or "fenetre") not in TYPES_BORD_MACRO:
                    raise _Refus(msg("refus.xml.type_bord", nom=nom, type_=x.get("type")))
                if (x.get("usage") or "definissant") not in USAGES_BORD_MACRO:
                    raise _Refus(msg("refus.xml.usage_bord", nom=nom, usage=x.get("usage")))
                imp.poser(x, BordMacro(page=p, nom=_requis(x, "nom"), variante=x.get("variante") or "A", type=x.get("type") or "fenetre",
                                       description=_dict(x, "description", "langue"), x=n(x, "x"), y=n(x, "y"),
                                       largeur=d(x, "largeur"), hauteur=d(x, "hauteur"), insertion_x=n(x, "insertion-x"),
                                       insertion_y=n(x, "insertion-y"), usage=x.get("usage") or "definissant",
                                       attribution_manuelle=bool(_bool(x.get("attribution-manuelle"))),
                                       objets=_json(x, "objets", [])))  # liens remis une fois tout posé (`_reste`)
            elif t == "objet-implantation":
                imp.poser(x, ObjetImplantation(page=p, type=_parmi(_requis(x, "type"), TYPES_OBJET_IMPLANTATION, f"<{x.tag}> type"),
                                               designation=_requis(x, "designation"),
                                               x=n(x, "x"), y=n(x, "y"), largeur=d(x, "largeur"), hauteur=d(x, "hauteur"),
                                               article=imp.article(x.get("article"), f"{nom} {x.get('designation')}"),
                                               proprietes=_dict(x, "proprietes", "nom")))
            elif t == "placement-implantation":
                rail = imp.ref(x.get("rail"), ObjetImplantation, f"<{x.tag}> rail", obligatoire=False)
                if rail is not None and rail.page is not p:
                    raise _Refus(msg("refus.xml.rail_appareil", nom=nom, rail=x.get("rail")))
                imp.poser(x, PlacementImplantation(page=p, fonction=f(x, "appareil placé"), x=n(x, "x"), y=n(x, "y"),
                                                   largeur=d(x, "largeur"), hauteur=d(x, "hauteur"),
                                                   rotation=_rotation(x.get("rotation"), f"<{x.tag}> rotation"), rail=rail,
                                                   rang_article=_int(x.get("rang-article"), "rang-article"),
                                                   adaptateur=imp.article(x.get("adaptateur"), f"{nom} adaptateur"),
                                                   **_poles_xml(x), degagements=_degagements_xml(x)))
            elif t == "accessoire-implantation":
                rail = imp.ref(x.get("rail"), ObjetImplantation, f"<{x.tag}> rail")
                if rail.page is not p:
                    raise _Refus(msg("refus.xml.rail_accessoire", nom=nom, rail=x.get("rail")))
                imp.poser(x, AccessoireImplantation(page=p, type=_parmi(_requis(x, "type"), TYPES_ACCESSOIRE_IMPLANTATION,
                                                                        f"<{x.tag}> type"),
                                                    designation=_requis(x, "designation"),
                                                    x=n(x, "x"), y=n(x, "y"), largeur=d(x, "largeur"),
                                                    hauteur=d(x, "hauteur"), rail=rail,
                                                    article=imp.article(x.get("article"), f"{nom} {x.get('designation')}"),
                                                    source_objet=imp.ref(x.get("source-objet"), ObjetImplantation, f"<{x.tag}> source-objet",
                                                                         obligatoire=False),
                                                    source_fonction=imp.ref(x.get("source-fonction"), Fonction, f"<{x.tag}> source-fonction",
                                                                            obligatoire=False),
                                                    proprietes=_dict(x, "proprietes", "nom")))
            elif t == "objet-topologie":
                _objet_topologie(imp, x, p, nom, topologie)
            elif t not in ("nom", "proprietes", "contenu"):
                raise _Refus(msg("refus.xml.element", nom=nom, balise=t))


def _objet_topologie(imp: _Import, x: ET.Element, page, nom: str, pris: dict[str, set]) -> None:
    """Objet du réseau de topologie d'une page (point de routage, cible, chemin). Fusion : une désignation déjà prise
    est renumérotée, une structure qui a déjà son point de routage de structure donne un point simple, un appareil
    qui a déjà sa cible n'en reçoit pas une seconde (les chemins qui la visaient gardent un bout libre)."""
    from tableau.db.depot_topologie import PREFIXES
    from tableau.db.schemas import TYPES_OBJET_TOPOLOGIE, ObjetTopologie

    type_ = _parmi(_requis(x, "type"), TYPES_OBJET_TOPOLOGIE, f"<{x.tag}> type")
    designation = x.get("designation") or ""
    if type_ != "cible":
        if not designation:
            raise _Refus(msg("refus.xml.attribut", balise=x.tag, attribut="designation"))
        if designation in pris["designations"]:
            if not imp.fusion:
                raise _Refus(msg("refus.xml.topologie_double", nom=nom, designation=designation))
            k = 1
            while f"{PREFIXES[type_]}{k}" in pris["designations"]:
                k += 1
            designation = f"{PREFIXES[type_]}{k}"
        pris["designations"].add(designation)
    structure = None
    if x.get("structure") and type_ == "point":
        valeurs = lire_structure(x.get("structure"))
        if len(valeurs) != 1:
            raise _Refus(msg("refus.xml.aspect_admis", texte=x.get("structure"), aspect=""))
        (aspect, code), = valeurs.items()
        structure = imp.structures.get((aspect, code))
        if structure is None:
            raise _Refus(msg("refus.xml.structure_non_declaree", structure=f"{aspect}{code}"))
        if structure.id in pris["structures"]:
            if not imp.fusion:
                raise _Refus(msg("refus.xml.topologie_double", nom=nom, designation=structure.texte))
            structure = None
        else:
            pris["structures"].add(structure.id)
    appareil = None
    if type_ == "cible":
        appareil = imp.ref(x.get("appareil"), Appareil, f"<{x.tag}> appareil")
        if appareil.id in pris["appareils"]:
            if not imp.fusion:
                raise _Refus(msg("refus.xml.topologie_double", nom=nom, designation=appareil.identifiant))
            imp.sautes.add(x.get("id"))
            return
        pris["appareils"].add(appareil.id)
    sommets = [[_float(s.get("x"), "sommet x", obligatoire=True), _float(s.get("y"), "sommet y", obligatoire=True)]
               for s in x.findall("sommet")]
    if type_ == "chemin" and len(sommets) < 2:
        raise _Refus(msg("refus.topologie.points"))
    longueur = _float(x.get("longueur"), f"{x.tag} longueur")
    if longueur is not None and longueur < 0:
        raise _Refus(msg("refus.topologie.longueur", valeur=x.get("longueur")))
    bouts = {}
    for k in ("depart", "arrivee"):
        o = imp.ref(x.get(k), ObjetTopologie, f"<{x.tag}> {k}", obligatoire=False) if type_ == "chemin" else None
        if o is not None and (o.page is not page or o.type == "chemin"):
            raise _Refus(msg("refus.xml.reference.2", quoi=f"<{x.tag}> {k}", ident=x.get(k)))
        bouts[k] = o
    proprietes = _dict(x, "proprietes", "nom")
    imp.poser(x, ObjetTopologie(page=page, type=type_, designation=designation,
                                x=_float(x.get("x"), f"{x.tag} x", obligatoire=True),
                                y=_float(x.get("y"), f"{x.tag} y", obligatoire=True),
                                points=sommets if type_ == "chemin" else None, depart=bouts["depart"], arrivee=bouts["arrivee"],
                                structure=structure, appareil=appareil, longueur=longueur, proprietes=proprietes))


def _remettre(imp: _Import, v: Any) -> Any:
    """Liens d'une insertion : `ref:<identifiant>` → UUID de l'objet recréé."""
    if isinstance(v, list):
        return [_remettre(imp, x) for x in v]
    if isinstance(v, dict):
        return {k: _remettre(imp, x) for k, x in v.items()}
    if isinstance(v, str) and v.startswith("ref:") and v[4:] in imp.objets:
        return str(imp.objets[v[4:]].id)
    return v


def _reste(imp: _Import, racine: ET.Element, projet: Projet) -> None:
    from tableau.bibliotheque.schema import TYPES_MACRO
    from tableau.db.depot_macros import ADRESSES
    from tableau.db.messages import MessageTraite
    from tableau.db.schemas import InsertionMacro, Page

    for x in racine.findall("insertions/insertion"):
        rotation = _int(x.get("rotation"), "rotation")
        if rotation not in (0, 90, 180, 270):
            raise _Refus(msg("refus.xml.rotation_insertion", code=x.get("code"), rotation=rotation))
        imp.poser(x, InsertionMacro(projet=projet, page=imp.ref(x.get("page"), Page, f"<{x.tag}> page", obligatoire=False),
                                    rotation=rotation, miroir=bool(_bool(x.get("miroir"))),
                                    liee_a=imp.ref(x.get("liee"), InsertionMacro, f"<{x.tag}> liee", obligatoire=False),
                                    code=_requis(x, "code"), type=_parmi(_requis(x, "type"), TYPES_MACRO, f"<{x.tag}> type"),
                                    variante=_requis(x, "variante"), jeu=x.get("jeu"), structure=x.get("structure"),
                                    adresses=_parmi(x.get("adresses") or "reprendre", ADRESSES, f"<{x.tag}> adresses"),
                                    x=_float(x.get("x"), "x") or 0, y=_float(x.get("y"), "y") or 0, numero=x.get("numero"),
                                    version=_int(x.get("version"), "version", 1), empreinte=_requis(x, "empreinte"),
                                    inseree_le=_date(x.get("inseree-le"), "inseree-le") or datetime.now(),
                                    valeurs=_json(x, "valeurs", {}), appareils=_remettre(imp, _json(x, "appareils", [])),
                                    objets=_remettre(imp, _json(x, "objets", [])), pages=_remettre(imp, _json(x, "pages", []))))
    from tableau.db.schemas import BordMacro

    for b in [o for o in imp.objets.values() if isinstance(o, BordMacro) and o.objets]:
        b.objets = _remettre(imp, b.objets)
    for x in racine.findall("messages/message"):
        if imp.fusion and any((m.regle, m.objet, m.message, m.schema) == (x.get("regle"), x.get("objet") or "",
                                                                         _texte(x, "texte") or "", x.get("schema") or "")
                              for m in imp.session.scalars(select(MessageTraite).where(MessageTraite.projet_id == projet.id))):
            continue  # fusion : déjà traité dans le projet
        imp.poser(x, MessageTraite(projet=projet, regle=_requis(x, "regle"), objet=x.get("objet") or "",
                                   gravite=_requis(x, "gravite"), message=_texte(x, "texte") or "",
                                   commentaire=_texte(x, "commentaire"), schema=x.get("schema") or ""))
    from tableau.db.schemas import TraceRoutage

    deja = [(y.cle, y.lieu_id) for y in imp.session.scalars(select(TraceRoutage).where(TraceRoutage.projet_id == projet.id))] \
        if imp.fusion else []
    for x in racine.findall("traces-routage/trace"):  # tracés imposés (Pro Panel, suite)
        t = TraceRoutage(cle=_requis(x, "cle"), passages=[str(v) for v in _json(x, "passages", []) or []],
                         fige=bool(_bool(x.get("fige"), False)))
        imp.structure(t, x.get("lieu"), aspects=("+",))
        if (t.cle, t.lieu.id if t.lieu is not None else None) in deja:
            continue  # fusion : le tracé imposé du projet cible reste
        if t.fige or _bool(x.get("dessine"), False):  # tracé figé, ou dessiné (points de passage)
            t.points, t.porteurs = _json(x, "points", []), _json(x, "porteurs", [])
        t.projet = projet
        imp.session.add(t)
    from tableau.db.schemas import BarrePhase

    barres = list(imp.session.scalars(select(BarrePhase).where(BarrePhase.projet_id == projet.id))) if imp.fusion else []
    designations = {b.designation for b in barres}
    pris = {str(i) for b in barres for i in b.points or []}
    for x in racine.findall("barres-phase/barre-phase"):  # liaisons par barre de phase
        designation = _requis(x, "designation")
        points = [str(imp.ref(y.get("ref"), PointConnexion, "<point> ref").id) for y in x.findall("point")]
        points = [i for i in dict.fromkeys(points) if i not in pris]  # fusion : un point ne tient qu'à une barre
        if not points:
            continue
        n = 1
        while designation in designations:  # fusion : désignation déjà prise, renumérotée
            designation, n = f"BP{n}", n + 1
        designations.add(designation)
        pris.update(points)
        quantite = _float(x.get("quantite"), "<barre-phase> quantite")
        imp.poser(x, BarrePhase(projet=projet, designation=designation[:60], points=points,
                                article=imp.article(x.get("article"), f"barre de phase {designation}"),
                                quantite=quantite if quantite and quantite > 0 else 1, proprietes=_dict(x, "proprietes", "nom")))
    from tableau.db.schemas import Fourniture

    from tableau.db.depot_fournitures import lire_remarque, lire_structure_fourniture

    deja_fournis = {(y.article_id, y.structure) for y in imp.session.scalars(
        select(Fourniture).where(Fourniture.projet_id == projet.id))} if imp.fusion else set()
    for x in racine.findall("fournitures/fourniture"):  # articles du projet sans appareil
        art = imp.article(_requis(x, "article"), "fourniture")
        structure = lire_structure_fourniture(None, x.get("structure"))  # mal formée : refus ; repères : ceux du fichier
        if art is None or (art.id, structure) in deja_fournis:
            continue  # article absent du profil cible : signalé, non posé ; fusion ou doublon : la première reste
        deja_fournis.add((art.id, structure))
        quantite = _float(x.get("quantite"), "<fourniture> quantite")
        imp.poser(x, Fourniture(projet=projet, article=art, quantite=quantite if quantite and quantite > 0 else 1,
                                structure=structure, remarque=lire_remarque(x.get("remarque"))))
    from tableau.db.schemas import RoutageLieu

    lieux = {y.lieu_id for y in imp.session.scalars(select(RoutageLieu).where(RoutageLieu.projet_id == projet.id))} \
        if imp.fusion else set()
    for x in racine.findall("routages/routage"):  # réglages du routage d'un lieu : le routage est à relancer
        parametres = _json(x, "parametres", {})
        if not isinstance(parametres, dict):
            raise _Refus(msg("refus.xml.json.2", balise="parametres"))
        r = RoutageLieu(empreinte="", parametres=parametres, fils=[], remplissage=[], cables=[])
        imp.structure(r, x.get("lieu"), aspects=("+",))
        if (r.lieu.id if r.lieu is not None else None) in lieux:
            continue  # fusion : le routage du projet cible reste
        r.projet = projet
        imp.session.add(r)
    numeros = set()
    if imp.fusion and racine.findall("revisions/revision"):  # l'historique du projet cible reste le sien
        imp.constats.append(_constat("info", "import.fusion_revisions", "", msg("import.fusion_revisions")))
        return
    for x in racine.findall("revisions/revision"):
        numero = _int(x.get("numero"), "<revision> numero", None)
        if numero is None or numero in numeros:
            raise _Refus(msg("refus.xml.revision_numero", indice=x.get("indice")))
        numeros.add(numero)
        d = x.get("date")
        try:
            jour = date.fromisoformat(d) if d else None
        except ValueError:
            raise _Refus(msg("refus.xml.revision_date", indice=x.get("indice"), valeur=d)) from None
        if jour is None:
            raise _Refus(msg("refus.xml.revision_date.2", indice=x.get("indice")))
        r = imp.poser(x, Revision(projet=projet, numero=numero, indice=x.get("indice"), base_indice=x.get("base-indice"),
                                  evenement=_requis(x, "evenement"), date_revision=jour, description=_texte(x, "description") or "",
                                  statut=StatutRevision.FIGEE, visas=_json(x, "visas", {}), instantane=_json(x, "instantane"),
                                  diff=_json(x, "diff"), figee_le=_date(x.get("figee-le"), "figee-le"),
                                  verifie_par=x.get("verifie-par"), verifie_le=_jour(x.get("verifie-le"), "révision"),
                                  valide_par=x.get("valide-par"), valide_le=_jour(x.get("valide-le"), "révision")))
        for y in x.findall("revision-page"):
            page = imp.ref(y.get("page"), Page, f"<{y.tag}> page", obligatoire=False)
            r.pages.append(imp.poser(y, RevisionPage(page_revisee=page, nom=_requis(y, "nom"),
                                      indice=y.get("indice"), base_indice=y.get("base-indice"), champs=_json(y, "champs", []),
                                      verifie_par=y.get("verifie-par"), verifie_le=_jour(y.get("verifie-le"), "révision de page"),
                                      valide_par=y.get("valide-par"), valide_le=_jour(y.get("valide-le"), "révision de page"),
                                      description=_texte(y, "description") or None, motif=_texte(y, "motif") or None)))


def importer_xml(session: Session, contenu: bytes | str, code: str | None = None, profil: str | None = None,
                 titre: str | None = None, ecrire: bool = True) -> dict[str, Any]:
    """Recrée le projet du fichier sous `code` (défaut : celui du fichier) dans le profil `profil` (défaut : celui
    du fichier). Rapport : projet, comptes par élément, constats (articles absents, standard différent).
    Un fichier incohérent est refusé (`ErreurDepot`) sans rien écrire ; `ecrire=False` joue puis annule."""
    from tableau.exports.xml_projet import lire_xml

    racine = lire_xml(contenu)
    ep = racine.find("projet")
    if ep is None:
        raise ErreurDepot(msg("refus.xml.importer_xml"))
    code_profil = profil or racine.get("profil")
    if not code_profil:
        raise ErreurDepot(msg("refus.xml.importer_xml.2"))
    p_cible = profil_par_code(session, code_profil)
    version = version_active(session, code_profil)
    code = (code or ep.get("code") or "").strip()
    if not code:
        raise ErreurDepot(msg("refus.xml.importer_xml.3"))
    if projet_par_code(session, p_cible, code, obligatoire=False) is not None:
        raise ErreurDepot(msg("refus.xml.importer_xml.4", code=code, code_profil=code_profil))
    langue = ep.get("langue") or version.contenu["organisation"]["langue_defaut"]
    if langue not in version.contenu["organisation"]["langues"]:
        raise ErreurDepot(msg("refus.xml.importer_xml.5", langue=langue, code_profil=code_profil))

    imp = _Import(session, p_cible, version)
    if racine.get("profil") != code_profil:
        imp.constats.append(_constat("info", "import.profil", "", msg("import.profil_recree", profil=racine.get("profil"),
                                                                      cible=code_profil)))
    elif racine.get("empreinte-standard") and racine.get("empreinte-standard") != version.empreinte:
        imp.constats.append(_constat("info", "import.standard", "", msg("import.standard",
                                                                        version=racine.get("version-standard"),
                                                                        active=version.numero)))
    transaction = session.begin_nested()
    saisie = session.info.get(SANS_SAISIE)
    session.info[SANS_SAISIE] = True  # les textes du fichier sont repris tels quels
    event.listen(session, "before_flush", _longueurs)
    try:
        projet = Projet(id=uuid.uuid4(), profil=p_cible, version_standard=version, code=code,
                        titre=titre or ep.get("titre") or code, langue=langue, proprietes=_dict(ep, "proprietes", "nom"),
                        schema_controle=ep.get("schema-controle"), nuages_revision=_bool(ep.get("nuages-revision"), None),
                        traduction_saisie=_bool(ep.get("traduction-saisie"), None), notes=_texte(ep, "notes"),
                        positions=json.loads(t) if (t := _texte(ep, "positions")) else None)
        session.add(projet)
        for x in racine.findall("structures/structure"):
            aspect, c = _requis(x, "aspect"), _requis(x, "code")
            if aspect not in ASPECTS:
                raise _Refus(msg("refus.xml.aspect_inconnu", structure=f"{aspect}{c}"))
            if (aspect, c) in imp.structures:
                raise _Refus(msg("refus.xml.structure_double", structure=f"{aspect}{c}"))
            imp.structures[(aspect, c)] = imp.poser(x, RepereStructure(projet=projet, aspect=aspect, code=c,
                                                                       ordre=_int(x.get("ordre"), "ordre"),
                                                                       description=_dict(x, "description", "langue")))
        _appareils(imp, racine, projet)
        _pages(imp, racine, projet)
        _reste(imp, racine, projet)
        session.flush()
    except _Refus as exc:
        transaction.rollback()
        raise ErreurDepot(msg("refus.xml.importer_xml.6", exc=exc)) from None
    except ERREURS_DE_DONNEES as exc:  # dernier filet : refus propre, cause chaînée et journalisée
        transaction.rollback()
        raise _refus_inattendu(exc, "refus.xml.importer_xml.6") from exc
    except Exception:
        transaction.rollback()
        raise
    finally:
        event.remove(session, "before_flush", _longueurs)
        session.info[SANS_SAISIE] = saisie
    rapport = {
        "projet": code, "profil": code_profil, "titre": projet.titre,
        "comptes": {k: imp.comptes[k] for k in sorted(imp.comptes)},
        "constats": imp.constats, "ecrit": bool(ecrire),
    }
    if ecrire:
        transaction.commit()
    else:
        transaction.rollback()
    return rapport


PAGES_EXISTANTES = ("refuser", "ajouter", "ecraser")
"""Fusion, page du fichier dont le nom est déjà pris dans le projet : refuser la fusion (défaut : rien n'est écrit,
comme la question d'EPLAN à l'insertion d'une macro de page), l'insérer après le plus grand numéro de son
emplacement (« sans écraser »), ou **écraser** la page du projet (son contenu supprimé, la page du fichier à sa place,
comme EPLAN quand des pages copiées portent le nom de pages du projet)."""


def fusionner_xml(session: Session, projet: Projet, contenu: bytes | str, pages_existantes: str = "refuser",
                  ecrire: bool = True) -> dict[str, Any]:
    """Fusionne le projet d'un fichier d'échange XML **dans un projet existant**, comme l'insertion d'une macro de page
    (`.emp`, du XML) ou la copie de pages d'un autre projet d'EPLAN :

    - les **structures** de même aspect et code sont celles du projet, les autres sont créées ;
    - un **appareil** de même repère complet est le même appareil (le repère fait l'appareil dans EPLAN) : ses
      fonctions de même nom et désignation sont reprises (points par marquage), les autres lui sont ajoutées ; ses
      propriétés restent celles du projet (constat `import.fusion_appareil` si le fichier diffère) ;
    - les **pages** sont ajoutées, après les pages du projet ; un nom de page déjà pris refuse la fusion, ou avec
      `pages_existantes="ajouter"`, la page prend le numéro libre suivant de son emplacement (constat
      `import.page_renumerotee`), ou avec `pages_existantes="ecraser"`, la page du projet est supprimée avec son contenu
      et celle du fichier prend sa place (constat `import.page_ecrasee` ; page de rapport, verrouillée ou figée : refus) ;
    - les **rapports** et leurs pages ne sont pas recopiés (ils se génèrent dans le projet) ; les **révisions** du
      fichier non plus (le projet garde son historique) ; propriétés, langue et réglages du projet restent ;
    - articles absents du profil : constats, comme l'import ; fichier incohérent : refus sans rien écrire.

    Droits et verrous : ceux de toute écriture dans le projet. `ecrire=False` : simulation, tout est joué puis annulé."""
    from tableau.db.verrous import verifier_libre
    from tableau.exports.xml_projet import lire_xml

    if pages_existantes not in PAGES_EXISTANTES:
        raise ErreurDepot(msg("refus.xml.fusionner_xml", valeur=pages_existantes, liste=", ".join(PAGES_EXISTANTES)))
    verifier_libre(session, projet)
    racine = lire_xml(contenu)
    if racine.find("projet") is None:
        raise ErreurDepot(msg("refus.xml.importer_xml"))
    profil = projet.profil
    imp = _Import(session, profil, projet.version_standard)
    imp.fusion, imp.pages_existantes = True, pages_existantes
    if racine.get("profil") != profil.code:
        imp.constats.append(_constat("info", "import.profil", "", msg("import.profil_fusionne", profil=racine.get("profil"),
                                                                      cible=profil.code)))
    for ap in projet.appareils:
        imp.appareils_existants[(tuple(sorted((a, r.code) for a, r in structure_de(ap).items())), ap.identifiant)] = ap
    existantes = {(r.aspect, r.code): r
                  for r in session.scalars(select(RepereStructure).where(RepereStructure.projet_id == projet.id))}
    transaction = session.begin_nested()
    saisie = session.info.get(SANS_SAISIE)
    session.info[SANS_SAISIE] = True  # les textes du fichier sont repris tels quels
    event.listen(session, "before_flush", _longueurs)
    try:
        for x in racine.findall("structures/structure"):
            aspect, c = _requis(x, "aspect"), _requis(x, "code")
            if aspect not in ASPECTS:
                raise _Refus(msg("refus.xml.aspect_inconnu", structure=f"{aspect}{c}"))
            if (aspect, c) in imp.structures:
                raise _Refus(msg("refus.xml.structure_double", structure=f"{aspect}{c}"))
            if (aspect, c) in existantes:
                imp.structures[(aspect, c)] = imp.reprendre(x, existantes[(aspect, c)])
            else:
                imp.structures[(aspect, c)] = imp.poser(x, RepereStructure(projet=projet, aspect=aspect, code=c,
                                                                           ordre=_int(x.get("ordre"), "ordre"),
                                                                           description=_dict(x, "description", "langue")))
        _appareils(imp, racine, projet)
        _pages(imp, racine, projet)
        _reste(imp, racine, projet)
        session.flush()
    except _Refus as exc:
        transaction.rollback()
        raise ErreurDepot(msg("refus.xml.fusionner_xml.2", exc=exc)) from None
    except ERREURS_DE_DONNEES as exc:  # dernier filet : refus propre, cause chaînée et journalisée
        transaction.rollback()
        raise _refus_inattendu(exc, "refus.xml.fusionner_xml.2") from exc
    except Exception:
        transaction.rollback()
        raise
    finally:
        event.remove(session, "before_flush", _longueurs)
        session.info[SANS_SAISIE] = saisie
    rapport = {
        "projet": projet.code, "profil": profil.code, "titre": projet.titre,
        "comptes": {k: imp.comptes[k] for k in sorted(imp.comptes)},
        "repris": {k: imp.repris[k] for k in sorted(imp.repris)},
        "constats": imp.constats, "ecrit": bool(ecrire),
    }
    if ecrire:
        transaction.commit()
    else:
        transaction.rollback()
    return rapport
