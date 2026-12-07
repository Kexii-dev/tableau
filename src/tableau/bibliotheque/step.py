"""Import STEP des modèles 3D de fabricant (Pro Panel, suite), comme « 3D-Grafik importieren » d'EPLAN Pro Panel (un
fichier STEP d'article devient la macro 3D de l'article) : le fichier `.stp` / `.step` d'un article
(`modele_3d.fichier`) est lu par **OpenCASCADE** (noyau B-rep, liaisons OCP : extra facultatif `step`) puis **maillé**
en glTF binaire ; ce maillage est stocké et affiché comme un modèle glTF de la bibliothèque (mêmes contrôles, mêmes
limites : `TAILLE_MAX` pour le fichier STEP et pour le maillage, `SOMMETS_MAX` sommets — la flèche du maillage est
relâchée jusqu'à tenir), versionné par l'empreinte du fichier STEP. Le fichier STEP lui-même est gardé : l'export STEP
de l'armoire reprend alors les **solides du fabricant** (`assembler`) au lieu de la boîte de l'article.

**Lecture sûre** : OpenCASCADE tourne dans un **processus séparé** (`python -I -m tableau.bibliotheque._step_ocp`),
avec un **délai** (`DELAI`, s), une **mémoire bornée** (`MEMOIRE`, octets, `RLIMIT_AS`) et un temps processeur borné
(POSIX), dans un dossier temporaire, avec un environnement réduit ; il ne lit que le fichier donné et n'ouvre aucune
connexion. Le maillage produit est relu par le lecteur sûr des glTF (`tableau.bibliotheque.modeles_3d.lire`).

**Couleurs et structure d'assemblage** : le fichier est lu par le **lecteur XDE** d'OpenCASCADE (couleurs et noms) ;
l'arbre de l'assemblage (assemblages, sous-assemblages, pièces, chaque occurrence à sa place) devient l'arbre des nœuds
nommés du glTF et les couleurs (face, occurrence, pièce, héritée) des matériaux, que la visionneuse et l'export glTF
montrent. Un fichier qui déclare des références externes (assemblage réparti sur plusieurs fichiers) est lu par le
lecteur simple, qui ne les suit pas (une forme sans couleur).

Sans OpenCASCADE, rien n'est exigé : l'article garde sa boîte (contrôle `bibliotheque.modele_3d_step`), l'export STEP
garde ses boîtes. Licences : OpenCASCADE (OCCT) LGPL 2.1 avec exception, OCP Apache 2.0, compatibles AGPL.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from tableau.bibliotheque.modeles_3d import SOMMETS_MAX, TAILLE_MAX, ErreurModele3D, lire

DELAI = 120.0
"""Durée maximale d'une conversion (s)."""
MEMOIRE = 3 * 1024 ** 3
"""Mémoire maximale du processus de conversion (octets, espace d'adressage)."""
EXTENSIONS = (".stp", ".step")
_CACHE: dict[str, bytes] = {}
_CACHE_MAX = 64


def disponible() -> bool:
    """OpenCASCADE (OCP) installé : extra `step`."""
    return importlib.util.find_spec("OCP") is not None


def est_step(fichier: str) -> bool:
    return fichier.lower().endswith(EXTENSIONS)


def _limites() -> None:  # pragma: no cover - dans le processus enfant
    try:
        import resource

        resource.setrlimit(resource.RLIMIT_AS, (MEMOIRE, MEMOIRE))
        resource.setrlimit(resource.RLIMIT_CPU, (int(DELAI) + 5, int(DELAI) + 10))
    except (ImportError, ValueError, OSError):
        pass


def _lancer(arguments: list[str], dossier: str, delai: float) -> subprocess.CompletedProcess:
    env = {"PATH": os.environ.get("PATH", ""), "HOME": dossier, "TMPDIR": dossier, "LANG": "C.UTF-8"}
    if os.name == "nt":  # pragma: no cover
        env["SYSTEMROOT"] = os.environ.get("SYSTEMROOT", "")
    try:
        return subprocess.run([sys.executable, "-I", "-m", "tableau.bibliotheque._step_ocp", *arguments], cwd=dossier,
                              env=env, capture_output=True, timeout=delai, check=False,
                              preexec_fn=_limites if os.name == "posix" else None)  # noqa: PLW1509
    except subprocess.TimeoutExpired:
        raise ErreurModele3D(f"STEP : conversion interrompue après {delai:g} s") from None


def _erreur(r: subprocess.CompletedProcess) -> str:
    lignes = [x for x in r.stderr.decode("utf-8", "replace").splitlines() if x.strip()]
    if r.returncode < 0:
        return f"processus arrêté (signal {-r.returncode} : mémoire ou temps dépassé)"
    return lignes[-1][:300] if lignes else f"code {r.returncode}"


def convertir(contenu: bytes, delai: float = DELAI) -> bytes:
    """Fichier STEP → glTF binaire (mètres) contrôlé. ErreurModele3D si OpenCASCADE manque, si le fichier est trop
    gros, illisible, trop long à convertir, ou si le maillage dépasse les limites."""
    if not disponible():
        raise ErreurModele3D("STEP : OpenCASCADE absent (installer l'extra `step` : cadquery-ocp)")
    if len(contenu) > TAILLE_MAX:
        raise ErreurModele3D(f"STEP : {len(contenu)} octets, au plus {TAILLE_MAX} admis")
    tete = contenu.lstrip()[:13]
    if not tete.startswith(b"ISO-10303-21"):
        raise ErreurModele3D("STEP : en-tête « ISO-10303-21 » attendu (fichier STEP texte, partie 21)")
    cle = hashlib.sha256(contenu).hexdigest()
    if cle in _CACHE:
        return _CACHE[cle]
    with tempfile.TemporaryDirectory(prefix="tableau-step-") as dossier:
        entree, sortie = Path(dossier) / "modele.stp", Path(dossier) / "modele.glb"
        entree.write_bytes(contenu)
        r = _lancer(["mailler", str(entree), str(sortie), str(SOMMETS_MAX)], dossier, delai)
        if r.returncode != 0 or not sortie.is_file():
            raise ErreurModele3D(f"STEP : {_erreur(r)}")
        glb = sortie.read_bytes()
    if len(glb) > TAILLE_MAX:
        raise ErreurModele3D(f"STEP : maillage de {len(glb)} octets, au plus {TAILLE_MAX} admis")
    lire(glb, "glb")  # relu par le lecteur sûr
    if len(_CACHE) >= _CACHE_MAX:
        _CACHE.pop(next(iter(_CACHE)))
    _CACHE[cle] = glb
    return glb


def assembler(nom: str, elements: list[dict], delai: float = DELAI) -> bytes:
    """Assemblage STEP AP214 (OpenCASCADE) : `elements` — `nom`, `couleur`, et `boite` (x, y, z, largeur, hauteur,
    profondeur, mm) ou `step` (contenu du fichier du fabricant) et `matrice` (4 × 4 en lignes, mm)."""
    if not disponible():
        raise ErreurModele3D("STEP : OpenCASCADE absent (installer l'extra `step` : cadquery-ocp)")
    with tempfile.TemporaryDirectory(prefix="tableau-step-") as dossier:
        fichiers: dict[str, str] = {}
        sortie = []
        for e in elements:
            e = dict(e)
            if e.get("step") is not None:
                cle = hashlib.sha256(e["step"]).hexdigest()
                if cle not in fichiers:
                    fichiers[cle] = str(Path(dossier) / f"{cle}.stp")
                    Path(fichiers[cle]).write_bytes(e["step"])
                e["step"] = fichiers[cle]
            sortie.append(e)
        description = Path(dossier) / "assemblage.json"
        description.write_text(json.dumps({"nom": nom, "elements": sortie}), encoding="utf-8")
        cible = Path(dossier) / "armoire.stp"
        r = _lancer(["assembler", str(description), str(cible)], dossier, delai)
        if r.returncode != 0 or not cible.is_file():
            raise ErreurModele3D(f"STEP : {_erreur(r)}")
        return textes_iso(cible.read_bytes())


def _x2(m: re.Match) -> str:
    unites = m.group(0).encode("utf-16-be")  # hors du plan de base : paire de substitution, comme la norme le veut
    return "\\X2\\" + unites.hex().upper() + "\\X0\\"


def textes_iso(contenu: bytes) -> bytes:
    """Fichier STEP en ASCII seul, comme ISO 10303-21 le veut : OpenCASCADE écrit les noms non ASCII (« butée ») en
    UTF-8 brut, qu'un lecteur strict lit en Latin-1 (« butÃ©e ») ; chaque suite de caractères hors ASCII devient
    `\\X2\\hhhh…\\X0\\` (UTF-16, comme l'export écrit à la main, `tableau.exports.step`). Hors des chaînes, un
    fichier STEP n'a que de l'ASCII : la conversion ne touche que les textes. Un fichier qui n'est pas de l'UTF-8 (octets
    Latin-1 recopiés d'un fichier de fabricant) se lit en Latin-1."""
    try:
        texte = contenu.decode("utf-8")
    except UnicodeDecodeError:
        texte = contenu.decode("latin-1")
    if texte.isascii():
        return contenu
    return re.sub(r"[^\x00-\x7f]+", _x2, texte).encode("ascii")


__all__ = ["DELAI", "EXTENSIONS", "MEMOIRE", "assembler", "convertir", "disponible", "est_step", "textes_iso"]
