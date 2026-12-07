"""Non-régression des défauts trouvés à la recette du 2026-11-16 (projet construit de bout en bout par
l'éditeur et la ligne de commande ; compte rendu : docs/recette-2026-11-16.md)."""

from __future__ import annotations

import pytest

from tableau.cli import construire_parseur, main
from tableau.db.depot_borniers import bornes_du_bornier
from tableau.db.depot_projets import ajouter_appareil, ajouter_bornes, creer_projet

from .conftest import PROFIL_DEMO
from .test_projets import charger_demo


@pytest.fixture
def projet(session):
    charger_demo(session)
    return creer_projet(session, "demo", "P1", "Projet un")


def test_appareil_depuis_un_article_de_borne_est_un_bornier(session, projet):
    """« + Appareil depuis un article » avec un article de borne : un bornier et sa borne -X1:1, comme
    `bornier bornes`, et non une borne sans désignation que la numérotation des bornes laisse en tête."""
    x1 = ajouter_appareil(session, projet, "-X1", "=A1+S01", "acme:TB-2.5-GR")
    assert [(g[0].designation, len(g)) for g in bornes_du_bornier(x1)] == [("1", 1)]
    assert any(f.type == "definition_bornier" for f in x1.fonctions)
    ajouter_bornes(session, x1, "acme:TB-2.5-GR", 2)
    assert [g[0].designation for g in bornes_du_bornier(x1)] == ["1", "2", "3"]


def test_appareil_depuis_un_article_a_etages(session, projet):
    x2 = ajouter_appareil(session, projet, "-X2", "=A1+S01", "acme:DTB-2.5")
    assert [(g[0].designation, len(g)) for g in bornes_du_bornier(x2)] == [("1", 2)]


def test_cli_fichier_absent_sans_trace(tmp_path, capsys):
    """Un fichier à importer absent : message court, pas de trace Python."""
    absent = tmp_path / "absent.yaml"
    assert main(["biblio", "importer", str(PROFIL_DEMO), str(tmp_path / "c.xml"), "--categories", str(absent),
                 "--simuler"]) == 1
    err = capsys.readouterr().err
    assert "fichier introuvable" in err and "Traceback" not in err


def test_cli_base_non_migree(tmp_path, capsys):
    db = f"sqlite:///{tmp_path / 'vide.db'}"
    assert main(["--db", db, "projet", "lister", "demo"]) == 1
    assert "tableau db migrer" in capsys.readouterr().err


def _base_a_la_revision(tmp_path, revision: str | None):
    """Base migrée puis ramenée à `revision` (None : table de version retirée, tables gardées)."""
    from alembic import command
    from sqlalchemy import text

    from tableau.db.base import creer_moteur
    from tableau.db.migrer import config_alembic, migrer

    db = f"sqlite:///{tmp_path / 'ancienne.db'}"
    migrer(db)
    if revision is None:
        moteur = creer_moteur(db)
        with moteur.begin() as cx:
            cx.execute(text("DROP TABLE alembic_version"))
        moteur.dispose()
    else:
        command.downgrade(config_alembic(db), revision)
    return db


def test_cli_base_a_migrer_refusee(tmp_path, capsys):
    """Base d'une version antérieure : `api` et les commandes qui ouvrent la base s'arrêtent sur un message clair,
    sans migrer ; `db migrer` la met à jour."""
    from tableau.db.migrer import revision_tete

    db = _base_a_la_revision(tmp_path, "-1")
    assert main(["--db", db, "--acteur", "demo", "api", "--ecriture"]) == 1
    err = capsys.readouterr().err
    assert "base à mettre à jour" in err and "tableau db migrer" in err and revision_tete() in err
    assert "Traceback" not in err
    assert main(["--db", db, "--langue", "de", "projet", "lister", "demo"]) == 1
    assert "»tableau db migrer«" in capsys.readouterr().err
    assert main(["--db", db, "db", "migrer"]) == 0
    capsys.readouterr()
    main(["--db", db, "projet", "lister", "demo"])  # base à jour : plus de refus de version (profil inconnu)
    assert "migrer" not in capsys.readouterr().err


def test_cli_base_sans_table_de_version_refusee(tmp_path, capsys):
    db = _base_a_la_revision(tmp_path, None)
    assert main(["--db", db, "--acteur", "demo", "api", "--ecriture"]) == 1
    assert "alembic_version absente" in capsys.readouterr().err


def test_cli_base_plus_recente_refusee(tmp_path, capsys):
    from sqlalchemy import text

    from tableau.db.base import creer_moteur
    from tableau.db.migrer import migrer

    db = f"sqlite:///{tmp_path / 'future.db'}"
    migrer(db)
    moteur = creer_moteur(db)
    with moteur.begin() as cx:
        cx.execute(text("UPDATE alembic_version SET version_num = 'ffffffffffff'"))
    moteur.dispose()
    assert main(["--db", db, "--langue", "en", "--acteur", "demo", "api", "--ecriture"]) == 1
    assert "newer version of tableau" in capsys.readouterr().err


def test_cli_refus_sans_bilan_vide(tmp_path, capsys):
    """Un refus sans constat ne se termine plus par « 0 erreur(s), 0 avertissement(s), 0 info(s) »."""
    db = f"sqlite:///{tmp_path / 'r.db'}"
    assert main(["--db", db, "db", "migrer"]) == 0
    assert main(["--db", db, "--acteur", "moi", "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert main(["--db", db, "--acteur", "moi", "projet", "creer", "demo", "P1", "Projet un"]) == 0
    capsys.readouterr()
    assert main(["--db", db, "--acteur", "moi", "structure", "ajouter", "demo", "P2", "=A1"]) == 1
    sortie = capsys.readouterr()
    assert "refusé" in sortie.err and "0 erreur(s)" not in sortie.out + sortie.err


def test_cli_chaque_sous_commande_a_une_aide():
    """`tableau --help` et `tableau <commande> --help` décrivent chaque sous-commande."""
    import argparse

    def sans_aide(parseur, chemin):
        for action in parseur._actions:
            if isinstance(action, argparse._SubParsersAction):
                aides = {a.dest for a in action._choices_actions}
                for nom, sous in action.choices.items():
                    if nom not in aides:
                        yield f"{chemin} {nom}".strip()
                    yield from sans_aide(sous, f"{chemin} {nom}")

    assert list(sans_aide(construire_parseur(), "")) == []


# --- éditeur (pas de moteur JavaScript dans les tests : vérification du source servi) ----------------------

EDITEUR = PROFIL_DEMO.parents[1] / "src" / "tableau" / "editeur"


def _source(nom: str) -> str:
    return (EDITEUR / nom).read_text(encoding="utf-8")


def test_editeur_changer_de_langue_redessine_tout():
    """Changer de langue redessine panneaux, navigateurs et page (avant : textes restés en français en DE)."""
    js = _source("editeur.js")
    # Le choix de la langue est une action du registre (Affichage › Langue), plus la liste du bandeau `#langue`.
    gestion = js[js.index("function changerLangue("):]
    gestion = gestion[:gestion.index("\n}\n")]
    assert "recharger()" in gestion


def test_editeur_boite_d_automate_sans_points_libres_demandes():
    """La boîte d'un automate porte les points de sa carte : pas de demande de points libres."""
    js = _source("editeur.js")
    fonction = js[js.index("function demanderPointsLibres"):]
    assert '"boite_automate"' in fonction[:fonction.index("}")]
    assert js.count("demanderPointsLibres(") == 3  # définition, outil Boîte noire, glisser-déposer


def test_editeur_outil_armoire():
    """L'armoire (objet d'implantation, porte et vues de côté) se pose depuis l'éditeur, comme la plaque."""
    js = _source("editeur.js")
    # Barre d'outils construite depuis le registre (refonte, étape 3) : l'outil Armoire sur les pages d'implantation.
    assert 'outil_armoire: outilImplantation("armoire")' in js and '"outil_armoire", "outil_plaque"' in js
    assert '"armoire", "plaque"' in js and 'case "armoire":' in js
    for cle in ("aide_armoire", "article_armoire"):
        assert js.count(f"{cle}:") == 3  # français, allemand et anglais


def test_editeur_navigateur_des_potentiels_modifie_la_tension():
    """La colonne Tension du navigateur des potentiels se modifie comme les autres (l'API l'accepte)."""
    js = _source("editeur.js")
    fonction = js[js.index("async function modifierPotentiel"):]
    assert "tension: p.tension" in fonction[:fonction.index("\n}\n")]
    champs = js[js.index("function champsPotentiel"):]
    assert '{ nom: "tension", libelle: t("pot_tension")' in champs[:champs.index("\n}\n")]


def test_editeur_pose_d_un_potentiel_memes_champs_qu_en_modification():
    """Défaut : à la pose (touche P), la fenêtre n'avait ni couleur ni section (`"couleur" in v` faux pour une
    nouvelle définition) ; elle montre maintenant les mêmes champs qu'en modification, et les envoie à l'API."""
    import json
    import shutil
    import subprocess

    if shutil.which("node") is None:
        pytest.skip("node absent")
    js = _source("editeur.js")
    debut = js.index("function champsPotentiel")
    textes = js[js.index("const T = {"):js.index("\n};\n", js.index("const T = {")) + 3]
    code = (textes + js[debut:js.index("\n}\n", debut) + 3]
            + js[js.index("const ROLES_POTENTIEL"):js.index("function cibleObjet")]
            + """let langue = "fr";
const t = (c) => T[langue][c] ?? c;
const r = { pose: champsPotentiel(), modification: champsPotentiel({ couleur: "BU", section: 1.5 }, "pot_type") };
for (const k of ["pose", "modification"]) r[k] = r[k].map((c) => [c.nom, c.valeur ?? null, c.codes ?? null]);
const codes = couleursNommees();
r.affiche = ["RD", "gnye", "RDWH", ""].map((x) => libelleDeCode(codes, x));
r.saisi = ["Rouge", "vert-jaune", "bu", "RDWH", ""].map((x) => codeDeLibelle(codes, x));
r.noms = Object.fromEntries(["fr", "de", "en"].map((l) => { langue = l; return [l, couleursNommees().map((o) => o.libelle)]; }));
console.log(JSON.stringify(r));""")
    sortie = subprocess.run(["node"], input=code, capture_output=True, text=True, timeout=30)
    assert sortie.returncode == 0, sortie.stderr
    r = json.loads(sortie.stdout)
    noms = ["nom", "tension", "nature", "role", "couleur", "section"]
    assert [c[0] for c in r["pose"]] == [c[0] for c in r["modification"]] == noms
    modification = {c[0]: c for c in r["modification"]}
    assert modification["couleur"][1] == "BU" and modification["section"][1] == 1.5
    # Couleur : on voit et on choisit le nom, le code IEC 60757 est enregistré ; un texte hors liste reste tel quel.
    assert {"valeur": "GNYE", "libelle": "Vert-jaune"} in modification["couleur"][2]
    assert r["affiche"] == ["Rouge", "Vert-jaune", "RDWH", ""]
    assert r["saisi"] == ["RD", "GNYE", "BU", "RDWH", ""]
    assert r["noms"]["fr"][:3] == ["Noir", "Brun", "Rouge"] and r["noms"]["de"][2] == "Rot" and r["noms"]["en"][-1] == "Green-yellow"
    assert all(not n.startswith("couleur_") for l in r["noms"].values() for n in l)
    outil = js[js.index('case "potentiel": {'):js.index('case "definition_liaison": {')]
    assert "couleur: v.couleur.toUpperCase() || null" in outil and "section: v.section || null" in outil
    liaison = js[js.index('case "definition_liaison": {'):js.index('case "reprise": {')]
    assert 'codes: couleursNommees()' in liaison and "suggestions: COULEURS" not in js
    saisie = js[js.index("function saisir("):js.index("async function saisirDecoupe")]
    assert "codeDeLibelle(c.codes" in saisie and "libelleDeCode(c.codes" in saisie


def test_editeur_erreur_serveur_sans_detail():
    """Réponse 500 sans `detail` (« Internal Server Error ») : message traduit qui renvoie au journal du serveur ;
    un `detail` JSON de l'API est gardé tel quel."""
    from .test_ui_contextuels_accueil import NODE, _fonction, _js, _node

    if NODE is None:
        pytest.skip("node absent")
    js = _js()
    textes = js[js.index("const T = {"):js.index("\n};\n", js.index("const T = {")) + 3]
    script = textes + "\nconst etat = { langue: 'de' };\n" + js[js.index("const t = "):].split("\n", 1)[0] + "\n" \
        + _fonction(js, "detailErreur") + """
const r500 = { status: 500, statusText: "Internal Server Error" };
console.log(JSON.stringify([detailErreur(r500, {}), detailErreur(r500, { detail: "Seite gesperrt" }),
                            detailErreur({ status: 404, statusText: "Not Found" }, {})]));
"""
    sans, avec, introuvable = _node(script)
    assert "Internal Server Error" not in sans and "Serverprotokoll" in sans and "500" in sans
    assert avec == "Seite gesperrt" and introuvable == "Not Found"
