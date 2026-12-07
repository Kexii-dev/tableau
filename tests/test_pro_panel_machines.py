"""Pro Panel, suite (formats machine) : machines d'usinage déclarées au standard et leurs post-processeurs (G-code ISO
6983, gabarit de lignes, CSV et DXF dans le repère de la machine), comme les exports NC d'EPLAN Pro Panel ; origine,
orientation, unité, outils, usinages sans outil ; API, ligne de commande."""

from __future__ import annotations

import csv
import io
import re
import zipfile

import pytest

from tableau.db.depot import ErreurDepot
from tableau.db.depot_implantation import ajouter_objet
from tableau.db.depot_usinage import calculer
from tableau.exports import machines as mx
from tableau.exports.machines import decaler_contour, exporter, operations, pas_taraud, vers_machine
from tableau.regles import CATALOGUE
from tableau.standard.schema import MachineUsinage, OutilMachine

from .test_pro_panel_usinage import _implantation
from .test_schemas import projet_demo


@pytest.fixture
def pu(session):
    projet = projet_demo(session)
    return {"projet": projet, **_implantation(session, projet)}


def _piece(r, code):
    return next(p for p in r.pieces if p.code == code)


def _avec(monkeypatch, **reglage):
    """La machine `fraiseuse` du profil de démo remplacée par une machine de test."""
    m = MachineUsinage.model_validate(reglage)
    monkeypatch.setattr(mx, "machine_de", lambda projet, nom: m)
    return m


# --- standard -------------------------------------------------------------------------------------------------------


def test_machine_au_standard():
    # Une liste seule : les exceptions de perçage d'une machine au format CSV (forme du lot précédent).
    m = MachineUsinage.model_validate([{"type": "trou", "diametre": 5.5, "par": {"type": "trou", "diametre": 6}}])
    assert m.format == "csv" and len(m.exceptions) == 1
    for mauvais, motif in (({"format": "gabarit"}, "demande son `gabarit`"),
                           ({"format": "gabarit", "gabarit": {"lignes": {"trou": "D {diametre} {inconnu}"}}}, "inconnu"),
                           ({"fichier": "{projet}-{x.__class__}"}, "inconnu"),
                           ({"outils": [{"numero": 1, "type": "taraud", "diametre": 4}]}, "filetage"),
                           ({"outils": [{"numero": 1, "type": "foret", "diametre": 4}, {"numero": 1, "type": "foret", "diametre": 5}]},
                            "même numéro"),
                           ({"rotation": 45}, "rotation")):
        with pytest.raises(ValueError, match=motif):
            MachineUsinage.model_validate(mauvais)
    assert MachineUsinage.model_validate({"format": "gabarit", "gabarit": {"lignes": {"trou": "{{T}} {x}"}}})
    assert pas_taraud(OutilMachine(numero=1, type="taraud", diametre=5, filetage="M5")) == 0.8
    assert pas_taraud(OutilMachine(numero=1, type="taraud", diametre=6, filetage="M6x0,75")) == 0.75
    assert pas_taraud(OutilMachine(numero=1, type="taraud", diametre=6, filetage="M6", pas=1.25)) == 1.25


def test_regles_au_catalogue():
    assert {"implantation.usinage_outil", "implantation.usinage_format", "bibliotheque.modele_3d_step"} <= CATALOGUE.keys()
    from tableau.constats import msg

    t = msg("implantation.usinage_outil", usinage="trou Ø 7", source="-G2", piece="plaque P1", machine="m").texte("de")
    assert t == "trou Ø 7 von -G2 (plaque P1): kein Werkzeug der Maschine m dafür (nicht ausgegeben)" and "ß" not in t


# --- repère de la machine -----------------------------------------------------------------------------------------


def test_repere_de_la_machine(pu, session):
    r = calculer(session, pu["face"])
    p1 = _piece(r, "P1")  # 530 × 730
    x = next(u for u in p1.usinages if u.filetage == "M4")
    m = MachineUsinage(rotation=90, origine="haut_gauche", decalage=(10, 20))
    q = _piece(vers_machine(r, m), "P1")
    assert (q.largeur, q.hauteur) == (730, 530)
    y = next(u for u in q.usinages if u.numero == x.numero)
    # quart de tour : (x, y) → (730 − y, x) ; zéro au coin haut gauche (y = 530), décalé de (10, 20)
    assert (y.x, y.y) == (730 - x.y + 10, x.x - 530 + 20)
    assert q.zero == (-10, 510)
    assert p1.zero == (0, 0) and (p1.largeur, p1.hauteur) == (530, 730)  # l'original reste
    mi = _piece(vers_machine(r, MachineUsinage(miroir=True)), "P1")
    assert next(u for u in mi.usinages if u.numero == x.numero).x == 530 - x.x
    # DXF dans le repère de la machine : le contour suit le zéro
    from tableau.exports.usinage import exporter_dxf

    texte = exporter_dxf(vers_machine(r, m), "P1").decode()
    assert "-10.0" in texte and "510.0" in texte or "-510.0" in texte


def test_trajectoire_decalee_dans_un_contour():
    assert decaler_contour([(0, 0), (100, 0), (100, 100), (0, 100)], 5) == [(5, 5), (95, 5), (95, 95), (5, 95)]
    # sens horaire : remis dans le sens trigonométrique
    h = decaler_contour([(0, 0), (0, 100), (100, 100), (100, 0)], 5)
    assert sorted(h) == [(5, 5), (5, 95), (95, 5), (95, 95)] and mx._aire(h) > 0
    # en L : le sommet rentrant reste à `d` des deux côtés
    l_ = decaler_contour([(0, 0), (100, 0), (100, 40), (40, 40), (40, 100), (0, 100)], 5)
    assert (35, 35) in l_ and len(l_) == 6
    assert decaler_contour([(0, 0), (100, 0), (100, 8), (0, 8)], 5) is None  # 8 mm de large, fraise de 10 : trop étroit


# --- G-code ---------------------------------------------------------------------------------------------------------


def test_gcode_de_la_plaque(pu, session):
    r = calculer(session, pu["face"])
    s = exporter(r, "fraiseuse", "P1")  # profil de démo
    assert s.nom.endswith(".nc") and s.media.startswith("text/plain") and not s.constats
    g = s.contenu.decode("ascii").splitlines()
    assert g[0] == g[-1] == "%" and g[-2] == "M30" and "G21 G90 G17 G40 G49 G80 G94" in g
    p1 = _piece(r, "P1")
    m4 = [u for u in p1.usinages if u.filetage == "M4"]
    # Pré-perçage au foret de 3,3 (T1) avant le taraud M4 (T10), au pas ISO 0,7 : F = 300 × 0,7.
    i1, i10 = g.index("T1 M6"), g.index("T10 M6")
    assert i1 < i10
    taraudages = [x for x in g if x.startswith("G98 G84")]
    assert len([x for x in taraudages if "F210.000" in x]) == len(m4)
    u = m4[0]
    assert f"G98 G81 X{u.x:.3f} Y{u.y:.3f} Z-3.000 R5.000 F150.000" in g  # 2,5 mm de tôle + 0,5
    hors = [x for x in g if not re.fullmatch(r"[A-Z0-9 .%\-]+|\([ -'*-~]*\)", x)]  # ASCII ; commentaires sans parenthèse
    assert not hors


def test_gcode_fraisage_et_sans_outil(pu, session, monkeypatch):
    porte = pu["porte"]
    ajouter_objet(session, porte, "decoupe", 300, 400, largeur=92, hauteur=46)
    ajouter_objet(session, porte, "decoupe", 300, 550, forme="contour", points="0,0; 80,0; 80,30; 30,30; 30,60; 0,60")
    session.flush()
    r = calculer(session, porte)
    t1 = _piece(r, "T1")
    ronde = next(u for u in t1.usinages if u.type == "decoupe_ronde")  # voyant -P1 : Ø 22,5
    _avec(monkeypatch, format="gcode", miroir=True, unite="mm", decimales=2,
          outils=[{"numero": 5, "type": "fraise", "diametre": 8}, {"numero": 6, "type": "fraise", "diametre": 4}])
    s = exporter(r, "fraiseuse", "T1")
    g = s.contenu.decode().splitlines()
    # Découpe ronde de 22,5 sans foret : fraisée (fraise de 8 : cercle de rayon 7,25 au centre de l'outil).
    rx = 600 - ronde.x  # porte retournée (usinée depuis l'intérieur)
    assert f"G3 X{rx + 7.25:.2f} Y{ronde.y:.2f} I-7.25 J0.00 F300.00" in g
    # Rectangle 92 × 46 : trajectoire 84 × 38 au centre de la fraise de 8 (sens trigonométrique).
    rect = next(u for u in t1.usinages if u.type == "decoupe_rectangulaire" and u.largeur == 92)
    cx = 600 - rect.x
    assert f"G1 X{cx + 42:.2f} Y{rect.y - 19:.2f} F300.00" in g
    # Contour en L : fraise de 8 aussi (assez de place : 30 mm de large).
    assert g.count("T5 M6") == 1 and "T6 M6" not in g and not s.constats
    # Sans fraise : signalé, rien d'écrit pour ces usinages.
    _avec(monkeypatch, format="gcode", outils=[{"numero": 1, "type": "foret", "diametre": 3}])
    s = exporter(r, "fraiseuse", "T1")
    assert {c.regle for c in s.constats} == {"implantation.usinage_outil"} and len(s.constats) == 3
    assert "G3" not in s.contenu.decode()
    # Pouces, G33.1 (LinuxCNC), sous-programme
    _avec(monkeypatch, format="gcode", unite="in", taraudage="G33.1", appel_programme="o{programme} call",
          outils=[{"numero": 1, "type": "fraise", "diametre": 3}])
    g = exporter(r, "fraiseuse", "T1").contenu.decode()
    assert "G20 G90" in g and "Z-0.098" in g  # 2,5 mm = 0,098 in


def test_gcode_taraudage_linuxcnc_et_sous_programme(pu, session, monkeypatch):
    r = calculer(session, pu["face"])
    _avec(monkeypatch, format="gcode", taraudage="G33.1", appel_programme="o{programme} call",
          exceptions=[{"type": "taraudage", "filetage": "M5", "programme": "1105"}],
          outils=[{"numero": 1, "type": "taraud", "diametre": 4, "filetage": "M4"},
                  {"numero": 2, "type": "foret", "diametre": 5.5}])
    g = exporter(r, "fraiseuse", "P1").contenu.decode().splitlines()
    assert "G33.1 Z-2.500 K0.700" in g and "o1105 call" in g
    assert g.index("o1105 call") > g.index("T1 M6")  # sous-programmes à la fin


# --- gabarit de lignes, CSV, DXF, zip -------------------------------------------------------------------------------


def test_gabarit_de_lignes(pu, session, monkeypatch):
    r = calculer(session, pu["face"])
    s = exporter(r, "steinhauer", "P1")  # profil de démo : exemple de gabarit (le format .CNC n'est pas public)
    assert s.nom.endswith(".CNC")
    texte = s.contenu.decode("cp1252")
    assert texte.startswith("; P1+S01 P1 530,00 x 730,00 mm\r\n") and texte.endswith("; ENDE\r\n")
    assert "UP 1105 X=" in texte and "GEWINDE X=" in texte and "BOHREN X=" in texte
    porte = pu["porte"]
    ajouter_objet(session, porte, "decoupe", 300, 550, forme="contour", points="0,0; 80,0; 40,60")
    session.flush()
    _avec(monkeypatch, format="gabarit", origine="centre", gabarit={
        "entete": ["{{{piece}}} {largeur_piece}x{hauteur_piece}"], "lignes": {
            "decoupe_contour": ["K {numero} {x} {y}", "S {sommets}"], "sommet": "P{i} {sx} {sy}"}})
    s = exporter(calculer(session, porte), "fraiseuse", "T1")
    lignes = s.contenu.decode().splitlines()
    assert lignes[0] == "{T1} 600.000x800.000"
    assert [x[:2] for x in lignes if x.startswith("P")] == ["P1", "P2", "P3"]
    assert lignes[-1].startswith("P3")
    # le voyant (découpe ronde) n'a pas de ligne : signalé
    assert [c.regle for c in s.constats] == ["implantation.usinage_format"]


def test_csv_dxf_et_zip(pu, session, monkeypatch):
    r = calculer(session, pu["face"])
    s = exporter(r, "perforex")  # DXF, toutes les pièces : zip
    assert s.nom.endswith("-perforex.zip") and s.media == "application/zip"
    with zipfile.ZipFile(io.BytesIO(s.contenu)) as z:
        noms = z.namelist()
        assert noms == list(s.fichiers) and all(n.endswith(".dxf") for n in noms) and len(noms) == len(r.pieces)
        assert b"diametre" not in z.read(noms[0]) and b"TROUS" in z.read(next(n for n in noms if "P1" in n))
    _avec(monkeypatch, format="csv", rotation=180, fichier="{nombre}-{piece}")
    s = exporter(r, "fraiseuse")
    assert list(s.fichiers)[0].startswith("1-")
    p1 = _piece(r, "P1")
    contenu = next(c for n, c in s.fichiers.items() if n.endswith("-P1.csv"))
    lignes = list(csv.DictReader(io.StringIO(contenu.decode()), delimiter=";"))
    u = p1.usinages[0]
    assert (float(lignes[0]["x"]), float(lignes[0]["y"])) == (530 - u.x, 730 - u.y)
    monkeypatch.undo()
    with pytest.raises(ErreurDepot, match="inconnue du standard"):
        exporter(r, "kiesling")


# --- API, ligne de commande ---------------------------------------------------------------------------------------


def _base_fichier(fabrique, url_base):
    from tableau.db.base import ouvrir_session
    
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        projet = projet_demo(s)
        x = _implantation(s, projet)
        s.commit()
        return url, str(x["face"].id)


def test_api_et_cli(fabrique, url_base, tmp_path, capsys):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.cli import main

    url, face = _base_fichier(fabrique, url_base)
    c = TestClient(creer_app(url, acteur="DR"))
    d = c.get(f"/pages/{face}/usinages").json()
    assert {m["nom"]: m["format"] for m in d["postprocesseurs"]} == {"fraiseuse": "gcode", "perforex": "dxf", "steinhauer": "gabarit"}
    d = c.get(f"/pages/{face}/usinages", params={"machine": "fraiseuse"}).json()
    assert d["machine"] == "fraiseuse" and not [x for x in d["constats"] if x["regle"] == "implantation.usinage_outil"]
    r = c.get(f"/pages/{face}/usinages.nc", params={"machine": "fraiseuse", "piece": "P1"})
    assert r.status_code == 200 and r.text.startswith("%") and r.headers["x-tableau-constats"] == "0"
    assert "P1" in r.headers["content-disposition"] and r.headers["content-disposition"].endswith(".nc")
    r = c.get(f"/pages/{face}/usinages.nc", params={"machine": "fraiseuse"})
    assert r.headers["content-type"] == "application/zip"
    assert c.get(f"/pages/{face}/usinages.nc", params={"machine": "x"}).status_code == 422
    assert c.get(f"/pages/{face}/usinages.nc").status_code == 422
    dossier = tmp_path / "nc"
    dossier.mkdir()
    assert main(["--db", url, "implantation", "usinages", "demo", "P1", "31", "--machine", "fraiseuse", "--nc", str(dossier)]) == 0
    assert sorted(p.suffix for p in dossier.iterdir()) == [".nc"] * len(list(dossier.iterdir())) and any(dossier.iterdir())
    fichier = tmp_path / "p1.CNC"
    assert main(["--db", url, "implantation", "usinages", "demo", "P1", "31", "--machine", "steinhauer", "--piece", "P1",
                 "--nc", str(fichier)]) == 0
    assert fichier.read_bytes().startswith(b"; P1+S01 P1")
    capsys.readouterr()
    assert main(["--db", url, "implantation", "usinages", "demo", "P1", "31", "--nc", str(fichier)]) == 1
    assert "--machine" in capsys.readouterr().err
