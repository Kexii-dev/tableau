"""Authentification réseau : mots de passe, sessions de connexion, essais ratés.

EPLAN reconnaît l'utilisateur à son identité Windows (session du poste, domaine) : la gestion
des droits s'appuie sur cette connexion. Une application web n'a pas ce poste : **chaque requête
porte son utilisateur**, par un jeton de session obtenu à la connexion.

* **Mot de passe** : haché avec `hashlib.scrypt` (bibliothèque standard), sel aléatoire, paramètres
  rangés avec le hachage (`scrypt$n$r$p$sel$empreinte`, base64) pour pouvoir les durcir plus tard
  sans casser les anciens. Jamais en clair, jamais au journal (`Utilisateur.__journal_exclus__`).
* **Session** : jeton aléatoire (`secrets`), rendu une seule fois au client ; la base n'en garde que
  l'empreinte SHA-256, l'heure d'expiration et celle du dernier usage. Un utilisateur désactivé
  perd ses sessions à la requête suivante (refus 401).
* **Essais ratés** : limités par couple (identifiant, adresse du client) et par adresse, en mémoire
  du serveur, tables bornées (`LimiteurEssais`) : nul ne peut bloquer le compte d'un autre à distance. Le message
  d'échec est le même que l'identifiant existe ou non, et un hachage factice est calculé pour un
  identifiant inconnu (même durée de réponse).
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import threading
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from tableau.constats import msg
from tableau.db.base import maintenant
from tableau.db.depot import ErreurDepot
from tableau.db.modeles import SessionConnexion, Utilisateur

SCRYPT_N, SCRYPT_R, SCRYPT_P, SCRYPT_LONGUEUR = 2**14, 8, 1, 32
LONGUEUR_MINIMALE = 8
DUREE_SESSION = timedelta(hours=12)
INTERVALLE_USAGE = timedelta(minutes=1)
"""Le dernier usage n'est réécrit qu'au-delà de cet intervalle (pas une écriture par requête)."""
MESSAGE_ECHEC = "identifiant ou mot de passe incorrect"


class ErreurConnexion(ErreurDepot):
    """Connexion refusée ou mot de passe non conforme."""


# --- hachage ----------------------------------------------------------------------------


def _b64(octets: bytes) -> str:
    return base64.b64encode(octets).decode("ascii")


def _scrypt(mot_de_passe: str, sel: bytes, n: int, r: int, p: int, longueur: int) -> bytes:
    return hashlib.scrypt(mot_de_passe.encode("utf-8"), salt=sel, n=n, r=r, p=p, dklen=longueur,
                          maxmem=256 * n * r * p)


def hacher(mot_de_passe: str) -> str:
    sel = secrets.token_bytes(16)
    empreinte = _scrypt(mot_de_passe, sel, SCRYPT_N, SCRYPT_R, SCRYPT_P, SCRYPT_LONGUEUR)
    return f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${_b64(sel)}${_b64(empreinte)}"


def verifier_hachage(mot_de_passe: str, hachage: str | None) -> bool:
    """Compare en temps constant ; un hachage absent ou illisible ne vérifie rien."""
    try:
        algo, n, r, p, sel, attendu = (hachage or "").split("$")
        if algo != "scrypt":
            return False
        attendu_octets = base64.b64decode(attendu)
        calcule = _scrypt(mot_de_passe, base64.b64decode(sel), int(n), int(r), int(p), len(attendu_octets))
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(calcule, attendu_octets)


_FACTICE = hacher(secrets.token_urlsafe(12))


def definir_mot_de_passe(session: Session, utilisateur: Utilisateur, mot_de_passe: str) -> None:
    """Pose le hachage et ferme les sessions ouvertes de l'utilisateur (un changement de mot de
    passe déconnecte partout). Le droit `administration` est vérifié par le journal."""
    if len(mot_de_passe) < LONGUEUR_MINIMALE:
        raise ErreurConnexion(msg("refus.connexions.definir_mot_de_passe", valeur=LONGUEUR_MINIMALE))
    utilisateur.mot_de_passe = hacher(mot_de_passe)
    session.flush()
    session.execute(delete(SessionConnexion).where(SessionConnexion.utilisateur_id == utilisateur.id))


# --- essais ratés -----------------------------------------------------------------------


class LimiteurEssais:
    """Freine la force brute sans permettre de bloquer un compte à distance.

    Deux compteurs d'essais ratés sur `fenetre` secondes, en mémoire du serveur :

    * par couple (identifiant, adresse du client) : au plus `maximum` ; au-delà, cet identifiant est refusé
      **depuis cette adresse** seulement. Un inconnu qui rate cinq fois « dr » ne bloque que lui-même : dr se
      connecte toujours depuis son poste (bloquer par identifiant seul permettait de verrouiller l'administrateur
      à vie, cinq essais anonymes toutes les quinze minutes) ;
    * par adresse : au plus `maximum_adresse`, tous identifiants confondus (une adresse qui essaie beaucoup de
      comptes est freinée elle aussi). Une connexion réussie remet à zéro le couple, pas l'adresse (sinon un
      compte valable servirait à effacer le compteur entre deux séries d'essais).

    Le refus d'un essai bloqué intervient avant tout calcul de hachage : il ne révèle rien du mot de passe.
    Les deux tables sont **bornées** (`capacite` clés chacune) : pleines, elles oublient d'abord les essais sortis
    de la fenêtre, puis les clés les plus anciennes. Un redémarrage remet les compteurs à zéro. Derrière un proxy
    inverse, l'adresse est celle que transmet le proxy (`X-Forwarded-For`, lu par uvicorn)."""

    def __init__(self, maximum: int = 5, fenetre: float = 900.0, maximum_adresse: int = 20,
                 capacite: int = 10_000) -> None:
        from collections import OrderedDict

        self.maximum, self.fenetre, self.maximum_adresse, self.capacite = maximum, fenetre, maximum_adresse, capacite
        self._couples: OrderedDict[tuple[str, str], list[float]] = OrderedDict()
        self._adresses: OrderedDict[str, list[float]] = OrderedDict()
        self._verrou = threading.Lock()

    def _vivants(self, table, cle, t: float) -> list[float]:
        essais = [x for x in table.get(cle, ()) if t - x < self.fenetre]
        if essais:
            table[cle] = essais
        else:
            table.pop(cle, None)
        return essais

    def _ajouter(self, table, cle, t: float, borne: int) -> None:
        essais = [*self._vivants(table, cle, t), t][-borne:]  # au-delà de la borne, les plus anciens ne comptent plus
        table[cle] = essais
        table.move_to_end(cle)
        if len(table) > self.capacite:
            for vieille in [k for k, v in table.items() if not v or t - v[-1] >= self.fenetre]:
                del table[vieille]
            while len(table) > self.capacite:
                table.popitem(last=False)

    @staticmethod
    def _cle(identifiant: str, adresse: str | None) -> tuple[str, str]:
        return identifiant[:200].casefold(), adresse or ""

    def bloque(self, identifiant: str, adresse: str | None = None) -> bool:
        with self._verrou:
            t = time.monotonic()
            return (len(self._vivants(self._couples, self._cle(identifiant, adresse), t)) >= self.maximum
                    or len(self._vivants(self._adresses, adresse or "", t)) >= self.maximum_adresse)

    def echec(self, identifiant: str, adresse: str | None = None) -> None:
        with self._verrou:
            t = time.monotonic()
            self._ajouter(self._couples, self._cle(identifiant, adresse), t, self.maximum)
            self._ajouter(self._adresses, adresse or "", t, self.maximum_adresse)

    def reussite(self, identifiant: str, adresse: str | None = None) -> None:
        with self._verrou:
            self._couples.pop(self._cle(identifiant, adresse), None)


# --- sessions ---------------------------------------------------------------------------


def _empreinte(jeton: str) -> str:
    return hashlib.sha256(jeton.encode("utf-8")).hexdigest()


def _utc(t: datetime) -> datetime:
    return t if t.tzinfo else t.replace(tzinfo=maintenant().tzinfo)


def authentifier(session: Session, identifiant: str, mot_de_passe: str) -> Utilisateur | None:
    """L'utilisateur si l'identifiant, le mot de passe et l'état actif concordent ; sinon `None`,
    sans dire lequel des trois manque."""
    u = session.scalar(select(Utilisateur).where(Utilisateur.identifiant == identifiant))
    if u is None or not u.mot_de_passe:
        verifier_hachage(mot_de_passe, _FACTICE)
        return None
    if not verifier_hachage(mot_de_passe, u.mot_de_passe) or not u.actif:
        return None
    return u


def ouvrir(session: Session, utilisateur: Utilisateur, duree: timedelta | None = None,
           adresse: str | None = None) -> tuple[str, SessionConnexion]:
    """Ouvre une session : rend le jeton (à remettre au client, il n'est plus lisible ensuite)."""
    jeton = secrets.token_urlsafe(32)
    t = maintenant()
    sc = SessionConnexion(utilisateur_id=utilisateur.id, empreinte=_empreinte(jeton), cree_le=t,
                          expire_le=t + (duree or DUREE_SESSION), dernier_usage_le=t,
                          adresse=(adresse or None) and adresse[:100])
    session.add(sc)
    session.flush()
    return jeton, sc


def resoudre(session: Session, jeton: str | None) -> SessionConnexion | None:
    """Session vivante du jeton, utilisateur actif ; sinon `None` (une session expirée est effacée).
    Met à jour le dernier usage (au plus une fois par `INTERVALLE_USAGE`)."""
    if not jeton:
        return None
    sc = session.scalar(select(SessionConnexion).where(SessionConnexion.empreinte == _empreinte(jeton)))
    if sc is None:
        return None
    t = maintenant()
    if _utc(sc.expire_le) <= t:
        session.delete(sc)
        session.flush()
        return None
    if not sc.utilisateur.actif:
        return None
    if t - _utc(sc.dernier_usage_le) >= INTERVALLE_USAGE:
        sc.dernier_usage_le = t
        session.flush()
    return sc


def fermer(session: Session, jeton: str | None) -> bool:
    """Déconnexion : efface la session du jeton."""
    if not jeton:
        return False
    n = session.execute(delete(SessionConnexion).where(SessionConnexion.empreinte == _empreinte(jeton))).rowcount
    session.flush()
    return bool(n)


@dataclass(frozen=True, slots=True)
class Ouverte:
    id: str
    identifiant: str
    cree_le: datetime
    expire_le: datetime
    dernier_usage_le: datetime
    adresse: str | None
    expiree: bool


def sessions(session: Session, identifiant: str | None = None) -> list[Ouverte]:
    t = maintenant()
    requete = select(SessionConnexion).join(Utilisateur).order_by(Utilisateur.identifiant, SessionConnexion.cree_le)
    if identifiant:
        requete = requete.where(Utilisateur.identifiant == identifiant)
    return [Ouverte(str(sc.id), sc.utilisateur.identifiant, _utc(sc.cree_le), _utc(sc.expire_le),
                    _utc(sc.dernier_usage_le), sc.adresse, _utc(sc.expire_le) <= t)
            for sc in session.scalars(requete)]


def revoquer(session: Session, ident: str | None = None, identifiant: str | None = None,
             expirees: bool = False) -> int:
    """Ferme une session (par le début de son id), toutes celles d'un utilisateur, ou les
    expirées. Droit `administration` (la table est hors du journal : vérifié ici)."""
    from tableau.db.acces import verifier_droit

    verifier_droit(session, "administration", "révoquer des sessions")
    visees = []
    for o in sessions(session, identifiant):
        if (ident and o.id.startswith(ident)) or (identifiant and not ident) or (expirees and o.expiree):
            visees.append(o.id)
    if ident and len(visees) > 1:
        raise ErreurConnexion(msg("refus.connexions.revoquer", ident=ident, n=len(visees)))
    for x in visees:
        session.execute(delete(SessionConnexion).where(SessionConnexion.id == uuid.UUID(x)))
    session.flush()
    return len(visees)


__all__ = [
    "DUREE_SESSION", "ErreurConnexion", "LimiteurEssais", "MESSAGE_ECHEC", "Ouverte", "authentifier",
    "definir_mot_de_passe", "fermer", "hacher", "ouvrir", "resoudre", "revoquer", "sessions",
    "verifier_hachage",
]
