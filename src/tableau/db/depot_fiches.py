"""Fiches (connecteurs), comme dans EPLAN : définition de fiche, broches mâles et femelles, paires,
contrôles, éditeur et plan de fiche.

- Une **fiche** est un appareil (`-X2`) dont la fonction principale est la **définition de fiche**
  (Steckerdefinition, type `definition_fiche`) : elle porte l'article, compté dans la nomenclature.
- Chaque **broche** est une fonction de la fiche, désignée par son numéro (`-X2:1`), comme une borne
  est une fonction de son bornier : broche mâle (Stift, `broche_male`), broche femelle (Buchse,
  `broche_femelle`) ou paire broche mâle/femelle (Stift-Buchse-Paar, `broche_paire`). Les broches
  viennent du modèle de fonctions de l'article (nombre de pôles et désignations), ou s'ajoutent à la
  main (`ajouter_broches`).
- **Potentiel** : une paire a deux points traversants (côté mâle, côté femelle) au même potentiel,
  comme une borne de passage ; une broche mâle et une broche femelle de même désignation d'une même
  fiche forment aussi une paire (les deux moitiés d'une liaison enfichable, dessinées séparément).

**Côtés d'une broche** (éditeur et plan de fiche) : le côté **extérieur** est le côté mâle (point de
rang 1 d'une paire, ou la broche mâle), le côté **intérieur** le côté femelle (point de rang 2 d'une
paire, ou la broche femelle).

**Fiche et câble** (comme EPLAN) : un câble se raccorde aux broches d'une fiche. Une connexion qui
aboutit à une broche est coupée par le trait du câble comme une connexion vers une borne ; son
conducteur est le conducteur du câble raccordé à la broche (éditeur de fiche, plan de fiche, plan de
câble). Une broche PE compte comme une connexion PE : elle reçoit le conducteur vert-jaune, un autre
conducteur y est une erreur (`cable.pe`). Une fiche raccordée par un câble à plus de broches que le câble
n'a de conducteurs est signalée (`fiche.cable_conducteurs`).

**Fiches de plusieurs appareils** (comme EPLAN : fiche mâle `-X2` enfichée dans une fiche femelle `-X3`) :
une fiche de broches mâles s'**apparie** à une fiche de broches femelles d'un autre repère
(`apparier_fiches`, porté par la fiche mâle : `Appareil.fiche_appariee`). Les broches de même désignation
des deux fiches sont alors au même potentiel, comme les deux moitiés d'une paire, et le plan de fiche
montre les deux fiches ensemble : côté extérieur la fiche mâle, côté intérieur la fiche femelle.
Contrôles : appariement invalide (types de broche, fiche femelle appariée deux fois), broche sans
contrepartie dans la fiche appariée.

**Fiches en chaîne** (EPLAN : liaison enfichable de plus de deux fiches, fiche intermédiaire) : une fiche qui a un
côté mâle et un côté femelle (broches paires, ou broches mâles et femelles) est **intermédiaire** : elle reçoit une
fiche mâle sur son côté femelle et s'apparie elle-même par son côté mâle à la fiche suivante (`-X1` → `-X2` → `-X3`).
Toutes les broches de même désignation de la chaîne sont au même potentiel ; le plan de fiche montre la chaîne sous sa
première fiche. Une chaîne ne boucle pas.

**Connecteur de câble enfiché** : une fiche d'un câble confectionné (`-W1-X1`) s'enfiche dans l'embase d'un appareil
(`enficher`) : l'appariement se fait dans le bon sens (la fiche mâle porte l'appariement), les broches de même
désignation sont au même potentiel, et la fenêtre de câble montre l'embase de chaque fiche.
"""

from __future__ import annotations

import uuid
from collections.abc import Mapping
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from tableau.bibliotheque.controle import doublons_broches
from tableau.constats import Constat, avertissement, dans_la_langue, erreur, info, joindre, msg
from tableau.db import journal as _journal  # noqa: F401  (branche le journal automatique)
from tableau.db.bibliotheque import DefinitionFonction
from tableau.db.depot import ErreurDepot
from tableau.db.depot_projets import (
    _article,
    _definition,
    _points_de_definition,
    ajouter_appareil,
    appareil_par_repere,
    moteur_projet,
)
from tableau.db.modeles import Profil
from tableau.db.projets import TYPES_BROCHE, Appareil, Fonction, Projet, texte_structure

ALIAS_TYPES = {"male": "broche_male", "femelle": "broche_femelle", "paire": "broche_paire"}
"""Noms courts des types de broche (ligne de commande, API)."""
NOMS_TYPES = {"broche_male": "mâle", "broche_femelle": "femelle", "broche_paire": "paire"}


# --- fiche et broches ----------------------------------------------------------------------------


def est_broche(f: Fonction) -> bool:
    return f.type in TYPES_BROCHE


def est_fiche(appareil: Appareil) -> bool:
    return any(f.type == "definition_fiche" or est_broche(f) for f in appareil.fonctions)


def definition_de_fiche(appareil: Appareil) -> Fonction | None:
    return next((f for f in appareil.fonctions if f.type == "definition_fiche"), None)


def broches_de(appareil: Appareil) -> list[Fonction]:
    """Broches de la fiche, dans leur ordre (celui du modèle de fonctions de l'article)."""
    return sorted((f for f in appareil.fonctions if est_broche(f)), key=lambda f: f.ordre)


def article_est_fiche(article) -> bool:
    return any(g.definition.type == "definition_fiche" for g in article.fonctions)


def type_broche(texte: str) -> str:
    """`male`, `femelle`, `paire` ou le type complet (`broche_male`) → type de fonction."""
    t = ALIAS_TYPES.get(texte, texte)
    if t not in TYPES_BROCHE:
        raise ErreurDepot(msg("refus.fiches.type_broche", texte=texte))
    return t


def _definition_type(session: Session, profil: Profil, type_: str, code: str | None = None) -> DefinitionFonction | None:
    """Définition de fonction de type `type_` du profil : celle de code `code`, sinon la première de ce type."""
    if code is not None:
        d = _definition(session, profil, code)
        if d.type != type_:
            raise ErreurDepot(msg("refus.fiches.definition_type", code=code, type_=type_, type=d.type))
        return d
    return session.scalar(select(DefinitionFonction).where(DefinitionFonction.profil_id == profil.id, DefinitionFonction.type == type_)
                          .order_by(DefinitionFonction.code).limit(1))


def assurer_definition_fiche(session: Session, fiche: Appareil, definition: str | None = None) -> Fonction | None:
    """Donne à la fiche sa définition de fiche (Steckerdefinition d'EPLAN) si elle n'en a pas : une fonction
    principale sans désignation, qui porte l'article. La fonction « appareil » vide d'un appareil créé
    sans article ni définition devient cette définition. Sans définition de ce type dans le profil, rien."""
    existante = definition_de_fiche(fiche)
    if existante is not None:
        return existante
    d = _definition_type(session, fiche.projet.profil, "definition_fiche", definition)
    if d is None:
        return None
    vide = next((f for f in fiche.fonctions if f.definition is None and f.designation is None and not f.articles
                 and not f.points and not f.representations), None)
    if vide is not None:
        vide.definition, vide.nom, vide.est_principale = d, d.code, True
        f = vide
    else:
        f = Fonction(definition=d, nom=d.code, est_principale=True, ordre=min((x.ordre for x in fiche.fonctions), default=1) - 1)
        fiche.fonctions.append(f)
    session.flush()
    return f


def creer_fiche(session: Session, projet: Projet, article: str | None = None, identifiant: str | None = None,
                structure: str | Mapping[str, str] | None = None, definition: str | None = None,
                libelle: Mapping[str, str] | str | None = None) -> Appareil:
    """Crée une fiche. Depuis un article de fiche : la définition de fiche porte l'article et les broches
    viennent de son modèle de fonctions. Sans article : la seule définition de fiche (broches à ajouter
    avec `ajouter_broches`). Sans identifiant, le prochain repère libre de la lettre des fiches (`-X1`)."""
    if article is not None:
        art = _article(session, projet.profil, article)
        if not article_est_fiche(art):
            raise ErreurDepot(msg("refus.fiches.creer_fiche", article=article))
        return ajouter_appareil(session, projet, identifiant, structure, article, libelle=libelle)
    d = _definition_type(session, projet.profil, "definition_fiche", definition)
    lettre = None if identifiant else moteur_projet(projet).reperage.lettre_pour_categorie("fiche")
    return ajouter_appareil(session, projet, identifiant, structure, lettre=lettre, libelle=libelle, definition=d.code if d else None)


def ajouter_broches(session: Session, fiche: Appareil, type_: str = "broche_male", nombre: int = 1, debut: int | None = None,
                    definition: str | None = None) -> list[Fonction]:
    """Ajoute `nombre` broches du type donné, numérotées à la suite des broches numérotées (`-X2:5`…), ou à
    partir de `debut`. Une broche mâle et une broche femelle de même numéro forment une paire ; deux broches
    de même type et même numéro, ou une paire et une autre broche, sont refusées. La fiche reçoit sa
    définition de fiche si elle n'en a pas."""
    from tableau.db.depot_projets import verifier_nombre

    type_ = type_broche(type_)
    if nombre < 1:
        raise ErreurDepot(msg("refus.fiches.ajouter_broches"))
    verifier_nombre(nombre)
    if any(f.articles and f.type != "definition_fiche" for f in fiche.fonctions):
        raise ErreurDepot(msg("refus.fiches.ajouter_broches.2", repere=fiche.repere))
    profil = fiche.projet.profil
    d = _definition_type(session, profil, type_, definition)
    if d is None:
        raise ErreurDepot(msg("refus.fiches.ajouter_broches.3", type_=type_, code=profil.code))
    assurer_definition_fiche(session, fiche)
    existantes = broches_de(fiche)
    pris = [int(f.designation) for f in existantes if f.designation and f.designation.isdigit()]
    n = debut if debut is not None else max(pris, default=0) + 1
    ordre = 1 + max((x.ordre for x in fiche.fonctions), default=-1)
    par_designation: dict[str, list[str]] = {}
    for f in existantes:
        if f.designation:
            par_designation.setdefault(f.designation, []).append(f.type)
    nouvelles: list[Fonction] = []
    for i in range(nombre):
        designation = str(n + i)
        types = par_designation.setdefault(designation, [])
        if doublons_broches((designation, t) for t in [*types, type_]):  # cette désignation seule : linéaire
            raise ErreurDepot(msg("refus.fiches.ajouter_broches.4", repere=fiche.repere, designation=designation))
        types.append(type_)
        f = Fonction(definition=d, nom=designation, designation=designation, est_principale=False, ordre=ordre + i,
                     points=_points_de_definition(d))
        for pt in f.points:
            pt.marquage = designation
        fiche.fonctions.append(f)
        nouvelles.append(f)
    session.flush()
    return nouvelles


def broche_par_repere(projet: Projet, repere: str, type_: str | None = None) -> Fonction:
    """`=A1+S01-X2:3` ou `-X2:3` → la broche (de type `type_` si la désignation porte une broche mâle et une femelle)."""
    if ":" not in repere:
        raise ErreurDepot(msg("refus.fiches.broche_par_repere", repere=repere))
    fiche, designation = repere.rsplit(":", 1)
    broches = [f for f in broches_de(appareil_par_repere(projet, fiche)) if f.designation == designation]
    if type_ is not None:
        broches = [f for f in broches if f.type == type_broche(type_)]
    if not broches:
        raise ErreurDepot(msg("refus.fiches.broche_par_repere.2", repere=repere))
    if len(broches) > 1:
        raise ErreurDepot(msg("refus.fiches.broche_par_repere.3", repere=repere))
    return broches[0]


# --- ordre des broches (trier, déplacer) ---------------------------------------------------------


def trier_broches(session: Session, fiche: Appareil, critere: str, broches: list[Fonction] | None = None) -> list[Fonction]:
    """Trie les broches de la fiche (bouton « Sortieren » de l'éditeur de fiche d'EPLAN) : `numerique`, `alphanumerique`
    ou `page` (`depot_borniers.ordre_trie`). Avec `broches`, seules celles-ci sont triées, entre les places qu'elles
    occupent. Rend les broches dans le nouvel ordre."""
    from tableau.db.depot_borniers import _reordonner, cles_lecture, ordre_trie

    toutes = broches_de(fiche)
    choisies = toutes if broches is None else broches
    for b in choisies:
        if b.appareil is not fiche or not est_broche(b):
            raise ErreurDepot(msg("refus.fiches.trier_broches", nom=b.nom, repere=fiche.repere))
    ids = {b.id for b in choisies}
    places = [i for i, b in enumerate(toutes) if b.id in ids]
    cles = cles_lecture(session, fiche.projet, choisies) if critere == "page" else {}
    tries = ordre_trie([toutes[i] for i in places], lambda b: b.designation, critere, lambda b: cles.get(b.id))
    for i, b in zip(places, tries):
        toutes[i] = b
    _reordonner(session, fiche, toutes, est_broche)
    return toutes


def deplacer_broche(session: Session, broche: Fonction, position: int) -> None:
    """Déplace la broche au rang `position` (1 = première) de sa fiche (flèches de l'éditeur de fiche d'EPLAN)."""
    from tableau.db.depot_borniers import _reordonner

    if not est_broche(broche):
        raise ErreurDepot(msg("refus.fiches.trier_broches", nom=broche.nom, repere=broche.appareil.repere))
    toutes = broches_de(broche.appareil)
    if position < 1 or position > len(toutes):
        raise ErreurDepot(msg("refus.fiches.deplacer_broche", n=len(toutes)))
    toutes.remove(broche)
    toutes.insert(position - 1, broche)
    _reordonner(session, broche.appareil, toutes, est_broche)


# --- fiches appariées (fiches de plusieurs appareils) ---------------------------------------------


def _types_broches(fiche: Appareil) -> set[str]:
    return {f.type for f in broches_de(fiche)}


def contre_fiche(fiche: Appareil) -> Appareil | None:
    """Fiche appariée à celle-ci : la fiche femelle d'une fiche mâle, la fiche mâle d'une fiche femelle (d'une fiche
    intermédiaire : la fiche femelle où elle s'enfiche)."""
    if fiche.fiche_appariee is not None:
        return fiche.fiche_appariee
    return fiche.fiches_males[0] if fiche.fiches_males else None


def role_appariement(fiche: Appareil) -> str | None:
    """`male` (la fiche porte l'appariement), `femelle`, `intermediaire` (fiche d'une chaîne qui reçoit une fiche mâle
    et s'enfiche dans la suivante), ou None (fiche seule)."""
    if fiche.fiche_appariee is not None:
        return "intermediaire" if fiche.fiches_males else "male"
    return "femelle" if fiche.fiches_males else None


def racine_appariement(fiche: Appareil) -> Appareil:
    """Fiche qui nomme la chaîne de fiches appariées : sa première fiche mâle (une fiche seule se nomme elle-même)."""
    vues = {fiche.id}
    x = fiche
    while x.fiches_males:
        x = x.fiches_males[0]
        if x.id in vues:  # chaîne bouclée (refusée à l'écriture) : on s'arrête
            break
        vues.add(x.id)
    return x


def chaine_appariement(fiche: Appareil) -> list[Appareil]:
    """Fiches de la chaîne d'appariement de la fiche, de la première fiche mâle à la dernière fiche femelle."""
    chaine = [racine_appariement(fiche)]
    while chaine[-1].fiche_appariee is not None and chaine[-1].fiche_appariee not in chaine:
        chaine.append(chaine[-1].fiche_appariee)
    return chaine


def nom_type(type_: str) -> str:
    """Nom d'un type de broche (`NOMS_TYPES`), traduisible dans un message."""
    return msg(f"fiche.type.{type_}")


def _noms_types(types: set[str]) -> str:
    return joindre(nom_type(t) for t in sorted(types, key=NOMS_TYPES.get)) if types else msg("commun.aucune")


def cote_male(fiche: Appareil) -> bool:
    """La fiche a-t-elle un côté mâle (broches mâles ou paires) ?"""
    return bool(_types_broches(fiche) & {"broche_male", "broche_paire"})


def cote_femelle(fiche: Appareil) -> bool:
    """La fiche a-t-elle un côté femelle (broches femelles ou paires) ?"""
    return bool(_types_broches(fiche) & {"broche_femelle", "broche_paire"})


def est_intermediaire(fiche: Appareil) -> bool:
    """Fiche intermédiaire possible (adaptateur, traversée) : un côté mâle et un côté femelle."""
    return cote_male(fiche) and cote_femelle(fiche)


def _erreurs_types(male: Appareil, femelle: Appareil, milieu_male: bool | None = None,
                   milieu_femelle: bool | None = None) -> list[str]:
    """Une fiche mâle (broches mâles seulement) s'enfiche dans une fiche femelle (broches femelles seulement). Au milieu
    d'une chaîne (elle reçoit une fiche mâle et s'enfiche dans une autre), une fiche est intermédiaire : il lui faut un
    côté mâle et un côté femelle ; une fiche de broches paires seulement (adaptateur) peut aussi être au bout d'une chaîne
    (elle se pose avant la fiche suivante). `milieu_*` : la fiche est-elle au milieu (défaut : d'après ses appariements)."""
    erreurs = []
    tm, tf = _types_broches(male), _types_broches(femelle)
    milieu_male = bool(male.fiches_males) if milieu_male is None else milieu_male
    milieu_femelle = (femelle.fiche_appariee is not None) if milieu_femelle is None else milieu_femelle
    adaptateur = {"broche_paire"}  # fiche de broches paires (adaptateur) : au bout d'une chaîne aussi
    if not (est_intermediaire(male) if milieu_male else (tm == adaptateur or "broche_male" in tm and not tm & {"broche_femelle", "broche_paire"})):
        erreurs.append(msg("fiche.pas_male", repere=male.repere, liste=_noms_types(tm)))
    if not (est_intermediaire(femelle) if milieu_femelle else (tf == adaptateur or "broche_femelle" in tf and not tf & {"broche_male", "broche_paire"})):
        erreurs.append(msg("fiche.pas_femelle", repere=femelle.repere, liste=_noms_types(tf)))
    return erreurs


def apparier_fiches(session: Session, male: Appareil, femelle: Appareil) -> None:
    """Apparie une fiche mâle (broches mâles seulement) et une fiche femelle (broches femelles seulement) de
    repères différents, comme les fiches de plusieurs appareils d'EPLAN. Une fiche femelle ne s'apparie qu'à
    une fiche mâle ; un nouvel appariement de la fiche mâle remplace l'ancien (droits et verrous : le journal,
    à l'écriture de la fiche mâle). Une fiche **intermédiaire** (côtés mâle et femelle) peut être l'une ou l'autre :
    les appariements forment alors une chaîne (`-X1` → `-X2` → `-X3`), jamais une boucle."""
    if male is femelle:
        raise ErreurDepot(msg("refus.fiches.apparier_fiches"))
    if male.projet_id != femelle.projet_id:
        raise ErreurDepot(msg("refus.fiches.apparier_fiches.2"))
    for ap in (male, femelle):
        if not est_fiche(ap):
            raise ErreurDepot(msg("refus.fiches.apparier_fiches.5", repere=ap.repere))
    if erreurs := _erreurs_types(male, femelle):
        raise ErreurDepot(" ; ".join(erreurs))
    autres = [m for m in femelle.fiches_males if m is not male]
    if autres:
        raise ErreurDepot(msg("refus.fiches.apparier_fiches.3", repere=femelle.repere, repere2=autres[0].repere))
    if male in chaine_appariement(femelle):
        raise ErreurDepot(msg("refus.fiches.apparier_fiches.4", repere=male.repere, repere2=femelle.repere))
    from tableau.db.verrous import verifier_libre

    verifier_libre(session, femelle)  # la fiche femelle change aussi (son plan, ses potentiels) : son verrou compte
    male.fiche_appariee = femelle
    session.flush()


def enficher(session: Session, fiche: Appareil, embase: Appareil) -> tuple[Appareil, Appareil]:
    """Enfiche une fiche (celle d'un câble confectionné, `-W1-X1`) dans une embase (fiche d'un appareil) : l'appariement
    est porté par celle des deux qui a le côté mâle, comme `apparier_fiches`. Rend (fiche mâle, fiche femelle)."""
    if not cote_male(fiche) and cote_male(embase):
        male, femelle = embase, fiche
    elif cote_male(fiche) and not cote_femelle(embase) and cote_femelle(fiche):
        male, femelle = embase, fiche
    else:
        male, femelle = fiche, embase
    apparier_fiches(session, male, femelle)
    return male, femelle


def desapparier_fiche(session: Session, fiche: Appareil) -> Appareil | None:
    """Retire l'appariement de la fiche (mâle ou femelle) ; retourne la fiche qui lui était appariée."""
    autre = contre_fiche(fiche)
    fiche.fiche_appariee = None
    for m in list(fiche.fiches_males):
        m.fiche_appariee = None
    session.flush()
    return autre


def controler_appariement(ap: Appareil) -> list[Constat]:
    """Contrôles d'une fiche appariée (vérifiables en ligne) : types de broche, fiche femelle appariée à plusieurs
    fiches mâles, broches sans contrepartie de même désignation dans l'autre fiche."""
    c: list[Constat] = []
    x, vues = ap.fiche_appariee, set()
    while x is not None and x.id not in vues:  # chaîne bouclée (écrite hors de `apparier_fiches`)
        vues.add(x.id)
        if x is ap:
            c.append(erreur("fiche.appariement", msg("fiche.appariement.boucle"), ap.repere))
            return c
        x = x.fiche_appariee
    if len(ap.fiches_males) > 1:
        c.append(erreur("fiche.appariement", msg("fiche.appariement.males", n=len(ap.fiches_males),
                                                 liste=", ".join(sorted(m.repere for m in ap.fiches_males))), ap.repere))
    femelle = ap.fiche_appariee
    if femelle is None:
        return c
    c += [erreur("fiche.appariement", e, ap.repere) for e in _erreurs_types(ap, femelle)]
    males = {f.designation for f in broches_de(ap) if f.type in ("broche_male", "broche_paire") and f.designation}
    femelles = {f.designation for f in broches_de(femelle) if f.type in ("broche_femelle", "broche_paire") and f.designation}
    seules = [f"{ap.repere}:{d}" for d in sorted(males - femelles)] + [f"{femelle.repere}:{d}" for d in sorted(femelles - males)]
    if seules:
        c.append(info("fiche.appariement_incomplet", msg("fiche.appariement_incomplet", n=len(seules), liste=", ".join(seules)),
                      ap.repere))
    return c


# --- contrôles -----------------------------------------------------------------------------------


def indexer_broches(sc) -> None:
    """Points de connexion des broches → broche (`sc.broches_points`), avant le calcul des câbles."""
    for ap in sc.projet.appareils:
        for f in ap.fonctions:
            if est_broche(f):
                for pt in f.points:
                    sc.broches_points[pt.id] = f


def est_broche_pe(f: Fonction | None) -> bool:
    """Broche de terre (désignation PE) : elle reçoit le conducteur vert-jaune du câble, comme une connexion PE."""
    return f is not None and (f.designation or "").upper() == "PE"


def calculer_fiches(sc, places: Mapping[uuid.UUID, list]) -> None:
    """Constats des fiches (appelé par `calculer_schema`) : broches sans définition de fiche, broche en
    double, broche représentée plusieurs fois, broches non placées d'une fiche utilisée."""
    for ap in sorted(sc.projet.appareils, key=lambda a: a.repere):
        broches = broches_de(ap)
        if not broches:
            continue
        sc.fiches[ap.id] = broches
        sc.constats += controler_broches(ap, broches)
        sc.constats += controler_appariement(ap)
        for f in broches:
            n = len(places.get(f.id, []))
            if n > 1:
                sc.constats.append(avertissement("fiche.represente_plusieurs_fois",
                                                 msg("fiche.represente_plusieurs_fois", type=nom_type(f.type), n=n), f.repere))
        libres = [f for f in broches if not places.get(f.id)]
        if sc.pages and libres and len(libres) < len(broches):
            sc.constats.append(info("fiche.non_placee", msg("fiche.non_placee", n=len(libres), liste=joindre(
                msg("fiche.broche_type", broche=f.designation or f.nom, type=nom_type(f.type)) for f in libres)), ap.repere))
    _controler_cables(sc)


def controler_broches(ap: Appareil, broches: list[Fonction] | None = None) -> list[Constat]:
    """Contrôles propres à une fiche (vérifiables en ligne) : définition de fiche, broche en double,
    broche sans désignation."""
    broches = broches_de(ap) if broches is None else broches
    if not broches:
        return []
    c: list[Constat] = []
    if definition_de_fiche(ap) is None:
        c.append(avertissement("fiche.sans_definition", msg("fiche.sans_definition"), ap.repere))
    for d in doublons_broches((f.designation, f.type) for f in broches if f.designation):
        c.append(erreur("fiche.doublon", msg("fiche.doublon", d=d), ap.repere))
    c += [erreur("fiche.designation", msg("fiche.designation", nom=f.nom), ap.repere) for f in broches if not f.designation]
    return c


def broche_du_bout(sc, borne) -> Fonction | None:
    """Broche dont `borne` (bout d'une connexion du schéma calculé) est un point de connexion, ou None."""
    return sc.broches_points.get(borne.id)


def _controler_cables(sc) -> None:
    """Fiche et câble : nombre de conducteurs du câble face aux broches qu'il raccorde à la fiche (une broche PE
    raccordée par un conducteur qui n'est pas vert-jaune relève du contrôle `cable.pe`)."""
    if not sc.cables or not sc.broches_points:
        return
    for cc in sc.cables.values():
        raccordees: dict[Appareil, dict[str, None]] = {}
        connexions = [*cc.coupees, *(c for c in cc.affectations.values() if c is not None and c not in cc.coupees)]
        for c in connexions:
            for bout in (c.a, c.b):
                f = broche_du_bout(sc, bout)
                if f is None:
                    continue
                raccordees.setdefault(f.appareil, {})[f.designation or f.nom] = None
        n = sum(1 for f in cc.conducteurs if f.type == "conducteur")
        for fiche, broches in sorted(raccordees.items(), key=lambda x: x[0].repere):
            if len(broches) > n:
                sc.constats.append(avertissement("fiche.cable_conducteurs", msg("fiche.cable_conducteurs",
                                                                                n=len(broches), repere=cc.repere, n2=n), fiche.repere))


# --- éditeur et plan de fiche ----------------------------------------------------------------------


def raccords(sc, point_id) -> list[dict[str, Any]]:
    """Connexions câblées d'un point (hors ponts) : autre bout, câble qui les coupe et conducteur affecté. Un câble réglé
    « Angeschlossene Geräte als Quelle und Ziel verwenden » (propriété 20621 d'EPLAN, qui agit aussi sur « Stecker
    bearbeiten » et le plan de fiche) montre au lieu d'une broche à l'autre bout les appareils raccordés au-delà de sa
    fiche (`vers`) ; la broche sautée est alors dans `vers_broche`."""
    from tableau.db.depot_cables import autre_bout_raccorde

    resultat = []
    for c in sc.resultat.connexions:
        if c.type == "pont" or point_id not in (c.a.id, c.b.id):
            continue
        autre = c.b if c.a.id == point_id else c.a
        au_dela = autre_bout_raccorde(sc, c, autre)
        r = {"vers": ", ".join(b.designation for b in au_dela), "cable": c.cable, "conducteur": c.conducteur}
        if au_dela != [autre]:  # broche sautée : gardée à part
            r["vers_broche"] = autre.designation
        resultat.append(r)
    return resultat


def _pages_de(fiche: Appareil) -> list[dict[str, str]]:
    """Pages où la fiche est représentée (broches et définition), dans l'ordre du projet."""
    from tableau.db.depot_schemas import cle_page, nom_page

    pages = {}
    for f in fiche.fonctions:
        for r in f.representations:
            pages[r.page.id] = r.page
    return [{"id": str(p.id), "nom_page": nom_page(p)} for p in sorted(pages.values(), key=cle_page)]


def lire_fiche(session: Session, fiche: Appareil, sc=None) -> dict[str, Any]:
    """Fiche telle que la montre l'éditeur de fiche : une ligne par désignation de broche, dans l'ordre,
    avec les cibles des côtés extérieur (mâle) et intérieur (femelle) et leurs raccords (`raccords` : côté,
    autre bout, câble et conducteur de chaque connexion ; `cables` : câbles raccordés à la broche)."""
    from tableau.db.depot_schemas import calculer_schema

    if sc is None:
        sc = calculer_schema(session, fiche.projet)
    lignes: dict[str, dict[str, Any]] = {}
    contre = contre_fiche(fiche)
    # Fiches appariées : la fiche mâle côté extérieur, la fiche femelle côté intérieur, broche par broche ; une chaîne
    # de fiches (fiche intermédiaire) de sa première fiche mâle à sa dernière fiche femelle.
    chaine = chaine_appariement(fiche)
    for f in (f for ap in chaine for f in broches_de(ap)):
        cle = f.designation or f"?{f.id}"
        ligne = lignes.setdefault(cle, {"broche": f.designation, "designation": f.repere, "rang": len(lignes) + 1, "types": [],
                                        "ids": [], "designations": [], "exterieur": [], "interieur": [], "raccords": [],
                                        "potentiels": set(), "representations": 0, "representee": True})
        ligne["types"].append(f.type)
        ligne["ids"].append(str(f.id))
        ligne["designations"].append(f.repere)
        n = len(f.representations)
        ligne["representations"] += n
        ligne["representee"] = ligne["representee"] and n > 0
        points = list(f.points)
        cotes = (("exterieur", points[:1]), ("interieur", points[1:2])) if f.type == "broche_paire" else \
            ((("exterieur" if f.type == "broche_male" else "interieur"), points),)
        for cote, pts in cotes:
            for pt in pts:
                for r in raccords(sc, pt.id):
                    ligne[cote].append(r["vers"])
                    ligne["raccords"].append({"cote": cote, **r})
        ligne["potentiels"] |= {p.libelle for pt in points if (p := sc.potentiel_point(pt.id)) is not None}
    for ligne in lignes.values():
        types = ligne["types"]
        ligne["type"] = "paire" if "broche_paire" in types or {"broche_male", "broche_femelle"} <= set(types) else NOMS_TYPES[types[0]]
        ligne["potentiel"] = ", ".join(sorted(ligne.pop("potentiels"))) or None
        ligne["cables"] = list(dict.fromkeys(r["cable"] for r in ligne["raccords"] if r["cable"]))
    d = definition_de_fiche(fiche)
    art = d.articles[0].article if d is not None and d.articles else None
    return {
        "id": str(fiche.id), "repere": fiche.repere, "structure": texte_structure(fiche),
        "libelle": dans_la_langue(fiche.libelle),
        "pages": _pages_de(fiche), "nb_broches": len(lignes),
        "appariee": None if contre is None else {"id": str(contre.id), "repere": contre.repere},
        "chaine": [a.repere for a in chaine] if len(chaine) > 1 else [],
        "role": role_appariement(fiche),
        "nb_libres": sum(1 for x in lignes.values() if not x["representations"]),
        "definition": None if d is None else {
            "id": str(d.id), "definition": d.definition.code if d.definition else None,
            "articles": [{"article": af.article.cle, "quantite": af.quantite} for af in d.articles]},
        "article": art.cle if art else None, "reference": art.reference if art else None,
        "broches": list(lignes.values()),
    }


__all__ = [
    "ajouter_broches", "apparier_fiches", "article_est_fiche", "assurer_definition_fiche", "broche_du_bout", "broche_par_repere",
    "broches_de", "calculer_fiches", "chaine_appariement", "contre_fiche", "cote_femelle", "cote_male", "enficher",
    "est_intermediaire", "controler_appariement", "creer_fiche", "definition_de_fiche",
    "desapparier_fiche", "est_broche", "est_broche_pe", "est_fiche", "indexer_broches", "lire_fiche", "racine_appariement",
    "raccords", "role_appariement", "type_broche",
]
