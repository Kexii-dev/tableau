"""Ligne de commande `tableau`.

    tableau profil verifier DOSSIER
    tableau profil charger DOSSIER [--publier] --acteur NOM
    tableau db migrer
    tableau repere verifier DOSSIER -- REPERE…      (« -- » car les repères commencent par « - »)
    tableau repere convertir DOSSIER SYNTAXE REPERE…
    tableau biblio verifier DOSSIER
    tableau biblio charger DOSSIER --acteur NOM
    tableau biblio chercher PROFIL TEXTE
    tableau biblio importer DOSSIER FICHIER [--format bmecat|edz] [--categories F] [--simuler] [--remplacer]
    tableau biblio articles PROFIL [TEXTE] [--filtre atelier|fichier|surcharge|masque]   (gestion des articles)
    tableau biblio supprimer|masquer PROFIL CLE [--confirmer]   (atelier.yaml : retiré ; autre fichier : masqué)
    tableau biblio afficher|original PROFIL CLE      (rendre un article masqué ; retirer la surcharge d'un article)
    tableau biblio step FICHIER.stp [SORTIE.glb]          (modèle STEP de fabricant maillé en glTF par OpenCASCADE,
                                                           extra `step` : contrôle, boîte, sommets)
    tableau regles lister [--domaine D] [--portee P] [--en-ligne]   (catalogue des règles de contrôle)
    tableau regles schema DOSSIER [--schema S]            (schéma de vérification d'un profil sur disque)

Projets, structure, appareils, pages, macros, révisions, rapports, API : voir `tableau.cli_projets`.
Utilisateurs, rôles, droits et verrous : voir `tableau.cli_acces`.

`profil verifier` et `profil charger` traitent aussi la bibliothèque du profil.

La base est désignée par --db ou par la variable TABLEAU_DB_URL.
"""

from __future__ import annotations

import argparse
import os
import sys
from collections import Counter

from tableau.constats import (
    LANGUE,
    LANGUES,
    Constat,
    Gravite,
    Nombre,
    a_des_erreurs,
    dans_la_langue,
    deux_points,
    et,
    langue_de,
    msg,
    texte_erreur,
    tr,
    traduit,
)
from tableau.profil import ErreurProfil, lire_profil
from tableau.standard.moteur import MoteurStandard, verifier_profil


def langue_messages(valeur: str | None = None) -> str:
    """Langue des messages du contrôle : `--langue`, sinon `LANG` s'il désigne le français ou l'allemand,
    sinon le français (comme EPLAN, les messages suivent la langue de l'interface)."""
    if valeur:
        return valeur
    langue = langue_de(os.environ.get("LANG"))
    return langue if langue in ("fr", "de") else "fr"


def _afficher(constats: list[Constat]) -> None:
    for c in constats:
        print(f"  {c.ligne()}")
    n = Counter(c.gravite for c in constats)
    print(traduit(msg("cli.bilan", e=n[Gravite.ERREUR], a=n[Gravite.AVERTISSEMENT], i=n[Gravite.INFO])))


def _moteur_fichier(dossier: str) -> MoteurStandard:
    return MoteurStandard.depuis_profil(lire_profil(dossier).profil)


def _session(args):
    from tableau.db.base import (
        creer_moteur,
        fabrique_sessions,
        ouvrir_session,
        url_base,
    )

    from tableau.db.migrer import verifier_revision

    moteur = creer_moteur(args.db or url_base())
    verifier_revision(moteur)  # base d'une version antérieure : refus clair plutôt qu'une colonne absente plus loin
    return ouvrir_session(fabrique_sessions(moteur), args.acteur or "lecture")


def _verifier_biblio(dossier: str, lu=None):
    from tableau.bibliotheque.controle import verifier_bibliotheque
    from tableau.bibliotheque.lecture import lire_bibliotheque

    lu = lu or lire_profil(dossier)
    biblio = lire_bibliotheque(dossier)
    if biblio is None:
        return lu, None, []
    moteur = MoteurStandard.depuis_profil(lu.profil)
    return lu, biblio, [*biblio.avis, *verifier_bibliotheque(biblio.bibliotheque, moteur, lu.profil.organisation.langues)]


def _resume_biblio(biblio) -> str:
    b = biblio.bibliotheque
    return tr("cli.biblio.resume", articles=len(b.articles), definitions=len(b.definitions), symboles=len(b.symboles),
              macros=len(b.macros), empreinte=biblio.empreinte[:12])


def cmd_profil_verifier(args) -> int:
    lu = lire_profil(args.dossier)
    p = lu.profil
    print(tr("cli.profil.verifier.entete", code=p.code, nom=p.nom, version=p.version, empreinte=lu.empreinte[:12]))
    constats = verifier_profil(p)
    _, biblio, constats_biblio = _verifier_biblio(args.dossier, lu)
    if biblio is not None:
        print(_resume_biblio(biblio))
    if p.standard.exports:
        print(tr("cli.profil.verifier.exports", liste=", ".join(g.code for g in p.standard.exports)))
    tous = constats + constats_biblio
    _afficher(tous)
    return 1 if a_des_erreurs(tous) else 0


def _charger_biblio(session, lu, biblio) -> int:
    from tableau.db.depot import ErreurDepot, profil_par_code
    from tableau.db.depot_bibliotheque import charger_bibliotheque

    try:
        r = charger_bibliotheque(
            session, profil_par_code(session, lu.profil.code), biblio,
            MoteurStandard.depuis_profil(lu.profil), lu.profil.organisation.langues,
        )
    except ErreurDepot as exc:
        print(tr("cli.biblio.refusee", texte=texte_erreur(exc)), file=sys.stderr)
        _afficher(exc.constats)
        return 1
    print(traduit(r.resume()))
    _afficher(r.constats)
    return 0


def cmd_profil_charger(args) -> int:
    from tableau.bibliotheque.lecture import lire_bibliotheque
    from tableau.db.depot import ErreurDepot, charger_profil

    lu = lire_profil(args.dossier)
    biblio = lire_bibliotheque(args.dossier)
    with _session(args) as session:
        try:
            r = charger_profil(session, lu, publier=args.publier)
        except ErreurDepot as exc:
            print(traduit(msg("cli.refuse", texte=texte_erreur(exc))), file=sys.stderr)
            _afficher(exc.constats)
            return 1
        print(tr("cli.profil.charger.resultat", code=lu.profil.code, version=r.version.numero, action=r.action,
                 statut=r.version.statut.value))
        _afficher(r.constats)
        if biblio is not None and _charger_biblio(session, lu, biblio):
            session.rollback()
            return 1
        session.commit()
    return 0


def cmd_biblio_verifier(args) -> int:
    _, biblio, constats = _verifier_biblio(args.dossier)
    if biblio is None:
        print(tr("cli.biblio.sans_dossier", dossier=args.dossier), file=sys.stderr)
        return 1
    print(_resume_biblio(biblio))
    _afficher(constats)
    return 1 if a_des_erreurs(constats) else 0


def cmd_biblio_charger(args) -> int:
    from tableau.bibliotheque.lecture import lire_bibliotheque
    from tableau.db.depot import ErreurDepot

    lu = lire_profil(args.dossier)
    biblio = lire_bibliotheque(args.dossier)
    if biblio is None:
        print(tr("cli.biblio.sans_dossier", dossier=args.dossier), file=sys.stderr)
        return 1
    with _session(args) as session:
        try:
            code = _charger_biblio(session, lu, biblio)
        except ErreurDepot as exc:  # profil absent de la base
            print(tr("cli.biblio.charger.profil_absent", texte=texte_erreur(exc)), file=sys.stderr)
            return 1
        if code:
            session.rollback()
            return code
        session.commit()
    return 0


def cmd_biblio_step(args) -> int:
    """Pro Panel, suite : un fichier STEP de fabricant maillé comme à la lecture de la bibliothèque (OpenCASCADE,
    processus séparé, limites de taille, de sommets et de durée) ; écrit le glTF binaire si demandé."""
    from tableau.bibliotheque.modeles_3d import ErreurModele3D, boite, lire, matrice_modele
    from pathlib import Path

    from tableau.bibliotheque.step import convertir

    chemin = Path(args.fichier)
    try:
        glb = convertir(chemin.read_bytes())
    except ErreurModele3D as exc:
        print(f"{chemin}{deux_points()}{texte_erreur(exc)}", file=sys.stderr)
        return 1
    m = lire(glb, "glb")
    (x0, y0, z0), (x1, y1, z1) = boite(m, matrice_modele(None, "glb", (0, 0, 0)))
    print(tr("cli.biblio.step.modele", chemin=str(chemin), sommets=m.sommets, triangles=m.triangles,
             x=Nombre(x1 - x0), y=Nombre(y1 - y0), z=Nombre(z1 - z0)))
    if args.sortie:
        Path(args.sortie).write_bytes(glb)
        print(tr("cli.ecrit_octets", fichier=args.sortie, octets=len(glb)))
    return 0


def cmd_biblio_chercher(args) -> int:
    from tableau.db.depot import ErreurDepot, profil_par_code
    from tableau.db.depot_bibliotheque import chercher_articles

    with _session(args) as session:
        try:
            profil = profil_par_code(session, args.profil)
        except ErreurDepot as exc:
            print(texte_erreur(exc), file=sys.stderr)
            return 1
        trouves = chercher_articles(session, profil, args.texte)
        for a in trouves:
            libelle = dans_la_langue(a.designation)
            ids = ", ".join(f"{i.schema} {i.valeur}" for i in a.identifiants)
            print(f"{a.cle}  [v{a.version}]  {libelle}" + (f"  ({ids})" if ids else ""))
        print(tr("cli.biblio.chercher.total", n=len(trouves)))
    return 0 if trouves else 1


def cmd_biblio_articles(args) -> int:
    """Gestion des articles (« Artikelverwaltung » d'EPLAN) : articles du profil, masqués compris, avec leur fichier
    et leur nature (atelier, fichier, surcharge), comme `GET /profils/{code}/atelier/gestion`."""
    from sqlalchemy import select

    from tableau.bibliotheque.lecture import lire_bibliotheque
    from tableau.db.bibliotheque import Article
    from tableau.db.depot import ErreurDepot, profil_par_code
    from tableau.db.depot_atelier import nature_article
    from tableau.db.depot_bibliotheque import chercher_articles, filtre_proprietes

    with _session(args) as session:
        try:
            profil = profil_par_code(session, args.profil)
            garder = filtre_proprietes(args.propriete)
        except ErreurDepot as exc:
            print(texte_erreur(exc), file=sys.stderr)
            return 1
        if args.texte:
            trouves = chercher_articles(session, profil, args.texte, 1000, masques=True)
        else:
            trouves = list(session.scalars(select(Article).where(Article.profil_id == profil.id)
                                           .order_by(Article.categorie, Article.reference)))
        if args.propriete:
            trouves = [a for a in trouves if garder(a)]
        biblio = None
        if profil.dossier:
            try:
                biblio = lire_bibliotheque(profil.dossier)
            except Exception:  # noqa: BLE001 — dossier illisible : la base seule
                biblio = None
        n = 0
        for a in trouves:
            nature = nature_article(biblio, a.cle) if biblio is not None else None
            if (args.filtre == "masque" and not a.masque or args.filtre == "abandonne" and not a.abandonne
                    or args.filtre not in (None, "masque", "abandonne") and nature != args.filtre):
                continue
            o = biblio.origines.get(f"article {a.cle}") if biblio is not None else None
            fichier = o.relative_to(biblio.dossier).as_posix() if o is not None else "—"
            print(tr("cli.biblio.gestion.ligne", cle=a.cle, nature=nature or "—", fichier=fichier,
                     etat=(tr("cli.biblio.gestion.masque") if a.masque else "")
                     + (tr("cli.biblio.gestion.abandonne", remplacant=a.remplacant or "—") if a.abandonne else ""),
                     designation=dans_la_langue(a.designation)))
            n += 1
        print(tr("cli.biblio.chercher.total", n=n))
    return 0


def cmd_biblio_gerer(args) -> int:
    """`supprimer`, `masquer`, `afficher`, `original` de la gestion des articles (écriture dans `atelier.yaml` du
    dossier du profil, puis rechargement de la bibliothèque)."""
    from tableau.db import depot_atelier as d
    from tableau.db.depot import ErreurDepot, profil_par_code
    from tableau.db.depot_ecriture_profil import ErreurUtilise

    faire = {"supprimer": d.supprimer_article, "masquer": d.masquer_article, "afficher": d.afficher_article,
             "original": d.revenir_original}[args.action]
    with _session(args) as session:
        try:
            profil = profil_par_code(session, args.profil)
            if args.action in ("supprimer", "masquer"):
                r = faire(session, profil, args.cle, args.confirmer)
            else:
                r = faire(session, profil, args.cle)
        except ErreurUtilise as exc:
            print(traduit(msg("cli.refuse", texte=texte_erreur(exc))), file=sys.stderr)
            return 1
        except ErreurDepot as exc:
            session.rollback()
            print(traduit(msg("cli.refuse", texte=texte_erreur(exc))), file=sys.stderr)
            return 1
        session.commit()
        print(tr("cli.biblio.gestion.fait", action=r.action, cle=args.cle, fichier=r.relatif, chargement=r.chargement))
        if r.projets:
            print(tr("cli.biblio.gestion.projets", projets=", ".join(r.projets)))
        _afficher([c for c in r.constats if c.objet == args.cle])
    return 0


def _valeur_courte(v) -> str:
    texte = v if isinstance(v, str) else repr(v)
    return texte if len(texte) <= 60 else texte[:57] + "…"


def cmd_biblio_importer(args) -> int:
    """Importe un catalogue (BMEcat, EDZ) dans un fichier d'articles du profil sur disque, à vérifier et charger."""
    from tableau.bibliotheque.catalogues import ErreurCatalogue, importer_catalogue

    try:
        r = importer_catalogue(args.dossier, args.fichier, format=args.format, categories=args.categories,
                               simuler=args.simuler, remplacer=args.remplacer, sortie=args.sortie)
    except ErreurCatalogue as exc:
        print(traduit(msg("cli.refuse", texte=texte_erreur(exc))), file=sys.stderr)
        return 1
    for ligne in r.lignes:
        if ligne.etat == "inchange":
            continue
        ou = tr("cli.biblio.importer.defini_dans", fichier=ligne.fichier) if ligne.fichier else ""
        print(f"{ligne.etat:9} {ligne.cle}{ou}")
        if ligne.etat != "nouveau":
            for c in ligne.champs:
                print(f"    {c.sort:9} {c.chemin}{deux_points()}{_valeur_courte(c.avant)} → {_valeur_courte(c.apres)}")
    _afficher(r.constats)
    compte = r.compte()
    print(tr("cli.biblio.importer.bilan", format=r.format, compte=", ".join(f"{n} {e}" for e, n in compte.items()),
             fabricants=msg("cli.biblio.importer.fabricants", liste=", ".join(r.fabricants)) if r.fabricants else "",
             fournisseurs=msg("cli.biblio.importer.fournisseurs", liste=", ".join(r.fournisseurs)) if r.fournisseurs else "",
             images=msg("cli.biblio.importer.images", n=len(r.images)) if r.images else ""))
    if r.ecrit:
        print(tr("cli.ecrit", fichier=r.fichier))
        print(tr("cli.verifier_puis_charger", dossier=args.dossier))
    else:
        print(tr("cli.simulation_fichier", fichier=r.fichier))
    return 1 if a_des_erreurs(r.constats) else 0


def cmd_regles_lister(args) -> int:
    """Catalogue des règles de contrôle du noyau : ce à quoi un schéma de vérification se réfère."""
    from tableau.regles import CATALOGUE, EN_LIGNE_GLOBALES, par_domaine

    n = 0
    for domaine, regles in par_domaine().items():
        if args.domaine and domaine != args.domaine:
            continue
        retenues = [r for r in regles if (not args.portee or r.portee == args.portee)
                    and (not getattr(args, "en_ligne", False) or r.en_ligne)]
        if not retenues:
            continue
        print(f"{domaine}{deux_points().rstrip()}")
        for r in retenues:
            variable = tr("cli.regles.lister.variable") if r.variable else ""
            en_ligne = (tr("cli.regles.lister.en_ligne_saisie") if r.code in EN_LIGNE_GLOBALES
                        else tr("cli.regles.lister.en_ligne") if r.en_ligne else "")
            libelle = r.libelle.get(LANGUE.get()) or r.libelle["fr"]
            print(f"  {r.code:<36} {r.gravite.value:<13} {r.portee:<13} {libelle}{variable}{en_ligne}")
            n += 1
    print(tr("cli.regles.lister.total", n=n, total=len(CATALOGUE)))
    return 0


def cmd_regles_schema(args) -> int:
    """Montre ce qu'un schéma de vérification du profil change par rapport au catalogue."""
    from tableau.regles import CATALOGUE

    profil = lire_profil(args.dossier).profil
    moteur = MoteurStandard.depuis_profil(profil)
    try:
        controles = moteur.controles(args.schema)
    except ValueError as exc:
        print(texte_erreur(exc), file=sys.stderr)
        return 1
    defaut = profil.standard.controle_defaut
    print(tr("cli.regles.schema.schemas", liste=", ".join(sorted(moteur.schemas_controle)) or msg("cli.aucun"),
             defaut=msg("cli.regles.schema.defaut", code=defaut) if defaut else ""))
    print(tr("cli.regles.schema.applique", code=controles.code or msg("cli.regles.schema.aucun")))
    modes = {"hors_ligne": msg("cli.regles.schema.mode.hors_ligne"), "en_ligne": msg("cli.regles.schema.mode.en_ligne")}
    for code, r in sorted(controles.reglages.items()):
        connue = CATALOGUE.get(code)
        origine = connue.gravite.value if connue else "?"
        etat = (tr("cli.regles.schema.desactivee") if not r.actif else f"{origine} → {r.gravite.value}" if r.gravite
                else tr("cli.regles.schema.inchangee", gravite=origine))
        mode = "" if r.mode == ["hors_ligne"] else ", " + traduit(et(modes.get(m, m) for m in r.mode))
        print(f"  {code:<36} {etat}{mode}")
    print(tr("cli.regles.schema.total", n=len(controles.reglages), total=len(CATALOGUE)))
    return 0


def cmd_db_migrer(args) -> int:
    from tableau.db.base import url_base
    from tableau.db.migrer import migrer

    migrer(args.db or url_base())
    print(traduit(msg("cli.base_a_jour")))
    return 0


def cmd_repere_verifier(args) -> int:
    m = _moteur_fichier(args.dossier)
    constats = [c for r in args.reperes for c in m.reperage.verifier(r)]
    constats += m.reperage.verifier_unicite(args.reperes)
    _afficher(constats)
    return 1 if a_des_erreurs(constats) else 0


def cmd_repere_convertir(args) -> int:
    m = _moteur_fichier(args.dossier)
    correspondances, constats = m.reperage.convertir(args.reperes, args.syntaxe)
    for ancien, nouveau in correspondances.items():
        print(f"{ancien} → {nouveau}")
    _afficher(constats)
    return 1 if a_des_erreurs(constats) else 0


def construire_parseur() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="tableau", description="Noyau tableau : standard, bibliothèque, projets et armoires")
    p.add_argument("--db", help="URL SQLAlchemy de la base (défaut : TABLEAU_DB_URL)")
    p.add_argument("--acteur", help="auteur des écritures (journal)")
    p.add_argument("--langue", dest="langue_messages", choices=LANGUES,
                   help="langue des messages du contrôle, des sorties et de l'aide (défaut : LANG si fr ou de, sinon "
                        "fr) ; les rapports restent dans la langue du projet")
    s = p.add_subparsers(dest="commande", required=True)

    profil = s.add_parser("profil", help="profil d'organisation : standard et bibliothèque").add_subparsers(dest="action", required=True)
    v = profil.add_parser("verifier", help="contrôler un profil sur disque")
    v.add_argument("dossier")
    v.set_defaults(fn=cmd_profil_verifier)
    c = profil.add_parser("charger", help="charger un profil en base")
    c.add_argument("dossier")
    c.add_argument("--publier", action="store_true", help="publier et activer la version (refusé en cas d'erreur)")
    c.set_defaults(fn=cmd_profil_charger, ecrit=True)

    db = s.add_parser("db", help="base de données : migrations").add_subparsers(dest="action", required=True)
    db.add_parser("migrer", help="appliquer les migrations").set_defaults(fn=cmd_db_migrer)

    rep = s.add_parser("repere", help="repères d'appareil : vérification et conversion").add_subparsers(dest="action", required=True)
    rv = rep.add_parser("verifier", help="vérifier des repères selon le standard d'un profil sur disque")
    rv.add_argument("dossier")
    rv.add_argument("reperes", nargs="+")
    rv.set_defaults(fn=cmd_repere_verifier)
    rc = rep.add_parser("convertir", help="convertir d'anciens repères")
    rc.add_argument("dossier")
    rc.add_argument("syntaxe")
    rc.add_argument("reperes", nargs="+")
    rc.set_defaults(fn=cmd_repere_convertir)

    bib = s.add_parser("biblio", help="bibliothèque d'un profil").add_subparsers(dest="action", required=True)
    bv = bib.add_parser("verifier", help="contrôler la bibliothèque d'un profil sur disque")
    bv.add_argument("dossier")
    bv.set_defaults(fn=cmd_biblio_verifier)
    bc = bib.add_parser("charger", help="charger la bibliothèque en base (profil déjà chargé)")
    bc.add_argument("dossier")
    bc.set_defaults(fn=cmd_biblio_charger, ecrit=True)
    bf = bib.add_parser("chercher", help="chercher un article (référence, identifiant, référence fournisseur)")
    bf.add_argument("profil")
    bf.add_argument("texte")
    bf.set_defaults(fn=cmd_biblio_chercher)
    bi = bib.add_parser("importer", help="importer un catalogue fabricant (BMEcat, EDZ) en fichier d'articles du profil")
    bi.add_argument("dossier", help="dossier du profil")
    bi.add_argument("fichier", help="catalogue BMEcat (.xml) ou archive EDZ (.edz)")
    bi.add_argument("--format", choices=["bmecat", "edz"], help="défaut : reconnu au contenu")
    bi.add_argument("--categories", metavar="FICHIER", help="table de correspondance (YAML : etim, eclass, eplan, "
                    "fabricants, attributs, fonctions)")
    bi.add_argument("--simuler", action="store_true", help="rapport seulement, rien d'écrit")
    bi.add_argument("--remplacer", action="store_true", help="les valeurs du catalogue remplacent les champs corrigés "
                    "à la main dans le fichier d'import")
    bi.add_argument("--sortie", metavar="NOM", help="nom du fichier produit dans bibliotheque/catalogues/ (défaut : "
                    "celui du catalogue)")
    bi.set_defaults(fn=cmd_biblio_importer)
    ba = bib.add_parser("articles", help="gestion des articles : articles du profil, masqués compris, avec leur fichier")
    ba.add_argument("profil")
    ba.add_argument("texte", nargs="?", help="recherche (référence, désignation, identifiant…)")
    ba.add_argument("--filtre", choices=["atelier", "fichier", "surcharge", "masque", "abandonne"])
    ba.add_argument("--propriete", metavar="FILTRE", help="filtre par propriété : conditions nom op valeur séparées "
                    "par « ; » (In>=10;fabricant=acme ; op : = != < <= > >= ~)")
    ba.set_defaults(fn=cmd_biblio_articles)
    for action, aide in (("supprimer", "supprimer un article : retiré de articles/atelier.yaml, ou masqué s'il est "
                                       "défini dans un autre fichier (jamais réécrit)"),
                         ("masquer", "masquer un article d'un autre fichier : plus proposé à la sélection"),
                         ("afficher", "rendre un article masqué à la sélection"),
                         ("original", "revenir à l'original : retirer la surcharge de l'article")):
        x = bib.add_parser(action, help=aide)
        x.add_argument("profil")
        x.add_argument("cle", help="fabricant:référence")
        if action in ("supprimer", "masquer"):
            x.add_argument("--confirmer", action="store_true", help="article employé par un projet : le faire quand même "
                           "(il reste en base pour le projet, masqué)")
        x.set_defaults(fn=cmd_biblio_gerer, ecrit=True)
    bs = bib.add_parser("step", help="mailler un modèle 3D STEP de fabricant (OpenCASCADE, extra `step`)")
    bs.add_argument("fichier", help="fichier .stp / .step")
    bs.add_argument("sortie", nargs="?", help="glTF binaire (.glb) à écrire")
    bs.set_defaults(fn=cmd_biblio_step)

    reg = s.add_parser("regles", help="catalogue des règles de contrôle et schémas de vérification").add_subparsers(dest="action", required=True)
    x = reg.add_parser("lister", help="catalogue des règles connues du noyau")
    x.add_argument("--domaine")
    x.add_argument("--portee", choices=["standard", "bibliotheque", "projet"])
    x.add_argument("--en-ligne", action="store_true", help="seulement les règles vérifiables en ligne (à la saisie)")
    x.set_defaults(fn=cmd_regles_lister)
    x = reg.add_parser("schema", help="schéma de vérification d'un profil sur disque")
    x.add_argument("dossier")
    x.add_argument("--schema", help="code du schéma ; défaut : controle_defaut du standard")
    x.set_defaults(fn=cmd_regles_schema)

    from tableau.cli_acces import ajouter_commandes as ajouter_acces
    from tableau.cli_projets import ajouter_commandes

    ajouter_commandes(s)
    ajouter_acces(s)
    return p


def main(argv: list[str] | None = None) -> int:
    from tableau.cli_aide import installer, langue_aide, traduire_parseur

    # Aide (`--help`) et erreurs de saisie dans la langue de l'interface : `--langue` lu avant le parseur.
    langue = langue_aide(sys.argv[1:] if argv is None else argv, langue_messages())
    installer(langue)
    args = traduire_parseur(construire_parseur(), langue).parse_args(argv)
    if callable(getattr(args, "ecrit", None)):  # écriture selon les options (`implantation router --etat` : lecture)
        args.ecrit = bool(args.ecrit(args))
    if getattr(args, "ecrit", False) and not args.acteur:
        print(traduit(msg("cli.acteur_requis"), langue_messages(args.langue_messages)), file=sys.stderr)
        return 2
    jeton = LANGUE.set(langue_messages(args.langue_messages))
    try:
        return args.fn(args)
    except ErreurProfil as exc:
        print(texte_erreur(exc), file=sys.stderr)
        return 1
    except KeyError as exc:
        print(traduit(exc.args[0]), file=sys.stderr)
        return 1
    except FileNotFoundError as exc:  # fichier à importer (catalogue, AML, DXF, XML, table…) absent
        print(traduit(msg("cli.fichier_introuvable", fichier=exc.filename)), file=sys.stderr)
        return 1
    except Exception as exc:  # erreurs de dépôt hors transaction (profil inconnu…)
        from sqlalchemy.exc import OperationalError, ProgrammingError

        from tableau.db.depot import ErreurDepot
        from tableau.db.migrer import BaseNonAJour

        if isinstance(exc, BaseNonAJour):
            print(traduit(message_base_non_a_jour(exc)), file=sys.stderr)
            return 1
        if isinstance(exc, ErreurDepot):
            print(traduit(msg("cli.refuse", texte=texte_erreur(exc))), file=sys.stderr)
            return 1
        if isinstance(exc, (OperationalError, ProgrammingError)) and _base_non_migree(exc):
            print(traduit(msg("cli.base_non_migree")), file=sys.stderr)
            return 1
        raise
    finally:
        LANGUE.reset(jeton)


def message_base_non_a_jour(exc) -> object:
    """Message traduit d'une `BaseNonAJour` : à migrer, sans révision, ou créée par une version plus récente."""
    if exc.plus_recente:
        return msg("cli.base_plus_recente", actuelle=exc.actuelle, tete=exc.tete)
    if exc.actuelle is None:  # tables sans table de version : `db migrer` les recréerait, en vain
        return msg("cli.base_sans_revision")
    return msg("cli.base_a_migrer", actuelle=exc.actuelle, tete=exc.tete)


def _base_non_migree(exc: Exception) -> bool:
    """Table absente : SQLite (« no such table ») ou PostgreSQL (UndefinedTable)."""
    texte = str(getattr(exc, "orig", exc))
    return "no such table" in texte or type(getattr(exc, "orig", None)).__name__ == "UndefinedTable"


if __name__ == "__main__":
    raise SystemExit(main())
