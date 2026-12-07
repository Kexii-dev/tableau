"""Aide de la ligne de commande (`--help`) dans la langue de l'interface, comme les dialogues d'EPLAN : la langue est
celle des messages (`--langue`, lu avant la construction du parseur, sinon `LANG`, sinon le français).

Les textes d'aide sont écrits en français dans le code (`help=` des options, des commandes) ; leurs traductions sont au
catalogue (`textes_controles/<langue>.yaml`) sous une clé tirée de leur place dans l'arbre des commandes (`aides`) :
`aide.<commande>…` pour une commande, `aide.<commande>….-<option>` pour une option (sa destination), `aide._description`
pour la description du programme. Le catalogue français reprend le texte du code (un test vérifie qu'ils restent
égaux). Les textes propres à argparse (« usage: », « options », erreurs de saisie) passent par son `gettext`
(`installer`), traduits au catalogue sous `aide.argparse.*`."""

from __future__ import annotations

import argparse
from collections.abc import Iterator, Sequence

from tableau.constats import LANGUES, catalogue

ARGPARSE = {
    "aide.argparse.usage": "usage: ",
    "aide.argparse.titre": "%(heading)s:",
    "aide.argparse.positionnels": "positional arguments",
    "aide.argparse.options": "options",
    "aide.argparse.aide": "show this help message and exit",
    "aide.argparse.sous_commandes": "subcommands",
    "aide.argparse.defaut": " (default: %(default)s)",
    "aide.argparse.argument": "argument %(argument_name)s: %(message)s",
    "aide.argparse.non_reconnus": "unrecognized arguments: %s",
    "aide.argparse.requis": "the following arguments are required: %s",
    "aide.argparse.un_requis": "one of the arguments %s is required",
    "aide.argparse.un_argument": "expected one argument",
    "aide.argparse.au_plus_un": "expected at most one argument",
    "aide.argparse.au_moins_un": "expected at least one argument",
    "aide.argparse.valeur": "invalid %(type)s value: %(value)r",
    "aide.argparse.choix": "invalid choice: %(value)r (choose from %(choices)s)",
    "aide.argparse.erreur": "%(prog)s: error: %(message)s\n",
    "aide.argparse.ambigue": "ambiguous option: %(option)s could match %(matches)s",
    "aide.argparse.interdit": "not allowed with argument %s",
}
"""Textes d'argparse (Python 3.12 à 3.14) traduits : clé du catalogue → texte anglais d'argparse."""


def langue_aide(argv: Sequence[str] | None, defaut: str) -> str:
    """Langue de l'aide : `--langue X` (ou `--langue=X`) de la ligne de commande, lue avant la construction du parseur ;
    sinon `defaut` (celle des messages)."""
    argv = list(argv or [])
    for i, a in enumerate(argv):
        if a == "--":
            break
        valeur = argv[i + 1] if a == "--langue" and i + 1 < len(argv) else a.partition("=")[2] if a.startswith("--langue=") else None
        if valeur in LANGUES:
            return valeur
    return defaut


def installer(langue: str) -> None:
    """Textes propres à argparse dans la langue (son `gettext`), avant la construction du parseur : les titres des
    groupes et l'option `-h` y sont écrits à la création."""
    textes = catalogue(langue)
    vers = {anglais: textes.get(cle) or anglais for cle, anglais in ARGPARSE.items()}
    argparse._ = lambda texte: vers.get(texte, texte)  # type: ignore[attr-defined]


def aides(parseur: argparse.ArgumentParser, chemin: tuple[str, ...] = ()) -> Iterator[tuple[str, object, str]]:
    """Textes d'aide de l'arbre des commandes : (clé du catalogue, objet qui le porte, attribut)."""
    if parseur.description:
        yield ".".join(("aide", *chemin, "_description")), parseur, "description"
    for a in parseur._actions:
        if isinstance(a, argparse._SubParsersAction):
            par_nom = {c.dest: c for c in a._choices_actions}
            for nom, sous in a.choices.items():
                if nom in par_nom and par_nom[nom].help:
                    yield ".".join(("aide", *chemin, nom)), par_nom[nom], "help"
                yield from aides(sous, (*chemin, nom))
        elif a.help and a.help != argparse.SUPPRESS and not isinstance(a, argparse._HelpAction):
            yield ".".join(("aide", *chemin, "-" + a.dest)), a, "help"


def traduire_parseur(parseur: argparse.ArgumentParser, langue: str) -> argparse.ArgumentParser:
    """Les textes d'aide du parseur dans la langue (le français du code s'il manque une traduction)."""
    if langue == "fr":
        return parseur
    textes = catalogue(langue)
    for cle, objet, attribut in aides(parseur):
        if textes.get(cle):
            setattr(objet, attribut, textes[cle])
    return parseur


__all__ = ["ARGPARSE", "aides", "installer", "langue_aide", "traduire_parseur"]
