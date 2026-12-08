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
  un article déjà dans `atelier.yaml` n'est remplacé qu'avec confirmation (`remplacer`, 409 sinon). Un fichier écrit à
  la main ou importé d'un catalogue n'est **jamais réécrit** d'ici (inventaire § 7).

Gestion des articles (« Artikelverwaltung » d'EPLAN : nouveau, copier, modifier, supprimer, quel que soit le fichier) :

- Modifier un article d'un **autre fichier** : une **surcharge** (copie complète de l'article, `surcharges` de
  `atelier.yaml`) l'emporte sur l'original au chargement ; le fichier d'origine reste tel quel. Confirmée comme un
  remplacement (`remplacer`). « Revenir à l'original » (`revenir_original`) retire la surcharge.
- Supprimer : un article propre à `atelier.yaml` en est retiré (avec son modèle 3D et son dessin) ; un article d'un
  autre fichier est **masqué** (`masques` de `atelier.yaml`) : chargé, mais plus proposé à la sélection ;
  `afficher_article` le rend. Un article employé par un projet ne l'est qu'avec confirmation (`confirmer`, 409 sinon,
  `ErreurUtilise`) : il reste en base pour le projet (masqué), rien ne casse.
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

from tableau.bibliotheque.lecture import FICHIER_ATELIER as FICHIER
from tableau.constats import msg
from tableau.ecriture_yaml import texte_yaml
from tableau.db.depot import ErreurDepot
from tableau.db.depot_ecriture_profil import ErreurExiste, ErreurUtilise, ResultatEcriture, _ecrire, court
from tableau.db.modeles import Profil

FICHIER_PARAMETRES = "articles/atelier.json"
DOSSIER_MODELES = "modeles_3d/atelier"
ENTETE = "# Articles créés dans l'atelier d'articles de l'éditeur (à relire, versionner avec le profil).\n"
FORMATS_MODELE = ("glb", "stl", "stp", "step")
ORDRE = ("fabricants", "articles", "surcharges", "masques")
"""Ordre des listes dans `atelier.yaml`."""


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


def _cle(x: Any) -> str | None:
    return f"{x.get('fabricant')}:{x.get('reference')}" if isinstance(x, dict) else None


def _cle_surcharge(x: Any) -> str | None:
    return _cle(x.get("article")) if isinstance(x, dict) else None


def _lire(dossier: Path):
    from tableau.bibliotheque.lecture import lire_bibliotheque

    try:
        return lire_bibliotheque(dossier)
    except Exception as exc:  # noqa: BLE001 — bibliothèque illisible : rien n'est écrit
        raise ErreurDepot(msg("refus.ecriture_profil.illisible", dossier=court(dossier), exc=str(exc))) from None


def _ecrire_propre(fichier: Path, propre: dict[str, Any]) -> None:
    """`atelier.yaml` validé (format de la bibliothèque, surcharges et masques compris), puis écrit avec son en-tête ;
    listes vides omises, fichier retiré s'il ne reste rien."""
    from tableau.bibliotheque.lecture import CLES_ATELIER, _lire_atelier
    from tableau.bibliotheque.schema import Bibliotheque

    propre = {k: v for k, v in propre.items() if v not in (None, [], {})}
    speciaux = {k: propre[k] for k in CLES_ATELIER if k in propre}
    try:
        Bibliotheque.model_validate({k: v for k, v in propre.items() if k not in speciaux})
    except ValidationError as exc:
        raise ErreurDepot(msg("refus.ecriture_profil.invalide", fichier=fichier.name, exc=str(exc))) from None
    if erreurs := _lire_atelier(speciaux, [], []):
        raise ErreurDepot(msg("refus.ecriture_profil.invalide", fichier=fichier.name,
                              exc="; ".join(e.strip() for e in erreurs)))
    if not propre:
        fichier.unlink(missing_ok=True)
        return
    fichier.parent.mkdir(parents=True, exist_ok=True)
    propre = {k: propre[k] for k in sorted(propre, key=lambda k: ORDRE.index(k) if k in ORDRE else 99)}
    fichier.write_text(ENTETE + texte_yaml(propre), encoding="utf-8")


def _ecrire_parametres(parametres: Path, cle: str, dessin: dict[str, Any] | None) -> None:
    """Dessin gardé de l'article (`atelier.json`) : posé, ou retiré (`dessin` None)."""
    tous: dict[str, Any] = {}
    if parametres.is_file():
        try:
            tous = json.loads(parametres.read_text(encoding="utf-8")) or {}
        except ValueError:
            tous = {}
    elif not dessin:
        return
    if dessin:
        tous[cle] = dessin
    else:
        tous.pop(cle, None)
    parametres.parent.mkdir(parents=True, exist_ok=True)
    parametres.write_text(json.dumps(tous, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def ecrire_article_atelier(session: Session, profil: Profil, article: dict[str, Any], modele: Modele | None = None,
                           dessin: dict[str, Any] | None = None, fabricant: dict[str, Any] | None = None,
                           remplacer: bool = False) -> ResultatEcriture:
    """Écrit l'article (forme YAML) dans `bibliotheque/articles/atelier.yaml` du profil, avec son modèle 3D et les
    paramètres de son dessin, puis recharge la bibliothèque. `fabricant` (`code`, `nom`) : fabricant à ajouter s'il
    est inconnu du profil. Article défini dans un autre fichier : écrit en **surcharge** (sur confirmation,
    `remplacer`), le fichier d'origine n'est pas touché. `action` du résultat : `ecrit` ou `surcharge`."""
    from tableau.bibliotheque.lecture import empreinte_article
    from tableau.bibliotheque.schema import Fabricant

    a = construire(article)
    cle = a.cle
    nom = nom_fichier(cle)
    if modele is not None and modele.extension not in FORMATS_MODELE:
        raise ErreurDepot(msg("refus.atelier.format_modele", format=modele.extension))
    relatif_modele = f"{DOSSIER_MODELES}/{nom}.{modele.extension}" if modele is not None else None
    surcharge: dict[str, Any] = {}
    """Article d'un autre fichier : la surcharge à écrire (`origine`, `empreinte_origine`)."""

    def chemins(dossier: Path) -> tuple[Path, Path, Path | None]:
        b = dossier / "bibliotheque"
        return b / FICHIER, b / FICHIER_PARAMETRES, (b / relatif_modele) if relatif_modele else None

    def cible(dossier: Path) -> Path:
        fichier, _, _ = chemins(dossier)
        biblio = _lire(dossier)
        origine = biblio.origines.get(f"article {cle}") if biblio else None
        rel = fichier.relative_to(dossier).as_posix()
        deja = biblio.surcharges.get(cle) if biblio else None
        if origine is not None and (origine.resolve() != fichier.resolve() or deja is not None):
            # Article d'un autre fichier (ou déjà surchargé) : jamais réécrit, une surcharge dans atelier.yaml l'emporte.
            ailleurs = origine.relative_to(dossier).as_posix()
            if not remplacer:
                gabarit = "refus.atelier.surcharge_a_confirmer" if deja is None else "refus.atelier.surcharge_existe"
                raise ErreurExiste(msg(gabarit, cle=cle, fichier=ailleurs, atelier=rel), rel)
            original = deja.original if deja is not None else biblio.bibliotheque.article(cle)
            surcharge["surcharge"] = True
            if original is not None:
                surcharge["origine"] = (deja.origine if deja is not None and deja.origine else origine).relative_to(dossier / "bibliotheque").as_posix()
                surcharge["empreinte_origine"] = empreinte_article(original)
        elif origine is not None and not remplacer:
            raise ErreurExiste(msg("refus.ecriture_profil.article_existe", cle=cle, fichier=rel), rel)
        connus = {f.code for f in biblio.bibliotheque.fabricants} if biblio else set()
        if a.fabricant not in connus and not (fabricant and fabricant.get("code") == a.fabricant and fabricant.get("nom")):
            raise ErreurDepot(msg("refus.atelier.fabricant", fabricant=a.fabricant))
        return fichier

    def annexes(dossier: Path) -> list[Path]:
        _, parametres, fichier_modele = chemins(dossier)
        return [parametres, *([fichier_modele] if fichier_modele else [])]

    def ecrire(dossier: Path) -> None:
        from tableau.bibliotheque.catalogues import article_yaml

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
        forme = article_yaml(construire(donnees))
        if surcharge:
            liste = [x for x in propre.get("surcharges") or [] if _cle_surcharge(x) != cle]
            entree = {k: surcharge[k] for k in ("origine", "empreinte_origine") if surcharge.get(k)}
            propre["surcharges"] = [*liste, {**entree, "article": forme}]
        else:
            liste = [x for x in propre.get("articles") or [] if _cle(x) != cle]
            propre["articles"] = [*liste, forme]
        if fabricant and fabricant.get("code") == a.fabricant:
            fabs = propre.get("fabricants") or []
            if not any(f.get("code") == a.fabricant for f in fabs):
                fabs.append(Fabricant(code=a.fabricant, nom=str(fabricant["nom"])[:200]).model_dump(mode="json", exclude_none=True))
                propre["fabricants"] = fabs
        _ecrire_propre(fichier, propre)
        if fichier_modele is not None and modele is not None:
            fichier_modele.parent.mkdir(parents=True, exist_ok=True)
            fichier_modele.write_bytes(modele.contenu)
        _ecrire_parametres(parametres, cle, dessin)

    r = _ecrire(session, profil, f"article {cle}", cible, ecrire, annexes)
    r.action = "surcharge" if surcharge else "ecrit"
    return r


# --- gestion des articles : supprimer, masquer, afficher, revenir à l'original -----------------------------------


def projets_a_confirmer(session: Session, profil: Profil, cle: str, confirmer: bool) -> list[str]:
    """Projets qui emploient l'article ; sans `confirmer`, refus 409 qui les nomme (comme EPLAN qui signale l'article
    employé avant de le retirer)."""
    from tableau.db.depot_bibliotheque import article_par_cle, projets_employant

    a = article_par_cle(session, profil, cle)
    projets = projets_employant(session, a) if a is not None else []
    if projets and not confirmer:
        raise ErreurUtilise(msg("refus.atelier.employe", cle=cle, n=len(projets), projets=", ".join(projets[:10])),
                            projets)
    return projets


def _modele_propre(dossier: Path, article: Any) -> Path | None:
    """Fichier de modèle 3D écrit par l'atelier pour cet article (`modeles_3d/atelier/…`), ou None."""
    m = (article.get("modele_3d") or {}).get("fichier") if isinstance(article, dict) else None
    if not m or not str(m).startswith(DOSSIER_MODELES + "/") or ".." in str(m):
        return None
    return dossier / "bibliotheque" / m


def _gerer(session: Session, profil: Profil, cle: str, action: str, faire, confirmer: bool = False,
           emploi: bool = False) -> ResultatEcriture:
    """Écriture de gestion dans `atelier.yaml` : `faire(dossier, biblio, propre)` modifie `propre` et rend les fichiers
    de modèle 3D à retirer ; le dessin gardé (`atelier.json`) suit une suppression ou un retour à l'original.
    `emploi` : les projets qui emploient l'article sont signalés (confirmation, `projets` du résultat)."""
    etat: dict[str, Any] = {"retirer": [], "projets": []}

    def chemins(dossier: Path) -> tuple[Path, Path]:
        b = dossier / "bibliotheque"
        return b / FICHIER, b / FICHIER_PARAMETRES

    def cible(dossier: Path) -> Path:
        fichier, _ = chemins(dossier)
        biblio = _lire(dossier)
        if biblio is None or biblio.bibliotheque.article(cle) is None:
            raise ErreurDepot(msg("refus.atelier.article_inconnu", cle=cle))
        propre = _propre(fichier)
        etat["retirer"] = faire(dossier, biblio, propre)
        etat["propre"] = propre
        if emploi:
            etat["projets"] = projets_a_confirmer(session, profil, cle, confirmer)
        return fichier

    def annexes(dossier: Path) -> list[Path]:
        return [chemins(dossier)[1], *etat["retirer"]]

    def ecrire(dossier: Path) -> None:
        fichier, parametres = chemins(dossier)
        _ecrire_propre(fichier, etat["propre"])
        for f in etat["retirer"]:
            f.unlink(missing_ok=True)
        if action in ("supprime", "original"):
            _ecrire_parametres(parametres, cle, None)

    r = _ecrire(session, profil, f"article {cle}", cible, ecrire, annexes)
    r.action = action
    r.projets = etat["projets"]
    return r


def nature_article(biblio, cle: str) -> str | None:
    """Où l'article est défini, pour la gestion des articles : `atelier` (propre à `atelier.yaml`, ou surcharge sans
    original), `surcharge` (autre fichier, surchargé), `fichier` (autre fichier), None (inconnu)."""
    if biblio is None or biblio.bibliotheque.article(cle) is None:
        return None
    s = biblio.surcharges.get(cle)
    if s is not None:
        return "surcharge" if s.original is not None else "atelier"
    origine = biblio.origines.get(f"article {cle}")
    return "atelier" if origine is not None and origine == biblio.dossier / FICHIER else "fichier"


def supprimer_article(session: Session, profil: Profil, cle: str, confirmer: bool = False) -> ResultatEcriture:
    """« Supprimer » de la gestion des articles : un article propre à `atelier.yaml` (ou une surcharge sans original)
    en est retiré, avec son modèle 3D et son dessin ; un article d'un autre fichier est masqué (`masquer_article`), son
    fichier n'étant jamais réécrit. Employé par un projet : seulement avec `confirmer` (il reste alors en base pour le
    projet, masqué : rien ne casse)."""
    from tableau.bibliotheque.lecture import lire_bibliotheque

    biblio = None
    if profil.dossier and (Path(profil.dossier) / "profil.yaml").is_file():
        try:
            biblio = lire_bibliotheque(profil.dossier)
        except Exception:  # noqa: BLE001 — l'écriture refusera clairement
            biblio = None
    if nature_article(biblio, cle) in ("fichier", "surcharge"):
        return masquer_article(session, profil, cle, confirmer)

    def faire(dossier: Path, biblio, propre: dict[str, Any]) -> list[Path]:
        retires = [x for x in propre.get("articles") or [] if _cle(x) == cle]
        retires += [x.get("article") for x in propre.get("surcharges") or [] if _cle_surcharge(x) == cle]
        if not retires:
            raise ErreurDepot(msg("refus.atelier.pas_dans_atelier", cle=cle, fichier=FICHIER))
        propre["articles"] = [x for x in propre.get("articles") or [] if _cle(x) != cle]
        propre["surcharges"] = [x for x in propre.get("surcharges") or [] if _cle_surcharge(x) != cle]
        propre["masques"] = [m for m in propre.get("masques") or [] if m != cle]
        return [f for x in retires if (f := _modele_propre(dossier, x)) is not None]

    return _gerer(session, profil, cle, "supprime", faire, confirmer, emploi=True)


def masquer_article(session: Session, profil: Profil, cle: str, confirmer: bool = False) -> ResultatEcriture:
    """Masque un article d'un autre fichier (`masques` de `atelier.yaml`) : il reste chargé (projets), mais n'est plus
    proposé à la sélection. Employé par un projet : seulement avec `confirmer`."""

    def faire(dossier: Path, biblio, propre: dict[str, Any]) -> list[Path]:
        if nature_article(biblio, cle) == "atelier":
            raise ErreurDepot(msg("refus.atelier.masquer_propre", cle=cle, fichier=FICHIER))
        masques = list(propre.get("masques") or [])
        if cle in masques:
            raise ErreurDepot(msg("refus.atelier.deja_masque", cle=cle))
        propre["masques"] = sorted([*masques, cle])
        return []

    return _gerer(session, profil, cle, "masque", faire, confirmer, emploi=True)


def afficher_article(session: Session, profil: Profil, cle: str) -> ResultatEcriture:
    """Rend un article masqué à la sélection (retiré de `masques`)."""

    def faire(dossier: Path, biblio, propre: dict[str, Any]) -> list[Path]:
        masques = list(propre.get("masques") or [])
        if cle not in masques:
            raise ErreurDepot(msg("refus.atelier.pas_masque", cle=cle))
        propre["masques"] = [m for m in masques if m != cle]
        return []

    return _gerer(session, profil, cle, "affiche", faire)


def revenir_original(session: Session, profil: Profil, cle: str) -> ResultatEcriture:
    """« Revenir à l'original » : retire la surcharge de l'article (et le modèle 3D que l'atelier avait écrit pour
    elle) ; la définition de son fichier d'origine reprend effet."""

    def faire(dossier: Path, biblio, propre: dict[str, Any]) -> list[Path]:
        s = biblio.surcharges.get(cle)
        if s is None or s.original is None:
            raise ErreurDepot(msg("refus.atelier.sans_surcharge", cle=cle))
        retiree = next((x.get("article") for x in propre.get("surcharges") or [] if _cle_surcharge(x) == cle), None)
        propre["surcharges"] = [x for x in propre.get("surcharges") or [] if _cle_surcharge(x) != cle]
        f = _modele_propre(dossier, retiree)
        original = s.original.modele_3d.fichier if s.original.modele_3d else None
        return [f] if f is not None and f != dossier / "bibliotheque" / str(original) else []

    return _gerer(session, profil, cle, "original", faire)


__all__ = ["DOSSIER_MODELES", "FICHIER", "FICHIER_PARAMETRES", "Modele", "afficher_article", "construire",
           "ecrire_article_atelier", "lire_parametres", "masquer_article", "nature_article", "nom_fichier",
           "projets_a_confirmer", "revenir_original", "supprimer_article"]
