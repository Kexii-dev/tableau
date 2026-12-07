"""Atelier d'articles : créer un article dans la base d'articles du profil depuis l'éditeur, comme la gestion des
articles d'EPLAN (formulaire de l'article) et la création d'une macro 3D dans EPLAN Pro Panel.

- Article : `bibliotheque/articles/atelier.yaml` du dossier du profil (un fichier propre à l'atelier, avec son en-tête) ;
  un fabricant nouveau y est ajouté. Le fichier est validé (schéma de la bibliothèque) avant d'être écrit, puis la
  bibliothèque est **rechargée** (`depot_ecriture_profil._ecrire`) : l'article se pose tout de suite sur un schéma ou
  une implantation. Refus du rechargement : tout est remis en l'état.
- Modèle 3D : `bibliotheque/modeles_3d/atelier/<clé>.glb` (dessiné par un gabarit ou un profil, `tableau.bibliotheque
  .atelier`), ou le fichier importé (glb, STL, STEP), désigné par `modele_3d` de l'article.
- Paramètres du dessin : `bibliotheque/articles/atelier.json` (gabarit et paramètres par article), pour rouvrir et
  redessiner ; le fichier JSON n'est pas lu par la bibliothèque.
- Même règles que les autres écritures dans le profil : droit `bibliotheque.ecrire`, profil en lecture seule refusé ;
  un article déjà dans `atelier.yaml` n'est remplacé qu'avec confirmation (`remplacer`, 409 sinon) ; un article défini
  dans **un autre fichier** du profil (saisi à la main, importé d'un catalogue) n'est **jamais réécrit** d'ici.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError
from sqlalchemy.orm import Session

from tableau.constats import msg
from tableau.ecriture_yaml import texte_yaml
from tableau.db.depot import ErreurDepot
from tableau.db.depot_ecriture_profil import ErreurExiste, ResultatEcriture, _ecrire, court
from tableau.db.modeles import Profil

FICHIER = "articles/atelier.yaml"
"""Fichier d'articles de l'atelier, relatif à `bibliotheque/`."""
FICHIER_PARAMETRES = "articles/atelier.json"
DOSSIER_MODELES = "modeles_3d/atelier"
ENTETE = "# Articles créés dans l'atelier d'articles de l'éditeur (à relire, versionner avec le profil).\n"
FORMATS_MODELE = ("glb", "stl", "stp", "step")


@dataclass
class Modele:
    """Fichier de modèle 3D à écrire avec l'article : octets et extension (`glb`, `stl`, `stp`, `step`)."""

    contenu: bytes
    extension: str
    unite: str | None = None
    rotation: tuple[float, float, float] | None = None


def nom_fichier(cle: str) -> str:
    """Nom de fichier sûr tiré de la clé d'un article : `maison:BP-3C/2,5` → `maison-BP-3C-2-5`."""
    nom = re.sub(r"[^A-Za-z0-9_.\-]+", "-", cle).strip("-.") or "article"
    return nom[:100]


def construire(article: dict[str, Any]):
    """Article saisi (forme YAML) → `Article` validé ; refus clair sinon (champ et raison)."""
    from tableau.bibliotheque.schema import Article

    try:
        return Article.model_validate(article)
    except ValidationError as exc:
        e = exc.errors()[0]
        lieu = ".".join(str(p) for p in e["loc"]) or "article"
        raise ErreurDepot(msg("refus.atelier.invalide", lieu=lieu, raison=e["msg"])) from None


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


def lire_parametres(dossier_profil: str | Path | None, cle: str) -> dict[str, Any] | None:
    """Paramètres de dessin gardés pour un article de l'atelier (`gabarit`, `parametres`), ou None."""
    if not dossier_profil:
        return None
    f = Path(dossier_profil) / "bibliotheque" / FICHIER_PARAMETRES
    try:
        return (json.loads(f.read_text(encoding="utf-8")) or {}).get(cle)
    except (OSError, ValueError, AttributeError):
        return None


def ecrire_article_atelier(session: Session, profil: Profil, article: dict[str, Any], modele: Modele | None = None,
                           dessin: dict[str, Any] | None = None, fabricant: dict[str, Any] | None = None,
                           remplacer: bool = False) -> ResultatEcriture:
    """Écrit l'article (forme YAML) dans `bibliotheque/articles/atelier.yaml` du profil, avec son modèle 3D et les
    paramètres de son dessin, puis recharge la bibliothèque. `fabricant` (`code`, `nom`) : fabricant à ajouter s'il
    est inconnu du profil."""
    from tableau.bibliotheque.lecture import lire_bibliotheque
    from tableau.bibliotheque.schema import Bibliotheque, Fabricant

    a = construire(article)
    cle = a.cle
    nom = nom_fichier(cle)
    if modele is not None and modele.extension not in FORMATS_MODELE:
        raise ErreurDepot(msg("refus.atelier.format_modele", format=modele.extension))
    relatif_modele = f"{DOSSIER_MODELES}/{nom}.{modele.extension}" if modele is not None else None

    def chemins(dossier: Path) -> tuple[Path, Path, Path | None]:
        b = dossier / "bibliotheque"
        return b / FICHIER, b / FICHIER_PARAMETRES, (b / relatif_modele) if relatif_modele else None

    def cible(dossier: Path) -> Path:
        fichier, _, _ = chemins(dossier)
        try:
            biblio = lire_bibliotheque(dossier)
        except Exception as exc:  # noqa: BLE001 — bibliothèque illisible : rien n'est écrit
            raise ErreurDepot(msg("refus.ecriture_profil.illisible", dossier=court(dossier), exc=str(exc))) from None
        origine = biblio.origines.get(f"article {cle}") if biblio else None
        rel = fichier.relative_to(dossier).as_posix()
        if origine is not None and origine.resolve() != fichier.resolve():
            raise ErreurDepot(msg("refus.atelier.ailleurs", cle=cle, fichier=origine.relative_to(dossier).as_posix()))
        if origine is not None and not remplacer:
            raise ErreurExiste(msg("refus.ecriture_profil.article_existe", cle=cle, fichier=rel), rel)
        connus = {f.code for f in biblio.bibliotheque.fabricants} if biblio else set()
        if a.fabricant not in connus and not (fabricant and fabricant.get("code") == a.fabricant and fabricant.get("nom")):
            raise ErreurDepot(msg("refus.atelier.fabricant", fabricant=a.fabricant))
        return fichier

    def annexes(dossier: Path) -> list[Path]:
        _, parametres, fichier_modele = chemins(dossier)
        return [parametres, *([fichier_modele] if fichier_modele else [])]

    def ecrire(dossier: Path) -> None:
        fichier, parametres, fichier_modele = chemins(dossier)
        propre = _propre(fichier)
        donnees = dict(article)
        if relatif_modele:
            m: dict[str, Any] = {"fichier": relatif_modele}
            if modele and modele.unite:
                m["unite"] = modele.unite
            if modele and modele.rotation and any(modele.rotation):
                m["rotation"] = list(modele.rotation)
            donnees["modele_3d"] = m
        from tableau.bibliotheque.catalogues import article_yaml

        forme = article_yaml(construire(donnees))
        liste = [x for x in propre.get("articles") or [] if f"{x.get('fabricant')}:{x.get('reference')}" != cle]
        propre["articles"] = [*liste, forme]
        if fabricant and fabricant.get("code") == a.fabricant:
            fabs = propre.get("fabricants") or []
            if not any(f.get("code") == a.fabricant for f in fabs):
                fabs.append(Fabricant(code=a.fabricant, nom=str(fabricant["nom"])[:200]).model_dump(mode="json", exclude_none=True))
                propre["fabricants"] = fabs
        try:
            Bibliotheque.model_validate(propre)
        except ValidationError as exc:
            raise ErreurDepot(msg("refus.ecriture_profil.invalide", fichier=fichier.name, exc=str(exc))) from None
        fichier.parent.mkdir(parents=True, exist_ok=True)
        ordre = ["fabricants", "articles"]
        propre = {k: propre[k] for k in sorted(propre, key=lambda k: ordre.index(k) if k in ordre else 99)}
        fichier.write_text(ENTETE + texte_yaml(propre), encoding="utf-8")
        if fichier_modele is not None and modele is not None:
            fichier_modele.parent.mkdir(parents=True, exist_ok=True)
            fichier_modele.write_bytes(modele.contenu)
        tous: dict[str, Any] = {}
        if parametres.is_file():
            try:
                tous = json.loads(parametres.read_text(encoding="utf-8")) or {}
            except ValueError:
                tous = {}
        if dessin:
            tous[cle] = dessin
        else:
            tous.pop(cle, None)
        parametres.write_text(json.dumps(tous, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")

    return _ecrire(session, profil, f"article {cle}", cible, ecrire, annexes)


__all__ = ["DOSSIER_MODELES", "FICHIER", "FICHIER_PARAMETRES", "Modele", "construire", "ecrire_article_atelier",
           "lire_parametres", "nom_fichier"]
