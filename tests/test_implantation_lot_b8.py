"""Implantation, lot B8 (grille d'écarts 16, seconde moitié des lignes B) : conception thermique (puissance dissipée totale
par armoire, facteur de simultanéité, échauffement IEC/TR 60890, contrôle ; E-16-187, E-16-189) et import d'appareils d'un
tableur avec son schéma d'affectation des champs (E-16-175, E-16-176, E-16-177) ; noyau, rapports, API, annulation, ligne
de commande, SQLite et PostgreSQL."""

from __future__ import annotations

import pytest

from tableau.db.depot import ErreurDepot
from tableau.db.depot_implantation import ajouter_objet, controler_implantation, placer_appareil
from tableau.db.depot_thermique import (
    bilans,
    regler_simultaneite,
    regler_thermique,
    surface_effective,
)

from .test_implantation import _scene


@pytest.fixture
def scene(session):
    return _scene(session)


def _armoire(scene, session):
    """Coffret 600 × 800 × 300 posé sous la plaque, -G1 (10,4 W), -F1 (2,1 W) et -K1 (0,5 W) placés ; -X1 placé sans valeur."""
    page, rail = scene["page"], scene["rail"]
    a = ajouter_objet(session, page, "armoire", -50, -50, article="acme:CF-600x800")
    placer_appareil(session, page, scene["g1"], rail=rail)
    placer_appareil(session, page, scene["f1"], rail=rail)
    placer_appareil(session, page, scene["k1"], rail=rail)
    placer_appareil(session, page, scene["x1"], rail=rail)
    return a


# --- conception thermique (E-16-187, E-16-189) ----------------------------------------------------------------------


def test_surfaces_effectives_iec_60890():
    # Coffret 0,6 × 0,8 × 0,3 m : les sept cas d'installation de la norme.
    assert round(surface_effective("libre", 0.6, 0.8, 0.3), 3) == 1.548
    assert round(surface_effective("mural", 0.6, 0.8, 0.3), 3) == 1.356
    assert round(surface_effective("milieu_mural_couvert", 0.6, 0.8, 0.3), 3) == 1.038
    assert all(surface_effective(i, 1, 2, 0.5) > 0 for i in ("extremite_libre", "extremite_murale", "milieu_libre", "milieu_mural"))


def test_puissance_dissipee_et_echauffement(scene, session):
    # Rien de placé : le champ existe, sans puissance ni armoire.
    (b,) = bilans(session, scene["projet"])
    assert (b["lieu"], b["armoire"], b["puissance"], b["t_int"]) == ("+S01", None, 0, None)
    a = _armoire(scene, session)
    (b,) = bilans(session, scene["projet"])
    assert b["armoire"] == a.designation and (b["largeur"], b["hauteur"], b["profondeur"]) == (600, 800, 300)
    assert [(x["repere"], x["puissance"]) for x in b["appareils"]] == [
        ("=A1+S01-F1", 2.1), ("=A1+S01-G1", 10.4), ("=A1+S01-K1", 0.5)]
    assert b["puissance"] == 13.0 and b["sans_valeur"] == ["=A1+S01-X1:1", "=A1+S01-X1:2", "=A1+S01-X1:3"]
    # A = 1,548 m², ΔT = 13 / (5,5 × 1,548) = 1,5 K ; 36,5 °C pour 35 °C dehors : rien à refroidir.
    assert (b["installation"], b["surface"], b["echauffement"], b["t_int"], b["refroidissement"], b["depasse"]) == (
        "libre", 1.548, 1.5, 36.5, 0, False)
    assert not [c for c in controler_implantation(session, scene["projet"]) if c.regle == "implantation.thermique"]
    # Facteurs de simultanéité : celui du champ, puis un propre à -G1.
    regler_thermique(session, a, simultaneite="0,5", t_ext=39.5)
    regler_simultaneite(session, scene["g1"], "1")
    (b,) = bilans(session, scene["projet"])
    assert b["puissance"] == 11.7  # 10,4 + (2,1 + 0,5) × 0,5
    assert (b["t_int"], b["depasse"]) == (40.9, True)
    assert b["refroidissement"] == 7.4  # 11,7 − 5,5 × 1,548 × 0,5
    (c,) = [c for c in controler_implantation(session, scene["projet"]) if c.regle == "implantation.thermique"]
    assert c.message == ("armoire A1 : 40.9 °C attendus à l'intérieur (40 °C admis) pour 11.7 W dissipés ; "
                         "refroidissement à prévoir : 7.4 W") and c.gravite.name.lower() == "avertissement"
    # Contre un mur, au milieu d'une rangée : moins de surface, plus chaud.
    regler_thermique(session, a, installation="milieu_mural")
    assert bilans(session, scene["projet"])[0]["surface"] == 1.164
    # Valeur vide : le défaut revient ; les réglages propres disparaissent.
    regler_thermique(session, a, installation="", t_ext=None, simultaneite="")
    regler_simultaneite(session, scene["g1"], "")
    assert "thermique" not in a.proprietes and "simultaneite" not in scene["g1"].proprietes
    assert bilans(session, scene["projet"])[0]["puissance"] == 13.0


def test_refus_et_armoire_sans_profondeur(scene, session):
    page = scene["page"]
    a = ajouter_objet(session, page, "armoire", -50, -50, largeur=600, hauteur=700)
    placer_appareil(session, page, scene["k1"], rail=scene["rail"])
    (b,) = bilans(session, scene["projet"])
    assert (b["puissance"], b["largeur"], b["profondeur"], b["t_int"], b["surface"]) == (0.5, 600, None, None, None)
    with pytest.raises(ErreurDepot, match="installation « dehors » inconnue"):
        regler_thermique(session, a, installation="dehors")
    with pytest.raises(ErreurDepot, match="simultaneite : 2 hors de la plage 0 à 1"):
        regler_thermique(session, a, simultaneite=2)
    with pytest.raises(ErreurDepot, match="t_ext : un nombre est attendu"):
        regler_thermique(session, a, t_ext="chaud")
    with pytest.raises(ErreurDepot, match="P1 : les réglages thermiques se portent sur une armoire"):
        regler_thermique(session, scene["plaque"], t_ext=20)


def test_rapports_thermique_et_dissipation(scene, session):
    from tableau.exports.contexte import contexte_schema

    _armoire(scene, session)
    ctx = contexte_schema(session, scene["projet"])
    (champ,) = ctx["thermique"]
    assert (champ["lieu"], champ["puissance"], champ["appareils"], champ["t_int"]) == ("+S01", 13.0, 3, 36.5)
    assert champ["sans_valeur"].startswith("=A1+S01-X1:1")
    assert [d["repere"] for d in ctx["dissipation"]] == ["=A1+S01-F1", "=A1+S01-G1", "=A1+S01-K1"]
    assert contexte_schema(session, scene["projet"], "+FELD")["thermique"] == []


def test_api_et_annulation(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session

    with ouvrir_session(fabrique, "test") as s:
        sc = _scene(s)
        a = _armoire(sc, s)
        s.commit()
        projet, armoire, g1 = str(sc["projet"].id), str(a.id), str(sc["g1"].id)
    c = TestClient(creer_app(url_base, acteur="DR", ecriture=True))
    c.headers.update({"X-Tableau-Annulable": "1"})
    r = c.get(f"/projets/{projet}/thermique")
    assert r.status_code == 200 and r.json()["champs"][0]["puissance"] == 13.0 and "milieu_mural" in r.json()["installations"]
    assert c.patch(f"/objets_implantation/{armoire}", json={"thermique": {"t_ext": 39.5, "installation": "mural"}}).status_code == 200
    champ = c.get(f"/projets/{projet}/thermique").json()["champs"][0]
    assert (champ["t_ext"], champ["installation"], champ["propres"]) == (39.5, "mural", ["installation", "t_ext"])
    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    assert c.get(f"/projets/{projet}/thermique").json()["champs"][0]["t_ext"] == 35
    assert c.patch(f"/appareils/{g1}", json={"simultaneite": 0.5}).status_code == 200
    assert c.get(f"/projets/{projet}/thermique").json()["champs"][0]["puissance"] == 7.8
    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    assert c.get(f"/projets/{projet}/thermique").json()["champs"][0]["puissance"] == 13.0
    assert c.patch(f"/appareils/{g1}", json={"simultaneite": 3}).status_code == 422
    assert c.patch(f"/objets_implantation/{armoire}", json={"thermique": {"installation": "toit"}}).status_code == 422
    assert TestClient(creer_app(url_base)).patch(f"/appareils/{g1}", json={"simultaneite": 1}).status_code == 403


def test_cli_thermique(tmp_path, capsys):
    from tableau.cli import main

    from .conftest import PROFIL_DEMO
    from .test_implantation import S01

    db = ["--db", f"sqlite:///{tmp_path / 'cli.db'}", "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    assert main([*db, "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert main([*db, "projet", "creer", "demo", "P1", "Projet un"]) == 0
    for ident, art in (("-F1", "volta:MCB-C10-1P"), ("-G1", "volta:PS-24-5")):
        assert main([*db, "appareil", "ajouter", "demo", "P1", "--structure", S01, f"--identifiant={ident}", "--article", art]) == 0
    assert main([*db, "page", "ajouter", "demo", "P1", "31", "--structure", S01, "--type", "implantation"]) == 0
    assert main([*db, "implantation", "objet", "demo", "P1", "31", "armoire", "0", "0", "--article", "acme:CF-600x800"]) == 0
    for ident, x in (("-F1", "100"), ("-G1", "200")):
        assert main([*db, "implantation", "placer", "demo", "P1", "31", "--x", x, "--y", "100", "--", ident]) == 0
    capsys.readouterr()
    assert main([*db, "implantation", "thermique", "demo", "P1", "--t-ext", "30", "--appareil=-G1=0.5", "--detail"]) == 0
    sortie = capsys.readouterr().out
    assert "+S01 : armoire A1 (600 × 800 × 300 mm, seule, libre de tous côtés) : 7,3 W dissipés par 2 appareil(s)" in sortie
    assert "A = 1,548 m², échauffement 0,9 K : 30,9 °C dedans pour 30 °C dehors (40 °C admis)" in sortie
    assert "=A1+S01-G1 volta:PS-24-5 : 10,4 W × 1 × 0,5 = 5,2 W" in sortie
    assert main([*db, "implantation", "thermique", "demo", "P1", "--lieu", "+AILLEURS", "--t-ext", "20"]) == 1


# --- import d'appareils d'un tableur (E-16-175, E-16-176, E-16-177) -------------------------------------------------

CSV = """Repère;Article;Texte;Borne;Couleur
=A1+S01-K5;volta:RL-24-1W;Relais pompe;;
=A1+S01-X5;acme:TB-2.5-GR;;1;
=A1+S01-X5;acme:TB-2.5-GR;;2;
=A1+S01-H9;;Voyant;;rouge
=A1+S01-K1;volta:RL-24-1W;Relais existant;;
=A1+S01-Q1;inconnu:XX-1;;;
"""


def test_schema_propose_et_regles(scene, session):
    from tableau.db.depot_implantation import lire_page
    from tableau.db.depot_import_appareils import apercu, importer

    p = scene["projet"]
    a = apercu(p, CSV.encode())
    assert a["champs"] == ["Repère", "Article", "Texte", "Borne", "Couleur"] and a["total"] == 6
    assert a["schema"] == {"Repère": "repere", "Article": "article", "Texte": "libelle", "Borne": "borne"}
    # Un conflit (article inconnu) : rien n'est écrit.
    r = importer(session, p, CSV.encode())
    assert r["ecrit"] is False and [(c["ligne"], c["repere"]) for c in r["conflits"]] == [(7, "=A1+S01-Q1")]
    assert "inconnu:XX-1" in r["conflits"][0]["motif"]
    assert not any(ap.repere == "=A1+S01-K5" for ap in p.appareils)
    # Écrire les lignes sans conflit, avec une propriété libre affectée.
    schema = {**a["schema"], "Couleur": "propriete:couleur"}
    r = importer(session, p, CSV.encode(), schema=schema, forcer=True)
    assert r["ecrit"] is True
    assert [(c["repere"], c.get("borne")) for c in r["crees"]] == [
        ("=A1+S01-K5", None), ("=A1+S01-X5", "1"), ("=A1+S01-X5", "2"), ("=A1+S01-H9", None)]
    assert [x["repere"] for x in r["repris"]] == ["=A1+S01-K1"] and r["repris"][0]["champs"] == []
    reperes = {ap.repere: ap for ap in p.appareils}
    k5, x5, h9 = reperes["=A1+S01-K5"], reperes["=A1+S01-X5"], reperes["=A1+S01-H9"]
    assert k5.libelle == {"fr": "Relais pompe"} and k5.fonctions[0].articles[0].article.cle == "volta:RL-24-1W"
    assert sorted(f.designation for f in x5.fonctions if f.type == "borne") == ["1", "2"]
    assert h9.proprietes == {"couleur": "rouge"} and len(h9.fonctions) == 1
    # Créés non placés : dans le navigateur d'implantation du lieu.
    nav = {x["repere"]: x for x in lire_page(session, scene["page"])["appareils"]}
    assert not nav["=A1+S01-K5"]["place"]
    # Réimport : tout est repris ; avec mettre_a_jour, le texte de -K1 est repris du fichier.
    r = importer(session, p, CSV.encode(), schema=schema, forcer=True, mettre_a_jour=True)
    assert r["crees"] == [] and {x["repere"] for x in r["repris"]} >= {"=A1+S01-K5", "=A1+S01-K1"}
    assert reperes["=A1+S01-K1"].libelle["fr"] == "Relais existant"


def test_classeur_schema_garde_et_refus(scene, session):
    import io

    import openpyxl

    from tableau.db.depot_import_appareils import apercu, enregistrer_schema, importer, schemas_du_projet

    p = scene["projet"]
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Liste"
    ws.append(["Liste d'appareils du client"])
    ws.append(["BMK", "Artikelnummer", "Funktionsdefinition"])
    ws.append(["=A1+S01-K7", "RL-24-1W", None])
    ws.append(["=A1+S01-K8", None, "bobine"])
    ws.append(["=A1+S01-K7", "RL-24-1W", None])
    tampon = io.BytesIO()
    wb.save(tampon)
    contenu = tampon.getvalue()
    a = apercu(p, contenu, "xlsx", entetes=2)
    assert a["feuilles"] == ["Liste"] and a["schema"] == {"BMK": "repere", "Artikelnummer": "article", "Funktionsdefinition": "definition"}
    r = importer(session, p, contenu, "xlsx", entetes=2, appliquer=False)
    assert r["ecrit"] is False and len(r["crees"]) == 2 and r["conflits"][0]["ligne"] == 5  # repère en double
    r = importer(session, p, contenu, "xlsx", entetes=2, forcer=True, enregistrer_sous="Client")
    assert r["ecrit"] and {ap.repere for ap in p.appareils} >= {"=A1+S01-K7", "=A1+S01-K8"}
    assert schemas_du_projet(p) == {"Client": a["schema"]}
    assert apercu(p, contenu, "xlsx", entetes=2, nom_schema="Client")["schema"] == a["schema"]
    enregistrer_schema(session, p, "Client", None)
    assert schemas_du_projet(p) == {} and "schemas_import_appareils" not in p.proprietes
    with pytest.raises(ErreurDepot, match="feuille « Autre » absente du classeur : Liste"):
        apercu(p, contenu, "xlsx", feuille="Autre")
    with pytest.raises(ErreurDepot, match=r"le repère \(repere\) doit être affecté"):
        importer(session, p, CSV.encode(), schema={"Article": "article"})
    with pytest.raises(ErreurDepot, match="propriété « couleur » inconnue"):
        importer(session, p, CSV.encode(), schema={"Repère": "repere", "Couleur": "couleur"})
    with pytest.raises(ErreurDepot, match="champs du schéma absents du fichier : Tag"):
        importer(session, p, CSV.encode(), schema={"Tag": "repere"})
    with pytest.raises(ErreurDepot, match="format « pdf » non pris en charge"):
        apercu(p, b"x", "pdf")
    # Sans ligne d'en-têtes : champs #1, #2…
    a = apercu(p, b"=A1+S01-K9,volta:RL-24-1W\n", entetes=0)
    assert a["champs"] == ["#1", "#2"] and a["schema"] == {}
    r = importer(session, p, b"=A1+S01-K9,volta:RL-24-1W\n", schema={"#1": "repere", "#2": "article"}, entetes=0)
    assert r["ecrit"] and r["crees"][0]["repere"] == "=A1+S01-K9"


def test_api_import_et_annulation(fabrique, url_base):
    import json
    from urllib.parse import quote

    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session

    with ouvrir_session(fabrique, "test") as s:
        sc = _scene(s)
        s.commit()
        projet = str(sc["projet"].id)
    c = TestClient(creer_app(url_base, acteur="DR", ecriture=True))
    c.headers.update({"X-Tableau-Annulable": "1"})
    entete = {"Content-Type": "application/octet-stream"}
    r = c.post(f"/projets/{projet}/appareils_tableur/apercu?format=csv", content=CSV.encode(), headers=entete)
    assert r.status_code == 200 and r.json()["schema"]["Repère"] == "repere"
    r = c.post(f"/projets/{projet}/appareils_tableur?format=csv", content=CSV.encode(), headers=entete)
    assert r.status_code == 200 and r.json()["ecrit"] is False
    affectation = quote(json.dumps({"Repère": "repere", "Article": "article", "Borne": "borne"}))
    r = c.post(f"/projets/{projet}/appareils_tableur?format=csv&forcer=true&enregistrer=Std&affectation={affectation}",
               content=CSV.encode(), headers=entete)
    assert r.status_code == 200 and r.json()["ecrit"] is True and len(r.json()["crees"]) == 4

    def reperes():
        return {a["repere"] for a in c.get(f"/projets/{projet}/schema").json()["appareils"]}

    assert "=A1+S01-K5" in reperes()
    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    assert "=A1+S01-K5" not in reperes()
    assert c.post(f"/projets/{projet}/appareils_tableur?affectation=%5B1%5D", content=b"x", headers=entete).status_code == 422
    assert TestClient(creer_app(url_base)).post(f"/projets/{projet}/appareils_tableur", content=CSV.encode(),
                                               headers=entete).status_code == 403


def test_cli_import(tmp_path, capsys):
    from tableau.cli import main

    from .conftest import PROFIL_DEMO

    db = ["--db", f"sqlite:///{tmp_path / 'cli.db'}", "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    assert main([*db, "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert main([*db, "projet", "creer", "demo", "P1", "Projet un"]) == 0
    fichier = tmp_path / "liste.csv"
    fichier.write_text(CSV, encoding="utf-8")
    capsys.readouterr()
    assert main([*db, "appareil", "importer", "demo", "P1", str(fichier)]) == 1
    sortie = capsys.readouterr().out
    assert "conflit  ligne 7    =A1+S01-Q1" in sortie
    assert main([*db, "appareil", "importer", "demo", "P1", str(fichier), "--champ", "Repère=repere", "--champ", "Article=article",
                 "--forcer", "--enregistrer", "Std"]) == 0
    sortie = capsys.readouterr().out
    assert "schéma d'affectation : Repère → repere, Article → article" in sortie
    assert "créé     ligne 2    =A1+S01-K5 volta:RL-24-1W" in sortie
    # Schéma gardé, simulation : tout est repris, rien d'écrit.
    assert main([*db, "appareil", "importer", "demo", "P1", str(fichier), "--schema", "Std", "--simuler"]) == 1
    assert "repris   ligne 2    =A1+S01-K5" in capsys.readouterr().out
