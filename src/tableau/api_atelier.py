"""API de l'atelier d'articles (éditeur › Outils › Atelier d'articles), comme la gestion des articles d'EPLAN :

- `GET /profils/{code}/atelier` : ce que l'atelier propose pour ce profil — gabarits et leurs paramètres, couleurs,
  définitions de fonction, fabricants, catégories déjà employées, fixations, écriture possible ou non (et pourquoi),
  conversion STEP disponible ;
- `GET /profils/{code}/atelier/articles/{cle}` : la fiche d'un article telle qu'elle s'écrit (forme YAML), le fichier
  qui la définit, si l'atelier peut la réécrire, les paramètres de son dessin et son modèle 3D (fichier, taille,
  source, URL du maillage) ;
- `POST /profils/{code}/atelier/apercu` : un gabarit ou un profil dessiné → glb (base64) et ce qu'il propose
  (dimensions, points de raccordement, perçage, fonctions rapprochées des définitions du profil) ;
- `POST /profils/{code}/atelier/valider` : l'article saisi contrôlé comme au chargement (schéma, puis contrôles de la
  bibliothèque avec le reste du profil), sans rien écrire ; sa forme YAML ;
- `POST /profils/{code}/atelier/importer?nom=FICHIER` (corps : le fichier) : catalogue BMEcat, EDZ ou XML de la gestion
  des articles d'EPLAN → articles pré-remplis (et `modeles_paquet` : les STEP d'un paquet CADENAS, non repris) ;
  modèle glb, STL ou STEP → dimensions lues, plan d'appui sur le rail DIN et un jeton pour l'enregistrer avec l'article ;
- `POST /profils/{code}/atelier/modele` : le modèle d'un jeton tourné (`rotation`) → ses dimensions et son plan
  d'appui sur le rail, relus à chaque quart de tour ;
- `POST /profils/{code}/atelier/articles` (écriture, droit `bibliotheque.ecrire`) : écrit l'article dans
  `bibliotheque/articles/atelier.yaml` avec son modèle 3D, puis recharge la bibliothèque (`depot_atelier`) ; un article
  d'un autre fichier y est écrit en **surcharge** (confirmée, 409 sinon) ;
- `GET /profils/{code}/atelier/gestion` : la gestion des articles (« Artikelverwaltung » d'EPLAN) : tous les articles,
  masqués compris, avec leur fichier, leur nature (`atelier`, `fichier`, `surcharge`) et s'ils sont masqués ;
  recherche (`q`), filtre (`filtre` : `atelier`, `fichier`, `surcharge`, `masque`) et catégorie ;
- `POST /profils/{code}/atelier/gestion/{action}` (écriture ; corps `cle`, `confirmer`) : `supprimer` (article de
  l'atelier retiré, article d'un autre fichier masqué), `masquer`, `afficher`, `original` (retire la surcharge). Un
  article employé par un projet : 409 (`utilise` : les projets), rejoué avec `confirmer`.

Les lectures ne touchent ni au disque ni à la base ; l'aperçu et la validation passent par la session de lecture.
"""


import base64
import hashlib
import math
from collections import OrderedDict
from pathlib import Path
from typing import Any

from fastapi import Body, FastAPI, HTTPException, Request
from sqlalchemy import select

from tableau.api_connexion import refus_http
from tableau.constats import msg, texte_erreur
from tableau.db.depot import ErreurDepot, profil_par_code

FICHIER_GESTION = "bibliotheque/articles/atelier.yaml"
"""Fichier où la gestion des articles écrit (articles propres, surcharges, masques), relatif au profil."""
TAILLE_IMPORT = 20 * 1024 * 1024
JETONS_MAX = 24
FIXATIONS = ("rail_din_35", "rail_din_15", "vis", "porte", "rack_19", "aucune", "autre")
TYPES_USINAGE = ("trou", "taraudage", "decoupe_ronde", "decoupe_rectangulaire")
EXT_MODELE = ("stp", "step", "glb", "stl")
"""Extensions d'un modèle 3D (section « Modèle 3D » de l'atelier, `EXT_MODELE` d'atelier.js)."""
EXT_CATALOGUE = ("edz", "zip", "xml", "bmecat")
"""Extensions d'un fichier du fabricant (Nouvel article › Depuis un fichier fabricant, `EXT_CATALOGUE`)."""


def _profil(s, code: str):
    try:
        return profil_par_code(s, code)
    except ErreurDepot as exc:
        raise HTTPException(404, texte_erreur(exc)) from None


def _bibliotheque_disque(p):
    """Bibliothèque du dossier du profil (lecture), ou None s'il n'y en a pas de lisible."""
    from tableau.bibliotheque.lecture import lire_bibliotheque

    if not p.dossier or not (Path(p.dossier) / "profil.yaml").is_file():
        return None
    try:
        return lire_bibliotheque(p.dossier)
    except Exception:  # noqa: BLE001 — bibliothèque illisible : l'atelier lit la base
        return None


def _definitions(s, p) -> list[dict[str, Any]]:
    from tableau.db.bibliotheque import DefinitionFonction

    def champ(x: Any, k: str) -> Any:
        return x.get(k) if isinstance(x, dict) else getattr(x, k, x if k == "nom" else None)

    return [{"code": d.code, "type": d.type, "libelle": d.libelle or {}, "role": d.role,
             "points": [champ(x, "nom") for x in (d.points_logiques or [])],
             "conducteurs": [champ(x, "conducteur") for x in (d.points_logiques or [])]}
            for d in s.scalars(select(DefinitionFonction).where(DefinitionFonction.profil_id == p.id).order_by(DefinitionFonction.code))]


def rapprocher_fonctions(proposees: list[dict[str, Any]], definitions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Modèle de fonctions proposé par un gabarit (par type de définition) → forme YAML avec les définitions du profil
    (la première de ce type) ; une fonction dont le profil n'a pas la définition est laissée de côté. Des points
    décrits (`description` : `L`, `PE`, `+`) prennent la définition de ce type qui en reçoit le plus, et le point
    logique de même nom ou de même rôle de conducteur (comme l'import EDZ) ; un point décrit qu'elle n'a pas est
    laissé de côté."""
    from tableau.bibliotheque.catalogues import point_decrit

    par_type: dict[str, list[dict[str, Any]]] = {}
    for d in definitions:
        if d["points"]:
            par_type.setdefault(str(d["type"]), []).append(d)

    def logiques(d: dict[str, Any]) -> list[tuple[str, str | None]]:
        roles = d.get("conducteurs") or []
        return [(p, roles[i] if i < len(roles) else None) for i, p in enumerate(d["points"])]

    sortie = []
    for f in proposees:
        candidates = par_type.get(f["type"]) or []
        if not candidates:
            continue
        decrits = [pt for pt in f["points"] if pt.get("description")]
        d = max(candidates, key=lambda c: sum(1 for pt in decrits if point_decrit(pt["description"], logiques(c)))) \
            if decrits else candidates[0]
        x: dict[str, Any] = {"definition": d["code"], "nom": f["nom"]}
        if f.get("principale"):
            x["principale"] = True
        if f.get("niveau"):
            x["niveau"] = f["niveau"]
        points = []
        for pt in f["points"]:
            if pt.get("description"):
                if (nom := point_decrit(pt["description"], logiques(d))) is not None:
                    points.append({"marquage": pt["marquage"], "point": nom})
            else:
                points.append({"marquage": pt["marquage"], "point": d["points"][min(pt["rang"], len(d["points"]) - 1)]})
        x["points"] = points
        sortie.append(x)
    if sortie and not any(x.get("principale") for x in sortie):
        sortie[0]["principale"] = True
    return sortie


def installer(app: FastAPI, L, E) -> None:
    jetons: OrderedDict[str, tuple[str, bytes, str | None, bytes | None]] = OrderedDict()
    """Fichiers de modèle importés, gardés en mémoire le temps de la saisie : jeton (SHA-256) → (extension, octets,
    format et octets du maillage lu : le glb d'un STEP converti, sinon le fichier)."""

    def garder(extension: str, contenu: bytes, format_: str | None = None, maillage: bytes | None = None) -> str:
        jeton = hashlib.sha256(contenu).hexdigest()
        jetons[jeton] = (extension, contenu, format_, maillage)
        jetons.move_to_end(jeton)
        while len(jetons) > JETONS_MAX:
            jetons.popitem(last=False)
        return jeton

    @app.get("/profils/{code}/atelier")
    def atelier(code: str, s: L, request: Request) -> dict[str, Any]:
        """Ce que l'atelier propose pour ce profil, et si l'écriture dans le profil est possible (sinon pourquoi)."""
        from tableau.bibliotheque import step
        from tableau.bibliotheque.atelier import COULEURS, COULEURS_CORPS, GABARITS
        from tableau.db.bibliotheque import Article, Fabricant
        from tableau.db.depot_ecriture_profil import dossier_ecriture

        p = _profil(s, code)
        raison = None
        try:
            dossier_ecriture(p)
        except ErreurDepot as exc:
            raison = texte_erreur(exc)
        categories = sorted({c for c in s.scalars(select(Article.categorie).where(Article.profil_id == p.id)) if c})
        return {
            "profil": p.code, "langues": p.organisation.langues, "ecriture_profil": raison is None, "raison": raison,
            "gabarits": [g.en_donnees() for g in GABARITS.values()],
            "couleurs": {k: COULEURS[k] for k in COULEURS_CORPS} | {"metal": COULEURS["metal"]},
            "definitions": _definitions(s, p),
            "fabricants": [{"code": f.code, "nom": f.nom} for f in s.scalars(
                select(Fabricant).where(Fabricant.profil_id == p.id).order_by(Fabricant.code))],
            "categories": categories, "fixations": list(FIXATIONS), "usinages": list(TYPES_USINAGE),
            "step": step.disponible(), "fichier": "bibliotheque/articles/atelier.yaml",
        }

    @app.get("/profils/{code}/atelier/articles/{cle:path}")
    def fiche(code: str, cle: str, s: L) -> dict[str, Any]:
        """Fiche d'un article (forme YAML), son fichier, si l'atelier peut la réécrire, son dessin et son modèle 3D."""
        from tableau.api import _article
        from tableau.bibliotheque.catalogues import article_yaml
        from tableau.db.depot_atelier import FICHIER, lire_parametres
        from tableau.db.depot_bibliotheque import article_par_cle

        p = _profil(s, code)
        a = article_par_cle(s, p, cle)
        if a is None:
            raise refus_http(404, "api.article_inconnu", cle=cle)
        biblio = _bibliotheque_disque(p)
        forme, fichier = None, None
        if biblio is not None and (x := biblio.bibliotheque.article(cle)) is not None:
            forme = article_yaml(x)
            if (o := biblio.origines.get(f"article {cle}")) is not None:
                fichier = o.relative_to(biblio.dossier).as_posix()
        if forme is None:  # pas de dossier lisible : la fiche de la base
            d = _article(a, detail=True)
            forme = {k: v for k, v in {
                "fabricant": a.fabricant.code, "reference": a.reference, "designation": a.designation,
                "categorie": a.categorie, "attributs": {k: _texte_grandeur(v) for k, v in (a.attributs or {}).items()},
                "dimensions": a.dimensions, "degagements": a.degagements, "fixation": a.fixation, "percage": a.percage,
                "modele_3d": ({k: v for k, v in a.modele_3d.items() if k in ("fichier", "unite", "rotation", "origine")}
                              if a.modele_3d else None),
                "accessoires": a.accessoires,
                "fonctions": [{"definition": f["definition"], "nom": f["nom"], **({"principale": True} if f["principale"] else {}),
                               "points": [{"marquage": m, "point": m} for m in f["points"]]} for f in d["fonctions"]],
                "notes": a.notes}.items() if v not in (None, [], {})}
        m = a.modele_3d or {}
        modele = None
        if m.get("fichier"):
            # Le fichier (nom, taille, source) se montre dans la section « Modèle 3D » ; l'URL, s'il a un maillage.
            modele = {"url": None, "format": m.get("format"), "matrice": None, "fichier": m["fichier"],
                      "taille": m.get("taille"), "source": m.get("source")}
        if m.get("empreinte") and m.get("format"):
            from tableau.bibliotheque.modeles_3d import matrice_placement, colonnes

            d = a.dimensions or {}
            pave = (0.0, 0.0, -float(d.get("profondeur", 0)), float(d.get("largeur", 0)), float(d.get("hauteur", 0)),
                    float(d.get("profondeur", 0)))
            try:
                matrice = colonnes(matrice_placement(m, pave))
            except Exception:  # noqa: BLE001 — modèle sans boîte : posé tel quel
                matrice = None
            modele = {**(modele or {}), "url": f"/profils/{p.code}/modeles-3d/{m['empreinte']}", "format": m["format"],
                      "matrice": matrice}
        from tableau.db.depot_atelier import nature_article

        nature = nature_article(biblio, cle)
        s_ = biblio.surcharges.get(cle) if biblio is not None else None
        # Tout article s'ouvre en modification : un article d'un autre fichier s'enregistre en surcharge dans
        # atelier.yaml (`enregistrement`), son fichier n'est jamais réécrit.
        return {"cle": cle, "article": forme, "fichier": fichier, "nature": nature,
                "modifiable": True, "enregistrement": "surcharge" if nature in ("fichier", "surcharge") else "atelier",
                "surcharge": ({"fichier": FICHIER, "original_modifie": s_.original_modifie} if nature == "surcharge" else None),
                "masque": bool(a.masque),
                "dessin": lire_parametres(p.dossier, cle), "modele": modele}

    @app.get("/profils/{code}/atelier/gestion")
    def gestion(code: str, s: L, q: str | None = None, filtre: str | None = None, categorie: str | None = None,
                propriete: str | None = None, limite: int = 300) -> dict[str, Any]:
        """Gestion des articles : articles du profil, masqués compris, avec leur fichier et leur nature. `filtre` :
        origine (`atelier`, `fichier`, `surcharge`), `masque` ou `abandonne` ; `propriete` : filtre par propriété
        (`In>=10;fabricant=acme`, `depot_bibliotheque.filtre_proprietes`)."""
        from tableau.db.bibliotheque import Article
        from tableau.db.depot_atelier import nature_article
        from tableau.db.depot_bibliotheque import chercher_articles, filtre_proprietes

        garder = filtre_proprietes(propriete)

        p = _profil(s, code)
        limite = max(1, min(int(limite), 1000))
        if q:
            trouves = chercher_articles(s, p, q, 1000, masques=True)
        else:
            requete = select(Article).where(Article.profil_id == p.id)
            trouves = list(s.scalars(requete.order_by(Article.categorie, Article.reference)))
        if categorie:
            trouves = [a for a in trouves if a.categorie == categorie or a.categorie.startswith(categorie + "/")]
        if propriete:
            trouves = [a for a in trouves if garder(a)]
        biblio = _bibliotheque_disque(p)
        lignes = []
        for a in trouves:
            cle = a.cle
            nature = nature_article(biblio, cle) if biblio is not None else None
            o = biblio.origines.get(f"article {cle}") if biblio is not None else None
            s_ = biblio.surcharges.get(cle) if biblio is not None else None
            ligne = {"cle": cle, "designation": a.designation, "categorie": a.categorie, "version": a.version,
                     "fichier": o.relative_to(biblio.dossier).as_posix() if o is not None else None,
                     "nature": nature or "base", "masque": bool(a.masque), "abandonne": bool(a.abandonne),
                     "remplacant": a.remplacant, "original_modifie": bool(s_ and s_.original_modifie)}
            if filtre in ("atelier", "fichier", "surcharge") and ligne["nature"] != filtre:
                continue
            if filtre in ("masque", "abandonne") and not ligne[filtre]:
                continue
            lignes.append(ligne)
        return {"articles": lignes[:limite], "total": len(lignes), "fichier": FICHIER_GESTION}

    @app.post("/profils/{code}/atelier/gestion/{action}")
    def gerer(code: str, action: str, s: E, corps: dict[str, Any] = Body()) -> dict[str, Any]:
        """Commande de la gestion des articles sur `cle` : `supprimer`, `masquer`, `afficher`, `original`. 409
        (`utilise`) : article employé par des projets, à confirmer (`confirmer`)."""
        from tableau.api_schemas import _ecrit_profil
        from tableau.db import depot_atelier as d

        faire = {"supprimer": d.supprimer_article, "masquer": d.masquer_article,
                 "afficher": d.afficher_article, "original": d.revenir_original}.get(action)
        if faire is None:
            raise ErreurDepot(msg("refus.atelier.action", action=action))
        p = _profil(s, code)
        cle = str(corps.get("cle") or "")
        if action in ("supprimer", "masquer"):
            r = faire(s, p, cle, bool(corps.get("confirmer")))
        else:
            r = faire(s, p, cle)
        return {"cle": cle, "action": r.action, "projets": r.projets, **_ecrit_profil(r)}

    @app.post("/profils/{code}/atelier/apercu")
    def apercu(code: str, s: L, corps: dict[str, Any] = Body()) -> dict[str, Any]:
        """Gabarit (`gabarit`, `parametres`) → glb en base64 et ce qu'il propose."""
        from tableau.bibliotheque.atelier import ErreurAtelier, dessiner, dimensions, glb

        p = _profil(s, code)
        try:
            r = dessiner(str(corps.get("gabarit") or ""), corps.get("parametres") or {})
        except ErreurAtelier as exc:
            raise ErreurDepot(exc.args[0]) from None
        d = r.en_donnees()
        d["dimensions"] = dimensions(r)
        d["fonctions"] = rapprocher_fonctions(r.fonctions, _definitions(s, p))
        d["glb"] = base64.b64encode(glb(r.corps, str(corps.get("gabarit")))).decode()
        return d

    @app.post("/profils/{code}/atelier/valider")
    def valider(code: str, s: L, corps: dict[str, Any] = Body()) -> dict[str, Any]:
        """Article saisi (`article`, forme YAML) contrôlé sans rien écrire : erreurs du schéma, puis contrôles de la
        bibliothèque avec le reste du profil (références, points des définitions, fabricant) ; forme YAML."""
        from tableau.ecriture_yaml import texte_yaml

        from tableau.bibliotheque.catalogues import article_yaml
        from tableau.db.depot_atelier import construire

        p = _profil(s, code)
        article = corps.get("article") or {}
        try:
            a = construire(article)
        except ErreurDepot as exc:
            return {"valide": False, "erreurs": [texte_erreur(exc)], "avertissements": [], "yaml": None}
        erreurs, avertissements = _controler(s, p, a, corps.get("fabricant"))
        forme = article_yaml(a)
        return {"valide": not erreurs, "erreurs": erreurs, "avertissements": avertissements, "cle": a.cle,
                "yaml": texte_yaml({"articles": [forme]})}

    @app.post("/profils/{code}/atelier/importer")
    def importer(code: str, s: L, nom: str, contenu: bytes = Body(media_type="application/octet-stream")) -> dict[str, Any]:
        """Fichier déposé : catalogue (BMEcat, EDZ, XML d'EPLAN) → articles pré-remplis ; modèle 3D (glb, STL, STEP) →
        dimensions et jeton (le fichier s'écrit avec l'article)."""
        p = _profil(s, code)
        if len(contenu) > TAILLE_IMPORT:
            raise ErreurDepot(msg("refus.atelier.trop_gros", n=len(contenu), max=TAILLE_IMPORT))
        ext = Path(nom).suffix.lower().lstrip(".")
        if ext in EXT_MODELE:
            return _importer_modele(ext, contenu, garder)
        if ext in EXT_CATALOGUE:
            return _importer_catalogue(s, p, nom, contenu)
        raise ErreurDepot(msg("refus.atelier.format_import", nom=Path(nom).name))

    @app.post("/profils/{code}/atelier/modele")
    def modele(code: str, s: L, corps: dict[str, Any] = Body()) -> dict[str, Any]:
        """Modèle importé (`jeton`) tourné de `rotation` (degrés autour de x, puis y, puis z) → `boite`,
        `dimensions` (boîte englobante) et `appui` (plan d'appui sur le rail par fixation, ou None)."""
        from tableau.bibliotheque.modeles_3d import lire

        _profil(s, code)
        trouve = jetons.get(str(corps.get("jeton") or ""))
        if trouve is None:
            raise ErreurDepot(msg("refus.atelier.jeton"))
        if trouve[3] is None:
            return {"boite": None, "dimensions": None, "appui": {}}
        try:
            rotation = tuple(float(x) for x in (corps.get("rotation") or (0, 0, 0)))
            if len(rotation) != 3 or not all(math.isfinite(x) for x in rotation):
                raise ValueError
        except (TypeError, ValueError):
            raise HTTPException(422, "rotation : trois angles en degrés") from None
        return _mesurer(lire(trouve[3], trouve[2]), trouve[2], rotation)  # type: ignore[arg-type]

    @app.post("/profils/{code}/atelier/articles")
    def enregistrer(code: str, s: E, corps: dict[str, Any] = Body()) -> dict[str, Any]:
        """Écrit l'article dans `bibliotheque/articles/atelier.yaml` du profil et recharge la bibliothèque. Corps :
        `article` (forme YAML), `dessin` (`gabarit`, `parametres` : le modèle est redessiné ici, comme l'aperçu) ou
        `modele` (`jeton` d'un fichier importé, `unite`, `rotation`), `fabricant` (`code`, `nom` d'un fabricant
        nouveau), `remplacer`. 409 (`existe`) : déjà dans le fichier, à confirmer ; 422 : refus (article d'un autre
        fichier, profil en lecture seule, article invalide, rechargement refusé)."""
        from tableau.api_schemas import _ecrit_profil
        from tableau.bibliotheque.atelier import ErreurAtelier, dessiner, glb, parametres_lus
        from tableau.bibliotheque.atelier import dimensions as dimensions_dessin
        from tableau.db.depot_atelier import Modele, ecrire_article_atelier

        p = _profil(s, code)
        article = dict(corps.get("article") or {})
        dessin = corps.get("dessin") or None
        modele = None
        if dessin:
            try:
                gabarit = str(dessin.get("gabarit") or "")
                r = dessiner(gabarit, dessin.get("parametres") or {})
                dessin = {"gabarit": gabarit, "parametres": parametres_lus(gabarit, dessin.get("parametres") or {})}
            except ErreurAtelier as exc:
                raise ErreurDepot(exc.args[0]) from None
            modele = Modele(glb(r.corps, article.get("reference") or gabarit), "glb")
            # Le dessin fait foi : les dimensions de l'article sont celles du modèle (raccordements saisis gardés).
            saisies = article.get("dimensions") or {}
            propres = dimensions_dessin(r)
            article["dimensions"] = {**saisies, **{k: v for k, v in propres.items() if k != "raccordements"}}
            if "raccordements" not in saisies and propres.get("raccordements"):
                article["dimensions"]["raccordements"] = propres["raccordements"]
        elif (m := corps.get("modele")) and m.get("jeton"):
            trouve = jetons.get(str(m["jeton"]))
            if trouve is None:
                raise ErreurDepot(msg("refus.atelier.jeton"))
            rotation = m.get("rotation")
            modele = Modele(trouve[1], trouve[0], m.get("unite") if trouve[0] in ("glb", "stl") else None,
                            tuple(float(x) for x in rotation) if rotation else None)  # type: ignore[arg-type]
        if modele is not None:
            article.pop("modele_3d", None)
        r = ecrire_article_atelier(s, p, article, modele, dessin, corps.get("fabricant") or None, bool(corps.get("remplacer")))
        cle = f"{article.get('fabricant')}:{article.get('reference')}"
        return {"cle": cle, "action": r.action, **_ecrit_profil(r)}


def _texte_grandeur(v: Any) -> Any:
    from tableau.bibliotheque.schema import Grandeur

    try:
        return str(Grandeur.model_validate(v))
    except Exception:  # noqa: BLE001
        return v


def _controler(s, p, a, fabricant: dict[str, Any] | None) -> tuple[list[str], list[str]]:
    """Contrôles de la bibliothèque sur le profil complété de l'article (comme au chargement)."""
    from tableau.bibliotheque.controle import verifier_bibliotheque
    from tableau.bibliotheque.schema import Bibliotheque, Fabricant
    from tableau.constats import Gravite

    biblio = _bibliotheque_disque(p)
    if biblio is None:
        return [], []
    b = biblio.bibliotheque
    articles = [x for x in b.articles if x.cle != a.cle] + [a]
    fabricants = list(b.fabricants)
    if not any(f.code == a.fabricant for f in fabricants):
        if fabricant and fabricant.get("code") == a.fabricant and fabricant.get("nom"):
            fabricants.append(Fabricant(code=a.fabricant, nom=str(fabricant["nom"])))
    complete = Bibliotheque(**{**{k: getattr(b, k) for k in Bibliotheque.model_fields}, "articles": articles,
                               "fabricants": fabricants})
    erreurs, avertissements = [], []
    for c in verifier_bibliotheque(complete, None, p.organisation.langues):
        if c.objet not in (a.cle, None) and a.cle not in str(c.objet or ""):
            continue
        (erreurs if c.gravite is Gravite.ERREUR else avertissements).append(c.texte())
    return erreurs, avertissements


def _importer_modele(ext: str, contenu: bytes, garder) -> dict[str, Any]:
    from tableau.bibliotheque import step
    from tableau.bibliotheque.modeles_3d import ErreurModele3D, TAILLE_MAX, lire

    if len(contenu) > TAILLE_MAX:
        raise ErreurDepot(msg("refus.atelier.trop_gros", n=len(contenu), max=TAILLE_MAX))
    apercu, format_, avertissement = contenu, ext, None
    if ext in ("stp", "step"):
        if not step.disponible():
            jeton = garder(ext, contenu)
            return {"genre": "modele", "format": "step", "jeton": jeton, "apercu": None, "dimensions": None,
                    "avertissement": texte_erreur(ErreurDepot(msg("refus.atelier.step_absent")))}
        try:
            apercu = step.convertir(contenu)
        except ErreurModele3D as exc:
            raise ErreurDepot(msg("refus.atelier.modele", exc=str(exc))) from None
        format_ = "glb"
    try:
        m = lire(apercu, format_)
    except ErreurModele3D as exc:
        raise ErreurDepot(msg("refus.atelier.modele", exc=str(exc))) from None
    jeton = garder(ext, contenu, format_, apercu)
    return {"genre": "modele", "format": format_, "source": ext, "jeton": jeton,
            "apercu": base64.b64encode(apercu).decode(), **_mesurer(m, format_, (0, 0, 0)),
            "unite": "m" if format_ == "glb" else "mm", "avertissement": avertissement}


def _mesurer(m, format_: str, rotation: tuple[float, float, float]) -> dict[str, Any]:
    """Maillage tourné → `boite`, `dimensions` (boîte englobante, mm) et `appui` : pour chaque fixation sur rail, le
    plan d'appui (`hauteur` au-dessus du rail, la profondeur à donner à l'article ; `axe` du rail depuis le bas) ou
    None (pas de face d'appui trouvée : la boîte fait foi)."""
    from tableau.bibliotheque.modeles_3d import PROFIL_RAIL, appui_rail, boite, matrice_modele

    mat = matrice_modele(None, format_, rotation)
    bmin, bmax = boite(m, mat)
    taille = [round(bmax[i] - bmin[i], 2) for i in range(3)]
    return {"boite": [list(bmin), list(bmax)],
            "dimensions": {"largeur": taille[0], "hauteur": taille[1], "profondeur": taille[2]},
            "appui": {f: appui_rail(m, mat, f) for f in PROFIL_RAIL}}


def _importer_catalogue(s, p, nom: str, contenu: bytes) -> dict[str, Any]:
    """Catalogue → articles pré-remplis (forme YAML), comme `tableau biblio importer --simuler` : rien n'est écrit."""
    from tableau.bibliotheque.catalogues import (
        Correspondance, ErreurCatalogue, _fiche_vers_champs, _poser, _Referentiel, article_yaml, lire_catalogue)
    from tableau.bibliotheque.schema import Article, Fabricant, Fournisseur
    from tableau.constats import Gravite

    defaut = (p.organisation.langues or ["fr"])[0]
    try:
        genre, fiches, notes = lire_catalogue(contenu, Path(nom).name, None, Correspondance(), defaut)
    except ErreurCatalogue as exc:
        raise ErreurDepot(exc.args[0] if exc.args else msg("refus.atelier.format_import", nom=nom)) from None
    biblio = _bibliotheque_disque(p)
    b = biblio.bibliotheque if biblio else None
    from tableau.db.bibliotheque import Fabricant as FabricantBase

    connus = list(b.fabricants) if b else [Fabricant(code=f.code, nom=f.nom) for f in s.scalars(
        select(FabricantBase).where(FabricantBase.profil_id == p.id))]
    fabricants = _Referentiel(connus, {}, Fabricant)
    fournisseurs = _Referentiel(list(b.fournisseurs) if b else [], {}, Fournisseur)
    definitions = {d.code: d for d in b.definitions} if b else {}
    articles = []
    for f in fiches[:200]:
        cle, champs = _fiche_vers_champs(f, Correspondance(), fabricants, fournisseurs, definitions, notes)
        fab, _, ref = cle.partition(":")
        a: dict[str, Any] = {"fabricant": fab, "reference": ref, "designation": {}, "categorie": ""}
        for chemin, v in champs.items():
            if chemin.startswith("offres."):
                continue  # offres : fournisseurs du catalogue, à reprendre par l'import de catalogue
            _poser(a, chemin, v)
        try:
            forme = article_yaml(Article.model_validate(a))
        except Exception:  # noqa: BLE001
            continue
        nouveau = fabricants.ajoutes.get(fab)
        articles.append({"cle": cle, "article": forme, "existe": bool(b and b.article(cle)),
                         "fabricant": {"code": nouveau.code, "nom": nouveau.nom} if nouveau else None})
    # `modeles_paquet` : les modèles STEP vus dans un paquet CADENAS, que l'import ne reprend pas : l'atelier dit de
    # les ajouter dans la section « Modèle 3D » de l'article.
    steps = [x for c in notes if c.gabarit == "catalogue.paquet_step" for x in str((c.parametres or {}).get("liste", "")).split(", ") if x]
    return {"genre": "catalogue", "format": genre, "articles": articles,
            "constats": [c.texte() for c in notes if c.gravite is not Gravite.INFO][:30], "modeles_paquet": steps[:10]}


__all__ = ["installer", "rapprocher_fonctions"]
