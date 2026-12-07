"""Syntaxe des scripts de l'éditeur : une erreur empêcherait l'éditeur de démarrer."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

EDITEUR = Path(__file__).resolve().parents[1] / "src" / "tableau" / "editeur"
SCRIPTS = sorted(p for p in EDITEUR.glob("*.js"))


@pytest.mark.skipif(shutil.which("node") is None, reason="node absent")
@pytest.mark.parametrize("script", SCRIPTS, ids=lambda p: p.name)
def test_syntaxe(script: Path) -> None:
    r = subprocess.run(["node", "--check", str(script)], capture_output=True, text=True)
    if r.returncode != 0 and "import" in r.stderr:
        # Script module (import/export) : le vérifier comme module.
        r = subprocess.run(["node", "--input-type=module", "--check"], input=script.read_text(),
                           capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
