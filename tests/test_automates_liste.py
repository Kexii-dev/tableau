"""Lot B7 (automates) : liste d'affectation SDF, SEQ, ASC (export, import, synchronisation), mnémoniques
automatiques par suivi des cibles, point automate raccordé dans les rapports, déplacer des entrées-sorties vers
d'autres points physiques ; API et ligne de commande (SQLite et PostgreSQL)."""

from __future__ import annotations

import base64

import pytest

from tableau.db.depot import ErreurDepot
from tableau.db.depot_automates import (
    adresser,
    ajouter_points_automate,
    cartes,
    creer_carte,
    modifier_point_automate,
    point_automate_par_repere,
)
from tableau.db.depot_automates_liste import (
    adresse_step7,
    cibles_point,
    deplacer_points,
    exporter_liste,
    format_de,
    importer_liste,
    lire_liste,
    mnemoniques_automatiques,
)
from tableau.db.depot_projets import ajouter_appareil
from tableau.db.depot_schemas import calculer_schema, placer

from .test_automates import S01, _scene


def _pt(p, repere):
    return point_automate_par_repere(p, repere)


def _scene_capteurs(session):
    """Scène des automates (`test_automates._scene`), adressée, et deux boutons -S1 et -S2 raccordés par -X1:1 et
    -X1:2 aux entrées I0 et I1 de -A1 ; I2 (par -X1:3) n'a pas de capteur."""
    sc = _scene(session)
    p, page = sc["projet"], sc["page"]
    adresser(session, cartes(p))
    for i, x in ((1, 55), (2, 60)):
        s = ajouter_appareil(session, p, identifiant=f"-S{i}", structure=S01, article="volta:PB-22-NO")
        placer(session, page, s.fonctions[0], x, 20)
    return sc


@pytest.fixture
def scene(session):
    return _scene_capteurs(session)


# --- suivi des cibles -----------------------------------------------------------------------------------------


def test_cibles_et_mnemoniques_automatiques(scene, session):
    p = scene["projet"]
    sc = calculer_schema(session, p)
    assert [a.repere for a in cibles_point(sc, _pt(p, "-A1:I0"))] == ["=A1+S01-S1"]
    assert [a.repere for a in cibles_point(sc, _pt(p, "-A1:I1"))] == ["=A1+S01-S2"]
    assert cibles_point(sc, _pt(p, "-A1:I2")) == []  # la borne seule : pas de capteur
    # Simulation : rien n'est écrit ; puis écriture.
    r = mnemoniques_automatiques(session, p, appliquer=False)
    assert not r["ecrit"] and _pt(p, "-A1:I0").mnemonique is None
    r = mnemoniques_automatiques(session, p)
    assert r["ecrit"] and [(x["point"], x["mnemonique"], x["cible"]) for x in r["appliques"]] == [
        ("=A1+S01-A1:I0", "S1", "=A1+S01-S1"), ("=A1+S01-A1:I1", "S2", "=A1+S01-S2")]
    assert ("=A1+S01-A1:I2", "sans_cible") in {(x["point"], x["motif"]) for x in r["ignores"]}
    assert _pt(p, "-A1:I0").mnemonique == "S1"
    # Rejouer : déjà saisis, gardés ; remplacer avec un autre format.
    r = mnemoniques_automatiques(session, p)
    assert not r["ecrit"] and {x["motif"] for x in r["ignores"] if x["point"] in ("=A1+S01-A1:I0", "=A1+S01-A1:I1")} == {"deja_saisi"}
    r = mnemoniques_automatiques(session, p, [_pt(p, "-A1:I0")], format="{carte}_{point}_{nom}", remplacer=True)
    assert [x["mnemonique"] for x in r["appliques"]] == ["A1_I0_S1"]
    # Doublon dans la station : signalé, pas écrit.
    modifier_point_automate(session, _pt(p, "-A2:AI0"), mnemonique="S2b")
    r = mnemoniques_automatiques(session, p, [_pt(p, "-A1:I1")], format="{nom}b", remplacer=True)
    assert not r["ecrit"] and r["conflits"][0]["autre"] == "=A1+S01-A2:AI0" and _pt(p, "-A1:I1").mnemonique == "S2"
    with pytest.raises(ErreurDepot, match="format de mnémonique illisible"):
        mnemoniques_automatiques(session, p, format="{inconnu}")


def test_point_automate_raccorde_dans_les_rapports(scene, session):
    from tableau.exports.contexte import contexte_schema

    p = scene["projet"]
    modifier_point_automate(session, _pt(p, "-A1:I0"), mnemonique="Marche", texte="Bouton marche")
    appareils = {a["repere"]: a for a in contexte_schema(session, p)["appareils"]}
    s1 = appareils["=A1+S01-S1"]
    assert (s1["point_automate"], s1["adresse_automate"], s1["mnemonique_automate"], s1["texte_automate"]) == (
        "=A1+S01-A1:I0", "%I0.0", "Marche", "Bouton marche")
    assert appareils["=A1+S01-X1"]["point_automate"] is None  # le bornier est traversé, pas raccordé


# --- liste d'affectation ----------------------------------------------------------------------------------------


def test_liste_affectation_formats_et_synchronisation(scene, session):
    p = scene["projet"]
    modifier_point_automate(session, _pt(p, "-A1:I0"), mnemonique="Marche", texte="Bouton\nmarche")
    modifier_point_automate(session, _pt(p, "-A1:I1"), mnemonique="Arret", texte="Défaut")
    assert adresse_step7("%I0.0") == "I 0.0" and adresse_step7("%IW2") == "IW 2" and adresse_step7("EW8") == "EW 8"
    sdf = exporter_liste(p, "sdf", "API1").decode("cp1252").splitlines()
    assert sdf[0] == '"Marche                  ","I 0.0       ","BOOL      ","Bouton marche' + " " * 67 + '"'
    assert len(sdf) == 10  # 6 points de -A1 et 4 de -A2 (adressés), sans les alimentations
    seq = exporter_liste(p, "seq").decode("cp1252").splitlines()
    assert seq[1] == "126,I 0.1\tArret\tBOOL\tDéfaut"
    asc = exporter_liste(p, "asc")
    assert asc.decode("cp852").splitlines()[1].startswith("126,Arret" + " " * 19 + "I 0.1       BOOL      Défaut")
    assert "Défaut".encode("cp852") in asc  # page de codes OEM 852 (un caractère absent devient « ? »)
    csv = exporter_liste(p, "csv").decode("utf-8-sig").splitlines()
    assert csv[0] == "Adresse;Mnémonique;Type de données;Texte de fonction" and csv[1] == "%I0.0;Marche;BOOL;Bouton marche"
    with pytest.raises(ErreurDepot, match="format de liste d'affectation inconnu"):
        exporter_liste(p, "xls")
    # Relecture : formats reconnus à l'extension ou au contenu, champs reconnus à leur forme.
    assert format_de("liste.SEQ", b"") == "seq" and format_de(None, "126,I 0.0\tX\n") == "seq"
    assert format_de(None, "126,X" + " " * 23 + "I 0.0") == "asc" and format_de(None, '"A","I 0.0"') == "sdf"
    for fmt in ("sdf", "seq", "asc"):
        lignes = lire_liste(exporter_liste(p, fmt), fmt)
        assert lignes[1] == {"adresse": "I 0.1", "mnemonique": "Arret", "texte": "Défaut"}, fmt
    # Synchronisation : le logiciel d'automate a complété la liste ; l'import rapproche par adresse (sans %).
    contenu = exporter_liste(p, "sdf").decode("cp1252").replace('"Arret   ', '"Stop    ')
    contenu += '"Niveau                  ","IW 2        ","INT       ","Niveau de cuve"\r\n'
    r = importer_liste(session, p, contenu.encode("cp1252"), nom="liste.sdf", remplacer=True)
    assert r["format"] == "sdf" and r["ecrit"]
    assert [(x["point"], x["mnemonique"]) for x in r["appliques"]] == [("=A1+S01-A1:I1", "Stop"), ("=A1+S01-A2:AI0", "Niveau")]
    assert _pt(p, "-A2:AI0").libelle == {"fr": "Niveau de cuve"}
    # XLSX (première feuille, en-têtes reconnus comme le csv).
    import io

    import openpyxl

    classeur = openpyxl.Workbook()
    classeur.active.append(["Symbol", "Address", "Comment"])
    classeur.active.append(["Niveau_haut", "%IW2", None])
    tampon = io.BytesIO()
    classeur.save(tampon)
    assert format_de(None, tampon.getvalue()) == "xlsx"
    r = importer_liste(session, p, tampon.getvalue(), nom="liste.xlsx", remplacer=True)
    assert r["format"] == "xlsx" and r["ecrit"] and _pt(p, "-A2:AI0").mnemonique == "Niveau_haut"
    with pytest.raises(ErreurDepot, match="xlsx illisible"):
        lire_liste(b"PK pas un classeur", "xlsx")
    # Sans remplacer : un mnémonique déjà saisi est un conflit, rien n'est écrit.
    r = importer_liste(session, p, b"126,I 0.0\tAutre\tBOOL\t\r\n")
    assert r["format"] == "seq" and not r["ecrit"] and r["conflits"][0]["motif"] == "mnémonique déjà saisi (Marche)"


# --- déplacer des entrées-sorties ---------------------------------------------------------------------------------


def test_deplacer_points(scene, session):
    p, isole, boite = scene["projet"], scene["isole"], scene["boite"]
    i0, i1, i2, i3 = (_pt(p, f"-A1:I{n}") for n in range(4))
    modifier_point_automate(session, i2, mnemonique="Defaut", texte="Défaut pompe")
    # Point dessiné seul : le symbole représente désormais I3, qui reçoit mnémonique et texte ; l'adresse reste.
    assert deplacer_points(session, i2, i3) == [("=A1+S01-A1:I2", "=A1+S01-A1:I3")]
    assert isole.fonction is i3 and (i3.mnemonique, i3.libelle, i3.adresse) == ("Defaut", {"fr": "Défaut pompe"}, "%I0.3")
    assert (i2.mnemonique, i2.libelle, i2.adresse) == (None, {}, "%I0.2")
    sc = calculer_schema(session, p)
    assert ("=A1+S01-X1:3", "=A1+S01-A1:I3") in {c.cle for c in sc.resultat.connexions}
    # Point de la boîte d'automate : le point de connexion d'appareil passe au point cible de la même carte.
    deplacer_points(session, i0, i2)
    assert [pa.point.fonction.designation for pa in boite.points] == ["I2", "I1"]
    # Refus : type de signal différent, même point, autre carte depuis la boîte d'automate.
    with pytest.raises(ErreurDepot, match="même type de signal"):
        deplacer_points(session, i1, _pt(p, "-A1:Q0"))
    with pytest.raises(ErreurDepot, match="le même point"):
        deplacer_points(session, i1, i1)
    a3 = creer_carte(session, p, None, "-A3", S01, station="API1")
    e0, _ = ajouter_points_automate(session, a3, "DI", 2)
    with pytest.raises(ErreurDepot, match="boîte d'automate"):
        deplacer_points(session, i1, e0)
    deplacer_points(session, i3, e0)  # dessiné seul : il change de carte
    assert isole.fonction is e0 and e0.mnemonique == "Defaut"
    # Par voie : toute la voie va dans la voie cible, dans l'ordre ; voies de compositions différentes refusées.
    with pytest.raises(ErreurDepot, match="pas autant de points"):
        deplacer_points(session, i1, _pt(p, "-A1:I3"), voie=True)  # voie 1 : I1 et Q1 ; voie 3 : I3
    for f, v in ((i2, "K1"), (i1, "K1"), (i0, "K2"), (i3, "K2")):
        modifier_point_automate(session, f, voie=v)
    assert deplacer_points(session, i2, i0, voie=True) == [("=A1+S01-A1:I1", "=A1+S01-A1:I0"), ("=A1+S01-A1:I2", "=A1+S01-A1:I3")]
    assert [pa.point.fonction.designation for pa in boite.points] == ["I3", "I0"]
    with pytest.raises(ErreurDepot, match="n'a pas de voie"):
        deplacer_points(session, e0, _pt(p, "-A3:I1"), voie=True)


# --- API et ligne de commande -------------------------------------------------------------------------------------


def test_api_liste_affectation_mnemoniques_deplacer(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session

    with ouvrir_session(fabrique, "test") as s:
        sc = _scene_capteurs(s)
        s.commit()
        projet = str(sc["projet"].id)
        i2, i3 = (str(_pt(sc["projet"], f"-A1:I{n}").id) for n in (2, 3))
    lecture = TestClient(creer_app(url_base))
    assert lecture.post(f"/projets/{projet}/mnemoniques_automatiques", json={}).status_code == 403
    c = TestClient(creer_app(url_base, acteur="DR", ecriture=True))
    r = c.post(f"/projets/{projet}/mnemoniques_automatiques", json={"simuler": True}).json()
    assert not r["ecrit"] and [x["mnemonique"] for x in r["appliques"]] == ["S1", "S2"]
    r = c.post(f"/projets/{projet}/mnemoniques_automatiques", json={"format": "{nom}_{point}"}).json()
    assert r["ecrit"] and [x["mnemonique"] for x in r["appliques"]] == ["S1_I0", "S2_I1"]
    assert c.post(f"/projets/{projet}/mnemoniques_automatiques", json={"format": "{x}"}).status_code == 422
    # Liste d'affectation : export, puis import (base64, format à l'extension).
    x = c.get(f"/projets/{projet}/liste_affectation", params={"format": "seq", "station": "API1"})
    assert x.status_code == 200 and "Affectation_P1_API1.seq" in x.headers["content-disposition"]
    assert x.content.decode("cp1252").splitlines()[0] == "126,I 0.0\tS1_I0\tBOOL\t"
    assert c.get(f"/projets/{projet}/liste_affectation", params={"format": "pdf"}).status_code == 422
    contenu = base64.b64encode("126,Arret_urgence".ljust(28).encode() + b"I 0.2       BOOL      AU\r\n").decode()
    r = c.post(f"/projets/{projet}/mnemoniques", json={"contenu_base64": contenu, "nom": "liste.asc"}).json()
    assert r["format"] == "asc" and r["ecrit"] and r["appliques"][0]["point"] == "=A1+S01-A1:I2"
    assert c.post(f"/projets/{projet}/mnemoniques", json={"contenu_base64": "%%%", "nom": "x.asc"}).status_code == 422
    # Déplacer les E/S.
    r = c.post(f"/projets/{projet}/deplacer_points_automate", json={"source": i2, "cible": i3}).json()
    assert r["paires"] == [{"source": "=A1+S01-A1:I2", "cible": "=A1+S01-A1:I3"}]
    carte = next(x for x in c.get(f"/projets/{projet}/automates").json() if x["repere"] == "=A1+S01-A1")
    i3_ = next(x for x in carte["points"] if x["point"] == "I3")
    assert (i3_["mnemonique"], i3_["adresse"], i3_["representations"]) == ("Arret_urgence", "%I0.3", 1)
    assert c.post(f"/projets/{projet}/deplacer_points_automate", json={"source": i2, "cible": i2}).status_code == 422


def test_cli_liste_affectation_mnemoniques_deplacer(tmp_path, capsys):
    from tableau.cli import main

    from .conftest import PROFIL_DEMO

    db = ["--db", f"sqlite:///{tmp_path / 'cli.db'}", "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    assert main([*db, "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert main([*db, "projet", "creer", "demo", "P1", "Projet un"]) == 0
    assert main([*db, "automate", "ajouter", "demo", "P1", "acme:CPU-4E2S", "--structure", S01, "--station", "API1"]) == 0
    assert main([*db, "automate", "point", "demo", "P1", "--mnemonique", "Marche", "--", "-A1:I0"]) == 0
    capsys.readouterr()
    sortie = tmp_path / "liste.sdf"
    assert main([*db, "automate", "liste-affectation", "demo", "P1", "--sortie", str(sortie)]) == 0
    assert "liste d'affectation exportée" in capsys.readouterr().out
    assert sortie.read_bytes().startswith(b'"Marche  ')
    sortie.write_bytes(sortie.read_bytes().replace(b'"Marche  ', b'"Depart  '))
    assert main([*db, "automate", "mnemoniques", "demo", "P1", str(sortie), "--remplacer"]) == 0
    assert "=A1+S01-A1:I0" in capsys.readouterr().out
    assert main([*db, "automate", "mnemoniques-auto", "demo", "P1", "--simuler"]) == 0
    assert "aucune cible raccordée" in capsys.readouterr().out
    assert main([*db, "automate", "deplacer", "demo", "P1", "--", "-A1:I0", "-A1:I3"]) == 0
    assert "=A1+S01-A1:I0 → =A1+S01-A1:I3" in capsys.readouterr().out
    assert main([*db, "automate", "deplacer", "demo", "P1", "--", "-A1:I0", "-A1:Q0"]) == 1
