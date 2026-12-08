"""Bornes et borniers, lot B1 : accessoires alignables dans la rangée, permutation intérieur / extérieur, catégorie et
borne sectionnable ouverte, ponts général et commutable, schémas de numérotation, vue d'ensemble des borniers, adresse
automate derrière une borne (SQLite et PostgreSQL)."""

from __future__ import annotations

import pytest

from tableau.db.depot import ErreurDepot
from tableau.db.depot_borniers import (
    accessoires_de,
    adresse_automate,
    ajouter_accessoire,
    ajouter_pont,
    borne_par_repere,
    bornes_du_bornier,
    categorie_de,
    commuter_pont,
    deplacer_accessoire,
    deplacer_borne,
    index_automate,
    lire_bornier,
    lire_schema_numerotation,
    modifier_bornes,
    numeroter_bornes,
    permuter_cotes,
    rangee,
    retirer_accessoire,
)
from tableau.db.depot_projets import ajouter_appareil, ajouter_bornes, creer_bornier, creer_projet
from tableau.db.depot_schemas import calculer_schema, creer_page, placer
from tableau.db.nomenclature import calculer

from .test_projets import charger_demo

S01 = "=A1+S01"


@pytest.fixture
def projet(session):
    charger_demo(session)
    return creer_projet(session, "demo", "P1", "Projet un")


@pytest.fixture
def x1(session, projet):
    b = creer_bornier(session, projet, "-X1", S01)
    ajouter_bornes(session, b, "acme:TB-2.5-GR", 4)
    return b


def _b(projet, designation):
    return borne_par_repere(projet, f"{S01}-X1:{designation}")


def _designations(bornier):
    return [g[0].designation for g in bornes_du_bornier(bornier)]


# --- accessoires alignables -----------------------------------------------------------------------


def test_accessoires_alignables(session, projet, x1):
    ajouter_accessoire(session, [_b(projet, "1")], "acme:EP-2.5", "avant")
    ajouter_accessoire(session, [_b(projet, "2"), _b(projet, "4")], "acme:EP-2.5", "apres")
    ajouter_accessoire(session, [_b(projet, "4")], "acme:STOP-35", "apres")
    assert [(g, x[0].designation if g == "borne" else x[2]["article"]) for g, x in rangee(x1)] == [
        ("accessoire", "acme:EP-2.5"), ("borne", "1"), ("borne", "2"), ("accessoire", "acme:EP-2.5"), ("borne", "3"),
        ("borne", "4"), ("accessoire", "acme:EP-2.5"), ("accessoire", "acme:STOP-35")]
    # Une borne n'est pas un accessoire alignable ; position inconnue refusée.
    with pytest.raises(ErreurDepot, match="alignable"):
        ajouter_accessoire(session, [_b(projet, "1")], "acme:TB-2.5-GR")
    with pytest.raises(ErreurDepot, match="position"):
        ajouter_accessoire(session, [_b(projet, "1")], "acme:EP-2.5", "dessus")
    # Bloc : la borne emporte ses accessoires quand elle se déplace.
    deplacer_borne(session, _b(projet, "2"), 4)
    assert [x[0].designation if g == "borne" else "|" for g, x in rangee(x1)] == ["|", "1", "3", "4", "|", "|", "2", "|"]
    # Nomenclature : les accessoires comptent avec la borne.
    n = calculer(session, projet)
    assert [(l.article, l.quantite) for l in n.lignes if l.repere == f"{S01}-X1:4"] == [
        ("acme:TB-2.5-GR", 1), ("acme:MK-5", 1), ("acme:EP-2.5", 1), ("acme:STOP-35", 1)]
    # Éditeur de bornier : accessoires sur la ligne de la borne principale et dans la liste d'ensemble.
    b = lire_bornier(session, x1)
    assert [(a["borne"], a["position"], a["reference"]) for a in b["accessoires"]] == [
        ("1", "avant", "EP-2.5"), ("4", "apres", "EP-2.5"), ("4", "apres", "STOP-35"), ("2", "apres", "EP-2.5")]
    # Détacher et rattacher à une autre borne, retirer.
    deplacer_accessoire(session, _b(projet, "4"), 1, _b(projet, "3"), "avant")
    assert accessoires_de([_b(projet, "3")]) == [{"article": "acme:STOP-35", "position": "avant"}]
    assert retirer_accessoire(session, _b(projet, "1"), 0)["article"] == "acme:EP-2.5"
    assert "accessoires" not in _b(projet, "1").proprietes
    with pytest.raises(ErreurDepot, match="accessoire inconnu"):
        retirer_accessoire(session, _b(projet, "1"), 0)
    # Propriété tenue par le programme : pas en propriété libre.
    with pytest.raises(ErreurDepot, match="tenue par le programme"):
        modifier_bornes(session, [_b(projet, "1")], {"proprietes": {"accessoires": "x"}})


def test_pont_refuse_par_accessoire_ou_borne_de_terre(session, projet, x1):
    ajouter_accessoire(session, [_b(projet, "1")], "acme:EP-2.5", "apres")
    with pytest.raises(ErreurDepot, match="accessoire est intercalé"):
        ajouter_pont(session, _b(projet, "1"), _b(projet, "2"))
    ajouter_pont(session, _b(projet, "1"), _b(projet, "2"), "fil")  # un pont câblé passe
    ajouter_pont(session, _b(projet, "2"), _b(projet, "3"), "a_vis")
    modifier_bornes(session, [_b(projet, "4")], {"categorie": "terre"})
    with pytest.raises(ErreurDepot, match="borne de terre"):
        ajouter_pont(session, _b(projet, "3"), _b(projet, "4"))
    ajouter_pont(session, _b(projet, "3"), _b(projet, "4"), "general")


# --- côtés, catégorie, borne sectionnable -----------------------------------------------------------------


def _alimentation(session, projet):
    """-G1 (+) sur le côté extérieur de -X1:1 (point de rang 1, en haut du symbole)."""
    page = creer_page(session, projet, "21", "Alimentation", S01 + "&EFS")
    ajouter_appareil(session, projet, identifiant="-G1", structure=S01, article="volta:PS-24-5")
    g1 = next(f for a in projet.appareils if a.identifiant == "-G1" for f in a.fonctions if f.nom == "sortie")
    placer(session, page, g1, 30, 40)                      # + (35, 55)
    placer(session, page, _b(projet, "1"), 32.5, 70)       # 1 (35, 70) haut, 2 (35, 80) bas
    return page


def test_permuter_interieur_exterieur(session, projet, x1):
    _alimentation(session, projet)
    l1 = lire_bornier(session, x1)["bornes"][0]
    assert (l1["exterieur"], l1["interieur"], l1["cotes_permutes"]) == (["=A1+S01-G1:+"], [], False)
    permuter_cotes(session, [_b(projet, "1")])
    l1 = lire_bornier(session, x1)["bornes"][0]
    assert (l1["exterieur"], l1["interieur"], l1["cotes_permutes"]) == ([], ["=A1+S01-G1:+"], True)
    permuter_cotes(session, [_b(projet, "1")])
    assert lire_bornier(session, x1)["bornes"][0]["exterieur"] == ["=A1+S01-G1:+"]


def test_categorie_et_borne_sectionnable_ouverte(session, projet, x1):
    page = _alimentation(session, projet)
    assert categorie_de([_b(projet, "1")]) == "passage"
    pe = creer_bornier(session, projet, "-X2", S01)
    ajouter_bornes(session, pe, "acme:TB-2.5-PE", 1)
    assert categorie_de(bornes_du_bornier(pe)[0]) == "terre"  # tirée de l'article (borne/terre)
    # Une borne de passage ne s'ouvre pas.
    with pytest.raises(ErreurDepot, match="sectionnable"):
        modifier_bornes(session, [_b(projet, "1")], {"ouverte": True})
    with pytest.raises(ErreurDepot, match="catégorie de borne inconnue"):
        modifier_bornes(session, [_b(projet, "1")], {"categorie": "magique"})
    modifier_bornes(session, [_b(projet, "1")], {"categorie": "sectionnable"})
    # Fermée, le côté intérieur (non raccordé) prend le potentiel de -G1 ; ouverte, plus de potentiel de ce côté.
    sc = calculer_schema(session, projet)
    p1, p2 = (pt.id for pt in sorted(_b(projet, "1").points, key=lambda p: p.ordre))
    assert sc.potentiel_point(p1) is sc.potentiel_point(p2) is not None
    modifier_bornes(session, [_b(projet, "1")], {"ouverte": True, "verrou": True})
    sc = calculer_schema(session, projet)
    assert sc.potentiel_point(p1) is not None and sc.potentiel_point(p2) is None
    l1 = lire_bornier(session, x1)["bornes"][0]
    assert (l1["categorie"], l1["ouverte"], l1["verrou"]) == ("sectionnable", True, True)
    # Verrou de commutation : ne s'ouvre ni ne se ferme tant qu'il est posé.
    with pytest.raises(ErreurDepot, match="verrou"):
        modifier_bornes(session, [_b(projet, "1")], {"ouverte": False})
    modifier_bornes(session, [_b(projet, "1")], {"ouverte": False, "verrou": False})
    sc = calculer_schema(session, projet)
    assert sc.potentiel_point(p1) is sc.potentiel_point(p2)
    # Revenue en borne de passage : la marque « ouverte » tombe.
    modifier_bornes(session, [_b(projet, "1")], {"ouverte": True})
    modifier_bornes(session, [_b(projet, "1")], {"categorie": ""})
    assert "ouverte" not in _b(projet, "1").proprietes and categorie_de([_b(projet, "1")]) == "passage"


def test_pont_commutable(session, projet, x1):
    _alimentation(session, projet)
    p = ajouter_pont(session, _b(projet, "1"), _b(projet, "2"), "commutable")
    pt2 = _b(projet, "2").points[0].id
    sc = calculer_schema(session, projet)
    pot = sc.potentiel_point(_b(projet, "1").points[0].id)
    assert pot is not None
    commuter_pont(session, p, True)
    assert lire_bornier(session, x1)["ponts"][0]["ouvert"] is True
    sc = calculer_schema(session, projet)
    assert sc.potentiel_point(pt2) is None  # pont ouvert : -X1:2 n'est plus alimentée
    commuter_pont(session, p, False)
    autre = ajouter_pont(session, _b(projet, "3"), _b(projet, "4"))
    with pytest.raises(ErreurDepot, match="commutable"):
        commuter_pont(session, autre, True)


# --- schémas de numérotation ---------------------------------------------------------------------------


def test_lire_schema_numerotation():
    assert lire_schema_numerotation("L1;L2;L3;N;PE") == ["L1", "L2", "L3", "N", "PE"]
    assert lire_schema_numerotation("1-3, A1-A2\nPE") == ["1", "2", "3", "A1", "A2", "PE"]
    assert lire_schema_numerotation(["X\\-1"]) == ["X-1"]
    for faux in ("", "3-1", "1;1"):
        with pytest.raises(ErreurDepot):
            lire_schema_numerotation(faux)


def test_numeroter_selon_un_schema(session, projet, x1):
    numeroter_bornes(session, x1, debut=10, pas=10, prefixe="X")
    assert _designations(x1) == ["X10", "X20", "X30", "X40"]
    numeroter_bornes(session, x1, schema="L1;L2;L3;N;PE")
    assert _designations(x1) == ["L1", "L2", "L3", "N"]
    with pytest.raises(ErreurDepot, match="2 désignation"):
        numeroter_bornes(session, x1, schema="1-2")
    # Bornes de terre gardées : PE garde sa désignation, les autres prennent les numéros.
    modifier_bornes(session, [borne_par_repere(projet, f"{S01}-X1:N")], {"categorie": "terre"})
    numeroter_bornes(session, x1, garder_terre=True)
    assert _designations(x1) == ["1", "2", "3", "N"]
    numeroter_bornes(session, x1, debut=7, bornes=[_b(projet, "2"), _b(projet, "3")])
    assert _designations(x1) == ["1", "7", "8", "N"]
    with pytest.raises(ErreurDepot, match="pas"):
        numeroter_bornes(session, x1, pas=0)


def test_ajouter_bornes_d_apres_un_motif(session, projet):
    b = creer_bornier(session, projet, "-X5", S01)
    ajouter_bornes(session, b, "acme:TB-2.5-GR", 0, motif="L1;L2;L3;N")
    assert _designations(b) == ["L1", "L2", "L3", "N"]
    with pytest.raises(ErreurDepot):
        ajouter_bornes(session, b, "acme:TB-2.5-GR", 0, motif="N")  # déjà prise


# --- rapports : vue d'ensemble des borniers, accessoires et adresse automate dans le plan de bornes -----------------


def test_vue_ensemble_des_borniers_et_plan(session, projet, x1):
    from tableau.exports.contexte import contexte_schema

    ajouter_accessoire(session, [_b(projet, "4")], "acme:EP-2.5", "apres")
    ajouter_pont(session, _b(projet, "1"), _b(projet, "2"))
    modifier_bornes(session, [_b(projet, "3")], {"categorie": "sectionnable", "reserve": True})
    ctx = contexte_schema(session, projet)
    (v,) = ctx["borniers"]
    assert (v["bornier"], v["nb_bornes"], v["premiere"], v["derniere"], v["nb_reserves"], v["nb_ponts"], v["nb_accessoires"],
            v["nb_sectionnables"], v["longueur_mm"]) == ("=A1+S01-X1", 4, "1", "4", 1, 1, 1, 1, 23.3)
    assert v["categories"] == "passage (3), sectionnable (1)" and v["articles"] == "TB-2.5-GR"
    lignes = [(x["type_ligne"], x["borne"] or x["reference"]) for x in ctx["rangee"]]
    assert len(ctx["bornes"]) == 4 and ctx["bornes"][3]["accessoires"] == "EP-2.5"
    assert lignes[-2:] == [("borne", "4"), ("accessoire", "EP-2.5")]
    assert ctx["bornes"][2]["categorie"] == "sectionnable"


def test_adresse_automate_derriere_une_borne(session):
    from tableau.exports.contexte import contexte_schema

    from .test_automates import _scene

    scene = _scene(session)
    p, x1 = scene["projet"], scene["x1"]
    sc = calculer_schema(session, p)
    index = index_automate(p)
    etages = [g[0] for g in bornes_du_bornier(x1)]
    # Côté intérieur (point 2, en bas) raccordé aux entrées I0, I1, I2 de -A1.
    assert [adresse_automate(sc, f, index) for f in etages] == ["%I0.0", "%I0.1", "%I0.2"]
    assert [x["adresse_automate"] for x in contexte_schema(session, p)["bornes"]] == ["%I0.0", "%I0.1", "%I0.2"]
    # Saisie : l'emporte sur la recherche ; effacée, la recherche revient.
    modifier_bornes(session, [etages[0]], {"adresse_automate": "%I9.9"})
    assert lire_bornier(session, x1)["bornes"][0]["adresse_automate"] == "%I9.9"
    modifier_bornes(session, [etages[0]], {"adresse_automate": ""})
    assert "adresse_automate" not in etages[0].proprietes
    assert lire_bornier(session, x1)["bornes"][0]["adresse_automate"] == "%I0.0"


# --- API et ligne de commande -------------------------------------------------------------------------


def test_api_rangee_et_numerotation(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session

    with ouvrir_session(fabrique, "test") as s:
        charger_demo(s)
        p = creer_projet(s, "demo", "P1", "Projet un")
        x1 = creer_bornier(s, p, "-X1", S01)
        ajouter_bornes(s, x1, "acme:TB-2.5-GR", 3)
        s.commit()
        ids = {f.designation: str(f.id) for f in x1.fonctions if f.designation}
        x1_id = str(x1.id)
    c = TestClient(creer_app(url_base, acteur="DR", ecriture=True))
    assert c.post(f"/appareils/{x1_id}/bornes/accessoires",
                  json={"bornes": [ids["1"]], "article": "acme:EP-2.5", "position": "avant"}).status_code == 200
    r = c.post(f"/appareils/{x1_id}/bornes/accessoires", json={"selection": "1", "article": "acme:TB-2.5-GR"})
    assert r.status_code == 422 and "alignable" in r.json()["detail"]
    b = c.get(f"/appareils/{x1_id}/bornier").json()
    assert [(a["borne"], a["position"]) for a in b["accessoires"]] == [("1", "avant")]
    r = c.post(f"/appareils/{x1_id}/ponts", json={"a": ids["1"], "b": ids["2"], "type": "commutable"}).json()
    assert c.patch(f"/ponts/{r['id']}", json={"ouvert": True}).json() == {"id": r["id"], "ouvert": True}
    assert c.post(f"/bornes/{ids['1']}/accessoires/0/deplacer", json={"cible": ids["3"]}).status_code == 200
    assert c.delete(f"/bornes/{ids['3']}/accessoires/0").json()["retire"]["article"] == "acme:EP-2.5"
    assert c.post(f"/appareils/{x1_id}/bornes/permuter", json={"selection": "2-3"}).json()["ids"] == [ids["2"], ids["3"]]
    r = c.patch(f"/appareils/{x1_id}/bornes", json={"bornes": [ids["3"]], "valeurs": {"categorie": "sectionnable", "ouverte": True}})
    assert r.status_code == 200
    b = c.get(f"/appareils/{x1_id}/bornier").json()
    assert [(x["cotes_permutes"], x["categorie"], x["ouverte"]) for x in b["bornes"]] == [
        (False, "passage", False), (True, "passage", False), (True, "sectionnable", True)]
    r = c.post(f"/appareils/{x1_id}/numeroter", json={"schema": "L1;L2;L3"}).json()
    assert [x["apres"] for x in r["changements"]] == ["L1", "L2", "L3"]
    r = c.post(f"/appareils/{x1_id}/numeroter", json={"prefixe": "X", "pas": 2, "debut": 1, "selection": "L2-L3"}).json()
    assert [x["apres"] for x in r["changements"]] == ["X1", "X3"]
    r = c.post(f"/appareils/{x1_id}/bornes", json={"article": "acme:TB-2.5-GR", "motif": "N;PE"}).json()
    assert len(r["ids"]) == 2
    assert [x["borne"] for x in c.get(f"/appareils/{x1_id}/bornier").json()["bornes"]] == ["L1", "X1", "X3", "N", "PE"]


def test_cli_rangee(tmp_path, capsys):
    from tableau.cli import main

    from .conftest import PROFIL_DEMO

    db = ["--db", f"sqlite:///{tmp_path / 'cli.db'}", "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    assert main([*db, "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert main([*db, "projet", "creer", "demo", "P1", "Projet un"]) == 0
    assert main([*db, "bornier", "bornes", "demo", "P1", "--motif", "1-4", "--", "=A1+S01-X1", "acme:TB-2.5-GR", "0"]) == 0
    assert main([*db, "bornier", "accessoire", "demo", "P1", "--bornes", "4", "--", "=A1+S01-X1", "acme:EP-2.5"]) == 0
    assert main([*db, "bornier", "permuter", "demo", "P1", "--bornes", "2", "--", "=A1+S01-X1"]) == 0
    assert main([*db, "bornier", "modifier", "demo", "P1", "--bornes", "3", "--categorie", "sectionnable", "--ouverte", "oui",
                 "--", "=A1+S01-X1"]) == 0
    assert main([*db, "bornier", "pont", "demo", "P1", "--type", "commutable", "--", "-X1:1", "-X1:2"]) == 0
    assert main([*db, "bornier", "commuter", "demo", "P1", "--", "-X1:1", "-X1:2", "ouvert"]) == 0
    capsys.readouterr()
    assert main([*db, "bornier", "montrer", "demo", "P1", "--", "=A1+S01-X1"]) == 0
    sortie = capsys.readouterr().out
    assert "accessoire acme:EP-2.5" in sortie and "sectionnable, ouvert" in sortie and "⇄" in sortie
    assert "commutable/ouvert" in sortie
    assert main([*db, "bornier", "retirer-accessoire", "demo", "P1", "--", "-X1:4", "1"]) == 0
    assert main([*db, "bornier", "numeroter", "demo", "P1", "--schema", "L1;L2;L3;N", "--", "=A1+S01-X1"]) == 0
    capsys.readouterr()
    assert main([*db, "bornier", "montrer", "demo", "P1", "--", "=A1+S01-X1"]) == 0
    sortie = capsys.readouterr().out
    assert "accessoire" not in sortie and " N " in sortie


def test_rapports_vue_ensemble_et_plan_avec_accessoires(session, projet, x1):
    from tableau.db.depot_rapports import ajouter_rapport, generer

    x2 = creer_bornier(session, projet, "-X2", S01)
    ajouter_bornes(session, x2, "acme:TB-2.5-GR", 2)
    ajouter_accessoire(session, [_b(projet, "4")], "acme:EP-2.5", "apres")
    (vue,) = generer(session, ajouter_rapport(session, projet, "vue-borniers", "290", structure="=A1&RAP"))
    assert [l[:5] for l in vue.contenu["lignes"]] == [["=A1+S01-X1", "", "4", "1", "4"], ["=A1+S01-X2", "", "2", "1", "2"]]
    p1, _ = generer(session, ajouter_rapport(session, projet, "plan-bornier", "300", structure="=A1&RAP"))
    assert [l[1] for l in p1.contenu["lignes"]] == ["1", "2", "3", "4", ""]
    assert p1.contenu["lignes"][-1][5] == "EP-2.5"
