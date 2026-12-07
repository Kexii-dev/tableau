"""Commandes des utilisateurs, des rôles, des droits et des verrous (modèle §9).

    tableau droit lister [--domaine D]                           (catalogue des droits du noyau)
    tableau role lister
    tableau role initialiser                                     (rôles livrés : lecteur, projeteur, responsable, administrateur)
    tableau role creer CODE [--nom N] --droit D…
    tableau role modifier CODE [--nom N] [--droit D…] [--ajouter D]… [--retirer D]…
    tableau role supprimer CODE
    tableau utilisateur lister
    tableau utilisateur montrer IDENTIFIANT
    tableau utilisateur ajouter IDENTIFIANT [--nom N] [--initiales XY] [--courriel C] [--role R]…
    tableau utilisateur modifier IDENTIFIANT [--nom N] [--initiales XY] [--courriel C] [--actif|--inactif]
    tableau utilisateur role IDENTIFIANT ROLE [--retirer]
    tableau utilisateur affecter IDENTIFIANT ROLE [--profil P] [--projet CODE [--structure =A1]] [--retirer]
                                                                 (rôle pour tout, pour un projet ou pour une structure)
    tableau utilisateur mot-de-passe IDENTIFIANT [--stdin]      (saisie masquée ; --stdin pour un script)
    tableau utilisateur delier-oidc IDENTIFIANT                  (défait le lien iss/sub du fournisseur d'identité)
    tableau session lister [--utilisateur U]                     (sessions de connexion à l'API)
    tableau session revoquer (ID | --utilisateur U | --expirees)
    tableau verrou lister PROFIL PROJET
    tableau verrou prendre PROFIL PROJET [--page NOM] [--duree MINUTES] [--forcer] [--note N]
    tableau verrou liberer PROFIL PROJET [--page NOM] [--tout] [--forcer]
    tableau verrou nettoyer                                      (efface les verrous expirés)

Tant qu'aucun utilisateur actif ne porte le droit `administration`, la gestion des droits est
inactive : n'importe quel acteur écrit, comme avant (`tableau utilisateur ajouter` peut donc
toujours créer le premier administrateur).

Un rôle se donne pour tout (`utilisateur role`, ou `affecter` sans `--projet`), pour un projet
(`--projet P1`) ou pour un repère de structure de ce projet (`--projet P1 --structure =A1` : écrire
seulement dans =A1 et ses niveaux inférieurs). Les droits hors projet (administration, bibliothèque,
standard) ne valent que donnés pour tout.
"""

from __future__ import annotations

import sys

from tableau.cli_projets import _ecrire, _projet
from tableau.constats import LANGUE, deux_points, msg, tr, traduit


def _acteur(args) -> str:
    return args.acteur or "lecture"


# --- droits et rôles ------------------------------------------------------------------


def cmd_droit_lister(args) -> int:
    from tableau.droits import CATALOGUE, par_domaine

    n = 0
    for domaine, droits in par_domaine().items():
        if args.domaine and domaine != args.domaine:
            continue
        print(f"{domaine}{deux_points().rstrip()}")
        for d in droits:
            libelle = d.libelle.get(LANGUE.get()) or d.libelle["fr"]
            print(f"  {d.code:<22} {tr('cli.droit.lister.sensible') if d.sensible else '':<9} {libelle}")
            n += 1
    print(tr("cli.droit.lister.total", n=n, total=len(CATALOGUE)))
    return 0


def _etat_gestion(session) -> str:
    from tableau.db.acces import gestion_active

    return msg("cli.acces.gestion_active") if gestion_active(session) else msg("cli.acces.gestion_inactive")


def cmd_role_lister(args) -> int:
    from tableau.cli import _session
    from tableau.db.acces import roles

    with _session(args) as session:
        liste = roles(session)
        for r in liste:
            porteurs = ", ".join(sorted(a.utilisateur.identifiant for a in r.affectations))
            print(f"{r.code:<16} {r.nom:<22} " + tr("cli.role.lister.droits", n=len(r.droits), liste=", ".join(r.droits))
                  + (f"  [{porteurs}]" if porteurs else ""))
        print(tr("cli.role.lister.total", n=len(liste), gestion=_etat_gestion(session)))
    return 0


@_ecrire
def cmd_role_initialiser(session, args) -> int:
    from tableau.db.acces import assurer_roles_par_defaut

    crees = assurer_roles_par_defaut(session)
    print(tr("cli.role.initialiser.crees", n=len(crees), liste=", ".join(r.code for r in crees)) if crees
          else tr("cli.role.initialiser.rien", n=0))
    return 0


@_ecrire
def cmd_role_creer(session, args) -> int:
    from tableau.db.acces import creer_role

    r = creer_role(session, args.code, args.nom or args.code, args.droit or [])
    print(tr("cli.role.creer.cree", code=r.code, droits=", ".join(r.droits) or msg("cli.acces.aucun_droit")))
    return 0


@_ecrire
def cmd_role_modifier(session, args) -> int:
    from tableau.db.acces import regler_role, role_par_code

    r = role_par_code(session, args.code)
    droits = set(args.droit) if args.droit else set(r.droits)
    droits |= set(args.ajouter or [])
    droits -= set(args.retirer or [])
    regler_role(session, r, args.nom, sorted(droits))
    print(tr("cli.role.modifier.droits", code=r.code, droits=", ".join(r.droits) or msg("cli.acces.aucun_droit")))
    return 0


@_ecrire
def cmd_role_supprimer(session, args) -> int:
    from tableau.db.acces import role_par_code, supprimer_role

    r = role_par_code(session, args.code)
    supprimer_role(session, r)
    print(tr("cli.role.supprimer.supprime", code=args.code))
    return 0


# --- utilisateurs ---------------------------------------------------------------------


def cmd_utilisateur_lister(args) -> int:
    from tableau.cli import _session
    from tableau.db.acces import utilisateurs

    with _session(args) as session:
        liste = utilisateurs(session)
        for u in liste:
            etat = _etat_utilisateur(u)
            print(f"{u.identifiant:<16} {u.nom:<24} {u.initiales or '--':<5} {etat:<10} "
                  f"{', '.join(_texte_affectation(a) for a in _affectations(u)) or tr('cli.acces.aucun_role')}")
        print(tr("cli.utilisateur.lister.total", n=len(liste), gestion=_etat_gestion(session)))
    return 0


def cmd_utilisateur_montrer(args) -> int:
    from tableau.cli import _session
    from tableau.db.acces import utilisateur_par_identifiant

    with _session(args) as session:
        u = utilisateur_par_identifiant(session, args.identifiant)
        print(tr("cli.utilisateur.montrer.entete", identifiant=u.identifiant, nom=u.nom, initiales=u.initiales or "--",
                 etat=_etat_utilisateur(u)) + (f", {u.courriel}" if u.courriel else ""))
        for a in _affectations(u):
            print(tr("cli.utilisateur.montrer.role", role=f"{a.role.code:<16}", portee=f"{_portee(a):<16}",
                     droits=", ".join(a.role.droits)))
        print(tr("cli.utilisateur.montrer.droits", droits=", ".join(sorted(u.droits)) or msg("cli.aucun")))
    return 0


@_ecrire
def cmd_utilisateur_ajouter(session, args) -> int:
    from tableau.db.acces import creer_utilisateur

    u = creer_utilisateur(session, args.identifiant, args.nom or args.identifiant, args.initiales,
                          args.courriel, args.role or [])
    print(tr("cli.utilisateur.ajouter.cree", identifiant=u.identifiant,
             roles=", ".join(r.code for r in u.roles) or msg("cli.acces.aucun_role")))
    return 0


@_ecrire
def cmd_utilisateur_modifier(session, args) -> int:
    from tableau.db.acces import regler_utilisateur, utilisateur_par_identifiant

    u = utilisateur_par_identifiant(session, args.identifiant)
    actif = True if args.actif else (False if args.inactif else None)
    regler_utilisateur(session, u, args.nom, args.initiales, args.courriel, actif)
    print(tr("cli.utilisateur.modifier.etat", identifiant=u.identifiant, etat=_etat_utilisateur(u), initiales=u.initiales or "--"))
    return 0


@_ecrire
def cmd_utilisateur_role(session, args) -> int:
    from tableau.db.acces import affecter_role, retirer_role, role_par_code, utilisateur_par_identifiant

    u = utilisateur_par_identifiant(session, args.identifiant)
    r = role_par_code(session, args.role)
    if args.retirer:
        retirer_role(session, u, r)
    else:
        affecter_role(session, u, r)
    print(f"{u.identifiant}{deux_points()}{', '.join(x.code for x in u.roles) or tr('cli.acces.aucun_role')}")
    return 0


def _etat_utilisateur(u) -> str:
    return tr("cli.utilisateur.actif") if u.actif else tr("cli.utilisateur.desactive")


def _affectations(u) -> list:
    return sorted(u.affectations, key=lambda a: (a.projet is not None, a.projet.code if a.projet else "",
                                                 a.structure or "", a.role.code))


def _portee(a) -> str:
    from tableau.db.acces import texte_portee

    return traduit(texte_portee(a.projet, a.structure))


def _texte_affectation(a) -> str:
    return a.role.code if a.globale else f"{a.role.code} ({_portee(a)})"


def _projet_affecte(session, args):
    """Projet de `--projet CODE` (avec `--profil` s'il y a plusieurs profils)."""
    from sqlalchemy import select

    from tableau.constats import msg
    from tableau.db.acces import ErreurDroit
    from tableau.db.depot import profil_par_code
    from tableau.db.projets import Projet

    if not args.projet:
        return None
    requete = select(Projet).where(Projet.code == args.projet)
    if args.profil:
        requete = requete.where(Projet.profil_id == profil_par_code(session, args.profil).id)
    trouves = list(session.scalars(requete))
    if len(trouves) != 1:
        raise ErreurDroit(msg("acces.projet_inconnu" if not trouves else "acces.projet_ambigu", projet=args.projet))
    return trouves[0]


@_ecrire
def cmd_utilisateur_affecter(session, args) -> int:
    from tableau.db.acces import affecter_role, retirer_role, role_par_code, utilisateur_par_identifiant

    if args.structure and not args.projet:
        print(tr("cli.utilisateur.affecter.structure_sans_projet"), file=sys.stderr)
        return 2
    u = utilisateur_par_identifiant(session, args.identifiant)
    r = role_par_code(session, args.role)
    p = _projet_affecte(session, args)
    if args.retirer:
        retirer_role(session, u, r, p, args.structure)
    else:
        affecter_role(session, u, r, p, args.structure)
    print(f"{u.identifiant}{deux_points()}{', '.join(_texte_affectation(a) for a in _affectations(u)) or tr('cli.acces.aucun_role')}")
    return 0


@_ecrire
def cmd_utilisateur_mot_de_passe(session, args) -> int:
    """Le mot de passe n'apparaît ni en argument (historique du shell), ni à l'écran, ni au journal."""
    import getpass
    import sys

    from tableau.db.acces import utilisateur_par_identifiant
    from tableau.db.connexions import definir_mot_de_passe

    u = utilisateur_par_identifiant(session, args.identifiant)
    if args.stdin:
        mot_de_passe = sys.stdin.readline().rstrip("\r\n")
    else:
        mot_de_passe = getpass.getpass(tr("cli.utilisateur.mot_de_passe.saisie", identifiant=u.identifiant))
        if getpass.getpass(tr("cli.utilisateur.mot_de_passe.confirmer")) != mot_de_passe:
            print(traduit(msg("cli.saisies_differentes")), file=sys.stderr)
            return 1
    definir_mot_de_passe(session, u, mot_de_passe)
    print(tr("cli.utilisateur.mot_de_passe.enregistre", identifiant=u.identifiant))
    return 0


@_ecrire
def cmd_utilisateur_delier_oidc(session, args) -> int:
    from tableau.db.acces import delier_oidc, utilisateur_par_identifiant

    u = utilisateur_par_identifiant(session, args.identifiant)
    emetteur, sujet = delier_oidc(session, u)
    if emetteur is None and sujet is None:
        print(tr("cli.utilisateur.delier_oidc.aucun", identifiant=u.identifiant))
    else:
        print(tr("cli.utilisateur.delier_oidc.fait", identifiant=u.identifiant, emetteur=emetteur or "--", sujet=sujet or "--"))
    return 0


# --- sessions de connexion ------------------------------------------------------------


def cmd_session_lister(args) -> int:
    from tableau.cli import _session
    from tableau.db.connexions import sessions

    with _session(args) as session:
        liste = sessions(session, args.utilisateur)
        for o in liste:
            expire = (tr("cli.session.lister.expiree") if o.expiree
                      else tr("cli.session.lister.expire", le=f"{o.expire_le:%Y-%m-%d %H:%M}"))
            print(f"{o.id[:8]}  {o.identifiant:<16} " + tr("cli.session.lister.ligne", ouverte=f"{o.cree_le:%Y-%m-%d %H:%M}",
                  vue=f"{o.dernier_usage_le:%Y-%m-%d %H:%M}", expire=expire, adresse=o.adresse or "").rstrip())
        print(tr("cli.session.lister.total", n=len(liste)))
    return 0


@_ecrire
def cmd_session_revoquer(session, args) -> int:
    from tableau.db.connexions import revoquer

    if not (args.id or args.utilisateur or args.expirees):
        print(tr("cli.session.revoquer.preciser"))
        return 2
    print(tr("cli.session.revoquer.fermees", n=revoquer(session, args.id, args.utilisateur, args.expirees)))
    return 0


# --- verrous --------------------------------------------------------------------------


def _cible(session, args):
    from tableau.db.depot_schemas import page_par_nom

    projet = _projet(session, args)
    if getattr(args, "page", None):
        return page_par_nom(session, projet, args.page)
    return projet


def cmd_verrou_lister(args) -> int:
    from tableau.cli import _session
    from tableau.db.verrous import detentions, nom_cible

    with _session(args) as session:
        liste = detentions(session, _projet(session, args))
        for d in liste:
            etat = tr("cli.verrou.lister.expire") if d.expire else tr("cli.verrou.lister.vivant")
            print(f"{traduit(nom_cible(session, d.portee, d.cible_id)):<34} {d.detenteur:<16} "
                  + tr("cli.verrou.lister.depuis", depuis=d.depuis, etat=etat))
        print(tr("cli.verrou.lister.total", n=len(liste)))
    return 0


@_ecrire
def cmd_verrou_prendre(session, args) -> int:
    from tableau.db.verrous import duree_minutes, feminin, nom_cible, prendre

    cible = _cible(session, args)
    v = prendre(session, cible, _acteur(args), duree_minutes(args.duree) if args.duree is not None else None,
                args.forcer, args.note)
    quoi = nom_cible(session, v.portee, v.cible_id)
    print(tr("cli.verrou.prendre.feminin" if feminin(quoi) else "cli.verrou.prendre.masculin", quoi=quoi,
             detenteur=v.detenteur, jusqua=f"{v.expire_le:%Y-%m-%d %H:%M}"))
    return 0


@_ecrire
def cmd_verrou_liberer(session, args) -> int:
    from tableau.db.verrous import liberer, liberer_tout

    if args.tout:
        projet = _projet(session, args)
        print(tr("cli.verrou.liberer.rendus", n=liberer_tout(session, projet, _acteur(args))))
        return 0
    if liberer(session, _cible(session, args), _acteur(args), args.forcer):
        print(tr("cli.verrou.liberer.rendu"))
    else:
        print(tr("cli.verrou.liberer.aucun"))
    return 0


@_ecrire
def cmd_verrou_nettoyer(session, args) -> int:
    from tableau.db.verrous import nettoyer_expires

    print(tr("cli.verrou.nettoyer.effaces", n=nettoyer_expires(session)))
    return 0


def ajouter_commandes(s) -> None:
    d = s.add_parser("droit", help="catalogue des droits du noyau").add_subparsers(dest="action", required=True)
    x = d.add_parser("lister", help="droits connus, par domaine")
    x.add_argument("--domaine")
    x.set_defaults(fn=cmd_droit_lister)

    r = s.add_parser("role", help="rôles (ensembles de droits, comme les groupes d'EPLAN)").add_subparsers(dest="action", required=True)
    r.add_parser("lister", help="rôles et leurs droits").set_defaults(fn=cmd_role_lister)
    r.add_parser("initialiser", help="créer les rôles livrés s'ils manquent").set_defaults(fn=cmd_role_initialiser, ecrit=True)
    x = r.add_parser("creer", help="créer un rôle")
    x.add_argument("code")
    x.add_argument("--nom")
    x.add_argument("--droit", action="append", help="code de droit (voir `tableau droit lister`)")
    x.set_defaults(fn=cmd_role_creer, ecrit=True)
    x = r.add_parser("modifier", help="modifier un rôle (nom, droits)")
    x.add_argument("code")
    x.add_argument("--nom")
    x.add_argument("--droit", action="append", help="remplace la liste des droits")
    x.add_argument("--ajouter", action="append")
    x.add_argument("--retirer", action="append")
    x.set_defaults(fn=cmd_role_modifier, ecrit=True)
    x = r.add_parser("supprimer", help="supprimer un rôle")
    x.add_argument("code")
    x.set_defaults(fn=cmd_role_supprimer, ecrit=True)

    u = s.add_parser("utilisateur", help="utilisateurs de la base et leurs rôles").add_subparsers(dest="action", required=True)
    u.add_parser("lister", help="utilisateurs, rôles et état").set_defaults(fn=cmd_utilisateur_lister)
    x = u.add_parser("montrer", help="un utilisateur, ses rôles et ses droits")
    x.add_argument("identifiant")
    x.set_defaults(fn=cmd_utilisateur_montrer)
    x = u.add_parser("ajouter", help="déclarer un utilisateur (le premier administrateur active la gestion des droits)")
    x.add_argument("identifiant")
    x.add_argument("--nom")
    x.add_argument("--initiales", help="initiales des visas de révision")
    x.add_argument("--courriel")
    x.add_argument("--role", action="append")
    x.set_defaults(fn=cmd_utilisateur_ajouter, ecrit=True)
    x = u.add_parser("modifier", help="modifier un utilisateur (nom, initiales, courriel, état)")
    x.add_argument("identifiant")
    x.add_argument("--nom")
    x.add_argument("--initiales")
    x.add_argument("--courriel")
    x.add_argument("--actif", action="store_true")
    x.add_argument("--inactif", action="store_true")
    x.set_defaults(fn=cmd_utilisateur_modifier, ecrit=True)
    x = u.add_parser("role", help="affecter ou retirer un rôle")
    x.add_argument("identifiant")
    x.add_argument("role")
    x.add_argument("--retirer", action="store_true")
    x.set_defaults(fn=cmd_utilisateur_role, ecrit=True)
    x = u.add_parser("affecter", help="donner (ou retirer) un rôle pour tout, pour un projet ou pour une structure")
    x.add_argument("identifiant")
    x.add_argument("role")
    x.add_argument("--profil", help="profil du projet (si son code existe dans plusieurs profils)")
    x.add_argument("--projet", help="code du projet : le rôle ne vaut que là")
    x.add_argument("--structure", help="repère de structure du projet (=A1, =A1+S01) : le rôle ne vaut que là")
    x.add_argument("--retirer", action="store_true")
    x.set_defaults(fn=cmd_utilisateur_affecter, ecrit=True)

    x = u.add_parser("mot-de-passe", help="définir le mot de passe de connexion (saisie masquée)")
    x.add_argument("identifiant")
    x.add_argument("--stdin", action="store_true", help="lire le mot de passe sur l'entrée standard (scripts)")
    x.set_defaults(fn=cmd_utilisateur_mot_de_passe, ecrit=True)
    x = u.add_parser("delier-oidc", help="défaire le lien avec le compte du fournisseur d'identité (OIDC)")
    x.add_argument("identifiant")
    x.set_defaults(fn=cmd_utilisateur_delier_oidc, ecrit=True)

    c = s.add_parser("session", help="sessions de connexion à l'API").add_subparsers(dest="action", required=True)
    x = c.add_parser("lister", help="sessions ouvertes")
    x.add_argument("--utilisateur")
    x.set_defaults(fn=cmd_session_lister)
    x = c.add_parser("revoquer", help="fermer une session, celles d'un utilisateur, ou les expirées")
    x.add_argument("id", nargs="?", help="début de l'id affiché par `session lister`")
    x.add_argument("--utilisateur")
    x.add_argument("--expirees", action="store_true")
    x.set_defaults(fn=cmd_session_revoquer, ecrit=True)

    v = s.add_parser("verrou", help="verrous d'écriture sur un projet ou une page (un appareil : depuis l'éditeur ou l'API)").add_subparsers(dest="action", required=True)
    x = v.add_parser("lister", help="verrous d'un projet")
    for a in ("profil", "projet"):
        x.add_argument(a)
    x.set_defaults(fn=cmd_verrou_lister)
    x = v.add_parser("prendre", help="prendre un verrou d'écriture (projet ou page)")
    for a in ("profil", "projet"):
        x.add_argument(a)
    x.add_argument("--page", help="nom complet de la page (défaut : le projet entier)")
    x.add_argument("--duree", type=int, help="minutes avant expiration (défaut : 30)")
    x.add_argument("--forcer", action="store_true", help="reprendre un verrou vivant (droit verrou.forcer)")
    x.add_argument("--note")
    x.set_defaults(fn=cmd_verrou_prendre, ecrit=True)
    x = v.add_parser("liberer", help="libérer un verrou")
    for a in ("profil", "projet"):
        x.add_argument(a)
    x.add_argument("--page")
    x.add_argument("--tout", action="store_true", help="rendre tous mes verrous sur le projet")
    x.add_argument("--forcer", action="store_true")
    x.set_defaults(fn=cmd_verrou_liberer, ecrit=True)
    v.add_parser("nettoyer", help="effacer les verrous expirés").set_defaults(fn=cmd_verrou_nettoyer, ecrit=True)
