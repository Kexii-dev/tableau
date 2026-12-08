"""Lot B3 « révisions », comme EPLAN : indices de révision en lettres (élément compteur alphanumérique), description
et motif de la modification de chaque page révisée, commentaires de relecture (texte, rectangle, polygone ; auteur,
état, réponses) et import des annotations d'un PDF relu. Noyau, ligne de commande et API."""

from __future__ import annotations

import io

import pytest
from fastapi.testclient import TestClient

from tableau.api import creer_app
from tableau.cli import main
from tableau.db.acces import ErreurDroit, creer_utilisateur
from tableau.db.base import ouvrir_session
from tableau.db.commentaires import (
    ajouter_commentaire,
    commentaires,
    importer_pdf,
    lire_annotations,
    modifier_commentaire,
    repondre,
    supprimer_commentaires,
)
from tableau.db.depot import ErreurDepot, profil_par_code
from tableau.db.depot_projets import figer_revision, moteur_projet, nouvelle_revision, projet_par_code
from tableau.db.depot_schemas import ajouter_objet, calculer_schema, nom_page
from tableau.db.revisions_pages import en_dict, modifier_donnees_page
from tableau.schemas.rendu import valeurs_cartouche
from tableau.standard.revision import Indices, lettres_vers_nombre, nombre_vers_lettres
from tableau.standard.schema import RegleRevision

from .test_revisions_pages import _preparer, base_cli  # noqa: F401  (fixture de la ligne de commande)

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


@pytest.fixture
def scene(session):
    return _preparer(session)


# --- indices en lettres (élément compteur d'EPLAN) ---------------------------------------------------------------


def test_compteur_en_lettres_comme_les_colonnes_d_un_tableur():
    assert [nombre_vers_lettres(n, "AKS") for n in range(1, 9)] == ["A", "K", "S", "AA", "AK", "AS", "KA", "KK"]
    assert nombre_vers_lettres(27, ALPHABET) == "AA" and nombre_vers_lettres(0, ALPHABET) == "0"
    assert all(lettres_vers_nombre(nombre_vers_lettres(n, ALPHABET), ALPHABET) == n for n in range(0, 800))


def test_indices_a_b_c_sans_mineur():
    i = Indices(RegleRevision(format="{majeur}", lettres_majeur=ALPHABET))
    assert i.suivant([], "brouillon") is None   # un brouillon n'a pas d'indice publié
    assert i.suivant([], "validation") == "A"
    assert i.suivant(["A"], "validation") == "B"
    assert i.suivant(["A", "B"], "refonte") == "C"
    assert i.suivant(["Z"], "validation") == "AA"
    assert i.lire("AA") == (27, 0)


def test_indices_mineur_en_lettres():
    i = Indices(RegleRevision(format="{majeur}{mineur}", lettres_mineur="abcdefghijklmnopqrstuvwxyz"))
    assert i.suivant([], "brouillon") == "0a"
    assert i.suivant(["0a", "0b"], "validation") == "10"
    assert i.suivant(["10"], "validation") == "1a"


def test_lettres_refusees_et_format_controle():
    with pytest.raises(ValueError, match="lettres"):
        RegleRevision(lettres_majeur="AB1")
    with pytest.raises(ValueError, match="lettres"):
        RegleRevision(lettres_majeur="AA")
    from tableau.standard.moteur import _verifier_revision

    class M:
        indices = Indices(RegleRevision(format="{majeur}", lettres_majeur=ALPHABET))

    assert _verifier_revision(M) == []
    M.indices = Indices(RegleRevision(format="{mineur}"))
    assert [c.regle for c in _verifier_revision(M)] == ["revision.format"]


def test_revisions_de_page_en_lettres(scene, session, monkeypatch):
    p, _p1, p2 = scene
    monkeypatch.setattr(moteur_projet(p), "indices", Indices(RegleRevision(format="{majeur}", lettres_majeur=ALPHABET)))
    r = nouvelle_revision(session, p, "première", "validation")
    assert r.indice == "A"
    figer_revision(session, r)
    assert [e.indice for e in r.pages] == ["A", "A"]
    ajouter_objet(session, p2, "texte", 100, 60, "ajout")
    r2 = nouvelle_revision(session, p, "deuxième", "validation")
    figer_revision(session, r2)
    assert r2.indice == "B" and [(e.nom, e.indice) for e in r2.pages] == [("=A1+S01/2", "B")]


# --- description et motif de la modification de chaque page -------------------------------------------------------


def test_description_et_motif_par_page(scene, session):
    p, p1, p2 = scene
    r = nouvelle_revision(session, p, "première édition", "validation")
    figer_revision(session, r, {str(p1.id): {"description": "alimentation revue"}, "=A1+S01/2": {"motif": "demande client"}},
                   motif="mise en service")
    e1, e2 = r.pages
    assert (e1.description, e1.motif) == ("alimentation revue", "mise en service")
    assert (e2.description, e2.motif) == (None, "demande client")
    assert e2.description_affichee == "première édition"   # à défaut, celle de la révision
    d = en_dict(e1)
    assert (d["description"], d["description_page"], d["description_revision"], d["motif"]) == (
        "alimentation revue", "alimentation revue", "première édition", "mise en service")
    # Modifiables après le figeage (« Revisionsdaten nachbearbeiten » d'EPLAN), l'indice non.
    modifier_donnees_page(session, r, p2, description="commande refaite", motif="")
    assert (e2.description, e2.motif) == ("commande refaite", None)
    modifier_donnees_page(session, r, p2, description="")
    assert e2.description is None
    with pytest.raises(ErreurDepot, match="2000"):
        modifier_donnees_page(session, r, p2, motif="x" * 2001)
    sc = calculer_schema(session, p)
    v = valeurs_cartouche(p1, sc)
    assert v["page.revision.description"] == "alimentation revue" and v["page.revision.motif"] == "mise en service"


def test_page_inchangee_sans_description(scene, session):
    p, p1, p2 = scene
    r = nouvelle_revision(session, p, "première", "validation")
    figer_revision(session, r)
    ajouter_objet(session, p2, "texte", 100, 60, "ajout")
    r2 = nouvelle_revision(session, p, "deuxième", "validation")
    figer_revision(session, r2)
    with pytest.raises(ErreurDepot, match="n'a pas changé"):
        modifier_donnees_page(session, r2, p1, description="rien")


def test_description_de_page_et_droits(fabrique):
    with ouvrir_session(fabrique, "ancien") as s:
        p, _p1, _p2 = _preparer(s)
        figer_revision(s, nouvelle_revision(s, p, "première", "validation"))
        creer_utilisateur(s, "dr", "David R", "DR", roles=["administrateur"])
        creer_utilisateur(s, "lc", "Luc C", "LC", roles=["lecteur"])
        creer_utilisateur(s, "pj", "Paul J", "PJ", roles=["projeteur"])
        s.commit()
    from tableau.db.depot_schemas import page_par_nom

    with ouvrir_session(fabrique, "lc") as s:
        p = projet_par_code(s, profil_par_code(s, "demo"), "P1")
        with pytest.raises(ErreurDroit, match="revision.figer"):
            modifier_donnees_page(s, p.revisions[-1], page_par_nom(s, p, "=A1+S01/1"), description="x")
        s.rollback()
    with ouvrir_session(fabrique, "pj") as s:
        p = projet_par_code(s, profil_par_code(s, "demo"), "P1")
        e = modifier_donnees_page(s, p.revisions[-1], page_par_nom(s, p, "=A1+S01/1"), motif="câblage")
        s.commit()
        assert e.motif == "câblage"


def test_echange_xml_description_et_motif(scene, session):
    from tableau.db.depot_xml import importer_xml
    from tableau.exports.xml_projet import exporter_xml

    p, p1, _p2 = scene
    r = nouvelle_revision(session, p, "première", "validation")
    figer_revision(session, r, {str(p1.id): {"description": "alim", "motif": "client"}})
    xml = exporter_xml(session, p, True)
    assert "<description>alim</description>" in xml.decode() if isinstance(xml, bytes) else "<description>alim</description>" in xml
    importer_xml(session, xml, "P2")
    p2 = projet_par_code(session, p.profil, "P2")
    e = next(x for x in p2.revisions[0].pages if x.nom == "=A1+S01/1")
    assert (e.description, e.motif) == ("alim", "client")


# --- commentaires ---------------------------------------------------------------------------------------------


def test_commentaires_formes_etat_reponses(scene, session):
    p, p1, p2 = scene
    c = ajouter_commentaire(session, p1, "vérifier la section", 30, 40)
    assert (c.forme, c.auteur, c.statut, c.reponses) == ("texte", "test", "aucun", [])
    r = ajouter_commentaire(session, p2, "", 10, 10, "rectangle")   # rectangle : le texte vient après, comme EPLAN
    assert (r.largeur, r.hauteur) == (40.0, 20.0)
    g = ajouter_commentaire(session, p2, "zone", 10, 10, "polygone", points=[[50, 10], [30, 40]])
    assert g.points == [[50.0, 10.0], [30.0, 40.0]]
    with pytest.raises(ErreurDepot, match="sans texte"):
        ajouter_commentaire(session, p1, "  ", 1, 1)
    with pytest.raises(ErreurDepot, match="trois sommets"):
        ajouter_commentaire(session, p1, "x", 1, 1, "polygone", points=[[2, 2]])
    with pytest.raises(ErreurDepot, match="inconnu"):
        modifier_commentaire(session, c, statut="ouvert")
    modifier_commentaire(session, c, statut="en_cours", texte="vérifier la section du câble")
    modifier_commentaire(session, g, x=20, y=15)   # un polygone déplacé emporte ses sommets
    assert g.points == [[60.0, 15.0], [40.0, 45.0]]
    repondre(session, c, "c'est 2,5 mm²")
    assert c.reponses[0]["auteur"] == "test" and c.reponses[0]["texte"] == "c'est 2,5 mm²"
    assert [x.texte for x in commentaires(session, p)] == ["vérifier la section du câble", "", "zone"]
    assert [x.texte for x in commentaires(session, p, statut="en_cours")] == ["vérifier la section du câble"]
    # Un commentaire n'est pas du schéma : pas de nuage, pas d'indice de page en plus.
    figer_revision(session, nouvelle_revision(session, p, "première", "validation"))
    ajouter_commentaire(session, p1, "après figeage", 5, 5)
    from tableau.db.nuages import nuages_du_projet

    assert nuages_du_projet(session, p) == {}
    assert supprimer_commentaires(session, p, page=p2) == 2
    assert len(commentaires(session, p)) == 2


def _pdf_annote(session, p) -> bytes:
    """PDF du projet exporté par tableau, annoté comme le ferait un relecteur (note, rectangle, polygone, réponse,
    état de relecture)."""
    from pypdf import PdfReader, PdfWriter
    from pypdf.annotations import FreeText, Polygon, Rectangle, Text
    from pypdf.generic import NameObject, TextStringObject

    from tableau.exports.pdf import exporter_pdf

    w = PdfWriter(clone_from=PdfReader(io.BytesIO(exporter_pdf(session, p))))
    haut = float(w.pages[0].mediabox.top)
    pt = 72 / 25.4
    note = Text(rect=(100 * pt, haut - 50 * pt, 110 * pt, haut - 40 * pt), text="Section à vérifier")
    note[NameObject("/T")] = TextStringObject("Relecteur")
    note[NameObject("/NM")] = TextStringObject("note-1")
    a = w.add_annotation(0, note)
    reponse = Text(rect=(0, 0, 10, 10), text="d'accord")
    reponse[NameObject("/IRT")] = a.indirect_reference
    reponse[NameObject("/T")] = TextStringObject("Auteur")
    w.add_annotation(0, reponse)
    etat = Text(rect=(0, 0, 10, 10), text="Accepted set by Relecteur")
    etat[NameObject("/IRT")] = a.indirect_reference
    etat[NameObject("/StateModel")] = TextStringObject("Review")
    etat[NameObject("/State")] = TextStringObject("Accepted")
    w.add_annotation(0, etat)
    w.add_annotation(1, Rectangle(rect=(20 * pt, haut - 60 * pt, 80 * pt, haut - 30 * pt)))
    w.add_annotation(1, FreeText(text="ajouter un bornier", rect=(150 * pt, haut - 20 * pt, 200 * pt, haut - 10 * pt)))
    w.add_annotation(1, Polygon(vertices=[(10 * pt, haut - 10 * pt), (40 * pt, haut - 10 * pt), (25 * pt, haut - 30 * pt)]))
    tampon = io.BytesIO()
    w.write(tampon)
    return tampon.getvalue()


def test_import_des_annotations_d_un_pdf_relu(scene, session):
    pytest.importorskip("cairosvg")
    p, p1, p2 = scene
    donnees = _pdf_annote(session, p)
    lues = lire_annotations(donnees)
    assert [(e["rang"], e["forme"]) for e in lues] == [(0, "texte"), (1, "rectangle"), (1, "texte"), (1, "polygone")]
    assert lues[0]["page_id"] == str(p1.id)
    r = importer_pdf(session, p, donnees)
    assert r == {"importes": 4, "sautes": 0, "hors_projet": 0, "supprimes": 0}
    note = p1.commentaires[0]
    assert (note.texte, note.auteur, note.statut, note.origine) == ("Section à vérifier", "Relecteur", "accepte", "pdf")
    assert (note.x, note.y) == pytest.approx((100, 40), abs=0.05)
    assert [x["texte"] for x in note.reponses] == ["d'accord"] and note.reponses[0]["auteur"] == "Auteur"
    rect = next(c for c in p2.commentaires if c.forme == "rectangle")
    assert (rect.x, rect.y, rect.largeur, rect.hauteur) == pytest.approx((20, 30, 60, 30), abs=0.05)
    poly = next(c for c in p2.commentaires if c.forme == "polygone")
    assert (poly.x, poly.y) == pytest.approx((10, 10), abs=0.5)  # pypdf arrondit les sommets au point and len(poly.points) == 2
    # Un second import saute ce qui l'a déjà été ; « remplacer » repart des annotations du PDF.
    assert importer_pdf(session, p, donnees)["sautes"] == 4
    ajouter_commentaire(session, p1, "posé dans tableau", 5, 5)
    assert importer_pdf(session, p, donnees, remplacer=True) == {"importes": 4, "sautes": 0, "hors_projet": 0, "supprimes": 4}
    assert len(commentaires(session, p)) == 5


def test_pdf_d_un_autre_outil_par_ordre_des_pages(scene, session):
    from pypdf import PdfWriter
    from pypdf.annotations import Text

    p, _p1, p2 = scene
    w = PdfWriter()
    for _ in range(3):
        w.add_blank_page(1190, 842)
    w.add_annotation(1, Text(rect=(100, 800, 110, 810), text="page deux"))
    w.add_annotation(2, Text(rect=(100, 800, 110, 810), text="hors projet"))
    tampon = io.BytesIO()
    w.write(tampon)
    assert importer_pdf(session, p, tampon.getvalue())["hors_projet"] == 1
    assert [c.texte for c in p2.commentaires] == ["page deux"]
    with pytest.raises(ErreurDepot, match="PDF illisible"):
        importer_pdf(session, p, b"pas un pdf")


# --- ligne de commande et API -------------------------------------------------------------------------------------


def test_cli(base_cli, capsys):  # noqa: F811
    _url, db = base_cli
    assert main([*db, "revision", "creer", "demo", "P1", "Première", "--evenement", "validation"]) == 0
    assert main([*db, "revision", "figer", "demo", "P1", "--motif", "mise en service"]) == 0
    assert main([*db, "revision", "decrire", "demo", "P1", "=A1+S01/2", "--description", "commande"]) == 0
    assert "page =A1+S01/2 (1.0) : commande  (motif : mise en service)" in capsys.readouterr().out
    assert main([*db, "revision", "pages", "demo", "P1", "--page", "=A1+S01/2"]) == 0
    assert "commande  (motif : mise en service)" in capsys.readouterr().out
    assert main([*db, "commentaire", "ajouter", "demo", "P1", "=A1+S01/1", "à revoir", "--x", "30"]) == 0
    ident = capsys.readouterr().out.split()[1]
    assert main([*db, "commentaire", "modifier", "demo", "P1", ident, "--statut", "en_cours"]) == 0
    assert main([*db, "commentaire", "repondre", "demo", "P1", ident, "vu"]) == 0
    capsys.readouterr()
    assert main([*db, "commentaire", "lister", "demo", "P1"]) == 0
    sortie = capsys.readouterr().out
    assert "=A1+S01/1  texte  DR  [en cours]  à revoir" in sortie and "↳ DR" in sortie
    assert main([*db, "--langue", "de", "commentaire", "lister", "demo", "P1"]) == 0
    assert "[in Bearbeitung]" in capsys.readouterr().out
    assert main([*db, "commentaire", "supprimer", "demo", "P1"]) == 1
    assert main([*db, "commentaire", "supprimer", "demo", "P1", "--tous"]) == 0
    assert "1 commentaire(s) supprimé(s)" in capsys.readouterr().out


def test_cli_import_pdf(base_cli, capsys, tmp_path):  # noqa: F811
    pytest.importorskip("cairosvg")
    url, db = base_cli
    from pypdf import PdfReader, PdfWriter
    from pypdf.annotations import Text

    from tableau.db.base import creer_moteur, fabrique_sessions
    from tableau.exports.pdf import exporter_pdf

    fab = fabrique_sessions(creer_moteur(url))
    with ouvrir_session(fab, "DR") as s:
        pdf = exporter_pdf(s, projet_par_code(s, profil_par_code(s, "demo"), "P1"))
    w = PdfWriter(clone_from=PdfReader(io.BytesIO(pdf)))
    w.add_annotation(1, Text(rect=(100, 500, 110, 510), text="relu"))
    w.write(tmp_path / "relu.pdf")
    capsys.readouterr()
    assert main([*db, "commentaire", "importer", "demo", "P1", str(tmp_path / "relu.pdf")]) == 0
    assert "1 commentaire(s) importé(s), 0 déjà importé(s)" in capsys.readouterr().out
    assert main([*db, "commentaire", "lister", "demo", "P1", "--page", "=A1+S01/2"]) == 0
    assert "relu" in capsys.readouterr().out


def test_api(fabrique, url_base):
    with ouvrir_session(fabrique, "test") as s:
        p, p1, p2 = _preparer(s)
        r = nouvelle_revision(s, p, "première", "validation")
        s.commit()
        projet, page1, page2, rid = str(p.id), str(p1.id), str(p2.id), str(r.id)

    c = TestClient(creer_app(url_base, acteur="api", ecriture=True))
    assert c.post(f"/revisions/{rid}/figer", json={"pages": ["x"]}).status_code == 422
    f = c.post(f"/revisions/{rid}/figer", json={"motif": "client", "pages": {page1: {"description": "alim"}}}).json()
    pages = {x["page"]: x for x in f["revision"]["pages"]}
    assert (pages["=A1+S01/1"]["description"], pages["=A1+S01/1"]["motif"]) == ("alim", "client")
    assert pages["=A1+S01/2"]["description"] == "première"
    e = c.patch(f"/revisions/{rid}/pages/{page2}", json={"description": "commande", "motif": ""}).json()
    assert (e["description_page"], e["motif"]) == ("commande", None)

    k = c.post(f"/pages/{page1}/commentaires", json={"x": 30, "y": 40, "texte": "à revoir"}).json()
    assert (k["auteur"], k["statut"], k["forme"]) == ("api", "aucun", "texte")
    assert c.post(f"/pages/{page1}/commentaires", json={"x": 30, "y": 40, "texte": ""}).status_code == 422
    assert c.post(f"/pages/{page2}/commentaires", json={"x": "nan", "y": 4, "forme": "rectangle"}).status_code == 422
    c.post(f"/pages/{page2}/commentaires", json={"x": 1, "y": 4, "forme": "rectangle", "largeur": 10, "hauteur": 5})
    assert c.patch(f"/commentaires/{k['id']}", json={"statut": "termine"}).json()["statut"] == "termine"
    assert c.post(f"/commentaires/{k['id']}/reponses", json={"texte": "fait"}).json()["reponses"][0]["texte"] == "fait"
    assert len(c.get(f"/projets/{projet}/commentaires").json()) == 2
    assert [x["id"] for x in c.get(f"/projets/{projet}/schema").json()["commentaires"]][0] == k["id"]
    assert len(c.get(f"/projets/{projet}/commentaires", params={"statut": "termine"}).json()) == 1
    assert c.delete(f"/commentaires/{k['id']}").json() == {"supprimes": 1}
    assert c.delete(f"/projets/{projet}/commentaires").json() == {"supprimes": 1}
    assert c.post(f"/projets/{projet}/commentaires.pdf", content=b"rien", headers={"Content-Type": "application/pdf"}).status_code == 422


def test_api_import_pdf_et_annulation(fabrique, url_base):
    pytest.importorskip("cairosvg")
    with ouvrir_session(fabrique, "test") as s:
        p, _p1, _p2 = _preparer(s)
        s.commit()
        projet = str(p.id)
    c = TestClient(creer_app(url_base, acteur="api", ecriture=True))
    with ouvrir_session(fabrique, "test") as s:
        donnees = _pdf_annote(s, projet_par_code(s, profil_par_code(s, "demo"), "P1"))
        s.rollback()
    entetes = {"Content-Type": "application/pdf", "X-Tableau-Annulable": "1"}
    r = c.post(f"/projets/{projet}/commentaires.pdf", content=donnees, headers=entetes).json()
    assert r["importes"] == 4
    assert len(c.get(f"/projets/{projet}/commentaires").json()) == 4
    assert c.post(f"/projets/{projet}/annuler").status_code == 200   # l'import s'annule comme une écriture
    assert c.get(f"/projets/{projet}/commentaires").json() == []


def test_lecteur_ne_commente_pas(fabrique):
    with ouvrir_session(fabrique, "ancien") as s:
        _preparer(s)
        creer_utilisateur(s, "dr", "David R", "DR", roles=["administrateur"])
        creer_utilisateur(s, "lc", "Luc C", "LC", roles=["lecteur"])
        s.commit()
    from tableau.db.depot_schemas import page_par_nom

    with ouvrir_session(fabrique, "lc") as s:
        p = projet_par_code(s, profil_par_code(s, "demo"), "P1")
        with pytest.raises(ErreurDroit, match="projet.ecrire"):
            ajouter_commentaire(s, page_par_nom(s, p, "=A1+S01/1"), "x", 1, 1)
        s.rollback()
    with ouvrir_session(fabrique, "dr") as s:
        p = projet_par_code(s, profil_par_code(s, "demo"), "P1")
        c = ajouter_commentaire(s, page_par_nom(s, p, "=A1+S01/1"), "x", 1, 1)
        s.commit()
        assert c.auteur == "DR" and nom_page(c.page) == "=A1+S01/1"
