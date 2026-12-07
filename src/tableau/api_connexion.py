"""Authentification de l'API : chaque requête porte son utilisateur, comme la connexion d'EPLAN.

Deux modes, choisis au lancement (`tableau api --authentification …`) :

* `aucune` (défaut) : comportement historique, poste local. L'acteur est celui déclaré au lancement
  (`--acteur`) ; quiconque atteint le port agit sous ce nom, d'où l'écoute sur 127.0.0.1 par défaut.
* `mot_de_passe` : `POST /connexion` (`identifiant`, `mot_de_passe`) ouvre une session ; le jeton
  revient en cookie `tableau_session` (HttpOnly, SameSite=Strict, Secure en HTTPS) ou, avec
  `"cookie": false`, dans la réponse pour un script qui l'enverra en `Authorization: Bearer`.
  Toute autre route exige le jeton : sans lui, ou jeton expiré, révoqué, utilisateur désactivé,
  la réponse est 401. L'acteur résolu sert au journal, aux droits et aux verrous.
  `POST /deconnexion` ferme la session ; `GET /moi` dit qui est connecté (dans les deux modes).

**OpenID Connect** (en plus du mot de passe, `tableau.oidc`) : avec un fournisseur configuré au lancement,
`GET /connexion/oidc?retour=/editeur/` part vers le fournisseur d'identité (code flow avec PKCE ; le `state`
est lié au navigateur par le cookie `tableau_oidc`, SameSite=Lax pour revenir d'un autre site) ;
`GET /connexion/oidc/retour` vérifie le retour, valide le jeton d'identité, retrouve l'utilisateur local et
ouvre la même session qu'un mot de passe. `GET /connexion/methodes` dit à l'éditeur ce qui est proposé.

**CSRF**, dans les deux modes : toute requête non sûre (POST, PUT, PATCH, DELETE) doit porter l'en-tête
`X-Tableau` (l'éditeur l'envoie toujours ; un autre site ne peut pas l'ajouter sans autorisation CORS, jamais
accordée ici), ou un en-tête `Origin` du même hôte, ou `Authorization: Bearer` (qu'un navigateur n'ajoute
jamais de lui-même). Sans cela, en mode `aucune`, une page quelconque visitée par l'utilisateur pourrait
écrire au nom de `--acteur` par un simple formulaire ou un `fetch` « no-cors » en text/plain. Le cookie est
en plus SameSite=Strict.

**En-tête Host** : seuls les hôtes autorisés sont servis (défaut : `localhost`, `127.0.0.1`, `[::1]` et l'hôte
d'écoute ; `tableau api --hote-autorise NOM` ou `TABLEAU_HOTES_AUTORISES` en ajoutent, ex. le nom public derrière
cloudflared ou un proxy inverse). Cela ferme le DNS rebinding : un site qui ferait pointer son propre nom vers
127.0.0.1 ne pourrait pas lire l'API, sa requête portant son nom dans `Host`.

Pas de HTTPS intégré : le placer derrière un proxy inverse (Caddy, nginx), voir le README.
"""

from __future__ import annotations

import logging
from collections.abc import Iterable
from datetime import timedelta
from typing import Any
from urllib.parse import urlsplit

from fastapi import Body, FastAPI, HTTPException, Request, Response

from tableau.constats import msg, traduit
from tableau.db.base import horodatage, ouvrir_session

MODES = ("aucune", "mot_de_passe")
COOKIE = "tableau_session"
ENTETE_CSRF = "X-Tableau"
METHODES_SURES = frozenset({"GET", "HEAD", "OPTIONS"})
LIBRES = frozenset({"/", "/editeur", "/sante", "/favicon.ico", "/connexion", "/connexion/methodes", "/connexion/oidc", "/connexion/oidc/retour"})
COOKIE_OIDC = "tableau_oidc"
"""Routes ouvertes sans jeton (l'éditeur statique est monté à part et reste aussi ouvert)."""
HOTES_LOCAUX = ("localhost", "127.0.0.1", "[::1]")
"""Hôtes toujours servis ; `*` dans la liste des hôtes autorisés lève le contrôle de l'en-tête Host."""

journal = logging.getLogger("tableau.connexion")


def nom_hote(valeur: str | None) -> str:
    """Nom d'hôte d'un en-tête `Host` (ou d'une option), sans port, en minuscules, sans point final ;
    une adresse IPv6 garde ses crochets (`[::1]`). Vide si illisible."""
    v = (valeur or "").strip().lower()
    if v.startswith("["):
        fin = v.find("]")
        return v[:fin + 1] if fin > 0 else ""
    if v.count(":") > 1:  # IPv6 nue (option --hote ::1)
        return f"[{v}]"
    return v.split(":", 1)[0].rstrip(".")


def hotes_autorises(hotes: Iterable[str] | None) -> frozenset[str] | None:
    """Hôtes servis : les hôtes locaux et ceux donnés ; `None` si `*` figure parmi eux (contrôle levé)."""
    donnes = [h.strip() for h in (hotes or ()) if h and h.strip()]
    if "*" in donnes:
        return None
    return frozenset(HOTES_LOCAUX) | {n for n in map(_hote_option, donnes) if n}


def _hote_option(valeur: str) -> str:
    """Nom d'hôte d'une option `--hote-autorise` : une adresse complète (`https://tableau.exemple.ch/editeur/`) vaut
    son nom d'hôte, pas « https » (revue du 21/11 b, basses)."""
    if "://" in valeur:
        valeur = urlsplit(valeur.strip()).netloc.rsplit("@", 1)[-1]
    return nom_hote(valeur)


def _meme_origine(request: Request) -> bool:
    """`Origin` présent et du même hôte (et port) que la requête."""
    origine = request.headers.get("origin")
    if not origine or origine == "null":
        return False
    try:
        lue = urlsplit(origine).netloc.lower()
    except ValueError:
        return False
    return bool(lue) and lue == (request.headers.get("host") or "").strip().lower()


def _jeton(request: Request) -> tuple[str | None, bool]:
    """(jeton, porté par cookie ?) : l'en-tête `Authorization: Bearer` passe avant le cookie."""
    entete = request.headers.get("authorization", "")
    if entete[:7].lower() == "bearer ":
        return entete[7:].strip() or None, False
    return request.cookies.get(COOKIE) or None, True


def piece_jointe(nom: str, disposition: str = "attachment") -> str:
    """En-tête `Content-Disposition` d'un fichier rendu : `filename` ASCII de repli (accents retirés, tout caractère
    douteux remplacé par `_`) et `filename*` UTF-8 encodé (RFC 5987, RFC 6266). Un nom venu de la base (code de
    projet, repère) ne peut ni casser l'en-tête (erreur 500 hors Latin-1) ni y injecter de paramètre."""
    import re
    import unicodedata
    from urllib.parse import quote

    repli = unicodedata.normalize("NFKD", nom).encode("ascii", "ignore").decode("ascii")
    repli = re.sub(r"[^A-Za-z0-9._()+ -]", "_", repli).strip() or "fichier"
    return f"{disposition}; filename=\"{repli}\"; filename*=UTF-8''{quote(nom, safe='')}"


def refus_http(statut: int, cle: str, /, **parametres: Any) -> HTTPException:
    """Refus HTTP au message du catalogue des textes (`textes_controles`), dans la langue de la requête."""
    return HTTPException(statut, traduit(msg(cle, **parametres)))


def _non_authentifie(detail: Any = None) -> HTTPException:
    return HTTPException(401, traduit(detail if detail is not None else msg("api.connexion_requise")),
                         headers={"WWW-Authenticate": "Bearer"})


class Garde:
    """Dépendance globale de l'application : résout l'acteur de chaque requête dans
    `request.state.acteur` (et refuse, en mode `mot_de_passe`, ce qui n'est pas authentifié)."""

    def __init__(self, fabrique, mode: str = "aucune", acteur: str | None = None,
                 cookie_securise: bool | None = None, duree_session: timedelta | None = None,
                 oidc=None, hotes: Iterable[str] | None = None) -> None:
        from tableau.db.connexions import LimiteurEssais

        if mode not in MODES:
            raise ValueError(f"mode d'authentification inconnu : {mode!r} ({', '.join(MODES)})")
        if mode == "mot_de_passe" and acteur:
            raise ValueError("--acteur ne se déclare pas en mode mot_de_passe : l'acteur est l'utilisateur connecté")
        self.fabrique, self.mode, self.acteur = fabrique, mode, acteur
        self.cookie_securise, self.duree_session = cookie_securise, duree_session
        self.limiteur = LimiteurEssais()
        if oidc is not None and mode != "mot_de_passe":
            raise ValueError("OpenID Connect s'ajoute à --authentification mot_de_passe (mêmes sessions)")
        self.oidc = oidc
        """`tableau.oidc.FournisseurOIDC`, ou `None`."""
        self.hotes = hotes_autorises(hotes)
        """Noms acceptés dans l'en-tête `Host` (`None` : tous)."""

    @property
    def active(self) -> bool:
        return self.mode == "mot_de_passe"

    def __call__(self, request: Request) -> None:
        request.state.acteur = self.acteur
        if self.hotes is not None and nom_hote(request.headers.get("host")) not in self.hotes:
            journal.warning("hôte refusé : %r", (request.headers.get("host") or "")[:200])
            raise refus_http(400, "api.hote", hote=(request.headers.get("host") or "")[:200])
        jeton, par_cookie = _jeton(request)
        if request.method not in METHODES_SURES and not request.headers.get(ENTETE_CSRF) \
                and not (jeton and not par_cookie) and not _meme_origine(request):
            raise refus_http(403, "api.csrf", entete=ENTETE_CSRF)
        if not self.active or request.url.path in LIBRES:
            return
        from tableau.db.connexions import resoudre

        if not jeton:
            raise _non_authentifie()
        s = ouvrir_session(self.fabrique, "connexion")
        try:
            sc = resoudre(s, jeton)
            identifiant = sc.utilisateur.identifiant if sc else None
            s.commit()
        finally:
            s.close()
        if identifiant is None:
            raise _non_authentifie(msg("api.session_expiree"))
        request.state.acteur = identifiant
        request.state.jeton = jeton

    def securise(self, request: Request) -> bool:
        return request.url.scheme == "https" if self.cookie_securise is None else self.cookie_securise


def installer(app: FastAPI, garde: Garde) -> None:
    """Routes `/connexion`, `/deconnexion` (mode `mot_de_passe`) et `/moi` (les deux modes)."""

    @app.get("/moi")
    def moi(request: Request) -> dict[str, Any]:
        """Utilisateur de la requête : connecté (mode `mot_de_passe`) ou déclaré au lancement."""
        from tableau.db.acces import utilisateur_par_identifiant

        acteur = request.state.acteur
        s = ouvrir_session(garde.fabrique, "api-lecture")
        try:
            u = utilisateur_par_identifiant(s, acteur, obligatoire=False) if acteur else None
            return {"authentification": garde.mode, "acteur": acteur,
                    "utilisateur": {"identifiant": u.identifiant, "nom": u.nom, "initiales": u.initiales}
                    if u else None}
        finally:
            s.rollback()
            s.close()

    if not garde.active:
        return

    @app.get("/connexion/methodes")
    def methodes() -> dict[str, Any]:
        """Moyens de connexion proposés (l'éditeur ajoute le bouton du fournisseur d'identité)."""
        return {"mot_de_passe": True, "oidc": {"nom": garde.oidc.config.nom} if garde.oidc else None}

    if garde.oidc is not None:
        _installer_oidc(app, garde)

    @app.post("/connexion")
    def connexion(request: Request, response: Response, corps: dict[str, Any] = Body()) -> dict[str, Any]:
        """Ouvre une session. Corps : `identifiant`, `mot_de_passe`, `cookie` (défaut vrai ; faux :
        le jeton revient dans la réponse, pour un script)."""
        from tableau.db.connexions import authentifier, ouvrir

        identifiant, mot_de_passe = corps.get("identifiant"), corps.get("mot_de_passe")
        if not isinstance(identifiant, str) or not isinstance(mot_de_passe, str) or not identifiant:
            raise refus_http(422, "api.identifiants")
        adresse = request.client.host if request.client else None
        if garde.limiteur.bloque(identifiant, adresse):  # par (identifiant, adresse) et par adresse : pas de blocage à distance
            journal.warning("connexion bloquée (trop d'essais) : %s depuis %s", identifiant, adresse)
            raise refus_http(429, "api.trop_essais")
        s = ouvrir_session(garde.fabrique, "connexion")
        try:
            u = authentifier(s, identifiant, mot_de_passe)
            if u is None:
                garde.limiteur.echec(identifiant, adresse)
                journal.warning("connexion refusée : %s depuis %s", identifiant, adresse)
                raise _non_authentifie(msg("api.connexion_echec"))
            jeton, sc = ouvrir(s, u, garde.duree_session, adresse)
            reponse = {"identifiant": u.identifiant, "nom": u.nom, "initiales": u.initiales,
                       "expire_le": horodatage(sc.expire_le)}
            s.commit()
        finally:
            s.close()
        garde.limiteur.reussite(identifiant, adresse)
        journal.info("connexion : %s depuis %s", identifiant, adresse)
        if corps.get("cookie", True) is False:
            return reponse | {"jeton": jeton}
        duree = garde.duree_session or _duree_defaut()
        response.set_cookie(COOKIE, jeton, max_age=int(duree.total_seconds()), path="/", httponly=True,
                            samesite="strict", secure=garde.securise(request))
        return reponse

    @app.post("/deconnexion")
    def deconnexion(request: Request, response: Response) -> dict[str, bool]:
        from tableau.db.connexions import fermer

        s = ouvrir_session(garde.fabrique, "connexion")
        try:
            ferme = fermer(s, getattr(request.state, "jeton", None))
            s.commit()
        finally:
            s.close()
        response.delete_cookie(COOKIE, path="/", httponly=True, samesite="strict", secure=garde.securise(request))
        return {"ferme": ferme}


def _page(titre: str, texte: str, lien: str, statut: int = 200, rafraichir: bool = False):
    """Petite page HTML (retour d'un fournisseur d'identité : le navigateur l'affiche). `rafraichir` : renvoi
    immédiat vers `lien` par la page elle-même, pour que la navigation suivante soit du même site et emporte le
    cookie de session SameSite=Strict (un renvoi HTTP depuis le retour de l'IdP compterait comme venant de l'IdP)."""
    from html import escape

    from fastapi.responses import HTMLResponse

    meta = f'<meta http-equiv="refresh" content="0;url={escape(lien)}">' if rafraichir else ""
    return HTMLResponse(
        f'<!doctype html><html><head><meta charset="utf-8">{meta}<title>{escape(titre)}</title></head>'
        f'<body><p>{escape(texte)}</p><p><a href="{escape(lien)}">tableau</a></p></body></html>',
        status_code=statut, headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"})


def _installer_oidc(app: FastAPI, garde: Garde) -> None:
    from fastapi.responses import RedirectResponse

    from tableau.constats import texte_erreur
    from tableau.oidc import ErreurOIDC, DUREE_DEMANDE, utilisateur_pour

    fournisseur = garde.oidc

    def redirection(request: Request) -> str:
        return str(request.url_for("connexion_oidc_retour"))

    @app.get("/connexion/oidc")
    def connexion_oidc(request: Request, retour: str | None = None):
        """Part vers le fournisseur d'identité ; `retour` : chemin local où revenir (défaut : l'éditeur)."""
        try:
            url, demande = fournisseur.demarrer(redirection(request), retour)
        except ErreurOIDC as exc:
            journal.warning("connexion OIDC impossible : %s", exc)
            return _page("tableau", texte_erreur(exc), "/editeur/", 502)
        r = RedirectResponse(url, status_code=302, headers={"Cache-Control": "no-store"})
        r.set_cookie(COOKIE_OIDC, demande.state, max_age=int(DUREE_DEMANDE), path="/connexion/oidc",
                     httponly=True, samesite="lax", secure=garde.securise(request))
        return r

    @app.get("/connexion/oidc/retour", name="connexion_oidc_retour")
    def connexion_oidc_retour(request: Request, state: str | None = None, code: str | None = None,
                              error: str | None = None):
        """Retour du fournisseur : `state` vérifié (usage unique, même navigateur), code échangé (PKCE), jeton
        d'identité validé, utilisateur local retrouvé, session ouverte comme après un mot de passe."""
        from tableau.db.connexions import ouvrir

        adresse = request.client.host if request.client else None
        try:
            revendications, demande = fournisseur.terminer(state, code, request.cookies.get(COOKIE_OIDC), error)
            s = ouvrir_session(garde.fabrique, "oidc")
            try:
                u = utilisateur_pour(s, fournisseur.config, revendications)
                jeton, _ = ouvrir(s, u, garde.duree_session, adresse)
                identifiant = u.identifiant
                s.commit()
            finally:
                s.close()
        except ErreurOIDC as exc:
            journal.warning("connexion OIDC refusée depuis %s : %s", adresse, exc)
            r = _page("tableau", texte_erreur(exc), "/editeur/", 401)
            r.delete_cookie(COOKIE_OIDC, path="/connexion/oidc")
            return r
        journal.info("connexion OIDC : %s depuis %s", identifiant, adresse)
        r = _page("tableau", identifiant, demande.retour, 200, rafraichir=True)
        r.delete_cookie(COOKIE_OIDC, path="/connexion/oidc")
        duree = garde.duree_session or _duree_defaut()
        r.set_cookie(COOKIE, jeton, max_age=int(duree.total_seconds()), path="/", httponly=True,
                     samesite="strict", secure=garde.securise(request))
        return r


def _duree_defaut() -> timedelta:
    from tableau.db.connexions import DUREE_SESSION

    return DUREE_SESSION


__all__ = ["COOKIE", "COOKIE_OIDC", "ENTETE_CSRF", "Garde", "MODES", "installer"]
