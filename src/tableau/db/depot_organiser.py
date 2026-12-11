"""Organiser les projets et leurs repères de structure, comme EPLAN (lot B4).

**Projet** (menu « Organiser » de la gestion de projets d'EPLAN) :

- `renommer_projet` : nouveau **code** du projet (« Umbenennen ») ; le titre se change dans les propriétés. Rien ne
  désigne un projet par son code dans la base (identifiant interne), seuls les commandes et les noms de fichiers.
- `supprimer_projet` : suppression **définitive** du projet et de tout ce qu'il contient (« Löschen »), avec le droit
  `projet.supprimer`, après **confirmation** : le code du projet retapé, comme la confirmation d'EPLAN qu'on ne
  passe pas par mégarde. Refusée si un autre utilisateur tient un verrou vivant dans le projet (il y travaille).
  Les objets du projet sont effacés table par table (en SQL, des feuilles vers le projet, d'après les clés
  étrangères du modèle : une table ajoutée plus tard est prise d'office) ; le journal garde **une** entrée, la
  suppression du projet avec son état et le nombre d'objets effacés. Non annulable (comme une création de projet).
- `passer_standard` : passe le projet à la version **active** du standard de son profil (« Stammdaten
  synchronisieren » / mise à jour du projet sur les données de base d'EPLAN). Ce que le projet cite du standard est
  vérifié d'abord (langue du projet, cartouches des pages, formulaires des pages de garde et des rapports, schéma de
  vérification) : un code absent de la nouvelle version bloque (la page ne se dessinerait plus), sauf le schéma de
  vérification (le standard retombe alors sur son schéma par défaut : avertissement). Aperçu sans écriture
  (`simuler`).

**Repères de structure** (gestion des structures d'EPLAN, « Strukturkennzeichenverwaltung ») :

- `supprimer_repere_structure` : seulement un repère **inutilisé** (aucune page, aucun appareil, aucun tracé ou
  routage, aucun rôle limité à ce repère, aucun cadre de structure) ; `supprimer_reperes_inutilises` les retire tous
  (« Nicht verwendete löschen »).
- `deplacer_repere_structure` et `trier_reperes_structure` : l'**ordre** des repères d'un aspect (glisser dans la
  gestion des structures d'EPLAN, ou trier) ; l'arborescence des pages et l'ordre des pages le suivent (`cle_page`).
"""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import Table, delete, func, or_, select
from sqlalchemy.orm import Session

from tableau.constats import Texte, msg
from tableau.db import journal as _journal  # noqa: F401  (branche le journal automatique)
from tableau.db.base import Base
from tableau.db.depot import ErreurDepot
from tableau.db.depot_projets import moteur_projet, projet_par_code, repere_structure
from tableau.db.modeles import StatutVersion, VersionStandard
from tableau.db.projets import ASPECTS, Projet, RepereStructure

CODE_PROJET = re.compile(r"^[\w.-]+$")
"""Code d'un projet : lettres, chiffres, `_`, `.` et `-` (il sert aux commandes et aux noms de fichiers)."""


# --- renommer -------------------------------------------------------------------------------------


def renommer_projet(session: Session, projet: Projet, code: str) -> Projet:
    """Nouveau code du projet, unique dans son profil."""
    code = str(code or "").strip()
    if not CODE_PROJET.match(code):
        raise ErreurDepot(msg("refus.organiser.code_projet", code=code))
    if code != projet.code:
        if projet_par_code(session, projet.profil, code, obligatoire=False) is not None:
            raise ErreurDepot(msg("refus.projets.creer_projet", code=code))
        projet.code = code
        session.flush()
    return projet


# --- supprimer ------------------------------------------------------------------------------------


def _tables_du_projet() -> list[tuple[Table, list]]:
    """Tables dont les lignes appartiennent à un projet (par une chaîne de clés étrangères jusqu'à `projet`), des
    feuilles vers le projet (ordre de suppression), chacune avec ses clés étrangères qui mènent au projet."""
    import tableau.db.messages  # noqa: F401  (toutes les tables déclarées)
    import tableau.db.modeles  # noqa: F401
    import tableau.db.schemas  # noqa: F401

    tables = Base.metadata.sorted_tables
    projet = Base.metadata.tables["projet"]
    atteintes: dict[Table, list] = {}
    change = True
    while change:
        change = False
        for t in tables:
            if t is projet:
                continue
            cles = [fk for fk in t.foreign_keys if fk.column.table is not t
                    and (fk.column.table is projet or fk.column.table in atteintes)]
            if cles and len(cles) != len(atteintes.get(t, ())):
                atteintes[t] = cles
                change = True
    return [(t, atteintes[t]) for t in reversed(tables) if t in atteintes]


def _condition(table: Table, cles_par_table: dict[Table, list], projet_id: uuid.UUID, profondeur: int = 0):
    """Lignes de `table` qui appartiennent au projet : l'une de ses clés vise le projet, ou une ligne du projet."""
    if profondeur > 12:  # garde-fou : le modèle n'a pas de chaîne aussi longue
        raise ErreurDepot(msg("refus.organiser.supprimer_profondeur", table=table.name))
    termes = []
    for fk in cles_par_table[table]:
        parent = fk.column.table
        if parent.name == "projet":
            termes.append(fk.parent == projet_id)
        else:
            termes.append(fk.parent.in_(select(fk.column).where(
                _condition(parent, cles_par_table, projet_id, profondeur + 1))))
    return or_(*termes)


@dataclass
class BilanSuppression:
    """Ce qu'efface (ou effacerait) la suppression d'un projet : objets par table, pages, appareils, révisions."""

    code: str
    titre: str
    objets: dict[str, int] = field(default_factory=dict)

    @property
    def total(self) -> int:
        return sum(self.objets.values()) + 1

    def en_dict(self) -> dict[str, Any]:
        return {"code": self.code, "titre": self.titre, "pages": self.objets.get("page", 0),
                "appareils": self.objets.get("appareil", 0), "revisions": self.objets.get("revision", 0),
                "objets": self.total}


def bilan_suppression(session: Session, projet: Projet) -> BilanSuppression:
    """Aperçu de la suppression : ce que le projet contient (rien n'est écrit)."""
    tables = _tables_du_projet()
    cles = dict(tables)
    bilan = BilanSuppression(projet.code, projet.titre)
    with session.no_autoflush:
        for t, _ in tables:
            n = session.scalar(select(func.count()).select_from(t).where(_condition(t, cles, projet.id))) or 0
            if n:
                bilan.objets[t.name] = n
    return bilan


def supprimer_projet(session: Session, projet: Projet, confirmation: str | None) -> BilanSuppression:
    """Supprime le projet et tout ce qu'il contient (voir le module). `confirmation` : le code du projet retapé."""
    from tableau.db.acces import verifier_droit
    from tableau.db.annulation import HORS
    from tableau.db.verrous import ErreurVerrou, expire, nom_cible, verrous_du_projet

    if (confirmation or "").strip() != projet.code:
        raise ErreurDepot(msg("refus.organiser.confirmation", code=projet.code))
    verifier_droit(session, "projet.supprimer", projet.code, projet)
    acteur = session.info.get("acteur") or ""
    for v in verrous_du_projet(session, projet):
        if v.detenteur != acteur and not expire(v):
            quoi = nom_cible(session, v.portee, v.cible_id)
            raise ErreurVerrou(msg("refus.organiser.verrou", code=projet.code, qui=v.detenteur, quoi=quoi),
                               v.detenteur, quoi, v.pris_le, v.portee, v.cible_id)
    session.flush()
    bilan = bilan_suppression(session, projet)
    session.info[HORS] = True  # une suppression de projet ne s'annule pas
    tables = _tables_du_projet()
    cles = dict(tables)
    for t, _ in tables:
        session.execute(delete(t).where(_condition(t, cles, projet.id)))
    session.expire_all()  # les objets chargés des lignes effacées ne doivent pas être réécrits ni re-supprimés
    raison = session.info.get("raison")
    session.info["raison"] = raison or str(msg("organiser.journal_suppression", n=bilan.total - 1))
    session.delete(projet)
    try:
        session.flush()
    finally:
        session.info["raison"] = raison  # la raison ne vaut que pour l'entrée de la suppression
    return bilan


# --- passer à la version active du standard -------------------------------------------------------


@dataclass
class PassageStandard:
    """Passage d'un projet à une autre version du standard : de, vers, problèmes trouvés, appliqué ou non."""

    code: str
    de: str
    vers: str
    bloquants: list[Texte] = field(default_factory=list)
    avertissements: list[Texte] = field(default_factory=list)
    applique: bool = False

    def en_dict(self) -> dict[str, Any]:
        return {"code": self.code, "de": self.de, "vers": self.vers, "applique": self.applique,
                "a_jour": self.de == self.vers,
                "bloquants": [t.texte() for t in self.bloquants], "avertissements": [t.texte() for t in self.avertissements]}


def _version_visee(session: Session, projet: Projet, numero: str | None) -> VersionStandard:
    if numero is None:
        v = projet.profil.version_active
        if v is None:
            raise ErreurDepot(msg("refus.depot.version_active", code_profil=projet.profil.code))
        return v
    v = session.scalar(select(VersionStandard).where(VersionStandard.profil_id == projet.profil_id,
                                                     VersionStandard.numero == numero))
    if v is None or v.statut is not StatutVersion.PUBLIE:
        raise ErreurDepot(msg("refus.organiser.version", numero=numero, profil=projet.profil.code))
    return v


def verifier_passage(session: Session, projet: Projet, version: VersionStandard) -> PassageStandard:
    """Ce que le projet cite du standard, cherché dans la version visée."""
    from tableau.db.depot import moteur_de
    from tableau.db.schemas import Page, Rapport

    rapport = PassageStandard(projet.code, projet.version_standard.numero, version.numero)
    nouveau = moteur_de(version).standard
    langues = version.contenu["organisation"]["langues"]
    if projet.langue not in langues:
        rapport.bloquants.append(msg("organiser.passage.langue", langue=projet.langue, langues=", ".join(langues)))
    cartouches = {c.code for c in nouveau.cartouches}
    formulaires = {f.code for f in nouveau.formulaires}
    pages = list(session.scalars(select(Page).where(Page.projet_id == projet.id)))
    for code in sorted({p.cartouche for p in pages if p.cartouche} - cartouches):
        n = sum(p.cartouche == code for p in pages)
        rapport.bloquants.append(msg("organiser.passage.cartouche", code=code, n=n))
    for code in sorted({p.formulaire for p in pages if p.formulaire} - formulaires):
        rapport.bloquants.append(msg("organiser.passage.formulaire_garde", code=code))
    for code in sorted({r.formulaire for r in session.scalars(select(Rapport).where(Rapport.projet_id == projet.id))}
                       - formulaires):
        rapport.bloquants.append(msg("organiser.passage.formulaire_rapport", code=code))
    if projet.schema_controle and projet.schema_controle not in {s.code for s in nouveau.controles}:
        rapport.avertissements.append(msg("organiser.passage.schema_controle", code=projet.schema_controle))
    return rapport


def passer_standard(session: Session, projet: Projet, numero: str | None = None, simuler: bool = False) -> PassageStandard:
    """Passe le projet à la version active du standard (ou à la version publiée `numero`). Voir le module."""
    version = _version_visee(session, projet, numero)
    rapport = verifier_passage(session, projet, version)
    if version.id == projet.version_standard_id or simuler:
        return rapport
    if rapport.bloquants:
        raise ErreurDepot(msg("refus.organiser.passage", vers=version.numero, n=len(rapport.bloquants),
                              premier=rapport.bloquants[0]))
    projet.version_standard = version
    session.flush()
    moteur_projet(projet)  # la nouvelle version se lit (erreur tout de suite plutôt qu'au premier dessin)
    rapport.applique = True
    return rapport


# --- repères de structure : supprimer, ordonner ---------------------------------------------------


def usages_repere(session: Session, r: RepereStructure) -> dict[str, int]:
    """Ce qui cite le repère : objets qui le désignent (pages, appareils, routage…), rôles limités à lui, cadres de
    structure qui le portent, fournitures qui lui sont rattachées. Vide : le repère est inutilisé."""
    from tableau.db.modeles import AffectationRole
    from tableau.db.schemas import Fourniture, ObjetGraphique, Page

    usages: dict[str, int] = {}
    table_repere = Base.metadata.tables["repere_structure"]
    with session.no_autoflush:
        for t in Base.metadata.sorted_tables:
            cols = [fk.parent for fk in t.foreign_keys if fk.column.table is table_repere]
            if not cols:
                continue
            n = session.scalar(select(func.count()).select_from(t).where(or_(*(c == r.id for c in cols)))) or 0
            if n:
                usages[t.name] = n
        roles = [a for a in session.scalars(select(AffectationRole).where(AffectationRole.projet_id == r.projet_id,
                                                                            AffectationRole.structure.is_not(None)))
                 if _cite(a.structure, r)]
        if roles:
            usages["role"] = len(roles)
        cadres = sum(_cite(o.contenu, r) for o in session.scalars(
            select(ObjetGraphique).join(Page).where(Page.projet_id == r.projet_id, ObjetGraphique.type == "structure")))
        if cadres:
            usages["cadre_structure"] = cadres
        fournitures = sum(_cite(s, r) for s in session.scalars(
            select(Fourniture.structure).where(Fourniture.projet_id == r.projet_id, Fourniture.structure != "")))
        if fournitures:
            usages["fourniture"] = fournitures
    return usages


def reperes_utilises(session: Session, projet: Projet) -> set[uuid.UUID]:
    """Repères de structure du projet que quelque chose cite (`usages_repere` non vide), en quelques requêtes : pour
    la gestion des structures de l'éditeur, qui grise « Supprimer » sur un repère utilisé."""
    return {i for i, n in compter_usages_reperes(session, projet).items() if n}


def compter_usages_reperes(session: Session, projet: Projet) -> dict[uuid.UUID, int]:
    """Nombre d'usages de chaque repère de structure du projet (« Verwendung prüfen » de la gestion des structures
    d'EPLAN, colonne « Verwendung ») : objets qui le désignent (pages, appareils, routage…), rôles limités à lui,
    cadres de structure qui le portent, fournitures qui lui sont rattachées ; 0 : inutilisé. Calculé à la demande en
    quelques requêtes groupées, rien n'est stocké (comme EPLAN, qui ne garde pas ces valeurs)."""
    from tableau.db.modeles import AffectationRole
    from tableau.db.schemas import Fourniture, ObjetGraphique, Page

    reperes = {r.id: r for r in projet.structures}
    usages = dict.fromkeys(reperes, 0)
    if not reperes:
        return usages
    table_repere = Base.metadata.tables["repere_structure"]
    with session.no_autoflush:
        for t in Base.metadata.sorted_tables:
            for fk in t.foreign_keys:
                if fk.column.table is table_repere:
                    for i, n in session.execute(select(fk.parent, func.count()).where(fk.parent.in_(list(reperes)))
                                                .group_by(fk.parent)):
                        usages[i] += n
        textes = [a.structure for a in session.scalars(select(AffectationRole).where(
            AffectationRole.projet_id == projet.id, AffectationRole.structure.is_not(None)))]
        textes += [o.contenu for o in session.scalars(select(ObjetGraphique).join(Page).where(
            Page.projet_id == projet.id, ObjetGraphique.type == "structure"))]
        textes += list(session.scalars(select(Fourniture.structure).where(Fourniture.projet_id == projet.id,
                                                                           Fourniture.structure != "")))
    for texte in textes:
        for i, r in reperes.items():
            if _cite(texte, r):
                usages[i] += 1
    return usages


def sous_reperes_utilises(projet: Projet, usages: dict[uuid.UUID, int]) -> set[uuid.UUID]:
    """Repères inutilisés dont un sous-repère (`A1.B2` sous `A1`, même aspect) est utilisé : marqués « * » dans la
    gestion des structures, comme EPLAN (« nicht verwendet, mit untergeordneten Kennzeichen »)."""
    utilises = [r for r in projet.structures if usages.get(r.id)]
    return {r.id for r in projet.structures if not usages.get(r.id)
            and any(u.aspect == r.aspect and u.code.startswith(r.code + ".") for u in utilises)}


def _cite(structure: str | None, r: RepereStructure) -> bool:
    from tableau.db.depot_projets import lire_structure

    try:
        return lire_structure(structure).get(r.aspect) == r.code
    except ErreurDepot:
        return False


def supprimer_repere_structure(session: Session, projet: Projet, aspect: str, code: str) -> None:
    """Supprime un repère de structure inutilisé (`usages_repere` vide) ; les suivants de son aspect remontent."""
    r = repere_structure(session, projet, aspect, code, creer=False)
    usages = usages_repere(session, r)
    if usages:
        detail = ", ".join(f"{USAGES_NOMMES[k]() if k in USAGES_NOMMES else k} {n}" for k, n in sorted(usages.items()))
        raise ErreurDepot(msg("refus.organiser.repere_utilise", repere=r.texte, detail=detail))
    projet.structures.remove(r)
    session.delete(r)
    _renumeroter(projet, aspect, exclus=r)
    session.flush()


USAGES_NOMMES = {
    "page": lambda: msg("organiser.usage.page"), "appareil": lambda: msg("organiser.usage.appareil"),
    "routage_lieu": lambda: msg("organiser.usage.routage_lieu"), "trace_routage": lambda: msg("organiser.usage.trace_routage"),
    "role": lambda: msg("organiser.usage.role"), "cadre_structure": lambda: msg("organiser.usage.cadre_structure"),
    "fourniture": lambda: msg("organiser.usage.fourniture"),
}
"""Ce qui utilise un repère, nommé dans le refus de sa suppression."""


def supprimer_reperes_inutilises(session: Session, projet: Projet, simuler: bool = False) -> list[str]:
    """Retire tous les repères de structure inutilisés du projet ; rend leurs textes (`=A9`, `+S99`)."""
    inutilises = [r for r in list(projet.structures) if not usages_repere(session, r)]
    if not simuler:
        for r in inutilises:
            projet.structures.remove(r)
            session.delete(r)
        for a in {r.aspect for r in inutilises}:
            _renumeroter(projet, a)
        session.flush()
    return [r.texte for r in sorted(inutilises, key=lambda r: (ASPECTS.index(r.aspect), r.ordre, r.code))]


def _freres(projet: Projet, aspect: str, exclus: RepereStructure | None = None) -> list[RepereStructure]:
    return sorted((r for r in projet.structures if r.aspect == aspect and r is not exclus), key=lambda r: (r.ordre, r.code))


def _renumeroter(projet: Projet, aspect: str, ordre: list[RepereStructure] | None = None,
                 exclus: RepereStructure | None = None) -> None:
    for i, r in enumerate(ordre if ordre is not None else _freres(projet, aspect, exclus)):
        if r.ordre != i:
            r.ordre = i


def deplacer_repere_structure(session: Session, projet: Projet, aspect: str, code: str, position: int) -> int:
    """Place le repère au rang `position` (0 : premier) parmi les repères de son aspect ; rend son rang final."""
    r = repere_structure(session, projet, aspect, code, creer=False)
    freres = _freres(projet, aspect, exclus=r)
    position = max(0, min(int(position), len(freres)))
    freres.insert(position, r)
    _renumeroter(projet, aspect, freres)
    session.flush()
    return position


def _cle_naturelle(code: str) -> list:
    """`A2` avant `A10` : les nombres comparés comme des nombres."""
    return [(0, int(m), "") if m.isdigit() else (1, 0, m.lower()) for m in re.findall(r"\d+|\D+", code)]


def trier_reperes_structure(session: Session, projet: Projet, aspect: str | None = None) -> None:
    """Trie les repères d'un aspect (ou de tous) par code, dans l'ordre naturel (`A2` avant `A10`)."""
    if aspect is not None and aspect not in ASPECTS:
        raise ErreurDepot(msg("refus.projets.repere_structure", aspect=aspect, liste=" ".join(ASPECTS)))
    for a in [aspect] if aspect else ASPECTS:
        _renumeroter(projet, a, sorted(_freres(projet, a), key=lambda r: _cle_naturelle(r.code)))
    session.flush()


__all__ = ["BilanSuppression", "CODE_PROJET", "PassageStandard", "bilan_suppression", "deplacer_repere_structure",
           "passer_standard", "renommer_projet", "supprimer_projet", "supprimer_repere_structure",
           "supprimer_reperes_inutilises", "reperes_utilises", "compter_usages_reperes", "sous_reperes_utilises", "trier_reperes_structure", "usages_repere", "verifier_passage"]
