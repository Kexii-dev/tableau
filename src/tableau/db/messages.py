"""Gestion des messages d'un projet, comme la Meldungsverwaltung d'EPLAN.

Les contrôles (`tableau.db.controles`) sont **calculés** à la demande : un constat n'a pas
d'existence en base. EPLAN laisse pourtant marquer un message comme **traité** (« erledigt »),
avec un commentaire : il reste listé, mais ne compte plus. Même principe ici.

* Un **marquage** (`MessageTraite`) retient le constat par sa clé `(regle, objet, message)` ; la
  gravité n'en fait pas partie (un schéma de vérification qui la change ne rouvre rien).
* Au contrôle suivant, un constat de même clé **reste traité**. Un constat dont le message change
  (« repère présent 3 fois » au lieu de 2) est un **nouveau message** : il n'est plus traité.
* Un marquage dont le constat a disparu devient **sans objet** : il est listé comme tel et se
  purge par `nettoyer` (EPLAN efface de même les messages qui n'ont plus lieu d'être).
* Un message traité **ne bloque plus** : ni la validation d'une révision, ni le code retour de
  `tableau projet controler`.
* Un marquage a une **portée** : tous les schémas de vérification (`schema` vide, défaut) ou **ce
  schéma** seulement (le code du schéma suivi par le projet au marquage), comme EPLAN qui retient un
  message traité pour un schéma de vérification. Un marquage d'un autre schéma ne vaut pas : sous le
  schéma courant, le constat compte de nouveau ; il n'est pas pour autant sans objet (il revaut dès
  que le projet revient à son schéma) et `nettoyer` le laisse.

Un marquage est une écriture du projet comme une autre : entité tracée (l'acteur et la date sont
`modifie_par` et `modifie_le`), passée au journal, soumise au droit `projet.ecrire` et au verrou
du projet.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from sqlalchemy import ForeignKey, String, Text, UniqueConstraint, select
from sqlalchemy.orm import Mapped, Session, mapped_column, relationship

from tableau.constats import Constat, Gravite, deux_points, msg
from tableau.db.base import Base, Trace
from tableau.db.depot import ErreurDepot
from tableau.db.projets import Projet


class MessageTraite(Trace, Base):
    """Constat marqué comme traité, avec un commentaire facultatif.

    `objet` vaut `""` pour un constat sans objet (une clé unique ne retient pas un `NULL`)."""

    __tablename__ = "message_traite"
    __table_args__ = (UniqueConstraint("projet_id", "regle", "objet", "message", "schema", name="uq_message_traite"),)

    projet_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("projet.id", ondelete="CASCADE"))
    regle: Mapped[str] = mapped_column(String(120))
    objet: Mapped[str] = mapped_column(String(300), default="")
    message: Mapped[str] = mapped_column(Text)
    gravite: Mapped[str] = mapped_column(String(20))
    """Gravité du constat au moment du marquage (pour lister un marquage devenu sans objet)."""
    commentaire: Mapped[str | None] = mapped_column(Text)
    schema: Mapped[str] = mapped_column(String(60), default="")
    """Portée du marquage : `""` pour tous les schémas de vérification, sinon le code du seul schéma pour
    lequel le message est traité (EPLAN : un message se traite pour un schéma de vérification)."""

    projet: Mapped[Projet] = relationship()

    @property
    def cle(self) -> tuple[str, str, str]:
        return (self.regle, self.objet, self.message)

    @property
    def portee(self) -> str:
        """`tous` (tous les schémas de vérification) ou `schema` (le seul schéma `schema`)."""
        return "schema" if self.schema else "tous"

    def vaut_pour(self, schema: str | None) -> bool:
        """Le marquage vaut-il sous ce schéma de vérification ?"""
        return not self.schema or self.schema == (schema or "")

    def __str__(self) -> str:
        cible = f" [{self.objet}]" if self.objet else ""
        return f"{self.gravite}: {self.regle}{cible}{deux_points()}{self.message}"


def cle(c: Constat) -> tuple[str, str, str]:
    """Clé d'un constat : règle, objet, message (la gravité n'en fait pas partie)."""
    return (c.regle, c.objet or "", c.message)


@dataclass(frozen=True, slots=True)
class Message:
    """Constat du contrôle courant et son marquage éventuel."""

    numero: int
    constat: Constat
    marquage: MessageTraite | None = None

    @property
    def traite(self) -> bool:
        return self.marquage is not None

    @property
    def bloquant(self) -> bool:
        return self.constat.gravite is Gravite.ERREUR and not self.traite

    def __str__(self) -> str:
        texte = f"{self.numero:>3}. {self.constat.ligne()}"  # message dans la langue d'affichage (`LANGUE`)
        if self.marquage is not None:
            m = self.marquage
            texte += "  " + msg("cli.message.traite_par", par=m.modifie_par, le=f"{m.modifie_le:%Y-%m-%d}",
                                schema=msg("cli.message.schema_seulement", schema=m.schema) if m.schema else "",
                                commentaire=msg("cli.message.commentaire", texte=m.commentaire) if m.commentaire else "").texte()
        return texte


def schema_courant(projet: Projet, schema: str | None = None) -> str | None:
    """Code du schéma de vérification sous lequel les constats sont calculés : `schema` s'il est donné,
    sinon celui du projet (à défaut celui du standard) ; `None` sans schéma."""
    from tableau.db.controles import controles_du_projet

    return controles_du_projet(projet, schema)[0].code


def marquages(session: Session, projet: Projet, schema: str | None = None, tous: bool = True) -> list[MessageTraite]:
    """Marquages du projet ; `tous=False` : seulement ceux qui valent sous le schéma courant (ou `schema`)."""
    liste = list(session.scalars(
        select(MessageTraite).where(MessageTraite.projet_id == projet.id)
        .order_by(MessageTraite.regle, MessageTraite.objet, MessageTraite.message, MessageTraite.schema)
    ))
    from tableau.db.acces import lecture_partielle

    if lecture_partielle(session, projet.id):
        # Lecteur d'une partie du projet : seulement les marquages d'un constat qu'il voit (le texte d'un marquage
        # sur un objet caché le nommerait).
        from tableau.db.controles import controler_projet

        actuels = {cle(c) for c in controler_projet(session, projet)}
        liste = [m for m in liste if m.cle in actuels]
    if tous:
        return liste
    code = schema_courant(projet, schema)
    return [m for m in liste if m.vaut_pour(code)]


def messages(session: Session, projet: Projet, constats: list[Constat], schema: str | None = None) -> list[Message]:
    """Les constats numérotés (rang dans la liste), chacun avec son marquage s'il est traité sous le schéma
    courant (ou `schema`, celui qui a servi à calculer les constats). Un marquage propre au schéma passe
    avant un marquage pour tous les schémas."""
    par_cle: dict[tuple[str, str, str], MessageTraite] = {}
    for m in marquages(session, projet, schema, tous=False):
        if m.cle not in par_cle or m.schema:
            par_cle[m.cle] = m
    return [Message(i, c, par_cle.get(cle(c))) for i, c in enumerate(constats, 1)]


def non_traites(session: Session, projet: Projet, constats: list[Constat], schema: str | None = None) -> list[Constat]:
    """Les constats qui comptent encore (pour la validation d'une révision, le code retour…)."""
    return [m.constat for m in messages(session, projet, constats, schema) if not m.traite]


def sans_objet(session: Session, projet: Projet, constats: list[Constat], schema: str | None = None) -> list[MessageTraite]:
    """Marquages dont le constat n'est plus émis : ils n'ont plus lieu d'être. Seuls comptent ceux qui
    valent sous le schéma courant ; le marquage propre à un autre schéma attend que le projet y revienne."""
    from tableau.db.acces import lecture_partielle

    if lecture_partielle(session, projet.id):
        return []  # en partie seulement : un constat disparu peut n'être que caché
    actuels = {cle(c) for c in constats}
    return [m for m in marquages(session, projet, schema, tous=False) if m.cle not in actuels]


PORTEES = ("tous", "schema")
"""Portée d'un marquage : tous les schémas de vérification, ou le schéma courant du projet seulement."""


def traiter(session: Session, projet: Projet, constat: Constat, commentaire: str | None = None,
            portee: str = "tous", schema: str | None = None) -> MessageTraite:
    """Marque le constat comme traité (ou change le commentaire d'un marquage existant de même portée).

    `portee` : `tous` (défaut) pour tous les schémas de vérification, `schema` pour le seul schéma courant
    du projet (ou `schema`)."""
    from tableau.db.acces import verifier_droit
    from tableau.db.verrous import verifier_libre

    if portee not in PORTEES:
        raise ErreurDepot(msg("refus.messages.traiter", liste=' ou '.join(PORTEES), portee=portee))
    verifier_droit(session, "projet.ecrire", "marquer un message traité", projet)
    verifier_libre(session, projet)
    code = ""
    if portee == "schema":
        code = schema_courant(projet, schema) or ""
        if not code:
            raise ErreurDepot(msg("refus.messages.traiter.2"))
    commentaire = (commentaire or "").strip() or None
    regle, objet, message = cle(constat)
    m = session.scalar(select(MessageTraite).where(
        MessageTraite.projet_id == projet.id, MessageTraite.regle == regle,
        MessageTraite.objet == objet, MessageTraite.message == message, MessageTraite.schema == code,
    ))
    if m is None:
        m = MessageTraite(projet_id=projet.id, regle=regle, objet=objet, message=message,
                          gravite=constat.gravite.value, commentaire=commentaire, schema=code)
        session.add(m)
    else:
        m.gravite = constat.gravite.value
        if commentaire is not None:
            m.commentaire = commentaire
    session.flush()
    return m


def rouvrir(session: Session, marquage: MessageTraite) -> None:
    """Retire le marquage : le constat compte de nouveau."""
    from tableau.db.acces import verifier_droit
    from tableau.db.verrous import verifier_libre

    verifier_droit(session, "projet.ecrire", "rouvrir un message", marquage.projet)
    verifier_libre(session, marquage.projet)
    session.delete(marquage)
    session.flush()


def nettoyer(session: Session, projet: Projet, constats: list[Constat], schema: str | None = None) -> list[MessageTraite]:
    """Efface les marquages sans objet (sous le schéma courant) ; les renvoie."""
    from tableau.db.acces import verifier_droit
    from tableau.db.verrous import verifier_libre

    perimes = sans_objet(session, projet, constats, schema)
    if perimes:
        verifier_droit(session, "projet.ecrire", "nettoyer les messages", projet)
        verifier_libre(session, projet)
        for m in perimes:
            session.delete(m)
        session.flush()
    return perimes


def designer(liste: list, regle: str, objet: str | None = None, message: str | None = None) -> list:
    """Constats (ou marquages) désignés par la règle, l'objet (exact) et un extrait du message.

    `liste` contient des `Constat` ou des `MessageTraite` : les deux ont `regle`, `objet` et `message`."""
    trouves = [x for x in liste if x.regle == regle]
    if objet is not None:
        trouves = [x for x in trouves if (x.objet or "") == objet]
    if message:  # extrait du texte source, ou du message dans la langue d'affichage (`Constat.texte`)
        trouves = [x for x in trouves if message in x.message or (isinstance(x, Constat) and message in x.texte())]
    return trouves


def un_seul(trouves: list, quoi: str):
    """Le seul élément désigné, ou un refus qui dit comment lever l'ambiguïté."""
    if not trouves:
        raise ErreurDepot(msg("refus.messages.un_seul", quoi=quoi))
    if len(trouves) > 1:
        detail = " ; ".join(f"[{x.objet or '-'}] {x.message}" for x in trouves[:5])
        raise ErreurDepot(msg("refus.messages.un_seul.2", n=len(trouves), quoi=quoi, detail=detail))
    return trouves[0]


__all__ = [
    "Message", "MessageTraite", "PORTEES", "cle", "designer", "marquages", "messages", "nettoyer", "non_traites",
    "rouvrir", "sans_objet", "schema_courant", "traiter", "un_seul",
]
