"""Point de coupure (E-06-003), comme le « Unterbrechungspunkt » d'EPLAN : posé sur une liaison de l'autoconnecting, il
la supprime et empêche l'autoconnecting de relier à nouveau ces deux points ; il ne s'imprime pas. Graphe, dépôt,
rendu, presse-papiers et macros, XML, instantané, annulation, API et ligne de commande."""

from __future__ import annotations

import pytest

from tableau.db.depot import ErreurDepot
from tableau.db.depot_schemas import calculer_schema, couper_liaison, creer_page, deplacer, dessiner_liaison, placer, supprimer
from tableau.schemas.autoconnexion import PointGraphique, relier

from .test_schemas import DOC, _fonction, projet_demo

X3, X4 = "=A1+S01-X1:3", "=A1+S01-X1:4"


@pytest.fixture
def projet(session):
    return projet_demo(session)


def _page(session, projet):
    """-X1:3 (150, 40)/(150, 50) et -X1:4 (150, 80)/(150, 90) : l'autoconnecting relie -X1:3 (bas) à -X1:4 (haut)."""
    page = creer_page(session, projet, "30", "Coupure", DOC)
    placer(session, page, _fonction(projet, "-X1", designation="3"), 147.5, 40)
    placer(session, page, _fonction(projet, "-X1", designation="4"), 147.5, 80)
    return page


def _cles(session, projet):
    return {c.cle for c in calculer_schema(session, projet).resultat.connexions}


def test_relier_avec_coupure():
    points = [PointGraphique("a", 0, 10, "droite"), PointGraphique("b", 20, 10, "gauche"),
              PointGraphique("c", 5, 0, "bas"), PointGraphique("d", 5, 30, "haut")]
    assert len(relier(points)) == 2
    assert [(s.a, s.b) for s in relier(points, [(10, 10)])] == [("c", "d")]
    assert len(relier(points, [(0, 10)])) == 2  # sur un bout : rien n'est coupé
    assert len(relier(points, [(10, 11)])) == 2  # à côté de la liaison
    assert relier(points, [(10, 10), (5, 20)]) == []


def test_couper_supprime_la_connexion(session, projet):
    page = _page(session, projet)
    assert (X3, X4) in _cles(session, projet)
    k = couper_liaison(session, page, 150.2, 65)
    assert (k.x, k.y) == (150, 65) and page.coupures == [k]
    assert (X3, X4) not in _cles(session, projet)
    # Une seconde coupure sur la même liaison : elle n'existe plus, refusé ; hors liaison ou sur un bout : refusé.
    for x, y in ((150, 70), (120, 65), (150, 50)):
        with pytest.raises(ErreurDepot, match="point de coupure"):
            couper_liaison(session, page, x, y)
    # Déplacé le long de la liaison : toujours coupée ; hors d'elle : refusé.
    deplacer(session, k, 150, 60)
    assert (k.x, k.y) == (150, 60) and (X3, X4) not in _cles(session, projet)
    with pytest.raises(ErreurDepot, match="point de coupure"):
        deplacer(session, k, 170, 60)
    # Retiré : l'autoconnecting relie à nouveau.
    supprimer(session, k)
    assert (X3, X4) in _cles(session, projet)


def test_ligne_dessinee_non_coupee(session, projet):
    """Une ligne de liaison dessinée relie toujours ses deux bouts : la coupure ne vise que l'autoconnecting."""
    page = _page(session, projet)
    couper_liaison(session, page, 150, 65)
    with pytest.raises(ErreurDepot, match="point de coupure"):
        couper_liaison(session, page, 150, 66)
    dessiner_liaison(session, page, 150, 50, 150, 80)
    assert (X3, X4) in _cles(session, projet)


def test_rendu_ecran_seulement(session, projet):
    from tableau.db.depot_schemas import calculer_schema
    from tableau.schemas.rendu import rendre_page

    page = _page(session, projet)
    k = couper_liaison(session, page, 150, 65)
    sc = calculer_schema(session, projet)
    assert f'data-type="coupure" data-id="{k.id}"' in rendre_page(page, sc, editeur=True)
    assert 'data-type="coupure"' not in rendre_page(page, sc)  # PDF, DXF : rien d'imprimé


def test_presse_papiers_et_macro(session, projet):
    from tableau.db.depot_macros import creer_macro
    from tableau.db.depot_presse_papiers import coller, extraire

    page = _page(session, projet)
    k = couper_liaison(session, page, 150, 65)
    ids = [pl.id for pl in page.placements] + [k.id]
    extrait = extraire(session, page, ids)
    assert extrait["macro"]["variantes"][0]["coupures"] == [{"x": 2.5, "y": 25}]
    autre = creer_page(session, projet, "31", "Copie", DOC)
    coller(session, autre, extrait, 50, 40)
    assert [(c.x, c.y) for c in autre.coupures] == [(52.5, 65)]
    assert not [c for c in calculer_schema(session, projet).resultat.connexions if c.a.designation.startswith("=A1+S01-X1:") and
                c.b.designation.startswith("=A1+S01-X1:")]
    # Une macro sans coupure n'écrit pas la clé (fichiers de macros existants inchangés).
    sans = creer_macro(session, page, "sans", zone=(100, 0, 140, 30), insertion=(100, 0))
    assert "coupures" not in sans["variantes"][0]


def test_macro_tournee():
    from tableau.bibliotheque.macros import transformer_variante
    from tableau.bibliotheque.schema import VarianteMacro

    v = VarianteMacro.model_validate({"code": "A", "coupures": [{"x": 10, "y": 0}]})
    assert [(c.x, c.y) for c in transformer_variante(v, 90).coupures] == [(0, 10)]


def test_xml_et_instantane(session, projet):
    from tableau.db.depot_projets import projet_par_code
    from tableau.db.depot_xml import importer_xml
    from tableau.db.instantane import instantane
    from tableau.exports.xml_projet import exporter_xml

    page = _page(session, projet)
    couper_liaison(session, page, 150, 65)
    xml = exporter_xml(session, projet)
    assert b'<coupure ' in xml
    importer_xml(session, xml, "COPIE")
    copie = projet_par_code(session, projet.profil, "COPIE")
    from tableau.db.depot_schemas import page_par_nom

    pg = page_par_nom(session, copie, "=A1+S01&EFS/30")
    assert [(c.x, c.y) for c in pg.coupures] == [(150, 65)]
    assert (X3, X4) not in _cles(session, copie)
    pages = instantane(session, projet)["pages"]
    assert next(p for p in pages.values() if p.get("coupures"))["coupures"] == ["150,65"]


def test_api_et_annulation(fabrique):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session

    with ouvrir_session(fabrique, "test") as s:
        projet = projet_demo(s)
        page = _page(s, projet)
        s.commit()
        ids = {"projet": str(projet.id), "page": str(page.id)}
    url = fabrique.kw["bind"].url.render_as_string(hide_password=False)
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    c.headers.update({"X-Tableau-Annulable": "1"})

    def connectee():
        return any((x["de"], x["vers"]) == (X3, X4) for x in c.get(f"/projets/{ids['projet']}/connexions").json())

    assert c.post(f"/pages/{ids['page']}/coupures", json={"x": 120, "y": 65}).status_code == 422
    r = c.post(f"/pages/{ids['page']}/coupures", json={"x": 150, "y": 65})
    assert r.status_code == 200, r.text
    k = r.json()["id"]
    assert not connectee()
    assert f'data-id="{k}"' in c.get(f"/pages/{ids['page']}.svg", params={"editeur": True}).text
    assert c.get(f"/projets/{ids['projet']}/historique").json()["annuler"]["libelle"] == {"cle": "ajouter", "type": "coupure"}
    assert c.patch(f"/coupures/{k}", json={"x": 150, "y": 70}).status_code == 200
    assert c.post(f"/projets/{ids['projet']}/annuler").status_code == 200  # le déplacement
    assert c.post(f"/projets/{ids['projet']}/annuler").status_code == 200  # la pose
    assert connectee()
    assert c.post(f"/projets/{ids['projet']}/retablir").status_code == 200
    assert not connectee()
    assert c.delete(f"/coupures/{k}").status_code == 200
    assert connectee()


def test_cli(tmp_path, capsys):
    from tableau.cli import main
    from tableau.db.base import creer_moteur, fabrique_sessions, ouvrir_session

    url = f"sqlite:///{tmp_path / 'cli.db'}"
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    with ouvrir_session(fabrique_sessions(creer_moteur(url)), "test") as s:
        _page(s, projet_demo(s))
        s.commit()
    capsys.readouterr()
    assert main([*db, "liaisons", "couper", "demo", "P1", "=A1+S01&EFS/30", "150", "65"]) == 0
    assert "point de coupure posé" in capsys.readouterr().out
    assert main([*db, "liaisons", "lister", "demo", "P1"]) == 0
    assert f"{X3}" not in capsys.readouterr().out
    assert main([*db, "liaisons", "couper", "demo", "P1", "=A1+S01&EFS/30", "150", "65", "--retirer"]) == 0
    assert main([*db, "liaisons", "couper", "demo", "P1", "=A1+S01&EFS/30", "150", "65", "--retirer"]) == 1
    assert main([*db, "liaisons", "lister", "demo", "P1"]) == 0
    assert f"{X3}" in capsys.readouterr().out


def _orphelines(session, projet):
    from tableau.db.depot_schemas import controler_schema

    return [(c.regle, c.gravite.value, c.objet, c.message) for c in controler_schema(session, projet)
            if c.regle == "liaison.coupure_orpheline"]


def test_coupure_orpheline_signalee(session, projet):
    """Symbole déplacé ou supprimé après la pose : le point de coupure ne se trouve plus sur aucune liaison de
    l'autoconnecting ; avertissement `liaison.coupure_orpheline` (page, position), rien n'est supprimé."""
    from tableau.db.depot_schemas import nom_page

    page = _page(session, projet)
    k = couper_liaison(session, page, 150, 65)
    assert _orphelines(session, projet) == []
    p4 = next(p for p in page.placements if p.y == 80)
    deplacer(session, p4, 197.5, 80)  # -X1:4 hors de la colonne : plus de liaison sous la coupure
    (regle, gravite, objet, message), = _orphelines(session, projet)
    assert (regle, gravite, objet) == ("liaison.coupure_orpheline", "avertissement", nom_page(page))
    assert "(150, 65)" in message and nom_page(page) in message
    assert page.coupures == [k]  # rien de supprimé
    deplacer(session, p4, 147.5, 80)  # revenu : la coupure coupe à nouveau, plus d'avertissement
    assert _orphelines(session, projet) == [] and (X3, X4) not in _cles(session, projet)
    supprimer(session, p4)
    assert len(_orphelines(session, projet)) == 1 and page.coupures == [k]


def test_coupure_orpheline_au_catalogue():
    from pathlib import Path

    import yaml

    from tableau.regles import CATALOGUE

    assert set(CATALOGUE["liaison.coupure_orpheline"].libelle) == {"fr", "de", "en"}
    racine = Path(__file__).resolve().parents[1] / "src" / "tableau" / "textes_controles"
    for langue in ("fr", "de", "en"):
        texte = yaml.safe_load((racine / f"{langue}.yaml").read_text(encoding="utf-8"))["liaison.coupure_orpheline"]
        assert all(m in texte for m in ("{x}", "{y}", "{page}")), langue
