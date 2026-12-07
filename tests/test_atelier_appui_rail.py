"""Appareil clipsé sur un rail DIN : sa profondeur (`dimensions.profondeur`) se compte **au-dessus du rail**, mais son
modèle 3D a un crochet qui plonge dans le profil chapeau. L'atelier trouve le plan d'appui sur le rail dans le maillage
importé (`modeles_3d.appui_rail`), le contrôle de bibliothèque admet le crochet, la scène 3D ne voit pas de collision
avec le rail. Modèles synthétiques (aucune donnée de fabricant)."""

from __future__ import annotations

import pytest

from tableau.bibliotheque import atelier
from tableau.bibliotheque import modeles_3d as m3d
from tableau.bibliotheque.controle import _verifier_modele_3d
from tableau.bibliotheque.schema import Article

from .test_atelier import api  # noqa: F401 — fixture

ROTATION = (90, 0, 90)
"""Rotation d'un modèle « couché » comme ceux des portails de fabricants (x = hauteur, y = profondeur, z = largeur)."""


def _corps(paves: list[tuple[float, ...]], rotation: tuple[float, float, float] | None = None) -> bytes:
    """Pavés (mm, repère de la scène : face avant en z = 0) → glb ; avec `rotation`, le fichier est écrit « couché » :
    il faut cette rotation pour le redresser."""
    c = atelier.Corps()
    p = c.piece("corps", "gris")
    for x in paves:
        atelier.pave(p, *x)
    if rotation is not None:
        inverse = m3d.produit(m3d.rotation_axe("x", -rotation[0]), m3d.produit(
            m3d.rotation_axe("y", -rotation[1]), m3d.rotation_axe("z", -rotation[2])))
        for piece in c.pieces:
            piece.positions = [m3d.appliquer(inverse, q) for q in piece.positions]
            piece.normales = [m3d.appliquer(inverse, q) for q in piece.normales]
    return atelier.glb(c)


# Borne de 6 × 44 : corps de 28 mm au-dessus du rail, crochet de 7 mm (35 hors tout) entre y = 10 et 34.
BORNE = [(0, 0, -28, 6, 44, 0), (0, 10, -35, 6, 34, -28)]
# Borne dont la face d'appui est en trois bandes presque coplanaires (maillage, dépouille) : c'est la plus en arrière
# qui repose sur le rail.
BANDES = [(0, 0, -32.5, 5, 15, 0), (0, 15, -32.8, 5, 30, 0), (0, 30, -32.6, 5, 45, 0), (0, 18, -39.5, 5, 28, -32.8)]
# Plaque d'extrémité : dos plat (elle ne touche pas le rail), petite marche à 6 mm du dos.
PLAQUE = [(0, 0, -22.9, 0.8, 5, 0), (0, 5, -28.9, 0.8, 59, 0)]


def _appui(paves, fixation="rail_din_35", rotation=(0, 0, 0), ecrit=None):
    m = m3d.lire(_corps(paves, ecrit), "glb")
    return m3d.appui_rail(m, m3d.matrice_modele(None, "glb", rotation), fixation)


def test_plan_d_appui_d_une_borne():
    assert _appui(BORNE) == {"hauteur": 28.0, "axe": 22.0}
    assert _appui(BORNE, "rail_din_15") == {"hauteur": 28.0, "axe": 22.0}
    assert _appui(BANDES)["hauteur"] == 32.8


def test_sans_face_d_appui_la_boite_fait_foi():
    assert _appui(PLAQUE) is None  # dos plat : pas de crochet, rien n'est forcé
    assert _appui([(0, 0, -50, 18, 90, 0)]) is None  # pavé simple
    assert _appui([(0, 0, -28, 6, 44, 0), (0, 10, -50, 6, 34, -28)]) is None  # « crochet » de 22 mm : hors du profil
    assert _appui(BORNE, "vis") is None  # pas sur un rail


def test_plan_d_appui_sur_le_modele_tourne():
    assert _appui(BORNE, rotation=ROTATION, ecrit=ROTATION) == {"hauteur": 28.0, "axe": 22.0}
    assert _appui(BORNE, ecrit=ROTATION) is None  # couché, le dos n'est pas vers l'arrière


def test_api_import_puis_rotation(api):  # noqa: F811
    c, _, _ = api
    r = c.post("/profils/demo/atelier/importer?nom=borne.glb", content=_corps(BORNE, ROTATION),
               headers={"Content-Type": "application/octet-stream"})
    assert r.status_code == 200, r.text
    x = r.json()
    assert x["appui"] == {"rail_din_35": None, "rail_din_15": None}
    r = c.post("/profils/demo/atelier/modele", json={"jeton": x["jeton"], "rotation": list(ROTATION)})
    assert r.status_code == 200, r.text
    y = r.json()
    assert y["dimensions"] == {"largeur": 6.0, "hauteur": 44.0, "profondeur": 35.0}
    assert y["appui"]["rail_din_35"] == {"hauteur": 28.0, "axe": 22.0}
    # Tel que posé (sans rotation), le modèle n'est pas redressé : pas d'appui.
    r = c.post("/profils/demo/atelier/importer?nom=borne.glb", content=_corps(BORNE),
               headers={"Content-Type": "application/octet-stream"})
    assert r.json()["appui"]["rail_din_35"] == {"hauteur": 28.0, "axe": 22.0}
    assert r.json()["dimensions"]["profondeur"] == 35.0  # la boîte reste la boîte
    assert c.post("/profils/demo/atelier/modele", json={"jeton": "0" * 64}).status_code == 422
    assert c.post("/profils/demo/atelier/modele", json={"jeton": x["jeton"], "rotation": [90]}).status_code == 422


def _article(fixation, profondeur_modele, profondeur=28.0):
    return Article.model_validate({"fabricant": "maison", "reference": "B", "designation": {"fr": "borne"},
                                   "categorie": "borne/passage", "fixation": fixation,
                                   "dimensions": {"largeur": 6, "hauteur": 44, "profondeur": profondeur},
                                   "modele_3d": {"fichier": "modeles_3d/b.glb", "boite": ((0, 0, -profondeur_modele), (6, 43.8, 0))}})


def test_controle_admet_le_crochet_sur_un_rail():
    assert _verifier_modele_3d(_article("rail_din_35", 35)) == []  # crochet de 7 mm dans le rail
    assert _verifier_modele_3d(_article("rail_din_35", 43)) == []  # rail 35 × 15 : jusqu'à 15 mm
    assert _verifier_modele_3d(_article("rail_din_15", 33)) == []  # rail 15 × 5,5
    assert [c.regle for c in _verifier_modele_3d(_article("rail_din_15", 35))] == ["bibliotheque.modele_3d"]
    assert [c.regle for c in _verifier_modele_3d(_article("rail_din_35", 46))] == ["bibliotheque.modele_3d"]
    assert [c.regle for c in _verifier_modele_3d(_article("vis", 35))] == ["bibliotheque.modele_3d"]
    # moins profond que l'article : averti comme avant (le modèle ne remplit pas le pavé)
    assert [c.regle for c in _verifier_modele_3d(_article("rail_din_35", 20))] == ["bibliotheque.modele_3d"]


def test_scene_crochet_dans_son_rail_sans_collision(copie_demo, session):
    """Relais de démonstration (modèle de 70 mm) déclaré à 64 mm au-dessus du rail : son modèle plonge de 6 mm dans
    le rail, sans avertissement de bibliothèque ni collision avec son rail ; le pavé reste au-dessus du rail."""
    from tableau.bibliotheque.controle import verifier_bibliotheque
    from tableau.bibliotheque.lecture import lire_bibliotheque
    from tableau.db.depot_3d import construire, controles, scene
    from tableau.db.depot_implantation import ajouter_objet, placer_appareil
    from tableau.db.depot_projets import ajouter_appareil, creer_projet
    from tableau.db.depot_schemas import creer_page

    from .test_projets import charger_demo

    f = copie_demo / "bibliotheque" / "articles" / "appareils.yaml"
    texte = f.read_text(encoding="utf-8")
    ancien = "dimensions: {largeur: 6.2, hauteur: 90, profondeur: 70}\n    # Modèle 3D"
    assert ancien in texte
    f.write_text(texte.replace(ancien, "dimensions: {largeur: 6.2, hauteur: 90, profondeur: 64}\n    # Modèle 3D"), encoding="utf-8")
    assert not [c for c in verifier_bibliotheque(lire_bibliotheque(copie_demo).bibliotheque) if c.regle == "bibliotheque.modele_3d"]
    charger_demo(session, copie_demo)
    p = creer_projet(session, "demo", "P1", "Projet un")
    k1 = ajouter_appareil(session, p, "-K1", "=A1+S01", "volta:RL-24-1W")
    face = creer_page(session, p, "31", "Implantation", "=A1+S01", type_="implantation", echelle="1:5")
    ajouter_objet(session, face, "armoire", 0, 0, article="acme:CF-600x800")
    ajouter_objet(session, face, "plaque", 35, 35, article="acme:MP-600x800")
    rail = ajouter_objet(session, face, "rail", 50, 100, longueur=400, article="acme:TS35-7.5")
    placer_appareil(session, face, k1, rail=rail)
    m = construire(session, face)
    e = {x.nom: x for x in m.elements}
    r1, k = e[rail.designation], e["-K1"]
    assert k.z == pytest.approx(r1.z1) and k.profondeur == 64  # pavé posé sur la face avant du rail
    assert not [c for c, _ in controles(m) if c.regle == "implantation.collision"]
    s = {x["nom"]: x for x in scene(session, face)["elements"]}["-K1"]
    mat = m3d.depuis_colonnes(s["modele"]["matrice"])
    zs = [m3d.appliquer(mat, (x, y, z))[2] for x in (0, 0.0062) for y in (0, 0.09) for z in (0, 0.07)]
    assert max(zs) == pytest.approx(k.z + 64) and min(zs) == pytest.approx(r1.z1 - 6)  # le crochet est dans le rail
