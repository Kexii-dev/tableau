"""Import d'appareils d'un tableur (« Gerätedaten importieren » d'EPLAN Pro Panel) : liste d'appareils en texte (CSV, TXT)
ou en classeur Excel (XLSX, XLSM), avec un **schéma d'affectation des champs** (« Feldzuordnung ») et ses règles.

Comme EPLAN :

- **Source** : fichier texte (séparateur reconnu `;`, `,` ou tabulation, ou donné) ou classeur (feuille au choix, la
  première par défaut). `entetes` : rang de la ligne qui nomme les champs (1 par défaut ; 0 : aucune, les colonnes se
  nomment alors `#1`, `#2`…) ; les lignes de données suivent.
- **Schéma d'affectation** : champ du fichier (nom de colonne, ou `#n`) → propriété de tableau : `repere` (repère
  complet `=A1+S01-K1`, obligatoire comme le « vollständige BMK » d'EPLAN), `article` (`fabricant:référence`, ou la
  référence seule si un seul article la porte), `definition` (définition de fonction, pour un appareil sans article),
  `borne` (désignation de la borne, pour plusieurs bornes d'un même bornier), `libelle` (texte de l'appareil, dans la
  langue du projet) et `propriete:NOM` (propriété libre de l'appareil). Sans schéma, il est **proposé** d'après les noms
  de colonnes (FR, DE, EN : « Repère », « BMK », « Device tag », « Artikelnummer »…), comme le schéma « Default »
  d'EPLAN. Un schéma se **garde dans le projet** sous un nom (`Projet.proprietes["schemas_import_appareils"]`), comme
  les schémas d'import du projet d'EPLAN, et se reprend par ce nom.
- **Règles** (« Regeln beim Import ») : le repère doit être affecté ; l'**article** décide des fonctions (son modèle de
  fonctions, comme la première fonction de l'article chez EPLAN), sinon la **définition** affectée, sinon une fonction
  principale générique ; des lignes au même repère avec une **désignation de borne** et un article de borne donnent un
  bornier et ses bornes ; un article inconnu, une définition inconnue, un repère refusé par le standard ou une borne en
  double sont des **conflits**.
- **Synchronisation** : un appareil déjà présent (même repère) est **repris** ; avec `mettre_a_jour`, son texte et ses
  propriétés libres prennent les valeurs du fichier ; un article différent est signalé, jamais changé (le changement
  d'article a sa propre commande).
- Les appareils créés sont **non placés** : ils paraissent dans le navigateur d'implantation de leur lieu de montage.
- **Rien n'est écrit** en simulation ou s'il reste un conflit (sauf `forcer`, qui écrit les lignes sans conflit) ; le
  rapport dit `ecrit`.
"""

from __future__ import annotations

import csv
import io
import re
import unicodedata
from typing import Any

from sqlalchemy.orm import Session

from tableau.constats import msg
from tableau.db.depot import ErreurDepot
from tableau.db.projets import ASPECTS, Appareil, Projet

PROPRIETES = ("repere", "article", "definition", "borne", "libelle")
"""Propriétés de tableau qu'un champ peut recevoir (plus `propriete:NOM`, propriété libre de l'appareil)."""
SCHEMAS = "schemas_import_appareils"
"""Clé des schémas d'affectation gardés dans `Projet.proprietes` : {nom: {champ: propriété}}."""
LIGNES_MAX = 5000
"""Lignes de données lues au plus d'un coup."""

ALIAS = {
    "repere": ("repere", "repere complet", "repere d'appareil", "bmk", "betriebsmittelkennzeichen", "vollstandiges bmk",
               "device tag", "full device tag", "tag", "dt"),
    "article": ("article", "reference", "reference article", "numero d'article", "artikel", "artikelnummer", "part",
                "part number", "partnumber"),
    "definition": ("definition", "definition de fonction", "funktionsdefinition", "function definition"),
    "borne": ("borne", "designation de borne", "broche", "klemme", "klemmenbezeichnung", "terminal", "terminal designation",
              "pin"),
    "libelle": ("libelle", "texte", "description", "beschreibung", "funktionstext", "text", "function text"),
}
"""Noms de colonnes reconnus pour proposer le schéma (minuscules, sans accents)."""


def _norme(texte: str) -> str:
    t = "".join(c for c in unicodedata.normalize("NFD", str(texte).strip().casefold()) if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", t.replace("_", " "))


def _cellule(v: Any) -> str:
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v).strip()


def lire_source(contenu: bytes, format_: str = "csv", feuille: str | None = None, separateur: str | None = None,
                entetes: int = 1) -> dict[str, Any]:
    """Lit le fichier : `{"champs": [noms], "lignes": [[valeurs]], "feuilles": [noms]}` (lignes vides ôtées)."""
    format_ = (format_ or "csv").lower().lstrip(".")
    if entetes < 0:
        raise ErreurDepot(msg("refus.import_appareils.entetes"))
    feuilles: list[str] = []
    if format_ in ("xlsx", "xlsm"):
        try:
            import openpyxl
        except ImportError as exc:
            raise ErreurDepot(msg("refus.import_appareils.openpyxl")) from exc
        try:
            classeur = openpyxl.load_workbook(io.BytesIO(contenu), read_only=True, data_only=True)
        except Exception as exc:  # noqa: BLE001 — fichier illisible, quelle qu'en soit la cause
            raise ErreurDepot(msg("refus.import_appareils.illisible", format=format_)) from exc
        feuilles = list(classeur.sheetnames)
        if feuille and feuille not in feuilles:
            raise ErreurDepot(msg("refus.import_appareils.feuille", feuille=feuille, liste=", ".join(feuilles)))
        nom = feuille or feuilles[0]
        brutes = [[_cellule(v) for v in row] for row in classeur[nom].iter_rows(values_only=True)]
        classeur.close()
        # Un repère `=A1+S01-K1` saisi sans apostrophe est pris par Excel pour une formule, sans valeur calculée : son
        # texte est repris tel quel (une formule calculée garde sa valeur).
        formules = openpyxl.load_workbook(io.BytesIO(contenu), read_only=True, data_only=False)
        for i, row in enumerate(formules[nom].iter_rows(values_only=True)):
            for j, v in enumerate(row):
                if i < len(brutes) and j < len(brutes[i]) and not brutes[i][j] and isinstance(v, str) and v.startswith("="):
                    brutes[i][j] = v.strip()
        formules.close()
    elif format_ in ("csv", "txt", "asc"):
        texte = contenu.decode("utf-8-sig", errors="replace") if isinstance(contenu, bytes) else str(contenu)
        if not separateur:
            premiere = next((ligne for ligne in texte.splitlines() if ligne.strip()), "")
            separateur = max((";", ",", "\t"), key=premiere.count) if premiere else ";"
        elif separateur in ("tab", "\\t"):
            separateur = "\t"
        if len(separateur) != 1:
            raise ErreurDepot(msg("refus.import_appareils.separateur", separateur=separateur))
        brutes = [[c.strip() for c in row] for row in csv.reader(io.StringIO(texte, newline=""), delimiter=separateur)]
    else:
        raise ErreurDepot(msg("refus.import_appareils.format", format=format_))
    largeur = max((len(r) for r in brutes), default=0)
    if entetes:
        if len(brutes) < entetes:
            raise ErreurDepot(msg("refus.import_appareils.entetes"))
        noms = brutes[entetes - 1] + [""] * (largeur - len(brutes[entetes - 1]))
        champs = [n or f"#{i + 1}" for i, n in enumerate(noms)]
        donnees = brutes[entetes:]
    else:
        champs = [f"#{i + 1}" for i in range(largeur)]
        donnees = brutes
    lignes = [r + [""] * (largeur - len(r)) for r in donnees if any(c for c in r)]
    if len(lignes) > LIGNES_MAX:
        raise ErreurDepot(msg("refus.import_appareils.trop", n=len(lignes), max=LIGNES_MAX))
    return {"champs": champs, "lignes": lignes, "feuilles": feuilles}


def proposer_schema(champs: list[str]) -> dict[str, str]:
    """Schéma proposé d'après les noms de colonnes (le premier champ reconnu pour chaque propriété)."""
    schema: dict[str, str] = {}
    pris: set[str] = set()
    for champ in champs:
        n = _norme(champ)
        for prop, noms in ALIAS.items():
            if prop not in pris and n in noms:
                schema[champ] = prop
                pris.add(prop)
                break
    return schema


def _verifier_schema(schema: dict[str, str], champs: list[str]) -> dict[str, str]:
    propre: dict[str, str] = {}
    for champ, prop in (schema or {}).items():
        prop = str(prop or "").strip()
        if not prop:
            continue
        if prop not in PROPRIETES and not (prop.startswith("propriete:") and len(prop) > len("propriete:")):
            raise ErreurDepot(msg("refus.import_appareils.propriete", propriete=prop, liste=", ".join(PROPRIETES)))
        if prop in propre.values() and not prop.startswith("propriete:"):
            raise ErreurDepot(msg("refus.import_appareils.double", propriete=prop))
        propre[str(champ)] = prop
    return propre


def schemas_du_projet(projet: Projet) -> dict[str, dict[str, str]]:
    return dict((projet.proprietes or {}).get(SCHEMAS) or {})


def enregistrer_schema(session: Session, projet: Projet, nom: str, schema: dict[str, str] | None) -> None:
    """Garde le schéma d'affectation dans le projet sous `nom` (None ou vide : le retire)."""
    nom = str(nom or "").strip()
    if not nom or len(nom) > 60:
        raise ErreurDepot(msg("refus.import_appareils.nom_schema"))
    tous = schemas_du_projet(projet)
    if schema:
        tous[nom] = _verifier_schema(schema, list(schema))
    else:
        tous.pop(nom, None)
    props = dict(projet.proprietes or {})
    if tous:
        props[SCHEMAS] = tous
    else:
        props.pop(SCHEMAS, None)
    projet.proprietes = props
    session.flush()


def apercu(projet: Projet, contenu: bytes, format_: str = "csv", feuille: str | None = None, separateur: str | None = None,
           entetes: int = 1, nom_schema: str | None = None) -> dict[str, Any]:
    """Champs du fichier, premières lignes, feuilles, schéma proposé (ou celui gardé sous `nom_schema`) et schémas gardés."""
    src = lire_source(contenu, format_, feuille, separateur, entetes)
    gardes = schemas_du_projet(projet)
    schema = gardes.get(nom_schema) if nom_schema else None
    return {"champs": src["champs"], "feuilles": src["feuilles"], "lignes": src["lignes"][:10], "total": len(src["lignes"]),
            "schema": schema if schema is not None else proposer_schema(src["champs"]), "schemas": sorted(gardes),
            "proprietes": list(PROPRIETES)}


def importer(session: Session, projet: Projet, contenu: bytes, format_: str = "csv", schema: dict[str, str] | None = None,
             nom_schema: str | None = None, feuille: str | None = None, separateur: str | None = None, entetes: int = 1,
             appliquer: bool = True, mettre_a_jour: bool = False, forcer: bool = False,
             enregistrer_sous: str | None = None) -> dict[str, Any]:
    """Importe les appareils du fichier selon le schéma (donné, sinon celui gardé sous `nom_schema`, sinon proposé).

    Rapport : `crees` (appareils et bornes créés), `repris` (déjà présents : mis à jour avec `mettre_a_jour`, sinon
    inchangés), `conflits` (ligne, repère, motif) ; `ecrit` dit si quelque chose a été écrit."""
    from tableau.db.depot_projets import (
        _article,
        _definition,
        _verifier_bloquants,
        ajouter_appareil,
        ajouter_bornes,
        creer_bornier,
        decouper_repere,
        moteur_projet,
    )
    from tableau.db.nomenclature import texte_langue

    src = lire_source(contenu, format_, feuille, separateur, entetes)
    if schema is None and nom_schema:
        if nom_schema not in schemas_du_projet(projet):
            raise ErreurDepot(msg("refus.import_appareils.schema_inconnu", nom=nom_schema))
        schema = schemas_du_projet(projet)[nom_schema]
    schema = _verifier_schema(schema if schema is not None else proposer_schema(src["champs"]), src["champs"])
    index = {c: i for i, c in enumerate(src["champs"])}
    absents = [c for c in schema if c not in index]
    if absents:
        raise ErreurDepot(msg("refus.import_appareils.champ_absent", liste=", ".join(absents)))
    if "repere" not in schema.values():
        raise ErreurDepot(msg("refus.import_appareils.sans_repere"))
    moteur = moteur_projet(projet)
    existants = {ap.repere: ap for ap in projet.appareils}
    crees, repris, conflits = [], [], []
    prevus: list[tuple[str, dict[str, Any]]] = []
    bornes_vues: set[tuple[str, str]] = set()
    nouveaux: dict[str, dict[str, Any]] = {}
    for n, ligne in enumerate(src["lignes"], 1 + (entetes or 0)):
        v = {prop: ligne[index[champ]] for champ, prop in schema.items()}
        repere = v.get("repere", "")
        base = {"ligne": n, "repere": repere}
        if not repere:
            conflits.append({**base, "motif": msg("import_appareils.motif.sans_repere")})
            continue
        try:
            structure, identifiant = decouper_repere(projet, repere)
            _verifier_bloquants(moteur.reperage.verifier(identifiant), f"repère {identifiant!r} refusé", projet)
            art = _article(session, projet.profil, v.get("article") or None)
            if v.get("definition") and art is None:
                _definition(session, projet.profil, v["definition"])
        except ErreurDepot as e:
            conflits.append({**base, "motif": str(e)})
            continue
        texte = "".join(f"{a}{structure[a]}" for a in ASPECTS if a in structure) + identifiant
        libres = {p.split(":", 1)[1]: x for p, x in v.items() if p.startswith("propriete:") and x}
        borne = v.get("borne") or ""
        if borne:
            if art is None or not any(g.definition.type == "borne" for g in art.fonctions):
                conflits.append({**base, "motif": msg("import_appareils.motif.borne_sans_article", borne=borne)})
                continue
            if not re.fullmatch(r"[\w.+/]{1,20}", borne) or (texte, borne) in bornes_vues:
                conflits.append({**base, "motif": msg("import_appareils.motif.borne", borne=borne)})
                continue
            ap = existants.get(texte)
            if ap is not None and any(f.designation == borne for f in ap.fonctions):
                repris.append({**base, "borne": borne, "motif": msg("import_appareils.motif.present")})
                continue
            bornes_vues.add((texte, borne))
            prevus.append(("borne", {"repere": texte, "structure": structure, "identifiant": identifiant, "article": art.cle,
                                     "borne": borne, "libelle": v.get("libelle") or None}))
            crees.append({**base, "repere": texte, "borne": borne, "article": art.cle})
            continue
        ap = existants.get(texte)
        if ap is not None or texte in nouveaux:
            if ap is None:
                conflits.append({**base, "motif": msg("import_appareils.motif.double", ligne=nouveaux[texte]["ligne"])})
                continue
            change = {}
            if mettre_a_jour:
                if v.get("libelle") and v["libelle"] != texte_langue(ap.libelle, projet.langue):
                    change["libelle"] = v["libelle"]
                if any((ap.proprietes or {}).get(k) != x for k, x in libres.items()):
                    change["proprietes"] = libres
            arts = {af.article.cle for f in ap.fonctions for af in f.articles}
            ecart = art is not None and art.cle not in arts
            repris.append({**base, "repere": texte, "champs": sorted(change),
                           **({"motif": msg("import_appareils.motif.article", article=art.cle)} if ecart else {})})
            if change:
                prevus.append(("maj", {"appareil": ap, **change}))
            continue
        nouveaux[texte] = {"ligne": n}
        prevus.append(("appareil", {"structure": structure, "identifiant": identifiant, "article": art.cle if art else None,
                                    "definition": (v.get("definition") or None) if art is None else None,
                                    "libelle": v.get("libelle") or None, "proprietes": libres}))
        crees.append({**base, "repere": texte, "article": art.cle if art else None})
    ecrit = bool(prevus) and appliquer and (not conflits or forcer)
    if ecrit:
        for genre, x in prevus:
            if genre == "appareil":
                ajouter_appareil(session, projet, x["identifiant"], x["structure"], x["article"], libelle=x["libelle"],
                                 proprietes=x["proprietes"], definition=x["definition"])
            elif genre == "maj":
                ap: Appareil = x["appareil"]
                if "libelle" in x:
                    ap.libelle = {**(ap.libelle or {}), projet.langue: x["libelle"]}
                if "proprietes" in x:
                    ap.proprietes = {**(ap.proprietes or {}), **x["proprietes"]}
            else:
                bornier = next((a for a in projet.appareils if a.repere == x["repere"]), None)
                if bornier is None:
                    bornier = creer_bornier(session, projet, x["identifiant"], x["structure"], libelle=x["libelle"])
                ajouter_bornes(session, bornier, x["article"], 1, motif=x["borne"])
        session.flush()
    if enregistrer_sous and appliquer:
        enregistrer_schema(session, projet, enregistrer_sous, schema)
    return {"lignes": len(src["lignes"]), "schema": schema, "ecrit": ecrit, "crees": crees, "repris": repris,
            "conflits": conflits}


__all__ = ["ALIAS", "PROPRIETES", "SCHEMAS", "apercu", "enregistrer_schema", "importer", "lire_source", "proposer_schema",
           "schemas_du_projet"]
