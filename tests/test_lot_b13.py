"""Lot B13 : portée du contrôle (pages, structure), rattachement des constats à leurs pages et à leur appareil
(liste limitée à la sélection dans l'éditeur), langue de sortie du PDF."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from tableau.api import creer_app
from tableau.cli import main
from tableau.db.base import ouvrir_session
from tableau.db.controles import PorteeConstats, controler_projet, pages_de_portee
from tableau.db.depot import ErreurDepot
from tableau.db.depot_projets import ajouter_appareil
from tableau.db.depot_schemas import creer_page, placer

from .test_schemas import DOC, S01, _fonction, projet_demo


def _preparer(session):
    """-K1 en double (erreur `reperage.doublon` sur =A1+S01-K1), sa bobine posée page 21 ; page 22 sous +S02."""
    p = projet_demo(session)
    ajouter_appareil(session, p, identifiant="-K1", structure=S01)
    p21 = creer_page(session, p, "21", "Relais", DOC)
    p22 = creer_page(session, p, "22", "Autre", "=A1+S02&EFS")
    placer(session, p21, _fonction(p, "-K1", nom="bobine"), 100, 80)
    session.flush()
    return p, p21, p22


def test_portee_par_pages(session):
    p, p21, p22 = _preparer(session)
    tous = controler_projet(session, p)
    doublon = next(c for c in tous if c.regle == "reperage.doublon")
    portee = PorteeConstats(session, p)
    assert portee.pages(doublon) == {p21.id} and portee.appareil(doublon.objet) == "=A1+S01-K1"
    assert portee.appareil("=A1+S01-K1:A1") == "=A1+S01-K1" and portee.appareil("=A1+S01-K10") is None
    assert portee.page("=A1+S01&EFS/21") == p21.id and portee.page("=A1+S01&EFS/21.3") == p21.id
    assert portee.page("=A1+S01&EFS/2") is None
    sur21 = controler_projet(session, p, pages=[p21])
    assert doublon in sur21 and len(sur21) < len(tous)
    assert all(portee.pages(c) & {p21.id} for c in sur21)  # rien du projet entier ni d'un appareil non posé
    assert not any(c.regle == "reperage.doublon" for c in controler_projet(session, p, pages=[p22]))
    assert controler_projet(session, p, pages=[]) == []


def test_pages_de_portee(session):
    p, p21, p22 = _preparer(session)
    assert [x.id for x in pages_de_portee(session, p, "+S02")] == [p22.id]
    assert [x.id for x in pages_de_portee(session, p, "=A1")] == [p21.id, p22.id]
    assert [x.id for x in pages_de_portee(session, p, None, ["21"])] == [p21.id]
    assert [x.id for x in pages_de_portee(session, p, "+S02", ["21"])] == []
    with pytest.raises(ErreurDepot):
        pages_de_portee(session, p, None, ["99"])


@pytest.fixture
def base_b13(fabrique, url_base):
    with ouvrir_session(fabrique, "ancien") as s:
        p, p21, _ = _preparer(s)
        s.commit()
        return url_base, str(p.id), str(p21.id)


def test_cli_portee(base_b13, capsys):
    url, _, _ = base_b13
    db = ["--db", url]
    assert main([*db, "projet", "controler", "demo", "P1", "--page", "21"]) == 1
    sortie = capsys.readouterr().out
    assert "reperage.doublon" in sortie and "portée : 1 page(s) (=A1+S01&EFS/21)" in sortie
    assert main([*db, "projet", "controler", "demo", "P1", "--structure", "+S02"]) == 0
    sortie = capsys.readouterr().out
    assert "reperage.doublon" not in sortie and "=A1+S02&EFS/22" in sortie
    assert main([*db, "projet", "controler", "demo", "P1", "--page", "99"]) != 0


def test_api_portee(base_b13):
    url, projet, p21 = base_b13
    c = TestClient(creer_app(url))
    tous = c.get("/profils/demo/projets/P1/controles").json()
    d = next(x for x in tous if x["regle"] == "reperage.doublon")
    assert d["pages"] == [p21] and d["appareil"] == "=A1+S01-K1"
    sur21 = c.get("/profils/demo/projets/P1/controles", params={"page": "=A1+S01&EFS/21"}).json()
    assert any(x["regle"] == "reperage.doublon" for x in sur21) and all(p21 in x["pages"] for x in sur21)
    s02 = c.get("/profils/demo/projets/P1/controles", params={"structure": "+S02"}).json()
    assert not any(x["regle"] == "reperage.doublon" for x in s02)
    assert c.get("/profils/demo/projets/P1/controles", params={"page": "99"}).status_code == 422
    schema = c.get(f"/projets/{projet}/schema").json()
    assert all("pages" in x and "appareil" in x for x in schema["constats"])
    g1 = next(x for x in schema["constats"] if x["regle"] == "schema.non_represente" and x["objet"] == "=A1+S01-G1")
    assert g1["pages"] == [] and g1["appareil"] == "=A1+S01-G1"  # représenté nulle part : d'aucune page
    assert all(x["pages"] == [p21] for x in schema["constats"] if x["appareil"] == "=A1+S01-K1")


# --- éditeur : portée et « Limiter à la sélection » (E-15-014, E-15-023) -------------------------------------------


def test_editeur_liste_dans_la_portee_et_la_selection():
    from .test_ui_contextuels_accueil import NODE, _fonction, _js, _node

    if NODE is None:
        pytest.skip("node absent")
    js = _js()
    script = "".join(_fonction(js, n) for n in ("porteeControles", "selectionControles", "cleSelectionControles",
                                                "constatsDansLaPortee")) + """
const etat = { projet: "P", page: "p1", selection: null, selectionPlus: [], selNav: {},
               schema: { appareils: [{ id: "a1", repere: "=A1-K1" }, { id: "a2", repere: "=A1-K2" }] } };
let coche = false, choisies = new Set();
const $ = () => ({ checked: coche });
const selectionCourante = () => (etat.selection ? [etat.selection] : []);
const trouverRepresentation = (id) => (id === "pl1" ? { ap: { repere: "=A1-K1" } } : null);
const pagesChoisies = () => choisies;
const C = [{ objet: "=A1-K1", appareil: "=A1-K1", pages: ["p1"] }, { objet: "=A1-K2", appareil: "=A1-K2", pages: ["p2"] },
           { objet: "=A1/2", appareil: null, pages: ["p2"] }, { objet: "P", appareil: null, pages: [] }];
const o = (l) => l.map((c) => c.objet).join(",");
const r = {};
r.tout = o(constatsDansLaPortee(C));
etat.porteeControles = { projet: "P", pages: ["p2"], libelle: "=A1/2" };
r.portee = o(constatsDansLaPortee(C));
etat.porteeControles = { projet: "AUTRE", pages: ["p2"] };
r.autre_projet = o(constatsDansLaPortee(C));
etat.porteeControles = null;
coche = true;
r.page_ouverte = o(constatsDansLaPortee(C));
choisies = new Set(["p2"]);
r.pages_choisies = o(constatsDansLaPortee(C));
etat.selNav.appareils = new Set(["a2"]);
r.navigateur = o(constatsDansLaPortee(C));
etat.selection = { id: "pl1", type: "placement" };
r.page = o(constatsDansLaPortee(C));
r.cle = etat.cleSelectionControles;
console.log(JSON.stringify(r));"""
    r = _node(script)
    assert r["tout"] == "=A1-K1,=A1-K2,=A1/2,P" and r["autre_projet"] == r["tout"]
    assert r["portee"] == "=A1-K2,=A1/2"
    assert r["page_ouverte"] == "=A1-K1" and r["pages_choisies"] == "=A1-K2,=A1/2"
    assert r["navigateur"] == "=A1-K2" and r["page"] == "=A1-K1" and r["cle"] == "r:=A1-K1"


# --- langue de sortie du PDF (E-21-050) ------------------------------------------------------------------------------


def _texte_bilingue(session):
    from tableau.db.depot_schemas import ajouter_objet

    p, p21, _ = _preparer(session)
    ajouter_objet(session, p21, "texte", 60, 60, "Moteur principal", textes={"fr": "Moteur principal", "de": "Hauptmotor"})
    session.flush()
    return p, p21


def test_rendu_dans_la_langue_de_sortie(session):
    from tableau.db.depot_schemas import calculer_schema
    from tableau.db.projets import LANGUE_SORTIE
    from tableau.schemas.rendu import rendre_page

    p, p21 = _texte_bilingue(session)
    sc = calculer_schema(session, p)
    assert "Moteur principal" in rendre_page(p21, sc) and p.langue_sortie == "fr"
    jeton = LANGUE_SORTIE.set("de")
    try:
        assert p.langue_sortie == "de"
        svg = rendre_page(p21, sc)
    finally:
        LANGUE_SORTIE.reset(jeton)
    assert "Hauptmotor" in svg and "Moteur principal" not in svg
    assert p.langue_sortie == "fr"


def test_pdf_langue(session):
    import io

    pypdf = pytest.importorskip("pypdf")
    pytest.importorskip("cairosvg")
    from tableau.exports.pdf import exporter_pdf, nom_fichier_pdf

    p, _ = _texte_bilingue(session)

    def texte(b):
        return " ".join(x.extract_text() for x in pypdf.PdfReader(io.BytesIO(b)).pages)

    assert "Moteur principal" in texte(exporter_pdf(session, p, noms=["21"]))
    de = texte(exporter_pdf(session, p, noms=["21"], langue="de"))
    assert "Hauptmotor" in de and "Moteur principal" not in de
    assert "Moteur principal" in texte(exporter_pdf(session, p, noms=["21"], langue="fr"))
    with pytest.raises(ErreurDepot, match="xx"):
        exporter_pdf(session, p, langue="xx")
    assert nom_fichier_pdf(p, None, "de") == "P1-de.pdf" and nom_fichier_pdf(p, None, "fr") == "P1.pdf"


def test_api_cli_pdf_langue(fabrique, url_base, tmp_path):
    pytest.importorskip("cairosvg")
    with ouvrir_session(fabrique, "ancien") as s:
        p, _ = _texte_bilingue(s)
        s.commit()
        ident = str(p.id)
    c = TestClient(creer_app(url_base))
    r = c.get(f"/projets/{ident}/pdf", params={"langue": "de", "page": "=A1+S01&EFS/21"})
    assert r.status_code == 200 and "P1-de.pdf" in r.headers["content-disposition"]
    assert c.get(f"/projets/{ident}/pdf", params={"langue": "xx"}).status_code in (400, 422)
    langues = c.get(f"/projets/{ident}/schema").json()["projet"]["langues"]
    assert langues[0] == "fr" and "de" in langues
    assert main(["--db", url_base, "pdf", "demo", "P1", "--langue", "de", "--page", "=A1+S01&EFS/21",
                 "--sortie", str(tmp_path)]) == 0
    assert (tmp_path / "P1-de.pdf").exists()
