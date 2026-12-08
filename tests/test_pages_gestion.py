"""Gestion des pages comme le navigateur de pages d'EPLAN (lot « pages ») : propriétés de page après création,
numéroter les pages (aperçu avant → après), copier des pages avec leur contenu, déplacer des pages (couper, coller) ;
API, ligne de commande, annulation, éditeur."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from tableau.api import creer_app
from tableau.db.depot import ErreurDepot
from tableau.db.depot_pages import (
    appareils_suiveurs,
    copier_pages,
    deplacer_pages,
    modifier_page,
    numeroter_pages,
    planifier_copie,
    planifier_numerotation,
)
from tableau.db.depot_schemas import ajouter_objet, calculer_schema, creer_page, nom_page, pages, placer

from .test_api_schemas import base  # noqa: F401  (fixture)
from .test_schemas import DOC, _fonction, _schema, projet_demo
from .test_ui_contextuels_accueil import _ids, registre  # noqa: F401  (fixture)


@pytest.fixture
def projet(session):
    return projet_demo(session)


def _noms(session, projet):
    return [nom_page(p) for p in pages(session, projet)]


def _reperes(projet):
    return sorted(a.repere for a in projet.appareils)


# --- propriétés de page ------------------------------------------------------------------------------------------


def test_modifier_numero_structure_type_cadre_et_proprietes(session, projet):
    p = creer_page(session, projet, "5", "Vide", DOC)
    creer_page(session, projet, "6", "Autre", DOC)
    r = modifier_page(session, p, numero="7", structure="=A2+S01&EFS", nom="Neuve", proprietes={"dessinateur": "DR"})
    assert nom_page(p) == "=A2+S01&EFS/7" and p.nom == {"fr": "Neuve"} and p.proprietes == {"dessinateur": "DR"}
    assert r.appareils == []
    modifier_page(session, p, proprietes={"dessinateur": "", "client": "ACME"})
    assert p.proprietes == {"client": "ACME"}
    # nom complet unique dans le projet
    with pytest.raises(ErreurDepot, match="déjà présente"):
        modifier_page(session, p, numero="6", structure=DOC)
    # type : une page vide (ou de dessin libre) change de type ; garde → formulaire, implantation → échelle
    ajouter_objet(session, p, "texte", 10, 10, "Note")
    modifier_page(session, p, type_="garde")
    assert p.type == "garde" and p.formulaire
    modifier_page(session, p, type_="implantation", echelle="1:5")
    assert p.type == "implantation" and p.formulaire is None and p.echelle == 5
    modifier_page(session, p, type_="multipolaire")
    assert p.echelle is None
    with pytest.raises(ErreurDepot, match="échelle"):
        modifier_page(session, p, echelle="1:2")
    with pytest.raises(ErreurDepot, match="cartouche"):
        modifier_page(session, p, cartouche="a0")
    with pytest.raises(ErreurDepot, match="type de page"):
        modifier_page(session, p, type_="rapport")
    with pytest.raises(ErreurDepot, match="numéro de page"):
        modifier_page(session, p, numero="1/2")
    # vide : plus de structure
    modifier_page(session, p, structure="")
    assert nom_page(p) == "/7"


def test_type_fixe_par_le_contenu_de_schema(session, projet):
    s = _schema(session, projet)
    with pytest.raises(ErreurDepot, match="contenu de schéma"):
        modifier_page(session, s["p21"], type_="unifilaire")
    assert s["p21"].type == "multipolaire"


def test_les_appareils_de_la_page_suivent_sa_structure(session, projet):
    s = _schema(session, projet)
    # -G1 n'est que sur la page 21 : il suit ; -K1 (bobine 21, contact 22) et -X1 restent
    seuls = appareils_suiveurs([s["p21"]])
    assert sorted(a.identifiant for a in seuls) == ["-G1", "-X1"]
    # les deux pages ensemble : -K1 suit aussi
    r = deplacer_pages(session, projet, [s["p21"], s["p22"]], "=A3")
    assert {"=A3+S01-G1", "=A3+S01-K1", "=A3+S01-X1"} <= set(_reperes(projet)) and len(r.appareils) == 3
    assert _noms(session, projet) == ["=A3+S01&EFS/21", "=A3+S01&EFS/22"]
    # la page 21 seule : -G1 et -X1 suivent, -K1 (aussi sur la page 22) reste
    r = modifier_page(session, s["p21"], structure="=A2+S01&EFS")
    assert sorted(r.appareils) == [("=A3+S01-G1", "=A2+S01-G1"), ("=A3+S01-X1", "=A2+S01-X1")]
    assert "=A2+S01-G1" in _reperes(projet) and "=A3+S01-K1" in _reperes(projet)
    # sans suivre : la page change, pas les appareils
    modifier_page(session, s["p21"], structure="=A4+S01&EFS", suivre=False)
    assert "=A2+S01-G1" in _reperes(projet)
    # renvois recalculés : le contact de la page 22 renvoie toujours à la bobine de la page 21
    sc = calculer_schema(session, projet)
    assert sc.pages and nom_page(s["p21"]) == "=A4+S01&EFS/21"


def test_un_repere_pris_a_l_arrivee_refuse_le_changement(session, projet):
    from tableau.db.depot_projets import ajouter_appareil

    s = _schema(session, projet)
    ajouter_appareil(session, projet, identifiant="-G1", structure="=A2+S01", article="volta:PS-24-5")
    with pytest.raises(ErreurDepot, match="déjà pris"):
        modifier_page(session, s["p21"], structure="=A2+S01&EFS")
    assert nom_page(s["p21"]) == DOC + "/21"  # rien n'est écrit


# --- numéroter les pages -----------------------------------------------------------------------------------------


def _pages_numeros(session, projet, numeros, structure=DOC):
    return [creer_page(session, projet, n, "", structure) for n in numeros]


def test_numeroter_debut_pas_et_intervalle(session, projet):
    _pages_numeros(session, projet, ["1", "2", "3", "8"])
    lignes = planifier_numerotation(session, projet, debut=10, pas=10)
    assert [x.numero for x in lignes] == ["10", "20", "30", "40"] and not any(x.conflit for x in lignes)
    assert _noms(session, projet)[0].endswith("/1")  # l'aperçu n'écrit rien
    lignes = planifier_numerotation(session, projet, debut=2, garder_intervalle=True)
    assert [x.numero for x in lignes] == ["2", "3", "4", "9"]
    numeroter_pages(session, projet, debut=10, pas=10)
    assert [p.numero for p in pages(session, projet)] == ["10", "20", "30", "40"]


def test_numeroter_sous_pages_texte_et_structures(session, projet):
    _pages_numeros(session, projet, ["A1", "4", "4a", "4b", "7.1", "7.3"])
    _pages_numeros(session, projet, ["5", "6"], "=A2&EFS")
    lignes = {x.page.numero + x.structure: x.numero for x in planifier_numerotation(session, projet)}
    assert lignes == {"4" + DOC: "1", "4a" + DOC: "1a", "4b" + DOC: "1b", "7.1" + DOC: "2.1", "7.3" + DOC: "2.3",
                      "A1" + DOC: "A3", "5=A2&EFS": "1", "6=A2&EFS": "2"}
    lignes = {x.page.numero: x.numero for x in planifier_numerotation(session, projet, sous_pages="numeroter", garder_texte=False)
              if x.structure == DOC}
    assert lignes == {"4": "1", "4a": "1a", "4b": "1b", "7.1": "2.1", "7.3": "2.2", "A1": "3"}
    lignes = [x.numero for x in planifier_numerotation(session, projet, sous_pages="principales", par_structure=False)]
    assert lignes == ["1", "2", "3", "4", "5", "A6", "7", "8"]


def test_numeroter_une_selection_et_conflit(session, projet):
    ps = _pages_numeros(session, projet, ["1", "2", "3"])
    lignes = planifier_numerotation(session, projet, ps[1:], debut=1)
    assert [x.conflit for x in lignes] == [True, False]  # 2 → 1 tombe sur la page 1, qui reste
    with pytest.raises(ErreurDepot, match="déjà pris"):
        numeroter_pages(session, projet, ps[1:], debut=1)
    assert [p.numero for p in pages(session, projet)] == ["1", "2", "3"]
    numeroter_pages(session, projet, ps[1:], debut=5)
    assert [p.numero for p in pages(session, projet)] == ["1", "5", "6"]


def test_apercu_signale_les_pages_verrouillees_par_un_autre(session, projet):
    """Recette du 08/12 : l'aperçu marque la page qu'un autre verrouille (la validation serait refusée en bloc) ; une
    page verrouillée qui garde son nom ne gêne pas ; le déplacement fait de même."""
    from tableau.db.depot_pages import planifier_deplacement
    from tableau.db.verrous import ErreurVerrou, prendre

    ps = _pages_numeros(session, projet, ["1", "2", "5"])
    prendre(session, ps[2], "paul")
    lignes = planifier_numerotation(session, projet, debut=1)
    assert [x.bloquee is not None for x in lignes] == [False, False, True]
    assert "paul" in lignes[2].bloquee and lignes[2].en_dict()["bloquee"] == lignes[2].bloquee
    with pytest.raises(ErreurVerrou, match="paul"):
        numeroter_pages(session, projet, debut=1)
    assert [p.numero for p in pages(session, projet)] == ["1", "2", "5"]  # rien n'est écrit
    # la page verrouillée garde son nom : pas bloquée, et la numérotation passe
    lignes = planifier_numerotation(session, projet, ps[:2], debut=3)
    assert not any(x.bloquee for x in lignes)
    prendre(session, ps[0], "paul")
    lignes = planifier_numerotation(session, projet, debut=1, garder_intervalle=True)  # 1, 2, 5 : rien ne change
    assert not any(x.change or x.bloquee for x in lignes)
    numeroter_pages(session, projet, debut=1, garder_intervalle=True)
    assert planifier_deplacement(session, projet, [ps[2]], structure="=A9")[0].bloquee
    assert not planifier_deplacement(session, projet, [ps[1]], structure="=A9")[0].bloquee


# --- copier des pages --------------------------------------------------------------------------------------------


def test_copier_des_pages_dans_la_meme_structure_renumerote(session, projet):
    s = _schema(session, projet)
    lignes = planifier_copie(session, projet, [s["p21"], s["p22"]])
    assert [x.apres for x in lignes] == [DOC + "/23", DOC + "/24"]
    r = copier_pages(session, projet, [s["p21"], s["p22"]])
    assert [nom_page(b) for _, b in r.pages] == [DOC + "/23", DOC + "/24"]
    # chaque appareil copié une seule fois, renuméroté dans la même structure ; -K1 (deux pages) : un seul -K2
    assert sorted(r.renumerotations) == [("=A1+S01-G1", "=A1+S01-G2"), ("=A1+S01-K1", "=A1+S01-K2"),
                                         ("=A1+S01-X1", "=A1+S01-X2")]
    k2 = next(a for a in projet.appareils if a.identifiant == "-K2")
    places = {pl.page_id for f in k2.fonctions for pl in f.placements}
    assert places == {r.pages[0][1].id, r.pages[1][1].id}
    assert len(r.pages[0][1].placements) == len(s["p21"].placements)
    assert len(r.pages[0][1].liaisons) == len(s["p21"].liaisons)


def test_copier_vers_une_autre_structure_garde_les_reperes(session, projet):
    s = _schema(session, projet)
    r = copier_pages(session, projet, [s["p21"], s["p22"]], structure="=A2", numero="1")
    assert [nom_page(b) for _, b in r.pages] == ["=A2+S01&EFS/1", "=A2+S01&EFS/2"] and r.renumerotations == []
    assert {"=A2+S01-G1", "=A2+S01-K1", "=A2+S01-X1"} <= set(_reperes(projet))
    # numéros donnés page par page, et conflit
    r = copier_pages(session, projet, [s["p22"]], structure="=A2", numeros=["10a"])
    assert nom_page(r.pages[0][1]) == "=A2+S01&EFS/10a"
    with pytest.raises(ErreurDepot, match="déjà pris"):
        copier_pages(session, projet, [s["p21"]], structure="=A2", numeros=["1"])
    # mode d'insertion : numéroter même quand le repère est libre
    r = copier_pages(session, projet, [s["p21"]], structure="=A5", appareils="numeroter")
    assert nom_page(r.pages[0][1]) == "=A5+S01&EFS/1"


def test_copier_une_page_avec_bornes_sur_deux_pages(session, projet):
    p1 = creer_page(session, projet, "1", "", DOC)
    p2 = creer_page(session, projet, "2", "", DOC)
    placer(session, p1, _fonction(projet, "-X1", designation="1"), 40, 40)
    placer(session, p2, _fonction(projet, "-X1", designation="3"), 40, 40)
    r = copier_pages(session, projet, [p1, p2], structure="=A9")
    x = next(a for a in projet.appareils if a.repere == "=A9+S01-X1")
    assert sorted(f.designation for f in x.fonctions if f.type == "borne") == ["1", "3"]  # celles des pages copiées
    assert len(r.pages) == 2


# --- API, ligne de commande, annulation --------------------------------------------------------------------------


def test_api_proprietes_numeroter_copier_deplacer_et_annuler(base):  # noqa: F811
    url, projet = base
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    ann = {"X-Tableau-Annulable": "1"}
    ids = [c.post(f"/projets/{projet}/pages", json={"numero": n, "structure": "=A1+S01"}).json()["id"] for n in ("1", "2", "3")]
    r = c.patch(f"/pages/{ids[0]}", json={"numero": "1a", "structure": "=A1+S01&EFS", "proprietes": {"x": "1"}}, headers=ann)
    assert r.status_code == 200, r.text
    noms = lambda: [p["nom_complet"] for p in c.get(f"/projets/{projet}/schema").json()["pages"]]  # noqa: E731
    assert "=A1+S01&EFS/1a" in noms()
    assert c.patch(f"/pages/{ids[1]}", json={"numero": "3"}).status_code == 422  # déjà pris
    assert c.patch(f"/pages/{ids[1]}", json={"x": 1}).status_code == 422
    # annuler rend la page
    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    assert "=A1+S01/1" in noms()
    # numéroter : aperçu puis écriture
    a = c.post(f"/projets/{projet}/numeroter-pages", json={"debut": 10, "pas": 10, "simuler": True}).json()
    assert [x["apres"] for x in a["lignes"]] == ["=A1+S01/10", "=A1+S01/20", "=A1+S01/30"] and a["conflits"] == 0
    assert noms() == ["=A1+S01/1", "=A1+S01/2", "=A1+S01/3"]
    a = c.post(f"/projets/{projet}/numeroter-pages", json={"pages": [ids[2]], "debut": 1, "simuler": True}).json()
    assert a["conflits"] == 1
    assert c.post(f"/projets/{projet}/numeroter-pages", json={"pages": [ids[2]], "debut": 1}).status_code == 422
    assert c.post(f"/projets/{projet}/numeroter-pages", json={"debut": 10, "pas": 10}, headers=ann).status_code == 200
    assert noms() == ["=A1+S01/10", "=A1+S01/20", "=A1+S01/30"]
    hist = c.get(f"/projets/{projet}/schema").json()["historique"]
    assert hist
    # copier, puis déplacer
    a = c.post(f"/projets/{projet}/copier-pages", json={"pages": [ids[0]], "structure": "=A2", "simuler": True}).json()
    assert a["lignes"][0]["apres"] == "=A2+S01/1"
    r = c.post(f"/projets/{projet}/copier-pages", json={"pages": [ids[0], ids[1]], "structure": "=A2"}, headers=ann).json()
    assert [p["nom_complet"] for p in r["pages"]] == ["=A2+S01/1", "=A2+S01/2"]
    r = c.post(f"/projets/{projet}/deplacer-pages", json={"pages": [ids[2]], "structure": "=A3"}, headers=ann).json()
    assert r["pages"][0]["nom_complet"] == "=A3+S01/30"
    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    assert "=A1+S01/30" in noms()
    lecture = TestClient(creer_app(url))
    assert lecture.post(f"/projets/{projet}/numeroter-pages", json={"debut": 1}).status_code == 403


def test_api_apercu_numeroter_et_deplacer_signale_le_verrou_d_un_autre(base):  # noqa: F811
    url, projet = base
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    paul = TestClient(creer_app(url, acteur="paul", ecriture=True))
    ids = [c.post(f"/projets/{projet}/pages", json={"numero": n, "structure": "=A1+S01"}).json()["id"] for n in ("1", "2", "3")]
    assert paul.post(f"/pages/{ids[2]}/verrou", json={"duree": 10}).status_code == 200
    a = c.post(f"/projets/{projet}/numeroter-pages", json={"debut": 10, "simuler": True}).json()
    assert a["bloquees"] == 1 and a["conflits"] == 0
    assert [x["bloquee"] is not None for x in a["lignes"]] == [False, False, True] and "paul" in a["lignes"][2]["bloquee"]
    assert c.post(f"/projets/{projet}/numeroter-pages", json={"debut": 10}).status_code == 409  # refus en bloc
    # sans la page bloquée (bouton « Retirer les pages bloquées » de l'éditeur) : écrit
    a = c.post(f"/projets/{projet}/numeroter-pages", json={"pages": ids[:2], "debut": 10, "simuler": True}).json()
    assert a["bloquees"] == 0
    assert c.post(f"/projets/{projet}/numeroter-pages", json={"pages": ids[:2], "debut": 10}).status_code == 200
    # paul n'est pas bloqué par son propre verrou
    a = paul.post(f"/projets/{projet}/numeroter-pages", json={"pages": [ids[2]], "debut": 30, "simuler": True}).json()
    assert a["bloquees"] == 0
    a = c.post(f"/projets/{projet}/deplacer-pages", json={"pages": ids[1:], "structure": "=A3", "simuler": True}).json()
    assert a["bloquees"] == 1 and [x["id"] for x in a["lignes"] if x["bloquee"]] == [ids[2]]


def test_cli_pages(base, capsys):  # noqa: F811
    from tableau.cli import main

    url, _projet = base
    for n in ("1", "2"):
        assert main(["--db", url, "--acteur", "DR", "page", "ajouter", "demo", "P1", n, "--structure", "=A1+S01"]) == 0
    assert main(["--db", url, "--acteur", "DR", "page", "modifier", "demo", "P1", "=A1+S01/2", "--numero", "5", "--propriete", "x=1"]) == 0
    assert "=A1+S01/5" in capsys.readouterr().out
    assert main(["--db", url, "--acteur", "DR", "page", "numeroter", "demo", "P1", "--debut", "10", "--simuler"]) == 0
    out = capsys.readouterr().out
    assert "=A1+S01/1" in out and "=A1+S01/10" in out
    assert main(["--db", url, "--acteur", "DR", "page", "copier", "demo", "P1", "=A1+S01/1", "--structure", "=A2"]) == 0
    assert "=A2+S01/1" in capsys.readouterr().out
    assert main(["--db", url, "--acteur", "DR", "page", "deplacer", "demo", "P1", "=A2+S01/1", "--structure", "=A3", "--numero", "7"]) == 0
    assert "=A3+S01/7" in capsys.readouterr().out
    assert main(["--db", url, "--acteur", "DR", "page", "numeroter", "demo", "P1", "=A1+S01/5", "--debut", "1"]) == 1  # conflit


# --- éditeur : registre d'actions, menus -------------------------------------------------------------------------


def test_editeur_menus_des_pages(registre):  # noqa: F811
    a, ctx, T = registre["actions"], registre["contextuels"], registre["T"]
    for i in ("couper_pages", "copier_pages", "coller_pages", "numeroter_pages"):
        assert a[i]["faire"] and all(T[x].get(a[i]["cle"]) for x in ("fr", "de", "en")), i
    assert a["couper_pages"]["ecriture"] and a["coller_pages"]["ecriture"] and a["numeroter_pages"]["ecriture"]
    assert not a["copier_pages"]["ecriture"]
    assert {"couper_pages", "copier_pages", "coller_pages", "numeroter_pages", "proprietes_page"} <= set(_ids(ctx["page"]))
    assert _ids(ctx["structure_pages"])[:2] == ["coller_pages", "numeroter_pages"]
    projet = next(m for m in registre["menus"] if m["cle"] == "menu_projet")
    assert "numeroter_pages" in _ids(projet["entrees"])
    for cle in ("op_numeroter", "op_copier", "proprietes_page_titre", "apercu_conflit", "apercu_bloquee",
                "apercu_retirer_bloquees", "coller_pages_titre"):
        assert all(T[x].get(cle) for x in ("fr", "de", "en")), cle
    assert T["de"]["a_numeroter_pages"] == "Seiten nummerieren…" and T["de"]["a_copier_pages"] == "Seiten kopieren"


def test_editeur_apercu_bloquees_retirer_puis_ecrire():
    """L'aperçu marque `×` les pages bloquées et ne propose pas l'écriture : son bouton les retire et refait l'aperçu
    sans elles (les numéros donnés page par page suivent) ; avec un conflit, seulement « OK »."""
    from .test_ui_barres_panneaux import _fonction, _js, _node

    js = _js()
    code = "\n".join(_fonction(js, n) for n in ("texteApercuPages", "confirmerApercuPages", "apercuPagesEcrivable"))
    r = _node(code + """
const t = (k, o) => k + (o ? JSON.stringify(o) : "");
const vus = [], envoyes = [];
let reponses;
const saisir = async (x) => { vus.push({ ok: x.ok, annuler: x.annuler, texte: x.texte }); return {}; };
const message = () => {};
const api = async (chemin, o) => { envoyes.push(o.body); return reponses.shift(); };
const ligne = (id, bloquee = null, conflit = false) => ({ id, avant: id, apres: id + "'", change: true, bloquee, conflit });
(async () => {
  reponses = [{ lignes: [ligne("a"), ligne("b", "verrouillée par paul")], conflits: 0, bloquees: 1 },
              { lignes: [ligne("a")], conflits: 0, bloquees: 0 }];
  const corps = await apercuPagesEcrivable("/x", { pages: ["a", "b"], numeros: ["7", "8"] }, false, "Écrire");
  reponses = [{ lignes: [ligne("a", null, true), ligne("b", "verrou")], conflits: 1, bloquees: 1 }];
  const refus = await apercuPagesEcrivable("/x", { debut: 1 }, false, "Écrire");
  console.log(JSON.stringify({ corps, refus, vus, envoyes }));
})();
""")
    assert r["corps"] == {"pages": ["a"], "numeros": ["7"]}
    assert r["envoyes"][1] == {"pages": ["a"], "numeros": ["7"], "simuler": True}
    premier, second, conflit = r["vus"]
    assert premier["ok"].startswith("apercu_retirer_bloquees") and "× b" in premier["texte"] and "verrouillée par paul" in premier["texte"]
    assert "apercu_bloquee" in premier["texte"] and premier["annuler"]
    assert second["ok"] == "Écrire"
    assert conflit["ok"] == "ok" and conflit["annuler"] is None and r["refus"] is None


def test_editeur_resultats_relances_apres_annulation():
    """Recette du 08/12 : après remplacer puis Ctrl+Z, l'onglet Résultats relance sa recherche (annuler, rétablir,
    modification ou verrou reçus en direct), sans prendre le focus."""
    from .test_ui_barres_panneaux import _fonction, _js

    js = _js()
    assert "relancerRecherche()" in _fonction(js, "rejouer")
    actualiser = _fonction(js, "actualiser")
    assert actualiser.index("relancerRecherche()") > actualiser.index("await recharger()")
    relance = _fonction(js, "relancerRecherche")
    assert "resultats.options?.terme" in relance and "chercherDansProjet(resultats.options, [], true)" in relance
    assert "focus({ preventScroll: true })" in relance and "rang >= 0" in relance
