"""Schémas de vérification réglables (Prüflaufschemata) et dictionnaire de traduction (Übersetzung)
d'EPLAN : catalogue des règles, schéma du standard et du projet, gravité abaissée ou éteinte,
traduction d'un projet, export et import csv du dictionnaire (SQLite et PostgreSQL)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

from tableau.bibliotheque.controle import verifier_bibliotheque
from tableau.bibliotheque.lecture import lire_bibliotheque
from tableau.bibliotheque.schema import Bibliotheque, EntreeDictionnaire
from tableau.constats import Gravite
from tableau.db.controles import controler_projet, controles_du_projet
from tableau.db.depot import ErreurDepot
from tableau.db.depot_bibliotheque import dictionnaire_du_profil, entrees_dictionnaire
from tableau.db.depot_projets import ajouter_appareil, creer_projet, repere_structure
from tableau.db.traduction import (
    controler_traductions,
    langues_du_projet,
    lignes_a_traduire,
    textes_du_projet,
    traduire_projet,
)
from tableau.profil import lire_profil
from tableau.regles import CATALOGUE, NON_REGLABLES
from tableau.standard.moteur import MoteurStandard, verifier_profil
from tableau.standard.schema import ReglageControle, SchemaControle
from tableau.traduction import Dictionnaire, Entree, ErreurDictionnaire, exporter_csv, importer_csv, normaliser

from .conftest import PROFIL_DEMO
from .test_projets import charger_demo

S01 = "=A1+S01"


# --- catalogue des règles ---------------------------------------------------------------


def test_le_catalogue_couvre_toutes_les_regles_emises():
    """Toute règle émise par le noyau est au catalogue : sinon un schéma ne pourrait pas s'y référer."""
    racine = Path(__file__).resolve().parent.parent / "src" / "tableau"
    emises = set()
    for fichier in racine.rglob("*.py"):
        for m in re.finditer(r'\b(?:erreur|avertissement|info)\(\s*"([a-z0-9_.]+)"', fichier.read_text(encoding="utf-8")):
            emises.add(m.group(1))
    assert emises and emises <= set(CATALOGUE), sorted(emises - set(CATALOGUE))
    assert all(r.libelle.get("fr") and r.libelle.get("de") for r in CATALOGUE.values())


def test_profil_demo_schemas_de_controle(profil_demo, moteur):
    s = profil_demo.profil.standard
    assert {x.code for x in s.controles} == {"complet", "etude", "livraison"}
    assert s.controle_defaut == "complet"
    assert moteur.controles().code == "complet"
    assert moteur.controles("etude").gravite("schema.non_raccorde", Gravite.AVERTISSEMENT) is None
    assert moteur.controles("livraison").gravite("schema.non_raccorde", Gravite.AVERTISSEMENT) is Gravite.ERREUR
    with pytest.raises(ValueError, match="schéma de contrôle inconnu"):
        moteur.controles("absent")
    controles, constats = moteur.controles_tolerant("absent")
    assert controles.code == "complet" and [c.regle for c in constats] == ["controles.schema"]


def test_schema_de_controle_fautif_est_signale(profil_demo):
    p = profil_demo.profil
    mauvais = p.standard.model_copy(update={
        "controle_defaut": "inconnu",
        "controles": [SchemaControle(code="x", regles=[
            ReglageControle(code="pas.une.regle"),
            ReglageControle(code="reperage.doublon"),
            ReglageControle(code="reperage.doublon", actif=False),
            ReglageControle(code="standard.chargement", actif=False),
        ])],
    })
    constats = verifier_profil(p.model_copy(update={"standard": mauvais}))
    regles = [c.regle for c in constats]
    assert regles.count("controles.regle") == 3 and "controles.schema" in regles
    # Une règle non réglable passe toujours : le schéma fautif ne peut pas se taire lui-même.
    assert all(r in CATALOGUE for r in NON_REGLABLES)


# --- schéma appliqué au projet ------------------------------------------------------------


@pytest.fixture
def projet_demo(session):
    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Projet de contrôle")
    repere_structure(session, p, "=", "A1", {"fr": "Armoire principale"})
    repere_structure(session, p, "+", "S01", {"fr": "Commande"})
    ajouter_appareil(session, p, "-K1", S01, libelle="Relais de commande")
    ajouter_appareil(session, p, "-K2", S01, libelle="Texte sans traduction")
    session.flush()
    return p


def test_le_projet_suit_le_schema_du_standard_puis_le_sien(session, projet_demo):
    assert projet_demo.schema_controle is None
    assert controles_du_projet(projet_demo)[0].code == "complet"
    complet = controler_projet(session, projet_demo)
    assert any(c.regle == "appareil.article" for c in complet)
    assert any(c.regle == "traduction.manquante" for c in complet)

    projet_demo.schema_controle = "etude"
    session.flush()
    etude = controler_projet(session, projet_demo)
    assert controles_du_projet(projet_demo)[0].code == "etude"
    assert not any(c.regle in ("appareil.article", "traduction.manquante") for c in etude)
    # `--schema` essaie un autre schéma sans toucher au projet.
    assert any(c.regle == "appareil.article" for c in controler_projet(session, projet_demo, "complet"))
    assert projet_demo.schema_controle == "etude"


def test_schema_inconnu_du_projet(session, projet_demo):
    projet_demo.schema_controle = "fantome"
    session.flush()
    constats = controler_projet(session, projet_demo)
    assert [c.regle for c in constats if c.regle == "controles.schema"] == ["controles.schema"]


def test_gravite_abaissee_ne_bloque_plus(session, copie_demo):
    """Un repère hors syntaxe est refusé à la saisie ; abaissé par le schéma, il passe (avec un constat)."""
    fichier = copie_demo / "standard" / "controles.yaml"
    standard = yaml.safe_load(fichier.read_text(encoding="utf-8"))
    standard["controles"].append({
        "code": "reprise",
        "libelle": {"fr": "Reprise d'un schéma existant", "de": "Übernahme"},
        "regles": [{"code": "reperage.syntaxe", "gravite": "avertissement"}],
    })
    fichier.write_text(yaml.safe_dump(standard, allow_unicode=True), encoding="utf-8")

    charger_demo(session, copie_demo)
    p = creer_projet(session, "demo", "P9", "Reprise")
    with pytest.raises(ErreurDepot, match="refusé"):
        ajouter_appareil(session, p, "ZZ99", S01)

    p.schema_controle = "reprise"
    session.flush()
    ap = ajouter_appareil(session, p, "ZZ99", S01)
    assert ap.identifiant == "ZZ99"
    constats = controler_projet(session, p)
    assert any(c.regle == "reperage.syntaxe" and c.gravite is Gravite.AVERTISSEMENT for c in constats)


def test_figer_une_revision_suit_le_schema(session, projet_demo):
    """Une erreur abaissée par le schéma ne refuse plus la validation d'une révision."""
    from tableau.db.depot_projets import figer_revision, nouvelle_revision

    ajouter_appareil(session, projet_demo, "-K1", S01)  # repère en double : erreur
    session.flush()
    assert any(c.regle == "reperage.doublon" and c.gravite is Gravite.ERREUR
               for c in controler_projet(session, projet_demo))
    r = nouvelle_revision(session, projet_demo, "essai", "validation")
    with pytest.raises(ErreurDepot, match="validation refusée"):
        figer_revision(session, r)

    projet_demo.schema_controle = "indulgent"
    session.flush()
    # Schéma absent du standard : le constat le dit, et le défaut s'applique (la validation reste refusée).
    with pytest.raises(ErreurDepot, match="validation refusée"):
        figer_revision(session, r)


def test_cli_controler_et_schema_controle(session, projet_demo, capsys):
    from tableau.cli import main

    session.commit()
    url = session.get_bind().url.render_as_string(hide_password=False)
    assert main(["--db", url, "--acteur", "t", "projet", "schema-controle", "demo", "P1", "etude"]) == 0
    assert main(["--db", url, "projet", "controler", "demo", "P1"]) in (0, 1)
    sortie = capsys.readouterr().out
    assert "schéma de contrôle : etude" in sortie
    assert main(["regles", "lister", "--domaine", "cable"]) == 0
    assert "cable.pe" in capsys.readouterr().out
    assert main(["regles", "schema", str(PROFIL_DEMO), "--schema", "livraison"]) == 0
    assert "schema.non_raccorde" in capsys.readouterr().out


# --- dictionnaire de traduction ------------------------------------------------------------


def test_normalisation_de_la_cle():
    assert normaliser("  Moteur   de Pompe ") == normaliser("moteur de pompe") == "moteur de pompe"
    d = Dictionnaire.depuis([Entree("fr", "Moteur de pompe", {"de": "Pumpenmotor"})])
    assert d.chercher("MOTEUR  DE POMPE", "fr").textes == {"de": "Pumpenmotor"}
    assert d.chercher("Moteur de pompe", "de") is None
    assert d.traduire({"fr": "Moteur de pompe"}, "fr", ["de", "en"]) == {"de": "Pumpenmotor"}
    # Une langue déjà remplie n'est jamais écrasée.
    assert d.traduire({"fr": "Moteur de pompe", "de": "Mein Motor"}, "fr", ["de"]) == {}


def test_dictionnaire_du_profil_demo(session):
    profil = charger_demo(session)
    entrees = entrees_dictionnaire(session, profil)
    assert len(entrees) >= 10
    d = dictionnaire_du_profil(session, profil)
    assert d.chercher("Relais de commande", "fr").textes["de"] == "Steuerrelais"
    assert sorted(d.langues()) == ["de", "en", "fr"]


def test_controles_du_dictionnaire(profil_demo):
    langues = profil_demo.profil.organisation.langues
    b = Bibliotheque(traductions=[
        EntreeDictionnaire(langue="fr", source="Moteur", textes={"de": "Motor"}),
        EntreeDictionnaire(langue="fr", source="  moteur ", textes={"de": "Motor"}),
        EntreeDictionnaire(langue="fr", source="Pompe", textes={}),
        EntreeDictionnaire(langue="it", source="Pompa", textes={"de": "Pumpe"}),
    ])
    regles = [c.regle for c in verifier_bibliotheque(b, None, langues)]
    assert regles.count("dictionnaire.doublon") == 1
    assert regles.count("dictionnaire.vide") == 1
    assert regles.count("dictionnaire.langue") == 1


def test_traduire_un_projet(session, projet_demo):
    assert langues_du_projet(projet_demo) == ["fr", "de", "en"]
    textes = {t.objet: t.textes for t in textes_du_projet(session, projet_demo)}
    assert textes["=A1+S01-K1"] == {"fr": "Relais de commande"}

    d = dictionnaire_du_profil(session, projet_demo.profil)
    apercu = traduire_projet(session, projet_demo, d, simuler=True)
    assert apercu.simule and apercu.traduits
    appareil = next(a for a in projet_demo.appareils if a.identifiant == "-K1")
    assert appareil.libelle == {"fr": "Relais de commande"}  # simulation : rien d'écrit

    r = traduire_projet(session, projet_demo, d)
    assert appareil.libelle == {"fr": "Relais de commande", "de": "Steuerrelais", "en": "Control relay"}
    assert ("fr", "Texte sans traduction") in r.absents
    assert "traduit" in r.resume()
    # Deuxième passage : plus rien à traduire, et les textes déjà présents sont comptés.
    encore = traduire_projet(session, projet_demo, d)
    assert not any(o == "=A1+S01-K1" for o, _, _ in encore.traduits) and encore.deja_presents

    manquants = [c.regle for c in controler_traductions(session, projet_demo)]
    assert manquants == ["traduction.manquante", "traduction.manquante"]


def test_export_et_import_csv(session, projet_demo, tmp_path, copie_demo):
    d = dictionnaire_du_profil(session, projet_demo.profil)
    lignes = lignes_a_traduire(session, projet_demo, d, manquants_seulement=True)
    sources = {texte for _, texte, _ in lignes}
    assert "Texte sans traduction" in sources and "Relais de commande" not in sources  # déjà au dictionnaire

    csv = exporter_csv(lignes, ["de", "en"])
    assert csv.splitlines()[0] == "langue;texte;de;en"
    complete = csv.replace("fr;Texte sans traduction;;", "fr;Texte sans traduction;Text ohne Übersetzung;Untranslated")
    entrees = importer_csv(complete)
    assert any(e.source == "Texte sans traduction" and e.textes["de"] == "Text ohne Übersetzung" for e in entrees)
    with pytest.raises(ErreurDictionnaire, match="en-tête"):
        importer_csv("a;b\n1;2\n")

    # La commande `dictionnaire importer` verse le csv complété dans le profil sur disque.
    from tableau.cli import main

    fichier = tmp_path / "textes.csv"
    fichier.write_text(complete, encoding="utf-8")
    assert main(["dictionnaire", "importer", str(copie_demo), str(fichier)]) == 0
    cible = copie_demo / "bibliotheque" / "dictionnaire.yaml"
    contenu = yaml.safe_load(cible.read_text(encoding="utf-8"))["traductions"]
    assert any(e["source"] == "Texte sans traduction" for e in contenu)
    # Le profil complété reste valide et se recharge.
    lu = lire_profil(copie_demo)
    biblio = lire_bibliotheque(copie_demo)
    constats = verifier_bibliotheque(biblio.bibliotheque, MoteurStandard.depuis_profil(lu.profil),
                                     lu.profil.organisation.langues)
    assert not any(c.gravite is Gravite.ERREUR for c in constats)


def test_api_controles_et_traduction(session, projet_demo):
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient

    from tableau.api import creer_app

    session.commit()
    url = session.get_bind().url.render_as_string(hide_password=False)
    client = TestClient(creer_app(url, acteur="test", ecriture=True))
    assert any(r["code"] == "cable.pe" for r in client.get("/regles").json())
    schemas = client.get("/profils/demo/controles").json()
    assert schemas["defaut"] == "complet" and {s["code"] for s in schemas["schemas"]} == {"complet", "etude", "livraison"}
    assert any(e["source"] == "Relais de commande" for e in client.get("/profils/demo/dictionnaire").json())

    ident = str(projet_demo.id)
    assert client.get("/projets/{}/schema".format(ident)).json()["controles"]["actif"] == "complet"
    r = client.post(f"/projets/{ident}/schema-controle", json={"schema": "etude"}).json()
    assert r["actif"] == "etude" and r["choisi"] == "etude"
    assert client.post(f"/projets/{ident}/schema-controle", json={"schema": "absent"}).status_code == 422
    avec = client.get("/profils/demo/projets/P1/controles").json()
    assert not any(c["regle"] == "appareil.article" for c in avec)
    assert any(c["regle"] == "appareil.article"
               for c in client.get("/profils/demo/projets/P1/controles?schema=complet").json())

    t = client.post(f"/projets/{ident}/traduire", json={}).json()
    assert t["traduits"] and t["absents"]
    csv = client.get("/profils/demo/projets/P1/textes.csv")
    assert csv.headers["content-type"].startswith("text/csv") and "langue;texte" in csv.text


def test_api_textes_csv_code_de_projet_hors_latin1(session, projet_demo):
    """Revue du 21/11, basses : `filename="textes-{code}.csv"` non encodé donnait une erreur 500 pour un code de
    projet hors Latin-1. Le nom part en `filename*` (RFC 5987), avec un repli ASCII."""
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient

    from tableau.api import creer_app

    creer_projet(session, "demo", "P€1", "Projet euro")
    session.commit()
    url = session.get_bind().url.render_as_string(hide_password=False)
    r = TestClient(creer_app(url, acteur="test"), raise_server_exceptions=False).get("/profils/demo/projets/P€1/textes.csv")
    assert r.status_code == 200
    assert r.headers["content-disposition"] == ("attachment; filename=\"textes-P1.csv\"; "
                                                "filename*=UTF-8''textes-P%E2%82%AC1.csv")


def test_piece_jointe_ne_casse_pas_l_entete():
    from tableau.api_connexion import piece_jointe

    assert piece_jointe("Schéma =A1.dxf") == "attachment; filename=\"Schema _A1.dxf\"; filename*=UTF-8''Sch%C3%A9ma%20%3DA1.dxf"
    entete = piece_jointe('a"; filename=pirate.exe\r\nX: y', "inline")
    assert entete.startswith('inline; filename="a__ filename_pirate.exe__X_ y"; filename*=UTF-8\'\'')
    assert "\r" not in entete and "\n" not in entete and entete.count('"') == 2
    assert piece_jointe("€€") == "attachment; filename=\"fichier\"; filename*=UTF-8''%E2%82%AC%E2%82%AC"
