"""Écritures groupées des navigateurs, comme l'édition des propriétés de plusieurs objets d'EPLAN.

Dans un navigateur d'EPLAN (appareils, câbles…), on sélectionne plusieurs lignes et on ouvre leurs
propriétés : une valeur saisie s'écrit sur tous les objets choisis, les champs laissés tels quels ne
changent pas. Même principe ici, pour les appareils et les câbles :

- `libelle` : libellé dans la langue du projet (vide : effacé) ;
- `structure` : repère de structure (`=A1+S01`), créé au besoin ;
- `proprietes` : propriétés libres, `{nom: valeur}` (valeur vide : la propriété est retirée) ;
- `longueur` (m) : câbles seulement ;
- `article` : l'article de chaque appareil choisi, comme l'onglet « Artikel » des propriétés de plusieurs objets
  d'EPLAN (la première ligne d'article de la fonction principale). Selon la sorte d'appareil : un câble change ses
  conducteurs (`depot_cables.changer_article_cable`, câble confectionné compris : ses fiches suivent), une carte
  d'automate ses points (`depot_automates.changer_article`), un autre appareil (fiche, appareil simple) garde ses
  fonctions et porte le nouvel article (`changer_article_appareil`). L'article doit être de la même sorte que
  l'appareil (câble, carte, fiche, autre) ; un bornier est refusé (l'article de ses bornes se change dans la
  fenêtre de bornier, étages compris), une fiche d'un câble confectionné aussi (elle suit l'article du câble).

L'éditeur, comme la fenêtre d'EPLAN, montre dans chaque champ la valeur commune des objets choisis, ou
`<<Différentes valeurs>>` quand ils en ont plusieurs ; seuls les champs changés sont envoyés, donc écrits.

**Tout ou rien** : chaque appareil et chaque valeur sont vérifiés avant la première écriture, et
l'écriture se fait dans la transaction de l'appelant (une requête de l'API, une commande) ; un refus
pendant l'écriture — droit, verrou d'un autre (journal), vérification en ligne au commit — annule le tout.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterable, Mapping
from typing import Any

from sqlalchemy.orm import Session

from tableau.constats import msg
from tableau.db import journal as _journal  # noqa: F401  (branche le journal automatique)
from tableau.db.depot import ErreurDepot
from tableau.db.depot_projets import _article, appareil_par_repere, appliquer_structure, lire_structure
from tableau.db.projets import Appareil, ArticleFonction, Projet

CHAMPS = ("libelle", "structure", "proprietes", "longueur", "article")
CHAMPS_CABLE = ("longueur",)
PROPRIETES_RESERVEES = ("longueur", "ordre_affectation")
"""Propriétés tenues par le programme (longueur de câble vérifiée, ordre d'affectation) : pas en propriété libre."""

SORTES = ("cable", "carte", "bornier", "fiche", "appareil")
"""Sortes d'appareils pour le changement d'article : un article ne va qu'à un appareil de sa sorte."""

NOMS_SORTES = {"cable": "un câble", "carte": "une carte d'automate", "bornier": "une borne", "fiche": "une fiche",
               "appareil": "un appareil simple"}


def resoudre_appareils(projet: Projet, references: Iterable[Any]) -> list[Appareil]:
    """Appareils du projet désignés par leur identifiant interne (uuid) ou leur repère (`=A1+S01-K1`, `-K1`),
    dans l'ordre donné, sans doublon. Une référence inconnue ou d'un autre projet est refusée."""
    par_id = {ap.id: ap for ap in projet.appareils}
    choisis: list[Appareil] = []
    for ref in references:
        ap = ref if isinstance(ref, Appareil) else None
        if ap is None:
            texte = str(ref).strip()
            try:
                ap = par_id.get(uuid.UUID(texte))
                if ap is None:
                    raise ErreurDepot(msg("refus.navigateurs.resoudre_appareils.2", code=projet.code, texte=texte))
            except ValueError:
                ap = appareil_par_repere(projet, texte)
        if ap.projet_id != projet.id:
            raise ErreurDepot(msg("refus.navigateurs.resoudre_appareils", repere=ap.repere, code=projet.code))
        if ap not in choisis:
            choisis.append(ap)
    return choisis


def sorte_appareil(ap: Appareil) -> str:
    """`cable`, `carte` (d'automate), `bornier`, `fiche` ou `appareil` (tout autre)."""
    from tableau.db import depot_automates as da
    from tableau.db import depot_cables as dc
    from tableau.db import depot_fiches as df
    from tableau.db.depot_implantation import est_bornier

    if dc.est_cable(ap):
        return "cable"
    if da.est_carte(ap):
        return "carte"
    if est_bornier(ap):
        return "bornier"
    return "fiche" if df.est_fiche(ap) else "appareil"


def sorte_article(article) -> str:
    """Sorte d'appareil que fait l'article (voir `sorte_appareil`)."""
    from tableau.db import depot_automates as da
    from tableau.db import depot_cables as dc
    from tableau.db import depot_fiches as df

    if dc.article_est_cable(article):
        return "cable"
    if da.article_est_automate(article):
        return "carte"
    if article.fonctions and all(g.definition.type == "borne" for g in article.fonctions):
        return "bornier"
    return "fiche" if df.article_est_fiche(article) else "appareil"


def verifier_article_appareil(ap: Appareil, article) -> list[str]:
    """Raisons de refuser l'article `article` pour l'appareil (vide : admis) : bornier, fiche d'un câble confectionné,
    article d'une autre sorte que l'appareil."""
    sorte = sorte_appareil(ap)
    if sorte == "bornier":
        return ["bornier : l'article de ses bornes se change dans la fenêtre de bornier (tableau bornier article)"]
    if ap.cable_id is not None:
        return ["fiche d'un câble confectionné : son article suit celui du câble"]
    if sorte_article(article) != sorte:
        return [f"l'article {article.cle} est {NOMS_SORTES[sorte_article(article)]}, l'appareil {NOMS_SORTES[sorte]}"]
    return []


def changer_article_appareil(session: Session, ap: Appareil, article) -> dict[str, Any]:
    """Article d'un appareil qui n'est ni un câble ni une carte d'automate, comme l'onglet « Artikel » d'EPLAN : la
    première ligne d'article de sa fonction principale (celle qui porte des articles, sinon la première) prend le
    nouvel article, quantité gardée ; les autres lignes et les fonctions restent. Rapport : `appareil`, `avant`,
    `apres`."""
    principales = sorted(ap.principales, key=lambda f: f.ordre)
    if not principales:
        raise ErreurDepot(msg("refus.navigateurs.changer_article_appareil", repere=ap.repere))
    f = next((x for x in principales if x.articles), principales[0])
    lignes = sorted(f.articles, key=lambda af: af.ordre)
    avant = lignes[0].article.cle if lignes else None
    if lignes:
        lignes[0].article = article
    else:
        f.articles.append(ArticleFonction(article=article, quantite=1, ordre=0))
    session.flush()
    return {"appareil": ap.repere, "avant": avant, "apres": article.cle}


def modifier_appareils(session: Session, projet: Projet, appareils: Iterable[Any], valeurs: Mapping[str, Any],
                       rapports: list[dict[str, Any]] | None = None) -> list[Appareil]:
    """Écrit les mêmes valeurs sur plusieurs appareils (voir le module). Rend les appareils modifiés ; `rapports` reçoit
    le rapport du changement d'article de chaque appareil : câble (`depot_cables.changer_article_cable` : conducteurs
    repris, créés, retirés, gardés hors modèle ; fiches d'un câble confectionné), carte d'automate
    (`depot_automates.changer_article`) ou autre appareil (`changer_article_appareil`)."""
    from tableau.db import depot_automates as da
    from tableau.db import depot_cables as dc

    choisis = resoudre_appareils(projet, appareils)
    if not choisis:
        raise ErreurDepot(msg("refus.navigateurs.modifier_appareils"))
    inconnus = [k for k in valeurs if k not in CHAMPS]
    if inconnus:
        raise ErreurDepot(msg("refus.navigateurs.modifier_appareils.2", liste=', '.join(inconnus), liste2=', '.join(CHAMPS)))
    if not valeurs:
        raise ErreurDepot(msg("refus.navigateurs.modifier_appareils.3"))

    # --- tout vérifier avant d'écrire --------------------------------------------------------------
    libelle = valeurs.get("libelle")
    if "libelle" in valeurs and libelle is not None and not isinstance(libelle, str):
        raise ErreurDepot(msg("refus.navigateurs.modifier_appareils.4"))
    structure = valeurs.get("structure")
    if structure not in (None, ""):
        lire_structure(str(structure))
    proprietes = valeurs.get("proprietes")
    if proprietes is not None:
        if not isinstance(proprietes, Mapping) or not all(isinstance(k, str) and k.strip() for k in proprietes):
            raise ErreurDepot(msg("refus.navigateurs.modifier_appareils.5"))
        reservees = [k for k in proprietes if k in PROPRIETES_RESERVEES]
        if reservees:
            raise ErreurDepot(msg("refus.navigateurs.modifier_appareils.6", liste=', '.join(reservees)))
        from tableau.db.depot_projets import proprietes_controlees

        for ap in choisis:  # une propriété réservée aux câbles refuse tout si un appareil choisi n'en est pas un
            converties = proprietes_controlees(projet, "appareil", proprietes, dc.est_cable(ap))
        proprietes = converties
    if any(k in valeurs for k in CHAMPS_CABLE):
        pas_cables = [ap.repere for ap in choisis if not dc.est_cable(ap)]
        if pas_cables:
            raise ErreurDepot(msg("refus.navigateurs.modifier_appareils.7", liste=', '.join(k for k in CHAMPS_CABLE if k in valeurs), liste2=', '.join(pas_cables)))
    if valeurs.get("longueur") not in (None, ""):
        dc.verifier_longueur(valeurs["longueur"])
    article = None
    if "article" in valeurs:
        if not valeurs["article"]:
            raise ErreurDepot(msg("refus.navigateurs.modifier_appareils.8"))
        article = _article(session, projet.profil, str(valeurs["article"]))
        for ap in choisis:  # un appareil d'une autre sorte, un conflit (conducteur affecté d'une autre forme) refusent tout
            refus = verifier_article_appareil(ap, article)
            if not refus and sorte_appareil(ap) == "cable":
                refus = dc.verifier_article_cable(ap, article)["conflits"]
            elif not refus and sorte_appareil(ap) == "carte":
                refus = [f"{x['point']} : {x['motif']}" for x in da.changer_article(session, ap, article.cle, False)["conflits"]]
            if refus:
                raise ErreurDepot(msg("refus.cables.article_refuse", repere=ap.repere, cle=article.cle, liste=" ; ".join(refus)))

    # --- écrire --------------------------------------------------------------------------------------
    for ap in choisis:
        if "libelle" in valeurs:
            textes = dict(ap.libelle or {})
            if libelle:
                textes[projet.langue] = libelle
            else:
                textes.pop(projet.langue, None)
            ap.libelle = textes
        if "structure" in valeurs:
            appliquer_structure(session, ap, projet, str(structure or ""))
        if proprietes is not None:
            ap.proprietes = {k: v for k, v in {**ap.proprietes, **proprietes}.items() if v not in (None, "")}
        if "longueur" in valeurs:
            dc.regler_longueur(session, ap, valeurs["longueur"])
        if article is not None:
            sorte = sorte_appareil(ap)
            if sorte == "cable":
                r = dc.changer_article_cable(session, ap, article.cle)
            elif sorte == "carte":
                r = {**da.changer_article(session, ap, article.cle), "appareil": ap.repere}
            else:
                r = changer_article_appareil(session, ap, article)
            if rapports is not None:
                rapports.append(r)
    session.flush()
    return choisis


__all__ = ["CHAMPS", "SORTES", "changer_article_appareil", "modifier_appareils", "resoudre_appareils", "sorte_appareil",
           "sorte_article", "verifier_article_appareil"]
