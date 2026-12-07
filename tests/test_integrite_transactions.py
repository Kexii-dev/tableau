"""Intégrité des transactions (revue de code du 21/11/2026, n° 1 et 6) : points de sauvegarde réels sous SQLite,
écouteurs de commit à la seule transaction racine, points d'appareil supprimés par l'ORM (journalisés, annulables)."""

from __future__ import annotations

import pytest
from sqlalchemy import func, inspect, select, text

from tableau.db import annulation, evenements
from tableau.db.base import creer_moteur
from tableau.db.depot import ErreurDepot, profil_par_code
from tableau.db.depot_boites_noires import poser_boite_noire
from tableau.db.depot_projets import ajouter_appareil, modifier_appareil, projet_par_code, supprimer_appareil, supprimer_fonction
from tableau.db.depot_schemas import creer_page
from tableau.db.depot_xml import importer_xml
from tableau.db.modeles import Evenement, Journal
from tableau.db.projets import Appareil
from tableau.db.schemas import PointAppareil
from tableau.exports.xml_projet import exporter_xml

from .test_schemas import DOC, S01, _fonction, projet_demo


def test_savepoint_apres_lecture_sqlite(tmp_path):
    """Un point de sauvegarde ouvert après de simples lectures reste un point de sauvegarde : le `rollback` final
    défait ce qu'il a validé. Les clés étrangères restent actives, et le mode AUTOCOMMIT reste possible."""
    moteur = creer_moteur(f"sqlite:///{tmp_path / 't.db'}")
    with moteur.connect() as c:
        c.execute(text("create table t(x int)"))
        c.commit()
        c.execute(text("select 1"))
        sp = c.begin_nested()
        c.execute(text("insert into t values (1)"))
        sp.commit()
        c.rollback()
        assert c.scalar(text("select count(*) from t")) == 0
        assert c.scalar(text("pragma foreign_keys")) == 1
    with moteur.connect().execution_options(isolation_level="AUTOCOMMIT") as c:
        c.execute(text("insert into t values (2)"))
    auto = creer_moteur(f"sqlite:///{tmp_path / 't.db'}", isolation_level="AUTOCOMMIT")
    with auto.connect() as c:
        c.execute(text("insert into t values (3)"))
    with moteur.connect() as c:
        assert c.scalar(text("select count(*) from t")) == 2
    auto.dispose()
    moteur.dispose()


@pytest.fixture
def demo(fabrique):
    from tableau.db.base import ouvrir_session

    with ouvrir_session(fabrique, "demo") as s:
        yield s


def test_import_xml_puis_rollback(demo):
    """`importer_xml` écrit dans un point de sauvegarde, après les seules lectures de l'export : un `rollback`
    de la transaction ne laisse rien en base."""
    profil = profil_par_code(demo, "demo")
    xml = exporter_xml(demo, projet_par_code(demo, profil, "DEMO"))
    assert importer_xml(demo, xml, "COPIE")["ecrit"]
    demo.rollback()
    with pytest.raises(ErreurDepot):
        projet_par_code(demo, profil, "COPIE")


def test_evenements_non_doubles(session, monkeypatch):
    """Les écouteurs de commit n'agissent qu'au commit de la transaction racine : un point de sauvegarde validé
    en cours de route ne publie ni n'inscrit les événements une seconde fois."""
    p = projet_demo(session)
    session.commit()
    publies = []
    monkeypatch.setattr(evenements.DIFFUSEUR, "publier", publies.append)
    k1 = next(a for a in p.appareils if a.identifiant == "-K1")
    file_avant = session.scalar(select(func.count()).select_from(Evenement))
    modifier_appareil(session, k1, libelle="Relais un")
    with session.begin_nested():
        modifier_appareil(session, k1, libelle="Relais deux")
    assert publies == []  # rien avant le commit de la transaction
    session.commit()
    assert len(publies) == 1
    # File `evenement` : SQLite seulement (PostgreSQL passe par NOTIFY, sans table).
    attendu = file_avant + (1 if session.get_bind().dialect.name == "sqlite" else 0)
    assert session.scalar(select(func.count()).select_from(Evenement)) == attendu


def test_rollback_d_un_savepoint_garde_la_transaction(session, monkeypatch):
    """Le `rollback` d'un point de sauvegarde n'oublie pas ce que la transaction a noté avant lui."""
    p = projet_demo(session)
    session.commit()
    publies = []
    monkeypatch.setattr(evenements.DIFFUSEUR, "publier", publies.append)
    k1 = next(a for a in p.appareils if a.identifiant == "-K1")
    modifier_appareil(session, k1, libelle="Relais un")
    point = session.begin_nested()
    modifier_appareil(session, k1, libelle="Relais deux")
    point.rollback()
    session.commit()
    assert len(publies) == 1


def _annulable(session):
    session.info[annulation.DEMANDE] = {"cle": None, "groupe": None, "client": None}


def test_point_d_appareil_d_une_autre_fonction(session):
    """La boîte noire de l'alimentation de -A1 porte un point des entrées et sorties : supprimer cette fonction
    supprime le point d'appareil par l'ORM (journalisé) ; Annuler le restaure."""
    p = projet_demo(session)
    ajouter_appareil(session, p, identifiant="-A1", structure=S01, article="acme:REL-4E2S")
    page = creer_page(session, p, "21", "Automate", DOC)
    boite = poser_boite_noire(session, page, _fonction(p, "-A1", "alimentation"), 30, 80)
    es = _fonction(p, "-A1", "es")
    pa = PointAppareil(boite=boite, point=es.points[0], cote="bas", position=5, ordre=9)
    session.add(pa)
    session.commit()
    pa_id, point_id = pa.id, es.points[0].id

    _annulable(session)
    supprimer_fonction(session, es)
    session.commit()
    session.info.pop(annulation.DEMANDE, None)
    assert session.get(PointAppareil, pa_id) is None
    assert session.scalar(select(Journal).where(Journal.entite == "point_appareil", Journal.entite_id == str(pa_id),
                                                Journal.action == "suppression")) is not None

    _annulable(session)
    annulation.annuler(session, p.id, "test")
    session.commit()
    session.info.pop(annulation.DEMANDE, None)
    session.expire_all()
    restaure = session.get(PointAppareil, pa_id)
    assert restaure is not None and restaure.point_id == point_id and restaure.boite_id == boite.id


def test_appareil_imbrique_detache_par_l_orm(session):
    """Supprimer l'appareil dans lequel un autre est imbriqué vide `imbrique_dans_id` par l'ORM : journalisé."""
    p = projet_demo(session)
    k1, g1 = (next(a for a in p.appareils if a.identifiant == x) for x in ("-K1", "-G1"))
    k1.imbrique_dans = g1
    session.commit()
    supprimer_appareil(session, g1)
    session.commit()
    session.expire_all()
    assert session.get(Appareil, k1.id).imbrique_dans_id is None
    entree = session.scalar(select(Journal).where(Journal.entite == "appareil", Journal.entite_id == str(k1.id),
                                                  Journal.action == "modification").order_by(Journal.horodatage.desc()))
    assert entree is not None and entree.apres == {"imbrique_dans_id": None}


def test_evenements_non_doubles_savepoint_apres_lecture(session, monkeypatch):
    """Revue 21/11 b (basse, liée au n° 1) : un point de sauvegarde ouvert quand la transaction n'a fait que lire
    (cas où pysqlite commitait au RELEASE) ne publie ni n'inscrit les événements deux fois."""
    p = projet_demo(session)
    session.commit()
    publies = []
    monkeypatch.setattr(evenements.DIFFUSEUR, "publier", publies.append)
    k1 = next(a for a in p.appareils if a.identifiant == "-K1")  # lecture seule avant le point de sauvegarde
    file_avant = session.scalar(select(func.count()).select_from(Evenement))
    with session.begin_nested():
        modifier_appareil(session, k1, libelle="Relais trois")
    assert publies == []
    session.commit()
    assert len(publies) == 1
    attendu = file_avant + (1 if session.get_bind().dialect.name == "sqlite" else 0)
    assert session.scalar(select(func.count()).select_from(Evenement)) == attendu


def test_orphelin_par_le_cote_enfant_collection_non_chargee(session):
    """Revue 21/11 b (basse) : `fonction.appareil = None` alors que `appareil.fonctions` n'est pas chargée supprime
    la fonction par l'ORM ; `_orphelins` doit la voir (journalisée comme suppression, avant le flush)."""
    from tableau.db.projets import Fonction

    p = projet_demo(session)
    session.commit()
    f_id = next(f for a in p.appareils if a.identifiant == "-K1" for f in a.fonctions).id
    session.expire_all()
    f = session.get(Fonction, f_id)
    ap = f.appareil
    assert "fonctions" not in inspect(ap).dict  # collection non chargée
    f.appareil = None
    session.commit()
    assert session.get(Fonction, f_id) is None
    assert session.scalar(select(Journal).where(Journal.entite == "fonction", Journal.entite_id == str(f_id),
                                                Journal.action == "suppression")) is not None
