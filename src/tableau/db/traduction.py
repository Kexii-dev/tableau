"""Traduction d'un projet par le dictionnaire du profil (Übersetzung d'EPLAN).

Les textes du projet sont **multilingues** (`{"fr": "…", "de": "…"}`) : description de structure,
libellé d'appareil, libellé de fonction (texte de fonction), nom de page, **textes libres du dessin**
(texte, note, nom d'un cadre : `ObjetGraphique.textes`, le texte saisi `contenu` valant pour la langue
du projet tant qu'il n'est pas traduit, comme les textes multilingues d'EPLAN). Traduire un projet, c'est
remplir les langues manquantes de ces textes depuis le dictionnaire, sans jamais écraser un texte
déjà saisi — comme la traduction d'EPLAN, qui ne touche pas à ce qui est déjà traduit.

Une page de rapport est laissée de côté : son contenu est régénéré (`db.depot_rapports`).

La traduction suit le réglage `traduction` du standard (segment `entree`, `phrase` ou `mot`, séparateurs
supplémentaires), comme le réglage « Segment » d'EPLAN : il décide comment le texte est cherché dans le
dictionnaire et quels segments sont signalés absents et exportés. Un texte entièrement exclu de la traduction
(`{{…}}`) n'est ni traduit, ni signalé, ni exporté (`tableau.traduction`).
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session

from tableau.constats import Constat, info, msg
from tableau.db.depot import ErreurDepot
from tableau.db.projets import Projet
from tableau.db.schemas import Page
from tableau.traduction import Dictionnaire, gabarit_parametres, non_traduisible, normaliser


def dictionnaire_regle(projet: Projet, dictionnaire: Dictionnaire, casse: bool | None = None,
                       sortie: str | None = None) -> Dictionnaire:
    """Le dictionnaire avec les réglages de casse du standard du projet (`traduction.casse`, `traduction.casse_sortie`),
    ou ceux donnés."""
    from tableau.db.depot_projets import moteur_projet

    r = moteur_projet(projet).standard.traduction
    try:
        return dictionnaire.regle(r.casse if casse is None else casse, sortie or r.casse_sortie)
    except ValueError as exc:
        raise ErreurDepot(str(exc)) from None


def reglage(projet: Projet, segment: str | None = None, separateurs: str | None = None) -> tuple[str, str]:
    """`(segment, séparateurs)` : ceux donnés, sinon le réglage `traduction` du standard du projet."""
    from tableau.db.depot_projets import moteur_projet

    r = moteur_projet(projet).standard.traduction
    segment = segment or r.segment
    separateurs = r.separateurs if separateurs is None else separateurs
    return segment, separateurs if segment == "mot" else ""


@dataclass(frozen=True, slots=True)
class Texte:
    """Un texte multilingue du projet, repéré par sa collection, son objet et son champ."""

    collection: str
    objet: str
    """Repère lisible (`=A1+S01-K1`, `=A1+S01/21`)."""
    champ: str
    textes: dict[str, str]
    porteur: object = None

    def source(self, langue: str) -> tuple[str, str] | None:
        """`(langue source, texte source)` : la langue du projet si elle est remplie, sinon la première."""
        if self.textes.get(langue):
            return langue, self.textes[langue]
        for l, t in self.textes.items():
            if t:
                return l, t
        return None


@dataclass
class RapportTraduction:
    langues: list[str] = field(default_factory=list)
    traduits: list[tuple[str, str, str]] = field(default_factory=list)
    """(objet, langue, texte écrit)."""
    deja_presents: int = 0
    """Couples (texte, langue cible) déjà remplis : rien à faire."""
    absents: list[tuple[str, str]] = field(default_factory=list)
    """(langue source, segment) sans entrée de dictionnaire, sans doublon : le texte entier en segment
    `entree`, la phrase ou le mot sinon (liste des mots manquants d'EPLAN)."""
    simule: bool = False
    segment: str = "entree"

    def resume(self) -> str:
        """Résumé (`Texte` : se lit en français, se traduit à l'affichage)."""
        return msg("cli.projet.traduire.resume", simulation=msg("cli.simulation") if self.simule else "",
                   traduits=len(self.traduits), presents=self.deja_presents, absents=len(self.absents))


def textes_du_projet(session: Session, projet: Projet) -> list[Texte]:
    """Tous les textes multilingues du projet, dans l'ordre des collections."""
    from tableau.db.depot_schemas import nom_page

    resultat: list[Texte] = []
    for r in sorted(projet.structures, key=lambda x: (x.aspect, x.code)):
        resultat.append(Texte("structure", r.texte, "description", r.description or {}, r))
    for ap in sorted(projet.appareils, key=lambda a: a.repere):
        resultat.append(Texte("appareil", ap.repere, "libelle", ap.libelle or {}, ap))
        for f in ap.fonctions:
            resultat.append(Texte("fonction", f.repere, "libelle", f.libelle or {}, f))
    pages = session.scalars(select(Page).where(Page.projet_id == projet.id)).all()
    for pg in sorted(pages, key=lambda p: (p.ordre, p.numero)):
        if pg.rapport_id is not None:
            continue
        resultat.append(Texte("page", nom_page(pg), "nom", pg.nom or {}, pg))
        for o in sorted(pg.objets, key=lambda o: (o.y, o.x, o.type)):
            if o.contenu or o.textes:
                resultat.append(Texte("texte", f"{nom_page(pg)} {o.type}@{o.x:g},{o.y:g}", "textes",
                                      textes_objet(o, projet.langue), o))
    # Un texte entièrement exclu de la traduction (`{{…}}`) n'en est pas un.
    return [t for t in resultat if any(t.textes.values()) and not all(non_traduisible(v) for v in t.textes.values() if v)]


def textes_objet(o, langue: str) -> dict[str, str]:
    """Texte multilingue d'un texte libre du dessin : ses traductions, et le texte saisi dans la langue du
    projet s'il n'y est pas déjà."""
    return {**({langue: o.contenu} if o.contenu else {}), **{k: v for k, v in (o.textes or {}).items() if v}}


def langues_du_projet(projet: Projet) -> list[str]:
    """Langues du profil du projet, celles dans lesquelles le schéma peut être édité."""
    langues = list(projet.version_standard.contenu.get("organisation", {}).get("langues") or [])
    if projet.langue not in langues:
        langues.insert(0, projet.langue)
    return langues


def traduire_projet(session: Session, projet: Projet, dictionnaire: Dictionnaire,
                    langues: Iterable[str] | None = None, simuler: bool = False,
                    segment: str | None = None, separateurs: str | None = None, casse: bool | None = None,
                    sortie: str | None = None) -> RapportTraduction:
    """Remplit les langues manquantes des textes multilingues du projet depuis le dictionnaire, segment par
    segment (réglage `traduction` du standard, ou `segment` et `separateurs` donnés) ; casse comme le réglage du
    standard (`casse`, `casse_sortie`), ou `casse` et `sortie` donnés."""
    segment, separateurs = reglage(projet, segment, separateurs)
    dictionnaire = dictionnaire_regle(projet, dictionnaire, casse, sortie)
    cibles = list(langues) if langues is not None else langues_du_projet(projet)
    rapport = RapportTraduction(langues=cibles, simule=simuler, segment=segment)
    absents: set[tuple[str, str]] = set()

    def absent(langue_source: str, segments: Iterable[str]) -> None:
        for s in segments:
            cle = (langue_source, normaliser(s))
            if cle not in absents:
                absents.add(cle)
                rapport.absents.append((langue_source, s))

    for t in textes_du_projet(session, projet):
        src = t.source(projet.langue)
        if src is None:
            continue
        langue_source, _ = src
        manquantes = [c for c in cibles if c != langue_source and not t.textes.get(c)]
        rapport.deja_presents += len([c for c in cibles if c != langue_source and t.textes.get(c)])
        if not manquantes:
            continue
        ajouts, segments = dictionnaire.completer(t.textes, langue_source, manquantes, segment, separateurs)
        absent(langue_source, segments)
        if not ajouts:
            continue
        for cible, texte in sorted(ajouts.items()):
            rapport.traduits.append((t.objet, cible, texte))
        if not simuler:
            setattr(t.porteur, t.champ, {**t.textes, **ajouts})
    if not simuler:
        session.flush()
    return rapport


def tester_saisie(projet: Projet, dictionnaire: Dictionnaire, texte: str, langue: str | None = None,
                  langues: Iterable[str] | None = None) -> list[dict]:
    """« Testeingabe » d'EPLAN : traduit un texte isolé avec les réglages du projet (segment, séparateurs, casse),
    sans rien écrire, pour vérifier le dictionnaire. Une ligne par langue de traduction du projet (ou `langues`) :
    `{"langue", "texte", "manquants"}`, `texte` `None` si un segment manque au dictionnaire. `langue` : langue du
    texte saisi (défaut : langue du projet)."""
    texte = (texte or "").strip()
    if not texte:
        raise ErreurDepot(msg("refus.traduction.test_vide"))
    segment, separateurs = reglage(projet)
    dictionnaire = dictionnaire_regle(projet, dictionnaire)
    source = langue or projet.langue
    cibles = list(langues) if langues is not None else langues_du_projet(projet)
    sortie = []
    for cible in cibles:
        if cible == source:
            continue
        r = dictionnaire.traduire_texte(texte, source, cible, segment, separateurs)
        sortie.append({"langue": cible, "texte": r.texte, "manquants": list(r.manquants)})
    return sortie


def retirer_traduction(session: Session, projet: Projet, langues: Iterable[str],
                       simuler: bool = False) -> list[tuple[str, str, str]]:
    """Retire les traductions des `langues` de tous les textes multilingues du projet (« Übersetzung entfernen »
    d'EPLAN : structures, appareils, fonctions, noms de page, textes libres du dessin), même celles qui ne sont pas
    affichées. La langue du projet ne se retire pas (refus), comme la langue principale d'EPLAN. Rend la liste
    `(objet, langue, texte retiré)`. Une écriture comme une autre : annulable (`tableau annuler`, Ctrl+Z).

    Différence voulue : chez EPLAN, les langues retirées cessent d'être des langues de traduction du projet ; dans
    tableau, les langues de traduction sont celles du profil (`organisation.langues` du standard), partagées par ses
    projets : elles restent proposées, et `traduire` les remplirait de nouveau depuis le dictionnaire."""
    langues = list(dict.fromkeys(l.strip() for l in langues if l and l.strip()))
    if not langues:
        raise ErreurDepot(msg("refus.traduction.retirer_sans_langue"))
    if projet.langue in langues:
        raise ErreurDepot(msg("refus.traduction.retirer_principale", langue=projet.langue))
    retires: list[tuple[str, str, str]] = []
    for t in textes_du_projet(session, projet):
        presentes = [l for l in langues if l in (t.textes or {})]
        if not presentes:
            continue
        retires += [(t.objet, l, t.textes[l]) for l in presentes]
        if simuler:
            continue
        if t.collection == "texte":  # texte libre : `contenu` (langue du projet) ne bouge pas, ses traductions oui
            o = t.porteur
            o.textes = {k: v for k, v in (o.textes or {}).items() if k not in langues}
        else:
            setattr(t.porteur, t.champ, {k: v for k, v in t.textes.items() if k not in langues})
    if not simuler:
        session.flush()
    return retires


def lignes_a_traduire(session: Session, projet: Projet, dictionnaire: Dictionnaire | None = None,
                      langues: Iterable[str] | None = None, manquants_seulement: bool = True,
                      segment: str | None = None, separateurs: str | None = None) -> list[tuple[str, str, dict[str, str]]]:
    """Segments du projet à exporter en csv : `(langue source, segment, traductions connues)`, comme la liste
    des mots manquants d'EPLAN.

    En segment `entree`, un segment est le texte entier (hors parties exclues) ; en `phrase`, chaque phrase ; en
    `mot`, chaque phrase connue du dictionnaire, sinon chacun de ses mots. Un même segment n'apparaît qu'une fois
    (clé normalisée) ; les mots à ne pas traduire et les parties `{{…}}` n'y sont jamais. `manquants_seulement` ne
    garde que les segments dont une langue cible reste vide, dictionnaire compris."""
    segment, separateurs = reglage(projet, segment, separateurs)
    dictionnaire = dictionnaire_regle(projet, dictionnaire if dictionnaire is not None else Dictionnaire())
    cibles = list(langues) if langues is not None else langues_du_projet(projet)
    vus: set[tuple[str, str]] = set()
    lignes: list[tuple[str, str, dict[str, str]]] = []
    for t in textes_du_projet(session, projet):
        src = t.source(projet.langue)
        if src is None:
            continue
        langue_source, texte_source = src
        for s in dictionnaire.segments(texte_source, langue_source, segment, separateurs):
            # Le texte entier déjà traduit dans le projet donne ses traductions (de quoi bâtir le dictionnaire).
            connues = ({c: v for c, v in t.textes.items() if c != langue_source and v}
                       if s == texte_source.strip() else {})
            connues = {**dictionnaire.connues(s, langue_source), **connues}
            if manquants_seulement and all(connues.get(c) for c in cibles if c != langue_source):
                continue
            # Les nombres deviennent des paramètres (« Moteur 3 » → « Moteur %0 »), comme la liste des mots manquants
            # d'EPLAN : une seule ligne pour « Moteur 3 » et « Moteur 4 ».
            gabarit, valeurs = gabarit_parametres(s)
            cle = (langue_source, normaliser(gabarit))
            if cle in vus:
                continue
            vus.add(cle)
            if valeurs:
                connues = {c: g for c, v in connues.items() if (g := _parametrer(v, valeurs)) is not None}
            lignes.append((langue_source, gabarit, connues))
    return lignes


def _parametrer(texte: str, valeurs: list[str]) -> str | None:
    """Traduction connue d'un segment à nombres, ses nombres remplacés par les paramètres du segment (`%0`…) ; `None` si
    un nombre n'y est pas (la traduction ne vaut alors que pour ce segment)."""
    sortie, debut = [], 0
    for n, v in enumerate(valeurs):
        i = texte.find(v, debut)
        if i < 0:
            return None
        sortie += [texte[debut:i], f"%{n}"]
        debut = i + len(v)
    return "".join(sortie) + texte[debut:]


# --- traduction à la saisie (« Bei Eingabe übersetzen » d'EPLAN) ----------------------------------------------------

SANS_SAISIE = "traduction.sans_saisie"
"""Clé de `session.info` : vrai, aucune traduction à la saisie pendant cette session (rejeu d'une annulation…)."""


def traduire_a_la_saisie(projet: Projet) -> bool:
    """Le réglage du projet (`Projet.traduction_saisie`), à défaut celui du standard (`traduction.a_la_saisie`)."""
    if projet.traduction_saisie is not None:
        return bool(projet.traduction_saisie)
    from tableau.db.depot_projets import moteur_projet

    return bool(moteur_projet(projet).standard.traduction.a_la_saisie)


def _champ(obj) -> str | None:
    """Champ multilingue d'un objet dont le texte se traduit à la saisie (`None` : pas un tel objet)."""
    from tableau.db.depot_schemas import TYPES_TEXTE
    from tableau.db.projets import Appareil, Fonction, RepereStructure
    from tableau.db.schemas import ObjetGraphique

    if isinstance(obj, RepereStructure):
        return "description"
    if isinstance(obj, (Appareil, Fonction)):
        return "libelle"
    if isinstance(obj, Page):
        return None if obj.rapport_id is not None else "nom"
    if isinstance(obj, ObjetGraphique) and obj.type in TYPES_TEXTE:
        return "textes"
    return None


def _projet_de(obj) -> Projet | None:
    from tableau.db.projets import Fonction
    from tableau.db.schemas import ObjetGraphique

    if isinstance(obj, Fonction):
        return obj.appareil.projet if obj.appareil is not None else None
    if isinstance(obj, ObjetGraphique):
        return obj.page.projet if obj.page is not None else None
    return obj.projet


def _change(obj, champ: str) -> bool:
    from sqlalchemy import inspect

    etat = inspect(obj)
    return any(etat.attrs[n].history.has_changes() for n in (("contenu", "textes") if champ == "textes" else (champ,)))


def _avant(obj, champ: str, langue: str) -> dict[str, str] | None:
    """Texte multilingue de l'objet avant cette écriture (`None` : inchangé)."""
    from sqlalchemy import inspect

    etat = inspect(obj)
    noms = ("contenu", "textes") if champ == "textes" else (champ,)
    if not any(etat.attrs[n].history.has_changes() for n in noms):
        return None

    def ancien(n: str):
        h = etat.attrs[n].history
        return h.deleted[0] if h.deleted else (h.unchanged[0] if h.unchanged else None)

    if champ == "textes":
        contenu, textes = ancien("contenu"), ancien("textes") or {}
        return {**({langue: contenu} if contenu else {}), **{k: v for k, v in textes.items() if v}}
    return {k: v for k, v in (ancien(champ) or {}).items() if v}


def traduire_saisie(session: Session) -> None:
    """Avant chaque flush (appelé par le journal, point commun des écritures) : chaque texte multilingue créé ou changé
    d'un projet où la traduction à la saisie est active reçoit les langues du projet qui lui manquent, depuis le
    dictionnaire du profil et selon les réglages `traduction` du standard (segment, casse). Un texte saisi à la main dans
    une langue n'est jamais écrasé ; quand le texte source change, une traduction qui était celle du dictionnaire pour
    l'ancien texte suit le nouveau (retirée si le nouveau n'y est pas). Rien n'est fait pendant le rejeu d'une
    annulation ni sous `session.info[SANS_SAISIE]`."""
    from sqlalchemy import inspect

    from tableau.db.annulation import REJEU
    from tableau.db.depot_bibliotheque import dictionnaire_du_profil

    if session.info.get(SANS_SAISIE) or session.info.get(REJEU):
        return
    candidats = [(o, True) for o in session.new] + [(o, False) for o in session.dirty]
    if not candidats:
        return
    reglages: dict = {}
    with session.no_autoflush:
        for obj, nouveau in candidats:
            champ = _champ(obj)
            if champ is None or (not nouveau and not _change(obj, champ)):
                continue
            projet = _projet_de(obj)
            if projet is None or inspect(projet).deleted:
                continue
            if id(projet) not in reglages:
                actif = traduire_a_la_saisie(projet)
                reglages[id(projet)] = (
                    (dictionnaire_regle(projet, dictionnaire_du_profil(session, projet.profil)), *reglage(projet),
                     langues_du_projet(projet)) if actif else None)
            r = reglages[id(projet)]
            if r is None or not len(r[0]):
                continue
            dictionnaire, segment, separateurs, cibles = r
            avant = None if nouveau else _avant(obj, champ, projet.langue)
            if not nouveau and avant is None:
                continue
            textes = (textes_objet(obj, projet.langue) if champ == "textes"
                      else {k: v for k, v in (getattr(obj, champ) or {}).items() if v})
            src = Texte("", "", champ, textes).source(projet.langue)
            if src is None or non_traduisible(src[1]):
                continue
            langue_source, source = src
            if avant and avant.get(langue_source) and avant[langue_source] != source:
                # Le texte source a changé : une traduction tirée du dictionnaire pour l'ancien texte le suit.
                for c in cibles:
                    if c == langue_source or not textes.get(c) or textes.get(c) != avant.get(c):
                        continue
                    r_ancien = dictionnaire.traduire_texte(avant[langue_source], langue_source, c, segment, separateurs)
                    if r_ancien.texte is not None and r_ancien.texte == textes[c]:
                        textes.pop(c)
            ajouts, _manquants = dictionnaire.completer(textes, langue_source, cibles, segment, separateurs)
            final = {**textes, **ajouts}
            if champ == "textes":
                if final != textes_objet(obj, projet.langue):
                    obj.textes = final or None
            elif final != {k: v for k, v in (getattr(obj, champ) or {}).items() if v}:
                setattr(obj, champ, final)


def controler_traductions(session: Session, projet: Projet) -> list[Constat]:
    """Une information par langue manquante : un texte du projet n'est pas traduit dans une
    langue du profil (`traduction.manquante`)."""
    cibles = langues_du_projet(projet)
    manquants: dict[str, list[str]] = {}
    for t in textes_du_projet(session, projet):
        src = t.source(projet.langue)
        if src is None:
            continue
        for c in cibles:
            if c != src[0] and not t.textes.get(c):
                manquants.setdefault(c, []).append(t.objet)
    constats: list[Constat] = []
    for langue, objets in sorted(manquants.items()):
        exemples = ", ".join(objets[:5]) + ("…" if len(objets) > 5 else "")
        constats.append(info("traduction.manquante",
                             msg("traduction.manquante", n=len(objets), langue=langue, exemples=exemples), projet.code))
    return constats


__all__ = [
    "RapportTraduction", "Texte", "controler_traductions", "langues_du_projet", "lignes_a_traduire", "reglage",
    "textes_du_projet", "textes_objet", "traduire_projet",
]
