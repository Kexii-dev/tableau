"""L'allemand du programme s'écrit à la suisse : « ss », jamais « ß »."""

from __future__ import annotations

from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
DOSSIERS = [RACINE / "src" / "tableau", RACINE / "exemples"]
EXTENSIONS = {".py", ".js", ".yaml", ".yml", ".html", ".css", ".csv", ".json"}


def test_pas_de_eszett() -> None:
    fautifs = []
    for dossier in DOSSIERS:
        for f in dossier.rglob("*"):
            if f.suffix not in EXTENSIONS or "vendor" in f.parts or not f.is_file():
                continue
            for n, ligne in enumerate(f.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
                if "ß" in ligne:
                    fautifs.append(f"{f.relative_to(RACINE)}:{n}")
    assert not fautifs, "« ß » trouvé (écrire « ss ») : " + ", ".join(fautifs)
