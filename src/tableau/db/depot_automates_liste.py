"""Liste d'affectation des automates, comme le dialogue « Adressen / Zuordnungslisten » d'EPLAN (lot B7) :
formats d'échange avec le logiciel d'automate, mnémoniques automatiques par suivi des cibles, points automate
raccordés à un appareil, déplacement des entrées-sorties vers d'autres points physiques.

- **Formats de la liste d'affectation** (EPLAN : SDF, SEQ, ASC de STEP 7, XLSX) : `exporter_liste` écrit la liste
  d'une station (d'une CPU) en `sdf`, `seq`, `asc` ou `csv` ; `lire_liste` relit ces formats (et le csv), les
  lignes allant ensuite à `importer_mnemoniques` (rapprochement par adresse, rapport appliqué / ignoré / conflit),
  ce qui fait la **synchronisation** d'EPLAN : exporter, compléter dans le logiciel d'automate, réimporter. Le
  XLSX reste celui des gabarits d'export (`liste-affectation`). Décisions (les formats de STEP 7 ne sont pas
  publiés ; ce qui suit est le format observé des fichiers de STEP 7 V5) :
  - SDF : champs entre guillemets séparés par des virgules, complétés à 24 (mnémonique), 12 (adresse),
    10 (type de données) et 80 caractères (commentaire), CRLF ;
  - SEQ : `126,` puis adresse, mnémonique, type de données et commentaire séparés par des tabulations ;
  - ASC : `126,` puis les mêmes champs que SDF en colonnes fixes (24, 12, 10, 80), page de codes OEM 852 comme
    le dit EPLAN ;
  - l'adresse s'écrit à la façon de STEP 7, opérande et numéro séparés d'une espace (`%I0.0` → `I 0.0`) ; à la
    relecture, les espaces et le `%` sont ignorés pour le rapprochement ;
  - les sauts de ligne des textes de fonction sont remplacés par une espace à l'export (comme EPLAN), et la
    relecture reconnaît les champs à leur forme (adresse, type de données), quel que soit leur ordre.
- **Mnémoniques automatiques** (EPLAN : « Symbolische Adresse automatisch » par suivi des cibles) :
  `mnemoniques_automatiques` suit, depuis chaque point d'entrée-sortie, les connexions du schéma à travers les
  bornes et les fiches (le potentiel du point) jusqu'au premier appareil qui n'est ni une borne, ni une fiche, ni
  un automate (le capteur d'une entrée, l'actionneur d'une sortie, dans l'ordre de lecture du schéma) et écrit
  son repère mis en forme (`FORMAT_MNEMONIQUE`). Un point sans cible, ou dont le mnémonique serait en double dans
  sa station (sa CPU), est signalé sans être écrit ; un mnémonique déjà saisi n'est remplacé qu'avec `remplacer`.
  Décision : tableau n'a pas la logique de point de connexion (capteur / actionneur) d'EPLAN ; la première cible
  dans l'ordre de lecture tient lieu de « Zielverfolgung (SPS) zu ».
- **Point automate raccordé** (EPLAN : propriété « Angeschlossener SPS-Anschluss » des formulaires) :
  `points_raccordes` donne, pour chaque appareil, les points automate auxquels il est raccordé par ce même
  suivi (collection `appareils` des rapports : `point_automate`, `adresse_automate`, `mnemonique_automate`,
  `texte_automate`).
- **Déplacer des entrées-sorties** (EPLAN : « SPS-Ein-/Ausgänge verschieben ») : `deplacer_points` échange les
  données de fonction (mnémonique, texte de fonction) et les représentations du schéma (symbole placé, point
  de la boîte d'automate) de deux points de même type de signal et de même nombre de pôles, de la même carte ou
  d'une autre ; l'adresse, la désignation et la voie restent au point physique, et la vue d'ensemble automate
  garde ses points (elle montre la carte). Un point libre (sans données ni représentation) est une place libre.
  Mode voie (EPLAN : « kanalorientiert ») : tous les points de la voie du point source vont aux points de la voie
  cible, dans l'ordre, s'ils sont aussi nombreux et de mêmes types.
"""

from __future__ import annotations

import base64
import csv
import io
import re
import uuid
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from sqlalchemy.orm import Session

from tableau.constats import msg
from tableau.db.depot import ErreurDepot
from tableau.db.depot_automates import (
    TYPES_DONNEES,
    _lignes_csv,
    cartes,
    domaines_adresse,
    est_point_automate,
    est_vue_ensemble,
    importer_mnemoniques,
    points_automate_de,
    signal,
)
from tableau.db.projets import TYPES_BROCHE, TYPES_POINT_AUTOMATE, TYPES_POINT_AUTOMATE_SANS_ADRESSE, Appareil, Fonction, Projet

FORMATS_LISTE = ("sdf", "seq", "asc", "csv")
"""Formats de la liste d'affectation (export et import)."""
FORMATS_IMPORT = (*FORMATS_LISTE, "xlsx")
"""Formats relus ; le XLSX s'écrit par le gabarit d'export `liste-affectation`."""
LARGEURS = (24, 12, 10, 80)
"""Largeurs des champs SDF et ASC : mnémonique, adresse, type de données, commentaire."""
CODAGES = {"asc": "cp852", "sdf": "cp1252", "seq": "cp1252", "csv": "utf-8-sig"}
TYPES_STEP7 = frozenset({"BOOL", "BYTE", "WORD", "DWORD", "INT", "DINT", "REAL", "CHAR", "TIME", "S5TIME", "DATE", "TOD",
                         "COUNTER", "TIMER", "LREAL", "SINT", "USINT", "UINT", "UDINT", "LINT", "ULINT", "LWORD", "STRING"})
_ADRESSE = re.compile(r"^%?[A-Za-z]{1,3}\s*\d+(\.\d+)?$")
FORMAT_MNEMONIQUE = "{nom}"
"""Format par défaut du mnémonique automatique. Jetons : `{nom}` (identifiant de la cible sans ses signes de
préfixe : `B1`), `{identifiant}` (`-B1`), `{repere}` (repère complet), `{point}` (désignation du point automate),
`{adresse}`, `{carte}` (identifiant de la carte, sans préfixe)."""
_SIGNES = re.compile(r"^[-=+#&/:.\s]+")
_INTERDITS = re.compile(r"[^0-9A-Za-z_]+")
TRAVERSES = ("borne", "boite_automate", *TYPES_BROCHE, *TYPES_POINT_AUTOMATE)
"""Fonctions que le suivi des cibles traverse ou ignore : bornes, broches de fiche, automates."""


# --- adresse au format STEP 7 -----------------------------------------------------------------------------


def adresse_step7(adresse: str) -> str:
    """`%I0.0` → `I 0.0`, `%IW2` → `IW 2`, `EW8` → `EW 8` (opérande, espace, numéro)."""
    t = adresse.strip().lstrip("%")
    m = re.match(r"^([A-Za-z]+)\s*(.*)$", t)
    return f"{m.group(1)} {m.group(2)}".strip() if m else t


# --- export ------------------------------------------------------------------------------------------------


def lignes_liste(projet: Projet, station: str | None = None, cpu: str | None = None) -> list[dict[str, Any]]:
    """Lignes de la liste d'affectation : points d'entrée-sortie adressés (ni alimentation ni bus) des cartes de la
    station (de la CPU `cpu` si donnée), dans l'ordre de la structure de l'automate."""
    from tableau.db.depot_automates import a_supprimer
    from tableau.db.nomenclature import texte_langue

    out = []
    for carte in cartes(projet, station):
        if cpu and not any(c == cpu for _, c in domaines_adresse(carte)):
            continue
        for f in points_automate_de(carte):
            if f.type in TYPES_POINT_AUTOMATE_SANS_ADRESSE or not f.adresse:
                continue
            texte = texte_langue(f.libelle, projet.langue) or ""
            out.append({"point": f.repere, "adresse": f.adresse, "mnemonique": f.mnemonique or "",
                        "type_donnees": TYPES_DONNEES.get(signal(f) or "", ""), "texte": " ".join(texte.split()),
                        "a_supprimer": a_supprimer(f) or a_supprimer(carte)})
    return out


def exporter_liste(projet: Projet, format: str = "sdf", station: str | None = None, cpu: str | None = None) -> bytes:
    """Liste d'affectation dans le format du logiciel d'automate (`FORMATS_LISTE`)."""
    if format not in FORMATS_LISTE:
        raise ErreurDepot(msg("refus.automates_liste.format", format=format, liste=", ".join(FORMATS_LISTE)))
    lignes = lignes_liste(projet, station, cpu)
    if format == "csv":
        tampon = io.StringIO()
        w = csv.writer(tampon, delimiter=";", lineterminator="\r\n")
        w.writerow(["Adresse", "Mnémonique", "Type de données", "Texte de fonction"])
        for l in lignes:
            w.writerow([l["adresse"], l["mnemonique"], l["type_donnees"], l["texte"]])
        return tampon.getvalue().encode(CODAGES["csv"])
    out = []
    for l in lignes:
        champs = [l["mnemonique"], adresse_step7(l["adresse"]), l["type_donnees"], l["texte"]]
        champs = [c.replace('"', "'")[:n] for c, n in zip(champs, LARGEURS, strict=True)]
        if format == "sdf":
            out.append(",".join(f'"{c:<{n}}"' for c, n in zip(champs, LARGEURS, strict=True)))
        elif format == "seq":
            out.append("126," + "\t".join([champs[1], champs[0], champs[2], champs[3]]))
        else:  # asc : colonnes fixes
            out.append("126," + "".join(f"{c:<{n}}" for c, n in zip(champs, LARGEURS, strict=True)))
    return "".join(x + "\r\n" for x in out).encode(CODAGES[format], errors="replace")


# --- import ------------------------------------------------------------------------------------------------


def format_de(nom: str | None, contenu: bytes | str) -> str:
    """Format d'une liste : extension du fichier, sinon deviné du contenu."""
    ext = (nom or "").rsplit(".", 1)[-1].lower() if nom and "." in nom else ""
    if ext in FORMATS_IMPORT:
        return ext
    if isinstance(contenu, bytes) and contenu.startswith(b"PK"):
        return "xlsx"
    texte = contenu.decode("latin-1") if isinstance(contenu, bytes) else contenu
    premiere = next((l for l in texte.splitlines() if l.strip()), "")
    if premiere.startswith("126,"):
        return "seq" if "\t" in premiere else "asc"
    if premiere.startswith('"') and '","' in premiere:
        return "sdf"
    return "csv"


def _ranger(champs: Sequence[str]) -> dict[str, str]:
    """Champs d'une ligne SDF ou SEQ → `{adresse, mnemonique, texte}` : l'adresse et le type de données se
    reconnaissent à leur forme, le premier autre champ est le mnémonique, le dernier le commentaire."""
    champs = [c.strip() for c in champs]
    adresse = next((c for c in champs if _ADRESSE.match(c) and c.upper() not in TYPES_STEP7), "")
    reste = [c for c in champs if c is not adresse and c != adresse]
    reste = [c for c in reste if c.upper() not in TYPES_STEP7] if len(reste) > 2 else reste
    if reste and reste[0].upper() in TYPES_STEP7 and len(reste) > 1:
        reste = reste[1:]
    mnemonique = reste[0] if reste else ""
    texte = reste[-1] if len(reste) > 1 else ""
    return {"adresse": adresse, "mnemonique": mnemonique, "texte": texte}


def lire_liste(contenu: bytes | str, format: str | None = None, nom: str | None = None) -> list[dict[str, str]]:
    """Liste d'affectation (SDF, SEQ, ASC, csv ou XLSX : première feuille, en-têtes comme le csv) → lignes
    `{adresse, mnemonique, texte}`."""
    format = format or format_de(nom, contenu)
    if format not in FORMATS_IMPORT:
        raise ErreurDepot(msg("refus.automates_liste.format", format=format, liste=", ".join(FORMATS_IMPORT)))
    if format == "csv":
        return _lignes_csv(contenu)
    if format == "xlsx":
        return _lignes_csv(_xlsx_en_csv(contenu if isinstance(contenu, bytes) else contenu.encode("latin-1")), ";")
    texte = contenu.decode(CODAGES[format], errors="replace") if isinstance(contenu, bytes) else contenu
    lignes = []
    for brute in texte.splitlines():
        if not brute.strip():
            continue
        if format == "sdf":
            champs = next(csv.reader([brute], delimiter=",", quotechar='"'))
            lignes.append(_ranger(champs))
            continue
        corps = brute[4:] if brute.startswith("126,") else brute
        if format == "seq":
            lignes.append(_ranger(corps.split("\t")))
            continue
        champs, debut = [], 0
        for n in LARGEURS:
            champs.append(corps[debut:debut + n])
            debut += n
        lignes.append({"mnemonique": champs[0].strip(), "adresse": champs[1].strip(), "texte": champs[3].strip()})
    return lignes


def _xlsx_en_csv(contenu: bytes) -> str:
    try:
        import openpyxl
    except ImportError:  # pragma: no cover - extra `tableur` absent
        raise ErreurDepot(msg("refus.automates_liste.xlsx")) from None
    try:
        feuille = openpyxl.load_workbook(io.BytesIO(contenu), read_only=True, data_only=True).worksheets[0]
    except Exception:  # noqa: BLE001 - fichier illisible, quelle que soit l'erreur d'openpyxl
        raise ErreurDepot(msg("refus.automates_liste.xlsx_illisible")) from None
    tampon = io.StringIO()
    w = csv.writer(tampon, delimiter=";", lineterminator="\n")
    for ligne in feuille.iter_rows(values_only=True):
        w.writerow(["" if v is None else str(v) for v in ligne])
    return tampon.getvalue()


def importer_liste(session: Session, projet: Projet, contenu: bytes | str, format: str | None = None, nom: str | None = None,
                   station: str | None = None, appliquer: bool = True, remplacer: bool = False,
                   forcer: bool = False) -> dict[str, Any]:
    """Importe (synchronise) une liste d'affectation : les lignes lues (`lire_liste`) sont rapprochées des points
    par leur adresse (`importer_mnemoniques`) ; le rapport dit aussi le format lu."""
    format = format or format_de(nom, contenu)
    lignes = lire_liste(contenu, format, nom)
    rapport = importer_mnemoniques(session, projet, b"", station, appliquer, remplacer, forcer, lignes=lignes)
    return {"format": format, **rapport}


def decoder_base64(texte: str) -> bytes:
    try:
        return base64.b64decode(texte, validate=True)
    except ValueError:
        raise ErreurDepot(msg("refus.automates_liste.base64")) from None


# --- suivi des cibles ----------------------------------------------------------------------------------------


def _index_points(projet: Projet) -> dict[uuid.UUID, Fonction]:
    return {pt.id: f for ap in projet.appareils for f in ap.fonctions for pt in f.points}


def cibles_point(sc, f: Fonction, index: Mapping[uuid.UUID, Fonction] | None = None) -> list[Appareil]:
    """Appareils raccordés au point automate `f` à travers bornes et fiches (son potentiel), dans l'ordre de
    lecture du schéma : ni borne, ni fiche, ni automate."""
    index = index if index is not None else _index_points(f.appareil.projet)
    vus: list[tuple[tuple, Appareil]] = []
    for pt in f.points:
        pot = sc.potentiel_point(pt.id)
        if pot is None:
            continue
        for b in pot.bornes:
            g = index.get(b.id)
            if g is None or g.appareil is f.appareil or g.type in TRAVERSES:
                continue
            vus.append((tuple(b.ordre), g.appareil))
    out: list[Appareil] = []
    for _, ap in sorted(vus, key=lambda x: x[0]):
        if ap not in out:
            out.append(ap)
    return out


def points_raccordes(sc, projet: Projet) -> dict[uuid.UUID, list[Fonction]]:
    """Appareil → points automate d'entrée-sortie auxquels il est raccordé (« Angeschlossener SPS-Anschluss »)."""
    index = _index_points(projet)
    out: dict[uuid.UUID, list[Fonction]] = {}
    for carte in sorted((a for a in projet.appareils if a.id in sc.automates), key=lambda a: a.repere):
        for f in points_automate_de(carte):
            if f.type in TYPES_POINT_AUTOMATE_SANS_ADRESSE:
                continue
            for ap in cibles_point(sc, f, index):
                out.setdefault(ap.id, []).append(f)
    return out


def _sans_prefixe(texte: str | None) -> str:
    return _SIGNES.sub("", texte or "")


JETONS = ("nom", "identifiant", "repere", "point", "adresse", "carte")


def _verifier_format(fmt: str) -> None:
    try:
        fmt.format(**dict.fromkeys(JETONS, ""))
    except (KeyError, IndexError, ValueError):
        raise ErreurDepot(msg("refus.automates_liste.format_mnemonique", fmt=fmt, jetons=", ".join(JETONS))) from None


def mettre_en_forme(fmt: str, cible: Appareil, f: Fonction) -> str:
    """Mnémonique d'après le format (`FORMAT_MNEMONIQUE`) : les caractères hors lettres, chiffres et `_` deviennent `_`."""
    valeurs = {"nom": _sans_prefixe(cible.identifiant), "identifiant": cible.identifiant, "repere": cible.repere,
               "point": f.designation or "", "adresse": (f.adresse or "").lstrip("%"), "carte": _sans_prefixe(f.appareil.identifiant)}
    try:
        texte = fmt.format(**valeurs)
    except (KeyError, IndexError, ValueError):
        raise ErreurDepot(msg("refus.automates_liste.format_mnemonique", fmt=fmt, jetons=", ".join(sorted(valeurs)))) from None
    return _INTERDITS.sub("_", texte).strip("_")


def mnemoniques_automatiques(session: Session, projet: Projet, points: Iterable[Fonction] | None = None,
                             station: str | None = None, format: str = FORMAT_MNEMONIQUE, remplacer: bool = False,
                             appliquer: bool = True) -> dict[str, Any]:
    """Mnémoniques par suivi des cibles (voir l'en-tête). Rapport : `appliques` (point, cible, mnémonique),
    `ignores` (déjà saisi, sans cible, rien à changer) et `conflits` (mnémonique en double) ; `ecrit`."""
    from tableau.db.depot_automates import modifier_point_automate
    from tableau.db.depot_schemas import calculer_schema

    _verifier_format(format)
    sc = calculer_schema(session, projet)
    index = _index_points(projet)
    if points is None:
        liste = [f for c in cartes(projet, station) for f in points_automate_de(c)]
    else:
        liste = list(points)
    liste = [f for f in liste if est_point_automate(f) and f.type not in TYPES_POINT_AUTOMATE_SANS_ADRESSE]
    pris: dict[tuple[tuple[str, str], str], Fonction] = {}
    for c in cartes(projet):
        for g in points_automate_de(c):
            if g.mnemonique and g not in liste:
                for d in domaines_adresse(c):
                    pris[(d, g.mnemonique.casefold())] = g
    appliques, ignores, conflits, prevus = [], [], [], []
    for f in liste:
        base = {"point": f.repere, "adresse": f.adresse}
        if f.mnemonique and not remplacer:
            ignores.append({**base, "mnemonique": f.mnemonique, "motif": "deja_saisi"})
            continue
        cibles = cibles_point(sc, f, index)
        if not cibles:
            ignores.append({**base, "mnemonique": f.mnemonique, "motif": "sans_cible"})
            continue
        m = mettre_en_forme(format, cibles[0], f)
        detail = {**base, "cible": cibles[0].repere, "mnemonique": m, "autres_cibles": [a.repere for a in cibles[1:]]}
        if not m:
            ignores.append({**detail, "motif": "vide"})
            continue
        autre = next((pris[(d, m.casefold())] for d in domaines_adresse(f.appareil) if (d, m.casefold()) in pris), None)
        if autre is not None and autre is not f:
            conflits.append({**detail, "motif": "doublon", "autre": autre.repere})
            continue
        for d in domaines_adresse(f.appareil):
            pris[(d, m.casefold())] = f
        if m == f.mnemonique:
            ignores.append({**detail, "motif": "rien_a_changer"})
            continue
        prevus.append((f, m))
        appliques.append(detail)
    ecrit = bool(prevus) and appliquer
    if ecrit:
        for f, m in prevus:
            modifier_point_automate(session, f, mnemonique=m)
    return {"ecrit": ecrit, "appliques": appliques, "ignores": ignores, "conflits": conflits}


# --- déplacer des entrées-sorties -------------------------------------------------------------------------------


def _points_voie(f: Fonction) -> list[Fonction]:
    voie = (f.proprietes or {}).get("voie")
    if not voie:
        raise ErreurDepot(msg("refus.automates_liste.sans_voie", repere=f.repere))
    return [g for g in points_automate_de(f.appareil) if (g.proprietes or {}).get("voie") == voie]


def _verifier_paire(a: Fonction, b: Fonction) -> None:
    for f in (a, b):
        if not est_point_automate(f) or f.type == "bus_automate":
            raise ErreurDepot(msg("refus.automates_liste.pas_un_point", repere=f.repere))
    if a.appareil.projet_id != b.appareil.projet_id:
        raise ErreurDepot(msg("refus.automates_liste.projet"))
    if a.type != b.type:
        raise ErreurDepot(msg("refus.automates_liste.type", a=a.repere, b=b.repere, sa=signal(a), sb=signal(b)))
    if len(a.points) != len(b.points):
        raise ErreurDepot(msg("refus.automates_liste.poles", a=a.repere, b=b.repere))
    for f, autre in ((a, b), (b, a)):
        for x in _representations(f)[1]:
            if x.boite.fonction.appareil is not autre.appareil:
                raise ErreurDepot(msg("refus.automates_liste.boite", repere=f.repere, carte=x.boite.fonction.appareil.repere,
                                      cible=autre.repere))


def _representations(f: Fonction) -> tuple[list, list]:
    """Représentations à déplacer : symboles placés et points de boîte d'automate, hors vue d'ensemble."""
    symboles = [p for p in f.placements if not est_vue_ensemble(p)]
    points = [pa for pt in f.points for pa in pt.points_appareil if not est_vue_ensemble(pa.boite)]
    return symboles, points


def _echanger(a: Fonction, b: Fonction) -> None:
    sa, pa = _representations(a)
    sb, pb = _representations(b)
    rang_a = {pt.id: i for i, pt in enumerate(sorted(a.points, key=lambda p: p.ordre))}
    rang_b = {pt.id: i for i, pt in enumerate(sorted(b.points, key=lambda p: p.ordre))}
    poles_a = sorted(a.points, key=lambda p: p.ordre)
    poles_b = sorted(b.points, key=lambda p: p.ordre)
    for x in sa:
        x.fonction = b
    for x in sb:
        x.fonction = a
    for x in pa:
        x.point = poles_b[rang_a[x.point_id]]
    for x in pb:
        x.point = poles_a[rang_b[x.point_id]]
    a.mnemonique, b.mnemonique = b.mnemonique, a.mnemonique
    a.libelle, b.libelle = dict(b.libelle or {}), dict(a.libelle or {})


def deplacer_points(session: Session, source: Fonction, cible: Fonction, voie: bool = False) -> list[tuple[str, str]]:
    """Déplace les entrées-sorties du point `source` vers le point `cible` (échange ; voir l'en-tête). Rend les
    paires `(source, cible)` échangées, par repère."""
    if source is cible:
        raise ErreurDepot(msg("refus.automates_liste.meme_point"))
    if voie:
        sources, cibles = _points_voie(source), _points_voie(cible)
        if set(sources) & set(cibles):
            raise ErreurDepot(msg("refus.automates_liste.meme_voie"))
        if len(sources) != len(cibles):
            raise ErreurDepot(msg("refus.automates_liste.voies", a=len(sources), b=len(cibles)))
        paires = list(zip(sources, cibles, strict=True))
    else:
        paires = [(source, cible)]
    for a, b in paires:
        _verifier_paire(a, b)
    for a, b in paires:
        _echanger(a, b)
    session.flush()
    for a, b in paires:
        session.expire(a, ["placements"])
        session.expire(b, ["placements"])
    return [(a.repere, b.repere) for a, b in paires]


__all__ = [
    "FORMATS_LISTE", "FORMAT_MNEMONIQUE", "adresse_step7", "cibles_point", "decoder_base64", "deplacer_points", "exporter_liste",
    "format_de", "importer_liste", "lignes_liste", "lire_liste", "mettre_en_forme", "mnemoniques_automatiques", "points_raccordes",
]
