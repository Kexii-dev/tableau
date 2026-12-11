"""Contrôles de cohérence d'une bibliothèque (modèle §2 et §5).

Une erreur empêche le chargement en base ; un avertissement n'empêche rien.
Les contrôles qui dépendent du standard (ordre des conducteurs d'un symbole,
catégories liées aux lettres) utilisent le moteur du même profil.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from collections import Counter
from collections.abc import Iterable

from tableau.bibliotheque.schema import (
    AppareilMacro,
    Article,
    Bibliotheque,
    BoiteNoireMacro,
    DefinitionFonction,
    Macro,
    PlacementMacro,
    SchemaIdentifiant,
    Symbole,
    TraitCableMacro,
    TypeFonction,
    VarianteMacro,
)
from tableau.bibliotheque.svg import ATTRIBUTS, BALISES, DTD, INSTRUCTION, PROFONDEUR_MAX, SVG_NS, nom_attribut, probleme_valeur
from tableau.constats import Constat, avertissement, erreur, info, msg
from tableau.standard.moteur import MoteurStandard

# --- identifiants -----------------------------------------------------------------

GTIN = SchemaIdentifiant(code="gtin", libelle={"fr": "GTIN (EAN)", "de": "GTIN (EAN)", "en": "GTIN"}, motif=r"^\d{8}$|^\d{12,14}$")


def gtin_valide(valeur: str) -> bool:
    """Contrôle la clé de contrôle d'un GTIN-8/12/13/14 (GS1, modulo 10)."""
    if not re.fullmatch(r"\d{8}|\d{12,14}", valeur):
        return False
    chiffres = [int(c) for c in valeur]
    somme = sum(c * (3 if i % 2 == 0 else 1) for i, c in enumerate(reversed(chiffres[:-1])))
    return (10 - somme % 10) % 10 == chiffres[-1]


def schemas_de(b: Bibliotheque) -> dict[str, SchemaIdentifiant]:
    return {"gtin": GTIN, **{s.code: s for s in b.schemas_identifiants}}


def normaliser_identifiant(schema: SchemaIdentifiant, valeur: str) -> str:
    v = valeur.strip()
    for c in schema.ignorer:
        v = v.replace(c, "")
    return v


def verifier_identifiant(schema: SchemaIdentifiant, valeur: str) -> str | None:
    """Problème d'un identifiant, ou `None`."""
    v = normaliser_identifiant(schema, valeur)
    if schema.motif and not re.fullmatch(schema.motif, v):
        return msg("bibliotheque.identifiant.motif", schema=schema.code, valeur=valeur, motif=schema.motif)
    if schema.code == "gtin" and not gtin_valide(v):
        return msg("bibliotheque.identifiant.cle_gtin", valeur=valeur)
    return None


# --- SVG ----------------------------------------------------------------------------

def verifier_svg(source: str) -> list[str]:
    """Géométrie de symbole : SVG bien formé, `viewBox`, aucun script ni ressource externe.

    Le contrôle voit aussi ce que l'arbre XML ordinaire tait : instructions de traitement, commentaires, sections
    CDATA et DTD, qu'une analyse HTML (insertion par `innerHTML`) lirait autrement. Le rendu ne s'y fie pas pour
    autant : il réécrit le SVG depuis l'arbre (`tableau.bibliotheque.svg.contenu_sur`)."""
    if DTD.search(source):
        return [msg("svg.doctype")]
    try:
        racine = ET.fromstring(source)
    except ET.ParseError as exc:
        return [msg("svg.mal_forme", erreur=exc)]
    problemes: list[str] = []
    # Hors de l'arbre (l'analyse XML les omet), même avant ou après la racine : `<` n'apparaît pas brut ailleurs.
    if INSTRUCTION.search(source):
        problemes.append(msg("svg.instruction"))
    if "<!--" in source:
        problemes.append(msg("svg.commentaire"))
    if "<![CDATA[" in source:
        problemes.append(msg("svg.cdata"))
    if not isinstance(racine.tag, str) or racine.tag.removeprefix(SVG_NS) != "svg":
        problemes.append(msg("svg.racine"))
    if "viewBox" not in racine.attrib:
        problemes.append(msg("svg.viewbox"))
    for el in racine.iter():
        balise = el.tag.removeprefix(SVG_NS)
        if balise not in BALISES:
            problemes.append(msg("svg.element", balise=balise))
        for attr, valeur in el.attrib.items():
            nom = attr.rsplit("}", 1)[-1]
            match probleme_valeur(nom, valeur):
                case "evenement":
                    problemes.append(msg("svg.evenement", nom=nom))
                case "reference":
                    problemes.append(msg("svg.reference_externe", valeur=valeur))
                case "ressource":
                    problemes.append(msg("svg.ressource_externe", nom=nom))
    return problemes


def svg_omis(source: str | None) -> list[str]:
    """Ce que le rendu retire d'un SVG par ailleurs admis (avertissements, le dessin se charge) : attributs hors de
    la liste blanche (`tableau.bibliotheque.svg.ATTRIBUTS`, ceux de la racine `<svg>` exceptés : seul son contenu est
    rendu) et éléments imbriqués au-delà de `PROFONDEUR_MAX`. Les dangers, eux, sont des erreurs (`verifier_svg`)."""
    if not source or DTD.search(source):
        return []
    try:
        racine = ET.fromstring(source)
    except ET.ParseError:
        return []
    omis: set[str] = set()
    trop_profond = False

    def parcourir(el: ET.Element, profondeur: int) -> None:
        nonlocal trop_profond
        if profondeur > PROFONDEUR_MAX:
            trop_profond = True
            return
        for attr, valeur in el.attrib.items():
            nom = nom_attribut(attr)
            if nom not in ATTRIBUTS and probleme_valeur(attr.rsplit("}", 1)[-1], valeur) is None:
                omis.add(nom or attr.rsplit("}", 1)[-1])
        for enfant in el:
            parcourir(enfant, profondeur + 1)

    for enfant in racine:
        parcourir(enfant, 1)
    return ([msg("svg.attributs_omis", liste=", ".join(sorted(omis)))] if omis else []) + (
        [msg("svg.trop_profond", n=PROFONDEUR_MAX)] if trop_profond else [])


def ordre_ports(symbole: Symbole, definition: DefinitionFonction) -> dict[str, list[str]]:
    """Rôles de conducteur des ports, par côté, dans l'ordre du dessin.

    Haut et bas se lisent de gauche à droite ; gauche et droite de haut en bas.
    """
    roles = {p.nom: p.conducteur for p in definition.points_logiques if p.conducteur}
    par_cote: dict[str, list[tuple[float, str]]] = {}
    for port in symbole.ports:
        role = roles.get(port.point)
        if role is None:
            continue
        position = port.x if port.direction in ("haut", "bas") else port.y
        par_cote.setdefault(port.direction, []).append((position, role))
    return {cote: [r for _, r in sorted(ports)] for cote, ports in par_cote.items()}


# --- contrôle d'ensemble ---------------------------------------------------------


def _doublons(quoi: str, codes: Iterable[str]) -> list[Constat]:
    n = Counter(codes)
    return [erreur("bibliotheque.doublon", msg("bibliotheque.doublon", quoi=quoi), c) for c, k in sorted(n.items()) if k > 1]


def categorie_couvre(categorie: str, cible: str) -> bool:
    """`borne` couvre `borne` et `borne/passage`, pas `bornier`."""
    return cible == categorie or cible.startswith(categorie + "/")


def verifier_bibliotheque(
    b: Bibliotheque, moteur: MoteurStandard | None = None, langues: Iterable[str] = ()
) -> list[Constat]:
    c: list[Constat] = []
    fabricants = {f.code for f in b.fabricants}
    fournisseurs = {f.code for f in b.fournisseurs}
    definitions = {d.code: d for d in b.definitions}
    articles = {a.cle: a for a in b.articles}
    schemas = schemas_de(b)

    c += _doublons(msg("bibliotheque.quoi.fabricants"), (f.code for f in b.fabricants))
    c += _doublons(msg("bibliotheque.quoi.fournisseurs"), (f.code for f in b.fournisseurs))
    c += _doublons(msg("bibliotheque.quoi.schemas_identifiant"), (s.code for s in [GTIN, *b.schemas_identifiants]))
    c += _doublons(msg("bibliotheque.quoi.definitions"), (d.code for d in b.definitions))
    c += _doublons(msg("bibliotheque.quoi.symboles"), (s.code for s in b.symboles))
    c += _doublons(msg("bibliotheque.quoi.articles"), (a.cle for a in b.articles))

    for d in b.definitions:
        c += _doublons(msg("bibliotheque.quoi.definition_points", code=d.code), (p.nom for p in d.points_logiques))
        if moteur is not None:
            for p in d.points_logiques:
                if p.conducteur and d.nature_conducteurs is None:
                    c.append(erreur("bibliotheque.definition", msg("bibliotheque.definition.point_avec"), f"{d.code}.{p.nom}"))
                elif p.conducteur and moteur.conducteurs.regle(d.nature_conducteurs, p.conducteur) is None:
                    c.append(avertissement("bibliotheque.definition", msg("bibliotheque.definition.role_absent",
                                                                          nature_conducteurs=d.nature_conducteurs, conducteur=p.conducteur), f"{d.code}.{p.nom}"))

    proprietaires: dict[tuple[str, str], str] = {}
    for a in b.articles:
        c += _verifier_article(a, fabricants, fournisseurs, definitions, articles, schemas, proprietaires)
    c += verifier_remplacants(b.articles, articles)

    for s in b.symboles:
        c += _verifier_symbole(s, definitions, moteur)

    c += _doublons(msg("bibliotheque.quoi.macros"), (m.code for m in b.macros))
    for m in b.macros:
        c += verifier_macro(m, b, moteur)

    if moteur is not None:
        categories_lettres = {cat for l in moteur.standard.lettres for cat in l.categories_articles}
        accessoires = {x.article for a in b.articles for x in [*a.composition, *a.accessoires]}
        sans_lettre = sorted({
            a.categorie for a in b.articles
            if a.categorie and a.cle not in accessoires and a.categorie.split("/")[0] not in categories_lettres
        })
        if sans_lettre:
            exemples = ", ".join(sans_lettre[:5]) + ("…" if len(sans_lettre) > 5 else "")
            c.append(info("bibliotheque.categorie", msg("bibliotheque.categorie", n=len(sans_lettre), exemples=exemples)))

    for langue in langues:
        manquants = [a.cle for a in b.articles if langue not in a.designation]
        if manquants:
            exemples = ", ".join(manquants[:5]) + ("…" if len(manquants) > 5 else "")
            c.append(avertissement("traduction", msg("traduction.articles_designation", n=len(manquants), langue=langue, exemples=exemples)))

    c += _verifier_dictionnaire(b, langues)
    if moteur is not None:
        return moteur.controles_tolerant()[0].appliquer(c)
    return c


def _verifier_dictionnaire(b: Bibliotheque, langues: Iterable[str] = ()) -> list[Constat]:
    """Dictionnaire de traduction : entrée en double (même langue et même texte normalisé),
    langue hors du profil, entrée sans aucune traduction."""
    from tableau.traduction import normaliser

    c: list[Constat] = []
    connues = set(langues)
    vues: dict[tuple[str, str], str] = {}
    for e in b.traductions:
        cle = (e.langue, normaliser(e.source))
        if cle in vues:
            c.append(avertissement("dictionnaire.doublon",
                                   msg("dictionnaire.doublon", vues=vues[cle]), f"{e.langue}:{e.source}"))
        vues.setdefault(cle, e.source)
        if connues and e.langue not in connues:
            c.append(avertissement("dictionnaire.langue",
                                   msg("dictionnaire.langue.langue_source", langue=e.langue, liste=sorted(connues)), e.source))
        for cible in e.textes:
            if connues and cible not in connues:
                c.append(avertissement("dictionnaire.langue",
                                       msg("dictionnaire.langue.langue_cible", cible=cible, liste=sorted(connues)), e.source))
            if cible == e.langue:
                c.append(avertissement("dictionnaire.vide", msg("dictionnaire.vide.traduction_langue"), e.source))
        if e.ne_pas_traduire:  # mot à ne pas traduire : repris tel quel, une traduction n'y a pas de sens
            if e.textes:
                c.append(avertissement("dictionnaire.vide", msg("dictionnaire.vide.ne_pas_traduire"), f"{e.langue}:{e.source}"))
        elif not e.textes:
            c.append(avertissement("dictionnaire.vide", msg("dictionnaire.vide.entree_traduction"), f"{e.langue}:{e.source}"))
    return c


def verifier_remplacants(liste: Iterable[Article], articles: dict[str, Article]) -> list[Constat]:
    """Articles abandonnés et articles de remplacement, comme les contrôles 502044 à 502047 d'EPLAN : remplacement
    inconnu (502047), remplacement d'un article qui n'est pas abandonné (502046), chaîne de remplacements qui revient
    sur elle-même (502044), article abandonné sans remplacement (502045, pour information)."""
    c: list[Constat] = []
    for a in liste:
        cle = a.cle
        if a.remplacant is None:
            if a.abandonne:
                c.append(info("bibliotheque.remplacant", msg("bibliotheque.remplacant.sans"), cle))
            continue
        if a.remplacant not in articles:
            c.append(erreur("bibliotheque.remplacant", msg("bibliotheque.remplacant.inconnu", article=a.remplacant), cle))
            continue
        if not a.abandonne:
            c.append(avertissement("bibliotheque.remplacant", msg("bibliotheque.remplacant.pas_abandonne", article=a.remplacant), cle))
        vus = [cle]
        suivant = articles.get(a.remplacant)
        while suivant is not None and suivant.cle not in vus:
            vus.append(suivant.cle)
            suivant = articles.get(suivant.remplacant) if suivant.remplacant else None
        if suivant is not None:
            c.append(erreur("bibliotheque.remplacant", msg("bibliotheque.remplacant.cercle", chaine=" → ".join([*vus, suivant.cle])), cle))
    return c


def _verifier_article(
    a: Article,
    fabricants: set[str],
    fournisseurs: set[str],
    definitions: dict[str, DefinitionFonction],
    articles: dict[str, Article],
    schemas: dict[str, SchemaIdentifiant],
    proprietaires: dict[tuple[str, str], str],
) -> list[Constat]:
    c: list[Constat] = []
    cle = a.cle
    if a.fabricant not in fabricants:
        c.append(erreur("bibliotheque.reference", msg("bibliotheque.reference.fabricant_inconnu", fabricant=a.fabricant), cle))
    if not a.categorie:
        c.append(avertissement("bibliotheque.categorie_vide", msg("bibliotheque.categorie_vide"), cle))
    c += _verifier_modele_3d(a)
    for schema, valeur in a.valeurs_identifiants():
        if schema not in schemas:
            c.append(erreur("bibliotheque.identifiant", msg("bibliotheque.identifiant.schema_identifiant", schema=schema), cle))
            continue
        probleme = verifier_identifiant(schemas[schema], valeur)
        if probleme:
            c.append(erreur("bibliotheque.identifiant", probleme, cle))
        cle_id = (schema, normaliser_identifiant(schemas[schema], valeur))
        if cle_id in proprietaires and proprietaires[cle_id] != cle:
            c.append(erreur("bibliotheque.identifiant", msg("bibliotheque.identifiant.deja_porte",
                                                            schema=schema, valeur=valeur, proprietaires=proprietaires[cle_id]), cle))
        proprietaires.setdefault(cle_id, cle)
    for o in a.offres:
        if o.fournisseur not in fournisseurs:
            c.append(erreur("bibliotheque.reference", msg("bibliotheque.reference.fournisseur_inconnu", fournisseur=o.fournisseur), cle))
    c += _doublons(msg("bibliotheque.quoi.article_offres", cle=cle), (o.fournisseur for o in a.offres))
    for comp in a.composition:
        if comp.article not in articles:
            c.append(erreur("bibliotheque.reference", msg("bibliotheque.reference.composant_inconnu", article=comp.article), cle))
        elif comp.article == cle:
            c.append(erreur("bibliotheque.composition", msg("bibliotheque.composition"), cle))
    for acc in a.accessoires:
        if acc.article not in articles:
            c.append(erreur("bibliotheque.reference", msg("bibliotheque.reference.accessoire_inconnu", article=acc.article), cle))
        elif acc.article == cle:
            c.append(erreur("bibliotheque.accessoire", msg("bibliotheque.accessoire"), cle))
    c += _doublons(msg("bibliotheque.quoi.article_fonctions", cle=cle), (f.nom for f in a.fonctions))
    principales = [f for f in a.fonctions if f.principale]
    if len(principales) > 1:
        c.append(erreur("bibliotheque.fonction", msg("bibliotheque.fonction.plusieurs_fonctions"), cle))
    elif a.fonctions and not principales:
        c.append(avertissement("bibliotheque.fonction", msg("bibliotheque.fonction.aucune_fonction"), cle))
    # Désignations de point en double (deux « + ») : admises comme dans EPLAN, signalées sur l'appareil du projet
    # (`appareil.point_double`), pas refusées dans la bibliothèque.
    for f in a.fonctions:
        d = definitions.get(f.definition)
        if d is None:
            c.append(erreur("bibliotheque.reference", msg("bibliotheque.reference.definition_inconnue", definition=f.definition), f"{cle} {f.nom}"))
            continue
        logiques = {p.nom for p in d.points_logiques}
        for p in f.points:
            if logiques and p.point not in logiques:
                c.append(erreur("bibliotheque.fonction", msg("bibliotheque.fonction.point_absent", point=p.point, code=d.code), f"{cle} {f.nom}"))
    # Câble (comme EPLAN) : une définition de câble principale, des conducteurs désignés (couleur ou numéro).
    types = {f.nom: definitions[f.definition].type for f in a.fonctions if f.definition in definitions}
    if "definition_cable" in types.values():
        if not any(f.principale and types.get(f.nom) == "definition_cable" for f in a.fonctions):
            c.append(erreur("bibliotheque.cable", msg("bibliotheque.cable.definition_cable"), cle))
        conducteurs = [f for f in a.fonctions if types.get(f.nom) in ("conducteur", "blindage")]
        if not conducteurs:
            c.append(avertissement("bibliotheque.cable", msg("bibliotheque.cable.cable_conducteur"), cle))
        for f in conducteurs:
            if not f.designation:
                c.append(erreur("bibliotheque.cable", msg("bibliotheque.cable.conducteur_designation", nom=f.nom), cle))
        c += _doublons(msg("bibliotheque.quoi.article_conducteurs", cle=cle), (f.designation for f in conducteurs if f.designation))
        c += _verifier_confection(a, types, definitions, articles)
    elif any(t in ("conducteur", "blindage") for t in types.values()):
        c.append(erreur("bibliotheque.cable", msg("bibliotheque.cable.conducteur_hors"), cle))
    # Fiche (comme EPLAN) : une définition de fiche principale, des broches désignées ; une broche mâle et
    # une broche femelle de même désignation forment une paire, une paire n'a pas d'autre moitié.
    broches = [f for f in a.fonctions if types.get(f.nom) in TYPES_BROCHE]
    if "definition_fiche" in types.values():
        if not any(f.principale and types.get(f.nom) == "definition_fiche" for f in a.fonctions):
            c.append(erreur("bibliotheque.fiche", msg("bibliotheque.fiche.definition_fiche"), cle))
        if not broches:
            c.append(avertissement("bibliotheque.fiche", msg("bibliotheque.fiche.fiche_broche"), cle))
        for f in broches:
            if not f.designation:
                c.append(erreur("bibliotheque.fiche", msg("bibliotheque.fiche.broche_designation", nom=f.nom), cle))
        c += [erreur("bibliotheque.fiche", msg("bibliotheque.fiche.broche_double", d=d), cle) for d in doublons_broches(
            (f.designation, types[f.nom]) for f in broches if f.designation)]
    elif broches:
        c.append(erreur("bibliotheque.fiche", msg("bibliotheque.fiche.broche_hors"), cle))
    # Automate (comme EPLAN) : une boîte d'automate principale, des points de connexion automate désignés,
    # une adresse de départ entière si l'article la donne.
    points = [f for f in a.fonctions if types.get(f.nom) in TYPES_POINT_AUTOMATE]
    if "boite_automate" in types.values():
        if not any(f.principale and types.get(f.nom) == "boite_automate" for f in a.fonctions):
            c.append(erreur("bibliotheque.automate", msg("bibliotheque.automate.boite_automate"), cle))
        if not points:
            c.append(avertissement("bibliotheque.automate", msg("bibliotheque.automate.carte_automate"), cle))
        for f in points:
            if not f.designation:
                c.append(erreur("bibliotheque.automate", msg("bibliotheque.automate.point_connexion_automate", nom=f.nom), cle))
        c += _doublons(msg("bibliotheque.quoi.article_points_automate", cle=cle), (f.designation for f in points if f.designation))
        depart = a.attributs.get("adresse_depart")
        if depart is not None and not (isinstance(depart.valeur, int | float) and depart.valeur == int(depart.valeur) >= 0):
            c.append(erreur("bibliotheque.automate", msg("bibliotheque.automate.adresse_depart", depart=depart), cle))
    elif points:
        c.append(erreur("bibliotheque.automate", msg("bibliotheque.automate.point_connexion"), cle))
    return c


def _verifier_modele_3d(a: Article) -> list[Constat]:
    """Modèle 3D (Pro Panel, étape 4) dont la boîte englobante s'écarte des dimensions de l'article de plus de 1 mm
    et 5 % : les collisions se calculent sur les dimensions de l'article, pas sur le modèle. Sur un rail, le modèle
    peut dépasser vers l'arrière de la profondeur du profil (son crochet entre dans le rail)."""
    m, d = a.modele_3d, a.dimensions
    if m is not None and m.boite is None and m.fichier.lower().endswith((".stp", ".step")):
        return [avertissement("bibliotheque.modele_3d_step", msg("bibliotheque.modele_3d_step", fichier=m.fichier), a.cle)]
    if m is None or m.boite is None or d is None:
        return []
    from tableau.bibliotheque.modeles_3d import PROFIL_RAIL_MAX

    cotes = [m.boite[1][i] - m.boite[0][i] for i in range(3)]
    voulues = [d.largeur, d.hauteur, d.profondeur]
    # Appareil clipsé sur un rail : sa profondeur est comptée au-dessus du rail, le crochet du modèle plonge en
    # plus dans le profil chapeau (au plus PROFIL_RAIL_MAX mm, 15 pour un rail de 35, 5,5 pour un rail de 15).
    crochet = PROFIL_RAIL_MAX.get(a.fixation or "", 0.0)
    ecarts = [x - v for x, v in zip(cotes, voulues, strict=True)]
    tolerances = [max(1.0, 0.05 * v) for v in voulues]
    if all(abs(e) <= t for e, t in zip(ecarts[:2], tolerances[:2], strict=True)) and \
            -tolerances[2] <= ecarts[2] <= tolerances[2] + crochet:
        return []
    f = lambda v: f"{round(v, 1):g}"  # noqa: E731
    return [avertissement("bibliotheque.modele_3d", msg("bibliotheque.modele_3d", fichier=m.fichier, cotes=" × ".join(map(f, cotes)),
                                                        cotes2=" × ".join(map(f, voulues))), a.cle)]


def _verifier_confection(a: Article, types: dict[str, str], definitions: dict, articles: dict) -> list[Constat]:
    """Câble confectionné (comme EPLAN, contrôle 501039) : fiches de l'article connues et de type fiche, noms
    uniques ; brochage (`debut`, `fin`) des conducteurs vers une broche existante d'une fiche de l'article ;
    rôle et brochage réservés aux conducteurs."""
    cle = a.cle
    c: list[Constat] = []
    c += _doublons(msg("bibliotheque.quoi.article_fiches", cle=cle), (x.nom for x in a.fiches))
    broches: dict[str, set[str]] = {}
    for x in a.fiches:
        fiche = articles.get(x.article)
        if fiche is None:
            c.append(erreur("bibliotheque.reference", msg("bibliotheque.reference.fiche_article", nom=x.nom, article=x.article), cle))
            continue
        types_fiche = {g.nom: definitions[g.definition].type for g in fiche.fonctions if g.definition in definitions}
        if "definition_fiche" not in types_fiche.values():
            c.append(erreur("bibliotheque.cable", msg("bibliotheque.cable.fiche_fiche", nom=x.nom, article=x.article), cle))
            continue
        broches[x.nom] = {g.designation for g in fiche.fonctions if types_fiche.get(g.nom) in TYPES_BROCHE and g.designation}
    pris: list[str] = []
    for f in a.fonctions:
        t = types.get(f.nom)
        if (f.debut or f.fin or f.role or f.paire or f.blinde_par) and t not in ("conducteur", "blindage"):
            c.append(erreur("bibliotheque.cable", msg("bibliotheque.cable.role_brochage", nom=f.nom), cle))
            continue
        if f.blinde_par is not None and not any(types.get(g.nom) == "blindage" and (g.designation or g.nom) == f.blinde_par
                                                for g in a.fonctions if g is not f):
            c.append(erreur("bibliotheque.cable", msg("bibliotheque.cable.blinde_par", nom=f.nom, blindage=f.blinde_par), cle))
        for bout in (f.debut, f.fin):
            if bout is None:
                continue
            nom, broche = bout.split(":", 1)
            if nom not in broches and not any(x.nom == nom for x in a.fiches):
                c.append(erreur("bibliotheque.cable", msg("bibliotheque.cable.conducteur_fiche", nom=f.nom, nom2=nom), cle))
            elif nom in broches and broche not in broches[nom]:
                c.append(erreur("bibliotheque.cable", msg("bibliotheque.cable.conducteur_broche", nom=f.nom, bout=bout), cle))
            pris.append(bout)
    c += _doublons(msg("bibliotheque.quoi.article_brochage", cle=cle), pris)
    return c


TYPES_POINT_AUTOMATE = ("entree_binaire", "sortie_binaire", "entree_analogique", "sortie_analogique", "alimentation_automate",
                        "bus_automate")


TYPES_BROCHE = ("broche_male", "broche_femelle", "broche_paire")


def doublons_broches(broches: Iterable[tuple[str, str]]) -> list[str]:
    """Désignations de broche en double : deux broches de même type, ou une paire et une autre broche.
    Une broche mâle et une broche femelle de même désignation forment une paire : pas de doublon."""
    par_designation: dict[str, list[str]] = {}
    for designation, type_ in broches:
        par_designation.setdefault(designation, []).append(type_)
    return [d for d, ts in par_designation.items()
            if len(ts) != len(set(ts)) or ("broche_paire" in ts and len(ts) > 1)]


def _verifier_symbole(s: Symbole, definitions: dict[str, DefinitionFonction], moteur: MoteurStandard | None) -> list[Constat]:
    c = [erreur("bibliotheque.symbole", p, s.code) for p in verifier_svg(s.geometrie)]
    c += [avertissement("bibliotheque.symbole", p, s.code) for p in svg_omis(s.geometrie)]
    c += _doublons(msg("bibliotheque.quoi.symbole_ports", code=s.code), (p.nom for p in s.ports))
    par_place: dict[tuple[float, float], list[str]] = {}
    for p in s.ports:  # points doublés (« doppelte Anschlusspunkte » d'EPLAN) : deux ports au même endroit
        par_place.setdefault((p.x, p.y), []).append(p.nom)
    c += [erreur("bibliotheque.symbole", msg("bibliotheque.symbole.ports_superposes", liste=", ".join(noms), x=x, y=y), s.code)
          for (x, y), noms in par_place.items() if len(noms) > 1]
    d = definitions.get(s.definition)
    if d is None:
        return c + [erreur("bibliotheque.reference", msg("bibliotheque.reference.definition_inconnue", definition=s.definition), s.code)]
    logiques = {p.nom for p in d.points_logiques}
    for p in s.ports:
        if p.point not in logiques:
            c.append(erreur("bibliotheque.symbole", msg("bibliotheque.symbole.port_point", nom=p.nom, point=p.point, code=d.code), s.code))
        if p.x % s.grille or p.y % s.grille:
            c.append(avertissement("bibliotheque.symbole", msg("bibliotheque.symbole.port_hors", nom=p.nom, grille=s.grille), s.code))
    for lettre, dessin in s.dessins.items():  # graphique propre à une variante, comme EPLAN
        if lettre == "A":
            c.append(erreur("bibliotheque.variante", msg("bibliotheque.variante.dessin_propre"), s.code))
        elif lettre not in s.admises:
            c.append(erreur("bibliotheque.variante", msg("bibliotheque.variante.dessin_propre_variante",
                                                         lettre=lettre, liste=' '.join(s.admises)), s.code))
        c += [erreur("bibliotheque.variante", msg("bibliotheque.variante.variante", lettre=lettre, p=p), s.code) for p in verifier_svg(dessin)]
        c += [avertissement("bibliotheque.variante", msg("bibliotheque.variante.variante", lettre=lettre, p=p), s.code)
              for p in svg_omis(dessin)]
    if s.image_contacts is not None:  # variante « image des contacts » d'EPLAN
        c += [erreur("bibliotheque.variante", msg("bibliotheque.variante.image_contacts", p=p), s.code)
              for p in verifier_svg(s.image_contacts)]
        c += [avertissement("bibliotheque.variante", msg("bibliotheque.variante.image_contacts", p=p), s.code)
              for p in svg_omis(s.image_contacts)]
    manquants = logiques - {p.point for p in s.ports}
    if manquants and s.representation != "unifilaire":  # un symbole unifilaire tient tous les pôles en un trait
        c.append(avertissement("bibliotheque.symbole", msg("bibliotheque.symbole.points_port", liste=sorted(manquants)), s.code))
    if moteur is not None and d.nature_conducteurs:
        for cote, roles in ordre_ports(s, d).items():
            c += moteur.conducteurs.verifier_ordre(d.nature_conducteurs, roles, f"{s.code} ({cote})")
    return c


# --- macros -------------------------------------------------------------------------------

PAS = 2.5


def _hors_grille(v: float | None) -> bool:
    return v is not None and not isinstance(v, str) and abs(round(v / PAS) * PAS - v) > 1e-6  # variable : à l'insertion


SIGNAUX_MACRO = {"DI": "entree_binaire", "DO": "sortie_binaire", "AI": "entree_analogique", "AO": "sortie_analogique",
                 "alimentation": "alimentation_automate", "bus": "bus_automate"}
TYPES_BROCHES_MACRO = {"male": "broche_male", "femelle": "broche_femelle", "paire": "broche_paire"}


def _premiere_definition(b: Bibliotheque, type_: str) -> str | None:
    return next((d.code for d in sorted(b.definitions, key=lambda d: d.code) if d.type == type_), None)


def _fonctions_macro(a: AppareilMacro, b: Bibliotheque) -> tuple[list[tuple[str, str | None, str | None]], str | None] | None:
    """Fonctions qu'aura l'appareil inséré : (nom, désignation, code de définition), et la définition de la
    fonction principale. `None` si l'article n'est pas résolu (variable sans valeur)."""
    fonctions: list[tuple[str, str | None, str | None]] = []
    principale: str | None = None
    if a.article:
        if "{" in a.article:
            return None
        art = b.article(a.article)
        if art is None:
            return None
        for g in art.fonctions:
            fonctions.append((g.nom, g.designation, g.definition))
        principale = next((g.definition for g in art.fonctions if g.principale), None)
        if not art.fonctions:
            fonctions.append(("appareil", None, None))
    elif a.definition:
        fonctions.append((a.definition, None, a.definition))
        principale = a.definition
    elif a.bornes:
        d = _premiere_definition(b, TypeFonction.DEFINITION_BORNIER)
        fonctions.append((d or "appareil", None, d))
        principale = d
    elif a.broches:
        d = _premiere_definition(b, TypeFonction.DEFINITION_FICHE)
        fonctions.append((d or "appareil", None, d))
        principale = d
    elif any(x.type for x in a.points_automate):
        d = _premiere_definition(b, TypeFonction.BOITE_AUTOMATE)
        fonctions.append((d or "appareil", None, d))
        principale = d
    else:
        fonctions.append(("appareil", None, None))
    n = 1
    for bm in a.bornes:
        art = b.article(bm.article)
        debut = bm.debut if bm.debut is not None else n
        for i in range(bm.nombre):
            for g in (art.fonctions if art else []):
                fonctions.append((g.nom, str(debut + i), g.definition))
        n = debut + bm.nombre
    for br in a.broches:
        d = br.definition or _premiere_definition(b, TYPES_BROCHES_MACRO[br.type])
        debut = br.debut if br.debut is not None else 1
        fonctions += [(str(debut + i), str(debut + i), d) for i in range(br.nombre)]
    for pa in a.points_automate:
        if pa.type:
            fonctions.append((pa.designation, pa.designation, _premiere_definition(b, SIGNAUX_MACRO[pa.type])))
    for f in a.fonctions:
        fonctions.append((f.nom or f.definition, f.designation, f.definition))
    return fonctions, principale


def _verifier_contexte(m: Macro, b: Bibliotheque, moteur: MoteurStandard | None, valeurs: dict[str, str]) -> list[Constat]:
    """Contrôles des références, une fois les variables remplacées par `valeurs` (les textes où il
    reste une variable sans valeur ne sont pas contrôlés)."""
    c: list[Constat] = []
    definitions = {d.code: d for d in b.definitions}
    symboles: dict[str, list[str]] = {}
    par_code = {s.code: s for s in b.symboles}
    for s in b.symboles:
        symboles.setdefault(s.definition, []).append(s.code)
    for code_variante in [v.code for v in m.variantes]:
        try:
            appareils, variante = _resolue(m, code_variante, valeurs)
        except ValueError as exc:  # valeur numérique d'une variable qui n'est pas un nombre valable
            c.append(erreur("bibliotheque.macro", str(exc), f"macro {m.code}"))
            continue
        par_id = {a.identifiant: a for a in appareils}
        for a in appareils if code_variante == m.variantes[0].code else []:
            objet = f"macro {m.code} {a.identifiant}"
            if "{" not in a.identifiant and moteur is not None:
                c += [erreur("bibliotheque.macro", msg("bibliotheque.macro.repere",
                                                       identifiant=a.identifiant, message=x.message), objet) for x in moteur.reperage.verifier(a.identifiant)]
            cles = [x for x in ([a.article] if a.article else []) + [x.article for x in a.articles] if "{" not in x]
            for cle in cles:
                if b.article(cle) is None:
                    c.append(erreur("bibliotheque.macro", msg("bibliotheque.macro.article_inconnu", cle=cle), objet))
            if a.definition and a.definition not in definitions:
                c.append(erreur("bibliotheque.macro", msg("bibliotheque.macro.definition_inconnue", definition=a.definition), objet))
            for f in a.fonctions:
                if f.definition not in definitions:
                    c.append(erreur("bibliotheque.macro", msg("bibliotheque.macro.definition_inconnue", definition=f.definition), objet))
            for bm in a.bornes:
                if "{" in bm.article:
                    continue
                art = b.article(bm.article)
                if art is None:
                    c.append(erreur("bibliotheque.macro", msg("bibliotheque.macro.article_borne", article=bm.article), objet))
                elif not any(definitions.get(g.definition) and definitions[g.definition].type == TypeFonction.BORNE for g in art.fonctions):
                    c.append(erreur("bibliotheque.macro", msg("bibliotheque.macro.article_borne2", article=bm.article), objet))
            if a.bornes and a.article:
                c.append(erreur("bibliotheque.macro", msg("bibliotheque.macro.bornier_bornes"), objet))
            if a.cable is not None and (w := par_id.get(a.cable)) is not None and w.article and "{" not in w.article:
                art = b.article(w.article)
                if art is not None and a.fiche_cable not in {x.nom for x in art.fiches}:
                    c.append(erreur("bibliotheque.macro", msg("bibliotheque.macro.fiche_absente",
                                                              fiche_cable=a.fiche_cable, article=w.article), objet))
            fm = _fonctions_macro(a, b)
            if fm is not None:
                designations = {ds for _, ds, _ in fm[0] if ds}
                for pa in a.points_automate:
                    if pa.type is None and "{" not in pa.designation and pa.designation not in designations:
                        c.append(erreur("bibliotheque.macro", msg("bibliotheque.macro.point_connexion", designation=pa.designation), objet))
        for contenu in variante.contenus():
            for rep in [*contenu.placements, *contenu.boites_noires]:
                objet = f"macro {m.code} variante {variante.code} {rep.appareil}"
                if "{" in rep.appareil:
                    continue
                a = par_id.get(rep.appareil)
                if a is None:
                    c.append(erreur("bibliotheque.macro", msg("bibliotheque.macro.appareil_absent", appareil=rep.appareil), objet))
                    continue
                fm = _fonctions_macro(a, b)
                if fm is None:
                    continue
                fonctions, principale = fm
                memes = [d for n, ds, d in fonctions if ds == rep.designation and (rep.fonction is None or n == rep.fonction)
                         and (rep.definition is None or d == rep.definition)]
                if rep.fonction is None and rep.designation is None and rep.definition is None:
                    code_def = principale
                elif memes:
                    code_def = memes[0]
                else:
                    noms = sorted({f"{n}" + (f":{ds}" if ds else "") for n, ds, _ in fonctions})
                    precisions = msg(
                        "bibliotheque.macro.precisions",
                        designation=msg("bibliotheque.macro.precision_designation", designation=rep.designation) if rep.designation else "",
                        definition=msg("bibliotheque.macro.precision_definition", definition=rep.definition) if rep.definition else "")
                    c.append(erreur("bibliotheque.macro", msg("bibliotheque.macro.fonction_absente", fonction=rep.fonction,
                                                             precisions=precisions, liste=", ".join(noms)), objet))
                    continue
                if isinstance(rep, PlacementMacro):
                    candidats = symboles.get(code_def or "", [])
                    if rep.symbole is not None and rep.symbole not in candidats:
                        c.append(erreur("bibliotheque.macro", msg("bibliotheque.macro.symbole_inconnu",
                                                                  symbole=rep.symbole, code_def=code_def), objet))
                    elif rep.symbole is None and not candidats:
                        c.append(erreur("bibliotheque.macro", msg("bibliotheque.macro.aucun_symbole", code_def=code_def), objet))
                    elif (sy := par_code.get(rep.symbole or candidats[0])) is not None and rep.variante not in sy.admises:
                        c.append(erreur("bibliotheque.variante", msg("bibliotheque.variante.variante_non",
                                                                     variante=rep.variante, code=sy.code, liste=' '.join(sy.admises)), objet))
            for t in [*contenu.traits_cable, *contenu.blindages]:
                a = par_id.get(t.appareil)
                objet = f"macro {m.code} variante {variante.code} {t.appareil}"
                if "{" in t.appareil:
                    continue
                if a is None:
                    c.append(erreur("bibliotheque.macro", msg("bibliotheque.macro.cable_absent", appareil=t.appareil), objet))
                elif a.article and "{" not in a.article and (art := b.article(a.article)) is not None and not any(
                        definitions.get(g.definition) and definitions[g.definition].type == TypeFonction.DEFINITION_CABLE for g in art.fonctions):
                    c.append(erreur("bibliotheque.macro", msg("bibliotheque.macro.article_cable", article=a.article), objet))
            designations = {o.designation for o in contenu.objets_implantation if o.designation}
            for q in contenu.appareils_implantation:
                objet = f"macro {m.code} variante {variante.code} {q.appareil}"
                if "{" not in q.appareil and q.appareil not in par_id:
                    c.append(erreur("bibliotheque.macro", msg("bibliotheque.macro.appareil_absent", appareil=q.appareil), objet))
                if q.rail is not None and q.rail not in designations:
                    c.append(erreur("bibliotheque.macro", msg("bibliotheque.macro.rail_absent", rail=q.rail), objet))
            for o in contenu.objets_implantation:
                objet = f"macro {m.code} variante {variante.code}"
                if o.article and "{" not in o.article and b.article(o.article) is None:
                    c.append(erreur("bibliotheque.macro", msg("bibliotheque.macro.article_inconnu2", article=o.article), objet))
                for acc in o.accessoires:  # un accessoire ne se pose que sur un rail
                    if o.type != "rail":
                        c.append(erreur("bibliotheque.macro",
                                        msg("bibliotheque.macro.accessoire_seul", type=acc.type, valeur=o.designation or o.type), objet))
                    if acc.article and "{" not in acc.article and b.article(acc.article) is None:
                        c.append(erreur("bibliotheque.macro", msg("bibliotheque.macro.article_inconnu2", article=acc.article), objet))
                    source = (acc.de or "rail").partition(":")[0]
                    if source != "rail" and "{" not in source and source not in par_id:
                        c.append(erreur("bibliotheque.macro", msg("bibliotheque.macro.accessoire_appareil", de=acc.de), objet))
        for x in variante.affectations:
            objet = f"macro {m.code} variante {variante.code} {x.cable}:{x.conducteur}"
            for ref in (x.cable, x.de.rsplit(":", 1)[0], x.vers.rsplit(":", 1)[0]):
                if "{" not in ref and ref not in par_id:
                    c.append(erreur("bibliotheque.macro", msg("bibliotheque.macro.appareil_absent_macro", ref=ref), objet))
    return c


def _resolue(m: Macro, variante: str, valeurs: dict[str, str]):
    """Appareils et variante, variables remplacées là où `valeurs` en donne une (une valeur numérique sans valeur
    reste la variable ; une valeur qui n'est pas un nombre valable lève `ErreurMacro`)."""
    from tableau.bibliotheque.macros import _proprietes_numeriques, substituer, valider

    v = m.variante(variante)
    appareils = [valider(AppareilMacro, _proprietes_numeriques(a.model_dump(mode="json"), valeurs, False), m.code, a.identifiant)
                 for a in m.appareils]
    return appareils, valider(VarianteMacro, substituer(v.model_dump(mode="json"), valeurs, False), m.code, f"variante {variante}")


def verifier_macro(m: Macro, b: Bibliotheque, moteur: MoteurStandard | None = None) -> list[Constat]:
    """Variables déclarées, jeux de valeurs, variantes, références (articles, fonctions du modèle de
    l'article, symboles, appareils de la macro) et coordonnées sur la grille."""
    from tableau.bibliotheque.macros import variables_utilisees

    objet = f"macro {m.code}"
    c: list[Constat] = []
    declarees = {v.nom for v in m.variables}
    c += _doublons(msg("bibliotheque.quoi.macro_variables", code=m.code), (v.nom for v in m.variables))
    c += _doublons(msg("bibliotheque.quoi.macro_jeux", code=m.code), (j.nom for j in m.jeux))
    c += _doublons(msg("bibliotheque.quoi.macro_variantes", code=m.code), (v.code for v in m.variantes))
    c += _doublons(msg("bibliotheque.quoi.macro_appareils", code=m.code), (a.identifiant for a in m.appareils))
    for nom in sorted(variables_utilisees(m) - declarees):
        c.append(erreur("bibliotheque.macro", msg("bibliotheque.macro.variable_non", nom=nom), objet))
    for j in m.jeux:
        for nom in sorted(set(j.valeurs) - declarees):
            c.append(erreur("bibliotheque.macro", msg("bibliotheque.macro.jeu_variable", nom=j.nom, nom2=nom), objet))
    for v in m.variantes:
        ov = f"{objet} variante {v.code}"
        direct = any((v.placements, v.boites_noires, v.liaisons, v.lignes_liaison, v.interruptions, v.potentiels, v.definitions_liaison, v.coupures, v.objets,
                      v.traits_cable, v.blindages, v.objets_implantation, v.appareils_implantation, v.objets_topologie))
        if m.type == "page" and v.cadre is not None:
            c.append(erreur("bibliotheque.macro", msg("bibliotheque.macro.macro_page"), ov))
        if m.type in ("fenetre", "symbole") and v.pages:
            c.append(erreur("bibliotheque.macro", msg("bibliotheque.macro.macro_pages_fenetre") if m.type == "fenetre" else msg("bibliotheque.macro.macro_pages_symbole"), ov))
        if m.type == "symbole":  # Symbolmakro d'EPLAN : une seule représentation, insérée comme un symbole
            if len(v.placements) + len(v.boites_noires) != 1:
                c.append(erreur("bibliotheque.macro", msg("bibliotheque.macro.macro_symbole"), ov))
            if any((v.liaisons, v.lignes_liaison, v.interruptions, v.potentiels, v.definitions_liaison, v.coupures, v.traits_cable, v.blindages,
                    v.objets_implantation, v.appareils_implantation, v.objets_topologie)):
                c.append(erreur("bibliotheque.macro", msg("bibliotheque.macro.macro_symbole_sa"), ov))
        if m.type == "page" and (not v.pages or direct):
            c.append(erreur("bibliotheque.macro", msg("bibliotheque.macro.macro_page_decrit"), ov))
        c += _doublons(msg("bibliotheque.quoi.numeros_page", objet=ov), (str(p.numero) for p in v.pages))
        representes = set()
        for contenu in v.contenus():
            for x in [*contenu.placements, *contenu.boites_noires, *contenu.traits_cable, *contenu.blindages, *contenu.appareils_implantation]:
                representes.add(x.appareil)
            for t in [*contenu.traits_cable, *contenu.blindages]:  # sur la grille, comme les liaisons qu'ils coupent
                if any(_hors_grille(e) for e in (t.x1, t.y1, t.x2, t.y2)):
                    quoi = msg("bibliotheque.quoi.trait_cable") if isinstance(t, TraitCableMacro) else msg("bibliotheque.quoi.blindage")
                    c.append(erreur("bibliotheque.macro", msg("bibliotheque.macro.hors_grille", quoi=quoi, appareil=t.appareil, pas=PAS), ov))
            c += _doublons(msg("bibliotheque.quoi.objets_implantation", objet=ov),
                           [o.designation for o in contenu.objets_implantation if o.designation]
                           + [a.designation for o in contenu.objets_implantation for a in o.accessoires if a.designation])
            for groupe in (contenu.placements, contenu.boites_noires, contenu.liaisons, contenu.interruptions,
                           contenu.potentiels, contenu.definitions_liaison, contenu.coupures, contenu.objets):
                for x in groupe:
                    mesures = [x.x, x.y] + ([x.largeur, x.hauteur] if isinstance(x, BoiteNoireMacro) else [])
                    if isinstance(x, BoiteNoireMacro):
                        mesures += [p.position for p in (x.points or [])]
                    if any(_hors_grille(e) for e in mesures):
                        c.append(erreur("bibliotheque.macro", msg("bibliotheque.macro.hors_grille_mm",
                                                                  quoi=type(x).__name__.removesuffix('Macro').lower(), x=x.x, y=x.y, pas=PAS), ov))
        for a in m.appareils:
            if a.cable is not None and a.cable not in {b.identifiant for b in m.appareils}:
                c.append(erreur("bibliotheque.macro", msg("bibliotheque.macro.fiche_cable", identifiant=a.identifiant, cable=a.cable), ov))
            if a.identifiant not in representes and a.cable is None:
                c.append(avertissement("bibliotheque.macro", msg("bibliotheque.macro.appareil_non", identifiant=a.identifiant), ov))
    if c and any(x.gravite.value == "erreur" for x in c):
        return c
    defauts = {v.nom: v.defaut for v in m.variables if v.defaut is not None}
    contextes = [defauts] + [{**defauts, **j.valeurs} for j in m.jeux]
    vus: set[Constat] = set()
    for valeurs in contextes:
        for x in _verifier_contexte(m, b, moteur, valeurs):
            if x not in vus:
                vus.add(x)
                c.append(x)
    return c
