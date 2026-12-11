"""Échange XML du projet entier, comme l'export et l'import de projet d'EPLAN au format XML
(« Projekt exportieren / importieren », `*.epj` / `*.xml`) : un seul fichier porte tout le projet, pour le
transmettre, l'archiver hors base ou le recréer sous un autre code, dans le même profil ou dans un autre.

Format décrit dans `docs/architecture/format-xml-projet.md` (version `FORMAT`). En bref :

    <projet-tableau format="1" profil="…" version-standard="…" empreinte-standard="…">
      <projet code titre langue …>          propriétés, notes
      <structures>                          repères de structure (=, +, &…)
      <appareils>                           appareils, fonctions (articles par clé, points de connexion,
                                            affectations de conducteur), ponts de bornier
      <rapports>                            blocs de rapport
      <pages>                               pages et tout ce qui y est posé (symboles, boîtes noires, liaisons,
                                            interruptions, définitions, câbles, dessin libre, implantation)
      <insertions>                          macros insérées (lien vers la macro du profil)
      <messages>                            constats marqués traités
      <revisions>                           révisions figées (en option), instantané, diff, vérifié, validé et
                                            révisions de page compris
    </projet-tableau>

Principes :

- **Références internes par identifiant du fichier** (`A3`, `A3.F2`, `A3.F2.P1`, `P4`, `P4.7`), jamais par
  UUID : un fichier ne dépend pas de la base d'origine. Les identifiants découlent d'un **ordre stable**
  (appareils par repère, fonctions par rang, pages dans l'ordre du projet, objets d'une page dans l'ordre
  où elle les tient) : exporter deux fois le même projet donne deux fichiers identiques, et un projet
  importé puis réexporté redonne le même fichier (au code près). Pas d'horodatage d'export, pour la même
  raison.
- **Bibliothèque par clé** : articles par `fabricant:référence`, définitions de fonction et symboles par
  code, comme EPLAN référence ses articles par numéro. La bibliothèque elle-même n'est pas dans le fichier :
  elle vit dans le profil.
- Valeurs libres (propriétés, textes multilingues) en éléments ; une valeur non textuelle (nombre, liste)
  porte `type="json"`. Contenus structurés (page de rapport générée, liens d'une insertion, instantané d'une
  révision) en JSON canonique dans un élément `<json>`.
- Lecture sûre (`lire_xml`) : **aucune déclaration DOCTYPE ni entité admise**, taille bornée, comme
  l'import AutomationML (`tableau.exports.aml.verifier_xml`).

L'instantané de révision (`tableau.db.instantane`) n'est pas ce format : il résume le projet pour le
comparer (champs aplatis, zones), il ne suffit pas à le recréer. Il sert de **contrôle** à l'import :
le projet recréé a le même instantané que l'original (au code près).
"""

from __future__ import annotations

import json
import re
import uuid
import xml.etree.ElementTree as ET
from collections.abc import Mapping
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from tableau.db.projets import ASPECTS, Appareil, Fonction, Projet, StatutRevision, texte_structure

FORMAT = 1
"""Version du format : un fichier d'une version supérieure est refusé à l'import. Les éléments et attributs
facultatifs ajoutés depuis (révisions de page, vérifié et validé, portée d'un message traité, textes libres
multilingues) ne changent pas le sens des existants : le format reste 1."""
RACINE = "projet-tableau"
TAILLE_MAX = 200 * 1024 * 1024


# --- valeurs ------------------------------------------------------------------------------------

_HORS_XML = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")
"""Caractères qu'XML 1.0 ne sait pas écrire, même échappés (contrôles C0 hors tabulation et sauts de ligne)."""


def texte_xml(v: str) -> str:
    """Texte écrivible en XML 1.0 : tabulation verticale et saut de page (retours à la ligne collés de Word ou
    d'Excel) → saut de ligne, autres caractères de contrôle retirés. Sans cela le fichier écrit serait illisible
    à la relecture."""
    if not _HORS_XML.search(v):
        return v
    return _HORS_XML.sub("", v.replace("\x0b", "\n").replace("\x0c", "\n"))


def nettoyer_arbre(racine: ET.Element) -> None:
    """Rend tout l'arbre écrivible en XML 1.0 (textes, fins de texte, attributs), voir `texte_xml`."""
    for e in racine.iter():
        if e.text:
            e.text = texte_xml(e.text)
        if e.tail:
            e.tail = texte_xml(e.tail)
        for k, v in e.attrib.items():
            if _HORS_XML.search(v):
                e.attrib[k] = texte_xml(v)


def nombre(v: float | int) -> str:
    """Nombre sans perte et sans zéro inutile : `5`, `2.5`, `0.1` (la représentation la plus courte qui
    redonne exactement le même flottant)."""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        return str(v)
    f = float(v)
    return str(int(f)) if f.is_integer() and abs(f) < 1e15 else repr(f)


def _attributs(e: ET.Element, **valeurs: Any) -> ET.Element:
    """Pose les attributs non vides (`None` n'est pas écrit) ; `_` des noms Python → `-`."""
    for k, v in valeurs.items():
        if v is None:
            continue
        nom = k.rstrip("_").replace("_", "-")
        if isinstance(v, bool):
            e.set(nom, "true" if v else "false")
        elif isinstance(v, (int, float)):
            e.set(nom, nombre(v))
        else:
            e.set(nom, str(v))
    return e


def _sous(parent: ET.Element, tag: str, **valeurs: Any) -> ET.Element:
    return _attributs(ET.SubElement(parent, tag), **valeurs)


def json_canonique(v: Any) -> str:
    return json.dumps(v, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _json(parent: ET.Element, tag: str, v: Any) -> None:
    if v is None:
        return
    ET.SubElement(parent, tag).text = json_canonique(v)


def _dict(parent: ET.Element, conteneur: str, entree: str, cle: str, d: Mapping[str, Any] | None) -> None:
    """`{"fr": "Relais"}` → `<conteneur><entree cle="fr">Relais</entree></conteneur>` (clés triées) ; une
    valeur qui n'est pas un texte porte `type="json"`."""
    if not d:
        return
    c = ET.SubElement(parent, conteneur)
    for k in sorted(d):
        v = d[k]
        e = ET.SubElement(c, entree, {cle: str(k)})
        if isinstance(v, str):
            e.text = v
        else:
            e.set("type", "json")
            e.text = json_canonique(v)


def _texte(parent: ET.Element, tag: str, v: str | None) -> None:
    if v is not None:
        ET.SubElement(parent, tag).text = v


def _iso(v) -> str | None:
    return v.isoformat() if v is not None else None


# --- identifiants du fichier ----------------------------------------------------------------------


def _signature(*valeurs: Any) -> str:
    return json.dumps(valeurs, ensure_ascii=False, sort_keys=True, default=str)


def _cle_fonction(f: Fonction) -> tuple:
    return (f.ordre or 0, f.designation or "", f.nom, _signature(
        f.definition.code if f.definition else None, f.est_principale, f.libelle, f.proprietes, f.adresse, f.mnemonique,
        f.station, f.chassis, f.emplacement, f.bus, f.adresse_station,
        [(a.ordre, a.article.cle, a.quantite) for a in f.articles],
        [(p.ordre, p.marquage, p.point_logique, p.nature) for p in f.points]))


def _cle_appareil(a: Appareil) -> tuple:
    return (a.repere, _signature(a.libelle, a.proprietes, a.notes, a.repere_manuel,
                                 [_cle_fonction(f) for f in sorted(a.fonctions, key=_cle_fonction)]))


class _Ids:
    """Identifiants du fichier : objet de la base (UUID) → identifiant (`A3.F2`)."""

    def __init__(self) -> None:
        self.par_uuid: dict[uuid.UUID, str] = {}

    def poser(self, objet, ident: str) -> str:
        self.par_uuid[objet.id] = ident
        return ident

    def __call__(self, objet) -> str | None:
        return None if objet is None else self.par_uuid[objet.id]

    def de_uuid(self, valeur: Any) -> str | None:
        try:
            return self.par_uuid.get(uuid.UUID(str(valeur)))
        except ValueError:
            return None

    def remplacer(self, v: Any) -> Any:
        """Liens d'une insertion de macro : chaque UUID connu devient `ref:<identifiant>`."""
        if isinstance(v, list):
            return [self.remplacer(x) for x in v]
        if isinstance(v, dict):
            return {k: self.remplacer(x) for k, x in v.items()}
        if isinstance(v, str) and len(v) in (32, 36) and (ident := self.de_uuid(v)) is not None:
            return f"ref:{ident}"
        return v


# --- export -----------------------------------------------------------------------------------------


def _articles(e: ET.Element, f: Fonction) -> None:
    for a in sorted(f.articles, key=lambda a: (a.ordre, a.article.cle)):
        _sous(e, "article", cle=a.article.cle, quantite=a.quantite, ordre=a.ordre)


def _appareils(racine: ET.Element, projet: Projet, ids: _Ids) -> None:
    appareils = sorted(projet.appareils, key=_cle_appareil)
    # Tous les identifiants d'abord : une affectation ou un pont peut viser un autre appareil.
    for i, a in enumerate(appareils, 1):
        ida = ids.poser(a, f"A{i}")
        for j, f in enumerate(sorted(a.fonctions, key=_cle_fonction), 1):
            idf = ids.poser(f, f"{ida}.F{j}")
            for k, p in enumerate(sorted(f.points, key=lambda p: (p.ordre, p.marquage, p.point_logique or "", p.nature)), 1):
                ids.poser(p, f"{idf}.P{k}")
    conteneur = ET.SubElement(racine, "appareils")
    for a in appareils:
        e = _sous(conteneur, "appareil", id=ids(a), identifiant=a.identifiant, structure=texte_structure(a) or None,
                  repere_manuel=a.repere_manuel or None, cable=ids(a.cable) if a.cable is not None else None,
                  fiche_cable=a.fiche_cable, fiche_appariee=ids(a.fiche_appariee) if a.fiche_appariee is not None else None,
                  imbrique_dans=ids(a.imbrique_dans) if a.imbrique_dans is not None else None)
        _dict(e, "libelle", "texte", "langue", a.libelle)
        _dict(e, "proprietes", "propriete", "nom", a.proprietes)
        _texte(e, "notes", a.notes)
        for f in sorted(a.fonctions, key=_cle_fonction):
            g = f.gabarit
            ef = _sous(e, "fonction", id=ids(f), nom=f.nom, designation=f.designation,
                       definition=f.definition.code if f.definition else None, principale=f.est_principale or None,
                       ordre=f.ordre, gabarit=f"{g.article.cle}#{g.ordre}" if g is not None else None,
                       adresse=f.adresse, mnemonique=f.mnemonique, station=f.station, chassis=f.chassis,
                       emplacement=f.emplacement, bus=f.bus, adresse_station=f.adresse_station)
            _dict(ef, "libelle", "texte", "langue", f.libelle)
            _dict(ef, "proprietes", "propriete", "nom", f.proprietes)
            _articles(ef, f)
            for p in sorted(f.points, key=lambda p: (p.ordre, p.marquage, p.point_logique or "", p.nature)):
                _sous(ef, "point", id=ids(p), marquage=p.marquage, point_logique=p.point_logique, nature=p.nature,
                      ordre=p.ordre, gabarit=p.gabarit_point.ordre if p.gabarit_point is not None else None)
            if f.affectation is not None:
                af = f.affectation
                _sous(ef, "affectation", de=ids.de_uuid(af.point_a_id), vers=ids.de_uuid(af.point_b_id), texte=af.texte,
                      automatique=af.automatique or None)
        for p in sorted(a.ponts, key=lambda p: (ids(p.borne_a), ids(p.borne_b), p.type)):
            ep = _sous(e, "pont", a=ids(p.borne_a), b=ids(p.borne_b), type=p.type,
                       article=p.article.cle if p.article else None, quantite=p.quantite)
            _dict(ep, "proprietes", "propriete", "nom", p.proprietes)
        # Liaisons de bus (topologie de bus) : écrites avec l'appareil du port A.
        liaisons = [l for f in a.fonctions for l in f.liaisons_bus_a]
        for l in sorted(liaisons, key=lambda l: (ids(l.port_a), ids(l.port_b))):
            el = _sous(e, "liaison-bus", a=ids(l.port_a), b=ids(l.port_b), cable=ids(l.cable) if l.cable is not None else None)
            _dict(el, "proprietes", "propriete", "nom", l.proprietes)


def _type_representation(r) -> str | None:
    """Type de représentation, écrit seulement s'il n'est pas `principale` (renvoi de paire, vue d'ensemble)."""
    return None if r.type_representation in (None, "principale") else r.type_representation


def _objets_page(page, ids: _Ids) -> list[tuple[str, Any, dict[str, Any]]]:
    """Objets posés sur la page : (balise, objet, attributs), par sorte, chaque sorte dans l'ordre où la page
    la tient (ordre de création). Recréés dans cet ordre, ils le gardent : les repères en double d'une même
    page (étages d'un bornier) gardent leur rang, et avec lui leur zone de révision (`instantane._zones`)."""
    objets: list[tuple[str, Any, dict[str, Any]]] = []
    for s in page.placements:
        objets.append(("symbole", s, dict(fonction=ids(s.fonction), symbole=s.symbole.code, x=s.x, y=s.y,
                                          rotation=s.rotation or None, miroir=s.miroir or None,
                                          principal=s.principal, conducteurs=s.conducteurs,
                                          type_representation=_type_representation(s),
                                          affichage_renvois=s.affichage_renvois)))
    for b in page.boites_noires:
        objets.append(("boite-noire", b, dict(fonction=ids(b.fonction), x=b.x, y=b.y, largeur=b.largeur,
                                              hauteur=b.hauteur, principal=b.principal,
                                              type_representation=_type_representation(b),
                                              affichage_renvois=b.affichage_renvois)))
    for s in page.liaisons:
        objets.append(("liaison", s, dict(type=s.type, x=s.x, y=s.y, rotation=s.rotation or None, cibles=s.cibles,
                                          representation=s.representation)))
    for li in page.lignes_liaison:
        objets.append(("ligne-liaison", li, dict(x1=li.x1, y1=li.y1, x2=li.x2, y2=li.y2)))
    for i in page.interruptions:
        objets.append(("interruption", i, dict(cle=i.cle, x=i.x, y=i.y, direction=i.direction,
                                               source_etoile=i.source_etoile or None, tous_renvois=i.tous_renvois or None)))
    for d in page.definitions:
        objets.append(("definition-potentiel", d, dict(x=d.x, y=d.y, nom=d.nom, nature=d.nature, role=d.role,
                                                       tension=d.tension, couleur=d.couleur, section=d.section)))
    for k in page.coupures:
        objets.append(("coupure", k, dict(x=k.x, y=k.y)))
    for d in page.definitions_liaison:
        objets.append(("definition-liaison", d, dict(x=d.x, y=d.y, numero=d.numero, couleur=d.couleur, section=d.section,
                                                     type_conducteur=d.type_conducteur, paire=d.paire, externe=d.externe or None,
                                                     section_alternative=d.section_alternative,
                                                     automatique=d.automatique or None, inverse=d.inverse or None,
                                                     garder_fil=d.garder_fil or None)))
    for d in page.definitions_cable:
        objets.append(("definition-cable", d, dict(fonction=ids(d.fonction), x1=d.x1, y1=d.y1, x2=d.x2, y2=d.y2)))
    for b in page.blindages:
        objets.append(("blindage", b, dict(fonction=ids(b.fonction), x1=b.x1, y1=b.y1, x2=b.x2, y2=b.y2, raccord=b.raccord,
                                           direction=b.direction)))
    for o in page.objets:
        objets.append(("objet", o, dict(type=o.type, x=o.x, y=o.y, largeur=o.largeur, hauteur=o.hauteur, x2=o.x2, y2=o.y2,
                                        epaisseur=o.epaisseur, style=o.style, ferme=o.ferme or None, lien=o.lien,
                                        taille_texte=o.taille_texte, angle=o.angle, alignement=o.alignement, rempli=o.rempli or None, fleches=o.fleches,
                                        filtre=o.filtre,  # rapport intégré : filtre de structure des données
                                        boite=ids.de_uuid(o.boite_id) if o.boite_id else None)))  # boîte posée avant
    for b in page.bords_macro:
        objets.append(("bord-macro", b, dict(nom=b.nom, variante=b.variante, type=b.type, x=b.x, y=b.y, largeur=b.largeur,
                                             hauteur=b.hauteur, insertion_x=b.insertion_x, insertion_y=b.insertion_y,
                                             usage=b.usage if b.usage != "definissant" else None,
                                             attribution_manuelle=True if b.attribution_manuelle else None)))
    for o in page.objets_implantation:
        objets.append(("objet-implantation", o, dict(type=o.type, designation=o.designation, x=o.x, y=o.y, largeur=o.largeur,
                                                     hauteur=o.hauteur, article=o.article.cle if o.article else None)))
    # Réseau de topologie : points et cibles d'abord, les chemins les visent (`depart`, `arrivee`).
    ordre = {"point": 0, "cible": 1, "chemin": 2}
    for o in sorted(page.objets_topologie, key=lambda o: (ordre[o.type], o.designation, o.x, o.y)):
        objets.append(("objet-topologie", o, dict(
            type=o.type, designation=o.designation or None, x=o.x, y=o.y, longueur=o.longueur,
            structure=o.structure.texte if o.structure is not None else None,
            appareil=ids.de_uuid(o.appareil_id) if o.appareil_id else None,
            depart=ids.de_uuid(o.depart_id) if o.depart_id else None,
            arrivee=ids.de_uuid(o.arrivee_id) if o.arrivee_id else None)))

    return objets


def _poles_barres(q) -> str | None:
    """Pôles du jeu de barres choisis pour l'appareil placé (`L2-L3`, `L1+N`) ; None : par défaut."""
    from tableau.db.depot_barres import poles_choisis, texte_poles

    choix = poles_choisis(q)
    return texte_poles(choix) if choix else None


def _implantation_page(page, ids: _Ids) -> list[tuple[str, Any, dict[str, Any]]]:
    """Appareils et accessoires placés : ils visent un rail (objet d'implantation), identifié avant eux."""
    objets: list[tuple[str, Any, dict[str, Any]]] = []
    for q in page.placements_implantation:
        objets.append(("placement-implantation", q, dict(fonction=ids(q.fonction), x=q.x, y=q.y, largeur=q.largeur,
                                                         hauteur=q.hauteur, rotation=q.rotation or None, rail=ids(q.rail),
                                                         adaptateur=q.adaptateur.cle if q.adaptateur is not None else None,
                                                         poles=_poles_barres(q), **{"rang-article": q.rang_article or None})))
    for a in page.accessoires_implantation:
        objets.append(("accessoire-implantation", a, dict(type=a.type, designation=a.designation, x=a.x, y=a.y,
                                                          largeur=a.largeur, hauteur=a.hauteur, rail=ids(a.rail),
                                                          article=a.article.cle if a.article else None,
                                                          **{"source-objet": ids(a.source_objet), "source-fonction": ids(a.source_fonction)})))
    return objets


def _pages(racine: ET.Element, session: Session, projet: Projet, ids: _Ids, rapports: dict) -> None:
    from tableau.db.depot_schemas import pages

    conteneur = ET.SubElement(racine, "pages")
    for i, p in enumerate(pages(session, projet), 1):
        idp = ids.poser(p, f"P{i}")
        e = _sous(conteneur, "page", id=idp, numero=p.numero, structure=texte_structure(p) or None, type=p.type,
                  cartouche=p.cartouche, ordre=p.ordre, formulaire=p.formulaire, echelle=p.echelle,
                  cotes=p.cotes if p.cotes else None, vue=p.vue, rapport=rapports.get(p.rapport_id),
                  verifie_par=p.verifie_par, verifie_le=_iso(p.verifie_le), valide_par=p.valide_par,
                  valide_le=_iso(p.valide_le))
        _dict(e, "nom", "texte", "langue", p.nom)
        _dict(e, "proprietes", "propriete", "nom", p.proprietes)
        _json(e, "contenu", p.contenu)
        k = 0
        for balise, o, attrs in _objets_page(p, ids):
            k += 1
            ids.poser(o, f"{idp}.{k}")
            if balise == "boite-noire":
                for j, pa in enumerate(sorted(o.points, key=lambda pa: (pa.ordre, ids(pa.point), pa.cote, pa.position)), 1):
                    ids.poser(pa, f"{idp}.{k}.{j}")
        for balise, o, attrs in _implantation_page(p, ids):
            k += 1
            ids.poser(o, f"{idp}.{k}")
        for balise, o, attrs in [*_objets_page(p, ids), *_implantation_page(p, ids)]:
            eo = _sous(e, balise, id=ids(o), **attrs)
            if balise == "symbole":
                _dict(eo, "textes", "texte", "nom", o.textes)
            elif balise == "boite-noire":
                for pa in sorted(o.points, key=lambda pa: (pa.ordre, ids(pa.point), pa.cote, pa.position)):
                    _sous(eo, "point-appareil", id=ids(pa), point=ids(pa.point), cote=pa.cote, position=pa.position,
                          ordre=pa.ordre)
            elif balise == "objet":
                _texte(eo, "contenu", o.contenu)
                _dict(eo, "textes", "texte", "langue", o.textes)
                _json(eo, "donnees", o.donnees)  # rapport intégré : contenu calculé, gardé jusqu'à « actualiser »
                for px, py in o.points or []:
                    _sous(eo, "sommet", x=float(px), y=float(py))
                for contour in o.ilots or []:  # îlots d'une polyligne fermée (contours intérieurs)
                    ilot = _sous(eo, "ilot")
                    for px, py in contour:
                        _sous(ilot, "sommet", x=float(px), y=float(py))
            elif balise in ("objet-implantation", "accessoire-implantation"):
                _dict(eo, "proprietes", "propriete", "nom", o.proprietes)
            elif balise == "objet-topologie":
                _dict(eo, "proprietes", "propriete", "nom", o.proprietes)
                for px, py in o.points or []:  # sommets d'un chemin de routage
                    _sous(eo, "sommet", x=float(px), y=float(py))
            elif balise == "placement-implantation":  # dégagements de montage propres au placement (sinon l'article)
                _json(eo, "degagements", o.degagements)
            elif balise == "bord-macro":
                _dict(eo, "description", "texte", "langue", o.description)
                if o.attribution_manuelle:  # objets affectés à la main : leurs identifiants dans le fichier
                    _json(eo, "objets", ids.remplacer(o.objets))
            elif balise == "ligne-liaison":
                for px, py in o.points or []:  # coudes de la ligne
                    _sous(eo, "sommet", x=float(px), y=float(py))


def exporter_xml(session: Session, projet: Projet, revisions: bool = False) -> bytes:
    """Le projet entier en XML (UTF-8). `revisions` : joindre les révisions figées (instantané et diff compris)."""
    from tableau.db.messages import MessageTraite
    from tableau.db.schemas import InsertionMacro, Rapport

    v = projet.version_standard
    racine = _attributs(ET.Element(RACINE), format=FORMAT, profil=projet.profil.code, version_standard=v.numero,
                        empreinte_standard=v.empreinte)
    ep = _sous(racine, "projet", code=projet.code, titre=projet.titre, langue=projet.langue,
               schema_controle=projet.schema_controle, nuages_revision=projet.nuages_revision,
               traduction_saisie=projet.traduction_saisie)
    _dict(ep, "proprietes", "propriete", "nom", projet.proprietes)
    _texte(ep, "notes", projet.notes)
    _texte(ep, "positions", json.dumps(projet.positions, ensure_ascii=False, sort_keys=True) if projet.positions else None)

    st = ET.SubElement(racine, "structures")
    for r in sorted(projet.structures, key=lambda r: (ASPECTS.index(r.aspect), r.ordre, r.code)):
        es = _sous(st, "structure", aspect=r.aspect, code=r.code, ordre=r.ordre)
        _dict(es, "description", "texte", "langue", r.description)

    ids = _Ids()
    _appareils(racine, projet, ids)

    rapports = sorted(session.scalars(select(Rapport).where(Rapport.projet_id == projet.id)),
                      key=lambda r: (r.ordre, r.numero, r.formulaire, r.structure or "", r.filtre or ""))
    from tableau.db.depot_rapports import element_modeles, modeles

    if liste_modeles := modeles(session, projet):  # modèles de rapports du projet (« Auswertungsvorlagen » d'EPLAN)
        racine.append(element_modeles(liste_modeles))
    noms_modeles = {m.id: m.nom for m in liste_modeles}
    noms_rapports = {}
    er = ET.SubElement(racine, "rapports")
    for i, r in enumerate(rapports, 1):
        noms_rapports[r.id] = ids.poser(r, f"R{i}")
        _sous(er, "rapport", id=noms_rapports[r.id], formulaire=r.formulaire, filtre=r.filtre, structure=r.structure,
              decoupage=r.decoupage, modele=noms_modeles.get(r.modele_id), numero=r.numero, ordre=r.ordre,
              fige=True if r.fige else None, genere_le=_iso(r.genere_le))

    _pages(racine, session, projet, ids, noms_rapports)

    ei = ET.SubElement(racine, "insertions")
    insertions = session.scalars(select(InsertionMacro).where(InsertionMacro.projet_id == projet.id)).all()
    for k, ins in enumerate(sorted(insertions, key=lambda i: (i.inseree_le.isoformat() if i.inseree_le else "", i.code, i.x, i.y,
                                                              ids(i.page) or "")), 1):
        idi = ids.poser(ins, f"M{k}")
        e = _sous(ei, "insertion", id=idi, liee=ids.de_uuid(ins.liee_a_id) if ins.liee_a_id else None,
                  rotation=ins.rotation or None, miroir=True if ins.miroir else None, code=ins.code, type=ins.type, variante=ins.variante, jeu=ins.jeu,
                  structure=ins.structure, adresses=ins.adresses, page=ids(ins.page), x=ins.x, y=ins.y, numero=ins.numero,
                  version=ins.version, empreinte=ins.empreinte, inseree_le=_iso(ins.inseree_le))
        _json(e, "valeurs", ins.valeurs)
        _json(e, "appareils", ids.remplacer(ins.appareils))
        _json(e, "objets", ids.remplacer(ins.objets))
        _json(e, "pages", ids.remplacer(ins.pages))

    em = ET.SubElement(racine, "messages")
    for m in sorted(session.scalars(select(MessageTraite).where(MessageTraite.projet_id == projet.id)),
                    key=lambda m: (m.regle, m.objet, m.message, m.schema)):
        e = _sous(em, "message", regle=m.regle, objet=m.objet, gravite=m.gravite, schema=m.schema or None)
        _texte(e, "texte", m.message)
        _texte(e, "commentaire", m.commentaire)

    from tableau.db.schemas import TraceRoutage

    traces = sorted(session.scalars(select(TraceRoutage).where(TraceRoutage.projet_id == projet.id)),
                    key=lambda t: (t.lieu.texte if t.lieu else "", t.cle))
    if traces:  # tracés imposés (Pro Panel, suite : Verlegestreckenvorgabe d'EPLAN)
        et = ET.SubElement(racine, "traces-routage")
        for t in traces:
            dessine = not t.fige and bool(t.points)  # tracé dessiné : points de passage et porteur de chacun
            e = _sous(et, "trace", lieu=t.lieu.texte if t.lieu else None, cle=t.cle, fige=True if t.fige else None,
                      dessine=True if dessine else None)
            _json(e, "passages", t.passages or [])
            if t.fige or dessine:
                _json(e, "points", t.points or [])
                _json(e, "porteurs", t.porteurs or [])

    from tableau.db.depot_barres import barres_du_projet

    barres = barres_du_projet(session, projet)
    if barres:  # liaisons par barre de phase : les points de connexion réunis par chaque barre
        eb = ET.SubElement(racine, "barres-phase")
        for b in barres:
            e = _sous(eb, "barre-phase", designation=b.designation, article=b.article.cle if b.article is not None else None,
                      quantite=b.quantite)
            for ident in sorted(i for i in (ids.de_uuid(v) for v in b.points or []) if i is not None):
                _sous(e, "point", ref=ident)
            _dict(e, "proprietes", "propriete", "nom", b.proprietes)

    from tableau.db.depot_fournitures import fournitures_du_projet

    fournitures = fournitures_du_projet(session, projet)
    if fournitures:  # articles du projet sans appareil (« Projektartikel » d'EPLAN)
        ef = ET.SubElement(racine, "fournitures")
        for f in fournitures:
            _sous(ef, "fourniture", article=f.article.cle, quantite=f.quantite, structure=f.structure or None,
                  remarque=f.remarque or None)

    from tableau.db.schemas import RoutageLieu

    routages = sorted(session.scalars(select(RoutageLieu).where(RoutageLieu.projet_id == projet.id)),
                      key=lambda r: r.lieu.texte if r.lieu else "")
    if routages:  # réglages du routage de chaque lieu (le résultat, lui, se recalcule)
        eg = ET.SubElement(racine, "routages")
        for r in routages:
            e = _sous(eg, "routage", lieu=r.lieu.texte if r.lieu else None)
            _json(e, "parametres", r.parametres or {})

    if revisions:
        ev = ET.SubElement(racine, "revisions")
        for r in sorted(projet.revisions, key=lambda r: r.numero):
            if r.statut is not StatutRevision.FIGEE:
                continue
            e = _sous(ev, "revision", numero=r.numero, indice=r.indice, base_indice=r.base_indice, evenement=r.evenement,
                      date=_iso(r.date_revision), figee_le=_iso(r.figee_le), verifie_par=r.verifie_par,
                      verifie_le=_iso(r.verifie_le), valide_par=r.valide_par, valide_le=_iso(r.valide_le))
            _texte(e, "description", r.description)
            _json(e, "visas", r.visas)
            for rp in sorted(r.pages, key=lambda x: x.nom):  # révisions de page
                ep = _sous(e, "revision-page", page=ids.de_uuid(rp.page_id) if rp.page_id else None, nom=rp.nom,
                           indice=rp.indice, base_indice=rp.base_indice, verifie_par=rp.verifie_par,
                           verifie_le=_iso(rp.verifie_le), valide_par=rp.valide_par, valide_le=_iso(rp.valide_le))
                _json(ep, "champs", list(rp.champs or []))
                _texte(ep, "description", rp.description)
                _texte(ep, "motif", rp.motif)
            _json(e, "instantane", r.instantane)
            _json(e, "diff", r.diff)

    nettoyer_arbre(racine)
    ET.indent(racine, "  ")
    return b'<?xml version="1.0" encoding="UTF-8"?>\n' + octets_arbre(racine) + b"\n"


def octets_arbre(racine: ET.Element) -> bytes:
    """`ET.tostring` en UTF-8, retour chariot compris : `ElementTree` l'échappe dans un attribut, pas dans un texte
    d'élément, où l'analyseur le lirait comme une fin de ligne (`\\r` et `\\r\\n` → `\\n`). Tout `\\r` resté brut
    est donc d'un texte (l'indentation n'en écrit pas) : écrit `&#13;`, il est relu tel quel."""
    return ET.tostring(racine, encoding="utf-8").replace(b"\r", b"&#13;")


def nom_fichier_xml(projet: Projet) -> str:
    base = re.sub(r'[<>:"/\\|?*\x00-\x1f=+&#]+', "_", projet.code).strip(" ._") or "projet"
    return f"{base}.xml"


# --- lecture -----------------------------------------------------------------------------------------


def lire_xml(contenu: bytes | str) -> ET.Element:
    """Racine d'un fichier d'échange de projet, après les contrôles de sécurité (ni DOCTYPE ni entité),
    de taille et de version de format."""
    from tableau.db.depot import ErreurDepot
    from tableau.exports.aml import analyser_xml, octets_xml

    donnees = octets_xml(contenu)  # un texte : sa déclaration d'encodage devient UTF-8
    if len(donnees) > TAILLE_MAX:
        raise ErreurDepot(f"fichier XML trop gros ({len(donnees)} octets, {TAILLE_MAX} au plus)")
    racine = analyser_xml(donnees, "XML")  # ni DOCTYPE ni entité ; mal formé ou préfixe non déclaré : refus
    if racine.tag != RACINE:
        raise ErreurDepot(f"fichier d'échange de projet attendu (racine {RACINE}, trouvé {racine.tag})")
    try:
        version = int(racine.get("format") or "0")
    except ValueError:
        version = 0
    if not 1 <= version <= FORMAT:
        raise ErreurDepot(f"format d'échange {racine.get('format')!r} non pris en charge (1 à {FORMAT})")
    return racine
