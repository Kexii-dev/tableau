"""Éditeur de symboles : créer ou modifier un symbole de la bibliothèque du profil depuis l'éditeur, comme l'éditeur
de symboles d'EPLAN (« Symboleditor » : ouvrir un symbole, le dessiner, poser ses points de connexion, l'enregistrer
dans la bibliothèque de symboles).

Même chemin que l'atelier d'articles (`depot_atelier`) et les macros créées (`depot_ecriture_profil`) : le profil est
un dossier de fichiers YAML versionnés, la base n'en est que la copie chargée.

- Symbole : `bibliotheque/symboles/editeur.yaml` du dossier du profil (un fichier propre à l'éditeur de symboles, avec
  son en-tête). Le fichier est validé (schéma de la bibliothèque) avant d'être écrit, puis la bibliothèque est
  **rechargée** (`depot_ecriture_profil._ecrire`) : le symbole se pose tout de suite sur un schéma. Refus du
  rechargement (définition inconnue, port sur un point logique absent, macro qui cite un symbole retiré…) : le fichier
  est remis en l'état et rien n'est chargé.
- Symbole d'un **autre fichier** (écrit à la main, importé de QElectroTech) : ce fichier n'est jamais réécrit (ses
  commentaires seraient perdus) ; le symbole de même code écrit dans `symboles/editeur.yaml` le **remplace** au
  chargement (`bibliotheque.lecture`). « Revenir à l'original » = le supprimer de `symboles/editeur.yaml`.
- Droit `bibliotheque.ecrire`, profil en lecture seule refusé ; un symbole déjà là n'est remplacé qu'avec confirmation
  (`remplacer`, 409 sinon).
- Supprimer : un symbole de `symboles/editeur.yaml` en est retiré (un symbole d'un autre fichier se retire dans ce
  fichier). Posé dans un projet : seulement avec `confirmer` (409 sinon, `ErreurUtilise`) ; il reste alors en base
  pour ces projets (le chargement garde un symbole utilisé), rien ne casse.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from tableau.bibliotheque.lecture import FICHIER_SYMBOLES as FICHIER
from tableau.constats import msg
from tableau.db.depot import ErreurDepot
from tableau.db.depot_ecriture_profil import ErreurExiste, ErreurUtilise, ResultatEcriture, _ecrire, court
from tableau.db.modeles import Profil
from tableau.ecriture_yaml import texte_yaml

ENTETE = "# Symboles dessinés dans l'éditeur de symboles de l'éditeur (à relire, versionner avec le profil).\n"


def construire(symbole: dict[str, Any], dessin: dict[str, Any] | None = None):
    """Symbole saisi (forme YAML) → `Symbole` validé ; `dessin` (formes et cadre de l'éditeur) : sa géométrie est
    écrite ici (`dessin_symbole.ecrire_dessin`), elle remplace `geometrie`. Refus clair sinon (champ et raison)."""
    from tableau.bibliotheque.dessin_symbole import ErreurDessin, ecrire_dessin
    from tableau.bibliotheque.schema import Symbole

    if not isinstance(symbole, dict):
        raise ErreurDepot(msg("refus.symboles.invalide", lieu="symbole", raison="dictionnaire attendu"))
    donnees = dict(symbole)
    if dessin is not None:
        ports = [p for p in donnees.get("ports") or [] if isinstance(p, dict)
                 and all(isinstance(p.get(k), (int, float)) and not isinstance(p.get(k), bool) for k in ("x", "y"))]
        try:
            donnees["geometrie"] = ecrire_dessin(dessin, ports)
        except ErreurDessin as exc:
            raise ErreurDepot(exc.args[0]) from None
    try:
        return Symbole.model_validate(donnees)
    except ValidationError as exc:
        e = exc.errors()[0]
        lieu = ".".join(str(p) for p in e["loc"]) or "symbole"
        raise ErreurDepot(msg("refus.symboles.invalide", lieu=lieu, raison=e["msg"])) from None


def _propre(fichier: Path) -> dict[str, Any]:
    if not fichier.is_file():
        return {}
    try:
        contenu = yaml.safe_load(fichier.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        raise ErreurDepot(msg("refus.ecriture_profil.illisible", dossier=court(fichier, 2), exc=str(exc))) from None
    if not isinstance(contenu, dict):
        raise ErreurDepot(msg("refus.ecriture_profil.illisible", dossier=court(fichier, 2), exc="dictionnaire attendu"))
    return contenu


def _lire(dossier: Path):
    from tableau.bibliotheque.lecture import lire_bibliotheque

    try:
        return lire_bibliotheque(dossier)
    except Exception as exc:  # noqa: BLE001 — bibliothèque illisible : rien n'est écrit
        raise ErreurDepot(msg("refus.ecriture_profil.illisible", dossier=court(dossier), exc=str(exc))) from None


def _ecrire_propre(fichier: Path, propre: dict[str, Any]) -> None:
    """`symboles/editeur.yaml` validé (format de la bibliothèque), puis écrit avec son en-tête ; retiré s'il est vide."""
    from tableau.bibliotheque.schema import Bibliotheque

    propre = {k: v for k, v in propre.items() if v not in (None, [], {})}
    try:
        Bibliotheque.model_validate(propre)
    except ValidationError as exc:
        raise ErreurDepot(msg("refus.ecriture_profil.invalide", fichier=fichier.name, exc=str(exc))) from None
    if not propre:
        fichier.unlink(missing_ok=True)
        return
    fichier.parent.mkdir(parents=True, exist_ok=True)
    fichier.write_text(ENTETE + texte_yaml(propre), encoding="utf-8")


def nature_symbole(biblio, code: str) -> str | None:
    """Où le symbole est défini : `editeur` (propre à `symboles/editeur.yaml`), `surcharge` (autre fichier, remplacé
    par celui de `symboles/editeur.yaml`), `fichier` (autre fichier), None (inconnu de la bibliothèque sur disque)."""
    if biblio is None:
        return None
    if code in biblio.surcharges_symboles:
        return "surcharge"
    origine = biblio.origines.get(f"symboles {code}")
    if origine is None:
        return None
    return "editeur" if origine == biblio.dossier / FICHIER else "fichier"


def projets_employant(session: Session, profil: Profil, code: str) -> list[str]:
    """Codes des projets où le symbole est posé, triés."""
    from tableau.db.bibliotheque import Symbole
    from tableau.db.projets import Projet
    from tableau.db.schemas import Page, PlacementSymbole

    ids = (select(Page.projet_id).join(PlacementSymbole, PlacementSymbole.page_id == Page.id)
           .join(Symbole, Symbole.id == PlacementSymbole.symbole_id)
           .where(Symbole.profil_id == profil.id, Symbole.code == code))
    return list(session.scalars(select(Projet.code).where(Projet.id.in_(ids)).order_by(Projet.code)))


def ecrire_symbole(session: Session, profil: Profil, symbole: dict[str, Any], dessin: dict[str, Any] | None = None,
                   remplacer: bool = False) -> ResultatEcriture:
    """Écrit le symbole (forme YAML ; `dessin` : formes de l'éditeur, qui donnent sa géométrie) dans
    `bibliotheque/symboles/editeur.yaml` du profil, puis recharge la bibliothèque. Déjà dans ce fichier, ou défini dans
    un autre (alors remplacé au chargement, l'autre fichier n'est pas touché) : sur confirmation (`remplacer`).
    `action` du résultat : `ecrit` ou `surcharge`."""
    from tableau.bibliotheque.dessin_symbole import symbole_yaml

    sy = construire(symbole, dessin)
    code = sy.code
    etat = {"surcharge": False}

    def cible(dossier: Path) -> Path:
        fichier = dossier / "bibliotheque" / FICHIER
        biblio = _lire(dossier)
        rel = fichier.relative_to(dossier).as_posix()
        nature = nature_symbole(biblio, code)
        if nature in ("fichier", "surcharge"):
            etat["surcharge"] = True
            if not remplacer:
                ailleurs = (biblio.surcharges_symboles[code].origine if nature == "surcharge"
                            else biblio.origines[f"symboles {code}"]).relative_to(dossier).as_posix()
                gabarit = "refus.symboles.surcharge_a_confirmer" if nature == "fichier" else "refus.symboles.surcharge_existe"
                raise ErreurExiste(msg(gabarit, code=code, fichier=ailleurs, editeur=rel), rel)
        elif nature == "editeur" and not remplacer:
            raise ErreurExiste(msg("refus.symboles.existe", code=code, fichier=rel), rel)
        return fichier

    def ecrire(dossier: Path) -> None:
        fichier = dossier / "bibliotheque" / FICHIER
        propre = _propre(fichier)
        liste = [x for x in propre.get("symboles") or [] if not (isinstance(x, dict) and x.get("code") == code)]
        propre["symboles"] = [*liste, symbole_yaml(sy)]
        _ecrire_propre(fichier, propre)

    r = _ecrire(session, profil, f"symbole {code}", cible, ecrire)
    r.action = "surcharge" if etat["surcharge"] else "ecrit"
    return r


def supprimer_symbole(session: Session, profil: Profil, code: str, confirmer: bool = False) -> ResultatEcriture:
    """Retire le symbole de `symboles/editeur.yaml`, puis recharge la bibliothèque : un symbole propre à ce fichier
    disparaît (`action` : `supprime`), un symbole qui en remplaçait un autre lui rend la place (`original`). Un symbole
    d'un autre fichier est refusé (le retirer là). Posé dans un projet : `confirmer` pour le supprimer (il reste en
    base pour ces projets)."""
    etat: dict[str, Any] = {"action": "supprime", "projets": []}

    def cible(dossier: Path) -> Path:
        fichier = dossier / "bibliotheque" / FICHIER
        biblio = _lire(dossier)
        nature = nature_symbole(biblio, code)
        if nature is None:
            raise ErreurDepot(msg("refus.symboles.inconnu", code=code))
        if nature == "fichier":
            raise ErreurDepot(msg("refus.symboles.autre_fichier", code=code,
                                  fichier=biblio.origines[f"symboles {code}"].relative_to(dossier).as_posix()))
        if nature == "surcharge":
            etat["action"] = "original"
        else:
            etat["projets"] = projets_employant(session, profil, code)
            if etat["projets"] and not confirmer:
                raise ErreurUtilise(msg("refus.symboles.employe", code=code, n=len(etat["projets"]),
                                        projets=", ".join(etat["projets"][:10])), etat["projets"])
        return fichier

    def ecrire(dossier: Path) -> None:
        fichier = dossier / "bibliotheque" / FICHIER
        propre = _propre(fichier)
        propre["symboles"] = [x for x in propre.get("symboles") or [] if not (isinstance(x, dict) and x.get("code") == code)]
        _ecrire_propre(fichier, propre)

    r = _ecrire(session, profil, f"symbole {code}", cible, ecrire)
    r.action = etat["action"]
    r.projets = etat["projets"]
    return r


__all__ = ["FICHIER", "construire", "ecrire_symbole", "nature_symbole", "projets_employant", "supprimer_symbole"]
