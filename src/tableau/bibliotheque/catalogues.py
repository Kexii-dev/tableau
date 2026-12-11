"""Import de données d'articles depuis des catalogues fabricant, comme l'import BMEcat et EDZ (Data Portal)
d'EPLAN.

La bibliothèque est la donnée de base du profil, versionnée : l'import **n'écrit pas en base**, il produit un
fichier YAML d'articles dans le dossier du profil (`bibliotheque/catalogues/<nom>.yaml`), que l'on relit,
vérifie (`tableau profil verifier`) et charge comme d'habitude (`tableau profil charger`). EPLAN fait de même :
l'import alimente la gestion des articles, que l'on publie ensuite.

Formats lus :

* **BMEcat** 1.2 et 2005 (XML ouvert) : `ARTICLE` / `PRODUCT`, `SUPPLIER_AID` / `SUPPLIER_PID`,
  `MANUFACTURER_NAME`, `MANUFACTURER_AID` / `MANUFACTURER_PID`, `DESCRIPTION_SHORT` / `DESCRIPTION_LONG`
  (multilingues selon les langues du catalogue), `EAN` / `INTERNATIONAL_PID`, `ORDER_UNIT`, prix,
  `ARTICLE_FEATURES` / `PRODUCT_FEATURES` (caractéristiques ETIM `FNAME` / `FVALUE` / `FUNIT` → attributs,
  classe ETIM ou ECLASS), `MIME_INFO` (image, fiche technique, autres documents : chemins ou URL gardés,
  rien téléchargé).
* **EDZ** (archive d'articles d'EPLAN Data Portal, zip ou 7-Zip ; aussi enveloppée dans un zip, comme le paquet de
  CADENAS PARTcommunity : voir `deballer_paquet`) : les fichiers XML de la gestion des articles d'EPLAN
  qu'elle contient (racine `partsmanagement`, un `part` par article, ses `variant` et `functiontemplate`,
  format décrit dans « Ex- und Importformate für die EPLAN-Artikelverwaltung ») ; un tel fichier XML seul
  est lu aussi. Les **images d'article** ordinaires de l'archive (PNG, JPEG, GIF, BMP) que vise
  `P_ARTICLE_PICTUREFILE` (nom de fichier, sans tenir compte du dossier ni de la casse) sont copiées dans
  `bibliotheque/images/<nom>/` et l'article les désigne par ce chemin (relatif à `bibliotheque/`). De la macro 3D
  que vise `P_ARTICLE_MACRO` (`.ema`), seul le **modèle de points de connexion** (Anschlussbild de Pro Panel) est lu :
  positions des points de raccordement (`dimensions.raccordements`, voir `raccordements_macro_3d`). Le reste de
  l'archive (maillage 3D, macro du symbole, documents) n'est pas lu, ni le `manifest.xml`.

  **Modèle de fonctions** (`functiontemplate`) : chaque définition EPLAN (`catégorie/groupe/id`) devient la
  définition du profil que donne la table de correspondance (`fonctions`), à défaut celle du **type** que le noyau
  associe à la catégorie EPLAN (`TYPES_EPLAN` : borne, alimentation). Les **points de connexion d'appareil**
  (catégorie 1302, un `functiontemplate` par point) sont rattachés par leur description (`connectiondescription` :
  `L`, `N`, `PE`, `DC+`, `DC-`… → point logique de même nom ou de même rôle de conducteur) à la fonction qui n'a pas
  de désignations propres (l'alimentation 700 d'une alimentation sur rail) ; les autres vont sur une fonction
  boîte noire de l'appareil (ses points de connexion d'appareil, comme EPLAN). Un point se désigne comme dans EPLAN
  par sa désignation complète `X1:1` quand le `functiontemplate` donne son bornier (`terminalNr`). Une fonction sans
  correspondance est laissée de côté avec un avertissement ; les autres sont gardées.

  Structure des EDZ réels (WAGO via CADENAS, 2024) : archive 7-Zip (LZMA), `manifest.xml` (paquets : article,
  listes d'accessoires), `items/partxml/<FAB>.<réf>.part.xml` (un `part` par fichier), `*.accessorylist.xml`,
  `<FAB>.manufacturer.xml` (`address`), `*.propertydefinition.xml`, `items/picture/…` (parfois un PNG nommé `.jpg`),
  `items/macro/….ema`. Non repris : macros (hors points de connexion de la macro 3D), accessoires proposés au choix
  (`necessary="0"`), données UL/CSA et AWG, lieu de montage (`P_ARTICLE_MOUNTINGSITE`), prix (nuls), cycle de vie et
  autres propriétés libres sans valeur.

**Rapprochement** avec la bibliothèque par la clé `fabricant:reference` ; chaque article du catalogue est
`nouveau`, `modifie`, `inchange`, en `conflit` ou défini `ailleurs` (voir `importer_catalogue` pour la règle
de fusion). **Sécurité** : aucune déclaration DOCTYPE ni entité XML admise ; archive refusée si un chemin
sort du dossier (absolu, `..`), si elle compte trop d'entrées ou se décompresse démesurément (zip bomb).
"""

from __future__ import annotations

import io
import json
import math
import re
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, ValidationError

from tableau.bibliotheque.controle import GTIN, gtin_valide, normaliser_identifiant
from tableau.bibliotheque.lecture import DOSSIER, lire_bibliotheque
from tableau.bibliotheque.schema import (
    Article,
    Bibliotheque,
    Degagements,
    Dimensions,
    Fabricant,
    Fournisseur,
    GabaritFonction,
    Grandeur,
    Offre,
)
from tableau.constats import Constat, Gravite, dans_les_langues, msg
from tableau.ecriture_yaml import texte_yaml

SOUS_DOSSIER = "catalogues"
"""Les fichiers produits par l'import : `bibliotheque/catalogues/<nom>.yaml`."""
SUFFIXE_BASE = ".import.json"
"""À côté de chaque fichier produit : les valeurs du dernier import (base de la fusion à trois voies)."""

FORMATS = ("bmecat", "edz")
TAILLE_MAX_XML = 50 * 1024 * 1024
ENTREES_MAX = 10_000
TOTAL_MAX = 200 * 1024 * 1024
"""Octets décompressés lus au plus dans une archive."""
RAPPORT_MAX = 200
"""Taux de compression au-delà duquel une entrée (de plus d'1 Mo) est tenue pour une bombe."""

ETATS = ("nouveau", "modifie", "inchange", "conflit", "ailleurs")
SOUS_DOSSIER_IMAGES = "images"
"""Images d'article importées d'une archive EDZ : `bibliotheque/images/<nom>/<fichier>`."""
IMAGES = {".png": (b"\x89PNG\r\n\x1a\n",), ".jpg": (b"\xff\xd8\xff",), ".jpeg": (b"\xff\xd8\xff",),
          ".gif": (b"GIF87a", b"GIF89a"), ".bmp": (b"BM",)}
"""Images ordinaires lues dans une archive EDZ, par extension, et leur signature (un fichier qui ne l'a pas est refusé)."""
TAILLE_MAX_IMAGE = 10 * 1024 * 1024


class ErreurCatalogue(ValueError):
    """Catalogue illisible ou refusé (sécurité, format)."""


# --- Constats de l'import -------------------------------------------------------------------------
#
# Messages de l'import : ce ne sont pas des contrôles de la bibliothèque (le catalogue des règles ne les
# recense pas) ; ils disent ce qui n'a pas été repris, pour que l'administrateur du profil complète.


def _note(gravite: Gravite, code: str, message: str, objet: str | None = None) -> Constat:
    return Constat(gravite, f"import.{code}", message, objet)


# --- XML sûr ---------------------------------------------------------------------------------------


def verifier_xml(donnees: bytes, quoi: str = "XML") -> None:
    """Refuse un document qui déclare un DOCTYPE ou une entité (ni entité externe, ni expansion d'entités),
    et un document mal formé (même approche que la lecture AML)."""
    from xml.parsers import expat

    def refus(*_args):
        raise ErreurCatalogue(msg("catalogue.refus", quoi=quoi))

    p = expat.ParserCreate()
    p.StartDoctypeDeclHandler = refus
    p.EntityDeclHandler = refus
    p.ExternalEntityRefHandler = refus
    p.SetParamEntityParsing(expat.XML_PARAM_ENTITY_PARSING_NEVER)
    try:
        p.Parse(donnees, True)
    except (expat.ExpatError, LookupError, ValueError) as exc:  # mal formé, ou encodage déclaré inconnu (utf-7…)
        raise ErreurCatalogue(msg("catalogue.verifier_xml", quoi=quoi, exc=exc)) from None


def lire_xml(donnees: bytes, quoi: str = "XML") -> ET.Element:
    if len(donnees) > TAILLE_MAX_XML:
        raise ErreurCatalogue(msg("catalogue.lire_xml", quoi=quoi, n=len(donnees), valeur=TAILLE_MAX_XML))
    verifier_xml(donnees, quoi)
    try:
        return ET.fromstring(donnees)
    except (ET.ParseError, LookupError, ValueError) as exc:  # préfixe d'espace de noms non déclaré
        raise ErreurCatalogue(msg("catalogue.verifier_xml", quoi=quoi, exc=exc)) from None


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def _enfants(e: ET.Element | None, *noms: str) -> list[ET.Element]:
    return [x for x in e if _local(x.tag) in noms] if e is not None else []


def _enfant(e: ET.Element | None, *noms: str) -> ET.Element | None:
    return next(iter(_enfants(e, *noms)), None)


def _texte(e: ET.Element | None, *noms: str) -> str | None:
    x = _enfant(e, *noms) if noms else e
    if x is None or x.text is None:
        return None
    return x.text.strip() or None


# --- Archive EDZ -----------------------------------------------------------------------------------
#
# Une archive EDZ est un zip (anciens exports) ou, le plus souvent (EPLAN Data Portal, CADENAS PARTcommunity),
# une archive **7-Zip** : lue avec py7zr (extra `edz`). Tout est lu en mémoire, rien n'est extrait sur disque.

SIGNATURE_7Z = b"7z\xbc\xaf\x27\x1c"


def genre_archive(donnees: bytes) -> str | None:
    """`zip`, `7z`, ou None (pas une archive)."""
    if donnees.startswith(SIGNATURE_7Z):
        return "7z"
    if zipfile.is_zipfile(io.BytesIO(donnees)):
        return "zip"
    return None


def _chemin_sur(nom: str) -> bool:
    if not nom or nom.startswith(("/", "\\")) or re.match(r"^[A-Za-z]:", nom) or "\x00" in nom:
        return False
    return ".." not in PurePosixPath(nom.replace("\\", "/")).parts


@dataclass
class _Entree:
    nom: str
    taille: int
    """Taille décompressée annoncée (peut mentir : la lecture reste bornée)."""
    compresse: int | None
    """Taille compressée de l'entrée (zip) ; None en 7-Zip (elle est donnée par bloc, pas par fichier)."""
    dossier: bool


class _Trop(Exception):
    pass


class _Archive:
    """Archive zip ou 7-Zip lue en mémoire, contrôlée à l'ouverture : chemins (rien hors de l'archive), nombre
    d'entrées, taux de compression (bombe). `lire` borne chaque entrée lue, quoi qu'annonce l'en-tête."""

    def __init__(self, donnees: bytes) -> None:
        self.donnees = donnees
        self.genre = genre_archive(donnees)
        if self.genre == "7z":
            self.entrees = self._entrees_7z()
        else:
            try:
                with zipfile.ZipFile(io.BytesIO(donnees)) as z:
                    self.entrees = [_Entree(i.filename, i.file_size, i.compress_size, i.is_dir()) for i in z.infolist()]
            except zipfile.BadZipFile as exc:
                raise ErreurCatalogue(msg("catalogue.lire_archive", exc=exc)) from None
            self.genre = "zip"
        if len(self.entrees) > ENTREES_MAX:
            raise ErreurCatalogue(msg("catalogue.lire_archive.2", n=len(self.entrees), valeur=ENTREES_MAX))
        for e in self.entrees:
            if not _chemin_sur(e.nom):
                raise ErreurCatalogue(msg("catalogue.lire_archive.3", filename=e.nom))
            if e.compresse is not None and e.taille > 1024 * 1024 and e.taille > RAPPORT_MAX * max(e.compresse, 1):
                raise ErreurCatalogue(msg("catalogue.lire_archive.4", filename=e.nom, compress_size=e.compresse,
                                          file_size=e.taille))
        if self.genre == "7z":  # tailles compressées données par bloc : taux de l'archive entière
            total = sum(e.taille for e in self.entrees)
            if total > 1024 * 1024 and total > RAPPORT_MAX * len(donnees):
                raise ErreurCatalogue(msg("catalogue.lire_archive.4", filename="(7-Zip)", compress_size=len(donnees),
                                          file_size=total))

    def _ouvrir_7z(self) -> Any:
        try:
            import py7zr
        except ImportError:
            raise ErreurCatalogue(msg("catalogue.lire_archive.7z")) from None
        try:
            z = py7zr.SevenZipFile(io.BytesIO(self.donnees))
        except Exception as exc:  # py7zr : Bad7zFile, en-tête illisible…
            raise ErreurCatalogue(msg("catalogue.lire_archive", exc=exc)) from None
        if z.needs_password():
            z.close()
            raise ErreurCatalogue(msg("catalogue.lire_archive.8"))
        return z

    def _entrees_7z(self) -> list[_Entree]:
        with self._ouvrir_7z() as z:
            return [_Entree(i.filename, i.uncompressed or 0, None, i.is_directory) for i in z.list()]

    def lire(self, noms: list[str], limite: int) -> dict[str, bytes]:
        """Contenu des entrées `noms`, chacune lue à `limite + 1` octets au plus (au-delà : trop grosse)."""
        if not noms:
            return {}
        if self.genre == "zip":
            r: dict[str, bytes] = {}
            with zipfile.ZipFile(io.BytesIO(self.donnees)) as z:
                for n in noms:
                    with z.open(n) as f:  # lecture bornée : la taille annoncée peut mentir
                        r[n] = f.read(limite + 1)
            return r
        import py7zr.io

        class Tampon(py7zr.io.Py7zIO):
            def __init__(self) -> None:
                self.b = io.BytesIO()

            def write(self, s: bytes | bytearray) -> int:
                if self.b.tell() + len(s) > limite + 1:  # au-delà : décompression arrêtée
                    self.b.write(bytes(s[: limite + 1 - self.b.tell()]))
                    raise _Trop()
                return self.b.write(s)

            def read(self, size: int | None = None) -> bytes:
                return self.b.read(size)

            def seek(self, offset: int, whence: int = 0) -> int:
                return self.b.seek(offset, whence)

            def flush(self) -> None:
                pass

            def size(self) -> int:
                return self.b.getbuffer().nbytes

        class Fabrique(py7zr.io.WriterFactory):
            def __init__(self) -> None:
                self.tampons: dict[str, Tampon] = {}

            def create(self, filename: str) -> Tampon:
                self.tampons[filename] = Tampon()
                return self.tampons[filename]

        fabrique = Fabrique()
        voulus = set(noms)
        with self._ouvrir_7z() as z:
            try:
                z.extract(targets=list(noms), factory=fabrique)
            except _Trop:
                pass  # l'entrée trop grosse est rendue à `limite + 1` octets : l'appelant la refuse
            except Exception as exc:  # données corrompues, méthode de compression non gérée
                raise ErreurCatalogue(msg("catalogue.lire_archive", exc=exc)) from None
        return {n: t.b.getvalue() for n, t in fabrique.tampons.items() if n in voulus}


def extension_image(contenu: bytes) -> str | None:
    """Extension que donne la signature d'une image (`IMAGES`), ou None. Les EDZ réels nomment parfois `.jpg`
    une image PNG (WAGO) : le fichier copié prend l'extension de son contenu."""
    return next((ext for ext, signatures in IMAGES.items() if contenu.startswith(signatures)), None)


def images_archive(donnees: bytes, archive: _Archive | None = None) -> tuple[dict[str, tuple[str, bytes]], list[str]]:
    """Images d'article ordinaires d'une archive EDZ (`IMAGES`), lues en mémoire, par nom de fichier en minuscules
    (`{"3rt2015.jpg": ("images/siemens/3RT2015.jpg", octets)}`), et celles refusées (signature fausse, trop grosses). Une
    image de nom déjà vu dans un autre dossier : la première. L'archive a déjà passé `lire_archive` (chemins, bombe)."""
    a = archive or _Archive(donnees)
    images: dict[str, tuple[str, bytes]] = {}
    refusees: list[str] = []
    candidates: list[str] = []
    for e in a.entrees:
        if e.dossier or PurePosixPath(e.nom.replace("\\", "/")).suffix.lower() not in IMAGES:
            continue
        (refusees if e.taille > TAILLE_MAX_IMAGE else candidates).append(e.nom)
    contenus = a.lire(candidates, TAILLE_MAX_IMAGE)
    total = 0
    for nom in candidates:
        contenu = contenus.get(nom, b"")
        total += len(contenu)
        if len(contenu) > TAILLE_MAX_IMAGE or total > TOTAL_MAX or extension_image(contenu) is None:
            refusees.append(nom)
            continue
        images.setdefault(PurePosixPath(nom.replace("\\", "/")).name.casefold(), (nom, contenu))
    return images, refusees


def lire_archive(donnees: bytes, archive: _Archive | None = None) -> tuple[list[tuple[str, bytes]], list[str]]:
    """Entrées XML d'une archive EDZ, zip ou 7-Zip (`.xml`, `.e3d` qui commencent par `<`), lues en mémoire
    (rien n'est extrait sur disque), et noms des entrées ignorées. Archive refusée en entier si un chemin sort de
    l'archive, si elle a plus de `ENTREES_MAX` entrées, ou si une entrée se décompresse démesurément."""
    a = archive or _Archive(donnees)
    ignorees: list[str] = []
    xml: list[str] = []
    for e in a.entrees:
        if e.dossier:
            continue
        if not e.nom.lower().endswith((".xml", ".e3d")):
            ignorees.append(e.nom)
            continue
        if e.taille > TAILLE_MAX_XML:
            raise ErreurCatalogue(msg("catalogue.lire_archive.5", filename=e.nom, file_size=e.taille))
        xml.append(e.nom)
    contenus = a.lire(xml, TAILLE_MAX_XML)
    lues: list[tuple[str, bytes]] = []
    total = 0
    for nom in xml:
        contenu = contenus.get(nom, b"")
        if len(contenu) > TAILLE_MAX_XML:
            raise ErreurCatalogue(msg("catalogue.lire_archive.6", filename=nom))
        total += len(contenu)
        if total > TOTAL_MAX:
            raise ErreurCatalogue(msg("catalogue.lire_archive.7", valeur=TOTAL_MAX))
        if contenu.lstrip(b"\xef\xbb\xbf \t\r\n").startswith(b"<"):
            lues.append((nom, contenu))
        else:
            ignorees.append(nom)
    return lues, ignorees


def deballer_paquet(donnees: bytes, nom: str) -> tuple[bytes, str, list[str]]:
    """(archive EDZ, son nom, modèles STEP vus à côté) d'un fichier reçu : l'EDZ lui-même, ou un zip qui
    l'enveloppe, comme les paquets CADENAS PARTcommunity (`WAGO_20021301HI.zip` : le modèle `.stp`, un readme et
    `2002-1301_edz.zip`, qui contient `WAGO.2002-1301.edz`). Un zip qui contient des fichiers XML est l'EDZ ; sinon
    son `.edz` (un seul admis) ou, à défaut, son unique zip, ouvert à son tour (trois niveaux au plus)."""
    steps: list[str] = []
    for _ in range(3):
        if genre_archive(donnees) != "zip":
            break
        a = _Archive(donnees)
        fichiers = [e for e in a.entrees if not e.dossier]
        if any(e.nom.lower().endswith((".xml", ".e3d")) for e in fichiers):
            break
        steps += [e.nom for e in fichiers if e.nom.lower().endswith((".stp", ".step"))]
        dedans = [e for e in fichiers if e.nom.lower().endswith(".edz")]
        if len(dedans) > 1:
            raise ErreurCatalogue(msg("catalogue.deballer_paquet", nom=nom, liste=", ".join(e.nom for e in dedans)))
        dedans = dedans or [e for e in fichiers if e.nom.lower().endswith(".zip")]
        if len(dedans) != 1:
            break
        e = dedans[0]
        if e.taille > TOTAL_MAX:
            raise ErreurCatalogue(msg("catalogue.lire_archive.5", filename=e.nom, file_size=e.taille))
        contenu = a.lire([e.nom], TOTAL_MAX)[e.nom]
        if len(contenu) > TOTAL_MAX:
            raise ErreurCatalogue(msg("catalogue.lire_archive.6", filename=e.nom))
        donnees, nom = contenu, PurePosixPath(e.nom.replace("\\", "/")).name
    return donnees, nom, steps


# --- Table de correspondance ----------------------------------------------------------------------


class Correspondance(BaseModel):
    """Table de correspondance fournie en option (`--categories FICHIER`, YAML)."""

    model_config = ConfigDict(extra="forbid")

    etim: dict[str, str] = {}
    """Classe ETIM (`EC000042`) → catégorie du profil."""
    eclass: dict[str, str] = {}
    """Classe ECLASS (`27-37-12-01`) → catégorie du profil."""
    eplan: dict[str, str] = {}
    """Groupe de produits EPLAN (`obergruppe/gruppe/untergruppe`, `1/3/5`, ou plus court `1/3`) → catégorie."""
    fabricants: dict[str, str] = {}
    """Nom ou code du fabricant (ou du fournisseur) dans le catalogue → code du profil."""
    attributs: dict[str, str] = {}
    """Caractéristique du catalogue (`EF000008`, nom de propriété libre) → nom d'attribut du profil ;
    `dimensions.largeur`, `dimensions.hauteur`, `dimensions.profondeur` (et `dimensions.profondeur_montage`,
    `dimensions.profondeur_utile` pour le modèle 3D) la versent dans les dimensions."""
    fonctions: dict[str, str] = {}
    """Définition de fonction EPLAN (`catégorie/groupe/id`, `104/1/1`) → définition de fonction du profil."""

    def categorie(self, systeme: str, code: str | None) -> str | None:
        if not code:
            return None
        table = {"etim": self.etim, "eclass": self.eclass, "eplan": self.eplan}[systeme]
        if systeme == "eplan":
            parties = code.split("/")
            return next((table[c] for n in range(len(parties), 0, -1) if (c := "/".join(parties[:n])) in table), None)
        return table.get(code)


def lire_correspondance(chemin: str | Path | None) -> Correspondance:
    if chemin is None:
        return Correspondance()
    try:
        contenu = yaml.safe_load(Path(chemin).read_text(encoding="utf-8")) or {}
        return Correspondance.model_validate({k: {str(a): str(b) for a, b in (v or {}).items()} for k, v in contenu.items()})
    except (yaml.YAMLError, AttributeError, ValidationError) as exc:
        raise ErreurCatalogue(msg("catalogue.lire_correspondance", chemin=chemin, exc=exc)) from None


# --- Fiche lue dans un catalogue ------------------------------------------------------------------


@dataclass
class ModeleEplan:
    """Un `functiontemplate` d'un article EPLAN."""

    definition: str
    """Définition de fonction EPLAN `catégorie/groupe/id` (`1302/1/1`)."""
    marquages: list[str] = field(default_factory=list)
    """Désignations complètes des points (`X1:1` avec le bornier `terminalNr`, sinon `1`)."""
    description: str | None = None
    """Description du point (`connectiondescription` : `L`, `DC+`, `DI-`)."""
    bornier: str | None = None
    """Bornier de l'appareil (`terminalNr` : `X1`)."""


@dataclass
class Fiche:
    """Un article tel que le catalogue le donne, avant rapprochement avec la bibliothèque."""

    fabricant: str
    """Nom (ou code) du fabricant dans le catalogue."""
    reference: str
    origine: str
    designation: dict[str, str] = field(default_factory=dict)
    notes: str | None = None
    classe_etim: str | None = None
    classe_eclass: str | None = None
    groupe_eplan: str | None = None
    attributs: dict[str, str] = field(default_factory=dict)
    dimensions: dict[str, float] = field(default_factory=dict)
    degagements: dict[str, float] = field(default_factory=dict)
    image: str | None = None
    fiche_technique: str | None = None
    gtin: str | None = None
    offre: dict[str, Any] | None = None
    """`fournisseur` (nom dans le catalogue), `reference`, `prix`, `devise`, `quantite_min`."""
    fonctions_eplan: list[ModeleEplan] | None = None
    """Modèle de fonctions EPLAN, un `functiontemplate` par élément, dans l'ordre (`pos`)."""
    macro_3d: str | None = None
    """Nom de fichier de la macro 3D (`P_ARTICLE_MACRO`, `2787-2144_3D.ema`), cherchée dans l'archive EDZ."""
    raccordements: dict[str, tuple[float, float, float]] = field(default_factory=dict)
    """Points de connexion lus dans la macro 3D : désignation complète (`X1:1`) → (x, y, z) d'EPLAN, en mm."""
    image_fichier: tuple[str, bytes] | None = None
    """Image de l'article trouvée dans l'archive EDZ : (nom du fichier, octets), à copier dans le profil."""
    partnr: str | None = None
    """Numéro d'article EPLAN (`P_ARTICLE_PARTNR`, `WAGO.2002-1301`) : clé des accessoires d'EPLAN."""
    accessoires_eplan: list[tuple[str, bool]] = field(default_factory=list)
    """Accessoires EPLAN (`accessoryposition`) : (numéro d'article ou nom de liste d'accessoires, nécessaire)."""
    accessoires: list[tuple[str, str]] = field(default_factory=list)
    """Accessoires repris : (fabricant, référence) d'articles du même catalogue."""


_LANGUES_639_2 = {
    "deu": "de", "ger": "de", "eng": "en", "fra": "fr", "fre": "fr", "ita": "it", "spa": "es", "nld": "nl",
    "dut": "nl", "por": "pt", "pol": "pl", "ces": "cs", "cze": "cs", "slk": "sk", "slo": "sk", "dan": "da",
    "swe": "sv", "fin": "fi", "nor": "no", "hun": "hu", "rus": "ru", "tur": "tr", "zho": "zh", "chi": "zh",
    "jpn": "ja", "kor": "ko", "ron": "ro", "rum": "ro", "slv": "sl", "hrv": "hr", "ell": "el", "gre": "el",
}


def _langue(code: str | None, defaut: str) -> str:
    if not code or "?" in code:
        return defaut
    c = code.strip().lower().replace("-", "_").split("_")[0]
    return _LANGUES_639_2.get(c, c)


def _nombre(texte: str | None) -> float | None:
    if texte is None:
        return None
    try:
        v = float(texte.strip().replace(",", "."))
    except ValueError:
        return None
    return v if math.isfinite(v) else None  # `nan`, `inf` : ni JSON valide, ni JSONB sous PostgreSQL


DIMENSIONS = ("largeur", "hauteur", "profondeur", "profondeur_montage", "profondeur_utile")
"""Dimensions d'un article reprises d'un catalogue (`dimensions.…` dans la correspondance)."""
_LONGUEURS_MM = {"mm": 1.0, "cm": 10.0, "m": 1000.0, "inch": 25.4, "in": 25.4}


def _attribut(f: Fiche, corr: Correspondance, nom: str, valeur: str, unite: str | None,
              notes: list[Constat], defaut: str | None = None) -> None:
    """Caractéristique `nom` du catalogue → attribut (ou dimension) : la table de correspondance, sinon `defaut`
    (nom d'attribut proposé par le lecteur), sinon le nom du catalogue."""
    cible = corr.attributs.get(nom, defaut or nom)
    if cible.startswith("dimensions."):
        dim = cible.split(".", 1)[1]
        v = _nombre(valeur)
        facteur = _LONGUEURS_MM.get((unite or "mm").strip())
        if dim not in DIMENSIONS or v is None or facteur is None:
            notes.append(_note(Gravite.AVERTISSEMENT, "dimension", msg("catalogue.attribut", nom=nom, valeur=valeur, valeur2=unite or ''),
                               f"{f.fabricant}:{f.reference}"))
            return
        f.dimensions[dim] = round(v * facteur, 3)
        return
    f.attributs[cible] = f"{valeur} {unite}".strip() if unite else valeur


# --- BMEcat ----------------------------------------------------------------------------------------


def lire_bmecat(racine: ET.Element, corr: Correspondance, defaut: str) -> tuple[list[Fiche], list[Constat]]:
    """Articles d'un catalogue BMEcat 1.2 (`ARTICLE`) ou 2005 (`PRODUCT`)."""
    notes: list[Constat] = []
    version = racine.get("version") or "?"
    entete = _enfant(racine, "HEADER")
    catalogue = _enfant(entete, "CATALOG")
    langues = _enfants(catalogue, "LANGUAGE")
    principale = next((x for x in langues if (x.get("default") or "").lower() == "true"), langues[0] if langues else None)
    langue = _langue(_texte(principale), defaut)
    devise = _texte(catalogue, "CURRENCY")
    fournisseur = _texte(_enfant(entete, "SUPPLIER"), "SUPPLIER_NAME")
    if fournisseur is None:
        notes.append(_note(Gravite.AVERTISSEMENT, "fournisseur", msg("catalogue.lire_bmecat")))

    def textes(e: ET.Element | None, nom: str) -> dict[str, str]:
        r: dict[str, str] = {}
        for x in _enfants(e, nom):
            if (t := _texte(x)) is not None:
                r.setdefault(_langue(x.get("lang"), langue), t)
        return r

    fiches: list[Fiche] = []
    for transaction in (x for x in racine if _local(x.tag).startswith("T_")):
        for art in _enfants(transaction, "ARTICLE", "PRODUCT"):
            mode = (art.get("mode") or "").lower()
            aid = _texte(art, "SUPPLIER_AID", "SUPPLIER_PID")
            if mode == "delete":
                notes.append(_note(Gravite.INFO, "suppression", msg("catalogue.lire_bmecat.2"), aid))
                continue
            det = _enfant(art, "ARTICLE_DETAILS", "PRODUCT_DETAILS")
            fabricant = _texte(det, "MANUFACTURER_NAME") or fournisseur
            reference = _texte(det, "MANUFACTURER_AID", "MANUFACTURER_PID") or aid
            if not fabricant or not reference:
                notes.append(_note(Gravite.AVERTISSEMENT, "cle", msg("catalogue.lire_bmecat.3"), aid))
                continue
            if _texte(det, "MANUFACTURER_AID", "MANUFACTURER_PID") is None:
                notes.append(_note(Gravite.INFO, "cle", msg("catalogue.lire_bmecat.4", aid=aid),
                                   f"{fabricant}:{reference}"))
            f = Fiche(fabricant, reference, f"BMEcat {version}")
            f.designation = textes(det, "DESCRIPTION_SHORT")
            longues = textes(det, "DESCRIPTION_LONG")
            if not f.designation:
                f.designation = longues
            elif longues:
                f.notes = dans_les_langues(longues, langue)
            gtins = [_texte(x) for x in _enfants(det, "INTERNATIONAL_PID") if (x.get("type") or "").lower() in ("gtin", "ean")]
            f.gtin = next((g for g in [*gtins, _texte(det, "EAN")] if g), None)
            for groupe in _enfants(art, "ARTICLE_FEATURES", "PRODUCT_FEATURES"):
                systeme = (_texte(groupe, "REFERENCE_FEATURE_SYSTEM_NAME") or "").upper()
                classe = _texte(groupe, "REFERENCE_FEATURE_GROUP_ID")
                if classe and "ETIM" in systeme:
                    f.classe_etim = classe
                elif classe and ("ECLASS" in systeme or "ECL@SS" in systeme):
                    f.classe_eclass = classe
                for feat in _enfants(groupe, "FEATURE"):
                    nom = dans_les_langues(textes(feat, "FNAME"), langue, defaut=None)
                    tous = [(x.get("lang"), t) for x in _enfants(feat, "FVALUE") if (t := _texte(x)) is not None]
                    valeurs = [t for lg, t in tous if not lg or _langue(lg, langue) == langue] or [t for _, t in tous]
                    if nom and valeurs:
                        _attribut(f, corr, nom, ", ".join(dict.fromkeys(valeurs)), _texte(feat, "FUNIT"), notes)
            commande = _enfant(art, "ARTICLE_ORDER_DETAILS", "PRODUCT_ORDER_DETAILS")
            if (unite := _texte(commande, "ORDER_UNIT")) is not None:
                f.attributs["unite_commande"] = unite
            documents: dict[str, int] = {}
            for mime in _enfants(_enfant(art, "MIME_INFO"), "MIME"):
                source = _texte(mime, "MIME_SOURCE")
                if source is None:
                    continue
                but = (_texte(mime, "MIME_PURPOSE") or "").lower()
                genre = (_texte(mime, "MIME_TYPE") or "").lower()
                if f.image is None and (but == "normal" or not but and genre.startswith("image/")):
                    f.image = source
                elif f.fiche_technique is None and but == "data_sheet":
                    f.fiche_technique = source
                else:
                    cle = f"document.{but or 'autre'}"
                    documents[cle] = documents.get(cle, 0) + 1
                    f.attributs[cle if documents[cle] == 1 else f"{cle}.{documents[cle]}"] = source
            if fournisseur and aid:
                f.offre = {"fournisseur": fournisseur, "reference": aid}
                prix = _enfant(art, "ARTICLE_PRICE_DETAILS", "PRODUCT_PRICE_DETAILS")
                tous = _enfants(prix, "ARTICLE_PRICE", "PRODUCT_PRICE")
                choisi = next((p for t in ("net_list", "net_customer") for p in tous if p.get("price_type") == t),
                              tous[0] if tous else None)
                montant = _nombre(_texte(choisi, "PRICE_AMOUNT"))
                monnaie = (_texte(choisi, "PRICE_CURRENCY") or devise or "").strip().upper()  # `chf` → `CHF`
                if montant is not None and monnaie and (montant < 0 or not re.fullmatch(r"[A-Z]{3}", monnaie)):
                    notes.append(_note(Gravite.AVERTISSEMENT, "prix", msg("catalogue.lire_bmecat.6", prix=montant, devise=monnaie),
                                       f"{fabricant}:{reference}"))
                elif montant is not None and monnaie:
                    f.offre |= {"prix": montant, "devise": monnaie}
                elif montant is not None:
                    notes.append(_note(Gravite.AVERTISSEMENT, "prix", msg("catalogue.lire_bmecat.5"), f"{fabricant}:{reference}"))
                if (qmin := _nombre(_texte(commande, "QUANTITY_MIN"))) and qmin > 0:
                    f.offre["quantite_min"] = qmin
            fiches.append(f)
    return fiches, notes


# --- Gestion des articles d'EPLAN (contenu d'une archive EDZ) ---------------------------------------


def _multilingue(texte: str | None, defaut: str) -> dict[str, str]:
    """`de_DE@Busklemme; en_US@Bus terminal;` → `{de: Busklemme, en: Bus terminal}` (format des textes
    multilingues d'EPLAN, où `@@` est un `@` du texte : `eCl@@ss`) ; un texte sans marque de langue est dans la
    langue par défaut."""
    if not texte or not texte.strip():
        return {}
    parties = re.split(r"(?:^|;)\s*([A-Za-z?]{2}_[A-Za-z?]{2})@(?!@)", texte)
    if len(parties) == 1:
        return {defaut: texte.strip()}
    r: dict[str, str] = {}
    for code, valeur in zip(parties[1::2], parties[2::2], strict=True):
        v = valeur.strip().rstrip(";").strip().replace("@@", "@")
        if v:
            r.setdefault(_langue(code, defaut), v)
    return r


def _un_texte(texte: str | None, defaut: str) -> str | None:
    """Le texte d'un champ multilingue d'EPLAN dans la langue par défaut (sinon le premier)."""
    t = _multilingue(texte, defaut)
    return dans_les_langues(t, defaut, defaut=None)


def _valeur_eplan(texte: str) -> str:
    """`800,0 V` → `800 V`, `0,7661 W` → `0.7661 W` : virgule décimale d'EPLAN, zéros inutiles ôtés."""
    return re.sub(r"\d+(?:,\d+)?", lambda m: f"{float(m.group().replace(',', '.')):g}", texte, count=1).strip()


_PROPRIETES_EPLAN = {
    "P_ARTICLE_VOLTAGE": "Un", "P_ARTICLE_ELECTRICALCURRENT": "In", "P_ARTICLE_POWERDISSIPATION": "P_dissipee",
    "P_ARTICLE_CONNECTIONCROSSSECTION": "section_nominale", "P_ARTICLE_CROSSSECTIONFROM": "section_min",
    "P_ARTICLE_CROSSSECTIONTILL": "section_max",
}
"""Caractéristiques techniques de la variante d'un article EPLAN → attribut du profil (la table de correspondance,
`attributs`, peut les renommer : `P_ARTICLE_VOLTAGE: U_assignee`). Une valeur nulle (`0`) est un champ vide d'EPLAN."""
_TEXTES_EPLAN = {"P_ARTICLE_COLOR": "couleur", "P_ARTICLE_MATERIAL": "matiere"}
"""Textes multilingues de la variante → attribut (texte dans la langue par défaut ; couleur en code CEI 60757)."""
_COULEURS = {"black": "BK", "brown": "BN", "red": "RD", "orange": "OG", "yellow": "YE", "green": "GN", "blue": "BU",
             "violet": "VT", "purple": "VT", "gray": "GY", "grey": "GY", "white": "WH", "pink": "PK", "gold": "GD",
             "turquoise": "TQ", "silver": "SR", "green-yellow": "GNYE", "green/yellow": "GNYE", "light gray": "GY",
             "light grey": "GY", "dark gray": "GY", "dark grey": "GY"}
"""Couleur d'article EPLAN (texte anglais, `en_US@gray`) → code CEI 60757, comme les attributs `couleur` saisis."""


def _classe(nom: str, valeur: str) -> tuple[str, str] | None:
    """Classe ECLASS ou ETIM donnée en propriété libre d'EPLAN (`eCl@ss` = `27141120` → `27-14-11-20`)."""
    n = nom.casefold().replace("@", "a").replace(" ", "")
    v = valeur.strip()
    if "eclass" in n and (m := re.fullmatch(r"(\d{2})-?(\d{2})-?(\d{2})-?(\d{2})", v)):
        return "eclass", "-".join(m.groups())
    if "etim" in n and re.fullmatch(r"EC\d{6}", v.upper()):
        return "etim", v.upper()
    return None


def listes_accessoires(racine: ET.Element) -> dict[str, list[str]]:
    """Listes d'accessoires d'un fichier de la gestion des articles d'EPLAN (`accessorylist`) : nom → numéros
    d'article EPLAN (`P_ARTICLE_PARTNR`) qu'elle propose."""
    return {nom: [p.get("partnr", "").strip() for p in _enfants(liste, "accessorylistposition") if p.get("partnr")]
            for liste in _enfants(racine, "accessorylist")
            if (nom := (liste.get("P_PART_ACCESSORYLIST_NAME") or "").strip())}


def lire_partsmanagement(racine: ET.Element, corr: Correspondance, defaut: str, origine: str
                         ) -> tuple[list[Fiche], list[Constat]]:
    """Articles d'un fichier XML de la gestion des articles d'EPLAN (racine `partsmanagement`)."""
    notes: list[Constat] = []
    facteur = _LONGUEURS_MM.get((racine.get("length-unit") or "mm").strip().lower())
    if facteur is None:
        raise ErreurCatalogue(msg("catalogue.lire_partsmanagement", origine=origine, unite=racine.get('length-unit')))
    unite_poids = (racine.get("weight-unit") or "kg").strip()
    fiches: list[Fiche] = []
    for part in _enfants(racine, "part"):
        a = part.attrib
        fabricant = (a.get("P_ARTICLE_MANUFACTURER") or "").strip()
        reference = (a.get("P_ARTICLE_TYPENR") or a.get("P_ARTICLE_ORDERNR") or "").strip()
        partnr = (a.get("P_ARTICLE_PARTNR") or "").strip()
        if not fabricant or not reference:
            notes.append(_note(Gravite.AVERTISSEMENT, "cle", msg("catalogue.lire_partsmanagement.2"), partnr or origine))
            continue
        f = Fiche(fabricant, reference, origine)
        f.partnr = partnr or None
        f.designation = next((d for n in ("P_ARTICLE_DESCR1", "P_ARTICLE_DESCR2", "P_ARTICLE_DESCR3")
                              if (d := _multilingue(a.get(n), defaut))), {})
        f.notes = _un_texte(a.get("P_ARTICLE_NOTE"), defaut)
        if partnr:
            f.attributs["numero_article_eplan"] = partnr
        top, grp, sub = (a.get(f"P_ARTICLE_PRODUCT{x}GROUP", "").strip() for x in ("TOP", "", "SUB"))
        f.groupe_eplan = "/".join(x for x in (top, grp, sub) if x) or None
        # Profondeur de montage (Einbautiefe, ARTICLE_INSTALLATION_DEPTH) et profondeur de montage maximale d'une
        # plaque (ARTICLE_PANELDEPTH) : modèle 3D (Pro Panel).
        for dim, nom in (("largeur", "WIDTH"), ("hauteur", "HEIGHT"), ("profondeur", "DEPTH"),
                         ("profondeur_montage", "INSTALLATION_DEPTH"), ("profondeur_utile", "PANELDEPTH")):
            if (v := _nombre(a.get(f"P_ARTICLE_{nom}"))) is not None and v > 0:
                f.dimensions[dim] = round(v * facteur, 3)
        for deg, nom in (("haut", "ABOVE"), ("bas", "BELOW"), ("gauche", "LEFT"), ("droite", "RIGHT")):
            if (v := _nombre(a.get(f"P_ARTICLE_SPACING_{nom}"))) is not None and v > 0:
                f.degagements[deg] = round(v * facteur, 3)
        f.image = (a.get("P_ARTICLE_PICTUREFILE") or "").strip() or None
        # Code d'identification (EAN / GTIN) : P_ARTICLE_IDENTCODE, de genre P_ARTICLE_IDENTTYPE.
        if (code := (a.get("P_ARTICLE_IDENTCODE") or "").strip()) and \
                (a.get("P_ARTICLE_IDENTTYPE") or "GTIN").strip().upper() in ("GTIN", "EAN", "EAN13", ""):
            f.gtin = code
        # Documents externes (`URL¶texte multilingue`) : le premier est la fiche technique, les autres des attributs.
        documents = [d for i in range(1, 11)
                     if (d := (a.get(f"P_ARTICLE_EXTERNAL_DOCUMENT_{i}") or "").strip().splitlines()[:1])]
        for n, (lien,) in enumerate(documents):
            if n == 0:
                f.fiche_technique = lien.strip()
            else:
                f.attributs["document.autre" if n == 1 else f"document.autre.{n}"] = lien.strip()
        fournisseur = (a.get("P_ARTICLE_SUPPLIER") or "").strip()
        commande = (a.get("P_ARTICLE_ORDERNR") or "").strip()
        if fournisseur and commande:
            f.offre = {"fournisseur": fournisseur, "reference": commande}
        if (unite := _un_texte(a.get("P_ARTICLE_QUANTITYUNIT"), defaut)):
            f.attributs["unite_commande"] = unite
        if (poids := _nombre(a.get("P_ARTICLE_WEIGHT"))) and poids > 0:
            _attribut(f, corr, "P_ARTICLE_WEIGHT", f"{poids:g} {unite_poids}", None, notes, "poids")
        variantes = _enfants(part, "variant")
        variante = next((v for v in variantes if (v.get("P_ARTICLE_VARIANT") or "").strip() in ("1", "0")),
                        variantes[0] if variantes else None)
        if variante is not None:
            for prop, cible in _PROPRIETES_EPLAN.items():
                v = (variante.get(prop) or "").strip()
                if v and _nombre(v.split()[0]) != 0:
                    _attribut(f, corr, prop, _valeur_eplan(v), None, notes, cible)
            for prop, cible in _TEXTES_EPLAN.items():
                textes = _multilingue(variante.get(prop), defaut)
                if not textes:
                    continue
                v = dans_les_langues(textes, defaut)
                if cible == "couleur" and (code_cei := _COULEURS.get((textes.get("en") or "").casefold())):
                    v = code_cei
                _attribut(f, corr, prop, v, None, notes, cible)
        for prop in [*_enfants(part, "freeproperty"), *_enfants(variante, "freeproperty")]:
            nom = _multilingue(prop.get("P_ARTICLE_FREE_DATA_DESCRIPTION"), defaut)
            valeur = _multilingue(prop.get("P_ARTICLE_FREE_DATA_VALUE"), defaut)
            if nom and valeur:
                n = dans_les_langues(nom, defaut)
                v = dans_les_langues(valeur, defaut)
                if (classe := _classe(n, v)) is not None:  # unité : version d'ECLASS (`11.0`), non gardée
                    setattr(f, f"classe_{classe[0]}", classe[1])
                    continue
                _attribut(f, corr, n, v, (prop.get("P_ARTICLE_FREE_DATA_UNIT") or "").strip() or None, notes)
        # Accessoires : un article ou une liste d'accessoires (parttype 13), « necessary » ou proposé au choix.
        f.accessoires_eplan = [((p.get("partnr") or "").strip(), (p.get("necessary") or "0").strip() == "1")
                               for p in _enfants(part, "accessoryposition") if (p.get("partnr") or "").strip()]
        modeles = sorted(_enfants(variante, "functiontemplate"), key=lambda x: _nombre(x.get("pos")) or 0)
        if modeles:
            f.fonctions_eplan = [_modele_eplan(m) for m in modeles]
        if (macro := (a.get("P_ARTICLE_MACRO") or "").strip()):
            f.macro_3d = PurePosixPath(macro.replace("\\", "/")).name or None
        fiches.append(f)
    return fiches, notes


def _modele_eplan(m: ET.Element) -> ModeleEplan:
    """`functiontemplate` → ModeleEplan. Plusieurs borniers d'un appareil répètent les mêmes numéros (`1`, `2`, `3` sur
    X1, X2, X3 d'une alimentation) : la désignation complète du point, comme EPLAN, préfixe le bornier (`X1:1`)."""
    bornier = (m.get("terminalNr") or "").strip() or None
    marquages = [x for x in re.split(r"[\s¶]+", m.get("connectionDesignation") or "") if x]
    return ModeleEplan("/".join((m.get(k) or "").strip() for k in ("functiondefcategory", "functiondefgroup", "functiondefid")),
                       [f"{bornier}:{x}" if bornier else x for x in marquages],
                       (m.get("connectiondescription") or "").strip() or None, bornier)


def raccordements_macro_3d(racine: ET.Element) -> dict[str, tuple[float, float, float]]:
    """Modèle de points de connexion (Anschlussbild) d'une macro 3D d'EPLAN Pro Panel (`.ema`, racine `EplanPxfRoot`) :
    désignation complète du point (`X1:1`, bornier `P35563` et désignation `P35550`) → (x, y, z) de la propriété
    `P35551`, `P35552`, `P35553`, en mm, dans le repère de l'article d'EPLAN (origine au coin bas gauche de la face de
    montage, x vers la droite, y vers le haut, z vers l'avant)."""
    points: dict[str, tuple[float, float, float]] = {}
    for e in racine.iter():
        a = e.attrib
        if "P35550" not in a or _local(e.tag) != "P11":
            continue
        designation = (a.get("P35550") or "").strip()
        xyz = tuple(_nombre(a.get(k)) for k in ("P35551", "P35552", "P35553"))
        if not designation or any(v is None or not math.isfinite(v) for v in xyz):
            continue
        bornier = (a.get("P35563") or "").strip()
        points.setdefault(f"{bornier}:{designation}" if bornier else designation, xyz)  # type: ignore[arg-type]
    return points


def _lire_macros_3d(fiches: list[Fiche], archive: _Archive, nom: str, notes: list[Constat]) -> set[str]:
    """Points de raccordement des macros 3D (`.ema`) que visent les fiches (nom de fichier, sans tenir compte du dossier
    ni de la casse) ; noms des entrées lues."""
    voulues = {f.macro_3d.casefold() for f in fiches if f.macro_3d}
    entrees = {PurePosixPath(e.nom.replace("\\", "/")).name.casefold(): e for e in archive.entrees
               if not e.dossier and e.nom.lower().endswith(".ema")}
    noms: list[str] = []
    total = 0
    for n in sorted(voulues):
        if n in entrees and entrees[n].taille <= TAILLE_MAX_XML and total + entrees[n].taille <= TOTAL_MAX:
            noms.append(entrees[n].nom)
            total += entrees[n].taille
    if not noms:
        return set()
    contenus = archive.lire(noms, TAILLE_MAX_XML)
    lues: dict[str, dict[str, tuple[float, float, float]]] = {}
    for n in noms:
        contenu = contenus.get(n, b"")
        if len(contenu) > TAILLE_MAX_XML:
            continue
        try:
            lues[PurePosixPath(n.replace("\\", "/")).name.casefold()] = raccordements_macro_3d(lire_xml(contenu, f"{nom}:{n}"))
        except ErreurCatalogue as exc:
            notes.append(_note(Gravite.AVERTISSEMENT, "macro", exc.args[0] if exc.args else n, n))
    for f in fiches:
        if f.macro_3d and (points := lues.get(f.macro_3d.casefold())):
            f.raccordements = points
    return set(noms)


def resoudre_accessoires(fiches: list[Fiche], listes: dict[str, list[str]], notes: list[Constat]) -> None:
    """Accessoires EPLAN des fiches → articles du catalogue lu (par `P_ARTICLE_PARTNR`). Seuls les accessoires
    **nécessaires** (`necessary="1"`, qu'EPLAN ajoute d'office) sont repris : la bibliothèque compte les
    accessoires d'un article dans la nomenclature, alors qu'EPLAN propose les autres au choix."""
    par_partnr = {f.partnr: f for f in fiches if f.partnr}
    for f in fiches:
        facultatifs = [nom for nom, necessaire in f.accessoires_eplan if not necessaire]
        absents: list[str] = []
        for nom, necessaire in f.accessoires_eplan:
            if not necessaire:
                continue
            for partnr in listes.get(nom, [nom]):
                if (cible := par_partnr.get(partnr)) is None:
                    absents.append(partnr)
                elif cible is not f and (cible.fabricant, cible.reference) not in f.accessoires:
                    f.accessoires.append((cible.fabricant, cible.reference))
        cle = f"{f.fabricant}:{f.reference}"
        if facultatifs:
            n = sum(len(listes.get(x, [x])) for x in facultatifs)
            notes.append(_note(Gravite.INFO, "accessoires", msg("catalogue.accessoires_facultatifs", n=n,
                                                                 liste=", ".join(facultatifs)), cle))
        if absents:
            notes.append(_note(Gravite.AVERTISSEMENT, "accessoires", msg("catalogue.accessoires_absents",
                                                                         liste=", ".join(absents)), cle))


# --- Lecture d'un fichier de catalogue -------------------------------------------------------------


def lire_catalogue(donnees: bytes, nom: str, format: str | None, corr: Correspondance, defaut: str
                   ) -> tuple[str, list[Fiche], list[Constat]]:
    """(format, fiches, constats) d'un fichier BMEcat, EDZ ou XML de la gestion des articles d'EPLAN.
    Sans `format`, il est reconnu au contenu (archive zip ou 7-Zip → EDZ, racine `BMECAT` ou `partsmanagement`).
    Un zip qui enveloppe l'EDZ (paquet CADENAS PARTcommunity) est ouvert : voir `deballer_paquet`."""
    if format is not None and format not in FORMATS:
        raise ErreurCatalogue(msg("catalogue.lire_catalogue.2", format=format, liste=', '.join(FORMATS)))
    if genre_archive(donnees) is not None:
        if format == "bmecat":
            raise ErreurCatalogue(msg("catalogue.lire_catalogue.3", nom=nom))
        paquet = nom
        donnees, nom, steps = deballer_paquet(donnees, nom)
        notes: list[Constat] = []
        if nom != paquet:
            notes.append(_note(Gravite.INFO, "paquet", msg("catalogue.paquet", paquet=paquet, nom=nom)))
        if steps:
            notes.append(_note(Gravite.INFO, "paquet", msg("catalogue.paquet_step", liste=", ".join(steps))))
        if genre_archive(donnees) is None:
            raise ErreurCatalogue(msg("catalogue.lire_catalogue.4", nom=nom))
        archive = _Archive(donnees)
        entrees, ignorees = lire_archive(donnees, archive)
        fiches: list[Fiche] = []
        listes: dict[str, list[str]] = {}
        lus = 0
        for nom_entree, contenu in entrees:
            racine = lire_xml(contenu, f"{nom}:{nom_entree}")
            if _local(racine.tag) != "partsmanagement":
                ignorees.append(nom_entree)
                continue
            listes |= listes_accessoires(racine)
            if not _enfants(racine, "part"):
                continue  # listes d'accessoires, fabricant (`address`), définitions de propriétés : lus pour rien d'autre
            lus += 1
            f, n = lire_partsmanagement(racine, corr, defaut, f"EDZ {nom_entree}")
            fiches += f
            notes += n
        if not lus:
            raise ErreurCatalogue(msg("catalogue.lire_catalogue.4", nom=nom))
        resoudre_accessoires(fiches, listes, notes)
        images, refusees = images_archive(donnees, archive)
        utilisees: set[str] = set()
        utilisees |= _lire_macros_3d(fiches, archive, nom, notes)
        for f in fiches:
            if f.image and (trouvee := images.get(PurePosixPath(f.image.replace("\\", "/")).name.casefold())):
                fichier = PurePosixPath(trouvee[0].replace("\\", "/"))
                ext = extension_image(trouvee[1]) or fichier.suffix
                if fichier.suffix.lower() != ext and not (ext == ".jpg" and fichier.suffix.lower() == ".jpeg"):
                    fichier = fichier.with_suffix(ext)
                f.image_fichier = (fichier.name, trouvee[1])
                utilisees.add(trouvee[0])
        ignorees = [x for x in ignorees if x not in utilisees and x not in refusees]
        if refusees:
            notes.append(_note(Gravite.AVERTISSEMENT, "image", msg("catalogue.images_refusees", n=len(refusees),
                                                                    liste=", ".join(refusees[:5]))))
        if ignorees:
            ext = sorted({PurePosixPath(x).suffix.lower() or "(sans extension)" for x in ignorees})
            notes.append(_note(Gravite.INFO, "archive", msg("catalogue.lire_catalogue.5", n=len(ignorees), liste=', '.join(ext))))
        return "edz", fiches, notes
    racine = lire_xml(donnees, nom)
    genre = _local(racine.tag)
    if genre == "BMECAT" and format in (None, "bmecat"):
        return "bmecat", *lire_bmecat(racine, corr, defaut)
    if genre == "partsmanagement" and format in (None, "edz"):
        fiches, notes = lire_partsmanagement(racine, corr, defaut, nom)
        resoudre_accessoires(fiches, listes_accessoires(racine), notes)
        return "edz", fiches, notes
    attendu = {"bmecat": "BMECAT", "edz": "partsmanagement ou archive EDZ"}.get(format or "", "BMECAT, partsmanagement ou archive EDZ")
    raise ErreurCatalogue(msg("catalogue.lire_catalogue", nom=nom, genre=genre, attendu=attendu))


# --- Rapprochement et fusion -----------------------------------------------------------------------


@dataclass
class Champ:
    chemin: str
    """`designation.de`, `attributs.In`, `offres.grossiste`, `dimensions`, `fonctions`…"""
    avant: Any
    apres: Any
    sort: str
    """`complete` (vide, rempli), `modifie` (valeur du dernier import, mise à jour), `remplace` (saisi à la main,
    remplacé : `--remplacer`), `conflit` (saisi à la main, gardé)."""


@dataclass
class LigneImport:
    cle: str
    etat: str
    champs: list[Champ] = field(default_factory=list)
    fichier: Path | None = None
    """`ailleurs` : le fichier qui définit l'article."""


@dataclass
class RapportImport:
    format: str
    fichier: Path
    """Fichier d'articles produit (ou qui le serait, en simulation)."""
    lignes: list[LigneImport] = field(default_factory=list)
    constats: list[Constat] = field(default_factory=list)
    fabricants: list[str] = field(default_factory=list)
    """Fabricants ajoutés au fichier."""
    fournisseurs: list[str] = field(default_factory=list)
    images: list[str] = field(default_factory=list)
    """Images d'article copiées de l'archive EDZ (chemins dans le profil ; en simulation, ceux qui le seraient)."""
    ecrit: bool = False

    def compte(self) -> dict[str, int]:
        return {e: sum(1 for x in self.lignes if x.etat == e) for e in ETATS}


def code_depuis_nom(nom: str) -> str:
    """Code de fabricant tiré d'un nom : `Phoenix Contact GmbH` → `phoenix-contact-gmbh`."""
    t = unicodedata.normalize("NFKD", nom).encode("ascii", "ignore").decode().lower()
    t = re.sub(r"[^a-z0-9_.]+", "-", t).strip("-._")
    return t or "fabricant"


def _grandeur(texte: str) -> str:
    return str(Grandeur.model_validate(texte))


def _a_plat(a: dict[str, Any]) -> dict[str, Any]:
    """Champs d'un article (forme YAML) que l'import alimente, à plat : chemin → valeur."""
    r: dict[str, Any] = {}
    for langue, t in (a.get("designation") or {}).items():
        r[f"designation.{langue}"] = t
    for k in ("notes", "classe_etim", "classe_eclass", "categorie", "image", "fiche_technique", "dimensions",
              "degagements"):
        if a.get(k):
            r[k] = a[k]
    for nom, v in (a.get("attributs") or {}).items():
        r[f"attributs.{nom}"] = _grandeur(v) if isinstance(v, str) else str(Grandeur.model_validate(v))
    if (g := (a.get("identifiants") or {}).get("gtin")):
        r["identifiants.gtin"] = g
    for o in a.get("offres") or []:
        r[f"offres.{o['fournisseur']}"] = o
    for k in ("fonctions", "accessoires"):
        if a.get(k):
            r[k] = a[k]
    return r


def _poser(a: dict[str, Any], chemin: str, valeur: Any) -> None:
    tete, _, queue = chemin.partition(".")
    if tete in ("designation", "attributs", "identifiants"):
        a.setdefault(tete, {})[queue] = valeur
    elif tete == "offres":
        a["offres"] = [o for o in a.get("offres") or [] if o["fournisseur"] != queue] + [valeur]
    else:
        a[tete] = valeur


def article_yaml(a: Article) -> dict[str, Any]:
    """Forme YAML d'un article : champs par défaut omis, attributs écrits comme on les saisit (`24 V DC`)."""
    d = a.model_dump(mode="json", exclude_defaults=True)
    if "modele_3d" in d:  # champs calculés à la lecture du fichier : jamais écrits
        from tableau.bibliotheque.schema import CHAMPS_CALCULES_3D

        d["modele_3d"] = {k: v for k, v in d["modele_3d"].items() if k not in CHAMPS_CALCULES_3D}
    d.setdefault("designation", {})
    d.setdefault("categorie", a.categorie)
    if a.attributs:
        d["attributs"] = {k: (str(g) if Grandeur.model_validate(str(g)) == g else g.model_dump(exclude_none=True))
                          for k, g in a.attributs.items()}
    ordre = list(Article.model_fields)
    return {k: d[k] for k in sorted(d, key=ordre.index)}


class _Referentiel:
    """Fabricants ou fournisseurs du profil, et ceux que l'import ajoute."""

    def __init__(self, connus: list[Fabricant], table: dict[str, str], genre: type[Fabricant]) -> None:
        self.connus = {f.code: f for f in connus}
        self.table = {k.casefold(): v for k, v in table.items()}
        self.genre = genre
        self.ajoutes: dict[str, Fabricant] = {}

    def code(self, nom: str) -> str:
        cle = nom.strip().casefold()
        if cle in self.table:
            return self.table[cle]
        for f in [*self.connus.values(), *self.ajoutes.values()]:
            if cle in {f.code.casefold(), f.nom.casefold(), (f.code_court or "").casefold()}:
                return f.code
        code = code_depuis_nom(nom)
        self.ajoutes[code] = self.genre(code=code, nom=nom.strip())
        return code


TYPES_EPLAN: dict[str, str] = {"100": "borne", "700": "alimentation"}
"""Correspondances par défaut du noyau : catégorie EPLAN de définition de fonction (`catégorie`, ou plus précis
`catégorie/groupe`, `catégorie/groupe/id`) → **type** de fonction ; la définition retenue est celle du profil de ce
type dont les points logiques reçoivent le plus de points de l'article (à égalité, la première). La table de
correspondance du profil (`fonctions`, définition EPLAN exacte → code de définition) reste prioritaire. Relevé sur
des EDZ réels : 100/8/1 borne de passage, 100/8/3 borne de terre (WAGO 2002-1301, -1307) ; 700/99/1 alimentation
(WAGO 2787-2144)."""
CATEGORIE_POINT_APPAREIL = "1302"
"""Point de connexion d'appareil d'EPLAN (Geräteanschlusspunkt) : un `functiontemplate` par point, rattaché à une
autre fonction de l'appareil (voir `fonctions_depuis_eplan`)."""
_ALIAS_POINTS = ({"l", "l1"}, {"n"}, {"pe", "gnye"}, {"+", "plus", "dc+", "l+", "+24v", "24v", "v+", "+v", "+ub"},
                 {"-", "moins", "dc-", "m", "0v", "gnd", "v-", "-v", "-ub"})
"""Descriptions de point (`connectiondescription` d'EPLAN) équivalentes, comparées au nom et au rôle de conducteur des
points logiques : `DC+` va au point `plus`, `L` au point de rôle `L1`."""


def _cle_point(texte: str | None) -> str:
    return unicodedata.normalize("NFKC", texte or "").replace("\u2212", "-").replace(" ", "").casefold()


def point_decrit(description: str | None, points: list[tuple[str, str | None]]) -> str | None:
    """Point logique (`nom`, `conducteur`) que désigne une description de point (`L`, `N`, `PE`, `DC+`, `+`, `M`…) :
    même nom ou même rôle de conducteur, aux équivalences de `_ALIAS_POINTS` près ; None si aucun."""
    d = _cle_point(description)
    if not d:
        return None
    noms = next((g for g in _ALIAS_POINTS if d in g), {d})
    return next((nom for nom, role in points if _cle_point(nom) in noms or (role and _cle_point(role) in noms)), None)


def _type_eplan(definition: str) -> str | None:
    parties = definition.split("/")
    return next((TYPES_EPLAN[c] for n in range(len(parties), 0, -1) if (c := "/".join(parties[:n])) in TYPES_EPLAN), None)


def fonctions_depuis_eplan(modeles: list[ModeleEplan], corr: Correspondance, definitions: dict, notes: list[Constat],
                           cle: str) -> list[dict[str, Any]]:
    """Modèle de fonctions EPLAN d'un article → fonctions du modèle de fonctions (forme `GabaritFonction`).

    * définition : celle de la table de correspondance du profil, sinon une définition du profil du type que donne
      `TYPES_EPLAN` ; sans l'une ni l'autre, la fonction est laissée de côté (avertissement), les autres restent ;
    * une fonction qui a ses désignations (`connectionDesignation`) les donne aux points logiques dans l'ordre ;
    * les **points de connexion d'appareil** (catégorie 1302, sauf correspondance explicite) vont, par leur
      description, aux points logiques de la fonction qui n'a pas de désignations propres (l'alimentation 700 d'une
      alimentation sur rail : `L`, `N`, `PE`, `DC+`, `DC-`) ; plusieurs points peuvent aller au même point logique
      (deux `DC+`), comme dans EPLAN ;
    * les points d'appareil restants (`DI+`, `DO-`…) vont sur une fonction boîte noire de l'appareil (la première
      définition `boite_noire` sans points logiques du profil), nommée d'après leur bornier (`X3`) : dessinés en
      points de connexion d'appareil d'une boîte noire, comme dans EPLAN.
    """
    par_type: dict[str, list[Any]] = {}
    for d in definitions.values():
        par_type.setdefault(str(getattr(d.type, "value", d.type)), []).append(d)
    boite = next((d for d in par_type.get("boite_noire", []) if not d.points_logiques), None)
    appareil: list[tuple[str, str | None, str | None]] = []
    """Points de connexion d'appareil : (désignation complète, description, bornier)."""
    retenues: list[dict[str, Any]] = []
    for m in modeles:
        code = corr.fonctions.get(m.definition)
        if code is None and m.definition.split("/")[0] == CATEGORIE_POINT_APPAREIL:
            appareil += [(x, m.description, m.bornier) for x in m.marquages]
            continue
        if code is not None:
            if (d := definitions.get(code)) is None:
                notes.append(_note(Gravite.AVERTISSEMENT, "fonctions", msg("catalogue.fonction_absente",
                                                                          definition=m.definition, code=code), cle))
                continue
            candidates = [d]
        else:
            candidates = par_type.get(_type_eplan(m.definition) or "", [])
            if not candidates:
                notes.append(_note(Gravite.AVERTISSEMENT, "fonctions", msg("catalogue.fonction_sans_correspondance",
                                                                          definition=m.definition), cle))
                continue
        if m.marquages:
            d = candidates[0]
            logiques = [p.nom for p in d.points_logiques]
            if logiques and len(m.marquages) != len(logiques):
                notes.append(_note(Gravite.AVERTISSEMENT, "fonctions", msg(
                    "catalogue.fonction_points", definition=m.definition, n=len(m.marquages), m=len(logiques), code=d.code), cle))
                continue
            retenues.append({"d": d, "points": [(x, logiques[i] if logiques else x) for i, x in enumerate(m.marquages)]})
        else:
            retenues.append({"d": None, "candidates": candidates, "points": []})
    restants = list(appareil)
    for x in retenues:
        if x["d"] is not None:
            continue
        meilleure, rattaches = None, []
        for d in x["candidates"]:
            if not d.points_logiques:
                continue
            logiques = [(p.nom, p.conducteur) for p in d.points_logiques]
            trouves = [(m, p) for m, desc, _ in restants if (p := point_decrit(desc, logiques))]
            if len(trouves) > len(rattaches):
                meilleure, rattaches = d, trouves
        if meilleure is not None:
            x["d"], x["points"] = meilleure, rattaches
            pris = {m for m, _ in rattaches}
            restants = [p for p in restants if p[0] not in pris]
        elif not x["candidates"][0].points_logiques or not restants or boite is None:
            x["d"] = x["candidates"][0]
        else:  # aucun point d'appareil ne va à ses points logiques : la fonction est la boîte noire de l'appareil
            x["d"] = boite
    if restants:
        cible = next((x for x in retenues if not x["d"].points_logiques), None)
        if cible is None and boite is not None:
            borniers = {b for _, _, b in restants}
            cible = {"d": boite, "points": [], "nom": borniers.pop() if len(borniers) == 1 and None not in borniers else None}
            retenues.append(cible)
        if cible is None:
            notes.append(_note(Gravite.AVERTISSEMENT, "fonctions", msg(
                "catalogue.points_appareil", liste=", ".join(m for m, _, _ in restants)), cle))
        else:
            # Point de la boîte noire : la description du point (`DI+`) quand elle le distingue, sinon sa désignation
            # (deux points de même point logique seraient reliés dans l'appareil).
            descriptions = Counter(desc for _, desc, _ in restants)
            cible["points"] += [(m, desc if desc and descriptions[desc] == 1 else m) for m, desc, _ in restants]
    fonctions: list[dict[str, Any]] = []
    for x in retenues:
        d = x["d"]
        nom = x.get("nom") or d.code
        if any(f["nom"] == nom for f in fonctions):
            nom = f"{nom}-{len(fonctions) + 1}"
        fonctions.append({"definition": d.code, "nom": nom, **({"principale": True} if not fonctions else {}),
                          "points": [{"marquage": m, "point": p} for m, p in x["points"]]})
    return fonctions


def _raccordements_article(f: Fiche, notes: list[Constat], cle: str) -> dict[str, dict[str, float]]:
    """Points de la macro 3D → `dimensions.raccordements` (x depuis la gauche, y depuis le bas, z en retrait de la face
    avant : profondeur − z d'EPLAN). Un point hors de la boîte de l'article (repère inattendu) : aucun n'est repris."""
    L, H, P = (f.dimensions[k] for k in ("largeur", "hauteur", "profondeur"))
    marge = 0.5
    if any(not (-marge <= x <= L + marge and -marge <= y <= H + marge and -marge <= z <= P + marge)
           for x, y, z in f.raccordements.values()):
        notes.append(_note(Gravite.AVERTISSEMENT, "raccordements", msg("catalogue.raccordements_hors", macro=f.macro_3d), cle))
        return {}
    notes.append(_note(Gravite.INFO, "raccordements", msg("catalogue.raccordements", n=len(f.raccordements), macro=f.macro_3d), cle))
    return {m: {"x": round(min(max(x, 0), L), 2), "y": round(min(max(y, 0), H), 2), "z": round(min(max(P - z, 0), P), 2)}
            for m, (x, y, z) in f.raccordements.items()}


def _fiche_vers_champs(f: Fiche, corr: Correspondance, fabricants: _Referentiel, fournisseurs: _Referentiel,
                       definitions: dict, notes: list[Constat]) -> tuple[str, dict[str, Any]]:
    """(clé, champs à plat) d'une fiche du catalogue."""
    fab = fabricants.code(f.fabricant)
    cle = f"{fab}:{f.reference}"
    r: dict[str, Any] = {f"designation.{k}": v for k, v in f.designation.items()}
    if not f.designation:
        notes.append(_note(Gravite.AVERTISSEMENT, "designation", msg("catalogue.fiche_vers_champs"), cle))
    for k in ("notes", "classe_etim", "classe_eclass", "image", "fiche_technique"):
        if (v := getattr(f, k)) is not None:
            r[k] = v
    categorie = (corr.categorie("etim", f.classe_etim) or corr.categorie("eclass", f.classe_eclass)
                 or corr.categorie("eplan", f.groupe_eplan))
    if categorie:
        r["categorie"] = categorie
    for nom, v in f.attributs.items():
        r[f"attributs.{nom}"] = _grandeur(v)
    if f.dimensions:
        if all(f.dimensions.get(d) for d in ("largeur", "hauteur", "profondeur")):
            dims: dict[str, Any] = dict(f.dimensions)
            if f.raccordements and (rac := _raccordements_article(f, notes, cle)):
                dims["raccordements"] = rac
            r["dimensions"] = Dimensions(**dims).model_dump(mode="json", exclude_none=True)
        else:
            notes.append(_note(Gravite.INFO, "dimension", msg("catalogue.fiche_vers_champs.2", liste=', '.join(sorted(f.dimensions))), cle))
    if f.degagements:
        r["degagements"] = Degagements(**f.degagements).model_dump(mode="json", exclude_defaults=True)
    if f.gtin:
        g = normaliser_identifiant(GTIN, f.gtin)
        if gtin_valide(g):
            r["identifiants.gtin"] = g
        else:
            notes.append(_note(Gravite.AVERTISSEMENT, "gtin", msg("catalogue.fiche_vers_champs.3", gtin=f.gtin), cle))
    if f.offre:
        o = {**f.offre, "fournisseur": fournisseurs.code(f.offre["fournisseur"])}
        r[f"offres.{o['fournisseur']}"] = Offre(**o).model_dump(mode="json", exclude_defaults=True)
    if f.accessoires:
        r["accessoires"] = [{"article": f"{fabricants.code(fab)}:{ref}"} for fab, ref in f.accessoires]
    if f.fonctions_eplan:
        fonctions = fonctions_depuis_eplan(f.fonctions_eplan, corr, definitions, notes, cle)
        if fonctions:
            r["fonctions"] = [GabaritFonction(**x).model_dump(mode="json", exclude_defaults=True) for x in fonctions]
    return cle, r


def chemin_sortie(dossier_profil: str | Path, fichier: str | Path, sortie: str | None = None) -> Path:
    nom = sortie or code_depuis_nom(Path(fichier).stem)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.\-]*", nom.removesuffix(".yaml")):
        raise ErreurCatalogue(msg("catalogue.chemin_sortie", nom=nom))
    return Path(dossier_profil) / DOSSIER / SOUS_DOSSIER / (nom.removesuffix(".yaml") + ".yaml")


def importer_catalogue(dossier_profil: str | Path, fichier: str | Path, format: str | None = None,
                       categories: str | Path | None = None, simuler: bool = False, remplacer: bool = False,
                       sortie: str | None = None) -> RapportImport:
    """Importe un catalogue dans la bibliothèque du profil sur disque (fichier `bibliotheque/catalogues/<nom>.yaml`).

    **Règle de fusion**, champ par champ (désignation par langue, attribut par nom, offre par fournisseur,
    GTIN, dimensions, dégagements, image, fiche technique, classes, catégorie, notes, modèle de fonctions) ;
    un champ que le catalogue ne donne pas n'est jamais touché :

    * article absent de la bibliothèque : **nouveau**, écrit dans le fichier d'import ;
    * article du fichier d'import : un champ vide est complété ; un champ égal à la valeur du dernier import
      (gardée à côté, `<nom>.import.json`) est mis à jour ; un champ qui en diffère a été **saisi à la main** :
      il est gardé et signalé en conflit, sauf avec `remplacer` ;
    * article défini dans un autre fichier (saisi à la main) : **jamais réécrit** (l'import n'écrit que son
      fichier) ; ses différences sont rapportées (`ailleurs`), à reporter à la main ou en y déplaçant l'article.

    Les fabricants et fournisseurs inconnus sont ajoutés au fichier (code tiré du nom, ou donné par la table
    de correspondance). Rien n'est supprimé : un article du fichier absent du catalogue reste.
    """
    from tableau.profil import lire_profil

    fichier = Path(fichier)
    corr = lire_correspondance(categories)
    lu = lire_profil(dossier_profil)
    defaut = (lu.profil.organisation.langues or ["fr"])[0]
    cible = chemin_sortie(dossier_profil, fichier, sortie)
    try:
        donnees = fichier.read_bytes()
    except OSError as exc:
        raise ErreurCatalogue(msg("catalogue.importer_catalogue", fichier=fichier, exc=exc)) from None
    genre, fiches, notes = lire_catalogue(donnees, fichier.name, format, corr, defaut)

    biblio = lire_bibliotheque(dossier_profil)
    b = biblio.bibliotheque if biblio else Bibliotheque()
    origines = biblio.origines if biblio else {}
    propre = Bibliotheque()
    if cible.is_file():
        try:
            propre = Bibliotheque.model_validate(yaml.safe_load(cible.read_text(encoding="utf-8")) or {})
        except (yaml.YAMLError, ValidationError) as exc:
            raise ErreurCatalogue(msg("catalogue.importer_catalogue.3", cible=cible, exc=exc)) from None
    chemin_base = cible.with_name(cible.stem + SUFFIXE_BASE)
    base: dict[str, dict[str, Any]] = {}
    if chemin_base.is_file():
        try:
            base = json.loads(chemin_base.read_text(encoding="utf-8")).get("articles", {})
        except (ValueError, AttributeError):
            notes.append(_note(Gravite.AVERTISSEMENT, "base", msg("catalogue.importer_catalogue.5", name=chemin_base.name)))

    fabricants = _Referentiel(list(b.fabricants), corr.fabricants, Fabricant)
    fournisseurs = _Referentiel(list(b.fournisseurs), corr.fabricants, Fournisseur)
    definitions = {d.code: d for d in b.definitions}
    rapport = RapportImport(genre, cible, constats=notes)
    articles_propres = {a.cle: article_yaml(a) for a in propre.articles}
    nouveaux: dict[str, dict[str, Any]] = {}
    base_nouvelle = dict(base)
    vus: set[str] = set()

    images: dict[Path, bytes] = {}
    for f in fiches:
        if f.image_fichier is not None:  # image de l'archive EDZ : copiée dans le profil, l'article la désigne
            nom_image, octets = f.image_fichier
            relatif = f"{SOUS_DOSSIER_IMAGES}/{cible.stem}/{nom_image}"
            images[Path(dossier_profil) / DOSSIER / relatif] = octets
            f.image = relatif
        try:
            cle, catalogue = _fiche_vers_champs(f, corr, fabricants, fournisseurs, definitions, notes)
        except ValidationError as exc:  # une valeur du fichier hors des bornes du modèle : l'article seul est refusé
            notes.append(_note(Gravite.ERREUR, "article", msg("catalogue.importer_catalogue.8", msg=exc.errors()[0]['msg']),
                               f"{f.fabricant}:{f.reference}"))
            continue
        if cle in vus:
            notes.append(_note(Gravite.AVERTISSEMENT, "doublon", msg("catalogue.importer_catalogue.4"), cle))
            continue
        vus.add(cle)
        existant = b.article(cle)
        dans_fichier = cle in articles_propres
        ailleurs = existant is not None and not dans_fichier
        if existant is None and not dans_fichier:
            fab, _, ref = cle.partition(":")
            article = {"fabricant": fab, "reference": ref, "designation": {}, "categorie": ""}
            for chemin, v in catalogue.items():
                _poser(article, chemin, v)
            if "categorie" not in catalogue:
                notes.append(_note(Gravite.AVERTISSEMENT, "categorie", msg("catalogue.importer_catalogue.6", valeur=f.classe_etim or f.classe_eclass or f.groupe_eplan or msg("refus.commun.aucune")), cle))
            try:
                nouveaux[cle] = article_yaml(Article.model_validate(article))
            except ValidationError as exc:
                notes.append(_note(Gravite.ERREUR, "article", msg("catalogue.importer_catalogue.8", msg=exc.errors()[0]['msg']), cle))
                continue
            rapport.lignes.append(LigneImport(cle, "nouveau", [Champ(c, None, v, "complete") for c, v in catalogue.items()]))
            base_nouvelle[cle] = catalogue
            continue
        actuel = articles_propres[cle] if dans_fichier else article_yaml(existant)
        plat = _a_plat(actuel)
        derniers = base.get(cle, {})
        champs: list[Champ] = []
        for chemin, v in catalogue.items():
            avant = plat.get(chemin)
            if avant == v:
                continue
            if avant is None:
                sort = "complete"
            elif dans_fichier and chemin in derniers and derniers[chemin] == avant:
                sort = "modifie"
            else:
                sort = "remplace" if remplacer and not ailleurs else "conflit"
            champs.append(Champ(chemin, avant, v, sort))
        if ailleurs:
            rapport.lignes.append(LigneImport(cle, "ailleurs" if champs else "inchange", champs, origines.get(f"article {cle}")))
            continue
        nouveau = json.loads(json.dumps(actuel))
        for c in champs:
            if c.sort != "conflit":
                _poser(nouveau, c.chemin, c.apres)
        try:
            articles_propres[cle] = article_yaml(Article.model_validate(nouveau))
        except ValidationError as exc:
            notes.append(_note(Gravite.ERREUR, "article", msg("catalogue.importer_catalogue.7", msg=exc.errors()[0]['msg']), cle))
            continue
        etat = ("conflit" if any(c.sort == "conflit" for c in champs) else
                "modifie" if champs else "inchange")
        rapport.lignes.append(LigneImport(cle, etat, champs))
        base_nouvelle[cle] = catalogue

    absents = [c for c in articles_propres if c not in vus]
    if absents:
        notes.append(_note(Gravite.INFO, "absent", msg("catalogue.importer_catalogue.2", n=len(absents))))
    rapport.fabricants = sorted(fabricants.ajoutes)
    rapport.fournisseurs = sorted(fournisseurs.ajoutes)
    rapport.images = sorted(str(c) for c in images)
    if images:
        notes.append(_note(Gravite.INFO, "image", msg("catalogue.images_importees", n=len(images),
                                                       dossier=f"{DOSSIER}/{SOUS_DOSSIER_IMAGES}/{cible.stem}")))

    if simuler:
        return rapport
    contenu: dict[str, Any] = {}
    fabs = [*propre.fabricants, *fabricants.ajoutes.values()]
    fours = [*propre.fournisseurs, *fournisseurs.ajoutes.values()]
    if fabs:
        contenu["fabricants"] = [x.model_dump(mode="json", exclude_none=True) for x in fabs]
    if fours:
        contenu["fournisseurs"] = [x.model_dump(mode="json", exclude_none=True) for x in fours]
    contenu["articles"] = [*articles_propres.values(), *nouveaux.values()]
    entete = (f"# Articles importés du catalogue {fichier.name} ({genre}) par `tableau biblio importer`.\n"
              "# Relire, compléter (catégorie, fixation, modèle de fonctions…), vérifier (`tableau profil verifier`),\n"
              "# puis charger. Un champ corrigé ici est gardé aux imports suivants (conflit signalé) ;\n"
              f"# `{chemin_base.name}` garde les valeurs du dernier import, ne pas le modifier.\n")
    cible.parent.mkdir(parents=True, exist_ok=True)
    for chemin, octets in images.items():
        chemin.parent.mkdir(parents=True, exist_ok=True)
        chemin.write_bytes(octets)
    cible.write_text(entete + texte_yaml(contenu), encoding="utf-8")
    chemin_base.write_text(json.dumps({"source": fichier.name, "format": genre, "articles": base_nouvelle},
                                      ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    rapport.ecrit = True
    return rapport


__all__ = ["Correspondance", "ErreurCatalogue", "Fiche", "LigneImport", "RapportImport", "article_yaml", "chemin_sortie",
           "code_depuis_nom", "deballer_paquet", "extension_image", "genre_archive", "images_archive", "importer_catalogue", "lire_archive", "lire_catalogue", "lire_correspondance", "lire_xml",
           "listes_accessoires", "resoudre_accessoires"]


SORTIE_ARTICLES_CREES = "articles-crees"
"""Fichier où « créer l'article » d'un câble du schéma écrit par défaut : `bibliotheque/catalogues/articles-crees.yaml`."""


def ecrire_article(dossier_profil: str | Path, article: Article, sortie: str | None = None, remplacer: bool = False,
                   simuler: bool = False) -> Path:
    """Écrit un article créé depuis le projet (« Artikel erzeugen » d'EPLAN : câble confectionné tiré du schéma) dans un
    fichier d'articles du profil, comme l'import de catalogues (`bibliotheque/catalogues/<sortie>.yaml`), à vérifier et
    charger ensuite (`tableau profil verifier`, `tableau profil charger`). Un article déjà dans ce fichier n'est remplacé
    qu'avec `remplacer` ; un article défini dans un autre fichier du profil n'est jamais réécrit. Le fabricant et les
    articles des fiches doivent être connus du profil."""
    cible = chemin_sortie(dossier_profil, sortie or SORTIE_ARTICLES_CREES, sortie or SORTIE_ARTICLES_CREES)
    biblio = lire_bibliotheque(dossier_profil)
    b = biblio.bibliotheque if biblio else Bibliotheque()
    if not any(f.code == article.fabricant for f in b.fabricants):
        raise ErreurCatalogue(msg("catalogue.ecrire_article", fabricant=article.fabricant))
    for x in article.fiches:
        if b.article(x.article) is None:
            raise ErreurCatalogue(msg("catalogue.ecrire_article.4", nom=x.nom, article=x.article))
    propre: dict[str, Any] = {}
    if cible.is_file():
        try:
            propre = yaml.safe_load(cible.read_text(encoding="utf-8")) or {}
            Bibliotheque.model_validate(propre)
        except (yaml.YAMLError, ValidationError) as exc:
            raise ErreurCatalogue(msg("catalogue.ecrire_article.5", cible=cible, exc=exc)) from None
    articles = list(propre.get("articles") or [])
    rang = next((i for i, a in enumerate(articles) if f"{a.get('fabricant')}:{a.get('reference')}" == article.cle), None)
    existant = b.article(article.cle)
    if existant is not None and rang is None:
        ailleurs = biblio.origines.get(f"article {article.cle}") if biblio else None
        raise ErreurCatalogue(msg("catalogue.ecrire_article.2", cle=article.cle, valeur=f' ({ailleurs.name})' if ailleurs else ''))
    if rang is not None and not remplacer:
        raise ErreurCatalogue(msg("catalogue.ecrire_article.3", cle=article.cle, name=cible.name))
    if rang is None:
        articles.append(article_yaml(article))
    else:
        articles[rang] = article_yaml(article)
    propre["articles"] = articles
    if not simuler:
        cible.parent.mkdir(parents=True, exist_ok=True)
        entete = "# Articles créés depuis les projets (« Artikel erzeugen » d'EPLAN) : à relire, vérifier et charger.\n"
        cible.write_text(entete + texte_yaml(propre), encoding="utf-8")
    return cible

