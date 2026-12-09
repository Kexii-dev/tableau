"""API de l'éditeur de symboles (éditeur › Outils › Éditeur de symboles), comme l'éditeur de symboles d'EPLAN :

- `GET /profils/{code}/editeur-symboles` : ce que l'éditeur propose pour ce profil — langues, définitions de fonction
  et leurs points logiques, écriture possible ou non (et pourquoi), fichier où il écrit, et les symboles de la
  bibliothèque (code, nom, définition, représentation, fichier, nature `editeur` | `surcharge` | `fichier` | `base`,
  aperçu : cadre et dessin réécrit par la liste blanche) ;
- `GET /profils/{code}/editeur-symboles/symboles/{symbole}` : un symbole tel qu'il s'écrit (forme YAML), son dessin lu
  en formes (`tableau.bibliotheque.dessin_symbole`), le dessin propre à chacune de ses variantes (`dessins` : lettre →
  formes et cadre) et son image des contacts (`image_contacts`) lus de même, son fichier, sa nature, ses variantes
  admises ;
- `POST /profils/{code}/editeur-symboles/valider` : le symbole saisi (`symbole`, `dessin`, `dessins`,
  `image_contacts`) contrôlé comme au
  chargement (schéma, puis contrôles de la bibliothèque avec le reste du profil), sans rien écrire ; sa géométrie SVG
  et sa forme YAML ;
- `POST /profils/{code}/editeur-symboles/symboles` (écriture, droit `bibliotheque.ecrire`) : écrit le symbole dans
  `bibliotheque/symboles/editeur.yaml`, puis recharge la bibliothèque (`depot_symboles`) ; 409 (`existe`) : déjà là
  ou défini dans un autre fichier, à confirmer par `remplacer` ;
- `POST /profils/{code}/editeur-symboles/supprimer` (écriture ; corps `code`, `confirmer`) : retire le symbole de
  `symboles/editeur.yaml` (`action` : `supprime`, ou `original` quand il remplaçait celui d'un autre fichier) ; 409
  (`utilise`) : posé dans des projets, à confirmer.

Les lectures ne touchent ni au disque ni à la base.
"""

from typing import Any

from fastapi import Body, FastAPI
from sqlalchemy import select

from tableau.api_atelier import _bibliotheque_disque, _definitions, _profil
from tableau.api_connexion import refus_http
from tableau.constats import texte_erreur
from tableau.db.depot import ErreurDepot

FICHIER = "bibliotheque/symboles/editeur.yaml"
"""Fichier où l'éditeur de symboles écrit, relatif au profil."""


def _symbole_base(sy):
    """Symbole de la base → `schema.Symbole` (profil sans dossier lisible : la fiche de la base)."""
    from tableau.bibliotheque.schema import PortSymbole, Symbole

    return Symbole.model_construct(
        code=sy.code, definition=sy.definition.code if sy.definition else "", nom=dict(sy.nom or {}),
        geometrie=sy.geometrie, grille=sy.grille, representation=sy.representation, variantes=list(sy.variantes or []),
        dessins=dict(sy.dessins or {}), transformations={k: tuple(v) for k, v in (sy.transformations or {}).items()},
        image_contacts=sy.image_contacts, ref_iec60617=sy.ref_iec60617, origine=sy.origine, attribution=sy.attribution,
        ports=[PortSymbole(nom=p.nom, x=p.x, y=p.y, direction=p.direction, point=p.point_logique) for p in sy.ports])


def installer(app: FastAPI, L, E) -> None:
    @app.get("/profils/{code}/editeur-symboles")
    def contexte(code: str, s: L) -> dict[str, Any]:
        """Ce que l'éditeur de symboles propose pour ce profil, et les symboles de sa bibliothèque."""
        from tableau.bibliotheque.dessin_symbole import lire_boite
        from tableau.bibliotheque.svg import contenu_sur
        from tableau.db.bibliotheque import Symbole
        from tableau.db.depot_ecriture_profil import dossier_ecriture
        from tableau.db.depot_symboles import nature_symbole

        p = _profil(s, code)
        raison = None
        try:
            dossier_ecriture(p)
        except ErreurDepot as exc:
            raison = texte_erreur(exc)
        biblio = _bibliotheque_disque(p)
        symboles = []
        for sy in s.scalars(select(Symbole).where(Symbole.profil_id == p.id).order_by(Symbole.code)):
            o = biblio.origines.get(f"symboles {sy.code}") if biblio is not None else None
            symboles.append({
                "code": sy.code, "nom": sy.nom or {}, "definition": sy.definition.code if sy.definition else None,
                "representation": sy.representation, "version": sy.version,
                "fichier": o.relative_to(biblio.dossier).as_posix() if o is not None else None,
                "nature": nature_symbole(biblio, sy.code) or "base",
                "apercu": {"boite": lire_boite(sy.geometrie), "contenu": contenu_sur(sy.geometrie)}})
        return {"profil": p.code, "langues": p.organisation.langues, "ecriture_profil": raison is None, "raison": raison,
                "definitions": _definitions(s, p), "fichier": FICHIER, "symboles": symboles}

    @app.get("/profils/{code}/editeur-symboles/symboles/{symbole}")
    def fiche(code: str, symbole: str, s: L) -> dict[str, Any]:
        """Un symbole : sa forme YAML, son dessin en formes, son fichier et sa nature."""
        from tableau.bibliotheque.dessin_symbole import lire_dessin, symbole_yaml
        from tableau.db.bibliotheque import Symbole
        from tableau.db.depot_symboles import nature_symbole
        from tableau.schemas.geometrie import variantes_admises

        p = _profil(s, code)
        en_base = s.scalar(select(Symbole).where(Symbole.profil_id == p.id, Symbole.code == symbole))
        biblio = _bibliotheque_disque(p)
        lu = next((x for x in biblio.bibliotheque.symboles if x.code == symbole), None) if biblio is not None else None
        if lu is None and en_base is None:
            raise refus_http(404, "refus.symboles.inconnu", code=symbole)
        fichier, nature, original = None, "base", None
        if lu is not None:
            nature = nature_symbole(biblio, symbole) or "base"
            if (o := biblio.origines.get(f"symboles {symbole}")) is not None:
                fichier = o.relative_to(biblio.dossier).as_posix()
            if (r := biblio.surcharges_symboles.get(symbole)) is not None:
                original = r.origine.relative_to(biblio.dossier).as_posix()
        else:
            lu = _symbole_base(en_base)
        forme = symbole_yaml(lu)
        return {"code": symbole, "symbole": forme, "dessin": lire_dessin(lu.geometrie),
                "dessins": {lettre: lire_dessin(d) for lettre, d in sorted((lu.dessins or {}).items())},
                "image_contacts": lire_dessin(lu.image_contacts) if lu.image_contacts else None, "fichier": fichier,
                "nature": nature, "original": original, "admises": list(variantes_admises(lu.variantes)),
                "enregistrement": "surcharge" if nature in ("fichier", "surcharge") else "editeur"}

    @app.post("/profils/{code}/editeur-symboles/valider")
    def valider(code: str, s: L, corps: dict[str, Any] = Body()) -> dict[str, Any]:
        """Symbole saisi (`symbole` en forme YAML, `dessin` : formes et cadre ; `dessins` : ceux du dessin propre à une
        variante, par lettre ; `image_contacts` : ceux de l'image des contacts) contrôlé sans rien écrire : erreurs du
        schéma et du dessin, puis contrôles de la bibliothèque avec le reste du profil ; géométrie et forme YAML."""
        from tableau.bibliotheque.controle import verifier_bibliotheque
        from tableau.bibliotheque.dessin_symbole import symbole_yaml
        from tableau.bibliotheque.schema import Bibliotheque
        from tableau.constats import Gravite
        from tableau.db.depot_symboles import construire
        from tableau.ecriture_yaml import texte_yaml

        p = _profil(s, code)
        try:
            sy = construire(corps.get("symbole") or {}, corps.get("dessin"), corps.get("dessins"), corps.get("image_contacts"))
        except ErreurDepot as exc:
            return {"valide": False, "erreurs": [texte_erreur(exc)], "avertissements": [], "yaml": None, "geometrie": None}
        erreurs: list[str] = []
        avertissements: list[str] = []
        biblio = _bibliotheque_disque(p)
        if biblio is not None:
            b = biblio.bibliotheque
            symboles = [sy if x.code == sy.code else x for x in b.symboles]
            if all(x.code != sy.code for x in b.symboles):
                symboles.append(sy)
            complete = Bibliotheque(**{**{k: getattr(b, k) for k in Bibliotheque.model_fields}, "symboles": symboles})
            for c in verifier_bibliotheque(complete, None, p.organisation.langues):
                if c.objet != sy.code:
                    continue
                (erreurs if c.gravite is Gravite.ERREUR else avertissements).append(c.texte())
        return {"valide": not erreurs, "erreurs": erreurs, "avertissements": avertissements, "code": sy.code,
                "geometrie": sy.geometrie, "yaml": texte_yaml({"symboles": [symbole_yaml(sy)]})}

    @app.post("/profils/{code}/editeur-symboles/symboles")
    def enregistrer(code: str, s: E, corps: dict[str, Any] = Body()) -> dict[str, Any]:
        """Écrit le symbole dans `bibliotheque/symboles/editeur.yaml` du profil et recharge la bibliothèque. Corps :
        `symbole` (forme YAML), `dessin` (`formes`, `boite` : sa géométrie est écrite ici ; absent : `geometrie` du
        symbole), `dessins` (lettre de variante → `formes`, `boite` : dessin propre à la variante ; `null` le retire),
        `image_contacts` (`formes`, `boite`), `remplacer`. 409 (`existe`) : déjà dans le fichier ou défini dans un autre, à confirmer ; 422 :
        refus (profil en lecture seule, symbole invalide, rechargement refusé)."""
        from tableau.api_schemas import _ecrit_profil
        from tableau.db.depot_symboles import ecrire_symbole

        p = _profil(s, code)
        symbole = corps.get("symbole") or {}
        r = ecrire_symbole(s, p, symbole, corps.get("dessin"), bool(corps.get("remplacer")), corps.get("dessins"),
                           corps.get("image_contacts"))
        return {"code": symbole.get("code"), "action": r.action, **_ecrit_profil(r)}

    @app.post("/profils/{code}/editeur-symboles/supprimer")
    def supprimer(code: str, s: E, corps: dict[str, Any] = Body()) -> dict[str, Any]:
        """Retire le symbole `code` de `symboles/editeur.yaml` (`action` : `supprime`, ou `original` : le symbole de
        l'autre fichier reprend effet). 409 (`utilise`) : posé dans des projets, à confirmer (`confirmer`)."""
        from tableau.api_schemas import _ecrit_profil
        from tableau.db.depot_symboles import supprimer_symbole

        p = _profil(s, code)
        symbole = str(corps.get("code") or "")
        r = supprimer_symbole(s, p, symbole, bool(corps.get("confirmer")))
        return {"code": symbole, "action": r.action, "projets": r.projets, **_ecrit_profil(r)}
