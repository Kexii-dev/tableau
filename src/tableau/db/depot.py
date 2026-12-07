"""Opérations du lot 1 : charger un profil, publier une version."""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from tableau.constats import Constat, Gravite, a_des_erreurs, msg
from tableau.db import journal as _journal  # noqa: F401  (branche le journal automatique)
from tableau.db.base import maintenant
from tableau.db.modeles import (
    Equipe,
    Organisation,
    Profil,
    StatutVersion,
    VersionStandard,
)
from tableau.profil import ProfilLu
from tableau.standard.moteur import MoteurStandard, verifier_profil
from tableau.standard.schema import Profil as SchemaProfil


class ErreurDepot(RuntimeError):
    def __init__(self, message: str, constats: list[Constat] | None = None) -> None:
        super().__init__(message)
        self.constats = constats or []


@dataclass
class ResultatChargement:
    version: VersionStandard
    action: str
    """`creee`, `mise_a_jour` ou `inchangee`."""
    constats: list[Constat] = field(default_factory=list)


# --- profils et versions ----------------------------------------------------


def charger_profil(session: Session, lu: ProfilLu, publier: bool = False) -> ResultatChargement:
    """Charge un profil lu sur disque. Idempotent : même empreinte, aucune écriture.

    Une version publiée ne change plus : un contenu différent exige un nouveau numéro.
    """
    p = lu.profil
    constats = verifier_profil(p)

    org = session.scalar(select(Organisation).where(Organisation.nom == p.organisation.nom))
    if org is None:
        org = Organisation(nom=p.organisation.nom, langues=[], langue_defaut=p.organisation.langue_defaut)
        session.add(org)
    if org.langues != p.organisation.langues:
        org.langues = list(p.organisation.langues)
    org.langue_defaut = p.organisation.langue_defaut
    connues = {e.nom for e in org.equipes}
    for nom in p.organisation.equipes:
        if nom not in connues:
            org.equipes.append(Equipe(nom=nom))

    profil = session.scalar(select(Profil).where(Profil.code == p.code))
    if profil is None:
        profil = Profil(code=p.code, nom=p.nom, organisation=org)
        session.add(profil)
    elif profil.organisation is not org:
        raise ErreurDepot(msg("refus.depot.charger_profil", code=p.code, nom=profil.organisation.nom))
    profil.nom = p.nom
    dossier = str(Path(lu.dossier).resolve())
    if profil.dossier != dossier:  # là où l'éditeur écrira (macros créées, articles de câble confectionné)
        profil.dossier = dossier

    version = session.scalar(
        select(VersionStandard).where(VersionStandard.profil == profil, VersionStandard.numero == p.version)
    ) if profil.id else None

    if version is None:
        version = VersionStandard(profil=profil, numero=p.version, contenu=lu.contenu(), empreinte=lu.empreinte, notes=p.notes)
        session.add(version)
        action = "creee"
    elif version.empreinte == lu.empreinte:
        action = "inchangee"
    elif version.statut is not StatutVersion.BROUILLON and _meme_contenu(version.contenu, lu):
        # Seul le schéma du noyau a évolué (champ ajouté avec sa valeur par défaut) :
        # la version figée garde son contenu et son empreinte d'origine.
        action = "inchangee"
    elif version.statut is not StatutVersion.BROUILLON:
        raise ErreurDepot(
            msg("refus.depot.charger_profil.2", version=p.version, code=p.code, value=version.statut.value)
        )
    else:
        version.contenu, version.empreinte, version.notes = lu.contenu(), lu.empreinte, p.notes
        action = "mise_a_jour"

    session.flush()
    if publier and version.statut is StatutVersion.BROUILLON:
        publier_version(session, version, constats)
    return ResultatChargement(version, action, constats)


def _meme_contenu(contenu: dict, lu: ProfilLu) -> bool:
    try:
        return SchemaProfil.model_validate(contenu).model_dump(mode="json") == lu.contenu()
    except ValueError:
        return False


def publier_version(session: Session, version: VersionStandard, constats: list[Constat] | None = None) -> None:
    """Fige la version et l'active. Toute erreur de cohérence bloque la publication."""
    from tableau.db.acces import verifier_droit

    verifier_droit(session, "standard.publier", f"version {version.numero}")
    if version.statut is not StatutVersion.BROUILLON:
        raise ErreurDepot(msg("refus.depot.publier_version", numero=version.numero, value=version.statut.value))
    if constats is None:
        constats = verifier_profil(SchemaProfil.model_validate(version.contenu))
    if a_des_erreurs(constats):
        bloquants = [c for c in constats if c.gravite is Gravite.ERREUR]
        raise ErreurDepot(msg("refus.depot.publier_version.2", n=len(bloquants)), bloquants)
    version.statut = StatutVersion.PUBLIE
    version.publie_le = maintenant()
    version.publie_par = session.info["acteur"]
    version.profil.version_active = version
    session.flush()


def retirer_version(session: Session, version: VersionStandard) -> None:
    if version.statut is not StatutVersion.PUBLIE:
        raise ErreurDepot(msg("refus.depot.retirer_version", value=version.statut.value))
    version.statut = StatutVersion.RETIRE
    if version.profil.version_active is version:
        version.profil.version_active = None
    session.flush()


def profil_par_code(session: Session, code: str) -> Profil:
    profil = session.scalar(select(Profil).where(Profil.code == code))
    if profil is None:
        raise ErreurDepot(msg("refus.depot.profil_par_code", code=code))
    return profil


@lru_cache(maxsize=32)
def _moteur(empreinte: str, contenu_json: str) -> MoteurStandard:
    return MoteurStandard.depuis_profil(SchemaProfil.model_validate_json(contenu_json))


def moteur_de(version: VersionStandard) -> MoteurStandard:
    import json

    return _moteur(version.empreinte, json.dumps(version.contenu, sort_keys=True))


def version_active(session: Session, code_profil: str) -> VersionStandard:
    profil = profil_par_code(session, code_profil)
    if profil.version_active is None:
        raise ErreurDepot(msg("refus.depot.version_active", code_profil=code_profil))
    return profil.version_active
