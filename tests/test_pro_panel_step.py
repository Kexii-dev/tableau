"""Pro Panel, suite (STEP) : import STEP d'un modèle 3D de fabricant (« 3D-Grafik importieren » d'EPLAN) — maillé par
OpenCASCADE dans un processus séparé (délai, mémoire, taille), stocké comme un modèle glTF (mêmes limites, même
versionnement), affiché et exporté en glTF ; l'export STEP de l'armoire garde les solides du fabricant. Sans
OpenCASCADE : rien n'est exigé (l'article garde sa boîte, signalé). Les tests qui demandent OpenCASCADE sont sautés
sans lui (extra `step`)."""

from __future__ import annotations

import importlib.util
import shutil
from pathlib import Path

import pytest
from sqlalchemy import select

from tableau.bibliotheque import modeles_3d as m3d
from tableau.bibliotheque import step
from tableau.bibliotheque.controle import verifier_bibliotheque
from tableau.bibliotheque.lecture import lire_bibliotheque
from tableau.bibliotheque.schema import Modele3DArticle
from tableau.db.bibliotheque import Article, FichierModele3D
from tableau.db.depot_3d import maillages, scene
from tableau.db.depot_implantation import ajouter_objet, placer_appareil
from tableau.db.depot_projets import ajouter_appareil, creer_projet
from tableau.db.depot_schemas import creer_page
from tableau.exports.gltf import exporter_glb
from tableau.exports.step import exporter_step_solides

from .test_pro_panel_3d import S01, _lire_glb
from .test_projets import charger_demo

OCP_ABSENT = importlib.util.find_spec("OCP") is None
sans_ocp = pytest.mark.skipif(OCP_ABSENT, reason="OpenCASCADE (OCP) absent : extra `step` (uv sync --extra step)")
RELAIS_STEP = Path(__file__).parent / "donnees" / "relais-6.2.stp"
"""Relais 6,2 × 90 × 70 mm : boîte 6,2 × 90 × 65 et bouton Ø 4 de 5 mm devant (écrit par OpenCASCADE)."""


def _profil_step(copie_demo: Path) -> Path:
    """Le relais RL-24-1W du profil de démo prend un modèle STEP de fabricant (z vers l'avant, comme la scène)."""
    shutil.copy(RELAIS_STEP, copie_demo / "bibliotheque" / "modeles_3d" / "relais-6.2.stp")
    articles = copie_demo / "bibliotheque" / "articles" / "appareils.yaml"
    texte = articles.read_text(encoding="utf-8")
    assert "modele_3d: {fichier: modeles_3d/relais-6.2.glb}" in texte
    articles.write_text(texte.replace("modele_3d: {fichier: modeles_3d/relais-6.2.glb}", "modele_3d: {fichier: modeles_3d/relais-6.2.stp}"),
                        encoding="utf-8")
    return copie_demo


def _scene_k1(session, dossier: Path):
    charger_demo(session, dossier)
    p = creer_projet(session, "demo", "P1", "Projet un")
    k1 = ajouter_appareil(session, p, "-K1", S01, "volta:RL-24-1W")
    face = creer_page(session, p, "31", "Implantation", S01, type_="implantation", echelle="1:5")
    ajouter_objet(session, face, "armoire", 0, 0, article="acme:CF-600x800")
    ajouter_objet(session, face, "plaque", 35, 35, article="acme:MP-600x800")
    placer_appareil(session, face, k1, 300, 150)
    session.flush()
    return face


# --- sans OpenCASCADE : rien n'est exigé ---------------------------------------------------------------------


def test_sans_opencascade_l_article_garde_sa_boite(copie_demo, session, monkeypatch):
    monkeypatch.setattr(step, "disponible", lambda: False)
    dossier = _profil_step(copie_demo)
    lue = lire_bibliotheque(dossier)
    m = lue.bibliotheque.article("volta:RL-24-1W").modele_3d
    # La version suit le fichier STEP (empreinte, taille) ; rien n'est maillé ni stocké.
    assert m.empreinte and m.taille == RELAIS_STEP.stat().st_size and m.boite is None and m.format is None
    assert m.empreinte not in lue.fichiers_3d
    constats = [c for c in verifier_bibliotheque(lue.bibliotheque) if c.regle == "bibliotheque.modele_3d_step"]
    assert [(c.objet, c.message) for c in constats] == [(
        "volta:RL-24-1W", "modèle 3D STEP modeles_3d/relais-6.2.stp : OpenCASCADE absent (extra `step`), pavé de l'article à la place")]
    face = _scene_k1(session, dossier)
    k1 = next(x for x in scene(session, face)["elements"] if x["nom"] == "-K1")
    assert k1["modele"] is None  # le pavé
    contenu, solides = exporter_step_solides(session, scene(session, face), "a.step")
    assert solides == 0 and contenu.startswith(b"ISO-10303-21;")
    with pytest.raises(m3d.ErreurModele3D, match="OpenCASCADE absent"):
        step.convertir(RELAIS_STEP.read_bytes())


def test_modele_step_au_standard_de_la_bibliotheque():
    assert Modele3DArticle(fichier="modeles_3d/x.STEP").fichier.endswith("STEP")
    with pytest.raises(ValueError, match="pas d'`unite`"):
        Modele3DArticle(fichier="modeles_3d/x.stp", unite="mm")
    with pytest.raises(ValueError):
        Modele3DArticle(fichier="modeles_3d/x.igs")


def test_lecture_sure_avant_opencascade(monkeypatch):
    monkeypatch.setattr(step, "disponible", lambda: True)
    with pytest.raises(m3d.ErreurModele3D, match="ISO-10303-21"):
        step.convertir(b"solid pas un step\n")
    monkeypatch.setattr(step, "TAILLE_MAX", 1000)
    with pytest.raises(m3d.ErreurModele3D, match="au plus 1000 admis"):
        step.convertir(RELAIS_STEP.read_bytes())


# --- avec OpenCASCADE ------------------------------------------------------------------------------------------


@sans_ocp
def test_conversion_en_processus_separe(monkeypatch):
    glb = step.convertir(RELAIS_STEP.read_bytes())
    m = m3d.lire(glb, "glb")  # relu par le lecteur sûr
    assert m3d.boite(m, m3d.matrice_modele(None, "glb", (0, 0, 0))) == ((0, 0, 0), (6.2, 90, 70))
    assert 8 < m.sommets <= m3d.SOMMETS_MAX and m.primitives[0].normales
    # Limite de sommets : la flèche se relâche, puis refus.
    step._CACHE.clear()
    monkeypatch.setattr(step, "SOMMETS_MAX", 10)
    with pytest.raises(m3d.ErreurModele3D, match="plus de 10 sommets"):
        step.convertir(RELAIS_STEP.read_bytes())
    monkeypatch.undo()
    # Délai : le processus est arrêté.
    step._CACHE.clear()
    with pytest.raises(m3d.ErreurModele3D, match="interrompue après"):
        step.convertir(RELAIS_STEP.read_bytes(), delai=0.01)
    # STEP sans forme : message clair, rien n'est chargé.
    with pytest.raises(m3d.ErreurModele3D, match="aucune forme"):
        step.convertir(b"ISO-10303-21;\nHEADER;\nENDSEC;\nDATA;\n#1=FOO();\nENDSEC;\nEND-ISO-10303-21;\n")


@sans_ocp
def test_modele_step_charge_affiche_et_exporte(copie_demo, session, tmp_path):
    dossier = _profil_step(copie_demo)
    lue = lire_bibliotheque(dossier)
    m = lue.bibliotheque.article("volta:RL-24-1W").modele_3d
    assert (m.format, m.source, m.boite) == ("glb", "step", ((0, 0, 0), (6.2, 90, 70)))
    assert m.taille == RELAIS_STEP.stat().st_size
    assert not [c for c in verifier_bibliotheque(lue.bibliotheque) if c.regle.startswith("bibliotheque.modele_3d")]
    face = _scene_k1(session, dossier)
    f = session.scalar(select(FichierModele3D).where(FichierModele3D.empreinte == m.empreinte))
    assert f.format == "glb" and f.source == RELAIS_STEP.read_bytes() and f.contenu[:4] == b"glTF"
    assert session.scalar(select(Article).where(Article.reference == "RL-24-1W")).modele_3d["source"] == "step"
    # Visionneuse et export glTF : le maillage du fabricant à la place du pavé.
    sc = scene(session, face)
    k1 = next(x for x in sc["elements"] if x["nom"] == "-K1")
    assert k1["modele"]["empreinte"] == m.empreinte and k1["modele"]["format"] == "glb"
    doc, _ = _lire_glb(exporter_glb(sc, False, maillages(session, sc)))
    assert any(n.get("extras", {}).get("modele") == m.empreinte for n in doc["nodes"])
    # Export STEP : le solide du fabricant (son bouton cylindrique compris), posé sur le pavé de -K1.
    contenu, solides = exporter_step_solides(session, sc, "armoire.step")
    assert solides == 1 and contenu.startswith(b"ISO-10303-21;") and b"CYLINDRICAL_SURFACE" in contenu and b"'-K1'" in contenu
    chemin = tmp_path / "armoire.step"
    chemin.write_bytes(contenu)
    from .test_pro_panel_finitions import lire_step_occ

    lus = lire_step_occ(str(chemin))
    assert all(ok for ok, _v, _b in lus)
    volume = 6.2 * 90 * 65 + 3.141592653589793 * 2 * 2 * 5
    relais = [b for _ok, v, b in lus if abs(v - volume) < 1]
    assert relais and relais[0][:3] == pytest.approx((k1["x"], k1["y"], k1["z"]), abs=0.05)
    assert relais[0][3:] == pytest.approx((k1["x"] + 6.2, k1["y"] + 90, k1["z"] + 70), abs=0.05)


@sans_ocp
def test_api_et_cli(copie_demo, fabrique, url_base, tmp_path, capsys):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.cli import main
    from tableau.db.base import ouvrir_session
    
    sortie = tmp_path / "relais.glb"
    assert main(["biblio", "step", str(RELAIS_STEP), str(sortie)]) == 0
    assert "boîte 6,2 × 90 × 70 mm" in capsys.readouterr().out and sortie.read_bytes()[:4] == b"glTF"
    mauvais = tmp_path / "x.stp"
    mauvais.write_bytes(b"pas un step")
    assert main(["biblio", "step", str(mauvais)]) == 1 and "ISO-10303-21" in capsys.readouterr().err
    dossier = _profil_step(copie_demo)
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        face = str(_scene_k1(s, dossier).id)
        s.commit()
    c = TestClient(creer_app(url, acteur="DR"))
    sc = c.get(f"/pages/{face}/3d").json()
    k1 = next(x for x in sc["elements"] if x["nom"] == "-K1")
    r = c.get(k1["modele"]["url"])
    assert r.status_code == 200 and r.headers["content-type"] == "model/gltf-binary" and r.content[:4] == b"glTF"
    r = c.get(f"/pages/{face}.step")
    assert r.status_code == 200 and r.headers["x-tableau-solides-fabricant"] == "1" and b"CYLINDRICAL_SURFACE" in r.content
