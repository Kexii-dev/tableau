"""Sorties propres à chaque commande de la ligne de commande en français, allemand et anglais (restes, lot 5) :
catalogue `cli.*` des textes (`src/tableau/textes_controles`), mêmes clés et mêmes paramètres dans les trois langues,
aucune chaîne française littérale dans un `print` des modules de la ligne de commande, nombres au séparateur décimal
de la langue ; le français reste la langue par défaut."""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

from tableau.cli import main
from tableau.constats import LANGUES, catalogue, champs, msg
from tableau.db.base import ouvrir_session

from .test_messages import _preparer

SOURCES = Path(__file__).resolve().parent.parent / "src" / "tableau"
FICHIERS_CLI = ("cli.py", "cli_acces.py", "cli_projets.py")

APPELS_SORTIE = {"print", "SystemExit", "ValueError"}
"""Appels dont le texte s'affiche à l'utilisateur de la ligne de commande (sortie, code de sortie, refus)."""
CLES = {"msg", "tr"}
"""Fonctions dont le premier argument est la clé d'un texte du catalogue (pas un texte affiché)."""
FONCTIONS_DONNEES = {"getattr", "hasattr", "isinstance"}
"""Fonctions dont les arguments littéraux sont des noms d'attributs, pas des textes affichés."""
CLE_CATALOGUE = re.compile(r"^[a-z_0-9]+(\.[a-z_0-9]+)+\.?$")
METHODES_DONNEES = {"get", "replace", "startswith", "strftime", "removesuffix", "split", "partition", "setdefault"}
"""Méthodes dont les arguments littéraux sont des clés de données ou des formats, pas des textes affichés."""
MOT = re.compile(r"[A-Za-zÀ-ÿ]{2,}")
UNITES_SIGLES = {"mm", "CPU", "PE"}
"""Mots identiques dans les trois langues (unités, sigles) : un littéral fait de ces seuls mots ne se traduit pas."""


def _a_traduire(texte: str) -> bool:
    return bool(set(MOT.findall(texte)) - UNITES_SIGLES)

LISTE_BLANCHE = {
    # Fichier, fonction, texte : cas légitimes d'un littéral à lettres dans une sortie (données, codes, adresses).
    ("cli_projets.py", "cmd_implantation_regler", "face"),  # code de la vue par défaut (`implantation regler --vue face`)
    ("cli_projets.py", "cmd_api", "http://"),  # adresse de l'éditeur
    ("cli_projets.py", "cmd_api", "/editeur/"),
}


def _sorties_litterales() -> list[tuple[str, str, int, str]]:
    """(fichier, fonction, ligne, texte) de chaque littéral à lettres dans un appel de sortie des modules de la ligne
    de commande, hors clés du catalogue, clés de données et formats."""
    trouves = []
    for nom in FICHIERS_CLI:
        arbre = ast.parse((SOURCES / nom).read_text(encoding="utf-8"))
        ignores: set[int] = set()
        fonction_de: dict[int, str] = {}
        for f in ast.walk(arbre):
            if isinstance(f, ast.FunctionDef):
                for n in ast.walk(f):
                    fonction_de.setdefault(id(n), f.name)
        for n in ast.walk(arbre):
            if isinstance(n, ast.Call):
                if isinstance(n.func, ast.Name) and n.func.id in CLES and n.args:
                    ignores.update(id(x) for x in ast.walk(n.args[0]))
                if isinstance(n.func, ast.Name) and n.func.id in FONCTIONS_DONNEES:
                    ignores.update(id(a) for a in n.args)
                if isinstance(n.func, ast.Attribute) and n.func.attr in METHODES_DONNEES:
                    ignores.update(id(a) for a in n.args)
            elif isinstance(n, ast.Subscript):
                ignores.update(id(x) for x in ast.walk(n.slice))
            elif isinstance(n, ast.FormattedValue) and n.format_spec is not None:
                ignores.update(id(x) for x in ast.walk(n.format_spec))
            elif isinstance(n, ast.Compare):  # `b.usage == "referencant"` : code comparé
                ignores.update(id(x) for x in n.comparators)
            elif isinstance(n, (ast.Tuple, ast.List)):  # `for cle, titre in (("repris", msg(…)), …)` : clés des données
                ignores.update(id(x) for x in n.elts if isinstance(x, ast.Constant))
            elif isinstance(n, ast.Dict):
                ignores.update(id(x) for x in n.keys if x is not None)
        for n in ast.walk(arbre):
            if not (isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in APPELS_SORTIE):
                continue
            for a in [*n.args, *(k.value for k in n.keywords)]:
                for c in ast.walk(a):
                    if isinstance(c, ast.Constant) and isinstance(c.value, str) and id(c) not in ignores \
                            and _a_traduire(c.value) and not CLE_CATALOGUE.match(c.value):
                        trouves.append((nom, fonction_de.get(id(n), "?"), c.lineno, c.value))
    return trouves


def test_aucune_sortie_francaise_litterale_dans_la_ligne_de_commande():
    restes = [t for t in _sorties_litterales() if (t[0], t[1], t[3]) not in LISTE_BLANCHE]
    assert not restes, "textes à passer par le catalogue (`tr(\"cli.…\")`) :\n" + "\n".join(
        f"  {f}:{ligne} [{fn}] {texte!r}" for f, fn, ligne, texte in restes)


def test_liste_blanche_a_jour():
    """Chaque entrée de la liste blanche sert encore (pas de passe-droit oublié)."""
    vus = {(f, fn, texte) for f, fn, _, texte in _sorties_litterales()}
    assert not {x for x in LISTE_BLANCHE if x[2]} - vus


def test_catalogues_memes_cles_et_memes_parametres():
    fr = catalogue("fr")
    cles_cli = {k for k in fr if k.startswith("cli.")}
    assert len(cles_cli) > 500
    for langue in LANGUES:
        textes = catalogue(langue)
        assert set(textes) == set(fr), f"{langue} : clés manquantes ou en trop"
        for k, texte in textes.items():
            assert champs(texte) == champs(fr[k]), f"{langue} : paramètres de {k}"
    for langue in ("de", "en"):
        for k in cles_cli:
            texte = catalogue(langue)[k]
            assert "ß" not in texte, f"{langue} : « ß » dans {k}"
            assert not re.search(r"\s:(?!:)", texte), f"{langue} : espace avant « : » dans {k} : {texte!r}"


def test_textes_cli_se_composent_dans_chaque_langue():
    """Chaque texte `cli.*` se compose avec des paramètres quelconques (gabarit valide dans les trois langues)."""
    for k, texte in catalogue("fr").items():
        if not k.startswith("cli."):
            continue
        valeurs = {c: 1.5 if any(s in texte for s in (f"{{{c}:g}}", f"{{{c}:.2f}}")) else "x" for c in champs(texte)}
        for langue in LANGUES:
            assert msg(k, **valeurs).texte(langue)


@pytest.fixture
def base_cli(fabrique, url_base):
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "ancien") as s:
        _preparer(s)
        s.commit()
    return url


def test_sorties_des_commandes_dans_la_langue_demandee(base_cli, capsys, monkeypatch):
    monkeypatch.delenv("LANG", raising=False)
    db = ["--db", base_cli]
    assert main([*db, "projet", "montrer", "demo", "P1"]) == 0
    fr = capsys.readouterr().out
    assert fr.startswith("projet P1 « ")  # français par défaut
    assert main([*db, "--langue", "de", "projet", "montrer", "demo", "P1"]) == 0
    de = capsys.readouterr().out
    assert de.startswith("Projekt P1 «") and "(Standard " in de and "Sprache " in de
    assert main([*db, "--langue", "en", "projet", "montrer", "demo", "P1"]) == 0
    assert capsys.readouterr().out.startswith('project P1 "')
    monkeypatch.setenv("LANG", "de_CH.UTF-8")  # langue de l'environnement, comme les messages du contrôle
    assert main([*db, "projet", "lister", "demo"]) == 0
    assert "Betriebsmittel, Revision" in capsys.readouterr().out
    monkeypatch.delenv("LANG")
    assert main([*db, "regles", "lister", "--domaine", "reperage"]) == 0
    assert "règle(s) sur" in capsys.readouterr().out
    assert main([*db, "--langue", "en", "regles", "lister", "--domaine", "reperage"]) == 0
    sortie = capsys.readouterr().out
    assert sortie.startswith("reperage:") and "rule(s)" in sortie
    assert main([*db, "--langue", "de", "droit", "lister", "--domaine", "projet"]) == 0
    assert "Recht(en)" in capsys.readouterr().out


def test_nombres_au_separateur_decimal_de_la_langue():
    assert msg("cli.biblio.step.modele", chemin="m.stp", sommets=8, triangles=12, x=12.5, y=10, z=2.25).texte("fr") \
        == "m.stp : 8 sommets, 12 triangles, boîte 12,5 × 10 × 2,25 mm"
    assert msg("cli.biblio.step.modele", chemin="m.stp", sommets=8, triangles=12, x=12.5, y=10, z=2.25).texte("en") \
        == "m.stp: 8 vertices, 12 triangles, box 12.5 × 10 × 2.25 mm"
    assert msg("cli.implantation.router.bilan", routes=3, non_routables=0, m=1.5).texte("de") \
        == " — 3 Draht/Drähte geroutet, 0 nicht routbar, 1,50 m"
