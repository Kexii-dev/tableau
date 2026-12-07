"""Lecture d'un profil depuis un dossier de fichiers YAML.

Disposition :

    <profil>/
      profil.yaml          code, nom, organisation, version, notes
      standard/*.yaml      parties du standard (reperage, lettres, conducteurs…),
                           fusionnées par clé de premier niveau

Le format est décrit dans `docs/architecture/format-profil.md`.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError

from tableau.standard.schema import Profil


class ErreurProfil(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class ProfilLu:
    profil: Profil
    dossier: Path
    empreinte: str
    """SHA-256 du contenu canonique : deux chargements identiques ont la même empreinte."""

    def contenu(self) -> dict[str, Any]:
        return self.profil.model_dump(mode="json")


def _lire_yaml(chemin: Path) -> Any:
    try:
        with chemin.open(encoding="utf-8") as f:
            return yaml.safe_load(f)
    except yaml.YAMLError as exc:
        raise ErreurProfil(f"{chemin} : YAML invalide : {exc}") from exc
    except UnicodeDecodeError as exc:
        raise ErreurProfil(f"{chemin} : fichier non encodé en UTF-8 (octet invalide en position {exc.start})") from exc
    except RecursionError as exc:
        raise ErreurProfil(f"{chemin} : YAML trop profondément imbriqué") from exc


def empreinte(profil: Profil) -> str:
    canon = json.dumps(profil.model_dump(mode="json"), sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()


def lire_profil(dossier: str | Path) -> ProfilLu:
    dossier = Path(dossier)
    racine = dossier / "profil.yaml"
    if not racine.is_file():
        raise ErreurProfil(f"{racine} introuvable")
    entete = _lire_yaml(racine)
    if not isinstance(entete, dict):
        raise ErreurProfil(f"{racine} : un dictionnaire est attendu")
    if "standard" in entete:
        raise ErreurProfil(f"{racine} : le standard se place dans standard/*.yaml")

    standard: dict[str, Any] = {}
    origine: dict[str, Path] = {}
    for chemin in sorted((dossier / "standard").glob("*.yaml")):
        partie = _lire_yaml(chemin) or {}
        if not isinstance(partie, dict):
            raise ErreurProfil(f"{chemin} : un dictionnaire est attendu")
        for cle, valeur in partie.items():
            if cle in standard:
                raise ErreurProfil(f"{chemin} : clé {cle!r} déjà définie dans {origine[cle]}")
            standard[cle] = valeur
            origine[cle] = chemin

    try:
        profil = Profil.model_validate({**entete, "standard": standard})
    except ValidationError as exc:
        lignes = []
        for e in exc.errors():
            chemin = ".".join(str(p) for p in e["loc"])
            lignes.append(f"  {chemin} : {e['msg']}")
        raise ErreurProfil(f"profil {dossier} invalide :\n" + "\n".join(lignes)) from exc
    return ProfilLu(profil, dossier, empreinte(profil))
