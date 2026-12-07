"""Restes de l'inventaire (docs/architecture/restes.md, catégorie a) : remplacer le symbole d'une représentation posée,
propriétés du projet modifiables, zoom au saut du PDF, casse de la traduction, image des contacts d'une fonction non
posée, renvoi de paire d'une boîte noire d'un autre repère. Les tests de l'API tournent sur SQLite et, avec
`TABLEAU_TEST_PG_URL`, sur PostgreSQL (fixture `fabrique` de conftest.py)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from tableau.api import creer_app
from tableau.constats import texte_erreur
from tableau.db.base import ouvrir_session
from tableau.db.depot import ErreurDepot

from .test_edition_annuler_copier import _client, _fonctions, _page, _svg, base  # noqa: F401  (fixture)
from .test_ui_contextuels_accueil import _fonction, _js, registre  # noqa: F401  (fixture)


# --- remplacer le symbole (« Symbol austauschen » d'EPLAN) ------------------------------------------------------


def _alimentation(c, projet, page):
    f = _fonctions(c, projet)[("=A1+S01-G1", "sortie")]
    r = c.post(f"/pages/{page}/placements", json={"fonction": f["id"], "x": 50, "y": 50, "symbole": "alimentation-dc"})
    assert r.status_code == 200, r.text
    return f, r.json()["id"]


def test_remplacer_le_symbole_par_un_symbole_de_la_fonction(base):  # noqa: F811
    url, projet = base
    c = _client(url)
    page = _page(c, projet)
    f, pl = _alimentation(c, projet, page)
    assert {sy["code"] for sy in f["symboles"]} >= {"alimentation-dc", "alimentation-dc-2x"}
    assert 'data-symbole="alimentation-dc"' in _svg(c, page)
    # plus de points de connexion que l'ancien : refusé, comme EPLAN
    r = c.patch(f"/placements/{pl}", json={"symbole": "alimentation-dc-2x"})
    assert r.status_code == 422 and "4 points de connexion, plus que alimentation-dc (2)" in r.json()["detail"]
    # un symbole d'une autre fonction : refusé, la liste des possibles donnée
    r = c.patch(f"/placements/{pl}", json={"symbole": "bobine"})
    assert r.status_code == 422 and "incompatible" in r.json()["detail"]
    # en allemand
    r = c.patch(f"/placements/{pl}", json={"symbole": "alimentation-dc-2x"}, headers={"Accept-Language": "de"})
    assert r.status_code == 422 and "Symbol nicht getauscht" in r.json()["detail"]


def test_remplacer_le_symbole_garde_la_representation_et_s_annule(base):  # noqa: F811
    url, projet = base
    c = _client(url)
    page = _page(c, projet)
    f = _fonctions(c, projet)[("=A1+S01-G1", "sortie")]
    pl = c.post(f"/pages/{page}/placements", json={"fonction": f["id"], "x": 50, "y": 50, "symbole": "alimentation-dc-2x",
                                                   "variante": "B"}).json()["id"]
    r = c.patch(f"/placements/{pl}", json={"symbole": "alimentation-dc"}, headers={"X-Tableau-Annulable": "1"})
    assert r.status_code == 200, r.text
    assert r.json() == {"id": pl, "symbole": "alimentation-dc", "variante": "B", "variante_a": False}
    svg = _svg(c, page)
    assert 'data-symbole="alimentation-dc"' in svg and f'data-id="{pl}"' in svg and 'data-variante="B"' in svg
    rep = next(x for x in _fonctions(c, projet)[("=A1+S01-G1", "sortie")]["placements"] if x["id"] == pl)
    assert rep["page"] == page  # même représentation, sur la même page
    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    assert 'data-symbole="alimentation-dc-2x"' in _svg(c, page)
    # même symbole : rien ne change
    assert c.patch(f"/placements/{pl}", json={"symbole": "alimentation-dc-2x"}).json() == {
        "id": pl, "symbole": "alimentation-dc-2x", "variante": "B", "variante_a": False}
    assert TestClient(creer_app(url)).patch(f"/placements/{pl}", json={"symbole": "alimentation-dc"}).status_code == 403


def test_remplacer_le_symbole_variante_non_admise_revient_a_a(fabrique):
    """Le nouveau symbole n'admet pas la variante : elle revient à A, et la réponse le dit."""
    from tableau.db.bibliotheque import Symbole
    from tableau.db.depot_projets import ajouter_appareil, creer_projet
    from tableau.db.depot_schemas import creer_page, placer, remplacer_symbole

    from .test_projets import charger_demo

    with ouvrir_session(fabrique, "test") as s:
        charger_demo(s)
        p = creer_projet(s, "demo", "P1", "Projet un")
        g1 = ajouter_appareil(s, p, identifiant="-G1", structure="=A1+S01", article="volta:PS-24-5")
        page = creer_page(s, p, "1", structure="=A1+S01")
        f = next(x for x in g1.fonctions if x.nom == "sortie")
        pl = placer(s, page, f, 50, 50, "alimentation-dc-2x", variante="C")
        sy = s.query(Symbole).filter_by(code="alimentation-dc", profil_id=p.profil_id).one()
        sy.variantes = ["A", "B"]
        s.flush()
        assert remplacer_symbole(s, pl, "alimentation-dc") is True
        assert (pl.symbole.code, pl.rotation, pl.miroir) == ("alimentation-dc", 0, False)
        with pytest.raises(ErreurDepot) as e:
            remplacer_symbole(s, pl, "alimentation-dc-2x")
        assert "symbole non remplacé" in texte_erreur(e.value)


def test_cli_symbole_remplacer(fabrique, capsys):
    from tableau.cli import main
    from tableau.db.depot_projets import ajouter_appareil, creer_projet
    from tableau.db.depot_schemas import creer_page, placer

    from .test_projets import charger_demo

    with ouvrir_session(fabrique, "test") as s:
        charger_demo(s)
        p = creer_projet(s, "demo", "P1", "Projet un")
        g1 = ajouter_appareil(s, p, identifiant="-G1", structure="=A1+S01", article="volta:PS-24-5")
        page = creer_page(s, p, "1", structure="=A1+S01")
        placer(s, page, next(x for x in g1.fonctions if x.nom == "sortie"), 50, 50, "alimentation-dc-2x")
        s.commit()
    url = fabrique.kw["bind"].url.render_as_string(hide_password=False)
    assert main(["--db", url, "--acteur", "DR", "symbole", "remplacer", "demo", "P1", "=A1+S01/1", "alimentation-dc", "=A1+S01-G1"]) == 0
    assert "symbole alimentation-dc-2x remplacé par alimentation-dc, variante A" in capsys.readouterr().out


def test_editeur_remplacer_le_symbole(registre):  # noqa: F811
    a = registre["actions"]
    assert a["remplacer_symbole"]["faire"] and a["remplacer_symbole"]["raison"] == "r_un_symbole"
    js = _js()
    assert '"remplacer_symbole"' in js.split("const MENUS_CONTEXTUELS")[1].split("boite_noire:")[0]
    corps = _fonction(js, "remplacerSymbole")
    assert '`/placements/${o.id}`, "PATCH", { symbole: v.symbole }' in corps
    for langue in ("fr", "de", "en"):
        for cle in ("a_remplacer_symbole", "r_un_symbole", "symbole_remplace", "symbole_remplace_a", "nouveau_symbole"):
            assert registre["T"][langue].get(cle), (langue, cle)


# --- propriétés du projet (« Projekteigenschaften » d'EPLAN) ------------------------------------------------------


def test_api_modifier_les_proprietes_du_projet(base):  # noqa: F811
    url, projet = base
    c = _client(url)
    r = c.patch(f"/projets/{projet}", json={"titre": " Station de pompage ", "proprietes": {"client": "ACME", "commande": "C-42"}})
    assert r.status_code == 200, r.text
    assert r.json() == {"id": projet, "code": "P1", "titre": "Station de pompage", "proprietes": {"client": "ACME", "commande": "C-42"},
                        "traduction_saisie": {"projet": None, "active": False}}
    r = c.patch(f"/projets/{projet}", json={"proprietes": {"commande": "", "lieu": "Berne"}})
    assert r.json()["proprietes"] == {"client": "ACME", "lieu": "Berne"}  # vide : retirée, les autres gardées
    assert c.get("/profils/demo/projets/P1").json()["proprietes"] == {"client": "ACME", "lieu": "Berne"}
    assert next(x for x in c.get("/profils/demo/projets").json() if x["id"] == projet)["titre"] == "Station de pompage"
    assert c.patch(f"/projets/{projet}", json={"titre": ""}).status_code == 422
    assert c.patch(f"/projets/{projet}", json={}).status_code == 422
    assert c.patch(f"/projets/{projet}", json={"proprietes": {" ": "x"}}).status_code == 422
    r = c.patch(f"/projets/{projet}", json={"titre": ""}, headers={"Accept-Language": "en"})
    assert r.json()["detail"] == "project title expected"
    assert TestClient(creer_app(url)).patch(f"/projets/{projet}", json={"titre": "X"}).status_code == 403


def test_proprietes_du_projet_annulables(base):  # noqa: F811
    url, projet = base
    c = _client(url)
    c.patch(f"/projets/{projet}", json={"titre": "Autre titre"}, headers={"X-Tableau-Annulable": "1"})
    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    assert c.get("/profils/demo/projets/P1").json()["titre"] == "Projet un"


def test_cli_projet_modifier(fabrique, capsys):
    from tableau.cli import main
    from tableau.db.depot_projets import creer_projet

    from .test_projets import charger_demo

    with ouvrir_session(fabrique, "test") as s:
        charger_demo(s)
        creer_projet(s, "demo", "P1", "Projet un", proprietes={"client": "ACME"})
        s.commit()
    url = fabrique.kw["bind"].url.render_as_string(hide_password=False)
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "projet", "modifier", "demo", "P1", "--titre", "Pompage", "--propriete", "commande=C-1",
                 "--propriete", "client="]) == 0
    sortie = capsys.readouterr().out
    assert "projet P1 « Pompage »" in sortie and "commande = C-1" in sortie and "client" not in sortie


def test_pdf_zoom_au_saut(session):
    """« Zoom verwenden » de l'export PDF d'EPLAN : le renvoi d'interruption mène à une vue de 120 mm de haut centrée
    sur l'interruption visée (`/FitR`) ; sans zoom, la page entière ; le sommaire mène toujours à la page entière."""
    pypdf = pytest.importorskip("pypdf")
    try:
        import cairosvg  # noqa: F401
    except (ImportError, OSError):
        pytest.skip("cairo absent")
    import io

    from tableau.db.depot_schemas import ajouter_interruption, calculer_schema, creer_page
    from tableau.exports.pdf import exporter_pdf, liens_du_svg, points_des_liens
    from tableau.schemas.rendu import rendre_page

    from .test_cables import _scene

    scene = _scene(session)
    p = scene["projet"]
    page2 = creer_page(session, p, "2", "Suite", "=A1+S01")
    ajouter_interruption(session, scene["page"], "L1", 150, 100, "droite")
    ajouter_interruption(session, page2, "L1", 200, 150, "gauche")
    svg = rendre_page(scene["page"], calculer_schema(session, p))
    assert [n for n, _ in liens_du_svg(svg)] == ["=A1+S01/2"] and points_des_liens(svg) == [(200.0, 150.0)]

    def destinations(pdf):
        lecteur = pypdf.PdfReader(io.BytesIO(pdf))
        sortie = []
        for a in lecteur.pages[0].get("/Annots") or []:
            o = a.get_object()
            d = o["/Dest"] if "/Dest" in o else o["/A"]["/D"]
            sortie.append((lecteur.get_page_number(d[0].get_object()), str(d[1]), [round(float(v), 1) for v in d[2:]]))
        return sortie, lecteur

    entiere, _ = destinations(exporter_pdf(session, p))
    assert entiere and all(fit != "/FitR" for _rang, fit, _ in entiere)
    zoomees, lecteur = destinations(exporter_pdf(session, p, zoom=120))
    (rang, fit, (gauche, bas, droite, haut)), = zoomees
    assert (rang, fit) == (1, "/FitR")
    boite = lecteur.pages[1].mediabox
    echelle = float(boite.width) / 420  # page A3 paysage, 420 mm de large
    assert round((haut - bas) / echelle) == 120  # vue de 120 mm de haut
    assert round((droite - gauche) / (haut - bas), 2) == round(float(boite.width) / float(boite.height), 2)  # proportions
    cx, cy = (gauche + droite) / 2 / echelle, (float(boite.top) - (haut + bas) / 2) / echelle
    assert round(cx) == 200 and round(cy) == 150  # centrée sur l'interruption visée
    with pytest.raises(ErreurDepot):
        exporter_pdf(session, p, zoom=0)


def test_api_et_cli_du_zoom_pdf(base):  # noqa: F811
    pytest.importorskip("pypdf")
    try:
        import cairosvg  # noqa: F401
    except (ImportError, OSError):
        pytest.skip("cairo absent")
    url, projet = base
    c = _client(url)
    _page(c, projet)
    assert c.get(f"/projets/{projet}/pdf", params={"zoom": 120}).status_code == 200
    assert c.get(f"/projets/{projet}/pdf", params={"zoom": -1}).status_code == 422
    from tableau.cli import construire_parseur

    args = construire_parseur().parse_args(["pdf", "demo", "P1", "--zoom"])
    assert args.zoom == 120.0
    assert construire_parseur().parse_args(["pdf", "demo", "P1"]).zoom is None


def test_editeur_export_pdf_reglages(registre):  # noqa: F811
    corps = _fonction(_js(), "ouvrirPdf")
    assert 'lireMemo("tableau.pdf")' in corps and "zoom: String(hauteur)" in corps and "signets: v.signets" in corps
    for langue in ("fr", "de", "en"):
        for cle in ("pdf_signets", "pdf_signets_structure", "pdf_signets_type", "pdf_signets_plat", "pdf_zoom", "pdf_zoom_hauteur"):
            assert registre["T"][langue].get(cle), (langue, cle)


# --- désignations de tous les points d'une borne (« Anschlussbezeichnungen (alle) ») ----------------------------


def _points_x1(c, projet):
    x1 = next(a for a in c.get(f"/projets/{projet}/schema").json()["appareils"] if a["repere"] == "=A1+S01-X1")
    return x1["id"], [f["points"] for f in x1["fonctions"] if f["type"] == "borne"]


def test_designations_de_tous_les_points_des_bornes(base):  # noqa: F811
    url, projet = base
    c = _client(url)
    x1, avant = _points_x1(c, projet)
    n = len(avant[0])
    assert n >= 1 and all(len(p) == n for p in avant)
    nouvelles = [f"P{i}" for i in range(1, n + 1)]
    r = c.patch(f"/appareils/{x1}/bornes", json={"valeurs": {"points": "¶".join(nouvelles)}})
    assert r.status_code == 200, r.text
    assert _points_x1(c, projet)[1] == [nouvelles] * len(avant)
    r = c.patch(f"/appareils/{x1}/bornes", json={"selection": "1", "valeurs": {"points": ";".join(["Q"] * n)}})
    assert r.status_code == 200 and _points_x1(c, projet)[1][0] == ["Q"] * n
    # autant de désignations que de points, aucune vide : sinon rien n'est écrit
    r = c.patch(f"/appareils/{x1}/bornes", json={"valeurs": {"points": ";".join(["Z"] * (n + 1)), "texte": "x"}})
    assert r.status_code == 422 and f"{n} points de connexion, {n + 1} désignations" in r.json()["detail"]
    assert c.patch(f"/appareils/{x1}/bornes", json={"valeurs": {"points": "A;;B"}}).status_code == 422
    assert c.patch(f"/appareils/{x1}/bornes", json={"valeurs": {"points": 3}}).status_code == 422
    assert _points_x1(c, projet)[1][0] == ["Q"] * n
    r = c.patch(f"/appareils/{x1}/bornes", json={"valeurs": {"points": ";".join(["Z"] * (n + 1))}},
                headers={"Accept-Language": "de"})
    assert "Anschlüsse" in r.json()["detail"]


def test_cli_et_editeur_points_des_bornes(registre):  # noqa: F811
    from tableau.cli import construire_parseur

    args = construire_parseur().parse_args(["bornier", "modifier", "demo", "P1", "=A1+S01-X1", "--points", "1¶2"])
    assert args.points == "1¶2"
    corps = _fonction(_js(), "proprietesDesBornes")
    assert "valeurs.points = v.points" in corps
    for langue in ("fr", "de", "en"):
        assert "¶" in registre["T"][langue]["points_bornes"]


# --- image des contacts d'une fonction non posée -----------------------------------------------------------------


def test_image_des_contacts_d_une_fonction_non_posee(session):
    """Le contact du relais n'est posé nulle part : l'image des contacts sous la bobine le dessine quand même (dessin
    « image des contacts » du symbole que la sélection de symboles proposerait), sans renvoi."""
    from tableau.db.bibliotheque import Symbole
    from tableau.db.depot_projets import ajouter_appareil, creer_projet
    from tableau.db.depot_schemas import calculer_schema, creer_page, placer, symboles_pour
    from tableau.schemas.rendu import rendre_page

    from .test_projets import charger_demo

    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Projet")
    k1 = ajouter_appareil(session, p, identifiant="-K1", structure="=A1+S01", article="volta:RL-24-1W")
    page = creer_page(session, p, "1", "", "=A1+S01")
    bobine = next(f for f in k1.fonctions if f.est_principale)
    contact = next(f for f in k1.fonctions if not f.est_principale)
    placer(session, page, bobine, 50, 50)
    for sy in symboles_pour(session, contact, "multipolaire"):
        sy.image_contacts = '<svg viewBox="0 0 5 10"><line x1="0" y1="0" x2="5" y2="10"/></svg>'
    session.flush()
    sc = calculer_schema(session, p)
    [e] = [x for x in next(iter(sc.miroirs.values())) if x.fonction == contact.nom]
    assert e.renvoi is None and e.image
    svg = rendre_page(page, sc)
    assert 'class="image-contacts"' in svg
    # sans dessin « image des contacts » au symbole : le texte seul, comme avant
    for sy in session.query(Symbole).filter(Symbole.image_contacts.isnot(None)):
        sy.image_contacts = None
    session.flush()
    [e] = [x for x in next(iter(calculer_schema(session, p).miroirs.values())) if x.fonction == contact.nom]
    assert e.image is None


# --- casse de la traduction (réglages de la traduction d'EPLAN) ----------------------------------------------------


def test_dictionnaire_casse_respectee_et_casse_de_sortie():
    from tableau.traduction import Dictionnaire, Entree

    d = Dictionnaire.depuis([Entree("fr", "Moteur", {"de": "Motor", "en": "Motor"}), Entree("fr", "de", {"de": "der", "en": "of the"}),
                             Entree("fr", "pompe", {"de": "Pumpe", "en": "pump"}), Entree("fr", "PLC", {}, ne_pas_traduire=True)])
    # sans « respecter la casse » (défaut, comme EPLAN) : « moteur » trouve « Moteur »
    assert d.traduire_texte("moteur", "fr", "de").texte == "Motor"
    c = d.regle(casse=True)
    assert c.traduire_texte("moteur", "fr", "de").texte is None and c.traduire_texte("Moteur", "fr", "de").texte == "Motor"
    assert c.traduire_texte("Pompe", "fr", "de", "mot").manquants == ("Pompe",)
    assert d.entrees is c.entrees and not d.casse  # mêmes entrées, l'original inchangé
    # casse de la sortie
    assert d.regle(sortie="majuscules").traduire_texte("Moteur de pompe", "fr", "de", "mot").texte == "MOTOR DER PUMPE"
    assert d.regle(sortie="minuscules").traduire_texte("Moteur de pompe", "fr", "de", "mot").texte == "motor der pumpe"
    assert d.regle(sortie="initiale").traduire_texte("pompe de Moteur", "fr", "en", "mot").texte == "Pump of the Motor"
    assert d.regle(sortie="majuscules").traduire_texte("{{+a1}} pompe PLC", "fr", "en", "mot").texte == "+a1 PUMP PLC"  # exclus tels quels
    assert d.regle(sortie="initiale").traduire_texte("{{-k1}} pompe", "fr", "en", "mot").texte == "-k1 pump"  # commence par une partie exclue
    with pytest.raises(ValueError):
        d.regle(sortie="titre")


def test_traduire_le_projet_avec_la_casse(session):
    from tableau.db.depot_projets import creer_projet
    from tableau.db.depot_schemas import ajouter_objet, creer_page
    from tableau.db.traduction import lignes_a_traduire, traduire_projet
    from tableau.standard.schema import RegleTraduction
    from tableau.traduction import Dictionnaire, Entree

    from .test_projets import charger_demo

    assert (RegleTraduction().casse, RegleTraduction().casse_sortie) == (False, "dictionnaire")
    with pytest.raises(ValueError):
        RegleTraduction(casse_sortie="titre")
    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Projet")
    page = creer_page(session, p, "1", "", "=A1+S01")
    a = ajouter_objet(session, page, "texte", 50, 10, "moteur")
    b = ajouter_objet(session, page, "texte", 50, 20, "Moteur")
    session.flush()
    d = Dictionnaire.depuis([Entree("fr", "Moteur", {"de": "Motor", "en": "Motor"})])
    r = traduire_projet(session, p, d, ["de"], simuler=True, casse=True)
    assert [x[2] for x in r.traduits] == ["Motor"] and r.absents == [("fr", "moteur")]
    assert lignes_a_traduire(session, p, d, ["fr", "de"]) == []  # réglage du standard : casse ignorée, tout est connu
    traduire_projet(session, p, d, ["de"], sortie="majuscules")
    assert a.textes["de"] == b.textes["de"] == "MOTOR"
    with pytest.raises(ErreurDepot):
        traduire_projet(session, p, d, ["en"], sortie="titre")


def test_editeur_traduire_avec_la_casse(registre):  # noqa: F811
    corps = _fonction(_js(), "traduireProjet")
    assert "casse_sortie: v.casse_sortie" in corps and "casse: true" in corps
    for langue in ("fr", "de", "en"):
        for cle in ("casse_sortie", "casse_dictionnaire", "casse_majuscules", "casse_minuscules", "casse_initiale", "respecter_casse"):
            assert registre["T"][langue].get(cle), (langue, cle)
    assert all("ß" not in v for v in registre["T"]["de"].values() if isinstance(v, str))


def test_editeur_proprietes_du_projet_modifiables(registre):  # noqa: F811
    corps = _fonction(_js(), "proprietesProjet")
    assert '`/projets/${etat.projet}`, "PATCH", corps' in corps and "if (!etat.ecriture)" in corps
    for langue in ("fr", "de", "en"):
        for cle in ("proprietes_projet_aide", "nouvelle_propriete", "nouvelle_propriete_indication", "valeur_propriete",
                    "projet_modifie", "titre_projet", "appliquer"):
            assert registre["T"][langue].get(cle), (langue, cle)
