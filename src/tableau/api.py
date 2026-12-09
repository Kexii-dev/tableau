"""API HTTP (FastAPI) : lecture des profils, de la bibliothèque, des projets, de la nomenclature,
des contrôles et des rapports ; pages et éditeur (voir `api_schemas`).

Lecture : chaque requête ouvre une session annulée à la fin. Écriture : seulement avec
`--ecriture`. L'acteur de chaque requête vient de l'authentification (`api_connexion`) : déclaré
au lancement en mode `aucune` (poste local), utilisateur connecté en mode `mot_de_passe`. Il passe
par la gestion des droits (`/config` donne ses droits) et par les verrous d'écriture : voir
`api_schemas` et `docs/architecture/modele-de-donnees.md` §Utilisateurs.

    tableau api --port 8000                          (extra `api` : fastapi, uvicorn)
    tableau --acteur DR api --ecriture               (éditeur : http://127.0.0.1:8000/editeur/)
    tableau api --ecriture --authentification mot_de_passe   (derrière un proxy HTTPS)
"""


from collections.abc import Iterable, Iterator
from datetime import timedelta
from typing import Annotated, Any

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from sqlalchemy import false, select
from sqlalchemy.orm import Session

from tableau import __version__
from tableau.api_connexion import piece_jointe, refus_http
from tableau.constats import LANGUE, langue_de, texte_erreur
from tableau.db.base import creer_moteur, fabrique_sessions, ouvrir_session
from tableau.db.bibliotheque import Article
from tableau.db.depot import ErreurDepot, profil_par_code
from tableau.db.depot_bibliotheque import article_par_cle, chercher_articles
from tableau.db.modeles import Profil
from tableau.db.projets import Projet, texte_structure
from tableau.db.resume_projets import resumer_projets


def _constat(c) -> dict[str, Any]:
    """Constat de l'API : `message` (texte source, français), `gabarit`, `parametres` et `texte`, le message
    dans la langue de la requête (`langue_requete`)."""
    return c.en_donnees()


class LangueMessages:
    """Langue des messages du contrôle pour la requête, comme EPLAN qui les affiche dans la langue de
    l'interface : paramètre `?langue=de`, sinon l'en-tête `Accept-Language` (l'éditeur envoie sa langue),
    sinon le français (`tableau.constats.LANGUE`). Middleware ASGI : la langue vaut pour les routes, les
    refus (422) et l'en-tête `X-Tableau-Constats`."""

    def __init__(self, app) -> None:
        self.app = app

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        jeton = LANGUE.set(langue_requete(Request(scope)))
        try:
            await self.app(scope, receive, send)
        finally:
            LANGUE.reset(jeton)


MIO = 1024 * 1024
CORPS_MAX = 32 * MIO
"""Corps d'une requête au plus (JSON, csv…), hors des imports de fichiers ci-dessous (`limite_corps`)."""


def limite_corps(chemin: str) -> int:
    """Taille au plus du corps d'une requête sur ce chemin : celle que le fichier importé admet (projet XML, AML,
    DXF, catalogue ou modèle de l'atelier), sinon `CORPS_MAX`."""
    from tableau.api_atelier import TAILLE_IMPORT
    from tableau.db.depot_dxf import TAILLE_MAX as DXF
    from tableau.exports.aml import TAILLE_MAX as AML
    from tableau.exports.xml_projet import TAILLE_MAX as XML

    if chemin.endswith(("/projets.xml", "/projet.xml")):
        return XML
    if chemin.endswith("/automates.aml"):
        return AML
    if chemin.endswith("/dxf"):
        return DXF
    if chemin.endswith("/atelier/importer"):
        return TAILLE_IMPORT
    return CORPS_MAX


class LimiteCorps:
    """Refuse (413) un corps de requête plus gros que `limite_corps` **dès le dépassement** : par `Content-Length`
    avant toute lecture, sinon en lisant le flux (envoi par morceaux), sans attendre la fin d'un envoi de plusieurs
    Gio. Le corps lu est ensuite rejoué à la route. Middleware ASGI."""

    def __init__(self, app) -> None:
        self.app = app

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http" or scope["method"] in ("GET", "HEAD", "OPTIONS", "DELETE"):
            await self.app(scope, receive, send)
            return
        limite = limite_corps(scope["path"])
        longueur = dict(scope["headers"]).get(b"content-length")
        if longueur is not None and longueur.isdigit() and int(longueur) > limite:
            await self._refuser(scope, receive, send, limite)
            return
        messages, total = [], 0
        while True:
            m = await receive()
            if m["type"] != "http.request":  # client parti
                messages.append(m)
                break
            total += len(m.get("body", b""))
            if total > limite:
                await self._refuser(scope, receive, send, limite)
                return
            messages.append(m)
            if not m.get("more_body"):
                break

        async def rejouer():
            return messages.pop(0) if messages else await receive()

        await self.app(scope, rejouer, send)

    @staticmethod
    async def _refuser(scope, receive, send, limite: int) -> None:
        from fastapi.responses import JSONResponse

        from tableau.constats import msg, traduit

        await JSONResponse({"detail": traduit(msg("api.corps_trop_gros", max=limite))}, 413,
                           headers={"Connection": "close"})(scope, receive, send)


def langue_requete(request: Request) -> str:
    return (langue_de(request.query_params.get("langue")) or langue_de(request.headers.get("accept-language"))
            or "fr")


def _article(a: Article, detail: bool = False) -> dict[str, Any]:
    d = {"cle": a.cle, "designation": a.designation, "categorie": a.categorie, "version": a.version}
    if a.masque:
        d["masque"] = True  # gestion des articles : gardé pour les projets, plus proposé à la sélection
    if a.abandonne:
        d["abandonne"] = True  # article abandonné (« Auslaufartikel » d'EPLAN) : employable, signalé par le contrôle
    if a.remplacant:
        d["remplacant"] = a.remplacant
    if detail:
        d.update(
            attributs=a.attributs, dimensions=a.dimensions, modele_3d=a.modele_3d, fixation=a.fixation, est_ensemble=a.est_ensemble,
            composition=a.composition, accessoires=a.accessoires, fiches=a.fiches, pe_multiples=a.pe_multiples, identifiants=[{"schema": i.schema, "valeur": i.valeur} for i in a.identifiants],
            offres=[{"fournisseur": o.fournisseur.code, "reference": o.reference_fournisseur, "prix": o.prix, "devise": o.devise,
                     "statut": o.statut, "valide_du": o.valide_du, "valide_au": o.valide_au} for o in a.offres],
            fonctions=[{"nom": g.nom, "definition": g.definition.code, "principale": g.est_principale,
                        "points": [p.marquage for p in g.points],
                        **{k: v for k in ("designation", "section", "role", "debut", "fin", "paire", "blinde_par") if (v := getattr(g, k)) is not None}}
                       for g in a.fonctions],
            notes=a.notes,
        )
    return d


def creer_app(url: str | None = None, acteur: str | None = None, ecriture: bool = False,
              authentification: str = "aucune", cookie_securise: bool | None = None,
              duree_session: timedelta | None = None, oidc=None, hotes: Iterable[str] | None = None) -> FastAPI:
    """`ecriture=True` ouvre l'écriture pour l'éditeur : au nom de `acteur` en mode `aucune`, au nom
    de l'utilisateur connecté en mode `mot_de_passe` (`tableau.api_connexion`).
    `cookie_securise` : `None` le pose Secure quand la requête arrive en HTTPS. `oidc` : fournisseur d'identité
    OpenID Connect (`tableau.oidc.FournisseurOIDC`), en plus du mot de passe. `hotes` : noms servis en plus des
    hôtes locaux (en-tête `Host`, `tableau.api_connexion`) ; `*` lève ce contrôle."""
    from tableau import api_connexion

    moteur = creer_moteur(url)
    fabrique = fabrique_sessions(moteur)
    garde = api_connexion.Garde(fabrique, authentification, acteur, cookie_securise, duree_session, oidc, hotes)
    app = FastAPI(title="tableau", version=__version__, dependencies=[Depends(garde)],
                  description="API du noyau tableau (lecture ; écriture des folios sur option)",
                  docs_url=None, redoc_url=None, openapi_url=None)
    api_connexion.installer(app, garde)

    # Documentation de l'API : routes ordinaires, donc derrière la garde (hôte, connexion) comme le reste ; celles
    # que FastAPI ajoute d'office ne passent pas par les dépendances de l'application.
    @app.get("/openapi.json", include_in_schema=False)
    def openapi() -> dict[str, Any]:
        return app.openapi()

    @app.get("/docs", include_in_schema=False)
    def docs() -> Response:
        from fastapi.openapi.docs import get_swagger_ui_html

        return get_swagger_ui_html(openapi_url="openapi.json", title="tableau — API")

    def session(request: Request) -> Iterator[Session]:
        from tableau.db.acces import restreindre_lecture

        s = ouvrir_session(fabrique, "api-lecture")
        try:
            restreindre_lecture(s, request.state.acteur)  # lecture filtrée : projets lisibles seulement
            yield s
        finally:
            s.rollback()
            s.close()

    S = Annotated[Session, Depends(session)]

    def profil(s: Session, code: str) -> Profil:
        try:
            return profil_par_code(s, code)
        except ErreurDepot as exc:
            raise HTTPException(404, texte_erreur(exc)) from exc

    def projet(s: Session, code_profil: str, code: str) -> Projet:
        from tableau.db.acces import ErreurDroit

        try:
            p = s.scalar(select(Projet).where(Projet.profil_id == profil(s, code_profil).id, Projet.code == code))
        except ErreurDroit:  # projet illisible : inconnu, comme un projet absent
            p = None
        if p is None:
            raise refus_http(404, "api.projet_inconnu", code=code)
        return p

    from tableau.api_schemas import installer

    installer(app, fabrique, ecriture)
    from tableau import guide

    guide.installer(app)  # Aide › Guide d'utilisation : docs/guide rendu en HTML
    app.add_middleware(LimiteCorps)  # corps trop gros : refus avant toute lecture complète
    app.add_middleware(LangueMessages)  # la plus extérieure : la langue vaut pour toute la requête

    @app.get("/sante")
    def sante() -> dict[str, str]:
        return {"statut": "ok", "version": __version__}

    @app.get("/profils")
    def profils(s: S) -> list[dict[str, Any]]:
        return [{"code": p.code, "nom": p.nom, "organisation": p.organisation.nom,
                 "version_active": p.version_active.numero if p.version_active else None}
                for p in s.scalars(select(Profil).order_by(Profil.code))]

    @app.get("/profils/{code}")
    def un_profil(code: str, s: S) -> dict[str, Any]:
        p = profil(s, code)
        return {"code": p.code, "nom": p.nom, "organisation": p.organisation.nom, "langues": p.organisation.langues,
                "versions": [{"numero": v.numero, "statut": v.statut.value, "empreinte": v.empreinte, "publie_le": v.publie_le}
                             for v in p.versions],
                "version_active": p.version_active.numero if p.version_active else None}

    @app.get("/profils/{code}/standard")
    def standard(code: str, s: S, version: str | None = None) -> dict[str, Any]:
        p = profil(s, code)
        v = p.version_active if version is None else next((x for x in p.versions if x.numero == version), None)
        if v is None:
            raise refus_http(404, "api.version_introuvable")
        return {"numero": v.numero, "statut": v.statut.value, "empreinte": v.empreinte, "contenu": v.contenu}

    @app.get("/profils/{code}/articles")
    def articles(code: str, s: S, q: str | None = None, categorie: str | None = None,
                 limite: Annotated[int, Query(ge=1, le=500)] = 100, masques: bool = False) -> list[dict[str, Any]]:
        """Articles du profil (sélection) ; les articles masqués par la gestion des articles n'y sont pas, sauf
        `masques=true`."""
        p = profil(s, code)
        if q:
            trouves = chercher_articles(s, p, q, limite, masques)
        else:
            requete = select(Article).where(Article.profil_id == p.id)
            if not masques:
                requete = requete.where(Article.masque.is_(False))
            if categorie:
                requete = requete.where((Article.categorie == categorie) | Article.categorie.startswith(categorie + "/"))
            trouves = list(s.scalars(requete.order_by(Article.categorie, Article.reference).limit(limite)))
        return [_article(a) for a in trouves]

    @app.get("/profils/{code}/articles/{cle:path}")
    def un_article(code: str, cle: str, s: S) -> dict[str, Any]:
        a = article_par_cle(s, profil(s, code), cle)
        if a is None:
            raise refus_http(404, "api.article_inconnu", cle=cle)
        return _article(a, detail=True)

    @app.get("/profils/{code}/modeles-3d/{empreinte}")
    def modele_3d(code: str, empreinte: str, s: S) -> Response:
        """Fichier de modèle 3D d'article (Pro Panel, étape 4) par son empreinte SHA-256 : glTF binaire ou STL tel que
        chargé avec la bibliothèque (contrôlé : aucune URI, binaire embarqué seulement). Immuable : l'empreinte change
        avec le contenu."""
        from tableau.db.depot_bibliotheque import fichier_modele_3d

        f = fichier_modele_3d(s, profil(s, code), empreinte)
        if f is None:
            raise refus_http(404, "api.modele_3d_inconnu", empreinte=empreinte)
        return Response(f.contenu, media_type="model/gltf-binary" if f.format == "glb" else "model/stl",
                        headers={"Cache-Control": "private, max-age=31536000, immutable",
                                 "X-Content-Type-Options": "nosniff"})

    @app.get("/profils/{code}/definitions")
    def definitions(code: str, s: S) -> list[dict[str, Any]]:
        """Définitions de fonction du profil (la fenêtre des définitions de fonction d'EPLAN, pour « Nouvelle
        fonction… » du navigateur d'appareils) : code, type, rôle, libellé, points logiques ; `creable` : faux pour les
        types qui ont leur propre commande (bornes, câbles, fiches : `depot_projets.TYPES_DEDIES`)."""
        from tableau.db.bibliotheque import DefinitionFonction
        from tableau.db.depot_projets import TYPES_DEDIES

        requete = select(DefinitionFonction).where(DefinitionFonction.profil_id == profil(s, code).id)
        return [{"code": d.code, "type": d.type, "role": d.role, "libelle": d.libelle or {},
                 "points": [p["nom"] for p in d.points_logiques or []], "creable": d.type not in TYPES_DEDIES}
                for d in s.scalars(requete.order_by(DefinitionFonction.code))]

    @app.get("/profils/{code}/symboles")
    def symboles(code: str, s: S, representation: str | None = None) -> list[dict[str, Any]]:
        """Symboles de la bibliothèque du profil (code, nom multilingue, représentation, définition de fonction), par
        code : la liste d'un champ de symbole de l'éditeur (reprise du repère), comme la sélection de symboles
        d'EPLAN qui les nomme."""
        from tableau.db.bibliotheque import Symbole

        requete = select(Symbole).where(Symbole.profil_id == profil(s, code).id)
        if representation:
            requete = requete.where(Symbole.representation == representation)
        # `variantes` et le libellé de la définition : le centre d'insertion de l'éditeur les classe et les pose.
        return [{"code": sy.code, "nom": sy.nom or {}, "representation": sy.representation,
                 "definition": sy.definition.code if sy.definition else None,
                 "definition_libelle": (sy.definition.libelle or {}) if sy.definition else {},
                 "type": sy.definition.type if sy.definition else None, "variantes": list(sy.admises)}
                for sy in s.scalars(requete.order_by(Symbole.code))]

    @app.get("/profils/{code}/macros")
    def macros(code: str, s: S) -> list[dict[str, Any]]:
        """Macros du profil : type, variantes de représentation, variables (objets de remplacement), jeux de valeurs."""
        from tableau.db.depot_bibliotheque import macros_du_profil

        resultat = []
        for x in macros_du_profil(s, profil(s, code)):
            m = x.lire()
            resultat.append({
                "code": m.code, "type": m.type, "nom": m.nom, "description": m.description, "version": x.version,
                "variantes": [{"code": v.code, "nom": v.nom, "representation": v.representation} for v in m.variantes],
                "variables": [{"nom": v.nom, "description": v.description, "defaut": v.defaut} for v in m.variables],
                "jeux": [{"nom": j.nom, "description": j.description, "valeurs": j.valeurs} for j in m.jeux],
                "appareils": [a.identifiant for a in m.appareils],
            })
        return resultat

    @app.get("/profils/{code}/projets")
    def projets(code: str, s: S) -> list[dict[str, Any]]:
        """Projets du profil que l'utilisateur peut lire (droit `projet.lire` pour tout, ou pour le projet)."""
        p = profil(s, code)
        requete = select(Projet).where(Projet.profil_id == p.id)
        if (lisibles := s.info.get("projets_lisibles")) is not None:
            requete = requete.where(Projet.id.in_(lisibles) if lisibles else false())
        liste = list(s.scalars(requete.order_by(Projet.code)))
        resumes = resumer_projets(s, liste)  # écran d'accueil : pages, aperçu, dernière modification, révision
        from tableau.db.acces import vue_de

        vue = vue_de(s)
        partiels = {pid: ["".join(f"{a}{c}" for a, c in f.items()) for f in fs] for pid, fs in vue.filtres.items()} \
            if vue is not None else {}
        return [{"id": str(x.id), "code": x.code, "titre": x.titre, "nb_appareils": len(x.appareils),
                 "indice": next((r.indice for r in reversed(x.revisions) if r.indice), None), **resumes[x.id],
                 "lecture_partielle": sorted(partiels.get(x.id, []))}
                for x in liste]

    @app.get("/profils/{code}/projets/{code_projet}")
    def un_projet(code: str, code_projet: str, s: S) -> dict[str, Any]:
        p = projet(s, code, code_projet)
        return {
            "id": str(p.id), "code": p.code, "titre": p.titre, "langue": p.langue, "standard": p.version_standard.numero,
            "proprietes": p.proprietes, "traduction_saisie": p.traduction_saisie,
            "structures": [{"aspect": r.aspect, "code": r.code, "description": r.description} for r in p.structures],
            "appareils": [{"repere": x.repere, "structure": texte_structure(x), "identifiant": x.identifiant, "libelle": x.libelle,
                           "proprietes": x.proprietes,
                           "fonctions": [{"nom": f.nom, "designation": f.designation, "principale": f.est_principale,
                                          "articles": [{"article": af.article.cle, "quantite": af.quantite} for af in f.articles],
                                          "points": [pt.marquage for pt in f.points]} for f in x.fonctions]}
                          for x in sorted(p.appareils, key=lambda a: a.repere)],
            "revisions": [{"numero": r.numero, "indice": r.indice, "base_indice": r.base_indice, "date": r.date_revision,
                           "description": r.description, "statut": r.statut.value, "visas": r.visas, "diff": r.diff,
                           "verifie_par": r.verifie_par, "verifie_le": r.verifie_le, "valide_par": r.valide_par,
                           "valide_le": r.valide_le, "pages": [{"page": e.nom, "indice": e.indice} for e in r.pages]}
                          for r in p.revisions],
        }

    @app.get("/profils/{code}/projets/{code_projet}/nomenclature")
    def nomenclature(code: str, code_projet: str, s: S, structure: str | None = None, regrouper: bool = False) -> dict[str, Any]:
        from tableau.db.nomenclature import calculer

        n = calculer(s, projet(s, code, code_projet), structure=structure, regrouper=regrouper)
        return {"lignes": [l.en_dict() for l in n.lignes], "totaux": n.totaux(), "constats": [_constat(c) for c in n.constats]}

    @app.get("/regles")
    def regles() -> list[dict[str, Any]]:
        """Catalogue des règles de contrôle du noyau : ce à quoi un schéma de vérification se réfère."""
        from tableau.regles import CATALOGUE

        return [{"code": r.code, "domaine": r.domaine, "gravite": r.gravite.value, "portee": r.portee,
                 "libelle": r.libelle, "variable": r.variable} for r in CATALOGUE.values()]

    @app.get("/profils/{code}/controles")
    def schemas_controle(code: str, s: S) -> dict[str, Any]:
        """Schémas de vérification du standard actif du profil (Prüflaufschemata)."""
        from tableau.db.depot import moteur_de

        p = profil(s, code)
        if p.version_active is None:
            raise refus_http(404, "api.profil_sans_version", code=code)
        st = moteur_de(p.version_active).standard
        return {"defaut": st.controle_defaut,
                "schemas": [{"code": x.code, "libelle": x.libelle, "description": x.description,
                             "regles": [{"code": r.code, "actif": r.actif,
                                         "gravite": r.gravite.value if r.gravite else None} for r in x.regles]}
                            for x in st.controles]}

    @app.get("/profils/{code}/dictionnaire")
    def dictionnaire(code: str, s: S, langue: str | None = None) -> list[dict[str, Any]]:
        """Dictionnaire de traduction du profil."""
        from tableau.db.depot_bibliotheque import entrees_dictionnaire

        return [{"langue": e.langue, "source": e.source, "textes": e.textes}
                for e in entrees_dictionnaire(s, profil(s, code)) if langue is None or e.langue == langue]

    @app.get("/profils/{code}/projets/{code_projet}/controles")
    def controles(code: str, code_projet: str, s: S, schema: str | None = None,
                  masquer_traites: bool = False, structure: str | None = None,
                  page: Annotated[list[str] | None, Query()] = None,
                  appareil: Annotated[list[str] | None, Query()] = None) -> list[dict[str, Any]]:
        """Constats du projet, chacun avec son état traité (gestion des messages), ses `pages` (ids) et son
        `appareil`. Portée du contrôle (« Prüfen » d'EPLAN sur une sélection du navigateur de pages) : `structure`
        (`+S01`, niveaux inférieurs compris) et/ou `page` (répétable, nom complet `=A1+S01/3` ou numéro unique) :
        seuls les constats qui touchent ces pages. `appareil` (répétable, repère complet ou identifiant unique) :
        seuls les constats de ces appareils et de leurs points (« Klemmleiste prüfen » d'EPLAN)."""
        from tableau.api_schemas import constats_et_messages
        from tableau.db.controles import controler_projet, pages_de_portee
        from tableau.db.depot_projets import appareil_par_repere

        p = projet(s, code, code_projet)
        pages = pages_de_portee(s, p, structure, page) if structure or page else None
        appareils = [appareil_par_repere(p, r) for r in appareil] if appareil else None
        return constats_et_messages(s, p, controler_projet(s, p, schema, pages, appareils), masquer_traites, portee=True)

    @app.get("/profils/{code}/projets/{code_projet}/messages/sans-objet")
    def messages_sans_objet(code: str, code_projet: str, s: S) -> list[dict[str, Any]]:
        """Marquages « traité » dont le constat a disparu (purgeables : `tableau message nettoyer`)."""
        from tableau.api_schemas import _marquage
        from tableau.db.controles import controler_projet
        from tableau.db.messages import sans_objet

        p = projet(s, code, code_projet)
        return [_marquage(m) for m in sans_objet(s, p, controler_projet(s, p))]

    @app.get("/profils/{code}/projets/{code_projet}/textes.csv")
    def textes(code: str, code_projet: str, s: S, tous: bool = False, segment: str | None = None) -> Response:
        """Segments du projet à traduire, au format d'import du dictionnaire (`langue;texte;<langue>…`) ; `segment` :
        `entree`, `phrase` ou `mot` (défaut : réglage `traduction` du standard), comme la liste des mots manquants d'EPLAN."""
        from tableau.db.depot_bibliotheque import dictionnaire_du_profil
        from tableau.db.traduction import langues_du_projet, lignes_a_traduire
        from tableau.traduction import exporter_csv

        p = projet(s, code, code_projet)
        langues = langues_du_projet(p)
        if segment is not None and segment not in ("entree", "phrase", "mot"):
            raise refus_http(422, "api.segment")
        lignes = lignes_a_traduire(s, p, dictionnaire_du_profil(s, p.profil), langues, manquants_seulement=not tous,
                                   segment=segment)
        contenu = exporter_csv(lignes, [l for l in langues if l != p.langue] or langues)
        return Response(contenu, media_type="text/csv; charset=utf-8",
                        headers={"Content-Disposition": piece_jointe(f"textes-{p.code}.csv")})

    @app.get("/profils/{code}/projets/{code_projet}/exports/{gabarit}")
    def export(code: str, code_projet: str, gabarit: str, s: S, structure: str | None = None, format: str | None = None) -> Response:
        from tableau.db.depot_projets import moteur_projet
        from tableau.exports.contexte import contexte
        from tableau.exports.moteur import ErreurExport, exporter

        p = projet(s, code, code_projet)
        g = next((x for x in moteur_projet(p).standard.exports if x.code == gabarit), None)
        if g is None:
            raise refus_http(404, "api.gabarit_inconnu", gabarit=gabarit)
        ctx = contexte(s, p, g.type, structure, g.options)
        try:
            nom, contenu = exporter(g, ctx, format)
        except ErreurExport as exc:
            raise HTTPException(400, texte_erreur(exc)) from exc
        types = {"xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "csv": "text/csv; charset=utf-8"}
        return Response(contenu, media_type=types.get(nom.rsplit(".", 1)[-1], "application/octet-stream"),
                        headers={"Content-Disposition": piece_jointe(nom)})

    return app
