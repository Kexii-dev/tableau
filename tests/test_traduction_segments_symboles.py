"""Traduction et symboles, comme EPLAN : traduction par segments (entrée entière, phrase, mot), textes exclus de la
traduction (`{{…}}`) et mots à ne pas traduire, refus du dépôt et import de catalogues en FR/DE/EN, point de
transformation propre à une variante de symbole, variante « image des contacts »."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from tableau.api import creer_app
from tableau.bibliotheque.catalogues import ErreurCatalogue, verifier_xml
from tableau.bibliotheque.schema import Bibliotheque, EntreeDictionnaire
from tableau.bibliotheque.schema import Symbole as SymboleLu
from tableau.cli import main
from tableau.constats import Texte, texte_erreur
from tableau.db.base import creer_moteur, fabrique_sessions, ouvrir_session
from tableau.db.bibliotheque import Symbole
from tableau.db.depot import ErreurDepot
from tableau.db.depot_projets import creer_projet
from tableau.db.depot_schemas import ajouter_objet, calculer_schema, creer_page, placer, position_port, tourner
from tableau.db.nomenclature import texte_langue
from tableau.db.traduction import controler_traductions, lignes_a_traduire, traduire_projet
from tableau.schemas.rendu import rendre_page
from tableau.standard.schema import RegleTraduction
from tableau.bibliotheque.controle import _verifier_dictionnaire
from tableau.traduction import Dictionnaire, Entree, affichable, non_traduisible

from .test_projets import charger_demo
from .test_schemas import DOC, S01, _fonction, _schema, projet_demo

D = Dictionnaire.depuis([
    Entree("fr", "Moteur", {"de": "Motor", "en": "Motor"}),
    Entree("fr", "de", {"de": "der", "en": "of the"}),
    Entree("fr", "pompe", {"de": "Pumpe", "en": "pump"}),
    Entree("fr", "Moteur de pompe", {"de": "Pumpenmotor", "en": "Pump motor"}),
    Entree("fr", "Arrêt d'urgence", {"de": "Not-Halt", "en": "Emergency stop"}),
    Entree("fr", "Circ.", {"de": "Stromkr.", "en": "Circ."}),
    Entree("fr", "PLC", {}, ne_pas_traduire=True),
    Entree("fr", "V", {}, ne_pas_traduire=True),
])


# --- noyau : segments -------------------------------------------------------------------------------


def test_segment_entree_entiere():
    assert D.traduire_texte("Moteur  de POMPE", "fr", "de").texte == "Pumpenmotor"
    r = D.traduire_texte("Moteur de pompe neuve", "fr", "de")
    assert r.texte is None and r.manquants == ("Moteur de pompe neuve",)
    # Le point d'une abréviation ne coupe pas l'entrée ; le signe de fin est cherché sans, puis remis.
    assert D.traduire_texte("Circ.", "fr", "de").texte == "Stromkr."
    assert D.traduire_texte("Arrêt d'urgence!", "fr", "de").texte == "Not-Halt!"


def test_segment_phrase():
    r = D.traduire_texte("Moteur de pompe. Arrêt d'urgence.", "fr", "en", "phrase")
    assert r.texte == "Pump motor. Emergency stop."
    r = D.traduire_texte("Moteur de pompe. Pompe de moteur.", "fr", "en", "phrase")
    assert r.texte is None and r.manquants == ("Pompe de moteur.",)  # pas de repli sur les mots


def test_segment_mot():
    # La phrase connue d'abord, sinon mot par mot ; nombres et mots à ne pas traduire restent.
    assert D.traduire_texte("Moteur de pompe", "fr", "de", "mot").texte == "Pumpenmotor"
    assert D.traduire_texte("Pompe de moteur", "fr", "de", "mot").texte == "Pumpe der Motor"
    assert D.traduire_texte("Moteur PLC 24 V", "fr", "de", "mot").texte == "Motor PLC 24 V"
    r = D.traduire_texte("Moteur de ventilateur", "fr", "de", "mot")
    assert r.texte is None and r.manquants == ("ventilateur",)  # un mot manque : rien de traduit
    # Séparateurs supplémentaires : « Moteur-pompe » coupé au trait d'union.
    assert D.traduire_texte("Moteur-pompe", "fr", "de", "mot").texte is None
    assert D.traduire_texte("Moteur-pompe", "fr", "de", "mot", "-").texte == "Motor-Pumpe"


def test_textes_exclus_et_mots_a_ne_pas_traduire():
    assert D.traduire_texte("{{+A1}} Moteur", "fr", "de").texte == "+A1 Motor"
    assert D.traduire_texte("Moteur {{-M1}}", "fr", "de", "mot").texte == "Motor -M1"
    assert non_traduisible("{{SIMATIC S7-1500}}") and not non_traduisible("{{+A1}} Moteur")
    assert affichable("{{+A1}} Moteur") == "+A1 Moteur" and affichable(None) is None
    assert texte_langue({"fr": "{{+A1}} Moteur"}, "fr") == "+A1 Moteur"
    # Un texte non traduisible n'est jamais complété ; les mots à ne pas traduire ne sont pas des manquants.
    assert D.completer({"fr": "{{S7-1500}}"}, "fr", ["de"]) == ({}, [])
    assert D.segments("Moteur PLC 24 V-pompe. Bonjour", "fr", "mot", "-") == ["Moteur", "pompe", "Bonjour"]
    assert D.segments("{{+A1}} Moteur de pompe", "fr") == ["Moteur de pompe"]
    assert D.segments("Moteur. Pompe", "fr", "phrase") == ["Moteur.", "Pompe"]


def test_reglage_du_standard():
    assert RegleTraduction().segment == "entree"
    assert RegleTraduction(segment="mot", separateurs="-/").separateurs == "-/"
    with pytest.raises(ValueError):
        RegleTraduction(segment="phrase", separateurs="-")
    with pytest.raises(ValueError):
        RegleTraduction(segment="mot", separateurs="a")


def test_dictionnaire_mot_a_ne_pas_traduire():
    e = EntreeDictionnaire(langue="fr", source="PLC", ne_pas_traduire=True)
    assert e.model_dump() == {"langue": "fr", "source": "PLC", "textes": {}, "ne_pas_traduire": True}
    assert "ne_pas_traduire" not in EntreeDictionnaire(langue="fr", source="x", textes={"de": "y"}).model_dump()
    b = Bibliotheque(traductions=[e, EntreeDictionnaire(langue="fr", source="S7", textes={"de": "S7"}, ne_pas_traduire=True)])
    regles = [(c.regle, c.objet) for c in _verifier_dictionnaire(b, ["fr", "de"])]
    assert regles == [("dictionnaire.vide", "fr:S7")]  # « PLC » sans traduction n'est pas une entrée vide


# --- projet --------------------------------------------------------------------------------------------


@pytest.fixture
def textes(session):
    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Projet multilingue")
    page = creer_page(session, p, "1", "Moteur", S01)
    objets = {t: ajouter_objet(session, page, "texte", 50, 10 * i, t) for i, t in enumerate(
        ["Moteur de pompe", "Pompe de moteur", "{{+A1}} Moteur", "{{SIMATIC S7-1500}}", "Moteur de ventilateur"], 1)}
    session.flush()
    return p, page, objets


def test_traduire_le_projet_par_segments(session, textes):
    p, _page, o = textes
    r = traduire_projet(session, p, D, ["de"], simuler=True)
    assert r.segment == "entree"  # réglage du standard
    assert ("fr", "Pompe de moteur") in r.absents and ("fr", "{{SIMATIC S7-1500}}") not in r.absents
    r = traduire_projet(session, p, D, ["de"], segment="mot")
    assert r.segment == "mot" and r.absents == [("fr", "ventilateur")]
    assert o["Pompe de moteur"].textes["de"] == "Pumpe der Motor"
    assert o["{{+A1}} Moteur"].textes["de"] == "+A1 Motor"
    assert o["{{SIMATIC S7-1500}}"].textes is None  # non traduisible : ni traduit, ni signalé
    assert o["Moteur de ventilateur"].textes is None
    assert all("SIMATIC" not in c.message for c in controler_traductions(session, p))


def test_exporter_les_segments_manquants(session, textes):
    p, _page, _o = textes
    entiers = [s for _, s, _ in lignes_a_traduire(session, p, D, ["fr", "de"])]
    assert "Moteur de ventilateur" in entiers and "{{SIMATIC S7-1500}}" not in entiers
    mots = [s for _, s, _ in lignes_a_traduire(session, p, D, ["fr", "de"], segment="mot")]
    assert mots == ["ventilateur"]
    tous = {s: c for _, s, c in lignes_a_traduire(session, p, D, ["fr", "de"], manquants_seulement=False, segment="mot")}
    assert tous["Moteur de pompe"] == {"de": "Pumpenmotor", "en": "Pump motor"}


def test_rendu_sans_accolades(session, textes):
    p, page, o = textes
    svg = rendre_page(page, calculer_schema(session, p), editeur=True)
    assert ">+A1 Moteur<" in svg and 'data-source="{{+A1}} Moteur"' in svg and "{{" not in svg.replace('data-source="{{', "")


# --- refus et import de catalogues dans la langue de l'interface ---------------------------------------


def test_refus_du_depot_traduits(session):
    projet = projet_demo(session)
    page = creer_page(session, projet, "21", "Alimentation", DOC)
    with pytest.raises(ErreurDepot) as exc:
        placer(session, page, _fonction(projet, "-K1", "contact"), 120, 60, rotation=45)
    assert isinstance(exc.value.args[0], Texte)
    fr, de, en = (texte_erreur(exc.value, langue) for langue in ("fr", "de", "en"))
    assert "rotation" in fr and fr == str(exc.value) and de != fr and en != fr and "ß" not in de
    with pytest.raises(ErreurDepot) as exc:
        placer(session, page, _fonction(projet, "-K1", "contact"), 120, 60, rotation=90, variante="B")
    assert "B" in str(exc.value) and texte_erreur(exc.value, "de") != str(exc.value)


def test_import_de_catalogue_traduit():
    with pytest.raises(ErreurCatalogue) as exc:
        verifier_xml(b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "b">]><x/>', "catalogue.xml")
    assert "DOCTYPE" in str(exc.value)
    assert texte_erreur(exc.value, "de") != str(exc.value) and "DOCTYPE" in texte_erreur(exc.value, "en")


def test_api_refus_en_allemand(fabrique, url_base):
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        projet = projet_demo(s)
        page = creer_page(s, projet, "21", "Alimentation", DOC)
        s.commit()
        page_id, fonction = str(page.id), str(_fonction(projet, "-K1", "contact").id)
    c = TestClient(creer_app(url, acteur="api", ecriture=True))
    corps = {"fonction": fonction, "x": 120, "y": 60, "rotation": 45}
    fr = c.post(f"/pages/{page_id}/placements", json=corps)
    de = c.post(f"/pages/{page_id}/placements", json=corps, headers={"Accept-Language": "de-CH"})
    assert fr.status_code == de.status_code == 422 and fr.json()["detail"] != de.json()["detail"]
    r = c.post(f"/projets/{_projet_id(url)}/traduire", json={"segment": "syllabe"}, headers={"Accept-Language": "en"})
    assert r.status_code == 422 and r.json()["detail"].startswith("unknown segment 'syllabe'")


def _projet_id(url):
    from tableau.db.projets import Projet

    with ouvrir_session(fabrique_sessions(creer_moteur(url)), "lecture") as s:
        return str(s.query(Projet).one().id)


# --- symboles : point de transformation et image des contacts -----------------------------------------


def test_point_de_transformation_propre_a_une_variante(session):
    projet = projet_demo(session)
    page = creer_page(session, projet, "21", "Alimentation", DOC)
    c = placer(session, page, _fonction(projet, "-K1", "contact"), 100, 60)
    sy: Symbole = c.symbole
    port = position_port(c, "14")
    tourner(session, c, variante="E")  # sans point déclaré : le point d'insertion reste en place
    assert (c.x, c.y) == (100, 60)
    tourner(session, c, variante="A")
    # Point de transformation de A au port 14, de E à son image : le port 14 reste en place, comme EPLAN.
    x14, y14 = port[0] - 100, port[1] - 60
    sy.transformations = {"A": [x14, y14], "E": [-x14, y14]}
    tourner(session, c, variante="E")
    assert position_port(c, "14") == port and (c.x, c.y) == (100 + 2 * x14, 60)
    tourner(session, c, variante="A")
    assert (c.x, c.y) == (100, 60)


def test_symbole_lu_transformations_et_image_des_contacts():
    base = dict(code="k", definition="contact", geometrie='<svg viewBox="0 0 10 10"></svg>')
    lu = SymboleLu(**base, variantes=["A", "C"], transformations={"C": (2.5, 0)}, image_contacts='<svg viewBox="0 0 4 4"/>')
    assert lu.model_dump()["transformations"] == {"C": (2.5, 0)}
    assert "transformations" not in SymboleLu(**base).model_dump() and "image_contacts" not in SymboleLu(**base).model_dump()
    with pytest.raises(ValueError, match="non admise"):
        SymboleLu(**base, variantes=["A", "C"], transformations={"B": (0, 0)})


def test_image_des_contacts_dessine_la_variante_du_symbole(session):
    projet = projet_demo(session)
    s = _schema(session, projet)
    s["contact"].symbole.image_contacts = '<svg viewBox="0 0 5 10"><line x1="0" y1="0" x2="5" y2="10"/></svg>'
    sc = calculer_schema(session, projet)
    [e] = sc.miroirs[s["k1"].id]
    assert e.image and e.marquages == ["11", "12", "14"]
    svg = rendre_page(s["p21"], sc)
    assert 'class="image-contacts"' in svg and "scale(0.24)" in svg


def test_cli_segment_et_symbole(tmp_path, capsys):
    db = ["--db", f"sqlite:///{tmp_path / 'cli.db'}", "--acteur", "DR"]
    from .conftest import PROFIL_DEMO

    assert main([*db, "db", "migrer"]) == 0
    assert main([*db, "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert main([*db, "projet", "creer", "demo", "P1", "Projet un"]) == 0
    assert main([*db, "structure", "ajouter", "demo", "P1", "=A1+S01"]) == 0
    assert main([*db, "page", "ajouter", "demo", "P1", "1", "--structure", "=A1+S01"]) == 0
    assert main([*db, "page", "dessin", "demo", "P1", "=A1+S01/1", "texte", "50", "40", "--texte",
                 "Arrêt d'urgence. Moteur inconnu"]) == 0
    capsys.readouterr()
    assert main([*db, "dictionnaire", "exporter", "demo", "P1", "--segment", "phrase"]) == 0
    sortie = capsys.readouterr().out
    assert "Moteur inconnu" in sortie and "Arrêt d'urgence." not in sortie
    assert main([*db, "projet", "traduire", "demo", "P1", "--segment", "phrase", "--simuler"]) == 0
    assert "segment : phrase" in capsys.readouterr().out
    assert main([*db, "symbole", "variantes", "demo", "bobine"]) == 0
