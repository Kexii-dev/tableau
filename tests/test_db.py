import pytest
from sqlalchemy import select

from tableau.db.base import ouvrir_session
from tableau.db.depot import (
    ErreurDepot,
    charger_profil,
    publier_version,
    retirer_version,
)
from tableau.db.journal import ErreurEcriture
from tableau.db.modeles import Journal, Organisation, StatutVersion
from tableau.profil import lire_profil


def test_charger_idempotent(session, profil_demo):
    r1 = charger_profil(session, profil_demo)
    assert r1.action == "creee" and r1.version.statut is StatutVersion.BROUILLON
    assert r1.version.cree_par == "test"
    assert sorted(e.nom for e in r1.version.profil.organisation.equipes) == ["Atelier", "Bureau d'études"]
    session.commit()
    nb = len(session.scalars(select(Journal)).all())
    assert charger_profil(session, profil_demo).action == "inchangee"
    session.commit()
    assert len(session.scalars(select(Journal)).all()) == nb


def test_brouillon_mis_a_jour_puis_fige(session, profil_demo, copie_demo):
    charger_profil(session, profil_demo)
    f = copie_demo / "standard" / "reperage.yaml"
    f.write_text(f.read_text().replace("premier_libre", "suivant_max"))
    modifie = lire_profil(copie_demo)
    r = charger_profil(session, modifie, publier=True)
    assert r.action == "mise_a_jour" and r.version.statut is StatutVersion.PUBLIE
    assert r.version.profil.version_active is r.version
    assert r.version.publie_par == "test"
    with pytest.raises(ErreurDepot, match="figée"):
        charger_profil(session, profil_demo)


def test_version_publiee_immuable(session, profil_demo):
    v = charger_profil(session, profil_demo, publier=True).version
    session.commit()
    v.contenu = {**v.contenu, "nom": "autre"}
    with pytest.raises(ErreurEcriture, match="figée"):
        session.flush()
    session.rollback()
    session.delete(v)
    with pytest.raises(ErreurEcriture):
        session.flush()


def test_publication_refusee_si_erreur(session, copie_demo):
    f = copie_demo / "standard" / "conducteurs.yaml"
    f.write_text(f.read_text().replace("couleur: BN", "couleur: ZZ"))
    with pytest.raises(ErreurDepot, match="publication refusée") as exc:
        charger_profil(session, lire_profil(copie_demo), publier=True)
    assert exc.value.constats[0].regle == "conducteurs.couleur"


def test_retrait(session, profil_demo):
    v = charger_profil(session, profil_demo, publier=True).version
    retirer_version(session, v)
    assert v.statut is StatutVersion.RETIRE and v.profil.version_active is None
    with pytest.raises(ErreurDepot):
        publier_version(session, v)


def test_journal(session, profil_demo):
    charger_profil(session, profil_demo, publier=True)
    session.commit()
    entrees = session.scalars(select(Journal).order_by(Journal.horodatage)).all()
    entites = {(j.entite, j.action) for j in entrees}
    assert ("version_standard", "creation") in entites
    assert ("version_standard", "modification") in entites
    publication = next(j for j in entrees if j.entite == "version_standard" and j.action == "modification")
    assert publication.avant["statut"] == "brouillon" and publication.apres["statut"] == "publie"
    assert "contenu" not in publication.apres
    assert all(j.acteur == "test" for j in entrees)


def test_ecriture_sans_acteur(fabrique):
    with fabrique() as s:
        s.add(Organisation(nom="x", langues=["fr"], langue_defaut="fr"))
        with pytest.raises(ErreurEcriture, match="acteur"):
            s.flush()
    with pytest.raises(ValueError):
        ouvrir_session(fabrique, "")
