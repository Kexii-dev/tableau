"""Pro Panel, étape 1 (comme EPLAN Pro Panel) : modèle 3D de l'armoire tiré de l'implantation 2D (armoire, porte,
plaque, rails, goulottes, appareils en pavés à leurs dimensions, posés sur la plaque ou le rail, appareils de porte),
contrôles de collision 3D et de cohérence des vues de côté (vérifiables en ligne), profondeur de montage d'un article
(import EDZ), export glTF binaire, API et ligne de commande (SQLite et PostgreSQL)."""

from __future__ import annotations

import json
import struct
import zipfile

import pytest

from tableau.db.depot import ErreurDepot
from tableau.db.depot_3d import EPAISSEUR_PORTE, PAROI, construire, scene
from tableau.db.depot_implantation import ajouter_objet, controler_implantation, deplacer, placer_appareil
from tableau.db.depot_projets import ajouter_appareil, creer_projet
from tableau.db.depot_schemas import creer_page
from tableau.exports.gltf import exporter_glb
from tableau.regles import CATALOGUE

from .test_projets import charger_demo

S01 = "=A1+S01"
REGLES_3D = ("implantation.collision", "implantation.profondeur", "implantation.porte", "implantation.vue_cote")


def _regles(constats, regle):
    return sorted((c.objet, c.message) for c in constats if c.regle == regle)


def _scene(session):
    """Projet P1, coffret =A1+S01 : face 31 (coffret A1 600 × 800 × 300 en (0, 0), plaque P1 de 3 mm en (35, 35),
    rail R1 TS35 de 400 mm en (50, 100), goulotte G1 40 × 60 en (50, 300)), alimentation -G2 (60 × 125 × 125) sur
    le rail ; porte 32 (porte T1, voyant -P1 30 × 30 × 45 en (100, 100)), relais -K1, bouton -S1 à placer."""
    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Projet un")
    g2 = ajouter_appareil(session, p, "-G2", S01, "volta:PS-24-10")
    k1 = ajouter_appareil(session, p, "-K1", S01, "volta:RL-24-1W")
    p1 = ajouter_appareil(session, p, "-P1", S01, "volta:LED-22-GN")
    s1 = ajouter_appareil(session, p, "-S1", S01, "volta:PB-22-NO")
    face = creer_page(session, p, "31", "Implantation", S01, type_="implantation", echelle="1:5")
    armoire = ajouter_objet(session, face, "armoire", 0, 0, article="acme:CF-600x800")
    plaque = ajouter_objet(session, face, "plaque", 35, 35, article="acme:MP-600x800")
    rail = ajouter_objet(session, face, "rail", 50, 100, longueur=400, article="acme:TS35-7.5")
    goulotte = ajouter_objet(session, face, "goulotte", 50, 300, longueur=400, article="acme:GT-40x60")
    (qg2,) = placer_appareil(session, face, g2, rail=rail)
    porte = creer_page(session, p, "32", "Porte", S01, type_="implantation", echelle="1:5", vue="porte")
    ajouter_objet(session, porte, "porte", 0, 0)
    (qp1,) = placer_appareil(session, porte, p1, 100, 100)
    return {"projet": p, "face": face, "porte": porte, "armoire": armoire, "plaque": plaque, "rail": rail,
            "goulotte": goulotte, "g2": g2, "k1": k1, "p1": p1, "s1": s1, "qg2": qg2, "qp1": qp1}


@pytest.fixture
def sc(session):
    return _scene(session)


def _par_nom(modele):
    return {e.nom: e for e in modele.elements}


def _boite(e):
    return (e.x, e.y, e.z, e.largeur, e.hauteur, e.profondeur)


# --- modèle 3D ---------------------------------------------------------------------------------------------


def test_modele_tire_de_l_implantation(sc, session):
    m = construire(session, sc["porte"])  # toute vue du lieu de montage donne le même modèle
    e = _par_nom(m)
    assert [x.type for x in m.elements[:2]] == ["armoire", "porte"]
    # Armoire : largeur et hauteur de la face, profondeur de l'article ; origine au coin arrière bas gauche.
    assert _boite(m.armoire) == (0, 0, 0, 600, 800, 300) and m.armoire.nom == "A1" and not m.armoire.supposee
    assert (m.porte.nom, m.porte.z, m.porte.profondeur, m.charniere) == ("T1", 300 - EPAISSEUR_PORTE, EPAISSEUR_PORTE, "gauche")
    # Plaque contre le fond (paroi de 1,5 mm), 3 mm (profondeur de son article) ; y vers le haut.
    assert _boite(e["P1"]) == (35, 35, PAROI, 530, 730, 3)
    # Rail sur la plaque : 7,5 mm de profil ; goulotte : 60 mm.
    assert _boite(e["R1"]) == (50, 665, 4.5, 400, 35, 7.5)
    assert _boite(e["G1"]) == (50, 460, 4.5, 400, 40, 60)
    # Appareil sur le rail : au-dessus du profil, à la profondeur de son article.
    g2 = e["-G2"]
    assert _boite(g2) == (50, 620, 12, 60, 125, 125) and (g2.type, g2.rail, g2.rang) == ("appareil", "R1", 0)
    # Appareil de porte : sur la porte, il entre dans l'armoire de toute sa profondeur (sans profondeur de montage).
    p1 = e["-P1"]
    assert _boite(p1) == (100, 670, 255, 30, 30, 45) and p1.porte and p1.type == "appareil_porte"
    assert not [c for c in controler_implantation(session, sc["projet"]) if c.regle in REGLES_3D]


def test_profondeur_de_montage_rotation_et_sans_armoire(sc, session):
    face = sc["face"]
    art_g2 = sc["g2"].principales[0].articles[0].article
    art_g2.dimensions = {**art_g2.dimensions, "profondeur_montage": 7.5}  # s'enfonce dans le rail
    art_p1 = sc["p1"].principales[0].articles[0].article
    art_p1.dimensions = {**art_p1.dimensions, "profondeur_montage": 40}  # 40 mm derrière la face avant de la porte
    (qk1,) = placer_appareil(session, face, sc["k1"], 300, 500, rotation=90)  # libre, sur la plaque, tourné
    e = _par_nom(construire(session, face))
    assert e["-G2"].z == 4.5 and e["-P1"].z == 260
    assert _boite(e["-K1"]) == (300, 293.8, 4.5, 90, 6.2, 70) and e["-K1"].rail is None
    # Sans armoire : l'encombrement de ce qui est posé donne l'origine ; pas de porte, profondeur supposée.
    p = sc["projet"]
    nue = creer_page(session, p, "41", "Sans armoire", "=A1+S02", type_="implantation")
    ajouter_objet(session, nue, "rail", 10, 20, longueur=100)
    m = construire(session, nue)
    assert m.armoire is None and m.porte is None and [_boite(x) for x in m.elements] == [(0, 0, 0, 100, 35, 7.5)]
    assert m.elements[0].supposee
    vide = creer_page(session, p, "42", "Vide", "=A1+S03", type_="implantation")
    with pytest.raises(ErreurDepot, match="rien à montrer en 3D"):
        scene(session, vide)
    schema = creer_page(session, p, "1", "Schéma", S01)
    with pytest.raises(ErreurDepot, match="pas une page d'implantation"):
        construire(session, schema)
    assert qk1.rotation == 90


def test_scene_json(sc, session):
    s = scene(session, sc["face"])
    assert (s["unite"], s["lieu"], s["nom_page"]) == ("mm", "+S01", "=A1+S01/31")
    assert s["armoire"] == {"id": str(sc["armoire"].id), "designation": "A1", "largeur": 600, "hauteur": 800, "profondeur": 300,
                            "paroi": PAROI, "article": "acme:CF-600x800", "profondeur_supposee": False}
    assert s["porte"]["charniere"] == "gauche" and s["porte"]["axe"] == [0.0, 300] and s["porte"]["ouverture"] == 110
    assert [p["vue"] for p in s["pages"]] == ["face", "porte"]
    g2 = next(x for x in s["elements"] if x["nom"] == "-G2")
    f = sc["g2"].principales[0]
    assert (g2["id"], g2["cle"], g2["fonction"], g2["page"], g2["couleur"]) == (str(sc["qg2"].id), f"{f.id}:0", str(f.id),
                                                                               str(sc["face"].id), "#3c7cc8")
    assert {x["type"] for x in s["elements"]} == {"armoire", "porte", "plaque", "rail", "goulotte", "appareil", "appareil_porte"}
    assert s["constats"] == []
    json.dumps(s)  # sérialisable tel quel (API)
    # Charnière à droite, réglée sur l'objet porte.
    t1 = next(o for o in sc["porte"].objets_implantation if o.type == "porte")
    t1.proprietes = {"charniere": "droite"}
    assert scene(session, sc["face"])["porte"]["axe"] == [600, 300]


# --- contrôles 3D ------------------------------------------------------------------------------------------


def test_collisions_profondeur_et_porte(sc, session):
    from tableau.db.en_ligne import constats_locaux

    p, face, porte = sc["projet"], sc["face"], sc["porte"]
    # Relais libre qui mord sur le rail sans s'y accrocher (centre hors de l'axe) : collision 3D, pas 2D.
    placer_appareil(session, face, sc["k1"], 300, 122.5)
    c = controler_implantation(session, p)
    assert _regles(c, "implantation.collision") == [("=A1+S01/31", "R1 et -K1 s'interpénètrent en 3D (7.5 mm en profondeur)")]
    assert not _regles(c, "implantation.chevauchement")
    # Appareil plus profond que l'armoire porte fermée.
    art = sc["g2"].principales[0].articles[0].article
    art.dimensions = {**art.dimensions, "profondeur": 290}
    c = controler_implantation(session, p)
    assert _regles(c, "implantation.profondeur") == [
        ("=A1+S01/31", "-G2 : 302 mm de profondeur depuis le fond, l'armoire A1 n'en laisse que 298 (porte fermée)")]
    # Appareil de porte qui heurte, porte fermée, l'appareil de la plaque en face de lui.
    art.dimensions = {**art.dimensions, "profondeur": 240}
    (qs1,) = placer_appareil(session, porte, sc["s1"], 60, 80)  # devant -G2 (x 50..110, depuis le haut 55..180)
    c = controler_implantation(session, p)
    assert _regles(c, "implantation.porte") == [("=A1+S01/32", "-S1 (porte) heurte -G2 porte fermée (12 mm)")]
    assert not _regles(c, "implantation.profondeur")
    # Profondeur de montage maximale de la plaque (ARTICLE_PANELDEPTH d'EPLAN).
    mp = sc["plaque"].article
    mp.dimensions = {**mp.dimensions, "profondeur_utile": 200}
    assert _regles(controler_implantation(session, p), "implantation.profondeur") == [
        ("=A1+S01/31", "-G2 : 247.5 mm devant la plaque P1, profondeur de montage maximale 200 mm")]
    # La scène porte les éléments en cause (visionneuse) ; vérification en ligne : la page touchée suffit.
    s = scene(session, face)
    porte_c = next(x for x in s["constats"] if x["regle"] == "implantation.porte")
    assert porte_c["elements"] == [str(qs1.id), str(sc["qg2"].id)] and porte_c["gravite"] == "avertissement"
    locaux = constats_locaux(session, p, [], [porte])
    assert {"implantation.porte", "implantation.collision", "implantation.profondeur"} <= {x.regle for x in locaux}
    assert all(CATALOGUE[r].en_ligne and CATALOGUE[r].domaine == "implantation" for r in REGLES_3D)


def test_vues_de_cote_coherentes_avec_la_face(sc, session):
    p = sc["projet"]
    gauche = creer_page(session, p, "33", "Côté gauche", S01, type_="implantation", echelle="1:5", vue="gauche")
    droite = creer_page(session, p, "34", "Côté droit", S01, type_="implantation", echelle="1:5", vue="droite")
    for pg in (gauche, droite):
        ajouter_objet(session, pg, "armoire", 0, 0)  # 300 × 800 : profondeur × hauteur de l'armoire du lieu
    # -G2 : 12 mm du fond, 620 mm du bas, 125 mm de profondeur. Côté gauche : l'avant à droite ; côté droit : à gauche.
    (qg,) = placer_appareil(session, gauche, sc["g2"], 12, 55)
    (qd,) = placer_appareil(session, droite, sc["g2"], 300 - 12 - 125, 55)
    assert not _regles(controler_implantation(session, p), "implantation.vue_cote")
    deplacer(session, qg, 100, 55)
    deplacer(session, qd, 163, 30)
    assert _regles(controler_implantation(session, p), "implantation.vue_cote") == [
        ("=A1+S01/33", "-G2 : sur la vue côté gauche à 100 mm du fond et 620 mm du bas, la face le met à 12 mm du fond "
                       "et 620 mm du bas"),
        ("=A1+S01/34", "-G2 : sur la vue côté droit à 12 mm du fond et 645 mm du bas, la face le met à 12 mm du fond "
                       "et 620 mm du bas")]
    # La profondeur de l'armoire vient de la vue de côté si son article n'en a pas.
    sc["armoire"].article = None
    sc["armoire"].largeur, sc["armoire"].hauteur = 600, 800
    m = construire(session, sc["face"])
    assert (m.armoire.profondeur, m.armoire.supposee) == (300, False)


# --- profondeur de montage importée (EDZ) ------------------------------------------------------------------


def test_profondeur_de_montage_importee_edz(copie_demo, tmp_path):
    import yaml

    from tableau.bibliotheque.catalogues import importer_catalogue

    from .test_import_catalogues import CORRESPONDANCE, EDZ_XML

    xml = EDZ_XML.read_text(encoding="utf-8").replace('P_ARTICLE_DEPTH="68"',
                                                      'P_ARTICLE_DEPTH="68" P_ARTICLE_INSTALLATION_DEPTH="7.5"')
    chemin = tmp_path / "a.edz"
    with zipfile.ZipFile(chemin, "w") as z:
        z.writestr("items/articles.xml", xml)
    r = importer_catalogue(copie_demo, chemin, categories=CORRESPONDANCE)
    bk = next(a for a in yaml.safe_load(r.fichier.read_text(encoding="utf-8"))["articles"] if a["reference"] == "BK-900")
    assert bk["dimensions"] == {"largeur": 12.0, "hauteur": 100.0, "profondeur": 68.0, "profondeur_montage": 7.5}


# --- glTF ----------------------------------------------------------------------------------------------------


def _lire_glb(donnees: bytes):
    magie, version, longueur = struct.unpack_from("<III", donnees, 0)
    assert (magie, version, longueur) == (0x46546C67, 2, len(donnees)) and donnees[:4] == b"glTF"
    lj, tj = struct.unpack_from("<II", donnees, 12)
    assert tj == 0x4E4F534A and lj % 4 == 0
    doc = json.loads(donnees[20:20 + lj].decode())
    lb, tb = struct.unpack_from("<II", donnees, 20 + lj)
    assert tb == 0x004E4942 and lb % 4 == 0 and 28 + lj + lb == len(donnees)
    return doc, donnees[28 + lj:28 + lj + lb]


def test_export_gltf_valide(sc, session):
    s = scene(session, sc["face"])
    doc, binaire = _lire_glb(exporter_glb(s))
    assert doc["asset"]["version"] == "2.0" and doc["buffers"][0]["byteLength"] <= len(binaire)
    for v in doc["bufferViews"]:
        assert v["byteOffset"] + v["byteLength"] <= doc["buffers"][0]["byteLength"]
    positions = doc["accessors"][doc["meshes"][0]["primitives"][0]["attributes"]["POSITION"]]
    assert positions["count"] == 24 and positions["min"] == [-0.5] * 3 and positions["max"] == [0.5] * 3
    vue = doc["bufferViews"][positions["bufferView"]]
    coords = [struct.unpack_from("<3f", binaire, vue["byteOffset"] + i * vue["byteStride"]) for i in range(24)]
    assert all(-0.5 <= c <= 0.5 for p in coords for c in p)
    indices = doc["accessors"][doc["meshes"][0]["primitives"][0]["indices"]]
    vi = doc["bufferViews"][indices["bufferView"]]
    assert max(struct.unpack_from("<36H", binaire, vi["byteOffset"])) == 23
    # Nœuds : racine, cinq parois, groupe de porte (porte et appareil de porte), plaque, rail, goulotte, appareil.
    noms = [n["name"] for n in doc["nodes"]]
    assert noms[0] == "+S01" and sorted(noms[1:6]) == ["A1 dessous", "A1 dessus", "A1 droite", "A1 fond", "A1 gauche"]
    assert {"T1", "-P1", "P1", "R1", "G1", "-G2"} <= set(noms)
    for n in doc["nodes"]:
        assert n.get("mesh", 0) < len(doc["meshes"]) and all(c < len(doc["nodes"]) for c in n.get("children", []))
    g2 = next(n for n in doc["nodes"] if n["name"] == "-G2")
    assert g2["translation"] == [0.08, 0.6825, 0.0745] and g2["scale"] == [0.06, 0.125, 0.125]
    assert g2["extras"]["type"] == "appareil" and g2["extras"]["article"] == "volta:PS-24-10"
    groupe = next(n for n in doc["nodes"] if n["name"] == "porte")
    assert groupe["translation"] == [0.0, 0.0, 0.3] and "rotation" not in groupe
    assert {doc["nodes"][i]["name"] for i in groupe["children"]} == {"T1", "-P1"}
    armoire = next(m for m in doc["materials"] if m["name"] == "armoire")
    assert armoire["alphaMode"] == "BLEND" and armoire["pbrMetallicRoughness"]["baseColorFactor"][3] == 0.25
    # Porte ouverte : le groupe tourne de -110° autour de y (charnière à gauche, ouverture vers l'avant).
    doc, _ = _lire_glb(exporter_glb(s, porte_ouverte=True))
    q = next(n for n in doc["nodes"] if n["name"] == "porte")["rotation"]
    assert q[0] == q[2] == 0 and q[1] < 0 and abs(q[1] ** 2 + q[3] ** 2 - 1) < 1e-6


# --- API et ligne de commande -----------------------------------------------------------------------------


def test_api(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session
    
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        x = _scene(s)
        s.commit()
        face, porte = str(x["face"].id), str(x["porte"].id)
        schema = str(creer_page(s, x["projet"], "1", "Schéma", S01).id)
        s.commit()
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    r = c.get(f"/pages/{porte}/3d")
    assert r.status_code == 200 and r.json()["armoire"]["profondeur"] == 300
    assert {e["nom"] for e in r.json()["elements"]} >= {"A1", "T1", "-G2", "-P1"}
    r = c.get(f"/pages/{face}.glb?porte_ouverte=true")
    assert r.status_code == 200 and r.headers["content-type"] == "model/gltf-binary"
    assert "P1_A1_S01_31.glb" in r.headers["content-disposition"]
    doc, _ = _lire_glb(r.content)
    assert "rotation" in next(n for n in doc["nodes"] if n["name"] == "porte")
    assert c.get(f"/pages/{schema}/3d").status_code == 422
    # Une lecture : la page verrouillée par un autre se montre quand même en 3D.
    assert c.post(f"/pages/{face}/verrou").status_code == 200
    autre = TestClient(creer_app(url, acteur="XY", ecriture=True))
    assert autre.get(f"/pages/{face}/3d").status_code == 200 and autre.get(f"/pages/{face}.glb").status_code == 200


def test_cli(tmp_path, capsys):
    from tableau.cli import main

    from .conftest import PROFIL_DEMO

    db = ["--db", f"sqlite:///{tmp_path / 'cli.db'}", "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    assert main([*db, "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert main([*db, "projet", "creer", "demo", "P1", "Projet un"]) == 0
    assert main([*db, "appareil", "ajouter", "demo", "P1", "--structure", S01, "--identifiant=-G2", "--article", "volta:PS-24-10"]) == 0
    assert main([*db, "appareil", "ajouter", "demo", "P1", "--structure", S01, "--identifiant=-K1", "--article", "volta:RL-24-1W"]) == 0
    assert main([*db, "page", "ajouter", "demo", "P1", "31", "--structure", S01, "--type", "implantation", "--echelle", "1:5"]) == 0
    assert main([*db, "implantation", "objet", "demo", "P1", "31", "armoire", "0", "0", "--article", "acme:CF-600x800"]) == 0
    assert main([*db, "implantation", "objet", "demo", "P1", "31", "plaque", "35", "35", "--article", "acme:MP-600x800"]) == 0
    assert main([*db, "implantation", "objet", "demo", "P1", "31", "rail", "50", "100", "--longueur", "400"]) == 0
    assert main([*db, "implantation", "placer", "demo", "P1", "31", "--rail", "R1", "--", "-G2"]) == 0
    assert main([*db, "implantation", "placer", "demo", "P1", "31", "--x", "300", "--y", "122.5", "--", "-K1"]) == 0
    capsys.readouterr()
    sortie = tmp_path / "armoire.glb"
    assert main([*db, "implantation", "exporter-3d", "demo", "P1", "31", "--sortie", str(sortie)]) == 0
    texte = capsys.readouterr().out
    assert f"écrit : {sortie}" in texte and "armoire A1 600 × 800 × 300 mm" in texte
    assert "R1 et -K1 s'interpénètrent en 3D" in texte and "1 avertissement(s)" in texte
    _lire_glb(sortie.read_bytes())
    assert main([*db, "implantation", "exporter-3d", "demo", "P1", "31", "--format", "json", "--sortie", str(tmp_path)]) == 0
    s = json.loads((tmp_path / "P1_A1_S01_31.3d.json").read_text(encoding="utf-8"))
    assert s["armoire"]["designation"] == "A1" and s["constats"][0]["regle"] == "implantation.collision"
