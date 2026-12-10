"""Bibliothèque d'un profil : charger, tenir les offres, chercher.

Le chargement est **idempotent** : même empreinte, aucune écriture. Sinon chaque
élément est comparé à sa version en base :
- contenu changé → mise à jour et `version + 1` ;
- élément retiré des fichiers → supprimé, sauf s'il est encore utilisé par un projet (gardé ; un article gardé est
  **masqué** : plus proposé à la sélection) ;
- article masqué (`masques` de `articles/atelier.yaml`, gestion des articles) → chargé, marqué `masque` (hors version).
"""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import date
from typing import Any

from sqlalchemy import String, and_, cast, func, or_, select
from sqlalchemy.orm import Session

from tableau.bibliotheque import schema as s
from tableau.bibliotheque.controle import (
    normaliser_identifiant,
    schemas_de,
    verifier_bibliotheque,
)
from tableau.bibliotheque.lecture import BibliothequeLue
from tableau.constats import Constat, Gravite, a_des_erreurs, joindre, msg
from tableau.db import journal as _journal  # noqa: F401  (branche le journal automatique)
from tableau.db.base import maintenant
from tableau.db.bibliotheque import (
    Article,
    BibliothequeProfil,
    DefinitionFonction,
    EntreeDictionnaire,
    Fabricant,
    FichierModele3D,
    Fournisseur,
    GabaritFonction,
    GabaritPoint,
    IdentifiantArticle,
    Macro,
    OffreFournisseur,
    PortSymbole,
    StatutOffre,
    Symbole,
)
from tableau.db.depot import ErreurDepot
from tableau.db.modeles import Profil
from tableau.standard.moteur import MoteurStandard

CHAMPS_HORS_VERSION = ("notes",)
_QUOI = {"article": msg("cli.biblio.charge.quoi.article"), "définition": msg("cli.biblio.charge.quoi.definition"),
         "symbole": msg("cli.biblio.charge.quoi.symbole"), "macro": msg("cli.biblio.charge.quoi.macro"),
         "fabricant": msg("cli.biblio.charge.quoi.fabricant"), "fournisseur": msg("cli.biblio.charge.quoi.fournisseur"),
         "offre": msg("cli.biblio.charge.quoi.offre"), "modèle 3D": msg("cli.biblio.charge.quoi.modele_3d"),
         "traduction": msg("cli.biblio.charge.quoi.traduction")}
_ACTION = {"créé(s)": msg("cli.biblio.charge.action.cree"), "créée(s)": msg("cli.biblio.charge.action.creee"),
           "modifié(s)": msg("cli.biblio.charge.action.modifie"), "gardé(s) car utilisé(s)": msg("cli.biblio.charge.action.garde"),
           "supprimé(s)": msg("cli.biblio.charge.action.supprime"), "close(s)": msg("cli.biblio.charge.action.close")}
"""Textes du résumé du chargement (`ResultatBibliotheque.resume`) : élément et action comptés, dans la langue d'affichage."""


@dataclass
class ResultatBibliotheque:
    action: str
    """`chargee` ou `inchangee`."""
    compteurs: Counter = field(default_factory=Counter)
    """(`article`, `creation`) → nombre…"""
    constats: list[Constat] = field(default_factory=list)

    def resume(self) -> str:
        """Résumé du chargement (`Texte` : se lit en français, se traduit à l'affichage)."""
        if self.action == "inchangee":
            return msg("cli.biblio.charge.inchangee")
        parties = [msg("cli.biblio.charge.partie", quoi=_QUOI.get(quoi, quoi), n=n, action=_ACTION.get(action, action))
                   for (quoi, action), n in sorted(self.compteurs.items())]
        return msg("cli.biblio.charge.resume", parties=joindre(parties) if parties else msg("cli.biblio.charge.aucun"))


def _empreinte(element: s.Modele, exclus: tuple[str, ...] = CHAMPS_HORS_VERSION) -> str:
    donnees = element.model_dump(mode="json", exclude=set(exclus))
    canon = json.dumps(donnees, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()


def _affecter(obj: Any, **valeurs: Any) -> bool:
    """Affecte les seules valeurs qui changent (le journal ne voit que les vrais changements)."""
    change = False
    for cle, v in valeurs.items():
        if getattr(obj, cle) != v:
            setattr(obj, cle, v)
            change = True
    return change


def _json(v: Any) -> Any:
    if v is None:
        return None
    if isinstance(v, list):
        return [x.model_dump(mode="json", exclude_none=True) if isinstance(x, s.Modele) else x for x in v]
    if isinstance(v, dict):
        return {k: (x.model_dump(mode="json", exclude_none=True) if isinstance(x, s.Modele) else x) for k, x in v.items()}
    return v.model_dump(mode="json", exclude_none=True)


class _Chargeur:
    def __init__(self, session: Session, profil: Profil, b: s.Bibliotheque, masques: frozenset[str] = frozenset()) -> None:
        self.session = session
        self.profil = profil
        self.b = b
        self.masques = masques
        self.acteur: str = session.info["acteur"]
        self.compteurs: Counter = Counter()
        self.aujourdhui = maintenant().date()
        self.a_retirer: list[tuple[str, dict, set[str]]] = []

    def _tous(self, modele) -> list:
        return list(self.session.scalars(select(modele).where(modele.profil_id == self.profil.id)))

    def _versionne(self, quoi: str, existants: dict, cle: str, element: s.Modele, fabrique, contenu, hors_version=()) -> Any:
        """Crée ou met à jour un élément versionné. `contenu(obj, nouveau)` applique les champs de contenu.

        Les champs `hors_version` (les offres d'un article) ne changent pas la version."""
        empreinte = _empreinte(element, CHAMPS_HORS_VERSION + tuple(hors_version))
        obj = existants.get(cle)
        if obj is None:
            obj = fabrique()
            obj.profil_id = self.profil.id
            obj.version, obj.empreinte, obj.notes = 1, empreinte, getattr(element, "notes", None)
            contenu(obj, True)
            self.session.add(obj)
            existants[cle] = obj
            self.compteurs[(quoi, "créé(s)")] += 1
            return obj
        modifie = _affecter(obj, notes=getattr(element, "notes", None))
        if obj.empreinte != empreinte:
            contenu(obj, False)
            obj.version += 1
            obj.empreinte = empreinte
            modifie = True
        if modifie:
            self.compteurs[(quoi, "modifié(s)")] += 1
        return obj

    def _retires(self, quoi: str, existants: dict, gardes: set[str]) -> None:
        self.a_retirer.append((quoi, existants, gardes))

    def _utilise(self, obj: Any) -> bool:
        from tableau.db.projets import Fonction
        from tableau.db.schemas import PlacementSymbole

        if isinstance(obj, Macro):
            return False  # une macro insérée est copiée : rien ne la référence (une insertion la cite par
            # son code, et devient simplement « introuvable »)
        if isinstance(obj, Article):
            return bool(projets_employant(self.session, obj, 1))
        elif isinstance(obj, DefinitionFonction):
            requete = select(Fonction.id).where(Fonction.definition_id == obj.id)
        else:
            requete = select(PlacementSymbole.id).where(PlacementSymbole.symbole_id == obj.id)
        return self.session.scalar(requete.limit(1)) is not None

    def finir(self) -> None:
        """Supprime les éléments retirés des fichiers, sauf ceux qu'un projet utilise encore (gardés et comptés).
        Ordre : symboles, articles, puis définitions."""
        ordre = {"macro": 0, "symbole": 1, "article": 2, "définition": 3}
        for quoi, existants, gardes in sorted(self.a_retirer, key=lambda x: ordre[x[0]]):
            for cle, obj in list(existants.items()):
                if cle in gardes:
                    continue
                if self._utilise(obj):
                    self.compteurs[(quoi, "gardé(s) car utilisé(s)")] += 1
                    if isinstance(obj, Article):
                        obj.masque = True  # retiré des fichiers : gardé pour les projets, plus proposé
                    continue
                self.session.delete(obj)
                existants.pop(cle)
                self.compteurs[(quoi, "supprimé(s)")] += 1
            self.session.flush()

    # --- référentiels simples -----------------------------------------------

    def referentiels(self) -> tuple[dict[str, Fabricant], dict[str, Fournisseur]]:
        resultat = []
        for modele, elements, quoi in ((Fabricant, self.b.fabricants, "fabricant"), (Fournisseur, self.b.fournisseurs, "fournisseur")):
            existants = {o.code: o for o in self._tous(modele)}
            for e in elements:
                obj = existants.get(e.code)
                if obj is None:
                    obj = modele(profil_id=self.profil.id, code=e.code, nom=e.nom, code_court=e.code_court, site_web=e.site_web)
                    self.session.add(obj)
                    existants[e.code] = obj
                    self.compteurs[(quoi, "créé(s)")] += 1
                elif _affecter(obj, nom=e.nom, code_court=e.code_court, site_web=e.site_web):
                    self.compteurs[(quoi, "modifié(s)")] += 1
            resultat.append(existants)
        self.session.flush()
        return resultat[0], resultat[1]

    # --- définitions ----------------------------------------------------------

    def definitions(self) -> dict[str, DefinitionFonction]:
        existants = {o.code: o for o in self._tous(DefinitionFonction)}
        for d in self.b.definitions:
            def contenu(obj, _nouveau, d=d):
                _affecter(obj, code=d.code, type=d.type.value, role=d.role, libelle=dict(d.libelle),
                          nature_conducteurs=d.nature_conducteurs, points_logiques=_json(d.points_logiques))
            self._versionne("définition", existants, d.code, d, DefinitionFonction, contenu)
        self._retires("définition", existants, {d.code for d in self.b.definitions})
        self.session.flush()
        return existants

    # --- articles -------------------------------------------------------------

    def articles(self, fabricants, fournisseurs, definitions) -> dict[str, Article]:
        existants = {a.cle: a for a in self._tous(Article)}
        schemas = schemas_de(self.b)
        voulus = {a.cle: a for a in self.b.articles}

        # 1. Retirer d'abord les identifiants qui disparaissent (un identifiant peut changer d'article).
        #    Un article retiré des fichiers garde les siens, sauf ceux repris par un autre article.
        voulus_ids = {
            cle: {(sc, normaliser_identifiant(schemas[sc], v)) for sc, v in a.valeurs_identifiants()} for cle, a in voulus.items()
        }
        repris = set().union(*voulus_ids.values()) if voulus_ids else set()
        for cle, obj in existants.items():
            for ident in list(obj.identifiants):
                cle_id = (ident.schema, ident.valeur_normalisee)
                if cle_id not in voulus_ids.get(cle, set()) and (cle in voulus or cle_id in repris):
                    obj.identifiants.remove(ident)
        self.session.flush()

        # 2. Créer ou mettre à jour.
        for a in self.b.articles:
            def contenu(obj, nouveau, a=a):
                if nouveau:
                    obj.fabricant = fabricants[a.fabricant]
                    obj.reference = a.reference
                _affecter(
                    obj, designation=dict(a.designation), categorie=a.categorie, classe_etim=a.classe_etim,
                    classe_eclass=a.classe_eclass, attributs=_json(a.attributs), dimensions=_json(a.dimensions),
                    degagements=_json(a.degagements), fixation=a.fixation, hauteur_u=a.hauteur_u,
                    gabarit_percage=a.gabarit_percage, percage=_json(a.percage), modele_3d=_json(a.modele_3d), image=a.image, fiche_technique=a.fiche_technique,
                    est_ensemble=a.est_ensemble, composition=_json(a.composition), accessoires=_json(a.accessoires),
                    fiches=_json(a.fiches), pe_multiples=a.pe_multiples, abandonne=a.abandonne, remplacant=a.remplacant,
                )
                self._identifiants(obj, a, schemas)
                self._fonctions(obj, a, definitions)
            obj = self._versionne("article", existants, a.cle, a, Article, contenu, hors_version=("offres",))
            obj.masque = a.cle in self.masques  # hors version : masquer ne change pas l'article
            if obj.id is None:
                self.session.flush()
            self._offres(obj, a, fournisseurs)
        self._retires("article", existants, set(voulus))
        for cle, obj in existants.items():
            if cle not in voulus:
                for o in obj.offres:
                    if o.statut == StatutOffre.ACTIVE:
                        cloturer_offre(o, self.aujourdhui)
        self.session.flush()
        return existants

    def _identifiants(self, obj: Article, a: s.Article, schemas) -> None:
        presents = {(i.schema, i.valeur_normalisee): i for i in obj.identifiants}
        for schema, valeur in a.valeurs_identifiants():
            norm = normaliser_identifiant(schemas[schema], valeur)
            ident = presents.get((schema, norm))
            if ident is None:
                obj.identifiants.append(IdentifiantArticle(profil_id=self.profil.id, schema=schema, valeur=valeur, valeur_normalisee=norm))
            else:
                _affecter(ident, valeur=valeur)

    def _fonctions(self, obj: Article, a: s.Article, definitions) -> None:
        presents = {g.nom: g for g in obj.fonctions}
        for ordre, f in enumerate(a.fonctions):
            g = presents.pop(f.nom, None)
            if g is None:
                g = GabaritFonction(nom=f.nom)
                obj.fonctions.append(g)
            _affecter(g, definition=definitions[f.definition], noms=f.noms or {}, est_principale=f.principale, niveau=f.niveau,
                      designation=f.designation, section=f.section, voie=f.voie, role=f.role, debut=f.debut,
                      fin=f.fin, paire=f.paire, blinde_par=f.blinde_par, ordre=ordre)
            # Désignations en double admises (deux « + », comme EPLAN) : un point se retrouve par sa désignation et
            # son rang parmi les points de même désignation.
            points: dict[str, list[GabaritPoint]] = {}
            for gp in sorted(g.points, key=lambda x: x.ordre):
                points.setdefault(gp.marquage, []).append(gp)
            natures = {p["nom"]: p.get("nature", "signal") for p in definitions[f.definition].points_logiques or []}
            for rang, p in enumerate(f.points):
                memes = points.get(p.marquage) or []
                gp = memes.pop(0) if memes else None
                if gp is None:
                    gp = GabaritPoint(marquage=p.marquage)
                    g.points.append(gp)
                _affecter(gp, point_logique=p.point, nature=p.nature or natures.get(p.point, "signal"), groupe=p.groupe, ordre=rang)
            for gp in [x for memes in points.values() for x in memes]:
                g.points.remove(gp)
        for g in presents.values():
            obj.fonctions.remove(g)

    def _offres(self, obj: Article, a: s.Article, fournisseurs) -> None:
        voulues = {o.fournisseur for o in a.offres}
        for o in a.offres:
            nouvelle_offre(
                self.session, obj, fournisseurs[o.fournisseur], o.reference, prix=o.prix, devise=o.devise,
                quantite_min=o.quantite_min, valide_du=o.valide_du, valide_au=o.valide_au, compteurs=self.compteurs,
            )
        for offre in obj.offres:
            if offre.statut == StatutOffre.ACTIVE and offre.fournisseur.code not in voulues:
                cloturer_offre(offre, self.aujourdhui)
                self.compteurs[("offre", "close(s)")] += 1

    # --- symboles et règles ------------------------------------------------------

    def symboles(self, definitions) -> None:
        existants = {o.code: o for o in self._tous(Symbole)}
        for sy in self.b.symboles:
            def contenu(obj, _nouveau, sy=sy):
                _affecter(obj, code=sy.code, definition=definitions[sy.definition], nom=dict(sy.nom), geometrie=sy.geometrie,
                          grille=sy.grille, representation=sy.representation, variantes=list(sy.variantes), dessins=dict(sy.dessins),
                          transformations={k: list(v) for k, v in sy.transformations.items()}, image_contacts=sy.image_contacts,
                          ref_iec60617=sy.ref_iec60617,
                          origine=sy.origine, attribution=sy.attribution)
                presents = {p.nom: p for p in obj.ports}
                for ordre, p in enumerate(sy.ports):
                    port = presents.pop(p.nom, None)
                    if port is None:
                        port = PortSymbole(nom=p.nom)
                        obj.ports.append(port)
                    _affecter(port, x=p.x, y=p.y, direction=p.direction, point_logique=p.point, ordre=ordre)
                for port in presents.values():
                    obj.ports.remove(port)
            self._versionne("symbole", existants, sy.code, sy, Symbole, contenu)
        self._retires("symbole", existants, {sy.code for sy in self.b.symboles})
        self.session.flush()

    # --- macros -------------------------------------------------------------------

    def macros(self) -> None:
        existants = {o.code: o for o in self._tous(Macro)}
        for m in self.b.macros:
            def contenu(obj, _nouveau, m=m):
                _affecter(obj, code=m.code, type=m.type, nom=dict(m.nom), description=dict(m.description),
                          contenu=m.model_dump(mode="json", exclude={"notes"}))
            self._versionne("macro", existants, m.code, m, Macro, contenu)
        self._retires("macro", existants, {m.code for m in self.b.macros})
        self.session.flush()

    # --- modèles 3D d'article (Pro Panel, étape 4) ---------------------------------

    def modeles_3d(self, fichiers: dict[str, tuple]) -> None:
        """Fichiers de modèle 3D, un par empreinte : ceux des fichiers lus ajoutés ; ceux qu'aucun article du profil
        ne cite plus (article gardé car utilisé compris) retirés."""
        existants = {o.empreinte: o for o in self._tous(FichierModele3D)}
        for empreinte, (format_, contenu, *reste) in fichiers.items():
            source = reste[0] if reste else None  # fichier STEP du fabricant (Pro Panel, suite)
            if empreinte not in existants:
                self.session.add(FichierModele3D(profil_id=self.profil.id, empreinte=empreinte, format=format_,
                                                 taille=len(contenu), contenu=contenu, source=source))
                self.compteurs[("modèle 3D", "créé(s)")] += 1
            elif source is not None and existants[empreinte].source is None:
                existants[empreinte].source = source
        cites = {(a.modele_3d or {}).get("empreinte") for a in self._tous(Article)}
        for empreinte, obj in existants.items():
            if empreinte not in cites and empreinte not in fichiers:
                self.session.delete(obj)
                self.compteurs[("modèle 3D", "supprimé(s)")] += 1
        self.session.flush()

    # --- dictionnaire de traduction -------------------------------------------------

    def dictionnaire(self) -> None:
        """Entrées du dictionnaire du profil : créées, mises à jour, et retirées si elles ont
        disparu des fichiers (rien dans un projet ne les référence : la traduction est copiée)."""
        from tableau.traduction import normaliser

        existantes = {(o.langue, o.cle): o for o in self._tous(EntreeDictionnaire)}
        gardees: set[tuple[str, str]] = set()
        for e in self.b.traductions:
            cle = (e.langue, normaliser(e.source))
            if cle in gardees:
                continue  # doublon déjà signalé par le contrôle de la bibliothèque
            gardees.add(cle)
            obj = existantes.get(cle)
            if obj is None:
                self.session.add(EntreeDictionnaire(profil_id=self.profil.id, langue=e.langue, cle=cle[1],
                                                    source=e.source, textes=dict(e.textes), ne_pas_traduire=e.ne_pas_traduire))
                self.compteurs[("traduction", "créée(s)")] += 1
            elif _affecter(obj, source=e.source, textes=dict(e.textes), ne_pas_traduire=e.ne_pas_traduire):
                self.compteurs[("traduction", "modifiée(s)")] += 1
        for cle, obj in existantes.items():
            if cle not in gardees:
                self.session.delete(obj)
                self.compteurs[("traduction", "supprimée(s)")] += 1
        self.session.flush()


# --- offres ---------------------------------------------------------------------


def cloturer_offre(offre: OffreFournisseur, le: date) -> None:
    offre.statut = StatutOffre.CLOSE
    if offre.valide_au is None or offre.valide_au > le:
        offre.valide_au = le


def offre_active(session: Session, article: Article, fournisseur: Fournisseur) -> OffreFournisseur | None:
    return session.scalar(
        select(OffreFournisseur).where(
            OffreFournisseur.article_id == article.id,
            OffreFournisseur.fournisseur_id == fournisseur.id,
            OffreFournisseur.statut == StatutOffre.ACTIVE,
        )
    )


def nouvelle_offre(
    session: Session,
    article: Article,
    fournisseur: Fournisseur,
    reference: str,
    prix: float | None = None,
    devise: str | None = None,
    quantite_min: float = 1,
    valide_du: date | None = None,
    valide_au: date | None = None,
    compteurs: Counter | None = None,
) -> OffreFournisseur:
    """Enregistre une offre. Si elle diffère de l'offre active du couple, celle-ci est close :
    l'historique des prix est conservé. Une offre identique n'écrit rien."""
    if prix is not None and devise is None:
        raise ErreurDepot(msg("refus.bibliotheque.nouvelle_offre"))
    du = valide_du or maintenant().date()
    active = offre_active(session, article, fournisseur)
    if active is not None:
        identique = (
            active.reference_fournisseur == reference and active.prix == prix and active.devise == devise
            and active.quantite_min == quantite_min and active.valide_au == valide_au
            and (valide_du is None or active.valide_du == valide_du)
        )
        if identique:
            return active
        cloturer_offre(active, du)
        session.flush()
        if compteurs is not None:
            compteurs[("offre", "close(s)")] += 1
    offre = OffreFournisseur(
        article=article, fournisseur=fournisseur, reference_fournisseur=reference, prix=prix, devise=devise,
        quantite_min=quantite_min, valide_du=du, valide_au=valide_au, statut=StatutOffre.ACTIVE,
    )
    session.add(offre)
    session.flush()
    if compteurs is not None:
        compteurs[("offre", "créé(s)")] += 1
    return offre


# --- chargement -------------------------------------------------------------------


def charger_bibliotheque(
    session: Session, profil: Profil, lue: BibliothequeLue, moteur: MoteurStandard | None = None, langues=()
) -> ResultatBibliotheque:
    """Charge la bibliothèque lue sur disque dans le profil. Toute erreur de cohérence bloque."""
    b = lue.bibliotheque
    constats = [*lue.avis, *verifier_bibliotheque(b, moteur, langues)]
    if a_des_erreurs(constats):
        bloquants = [c for c in constats if c.gravite is Gravite.ERREUR]
        raise ErreurDepot(msg("refus.bibliotheque.charger_bibliotheque", n=len(bloquants)), bloquants)
    if profil.id is None:
        session.flush()
    meta = session.scalar(select(BibliothequeProfil).where(BibliothequeProfil.profil_id == profil.id))
    if meta is not None and meta.empreinte == lue.empreinte:
        return ResultatBibliotheque("inchangee", constats=constats)

    ch = _Chargeur(session, profil, b, lue.masques)
    fabricants, fournisseurs = ch.referentiels()
    definitions = ch.definitions()
    ch.articles(fabricants, fournisseurs, definitions)
    ch.symboles(definitions)
    ch.macros()
    ch.dictionnaire()
    ch.finir()
    ch.modeles_3d(lue.fichiers_3d)

    schemas = [x.model_dump(mode="json") for x in b.schemas_identifiants]
    if meta is None:
        session.add(BibliothequeProfil(profil_id=profil.id, empreinte=lue.empreinte, schemas_identifiants=schemas, charge_le=maintenant()))
    else:
        _affecter(meta, empreinte=lue.empreinte, schemas_identifiants=schemas, charge_le=maintenant())
    session.flush()
    return ResultatBibliotheque("chargee", ch.compteurs, constats)


# --- lecture ----------------------------------------------------------------------


def projets_employant(session: Session, article: Article, limite: int | None = None) -> list[str]:
    """Codes des projets qui emploient l'article (fonction, pont de bornier, objet ou accessoire d'implantation, barre de
    phase, fourniture), triés : ce que la gestion des articles signale avant de masquer ou supprimer, comme EPLAN."""
    from tableau.db.projets import Appareil, ArticleFonction, Fonction, Pont, Projet
    from tableau.db.schemas import AccessoireImplantation, BarrePhase, Fourniture, ObjetImplantation, Page

    ids = (
        select(Appareil.projet_id).join(Fonction, Fonction.appareil_id == Appareil.id)
        .join(ArticleFonction, ArticleFonction.fonction_id == Fonction.id).where(ArticleFonction.article_id == article.id)
        .union(select(Appareil.projet_id).join(Pont, Pont.bornier_id == Appareil.id).where(Pont.article_id == article.id),
               select(Page.projet_id).join(ObjetImplantation, ObjetImplantation.page_id == Page.id)
               .where(ObjetImplantation.article_id == article.id),
               select(Page.projet_id).join(AccessoireImplantation, AccessoireImplantation.page_id == Page.id)
               .where(AccessoireImplantation.article_id == article.id),
               select(BarrePhase.projet_id).where(BarrePhase.article_id == article.id),
               select(Fourniture.projet_id).where(Fourniture.article_id == article.id))
    ).subquery()
    requete = select(Projet.code).where(Projet.id.in_(select(ids.c[0]))).order_by(Projet.code)
    if limite:
        requete = requete.limit(limite)
    return list(session.scalars(requete))


def chercher_articles(session: Session, profil: Profil, texte: str, limite: int = 50, masques: bool = False) -> list[Article]:
    """Recherche par référence fabricant, désignation (toutes langues), catégorie, code du fabricant,
    identifiant (GTIN, numéro national…) ou référence fournisseur. Les articles masqués (gestion des articles) n'y
    sont pas, sauf `masques`."""
    t = texte.strip()
    compact = t.replace(" ", "")
    motif = f"%{t.lower()}%"
    # La désignation est cherchée dans le JSON sérialisé : tel quel (PostgreSQL) et avec les
    # caractères non ASCII échappés en \uXXXX (sérialisation par défaut de SQLite).
    designation = cast(Article.designation, String)
    echappe = json.dumps(t.lower())[1:-1]
    par_designation = [designation.ilike(motif)]
    if echappe != t.lower():
        echappe = echappe.replace("!", "!!").replace("%", "!%").replace("_", "!_")
        par_designation.append(designation.ilike(f"%{echappe}%", escape="!"))
    par_fabricant = select(Fabricant.id).where(Fabricant.code.ilike(motif))
    fab, sep, ref = t.partition(":")
    par_cle = [and_(Article.fabricant_id.in_(select(Fabricant.id).where(func.lower(Fabricant.code) == fab.lower())),
                    Article.reference.ilike(f"%{ref.lower()}%"))] if sep else []  # clé `acme:TB-2.5`
    par_id = select(IdentifiantArticle.article_id).where(
        IdentifiantArticle.profil_id == profil.id, IdentifiantArticle.valeur_normalisee == compact
    )
    par_offre = select(OffreFournisseur.article_id).where(
        func.replace(OffreFournisseur.reference_fournisseur, " ", "") == compact
    )
    requete = (
        select(Article)
        .where(Article.profil_id == profil.id)
        .where(or_(Article.reference.ilike(motif), Article.categorie.ilike(motif), Article.fabricant_id.in_(par_fabricant),
                   *par_designation, *par_cle, Article.id.in_(par_id), Article.id.in_(par_offre)))
        .order_by(Article.reference)
        .limit(limite)
    )
    if not masques:
        requete = requete.where(Article.masque.is_(False))
    return list(session.scalars(requete))


_CONDITION = re.compile(r"^\s*([A-Za-z_][\w.\-]*)\s*(!=|<=|>=|=|<|>|~)\s*(.*?)\s*$")
CHAMPS_FILTRE = ("fabricant", "reference", "categorie", "fixation", "classe_etim", "classe_eclass", "abandonne", "masque",
                 "remplacant")
"""Propriétés de l'article qu'un filtre nomme directement ; tout autre nom désigne un attribut (`In`, `Ue`, `poles`…)."""
_OUI = ("1", "oui", "true", "vrai", "ja", "yes")


def _nombre_filtre(texte: Any) -> float | None:
    m = re.match(r"^\s*(-?\d+(?:[.,]\d+)?)", str(texte))
    return float(m[1].replace(",", ".")) if m else None


def filtre_proprietes(expression: str | None):
    """Filtre par propriété de la gestion des articles (filtres d'EPLAN, comme la sélection d'articles) : conditions
    `nom op valeur` séparées par `;`, toutes vraies ; `op` parmi `=`, `!=`, `<`, `<=`, `>`, `>=`, `~` (contient).
    `nom` : une propriété de l'article (`CHAMPS_FILTRE`), `fonction` (critère « modèle de fonction » d'EPLAN : code,
    libellé ou nom d'une fonction du modèle de l'article, `fonction=contact_no`, `fonction~bobine` ; `=`, `!=`, `~`)
    ou un attribut (`In>=10`, `Ue~24`, `poles=3`). Un attribut
    à plage (`24..60 V`) répond par sa borne utile (`>` : le maximum, `<` : le minimum). Rend une fonction
    `article → bool` ; expression illisible : `ErreurDepot`."""
    conditions = []
    for morceau in (expression or "").split(";"):
        if not morceau.strip():
            continue
        m = _CONDITION.match(morceau)
        if m is None:
            raise ErreurDepot(msg("refus.bibliotheque.filtre", condition=morceau.strip()))
        conditions.append((m[1], m[2], m[3]))

    def valeurs(a: Article, nom: str) -> tuple[str, float | None, float | None] | None:
        """(texte, borne basse, borne haute) de la propriété ; None si l'article ne l'a pas."""
        if nom in CHAMPS_FILTRE:
            v = a.fabricant.code if nom == "fabricant" else getattr(a, nom)
            if v is None:
                return None
            if isinstance(v, bool):
                return ("oui" if v else "non"), None, None
            return str(v), None, None
        g = next((x for k, x in (a.attributs or {}).items() if k.lower() == nom.lower()), None)
        if g is None:
            return None
        if not isinstance(g, dict):
            g = {"valeur": g}
        if g.get("min") is not None and g.get("max") is not None:
            texte = f"{g['min']}..{g['max']} {g.get('unite') or ''}".strip()
            return texte, float(g["min"]), float(g["max"])
        v = g.get("valeur")
        texte = " ".join(str(x) for x in (v, g.get("unite"), g.get("nature")) if x not in (None, ""))
        n = None if isinstance(v, bool) else (float(v) if isinstance(v, (int, float)) else _nombre_filtre(v))
        return texte, n, n

    def fonctions(a: Article) -> list[str]:
        """Textes du modèle de fonctions de l'article : code et libellés de chaque définition, nom de la fonction."""
        out = []
        for g in a.fonctions or []:
            d = g.definition
            out += [d.code, *(d.libelle or {}).values(), g.nom]
        return [t.lower() for t in out if t]

    def vrai(a: Article, nom: str, op: str, attendu: str) -> bool:
        if nom == "fonction":  # critère « modèle de fonction » d'EPLAN : une fonction du modèle de l'article
            textes, cible = fonctions(a), attendu.lower()
            if op == "~":
                return any(cible in t for t in textes)
            if op in ("=", "!="):
                return (cible in textes) == (op == "=")
            return False
        v = valeurs(a, nom)
        if v is None:
            return op == "!="
        texte, bas, haut = v
        cible = _nombre_filtre(attendu)
        if op in ("<", "<=", ">", ">="):
            if cible is None or bas is None or haut is None:
                return False
            borne = haut if op in (">", ">=") else bas
            return {"<": borne < cible, "<=": borne <= cible, ">": borne > cible, ">=": borne >= cible}[op]
        if op == "~":
            return attendu.lower() in texte.lower()
        if nom in ("abandonne", "masque"):
            egal = texte == ("oui" if attendu.lower() in _OUI else "non")
        else:
            nombre_seul = re.fullmatch(r"-?\d+(?:[.,]\d+)?", attendu.strip()) is not None
            egal = texte.lower() == attendu.lower() or (
                nombre_seul and cible is not None and bas is not None and haut is not None and bas <= cible <= haut)
        return egal if op == "=" else not egal

    return lambda a: all(vrai(a, *c) for c in conditions)


def macros_du_profil(session: Session, profil: Profil) -> list[Macro]:
    return list(session.scalars(select(Macro).where(Macro.profil_id == profil.id).order_by(Macro.code)))


def macro_par_code(session: Session, profil: Profil, code: str) -> Macro:
    m = session.scalar(select(Macro).where(Macro.profil_id == profil.id, Macro.code == code))
    if m is None:
        raise ErreurDepot(msg("refus.bibliotheque.macro_par_code", code=code, code2=profil.code))
    return m


def article_par_cle(session: Session, profil: Profil, cle: str) -> Article | None:
    fabricant, _, reference = cle.partition(":")
    return session.scalar(
        select(Article).join(Fabricant, Article.fabricant_id == Fabricant.id)
        .where(Article.profil_id == profil.id, Fabricant.code == fabricant, Article.reference == reference)
    )


def articles_par_reference(session: Session, profil: Profil, reference: str) -> list[Article]:
    """Articles du profil dont la référence (sans fabricant) est `reference`, casse ignorée, triés par code."""
    trouves = session.scalars(
        select(Article).join(Fabricant, Article.fabricant_id == Fabricant.id)
        .where(Article.profil_id == profil.id, func.lower(Article.reference) == reference.strip().lower())
    )
    return sorted(trouves, key=lambda a: a.cle)


def fichier_modele_3d(session: Session, profil: Profil, empreinte: str) -> FichierModele3D | None:
    """Fichier de modèle 3D d'article du profil, par empreinte (Pro Panel, étape 4)."""
    return session.scalar(select(FichierModele3D).where(FichierModele3D.profil_id == profil.id,
                                                        FichierModele3D.empreinte == empreinte))


def entrees_dictionnaire(session: Session, profil: Profil) -> list[EntreeDictionnaire]:
    return list(session.scalars(
        select(EntreeDictionnaire)
        .where(EntreeDictionnaire.profil_id == profil.id)
        .order_by(EntreeDictionnaire.langue, EntreeDictionnaire.cle)
    ))


def dictionnaire_du_profil(session: Session, profil: Profil):
    """Dictionnaire de traduction du profil, prêt à l'emploi (`tableau.traduction.Dictionnaire`)."""
    from tableau.traduction import Dictionnaire

    return Dictionnaire.depuis(o.entree() for o in entrees_dictionnaire(session, profil))


__all__ = [
    "ResultatBibliotheque", "article_par_cle", "articles_par_reference", "charger_bibliotheque", "chercher_articles",
    "cloturer_offre", "dictionnaire_du_profil", "entrees_dictionnaire", "fichier_modele_3d", "macro_par_code",
    "macros_du_profil", "nouvelle_offre", "offre_active",
]
