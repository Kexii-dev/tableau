"""Gestion des articles (« Artikelverwaltung » d'EPLAN) : modifier un article de n'importe quel fichier du profil par
une surcharge dans `articles/atelier.yaml` (le fichier d'origine n'est jamais réécrit), revenir à l'original, masquer
un article d'un autre fichier, supprimer un article de l'atelier, avertir quand un projet emploie l'article ; lecture
(`bibliotheque.lecture`), écriture (`depot_atelier`), API, CLI et éditeur. SQLite et PostgreSQL (`url_base`)."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

import pytest
import yaml

from tableau.bibliotheque.lecture import empreinte_article, lire_bibliotheque
from tableau.profil import ErreurProfil

from .conftest import PROFIL_DEMO
from .test_atelier import ARTICLE, EDITEUR

CLE = "acme:TB-2.5-GR"
BORNES = Path("bibliotheque") / "articles" / "bornes.yaml"
ATELIER = Path("bibliotheque") / "articles" / "atelier.yaml"


def _ecrire_atelier(dossier: Path, contenu: dict) -> None:
    (dossier / ATELIER).write_text(yaml.safe_dump(contenu, allow_unicode=True, sort_keys=False), encoding="utf-8")


def _original(dossier: Path) -> dict:
    return next(a for a in yaml.safe_load((dossier / BORNES).read_text(encoding="utf-8"))["articles"]
                if a["reference"] == "TB-2.5-GR")


# --- lecture -----------------------------------------------------------------------------------------------------


def test_lecture_surcharge_et_masque(tmp_path):
    """La surcharge remplace l'original à sa place, l'empreinte de l'original est comparée ; le masque reste dans la
    bibliothèque et change l'empreinte ; un masque inconnu est signalé."""
    dossier = tmp_path / "profil"
    shutil.copytree(PROFIL_DEMO, dossier)
    avant = lire_bibliotheque(dossier)
    original = avant.bibliotheque.article(CLE)
    copie = {**_original(dossier), "designation": {"fr": "Borne grise (maison)"}}
    _ecrire_atelier(dossier, {"surcharges": [{"origine": "articles/bornes.yaml", "empreinte_origine": empreinte_article(original),
                                              "article": copie}],
                              "masques": ["acme:TB-2.5-PE", "acme:INCONNU"]})
    lu = lire_bibliotheque(dossier)
    assert lu.bibliotheque.article(CLE).designation == {"fr": "Borne grise (maison)"}
    assert [a.cle for a in lu.bibliotheque.articles] == [a.cle for a in avant.bibliotheque.articles]  # même place
    s = lu.surcharges[CLE]
    assert s.original == original and s.origine.name == "bornes.yaml" and not s.original_modifie
    assert lu.origines[f"article {CLE}"].name == "bornes.yaml"  # l'origine reste le fichier d'origine
    assert lu.masques == {"acme:TB-2.5-PE"} and lu.bibliotheque.article("acme:TB-2.5-PE") is not None
    assert [c.objet for c in lu.avis] == ["acme:INCONNU"] and lu.avis[0].regle == "bibliotheque.surcharge"
    # l'original changé depuis (catalogue réimporté, fichier corrigé à la main) : signalé, la surcharge l'emporte
    texte = (dossier / BORNES).read_text(encoding="utf-8").replace("Borne de passage 2,5 mm², grise", "Borne grise V2")
    (dossier / BORNES).write_text(texte, encoding="utf-8")
    lu = lire_bibliotheque(dossier)
    assert lu.surcharges[CLE].original_modifie and lu.bibliotheque.article(CLE).designation == {"fr": "Borne grise (maison)"}
    assert any(c.objet == CLE and "a changé" in c.texte("fr") for c in lu.avis)


def test_lecture_refus(tmp_path):
    dossier = tmp_path / "profil"
    shutil.copytree(PROFIL_DEMO, dossier)
    # surcharges et masques : seulement dans articles/atelier.yaml
    with (dossier / BORNES).open("a", encoding="utf-8") as f:
        f.write("masques: [acme:TB-2.5-PE]\n")
    with pytest.raises(ErreurProfil, match="admis seulement dans articles/atelier.yaml"):
        lire_bibliotheque(dossier)
    shutil.copy(PROFIL_DEMO / BORNES, dossier / BORNES)
    # article surchargé deux fois ; surcharge d'un article de atelier.yaml lui-même
    _ecrire_atelier(dossier, {"surcharges": [{"article": _original(dossier)}, {"article": _original(dossier)}]})
    with pytest.raises(ErreurProfil, match="surchargé deux fois"):
        lire_bibliotheque(dossier)
    propre = {**ARTICLE, "fabricant": "acme"}
    _ecrire_atelier(dossier, {"articles": [propre], "surcharges": [{"article": propre}]})
    with pytest.raises(ErreurProfil, match="défini dans ce fichier"):
        lire_bibliotheque(dossier)
    _ecrire_atelier(dossier, {"masques": ["sans-deux-points"]})
    with pytest.raises(ErreurProfil, match="masques"):
        lire_bibliotheque(dossier)
    # surcharge sans original : reste un article, signalé
    _ecrire_atelier(dossier, {"surcharges": [{"origine": "catalogues/x.yaml", "article": propre}]})
    lu = lire_bibliotheque(dossier)
    assert lu.bibliotheque.article("acme:BP-ESSAI") is not None and lu.surcharges["acme:BP-ESSAI"].original is None
    assert lu.avis and "n'est plus défini" in lu.avis[0].texte("fr")


# --- API ---------------------------------------------------------------------------------------------------------


@pytest.fixture
def api(fabrique, url_base, tmp_path):
    """Profil de démonstration copié, projet P1 dont la borne -X1 emploie acme:TB-2.5-GR."""
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session
    from tableau.db.depot_projets import ajouter_appareil, ajouter_bornes, creer_projet

    from .test_projets import charger_demo

    dossier = tmp_path / "profil"
    shutil.copytree(PROFIL_DEMO, dossier)
    with ouvrir_session(fabrique, "test") as s:
        charger_demo(s, dossier)
        p = creer_projet(s, "demo", "P1", "Projet un")
        ajouter_bornes(s, ajouter_appareil(s, p, identifiant="-X1", structure="=A1+S01"), CLE, 2)
        s.commit()
    return TestClient(creer_app(url_base, acteur="DR", ecriture=True)), dossier, url_base


def test_api_modifier_un_article_d_un_autre_fichier_par_une_surcharge(api):
    c, dossier, _ = api
    avant = (dossier / BORNES).read_bytes()
    f = c.get(f"/profils/demo/atelier/articles/{CLE}").json()
    assert (f["fichier"], f["nature"], f["modifiable"], f["enregistrement"], f["surcharge"]) == (
        "articles/bornes.yaml", "fichier", True, "surcharge", None)
    article = {**f["article"], "designation": {**f["article"]["designation"], "fr": "Borne grise maison"}}
    # sans confirmation : 409, le message dit que le fichier d'origine n'est jamais réécrit
    r = c.post("/profils/demo/atelier/articles", json={"article": article})
    assert r.status_code == 409 and r.json()["existe"] and "jamais réécrit" in r.json()["detail"]
    r = c.post("/profils/demo/atelier/articles", json={"article": article, "remplacer": True})
    assert r.status_code == 200, r.text
    assert (r.json()["action"], r.json()["fichier"], r.json()["chargement"]) == ("surcharge", "bibliotheque/articles/atelier.yaml", "chargee")
    assert (dossier / BORNES).read_bytes() == avant  # jamais réécrit
    ecrit = yaml.safe_load((dossier / ATELIER).read_text(encoding="utf-8"))
    assert "articles" not in ecrit and ecrit["surcharges"][0]["origine"] == "articles/bornes.yaml"
    assert len(ecrit["surcharges"][0]["empreinte_origine"]) == 16
    assert c.get(f"/profils/demo/articles/{CLE}").json()["designation"]["fr"] == "Borne grise maison"
    f = c.get(f"/profils/demo/atelier/articles/{CLE}").json()
    assert f["nature"] == "surcharge" and f["surcharge"] == {"fichier": "articles/atelier.yaml", "original_modifie": False}
    # deuxième enregistrement : la surcharge se remplace sur confirmation
    r = c.post("/profils/demo/atelier/articles", json={"article": article})
    assert r.status_code == 409 and "déjà surchargé" in r.json()["detail"]
    lignes = c.get("/profils/demo/atelier/gestion?filtre=surcharge").json()["articles"]
    assert [x["cle"] for x in lignes] == [CLE] and lignes[0]["fichier"] == "articles/bornes.yaml"
    # revenir à l'original : la surcharge part, atelier.yaml aussi (vide)
    r = c.post("/profils/demo/atelier/gestion/original", json={"cle": CLE})
    assert r.status_code == 200 and r.json()["action"] == "original", r.text
    assert not (dossier / ATELIER).exists()
    assert c.get(f"/profils/demo/articles/{CLE}").json()["designation"]["fr"] == "Borne de passage 2,5 mm², grise"
    r = c.post("/profils/demo/atelier/gestion/original", json={"cle": CLE})
    assert r.status_code == 422 and "déjà l'original" in r.json()["detail"]


def test_api_supprimer_un_article_d_un_autre_fichier_le_masque_et_avertit(api):
    c, dossier, _ = api
    avant = (dossier / BORNES).read_bytes()
    r = c.post("/profils/demo/atelier/gestion/supprimer", json={"cle": CLE})
    assert r.status_code == 409 and r.json()["utilise"] == ["P1"] and "P1" in r.json()["detail"]
    assert not (dossier / ATELIER).exists()
    r = c.post("/profils/demo/atelier/gestion/supprimer", json={"cle": CLE, "confirmer": True})
    assert r.status_code == 200, r.text
    assert (r.json()["action"], r.json()["projets"]) == ("masque", ["P1"])
    assert (dossier / BORNES).read_bytes() == avant
    assert yaml.safe_load((dossier / ATELIER).read_text(encoding="utf-8")) == {"masques": [CLE]}
    # plus proposé à la sélection ; le projet garde son article
    assert CLE not in [a["cle"] for a in c.get("/profils/demo/articles?q=TB-2.5").json()]
    assert CLE not in [a["cle"] for a in c.get("/profils/demo/articles?limite=500").json()]
    assert {"cle": CLE, "masque": True}.items() <= next(a for a in c.get("/profils/demo/articles?q=TB-2.5&masques=true").json()
                                                       if a["cle"] == CLE).items()
    assert c.get(f"/profils/demo/articles/{CLE}").status_code == 200
    g = c.get("/profils/demo/atelier/gestion?filtre=masque").json()
    assert [x["cle"] for x in g["articles"]] == [CLE] and g["articles"][0]["nature"] == "fichier"
    assert c.get(f"/profils/demo/atelier/articles/{CLE}").json()["masque"] is True
    r = c.post("/profils/demo/atelier/gestion/masquer", json={"cle": CLE, "confirmer": True})
    assert r.status_code == 422 and "déjà masqué" in r.json()["detail"]
    # afficher : de nouveau proposé, atelier.yaml retiré (vide)
    r = c.post("/profils/demo/atelier/gestion/afficher", json={"cle": CLE})
    assert r.status_code == 200, r.text
    assert CLE in [a["cle"] for a in c.get("/profils/demo/articles?q=TB-2.5").json()]
    assert not (dossier / ATELIER).exists()


def test_api_supprimer_un_article_de_l_atelier(api):
    c, dossier, _ = api
    corps = {"article": {**ARTICLE, "fixation": "rail_din_35"}, "dessin": {"gabarit": "borne", "parametres": {}},
             "fabricant": {"code": "maison", "nom": "Fabrication maison"}}
    assert c.post("/profils/demo/atelier/articles", json=corps).status_code == 200
    modele = dossier / "bibliotheque" / "modeles_3d" / "atelier" / "maison-BP-ESSAI.glb"
    assert modele.is_file()
    g = c.get("/profils/demo/atelier/gestion?filtre=atelier").json()["articles"]
    assert [x["cle"] for x in g] == ["maison:BP-ESSAI"] and g[0]["nature"] == "atelier"
    # masquer un article propre : refusé (le supprimer)
    r = c.post("/profils/demo/atelier/gestion/masquer", json={"cle": "maison:BP-ESSAI"})
    assert r.status_code == 422 and "le supprimer" in r.json()["detail"]
    r = c.post("/profils/demo/atelier/gestion/supprimer", json={"cle": "maison:BP-ESSAI"})
    assert r.status_code == 200 and r.json()["action"] == "supprime", r.text
    ecrit = yaml.safe_load((dossier / ATELIER).read_text(encoding="utf-8"))
    assert ecrit == {"fabricants": [{"code": "maison", "nom": "Fabrication maison"}]}
    assert not modele.exists() and "maison:BP-ESSAI" not in (dossier / "bibliotheque" / "articles" / "atelier.json").read_text(encoding="utf-8")
    assert c.get("/profils/demo/articles/maison:BP-ESSAI").status_code == 404  # inemployé : supprimé de la base
    r = c.post("/profils/demo/atelier/gestion/inconnue", json={"cle": "maison:BP-ESSAI"})
    assert r.status_code == 422


def test_supprimer_un_article_employe_le_garde_masque_pour_le_projet(api, fabrique):
    """Un article de l'atelier employé par un projet, supprimé sur confirmation : retiré du fichier, gardé en base pour
    le projet (masqué, plus proposé) : rien ne casse, comme EPLAN qui garde les données de l'article dans le projet."""
    from tableau.db.base import ouvrir_session
    from tableau.db.depot import profil_par_code
    from tableau.db.depot_projets import ajouter_appareil, projet_par_code

    c, dossier, _ = api
    corps = {"article": {**ARTICLE, "fixation": "rail_din_35"}, "fabricant": {"code": "maison", "nom": "Maison"}}
    assert c.post("/profils/demo/atelier/articles", json=corps).status_code == 200
    with ouvrir_session(fabrique, "test") as s:
        ajouter_appareil(s, projet_par_code(s, profil_par_code(s, "demo"), "P1"), identifiant="-X9", structure="=A1+S01", article="maison:BP-ESSAI")
        s.commit()
    r = c.post("/profils/demo/atelier/gestion/supprimer", json={"cle": "maison:BP-ESSAI"})
    assert r.status_code == 409 and r.json()["utilise"] == ["P1"]
    r = c.post("/profils/demo/atelier/gestion/supprimer", json={"cle": "maison:BP-ESSAI", "confirmer": True})
    assert r.status_code == 200 and r.json()["action"] == "supprime"
    assert "BP-ESSAI" not in (dossier / ATELIER).read_text(encoding="utf-8")
    d = c.get("/profils/demo/articles/maison:BP-ESSAI").json()
    assert d["masque"] is True
    assert "maison:BP-ESSAI" not in [a["cle"] for a in c.get("/profils/demo/articles?q=BP-ESSAI").json()]


def test_api_droits_et_lecture_seule(api):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app

    c, dossier, url = api
    lecture = TestClient(creer_app(url))
    assert lecture.post("/profils/demo/atelier/gestion/supprimer", json={"cle": CLE, "confirmer": True}).status_code == 403
    (dossier / "bibliotheque").chmod(0o555)
    try:
        r = c.post("/profils/demo/atelier/gestion/supprimer", json={"cle": CLE, "confirmer": True})
        assert r.status_code == 422 and str(dossier) not in r.text
    finally:
        (dossier / "bibliotheque").chmod(0o755)
    assert not (dossier / ATELIER).exists()


def test_publication_fige_le_standard_pas_la_bibliotheque(api):
    """La version du standard est publiée (charger_demo publie) : la gestion des articles écrit quand même dans la
    bibliothèque (seul un standard publié modifié depuis est refusé)."""
    c, dossier, _ = api
    r = c.post("/profils/demo/atelier/gestion/supprimer", json={"cle": "acme:TB-2.5-PE"})
    assert r.status_code == 200 and r.json()["action"] == "masque", r.text


# --- CLI ---------------------------------------------------------------------------------------------------------


def test_cli_gestion_des_articles(api, capsys):
    from tableau.cli import main

    _, dossier, url = api
    assert main(["--db", url, "biblio", "articles", "demo", "--filtre", "fichier", "TB-2.5"]) == 0
    sortie = capsys.readouterr().out
    assert CLE in sortie and "articles/bornes.yaml" in sortie
    assert main(["--db", url, "--acteur", "DR", "biblio", "masquer", "demo", CLE]) == 1  # employé : à confirmer
    assert "P1" in capsys.readouterr().err
    assert main(["--db", url, "--acteur", "DR", "biblio", "masquer", "demo", CLE, "--confirmer"]) == 0
    assert yaml.safe_load((dossier / ATELIER).read_text(encoding="utf-8")) == {"masques": [CLE]}
    assert main(["--db", url, "biblio", "articles", "demo", "--filtre", "masque"]) == 0
    assert CLE in capsys.readouterr().out
    assert main(["--db", url, "--acteur", "DR", "biblio", "afficher", "demo", CLE]) == 0
    assert not (dossier / ATELIER).exists()
    assert main(["--db", url, "--acteur", "DR", "biblio", "original", "demo", CLE]) == 1


# --- éditeur -----------------------------------------------------------------------------------------------------


def test_editeur_commandes_de_la_gestion_des_articles():
    js = (EDITEUR / "atelier.js").read_text(encoding="utf-8")
    for action in ("supprimer", "masquer", "afficher", "original"):
        assert f"/atelier/gestion/${{action}}" in js or f'"{action}"' in js
    assert "/atelier/gestion?" in js and "e.utilise" in js
    assert re.search(r"function menuArticle\(", js)  # menu contextuel de la liste
    editeur = (EDITEUR / "editeur.js").read_text(encoding="utf-8")
    assert "e.utilise = corps?.utilise" in editeur
