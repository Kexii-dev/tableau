"""Boîtes noires (Black Box d'EPLAN) et points de connexion d'appareil (Geräteanschlusspunkte).

Une boîte noire représente sur une page une fonction d'un appareil qui n'a pas de symbole adapté
dans la bibliothèque (alimentation à nombreuses bornes, automate, routeur…). C'est un rectangle de
taille libre ; ses **points de connexion d'appareil**, posés sur ses bords, représentent les points
de connexion de la fonction et se relient par autoconnecting comme les ports d'un symbole.

- À la pose, un point est créé pour chaque point de connexion de la fonction (désignations tirées du
  modèle de fonctions de l'article), répartis sur un bord au pas de `pas` mm (multiple de la grille
  de 2,5 mm) ; la boîte est dimensionnée en conséquence.
- Une fonction sans point de connexion (appareil sans modèle de fonctions) reçoit des **points libres** :
  une désignation saisie crée le point de connexion correspondant sur la fonction (EPLAN le permet).
- **Désignations en double** (comme EPLAN) : un appareil peut porter plusieurs points de même désignation (deux
  « + », deux « PE » d'une alimentation). Ils restent distincts par leur rang dans la fonction (`ordre`) et leur
  identifiant ; tous s'affichent `-G1:+`. Une désignation déjà posée sur la boîte crée un nouveau point de même
  désignation ; le contrôle `appareil.point_double` le signale (P007004 d'EPLAN, réglable dans le schéma de
  vérification).
- **Boîte noire de plusieurs fonctions** (EPLAN : la boîte représente l'appareil ; ce qui est dedans prend son
  repère) : ses points de connexion d'appareil peuvent représenter les points d'autres fonctions de l'appareil
  (`fonction` de `ajouter_point_appareil`, `fonctions` de `poser_boite_noire`), et un symbole posé dans la boîte
  (`poser_symbole_dans_boite`) est une fonction de l'appareil de la boîte, ou d'un autre appareil qui s'y
  **imbrique** (`imbriquer` : `-H1` dans `-U1` devient `-U1-H1`, « Schachteln » d'EPLAN). Les symboles dont le
  point d'insertion est dans la boîte lui appartiennent : ils la suivent quand elle bouge, vont dans sa macro et
  partent avec elle (suppression avec le contenu). Un symbole sans repère reprend celui de son voisin de gauche, ou
  de la boîte (`poser_symbole_sans_repere`, « BMK-Übernahme »).
- Un point se mesure le long de son bord (`position` depuis le coin haut gauche) : il suit son bord
  quand la boîte change de taille.
- **Boîte d'automate** (SPS-Kasten d'EPLAN) : la boîte noire de la fonction `boite_automate` d'une carte
  d'automate. Ses points de connexion d'appareil représentent les **points de connexion automate** de la
  carte (ses autres fonctions, `depot_automates`), désignés par leur désignation (`I0`, `L+`) : tous à la
  pose, ou ceux de `designations` ; une désignation inconnue est refusée (pas de point libre).
- **Vue d'ensemble d'un appareil** (Übersichtsdarstellung d'EPLAN) : une boîte noire posée sur une page de
  type `vue_ensemble` représente l'appareil entier ; ses points représentent les points de **toutes** ses
  fonctions (bobine et contacts, broches d'une fiche : une par broche), désignés par leur marquage
  (`tableau.db.depot_vues_ensemble`). Elle n'est que dessinée : ni connexion ni potentiel.
"""

from __future__ import annotations

from collections.abc import Iterable

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from tableau.constats import msg
from tableau.db.depot import ErreurDepot
from tableau.db.projets import Appareil, Fonction, PointConnexion
from tableau.db.schemas import COTES, BoiteNoire, Page, PlacementSymbole, PointAppareil
from tableau.schemas.geometrie import PAS_GRILLE, aligner

PAS_POINTS = 5.0
"""Pas par défaut entre deux points de connexion d'appareil (mm)."""
PROFONDEUR = 20.0
"""Dimension par défaut de la boîte perpendiculairement au bord des points (mm)."""
PROFONDEUR_AUTOMATE = 35.0
"""Pour une boîte d'automate : la désignation, l'adresse et le mnémonique de chaque point y sont écrits."""


def _cote(cote: str) -> str:
    if cote not in COTES:
        raise ErreurDepot(msg("refus.boites_noires.cote", liste=', '.join(COTES)))
    return cote


def _mesure(v: float, nom: str) -> float:
    """Longueur positive, sur la grille de 2,5 mm."""
    try:
        v = float(v)
    except (TypeError, ValueError):
        raise ErreurDepot(msg("refus.boites_noires.mesure.2", nom=nom)) from None
    a = aligner(v)
    if a <= 0:
        raise ErreurDepot(msg("refus.boites_noires.mesure", nom=nom, valeur=PAS_GRILLE))
    return a


def _pas(pas: float) -> float:
    p = _mesure(pas, "pas")
    if abs(p - float(pas)) > 1e-6:
        raise ErreurDepot(msg("refus.boites_noires.pas", valeur=PAS_GRILLE))
    return p


def longueur_bord(boite: BoiteNoire, cote: str) -> float:
    return boite.largeur if cote in ("haut", "bas") else boite.hauteur


def fonction_de(appareil: Appareil, nom: str | None = None) -> Fonction:
    """Fonction représentée : celle de nom `nom`, sinon la fonction principale de l'appareil."""
    if nom is not None:
        f = next((f for f in appareil.fonctions if f.nom == nom), None)
        if f is None:
            raise ErreurDepot(msg("refus.boites_noires.fonction_de.2", nom=nom, repere=appareil.repere, valeur=[x.nom for x in appareil.fonctions]))
        return f
    if not appareil.principales:
        raise ErreurDepot(msg("refus.boites_noires.fonction_de", repere=appareil.repere))
    return appareil.principales[0]


def _est_boite_automate(fonction: Fonction) -> bool:
    return fonction.type == "boite_automate"


def _vue_ensemble(page: Page | None) -> bool:
    return page is not None and page.type == "vue_ensemble"


def points_representables(fonction: Fonction, page: Page | None = None) -> list[PointConnexion]:
    """Points que les points de connexion d'appareil d'une boîte de la fonction représentent : ceux de la
    fonction, pour une boîte d'automate ceux des points de connexion automate de la carte, et sur une page
    de vue d'ensemble ceux de toutes les fonctions de l'appareil."""
    if _est_boite_automate(fonction):
        from tableau.db.depot_automates import points_automate_de

        return [pt for f in points_automate_de(fonction.appareil) for pt in f.points]
    if _vue_ensemble(page):
        from tableau.db.depot_vues_ensemble import points_vue_ensemble

        return points_vue_ensemble(fonction.appareil)
    return list(fonction.points)


def creer_point_fonction(session: Session, fonction: Fonction, designation: str) -> PointConnexion:
    """Point de connexion libre (désignation saisie, sans point logique) ajouté à la fonction. Une désignation
    déjà portée par la fonction est admise, comme dans EPLAN : le nouveau point se distingue par son rang
    (contrôle `appareil.point_double`)."""
    designation = (designation or "").strip()
    if not designation:
        raise ErreurDepot(msg("refus.boites_noires.creer_point_fonction"))
    pt = PointConnexion(marquage=designation, point_logique=None, nature="signal",
                        ordre=1 + max((p.ordre for p in fonction.points), default=-1))
    fonction.points.append(pt)
    session.flush()
    return pt


def _point_de(session: Session, fonction: Fonction, designation: str, page: Page | None = None,
              deja: Iterable[PointConnexion] = ()) -> PointConnexion:
    """Point que représente une désignation : le premier point de la fonction de cette désignation qui n'est pas
    déjà dans `deja` (les points de la boîte), sinon un point libre créé. Deux points de même désignation se posent
    donc l'un après l'autre (désignations en double, comme EPLAN)."""
    designation = (designation or "").strip()
    pris = {id(pt) for pt in deja}  # identité : un point tout juste créé n'a pas encore d'identifiant
    if _est_boite_automate(fonction):
        memes = [pt for pt in points_representables(fonction) if pt.marquage == designation]
        if not memes:
            raise ErreurDepot(msg("refus.boites_noires.point_de", repere=fonction.appareil.repere, designation=designation))
        pt = next((pt for pt in memes if id(pt) not in pris), None)
        if pt is None:  # pas de point libre sur une boîte d'automate : ses points sont ceux de la carte
            raise ErreurDepot(msg("refus.boites_noires.point_de.2", designation=designation))
        return pt
    if _vue_ensemble(page):  # vue d'ensemble : un point de l'une des fonctions de l'appareil
        pt = next((pt for pt in points_representables(fonction, page) if pt.marquage == designation and id(pt) not in pris), None)
        if pt is not None:
            return pt
    return (next((pt for pt in fonction.points if pt.marquage == designation and id(pt) not in pris), None)
            or creer_point_fonction(session, fonction, designation))


def _points_designes(session: Session, fonction: Fonction, designation: str, page: Page | None = None,
                     deja: Iterable[PointConnexion] = ()) -> list[PointConnexion]:
    """Points que pose une désignation : pour une boîte d'automate, la désignation d'un point multipolaire
    (`AI0`) pose tous ses pôles ; sinon le point de cette désignation (`_point_de`)."""
    if _est_boite_automate(fonction):
        from tableau.db.depot_automates import points_automate_de

        f = next((f for f in points_automate_de(fonction.appareil) if f.designation == (designation or "").strip()), None)
        if f is not None and len(f.points) > 1:
            return sorted(f.points, key=lambda p: p.ordre)
    return [_point_de(session, fonction, designation, page, deja)]


def _verifier(boite: BoiteNoire) -> None:
    """Chaque point est à l'intérieur de son bord, et deux points n'occupent pas la même place."""
    vus: dict[tuple[str, float], str] = {}
    for pa in boite.points:
        if not 0 < pa.position < longueur_bord(boite, pa.cote):
            raise ErreurDepot(msg("refus.boites_noires.verifier", marquage=pa.point.marquage, cote=pa.cote, position=pa.position, longueur_bord=longueur_bord(boite, pa.cote)))
        cle = (pa.cote, round(pa.position, 2))
        if cle in vus:
            raise ErreurDepot(msg("refus.boites_noires.verifier.2", valeur=vus[cle], marquage=pa.point.marquage))
        vus[cle] = pa.point.marquage


def _autres_fonctions(fonction: Fonction, fonctions: Iterable[Fonction], page: Page | None) -> list[Fonction]:
    """Autres fonctions représentées par une boîte : du même appareil, ni boîte d'automate ni vue d'ensemble (leurs
    points sont déjà ceux de la carte ou de tout l'appareil)."""
    autres = [f for f in dict.fromkeys(fonctions) if f is not fonction]
    if autres and (_est_boite_automate(fonction) or _vue_ensemble(page)):
        raise ErreurDepot(msg("refus.boites_noires.autres_fonctions"))
    for f in autres:
        if f.appareil is not fonction.appareil:
            raise ErreurDepot(msg("refus.boites_noires.autres_fonctions.2", repere=f.repere, nom=f.nom, repere2=fonction.appareil.repere))
    return autres


def poser_boite_noire(session: Session, page: Page, fonction: Fonction, x: float, y: float, cote: str = "haut",
                      pas: float = PAS_POINTS, largeur: float | None = None, hauteur: float | None = None,
                      designations: Iterable[str] = (), points: bool = True,
                      type_representation: str | None = None, fonctions: Iterable[Fonction] = ()) -> BoiteNoire:
    """Représente une fonction par une boîte noire dont le coin haut gauche est en (x, y).

    Avec `points`, un point de connexion d'appareil par point de connexion de la fonction, répartis sur
    le bord `cote` au pas `pas` ; `designations` ajoute des points libres (créés sur la fonction s'ils
    n'y sont pas). Sans taille donnée, la boîte est dimensionnée pour ses points. La première
    représentation câblée de la fonction (symbole ou boîte noire) est la principale. Sur une page de vue
    d'ensemble, la boîte est la vue d'ensemble de l'appareil (les points de toutes ses fonctions) ; ailleurs
    `type_representation` peut en faire un renvoi de paire.

    `fonctions` : autres fonctions du même appareil dont les points sont aussi posés sur la boîte (boîte noire de
    plusieurs fonctions, comme EPLAN : la boîte représente l'appareil). Une désignation répétée dans
    `designations` donne autant de points de même désignation (désignations en double, comme EPLAN)."""
    from tableau.db.depot_schemas import type_representation_pour, verifier_schema

    verifier_schema(page)
    type_ = type_representation_pour(page, type_representation)
    if fonction.appareil.projet_id != page.projet_id:
        raise ErreurDepot(msg("refus.boites_noires.poser_boite_noire", repere=fonction.repere))
    cote, pas = _cote(cote), _pas(pas)
    designations = list(designations)
    if (_est_boite_automate(fonction) or _vue_ensemble(page)) and designations:
        points = False  # boîte d'automate, vue d'ensemble : seulement les points désignés
    autres = _autres_fonctions(fonction, fonctions, page)
    a_poser: list[PointConnexion] = points_representables(fonction, page) if points else []
    for f in autres:
        a_poser += [pt for pt in f.points if pt not in a_poser]
    designes: list[PointConnexion] = []
    for d in designations:
        for pt in _points_designes(session, fonction, d, page, designes):
            designes.append(pt)
            if pt not in a_poser:
                a_poser.append(pt)
    longueur = max(PAS_GRILLE * 8, pas * (len(a_poser) + 1))
    profondeur = PROFONDEUR_AUTOMATE if _est_boite_automate(fonction) else PROFONDEUR
    w, h = (longueur, profondeur) if cote in ("haut", "bas") else (profondeur, longueur)
    b = BoiteNoire(x=aligner(x), y=aligner(y),
                   largeur=_mesure(largeur, "largeur") if largeur is not None else w,
                   hauteur=_mesure(hauteur, "hauteur") if hauteur is not None else h,
                   type_representation=type_,
                   principal=type_ == "principale" and not any(r.principal for r in fonction.representations))
    b.points = [PointAppareil(point=pt, cote=cote, position=pas * (i + 1), ordre=i) for i, pt in enumerate(a_poser)]
    try:
        _verifier(b)  # avant de rattacher la boîte à la page et à la fonction
    except ErreurDepot:
        for pa in b.points:  # boîte refusée : ses points ne restent pas dans `points_appareil` des points de connexion
            pa.point = None
        raise
    b.page, b.fonction = page, fonction
    session.add(b)
    session.flush()
    from tableau.db.depot_schemas import reimbriquer

    reimbriquer(session, page)  # ce qui est déjà posé à l'intérieur en prend le repère, comme EPLAN
    return b


def ajouter_point_appareil(session: Session, boite: BoiteNoire, designation: str, cote: str | None = None,
                           position: float | None = None, pas: float = PAS_POINTS,
                           fonction: Fonction | None = None) -> PointAppareil:
    """Ajoute un point de connexion d'appareil. Il représente le premier point de la fonction de même
    désignation qui n'est pas encore sur la boîte, créé s'il n'y en a pas (point libre) : une désignation déjà
    posée donne un second point de même désignation (désignations en double, comme EPLAN). Sans position, il
    suit le dernier point du bord (au pas `pas`) et la boîte s'allonge au besoin.

    `fonction` : une autre fonction de l'appareil de la boîte, dont le point est représenté (boîte noire de
    plusieurs fonctions, comme EPLAN) ; par défaut, la fonction de la boîte."""
    designation = (designation or "").strip()
    if not designation:
        raise ErreurDepot(msg("refus.boites_noires.ajouter_point_appareil"))
    cible = boite.fonction
    if fonction is not None and fonction is not boite.fonction:
        cible = _autres_fonctions(boite.fonction, [fonction], boite.page)[0]
    cote = _cote(cote or (boite.points[-1].cote if boite.points else "haut"))
    largeur, hauteur = boite.largeur, boite.hauteur
    if position is None:
        position = max((pa.position for pa in boite.points if pa.cote == cote), default=0) + _pas(pas)
        if position >= longueur_bord(boite, cote):  # la boîte s'allonge
            largeur, hauteur = (position + pas, hauteur) if cote in ("haut", "bas") else (largeur, position + pas)
    position = aligner(position)
    longueur = largeur if cote in ("haut", "bas") else hauteur
    if not 0 < position < longueur:
        raise ErreurDepot(msg("refus.boites_noires.ajouter_point_appareil.2", designation=designation, cote=cote, position=position, longueur=longueur))
    autre = next((pa for pa in boite.points if pa.cote == cote and abs(pa.position - position) < 0.01), None)
    if autre is not None:
        raise ErreurDepot(msg("refus.boites_noires.ajouter_point_appareil.3", marquage=autre.point.marquage, designation=designation))
    point = _point_de(session, cible, designation, boite.page, [pa.point for pa in boite.points])
    boite.largeur, boite.hauteur = largeur, hauteur
    pa = PointAppareil(point=point, cote=cote, position=position, ordre=1 + max((p.ordre for p in boite.points), default=-1))
    boite.points.append(pa)
    session.flush()
    return pa


def deplacer_point_appareil(session: Session, pa: PointAppareil, cote: str | None = None, position: float | None = None,
                            x: float | None = None, y: float | None = None) -> None:
    """Déplace un point le long d'un bord (`cote`, `position`), ou au plus près de (x, y) sur le bord le plus proche ;
    les lignes de liaison accrochées au point suivent."""
    from tableau.db.depot_schemas import lignes_qui_suivent

    with lignes_qui_suivent(pa.boite.page):
        _deplacer_point_appareil(session, pa, cote, position, x, y)


def _deplacer_point_appareil(session: Session, pa: PointAppareil, cote: str | None = None, position: float | None = None,
                             x: float | None = None, y: float | None = None) -> None:
    b = pa.boite
    if x is not None or y is not None:
        x = aligner(pa.x if x is None else x) - b.x
        y = aligner(pa.y if y is None else y) - b.y
        distances = {"haut": abs(y), "bas": abs(y - b.hauteur), "gauche": abs(x), "droite": abs(x - b.largeur)}
        cote = cote or min(COTES, key=lambda c: distances[c])
        position = x if cote in ("haut", "bas") else y
        position = min(max(position, PAS_GRILLE), longueur_bord(b, cote) - PAS_GRILLE)
    avant = pa.cote, pa.position
    if cote is not None:
        pa.cote = _cote(cote)
    if position is not None:
        pa.position = aligner(position)
    try:
        _verifier(b)
    except ErreurDepot:
        pa.cote, pa.position = avant  # refusé : rien ne change
        raise
    session.flush()


def renommer_point_appareil(session: Session, pa: PointAppareil, designation: str) -> None:
    """Change la désignation : celle du point de connexion de la fonction qu'il représente."""
    designation = (designation or "").strip()
    if not designation:
        raise ErreurDepot(msg("refus.boites_noires.renommer_point_appareil"))
    if _est_boite_automate(pa.boite.fonction) and len(pa.point.fonction.points) <= 1:
        from tableau.db.depot_automates import modifier_point_automate

        modifier_point_automate(session, pa.point.fonction, designation=designation)
        return
    if _est_boite_automate(pa.boite.fonction):  # pôle d'un point multipolaire : ce pôle seul
        from tableau.db.depot_automates import definir_poles, poles

        noms = [designation if pt is pa.point else m for pt, m in zip(sorted(pa.point.fonction.points, key=lambda p: p.ordre),
                                                                    poles(pa.point.fonction), strict=True)]
        definir_poles(session, pa.point.fonction, noms)
        return
    pa.point.marquage = designation  # une désignation déjà portée est admise (contrôle `appareil.point_double`)
    session.flush()


def redimensionner(session: Session, boite: BoiteNoire, largeur: float | None = None, hauteur: float | None = None) -> None:
    """Change la taille de la boîte ; les points suivent leur bord (refusé si un point sortirait du bord), et les
    lignes de liaison accrochées à ces points les suivent. Un appareil qui sort de la boîte rétrécie n'y est plus
    imbriqué (EPLAN : `-U1-H2` redevient `-H2`), un appareil qu'elle englobe s'y imbrique."""
    from tableau.db.depot_schemas import lignes_qui_suivent, reimbriquer

    with lignes_qui_suivent(boite.page):
        _redimensionner(session, boite, largeur, hauteur)
    reimbriquer(session, boite.page)


def _redimensionner(session: Session, boite: BoiteNoire, largeur: float | None = None, hauteur: float | None = None) -> None:
    avant = boite.largeur, boite.hauteur
    nouvelle = (_mesure(largeur, "largeur") if largeur is not None else boite.largeur,
                _mesure(hauteur, "hauteur") if hauteur is not None else boite.hauteur)
    boite.largeur, boite.hauteur = nouvelle
    try:
        _verifier(boite)
    except ErreurDepot:
        boite.largeur, boite.hauteur = avant  # refusé : rien ne change
        raise
    session.flush()


def supprimer_point_appareil(session: Session, pa: PointAppareil) -> None:
    """Retire le point de la boîte. Un point libre (ni modèle de fonctions ni point logique) que plus
    aucune boîte ne représente est aussi retiré de la fonction."""
    pt, boite = pa.point, pa.boite
    boite.points.remove(pa)
    session.flush()
    libre = pt.gabarit_point_id is None and pt.point_logique is None
    if libre and not session.scalar(select(func.count()).select_from(PointAppareil).where(PointAppareil.point_id == pt.id)):
        pt.fonction.points.remove(pt)
        session.flush()


# --- boîte noire de plusieurs fonctions ------------------------------------------------------------------


def dans_la_boite(boite: BoiteNoire, x: float, y: float) -> bool:
    """Le point (x, y) est-il dans la boîte (bords compris) ?"""
    e = 1e-6
    return boite.x - e <= x <= boite.x + boite.largeur + e and boite.y - e <= y <= boite.y + boite.hauteur + e


def _boite_imbriquante(b: BoiteNoire) -> bool:
    """Boîte qui transmet son repère à ce qu'elle contient : une boîte câblée (ni renvoi de paire ni vue d'ensemble)."""
    return b.type_representation == "principale" and not _vue_ensemble(b.page)


def boite_contenant(page: Page, x: float, y: float, sauf: Appareil | None = None) -> BoiteNoire | None:
    """Boîte noire de la page qui contient le point d'insertion (x, y), comme EPLAN : s'il y en a plusieurs, celle dont le
    point d'insertion (coin haut gauche) est le plus proche. `sauf` : un appareil dont les boîtes ne comptent pas."""
    boites = [b for b in page.boites_noires if _boite_imbriquante(b) and b.fonction.appareil is not sauf
              and dans_la_boite(b, x, y) and (b.x, b.y) != (x, y)]
    return min(boites, key=lambda b: ((b.x - x) ** 2 + (b.y - y) ** 2, b.x, b.y), default=None)


def symboles_de_boite(boite: BoiteNoire) -> list[PlacementSymbole]:
    """Symboles de la boîte, comme EPLAN (ce qui est dans la boîte lui appartient) : sur sa page, le point d'insertion
    dans la boîte — fonctions de l'appareil de la boîte, et symboles d'autres appareils posés dedans (ils en reprennent
    le repère, `imbriquer`). Ils la suivent quand elle bouge, vont dans sa macro et sont supprimés avec elle."""
    return sorted((p for p in boite.page.placements if dans_la_boite(boite, p.x, p.y)), key=lambda p: (p.y, p.x))


def boites_de_boite(boite: BoiteNoire) -> list[BoiteNoire]:
    """Boîtes noires posées dans la boîte (leur point d'insertion dedans) : boîte dans la boîte, comme EPLAN."""
    return [b for b in boite.page.boites_noires if b is not boite and dans_la_boite(boite, b.x, b.y)]


def _poser_fonction(session: Session, ap: Appareil, page: Page, x: float, y: float, symbole: str | None,
                    fonction: Fonction | None, definition: str | None, nom: str | None, variante: str | None) -> PlacementSymbole:
    """Pose le symbole d'une fonction : `fonction` existante, sinon une fonction auxiliaire ajoutée à `ap`, de la
    définition du symbole (`symbole`, code) ou de `definition`, nommée `nom`."""
    from tableau.db.bibliotheque import Symbole
    from tableau.db.depot_projets import ajouter_fonction
    from tableau.db.depot_schemas import placer

    if fonction is None:
        if definition is None:
            if symbole is None:
                raise ErreurDepot(msg("refus.boites_noires.poser_fonction"))
            sy = session.scalar(select(Symbole).where(Symbole.profil_id == ap.projet.profil_id, Symbole.code == symbole))
            if sy is None:
                raise ErreurDepot(msg("refus.boites_noires.poser_fonction.2", symbole=symbole))
            definition = sy.definition.code
        fonction = ajouter_fonction(session, ap, definition, nom=nom)
    return placer(session, page, fonction, x, y, symbole, variante=variante)


def poser_symbole_dans_boite(session: Session, boite: BoiteNoire, x: float, y: float, symbole: str | None = None,
                             fonction: Fonction | None = None, definition: str | None = None, nom: str | None = None,
                             variante: str | None = None) -> PlacementSymbole:
    """Pose un symbole dans la boîte noire (comme EPLAN : ce qui est posé dans la boîte en prend le repère). `fonction` :
    une fonction existante, de l'appareil de la boîte ou d'un **autre appareil** — celui-ci est alors imbriqué dans la
    boîte (`-H1` dans `-U1` : `-U1-H1`, `imbriquer`) si le standard l'admet pour sa catégorie (`reperage.imbrication`) ;
    sans elle, une fonction auxiliaire est ajoutée à l'appareil de la boîte, de la définition du symbole (`symbole`,
    code) ou de `definition`, nommée `nom`. Le point d'insertion (x, y) doit être dans la boîte."""
    from tableau.db.depot_schemas import verifier_schema

    verifier_schema(boite.page)
    ap = boite.fonction.appareil
    if not dans_la_boite(boite, aligner(x), aligner(y)):
        raise ErreurDepot(msg("refus.boites_noires.poser_symbole_dans_boite", aligner=aligner(x), aligner2=aligner(y), repere=ap.repere))
    if fonction is not None and fonction.appareil.projet_id != ap.projet_id:
        raise ErreurDepot(msg("refus.boites_noires.poser_symbole_dans_boite.2", repere=fonction.repere))
    return _poser_fonction(session, ap, boite.page, x, y, symbole, fonction, definition, nom, variante)


# --- imbrication (« Schachteln » d'EPLAN) -----------------------------------------------------------------


def categorie_imbrication(ap: Appareil) -> str:
    """Catégorie de l'appareil pour l'imbrication (groupe « Schachteln » d'EPLAN) : `cables`, `fiches`, `borniers` ou
    `appareils` (appareils généraux)."""
    from tableau.db.projets import TYPES_BROCHE

    types = {f.type for f in ap.fonctions}
    if "definition_cable" in types:
        return "cables"
    if "definition_fiche" in types or types & set(TYPES_BROCHE):
        return "fiches"
    if "definition_bornier" in types or "borne" in types:
        return "borniers"
    return "appareils"


def _representations_imbricables(ap: Appareil) -> list[tuple[Page, float, float]]:
    """Points d'insertion des représentations câblées de l'appareil (symboles, boîtes noires, traits de câble et
    blindages), dans l'ordre des pages puis de lecture."""
    from tableau.db.depot_schemas import cle_page

    sortie = []
    for f in ap.fonctions:
        for p in f.placements:
            if p.type_representation == "principale" and not _vue_ensemble(p.page):
                sortie.append((p.page, p.x, p.y))
        for b in f.boites_noires:
            if _boite_imbriquante(b):
                sortie.append((b.page, b.x, b.y))
        for d in [*f.definitions_cable, *f.blindages]:
            sortie.append((d.page, d.x1, d.y1))
    return sorted(sortie, key=lambda t: (cle_page(t[0]), t[2], t[1]))


def boites_de_l_appareil(ap: Appareil) -> list[Appareil]:
    """Appareils dont une boîte noire contient une représentation de `ap` (dans l'ordre des pages) : `ap` s'imbrique
    dans le premier ; plusieurs : `boite_noire.imbrication`."""
    vus: dict[Appareil, None] = {}
    for page, x, y in _representations_imbricables(ap):
        b = boite_contenant(page, x, y, sauf=ap)
        if b is not None:
            vus.setdefault(b.fonction.appareil)
    return list(vus)


def identifiant_propre(ap: Appareil) -> str:
    """Dernier niveau du repère d'un appareil imbriqué (`-H1` pour `-U1-H1`) ; le repère lui-même sinon."""
    parent = ap.imbrique_dans
    if parent is not None and ap.identifiant.startswith(parent.identifiant) and len(ap.identifiant) > len(parent.identifiant):
        return ap.identifiant[len(parent.identifiant):]
    return ap.identifiant


def _imbrication_admise(reperage, ap: Appareil) -> bool:
    return bool(reperage.regle.sous_reperes) and categorie_imbrication(ap) in reperage.regle.imbrication


def imbriquer(session: Session, projet) -> list[tuple[Appareil, str]]:
    """Recalcule l'imbrication des appareils dans les boîtes noires, comme EPLAN après chaque modification
    (« Schachteln ») : un appareil dont une représentation est dans la boîte noire d'un autre appareil en prend le
    repère — repère subordonné (`-H1` → `-U1-H1`) et structure de la boîte (`=AP+ST1-U1-H1`) ; une boîte dans une boîte
    aussi (`-U1-U2-H1`). Sorti de la boîte, il reprend son dernier niveau (`-U1-H1` → `-H1`, structure gardée).

    Seules les catégories de `reperage.imbrication` s'imbriquent, et il faut `reperage.sous_reperes`. Rend les
    (appareil, ancien repère) changés."""
    from tableau.db.depot_projets import (
        moteur_projet,
        sous_reperes_de,
        suivre_sous_reperes,
    )
    from tableau.db.projets import ASPECTS_APPAREIL, COLONNES_ASPECT

    session.flush()
    a_des_boites = session.scalar(select(func.count()).select_from(BoiteNoire).join(Page).where(Page.projet_id == projet.id))
    if not a_des_boites and not any(a.imbrique_dans_id is not None for a in projet.appareils):
        return []
    reperage = moteur_projet(projet).reperage
    parents: dict[Appareil, Appareil | None] = {}
    for ap in projet.appareils:
        trouves = boites_de_l_appareil(ap) if _imbrication_admise(reperage, ap) else []
        parents[ap] = trouves[0] if trouves else None
    propres = {ap: identifiant_propre(ap) for ap in projet.appareils}
    voulus: dict[Appareil, str] = {}

    def voulu(ap: Appareil, chemin: tuple = ()) -> str:
        if ap in voulus:
            return voulus[ap]
        parent, texte = parents.get(ap), propres[ap]
        if parent is not None and parent not in chemin and parent is not ap:
            sous = reperage.sous_repere(voulu(parent, (*chemin, ap)), texte)
            if sous is None:  # hors de la syntaxe : pas imbriqué
                parents[ap] = None
            else:
                texte = sous
        elif parent is not None:  # boucle (deux boîtes l'une dans l'autre, sur deux pages) : pas imbriqué
            parents[ap] = None
        voulus[ap] = texte
        return texte

    changes: list[tuple[Appareil, str]] = []
    for ap in sorted(projet.appareils, key=lambda a: (len(voulu(a)), voulu(a))):
        cible, parent = voulus[ap], parents[ap]
        if ap.identifiant == cible and ap.imbrique_dans is parent:
            continue
        avant, ancien = ap.repere, ap.identifiant
        # repères subordonnés qui ne sont pas des imbrications (fiches d'un câble confectionné) : ils suivent
        enfants = [a for a in sous_reperes_de(ap) if parents.get(a) is not ap and a.imbrique_dans is not ap]
        ap.imbrique_dans = parent
        if parent is not None:  # la structure de la boîte, comme le DT complet d'EPLAN
            for aspect in ASPECTS_APPAREIL:
                setattr(ap, COLONNES_ASPECT[aspect], getattr(parent, COLONNES_ASPECT[aspect]))
        ap.identifiant = cible
        suivre_sous_reperes(ap, ancien, enfants)
        if avant != ap.repere:
            changes.append((ap, avant))
    session.flush()
    return changes


def controler_imbrication(ap: Appareil) -> list:
    """`boite_noire.imbrication` : un appareil représenté dans les boîtes noires de plusieurs appareils ne s'imbrique que
    dans la première (EPLAN le signale aussi dans la gestion des messages)."""
    from tableau.constats import avertissement, msg
    from tableau.db.depot_projets import moteur_projet

    if not _imbrication_admise(moteur_projet(ap.projet).reperage, ap):
        return []
    boites = boites_de_l_appareil(ap)
    if len(boites) < 2:
        return []
    return [avertissement("boite_noire.imbrication", msg("boite_noire.imbrication", boite=boites[0].repere,
                                                         autres=", ".join(b.repere for b in boites[1:])), ap.repere)]


# --- reprise du repère (« BMK-Übernahme » d'EPLAN) --------------------------------------------------------

DIRECTIONS_REPRISE = ("gauche", "dessus", "droite", "dessous")
"""Sens de recherche de la reprise du repère, comme EPLAN : depuis la gauche (selon l'orientation du cadre, IEC) ou le
dessus (« alternativ zur Ausrichtung des Plotrahmens », et pages de vue d'ensemble) ; cadre GOST (« Suchrichtung
GOST-konform ») : depuis la droite, ou le dessous."""
TYPES_SANS_REPRISE = ("definition_bornier", "definition_fiche", "definition_cable", "blindage")
"""Fonctions qui ne transmettent pas leur repère (EPLAN : définitions de bornier et de fiche, câbles, blindages)."""


VOISINS = {
    "gauche": lambda: msg("refus.boites_noires.voisin.gauche"),
    "droite": lambda: msg("refus.boites_noires.voisin.droite"),
    "dessus": lambda: msg("refus.boites_noires.voisin.dessus"),
    "dessous": lambda: msg("refus.boites_noires.voisin.dessous"),
}
"""Voisin cherché dans chaque sens, nommé dans le refus de la reprise."""


def reglage_reprise(page: Page):
    """Réglage de reprise du cadre de la page (`reprise` du gabarit de cartouche), ou None."""
    from tableau.db.depot_schemas import _gabarit_cartouche

    try:
        return _gabarit_cartouche(page.projet, page.cartouche).reprise
    except ErreurDepot:
        return None


def sens_reprise(page: Page, alternatif: bool = False) -> str:
    """Sens de recherche par défaut, comme le tableau d'EPLAN pour un cadre vertical : IEC depuis la gauche (au-dessus
    en sens alternatif), GOST depuis la droite (au-dessous) ; page de vue d'ensemble : au-dessus (GOST : au-dessous)."""
    r = reglage_reprise(page)
    gost = bool(r is not None and r.gost)
    vertical = alternatif or _vue_ensemble(page)
    return ("dessous" if gost else "dessus") if vertical else ("droite" if gost else "gauche")


def _candidats_reprise(page: Page) -> list[tuple[float, float, Appareil]]:
    """Points d'insertion qui transmettent leur repère : symboles, boîtes noires et points de connexion d'appareil."""
    sortie = [(p.x, p.y, p.fonction.appareil) for p in page.placements
              if p.fonction.type not in TYPES_SANS_REPRISE and p.type_representation == "principale"]
    for b in page.boites_noires:
        sortie.append((b.x, b.y, b.fonction.appareil))
        sortie += [(pa.x, pa.y, b.fonction.appareil) for pa in b.points]
    return sortie


def appareil_a_reprendre(page: Page, x: float, y: float, direction: str | None = None,
                         boites_seulement: bool | None = None) -> Appareil | None:
    """Appareil dont un symbole sans repère posé en (x, y) reprend le repère, comme EPLAN (« BMK-Übernahme ») : celui du
    symbole le plus proche dans le sens de recherche, à la même hauteur (`gauche`, `droite`) ou à la même abscisse
    (`dessus`, `dessous`) ; défaut : `sens_reprise`. Dans une boîte noire, seuls comptent les symboles de la boîte, et à
    défaut la boîte transmet son repère. `boites_seulement` (« Nur aus Kästen » de la fonction ; défaut : le réglage
    du cadre de la page) : seulement celui de la boîte qui le contient, rien hors d'une boîte. Rien à reprendre :
    None."""
    direction = direction or sens_reprise(page)
    if direction not in DIRECTIONS_REPRISE:
        raise ErreurDepot(msg("refus.boites_noires.appareil_a_reprendre", liste=', '.join(DIRECTIONS_REPRISE)))
    if boites_seulement is None:
        r = reglage_reprise(page)
        boites_seulement = bool(r is not None and r.boites_seulement)
    x, y = aligner(x), aligner(y)
    boite = boite_contenant(page, x, y)
    if boites_seulement:
        return boite.fonction.appareil if boite is not None else None
    e = 1e-6
    meilleur: tuple[float, Appareil] | None = None
    for cx, cy, ap in _candidats_reprise(page):
        if boite is not None and not dans_la_boite(boite, cx, cy):
            continue  # EPLAN : pour un symbole dans la boîte, ce qui est hors de la boîte est ignoré
        if direction in ("gauche", "droite") and abs(cy - y) < e and (cx < x - e if direction == "gauche" else cx > x + e):
            d = abs(x - cx)
        elif direction in ("dessus", "dessous") and abs(cx - x) < e and (cy < y - e if direction == "dessus" else cy > y + e):
            d = abs(y - cy)
        else:
            continue
        if meilleur is None or d < meilleur[0]:
            meilleur = (d, ap)
    if meilleur is not None:
        return meilleur[1]
    return boite.fonction.appareil if boite is not None else None


def poser_symbole_sans_repere(session: Session, page: Page, x: float, y: float, symbole: str | None = None,
                              definition: str | None = None, nom: str | None = None, variante: str | None = None,
                              direction: str | None = None, boites_seulement: bool | None = None) -> PlacementSymbole:
    """Pose un symbole sans repère, qui reprend celui de son voisin, comme EPLAN (« BMK-Übernahme », reprise « par la
    gauche ») : une fonction auxiliaire de l'appareil trouvé par `appareil_a_reprendre` est créée (de la définition du
    symbole ou de `definition`, nommée `nom`) et représentée par le symbole. Sans voisin ni boîte : refusé (EPLAN
    laisserait le symbole avec un repère vide et un avertissement ; le modèle rattache toute fonction à un appareil :
    donner alors l'appareil)."""
    from tableau.db.depot_schemas import verifier_schema

    verifier_schema(page)
    ap = appareil_a_reprendre(page, x, y, direction, boites_seulement)
    if ap is None:
        if boites_seulement or (boites_seulement is None and (r := reglage_reprise(page)) is not None and r.boites_seulement):
            raise ErreurDepot(msg("refus.boites_noires.poser_symbole_sans_repere.boites", aligner=aligner(x), aligner2=aligner(y)))
        sens = direction or sens_reprise(page)
        raise ErreurDepot(msg("refus.boites_noires.poser_symbole_sans_repere", aligner=aligner(x), aligner2=aligner(y),
                              voisin=VOISINS[sens]()))
    return _poser_fonction(session, ap, page, x, y, symbole, None, definition, nom, variante)


__all__ = [
    "DIRECTIONS_REPRISE",
    "PAS_POINTS",
    "ajouter_point_appareil",
    "appareil_a_reprendre",
    "boite_contenant",
    "boites_de_boite",
    "boites_de_l_appareil",
    "categorie_imbrication",
    "controler_imbrication",
    "creer_point_fonction",
    "deplacer_point_appareil",
    "fonction_de",
    "identifiant_propre",
    "imbriquer",
    "longueur_bord",
    "points_representables",
    "poser_boite_noire",
    "poser_symbole_dans_boite",
    "poser_symbole_sans_repere",
    "redimensionner",
    "reglage_reprise",
    "renommer_point_appareil",
    "sens_reprise",
    "supprimer_point_appareil",
    "symboles_de_boite",
]
