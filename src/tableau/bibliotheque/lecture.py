"""Lecture de la bibliothèque d'un profil : `<profil>/bibliotheque/**/*.yaml`.

Chaque fichier est un dictionnaire dont les clés de premier niveau sont celles
de `Bibliotheque` (`fabricants`, `articles`, `symboles`…). Les listes
de tous les fichiers sont concaténées, dans l'ordre des chemins.

Le format est décrit dans `docs/architecture/format-profil.md`.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from tableau.bibliotheque.schema import Bibliotheque
from tableau.profil import ErreurProfil, _lire_yaml

DOSSIER = "bibliotheque"


@dataclass(frozen=True, slots=True)
class BibliothequeLue:
    bibliotheque: Bibliotheque
    dossier: Path
    empreinte: str
    origines: dict[str, Path]
    """Clé d'élément (`article acme:TB-2.5`…) → fichier qui le définit."""
    fichiers_3d: dict[str, tuple[str, bytes, bytes | None]] = field(default_factory=dict)
    """Modèles 3D d'article (Pro Panel, étape 4) : empreinte SHA-256 → (format, contenu, fichier STEP d'origine ou
    None), lus et contrôlés (`tableau.bibliotheque.modeles_3d`, `tableau.bibliotheque.step`)."""


def empreinte(b: Bibliotheque) -> str:
    canon = json.dumps(b.model_dump(mode="json"), sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()


def _cle(collection: str, element: Any) -> str:
    if collection == "articles":
        return f"article {element.cle}"
    if collection == "traductions":
        return f"traduction {element.langue}:{element.source}"
    return f"{collection} {getattr(element, 'code', '?')}"


def lire_bibliotheque(dossier_profil: str | Path) -> BibliothequeLue | None:
    """Lit la bibliothèque d'un profil, ou `None` si le profil n'en a pas."""
    dossier = Path(dossier_profil) / DOSSIER
    if not dossier.is_dir():
        return None
    fusion: dict[str, list[Any]] = {nom: [] for nom in Bibliotheque.model_fields}
    origines: dict[str, Path] = {}
    erreurs: list[str] = []
    for chemin in sorted(dossier.rglob("*.yaml")):
        contenu = _lire_yaml(chemin) or {}
        if not isinstance(contenu, dict):
            raise ErreurProfil(f"{chemin} : un dictionnaire est attendu")
        try:
            partie = Bibliotheque.model_validate(contenu)
        except ValidationError as exc:
            for e in exc.errors():
                loc = ".".join(str(p) for p in e["loc"])
                erreurs.append(f"  {chemin.relative_to(dossier)} : {loc} : {e['msg']}")
            continue
        for nom in contenu:
            for element in getattr(partie, nom):
                fusion[nom].append(element)
                origines.setdefault(_cle(nom, element), chemin)
    if erreurs:
        raise ErreurProfil(f"bibliothèque {dossier} invalide :\n" + "\n".join(erreurs))
    fusion["articles"], fichiers = _modeles_3d(dossier, fusion["articles"], origines)
    b = Bibliotheque(**fusion)
    return BibliothequeLue(b, dossier, empreinte(b), origines, fichiers)


def _modeles_3d(dossier: Path, articles: list[Any], origines: dict[str, Path]) -> tuple[list[Any], dict[str, tuple[str, bytes]]]:
    """Lit et contrôle le fichier de chaque modèle 3D d'article ; ses champs calculés (format, empreinte, taille,
    boîte englobante) complètent l'article : un fichier changé change l'empreinte de l'article et de la
    bibliothèque."""
    from tableau.bibliotheque.modeles_3d import ErreurModele3D, lire_fichier
    from tableau.bibliotheque.schema import CHAMPS_CALCULES_3D

    sortie, fichiers, erreurs = [], {}, []
    for a in articles:
        if a.modele_3d is None:
            sortie.append(a)
            continue
        try:
            calcules, contenu = lire_fichier(dossier, a.modele_3d)
        except ErreurModele3D as exc:
            source = origines.get(f"article {a.cle}")
            erreurs.append(f"  {source.relative_to(dossier) if source else '?'} : article {a.cle} : modèle 3D {exc}")
            continue
        if calcules["format"] is not None:  # un STEP sans OpenCASCADE : rien à stocker
            fichiers[calcules["empreinte"]] = (calcules["format"], contenu, calcules.get("step"))
        m = a.modele_3d.model_copy(update={k: calcules[k] for k in CHAMPS_CALCULES_3D})
        sortie.append(a.model_copy(update={"modele_3d": m}))
    if erreurs:
        raise ErreurProfil(f"bibliothèque {dossier} invalide :\n" + "\n".join(erreurs))
    return sortie, fichiers
