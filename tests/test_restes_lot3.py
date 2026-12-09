"""Restes de l'inventaire, lot 3 (docs/architecture/restes.md) : traduction à la saisie, mots-clés à paramètre `%0` du
dictionnaire, PDF avec les documents liés (zip) et signets par appareil, contraste des couleurs tirées des données,
rattachement d'une insertion de macro faite avant le lien, images de l'archive EDZ. Les tests de l'API tournent sur
SQLite et, avec `TABLEAU_TEST_PG_URL`, sur PostgreSQL (fixture `fabrique` de conftest.py)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from tableau.api import creer_app
from tableau.cli import main
from tableau.db.base import ouvrir_session
from tableau.db.depot_bibliotheque import dictionnaire_du_profil
from tableau.db.depot_projets import ajouter_appareil, creer_projet, repere_structure
from tableau.db.depot_schemas import ajouter_objet, creer_page, modifier_texte
from tableau.db.traduction import lignes_a_traduire, traduire_a_la_saisie, traduire_projet
from tableau.traduction import Dictionnaire, Entree, gabarit_parametres

from .conftest import PROFIL_DEMO
from .test_edition_annuler_copier import _client, base  # noqa: F401  (fixture)
from .test_ui_contextuels_accueil import registre  # noqa: F401  (fixture)
from .test_projets import charger_demo

S01 = "=A1+S01"


# --- mots-clés à paramètre `%0` du dictionnaire ----------------------------------------------------------------------


def _dico(*entrees: Entree) -> Dictionnaire:
    return Dictionnaire.depuis(entrees)


def test_mot_cle_a_parametre_traduit_le_nombre():
    d = _dico(Entree("fr", "Moteur %0", {"de": "Motor %0", "en": "Motor %0"}),
              Entree("fr", "Borne à %0 points, %1 mm²", {"de": "Klemme mit %0 Anschlüssen, %1 mm²"}),
              Entree("fr", "%1 sur %0", {"de": "%0 von %1"}))
    assert d.traduire_texte("Moteur 3", "fr", "de").texte == "Motor 3"
    assert d.traduire_texte("moteur  12,5", "fr", "en").texte == "Motor 12,5"  # casse et espaces ignorés, décimal
    assert d.traduire_texte("Borne à 4 points, 2.5 mm²", "fr", "de").texte == "Klemme mit 4 Anschlüssen, 2.5 mm²"
    assert d.traduire_texte("2 sur 7", "fr", "de").texte == "7 von 2"           # l'ordre des paramètres compte
    # sans nombre, le mot-clé ne vaut pas ; au-delà de 10 chiffres non plus (comme EPLAN)
    assert d.traduire_texte("Moteur", "fr", "de").texte is None
    assert d.traduire_texte("Moteur 12345678901", "fr", "de").texte is None


def test_l_entree_exacte_passe_avant_le_mot_cle_a_parametre():
    d = _dico(Entree("fr", "Moteur %0", {"de": "Motor %0"}), Entree("fr", "Moteur 9", {"de": "Hauptmotor"}),
              Entree("fr", "Moteur %0 kW", {"de": "%0-kW-Motor"}))
    assert d.traduire_texte("Moteur 9", "fr", "de").texte == "Hauptmotor"
    assert d.traduire_texte("Moteur 4", "fr", "de").texte == "Motor 4"
    assert d.traduire_texte("Moteur 4 kW", "fr", "de").texte == "4-kW-Motor"  # le plus précis
    # en segment « phrase » et « mot » aussi ; la casse respectée si demandée
    assert d.traduire_texte("Moteur 4. Moteur 9.", "fr", "de", "phrase").texte == "Motor 4. Hauptmotor."
    assert d.regle(casse=True).traduire_texte("moteur 4", "fr", "de").texte is None


def test_liste_des_manquants_avec_parametres():
    assert gabarit_parametres("Moteur 3 de 2,5 kW") == ("Moteur %0 de %1 kW", ["3", "2,5"])
    assert gabarit_parametres("Moteur") == ("Moteur", [])
    assert gabarit_parametres("Code 123456789012") == ("Code 123456789012", [])


@pytest.fixture
def projet_demo(session):
    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Projet multilingue")
    repere_structure(session, p, "=", "A1", {"fr": "Armoire principale"})
    repere_structure(session, p, "+", "S01", {"fr": "Commande"})
    session.flush()
    return p


def test_traduction_du_projet_et_export_avec_parametres(projet_demo, session):
    p = projet_demo
    m3 = ajouter_appareil(session, p, identifiant="-M3", structure=S01, libelle="Moteur 3")
    ajouter_appareil(session, p, identifiant="-M4", structure=S01, libelle="Pompe 4")
    ajouter_appareil(session, p, identifiant="-M5", structure=S01, libelle="Pompe 5")
    session.flush()
    d = dictionnaire_du_profil(session, p.profil)
    traduire_projet(session, p, d)
    assert m3.libelle == {"fr": "Moteur 3", "de": "Motor 3", "en": "Motor 3"}   # « Moteur %0 » du profil de démo
    # la liste des manquants : « Pompe %0 » une seule fois, comme EPLAN
    lignes = [s for _l, s, _c in lignes_a_traduire(session, p, d)]
    assert "Pompe %0" in lignes and "Pompe 4" not in lignes and lignes.count("Pompe %0") == 1


# --- traduction à la saisie (« Bei Eingabe übersetzen ») -------------------------------------------------------------


def test_traduction_a_la_saisie_desactivee_par_defaut(projet_demo, session):
    p = projet_demo
    assert traduire_a_la_saisie(p) is False
    ap = ajouter_appareil(session, p, identifiant="-S1", structure=S01, libelle="Arrêt d'urgence")
    session.flush()
    assert ap.libelle == {"fr": "Arrêt d'urgence"}


def test_traduction_a_la_saisie_remplit_les_autres_langues(projet_demo, session):
    p = projet_demo
    p.traduction_saisie = True
    session.flush()
    ap = ajouter_appareil(session, p, identifiant="-S1", structure=S01, libelle="Arrêt d'urgence")
    page = creer_page(session, p, "1", "Commande", S01)
    texte = ajouter_objet(session, page, "texte", 50, 40, "Moteur 7")
    inconnu = ajouter_objet(session, page, "note", 50, 60, "Texte inconnu")
    session.flush()
    assert ap.libelle == {"fr": "Arrêt d'urgence", "de": "Not-Halt", "en": "Emergency stop"}
    assert page.nom == {"fr": "Commande", "de": "Steuerteil", "en": "Control"}
    assert texte.textes == {"fr": "Moteur 7", "de": "Motor 7", "en": "Motor 7"}
    assert inconnu.textes is None                                  # absent du dictionnaire : rien
    # une langue saisie à la main n'est pas écrasée
    modifier_texte(session, texte, textes={"de": "Antrieb 7"})
    modifier_texte(session, texte, contenu="Moteur 8")
    assert texte.textes == {"fr": "Moteur 8", "de": "Antrieb 7", "en": "Motor 8"}  # « en » suit, « de » reste
    # le texte source change : la traduction du dictionnaire suit ; sans entrée, elle s'en va
    ap.libelle = {**ap.libelle, "fr": "Commande"}
    session.flush()
    assert ap.libelle == {"fr": "Commande", "de": "Steuerteil", "en": "Control"}
    ap.libelle = {**ap.libelle, "fr": "Rien de connu"}
    session.flush()
    assert ap.libelle == {"fr": "Rien de connu"}


def test_traduction_a_la_saisie_par_le_standard_et_le_projet(projet_demo, session):
    from tableau.db.depot_projets import moteur_projet

    p = projet_demo
    regle = moteur_projet(p).standard.traduction
    object.__setattr__(regle, "a_la_saisie", True)
    try:
        assert traduire_a_la_saisie(p) is True
        p.traduction_saisie = False                                 # le projet l'emporte sur le standard
        assert traduire_a_la_saisie(p) is False
    finally:
        object.__setattr__(regle, "a_la_saisie", False)


def test_traduction_a_la_saisie_api_et_cli(base, tmp_path, capsys):  # noqa: F811
    url, projet = base
    c = _client(url)
    r = c.patch(f"/projets/{projet}", json={"traduction_saisie": "oui"})
    assert r.status_code == 422
    r = c.patch(f"/projets/{projet}", json={"traduction_saisie": True})
    assert r.status_code == 200, r.text
    assert r.json()["traduction_saisie"] == {"projet": True, "active": True}
    assert c.get(f"/projets/{projet}/schema").json()["traduction_saisie"]["active"] is True
    ap = next(a for a in c.get(f"/projets/{projet}/schema").json()["appareils"] if a["repere"] == "=A1+S01-K1")
    r = c.patch(f"/projets/{projet}/appareils", json={"appareils": [ap["id"]], "valeurs": {"libelle": "Commande"}})
    assert r.status_code == 200, r.text
    ap = next(a for a in c.get("/profils/demo/projets/P1").json()["appareils"] if a["repere"] == "=A1+S01-K1")
    assert ap["libelle"] == {"fr": "Commande", "de": "Steuerteil", "en": "Control"}
    # retour au réglage du standard (désactivé)
    assert c.patch(f"/projets/{projet}", json={"traduction_saisie": None}).json()["traduction_saisie"] == {
        "projet": None, "active": False}
    # ligne de commande
    assert main(["--db", url, "--acteur", "test", "projet", "modifier", "demo", "P1", "--traduction-saisie", "oui"]) == 0
    assert "traduction à la saisie : active" in capsys.readouterr().out
    assert main(["--db", url, "--acteur", "test", "projet", "modifier", "demo", "P1", "--traduction-saisie", "standard"]) == 0
    assert "inactive (réglage du standard)" in capsys.readouterr().out


# --- PDF : signets par appareil, documents liés -------------------------------------------------------------------


def _outils_pdf():
    pypdf = pytest.importorskip("pypdf")
    try:
        import cairosvg  # noqa: F401
    except (ImportError, OSError):
        pytest.skip("cairo absent")
    return pypdf


def _arbre(lecteur, liste=None):
    out = []
    for x in lecteur.outline if liste is None else liste:
        if isinstance(x, list):
            out[-1] = (*out[-1], _arbre(lecteur, x))
        else:
            out.append((x.title, lecteur.get_destination_page_number(x), str(x["/Type"])))
    return out


def test_pdf_signets_par_appareil(session):
    import io

    from tableau.exports.pdf import exporter_pdf

    from .test_cables import _scene

    pypdf = _outils_pdf()
    scene = _scene(session)
    p = scene["projet"]
    sans = _arbre(pypdf.PdfReader(io.BytesIO(exporter_pdf(session, p))))
    assert all(t[0] != "Appareils" for t in sans)                       # désactivés par défaut
    lecteur = pypdf.PdfReader(io.BytesIO(exporter_pdf(session, p, appareils=True, zoom=120)))
    racine = next(t for t in _arbre(lecteur) if t[0] == "Appareils")
    appareils = {t[0].split()[0]: t for t in racine[3]}
    assert set(appareils) == {"=A1+FELD-B1", "=A1+S01-X1"}
    reps = [t[0] for t in appareils["=A1+S01-X1"][3]]                 # bornes sur la page 1 : page et colonne
    assert reps and all(r.startswith("=A1+S01/1.") for r in reps)
    assert {t[2] for t in appareils["=A1+S01-X1"][3]} == {"/FitR"}     # zoomé sur la représentation
    sans_zoom = _arbre(pypdf.PdfReader(io.BytesIO(exporter_pdf(session, p, appareils=True))))
    racine = next(t for t in sans_zoom if t[0] == "Appareils")
    assert {t[2] for a in racine[3] for t in a[3]} == {"/Fit"}         # sans zoom : la page entière
    p.langue = "de"
    assert any(t[0] == "Betriebsmittel" for t in _arbre(pypdf.PdfReader(io.BytesIO(exporter_pdf(session, p, appareils=True)))))


def test_pdf_documents_lies_dans_un_zip(session, tmp_path):
    import io
    import zipfile

    from tableau.exports.pdf import exporter_pdf_documents

    from .test_cables import _scene

    pypdf = _outils_pdf()
    scene = _scene(session)
    p, page = scene["projet"], scene["page"]
    dossier = tmp_path / "docs"
    (dossier / "notices").mkdir(parents=True)
    (dossier / "notices" / "relais.pdf").write_bytes(b"%PDF-1.4 notice")
    (dossier / "plan.pdf").write_bytes(b"%PDF-1.4 plan")
    autre = tmp_path / "ailleurs" / "plan.pdf"
    autre.parent.mkdir()
    autre.write_bytes(b"%PDF-1.4 autre plan")
    (tmp_path / "secret.txt").write_text("secret")
    ajouter_objet(session, page, "texte", 40, 20, "Notice", lien="notices/relais.pdf")
    ajouter_objet(session, page, "texte", 40, 30, "Plan", lien="plan.pdf")
    ajouter_objet(session, page, "texte", 40, 40, "Autre plan", lien=str(autre))
    ajouter_objet(session, page, "texte", 40, 50, "Hors du dossier", lien="../secret.txt")
    ajouter_objet(session, page, "texte", 40, 60, "Absent", lien="absent.pdf")
    ajouter_objet(session, page, "texte", 40, 70, "Site", lien="https://exemple.ch")
    contenu, rapport = exporter_pdf_documents(session, p, dossier=dossier, absolus=True)
    z = zipfile.ZipFile(io.BytesIO(contenu))
    assert sorted(z.namelist()) == ["P1.pdf", "documents/plan-2.pdf", "documents/plan.pdf", "documents/relais.pdf"]
    assert z.read("documents/relais.pdf") == b"%PDF-1.4 notice" and z.read("documents/plan-2.pdf") == b"%PDF-1.4 autre plan"
    assert rapport.absents == ["absent.pdf"] and rapport.refuses == ["../secret.txt"]
    lecteur = pypdf.PdfReader(io.BytesIO(z.read("P1.pdf")))
    actions = set()
    for a in lecteur.pages[0].get("/Annots") or []:
        o = a.get_object()
        if "/A" in o:
            actions.add((str(o["/A"]["/S"]), str(o["/A"].get("/F") or o["/A"].get("/URI"))))
            assert str(o["/Contents"]) == str(o["/A"].get("/F") or o["/A"].get("/URI"))  # info-bulle (EPLAN 2027)
    assert {("/Launch", "documents/relais.pdf"), ("/Launch", "documents/plan.pdf"), ("/Launch", "documents/plan-2.pdf"),
            ("/Launch", "absent.pdf"), ("/URI", "https://exemple.ch")} <= actions
    # sans chemins absolus permis (API) : le document hors du dossier est refusé, son lien gardé
    _contenu, rapport = exporter_pdf_documents(session, p, dossier=dossier, absolus=False)
    assert str(autre) in rapport.refuses and "documents/plan-2.pdf" not in rapport.fichiers


def test_pdf_documents_api_et_cli(base, tmp_path, capsys):  # noqa: F811
    import io
    import json
    import zipfile
    from urllib.parse import unquote

    _outils_pdf()
    url, projet = base
    c = _client(url)
    page = c.post(f"/projets/{projet}/pages", json={"numero": "9", "nom": "Docs", "structure": S01}).json()["id"]
    r = c.post(f"/pages/{page}/objets", json={"type": "texte", "x": 40, "y": 40, "contenu": "Notice", "lien": "notice.pdf"})
    assert r.status_code == 200, r.text
    secret = tmp_path / "secret.txt"
    secret.write_text("secret")
    r = c.post(f"/pages/{page}/objets", json={"type": "texte", "x": 40, "y": 60, "contenu": "Secret", "lien": str(secret)})
    assert r.status_code == 200, r.text
    r = c.get(f"/projets/{projet}/pdf", params={"documents": "true", "appareils": "true"})
    assert r.status_code == 200 and r.headers["content-type"] == "application/zip"
    rapport = json.loads(unquote(r.headers["X-Tableau-Documents"]))
    assert str(secret) in rapport["refuses"]                          # l'API ne lit jamais un chemin absolu
    assert "notice.pdf" in rapport["absents"]                         # profil sans dossier : rien à copier
    assert zipfile.ZipFile(io.BytesIO(r.content)).namelist() == ["P1.pdf"]
    (tmp_path / "notice.pdf").write_bytes(b"%PDF notice")
    sortie = tmp_path / "sortie"
    sortie.mkdir()
    assert main(["--db", url, "pdf", "demo", "P1", "--documents", str(tmp_path), "--sortie", str(sortie),
                 "--signets-appareils"]) == 0
    assert "2 document(s) lié(s)" in capsys.readouterr().out          # la ligne de commande lit aussi l'absolu
    assert sorted(zipfile.ZipFile(sortie / "P1.zip").namelist()) == ["P1.pdf", "documents/notice.pdf", "documents/secret.txt"]


# --- rattacher une insertion de macro faite avant le lien -----------------------------------------------------------


def _pose_sans_lien(session, copie_demo, x=50, y=40):
    """« Départ relais » posé sans lien vers sa macro (comme une insertion faite avant la table des insertions)."""
    from tableau.db.depot_macros import inserer_macro, insertions, oublier_insertion

    profil = charger_demo(session, copie_demo)
    projet = creer_projet(session, "demo", "P1", "Projet un")
    page = creer_page(session, projet, "1", "Départs", S01)
    inserer_macro(session, page, "depart-relais", x, y, valeurs={"libelle": "Ventilateur"})
    (ins,) = insertions(session, projet)
    oublier_insertion(session, ins)
    return profil, projet, page


def test_rattacher_un_contenu_a_sa_macro_puis_le_mettre_a_jour(session, copie_demo):
    from tableau.db.depot import ErreurDepot
    from tableau.db.depot_macros import (_objets_zone, actualiser_insertion, etat_insertion, insertions,
                                         rattacher_insertion)

    from .test_macros import _ap, _modifier_macro, _recharger

    profil, projet, page = _pose_sans_lien(session, copie_demo)
    assert insertions(session, projet) == []
    objets = _objets_zone(page, 0, 0, 200, 200)
    apercu = rattacher_insertion(session, page, "depart-relais", objets, valeurs={"libelle": "Ventilateur"}, simuler=True)
    assert (apercu.x, apercu.y) == (50, 40)                           # point d'insertion recalé sur les symboles
    assert apercu.appareils == {"-F1": "=A1+S01-F1", "-K1": "=A1+S01-K1", "-X1": "=A1+S01-X1"}
    assert apercu.non_retrouves == [] and insertions(session, projet) == []
    r = rattacher_insertion(session, page, "depart-relais", objets, valeurs={"libelle": "Ventilateur"})
    (ins,) = insertions(session, projet)
    assert ins is r.insertion and etat_insertion(session, ins) == "perimee" and (ins.x, ins.y) == (50, 40)
    with pytest.raises(ErreurDepot, match="déjà partie d'une macro"):
        rattacher_insertion(session, page, "depart-relais", objets)
    # la macro change : la mise à jour reprend le contenu rattaché, repères et texte du projet gardés
    k1 = _ap(projet, "=A1+S01-K1")
    k1.libelle = {"fr": "Relais à moi"}
    session.flush()
    _modifier_macro(copie_demo, "depart-relais.yaml", ('- {type: texte, x: 10, y: 0, contenu: "{libelle}"}',
                                                       '- {type: texte, x: 10, y: 0, contenu: "Départ {libelle}"}'))
    _recharger(session, profil, copie_demo)
    rap = actualiser_insertion(session, ins)
    assert rap.etat == "actualisee" and sorted(rap.conserves) == ["=A1+S01-F1", "=A1+S01-K1", "=A1+S01-X1"]
    assert not rap.ajoutes and not rap.supprimes
    session.expire_all()
    assert _ap(projet, "=A1+S01-K1").libelle == {"fr": "Relais à moi"}
    textes = [o for o in page.objets if o.type == "texte"]
    assert [(o.x, o.contenu) for o in textes] == [(60, "Départ Ventilateur")]  # le texte de la macro à jour, posé une fois
    assert etat_insertion(session, insertions(session, projet)[0]) == "a_jour"


def test_rattacher_par_un_bord_de_macro(session, copie_demo):
    from tableau.db.depot import ErreurDepot
    from tableau.db.depot_macros import insertions, poser_bord_macro, rattacher_insertion

    _profil, projet, page = _pose_sans_lien(session, copie_demo, 100, 60)
    bord = poser_bord_macro(session, page, 90, 55, 45, 100, "depart-relais", "A", insertion=(100, 60))
    r = rattacher_insertion(session, page, bord=bord, valeurs={"libelle": "Ventilateur"})
    assert (r.macro, r.variante, r.x, r.y) == ("depart-relais", "A", 100, 60)
    (ins,) = insertions(session, projet)
    assert ["bord_macro", str(bord.id)] in ins.objets and bord.usage == "referencant"
    # macro de page, objets d'une autre page, rien à recaler : refusés
    with pytest.raises(ErreurDepot, match="macro à rattacher attendue"):
        rattacher_insertion(session, page, None, [])
    autre = creer_page(session, projet, "2", "Autre", S01)
    t = ajouter_objet(session, autre, "texte", 10, 10, "Rien")
    with pytest.raises(ErreurDepot, match="point d'insertion"):
        rattacher_insertion(session, autre, "depart-relais", [t])


def test_rattacher_api_et_cli(fabrique, copie_demo, capsys):
    with ouvrir_session(fabrique, "test") as s:
        _p, projet, page = _pose_sans_lien(s, copie_demo)
        s.commit()
        projet_id, page_id = str(projet.id), str(page.id)
        placements = [str(pl.id) for pl in page.placements]
    url = fabrique.kw["bind"].url.render_as_string(hide_password=False)
    c = TestClient(creer_app(url, acteur="test", ecriture=True))
    corps = {"macro": "depart-relais", "valeurs": {"libelle": "Ventilateur"}}
    r = c.post(f"/pages/{page_id}/insertions", json={**corps, "objets": [{"type": "pages", "id": page_id}]})
    assert r.status_code == 422                                       # une page n'est pas un objet de la page
    r = c.post(f"/pages/{page_id}/insertions", json={**corps, "simuler": True,
                                                     "objets": [{"type": "placements", "id": i} for i in placements]})
    assert r.status_code == 200, r.text
    assert r.json()["simule"] and (r.json()["x"], r.json()["y"]) == (50, 40) and len(r.json()["appareils"]) == 3
    assert c.get(f"/projets/{projet_id}/insertions").json() == []
    assert main(["--db", url, "--acteur", "test", "macro", "rattacher", "demo", "P1", "1", "depart-relais",
                 "--zone", "0,0,200,200", "--simuler"]) == 0
    assert "simulation : macro depart-relais (A) rattachée en (50, 40)" in capsys.readouterr().out
    assert main(["--db", url, "--acteur", "test", "macro", "rattacher", "demo", "P1", "1", "depart-relais",
                 "--zone", "0,0,200,200"]) == 0
    sortie = capsys.readouterr().out
    assert "-K1 → =A1+S01-K1" in sortie and "périmée" in sortie
    (ins,) = c.get(f"/projets/{projet_id}/insertions").json()
    assert ins["etat"] == "perimee" and ins["macro"] == "depart-relais"
    r = c.post(f"/insertions/{ins['id']}/actualiser", json={})
    assert r.status_code == 200 and r.json()["etat"] == "actualisee", r.text


def test_rattacher_dans_les_menus_contextuels(registre):  # noqa: F811
    from .test_ui_contextuels_accueil import _fonction, _js

    js = _js()
    menus = js[js.index("const MENUS_CONTEXTUELS = {"):]
    menus = menus[:menus.index("\n};")]
    assert 'bord_macro: () => ["modifier_bord", "affecter_bord", "creer_macro", "rattacher_macro"' in menus
    assert '"edition_masse_objets", "rattacher_macro"' in menus
    corps = _fonction(js, "rattacherMacro")
    assert "/insertions" in corps and "simuler: true" in corps and "CHEMINS[x.type]" in corps
    for langue in ("fr", "de", "en"):
        for cle in ("a_rattacher_macro", "rattacher_apercu", "macro_rattachee", "a_traduction_saisie", "pdf_documents",
                    "pdf_signets_appareils"):
            assert registre["T"][langue].get(cle), (langue, cle)


# --- images de l'archive EDZ ------------------------------------------------------------------------------------------

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 24


def test_images_de_l_archive_edz(copie_demo, tmp_path, capsys):
    import yaml

    from tableau.bibliotheque.catalogues import importer_catalogue
    from tableau.constats import Gravite

    from .test_import_catalogues import CORRESPONDANCE, EDZ_XML, _edz

    edz = _edz(tmp_path, {"items/edz-articles.xml": EDZ_XML.read_bytes(),
                          "Images/Beck/beck.kl-2.5.PNG": PNG,          # dossier et casse indifférents, comme EPLAN
                          "images/orpheline.jpg": b"\xff\xd8\xff\xe0 jpeg",  # aucun article ne la vise : ignorée
                          "images/faux.gif": b"pas une image",          # signature fausse : refusée
                          "macros/BECK.KL-2.5.ema": b"macro"})
    apercu = importer_catalogue(copie_demo, edz, categories=CORRESPONDANCE, simuler=True)
    dossier = copie_demo / "bibliotheque" / "images" / "articles"
    assert apercu.images == [str(dossier / "beck.kl-2.5.PNG")] and not dossier.exists()   # simulation : rien d'écrit
    r = importer_catalogue(copie_demo, edz, categories=CORRESPONDANCE)
    assert (dossier / "beck.kl-2.5.PNG").read_bytes() == PNG
    articles = {a["reference"]: a for a in yaml.safe_load(r.fichier.read_text(encoding="utf-8"))["articles"]}
    assert articles["KL-2.5"]["image"] == "images/articles/beck.kl-2.5.PNG"
    assert sorted(p.name for p in dossier.iterdir()) == ["beck.kl-2.5.PNG"]
    codes = {(c.gravite, c.message.split(" ")[0]) for c in r.constats}
    assert any("faux.gif" in c.message for c in r.constats if c.gravite is Gravite.AVERTISSEMENT)
    assert any("image(s) d'article copiée(s)" in c.message for c in r.constats) and codes
    # un second import est inchangé (le chemin dans le profil est celui du dernier import)
    r2 = importer_catalogue(copie_demo, edz, categories=CORRESPONDANCE, simuler=True)
    assert {x.cle: x.etat for x in r2.lignes}["acme:KL-2.5"] == "inchange"
