"""Implantation, lot V7-2 (grille d'écarts 16) : poids total d'une armoire (E-16-192, « Gesamtgewicht » d'EPLAN Pro
Panel) ; noyau, rapport, API, ligne de commande, SQLite et PostgreSQL."""

from __future__ import annotations

from tableau.db.depot_implantation import ajouter_objet, placer_appareil
from tableau.db.depot_poids import bilans, poids_article

from .test_implantation import _scene


def _armoire(sc, session):
    """Coffret CF-600x800 (24 kg) posé sous la plaque ; -G1 (0,6 kg), -F1 (120 g), -K1 (sans poids) et -X1 (bornes sans
    poids) placés ; goulotte G1 de 400 mm (barre de 2 m, 1 kg) et rail R1 de 300 mm (barre de 2 m, 0,6 kg)."""
    page, rail = sc["page"], sc["rail"]
    a = ajouter_objet(session, page, "armoire", -50, -50, article="acme:CF-600x800")
    for cle in ("g1", "f1", "k1", "x1"):
        placer_appareil(session, page, sc[cle], rail=rail)
    return a


def test_poids_article_unites(session):
    class A:
        attributs = None

    a = A()
    assert poids_article(a) is None and poids_article(None) is None
    for g, attendu in (({"valeur": 2, "unite": "kg"}, 2.0), ({"valeur": 250, "unite": "g"}, 0.25), ({"valeur": 3}, 3.0),
                       ({"valeur": 3, "unite": "m"}, None), ({"valeur": "lourd"}, None), ({"min": 1, "max": 2, "unite": "kg"}, 1.0)):
        a.attributs = {"poids": g}
        assert poids_article(a) == attendu


def test_poids_total_de_l_armoire(session):
    sc = _scene(session)
    # Sans armoire ni appareil placé : la goulotte et le rail au prorata de leur longueur.
    (b,) = bilans(session, sc["projet"])
    assert (b["lieu"], b["armoire"], b["poids"], b["poids_appareils"]) == ("+S01", None, 0.29, 0)
    assert [(o["designation"], o["longueur"], o["poids"]) for o in b["objets"]] == [("G1", 400, 0.2), ("R1", 300, 0.09)]
    _armoire(sc, session)
    (b,) = bilans(session, sc["projet"])
    assert b["armoire"] == "A1" and b["poids"] == 25.01
    assert (b["poids_appareils"], b["poids_objets"]) == (0.72, 24.29)
    assert [(x["repere"], x["poids"]) for x in b["appareils"]] == [("=A1+S01-F1", 0.12), ("=A1+S01-G1", 0.6)]
    assert b["sans_valeur"] == ["=A1+S01-K1", "=A1+S01-X1:1", "=A1+S01-X1:2", "=A1+S01-X1:3"]
    # Quantité de l'article dans la fonction : comptée.
    sc["g1"].fonctions[0].articles[0].quantite = 2
    session.flush()
    assert bilans(session, sc["projet"])[0]["poids"] == 25.61
    # Hors du filtre de structure : rien.
    assert bilans(session, sc["projet"], {"+": "FELD"}) == []


def test_rapport_poids(session):
    from tableau.exports.contexte import contexte_schema

    sc = _scene(session)
    _armoire(sc, session)
    (ligne,) = contexte_schema(session, sc["projet"])["poids"]
    assert (ligne["lieu"], ligne["armoire"], ligne["poids"], ligne["appareils"], ligne["objets"]) == ("+S01", "A1", 25.01, 2, 3)
    assert ligne["sans_valeur"].startswith("=A1+S01-K1")
    assert contexte_schema(session, sc["projet"], "+FELD")["poids"] == []


def test_api_poids(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session

    with ouvrir_session(fabrique, "test") as s:
        sc = _scene(s)
        _armoire(sc, s)
        s.commit()
        projet = str(sc["projet"].id)
    r = TestClient(creer_app(url_base)).get(f"/projets/{projet}/poids")
    assert r.status_code == 200
    (champ,) = r.json()["champs"]
    assert (champ["armoire"], champ["poids"], len(champ["objets"])) == ("A1", 25.01, 3)


def test_cli_poids(tmp_path, capsys):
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
    assert main([*db, "implantation", "poids", "demo", "P1", "--detail"]) == 0
    sortie = capsys.readouterr().out
    assert "+S01 : armoire A1 : 24,72 kg (appareils 0,72 kg, armoire, plaque et profilés 24 kg)" in sortie
    assert "  =A1+S01-G1 volta:PS-24-5 × 1 : 0,6 kg" in sortie and "  A1 acme:CF-600x800 × 1 : 24 kg" in sortie
    assert main([*db, "implantation", "poids", "demo", "P1", "--lieu", "+AILLEURS"]) == 0
    assert capsys.readouterr().out == ""


# --- DXF d'une machine : trous et taraudages (E-26-032) -------------------------------------------------------------


def test_diametre_noyau():
    from tableau.exports.machines import diametre_noyau

    assert [diametre_noyau(f) for f in ("M4", "M5", "M6x0,75", "M9", "vis")] == [3.3, 4.2, 5.25, None, None]


def _dxf(contenu: bytes):
    import io

    import ezdxf

    return ezdxf.read(io.StringIO(contenu.decode("cp1252", errors="replace"))).modelspace()


def test_dxf_machine_centres_textes_et_noyau(session):
    import io
    import zipfile

    from tableau.db.depot_usinage import calculer
    from tableau.exports.machines import exporter
    from tableau.exports.usinage import exporter_dxf

    from .test_pro_panel_usinage import _implantation
    from .test_schemas import projet_demo

    pu = _implantation(session, projet_demo(session))
    r = calculer(session, pu["face"])
    # Perforex du profil de démo : point et texte au centre, taraudages au trou de noyau.
    s = exporter(r, "perforex")
    with zipfile.ZipFile(io.BytesIO(s.contenu)) as z:
        msp = _dxf(z.read(next(n for n in z.namelist() if "P1" in n)))
    cercles = [e for e in msp.query("CIRCLE") if e.dxf.layer in ("TROUS", "TARAUDAGES")]
    points, textes = list(msp.query("POINT")), list(msp.query("TEXT"))
    assert cercles and len(points) == len(cercles) == len(textes)
    assert {round(e.dxf.radius, 3) for e in cercles if e.dxf.layer == "TARAUDAGES"} <= {1.65, 2.1}  # M4 → 3,3 ; M5 → 4,2
    assert {t.dxf.text for t in textes} >= {"D3.3", "D6"}
    t = next(t for t in textes if t.dxf.text == "D3.3")
    assert t.dxf.layer == "TARAUDAGES" and any(
        abs(p.dxf.location.x - t.dxf.align_point.x) < 1e-6 and abs(p.dxf.location.y - t.dxf.align_point.y) < 1e-6 for p in points)
    # Sans machine : le DXF reste nu (cercles au diamètre nominal, ni point ni texte).
    nu = _dxf(exporter_dxf(r, "P1"))
    assert not list(nu.query("POINT")) and not list(nu.query("TEXT"))
    assert {round(e.dxf.radius, 3) for e in nu.query("CIRCLE") if e.dxf.layer == "TARAUDAGES"} <= {2.0, 2.5}
