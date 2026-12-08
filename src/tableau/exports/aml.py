"""Export AutomationML (AML) de la configuration automate, comme l'échange d'EPLAN avec les logiciels
d'automate (« Exporter/Importer les données d'automate », format AML).

Le fichier est un document **CAEX 3.0** (AutomationML 2.1) : une `InstanceHierarchy` par projet, et la
structure de l'automate telle qu'EPLAN la hiérarchise :

    InstanceHierarchy (projet)
      InternalElement (station, CPU)
        InternalElement (châssis, rack)
          InternalElement (emplacement, slot)
            InternalElement (carte d'automate : repère, article, adresse de départ, format, CPU)
              ExternalInterface (point de connexion automate : signal, adresse, mnémonique,
                                 texte de fonction, type de données, voie, pôles, et pour un port de
                                 bus : bus, adresse de station, système de bus, réseau physique,
                                 interface de bus, port principal, sens, maître, ordre)
      InternalElement (bus : système, maître, réseaux physiques)
        InternalLink (liaison de bus entre deux ports, nommée par son câble de bus)

La station porte le format d'adresse de sa CPU (réglages par CPU, hérités par les cartes) et le repère de
la CPU ; une carte porte ses noms de CPU (`NomsCPU`, « CPU: Name » d'EPLAN : plusieurs CPU d'une station). La
**topologie de bus** suit les cartes : un élément par bus, et une `InternalLink` par liaison de bus — saisie ou
déduite des lignes du schéma —, dont les extrémités (`RefPartnerSideA`, `RefPartnerSideB`) sont les
identifiants des interfaces des deux ports (CAEX 3.0).

Le **nom de module** d'une carte est son repère complet, unique dans le projet : les noms sont donc uniques par châssis
comme AR APC le demande ; un nom déjà pris sous le même parent serait suffixé `_1`, `_2`… (`nom_module`).

Une carte sans station est écrite sous la racine, une carte sans châssis ni emplacement sous sa station :
l'export garde ce que le projet dit, sans inventer de structure. Les classes de rôle et d'interface sont
celles des bibliothèques de base d'AutomationML, référencées ; ce n'est pas une conformité complète au
livre blanc « AutomationML pour l'échange de données d'automate », mais un fichier CAEX valide et lisible.

**Lecture** (`lire_aml`, pour l'import de `tableau.db.depot_aml`) : le fichier que produit l'export, et les
variantes usuelles de CAEX 2.15 et 3.0 — espace de noms ou non, attributs aux noms français, anglais ou
allemands (`Slot`, `Steckplatz`, `Address`, `Symbol`, `Comment`…), attributs et interfaces hérités d'une
`SystemUnitClass` du fichier (`RefBaseSystemUnitPath`), carte reconnue à ses points ou à sa classe de
rôle (`SupportedRoleClass`, `RoleRequirements`). Les **voies décrites en éléments internes** de la carte
(un `InternalElement` de rôle `Channel`, `IOChannel`, `Kanal`…, ou portant lui-même des attributs de point :
signal, adresse, mnémonique) sont lues comme des points : chaque interface de signal de la voie est un
point (sa désignation est le nom de l'interface), ou la voie elle-même si elle n'en a pas ; les attributs
de la voie complètent ceux de ses interfaces et son nom donne la voie du point. Les **liaisons** (`InternalLink`)
sont relues : leurs extrémités désignent les interfaces des ports, par leur identifiant (CAEX 3.0) ou par
`IdentifiantÉlément:NomInterface` (CAEX 2.15). Bibliothèque standard seulement (`xml.etree`), et
**aucune déclaration DOCTYPE ni entité admise** : ni entité externe résolue, ni expansion d'entités.
"""

from __future__ import annotations

import re
import uuid
import xml.etree.ElementTree as ET
from collections.abc import Mapping
from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from tableau.db.projets import Projet, dans_structure, texte_structure

CAEX = "http://www.dke.de/CAEX"
VERSION_CAEX = "3.0"
VERSION_AML = "AutomationMLStandardVersion 2.1"
ESPACE = uuid.UUID("6f1b0d9a-6d5f-5a3e-9d1f-2b8c7a4e51c0")
"""Espace des identifiants dérivés (station, châssis, emplacement n'ont pas d'identité en base)."""

ROLE_STRUCTURE = "AutomationMLBaseRoleClassLib/AutomationMLBaseRole/Group"
ROLE_CARTE = "AutomationMLBaseRoleClassLib/AutomationMLBaseRole/Resource/ControlEquipment"
INTERFACE_POINT = "AutomationMLInterfaceClassLib/AutomationMLBaseInterface/PortConnector/SignalInterface"


def _ident(*parties: str) -> str:
    return "{" + str(uuid.uuid5(ESPACE, "/".join(parties))) + "}"


def _attribut(parent: ET.Element, nom: str, valeur: Any, type_: str = "xs:string") -> ET.Element | None:
    """Attribut CAEX ; une valeur vide n'est pas écrite (EPLAN n'exporte que les attributs renseignés)."""
    if valeur is None or valeur == "":
        return None
    a = ET.SubElement(parent, "Attribute", {"Name": nom, "AttributeDataType": type_})
    ET.SubElement(a, "Value").text = str(valeur)
    return a


def _element(parent: ET.Element, nom: str, ident: str, role: str) -> ET.Element:
    e = ET.SubElement(parent, "InternalElement", {"ID": ident, "Name": nom})
    ET.SubElement(e, "SupportedRoleClass", {"RefRoleClassPath": role})
    return e


def configuration(session: Session, projet: Projet, structure: str | None = None,
                  station: str | None = None) -> list[dict[str, Any]]:
    """Configuration automate du projet : une entrée par carte (structure, réglages, points), dans l'ordre
    d'adressage (station, châssis, emplacement, repère)."""
    from tableau.db.depot_automates import (
        TYPES_DONNEES,
        boite_automate_de,
        cartes,
        est_cpu,
        est_port_bus,
        noms_cpu,
        points_automate_de,
        poles,
        reglages,
        reglages_port,
        signal,
    )
    from tableau.db.depot_projets import lire_structure
    from tableau.db.nomenclature import texte_langue

    langue = projet.langue
    filtre = lire_structure(structure)
    lignes = []
    for carte in cartes(projet, station):
        if not dans_structure(carte, filtre):
            continue
        b = boite_automate_de(carte)
        article = next((af.article for af in b.articles), None) if b is not None else None
        r = reglages(carte)
        points = []
        for f in points_automate_de(carte):
            sig = signal(f)
            port = reglages_port(f) if est_port_bus(f) else {}
            points.append({"designation": f.designation or f.nom, "repere": f.repere, "signal": sig, "adresse": f.adresse,
                           "mnemonique": f.mnemonique, "texte": texte_langue(f.libelle, langue),
                           "type_donnees": TYPES_DONNEES.get(sig), "voie": (f.proprietes or {}).get("voie"),
                           "bus": f.bus, "adresse_station": f.adresse_station, "id": str(f.id),
                           "poles": poles(f) if len(f.points) > 1 else None, "systeme": port.get("systeme"),
                           "sens": port.get("sens"), "maitre": port.get("maitre") or None,
                           "reseau_physique": port.get("reseau_physique"), "interface": port.get("interface"),
                           "principal": port.get("principal") or None})
        lignes.append({**r, "cpu": est_cpu(carte), "cpus": noms_cpu(carte), "id": str(carte.id), "repere": carte.repere,
                       "identifiant": carte.identifiant,
                       "structure": texte_structure(carte), "libelle": texte_langue(carte.libelle, langue),
                       "article": article.cle if article else None, "reference": article.reference if article else None,
                       "fabricant": article.fabricant.nom if article and article.fabricant else None,
                       "designation": texte_langue(article.designation, langue) if article else None,
                       "points": points})
    return lignes


def arbre_aml(projet: Projet, lignes: list[Mapping[str, Any]], date: datetime | None = None,
              topologie: list[Mapping[str, Any]] | None = None) -> ET.Element:
    """Document CAEX de la configuration (voir le module pour la hiérarchie) ; `topologie` : celle de
    `depot_automates.topologie`, limitée aux ports des cartes écrites."""
    from tableau.db.depot_automates import cpu_de, reglages

    racine = ET.Element("CAEXFile", {"xmlns": CAEX, "SchemaVersion": VERSION_CAEX, "FileName": f"{projet.code}.aml"})
    ET.SubElement(racine, "SuperiorStandardVersion").text = VERSION_AML
    ET.SubElement(racine, "SourceDocumentInformation", {
        "OriginName": "tableau", "OriginID": "tableau", "OriginVersion": _version(),
        "LastWritingDateTime": (date or datetime.now().astimezone()).replace(microsecond=0).isoformat()})
    hierarchie = ET.SubElement(racine, "InstanceHierarchy", {"Name": projet.code})
    ET.SubElement(hierarchie, "Description").text = projet.titre
    parents: dict[tuple[str, ...], ET.Element] = {(): hierarchie}
    ordres = _ordres(topologie)
    for ligne in lignes:
        parent = hierarchie
        chemin: list[str] = []
        for niveau, nom in (("Station", ligne.get("station")), ("Chassis", ligne.get("chassis")),
                            ("Emplacement", ligne.get("emplacement"))):
            if not nom:
                break
            chemin.append(f"{niveau}:{nom}")
            cle = tuple(chemin)
            if cle not in parents:
                e = _element(parent, str(nom), _ident(projet.code, *chemin), ROLE_STRUCTURE)
                _attribut(e, "Type", niveau)
                if niveau == "Station" and (cpu := cpu_de(projet, str(nom))) is not None:
                    _attribut(e, "CPU", cpu.repere)  # réglages par CPU : la station porte le format de sa CPU
                    _attribut(e, "FormatAdresse", reglages(cpu)["format"])
                parents[cle] = e
            parent = parents[cle]
        _carte(parent, ligne, ordres)
    _topologie(hierarchie, projet, topologie or [], {pt["id"] for ligne in lignes for pt in ligne["points"]})
    return racine


def _ordres(topologie: list[Mapping[str, Any]] | None) -> dict[str, int]:
    """Ordre de la station de chaque port sur son bus (id du port → ordre)."""
    return {p["id"]: st["ordre"] for t in topologie or [] for st in t["stations"] if st["ordre"] is not None for p in st["ports"]}


def _topologie(hierarchie: ET.Element, projet: Projet, topologie: list[Mapping[str, Any]], ecrits: set[str]) -> None:
    """Un élément par bus (qui a un maître, un système ou des liaisons) et une `InternalLink` par liaison de bus
    dont les deux ports sont écrits."""
    for t in topologie:
        liaisons = [x for x in t["liaisons"] if x["a_id"] in ecrits and x["b_id"] in ecrits]
        if not t["bus"] or not ({p["id"] for st in t["stations"] for p in st["ports"]} & ecrits):
            continue
        if not (liaisons or t["maitre"] or t["systeme"]):
            continue  # rien à dire du bus que ses ports ne disent déjà
        e = _element(hierarchie, t["bus"], _ident(projet.code, "Bus:" + t["bus"]), ROLE_STRUCTURE)
        _attribut(e, "Type", "Bus")
        _attribut(e, "SystemeBus", t["systeme"])
        _attribut(e, "Maitre", t["maitre"])
        _attribut(e, "ReseauxPhysiques", ";".join(t.get("reseaux_physiques") or ()))
        for x in liaisons:
            ET.SubElement(e, "InternalLink", {"Name": x["cable"] or f"{x['a']} - {x['b']}",
                                              "RefPartnerSideA": "{" + x["a_id"] + "}", "RefPartnerSideB": "{" + x["b_id"] + "}"})


def nom_module(parent: ET.Element, nom: str) -> str:
    """Nom de module unique parmi les éléments frères (AR APC demande des noms de module uniques par châssis) : le
    repère complet de la carte, unique dans le projet ; s'il est déjà pris sous le même parent, suffixé `_1`, `_2`…
    comme EPLAN. L'attribut `Repere` garde le repère tel quel."""
    pris = {x.get("Name") for x in parent if _local(x.tag) == "InternalElement"}
    if nom not in pris:
        return nom
    n = 1
    while f"{nom}_{n}" in pris:
        n += 1
    return f"{nom}_{n}"


def _carte(parent: ET.Element, ligne: Mapping[str, Any], ordres: Mapping[str, int] | None = None) -> ET.Element:
    e = _element(parent, nom_module(parent, ligne["repere"]), "{" + ligne["id"] + "}", ROLE_CARTE)
    _attribut(e, "Repere", ligne["repere"])
    _attribut(e, "Structure", ligne["structure"])
    _attribut(e, "Designation", ligne["libelle"] or ligne["designation"])
    _attribut(e, "Article", ligne["article"])
    _attribut(e, "Reference", ligne["reference"])
    _attribut(e, "Fabricant", ligne["fabricant"])
    _attribut(e, "Station", ligne.get("station"))
    _attribut(e, "Chassis", ligne.get("chassis"))
    _attribut(e, "Emplacement", ligne.get("emplacement"))
    _attribut(e, "AdresseDepart", ligne.get("adresse_depart"), "xs:int")
    _attribut(e, "FormatAdresse", ligne.get("format"))
    _attribut(e, "EstCPU", "true" if ligne.get("cpu") else None, "xs:boolean")
    _attribut(e, "NomsCPU", ";".join(ligne.get("cpus") or ()))
    for pt in ligne["points"]:
        i = ET.SubElement(e, "ExternalInterface", {"ID": "{" + pt["id"] + "}", "Name": pt["designation"],
                                                   "RefBaseClassPath": INTERFACE_POINT})
        _attribut(i, "Repere", pt["repere"])
        _attribut(i, "TypeSignal", pt["signal"])
        _attribut(i, "Adresse", pt["adresse"])
        _attribut(i, "Mnemonique", pt["mnemonique"])
        _attribut(i, "TexteFonction", pt["texte"])
        _attribut(i, "TypeDonnees", pt["type_donnees"])
        _attribut(i, "Voie", pt["voie"])
        _attribut(i, "Bus", pt["bus"])
        _attribut(i, "AdresseStation", pt["adresse_station"])
        _attribut(i, "Poles", ";".join(pt["poles"]) if pt.get("poles") else None)
        _attribut(i, "SystemeBus", pt.get("systeme"))
        _attribut(i, "Sens", pt.get("sens"))
        _attribut(i, "Maitre", "true" if pt.get("maitre") else None, "xs:boolean")
        _attribut(i, "ReseauPhysique", pt.get("reseau_physique"))
        _attribut(i, "InterfaceBus", pt.get("interface"))
        _attribut(i, "PortPrincipal", "true" if pt.get("principal") else None, "xs:boolean")
        _attribut(i, "OrdreStation", (ordres or {}).get(pt["id"]), "xs:int")
    return e


def _version() -> str:
    from importlib.metadata import PackageNotFoundError, version

    try:
        return version("tableau")
    except PackageNotFoundError:  # pragma: no cover (paquet non installé)
        return "0"


def exporter_aml(session: Session, projet: Projet, structure: str | None = None, station: str | None = None,
                 date: datetime | None = None) -> bytes:
    """Fichier AML (CAEX 3.0, utf-8) de la configuration automate du projet ; la topologie compte les liaisons de
    bus saisies et celles déduites des lignes du schéma."""
    from tableau.db.depot_automates import topologie
    from tableau.db.depot_schemas import calculer_schema

    racine = arbre_aml(projet, configuration(session, projet, structure, station), date,
                       topologie(projet, calculer_schema(session, projet)))
    from tableau.exports.xml_projet import nettoyer_arbre

    nettoyer_arbre(racine)
    ET.indent(racine, space="  ")
    return ET.tostring(racine, encoding="utf-8", xml_declaration=True)


def nom_fichier_aml(projet: Projet, structure: str | None = None) -> str:
    import re

    base = f"Automates_{projet.code}" + (f"_{structure}" if structure else "")
    return re.sub(r'[<>:"/\\|?*\x00-\x1f]+', "_", base) + ".aml"


# --- lecture -------------------------------------------------------------------------------------------

TAILLE_MAX = 50 * 1024 * 1024
"""Taille maximale d'un fichier AML lu (octets)."""

ATTRIBUTS_CARTE: dict[str, tuple[str, ...]] = {
    "repere": ("repere", "reperedappareil", "bmk", "betriebsmittelkennzeichen", "devicetag", "referencedesignation"),
    "structure": ("structure",),
    "station": ("station", "cpu", "plc", "automate", "sps"),
    "chassis": ("chassis", "rack", "baugruppentrager"),
    "emplacement": ("emplacement", "slot", "slotnumber", "steckplatz"),
    "adresse_depart": ("adressedepart", "startaddress", "anfangsadresse"),
    "format": ("formatadresse", "addressformat"),
    "article": ("article",),
    "reference": ("reference", "ordernumber", "typenumber", "mlfb", "bestellnummer", "artikelnummer", "partnumber"),
    "fabricant": ("fabricant", "manufacturer", "hersteller"),
    "libelle": ("designation", "description", "bezeichnung"),
    "cpu": ("estcpu", "iscpu", "plciscpu", "spskarteistcpu"),
    "cpus": ("nomscpu", "cpuname", "cpunames", "cpu:name", "cpu:namen"),
}
"""Attributs d'une carte, par nom normalisé (sans accent ni casse, sans espace, `_` ni `-`)."""

ATTRIBUTS_POINT: dict[str, tuple[str, ...]] = {
    "repere": ("repere", "devicetag", "referencedesignation"),
    "signal": ("typesignal", "signaltype", "iotype", "signal"),
    "adresse": ("adresse", "address", "logicaladdress", "operande", "operand"),
    "mnemonique": ("mnemonique", "symbole", "symbol", "symbolname", "symbolischeadresse", "tagname"),
    "texte": ("textefonction", "texte", "commentaire", "comment", "kommentar", "funktionstext", "functiontext", "description"),
    "voie": ("voie", "channel", "channelnumber", "kanal"),
    "bus": ("bus", "network", "subnet", "netz"),
    "adresse_station": ("adressestation", "stationaddress", "nodeaddress", "teilnehmeradresse", "busid"),
    "poles": ("poles", "connectionpoints", "anschlusspunkte"),
    "systeme": ("systemebus", "bussystem", "bussystemtype"),
    "sens": ("sens", "direction", "portdirection", "richtung"),
    "maitre": ("maitre", "master", "ismaster", "busportismaster", "busportistmaster", "logicalnetwork:busportismaster",
               "logischesnetz:busportistmaster"),
    "reseau_physique": ("reseauphysique", "physicalnetwork", "physicalnetworkname", "physicalnetwork:name",
                        "physischesnetz", "physischesnetz:name"),
    "interface": ("interfacebus", "businterface", "businterfacename", "businterface:name", "busschnittstelle",
                  "busschnittstelle:name"),
    "principal": ("portprincipal", "mainbusport", "mainport", "businterface:mainbusport", "hauptanschluss",
                  "busschnittstelle:hauptanschluss"),
}
"""Attributs d'un point de connexion automate (interface externe de la carte)."""

ROLES_VOIE = ("channel", "iochannel", "signalchannel", "kanal", "voie")
"""Classes de rôle d'une voie décrite en élément interne de la carte."""
VRAI = ("true", "1", "oui", "vrai", "yes", "ja", "wahr")
SENS_AML = {"entree": "entree", "input": "entree", "in": "entree", "eingang": "entree",
            "sortie": "sortie", "output": "sortie", "out": "sortie", "ausgang": "sortie"}

NIVEAUX = {"station": "station", "cpu": "station", "plc": "station", "chassis": "chassis", "rack": "chassis",
           "emplacement": "emplacement", "slot": "emplacement"}
"""Valeurs de l'attribut `Type` d'un élément de structure (station, châssis, emplacement)."""

SIGNAUX_AML = {"digitalinput": "DI", "binaryinput": "DI", "di": "DI", "digitaloutput": "DO", "binaryoutput": "DO",
               "do": "DO", "analoginput": "AI", "ai": "AI", "analogoutput": "AO", "ao": "AO", "bus": "bus",
               "alimentation": "alimentation", "power": "alimentation", "powersupply": "alimentation"}
"""Types de signal lus (en plus de ceux du noyau : DI, DO, AI, AO, alimentation, bus)."""

ROLES_CARTE = ("controlequipment", "plc", "controller", "iomodule", "iodevice")


def _norm(texte: str) -> str:
    import unicodedata

    t = unicodedata.normalize("NFD", texte.strip().casefold())
    return "".join(c for c in t if not unicodedata.combining(c) and c not in " _-.")


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def _enfants(e: ET.Element, nom: str) -> list[ET.Element]:
    return [x for x in e if _local(x.tag) == nom]


def _valeur(attribut: ET.Element) -> str | None:
    for nom in ("Value", "DefaultValue"):
        v = next(iter(_enfants(attribut, nom)), None)
        if v is not None and v.text is not None and v.text.strip():
            return v.text.strip()
    return None


def _attributs(e: ET.Element) -> dict[str, str]:
    """Attributs CAEX (premier niveau) de l'élément, par nom normalisé."""
    return {_norm(a.get("Name") or ""): v for a in _enfants(e, "Attribute") if (v := _valeur(a)) is not None}


def _choisir(attributs: Mapping[str, str], noms: Mapping[str, tuple[str, ...]]) -> dict[str, str]:
    lu: dict[str, str] = {}
    for cle, synonymes in noms.items():
        v = next((attributs[s] for s in synonymes if s in attributs), None)
        if v is not None:
            lu[cle] = v
    return lu


def verifier_xml(donnees: bytes, quoi: str = "AML") -> None:
    """Refuse un document qui déclare un DOCTYPE ou une entité (sécurité XML : ni entité externe, ni
    expansion d'entités), et un document mal formé. `quoi` nomme le fichier dans le refus."""
    from xml.parsers import expat

    from tableau.constats import msg
    from tableau.db.depot import ErreurDepot

    def refus(*_args):
        raise ErreurDepot(f"fichier {quoi} refusé : déclaration DOCTYPE ou d'entité (non admise)")

    p = expat.ParserCreate()
    p.StartDoctypeDeclHandler = refus
    p.EntityDeclHandler = refus
    p.ExternalEntityRefHandler = refus
    p.SetParamEntityParsing(expat.XML_PARAM_ENTITY_PARSING_NEVER)
    try:
        p.Parse(donnees, True)
    except expat.ExpatError as exc:
        raise ErreurDepot(f"fichier {quoi} illisible : {exc}") from None
    except (LookupError, ValueError) as exc:  # encodage déclaré inconnu (`encoding="x"`) ou non pris en charge (utf-7)
        raise ErreurDepot(msg("refus.xml.encodage", quoi=quoi, exc=exc)) from None


_DECLARATION_ENCODAGE = re.compile(r"""\A(\ufeff?<\?xml\s[^>]*?\bencoding\s*=\s*)(["'])[^"']*\2""")


def octets_xml(contenu: bytes | str) -> bytes:
    """Octets d'un document XML reçu en octets ou en texte. Un texte est déjà décodé : il est écrit en UTF-8, et
    l'encodage que déclare sa déclaration XML (`encoding="latin-1"`, celui du fichier d'origine) devient UTF-8, sans
    quoi l'analyseur décoderait une seconde fois des octets qui ne sont plus dans cet encodage."""
    if not isinstance(contenu, str):
        return bytes(contenu)
    return _DECLARATION_ENCODAGE.sub(r"\1\2UTF-8\2", contenu, count=1).encode("utf-8")


def analyser_xml(donnees: bytes, quoi: str = "AML") -> ET.Element:
    """Racine d'un document XML après `verifier_xml` ; un document que l'analyseur à espaces de noms refuse (préfixe
    non déclaré : `a:b="1"`) est refusé par `ErreurDepot`, comme un document mal formé."""
    from tableau.db.depot import ErreurDepot

    verifier_xml(donnees, quoi)
    try:
        return ET.fromstring(donnees)
    except (ET.ParseError, LookupError, ValueError) as exc:
        raise ErreurDepot(f"fichier {quoi} illisible : {exc}") from None


PROFONDEUR_MAX = 100
"""Imbrication admise des éléments et des classes d'un fichier AML (un export d'EPLAN dépasse rarement 10
niveaux) : au-delà, le fichier est refusé au lieu de faire déborder la pile."""


def _profondeur_admise(profondeur: int) -> None:
    from tableau.db.depot import ErreurDepot

    if profondeur > PROFONDEUR_MAX:
        raise ErreurDepot(f"fichier AML refusé : plus de {PROFONDEUR_MAX} niveaux d'éléments imbriqués")


class _Classes:
    """Bibliothèques de classes du fichier (SystemUnitClassLib), par chemin `Lib/Classe/SousClasse`."""

    def __init__(self, racine: ET.Element) -> None:
        self.par_chemin: dict[str, ET.Element] = {}
        for lib in _enfants(racine, "SystemUnitClassLib"):
            self._indexer(lib, lib.get("Name") or "")

    def _indexer(self, e: ET.Element, chemin: str, profondeur: int = 0) -> None:
        _profondeur_admise(profondeur)
        for c in _enfants(e, "SystemUnitClass"):
            ch = f"{chemin}/{c.get('Name') or ''}"
            self.par_chemin[ch] = c
            self._indexer(c, ch, profondeur + 1)

    def chaine(self, e: ET.Element) -> list[ET.Element]:
        """L'élément puis les classes dont il hérite (`RefBaseSystemUnitPath`, `RefBaseClassPath`)."""
        vus, chaine = set(), [e]
        while len(chaine) < 10:
            ref = chaine[-1].get("RefBaseSystemUnitPath") or chaine[-1].get("RefBaseClassPath")
            c = self.par_chemin.get(ref or "")
            if c is None or id(c) in vus:
                break
            vus.add(id(c))
            chaine.append(c)
        return chaine

    def attributs(self, e: ET.Element) -> dict[str, str]:
        lu: dict[str, str] = {}
        for x in reversed(self.chaine(e)):  # l'élément l'emporte sur ses classes
            lu.update(_attributs(x))
        return lu

    def interfaces(self, e: ET.Element) -> list[list[ET.Element]]:
        """Interfaces externes de l'élément et de ses classes, regroupées par nom (la classe d'abord : celle
        de l'élément complète ou remplace ses attributs)."""
        par_nom: dict[str, list[ET.Element]] = {}
        for x in reversed(self.chaine(e)):
            for i in _enfants(x, "ExternalInterface"):
                par_nom.setdefault(i.get("Name") or "", []).append(i)
        return list(par_nom.values())


def _roles(e: ET.Element) -> list[str]:
    roles = [x.get("RefRoleClassPath") or "" for x in _enfants(e, "SupportedRoleClass")]
    roles += [x.get("RefBaseRoleClassPath") or "" for x in _enfants(e, "RoleRequirements")]
    return [_norm(r.rsplit("/", 1)[-1]) for r in roles if r]


def _normaliser_point(lu: dict[str, Any]) -> dict[str, Any]:
    if "signal" in lu:
        lu["signal"] = SIGNAUX_AML.get(_norm(lu["signal"]), lu["signal"])
    for cle in ("maitre", "principal"):
        if cle in lu:
            lu[cle] = _norm(str(lu[cle])) in VRAI
    if "sens" in lu:
        lu["sens"] = SENS_AML.get(_norm(lu["sens"]), lu["sens"])
    if "poles" in lu:
        lu["poles"] = [x.strip() for x in str(lu["poles"]).replace(",", ";").split(";") if x.strip()]
    return lu


def _point(chaine: list[ET.Element], defauts: Mapping[str, str] | None = None) -> dict[str, Any] | None:
    attributs: dict[str, str] = dict(defauts or {})
    for x in chaine:
        attributs.update(_attributs(x))
    i = chaine[-1]
    lu = _choisir(attributs, ATTRIBUTS_POINT)
    interface_signal = any((x.get("RefBaseClassPath") or "").endswith("SignalInterface") for x in chaine)
    if not _choisir(_attributs_de(chaine), ATTRIBUTS_POINT) and not interface_signal:
        return None  # autre interface (port, lien…) : pas un point de connexion automate
    return {"designation": (i.get("Name") or "").strip(), "id": i.get("ID"), **_normaliser_point(lu)}


def _attributs_de(chaine: list[ET.Element]) -> dict[str, str]:
    attributs: dict[str, str] = {}
    for x in chaine:
        attributs.update(_attributs(x))
    return attributs


def _est_voie(ie: ET.Element, attributs: Mapping[str, str]) -> bool:
    """Élément interne d'une carte qui décrit une voie (Kanal) : rôle de voie, ou attributs de point sur
    lui-même (signal, adresse, mnémonique) — sans repère, rôle de carte ni niveau de structure."""
    roles = _roles(ie)
    if "repere" in _choisir(attributs, ATTRIBUTS_CARTE) or any(r in ROLES_CARTE for r in roles):
        return False
    if NIVEAUX.get(_norm(attributs.get("type", ""))):
        return False
    if any(r in ROLES_VOIE for r in roles):
        return True
    propres = _choisir(attributs, ATTRIBUTS_POINT)
    return any(k in propres for k in ("signal", "adresse", "mnemonique"))


def _points_voie(classes: _Classes, ie: ET.Element, attributs: Mapping[str, str]) -> list[dict[str, Any]]:
    """Points d'une voie : ses interfaces de signal (attributs de la voie en complément), ou la voie seule.
    La voie du point est le nom de la voie, sauf attribut contraire."""
    nom = (ie.get("Name") or "").strip()
    defauts = {k: v for k, v in attributs.items() if k != "type"}
    points = [p for i in classes.interfaces(ie) if (p := _point(i, defauts)) is not None]
    if not points:
        lu = _choisir(attributs, ATTRIBUTS_POINT)
        points = [{"designation": nom, "id": ie.get("ID"), **_normaliser_point(lu)}]
    for p in points:
        p.setdefault("voie", nom)
    return points


def lire_aml(contenu: bytes | str) -> dict[str, Any]:
    """Configuration automate d'un fichier AML : `{"version", "origine", "hierarchies", "cartes"}`, chaque
    carte avec son `repere` (attribut, sinon le nom de l'élément), sa structure d'automate (attributs de la
    carte, sinon les éléments de structure qui l'entourent), ses réglages et ses `points` (`designation`,
    `signal`, `adresse`, `mnemonique`, `texte`, `voie`, `bus`, `adresse_station`, ce que le fichier donne).
    Une valeur absente du fichier n'apparaît pas."""
    from tableau.db.depot import ErreurDepot

    donnees = octets_xml(contenu)
    if len(donnees) > TAILLE_MAX:
        raise ErreurDepot(f"fichier AML trop gros ({len(donnees)} octets, {TAILLE_MAX} au plus)")
    racine = analyser_xml(donnees)
    if _local(racine.tag) != "CAEXFile":
        raise ErreurDepot(f"fichier AML attendu (racine CAEXFile, trouvé {_local(racine.tag)})")
    classes = _Classes(racine)
    origine = next(iter(_enfants(racine, "SourceDocumentInformation")), None)
    cartes: list[dict[str, Any]] = []

    def parcourir(e: ET.Element, structure: dict[str, str], chemin: list[str], exclus: set[int] = frozenset()) -> None:
        _profondeur_admise(len(chemin))
        for ie in (x for x in _enfants(e, "InternalElement") if id(x) not in exclus):
            nom = (ie.get("Name") or "").strip()
            attributs = classes.attributs(ie)
            niveau = NIVEAUX.get(_norm(attributs.get("type", "")))
            points = [p for i in classes.interfaces(ie) if (p := _point(i)) is not None]
            voies = [x for x in _enfants(ie, "InternalElement") if _est_voie(x, classes.attributs(x))]
            for v in voies:  # voies décrites en éléments internes de la carte
                points += _points_voie(classes, v, classes.attributs(v))
            lu = _choisir(attributs, ATTRIBUTS_CARTE)
            dedans = {**structure, niveau: nom} if niveau else structure
            # Une carte : des points, un repère ou un rôle de carte ; une CPU compacte peut être à la fois
            # station et carte.
            if points or "repere" in lu or any(r in ROLES_CARTE for r in _roles(ie)):
                if "cpu" in lu:
                    lu["cpu"] = _norm(lu["cpu"]) in VRAI
                if "cpus" in lu:
                    lu["cpus"] = [x.strip() for x in str(lu["cpus"]).replace(",", ";").split(";") if x.strip()]
                cartes.append({"repere": lu.pop("repere", nom), "nom": nom, "id": ie.get("ID"),
                               "chemin": "/".join([*chemin, nom]), **{k: v for k, v in dedans.items() if k not in lu},
                               **lu, "points": points})
            parcourir(ie, dedans, [*chemin, nom], exclus={id(v) for v in voies})

    hierarchies = []
    for h in _enfants(racine, "InstanceHierarchy"):
        hierarchies.append(h.get("Name"))
        parcourir(h, {}, [h.get("Name") or ""])
    return {"version": racine.get("SchemaVersion") or next((x.text for x in _enfants(racine, "SchemaVersion")), None),
            "origine": origine.get("OriginName") if origine is not None else None,
            "hierarchies": hierarchies, "cartes": cartes, "liaisons": _liaisons(racine, cartes)}


def _liaisons(racine: ET.Element, cartes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Liaisons (`InternalLink`) du fichier, chaque extrémité rapportée à un point d'une carte : `a` et `b` =
    (repère de la carte, désignation du point), None si l'extrémité ne désigne aucun point lu ; `nom` (le câble
    de bus dans l'export de tableau), `ref_a`, `ref_b` (les références du fichier)."""
    par_id: dict[str, tuple[str, str]] = {}
    par_element: dict[tuple[str, str], tuple[str, str]] = {}
    for c in cartes:
        for p in c["points"]:
            if p.get("id"):
                par_id[p["id"]] = (c["repere"], p["designation"])
            if c.get("id"):
                par_element[(c["id"], p["designation"])] = (c["repere"], p["designation"])

    def extremite(ref: str | None) -> tuple[str, str] | None:
        if not ref:
            return None
        ref = ref.strip()
        if ref in par_id:
            return par_id[ref]
        if ":" in ref:  # CAEX 2.15 : IdentifiantÉlément:NomInterface
            element, nom = ref.rsplit(":", 1)
            return par_element.get((element, nom))
        return None

    liaisons = []
    for x in racine.iter():
        if _local(x.tag) != "InternalLink":
            continue
        ra, rb = x.get("RefPartnerSideA"), x.get("RefPartnerSideB")
        liaisons.append({"nom": (x.get("Name") or "").strip() or None, "ref_a": ra, "ref_b": rb,
                         "a": extremite(ra), "b": extremite(rb)})
    return liaisons


__all__ = ["analyser_xml", "arbre_aml", "configuration", "exporter_aml", "lire_aml", "nom_fichier_aml", "octets_xml",
           "verifier_xml"]
