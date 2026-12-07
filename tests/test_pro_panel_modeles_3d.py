"""Pro Panel, étape 4 (comme les macros 3D d'article d'EPLAN Pro Panel) : modèle 3D d'article (glTF binaire ou STL de
la bibliothèque), lecture sûre (en-tête, tampons, aucune URI), empreinte et chargement avec la bibliothèque, pose sur
le pavé dans la scène, export glTF avec les maillages d'article, export STEP AP214 en boîtes (structure ISO 10303-21),
API et ligne de commande (SQLite et PostgreSQL)."""

from __future__ import annotations

import json
import re
import shutil
import struct

import pytest
from sqlalchemy import select

from tableau.bibliotheque import modeles_3d as m3d
from tableau.bibliotheque.controle import verifier_bibliotheque
from tableau.bibliotheque.lecture import lire_bibliotheque
from tableau.db.bibliotheque import Article, FichierModele3D
from tableau.db.depot_3d import construire, maillages, scene
from tableau.db.depot_implantation import placer_appareil
from tableau.exports.gltf import exporter_glb
from tableau.exports.step import exporter_step
from tableau.profil import ErreurProfil

from .conftest import PROFIL_DEMO
from .test_pro_panel_3d import S01, _lire_glb, _scene
from .test_projets import charger_demo

RELAIS = "modeles_3d/relais-6.2.glb"


@pytest.fixture
def sc(session):
    return _scene(session)


def _glb(g: dict, binaire: bytes = b"") -> bytes:
    texte = json.dumps(g).encode()
    texte += b" " * (-len(texte) % 4)
    binaire += b"\0" * (-len(binaire) % 4)
    corps = struct.pack("<II", len(texte), 0x4E4F534A) + texte
    if binaire:
        corps += struct.pack("<II", len(binaire), 0x004E4942) + binaire
    return struct.pack("<III", 0x46546C67, 2, 12 + len(corps)) + corps


def _triangle(**autres) -> dict:
    """glTF minimal valide : un triangle (3 positions flottantes, 36 octets)."""
    return {"asset": {"version": "2.0"}, "buffers": [{"byteLength": 36}],
            "bufferViews": [{"buffer": 0, "byteLength": 36}],
            "accessors": [{"bufferView": 0, "componentType": 5126, "count": 3, "type": "VEC3"}],
            "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}], "nodes": [{"mesh": 0}],
            "scenes": [{"nodes": [0]}]} | autres


TRIANGLE = struct.pack("<9f", 0, 0, 0, 1, 0, 0, 0, 1, 0)


# --- lecture sûre ------------------------------------------------------------------------------------------


def test_lecture_glb_et_stl_du_profil_de_demo():
    contenu = (PROFIL_DEMO / "bibliotheque" / RELAIS).read_bytes()
    m = m3d.lire(contenu, "glb")
    assert len(m.primitives) == 4 and m.triangles == 48 and m.primitives[2].couleur == (0.95, 0.65, 0.05, 1.0)
    assert m3d.boite(m, m3d.matrice_modele(None, "glb", (0, 0, 0))) == ((0, 0, 0), (6.2, 90, 70))
    stl = m3d.lire((PROFIL_DEMO / "bibliotheque" / "modeles_3d" / "voyant-22.stl").read_bytes(), "stl")
    assert stl.triangles == 192 and stl.primitives[0].normales
    # STL texte, z en haut redressé par une rotation de -90° autour de x.
    texte = b"solid t\nfacet normal 0 0 1\nouter loop\nvertex 0 0 0\nvertex 10 0 0\nvertex 0 0 5\nendloop\nendfacet\nendsolid t\n"
    t = m3d.lire(texte, "stl")
    assert m3d.boite(t, m3d.matrice_modele(None, "stl", (-90, 0, 0))) == ((0, 0, 0), (10, 5, 0))
    assert m3d.lire(_glb(_triangle(), TRIANGLE), "glb").triangles == 1


@pytest.mark.parametrize("contenu, motif", [
    (b"pas un glb du tout, 20+ octets", "en-tête « glTF » absent"),
    (struct.pack("<III", 0x46546C67, 1, 12) + b"\0" * 8, "version 1"),
    (_glb(_triangle(), TRIANGLE)[:-4], "longueur annoncée"),
    (_glb(_triangle(buffers=[{"byteLength": 36, "uri": "https://exemple.invalid/x.bin"}]), TRIANGLE), "URI interdite"),
    (_glb(_triangle(buffers=[{"byteLength": 36, "uri": "data:application/octet-stream;base64,AAAA"}]), TRIANGLE), "URI interdite"),
    (_glb(_triangle(images=[{"uri": "texture.png"}]), TRIANGLE), "URI interdite"),
    (_glb(_triangle(extensionsRequired=["KHR_draco_mesh_compression"]), TRIANGLE), "extension requise"),
    (_glb(_triangle(buffers=[{"byteLength": 400}]), TRIANGLE), "tampon plus long"),
    (_glb(_triangle(bufferViews=[{"buffer": 0, "byteOffset": 24, "byteLength": 36}]), TRIANGLE), "hors du tampon"),
    (_glb(_triangle(accessors=[{"bufferView": 0, "componentType": 5126, "count": 4, "type": "VEC3"}]), TRIANGLE), "hors de sa vue"),
    (_glb(_triangle(nodes=[{"mesh": 0, "children": [0]}]), TRIANGLE), "boucle"),
    (_glb(_triangle(meshes=[{"primitives": [{"attributes": {"POSITION": 0}, "mode": 1}]}]), TRIANGLE), "aucun triangle"),
    (_glb(_triangle(), struct.pack("<9f", *[float("nan")] * 9)), "non finie"),
    (b"\0" * 80 + struct.pack("<I", 5) + b"\0" * 10, "ni binaire"),
])
def test_glb_ou_stl_invalide_refuse(contenu, motif):
    with pytest.raises(m3d.ErreurModele3D) as exc:
        m3d.lire(contenu, "glb" if motif != "ni binaire" else "stl")
    assert motif in str(exc.value)


@pytest.mark.parametrize("noeuds, scenes, motif", [
    # Chaque nœud cite deux fois le suivant : sans borne, 2**16 visites du dernier (temps doublé à chaque niveau).
    ([{"children": [k + 1, k + 1]} for k in range(16)] + [{"mesh": 0}], [{"nodes": [0]}], "plusieurs fois comme enfant"),
    ([{"children": [k + 1, k + 1]} for k in range(16)] + [{"mesh": 0}], None, "plusieurs fois comme enfant"),
    # Losange : le nœud 3 a deux parents.
    ([{"children": [1, 2]}, {"children": [3]}, {"children": [3]}, {"mesh": 0}], [{"nodes": [0]}], "un seul parent"),
    # Racine citée deux fois par la scène.
    ([{"mesh": 0}], [{"nodes": [0, 0]}], "atteint plusieurs fois"),
    ([{"children": "1"}, {"mesh": 0}], [{"nodes": [0]}], "children"),
])
def test_glb_noeuds_partages_refuse_vite(noeuds, scenes, motif):
    import time

    g = _triangle(nodes=noeuds, scenes=scenes) if scenes else {k: v for k, v in _triangle(nodes=noeuds).items() if k != "scenes"}
    debut = time.perf_counter()
    with pytest.raises(m3d.ErreurModele3D, match=motif):
        m3d.lire(_glb(g, TRIANGLE), "glb")
    assert time.perf_counter() - debut < 0.5


def test_glb_hierarchie_ordinaire_lue():
    noeuds = [{"children": [1, 2]}, {"mesh": 0}, {"mesh": 0, "translation": [1, 0, 0]}]
    assert len(m3d.lire(_glb(_triangle(nodes=noeuds), TRIANGLE), "glb").primitives) == 2


def test_fichier_refuse_a_la_lecture_de_la_bibliotheque(copie_demo, monkeypatch):
    dossier = copie_demo / "bibliotheque"
    articles = dossier / "articles" / "appareils.yaml"
    # glb avec une URI externe : la bibliothèque est refusée, l'article et le fichier nommés.
    (dossier / RELAIS).write_bytes(_glb(_triangle(buffers=[{"byteLength": 36, "uri": "x.bin"}]), TRIANGLE))
    with pytest.raises(ErreurProfil, match=r"articles/appareils.yaml : article volta:RL-24-1W : modèle 3D modeles_3d/relais-6.2.glb : glTF : URI interdite"):
        lire_bibliotheque(copie_demo)
    shutil.copy(PROFIL_DEMO / "bibliotheque" / RELAIS, dossier / RELAIS)
    # Trop gros.
    monkeypatch.setattr(m3d, "TAILLE_MAX", 1000)
    with pytest.raises(ErreurProfil, match="5480 octets, au plus 1000 admis"):
        lire_bibliotheque(copie_demo)
    monkeypatch.undo()
    # Hors du dossier modeles_3d/ ou absent.
    texte = articles.read_text(encoding="utf-8")
    (copie_demo / "dehors.glb").write_bytes((dossier / RELAIS).read_bytes())
    articles.write_text(texte.replace(RELAIS, "modeles_3d/../../dehors.glb"), encoding="utf-8")
    with pytest.raises(ErreurProfil, match="hors du dossier modeles_3d/"):
        lire_bibliotheque(copie_demo)
    articles.write_text(texte.replace(RELAIS, "modeles_3d/absent.glb"), encoding="utf-8")
    with pytest.raises(ErreurProfil, match="absent.glb : fichier introuvable"):
        lire_bibliotheque(copie_demo)
    articles.write_text(texte.replace(RELAIS, "modeles/relais.glb"), encoding="utf-8")
    with pytest.raises(ErreurProfil, match="modele_3d.fichier"):
        lire_bibliotheque(copie_demo)


# --- bibliothèque : empreinte, chargement, contrôle ---------------------------------------------------------


def test_empreinte_et_chargement_avec_la_bibliotheque(copie_demo, session):
    lue = lire_bibliotheque(copie_demo)
    relais = lue.bibliotheque.article("volta:RL-24-1W").modele_3d
    assert relais.format == "glb" and relais.taille == 5480 and relais.empreinte in lue.fichiers_3d
    assert relais.boite == ((0, 0, 0), (6.2, 90, 70))
    profil = charger_demo(session, copie_demo)
    fichiers = {f.empreinte: f for f in session.scalars(select(FichierModele3D))}
    assert set(fichiers) == set(lue.fichiers_3d) and fichiers[relais.empreinte].contenu == lue.fichiers_3d[relais.empreinte][1]
    article = session.scalar(select(Article).where(Article.reference == "RL-24-1W"))
    assert article.modele_3d["empreinte"] == relais.empreinte and article.modele_3d["boite"] == [[0, 0, 0], [6.2, 90, 70]]
    version = article.version
    # Le fichier change (même nom) : l'empreinte de la bibliothèque et la version de l'article changent, l'ancien
    # fichier est retiré.
    contenu = bytearray((copie_demo / "bibliotheque" / RELAIS).read_bytes())
    contenu[-8:-4] = struct.pack("<f", 0.0)  # un sommet bouge (dernier indice/flottant du tampon)
    (copie_demo / "bibliotheque" / RELAIS).write_bytes(bytes(contenu))
    nouvelle = lire_bibliotheque(copie_demo)
    assert nouvelle.empreinte != lue.empreinte
    assert nouvelle.bibliotheque.article("volta:RL-24-1W").modele_3d.empreinte != relais.empreinte
    from tableau.db.depot_bibliotheque import charger_bibliotheque

    r = charger_bibliotheque(session, profil, nouvelle)
    assert r.compteurs[("modèle 3D", "créé(s)")] == 1 and r.compteurs[("modèle 3D", "supprimé(s)")] == 1
    session.refresh(article)
    assert article.version == version + 1
    assert relais.empreinte not in {f.empreinte for f in session.scalars(select(FichierModele3D))}
    assert charger_bibliotheque(session, profil, lire_bibliotheque(copie_demo)).action == "inchangee"


def test_modele_aux_cotes_differentes_signale(copie_demo):
    articles = copie_demo / "bibliotheque" / "articles" / "appareils.yaml"
    texte = articles.read_text(encoding="utf-8")
    articles.write_text(texte.replace("modele_3d: {fichier: modeles_3d/relais-6.2.glb}",
                                      "modele_3d: {fichier: modeles_3d/relais-6.2.glb, unite: mm}"), encoding="utf-8")
    constats = [c for c in verifier_bibliotheque(lire_bibliotheque(copie_demo).bibliotheque) if c.regle == "bibliotheque.modele_3d"]
    assert [(c.objet, c.message) for c in constats] == [(
        "volta:RL-24-1W", "modèle 3D modeles_3d/relais-6.2.glb : 0 × 0.1 × 0.1 mm, article 6.2 × 90 × 70 mm "
        "(les collisions se calculent sur l'article)")]
    assert not [c for c in verifier_bibliotheque(lire_bibliotheque(PROFIL_DEMO).bibliotheque) if c.regle == "bibliotheque.modele_3d"]


# --- scène : pose sur le pavé ---------------------------------------------------------------------------------


def _matrice(e: dict):
    return m3d.depuis_colonnes(e["modele"]["matrice"])


def test_modele_pose_sur_le_pave(sc, session):
    (qk1,) = placer_appareil(session, sc["face"], sc["k1"], 300, 150, rotation=90)  # sur la plaque, tourné
    s = scene(session, sc["face"])
    e = {x["nom"]: x for x in s["elements"]}
    # Sans modèle : le pavé seul.
    assert e["-G2"]["modele"] is None and e["R1"]["modele"] is None
    # Voyant de porte (STL, mm) : `origine` (0, 0, 40) sur le coin bas gauche avant du pavé (face avant de la porte).
    p1 = e["-P1"]
    assert p1["modele"]["format"] == "stl" and p1["modele"]["url"] == f"/profils/demo/modeles-3d/{p1['modele']['empreinte']}"
    m = _matrice(p1)
    assert m3d.appliquer(m, (0, 0, 40)) == pytest.approx((p1["x"], p1["y"], p1["z"] + p1["profondeur"]))
    assert m3d.appliquer(m, (30, 30, 0)) == pytest.approx((p1["x"] + 30, p1["y"] + 30, p1["z"] + 5))
    # Relais (glb, mètres) tourné de 90° : sa boîte tombe exactement sur le pavé tourné (6,2 de haut, 90 de large).
    k1 = e["-K1"]
    assert (k1["largeur"], k1["hauteur"]) == (90, 6.2)
    coins = [m3d.appliquer(_matrice(k1), (x, y, z)) for x in (0, 0.0062) for y in (0, 0.09) for z in (0, 0.07)]
    for i, (debut, taille) in enumerate(((k1["x"], 90), (k1["y"], 6.2), (k1["z"], k1["profondeur"]))):
        assert min(c[i] for c in coins) == pytest.approx(debut) and max(c[i] for c in coins) == pytest.approx(debut + taille)
    # Les contrôles 3D restent sur les pavés : le modèle ne change ni les éléments ni leurs boîtes.
    modele = construire(session, sc["face"])
    assert next(x for x in modele.elements if x.nom == "-K1").modele["empreinte"] == k1["modele"]["empreinte"]
    assert qk1.rotation == 90


# --- exports -------------------------------------------------------------------------------------------------


def test_export_gltf_avec_maillages_d_article(sc, session):
    placer_appareil(session, sc["face"], sc["k1"], rail=sc["rail"])
    s = scene(session, sc["face"])
    mm = maillages(session, s)
    assert len(mm) == 2
    glb = exporter_glb(s, maillages=mm)
    doc, binaire = _lire_glb(glb)
    assert m3d.lire(glb, "glb").triangles > 0  # l'export passe le lecteur sûr (aucune URI, bornes)
    k1 = next(n for n in doc["nodes"] if n["name"] == "-K1")
    assert "matrix" in k1 and "scale" not in k1 and k1["extras"]["modele"] == s["elements"][[x["nom"] for x in s["elements"]].index("-K1")]["modele"]["empreinte"]
    maillage = doc["meshes"][k1["mesh"]]
    assert len(maillage["primitives"]) == 4  # corps, tête, voyant, étiquette : copiés
    couleurs = [doc["materials"][p["material"]]["pbrMetallicRoughness"]["baseColorFactor"] for p in maillage["primitives"]]
    assert [0.95, 0.65, 0.05, 1.0] in couleurs
    # Coordonnées copiées (mètres du fichier), posées par la matrice : le coin bas gauche avant tombe sur le pavé.
    pos = doc["accessors"][maillage["primitives"][0]["attributes"]["POSITION"]]
    assert pos["min"] == pytest.approx([0, 0, 0]) and pos["max"] == pytest.approx([0.0062, 0.09, 0.055])
    e = next(x for x in s["elements"] if x["nom"] == "-K1")
    mat = m3d.depuis_colonnes(k1["matrix"])
    assert m3d.appliquer(mat, (0, 0, 0.07)) == pytest.approx((e["x"] / 1000, e["y"] / 1000, (e["z"] + e["profondeur"]) / 1000))
    # Appareil de porte (STL) : enfant du groupe de porte, sa matrice relative à la charnière.
    groupe = next(n for n in doc["nodes"] if n["name"] == "porte")
    p1 = next(i for i, n in enumerate(doc["nodes"]) if n["name"] == "-P1")
    assert p1 in groupe["children"] and "matrix" in doc["nodes"][p1]
    # Sans maillages (fichier absent) : le pavé reste.
    doc2, _ = _lire_glb(exporter_glb(s))
    assert "scale" in next(n for n in doc2["nodes"] if n["name"] == "-K1")


def _analyser_step(texte: str) -> tuple[dict[int, tuple[str, str]], list[str]]:
    """Analyse structurelle ISO 10303-21 : en-tête, section de données, entités (#n=NOM(...)), références résolues."""
    assert texte.startswith("ISO-10303-21;\nHEADER;\n") and texte.rstrip().endswith("END-ISO-10303-21;")
    entete = texte[texte.index("HEADER;"):texte.index("ENDSEC;")]
    assert "FILE_DESCRIPTION(" in entete and "FILE_NAME(" in entete
    assert "FILE_SCHEMA(('AUTOMOTIVE_DESIGN { 1 0 10303 214 1 1 1 1 }'));" in entete
    donnees = texte[texte.index("DATA;") + 5:texte.rindex("ENDSEC;")]
    entites: dict[int, tuple[str, str]] = {}
    for ligne in donnees.strip().split("\n"):
        mo = re.fullmatch(r"#(\d+)=(.*);", ligne)
        assert mo, ligne
        n, corps = int(mo[1]), mo[2]
        assert n not in entites, f"#{n} défini deux fois"
        sans_textes = re.sub(r"'(?:[^']|'')*'", "''", corps)
        assert sans_textes.count("(") == sans_textes.count(")"), ligne
        nom = re.match(r"\(?([A-Z_0-9]+)\(", corps)[1]
        entites[n] = (nom, sans_textes)
    for n, (_, corps) in entites.items():
        for ref in re.findall(r"#(\d+)", corps):
            assert int(ref) in entites, f"#{n} cite #{ref}, absent"
    return entites, [n for n, (nom, _) in entites.items()]


def _refs(corps: str) -> list[int]:
    return [int(r) for r in re.findall(r"#(\d+)", corps)]


def test_export_step_structure(sc, session):
    placer_appareil(session, sc["face"], sc["k1"], rail=sc["rail"])
    s = scene(session, sc["face"])
    octets = exporter_step(s, "armoire.step")
    texte = octets.decode("ascii")  # ASCII strict
    entites, _ = _analyser_step(texte)
    par_nom = lambda nom: [n for n, (x, _) in entites.items() if x == nom]  # noqa: E731
    # Une pièce par objet (armoire, porte, plaque, rail, goulotte, -G2, -K1, -P1) + l'assemblage.
    produits = re.findall(r"#\d+=PRODUCT\('([^']*)'", texte)
    assert produits[0] == "+S01" and set(produits[1:]) == {"A1", "T1", "P1", "R1", "G1", "-G2", "-K1", "-P1"}
    assert len(par_nom("NEXT_ASSEMBLY_USAGE_OCCURRENCE")) == 8 == len(par_nom("CONTEXT_DEPENDENT_SHAPE_REPRESENTATION"))
    # Solides : 5 parois + 7 boîtes ; chacun une coque fermée de 6 faces planes, 12 arêtes chacune vue deux fois en
    # sens opposés (variété), 8 sommets.
    solides = par_nom("MANIFOLD_SOLID_BREP")
    assert len(solides) == 12
    for n in solides:
        (coque,) = _refs(entites[n][1])
        assert entites[coque][0] == "CLOSED_SHELL"
        faces = _refs(entites[coque][1])
        assert len(faces) == 6 and all(entites[f][0] == "ADVANCED_FACE" for f in faces)
        usages: dict[int, list[str]] = {}
        sommets = set()
        for f in faces:
            bord, plan = _refs(entites[f][1])
            assert entites[plan][0] == "PLANE"
            (boucle,) = _refs(entites[bord][1])
            aretes = _refs(entites[boucle][1])
            assert len(aretes) == 4
            enchainement = []
            for oe in aretes:
                nom, corps = entites[oe]
                (arete,) = _refs(corps)
                sens = corps.endswith(".T.)")
                usages.setdefault(arete, []).append(sens)
                v1, v2, _ligne = _refs(entites[arete][1])
                sommets |= {v1, v2}
                enchainement.append((v1, v2) if sens else (v2, v1))
            assert all(enchainement[i][1] == enchainement[(i + 1) % 4][0] for i in range(4)), "boucle fermée"
        assert len(usages) == 12 and all(sorted(u) == [False, True] for u in usages.values())
        assert len(sommets) == 8
    # Placement : la pièce -K1 posée au coin de son pavé (mm), nommée par son repère.
    k1 = next(x for x in s["elements"] if x["nom"] == "-K1")
    occ = next(n for n in par_nom("NEXT_ASSEMBLY_USAGE_OCCURRENCE") if "'-K1'" in re.search(rf"#{n}=(.*);", texte)[1])
    assert occ
    assert re.search(rf"CARTESIAN_POINT\('',\({k1['x']:g}\.?,{k1['y']:g}\.?,{k1['z']:g}\.?\)\)", texte.replace(".0,", ".,"))
    assert len(par_nom("STYLED_ITEM")) == 12 and par_nom("MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION")
    # Textes hors ASCII codés.
    from tableau.exports.step import _texte

    assert _texte("Coffret d'été") == "'Coffret d''\\X2\\00E9\\X0\\t\\X2\\00E9\\X0\\'"


# --- API et ligne de commande -------------------------------------------------------------------------------------


def test_api(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session
    
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        x = _scene(s)
        s.commit()
        face = str(x["face"].id)
    c = TestClient(creer_app(url, acteur="DR"))
    sc = c.get(f"/pages/{face}/3d").json()
    p1 = next(e for e in sc["elements"] if e["nom"] == "-P1")
    r = c.get(p1["modele"]["url"])
    assert r.status_code == 200 and r.headers["content-type"] == "model/stl" and "immutable" in r.headers["cache-control"]
    assert r.content == (PROFIL_DEMO / "bibliotheque" / "modeles_3d" / "voyant-22.stl").read_bytes()
    assert c.get("/profils/demo/modeles-3d/" + "0" * 64).status_code == 404
    assert c.get("/profils/demo/articles/volta:LED-22-GN").json()["modele_3d"]["origine"] == [0, 0, 40]
    r = c.get(f"/pages/{face}.step")
    assert r.status_code == 200 and r.headers["content-type"] == "model/step"
    assert "P1_A1_S01_31.step" in r.headers["content-disposition"]
    _analyser_step(r.text)
    doc, _ = _lire_glb(c.get(f"/pages/{face}.glb").content)
    assert "matrix" in next(n for n in doc["nodes"] if n["name"] == "-P1")


def test_cli(tmp_path, capsys):
    from tableau.cli import main

    db = ["--db", f"sqlite:///{tmp_path / 'cli.db'}", "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    assert main([*db, "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert "modèle 3D : 2 créé(s)" in capsys.readouterr().out
    assert main([*db, "projet", "creer", "demo", "P1", "Projet un"]) == 0
    assert main([*db, "appareil", "ajouter", "demo", "P1", "--structure", S01, "--identifiant=-K1", "--article", "volta:RL-24-1W"]) == 0
    assert main([*db, "page", "ajouter", "demo", "P1", "31", "--structure", S01, "--type", "implantation", "--echelle", "1:5"]) == 0
    assert main([*db, "implantation", "objet", "demo", "P1", "31", "armoire", "0", "0", "--article", "acme:CF-600x800"]) == 0
    assert main([*db, "implantation", "placer", "demo", "P1", "31", "--x", "300", "--y", "122.5", "--", "-K1"]) == 0
    capsys.readouterr()
    assert main([*db, "implantation", "exporter-3d", "demo", "P1", "31", "--format", "step", "--sortie", str(tmp_path)]) == 0
    assert "P1_A1_S01_31.step" in capsys.readouterr().out
    entites, _ = _analyser_step((tmp_path / "P1_A1_S01_31.step").read_text(encoding="ascii"))
    assert sum(1 for nom, _ in entites.values() if nom == "MANIFOLD_SOLID_BREP") == 7  # 5 parois, porte, -K1
    assert main([*db, "implantation", "exporter-3d", "demo", "P1", "31", "--sortie", str(tmp_path)]) == 0
    doc, _ = _lire_glb((tmp_path / "P1_A1_S01_31.glb").read_bytes())
    assert "matrix" in next(n for n in doc["nodes"] if n["name"] == "-K1")
