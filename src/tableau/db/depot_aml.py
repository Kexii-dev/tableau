"""Import AutomationML de la configuration automate, comme l'échange AML d'EPLAN avec le logiciel
d'automate (TIA Portal…) : le fichier lu (`tableau.exports.aml.lire_aml`) **met à jour** le projet.

- Rapprochement **par repère** : une carte du fichier est l'appareil de même repère complet (`=A1+S01-A1`)
  — ou de même identifiant (`-A1`) s'il est seul de ce nom dans le projet ; un point est le point de
  connexion automate de même désignation sur cette carte (`-A1:I0`).
- Carte trouvée : station, châssis, emplacement (portés par la boîte d'automate), adresse de départ et
  format d'adresse et carte CPU sont mis à jour ; pour chaque point, adresse, mnémonique, texte de
  fonction (dans la langue du projet), voie, pôles, bus et adresse de station, et pour un port de bus son
  système de bus, son sens, s'il est maître, son réseau physique, son interface de bus et s'il en est le port
  principal ; les noms de CPU de la carte (plusieurs CPU d'une station). Une valeur **absente** du fichier ne
  change rien (le
  fichier n'efface pas) ; l'article d'une carte existante n'est changé qu'avec `changer_articles`
  (`depot_automates.changer_article`), sinon un constat le signale s'il diffère.
- Carte absente du projet : **créée** (appareil et boîte d'automate) avec ses points ; depuis l'article
  si la référence est reconnue dans la bibliothèque du profil (clé `fabricant:référence`, référence,
  ou identifiant d'article), sinon sans article, avec un constat. Point absent d'une carte : créé.
- **Topologie de bus** : les liaisons du fichier (`InternalLink` entre les interfaces de deux ports) sont relues,
  comme l'import de configuration d'EPLAN reprend la structure du réseau : une liaison entre deux ports de bus
  qui ne sont pas encore reliés (ni par une liaison saisie, ni par les lignes du schéma) est **créée**, portée
  par le câble que nomme la liaison s'il est un câble du projet ; une liaison saisie dont le fichier nomme un
  autre câble du projet en change. L'aller-retour export → import garde ainsi la topologie.
- Ce qui est dans le projet mais pas dans le fichier est **signalé** (`absents` : cartes, points, liaisons
  saisies entre cartes du fichier), rien n'est supprimé.
- Rapport : `crees`, `modifies` (champ : avant → après), `inchanges`, `conflits`, `ignores`, `absents`,
  `constats`. **Rien n'est écrit** en simulation ni s'il reste un conflit (comme l'import d'une table de
  mnémoniques). Conflits : repère illisible ou ambigu, carte ou point en double dans le fichier, appareil
  qui n'est pas une carte, type de signal différent de celui du projet ou de l'article, point à créer
  sans type de signal, valeur trop longue ou invalide, adresse ou mnémonique qui serait en double dans la
  station.

Les écritures passent par les mêmes fonctions que la saisie (`depot_automates`) : droits et verrous
s'appliquent comme partout (journal) ; ils sont de plus vérifiés avant la première écriture.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from tableau.constats import Gravite, avertissement, info, msg
from tableau.db import depot_automates as da
from tableau.db.depot import ErreurDepot
from tableau.db.depot_projets import lire_structure, moteur_projet
from tableau.db.projets import TYPES_POINT_AUTOMATE, Appareil, Fonction, Projet

LONGUEURS = {"station": 60, "chassis": 40, "emplacement": 40, "adresse": 40, "mnemonique": 80, "texte": 300,
             "voie": 40, "bus": 60, "adresse_station": 40, "designation": 40, "reseau_physique": 60, "interface": 40}
"""Longueurs maximales des valeurs lues (celles de la saisie)."""
CHAMPS_POINT = ("adresse", "mnemonique", "texte", "voie", "bus", "adresse_station", "poles", "systeme", "sens", "maitre",
                "reseau_physique", "interface", "principal")
CHAMPS_CARTE = ("station", "chassis", "emplacement", "adresse_depart", "format", "cpu", "cpus")
CHAMPS_PORT = ("systeme", "sens", "maitre", "reseau_physique", "interface", "principal")
"""Données de bus propres à un port de bus (refusées sur un autre point)."""


def _article_du_fichier(session: Session, projet: Projet, carte: Mapping[str, Any]):
    """Article de la bibliothèque du profil reconnu d'après le fichier : clé `fabricant:référence`, puis
    référence (seule de ce nom, ou de ce fabricant), puis identifiant d'article (numéro de commande…)."""
    from tableau.db.bibliotheque import Article, IdentifiantArticle
    from tableau.db.depot_bibliotheque import article_par_cle

    profil = projet.profil
    if (cle := carte.get("article")) and ":" in cle and (a := article_par_cle(session, profil, cle)) is not None:
        return a
    reference = carte.get("reference") or (cle if cle and ":" not in cle else None)
    if not reference:
        return None
    trouves = list(session.scalars(select(Article).where(Article.profil_id == profil.id, Article.reference == reference)))
    if len(trouves) > 1 and carte.get("fabricant"):
        f = carte["fabricant"].casefold()
        trouves = [a for a in trouves if a.fabricant and f in (a.fabricant.code.casefold(), a.fabricant.nom.casefold())]
    if len(trouves) == 1:
        return trouves[0]
    if not trouves:
        normalisee = "".join(reference.split()).upper()
        ids = list(session.scalars(select(IdentifiantArticle).where(IdentifiantArticle.profil_id == profil.id,
                                                                    IdentifiantArticle.valeur_normalisee == normalisee)))
        if len({i.article_id for i in ids}) == 1:
            return ids[0].article
    return None


def _decouper(repere: str) -> tuple[str, str]:
    """`=A1+S01-A1` → (`=A1+S01`, `-A1`) : l'identifiant commence au premier `-`."""
    if "-" not in repere:
        raise ErreurDepot(msg("refus.aml.decouper", repere=repere))
    i = repere.index("-")
    structure, identifiant = repere[:i], repere[i:]
    lire_structure(structure)  # contrôle
    return structure, identifiant


def _texte_point(f: Fonction, langue: str) -> str | None:
    from tableau.db.nomenclature import texte_langue

    return texte_langue(f.libelle, langue) or None


def _valeurs_point(f: Fonction | None, langue: str) -> dict[str, Any]:
    if f is None:
        return dict.fromkeys(CHAMPS_POINT)
    p = f.proprietes or {}
    return {"adresse": f.adresse, "mnemonique": f.mnemonique, "texte": _texte_point(f, langue),
            "voie": (None if (v := p.get("voie")) is None else str(v)), "bus": f.bus,
            "adresse_station": f.adresse_station, "poles": da.poles(f), "systeme": p.get("systeme"), "sens": p.get("sens"),
            "maitre": bool(p.get("maitre")), "reseau_physique": p.get("reseau_physique"), "interface": p.get("interface"),
            "principal": bool(p.get("principal"))}


def importer_aml(session: Session, projet: Projet, contenu: bytes | str, appliquer: bool = True,
                 station: str | None = None, changer_articles: bool = False) -> dict[str, Any]:
    """Importe la configuration automate d'un fichier AML dans le projet (voir le module). Avec `station`,
    seules les cartes de cette station sont importées (les autres sont ignorées) et seules les siennes
    sont signalées absentes. Avec `changer_articles`, une carte existante dont le fichier donne un autre
    article (reconnu dans la bibliothèque) en change (`depot_automates.changer_article` : points repris
    par désignation, en trop gardés, manquants créés). `appliquer` faux : simulation, le rapport seul. Le
    rapport dit `ecrit`."""
    from tableau.exports.aml import lire_aml

    fichier = lire_aml(contenu)
    langue = projet.langue
    moteur = moteur_projet(projet)
    rapport: dict[str, list] = {k: [] for k in ("crees", "modifies", "inchanges", "conflits", "ignores", "absents", "constats")}
    actions: list[Callable[[], None]] = []
    vus_cartes: dict[str, str] = {}
    traitees: set = set()
    # État final des points touchés, pour les doublons d'adresse et de mnémonique par station.
    final: dict[Any, dict[str, Any]] = {}

    def conflit(objet: str, type_: str, motif: str) -> None:
        rapport["conflits"].append({"objet": objet, "type": type_, "motif": motif})

    def constat(c) -> None:
        rapport["constats"].append(c.en_donnees())

    def verifier_longueurs(valeurs: Mapping[str, Any], objet: str, type_: str) -> bool:
        for k, v in valeurs.items():
            if k in LONGUEURS and v is not None and len(str(v)) > LONGUEURS[k]:
                conflit(objet, type_, f"{k} : {LONGUEURS[k]} caractères au plus ({v!r})")
                return False
        return True

    def reglages_du_fichier(c: Mapping[str, Any], objet: str) -> dict[str, Any] | None:
        lus = {k: c[k] for k in CHAMPS_CARTE if c.get(k) is not None}
        if not verifier_longueurs({k: v for k, v in lus.items() if k != "cpus"}, objet, "carte"):
            return None
        if "cpus" in lus:
            lus["cpus"] = [str(x) for x in lus["cpus"]]
            if not lus["cpus"]:
                del lus["cpus"]
            elif any(len(x) > 60 for x in lus["cpus"]):
                conflit(objet, "carte", f"nom de CPU : 60 caractères au plus ({lus['cpus']!r})")
                return None
            elif lus.get("cpu") and len(lus["cpus"]) > 1:
                conflit(objet, "carte", f"une CPU n'a qu'un nom de CPU ({', '.join(lus['cpus'])})")
                return None
        if "adresse_depart" in lus:
            try:
                lus["adresse_depart"] = int(str(lus["adresse_depart"]).strip())
                if lus["adresse_depart"] < 0:
                    raise ValueError
            except ValueError:
                conflit(objet, "carte", f"adresse de départ : nombre entier positif attendu ({c['adresse_depart']!r})")
                return None
        if "format" in lus:
            try:
                lus["format"] = moteur.format_adresse(lus["format"]).code
            except ValueError as exc:
                conflit(objet, "carte", str(exc))
                return None
        if "cpu" in lus:
            lus["cpu"] = bool(lus["cpu"])
        return lus

    def lire_signal(p: Mapping[str, Any]) -> str | None:
        """Type de fonction du point d'après le fichier ; None si le fichier ne le donne pas ; exception si inconnu."""
        return da.type_signal(p["signal"]) if p.get("signal") else None

    for c in fichier["cartes"]:
        repere = c["repere"]
        st_fichier = c.get("station")
        if station is not None and (st_fichier or "") != station:
            rapport["ignores"].append({"objet": repere, "type": "carte", "motif": f"hors de la station {station}"})
            continue
        if repere in vus_cartes:
            conflit(repere, "carte", f"carte en double dans le fichier ({vus_cartes[repere]})")
            continue
        vus_cartes[repere] = c["chemin"]
        trouves = [a for a in projet.appareils if a.repere == repere]
        if not trouves and repere.startswith("-"):  # identifiant seul, s'il est unique
            trouves = [a for a in projet.appareils if a.identifiant == repere]
        if len(trouves) > 1:
            conflit(repere, "carte", "repère ambigu : " + ", ".join(a.repere for a in trouves))
            continue
        reglages = reglages_du_fichier(c, repere)
        if reglages is None:
            continue
        # Points du fichier : désignation, type, valeurs ; doublons et types illisibles.
        points: list[tuple[dict, str | None]] = []
        designations: set[str] = set()
        bloque = False
        for p in c["points"]:
            d = p["designation"]
            objet = f"{repere}:{d}"
            if not d:
                rapport["ignores"].append({"objet": repere, "type": "point", "motif": "point sans désignation"})
                continue
            if d in designations:
                conflit(objet, "point", "point en double dans le fichier")
                bloque = True
                continue
            designations.add(d)
            try:
                t = lire_signal(p)
            except ErreurDepot as exc:
                conflit(objet, "point", str(exc))
                bloque = True
                continue
            if not verifier_longueurs({"designation": d, **{k: p.get(k) for k in CHAMPS_POINT if k != "poles"},
                                       **{f"pôle {x}": x for x in p.get("poles") or ()}}, objet, "point"):
                bloque = True
                continue
            if p.get("systeme"):
                try:
                    p = {**p, "systeme": moteur.systeme_bus(p["systeme"]).code}
                except ValueError as exc:
                    conflit(objet, "point", str(exc))
                    bloque = True
                    continue
            if p.get("sens") is not None and p["sens"] not in da.SENS_PORT:
                conflit(objet, "point", f"sens du port : {', '.join(da.SENS_PORT)} attendu ({p['sens']!r})")
                bloque = True
                continue
            points.append((p, t))
        if bloque:
            continue
        if trouves:
            _carte_existante(trouves[0], c, reglages, points, rapport, actions, final, traitees, conflit, constat, langue,
                             session, changer_articles)
        else:
            try:
                structure, identifiant = _decouper(repere)
            except ErreurDepot as exc:
                conflit(repere, "carte", str(exc))
                continue
            bloquants = [x for x in moteur.reperage.verifier(identifiant) if x.gravite is Gravite.ERREUR]
            if bloquants:
                conflit(repere, "carte", f"repère {identifiant!r} refusé : {bloquants[0].message}")
                continue
            _carte_nouvelle(session, projet, c, structure, identifiant, reglages, points, rapport, actions, final, conflit,
                            constat, langue)

    # Absents : dans le projet (la station donnée), pas dans le fichier.
    for carte in da.cartes(projet, station):
        if carte.repere not in vus_cartes and carte.id not in traitees:
            rapport["absents"].append({"objet": carte.repere, "type": "carte"})
            if not da.a_supprimer(carte):  # marquée pour suppression (EPLAN), rien supprimé
                actions.append(lambda carte=carte: da.marquer_a_supprimer(session, carte, True))
    _doublons(projet, final, conflit)
    if fichier.get("liaisons"):
        _liaisons_du_fichier(session, projet, fichier, station, rapport, actions)

    ecrit = bool(actions) and appliquer and not rapport["conflits"]
    if ecrit:
        from tableau.db.acces import verifier_droit
        from tableau.db.verrous import verifier_libre

        verifier_droit(session, "projet.ecrire", "importer la configuration automate", projet)
        verifier_libre(session, projet)
        for action in actions:
            action()
        session.flush()
    return {"fichier": {"version": fichier["version"], "origine": fichier["origine"], "cartes": len(fichier["cartes"])},
            "ecrit": ecrit, **rapport}


def _carte_existante(carte: Appareil, c, reglages, points, rapport, actions, final, traitees, conflit, constat, langue,
                     session, changer_articles: bool = False) -> None:
    repere = carte.repere
    if not da.est_carte(carte):
        conflit(repere, "carte", "l'appareil du projet n'est pas une carte d'automate")
        return
    traitees.add(carte.id)
    if da.a_supprimer(carte):  # de nouveau dans le fichier : la marque de suppression tombe
        actions.append(lambda: da.marquer_a_supprimer(session, carte, False))
    # Article : changé seulement avec `changer_articles` (et un article reconnu, carte d'automate).
    b = da.boite_automate_de(carte)
    art = next((af.article for af in b.articles), None) if b is not None else None
    cle_fichier = c.get("article") or c.get("reference")
    nouveaux_points: dict[str, str] = {}  # points que le changement d'article crée : désignation → type
    types_article: dict[str, str] = {}  # types de signal du nouvel article, par désignation
    if cle_fichier and (art is None or cle_fichier not in (art.cle, art.reference)):
        nouvel = _article_du_fichier(session, carte.projet, c) if changer_articles and b is not None else None
        if nouvel is not None and da.article_est_automate(nouvel) and nouvel is not art:
            simulation = da.changer_article(session, carte, nouvel.cle, appliquer=False)
            for x in simulation["conflits"]:
                conflit(x["point"], "point", x["motif"])
            if simulation["conflits"]:
                return
            rapport["modifies"].append({"objet": repere, "type": "carte", "champs": {"article": [art.cle if art else None, nouvel.cle]},
                                        "en_trop": [x["point"] for x in simulation["en_trop"]],
                                        "manquants": [x["point"] for x in simulation["manquants"]]})
            actions.append(lambda: da.changer_article(session, carte, nouvel.cle))
            nouveaux_points = {x["point"].rsplit(":", 1)[1]: da.type_signal(x["signal"]) for x in simulation["manquants"]}
            types_article = {g.designation: g.definition.type for g in nouvel.fonctions
                             if g.designation and g.definition.type in TYPES_POINT_AUTOMATE}
        else:
            constat(info("automate.aml_article_different", msg("automate.aml_article_different",
                                                               cle_fichier=cle_fichier, valeur=art.cle if art else msg("commun.aucun")),
                         repere))
    # Réglages de la carte.
    avant = {**da.reglages(carte), "cpu": da.est_cpu(carte), "cpus": da.noms_cpu(carte)}
    changes = {k: v for k, v in reglages.items() if (avant.get(k) if k != "adresse_depart" else
                                                     (None if avant.get(k) is None else int(avant[k]))) != v}
    if changes:
        rapport["modifies"].append({"objet": repere, "type": "carte",
                                    "champs": {k: [avant.get(k), v] for k, v in changes.items()}})
        actions.append(lambda: da.regler_carte(session, carte, **changes))
    else:
        rapport["inchanges"].append({"objet": repere, "type": "carte"})
    station_finale = changes.get("station", avant["station"])
    # Points.
    existants = {f.designation: f for f in da.points_automate_de(carte) if f.designation}
    for f in existants.values():  # la station de la carte change pour tous ses points
        if "station" in changes:
            final[f.id] = {"repere": f.repere, "station": station_finale, "adresse": f.adresse, "mnemonique": f.mnemonique}
    for p, t in points:
        d = p["designation"]
        f = existants.get(d)
        objet = f"{repere}:{d}"
        if f is not None:
            if da.a_supprimer(f):  # de nouveau dans le fichier : la marque de suppression tombe
                actions.append(lambda f=f: da.marquer_a_supprimer(session, f, False))
            attendu = types_article.get(d, f.type)
            if t is not None and t != attendu:
                conflit(objet, "point", f"type de signal {TYPES_POINT_AUTOMATE[t]} dans le fichier, "
                        f"{TYPES_POINT_AUTOMATE[attendu]} dans le projet")
                continue
            if not _port_admis(p, attendu, objet, conflit):
                continue
            _point(session, f, None, p, objet, station_finale, rapport, actions, final, langue)
        elif d in nouveaux_points:  # point créé par le changement d'article : saisi après sa création
            modele = nouveaux_points[d]
            if t is not None and t != modele:
                conflit(objet, "point", f"type de signal {TYPES_POINT_AUTOMATE[t]} dans le fichier, "
                        f"{TYPES_POINT_AUTOMATE[modele]} dans le nouvel article")
                continue
            if not _port_admis(p, modele, objet, conflit):
                continue
            lus = {k: p[k] for k in CHAMPS_POINT if p.get(k) is not None}
            rapport["crees"].append({"objet": objet, "type": "point", "signal": TYPES_POINT_AUTOMATE[modele], "champs": lus})
            actions.append(lambda d=d, lus=lus: da.modifier_point_automate(
                session, next(x for x in da.points_automate_de(carte) if x.designation == d), **lus))
            final[("nouveau", objet)] = {"repere": objet, "station": station_finale, "adresse": lus.get("adresse"),
                                         "mnemonique": lus.get("mnemonique")}
        else:
            if t is None:
                conflit(objet, "point", "point à créer sans type de signal")
                continue
            if not _port_admis(p, t, objet, conflit):
                continue
            _point(session, None, (carte, t, d), p, objet, station_finale, rapport, actions, final, langue)
    for d, f in existants.items():
        if d not in {p["designation"] for p, _t in points}:
            rapport["absents"].append({"objet": f.repere, "type": "point"})
            if not da.a_supprimer(f):  # marqué pour suppression (EPLAN), rien supprimé
                actions.append(lambda f=f: da.marquer_a_supprimer(session, f, True))


def _port_admis(p, type_: str, objet: str, conflit) -> bool:
    """Données de bus (système, sens, maître, réseau physique, interface de bus) seulement sur un port de bus."""
    if type_ != "bus_automate" and any(p.get(k) not in (None, False) for k in CHAMPS_PORT):
        conflit(objet, "point", f"système de bus, sens, maître, réseau physique ou interface de bus sur un point "
                f"{TYPES_POINT_AUTOMATE[type_]} (port de bus attendu)")
        return False
    return True


def _carte_du_projet(projet: Projet, repere: str) -> Appareil | None:
    """La carte du projet de ce repère complet, ou de cet identifiant s'il est seul de ce nom (comme les cartes)."""
    trouves = [a for a in projet.appareils if a.repere == repere]
    if not trouves and repere.startswith("-"):
        trouves = [a for a in projet.appareils if a.identifiant == repere]
    return trouves[0] if len(trouves) == 1 else None


def _liaisons_du_fichier(session: Session, projet: Projet, fichier: Mapping[str, Any], station: str | None,
                         rapport: dict[str, list], actions: list) -> None:
    """Liaisons de bus du fichier (`InternalLink`) : créées entre deux ports de bus pas encore reliés (ni saisie, ni
    lignes du schéma), câble changé sur une liaison saisie qui en nomme un autre ; liaisons saisies entre cartes
    du fichier mais absentes du fichier signalées. Une liaison dont une extrémité n'est pas un port de bus connu
    est ignorée."""
    from tableau.db.depot_cables import est_cable
    from tableau.db.depot_schemas import calculer_schema

    cartes_fichier = {c["repere"]: c for c in fichier["cartes"]}
    toutes = da.liaisons_bus_projet(projet, calculer_schema(session, projet))
    existantes: dict[frozenset, tuple[Any, list[str]]] = {}
    for l, o in toutes:
        existantes.setdefault(frozenset(((l.port_a.appareil.repere, l.port_a.designation),
                                         (l.port_b.appareil.repere, l.port_b.designation))), (l, o))

    def extremite(ext: tuple[str, str]) -> tuple[tuple[str, str], str | None]:
        """(repère de la carte dans le projet, désignation) et le type du point après l'import (None : inconnu)."""
        repere, designation = ext
        carte = _carte_du_projet(projet, repere)
        cle = (carte.repere if carte is not None else repere, designation)
        f = next((x for x in da.points_automate_de(carte) if x.designation == designation), None) if carte is not None else None
        if f is not None:
            return cle, f.type
        p = next((x for x in cartes_fichier.get(repere, {}).get("points", []) if x["designation"] == designation), None)
        if p is not None and p.get("signal"):
            try:
                return cle, da.type_signal(p["signal"])
            except ErreurDepot:
                return cle, None
        return cle, None

    vues: set[frozenset] = set()
    cartes_vues: set[str] = set()
    for x in fichier["liaisons"]:
        objet = x["nom"] or f"{x['ref_a']} — {x['ref_b']}"
        if x["a"] is None or x["b"] is None:
            rapport["ignores"].append({"objet": objet, "type": "liaison", "motif": "extrémité inconnue (aucun point lu)"})
            continue
        if station is not None and any((cartes_fichier.get(e[0], {}).get("station") or "") != station for e in (x["a"], x["b"])):
            rapport["ignores"].append({"objet": objet, "type": "liaison", "motif": f"hors de la station {station}"})
            continue
        (ca, ta), (cb, tb) = extremite(x["a"]), extremite(x["b"])
        objet = f"{ca[0]}:{ca[1]} — {cb[0]}:{cb[1]}"
        cartes_vues |= {ca[0], cb[0]}
        if ca == cb or ta != "bus_automate" or tb != "bus_automate":
            rapport["ignores"].append({"objet": objet, "type": "liaison", "motif": "extrémité qui n'est pas un port de bus"})
            continue
        cle = frozenset((ca, cb))
        if cle in vues:
            continue
        vues.add(cle)
        cable = next((a for a in projet.appareils if x["nom"] and a.repere == x["nom"] and est_cable(a)), None)
        if cle in existantes:
            l, origines = existantes[cle]
            if "saisie" in origines and cable is not None and l.cable is not cable:
                rapport["modifies"].append({"objet": objet, "type": "liaison",
                                            "champs": {"cable": [l.cable.repere if l.cable else None, cable.repere]}})
                actions.append(lambda l=l, cable=cable: da.modifier_liaison_bus(session, l, cable))
            else:
                rapport["inchanges"].append({"objet": objet, "type": "liaison", "origines": origines})
            continue
        rapport["crees"].append({"objet": objet, "type": "liaison", "cable": cable.repere if cable else None})
        actions.append(lambda ca=ca, cb=cb, cable=cable: da.relier_ports(
            session, da.port_bus_par_repere(projet, f"{ca[0]}:{ca[1]}"), da.port_bus_par_repere(projet, f"{cb[0]}:{cb[1]}"), cable))
    du_fichier = cartes_vues | {a.repere for r in cartes_fichier if (a := _carte_du_projet(projet, r)) is not None}
    for cle, (l, origines) in existantes.items():
        if "saisie" in origines and cle not in vues and {e[0] for e in cle} <= du_fichier:
            rapport["absents"].append({"objet": da.texte_liaison(l), "type": "liaison"})


def _carte_nouvelle(session, projet, c, structure, identifiant, reglages, points, rapport, actions, final, conflit, constat,
                    langue) -> None:
    repere = c["repere"]
    art = _article_du_fichier(session, projet, c)
    if art is not None and not da.article_est_automate(art):
        constat(avertissement("automate.aml_sans_article", msg("automate.aml_sans_article.article_carte", cle=art.cle), repere))
        art = None
    if art is None and (c.get("article") or c.get("reference")):
        constat(avertissement("automate.aml_sans_article", msg("automate.aml_sans_article.article_inconnu",
                                                               valeur=c.get('article') or c.get('reference')), repere))
    elif art is None:
        constat(avertissement("automate.aml_sans_article", msg("automate.aml_sans_article.carte_article"), repere))
    du_modele = {g.designation: g.definition.type for g in art.fonctions
                 if g.designation and g.definition.type in TYPES_POINT_AUTOMATE} if art is not None else {}
    nouveaux: list[tuple[dict, str]] = []
    for p, t in points:
        objet = f"{repere}:{p['designation']}"
        modele = du_modele.get(p["designation"])
        if modele is not None and t is not None and t != modele:
            conflit(objet, "point", f"type de signal {TYPES_POINT_AUTOMATE[t]} dans le fichier, "
                    f"{TYPES_POINT_AUTOMATE[modele]} dans l'article {art.cle}")
            return
        if modele is None and t is None:
            conflit(objet, "point", "point à créer sans type de signal")
            return
        if not _port_admis(p, t or modele, objet, conflit):
            return
        nouveaux.append((p, t or modele))
    station_finale = reglages.get("station")
    rapport["crees"].append({"objet": repere, "type": "carte", "article": art.cle if art else None,
                             "champs": {k: v for k, v in reglages.items()}})
    libelle = c.get("libelle") if art is None else None
    cree: dict[str, Appareil] = {}

    def creer() -> None:
        carte = da.creer_carte(session, projet, art.cle if art else None, identifiant, structure or None, libelle=libelle,
                               **{k: v for k, v in reglages.items() if k in ("station", "chassis", "emplacement", "format", "cpu",
                                                                             "cpus")})
        if "adresse_depart" in reglages:
            da.regler_carte(session, carte, adresse_depart=reglages["adresse_depart"])
        cree["carte"] = carte

    actions.append(creer)
    for p, t in nouveaux:
        objet = f"{repere}:{p['designation']}"
        if p["designation"] in du_modele:
            rapport["crees"].append({"objet": objet, "type": "point", "signal": TYPES_POINT_AUTOMATE[t],
                                     "champs": {k: p[k] for k in CHAMPS_POINT if p.get(k) is not None}})
            designation = p["designation"]
            actions.append(lambda p=p, designation=designation: da.modifier_point_automate(
                session, next(f for f in da.points_automate_de(cree["carte"]) if f.designation == designation),
                **{k: p[k] for k in CHAMPS_POINT if p.get(k) is not None}))
            final[("nouveau", objet)] = {"repere": objet, "station": station_finale, "adresse": p.get("adresse"),
                                         "mnemonique": p.get("mnemonique")}
        else:
            _point(session, None, (cree, t, p["designation"]), p, objet, station_finale, rapport, actions, final, langue)


def _point(session, f, nouveau, p, objet, station_finale, rapport, actions, final, langue) -> None:
    """Point existant `f` mis à jour, ou point `nouveau` = (carte ou {"carte": carte à créer}, type, désignation)
    créé ; le rapport et les actions suivent."""
    lus = {k: p[k] for k in CHAMPS_POINT if p.get(k) is not None}
    if f is not None:
        avant = _valeurs_point(f, langue)
        changes = {k: v for k, v in lus.items() if avant[k] != v}
        if changes:
            rapport["modifies"].append({"objet": objet, "type": "point", "champs": {k: [avant[k], v] for k, v in changes.items()}})
            actions.append(lambda: da.modifier_point_automate(session, f, **changes))
        else:
            rapport["inchanges"].append({"objet": objet, "type": "point"})
        if changes or f.id in final:
            final[f.id] = {"repere": objet, "station": station_finale, "adresse": changes.get("adresse", f.adresse),
                           "mnemonique": changes.get("mnemonique", f.mnemonique)}
        return
    carte, type_, designation = nouveau
    rapport["crees"].append({"objet": objet, "type": "point", "signal": TYPES_POINT_AUTOMATE[type_], "champs": lus})

    def creer() -> None:
        c = carte["carte"] if isinstance(carte, dict) else carte
        (g,) = da.ajouter_points_automate(session, c, type_, designations=[designation])
        if lus:
            da.modifier_point_automate(session, g, **lus)

    actions.append(creer)
    final[("nouveau", objet)] = {"repere": objet, "station": station_finale, "adresse": lus.get("adresse"),
                                 "mnemonique": lus.get("mnemonique")}


def _doublons(projet: Projet, final: dict, conflit) -> None:
    """Adresses et mnémoniques qui seraient en double dans une station (dans une CPU, pour une station à
    plusieurs CPU) après l'import, quand un point touché par le fichier en fait partie : conflit."""
    etat: dict[Any, dict[str, Any]] = {}
    cpus_carte: dict[str, list[str]] = {}
    """Carte → CPU qui la traitent (domaines d'adresse, `depot_automates.domaines_adresse`)."""
    for carte in da.cartes(projet):
        st = da.reglages(carte)["station"]
        cpus_carte[carte.repere] = [cpu for _st, cpu in da.domaines_adresse(carte)]
        for f in da.points_automate_de(carte):
            etat[f.id] = {"repere": f.repere, "station": st, "adresse": f.adresse, "mnemonique": f.mnemonique}
    etat.update(final)
    for champ, cle in (("adresse", da._normaliser), ("mnemonique", str.casefold)):
        groupes: dict[tuple, list] = {}
        for k, v in etat.items():
            if v[champ]:
                for cpu in cpus_carte.get(v["repere"].rsplit(":", 1)[0], [""]):
                    groupes.setdefault((v["station"] or "", cpu, cle(v[champ])), []).append(k)
        for (_st, _cpu, _v), ks in groupes.items():
            if len(ks) > 1 and any(k in final for k in ks):
                nom = "adresse" if champ == "adresse" else "mnémonique"
                for k in ks:
                    if k in final:
                        autres = ", ".join(etat[x]["repere"] for x in ks if x != k)
                        conflit(etat[k]["repere"], "point", f"{nom} {etat[k][champ]} déjà portée par {autres}"
                                if champ == "adresse" else f"{nom} {etat[k][champ]} déjà porté par {autres}")


__all__ = ["importer_aml"]
