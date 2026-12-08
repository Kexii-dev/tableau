"""Confection des fils : fichier d'une machine de confection (« Drahtkonfektionierung » d'EPLAN).

Une **machine de fils** du standard (`routage.machines_fils`, `MachineFils`) décrit le fichier qu'elle lit : une
ligne par fil routé des lieux de montage (la liste des fils routés, `depot_routage.lignes_fils`), ses colonnes, son
séparateur, son encodage, ses limites et ses textes de repérage. Comme EPLAN :

- un fil plus court que `longueur_min` sort à la longueur minimale (info) ;
- un fil plus long que `longueur_max`, ou d'une section hors de `section_min`…`section_max`, n'est pas écrit
  (avertissement `implantation.fil_machine`) ;
- un fil non routé (ou d'un routage périmé) n'est pas écrit : routez d'abord (avertissement).

Formats propres de Komax, Schleuniger, CadCabel, Metzner, Steinhauer PWA : non publiés, non écrits ; le CSV
configurable en tient lieu (le Rittal Wire Terminal lit un CSV par un modèle d'import fait dans Wire Cockpit).
"""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from typing import Any

from sqlalchemy.orm import Session

from tableau.constats import Constat, avertissement, info, msg
from tableau.db.modeles import Projet


@dataclass
class SortieFils:
    """Fichier de la machine : `nom`, `contenu` ; `lignes` : fils écrits ; `constats` : fils raccourcis ou omis."""

    nom: str
    contenu: bytes
    lignes: int
    constats: list[Constat]


def machine_fils(projet: Projet, nom: str):
    """Machine de fils `nom` du standard du projet (`MachineFils`) ; inconnue : refusée."""
    from tableau.db.depot import ErreurDepot
    from tableau.db.depot_projets import moteur_projet

    toutes = moteur_projet(projet).standard.routage.machines_fils
    if nom not in toutes:
        raise ErreurDepot(msg("refus.confection.machine", machine=nom, liste=", ".join(sorted(toutes)) or "—"))
    return toutes[nom]


def resume_fils(projet: Projet) -> list[dict[str, Any]]:
    """Machines de fils du standard : nom, libellé (langue de l'interface), extension, limites."""
    from tableau.db.depot_projets import moteur_projet
    from tableau.exports.machines import libelle

    return [{"nom": n, "libelle": libelle(projet, n, m), "extension": m.extension, "colonnes": list(m.colonnes),
             "longueur_min": m.longueur_min, "longueur_max": m.longueur_max, "section_min": m.section_min,
             "section_max": m.section_max}
            for n, m in sorted(moteur_projet(projet).standard.routage.machines_fils.items())]


def lignes(session: Session, projet: Projet, structure: str | None = None) -> list[dict[str, Any]]:
    """Liste des fils routés du projet (`fils_routes` des rapports), filtrée par structure (un bout au moins)."""
    from tableau.db.depot_projets import lire_structure, moteur_projet
    from tableau.db.depot_routage import lignes_fils
    from tableau.db.nomenclature import texte_langue
    from tableau.db.projets import dans_structure

    moteur = moteur_projet(projet)
    langue = projet.langue
    defaut = projet.version_standard.contenu["organisation"]["langue_defaut"]
    filtre = lire_structure(structure)
    gardes = {ap.repere for ap in projet.appareils if dans_structure(ap, filtre)}

    def couleur(code):
        c = moteur.conducteurs.couleurs.get(code) if code else None
        return texte_langue(c.libelle, langue, defaut) if c is not None else code

    return lignes_fils(session, projet, lambda r: r in gardes, langue, defaut, couleur)


def _valeur(c: str, v: Any, m) -> str:
    """Valeur d'une colonne : longueur aux `decimales` de la machine, longueur en m au millimètre, autre nombre tel
    quel ; séparateur décimal de la machine."""
    if v is None:
        return ""
    if isinstance(v, bool):
        return "1" if v else "0"
    if isinstance(v, int | float):
        texte = (f"{float(v):.{m.decimales}f}" if c == "longueur" else f"{float(v):.3f}" if c == "longueur_m"
                 else f"{v:g}")
        return texte.replace(".", m.separateur_decimal)
    return str(v)


def exporter_fils(session: Session, projet: Projet, nom: str, structure: str | None = None) -> SortieFils:
    """Fichier des fils routés pour la machine de fils `nom` du standard."""
    from tableau.db.depot_projets import moteur_projet
    from tableau.db.depot_routage import remplir, reperes_fil
    from tableau.exports.usinage import _nom

    m = machine_fils(projet, nom)
    reperes = m.reperes or moteur_projet(projet).standard.routage.reperes
    constats: list[Constat] = []
    ecrites: list[dict[str, Any]] = []
    for x in lignes(session, projet, structure):
        objet = x.get("numero") or f"{x['de']} → {x['vers']}"
        if not x["route"] or x["perime"]:
            constats.append(avertissement("implantation.fil_machine", msg(
                "implantation.fil_machine.non_route", fil=objet, machine=nom), x.get("lieu")))
            continue
        section = x.get("section")
        if section is not None and not (m.section_min <= section <= m.section_max):
            constats.append(avertissement("implantation.fil_machine", msg(
                "implantation.fil_machine.section", fil=objet, section=section, min=m.section_min, max=m.section_max,
                machine=nom), x.get("lieu")))
            continue
        longueur = x.get("longueur") or 0.0
        if longueur > m.longueur_max:
            constats.append(avertissement("implantation.fil_machine", msg(
                "implantation.fil_machine.long", fil=objet, longueur=round(longueur), max=m.longueur_max, machine=nom),
                x.get("lieu")))
            continue
        if longueur < m.longueur_min:
            constats.append(info("implantation.fil_machine", msg(
                "implantation.fil_machine.court", fil=objet, longueur=round(longueur), min=m.longueur_min, machine=nom),
                x.get("lieu")))
            longueur = m.longueur_min
        ligne = {**x, "longueur": longueur, "longueur_m": longueur / 1000, "projet": projet.code, "machine": nom,
                 "rang": len(ecrites) + 1}
        if m.reperes is not None:
            ligne.update(reperes_fil(ligne, reperes))
        ecrites.append(ligne)
    tampon = io.StringIO()
    w = csv.writer(tampon, delimiter=m.separateur, lineterminator="\r\n" if m.fin_de_ligne == "crlf" else "\n")
    if m.entete:
        w.writerow(m.colonnes)
    for ligne in ecrites:
        w.writerow([_valeur(c, ligne.get(c), m) for c in m.colonnes])
    contenu = tampon.getvalue().encode(m.encodage, errors="replace")
    fichier = _nom(remplir(m.fichier, {"projet": projet.code, "machine": nom})) + "." + m.extension
    return SortieFils(fichier, contenu, len(ecrites), constats)


__all__ = ["SortieFils", "exporter_fils", "lignes", "machine_fils", "resume_fils"]
