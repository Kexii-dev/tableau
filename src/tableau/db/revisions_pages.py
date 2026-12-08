"""Révisions de page, vérification et validation, comme EPLAN.

EPLAN tient deux révisions : celle du **projet** et celle de **chaque page** (propriétés de page
« révision », journal de révision de la page). L'indice d'une page n'avance que si la page a changé :
au figeage d'une révision du projet (`tableau.db.depot_projets.figer_revision`), chaque page modifiée
depuis la révision figée précédente — la même mesure que les nuages de révision
(`tableau.db.nuages.pages_modifiees`) — reçoit **son** indice suivant, calculé par la règle d'indice du
standard sur ses propres indices ; une page inchangée garde le sien. À la première révision figée,
toutes les pages reçoivent leur premier indice.

Chaque révision de page (`RevisionPage`) porte, comme la révision du projet, **vérifié par / le** et
**validé par / le** (« Geprüft von / am », « Freigegeben von / am » des propriétés de page et du
journal de révision d'EPLAN) : saisis après le figeage par un utilisateur qui a le droit
`revision.verifier` ou `revision.valider`, la validation après la vérification. Ce ne sont pas les
visas du circuit du standard (`revision.visas`), qui restent à part.

**Vérifié / validé de la page** (propriétés de page « Geprüft von » 11080 et « Freigegeben von » d'EPLAN) :
saisissables **à tout moment** dans les propriétés de la page, sans révision figée
(`regler_verification_page`, sous les mêmes droits), changés ou effacés librement ; au figeage, la révision
de chaque page modifiée les reprend. Le cartouche les montre (`page.verifie`, `page.valide`, `page.verifie_par`…).

Le cartouche montre l'indice de la page (`page.revision.indice`), la source `projet` des rapports
liste les révisions de page (collection `revisions_pages`).

Sources : [eplan.help, PAGE_REVISION_APPROVEDBY](https://eplan.help/en-US/infoportal/content/api/2.9/Eplan.EplApi.DataModelu~Eplan.EplApi.DataModel.PagePropertyList~PAGE_REVISION_APPROVEDBY.html)
(« vérifié par » de la page, saisi dans les propriétés de la page) ;
[eplan.help, PAGE_REVISION_LOG_APPROVEDBY](https://eplan.help/en-us/infoportal/content/api/2.9/Eplan.EplApi.DataModelu~Eplan.EplApi.DataModel.PagePropertyList~PAGE_REVISION_LOG_APPROVEDBY.html)
(journal de révision de la page, une entrée par révision).
"""

from __future__ import annotations

import uuid
from collections.abc import Iterable
from datetime import date
from typing import Any

from sqlalchemy.orm import Session

from tableau.constats import msg
from tableau.db.depot import ErreurDepot
from tableau.db.projets import Projet, Revision, RevisionPage, StatutRevision
from tableau.standard.revision import ErreurIndice, Evenement


def historique(projet: Projet, liste_pages: Iterable) -> dict[uuid.UUID, list[RevisionPage]]:
    """Révisions de page figées de chaque page, dans l'ordre des révisions du projet.

    Une entrée suit sa page par `page_id` ; une entrée dont la page n'existe plus (page de rapport
    régénérée) revient à la page de même nom."""
    from tableau.db.depot_schemas import nom_page

    liste_pages = list(liste_pages)
    ids = {p.id for p in liste_pages}
    par_nom = {nom_page(p): p.id for p in liste_pages}
    resultat: dict[uuid.UUID, list[RevisionPage]] = {p.id: [] for p in liste_pages}
    for r in sorted(projet.revisions, key=lambda r: r.numero):
        if r.statut is not StatutRevision.FIGEE:
            continue
        for e in r.pages:
            pid = e.page_id if e.page_id in ids else par_nom.get(e.nom)
            if pid is not None:
                resultat[pid].append(e)
    return resultat


def historique_page(session: Session, page) -> list[RevisionPage]:
    from tableau.db.depot_schemas import pages

    return historique(page.projet, pages(session, page.projet)).get(page.id, [])


def indice_page(entrees: list[RevisionPage]) -> str | None:
    """Indice publié de la page : celui de sa dernière révision de page qui en a un."""
    return next((e.indice for e in reversed(entrees) if e.indice), None)


def indice_suivant_page(moteur, entrees: list[RevisionPage], evenement: Evenement | str) -> str | None:
    """Indice suivant de la page, par la règle d'indice du standard appliquée à ses propres indices.

    Une refonte sur une page jamais validée (page ajoutée depuis) lui donne son premier indice validé."""
    existants = [e.indice for e in entrees if e.indice]
    try:
        return moteur.indices.suivant(existants, evenement)
    except ErreurIndice:
        return moteur.indices.suivant(existants, Evenement.VALIDATION)


def indice_page_en_cours(projet: Projet, entrees: list[RevisionPage]) -> str:
    """Marque de modification d'une page changée : l'indice qu'elle recevra au figeage de la révision
    ouverte (`(1.1)` pour un brouillon sans indice publié), `*` hors révision ouverte."""
    from tableau.db.depot_projets import moteur_projet

    derniere = projet.revisions[-1] if projet.revisions else None
    if derniere is None or derniere.statut is not StatutRevision.BROUILLON:
        return "*"
    suivant = indice_suivant_page(moteur_projet(projet), entrees, derniere.evenement)
    if suivant:
        return suivant
    base = indice_page(entrees)
    return f"({base})" if base else "*"


def figer_pages(session: Session, revision: Revision, avant: dict[str, Any] | None, apres: dict[str, Any],
                saisies: dict[str, dict[str, Any]] | None = None, motif: str | None = None) -> list[RevisionPage]:
    """Écrit les révisions de page de `revision` (au figeage) : une par page modifiée depuis l'instantané
    `avant` (toutes s'il n'y en a pas), avec son indice suivant.

    `saisies` (id ou nom complet de page → `{"description", "motif"}`) donne la description et le motif de la
    modification de chaque page, comme la fenêtre « Beschreibung der Seitenänderung » d'EPLAN au « Seiten
    abschliessen » ; `motif` est celui des pages qui n'en reçoivent pas. Une page sans description garde celle de la
    révision du projet."""
    from tableau.db.depot_projets import moteur_projet
    from tableau.db.depot_schemas import nom_page, pages
    from tableau.db.nuages import pages_modifiees

    projet = revision.projet
    moteur = moteur_projet(projet)
    liste = pages(session, projet)
    modifiees = pages_modifiees(liste, avant, apres)
    hist = historique(projet, liste)
    saisies = saisies or {}
    ecrites = []
    for p in liste:
        if p.id not in modifiees:
            continue
        saisie = saisies.get(str(p.id)) or saisies.get(nom_page(p)) or {}
        entrees = hist.get(p.id, [])
        indice = indice_suivant_page(moteur, entrees, revision.evenement)
        e = RevisionPage(page_id=p.id, nom=nom_page(p), indice=indice,
                         base_indice=indice_page(entrees) if indice is None else None,
                         champs=list(modifiees[p.id]["champs"]),
                         # vérifié / validé saisis dans les propriétés de la page : repris par sa révision
                         verifie_par=p.verifie_par, verifie_le=p.verifie_le if p.verifie_par else None,
                         valide_par=p.valide_par, valide_le=p.valide_le if p.valide_par else None,
                         description=_texte(saisie.get("description")), motif=_texte(saisie.get("motif", motif)))
        revision.pages.append(e)  # collection chargée d'abord : pas de double au rechargement
        ecrites.append(e)
    session.flush()
    return ecrites


# --- description et motif de la modification d'une page ---------------------------------------------

LONGUEUR_TEXTE = 2000
"""Caractères au plus d'une description ou d'un motif de modification de page."""


def _texte(valeur) -> str | None:
    texte = str(valeur or "").strip() or None
    if texte is not None and len(texte) > LONGUEUR_TEXTE:
        raise ErreurDepot(msg("refus.revisions_pages.texte", n=LONGUEUR_TEXTE))
    return texte


def modifier_donnees_page(session: Session, revision: Revision, page, description=None, motif=None) -> RevisionPage:
    """Description et motif de la modification d'une page dans une révision figée, modifiables après coup comme dans
    la fenêtre « Revisionsdaten nachbearbeiten » d'EPLAN (lignes de page : indice figé, description et motif libres).

    `None` : inchangé (`INCHANGE` accepté aussi) ; texte vide : effacé (la description revient à celle de la
    révision). Droit `revision.figer`. Pas d'annulation : une révision ne passe pas par la pile (comme vérifié /
    validé)."""
    from tableau.db.acces import verifier_droit

    e = entree_de_page(session, revision, page)
    verifier_droit(session, "revision.figer", f"page {e.nom} (révision {revision.indice or revision.numero})", page)
    if revision.statut is not StatutRevision.FIGEE:
        raise ErreurDepot(msg("refus.revisions_pages.signer.2", quoi=f"page {e.nom}"))
    if description is not None and description is not INCHANGE:
        e.description = _texte(description)
    if motif is not None and motif is not INCHANGE:
        e.motif = _texte(motif)
    session.flush()
    return e


# --- vérifié et validé ------------------------------------------------------------------------------

ETAPES = {"verifie": ("revision.verifier", "vérifiée"), "valide": ("revision.valider", "validée")}
"""Étape → (droit, participe)."""


def entree_de_page(session: Session, revision: Revision, page) -> RevisionPage:
    """Révision de la page `page` dans `revision` ; refus si la page n'a pas changé à cette révision."""
    from tableau.db.depot_schemas import nom_page

    nom = nom_page(page)
    e = next((x for x in revision.pages if x.page_id == page.id), None) or next((x for x in revision.pages if x.nom == nom), None)
    if e is None:
        raise ErreurDepot(msg("refus.revisions_pages.entree_de_page", nom=nom, valeur=revision.indice or revision.numero))
    return e


def signer(session: Session, revision: Revision, etape: str, page=None, par: str | None = None,
           le: date | None = None) -> Revision | RevisionPage:
    """Pose « vérifié » (`etape="verifie"`) ou « validé » (`"valide"`) sur une révision figée, ou sur la
    révision d'une de ses pages (`page`).

    Sous le droit `revision.verifier` ou `revision.valider` ; la validation suit la vérification. Sans
    initiales données, celles de l'utilisateur de la session si elles sont connues, sinon l'acteur."""
    from tableau.db.acces import acces, verifier_droit
    from tableau.db.base import maintenant

    if etape not in ETAPES:
        raise ErreurDepot(msg("refus.revisions_pages.signer", etape=etape))
    droit, participe = ETAPES[etape]
    cible = revision if page is None else entree_de_page(session, revision, page)
    quoi = (f"révision {revision.indice or revision.numero}" if page is None
            else f"page {cible.nom} ({cible.affichage}, révision {revision.indice or revision.numero})")
    verifier_droit(session, droit, quoi, revision if page is None else page)
    if revision.statut is not StatutRevision.FIGEE:
        raise ErreurDepot(msg("refus.revisions_pages.signer.2", quoi=quoi))
    deja = getattr(cible, f"{etape}_par")
    if deja:
        raise ErreurDepot(msg("refus.revisions_pages.signer.3", quoi=quoi, participe=participe, deja=deja))
    if etape == "valide" and not cible.verifie_par:
        raise ErreurDepot(msg("refus.revisions_pages.signer.4", quoi=quoi))
    setattr(cible, f"{etape}_par", par or acces(session).initiales or session.info["acteur"])
    setattr(cible, f"{etape}_le", le or maintenant().date())
    session.flush()
    return cible


def verifier_revision(session: Session, revision: Revision, page=None, par: str | None = None,
                      le: date | None = None) -> Revision | RevisionPage:
    return signer(session, revision, "verifie", page, par, le)


def valider_revision(session: Session, revision: Revision, page=None, par: str | None = None,
                     le: date | None = None) -> Revision | RevisionPage:
    return signer(session, revision, "valide", page, par, le)


INCHANGE = object()
"""Valeur absente : le champ ne change pas."""


def _date(valeur) -> date | None:
    if valeur in (None, ""):
        return None
    if isinstance(valeur, date):
        return valeur
    try:
        return date.fromisoformat(str(valeur).strip())
    except ValueError:
        raise ErreurDepot(msg("refus.revisions_pages.date", valeur=valeur)) from None


def regler_verification_page(session: Session, page, verifie_par=INCHANGE, verifie_le=INCHANGE, valide_par=INCHANGE,
                             valide_le=INCHANGE) -> dict[str, Any]:
    """Vérifié par / le et validé par / le **de la page**, comme les propriétés de page d'EPLAN (« Geprüft von »,
    « Freigegeben von ») : saisis à tout moment, sans révision figée ni ordre imposé, changés ou effacés (vide).

    Sous le droit `revision.verifier` (vérifié) ou `revision.valider` (validé) et le verrou de la page. Un nom sans
    date prend la date du jour ; un nom effacé efface sa date. Au figeage d'une révision, la révision de chaque
    page modifiée les reprend (`figer_pages`). Rend `verification_page`."""
    from tableau.db.acces import verifier_droit
    from tableau.db.base import maintenant
    from tableau.db.depot_schemas import nom_page
    from tableau.db.verrous import verifier_libre

    verifier_libre(session, page)
    for etape, par, le in (("verifie", verifie_par, verifie_le), ("valide", valide_par, valide_le)):
        if par is INCHANGE and le is INCHANGE:
            continue
        verifier_droit(session, ETAPES[etape][0], f"page {nom_page(page)}", page)
        if par is not INCHANGE:
            nom = str(par or "").strip() or None
            if nom is not None and len(nom) > 120:
                raise ErreurDepot(msg("refus.revisions_pages.regler_verification_page"))
            setattr(page, f"{etape}_par", nom)
        if le is not INCHANGE:
            setattr(page, f"{etape}_le", _date(le))
        if getattr(page, f"{etape}_par") is None:
            setattr(page, f"{etape}_le", None)
        elif getattr(page, f"{etape}_le") is None:
            setattr(page, f"{etape}_le", maintenant().date())
    session.flush()
    return verification_page(page)


def verification_page(page) -> dict[str, Any]:
    """Vérifié / validé de la page (propriétés de page), pour l'API, la ligne de commande et l'éditeur."""
    return {"verifie_par": page.verifie_par, "verifie_le": page.verifie_le.isoformat() if page.verifie_le else None,
            "valide_par": page.valide_par, "valide_le": page.valide_le.isoformat() if page.valide_le else None}


def texte_signature(par: str | None, le: date | None) -> str:
    """`DR 2026-11-16`, vide si rien n'est posé."""
    return f"{par} {le.isoformat()}" if par and le else (par or "")


def en_dict(e: RevisionPage) -> dict[str, Any]:
    """Révision de page pour l'API, la ligne de commande et les rapports."""
    r = e.revision
    return {"id": str(e.id), "page": e.nom, "page_id": str(e.page_id) if e.page_id else None, "indice": e.indice,
            "base_indice": e.base_indice, "affichage": e.affichage, "champs": list(e.champs or []),
            "revision": r.indice or "", "revision_numero": r.numero, "revision_id": str(r.id), "date": r.date_revision,
            "description": e.description_affichee, "description_page": e.description, "description_revision": r.description,
            "motif": e.motif,
            "verifie_par": e.verifie_par, "verifie_le": e.verifie_le, "valide_par": e.valide_par, "valide_le": e.valide_le}


__all__ = [
    "ETAPES", "en_dict", "entree_de_page", "figer_pages", "historique", "historique_page", "indice_page",
    "INCHANGE", "indice_page_en_cours", "modifier_donnees_page", "indice_suivant_page", "regler_verification_page", "signer", "texte_signature",
    "valider_revision", "verification_page", "verifier_revision",
]
