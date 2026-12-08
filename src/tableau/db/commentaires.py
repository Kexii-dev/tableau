"""Commentaires de relecture, comme les commentaires d'EPLAN (« Kommentare », onglet Einfügen › Kommentar).

Un **commentaire** se pose sur une page sous trois formes : **texte** (une bulle à un point), **rectangle** ou
**polygone**. Il porte son **auteur** (initiales de l'utilisateur, ou auteur de l'annotation PDF importée), ses dates de
création et de modification (`Trace`), son **texte**, son **état de relecture** (les six d'EPLAN : aucun, en cours,
accepté, rejeté, annulé, terminé) et ses **réponses** (auteur, date, texte), ajoutées une à une.

Un commentaire n'est pas du schéma : il ne compte pas comme une modification (ni nuage de révision ni indice de page),
n'entre ni dans les instantanés, ni dans les macros, ni dans les rapports, et se pose aussi sur une page de rapport.
Il s'écrit sous le droit `projet.ecrire` et le verrou de sa page, et s'annule comme toute écriture de l'éditeur.

**Relecture par PDF** (les deux méthodes d'EPLAN, « Vorgehensweise ») : le projet est exporté en PDF, le relecteur
l'annote dans un lecteur PDF (Acrobat, Reader, Okular, Firefox…), puis `importer_pdf` reprend ses annotations comme
commentaires. Chaque page du PDF exporté par tableau porte l'identifiant de sa page (dictionnaire `/PieceInfo`,
entrée `/Tableau`, conforme PDF/A) ; à défaut (PDF d'un autre outil), les pages se suivent dans l'ordre du projet.
Sont lus : notes (`/Text`), zones de texte (`/FreeText`) → texte ; rectangles, ellipses, surlignages, soulignés,
barrés, traits et dessins à main levée → rectangle (leur boîte) ; polygones et polylignes → polygone ; une
annotation qui répond à une autre (`/IRT`) devient une réponse, ou l'état de relecture de celle-ci quand elle en
porte un (`/StateModel /Review` d'Acrobat). Une annotation déjà importée (même nom `/NM`, à défaut même page, boîte
et texte) est sautée : l'import **ajoute** ; avec `remplacer`, les commentaires importés d'un PDF auparavant sont
d'abord supprimés (« überschreiben » d'EPLAN).
"""

from __future__ import annotations

import hashlib
import io
import uuid
from typing import Any

from sqlalchemy.orm import Session

from tableau.constats import msg
from tableau.db.base import maintenant
from tableau.db.depot import ErreurDepot
from tableau.db.projets import Projet
from tableau.db.schemas import FORMES_COMMENTAIRE, STATUTS_COMMENTAIRE, Commentaire, Page

LONGUEUR_TEXTE = 4000
"""Caractères au plus du texte d'un commentaire ou d'une réponse."""
TAILLE_DEFAUT = (40.0, 20.0)
"""Rectangle posé sans taille (mm)."""
MM_PAR_POINT = 25.4 / 72
"""Le PDF exporté est à l'échelle 1 : un point PDF vaut 25,4 / 72 mm."""
CLE_PIECE = "/Tableau"
"""Entrée de `/PieceInfo` qui porte l'identifiant de la page dans un PDF exporté par tableau."""


def _auteur(session: Session) -> str:
    from tableau.db.acces import acces

    return acces(session).initiales or session.info["acteur"]


def _texte(valeur, vide_permis: bool = True) -> str:
    texte = str(valeur or "").strip()
    if len(texte) > LONGUEUR_TEXTE:
        raise ErreurDepot(msg("refus.commentaires.texte", n=LONGUEUR_TEXTE))
    if not texte and not vide_permis:
        raise ErreurDepot(msg("refus.commentaires.texte_vide"))
    return texte


def _statut(valeur) -> str:
    statut = str(valeur or "aucun")
    if statut not in STATUTS_COMMENTAIRE:
        raise ErreurDepot(msg("refus.commentaires.statut", statut=statut, liste=", ".join(STATUTS_COMMENTAIRE)))
    return statut


def _nombre(valeur, nom: str) -> float:
    try:
        n = float(valeur)
    except (TypeError, ValueError):
        raise ErreurDepot(msg("refus.commentaires.nombre", nom=nom)) from None
    if n != n or n in (float("inf"), float("-inf")):
        raise ErreurDepot(msg("refus.commentaires.nombre", nom=nom))
    return round(n, 3)


def _sommets(points) -> list[list[float]]:
    if not isinstance(points, list | tuple):
        raise ErreurDepot(msg("refus.commentaires.polygone"))
    sommets = []
    for p in points:
        if not isinstance(p, list | tuple) or len(p) != 2:
            raise ErreurDepot(msg("refus.commentaires.polygone"))
        sommets.append([_nombre(p[0], "x"), _nombre(p[1], "y")])
    return sommets


def ajouter_commentaire(session: Session, page: Page, texte: str, x: float, y: float, forme: str = "texte",
                        largeur: float | None = None, hauteur: float | None = None, points=None,
                        statut: str = "aucun", auteur: str | None = None, origine: str | None = None,
                        cle_import: str | None = None) -> Commentaire:
    """Pose un commentaire sur `page`. `forme` : `texte` (au point `x`, `y`), `rectangle` (coin haut gauche, `largeur`
    × `hauteur`, 40 × 20 mm par défaut) ou `polygone` (premier sommet `x`, `y`, puis `points`, deux au moins).
    Le texte est exigé d'un commentaire texte ; un rectangle ou un polygone peut le recevoir après, comme EPLAN.
    L'auteur est l'utilisateur de la session (ses initiales), sauf `auteur` donné (import PDF)."""
    if forme not in FORMES_COMMENTAIRE:
        raise ErreurDepot(msg("refus.commentaires.forme", forme=forme, liste=", ".join(FORMES_COMMENTAIRE)))
    c = Commentaire(forme=forme, x=_nombre(x, "x"), y=_nombre(y, "y"), texte=_texte(texte, forme != "texte"),
                    statut=_statut(statut), auteur=(str(auteur).strip()[:120] if auteur else None) or _auteur(session),
                    reponses=[], origine=origine, cle_import=cle_import)
    if forme == "rectangle":
        c.largeur = _nombre(largeur if largeur is not None else TAILLE_DEFAUT[0], "largeur")
        c.hauteur = _nombre(hauteur if hauteur is not None else TAILLE_DEFAUT[1], "hauteur")
        if c.largeur <= 0 or c.hauteur <= 0:
            raise ErreurDepot(msg("refus.commentaires.taille"))
    elif forme == "polygone":
        c.points = _sommets(points or [])
        if len(c.points) < 2:
            raise ErreurDepot(msg("refus.commentaires.polygone"))
    page.commentaires.append(c)
    session.flush()
    return c


def modifier_commentaire(session: Session, c: Commentaire, texte: str | None = None, statut: str | None = None,
                         x: float | None = None, y: float | None = None, largeur: float | None = None,
                         hauteur: float | None = None, points=None) -> Commentaire:
    """Change le texte, l'état de relecture ou la place d'un commentaire (`None` : inchangé). L'auteur et les dates de
    création ne changent pas, comme dans les propriétés d'un commentaire d'EPLAN."""
    if texte is not None:
        c.texte = _texte(texte, c.forme != "texte")
    if statut is not None:
        c.statut = _statut(statut)
    if x is not None or y is not None:
        dx = _nombre(x, "x") - c.x if x is not None else 0.0
        dy = _nombre(y, "y") - c.y if y is not None else 0.0
        c.x, c.y = round(c.x + dx, 3), round(c.y + dy, 3)
        if c.points and points is None:  # un polygone déplacé emporte ses sommets
            c.points = [[round(p[0] + dx, 3), round(p[1] + dy, 3)] for p in c.points]
    if c.forme == "rectangle":
        if largeur is not None:
            c.largeur = _nombre(largeur, "largeur")
        if hauteur is not None:
            c.hauteur = _nombre(hauteur, "hauteur")
        if c.largeur <= 0 or c.hauteur <= 0:
            raise ErreurDepot(msg("refus.commentaires.taille"))
    if points is not None and c.forme == "polygone":
        sommets = _sommets(points)
        if len(sommets) < 2:
            raise ErreurDepot(msg("refus.commentaires.polygone"))
        c.points = sommets
    session.flush()
    return c


def repondre(session: Session, c: Commentaire, texte: str, auteur: str | None = None, le: str | None = None) -> Commentaire:
    """Ajoute une réponse (auteur, date et heure, texte) à la fin des réponses du commentaire."""
    reponse = {"auteur": (str(auteur).strip()[:120] if auteur else None) or _auteur(session),
               "le": le or maintenant().isoformat(timespec="seconds"), "texte": _texte(texte, False)}
    c.reponses = [*(c.reponses or []), reponse]
    session.flush()
    return c


def supprimer_commentaire(session: Session, c: Commentaire) -> None:
    c.page.commentaires.remove(c)
    session.flush()


def commentaires(session: Session, projet: Projet, page: Page | None = None, statut: str | None = None,
                 origine: str | None = None) -> list[Commentaire]:
    """Commentaires du projet (ou d'une page), dans l'ordre des pages puis de création ; filtrés par état de
    relecture ou par origine (`pdf`, `tableau`)."""
    from tableau.db.depot_schemas import pages

    liste = [page] if page is not None else pages(session, projet)  # lecture filtrée : pages lisibles seulement
    resultat = []
    for p in liste:
        for c in p.commentaires:
            if statut is not None and c.statut != statut:
                continue
            if origine is not None and (c.origine or "tableau") != origine:
                continue
            resultat.append(c)
    return resultat


def supprimer_commentaires(session: Session, projet: Projet, page: Page | None = None, statut: str | None = None,
                           origine: str | None = None) -> int:
    """Supprime d'un coup les commentaires du projet (ou d'une page, d'un état, d'une origine), comme « Kommentare
    löschen » d'EPLAN à la fin de la relecture. Rend le nombre supprimé."""
    liste = commentaires(session, projet, page, statut, origine)
    for c in liste:
        c.page.commentaires.remove(c)
    session.flush()
    return len(liste)


def en_dict(c: Commentaire) -> dict[str, Any]:
    from tableau.db.depot_schemas import nom_page

    return {"id": str(c.id), "page": str(c.page_id), "page_nom": nom_page(c.page), "forme": c.forme, "x": c.x, "y": c.y,
            "largeur": c.largeur, "hauteur": c.hauteur, "points": c.points, "texte": c.texte, "auteur": c.auteur,
            "statut": c.statut, "reponses": list(c.reponses or []), "origine": c.origine or "tableau",
            "cree_le": c.cree_le.isoformat(timespec="seconds") if c.cree_le else None,
            "modifie_le": c.modifie_le.isoformat(timespec="seconds") if c.modifie_le else None}


# --- PDF ---------------------------------------------------------------------------------------------------------


def marquer_page_pdf(page_pdf, page_id: uuid.UUID) -> None:
    """Écrit l'identifiant de la page du projet dans la page du PDF exporté (`/PieceInfo /Tableau /Private /Page`),
    pour que l'import des annotations la retrouve même si l'ordre des pages a changé depuis."""
    from pypdf.generic import DictionaryObject, NameObject, TextStringObject

    date = maintenant().strftime("D:%Y%m%d%H%M%SZ")
    donnees = DictionaryObject({NameObject("/LastModified"): TextStringObject(date),
                                NameObject("/Private"): DictionaryObject({NameObject("/Page"): TextStringObject(str(page_id))})})
    info = page_pdf.get("/PieceInfo")
    info = info.get_object() if info is not None else DictionaryObject()
    info[NameObject(CLE_PIECE)] = donnees
    page_pdf[NameObject("/PieceInfo")] = info


def _page_marquee(page_pdf) -> str | None:
    try:
        return str(page_pdf["/PieceInfo"].get_object()[CLE_PIECE].get_object()["/Private"].get_object()["/Page"])
    except (KeyError, TypeError, AttributeError):
        return None


_STATUTS_PDF = {"accepted": "accepte", "rejected": "rejete", "cancelled": "annule", "completed": "termine",
                "none": "aucun"}
_RECTANGLES = {"/Square", "/Circle", "/Highlight", "/Underline", "/StrikeOut", "/Squiggly", "/Ink", "/Line", "/Caret",
               "/Stamp"}
_TEXTES = {"/Text", "/FreeText"}
_POLYGONES = {"/Polygon", "/PolyLine"}


def _texte_pdf(a, cle: str) -> str:
    v = a.get(cle)
    return str(v).replace("\r\n", "\n").replace("\r", "\n").strip() if v is not None else ""


def lire_annotations(donnees: bytes) -> list[dict[str, Any]]:
    """Annotations d'un PDF relu : une entrée par commentaire, avec ses réponses et son état de relecture.

    Entrée : `rang` (page du PDF, depuis 0), `page_id` (identifiant écrit par l'export de tableau, sinon `None`),
    `forme`, `x`, `y`, `largeur`, `hauteur`, `points` (mm, origine en haut à gauche), `texte`, `auteur`, `statut`,
    `reponses`, `cle`."""
    try:
        import pypdf
    except ImportError:  # pragma: no cover - extra « pdf »
        raise ErreurDepot(msg("refus.commentaires.pdf_extra")) from None
    try:
        lecteur = pypdf.PdfReader(io.BytesIO(donnees))
        pages_pdf = list(lecteur.pages)
    except Exception as exc:  # PDF illisible : toute erreur de pypdf
        raise ErreurDepot(msg("refus.commentaires.pdf_illisible", erreur=str(exc)[:200])) from None
    trouves: list[dict[str, Any]] = []
    par_ref: dict[tuple[int, int], dict[str, Any]] = {}
    reponses: list[tuple[Any, Any]] = []
    for rang, pp in enumerate(pages_pdf):
        boite = pp.mediabox
        gauche, haut = float(boite.left), float(boite.top)

        def mm(x: float, y: float) -> tuple[float, float]:
            return round((float(x) - gauche) * MM_PAR_POINT, 2), round((haut - float(y)) * MM_PAR_POINT, 2)

        page_id = _page_marquee(pp)
        for ref in pp.get("/Annots") or []:
            try:
                a = ref.get_object()
                sorte = str(a.get("/Subtype"))
            except Exception:  # annotation abîmée : ignorée
                continue
            if "/IRT" in a and str(a.get("/RT", "/R")) != "/Group":
                reponses.append((a, a.raw_get("/IRT")))
                continue
            if sorte not in _TEXTES | _RECTANGLES | _POLYGONES:
                continue  # liens, champs de formulaire, fenêtres « Popup »…
            rect = [float(v) for v in a.get("/Rect", [0, 0, 0, 0])]
            x0, y0 = mm(min(rect[0], rect[2]), max(rect[1], rect[3]))
            x1, y1 = mm(max(rect[0], rect[2]), min(rect[1], rect[3]))
            e: dict[str, Any] = {"rang": rang, "page_id": page_id, "texte": _texte_pdf(a, "/Contents"),
                                 "auteur": _texte_pdf(a, "/T"), "statut": "aucun", "reponses": [],
                                 "largeur": None, "hauteur": None, "points": None}
            sommets = [float(v) for v in a.get("/Vertices", [])] if sorte in _POLYGONES else []
            if len(sommets) >= 6:
                pts = [mm(sommets[i], sommets[i + 1]) for i in range(0, len(sommets) - 1, 2)]
                e.update(forme="polygone", x=pts[0][0], y=pts[0][1], points=[list(p) for p in pts[1:]])
            elif sorte in _TEXTES:
                e.update(forme="texte", x=x0, y=y0)
            else:
                e.update(forme="rectangle", x=x0, y=y0, largeur=max(round(x1 - x0, 2), 1.0),
                         hauteur=max(round(y1 - y0, 2), 1.0))
            nom = _texte_pdf(a, "/NM")
            e["cle"] = ("nm:" + nom if nom else "h:" + hashlib.sha1(
                f"{rang}|{sorte}|{[round(v, 1) for v in rect]}|{e['texte']}".encode()).hexdigest())[:200]
            trouves.append(e)
            if hasattr(ref, "idnum"):
                par_ref[(ref.idnum, ref.generation)] = e
    for a, irt in reponses:
        parent = par_ref.get((irt.idnum, irt.generation)) if hasattr(irt, "idnum") else None
        if parent is None:
            continue
        if str(a.get("/StateModel", "")).lstrip("/") == "Review" and a.get("/State") is not None:  # chaîne (ISO 32000)
            parent["statut"] = _STATUTS_PDF.get(str(a["/State"]).lstrip("/").lower(), parent["statut"])
            continue
        texte = _texte_pdf(a, "/Contents")
        if texte:
            parent["reponses"].append({"auteur": _texte_pdf(a, "/T") or "?", "le": _date_pdf(a.get("/M")), "texte": texte})
    return trouves


def _date_pdf(valeur) -> str:
    """Date PDF (`D:20261208143000+01'00'`) en ISO ; à défaut, maintenant."""
    texte = str(valeur or "")
    if texte.startswith("D:") and len(texte) >= 16 and texte[2:16].isdigit():
        t = texte[2:16]
        return f"{t[0:4]}-{t[4:6]}-{t[6:8]}T{t[8:10]}:{t[10:12]}:{t[12:14]}"
    return maintenant().isoformat(timespec="seconds")


def importer_pdf(session: Session, projet: Projet, donnees: bytes, remplacer: bool = False) -> dict[str, Any]:
    """Reprend les annotations d'un PDF relu comme commentaires du projet (« Kommentare importieren » d'EPLAN).

    Une page du PDF exporté par tableau désigne sa page par son identifiant ; sinon (ou si cette page n'existe plus),
    la page de même rang dans l'ordre du projet. Rend `{"importes", "sautes", "hors_projet", "supprimes"}` : sautés,
    les commentaires déjà importés ; hors projet, ceux d'une page du PDF sans page correspondante."""
    from tableau.db.depot_schemas import pages

    annotations = lire_annotations(donnees)
    liste = pages(session, projet)
    par_id = {str(p.id): p for p in liste}
    supprimes = supprimer_commentaires(session, projet, origine="pdf") if remplacer else 0
    deja = {c.cle_import for p in liste for c in p.commentaires if c.cle_import}
    importes = sautes = hors = 0
    for e in annotations:
        page = par_id.get(e["page_id"] or "") or (liste[e["rang"]] if e["rang"] < len(liste) else None)
        if page is None:
            hors += 1
            continue
        if e["cle"] in deja:
            sautes += 1
            continue
        c = ajouter_commentaire(session, page, e["texte"], e["x"], e["y"], e["forme"], e["largeur"], e["hauteur"],
                                e["points"], e["statut"], e["auteur"] or None, origine="pdf", cle_import=e["cle"])
        c.reponses = [{**r, "texte": _texte(r["texte"])} for r in e["reponses"]]
        deja.add(e["cle"])
        importes += 1
    session.flush()
    return {"importes": importes, "sautes": sautes, "hors_projet": hors, "supprimes": supprimes}


def commentaire_par_id(session: Session, ident: str) -> Commentaire:
    try:
        c = session.get(Commentaire, uuid.UUID(str(ident)))
    except ValueError:
        c = None
    if c is None:
        raise ErreurDepot(msg("refus.commentaires.inconnu", ident=ident))
    return c


__all__ = [
    "ajouter_commentaire", "commentaire_par_id", "commentaires", "en_dict", "importer_pdf", "lire_annotations",
    "marquer_page_pdf", "modifier_commentaire", "repondre", "supprimer_commentaire", "supprimer_commentaires",
]
