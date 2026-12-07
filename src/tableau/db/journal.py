"""Journal automatique : chaque écriture produit une entrée (modèle §0, principe 6).

Branché sur `before_flush` : impossible d'écrire une entité tracée sans acteur
et sans entrée de journal. Garde aussi l'immuabilité des versions publiées.

C'est aussi le **point d'application des droits et des verrous** (modèle §9) : avant d'écrire,
chaque entité tracée passe par le droit de son domaine (`tableau.droits.droit_pour_table`) et
par le verrou de son projet et de sa page. Aucune opération ne peut donc l'oublier.

Il note enfin ce que chaque écriture touche, pour la **vérification en ligne** faite au commit
(`tableau.db.en_ligne`, l'« Online-Prüfung » d'EPLAN) et pour le **signalement en direct** des
modifications aux autres utilisateurs (`tableau.db.evenements`).
"""

from __future__ import annotations

import uuid
from datetime import date, datetime
from enum import Enum
from typing import Any

from sqlalchemy import event, inspect
from sqlalchemy.orm import MANYTOONE, ONETOMANY, Session

from tableau.db.base import Trace, maintenant
from tableau.db.modeles import Journal

CHAMPS_TECHNIQUES = {"cree_le", "cree_par", "modifie_le", "modifie_par"}


class ErreurEcriture(RuntimeError):
    pass


def _json(v: Any) -> Any:
    if isinstance(v, uuid.UUID):
        return str(v)
    if isinstance(v, (datetime, date)):
        return v.isoformat()
    if isinstance(v, Enum):
        return v.value
    return v


def _colonnes(obj: Trace) -> list[str]:
    exclus = CHAMPS_TECHNIQUES | set(obj.__journal_exclus__)
    return [a.key for a in inspect(obj).mapper.column_attrs if a.key not in exclus]


def _instantane(obj: Trace) -> dict[str, Any]:
    return {k: _json(getattr(obj, k)) for k in _colonnes(obj)}


def _ancienne_valeur(obj: Trace, cle: str) -> Any:
    h = inspect(obj).attrs[cle].history
    if h.deleted:
        return h.deleted[0]
    if h.unchanged:
        return h.unchanged[0]
    return getattr(obj, cle)


def _figee(obj: Trace) -> bool:
    """Une entité déclarant `__figeage__ = (champ_statut, statuts_libres, champs_figes)` est figée
    dès que son statut (avant modification) sort de `statuts_libres` ; sans champ de statut,
    elle l'est dès sa création."""
    regle = getattr(obj, "__figeage__", None)
    if regle is None:
        return False
    champ, libres, _ = regle
    if champ is None:
        return True
    ancien = _ancienne_valeur(obj, champ)
    return _json(ancien) not in libres


def _nom(obj: Trace) -> str:
    return f"{obj.__tablename__} {getattr(obj, 'numero', None) or getattr(obj, 'indice', None) or obj.id}"


def _droit_attendu(session: Session, obj: Trace) -> str:
    """Droit exigé pour cette écriture : celui du domaine de la table ; un projet créé ou supprimé
    relève de `projet.creer` et `projet.supprimer` (EPLAN sépare de même créer, ouvrir et supprimer)."""
    from tableau.droits import droit_pour_table

    if obj.__tablename__ == "projet":
        if obj in session.new:
            return "projet.creer"
        if obj in session.deleted:
            return "projet.supprimer"
    return droit_pour_table(obj.__tablename__)


def _verifier_acces(session: Session, acteur: str, tracees: list[Trace]) -> None:
    """Droits puis verrous, avant toute écriture. Un droit accordé pour tout passe sans calcul ; sinon,
    objet par objet, selon la portée de l'objet écrit (son projet, ses structures : `acces.portee_de`).
    `session.info["ecritures_systeme"]` : objets que le serveur écrit lui-même (compte créé à la première
    connexion OpenID Connect), hors droits."""
    from tableau.db.acces import acces, verifier_objet_ecrit
    from tableau.db.verrous import cibles_de, verifier_cibles

    a = acces(session)
    systeme = session.info.get("ecritures_systeme") or ()
    cibles: set[tuple] = set()
    for obj in tracees:
        if any(obj is x for x in systeme):
            continue
        droit = _droit_attendu(session, obj)
        if not a.a(droit) and not (obj in session.dirty and obj not in session.new
                                   and not session.is_modified(obj, include_collections=False)):
            verifier_objet_ecrit(session, droit, _nom(obj), obj)  # (une collection changée seule n'écrit rien)
        cibles.update(cibles_de(obj))
    verifier_cibles(session, cibles, acteur, tracees)


@event.listens_for(Session, "before_flush", insert=True)
def _orphelins(session: Session, _contexte, _instances) -> None:
    """Un objet retiré d'une collection `delete-orphan` (`appareil.fonctions.remove(f)`, `f.points = [...]`) n'est
    sinon supprimé qu'à l'intérieur du flush, après ce `before_flush` : ni le journal, ni les droits et verrous, ni
    l'annulation ne le verraient (ni ses enfants). On le supprime donc ici explicitement (`session.delete`, qui
    emporte ses enfants en cascade tout de suite), avant les autres écouteurs (`insert=True`)."""
    vus: set[int] = set()
    while True:
        orphelins = []
        for parent in list(session.dirty):
            if id(parent) in vus:
                continue
            vus.add(id(parent))
            etat = inspect(parent)
            for rel in etat.mapper.relationships:
                if not rel.cascade.delete_orphan:
                    continue
                for enfant in etat.attrs[rel.key].history.deleted or ():
                    if enfant is None:
                        continue
                    e = inspect(enfant)
                    if e.persistent and not e.deleted and e.mapper._is_orphan(e):  # noqa: SLF001  (règle du flush)
                        orphelins.append(enfant)
            # Détaché par son côté à lui (`fonction.appareil = None`) alors que la collection du parent n'est pas
            # chargée : rien dans l'historique du parent, mais l'ORM le supprimera au flush (il est orphelin).
            if etat.persistent and not etat.deleted and etat.mapper._is_orphan(etat) and any(  # noqa: SLF001
                    etat.attrs[r.key].history.deleted for r in etat.mapper.relationships if r.direction is MANYTOONE):
                orphelins.append(parent)
        if not orphelins:
            break
        for enfant in orphelins:
            if not inspect(enfant).deleted:
                session.delete(enfant)
    _detacher(session)


def _detacher(session: Session) -> None:
    """Les enfants d'un objet supprimé qu'aucune cascade `delete` n'emporte (`fiches_cable`, `imbriques`…) : l'ORM
    vide leur clé étrangère à l'intérieur du flush, après `before_flush` — journal, droits, verrous et annulation ne
    le verraient pas. On la vide donc ici, explicitement, comme `_orphelins` supprime explicitement."""
    with session.no_autoflush:
        for parent in list(session.deleted):
            etat = inspect(parent)
            for rel in etat.mapper.relationships:
                if (rel.direction is not ONETOMANY or rel.viewonly or rel.cascade.delete or rel.passive_deletes
                        or rel.secondary is not None):
                    continue
                valeur = getattr(parent, rel.key)
                enfants = valeur if rel.uselist else [valeur]
                for enfant in list(enfants or ()):
                    if enfant is None or inspect(enfant).deleted:
                        continue
                    me = inspect(enfant).mapper
                    for _local, distante in rel.local_remote_pairs:
                        cle = me.get_property_by_column(distante).key
                        if getattr(enfant, cle) is not None:
                            setattr(enfant, cle, None)


@event.listens_for(Session, "before_flush")
def _noter_administrateurs(session: Session, _contexte, _instances) -> None:
    """Garde du dernier administrateur (`acces.garder_administrateur`) : état avant un flush qui touche un
    utilisateur, un rôle ou une affectation."""
    from tableau.db.modeles import AffectationRole, Role, Utilisateur

    session.info.pop("gestion_active_avant_flush", None)
    if any(isinstance(o, (AffectationRole, Role, Utilisateur))
           for groupe in (session.new, session.dirty, session.deleted) for o in groupe):
        from tableau.db.acces import noter_gestion

        noter_gestion(session)


@event.listens_for(Session, "after_flush")
def _garder_administrateur(session: Session, _contexte) -> None:
    if "gestion_active_avant_flush" in session.info:
        from tableau.db.acces import garder_administrateur

        garder_administrateur(session)


@event.listens_for(Session, "before_flush")
def _journaliser(session: Session, _contexte, _instances) -> None:
    tracees = [o for o in (*session.new, *session.dirty, *session.deleted) if isinstance(o, Trace)]
    if not tracees:
        return
    acteur = session.info.get("acteur")
    if not acteur:
        raise ErreurEcriture("écriture sans acteur : ouvrir la session avec ouvrir_session(…, acteur)")
    raison = session.info.get("raison")
    from tableau.db.traduction import traduire_saisie

    traduire_saisie(session)  # traduction à la saisie : avant le journal, qui note les langues ajoutées
    _verifier_acces(session, acteur, tracees)
    _en_ligne.noter(session, [o for o in session.new if isinstance(o, Trace)],
                    [o for o in session.dirty if isinstance(o, Trace)],
                    [o for o in session.deleted if isinstance(o, Trace)])
    t = maintenant()
    entrees: list[Journal] = []
    objets: list[Trace] = []  # objet de chaque entrée, pour le signalement en direct

    for obj in session.new:
        if not isinstance(obj, Trace):
            continue
        obj.id = obj.id or uuid.uuid4()
        obj.cree_le = obj.cree_le or t
        obj.cree_par = obj.cree_par or acteur
        obj.modifie_le, obj.modifie_par = t, acteur
        entrees.append(Journal(acteur=acteur, action="creation", entite=obj.__tablename__,
                               entite_id=str(obj.id), apres=_instantane(obj), horodatage=t, raison=raison))
        objets.append(obj)

    for obj in session.dirty:
        if not isinstance(obj, Trace) or not session.is_modified(obj, include_collections=False):
            continue
        etat = inspect(obj)
        modifies = [k for k in _colonnes(obj) + list(obj.__journal_exclus__) if etat.attrs[k].history.has_changes()]
        if not modifies:
            continue
        if _figee(obj):
            figes = set(modifies) & set(obj.__figeage__[2])
            if figes:
                raise ErreurEcriture(f"{_nom(obj)} figée : {sorted(figes)} non modifiable")
        visibles = [k for k in modifies if k not in obj.__journal_exclus__]
        obj.modifie_le, obj.modifie_par = t, acteur
        entrees.append(Journal(
            acteur=acteur, action="modification", entite=obj.__tablename__, entite_id=str(obj.id),
            avant={k: _json(_ancienne_valeur(obj, k)) for k in visibles},
            apres={k: _json(getattr(obj, k)) for k in visibles},
            horodatage=t, raison=raison,
        ))
        objets.append(obj)

    for obj in session.deleted:
        if not isinstance(obj, Trace):
            continue
        if _figee(obj):
            raise ErreurEcriture(f"{_nom(obj)} figée : suppression interdite")
        entrees.append(Journal(acteur=acteur, action="suppression", entite=obj.__tablename__,
                               entite_id=str(obj.id), avant=_instantane(obj), horodatage=t, raison=raison))
        objets.append(obj)

    session.add_all(entrees)
    _evenements.noter(session, zip(objets, entrees, strict=True))


from tableau.db import en_ligne as _en_ligne  # noqa: E402  (vérification en ligne au commit)
from tableau.db import evenements as _evenements  # noqa: E402  (modifications signalées en direct)
