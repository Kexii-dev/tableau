"""Traduction des textes libres du dessin, comme EPLAN : texte, note et nom de cadre multilingues, traduits
par le dictionnaire du profil comme les autres textes du projet (rien d'écrasé), export et import csv, rendu
dans la langue du projet, instantané, macros, échange XML, ligne de commande et API."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from tableau.api import creer_app
from tableau.cli import main
from tableau.db.base import creer_moteur, fabrique_sessions, ouvrir_session
from tableau.db.depot import ErreurDepot, profil_par_code
from tableau.db.depot_bibliotheque import dictionnaire_du_profil
from tableau.db.depot_projets import creer_projet, figer_revision, nouvelle_revision, projet_par_code, repere_structure
from tableau.db.depot_schemas import ajouter_objet, calculer_schema, creer_page, modifier_texte
from tableau.db.nuages import nuages_du_projet
from tableau.db.traduction import controler_traductions, lignes_a_traduire, textes_du_projet, traduire_projet
from tableau.schemas.rendu import rendre_page
from tableau.traduction import Dictionnaire, Entree, ErreurDictionnaire, exporter_csv, importer_csv

from .conftest import PROFIL_DEMO
from .test_projets import charger_demo

S01 = "=A1+S01"


@pytest.fixture
def scene(session):
    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Projet multilingue")
    repere_structure(session, p, "=", "A1", {"fr": "Armoire principale"})
    repere_structure(session, p, "+", "S01", {"fr": "Commande"})
    page = creer_page(session, p, "1", "Commande", S01)
    urgence = ajouter_objet(session, page, "texte", 50, 40, "Arrêt d'urgence")
    libre = ajouter_objet(session, page, "note", 50, 60, "Texte libre inconnu")
    cadre = ajouter_objet(session, page, "cadre", 100, 100, "Commande", largeur=40, hauteur=20)
    ajouter_objet(session, page, "ligne", 10, 10, x2=30, y2=10)  # sans texte : pas un texte à traduire
    session.flush()
    return p, page, urgence, libre, cadre


def test_les_textes_libres_sont_des_textes_du_projet(scene, session):
    p, page, urgence, _libre, cadre = scene
    textes = {t.objet: t for t in textes_du_projet(session, p) if t.collection == "texte"}
    assert sorted(textes) == ["=A1+S01/1 cadre@100,100", "=A1+S01/1 note@50,60", "=A1+S01/1 texte@50,40"]
    assert textes["=A1+S01/1 texte@50,40"].textes == {"fr": "Arrêt d'urgence"}
    assert textes["=A1+S01/1 cadre@100,100"].porteur is cadre


def test_traduire_les_textes_libres(scene, session):
    p, page, urgence, libre, cadre = scene
    d = dictionnaire_du_profil(session, p.profil)
    apercu = traduire_projet(session, p, d, simuler=True)
    assert ("=A1+S01/1 texte@50,40", "de", "Not-Halt") in apercu.traduits and urgence.textes is None
    r = traduire_projet(session, p, d)
    assert urgence.textes == {"fr": "Arrêt d'urgence", "de": "Not-Halt", "en": "Emergency stop"}
    assert cadre.textes == {"fr": "Commande", "de": "Steuerteil", "en": "Control"}
    assert urgence.contenu == "Arrêt d'urgence"                  # le texte saisi reste
    assert ("fr", "Texte libre inconnu") in r.absents and libre.textes is None
    manquants = " ".join(c.message for c in controler_traductions(session, p))
    assert "note@50,60" in manquants


def test_rien_n_est_ecrase(scene, session):
    p, _page, urgence, _libre, _cadre = scene
    modifier_texte(session, urgence, textes={"de": "Nothalt (à la main)"})
    traduire_projet(session, p, dictionnaire_du_profil(session, p.profil))
    assert urgence.textes == {"de": "Nothalt (à la main)", "en": "Emergency stop", "fr": "Arrêt d'urgence"}


def test_rendu_dans_la_langue_du_projet(scene, session):
    p, page, _urgence, _libre, _cadre = scene
    traduire_projet(session, p, dictionnaire_du_profil(session, p.profil))
    assert "Arrêt d" in rendre_page(page, calculer_schema(session, p))
    p.langue = "de"
    session.flush()
    svg = rendre_page(page, calculer_schema(session, p))
    assert "Not-Halt" in svg and "Steuerteil" in svg
    assert "Texte libre inconnu" in svg                           # pas traduit : le texte saisi


def test_saisie_et_modification_multilingues(scene, session):
    p, page, urgence, _libre, _cadre = scene
    o = ajouter_objet(session, page, "texte", 80, 80, textes={"fr": "Sectionneur", "de": "Trennschalter"})
    assert o.contenu == "Sectionneur" and o.textes == {"fr": "Sectionneur", "de": "Trennschalter"}
    with pytest.raises(ErreurDepot, match="ne porte pas de texte"):
        ajouter_objet(session, page, "rectangle", 80, 80, textes={"fr": "x"})
    modifier_texte(session, o, "Sectionneur général")             # la langue du projet suit le texte saisi
    assert o.textes == {"fr": "Sectionneur général", "de": "Trennschalter"}
    modifier_texte(session, o, textes={"de": None, "en": "Main switch"})
    assert o.textes == {"fr": "Sectionneur général", "en": "Main switch"}
    with pytest.raises(ErreurDepot, match="porte un texte"):
        modifier_texte(session, o, "  ")


def test_traduction_modifie_la_page(scene, session):
    """Une traduction est une modification de la page : nuage, puis nouvel indice de page au figeage."""
    p, page, _urgence, _libre, _cadre = scene
    figer_revision(session, nouvelle_revision(session, p, "première"))
    traduire_projet(session, p, dictionnaire_du_profil(session, p.profil))
    n = nuages_du_projet(session, p)
    assert n[page.id]["champs"] == ["nom", "objets_textes"]          # nom de la page traduit aussi
    r = nouvelle_revision(session, p, "traduction")
    figer_revision(session, r)
    assert [(e.nom, e.indice) for e in r.pages] == [("=A1+S01/1", "0.2")]


def test_export_et_import_csv(scene, session):
    p, _page, _urgence, libre, _cadre = scene
    d = dictionnaire_du_profil(session, p.profil)
    lignes = lignes_a_traduire(session, p, d)
    sources = {texte for _, texte, _ in lignes}
    assert "Texte libre inconnu" in sources and "Arrêt d'urgence" not in sources  # déjà au dictionnaire
    csv = exporter_csv(lignes, ["de", "en"])
    complete = csv.replace("fr;Texte libre inconnu;;", "fr;Texte libre inconnu;Freier Text;Free text")
    entrees = importer_csv(complete)
    dico = Dictionnaire.depuis([*d.entrees.values(), *entrees])
    traduire_projet(session, p, dico)
    assert libre.textes == {"fr": "Texte libre inconnu", "de": "Freier Text", "en": "Free text"}


def test_macro_garde_les_textes(scene, session):
    from tableau.db.depot_macros import _objet_macro, _poser_objet

    p, page, urgence, _libre, _cadre = scene
    traduire_projet(session, p, dictionnaire_du_profil(session, p.profil))
    om = _objet_macro(urgence, 0, 0)
    assert om.textes == {"fr": "Arrêt d'urgence", "de": "Not-Halt", "en": "Emergency stop"}
    page2 = creer_page(session, p, "2", "Copie", S01)
    o = _poser_objet(session, page2, om, 10, 10)
    assert o.textes == urgence.textes and (o.x, o.y) == (60, 50)


def test_echange_xml(scene, session):
    from tableau.db.depot_xml import importer_xml
    from tableau.exports.xml_projet import exporter_xml

    p, _page, _urgence, _libre, _cadre = scene
    traduire_projet(session, p, dictionnaire_du_profil(session, p.profil))
    xml = exporter_xml(session, p)
    assert b'<texte langue="de">Not-Halt</texte>' in xml
    importer_xml(session, xml, "P2")
    q = projet_par_code(session, profil_par_code(session, "demo"), "P2")
    assert exporter_xml(session, q) == xml.replace(b'code="P1"', b'code="P2"')


def test_dictionnaire_seul():
    d = Dictionnaire.depuis([Entree("fr", "Arrêt d'urgence", {"de": "Not-Halt"})])
    assert d.traduire({"fr": "arrêt  d'URGENCE"}, "fr", ["de"]) == {"de": "Not-Halt"}


@pytest.mark.parametrize("texte", ["'=x", "''-K1", "'+24V", "'@a", "=x", "'texte", "''", "l'arrêt"])
def test_csv_apostrophe_aller_retour(texte):
    """Un texte qui commence déjà par une apostrophe devant un signe de formule en reçoit une de plus à l'export
    (le tableur l'affiche tel quel) et revient à l'identique ; une apostrophe ordinaire n'est pas touchée."""
    csv = exporter_csv([("fr", texte, {"de": texte})], ["de"])
    cellule = csv.splitlines()[1].split(";")[1]
    assert cellule == (f"'{texte}" if texte.lstrip("'")[:1] in "=+-@" and texte.lstrip("'") else texte)
    (e,) = importer_csv(csv)
    assert (e.source, e.textes) == (texte, {"de": texte})


def test_csv_cellule_trop_longue_refusee():
    with pytest.raises(ErreurDictionnaire, match="ligne 2"):
        importer_csv("langue;texte;de\nfr;" + "x" * 140_000 + ";y")


# --- ligne de commande et API --------------------------------------------------------------------------


def test_cli(tmp_path, capsys):
    url = f"sqlite:///{tmp_path / 'trad.db'}"
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    assert main([*db, "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert main([*db, "projet", "creer", "demo", "P1", "Projet un"]) == 0
    assert main([*db, "structure", "ajouter", "demo", "P1", "=A1+S01"]) == 0
    assert main([*db, "page", "ajouter", "demo", "P1", "1", "--structure", "=A1+S01"]) == 0
    assert main([*db, "page", "dessin", "demo", "P1", "=A1+S01/1", "texte", "50", "40", "--texte", "Arrêt d'urgence"]) == 0
    assert main([*db, "page", "dessin", "demo", "P1", "=A1+S01/1", "texte", "50", "60", "--texte", "Pompe",
                 "--traduction", "de=Pumpe"]) == 0
    sortie = tmp_path / "textes.csv"
    capsys.readouterr()
    assert main([*db, "dictionnaire", "exporter", "demo", "P1", "--fichier", str(sortie)]) == 0
    assert "Pompe" in sortie.read_text(encoding="utf-8")
    assert main([*db, "projet", "traduire", "demo", "P1"]) == 0
    assert "texte(s) traduit(s)" in capsys.readouterr().out
    with ouvrir_session(fabrique_sessions(creer_moteur(url)), "lecture") as s:
        from tableau.db.depot_schemas import pages

        p = projet_par_code(s, profil_par_code(s, "demo"), "P1")
        objets = {o.contenu: o.textes for o in pages(s, p)[0].objets}
    assert objets["Arrêt d'urgence"]["de"] == "Not-Halt"
    assert objets["Pompe"] == {"fr": "Pompe", "de": "Pumpe"}


def test_api(fabrique, url_base):
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        charger_demo(s)
        p = creer_projet(s, "demo", "P1", "Projet un")
        page = creer_page(s, p, "1", "Commande", S01)
        s.commit()
        projet, page_id = str(p.id), str(page.id)
    c = TestClient(creer_app(url, acteur="api", ecriture=True))
    o = c.post(f"/pages/{page_id}/objets", json={"type": "texte", "x": 50, "y": 40, "contenu": "Arrêt d'urgence"}).json()
    r = c.post(f"/projets/{projet}/traduire", json={}).json()
    assert any(t["texte"] == "Not-Halt" for t in r["traduits"])
    assert c.patch(f"/objets/{o['id']}", json={"textes": {"de": "Nothalt"}}).status_code == 200
    with ouvrir_session(fabrique, "lecture") as s:
        import uuid

        from tableau.db.schemas import ObjetGraphique

        assert s.get(ObjetGraphique, uuid.UUID(o["id"])).textes["de"] == "Nothalt"
    o2 = c.post(f"/pages/{page_id}/objets", json={"type": "note", "x": 50, "y": 60,
                                                  "textes": {"fr": "Pompe", "de": "Pumpe"}}).json()
    assert "Pompe" in c.get(f"/pages/{page_id}.svg").text and o2["id"]



# --- options d'import du dictionnaire et test de saisie (lot V7-4) -------------------------------------------------


def test_options_d_import_du_dictionnaire():
    """Options d'import du dictionnaire d'EPLAN : ajouter ou non les mots-clés nouveaux ; traductions présentes
    complétées (défaut), écrasées (toutes les langues du mot-clé) ou gardées (seules les langues manquantes)."""
    from tableau.traduction import fusionner_import

    def base():
        return {("fr", "pompe"): {"langue": "fr", "source": "Pompe", "textes": {"de": "Pumpe", "it": "Pompa"}}}

    lues = [Entree("fr", "Pompe", {"de": "Förderpumpe", "en": "Pump"}), Entree("fr", "Moteur", {"de": "Motor"})]
    d = base()
    b = fusionner_import(d, lues)
    assert d[("fr", "pompe")]["textes"] == {"de": "Förderpumpe", "it": "Pompa", "en": "Pump"}
    assert (b.ajoutees, b.completees, b.ignorees) == (1, 1, 0) and ("fr", "moteur") in d
    d = base()
    fusionner_import(d, lues, mode="ecraser")
    assert d[("fr", "pompe")]["textes"] == {"de": "Förderpumpe", "en": "Pump"}
    d = base()
    b = fusionner_import(d, lues, nouvelles=False, mode="garder")
    assert d[("fr", "pompe")]["textes"] == {"de": "Pumpe", "it": "Pompa", "en": "Pump"}
    assert (b.ajoutees, b.completees, b.ignorees) == (0, 1, 1) and ("fr", "moteur") not in d
    with pytest.raises(ErreurDictionnaire):
        fusionner_import(base(), lues, mode="autre")


def test_test_de_saisie(scene, session):
    """Test de saisie d'EPLAN : un texte isolé traduit dans les langues du projet, sans rien écrire."""
    from tableau.db.traduction import tester_saisie

    p = scene[0]
    d = dictionnaire_du_profil(session, p.profil)
    r = {x["langue"]: x for x in tester_saisie(p, d, "arrêt d'urgence")}
    assert r["de"]["texte"] == "Not-Halt" and "fr" not in r
    absent = tester_saisie(p, d, "Mot sans traduction", langues=["de"])
    assert absent == [{"langue": "de", "texte": None, "manquants": ["Mot sans traduction"]}]
    with pytest.raises(ErreurDepot):
        tester_saisie(p, d, "  ")


def test_cli_test_de_saisie_et_import(tmp_path, capsys):
    url = f"sqlite:///{tmp_path / 'trad.db'}"
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    assert main([*db, "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert main([*db, "projet", "creer", "demo", "P1", "Projet un"]) == 0
    capsys.readouterr()
    assert main([*db, "dictionnaire", "tester", "demo", "P1", "Arrêt d'urgence", "--langue", "de"]) == 0
    assert "Not-Halt" in capsys.readouterr().out
    assert main([*db, "dictionnaire", "tester", "demo", "P1", "Inconnu", "--langue", "de"]) == 1
    assert "Inconnu" in capsys.readouterr().out
    cible = tmp_path / "dictionnaire.yaml"
    cible.write_text("traductions:\n- langue: fr\n  source: Pompe\n  textes:\n    de: Pumpe\n    it: Pompa\n", encoding="utf-8")
    csv = tmp_path / "t.csv"
    csv.write_text("langue;texte;de\nfr;Pompe;Förderpumpe\nfr;Moteur;Motor\n", encoding="utf-8")
    assert main(["dictionnaire", "importer", str(tmp_path), str(csv), "--sortie", str(cible),
                 "--existantes", "ecraser", "--sans-nouvelles"]) == 0
    assert "1" in capsys.readouterr().out
    import yaml

    (e,) = yaml.safe_load(cible.read_text(encoding="utf-8"))["traductions"]
    assert e["textes"] == {"de": "Förderpumpe"}


def test_api_test_de_saisie(fabrique, url_base):
    with ouvrir_session(fabrique, "test") as s:
        charger_demo(s)
        projet = str(creer_projet(s, "demo", "P1", "Projet un").id)
        s.commit()
    c = TestClient(creer_app(url_base, acteur="api"))
    r = c.get(f"/projets/{projet}/traduction-test", params={"texte": "Arrêt d'urgence"}).json()
    assert r["source"] == "fr" and {"langue": "de", "texte": "Not-Halt", "manquants": []} in r["resultats"]
    assert c.get(f"/projets/{projet}/traduction-test", params={"texte": " "}).status_code in (400, 409, 422)
