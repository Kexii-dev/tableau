"""Rapports en pages, comme dans EPLAN : un rapport du projet applique un formulaire du standard à une source
(nomenclature, schéma, projet) et génère des pages de type `rapport` dans le projet.

- Le **formulaire** (standard) dit comment écrire : colonnes, en-tête, tri, saut de page par groupe.
- Le **rapport** (projet) dit quoi et où : filtre de structure des données, structure et premier numéro des pages.
- Les pages générées gardent leur contenu calculé (`Page.contenu`) jusqu'à la prochaine génération
  (« actualiser » dans EPLAN) : un rapport n'est pas recalculé à chaque affichage.
- Une page de rapport n'est jamais éditée : on modifie le projet, puis on actualise.
- Un rapport **figé** (« Auswertung einfrieren » d'EPLAN) garde ses pages telles quelles : « actualiser » le passe,
  le régénérer est refusé tant qu'il n'est pas dégelé (`figer_rapport`). EPLAN supprime le bloc et garde ses pages ;
  tableau garde le rapport, marqué figé, pour qu'on puisse le dégeler et le régénérer sans supprimer de pages à la main.
- Un **rapport intégré** (« eingebettete Auswertung » d'EPLAN, sortie « placement manuel », E-14-032) ne génère pas
  de pages : c'est un objet graphique de type `rapport` posé dans une page de schéma (`ObjetGraphique` : `contenu` le
  formulaire, `filtre`, cadre `largeur` × `hauteur`), qui montre le tableau du formulaire sur tout le filtre (rapport
  d'ensemble, comme EPLAN : pas de saut par groupe). Son contenu (`donnees`, toutes les lignes) est calculé à la pose
  puis par « actualiser » (`actualiser_integre`, `actualiser`), comme celui d'une page de rapport. Il ne se fige pas
  (EPLAN non plus) et se supprime de sa page comme tout objet.
  **Débordement** : la référence EPLAN ne dit pas ce qui arrive quand les données ne tiennent pas dans le formulaire
  posé (un rapport intégré d'EPLAN n'a pas de page de suite). Choix de tableau : le rendu n'écrit que les lignes qui
  tiennent dans le cadre, la dernière ligne dit combien manquent (« … 12 lignes non affichées »), et le contrôle
  `rapport.integre_tronque` le signale ; agrandir le cadre suffit (les lignes sont déjà calculées).
"""

from __future__ import annotations

import math
import re
from collections.abc import Mapping
from datetime import date, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from tableau.constats import dans_les_langues, msg
from tableau.db.base import maintenant
from tableau.db.depot import ErreurDepot
from tableau.db.depot_projets import moteur_projet
from tableau.db.depot_schemas import cadre_gabarit, creer_page, nom_page, pages
from tableau.db.projets import Projet
from tableau.db.schemas import ModeleRapport, ObjetGraphique, Page, Rapport
from tableau.db.traduction import langues_du_projet
from tableau.expressions import ErreurExpression, evaluer_valeur
from tableau.standard.schema import Formulaire

# Mise en page des pages de rapport (mm), partagée avec le rendu (`tableau.schemas.rendu`).
MARGE_INTERIEURE = 5.0
HAUTEUR_TITRE = 9.0


def formulaire(projet: Projet, code: str, usage: str = "rapport") -> Formulaire:
    """Formulaire du standard, pour un rapport (`usage="rapport"`) ou une page de garde (`"garde"`)."""
    formulaires = [x for x in moteur_projet(projet).standard.formulaires if x.usage == usage]
    f = next((x for x in formulaires if x.code == code), None)
    if f is None:
        quoi = "formulaire" if usage == "rapport" else "formulaire de page de garde"
        raise ErreurDepot(msg("refus.rapports.formulaire", quoi=quoi, code=code, valeur=[x.code for x in formulaires]))
    return f


def rapports(session: Session, projet: Projet) -> list[Rapport]:
    return list(session.scalars(select(Rapport).where(Rapport.projet_id == projet.id).order_by(Rapport.ordre)))


DECOUPAGES = {"installation": ("=",), "lieu": ("+",), "installation_lieu": ("=", "+")}
"""Découpage d'un rapport en blocs de pages → aspects de structure dont chaque repère principal fait un bloc."""


def lire_decoupage(valeur: Any) -> str | None:
    """Découpage saisi : vide ou `aucun` → aucun ; sinon l'un de `DECOUPAGES`."""
    v = str(valeur or "").strip().lower()
    if v in ("", "aucun"):
        return None
    if v not in DECOUPAGES:
        raise ErreurDepot(msg("refus.rapports.decoupage", valeur=str(valeur), liste=", ".join(["aucun", *DECOUPAGES])))
    return v


def regler_decoupage(session: Session, rapport: Rapport, decoupage: Any) -> Rapport:
    """Change le découpage d'un rapport (ses pages suivent à la prochaine génération)."""
    rapport.decoupage = lire_decoupage(decoupage)
    session.flush()
    return rapport


def _porteurs(session: Session, projet: Projet) -> list[dict[str, str]]:
    """Codes de structure (aspect → code) de ce qui porte des données dans le projet : appareils, pages de schéma,
    fournitures."""
    from tableau.db.depot_fournitures import fournitures_du_projet
    from tableau.db.depot_projets import lire_structure
    from tableau.db.projets import structure_de

    objets = [*projet.appareils, *(p for p in pages(session, projet) if p.type != "rapport")]
    codes = [{a: r.code for a, r in structure_de(o).items()} for o in objets]
    return codes + [lire_structure(f.structure) for f in fournitures_du_projet(session, projet)]


def blocs(session: Session, rapport: Rapport) -> list[tuple[str | None, str | None]]:
    """Blocs de pages du rapport : (structure des pages, filtre des données) de chacun. Sans découpage, un seul bloc :
    la structure et le filtre du rapport. Découpé, un bloc par **repère principal** (`+S01` réunit `+S01` et
    `+S01.R1`) de l'aspect, parmi ceux que portent les appareils, les pages de schéma et les fournitures gardés par le
    filtre du rapport, dans l'ordre des repères du projet ; `installation_lieu` : un bloc par couple présent. Un
    aspect déjà fixé par le filtre ne se découpe pas davantage (filtre `+S01.R1`, découpage par lieu : ce seul bloc).
    Ce qui n'a pas de repère pour l'aspect n'est dans aucun bloc (contrôle `rapport.decoupage_sans_repere`)."""
    from tableau.db.depot_fournitures import texte_de_structure
    from tableau.db.depot_projets import lire_structure
    from tableau.db.projets import codes_dans_structure

    if not rapport.decoupage:
        return [(rapport.structure, rapport.filtre)]
    aspects = DECOUPAGES[rapport.decoupage]
    filtre = lire_structure(rapport.filtre)
    structure = lire_structure(rapport.structure)
    rang = {(r.aspect, r.code): r.ordre for r in rapport.projet.structures}
    cles: set[tuple[str, ...]] = set()
    for codes in _porteurs(session, rapport.projet):
        if codes_dans_structure(codes, filtre) and all(a in codes for a in aspects):
            cles.add(tuple(filtre[a] if a in filtre else codes[a].split(".")[0] for a in aspects))
    tri = sorted(cles, key=lambda cle: [(rang.get((a, c), 10 ** 6), c) for a, c in zip(aspects, cle, strict=True)])
    return [(texte_de_structure({**structure, **(bloc := dict(zip(aspects, cle, strict=True)))}),
             texte_de_structure({**filtre, **bloc})) for cle in tri]


def controler_decoupage(session: Session, projet: Projet) -> list:
    """`rapport.decoupage_sans_repere` : rapport découpé par repère de structure alors que des appareils gardés par
    son filtre n'ont pas ce repère : ils ne figurent dans aucun bloc."""
    from tableau.constats import avertissement
    from tableau.db.depot_projets import lire_structure
    from tableau.db.projets import dans_structure, structure_de

    c = []
    for r in rapports(session, projet):
        if not r.decoupage:
            continue
        filtre = lire_structure(r.filtre)
        sans = sorted(ap.repere for ap in projet.appareils
                      if dans_structure(ap, filtre) and any(a not in structure_de(ap) for a in DECOUPAGES[r.decoupage]))
        if sans:
            c.append(avertissement("rapport.decoupage_sans_repere",
                                   msg("rapport.decoupage_sans_repere", formulaire=r.formulaire, n=len(sans),
                                       exemples=", ".join(sans[:5]) + (" …" if len(sans) > 5 else "")), r.formulaire))
    return c


def ajouter_rapport(session: Session, projet: Projet, code_formulaire: str, numero: str, structure: str | None = None,
                    filtre: str | None = None, decoupage: Any = None) -> Rapport:
    """Ajoute un rapport au projet (sans générer ses pages)."""
    from tableau.db.depot_projets import lire_structure

    formulaire(projet, code_formulaire)
    numero = str(numero).strip()
    if not numero:
        raise ErreurDepot(msg("refus.rapports.ajouter_rapport"))
    lire_structure(structure)
    lire_structure(filtre)
    existants = rapports(session, projet)
    r = Rapport(projet=projet, formulaire=code_formulaire, numero=numero, structure=structure or None, filtre=filtre or None,
                decoupage=lire_decoupage(decoupage),
                ordre=max((x.ordre for x in existants), default=0) + 1)
    session.add(r)
    session.flush()
    return r


def supprimer_rapport(session: Session, rapport: Rapport) -> None:
    """Supprime le rapport et ses pages."""
    for p in list(rapport.pages):
        session.delete(p)
    session.delete(rapport)
    session.flush()


def numero_suivant(numero: str, k: int) -> str:
    """k-ième numéro après `numero` : `1` → `2`, `10` → `11`, `R09` → `R10`."""
    if k == 0:
        return numero
    m = re.match(r"^(.*?)(\d+)$", numero)
    if not m:
        return f"{numero}.{k}"
    prefixe, chiffres = m.groups()
    return f"{prefixe}{int(chiffres) + k:0{len(chiffres)}d}"


def capacite(f: Formulaire, hauteur_zone: float) -> int:
    """Nombre de lignes de données par page (zone = du haut du cadre au cartouche)."""
    entete = len(f.entete) * f.hauteur_ligne + (2 if f.entete else 0)
    utile = hauteur_zone - 2 * MARGE_INTERIEURE - HAUTEUR_TITRE - entete - f.hauteur_ligne
    return max(1, math.floor(utile / f.hauteur_ligne + 1e-9))


def texte_cellule(v: Any, decimal: str = ".") -> str:
    """Texte d'une cellule de rapport ; un nombre au séparateur décimal `decimal` de la langue du projet (« 1,5 » en
    français et en allemand, « 1.5 » en anglais), comme EPLAN écrit une propriété numérique."""
    from tableau.exports.moteur import _simple

    v = _simple(v, decimal)
    if v is None:
        return ""
    if isinstance(v, float):
        return f"{v:g}".replace(".", decimal)
    if isinstance(v, datetime):
        return v.strftime("%d.%m.%Y %H:%M")
    if isinstance(v, date):
        return v.strftime("%d.%m.%Y")
    return str(v)


def _cellule(ctx: Mapping[str, Any]):
    """`texte_cellule` au séparateur décimal de la langue du projet du contexte."""
    from tableau.exports.moteur import decimal_de

    decimal = decimal_de(ctx)
    return lambda v: texte_cellule(v, decimal)


def _valeur(expr: str | None, texte: str | None, ctx: Mapping[str, Any], ou: str) -> Any:
    from tableau.exports.moteur import decimal_de

    if texte is not None:
        return texte
    if expr is None:
        return None
    try:
        return evaluer_valeur(expr, ctx, decimal=decimal_de(ctx))
    except ErreurExpression as exc:
        raise ErreurDepot(msg("refus.rapports.valeur", ou=ou, exc=exc)) from exc


def _cle_naturelle(v: Any) -> tuple:
    if v is None:
        return (2,)
    if isinstance(v, bool):
        return (0, int(v))
    if isinstance(v, (int, float)):
        return (0, v)
    return (1, tuple((0, int(p), "") if p.isdigit() else (1, 0, p.lower()) for p in re.findall(r"\d+|\D+", str(v))))


def reperes_element(e: Any) -> list[str]:
    """Repères d'appareil d'un élément de la collection d'un rapport (`repere`, `reperes` : ligne de nomenclature,
    appareil, bornier…) : ce qui relie une ligne de la page de rapport à ses appareils (aller à la ligne)."""
    if not isinstance(e, Mapping):
        return []
    out = [e["repere"]] if isinstance(e.get("repere"), str) and e["repere"] else []
    autres = e.get("reperes") or []
    if isinstance(autres, str):  # ligne de nomenclature : repères listés en texte (`-X1:1, -X1:2`)
        autres = [r.strip() for r in autres.split(",")]
    out += [r for r in autres if isinstance(r, str) and r and r not in out]
    return out


def lignes_de_l_appareil(session: Session, projet: Projet, repere: str) -> list[dict[str, Any]]:
    """Lignes des pages de rapport qui portent l'appareil `repere` (repère complet), nomenclatures d'abord, comme on
    cherche la ligne d'un appareil dans la nomenclature : `page` (id), `nom`, `titre`, `formulaire`, `ligne` (rang dans
    la page, depuis 0). Une ligne porte l'appareil, ou l'un de ses points désignés (`-X1:1` : une borne du bornier
    `-X1`). Une page générée avant le lien des lignes à leurs appareils est lue à ses cellules."""
    borne = moteur_projet(projet).reperage.regle.prefixes.borne

    def porte(siens: list[str]) -> bool:  # l'appareil, ou l'une de ses bornes, broches… (`-X1:1`)
        return any(r == repere or r.startswith(repere + borne) for r in siens if isinstance(r, str))

    trouves = []
    for pg in pages(session, projet):
        c = pg.contenu or {}
        if pg.type != "rapport" or not c.get("lignes"):
            continue
        liens = c.get("reperes")
        for i, valeurs in enumerate(c["lignes"]):
            siens = liens[i] if isinstance(liens, list) and i < len(liens) else valeurs
            if porte(siens):
                f = c.get("formulaire")
                try:
                    nomenclature = formulaire(projet, f).type == "nomenclature" if f else False
                except ErreurDepot:
                    nomenclature = False
                trouves.append((0 if nomenclature else 1, {"page": str(pg.id), "nom": nom_page(pg), "titre": c.get("titre"),
                                                          "formulaire": f, "ligne": i}))
    return [x for _, x in sorted(trouves, key=lambda x: x[0])]


def _groupes(session: Session, projet: Projet, f: Formulaire, filtre: str | None):
    """Données d'un formulaire sur un filtre de structure : contexte, écriture d'une cellule, groupes dans l'ordre
    (`(groupe, lignes, repères)`) et premier élément de chaque groupe."""
    from tableau.exports.contexte import contexte

    ctx = contexte(session, projet, f.type, filtre, f.options)
    cellule = _cellule(ctx)
    collection = ctx.get(f.source)
    if collection is None:
        raise ErreurDepot(msg("refus.rapports.calculer", code=f.code, source=f.source, type=f.type))
    langue = projet.langue_sortie
    defaut = projet.version_standard.contenu["organisation"]["langue_defaut"]
    elements = []
    premiers: dict[str | None, Any] = {}
    """Groupe → premier élément de la collection qui y tombe (le dessin du groupe en part)."""
    for i, e in enumerate(collection, 1):
        c = {**ctx, "ligne": e}
        if f.filtre and not _valeur(f.filtre, None, c, f"{f.code}, filtre, élément {i}"):
            continue
        cles = tuple(_cle_naturelle(_valeur(t, None, c, f"{f.code}, tri")) for t in f.tri)
        groupe = cellule(_valeur(_expression(f.groupe, langue, defaut), None, c, f"{f.code}, groupe")) if f.groupe else None
        lignes = [cellule(_valeur(_expression(col.valeur, langue, defaut), col.texte, c, f"{f.code}, colonne {col.entete!r}"))
                  for col in f.colonnes]
        elements.append((cles, groupe, lignes, reperes_element(e)))
        premiers.setdefault(groupe, e)
    if f.tri:
        elements.sort(key=lambda x: x[0])

    # Groupes, dans l'ordre d'apparition (le tri les a rendus contigus).
    groupes: list[tuple[str | None, list[list[str]], list[list[str]]]] = []
    for _cles, groupe, lignes, reperes in elements:
        if not groupes or groupes[-1][0] != groupe:
            groupes.append((groupe, [], []))
        groupes[-1][1].append(lignes)
        groupes[-1][2].append(reperes)
    return ctx, cellule, groupes, premiers


def _colonnes(f: Formulaire, langue: str, defaut: str) -> list[dict[str, Any]]:
    return [{"entete": _dans_la_langue(col.entete, langue, defaut), "largeur": col.largeur, "alignement": col.alignement, "lien": col.lien}
            for col in f.colonnes]


def _entete(f: Formulaire, cg: Mapping[str, Any], langue: str, defaut: str, cellule) -> list[list[str]]:
    return [[_dans_la_langue(ch.libelle, langue, defaut),
             cellule(_valeur(_expression(ch.valeur, langue, defaut), ch.texte, cg, f"{f.code}, en-tête {ch.libelle!r}"))]
            for ch in f.entete]


def calculer_blocs(session: Session, rapport: Rapport) -> list[tuple[str | None, dict[str, Any]]]:
    """Pages du rapport, sans rien écrire : (structure de la page, contenu) de chacune, bloc après bloc (`blocs`).
    Un bloc sans donnée ne fait pas de page. Le contenu d'une page d'un rapport découpé nomme son bloc (`bloc`)."""
    resultat = []
    for structure, filtre in blocs(session, rapport):
        for contenu in _calculer(session, rapport, filtre):
            if rapport.decoupage:
                contenu["bloc"] = filtre
            resultat.append((structure, contenu))
    return resultat


def calculer(session: Session, rapport: Rapport) -> list[dict[str, Any]]:
    """Contenus des pages du rapport, sans rien écrire : une entrée par page, dans l'ordre des pages."""
    return [contenu for _structure, contenu in calculer_blocs(session, rapport)]


def _calculer(session: Session, rapport: Rapport, filtre: Any = None) -> list[dict[str, Any]]:
    """Contenus des pages d'un bloc du rapport : une entrée par page. `filtre` : filtre de structure du bloc, à la
    place de celui du rapport (`blocs`)."""
    projet = rapport.projet
    f = formulaire(projet, rapport.formulaire)
    langue = projet.langue_sortie
    defaut = projet.version_standard.contenu["organisation"]["langue_defaut"]
    ctx, cellule, groupes, premiers = _groupes(session, projet, f, rapport.filtre if filtre is None else filtre)

    c = cadre_gabarit(projet, f.cartouche)
    par_page = capacite(f, c.y_cartouche - c.y0)
    colonnes = _colonnes(f, langue, defaut)
    contenus = []
    for groupe, lignes, reperes in groupes:
        cg = {**ctx, "groupe": groupe}
        titre = _titre(f, cg, groupe, langue, defaut, cellule)
        noms = {langue: titre}
        for autre in langues_du_projet(projet):
            if autre not in noms:  # nom de la page dans l'arbre de l'éditeur, le cartouche et les signets de cette langue
                g = groupe
                if f.groupe and isinstance(f.groupe, Mapping) and groupe in premiers:
                    g = cellule(_valeur(_expression(f.groupe, autre, defaut), None, {**ctx, "ligne": premiers[groupe]},
                                        f"{f.code}, groupe"))
                noms[autre] = _titre(f, {**ctx, "groupe": g}, g, autre, defaut, cellule)
        entete = _entete(f, cg, langue, defaut, cellule)
        morceaux = [(lignes[k:k + par_page], reperes[k:k + par_page]) for k in range(0, len(lignes), par_page)]
        if f.dessin and (svg := _dessin(session, f.dessin, premiers.get(groupe), langue)):
            contenus.append({"formulaire": f.code, "titre": titre, "noms": noms, "groupe": groupe, "entete": entete,
                             "colonnes": colonnes, "lignes": [], "suite": [1, 1], "hauteur_ligne": f.hauteur_ligne,
                             "taille_texte": f.taille_texte, "dessin": svg})
        for k, (morceau, siens) in enumerate(morceaux, 1):
            contenus.append({"formulaire": f.code, "titre": titre, "noms": noms, "groupe": groupe, "entete": entete,
                             "colonnes": colonnes, "lignes": morceau, "suite": [k, len(morceaux)], "hauteur_ligne": f.hauteur_ligne,
                             "taille_texte": f.taille_texte, "reperes": siens})
    return contenus


def _dessin(session: Session, dessin: str, ligne: Any, langue: str | None) -> str | None:
    """Dessin d'un groupe de rapport (SVG) : `plan_percage`, le plan de perçage coté de la pièce de la ligne."""
    import uuid

    from tableau.db.depot_usinage import calculer as calculer_usinages
    from tableau.exports.usinage import plan_svg

    if dessin != "plan_percage" or not isinstance(ligne, Mapping) or not ligne.get("page_lieu"):
        return None
    page = session.get(Page, uuid.UUID(ligne["page_lieu"]))
    if page is None:
        return None
    u = calculer_usinages(session, page)
    if not any(pc.code == ligne.get("piece") for pc in u.pieces):
        return None
    return plan_svg(u, ligne["piece"], langue)


# --- page de garde (Deckblatt) -------------------------------------------------------------------


def calculer_garde(session: Session, page: Page) -> dict[str, Any] | None:
    """Contenu d'une page de garde : titre et champs du formulaire, évalués sur le projet.

    Comme la page de garde d'EPLAN, elle ne porte pas de données figées : son formulaire est relu à chaque
    rendu, de sorte qu'un titre de projet ou un visa changé s'y voit tout de suite."""
    from tableau.exports.contexte import contexte

    if page.type != "garde" or not page.formulaire:
        return None
    projet = page.projet
    f = formulaire(projet, page.formulaire, "garde")
    ctx = contexte(session, projet, f.type, None, f.options)
    cellule = _cellule(ctx)
    langue = projet.langue_sortie
    defaut = projet.version_standard.contenu["organisation"]["langue_defaut"]
    libelle = f.libelle.get(langue) or f.libelle.get(defaut) or f.code
    titre = cellule(_valeur(_expression(f.titre, langue, defaut), None, ctx, f"{f.code}, titre")) if f.titre else libelle
    champs = [[_dans_la_langue(ch.libelle, langue, defaut),
               cellule(_valeur(_expression(ch.valeur, langue, defaut), ch.texte, ctx, f"{f.code}, champ {ch.libelle!r}"))]
              for ch in f.entete]
    return {"formulaire": f.code, "titre": titre, "champs": champs, "logo": f.logo,
            "hauteur_ligne": f.hauteur_ligne, "taille_texte": f.taille_texte}


def _dans_la_langue(texte: str | dict[str, str], langue: str, defaut: str) -> str:
    """Texte d'un formulaire (en-tête de colonne, libellé d'un champ) : tel quel, ou dans la langue de sortie s'il est
    donné par langue (à défaut la langue par défaut du standard, puis la première)."""
    return texte if isinstance(texte, str) else dans_les_langues(texte, langue, defaut)


def _expression(expr: str | dict[str, str] | None, langue: str, defaut: str) -> str | None:
    """Expression d'un formulaire (titre, groupe, valeur d'un champ ou d'une colonne) : une seule, ou une par langue
    (`{fr: 'joindre(" ", "emplacement", …)', de: '… "Steckplatz" …'}`), prise dans la langue de sortie comme les
    autres textes multilingues (à défaut la langue par défaut du standard, puis la première)."""
    return expr if expr is None or isinstance(expr, str) else (dans_les_langues(expr, langue, defaut) or None)


def _titre(f: Formulaire, cg: Mapping[str, Any], groupe: Any, langue: str, defaut: str, cellule) -> str:
    """Nom d'une page de rapport dans une langue : le titre calculé par le formulaire, à défaut son libellé suivi du
    groupe."""
    if f.titre:
        return cellule(_valeur(_expression(f.titre, langue, defaut), None, cg, f"{f.code}, titre"))
    libelle = dans_les_langues(f.libelle, langue, defaut, defaut=f.code)
    return f"{libelle} {groupe}" if groupe else libelle


def generer(session: Session, rapport: Rapport) -> list[Page]:
    """(Re)génère les pages du rapport. Les numéros suivent le premier (`numero`) ; un numéro déjà pris par une
    autre page est refusé. Un sommaire (source `projet`) se liste lui-même : on régénère jusqu'à stabilité."""
    if rapport.fige:
        raise ErreurDepot(msg("refus.rapports.fige", formulaire=rapport.formulaire))
    f = formulaire(rapport.projet, rapport.formulaire)
    resultat: list[Page] = []
    for _ in range(3):
        avant = [(nom_page(p), (p.contenu or {}).get("lignes")) for p in sorted(rapport.pages, key=lambda p: p.ordre)]
        contenus = calculer_blocs(session, rapport)
        resultat = _ecrire_pages(session, rapport, f, contenus)
        apres = [(nom_page(p), p.contenu["lignes"]) for p in resultat]
        if f.type != "projet" or apres == avant:
            break
    rapport.genere_le = maintenant()
    session.flush()
    return resultat


def _noms_page(projet: Projet, f: Formulaire, contenu: dict[str, Any]) -> dict[str, str]:
    """Nom d'une page de rapport dans chaque langue du projet (`noms` calculés par `calculer` : titre du formulaire,
    ou libellé et groupe, une expression par langue admise), pour que l'arbre de l'éditeur, le cartouche, les signets
    et le sommaire d'un PDF sorti dans une autre langue (« PDF-Ausgabesprache ») nomment la page dans cette langue."""
    noms = {projet.langue: contenu["titre"]}
    for langue, nom in (contenu.pop("noms", None) or {}).items():
        noms.setdefault(langue, nom)
    return noms


def _ecrire_pages(session: Session, rapport: Rapport, f: Formulaire,
                  contenus: list[tuple[str | None, dict[str, Any]]]) -> list[Page]:
    """Remplace les pages du rapport. Chaque structure (chaque bloc d'un rapport découpé) numérote ses pages depuis
    `rapport.numero` ; l'ordre des pages du rapport reste continu d'un bloc à l'autre."""
    projet = rapport.projet
    rangs: dict[str | None, int] = {}
    for p in list(rapport.pages):
        session.delete(p)
    session.flush()
    session.expire(rapport, ["pages"])
    nouvelles = []
    for k, (structure, contenu) in enumerate(contenus):
        rang = rangs.get(structure, 0)
        rangs[structure] = rang + 1
        p = creer_page(session, projet, numero_suivant(rapport.numero, rang), nom=_noms_page(projet, f, contenu),
                       structure=structure,
                       type_="rapport", cartouche=f.cartouche)
        p.rapport = rapport
        p.contenu = contenu
        p.ordre = k
        nouvelles.append(p)
    session.flush()
    return nouvelles


# --- rapports intégrés (posés dans une page de schéma) ---------------------------------------------


TAILLE_RAPPORT_INTEGRE = (180.0, 60.0)
"""Cadre par défaut d'un rapport intégré posé sans taille (mm)."""


def lire_rapport_integre(projet: Projet, code: Any, filtre: Any) -> tuple[str, str | None]:
    """Formulaire (code d'un formulaire de rapport du standard) et filtre de structure d'un rapport intégré, vérifiés."""
    from tableau.db.depot_projets import lire_structure

    code = str(code or "").strip()
    formulaire(projet, code)
    filtre = str(filtre or "").strip() or None
    if filtre is not None and len(filtre) > 200:
        raise ErreurDepot(msg("refus.projets.lire_structure", texte=filtre))
    lire_structure(filtre)
    return code, filtre


def rapports_integres(session: Session, projet: Projet) -> list[ObjetGraphique]:
    """Rapports intégrés du projet, dans l'ordre des pages puis de haut en bas et de gauche à droite."""
    rangs = {p.id: i for i, p in enumerate(pages(session, projet))}
    liste = session.scalars(select(ObjetGraphique).join(Page, ObjetGraphique.page_id == Page.id)
                            .where(Page.projet_id == projet.id, ObjetGraphique.type == "rapport"))
    return sorted(liste, key=lambda o: (rangs.get(o.page_id, 0), o.y, o.x, str(o.id)))


def calculer_integre(session: Session, projet: Projet, code: str, filtre: str | None) -> dict[str, Any]:
    """Contenu d'un rapport intégré, sans rien écrire : titre, en-tête, colonnes et **toutes** les lignes du
    formulaire sur le filtre, d'un seul tenant (rapport d'ensemble : les groupes du formulaire se suivent, sans saut).
    Le titre et l'en-tête sont ceux du groupe quand les données n'en font qu'un (le plan du bornier `-X1` sous un
    filtre qui ne garde que lui), sinon le libellé du formulaire, sans en-tête, et chaque groupe s'annonce par une
    ligne de titre dans le tableau (`sections` : `[rang de sa première ligne, titre]`). Un dessin de groupe (plan de
    perçage) n'est pas repris : seul le tableau se pose."""
    f = formulaire(projet, code)
    langue = projet.langue_sortie
    defaut = projet.version_standard.contenu["organisation"]["langue_defaut"]
    ctx, cellule, groupes, _premiers = _groupes(session, projet, f, filtre)
    libelle = dans_les_langues(f.libelle, langue, defaut, defaut=f.code)
    sections: list[list[Any]] = []
    if len(groupes) == 1 or not f.groupe:
        groupe = groupes[0][0] if groupes else None
        cg = {**ctx, "groupe": groupe}
        try:
            titre, entete = _titre(f, cg, groupe, langue, defaut, cellule), _entete(f, cg, langue, defaut, cellule)
        except ErreurDepot:
            if groupes:
                raise
            titre, entete = libelle, []  # aucun élément : un titre ou un en-tête qui lit le groupe ne se calcule pas
    else:
        titre, entete = libelle, []
        rang = 0
        for groupe, lignes, _r in groupes:
            sections.append([rang, _titre(f, {**ctx, "groupe": groupe}, groupe, langue, defaut, cellule)])
            rang += len(lignes)
    return {"formulaire": f.code, "titre": titre, "entete": entete, "colonnes": _colonnes(f, langue, defaut),
            "sections": sections,
            "lignes": [l for _g, lignes, _r in groupes for l in lignes],
            "reperes": [r for _g, _l, reperes in groupes for r in reperes],
            "hauteur_ligne": f.hauteur_ligne, "taille_texte": f.taille_texte}


def hauteur_titre_integre(donnees: Mapping[str, Any]) -> float:
    """Hauteur du titre d'un rapport intégré (mm) : une ligne et un peu d'air, plus serré que sur une page de rapport."""
    return donnees["hauteur_ligne"] + 2


def lignes_visibles(donnees: Mapping[str, Any] | None, hauteur: float | None) -> tuple[int, int]:
    """(lignes écrites, lignes en tout) d'un rapport intégré dans un cadre de `hauteur` mm : sous le titre, l'en-tête
    et la ligne des titres de colonnes, ce qui tient ; quand tout ne tient pas, la dernière place sert à dire combien
    de lignes manquent. Le titre d'un groupe (`sections`) prend une place ; il n'est pas écrit seul en bas du cadre."""
    if not donnees:
        return 0, 0
    total = len(donnees.get("lignes") or [])
    hl = donnees["hauteur_ligne"]
    entete = len(donnees.get("entete") or [])
    utile = (hauteur or TAILLE_RAPPORT_INTEGRE[1]) - hauteur_titre_integre(donnees) - entete * hl - (1 if entete else 0) - hl
    places = max(0, math.floor(utile / hl + 1e-9))
    debuts = {int(rang) for rang, _titre_groupe in donnees.get("sections") or []}
    if total + len(debuts) <= places:
        return total, total
    montrees, prises = 0, 0
    for i in range(total):
        besoin = 2 if i in debuts else 1
        if prises + besoin > places - 1:
            break
        prises += besoin
        montrees += 1
    return montrees, total


def actualiser_integre(session: Session, objet: ObjetGraphique) -> ObjetGraphique:
    """(Re)calcule le contenu d'un rapport intégré (« actualiser » d'EPLAN, pour lui seul)."""
    from tableau.db.depot_schemas import verifier_modifiable

    if objet.type != "rapport":
        raise ErreurDepot(msg("refus.rapports.integre.type", type=objet.type))
    verifier_modifiable(objet.page)
    donnees = calculer_integre(session, objet.page.projet, objet.contenu or "", objet.filtre)
    donnees["genere_le"] = maintenant().isoformat()
    objet.donnees = donnees
    session.flush()
    return objet


def regler_rapport_integre(session: Session, objet: ObjetGraphique, code: Any = None, filtre: Any = None,
                           garder_filtre: bool = True) -> ObjetGraphique:
    """Change le formulaire (`code`) et/ou le filtre d'un rapport intégré, puis le recalcule. `garder_filtre` faux :
    `filtre` remplace le filtre (vide : tout le projet)."""
    from tableau.db.depot_schemas import verifier_modifiable

    if objet.type != "rapport":
        raise ErreurDepot(msg("refus.rapports.integre.type", type=objet.type))
    verifier_modifiable(objet.page)
    objet.contenu, objet.filtre = lire_rapport_integre(objet.page.projet, objet.contenu if code is None else code,
                                                       objet.filtre if garder_filtre else filtre)
    return actualiser_integre(session, objet)


def controler_rapports_integres(session: Session, projet: Projet) -> list:
    """`rapport.integre_tronque` : rapport intégré dont le cadre ne montre pas toutes les lignes ;
    `rapport.integre_formulaire` : son formulaire n'est plus au standard."""
    from tableau.constats import avertissement, erreur

    c = []
    codes = {f.code for f in moteur_projet(projet).standard.formulaires if f.usage == "rapport"}
    for o in rapports_integres(session, projet):
        ou = f"{nom_page(o.page)}"
        if o.contenu not in codes:
            c.append(erreur("rapport.integre_formulaire", msg("rapport.integre_formulaire", formulaire=o.contenu or ""), ou))
            continue
        montrees, total = lignes_visibles(o.donnees, o.hauteur)
        if montrees < total:
            c.append(avertissement("rapport.integre_tronque",
                                   msg("rapport.integre_tronque", formulaire=o.contenu, montrees=montrees, total=total), ou))
    return c


# --- modèles de rapports (réglages nommés, rangés dans le projet) ----------------------------------


RACINE_MODELES = "modeles-rapports"
"""Racine du fichier de modèles de rapports (`exporter_modeles`), et élément du fichier d'échange de projet."""
CHAMPS_MODELE = ("formulaire", "filtre", "structure", "numero", "decoupage")


def modeles(session: Session, projet: Projet) -> list[ModeleRapport]:
    return list(session.scalars(select(ModeleRapport).where(ModeleRapport.projet_id == projet.id)
                                .order_by(ModeleRapport.ordre, ModeleRapport.nom)))


def modele_par_nom(session: Session, projet: Projet, nom: str) -> ModeleRapport:
    m = next((x for x in modeles(session, projet) if x.nom == str(nom).strip()), None)
    if m is None:
        raise ErreurDepot(msg("refus.rapports.modele.inconnu", nom=nom))
    return m


def _reglages(projet: Projet | None, formulaire_: Any, numero: Any, structure: Any, filtre: Any, decoupage: Any) -> dict[str, Any]:
    """Réglages d'un modèle, vérifiés comme ceux d'un rapport. `projet` vide : le formulaire n'est pas cherché au
    standard (import d'un fichier : `importer_modeles` le fait)."""
    from tableau.db.depot_projets import lire_structure

    code = str(formulaire_ or "").strip()
    if projet is not None:
        formulaire(projet, code)
    numero = str(numero or "").strip()
    if not code or len(code) > 60 or not numero or len(numero) > 20:
        raise ErreurDepot(msg("refus.rapports.ajouter_rapport"))
    structure, filtre = (str(v or "").strip() or None for v in (structure, filtre))
    lire_structure(structure)
    lire_structure(filtre)
    return {"formulaire": code, "numero": numero, "structure": structure, "filtre": filtre,
            "decoupage": lire_decoupage(decoupage)}


def _nom_modele(existants: list[ModeleRapport], nom: Any) -> str:
    """Nom saisi (unique dans le projet, 60 caractères au plus) ; vide : le premier numéro libre, `0001`, `0002`…
    comme EPLAN."""
    pris = {m.nom for m in existants}
    nom = " ".join(str(nom or "").split())
    if not nom:
        return next(n for k in range(1, len(pris) + 2) if (n := f"{k:04d}") not in pris)
    if len(nom) > 60:
        raise ErreurDepot(msg("refus.rapports.modele.nom_long"))
    if nom in pris:
        raise ErreurDepot(msg("refus.rapports.modele.existe", nom=nom))
    return nom


def creer_modele(session: Session, projet: Projet, nom: Any, code_formulaire: Any, numero: Any, structure: Any = None,
                 filtre: Any = None, decoupage: Any = None) -> ModeleRapport:
    """Ajoute un modèle de rapport au projet."""
    existants = modeles(session, projet)
    m = ModeleRapport(projet=projet, nom=_nom_modele(existants, nom),
                      ordre=max((x.ordre for x in existants), default=0) + 1,
                      **_reglages(projet, code_formulaire, numero, structure, filtre, decoupage))
    session.add(m)
    session.flush()
    return m


def modele_depuis_rapport(session: Session, rapport: Rapport, nom: Any = None) -> ModeleRapport:
    """Fait d'un rapport un modèle (EPLAN : « créer un modèle depuis un bloc de rapport ») : mêmes réglages ; le
    rapport devient celui du modèle."""
    m = creer_modele(session, rapport.projet, nom, rapport.formulaire, rapport.numero, rapport.structure, rapport.filtre,
                     rapport.decoupage)
    rapport.modele = m
    session.flush()
    return m


def modifier_modele(session: Session, modele: ModeleRapport, **champs: Any) -> ModeleRapport:
    """Change le nom ou des réglages du modèle (`nom`, `formulaire`, `numero`, `structure`, `filtre`, `decoupage`).
    Son rapport suit à la prochaine génération depuis les modèles."""
    inconnus = set(champs) - {"nom", *CHAMPS_MODELE}
    if inconnus:
        raise ErreurDepot(msg("refus.rapports.modele.champ", champ=", ".join(sorted(inconnus))))
    if "nom" in champs and " ".join(str(champs["nom"] or "").split()) != modele.nom:
        nom = " ".join(str(champs["nom"] or "").split())
        if not nom:
            raise ErreurDepot(msg("refus.rapports.modele.nom_vide"))
        modele.nom = _nom_modele([m for m in modeles(session, modele.projet) if m.id != modele.id], nom)
    valeurs = {c: champs.get(c, getattr(modele, c)) for c in CHAMPS_MODELE}
    for champ, valeur in _reglages(modele.projet, valeurs["formulaire"], valeurs["numero"], valeurs["structure"],
                                   valeurs["filtre"], valeurs["decoupage"]).items():
        setattr(modele, champ, valeur)
    session.flush()
    return modele


def rapport_du_modele(session: Session, modele: ModeleRapport) -> Rapport | None:
    return session.scalars(select(Rapport).where(Rapport.modele_id == modele.id).order_by(Rapport.ordre)).first()


def supprimer_modele(session: Session, modele: ModeleRapport) -> None:
    """Supprime le modèle. Son rapport et ses pages restent, sans lien."""
    for r in session.scalars(select(Rapport).where(Rapport.modele_id == modele.id)):
        r.modele = None
    session.flush()
    session.delete(modele)
    session.flush()


def generer_depuis_modeles(session: Session, projet: Projet, choisis: list[ModeleRapport] | None = None) -> list[dict[str, Any]]:
    """Crée ou actualise en un coup les rapports des modèles du projet (`choisis` : de ceux-là seulement), comme
    « Projektauswertungen generieren » d'EPLAN : le modèle sans rapport en reçoit un ; celui qui en a un le remet à
    ses réglages ; puis les pages sont générées, sommaires en dernier. Un rapport figé est laissé tel quel. Un numéro
    de page déjà pris refuse l'opération entière. Rend, par modèle : `modele`, `etat` (`cree`, `actualise`, `fige`),
    `rapport`, `pages`."""
    liste = modeles(session, projet) if choisis is None else list(choisis)
    travail = []
    for m in liste:
        formulaire(projet, m.formulaire)
        r = rapport_du_modele(session, m)
        if r is not None and r.fige:
            travail.append((m, r, "fige"))
            continue
        if r is None:
            r = ajouter_rapport(session, projet, m.formulaire, m.numero, m.structure, m.filtre, m.decoupage)
            r.modele = m
            etat = "cree"
        else:
            for champ in CHAMPS_MODELE:
                setattr(r, champ, getattr(m, champ))
            etat = "actualise"
        travail.append((m, r, etat))
    session.flush()
    a_generer = [(m, r) for m, r, etat in travail if etat != "fige"]
    for _m, r in sorted(a_generer, key=lambda x: formulaire(projet, x[1].formulaire).type == "projet"):
        generer(session, r)
    return [{"modele": m, "etat": etat, "rapport": r, "pages": len(r.pages)} for m, r, etat in travail]


def element_modeles(liste: list[ModeleRapport]):
    """Élément XML `<modeles-rapports>` des modèles (fichier de modèles, fichier d'échange de projet)."""
    import xml.etree.ElementTree as ET

    racine = ET.Element(RACINE_MODELES)
    for m in liste:
        e = ET.SubElement(racine, "modele", nom=m.nom, formulaire=m.formulaire, numero=m.numero)
        for champ in ("filtre", "structure", "decoupage"):
            if getattr(m, champ):
                e.set(champ, getattr(m, champ))
    return racine


def exporter_modeles(session: Session, projet: Projet, choisis: list[ModeleRapport] | None = None) -> bytes:
    """Fichier XML des modèles de rapports du projet (`choisis` : de ceux-là), pour les reprendre dans un autre projet
    (« Auswertungsvorlagen exportieren » d'EPLAN)."""
    import xml.etree.ElementTree as ET

    racine = element_modeles(modeles(session, projet) if choisis is None else list(choisis))
    racine.set("format", "1")
    ET.indent(racine, "  ")
    return b'<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(racine, encoding="utf-8") + b"\n"


def lire_modeles(element) -> list[dict[str, Any]]:
    """Modèles d'un élément `<modeles-rapports>` : nom et réglages vérifiés (le formulaire n'est pas cherché au
    standard). Un nom en double est refusé."""
    lus, noms = [], set()
    for x in element.findall("modele"):
        nom = " ".join((x.get("nom") or "").split())
        if not nom or len(nom) > 60 or nom in noms:
            raise ErreurDepot(msg("refus.rapports.modele.fichier_nom", nom=nom))
        noms.add(nom)
        lus.append({"nom": nom, **_reglages(None, x.get("formulaire"), x.get("numero"), x.get("structure"), x.get("filtre"),
                                             x.get("decoupage"))})
    return lus


def importer_modeles(session: Session, projet: Projet, contenu: bytes | str, remplacer: bool = False) -> list[dict[str, Any]]:
    """Reprend dans le projet les modèles d'un fichier (`exporter_modeles`). Un nom déjà pris est laissé (`existe`),
    ou remis aux réglages du fichier avec `remplacer` (`remplace`) ; un modèle dont le formulaire n'est pas au
    standard du projet n'est pas repris (`formulaire_absent`) ; les autres sont ajoutés (`ajoute`). Rend, par modèle
    du fichier : `nom`, `etat`."""
    from tableau.exports.aml import analyser_xml, octets_xml

    racine = analyser_xml(octets_xml(contenu), "XML")  # ni DOCTYPE ni entité ; mal formé : refus
    if racine.tag != RACINE_MODELES:
        raise ErreurDepot(msg("refus.rapports.modele.fichier", racine=racine.tag))
    codes = {f.code for f in moteur_projet(projet).standard.formulaires if f.usage == "rapport"}
    existants = {m.nom: m for m in modeles(session, projet)}
    resultat = []
    for lu in lire_modeles(racine):
        nom = lu.pop("nom")
        if lu["formulaire"] not in codes:
            etat = "formulaire_absent"
        elif nom in existants and not remplacer:
            etat = "existe"
        elif nom in existants:
            modifier_modele(session, existants[nom], **lu)
            etat = "remplace"
        else:
            existants[nom] = creer_modele(session, projet, nom, lu["formulaire"], lu["numero"], lu["structure"], lu["filtre"],
                                          lu["decoupage"])
            etat = "ajoute"
        resultat.append({"nom": nom, "etat": etat})
    return resultat


def figer_rapport(session: Session, rapport: Rapport, fige: bool = True) -> Rapport:
    """Fige (ou dégèle) le rapport : figé, ses pages gardent leur contenu et ne suivent plus le projet."""
    rapport.fige = bool(fige)
    session.flush()
    return rapport


def actualiser(session: Session, projet: Projet) -> dict[str, int]:
    """Régénère tous les rapports du projet, sommaires en dernier (ils listent les pages des autres) ; les rapports
    figés sont passés. Les **rapports intégrés** suivent, une fois les pages générées (`integre:<page>:<formulaire>` :
    nombre de lignes) ; celui d'une page verrouillée par un autre, ou dont le formulaire n'est plus au standard, est
    laissé tel quel (le contrôle `rapport.integre_formulaire` le dit) : il ne bloque pas les autres."""
    liste = [r for r in rapports(session, projet) if not r.fige]
    sommaires = [r for r in liste if formulaire(projet, r.formulaire).type == "projet"]
    nombre = {}
    for r in [*(x for x in liste if x not in sommaires), *sommaires]:
        nombre[f"{r.ordre}:{r.formulaire}"] = len(generer(session, r))
    for o in rapports_integres(session, projet):
        try:
            with session.begin_nested():
                actualiser_integre(session, o)
        except ErreurDepot:
            continue
        nombre[f"integre:{nom_page(o.page)}:{o.contenu}"] = len(o.donnees["lignes"])
    return nombre


__all__ = ["DECOUPAGES", "actualiser", "actualiser_integre", "ajouter_rapport", "blocs", "calculer", "calculer_blocs",
           "calculer_garde", "calculer_integre", "capacite", "controler_decoupage", "controler_rapports_integres",
           "creer_modele", "exporter_modeles", "generer_depuis_modeles", "importer_modeles", "lire_decoupage",
           "modele_depuis_rapport", "modele_par_nom", "modeles", "modifier_modele", "rapport_du_modele", "regler_decoupage",
           "supprimer_modele", "figer_rapport", "formulaire", "generer", "lignes_visibles", "numero_suivant",
           "pages", "rapports", "rapports_integres", "regler_rapport_integre", "supprimer_rapport"]
