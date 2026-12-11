"""Échanger source et cible d'une connexion (E-06-008), comme « Quelle und Ziel vertauschen » d'EPLAN : le sens est
gardé sur la connexion (point de définition de liaison `inverse`) et suivi partout où un bout compte (tracé routé et sa
clé, affectation de conducteur, liste de liaisons, XML, macros, instantané) ; API et ligne de commande."""

from __future__ import annotations

import pytest

from tableau.db.depot import ErreurDepot
from tableau.db.depot_liaisons import echanger_source_cible
from tableau.db.depot_schemas import calculer_schema, creer_page, definir_liaison

from .test_liaisons_coupure import X3, X4, _page
from .test_schemas import DOC, _fonction, projet_demo


@pytest.fixture
def projet(session):
    return projet_demo(session)


def _connexion(session, projet, *bouts):
    return next(c for c in calculer_schema(session, projet).resultat.connexions if {c.a.designation, c.b.designation} == set(bouts))


def test_echanger_source_et_cible(session, projet):
    page = _page(session, projet)
    assert _connexion(session, projet, X3, X4).cle == (X3, X4)
    c = echanger_source_cible(session, projet, X3, X4)
    assert c.cle == (X4, X3) and _connexion(session, projet, X3, X4).cle == (X4, X3)
    (d,) = page.definitions_liaison
    assert d.inverse and not d.automatique and (d.x, d.y) == (150, 60)  # au tiers du tronçon, depuis -X1:3
    # Échanger à nouveau : retour au sens calculé, le point qui ne porte plus rien est retiré.
    assert echanger_source_cible(session, projet, "-X1:4", "-X1:3").cle == (X3, X4)
    assert page.definitions_liaison == []
    # Un point manuel déjà là (numéro) porte le sens ; il reste, avec son numéro, quand on revient.
    w = definir_liaison(session, page, 150, 70, numero="W7")
    echanger_source_cible(session, projet, X3, X4)
    assert page.definitions_liaison == [w] and w.inverse
    c = _connexion(session, projet, X3, X4)
    assert c.cle == (X4, X3) and c.numero == "W7"
    echanger_source_cible(session, projet, X3, X4)
    assert page.definitions_liaison == [w] and not w.inverse and w.numero == "W7"
    with pytest.raises(ErreurDepot, match="aucune connexion"):
        echanger_source_cible(session, projet, X3, "-X1:1")


def test_echanger_suit_les_bouts(session, projet):
    """Tracé routé imposé (clé et parcours) et texte d'une affectation de conducteur suivent le nouveau sens."""
    from tableau.db.projets import AffectationConducteur
    from tableau.db.schemas import TraceRoutage

    _page(session, projet)
    t = TraceRoutage(projet=projet, cle=f"{X3}|{X4}", passages=["G1", "C2"], porteurs=["G1", None],
                     points=[[0, 0, 0, {"aligne_depart": [1, 0, 0]}], [5, 5, 0, {"aligne": [0, 1, 0]}],
                             [9, 9, 0, {"aligne_arrivee": [0, 0, 1]}]])
    autre = TraceRoutage(projet=projet, cle="=A1+S01-K1:A1|=A1+S01-X1:1", passages=["G1"])
    f = _fonction(projet, "-K1", "bobine")
    a = AffectationConducteur(conducteur=f, point_a_id=f.points[0].id, point_b_id=f.points[1].id, texte=f"{X3} → {X4}")
    session.add_all([t, autre, a])
    session.flush()
    echanger_source_cible(session, projet, X3, X4)
    assert t.cle == f"{X4}|{X3}" and t.passages == ["C2", "G1"] and t.porteurs == [None, "G1"]
    assert t.points == [[9, 9, 0, {"aligne_depart": [-0.0, -0.0, -1.0]}], [5, 5, 0, {"aligne": [-0.0, -1.0, -0.0]}],
                        [0, 0, 0, {"aligne_arrivee": [-1.0, -0.0, -0.0]}]]
    assert autre.cle == "=A1+S01-K1:A1|=A1+S01-X1:1" and autre.passages == ["G1"]
    assert a.texte == f"{X4} → {X3}"


def test_echanger_xml_macro_instantane_rendu(session, projet):
    from tableau.db.depot_presse_papiers import coller, extraire
    from tableau.db.depot_projets import projet_par_code
    from tableau.db.depot_schemas import page_par_nom
    from tableau.db.depot_xml import importer_xml
    from tableau.db.instantane import instantane
    from tableau.exports.xml_projet import exporter_xml
    from tableau.schemas.rendu import rendre_page

    page = _page(session, projet)
    echanger_source_cible(session, projet, X3, X4)
    xml = exporter_xml(session, projet)
    assert b'inverse="true"' in xml
    importer_xml(session, xml, "COPIE")
    copie = projet_par_code(session, projet.profil, "COPIE")
    assert _connexion(session, copie, X3, X4).cle == (X4, X3)
    assert [d.inverse for d in page_par_nom(session, copie, "=A1+S01&EFS/30").definitions_liaison] == [True]
    pages = instantane(session, projet)["pages"]
    assert any(x.endswith("/inverse") for p in pages.values() for x in p.get("definitions_liaison", []))
    extrait = extraire(session, page, [x.id for x in page.placements] + [d.id for d in page.definitions_liaison])
    assert extrait["macro"]["variantes"][0]["definitions_liaison"][0]["inverse"] is True
    autre = creer_page(session, projet, "31", "Copie", DOC)
    coller(session, autre, extrait, 50, 40)
    assert [d.inverse for d in autre.definitions_liaison] == [True]
    sc = calculer_schema(session, projet)
    svg = rendre_page(page, sc, editeur=True)
    assert 'data-inverse="true"' in svg and "⇄" in svg
    assert f'data-connexions="[[&quot;{X4}&quot;, &quot;{X3}&quot;]]"' in svg
    assert "⇄" not in rendre_page(page, sc)  # à l'impression : rien


def test_echanger_api(fabrique):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session

    with ouvrir_session(fabrique, "test") as s:
        projet = projet_demo(s)
        _page(s, projet)
        s.commit()
        ident = str(projet.id)
    url = fabrique.kw["bind"].url.render_as_string(hide_password=False)
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    c.headers.update({"X-Tableau-Annulable": "1"})
    r = c.post(f"/projets/{ident}/connexions/echanger", json={"connexions": [[X3, X4]]})
    assert r.status_code == 200, r.text
    assert r.json() == {"connexions": [{"de": X4, "vers": X3}]}
    assert any((x["de"], x["vers"]) == (X4, X3) for x in c.get(f"/projets/{ident}/connexions").json())
    assert c.post(f"/projets/{ident}/annuler").status_code == 200
    assert any((x["de"], x["vers"]) == (X3, X4) for x in c.get(f"/projets/{ident}/connexions").json())
    assert c.post(f"/projets/{ident}/connexions/echanger", json={"connexions": [[X3, "-X1:1"]]}).status_code == 422
    assert c.post(f"/projets/{ident}/connexions/echanger", json={}).status_code == 422


def test_echanger_cli(tmp_path, capsys):
    from tableau.cli import main
    from tableau.db.base import creer_moteur, fabrique_sessions, ouvrir_session

    url = f"sqlite:///{tmp_path / 'cli.db'}"
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    with ouvrir_session(fabrique_sessions(creer_moteur(url)), "test") as s:
        _page(s, projet_demo(s))
        s.commit()
    capsys.readouterr()
    assert main([*db, "liaisons", "echanger", "demo", "P1", "--", "-X1:3", "-X1:4"]) == 0
    assert f"connexion {X4} → {X3}" in capsys.readouterr().out
