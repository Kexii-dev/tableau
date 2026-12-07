"""Bus de terrain des automates, comme EPLAN : liaisons de bus déduites des lignes du schéma (autoconnecting entre
ports de bus, à travers bornes), interfaces de bus et port principal, réseaux physiques distincts des réseaux
logiques, plusieurs CPU d'une même station, import AutomationML de la topologie (aller-retour), macros, API et
ligne de commande (SQLite et PostgreSQL)."""

from __future__ import annotations

import xml.etree.ElementTree as ET

import pytest

from tableau.db.depot import ErreurDepot
from tableau.db.depot_automates import (
    adresser,
    ajouter_points_automate,
    cpus_de_carte,
    creer_carte,
    domaines_adresse,
    donnees_bus,
    format_carte,
    liaisons_schema,
    lire_carte,
    modifier_point_automate,
    point_automate_par_repere,
    port_principal,
    regler_carte,
    relier_ports,
    reseaux_physiques,
    stations,
    supprimer_liaison_bus,
    topologie,
)
from tableau.db.depot_cables import creer_cable
from tableau.db.depot_projets import ajouter_appareil, ajouter_bornes, creer_projet
from tableau.db.depot_schemas import (
    calculer_schema,
    creer_page,
    dessiner_liaison,
    placer,
)

from .test_projets import charger_demo

S01 = "=A1+S01"
DOC = "=A1+S01&EFS"


def _pt(p, repere):
    return point_automate_par_repere(p, repere)


def _regles(sc, prefixe="automate."):
    return sorted((c.regle, c.objet, c.message) for c in sc.constats if c.regle.startswith(prefixe))


def _codes(session, projet, prefixe="automate."):
    return {c.regle for c in calculer_schema(session, projet).constats if c.regle.startswith(prefixe)}


def _bus(session):
    """Bus PN1 (PROFINET) : la CPU -A1 (port X1 ajouté, maître), les coupleurs -A3 et -A4 (ports X1, X2), sans
    liaison saisie ; un bornier -X5 et un câble de bus -W1."""
    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Projet un")
    a1 = creer_carte(session, p, "acme:CPU-4E2S", "-A1", S01, station="API1", chassis="0", emplacement="1")
    ajouter_points_automate(session, a1, "bus", designations=["X1"])
    creer_carte(session, p, "acme:BK-PN-8E", "-A3", S01, station="API1", chassis="1", emplacement="1")
    creer_carte(session, p, "acme:BK-PN-8E", "-A4", S01, station="API1", chassis="2", emplacement="1")
    for repere, ip in (("-A1:X1", "192.168.0.1"), ("-A3:X1", "192.168.0.3"), ("-A4:X1", "192.168.0.4")):
        modifier_point_automate(session, _pt(p, repere), bus="PN1", adresse_station=ip, systeme="PROFINET")
    for repere in ("-A3:X2", "-A4:X2"):
        modifier_point_automate(session, _pt(p, repere), systeme="PROFINET")
    modifier_point_automate(session, _pt(p, "-A1:X1"), maitre=True)
    x5 = ajouter_appareil(session, p, identifiant="-X5", structure=S01)
    ajouter_bornes(session, x5, "acme:TB-2.5-GR", 2)
    creer_cable(session, p, "acme:CBL-5G1.5", "-W1", S01)
    return p


@pytest.fixture
def bus(session):
    return _bus(session)


def _dessiner(session, p):
    """Page 1 : -A1:X1 relié à -A3:X1 par une ligne ; -A3:X2 relié à -A4:X1 à travers la borne -X5:1."""
    page = creer_page(session, p, "1", "Bus", DOC)
    placer(session, page, _pt(p, "-A1:X1"), 60, 100)  # port en (65, 100)
    placer(session, page, _pt(p, "-A3:X1"), 120, 100)  # (125, 100)
    placer(session, page, _pt(p, "-A3:X2"), 180, 100)  # (185, 100)
    borne = next(f for f in next(a for a in p.appareils if a.identifiant == "-X5").fonctions if f.designation == "1")
    placer(session, page, borne, 207.5, 60)  # ports en (210, 60) et (210, 70)
    placer(session, page, _pt(p, "-A4:X1"), 240, 100)  # (245, 100)
    dessiner_liaison(session, page, 65, 100, 125, 100)
    dessiner_liaison(session, page, 185, 100, 210, 70)
    dessiner_liaison(session, page, 210, 60, 245, 100)
    return page


# --- liaisons de bus déduites du schéma ---------------------------------------------------------------


def test_liaisons_deduites_du_schema(bus, session):
    """Comme EPLAN, la topologie se déduit des connexions dessinées entre les ports de bus, directement ou à
    travers une borne ; une liaison saisie que le schéma dessine aussi garde les deux origines."""
    p = bus
    sc = calculer_schema(session, p)
    assert liaisons_schema(sc) == []
    t = topologie(p, sc)[0]
    assert [s["ordre"] for s in t["stations"]] == [0, None, None]
    _dessiner(session, p)
    sc = calculer_schema(session, p)
    assert [(l.port_a.repere, l.port_b.repere) for l in liaisons_schema(sc)] == [
        ("=A1+S01-A1:X1", "=A1+S01-A3:X1"), ("=A1+S01-A3:X2", "=A1+S01-A4:X1")]
    t = topologie(p, sc)[0]
    assert [(s["carte"], s["ordre"]) for s in t["stations"]] == [("=A1+S01-A1", 0), ("=A1+S01-A3", 1), ("=A1+S01-A4", 2)]
    assert [(x["a"], x["b"], x["origines"], x["id"]) for x in t["liaisons"]] == [
        ("=A1+S01-A1:X1", "=A1+S01-A3:X1", ["schema"], None), ("=A1+S01-A3:X2", "=A1+S01-A4:X1", ["schema"], None)]
    assert "automate.bus_non_relie" not in _codes(session, p)
    # Sans le schéma (topologie saisie seule), les liaisons dessinées ne comptent pas.
    assert topologie(p)[0]["liaisons"] == []
    # Une liaison saisie sur la même paire : une seule liaison, des deux origines ; une liaison saisie en plus d'une
    # liaison dessinée vers un autre port fait un port relié deux fois.
    l = relier_ports(session, _pt(p, "-A3:X1"), _pt(p, "-A1:X1"))
    t = topologie(p, calculer_schema(session, p))[0]
    assert [(x["a"], x["origines"]) for x in t["liaisons"]] == [
        ("=A1+S01-A3:X1", ["saisie", "schema"]), ("=A1+S01-A3:X2", ["schema"])]
    supprimer_liaison_bus(session, l)
    relier_ports(session, _pt(p, "-A4:X1"), _pt(p, "-A1:X1"))
    regles = _regles(calculer_schema(session, p))
    assert ("automate.port_double", "=A1+S01-A1:X1",
            "port relié 2 fois : =A1+S01-A1:X1 — =A1+S01-A3:X1, =A1+S01-A4:X1 — =A1+S01-A1:X1") in regles
    # Liste des E/S : les liaisons du port, avec leur origine.
    x1 = next(x for x in lire_carte(session, next(a for a in p.appareils if a.identifiant == "-A3"))["points"]
              if x["point"] == "X1")
    assert [(r["port"], r["origines"]) for r in x1["liaisons"]] == [("=A1+S01-A1:X1", ["schema"])]


# --- interfaces de bus et port principal --------------------------------------------------------------


def test_interface_de_bus_et_port_principal(bus, session):
    """EPLAN : les ports d'une interface de bus (même nom d'interface sur la carte) suivent les données de bus de
    son port principal ; une interface a exactement un port principal ; les données d'un autre port ne
    contredisent pas celles du port principal ; un port Ethernet a un nom d'interface."""
    p = bus
    x1, x2 = _pt(p, "-A3:X1"), _pt(p, "-A3:X2")
    assert ("automate.interface_sans_nom", "=A1+S01-A3:X1", "port de bus X1 (profinet) sans nom d'interface de bus") in _regles(
        calculer_schema(session, p))
    modifier_point_automate(session, x1, interface="PN", principal=True)
    modifier_point_automate(session, x2, interface="PN")
    assert port_principal(x2) is x1 and port_principal(x1) is x1
    d = donnees_bus(x2)
    assert (d["bus"], d["adresse_station"], d["systeme"], d["herite"], d["port_principal"]) == (
        "PN1", "192.168.0.3", "profinet", ["bus", "adresse_station"], "=A1+S01-A3:X1")
    codes = _codes(session, p)
    assert "automate.bus_sans_nom" not in {c.regle for c in calculer_schema(session, p).constats if c.objet == "=A1+S01-A3"}
    assert not codes & {"automate.interface_principal", "automate.interface_contradiction"}
    # Le second port de l'interface est dans le bus PN1, sur la même station que le premier.
    t = topologie(p)[0]
    a3 = next(s for s in t["stations"] if s["carte"] == "=A1+S01-A3")
    assert [x["port"] for x in a3["ports"]] == ["X1", "X2"] and a3["adresse_station"] == "192.168.0.3"
    assert a3["ports"][1]["saisi"]["bus"] is None and a3["ports"][1]["bus"] == "PN1"
    # Données contradictoires (EPLAN P004040).
    modifier_point_automate(session, x2, adresse_station="192.168.0.9")
    assert ("automate.interface_contradiction", "=A1+S01-A3:X2",
            "interface de bus PN : adresse de station 192.168.0.9, 192.168.0.3 sur le port principal X1") in _regles(
        calculer_schema(session, p))
    modifier_point_automate(session, x2, adresse_station="")
    # Aucun port principal, puis deux (EPLAN P004071).
    modifier_point_automate(session, x1, principal=False)
    assert port_principal(x2) is None and donnees_bus(x2)["bus"] is None
    assert ("automate.interface_principal", "=A1+S01-A3", "interface de bus PN sans port principal (X1, X2)") in _regles(
        calculer_schema(session, p))
    modifier_point_automate(session, x1, principal=True)
    modifier_point_automate(session, x2, principal=True)
    assert ("automate.interface_principal", "=A1+S01-A3", "interface de bus PN : 2 ports principaux (X1, X2)") in _regles(
        calculer_schema(session, p))
    # Vérification en ligne : les règles d'interface sont locales à la carte.
    from tableau.regles import CATALOGUE

    assert all(CATALOGUE[c].en_ligne for c in ("automate.interface_principal", "automate.interface_contradiction",
                                                  "automate.interface_sans_nom"))
    assert not CATALOGUE["automate.reseau_physique"].en_ligne
    # Refus : données de port sur un autre point.
    with pytest.raises(ErreurDepot, match="n'est pas un port de bus"):
        modifier_point_automate(session, _pt(p, "-A3:I0"), interface="PN")


# --- réseaux physiques et réseaux logiques -------------------------------------------------------------


def test_reseaux_physiques(bus, session):
    """EPLAN : un réseau physique est l'ensemble des ports reliés physiquement (nommé sur un port au moins) ; le
    bus d'un port est son réseau logique, unique dans le réseau physique."""
    p = bus
    _dessiner(session, p)
    sc = calculer_schema(session, p)
    (r,) = [x for x in reseaux_physiques(p, sc) if x["liaisons"]]
    # -A3:X1 et -A3:X2 (même carte, même système, même interface — vide) se relient d'eux-mêmes.
    assert (r["nom"], r["systemes"], r["bus"], r["cartes"], r["liaisons"]) == (
        None, ["profinet"], ["PN1"], ["=A1+S01-A1", "=A1+S01-A3", "=A1+S01-A4"], 2)
    assert ("automate.reseau_sans_nom", "=A1+S01-A1:X1",
            ("réseau physique sans nom (5 ports reliés : =A1+S01-A1:X1, =A1+S01-A3:X1, =A1+S01-A3:X2, =A1+S01-A4:X1, "
             "=A1+S01-A4:X2)")) in _regles(sc)
    # Nommé sur un seul port, comme EPLAN : tout le réseau prend ce nom.
    modifier_point_automate(session, _pt(p, "-A1:X1"), reseau_physique="ETH1")
    sc = calculer_schema(session, p)
    assert [x["nom"] for x in reseaux_physiques(p, sc) if x["liaisons"]] == ["ETH1"]
    t = topologie(p, sc)[0]
    assert t["reseaux_physiques"] == ["ETH1"]
    assert t["stations"][2]["ports"][0]["reseau_physique_calcule"] == "ETH1"
    assert "automate.reseau_sans_nom" not in _codes(session, p)
    # Deux noms de réseau physique dans des ports reliés ; sur les deux bouts d'une liaison (P004111).
    modifier_point_automate(session, _pt(p, "-A4:X1"), reseau_physique="ETH2")
    regles = _regles(calculer_schema(session, p))
    assert ("automate.reseau_physique", "=A1+S01-A1:X1",
            ("ports reliés entre eux sous plusieurs noms de réseau physique (ETH1, ETH2) : =A1+S01-A1:X1, =A1+S01-A3:X1, "
             "=A1+S01-A3:X2, =A1+S01-A4:X1, =A1+S01-A4:X2")) in regles
    modifier_point_automate(session, _pt(p, "-A3:X2"), reseau_physique="ETH1")
    regles = _regles(calculer_schema(session, p))
    assert [r[1:] for r in regles if r[0] == "automate.reseau_physique"] == [(
        "=A1+S01-A3:X2", "liaison =A1+S01-A3:X2 — =A1+S01-A4:X1 entre deux réseaux physiques différents (ETH1, ETH2)")]
    modifier_point_automate(session, _pt(p, "-A4:X1"), reseau_physique="")
    # Même nom sur deux parties non reliées (P004104) ; même adresse de station dans le réseau physique, hors du
    # même bus (P004072).
    creer_carte(session, p, "acme:BK-PN-8E", "-A6", S01, station="API2")
    modifier_point_automate(session, _pt(p, "-A6:X1"), reseau_physique="ETH1", systeme="profinet", bus="PN2",
                            adresse_station="192.168.0.4")
    regles = _regles(calculer_schema(session, p))
    assert any(r[0] == "automate.reseau_non_relie" and r[2].startswith("réseau physique ETH1 : 2 parties non reliées")
               for r in regles)
    assert not [r for r in regles if r[0] == "automate.reseau_station_doublon"]  # pas reliés : réseaux distincts
    relier_ports(session, _pt(p, "-A4:X2"), _pt(p, "-A6:X1"))
    regles = _regles(calculer_schema(session, p))
    assert ("automate.reseau_station_doublon", "=A1+S01-A4:X1",
            "adresse de station 192.168.0.4 en double dans le réseau physique ETH1 : =A1+S01-A4:X1, =A1+S01-A6:X1") in regles
    assert not [r for r in regles if r[0] == "automate.reseau_non_relie"]
    # Un réseau logique sur deux réseaux physiques (P004103).
    supprimer_liaison_bus(session, next(iter(_pt(p, "-A6:X1").liaisons_bus)))
    modifier_point_automate(session, _pt(p, "-A6:X1"), bus="PN1", reseau_physique="ETH9", adresse_station="192.168.0.6")
    assert ("automate.reseau_logique", "=A1+S01-A1", "bus PN1 sur plusieurs réseaux physiques (ETH1, ETH9)") in _regles(
        calculer_schema(session, p))


# --- plusieurs CPU d'une station ----------------------------------------------------------------------


def test_plusieurs_cpu_dans_une_station(session):
    """EPLAN : « CPU: Name » — une CPU porte son nom, une autre carte les noms des CPU qui traitent ses signaux ;
    les adresses sont uniques par CPU ; le nom de CPU est unique dans la station."""
    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Projet un")
    a1 = creer_carte(session, p, "acme:CPU-4E2S", "-A1", S01, station="API1", chassis="0", emplacement="1", cpu=True,
                     cpus=["CPU1"])
    a2 = creer_carte(session, p, "acme:CPU-4E2S", "-A2", S01, station="API1", chassis="0", emplacement="2")
    regler_carte(session, a2, cpu=True, cpus="CPU2", format="ea")
    a3 = creer_carte(session, p, "acme:AIO-2E2S", "-A3", S01, station="API1", chassis="0", emplacement="3", cpus=["CPU2"])
    a4 = creer_carte(session, p, "acme:AIO-2E2S", "-A4", S01, station="API1", chassis="0", emplacement="4")
    assert [c.repere for c in cpus_de_carte(a3)] == ["=A1+S01-A2"] and cpus_de_carte(a4) == []
    assert format_carte(a3) == ("ea", "station") and format_carte(a4) == (None, "standard")
    assert domaines_adresse(a1) == [("API1", "CPU1")] and domaines_adresse(a3) == [("API1", "CPU2")]
    st = stations(p)[0]
    assert [(x["repere"], x["nom"]) for x in st["cpus_detail"]] == [("=A1+S01-A1", "CPU1"), ("=A1+S01-A2", "CPU2")]
    assert [(c["repere"], c["traitee_par"]) for c in st["cartes"]][2:] == [("=A1+S01-A3", ["=A1+S01-A2"]), ("=A1+S01-A4", [])]
    # Une CPU n'a qu'un nom.
    with pytest.raises(ErreurDepot, match="qu'un nom de CPU"):
        regler_carte(session, a1, cpus=["CPU1", "CPU3"])
    # Adresses par CPU : la même adresse dans deux CPU n'est pas un doublon ; dans la même CPU, si.
    regler_carte(session, a3, adresse_depart=10)
    adresser(session, [a1, a2, a3])
    assert _pt(p, "-A1:I0").adresse == "%I0.0" and _pt(p, "-A2:I0").adresse == "E0.0"
    regles = _regles(calculer_schema(session, p))
    assert not [r for r in regles if r[0] == "automate.adresse_doublon"]
    assert ("automate.carte_sans_cpu", "=A1+S01-A4", "station API1 à 2 CPU : la carte ne nomme pas la CPU qui la traite") in regles
    modifier_point_automate(session, _pt(p, "-A3:AI0"), adresse="EW0")
    modifier_point_automate(session, _pt(p, "-A2:I0"), adresse="EW0")
    assert ("automate.adresse_doublon", "=A1+S01-A2:I0", ("adresse EW0 en double (CPU CPU2 de la station API1) : "
                                                          "=A1+S01-A2:I0, =A1+S01-A3:AI0")) in _regles(calculer_schema(session, p))
    # Nom de CPU en double (P004094), nom inconnu.
    regler_carte(session, a2, cpus=["CPU1"])
    regles = _regles(calculer_schema(session, p))
    assert ("automate.cpu_doublon", "=A1+S01-A1", "station API1 : nom de CPU CPU1 attribué plusieurs fois (=A1+S01-A1, =A1+S01-A2)") in regles
    assert ("automate.cpu_inconnue", "=A1+S01-A3",
            "station API1 : CPU inconnue(s) CPU2 (aucune CPU de ce nom dans la station)") in regles
    # Une carte traitée par deux CPU : ses adresses comptent dans chacune.
    regler_carte(session, a2, cpus=["CPU2"])
    regler_carte(session, a4, cpus="CPU1, CPU2")
    assert domaines_adresse(a4) == [("API1", "CPU1"), ("API1", "CPU2")]
    assert "automate.carte_sans_cpu" not in _codes(session, p)
    x = lire_carte(session, a4)
    assert (x["noms_cpu"], x["traitee_par"]) == (["CPU1", "CPU2"], ["=A1+S01-A1", "=A1+S01-A2"])
    # Adressage : les cartes d'une même CPU se suivent.
    regler_carte(session, a3, adresse_depart=None)
    regler_carte(session, a2, adresse_depart=None)
    adresser(session, [a1, a2, a3])
    assert _pt(p, "-A3:AI0").adresse == "EW2"  # après -A2 (CPU2), pas après -A1 (CPU1)


# --- AutomationML : la topologie relue -----------------------------------------------------------------


def _valeur(e, nom):
    from tableau.exports.aml import CAEX

    a = next((x for x in e.findall(f"{{{CAEX}}}Attribute") if x.get("Name") == nom), None)
    return None if a is None else a.find(f"{{{CAEX}}}Value").text


def test_aml_aller_retour_de_la_topologie(bus, session):
    """L'export écrit les liaisons saisies et dessinées (InternalLink), les données d'interface et de réseau
    physique et les noms de CPU ; l'import relit les InternalLink : une liaison qui manque est recréée (avec son
    câble), celles déjà là (saisies ou dessinées) sont inchangées, celles du projet absentes du fichier signalées."""
    from tableau.db.depot_aml import importer_aml
    from tableau.exports.aml import CAEX, exporter_aml, lire_aml

    p = bus
    _dessiner(session, p)
    w1 = next(a for a in p.appareils if a.identifiant == "-W1")
    l = relier_ports(session, _pt(p, "-A4:X2"), _pt(p, "-A1:X1"), w1)
    modifier_point_automate(session, _pt(p, "-A3:X1"), interface="PN", principal=True, reseau_physique="ETH1")
    modifier_point_automate(session, _pt(p, "-A3:X2"), interface="PN")
    regler_carte(session, next(a for a in p.appareils if a.identifiant == "-A1"), cpu=True, cpus=["CPU1"])
    contenu = exporter_aml(session, p)
    racine = ET.fromstring(contenu)
    liens = list(racine.iter(f"{{{CAEX}}}InternalLink"))
    assert sorted(x.get("Name") for x in liens) == ["=A1+S01-A1:X1 - =A1+S01-A3:X1", "=A1+S01-A3:X2 - =A1+S01-A4:X1",
                                                    "=A1+S01-W1"]
    ids = {i.get("ID"): i for i in racine.iter(f"{{{CAEX}}}ExternalInterface")}
    x1 = ids["{" + str(_pt(p, "-A3:X1").id) + "}"]
    assert (_valeur(x1, "InterfaceBus"), _valeur(x1, "PortPrincipal"), _valeur(x1, "ReseauPhysique")) == ("PN", "true", "ETH1")
    cpu = next(e for e in racine.iter(f"{{{CAEX}}}InternalElement") if e.get("Name") == "=A1+S01-A1")
    assert _valeur(cpu, "NomsCPU") == "CPU1"
    lu = lire_aml(contenu)
    assert min((x["a"], x["b"]) for x in lu["liaisons"]) == (("=A1+S01-A1", "X1"), ("=A1+S01-A3", "X1"))
    x2 = next(x for x in lu["cartes"][1]["points"] if x["designation"] == "X2")
    assert (x2["interface"], x2.get("principal")) == ("PN", None)
    assert lu["cartes"][0]["cpus"] == ["CPU1"]
    # Aller-retour sans changement.
    r = importer_aml(session, p, contenu)
    assert not r["conflits"] and not r["crees"] and not r["modifies"], r
    assert sorted(x["objet"] for x in r["inchanges"] if x["type"] == "liaison") == [
        "=A1+S01-A1:X1 — =A1+S01-A3:X1", "=A1+S01-A3:X2 — =A1+S01-A4:X1", "=A1+S01-A4:X2 — =A1+S01-A1:X1"]
    # La liaison saisie retirée revient, avec son câble de bus ; une liaison saisie hors du fichier est signalée.
    supprimer_liaison_bus(session, l)
    autre = relier_ports(session, _pt(p, "-A4:X2"), _pt(p, "-A3:X1"))
    r = importer_aml(session, p, contenu, appliquer=False)
    assert [(x["objet"], x["cable"]) for x in r["crees"]] == [("=A1+S01-A4:X2 — =A1+S01-A1:X1", "=A1+S01-W1")]
    assert {"objet": "=A1+S01-A4:X2 — =A1+S01-A3:X1", "type": "liaison"} in r["absents"]
    assert not r["ecrit"] and len(_pt(p, "-A1:X1").liaisons_bus) == 0
    r = importer_aml(session, p, contenu)
    assert r["ecrit"]
    (nouvelle,) = _pt(p, "-A1:X1").liaisons_bus
    assert nouvelle.cable is w1 and {nouvelle.port_a.repere, nouvelle.port_b.repere} == {"=A1+S01-A4:X2", "=A1+S01-A1:X1"}
    assert autre in _pt(p, "-A3:X1").liaisons_bus  # rien n'est supprimé
    # Le câble change si le fichier en nomme un autre.
    w2 = creer_cable(session, p, "acme:CBL-5G1.5", "-W2", S01)
    texte = contenu.decode("utf-8").replace('Name="=A1+S01-W1"', 'Name="=A1+S01-W2"')
    r = importer_aml(session, p, texte)
    assert [x["champs"] for x in r["modifies"] if x["type"] == "liaison"] == [{"cable": ["=A1+S01-W1", "=A1+S01-W2"]}]
    assert nouvelle.cable is w2


AML_215 = """<?xml version="1.0" encoding="utf-8"?>
<CAEXFile xmlns="http://www.dke.de/CAEX" SchemaVersion="2.15" FileName="x.aml">
  <InstanceHierarchy Name="P1">
    <InternalElement ID="E1" Name="=A1+S01-A1">
      <Attribute Name="Repere"><Value>=A1+S01-A1</Value></Attribute>
      <ExternalInterface ID="I1" Name="X1"><Attribute Name="SignalType"><Value>bus</Value></Attribute>
        <Attribute Name="Bus interface: Name"><Value>X1</Value></Attribute>
        <Attribute Name="Bus interface: Main bus port"><Value>true</Value></Attribute>
        <Attribute Name="Physical network: Name"><Value>ETH1</Value></Attribute></ExternalInterface>
    </InternalElement>
    <InternalElement ID="E3" Name="=A1+S01-A3">
      <Attribute Name="Repere"><Value>=A1+S01-A3</Value></Attribute>
      <ExternalInterface ID="I3" Name="X1"><Attribute Name="SignalType"><Value>bus</Value></Attribute></ExternalInterface>
      <ExternalInterface ID="I4" Name="I0"><Attribute Name="SignalType"><Value>DI</Value></Attribute></ExternalInterface>
    </InternalElement>
    <InternalLink Name="L1" RefPartnerSideA="E1:X1" RefPartnerSideB="E3:X1"/>
    <InternalLink Name="L2" RefPartnerSideA="E1:X1" RefPartnerSideB="E3:I0"/>
    <InternalLink Name="L3" RefPartnerSideA="E1:X1" RefPartnerSideB="E9:X1"/>
  </InstanceHierarchy>
</CAEXFile>
"""


def test_aml_215_liaisons_et_noms_eplan(bus, session):
    """CAEX 2.15 : extrémités `Élément:Interface` ; attributs aux noms d'EPLAN (« Bus interface: Name »,
    « Physical network: Name ») ; une liaison vers un point qui n'est pas un port de bus, ou vers un point
    inconnu, est ignorée."""
    from tableau.db.depot_aml import importer_aml

    p = bus
    r = importer_aml(session, p, AML_215)
    assert not r["conflits"], r["conflits"]
    assert [x["objet"] for x in r["crees"] if x["type"] == "liaison"] == ["=A1+S01-A1:X1 — =A1+S01-A3:X1"]
    assert sorted(x["motif"] for x in r["ignores"] if x["type"] == "liaison") == [
        "extrémité inconnue (aucun point lu)", "extrémité qui n'est pas un port de bus"]
    x1 = _pt(p, "-A1:X1")
    assert (x1.proprietes["interface"], x1.proprietes["principal"], x1.proprietes["reseau_physique"]) == ("X1", True, "ETH1")
    assert [l.port_b.repere for l in x1.liaisons_bus] == ["=A1+S01-A3:X1"]


# --- macros ------------------------------------------------------------------------------------------------


def test_macro_garde_interface_reseau_et_cpu(bus, session):
    from tableau.db.depot_macros import _appareil_macro

    p = bus
    a1 = next(a for a in p.appareils if a.identifiant == "-A1")
    regler_carte(session, a1, cpu=True, cpus=["CPU1"])
    modifier_point_automate(session, _pt(p, "-A1:X1"), interface="X1", principal=True, reseau_physique="ETH1")
    page = creer_page(session, p, "1", "Bus", S01)
    m = _appareil_macro(a1, page, set(), [a1])
    assert m.automate.cpus == ["CPU1"]
    x1 = next(x for x in m.points_automate if x.designation == "X1")
    assert (x1.interface, x1.principal, x1.reseau_physique) == ("X1", True, "ETH1")


# --- API et ligne de commande ---------------------------------------------------------------------------


def test_api_bus_terrain(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session
    
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        p = _bus(s)
        _dessiner(s, p)
        s.commit()
        projet = str(p.id)
        x1, x2 = str(_pt(p, "-A3:X1").id), str(_pt(p, "-A3:X2").id)
        a3 = str(next(a for a in p.appareils if a.identifiant == "-A3").id)
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    r = c.patch(f"/points_automate/{x1}", json={"interface": "PN", "principal": True, "reseau_physique": "ETH1"}).json()
    assert (r["interface"], r["principal"], r["reseau_physique"]) == ("PN", True, "ETH1")
    assert c.patch(f"/points_automate/{x2}", json={"interface": "PN"}).status_code == 200
    t = c.get(f"/projets/{projet}/bus").json()
    assert [x["origines"] for x in t["topologie"][0]["liaisons"]] == [["schema"], ["schema"]]
    assert [x["nom"] for x in t["reseaux_physiques"] if x["liaisons"]] == ["ETH1"]
    assert next(x for x in t["systemes"] if x["code"] == "profinet")["ethernet"] is True
    port = next(pt for st in t["topologie"][0]["stations"] for pt in st["ports"] if pt["id"] == x2)
    assert (port["bus"], port["saisi"]["bus"], port["port_principal"]) == ("PN1", None, "=A1+S01-A3:X1")
    assert c.patch(f"/appareils/{a3}/automate", json={"cpus": "CPU1, CPU2"}).status_code == 200
    assert c.get(f"/appareils/{a3}/automate").json()["noms_cpu"] == ["CPU1", "CPU2"]
    assert c.patch(f"/appareils/{a3}/automate", json={"cpu": True}).status_code == 422  # une CPU, un seul nom
    st = c.get(f"/projets/{projet}/stations").json()[0]
    assert next(x for x in st["cartes"] if x["id"] == a3)["noms_cpu"] == ["CPU1", "CPU2"]


def test_cli_bus_terrain(tmp_path, capsys):
    from tableau.cli import main

    from .conftest import PROFIL_DEMO

    db = ["--db", f"sqlite:///{tmp_path / 'cli.db'}", "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    assert main([*db, "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert main([*db, "projet", "creer", "demo", "P1", "Projet un"]) == 0
    for args in (["acme:CPU-4E2S", "--identifiant=-A1"], ["acme:BK-PN-8E", "--identifiant=-A3"]):
        assert main([*db, "automate", "ajouter", "demo", "P1", *args, "--structure", S01, "--station", "API1"]) == 0
    assert main([*db, "automate", "points", "demo", "P1", "--type", "bus", "--designation", "X1", "--", "-A1"]) == 0
    capsys.readouterr()
    assert main([*db, "automate", "point", "demo", "P1", "--bus", "PN1", "--maitre", "oui", "--systeme", "profinet",
                 "--interface", "X1", "--principal", "oui", "--reseau-physique", "ETH1", "--", "-A1:X1"]) == 0
    assert "réseau physique ETH1, interface X1, port principal" in capsys.readouterr().out
    assert main([*db, "automate", "point", "demo", "P1", "--bus", "PN1", "--systeme", "profinet", "--", "-A3:X1"]) == 0
    assert main([*db, "automate", "relier", "demo", "P1", "--", "-A1:X1", "-A3:X1"]) == 0
    capsys.readouterr()
    assert main([*db, "automate", "bus", "demo", "P1"]) == 0
    sortie = capsys.readouterr().out
    assert "réseau physique ETH1" in sortie and "[interface X1, principal]" in sortie
    assert "port de bus X1 (profinet) sans nom d'interface de bus" in sortie  # -A3:X1
    assert main([*db, "automate", "regler", "demo", "P1", "--cpu", "oui", "--cpus", "CPU1", "--", "-A1"]) == 0
    assert "CPU de la station, CPU CPU1" in capsys.readouterr().out
    assert main([*db, "automate", "regler", "demo", "P1", "--cpus", "CPU1,CPU2", "--", "-A1"]) == 1
    assert main([*db, "automate", "regler", "demo", "P1", "--cpu", "oui", "--cpus", "CPU2", "--", "-A3"]) == 0
    capsys.readouterr()
    assert main([*db, "automate", "stations", "demo", "P1"]) == 0
    assert "plusieurs CPU : =A1+S01-A1 « CPU1 », =A1+S01-A3 « CPU2 »" in capsys.readouterr().out
