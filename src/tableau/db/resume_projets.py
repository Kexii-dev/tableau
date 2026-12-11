"""Résumé des projets pour l'écran d'accueil de l'éditeur (docs/ui/refonte-interface.md, § 6) : nombre de pages,
première page de schéma (aperçu en vignette), dernière modification (quand et par qui) et état de la révision.

La dernière modification d'un projet est la plus récente de ses traces (`modifie_le` de `Trace`) : le projet, ses
pages, ses appareils et les objets posés sur ses pages (symboles, liaisons, textes…). Une requête groupée par table,
puis une seule pour l'auteur de chaque projet : la liste reste légère même avec beaucoup de projets."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from tableau.db.base import horodatage
from tableau.db.projets import Appareil, Projet
from tableau.db.schemas import (
    BoiteNoire,
    DefinitionCable,
    DefinitionLiaison,
    DefinitionPotentiel,
    Interruption,
    LigneLiaison,
    ObjetGraphique,
    ObjetImplantation,
    ObjetTopologie,
    Page,
    PlacementImplantation,
    PlacementSymbole,
    PointCoupure,
    SymboleLiaison,
)

OBJETS_DE_PAGE = (PlacementSymbole, BoiteNoire, SymboleLiaison, LigneLiaison, Interruption, DefinitionPotentiel, PointCoupure,
                  DefinitionLiaison, DefinitionCable, ObjetGraphique, ObjetImplantation, PlacementImplantation, ObjetTopologie)
"""Objets posés sur une page dont la modification compte comme une modification du projet."""

TYPES_SANS_APERCU = ("garde", "implantation")
"""Pages qui ne servent pas d'aperçu s'il y a une page de schéma : la page de garde, l'implantation (et les pages de
rapport, générées)."""


def _naif(t: datetime) -> datetime:
    """Comparables entre tables : SQLite rend des dates sans fuseau, PostgreSQL avec (toutes écrites en UTC)."""
    return t.replace(tzinfo=None) if t.tzinfo else t


def derniere_modification_page(session: Session, page: Page) -> tuple[datetime, str]:
    """Date et auteur de la dernière modification de la page (« Bearbeitet am / von » d'EPLAN) : la plus récente de
    la ligne de la page (propriétés, régénération d'un rapport) et des objets posés dessus (`OBJETS_DE_PAGE`). Une
    suppression d'objet ne laisse pas de trace sur la page : elle ne compte pas, comme le résumé des projets."""
    quand, par = page.modifie_le, page.modifie_par
    for modele in OBJETS_DE_PAGE:
        ligne = session.execute(select(modele.modifie_le, modele.modifie_par).where(modele.page_id == page.id)
                                .order_by(modele.modifie_le.desc()).limit(1)).first()
        if ligne is not None and ligne[0] is not None and (quand is None or _naif(ligne[0]) > _naif(quand)):
            quand, par = ligne
    return quand, par


def resumer_projets(session: Session, projets: list[Projet]) -> dict[uuid.UUID, dict[str, Any]]:
    """Par projet : `nb_pages`, `premiere_page` (id de la première page de schéma, sinon la première page hors
    rapport, sinon vide), `modifie_le` (ISO 8601 avec fuseau), `modifie_par`, `revision` (`indice` et `statut` de la
    dernière révision, ou vide)."""
    from tableau.db.depot_schemas import cle_page

    ids = [p.id for p in projets]
    if not ids:
        return {}
    derniere: dict[uuid.UUID, tuple[datetime, Any]] = {}

    def retenir(projet_id: uuid.UUID, quand: datetime | None, requete_auteur) -> None:
        if quand is not None and (projet_id not in derniere or _naif(quand) > _naif(derniere[projet_id][0])):
            derniere[projet_id] = (quand, requete_auteur)

    for p in projets:
        retenir(p.id, p.modifie_le, select(Projet.modifie_par).where(Projet.id == p.id))
    pages: dict[uuid.UUID, list[Page]] = {i: [] for i in ids}
    for pg in session.scalars(select(Page).where(Page.projet_id.in_(ids))):
        pages[pg.projet_id].append(pg)
    for projet_id, quand in session.execute(select(Appareil.projet_id, func.max(Appareil.modifie_le))
                                            .where(Appareil.projet_id.in_(ids)).group_by(Appareil.projet_id)):
        retenir(projet_id, quand, select(Appareil.modifie_par).where(Appareil.projet_id == projet_id, Appareil.modifie_le == quand))
    for projet_id, quand in session.execute(select(Page.projet_id, func.max(Page.modifie_le))
                                            .where(Page.projet_id.in_(ids)).group_by(Page.projet_id)):
        retenir(projet_id, quand, select(Page.modifie_par).where(Page.projet_id == projet_id, Page.modifie_le == quand))
    for modele in OBJETS_DE_PAGE:
        requete = (select(Page.projet_id, func.max(modele.modifie_le)).join(Page, modele.page_id == Page.id)
                   .where(Page.projet_id.in_(ids)).group_by(Page.projet_id))
        for projet_id, quand in session.execute(requete):
            retenir(projet_id, quand, select(modele.modifie_par).join(Page, modele.page_id == Page.id)
                    .where(Page.projet_id == projet_id, modele.modifie_le == quand))
    resultat: dict[uuid.UUID, dict[str, Any]] = {}
    for p in projets:
        liste = sorted(pages[p.id], key=cle_page)
        sans_rapport = [pg for pg in liste if pg.rapport_id is None and pg.type != "rapport"]
        apercu = next((pg for pg in sans_rapport if pg.type not in TYPES_SANS_APERCU), None) or next(iter(sans_rapport), None)
        quand, requete_auteur = derniere[p.id]
        revision = p.revisions[-1] if p.revisions else None
        resultat[p.id] = {
            "nb_pages": len(liste),
            "premiere_page": str(apercu.id) if apercu else None,
            "modifie_le": horodatage(quand),
            "modifie_par": session.scalar(requete_auteur.limit(1)),
            "revision": {"indice": revision.indice or revision.base_indice, "statut": str(revision.statut.value)}
            if revision else None,
        }
    return resultat


def statistiques_projet(session: Session, projet: Projet) -> dict[str, Any]:
    """Statistiques du projet (onglet « Statistik » des propriétés du projet d'EPLAN) : pour **chaque type de page**
    du programme (même ceux qui ne servent pas, comme EPLAN), le nombre de pages, la date de la dernière modification
    (la page ou un objet posé dessus, ISO 8601 avec fuseau ; vide sans page) et le nombre de pages de rapport figées ;
    puis les pages créées (hors rapports générés), les pages de rapport générées, le total, les **espaces de montage**
    (lieux distincts des pages d'implantation : la vue de l'armoire d'un lieu tient lieu d'espace de montage d'EPLAN)
    et le nombre d'appareils. Calculé à la demande, rien n'est stocké."""
    from tableau.db.schemas import TYPES_PAGE, Rapport

    pages = list(session.scalars(select(Page).where(Page.projet_id == projet.id)))
    figees = set(session.scalars(select(Rapport.id).where(Rapport.projet_id == projet.id, Rapport.fige.is_(True))))
    dernier: dict[uuid.UUID, datetime] = {pg.id: pg.modifie_le for pg in pages if pg.modifie_le is not None}
    for modele in OBJETS_DE_PAGE:
        requete = (select(modele.page_id, func.max(modele.modifie_le)).join(Page, modele.page_id == Page.id)
                   .where(Page.projet_id == projet.id).group_by(modele.page_id))
        for page_id, quand in session.execute(requete):
            if quand is not None and (page_id not in dernier or _naif(quand) > _naif(dernier[page_id])):
                dernier[page_id] = quand
    types = []
    for type_ in TYPES_PAGE:
        du_type = [pg for pg in pages if pg.type == type_]
        dates = [dernier[pg.id] for pg in du_type if pg.id in dernier]
        types.append({"type": type_, "pages": len(du_type),
                      "modifie_le": horodatage(max(dates, key=_naif)) if dates else None,
                      "figees": sum(1 for pg in du_type if pg.rapport_id in figees)})
    generees = sum(1 for pg in pages if pg.rapport_id is not None)
    lieux = {pg.lieu_id for pg in pages if pg.type == "implantation"}
    appareils = session.scalar(select(func.count()).select_from(Appareil).where(Appareil.projet_id == projet.id)) or 0
    return {"types": types, "pages_creees": len(pages) - generees, "pages_rapport": generees, "total": len(pages),
            "espaces_montage": len(lieux), "appareils": appareils}
