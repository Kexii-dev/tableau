"""Contextes des sources d'export (rapports), construits depuis la base.

Un rapport porte sur un projet, éventuellement filtré par structure (`+S01` : une armoire),
comme les filtres de rapport d'EPLAN. Les textes multilingues sont rendus dans la langue du
projet ; les dates restent des dates. Les champs sont documentés dans `format-profil.md`.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import date
from typing import Any

from sqlalchemy.orm import Session

from tableau.db.base import maintenant
from tableau.db.modeles import Profil
from tableau.db.nomenclature import calculer, texte_langue
from tableau.db.projets import (
    ASPECTS,
    Projet,
    Revision,
    StatutRevision,
    dans_structure,
    texte_structure,
)


def _profil(p: Profil) -> dict[str, Any]:
    return {"code": p.code, "nom": p.nom, "organisation": p.organisation.nom}


def _projet(p: Projet) -> dict[str, Any]:
    return {"code": p.code, "titre": p.titre, "langue": p.langue_sortie, "proprietes": p.proprietes, "standard": p.version_standard.numero}


def _libelles_visas(projet: Projet) -> dict[str, str]:
    contenu = projet.version_standard.contenu
    defaut = contenu["organisation"]["langue_defaut"]
    return {v["code"]: texte_langue(v.get("libelle"), projet.langue_sortie, defaut) or v["code"]
            for v in contenu["standard"]["revision"].get("visas", [])}


def _revision(r: Revision, libelles: Mapping[str, str]) -> dict[str, Any]:
    visas = {code: {**v, "le": date.fromisoformat(v["le"]) if v.get("le") else None, "libelle": libelles.get(code, code)}
             for code, v in r.visas.items()}
    from tableau.db.revisions_pages import texte_signature

    return {
        "indice": r.indice or "", "base_indice": r.base_indice, "numero": r.numero, "date": r.date_revision,
        "description": r.description, "statut": r.statut.value, "evenement": r.evenement,
        "visas": visas, "figee": r.statut is StatutRevision.FIGEE,
        "affichage": r.indice or (f"en cours, basé sur {r.base_indice}" if r.base_indice else "en cours"),
        # vérifié et validé (distincts des visas) et pages révisées (révisions de page)
        "verifie_par": r.verifie_par or "", "verifie_le": r.verifie_le, "verifie": texte_signature(r.verifie_par, r.verifie_le),
        "valide_par": r.valide_par or "", "valide_le": r.valide_le, "valide": texte_signature(r.valide_par, r.valide_le),
        "pages": ", ".join(e.nom for e in r.pages), "nb_pages": len(r.pages),
    }


def _structure(projet: Projet, filtre: str | None) -> dict[str, Any]:
    langue = projet.langue_sortie
    from tableau.db.depot_projets import lire_structure

    aspects = lire_structure(filtre)
    reperes = sorted((r for r in projet.structures if aspects.get(r.aspect) == r.code), key=lambda r: ASPECTS.index(r.aspect))
    return {"filtre": filtre or "", "reperes": [{"aspect": r.aspect, "code": r.code, "texte": r.texte,
                                                  "description": texte_langue(r.description, langue)} for r in reperes]}


def _commun(projet: Projet, structure: str | None, revision: Revision | None, options: Mapping[str, Any] | None) -> dict[str, Any]:
    if revision is None and projet.revisions:
        revision = projet.revisions[-1]
    libelles = _libelles_visas(projet)
    return {
        "profil": _profil(projet.profil), "date": maintenant().date(), "options": dict(options or {}),
        "projet": _projet(projet), "structure": _structure(projet, structure),
        "revision": _revision(revision, libelles) if revision else None,
    }


def contexte_nomenclature(session: Session, projet: Projet, structure: str | None = None, revision: Revision | None = None,
                          options: Mapping[str, Any] | None = None) -> dict[str, Any]:
    options = dict(options or {})
    n = calculer(session, projet, structure=structure, regrouper=bool(options.get("regrouper")))
    libelles = _libelles_visas(projet)
    revisions = [r for r in projet.revisions if r.statut is StatutRevision.FIGEE or r is revision]
    return {
        **_commun(projet, structure, revision, options),
        "revisions": [_revision(r, libelles) for r in revisions],
        "lignes": [l.en_dict() for l in n.lignes],
        "totaux": {"lignes": len(n.lignes), "positions": len({(l.repere, (l.article, l.structure) if l.fourniture else None) for l in n.lignes if l.rang == 1}),
                   "articles": n.totaux(), "montant": round(sum(l.montant or 0 for l in n.lignes), 2)},
        "constats": [{"gravite": c.gravite.value, "regle": c.regle, "message": c.message, "objet": c.objet} for c in n.constats],
    }


def contexte_schema(session: Session, projet: Projet, structure: str | None = None, options: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Source `schema` : connexions, extrémités (étiquettes de fils), bornes, appareils, potentiels, câbles et
    conducteurs (plan de câble, liste de câbles), fiches et broches (plan de fiche), cartes et points de
    connexion automate (liste des entrées-sorties, liste d'affectation), appareils placés ou à placer et objets
    d'implantation (liste d'implantation, longueurs de rail et de goulotte), légende d'armoire, bilan thermique (par
    lieu de montage) et puissance dissipée (par appareil et par jeu de barres), jeux de barres et barres de phase, fils routés (Pro Panel : longueur et chemin
    de chaque connexion routée, liste des fils routés), usinages des pièces (Pro Panel : plan de perçage)."""
    from tableau.db.depot_borniers import lire_bornier
    from tableau.db.depot_projets import lire_structure, moteur_projet
    from tableau.db.depot_schemas import calculer_schema, nom_page

    moteur = moteur_projet(projet)
    langue = projet.langue_sortie
    defaut = projet.version_standard.contenu["organisation"]["langue_defaut"]
    sc = calculer_schema(session, projet)

    filtre = lire_structure(structure)
    gardes = {ap.repere for ap in projet.appareils if dans_structure(ap, filtre)}

    def garde(repere: str) -> bool:
        return repere in gardes

    def couleur(code):
        c = moteur.conducteurs.couleurs.get(code) if code else None
        return texte_langue(c.libelle, langue, defaut) if c is not None else code

    def page_de(b) -> str | None:
        return nom_page(sc.pages[b.ordre[0]]) if b.ordre and b.ordre[0] < len(sc.pages) else None

    from tableau.db.depot_routage import cle_connexion, etat_fil, fils_par_connexion, lignes_fils
    from tableau.db.depot_usinage import lignes as lignes_usinages

    routes = fils_par_connexion(session, projet, sc)  # routage mémorisé des lieux de montage (Pro Panel)
    vus: dict[str, int] = {}
    connexions, extremites = [], []
    for c in sc.resultat.connexions:
        fil = routes.get(cle_connexion(c, vus)) or {}
        if c in sc.connexions_externes:  # connexion externe (blindage externe) : hors de la liste de liaisons, comme EPLAN
            continue
        if not (garde(c.a.appareil) or garde(c.b.appareil)):
            continue
        p = c.potentiel
        base = {"rang": len(connexions) + 1, "numero": c.numero, "type_conducteur": c.type_conducteur, "potentiel": p.libelle,
                "section_alternative": c.section_alternative,
                "couleur": c.couleur, "couleur_libelle": couleur(c.couleur), "section": c.section, "tension": p.tension, "type": c.type,
                "cable": c.cable, "conducteur": c.conducteur, "barre": c.barre, "pont": c.pont, "d_office": c.d_office}
        connexions.append({**base, "de": c.a.designation, "vers": c.b.designation, "de_appareil": c.a.appareil,
                           "vers_appareil": c.b.appareil, "page_de": page_de(c.a), "page_vers": page_de(c.b),
                           "longueur": fil.get("longueur"), "chemin": fil.get("chemin"),
                           "routage": None if not fil else etat_fil(fil["perime"], fil["statut"], langue)})
        if c.type in ("barre", "directe") or (c.type == "pont" and c.pont != "fil"):
            continue  # barre de phase, liaison directe, pont à étrier : pas un fil, pas d'étiquette d'extrémité
        # Une étiquette par extrémité : elle porte la désignation de l'autre bout (repère de destination).
        extremites.append({**base, "extremite": "A", "ici": c.a.designation, "texte": c.b.designation})
        extremites.append({**base, "extremite": "B", "ici": c.b.designation, "texte": c.a.designation})

    from tableau.db.depot_automates_liste import points_raccordes

    raccordes = points_raccordes(sc, projet)  # « Angeschlossener SPS-Anschluss » d'EPLAN
    bornes, rangee, appareils, borniers = [], [], [], []
    for ap in sorted(projet.appareils, key=lambda a: a.repere):
        if not garde(ap.repere):
            continue
        article = next((af.article for f in ap.principales for af in f.articles), None)
        pts = raccordes.get(ap.id, [])
        appareils.append({"structure": texte_structure(ap), "repere": ap.repere, "identifiant": ap.identifiant,
                          "libelle": texte_langue(ap.libelle, langue, defaut), "proprietes": ap.proprietes,
                          "article": article.cle if article else None, "reference": article.reference if article else None,
                          "point_automate": ", ".join(f.repere for f in pts) or None,
                          "adresse_automate": ", ".join(f.adresse for f in pts if f.adresse) or None,
                          "mnemonique_automate": ", ".join(f.mnemonique for f in pts if f.mnemonique) or None,
                          "texte_automate": ", ".join(t for f in pts if (t := texte_langue(f.libelle, langue, defaut))) or None})
        if not any(f.type == "borne" for f in ap.fonctions):
            continue
        par_id = {str(f.id): f for f in ap.fonctions}
        b = lire_bornier(session, ap, sc)
        for ligne in b["bornes"]:
            f = par_id[ligne["id"]]
            pots = [sc.potentiel_point(pt.id) for pt in f.points]
            dest = sorted({x.designation for p in pots if p for x in p.bornes if x.appareil != ap.repere})
            commun = {"bornier": ap.repere, "ordre": ligne["rang"], "niveau": ligne["niveau"]}
            # `rangee` : les bornes et leurs accessoires alignables en lignes à part (option « aneinanderreihbares Zubehör
            # anzeigen » d'EPLAN) ; `bornes` : les bornes seules (étiquettes, listes), l'accessoire nommé sur sa borne.
            rangee += [_ligne_accessoire(commun, x) for x in ligne["accessoires"] if x["position"] == "avant"]
            bornes.append({**commun, "type_ligne": "borne", "borne": f.designation,
                           "texte": f.designation, "designation": f.repere, "texte_fonction": ligne["texte"],
                           "article": ligne["article"], "reference": ligne["reference"], "largeur_mm": ligne["largeur_mm"],
                           "potentiel": ligne["potentiel"], "destinations": ", ".join(dest) or None,
                           "exterieur": ", ".join(ligne["exterieur"]) or None, "interieur": ", ".join(ligne["interieur"]) or None,
                           "ponts": ", ".join(f"{p['vers_borne']} ({p['type']})" for p in ligne["ponts"]) or None,
                           "reserve": ligne["reserve"], "represente": ligne["represente"], "principale": ligne["principale"],
                           "categorie": ligne["categorie"], "ouverte": ligne["ouverte"], "adresse_automate": ligne["adresse_automate"],
                           "accessoires": ", ".join(x["reference"] or x["article"] for x in ligne["accessoires"]) or None})
            rangee.append(bornes[-1])
            rangee += [_ligne_accessoire(commun, x) for x in ligne["accessoires"] if x["position"] != "avant"]
        borniers.append(_ligne_bornier(ap, b, langue, defaut))
    cables, conducteurs = _cables(session, projet, sc, garde, couleur, langue, defaut)
    fiches, broches = _fiches(session, projet, sc, garde, langue, defaut)
    automates, points_automate = _automates(session, projet, sc, garde, langue, defaut)
    from tableau.db.depot_implantation import lignes as lignes_implantation
    from tableau.db.depot_implantation import lignes_legende
    from tableau.db.depot_poids import lignes as lignes_poids
    from tableau.db.depot_thermique import lignes as lignes_thermique

    implantation, objets_implantation = lignes_implantation(session, projet, garde, filtre, langue, defaut)
    thermique, dissipation = lignes_thermique(session, projet, filtre)
    from tableau.db.depot_topologie import lignes as lignes_topologie

    chemins_topologie, routes_topologie = lignes_topologie(session, projet, garde, sc)
    from tableau.db.depot_barres import lignes_barres, lignes_jeux

    return {
        "jeux_barres": [{"rang": i, **x} for i, x in enumerate(lignes_jeux(session, projet, filtre, langue, defaut), 1)],
        "barres_phase": [{"rang": i, **x} for i, x in enumerate(lignes_barres(session, projet, garde, langue, defaut, sc), 1)],
        **_commun(projet, structure, None, options),
        "connexions": connexions, "extremites": extremites, "bornes": bornes, "rangee": rangee, "borniers": borniers, "appareils": appareils,
        "cables": cables, "conducteurs": conducteurs, "fiches": fiches, "broches": broches,
        "automates": automates, "points_automate": points_automate,
        "implantation": implantation, "objets_implantation": objets_implantation,
        "legende": lignes_legende(session, projet, filtre, langue, defaut),
        "thermique": thermique, "dissipation": dissipation, "poids": lignes_poids(session, projet, filtre),
        "fils_routes": lignes_fils(session, projet, garde, langue, defaut, couleur, sc),
        "usinages": lignes_usinages(session, projet, filtre, langue),
        "chemins_topologie": chemins_topologie, "routes_topologie": routes_topologie,
        "potentiels": [{"numero": p.numero, "nom": p.libelle, "tension": p.tension, "couleur": p.couleur,
                        "bornes": ", ".join(p.designations)} for p in sc.resultat.potentiels],
    }


def _ligne_accessoire(commun: Mapping[str, Any], x: Mapping[str, Any]) -> dict[str, Any]:
    """Ligne d'un accessoire alignable dans le plan de bornes (EPLAN : « aneinanderreihbares Zubehör anzeigen »)."""
    return {**commun, "type_ligne": "accessoire", "borne": None, "texte": x["designation"] or x["reference"], "designation": None,
            "texte_fonction": x["designation"], "article": x["article"], "reference": x["reference"], "largeur_mm": x["largeur_mm"],
            "potentiel": None, "destinations": None, "exterieur": None, "interieur": None, "ponts": None, "reserve": False,
            "represente": False, "principale": False, "categorie": None, "ouverte": False, "adresse_automate": None, "accessoires": None,
            "accessoire_de": x["borne"], "position_accessoire": x["position"]}


def _ligne_bornier(ap, b: Mapping[str, Any], langue: str, defaut: str) -> dict[str, Any]:
    """Ligne de la vue d'ensemble des borniers (« Klemmenleistenübersicht » d'EPLAN)."""
    principales = [x for x in b["bornes"] if x["principale"]]
    designations = list(dict.fromkeys(x["borne"] for x in b["bornes"] if x["borne"]))
    largeur = sum(x["largeur_mm"] or 0 for x in principales) + sum(x["largeur_mm"] or 0 for x in b["accessoires"])
    categories: dict[str, int] = {}
    for x in principales:
        categories[x["categorie"]] = categories.get(x["categorie"], 0) + 1
    articles = sorted({x["reference"] for x in principales if x["reference"]})
    definition = b["definition"] or {}
    return {"bornier": ap.repere, "structure": texte_structure(ap), "libelle": texte_langue(ap.libelle, langue, defaut),
            "identifiant": ap.identifiant, "nb_bornes": len(designations), "nb_etages": len(b["bornes"]),
            "premiere": designations[0] if designations else None, "derniere": designations[-1] if designations else None,
            "nb_reserves": len({x["borne"] for x in b["bornes"] if x["reserve"]}),
            "nb_terre": categories.get("terre", 0), "nb_sectionnables": categories.get("sectionnable", 0),
            "categories": ", ".join(f"{k} ({n})" for k, n in sorted(categories.items())) or None,
            "nb_ponts": len(b["ponts"]), "nb_accessoires": len(b["accessoires"]),
            "nb_representees": len({x["borne"] for x in b["bornes"] if x["represente"]}),
            "articles": ", ".join(articles) or None, "longueur_mm": round(largeur, 1) if largeur else None,
            "accessoires_definition": ", ".join(f"{a['article']}×{a['quantite']:g}" for a in definition.get("articles", [])) or None}


def _cables(session: Session, projet: Projet, sc, garde, couleur, langue: str, defaut: str) -> tuple[list[dict], list[dict]]:
    """Collections `cables` (liste de câbles) et `conducteurs` (plan de câble). Un câble est gardé si lui
    ou l'un des appareils à ses bouts passe le filtre de structure."""
    from tableau.db.depot_cables import lire_cable

    cables, conducteurs = [], []
    for cc in sc.cables.values():
        ap = cc.appareil
        x = lire_cable(session, ap, sc)
        if not (garde(ap.repere) or any(garde(r) for r in [*x["source"], *x["cible"]])):
            continue
        article = next((af.article for af in cc.definition.articles), None)
        base = {"cable": ap.repere, "identifiant": ap.identifiant, "type": x["type"], "article": x["article"]}
        utilises = [c for c in x["conducteurs"] if c["connexion"] is not None]
        cables.append({
            **base, "structure": texte_structure(ap), "libelle": texte_langue(ap.libelle, langue, defaut), "proprietes": ap.proprietes,
            "designation": texte_langue(article.designation, langue, defaut) if article else None,
            "longueur": x["longueur"], "section": x["section"], "nb_conducteurs": x["nb_conducteurs"], "diametre": x["diametre"],
            "section_alternative": (x["section_alternative"] or {}).get("texte"), "automatique": x["automatique"],
            "source": ", ".join(x["source"]) or None, "cible": ", ".join(x["cible"]) or None,
            "source_lieu": ", ".join(x["source_lieu"]) or None, "cible_lieu": ", ".join(x["cible_lieu"]) or None,
            "conducteurs_utilises": len(utilises), "conducteurs_libres": len(x["conducteurs"]) - len(utilises),
        })
        for c in x["conducteurs"]:
            k = c["connexion"] or {}
            conducteurs.append({
                **base, "rang": c["rang"], "conducteur": c["designation"], "nature": c["type"], "couleur": c["designation"],
                "couleur_libelle": couleur(c["designation"]), "section": c["section"],
                "section_alternative": (c["section_alternative"] or {}).get("texte"), "affecte": c["connexion"] is not None,
                "de": k.get("de"), "vers": k.get("vers"), "de_appareil": k.get("de_appareil"), "vers_appareil": k.get("vers_appareil"),
                "de_fiche": k.get("de_fiche"), "de_broche": k.get("de_broche"), "vers_fiche": k.get("vers_fiche"),
                "vers_broche": k.get("vers_broche"), "numero": k.get("numero"), "potentiel": k.get("potentiel"),
            })
    return cables, conducteurs


def contexte_projet(session: Session, projet: Projet, structure: str | None = None, options: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Source `projet` : pages (sommaire), révisions (liste des révisions) et révisions de page (liste des
    révisions par page, comme le journal de révision des pages d'EPLAN)."""
    from tableau.db.depot_projets import lire_structure
    from tableau.db.depot_schemas import nom_page, pages

    from tableau.db.revisions_pages import en_dict, historique, indice_page, texte_signature
    from tableau.exports.pdf import NOMS_TYPES_PAGE

    filtre = lire_structure(structure)
    liste = pages(session, projet)
    libelles = _libelles_visas(projet)
    langue = projet.langue_sortie
    hist = historique(projet, liste)
    lignes, revisions_pages = [], []
    for rang, p in enumerate(liste, 1):
        if not dans_structure(p, filtre):
            continue
        entrees = hist.get(p.id, [])
        derniere = entrees[-1] if entrees else None
        lignes.append({"rang": rang, "nom": nom_page(p), "numero": p.numero, "structure": texte_structure(p), "type": p.type,
                       "type_libelle": NOMS_TYPES_PAGE.get(langue, NOMS_TYPES_PAGE["fr"]).get(p.type, p.type),
                       "titre": texte_langue(p.nom, langue), "proprietes": p.proprietes, "modifie_le": p.modifie_le.date(),
                       "rapport": p.rapport is not None,
                       # révision de la page : son indice propre, sa vérification et sa validation
                       "indice": indice_page(entrees) or "",
                       "verifie": texte_signature(derniere.verifie_par, derniere.verifie_le) if derniere else "",
                       "valide": texte_signature(derniere.valide_par, derniere.valide_le) if derniere else ""})
        for e in entrees:
            d = en_dict(e)
            revisions_pages.append({**d, "rang_page": rang, "titre": texte_langue(p.nom, langue),
                                    "champs": ", ".join(d["champs"]),
                                    "verifie": texte_signature(e.verifie_par, e.verifie_le),
                                    "valide": texte_signature(e.valide_par, e.valide_le)})
    for i, d in enumerate(revisions_pages, 1):
        d["rang"] = i
    differences = _differences_courantes(session, projet)
    return {
        **_commun(projet, structure, None, options),
        "pages": lignes,
        "revisions_pages": revisions_pages,
        "revisions": [_revision(r, libelles) for r in projet.revisions],
        "differences": differences,
        "comparaison": {"depuis": differences[0]["depuis"] if differences else "",
                        "nombre": len(differences)},
    }


def _differences_courantes(session: Session, projet: Projet) -> list[dict[str, Any]]:
    """Collection `differences` : écart entre la dernière révision figée et l'état courant du projet,
    c'est-à-dire ce que montrent les nuages de révision. C'est la source du rapport de comparaison, qui
    se relit du projet à chaque génération, comme la comparaison de projets d'EPLAN."""
    from tableau.db.instantane import comparer, instantane, lignes_diff
    from tableau.db.nuages import derniere_figee

    precedente = derniere_figee(projet)
    if precedente is None:
        return []
    lignes = lignes_diff(comparer(precedente.instantane, instantane(session, projet)))
    base = precedente.indice or str(precedente.numero)
    return [{**l, "rang": i, "depuis": base} for i, l in enumerate(lignes, 1)]


CONTEXTES = {"nomenclature": contexte_nomenclature, "schema": contexte_schema, "projet": contexte_projet}


def contexte(session: Session, projet: Projet, type_: str, structure: str | None = None,
             options: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Contexte de la source `type_` (gabarit d'export ou formulaire de rapport)."""
    from tableau.db.depot import ErreurDepot

    if type_ not in CONTEXTES:
        raise ErreurDepot(f"source {type_!r} sans contexte (connues : {sorted(CONTEXTES)})")
    if type_ == "nomenclature":
        return contexte_nomenclature(session, projet, structure, options=options)
    return CONTEXTES[type_](session, projet, structure, options)


def _fiches(session: Session, projet: Projet, sc, garde, langue: str, defaut: str) -> tuple[list[dict], list[dict]]:
    """Collections `fiches` (une ligne par fiche) et `broches` (plan de fiche : une ligne par broche, côtés
    extérieur et intérieur, câbles et conducteurs raccordés de chaque côté). Deux fiches appariées (fiche mâle
    et fiche femelle de repères différents) sont montrées ensemble, sous la fiche mâle : `fiche_appariee`
    nomme la fiche femelle, dont les broches font le côté intérieur."""
    from tableau.db.depot_fiches import definition_de_fiche, lire_fiche, racine_appariement

    fiches, broches = [], []
    for ap in sorted(projet.appareils, key=lambda a: a.repere):
        if ap.id not in sc.fiches or not garde(ap.repere):
            continue
        x = lire_fiche(session, ap, sc)
        d = definition_de_fiche(ap)
        article = next((af.article for af in d.articles), None) if d is not None else None
        appariee = x["appariee"]["repere"] if x["appariee"] else None
        base = {"fiche": ap.repere, "identifiant": ap.identifiant, "article": x["article"], "reference": x["reference"],
                "fiche_appariee": appariee, "chaine": " = ".join(x["chaine"]) or None}
        fiches.append({
            **base, "structure": texte_structure(ap), "libelle": texte_langue(ap.libelle, langue, defaut), "proprietes": ap.proprietes,
            "designation": texte_langue(article.designation, langue, defaut) if article else None,
            "nb_broches": len(x["broches"]), "broches_placees": sum(1 for b in x["broches"] if b["representations"]),
            "broches_raccordees": sum(1 for b in x["broches"] if b["exterieur"] or b["interieur"]),
        })
        racine = racine_appariement(ap)
        if racine is not ap and racine.id in sc.fiches and garde(racine.repere):
            continue  # fiche femelle appariée (ou intermédiaire) : ses broches sont dans le plan de la première fiche mâle
        for b in x["broches"]:
            cote = {}
            for c in ("exterieur", "interieur"):
                rs = [r for r in b["raccords"] if r["cote"] == c and r["cable"]]
                cote[f"cable_{c}"] = ", ".join(dict.fromkeys(r["cable"] for r in rs)) or None
                cote[f"conducteur_{c}"] = ", ".join(r["conducteur"] for r in rs if r["conducteur"]) or None
            broches.append({**base, "ordre": b["rang"], "broche": b["broche"], "designation": b["designation"], "type": b["type"],
                            "designations": ", ".join(b["designations"]),
                            "exterieur": ", ".join(b["exterieur"]) or None, "interieur": ", ".join(b["interieur"]) or None,
                            "potentiel": b["potentiel"], "represente": b["representations"] > 0,
                            "cable": ", ".join(b["cables"]) or None,
                            "conducteur": ", ".join(f"{r['cable']}:{r['conducteur']}" for r in b["raccords"] if r["conducteur"]) or None,
                            **cote})
    return fiches, broches


def _automates(session: Session, projet: Projet, sc, garde, langue: str, defaut: str) -> tuple[list[dict], list[dict]]:
    """Collections `automates` (une ligne par carte d'automate) et `points_automate` (liste des entrées-sorties,
    liste d'affectation : une ligne par point de connexion automate)."""
    from tableau.db.depot_automates import boite_automate_de, lire_carte

    cartes, points = [], []
    for ap in sorted(projet.appareils, key=lambda a: a.repere):
        if ap.id not in sc.automates or not garde(ap.repere):
            continue
        x = lire_carte(session, ap, sc)
        b = boite_automate_de(ap)
        article = next((af.article for af in b.articles), None) if b is not None else None
        base = {"carte": ap.repere, "identifiant": ap.identifiant, "station": x["station"], "chassis": x["chassis"],
                "emplacement": x["emplacement"], "article": x["article"], "reference": x["reference"]}
        signaux = [p["type"] for p in x["points"]]
        cartes.append({
            **base, "structure": texte_structure(ap), "libelle": texte_langue(ap.libelle, langue, defaut), "proprietes": ap.proprietes,
            "designation": texte_langue(article.designation, langue, defaut) if article else None,
            "adresse_depart": x["adresse_depart"], "format": x["format"], "nb_points": len(x["points"]),
            "entrees": sum(1 for t in signaux if t in ("DI", "AI")), "sorties": sum(1 for t in signaux if t in ("DO", "AO")),
            "points_adresses": sum(1 for p in x["points"] if p["adresse"]),
            "points_places": sum(1 for p in x["points"] if p["representations"]),
            "bus": ", ".join(sorted({p["bus"] for p in x["points"] if p["bus"]})) or None,
            "adresse_station": ", ".join(sorted({p["adresse_station"] for p in x["points"] if p["adresse_station"]})) or None,
        })
        for p in x["points"]:
            points.append({**base, "ordre": p["rang"], "point": p["point"], "repere": p["repere"], "type": p["type"],
                           "definition": p["definition"], "adresse": p["adresse"], "mnemonique": p["mnemonique"], "texte": p["texte"],
                           "voie": p["voie"], "type_donnees": p["type_donnees"], "bus": p["bus"],
                           "adresse_station": p["adresse_station"], "cibles": ", ".join(p["cibles"]) or None,
                           "potentiel": p["potentiel"], "represente": p["representations"] > 0, "pages": ", ".join(p["pages"]) or None,
                           "vue_ensemble": ", ".join(p["vue_ensemble"]) or None})
    return cartes, points
