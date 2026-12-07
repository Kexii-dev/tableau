"""Atelier d'articles : où l'on ajoute un fichier. Le modèle 3D de l'article ouvert se choisit, se remplace et se retire
dans la section « Modèle 3D » de l'onglet Forme ; un fichier fabricant (EDZ, BMEcat, paquet CADENAS) ouvre un nouvel
article par « Nouvel article ▾ » ; le bouton « Importer… » qui avalait tout a disparu. Côté API : la fiche dit le
fichier du modèle (nom, taille, source), un article enregistré sans `modele_3d` n'en a plus, un paquet CADENAS
signale son modèle STEP non repris. Fichiers fictifs (aucune donnée de fabricant)."""

from __future__ import annotations

import io
import re
import zipfile

import yaml

from tableau import api_atelier

from .test_atelier import ARTICLE, DONNEES, PROFIL_DEMO, _js, api  # noqa: F401 — fixture

JS = _js("atelier.js")


def _stl_boite(largeur: float, hauteur: float, profondeur: float) -> bytes:
    s = [(0, 0, 0), (largeur, 0, 0), (largeur, hauteur, 0), (0, hauteur, 0),
         (0, 0, profondeur), (largeur, 0, profondeur), (largeur, hauteur, profondeur), (0, hauteur, profondeur)]
    faces = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (3, 7, 6), (3, 6, 2), (0, 4, 7), (0, 7, 3),
             (1, 2, 6), (1, 6, 5)]
    lignes = ["solid essai"]
    for f in faces:
        lignes += ["facet normal 0 0 0", "outer loop", *[f"vertex {s[i][0]} {s[i][1]} {s[i][2]}" for i in f], "endloop", "endfacet"]
    return ("\n".join([*lignes, "endsolid essai"]) + "\n").encode()


def test_fiche_dit_le_fichier_du_modele_puis_retirer_le_modele(api):  # noqa: F811
    c, dossier, _ = api
    # Article du profil avec un modèle : nom du fichier, taille, URL du maillage.
    f = c.get("/profils/demo/atelier/articles/volta:RL-24-1W").json()
    taille = (PROFIL_DEMO / "bibliotheque" / "modeles_3d" / "relais-6.2.glb").stat().st_size
    assert f["modele"]["fichier"] == "modeles_3d/relais-6.2.glb" and f["modele"]["taille"] == taille
    assert f["modele"]["url"].startswith("/profils/demo/modeles-3d/") and f["modele"]["source"] is None
    # Un STL choisi dans « Modèle 3D », enregistré avec l'article…
    r = c.post("/profils/demo/atelier/importer?nom=boite.stl", content=_stl_boite(12, 45, 60),
               headers={"Content-Type": "application/octet-stream"}).json()
    assert r["genre"] == "modele" and r["dimensions"] == {"largeur": 12.0, "hauteur": 45.0, "profondeur": 60.0}
    corps = {"article": {**ARTICLE, "reference": "BX-1", "dimensions": r["dimensions"]}, "modele": {"jeton": r["jeton"]},
             "fabricant": {"code": "maison", "nom": "Maison"}}
    assert c.post("/profils/demo/atelier/articles", json=corps).status_code == 200
    f = c.get("/profils/demo/atelier/articles/maison:BX-1").json()
    assert f["article"]["modele_3d"]["fichier"] == "modeles_3d/atelier/maison-BX-1.stl"
    assert f["modele"]["fichier"] == "modeles_3d/atelier/maison-BX-1.stl" and f["modele"]["format"] == "stl"
    # … puis « Retirer le modèle » : l'article s'enregistre sans `modele_3d` (atelier.js `A.retire`).
    sans = {k: v for k, v in f["article"].items() if k != "modele_3d"}
    r = c.post("/profils/demo/atelier/articles", json={"article": sans, "remplacer": True})
    assert r.status_code == 200, r.text
    ecrit = yaml.safe_load((dossier / "bibliotheque" / "articles" / "atelier.yaml").read_text(encoding="utf-8"))
    assert "modele_3d" not in next(a for a in ecrit["articles"] if a["reference"] == "BX-1")
    f = c.get("/profils/demo/atelier/articles/maison:BX-1").json()
    assert f["modele"] is None and c.get("/profils/demo/articles/maison:BX-1").json()["modele_3d"] is None


def test_paquet_cadenas_signale_son_modele_step(api):  # noqa: F811
    c, _, _ = api
    edz = io.BytesIO()
    with zipfile.ZipFile(edz, "w") as z:
        z.writestr("items/edz-articles.xml", (DONNEES / "edz-articles.xml").read_bytes())
    paquet = io.BytesIO()
    with zipfile.ZipFile(paquet, "w") as z:
        z.writestr("ESSAI-1.stp", b"ISO-10303-21;\nEND-ISO-10303-21;\n")
        z.writestr("ACME.ESSAI-1.edz", edz.getvalue())
    r = c.post("/profils/demo/atelier/importer?nom=ACME_ESSAI.zip", content=paquet.getvalue()).json()
    assert r["genre"] == "catalogue" and r["articles"] and r["modeles_paquet"] == ["ESSAI-1.stp"]
    r = c.post("/profils/demo/atelier/importer?nom=ACME.ESSAI-1.edz", content=edz.getvalue()).json()
    assert r["genre"] == "catalogue" and r["modeles_paquet"] == []


def test_editeur_un_endroit_par_genre_de_fichier():
    # Plus de bouton « Importer… » qui avale tout.
    assert "at-importer" not in JS and "importer: " not in JS
    # Mêmes extensions que le serveur, chacune dans son sélecteur.
    for nom, attendu in (("EXT_MODELE", api_atelier.EXT_MODELE), ("EXT_CATALOGUE", api_atelier.EXT_CATALOGUE)):
        m = re.search(rf"const {nom} = \[([^\]]*)\];", JS)
        assert m and tuple(re.findall(r'"(\w+)"', m.group(1))) == attendu, nom
    assert 'id: "at-fichier-modele"' in JS and 'id: "at-fichier-fabricant"' in JS
    # Nouvel article ▾ : vide, depuis un fichier fabricant, depuis un modèle 3D, copie, puis les gabarits.
    menu = JS[JS.index("function menuNouveau("):JS.index("function fermerMenuDehors(")]
    ordre = [menu.index(f'ta("{k}")') for k in ("n_vide", "n_fabricant", "n_modele", "n_copier", "choisir_gabarit")]
    assert ordre == sorted(ordre)
    # Section « Modèle 3D » de l'onglet Forme, en tête : choisir, déposer, tourner, retirer.
    forme = JS[JS.index("function ongletForme("):JS.index("function ongletForme(") + 200]
    assert "blocModele3d()" in forme
    bloc = JS[JS.index("function blocModele3d("):JS.index("function choisirFichierModele(")]
    for x in ('"at-depot-modele"', 'ta("m3d_deposer")', 'ta("m3d_formats")', "tournerModele(i)", "retirerModele()",
              'ta("t_m3d_choisir")', 'ta("t_m3d_retirer")'):
        assert x in bloc, x
    # Chaque fichier reçu finit par un message clair ; un article retiré s'enregistre sans modele_3d.
    recevoir = JS[JS.index("async function recevoirFichier("):JS.index("function reprendreImporte(")]
    for k in ("msg_format", "msg_pas_modele", "msg_modele_ajoute", "msg_nouveau_modele", "msg_nouveau_catalogue"):
        assert f'ta("{k}"' in recevoir, k
    assert "if (A.dessin || A.modele || A.retire) delete a.modele_3d;" in JS
    # Le dernier message reste lisible dans l'atelier (le message de l'éditeur passe sous la fenêtre modale).
    assert 'id: "at-etat", role: "status"' in JS
