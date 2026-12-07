"""Exporteurs enfichables pilotés par les gabarits d'export du standard (`GabaritExport`).

Un **exporteur** écrit un format (`xlsx`, `csv`) à partir d'un gabarit et d'un
**contexte** : un dictionnaire de racines (`projet`, `armoire`…) et de collections
(`lignes`, `revisions`…), fourni par une source (voir `tableau.exports.sources`).
Chaque colonne, cellule ou nom est une expression sûre (`expressions.evaluer_valeur`).

Un module externe ajoute un format par `declarer_exporteur`, ou par le point
d'entrée `tableau.exporteurs` de son paquet (nom = format, valeur = classe).
"""

from __future__ import annotations

import csv
import io
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import date, datetime
from importlib.metadata import entry_points
from pathlib import Path
from typing import Any, Protocol

from tableau.expressions import ErreurExpression, evaluer_valeur
from tableau.standard.schema import FeuilleExport, GabaritExport, TableauExport


class ErreurExport(ValueError):
    pass


def decimal_de(contexte: Mapping[str, Any]) -> str:
    """Séparateur décimal de la sortie : celui de la langue du projet (`projet.langue` du contexte), virgule en
    français et en allemand, point en anglais, comme EPLAN écrit les propriétés numériques selon la langue."""
    from tableau.constats import SEPARATEUR_DECIMAL

    projet = contexte.get("projet")
    langue = projet.get("langue") if isinstance(projet, Mapping) else None
    return SEPARATEUR_DECIMAL.get(langue or "", ".")


def valeur(source: str | None, texte: str | None, contexte: Mapping[str, Any], ou: str) -> Any:
    if texte is not None:
        return texte
    if source is None:
        return None
    try:
        return evaluer_valeur(source, contexte, decimal=decimal_de(contexte))
    except ErreurExpression as exc:
        raise ErreurExport(f"{ou} : {exc}") from exc


@dataclass(frozen=True)
class TableauCalcule:
    source: str
    origine: str
    entetes: list[str] | None
    lignes: list[list[Any]]
    colonnes: list[Any]
    entete_gras: bool = True


@dataclass(frozen=True)
class FeuilleCalculee:
    nom: str
    cellules: list[tuple[Any, Any]]
    """(définition de cellule, valeur calculée)."""
    tableau: TableauCalcule | None
    paysage: bool = False
    decimal: str = "."
    """Séparateur décimal de la langue de la sortie, pour les nombres écrits en texte (csv, listes)."""


def calculer_tableau(t: TableauExport, contexte: Mapping[str, Any]) -> TableauCalcule:
    collection = contexte.get(t.source)
    if collection is None:
        raise ErreurExport(f"collection {t.source!r} absente du contexte")
    lignes = []
    for i, element in enumerate(collection, 1):
        ctx = {**contexte, "ligne": element}
        if t.filtre and not valeur(t.filtre, None, ctx, f"filtre, élément {i}"):
            continue
        lignes.append([valeur(c.valeur, c.texte, ctx, f"colonne {c.entete!r}, élément {i}") for c in t.colonnes])
    return TableauCalcule(t.source, t.origine, [c.entete for c in t.colonnes] if t.entete else None, lignes, list(t.colonnes), t.entete_gras)


_INTERDITS_FEUILLE = re.compile(r"[\[\]:*?/\\]")


def calculer_feuilles(g: GabaritExport, contexte: Mapping[str, Any]) -> list[FeuilleCalculee]:
    feuilles = []
    for i, f in enumerate(g.feuilles, 1):
        nom = f.nom if f.nom_valeur is None else valeur(f.nom_valeur, None, contexte, f"feuille {i}, nom")
        nom = _INTERDITS_FEUILLE.sub("-", str(nom or f"Feuille{i}"))[:31]
        cellules = [(c, valeur(c.valeur, c.texte, contexte, f"feuille {i}, cellule {c.cellule}")) for c in f.cellules]
        tableau = calculer_tableau(f.tableau, contexte) if f.tableau else None
        feuilles.append(FeuilleCalculee(nom, cellules, tableau, f.paysage, decimal_de(contexte)))
    return feuilles


def nom_fichier(g: GabaritExport, contexte: Mapping[str, Any], format_: str) -> str:
    base = valeur(g.nom_fichier, None, contexte, "nom_fichier") if g.nom_fichier else g.code
    base = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', "_", str(base)).strip(" .") or g.code
    return f"{base}.{format_}"


class Exporteur(Protocol):
    format: str

    def ecrire(self, g: GabaritExport, feuilles: list[FeuilleCalculee], sortie: io.BufferedIOBase) -> None: ...


def _nombre_texte(v: Any, decimal: str = ".") -> str:
    if isinstance(v, float):
        return f"{v:g}".replace(".", decimal)
    return str(v)


def _simple(v: Any, decimal: str = ".") -> Any:
    if isinstance(v, (list, tuple)):
        return ", ".join(_nombre_texte(x, decimal) for x in v if x not in (None, ""))
    if isinstance(v, dict):
        return ", ".join(f"{k} {_nombre_texte(x, decimal)}" for k, x in v.items())
    if isinstance(v, bool):
        return "x" if v else ""
    return v


class ExporteurCsv:
    """Le tableau de la collection principale de la source (sinon le premier), en-tête compris.

    Les nombres sont écrits au séparateur décimal de la langue (« 1,5 » en français et en allemand), comme un
    tableur régional les relit ; avec le séparateur de champ `,`, ils gardent le point, pour que la virgule ne
    sépare que les champs."""

    format = "csv"

    def ecrire(self, g: GabaritExport, feuilles: list[FeuilleCalculee], sortie: io.BufferedIOBase) -> None:
        from tableau.exports.sources import SOURCES

        tableaux = [f.tableau for f in feuilles if f.tableau]
        principale = SOURCES[g.type].principale if g.type in SOURCES else None
        tableau = next((t for t in tableaux if t.source == principale), tableaux[0] if tableaux else None)
        if tableau is None:
            raise ErreurExport(f"gabarit {g.code} : aucun tableau à écrire en csv")
        texte = io.StringIO(newline="")
        w = csv.writer(texte, delimiter=g.delimiteur, lineterminator="\r\n")
        decimal = next((f.decimal for f in feuilles if f.tableau is tableau), ".")
        if decimal == g.delimiteur:
            decimal = "."
        if tableau.entetes:
            w.writerow(tableau.entetes)
        for ligne in tableau.lignes:
            w.writerow(["" if v is None else _texte_csv(_simple(v, decimal), decimal) for v in ligne])
        sortie.write(texte.getvalue().encode(g.encodage))


def _texte_csv(v: Any, decimal: str = ".") -> str:
    if isinstance(v, float):
        return f"{v:g}".replace(".", decimal)
    if isinstance(v, (date, datetime)):
        return v.isoformat()
    return str(v)


class ExporteurXlsx:
    """Classeur : les nombres restent des nombres (le tableur les affiche selon ses réglages régionaux) ; seuls les
    textes composés (listes, `texte`, `joindre`) portent le séparateur décimal de la langue."""

    format = "xlsx"

    def ecrire(self, g: GabaritExport, feuilles: list[FeuilleCalculee], sortie: io.BufferedIOBase) -> None:
        try:
            import openpyxl
            from openpyxl.styles import Font
            from openpyxl.utils.cell import (
                column_index_from_string,
                coordinate_from_string,
                get_column_letter,
            )
        except ImportError as exc:  # pragma: no cover
            raise ErreurExport("export xlsx : installer l'extra `tableur` (openpyxl)") from exc
        classeur = openpyxl.Workbook()
        classeur.remove(classeur.active)
        for f in feuilles:
            ws = classeur.create_sheet(f.nom)
            if f.paysage:
                ws.page_setup.orientation = "landscape"
            for definition, v in f.cellules:
                cell = ws[definition.cellule]
                cell.value = _simple(v, f.decimal)
                if definition.gras or definition.taille:
                    cell.font = Font(bold=definition.gras, size=definition.taille)
                if definition.format:
                    cell.number_format = definition.format
                if definition.fusion:
                    ws.merge_cells(definition.fusion)
            if f.tableau is not None:
                t = f.tableau
                lettre, ligne0 = coordinate_from_string(t.origine)
                col0 = column_index_from_string(lettre)
                ligne = ligne0
                if t.entetes:
                    for j, e in enumerate(t.entetes):
                        c = ws.cell(row=ligne, column=col0 + j, value=e)
                        if t.entete_gras:
                            c.font = Font(bold=True)
                    ligne += 1
                for valeurs in t.lignes:
                    for j, v in enumerate(valeurs):
                        c = ws.cell(row=ligne, column=col0 + j, value=_simple(v, f.decimal))
                        if t.colonnes[j].format:
                            c.number_format = t.colonnes[j].format
                    ligne += 1
                for j, col in enumerate(t.colonnes):
                    if col.largeur:
                        ws.column_dimensions[get_column_letter(col0 + j)].width = col.largeur
        classeur.save(sortie)


EXPORTEURS: dict[str, Callable[[], Exporteur]] = {"csv": ExporteurCsv, "xlsx": ExporteurXlsx}
_externes_charges = False


def declarer_exporteur(format_: str, fabrique: Callable[[], Exporteur]) -> None:
    EXPORTEURS[format_] = fabrique


def exporteur(format_: str) -> Exporteur:
    global _externes_charges
    if not _externes_charges:
        for ep in entry_points(group="tableau.exporteurs"):
            EXPORTEURS.setdefault(ep.name, ep.load())
        _externes_charges = True
    if format_ not in EXPORTEURS:
        raise ErreurExport(f"format {format_!r} sans exporteur (connus : {sorted(EXPORTEURS)})")
    return EXPORTEURS[format_]()


def exporter(g: GabaritExport, contexte: Mapping[str, Any], format_: str | None = None) -> tuple[str, bytes]:
    """Calcule et écrit l'export. Retourne (nom de fichier, contenu)."""
    format_ = format_ or g.formats[0]
    if format_ not in g.formats:
        raise ErreurExport(f"gabarit {g.code} : format {format_!r} non prévu ({g.formats})")
    feuilles = calculer_feuilles(g, contexte)
    tampon = io.BytesIO()
    exporteur(format_).ecrire(g, feuilles, tampon)
    return nom_fichier(g, contexte, format_), tampon.getvalue()


def ecrire(g: GabaritExport, contexte: Mapping[str, Any], dossier: str | Path, format_: str | None = None) -> Path:
    nom, contenu = exporter(g, contexte, format_)
    chemin = Path(dossier) / nom
    chemin.write_bytes(contenu)
    return chemin


__all__ = ["EXPORTEURS", "ErreurExport", "FeuilleExport", "declarer_exporteur", "ecrire", "exporter", "exporteur"]
