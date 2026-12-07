"""Échange XML du projet entier, comme l'export et l'import de projet d'EPLAN : aller-retour export → import →
export identique (au code près) sur la base de démonstration, instantané identique, révisions figées en
option, autre profil (articles absents signalés), refus d'un fichier incohérent sans rien écrit, sécurité XML,
simulation, droits, ligne de commande et API (SQLite et PostgreSQL)."""

from __future__ import annotations

import copy
import re
import xml.etree.ElementTree as ET

import pytest
import yaml

from tableau.db.acces import ErreurDroit
from tableau.db.base import ouvrir_session
from tableau.db.depot import ErreurDepot, profil_par_code
from tableau.db.depot_implantation import pages_implantation
from tableau.db.depot_projets import projet_par_code
from tableau.db.depot_routage import REGLAGES, router, routages_du_projet
from tableau.db.depot_schemas import calculer_schema, controler_schema, nom_page
from tableau.db.depot_xml import importer_xml
from tableau.db.instantane import comparer, instantane
from tableau.exports.xml_projet import FORMAT, exporter_xml

from .test_projets import charger_demo

UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")


@pytest.fixture
def demo(fabrique):
    """La base de démonstration complète (`exemples/demo_editeur.py`) dans la base du test : tous les objets
    d'un projet (bornier, câbles, fiches, automates, implantation, macros, rapports, révisions, garde…).
    Construite une fois par session, restaurée pour chaque test (`conftest.py`)."""
    with ouvrir_session(fabrique, "demo") as s:  # la démonstration déclare ses utilisateurs : « demo » administre
        yield s


def _projet(s, code="DEMO", profil="demo"):
    return projet_par_code(s, profil_par_code(s, profil), code)


def _sans_code(xml: bytes, code: str) -> bytes:
    return xml.replace(f'code="{code}"'.encode(), b'code="DEMO"', 1)


def test_aller_retour_identique(demo):
    p = _projet(demo)
    avant = exporter_xml(demo, p, revisions=True)
    assert exporter_xml(demo, p, revisions=True) == avant, "deux exports du même projet sont identiques"
    assert not UUID.search(avant.decode()), "aucun UUID de la base dans le fichier"
    racine = ET.fromstring(avant)
    assert racine.get("format") == str(FORMAT) and racine.get("profil") == "demo"
    assert len(racine.findall("revisions/revision")) == 1  # 1.0 figée ; 1.1 ouverte n'est pas exportée

    r = importer_xml(demo, avant, "COPIE")
    assert r["ecrit"] and r["projet"] == "COPIE" and r["constats"] == []
    assert r["comptes"]["appareil"] == len(p.appareils) and r["comptes"]["revision"] == 1
    demo.commit()  # vérification en ligne comprise

    q = _projet(demo, "COPIE")
    apres = exporter_xml(demo, q, revisions=True)
    assert _sans_code(apres, "COPIE") == avant, "export → import → export : même fichier"
    # Même instantané (au code près) : pas un objet, pas une zone de révision de différence.
    i1, i2 = instantane(demo, p), instantane(demo, q)
    i2["projet"]["code"] = i1["projet"]["code"]
    assert i1 == i2
    assert comparer(i1, i2) == {"ajoutes": [], "modifies": [], "supprimes": []}
    # Le routage des fils n'est pas échangé, ses réglages si (revue 21/11 b) : périmé, sans fils, il se recalcule ;
    # relancé, il donne les mêmes résultats.
    copies = {nom_page(pg): pg for pg in pages_implantation(demo, q)}
    routages = routages_du_projet(demo, p)
    importes = routages_du_projet(demo, q)
    assert routages and len(importes) == len(routages)
    assert all(perime and not r.fils and r.parametres == o.parametres for (r, _, perime), (o, _, _) in zip(importes, routages))
    for r, pg, _perime in routages:
        routee = router(demo, copies[nom_page(pg)], **{k: r.parametres[k] for k in REGLAGES})
        sans_uuid = lambda fils: [{k: v for k, v in f.items() if k != "porteurs"} for f in fils]  # noqa: E731
        assert sans_uuid(routee.fils) == sans_uuid(r.fils)
        assert [{k: v for k, v in x.items() if k not in ("id", "page")} for x in routee.remplissage] == \
            [{k: v for k, v in x.items() if k not in ("id", "page")} for x in r.remplissage]
    # Le projet recréé se calcule comme l'original : mêmes constats, mêmes nuages de révision.
    assert sorted(map(str, controler_schema(demo, q))) == sorted(map(str, controler_schema(demo, p)))
    s1, s2 = calculer_schema(demo, p), calculer_schema(demo, q)
    assert len(s2.pages) == len(s1.pages) and len(s2.nuages) == len(s1.nuages) > 0


def test_sans_revisions_et_autre_code(demo):
    p = _projet(demo)
    xml = exporter_xml(demo, p)
    assert ET.fromstring(xml).find("revisions") is None
    r = importer_xml(demo, xml, "SANS-REV", titre="Copie sans révisions")
    assert r["titre"] == "Copie sans révisions" and "revision" not in r["comptes"]
    q = _projet(demo, "SANS-REV")
    assert q.revisions == [] and q.titre == "Copie sans révisions"
    assert len(q.appareils) == len(p.appareils)
    # Les liens des macros insérées suivent les objets recréés : l'insertion est relue dans le nouveau projet.
    from tableau.db.depot_macros import etat_insertion, insertions

    assert [etat_insertion(demo, i) for i in insertions(demo, q)] == [etat_insertion(demo, i) for i in insertions(demo, p)]
    ins = insertions(demo, q)[0]
    ids_q = {str(a.id) for a in q.appareils}
    assert {a["id"] for a in ins.appareils} <= ids_q


def test_autre_profil_articles_absents(demo, copie_demo):
    """Recréé dans un autre profil : un article absent n'est pas posé et devient un constat."""
    entete = copie_demo / "profil.yaml"
    entete.write_text(entete.read_text(encoding="utf-8").replace("code: demo", "code: autre", 1), encoding="utf-8")
    fichier = copie_demo / "bibliotheque" / "articles" / "implantation.yaml"
    donnees = yaml.safe_load(fichier.read_text(encoding="utf-8"))
    donnees["articles"] = [a for a in donnees["articles"] if a["reference"] != "CF-600x800"]
    fichier.write_text(yaml.safe_dump(donnees, allow_unicode=True), encoding="utf-8")
    charger_demo(demo, copie_demo)

    xml = exporter_xml(demo, _projet(demo))
    r = importer_xml(demo, xml, profil="autre")
    assert r["projet"] == "DEMO" and r["profil"] == "autre"
    regles = [(c["regle"], c["message"]) for c in r["constats"]]
    assert ("import.profil", "projet du profil demo, recréé dans le profil autre") in regles
    absents = [c for c in r["constats"] if c["regle"] == "import.article_absent"]
    assert absents and all("acme:CF-600x800" in c["message"] for c in absents)
    q = _projet(demo, "DEMO", "autre")
    assert q.profil.code == "autre"
    armoire = next(o for pg in calculer_schema(demo, q).pages for o in pg.objets_implantation if o.type == "armoire")
    assert armoire.article is None and armoire.designation == "A1"
    demo.commit()


def _modifier(xml: bytes, fn) -> bytes:
    racine = ET.fromstring(xml)
    fn(racine)
    return ET.tostring(racine, encoding="utf-8")


def test_refus_sans_rien_ecrire(demo):
    p = _projet(demo)
    xml = exporter_xml(demo, p)
    profil = profil_par_code(demo, "demo")

    def absent(code):
        return projet_par_code(demo, profil, code, obligatoire=False) is None

    with pytest.raises(ErreurDepot, match="déjà présent"):
        importer_xml(demo, xml)  # même code dans le même profil
    cas = {
        "R1": (lambda r: r.find("pages/page/symbole").set("fonction", "A999.F1"), "inconnu"),
        "R2": (lambda r: r.find("pages/page/symbole").set("symbole", "rien"), "symbole 'rien' absent"),
        "R3": (lambda r: r.find("appareils/appareil/fonction").set("definition", "rien"), "définition de fonction 'rien'"),
        "R4": (lambda r: r.find("appareils/appareil").set("structure", "=Z9"), "structure =Z9 non déclarée"),
        "R5": (lambda r: r.find("appareils/appareil").set("id", r.findall("appareils/appareil")[1].get("id")), "en double"),
        "R6": (lambda r: r.find("pages").append(r.find("pages/page")), "en double"),
        "R7": (lambda r: r.find("projet").set("langue", "xx"), "langue 'xx'"),
        "R8": (lambda r: r.find("pages/page/symbole").set("x", "loin"), "nombre attendu"),
    }
    for code, (fn, motif) in cas.items():
        with pytest.raises(ErreurDepot, match=motif):
            importer_xml(demo, _modifier(xml, fn), code)
        assert absent(code), f"{code} : rien d'écrit"
    with pytest.raises(ErreurDepot, match="format"):
        importer_xml(demo, xml.replace(f'format="{FORMAT}"'.encode(), f'format="{FORMAT + 1}"'.encode()), "R9")
    with pytest.raises(ErreurDepot, match="racine projet-tableau"):
        importer_xml(demo, b"<autre/>", "R10")
    # Sécurité XML : ni DOCTYPE ni entité (pas d'entité externe, pas de bombe d'expansion).
    bombe = b'<?xml version="1.0"?><!DOCTYPE p [<!ENTITY a "aaaa"><!ENTITY b "&a;&a;&a;">]><projet-tableau format="1">&b;</projet-tableau>'
    with pytest.raises(ErreurDepot, match="DOCTYPE"):
        importer_xml(demo, bombe, "R11")
    externe = b'<?xml version="1.0"?><!DOCTYPE p SYSTEM "file:///etc/passwd"><projet-tableau format="1"/>'
    with pytest.raises(ErreurDepot, match="DOCTYPE"):
        importer_xml(demo, externe, "R12")
    with pytest.raises(ErreurDepot, match="illisible"):
        importer_xml(demo, b"<projet-tableau", "R13")
    assert all(absent(f"R{k}") for k in range(9, 14))
    demo.commit()  # la session reste utilisable après les refus


def test_simulation(demo):
    xml = exporter_xml(demo, _projet(demo), revisions=True)
    r = importer_xml(demo, xml, "SIMUL", ecrire=False)
    assert not r["ecrit"] and r["comptes"]["page"] > 20
    assert projet_par_code(demo, profil_par_code(demo, "demo"), "SIMUL", obligatoire=False) is None
    demo.commit()


def test_droits(demo, fabrique):
    """Créer un projet par import demande `projet.creer` : un lecteur est refusé."""
    xml = exporter_xml(demo, _projet(demo))
    with ouvrir_session(fabrique, "lea") as s:
        with pytest.raises(ErreurDroit):
            importer_xml(s, xml, "LECTURE")
            s.commit()


def test_cli(demo, fabrique, tmp_path, capsys):
    from tableau.cli import main

    url = fabrique.kw["bind"].url.render_as_string(hide_password=False)
    db = ["--db", url, "--acteur", "demo"]
    assert main([*db, "projet", "exporter-xml", "demo", "DEMO", "--sortie", str(tmp_path), "--revisions"]) == 0
    fichier = tmp_path / "DEMO.xml"
    assert fichier.exists() and "exporté" in capsys.readouterr().out
    assert main([*db, "projet", "importer-xml", "demo", "CLI", str(fichier), "--simuler"]) == 0
    assert "simulation, rien d'écrit" in capsys.readouterr().out
    assert main([*db, "projet", "importer-xml", "demo", "CLI", str(fichier), "--titre", "Par la CLI"]) == 0
    assert "projet CLI (demo)" in capsys.readouterr().out
    assert main([*db, "projet", "importer-xml", "demo", "CLI", str(fichier)]) == 1
    assert "déjà présent" in capsys.readouterr().err
    assert main([*db, "projet", "exporter-xml", "demo", "CLI", "--sortie", str(tmp_path / "cli.xml"), "--revisions"]) == 0
    copie, original = ET.fromstring((tmp_path / "cli.xml").read_bytes()), ET.fromstring(fichier.read_bytes())
    assert copie.find("projet").get("titre") == "Par la CLI"
    copie.find("projet").attrib.update(code="DEMO", titre=original.find("projet").get("titre"))
    assert ET.tostring(copie) == ET.tostring(original)


def test_api(demo, fabrique):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app

    url = fabrique.kw["bind"].url.render_as_string(hide_password=False)
    ident = str(_projet(demo).id)
    lecture = TestClient(creer_app(url))
    rep = lecture.get(f"/projets/{ident}/projet.xml", params={"revisions": True})
    assert rep.status_code == 200 and rep.headers["content-type"].startswith("application/xml")
    assert "DEMO.xml" in rep.headers["content-disposition"]
    xml = rep.content
    entete = {"content-type": "application/xml"}
    assert lecture.post("/profils/demo/projets.xml", params={"code_projet": "API"}, content=xml, headers=entete).status_code == 403
    c = TestClient(creer_app(url, acteur="demo", ecriture=True))
    r = c.post("/profils/demo/projets.xml", params={"code_projet": "API", "simuler": True}, content=xml, headers=entete).json()
    assert r["ecrit"] is False and "id" not in r
    r = c.post("/profils/demo/projets.xml", params={"code_projet": "API"}, content=xml, headers=entete).json()
    assert r["ecrit"] and r["projet"] == "API"
    assert _sans_code(c.get(f"/projets/{r['id']}/projet.xml", params={"revisions": True}).content, "API") == xml
    rep = c.post("/profils/demo/projets.xml", params={"code_projet": "API"}, content=xml, headers=entete)
    assert rep.status_code == 422 and "déjà présent" in rep.json()["detail"]
    assert c.post("/profils/demo/projets.xml", params={"code_projet": "X"}, content=b"<a", headers=entete).status_code == 422


# --- robustesse de l'import (campagne de torture du 07/12, lot B) -------------------------------------


def _attribut(chemin: str, nom: str, valeur: str):
    return lambda r: r.findall(chemin)[0].set(nom, valeur)


@pytest.mark.parametrize("fn, motif", [
    # Entier hors de l'INTEGER de la base (P1) : refus, plus d'`OverflowError` à l'écriture.
    (_attribut("structures/structure", "ordre", "99999999999999999999"), "hors limites"),
    (_attribut("pages/page", "ordre", "2147483648"), "hors limites"),
    (_attribut("structures/structure", "ordre", "9" * 5000), "entier attendu"),  # plus de 4300 chiffres
    # Énumérations et dimensions des contraintes CHECK (P1) : refus, plus d'`IntegrityError` au flush.
    (_attribut(".//point-appareil", "cote", "dessus"), "cote"),
    (_attribut(".//insertion", "adresses", "true"), "adresses"),
    (_attribut(".//insertion", "type", "x"), "type"),
    (_attribut(".//objet-implantation", "type", "x"), "type"),
    (_attribut(".//boite-noire", "largeur", "0"), "positif"),
    (_attribut(".//placement-implantation", "rotation", "45"), "rotation"),
    (_attribut("pages/page/symbole", "rotation", "45"), "rotation"),
    (_attribut("pages/page/symbole", "conducteurs", "0"), "positif"),
])
def test_refus_valeurs_hors_contraintes(demo, fn, motif):
    """Une valeur hors des contraintes de la base est refusée par `ErreurDepot`, rien d'écrit (plus d'exception
    brute, qui était une erreur 500 dans l'API)."""
    xml = _modifier(exporter_xml(demo, _projet(demo)), fn)
    with pytest.raises(ErreurDepot, match=motif):
        importer_xml(demo, xml, "HORS")
    assert projet_par_code(demo, profil_par_code(demo, "demo"), "HORS", obligatoire=False) is None


@pytest.mark.parametrize("identifiant", ["-K" + "1" * 4400, "-K1" * 1100])
def test_repere_demesure_refuse_sur_tous_les_moteurs(demo, identifiant):
    """Un repère démesuré (P2) n'est ni une `ValueError` ni une `RecursionError`, ni une `DataError` de PostgreSQL :
    plus long que sa colonne, il est refusé par `ErreurDepot` sur tous les moteurs (SQLite le gardait sans rien
    dire), rien d'écrit."""
    xml = _modifier(exporter_xml(demo, _projet(demo)), _attribut("appareils/appareil", "identifiant", identifiant))
    with pytest.raises(ErreurDepot, match="trop long"):
        importer_xml(demo, xml, "DEMESURE")
    assert projet_par_code(demo, profil_par_code(demo, "demo"), "DEMESURE", obligatoire=False) is None


def test_repere_hors_syntaxe_importe_et_signale(demo):
    """Un repère hors syntaxe qui tient dans sa colonne (numéro de plus de 18 chiffres) est repris tel quel, et le
    contrôle du repérage le signale."""
    from tableau.db.controles import controler_projet

    xml = _modifier(exporter_xml(demo, _projet(demo)), _attribut("appareils/appareil", "identifiant", "-K" + "1" * 30))
    importer_xml(demo, xml, "DEMESURE")
    constats = controler_projet(demo, _projet(demo, "DEMESURE"))
    assert any(c.regle == "reperage.syntaxe" for c in constats)
    demo.rollback()


@pytest.mark.parametrize("contenu", ["NaN", "Infinity", "[NaN]", '{"x": -Infinity}', "1e999"])
def test_refus_json_non_fini(demo, contenu):
    """`NaN` et `Infinity` (que `json.loads` admet) sont refusés comme par `_float` : ni JSON, ni JSONB (P6)."""
    def fn(r):
        next(x for x in r.iter("propriete") if x.get("type") == "json").text = contenu

    with pytest.raises(ErreurDepot, match="JSON invalide"):
        importer_xml(demo, _modifier(exporter_xml(demo, _projet(demo)), fn), "NAN")


def test_filet_exception_inattendue(demo, monkeypatch):
    """Dernier filet (P1) : une exception levée par les données hors des contrôles prévus refuse l'import et la
    fusion (`ErreurDepot`, rien d'écrit), la cause chaînée ; une erreur de droits ou de dépôt passe telle quelle."""
    import tableau.db.depot_xml as dx
    from tableau.db.depot_xml import fusionner_xml

    xml = exporter_xml(demo, _projet(demo))

    def casse(*_args):
        raise ValueError("forme inattendue")

    monkeypatch.setattr(dx, "_reste", casse)
    with pytest.raises(ErreurDepot, match="ValueError : forme inattendue") as info:
        importer_xml(demo, xml, "FILET")
    assert isinstance(info.value.__cause__, ValueError)
    assert projet_par_code(demo, profil_par_code(demo, "demo"), "FILET", obligatoire=False) is None
    with pytest.raises(ErreurDepot, match="rien d'écrit"):
        fusionner_xml(demo, _projet(demo), xml, pages_existantes="ajouter")
    monkeypatch.setattr(dx, "_reste", lambda *_a: (_ for _ in ()).throw(ErreurDroit("droit refusé")))
    with pytest.raises(ErreurDroit, match="droit refusé"):
        importer_xml(demo, xml, "FILET")
    demo.commit()


@pytest.mark.parametrize("variante, motif", [
    ("meme_borne", "deux bornes différentes"),
    ("type_inconnu", "type de pont inconnu"),
    ("quantite_negative", "quantité positive"),
    ("double", "déjà présent"),
])
def test_ponts_regles_de_la_saisie(demo, variante, motif):
    """L'import d'un `<pont>` applique les règles de `ajouter_pont` (P5)."""
    from tableau.db.depot_borniers import ajouter_pont, est_borne

    for ap in _projet(demo).appareils:  # la démonstration n'a pas de pont : un, par la saisie
        bornes = [f for f in ap.fonctions if est_borne(f)]
        paires = [(a, b) for a in bornes for b in bornes if a is not b and a.proprietes.get("niveau") == b.proprietes.get("niveau")]
        if paires:
            ajouter_pont(demo, *paires[0])
            break
    xml = exporter_xml(demo, _projet(demo))
    assert importer_xml(demo, xml, "PONTS", ecrire=False)["comptes"]["pont"] == 1  # le pont de la saisie passe

    def fn(r):
        pont = next(r.iter("pont"))
        if variante == "meme_borne":
            pont.set("b", pont.get("a"))
        elif variante == "type_inconnu":
            pont.set("type", "x")
        elif variante == "quantite_negative":
            pont.set("quantite", "-5")
        else:
            next(p for p in r.iter() if pont in list(p)).append(copy.deepcopy(pont))

    with pytest.raises(ErreurDepot, match=motif):
        importer_xml(demo, _modifier(xml, fn), "PONTS")
    assert projet_par_code(demo, profil_par_code(demo, "demo"), "PONTS", obligatoire=False) is None


def test_retour_chariot_aller_retour(demo):
    """Un retour chariot dans un texte d'élément est écrit `&#13;` et relu tel quel (P10) ; en attribut,
    `ElementTree` l'échappait déjà."""
    p = _projet(demo)
    p.notes, p.titre, p.proprietes = "a\rb\r\nc", "T\r", {**p.proprietes, "k": "x\ry"}
    demo.flush()
    xml = exporter_xml(demo, p)
    assert b"\r" not in xml and b"a&#13;b&#13;\nc" in xml
    importer_xml(demo, xml, "CR")
    q = _projet(demo, "CR")
    assert (q.notes, q.titre, q.proprietes["k"]) == ("a\rb\r\nc", "T\r", "x\ry")
    assert _sans_code(exporter_xml(demo, q), "CR") == xml
    demo.rollback()


def test_saisie_repere_demesure_refusee(demo):
    """La saisie d'un repère démesuré est refusée proprement (P2), sans `ValueError` ni `RecursionError`."""
    from tableau.db.depot_projets import ajouter_appareil

    for identifiant in ("-K" + "1" * 4400, "-K1" * 1100):
        with pytest.raises(ErreurDepot, match="refusé"):
            ajouter_appareil(demo, _projet(demo), identifiant)
        demo.rollback()


@pytest.mark.parametrize("donnees, motif", [
    (b'<?xml version="1.0" encoding="x"?><projet-tableau format="1"/>', "encodage"),  # P3 : LookupError
    (b'<?xml version="1.0" encoding="utf-7"?><projet-tableau format="1"/>', "encodage"),  # P3 : ValueError
    (b'<projet-tableau format="1" a:b="1"/>', "illisible"),  # P4 : préfixe non déclaré (ParseError)
    (b'<a:projet-tableau format="1"/>', "illisible"),
])
def test_lire_xml_refus_propres(donnees, motif):
    from tableau.exports.xml_projet import lire_xml

    with pytest.raises(ErreurDepot, match=motif):
        lire_xml(donnees)


def test_lire_xml_texte_avec_declaration_d_encodage():
    """Un texte déjà décodé qui garde la déclaration de son fichier (`latin-1`) est lu tel quel (P11)."""
    from tableau.exports.xml_projet import lire_xml

    for encodage in ("latin-1", "utf-16", "x"):
        r = lire_xml(f'<?xml version="1.0" encoding="{encodage}"?><projet-tableau format="1"><projet titre="é€"/></projet-tableau>')
        assert r.find("projet").get("titre") == "é€"
    assert lire_xml("﻿<?xml version='1.0' encoding='latin-1'?><projet-tableau format='1'/>") is not None
    # Les octets, eux, sont décodés selon leur déclaration.
    r = lire_xml('<?xml version="1.0" encoding="latin-1"?><projet-tableau format="1"><projet titre="é"/></projet-tableau>'
                 .encode("latin-1"))
    assert r.find("projet").get("titre") == "é"
