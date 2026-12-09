"""Lot V5-4, articles, rapports et projet, comme EPLAN : numérotation des positions de la nomenclature
(« Positionsnummerierung », E-13-085), pages de rapport dans la langue de sortie du PDF (E-21-050), critère « modèle
de fonction » du filtre de la gestion des articles (E-13-145). Noyau, API, CLI, éditeur ; SQLite et PostgreSQL
(`url_base`)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from tableau.api import creer_app
from tableau.cli import main
from tableau.db.base import ouvrir_session
from tableau.db.depot import ErreurDepot
from tableau.db.depot_projets import ajouter_appareil
from tableau.db.nomenclature import ReglagePositions, calculer, effacer_positions, numeroter_positions

from .test_atelier import EDITEUR
from .test_schemas import S01, projet_demo

RELAIS = "volta:RL-24-1W"
BORNE = "acme:TB-2.5-GR"


def _projet(session):
    """P1 de démonstration (-G1, -K1, -X1 à quatre bornes sous =A1+S01), plus -K2 (même relais, +S01) et -K3 (même
    relais, +S02)."""
    p = projet_demo(session)
    ajouter_appareil(session, p, identifiant="-K2", structure=S01, article=RELAIS)
    ajouter_appareil(session, p, identifiant="-K3", structure="=A1+S02", article=RELAIS)
    session.flush()
    return p


def _numeros(session, p, **kw) -> dict[str, set[int]]:
    """Article → numéros de position de ses lignes."""
    out: dict[str, set[int]] = {}
    for l in calculer(session, p, **kw).lignes:
        out.setdefault(l.article, set()).add(l.numero_position)
    return out


def _par_repere(session, p, article=RELAIS) -> dict[str, int]:
    return {f"{l.structure}{l.repere}" if not l.repere.startswith(l.structure) else l.repere: l.numero_position
            for l in calculer(session, p).lignes if l.article == article}


# --- noyau -----------------------------------------------------------------------------------------------------------


def test_numerotation_calculee_par_defaut(session):
    p = _projet(session)
    n = _numeros(session, p)
    assert all(len(v) == 1 for v in n.values())  # même numéro pour un même article
    assert sorted(x for v in n.values() for x in v) == list(range(1, len(n) + 1))


def test_depart_pas_apercu_et_enregistrement(session):
    p = _projet(session)
    r = numeroter_positions(session, p, ReglagePositions(depart=10, pas=10), simuler=True)
    assert r.simule and p.positions is None  # aperçu : rien n'est écrit
    assert sorted(x["apres"] for x in r.positions) == [10 * k for k in range(1, len(r.positions) + 1)]
    relais = next(x for x in r.positions if x["article"] == RELAIS)
    assert {"=A1+S01-K1", "=A1+S01-K2", "=A1+S02-K3"} <= set(relais["reperes"]) and relais["avant"] is not None
    numeroter_positions(session, p, ReglagePositions(depart=10, pas=10))
    assert p.positions["depart"] == 10 and p.positions["numeros"]
    n = _numeros(session, p)
    assert all(len(v) == 1 for v in n.values()) and min(x for v in n.values() for x in v) == 10
    # Regroupée : chaque ligne garde le numéro enregistré de son article.
    regroupe = {l.article: l.numero_position for l in calculer(session, p, regrouper=True).lignes}
    assert all(regroupe[a] in v for a, v in n.items())


def test_un_numero_par_position_et_reprise_par_lieu(session):
    p = _projet(session)
    numeroter_positions(session, p, ReglagePositions(identiques=False))
    k = _par_repere(session, p)
    assert len(set(k.values())) == 3  # -K1, -K2, -K3 : trois numéros
    numeroter_positions(session, p, ReglagePositions(reprise="+"))
    k = _par_repere(session, p)
    assert k["=A1+S01-K1"] == k["=A1+S01-K2"]
    assert k["=A1+S02-K3"] == 1  # la numérotation repart à +S02, où le relais est seul


def test_manquants_saisie_et_effacer(session):
    p = _projet(session)
    numeroter_positions(session, p, ReglagePositions(depart=5))
    avant = _numeros(session, p)
    plus_grand = max(x for v in avant.values() for x in v)
    # Un nouvel article reçoit, au calcul, le premier numéro libre (ici après les autres) ; les autres ne bougent pas.
    ajouter_appareil(session, p, identifiant="-Q1", structure=S01, article="volta:MCB-C10-1P")
    session.flush()
    apres = _numeros(session, p)
    assert apres["volta:MCB-C10-1P"] == {plus_grand + 1}
    assert all(apres[a] == v for a, v in avant.items())
    # « Seulement les positions sans numéro » garde les numéros enregistrés ; une saisie l'emporte.
    r = numeroter_positions(session, p, ReglagePositions(depart=5), mode="manquants", simuler=True)
    assert all(x["avant"] == x["apres"] for x in r.positions)
    cle = next(x["cle"] for x in r.positions if x["article"] == RELAIS)
    numeroter_positions(session, p, ReglagePositions(depart=5), numeros={cle: "99"})
    assert _numeros(session, p)[RELAIS] == {99}
    effacer_positions(session, p)
    assert p.positions is None and _numeros(session, p)[RELAIS] != {99}


def test_positions_dans_le_xml_du_projet(session):
    from sqlalchemy import select

    from tableau.db.depot_xml import importer_xml
    from tableau.db.projets import Projet
    from tableau.exports.xml_projet import exporter_xml

    p = _projet(session)
    numeroter_positions(session, p, ReglagePositions(depart=7, reprise="+"))
    importer_xml(session, exporter_xml(session, p), code="P2")
    copie = session.scalar(select(Projet).where(Projet.code == "P2"))
    assert copie.positions == p.positions


def test_refus(session):
    p = _projet(session)
    for kw in ({"pas": 0}, {"depart": -1}, {"reprise": "page"}):
        with pytest.raises(ErreurDepot):
            ReglagePositions(**kw)
    with pytest.raises(ErreurDepot, match="inconnue"):
        numeroter_positions(session, p, numeros={"|zz:inconnu": 3})
    with pytest.raises(ErreurDepot):
        numeroter_positions(session, p, numeros={f"|{RELAIS}": "x"})
    with pytest.raises(ErreurDepot):
        numeroter_positions(session, p, mode="certains")


# --- API, CLI, annulation ----------------------------------------------------------------------------------------------


@pytest.fixture
def base_v54(fabrique, url_base):
    with ouvrir_session(fabrique, "ancien") as s:
        p = _projet(s)
        s.commit()
        return url_base, str(p.id)


def test_api_positions_et_annulation(base_v54):
    url, ident = base_v54
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    assert c.get(f"/projets/{ident}/positions").json() == {"depart": 1, "pas": 1, "identiques": True, "reprise": "aucune",
                                                            "enregistres": 0}
    r = c.post(f"/projets/{ident}/numeroter-positions", json={"depart": 100, "pas": 5, "simuler": True})
    assert r.status_code == 200, r.text
    assert r.json()["simule"] and r.json()["changements"] == len(r.json()["positions"])
    assert c.get(f"/projets/{ident}/positions").json()["enregistres"] == 0
    an = {"X-Tableau-Annulable": "1"}
    r = c.post(f"/projets/{ident}/numeroter-positions", json={"depart": 100, "pas": 5}, headers=an)
    assert r.status_code == 200, r.text
    lignes = c.get("/profils/demo/projets/P1/nomenclature").json()["lignes"]
    assert min(x["numero_position"] for x in lignes) == 100
    assert c.get(f"/projets/{ident}/positions").json()["depart"] == 100
    assert c.post(f"/projets/{ident}/annuler", json={}, headers=an).status_code == 200
    assert c.get(f"/projets/{ident}/positions").json()["enregistres"] == 0
    assert c.post(f"/projets/{ident}/numeroter-positions", json={"pas": 0}).status_code == 422
    assert c.post(f"/projets/{ident}/numeroter-positions", json={"reprise": "x"}).status_code == 422
    c.post(f"/projets/{ident}/numeroter-positions", json={})
    assert c.delete(f"/projets/{ident}/positions").json()["enregistres"] == 0
    # Lecture seule : refusé.
    lecteur = TestClient(creer_app(url, acteur="DR"))
    assert lecteur.post(f"/projets/{ident}/numeroter-positions", json={}).status_code in (403, 405)


def test_cli_positions(base_v54, capsys):
    url, _ = base_v54
    base = ["--db", url, "--acteur", "DR"]
    assert main([*base, "positions", "demo", "P1", "--depart", "10", "--pas", "10", "--simuler"]) == 0
    sortie = capsys.readouterr().out
    assert "→ 10" in sortie and "rien n'est écrit" in sortie and RELAIS in sortie
    assert main([*base, "positions", "demo", "P1", "--reprise", "+", "--par-position"]) == 0
    assert "numérotée" in capsys.readouterr().out
    assert main([*base, "positions", "demo", "P1", "--reglage"]) == 0
    assert "reprise : +" in capsys.readouterr().out
    assert main([*base, "positions", "demo", "P1", "--par-position", "--reprise", "+", "--numero", f"=A1+S01-K1|{RELAIS}=42"]) == 0
    assert main([*base, "nomenclature", "demo", "P1"]) == 0
    assert " 42  " in capsys.readouterr().out
    assert main([*base, "positions", "demo", "P1", "--effacer"]) == 0
    assert "effacés" in capsys.readouterr().out
    assert main([*base, "positions", "demo", "P1", "--pas", "0"]) == 1


# --- rapports dans la langue de sortie du PDF (E-21-050) -------------------------------------------------------------


def test_rapport_dans_la_langue_de_sortie(session):
    from tableau.db.depot_rapports import ajouter_rapport, generer
    from tableau.db.depot_schemas import calculer_schema, nom_page
    from tableau.db.projets import LANGUE_SORTIE
    from tableau.exports.pdf import _rapports_dans_la_langue

    p = _projet(session)
    r = ajouter_rapport(session, p, "nomenclature", "90")
    pages = generer(session, r)
    assert pages and set(pages[0].nom) >= {"fr", "de"}  # nom de la page dans chaque langue du projet
    avant = [dict(x.contenu) for x in pages]
    sc = calculer_schema(session, p)
    jeton = LANGUE_SORTIE.set("de")
    try:
        _rapports_dans_la_langue(session, p, sc, {x.id for x in pages})
    finally:
        LANGUE_SORTIE.reset(jeton)
    assert set(sc.rapports_sortie) == {x.id for x in pages}
    de = sc.rapports_sortie[pages[0].id]
    assert de["titre"] == pages[0].nom["de"] and de["titre"] != avant[0]["titre"]
    assert [dict(x.contenu) for x in pages] == avant  # rien n'est écrit
    assert nom_page(pages[0])  # page toujours lisible
    # Rapport figé : il garde son contenu.
    r.fige = True
    sc2 = calculer_schema(session, p)
    jeton = LANGUE_SORTIE.set("de")
    try:
        _rapports_dans_la_langue(session, p, sc2, {x.id for x in pages})
    finally:
        LANGUE_SORTIE.reset(jeton)
    assert sc2.rapports_sortie == {}



def test_entetes_et_type_de_page_dans_la_langue_de_sortie(session):
    """Recette n° 7 : en-têtes de colonne, libellés d'en-tête et type de page du sommaire dans la langue de sortie."""
    from tableau.db.depot_rapports import ajouter_rapport, calculer, generer
    from tableau.db.projets import LANGUE_SORTIE

    p = _projet(session)
    nomenclature = ajouter_rapport(session, p, "nomenclature", "90")
    generer(session, nomenclature)
    sommaire = ajouter_rapport(session, p, "sommaire", "91")
    generer(session, sommaire)
    fr = calculer(session, nomenclature)[0]
    assert fr["colonnes"][0]["entete"] == "Repère" and fr["entete"][0][0] == "Projet"
    jeton = LANGUE_SORTIE.set("de")
    try:
        de, som = calculer(session, nomenclature)[0], calculer(session, sommaire)[0]
    finally:
        LANGUE_SORTIE.reset(jeton)
    assert de["colonnes"][0]["entete"] == "BMK" and de["entete"][0][0] == "Projekt"
    assert [c["entete"] for c in som["colonnes"]] == ["Seite", "Titel", "Typ", "Geändert am"]
    assert {ligne[2] for ligne in som["lignes"]} >= {"Auswertung"}
    assert "rapport" not in {ligne[2] for ligne in som["lignes"]}


def test_deux_points_de_l_entete_selon_la_langue():
    from types import SimpleNamespace

    from tableau.schemas.rendu import _rapport

    c = SimpleNamespace(x0=0, x1=400, y0=0, y_cartouche=250)
    contenu = {"titre": "Stückliste", "entete": [["Projekt", "DEMO"]], "colonnes": [], "lignes": [], "hauteur_ligne": 5,
               "taille_texte": 2.5}
    assert "Projekt:<" in _rapport(contenu, c, "de") and "Projekt :<" not in _rapport(contenu, c, "de")
    assert "Projekt :<" in _rapport(contenu, c, "fr")


def test_pdf_rapport_en_allemand(session):
    import io

    pypdf = pytest.importorskip("pypdf")
    pytest.importorskip("cairosvg")
    from tableau.db.depot_rapports import ajouter_rapport, generer
    from tableau.exports.pdf import exporter_pdf

    p = _projet(session)
    pages = generer(session, ajouter_rapport(session, p, "nomenclature", "90"))
    noms = [x.numero for x in pages]

    def texte(b):
        return " ".join(x.extract_text() for x in pypdf.PdfReader(io.BytesIO(b)).pages)

    fr, de = texte(exporter_pdf(session, p, noms=noms)), texte(exporter_pdf(session, p, noms=noms, langue="de"))
    assert pages[0].nom["fr"] in fr and pages[0].nom["de"] in de and pages[0].nom["fr"] not in de


# --- filtre « modèle de fonction » de la gestion des articles (E-13-145) ------------------------------------------------


def test_filtre_modele_de_fonction():
    from types import SimpleNamespace

    from tableau.db.depot_bibliotheque import filtre_proprietes

    def article(*fonctions):
        return SimpleNamespace(fonctions=[SimpleNamespace(definition=SimpleNamespace(code=c, libelle={"fr": l}), nom=n)
                                          for c, l, n in fonctions], attributs={})

    relais = article(("bobine", "Bobine", "bobine"), ("contact_no", "Contact NO", "11-14"))
    borne = article(("borne", "Borne", "borne"))
    f = filtre_proprietes("fonction=contact_no")
    assert f(relais) and not f(borne)
    assert filtre_proprietes("fonction~bobine")(relais) and not filtre_proprietes("fonction!=bobine")(relais)
    assert filtre_proprietes("fonction!=bobine")(borne)


# --- éditeur -------------------------------------------------------------------------------------------------------


def test_editeur_positions_et_schemas_de_filtre():
    editeur = (EDITEUR / "editeur.js").read_text(encoding="utf-8")
    for x in ("numeroter_positions", "/numeroter-positions`", "a_numeroter_positions", "positions_appliquees"):
        assert x in editeur, x
    atelier = (EDITEUR / "atelier.js").read_text(encoding="utf-8")
    for x in ("schemas_filtre", "enregistrer_schema", "at-schema-filtre"):
        assert x in atelier, x
