import os
from pathlib import Path

import pytest
import yaml

from tableau.constats import Gravite
from tableau.profil import ErreurProfil, lire_profil
from tableau.standard.moteur import verifier_profil


def test_demo_sans_constat(profil_demo):
    assert verifier_profil(profil_demo.profil) == []


def test_empreinte_stable(copie_demo, profil_demo):
    assert lire_profil(copie_demo).empreinte == profil_demo.empreinte
    (copie_demo / "standard" / "reperage.yaml").write_text(
        (copie_demo / "standard" / "reperage.yaml").read_text()
        .replace("politique_deplacement: conserve", "politique_deplacement: renumerote")
    )
    assert lire_profil(copie_demo).empreinte != profil_demo.empreinte


def _modifier(dossier: Path, fichier: str, fn) -> None:
    chemin = dossier / fichier
    donnees = yaml.safe_load(chemin.read_text())
    fn(donnees)
    chemin.write_text(yaml.safe_dump(donnees, allow_unicode=True))


def test_schema_invalide(copie_demo):
    _modifier(copie_demo, "standard/lettres.yaml", lambda d: d["lettres"].append({"lettre": "kk", "libelle": {}}))
    with pytest.raises(ErreurProfil, match="lettre"):
        lire_profil(copie_demo)


def test_cle_definie_deux_fois(copie_demo):
    (copie_demo / "standard" / "zz.yaml").write_text("lettres: []\n")
    with pytest.raises(ErreurProfil, match="déjà définie"):
        lire_profil(copie_demo)


def test_incoherences_detectees(copie_demo):
    def casser(d):
        d["conducteurs"]["regles"][0]["couleur"] = "XX"
        d["conducteurs"]["regles"][1]["ordre"] = 1

    _modifier(copie_demo, "standard/conducteurs.yaml", casser)
    _modifier(copie_demo, "standard/lettres.yaml", lambda d: d["lettres"][1]["categories_articles"].append("relais"))
    regles = {c.regle for c in verifier_profil(lire_profil(copie_demo).profil) if c.gravite is Gravite.ERREUR}
    assert {"conducteurs.couleur", "conducteurs.ordre", "lettres.categorie"} <= regles


def test_traduction_manquante(copie_demo):
    _modifier(copie_demo, "standard/lettres.yaml", lambda d: d["lettres"][0]["libelle"].pop("de"))
    constats = verifier_profil(lire_profil(copie_demo).profil)
    assert [c.regle for c in constats] == ["traduction"]


@pytest.mark.parametrize("fichier", ["profil.yaml", "standard/lettres.yaml"])
def test_fichier_non_utf8_refuse(copie_demo, fichier):
    (copie_demo / fichier).write_bytes(b"nom: \xc3")
    with pytest.raises(ErreurProfil, match=r"lettres\.yaml.*UTF-8|profil\.yaml.*UTF-8"):
        lire_profil(copie_demo)


def test_yaml_trop_imbrique_refuse(copie_demo):
    (copie_demo / "standard" / "lettres.yaml").write_text("[" * 5000 + "]" * 5000, encoding="utf-8")
    with pytest.raises(ErreurProfil, match=r"lettres\.yaml.*imbriqué"):
        lire_profil(copie_demo)


def test_bibliotheque_non_utf8_refusee(copie_demo):
    from tableau.bibliotheque.lecture import lire_bibliotheque

    fichier = next((copie_demo / "bibliotheque").rglob("*.yaml"))
    fichier.write_bytes(b"\xff\xfe\x00")
    with pytest.raises(ErreurProfil, match="UTF-8"):
        lire_bibliotheque(copie_demo)


@pytest.mark.parametrize("texte", ["Relais\x85", "a\x85b", "\x85", "a b ", "Kontakt … 24 V"])
def test_ecriture_yaml_aller_retour(texte):
    from tableau.ecriture_yaml import texte_yaml

    donnees = {"nom": texte, "liste": [texte], texte: 1}
    assert yaml.safe_load(texte_yaml(donnees)) == donnees


def test_ecriture_yaml_rendu_inchange(profil_demo):
    """Le rendu des fichiers ordinaires du profil est celui de `yaml.safe_dump` : pas de diff à la réécriture."""
    from tableau.ecriture_yaml import texte_yaml

    for chemin in sorted(profil_demo.dossier.rglob("*.yaml")):
        donnees = yaml.safe_load(chemin.read_text(encoding="utf-8"))
        assert texte_yaml(donnees) == yaml.safe_dump(donnees, allow_unicode=True, sort_keys=False, width=120), chemin


PROFILS_EXTERNES = [p for p in os.environ.get("TABLEAU_PROFILS", "").split(os.pathsep) if p]


@pytest.mark.parametrize("dossier", PROFILS_EXTERNES or [pytest.param(None, marks=pytest.mark.skip("TABLEAU_PROFILS vide"))])
def test_profils_externes(dossier):
    """Vérifie des profils hors dépôt : TABLEAU_PROFILS=/chemin/profil1:/chemin/profil2."""
    from tableau.bibliotheque.controle import verifier_bibliotheque
    from tableau.bibliotheque.lecture import lire_bibliotheque
    from tableau.standard.moteur import MoteurStandard

    lu = lire_profil(dossier)
    constats = verifier_profil(lu.profil)
    biblio = lire_bibliotheque(dossier)
    if biblio is not None:
        constats += verifier_bibliotheque(biblio.bibliotheque, MoteurStandard.depuis_profil(lu.profil))
    assert [c for c in constats if c.gravite is Gravite.ERREUR] == []
