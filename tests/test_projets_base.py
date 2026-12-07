"""Projets de base d'un profil (« Basisprojekt » d'EPLAN) : liste, nouveau projet depuis un projet de base, projet écrit
comme projet de base (« Basisprojekt erstellen ») ; API et ligne de commande."""

from __future__ import annotations

import pytest

from tableau.db.depot import ErreurDepot
from tableau.db.depot_ecriture_profil import ErreurExiste
from tableau.db.depot_projets import creer_projet, projet_par_code
from tableau.db.depot_schemas import nom_page, pages
from tableau.db.projets_base import enregistrer_base, nouveau_depuis_base, projets_base

from .test_projets import charger_demo


def test_projet_de_base_du_profil_demo(session, copie_demo):
    profil = charger_demo(session, copie_demo)
    assert projets_base(profil) == [{"nom": "coffret", "fichier": "projets_base/coffret.xml", "code": "BASE-COFFRET",
                                     "titre": "Coffret (projet de base)"}]
    r = nouveau_depuis_base(session, profil, "coffret", "NEUF", "Coffret neuf")
    assert r["ecrit"] and r["base"] == "coffret" and r["projet"] == "NEUF"
    p = projet_par_code(session, profil, "NEUF")
    assert p.titre == "Coffret neuf"
    assert [nom_page(x) for x in pages(session, p)] == ["=A1+S01/0", "=A1+S01/1", "=A1+S01/2"]
    from tableau.db.depot_rapports import rapports

    assert sorted(x.formulaire for x in rapports(session, p)) == ["nomenclature", "sommaire"]
    with pytest.raises(ErreurDepot, match="coffret"):
        nouveau_depuis_base(session, profil, "absent", "AUTRE")
    with pytest.raises(ErreurDepot):
        nouveau_depuis_base(session, profil, "../profil", "AUTRE")
    # sans dossier connu : aucun projet de base
    dossier, profil.dossier = profil.dossier, None
    assert projets_base(profil) == []
    profil.dossier = dossier


def test_enregistrer_un_projet_de_base(session, copie_demo):
    profil = charger_demo(session, copie_demo)
    p = creer_projet(session, "demo", "P1", "Projet un")
    r = enregistrer_base(session, p, "vide")
    assert r == {"nom": "vide", "fichier": "projets_base/vide.xml", "remplace": False}
    assert (copie_demo / "projets_base" / "vide.xml").is_file()
    assert [b["nom"] for b in projets_base(profil)] == ["coffret", "vide"]
    with pytest.raises(ErreurExiste):
        enregistrer_base(session, p, "vide")
    assert enregistrer_base(session, p, "vide", remplacer=True)["remplace"]
    with pytest.raises(ErreurDepot, match="lettres"):
        enregistrer_base(session, p, "../x")
    assert nouveau_depuis_base(session, profil, "vide", "P2")["ecrit"]


@pytest.mark.parametrize("nom", [".", "..", ".cache", "vide\n", "a\nb", ""])
def test_nom_de_projet_de_base_refuse(session, copie_demo, nom):
    """`.`, `..` (fichier `...xml`), un nom caché ou un saut de ligne final (`$` du motif, qui l'admettait) : refusés,
    rien d'écrit."""
    charger_demo(session, copie_demo)
    p = creer_projet(session, "demo", "P1", "Projet un")
    avant = sorted(x.name for x in (copie_demo / "projets_base").iterdir())
    with pytest.raises(ErreurDepot, match="lettres"):
        enregistrer_base(session, p, nom)
    assert sorted(x.name for x in (copie_demo / "projets_base").iterdir()) == avant
    with pytest.raises(ErreurDepot):
        nouveau_depuis_base(session, p.profil, "coffret\n", "AUTRE")


def test_codes_du_profil_sans_saut_de_ligne_final(tmp_path):
    """`CODE` (standard/schema.py) se lit avec `re.fullmatch` en Python : un code de macro suivi d'un saut de ligne
    est refusé, comme par Pydantic."""
    from typing import Annotated

    from pydantic import Field, TypeAdapter, ValidationError

    from tableau.db.depot_ecriture_profil import chemin_macro
    from tableau.standard.schema import CODE

    assert chemin_macro(tmp_path, "depart").name == "depart.yaml"
    with pytest.raises(ErreurDepot):
        chemin_macro(tmp_path, "depart\n")
    with pytest.raises(ValidationError):
        TypeAdapter(Annotated[str, Field(pattern=CODE)]).validate_python("depart\n")


def test_api_et_cli(fabrique, copie_demo, capsys):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.cli import main
    from tableau.db.base import ouvrir_session

    with ouvrir_session(fabrique, "test") as s:
        charger_demo(s, copie_demo)
        s.commit()
    url = fabrique.kw["bind"].url.render_as_string(hide_password=False)
    c = TestClient(creer_app(url, acteur="test", ecriture=True))
    assert [b["nom"] for b in c.get("/profils/demo/projets_base").json()] == ["coffret"]
    r = c.post("/profils/demo/projets_base/coffret", json={"code": "API1", "titre": "Par l'API"})
    assert r.status_code == 200 and r.json()["id"], r.text
    assert c.post("/profils/demo/projets_base/coffret", json={}).status_code == 422
    r = c.post(f"/projets/{r.json()['id']}/projet_base", json={"nom": "api"})
    assert r.status_code == 200 and r.json()["fichier"] == "projets_base/api.xml"
    autre = c.get("/profils/demo/projets").json()[0]["id"]
    r = c.post(f"/projets/{autre}/projet_base", json={"nom": "api"})
    assert r.status_code == 409 and r.json()["existe"]
    assert main(["--db", url, "projet", "base", "lister", "demo"]) == 0
    assert "coffret" in capsys.readouterr().out
    assert main(["--db", url, "--acteur", "test", "projet", "base", "nouveau", "demo", "coffret", "CLI1", "--titre", "Ligne de commande"]) == 0
    assert "projet CLI1 créé depuis le projet de base coffret" in capsys.readouterr().out
