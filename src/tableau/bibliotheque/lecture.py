"""Lecture de la bibliothèque d'un profil : `<profil>/bibliotheque/**/*.yaml`.

Chaque fichier est un dictionnaire dont les clés de premier niveau sont celles
de `Bibliotheque` (`fabricants`, `articles`, `symboles`…). Les listes
de tous les fichiers sont concaténées, dans l'ordre des chemins.

Gestion des articles (atelier) : `articles/atelier.yaml`, et lui seul, peut porter deux listes de plus, lues ici
et appliquées après la fusion (jamais un autre fichier n'est réécrit pour modifier ou retirer un article) :

- `surcharges` : copie complète d'un article défini dans un autre fichier, qui **remplace** l'original (même clé) ;
  l'original changé depuis la surcharge est signalé (`bibliotheque.surcharge`), une surcharge sans original reste un
  article à part entière (signalé) ;
- `masques` : clés d'articles **masqués** : ils restent dans la bibliothèque (un projet qui les emploie ne casse pas)
  mais ne sont plus proposés à la sélection (`Article.masque` en base).

Le format est décrit dans `docs/architecture/format-profil.md`.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from tableau.bibliotheque.schema import Article, Bibliotheque, SurchargeArticle
from tableau.constats import Constat, avertissement, msg
from tableau.profil import ErreurProfil, _lire_yaml

DOSSIER = "bibliotheque"
FICHIER_ATELIER = "articles/atelier.yaml"
"""Fichier de l'atelier d'articles, relatif à `bibliotheque/` : le seul qui porte `surcharges` et `masques`."""
CLES_ATELIER = ("surcharges", "masques")


@dataclass(frozen=True, slots=True)
class Surcharge:
    """Surcharge d'un article (`articles/atelier.yaml`) : l'original qu'elle remplace (None : sans original, l'article
    n'est plus défini ailleurs), son fichier, et si l'original a changé depuis la surcharge."""

    original: Article | None
    origine: Path | None
    original_modifie: bool = False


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
    surcharges: dict[str, Surcharge] = field(default_factory=dict)
    """Clé d'article → surcharge appliquée (`articles/atelier.yaml`)."""
    masques: frozenset[str] = frozenset()
    """Clés des articles masqués (`articles/atelier.yaml`) : chargés, mais plus proposés à la sélection."""
    avis: list[Constat] = field(default_factory=list)
    """Avertissements de la lecture (surcharge dont l'original a changé ou disparu, masque d'un article inconnu)."""


def empreinte_article(a: Article) -> str:
    """Empreinte d'un article tel qu'écrit (avant la lecture de son modèle 3D) : 16 caractères hexadécimaux, gardée
    avec la surcharge pour signaler un original changé depuis."""
    canon = json.dumps(a.model_dump(mode="json"), sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()[:16]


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
    atelier = dossier / FICHIER_ATELIER
    surcharges: list[SurchargeArticle] = []
    masques: list[str] = []
    for chemin in sorted(dossier.rglob("*.yaml")):
        contenu = _lire_yaml(chemin) or {}
        if not isinstance(contenu, dict):
            raise ErreurProfil(f"{chemin} : un dictionnaire est attendu")
        if any(k in contenu for k in CLES_ATELIER):
            contenu = dict(contenu)
            speciaux = {k: contenu.pop(k) for k in CLES_ATELIER if k in contenu}
            if chemin != atelier:
                erreurs += [f"  {chemin.relative_to(dossier)} : {k} : admis seulement dans {FICHIER_ATELIER}" for k in speciaux]
            else:
                erreurs += _lire_atelier(speciaux, surcharges, masques)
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
    avis: list[Constat] = []
    appliquees = _surcharger(dossier, atelier, fusion["articles"], origines, surcharges, avis)
    connues = {a.cle for a in fusion["articles"]}
    for cle in sorted(set(masques)):
        if cle not in connues:
            avis.append(avertissement("bibliotheque.surcharge", msg("bibliotheque.masque_inconnu", cle=cle), cle))
    fusion["articles"], fichiers = _modeles_3d(dossier, fusion["articles"], origines)
    b = Bibliotheque(**fusion)
    caches = frozenset(masques) & connues
    e = empreinte(b)
    if caches:  # les masques changent ce qui se charge (`Article.masque`) : ils changent l'empreinte
        e = hashlib.sha256((e + json.dumps(sorted(caches))).encode("utf-8")).hexdigest()
    return BibliothequeLue(b, dossier, e, origines, fichiers, appliquees, caches, avis)


def _lire_atelier(speciaux: dict[str, Any], surcharges: list[SurchargeArticle], masques: list[str]) -> list[str]:
    """`surcharges` et `masques` de `articles/atelier.yaml` contrôlés ; erreurs au format de la lecture."""
    erreurs = []
    s = speciaux.get("surcharges")
    if s is not None:
        if not isinstance(s, list):
            erreurs.append(f"  {FICHIER_ATELIER} : surcharges : une liste est attendue")
        else:
            for i, x in enumerate(s):
                try:
                    surcharges.append(SurchargeArticle.model_validate(x))
                except ValidationError as exc:
                    for e in exc.errors():
                        loc = ".".join(str(p) for p in e["loc"])
                        erreurs.append(f"  {FICHIER_ATELIER} : surcharges.{i}.{loc} : {e['msg']}")
    m = speciaux.get("masques")
    if m is not None:
        if not isinstance(m, list) or not all(isinstance(x, str) and ":" in x for x in m):
            erreurs.append(f"  {FICHIER_ATELIER} : masques : une liste de clés d'articles (fabricant:référence) est attendue")
        else:
            masques.extend(m)
    return erreurs


def _surcharger(dossier: Path, atelier: Path, articles: list[Any], origines: dict[str, Path],
                surcharges: list[SurchargeArticle], avis: list[Constat]) -> dict[str, Surcharge]:
    """Chaque surcharge remplace l'article de même clé (à sa place dans la liste) ; sans original, elle s'ajoute."""
    index = {a.cle: i for i, a in enumerate(articles)}
    appliquees: dict[str, Surcharge] = {}
    erreurs = []
    for s in surcharges:
        cle = s.article.cle
        if cle in appliquees:
            erreurs.append(f"  {FICHIER_ATELIER} : surcharges : article {cle} surchargé deux fois")
            continue
        i = index.get(cle)
        origine = origines.get(f"article {cle}")
        if i is not None and origine == atelier:
            erreurs.append(f"  {FICHIER_ATELIER} : surcharges : article {cle} défini dans ce fichier (le modifier là)")
            continue
        if i is None:
            articles.append(s.article)
            index[cle] = len(articles) - 1
            origines[f"article {cle}"] = atelier
            appliquees[cle] = Surcharge(None, None)
            avis.append(avertissement("bibliotheque.surcharge", msg("bibliotheque.surcharge_sans_original", cle=cle,
                                                                   origine=s.origine or "?"), cle))
            continue
        original = articles[i]
        modifie = bool(s.empreinte_origine) and s.empreinte_origine != empreinte_article(original)
        articles[i] = s.article
        appliquees[cle] = Surcharge(original, origine, modifie)
        if modifie:
            avis.append(avertissement("bibliotheque.surcharge", msg(
                "bibliotheque.surcharge_original_modifie", cle=cle,
                origine=origine.relative_to(dossier).as_posix() if origine else "?"), cle))
    if erreurs:
        raise ErreurProfil(f"bibliothèque {dossier} invalide :\n" + "\n".join(erreurs))
    return appliquees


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
