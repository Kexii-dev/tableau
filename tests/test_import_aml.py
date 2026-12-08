"""Import AutomationML de la configuration automate, comme l'échange AML d'EPLAN avec le logiciel d'automate :
aller-retour sans changement, mise à jour par repère, création des cartes et des points absents, ce qui
manque au fichier signalé sans rien supprimer, conflits (rien d'écrit), simulation, variantes CAEX 2.15
et 3.0, sécurité XML, verrous, API et ligne de commande (SQLite et PostgreSQL)."""

from __future__ import annotations

import xml.etree.ElementTree as ET

import pytest

from tableau.db.depot import ErreurDepot
from tableau.db.depot_aml import importer_aml
from tableau.db.depot_automates import (
    adresser,
    boite_automate_de,
    cartes,
    modifier_point_automate,
    point_automate_par_repere,
    points_automate_de,
    reglages,
)
from tableau.db.depot_projets import appareil_par_repere
from tableau.exports.aml import CAEX, exporter_aml, lire_aml

from .test_automates import _coupleur, _scene

S01 = "=A1+S01"
N = f"{{{CAEX}}}"


@pytest.fixture
def scene(session):
    sc = _scene(session)
    p = sc["projet"]
    adresser(session, cartes(p))
    modifier_point_automate(session, point_automate_par_repere(p, "-A1:I0"), mnemonique="Marche", texte="Bouton marche")
    _coupleur(session, p)
    modifier_point_automate(session, point_automate_par_repere(p, "-A9:X1"), bus="PN1", adresse_station="3")
    return sc


def _resume(r):
    return {k: len(r[k]) for k in ("crees", "modifies", "inchanges", "conflits", "ignores", "absents")}


def _carte(racine, repere):
    return next(e for e in racine.iter(f"{N}InternalElement") if e.get("Name") == repere)


def _point(carte, designation):
    return next(i for i in carte.findall(f"{N}ExternalInterface") if i.get("Name") == designation)


def _poser(e, nom, valeur):
    """Écrit (ou remplace) l'attribut CAEX `nom` de l'élément."""
    a = next((a for a in e.findall(f"{N}Attribute") if a.get("Name") == nom), None)
    if a is None:
        a = ET.SubElement(e, f"{N}Attribute", {"Name": nom, "AttributeDataType": "xs:string"})
        ET.SubElement(a, f"{N}Value")
    a.find(f"{N}Value").text = valeur


def _ecrire(racine) -> bytes:
    ET.register_namespace("", CAEX)
    return ET.tostring(racine, encoding="utf-8", xml_declaration=True)


def test_lecture_de_l_export(scene, session):
    lu = lire_aml(exporter_aml(session, scene["projet"]))
    assert (lu["version"], lu["origine"], lu["hierarchies"]) == ("3.0", "tableau", ["P1"])
    a1 = next(c for c in lu["cartes"] if c["repere"] == "=A1+S01-A1")
    assert (a1["station"], a1["chassis"], a1["emplacement"], a1["reference"], a1["adresse_depart"]) == ("API1", "0", "1", "CPU-4E2S", "0")
    i0 = next(p for p in a1["points"] if p["designation"] == "I0")
    assert (i0["signal"], i0["adresse"], i0["mnemonique"], i0["texte"], i0["voie"]) == ("DI", "%I0.0", "Marche", "Bouton marche", "0")
    x1 = next(p for c in lu["cartes"] for p in c["points"] if c["repere"].endswith("-A9") and p["designation"] == "X1")
    assert (x1["signal"], x1["bus"], x1["adresse_station"]) == ("bus", "PN1", "3")


def test_aller_retour_sans_changement(scene, session):
    """Export puis import du même fichier : tout est inchangé, rien n'est écrit."""
    p = scene["projet"]
    r = importer_aml(session, p, exporter_aml(session, p))
    assert not r["ecrit"]
    points = sum(len(points_automate_de(c)) for c in cartes(p))
    assert _resume(r) == {"crees": 0, "modifies": 0, "inchanges": 3 + points, "conflits": 0, "ignores": 0, "absents": 0}
    assert r["constats"] == [] and r["fichier"]["cartes"] == 3


def test_mise_a_jour_par_repere(scene, session):
    """Le fichier modifié dans le logiciel d'automate met à jour structure, réglages et points ; la simulation
    ne touche à rien."""
    p = scene["projet"]
    racine = ET.fromstring(exporter_aml(session, p))
    a2 = _carte(racine, "=A1+S01-A2")
    _poser(a2, "Emplacement", "3")
    _poser(a2, "AdresseDepart", "8")
    ai0 = _point(a2, "AI0")
    _poser(ai0, "Mnemonique", "Niveau_cuve")
    _poser(ai0, "TexteFonction", "Niveau de la cuve")
    _poser(ai0, "Adresse", "%IW10")
    a1 = _carte(racine, "=A1+S01-A1")
    _poser(_point(a1, "I0"), "Mnemonique", "Marche_pompe")
    _poser(_point(_carte(racine, "=A1+S01-A9"), "X1"), "AdresseStation", "7")
    contenu = _ecrire(racine)
    r = importer_aml(session, p, contenu, appliquer=False)
    assert not r["ecrit"] and r["conflits"] == []
    modifies = {x["objet"]: x["champs"] for x in r["modifies"]}
    assert modifies == {
        "=A1+S01-A2": {"emplacement": ["2", "3"], "adresse_depart": [1, 8]},
        "=A1+S01-A2:AI0": {"adresse": ["%IW2", "%IW10"], "mnemonique": [None, "Niveau_cuve"], "texte": [None, "Niveau de la cuve"]},
        "=A1+S01-A1:I0": {"mnemonique": ["Marche", "Marche_pompe"]},
        "=A1+S01-A9:X1": {"adresse_station": ["3", "7"]},
    }
    assert point_automate_par_repere(p, "-A1:I0").mnemonique == "Marche"  # simulation : rien d'écrit
    r = importer_aml(session, p, contenu)
    assert r["ecrit"]
    assert (reglages(scene["a2"])["emplacement"], reglages(scene["a2"])["adresse_depart"]) == ("3", 8)
    ai0 = point_automate_par_repere(p, "-A2:AI0")
    assert (ai0.adresse, ai0.mnemonique, ai0.libelle) == ("%IW10", "Niveau_cuve", {"fr": "Niveau de la cuve"})
    assert point_automate_par_repere(p, "-A2:AI1").adresse == "%IW4"  # pas réadressé : le fichier fait foi
    assert point_automate_par_repere(p, "-A9:X1").adresse_station == "7"
    # Rejouer : tout est inchangé.
    r = importer_aml(session, p, contenu)
    assert not r["ecrit"] and not r["modifies"] and not r["conflits"]


def test_valeur_absente_n_efface_pas(scene, session):
    """Une valeur absente du fichier ne change rien : le fichier n'efface pas."""
    p = scene["projet"]
    racine = ET.fromstring(exporter_aml(session, p))
    i0 = _point(_carte(racine, "=A1+S01-A1"), "I0")
    for a in [a for a in i0.findall(f"{N}Attribute") if a.get("Name") in ("Mnemonique", "TexteFonction")]:
        i0.remove(a)
    r = importer_aml(session, p, _ecrire(racine))
    assert not r["modifies"] and point_automate_par_repere(p, "-A1:I0").mnemonique == "Marche"


def test_creation_des_cartes_et_des_points(scene, session):
    """Carte absente : créée depuis l'article reconnu (référence), ou sans article avec un constat ; point
    absent d'une carte existante : créé."""
    p = scene["projet"]
    racine = ET.fromstring(exporter_aml(session, p))
    a1 = _carte(racine, "=A1+S01-A1")
    q2 = ET.SubElement(a1, f"{N}ExternalInterface", {"Name": "Q2", "ID": "{q2}"})
    _poser(q2, "TypeSignal", "DO")
    _poser(q2, "Adresse", "%Q0.2")
    _poser(q2, "Mnemonique", "Vanne")
    hierarchie = racine.find(f"{N}InstanceHierarchy")
    # Une CPU compacte reconnue par sa seule référence, dans une nouvelle station.
    a5 = ET.SubElement(hierarchie, f"{N}InternalElement", {"Name": "=A1+S01-A5", "ID": "{a5}"})
    _poser(a5, "Station", "API2")
    _poser(a5, "Reference", "CPU-4E2S")
    i0 = ET.SubElement(a5, f"{N}ExternalInterface", {"Name": "I0"})
    _poser(i0, "Mnemonique", "Capteur")
    _poser(i0, "Adresse", "%I0.0")
    # Une carte d'un fabricant inconnu de la bibliothèque, avec ses points.
    a6 = ET.SubElement(hierarchie, f"{N}InternalElement", {"Name": "=A1+S01-A6"})
    _poser(a6, "Station", "API2")
    _poser(a6, "Emplacement", "2")
    _poser(a6, "Reference", "6ES7 521-1BL00-0AB0")
    _poser(a6, "Designation", "DQ 16x24VDC")
    for k in range(2):
        q = ET.SubElement(a6, f"{N}ExternalInterface", {"Name": f"Q{k}"})
        _poser(q, "TypeSignal", "DigitalOutput")
        _poser(q, "Adresse", f"%Q4.{k}")
    contenu = _ecrire(racine)
    r = importer_aml(session, p, contenu, appliquer=False)
    assert r["conflits"] == [] and not r["ecrit"]
    assert [(x["objet"], x.get("article")) for x in r["crees"] if x["type"] == "carte"] == [
        ("=A1+S01-A5", "acme:CPU-4E2S"), ("=A1+S01-A6", None)]
    assert {x["objet"] for x in r["crees"] if x["type"] == "point"} == {
        "=A1+S01-A1:Q2", "=A1+S01-A5:I0", "=A1+S01-A6:Q0", "=A1+S01-A6:Q1"}
    assert [(c["regle"], c["objet"]) for c in r["constats"]] == [("automate.aml_sans_article", "=A1+S01-A6")]
    assert "6ES7 521-1BL00-0AB0" in r["constats"][0]["message"]
    with pytest.raises(ErreurDepot):
        appareil_par_repere(p, "=A1+S01-A5")  # simulation
    r = importer_aml(session, p, contenu)
    assert r["ecrit"]
    a5 = appareil_par_repere(p, "=A1+S01-A5")
    assert boite_automate_de(a5).articles[0].article.cle == "acme:CPU-4E2S"
    assert reglages(a5)["station"] == "API2"
    assert [(f.designation, f.mnemonique) for f in points_automate_de(a5) if f.mnemonique] == [("I0", "Capteur")]
    a6 = appareil_par_repere(p, "=A1+S01-A6")
    assert not boite_automate_de(a6).articles and a6.libelle == {"fr": "DQ 16x24VDC"}
    assert [(f.designation, f.type, f.adresse) for f in points_automate_de(a6)] == [
        ("Q0", "sortie_binaire", "%Q4.0"), ("Q1", "sortie_binaire", "%Q4.1")]
    q2 = point_automate_par_repere(p, "-A1:Q2")
    assert (q2.type, q2.adresse, q2.mnemonique) == ("sortie_binaire", "%Q0.2", "Vanne")
    # L'aller-retour suivant est sans changement.
    r = importer_aml(session, p, exporter_aml(session, p))
    assert not r["crees"] and not r["modifies"] and not r["conflits"]


def test_absents_signales_rien_supprime(scene, session):
    p = scene["projet"]
    racine = ET.fromstring(exporter_aml(session, p))
    a1 = _carte(racine, "=A1+S01-A1")
    a1.remove(_point(a1, "Q1"))
    a9 = _carte(racine, "=A1+S01-A9")
    for parent in racine.iter():
        if a9 in list(parent):
            parent.remove(a9)
    r = importer_aml(session, p, _ecrire(racine))
    assert sorted((x["type"], x["objet"]) for x in r["absents"]) == [("carte", "=A1+S01-A9"), ("point", "=A1+S01-A1:Q1")]
    # Rien supprimé : marqués pour suppression (« Zum Löschen markiert » d'EPLAN, lot V5-2), seule écriture de l'import.
    assert r["ecrit"]
    assert appareil_par_repere(p, "-A9") and point_automate_par_repere(p, "-A1:Q1")
    assert appareil_par_repere(p, "-A9").proprietes.get("a_supprimer") and point_automate_par_repere(p, "-A1:Q1").proprietes.get("a_supprimer")
    # Avec une station : seules les cartes de cette station sont importées et signalées.
    r = importer_aml(session, p, exporter_aml(session, p), station="API2")
    assert r["absents"] == [] and len(r["ignores"]) == 3


def test_conflits_rien_n_est_ecrit(scene, session):
    p = scene["projet"]
    racine = ET.fromstring(exporter_aml(session, p))
    a1 = _carte(racine, "=A1+S01-A1")
    _poser(_point(a1, "I1"), "TypeSignal", "AI")  # type différent du projet
    _poser(_point(a1, "I2"), "Mnemonique", "Marche")  # déjà porté par I0
    _poser(_point(a1, "Q0"), "Mnemonique", "Pompe")  # sans conflit, mais rien ne sera écrit
    nouveau = ET.SubElement(a1, f"{N}ExternalInterface", {"Name": "Q9"})
    _poser(nouveau, "Adresse", "%Q9.0")  # point à créer sans type de signal
    a2 = _carte(racine, "=A1+S01-A2")
    _poser(_point(a2, "AI0"), "Adresse", "%IW4")  # déjà portée par AI1
    _poser(a2, "FormatAdresse", "inconnu")
    r = importer_aml(session, p, _ecrire(racine))
    assert not r["ecrit"]
    motifs = sorted((x["objet"], x["motif"]) for x in r["conflits"])
    assert motifs[0] == ("=A1+S01-A1:I1", "type de signal AI dans le fichier, DI dans le projet")
    assert ("=A1+S01-A1:I2", "mnémonique Marche déjà porté par =A1+S01-A1:I0") in motifs
    assert ("=A1+S01-A1:Q9", "point à créer sans type de signal") in motifs
    assert any(o == "=A1+S01-A2" and "inconnu" in m for o, m in motifs)
    assert point_automate_par_repere(p, "-A1:Q0").mnemonique is None


def test_variantes_caex(session):
    """CAEX 2.15 sans espace de noms, attributs en anglais, structure Rack/Slot, interfaces héritées d'une
    SystemUnitClass, carte reconnue à sa classe de rôle."""
    from .test_automates import charger_demo
    from tableau.db.depot_projets import creer_projet

    charger_demo(session)
    p = creer_projet(session, "demo", "P2", "Projet deux")
    aml = """<?xml version="1.0" encoding="utf-8"?>
<CAEXFile FileName="tia.aml" SchemaVersion="2.15" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <SystemUnitClassLib Name="Modules">
    <SystemUnitClass Name="DI8">
      <Attribute Name="OrderNumber"><Value>CPU-4E2S</Value></Attribute>
      <ExternalInterface Name="I0" RefBaseClassPath="AutomationMLInterfaceClassLib/AutomationMLBaseInterface/PortConnector/SignalInterface">
        <Attribute Name="SignalType"><Value>DigitalInput</Value></Attribute>
      </ExternalInterface>
    </SystemUnitClass>
  </SystemUnitClassLib>
  <InstanceHierarchy Name="TIA">
    <InternalElement Name="PLC_1" ID="1">
      <Attribute Name="Type"><Value>CPU</Value></Attribute>
      <InternalElement Name="Rack_0" ID="2">
        <Attribute Name="Type"><Value>Rack</Value></Attribute>
        <InternalElement Name="=A1+S01-A3" ID="3" RefBaseSystemUnitPath="Modules/DI8">
          <Attribute Name="Slot"><Value>4</Value></Attribute>
          <RoleRequirements RefBaseRoleClassPath="AutomationMLBaseRoleClassLib/AutomationMLBaseRole/Resource/ControlEquipment"/>
          <ExternalInterface Name="I0">
            <Attribute Name="Address"><Value>%I8.0</Value></Attribute>
            <Attribute Name="Symbol"><Value>Fin_de_course</Value></Attribute>
            <Attribute Name="Comment"><Value>Fin de course haut</Value></Attribute>
          </ExternalInterface>
          <ExternalInterface Name="Lien" RefBaseClassPath="AutomationMLInterfaceClassLib/AutomationMLBaseInterface/Communication"/>
        </InternalElement>
      </InternalElement>
    </InternalElement>
  </InstanceHierarchy>
</CAEXFile>"""
    lu = lire_aml(aml)
    (c,) = lu["cartes"]
    assert (lu["version"], c["repere"], c["station"], c["chassis"], c["emplacement"], c["reference"]) == (
        "2.15", "=A1+S01-A3", "PLC_1", "Rack_0", "4", "CPU-4E2S")
    assert c["points"] == [{"designation": "I0", "id": None, "signal": "DI", "adresse": "%I8.0", "mnemonique": "Fin_de_course",
                            "texte": "Fin de course haut"}]
    r = importer_aml(session, p, aml)
    assert r["ecrit"] and r["conflits"] == []
    i0 = point_automate_par_repere(p, "=A1+S01-A3:I0")
    assert (i0.adresse, i0.mnemonique, i0.libelle) == ("%I8.0", "Fin_de_course", {"fr": "Fin de course haut"})
    assert reglages(i0.appareil) == {"station": "PLC_1", "chassis": "Rack_0", "emplacement": "4", "adresse_depart": 0, "format": None}


@pytest.mark.parametrize("contenu, motif", [
    ('<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaaa">]><CAEXFile>&a;</CAEXFile>', "DOCTYPE"),
    ('<?xml version="1.0"?><!DOCTYPE x SYSTEM "file:///etc/passwd"><CAEXFile/>', "DOCTYPE"),
    ("<CAEXFile><InstanceHierarchy>", "illisible"),
    ("<autre/>", "racine CAEXFile"),
    (b'<?xml version="1.0" encoding="x"?><CAEXFile/>', "encodage"),  # encodage inconnu : LookupError d'expat
    (b'<?xml version="1.0" encoding="utf-7"?><CAEXFile/>', "encodage"),  # non pris en charge : ValueError
    ('<CAEXFile a:b="1"/>', "illisible"),  # préfixe non déclaré : ParseError de l'analyseur à espaces de noms
])
def test_securite_xml(scene, session, contenu, motif):
    with pytest.raises(ErreurDepot, match=motif):
        importer_aml(session, scene["projet"], contenu)


def test_droits_et_verrous(scene, session):
    """L'import écrit comme la saisie : un projet verrouillé par un autre refuse, la simulation passe."""
    from tableau.db.verrous import ErreurVerrou, prendre

    p = scene["projet"]
    racine = ET.fromstring(exporter_aml(session, p))
    _poser(_point(_carte(racine, "=A1+S01-A1"), "I1"), "Mnemonique", "Arret")
    contenu = _ecrire(racine)
    prendre(session, p, acteur="autre")
    assert len(importer_aml(session, p, contenu, appliquer=False)["modifies"]) == 1
    with pytest.raises(ErreurVerrou, match="autre"):
        importer_aml(session, p, contenu)


# --- API et ligne de commande -------------------------------------------------------------------------


def test_api_import_aml(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session

    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        sc = _scene(s)
        s.commit()
        projet = str(sc["projet"].id)
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    aml = c.get(f"/projets/{projet}/automates.aml").content
    racine = ET.fromstring(aml)
    _poser(_point(_carte(racine, "=A1+S01-A1"), "I0"), "Mnemonique", "Marche")
    contenu = _ecrire(racine)
    entete = {"content-type": "application/xml"}
    assert TestClient(creer_app(url)).post(f"/projets/{projet}/automates.aml", content=contenu, headers=entete).status_code == 403
    r = c.post(f"/projets/{projet}/automates.aml", params={"simuler": True}, content=contenu, headers=entete).json()
    assert not r["ecrit"] and r["modifies"][0]["objet"] == "=A1+S01-A1:I0"
    r = c.post(f"/projets/{projet}/automates.aml", content=contenu, headers=entete).json()
    assert r["ecrit"]
    assert c.post(f"/projets/{projet}/automates.aml", content=contenu, headers=entete).json()["ecrit"] is False
    assert c.post(f"/projets/{projet}/automates.aml", content=b"<a", headers=entete).status_code == 422


def test_cli_import_aml(tmp_path, capsys):
    from tableau.cli import main

    from .conftest import PROFIL_DEMO

    db = ["--db", f"sqlite:///{tmp_path / 'cli.db'}", "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    assert main([*db, "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert main([*db, "projet", "creer", "demo", "P1", "Projet un"]) == 0
    assert main([*db, "automate", "ajouter", "demo", "P1", "acme:CPU-4E2S", "--structure", S01, "--station", "API1",
                 "--chassis", "0", "--emplacement", "1"]) == 0
    assert main([*db, "automate", "aml", "demo", "P1", "--sortie", str(tmp_path)]) == 0
    fichier = tmp_path / "Automates_P1.aml"
    capsys.readouterr()
    assert main([*db, "automate", "importer-aml", "demo", "P1", str(fichier)]) == 0
    assert "0 créé(s), 0 modifié(s), 9 inchangé(s), 0 conflit(s)" in capsys.readouterr().out
    racine = ET.fromstring(fichier.read_bytes())
    _poser(_point(_carte(racine, "=A1+S01-A1"), "I0"), "Mnemonique", "Marche")
    _poser(_point(_carte(racine, "=A1+S01-A1"), "I1"), "TypeSignal", "AO")
    fichier.write_bytes(_ecrire(racine))
    assert main([*db, "automate", "importer-aml", "demo", "P1", str(fichier)]) == 1
    sortie = capsys.readouterr().out
    assert "conflit   =A1+S01-A1:I1" in sortie and "rien d'écrit" in sortie
    _poser(_point(_carte(racine, "=A1+S01-A1"), "I1"), "TypeSignal", "DI")
    fichier.write_bytes(_ecrire(racine))
    assert main([*db, "automate", "importer-aml", "demo", "P1", str(fichier), "--simuler"]) == 0
    assert "modifié   =A1+S01-A1:I0" in capsys.readouterr().out
    assert main([*db, "automate", "importer-aml", "demo", "P1", str(fichier)]) == 0
    assert "écrit" in capsys.readouterr().out
    assert main([*db, "automate", "montrer", "demo", "P1", "--", "-A1"]) == 0
    assert "Marche" in capsys.readouterr().out
