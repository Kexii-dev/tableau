"""Fichiers de l'éditeur revalidés à chaque chargement : pas d'ancien JS après une mise à jour du serveur."""

from __future__ import annotations

from fastapi.testclient import TestClient

from tableau.api import creer_app


def test_editeur_revalide_a_chaque_chargement(url_base):
    c = TestClient(creer_app(url_base))
    for chemin in ("/editeur/", "/editeur/editeur.js", "/editeur/editeur.css"):
        r = c.get(chemin)
        assert r.status_code == 200 and r.headers["cache-control"] == "no-cache" and r.headers.get("etag")
        assert c.get(chemin, headers={"If-None-Match": r.headers["etag"]}).status_code == 304
