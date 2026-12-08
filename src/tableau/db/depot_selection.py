"""Sélection d'appareils (« Geräteauswahl » d'EPLAN) : proposer les articles qui conviennent à un appareil d'après les
fonctions qu'il a déjà (posées ou non), comme EPLAN.

EPLAN cherche d'abord les articles qui ont **les mêmes fonctions** que l'appareil ; s'il n'en trouve pas, il cherche
par fonctions générales et propose tout article dont le modèle de fonctions a une fonction **du même groupe**. Dans
tableau :

- les besoins de l'appareil sont les définitions de fonction de ses fonctions (une bobine et deux contacts F :
  `{bobine: 1, contact_no: 2}`) ;
- `exacte` : le modèle de fonctions de l'article a exactement ces définitions, en même nombre ;
- `couvre` : il les a toutes, et d'autres en plus (fonctions libres de l'article, à poser plus tard) ;
- `groupe` : à défaut, mêmes **types** de fonction (le groupe de la définition : un contact NO d'une autre
  définition de contact NO convient) ;
- les articles masqués par la gestion des articles ne sont pas proposés.

Les articles sont rangés par correspondance (exacte, couvre, groupe), puis par nombre de fonctions en trop, puis par
clé. L'article choisi s'affecte comme d'ordinaire (« Changer d'article », édition en masse) : les fonctions déjà là
reprennent celles du modèle par définition, comme l'affectation d'article de l'éditeur.
"""

from __future__ import annotations

from collections import Counter
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from tableau.db.bibliotheque import Article, GabaritFonction
from tableau.db.projets import Appareil

CORRESPONDANCES = ("exacte", "couvre", "groupe")
LIMITE = 200
"""Articles proposés au plus."""


def _couvre(offre: Counter, besoin: Counter) -> bool:
    return all(offre[k] >= n for k, n in besoin.items())


def selection_appareils(session: Session, appareil: Appareil, langue: str | None = None) -> dict[str, Any]:
    """Articles proposés pour `appareil` : `{"besoins": {definition: n}, "actuel": clé ou None, "articles": [{"article",
    "designation", "categorie", "correspondance", "en_trop"}]}` (voir le module). Un appareil sans fonction n'a pas de
    besoin : liste vide (EPLAN : rien à comparer)."""
    besoins = Counter(f.definition.code for f in appareil.fonctions if f.definition is not None)
    groupes = Counter(f.definition.type for f in appareil.fonctions if f.definition is not None)
    actuel = next((af.article.cle for f in appareil.principales for af in f.articles), None)
    sortie: dict[str, Any] = {"besoins": dict(besoins), "actuel": actuel, "articles": []}
    if not besoins:
        return sortie
    profil = appareil.projet.profil
    articles = session.scalars(
        select(Article).where(Article.profil_id == profil.id, Article.masque.is_(False))
        .options(selectinload(Article.fonctions).selectinload(GabaritFonction.definition), selectinload(Article.fabricant)))
    trouves = []
    for a in articles:
        offre = Counter(g.definition.code for g in a.fonctions if g.definition is not None)
        if not offre:
            continue
        if offre == besoins:
            rang = 0
        elif _couvre(offre, besoins):
            rang = 1
        elif _couvre(Counter(g.definition.type for g in a.fonctions if g.definition is not None), groupes):
            rang = 2
        else:
            continue
        trouves.append((rang, sum(offre.values()) - sum(besoins.values()), a.cle, a))
    trouves.sort(key=lambda x: x[:3])
    for rang, en_trop, cle, a in trouves[:LIMITE]:
        d = a.designation or {}
        sortie["articles"].append({"article": cle, "designation": (d.get(langue or "") or next(iter(d.values()), "")) if d else "",
                                   "categorie": a.categorie, "correspondance": CORRESPONDANCES[rang], "en_trop": max(en_trop, 0)})
    return sortie


__all__ = ["CORRESPONDANCES", "selection_appareils"]
