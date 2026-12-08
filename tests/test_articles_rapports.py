"""Lot B12, articles et rapports, comme EPLAN : article abandonné et article de remplacement (« Auslaufartikel »,
« Ersatzartikel », contrôles 007024 et 502044 à 502047), filtre par propriété de la gestion des articles, numéro de
position de la nomenclature (« Positionsnummer »), rapport figé (« Auswertung einfrieren »). Noyau, API, CLI, éditeur ;
SQLite et PostgreSQL (`url_base`)."""

from __future__ import annotations

import yaml

from tableau.bibliotheque.controle import verifier_remplacants
from tableau.bibliotheque.schema import Article

from .test_atelier import EDITEUR
from .test_gestion_articles import ATELIER, CLE, api  # noqa: F401 — fixture

REMPLACANT = "acme:TB-2.5-PE"


def _article(ref: str, **kw) -> Article:
    return Article.model_validate({"fabricant": "acme", "reference": ref, "designation": {"fr": ref}, "categorie": "borne", **kw})


# --- bibliothèque ------------------------------------------------------------------------------------------------


def test_schema_remplacant():
    a = _article("A", abandonne=True, remplacant="acme:B")
    assert a.abandonne and a.remplacant == "acme:B"
    for faux in ("B", "acme:A"):  # sans fabricant, ou lui-même
        try:
            _article("A", remplacant=faux)
        except ValueError as exc:
            assert "remplacant" in str(exc)
        else:
            raise AssertionError(faux)
    # Champs omis de la forme YAML quand ils ne sont pas posés.
    from tableau.bibliotheque.catalogues import article_yaml

    assert "abandonne" not in article_yaml(_article("A")) and "remplacant" not in article_yaml(_article("A"))


def test_controle_des_remplacements():
    """502047 (inconnu), 502046 (pas abandonné), 502044 (cercle), 502045 (sans remplacement, pour information)."""
    liste = [
        _article("A", abandonne=True, remplacant="acme:B"),
        _article("B", abandonne=True, remplacant="acme:A"),
        _article("C", remplacant="acme:D"),
        _article("D"),
        _article("E", abandonne=True, remplacant="acme:X"),
        _article("F", abandonne=True),
    ]
    c = verifier_remplacants(liste, {a.cle: a for a in liste})
    vus = {(x.objet, x.gravite.value) for x in c if x.regle == "bibliotheque.remplacant"}
    assert vus == {("acme:A", "erreur"), ("acme:B", "erreur"), ("acme:C", "avertissement"), ("acme:E", "erreur"),
                   ("acme:F", "info")}
    assert any("acme:A → acme:B → acme:A" in x.message for x in c)


# --- API : article abandonné, contrôle du projet, nomenclature -------------------------------------------------


def _abandonner(c, cle=CLE, remplacant=REMPLACANT):
    f = c.get(f"/profils/demo/atelier/articles/{cle}").json()
    article = {**f["article"], "abandonne": True, **({"remplacant": remplacant} if remplacant else {})}
    r = c.post("/profils/demo/atelier/articles", json={"article": article, "remplacer": True})
    assert r.status_code == 200, r.text


def test_article_abandonne_signale_et_remplacement_propose(api):  # noqa: F811
    c, dossier, _ = api
    _abandonner(c)
    ecrit = yaml.safe_load((dossier / ATELIER).read_text(encoding="utf-8"))
    assert ecrit["surcharges"][0]["article"]["abandonne"] is True
    assert ecrit["surcharges"][0]["article"]["remplacant"] == REMPLACANT
    d = c.get(f"/profils/demo/articles/{CLE}").json()
    assert d["abandonne"] is True and d["remplacant"] == REMPLACANT
    # Gestion des articles : filtre « abandonnés ».
    lignes = c.get("/profils/demo/atelier/gestion?filtre=abandonne").json()["articles"]
    assert [(x["cle"], x["abandonne"], x["remplacant"]) for x in lignes] == [(CLE, True, REMPLACANT)]
    # Contrôle du projet (007024 d'EPLAN) : -X1 porte l'article abandonné, son remplacement est nommé.
    constats = c.get("/profils/demo/projets/P1/controles").json()
    abandon = [x for x in constats if x["regle"] == "appareil.article_abandonne"]
    assert abandon and all(REMPLACANT in x["message"] for x in abandon)
    assert {x["objet"] for x in abandon} >= {"=A1+S01-X1"} or any("-X1" in x["objet"] for x in abandon)
    # Nomenclature : l'article abandonné est marqué ; numéros de position, le même pour un même article.
    lignes = c.get("/profils/demo/projets/P1/nomenclature").json()["lignes"]
    bornes = [x for x in lignes if x["article"] == CLE]
    assert len(bornes) == 2 and all(x["abandonne"] and x["remplacant"] == REMPLACANT for x in bornes)
    assert len({x["numero_position"] for x in bornes}) == 1
    numeros = [x["numero_position"] for x in lignes]
    assert numeros[0] == 1 and sorted(set(numeros)) == list(range(1, len(set(numeros)) + 1))
    regroupe = c.get("/profils/demo/projets/P1/nomenclature?regrouper=true").json()["lignes"]
    assert [x["numero_position"] for x in regroupe] == list(range(1, len(regroupe) + 1))
    # Bibliothèque vérifiée : remplacement connu, article abandonné → rien à redire.
    from tableau.bibliotheque.lecture import lire_bibliotheque
    from tableau.bibliotheque.controle import verifier_bibliotheque

    b = lire_bibliotheque(dossier)
    assert not [x for x in verifier_bibliotheque(b.bibliotheque) if x.regle == "bibliotheque.remplacant"]


def test_filtre_par_propriete(api):  # noqa: F811
    c, _, _ = api

    def cles(propriete, **kw):
        r = c.get("/profils/demo/atelier/gestion", params={"propriete": propriete, **kw})
        assert r.status_code == 200, r.text
        return {x["cle"] for x in r.json()["articles"]}

    assert CLE in cles("In>=24") and CLE in cles("In=24") and CLE not in cles("In>24")
    assert CLE in cles("fabricant=acme;couleur=GY") and CLE not in cles("fabricant=acme;couleur=GNYE")
    assert REMPLACANT in cles("couleur~gnye") and CLE not in cles("couleur~gnye")
    assert all(k.startswith("acme:") for k in cles("fabricant=acme"))
    assert CLE not in cles("abandonne=oui") and CLE in cles("abandonne=non")
    assert CLE in cles("In<=24", q="TB-2.5") and CLE not in cles("In<10")
    r = c.get("/profils/demo/atelier/gestion", params={"propriete": "In 24"})
    assert r.status_code == 422 and "illisible" in r.json()["detail"]


def test_cli_articles_abandonnes_et_filtre(api, capsys):  # noqa: F811
    from tableau.cli import main

    c, _, url = api
    _abandonner(c, remplacant=None)
    assert main(["--db", url, "biblio", "articles", "demo", "--filtre", "abandonne"]) == 0
    sortie = capsys.readouterr().out
    assert CLE in sortie and "abandonné" in sortie and REMPLACANT not in sortie
    assert main(["--db", url, "biblio", "articles", "demo", "--propriete", "In>=24;fabricant=acme"]) == 0
    assert CLE in capsys.readouterr().out
    assert main(["--db", url, "biblio", "articles", "demo", "--propriete", "In 24"]) == 1
    assert main(["--db", url, "nomenclature", "demo", "P1"]) == 0
    sortie = capsys.readouterr().out
    assert "  1  " in sortie[:8] and "abandonné" in sortie


# --- rapports figés ------------------------------------------------------------------------------------------------


def test_rapport_fige(api):  # noqa: F811
    c, _, url = api
    p = next(x for x in c.get("/profils/demo/projets").json() if x["code"] == "P1")
    r = c.post(f"/projets/{p['id']}/rapports", json={"formulaire": "nomenclature", "numero": "90"}).json()
    assert r["fige"] is False and r["pages"]
    avant = r["pages"]
    r = c.post(f"/rapports/{r['id']}/figer", json={}).json()
    assert r["fige"] is True and r["pages"] == avant
    refus = c.post(f"/rapports/{r['id']}/generer", json={})
    assert refus.status_code == 422 and "figé" in refus.json()["detail"]
    # « Actualiser » passe le rapport figé : ses pages restent les mêmes (mêmes identifiants).
    liste = c.post(f"/projets/{p['id']}/rapports/actualiser", json={}).json()
    assert [x["pages"] for x in liste if x["id"] == r["id"]] == [avant]
    r = c.post(f"/rapports/{r['id']}/figer", json={"fige": False}).json()
    assert r["fige"] is False
    assert c.post(f"/rapports/{r['id']}/generer", json={}).status_code == 200


def test_cli_rapport_figer(api, capsys):  # noqa: F811
    from tableau.cli import main

    _, _, url = api
    base = ["--db", url, "--acteur", "DR"]
    assert main([*base, "rapport", "ajouter", "demo", "P1", "nomenclature", "90"]) == 0
    assert main([*base, "rapport", "generer", "demo", "P1", "1"]) == 0
    assert main([*base, "rapport", "figer", "demo", "P1", "1"]) == 0
    assert "figé" in capsys.readouterr().out
    assert main([*base, "rapport", "generer", "demo", "P1", "1"]) == 1
    assert "figé" in capsys.readouterr().err
    assert main([*base, "rapport", "lister", "demo", "P1"]) == 0
    assert "[figé]" in capsys.readouterr().out
    assert main([*base, "rapport", "figer", "demo", "P1", "1", "--degeler"]) == 0
    assert main([*base, "rapport", "generer", "demo", "P1", "1"]) == 0


# --- éditeur -------------------------------------------------------------------------------------------------------


def test_editeur_articles_et_rapports():
    atelier = (EDITEUR / "atelier.js").read_text(encoding="utf-8")
    for x in ("a.abandonne", "a.remplacant", '"abandonne"', "at-propriete", 'params.set("propriete"', "flt_abandonne",
              "badge_abandonne"):
        assert x in atelier, x
    editeur = (EDITEUR / "editeur.js").read_text(encoding="utf-8")
    for x in ("/figer`", "figer_rapport", "degeler_rapport", "article_abandonne_remplacant", "a.remplacant"):
        assert x in editeur, x
