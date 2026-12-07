"""Automates, compléments comme EPLAN : réglages par CPU (format d'adresse de la station hérité par ses
cartes), points multipolaires (un point, plusieurs pôles, une adresse), topologie de bus (maître, système de
bus, sens, liaisons de bus et câble de bus, ordre des stations, contrôles), changement d'article d'une carte,
AutomationML (topologie exportée, voies décrites en éléments internes, `changer_articles`), échange XML,
instantané, macros, verrous, vérification en ligne, API et ligne de commande (SQLite et PostgreSQL)."""

from __future__ import annotations

import xml.etree.ElementTree as ET

import pytest

from tableau.db.depot import ErreurDepot
from tableau.db.depot_automates import (
    adresser,
    ajouter_points_automate,
    boite_automate_de,
    cartes,
    changer_article,
    creer_carte,
    definir_poles,
    format_carte,
    lire_carte,
    modifier_point_automate,
    point_automate_par_repere,
    points_automate_de,
    poles,
    regler_carte,
    regler_station,
    relier_ports,
    stations,
    supprimer_liaison_bus,
    topologie,
)
from tableau.db.depot_boites_noires import poser_boite_noire, renommer_point_appareil
from tableau.db.depot_cables import creer_cable
from tableau.db.depot_projets import creer_projet
from tableau.db.depot_schemas import calculer_schema, creer_page, placer, supprimer

from .test_projets import charger_demo

S01 = "=A1+S01"


def _regles(sc, prefixe="automate."):
    return sorted((c.regle, c.objet, c.message) for c in sc.constats if c.regle.startswith(prefixe))


def _codes(session, projet, prefixe="automate."):
    return {c.regle for c in calculer_schema(session, projet).constats if c.regle.startswith(prefixe)}


def _pt(p, repere):
    return point_automate_par_repere(p, repere)


def _reseau(session, dossier=None):
    """Bus Profinet PN1 : la CPU -A1 (port X1 ajouté, maître), les coupleurs -A3 et -A4 (ports X1, X2) ; câbles de
    bus -W1 et -W2. Liaisons : -A1:X1 — -A3:X1 (-W1), -A3:X2 — -A4:X1 (-W2)."""
    if dossier is None:
        charger_demo(session)
    else:
        charger_demo(session, dossier)
    p = creer_projet(session, "demo", "P1", "Projet un")
    a1 = creer_carte(session, p, "acme:CPU-4E2S", "-A1", S01, station="API1", chassis="0", emplacement="1")
    ajouter_points_automate(session, a1, "bus", designations=["X1"])
    a3 = creer_carte(session, p, "acme:BK-PN-8E", "-A3", S01, station="API1", chassis="1", emplacement="1")
    a4 = creer_carte(session, p, "acme:BK-PN-8E", "-A4", S01, station="API1", chassis="2", emplacement="1")
    for repere, ip in (("-A1:X1", "192.168.0.1"), ("-A3:X1", "192.168.0.3"), ("-A3:X2", "192.168.0.3"),
                       ("-A4:X1", "192.168.0.4"), ("-A4:X2", "192.168.0.4")):
        modifier_point_automate(session, _pt(p, repere), bus="PN1", adresse_station=ip, systeme="PROFINET")
    modifier_point_automate(session, _pt(p, "-A1:X1"), maitre=True)
    for repere in ("-A3:X1", "-A4:X1"):
        modifier_point_automate(session, _pt(p, repere), sens="entree")
    for repere in ("-A3:X2", "-A4:X2"):
        modifier_point_automate(session, _pt(p, repere), sens="sortie")
    w1 = creer_cable(session, p, "acme:CBL-5G1.5", "-W1", S01)
    w2 = creer_cable(session, p, "acme:CBL-5G1.5", "-W2", S01)
    l1 = relier_ports(session, _pt(p, "-A1:X1"), _pt(p, "-A3:X1"), w1)
    l2 = relier_ports(session, _pt(p, "-A3:X2"), _pt(p, "-A4:X1"), w2)
    return {"projet": p, "a1": a1, "a3": a3, "a4": a4, "w1": w1, "w2": w2, "l1": l1, "l2": l2}


@pytest.fixture
def reseau(session):
    return _reseau(session)


# --- réglages par CPU --------------------------------------------------------------------------------


def test_format_de_la_station_herite_par_ses_cartes(session):
    """Comme EPLAN, la CPU porte les réglages de la station : son format d'adresse vaut pour les cartes de la
    station qui n'en ont pas ; une carte le surcharge par le sien."""
    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Projet un")
    a1 = creer_carte(session, p, "acme:CPU-4E2S", "-A1", S01, station="API1", chassis="0", emplacement="1")
    a2 = creer_carte(session, p, "acme:AIO-2E2S", "-A2", S01, station="API1", chassis="0", emplacement="2")
    a5 = creer_carte(session, p, "acme:AIO-2E2S", "-A5", S01, station="API2", chassis="0", emplacement="1")
    assert format_carte(a2) == (None, "standard")
    with pytest.raises(ErreurDepot, match="n'a pas de CPU"):
        regler_station(session, p, "API1", format="ea")
    with pytest.raises(ErreurDepot, match="n'est pas une carte de la station API1"):
        regler_station(session, p, "API1", cpu=a5)
    with pytest.raises(ErreurDepot, match="aucune carte"):
        regler_station(session, p, "API9", cpu=None)
    assert regler_station(session, p, "API1", cpu="-A1", format="ea") is a1
    assert lire_carte(session, a1)["cpu"] and not lire_carte(session, a2)["cpu"]
    assert format_carte(a1) == ("ea", "carte") and format_carte(a2) == ("ea", "station")
    assert format_carte(a5) == (None, "standard")  # autre station : pas d'héritage
    adresser(session, cartes(p, "API1"))
    assert _pt(p, "-A1:I0").adresse == "E0.0" and _pt(p, "-A2:AI0").adresse == "EW2"
    x = lire_carte(session, a2)
    assert (x["format"], x["format_carte"], x["format_source"], x["cpu_station"]) == ("ea", None, "station", "=A1+S01-A1")
    # Surcharge par la carte.
    regler_carte(session, a2, format="cei")
    assert format_carte(a2) == ("cei", "carte")
    adresser(session, [a2])
    assert _pt(p, "-A2:AI0").adresse == "%IW2"
    # Une adresse lue par le format hérité n'est pas « hors format ».
    regler_carte(session, a2, format=None)
    adresser(session, [a2])
    assert "automate.hors_format" not in _codes(session, p)
    assert [(s["station"], s["cpu"], s["format"], [(c["repere"], c["source"]) for c in s["cartes"]]) for s in stations(p)] == [
        ("API1", "=A1+S01-A1", "ea", [("=A1+S01-A1", "carte"), ("=A1+S01-A2", "station")]),
        ("API2", None, None, [("=A1+S01-A5", "standard")])]
    # Deux CPU sans nom de CPU dans une station : erreur ; désigner la CPU de la station retire l'autre.
    regler_carte(session, a2, cpu=True)
    assert ("automate.cpu_doublon", "=A1+S01-A1", "station API1 : plusieurs CPU sans nom de CPU (=A1+S01-A1, =A1+S01-A2)") in _regles(
        calculer_schema(session, p))
    regler_station(session, p, "API1", cpu="-A2")
    assert [c.repere for c in cartes(p, "API1") if lire_carte(session, c)["cpu"]] == ["=A1+S01-A2"]
    regler_station(session, p, "API1", cpu=None)
    assert stations(p)[0]["cpu"] is None and format_carte(a2) == (None, "standard")


# --- points multipolaires ----------------------------------------------------------------------------


def test_point_multipolaire_depuis_l_article(session):
    """Entrée analogique 4 fils : un point de connexion automate, quatre pôles (points de connexion), une
    adresse ; la boîte d'automate pose les quatre pôles d'un point désigné ; le contrôle signale un point
    représenté dont des pôles ne le sont pas."""
    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Projet un")
    a2 = creer_carte(session, p, "acme:AI-2-4F", "-A2", S01, station="API1", adresse_depart=4)
    ai0 = _pt(p, "-A2:AI0")
    assert poles(ai0) == ["1", "2", "3", "4"] and poles(_pt(p, "-A2:AI1")) == ["5", "6", "7", "8"]
    # Adressage : une adresse par point, pas par pôle.
    assert [(f.designation, f.adresse) for f in points_automate_de(a2)] == [("L+", None), ("M", None), ("AI0", "%IW4"),
                                                                             ("AI1", "%IW6")]
    assert next(x for x in lire_carte(session, a2)["points"] if x["point"] == "AI0")["poles"] == ["1", "2", "3", "4"]
    page = creer_page(session, p, "1", "Automate", S01)
    b = poser_boite_noire(session, page, boite_automate_de(a2), 40, 100, designations=["AI0"])
    assert [pa.point.marquage for pa in b.points] == ["1", "2", "3", "4"]
    # L'adresse et le mnémonique s'écrivent au premier pôle seulement.
    modifier_point_automate(session, ai0, mnemonique="Niveau")
    from tableau.schemas.rendu import rendre_page

    svg = rendre_page(page, calculer_schema(session, p))
    assert svg.count(">1 %IW4 Niveau<") == 1 and svg.count(" Niveau<") == 1  # data-adresse : sur chaque pôle
    assert "automate.poles" not in _codes(session, p)
    # AI1 dessiné seul par un symbole 2 fils : deux pôles sur quatre représentés.
    pl = placer(session, page, _pt(p, "-A2:AI1"), 120, 100, symbole="entree-analogique-automate-2f")
    assert ("automate.poles", "=A1+S01-A2:AI1", "point multipolaire AI1 : 2 pôle(s) non représenté(s) : 7, 8") in _regles(
        calculer_schema(session, p))
    supprimer(session, pl)
    placer(session, page, _pt(p, "-A2:AI1"), 120, 100, symbole="entree-analogique-automate-4f")
    assert "automate.poles" not in _codes(session, p)
    # Un pôle représenté sur une boîte noire ne se retire pas ; le pôle se renomme seul depuis la boîte.
    with pytest.raises(ErreurDepot, match="représenté"):
        definir_poles(session, ai0, ["1", "2"])
    renommer_point_appareil(session, b.points[1], "2b")
    assert poles(ai0) == ["1", "2b", "3", "4"] and ai0.designation == "AI0"
    with pytest.raises(ErreurDepot, match="déjà un point de connexion"):
        definir_poles(session, ai0, ["1", "5"])


def test_points_multipolaires_ajoutes(session):
    """Pôles saisis : `{d}` vaut la désignation ; la désignation du point renomme ses pôles."""
    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Projet un")
    a = creer_carte(session, p, structure=S01, station="API1", adresse_depart=0)
    (ai, ai1) = ajouter_points_automate(session, a, "AI", 2, poles=["{d}+", "{d}-"])
    assert poles(ai) == ["AI0+", "AI0-"] and poles(ai1) == ["AI1+", "AI1-"]
    assert len({pt.point_logique for pt in ai.points}) == 1
    modifier_point_automate(session, ai, designation="AI5")
    assert poles(ai) == ["AI5+", "AI5-"]
    modifier_point_automate(session, ai, poles=["{d}+", "{d}-", "{d}L+"])
    assert poles(ai) == ["AI5+", "AI5-", "AI5L+"]
    modifier_point_automate(session, ai, poles=None)  # un seul pôle : le point redevient unipolaire
    assert poles(ai) == ["AI5"]
    with pytest.raises(ErreurDepot, match="en double"):
        definir_poles(session, ai, ["a", "a"])
    adresser(session, [a])
    assert [f.adresse for f in points_automate_de(a)] == ["%IW0", "%IW2"]


# --- topologie de bus ----------------------------------------------------------------------------------


def test_topologie_de_bus(reseau, session):
    """Navigateur de bus : maître, stations dans l'ordre des liaisons depuis le maître, ports, liaisons et
    câbles de bus."""
    p = reseau["projet"]
    (t,) = topologie(p)
    assert (t["bus"], t["systeme"], t["maitre"]) == ("PN1", "profinet", "=A1+S01-A1:X1")
    assert [(s["carte"], s["ordre"], s["maitre"]) for s in t["stations"]] == [
        ("=A1+S01-A1", 0, True), ("=A1+S01-A3", 1, False), ("=A1+S01-A4", 2, False)]
    a3 = t["stations"][1]
    assert [(x["port"], x["sens"], [r["port"] for r in x["relie_a"]], [r["cable"] for r in x["relie_a"]]) for x in a3["ports"]] == [
        ("X1", "entree", ["=A1+S01-A1:X1"], ["=A1+S01-W1"]), ("X2", "sortie", ["=A1+S01-A4:X1"], ["=A1+S01-W2"])]
    assert [(x["a"], x["b"], x["cable"]) for x in t["liaisons"]] == [
        ("=A1+S01-A1:X1", "=A1+S01-A3:X1", "=A1+S01-W1"), ("=A1+S01-A3:X2", "=A1+S01-A4:X1", "=A1+S01-W2")]
    assert not _codes(session, p) & {"automate.bus_sans_maitre", "automate.bus_maitres", "automate.bus_plage",
                                     "automate.port_double", "automate.liaison_bus", "automate.bus_non_relie"}
    # Liste des E/S : données de bus et liaisons du port.
    x1 = next(x for x in lire_carte(session, reseau["a1"])["points"] if x["point"] == "X1")
    assert (x1["maitre"], x1["systeme"], [r["port"] for r in x1["liaisons"]]) == (True, "profinet", ["=A1+S01-A3:X1"])
    # Saisie refusée : port qui n'est pas un port de bus, lui-même, paire déjà reliée, câble qui n'en est pas un.
    with pytest.raises(ErreurDepot, match="n'est pas un port de bus"):
        relier_ports(session, _pt(p, "-A1:I0"), _pt(p, "-A3:X1"))
    with pytest.raises(ErreurDepot, match="lui-même"):
        relier_ports(session, _pt(p, "-A3:X1"), _pt(p, "-A3:X1"))
    with pytest.raises(ErreurDepot, match="déjà reliés"):
        relier_ports(session, _pt(p, "-A3:X1"), _pt(p, "-A1:X1"))
    with pytest.raises(ErreurDepot, match="n'est pas un câble"):
        relier_ports(session, _pt(p, "-A4:X2"), _pt(p, "-A1:X1"), reseau["a3"])
    with pytest.raises(ErreurDepot, match="port de bus"):
        modifier_point_automate(session, _pt(p, "-A1:I0"), maitre=True)
    with pytest.raises(ErreurDepot, match="système de bus inconnu"):
        modifier_point_automate(session, _pt(p, "-A1:X1"), systeme="tokenring")
    with pytest.raises(ErreurDepot, match="sens du port"):
        modifier_point_automate(session, _pt(p, "-A1:X1"), sens="haut")


def test_controles_de_la_topologie(reseau, session):
    p = reseau["projet"]
    # Adresse de station hors de la plage du système de bus (Profinet : une adresse IP ; PROFIBUS : 0 à 126).
    modifier_point_automate(session, _pt(p, "-A4:X2"), adresse_station="3")
    assert ("automate.bus_plage", "=A1+S01-A4:X2",
            "adresse de station 3 hors de la plage du système de bus profinet (adresse IP)") in _regles(calculer_schema(session, p))
    modifier_point_automate(session, _pt(p, "-A4:X2"), systeme="profibus", adresse_station="127")
    regles = _regles(calculer_schema(session, p))
    assert ("automate.bus_plage", "=A1+S01-A4:X2",
            "adresse de station 127 hors de la plage du système de bus profibus (0 à 126)") in regles
    assert ("automate.bus_systeme", "=A1+S01-A1", "bus PN1 : systèmes de bus différents (profibus, profinet)") in regles
    modifier_point_automate(session, _pt(p, "-A4:X2"), systeme="asi", adresse_station="31B")
    assert "automate.bus_plage" not in _codes(session, p)
    modifier_point_automate(session, _pt(p, "-A4:X2"), systeme="profinet", adresse_station="192.168.0.4")
    # Deux maîtres, puis aucun.
    modifier_point_automate(session, _pt(p, "-A3:X1"), maitre=True)
    assert ("automate.bus_maitres", "=A1+S01-A1:X1", "bus PN1 : 2 maîtres (=A1+S01-A1:X1, =A1+S01-A3:X1)") in _regles(
        calculer_schema(session, p))
    for r in ("-A1:X1", "-A3:X1"):
        modifier_point_automate(session, _pt(p, r), maitre=False)
    assert ("automate.bus_sans_maitre", "=A1+S01-A1", "bus PN1 sans maître (3 stations)") in _regles(calculer_schema(session, p))
    modifier_point_automate(session, _pt(p, "-A1:X1"), maitre=True)
    # Port relié deux fois ; liaison entre deux ports de même sens.
    l = relier_ports(session, _pt(p, "-A4:X1"), _pt(p, "-A1:X1"))
    regles = _regles(calculer_schema(session, p))
    assert ("automate.port_double", "=A1+S01-A1:X1", "port relié 2 fois : =A1+S01-A1:X1 — =A1+S01-A3:X1 (=A1+S01-W1), "
            "=A1+S01-A4:X1 — =A1+S01-A1:X1") in regles
    assert sum(1 for r in regles if r[0] == "automate.port_double") == 2
    supprimer_liaison_bus(session, l)
    relier_ports(session, _pt(p, "-A4:X2"), _pt(p, "-A3:X2"))
    assert ("automate.liaison_bus", "=A1+S01-A4:X2", "liaison =A1+S01-A4:X2 — =A1+S01-A3:X2 entre deux ports de sens sortie") in _regles(
        calculer_schema(session, p))
    # Liaison entre deux bus ; station non reliée au maître.
    modifier_point_automate(session, _pt(p, "-A4:X2"), bus="PN2")
    regles = _regles(calculer_schema(session, p))
    assert ("automate.liaison_bus", "=A1+S01-A4:X2", "liaison =A1+S01-A4:X2 — =A1+S01-A3:X2 entre deux bus différents (PN2, PN1)") in regles
    supprimer_liaison_bus(session, reseau["l2"])
    assert ("automate.bus_non_relie", "=A1+S01-A1:X1", "bus PN1 : 1 station(s) non reliée(s) au maître : =A1+S01-A4") in _regles(
        calculer_schema(session, p))


def test_liaisons_suivent_les_suppressions(reseau, session):
    """La liaison disparaît avec son port (carte supprimée) ; le câble supprimé, elle reste sans câble."""
    from tableau.db.projets import LiaisonBus

    from tableau.db.depot_projets import supprimer_appareil

    p = reseau["projet"]
    supprimer_appareil(session, reseau["w1"])
    assert reseau["l1"].cable is None
    supprimer_appareil(session, reseau["a4"])
    assert [x.id for x in session.query(LiaisonBus).all()] == [reseau["l1"].id]
    assert [len(t["liaisons"]) for t in topologie(p)] == [1]


def test_verrou_d_appareil(reseau, session):
    """La liaison dépend des cartes de ses deux ports : le verrou de l'une par un autre la refuse."""
    from tableau.db.verrous import ErreurVerrou, prendre

    p = reseau["projet"]
    session.commit()
    prendre(session, reseau["a4"], acteur="pj")
    session.commit()
    with pytest.raises(ErreurVerrou, match="verrouillé par pj"):
        relier_ports(session, _pt(p, "-A4:X2"), _pt(p, "-A1:X1"))
    session.rollback()
    with pytest.raises(ErreurVerrou, match="verrouillé par pj"):
        supprimer_liaison_bus(session, reseau["l2"])
    session.rollback()
    relier_ports(session, _pt(p, "-A3:X1"), _pt(p, "-A3:X2"))  # deux ports de -A3 : -A4 n'est pas touché


BUS_EN_LIGNE = """
  - code: bus
    libelle: {fr: Bus, de: Bus}
    regles:
      - {code: automate.bus_plage, mode: [hors_ligne, en_ligne]}
      - {code: automate.port_double, mode: [hors_ligne, en_ligne]}
"""


def test_verification_en_ligne(session, copie_demo):
    """Règles de la topologie réglées en ligne : une adresse de station hors plage, un port relié deux fois
    refusent la saisie, sans recalculer le projet."""
    from tableau.db.en_ligne import ErreurEnLigne

    f = copie_demo / "standard" / "controles.yaml"
    f.write_text(f.read_text(encoding="utf-8") + BUS_EN_LIGNE, encoding="utf-8")
    sc = _reseau(session, copie_demo)
    p = sc["projet"]
    p.schema_controle = "bus"
    session.commit()
    modifier_point_automate(session, _pt(p, "-A1:X1"), adresse_station="300")
    with pytest.raises(ErreurEnLigne, match="hors de la plage"):
        session.commit()
    session.rollback()
    relier_ports(session, _pt(p, "-A4:X2"), _pt(p, "-A3:X1"))
    with pytest.raises(ErreurEnLigne, match="relié 2 fois"):
        session.commit()
    session.rollback()
    modifier_point_automate(session, _pt(p, "-A4:X2"), adresse_station="192.168.0.5")
    session.commit()


# --- changement d'article ------------------------------------------------------------------------------


def test_changer_l_article_d_une_carte(session):
    """Module 2 E / 2 S analogiques → module 2 entrées 4 fils : AI0 et AI1 repris (adresse, mnémonique et
    représentation gardées, quatre pôles du nouveau modèle), AO0 et AO1 en trop (gardés, sans modèle)."""
    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Projet un")
    a2 = creer_carte(session, p, "acme:AIO-2E2S", "-A2", S01, station="API1", adresse_depart=4)
    adresser(session, [a2])
    modifier_point_automate(session, _pt(p, "-A2:AI0"), mnemonique="Niveau", texte="Niveau de cuve")
    page = creer_page(session, p, "1", "Automate", S01)
    pl = placer(session, page, _pt(p, "-A2:AI0"), 60, 100)
    r = changer_article(session, a2, "acme:AI-2-4F", appliquer=False)
    assert not r["ecrit"] and (r["avant"], r["apres"]) == ("acme:AIO-2E2S", "acme:AI-2-4F")
    assert [x["point"] for x in r["repris"]] == ["=A1+S01-A2:L+", "=A1+S01-A2:M", "=A1+S01-A2:AI0", "=A1+S01-A2:AI1"]
    assert [x["point"] for x in r["en_trop"]] == ["=A1+S01-A2:AO0", "=A1+S01-A2:AO1"] and r["manquants"] == []
    assert boite_automate_de(a2).articles[0].article.cle == "acme:AIO-2E2S"  # simulation : rien d'écrit
    r = changer_article(session, a2, "acme:AI-2-4F")
    assert r["ecrit"] and boite_automate_de(a2).articles[0].article.cle == "acme:AI-2-4F"
    ai0 = _pt(p, "-A2:AI0")
    assert (ai0.adresse, ai0.mnemonique, poles(ai0), ai0.gabarit.article.cle) == ("%IW4", "Niveau", ["1", "2", "3", "4"],
                                                                                  "acme:AI-2-4F")
    assert pl.fonction is ai0  # la représentation reste
    ao0 = _pt(p, "-A2:AO0")
    assert ao0.gabarit is None and ao0.adresse == "%QW4"  # en trop : gardé
    # Retour : les points manquants sont créés depuis l'article ; un pôle représenté bloque.
    poser_boite_noire(session, page, boite_automate_de(a2), 40, 140, designations=["AI1"])
    r = changer_article(session, a2, "acme:AIO-2E2S")
    assert not r["ecrit"] and r["conflits"] == [{"point": "=A1+S01-A2:AI1", "motif": "4 pôles sur la carte, 1 dans l'article "
                                                 "acme:AIO-2E2S : pôle(s) représenté(s) à retirer d'abord"}]


def test_changer_article_types_et_manquants(session):
    """Automate compact → coupleur : I0 à I3 repris, Q0 et Q1 en trop, I4 à I7, X1 et X2 créés ; un point de même
    désignation et d'un autre type de signal est un conflit."""
    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Projet un")
    a1 = creer_carte(session, p, "acme:CPU-4E2S", "-A1", S01)
    ajouter_points_automate(session, a1, "DI", designations=["X1"])
    r = changer_article(session, a1, "acme:BK-PN-8E")
    assert not r["ecrit"] and r["conflits"] == [{"point": "=A1+S01-A1:X1", "motif": "type de signal bus dans l'article "
                                                 "acme:BK-PN-8E, DI sur la carte"}]
    modifier_point_automate(session, _pt(p, "-A1:X1"), designation="I9")
    r = changer_article(session, a1, "acme:BK-PN-8E")
    assert r["ecrit"]
    assert [x["point"].rsplit(":", 1)[1] for x in r["manquants"]] == ["X1", "X2", "I4", "I5", "I6", "I7"]
    assert {x["point"].rsplit(":", 1)[1] for x in r["en_trop"]} == {"Q0", "Q1", "I9"}
    assert [f.designation for f in points_automate_de(a1)][-6:] == ["X1", "X2", "I4", "I5", "I6", "I7"]
    assert _pt(p, "-A1:I0").adresse == "%I0.0"  # adresses gardées
    with pytest.raises(ErreurDepot, match="n'est pas une carte d'automate"):
        changer_article(session, a1, "acme:TB-2.5-GR")


# --- AutomationML ----------------------------------------------------------------------------------------


def _valeur(e, nom, caex="{http://www.dke.de/CAEX}"):
    a = next((a for a in e.findall(f"{caex}Attribute") if a.get("Name") == nom), None)
    return None if a is None else a.find(f"{caex}Value").text


def test_export_aml_de_la_topologie(reseau, session):
    from tableau.exports.aml import CAEX, exporter_aml, lire_aml

    p = reseau["projet"]
    regler_station(session, p, "API1", cpu="-A1", format="ea")
    a2 = creer_carte(session, p, "acme:AI-2-4F", "-A2", S01, station="API1", chassis="0", emplacement="2")
    contenu = exporter_aml(session, p)
    racine = ET.fromstring(contenu)
    h = racine.find(f"{{{CAEX}}}InstanceHierarchy")
    station, bus = h.findall(f"{{{CAEX}}}InternalElement")
    assert (station.get("Name"), _valeur(station, "CPU"), _valeur(station, "FormatAdresse")) == ("API1", "=A1+S01-A1", "ea")
    assert (bus.get("Name"), _valeur(bus, "Type"), _valeur(bus, "SystemeBus"), _valeur(bus, "Maitre")) == (
        "PN1", "Bus", "profinet", "=A1+S01-A1:X1")
    liens = bus.findall(f"{{{CAEX}}}InternalLink")
    assert [(x.get("Name"), x.get("RefPartnerSideA"), x.get("RefPartnerSideB")) for x in liens] == [
        ("=A1+S01-W1", "{" + str(_pt(p, "-A1:X1").id) + "}", "{" + str(_pt(p, "-A3:X1").id) + "}"),
        ("=A1+S01-W2", "{" + str(_pt(p, "-A3:X2").id) + "}", "{" + str(_pt(p, "-A4:X1").id) + "}")]
    ids = {i.get("ID"): i for i in racine.iter(f"{{{CAEX}}}ExternalInterface")}
    x1 = ids["{" + str(_pt(p, "-A1:X1").id) + "}"]
    assert (_valeur(x1, "Maitre"), _valeur(x1, "SystemeBus"), _valeur(x1, "OrdreStation")) == ("true", "profinet", "0")
    assert _valeur(ids["{" + str(_pt(p, "-A4:X1").id) + "}"], "OrdreStation") == "2"
    assert _valeur(ids["{" + str(_pt(p, "-A3:X1").id) + "}"], "Sens") == "entree"
    assert _valeur(ids["{" + str(_pt(p, "-A2:AI0").id) + "}"], "Poles") == "1;2;3;4"
    cpu = next(e for e in racine.iter(f"{{{CAEX}}}InternalElement") if e.get("Name") == "=A1+S01-A1")
    assert _valeur(cpu, "EstCPU") == "true"
    # Relecture : les données de bus, les pôles et la CPU reviennent ; l'élément de bus n'est pas une carte.
    lu = lire_aml(contenu)
    assert [c["repere"] for c in lu["cartes"]] == ["=A1+S01-A1", "=A1+S01-A2", "=A1+S01-A3", "=A1+S01-A4"]
    c1 = lu["cartes"][0]
    assert c1["cpu"] is True
    x1 = next(x for x in c1["points"] if x["designation"] == "X1")
    assert (x1["maitre"], x1["systeme"], x1["bus"]) == (True, "profinet", "PN1")
    assert next(x for x in lu["cartes"][1]["points"] if x["designation"] == "AI0")["poles"] == ["1", "2", "3", "4"]
    del a2


VOIES = """<?xml version="1.0" encoding="utf-8"?>
<CAEXFile xmlns="http://www.dke.de/CAEX" SchemaVersion="3.0" FileName="x.aml">
  <InstanceHierarchy Name="P1">
    <InternalElement ID="{1}" Name="API1">
      <Attribute Name="Type"><Value>Station</Value></Attribute>
      <InternalElement ID="{2}" Name="=A1+S01-A7">
        <Attribute Name="Repere"><Value>=A1+S01-A7</Value></Attribute>
        <Attribute Name="Reference"><Value>AIO-2E2S</Value></Attribute>
        <InternalElement ID="{3}" Name="Kanal 0">
          <RoleRequirements RefBaseRoleClassPath="Lib/Channel"/>
          <Attribute Name="Address"><Value>%IW10</Value></Attribute>
          <ExternalInterface ID="{4}" Name="AI0" RefBaseClassPath="AutomationMLInterfaceClassLib/AutomationMLBaseInterface/PortConnector/SignalInterface">
            <Attribute Name="Symbol"><Value>Pression</Value></Attribute>
            <Attribute Name="SignalType"><Value>AnalogInput</Value></Attribute>
          </ExternalInterface>
        </InternalElement>
        <InternalElement ID="{5}" Name="Q9">
          <Attribute Name="SignalType"><Value>DigitalOutput</Value></Attribute>
          <Attribute Name="Address"><Value>%Q9.0</Value></Attribute>
          <Attribute Name="Comment"><Value>Voie seule</Value></Attribute>
        </InternalElement>
      </InternalElement>
    </InternalElement>
  </InstanceHierarchy>
</CAEXFile>
"""


def test_import_aml_des_voies_en_elements_internes(session):
    """Voies décrites en éléments internes de la carte (rôle Channel, ou attributs de point sur l'élément) :
    lues comme des points, la voie nommée par l'élément."""
    from tableau.db.depot_aml import importer_aml
    from tableau.exports.aml import lire_aml

    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Projet un")
    (c,) = lire_aml(VOIES)["cartes"]
    assert (c["repere"], c["station"]) == ("=A1+S01-A7", "API1")
    assert [(x["designation"], x.get("signal"), x.get("adresse"), x.get("mnemonique"), x.get("voie"), x.get("texte"))
            for x in c["points"]] == [("AI0", "AI", "%IW10", "Pression", "Kanal 0", None), ("Q9", "DO", "%Q9.0", None, "Q9", "Voie seule")]
    r = importer_aml(session, p, VOIES)
    assert r["ecrit"] and not r["conflits"]
    a7 = next(a for a in p.appareils if a.identifiant == "-A7")
    assert (_pt(p, "-A7:AI0").adresse, _pt(p, "-A7:AI0").mnemonique) == ("%IW10", "Pression")
    assert _pt(p, "-A7:Q9").type == "sortie_binaire" and lire_carte(session, a7)["article"] == "acme:AIO-2E2S"


def test_import_aml_changer_articles(session):
    """Sans `changer_articles`, l'article d'une carte existante ne change pas (constat) ; avec, il change,
    les points repris gardent leurs saisies et ceux que crée le nouvel article reçoivent celles du fichier."""
    from tableau.db.depot_aml import importer_aml
    from tableau.exports.aml import exporter_aml

    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Projet un")
    a2 = creer_carte(session, p, "acme:AI-2-4F", "-A2", S01, station="API1", adresse_depart=4)
    contenu = exporter_aml(session, p)
    # Le fichier vient d'un projet où -A2 est un coupleur Profinet : X1 maître.
    p2 = creer_projet(session, "demo", "P2", "Autre")
    b = creer_carte(session, p2, "acme:BK-PN-8E", "-A2", S01, station="API1")
    modifier_point_automate(session, _pt(p2, "-A2:X1"), bus="PN1", maitre=True, systeme="profinet", adresse_station="10.0.0.2")
    modifier_point_automate(session, _pt(p2, "-A2:I0"), mnemonique="Capteur")
    fichier = exporter_aml(session, p2)
    r = importer_aml(session, p, fichier, appliquer=False)
    assert any(c["regle"] == "automate.aml_article_different" for c in r["constats"])
    r = importer_aml(session, p, fichier, changer_articles=True)
    assert r["ecrit"] and not r["conflits"], r["conflits"]
    assert lire_carte(session, a2)["article"] == "acme:BK-PN-8E"
    x1 = _pt(p, "-A2:X1")
    assert (x1.bus, x1.adresse_station, x1.proprietes.get("maitre"), x1.proprietes.get("systeme")) == ("PN1", "10.0.0.2", True,
                                                                                                         "profinet")
    assert _pt(p, "-A2:I0").mnemonique == "Capteur"
    assert {f.designation for f in points_automate_de(a2)} >= {"AI0", "AI1", "X1", "X2", "I7"}  # AI0, AI1 en trop : gardés
    del contenu, b


# --- échange XML, instantané, macros --------------------------------------------------------------------


def test_echange_xml_et_instantane(reseau, session):
    from tableau.db.depot_xml import importer_xml
    from tableau.db.instantane import comparer, instantane
    from tableau.exports.xml_projet import exporter_xml

    p = reseau["projet"]
    regler_station(session, p, "API1", cpu="-A1", format="ea")
    definir_poles(session, _pt(p, "-A3:I0"), ["{d}a", "{d}b"])
    avant = instantane(session, p)
    a1 = next(a for a in avant["appareils"] if a["repere"] == "=A1+S01-A1")
    assert a1["liaisons_bus"] == ["X1>=A1+S01-A3:X1/=A1+S01-W1"]
    assert next(a for a in avant["appareils"] if a["repere"] == "=A1+S01-A3")["liaisons_bus"] == ["X2>=A1+S01-A4:X1/=A1+S01-W2"]
    xml = exporter_xml(session, p)
    assert xml.count(b"<liaison-bus ") == 2
    from tableau.db.depot import profil_par_code
    from tableau.db.depot_projets import projet_par_code

    importer_xml(session, xml, code="P8")
    copie = projet_par_code(session, profil_par_code(session, "demo"), "P8")
    t = topologie(copie)
    assert [(x["a"], x["b"], x["cable"]) for x in t[0]["liaisons"]] == [(x["a"], x["b"], x["cable"]) for x in topologie(p)[0]["liaisons"]]
    assert t[0]["maitre"] == "=A1+S01-A1:X1" and stations(copie)[0]["format"] == "ea" and stations(copie)[0]["cpu"] == "=A1+S01-A1"
    assert poles(_pt(copie, "-A3:I0")) == ["I0a", "I0b"]
    # Instantané : la liaison retirée est un écart de la carte -A3.
    supprimer_liaison_bus(session, reseau["l2"])
    diff = comparer(avant, instantane(session, p))
    assert [m["objet"] for m in diff["modifies"]] == ["=A1+S01-A3"]


def test_macro_de_cartes_reliees(reseau, session):
    """Une macro de cartes reliées garde leurs liaisons de bus (et le câble s'il est dans la macro), les données
    de bus des ports et la CPU ; à l'insertion, les liaisons relient les cartes insérées."""
    from tableau.bibliotheque import schema as sb
    from tableau.db.depot_macros import _appareil_macro

    p = reseau["projet"]
    regler_carte(session, reseau["a1"], cpu=True)
    page = creer_page(session, p, "1", "Bus", S01)
    aps = [reseau["a1"], reseau["a3"], reseau["a4"], reseau["w1"]]
    m1 = _appareil_macro(reseau["a1"], page, set(), aps)
    assert m1.automate.cpu is True
    assert [(x.port, x.vers, x.cable) for x in m1.liaisons_bus] == [("X1", "-A3:X1", "-W1")]
    x1 = next(x for x in m1.points_automate if x.designation == "X1")
    assert (x1.maitre, x1.systeme, x1.bus) == (True, "profinet", "PN1")
    m3 = _appareil_macro(reseau["a3"], page, set(), aps)
    assert [(x.port, x.vers, x.cable) for x in m3.liaisons_bus] == [("X2", "-A4:X1", None)]  # -W2 hors de la macro
    # Insertion : les cartes de la macro, reliées.
    from tableau.db.depot_macros import _lier_fiches

    q = creer_projet(session, "demo", "P2", "Insertion")
    par_id = {}
    for m, art in ((m1, "acme:CPU-4E2S"), (m3, "acme:BK-PN-8E")):
        par_id[m.identifiant] = creer_carte(session, q, art, m.identifiant, S01)
    ajouter_points_automate(session, par_id["-A1"], "bus", designations=["X1"])
    par_id["-A4"] = creer_carte(session, q, "acme:BK-PN-8E", "-A4", S01)
    par_id["-W1"] = creer_cable(session, q, "acme:CBL-5G1.5", "-W1", S01)
    _lier_fiches(session, [m1, m3, sb.AppareilMacro(identifiant="-A4")], par_id)
    assert [(x["a"], x["b"], x["cable"]) for x in topologie(q)[0]["liaisons"]] == [
        ("=A1+S01-A1:X1", "=A1+S01-A3:X1", "=A1+S01-W1"), ("=A1+S01-A3:X2", "=A1+S01-A4:X1", None)]


# --- API et ligne de commande --------------------------------------------------------------------------


def test_api_des_complements(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session
    
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        sc = _reseau(s)
        s.commit()
        projet, a1, a3, a4, w2, l2 = (str(sc[k].id) for k in ("projet", "a1", "a3", "a4", "w2", "l2"))
        x2 = str(_pt(sc["projet"], "-A4:X2").id)
        x1 = str(_pt(sc["projet"], "-A1:X1").id)
    lecture = TestClient(creer_app(url))
    assert lecture.post(f"/projets/{projet}/liaisons_bus", json={"a": x2, "b": x1}).status_code == 403
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    t = c.get(f"/projets/{projet}/bus").json()
    assert [s["carte"] for s in t["topologie"][0]["stations"]] == ["=A1+S01-A1", "=A1+S01-A3", "=A1+S01-A4"]
    assert "profibus" in {x["code"] for x in t["systemes"]} and [x["repere"] for x in t["cables"]] == ["=A1+S01-W1", "=A1+S01-W2"]
    l = c.post(f"/projets/{projet}/liaisons_bus", json={"a": x2, "b": x1, "cable": w2}).json()["id"]
    assert c.post(f"/projets/{projet}/liaisons_bus", json={"a": x2, "b": x1}).status_code == 422
    assert c.patch(f"/liaisons_bus/{l}", json={"cable": ""}).status_code == 200
    assert c.patch(f"/liaisons_bus/{l}", json={"cable": a3}).status_code == 422
    assert c.delete(f"/liaisons_bus/{l}").status_code == 200
    assert c.delete(f"/liaisons_bus/{l}").status_code == 404
    r = c.patch(f"/points_automate/{x2}", json={"maitre": True, "sens": "sortie", "systeme": "PROFINET"}).json()
    assert (r["maitre"], r["sens"], r["systeme"]) == (True, "sortie", "profinet")
    assert c.patch(f"/points_automate/{x2}", json={"maitre": False}).json()["maitre"] is False
    # Réglages par CPU.
    assert c.patch(f"/projets/{projet}/stations/API1", json={"cpu": a1, "format": "ea"}).json()["cpu"] == "=A1+S01-A1"
    st = c.get(f"/projets/{projet}/stations").json()
    assert (st[0]["format"], [x["source"] for x in st[0]["cartes"]]) == ("ea", ["carte", "station", "station"])
    assert c.get(f"/appareils/{a3}/automate").json()["format_source"] == "station"
    assert c.patch(f"/appareils/{a3}/automate", json={"cpu": True}).status_code == 200
    # Points multipolaires.
    ids = c.post(f"/appareils/{a4}/points_automate", json={"type": "AI", "nombre": 1, "poles": "{d}+, {d}-"}).json()["ids"]
    pt = next(x for x in c.get(f"/appareils/{a4}/automate").json()["points"] if x["id"] == ids[0])
    assert pt["poles"] == ["AI0+", "AI0-"]
    assert c.patch(f"/points_automate/{ids[0]}", json={"poles": ["a", "b", "c"]}).json()["poles"] == ["a", "b", "c"]
    # Changement d'article.
    r = c.post(f"/appareils/{a4}/changer_article", json={"article": "acme:CPU-4E2S", "simuler": True}).json()
    assert not r["ecrit"] and {x["point"].rsplit(":", 1)[1] for x in r["en_trop"]} >= {"X1", "X2", "AI0"}
    assert c.post(f"/appareils/{a4}/changer_article", json={}).status_code == 422
    assert c.post(f"/appareils/{a4}/changer_article", json={"article": "acme:CPU-4E2S"}).json()["ecrit"]
    del l2


def test_cli_des_complements(tmp_path, capsys):
    from tableau.cli import main

    from .conftest import PROFIL_DEMO

    db = ["--db", f"sqlite:///{tmp_path / 'cli.db'}", "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    assert main([*db, "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert main([*db, "projet", "creer", "demo", "P1", "Projet un"]) == 0
    for args in (["acme:CPU-4E2S", "--identifiant=-A1", "--chassis", "0", "--emplacement", "1"],
                 ["acme:BK-PN-8E", "--identifiant=-A3", "--chassis", "1", "--emplacement", "1"],
                 ["acme:AIO-2E2S", "--identifiant=-A2", "--chassis", "0", "--emplacement", "2"]):
        assert main([*db, "automate", "ajouter", "demo", "P1", *args, "--structure", S01, "--station", "API1"]) == 0
    assert main([*db, "cable", "ajouter", "demo", "P1", "acme:CBL-5G1.5", "--structure", S01, "--identifiant=-W1"]) == 0
    capsys.readouterr()
    # Réglages par CPU.
    assert main([*db, "automate", "station", "demo", "P1", "API1", "--cpu=-A1", "--format", "ea"]) == 0
    sortie = capsys.readouterr().out
    assert "station API1 : CPU =A1+S01-A1, format ea" in sortie and "=A1+S01-A2               format ea (station)" in sortie
    assert main([*db, "automate", "regler", "demo", "P1", "--cpu", "peut-etre", "--", "-A2"]) == 1
    assert main([*db, "automate", "stations", "demo", "P1"]) == 0
    assert "=A1+S01-A3               format ea (station)" in capsys.readouterr().out
    # Ports de bus, liaison, topologie.
    assert main([*db, "automate", "points", "demo", "P1", "--type", "bus", "--designation", "X1", "--", "-A1"]) == 0
    assert main([*db, "automate", "point", "demo", "P1", "--bus", "PN1", "--maitre", "oui", "--systeme", "profinet",
                 "--adresse-station", "192.168.0.1", "--", "-A1:X1"]) == 0
    assert "=A1+S01-A1:X1 (bus) : adresse -, mnémonique -, bus PN1 station 192.168.0.1, système profinet, maître" in \
        capsys.readouterr().out
    assert main([*db, "automate", "point", "demo", "P1", "--bus", "PN1", "--sens", "entree", "--adresse-station", "3",
                 "--systeme", "profinet", "--", "-A3:X1"]) == 0
    assert main([*db, "automate", "relier", "demo", "P1", "--cable=-W1", "--", "-A1:X1", "-A3:X1"]) == 0
    assert "liaison de bus =A1+S01-A1:X1 — =A1+S01-A3:X1 (=A1+S01-W1)" in capsys.readouterr().out
    assert main([*db, "automate", "relier", "demo", "P1", "--", "-A1:X1", "-A1:I0"]) == 1
    assert main([*db, "automate", "bus", "demo", "P1"]) == 0
    sortie = capsys.readouterr().out
    assert "bus PN1  système profinet  maître =A1+S01-A1:X1" in sortie
    assert "    1  =A1+S01-A3" in sortie and "X1     entree  → =A1+S01-A1:X1 (=A1+S01-W1)" in sortie
    assert "adresse de station 3 hors de la plage du système de bus profinet (adresse IP)" in sortie
    assert main([*db, "automate", "delier", "demo", "P1", "--", "-A3:X1", "-A1:X1"]) == 0
    assert main([*db, "automate", "delier", "demo", "P1", "--", "-A3:X1", "-A1:X1"]) == 1
    # Point multipolaire.
    assert main([*db, "automate", "point", "demo", "P1", "--poles", "{d}+,{d}-", "--", "-A2:AI0"]) == 0
    assert "pôles AI0+ AI0-" in capsys.readouterr().out
    assert main([*db, "automate", "montrer", "demo", "P1", "--", "-A2"]) == 0
    sortie = capsys.readouterr().out
    assert "[pôles AI0+ AI0-]" in sortie and "format ea (de la station)" in sortie
    # Changement d'article.
    assert main([*db, "automate", "changer-article", "demo", "P1", "acme:AI-2-4F", "--simuler", "--", "-A2"]) == 0
    sortie = capsys.readouterr().out
    assert "en trop  =A1+S01-A2:AO0" in sortie and "rien d'écrit" in sortie
    assert main([*db, "automate", "changer-article", "demo", "P1", "acme:AI-2-4F", "--", "-A2"]) == 0
    assert "=A1+S01-A2 : acme:AIO-2E2S → acme:AI-2-4F" in capsys.readouterr().out
    # Import AML avec changement d'article.
    fichier = tmp_path / "p.aml"
    assert main([*db, "automate", "aml", "demo", "P1", "--sortie", str(fichier)]) == 0
    texte = fichier.read_text(encoding="utf-8").replace("<Value>AI-2-4F</Value>", "<Value>AIO-2E2S</Value>").replace(
        "<Value>acme:AI-2-4F</Value>", "<Value>acme:AIO-2E2S</Value>")
    fichier.write_text(texte, encoding="utf-8")
    capsys.readouterr()
    assert main([*db, "automate", "importer-aml", "demo", "P1", str(fichier), "--simuler"]) == 0
    assert "article acme:AIO-2E2S dans le fichier, acme:AI-2-4F dans le projet : non modifié" in capsys.readouterr().out
    assert main([*db, "automate", "importer-aml", "demo", "P1", str(fichier), "--changer-articles"]) == 0
    assert "article acme:AI-2-4F → acme:AIO-2E2S" in capsys.readouterr().out
    assert main([*db, "automate", "montrer", "demo", "P1", "--", "-A2"]) == 0
    assert "carte =A1+S01-A2  AIO-2E2S" in capsys.readouterr().out
