"""Renvois des interruptions en chaîne et en étoile, comme EPLAN (lot B9, E-07-017 et E-07-018) : sans source
d'étoile, les interruptions de même clé se renvoient par paires dans l'ordre des pages (1↔2, 3↔4…) ; une source
d'étoile liste toutes les autres, qui ne renvoient qu'à elle ; « afficher tous les renvois » liste toutes les autres."""

from __future__ import annotations

from tableau.db.depot_schemas import ajouter_interruption, calculer_schema, creer_page, pages, partenaires_interruption
from tableau.db.schemas import Interruption

from .test_schemas import DOC, projet  # noqa: F401  (fixture)


def _pages(session, projet, n=4):
    return [creer_page(session, projet, str(k), f"Page {k}", DOC) for k in range(1, n + 1)]


def _textes(sc, i):
    return [r.page for r in sc.renvois_interruption[i.id]]


def test_partenaires_purs():
    a, b, c = (Interruption(cle="L1", x=0, y=0) for _ in range(3))
    for k, i in enumerate((a, b, c)):
        i.id = k
    assert partenaires_interruption([a, b, c]) == {0: {1}, 1: {0}, 2: {1}}  # chaîne, le 3e renvoie au 2e
    b.source_etoile = True
    assert partenaires_interruption([a, b, c]) == {0: {1}, 1: {0, 2}, 2: {1}}
    b.source_etoile, a.tous_renvois = False, True
    assert partenaires_interruption([a, b, c]) == {0: {1, 2}, 1: {0}, 2: {1}}
    assert partenaires_interruption([a]) == {0: set()}


def test_chaine_par_defaut(session, projet):  # noqa: F811
    p1, p2, p3, p4 = _pages(session, projet)
    i1 = ajouter_interruption(session, p1, "L1", 380, 50, "droite")
    i2 = ajouter_interruption(session, p2, "L1", 20, 50)
    i3 = ajouter_interruption(session, p3, "L1", 380, 50, "droite")
    i4 = ajouter_interruption(session, p4, "L1", 20, 50)
    sc = calculer_schema(session, projet)
    assert [_textes(sc, i) for i in (i1, i2, i3, i4)] == [
        ["=A1+S01&EFS/2"], ["=A1+S01&EFS/1"], ["=A1+S01&EFS/4"], ["=A1+S01&EFS/3"]]
    assert not [c for c in sc.constats if c.regle.startswith("schema.interruption")]
    # La première flèche de la chaîne peut lister toutes les autres (« Alle Querverweise anzeigen »).
    i1.tous_renvois = True
    sc = calculer_schema(session, projet)
    assert len(_textes(sc, i1)) == 3 and _textes(sc, i2) == ["=A1+S01&EFS/1"]


def test_etoile_et_sources_multiples(session, projet):  # noqa: F811
    p1, p2, p3, _ = _pages(session, projet)
    src = ajouter_interruption(session, p1, "L1", 380, 50, "droite", source_etoile=True)
    a = ajouter_interruption(session, p2, "L1", 20, 50)
    b = ajouter_interruption(session, p3, "L1", 20, 50)
    sc = calculer_schema(session, projet)
    assert _textes(sc, src) == ["=A1+S01&EFS/2", "=A1+S01&EFS/3"]
    assert _textes(sc, a) == _textes(sc, b) == ["=A1+S01&EFS/1"]
    b.source_etoile = True  # deux sources : la première compte, le contrôle signale l'autre
    sc = calculer_schema(session, projet)
    assert _textes(sc, a) == ["=A1+S01&EFS/1"]
    assert [c.regle for c in sc.constats if c.regle.startswith("schema.interruption")] == ["schema.interruption_etoile"]


def test_seule_reste_orpheline(session, projet):  # noqa: F811
    (p1,) = _pages(session, projet, 1)
    i = ajouter_interruption(session, p1, "L9", 20, 50)
    sc = calculer_schema(session, projet)
    assert _textes(sc, i) == [] and [c.regle for c in sc.constats if c.regle == "schema.interruption"] == ["schema.interruption"]


def test_api_annulation_et_rendu(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session

    from .test_schemas import projet_demo

    with ouvrir_session(fabrique, "test") as s:
        p = projet_demo(s)
        pages = _pages(s, p, 3)
        s.commit()
        projet, ids = str(p.id), [str(x.id) for x in pages]
    c = TestClient(creer_app(url_base, acteur="DR", ecriture=True))
    c.headers.update({"X-Tableau-Annulable": "1"})
    i1 = c.post(f"/pages/{ids[0]}/interruptions", json={"cle": "L1", "x": 380, "y": 50, "direction": "droite",
                                                       "source_etoile": True}).json()["id"]
    i2 = c.post(f"/pages/{ids[1]}/interruptions", json={"cle": "L1", "x": 20, "y": 50}).json()["id"]
    i3 = c.post(f"/pages/{ids[2]}/interruptions", json={"cle": "L1", "x": 20, "y": 50}).json()["id"]
    svg = c.get(f"/pages/{ids[0]}.svg", params={"editeur": True}).text
    assert f'data-id="{i1}"' in svg and 'data-source-etoile="true"' in svg and 'data-cle="L1"' in svg
    assert "/2" in svg and "/3" in svg
    # Plus de source : chaîne, la page 3 renvoie à la page 2.
    assert c.patch(f"/interruptions/{i1}", json={"source_etoile": False}).status_code == 200
    svg3 = c.get(f"/pages/{ids[2]}.svg", params={"editeur": True}).text
    assert "/2" in svg3 and "/1" not in svg3
    assert c.patch(f"/interruptions/{i3}", json={"tous_renvois": True}).status_code == 200
    assert 'data-tous-renvois="true"' in c.get(f"/pages/{ids[2]}.svg", params={"editeur": True}).text
    # Annuler, rétablir.
    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    assert "data-tous-renvois" not in c.get(f"/pages/{ids[2]}.svg", params={"editeur": True}).text
    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    assert 'data-source-etoile="true"' in c.get(f"/pages/{ids[0]}.svg", params={"editeur": True}).text
    assert c.post(f"/projets/{projet}/retablir").status_code == 200
    assert "data-source-etoile" not in c.get(f"/pages/{ids[0]}.svg", params={"editeur": True}).text
    # Lecture seule : refus.
    assert TestClient(creer_app(url_base)).patch(f"/interruptions/{i2}", json={"source_etoile": True}).status_code == 403


def test_xml_aller_retour(session, projet):  # noqa: F811
    from tableau.db.depot_projets import projet_par_code
    from tableau.db.depot_xml import importer_xml
    from tableau.exports.xml_projet import exporter_xml

    p1, p2, _, _ = _pages(session, projet)
    ajouter_interruption(session, p1, "L1", 380, 50, "droite", source_etoile=True)
    ajouter_interruption(session, p2, "L1", 20, 50, tous_renvois=True)
    xml = exporter_xml(session, projet)
    assert b'source-etoile="true"' in xml and b'tous-renvois="true"' in xml
    importer_xml(session, xml, "COPIE")
    copie = projet_par_code(session, projet.profil, "COPIE")
    flags = sorted((i.source_etoile, i.tous_renvois) for pg in pages(session, copie) for i in pg.interruptions)
    assert flags == [(False, True), (True, False)]


def test_cli(tmp_path, capsys):
    from tableau.cli import main

    from .conftest import PROFIL_DEMO

    db = ["--db", f"sqlite:///{tmp_path / 'cli.db'}", "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    assert main([*db, "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert main([*db, "projet", "creer", "demo", "P1", "Projet un"]) == 0
    for n in ("1", "2", "3"):
        assert main([*db, "page", "ajouter", "demo", "P1", n, "--structure", "=A1+S01"]) == 0
    capsys.readouterr()
    assert main([*db, "liaisons", "interruption", "demo", "P1", "=A1+S01/1", "380", "50"]) == 1  # absente, sans --cle
    assert main([*db, "liaisons", "interruption", "demo", "P1", "=A1+S01/1", "380", "50", "--cle", "L1",
                 "--direction", "droite"]) == 0
    assert main([*db, "liaisons", "interruption", "demo", "P1", "=A1+S01/2", "20", "50", "--cle", "L1"]) == 0
    assert main([*db, "liaisons", "interruption", "demo", "P1", "=A1+S01/3", "20", "50", "--cle", "L1"]) == 0
    capsys.readouterr()
    assert main([*db, "liaisons", "interruption", "demo", "P1", "=A1+S01/1", "380", "50", "--etoile", "oui"]) == 0
    sortie = capsys.readouterr().out.splitlines()
    assert len(sortie) == 3 and "[source d'étoile]" in sortie[0] and "/2" in sortie[0] and "/3" in sortie[0]
    assert sortie[2].endswith("/1.8") or "/1." in sortie[2]
