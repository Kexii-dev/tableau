"""API des pages et de l'éditeur : lecture des pages (SVG) et écriture pour l'éditeur ;
éditeur de bornier (`/appareils/{id}/bornier`, ponts, réserve, numérotation, déplacement, borne principale,
article de plusieurs bornes, propriétés de plusieurs bornes `PATCH /appareils/{id}/bornes`, suppression d'une borne ou
d'une broche `DELETE /fonctions/{id}`) ;
numérotation des liaisons (`/projets/{id}/numeroter-liaisons`, corps `{"mode": "manquants"|"tout", "pages", "simuler"}`) ;
navigateur des connexions (`GET /projets/{id}/connexions`, vue arbre `GET /projets/{id}/connexions/arbre`, propriétés `PATCH /projets/{id}/connexions`, corps
`{"connexions": [[de, vers]…], "numero", "couleur", "section", "type_conducteur"}`) et des interruptions
(`GET /projets/{id}/interruptions`) ;
numérotation des repères d'appareil (`/projets/{id}/numeroter-reperes`, corps `{"mode", "structure", "simuler"}`, et pour
une sélection `pages`, `appareils`) ; édition en masse des propriétés d'appareils et de câbles (`PATCH /projets/{id}/appareils`,
corps `{"appareils": [...], "valeurs": {...}}`, tout ou rien) ;
rechercher et remplacer dans le projet, comme EPLAN (`GET /projets/{id}/rechercher?terme=…` (`tri`), liste en CSV
`GET /projets/{id}/rechercher.csv`, `POST /projets/{id}/remplacer`,
`tableau.db.recherche`) ; propriétés écrites près d'un symbole (`GET /placements/{id}/proprietes_affichees`, réglées par
`textes` de `PATCH /placements/{id}` : `proprietes`, `position`, `alignement`) ;
navigateur des potentiels (`GET /projets/{id}/potentiels`, modification d'un potentiel `PATCH /projets/{id}/potentiels/{numero}` :
`nom`, `nature`, `role` ou `type`, `tension`, `couleur`, `section`, écrits sur ses points de définition), de câbles (`GET /projets/{id}/cables`) et de
fiches (`GET /projets/{id}/fiches`) ;
macros (`POST /pages/{id}/macros`, `POST /projets/{id}/macros` pour une macro de page), bords de macro (Makrokasten :
`POST /pages/{id}/bords_macro`, `PATCH|DELETE /bords_macro/{id}`, `GET /projets/{id}/bords_macro`, objets affectés à la
main `GET|PUT|DELETE /bords_macro/{id}/objets`), création d'une
macro depuis les bords d'un nom (`GET /bords_macro/{id}/macro`) ou d'une macro de boîte noire
(`GET /boites_noires/{id}/macro`), écrite dans le profil puis rechargée (`POST` sur les mêmes chemins, comme EPLAN
écrit dans la bibliothèque de macros), et mise à jour des
macros insérées (`GET /projets/{id}/insertions`, `POST /insertions/{id}/actualiser` (échange de variante, autre jeu de valeurs), `GET /insertions/{id}/choix`,
`POST /projets/{id}/insertions/actualiser`, `DELETE /insertions/{id}`), objets de remplacement posés sur une page
(`GET /pages/{id}/remplacements`) et objets d'une insertion (`GET /insertions/{id}/objets`) ;
boîtes noires (`POST /pages/{id}/boites_noires`, `PATCH|DELETE /boites_noires/{id}` : position et taille)
et leurs points de connexion d'appareil (`POST /boites_noires/{id}/points`, `PATCH|DELETE /points_appareil/{id}`) et
symboles posés dedans (`POST /boites_noires/{id}/symboles`) ;
câbles (`POST|GET /projets/{id}/cables`, `GET|PATCH /appareils/{id}/cable`, câbles automatiques
`POST /projets/{id}/generer-cables` et `POST /projets/{id}/supprimer-cables-automatiques`, section alternative d'un
conducteur `PATCH /conducteurs/{id}`, article de câble confectionné tiré du
schéma `GET /appareils/{id}/article_cable`, écrit dans le profil `POST /appareils/{id}/article_cable`), traits de définition de câble
(`POST /pages/{id}/definitions_cable`, `PATCH|DELETE /definitions_cable/{id}`), symboles de blindage
(`POST /pages/{id}/blindages`, `PATCH|DELETE /blindages/{id}`), affectation des conducteurs
(`POST /appareils/{id}/affecter` automatique, `POST|DELETE /conducteurs/{id}/affectation` à la main, `POST /conducteurs/{id}/echanger`
échange de deux conducteurs, `POST /appareils/{id}/changer_article` d'un câble avec `correspondances`) ; fonction externe
`PATCH /fonctions/{id}/externe` ;
fiches (`POST|GET /projets/{id}/fiches`, éditeur de fiche `GET /appareils/{id}/fiche`, `POST /appareils/{id}/broches`,
fiches de plusieurs appareils `POST|DELETE /appareils/{id}/apparier`, connecteur de câble enfiché
`POST /appareils/{id}/enficher`) ; vues d'ensemble de tout appareil
(`POST /pages/{id}/vue_ensemble` avec `appareil`), renvois de paires (`type_representation` de `POST /pages/{id}/placements`,
`POST /pages/{id}/boites_noires`, `PATCH /placements/{id}`, `PATCH /boites_noires/{id}` ; renvoi de paire d'une fonction
d'un autre repère : `repere_affiche` et `fonction_affichee` de `PATCH /placements/{id}` et `PATCH /boites_noires/{id}` ; affichage des renvois croisés
`affichage_renvois` : automatique, jamais, toujours), représentations d'un appareil
(`GET /appareils/{id}/representations`) ;
automates (`POST|GET /projets/{id}/automates`, liste des entrées-sorties d'une carte `GET|PATCH /appareils/{id}/automate`,
`POST /appareils/{id}/points_automate`, saisie d'un point `PATCH /points_automate/{id}`, `POST /projets/{id}/adresser`,
vue d'ensemble automate `POST /pages/{id}/vue_ensemble`, configuration en AutomationML
`GET /projets/{id}/automates.aml`, import AutomationML `POST /projets/{id}/automates.aml` (corps : le fichier,
`?simuler=true`, `?station=`, `?changer_articles=true`), import d'une table de mnémoniques ou d'une liste d'affectation SDF, SEQ, ASC
`POST /projets/{id}/mnemoniques`, liste d'affectation `GET /projets/{id}/liste_affectation`, mnémoniques automatiques
`POST /projets/{id}/mnemoniques_automatiques`, déplacer des entrées-sorties `POST /projets/{id}/deplacer_points_automate`,
import d'appareils d'un tableur `POST /projets/{id}/appareils_tableur[/apercu]` (corps : le fichier ; `?format=`,
`?affectation=` JSON, `?schema=`, `?enregistrer=`, `?simuler=true`), conception thermique `GET /projets/{id}/thermique`,
réglages par CPU `GET /projets/{id}/stations` et `PATCH /projets/{id}/stations/{station}` (`cpu`, `format`), changement
d'article d'une carte `POST /appareils/{id}/changer_article` (`article`, `simuler`), topologie de bus
`GET /projets/{id}/bus` (liaisons saisies et déduites du schéma, réseaux physiques), liaisons de bus `POST /projets/{id}/liaisons_bus` (`a`, `b`, `cable`),
`PATCH|DELETE /liaisons_bus/{id}`) ;
DXF, comme EPLAN : export d'une page `GET /pages/{id}.dxf` (`?reel=true` : implantation en mm réels), de pages
`GET /projets/{id}/dxf` (zip ; `?structure=`, `?page=` répétable), import en dessin libre `POST /pages/{id}/dxf`
sur toute page de dessin, schéma compris (corps : le fichier ; `?x=`, `?y=`, `?echelle=`, `?calque=` répétable, `?simuler=true`) ;
échange XML du projet entier : `GET /projets/{id}/projet.xml` (`?revisions=true` : avec les révisions figées),
import `POST /profils/{code}/projets.xml?code_projet=NOUVEAU` (corps : le fichier ; `?titre=`, `?simuler=true`), fusion dans
un projet existant `POST /projets/{id}/projet.xml` (`?pages_existantes=refuser|ajouter|ecraser`, `?simuler=true`) ;
implantation 2D (navigateur d'implantation `GET|PATCH /pages/{id}/implantation` : échelle, cotes, appareils du lieu de
montage placés ou non ; `POST /pages/{id}/implantation` place un appareil ou une fonction, `POST /pages/{id}/objets_implantation`
pose une armoire, une plaque, un rail ou une goulotte, `PATCH|DELETE /placements_implantation/{id}` (dont `rotation` : 0, 90, 180, 270, et `degagements` : dégagements de
montage propres au placement `{haut, bas, gauche, droite}`, null : ceux de l'article),
`POST /objets_implantation/{id}/accessoires` pose un accessoire de rail (butée, plaque d'extrémité, séparateur),
`PATCH|DELETE /accessoires_implantation/{id}`, pose assistée (`centrer`, `longueur: "auto"` à la pose ;
`POST /objets_implantation/{id}/centrer`, `GET /pages/{id}/implantation/longueur_libre`, `POST /pages/{id}/implantation/aligner`,
`POST /objets_implantation/{id}/serrer` : aligner sans écart, `POST /pages/{id}/implantation/dimensions` : mettre à jour les
dimensions des placements),
jeux de barres (`type: jeu_barres` : `poles`, `entraxe`, `barre_hauteur`, `barre_epaisseur`, `supports`, `article_support`,
`courant`, à la pose et en `PATCH /objets_implantation/{id}` ; `adaptateur` et `poles` — pôles pris, `L1`, `L2-L3`,
`L1+N` (non consécutifs), vide : par défaut — d'un appareil posé sur des barres, à la pose et en `PATCH /placements_implantation/{id}`) ; liaisons par barre de phase : `GET|POST /projets/{id}/barres_phase`,
`PATCH|DELETE /barres_phase/{id}` ; articles du projet sans appareil (fournitures) : `GET|POST /projets/{id}/fournitures`,
`PATCH|DELETE /fournitures/{id}` ; navigateur de nomenclature : `GET /projets/{id}/navigateur_nomenclature`,
`PATCH /articles_fonction/{id}` (quantité) ;
`PATCH|DELETE /objets_implantation/{id}` : position, longueur, taille, `article` (changer l'article, vide : aucun),
`portee` d'une zone interdite (`percage`, `placement` : zone verrouillée, `tout`), `legende` d'une plaque ou d'une porte
(`fenetre`, `page`, vide : aucune ; `legende_x`, `legende_y` : position de la légende de fenêtre) ; `vue` de la page : face, porte, gauche, droite ;
`article` (rang) de l'article placé ; accessoires proposés : `GET|POST /objets_implantation/{id}/propositions`,
`GET|POST /placements_implantation/{id}/propositions`, ou `accessoires: true` à la pose) ; Pro Panel, étape 1 : modèle 3D
du lieu de montage `GET /pages/{id}/3d` (scène JSON, contrôles 3D) et `GET /pages/{id}.glb` (glTF binaire, modèles 3D d'article compris ; `GET /pages/{id}.step` : STEP AP214 en boîtes,
`?porte_ouverte=true`) ; Pro Panel, étape 2 : routage des fils du lieu de montage `POST /pages/{id}/routage` (corps
facultatif : `reserve`, `distance_max`, `longueur_supplementaire`, mm) et `GET /pages/{id}/routage` (état : absent, à jour,
périmé ; fils avec longueur, chemin, points 3D ; remplissage des goulottes), chemins de routage (`type: chemin` de
`POST /pages/{id}/objets_implantation`, `z`, `z2`, `section_utile` aussi en `PATCH /objets_implantation/{id}`) ; Pro Panel,
étape 3 : usinages des pièces du lieu de montage `GET /pages/{id}/usinages` (plaque, porte, parois ; gabarits de perçage
des articles et découpes posées à la main, `forme` `ronde` ou `rectangulaire` d'une découpe ; contrôles), plan de perçage
`GET /pages/{id}/usinages/{piece}.svg`, exports de fabrication `GET /pages/{id}/usinages/{piece}.dxf`,
`GET /pages/{id}/usinages.csv` (`?piece=`) et `GET /pages/{id}/usinages.zip` ; suite : fichiers d'une machine d'usinage
`GET /pages/{id}/usinages.nc?machine=` (post-processeur du standard : G-code ISO 6983, gabarit de lignes, CSV, DXF),
gabarit de perçage PDF 1:1 `GET /pages/{id}/usinages.pdf` (`?piece=`) ; confection des fils : machines de fils du
standard `GET /projets/{id}/machines_fils`, fichier d'une machine `GET /projets/{id}/fils_machine?machine=` ;
topologie entre armoires (module Topology d'EPLAN) : page de type `topologie` (échelle), réseau
`POST /pages/{id}/objets_topologie` (`type` point, chemin, cible), `PATCH|DELETE /objets_topologie/{id}`, réseau et routage
mémorisé `GET /projets/{id}/topologie`, commande Router `POST /projets/{id}/topologie/router` ;
types de page : schéma unifilaire (`POST /pages/{id}/placements` avec `conducteurs`, `PATCH /placements/{id}`),
page de garde (`POST /projets/{id}/pages` avec `type: garde` et `formulaire`) et dessin libre
(`POST /pages/{id}/objets` : texte, note, cadre, ligne, rectangle, cercle, ellipse, polyligne ;
`PATCH /objets/{id}` : contenu, textes multilingues `textes`, taille, style et épaisseur du trait, hauteur `taille_texte`,
`angle` et `alignement` (gauche, centre, droite) d'un texte, `rempli` d'une forme fermée, `fleches` (debut, fin, deux)
d'une ligne ou d'une polyligne ouverte) ;
rapports en pages (`GET|POST /projets/{id}/rapports`, `POST /projets/{id}/rapports/actualiser`,
`POST /rapports/{id}/generer`, `POST /rapports/{id}/figer`, `DELETE /rapports/{id}`), rapports intégrés posés dans une
page (`POST /pages/{id}/objets` avec `type: rapport`, `GET /projets/{id}/rapports/integres`, `POST /objets/{id}/actualiser`) et PDF du projet (`GET /projets/{id}/pdf?structure=+S01`).

projet et structure, comme EPLAN : création d'un projet `POST /profils/{code}/projets` (droit `projet.creer`),
code du projet `PATCH /projets/{id}` (`code`), suppression `GET /projets/{id}/suppression` (bilan) puis
`DELETE /projets/{id}` (`confirmation` : le code retapé, droit `projet.supprimer`), passage au standard actif
`GET|POST /projets/{id}/standard` ; repères de structure `POST /projets/{id}/structures` et
`PATCH /projets/{id}/structures/{repère}` (renommer, décrire), `DELETE /projets/{id}/structures/{repère}` (inutilisé),
`POST /projets/{id}/structures-inutilisees`, `POST /projets/{id}/structures/{repère}/deplacer`,
`POST /projets/{id}/structures-trier` ;
révisions du projet : `POST /projets/{id}/revisions` (ouvrir), `POST /revisions/{id}/figer` (constats avec leur état
traité), `POST /revisions/{id}/viser`.

utilisateurs, droits et verrous (`GET /droits`, `GET /roles` et `GET /utilisateurs` avec leurs affectations sous le
droit `administration`, rôle donné pour tout, un projet ou une structure `POST /utilisateurs/{identifiant}/affectations`, `DELETE /affectations/{id}`,
`GET /projets/{id}/verrous`, `POST|DELETE /projets/{id}/verrou`, `POST|DELETE /pages/{id}/verrou`,
`POST|DELETE /appareils/{id}/verrou` : réservation d'un appareil, bornier, câble ou fiche).

travail à plusieurs, comme EPLAN : `GET /projets/{id}/evenements` (Server-Sent Events) signale en direct
chaque commit (projet, pages, appareils et objets touchés, auteur) et chaque verrou pris ou rendu ;
un refus de verrou (409) nomme le `detenteur`, la `cible` et `pris_le` ; les horodatages de l'API (verrous, événements, messages
traités) sont en ISO 8601 avec fuseau.

gestion des messages, comme EPLAN : les constats du schéma portent `traite`, `commentaire`,
`traite_par`, `traite_le` ; `GET /projets/{id}/messages` (marquages, `?sans_objet=true`),
`POST /projets/{id}/messages` (traiter : `regle`, `objet`, `message`, `commentaire`, `portee` `tous` ou `schema` :
pour tous les schémas de vérification ou pour le seul schéma du projet),
`DELETE /messages/{id}` (rouvrir), `DELETE /projets/{id}/messages/sans-objet` (nettoyer).

révisions de page, vérifié et validé, comme EPLAN : `GET /projets/{id}/revisions` (chaque révision avec `verifie_par`,
`verifie_le`, `valide_par`, `valide_le` et ses révisions de page `pages` : page, indice propre, champs changés),
`GET /pages/{id}/revisions` (indice de la page, indice en cours, historique), vérifié / validé de la page saisis à tout
moment (`GET|PATCH /pages/{id}/verification`), `POST /revisions/{id}/verifier` et
`POST /revisions/{id}/valider` (corps facultatif : `page`, `par`, `le` ; droits `revision.verifier`, `revision.valider`).
Description et motif de la modification de chaque page révisée (lot B3) : corps facultatif de `POST /revisions/{id}/figer`
(`motif`, `pages` : `{page: {description, motif}}`), `PATCH /revisions/{id}/pages/{page}` ensuite.
Commentaires de relecture : `GET|DELETE /projets/{id}/commentaires`, `POST /pages/{id}/commentaires`,
`PATCH|DELETE /commentaires/{id}`, `POST /commentaires/{id}/reponses`, import des annotations d'un PDF relu
`POST /projets/{id}/commentaires.pdf` (corps `application/pdf`, `?remplacer=true`).

variantes de symbole A à H, comme EPLAN : `POST /pages/{id}/placements` et `PATCH /placements/{id}` acceptent
`variante` (A à D tournées de 0, 90, 180, 270°, E à H les mêmes en miroir) à la place de `rotation` et `miroir` ;
points de connexion de ce qu'on va poser, relatifs au point d'insertion (repères d'alignement de l'éditeur, rien
n'est écrit) : `POST /pages/{id}/points_pose` (corps d'un placement, ou d'une macro avec `code`) ;
remplacer le symbole d'une représentation posée (« Symbol austauschen » d'EPLAN) : `symbole` de `PATCH /placements/{id}`
(un symbole de la même fonction, sans plus de points de connexion ; variante gardée si admise, sinon A) ;
un symbole de liaison (`POST /pages/{id}/liaisons`, `PATCH /liaisons/{id}`) n'admet que A à D ; il porte aussi l'ordre de
câblage choisi au nœud, `cibles` (`droite,bas` : 1re et 2e cible d'un T, la cible d'un angle ; vide : ordre de lecture).
lignes de liaison dessinées à la main entre deux points de connexion (`POST /pages/{id}/lignes_liaison` : `x1`, `y1`, `x2`,
`y2` ; `PATCH|DELETE /lignes_liaison/{id}`). Les symboles
d'une fonction portent leurs `variantes` admises ; une variante non admise est refusée (422).

vérification en ligne pendant la saisie, comme EPLAN : chaque réponse d'écriture porte l'en-tête
`X-Tableau-Constats` (JSON : liste de `gravite`, `regle`, `message`, `objet`), les constats des règles
réglées « en ligne » dans le schéma de vérification du projet, calculés sur ce que l'écriture touche ;
une erreur non traitée refuse la saisie (422, mêmes constats dans le corps et dans l'en-tête).

L'écriture n'existe que si le serveur est lancé avec `--ecriture` : chaque modification est
attribuée à **l'acteur de la requête** (journal), déclaré par `--acteur` en mode `aucune` ou
utilisateur connecté en mode `mot_de_passe` (`tableau.api_connexion`), et passe par **ses droits**
(refus : 403) et par les **verrous** d'écriture (refus : 409). `GET /config` donne le mode, les
droits de l'acteur et l'utilisateur reconnu ; le schéma d'un projet porte le verrou du projet et
celui de chaque page.
"""

import json
import math
import uuid
from collections.abc import Iterator
from pathlib import Path
from typing import Annotated, Any

from fastapi import Body, Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from tableau.api_connexion import piece_jointe, refus_http
from tableau.constats import LANGUE, dans_les_langues, msg, texte_erreur
from tableau.db.base import horodatage, ouvrir_session
from tableau.db.depot import ErreurDepot
from tableau.db.en_ligne import ErreurEnLigne, constats_signales
from tableau.db.projets import ASPECTS, Appareil, ArticleFonction, Fonction, Pont, Projet, texte_structure
from tableau.db.revisions_pages import verification_page
from tableau.db import depot_barres as dba
from tableau.db import depot_fournitures as dfo
from tableau.db.schemas import (
    STYLES_TRAIT,
    TYPES_PAGE,
    AccessoireImplantation,
    BarrePhase,
    Blindage,
    BoiteNoire,
    BordMacro,
    DefinitionCable,
    DefinitionLiaison,
    DefinitionPotentiel,
    Fourniture,
    InsertionMacro,
    Interruption,
    ModeleRapport,
    LigneLiaison,
    ObjetGraphique,
    ObjetImplantation,
    ObjetTopologie,
    Page,
    PlacementImplantation,
    PlacementSymbole,
    PointAppareil,
    PointCoupure,
    Rapport,
    SymboleLiaison,
)
from tableau.schemas.geometrie import variante as variante_de
from tableau.standard.proprietes import description_definitions

DOSSIER_EDITEUR = Path(__file__).parent / "editeur"
POULS = 15.0
"""Secondes entre deux commentaires `: pouls` du flux d'événements (garde la connexion ouverte)."""
EN_TETE_CLIENT = "X-Tableau-Client"
"""En-tête facultatif d'une écriture : identifiant de l'onglet de l'éditeur, repris dans les événements
du flux en direct pour que l'onglet auteur ne se signale pas sa propre modification."""
EN_TETE_ANNULABLE = "X-Tableau-Annulable"
"""En-tête d'une écriture de l'éditeur : elle rejoint la pile d'annulation de son auteur (`tableau.db.annulation`) ;
valeur : `1`, ou le verbe du libellé (`coller`, `couper`, `dupliquer`…)."""
EN_TETE_GROUPE = "X-Tableau-Groupe"
"""En-tête facultatif : écritures successives d'un même geste (plusieurs objets déplacés ou supprimés), une seule
opération à annuler."""
EN_TETE_CONSTATS = "X-Tableau-Constats"
"""En-tête des réponses d'écriture : constats de la vérification en ligne (JSON, liste)."""
TYPES = {"placements": PlacementSymbole, "liaisons": SymboleLiaison, "lignes_liaison": LigneLiaison, "interruptions": Interruption,
         "definitions": DefinitionPotentiel, "coupures": PointCoupure,
         "definitions_liaison": DefinitionLiaison, "objets": ObjetGraphique, "boites_noires": BoiteNoire,
         "points_appareil": PointAppareil, "definitions_cable": DefinitionCable, "blindages": Blindage, "pages": Page,
         "objets_implantation": ObjetImplantation, "placements_implantation": PlacementImplantation,
         "accessoires_implantation": AccessoireImplantation, "bords_macro": BordMacro, "objets_topologie": ObjetTopologie}


def _ecrit_profil(r) -> dict[str, Any]:
    """Résultat d'une écriture dans le profil (`depot_ecriture_profil.ResultatEcriture`)."""
    return {"fichier": r.relatif, "remplace": r.remplace, "chargement": r.chargement,
            "constats": [_constat(c) for c in r.constats]}


def _constat(c) -> dict[str, Any]:
    """Constat : texte source (`message`), `gabarit`, `parametres` et `texte` dans la langue de la requête."""
    return c.en_donnees()


def _marquage(m) -> dict[str, Any]:
    """Marquage « traité » d'un constat (gestion des messages) ; `portee` : `tous` ou `schema` (`schema` : son code)."""
    return {"id": str(m.id), "regle": m.regle, "objet": m.objet or None, "message": m.message, "gravite": m.gravite,
            "commentaire": m.commentaire, "par": m.modifie_par, "le": horodatage(m.modifie_le),
            "portee": m.portee, "schema": m.schema or None}


def constats_et_messages(session: Session, projet, constats, masquer_traites: bool = False,
                         portee: bool = False) -> list[dict[str, Any]]:
    """Constats avec leur état traité (commentaire, acteur, date) ; `masquer_traites` les retire. `portee` : chacun
    avec `pages` (ids des pages qu'il touche) et `appareil` (repère visé, sinon `null`), pour limiter la liste à des
    pages ou à la sélection de l'éditeur (`PorteeConstats`)."""
    from tableau.db.controles import PorteeConstats
    from tableau.db.messages import messages

    rattache = PorteeConstats(session, projet) if portee else None
    resultat = []
    for m in messages(session, projet, constats):
        if masquer_traites and m.traite:
            continue
        d = _constat(m.constat) | {"numero": m.numero, "traite": m.traite}
        if rattache is not None:
            d |= {"pages": sorted(str(x) for x in rattache.pages(m.constat)), "appareil": rattache.appareil(m.constat.objet)}
        if m.marquage is not None:
            d |= {"marquage": str(m.marquage.id), "commentaire": m.marquage.commentaire,
                  "traite_par": m.marquage.modifie_par, "traite_le": horodatage(m.marquage.modifie_le),
                  "portee": m.marquage.portee, "schema_traite": m.marquage.schema or None}
        resultat.append(d)
    return resultat


def _rapport(r) -> dict[str, Any]:
    from tableau.db.depot_schemas import nom_page

    pages = sorted(r.pages, key=lambda p: p.ordre)
    return {"id": str(r.id), "formulaire": r.formulaire, "numero": r.numero, "structure": r.structure, "filtre": r.filtre,
            "decoupage": r.decoupage, "modele": str(r.modele_id) if r.modele_id else None, "genere_le": horodatage(r.genere_le), "fige": bool(r.fige),
            "pages": [{"id": str(p.id), "nom_complet": nom_page(p)} for p in pages]}


def _modele_rapport(s, m) -> dict[str, Any]:
    from tableau.db import depot_rapports as dr

    r = dr.rapport_du_modele(s, m)
    return {"id": str(m.id), "nom": m.nom, "formulaire": m.formulaire, "numero": m.numero, "structure": m.structure,
            "filtre": m.filtre, "decoupage": m.decoupage, "rapport": str(r.id) if r else None,
            "pages": len(r.pages) if r else 0, "fige": bool(r.fige) if r else False}


def _rapport_integre(o) -> dict[str, Any]:
    """Rapport intégré (objet graphique de type `rapport`) : sa page, son formulaire, son filtre, ses lignes (en tout,
    et celles que son cadre ne montre pas)."""
    from tableau.db.depot_rapports import lignes_visibles
    from tableau.db.depot_schemas import nom_page

    montrees, total = lignes_visibles(o.donnees, o.hauteur)
    return {"id": str(o.id), "page": str(o.page_id), "nom_complet": nom_page(o.page), "formulaire": o.contenu, "filtre": o.filtre,
            "x": o.x, "y": o.y, "largeur": o.largeur, "hauteur": o.hauteur, "lignes": total, "manquantes": total - montrees,
            "genere_le": (o.donnees or {}).get("genere_le")}


def _representation(r) -> dict[str, str]:
    """Type de représentation d'un symbole ou d'une boîte noire, donné seulement s'il n'est pas `principale`."""
    from tableau.db.depot_schemas import type_representation

    t = type_representation(r)
    return {} if t == "principale" else {"representation": t}


def _texte(textes: dict[str, str], langue: str) -> str:
    return dans_les_langues(textes, langue)


def _texte_interface(textes: dict[str, str], langue_projet: str) -> str:
    """Texte multilingue du profil dans la langue de l'interface (`Accept-Language`), sinon celle du projet."""
    return textes.get(LANGUE.get()) or _texte(textes, langue_projet)


def installer(app: FastAPI, fabrique, ecriture: bool) -> None:
    from tableau.db import depot_automates as da
    from tableau.db import depot_boites_noires as dbn
    from tableau.db import depot_cables as dc
    from tableau.db import depot_fiches as df
    from tableau.db import depot_implantation as di
    from tableau.db import depot_macros as dm
    from tableau.db import depot_projets as dp
    from tableau.db import depot_rapports as dr
    from tableau.db import depot_schemas as ds
    from tableau.schemas.rendu import rendre_page

    def lecture(request: Request) -> Iterator[Session]:
        from tableau.db.acces import restreindre_lecture

        s = ouvrir_session(fabrique, "api-lecture")
        s.info["demandeur"] = request.state.acteur
        try:
            restreindre_lecture(s, request.state.acteur)  # lecture filtrée : projets lisibles seulement
            yield s
        finally:
            s.rollback()
            s.close()

    def ecrire(request: Request) -> Iterator[Session]:
        acteur = request.state.acteur
        if not ecriture or not acteur:
            raise refus_http(403, "api.lecture_seule")
        s = ouvrir_session(fabrique, acteur)
        s.info["demandeur"] = acteur
        s.info["client"] = (request.headers.get(EN_TETE_CLIENT) or "")[:64] or None  # onglet : signalement en direct
        if (annulable := request.headers.get(EN_TETE_ANNULABLE)) is not None:  # pile d'annulation de l'éditeur
            from tableau.db.annulation import DEMANDE

            verbe = annulable.strip()[:30]
            s.info[DEMANDE] = {"cle": verbe if verbe.isidentifier() and verbe != "1" else None,
                               "groupe": (request.headers.get(EN_TETE_GROUPE) or "")[:64] or None, "client": s.info["client"]}
        request.state.constats_en_ligne = []
        try:
            yield s
            s.commit()
            request.state.constats_en_ligne = constats_signales(s)
        except Exception as exc:
            s.rollback()
            if isinstance(exc, ErreurEnLigne):
                request.state.constats_en_ligne = exc.constats
            raise
        finally:
            s.close()

    @app.middleware("http")
    async def _en_tete_en_ligne(request: Request, suite):
        """Constats de la vérification en ligne d'une écriture, dans l'en-tête `X-Tableau-Constats`
        (JSON) : liste vide si la saisie ne lève rien, refus (422) si une erreur l'empêche."""
        reponse = await suite(request)
        constats = getattr(request.state, "constats_en_ligne", None)
        if constats is not None:
            reponse.headers[EN_TETE_CONSTATS] = json.dumps([_constat(c) for c in constats])
        return reponse

    def qui(s: Session) -> str | None:
        """Acteur de la requête (`api_connexion.Garde`), pas celui de la session de lecture."""
        return s.info.get("demandeur")

    L = Annotated[Session, Depends(lecture)]
    E = Annotated[Session, Depends(ecrire, scope="function")]
    """Session d'écriture : le commit (et la vérification en ligne qu'il déclenche) a lieu avant la
    réponse, pour qu'un refus devienne un 422 et que les constats partent avec elle."""
    class Corps(dict):
        """Corps JSON d'une écriture : un champ attendu absent (`corps["x"]`) est un refus (422), pas une erreur du
        serveur (500)."""

        def __getitem__(self, cle):
            try:
                return super().__getitem__(cle)
            except KeyError:
                raise refus_http(422, "api.champ_attendu", champ=cle) from None

    def _corps(corps: Annotated[dict[str, Any], Body()]) -> Corps:
        return Corps(corps)

    def _corps_facultatif(corps: Annotated[dict[str, Any] | None, Body()] = None) -> Corps:
        return Corps(corps or {})

    B = Annotated[Corps, Depends(_corps)]
    BF = Annotated[Corps, Depends(_corps_facultatif)]
    """Corps facultatif (absent : vide)."""

    @app.exception_handler(ErreurDepot)
    def _refus(_request: Request, exc: ErreurDepot) -> JSONResponse:
        return JSONResponse({"detail": texte_erreur(exc),
                             "constats": [_constat(c) for c in exc.constats]}, status_code=422)

    from tableau.db.acces import ErreurDroit
    from tableau.db.depot_ecriture_profil import ErreurExiste, ErreurUtilise
    from tableau.db.verrous import ErreurVerrou

    @app.exception_handler(ErreurUtilise)
    def _refus_utilise(_request: Request, exc: ErreurUtilise) -> JSONResponse:
        """Gestion des articles : l'article à masquer ou supprimer est employé par des projets (409, `utilise` : leurs
        codes) ; l'éditeur demande confirmation, puis rejoue la demande avec `confirmer`."""
        return JSONResponse({"detail": texte_erreur(exc), "constats": [], "utilise": exc.projets}, status_code=409)

    @app.exception_handler(ErreurExiste)
    def _refus_existe(_request: Request, exc: ErreurExiste) -> JSONResponse:
        """Écriture dans le profil : l'élément est déjà dans le fichier visé (409) ; l'éditeur demande confirmation, puis
        rejoue la demande avec `remplacer`."""
        return JSONResponse({"detail": texte_erreur(exc), "constats": [], "existe": True, "fichier": exc.fichier},
                            status_code=409)

    @app.exception_handler(ErreurDroit)
    def _refus_droit(_request: Request, exc: ErreurDroit) -> JSONResponse:
        return JSONResponse({"detail": texte_erreur(exc), "constats": [], "droit": True}, status_code=403)

    from tableau.db.acces import ErreurDernierAdministrateur

    @app.exception_handler(ErreurDernierAdministrateur)
    def _refus_dernier_admin(_request: Request, exc: ErreurDernierAdministrateur) -> JSONResponse:
        """Retirer le dernier administrateur actif éteindrait la gestion des droits : conflit (409), pas un défaut
        de droit."""
        return JSONResponse({"detail": texte_erreur(exc), "constats": [], "dernier_administrateur": True},
                            status_code=409)

    @app.exception_handler(ErreurVerrou)
    def _refus_verrou(_request: Request, exc: ErreurVerrou) -> JSONResponse:
        """Conflit de saisie (409) : de quoi remplir le dialogue de conflit de l'éditeur, comme le dialogue
        « Mehrbenutzer-Konflikt » d'EPLAN (qui travaille sur ces données : identifiant, nom, courriel), et de quoi
        reprendre le verrou (`portee`, `cible_id`) pour qui en a le droit."""
        from tableau.constats import traduit
        from tableau.db.verrous import feminin

        return JSONResponse({"detail": texte_erreur(exc), "constats": [], "verrou": True, "detenteur": exc.detenteur,
                             "cible": traduit(exc.cible) if exc.cible else exc.cible, "cible_feminin": feminin(exc.cible),
                             "pris_le": horodatage(exc.pris_le), "portee": exc.portee,
                             "cible_id": str(exc.cible_id) if exc.cible_id else None,
                             "utilisateur": _detenteur(exc.detenteur)}, status_code=409)

    def _detenteur(identifiant: str | None) -> dict[str, Any] | None:
        """Nom et courriel du détenteur d'un verrou, s'il est un utilisateur connu de la base."""
        if not identifiant:
            return None
        from sqlalchemy import select

        from tableau.db.modeles import Utilisateur

        s = ouvrir_session(fabrique, "api-lecture")
        try:
            u = s.scalars(select(Utilisateur).where(Utilisateur.identifiant == identifiant)).first()
            return {"identifiant": u.identifiant, "nom": u.nom, "courriel": u.courriel} if u is not None else None
        finally:
            s.rollback()
            s.close()

    def objet(s: Session, modele, ident: str):
        """Objet désigné par la requête ; illisible pour l'acteur (autre projet, structure hors de ses rôles) :
        404, comme un objet inconnu (rien ne révèle son existence)."""
        from tableau.db.acces import lisible

        try:
            o = s.get(modele, uuid.UUID(ident))
        except (ValueError, ErreurDroit):
            o = None
        if o is not None and not lisible(s, o):
            o = None
        if o is None:
            raise refus_http(404, "api.objet_inconnu", type=modele.__tablename__, ident=ident)
        return o

    def projet_entier(s: Session, ident: str) -> Projet:
        """Projet d'une opération qui porte sur tout le projet (traduction, numérotation, import, fusion…) : l'acteur
        doit le lire **en entier**, sinon 403. La session d'écriture n'est pas filtrée : sans ce contrôle, une
        simulation (`simuler`, rien d'écrit donc rien vérifié par le journal) ou le rapport d'une écriture montrerait
        les textes et repères des structures qu'il ne lit pas."""
        from tableau.db.acces import exiger_lecture_entiere

        p = objet(s, Projet, ident)
        exiger_lecture_entiere(s, p)
        return p

    def ok(o) -> dict[str, str]:
        return {"id": str(o.id)}

    def nombre(corps: dict[str, Any], cle: str) -> float:
        try:
            v = float(corps[cle])
        except (KeyError, TypeError, ValueError):
            v = math.nan
        if not math.isfinite(v):  # `nan`, `inf`, `1e400` : refus, pas d'erreur 500 plus loin (int(), JSON)
            raise refus_http(422, "api.nombre", cle=cle)
        return v

    def nombre_facultatif(corps: dict[str, Any], cle: str) -> float | None:
        return None if corps.get(cle) in (None, "") else nombre(corps, cle)

    @app.get("/", include_in_schema=False)
    @app.get("/editeur", include_in_schema=False)
    def editeur_racine() -> RedirectResponse:
        """L'adresse du serveur seule ouvre l'éditeur (plutôt qu'un 404)."""
        return RedirectResponse("/editeur/")

    @app.get("/favicon.ico", include_in_schema=False)
    def favicon() -> FileResponse:
        """Icône de l'éditeur à la racine, où les navigateurs la cherchent (sans connexion : `api_connexion.LIBRES`)."""
        return FileResponse(DOSSIER_EDITEUR / "favicon.ico", media_type="image/x-icon",
                            headers={"Cache-Control": "public, max-age=86400"})

    class _FichiersEditeur(StaticFiles):
        """Fichiers de l'éditeur revalidés à chaque chargement (ETag, 304 s'ils n'ont pas changé) : sans
        `Cache-Control`, un navigateur peut garder l'ancien JS après une mise à jour du serveur."""

        async def get_response(self, path, scope):
            r = await super().get_response(path, scope)
            r.headers.setdefault("Cache-Control", "no-cache")
            return r

    app.mount("/editeur/", _FichiersEditeur(directory=DOSSIER_EDITEUR, html=True), name="editeur")

    @app.get("/config")
    def config(s: L, projet: str | None = None) -> dict[str, Any]:
        """Mode du serveur et droits de l'acteur : l'éditeur s'y règle (boutons, lecture seule). `droits` :
        ceux pour tout ; avec `?projet=ID`, ceux qu'il a dans ce projet (rôles du projet et de ses structures
        compris : le serveur vérifie chaque écriture selon la structure de l'objet). `portees` : ses rôles
        limités à un projet ou à une structure."""
        from tableau.db.acces import acces

        acteur = qui(s)
        a = acces(s, acteur or "api-lecture")
        pid = None
        if projet:
            try:
                pid = uuid.UUID(projet)
            except ValueError:
                raise refus_http(422, "api.projet_id") from None
        droits = a.droits_projet(pid) if pid else a.droits
        return {"ecriture": bool(ecriture and acteur), "acteur": acteur if ecriture else None,
                "gestion_droits": a.gestion_active,
                "utilisateur": {"identifiant": a.utilisateur.identifiant, "nom": a.utilisateur.nom,
                                "initiales": a.utilisateur.initiales} if a.utilisateur else None,
                "droits": sorted(droits) if ecriture and acteur else [],
                "portees": [{"projet": str(p.projet_id), "code_projet": p.projet, "structure": p.structure,
                             "droits": sorted(p.droits)} for p in a.portees] if ecriture and acteur else []}

    # --- utilisateurs, droits et verrous (modèle §9) --------------------------------

    @app.get("/droits")
    def droits_catalogue() -> list[dict[str, Any]]:
        from tableau.droits import CATALOGUE

        return [{"code": d.code, "domaine": d.domaine, "libelle": d.libelle, "sensible": d.sensible}
                for d in CATALOGUE.values()]

    def exiger_administration(s: Session) -> None:
        """Liste des comptes et des rôles : réservée au droit `administration` (courriels, affectations sur des
        projets que le demandeur ne lit pas). L'éditeur ne les demande que dans la fenêtre d'administration."""
        from tableau.db.acces import acces

        acteur = qui(s)
        if not acces(s, acteur or "api-lecture").a("administration"):
            raise ErreurDroit(msg("acces.refuse", droit="administration", acteur=acteur or "—",
                                  libelle=msg("droit.administration")))

    @app.get("/roles")
    def roles_api(s: L) -> list[dict[str, Any]]:
        from tableau.db.acces import roles

        exiger_administration(s)
        return [{"code": r.code, "nom": r.nom, "droits": list(r.droits)} for r in roles(s)]

    def _affectation(a) -> dict[str, Any]:
        p = a.projet
        return {"id": str(a.id), "role": a.role.code, "projet": str(p.id) if p else None,
                "code_projet": p.code if p else None, "profil": p.profil.code if p else None,
                "structure": a.structure}

    @app.get("/utilisateurs")
    def utilisateurs_api(s: L) -> list[dict[str, Any]]:
        """Utilisateurs, rôles et affectations : chaque rôle pour tout (`projet` vide), pour un projet ou pour
        un repère de structure d'un projet. `roles` et `droits` : ceux qui valent pour tout."""
        from tableau.db.acces import utilisateurs

        exiger_administration(s)
        s.info.pop("projets_lisibles", None)  # la liste des affectations nomme des projets : pas de filtre ici
        return [{"identifiant": u.identifiant, "nom": u.nom, "initiales": u.initiales, "actif": u.actif,
                 "courriel": u.courriel,
                 "roles": sorted({a.role.code for a in u.affectations if a.globale}), "droits": sorted(u.droits),
                 "affectations": [_affectation(a) for a in sorted(
                     u.affectations, key=lambda a: (a.projet is not None, a.projet.code if a.projet else "",
                                                    a.structure or "", a.role.code))]}
                for u in utilisateurs(s)]

    @app.post("/utilisateurs/{identifiant}/affectations")
    def affecter_api(identifiant: str, s: E, corps: B) -> dict[str, Any]:
        """Donne un rôle (droit `administration`). Corps : `role`, `projet` (id ; vide : pour tout),
        `structure` (repère du projet, `=A1` : seulement là)."""
        from tableau.db.acces import affecter_role, role_par_code, utilisateur_par_identifiant

        u = utilisateur_par_identifiant(s, identifiant)
        r = role_par_code(s, str(corps.get("role") or ""))
        p = objet(s, Projet, str(corps["projet"])) if corps.get("projet") else None
        a = affecter_role(s, u, r, p, corps.get("structure") or None)
        return _affectation(a)

    @app.delete("/affectations/{ident}")
    def retirer_affectation_api(ident: str, s: E) -> dict[str, bool]:
        """Retire une affectation de rôle (droit `administration`). Retirer le dernier administrateur actif : 409."""
        from tableau.db.acces import affectation_par_id, retirer_affectation

        retirer_affectation(s, affectation_par_id(s, ident))
        return {"retire": True}

    def _verrou(s: Session, v) -> dict[str, Any]:
        from tableau.db.verrous import expire, nom_cible

        from tableau.constats import traduit

        return {"portee": v.portee, "cible": str(v.cible_id), "cible_nom": traduit(nom_cible(s, v.portee, v.cible_id)),
                "detenteur": v.detenteur, "pris_le": horodatage(v.pris_le), "expire_le": horodatage(v.expire_le),
                "expire": expire(v), "note": v.note}

    @app.get("/projets/{ident}/verrous")
    def verrous_api(ident: str, s: L) -> list[dict[str, Any]]:
        from tableau.db.verrous import verrous_du_projet

        return [_verrou(s, v) for v in verrous_du_projet(s, objet(s, Projet, ident))]

    def _prendre(s: Session, cible, corps: dict[str, Any]) -> dict[str, Any]:
        from tableau.db.verrous import duree_minutes, prendre

        v = prendre(s, cible, qui(s), duree_minutes(nombre(corps, "duree")) if corps.get("duree") else None,
                    bool(corps.get("forcer", False)), corps.get("note"))
        return _verrou(s, v)

    @app.post("/projets/{ident}/verrou")
    def verrouiller_projet(ident: str, s: E, corps: BF) -> dict[str, Any]:
        """Verrouille le projet en écriture. Corps : `duree` (minutes), `forcer`, `note`."""
        return _prendre(s, objet(s, Projet, ident), corps or {})

    @app.delete("/projets/{ident}/verrou")
    def deverrouiller_projet(ident: str, s: E, tout: bool = False, forcer: bool = False) -> dict[str, Any]:
        from tableau.db.verrous import liberer, liberer_tout

        p = objet(s, Projet, ident)
        if tout:
            return {"rendus": liberer_tout(s, p, qui(s))}
        return {"rendus": int(liberer(s, p, qui(s), forcer))}

    @app.post("/pages/{ident}/verrou")
    def verrouiller_page(ident: str, s: E, corps: BF) -> dict[str, Any]:
        """Verrouille une page en écriture (l'éditeur la prend à l'ouverture)."""
        return _prendre(s, objet(s, Page, ident), corps or {})

    @app.delete("/pages/{ident}/verrou")
    def deverrouiller_page(ident: str, s: E, forcer: bool = False) -> dict[str, Any]:
        from tableau.db.verrous import liberer

        return {"rendus": int(liberer(s, objet(s, Page, ident), qui(s), forcer))}

    @app.post("/appareils/{ident}/verrou")
    def verrouiller_appareil(ident: str, s: E, corps: BF) -> dict[str, Any]:
        """Réserve un appareil (bornier, câble, fiche) : l'éditeur le prend à l'ouverture de sa fenêtre
        (propriétés, éditeur de bornier, câble, fiche, automate) et le rend à la fermeture."""
        return _prendre(s, objet(s, Appareil, ident), corps or {})

    @app.delete("/appareils/{ident}/verrou")
    def deverrouiller_appareil(ident: str, s: E, forcer: bool = False) -> dict[str, Any]:
        from tableau.db.verrous import liberer

        return {"rendus": int(liberer(s, objet(s, Appareil, ident), qui(s), forcer))}

    # --- modifications signalées en direct (Server-Sent Events) ------------------------

    @app.get("/projets/{ident}/evenements")
    async def evenements_api(ident: str, request: Request,
                             limite: Annotated[int | None, Query(ge=1)] = None) -> StreamingResponse:
        """Flux `text/event-stream` des modifications et des verrous du projet, au fil des commits
        (`tableau.db.evenements`). Même authentification que le reste (cookie ou Bearer) et droit
        `projet.lire`. Événements `pret`, `modification`, `verrou`, `debordement` (tout recharger) ;
        un commentaire `: pouls` toutes les `POULS` secondes garde la connexion ouverte. `limite` :
        ferme le flux après autant d'événements (scripts, tests)."""
        import asyncio

        from starlette.concurrency import run_in_threadpool

        from tableau.db import evenements as ev

        acteur, jeton = request.state.acteur, getattr(request.state, "jeton", None)

        partielle = False

        def verifier() -> str:
            from tableau.db.acces import acces, lecture_partielle, restreindre_lecture

            nonlocal partielle
            s = ouvrir_session(fabrique, "api-lecture")
            try:
                restreindre_lecture(s, acteur)
                p = objet(s, Projet, ident)  # illisible : 404, comme inconnu
                a = acces(s, acteur or "api-lecture")
                if a.utilisateur is None and a.gestion_active:
                    raise HTTPException(403, texte_erreur(ErreurDroit(msg("acces.lecture_refusee", acteur=acteur))))
                partielle = lecture_partielle(s, p.id)
                return str(p.id)
            finally:
                s.rollback()
                s.close()

        def filtrer(e: dict[str, Any]) -> dict[str, Any] | None:
            """Lecteur d'une partie du projet seulement : l'événement réduit à ce qu'il peut lire."""
            from tableau.db.acces import restreindre_lecture

            s = ouvrir_session(fabrique, "api-lecture")
            try:
                restreindre_lecture(s, acteur)
                return ev.filtrer_evenement(s, e)
            finally:
                s.rollback()
                s.close()

        def session_vivante() -> bool:
            from tableau.db.connexions import resoudre

            if not jeton:
                return True
            s = ouvrir_session(fabrique, "connexion")
            try:
                vivante = resoudre(s, jeton) is not None
                s.commit()
                return vivante
            finally:
                s.close()

        def toujours_autorise() -> bool:
            """Recontrôle avant chaque envoi : session encore ouverte, compte encore actif, projet encore lisible
            (lecture partielle recalculée). Session fermée, compte désactivé ou rôle retiré : le flux se ferme."""
            if not session_vivante():
                return False
            try:
                verifier()
            except (HTTPException, ErreurDepot):
                return False
            return True

        projet_id = await run_in_threadpool(verifier)
        ev.ecouter(fabrique.kw["bind"])
        abonnement = ev.DIFFUSEUR.abonner(projet_id, asyncio.get_running_loop())

        def sse(nom: str, donnees: dict[str, Any], numero: int | None = None) -> str:
            tete = f"id: {numero}\n" if numero is not None else ""
            return f"{tete}event: {nom}\ndata: {json.dumps(donnees, separators=(',', ':'))}\n\n"

        async def flux():
            try:
                yield "retry: 3000\n" + sse("pret", {"projet": projet_id, "acteur": acteur})
                n = 0
                while not await request.is_disconnected():
                    e = await abonnement.suivant(POULS)
                    if e is not None and e.get("type") == ev.ARRET:
                        return  # arrêt du serveur : la connexion se ferme, l'éditeur se reconnectera
                    # Rien ne part sans recontrôle, même sous trafic continu : ni événement, ni débordement, ni pouls.
                    if not await run_in_threadpool(toujours_autorise):
                        yield sse("fin", {"raison": "session expirée"})
                        return
                    if abonnement.deborde:
                        abonnement.deborde = False
                        yield sse("debordement", {"projet": projet_id})
                    if e is None:
                        yield ": pouls\n\n"
                        continue
                    if partielle and (e := await run_in_threadpool(filtrer, e)) is None:
                        continue
                    n += 1
                    yield sse(e["type"], e, n)
                    if limite and n >= limite:
                        return
            finally:
                abonnement.fermer()

        return StreamingResponse(flux(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    # --- lecture ------------------------------------------------------------------

    @app.get("/projets/{ident}/schema")
    def schema(ident: str, s: L) -> dict[str, Any]:
        from tableau.db.verrous import expire, verrous_du_projet

        p = objet(s, Projet, ident)
        sc = ds.calculer_schema(s, p)
        langue = p.langue
        index_macros = dm.index_macros_symbole(s, p)  # macros de symbole proposées dans la sélection de symboles
        # Données du projet dans la langue du projet ; données du profil (noms des fonctions, des visas, des
        # formulaires, des schémas de vérification) dans la langue de l'interface (`Accept-Language`), comme EPLAN.
        interface = LANGUE.get()
        vivants = {(v.portee, v.cible_id): v for v in verrous_du_projet(s, p) if not expire(v)}

        def tenu(portee: str, cible) -> dict[str, Any] | None:
            """Verrou vivant sur cette cible : l'éditeur passe la page en lecture seule et nomme
            le détenteur (comme EPLAN, qui ouvre en lecture ce qu'un autre a verrouillé)."""
            v = vivants.get((portee, cible))
            return None if v is None else {"detenteur": v.detenteur, "pris_le": horodatage(v.pris_le),
                                           "a_moi": v.detenteur == qui(s)}

        from tableau.db.traduction import langues_du_projet
        from tableau.db.depot_organiser import compter_usages_reperes, sous_reperes_utilises

        usages = compter_usages_reperes(s, p)
        sous_utilises = sous_reperes_utilises(p, usages)
        return {
            "projet": {"id": str(p.id), "code": p.code, "titre": p.titre, "langue": langue, "langues": langues_du_projet(p),
                       "cartouches": [c.code for c in dp.moteur_projet(p).standard.cartouches],
                       "types_page": [x for x in TYPES_PAGE if x != "rapport"],  # une page de rapport naît d'un rapport
                       "visas": [{"code": v.code, "libelle": _texte_interface(v.libelle, langue) if v.libelle else v.code}
                                 for v in dp.moteur_projet(p).standard.revision.visas],
                       "formulaires": [{"code": f.code, "libelle": _texte_interface(f.libelle, langue) if f.libelle else f.code,
                                        "usage": f.usage} for f in dp.moteur_projet(p).standard.formulaires],
                       # Propriétés définies par l'utilisateur (nom affiché, type, liste de choix) : dialogues typés.
                       "proprietes_definies": description_definitions(dp.moteur_projet(p).standard, interface, langue)},
            "structures": [{"aspect": r.aspect, "code": r.code, "texte": r.texte, "description": _texte(r.description, langue) if r.description else "",
                            "rang": r.ordre, "utilise": bool(usages.get(r.id)), "usages": usages.get(r.id, 0),
                            "sous_reperes_utilises": r.id in sous_utilises}
                           for r in sorted(p.structures, key=lambda r: (ASPECTS.index(r.aspect), r.ordre, r.code))],
            "pages": [{"id": str(x.id), "nom_complet": ds.nom_page(x), "numero": x.numero, "nom": _texte(x.nom, langue) if x.nom else "",
                       "type": x.type, "structure": texte_structure(x), "rang": sc.rang_page.get(x.id),
                       "echelle": di.texte_echelle(x) if x.type in ("implantation", "topologie") else None,
                       "vue": di.vue(x) if x.type == "implantation" else None, "formulaire": x.formulaire,
                       "cartouche": x.cartouche, "proprietes": x.proprietes or {},
                       "rapport": str(x.rapport_id) if x.rapport_id else None,
                       "verification": verification_page(x),
                       "verrou": tenu("page", x.id)} for x in sc.pages],
            "verrou_projet": tenu("projet", p.id),
            "historique": _historique(s, p.id, qui(s)),
            "rapports": [_rapport(r) for r in dr.rapports(s, p)],
            "rapports_integres": [_rapport_integre(o) for o in dr.rapports_integres(s, p)],
            "modeles_rapports": [_modele_rapport(s, m) for m in dr.modeles(s, p)],
            "insertions": (lambda cache: [_insertion(s, i, cache) for i in dm.insertions(s, p)])({}),
            "appareils": [{"id": str(ap.id), "repere": ap.repere, "libelle": _texte(ap.libelle, langue) if ap.libelle else "",
                           "identifiant": ap.identifiant, "structure": texte_structure(ap), "manuel": ap.repere_manuel,
                           "proprietes": ap.proprietes or {},
                           "article": next((af.article.cle for f in ap.principales for af in f.articles), None),
                           "cable": dc.est_cable(ap), "fiche": df.est_fiche(ap), "automate": da.est_carte(ap),
                           "verrou": tenu("appareil", ap.id),
                           "fonctions": [{"id": str(f.id), "nom": f.nom, "nom_affiche": dp.nom_affiche(f, interface),
                                          "designation": f.designation, "principale": f.est_principale,
                                          "definition": f.definition.code if f.definition else None, "type": f.type,
                                          "externe": bool((f.proprietes or {}).get("externe")),
                                          "graphique": bool((f.proprietes or {}).get("graphique")),
                                          "symboles": [{"code": sy.code, "nom": sy.nom or {}, "representation": sy.representation,
                                                        "variantes": list(sy.admises)}
                                                       for sy in ds.symboles_proposes(s, f)],
                                          "macros": dm.macros_symbole_pour(s, f, index_macros),
                                          "points": [pt.marquage for pt in f.points], "adresse": f.adresse, "mnemonique": f.mnemonique,
                                          "placements": [{"id": str(b.id), "page": str(b.page_id), "type": "boite_noire",
                                                          **_representation(b)}
                                                         for b in sc.representations.get(f.id, [])
                                                         if isinstance(b, BoiteNoire) and b.fonction_id != f.id]  # automate, vue d'ensemble
                                                        + [{"id": str(pl.id), "page": str(pl.page_id), "type": "placement",
                                                            **_representation(pl)}
                                                         for pl in f.placements]
                                                        + [{"id": str(b.id), "page": str(b.page_id), "type": "boite_noire",
                                                            **_representation(b)}
                                                           for b in f.boites_noires]
                                                        + [{"id": str(d.id), "page": str(d.page_id), "type": "definition_cable"}
                                                           for d in f.definitions_cable]
                                                        + [{"id": str(b.id), "page": str(b.page_id), "type": "blindage"}
                                                           for b in f.blindages]
                                                        + [{"id": str(q.id), "page": str(q.page_id), "type": "implantation"}
                                                           for q in f.implantations]}
                                         for f in ap.fonctions]}
                          for ap in sorted(p.appareils, key=lambda a: a.repere)],
            "potentiels": [{"numero": x.numero, "nom": x.libelle, "tension": x.tension, "couleur": x.couleur, "bornes": x.designations}
                           for x in sc.resultat.potentiels],
            "constats": constats_et_messages(s, p, ds.controler_schema(s, p), portee=True),
            "controles": _controles(p),
            "nuages": _depuis_schema(p, sc),
            "traduction_saisie": _traduction_saisie(p),
            "commentaires": _commentaires(s, p),
        }

    def _commentaires(s: Session, p: Projet) -> list[dict[str, Any]]:
        from tableau.db.commentaires import commentaires, en_dict

        return [en_dict(c) for c in commentaires(s, p)]

    def _traduction_saisie(p: Projet) -> dict[str, Any]:
        """Traduction à la saisie : `projet` (réglage du projet, vide : celui du standard) et `active`."""
        from tableau.db.traduction import traduire_a_la_saisie

        return {"projet": p.traduction_saisie, "active": traduire_a_la_saisie(p)}

    def _historique(s: Session, pid, acteur: str | None) -> dict[str, Any]:
        """Haut de la pile d'annulation de l'acteur (libellés d'Annuler et de Rétablir) ; lecture seule : vide."""
        from tableau.db.annulation import historique

        return historique(s, pid, acteur if ecriture else None)

    def _depuis_schema(p: Projet, sc) -> dict[str, Any]:
        """Nuages de révision déjà calculés par le schéma (panneau des révisions de l'éditeur)."""
        from tableau.db.nuages import indice_en_cours, nuages_actifs

        return {"afficher": nuages_actifs(p), "indice": indice_en_cours(p) if sc.nuages else None,
                "total": sum(len(n["zones"]) for n in sc.nuages.values()),
                "pages": [{"page": str(pid), "zones": n["zones"], "champs": n["champs"], "indice": n["indice"]}
                          for pid, n in sc.nuages.items()],
                "revisions": [_revision(r) for r in p.revisions],
                "indices_pages": _indices_pages(p, sc.revisions_pages)}

    def _revision(r) -> dict[str, Any]:
        """Révision du projet avec sa vérification, sa validation et ses révisions de page."""
        from tableau.db.revisions_pages import en_dict

        return {"id": str(r.id), "numero": r.numero, "indice": r.indice, "base_indice": r.base_indice,
                "date": str(r.date_revision), "description": r.description, "statut": r.statut.value, "visas": r.visas,
                "evenement": r.evenement, "verifie_par": r.verifie_par,
                "verifie_le": r.verifie_le.isoformat() if r.verifie_le else None, "valide_par": r.valide_par,
                "valide_le": r.valide_le.isoformat() if r.valide_le else None,
                "pages": [_revision_page(en_dict(e)) for e in r.pages]}

    def _revision_page(d: dict[str, Any]) -> dict[str, Any]:
        return {**d, "date": str(d["date"]),
                **{k: d[k].isoformat() if d[k] else None for k in ("verifie_le", "valide_le")}}

    def _indices_pages(p: Projet, historique: dict) -> dict[str, dict[str, Any]]:
        """Page → indice de page (dernière révision de page figée), vérification et validation."""
        from tableau.db.revisions_pages import en_dict, indice_page

        resultat = {}
        for pid, entrees in historique.items():
            if entrees:
                resultat[str(pid)] = {"indice": indice_page(entrees), "derniere": _revision_page(en_dict(entrees[-1])),
                                      "historique": [_revision_page(en_dict(e)) for e in entrees]}
        return resultat

    @app.get("/projets/{ident}/revisions")
    def revisions(ident: str, s: L) -> list[dict[str, Any]]:
        """Révisions du projet, chacune avec vérifié, validé et ses révisions de page (pages modifiées et leur
        indice propre)."""
        return [_revision(r) for r in objet(s, Projet, ident).revisions]

    @app.get("/pages/{ident}/revisions")
    def revisions_page(ident: str, s: L) -> dict[str, Any]:
        """Révisions de la page (journal de révision de la page) : indice de la page, indice en cours si elle a
        changé depuis la dernière révision figée, et l'historique."""
        from tableau.db.nuages import nuages_du_projet
        from tableau.db.revisions_pages import en_dict, historique_page, indice_page

        page = objet(s, Page, ident)
        entrees = historique_page(s, page)
        nuage = nuages_du_projet(s, page.projet).get(page.id)
        return {"page": ds.nom_page(page), "indice": indice_page(entrees), "en_cours": nuage["indice"] if nuage else None,
                "historique": [_revision_page(en_dict(e)) for e in entrees]}

    @app.get("/pages/{ident}/verification")
    def lire_verification_page(ident: str, s: L) -> dict[str, Any]:
        """Vérifié / validé de la page (propriétés de page « Geprüft von », « Freigegeben von » d'EPLAN)."""
        return verification_page(objet(s, Page, ident))

    @app.patch("/pages/{ident}/verification")
    def regler_verification(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Vérifié / validé de la page, saisis à tout moment sans révision figée, comme EPLAN. Corps : `verifie_par`,
        `verifie_le`, `valide_par`, `valide_le` (date AAAA-MM-JJ), présents seulement ; vide : effacé ; un nom sans
        date prend la date du jour. Droits `revision.verifier` et `revision.valider`."""
        from tableau.db.revisions_pages import INCHANGE, regler_verification_page

        return regler_verification_page(s, objet(s, Page, ident),
                                        *(corps[k] if k in corps else INCHANGE
                                          for k in ("verifie_par", "verifie_le", "valide_par", "valide_le")))

    def _signataire(s: Session, corps: dict, *champs: str) -> None:
        """Une signature (vérifié, validé, visa) est celle de l'utilisateur de la session, du jour : des initiales
        d'un autre ou une date dans le corps sont refusées (422) ; seule la ligne de commande d'administration
        (`tableau revision viser --initiales`) signe pour un autre."""
        from tableau.db.acces import acces
        from tableau.db.base import maintenant

        moi = acces(s).initiales or s.info["acteur"]
        for champ in champs:
            if corps.get(champ) not in (None, "", moi):
                raise refus_http(422, "api.signataire", par=corps[champ], moi=moi)
        if corps.get("le") not in (None, "", maintenant().date().isoformat()):
            raise refus_http(422, "api.date_signature")

    def _signer(ident: str, s: Session, corps: dict, etape: str) -> dict[str, Any]:
        from tableau.db.projets import Revision
        from tableau.db.revisions_pages import signer

        r = objet(s, Revision, ident)
        page = objet(s, Page, str(corps["page"])) if corps.get("page") else None
        _signataire(s, corps, "par")
        signer(s, r, etape, page)
        return _revision(r)

    @app.post("/revisions/{ident}/verifier")
    def verifier_revision(ident: str, s: E, corps: B) -> dict[str, Any]:
        """« Vérifié par / le » d'une révision figée, ou d'une de ses pages, au nom de l'utilisateur et du jour.
        Corps facultatif : `page` (id). Droit `revision.verifier`."""
        return _signer(ident, s, corps, "verifie")

    @app.post("/revisions/{ident}/valider")
    def valider_revision(ident: str, s: E, corps: B) -> dict[str, Any]:
        """« Validé par / le », après la vérification. Mêmes champs ; droit `revision.valider`."""
        return _signer(ident, s, corps, "valide")

    @app.post("/projets/{ident}/revisions")
    def nouvelle_revision(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Ouvre une révision (brouillon) ; l'indice est proposé par la règle du standard. Corps : `description`,
        `evenement` (`brouillon`, `validation`, `refonte`), `le` (date). Comme `tableau revision creer`."""
        from datetime import date

        from tableau.standard.revision import Evenement

        try:
            le = date.fromisoformat(corps["le"]) if corps.get("le") else None
        except ValueError:
            raise refus_http(422, "api.date") from None
        try:
            evenement = Evenement(corps.get("evenement") or "brouillon")
        except ValueError:
            raise refus_http(422, "api.evenement") from None
        return _revision(dp.nouvelle_revision(s, objet(s, Projet, ident), str(corps.get("description") or ""), evenement, le))

    @app.post("/revisions/{ident}/figer")
    def figer_revision(ident: str, s: E, corps: BF) -> dict[str, Any]:
        """Fige la révision ouverte (droit `revision.figer`) : instantané, diff, révisions de page. Renvoie la révision et
        les constats du projet, chacun avec son état traité (gestion des messages). Comme `tableau revision figer`.
        Corps facultatif : `motif` (motif de la modification des pages révisées) et `pages` (id ou nom de page →
        `{"description", "motif"}`), comme la fenêtre « Beschreibung der Seitenänderung » d'EPLAN."""
        from tableau.db.projets import Revision

        r = objet(s, Revision, ident)
        pages = corps.get("pages") or None
        if pages is not None and not (isinstance(pages, dict) and all(isinstance(v, dict) for v in pages.values())):
            raise refus_http(422, "api.pages_revision")
        constats = dp.figer_revision(s, r, pages, corps.get("motif") or None)
        return {"revision": _revision(r), "constats": constats_et_messages(s, r.projet, constats)}

    @app.post("/revisions/{ident}/viser")
    def viser_revision(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Appose un visa sur une révision figée (droit `revision.viser`), au nom de l'utilisateur et du jour.
        Corps : `etape` (étape du standard : `visas` du schéma). Comme `tableau revision viser`."""
        from tableau.db.projets import Revision

        r = objet(s, Revision, ident)
        _signataire(s, corps, "initiales")
        dp.viser(s, r, str(corps.get("etape") or ""))
        return _revision(r)

    @app.patch("/revisions/{ident}/pages/{page}")
    def decrire_revision_page(ident: str, page: str, s: E, corps: B) -> dict[str, Any]:
        """Description et motif de la modification d'une page dans une révision figée (« Revisionsdaten
        nachbearbeiten » d'EPLAN). Corps : `description`, `motif` (présents seulement ; vide : effacé). Droit
        `revision.figer`. Comme `tableau revision decrire`."""
        from tableau.db.projets import Revision
        from tableau.db.revisions_pages import en_dict, modifier_donnees_page

        r = objet(s, Revision, ident)
        e = modifier_donnees_page(s, r, objet(s, Page, page), *(str(corps[k] or "") if k in corps else None
                                                                for k in ("description", "motif")))
        return _revision_page(en_dict(e))

    # --- commentaires de relecture (Kommentare d'EPLAN) ----------------------------------------------

    @app.get("/projets/{ident}/commentaires")
    def lister_commentaires(ident: str, s: L, page: str | None = None, statut: str | None = None) -> list[dict[str, Any]]:
        """Commentaires du projet (lisibles), dans l'ordre des pages ; `page` (id), `statut` : filtres."""
        from tableau.db.commentaires import commentaires, en_dict

        p = objet(s, Projet, ident)
        return [en_dict(c) for c in commentaires(s, p, objet(s, Page, page) if page else None, statut or None)]

    @app.post("/pages/{ident}/commentaires")
    def nouveau_commentaire(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Pose un commentaire. Corps : `forme` (texte, rectangle, polygone), `x`, `y` (mm), `texte`, `largeur`,
        `hauteur` (rectangle), `points` (`[[x, y], …]`, polygone), `statut`. L'auteur est l'utilisateur."""
        from tableau.db.commentaires import ajouter_commentaire, en_dict

        _verbe(s, "ajouter")
        c = ajouter_commentaire(s, objet(s, Page, ident), str(corps.get("texte") or ""), nombre(corps, "x"), nombre(corps, "y"),
                                str(corps.get("forme") or "texte"), nombre_facultatif(corps, "largeur"),
                                nombre_facultatif(corps, "hauteur"), corps.get("points"), str(corps.get("statut") or "aucun"))
        return en_dict(c)

    @app.patch("/commentaires/{ident}")
    def modifier_commentaire_api(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Change `texte`, `statut`, la place (`x`, `y`), la taille (`largeur`, `hauteur`) ou les `points`."""
        from tableau.db.commentaires import en_dict, modifier_commentaire
        from tableau.db.schemas import Commentaire

        c = modifier_commentaire(s, objet(s, Commentaire, ident), corps.get("texte"), corps.get("statut"),
                                 nombre_facultatif(corps, "x"), nombre_facultatif(corps, "y"),
                                 nombre_facultatif(corps, "largeur"), nombre_facultatif(corps, "hauteur"), corps.get("points"))
        return en_dict(c)

    @app.post("/commentaires/{ident}/reponses")
    def repondre_commentaire(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Ajoute une réponse (`texte`) au nom de l'utilisateur, datée de maintenant."""
        from tableau.db.commentaires import en_dict, repondre
        from tableau.db.schemas import Commentaire

        _verbe(s, "modifier")
        return en_dict(repondre(s, objet(s, Commentaire, ident), str(corps.get("texte") or "")))

    @app.delete("/commentaires/{ident}")
    def supprimer_commentaire_api(ident: str, s: E) -> dict[str, Any]:
        from tableau.db.commentaires import supprimer_commentaire
        from tableau.db.schemas import Commentaire

        supprimer_commentaire(s, objet(s, Commentaire, ident))
        return {"supprimes": 1}

    @app.delete("/projets/{ident}/commentaires")
    def supprimer_commentaires_api(ident: str, s: E, page: str | None = None, statut: str | None = None,
                                   origine: str | None = None) -> dict[str, Any]:
        """Supprime d'un coup les commentaires du projet, d'une page (`page` : id), d'un état ou d'une origine (`pdf`,
        `tableau`), comme à la fin d'une relecture dans EPLAN. Le projet doit être lu en entier."""
        from tableau.db.commentaires import supprimer_commentaires

        p = projet_entier(s, ident)
        _verbe(s, "supprimer")
        return {"supprimes": supprimer_commentaires(s, p, objet(s, Page, page) if page else None, statut or None, origine or None)}

    @app.post("/projets/{ident}/commentaires.pdf")
    def importer_commentaires_pdf(ident: str, s: E, contenu: Annotated[bytes, Body(media_type="application/pdf")],
                                  remplacer: bool = False) -> dict[str, Any]:
        """Reprend les annotations d'un PDF relu comme commentaires (« Kommentare importieren » d'EPLAN) : le corps est
        le PDF, téléversé tel quel. `remplacer` : supprimer d'abord les commentaires importés d'un PDF. Rend
        `importes`, `sautes` (déjà importés), `hors_projet`, `supprimes`."""
        from tableau.db.commentaires import importer_pdf

        p = projet_entier(s, ident)
        _verbe(s, "importer")
        return importer_pdf(s, p, contenu, remplacer)

    def _controles(p: Projet) -> dict[str, Any]:
        """Schéma de vérification du projet et schémas proposés par le standard (panneau des contrôles)."""
        from tableau.db.controles import controles_du_projet

        st = dp.moteur_projet(p).standard
        actif = controles_du_projet(p)[0]
        return {"actif": actif.code, "choisi": p.schema_controle, "defaut": st.controle_defaut,
                "schemas": [{"code": x.code, "libelle": _texte_interface(x.libelle, p.langue) if x.libelle else x.code,
                             "regles": len(x.regles)} for x in st.controles]}

    @app.post("/projets/{ident}/schema-controle")
    def choisir_schema_controle(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Choisit le schéma de vérification du projet. Corps : `schema` (vide : celui du standard)."""
        p = objet(s, Projet, ident)
        voulu = corps.get("schema") or None
        if voulu is not None and voulu not in dp.moteur_projet(p).schemas_controle:
            raise refus_http(422, "api.schema_controle", voulu=voulu)
        p.schema_controle = voulu
        s.flush()
        return _controles(p)

    # --- gestion des messages (Meldungsverwaltung d'EPLAN) -------------------------------

    @app.get("/projets/{ident}/messages")
    def messages_traites(ident: str, s: L, sans_objet: bool = False) -> list[dict[str, Any]]:
        """Marquages « traité » du projet, chacun avec `sans_objet` (constat disparu) ;
        `?sans_objet=true` : seulement ceux-là."""
        from tableau.db.controles import controler_projet
        from tableau.db.messages import cle, marquages, schema_courant

        p = objet(s, Projet, ident)
        actuels = {cle(c) for c in controler_projet(s, p)}
        code = schema_courant(p)
        tous = [_marquage(m) | {"sans_objet": m.vaut_pour(code) and m.cle not in actuels, "vaut": m.vaut_pour(code)}
                for m in marquages(s, p)]
        return [m for m in tous if m["sans_objet"]] if sans_objet else tous

    @app.post("/projets/{ident}/messages")
    def traiter_message(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Marque un constat du contrôle courant comme traité. Corps : `regle`, `objet`, `message`
        (tels que les donne la liste des constats), `commentaire` facultatif, `portee` : `tous` (défaut, tous
        les schémas de vérification) ou `schema` (le seul schéma suivi par le projet)."""
        from tableau.db.controles import controler_projet
        from tableau.db.messages import cle, traiter

        p = objet(s, Projet, ident)
        if not corps.get("regle") or not corps.get("message"):
            raise refus_http(422, "api.regle_message")
        voulu = (corps["regle"], corps.get("objet") or "", corps["message"])
        c = next((x for x in controler_projet(s, p) if cle(x) == voulu), None)
        if c is None:
            raise refus_http(404, "api.constat_absent")
        return _marquage(traiter(s, p, c, corps.get("commentaire"), str(corps.get("portee") or "tous")))

    @app.delete("/messages/{ident}")
    def rouvrir_message(ident: str, s: E) -> dict[str, Any]:
        """Retire le marquage : le constat compte de nouveau."""
        from tableau.db.messages import MessageTraite, rouvrir

        m = objet(s, MessageTraite, ident)
        d = _marquage(m)
        rouvrir(s, m)
        return d

    @app.delete("/projets/{ident}/messages/sans-objet")
    def nettoyer_messages(ident: str, s: E) -> dict[str, Any]:
        """Efface les marquages sans objet."""
        from tableau.db.controles import controler_projet
        from tableau.db.messages import nettoyer

        p = objet(s, Projet, ident)
        return {"effaces": [_marquage(m) for m in nettoyer(s, p, controler_projet(s, p))]}

    @app.post("/projets/{ident}/traduire")
    def traduire(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Traduit le projet par le dictionnaire du profil. Corps facultatif : `langues`, `simuler`, `segment`
        (`entree`, `phrase` ou `mot`, comme le réglage « Segment » d'EPLAN ; défaut : réglage du standard) et
        `separateurs` (segment `mot`), `casse` (respecter la casse) et `casse_sortie` (`dictionnaire`, `majuscules`,
        `minuscules`, `initiale`), comme les réglages de casse d'EPLAN (défaut : réglage du standard). `absents` : les
        segments manquants (liste des mots manquants d'EPLAN)."""
        from tableau.db.depot_bibliotheque import dictionnaire_du_profil
        from tableau.db.traduction import traduire_projet
        from tableau.traduction import SEGMENTS

        p = projet_entier(s, ident)
        segment = corps.get("segment") or None
        if segment is not None and segment not in SEGMENTS:
            raise ErreurDepot(msg("refus.traduction.segment", segment=segment, liste=", ".join(SEGMENTS)))
        r = traduire_projet(s, p, dictionnaire_du_profil(s, p.profil), corps.get("langues") or None,
                            simuler=bool(corps.get("simuler", False)), segment=segment,
                            separateurs=corps.get("separateurs"),
                            casse=None if corps.get("casse") is None else bool(corps["casse"]),
                            sortie=corps.get("casse_sortie") or None)
        return {"langues": r.langues, "simule": r.simule, "resume": r.resume(), "segment": r.segment,
                "traduits": [{"objet": o, "langue": l, "texte": t} for o, l, t in r.traduits],
                "deja_presents": r.deja_presents,
                "absents": [{"langue": l, "texte": t} for l, t in r.absents]}

    @app.post("/projets/{ident}/traduction-retirer")
    def retirer_traduction(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Retire les traductions des `langues` (liste) de tous les textes multilingues du projet (« Übersetzung
        entfernen » d'EPLAN) ; la langue du projet ne se retire pas (422). `simuler` : la liste seulement."""
        from tableau.db.traduction import retirer_traduction as retirer

        langues = corps.get("langues") or []
        if isinstance(langues, str):
            langues = [langues]
        simuler = bool(corps.get("simuler", False))
        r = retirer(s, projet_entier(s, ident), [str(x) for x in langues], simuler=simuler)
        return {"simule": simuler, "langues": langues, "retires": [{"objet": o, "langue": l, "texte": t} for o, l, t in r]}

    @app.get("/projets/{ident}/connexions")
    def connexions(ident: str, s: L) -> list[dict[str, Any]]:
        """Liste de liaisons et navigateur des connexions ; `de_appareil`, `vers_appareil` : repères des appareils des deux
        bouts (vue arbre : chaque connexion sous sa source et sous sa cible) ; `longueur` et `chemin` : le fil routé mémorisé (Pro Panel),
        `routage` son état ; `pages`, `cible` (« aller au graphique »), `definitions` : où la connexion est dessinée
        (`depot_liaisons.place_connexion`)."""
        from tableau.db.depot_liaisons import _definitions_par_segment, place_connexion
        from tableau.db.depot_routage import cle_connexion, fils_par_connexion

        p = objet(s, Projet, ident)
        sc = ds.calculer_schema(s, p)
        routes, vus, sortie = fils_par_connexion(s, p, sc), {}, []
        definitions = _definitions_par_segment(sc)
        for c in sc.resultat.connexions:
            f = routes.get(cle_connexion(c, vus)) or {}
            if c in sc.connexions_externes:  # connexion externe (blindage, fonction ou connexion externe) : hors du navigateur, comme EPLAN
                continue
            sortie.append({"numero": c.numero, "potentiel": c.potentiel.libelle, "numero_potentiel": c.potentiel.numero,
                           "type": c.type, "de": c.a.designation, "de_appareil": c.a.appareil,
                           "vers": c.b.designation, "vers_appareil": c.b.appareil, "couleur": c.couleur, "section": c.section, "type_conducteur": c.type_conducteur,
                           "section_alternative": c.section_alternative, "cable": c.cable, "conducteur": c.conducteur, "longueur": f.get("longueur"), "chemin": f.get("chemin"),
                           "routage": None if not f else "perime" if f["perime"] else f["statut"],
                           "barre": c.barre,  # liaison par barre de phase (type `barre`) : sa désignation
                           "pont": c.pont, "d_office": c.d_office, "garder_fil": c.garder_fil,  # pont (fil ou à étrier) ou liaison directe créé d'office ; ou fil gardé
                           **place_connexion(sc, c, definitions)})
        return sortie

    @app.get("/projets/{ident}/connexions/arbre")
    def arbre_connexions(ident: str, s: L) -> list[dict[str, Any]]:
        """Vue arbre du navigateur des connexions : par structure puis par appareil, chaque connexion sous sa source et
        sous sa cible (`depot_liaisons.arbre_connexions`) ; une connexion : `de`, `vers`, `numero`, `potentiel`."""
        from tableau.db.depot_liaisons import arbre_connexions as arbre

        return [{"structure": n["structure"], "appareils": [
                    {"repere": a["repere"], "connexions": [{"de": c.a.designation, "vers": c.b.designation, "numero": c.numero,
                                                            "potentiel": c.potentiel.libelle} for c in a["connexions"]]}
                    for a in n["appareils"]]} for n in arbre(s, objet(s, Projet, ident))]

    @app.patch("/projets/{ident}/connexions")
    def modifier_connexions(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Propriétés de connexions modifiées depuis le navigateur des connexions (comme EPLAN) : `connexions`, paires
        `[de, vers]` (désignations des bouts), et les valeurs à écrire (`numero`, `couleur`, `section`,
        `type_conducteur`, `section_alternative` (`14 AWG`) ; vide : effacée), sur tous les points de définition de chaque connexion (posé au besoin)."""
        from tableau.db.depot_liaisons import CHAMPS_CONNEXION, modifier_connexion

        p = objet(s, Projet, ident)
        paires = corps.get("connexions")
        if not isinstance(paires, list) or not paires or not all(isinstance(x, list) and len(x) == 2 for x in paires):
            raise refus_http(422, "api.liste", cle="connexions")
        valeurs = {k: corps[k] for k in CHAMPS_CONNEXION if k in corps}
        ecrits = []
        for de, vers in paires:
            ecrits += modifier_connexion(s, p, str(de), str(vers), **valeurs)
        return {"definitions": [{"id": str(d.id), "page": str(d.page_id), "x": d.x, "y": d.y} for d in dict.fromkeys(ecrits)]}

    @app.post("/projets/{ident}/connexions/echanger")
    def echanger_connexions(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Échanger source et cible (« Quelle und Ziel vertauschen » d'EPLAN) des connexions `connexions` (paires
        `[de, vers]`) ; une connexion déjà échangée revient à son sens calculé. Rend les connexions dans leur nouveau sens."""
        from tableau.db.depot_liaisons import echanger_source_cible

        p = objet(s, Projet, ident)
        paires = corps.get("connexions")
        if not isinstance(paires, list) or not paires or not all(isinstance(x, list) and len(x) == 2 for x in paires):
            raise refus_http(422, "api.liste", cle="connexions")
        sortie = []
        for de, vers in paires:
            c = echanger_source_cible(s, p, str(de), str(vers))
            sortie.append({"de": c.a.designation, "vers": c.b.designation})
        return {"connexions": sortie}

    @app.post("/projets/{ident}/connexions/garder-fil")
    def garder_fil_connexions(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Garder un fil (E-08-048) sur les connexions `connexions` (paires `[de, vers]`) entre deux bornes d'un même
        bornier : elles restent des liaisons à câbler au lieu de devenir d'office un pont ou une liaison directe ;
        `garder: false` retire la propriété. Rend les connexions recalculées (type, garder_fil)."""
        from tableau.db.depot_liaisons import garder_fil

        p = objet(s, Projet, ident)
        paires = corps.get("connexions")
        if not isinstance(paires, list) or not paires or not all(isinstance(x, list) and len(x) == 2 for x in paires):
            raise refus_http(422, "api.liste", cle="connexions")
        garder = corps.get("garder", True) is not False
        sortie = []
        for de, vers in paires:
            c = garder_fil(s, p, str(de), str(vers), garder)
            sortie.append({"de": c.a.designation, "vers": c.b.designation, "type": c.type, "garder_fil": c.garder_fil})
        return {"connexions": sortie}

    @app.get("/projets/{ident}/interruptions")
    def interruptions(ident: str, s: L) -> list[dict[str, Any]]:
        """Navigateur des interruptions (« Unterbrechungspunkte » d'EPLAN) : nom, page, potentiel, renvois."""
        from tableau.db.depot_liaisons import interruptions_du_projet

        return interruptions_du_projet(s, objet(s, Projet, ident))

    @app.post("/projets/{ident}/numeroter-reperes")
    def numeroter_reperes(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Numérotation d'ensemble des repères d'appareil (« Betriebsmittel nummerieren » d'EPLAN).
        Corps facultatif : `mode` (`tout` par défaut, ou `manquants`), `structure` (`+S01`),
        `simuler` (aperçu : rien n'est écrit) ; numérotation d'une sélection : `pages` (ids ou noms de
        page, `=A1+S01/2` ou `2`) et `appareils` (ids ou repères), filtres cumulés."""
        from tableau.db.depot_navigateurs import resoudre_appareils
        from tableau.db.depot_reperes import numeroter_reperes as numeroter

        p = projet_entier(s, ident)
        pages_choisies = None if corps.get("pages") is None else [_page_du_projet(s, p, x) for x in _liste(corps, "pages")]
        appareils = None if corps.get("appareils") is None else resoudre_appareils(p, _liste(corps, "appareils"))
        r = numeroter(s, p, corps.get("structure") or None, str(corps.get("mode") or "tout"),
                      bool(corps.get("simuler", False)), pages_choisies, appareils)
        return r.en_dict()

    @app.get("/projets/{ident}/positions")
    def positions_projet(ident: str, s: L) -> dict[str, Any]:
        """Réglage de la dernière numérotation des positions et nombre de numéros enregistrés."""
        from tableau.db.nomenclature import reglage_positions

        return reglage_positions(objet(s, Projet, ident))

    @app.post("/projets/{ident}/numeroter-positions")
    def numeroter_positions(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Numérotation des positions de la nomenclature (« Positionsnummerierung » d'EPLAN). Corps : `depart`, `pas`,
        `identiques` (même numéro pour un même article), `reprise` (`aucune`, `structure`, `=`, `+`), `mode` (`tout`
        ou `manquants`), `simuler` (aperçu), `numeros` (clé de position → numéro saisi)."""
        from tableau.db.nomenclature import ReglagePositions, numeroter_positions as numeroter

        p = projet_entier(s, ident)
        reglage = ReglagePositions(**{k: corps[k] for k in ("depart", "pas", "identiques", "reprise") if corps.get(k) is not None})
        numeros = corps.get("numeros") or {}
        if not isinstance(numeros, dict):
            raise refus_http(422, "api.liste", cle="numeros")
        return numeroter(s, p, reglage, str(corps.get("mode") or "tout"), bool(corps.get("simuler", False)),
                         numeros).en_dict()

    @app.delete("/projets/{ident}/positions")
    def effacer_positions(ident: str, s: E) -> dict[str, Any]:
        """Oublie les numéros de position enregistrés : ils redeviennent calculés."""
        from tableau.db.nomenclature import effacer_positions as effacer, reglage_positions

        p = projet_entier(s, ident)
        effacer(s, p)
        return reglage_positions(p)

    def _liste(corps: dict[str, Any], cle: str) -> list[Any]:
        v = corps.get(cle)
        if isinstance(v, str):
            v = [x.strip() for x in v.split(",") if x.strip()]
        if not isinstance(v, list):
            raise refus_http(422, "api.liste", cle=cle)
        return v

    def _page_du_projet(s: Session, p: Projet, ref: Any) -> Page:
        try:
            pg = s.get(Page, uuid.UUID(str(ref)))
        except ValueError:
            pg = None
        if pg is None:
            return ds.page_par_nom(s, p, str(ref))
        if pg.projet_id != p.id:
            raise ErreurDepot(msg("refus.api_schemas.page_du_projet", nom_page=ds.nom_page(pg)))
        return pg

    @app.patch("/projets/{ident}/appareils")
    def modifier_appareils(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Édition en masse des propriétés (navigateurs d'appareils et de câbles, comme EPLAN) : `appareils`
        (ids ou repères) et `valeurs` (`libelle`, `structure`, `proprietes` `{nom: valeur}`, `longueur` pour des
        câbles, `article` de la sorte des appareils : câble, carte d'automate, fiche, appareil simple). Tout ou rien :
        un refus (valeur, article d'une autre sorte, droit, verrou, vérification en ligne) n'écrit rien. `articles` :
        rapport du changement d'article de chaque appareil (`cable`, `carte` ou `appareil`, `avant`, `apres`…)."""
        from tableau.db.depot_navigateurs import modifier_appareils as modifier

        valeurs = corps.get("valeurs")
        if not isinstance(valeurs, dict):
            raise refus_http(422, "api.valeurs_champs")
        rapports: list[dict[str, Any]] = []
        faits = modifier(s, objet(s, Projet, ident), _liste(corps, "appareils"), valeurs, rapports)
        return {"modifies": [{"id": str(ap.id), "repere": ap.repere} for ap in faits], "articles": rapports}

    def _options_recherche(s: Session, p: Projet, categories: Any, pages: Any) -> dict[str, Any]:
        cats = None if categories in (None, "", []) else (
            [x.strip() for x in categories.split(",") if x.strip()] if isinstance(categories, str) else list(categories))
        choisies = None if pages in (None, "", []) else [_page_du_projet(s, p, x) for x in
                                                          (pages.split(",") if isinstance(pages, str) else pages)]
        return {"categories": cats, "pages": choisies}

    @app.get("/projets/{ident}/rechercher")
    def rechercher(ident: str, s: L, terme: str = "", casse: bool = False, mot_entier: bool = False,
                   categories: str | None = None, page: Annotated[list[str] | None, Query()] = None,
                   tri: str | None = None) -> dict[str, Any]:
        """Rechercher dans le projet (« Suchen » d'EPLAN) : `terme` (jokers `*`, `?`), `casse`, `mot_entier`,
        `categories` (`repere,libelle,…`, `tableau.db.recherche.CATEGORIES` ; toutes par défaut), `page` (répétable :
        pages où chercher), `tri` (`lieu`, `nom`, `champ`, `valeur`, `page` ; `-` devant : à l'envers). Rend la liste
        des résultats (objet, propriété, valeur, page et objet où sauter)."""
        from tableau.db.recherche import CATEGORIES, TRIS, rechercher as chercher

        p = objet(s, Projet, ident)
        r = chercher(s, p, terme, casse=casse, mot_entier=mot_entier, tri=tri, **_options_recherche(s, p, categories, page))
        return {"resultats": [x.en_dict() for x in r.resultats], "tronquee": r.tronquee, "categories": list(CATEGORIES),
                "tris": list(TRIS)}

    @app.get("/projets/{ident}/rechercher.csv")
    def rechercher_csv(ident: str, s: L, terme: str = "", casse: bool = False, mot_entier: bool = False,
                       categories: str | None = None, page: Annotated[list[str] | None, Query()] = None,
                       tri: str | None = None) -> Response:
        """Liste des résultats en CSV (`;`, UTF-8 avec BOM ; objet, propriété, valeur, page, raison s'il n'est pas
        modifiable), mêmes paramètres que `rechercher` : l'export de la liste des résultats d'EPLAN."""
        from tableau.db.recherche import en_csv, rechercher as chercher

        p = objet(s, Projet, ident)
        r = chercher(s, p, terme, casse=casse, mot_entier=mot_entier, tri=tri, **_options_recherche(s, p, categories, page))
        return Response(en_csv(r.resultats), media_type="text/csv; charset=utf-8",
                        headers={"Content-Disposition": piece_jointe(f"{p.code}-recherche.csv")})

    @app.post("/projets/{ident}/remplacer")
    def remplacer(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Remplacer (« Ersetzen » d'EPLAN) : corps `terme`, `remplacement`, `casse`, `mot_entier`, `categories`,
        `pages`, et `resultats` (ids des résultats choisis ; absent : tous). Une seule écriture (une opération
        annulable) ; les objets refusés (droit, verrou, révision, page de rapport…) sont listés dans `refuses`."""
        from tableau.db.recherche import remplacer as remplacer_texte, resultats_par_id

        p = objet(s, Projet, ident)
        if not isinstance(corps.get("remplacement", ""), str):
            raise refus_http(422, "api.valeurs_champs")
        ids = None if corps.get("resultats") is None else resultats_par_id(_liste(corps, "resultats"))
        r = remplacer_texte(s, p, str(corps.get("terme") or ""), corps.get("remplacement") or "",
                            casse=bool(corps.get("casse", False)), mot_entier=bool(corps.get("mot_entier", False)),
                            ids=ids, **_options_recherche(s, p, corps.get("categories"), corps.get("pages")))
        return r.en_dict()

    @app.get("/placements/{ident}/proprietes_affichees")
    def proprietes_affichees(ident: str, s: L) -> dict[str, Any]:
        """Propriétés écrites près du symbole (onglet « Anzeige » d'EPLAN) : celles affichées dans l'ordre
        (`proprietes`), le réglage propre au symbole (`reglees`, `null` : le standard), la place et l'alignement du
        bloc, le réglage du standard, et les propriétés qu'on peut afficher avec leur valeur (`disponibles`)."""
        from tableau.schemas.rendu import disposition_textes, liste_proprietes, reglage_affichage, valeur_bloc, valeur_propriete
        from tableau.standard.schema import PROPRIETES_AFFICHABLES

        pl = objet(s, PlacementSymbole, ident)
        d = disposition_textes(pl)
        f = pl.fonction
        standard = reglage_affichage(pl.page.projet)
        langue = pl.page.projet.langue
        libres = sorted({*(f.proprietes or {}), *(f.appareil.proprietes or {})} - {"technique"})
        disponibles = [{"cle": c, "valeur": None} for c in PROPRIETES_AFFICHABLES]
        disponibles += [{"cle": f"prop.{n}", "valeur": valeur_propriete(f, n, langue)} for n in libres]
        disponibles += [{"cle": f"bloc.{b.nom}", "valeur": valeur_bloc(f, pl.page, b.nom) or None,
                         "libelle": _texte_interface(b.libelle, langue) if b.libelle else b.nom} for b in standard.blocs]
        reglages = pl.textes or {}
        return {"proprietes": d["proprietes"], "reglees": liste_proprietes(reglages.get("proprietes")),
                "position": d["position"], "alignement": d["alignement"],
                "position_reglee": reglages.get("position"), "alignement_reglee": reglages.get("alignement"),
                "standard": {"proprietes": list(standard.proprietes), "position": standard.position,
                             "alignement": standard.alignement},
                "disponibles": disponibles}

    @app.get("/projets/{ident}/potentiels")
    def potentiels(ident: str, s: L) -> list[dict[str, Any]]:
        """Navigateur des potentiels : potentiels du projet, leurs bornes et leurs pages."""
        from tableau.db.depot_schemas import potentiels_du_projet

        return potentiels_du_projet(s, objet(s, Projet, ident))

    @app.patch("/projets/{ident}/potentiels/{cle}")
    def modifier_potentiel(ident: str, cle: str, s: E, corps: B) -> dict[str, Any]:
        """Modifie un potentiel du navigateur (`cle` : son numéro, son nom ou une de ses bornes). Corps : `nom`,
        `nature`, `role` (ou `type`), `tension`, `couleur`, `section` (vide : effacé), écrits sur ses points de
        définition de potentiel (posé au milieu de sa première liaison s'il n'en a pas)."""
        from tableau.db.depot_schemas import CHAMPS_POTENTIEL, modifier_potentiel as modifier

        valeurs = {k: corps[k] for k in (*CHAMPS_POTENTIEL, "type") if k in corps}
        ecrits = modifier(s, objet(s, Projet, ident), cle, **valeurs)
        return {"definitions": [{"id": str(d.id), "page": str(d.page_id), "x": d.x, "y": d.y} for d in ecrits]}

    @app.post("/projets/{ident}/numeroter-liaisons")
    def numeroter_liaisons(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Numérotation des liaisons (« Verbindungen nummerieren » d'EPLAN). Corps facultatif : `mode`
        (`manquants` par défaut, ou `tout`), `pages` (ids ou noms de page : seules les connexions qui y passent),
        `simuler` (aperçu : rien n'est écrit ; `changements` dit le numéro avant et après de chaque connexion)."""
        from tableau.db.depot_liaisons import numeroter_liaisons as numeroter

        p = objet(s, Projet, ident)
        pages_choisies = None if corps.get("pages") is None else [_page_du_projet(s, p, x) for x in _liste(corps, "pages")]
        r = numeroter(s, p, str(corps.get("mode") or "manquants"), pages_choisies, bool(corps.get("simuler", False)))
        sortie = r.en_dict()
        if not r.simulation:  # identifiants des points posés (ils existent)
            for x, d in zip(sortie["poses"], r):
                x["id"] = str(d.id)
        return sortie

    def _nuages(s: Session, p: Projet) -> dict[str, Any]:
        from tableau.db.nuages import indice_en_cours, nuages_actifs, nuages_du_projet

        liste = nuages_du_projet(s, p)
        return {"afficher": nuages_actifs(p), "indice": indice_en_cours(p) if liste else None,
                "pages": [{"page": str(pid), "zones": n["zones"], "champs": n["champs"]} for pid, n in liste.items()],
                "total": sum(len(n["zones"]) for n in liste.values())}

    @app.get("/projets/{ident}/nuages")
    def nuages(ident: str, s: L) -> dict[str, Any]:
        """Nuages de révision : zones modifiées depuis la dernière révision figée, page par page."""
        return _nuages(s, objet(s, Projet, ident))

    @app.post("/projets/{ident}/nuages")
    def afficher_nuages(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Affiche ou masque les nuages de révision. Corps : `afficher` (booléen)."""
        p = objet(s, Projet, ident)
        p.nuages_revision = bool(corps.get("afficher", True))
        s.flush()
        return _nuages(s, p)

    @app.get("/projets/{ident}/comparaison")
    def comparaison(ident: str, s: L, de: str | None = None, a: str | None = None, autre: str | None = None) -> dict[str, Any]:
        """Compare deux états : deux révisions figées (`de`, `a` : indices ; vide = l'état courant) du projet,
        ou cet état avec celui d'un autre projet (`autre` : identifiant)."""
        from tableau.db.instantane import comparer, etat, lignes_diff, resume_diff

        p = objet(s, Projet, ident)
        q = objet(s, Projet, autre) if autre else p
        avant, titre_avant = etat(s, p, de)
        apres, titre_apres = etat(s, q, a)
        diff = comparer(avant, apres)
        return {"de": titre_avant, "a": titre_apres, "resume": resume_diff(diff), "lignes": lignes_diff(diff),
                "totaux": {k: len(diff.get(k, [])) for k in ("ajoutes", "modifies", "supprimes")}}

    @app.get("/pages/{ident}.svg")
    def page_svg(ident: str, s: L, editeur: bool = False, couleur: str = "couleur") -> Response:
        """`couleur` : `couleur` (défaut), `noir_blanc` ou `gris`, comme l'export PDF (`tableau.exports.couleurs`)."""
        from tableau.exports.couleurs import convertir_svg

        pg = objet(s, Page, ident)
        return Response(convertir_svg(rendre_page(pg, ds.calculer_schema(s, pg.projet), editeur), couleur),
                        media_type="image/svg+xml")

    @app.get("/projets/{ident}/pdf")
    def pdf(ident: str, s: L, structure: str | None = None, liens: bool = True, nuages: bool = True,
            signets: str = "structure", page: Annotated[list[str] | None, Query()] = None,
            zoom: float | None = None, appareils: bool = False, documents: bool = False, pdfa: bool = False,
            langue: str | None = None, couleur: str = "couleur") -> Response:
        """`liens` (défaut) : PDF navigable, renvois, lignes de sommaire et hyperliens cliquables ; `signets` :
        `structure` (défaut, comme EPLAN), `type` (type de page) ou `plat` ; `page` (répétable) : ces pages seules, par
        leur nom complet (`=A1+S01/2`), comme l'export d'une sélection de pages d'EPLAN ; `zoom` (mm, par exemple 120) :
        le saut d'un renvoi montre une vue de cette hauteur centrée sur l'objet visé (« Zoom verwenden » d'EPLAN) ;
        `appareils` : signets supplémentaires par appareil, vers chacune de ses représentations ; `documents` : un zip du
        PDF et des documents liés (copiés sous `documents/`, liens relatifs), lus dans `documents/` du dossier du profil
        (chemins absolus refusés) ; l'en-tête `X-Tableau-Documents` donne le rapport (JSON, encodé pour l'URL) ; `pdfa` :
        PDF/A-2b pour l'archivage (« Archivierungsformat PDF/A » d'EPLAN ; sans `documents`, comme EPLAN) ; `langue` :
        langue de sortie (« PDF-Ausgabesprache » d'EPLAN), l'une des langues du projet ; défaut : celle du projet ;
        `couleur` : mode de couleur (« Ausgabe » d'EPLAN) : `couleur` (défaut), `noir_blanc` ou `gris`."""
        import json
        from urllib.parse import quote

        from tableau.exports.pdf import exporter_pdf, exporter_pdf_documents, nom_fichier_pdf

        p = objet(s, Projet, ident)
        nom = nom_fichier_pdf(p, structure, langue)
        options = {"nuages": None if nuages else False, "signets": signets, "zoom": zoom, "appareils": appareils, "pdfa": pdfa,
                   "langue": langue, "couleur": couleur}
        if documents:
            contenu, rapport = exporter_pdf_documents(s, p, structure, page or None, absolus=False, **options)
            nom_zip = nom.removesuffix(".pdf") + ".zip"
            return Response(contenu, media_type="application/zip",
                            headers={"Content-Disposition": piece_jointe(nom_zip),
                                     "X-Tableau-Documents": quote(json.dumps(rapport.en_dict(), ensure_ascii=False))})
        return Response(exporter_pdf(s, p, structure, noms=page or None, liens=liens, **options),
                        media_type="application/pdf",
                        headers={"Content-Disposition": piece_jointe(nom, "inline")})

    @app.get("/projets/{ident}/statistiques")
    def statistiques(ident: str, s: L) -> dict[str, Any]:
        """Statistiques du projet (onglet « Statistik » des propriétés du projet d'EPLAN) : chaque type de page (pages,
        dernière modification, rapports figés), pages créées, pages de rapport, total, espaces de montage, appareils."""
        from tableau.db.resume_projets import statistiques_projet

        return statistiques_projet(s, objet(s, Projet, ident))

    @app.get("/projets/{ident}/traduction-test")
    def traduction_test(ident: str, s: L, texte: str, source: str | None = None) -> dict[str, Any]:
        """Test de saisie (« Testeingabe » d'EPLAN) : `texte` traduit dans chaque langue de traduction du projet avec
        ses réglages (segment, casse), sans rien écrire ; `source` : langue du texte (défaut : langue du projet)."""
        from tableau.db.depot_bibliotheque import dictionnaire_du_profil
        from tableau.db.traduction import tester_saisie

        p = objet(s, Projet, ident)
        return {"source": source or p.langue,
                "resultats": tester_saisie(p, dictionnaire_du_profil(s, p.profil), texte, source)}

    @app.get("/projets/{ident}/rapports")
    def liste_rapports(ident: str, s: L) -> list[dict[str, Any]]:
        return [_rapport(r) for r in dr.rapports(s, objet(s, Projet, ident))]

    @app.get("/projets/{ident}/rapports/integres")
    def liste_rapports_integres(ident: str, s: L) -> list[dict[str, Any]]:
        """Rapports intégrés du projet (posés dans une page de schéma, « eingebettete Auswertungen » d'EPLAN), dans
        l'ordre des pages : `id` (celui de l'objet : `PATCH|DELETE /objets/{id}`), `page`, `nom_complet`, `formulaire`,
        `filtre`, cadre, `lignes` (en tout), `manquantes` (que le cadre ne montre pas), `genere_le`."""
        return [_rapport_integre(o) for o in dr.rapports_integres(s, objet(s, Projet, ident))]

    @app.get("/projets/{ident}/modeles-rapports")
    def liste_modeles_rapports(ident: str, s: L) -> list[dict[str, Any]]:
        """Modèles de rapports du projet (« Auswertungsvorlagen » d'EPLAN) : `nom`, réglages (`formulaire`, `numero`,
        `structure`, `filtre`, `decoupage`), `rapport` (celui qui en est tiré, s'il existe), `pages`, `fige`."""
        return [_modele_rapport(s, m) for m in dr.modeles(s, objet(s, Projet, ident))]

    @app.get("/projets/{ident}/modeles-rapports.xml")
    def exporter_modeles_rapports(ident: str, s: L) -> Response:
        """Fichier XML des modèles de rapports du projet, à importer dans un autre projet."""
        p = objet(s, Projet, ident)
        return Response(dr.exporter_modeles(s, p), media_type="application/xml",
                        headers={"content-disposition": piece_jointe(f"{p.code}-modeles-rapports.xml")})

    # --- écriture : rapports ------------------------------------------------------------

    @app.post("/projets/{ident}/modeles-rapports")
    def nouveau_modele_rapport(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Ajoute un modèle : `formulaire`, `numero`, `structure`, `filtre`, `decoupage`, `nom` (vide : `0001`, `0002`…),
        ou `rapport` (identifiant) pour faire d'un rapport existant un modèle."""
        p = objet(s, Projet, ident)
        if corps.get("rapport"):
            m = dr.modele_depuis_rapport(s, objet(s, Rapport, str(corps["rapport"])), corps.get("nom"))
        else:
            m = dr.creer_modele(s, p, corps.get("nom"), corps.get("formulaire"), corps.get("numero"), corps.get("structure"),
                                corps.get("filtre"), corps.get("decoupage"))
        return _modele_rapport(s, m)

    @app.post("/projets/{ident}/modeles-rapports/generer")
    def generer_modeles_rapports(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Crée ou actualise en un coup les rapports des modèles du projet (`modeles` : identifiants, tous par défaut).
        Rend `resultats` (`nom`, `etat` : `cree`, `actualise`, `fige` ; `pages`) et les `rapports` du projet."""
        p = objet(s, Projet, ident)
        choisis = [objet(s, ModeleRapport, str(i)) for i in corps["modeles"]] if corps.get("modeles") else None
        faits = dr.generer_depuis_modeles(s, p, choisis)
        return {"resultats": [{"nom": x["modele"].nom, "etat": x["etat"], "pages": x["pages"]} for x in faits],
                "rapports": [_rapport(r) for r in dr.rapports(s, p)]}

    @app.post("/projets/{ident}/modeles-rapports/importer")
    def importer_modeles_rapports(ident: str, s: E, corps: B) -> list[dict[str, Any]]:
        """Reprend les modèles d'un fichier (`xml` : son texte ; `remplacer` : ceux de même nom sont remis aux réglages
        du fichier). Rend, par modèle du fichier : `nom`, `etat` (`ajoute`, `existe`, `remplace`, `formulaire_absent`)."""
        return dr.importer_modeles(s, objet(s, Projet, ident), str(corps.get("xml") or ""), bool(corps.get("remplacer")))

    @app.patch("/modeles-rapports/{ident}")
    def modifier_modele_rapport(ident: str, s: E, corps: B) -> dict[str, Any]:
        m = objet(s, ModeleRapport, ident)
        champs = {c: corps[c] for c in ("nom", "formulaire", "numero", "structure", "filtre", "decoupage") if c in corps}
        return _modele_rapport(s, dr.modifier_modele(s, m, **champs))

    @app.delete("/modeles-rapports/{ident}")
    def supprimer_modele_rapport(ident: str, s: E) -> dict[str, str]:
        """Supprime le modèle ; son rapport et ses pages restent."""
        dr.supprimer_modele(s, objet(s, ModeleRapport, ident))
        return {"id": ident}

    @app.post("/objets/{ident}/actualiser")
    def actualiser_rapport_integre(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Recalcule un rapport intégré, lui seul (EPLAN : actualiser le rapport intégré sélectionné)."""
        return _rapport_integre(dr.actualiser_integre(s, objet(s, ObjetGraphique, ident)))

    @app.post("/projets/{ident}/rapports")
    def nouveau_rapport(ident: str, s: E, corps: B) -> dict[str, Any]:
        """`decoupage` : un bloc de pages par repère de structure (`installation`, `lieu`, `installation_lieu` ; vide
        ou `aucun` : toutes les pages sous `structure`)."""
        r = dr.ajouter_rapport(s, objet(s, Projet, ident), str(corps.get("formulaire") or ""), str(corps.get("numero") or ""),
                               corps.get("structure") or None, corps.get("filtre") or None, corps.get("decoupage"))
        if corps.get("generer", True):
            dr.generer(s, r)
        return _rapport(r)

    @app.post("/projets/{ident}/rapports/actualiser")
    def actualiser_rapports(ident: str, s: E, corps: B) -> list[dict[str, Any]]:
        p = objet(s, Projet, ident)
        dr.actualiser(s, p)
        return [_rapport(r) for r in dr.rapports(s, p)]

    @app.patch("/rapports/{ident}")
    def modifier_rapport(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Change le découpage du rapport (`decoupage` : `aucun`, `installation`, `lieu`, `installation_lieu`) et le
        régénère (`generer: false` : à la prochaine actualisation ; un rapport figé n'est pas régénéré)."""
        r = objet(s, Rapport, ident)
        if "decoupage" in corps:
            dr.regler_decoupage(s, r, corps["decoupage"])
        if corps.get("generer", True) and not r.fige:
            dr.generer(s, r)
        return _rapport(r)

    @app.post("/rapports/{ident}/generer")
    def generer_rapport(ident: str, s: E, corps: B) -> dict[str, Any]:
        r = objet(s, Rapport, ident)
        dr.generer(s, r)
        return _rapport(r)

    @app.post("/rapports/{ident}/figer")
    def figer_rapport(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Fige le rapport (`fige`, vrai par défaut) ou le dégèle (`fige: false`), comme « Auswertung einfrieren »
        d'EPLAN : figé, ses pages ne sont plus régénérées."""
        r = objet(s, Rapport, ident)
        dr.figer_rapport(s, r, bool(corps.get("fige", True)))
        return _rapport(r)

    @app.delete("/rapports/{ident}")
    def supprimer_rapport(ident: str, s: E) -> dict[str, str]:
        r = objet(s, Rapport, ident)
        dr.supprimer_rapport(s, r)
        return {"id": ident}

    # --- écriture : projet ------------------------------------------------------------

    @app.post("/profils/{code}/projets")
    def nouveau_projet(code: str, s: E, corps: B) -> dict[str, str]:
        """Crée un projet sur la version active du standard du profil (droit `projet.creer`). Corps : `code`, `titre`,
        `langue` (défaut : celle du profil), `structures` (facultatif : `=A1+S01`, repères créés avec le projet).
        Comme `tableau projet creer`."""
        code_projet = str(corps.get("code") or "").strip()
        if not code_projet:
            raise refus_http(422, "api.code_projet")
        p = dp.creer_projet(s, code, code_projet, str(corps.get("titre") or "").strip(), corps.get("langue") or None)
        for aspect, c in dp.lire_structure(corps.get("structures") or None).items():
            dp.repere_structure(s, p, aspect, c)
        return ok(p)

    @app.post("/projets/{ident}/structures")
    def nouveau_repere_structure(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Ajoute des repères de structure. Corps : `repere` (`=A1+S01` : un repère par aspect), `description`
        (texte dans la langue du projet). Un repère déjà présent garde son ordre ; sa description est remplacée si
        elle est donnée. Comme `tableau structure ajouter`."""
        p = objet(s, Projet, ident)
        reperes = dp.lire_structure(str(corps.get("repere") or ""))
        if not reperes:
            raise refus_http(422, "api.repere_structure")
        return {"structures": [dp.repere_structure(s, p, aspect, c, corps.get("description") or None).texte
                               for aspect, c in reperes.items()]}

    @app.patch("/projets/{ident}/structures/{repere}")
    def modifier_repere_structure(ident: str, repere: str, s: E, corps: B) -> dict[str, Any]:
        """Modifie un repère de structure (`=A1`, `+S01`) : `code` (renommé partout où il sert : appareils,
        pages), `description` (vide : effacée). Comme la gestion des structures d'EPLAN."""
        p = objet(s, Projet, ident)
        lu = dp.lire_structure(repere)
        if len(lu) != 1:
            raise refus_http(422, "api.un_repere_structure", repere=repere)
        ((aspect, c),) = lu.items()
        r = dp.modifier_repere_structure(s, p, aspect, c, corps.get("code") if "code" in corps else None,
                                         corps.get("description") if "description" in corps else None)
        return {"structure": r.texte}

    @app.delete("/projets/{ident}/structures/{repere}")
    def supprimer_repere_structure(ident: str, repere: str, s: E) -> dict[str, Any]:
        """Supprime un repère de structure **inutilisé** (ni page, ni appareil, ni routage, ni rôle, ni cadre de
        structure) ; 422 sinon, avec ce qui l'utilise. Comme `tableau structure supprimer`."""
        from tableau.db.depot_organiser import supprimer_repere_structure as supprimer

        p = objet(s, Projet, ident)
        lu = dp.lire_structure(repere)
        if len(lu) != 1:
            raise refus_http(422, "api.un_repere_structure", repere=repere)
        ((aspect, c),) = lu.items()
        supprimer(s, p, aspect, c)
        return {"supprime": f"{aspect}{c}"}

    @app.post("/projets/{ident}/structures-inutilisees")
    def supprimer_structures_inutilisees(ident: str, s: E, corps: BF) -> dict[str, Any]:
        """Supprime tous les repères de structure inutilisés (`simuler` : la liste seulement). Comme
        `tableau structure supprimer --inutilises`."""
        from tableau.db.depot_organiser import supprimer_reperes_inutilises

        simuler = bool(corps.get("simuler"))
        return {"simulation": simuler,
                "structures": supprimer_reperes_inutilises(s, objet(s, Projet, ident), simuler=simuler)}

    @app.post("/projets/{ident}/structures/{repere}/deplacer")
    def deplacer_repere_structure(ident: str, repere: str, s: E, corps: B) -> dict[str, Any]:
        """Ordre des repères d'un aspect (glisser dans la gestion des structures d'EPLAN) : corps `position` (rang
        parmi ceux de l'aspect, 0 : premier). L'ordre des pages suit."""
        from tableau.db.depot_organiser import deplacer_repere_structure as deplacer

        p = objet(s, Projet, ident)
        lu = dp.lire_structure(repere)
        if len(lu) != 1:
            raise refus_http(422, "api.un_repere_structure", repere=repere)
        position = nombre(corps, "position")
        if position != int(position):
            raise ErreurDepot(msg("refus.organiser.position"))
        ((aspect, c),) = lu.items()
        return {"structure": f"{aspect}{c}", "rang": deplacer(s, p, aspect, c, int(position))}

    @app.post("/projets/{ident}/structures-trier")
    def trier_structures(ident: str, s: E, corps: BF) -> dict[str, Any]:
        """Trie les repères par code (ordre naturel), d'un aspect (`aspect`) ou de tous."""
        from tableau.db.depot_organiser import trier_reperes_structure

        trier_reperes_structure(s, objet(s, Projet, ident), corps.get("aspect") or None)
        return {"trie": corps.get("aspect") or "tous"}

    @app.get("/projets/{ident}/suppression")
    def apercu_suppression(ident: str, s: L) -> dict[str, Any]:
        """Ce que supprimerait la suppression du projet (pages, appareils, révisions, objets), pour la confirmation."""
        from tableau.db.depot_organiser import bilan_suppression

        return bilan_suppression(s, objet(s, Projet, ident)).en_dict()

    @app.delete("/projets/{ident}")
    def supprimer_projet(ident: str, s: E, corps: BF) -> dict[str, Any]:
        """Supprime **définitivement** le projet et tout son contenu (droit `projet.supprimer`). Corps : `confirmation`,
        le code du projet retapé (sinon 422). 409 si un autre utilisateur y tient un verrou. Non annulable. Comme
        `tableau projet supprimer --confirmer CODE`."""
        from tableau.db.depot_organiser import supprimer_projet as supprimer

        if not isinstance(corps.get("confirmation"), str):
            raise ErreurDepot(msg("refus.organiser.confirmation_corps"))
        return supprimer(s, objet(s, Projet, ident), corps["confirmation"]).en_dict() | {"supprime": True}

    @app.get("/projets/{ident}/standard")
    def apercu_standard(ident: str, s: L, version: str | None = None) -> dict[str, Any]:
        """Passage du projet à la version active du standard (ou `version`) : de, vers, ce qui bloquerait."""
        from tableau.db.depot_organiser import _version_visee, verifier_passage

        p = objet(s, Projet, ident)
        return verifier_passage(s, p, _version_visee(s, p, version)).en_dict()

    @app.post("/projets/{ident}/standard")
    def passer_standard(ident: str, s: E, corps: BF) -> dict[str, Any]:
        """Passe le projet à la version active du standard de son profil (corps `version` : une autre version
        publiée) ; 422 si un code cité par le projet manque. Comme `tableau projet standard`."""
        from tableau.db.depot_organiser import passer_standard as passer

        return passer(s, objet(s, Projet, ident), corps.get("version") or None).en_dict()

    @app.post("/projets/{ident}/pages")
    def nouvelle_page(ident: str, s: E, corps: B) -> dict[str, str]:
        """Corps : `numero`, `nom`, `structure`, `type` (multipolaire), `cartouche`, `echelle` (page d'implantation :
        `1:5` ; `vue` : face, porte, gauche, droite), `formulaire` (page de garde : formulaire du standard ; à défaut
        le premier `usage: garde`)."""
        return ok(ds.creer_page(s, objet(s, Projet, ident), str(corps.get("numero", "")), corps.get("nom") or "",
                                corps.get("structure") or None, corps.get("type") or "multipolaire", corps.get("cartouche"),
                                corps.get("echelle") or None, corps.get("formulaire") or None, corps.get("vue") or None))

    @app.post("/projets/{ident}/appareils")
    def nouvel_appareil(ident: str, s: E, corps: B) -> dict[str, str]:
        return ok(dp.ajouter_appareil(s, objet(s, Projet, ident), corps.get("identifiant") or None, corps.get("structure") or None,
                                      corps.get("article") or None, corps.get("lettre") or None, corps.get("libelle") or None,
                                      definition=corps.get("definition") or None))

    @app.post("/appareils/{ident}/bornes")
    def nouvelles_bornes(ident: str, s: E, corps: B) -> dict[str, Any]:
        fs = dp.ajouter_bornes(s, objet(s, Appareil, ident), str(corps["article"]),
                               int(nombre(corps, "nombre")) if "nombre" in corps else 1, motif=corps.get("motif") or None)
        return {"ids": [str(f.id) for f in fs]}

    @app.delete("/fonctions/{ident}")
    def supprimer_une_fonction(ident: str, s: E) -> dict[str, Any]:
        """Supprime une borne (entière : étages et bornes auxiliaires) ou une broche ajoutée, avec ses symboles et ses
        ponts, comme EPLAN ; une fonction qui appartient à l'article de l'appareil est refusée
        (`depot_projets.supprimer_borne_ou_broche`). Ctrl+Z la rend avec ses symboles."""
        return {"ids": [str(f.id) for f in dp.supprimer_borne_ou_broche(s, objet(s, Fonction, ident))]}

    # --- câbles ------------------------------------------------------------------------------------

    @app.get("/projets/{ident}/cables")
    def cables(ident: str, s: L) -> list[dict[str, Any]]:
        p = objet(s, Projet, ident)
        sc = ds.calculer_schema(s, p)
        return [dc.lire_cable(s, cc.appareil, sc) for cc in sc.cables.values()]

    @app.post("/projets/{ident}/cables")
    def nouveau_cable(ident: str, s: E, corps: B) -> dict[str, str]:
        """Corps : `article` (câble) ; facultatifs : `identifiant` (défaut : proposé, -W1), `structure`, `longueur` (m), `libelle`,
        `ordre` (ordre d'affectation : `source` ou `trait`). Un câble confectionné crée aussi ses fiches."""
        return ok(dc.creer_cable(s, objet(s, Projet, ident), str(corps.get("article") or ""), corps.get("identifiant") or None,
                                 corps.get("structure") or None, corps.get("longueur"), corps.get("libelle") or None,
                                 corps.get("ordre") or None))

    @app.post("/projets/{ident}/generer-cables")
    def generer_cables(ident: str, s: E, corps: B) -> dict[str, Any]:
        """« Kabel automatisch erzeugen » d'EPLAN (`tableau.db.depot_cables_auto`) : génère les câbles des connexions qui
        changent de lieu de montage, les numérote et leur choisit un article. Corps facultatif : `pages` (ids ou noms,
        sinon tout le projet), `connexions` (paires `[de, vers]` de désignations : ces connexions-là, quel que soit leur
        lieu), `article` (imposé), `seulement_completer` (n'ajouter qu'à des câbles existants). Réponse : `crees`,
        `completes`, `laissees` (connexion, raison)."""
        from tableau.db.depot_cables_auto import generer_cables as generer

        p = projet_entier(s, ident)
        pages_choisies = None if corps.get("pages") is None else [_page_du_projet(s, p, x) for x in _liste(corps, "pages")]
        connexions = None
        if corps.get("connexions") is not None:
            try:
                connexions = [(str(de), str(vers)) for de, vers in corps["connexions"]]
            except (TypeError, ValueError):
                raise refus_http(422, "api.connexions_paires") from None
        return generer(s, p, pages_choisies, connexions, corps.get("article") or None, bool(corps.get("seulement_completer"))).en_dict()

    @app.post("/projets/{ident}/supprimer-cables-automatiques")
    def supprimer_cables_automatiques(ident: str, s: E, corps: B) -> dict[str, Any]:
        """« Automatisch erzeugte Kabel löschen » d'EPLAN : retire les câbles générés (corps facultatif `cables` : ids ;
        sinon tous ceux du projet), traits et conducteurs compris ; les câbles manuels restent. Réponse : `supprimes`."""
        from tableau.db.depot_cables_auto import supprimer_cables_automatiques as supprimer

        p = projet_entier(s, ident)
        cables = None if corps.get("cables") is None else [objet(s, Appareil, str(x)) for x in _liste(corps, "cables")]
        return {"supprimes": supprimer(s, p, cables)}

    @app.patch("/conducteurs/{ident}")
    def regler_conducteur(ident: str, s: E, corps: B) -> dict[str, str]:
        """Corps : `section_alternative` (section ou diamètre alternatif saisi, `14 AWG` ; vide : effacée)."""
        f = objet(s, Fonction, ident)
        dc.regler_conducteur(s, f, corps["section_alternative"] if "section_alternative" in corps else dc.INCHANGE)
        return {"id": ident}

    @app.get("/appareils/{ident}/cable")
    def cable(ident: str, s: L) -> dict[str, Any]:
        ap = objet(s, Appareil, ident)
        dc.definition_de_cable(ap)
        return dc.lire_cable(s, ap)

    @app.patch("/appareils/{ident}/cable")
    def regler_cable(ident: str, s: E, corps: B) -> dict[str, str]:
        """Corps (chaque clé facultative) : `ordre` (ordre d'affectation automatique : `source`, comme EPLAN, `trait`, sens
        du tracé, ou `broches`, ordre des broches de la fiche cible), `pe_multiples` (plusieurs conducteurs PE admis),
        `entree` (câble vers le terrain : désignation de son entrée dans l'armoire ; vide : aucune), `longueur_exterieure`
        (m, hors de l'armoire ; vide : effacée), `appareils_raccordes` (« Angeschlossene Geräte als Quelle und Ziel
        verwenden » d'EPLAN : source et cible sans les broches), `section_alternative` (section ou diamètre alternatif,
        `14 AWG` ; vide : effacée), `automatique` (faux : câble généré converti en manuel)."""
        ap = objet(s, Appareil, ident)
        pe, raccordes, auto = corps.get("pe_multiples"), corps.get("appareils_raccordes"), corps.get("automatique")
        dc.modifier_cable(s, ap, corps.get("ordre") or None, None if pe is None else bool(pe),
                          corps["entree"] if "entree" in corps else dc.INCHANGE,
                          corps["longueur_exterieure"] if "longueur_exterieure" in corps else dc.INCHANGE,
                          None if raccordes is None else bool(raccordes),
                          corps["section_alternative"] if "section_alternative" in corps else dc.INCHANGE,
                          None if auto is None else bool(auto))
        return ok(ap)

    @app.get("/appareils/{ident}/article_cable")
    def article_cable(ident: str, s: L, reference: str, fabricant: str | None = None,
                      designation: str | None = None) -> dict[str, Any]:
        """« Artikel erzeugen » d'EPLAN : l'article de câble confectionné tiré du câble du schéma (fiches, brochage lu sur
        le schéma, conducteurs, longueur) : `article` (dictionnaire) et `yaml`, à écrire dans un fichier d'articles du
        profil (comme l'import de catalogues : `bibliotheque/catalogues/articles-crees.yaml`) puis à charger ; la ligne de
        commande l'écrit (`tableau cable article`)."""
        from tableau.ecriture_yaml import texte_yaml

        from tableau.bibliotheque.catalogues import article_yaml

        a = article_yaml(dc.article_depuis_cable(s, objet(s, Appareil, ident), reference, fabricant or None, designation or None))
        return {"cle": f"{a['fabricant']}:{a['reference']}", "article": a,
                "yaml": texte_yaml({"articles": [a]})}

    @app.post("/appareils/{ident}/article_cable")
    def article_cable_dans_profil(ident: str, s: E, corps: B) -> dict[str, Any]:
        """« Artikel erzeugen » écrit dans la base d'articles, comme EPLAN : l'article de câble confectionné tiré du câble
        est écrit dans `bibliotheque/catalogues/articles-crees.yaml` du dossier du profil, puis la bibliothèque est
        rechargée. Corps : `reference` (requise), `fabricant`, `designation`, `remplacer`. Droit `bibliotheque.ecrire` ;
        profil en lecture seule : 422 ; article déjà dans ce fichier : 409 (`existe`), à confirmer par `remplacer` ;
        article d'un autre fichier du profil : refusé. Réponse : `cle`, `article`, `yaml`, `fichier`, `remplace`,
        `chargement`, `constats`."""
        from tableau.ecriture_yaml import texte_yaml

        from tableau.bibliotheque.catalogues import article_yaml
        from tableau.db.depot_ecriture_profil import ecrire_article_dans_profil

        if not corps.get("reference"):
            raise refus_http(422, "api.reference")
        w = objet(s, Appareil, ident)
        a = dc.article_depuis_cable(s, w, str(corps["reference"]), corps.get("fabricant") or None, corps.get("designation") or None)
        r = ecrire_article_dans_profil(s, w.projet.profil, a, bool(corps.get("remplacer")))
        d = article_yaml(a)
        return {"cle": a.cle, "article": d, "yaml": texte_yaml({"articles": [d]}),
                **_ecrit_profil(r)}

    @app.post("/appareils/{ident}/affecter")
    def affecter(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Affectation automatique des conducteurs ; `mode` : `manquants` (défaut) ou `tout` ; `ordre` : `source` ou `trait`
        (défaut : celui du câble)."""
        poses = dc.affecter_conducteurs(s, objet(s, Appareil, ident), str(corps.get("mode") or "manquants"), corps.get("ordre") or None)
        return {"affectations": [{"conducteur": a.conducteur.designation, "connexion": a.texte} for a in poses]}

    @app.post("/conducteurs/{ident}/affectation")
    def affecter_a_la_main(ident: str, s: E, corps: B) -> dict[str, str]:
        """Corps : `a` et `b` (points de connexion des deux bouts, comme `GET /appareils/{id}/cable`) ou `de` et `vers` (désignations)."""
        f = objet(s, Fonction, ident)
        if corps.get("a") and corps.get("b"):
            try:
                de, vers = uuid.UUID(str(corps["a"])), uuid.UUID(str(corps["b"]))
            except ValueError:
                raise refus_http(422, "api.points_ab") from None
        elif corps.get("de") and corps.get("vers"):
            de, vers = str(corps["de"]), str(corps["vers"])
        else:
            raise refus_http(422, "api.a_b_de_vers")
        return ok(dc.affecter_conducteur(s, f, de, vers))

    @app.delete("/conducteurs/{ident}/affectation")
    def desaffecter(ident: str, s: E) -> dict[str, str]:
        dc.desaffecter(s, objet(s, Fonction, ident))
        return {"id": ident}

    @app.post("/conducteurs/{ident}/echanger")
    def echanger_conducteurs(ident: str, s: E, corps: B) -> dict[str, str]:
        """Échange les connexions de ce conducteur et du conducteur `avec` (id) du même câble, comme les flèches et
        l'échange de « Kabel bearbeiten » d'EPLAN (rôle vérifié : PE, N, blindage)."""
        if not corps.get("avec"):
            raise refus_http(422, "api.avec")
        dc.echanger_conducteurs(s, objet(s, Fonction, ident), objet(s, Fonction, str(corps["avec"])))
        return {"id": ident}

    @app.post("/pages/{ident}/definitions_cable")
    def nouveau_trait_cable(ident: str, s: E, corps: B) -> dict[str, str]:
        """Corps : `cable` (id de l'appareil câble), `x1`, `y1`, `x2`, `y2`."""
        return ok(dc.poser_cable(s, objet(s, Page, ident), objet(s, Appareil, str(corps.get("cable") or "")),
                                 *(nombre(corps, k) for k in ("x1", "y1", "x2", "y2"))))

    @app.post("/pages/{ident}/blindages")
    def nouveau_blindage(ident: str, s: E, corps: B) -> dict[str, str]:
        """Symbole de blindage. Corps : `cable` (id de l'appareil câble) ou `conducteur` (id de son blindage), `x1`, `y1`,
        `x2`, `y2` ; facultatifs : `raccord` (bout du point de blindage : `debut`, `fin` (défaut) ou vide), `direction`
        (côté d'où part sa liaison : `bas` par défaut), `nom` (le blindage du câble, `SH1`, s'il en a plusieurs ; même nom
        sur plusieurs pages : un seul blindage réparti)."""
        cible = (objet(s, Fonction, str(corps["conducteur"])) if corps.get("conducteur")
                 else objet(s, Appareil, str(corps.get("cable") or "")))
        raccord = corps.get("raccord", "fin") or None
        return ok(dc.poser_blindage(s, objet(s, Page, ident), cible, *(nombre(corps, k) for k in ("x1", "y1", "x2", "y2")),
                                    raccord, corps.get("direction") or "bas", corps.get("nom") or None))

    # --- fiches (éditeur de fiche) ---------------------------------------------------------------

    @app.get("/projets/{ident}/fiches")
    def fiches(ident: str, s: L) -> list[dict[str, Any]]:
        p = objet(s, Projet, ident)
        sc = ds.calculer_schema(s, p)
        return [df.lire_fiche(s, ap, sc) for ap in sorted(p.appareils, key=lambda a: a.repere) if ap.id in sc.fiches]

    @app.post("/projets/{ident}/fiches")
    def nouvelle_fiche(ident: str, s: E, corps: B) -> dict[str, str]:
        """Corps facultatif : `article` (fiche), `identifiant` (défaut : proposé, -X1), `structure`, `libelle`."""
        return ok(df.creer_fiche(s, objet(s, Projet, ident), corps.get("article") or None, corps.get("identifiant") or None,
                                 corps.get("structure") or None, libelle=corps.get("libelle") or None))

    @app.get("/appareils/{ident}/fiche")
    def fiche(ident: str, s: L) -> dict[str, Any]:
        ap = objet(s, Appareil, ident)
        if not df.est_fiche(ap):
            raise ErreurDepot(msg("refus.api_schemas.fiche", repere=ap.repere))
        return df.lire_fiche(s, ap)

    @app.post("/appareils/{ident}/apparier")
    def apparier(ident: str, s: E, corps: B) -> dict[str, str]:
        """Fiches de plusieurs appareils : apparie la fiche mâle `ident` à la fiche femelle `femelle` (id)."""
        if not corps.get("femelle"):
            raise refus_http(422, "api.femelle")
        male = objet(s, Appareil, ident)
        df.apparier_fiches(s, male, objet(s, Appareil, str(corps["femelle"])))
        return ok(male)

    @app.post("/appareils/{ident}/enficher")
    def enficher(ident: str, s: E, corps: B) -> dict[str, str]:
        """Connecteur de câble enfiché : la fiche `ident` (d'un câble confectionné) dans l'embase `embase` (id) ; la fiche
        mâle des deux porte l'appariement."""
        if not corps.get("embase"):
            raise refus_http(422, "api.embase")
        male, _ = df.enficher(s, objet(s, Appareil, ident), objet(s, Appareil, str(corps["embase"])))
        return ok(male)

    @app.delete("/appareils/{ident}/apparier")
    def desapparier(ident: str, s: E) -> dict[str, str]:
        ap = objet(s, Appareil, ident)
        df.desapparier_fiche(s, ap)
        return ok(ap)

    @app.post("/appareils/{ident}/broches")
    def nouvelles_broches(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Corps : `type` (`male`, `femelle`, `paire`), `nombre` (1 par défaut), `debut` (facultatif)."""
        debut = nombre_facultatif(corps, "debut")
        fs = df.ajouter_broches(s, objet(s, Appareil, ident), str(corps.get("type") or "male"), int(nombre_facultatif(corps, "nombre") or 1),
                                int(debut) if debut is not None else None)
        return {"ids": [str(f.id) for f in fs]}

    @app.post("/appareils/{ident}/broches/trier")
    def trier_les_broches(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Bouton « Sortieren » de l'éditeur de fiche d'EPLAN : `critere` (`numerique`, `alphanumerique`, `page`), et
        facultatif `broches` (ids) : seules ces broches, entre leurs places. Rend l'ordre des broches."""
        ap = objet(s, Appareil, ident)
        choix = [objet(s, Fonction, str(i)) for i in corps["broches"]] if corps.get("broches") else None
        _verbe(s, "deplacer")
        broches = df.trier_broches(s, ap, str(corps.get("critere") or ""), choix)
        return {"ids": [str(b.id) for b in broches], "designations": [b.designation for b in broches]}

    @app.post("/broches/{ident}/deplacer")
    def deplacer_une_broche(ident: str, s: E, corps: B) -> dict[str, str]:
        """La broche au rang `position` (1 = première) de sa fiche."""
        f = objet(s, Fonction, ident)
        _verbe(s, "deplacer")
        df.deplacer_broche(s, f, int(nombre(corps, "position")))
        return ok(f)

    # --- automates (liste des entrées-sorties d'une carte) ------------------------------------------

    def _champs(corps: dict[str, Any], *cles: str) -> dict[str, Any]:
        """Champs présents dans le corps (une valeur vide ou nulle efface) ; les absents ne changent pas."""
        return {k: (None if corps[k] == "" else corps[k]) for k in cles if k in corps}

    def carte(s: Session, ident: str) -> Appareil:
        ap = objet(s, Appareil, ident)
        if not da.est_carte(ap):
            raise ErreurDepot(msg("refus.api_schemas.carte", repere=ap.repere))
        return ap

    @app.get("/projets/{ident}/automates")
    def automates(ident: str, s: L) -> list[dict[str, Any]]:
        p = objet(s, Projet, ident)
        sc = ds.calculer_schema(s, p)
        return [da.lire_carte(s, ap, sc) for ap in sorted(p.appareils, key=lambda a: a.repere) if ap.id in sc.automates]

    @app.post("/projets/{ident}/automates")
    def nouvelle_carte(ident: str, s: E, corps: B) -> dict[str, str]:
        """Corps facultatif : `article`, `identifiant` (défaut : proposé, -A1), `structure`, `libelle`, `station`,
        `chassis`, `emplacement`, `adresse_depart`, `format`."""
        depart = nombre_facultatif(corps, "adresse_depart")
        return ok(da.creer_carte(s, objet(s, Projet, ident), corps.get("article") or None, corps.get("identifiant") or None,
                                 corps.get("structure") or None, libelle=corps.get("libelle") or None,
                                 station=corps.get("station") or None, adresse_depart=int(depart) if depart is not None else None,
                                 format=corps.get("format") or None, chassis=corps.get("chassis") or None,
                                 emplacement=corps.get("emplacement") or None))

    @app.get("/appareils/{ident}/automate")
    def automate(ident: str, s: L) -> dict[str, Any]:
        return da.lire_carte(s, carte(s, ident))

    @app.patch("/appareils/{ident}/automate")
    def regler_automate(ident: str, s: E, corps: B) -> dict[str, str]:
        """Corps : `station`, `chassis`, `emplacement`, `adresse_depart`, `format`, `cpu` (la carte est une CPU de sa
        station), `cpus` (noms de CPU, « CPU: Name » d'EPLAN : celui de la CPU, ou ceux des CPU qui traitent la
        carte ; liste ou texte séparé par des virgules) — présents seulement ; vide ou nul efface."""
        ap = carte(s, ident)
        champs = _champs(corps, "station", "chassis", "emplacement", "adresse_depart", "format", "cpus")
        if "cpu" in corps:
            champs["cpu"] = bool(corps["cpu"])
        da.regler_carte(s, ap, **champs)
        if "a_supprimer" in corps:  # marquée pour suppression (import AML) : marquer ou démarquer
            da.marquer_a_supprimer(s, ap, bool(corps["a_supprimer"]))
        return ok(ap)

    @app.get("/projets/{ident}/stations")
    def stations_automate(ident: str, s: L) -> list[dict[str, Any]]:
        """Stations (CPU) du projet : CPU, format d'adresse de la station, et pour chaque carte son format et
        d'où il vient (`carte`, `station`, `standard`)."""
        return da.stations(objet(s, Projet, ident))

    @app.patch("/projets/{ident}/stations/{station}")
    def regler_station(ident: str, station: str, s: E, corps: B) -> dict[str, Any]:
        """Corps : `cpu` (id ou repère de la carte CPU ; vide ou nul : plus de CPU), `format` (format d'adresse de
        la station, porté par sa CPU ; vide ou nul efface) — présents seulement."""
        p = objet(s, Projet, ident)
        champs: dict[str, Any] = {}
        if "cpu" in corps:
            v = corps["cpu"]
            champs["cpu"] = (None if not v else objet(s, Appareil, str(v)) if _est_uuid(str(v)) else str(v))
        if "format" in corps:
            champs["format"] = corps["format"] or None
        cpu = da.regler_station(s, p, station, **champs)
        return {"station": station, "cpu": cpu.repere if cpu else None}

    def _est_uuid(texte: str) -> bool:
        try:
            uuid.UUID(texte)
            return True
        except ValueError:
            return False

    @app.post("/appareils/{ident}/changer_article")
    def changer_article(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Change l'article d'une carte ou d'un câble : corps `article` (clé), `simuler`. Carte : points repris par
        désignation ; rapport `repris`, `en_trop`, `manquants`, `conflits`, `ecrit` (rien d'écrit en cas de conflit).
        Câble (« Kabel bearbeiten » d'EPLAN) : `correspondances` `{conducteur du câble: position du nouvel article}`
        (réaffectation choisie, comme les flèches de la liste des connexions) ; câble confectionné compris (ses fiches
        suivent l'article) ; rapport de `depot_cables.verifier_article_cable` et `ecrit` (un conflit refuse tout)."""
        if not corps.get("article"):
            raise refus_http(422, "api.article")
        ap = objet(s, Appareil, ident)
        if dc.est_cable(ap):
            correspondances = corps.get("correspondances") or {}
            if not isinstance(correspondances, dict):
                raise refus_http(422, "api.correspondances")
            return dc.changer_article_cable(s, ap, str(corps["article"]), not corps.get("simuler"), correspondances)
        return da.changer_article(s, carte(s, ident), str(corps["article"]), not corps.get("simuler"))

    @app.get("/projets/{ident}/bus")
    def topologie_bus(ident: str, s: L) -> dict[str, Any]:
        """Topologie de bus (navigateur de bus d'EPLAN) : un élément par bus (réseau logique : maître, système,
        réseaux physiques, stations dans l'ordre déduit des liaisons, ports et liaisons, saisies ou déduites des
        lignes du schéma), les réseaux physiques, les systèmes de bus connus et les câbles du projet."""
        from tableau.db.depot_cables import est_cable
        from tableau.db.depot_projets import moteur_projet

        p = objet(s, Projet, ident)
        sc = ds.calculer_schema(s, p)
        return {"topologie": da.topologie(p, sc), "reseaux_physiques": da.reseaux_physiques(p, sc),
                "systemes": [{"code": x.code, "libelle": x.libelle, "adresse": x.adresse, "ethernet": x.ethernet}
                             for x in moteur_projet(p).systemes_bus().values()],
                "cables": [{"id": str(a.id), "repere": a.repere} for a in sorted(p.appareils, key=lambda a: a.repere) if est_cable(a)]}

    @app.post("/projets/{ident}/liaisons_bus")
    def nouvelle_liaison_bus(ident: str, s: E, corps: B) -> dict[str, str]:
        """Relie deux ports de bus : corps `a`, `b` (ids des points de connexion automate de type bus), `cable`
        (id d'un câble du projet, facultatif)."""
        p = objet(s, Projet, ident)
        a, b = objet(s, Fonction, str(corps.get("a"))), objet(s, Fonction, str(corps.get("b")))
        if a.appareil.projet_id != p.id:
            raise ErreurDepot(msg("refus.api_schemas.nouvelle_liaison_bus", repere=a.repere))
        cable = objet(s, Appareil, str(corps["cable"])) if corps.get("cable") else None
        return ok(da.relier_ports(s, a, b, cable))

    @app.patch("/liaisons_bus/{ident}")
    def modifier_liaison_bus(ident: str, s: E, corps: B) -> dict[str, str]:
        """Corps : `cable` (id d'un câble du projet ; vide ou nul : aucun)."""
        from tableau.db.projets import LiaisonBus

        l = objet(s, LiaisonBus, ident)
        if "cable" in corps:
            da.modifier_liaison_bus(s, l, objet(s, Appareil, str(corps["cable"])) if corps["cable"] else None)
        return ok(l)

    @app.delete("/liaisons_bus/{ident}")
    def supprimer_liaison_bus(ident: str, s: E) -> dict[str, str]:
        from tableau.db.projets import LiaisonBus

        l = objet(s, LiaisonBus, ident)
        i = str(l.id)
        da.supprimer_liaison_bus(s, l)
        return {"id": i}

    @app.post("/pages/{ident}/vue_ensemble")
    def vue_ensemble(ident: str, s: E, corps: B) -> dict[str, str]:
        """Vue d'ensemble d'un appareil sur une page de type `vue_ensemble` (vue d'ensemble automate pour une carte).
        Corps : `appareil` (id ; `carte` est accepté), `x`, `y`, `cote`, `pas`, `designations` (défaut : tous les points)."""
        from tableau.db.depot_vues_ensemble import poser_vue_ensemble

        pg = objet(s, Page, ident)
        d = corps.get("designations") or ()
        pas = nombre_facultatif(corps, "pas")
        b = poser_vue_ensemble(s, objet(s, Appareil, str(corps.get("appareil") or corps.get("carte"))), pg,
                               float(corps.get("x", 40)), float(corps.get("y", 60)), str(corps.get("cote") or "haut"), pas,
                               d.split(",") if isinstance(d, str) else d)
        return {"id": str(b.id)}

    @app.get("/appareils/{ident}/representations")
    def representations(ident: str, s: L) -> dict[str, Any]:
        """Représentations de l'appareil, par fonction : page, type (principale, paire, vue_ensemble), renvois."""
        from tableau.db.depot_vues_ensemble import lire_representations

        return lire_representations(s, objet(s, Appareil, ident))

    @app.get("/appareils/{ident}/lignes_rapport")
    def lignes_rapport(ident: str, s: L) -> list[dict[str, Any]]:
        """Lignes des pages de rapport qui portent l'appareil (nomenclatures d'abord) : `page`, `nom`, `titre`,
        `formulaire`, `ligne` (rang dans la page) ; l'éditeur ouvre la page et met la ligne en évidence."""
        from tableau.db.depot_rapports import lignes_de_l_appareil

        ap = objet(s, Appareil, ident)
        return lignes_de_l_appareil(s, ap.projet, ap.repere)

    @app.post("/appareils/{ident}/points_automate")
    def nouveaux_points_automate(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Corps : `type` (`DI`, `DO`, `AI`, `AO`, `alimentation`, `bus`), `nombre` (1), `debut`, ou `designations`
        (liste, ou texte séparé par des virgules : `L+, M`) ; `poles` : points multipolaires (`{d}+, {d}-`)."""
        debut = nombre_facultatif(corps, "debut")
        designations = corps.get("designations")
        if isinstance(designations, str):
            designations = [x.strip() for x in designations.split(",") if x.strip()]
        poles = corps.get("poles")
        if isinstance(poles, str):
            poles = [x.strip() for x in poles.split(",") if x.strip()]
        fs = da.ajouter_points_automate(s, objet(s, Appareil, ident), str(corps.get("type") or "DI"),
                                        int(nombre_facultatif(corps, "nombre") or 1), int(debut) if debut is not None else None,
                                        designations or None, poles=poles or None)
        return {"ids": [str(f.id) for f in fs]}

    @app.patch("/points_automate/{ident}")
    def modifier_point_automate(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Corps : `adresse`, `mnemonique`, `texte` (texte de fonction), `voie`, `designation`, `poles` (liste, ou
        texte séparé par des virgules), et pour un port de bus `bus`, `adresse_station`, `systeme`, `sens`
        (`entree`, `sortie`), `maitre`, `reseau_physique`, `interface` (interface de bus), `principal` (port
        principal de l'interface), `a_supprimer` (marqué pour suppression ; faux : démarqué) (présents seulement)."""
        f = objet(s, Fonction, ident)
        champs = _champs(corps, "adresse", "mnemonique", "texte", "voie", "designation", "bus", "adresse_station",
                         "systeme", "sens", "reseau_physique", "interface")
        for cle in ("maitre", "principal"):
            if cle in corps:
                champs[cle] = bool(corps[cle])
        if "poles" in corps:
            v = corps["poles"]
            champs["poles"] = [x.strip() for x in v.split(",") if x.strip()] if isinstance(v, str) else (v or None)
        da.modifier_point_automate(s, f, **champs)
        if "a_supprimer" in corps:  # marqué pour suppression (import AML) : marquer ou démarquer
            da.marquer_a_supprimer(s, f, bool(corps["a_supprimer"]))
        return {"id": str(f.id), "repere": f.repere, "adresse": f.adresse, "mnemonique": f.mnemonique,
                "bus": f.bus, "adresse_station": f.adresse_station, "poles": da.poles(f), **da.reglages_port(f),
                "a_supprimer": da.a_supprimer(f)}

    @app.post("/projets/{ident}/adresser")
    def adresser(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Corps facultatif : `cartes` (ids, dans l'ordre ; défaut : toutes, de la station `station` si donnée),
        `debut`, `format`, `manquants` (seulement les points sans adresse)."""
        p = objet(s, Projet, ident)
        ids = corps.get("cartes") or []
        liste = [carte(s, str(x)) for x in ids] if ids else da.cartes(p, corps.get("station") or None)
        debut = nombre_facultatif(corps, "debut")
        changements = da.adresser(s, liste, int(debut) if debut is not None else None, corps.get("format") or None,
                                  bool(corps.get("manquants")))
        return {"cartes": len(liste), "changements": [{"point": f.repere, "avant": avant, "apres": apres}
                                                      for f, avant, apres in changements]}

    @app.get("/projets/{ident}/automates.aml")
    def automates_aml(ident: str, s: L, structure: str | None = None, station: str | None = None) -> Response:
        """Configuration automate en AutomationML (CAEX 3.0) : stations, châssis, emplacements, cartes et
        points de connexion automate avec adresse, mnémonique, texte de fonction et bus."""
        from tableau.exports.aml import exporter_aml, nom_fichier_aml

        p = objet(s, Projet, ident)
        contenu = exporter_aml(s, p, structure, station)
        return Response(contenu, media_type="application/xml",
                        headers={"content-disposition": piece_jointe(nom_fichier_aml(p, structure))})

    @app.post("/projets/{ident}/automates.aml")
    def importer_automates_aml(ident: str, s: E, contenu: Annotated[bytes, Body(media_type="application/xml")],
                               simuler: bool = False, station: str | None = None,
                               changer_articles: bool = False) -> dict[str, Any]:
        """Import AutomationML de la configuration automate : le corps est le fichier, téléversé tel quel
        (`application/xml`). Mise à jour par repère, cartes et points absents créés, rien supprimé ;
        `simuler` : le rapport seul. En cas de conflit, rien n'est écrit."""
        from tableau.db.depot_aml import importer_aml

        _verbe(s, "importer")
        return importer_aml(s, projet_entier(s, ident), contenu, not simuler, station or None, changer_articles)

    # --- DXF et échange XML du projet ----------------------------------------------------------------

    @app.get("/pages/{ident}.dxf")
    def page_dxf(ident: str, s: L, reel: bool = False) -> Response:
        """Page en DXF (R2000, mm) : calques, symboles en blocs, textes ; `reel` : implantation en mm réels."""

        from tableau.exports.dxf import exporter_dxf_page, nom_fichier_dxf

        pg = objet(s, Page, ident)
        return Response(exporter_dxf_page(s, pg, reel), media_type="application/dxf",
                        headers={"Content-Disposition": piece_jointe(nom_fichier_dxf(pg))})

    @app.get("/pages/{ident}.glb")
    def page_glb(ident: str, s: L, porte_ouverte: bool = False) -> Response:
        """Modèle 3D du lieu de montage de la page d'implantation en glTF binaire (Pro Panel, étape 1) ;
        `porte_ouverte` : la porte tournée de son angle d'ouverture."""

        from tableau.db.depot_3d import maillages, scene
        from tableau.exports.gltf import exporter_glb, nom_fichier_glb

        pg = objet(s, Page, ident)
        sc = scene(s, pg)
        return Response(exporter_glb(sc, porte_ouverte, maillages(s, sc)), media_type="model/gltf-binary",
                        headers={"Content-Disposition": piece_jointe(nom_fichier_glb(pg))})

    @app.get("/pages/{ident}.step")
    def page_step(ident: str, s: L) -> Response:
        """Modèle 3D du lieu de montage en STEP (ISO 10303-21, AP214 ; Pro Panel, étape 4) : armoire, porte fermée,
        plaque, rails, goulottes, accessoires et appareils en solides parallélépipédiques nommés par repère (les
        modèles 3D d'article glTF et STL y sont leur boîte englobante ; un modèle tiré d'un fichier STEP du fabricant y
        garde ses solides si OpenCASCADE est installé : en-tête `X-Tableau-Solides-Fabricant`)."""

        from tableau.db.depot_3d import scene
        from tableau.exports.step import exporter_step_solides, nom_fichier_step

        pg = objet(s, Page, ident)
        nom = nom_fichier_step(pg)
        contenu, solides = exporter_step_solides(s, scene(s, pg), nom)
        return Response(contenu, media_type="model/step",
                        headers={"Content-Disposition": piece_jointe(nom),
                                 "X-Tableau-Solides-Fabricant": str(solides)})

    @app.get("/projets/{ident}/dxf")
    def projet_dxf(ident: str, s: L, structure: str | None = None,
                   page: Annotated[list[str] | None, Query()] = None) -> Response:
        """Pages en DXF, une par fichier, dans une archive zip (filtre de structure ou noms de page)."""

        from tableau.exports.dxf import exporter_dxf_projet, nom_fichier_zip

        p = objet(s, Projet, ident)
        return Response(exporter_dxf_projet(s, p, structure, page or None), media_type="application/zip",
                        headers={"Content-Disposition": piece_jointe(nom_fichier_zip(p, structure))})

    @app.post("/pages/{ident}/dxf")
    def importer_page_dxf(ident: str, s: E, contenu: Annotated[bytes, Body(media_type="application/dxf")],
                          x: float = 0.0, y: float = 0.0, echelle: float = 1.0,
                          calque: Annotated[list[str] | None, Query()] = None, simuler: bool = False) -> dict[str, Any]:
        """Import DXF en dessin libre (toute page de dessin, schéma compris, comme EPLAN) : le corps est le fichier, téléversé tel
        quel. Rapport : objets créés par type, entités non gérées et ignorées, unités, remarques."""
        from tableau.db.depot_dxf import importer_dxf

        _verbe(s, "importer")
        return importer_dxf(s, objet(s, Page, ident), contenu, x, y, echelle, calque or None, not simuler)

    @app.get("/projets/{ident}/projet.xml")
    def projet_xml(ident: str, s: L, revisions: bool = False) -> Response:
        """Le projet entier en XML (format d'échange documenté et versionné)."""

        from tableau.exports.xml_projet import exporter_xml, nom_fichier_xml

        p = objet(s, Projet, ident)
        return Response(exporter_xml(s, p, revisions), media_type="application/xml",
                        headers={"Content-Disposition": piece_jointe(nom_fichier_xml(p))})

    @app.post("/profils/{code}/projets.xml")
    def importer_projet_xml(code: str, s: E, contenu: Annotated[bytes, Body(media_type="application/xml")],
                            code_projet: str = "", titre: str | None = None,
                            simuler: bool = False) -> dict[str, Any]:
        """Recrée le projet du fichier dans le profil `code`, sous `code_projet` (défaut : le code du fichier).
        Articles absents : constats ; fichier incohérent : refus (422), rien d'écrit."""
        from tableau.db.depot import profil_par_code
        from tableau.db.depot_xml import importer_xml

        r = importer_xml(s, contenu, code_projet or None, code, titre, not simuler)
        if r["ecrit"]:
            p = dp.projet_par_code(s, profil_par_code(s, code), r["projet"])
            r["id"] = str(p.id)
        return r

    # --- projets de base du profil (« Basisprojekt » d'EPLAN) ---------------------------------------------------

    @app.get("/profils/{code}/projets_base")
    def lister_projets_base(code: str, s: L) -> list[dict[str, Any]]:
        """Projets de base du profil (`<profil>/projets_base/*.xml`) : `nom`, `fichier`, `code`, `titre`."""
        from tableau.db.depot import profil_par_code
        from tableau.db.projets_base import projets_base

        return projets_base(profil_par_code(s, code))

    @app.post("/profils/{code}/projets_base/{nom}")
    def nouveau_depuis_projet_base(code: str, nom: str, s: E, corps: B) -> dict[str, Any]:
        """Nouveau projet depuis le projet de base `nom` du profil (comme « Neues Projekt » d'EPLAN, qui part toujours
        d'un projet de base) : corps `code` (requis), `titre`, `simuler`. Réponse : rapport de l'import, `id`."""
        from tableau.db.depot import profil_par_code
        from tableau.db.projets_base import nouveau_depuis_base

        pr = profil_par_code(s, code)
        if not str(corps.get("code") or "").strip():
            raise refus_http(422, "api.code")
        r = nouveau_depuis_base(s, pr, nom, str(corps["code"]).strip(), corps.get("titre") or None, not corps.get("simuler"))
        if r["ecrit"]:
            r["id"] = str(dp.projet_par_code(s, pr, r["projet"]).id)
        return r

    @app.post("/projets/{ident}/projet_base")
    def enregistrer_projet_base(ident: str, s: E, corps: B) -> dict[str, Any]:
        """« Basisprojekt erstellen » d'EPLAN : le projet écrit comme projet de base `nom` du profil
        (`projets_base/<nom>.xml` du dossier du profil). Droit `bibliotheque.ecrire` ; profil en lecture seule : 422 ;
        fichier existant : 409 (`existe`), à confirmer par `remplacer: true`."""
        from tableau.db.projets_base import enregistrer_base

        return enregistrer_base(s, projet_entier(s, ident), str(corps.get("nom") or ""), bool(corps.get("remplacer")))

    @app.post("/projets/{ident}/projet.xml")
    def fusionner_projet_xml(ident: str, s: E, contenu: Annotated[bytes, Body(media_type="application/xml")],
                             pages_existantes: str = "refuser", simuler: bool = False) -> dict[str, Any]:
        """Fusionne le projet du fichier dans ce projet, comme l'insertion d'une macro de page d'EPLAN : appareils de
        même repère repris, pages ajoutées (`pages_existantes` : `refuser` une page de même nom, défaut, `ajouter`
        au numéro libre suivant, ou `ecraser` la page du projet, supprimée avec son contenu). Fichier incohérent ou page en double : refus (422), rien d'écrit."""
        from tableau.db.depot_xml import fusionner_xml

        _verbe(s, "fusionner")
        return fusionner_xml(s, projet_entier(s, ident), contenu, pages_existantes, not simuler)

    @app.post("/projets/{ident}/mnemoniques")
    def mnemoniques(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Import d'une table de mnémoniques (csv) ou d'une liste d'affectation (SDF, SEQ, ASC de STEP 7). Corps :
        `contenu` (texte) ou `contenu_base64` (octets du fichier, pour l'ASC en OEM 852), `format` (`csv`, `sdf`,
        `seq`, `asc` ; défaut : l'extension de `nom`, sinon deviné), `nom`, `station`, `simuler`, `remplacer`, `forcer`."""
        from tableau.db.depot_automates_liste import decoder_base64, format_de, importer_liste

        contenu: str | bytes = (decoder_base64(str(corps["contenu_base64"])) if corps.get("contenu_base64")
                                else str(corps.get("contenu") or ""))
        fmt = corps.get("format") or format_de(corps.get("nom"), contenu)
        if fmt == "csv":
            return da.importer_mnemoniques(s, projet_entier(s, ident), contenu, corps.get("station") or None,
                                           not corps.get("simuler"), bool(corps.get("remplacer")), bool(corps.get("forcer")))
        return importer_liste(s, projet_entier(s, ident), contenu, fmt, corps.get("nom"), corps.get("station") or None,
                              not corps.get("simuler"), bool(corps.get("remplacer")), bool(corps.get("forcer")))

    @app.get("/projets/{ident}/liste_affectation")
    def liste_affectation(ident: str, s: L, format: str = "sdf", station: str | None = None, cpu: str | None = None) -> Response:
        """Liste d'affectation pour le logiciel d'automate : `format` `sdf`, `seq`, `asc` (STEP 7) ou `csv`, d'une
        station (`station`) ou d'une CPU (`cpu`)."""
        from tableau.db.depot_automates_liste import exporter_liste

        p = objet(s, Projet, ident)
        contenu = exporter_liste(p, format, station or None, cpu or None)
        nom = f"Affectation_{p.code}{'_' + station if station else ''}.{format}"
        return Response(contenu, media_type="text/csv" if format == "csv" else "text/plain",
                        headers={"content-disposition": piece_jointe(nom)})

    @app.post("/projets/{ident}/mnemoniques_automatiques")
    def mnemoniques_automatiques(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Mnémoniques par suivi des cibles. Corps : `points` (ids des points ; défaut : tous, de la station
        `station` si donnée), `format` (défaut `{nom}`), `remplacer`, `simuler`."""
        from tableau.db.depot_automates_liste import FORMAT_MNEMONIQUE
        from tableau.db.depot_automates_liste import mnemoniques_automatiques as auto

        p = projet_entier(s, ident)
        ids = corps.get("points") or []
        points = [objet(s, Fonction, str(x)) for x in ids] or None
        if points and any(f.appareil.projet_id != p.id for f in points):
            raise refus_http(422, "api.points_projet")
        return auto(s, p, points, corps.get("station") or None, str(corps.get("format") or FORMAT_MNEMONIQUE),
                    bool(corps.get("remplacer")), not corps.get("simuler"))

    @app.post("/projets/{ident}/deplacer_points_automate")
    def deplacer_points_automate(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Déplace les entrées-sorties d'un point automate vers un autre (« SPS-Ein-/Ausgänge verschieben »).
        Corps : `source`, `cible` (ids des points), `voie` (toute la voie)."""
        from tableau.db.depot_automates_liste import deplacer_points

        p = projet_entier(s, ident)
        a, b = objet(s, Fonction, str(corps.get("source"))), objet(s, Fonction, str(corps.get("cible")))
        if a.appareil.projet_id != p.id or b.appareil.projet_id != p.id:
            raise refus_http(422, "api.points_projet")
        paires = deplacer_points(s, a, b, bool(corps.get("voie")))
        return {"paires": [{"source": x, "cible": y} for x, y in paires]}

    @app.post("/projets/{ident}/appareils_tableur/apercu")
    def apercu_appareils_tableur(ident: str, s: L, contenu: Annotated[bytes, Body(media_type="application/octet-stream")],
                                 format: str = "csv", feuille: str | None = None, separateur: str | None = None,
                                 entetes: int = 1, schema: str | None = None) -> dict[str, Any]:
        """Import d'appareils d'un tableur, étape 1 (source de données d'EPLAN) : champs du fichier, premières lignes,
        feuilles d'un classeur, schéma d'affectation proposé (ou celui gardé sous `schema`) et schémas gardés."""
        from tableau.db.depot_import_appareils import apercu

        return apercu(projet_entier(s, ident), contenu, format, feuille or None, separateur or None, entetes, schema or None)

    @app.post("/projets/{ident}/appareils_tableur")
    def importer_appareils_tableur(ident: str, s: E, contenu: Annotated[bytes, Body(media_type="application/octet-stream")],
                                   format: str = "csv", affectation: str | None = None, schema: str | None = None,
                                   feuille: str | None = None, separateur: str | None = None, entetes: int = 1,
                                   simuler: bool = False, mettre_a_jour: bool = False, forcer: bool = False,
                                   enregistrer: str | None = None) -> dict[str, Any]:
        """Import d'appareils d'un tableur (« Gerätedaten importieren » d'EPLAN) : corps = le fichier (CSV, TXT, XLSX,
        XLSM) ; `affectation` : schéma d'affectation en JSON ({champ: propriété}), sinon celui gardé sous `schema`,
        sinon proposé ; `enregistrer` : le garder dans le projet sous ce nom. Rapport : créés, repris, conflits, écrit."""
        import json

        from tableau.db.depot_import_appareils import importer

        try:
            table = json.loads(affectation) if affectation else None
        except ValueError:
            raise refus_http(422, "api.import_appareils.affectation") from None
        if table is not None and not isinstance(table, dict):
            raise refus_http(422, "api.import_appareils.affectation")
        return importer(s, projet_entier(s, ident), contenu, format, table, schema or None, feuille or None,
                        separateur or None, entetes, not simuler, mettre_a_jour, forcer, enregistrer or None)

    @app.get("/projets/{ident}/thermique")
    def thermique(ident: str, s: L) -> dict[str, Any]:
        """Conception thermique (« Gesamtverlustleistung » d'EPLAN Pro Panel, IEC/TR 60890) : par lieu de montage, réglages
        (portés par son armoire), appareils placés comptés avec leur puissance dissipée et leur facteur de simultanéité,
        total, surface effective, échauffement, température intérieure et refroidissement à prévoir."""
        from tableau.db.depot_thermique import INSTALLATIONS, bilans

        return {"champs": bilans(s, projet_entier(s, ident)), "installations": list(INSTALLATIONS)}

    @app.get("/projets/{ident}/poids")
    def poids(ident: str, s: L) -> dict[str, Any]:
        """Poids total de chaque armoire (« Gesamtgewicht » d'EPLAN Pro Panel) : par lieu de montage, total (kg),
        appareils placés et objets d'implantation comptés (attribut `poids` de leur article), éléments sans poids."""
        from tableau.db.depot_poids import bilans

        return {"champs": bilans(s, projet_entier(s, ident))}

    # --- implantation 2D (navigateur d'implantation) -----------------------------------------------

    def rail_du_corps(s: Session, pg: Page, corps: dict[str, Any]) -> ObjetImplantation | None:
        r = corps.get("rail")
        if not r:
            return None
        try:
            return objet(s, ObjetImplantation, str(r))
        except HTTPException:
            return di.objet_par_designation(s, pg.projet, str(r))

    @app.get("/pages/{ident}/implantation")
    def implantation(ident: str, s: L) -> dict[str, Any]:
        return di.lire_page(s, objet(s, Page, ident))

    @app.get("/pages/{ident}/3d")
    def implantation_3d(ident: str, s: L) -> dict[str, Any]:
        """Scène 3D du lieu de montage de la page d'implantation (Pro Panel, étape 1), tirée de l'implantation :
        armoire, porte (charnière, axe, ouverture), éléments en pavés (mm ; x à droite, y en haut, z vers la porte)
        et contrôles 3D (collisions, profondeur, porte, vues de côté) avec les éléments en cause."""
        from tableau.db.depot_3d import scene

        return scene(s, objet(s, Page, ident))

    @app.post("/pages/{ident}/objets_topologie")
    def nouvel_objet_topologie(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Objet du réseau de topologie d'une page de topologie (mm sur la page). Corps : `type` ; `point` (point de
        routage) : `x`, `y`, facultatifs `designation`, `structure` (`+S01` : point de routage de structure, il
        représente l'armoire), `longueur` (m) ; `cible` (appareil de terrain, bout de route) : `appareil` (id ou repère),
        `x`, `y` ; `chemin` (chemin de routage) : `points` (`[[x, y], …]`, au moins deux), facultatifs `depart`,
        `arrivee` (id ou désignation d'un point ou d'une cible ; sinon le point au bout, créé s'il manque),
        `designation`, `longueur` (m ; sinon tracé × échelle), `type_chemin`, `section` (mm²). Réponse : l'objet."""
        from tableau.db import depot_topologie as dt

        pg = objet(s, Page, ident)
        type_ = str(corps.get("type") or "")
        if type_ == "point":
            o = dt.ajouter_point(s, pg, nombre(corps, "x"), nombre(corps, "y"), corps.get("designation") or None,
                                 corps.get("structure") or None, corps.get("longueur"))
        elif type_ == "cible":
            ref = str(corps.get("appareil") or "")
            try:
                ap = s.get(Appareil, uuid.UUID(ref))
            except ValueError:
                ap = None
            o = dt.ajouter_cible(s, pg, ap if ap is not None else ref, nombre(corps, "x"), nombre(corps, "y"))
        elif type_ == "chemin":
            o = dt.ajouter_chemin(s, pg, corps.get("points"), corps.get("depart") or None, corps.get("arrivee") or None,
                                  corps.get("designation") or None, corps.get("longueur"), corps.get("type_chemin") or None,
                                  corps.get("section"))
        else:
            raise ErreurDepot(msg("refus.topologie.type", valeur=type_))
        return dt.decrire(o)

    @app.get("/projets/{ident}/topologie")
    def topologie(ident: str, s: L) -> dict[str, Any]:
        """Réseau de topologie du projet et son routage mémorisé (navigateur de topologie) : `etat` (absent, a_jour,
        perime), `pages` (objets du réseau, longueurs, remplissage), `connexions`, `cables` (bouts, chemins, longueur,
        statut `route`, `sans_bout`, `sans_chemin`), `appareils_libres`, `structures_libres`."""
        from tableau.db import depot_topologie as dt

        return dt.lire(s, objet(s, Projet, ident))

    @app.post("/projets/{ident}/topologie/router")
    def router_topologie(ident: str, s: E) -> dict[str, Any]:
        """Commande Router de la topologie : chaque connexion et chaque câble entre deux bouts du réseau prend le plus
        court trajet ; longueurs, chemins et remplissage mémorisés. Réponse : comme `GET /projets/{id}/topologie`."""
        from tableau.db import depot_topologie as dt

        p = objet(s, Projet, ident)
        dt.router(s, p)
        return dt.lire(s, p)

    @app.get("/pages/{ident}/routage")
    def routage(ident: str, s: L) -> dict[str, Any]:
        """Routage des fils mémorisé du lieu de montage de la page (Pro Panel, étape 2) : `etat` (absent, a_jour,
        perime), `calcule_le`, `parametres`, `liste` (un fil par connexion : de, vers, couleur, section, statut,
        longueur, chemin, points 3D) et `remplissage` (goulottes et chemins de routage)."""
        from tableau.db.depot_routage import lire

        return lire(s, objet(s, Page, ident))

    @app.post("/pages/{ident}/routage")
    def router_fils(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Route les fils du lieu de montage de la page et mémorise longueurs et chemins (comme « Verbindungen routen »
        d'EPLAN). Corps facultatif (sinon les réglages du standard) : `reserve` (par extrémité), `distance_max`,
        `longueur_supplementaire`, `longueur_passage` (mm), `rayon_facteur`, `courbure_longueur`, `diagonale_section`
        (mm² : raccordement en diagonale à partir de cette section ; 0 : jamais), `trace_plage` (`diagonal`,
        `orthogonal` : pose dans les plages de routage)."""
        from tableau.db.depot_routage import REGLAGES, lire, router

        pg = objet(s, Page, ident)
        router(s, pg, **{k: corps[k] for k in (*REGLAGES, "courbure_longueur", "trace_plage") if k in corps})
        return lire(s, pg)

    @app.get("/pages/{ident}/routage/traces")
    def traces_routage(ident: str, s: L) -> list[dict[str, Any]]:
        """Tracés imposés du lieu de montage de la page (Verlegestreckenvorgabe d'EPLAN) : `cle` (`de|vers` d'une
        connexion, `cable:-W1` d'un câble), `passages` (porteurs à traverser dans l'ordre), `fige`."""
        from tableau.db.depot_routage import lire_traces

        return lire_traces(s, objet(s, Page, ident))

    def appareils_du_corps(s: Session, p: Projet, valeurs: Any) -> list[Appareil]:
        """Appareils donnés par leur id ou leur repère (liste, ou repères séparés par des virgules)."""
        from tableau.db.depot_projets import appareil_par_repere

        if isinstance(valeurs, str):
            valeurs = [v.strip() for v in valeurs.split(",") if v.strip()]
        sortie = []
        for v in valeurs or []:
            try:
                uuid.UUID(str(v))
            except ValueError:
                sortie.append(appareil_par_repere(p, str(v)))
            else:
                a = objet(s, Appareil, str(v))
                if a.projet_id != p.id:
                    raise refus_http(404, "api.objet_inconnu", type="appareil", ident=str(v))
                sortie.append(a)
        return sortie

    @app.get("/projets/{ident}/barres_phase")
    def barres_phase(ident: str, s: L) -> list[dict[str, Any]]:
        """Liaisons par barre de phase du projet (« Phasenschienenverbindung » d'EPLAN) : `designation`, `article`,
        `quantite`, `points` et `appareils` réunis, `connexions` portées (hors routage, hors liste des fils), `poles`."""
        return dba.lire_barres(s, objet(s, Projet, ident))

    @app.post("/projets/{ident}/barres_phase")
    def creer_barre_phase(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Convertit des connexions du schéma en une liaison par barre de phase. Corps : `appareils` (ids ou repères,
        deux au moins : toutes les connexions qui les relient entre eux) ou `connexions` (liste de `"de|vers"` ou de
        `{de, vers}`) ; facultatifs : `article` (le peigne), `designation` (sinon `BP1`…), `quantite`."""
        p = objet(s, Projet, ident)
        b = dba.creer_barre_phase(s, p, appareils_du_corps(s, p, corps.get("appareils")), corps.get("connexions") or None,
                                  corps.get("article") or None, corps.get("designation") or None,
                                  corps["quantite"] if corps.get("quantite") not in (None, "") else 1)
        return next(x for x in dba.lire_barres(s, p) if x["id"] == str(b.id))

    @app.patch("/barres_phase/{ident}")
    def modifier_barre_phase(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Corps : `article` (vide : aucun), `designation`, `quantite`, `ajouter`, `retirer` (appareils : ids ou
        repères ; ceux retirés retrouvent des fils)."""
        b = objet(s, BarrePhase, ident)
        dba.modifier_barre_phase(s, b, **{k: corps[k] for k in ("article", "designation", "quantite") if k in corps},
                                 ajouter=appareils_du_corps(s, b.projet, corps.get("ajouter")),
                                 retirer=appareils_du_corps(s, b.projet, corps.get("retirer")))
        return next(x for x in dba.lire_barres(s, b.projet) if x["id"] == str(b.id))

    @app.delete("/barres_phase/{ident}")
    def supprimer_barre_phase(ident: str, s: E) -> dict[str, Any]:
        """Retire la barre de phase : ses connexions redeviennent des fils (le schéma ne change pas)."""
        b = objet(s, BarrePhase, ident)
        dba.supprimer_barre_phase(s, b)
        return {"supprime": True}

    # --- articles du projet sans appareil (fournitures) et navigateur de nomenclature -------------------------------

    @app.get("/projets/{ident}/fournitures")
    def fournitures(ident: str, s: L) -> list[dict[str, Any]]:
        """Articles du projet sans appareil (« Projektartikel » d'EPLAN) : `id`, `article`, `fabricant`, `reference`,
        `designation`, `categorie`, `quantite`, `unite` (`m` pour un câble non confectionné, un rail, une goulotte, une
        barre), `structure` (rattachement, `+S01` ; vide : projet entier), `remarque`, `abandonne`, `remplacant`."""
        return dfo.lire_fournitures(s, objet(s, Projet, ident))

    @app.post("/projets/{ident}/fournitures")
    def ajouter_fournitures(ident: str, s: E, corps: B) -> list[dict[str, Any]]:
        """Ajoute des articles sans appareil au projet (« Projektartikel hinzufügen »). Corps : `article` (clé
        `fabricant:reference`), `quantite` (défaut 1), `structure` (rattachement facultatif à une structure du projet,
        `+S01` ; vide : projet entier) et `remarque` (texte libre) ; ou `articles` : liste de clés ou de
        `{article, quantite, structure, remarque}`, la `structure` et la `remarque` du corps valant pour ceux qui ne
        donnent pas les leurs (tout ou rien, une seule entrée d'annulation). Un article déjà fourniture de la même
        structure est refusé : on en change la quantité."""
        p = objet(s, Projet, ident)
        demandes = corps.get("articles")
        if demandes is None:
            demandes = [{"article": corps.get("article"), "quantite": corps.get("quantite")}]
        if not isinstance(demandes, list):
            raise refus_http(422, "refus.fournitures.article")
        return [dfo.decrire(f) for f in dfo.ajouter_fournitures(s, p, demandes, corps.get("structure"), corps.get("remarque"))]

    @app.patch("/fournitures/{ident}")
    def modifier_fourniture(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Corps : `quantite`, `article` (échange : la quantité reste), `structure` (vide : projet entier), `remarque`
        (vide : effacée)."""
        f = objet(s, Fourniture, ident)
        dfo.modifier_fourniture(s, f, *(corps[k] if k in corps else dfo.INCHANGE
                                        for k in ("article", "quantite", "structure", "remarque")))
        return dfo.decrire(f)

    @app.delete("/fournitures/{ident}")
    def supprimer_fourniture(ident: str, s: E) -> dict[str, Any]:
        f = objet(s, Fourniture, ident)
        dfo.supprimer_fourniture(s, f)
        return {"supprime": True}

    @app.get("/projets/{ident}/navigateur_nomenclature")
    def navigateur_nomenclature(ident: str, s: L) -> dict[str, Any]:
        """Navigateur de nomenclature (« Stückliste-Navigator » d'EPLAN) : `lignes` (vue liste, par appareil : une par
        emploi d'un article — `repere` vide, `fourniture` vrai, `structure` et `remarque` pour un article du projet sans
        appareil ; `genre` :
        `appareil` (article d'une fonction, `id` de l'article de fonction : quantité modifiable par
        `PATCH /articles_fonction/{id}`), `fourniture` (`id` de la fourniture) ou `calcule` (lecture seule) ; `appareil` :
        id de l'appareil), `articles` (vue arbre, par article : `quantites` par unité, `emplois` : `cle` de ses lignes),
        `sans_article` (appareils sans article), `constats`."""
        d = dfo.lire_navigateur(s, objet(s, Projet, ident))
        return {**d, "constats": [_constat(c) for c in d["constats"]]}

    @app.patch("/articles_fonction/{ident}")
    def modifier_article_fonction(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Quantité d'un article d'une fonction (« Artikel bearbeiten », champ « Stückzahl », du navigateur de
        nomenclature d'EPLAN). Corps : `quantite`."""
        af = objet(s, ArticleFonction, ident)
        dfo.regler_quantite_article(s, af, corps["quantite"])
        return {"id": str(af.id), "article": af.article.cle, "quantite": af.quantite, "repere": af.fonction.repere}

    @app.put("/pages/{ident}/routage/traces")
    def imposer_trace_routage(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Impose le tracé d'une connexion ou d'un câble. Corps : `cle`, `passages` (liste ou `G1;C2`), `fige` (vrai :
        garder le tracé routé actuel), ou `points` (tracé dessiné : points de passage `[x, y, z]` ou
        `{"point": [x, y, z], "porteur": "G1", "tension": 1, "angle": 15}`, mm, dans l'ordre ; `tension`
        et `angle` : la courbe au point, facultative ; `aligne` : `[dx, dy, dz]`, direction de l'arête d'un objet sur
        laquelle la courbe s'aligne tangentiellement au point) ; `aligne_depart`, `aligne_arrivee` (`[dx, dy, dz]`,
        tracé dessiné) : le bout raccordé aligné sur l'arête de cette direction, orientée dans le sens du tracé, au lieu
        de suivre la direction de son raccordement. Rien de tout cela : le tracé imposé est retiré.
        `router` (vrai) : le lieu est routé de nouveau aussitôt, avec les réglages de son dernier routage. Réponse : les
        tracés du lieu et l'état du routage (périmé : à relancer)."""
        from tableau.db.depot_routage import imposer_trace, lire, router_de_nouveau

        pg = objet(s, Page, ident)
        imposer_trace(s, pg, str(corps.get("cle") or ""), corps.get("passages"), bool(corps.get("fige", False)),
                      corps.get("points"), corps.get("aligne_depart"), corps.get("aligne_arrivee"))
        if corps.get("router"):
            router_de_nouveau(s, pg)
        return lire(s, pg)

    @app.delete("/pages/{ident}/routage/traces")
    def effacer_trace_routage(ident: str, s: E, cle: str, router: bool = False) -> dict[str, Any]:
        """Retire le tracé imposé de la connexion ou du câble `cle` ; `router` : le lieu est routé de nouveau aussitôt."""
        from tableau.db.depot_routage import effacer_trace, lire, router_de_nouveau

        pg = objet(s, Page, ident)
        if not effacer_trace(s, pg, cle):
            raise HTTPException(404, texte_erreur(ErreurDepot(msg("refus.routage.trace.absent", cle=cle))))
        if router:
            router_de_nouveau(s, pg)
        return lire(s, pg)

    # --- Pro Panel, étape 3 : usinages des pièces (plaque, porte, parois), plans de perçage, exports de fabrication ---

    def _usinages(s: Session, ident: str, machine: str | None = None):
        from tableau.db.depot_usinage import calculer, pour_machine

        return pour_machine(calculer(s, objet(s, Page, ident)), machine)

    def _fichier(contenu: bytes | str, media: str, nom: str) -> Response:

        return Response(contenu, media_type=media, headers={"Content-Disposition": piece_jointe(nom)})

    @app.get("/pages/{ident}/usinages")
    def usinages(ident: str, s: L, machine: str | None = None) -> dict[str, Any]:
        """Usinages du lieu de montage de la page d'implantation (Pro Panel, étape 3), calculés depuis les gabarits de
        perçage des articles posés et les découpes posées à la main : `pieces` (plaque de montage, porte, parois :
        `code`, `nom`, `largeur`, `hauteur`, `usinages` avec `numero`, `type`, `x`, `y` du centre depuis le coin bas
        gauche, `diametre`, `largeur`, `hauteur`, `rayon`, `filetage`, `profondeur`, `source`), `orphelins` (sur
        aucune pièce) et `constats` (hors pièce, chevauchement, trop près du bord). `machine` : les usinages tels que
        cette machine les fait (exceptions de perçage du standard, `usinage.machines`) ; `machines` : les machines
        connues."""
        from tableau.db.depot_usinage import lire, machines, pour_machine
        from tableau.exports.machines import exporter, resume

        pg = objet(s, Page, ident)
        if not machine:
            return lire(s, pg) | {"machines": sorted(machines(pg.projet)), "postprocesseurs": resume(pg.projet)}
        from tableau.db.depot_usinage import _piece, calculer

        u = calculer(s, pg)
        r = pour_machine(u, machine)
        d = lire(s, pg)
        sortie = exporter(u, machine) if u.pieces else None  # usinages sans outil, ou que le format n'écrit pas
        return d | {"machine": machine, "pieces": [_piece(pc) for pc in r.pieces], "machines": sorted(machines(pg.projet)),
                    "postprocesseurs": resume(pg.projet),
                    "constats": d["constats"] + ([c.en_donnees() for c in sortie.constats] if sortie else [])}

    @app.get("/pages/{ident}/usinages.nc")
    def usinages_nc(ident: str, machine: str, s: L, piece: str | None = None) -> Response:
        """Fichier(s) de la `machine` d'usinage (Pro Panel, suite : formats machine ; `usinage.machines` du standard) :
        un fichier par pièce, au format de la machine (G-code ISO 6983, gabarit de lignes, CSV, DXF), dans son repère
        (origine, rotation, miroir, unité), avec ses outils et ses exceptions de perçage ; plusieurs pièces : une
        archive zip. `piece` : une seule. En-tête `X-Tableau-Constats` : nombre d'usinages sans outil ou non écrits."""
        from tableau.db.depot_usinage import calculer
        from tableau.exports.machines import exporter

        x = exporter(calculer(s, objet(s, Page, ident)), machine, piece)
        r = _fichier(x.contenu, x.media, x.nom)
        r.headers["X-Tableau-Constats"] = str(len(x.constats))
        return r

    @app.get("/pages/{ident}/usinages.csv")
    def usinages_csv(ident: str, s: L, piece: str | None = None, machine: str | None = None) -> Response:
        """CSV générique des usinages du lieu (`;`, point décimal ; `piece` : une seule pièce ; `machine` : avec ses
        exceptions de perçage)."""
        from tableau.exports.usinage import exporter_csv, nom_fichier

        u = _usinages(s, ident, machine)
        pc = u.piece(piece) if piece else None
        return _fichier(exporter_csv(u, piece), "text/csv; charset=utf-8", nom_fichier(u, pc, "csv"))

    @app.get("/pages/{ident}/usinages.zip")
    def usinages_zip(ident: str, s: L, machine: str | None = None) -> Response:
        """Un DXF par pièce du lieu et le CSV de toutes, dans une archive zip (`machine` : avec ses exceptions)."""
        from tableau.exports.usinage import exporter_zip, nom_fichier

        u = _usinages(s, ident, machine)
        return _fichier(exporter_zip(u), "application/zip", nom_fichier(u, None, "zip"))

    @app.get("/pages/{ident}/usinages/{piece}.dxf")
    def usinages_dxf(ident: str, piece: str, s: L, machine: str | None = None) -> Response:
        """DXF d'une pièce (mm, origine au coin bas gauche) : calques CONTOUR, TROUS, TARAUDAGES, DECOUPES (et
        `PROGRAMME_…` pour une exception de perçage confiée à un sous-programme de la `machine`)."""
        from tableau.exports.usinage import exporter_dxf, nom_fichier

        u = _usinages(s, ident, machine)
        return _fichier(exporter_dxf(u, piece), "application/dxf", nom_fichier(u, u.piece(piece), "dxf"))

    @app.get("/pages/{ident}/usinages/{piece}.svg")
    def usinages_svg(ident: str, piece: str, s: L, machine: str | None = None) -> Response:
        """Plan de perçage d'une pièce (SVG, mm) : usinages numérotés, cotes ordonnées depuis l'origine."""
        from tableau.exports.usinage import plan_svg

        return Response(plan_svg(_usinages(s, ident, machine), piece), media_type="image/svg+xml")

    @app.get("/pages/{ident}/usinages.pdf")
    def usinages_pdf(ident: str, s: L, piece: str | None = None, machine: str | None = None) -> Response:
        """Gabarit de perçage en PDF à l'échelle 1:1 (« Bohrbild » d'EPLAN) : une page par pièce du lieu (`piece` : une
        seule), à imprimer en taille réelle. En-tête `X-Tableau-Pages` : nombre de pages."""
        from tableau.exports.usinage import gabarit_pdf, nom_fichier

        u = _usinages(s, ident, machine)
        contenu, n = gabarit_pdf(u, piece)
        r = _fichier(contenu, "application/pdf", nom_fichier(u, u.piece(piece) if piece else None, "pdf"))
        r.headers["X-Tableau-Pages"] = str(n)
        return r

    @app.get("/projets/{ident}/machines_fils")
    def machines_fils(ident: str, s: L) -> list[dict[str, Any]]:
        """Machines de confection des fils du standard (`routage.machines_fils`) : nom, libellé, extension, colonnes,
        limites."""
        from tableau.exports.confection import resume_fils

        return resume_fils(objet(s, Projet, ident))

    @app.get("/projets/{ident}/fils_machine")
    def fils_machine(ident: str, machine: str, s: L, structure: str | None = None) -> Response:
        """Fichier des fils routés pour la machine de fils `machine` du standard (« Drahtkonfektionierung » d'EPLAN) :
        une ligne par fil routé, colonnes, séparateur et encodage de la machine, textes de repérage ; `structure` :
        les fils dont un bout y est. En-têtes `X-Tableau-Fils` (fils écrits) et `X-Tableau-Constats` (fils raccourcis
        ou non écrits : hors limites de la machine, non routés)."""
        from tableau.exports.confection import exporter_fils

        x = exporter_fils(s, objet(s, Projet, ident), machine, structure or None)
        r = _fichier(x.contenu, "text/csv", x.nom)
        r.headers["X-Tableau-Fils"] = str(x.lignes)
        r.headers["X-Tableau-Constats"] = str(len(x.constats))
        return r

    @app.patch("/pages/{ident}/implantation")
    def regler_implantation(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Corps : `echelle` (`1:5`, 5 ; vide : 1:1), `cotes` (vrai ou faux), `vue` (face, porte, gauche, droite),
        présents seulement."""
        pg = objet(s, Page, ident)
        di.regler_page(s, pg, corps["echelle"] if "echelle" in corps else di.INCHANGE,
                       bool(corps["cotes"]) if "cotes" in corps else di.INCHANGE,
                       corps["vue"] if "vue" in corps else di.INCHANGE)
        return {"id": ident, "echelle": di.texte_echelle(pg), "cotes": bool(pg.cotes), "vue": di.vue(pg)}

    def accessoires_proposes(s: Session, cibles: list, corps: dict[str, Any]) -> dict[str, Any]:
        """`accessoires` vrai : pose les accessoires proposés ; sinon les renvoie (`propositions`, par cible)."""
        if corps.get("accessoires"):
            return {"accessoires": [str(a.id) for c in cibles for a in di.poser_propositions(s, c)], "propositions": []}
        return {"propositions": [p | {"cible": str(c.id)} for c in cibles for p in di.propositions(s, c)]}

    @app.post("/pages/{ident}/implantation")
    def placer_implantation(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Corps : `fonction` (id) ou `appareil` (id : sa fonction placable ; un bornier place ses bornes non placées
        à la suite, un appareil à plusieurs articles ses articles non placés) ; `article` (rang de l'article de la
        fonction : 0, le principal) ; `x`, `y` (coin haut gauche, mm réels) et/ou `rail` (id ou désignation :
        l'appareil s'y accroche) ; `accessoires` (vrai : poser les accessoires de rail proposés par la liste
        d'accessoires des articles) ; `largeur`, `hauteur` : dimensions saisies d'un article qui n'en a pas (avant
        rotation, comme le dialogue des dimensions d'EPLAN). Une zone verrouillée refuse la pose (422). Réponse : `ids`,
        `propositions` (accessoires proposés, non posés). `rail` peut être un jeu de barres ; `adaptateur` : article de
        l'adaptateur qui pose alors l'appareil sur les barres ; `poles` : pôles du jeu qu'il prend (`L1`, `L2-L3`,
        `L1+N` ; absent : le nombre de pôles de l'appareil depuis L1, sinon centré)."""
        pg = objet(s, Page, ident)
        if corps.get("fonction"):
            cible = objet(s, Fonction, str(corps["fonction"]))
        elif corps.get("appareil"):
            cible = objet(s, Appareil, str(corps["appareil"]))
        else:
            raise refus_http(422, "api.fonction_appareil")
        rang = corps.get("article")
        poses = di.placer_appareil(s, pg, cible, nombre_facultatif(corps, "x"), nombre_facultatif(corps, "y"),
                                   rail_du_corps(s, pg, corps), corps.get("rotation", 0) or 0,
                                   None if rang in (None, "") else int(rang), corps.get("largeur"), corps.get("hauteur"))
        if corps.get("adaptateur") or corps.get("poles"):  # adaptateur et pôles de chaque appareil posé sur des barres
            from tableau.db.depot_barres import regler_adaptateur, regler_poles

            for q in poses:
                if corps.get("adaptateur"):
                    regler_adaptateur(s, q, corps["adaptateur"])
                if corps.get("poles"):
                    regler_poles(s, q, corps["poles"])
        return {"ids": [str(q.id) for q in poses]} | accessoires_proposes(s, poses, corps)

    @app.post("/pages/{ident}/objets_implantation")
    def nouvel_objet_implantation(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Corps : `type` (armoire, plaque, rail, goulotte, porte, decoupe, chemin, zone_interdite, entree_cable, passage,
        plage), `x`, `y` (coin haut gauche, mm réels) ; passage de câblage : `largeur`, `hauteur`, `z`, `z2`, `capacite`,
        `longueur_supplementaire` ; plage de routage (Verlegebereich) : `largeur`, `hauteur`, `z`, `z2` ;
        armoire, plaque, porte, découpe : `largeur`, `hauteur` (sinon l'article, dans la vue de la page) ; rail,
        goulotte : `longueur`, `vertical`, `largeur` (profil) ; facultatifs : `article`, `designation` ; rail :
        `accessoires` (vrai : poser les accessoires proposés par la liste d'accessoires de son article) ; chemin de
        routage : `longueur`, `vertical`, `z`, `z2` (mm devant la surface de montage), `section_utile` ; découpe :
        `forme` (`rectangulaire`, `ronde` : diamètre `largeur`, `contour` : `points` `[[x, y], …]` ou `"x,y; x,y"`
        depuis `x`, `y`, y vers le bas) ; zone interdite : `largeur`, `hauteur`, `portee` (`percage`, défaut, `placement` :
        zone verrouillée, `tout`) ; plaque, porte : `legende` (`fenetre`, `page`), `legende_x`, `legende_y`. Pose assistée : `centrer`
        (vrai : plaque… centrée dans l'armoire cliquée en `x`, `y`), `longueur` `"auto"` (ou `longueur_auto`) : jusqu'au
        bord opposé de la surface de montage ou au premier profilé rencontré. Jeu de barres (`jeu_barres`, vue de face) :
        `longueur`, `vertical`, `article` (la barre), `poles` (1 à 5), `entraxe`, `barre_hauteur`, `barre_epaisseur`,
        `supports` (vide : automatique), `article_support`, `courant` (A, pour les pertes). Réponse :
        `id`, `designation`, `propositions` (rail : accessoires proposés, non posés)."""
        o = di.ajouter_objet(s, objet(s, Page, ident), str(corps.get("type") or ""), nombre(corps, "x"), nombre(corps, "y"),
                             None if corps.get("longueur") == "auto" else nombre_facultatif(corps, "longueur"), nombre_facultatif(corps, "largeur"), nombre_facultatif(corps, "hauteur"),
                             corps.get("article") or None, bool(corps.get("vertical", False)), corps.get("designation") or None,
                             corps.get("forme") or None, corps.get("points") or None, bool(corps.get("centrer", False)),
                             corps.get("longueur") == "auto" or bool(corps.get("longueur_auto")))
        if o.type == "chemin" and any(k in corps for k in ("z", "z2", "section_utile")):
            di.regler_chemin(s, o, *(corps[k] if k in corps else di.INCHANGE for k in ("z", "z2", "section_utile")))
        if o.type == "passage" and any(k in corps for k in di.REGLAGES_PASSAGE):
            di.regler_passage(s, o, **{k: corps[k] for k in di.REGLAGES_PASSAGE if k in corps})
        if o.type == "plage" and any(k in corps for k in di.REGLAGES_PLAGE):
            di.regler_plage(s, o, **{k: corps[k] for k in di.REGLAGES_PLAGE if k in corps})
        if o.type == "jeu_barres" and any(k in corps for k in dba.REGLAGES_JEU):
            dba.regler_jeu_barres(s, o, **{k: corps[k] for k in dba.REGLAGES_JEU if k in corps})
        if "portee" in corps:  # zone interdite : percage, placement (zone verrouillée), tout
            di.regler_zone(s, o, corps["portee"])
        if any(k in corps for k in ("legende", "legende_x", "legende_y")):
            di.regler_legende(s, o, *(corps[k] if k in corps else di.INCHANGE for k in ("legende", "legende_x", "legende_y")))
        return {"id": str(o.id), "designation": o.designation} | accessoires_proposes(s, [o] if o.type == "rail" else [], corps)

    @app.post("/objets_implantation/{ident}/centrer")
    def centrer_objet_implantation(ident: str, s: E) -> dict[str, Any]:
        """Centre l'objet (une plaque…) dans l'armoire qui l'entoure ; ce qui est dessus suit. Réponse : `id`, `x`, `y`,
        `armoire` (désignation)."""
        o = objet(s, ObjetImplantation, ident)
        a = di.centrer_dans_armoire(s, o)
        return {"id": str(o.id), "x": o.x, "y": o.y, "armoire": a.designation}

    @app.get("/pages/{ident}/implantation/longueur_libre")
    def longueur_libre_implantation(ident: str, s: L, x: float, y: float, vertical: bool = False,
                                    profil: float = 0) -> dict[str, Any]:
        """Longueur proposée d'un profilé posé depuis (`x`, `y`) : jusqu'au premier rail ou goulotte rencontré dans sa
        bande (`profil` : sa largeur), sinon au bord opposé de la surface de montage. Réponse : `longueur` (ou null),
        `butee` (désignation de ce qui l'arrête)."""
        pg = objet(s, Page, ident)
        di.verifier_implantation(pg)
        r = di.longueur_libre(pg, x, y, vertical, profil)
        return {"longueur": r[0] if r else None, "butee": r[1].designation if r else None}

    @app.post("/pages/{ident}/implantation/aligner")
    def aligner_implantation(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Aligne ou répartit une sélection, en une opération. Corps : `objets` (`[{type, id}]`, type
        `objet_implantation` ou `implantation`), `mode` : gauche, droite, haut, bas, centre (même verticale),
        milieu (même horizontale), ou `repartir` : horizontal, vertical."""
        pg = objet(s, Page, ident)
        genres = {"objet_implantation": ObjetImplantation, "objets_implantation": ObjetImplantation,
                  "implantation": PlacementImplantation, "placements_implantation": PlacementImplantation}
        objets = []
        for x in corps.get("objets") or []:
            if not isinstance(x, dict) or x.get("type") not in genres:
                raise ErreurDepot(msg("refus.implantation.aligner.type"))
            objets.append(objet(s, genres[x["type"]], str(x.get("id"))))
        if any(o.page is not pg for o in objets):
            raise ErreurDepot(msg("refus.implantation.aligner.page"))
        if corps.get("repartir"):
            di.repartir(s, objets, str(corps["repartir"]))
        else:
            di.aligner(s, objets, str(corps.get("mode") or ""))
        return {"ids": [str(o.id) for o in objets]}

    @app.post("/objets_implantation/{ident}/serrer")
    def serrer_rail(ident: str, s: E, corps: B) -> dict[str, Any]:
        """« Aligner sans écart » : appareils et accessoires du rail serrés vers son début ou sa fin, dégagements de
        montage gardés. Corps : `vers` (`debut`, défaut, ou `fin`). Réponse : `ids` de ce qui a bougé."""
        rail = objet(s, ObjetImplantation, ident)
        bouges = di.serrer(s, rail, str(corps.get("vers") or "debut"))
        return {"rail": rail.designation, "ids": [str(q.id) for q in bouges]}

    @app.post("/pages/{ident}/implantation/dimensions")
    def dimensions_implantation(ident: str, s: E, corps: B) -> dict[str, Any]:
        """« Mettre à jour les dimensions » : les appareils placés de la page reprennent les dimensions actuelles de leur
        article. Corps : `objets` (ids de placements de la page ; absent : toute la page). Réponse : `ids` changés."""
        pg = objet(s, Page, ident)
        di.verifier_implantation(pg)
        poses = sorted(pg.placements_implantation, key=lambda q: (q.y, q.x))
        if corps.get("objets") is not None:
            par_id = {str(q.id): q for q in poses}
            choisis = []
            for x in corps["objets"]:
                i = str(x.get("id") if isinstance(x, dict) else x)
                if i not in par_id:
                    raise ErreurDepot(msg("refus.implantation.aligner.page"))
                choisis.append(par_id[i])
            poses = choisis
        return {"ids": [str(q.id) for q in di.adopter_dimensions(s, poses)]}

    @app.post("/pages/{ident}/decaler_textes")
    def decaler_textes_page(ident: str, s: E, corps: B) -> dict[str, Any]:
        """« Décaler les textes » : replace les textes de fonction en conflit (chevauchement, trait traversé) des
        symboles placés de la page, en une opération. Corps : `objets` (ids de symboles placés de la page ; absent :
        toute la page). Rend les symboles déplacés et les conflits qui restent."""
        from tableau.schemas.textes import constats_textes, decaler_textes

        pg = objet(s, Page, ident)
        ids = None
        if corps.get("objets") is not None:
            par_id = {str(p.id): p for p in pg.placements}
            ids = set()
            for x in corps["objets"]:
                i = str(x.get("id") if isinstance(x, dict) else x)
                if i not in par_id:
                    raise ErreurDepot(msg("refus.textes.symbole"))
                ids.add(i)
        sc = ds.calculer_schema(s, pg.projet)
        bouges = decaler_textes(s, pg, sc, ids)
        return {"ids": [str(p.id) for p in bouges], "restants": len(constats_textes(pg, sc))}

    @app.get("/{type_}/{ident}/propositions")
    def propositions_accessoires(type_: str, ident: str, s: L) -> list[dict[str, Any]]:
        """Accessoires de rail proposés par la liste d'accessoires de l'article d'un rail (`objets_implantation`) ou
        d'un appareil placé (`placements_implantation`), moins ceux déjà posés."""
        if type_ not in ("objets_implantation", "placements_implantation"):
            raise refus_http(404, "api.propositions")
        return di.propositions(s, objet(s, TYPES[type_], ident))

    @app.post("/{type_}/{ident}/propositions")
    def poser_propositions(type_: str, ident: str, s: E, corps: B) -> dict[str, Any]:
        """Pose les accessoires proposés (acceptés). Corps : `articles` (clés d'article retenues ; absent : tous)."""
        if type_ not in ("objets_implantation", "placements_implantation"):
            raise refus_http(404, "api.propositions")
        articles = corps.get("articles")
        poses = di.poser_propositions(s, objet(s, TYPES[type_], ident), None if articles is None else [str(a) for a in articles])
        return {"ids": [str(a.id) for a in poses], "designations": [a.designation for a in poses]}

    @app.post("/objets_implantation/{ident}/accessoires")
    def nouvel_accessoire(ident: str, s: E, corps: B) -> dict[str, str]:
        """Accessoire posé sur un rail. Corps : `type` (butee, plaque_extremite, separateur) ; facultatifs :
        `position` (le long du rail, mm réels ; sinon après le dernier), `article`, `largeur` (épaisseur le long
        du rail), `designation`."""
        a = di.ajouter_accessoire(s, objet(s, ObjetImplantation, ident), str(corps.get("type") or ""),
                                  nombre_facultatif(corps, "position"), corps.get("article") or None,
                                  nombre_facultatif(corps, "largeur"), corps.get("designation") or None)
        return {"id": str(a.id), "designation": a.designation}

    # --- bornier (éditeur de bornier) ---------------------------------------------------------

    @app.get("/appareils/{ident}/bornier")
    def bornier(ident: str, s: L) -> dict[str, Any]:
        from tableau.db.depot_borniers import lire_bornier

        return lire_bornier(s, objet(s, Appareil, ident))

    @app.post("/appareils/{ident}/ponts")
    def nouveau_pont(ident: str, s: E, corps: B) -> dict[str, str]:
        from tableau.db.depot_borniers import ajouter_pont

        ap = objet(s, Appareil, ident)
        a, b = (objet(s, Fonction, str(corps.get(k, ""))) for k in ("a", "b"))
        if a.appareil is not ap:
            raise ErreurDepot(msg("refus.api_schemas.nouveau_pont", repere=a.repere, repere2=ap.repere))
        return ok(ajouter_pont(s, a, b, str(corps.get("type") or "enfichable"), corps.get("article") or None,
                               nombre_facultatif(corps, "quantite") or 1))

    @app.delete("/ponts/{ident}")
    def effacer_pont(ident: str, s: E) -> dict[str, str]:
        from tableau.db.depot_borniers import supprimer_pont

        supprimer_pont(s, objet(s, Pont, ident))
        return {"id": ident}

    @app.post("/bornes/{ident}/reserve")
    def reserve(ident: str, s: E, corps: B) -> dict[str, Any]:
        from tableau.db.depot_borniers import marquer_reserve

        return {"ids": [str(f.id) for f in marquer_reserve(s, objet(s, Fonction, ident), bool(corps.get("reserve", True)))]}

    @app.post("/bornes/{ident}/deplacer")
    def deplacer_une_borne(ident: str, s: E, corps: B) -> dict[str, str]:
        from tableau.db.depot_borniers import deplacer_borne

        f = objet(s, Fonction, ident)
        deplacer_borne(s, f, int(nombre(corps, "position")))
        return ok(f)

    @app.post("/bornes/{ident}/principale")
    def borne_principale(ident: str, s: E) -> dict[str, Any]:
        """La fonction devient la borne principale de sa borne ; les autres fonctions, auxiliaires."""
        from tableau.db.depot_borniers import definir_borne_principale

        return {"ids": [str(f.id) for f in definir_borne_principale(s, objet(s, Fonction, ident))]}

    @app.post("/appareils/{ident}/bornes/article")
    def article_des_bornes(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Édition en masse : corps `article`, et `bornes` (ids de fonctions de borne) ou `selection`
        (`1-4,7` ; vide : toutes les bornes du bornier)."""
        from tableau.db.depot_borniers import changer_article_bornes

        choix = _bornes_choisies(s, ident, corps)
        if not corps.get("article"):
            raise ErreurDepot(msg("refus.api_schemas.article_des_bornes"))
        bornes = changer_article_bornes(s, choix, str(corps["article"]))
        return {"ids": [str(g[0].id) for g in bornes]}

    def _bornes_choisies(s, ident: str, corps) -> list:
        from tableau.db.depot_borniers import selection_de_bornes

        ap = objet(s, Appareil, ident)
        if corps.get("bornes"):
            choix = [objet(s, Fonction, str(i)) for i in corps["bornes"]]
            for f in choix:
                if f.appareil is not ap:
                    raise ErreurDepot(msg("refus.api_schemas.bornes_choisies", repere=f.repere, repere2=ap.repere))
            return choix
        return selection_de_bornes(ap, corps.get("selection") or None)

    @app.patch("/appareils/{ident}/bornes")
    def modifier_des_bornes(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Édition en masse des propriétés de bornes (« Klemmleiste bearbeiten » d'EPLAN), tout ou rien : `bornes` (ids de
        fonctions de borne) ou `selection` (`1-4,7` ; vide : toutes), et `valeurs` : `texte` (texte de fonction ; vide :
        effacé), `reserve` (booléen), `proprietes` (`{nom: valeur}`, vide : retirée), `article` (les étages suivent
        l'article), `points` (désignations de tous les points de chaque borne, `["1", "2"]` ou `"1¶2"`, comme
        « Anschlussbezeichnungen (alle) »), `categorie` (passage, sectionnable…), `ouverte` et `verrou` (borne
        sectionnable ouverte, verrou de commutation), `adresse_automate` (saisie ; vide : recherchée), `type_potentiel`
        (L, N, PE, PEN, M, plus, moins, SH ; vide : celui de la catégorie), écrit sur tous les étages."""
        from tableau.db.depot_borniers import modifier_bornes

        valeurs = corps.get("valeurs")
        if not isinstance(valeurs, dict):
            raise ErreurDepot(msg("refus.api_schemas.modifier_des_bornes"))
        bornes = modifier_bornes(s, _bornes_choisies(s, ident, corps), valeurs)
        return {"ids": [str(g[0].id) for g in bornes], "etages": [len(g) for g in bornes]}

    @app.post("/appareils/{ident}/bornes/type-potentiel")
    def type_potentiel_des_etages(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Type de potentiel d'étages de borne (« Potenzialtyp » d'EPLAN, un par étage) : `etages` (ids des fonctions
        de borne, chacune un étage) et `type_potentiel` (L, N, PE, PEN, M, plus, moins, SH ; vide : celui de la
        catégorie)."""
        from tableau.db.depot_borniers import regler_type_potentiel

        ap = objet(s, Appareil, ident)
        ids = corps.get("etages")
        if not isinstance(ids, list) or not ids:
            raise refus_http(422, "api.liste", cle="etages")
        etages = [objet(s, Fonction, str(i)) for i in ids]
        for f in etages:
            if f.appareil is not ap:
                raise ErreurDepot(msg("refus.api_schemas.bornes_choisies", repere=f.repere, repere2=ap.repere))
        return {"ids": [str(f.id) for f in regler_type_potentiel(s, etages, corps.get("type_potentiel"))]}

    @app.post("/appareils/{ident}/numeroter")
    def numeroter(ident: str, s: E, corps: B) -> dict[str, Any]:
        from tableau.db.depot_borniers import numeroter_bornes

        ap = objet(s, Appareil, ident)
        choix = _bornes_choisies(s, ident, corps) if (corps.get("bornes") or corps.get("selection")) else None
        changements = numeroter_bornes(s, ap, int(nombre_facultatif(corps, "debut") or 1),
                                       bool(corps.get("garder_reserves", False)), str(corps.get("prefixe") or ""),
                                       int(nombre_facultatif(corps, "pas") or 1), bool(corps.get("garder_terre", False)),
                                       corps.get("schema") or None, choix)
        return {"changements": [{"avant": a, "apres": n} for a, n in changements]}

    @app.post("/appareils/{ident}/bornes/trier")
    def trier_des_bornes(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Bouton « Sortieren » de l'éditeur de bornier d'EPLAN : `critere` (`numerique`, `alphanumerique`, `page`), et
        facultatifs `bornes` (ids) ou `selection` (`1-4,7`) : seules ces bornes, entre leurs places. Rend l'ordre."""
        from tableau.db.depot_borniers import trier_bornes

        choix = _bornes_choisies(s, ident, corps) if (corps.get("bornes") or corps.get("selection")) else None
        _verbe(s, "deplacer")
        groupes = trier_bornes(s, objet(s, Appareil, ident), str(corps.get("critere") or ""), choix)
        return {"ids": [str(g[0].id) for g in groupes], "designations": [g[0].designation for g in groupes]}

    @app.post("/appareils/{ident}/bornes/decaler")
    def decaler_des_bornes(ident: str, s: E, corps: B) -> dict[str, Any]:
        """« Verschieben » d'EPLAN : `ecart` (entier non nul, négatif : vers le bas) ; les désignations de la première
        borne choisie (`bornes` ou `selection` ; défaut : la première du bornier) et de toutes les suivantes changent."""
        from tableau.db.depot_borniers import decaler_bornes

        choix = _bornes_choisies(s, ident, corps) if (corps.get("bornes") or corps.get("selection")) else None
        _verbe(s, "numeroter")
        changements = decaler_bornes(s, objet(s, Appareil, ident), int(nombre(corps, "ecart")), choix)
        return {"changements": [{"avant": a, "apres": n} for a, n in changements]}

    @app.post("/appareils/{ident}/bornes/permuter")
    def permuter_des_bornes(ident: str, s: E, corps: B) -> dict[str, Any]:
        """« Intérieur / extérieur permuter » d'EPLAN : `bornes` (ids) ou `selection` (`1-4,7` ; vide : toutes)."""
        from tableau.db.depot_borniers import permuter_cotes

        return {"ids": [str(g[0].id) for g in permuter_cotes(s, _bornes_choisies(s, ident, corps))]}

    @app.post("/appareils/{ident}/bornes/accessoires")
    def accessoires_des_bornes(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Accessoire alignable (plaque d'extrémité, butée, cloison) avant ou après chaque borne choisie : `bornes` (ids)
        ou `selection`, `article`, facultatifs `position` (`avant`, `apres` : défaut) et `nombre` (1)."""
        from tableau.db.depot_borniers import ajouter_accessoire

        if not corps.get("article"):
            raise ErreurDepot(msg("refus.api_schemas.article_des_bornes"))
        bornes = ajouter_accessoire(s, _bornes_choisies(s, ident, corps), str(corps["article"]), str(corps.get("position") or "apres"),
                                    int(nombre_facultatif(corps, "nombre") or 1))
        return {"ids": [str(g[0].id) for g in bornes]}

    @app.delete("/bornes/{ident}/accessoires/{index}")
    def retirer_un_accessoire(ident: str, index: int, s: E) -> dict[str, Any]:
        """Retire l'accessoire alignable de rang `index` (0 = premier) de la borne."""
        from tableau.db.depot_borniers import retirer_accessoire

        return {"id": ident, "retire": retirer_accessoire(s, objet(s, Fonction, ident), index)}

    @app.post("/bornes/{ident}/accessoires/{index}/deplacer")
    def deplacer_un_accessoire(ident: str, index: int, s: E, corps: B) -> dict[str, Any]:
        """Détache l'accessoire de sa borne et l'attache à la borne `cible` (id), `position` facultative (`avant`, `apres`)."""
        from tableau.db.depot_borniers import deplacer_accessoire

        cible = objet(s, Fonction, str(corps.get("cible") or ""))
        return {"id": str(cible.id), "deplace": deplacer_accessoire(s, objet(s, Fonction, ident), index, cible,
                                                                     corps.get("position") or None)}

    @app.patch("/ponts/{ident}")
    def commuter_un_pont(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Pont commutable : `ouvert` (vrai : ouvert, ne relie plus les bornes ; faux : fermé)."""
        from tableau.db.depot_borniers import commuter_pont

        p = commuter_pont(s, objet(s, Pont, ident), bool(corps.get("ouvert")))
        return {"id": str(p.id), "ouvert": bool((p.proprietes or {}).get("ouvert"))}

    # --- écriture : page ---------------------------------------------------------------

    def placer_fonction(s: Session, page: Page, corps: dict[str, Any]):
        if corps.get("macro"):
            from tableau.db.depot_macros import poser_macro_symbole

            return poser_macro_symbole(s, page, objet(s, Fonction, str(corps["fonction"])), str(corps["macro"]),
                                       nombre(corps, "x"), nombre(corps, "y"), int(corps.get("rotation") or 0),
                                       corps.get("variante") or None, miroir=bool(corps.get("miroir", False)))
        conducteurs = corps.get("conducteurs")
        if not corps.get("fonction"):  # pose « symbole d'abord » : fonction et appareil créés à la pose, comme EPLAN
            from tableau.db.depot_pose import poser_symbole

            return poser_symbole(s, page, nombre(corps, "x"), nombre(corps, "y"), corps.get("symbole") or None,
                                 corps.get("repere") or None, corps.get("article") or None, corps.get("lettre") or None,
                                 corps.get("texte"), corps.get("variante") or None, int(corps.get("rotation") or 0),
                                 bool(corps.get("miroir", False)), int(conducteurs) if conducteurs not in (None, "") else None,
                                 corps.get("type_representation") or None)
        return ds.placer(s, page, objet(s, Fonction, str(corps["fonction"])), nombre(corps, "x"), nombre(corps, "y"),
                         corps.get("symbole"), int(corps.get("rotation", 0)), bool(corps.get("miroir", False)),
                         int(conducteurs) if conducteurs not in (None, "") else None, corps.get("variante"),
                         corps.get("type_representation") or None)

    @app.post("/pages/{ident}/placements")
    def nouveau_placement(ident: str, s: E, corps: B) -> dict[str, str]:
        """Corps : `fonction` (id), `x`, `y` ; facultatifs : `symbole`, `variante` (A à H, comme EPLAN) ou
        `rotation` et `miroir`, `conducteurs` (représentation unifilaire : nombre de conducteurs de la barre oblique),
        `type_representation` (`principale` ou `paire` : renvoi de paire ; vue d'ensemble sur une page `vue_ensemble`) ;
        `macro` : code d'une macro de symbole choisie dans la sélection de symboles (sa représentation est posée pour la
        fonction, `rotation` la tourne entière, `miroir` la retourne).

        **Pose « symbole d'abord »** (sans `fonction`, comme EPLAN) : `symbole` (code) et/ou `article` ; facultatifs :
        `repere` (défaut : proposé par la numérotation en ligne, `GET /pages/{id}/repere_propose` ; repère existant :
        le symbole devient une fonction de cet appareil), `lettre` (si la définition n'en donne pas), `texte` (texte de
        fonction). Appareil, fonction et symbole sont une seule écriture, annulée d'un coup (`tableau.db.depot_pose`)."""
        return ok(placer_fonction(s, objet(s, Page, ident), corps))

    @app.get("/pages/{ident}/repere_propose")
    def repere_propose(ident: str, s: L, symbole: str | None = None, article: str | None = None, x: float = 0.0,
                       y: float = 0.0, lettre: str | None = None) -> dict[str, Any]:
        """Repère proposé par la numérotation en ligne pour un symbole (ou un article) posé en (`x`, `y`) : `repere`,
        `identifiant`, `structure`, `lettre`. Sans lettre de classe connue : `repere` vide et `raison` (le repère est à
        saisir). Comme la boîte « Propriétés (éléments) » d'EPLAN à la pose."""
        from tableau.db.depot_pose import proposer_repere

        page = objet(s, Page, ident)
        try:
            return proposer_repere(s, page, symbole or None, article or None, x, y, lettre or None).en_dict()
        except ErreurDepot as exc:
            return {"repere": None, "identifiant": None, "structure": None, "lettre": None, "existe": False,
                    "raison": texte_erreur(exc)}

    @app.post("/pages/{ident}/points_pose")
    def points_pose(ident: str, request: Request, corps: B) -> dict[str, Any]:
        """Points de connexion de ce qu'on s'apprête à poser (repères d'alignement de l'éditeur pendant la pose), relatifs
        au point d'insertion : `{points: [{x, y, direction}]}`. Corps : celui de `POST /pages/{id}/placements` (`fonction`,
        `symbole`, `variante`, ou `macro`, `rotation`, `miroir`) ou, avec `code`, celui de `POST /pages/{id}/macros`.
        Rien n'est écrit : la pose est essayée dans une session jamais validée ; une pose refusée rend une liste vide."""
        acteur = request.state.acteur
        if not ecriture or not acteur:
            raise refus_http(403, "api.lecture_seule")
        s = ouvrir_session(fabrique, acteur)
        x0, y0 = 100.0, 100.0
        try:
            page = objet(s, Page, ident)
            avant = {p.id for p in ds.points_graphiques(page)}
            try:
                if corps.get("code"):
                    macro(s, page, corps, x0, y0)
                elif not corps.get("fonction"):  # symbole d'abord : pose d'essai sur un appareil provisoire
                    from tableau.db.depot_pose import apercu_symbole

                    apercu_symbole(s, page, x0, y0, corps.get("symbole") or None, corps.get("article") or None,
                                   corps.get("variante") or None, int(corps.get("rotation") or 0),
                                   bool(corps.get("miroir", False)))
                else:
                    placer_fonction(s, page, {**corps, "x": x0, "y": y0})
                s.flush()
                s.expire(page)
                points = [{"x": round(p.x - x0, 4), "y": round(p.y - y0, 4), "direction": p.direction}
                          for p in ds.points_graphiques(page) if p.id not in avant]
            except Exception:  # pose refusée (fonction, symbole, variante, macro) : pas de repères
                points = []
        finally:
            s.rollback()
            s.close()
        return {"points": points}

    def macro(s: Session, cible, corps: dict[str, Any], x: float = 0, y: float = 0) -> dict[str, Any]:
        from tableau.db.depot_macros import inserer_macro

        valeurs = corps.get("valeurs") or {}
        if not isinstance(valeurs, dict):
            raise refus_http(422, "api.valeurs")
        try:
            rotation = int(corps.get("rotation") or 0)
        except (TypeError, ValueError):
            raise refus_http(422, "api.rotation") from None
        liee = objet(s, InsertionMacro, str(corps["liee"])) if corps.get("liee") else None
        r = inserer_macro(s, cible, str(corps.get("code") or ""), x, y, corps.get("variante") or None, corps.get("jeu") or None,
                          {str(k): str(v) for k, v in valeurs.items()}, corps.get("structure") or None, corps.get("numero") or None,
                          str(corps.get("adresses") or "reprendre"), rotation, liee, miroir=bool(corps.get("miroir", False)),
                          bord=bool(corps.get("bord", False)))
        return r.en_dict()

    @app.post("/pages/{ident}/macros")
    def nouvelle_macro(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Corps : `code`, `x`, `y` (point d'insertion d'une macro de fenêtre) ; facultatifs : `variante`, `jeu`,
        `valeurs` ({variable: valeur}), `structure`, `numero` (première page d'une macro de page), `adresses`
        (`reprendre` ou `vider` : adresses automate de la macro), `rotation` (0, 90, 180, 270 : macro tournée entière),
        `miroir` (vrai : macro retournée entière, avant la rotation), `bord` (vrai : le bord de macro est posé aussi, en
        usage référençant, comme « insérer aussi le bord de macro » d'EPLAN), `liee` (id d'une insertion de la même macro : poser une autre représentation sur ses appareils). La réponse dit
        les `autres_representations` de la macro (variante et type de page) à proposer ensuite."""
        return macro(s, objet(s, Page, ident), corps, nombre_facultatif(corps, "x") or 0, nombre_facultatif(corps, "y") or 0)

    @app.post("/projets/{ident}/macros")
    def nouvelle_macro_projet(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Macro de page insérée dans le projet : `code`, `variante`, `jeu`, `valeurs`, `structure`, `numero`."""
        return macro(s, objet(s, Projet, ident), corps)

    # --- bords de macro (Makrokasten) et création de macros ------------------------------

    def _bord(b: BordMacro) -> dict[str, Any]:
        return {"id": str(b.id), "page": str(b.page_id), "nom_page": ds.nom_page(b.page), "nom": b.nom, "variante": b.variante,
                "type": b.type, "description": dict(b.description), "x": b.x, "y": b.y, "largeur": b.largeur,
                "hauteur": b.hauteur, "insertion": {"x": b.insertion_x, "y": b.insertion_y}, "usage": b.usage,
                "attribution_manuelle": bool(b.attribution_manuelle), "objets": len(b.objets or [])}

    def _point(corps: dict[str, Any], cle: str) -> tuple[float, float] | None:
        v = corps.get(cle)
        if v in (None, ""):
            return None
        try:
            return float(v["x"]), float(v["y"])
        except (KeyError, TypeError, ValueError):
            raise refus_http(422, "api.point", cle=cle) from None

    @app.post("/pages/{ident}/bords_macro")
    def nouveau_bord_macro(ident: str, s: E, corps: B) -> dict[str, str]:
        """Bord de macro (Makrokasten d'EPLAN). Corps : `x`, `y` (coin haut gauche), `largeur`, `hauteur`, `nom` (code
        de la macro) ; facultatifs : `variante` (A à P, défaut A), `type` (`fenetre` ou `symbole`), `description`
        (texte ou {langue: texte}), `insertion` ({x, y} : point d'insertion, défaut le coin haut gauche), `usage`
        (`definissant`, défaut, ou `referencant`)."""
        from tableau.db.depot_macros import poser_bord_macro

        return ok(poser_bord_macro(s, objet(s, Page, ident), nombre(corps, "x"), nombre(corps, "y"), nombre(corps, "largeur"),
                                   nombre(corps, "hauteur"), str(corps.get("nom") or ""), str(corps.get("variante") or "A"),
                                   str(corps.get("type") or "fenetre"), corps.get("description") or None, _point(corps, "insertion"),
                                   str(corps.get("usage") or "definissant")))

    @app.get("/projets/{ident}/bords_macro")
    def liste_bords_macro(ident: str, s: L) -> list[dict[str, Any]]:
        """Bords de macro du projet, par nom puis variante."""
        from tableau.db.depot_macros import bords_macro

        return [_bord(b) for b in bords_macro(s, objet(s, Projet, ident))]

    NOMS_TYPES = {c.__tablename__: k for k, c in TYPES.items()}

    def _objets_du_bord(s: Session, b: BordMacro) -> dict[str, Any]:
        from tableau.db.depot_macros import contenu_bord

        return {"attribution_manuelle": bool(b.attribution_manuelle),
                "objets": [{"type": NOMS_TYPES[type(o).__tablename__], "id": str(o.id)} for o in contenu_bord(s, b)]}

    @app.get("/bords_macro/{ident}/objets")
    def objets_du_bord(ident: str, s: L) -> dict[str, Any]:
        """Objets que le bord met dans sa macro (« Sélectionner les objets associés » d'EPLAN) : ceux qui lui sont
        affectés à la main (`attribution_manuelle`), sinon ceux qu'il contient. Chaque objet : `type` (chemin de l'API,
        `placements`, `liaisons`…) et `id`."""
        return _objets_du_bord(s, objet(s, BordMacro, ident))

    @app.put("/bords_macro/{ident}/objets")
    def affecter_au_bord(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Affecte des objets de la page au bord (« Objekte dem Makrokasten zuordnen » d'EPLAN) : l'affectation manuelle
        s'active, le bord ne met plus dans sa macro que les objets affectés, dedans ou dehors. Corps : `objets`
        ([{type, id}]) ; `mode` : `ajouter` (défaut), `retirer` ou `remplacer`."""
        from tableau.db.depot_macros import affecter_objets_bord

        b = objet(s, BordMacro, ident)
        liste = corps.get("objets") or []
        if not isinstance(liste, list):
            raise refus_http(422, "api.objets_liste")
        objets = []
        for x in liste:
            if not isinstance(x, dict) or x.get("type") not in TYPES:
                raise refus_http(422, "api.objet_type_id", x=x)
            objets.append(objet(s, TYPES[x["type"]], str(x.get("id"))))
        affecter_objets_bord(s, b, objets, str(corps.get("mode") or "ajouter"))
        return _objets_du_bord(s, b)

    @app.delete("/bords_macro/{ident}/objets")
    def abandonner_affectation(ident: str, s: E) -> dict[str, Any]:
        """Abandonne l'affectation manuelle : le bord contient de nouveau ce qui est dedans."""
        from tableau.db.depot_macros import abandonner_affectation_bord

        b = objet(s, BordMacro, ident)
        abandonner_affectation_bord(s, b)
        return _objets_du_bord(s, b)

    def _macro_creee(m: dict[str, Any]) -> dict[str, Any]:
        from tableau.ecriture_yaml import texte_yaml

        return {"macro": m, "yaml": texte_yaml({"macros": [m]})}

    @app.get("/bords_macro/{ident}/macro")
    def macro_du_bord(ident: str, s: L) -> dict[str, Any]:
        """Macro créée depuis les bords de même nom que celui-ci (une variante par bord), coordonnées relatives au
        point d'insertion : `macro` (dictionnaire) et `yaml` (à écrire dans un fichier de la bibliothèque du profil)."""
        from tableau.db.depot_macros import creer_macro_depuis_bords

        b = objet(s, BordMacro, ident)
        return _macro_creee(creer_macro_depuis_bords(s, b.page.projet, b.nom))

    @app.get("/boites_noires/{ident}/macro")
    def macro_de_boite(ident: str, s: L, code: str | None = None) -> dict[str, Any]:
        """Macro de boîte noire (macro de symbole) : la boîte avec ses points, ses textes et ses graphiques."""
        from tableau.db.depot_macros import creer_macro

        b = objet(s, BoiteNoire, ident)
        return _macro_creee(creer_macro(s, b.page, code or f"boite-{b.fonction.appareil.identifiant.lstrip('-').lower()}", boite=b))

    def _macro_dans_profil(s: Session, projet, m: dict[str, Any], corps: dict[str, Any]) -> dict[str, Any]:
        from tableau.db.depot_ecriture_profil import ecrire_macro_dans_profil

        r = ecrire_macro_dans_profil(s, projet.profil, m, bool(corps.get("remplacer")), projet.code)
        return {**_macro_creee(m), **_ecrit_profil(r)}

    @app.post("/bords_macro/{ident}/macro")
    def macro_du_bord_dans_profil(ident: str, s: E, corps: B) -> dict[str, Any]:
        """« Makro erstellen » d'EPLAN écrit dans la bibliothèque de macros : la macro des bords de ce nom est écrite dans
        `bibliotheque/macros/<code>.yaml` du dossier du profil, puis la bibliothèque est rechargée. Droit
        `bibliotheque.ecrire` ; profil en lecture seule (aucun dossier connu, dossier protégé) : 422 ; macro déjà dans
        ce fichier : 409 (`existe`), à confirmer par `remplacer: true` ; macro d'un autre fichier du profil : refusée.
        Réponse : `macro`, `yaml`, `fichier` (relatif au profil), `remplace`, `chargement`, `constats`."""
        from tableau.db.depot_macros import creer_macro_depuis_bords

        b = objet(s, BordMacro, ident)
        projet_entier(s, str(b.page.projet_id))  # les bords de ce nom de tout le projet
        return _macro_dans_profil(s, b.page.projet, creer_macro_depuis_bords(s, b.page.projet, b.nom), corps)

    @app.post("/boites_noires/{ident}/macro")
    def macro_de_boite_dans_profil(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Macro de boîte noire écrite dans le profil, comme `POST /bords_macro/{id}/macro`. Corps : `code`, `remplacer`."""
        from tableau.db.depot_macros import creer_macro

        b = objet(s, BoiteNoire, ident)
        code = corps.get("code") or f"boite-{b.fonction.appareil.identifiant.lstrip('-').lower()}"
        return _macro_dans_profil(s, b.page.projet, creer_macro(s, b.page, code, boite=b), corps)

    # --- mise à jour des macros insérées -------------------------------------------------

    def _insertion(s: Session, ins: InsertionMacro, cache: dict[str, bool] | None = None) -> dict[str, Any]:
        from tableau.db.depot_macros import etat_insertion, remplacement

        return {"id": str(ins.id), "macro": ins.code, "type": ins.type, "variante": ins.variante, "jeu": ins.jeu,
                "valeurs": dict(ins.valeurs), "structure": ins.structure, "version": ins.version,
                "etat": etat_insertion(s, ins), "inseree_le": horodatage(ins.inseree_le),
                "page": ds.nom_page(ins.page) if ins.page is not None else None,
                "page_id": str(ins.page_id) if ins.page_id else None,
                "appareils": [e.get("repere") for e in ins.appareils],
                "pages": [e.get("numero") for e in ins.pages], "rotation": ins.rotation or 0, "miroir": bool(ins.miroir),
                "liee": str(ins.liee_a_id) if ins.liee_a_id else None,
                # objet de remplacement posé (ancre sur la page d'insertion, au point d'insertion) et ses objets
                "x": ins.x, "y": ins.y, "remplacement": remplacement(s, ins, cache),
                "objets": [ident for _, ident in ins.objets]}

    @app.get("/projets/{ident}/insertions")
    def liste_insertions(ident: str, s: L) -> list[dict[str, Any]]:
        """Macros insérées du projet et leur état (`a_jour`, `perimee`, `introuvable`). Les insertions
        faites avant le lien vers la macro n'y figurent pas."""
        from tableau.db.depot_macros import insertions

        cache: dict[str, bool] = {}
        return [_insertion(s, i, cache) for i in insertions(s, objet(s, Projet, ident))]

    @app.get("/pages/{ident}/remplacements")
    def remplacements_page(ident: str, s: L) -> list[dict[str, Any]]:
        """Objets de remplacement posés sur la page (Platzhalterobjekte d'EPLAN) : les macros de fenêtre ou de symbole
        insérées là dont la macro a des jeux de valeurs ou des variables, avec leur ancre (`x`, `y` : point d'insertion),
        leur jeu et leurs valeurs ; `POST /insertions/{id}/actualiser` (`jeu`, `valeurs`) leur affecte un autre jeu."""
        from tableau.db.depot_macros import remplacements_page as remplacements

        cache: dict[str, bool] = {}
        return [_insertion(s, i, cache) for i in remplacements(s, objet(s, Page, ident))]

    @app.get("/insertions/{ident}/objets")
    def objets_insertion(ident: str, s: L) -> list[dict[str, str]]:
        """Objets posés par la macro insérée encore présents (« Zugehörige Objekte auswählen » d'EPLAN) : `table`, `id`."""
        from tableau.db.depot_macros import objets_associes

        return [{"table": t, "id": i} for t, i in objets_associes(s, objet(s, InsertionMacro, ident))]

    @app.post("/insertions/{ident}/actualiser")
    def actualiser_insertion(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Met l'insertion à jour sur la macro du profil. Corps facultatif : `modifications`
        (`conserver` par défaut, ou `ecraser` : les valeurs changées dans le projet depuis l'insertion),
        `simulation` (vrai : rien n'est écrit), `forcer`, `choix` ({clé du conflit: `projet` ou `macro`} : choix champ
        par champ, comme le dialogue de mise à jour ; une simulation donne les `conflits` et leurs clés). Échange de
        variante et autre jeu de valeurs (objet de remplacement posé) : `variante`, `jeu` (`null` : aucun), `valeurs`
        ({variable: valeur}) ; `GET /insertions/{id}/choix` dit ce qui se propose."""
        from tableau.db.depot_macros import actualiser_insertion as actualiser

        choix = corps.get("choix") or {}
        if not isinstance(choix, dict):
            raise refus_http(422, "api.choix")
        valeurs = corps.get("valeurs")
        if valeurs is not None and not isinstance(valeurs, dict):
            raise refus_http(422, "api.valeurs_champs")
        options = {"variante": corps.get("variante") or None, "valeurs": valeurs}
        if "jeu" in corps:
            options["jeu"] = corps.get("jeu") or None
        r = actualiser(s, objet(s, InsertionMacro, ident), str(corps.get("modifications") or "conserver"),
                       bool(corps.get("simulation", False)), bool(corps.get("forcer", False)),
                       {str(k): str(v) for k, v in choix.items()}, **options)
        return r.en_dict()

    @app.get("/insertions/{ident}/choix")
    def choix_insertion(ident: str, s: L) -> dict[str, Any]:
        """Variantes de même représentation, jeux de valeurs et variables (valeur courante) de la macro posée : ce que
        proposent « Échanger la variante » et « Jeu de valeurs » (objet de remplacement d'EPLAN)."""
        from tableau.db.depot_macros import choix_insertion as choix

        ins = objet(s, InsertionMacro, ident)
        return {**_insertion(s, ins), **choix(s, ins, LANGUE.get())}

    @app.post("/pages/{ident}/insertions")
    def rattacher_insertion(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Rattache à sa macro un contenu de la page posé avant le lien, pour que la mise à jour des macros le reprenne.
        Corps : `macro` (code) et/ou `bord` (id d'un bord de macro : son nom, sa variante, son point d'insertion et son
        contenu par défaut), `objets` ([{type, id}], défaut : le contenu du bord), `variante`, `x`, `y` (point d'insertion ;
        défaut : recalé sur les symboles), `jeu`, `valeurs`, `rotation`, `miroir`, `simuler`. L'insertion créée est
        périmée : `POST /insertions/{id}/actualiser` la met à jour."""
        from tableau.db.depot_macros import rattacher_insertion as rattacher

        pg = objet(s, Page, ident)
        objets = None
        if corps.get("objets") is not None:
            if not isinstance(corps["objets"], list):
                raise refus_http(422, "api.objets_liste")
            objets = []
            for x in corps["objets"]:
                if not isinstance(x, dict) or x.get("type") not in TYPES:
                    raise refus_http(422, "api.objet_type_id", x=x)
                objets.append(objet(s, TYPES[x["type"]], str(x.get("id"))))
        bord = objet(s, BordMacro, str(corps["bord"])) if corps.get("bord") else None
        if objets is None and bord is not None:
            from tableau.db.acces import lecture_partielle, lisible
            from tableau.db.depot_macros import contenu_bord

            if lecture_partielle(s, pg.projet_id):  # contenu du bord : seulement ce que l'acteur lit (session non filtrée)
                objets = [o for o in contenu_bord(s, bord) if lisible(s, o)]
        valeurs = corps.get("valeurs") or {}
        if not isinstance(valeurs, dict):
            raise refus_http(422, "api.valeurs_champs")
        r = rattacher(s, pg, corps.get("macro") or None, objets, variante=corps.get("variante") or None,
                      x=nombre_facultatif(corps, "x"), y=nombre_facultatif(corps, "y"), jeu=corps.get("jeu") or None,
                      valeurs={str(k): str(v) for k, v in valeurs.items()}, rotation=int(corps.get("rotation") or 0),
                      miroir=bool(corps.get("miroir", False)), bord=bord, simuler=bool(corps.get("simuler", False)))
        return {**r.en_dict(), "resume": r.resume(), **({"etat": _insertion(s, r.insertion)["etat"]} if r.insertion else {})}

    @app.post("/projets/{ident}/insertions/actualiser")
    def actualiser_toutes(ident: str, s: E, corps: B) -> list[dict[str, Any]]:
        """Met à jour toutes les insertions périmées du projet (mêmes options)."""
        from tableau.db.depot_macros import actualiser_insertions

        return [r.en_dict() for r in actualiser_insertions(s, projet_entier(s, ident),
                                                           str(corps.get("modifications") or "conserver"),
                                                           bool(corps.get("simulation", False)))]

    @app.delete("/insertions/{ident}")
    def oublier_insertion(ident: str, s: E) -> dict[str, str]:
        """Détache l'insertion de sa macro : le contenu posé reste, il ne sera plus mis à jour."""
        from tableau.db.depot_macros import oublier_insertion as oublier

        oublier(s, objet(s, InsertionMacro, ident))
        return {"id": ident}

    @app.post("/pages/{ident}/boites_noires")
    def nouvelle_boite_noire(ident: str, s: E, corps: B) -> dict[str, str]:
        """Corps : `fonction` (id), ou `appareil` (id : sa fonction principale) ; `x`, `y` (coin haut gauche) ;
        facultatifs : `cote` (haut), `pas` (5), `largeur`, `hauteur`, `designations` (points libres ; une désignation
        répétée donne autant de points, comme EPLAN), `points` (vrai), `fonctions` (ids d'autres fonctions de
        l'appareil dont les points vont aussi sur la boîte : boîte noire de plusieurs fonctions),
        `type_representation` (`principale`, `paire` : renvoi de paire ; sur une page de vue d'ensemble : la vue
        d'ensemble de l'appareil, avec les points de toutes ses fonctions)."""
        if corps.get("fonction"):
            f = objet(s, Fonction, str(corps["fonction"]))
        elif corps.get("appareil"):
            f = dbn.fonction_de(objet(s, Appareil, str(corps["appareil"])))
        else:
            raise refus_http(422, "api.fonction_appareil")
        designations = corps.get("designations") or []
        if isinstance(designations, str):
            designations = [d for d in (x.strip() for x in designations.split(",")) if d]
        return ok(dbn.poser_boite_noire(s, objet(s, Page, ident), f, nombre(corps, "x"), nombre(corps, "y"), str(corps.get("cote") or "haut"),
                                        nombre_facultatif(corps, "pas") or dbn.PAS_POINTS, nombre_facultatif(corps, "largeur"),
                                        nombre_facultatif(corps, "hauteur"), [str(d) for d in designations], bool(corps.get("points", True)),
                                        corps.get("type_representation") or None,
                                        [objet(s, Fonction, str(x)) for x in corps.get("fonctions") or []]))

    @app.post("/boites_noires/{ident}/points")
    def nouveau_point_appareil(ident: str, s: E, corps: B) -> dict[str, str]:
        """Corps : `designation` (une désignation déjà posée en ajoute une seconde, comme EPLAN) ; facultatifs : `cote`,
        `position`, `fonction` (id d'une autre fonction de l'appareil, dont le point est représenté)."""
        return ok(dbn.ajouter_point_appareil(s, objet(s, BoiteNoire, ident), str(corps.get("designation") or ""),
                                             corps.get("cote") or None, nombre_facultatif(corps, "position"),
                                             fonction=objet(s, Fonction, str(corps["fonction"])) if corps.get("fonction") else None))

    @app.post("/boites_noires/{ident}/symboles")
    def nouveau_symbole_de_boite(ident: str, s: E, corps: B) -> dict[str, str]:
        """Symbole posé dans la boîte noire (il prend le repère de la boîte, comme EPLAN). Corps : `x`, `y` (dans la
        boîte) ; `fonction` (id d'une fonction existante de l'appareil) ou `symbole` (code) / `definition` d'une
        fonction auxiliaire créée, `nom` ; `variante`."""
        return ok(dbn.poser_symbole_dans_boite(s, objet(s, BoiteNoire, ident), nombre(corps, "x"), nombre(corps, "y"),
                                               corps.get("symbole") or None,
                                               objet(s, Fonction, str(corps["fonction"])) if corps.get("fonction") else None,
                                               corps.get("definition") or None, corps.get("nom") or None, corps.get("variante") or None))

    @app.post("/pages/{ident}/symboles_sans_repere")
    def nouveau_symbole_sans_repere(ident: str, s: E, corps: B) -> dict[str, str]:
        """Symbole sans repère, qui reprend le repère de son voisin, comme EPLAN (« BMK-Übernahme ») : le symbole à sa
        gauche à la même hauteur (`direction` : `gauche`, `dessus`, et pour un cadre GOST `droite`, `dessous` ; défaut :
        selon le cadre de la page), dans une boîte noire celui de la boîte ou d'un symbole de la boîte. Corps : `x`, `y`,
        `symbole` (code) ou `definition`, `nom`, `variante`, `direction`, `boites_seulement` (« Nur aus Kästen » : le
        repère de la boîte qui le contient seulement ; défaut : le réglage du cadre)."""
        seul = corps.get("boites_seulement")
        return ok(dbn.poser_symbole_sans_repere(s, objet(s, Page, ident), nombre(corps, "x"), nombre(corps, "y"),
                                                corps.get("symbole") or None, corps.get("definition") or None,
                                                corps.get("nom") or None, corps.get("variante") or None,
                                                corps.get("direction") or None, None if seul is None else bool(seul)))

    @app.post("/pages/{ident}/liaisons")
    def nouvelle_liaison(ident: str, s: E, corps: B) -> dict[str, str]:
        return ok(ds.ajouter_liaison(s, objet(s, Page, ident), str(corps.get("type", "angle")), nombre(corps, "x"), nombre(corps, "y"),
                                     int(corps.get("rotation", 0)), corps.get("variante"), corps.get("cibles") or None))

    @app.post("/pages/{ident}/lignes_liaison")
    def nouvelle_ligne_liaison(ident: str, s: E, corps: B) -> dict[str, str]:
        """Ligne de liaison dessinée entre deux points de connexion. Corps : `x1`, `y1`, `x2`, `y2` (chaque bout
        s'accroche au point de connexion le plus proche) ; `points` : coudes `[[x, y], …]` (ligne en plusieurs segments)."""
        return ok(ds.dessiner_liaison(s, objet(s, Page, ident), *(nombre(corps, k) for k in ("x1", "y1", "x2", "y2")),
                                      corps.get("points") or None))

    @app.post("/pages/{ident}/interruptions")
    def nouvelle_interruption(ident: str, s: E, corps: B) -> dict[str, str]:
        return ok(ds.ajouter_interruption(s, objet(s, Page, ident), str(corps.get("cle", "")), nombre(corps, "x"), nombre(corps, "y"),
                                          corps.get("direction", "gauche"), bool(corps.get("source_etoile")),
                                          bool(corps.get("tous_renvois"))))

    @app.post("/pages/{ident}/definitions")
    def nouvelle_definition(ident: str, s: E, corps: B) -> dict[str, str]:
        champs = {k: (corps.get(k) or None) for k in ("nom", "nature", "role", "tension", "couleur")}
        section = corps.get("section")
        return ok(ds.definir_potentiel(s, objet(s, Page, ident), nombre(corps, "x"), nombre(corps, "y"),
                                       section=float(section) if section else None, **champs))

    @app.post("/pages/{ident}/coupures")
    def nouvelle_coupure(ident: str, s: E, corps: B) -> dict[str, str]:
        """Point de coupure (« Verbindung unterbrechen » d'EPLAN) posé sur une liaison de l'autoconnecting (`x`, `y`) : la
        liaison disparaît et l'autoconnecting ne relie plus ces deux points ; rien n'est imprimé."""
        return ok(ds.couper_liaison(s, objet(s, Page, ident), nombre(corps, "x"), nombre(corps, "y")))

    @app.post("/pages/{ident}/definitions_liaison")
    def nouvelle_definition_liaison(ident: str, s: E, corps: B) -> dict[str, str]:
        section = corps.get("section")
        return ok(ds.definir_liaison(s, objet(s, Page, ident), nombre(corps, "x"), nombre(corps, "y"), corps.get("numero") or None,
                                     corps.get("couleur") or None, float(section) if section else None, corps.get("type_conducteur") or None,
                                     str(corps["paire"]) if corps.get("paire") not in (None, "") else None,
                                     bool(corps.get("externe")), corps.get("section_alternative") or None))

    @app.patch("/fonctions/{ident}/externe")
    def fonction_externe(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Type de représentation « externe » d'une fonction (corps `externe` : vrai ou faux), comme EPLAN : ses
        connexions sortent de la liste de liaisons, du navigateur des connexions et des contrôles de câble, son article
        de la nomenclature ; un appareil dont toutes les fonctions sont externes n'est pas contrôlé."""
        if "externe" not in corps:
            raise refus_http(422, "api.externe")
        f = objet(s, Fonction, ident)
        dp.regler_externe(s, f, bool(corps["externe"]))
        return {"id": ident, "externe": bool(f.proprietes.get("externe"))}

    @app.patch("/fonctions/{ident}/representation")
    def representation_fonction(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Type de représentation d'une fonction (Darstellungsart d'EPLAN) : corps `representation` — `normale`,
        `externe` ou `graphique` (dessin seul : évalué comme une externe, hors liste de liaisons, contrôles et
        nomenclature). Comme `tableau appareil representation`."""
        if not isinstance(corps.get("representation"), str):
            raise refus_http(422, "api.representation")
        f = objet(s, Fonction, ident)
        dp.regler_representation(s, f, corps["representation"])
        return {"id": ident, "representation": dp.representation_fonction(f)}

    @app.post("/appareils/{ident}/fonctions")
    def nouvelle_fonction(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Fonction non placée d'une définition quelconque (« Neu » du navigateur d'appareils d'EPLAN) : corps
        `definition` (code de la définition de fonction du profil), `nom`, `designation` (facultatifs). Comme
        `tableau appareil fonction`."""
        if not corps.get("definition"):
            raise refus_http(422, "api.definition")
        _verbe(s, "nouvelle_fonction")
        f = dp.nouvelle_fonction(s, objet(s, Appareil, ident), str(corps["definition"]), corps.get("nom") or None,
                                 corps.get("designation") or None)
        return {"id": str(f.id), "nom": f.nom, "designation": f.designation, "principale": f.est_principale,
                "points": [pt.marquage for pt in f.points]}

    @app.get("/appareils/{ident}/nouveau_repere")
    def nouveau_repere_propose(ident: str, s: L) -> dict[str, Any]:
        """« Neues BMK ermitteln » d'EPLAN (champ du repère) : `identifiant` au prochain compteur libre de sa lettre dans sa
        structure, et `repere` complet. Rien n'est écrit (renommer : `PATCH /appareils/{id}`)."""
        from tableau.db.depot_reperes import nouveau_repere

        ap = objet(s, Appareil, ident)
        identifiant = nouveau_repere(s, ap)
        return {"identifiant": identifiant, "repere": texte_structure(ap) + identifiant}

    @app.post("/appareils/{ident}/echanger")
    def echanger_reperes(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Échanger les repères de deux appareils (« BMK tauschen » d'EPLAN) : corps `avec` (id de l'autre appareil).
        Chacun prend le repère complet de l'autre, en une opération (un seul Ctrl+Z). Comme `tableau appareil echanger`."""
        from tableau.db.depot_reperes import echanger_reperes as echanger

        if not corps.get("avec"):
            raise refus_http(422, "api.avec_appareil")
        a, b = objet(s, Appareil, ident), objet(s, Appareil, str(corps["avec"]))
        _verbe(s, "echanger")
        ra, rb = echanger(s, a, b)
        return {"id": ident, "repere": ra, "avec": str(b.id), "repere_avec": rb}

    @app.get("/appareils/{ident}/selection")
    def selection_appareils(ident: str, s: L) -> dict[str, Any]:
        """Sélection d'appareils (« Geräteauswahl » d'EPLAN) : les articles du profil dont le modèle de fonctions
        convient aux fonctions de l'appareil, les plus proches d'abord (`depot_selection.selection_appareils`)."""
        from tableau.db.depot_selection import selection_appareils as selection

        return selection(s, objet(s, Appareil, ident), LANGUE.get())

    @app.get("/pages/{ident}/sources_texte")
    def sources_texte(ident: str, s: L) -> list[dict[str, str]]:
        """Sources d'un texte spécial sur la page (« Sondertext » d'EPLAN) et leur valeur ici : celles des champs du
        cartouche (projet, page, structure, révision, visas, propriétés du projet et de la page)."""
        from tableau.schemas.rendu import valeurs_cartouche

        page = objet(s, Page, ident)
        valeurs = valeurs_cartouche(page, ds.calculer_schema(s, page.projet))
        return [{"source": k, "valeur": v} for k, v in valeurs.items()]

    @app.post("/pages/{ident}/objets")
    def nouvel_objet(ident: str, s: E, corps: B) -> dict[str, str]:
        """Dessin libre, sur toute page. Corps : `type` (texte, note, cadre, ligne, rectangle, cercle, ellipse,
        polyligne), `x`, `y` ; selon le type : `contenu`, `largeur`, `hauteur`, `x2`, `y2`, `points`
        (`[[x, y], …]`), `epaisseur` (mm), `style` (continu, tirets, mixte, pointille), `ferme` ; `boite` (id) :
        texte ou graphique libre de cette boîte noire (il la suit et disparaît avec elle) ; `textes` : texte
        multilingue (`{"fr": …, "de": …}`) d'un texte, d'une note ou d'un cadre ; `lien` : hyperlien d'un texte, d'une
        note ou d'un cadre (site, courriel ou document, comme EPLAN) ; `taille_texte` (mm) et `angle` (degrés, sens
        trigonométrique) d'un texte ou d'une note ; `alignement` (gauche, centre, droite) d'un texte ou d'une note sur son
        point ; `rempli` : surface remplie d'une forme fermée (« Fläche füllen ») ; `ilots` (`[[[x, y], …], …]`) :
        contours intérieurs d'une polyligne fermée, surface trouée remplie en pair-impair ; `fleches` (debut, fin,
        deux) : flèches d'une ligne ou d'une polyligne ouverte. Texte spécial
        (« Sondertext » d'EPLAN) : `type` `special`, `contenu` sa source (`GET /pages/{id}/sources_texte`).
        Rapport intégré (« eingebettete Auswertung » d'EPLAN) : `type` `rapport`, `contenu` le code d'un formulaire de
        rapport du standard, `filtre` (filtre de structure des données, `+S01`), `largeur` et `hauteur` du cadre
        (180 × 60 mm par défaut) ; il est calculé à la pose, puis par `POST /objets/{id}/actualiser` ou avec les
        rapports du projet (`POST /projets/{id}/rapports/actualiser`)."""
        boite = objet(s, BoiteNoire, str(corps["boite"])) if corps.get("boite") else None
        return ok(ds.ajouter_objet(s, objet(s, Page, ident), corps.get("type", "texte"), nombre(corps, "x"), nombre(corps, "y"),
                                   corps.get("contenu"), nombre_facultatif(corps, "largeur"),
                                   nombre_facultatif(corps, "hauteur"), nombre_facultatif(corps, "x2"),
                                   nombre_facultatif(corps, "y2"), corps.get("points"), nombre_facultatif(corps, "epaisseur"),
                                   corps.get("style") or None, bool(corps.get("ferme", False)), boite,
                                   corps.get("textes") or None, corps.get("lien") or None, corps.get("taille_texte"),
                                   corps.get("angle"), bool(corps.get("rempli", False)), corps.get("alignement") or None,
                                   corps.get("ilots") or None, corps.get("fleches") or None, corps.get("filtre") or None))

    # --- Édition : annuler / rétablir, presse-papiers (comme EPLAN) ---------------------------------

    @app.get("/projets/{ident}/historique")
    def historique_projet(ident: str, s: L, pile: bool = False) -> dict[str, Any]:
        """Pile d'annulation de l'utilisateur dans ce projet : ce qu'Annuler et Rétablir feraient (`libelle` : `cle`,
        `objet`, `type`, `n`, `origine` `cli` pour une commande ; `page` touchée), et sa profondeur
        (`tableau.db.annulation`) ; `pile` : toutes les opérations (`operations`, la plus récente d'abord), qu'elles
        viennent de l'éditeur ou de la ligne de commande."""
        from tableau.db.annulation import historique, operations

        p = objet(s, Projet, ident)
        h = historique(s, p.id, qui(s))
        return h | {"operations": operations(s, p.id, qui(s))} if pile else h

    def _rejeu(ident: str, s: Session, sens: str) -> Any:
        from tableau.db import annulation as an

        p = objet(s, Projet, ident)
        acteur = s.info.get("acteur")
        try:
            op = (an.annuler if sens == "annuler" else an.retablir)(s, p.id, acteur)
        except an.ConflitAnnulation as exc:
            # Un autre a changé un objet de l'opération : rien n'est fait, la pile est vidée jusqu'à elle (commit).
            an.oublier_jusqua(s, exc.operation)
            s.flush()
            return JSONResponse({"detail": texte_erreur(exc), "constats": [], "conflit": True, "auteur": exc.auteur,
                                 "historique": an.historique(s, p.id, acteur)}, status_code=409)
        s.flush()
        return {"libelle": {k: v for k, v in (op.libelle or {}).items() if k not in an.INTERNES},
                "page": str(op.page_id) if op.page_id else None, "historique": an.historique(s, p.id, acteur)}

    @app.post("/projets/{ident}/annuler")
    def annuler_operation(ident: str, s: E) -> Any:
        """Annule la dernière opération de l'utilisateur dans ce projet (Ctrl+Z) : 422 s'il n'y a rien à annuler, 409
        si un autre a changé depuis un objet de l'opération (`conflit`, `auteur`) ou tient le verrou de sa page."""
        return _rejeu(ident, s, "annuler")

    @app.post("/projets/{ident}/retablir")
    def retablir_operation(ident: str, s: E) -> Any:
        """Rétablit la dernière opération annulée (Ctrl+Y) ; mêmes refus qu'annuler."""
        return _rejeu(ident, s, "retablir")

    def _ids_objets(corps: dict[str, Any]) -> list[uuid.UUID]:
        try:
            ids = [uuid.UUID(str(x)) for x in corps.get("objets") or []]
        except ValueError:
            raise refus_http(422, "api.objets_ids") from None
        if not ids:
            raise refus_http(422, "api.objets_un")
        return ids

    @app.post("/pages/{ident}/extrait")
    def extrait_page(ident: str, s: L, corps: B) -> dict[str, Any]:
        """Copier : extrait des objets de la page (`objets` : identifiants), JSON à recoller par
        `POST /pages/{id}/coller` sur cette page, une autre, ou dans un autre projet du même profil."""
        from tableau.db.depot_presse_papiers import extraire

        return extraire(s, objet(s, Page, ident), _ids_objets(corps))

    @app.post("/pages/{ident}/couper")
    def couper_page(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Couper : l'extrait des objets, puis les objets supprimés de la page (une seule opération à annuler)."""
        from tableau.db.depot_presse_papiers import extraire, objets_choisis, supprimer_objets

        page = objet(s, Page, ident)
        ds.verifier_modifiable(page)
        _verbe(s, "couper")
        ids = _ids_objets(corps)
        extrait = extraire(s, page, ids)
        copiables, _autres = objets_choisis(page, ids)
        return extrait | {"supprimes": supprimer_objets(s, copiables)}

    def _verbe(s: Session, cle: str) -> None:
        """Verbe du libellé d'annulation (« Coller -K2 »), si l'éditeur n'en donne pas d'autre."""
        from tableau.db.annulation import DEMANDE

        if (d := s.info.get(DEMANDE)) is not None and not d.get("cle"):
            d["cle"] = cle

    def _colle(r) -> dict[str, Any]:
        """Rapport d'un collage : celui d'une macro, avec les objets posés (`poses` : type de l'éditeur, id)."""
        from tableau.db.annulation import TYPES_PAGE

        return r.en_dict() | {"nb_appareils": len(r.appareils),
                              "poses": [{"type": TYPES_PAGE[o.__tablename__], "id": str(o.id)} for o in r.poses
                                        if o.__tablename__ in TYPES_PAGE]}

    @app.post("/pages/{ident}/coller")
    def coller_page(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Coller : `extrait` (de `extrait` ou `couper`), `x`, `y` (coin haut gauche de l'extrait : le point du pointeur ;
        mm réels sur une implantation), `appareils` : mode d'insertion des repères — `nouveaux` (renumérotés si pris,
        comme une macro), `existants` (ce qui a été coupé dans ce projet : mêmes appareils) ou ceux de la fenêtre
        « Einfügemodus » d'EPLAN : `inchanges` (« Nicht verändern »), `numeroter` (« Nummerieren », `-F1` → `-F23`),
        `marquer` (« Nummerieren mit Merker "?" », `-F1` → `-?F23`) ; `types` : catégories numérotées (`appareils`,
        `borniers`, `fiches`, `cables`, défaut toutes) ; `prefixe` : numéroter le préfixe (« Bevorzugt Vorziffern
        nummerieren »)."""
        from tableau.db.depot_presse_papiers import coller

        page = objet(s, Page, ident)
        _verbe(s, "coller")
        return _colle(coller(s, page, corps.get("extrait"), nombre(corps, "x"), nombre(corps, "y"),
                             *_mode_insertion(corps)))

    def _mode_insertion(corps: dict[str, Any]) -> tuple[str, list[str] | None, bool]:
        types = corps.get("types")
        if types is not None and (not isinstance(types, list) or not all(isinstance(x, str) for x in types)):
            raise refus_http(422, "api.types")
        return corps.get("appareils") or "nouveaux", types, bool(corps.get("prefixe"))

    @app.post("/pages/{ident}/dupliquer")
    def dupliquer_page(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Dupliquer : copie des objets sur la même page, décalée de `dx`, `dy` (défaut 10, 10), en une opération ;
        `appareils`, `types`, `prefixe` : mode d'insertion des repères, comme `coller` (EPLAN montre la même fenêtre
        « Einfügemodus » au duplicata)."""
        from tableau.db.depot_presse_papiers import coller, extraire

        page = objet(s, Page, ident)
        _verbe(s, "dupliquer")
        e = extraire(s, page, _ids_objets(corps))
        boite = _boite_extrait(s, page, corps)
        dx = nombre_facultatif(corps, "dx")
        dy = nombre_facultatif(corps, "dy")
        return _colle(coller(s, page, e, boite[0] + (10 if dx is None else dx), boite[1] + (10 if dy is None else dy),
                             *_mode_insertion(corps)))

    def _boite_extrait(s: Session, page: Page, corps: dict[str, Any]) -> tuple[float, float]:
        """Coin haut gauche des objets choisis (point d'insertion de leur extrait)."""
        from tableau.db.depot_presse_papiers import _points, objets_choisis
        from tableau.schemas.geometrie import aligner

        copiables, _ = objets_choisis(page, _ids_objets(corps))
        pts = [pt for o in copiables for pt in _points(o)]
        return aligner(min(p[0] for p in pts)), aligner(min(p[1] for p in pts))

    CHAMPS_PAGE = ("nom", "numero", "structure", "type", "cartouche", "formulaire", "echelle", "vue", "proprietes")

    @app.patch("/pages/{ident}")
    def modifier_page(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Propriétés de la page (« Seiteneigenschaften » d'EPLAN, menu contextuel de l'arborescence des pages) : `nom`
        (description dans la langue du projet, vide : effacée, ou `{"fr": …, "de": …}`), `numero`, `structure` (complète :
        `=A1+S01&EFS`, vide : aucune), `type`, `cartouche`, `formulaire` (page de garde), `echelle`, `vue` (page
        d'implantation), `proprietes` (propriétés libres fusionnées, une valeur vide retire la propriété) ; `suivre`
        (défaut vrai) : les appareils de la page suivent un changement de structure (`depot_pages.modifier_page`). Nom
        complet unique ; le type ne change que sur une page sans contenu de schéma. Rend aussi les appareils qui ont
        suivi."""
        from tableau.db import depot_pages as dpg

        if not any(c in corps for c in CHAMPS_PAGE):
            raise refus_http(422, "api.page_proprietes", liste=", ".join(CHAMPS_PAGE))
        page = objet(s, Page, ident)
        if set(corps) == {"nom"}:  # renommer (la description seule)
            _verbe(s, "renommer")
            return ok(ds.renommer_page(s, page, corps["nom"]))
        valeurs = {("type_" if c == "type" else c): corps[c] for c in CHAMPS_PAGE if c in corps}
        r = dpg.modifier_page(s, page, suivre=corps.get("suivre", True) is not False, **valeurs)
        return ok(page) | r.en_dict()

    def _pages_corps(s: Session, p: Projet, corps: dict[str, Any], requis: bool = True) -> list[Page] | None:
        if corps.get("pages") is None and not requis:
            return None
        return [_page_du_projet(s, p, x) for x in _liste(corps, "pages")]

    def _texte_ou_rien(corps: dict[str, Any], cle: str) -> str | None:
        v = corps.get(cle)
        if v is not None and not isinstance(v, (str, int)):
            raise refus_http(422, "api.texte", cle=cle)
        return None if v in (None, "") else str(v)

    def _numeros(corps: dict[str, Any]) -> list[str] | None:
        v = corps.get("numeros")
        if v is None:
            return None
        if not isinstance(v, list) or not all(isinstance(x, (str, int)) for x in v):
            raise refus_http(422, "api.liste", cle="numeros")
        return [str(x) for x in v]

    def _entier(corps: dict[str, Any], cle: str, defaut: int) -> int:
        if corps.get(cle) in (None, ""):
            return defaut
        v = nombre(corps, cle)
        if not float(v).is_integer():
            raise refus_http(422, "api.nombre", cle=cle)
        return int(v)

    @app.post("/projets/{ident}/numeroter-pages")
    def numeroter_pages(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Numéroter les pages (« Seiten nummerieren » d'EPLAN) : `pages` (ids ou noms ; absent : tout le projet),
        `debut` (1), `pas` (1), `garder_intervalle`, `garder_texte` (vrai), `sous_pages` (`garder`, `numeroter`,
        `principales`), `par_structure` (vrai), `simuler` (aperçu : rien n'est écrit). Rend les lignes avant → après
        (`conflit` : le nom tomberait sur une autre page ; rien n'est écrit tant qu'il en reste ; `bloquee` : la page
        changerait de nom mais ne peut pas être écrite, verrou d'un autre utilisateur ou droit, avec la raison : la
        validation serait refusée)."""
        from tableau.db import depot_pages as dpg

        p = objet(s, Projet, ident)
        pages = _pages_corps(s, p, corps, requis=False)
        if pages is None:
            p = projet_entier(s, ident)
        options = {"debut": _entier(corps, "debut", 1), "pas": _entier(corps, "pas", 1),
                   "garder_intervalle": bool(corps.get("garder_intervalle", False)),
                   "garder_texte": corps.get("garder_texte", True) is not False,
                   "sous_pages": str(corps.get("sous_pages") or "garder"),
                   "par_structure": corps.get("par_structure", True) is not False}
        simuler = bool(corps.get("simuler", False))
        if simuler:
            lignes = dpg.planifier_numerotation(s, p, pages, **options)
        else:
            _verbe(s, "numeroter")
            lignes = dpg.numeroter_pages(s, p, pages, **options)
        return {"simulation": simuler, "lignes": [x.en_dict() for x in lignes], "conflits": sum(x.conflit for x in lignes),
                "bloquees": sum(x.bloquee is not None for x in lignes), "changees": sum(x.change for x in lignes)}

    def _plan_copie(s: Session, ident: str, corps: dict[str, Any], source: bool = False) -> tuple[Projet, list[Page], dict[str, Any]]:
        p = objet(s, Projet, ident)
        plan: dict[str, Any] = {"structure": _texte_ou_rien(corps, "structure"), "numero": _texte_ou_rien(corps, "numero"),
                                "pas": _entier(corps, "pas", 1), "numeros": _numeros(corps)}
        if source and corps.get("source") not in (None, "", ident):  # copie depuis un autre projet (lu seulement)
            src = objet(s, Projet, str(corps["source"]))
            return p, _pages_corps(s, src, corps), {**plan, "source": src}
        return p, _pages_corps(s, p, corps), plan

    @app.post("/projets/{ident}/copier-pages")
    def copier_pages(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Copier des pages dans le projet (« Seiten kopieren », puis « Einfügen » et la fenêtre « Struktur anpassen »
        d'EPLAN) : `pages` (ids ou noms), `structure` (aspects qui remplacent ceux de chaque page : `=A2`), `numero`
        (premier numéro ; absent : à la suite de la plus haute page de la structure d'arrivée), `pas`, `numeros`
        (numéro de chaque page, dans l'ordre de `pages`), `appareils`, `types`, `prefixe` (mode d'insertion des repères,
        comme `coller`), `simuler` (aperçu des noms d'arrivée) ; `source` : projet des pages (id), s'il n'est pas celui
        de l'adresse — copie entre projets du même profil, le projet source n'est que lu. Une seule opération à
        annuler."""
        from tableau.db import depot_pages as dpg

        p, pages, plan = _plan_copie(s, ident, corps, source=True)
        if corps.get("simuler"):
            lignes = dpg.planifier_copie(s, p, pages, **plan)
            return {"simulation": True, "lignes": [x.en_dict() for x in lignes], "conflits": sum(x.conflit for x in lignes)}
        _verbe(s, "copier")
        r = dpg.copier_pages(s, p, pages, **plan, appareils=corps.get("appareils") or "nouveaux",
                             types=_mode_insertion(corps)[1], prefixe=bool(corps.get("prefixe")))
        return {"simulation": False} | r.en_dict()

    @app.post("/projets/{ident}/deplacer-pages")
    def deplacer_pages(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Déplacer des pages (couper, coller dans l'arborescence) : comme `copier-pages`, sans copie ; les numéros
        restent s'ils sont libres à l'arrivée ; `suivre` (vrai) : les appareils des pages suivent leur structure."""
        from tableau.db import depot_pages as dpg

        p, pages, plan = _plan_copie(s, ident, corps)
        if corps.get("simuler"):
            lignes = dpg.planifier_deplacement(s, p, pages, **plan)
            return {"simulation": True, "lignes": [x.en_dict() for x in lignes], "conflits": sum(x.conflit for x in lignes),
                    "bloquees": sum(x.bloquee is not None for x in lignes)}
        _verbe(s, "deplacer")
        r = dpg.deplacer_pages(s, p, pages, **plan, suivre=corps.get("suivre", True) is not False)
        return {"simulation": False} | r.en_dict()

    @app.patch("/projets/{ident}")
    def modifier_projet(ident: str, s: E, corps: B) -> dict[str, Any]:
        """Propriétés du projet (« Projekteigenschaften » d'EPLAN, Projet › Propriétés du projet…) : corps `titre`
        et/ou `proprietes` (`{"client": "ACME", "commande": ""}` : fusionnées ; une valeur vide retire la propriété),
        et/ou `traduction_saisie` (traduction à la saisie, « Bei Eingabe übersetzen » d'EPLAN : `true`, `false`, ou `null`
        pour suivre le standard). Comme `tableau projet modifier`."""
        if not {"titre", "proprietes", "traduction_saisie", "code"} & set(corps):
            raise ErreurDepot(msg("refus.projets.modifier_projet.corps"))
        if corps.get("proprietes") is not None and not isinstance(corps["proprietes"], dict):
            raise ErreurDepot(msg("refus.projets.modifier_projet.corps"))
        if "traduction_saisie" in corps and corps["traduction_saisie"] not in (True, False, None):
            raise ErreurDepot(msg("refus.projets.modifier_projet.traduction_saisie"))
        p = objet(s, Projet, ident)
        if "code" in corps:  # Organiser › Renommer d'EPLAN : le code du projet
            from tableau.db.depot_organiser import renommer_projet

            renommer_projet(s, p, str(corps.get("code") or ""))
        p = dp.modifier_projet(s, p, corps.get("titre") if "titre" in corps else None,
                               corps.get("proprietes"), traduction_saisie=corps.get("traduction_saisie", dp.INCHANGE))
        return {"id": ident, "code": p.code, "titre": p.titre, "proprietes": p.proprietes,
                "traduction_saisie": _traduction_saisie(p)}

    @app.patch("/appareils/{ident}")
    def renommer_repere(ident: str, s: E, corps: B) -> dict[str, str]:
        """Renommer le repère d'un appareil (F2, comme « Betriebsmittelkennzeichen ändern » d'EPLAN) : corps
        `identifiant` (`-K12`), dans la structure de l'appareil ; refusé s'il est déjà pris (portée d'unicité du standard).
        Ses repères subordonnés suivent ; le repère devient posé à la main. `simultaneite` : facteur de simultanéité propre
        à l'appareil pour la conception thermique (0 à 1 ; vide : celui du champ), seul ou avec `identifiant`."""
        from tableau.db.depot_macros import _pris
        from tableau.db.projets import structure_de

        ap = objet(s, Appareil, ident)
        if "simultaneite" in corps:
            from tableau.db.depot_thermique import regler_simultaneite

            regler_simultaneite(s, ap, corps["simultaneite"])
            if "identifiant" not in corps:
                return {"id": ident, "repere": ap.repere}
        nouveau = str(corps.get("identifiant") or "").strip()
        if not nouveau:
            raise refus_http(422, "api.identifiant")
        if nouveau != ap.identifiant:
            structure = {a: r.code for a, r in structure_de(ap).items() if a != "&"}
            if _pris(ap.projet, structure, nouveau):
                raise ErreurDepot(msg("refus.appareil.repere_pris", repere=texte_structure(ap) + nouveau))
            dp.modifier_appareil(s, ap, identifiant=nouveau)
            s.flush()
        return {"id": ident, "repere": ap.repere}

    @app.delete("/appareils/{ident}")
    def supprimer_appareil(ident: str, s: E) -> dict[str, str]:
        """Supprime un appareil, ses fonctions et leurs représentations (menu contextuel du navigateur d'appareils,
        comme `tableau appareil supprimer`)."""
        dp.supprimer_appareil(s, objet(s, Appareil, ident))
        return {"id": ident}

    @app.patch("/{type_}/{ident}")
    def modifier(type_: str, ident: str, s: E, corps: B) -> dict[str, Any]:
        if type_ not in TYPES or type_ == "pages":
            raise refus_http(404, "api.type_non_modifiable")
        o = objet(s, TYPES[type_], ident)
        if isinstance(o, PointAppareil):
            if "designation" in corps:
                dbn.renommer_point_appareil(s, o, str(corps["designation"]))
            if "cote" in corps or "position" in corps:
                dbn.deplacer_point_appareil(s, o, corps.get("cote") or None, nombre_facultatif(corps, "position"))
            elif "x" in corps or "y" in corps:
                dbn.deplacer_point_appareil(s, o, x=nombre_facultatif(corps, "x"), y=nombre_facultatif(corps, "y"))
            return ok(o)
        if isinstance(o, Blindage) and any(k in corps for k in ("raccord", "direction", "externe", "appareils_raccordes")):
            # `externe` : type de représentation « externe » du blindage ; `appareils_raccordes` : source et cible du
            # blindage sans les broches (réglages du blindage, communs à ses symboles), comme EPLAN
            dc.regler_blindage(s, o, (corps["raccord"] or None) if "raccord" in corps else False, corps.get("direction") or None,
                               None if corps.get("externe") is None else bool(corps["externe"]),
                               None if corps.get("appareils_raccordes") is None else bool(corps["appareils_raccordes"]))
        if isinstance(o, (DefinitionCable, Blindage)) and any(k in corps for k in ("x1", "y1", "x2", "y2")):
            dc.deplacer_trait(s, o, *(nombre_facultatif(corps, k) for k in ("x1", "y1", "x2", "y2")))
            return ok(o)
        if isinstance(o, LigneLiaison) and any(k in corps for k in ("x1", "y1", "x2", "y2", "points")):
            ds.deplacer_ligne_liaison(s, o, *(nombre_facultatif(corps, k) for k in ("x1", "y1", "x2", "y2")),
                                      **({"points": corps["points"] or []} if "points" in corps else {}))
            return ok(o)
        if isinstance(o, ObjetTopologie):
            # désignation, longueur saisie (m ; vide : automatique), type et section d'un chemin, sommets (`points`),
            # structure d'un point (vide : point simple), appareil d'une cible ; `x`, `y` : déplacement
            from tableau.db import depot_topologie as dt

            champs = {k: corps[k] for k in ("designation", "longueur", "type_chemin", "section", "structure", "points", "appareil")
                      if k in corps}
            if champs:
                dt.modifier(s, o, **champs)
            if "x" in corps or "y" in corps:
                dt.deplacer(s, o, corps.get("x", o.x), corps.get("y", o.y))
            return dt.decrire(o)
        if isinstance(o, ObjetImplantation) and ("forme" in corps or "points" in corps):  # avant la taille : une découpe ronde reste ronde
            di.regler_decoupe(s, o, corps["forme"] if "forme" in corps else di.INCHANGE,
                              corps["points"] if corps.get("points") else di.INCHANGE)
        if isinstance(o, ObjetImplantation) and "article" in corps:  # changer l'article (vide : aucun), avant la taille
            di.changer_article(s, o, corps["article"] or None)
        if isinstance(o, ObjetImplantation) and "vertical" in corps:  # R : rail, goulotte, chemin horizontal ↔ vertical
            di.orienter(s, o, bool(corps["vertical"]))
        if isinstance(o, ObjetImplantation) and any(k in corps for k in ("longueur", "largeur", "hauteur")):
            di.redimensionner(s, o, *(nombre_facultatif(corps, k) for k in ("longueur", "largeur", "hauteur")))
        if isinstance(o, ObjetImplantation) and o.type == "passage" and any(k in corps for k in di.REGLAGES_PASSAGE):
            di.regler_passage(s, o, **{k: corps[k] for k in di.REGLAGES_PASSAGE if k in corps})
        elif isinstance(o, ObjetImplantation) and o.type == "plage" and any(k in corps for k in di.REGLAGES_PLAGE):
            di.regler_plage(s, o, **{k: corps[k] for k in di.REGLAGES_PLAGE if k in corps})
        elif isinstance(o, ObjetImplantation) and any(k in corps for k in ("z", "z2", "section_utile")):
            di.regler_chemin(s, o, *(corps[k] if k in corps else di.INCHANGE for k in ("z", "z2", "section_utile")))
        if isinstance(o, ObjetImplantation) and "portee" in corps:  # zone interdite : perçage, placement, tout
            di.regler_zone(s, o, corps["portee"])
        if isinstance(o, ObjetImplantation) and o.type == "jeu_barres" and any(k in corps for k in dba.REGLAGES_JEU):
            # jeu de barres : poles, entraxe, barre_hauteur, barre_epaisseur, supports, article_support, courant (vide : défaut)
            dba.regler_jeu_barres(s, o, **{k: corps[k] for k in dba.REGLAGES_JEU if k in corps})
        if isinstance(o, PlacementImplantation) and "adaptateur" in corps:
            # adaptateur de jeu de barres de l'appareil posé sur des barres (clé d'article ; vide : aucun)
            dba.regler_adaptateur(s, o, corps["adaptateur"])
        if isinstance(o, PlacementImplantation) and "poles" in corps:
            # pôles du jeu de barres pris par l'appareil (L1, L2-L3, L1+N… ; vide : par défaut), il se recentre sur leur étendue
            dba.regler_poles(s, o, corps["poles"])
        if isinstance(o, ObjetImplantation) and any(k in corps for k in ("legende", "legende_x", "legende_y")):
            # légende d'armoire d'une plaque ou d'une porte : fenetre, page, vide (aucune) ; position de la légende de fenêtre
            di.regler_legende(s, o, *(corps[k] if k in corps else di.INCHANGE for k in ("legende", "legende_x", "legende_y")))
        if isinstance(o, ObjetImplantation) and isinstance(corps.get("thermique"), dict):
            # conception thermique du lieu, portée par son armoire : installation, t_ext, t_int_max, simultaneite (vide : défaut)
            from tableau.db.depot_thermique import REGLAGES, regler_thermique

            regler_thermique(s, o, **{k: corps["thermique"][k] for k in REGLAGES if k in corps["thermique"]})
        if isinstance(o, BoiteNoire) and ("largeur" in corps or "hauteur" in corps):
            dbn.redimensionner(s, o, nombre_facultatif(corps, "largeur"), nombre_facultatif(corps, "hauteur"))
        retour_a = None
        if isinstance(o, PlacementSymbole) and corps.get("symbole"):
            # « Symbol austauschen » d'EPLAN : même fonction, pas plus de points de connexion
            retour_a = ds.remplacer_symbole(s, o, str(corps["symbole"]))
        if "x" in corps or "y" in corps:
            ds.deplacer(s, o, float(corps.get("x", o.x)), float(corps.get("y", o.y)))
        if isinstance(o, (PlacementSymbole, SymboleLiaison, PlacementImplantation)) and any(
                k in corps for k in ("rotation", "miroir", "variante")):
            ds.tourner(s, o, corps.get("rotation"), corps.get("miroir"), corps.get("variante"))
        if isinstance(o, PlacementImplantation) and "degagements" in corps:
            # dégagements de montage propres au placement ({haut, bas, gauche, droite}, vus de face avant rotation ;
            # un côté absent garde sa valeur) ; null : ceux de l'article (Einbauabstand du placement d'EPLAN)
            di.regler_degagements(s, o, corps["degagements"])
        if isinstance(o, SymboleLiaison) and "cibles" in corps:
            ds.regler_cibles(s, o, corps["cibles"] or None)
        if isinstance(o, SymboleLiaison) and "representation" in corps:
            # Dérivation en T : `point`, `t`, ou vide pour le réglage du projet (« Als Punkt darstellen » d'EPLAN).
            ds.regler_representation_noeud(s, o, corps["representation"] or None)
        if isinstance(o, DefinitionLiaison) and "externe" in corps:  # type de représentation externe de la connexion
            o.externe = bool(corps["externe"])
        if isinstance(o, Interruption):
            if "cle" in corps:
                o.cle = str(corps["cle"]).strip() or o.cle
            if "direction" in corps:
                if corps["direction"] not in ("haut", "bas", "gauche", "droite"):
                    raise ErreurDepot(msg("refus.api_schemas.modifier"))
                o.direction = corps["direction"]
            for champ in ("source_etoile", "tous_renvois"):  # renvoi en étoile ou en chaîne (`partenaires_interruption`)
                if champ in corps:
                    setattr(o, champ, bool(corps[champ]))
        if isinstance(o, ObjetGraphique):
            if "contenu" in corps or "textes" in corps:
                ds.modifier_texte(s, o, corps.get("contenu") if "contenu" in corps else None,
                                  corps.get("textes") if "textes" in corps else None)
            for champ in ("largeur", "hauteur", "epaisseur"):
                if champ in corps:
                    setattr(o, champ, nombre_facultatif(corps, champ))
            if "lien" in corps:  # hyperlien (vide : retiré)
                ds.regler_lien(s, o, corps["lien"])
            if any(k in corps for k in ("taille_texte", "angle", "rempli", "alignement")):  # hauteur, angle, alignement, remplissage
                ds.regler_format(s, o, corps.get("taille_texte", ds.INCHANGE_FORMAT), corps.get("angle", ds.INCHANGE_FORMAT),
                                 corps.get("rempli", ds.INCHANGE_FORMAT), ds.INCHANGE_FORMAT,
                                 corps.get("alignement", ds.INCHANGE_FORMAT))
            if "filtre" in corps:  # rapport intégré : filtre de structure des données (vide : tout le projet), recalculé
                dr.regler_rapport_integre(s, o, None, corps["filtre"], garder_filtre=False)
            if "fleches" in corps:  # flèches d'une ligne ou d'une polyligne ouverte (vide : aucune)
                ds.regler_fleches(s, o, corps["fleches"] or None)
            if "style" in corps:
                if corps["style"] and corps["style"] not in STYLES_TRAIT:
                    raise ErreurDepot(msg("refus.api_schemas.modifier.2", liste=', '.join(STYLES_TRAIT)))
                o.style = corps["style"] or None
        if isinstance(o, PlacementSymbole) and "conducteurs" in corps:
            ds.regler_conducteurs(s, o, corps["conducteurs"])
        if isinstance(o, PlacementSymbole) and "textes" in corps:
            # disposition des textes de la fonction (« Eigenschaftsanordnung » d'EPLAN) : article, vertical, dx, dy
            from tableau.schemas.textes import regler_textes

            regler_textes(s, o, corps["textes"])
        if isinstance(o, (PlacementSymbole, BoiteNoire)) and corps.get("repere_affiche"):
            # renvoi de paire d'une fonction d'un autre repère (« BMK (Anzeige) » d'EPLAN)
            from tableau.db.depot_projets import appareil_par_repere
            from tableau.db.depot_vues_ensemble import rattacher_paire

            rattacher_paire(s, o, appareil_par_repere(o.page.projet, str(corps["repere_affiche"])),
                            corps.get("fonction_affichee") or None)
        elif isinstance(o, (PlacementSymbole, BoiteNoire)) and corps.get("type_representation"):
            ds.regler_representation(s, o, str(corps["type_representation"]))
        if isinstance(o, (PlacementSymbole, BoiteNoire)) and "affichage_renvois" in corps:
            from tableau.db.depot_vues_ensemble import regler_affichage_renvois

            regler_affichage_renvois(s, o, corps["affichage_renvois"] or None)
        if isinstance(o, BordMacro) and any(k in corps for k in ("nom", "variante", "type", "description", "largeur", "hauteur",
                                                                 "insertion", "usage", "attribution_manuelle")):
            from tableau.db.depot_macros import modifier_bord_macro

            modifier_bord_macro(s, o, nom=corps.get("nom") or None, variante=corps.get("variante") or None,
                                type_=corps.get("type") or None, description=corps.get("description"),
                                largeur=nombre_facultatif(corps, "largeur"), hauteur=nombre_facultatif(corps, "hauteur"),
                                insertion=_point(corps, "insertion"), usage=corps.get("usage") or None,
                                attribution_manuelle=None if corps.get("attribution_manuelle") is None
                                else bool(corps["attribution_manuelle"]))
        s.flush()
        if retour_a is not None:  # symbole remplacé : son code et la variante gardée (ou A, que le nouveau admet)
            return {**ok(o), "symbole": o.symbole.code, "variante": variante_de(o.rotation, o.miroir), "variante_a": retour_a}
        return ok(o)

    @app.delete("/{type_}/{ident}")
    def effacer(type_: str, ident: str, s: E, contenu: bool = True, vider: bool = False) -> dict[str, str]:
        """Supprime un objet. Une boîte noire part avec ce qui est posé dedans (symboles, boîtes), comme EPLAN ;
        `?contenu=false` : la boîte seule. Une page non vide est refusée, sauf `?vider=true` : elle part avec son
        contenu, comme dans EPLAN (les appareils restent, non placés ; Ctrl+Z la rend entière)."""
        if type_ not in TYPES:
            raise refus_http(404, "api.type_inconnu")
        o = objet(s, TYPES[type_], ident)
        if isinstance(o, Page) and vider:
            ds.supprimer_page(s, o)
        elif isinstance(o, Page):
            if (o.placements or o.boites_noires or o.liaisons or o.lignes_liaison or o.interruptions or o.definitions or o.coupures or o.definitions_liaison or o.objets
                    or o.definitions_cable or o.blindages or o.objets_implantation or o.placements_implantation or o.accessoires_implantation
                    or o.bords_macro or o.objets_topologie):
                raise ErreurDepot(msg("refus.api_schemas.effacer"))
            s.delete(o)
            s.flush()
        else:
            ds.supprimer(s, o, contenu=contenu)
        return {"id": ident}

    from tableau.api_atelier import installer as installer_atelier

    installer_atelier(app, L, E)  # Outils › Atelier d'articles
    from tableau.api_symboles import installer as installer_symboles

    installer_symboles(app, L, E)  # Outils › Éditeur de symboles
