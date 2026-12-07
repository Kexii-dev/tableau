"""Connexion par un fournisseur d'identité OpenID Connect (code flow avec PKCE), en plus du mot de passe.

EPLAN s'appuie sur l'identité Windows du poste (domaine, annuaire). Une application web se branche, elle, sur
un **fournisseur d'identité** (IdP : Keycloak, Authentik, Entra ID, Google…) qui connaît déjà les comptes de
l'entreprise : l'utilisateur s'y authentifie, l'IdP renvoie au serveur un **jeton d'identité** signé, et le
serveur ouvre une session comme après un mot de passe (`tableau.db.connexions`).

* **Configuration au lancement** (`tableau api --oidc-emetteur … --oidc-client …`) : émetteur, identifiant de
  client, et **secret lu dans une variable d'environnement** (`TABLEAU_OIDC_SECRET` par défaut), jamais en
  base, jamais au journal, jamais en argument de commande (visible dans la liste des processus).
* **Découverte** : `<émetteur>/.well-known/openid-configuration` donne les adresses d'autorisation, de jeton
  et des clés (JWKS) ; son `issuer` doit être exactement l'émetteur configuré. HTTPS exigé, sauf pour un
  émetteur local (`localhost`, essais).
* **Code flow avec PKCE** : `state` (anti-rejeu, lié au navigateur par un cookie), `nonce` (lié au jeton),
  `code_verifier` S256 ; tous aléatoires (`secrets`), à usage unique, valables `DUREE_DEMANDE`.
* **Validation du jeton d'identité** avec PyJWT (MIT) et `cryptography` : signature par une clé du JWKS
  (algorithmes asymétriques seulement, jamais `none` ni HS*), `iss`, `aud` (et `azp` si plusieurs publics),
  `exp`, `iat`, `nonce` ; une clé inconnue fait relire le JWKS une fois (rotation des clés).
* **Correspondance** vers un utilisateur local : par le couple (`iss`, `sub`) enregistré sur l'utilisateur à sa
  première connexion OIDC (OIDC Core § 5.7) ; cette première fois, par identifiant (revendication
  `preferred_username` par défaut) ou par courriel (`email`, seulement si `email_verified`), et un utilisateur déjà
  lié à un autre compte du fournisseur est refusé. Un utilisateur inconnu est refusé, sauf
  création explicitement activée (`--oidc-creer`) : il naît alors **sans rôle**. Un utilisateur désactivé
  est refusé.

LDAP n'est pas branché directement : placer un IdP OIDC devant l'annuaire (Keycloak fédère LDAP et Active
Directory), voir le README.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from tableau.constats import msg

VARIABLE_SECRET = "TABLEAU_OIDC_SECRET"
DUREE_DEMANDE = 600.0
"""Secondes entre le départ vers l'IdP et le retour (au-delà, la demande est oubliée)."""
MAX_DEMANDES = 1000
"""Demandes en attente gardées au plus (`GET /connexion/oidc` est ouvert sans authentification) : au-delà, les plus
anciennes sont oubliées (leur retour sera refusé, il suffit de recommencer la connexion)."""
TOLERANCE = 60
"""Secondes de décalage d'horloge tolérées sur `exp` et `iat`."""
ALGORITHMES = ("RS256", "RS384", "RS512", "PS256", "PS384", "PS512", "ES256", "ES384", "ES512", "EdDSA")
CORRESPONDANCES = ("identifiant", "courriel")


class ErreurOIDC(Exception):
    """Connexion OIDC refusée (message par gabarit, sans secret ni jeton)."""


@dataclass(frozen=True)
class ConfigOIDC:
    emetteur: str
    client: str
    secret: str | None = field(default=None, repr=False)
    """Secret du client (client confidentiel) ; vide : client public (PKCE seul)."""
    redirection: str | None = None
    """Adresse de retour déclarée chez l'IdP ; vide : `<adresse du serveur>/connexion/oidc/retour`."""
    portees: str = "openid profile email"
    correspondance: str = "identifiant"
    revendication: str = "preferred_username"
    creer: bool = False
    nom: str = "OpenID Connect"
    """Libellé du bouton de connexion de l'éditeur."""

    def __post_init__(self) -> None:
        if self.correspondance not in CORRESPONDANCES:
            raise ValueError(f"correspondance OIDC inconnue : {self.correspondance!r} ({', '.join(CORRESPONDANCES)})")
        if "openid" not in self.portees.split():
            raise ValueError("les portées OIDC doivent contenir « openid »")
        if not self.emetteur or not self.client:
            raise ValueError("OIDC : émetteur et client requis")
        _verifier_adresse(self.emetteur)

    @classmethod
    def depuis_environnement(cls, emetteur: str, client: str, variable_secret: str = VARIABLE_SECRET,
                             **options: Any) -> ConfigOIDC:
        """Le secret vient de la variable d'environnement `variable_secret` (vide : client public)."""
        return cls(emetteur=emetteur.rstrip("/"), client=client, secret=os.environ.get(variable_secret) or None,
                   **{k: v for k, v in options.items() if v is not None})


def _verifier_adresse(url: str) -> None:
    p = urllib.parse.urlparse(url)
    local = p.hostname in ("localhost", "127.0.0.1", "::1") or (p.hostname or "").endswith(".localhost")
    if p.scheme != "https" and not (p.scheme == "http" and local):
        raise ValueError(f"OIDC : adresse HTTPS exigée (sauf hôte local) : {url}")


class Transport:
    """Accès HTTP au fournisseur (bibliothèque standard) ; remplacé par un faux dans les tests."""

    def __init__(self, delai: float = 10.0) -> None:
        self.delai = delai

    def obtenir(self, url: str) -> dict[str, Any]:
        _verifier_adresse(url)
        req = urllib.request.Request(url, headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=self.delai) as r:  # noqa: S310 (adresse vérifiée)
            return json.loads(r.read().decode("utf-8"))

    def poster(self, url: str, donnees: dict[str, str], auth: tuple[str, str] | None = None) -> dict[str, Any]:
        _verifier_adresse(url)
        entetes = {"Accept": "application/json", "Content-Type": "application/x-www-form-urlencoded"}
        if auth is not None:
            brut = f"{urllib.parse.quote(auth[0], safe='')}:{urllib.parse.quote(auth[1], safe='')}"
            entetes["Authorization"] = "Basic " + base64.b64encode(brut.encode()).decode("ascii")
        req = urllib.request.Request(url, data=urllib.parse.urlencode(donnees).encode(), headers=entetes, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=self.delai) as r:  # noqa: S310 (adresse vérifiée)
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:  # l'IdP refuse le code : son corps d'erreur, sans plus
            try:
                return json.loads(exc.read().decode("utf-8")) | {"_statut": exc.code}
            except ValueError:
                return {"error": f"http_{exc.code}"}


@dataclass
class Demande:
    """Départ vers l'IdP, gardé côté serveur jusqu'au retour (usage unique)."""

    state: str
    nonce: str
    verificateur: str
    redirection: str
    retour: str
    cree_le: float


def _b64url(octets: bytes) -> str:
    return base64.urlsafe_b64encode(octets).rstrip(b"=").decode("ascii")


def defi_pkce(verificateur: str) -> str:
    return _b64url(hashlib.sha256(verificateur.encode("ascii")).digest())


def retour_sur(retour: str | None) -> str:
    """Chemin local où revenir après la connexion ; tout le reste (autre site, `//hôte`) ramène à l'éditeur."""
    if not retour or not retour.startswith("/") or retour.startswith("//") or "\\" in retour \
            or any(ord(c) < 32 for c in retour):
        return "/editeur/"
    return retour


class FournisseurOIDC:
    """Fournisseur configuré : découverte, départ, retour et validation du jeton d'identité."""

    def __init__(self, config: ConfigOIDC, transport: Transport | None = None,
                 horloge: Callable[[], float] = time.time) -> None:
        self.config = config
        self.transport = transport or Transport()
        self.horloge = horloge
        self._decouverte: dict[str, Any] | None = None
        self._jwks: dict[str, Any] | None = None
        self._demandes: dict[str, Demande] = {}
        self._nonces: dict[str, float] = {}
        self._verrou = threading.Lock()

    # --- découverte et clés --------------------------------------------------------------------

    def decouverte(self) -> dict[str, Any]:
        if self._decouverte is None:
            try:
                d = self.transport.obtenir(self.config.emetteur + "/.well-known/openid-configuration")
            except (OSError, ValueError) as exc:
                raise ErreurOIDC(msg("connexion.oidc.decouverte", erreur=type(exc).__name__)) from exc
            if d.get("issuer") != self.config.emetteur:
                raise ErreurOIDC(msg("connexion.oidc.emetteur_different", attendu=self.config.emetteur,
                                     lu=str(d.get("issuer"))))
            for cle in ("authorization_endpoint", "token_endpoint", "jwks_uri"):
                if not d.get(cle):
                    raise ErreurOIDC(msg("connexion.oidc.decouverte_incomplete", cle=cle))
                try:
                    _verifier_adresse(d[cle])
                except ValueError as exc:
                    raise ErreurOIDC(msg("connexion.oidc.decouverte_incomplete", cle=cle)) from exc
            self._decouverte = d
        return self._decouverte

    def _algorithmes(self) -> list[str]:
        annonces = self.decouverte().get("id_token_signing_alg_values_supported") or ["RS256"]
        return [a for a in annonces if a in ALGORITHMES]

    def _cle(self, kid: str | None, alg: str):
        import jwt

        for relire in (False, True):
            if self._jwks is None or relire:
                try:
                    self._jwks = self.transport.obtenir(self.decouverte()["jwks_uri"])
                except (OSError, ValueError) as exc:
                    raise ErreurOIDC(msg("connexion.oidc.jwks", erreur=type(exc).__name__)) from exc
            cles = [k for k in self._jwks.get("keys", []) if k.get("use", "sig") == "sig"]
            choisies = [k for k in cles if k.get("kid") == kid] if kid else cles
            if len(choisies) == 1:
                try:
                    return jwt.PyJWK(choisies[0], algorithm=alg).key
                except (jwt.PyJWKError, jwt.InvalidKeyError, ValueError) as exc:
                    raise ErreurOIDC(msg("connexion.oidc.cle_inconnue")) from exc
        raise ErreurOIDC(msg("connexion.oidc.cle_inconnue"))

    # --- départ et retour ----------------------------------------------------------------------

    def _oublier_perimes(self, t: float) -> None:
        """Oublie les demandes périmées et, au-delà de `MAX_DEMANDES - 1`, les plus anciennes (place pour une
        nouvelle). Le dictionnaire garde l'ordre de création : on s'arrête à la première demande à garder."""
        while self._demandes:
            state, d = next(iter(self._demandes.items()))
            if t - d.cree_le <= DUREE_DEMANDE and len(self._demandes) < MAX_DEMANDES:
                break
            del self._demandes[state]
        for n in [n for n, exp in self._nonces.items() if exp < t]:
            del self._nonces[n]

    def demarrer(self, redirection: str, retour: str | None = None) -> tuple[str, Demande]:
        """Adresse d'autorisation de l'IdP et demande gardée (son `state` va dans un cookie du navigateur)."""
        d = Demande(state=secrets.token_urlsafe(32), nonce=secrets.token_urlsafe(32),
                    verificateur=secrets.token_urlsafe(64), redirection=self.config.redirection or redirection,
                    retour=retour_sur(retour), cree_le=self.horloge())
        point = self.decouverte()["authorization_endpoint"]
        with self._verrou:
            self._oublier_perimes(d.cree_le)
            self._demandes[d.state] = d
        parametres = {"response_type": "code", "client_id": self.config.client, "redirect_uri": d.redirection,
                      "scope": self.config.portees, "state": d.state, "nonce": d.nonce,
                      "code_challenge": defi_pkce(d.verificateur), "code_challenge_method": "S256"}
        separateur = "&" if urllib.parse.urlparse(point).query else "?"
        return point + separateur + urllib.parse.urlencode(parametres), d

    def terminer(self, state: str | None, code: str | None, cookie: str | None,
                 erreur: str | None = None) -> tuple[dict[str, Any], Demande]:
        """Retour de l'IdP : vérifie `state` (connu, non périmé, celui du cookie de ce navigateur), échange le
        code contre les jetons (avec le vérificateur PKCE) et valide le jeton d'identité. Rend ses revendications."""
        if not state:
            raise ErreurOIDC(msg("connexion.oidc.state_absent"))
        with self._verrou:
            t = self.horloge()
            self._oublier_perimes(t)
            d = self._demandes.pop(state, None)  # usage unique : un retour rejoué ne trouve plus rien
        if d is None:
            raise ErreurOIDC(msg("connexion.oidc.state_inconnu"))
        if not cookie or not secrets.compare_digest(cookie, state):
            raise ErreurOIDC(msg("connexion.oidc.state_navigateur"))
        if erreur:
            raise ErreurOIDC(msg("connexion.oidc.refus_fournisseur", erreur=erreur[:80]))
        if not code:
            raise ErreurOIDC(msg("connexion.oidc.code_absent"))
        donnees = {"grant_type": "authorization_code", "code": code, "redirect_uri": d.redirection,
                   "code_verifier": d.verificateur, "client_id": self.config.client}
        auth = (self.config.client, self.config.secret) if self.config.secret else None
        try:
            reponse = self.transport.poster(self.decouverte()["token_endpoint"], donnees, auth)
        except (OSError, ValueError) as exc:
            raise ErreurOIDC(msg("connexion.oidc.jeton_indisponible", erreur=type(exc).__name__)) from exc
        if "error" in reponse or not isinstance(reponse.get("id_token"), str):
            raise ErreurOIDC(msg("connexion.oidc.refus_fournisseur", erreur=str(reponse.get("error", "id_token"))[:80]))
        return self.valider_jeton(reponse["id_token"], d.nonce), d

    def valider_jeton(self, jeton: str, nonce: str) -> dict[str, Any]:
        import jwt

        try:
            en_tete = jwt.get_unverified_header(jeton)
        except jwt.InvalidTokenError as exc:
            raise ErreurOIDC(msg("connexion.oidc.jeton_illisible")) from exc
        alg = en_tete.get("alg")
        if alg not in self._algorithmes():
            raise ErreurOIDC(msg("connexion.oidc.algorithme", alg=str(alg)))
        cle = self._cle(en_tete.get("kid"), alg)
        try:
            revendications = jwt.decode(
                jeton, key=cle, algorithms=[alg], audience=self.config.client, issuer=self.config.emetteur,
                leeway=TOLERANCE, options={"require": ["exp", "iat", "iss", "aud", "sub"]},
            )
        except jwt.ExpiredSignatureError as exc:
            raise ErreurOIDC(msg("connexion.oidc.expire")) from exc
        except jwt.InvalidAudienceError as exc:
            raise ErreurOIDC(msg("connexion.oidc.public")) from exc
        except jwt.InvalidIssuerError as exc:
            raise ErreurOIDC(msg("connexion.oidc.emetteur")) from exc
        except jwt.InvalidSignatureError as exc:
            raise ErreurOIDC(msg("connexion.oidc.signature")) from exc
        except jwt.InvalidTokenError as exc:
            raise ErreurOIDC(msg("connexion.oidc.jeton_invalide", erreur=type(exc).__name__)) from exc
        public = revendications["aud"]
        if isinstance(public, list) and len(public) > 1 and revendications.get("azp") != self.config.client:
            raise ErreurOIDC(msg("connexion.oidc.public"))
        if not isinstance(revendications.get("nonce"), str) or \
                not secrets.compare_digest(revendications["nonce"], nonce):
            raise ErreurOIDC(msg("connexion.oidc.nonce"))
        with self._verrou:
            if revendications["nonce"] in self._nonces:
                raise ErreurOIDC(msg("connexion.oidc.nonce"))
            self._nonces[revendications["nonce"]] = float(revendications["exp"]) + TOLERANCE
        return revendications


# --- correspondance vers un utilisateur local ----------------------------------------------------


def utilisateur_pour(session, config: ConfigOIDC, revendications: dict[str, Any]):
    """Utilisateur local du jeton ; créé sans rôle si la création est activée, sinon refus. Un utilisateur
    désactivé est refusé.

    OIDC Core § 5.7 : seul le couple (`iss`, `sub`) identifie durablement un compte du fournisseur ;
    `preferred_username` ou `email` peuvent changer ou être réattribués. L'utilisateur est donc d'abord cherché par
    ce couple. À défaut (première connexion OIDC), il est retrouvé par identifiant ou par courriel vérifié, puis
    **lié** à (`iss`, `sub`) ; un utilisateur déjà lié à un autre compte du fournisseur est refusé, même si son
    identifiant ou son courriel correspond."""
    from sqlalchemy import func, select

    from tableau.db.modeles import Utilisateur

    emetteur, sujet = revendications.get("iss"), revendications.get("sub")
    if not isinstance(emetteur, str) or not emetteur or not isinstance(sujet, str) or not sujet:
        raise ErreurOIDC(msg("connexion.oidc.revendication", revendication="sub"))
    courriel = revendications.get("email") if revendications.get("email_verified") is True else None
    if config.correspondance == "courriel" and not courriel:  # exigé à chaque connexion, liée ou non
        raise ErreurOIDC(msg("connexion.oidc.courriel_non_verifie"))
    u = session.scalar(select(Utilisateur).where(Utilisateur.oidc_emetteur == emetteur,
                                                 Utilisateur.oidc_sujet == sujet))
    if u is not None:
        if not u.actif:
            raise ErreurOIDC(msg("connexion.oidc.desactive", identifiant=u.identifiant))
        return u
    if config.correspondance == "courriel":
        trouves = list(session.scalars(select(Utilisateur).where(func.lower(Utilisateur.courriel) == courriel.lower())))
        if len(trouves) > 1:
            raise ErreurOIDC(msg("connexion.oidc.courriel_ambigu", courriel=courriel))
        u = trouves[0] if trouves else None
        identifiant = str(revendications.get(config.revendication) or courriel)
    else:
        valeur = revendications.get(config.revendication)
        if not isinstance(valeur, str) or not valeur.strip():
            raise ErreurOIDC(msg("connexion.oidc.revendication", revendication=config.revendication))
        identifiant = valeur.strip()
        u = session.scalar(select(Utilisateur).where(Utilisateur.identifiant == identifiant))
    if u is None:
        if not config.creer:
            raise ErreurOIDC(msg("connexion.oidc.inconnu", identifiant=identifiant))
        if session.scalar(select(Utilisateur).where(Utilisateur.identifiant == identifiant)) is not None:
            raise ErreurOIDC(msg("connexion.oidc.inconnu", identifiant=identifiant))
        nom = revendications.get("name") or identifiant
        u = Utilisateur(identifiant=identifiant[:120], nom=str(nom)[:200], courriel=courriel,
                        oidc_emetteur=emetteur, oidc_sujet=sujet)
        session.info["ecritures_systeme"] = [u]  # création voulue par la configuration : hors droits, au journal
        session.add(u)
        session.flush()
        return u
    if u.oidc_sujet is not None or u.oidc_emetteur is not None:  # lié à un autre compte (autre sub ou autre iss)
        raise ErreurOIDC(msg("connexion.oidc.deja_lie", identifiant=u.identifiant))
    if not u.actif:
        raise ErreurOIDC(msg("connexion.oidc.desactive", identifiant=u.identifiant))
    u.oidc_emetteur, u.oidc_sujet = emetteur, sujet
    session.info["ecritures_systeme"] = [u]  # lien posé par le serveur à la première connexion : hors droits, au journal
    session.flush()
    return u


__all__ = [
    "ALGORITHMES", "ConfigOIDC", "Demande", "ErreurOIDC", "FournisseurOIDC", "Transport", "VARIABLE_SECRET",
    "defi_pkce", "retour_sur", "utilisateur_pour",
]
