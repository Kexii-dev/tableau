"""Opérations sur les projets (modèle v0.2) : structure, appareils, fonctions, articles, révisions.

Le repère d'appareil est contrôlé par la syntaxe du standard à la saisie ; un doublon est un
**constat** (`db.controles`), comme dans EPLAN.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from datetime import date
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from tableau.constats import Constat, Gravite, msg
from tableau.db import journal as _journal  # noqa: F401  (branche le journal automatique)
from tableau.db.base import maintenant
from tableau.db.bibliotheque import Article, DefinitionFonction
from tableau.db.depot import ErreurDepot, moteur_de, version_active
from tableau.db.depot_bibliotheque import article_par_cle, articles_par_reference
from tableau.db.modeles import Profil
from tableau.db.projets import (
    ASPECTS,
    ASPECTS_APPAREIL,
    COLONNES_ASPECT,
    Appareil,
    ArticleFonction,
    Fonction,
    PointConnexion,
    Projet,
    RepereStructure,
    Revision,
    TYPES_BROCHE,
    TYPES_POINT_AUTOMATE,
    StatutRevision,
    texte_structure,
)
from tableau.standard.moteur import MoteurStandard
from tableau.standard.revision import Evenement


def _verifier_bloquants(constats: list[Constat], message: str, projet: Projet | None = None) -> None:
    """Refuse l'action s'il reste une erreur, **une fois le schéma de vérification du projet appliqué** :
    une règle désactivée ou abaissée dans le schéma ne bloque plus (comme les Prüfläufe d'EPLAN)."""
    if projet is not None:
        from tableau.db.controles import controles_du_projet

        constats = controles_du_projet(projet)[0].appliquer(constats, mode=None)
    bloquants = [c for c in constats if c.gravite is Gravite.ERREUR]
    if bloquants:
        raise ErreurDepot(msg("refus.projets.verifier_bloquants", message=message, message2=bloquants[0].message), bloquants)


def moteur_projet(projet: Projet) -> MoteurStandard:
    return moteur_de(projet.version_standard)


# --- projet ---------------------------------------------------------------------------------


def creer_projet(
    session: Session, code_profil: str, code: str, titre: str, langue: str | None = None,
    proprietes: Mapping[str, Any] | None = None,
) -> Projet:
    """Crée un projet sur la version active du standard du profil."""
    version = version_active(session, code_profil)
    profil = version.profil
    if projet_par_code(session, profil, code, obligatoire=False) is not None:
        raise ErreurDepot(msg("refus.projets.creer_projet", code=code))
    langues = version.contenu["organisation"]["langues"]
    langue = langue or version.contenu["organisation"]["langue_defaut"]
    if langue not in langues:
        raise ErreurDepot(msg("refus.projets.creer_projet.2", langue=langue, langues=langues))
    projet = Projet(profil=profil, code=code, titre=titre, langue=langue, version_standard=version, proprietes={})
    projet.proprietes = {k: v for k, v in proprietes_controlees(projet, "projet", dict(proprietes or {})).items()
                         if v is not None and not (isinstance(v, str) and not v.strip())}
    session.add(projet)
    session.flush()
    return projet


INCHANGE: Any = object()
"""Valeur par défaut d'un réglage laissé tel quel (`None` a un sens : suivre le standard)."""


def modifier_projet(session: Session, projet: Projet, titre: str | None = None,
                    proprietes: Mapping[str, Any] | None = None, *, traduction_saisie: Any = INCHANGE) -> Projet:
    """Propriétés du projet (« Projekteigenschaften » d'EPLAN) : `titre` (vide refusé), `proprietes` fusionnées dans les
    propriétés libres (client, numéro de commande… lues par le cartouche et les rapports) ; une valeur vide ou `None`
    retire la propriété. Le code (identifiant, noms de fichiers) et la langue du projet ne changent pas ici.
    `traduction_saisie` : traduction à la saisie du projet (vrai, faux, ou `None` : le réglage du standard)."""
    if traduction_saisie is not INCHANGE:
        projet.traduction_saisie = None if traduction_saisie is None else bool(traduction_saisie)
    if titre is not None:
        titre = str(titre).strip()
        if not titre:
            raise ErreurDepot(msg("refus.projets.modifier_projet.titre"))
        projet.titre = titre
    if proprietes is not None:
        nouvelles = dict(projet.proprietes or {})
        proprietes = proprietes_controlees(projet, "projet", {str(k).strip(): v for k, v in proprietes.items()})
        for cle, valeur in proprietes.items():
            cle = str(cle).strip()
            if not cle:
                raise ErreurDepot(msg("refus.projets.modifier_projet.cle"))
            if valeur is None or (isinstance(valeur, str) and not valeur.strip()):
                nouvelles.pop(cle, None)
            else:
                nouvelles[cle] = valeur.strip() if isinstance(valeur, str) else valeur
        projet.proprietes = nouvelles
    session.flush()
    return projet


def projet_par_code(session: Session, profil: Profil, code: str, obligatoire: bool = True) -> Projet | None:
    p = session.scalar(select(Projet).where(Projet.profil_id == profil.id, Projet.code == code))
    if p is None and obligatoire:
        raise ErreurDepot(msg("refus.projets.projet_par_code", code=code))
    return p


# --- structure --------------------------------------------------------------------------------

_MORCEAU = re.compile(r"(==|=|\+\+|\+|&|#)([^=+&#\-:]+)")
_CODE_STRUCTURE = re.compile(r"^[A-Za-z0-9_.]+$")


def lire_structure(texte: str | None) -> dict[str, str]:
    """`=A1+S01&EFS` → {"=": "A1", "+": "S01", "&": "EFS"}."""
    if not texte:
        return {}
    resultat: dict[str, str] = {}
    reste = texte.strip()
    pos = 0
    for m in _MORCEAU.finditer(reste):
        if m.start() != pos:
            break
        aspect, code = m.group(1), m.group(2).strip()
        if aspect in resultat:
            raise ErreurDepot(msg("refus.projets.lire_structure.2", texte=texte, aspect=aspect))
        resultat[aspect] = code
        pos = m.end()
    if pos != len(reste):
        raise ErreurDepot(msg("refus.projets.lire_structure", texte=texte))
    return resultat


def repere_structure(session: Session, projet: Projet, aspect: str, code: str, description: Mapping[str, str] | str | None = None,
                     creer: bool = True) -> RepereStructure:
    if aspect not in ASPECTS:
        raise ErreurDepot(msg("refus.projets.repere_structure", aspect=aspect, liste=' '.join(ASPECTS)))
    if not _CODE_STRUCTURE.match(code):
        raise ErreurDepot(msg("refus.projets.repere_structure.2", code=code))
    r = next((x for x in projet.structures if x.aspect == aspect and x.code == code), None)
    if r is None:
        if not creer:
            raise ErreurDepot(msg("refus.projets.repere_structure.3", aspect=aspect, code=code))
        r = RepereStructure(aspect=aspect, code=code, ordre=len([x for x in projet.structures if x.aspect == aspect]))
        projet.structures.append(r)
        session.add(r)
    if description is not None:
        r.description = {projet.langue: description} if isinstance(description, str) else dict(description)
    session.flush()
    return r


def modifier_repere_structure(session: Session, projet: Projet, aspect: str, code: str, nouveau_code: str | None = None,
                              description: Mapping[str, str] | str | None = None) -> RepereStructure:
    """Renomme un repère de structure (`nouveau_code` : partout où il sert, appareils et pages le désignant par
    son identifiant) ou change sa description (vide : effacée)."""
    r = repere_structure(session, projet, aspect, code, creer=False)
    if nouveau_code is not None and nouveau_code.strip() != r.code:
        nouveau_code = nouveau_code.strip().removeprefix(aspect)
        if not _CODE_STRUCTURE.match(nouveau_code):
            raise ErreurDepot(msg("refus.projets.modifier_repere_structure", nouveau_code=nouveau_code))
        if any(x.aspect == aspect and x.code == nouveau_code for x in projet.structures):
            raise ErreurDepot(msg("refus.projets.modifier_repere_structure.2", aspect=aspect, nouveau_code=nouveau_code))
        _renommer_dans_cadres(session, projet, aspect, r.code, nouveau_code)
        from tableau.db.depot_fournitures import suivre_repere_renomme

        suivre_repere_renomme(session, projet, aspect, r.code, nouveau_code)  # fournitures rattachées : par le texte aussi
        r.code = nouveau_code
    if description is not None:
        r.description = ({projet.langue: description} if description else {}) if isinstance(description, str) else dict(description)
    session.flush()
    return r


def _renommer_dans_cadres(session: Session, projet: Projet, aspect: str, ancien: str, nouveau: str) -> None:
    """Les cadres de structure (Strukturkasten) qui portent le repère renommé le suivent (ils le désignent par son
    texte)."""
    from tableau.db.schemas import ObjetGraphique, Page

    for o in session.scalars(select(ObjetGraphique).join(Page).where(Page.projet_id == projet.id,
                                                                      ObjetGraphique.type == "structure")):
        try:
            valeurs = lire_structure(o.contenu)
        except ErreurDepot:
            continue
        if valeurs.get(aspect) == ancien:
            valeurs[aspect] = nouveau
            o.contenu = "".join(f"{a}{valeurs[a]}" for a in ASPECTS if a in valeurs)


def appliquer_structure(session: Session, objet, projet: Projet, structure: str | Mapping[str, str] | None,
                        aspects: Iterable[str] = ASPECTS_APPAREIL, creer: bool = True) -> None:
    """Affecte la structure (texte ou dictionnaire aspect → code) à un appareil ou une page."""
    valeurs = lire_structure(structure) if isinstance(structure, str) or structure is None else dict(structure)
    admis = set(aspects)
    for aspect in valeurs:
        if aspect not in admis:
            raise ErreurDepot(msg("refus.projets.appliquer_structure", aspect=aspect, liste=' '.join(admis)))
    for aspect in admis:
        code = valeurs.get(aspect)
        setattr(objet, COLONNES_ASPECT[aspect], repere_structure(session, projet, aspect, code, creer=creer) if code else None)


# --- appareils ---------------------------------------------------------------------------------


def _article(session: Session, profil: Profil, cle: str | None) -> Article | None:
    """Article du profil par son code `fabricant:reference`. Une référence seule (sans `fabricant:`) est
    acceptée quand un seul article de la bibliothèque la porte (casse ignorée) ; plusieurs : refus."""
    if cle is None:
        return None
    if ":" in cle:
        a = article_par_cle(session, profil, cle)
    else:
        trouves = articles_par_reference(session, profil, cle)
        if len(trouves) > 1:
            raise ErreurDepot(msg("refus.projets.article.ambigu", cle=cle, liste=", ".join(t.cle for t in trouves)))
        a = trouves[0] if trouves else None
    if a is None:
        raise ErreurDepot(msg("refus.projets.article", cle=cle, code=profil.code))
    return a


def appareils_meme_structure(projet: Projet, structure: str) -> list[Appareil]:
    return [a for a in projet.appareils if texte_structure(a) == structure]


def proposer_identifiant(session: Session, projet: Projet, structure: str | Mapping[str, str] | None = None,
                         article: Article | None = None, lettre: str | None = None, page=None,
                         valeurs: Mapping[str, object] | None = None, x: float = 0.0, y: float = 0.0) -> str:
    """Prochain repère libre (`-K3`) pour la lettre de l'article, dans la structure ou le projet.

    Une syntaxe de repère qui porte le folio (`-{blatt}{lettre}{n}`) prend celui de la page de pose (`page`, et la colonne
    du point `x`, `y`), comme EPLAN où l'appareil prend le folio de sa représentation principale ; `valeurs` donne ces
    jetons à défaut de page. Sans eux (appareil créé hors page), refus : le repère est à donner."""
    moteur = moteur_projet(projet)
    if lettre is None and article is not None:
        lettre = moteur.reperage.lettre_pour_categorie(article.categorie.split("/")[0])
    if lettre is None:
        raise ErreurDepot(msg("refus.projets.proposer_identifiant"))
    autres: dict[str, object] = dict(valeurs or {})
    if page is not None:
        from tableau.db.depot_reperes import _valeurs_page

        autres.update(_valeurs_page(page, x, y))
    jetons = moteur.reperage.gabarit_produit.jetons_obligatoires - {"lettre", "n"}
    autres = {k: v for k, v in autres.items() if k in jetons}
    if manquants := moteur.reperage.jetons_manquants(autres):
        raise ErreurDepot(msg("refus.projets.proposer_identifiant.folio", syntaxe=moteur.reperage.regle.syntaxe_produit,
                              liste=", ".join(sorted(manquants))))
    if moteur.reperage.regle.portee_unicite == "projet":
        pris = [a.identifiant for a in projet.appareils]
    else:
        valeurs = lire_structure(structure) if isinstance(structure, str) or structure is None else dict(structure)
        texte = "".join(f"{a}{valeurs[a]}" for a in ASPECTS if a in valeurs)
        pris = [a.identifiant for a in appareils_meme_structure(projet, texte)]
    from tableau.standard.gabarit import ErreurGabarit

    try:
        return moteur.reperage.proposer(lettre, pris, **autres)
    except ErreurGabarit as exc:  # valeur de jeton hors syntaxe : refus clair, pas une erreur interne
        raise ErreurDepot(msg("refus.projets.proposer_identifiant.syntaxe", syntaxe=moteur.reperage.regle.syntaxe_produit,
                              erreur=str(exc))) from None


def _fonctions_de_l_article(article: Article, designation: str | None = None) -> list[Fonction]:
    """Fonctions tirées du modèle de fonctions d'un article ; la principale porte l'article."""
    fonctions: list[Fonction] = []
    for ordre, g in enumerate(article.fonctions):
        proprietes = {"niveau": g.niveau} if g.niveau else {}
        if g.section is not None:
            proprietes["section"] = g.section  # conducteur de câble
        if g.voie is not None:
            proprietes["voie"] = g.voie  # point de connexion automate
        for cle in ("role", "debut", "fin", "paire", "blinde_par"):
            # conducteur : rôle (type de potentiel), brochage d'un câble confectionné, indice de paire, blindage de paire
            if getattr(g, cle) is not None:
                proprietes[cle] = getattr(g, cle)
        f = Fonction(gabarit=g, definition=g.definition, nom=g.nom, est_principale=g.est_principale, ordre=ordre,
                     designation=g.designation or designation, proprietes=proprietes)
        f.points = [PointConnexion(gabarit_point=p, marquage=p.marquage, point_logique=p.point_logique, nature=p.nature, ordre=i)
                    for i, p in enumerate(g.points)]
        if not f.points and (g.definition.type in TYPES_BROCHE or g.definition.type in TYPES_POINT_AUTOMATE):
            # Broche de fiche ou point de connexion automate sans points dans le modèle : ceux de sa
            # définition, désignés par la fonction (`1`, `I0`).
            f.points = _points_de_definition(g.definition)
            for pt in f.points:
                pt.marquage = f.designation or pt.marquage
        fonctions.append(f)
    if not fonctions:
        fonctions.append(Fonction(nom="appareil", est_principale=True, ordre=0, designation=designation))
    principale = next((f for f in fonctions if f.est_principale), fonctions[0])
    principale.est_principale = True
    principale.articles = [ArticleFonction(article=article, quantite=1, ordre=0)]
    return fonctions


def ajouter_appareil(
    session: Session,
    projet: Projet,
    identifiant: str | None = None,
    structure: str | Mapping[str, str] | None = None,
    article: str | None = None,
    lettre: str | None = None,
    libelle: Mapping[str, str] | str | None = None,
    proprietes: Mapping[str, Any] | None = None,
    definition: str | None = None,
    manuel: bool | None = None,
    page=None,
) -> Appareil:
    """Crée un appareil. Avec un article, ses fonctions viennent du modèle de fonctions de l'article ;
    sans article, une fonction principale (de `definition` si donnée) est créée.

    `manuel` : repère posé à la main (par défaut : vrai si `identifiant` est donné). Un repère posé à
    la main est conservé par la numérotation d'ensemble des repères, comme dans EPLAN. `page` : page de pose, qui donne
    le folio d'un repère proposé quand la syntaxe en porte un (`proposer_identifiant`)."""
    moteur = moteur_projet(projet)
    art = _article(session, projet.profil, article)
    if manuel is None:
        manuel = identifiant is not None
    identifiant = identifiant or proposer_identifiant(session, projet, structure, art, lettre, page=page)
    _verifier_bloquants(moteur.reperage.verifier(identifiant), f"repère {identifiant!r} refusé", projet)
    ap = Appareil(projet=projet, identifiant=identifiant, repere_manuel=manuel, proprietes=dict(proprietes or {}))
    if libelle is not None:
        ap.libelle = {projet.langue: libelle} if isinstance(libelle, str) else dict(libelle)
    session.add(ap)
    appliquer_structure(session, ap, projet, structure)
    if art is not None and art.fonctions and all(g.definition.type == "borne" for g in art.fonctions):
        # Article de borne : un bornier et sa première borne désignée (-X1:1), comme `ajouter_bornes`,
        # et non une borne sans désignation hors de tout bornier.
        session.flush()
        ajouter_bornes(session, ap, article, 1)
        return ap
    if art is not None:
        ap.fonctions = _fonctions_de_l_article(art)
    else:
        d = _definition(session, projet.profil, definition) if definition else None
        ap.fonctions = [Fonction(nom=d.code if d else "appareil", definition=d, est_principale=True, ordre=0,
                                 points=_points_de_definition(d))]
    session.flush()
    if art is not None and any(g.definition.type == "boite_automate" for g in art.fonctions):
        from tableau.db.depot_automates import initialiser_carte

        initialiser_carte(session, ap, art)  # automate compact : adresse de départ de l'article
    return ap


def _definition(session: Session, profil: Profil, code: str) -> DefinitionFonction:
    d = session.scalar(select(DefinitionFonction).where(DefinitionFonction.profil_id == profil.id, DefinitionFonction.code == code))
    if d is None:
        raise ErreurDepot(msg("refus.projets.definition", code=code))
    return d


def _points_de_definition(d: DefinitionFonction | None) -> list[PointConnexion]:
    if d is None:
        return []
    return [PointConnexion(marquage=p["nom"], point_logique=p["nom"], nature=p.get("nature", "signal"), ordre=i)
            for i, p in enumerate(d.points_logiques or [])]


def noms_fonction(f: Fonction) -> dict[str, str]:
    """Nom de la fonction dans les langues du profil, pour l'interface : le nom multilingue du modèle de fonctions de
    l'article (`noms`), ou le libellé de sa définition quand la fonction porte le code de la définition (`borne`,
    `definition_bornier`) ; vide pour un nom simple ou changé dans le projet (affiché tel quel)."""
    g = f.gabarit
    if g is not None and g.noms and f.nom == g.nom:
        return dict(g.noms)
    if f.definition is not None and f.nom == f.definition.code and f.definition.libelle:
        return dict(f.definition.libelle)
    return {}


def nom_affiche(f: Fonction, langue: str) -> str:
    """Nom de la fonction à afficher dans la langue `langue` (celle de l'interface), sinon tel quel."""
    noms = noms_fonction(f)
    return noms.get(langue) or f.nom


def ajouter_fonction(session: Session, appareil: Appareil, definition: str, nom: str | None = None, designation: str | None = None,
                     principale: bool = False, marquages: Mapping[str, str] | None = None) -> Fonction:
    """Ajoute une fonction libre (sans article) : ses points viennent de la définition ;
    `marquages` renomme les points (point logique → désignation)."""
    d = _definition(session, appareil.projet.profil, definition)
    f = Fonction(definition=d, nom=nom or d.code, designation=designation, est_principale=principale,
                 ordre=1 + max((x.ordre for x in appareil.fonctions), default=-1), points=_points_de_definition(d))
    for pt in f.points:
        pt.marquage = (marquages or {}).get(pt.point_logique, pt.marquage)
    appareil.fonctions.append(f)
    session.flush()
    return f


TYPES_DEDIES = {"borne": "bornier bornes", "definition_bornier": "bornier bornes", "definition_cable": "cable",
                "conducteur": "cable", "blindage": "cable blindage", "definition_fiche": "fiche broches",
                "broche_male": "fiche broches", "broche_femelle": "fiche broches", "broche_paire": "fiche broches"}
"""Types de fonction qui ont leur propre commande de création (bornier, câble, fiche) : pas de fonction non placée
quelconque de ces types (leurs règles — étages, conducteurs, brochage — n'y seraient pas)."""


def nouvelle_fonction(session: Session, appareil: Appareil, definition: str, nom: str | None = None,
                      designation: str | None = None) -> Fonction:
    """Fonction **non placée** d'une définition quelconque, créée depuis le navigateur d'appareils (« Neu » du
    navigateur d'EPLAN, fenêtre des définitions de fonction) : ses points viennent de la définition ; elle est
    principale si sa définition l'est et que l'appareil n'a pas encore de fonction principale, sinon auxiliaire. Les
    bornes, conducteurs, broches ont leur commande (`TYPES_DEDIES`). On la pose ensuite depuis le navigateur."""
    d = _definition(session, appareil.projet.profil, definition)
    if d.type in TYPES_DEDIES:
        raise ErreurDepot(msg("refus.projets.nouvelle_fonction.type", code=d.code, type=d.type, commande=TYPES_DEDIES[d.type]))
    nom = (nom or "").strip() or None
    designation = (designation or "").strip() or None
    principale = d.role == "principale" and not any(f.est_principale for f in appareil.fonctions)
    return ajouter_fonction(session, appareil, d.code, nom, designation, principale)


REPRESENTATIONS = ("normale", "externe", "graphique")
"""Types de représentation d'une fonction (Darstellungsart d'EPLAN) que tableau distingue."""


def representation_fonction(f: Fonction) -> str:
    """`graphique`, `externe` ou `normale` (`proprietes["graphique"]`, `proprietes["externe"]`)."""
    pr = f.proprietes or {}
    return "graphique" if pr.get("graphique") else "externe" if pr.get("externe") else "normale"


def regler_representation(session: Session, f: Fonction, representation: str) -> None:
    """Type de représentation d'une fonction : `normale`, `externe` ou `graphique`, comme EPLAN. Une fonction
    **graphique** (dessin seul) est évaluée comme une externe — hors de la liste de liaisons, des contrôles, de la
    nomenclature (« both behave the same in the evaluation ») ; elle s'en distingue par son origine (un dessin, pas
    la représentation d'un appareil d'une autre installation) et son marquage « graph. ». Un blindage n'a que
    normale ou externe (`depot_cables.regler_blindage_fonction`)."""
    if representation not in REPRESENTATIONS:
        raise ErreurDepot(msg("refus.projets.representation", valeur=representation, liste=", ".join(REPRESENTATIONS)))
    if f.type == "blindage":
        if representation == "graphique":
            raise ErreurDepot(msg("refus.projets.representation.blindage"))
        regler_externe(session, f, representation == "externe")
        return
    proprietes = {k: v for k, v in (f.proprietes or {}).items() if k not in ("externe", "graphique")}
    if representation != "normale":
        proprietes[representation] = True
    f.proprietes = proprietes
    session.flush()


def fonction_externe(f: Fonction) -> bool:
    """Fonction de type de représentation « externe » (Darstellungsart d'EPLAN, `proprietes["externe"]`) : ses
    connexions sont externes (hors de la liste de liaisons, du navigateur des connexions et des contrôles de câble,
    toujours dans le bornier), son article sort de la nomenclature et un appareil dont toutes les fonctions sont
    externes n'est pas contrôlé, comme EPLAN (« They are not taken into account in test runs »). Le blindage a sa
    propre règle (`depot_cables.blindage_externe` : externe relié aux deux bouts)."""
    pr = f.proprietes or {}
    return f.type != "blindage" and bool(pr.get("externe") or pr.get("graphique"))


def regler_externe(session: Session, f: Fonction, externe: bool) -> None:
    """Type de représentation « externe » d'une fonction (vrai) ou normale (faux), comme EPLAN ; un blindage passe par
    `depot_cables.regler_blindage_fonction`."""
    if f.type == "blindage":
        from tableau.db.depot_cables import regler_blindage_fonction

        regler_blindage_fonction(session, f, externe=externe)
        return
    proprietes = {k: v for k, v in (f.proprietes or {}).items() if k not in ("externe", "graphique")}
    if externe:
        proprietes["externe"] = True
    f.proprietes = proprietes
    session.flush()


TYPES_BORNIER = ("borne", "definition_bornier")
"""Types des fonctions d'un bornier : bornes (étages) et définition de bornier."""


def _definition_bornier(session: Session, profil: Profil, code: str | None = None) -> DefinitionFonction | None:
    """Définition de fonction « définition de bornier » du profil : celle de code `code`, sinon la
    première de type `definition_bornier` (None si le profil n'en a pas)."""
    if code is not None:
        d = _definition(session, profil, code)
        if d.type != "definition_bornier":
            raise ErreurDepot(msg("refus.projets.definition_bornier", code=code, type=d.type))
        return d
    return session.scalar(select(DefinitionFonction).where(DefinitionFonction.profil_id == profil.id,
                                                           DefinitionFonction.type == "definition_bornier")
                          .order_by(DefinitionFonction.code).limit(1))


def definition_du_bornier(bornier: Appareil) -> Fonction | None:
    return next((f for f in bornier.fonctions if f.type == "definition_bornier"), None)


def assurer_definition_bornier(session: Session, bornier: Appareil, definition: str | None = None) -> Fonction | None:
    """Donne au bornier sa définition de bornier (Klemmenleistendefinition d'EPLAN) s'il n'en a pas :
    une fonction principale sans désignation, qui porte les accessoires du bornier (plaques
    d'extrémité, butées…). La fonction « appareil » vide d'un appareil créé sans article ni
    définition devient cette définition. Sans définition de ce type dans le profil, rien n'est fait."""
    existante = definition_du_bornier(bornier)
    if existante is not None:
        return existante
    d = _definition_bornier(session, bornier.projet.profil, definition)
    if d is None:
        return None
    vide = next((f for f in bornier.fonctions if f.definition is None and f.designation is None and not f.articles
                 and not f.points and not f.representations), None)
    if vide is not None:
        vide.definition, vide.nom, vide.est_principale = d, d.code, True
        f = vide
    else:
        f = Fonction(definition=d, nom=d.code, est_principale=True, ordre=min((x.ordre for x in bornier.fonctions), default=1) - 1)
        bornier.fonctions.append(f)
    session.flush()
    return f


def creer_bornier(session: Session, projet: Projet, identifiant: str, structure: str | Mapping[str, str] | None = None,
                  definition: str | None = None, libelle: Mapping[str, str] | str | None = None) -> Appareil:
    """Crée un bornier : un appareil dont la fonction principale est la définition de bornier."""
    d = _definition_bornier(session, projet.profil, definition)
    ap = ajouter_appareil(session, projet, identifiant, structure, libelle=libelle, definition=d.code if d else None)
    return ap


NOMBRE_MAX = 1000
"""Bornes, broches ou points d'automate ajoutés en une fois, au plus (une demande de 200 000 occupait un fil des
dizaines de minutes) ; au-delà, en plusieurs fois."""


def verifier_nombre(nombre: int) -> None:
    """Refuse une demande de plus de `NOMBRE_MAX` éléments d'un coup."""
    if nombre > NOMBRE_MAX:
        raise ErreurDepot(msg("refus.projets.nombre_max", nombre=nombre, valeur=NOMBRE_MAX))


def ajouter_bornes(session: Session, bornier: Appareil, article: str, nombre: int, debut: int | None = None,
                   motif: str | None = None) -> list[Fonction]:
    """Ajoute `nombre` bornes au bornier, numérotées à la suite (`-X1:1`, `-X1:2`…), après les bornes existantes.

    `motif` : schéma de numérotation (`L1;L2;L3;N;PE`, `1-12`, `A1-A8` : `depot_borniers.lire_schema_numerotation`),
    une borne par désignation (`nombre` est alors ignoré), comme « Neue Funktionen » d'EPLAN d'après un motif.
    Chaque borne est une fonction principale de désignation propre, avec son article (comme EPLAN).
    Le bornier reçoit sa définition de bornier s'il n'en a pas (`assurer_definition_bornier`)."""
    designations_motif = None
    if motif:
        from tableau.db.depot_borniers import lire_schema_numerotation

        designations_motif = lire_schema_numerotation(motif)
        nombre = len(designations_motif)
    verifier_nombre(nombre)
    if any(f.articles and f.type not in TYPES_BORNIER for f in bornier.fonctions):
        raise ErreurDepot(msg("refus.projets.ajouter_bornes", repere=bornier.repere))
    art = _article(session, bornier.projet.profil, article)
    if not art.fonctions or not any(g.definition.type == "borne" for g in art.fonctions):
        raise ErreurDepot(msg("refus.projets.ajouter_bornes.2", article=article))
    assurer_definition_bornier(session, bornier)
    pris = [int(f.designation) for f in bornier.fonctions if f.designation and f.designation.isdigit()]
    n = debut if debut is not None else max(pris, default=0) + 1
    nouvelles: list[Fonction] = []
    ordre = 1 + max((x.ordre for x in bornier.fonctions), default=-1)
    designees = {f.designation for f in bornier.fonctions}
    for i in range(nombre):
        designation = designations_motif[i] if designations_motif else str(n + i)
        if designation in designees:
            raise ErreurDepot(msg("refus.projets.ajouter_bornes.3", repere=bornier.repere, designation=designation))
        designees.add(designation)
        for f in _fonctions_de_l_article(art, designation):
            f.ordre = ordre
            ordre += 1
            bornier.fonctions.append(f)
            nouvelles.append(f)
    session.flush()
    return nouvelles


def ajouter_article(session: Session, fonction: Fonction, article: str, quantite: float = 1) -> ArticleFonction:
    """Ajoute un article à une fonction principale (liste ordonnée d'articles, comme EPLAN)."""
    if not fonction.est_principale:
        raise ErreurDepot(msg("refus.projets.ajouter_article"))
    if quantite <= 0:
        raise ErreurDepot(msg("refus.projets.ajouter_article.2"))
    art = _article(session, fonction.appareil.projet.profil, article)
    af = ArticleFonction(article=art, quantite=quantite, ordre=len(fonction.articles))
    fonction.articles.append(af)
    session.flush()
    return af


def sous_reperes_de(appareil: Appareil) -> list[Appareil]:
    """Appareils repérés sous celui-ci (repère subordonné de même structure : `-W1-X1` sous `-W1`)."""
    reperage = moteur_projet(appareil.projet).reperage
    structure = texte_structure(appareil)
    sortie = []
    for a in appareil.projet.appareils:
        if a is appareil or texte_structure(a) != structure:
            continue
        lu = reperage.lire(a.identifiant)
        if lu is not None and lu.parent is not None and (lu.parent == appareil.identifiant
                                                          or lu.parent.startswith(appareil.identifiant + reperage.regle.prefixes.produit)):
            sortie.append(a)
    return sortie


def suivre_sous_reperes(appareil: Appareil, ancien: str, enfants: list[Appareil] | None = None) -> list[tuple[Appareil, str]]:
    """Après le changement de repère d'un appareil (`ancien` → `appareil.identifiant`), ses repères subordonnés le
    suivent (`-W1-X1` → `-W5-X1`), comme le DT subordonné d'EPLAN. Rend (appareil, ancien repère) de chacun."""
    faits = []
    for a in enfants if enfants is not None else []:
        if a.identifiant.startswith(ancien):
            avant = a.repere
            a.identifiant = appareil.identifiant + a.identifiant[len(ancien):]
            faits.append((a, avant))
    return faits


def modifier_appareil(session: Session, appareil: Appareil, identifiant: str | None = None, structure: str | None = None,
                      libelle: Mapping[str, str] | str | None = None, proprietes: Mapping[str, Any] | None = None,
                      manuel: bool | None = None) -> None:
    """`manuel` : repère posé à la main (vrai par défaut dès qu'`identifiant` est donné)."""
    projet = appareil.projet
    if identifiant is not None:
        _verifier_bloquants(moteur_projet(projet).reperage.verifier(identifiant), f"repère {identifiant!r} refusé", projet)
        enfants, ancien = sous_reperes_de(appareil), appareil.identifiant
        appareil.identifiant = identifiant
        suivre_sous_reperes(appareil, ancien, enfants)
        appareil.repere_manuel = True if manuel is None else manuel
    elif manuel is not None:
        appareil.repere_manuel = manuel
    if structure is not None:
        appliquer_structure(session, appareil, projet, structure)
    if libelle is not None:
        appareil.libelle = {projet.langue: libelle} if isinstance(libelle, str) else dict(libelle)
    if proprietes is not None:
        from tableau.db.depot_cables import est_cable

        proprietes = proprietes_controlees(projet, "appareil", proprietes, est_cable(appareil))
        appareil.proprietes = {k: v for k, v in {**appareil.proprietes, **proprietes}.items() if v not in (None, "")}
    session.flush()


def supprimer_appareil(session: Session, appareil: Appareil) -> None:
    """Supprime l'appareil, ses fonctions et leurs représentations (symboles, boîtes noires, traits de câble,
    blindages). Les fiches d'un câble confectionné supprimé restent, détachées du câble."""
    from tableau.db.depot_schemas import supprimer

    from tableau.db.depot_automates import supprimer_liaison_bus

    for f in appareil.fonctions:
        for p in [*f.representations, *f.definitions_cable, *f.blindages]:
            supprimer(session, p)
        for lb in list(f.liaisons_bus):  # liaisons de bus de ses ports (retirées de l'autre port aussi)
            supprimer_liaison_bus(session, lb)
    for lb in list(appareil.liaisons_bus_cable):  # câble de bus : ses liaisons restent, sans câble
        lb.cable = None
    appareil.projet.appareils.remove(appareil)
    session.delete(appareil)  # explicite, avant le flush : journal, droits et annulation voient ses fonctions et points
    session.flush()


def decouper_repere(projet: Projet, repere: str) -> tuple[dict[str, str], str]:
    """`=A1+S01-X1` → ({"=": "A1", "+": "S01"}, "-X1") : la structure s'arrête au préfixe d'appareil
    du standard (les codes de structure n'en contiennent pas)."""
    prefixe = moteur_projet(projet).reperage.regle.prefixes.produit
    texte = repere.strip()
    i = texte.find(prefixe)
    if i < 0:
        raise ErreurDepot(msg("refus.projets.decouper_repere", repere=repere, prefixe=prefixe))
    return lire_structure(texte[:i]), texte[i:]


def appareil_par_repere(projet: Projet, repere: str) -> Appareil:
    """Retrouve un appareil par son repère complet (`=A1+S01-K1`) ou son seul identifiant s'il est unique."""
    from sqlalchemy.orm import object_session

    from tableau.db.acces import lecture_partielle, lisible

    liste = projet.appareils
    if (session := object_session(projet)) is not None and lecture_partielle(session, projet.id):
        liste = [a for a in liste if lisible(session, a)]  # un appareil caché est inconnu, même pour une écriture
    trouves = [a for a in liste if a.repere == repere]
    if not trouves:
        trouves = [a for a in liste if a.identifiant == repere]
    if not trouves:
        raise ErreurDepot(msg("refus.projets.appareil_par_repere", repere=repere))
    if len(trouves) > 1:
        raise ErreurDepot(msg("refus.projets.appareil_par_repere.2", repere=repere, liste=', '.join(a.repere for a in trouves)))
    return trouves[0]


def supprimer_fonction(session: Session, fonction: Fonction) -> None:
    """Supprime la fonction, ses représentations et les ponts qui la touchent."""
    from tableau.db.depot_schemas import supprimer

    for p in [*fonction.representations, *fonction.definitions_cable]:
        supprimer(session, p)
    ap = fonction.appareil
    for p in [p for p in ap.ponts if fonction in (p.borne_a, p.borne_b)]:
        ap.ponts.remove(p)
        session.delete(p)
    fonction.appareil.fonctions.remove(fonction)
    session.delete(fonction)  # explicite, avant le flush (avec ses points et articles), comme `supprimer_appareil`
    session.flush()


def supprimer_borne_ou_broche(session: Session, fonction: Fonction) -> list[Fonction]:
    """Supprime une borne d'un bornier ou une broche d'une fiche, comme EPLAN (navigateur d'appareils, éditeur de
    bornier) ; rend les fonctions supprimées. Une borne part entière (ses étages et bornes auxiliaires, même
    désignation), avec ses symboles, ses ponts et son article.

    **Règle.** Seul un élément ajouté un à un se supprime : une borne ou une broche dont les fonctions ne viennent
    d'aucun article, ou seulement de l'article qu'elles portent elles-mêmes (borne ajoutée par « + bornes », broche
    ajoutée par « + broches »). Refus : toute autre fonction (bobine, contact, définition de bornier ou de fiche…),
    une borne ou une broche tirée du modèle de fonctions de l'article de l'appareil (elle appartient à l'article :
    changer l'article), et la dernière fonction de l'appareil (supprimer l'appareil)."""
    from tableau.db.depot_borniers import bornes_du_bornier

    ap = fonction.appareil
    if fonction.type == "borne":
        element = next(g for g in bornes_du_bornier(ap) if fonction in g)
    elif fonction.type in TYPES_BROCHE:
        element = [fonction]
    else:
        raise ErreurDepot(msg("refus.projets.supprimer_borne_ou_broche", repere=fonction.repere, nom=fonction.nom))
    portes = {af.article_id for f in element for af in f.articles}
    for f in element:
        if f.gabarit is not None and f.gabarit.article_id not in portes:
            raise ErreurDepot(msg("refus.projets.supprimer_borne_ou_broche.2", repere=fonction.repere,
                                  article=f.gabarit.article.cle))
    if len(element) >= len(ap.fonctions):
        raise ErreurDepot(msg("refus.projets.supprimer_borne_ou_broche.3", repere=fonction.repere, repere2=ap.repere))
    for f in element:
        supprimer_fonction(session, f)
    return element


# --- révisions -------------------------------------------------------------------------------------


def _indices(projet: Projet) -> list[str]:
    return [r.indice for r in projet.revisions if r.indice]


def nouvelle_revision(
    session: Session, projet: Projet, description: str, evenement: Evenement | str = Evenement.BROUILLON, le: date | None = None,
) -> Revision:
    """Ouvre une révision ; l'indice est **proposé** par la règle du standard."""
    if any(r.statut is StatutRevision.BROUILLON for r in projet.revisions):
        raise ErreurDepot(msg("refus.projets.nouvelle_revision"))
    moteur = moteur_projet(projet)
    evenement = Evenement(evenement)
    existants = _indices(projet)
    try:
        indice = moteur.indices.suivant(existants, evenement)
    except ValueError as exc:
        raise ErreurDepot(str(exc)) from exc
    base = max(existants, key=moteur.indices.lire) if existants else None
    r = Revision(
        projet=projet, numero=len(projet.revisions) + 1, indice=indice, base_indice=base if indice is None else None,
        evenement=evenement.value, date_revision=le or maintenant().date(), description=description, visas={},
    )
    session.add(r)
    if r not in projet.revisions:  # la référence arrière l'y a déjà mise quand la liste était chargée
        projet.revisions.append(r)
    session.flush()
    return r


def revision_par_indice(projet: Projet, indice: str | None = None) -> Revision:
    if indice is None:
        if not projet.revisions:
            raise ErreurDepot(msg("refus.projets.revision_par_indice.2", code=projet.code))
        return projet.revisions[-1]
    r = next((x for x in projet.revisions if x.indice == indice), None)
    if r is None:
        raise ErreurDepot(msg("refus.projets.revision_par_indice", indice=indice, code=projet.code))
    return r


def figer_revision(session: Session, revision: Revision, pages: dict[str, dict] | None = None,
                   motif: str | None = None) -> list[Constat]:
    """Fige la révision : instantané du projet, diff avec la précédente révision figée et **révisions de
    page** (chaque page modifiée depuis reçoit son indice suivant, `tableau.db.revisions_pages`).

    `pages` (id ou nom de page → `{"description", "motif"}`) et `motif` (motif commun) : description et motif de la
    modification de chaque page, comme la fenêtre « Beschreibung der Seitenänderung » d'EPLAN.

    Une révision de **validation** est refusée tant qu'il reste une erreur non traitée (gestion des
    messages, `tableau.db.messages`) ; un brouillon se fige toujours."""
    from tableau.db.acces import verifier_droit
    from tableau.db.controles import controler_projet
    from tableau.db.instantane import comparer, instantane
    from tableau.db.messages import non_traites
    from tableau.db.revisions_pages import figer_pages

    verifier_droit(session, "revision.figer", f"révision {revision.indice or revision.numero}", revision)
    if revision.statut is not StatutRevision.BROUILLON:
        raise ErreurDepot(msg("refus.projets.figer_revision", valeur=revision.indice or revision.numero))
    projet = revision.projet
    constats = controler_projet(session, projet)
    if revision.evenement != Evenement.BROUILLON.value:
        bloquants = [c for c in non_traites(session, projet, constats) if c.gravite is Gravite.ERREUR]
        if bloquants:
            raise ErreurDepot(msg("refus.projets.figer_revision.2", n=len(bloquants)), bloquants)
    precedente = next((r for r in reversed(projet.revisions) if r.statut is StatutRevision.FIGEE and r.numero < revision.numero), None)
    revision.instantane = instantane(session, projet)
    revision.diff = comparer(precedente.instantane if precedente else None, revision.instantane)
    figer_pages(session, revision, precedente.instantane if precedente else None, revision.instantane, pages, motif)
    revision.statut = StatutRevision.FIGEE
    revision.figee_le = maintenant()
    session.flush()
    return constats


def viser(session: Session, revision: Revision, etape: str, initiales: str | None = None, le: date | None = None) -> None:
    """Appose un visa sur une révision figée : il signe son instantané.

    Sans initiales données, celles de l'utilisateur de la session si elles sont connues, sinon
    l'acteur lui-même (EPLAN signe un visa des initiales de l'utilisateur)."""
    from tableau.db.acces import acces, verifier_droit

    verifier_droit(session, "revision.viser", f"visa {etape}", revision)
    if revision.statut is not StatutRevision.FIGEE:
        raise ErreurDepot(msg("refus.projets.viser"))
    etapes = [v.code for v in moteur_projet(revision.projet).standard.revision.visas]
    if etape not in etapes:
        raise ErreurDepot(msg("refus.projets.viser.2", etape=etape, etapes=etapes))
    if etape in revision.visas:
        raise ErreurDepot(msg("refus.projets.viser.3", etape=etape, par=revision.visas[etape]['par']))
    signataire = initiales or acces(session).initiales or session.info["acteur"]
    revision.visas = {**revision.visas, etape: {"par": signataire, "le": (le or maintenant().date()).isoformat()}}
    session.flush()


__all__ = [
    "ajouter_appareil", "ajouter_article", "ajouter_bornes", "ajouter_fonction", "appareil_par_repere", "appliquer_structure",
    "assurer_definition_bornier", "creer_bornier", "creer_projet", "definition_du_bornier", "decouper_repere", "figer_revision", "fonction_externe", "nouvelle_fonction", "regler_externe", "regler_representation", "representation_fonction", "lire_structure", "modifier_appareil", "modifier_repere_structure", "moteur_projet", "nouvelle_revision",
    "projet_par_code", "proposer_identifiant", "repere_structure", "revision_par_indice", "supprimer_appareil",
    "supprimer_borne_ou_broche", "supprimer_fonction", "viser",
]


def proprietes_controlees(projet: Projet, objet: str, proprietes: Mapping[str, Any], est_cable: bool = False) -> dict[str, Any]:
    """Propriétés libres à écrire sur un objet du projet, contrôlées et converties par les propriétés définies du
    standard (`tableau.standard.proprietes`) ; refus (`ErreurDepot`) d'une valeur hors type ou hors liste."""
    from tableau.standard.proprietes import controler_proprietes

    try:
        return controler_proprietes(moteur_projet(projet).standard, objet, proprietes, est_cable)
    except ValueError as exc:
        raise ErreurDepot(exc.args[0]) from None
