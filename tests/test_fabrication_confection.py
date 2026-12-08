"""Fabrication (lot B14) : gabarit de perçage PDF 1:1, textes de repérage des fils, machines de confection des fils
(« Drahtkonfektionierung » d'EPLAN)."""

from __future__ import annotations

import csv
import io

import pytest
from pydantic import ValidationError

from tableau.db.depot import ErreurDepot
from tableau.db.depot_routage import remplir, router
from tableau.exports.confection import exporter_fils, lignes, machine_fils, resume_fils
from tableau.regles import CATALOGUE
from tableau.standard.schema import MachineFils, ReperesFil

from . import test_pro_panel_routage as tr
from . import test_pro_panel_usinage as tu
from .test_schemas import _schema, projet_demo


def _cairo():
    pytest.importorskip("pypdf")
    try:
        import cairosvg  # noqa: F401
    except (ImportError, OSError):
        pytest.skip("cairo absent")


# --- standard ----------------------------------------------------------------------------------------------------


def test_schema_du_standard():
    assert ReperesFil().de == "{vers}" and ReperesFil().vers == "{de}" and ReperesFil().milieu == ""
    with pytest.raises(ValidationError, match="champ.*inconnu.*zz"):
        ReperesFil(milieu="{zz}")
    with pytest.raises(ValidationError, match="colonne.*inconnue.*poids"):
        MachineFils(colonnes=["numero", "poids"])
    with pytest.raises(ValidationError, match="minimale"):
        MachineFils(longueur_min=500, longueur_max=100)
    with pytest.raises(ValidationError, match="fichier"):
        MachineFils(fichier="{piece}")
    assert "implantation.fil_machine" in CATALOGUE
    assert remplir("{de}/{vers} {{x}}", {"de": "-K1:13", "vers": None}) == "-K1:13/ {x}"


# --- repérage des fils et machine de fils ------------------------------------------------------------------------


@pytest.fixture
def pr(session):
    projet = projet_demo(session)
    s = _schema(session, projet)
    return {"projet": projet, **s, **tr._implantation(session, projet)}


def test_reperes_dans_la_liste_des_fils(pr, session):
    from tableau.exports.contexte import contexte_schema

    router(session, pr["face"])
    x = {(y["de"], y["vers"]): y for y in contexte_schema(session, pr["projet"])["fils_routes"]}[(tr.A1, tr.X11)]
    # Profil de démo : repérage de destination, numéro au milieu.
    assert (x["repere_de"], x["repere_vers"]) == (tr.X11, tr.A1)
    assert (x["de_appareil"], x["de_point"], x["vers_point"]) == ("=A1+S01-K1", "A1", "1")
    assert x["repere_milieu"] == (x["numero"] or None)


def test_machine_de_fils(pr, session):
    p = pr["projet"]
    assert [m["nom"] for m in resume_fils(p)] == ["liste_generale", "wire_terminal"]
    with pytest.raises(ErreurDepot, match="machine de fils komax inconnue"):
        machine_fils(p, "komax")
    # Rien de routé : aucun fil écrit, chacun signalé.
    x = exporter_fils(session, p, "liste_generale")
    assert x.lignes == 0 and x.constats == []  # aucun lieu routé : la liste est vide
    r = router(session, pr["face"])
    routes = [f for f in r.fils if f["statut"] == "route"]
    x = exporter_fils(session, p, "liste_generale")
    assert x.nom == "P1-fils-liste_generale.csv" and x.lignes == len(routes)
    texte = x.contenu.decode("utf-8")
    assert "\r\n" in texte
    lus = list(csv.DictReader(io.StringIO(texte), delimiter=";"))
    assert list(lus[0]) == ["rang", "numero", "de", "vers", "couleur", "section", "longueur", "embout", "repere_de",
                            "repere_vers", "repere_milieu", "lieu", "chemin"]
    a1 = next(y for y in lus if (y["de"], y["vers"]) == (tr.A1, tr.X11))
    f = tr._fil(r, tr.A1, tr.X11)
    assert a1["longueur"] == str(round(f["longueur"])) and a1["repere_de"] == tr.X11 and a1["chemin"] == "G1"
    assert [y["rang"] for y in lus] == [str(i) for i in range(1, len(lus) + 1)]
    non_routes = [y for y in lignes(session, p) if not y["route"]]
    assert len([c for c in x.constats if c.regle == "implantation.fil_machine"]) == len(non_routes)
    # Wire Terminal du profil de démo : 230 mm au moins, virgule décimale, cp1252, fichier « P1-WT.csv ».
    w = exporter_fils(session, p, "wire_terminal")
    assert w.nom == "P1-WT.csv"
    lus = list(csv.DictReader(io.StringIO(w.contenu.decode("cp1252")), delimiter=";"))
    assert all(float(y["longueur"].replace(",", ".")) >= 230 for y in lus)
    courts = [f for f in routes if f["longueur"] < 230]
    assert len([c for c in w.constats if "longueur minimale" in c.message]) == len(courts)
    # Filtre de structure : aucun appareil dans =Z9.
    assert exporter_fils(session, p, "liste_generale", "=Z9").lignes == 0


def test_limites_de_la_machine(pr, session, monkeypatch):
    from tableau.exports import confection

    router(session, pr["face"])
    p = pr["projet"]
    m = MachineFils(colonnes=["numero", "de", "vers", "longueur", "repere_milieu"], longueur_max=300, section_max=1,
                    reperes=ReperesFil(de="", vers="", milieu="{de_point}>{vers_point}"), entete=False,
                    separateur=",", fin_de_ligne="lf", decimales=1, separateur_decimal=",")
    monkeypatch.setattr(confection, "machine_fils", lambda projet, nom: m)
    x = exporter_fils(session, p, "essai")
    longs = [c for c in x.constats if "plus long" in c.message]
    assert x.lignes + len(longs) == len([y for y in lignes(session, p) if y["route"]])
    for ligne in csv.reader(io.StringIO(x.contenu.decode())):
        assert len(ligne) == 5 and float(ligne[3].replace(",", ".")) <= 300 and ">" in ligne[4]
    assert "\r\n" not in x.contenu.decode()


def _base_routage(fabrique, url_base):
    from tableau.db.base import ouvrir_session

    with ouvrir_session(fabrique, "test") as s:
        projet = projet_demo(s)
        _schema(s, projet)
        x = tr._implantation(s, projet)
        router(s, x["face"])
        s.commit()
        return url_base, str(projet.id)


def test_api_fils(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app

    url, projet = _base_routage(fabrique, url_base)
    c = TestClient(creer_app(url, acteur="DR", ecriture=False))  # lecture seule suffit
    assert [m["nom"] for m in c.get(f"/projets/{projet}/machines_fils").json()] == ["liste_generale", "wire_terminal"]
    r = c.get(f"/projets/{projet}/fils_machine", params={"machine": "liste_generale"})
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    assert "P1-fils-liste_generale.csv" in r.headers["content-disposition"] and int(r.headers["X-Tableau-Fils"]) >= 3
    assert r.text.startswith("rang;numero;de;vers")
    assert c.get(f"/projets/{projet}/fils_machine", params={"machine": "komax"}).status_code == 422


def test_cli_fils(fabrique, url_base, tmp_path, capsys):
    from tableau.cli import main

    url, _projet = _base_routage(fabrique, url_base)
    db = ["--db", url]
    assert main([*db, "implantation", "fils-machine", "demo", "P1"]) == 0
    sortie = capsys.readouterr().out
    assert "liste_generale (Liste de fils générale)" in sortie and "wire_terminal" in sortie and "230 à 10000 mm" in sortie
    assert main([*db, "implantation", "fils-machine", "demo", "P1", "--machine", "wire_terminal", "--sortie", str(tmp_path)]) == 0
    assert "fils pour wire_terminal" in capsys.readouterr().out and (tmp_path / "P1-WT.csv").stat().st_size > 0
    assert main([*db, "implantation", "fils-machine", "demo", "P1", "--machine", "komax"]) == 1


# --- gabarit de perçage PDF 1:1 ---------------------------------------------------------------------------------


@pytest.fixture
def pu(session):
    projet = projet_demo(session)
    return {"projet": projet, **tu._implantation(session, projet)}


def test_gabarit_pdf_a_l_echelle(pu, session):
    _cairo()
    import pypdf

    from tableau.db.depot_usinage import calculer
    from tableau.exports.usinage import gabarit_pdf, plan_svg

    u = calculer(session, pu["face"])
    contenu, n = gabarit_pdf(u)
    lecteur = pypdf.PdfReader(io.BytesIO(contenu))
    assert n == len(u.pieces) == len(lecteur.pages) == 3
    # 1:1 : la page fait la taille du plan de perçage en mm (1 mm = 72 / 25,4 pt).
    t1 = u.piece("T1")
    svg = plan_svg(u, "T1")
    import re

    largeur, hauteur = (float(v) for v in re.search(r'width="([\d.]+)mm" height="([\d.]+)mm"', svg).groups())
    contenu, n = gabarit_pdf(u, "T1")
    page = pypdf.PdfReader(io.BytesIO(contenu)).pages[0]
    assert n == 1 and largeur > t1.largeur
    assert abs(float(page.mediabox.width) - largeur * 72 / 25.4) < 1
    assert abs(float(page.mediabox.height) - hauteur * 72 / 25.4) < 1
    with pytest.raises(ErreurDepot, match="pièce 'X9' absente"):
        gabarit_pdf(u, "X9")


def test_gabarit_pdf_api_et_cli(fabrique, url_base, tmp_path, capsys):
    _cairo()
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.cli import main

    url, porte, _projet = tu._base_fichier(fabrique, url_base)
    c = TestClient(creer_app(url, acteur="DR", ecriture=False))
    r = c.get(f"/pages/{porte}/usinages.pdf", params={"piece": "T1"})
    assert r.status_code == 200 and r.content.startswith(b"%PDF") and r.headers["X-Tableau-Pages"] == "1"
    assert "P1_S01-T1.pdf" in r.headers["content-disposition"]
    assert c.get(f"/pages/{porte}/usinages.pdf").headers["X-Tableau-Pages"] == "3"
    assert c.get(f"/pages/{porte}/usinages.pdf", params={"piece": "X9"}).status_code == 422
    assert main(["--db", url, "implantation", "usinages", "demo", "P1", "32", "--pdf", str(tmp_path / "g.pdf")]) == 0
    assert "gabarit de perçage PDF 1:1" in capsys.readouterr().out and (tmp_path / "g.pdf").read_bytes().startswith(b"%PDF")
