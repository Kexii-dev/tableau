"""Projets de base d'un profil, comme les **Basisprojekte** d'EPLAN (`*.zw9`, [eplan.help](https://www.eplan.help/en-us/infoportal/content/Plattform/2.9/Content/htm/Glossary_o_basisprojekte.htm)).

Un projet de base est le modèle d'un nouveau projet : réglages, structure, pages (page de garde, sommaire…), appareils
et données qu'on veut retrouver dans chaque projet. Dans EPLAN c'est un fichier du répertoire des modèles ; ici c'est
un **fichier d'échange XML** du projet (`tableau.exports.xml_projet`, format ouvert) rangé dans le dossier du profil :

    <profil>/projets_base/<nom>.xml

- Lister : `projets_base` (nom, titre et code du projet du fichier) ; un profil sans dossier connu n'en a pas.
- Nouveau projet depuis un projet de base : `nouveau_depuis_base`, l'import du fichier (`importer_xml`) sous un nouveau
  code et un nouveau titre, dans le profil.
- Créer un projet de base depuis un projet (« Basisprojekt erstellen », [eplan.help](https://www.eplan.help/en-us/infoportal/content/Plattform/2.9/Content/htm/projects_h_basisprojekterstellen.htm)) :
  `enregistrer_base`, le projet exporté (sans révisions) dans le dossier du profil ; droit `bibliotheque.ecrire`
  (données de base), dossier inscriptible ; un fichier existant n'est remplacé qu'avec `remplacer`.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from tableau.constats import msg
from tableau.db.depot import ErreurDepot
from tableau.db.modeles import Profil
from tableau.db.projets import Projet

DOSSIER = "projets_base"
NOM = re.compile(r"[\w-][\w.-]*")
"""Nom d'un projet de base (`re.fullmatch` : pas de saut de ligne final) ; jamais « . » au début (« . », « .. »,
fichier caché)."""


def _dossier(profil: Profil) -> Path | None:
    if not profil.dossier:
        return None
    d = Path(profil.dossier) / DOSSIER
    return d if d.is_dir() else None


def _entete(fichier: Path) -> dict[str, Any]:
    """Code et titre du projet du fichier, lus sans tout analyser (fichier illisible : vides)."""
    try:
        for _evt, e in ET.iterparse(fichier, events=("start",)):
            if e.tag == "projet":
                return {"code": e.get("code"), "titre": e.get("titre") or (e.findtext("titre") or None)}
    except (ET.ParseError, OSError):
        pass
    return {"code": None, "titre": None}


def projets_base(profil: Profil) -> list[dict[str, Any]]:
    """Projets de base du profil, par nom : `nom`, `fichier` (relatif au profil), `code`, `titre`."""
    d = _dossier(profil)
    if d is None:
        return []
    return [{"nom": f.stem, "fichier": f"{DOSSIER}/{f.name}", **_entete(f)} for f in sorted(d.glob("*.xml"))]


def _fichier(profil: Profil, nom: str) -> Path:
    d = _dossier(profil)
    f = d / f"{nom}.xml" if d is not None and NOM.fullmatch(nom or "") else None
    if f is None or not f.is_file():
        raise ErreurDepot(msg("refus.projets_base.absent", nom=nom, code=profil.code,
                              liste=", ".join(x["nom"] for x in projets_base(profil)) or "-"))
    return f


def nouveau_depuis_base(session: Session, profil: Profil, nom: str, code: str, titre: str | None = None,
                        ecrire: bool = True) -> dict[str, Any]:
    """Nouveau projet `code` du profil, tiré du projet de base `nom` (rapport de l'import XML)."""
    from tableau.db.depot_xml import importer_xml

    return importer_xml(session, _fichier(profil, nom).read_bytes(), code, profil.code, titre, ecrire) | {"base": nom}


def enregistrer_base(session: Session, projet: Projet, nom: str, remplacer: bool = False) -> dict[str, Any]:
    """Écrit le projet comme projet de base `nom` du profil (« Basisprojekt erstellen ») : `fichier` (relatif au
    profil), `remplace`."""
    from tableau.db.acces import verifier_droit
    from tableau.db.depot_ecriture_profil import ErreurExiste, dossier_ecriture
    from tableau.exports.xml_projet import exporter_xml

    if not NOM.fullmatch(nom or ""):
        raise ErreurDepot(msg("refus.projets_base.nom", nom=nom))
    verifier_droit(session, "bibliotheque.ecrire", f"projet de base {nom}")
    d = dossier_ecriture(projet.profil) / DOSSIER
    f = d / f"{nom}.xml"
    existe = f.is_file()
    if existe and not remplacer:
        raise ErreurExiste(msg("refus.projets_base.existe", fichier=f"{DOSSIER}/{f.name}"), f"{DOSSIER}/{f.name}")
    contenu = exporter_xml(session, projet)
    d.mkdir(exist_ok=True)
    f.write_bytes(contenu)
    return {"nom": nom, "fichier": f"{DOSSIER}/{f.name}", "remplace": existe}
