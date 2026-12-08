"""Automates (API, PLC), comme dans EPLAN : boîte d'automate, cartes dans la structure de l'automate
(station, châssis, emplacement), points de connexion automate avec adresse, type de signal et mnémonique,
bus de terrain, adressage, contrôles, liste des entrées-sorties et échange avec les logiciels d'automate.

- Une **carte d'automate** est un appareil (`-A1`) dont la fonction principale est la **boîte d'automate**
  (SPS-Kasten, type `boite_automate`) : elle porte l'article, compté dans la nomenclature, et les réglages
  de la carte. Comme dans EPLAN, la carte se situe dans la **structure de l'automate** : `station` (la
  station ou la CPU dont la carte fait partie ; les adresses et les mnémoniques sont uniques par station),
  `chassis` (le châssis, rack) et `emplacement` (le slot) — colonnes de la boîte d'automate ; `proprietes`
  garde `adresse_depart` (octet de départ de la carte) et `format` (format d'adresse du standard,
  `standard.automates`).
- Chaque **point de connexion automate** (SPS-Anschluss) est une fonction de la carte, désignée (`-A1:I0`),
  comme une broche est une fonction de sa fiche : entrée TOR (`entree_binaire`, signal DI), sortie TOR
  (`sortie_binaire`, DO), entrée analogique (`entree_analogique`, AI), sortie analogique
  (`sortie_analogique`, AO), alimentation de carte (`alimentation_automate` : L+, M) ou **point de bus**
  (`bus_automate`, signal `bus`). Il porte son **adresse** (`%I0.0`), son **mnémonique** (adresse
  symbolique), son texte de fonction (`libelle`) et sa voie (`proprietes["voie"]`) ; un point de bus porte
  en plus le nom du **bus** de terrain (Profinet, Profibus, IO-Link, AS-i…) et son **adresse de station**.
  Les points viennent du modèle de fonctions de l'article, ou s'ajoutent à la main
  (`ajouter_points_automate`).
- **Représentation** : la boîte d'automate se dessine en boîte noire ; ses points de connexion d'appareil
  représentent les points de connexion automate de la carte (`depot_boites_noires`), répartis sur
  autant de boîtes et de pages que voulu ; un point se dessine aussi seul, par son symbole.
- **Vue d'ensemble automate** (SPS-Übersicht) : une boîte d'automate posée sur une page de type
  `vue_ensemble` montre la carte entière, chaque point avec son adresse, son mnémonique et son texte de
  fonction. Comme dans EPLAN, la vue d'ensemble et la représentation multipolaire du même point se
  renvoient l'une à l'autre (`calculer_renvois_automate`, `SchemaCalcule.renvois_point_automate`).
- **Adressage** (« adresser » d'EPLAN) : depuis l'adresse de départ de chaque carte, dans l'ordre des
  points : entrées TOR puis analogiques dans la zone des entrées, sorties TOR puis analogiques dans
  celle des sorties ; les cartes sans adresse de départ suivent la carte précédente de la même station.
  L'ordre des cartes d'une station est celui de leur châssis puis de leur emplacement (`cartes`), comme
  l'adressage d'EPLAN suit les slots. Un article qui donne l'attribut `adresse_depart` (automate compact)
  est adressé dès sa création.
- **Échange avec les logiciels d'automate** : export AutomationML de la configuration
  (`tableau.exports.aml`), import AutomationML (`tableau.db.depot_aml`) et import d'une table de
  mnémoniques (`importer_mnemoniques`).
- **Réglages par CPU** (EPLAN : la CPU porte le nom de la CPU et les réglages propres à l'automate, que
  les cartes de la même CPU suivent) : une carte de la station est marquée **CPU** (`proprietes["cpu"]`
  de sa boîte d'automate) ; son format d'adresse est celui de la station, hérité par les autres cartes de
  la station, qui peuvent le surcharger par le leur (`format_carte` : carte, station ou standard).
- **Points multipolaires** (EPLAN : un point de connexion automate représenté en multipolaire avec
  plusieurs points de connexion, un par conducteur — entrée analogique 2 ou 4 fils, alimentation de
  capteur) : les **pôles** d'un point sont ses points de connexion (`definir_poles`, ou les points du
  modèle de fonctions de l'article) ; le point garde **une** adresse, un mnémonique et un texte de
  fonction (l'adressage compte le point, pas ses pôles). Chaque pôle se représente : port de symbole
  (le n-ième port du point logique va au n-ième pôle) ou point de la boîte d'automate.
- **Topologie de bus** (navigateur « Topologie de bus » d'EPLAN, données de bus d'un port) : un port de
  bus porte son bus (le réseau logique), son **système de bus** (PROFINET, PROFIBUS, AS-i… et la plage
  d'adresse de station qui va avec, `standard.automates.systemes_bus`), son **sens** (entrée ou sortie)
  et s'il est le **maître** du bus (« Bus-Port ist Master ») ; une **liaison de bus** relie deux ports,
  portée au besoin par un câble de bus du projet (`relier_ports`). L'**ordre des stations** se déduit des
  liaisons depuis la station maître (`topologie`), comme EPLAN déduit l'ordre des ports des connexions.
- **Liaisons déduites du schéma** (EPLAN : la topologie se déduit des connexions entre points de connexion de
  bus) : deux ports de bus dont les points de connexion sont reliés par les lignes du schéma (autoconnecting),
  directement ou à travers des bornes et des fiches, sont reliés (`liaisons_schema`), en plus des liaisons
  saisies ; chaque liaison dit son origine (`saisie`, `schema`).
- **Interfaces de bus** (EPLAN : « Busschnittstelle: Name » et « Busschnittstelle: Hauptanschluss ») : les
  ports d'une carte de même nom d'interface forment une interface ; son **port principal** porte les données
  de bus (bus, adresse de station, système, réseau physique), que les autres ports de l'interface suivent
  (`donnees_bus`). Contrôles : interface sans port principal ou à plusieurs, données contradictoires, port d'un
  bus Ethernet sans nom d'interface.
- **Réseaux physiques et réseaux logiques** (EPLAN : « Physisches Netz », « Logisches Netz ») : le bus d'un
  port est son réseau logique ; son **réseau physique** est l'ensemble des ports reliés physiquement
  (liaisons saisies ou dessinées, et ports d'une même carte et d'un même système, d'une même interface pour un
  bus Ethernet), nommé sur un de ses ports au moins (`reseaux_physiques`). Contrôles : réseau sans nom,
  liaison entre réseaux de noms différents, réseau de même nom en parties non reliées, adresse de station en
  double dans un réseau physique, réseau logique sur plusieurs réseaux physiques.
- **Plusieurs CPU d'une station** (EPLAN : « CPU: Name », de 1 à 128 noms par carte) : une CPU porte son nom de
  CPU (un seul), une autre carte les noms des CPU qui traitent ses signaux (`regler_carte(cpus=…)`) ; sans
  nom, la carte suit la CPU de la station si elle est seule (`cpus_de_carte`). Les adresses et mnémoniques
  sont uniques par CPU (`domaines_adresse`), l'adressage enchaîne les cartes d'une même CPU et le format
  d'adresse est hérité de la CPU de la carte. Contrôles : nom de CPU en double dans une station (ou plusieurs
  CPU sans nom), nom de CPU inconnu, carte d'une station à plusieurs CPU sans CPU.
- **Changement d'article** d'une carte (`changer_article`) : les points se reprennent par désignation
  (adresses, mnémoniques, textes, représentations gardés), les points en trop restent (sans modèle), les
  manquants sont créés depuis le nouvel article, un type de signal différent est un conflit.
"""

from __future__ import annotations

import csv
import io
import re
import unicodedata
import uuid
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from tableau.constats import Constat, avertissement, erreur, info, msg
from tableau.db import journal as _journal  # noqa: F401  (branche le journal automatique)
from tableau.db.depot import ErreurDepot
from tableau.db.depot_projets import _article, _points_de_definition, ajouter_appareil, appareil_par_repere, moteur_projet, verifier_nombre
from tableau.db.projets import (
    TYPES_POINT_AUTOMATE,
    TYPES_POINT_AUTOMATE_SANS_ADRESSE,
    Appareil,
    Fonction,
    LiaisonBus,
    PointConnexion,
    Projet,
)
from tableau.standard.gabarit import Gabarit
from tableau.standard.schema import FormatAdresse

SIGNAUX = {v: k for k, v in TYPES_POINT_AUTOMATE.items()}
"""Type de signal (`DI`, `DO`, `AI`, `AO`, `alimentation`, `bus`) → type de fonction."""
PREFIXES = {"entree_binaire": "I", "sortie_binaire": "Q", "entree_analogique": "AI", "sortie_analogique": "AO",
            "bus_automate": "X"}
"""Préfixe des désignations des points ajoutés à la main (`I0`, `Q0`, `AI0`, `AO0`, `X0`)."""
CHAMPS_FORMAT = {"entree_binaire": "entree_tor", "sortie_binaire": "sortie_tor",
                 "entree_analogique": "entree_analogique", "sortie_analogique": "sortie_analogique"}
TYPES_DONNEES = {"DI": "BOOL", "DO": "BOOL", "AI": "INT", "AO": "INT"}
"""Type de données d'un point dans la liste d'affectation (table des mnémoniques de l'automate)."""
STRUCTURE = ("station", "chassis", "emplacement")
"""Structure de l'automate portée par la boîte d'automate (station ou CPU, châssis, emplacement)."""
ZONES = (("entree", "entree_binaire", "entree_analogique"), ("sortie", "sortie_binaire", "sortie_analogique"))
SENS_PORT = ("entree", "sortie")
"""Sens d'un port de bus (EPLAN : port d'entrée et de sortie d'un esclave PROFIBUS ou PROFINET) ; sans sens,
le port va dans les deux sens (switch intégré)."""
_MOTIFS = {"octet": r"\d+", "bit": r"\d+"}


class _Inchange:
    def __repr__(self) -> str:
        return "INCHANGE"


INCHANGE: Any = _Inchange()
"""Valeur par défaut des réglages : ne pas modifier (None efface)."""


# --- carte et points ---------------------------------------------------------------------------------


def est_point_automate(f: Fonction) -> bool:
    return f.type in TYPES_POINT_AUTOMATE


def signal(f: Fonction) -> str | None:
    """Type de signal d'un point de connexion automate : `DI`, `DO`, `AI`, `AO`, `alimentation`."""
    return TYPES_POINT_AUTOMATE.get(f.type)


def boite_automate_de(appareil: Appareil) -> Fonction | None:
    return next((f for f in appareil.fonctions if f.type == "boite_automate"), None)


def points_automate_de(appareil: Appareil) -> list[Fonction]:
    """Points de connexion automate de la carte, dans leur ordre (celui du modèle de fonctions de l'article)."""
    return sorted((f for f in appareil.fonctions if est_point_automate(f)), key=lambda f: f.ordre)


def est_carte(appareil: Appareil) -> bool:
    return any(f.type == "boite_automate" or est_point_automate(f) for f in appareil.fonctions)


def article_est_automate(article) -> bool:
    return any(g.definition.type == "boite_automate" for g in article.fonctions)


def type_signal(texte: str) -> str:
    """`DI`, `DO`, `AI`, `AO`, `alimentation`, `bus` ou le type complet (`entree_binaire`) → type de fonction."""
    t = SIGNAUX.get(texte) or SIGNAUX.get(texte.upper()) or SIGNAUX.get(texte.lower()) or texte
    if t not in TYPES_POINT_AUTOMATE:
        raise ErreurDepot(msg("refus.automates.type_signal", texte=texte))
    return t


def reglages(carte: Appareil) -> dict[str, Any]:
    """Réglages de la carte (portés par sa boîte d'automate) : station (CPU), châssis, emplacement, adresse
    de départ, format d'adresse (les noms de CPU : `noms_cpu`)."""
    b = boite_automate_de(carte)
    p = (b.proprietes if b is not None else {}) or {}
    return {**{c: getattr(b, c, None) for c in STRUCTURE},
            "adresse_depart": p.get("adresse_depart"), "format": p.get("format")}


def noms_cpu(carte: Appareil) -> list[str]:
    """Noms de CPU de la carte (« CPU: Name [1…128] » d'EPLAN) : pour une CPU son nom ; pour une autre carte les
    noms des CPU qui traitent ses signaux."""
    b = boite_automate_de(carte)
    return list(((b.proprietes if b is not None else {}) or {}).get("cpus") or [])


def est_cpu(carte: Appareil) -> bool:
    """La carte est une CPU de sa station (EPLAN : « SPS-Karte ist CPU ») : ses réglages valent pour les cartes
    qu'elle traite."""
    b = boite_automate_de(carte)
    return bool(b is not None and (b.proprietes or {}).get("cpu"))


def nom_cpu(carte: Appareil) -> str | None:
    """Nom de CPU d'une carte CPU (EPLAN : « CPU: Name [1] », un seul nom pour une CPU)."""
    noms = noms_cpu(carte)
    return noms[0] if est_cpu(carte) and noms else None


def cpus_station(projet: Projet, station: str | None) -> list[Appareil]:
    """Cartes CPU de la station, dans l'ordre de la structure de l'automate."""
    if not station:
        return []
    return [c for c in cartes(projet, station) if est_cpu(c)]


def cpu_de(projet: Projet, station: str | None) -> Appareil | None:
    """Première CPU de la station dans l'ordre de la structure (celle de la station quand elle est seule)."""
    return next(iter(cpus_station(projet, station)), None)


def cpus_de_carte(carte: Appareil) -> list[Appareil]:
    """CPU qui traitent les signaux de la carte, comme EPLAN (« CPU: Name » d'une carte d'E/S : les CPU qui
    traitent ses signaux) : la carte elle-même si elle est une CPU ; sinon les CPU de sa station dont elle
    donne le nom ; sans nom de CPU, la CPU de la station si elle est seule. Un nom de CPU absent de la
    station ne donne rien (un constat le signale)."""
    if est_cpu(carte):
        return [carte]
    r = reglages(carte)
    cpus = cpus_station(carte.projet, r["station"])
    if (noms := noms_cpu(carte)):
        return [c for nom in noms for c in cpus if nom_cpu(c) == nom]
    return cpus if len(cpus) == 1 else []


def domaines_adresse(carte: Appareil) -> list[tuple[str, str]]:
    """Domaines où les adresses et les mnémoniques de la carte doivent être uniques, comme EPLAN (« adresse en
    double dans une CPU ») : `(station, "")` quand la station a au plus une CPU ; dans une station à plusieurs
    CPU, `(station, nom de CPU)` pour chaque CPU qui traite la carte (`(station, "")` si aucune)."""
    station = reglages(carte)["station"] or ""
    if len(cpus_station(carte.projet, station)) <= 1:
        return [(station, "")]
    return [(station, nom_cpu(c) or c.repere) for c in cpus_de_carte(carte)] or [(station, "")]


def format_carte(carte: Appareil) -> tuple[str | None, str]:
    """Format d'adresse de la carte et d'où il vient : le sien (`carte`, la surcharge), celui de sa CPU
    (`station`, hérité : la CPU qui traite la carte, la CPU de la station si elle est seule), sinon celui du
    standard (`standard`, code None)."""
    r = reglages(carte)
    if r["format"]:
        return r["format"], "carte"
    cpu = next(iter(cpus_de_carte(carte)), None)
    if cpu is not None and cpu is not carte and reglages(cpu)["format"]:
        return reglages(cpu)["format"], "station"
    return None, "standard"


def stations(projet: Projet) -> list[dict[str, Any]]:
    """Stations du projet et leurs réglages : nom, CPU (la première ; toutes dans `cpus` et, avec leur nom de
    CPU et leur format, dans `cpus_detail`), format d'adresse de la station, cartes (format, d'où il vient,
    noms de CPU saisis et CPU qui la traitent)."""
    noms = sorted({reglages(c)["station"] for c in cartes(projet) if reglages(c)["station"]}, key=_cle_naturelle)
    resultat = []
    for nom in noms:
        cs = cartes(projet, nom)
        cpus = [c for c in cs if est_cpu(c)]
        cpu = cpus[0] if cpus else None
        resultat.append({"station": nom, "cpu": cpu.repere if cpu else None, "cpu_id": str(cpu.id) if cpu else None,
                         "cpus": [c.repere for c in cpus], "format": reglages(cpu)["format"] if cpu else None,
                         "cpus_detail": [{"id": str(c.id), "repere": c.repere, "nom": nom_cpu(c),
                                          "format": reglages(c)["format"]} for c in cpus],
                         "cartes": [{"id": str(c.id), "repere": c.repere, "format": format_carte(c)[0],
                                     "source": format_carte(c)[1], "noms_cpu": noms_cpu(c),
                                     "traitee_par": [x.repere for x in cpus_de_carte(c)]} for c in cs]})
    return resultat


def regler_station(session: Session, projet: Projet, station: str, cpu: str | Appareil | None = INCHANGE,
                   format: str | None = INCHANGE) -> Appareil | None:
    """Réglages de la station (CPU) : `cpu` désigne la carte CPU de la station (repère ou carte ; les autres
    cartes de la station cessent de l'être ; None : plus de CPU) ; `format` est le format d'adresse de la
    station, porté par sa CPU et hérité par les cartes qui n'en ont pas (None efface). Retourne la CPU."""
    station = (station or "").strip()
    if not station:
        raise ErreurDepot(msg("refus.automates.regler_station"))
    cs = cartes(projet, station)
    if not cs:
        raise ErreurDepot(msg("refus.automates.regler_station.2", station=station))
    if cpu is not INCHANGE:
        choisie = None
        if cpu is not None:
            choisie = cpu if isinstance(cpu, Appareil) else appareil_par_repere(projet, cpu)
            if choisie not in cs:
                raise ErreurDepot(msg("refus.automates.regler_station.4", repere=choisie.repere, station=station))
        for c in cs:
            if est_cpu(c) != (c is choisie):
                regler_carte(session, c, cpu=c is choisie)
    actuelle = cpu_de(projet, station)
    if format is not INCHANGE:
        if actuelle is None:
            raise ErreurDepot(msg("refus.automates.regler_station.3", station=station))
        regler_carte(session, actuelle, format=format)
    return actuelle


def _cle_naturelle(texte: str | None) -> tuple:
    """Clé de tri naturelle d'un châssis ou d'un emplacement : `2` avant `10`, vide en dernier."""
    if not texte:
        return (1,)
    return (0, tuple((0, int(m), "") if m.isdigit() else (1, 0, m.casefold())
                     for m in re.findall(r"\d+|\D+", texte)))


def ordre_carte(carte: Appareil) -> tuple:
    """Ordre d'adressage d'EPLAN : station, puis châssis, puis emplacement, puis repère."""
    r = reglages(carte)
    return (r["station"] or "", _cle_naturelle(r["chassis"]), _cle_naturelle(r["emplacement"]), carte.repere)


def cartes(projet: Projet, station: str | None = None) -> list[Appareil]:
    """Cartes du projet, dans l'ordre de la structure de l'automate (station, châssis, emplacement, repère),
    de la station `station` si donnée."""
    return sorted((ap for ap in projet.appareils
                   if est_carte(ap) and (station is None or (reglages(ap)["station"] or "") == station)),
                  key=ordre_carte)


def assurer_boite_automate(session: Session, carte: Appareil, definition: str | None = None) -> Fonction | None:
    """Donne à la carte sa boîte d'automate si elle n'en a pas : une fonction principale sans désignation, qui
    porte l'article. La fonction « appareil » vide d'un appareil créé sans article devient cette boîte. Sans
    définition de ce type dans le profil, rien."""
    from tableau.db.depot_fiches import _definition_type

    existante = boite_automate_de(carte)
    if existante is not None:
        return existante
    d = _definition_type(session, carte.projet.profil, "boite_automate", definition)
    if d is None:
        return None
    vide = next((f for f in carte.fonctions if f.definition is None and f.designation is None and not f.articles
                 and not f.points and not f.representations), None)
    if vide is not None:
        vide.definition, vide.nom, vide.est_principale = d, d.code, True
        f = vide
    else:
        f = Fonction(definition=d, nom=d.code, est_principale=True, ordre=min((x.ordre for x in carte.fonctions), default=1) - 1)
        carte.fonctions.append(f)
    session.flush()
    return f


def creer_carte(session: Session, projet: Projet, article: str | None = None, identifiant: str | None = None,
                structure: str | Mapping[str, str] | None = None, definition: str | None = None,
                libelle: Mapping[str, str] | str | None = None, station: str | None = None,
                adresse_depart: int | None = None, format: str | None = None, chassis: str | None = None,
                emplacement: str | None = None, cpu: bool | None = None, cpus: Sequence[str] | None = None) -> Appareil:
    """Crée une carte d'automate. Depuis un article d'automate : la boîte d'automate porte l'article et les
    points viennent de son modèle de fonctions. Sans article : la seule boîte d'automate (points à ajouter avec
    `ajouter_points_automate`). Sans identifiant, le prochain repère libre de la lettre des automates (`-A1`)."""
    from tableau.db.depot_fiches import _definition_type

    if article is not None:
        art = _article(session, projet.profil, article)
        if not article_est_automate(art):
            raise ErreurDepot(msg("refus.automates.creer_carte", article=article))
        carte = ajouter_appareil(session, projet, identifiant, structure, article, libelle=libelle)
    else:
        d = _definition_type(session, projet.profil, "boite_automate", definition)
        lettre = None if identifiant else moteur_projet(projet).reperage.lettre_pour_categorie("automate")
        carte = ajouter_appareil(session, projet, identifiant, structure, lettre=lettre, libelle=libelle, definition=d.code if d else None)
    donnes = {k: v for k, v in (("station", station), ("chassis", chassis), ("emplacement", emplacement),
                                ("adresse_depart", adresse_depart), ("format", format), ("cpu", cpu or None),
                                ("cpus", list(cpus) if cpus else None)) if v is not None}
    if donnes:
        regler_carte(session, carte, **donnes)
        if adresse_depart is not None:
            adresser(session, [carte])
    return carte


def initialiser_carte(session: Session, carte: Appareil, article) -> None:
    """Carte créée depuis un article d'automate qui donne son adresse de départ (attribut `adresse_depart`,
    automate compact) : la carte la reçoit et ses points sont adressés."""
    depart = (article.attributs or {}).get("adresse_depart")
    if isinstance(depart, Mapping):
        depart = depart.get("valeur")
    try:
        depart = int(depart)
    except (TypeError, ValueError):
        return
    regler_carte(session, carte, adresse_depart=depart)
    adresser(session, [carte])


def regler_carte(session: Session, carte: Appareil, station: str | None = INCHANGE, adresse_depart: int | None = INCHANGE,
                 format: str | None = INCHANGE, chassis: str | None = INCHANGE, emplacement: str | None = INCHANGE,
                 cpu: bool | None = INCHANGE, cpus: Sequence[str] | str | None = INCHANGE) -> None:
    """Règle la carte : station (CPU), châssis, emplacement, adresse de départ (octet), format d'adresse,
    carte CPU de sa station (`cpu`), noms de CPU (`cpus`, « CPU: Name » d'EPLAN : pour une CPU son nom, un
    seul ; pour une autre carte les CPU qui traitent ses signaux ; liste, ou texte séparé par des virgules).
    None efface."""
    boite = assurer_boite_automate(session, carte)
    if boite is None:
        raise ErreurDepot(msg("refus.automates.regler_carte", code=carte.projet.profil.code))
    p = dict(boite.proprietes or {})
    for nom, valeur, longueur in (("station", station, 60), ("chassis", chassis, 40), ("emplacement", emplacement, 40)):
        if valeur is not INCHANGE:
            setattr(boite, nom, _texte(valeur, nom, longueur))
    if adresse_depart is not INCHANGE:
        if adresse_depart is not None:
            try:
                adresse_depart = int(adresse_depart)
            except (TypeError, ValueError):
                raise ErreurDepot(msg("refus.automates.regler_carte.4", adresse_depart=adresse_depart)) from None
            if adresse_depart < 0:
                raise ErreurDepot(msg("refus.automates.regler_carte.3"))
        p["adresse_depart"] = adresse_depart
    if format is not INCHANGE:
        if format:
            _format(carte, format)  # contrôle
        p["format"] = format or None
    if cpu is not INCHANGE:
        p["cpu"] = True if cpu else None
    if cpus is not INCHANGE:
        if isinstance(cpus, str):
            cpus = cpus.split(",")
        noms: list[str] = []
        for x in cpus or ():
            if (v := _texte(str(x), "nom de CPU", 60)) is not None and v not in noms:
                noms.append(v)
        p["cpus"] = noms or None
    if p.get("cpu") and len(p.get("cpus") or ()) > 1:
        raise ErreurDepot(msg("refus.automates.regler_carte.2", repere=carte.repere, liste=', '.join(p['cpus'])))
    boite.proprietes = {k: v for k, v in p.items() if v is not None}
    session.flush()


def ajouter_points_automate(session: Session, carte: Appareil, type_: str, nombre: int = 1, debut: int | None = None,
                            designations: Sequence[str] | None = None, definition: str | None = None,
                            poles: Sequence[str] | None = None) -> list[Fonction]:
    """Ajoute des points de connexion automate du type donné (`DI`, `DO`, `AI`, `AO`, `alimentation`, `bus`) ;
    `poles` en fait des points multipolaires (`definir_poles`). Sans
    désignations, `nombre` points numérotés à la suite des points de même préfixe (`I4`, `I5`…), ou à partir
    de `debut` ; une alimentation demande ses désignations (`L+`, `M`). La carte reçoit sa boîte d'automate
    si elle n'en a pas."""
    from tableau.db.depot_fiches import _definition_type

    type_ = type_signal(type_)
    if any(f.articles and f.type != "boite_automate" for f in carte.fonctions):
        raise ErreurDepot(msg("refus.automates.ajouter_points_automate", repere=carte.repere))
    profil = carte.projet.profil
    d = _definition_type(session, profil, type_, definition)
    if d is None:
        raise ErreurDepot(msg("refus.automates.ajouter_points_automate.2", type_=type_, code=profil.code))
    existants = points_automate_de(carte)
    if designations is None:
        prefixe = PREFIXES.get(type_)
        if prefixe is None:
            raise ErreurDepot(msg("refus.automates.ajouter_points_automate.3"))
        if nombre < 1:
            raise ErreurDepot(msg("refus.automates.ajouter_points_automate.4"))
        verifier_nombre(nombre)
        motif = re.compile(rf"^{re.escape(prefixe)}(\d+)$")
        pris = [int(m.group(1)) for f in existants if f.designation and (m := motif.match(f.designation))]
        n = debut if debut is not None else (max(pris) + 1 if pris else 0)
        designations = [f"{prefixe}{n + i}" for i in range(nombre)]
    designations = [str(x).strip() for x in designations]
    verifier_nombre(len(designations))
    pris = {f.designation for f in existants if f.designation}
    for x in designations:
        if not x:
            raise ErreurDepot(msg("refus.automates.ajouter_points_automate.5"))
        if x in pris:
            raise ErreurDepot(msg("refus.automates.ajouter_points_automate.6", repere=carte.repere, x=x))
        pris.add(x)
    assurer_boite_automate(session, carte)
    ordre = 1 + max((x.ordre for x in carte.fonctions), default=-1)
    nouveaux: list[Fonction] = []
    for i, x in enumerate(designations):
        f = Fonction(definition=d, nom=x, designation=x, est_principale=False, ordre=ordre + i, points=_points_de_definition(d))
        for pt in f.points:
            pt.marquage = x
        carte.fonctions.append(f)
        nouveaux.append(f)
    session.flush()
    if poles:  # points multipolaires : `{d}` vaut la désignation de chaque point (`{d}+`, `{d}-`)
        for f in nouveaux:
            definir_poles(session, f, poles)
    return nouveaux


def point_automate_par_repere(projet: Projet, repere: str) -> Fonction:
    """`=A1+S01-A1:I0` ou `-A1:I0` → le point de connexion automate."""
    if ":" not in repere:
        raise ErreurDepot(msg("refus.automates.point_automate_par_repere", repere=repere))
    carte, designation = repere.rsplit(":", 1)
    f = next((f for f in points_automate_de(appareil_par_repere(projet, carte)) if f.designation == designation), None)
    if f is None:
        raise ErreurDepot(msg("refus.automates.point_automate_par_repere.2", repere=repere))
    return f


def _texte(valeur: str | None, nom: str, longueur: int) -> str | None:
    valeur = (valeur or "").strip() or None
    if valeur is not None and len(valeur) > longueur:
        raise ErreurDepot(msg("refus.automates.texte", nom=nom, longueur=longueur))
    return valeur


def modifier_point_automate(session: Session, f: Fonction, adresse: str | None = INCHANGE, mnemonique: str | None = INCHANGE,
                            texte: str | None = INCHANGE, voie: str | None = INCHANGE, designation: str = INCHANGE,
                            bus: str | None = INCHANGE, adresse_station: str | None = INCHANGE,
                            maitre: bool | None = INCHANGE, systeme: str | None = INCHANGE, sens: str | None = INCHANGE,
                            poles: Sequence[str] | None = INCHANGE, reseau_physique: str | None = INCHANGE,
                            interface: str | None = INCHANGE, principal: bool | None = INCHANGE) -> None:
    """Saisie d'un point de connexion automate : adresse, mnémonique, texte de fonction (dans la langue du
    projet), voie, désignation (celle de ses points de connexion suit), pôles (`definir_poles`), et pour un
    point de bus le nom du bus (réseau logique), l'adresse de station, le maître du bus, le système de bus, le
    sens du port, le réseau physique, l'interface de bus et s'il en est le port principal (EPLAN :
    « Busschnittstelle: Name », « Busschnittstelle: Hauptanschluss »). Un texte vide efface."""
    if not est_point_automate(f):
        raise ErreurDepot(msg("refus.automates.modifier_point_automate", repere=f.repere))
    reglages_port = {k: v for k, v in (("maitre", maitre), ("systeme", systeme), ("sens", sens),
                                       ("reseau_physique", reseau_physique), ("interface", interface),
                                       ("principal", principal)) if v is not INCHANGE}
    if reglages_port and f.type != "bus_automate":
        raise ErreurDepot(msg("refus.automates.modifier_point_automate.2", repere=f.repere))
    if reglages_port:
        proprietes = dict(f.proprietes or {})
        for cle in ("maitre", "principal"):
            if cle in reglages_port:
                proprietes[cle] = True if reglages_port[cle] else None
        if "reseau_physique" in reglages_port:
            proprietes["reseau_physique"] = _texte(reglages_port["reseau_physique"], "réseau physique", 60)
        if "interface" in reglages_port:
            proprietes["interface"] = _texte(reglages_port["interface"], "interface de bus", 40)
        if "systeme" in reglages_port:
            v = _texte(reglages_port["systeme"], "système de bus", 40)
            if v is not None:
                try:
                    v = moteur_projet(f.appareil.projet).systeme_bus(v).code
                except ValueError as exc:
                    raise ErreurDepot(str(exc)) from None
            proprietes["systeme"] = v
        if "sens" in reglages_port:
            v = _texte(reglages_port["sens"], "sens", 10)
            if v is not None and v not in SENS_PORT:
                raise ErreurDepot(msg("refus.automates.modifier_point_automate.5", liste=', '.join(SENS_PORT), v=v))
            proprietes["sens"] = v
        f.proprietes = {k: v for k, v in proprietes.items() if v is not None}
    if adresse is not INCHANGE:
        f.adresse = _texte(adresse, "adresse", 40)
    if mnemonique is not INCHANGE:
        f.mnemonique = _texte(mnemonique, "mnémonique", 80)
    if texte is not INCHANGE:
        langue = f.appareil.projet.langue
        libelle = {k: v for k, v in (f.libelle or {}).items() if k != langue}
        if (t := _texte(texte, "texte de fonction", 300)) is not None:
            libelle[langue] = t
        f.libelle = libelle
    if voie is not INCHANGE:
        proprietes = {k: v for k, v in (f.proprietes or {}).items() if k != "voie"}
        if (v := _texte(voie, "voie", 40)) is not None:
            proprietes["voie"] = v
        f.proprietes = proprietes
    if bus is not INCHANGE:
        f.bus = _texte(bus, "nom du bus", 60)
    if adresse_station is not INCHANGE:
        f.adresse_station = _texte(adresse_station, "adresse de station", 40)
    if designation is not INCHANGE:
        d = _texte(designation, "désignation", 40)
        if d is None:
            raise ErreurDepot(msg("refus.automates.modifier_point_automate.3"))
        if any(x.designation == d for x in points_automate_de(f.appareil) if x is not f):
            raise ErreurDepot(msg("refus.automates.modifier_point_automate.4", repere=f.appareil.repere, d=d))
        ancienne = f.designation
        f.designation = d
        if len(f.points) <= 1:
            for pt in f.points:
                pt.marquage = d
        else:  # point multipolaire : les pôles nommés d'après la désignation la suivent (AI0+ → AI1+)
            for pt in f.points:
                if ancienne and pt.marquage.startswith(ancienne):
                    pt.marquage = d + pt.marquage[len(ancienne):]
    if poles is not INCHANGE:
        definir_poles(session, f, poles or [f.designation or f.nom])
    session.flush()


# --- points multipolaires ------------------------------------------------------------------------------


def poles(f: Fonction) -> list[str]:
    """Pôles d'un point de connexion automate : les désignations de ses points de connexion, dans l'ordre."""
    return [pt.marquage for pt in sorted(f.points, key=lambda p: p.ordre)]


def est_multipolaire(f: Fonction) -> bool:
    return len(f.points) > 1


def _points_representes(session: Session, pts: Iterable[PointConnexion]) -> set[uuid.UUID]:
    from sqlalchemy import select

    from tableau.db.schemas import PointAppareil

    ids = [pt.id for pt in pts if pt.id is not None]
    if not ids:
        return set()
    return set(session.scalars(select(PointAppareil.point_id).where(PointAppareil.point_id.in_(ids))))


def definir_poles(session: Session, f: Fonction, liste: Sequence[str]) -> list[PointConnexion]:
    """Pôles du point de connexion automate `f` (EPLAN : point représenté en multipolaire, un point de connexion
    par conducteur) : `liste` donne leurs désignations, `{d}` y valant la désignation du point (`{d}+`, `{d}-`
    → `AI0+`, `AI0-`). Les pôles existants sont renommés dans l'ordre, les nouveaux ajoutés (même point logique
    que le premier : le n-ième port d'un symbole va au n-ième pôle), ceux en trop retirés — refusé si l'un est
    représenté sur une boîte noire. Un seul pôle : le point redevient unipolaire. Les désignations des pôles
    sont uniques sur la carte (la boîte d'automate les retrouve par elles)."""
    if not est_point_automate(f):
        raise ErreurDepot(msg("refus.automates.definir_poles", repere=f.repere))
    d = f.designation or f.nom
    noms = [str(x).replace("{d}", d).strip() for x in liste]
    if not noms:
        raise ErreurDepot(msg("refus.automates.definir_poles.2"))
    for n in noms:
        if not n:
            raise ErreurDepot(msg("refus.automates.definir_poles.5"))
        if len(n) > 40:
            raise ErreurDepot(msg("refus.automates.definir_poles.6"))
    if len(set(noms)) != len(noms):
        raise ErreurDepot(msg("refus.automates.definir_poles.3", liste=', '.join(noms)))
    autres = {pt.marquage: x for x in points_automate_de(f.appareil) if x is not f for pt in x.points}
    for n in noms:
        if n in autres:
            raise ErreurDepot(msg("refus.automates.definir_poles.7", n=n, repere=autres[n].repere))
    existants = sorted(f.points, key=lambda p: p.ordre)
    retires = existants[len(noms):]
    representes = _points_representes(session, retires)
    if representes:
        refuses = [pt.marquage for pt in retires if pt.id in representes]
        raise ErreurDepot(msg("refus.automates.definir_poles.4", liste=', '.join(refuses)))
    modele = existants[0] if existants else None
    if modele is None:
        defaut = _points_de_definition(f.definition)
        logique, nature = (defaut[0].point_logique, defaut[0].nature) if defaut else ("point", "signal")
    else:
        logique, nature = modele.point_logique, modele.nature
    for pt in retires:
        f.points.remove(pt)
    for i, n in enumerate(noms):
        if i < len(existants):
            existants[i].marquage, existants[i].ordre = n, i
        else:
            f.points.append(PointConnexion(marquage=n, point_logique=logique, nature=nature, ordre=i))
    session.flush()
    return sorted(f.points, key=lambda p: p.ordre)


# --- topologie de bus ------------------------------------------------------------------------------------

CHAMPS_HERITES = ("bus", "adresse_station", "systeme", "reseau_physique")
"""Données de bus qu'un port tient du **port principal** de son interface de bus quand il ne les a pas (EPLAN :
le port principal représente l'interface et porte les données de l'échange — réseau physique, Bus-ID… ; on ne
les saisit que sur lui)."""


NOMS_CHAMPS_BUS = {"bus": "automate.champ_bus.bus", "adresse_station": "automate.champ_bus.adresse_station",
                   "systeme": "automate.champ_bus.systeme", "reseau_physique": "automate.champ_bus.reseau_physique"}
"""Nom (gabarit de message) de chaque donnée de bus héritée, pour les constats."""


def est_port_bus(f: Fonction) -> bool:
    return f.type == "bus_automate"


def reglages_port(f: Fonction) -> dict[str, Any]:
    """Données de bus saisies sur un port (onglet « Busdaten » d'EPLAN) : bus (réseau logique, « Logisches Netz:
    Name »), adresse de station (« Bus-ID »), système de bus, réseau physique (« Physisches Netz: Name »),
    interface de bus (« Busschnittstelle: Name »), port principal de l'interface (« Busschnittstelle:
    Hauptanschluss »), sens, maître du bus (« Bus-Port ist Master »)."""
    p = f.proprietes or {}
    return {"bus": f.bus, "adresse_station": f.adresse_station, "systeme": p.get("systeme"),
            "reseau_physique": p.get("reseau_physique"), "interface": p.get("interface"),
            "principal": bool(p.get("principal")), "sens": p.get("sens"), "maitre": bool(p.get("maitre"))}


def ports_interface(f: Fonction) -> list[Fonction]:
    """Ports de bus de l'interface de bus de `f` (EPLAN : « Busschnittstelle », les ports d'un appareil qui
    forment une même interface, X1 P1 et X1 P2 d'un appareil PROFINET) : ceux de la même carte et du même nom
    d'interface, `f` compris ; `[f]` sans nom d'interface."""
    nom = (f.proprietes or {}).get("interface")
    if not nom:
        return [f]
    return [x for x in points_automate_de(f.appareil) if est_port_bus(x) and (x.proprietes or {}).get("interface") == nom]


def port_principal(f: Fonction) -> Fonction | None:
    """Port principal de l'interface de bus du port : le port lui-même s'il n'a pas d'interface, sinon le seul
    port de l'interface marqué principal (None s'il n'y en a aucun ou plusieurs : un constat le signale)."""
    if not (f.proprietes or {}).get("interface"):
        return f
    principaux = [x for x in ports_interface(f) if (x.proprietes or {}).get("principal")]
    return principaux[0] if len(principaux) == 1 else None


def donnees_bus(f: Fonction) -> dict[str, Any]:
    """Données de bus **effectives** d'un port : les siennes, complétées par celles du port principal de son
    interface (`CHAMPS_HERITES`) ; `herite` nomme les champs repris, `port_principal` le port principal."""
    r = reglages_port(f)
    pp = port_principal(f)
    herite: list[str] = []
    if pp is not None and pp is not f:
        rp = reglages_port(pp)
        for k in CHAMPS_HERITES:
            if not r[k] and rp[k]:
                r[k] = rp[k]
                herite.append(k)
    return {**r, "herite": herite, "port_principal": pp.repere if pp is not None else None}


def ports_bus(projet: Projet) -> list[Fonction]:
    """Ports de bus du projet, dans l'ordre des cartes puis des points."""
    return [f for c in cartes(projet) for f in points_automate_de(c) if est_port_bus(f)]


def port_bus_par_repere(projet: Projet, repere: str) -> Fonction:
    f = point_automate_par_repere(projet, repere)
    if not est_port_bus(f):
        raise ErreurDepot(msg("refus.automates.port_bus_par_repere", repere=f.repere))
    return f


def relier_ports(session: Session, a: Fonction, b: Fonction, cable: Appareil | None = None) -> LiaisonBus:
    """Relie deux ports de bus (connexion entre ports de bus de la topologie d'EPLAN), portée au besoin par le
    câble de bus `cable` (un appareil câble du projet). Deux fois la même paire est refusé ; un port relié
    plusieurs fois est permis mais signalé par le contrôle (`automate.port_double`). Les liaisons dessinées au
    schéma n'ont pas à être saisies : elles se déduisent (`liaisons_schema`)."""
    from tableau.db.depot_cables import est_cable

    for f in (a, b):
        if not est_port_bus(f):
            raise ErreurDepot(msg("refus.automates.relier_ports.4", repere=f.repere))
    if a is b:
        raise ErreurDepot(msg("refus.automates.relier_ports", repere=a.repere))
    projet = a.appareil.projet
    if b.appareil.projet_id != projet.id:
        raise ErreurDepot(msg("refus.automates.relier_ports.2", repere=b.repere, repere2=a.repere))
    if any({l.port_a, l.port_b} == {a, b} for l in liaisons_du_port(a)):
        raise ErreurDepot(msg("refus.automates.relier_ports.3", repere=a.repere, repere2=b.repere))
    _verifier_cable_bus(cable, projet, est_cable)
    l = LiaisonBus(projet=projet, port_a=a, port_b=b, cable=cable)
    session.add(l)
    session.flush()
    return l


def _verifier_cable_bus(cable: Appareil | None, projet: Projet, est_cable) -> None:
    if cable is None:
        return
    if cable.projet_id != projet.id:
        raise ErreurDepot(msg("refus.automates.verifier_cable_bus", repere=cable.repere))
    if not est_cable(cable):
        raise ErreurDepot(msg("refus.automates.verifier_cable_bus.2", repere=cable.repere))


def modifier_liaison_bus(session: Session, liaison: LiaisonBus, cable: Appareil | None = INCHANGE) -> None:
    """Change le câble de bus qui porte la liaison (None : aucun)."""
    from tableau.db.depot_cables import est_cable

    if cable is not INCHANGE:
        _verifier_cable_bus(cable, liaison.projet, est_cable)
        liaison.cable = cable
    session.flush()


def supprimer_liaison_bus(session: Session, liaison: LiaisonBus) -> None:
    """Retire la liaison (et de toutes les listes qui la tiennent : projet, ports)."""
    for liste in (liaison.projet.liaisons_bus, liaison.port_a.liaisons_bus_a, liaison.port_b.liaisons_bus_b):
        if liaison in liste:
            liste.remove(liaison)
    if liaison in session:
        session.delete(liaison)
    session.flush()


def _vivante(o) -> bool:
    """Objet ni supprimé ni en cours de suppression dans la session (une liste peut encore le tenir)."""
    from sqlalchemy import inspect

    e = inspect(o)
    return not (e.deleted or e.was_deleted or e.detached)


def liaisons_du_port(f: Fonction) -> list[LiaisonBus]:
    """Liaisons de bus saisies du port, sans celles retirées (ni celles vers un port retiré)."""
    return [l for l in f.liaisons_bus if _vivante(l) and _vivante(l.port_a) and _vivante(l.port_b)]


@dataclass(eq=False)
class LiaisonSchema:
    """Liaison de bus **déduite du schéma** : deux ports de bus reliés par les lignes de liaison dessinées
    (autoconnecting), comme EPLAN déduit la topologie des connexions entre points de connexion de bus. Elle a
    la forme d'une `LiaisonBus` (ports A et B) ; `cable_repere` est le câble dont un trait de définition coupe
    la connexion, s'il en est."""

    port_a: Fonction
    port_b: Fonction
    cable_repere: str | None = None
    id = None
    cable = None
    cable_id = None

    @property
    def port_a_id(self) -> uuid.UUID:
        return self.port_a.id

    @property
    def port_b_id(self) -> uuid.UUID:
        return self.port_b.id


def _cable_liaison(l) -> str | None:
    return l.cable.repere if l.cable is not None else getattr(l, "cable_repere", None)


def texte_liaison(l) -> str:
    return f"{l.port_a.repere} — {l.port_b.repere}" + (f" ({c})" if (c := _cable_liaison(l)) else "")


def liaisons_schema(sc) -> list[LiaisonSchema]:
    """Liaisons de bus déduites du schéma calculé (EPLAN : la topologie du bus se déduit des connexions entre les
    points de connexion des ports de bus) : deux ports de bus de cartes différentes sont reliés quand un point de
    connexion de l'un est relié à un point de connexion de l'autre par une connexion du schéma, directement ou à
    travers des appareils passifs (bornes, fiches : comme le suivi de réseau d'EPLAN, qui continue au-delà de ces
    points). Une liaison par paire de ports, quel que soit le nombre de pôles reliés (lignes A et B d'un PROFIBUS,
    conducteurs d'un câble Ethernet) ; une chaîne de ports dessinée de proche en proche donne une liaison par
    maillon. Les connexions d'un port à lui-même ou entre ports d'une même carte ne comptent pas."""
    port_du_point = {pt.id: f for f in ports_bus(sc.projet) for pt in f.points}
    if not port_du_point:
        return []
    connexions = [c for c in sc.resultat.connexions if c.type == "liaison"]
    # Par potentiel : les connexions de ses bornes ; les bornes qui ne sont pas des ports (bornes, broches) sont au
    # même potentiel, donc traversées.
    par_potentiel: dict[int, list] = {}
    for c in connexions:
        par_potentiel.setdefault(id(c.potentiel), []).append(c)
    paires: dict[frozenset, LiaisonSchema] = {}

    def ajouter(fa: Fonction, fb: Fonction, cable: str | None) -> None:
        if fa.appareil_id == fb.appareil_id:
            return
        cle = frozenset((fa.id, fb.id))
        if cle not in paires:
            a, b = sorted((fa, fb), key=lambda f: (ordre_carte(f.appareil), f.ordre))
            paires[cle] = LiaisonSchema(a, b, cable)
        elif cable and paires[cle].cable_repere is None:
            paires[cle].cable_repere = cable

    for cs in par_potentiel.values():
        vers_passif: dict[Fonction, str | None] = {}  # port relié à une borne passive du potentiel → câble
        for c in cs:
            fa, fb = port_du_point.get(c.a.id), port_du_point.get(c.b.id)
            if fa is not None and fb is not None:
                ajouter(fa, fb, c.cable)
            elif fa is not None or fb is not None:
                f = fa if fa is not None else fb
                if vers_passif.get(f) is None:
                    vers_passif[f] = c.cable
        ports = list(vers_passif)
        for i, fa in enumerate(ports):
            for fb in ports[i + 1:]:
                ajouter(fa, fb, vers_passif[fa] or vers_passif[fb])
    return sorted(paires.values(), key=lambda l: (l.port_a.repere, l.port_b.repere))


def liaisons_bus_projet(projet: Projet, sc=None) -> list[tuple[Any, list[str]]]:
    """Liaisons de bus du projet et leur origine : celles saisies (`saisie` ; `schema` en plus si le schéma les
    dessine aussi) et, le schéma calculé `sc` donné, celles déduites du schéma qui ne sont pas saisies
    (`schema`)."""
    deduites = list(getattr(sc, "liaisons_bus_schema", None) or (liaisons_schema(sc) if sc is not None else []))
    paires_schema = {frozenset((l.port_a_id, l.port_b_id)) for l in deduites}
    resultat: list[tuple[Any, list[str]]] = []
    vues: set = set()
    paires: set = set()
    for f in ports_bus(projet):
        for l in liaisons_du_port(f):
            if l.id in vues:
                continue
            vues.add(l.id)
            cle = frozenset((l.port_a_id, l.port_b_id))
            paires.add(cle)
            resultat.append((l, ["saisie", "schema"] if cle in paires_schema else ["saisie"]))
    resultat += [(l, ["schema"]) for l in deduites if frozenset((l.port_a_id, l.port_b_id)) not in paires]
    return resultat


def _par_port(toutes: Sequence[tuple[Any, list[str]]]) -> dict[uuid.UUID, list[tuple[Any, list[str]]]]:
    index: dict[uuid.UUID, list[tuple[Any, list[str]]]] = {}
    for l, o in toutes:
        index.setdefault(l.port_a_id, []).append((l, o))
        index.setdefault(l.port_b_id, []).append((l, o))
    return index


def _bus_de_liaison(l) -> str:
    return donnees_bus(l.port_a)["bus"] or donnees_bus(l.port_b)["bus"] or ""


def _ethernet(moteur, code: str | None) -> bool:
    if not code:
        return False
    try:
        return moteur.systeme_bus(code).ethernet
    except ValueError:
        return False


def _relies_en_interne(moteur, a: Fonction, b: Fonction, da_: Mapping[str, Any], db_: Mapping[str, Any]) -> bool:
    """Deux ports d'une même carte se relient d'eux-mêmes, comme EPLAN relie automatiquement les ports d'un même
    repère et d'un même système de bus — et, pour un bus Ethernet, de la même interface de bus."""
    if a.appareil_id != b.appareil_id or da_["systeme"] != db_["systeme"]:
        return False
    if _ethernet(moteur, da_["systeme"]):
        return (da_["interface"] or "") == (db_["interface"] or "")
    return True


def reseaux_physiques(projet: Projet, sc=None, toutes: Sequence[tuple[Any, list[str]]] | None = None) -> list[dict[str, Any]]:
    """Réseaux physiques du projet (EPLAN : « Physisches Netz », tous les ports de bus reliés physiquement entre
    eux ; un réseau physique ne porte qu'un système de bus, ses réseaux logiques y sont uniques) : les groupes de
    ports reliés par les liaisons de bus (saisies ou déduites du schéma) et par les liaisons internes d'une carte
    (`_relies_en_interne`). Chaque réseau : son nom (celui saisi sur ses ports — il suffit de le saisir sur un
    port, comme dans EPLAN — `noms` s'ils diffèrent), ses systèmes, ses réseaux logiques (bus), ses ports, ses
    cartes et le nombre de ses liaisons."""
    moteur = moteur_projet(projet)
    ports = ports_bus(projet)
    if toutes is None:
        toutes = liaisons_bus_projet(projet, sc)
    donnees = {f.id: donnees_bus(f) for f in ports}
    parent = {f.id: f.id for f in ports}

    def racine(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def unir(x, y) -> None:
        if x in parent and y in parent:
            parent[racine(x)] = racine(y)

    par_carte: dict[uuid.UUID, list[Fonction]] = {}
    for f in ports:
        par_carte.setdefault(f.appareil_id, []).append(f)
    for fs in par_carte.values():
        for i, a in enumerate(fs):
            for b in fs[i + 1:]:
                if _relies_en_interne(moteur, a, b, donnees[a.id], donnees[b.id]):
                    unir(a.id, b.id)
    for l, _o in toutes:
        unir(l.port_a_id, l.port_b_id)
    groupes: dict[uuid.UUID, list[Fonction]] = {}
    for f in ports:
        groupes.setdefault(racine(f.id), []).append(f)
    resultat = []
    for fs in groupes.values():
        ids = {f.id for f in fs}
        noms = sorted({donnees[f.id]["reseau_physique"] for f in fs if donnees[f.id]["reseau_physique"]}, key=_cle_naturelle)
        cartes_: list[str] = []
        for f in fs:
            if f.appareil.repere not in cartes_:
                cartes_.append(f.appareil.repere)
        resultat.append({"nom": noms[0] if noms else None, "noms": noms,
                         "systemes": sorted({donnees[f.id]["systeme"] for f in fs if donnees[f.id]["systeme"]}),
                         "bus": sorted({donnees[f.id]["bus"] for f in fs if donnees[f.id]["bus"]}, key=_cle_naturelle),
                         "ports": [f.repere for f in fs], "port_ids": [str(f.id) for f in fs], "cartes": cartes_,
                         "liaisons": sum(1 for l, _o in toutes if l.port_a_id in ids)})
    return resultat


def topologie(projet: Projet, sc=None) -> list[dict[str, Any]]:
    """Topologie de bus du projet (navigateur « Topologie de bus » d'EPLAN) : un élément par bus (réseau
    logique ; `""` pour les ports sans bus), avec son système, son maître, ses réseaux physiques, ses
    **stations** (cartes portant un port du bus) dans l'**ordre** déduit des liaisons depuis la station maître
    (parcours en largeur ; une station que les liaisons n'atteignent pas n'a pas d'ordre), leurs ports et les
    liaisons du bus. Le schéma calculé `sc` donné, les liaisons dessinées au schéma comptent avec les saisies
    (origine `schema`). Les données de bus d'un port sont ses données effectives (`donnees_bus` : celles du port
    principal de son interface complètent les siennes)."""
    toutes = liaisons_bus_projet(projet, sc)
    index = _par_port(toutes)
    reseau_du_port = {pid: r["nom"] for r in reseaux_physiques(projet, sc, toutes) for pid in r["port_ids"]}
    par_bus: dict[str, list[Fonction]] = {}
    for f in ports_bus(projet):
        par_bus.setdefault(donnees_bus(f)["bus"] or "", []).append(f)
    liaisons_par_bus: dict[str, list[tuple[Any, list[str]]]] = {}
    for l, o in toutes:
        if l.port_a.appareil in projet.appareils and l.port_b.appareil in projet.appareils:
            liaisons_par_bus.setdefault(_bus_de_liaison(l), []).append((l, o))
    resultat = []
    for nom in sorted(set(par_bus) | set(liaisons_par_bus), key=lambda x: (x == "", _cle_naturelle(x))):
        ports = par_bus.get(nom, [])
        liaisons = sorted(liaisons_par_bus.get(nom, []), key=lambda x: (x[0].port_a.repere, x[0].port_b.repere))
        maitres = [f for f in ports if reglages_port(f)["maitre"]]
        ordre = _ordre_stations(ports, [l for l, _o in liaisons], maitres)
        cartes_bus: dict[uuid.UUID, Appareil] = {}
        for f in ports:
            cartes_bus.setdefault(f.appareil.id, f.appareil)
        stations_ = []
        for ap in sorted(cartes_bus.values(), key=lambda a: (ordre.get(a.id) is None, ordre.get(a.id, 0), ordre_carte(a))):
            pts = [f for f in ports if f.appareil is ap]
            stations_.append({
                "id": str(ap.id), "carte": ap.repere, "ordre": ordre.get(ap.id),
                "station": reglages(ap)["station"],
                "adresse_station": next((x for f in pts if (x := donnees_bus(f)["adresse_station"])), None),
                "maitre": any(reglages_port(f)["maitre"] for f in pts),
                "ports": [_port(f, index, reseau_du_port) for f in pts]})
        systemes = sorted({s for f in ports if (s := donnees_bus(f)["systeme"])})
        reseaux = sorted({r for f in ports if (r := reseau_du_port.get(str(f.id)))}, key=_cle_naturelle)
        resultat.append({"bus": nom or None, "systeme": systemes[0] if len(systemes) == 1 else None, "systemes": systemes,
                         "maitre": maitres[0].repere if maitres else None, "maitres": [f.repere for f in maitres],
                         "reseaux_physiques": reseaux, "stations": stations_,
                         "liaisons": [_liaison(l, o) for l, o in liaisons]})
    return resultat


def _port(f: Fonction, index: Mapping[uuid.UUID, list] | None = None, reseau_du_port: Mapping[str, Any] | None = None) -> dict[str, Any]:
    r = donnees_bus(f)
    relie = []
    for l, o in (index.get(f.id, []) if index is not None else [(x, ["saisie"]) for x in liaisons_du_port(f)]):
        autre = l.port_b if l.port_a is f else l.port_a
        relie.append({"liaison": str(l.id) if l.id is not None else None, "port": autre.repere, "port_id": str(autre.id),
                      "cable": _cable_liaison(l), "origines": o})
    return {"id": str(f.id), "port": f.designation, "repere": f.repere, **r, "saisi": reglages_port(f),
            "reseau_physique_calcule": (reseau_du_port or {}).get(str(f.id)), "relie_a": relie}


def _liaison(l, origines: Sequence[str] = ("saisie",)) -> dict[str, Any]:
    return {"id": str(l.id) if l.id is not None else None, "a": l.port_a.repere, "a_id": str(l.port_a_id), "b": l.port_b.repere,
            "b_id": str(l.port_b_id), "cable": _cable_liaison(l), "cable_id": str(l.cable_id) if l.cable_id else None,
            "bus": _bus_de_liaison(l) or None, "origines": list(origines)}


def _ordre_stations(ports: Sequence[Fonction], liaisons: Sequence, maitres: Sequence[Fonction]) -> dict[uuid.UUID, int]:
    """Ordre des stations d'un bus : la station maître 0, puis les stations dans l'ordre où les liaisons les
    atteignent (parcours en largeur, voisins dans l'ordre de leur repère)."""
    if not maitres:
        return {}
    voisins: dict[uuid.UUID, set[uuid.UUID]] = {}
    reperes = {f.appareil.id: f.appareil.repere for f in ports}
    for l in liaisons:
        a, b = l.port_a.appareil, l.port_b.appareil
        reperes.setdefault(a.id, a.repere)
        reperes.setdefault(b.id, b.repere)
        if a.id != b.id:
            voisins.setdefault(a.id, set()).add(b.id)
            voisins.setdefault(b.id, set()).add(a.id)
    depart = maitres[0].appareil.id
    ordre = {depart: 0}
    file = [depart]
    while file:
        x = file.pop(0)
        for y in sorted(voisins.get(x, ()), key=lambda i: reperes[i]):
            if y not in ordre:
                ordre[y] = len(ordre)
                file.append(y)
    return ordre


def _norm_valeur(v: Any) -> str:
    return re.sub(r"\s+", "", str(v)).casefold()


def controler_interfaces(moteur, ap: Appareil, points: Sequence[Fonction]) -> list[Constat]:
    """Contrôles des interfaces de bus d'une carte (vérifiables en ligne), comme les messages d'EPLAN :
    interface sans port principal ou à plusieurs (P004071), données d'un port différentes de celles du port
    principal de son interface (P004040 : données contradictoires), port d'un bus Ethernet sans nom
    d'interface (P004092)."""
    c: list[Constat] = []
    ports = [f for f in points if est_port_bus(f)]
    interfaces: dict[str, list[Fonction]] = {}
    for f in ports:
        if (nom := (f.proprietes or {}).get("interface")):
            interfaces.setdefault(nom, []).append(f)
    for nom, fs in interfaces.items():
        principaux = [f for f in fs if (f.proprietes or {}).get("principal")]
        liste = ", ".join(f.designation or f.nom for f in (principaux or fs))
        if not principaux:
            c.append(erreur("automate.interface_principal", msg("automate.interface_principal.aucun", interface=nom,
                                                                liste=liste), ap.repere))
        elif len(principaux) > 1:
            c.append(erreur("automate.interface_principal", msg("automate.interface_principal.plusieurs", interface=nom,
                                                                n=len(principaux), liste=liste), ap.repere))
            continue
        else:
            pp = principaux[0]
            rp = reglages_port(pp)
            for f in fs:
                if f is pp:
                    continue
                r = reglages_port(f)
                champ = next((k for k in CHAMPS_HERITES if r[k] and rp[k] and _norm_valeur(r[k]) != _norm_valeur(rp[k])), None)
                if champ is not None:
                    c.append(avertissement("automate.interface_contradiction", msg(
                        "automate.interface_contradiction", interface=nom, champ=msg(NOMS_CHAMPS_BUS[champ]),
                        valeur=r[champ], principal=pp.designation or pp.nom, autre=rp[champ]), f.repere))
    for f in ports:
        d = donnees_bus(f)
        if not d["interface"] and _ethernet(moteur, d["systeme"]):
            c.append(avertissement("automate.interface_sans_nom", msg("automate.interface_sans_nom",
                                                                      valeur=f.designation or f.nom, systeme=d["systeme"]), f.repere))
    return c


def controler_ports(moteur, ap: Appareil, points: Sequence[Fonction],
                    liaisons: Mapping[uuid.UUID, list[tuple[Any, list[str]]]] | None = None) -> list[Constat]:
    """Contrôles locaux des ports de bus d'une carte : adresse de station hors de la plage du système de bus,
    port relié plusieurs fois, liaison entre ports de bus différents ou de même sens (vérifiée sur le port A
    de la liaison), interfaces de bus (`controler_interfaces`). `liaisons` : les liaisons de chaque port
    (`liaisons_bus_projet`, avec celles déduites du schéma) ; à défaut, ses liaisons saisies (vérification en
    ligne, sans le schéma)."""
    from tableau.standard.moteur import adresse_station_valide

    c: list[Constat] = []
    for f in points:
        if not est_port_bus(f):
            continue
        r = donnees_bus(f)
        if r["systeme"] and f.adresse_station:
            try:
                systeme = moteur.systeme_bus(r["systeme"])
            except ValueError as exc:
                c.append(avertissement("automate.bus_plage", str(exc), f.repere))
            else:
                if not adresse_station_valide(systeme, f.adresse_station):
                    plage = (msg("automate.plage.ip") if systeme.adresse == "ip" else msg(
                        "automate.plage.entier", minimum=systeme.minimum, maximum=systeme.maximum,
                        suffixes=f" ({'/'.join(systeme.suffixes)})" if systeme.suffixes else ""))
                    c.append(erreur("automate.bus_plage", msg("automate.bus_plage", adresse_station=f.adresse_station,
                                                              systeme=systeme.code, plage=plage), f.repere))
        du_port = liaisons.get(f.id, []) if liaisons is not None else [(l, ["saisie"]) for l in liaisons_du_port(f)]
        if len(du_port) > 1:
            c.append(erreur("automate.port_double", msg("automate.port_double", n=len(du_port),
                                                        liste=", ".join(sorted(texte_liaison(l) for l, _o in du_port))), f.repere))
        for l in (x for x, _o in du_port if x.port_a is f):
            b = l.port_b
            bus_b = donnees_bus(b)["bus"]
            if r["bus"] and bus_b and r["bus"] != bus_b:
                c.append(erreur("automate.liaison_bus", msg("automate.liaison_bus.bus", a=r["bus"], b=bus_b,
                                                            liaison=texte_liaison(l)), f.repere))
            elif r["sens"] and r["sens"] == reglages_port(b)["sens"]:
                c.append(avertissement("automate.liaison_bus", msg("automate.liaison_bus.sens", sens=r["sens"],
                                                                   liaison=texte_liaison(l)), f.repere))
    c += controler_interfaces(moteur, ap, points)
    return c


def controler_poles(ap: Appareil, points: Sequence[Fonction]) -> list[Constat]:
    """Point multipolaire représenté (hors vue d'ensemble) dont des pôles ne le sont pas : avertissement."""
    from tableau.db.depot_schemas import point_du_port

    b = boite_automate_de(ap)
    boites = [x for x in (b.boites_noires if b is not None else []) if not est_vue_ensemble(x)]
    c: list[Constat] = []
    for f in points:
        if not est_multipolaire(f):
            continue
        represente: set[uuid.UUID] = set()
        for pl in f.placements:
            if est_vue_ensemble(pl):
                continue
            represente |= {pt.id for port in pl.symbole.ports if (pt := point_du_port(pl, port.nom)) is not None}
        for bx in [*boites, *(x for x in f.boites_noires if not est_vue_ensemble(x))]:
            represente |= {pa.point_id for pa in bx.points}
        mien = {pt.id for pt in f.points}
        if represente & mien and mien - represente:
            manquants = [pt.marquage for pt in sorted(f.points, key=lambda p: p.ordre) if pt.id not in represente]
            c.append(avertissement("automate.poles", msg("automate.poles", valeur=f.designation or f.nom,
                                                         n=len(manquants), liste=", ".join(manquants)), f.repere))
    return c


def controler_topologie(sc, moteur, toutes: Sequence[tuple[Any, list[str]]] | None = None) -> None:
    """Contrôles globaux de la topologie de bus, des réseaux physiques et des stations (appelé par
    `calculer_automates`) : bus sans maître (deux stations au moins), plusieurs maîtres, systèmes de bus
    différents sur un bus, station que les liaisons n'atteignent pas depuis le maître ; réseaux physiques
    (`controler_reseaux`) ; CPU des stations (`controler_cpus`)."""
    for t in topologie(sc.projet, sc):
        if not t["bus"]:
            continue
        if len(t["maitres"]) > 1:
            sc.constats.append(erreur("automate.bus_maitres", msg("automate.bus_maitres", bus=t["bus"], n=len(t["maitres"]),
                                                                  liste=", ".join(t["maitres"])), t["maitres"][0]))
        elif not t["maitres"] and len(t["stations"]) > 1:
            sc.constats.append(avertissement("automate.bus_sans_maitre", msg("automate.bus_sans_maitre", bus=t["bus"],
                                                                             n=len(t["stations"])), t["stations"][0]["carte"]))
        if len(t["systemes"]) > 1:
            sc.constats.append(avertissement("automate.bus_systeme", msg("automate.bus_systeme", bus=t["bus"],
                                                                         liste=", ".join(t["systemes"])), t["stations"][0]["carte"]))
        if t["maitres"] and t["liaisons"]:
            hors = [x["carte"] for x in t["stations"] if x["ordre"] is None]
            if hors:
                sc.constats.append(info("automate.bus_non_relie", msg("automate.bus_non_relie", bus=t["bus"], n=len(hors),
                                                                      liste=", ".join(hors)), t["maitre"]))
        if len(t["reseaux_physiques"]) > 1:  # EPLAN : maître et esclaves d'un réseau logique dans un même réseau physique
            sc.constats.append(avertissement("automate.reseau_logique", msg(
                "automate.reseau_logique", bus=t["bus"], liste=", ".join(t["reseaux_physiques"])), t["stations"][0]["carte"]))
    controler_reseaux(sc, toutes)
    controler_cpus(sc)


def controler_reseaux(sc, toutes: Sequence[tuple[Any, list[str]]] | None = None) -> None:
    """Contrôles des réseaux physiques, comme les messages d'EPLAN : réseau physique sans nom (P004110), liaison
    entre ports de réseaux physiques de noms différents (P004111), ports d'un même nom de réseau physique non
    reliés entre eux (P004104), adresse de station (Bus-ID) en double dans un réseau physique (P004072 ; en
    double dans un même bus, c'est `automate.station_doublon`)."""
    projet = sc.projet
    if toutes is None:
        toutes = liaisons_bus_projet(projet, sc)
    reseaux = reseaux_physiques(projet, sc, toutes)
    signales: set[str] = set()
    for l, _o in toutes:
        na, nb = donnees_bus(l.port_a)["reseau_physique"], donnees_bus(l.port_b)["reseau_physique"]
        if na and nb and na != nb:
            signales.add(str(l.port_a_id))
            sc.constats.append(erreur("automate.reseau_physique", msg("automate.reseau_physique.liaison", a=na, b=nb,
                                                                      liaison=texte_liaison(l)), l.port_a.repere))
    par_nom: dict[str, list[dict[str, Any]]] = {}
    ports = {str(f.id): f for f in ports_bus(projet)}
    for r in reseaux:
        if len(r["noms"]) > 1 and not signales & set(r["port_ids"]):
            sc.constats.append(erreur("automate.reseau_physique", msg("automate.reseau_physique.noms", liste=", ".join(r["noms"]),
                                                                      ports=", ".join(r["ports"])), r["ports"][0]))
        if r["nom"]:
            par_nom.setdefault(r["nom"], []).append(r)
        elif r["liaisons"]:
            sc.constats.append(info("automate.reseau_sans_nom", msg("automate.reseau_sans_nom", n=len(r["ports"]),
                                                                    liste=", ".join(r["ports"])), r["ports"][0]))
        # Adresse de station en double dans le réseau physique, hors des doublons d'un même bus.
        par_adresse: dict[str, list[Fonction]] = {}
        for i in r["port_ids"]:
            f = ports[i]
            if f.adresse_station:
                par_adresse.setdefault(_normaliser(f.adresse_station), []).append(f)
        for fs in par_adresse.values():
            if len({f.appareil_id for f in fs}) < 2:
                continue
            par_bus: dict[str, set] = {}
            for f in fs:
                if (b := donnees_bus(f)["bus"]):
                    par_bus.setdefault(b.casefold(), set()).add(f.appareil_id)
            if any(len(x) > 1 for x in par_bus.values()):
                continue  # déjà signalé dans le bus (automate.station_doublon)
            sc.constats.append(erreur("automate.reseau_station_doublon", msg(
                "automate.reseau_station_doublon", adresse_station=fs[0].adresse_station, reseau=r["nom"] or msg("commun.aucun"),
                liste=", ".join(f.repere for f in fs)), fs[0].repere))
    for nom, rs in par_nom.items():
        if len(rs) > 1:
            sc.constats.append(avertissement("automate.reseau_non_relie", msg(
                "automate.reseau_non_relie", reseau=nom, n=len(rs), liste=" | ".join(", ".join(r["ports"]) for r in rs)),
                rs[0]["ports"][0]))


def controler_cpus(sc) -> None:
    """Contrôles des CPU, comme EPLAN : nom de CPU attribué plusieurs fois dans une station (P004094 ; plusieurs
    CPU sans nom ne se distinguent pas), carte qui nomme une CPU absente de sa station, carte d'une station à
    plusieurs CPU qui n'en nomme aucune (ses adresses ne se rattachent à aucune CPU)."""
    for st in stations(sc.projet):
        par_nom: dict[str | None, list[str]] = {}
        for x in st["cpus_detail"]:
            par_nom.setdefault(x["nom"], []).append(x["repere"])
        for nom, reperes in par_nom.items():
            if len(reperes) < 2:
                continue
            if nom is None:
                sc.constats.append(erreur("automate.cpu_doublon", msg("automate.cpu_doublon", station=st["station"],
                                                                      liste=", ".join(reperes)), reperes[0]))
            else:
                sc.constats.append(erreur("automate.cpu_doublon", msg("automate.cpu_doublon.nom", station=st["station"], nom=nom,
                                                                      liste=", ".join(reperes)), reperes[0]))
        noms = {x["nom"] for x in st["cpus_detail"] if x["nom"]}
        for c in st["cartes"]:
            if c["repere"] in st["cpus"]:
                continue
            inconnus = [n for n in c["noms_cpu"] if n not in noms]
            if inconnus:
                sc.constats.append(avertissement("automate.cpu_inconnue", msg(
                    "automate.cpu_inconnue", station=st["station"], liste=", ".join(inconnus)), c["repere"]))
            elif not c["noms_cpu"] and len(st["cpus"]) > 1:
                sc.constats.append(avertissement("automate.carte_sans_cpu", msg(
                    "automate.carte_sans_cpu", station=st["station"], n=len(st["cpus"])), c["repere"]))


# --- changement d'article d'une carte --------------------------------------------------------------------


def changer_article(session: Session, carte: Appareil, article: str, appliquer: bool = True) -> dict[str, Any]:
    """Change l'article d'une carte d'automate existante, comme le remplacement d'article d'EPLAN : la boîte
    d'automate porte le nouvel article, et ses points se **reprennent par désignation** — adresse,
    mnémonique, texte de fonction, bus, pôles et représentations gardés ; le point prend le modèle du nouvel
    article (définition, voie du modèle si elle n'avait pas été changée, pôles du modèle s'il en donne).
    Rapport : `repris`, `en_trop` (points de la carte que le nouvel article n'a pas : gardés, sans modèle),
    `manquants` (points du nouvel article absents de la carte : créés), `conflits` (type de signal différent,
    pôle retiré mais représenté). Rien n'est écrit s'il y a un conflit, ni si `appliquer` est faux : le rapport
    dit `ecrit`."""
    from tableau.db.depot_projets import _fonctions_de_l_article

    b = boite_automate_de(carte)
    if b is None:
        raise ErreurDepot(msg("refus.automates.changer_article", repere=carte.repere))
    art = _article(session, carte.projet.profil, article)
    if not article_est_automate(art):
        raise ErreurDepot(msg("refus.automates.changer_article.2", cle=art.cle))
    ancien = b.articles[0].article if b.articles else None
    modeles = {g.designation: g for g in art.fonctions if g.designation and g.definition.type in TYPES_POINT_AUTOMATE}
    existants = {f.designation: f for f in points_automate_de(carte) if f.designation}
    rapport: dict[str, Any] = {"carte": carte.repere, "avant": ancien.cle if ancien else None, "apres": art.cle,
                               "repris": [], "en_trop": [], "manquants": [], "conflits": []}
    reprises: list[tuple[Fonction, Any]] = []
    for d, f in existants.items():
        g = modeles.get(d)
        if g is None:
            rapport["en_trop"].append({"point": f.repere, "signal": signal(f)})
            continue
        if g.definition.type != f.type:
            rapport["conflits"].append({"point": f.repere, "motif": f"type de signal {TYPES_POINT_AUTOMATE[g.definition.type]} "
                                        f"dans l'article {art.cle}, {signal(f)} sur la carte"})
            continue
        n = len(g.points) or 1  # sans points dans le modèle : le point de la définition, un pôle
        if n < len(f.points):
            retires = sorted(f.points, key=lambda p: p.ordre)[n:]
            if _points_representes(session, retires):
                rapport["conflits"].append({"point": f.repere, "motif": f"{len(f.points)} pôles sur la carte, {n} "
                                            f"dans l'article {art.cle} : pôle(s) représenté(s) à retirer d'abord"})
                continue
        rapport["repris"].append({"point": f.repere, "adresse": f.adresse, "mnemonique": f.mnemonique})
        reprises.append((f, g))
    for d, g in modeles.items():
        if d not in existants:
            rapport["manquants"].append({"point": f"{carte.repere}:{d}", "signal": TYPES_POINT_AUTOMATE[g.definition.type]})
    ecrit = appliquer and not rapport["conflits"] and (ancien is not art or bool(rapport["manquants"]))
    rapport["ecrit"] = ecrit
    if not ecrit:
        return rapport
    principale = next((g for g in art.fonctions if g.definition.type == "boite_automate"), None)
    if b.articles:
        b.articles[0].article = art
    else:
        from tableau.db.projets import ArticleFonction

        b.articles.append(ArticleFonction(article=art, quantite=1, ordre=0))
    b.gabarit = principale
    for f, g in reprises:
        voie = (f.proprietes or {}).get("voie")
        ancienne_voie = f.gabarit.voie if f.gabarit is not None else None
        f.gabarit, f.definition = g, g.definition
        if voie is None or voie == ancienne_voie:
            proprietes = {k: v for k, v in (f.proprietes or {}).items() if k != "voie"}
            if g.voie is not None:
                proprietes["voie"] = g.voie
            f.proprietes = proprietes
        if g.points:  # pôles du modèle : désignations et points du gabarit
            definir_poles(session, f, [p.marquage for p in g.points])
            for pt, gp in zip(sorted(f.points, key=lambda p: p.ordre), g.points, strict=True):
                pt.gabarit_point, pt.point_logique, pt.nature = gp, gp.point_logique, gp.nature
        else:  # point de la définition : un seul pôle, désigné comme le point
            if len(f.points) != 1 or f.points[0].marquage != f.designation:
                definir_poles(session, f, [f.designation])
            for pt in f.points:
                pt.gabarit_point = None
    for d, f in existants.items():
        if d not in modeles:
            f.gabarit = None  # point en trop : gardé, comme un point ajouté à la main
    if rapport["manquants"]:
        ordre = 1 + max((x.ordre for x in carte.fonctions), default=-1)
        voulus = {x["point"].rsplit(":", 1)[1] for x in rapport["manquants"]}
        for i, f in enumerate(x for x in _fonctions_de_l_article(art) if x.designation in voulus and x.type in TYPES_POINT_AUTOMATE):
            f.ordre = ordre + i
            carte.fonctions.append(f)
    session.flush()
    return rapport


# --- adressage ---------------------------------------------------------------------------------------


def _format(carte: Appareil, code: str | None = None) -> FormatAdresse:
    try:
        return moteur_projet(carte.projet).format_adresse(code or format_carte(carte)[0])
    except ValueError as exc:
        raise ErreurDepot(str(exc)) from None


def calculer_adresses(carte: Appareil, depart: int, fmt: FormatAdresse) -> tuple[dict[uuid.UUID, str], int]:
    """Adresses des points de la carte depuis l'octet `depart`, et nombre d'octets occupés. Dans la zone des
    entrées : les entrées TOR (`bits_par_octet` par octet), puis les entrées analogiques (`octets_analogique`
    octets chacune, la première sur un multiple de `octets_analogique`) ; de même pour les sorties.
    L'alimentation n'a pas d'adresse."""
    points = points_automate_de(carte)
    adresses: dict[uuid.UUID, str] = {}
    taille = 0
    for _zone, tor, ana in ZONES:
        g_tor, g_ana = Gabarit(getattr(fmt, CHAMPS_FORMAT[tor])), Gabarit(getattr(fmt, CHAMPS_FORMAT[ana]))
        pts_tor = [f for f in points if f.type == tor]
        for i, f in enumerate(pts_tor):
            adresses[f.id] = g_tor.formater({"octet": depart + i // fmt.bits_par_octet, "bit": i % fmt.bits_par_octet})
        octets = -(-len(pts_tor) // fmt.bits_par_octet)
        pts_ana = [f for f in points if f.type == ana]
        oa = fmt.octets_analogique
        debut_ana = -(-(depart + octets) // oa) * oa  # une voie analogique commence sur un mot
        for k, f in enumerate(pts_ana):
            adresses[f.id] = g_ana.formater({"octet": debut_ana + k * oa})
        taille = max(taille, (debut_ana - depart + len(pts_ana) * oa) if pts_ana else octets)
    return adresses, taille


def _adresses_libres(points: list[Fonction], adresses: Mapping[uuid.UUID, str]) -> dict[uuid.UUID, str]:
    """Adresses des points encore sans adresse (« seulement les adresses manquantes ») : chacun reçoit, dans
    l'ordre des points, la première adresse calculée de son type qu'aucun autre point de la carte ne porte déjà
    (après suppression de I3 puis ajout d'une entrée, le nouveau point reçoit l'adresse libérée, pas celle de son
    rang, déjà prise)."""
    prises = {_normaliser(f.adresse) for f in points if f.adresse}
    par_type: dict[str, list[str]] = {}
    for f in points:
        if f.id in adresses:
            par_type.setdefault(f.type, []).append(adresses[f.id])
    libres: dict[uuid.UUID, str] = {}
    for f in points:
        if f.adresse or f.id not in adresses:
            continue
        nouvelle = next((a for a in par_type[f.type] if _normaliser(a) not in prises), None)
        if nouvelle is not None:
            prises.add(_normaliser(nouvelle))
            libres[f.id] = nouvelle
    return libres


def adresser(session: Session, cartes_: Iterable[Appareil], debut: int | None = None, format: str | None = None,
             manquants: bool = False) -> list[tuple[Fonction, str | None, str]]:
    """Adresse les points des cartes, dans l'ordre donné (commande « adresser » d'EPLAN).

    Sans `debut`, chaque carte part de son adresse de départ, ou suit la carte précédente de la même station
    (la première à l'octet 0) ; avec `debut`, la première carte part de `debut` et les suivantes se suivent.
    L'adresse de départ utilisée est gardée sur la carte, et `format` aussi s'il est donné. Avec
    `manquants`, seuls les points sans adresse en reçoivent une. Retourne les changements
    (point, ancienne adresse, nouvelle)."""
    if debut is not None and debut < 0:
        raise ErreurDepot(msg("refus.automates.adresser"))
    changements: list[tuple[Fonction, str | None, str]] = []
    suivant: dict[tuple[str, str], int] = {}
    for k, carte in enumerate(cartes_):
        if not est_carte(carte):
            raise ErreurDepot(msg("refus.automates.adresser.2", repere=carte.repere))
        r = reglages(carte)
        fmt = _format(carte, format)
        station = domaines_adresse(carte)[0]  # la station, et la CPU dans une station à plusieurs CPU
        if debut is not None:
            depart = debut if k == 0 else suivant.get(station, debut)
        elif r["adresse_depart"] is not None:
            depart = int(r["adresse_depart"])
        else:
            depart = suivant.get(station, 0)
        regler_carte(session, carte, adresse_depart=depart, **({"format": fmt.code} if format else {}))
        adresses, taille = calculer_adresses(carte, depart, fmt)
        suivant[station] = depart + max(taille, 1)
        points = points_automate_de(carte)
        if manquants:
            adresses = _adresses_libres(points, adresses)
        for f in points:
            nouvelle = adresses.get(f.id)
            if nouvelle is None or (manquants and f.adresse) or f.adresse == nouvelle:
                continue
            changements.append((f, f.adresse, nouvelle))
            f.adresse = nouvelle
    session.flush()
    return changements


# --- contrôles ---------------------------------------------------------------------------------------


def _normaliser(adresse: str) -> str:
    return re.sub(r"\s+", "", adresse).upper()


def type_d_adresse(adresse: str, fmt: FormatAdresse) -> str | None:
    """Type de point dont le gabarit du format lit l'adresse (`%IW2` → `entree_analogique`), sinon None."""
    texte = adresse.strip()
    for t, champ in CHAMPS_FORMAT.items():
        lu = Gabarit(getattr(fmt, champ)).lire(texte, _MOTIFS, re.IGNORECASE)
        if lu is not None and int(lu.get("bit", 0)) < fmt.bits_par_octet:
            return t
    return None


def a_supprimer(objet: Appareil | Fonction) -> bool:
    """Carte ou point « marqué pour suppression » (« Zum Löschen markiert » d'EPLAN, propriété 20186) : l'import AML
    l'a trouvé dans le projet mais pas dans le fichier. Rien n'est supprimé : la liste d'affectation et le contrôle
    `automate.a_supprimer` le montrent, l'utilisateur supprime ou démarque."""
    return bool((objet.proprietes or {}).get("a_supprimer"))


def marquer_a_supprimer(session: Session, objet: Appareil | Fonction, valeur: bool = True) -> bool:
    """Marque (ou démarque) une carte ou un point automate pour suppression ; vrai si la marque a changé."""
    if isinstance(objet, Appareil) and not est_carte(objet) or isinstance(objet, Fonction) and not est_point_automate(objet):
        raise ErreurDepot(msg("refus.automates.a_supprimer", repere=objet.repere))
    if a_supprimer(objet) == bool(valeur):
        return False
    props = dict(objet.proprietes or {})
    if valeur:
        props["a_supprimer"] = True
    else:
        props.pop("a_supprimer", None)
    objet.proprietes = props
    session.flush()
    return True


def controler_carte(moteur, ap: Appareil, points: list[Fonction] | None = None,
                    liaisons: Mapping[uuid.UUID, list] | None = None) -> list[Constat]:
    """Contrôles propres à une carte d'automate (vérifiables en ligne) : boîte d'automate, format
    d'adresse (celui de la carte, sinon de sa station), désignation, bus et type de signal de chaque point,
    adresse lue par le format, points sans adresse, ports de bus (plage d'adresse de station, liaisons),
    pôles d'un point multipolaire non représentés. Les doublons entre cartes (adresse, mnémonique,
    emplacement, station de bus) et la topologie de bus restent à `calculer_automates`. `liaisons` : les liaisons
    de bus de chaque port, avec celles déduites du schéma (`controler_ports`)."""
    points = points_automate_de(ap) if points is None else points
    if not points and boite_automate_de(ap) is None:
        return []
    c: list[Constat] = []
    if boite_automate_de(ap) is None:
        c.append(avertissement("automate.sans_boite", msg("automate.sans_boite"), ap.repere))
    try:
        fmt = moteur.format_adresse(format_carte(ap)[0])
    except ValueError as exc:
        c.append(erreur("automate.format", str(exc), ap.repere))
        fmt = moteur.format_adresse()
    sans_adresse = []
    for f in points:
        if not f.designation:
            c.append(erreur("automate.designation", msg("automate.designation", nom=f.nom), ap.repere))
        if f.type == "bus_automate":
            if not donnees_bus(f)["bus"]:
                c.append(info("automate.bus_sans_nom", msg("automate.bus_sans_nom", valeur=f.designation or f.nom), ap.repere))
        elif f.bus or f.adresse_station:
            c.append(avertissement("automate.bus", msg("automate.bus", signal=signal(f)), f.repere))
        if not f.adresse:
            if f.type not in TYPES_POINT_AUTOMATE_SANS_ADRESSE:
                sans_adresse.append(f)
            continue
        if f.type in TYPES_POINT_AUTOMATE_SANS_ADRESSE:
            cle = "automate.type_signal.alimentation" if f.type == "alimentation_automate" else "automate.type_signal.bus"
            c.append(avertissement("automate.type_signal", msg(cle, adresse=f.adresse), f.repere))
            continue
        lu = type_d_adresse(f.adresse, fmt)
        if lu is None:
            c.append(avertissement("automate.hors_format", msg("automate.hors_format", adresse=f.adresse, code=fmt.code), f.repere))
        elif lu != f.type:
            c.append(erreur("automate.type_signal", msg("automate.type_signal.adresse_type",
                                                        adresse=f.adresse, type_point=TYPES_POINT_AUTOMATE[lu], signal=signal(f)), f.repere))
    if sans_adresse:
        c.append(info("automate.sans_adresse", msg("automate.sans_adresse", n=len(sans_adresse),
                                                   liste=", ".join(f.designation or f.nom for f in sans_adresse)), ap.repere))
    marques = [f for f in points if a_supprimer(f)]  # marqués pour suppression (import AML), comme le contrôle 004029 d'EPLAN
    if a_supprimer(ap):
        c.append(avertissement("automate.a_supprimer", msg("automate.a_supprimer.carte"), ap.repere))
    elif marques:
        c.append(avertissement("automate.a_supprimer", msg("automate.a_supprimer.points", n=len(marques),
                                                           liste=", ".join(f.designation or f.nom for f in marques)), ap.repere))
    c += controler_ports(moteur, ap, points, liaisons)
    c += controler_poles(ap, points)
    return c


def doublons_cartes(cartes_: Iterable[Appareil]) -> list[tuple[Constat, set[uuid.UUID]]]:
    """Doublons entre cartes d'automate (`calculer_automates`, et la vérification en ligne sur les cartes de la
    station et des bus de la carte touchée) : adresse et mnémonique en double dans une CPU (une station),
    emplacement occupé deux fois, adresse de station en double sur un bus. Chaque constat vient avec les cartes
    qu'il met en cause (la vérification en ligne ne garde que ceux de la carte touchée)."""
    par_adresse: dict[tuple[str, str, str], list[Fonction]] = {}
    par_mnemonique: dict[tuple[str, str, str], list[Fonction]] = {}
    par_emplacement: dict[tuple[str, str, str], list[Appareil]] = {}
    par_station_bus: dict[tuple[str, str], list[Fonction]] = {}
    for ap in sorted(cartes_, key=lambda a: a.repere):
        points = points_automate_de(ap)
        r = reglages(ap)
        automate = r["station"] or ""
        domaines = domaines_adresse(ap)  # adresses et mnémoniques uniques par CPU (par station si une seule CPU)
        if r["emplacement"]:
            par_emplacement.setdefault((automate, r["chassis"] or "", r["emplacement"]), []).append(ap)
        for f in points:
            for st, cpu in domaines:
                if f.mnemonique:
                    par_mnemonique.setdefault((st, cpu, f.mnemonique.casefold()), []).append(f)
                if f.adresse:
                    par_adresse.setdefault((st, cpu, _normaliser(f.adresse)), []).append(f)
            if f.type == "bus_automate" and (d := donnees_bus(f))["bus"] and d["adresse_station"]:
                par_station_bus.setdefault((d["bus"].casefold(), _normaliser(d["adresse_station"])), []).append(f)

    def qualifier(a: str, cpu: str = ""):
        if cpu:
            return msg("automate.station_cpu", station=a, cpu=cpu)
        return msg("automate.station", station=a) if a else ""

    c: list[tuple[Constat, set[uuid.UUID]]] = []
    for (automate, cpu, _), fs in par_adresse.items():
        if len(fs) > 1:
            c.append((erreur("automate.adresse_doublon", msg("automate.adresse_doublon", adresse=fs[0].adresse,
                                                             station=qualifier(automate, cpu), liste=", ".join(f.repere for f in fs)),
                             fs[0].repere), {f.appareil_id for f in fs}))
    for (automate, cpu, _), fs in par_mnemonique.items():
        if len(fs) > 1:
            c.append((avertissement("automate.mnemonique_doublon", msg(
                "automate.mnemonique_doublon", mnemonique=fs[0].mnemonique, station=qualifier(automate, cpu),
                liste=", ".join(f.repere for f in fs)), fs[0].repere), {f.appareil_id for f in fs}))
    for (automate, chassis, emplacement), aps in par_emplacement.items():
        if len(aps) > 1:
            ou = (msg("automate.chassis_emplacement", chassis=chassis, emplacement=emplacement) if chassis
                  else msg("automate.emplacement", emplacement=emplacement))
            c.append((erreur("automate.emplacement_doublon", msg(
                "automate.emplacement_doublon", ou=ou, n=len(aps), station=qualifier(automate),
                liste=", ".join(a.repere for a in aps)), aps[0].repere), {a.id for a in aps}))
    for fs in par_station_bus.values():
        if len({f.appareil.id for f in fs}) > 1:  # deux ports d'une même carte partagent son adresse de station
            d = donnees_bus(fs[0])
            c.append((erreur("automate.station_doublon", msg(
                "automate.station_doublon", adresse_station=d["adresse_station"], bus=d["bus"],
                liste=", ".join(f.repere for f in fs)), fs[0].repere), {f.appareil_id for f in fs}))
    return c


def cartes_voisines(session: Session, projet: Projet, touchees: Iterable[Appareil]) -> list[Appareil]:
    """Cartes à comparer aux cartes touchées (vérification en ligne des doublons) : celles de leurs stations et
    celles qui ont un port sur l'un de leurs bus."""
    from sqlalchemy.orm import selectinload

    touchees = [ap for ap in touchees if est_carte(ap)]
    if not touchees:
        return []
    stations_ = {reglages(ap)["station"] or "" for ap in touchees}
    bus = {d["bus"].casefold() for ap in touchees for f in points_automate_de(ap)
           if est_port_bus(f) and (d := donnees_bus(f))["bus"]}
    # Appareils du projet et leurs fonctions en deux requêtes (les CPU de la station se cherchent parmi eux).
    toutes = [ap for ap in session.scalars(select(Appareil).where(Appareil.projet_id == projet.id)
                                           .options(selectinload(Appareil.fonctions))).unique() if est_carte(ap)]
    retenues = {ap.id: ap for ap in touchees}
    for ap in toutes:
        if (reglages(ap)["station"] or "") in stations_ or (bus and any(
                est_port_bus(f) and (d := donnees_bus(f))["bus"] and d["bus"].casefold() in bus
                for f in points_automate_de(ap))):
            retenues.setdefault(ap.id, ap)
    return list(retenues.values())


def calculer_automates(sc, places: Mapping[uuid.UUID, list]) -> None:
    """Constats des automates (appelé par `calculer_schema`) : points sans boîte d'automate, désignation
    manquante, adresse en double dans une même station, adresse d'un autre type de signal ou hors format,
    mnémonique en double, points sans adresse, points non placés d'une carte utilisée, emplacement occupé
    deux fois, carte sans emplacement, et bus (point de bus sans bus, adresse de station en double sur un
    bus, bus ou adresse de station hors d'un point de bus)."""
    moteur = moteur_projet(sc.projet)
    sc.liaisons_bus_schema = liaisons_schema(sc)
    toutes = liaisons_bus_projet(sc.projet, sc)
    index = _par_port(toutes)
    sans_emplacement: list[Appareil] = []
    cartes_: list[Appareil] = []
    for ap in sorted(sc.projet.appareils, key=lambda a: a.repere):
        points = points_automate_de(ap)
        if not points and boite_automate_de(ap) is None:
            continue
        cartes_.append(ap)
        sc.automates[ap.id] = points
        sc.constats += controler_carte(moteur, ap, points, index)
        r = reglages(ap)
        if not r["emplacement"] and r["station"]:
            sans_emplacement.append(ap)
        libres = [f for f in points if not places.get(f.id)]
        if sc.pages and libres and len(libres) < len(points):
            sc.constats.append(info("automate.non_place", msg("automate.non_place", n=len(libres), liste=", ".join(
                f"{f.designation or f.nom} ({signal(f)})" for f in libres)), ap.repere))
    doublons = doublons_cartes(cartes_)
    sc.constats += [c for c, _ in doublons if c.regle != "automate.station_doublon"]
    for ap in sans_emplacement:
        sc.constats.append(info("automate.sans_emplacement", msg("automate.sans_emplacement"), ap.repere))
    sc.constats += [c for c, _ in doublons if c.regle == "automate.station_doublon"]
    controler_topologie(sc, moteur, toutes)


# --- vue d'ensemble automate (SPS-Übersicht) -----------------------------------------------------------


def est_vue_ensemble(representation) -> bool:
    """Représentation de vue d'ensemble : comme dans EPLAN, elle est reconnue à son type de page
    (`vue_ensemble`) ; toute autre page (multipolaire, unifilaire…) porte la représentation multipolaire."""
    page = getattr(representation, "page", None)
    return page is not None and page.type == "vue_ensemble"


def _place_du_point(representation, f: Fonction) -> tuple[uuid.UUID, float] | None:
    """Clé et abscisse de la représentation du point `f` : le point de connexion d'appareil dans une boîte
    d'automate, ou le symbole placé quand le point est dessiné seul."""
    points = getattr(representation, "points", None)
    if points is None:  # symbole placé
        return (representation.id, representation.x)
    pa = next((pa for pa in points if pa.point.fonction_id == f.id), None)
    return None if pa is None else (pa.id, pa.x)


def representations_point(sc, f: Fonction) -> tuple[list[tuple], list[tuple]]:
    """Représentations du point de connexion automate : (vues d'ensemble, multipolaires), chacune
    `(clé, page, abscisse)`."""
    vues, multi = [], []
    for r in sc.representations.get(f.id, []):
        place = _place_du_point(r, f)
        if place is None:
            continue
        (vues if est_vue_ensemble(r) else multi).append((place[0], r.page, place[1]))
    return vues, multi


def calculer_renvois_automate(sc, renvoi) -> None:
    """Renvois croisés entre la vue d'ensemble automate et la représentation multipolaire de chaque point de
    connexion automate (appelé par `calculer_schema`), comme les renvois d'EPLAN : la vue d'ensemble renvoie
    à la page où le point est câblé, et chaque point câblé renvoie à la vue d'ensemble. Constats : point
    seulement en vue d'ensemble, point sans vue d'ensemble, point en vue d'ensemble plusieurs fois."""
    for points in sc.automates.values():
        if not points:
            continue
        carte = points[0].appareil
        sans_multipolaire, sans_vue = [], []
        une_vue = False
        for f in points:
            vues, multi = representations_point(sc, f)
            une_vue = une_vue or bool(vues)
            for cle, page, _x in vues:
                sc.renvois_point_automate[cle] = [renvoi(p2, x2, page) for _c, p2, x2 in multi]
            for cle, page, _x in multi:
                sc.renvois_point_automate[cle] = [renvoi(p2, x2, page) for _c, p2, x2 in vues]
            if len(vues) > 1:
                sc.constats.append(erreur("automate.vue_ensemble_doublon", msg("automate.vue_ensemble_doublon",
                                                                               valeur=f.designation or f.nom, n=len(vues)), f.repere))
            if vues and not multi:
                sans_multipolaire.append(f)
            elif multi and not vues:
                sans_vue.append(f)
        if sans_multipolaire:
            sc.constats.append(avertissement("automate.sans_multipolaire", msg(
                "automate.sans_multipolaire", n=len(sans_multipolaire),
                liste=", ".join(f.designation or f.nom for f in sans_multipolaire)), carte.repere))
        if une_vue and sans_vue:
            sc.constats.append(info("automate.sans_vue_ensemble", msg(
                "automate.sans_vue_ensemble", n=len(sans_vue), liste=", ".join(f.designation or f.nom for f in sans_vue)),
                carte.repere))


def poser_vue_ensemble(session: Session, carte: Appareil, page, x: float = 40, y: float = 60, cote: str = "haut",
                       pas: float = 10.0, designations: Iterable[str] = ()) -> Any:
    """Pose la vue d'ensemble de la carte sur une page de vue d'ensemble (« générer la vue d'ensemble
    automate » d'EPLAN) : une boîte d'automate portant tous ses points de connexion automate (ou ceux
    de `designations`), avec leur adresse, leur mnémonique et leur texte de fonction."""
    from tableau.db.depot_boites_noires import poser_boite_noire

    if not est_carte(carte):
        raise ErreurDepot(msg("refus.automates.poser_vue_ensemble", repere=carte.repere))
    if page.type != "vue_ensemble":
        raise ErreurDepot(msg("refus.automates.poser_vue_ensemble.2", type=page.type))
    boite = assurer_boite_automate(session, carte)
    if boite is None:
        raise ErreurDepot(msg("refus.automates.poser_vue_ensemble.3", code=carte.projet.profil.code))
    designations = list(designations)
    points = [f for f in points_automate_de(carte) if not designations or f.designation in designations]
    profondeur = _profondeur_vue(carte, points)
    taille = {"hauteur": profondeur} if cote in ("haut", "bas") else {"largeur": profondeur}
    return poser_boite_noire(session, page, boite, x, y, cote, pas, designations=designations, **taille)


def _profondeur_vue(carte: Appareil, points: Sequence[Fonction]) -> float:
    """Profondeur de la boîte de vue d'ensemble : les textes des points (désignation, adresse, mnémonique,
    texte de fonction) et leur renvoi y tiennent."""
    from tableau.db.depot_boites_noires import PROFONDEUR_AUTOMATE
    from tableau.db.nomenclature import texte_langue
    from tableau.schemas.rendu import LARGEUR_CARACTERE

    langue = carte.projet.langue
    longueur = max((len(" ".join(t for t in (f.designation or f.nom, f.adresse, f.mnemonique,
                                             texte_langue(f.libelle, langue)) if t)) for f in points), default=0)
    return max(PROFONDEUR_AUTOMATE, LARGEUR_CARACTERE * 2.2 * longueur + 10)


# --- éditeur et liste des entrées-sorties --------------------------------------------------------------


def lire_carte(session: Session, carte: Appareil, sc=None) -> dict[str, Any]:
    """Carte telle que la montre l'éditeur d'automate : réglages (format d'adresse et d'où il vient : la carte,
    sa station ou le standard ; carte CPU), puis une ligne par point de connexion automate, dans l'ordre :
    type de signal, adresse, mnémonique, texte de fonction, pôles, données de bus d'un port et ses liaisons,
    cibles raccordées, potentiel, représentations."""
    from tableau.db.depot_borniers import _cibles
    from tableau.db.depot_schemas import calculer_schema, nom_page
    from tableau.db.nomenclature import texte_langue

    if sc is None:
        sc = calculer_schema(session, carte.projet)
    langue = carte.projet.langue
    r = reglages(carte)
    propre, source = format_carte(carte)
    index = _par_port(liaisons_bus_projet(carte.projet, sc))
    try:
        fmt = _format(carte).code
    except ErreurDepot:
        fmt = propre
    points = []
    for rang, f in enumerate(points_automate_de(carte), 1):
        reps = sc.representations.get(f.id, [])
        cibles = [c for pt in f.points for c in _cibles(sc, pt.id)]
        potentiels = sorted({p.libelle for pt in f.points if (p := sc.potentiel_point(pt.id)) is not None})
        sig = signal(f)
        points.append({
            "id": str(f.id), "rang": rang, "point": f.designation, "repere": f.repere, "type": sig,
            "definition": f.definition.code if f.definition else None, "adresse": f.adresse, "mnemonique": f.mnemonique,
            "texte": texte_langue(f.libelle, langue), "voie": (f.proprietes or {}).get("voie"), "type_donnees": TYPES_DONNEES.get(sig),
            "bus": f.bus, "adresse_station": f.adresse_station, "poles": poles(f),
            **({k: v for k, v in reglages_port(f).items() if k not in ("bus", "adresse_station")} if est_port_bus(f) else {}),
            "donnees_bus": ({k: v for k, v in donnees_bus(f).items()} if est_port_bus(f) else None),
            "liaisons": _port(f, index)["relie_a"] if est_port_bus(f) else [],
            "cibles": cibles, "potentiel": ", ".join(potentiels) or None, "representations": len(reps),
            "pages": sorted({nom_page(x.page) for x in reps}),
            "vue_ensemble": sorted({nom_page(x.page) for x in reps if est_vue_ensemble(x)}),
            "a_supprimer": a_supprimer(f),
        })
    b = boite_automate_de(carte)
    art = b.articles[0].article if b is not None and b.articles else None
    return {
        "id": str(carte.id), "repere": carte.repere, "a_supprimer": a_supprimer(carte), "station": r["station"], "chassis": r["chassis"],
        "emplacement": r["emplacement"], "adresse_depart": r["adresse_depart"], "format": fmt,
        "format_carte": r["format"], "format_source": source, "cpu": est_cpu(carte),
        "cpu_station": (c.repere if (c := cpu_de(carte.projet, r["station"])) is not None else None),
        "noms_cpu": noms_cpu(carte), "nom_cpu": nom_cpu(carte), "traitee_par": [x.repere for x in cpus_de_carte(carte)],
        "boite": None if b is None else {
            "id": str(b.id), "definition": b.definition.code if b.definition else None,
            "articles": [{"article": af.article.cle, "quantite": af.quantite} for af in b.articles]},
        "article": art.cle if art else None, "reference": art.reference if art else None,
        "points": points,
    }


# --- import d'une table de mnémoniques (échange avec le logiciel d'automate) ---------------------------

COLONNES_MNEMONIQUES: dict[str, tuple[str, ...]] = {
    "adresse": ("adresse", "address", "operande", "operand", "e/a", "i/o"),
    "mnemonique": ("mnemonique", "symbole", "symbol", "nom", "name", "adresse symbolique", "symbolische adresse"),
    "texte": ("texte", "texte de fonction", "commentaire", "comment", "kommentar", "funktionstext", "description"),
}
"""En-têtes reconnus d'une table de mnémoniques (table d'affectation exportée d'un logiciel d'automate)."""


def _entete(texte: str) -> str | None:
    t = "".join(c for c in unicodedata.normalize("NFD", texte.strip().casefold()) if not unicodedata.combining(c))
    return next((cle for cle, noms in COLONNES_MNEMONIQUES.items() if t in noms), None)


def _lignes_csv(contenu: str | bytes, delimiteur: str | None = None) -> list[dict[str, str]]:
    """Table de mnémoniques (csv) → lignes `{adresse, mnemonique, texte}`. Les colonnes sont reconnues à
    leur en-tête ; sans en-tête reconnu, elles sont lues dans l'ordre adresse, mnémonique, texte."""
    if isinstance(contenu, bytes):
        contenu = contenu.decode("utf-8-sig", errors="replace")
    contenu = contenu.lstrip("﻿")
    if delimiteur is None:
        premiere = next((l for l in contenu.splitlines() if l.strip()), "")
        delimiteur = max((";", ",", "\t"), key=premiere.count) if premiere else ";"
    brutes = [l for l in csv.reader(io.StringIO(contenu, newline=""), delimiter=delimiteur) if any(x.strip() for x in l)]
    if not brutes:
        return []
    colonnes = [_entete(x) for x in brutes[0]]
    if "adresse" in colonnes:
        brutes = brutes[1:]
    else:
        colonnes = ["adresse", "mnemonique", "texte"]
    lignes = []
    for brute in brutes:
        ligne = {c: brute[i].strip() for i, c in enumerate(colonnes) if c is not None and i < len(brute)}
        lignes.append({c: ligne.get(c, "") for c in COLONNES_MNEMONIQUES})
    return lignes


def importer_mnemoniques(session: Session, projet: Projet, contenu: str | bytes, station: str | None = None,
                         appliquer: bool = True, remplacer: bool = False, forcer: bool = False,
                         delimiteur: str | None = None, lignes: Sequence[Mapping[str, str]] | None = None) -> dict[str, Any]:
    """Importe une table de mnémoniques (`adresse` → `mnemonique`, `texte` de fonction), comme l'import de
    la table d'affectation d'EPLAN depuis le logiciel d'automate.

    Chaque ligne est rapprochée d'un point de connexion automate **par son adresse** (dans la station
    `station` si donnée). Rapport : `appliques`, `ignores` (adresse inconnue, rien à changer) et `conflits`
    (adresse vide ou en double, mnémonique déjà saisi — sauf `remplacer` — ou déjà porté par un autre
    point). **Rien n'est écrit** si un conflit subsiste (sauf `forcer`) ou si `appliquer` est faux
    (simulation) : le rapport dit `ecrit`. `lignes` : lignes déjà lues (`{adresse, mnemonique, texte}`, liste
    d'affectation SDF, SEQ, ASC : `depot_automates_liste`) à la place du csv. Une adresse sans `%` (STEP 7) retrouve
    le point dont l'adresse en a un."""
    from tableau.db.nomenclature import texte_langue

    points: dict[str, list[Fonction]] = {}
    sans_pourcent: dict[str, list[Fonction]] = {}
    mnemoniques: dict[str, Fonction] = {}
    for carte in cartes(projet, station):
        for f in points_automate_de(carte):
            if f.adresse:
                points.setdefault(_normaliser(f.adresse), []).append(f)
                sans_pourcent.setdefault(_normaliser(f.adresse).lstrip("%"), []).append(f)
            if f.mnemonique:
                mnemoniques.setdefault(f.mnemonique.casefold(), f)
    appliques, ignores, conflits, prevus = [], [], [], []
    vus: dict[str, int] = {}
    for n, ligne in enumerate(_lignes_csv(contenu, delimiteur) if lignes is None else lignes, 1):
        base = {"ligne": n, "adresse": ligne["adresse"], "mnemonique": ligne["mnemonique"]}
        if not ligne["adresse"]:
            conflits.append({**base, "motif": "adresse vide"})
            continue
        fs = points.get(_normaliser(ligne["adresse"])) or sans_pourcent.get(_normaliser(ligne["adresse"]).lstrip("%"), [])
        if not fs:
            ignores.append({**base, "motif": "adresse inconnue"})
            continue
        if len(fs) > 1:
            conflits.append({**base, "point": ", ".join(f.repere for f in fs), "motif": "adresse en double"})
            continue
        f = fs[0]
        detail = {**base, "point": f.repere}
        mnemonique = ligne["mnemonique"]
        if mnemonique:
            if (precedente := vus.get(mnemonique.casefold())) is not None:
                conflits.append({**detail, "motif": f"mnémonique déjà donné ligne {precedente}"})
                continue
            autre = mnemoniques.get(mnemonique.casefold())
            if autre is not None and autre is not f:
                conflits.append({**detail, "motif": f"mnémonique déjà porté par {autre.repere}"})
                continue
            if f.mnemonique and f.mnemonique != mnemonique and not remplacer:
                conflits.append({**detail, "motif": f"mnémonique déjà saisi ({f.mnemonique})"})
                continue
            vus[mnemonique.casefold()] = n
        texte = ligne["texte"]
        change = {}
        if mnemonique and mnemonique != f.mnemonique:
            change["mnemonique"] = mnemonique
        # Texte égal aux espaces près : gardé (les exports retirent ses sauts de ligne, comme EPLAN).
        if texte and " ".join(texte.split()) != " ".join((texte_langue(f.libelle, projet.langue) or "").split()):
            change["texte"] = texte
        if not change:
            ignores.append({**detail, "motif": "rien à changer"})
            continue
        prevus.append((f, change))
        appliques.append({**detail, "texte": texte or None, "champs": sorted(change)})
    ecrit = bool(prevus) and appliquer and (not conflits or forcer)
    if ecrit:
        for f, change in prevus:
            modifier_point_automate(session, f, **change)
        session.flush()
    return {"lignes": len(appliques) + len(ignores) + len(conflits), "ecrit": ecrit, "appliques": appliques,
            "ignores": ignores, "conflits": conflits}


__all__ = [
    "a_supprimer", "marquer_a_supprimer",
    "SENS_PORT", "changer_article", "controler_poles", "controler_ports", "controler_topologie", "cpu_de", "definir_poles",
    "est_cpu", "est_multipolaire", "est_port_bus", "format_carte", "modifier_liaison_bus", "liaisons_du_port", "poles", "port_bus_par_repere",
    "ports_bus", "regler_station", "reglages_port", "relier_ports", "stations", "supprimer_liaison_bus", "texte_liaison",
    "topologie",
    "CHAMPS_HERITES", "LiaisonSchema", "controler_cpus", "controler_interfaces", "controler_reseaux", "cpus_de_carte",
    "cpus_station", "domaines_adresse", "noms_cpu", "donnees_bus", "liaisons_bus_projet", "liaisons_schema", "nom_cpu", "port_principal",
    "ports_interface", "reseaux_physiques",
    "COLONNES_MNEMONIQUES", "INCHANGE", "adresser", "ajouter_points_automate", "article_est_automate", "assurer_boite_automate",
    "boite_automate_de", "calculer_adresses", "calculer_automates", "calculer_renvois_automate", "cartes", "creer_carte",
    "est_carte", "est_point_automate", "est_vue_ensemble", "importer_mnemoniques", "lire_carte", "modifier_point_automate",
    "ordre_carte", "point_automate_par_repere", "points_automate_de", "poser_vue_ensemble", "regler_carte", "reglages",
    "representations_point", "signal", "type_d_adresse", "type_signal",
]
