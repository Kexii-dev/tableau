"""Écriture dans le profil depuis le projet, comme EPLAN.

EPLAN écrit une macro créée (« Makro erstellen ») directement dans la bibliothèque de macros (un fichier par macro dans
le répertoire des macros) et un article créé depuis le schéma (« Artikel erzeugen ») dans la base d'articles. Ici, le
profil est un dossier de fichiers YAML versionnés : l'éditeur y écrit un fichier propre, puis **recharge la
bibliothèque** du profil, pour que la macro ou l'article serve tout de suite.

- Dossier : celui retenu au chargement du profil (`Profil.dossier`, `tableau profil charger`) ; absent, introuvable ou
  non inscriptible (protégé en écriture sur le disque, comme un répertoire de données de base protégé d'EPLAN) : le
  profil est **en lecture seule**, l'écriture est refusée.
- Droit : `bibliotheque.ecrire` (comme le droit de modifier les données de base dans la gestion des droits d'EPLAN).
- Macro : `bibliotheque/macros/<code>.yaml`, un fichier par macro (comme les fichiers `.ema` d'EPLAN) ; un fichier qui
  la contient déjà n'est **réécrit qu'avec confirmation** (`remplacer`), et seulement s'il a été écrit par l'éditeur
  (son en-tête) ; une macro de même code définie dans un autre fichier ou dans un fichier écrit à la main (commentaires
  gardés) n'est jamais réécrite (refus : la modifier là).
- Article : `bibliotheque/catalogues/articles-crees.yaml`, comme l'import de catalogues ; même règle de confirmation.
- Le profil sur disque doit être celui de la base (même code) ; une version **publiée** dont les fichiers du standard
  ont changé depuis ne se recharge plus (il faut changer son numéro) : refusé avant d'écrire. La bibliothèque, elle,
  n'est pas figée par la publication du standard (`tableau biblio charger` la recharge à tout moment, comme les données
  de base d'EPLAN, distinctes du projet de base).
- Rechargement refusé (bibliothèque devenue incohérente) : le fichier est remis dans son état d'avant et rien n'est
  chargé.
"""

from __future__ import annotations

import logging
import os
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from sqlalchemy import select
from sqlalchemy.orm import Session

from tableau.constats import Constat, msg
from tableau.ecriture_yaml import texte_yaml
from tableau.db.depot import ErreurDepot
from tableau.db.modeles import Profil, StatutVersion, VersionStandard

DOSSIER_MACROS = "macros"
"""Sous-dossier de `bibliotheque/` où l'éditeur écrit les macros créées (un fichier par macro)."""


class ErreurExiste(ErreurDepot):
    """L'élément est déjà dans le fichier visé : il n'est remplacé qu'avec confirmation (`remplacer`)."""

    def __init__(self, message, fichier: str) -> None:
        super().__init__(message)
        self.fichier = fichier


class ErreurUtilise(ErreurDepot):
    """Gestion des articles : l'article à masquer ou supprimer est employé par des projets ; il ne l'est qu'avec
    confirmation (`confirmer`), comme EPLAN qui signale l'article employé. Le projet ne casse pas : l'article reste en
    base pour lui (masqué)."""

    def __init__(self, message, projets: list[str]) -> None:
        super().__init__(message)
        self.projets = projets


@dataclass(slots=True)
class ResultatEcriture:
    fichier: Path
    """Fichier écrit, chemin absolu."""
    relatif: str
    """Le même, relatif au dossier du profil (`bibliotheque/macros/depart.yaml`)."""
    remplace: bool
    chargement: str
    """Résultat du rechargement de la bibliothèque (`chargee`, `inchangee`)."""
    constats: list[Constat] = field(default_factory=list)
    action: str | None = None
    """Gestion des articles : ce qui a été fait (`ecrit`, `surcharge`, `supprime`, `masque`, `affiche`, `original`)."""
    projets: list[str] = field(default_factory=list)
    """Gestion des articles : projets qui emploient l'article masqué ou supprimé (confirmé)."""


_journal = logging.getLogger(__name__)


def court(chemin: Path, niveaux: int = 1) -> str:
    """Chemin montré dans un refus : ses derniers éléments seulement (`bibliotheque/atelier.yaml`). Les refus partent
    vers les clients de l'API : jamais le chemin absolu du serveur (il reste dans le journal du serveur)."""
    return Path(*chemin.parts[-niveaux:]).as_posix() if chemin.parts else ""


def dossier_ecriture(profil: Profil) -> Path:
    """Dossier du profil où écrire, ou refus clair : profil en lecture seule (aucun dossier retenu, dossier absent,
    ou protégé en écriture). Le refus ne nomme pas le dossier (chemin du serveur) : il va au journal."""
    if not profil.dossier:
        raise ErreurDepot(msg("refus.ecriture_profil.sans_dossier", code=profil.code))
    d = Path(profil.dossier)
    if not (d / "profil.yaml").is_file():
        _journal.info("profil %r en lecture seule : dossier %s introuvable", profil.code, d)
        raise ErreurDepot(msg("refus.ecriture_profil.dossier_absent", code=profil.code))
    biblio = d / "bibliotheque"
    x = biblio if biblio.is_dir() else d
    if not os.access(x, os.W_OK | os.X_OK):
        _journal.info("profil %r en lecture seule : %s protégé en écriture", profil.code, x)
        raise ErreurDepot(msg("refus.ecriture_profil.lecture_seule", code=profil.code))
    return d


def _verifier_profil_disque(session: Session, profil: Profil, dossier: Path):
    """Le profil sur disque est celui de la base, et son standard se recharge (pas de version publiée modifiée)."""
    from tableau.db.depot import _meme_contenu
    from tableau.profil import ErreurProfil, lire_profil

    try:
        lu = lire_profil(dossier)
    except ErreurProfil as exc:
        raise ErreurDepot(msg("refus.ecriture_profil.illisible", dossier=court(dossier), exc=str(exc))) from None
    if lu.profil.code != profil.code:
        raise ErreurDepot(msg("refus.ecriture_profil.autre_profil", dossier=court(dossier), code=lu.profil.code,
                              attendu=profil.code))
    v = session.scalar(select(VersionStandard).where(VersionStandard.profil_id == profil.id,
                                                     VersionStandard.numero == lu.profil.version))
    if (v is not None and v.statut is not StatutVersion.BROUILLON and v.empreinte != lu.empreinte
            and not _meme_contenu(v.contenu, lu)):
        raise ErreurDepot(msg("refus.ecriture_profil.publie", code=profil.code, version=v.numero, statut=v.statut.value))
    return lu


def _ecrire(session: Session, profil: Profil, quoi: str, cible: Callable[[Path], Path],
            ecrire: Callable[[Path], None], annexes: Callable[[Path], list[Path]] | None = None) -> ResultatEcriture:
    """Droit, dossier, profil sur disque ; écriture du fichier ; rechargement de la bibliothèque (fichier remis en
    l'état si le rechargement est refusé). `annexes` : autres fichiers que l'écriture touche (modèle 3D de l'article,
    paramètres de l'atelier), remis en l'état avec lui."""
    from tableau.bibliotheque.lecture import lire_bibliotheque
    from tableau.db.acces import verifier_droit
    from tableau.db.depot_bibliotheque import charger_bibliotheque
    from tableau.profil import ErreurProfil
    from tableau.standard.moteur import MoteurStandard

    verifier_droit(session, "bibliotheque.ecrire", quoi)
    dossier = dossier_ecriture(profil)
    lu = _verifier_profil_disque(session, profil, dossier)
    fichier = cible(dossier)
    touches = [fichier, *(annexes(dossier) if annexes else [])]
    avants = {f: (f.read_bytes() if f.is_file() else None) for f in touches}
    avant = avants[fichier]

    def remettre() -> None:
        for f, contenu in avants.items():
            if contenu is None:
                f.unlink(missing_ok=True)
            else:
                f.write_bytes(contenu)

    try:
        ecrire(dossier)
        biblio = lire_bibliotheque(dossier)
        r = charger_bibliotheque(session, profil, biblio, MoteurStandard.depuis_profil(lu.profil),
                                 lu.profil.organisation.langues)
    except ErreurProfil as exc:
        remettre()
        raise ErreurDepot(msg("refus.ecriture_profil.rechargement", fichier=fichier.name, exc=str(exc))) from None
    except BaseException:
        remettre()
        raise
    return ResultatEcriture(fichier, fichier.relative_to(dossier).as_posix(), avant is not None, r.action, r.constats)


# --- macros ----------------------------------------------------------------------------------------------


def chemin_macro(dossier: Path, code: str) -> Path:
    from tableau.standard.schema import CODE
    import re

    if not re.fullmatch(CODE, code or "") or len(code) > 60:
        raise ErreurDepot(msg("refus.ecriture_profil.code_macro", code=code))
    return dossier / "bibliotheque" / DOSSIER_MACROS / f"{code}.yaml"


ENTETE_MACRO = "# Macro « "


def _ecrit_ici(fichier: Path) -> bool:
    """Fichier écrit par l'éditeur (son en-tête) : le seul qu'il réécrit, sur confirmation."""
    try:
        with fichier.open(encoding="utf-8") as f:
            return f.readline().startswith(ENTETE_MACRO)
    except OSError:
        return False


def _texte_macro(macro: dict[str, Any], projet: str | None, propre: dict[str, Any]) -> str:
    entete = (f"# Macro « {macro['code']} » créée depuis le projet {projet} (« Makro erstellen » d'EPLAN).\n"
              if projet else f"# Macro « {macro['code']} » (« Makro erstellen » d'EPLAN).\n")
    return entete + texte_yaml(propre)


def ecrire_macro_dans_profil(session: Session, profil: Profil, macro: dict[str, Any], remplacer: bool = False,
                             projet: str | None = None) -> ResultatEcriture:
    """Écrit la macro créée dans `bibliotheque/macros/<code>.yaml` du profil, puis recharge la bibliothèque."""
    from tableau.bibliotheque.lecture import lire_bibliotheque
    from tableau.bibliotheque.schema import Bibliotheque

    code = macro.get("code") or ""

    def cible(dossier: Path) -> Path:
        fichier = chemin_macro(dossier, code)
        try:
            biblio = lire_bibliotheque(dossier)
        except Exception as exc:  # noqa: BLE001 — bibliothèque illisible : rien n'est écrit
            raise ErreurDepot(msg("refus.ecriture_profil.illisible", dossier=court(dossier), exc=str(exc))) from None
        ailleurs = biblio.origines.get(f"macros {code}") if biblio else None
        if ailleurs is not None and (ailleurs.resolve() != fichier.resolve() or not _ecrit_ici(fichier)):
            # Fichier écrit à la main (commentaires, autres macros) : jamais réécrit d'ici.
            raise ErreurDepot(msg("refus.ecriture_profil.macro_ailleurs", code=code,
                                  fichier=ailleurs.relative_to(dossier).as_posix()))
        if ailleurs is not None and not remplacer:
            raise ErreurExiste(msg("refus.ecriture_profil.macro_existe", code=code,
                                   fichier=fichier.relative_to(dossier).as_posix()), fichier.relative_to(dossier).as_posix())
        return fichier

    def ecrire(dossier: Path) -> None:
        fichier = chemin_macro(dossier, code)
        propre: dict[str, Any] = {}
        if fichier.is_file():
            propre = yaml.safe_load(fichier.read_text(encoding="utf-8")) or {}
            if not isinstance(propre, dict):
                raise ErreurDepot(msg("refus.macros.ecrire_macro", chemin=fichier))
        liste = [m for m in propre.get("macros") or [] if m.get("code") != code]
        propre = {**propre, "macros": [*liste, macro]}
        try:
            Bibliotheque.model_validate(propre)
        except ValueError as exc:
            raise ErreurDepot(msg("refus.ecriture_profil.invalide", fichier=fichier.name, exc=str(exc))) from None
        fichier.parent.mkdir(parents=True, exist_ok=True)
        fichier.write_text(_texte_macro(macro, projet, propre), encoding="utf-8")

    return _ecrire(session, profil, f"macro {code}", cible, ecrire)


# --- articles (« Artikel erzeugen ») ----------------------------------------------------------------------


def ecrire_article_dans_profil(session: Session, profil: Profil, article, remplacer: bool = False) -> ResultatEcriture:
    """Écrit l'article créé depuis le câble du schéma dans `bibliotheque/catalogues/articles-crees.yaml` du profil
    (`catalogues.ecrire_article`), puis recharge la bibliothèque."""
    from tableau.bibliotheque.catalogues import SORTIE_ARTICLES_CREES, ErreurCatalogue, chemin_sortie, ecrire_article
    from tableau.constats import texte_erreur

    def cible(dossier: Path) -> Path:
        fichier = chemin_sortie(dossier, SORTIE_ARTICLES_CREES, SORTIE_ARTICLES_CREES)
        if fichier.is_file() and not remplacer:
            try:
                propre = yaml.safe_load(fichier.read_text(encoding="utf-8")) or {}
            except yaml.YAMLError:
                propre = {}
            if any(f"{a.get('fabricant')}:{a.get('reference')}" == article.cle
                   for a in (propre.get("articles") or []) if isinstance(a, dict)):
                rel = fichier.relative_to(dossier).as_posix()
                raise ErreurExiste(msg("refus.ecriture_profil.article_existe", cle=article.cle, fichier=rel), rel)
        return fichier

    def ecrire(dossier: Path) -> None:
        try:
            ecrire_article(dossier, article, None, remplacer)
        except ErreurCatalogue as exc:
            raise ErreurDepot(texte_erreur(exc) if not exc.args else exc.args[0]) from None

    return _ecrire(session, profil, f"article {article.cle}", cible, ecrire)


__all__ = ["DOSSIER_MACROS", "ErreurExiste", "ErreurUtilise", "ResultatEcriture", "chemin_macro", "court", "dossier_ecriture",
           "ecrire_article_dans_profil", "ecrire_macro_dans_profil"]
