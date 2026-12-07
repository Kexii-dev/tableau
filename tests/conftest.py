"""Fixtures communes.

Bases de test : chaque test qui demande `fabrique` (ou `session`) reçoit une base neuve, migrée jusqu'à la
dernière révision et vide, comme s'il l'avait migrée lui-même ; mais les migrations ne tournent qu'une fois par
session (par worker avec pytest-xdist) :

* SQLite : un fichier modèle migré une fois, copié pour chaque test (copie du fichier = base identique) ;
* PostgreSQL : une base par worker (`tableau_test`, ou `tableau_test_gw0`, `tableau_test_gw1`… en parallèle),
  migrée une fois ; entre deux tests, toutes les tables sont vidées (TRUNCATE … RESTART IDENTITY CASCADE) puis
  remplies de nouveau depuis un instantané pris juste après la migration (données posées par les migrations).
  Si un test a changé la révision de la base, elle est reconstruite de zéro.

La base de démonstration (`exemples/demo_editeur.py`, fixture `demo` de `test_xml_projet.py`) est construite une
fois par session et par moteur, puis restaurée de la même façon pour chaque test qui la demande.

Les migrations elles-mêmes (montée depuis une base vide, descente, remontée) sont vérifiées de bout en bout par
`test_migrations.py`."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import os
import shutil
from pathlib import Path

import pytest
from sqlalchemy import MetaData, inspect, make_url, text

from tableau.db.base import creer_moteur, fabrique_sessions, ouvrir_session
from tableau.db.migrer import migrer
from tableau.profil import lire_profil
from tableau.standard.moteur import MoteurStandard

RACINE = Path(__file__).resolve().parent.parent
PROFIL_DEMO = RACINE / "exemples" / "profil-demo"


def _client_comme_l_editeur() -> None:
    """Le client de test de l'API se présente comme l'éditeur : il vise `http://localhost` (hôte accepté par
    défaut ; `testserver` ne l'est pas, `tableau.api_connexion`) et porte l'en-tête `X-Tableau`, que `api()` de
    l'éditeur envoie sur chaque requête (protection CSRF des écritures). Un test qui vérifie ces refus passe
    `base_url`/`headers` lui-même ou retire l'en-tête (`client.headers.pop("X-Tableau")`)."""
    from starlette.testclient import TestClient

    from tableau.api_connexion import ENTETE_CSRF

    initial = TestClient.__init__

    def __init__(self, app, base_url: str = "http://localhost", *args, headers=None, **options):
        initial(self, app, base_url, *args, headers={ENTETE_CSRF: "1", **(headers or {})}, **options)

    TestClient.__init__ = __init__


with contextlib.suppress(ImportError):  # extra « api » absent : pas de client de test
    _client_comme_l_editeur()


# `-n auto` lancerait un worker par cœur (22 sur le ProBook) : avec les deux suites, Docker et le reste, la
# mémoire sature et la machine gèle (17/11/2026). On plafonne ; TABLEAU_TEST_WORKERS permet d'ajuster.
WORKERS_MAX = int(os.environ.get("TABLEAU_TEST_WORKERS", "6"))


@pytest.hookimpl(optionalhook=True)  # sans xdist (`-p no:xdist`), le crochet est simplement ignoré
def pytest_xdist_auto_num_workers(config):
    return max(1, min(WORKERS_MAX, os.cpu_count() or 1))

# Messages du contrôle en français quelle que soit la langue du poste (la ligne de commande suit `LANG`).
os.environ["LANG"] = "C.UTF-8"


@pytest.fixture
def profil_demo():
    return lire_profil(PROFIL_DEMO)


@pytest.fixture
def moteur(profil_demo) -> MoteurStandard:
    return MoteurStandard.depuis_profil(profil_demo.profil)


@pytest.fixture
def copie_demo(tmp_path) -> Path:
    cible = tmp_path / "profil"
    shutil.copytree(PROFIL_DEMO, cible)
    return cible


# --- bases de test -------------------------------------------------------------------------------------


def construire_demo(url: str) -> None:
    """La base de démonstration complète (`exemples/demo_editeur.py`) dans la base `url` : tous les objets
    d'un projet (bornier, câbles, fiches, automates, implantation, macros, rapports, révisions, garde…)."""
    spec = importlib.util.spec_from_file_location("demo_editeur", RACINE / "exemples" / "demo_editeur.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    with contextlib.redirect_stdout(io.StringIO()):
        module.main(url)


def url_pg_worker(suffixe: str = "") -> str:
    """URL de la base PostgreSQL propre à ce worker (et à `suffixe`), créée au besoin. Sans xdist et sans
    suffixe : la base de `TABLEAU_TEST_PG_URL` elle-même."""
    base = make_url(os.environ["TABLEAU_TEST_PG_URL"])
    if "test" not in (base.database or ""):  # les tests vident la base : jamais une base de travail par erreur
        pytest.exit(f"TABLEAU_TEST_PG_URL : la base {base.database!r} ne porte pas « test » dans son nom ; refus de la vider",
                    returncode=4)
    nom = base.database + "".join(f"_{x}" for x in (os.environ.get("PYTEST_XDIST_WORKER", ""), suffixe) if x)
    if nom != base.database:
        m = creer_moteur(base, isolation_level="AUTOCOMMIT")
        with m.connect() as cx:
            if cx.scalar(text("SELECT 1 FROM pg_database WHERE datname = :n"), {"n": nom}) is None:
                cx.execute(text(f'CREATE DATABASE "{nom}"'))
        m.dispose()
    return base.set(database=nom).render_as_string(hide_password=False)


_MODELE_MIGRE: list[Path] = []


def migrer_modele(url: str) -> None:
    """`migrer(url)` des tests qui ouvrent leur propre base SQLite (API HTTP, ligne de commande) : un fichier neuf
    reçoit une copie d'une base migrée une fois par processus, au lieu de rejouer toutes les migrations (revue du
    21/11/2026 b, n° 32) — la même base, octet pour octet. Une base existante (descente puis remontée) ou une autre
    URL : vraie migration. `test_migrations.py` vérifie les migrations elles-mêmes."""
    import atexit
    import tempfile

    u = make_url(url)
    chemin = Path(u.database) if u.get_backend_name() == "sqlite" and u.database not in (None, "", ":memory:") else None
    if chemin is None or chemin.exists():
        migrer(url)
        return
    if not _MODELE_MIGRE:
        dossier = Path(tempfile.mkdtemp(prefix="tableau-modele-"))
        atexit.register(shutil.rmtree, dossier, True)
        migrer(f"sqlite:///{dossier / 'modele.db'}")
        _MODELE_MIGRE.append(dossier / "modele.db")
    shutil.copyfile(_MODELE_MIGRE[0], chemin)


class BanqueSQLite:
    """Fichiers modèles migrés une fois ; chaque test reçoit sa copie."""

    def __init__(self, dossier: Path):
        self.dossier = dossier
        self.modeles: dict[str, Path] = {}

    def _modele(self, nom: str) -> Path:
        if nom not in self.modeles:
            chemin = self.dossier / f"{nom}.db"
            url = f"sqlite:///{chemin}"
            if nom == "vide":
                migrer(url)
            else:
                shutil.copyfile(self._modele("vide"), chemin)
                construire_demo(url)
            self.modeles[nom] = chemin
        return self.modeles[nom]

    def preparer(self, nom: str, tmp_path: Path) -> str:
        cible = tmp_path / "test.db"
        shutil.copyfile(self._modele(nom), cible)
        return f"sqlite:///{cible}"


class BanquePG:
    """Une base par worker, migrée une fois ; chaque modèle est un instantané des tables (schéma `modele_<nom>`)
    recopié dans `public` après un TRUNCATE de toutes les tables."""

    def __init__(self):
        self.url = url_pg_worker()
        self.moteur = creer_moteur(self.url)
        # Une seule suite par base : deux suites lancées en même temps se videraient mutuellement leurs tables. Verrou
        # consultatif de session, tenu jusqu'à la fin ; pris par une autre suite : arrêt net, rien n'est vidé.
        self.moteur_garde = creer_moteur(self.url, isolation_level="AUTOCOMMIT")
        self.garde = self.moteur_garde.connect()
        if not self.garde.scalar(text("SELECT pg_try_advisory_lock(hashtext('tableau-tests:' || current_database()))")):
            self.garde.close()
            self.moteur_garde.dispose()
            pytest.exit(f"base de test {make_url(self.url).database} déjà utilisée par une autre suite de tests", returncode=4)
        self.modeles: set[str] = set()
        self.ordre: list[str] = []
        self.revision: str | None = None
        self._reconstruire()

    def _reconstruire(self) -> None:
        with self.moteur.begin() as cx:
            for schema in cx.scalars(text("SELECT nspname FROM pg_namespace WHERE nspname LIKE 'modele\\_%'")):
                cx.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
            cx.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public;"))
        migrer(self.url)
        meta = MetaData()
        meta.reflect(self.moteur)
        # Ordre des clés étrangères : on recopie les parents avant les enfants.
        self.ordre = [t.name for t in meta.sorted_tables if t.name != "alembic_version"]
        with self.moteur.connect() as cx:
            self.revision = cx.scalar(text("SELECT version_num FROM alembic_version"))
        self.modeles = set()
        self._instantane("vide")

    def _instantane(self, nom: str) -> None:
        with self.moteur.begin() as cx:
            cx.execute(text(f"CREATE SCHEMA modele_{nom}"))
            for t in self.ordre:
                cx.execute(text(f'CREATE TABLE modele_{nom}."{t}" AS SELECT * FROM public."{t}"'))
        self.modeles.add(nom)

    def _restaurer(self, nom: str) -> None:
        with self.moteur.begin() as cx:
            cx.execute(text("SET LOCAL lock_timeout = '30s'"))  # une connexion oubliée par un test : erreur, pas blocage
            if set(inspect(cx).get_table_names()) != {"alembic_version", *self.ordre}:
                raise _SchemaChange
            if cx.scalar(text("SELECT version_num FROM alembic_version")) != self.revision:
                raise _SchemaChange
            cx.execute(text("TRUNCATE " + ", ".join(f'public."{t}"' for t in self.ordre) + " RESTART IDENTITY CASCADE"))
            for t in self.ordre:
                cx.execute(text(f'INSERT INTO public."{t}" SELECT * FROM modele_{nom}."{t}"'))

    def preparer(self, nom: str, tmp_path: Path) -> str:
        try:
            self._restaurer("vide")
        except _SchemaChange:
            self._reconstruire()
        if nom != "vide":
            if nom not in self.modeles:
                construire_demo(self.url)
                self._instantane(nom)
            else:
                self._restaurer(nom)
        return self.url

    def fermer(self) -> None:
        self.moteur.dispose()
        self.garde.close()
        self.moteur_garde.dispose()  # connexion fermée : le verrou consultatif tombe


class _SchemaChange(Exception):
    """Un test a modifié la structure de la base : on la reconstruit."""


@pytest.fixture(scope="session")
def _banque_sqlite(tmp_path_factory):
    return BanqueSQLite(tmp_path_factory.mktemp("modeles"))


@pytest.fixture(scope="session")
def _banque_pg():
    banque = BanquePG()
    yield banque
    banque.fermer()


def _urls():
    urls = ["sqlite"]
    if os.environ.get("TABLEAU_TEST_PG_URL"):
        urls.append("postgresql")
    return urls


@pytest.fixture(params=_urls())
def fabrique(request, tmp_path):
    """Base neuve du test, migrée et vide ; ou la base de démonstration si le test demande `demo`."""
    banque = request.getfixturevalue("_banque_sqlite" if request.param == "sqlite" else "_banque_pg")
    url = banque.preparer("demo" if "demo" in request.fixturenames else "vide", tmp_path)
    moteur = creer_moteur(url)
    yield fabrique_sessions(moteur)
    moteur.dispose()


@pytest.fixture
def url_base(fabrique, monkeypatch):
    """URL de la base du test (SQLite, et PostgreSQL avec `TABLEAU_TEST_PG_URL`, comme `fabrique`) pour l'API HTTP :
    `creer_app(url_base)` sans rejouer les migrations. Les moteurs ouverts par les applications du test sont fermés à
    la fin (une connexion PostgreSQL restée ouverte gênerait la remise à zéro de la base suivante)."""
    import tableau.api

    moteurs = []

    def creer(url=None, **options):
        m = creer_moteur(url, **options)
        moteurs.append(m)
        return m

    monkeypatch.setattr(tableau.api, "creer_moteur", creer)
    yield fabrique.kw["bind"].url.render_as_string(hide_password=False)
    for m in moteurs:
        m.dispose()


@pytest.fixture
def session(fabrique):
    with ouvrir_session(fabrique, "test") as s:
        yield s
