from tableau.cli import main

from .conftest import PROFIL_DEMO


def test_verifier(capsys):
    assert main(["profil", "verifier", str(PROFIL_DEMO)]) == 0
    assert "0 erreur" in capsys.readouterr().out


def test_charger(tmp_path, capsys):
    db = f"sqlite:///{tmp_path / 'cli.db'}"
    assert main(["--db", db, "db", "migrer"]) == 0
    assert main(["--db", db, "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 2
    assert main(["--db", db, "--acteur", "cli", "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert "article : 45 créé(s)" in capsys.readouterr().out


def test_repere(capsys):
    assert main(["repere", "verifier", str(PROFIL_DEMO), "--", "-K1", "-K1"]) == 1
    assert main(["repere", "convertir", str(PROFIL_DEMO), "folio-lettre-numero", "21K5"]) == 0
    assert "21K5 → -K5" in capsys.readouterr().out
