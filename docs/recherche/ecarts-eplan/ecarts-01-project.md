# Écarts EPLAN : projets (01)

D'après la référence EPLAN d'OpenECraft, fork Wildness7471, branche docs/eplan-reference, MIT/Apache-2.0 ; sources eplan.help 2027. État de tableau relevé le 2026-12-08 dans le code (`src/tableau`) et la documentation (`docs/`), sans lancer de test ni de serveur. Lot V6-4 : E-01-099 passée à ✅ (statistiques du projet).

Légende : ✅ présent et conforme ; ◐ partiel ; ❌ absent ; — hors cible ; ? non vérifié. Priorité (◐ et ❌ seulement) : A = rencontré chaque semaine en schéma ou en armoire, son absence bloque ou gêne nettement ; B = utile, moins fréquent ; C = rare, avancé ou confort.

## Comptes

| ✅ | ◐ | ❌ | — | ? | Total | A | B | C |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 41 | 36 | 27 | 83 | 16 | 203 | 0 | 7 | 57 |

## Écarts et points non vérifiés

| ID | Capacité EPLAN (courte) | tableau | État | Prio | Où / ce qui manque |
|---|---|---|---|---|---|
| E-01-003 | Rouvrir le dernier projet ou la dernière page | Projets récents, adresse `#projet=…&page=…` | ◐ | C | pas de réglage « rouvrir au démarrage » ; l'accueil s'ouvre |
| E-01-010 | Quatre niveaux de réglages (projet, utilisateur, poste, société) | Standard du profil (société), propriétés du projet, préférences de l'éditeur | ◐ | C | pas de niveau poste ; préférences utilisateur gardées par le navigateur |
| E-01-013 | Recherche dans les réglages | Recherche Ctrl+K des commandes ; standard en YAML | ◐ | C | pas de recherche dans les réglages eux-mêmes |
| E-01-014 | Revenir aux valeurs par défaut | Absent | ❌ | C | — |
| E-01-191 | Réglages de l'interface (thème, couleurs) | Thème clair, sombre ou du système | ◐ | C | pas de couleur propre aux pages protégées |
| E-01-192 | Autres zones d'export (mémoire des fenêtres…) | Disposition des panneaux retenue | ◐ | C | non exportable |
| E-01-193 | Groupes de projets colorés | Absent | ❌ | C | — |
| E-01-196 | Unités affichées (mm ou pouces, kg ou lb) | Millimètres seulement | ❌ | C | gêne un projet NFPA |
| E-01-030 | Schémas de réglages nommés | Schémas de vérification nommés dans le standard | ◐ | C | pas de mécanisme général de schémas |
| E-01-031 | Barre d'outils des schémas | Absent | ❌ | C | — |
| E-01-032 | Créer et copier un schéma | Dans le standard en YAML | ◐ | C | pas depuis l'interface |
| E-01-033 | Schémas de navigateurs propres au projet | Colonnes des navigateurs retenues par utilisateur | ◐ | C | pas rangés dans le projet |
| E-01-045 | Synchroniser les données de base à l'ouverture | Absent | ❌ | C | suit E-01-121 |
| E-01-200 | Projets épinglés, ouverture par glisser-déposer | Absent | ❌ | C | — |
| E-01-201 | Format de date, heure et nombres du projet | Dates ISO au cartouche ; séparateur décimal selon la langue en CLI | ◐ | C | pas de format propre au projet |
| E-01-047 | Commandes « backstage » (informations, statistiques…) | Propriétés du projet, Statistiques du projet | ◐ | C | statistiques faites (E-01-099) ; pas d'onglet état |
| E-01-062 | Projets de base récents | Liste des projets de base du profil | ◐ | C | pas de liste des derniers choisis |
| E-01-063 | Date de création et créateur à la création | Remplis d'office (`cree_le`, `cree_par`) | ◐ | C | pas de saisie au choix |
| E-01-064 | Copier un projet avec une portée | Copie entière sans révisions | ◐ | B | « Nouveau projet depuis celui-ci » ; pas de portées (sans rapports, en-tête seul, pages choisies) ; reportée (lot B4) : portées de copie à définir (pages choisies, sans rapports) avec la copie de pages existante |
| E-01-065 | Copier plusieurs projets | Absent | ❌ | C | — |
| E-01-066 | Renommer un projet | code modifiable | ✅ | B | lot B4 : `tableau projet renommer`, `PATCH /projets/{id}` (`code`), Projet › Renommer le projet… et clic droit sur l'accueil (`db/depot_organiser.py`) |
| E-01-067 | Supprimer un projet | suppression confirmée, sous droit | ✅ | B | lot B4 : `tableau projet supprimer --confirmer CODE`, `DELETE /projets/{id}` (`confirmation`), Projet › Supprimer le projet… et clic droit sur l'accueil ; droit `projet.supprimer`, code retapé, refus si un autre tient un verrou, une entrée au journal, non annulable |
| E-01-071 | Fichiers référencés dans le projet de base | Absent | ◐ | C | les documents liés restent des chemins |
| E-01-093 | Filtre et saisie rapide des projets | Recherche Ctrl+K des projets | ◐ | C | pas de filtre sur les propriétés du projet |
| E-01-094 | Menu « Organiser » (ouvrir, déplacer, renommer, copier, supprimer…) | ouvrir, renommer, copier, exporter, supprimer | ✅ | B | lot B4 : menu contextuel d'un projet de l'accueil (déplacer : sans objet, pas de dossiers de projets) |
| E-01-095 | Menu « Extras » (liste des projets…) | Absent | ❌ | C | — |
| E-01-096 | Données client lues de la gestion des articles | Absent | ❌ | C | — |
| E-01-099 | Onglet statistiques | **Projet › Statistiques du projet…** : chaque type de page (pages, dernière modification de la page ou d'un objet posé dessus, pages de rapport figées), pages créées, pages de rapport générées, total, espaces de montage, appareils | ✅ | C | `statistiques_projet` (`db/resume_projets.py`), `GET /projets/{id}/statistiques`, `tableau projet statistiques` ; espace de montage = lieu qui a une page d'implantation (lot V6-4) |
| E-01-100 | Onglet structure (repérage étendu, schémas) | Voir E-03-004 | ◐ | B | pas de schéma de structure par projet ; reportée (lot B4) : voir E-03-004 |
| E-01-101 | Onglet état (dernières vérifications) | Absent | ❌ | C | contrôle recalculé à la demande, pas d'historique des passages |
| E-01-202 | Onglet structure : choix de la structure | Voir E-03-004 | ◐ | B | pas de schéma de structure par projet ; reportée (lot B4) : voir E-03-004 |
| E-01-203 | Fenêtres de structure des pages et des appareils | Absent | ❌ | B | pas de schéma (blocs, identifiant ou descriptif) ; voir E-03-011 ; reportée (lot B4) : voir E-03-011 |
| E-01-204 | Structures étendues : signes et séparateurs | Signes `=`, `+`, `-`, `:` réglables | ◐ | C | `Prefixes`, `standard/schema.py` |
| E-01-205 | Structures étendues : héritage | Imbrication par catégorie | ◐ | C | `reperage.imbrication` ; pas de cadre de structure (E-03-018) |
| E-01-206 | Rapport d'informations du projet (HTML) | Absent | ❌ | C | — |
| E-01-110 | Compresser un projet | Absent | ❌ | C | — |
| E-01-111 | Groupes d'options de compression | Absent | ❌ | C | — |
| E-01-113 | Nettoyer le projet (corriger les données) | Contrôles, pas de correction automatique | ◐ | C | `tableau projet controler` |
| E-01-120 | Synchroniser les données d'un projet source | Le standard est partagé par le profil | ◐ | C | pas de copie de réglages d'un projet vers un autre (inutile tant que le standard est commun) |
| E-01-121 | Synchroniser les données de base | passage à la version active du standard | ✅ | B | lot B4 : `tableau projet standard [--simuler]`, `GET|POST /projets/{id}/standard`, Projet › Passer au standard actif… ; vérifie cartouches, formulaires, langue, schéma de vérification |
| E-01-130 | Sauvegarder des projets | Export XML d'un projet ; sauvegarde de la base laissée au SGBD | ◐ | B | pas de commande de sauvegarde ni de lot de projets ; reportée (lot B4) : sauvegarde de lots de projets à décider avec le déploiement (archive de XML ou sauvegarde du SGBD) |
| E-01-131 | Méthodes de sauvegarde | — | ◐ | C | pas de « sortir pour édition externe » |
| E-01-132 | Fichiers référencés dans une sauvegarde | Documents liés copiés à l'export PDF | ◐ | C | pas dans l'export XML |
| E-01-133 | Restaurer des projets | Import XML | ◐ | B | pas de restauration d'une sauvegarde complète ; reportée (lot B4) : avec E-01-130 |
| E-01-140 | Zones de travail définies par filtres | Droits et lecture par structure | ◐ | B | `db/acces.py` ; pas de filtre sur les propriétés de page ni sur le métier, pas de choix « ma zone » ; reportée (lot B4) : filtres de zone de travail à décider (métier, propriétés de page) |
| E-01-141 | Définir ma zone | Absent | ❌ | C | suit E-01-140 |
| E-01-142 | Portée des actions limitée à la zone | Lecture et écriture filtrées par structure | ◐ | C | lecture filtrée (inventaire § 1) |
| E-01-143 | Table des zones | Absent | ❌ | C | — |
| E-01-150 | Sous-projet tiré d'une zone de travail | Export puis fusion XML | ◐ | C | pas de sous-projet sorti et réintégré page à page ; le travail à plusieurs en base en tient lieu |
| E-01-151 | Effets de la sortie sur l'original (protection) | Absent | ❌ | C | suit E-01-150 |
| E-01-152 | Renvois externes | Absent | ❌ | C | suit E-01-150 |
| E-01-153 | « Seulement étendre » | Absent | ❌ | C | suit E-01-150 |
| E-01-154 | Réintégrer un sous-projet | Fusion XML avec écrasement de pages | ◐ | C | `fusionner-xml --pages-existantes ecraser` |
| E-01-155 | États d'un sous-projet | Absent | ❌ | C | suit E-01-150 |
| E-01-156 | Règles pendant les sous-projets | Absent | ❌ | C | suit E-01-150 |
| E-01-164 | Importer des utilisateurs | Création à la connexion OIDC | ◐ | C | pas d'import d'un annuaire Windows |
| E-01-165 | Groupes Active Directory | Absent | ❌ | C | LDAP direct écarté (passer par un fournisseur OIDC) |
| E-01-222 | 2027 : 200 champs supplémentaires en édition en tableau | Propriétés libres sans limite, édition en masse | ◐ | C | pas d'édition en tableau des fonctions |
| E-01-223 | 2027 : articles abandonnés et remplacement | Absent | ❌ | C | pas de propriété « article de remplacement » |
| E-01-224 | 2027 : filtre des interruptions en défaut | Contrôle de l'interruption seule | ◐ | C | constat `schema.interruption` ; pas de navigateur d'interruptions |
| E-01-225 | 2027 : images d'article des cibles dans les rapports | Absent | ❌ | C | — |
| E-01-227 | 2027 : langue `en_GB` | Langue du projet par code | ? | - | codes de langue admis non vérifiés |
| E-01-229 | 2027 : saisie rapide dans les filtres d'articles | Atelier d'articles | ? | - | hors du domaine de ce lot (gestion des articles), non vérifié |
| E-01-230 | 2027 : recherche dans toutes les langues des articles | — | ? | - | hors du domaine de ce lot (gestion des articles), non vérifié |
| E-01-232 | 2027 : préfiltrage des articles | — | ? | - | hors du domaine de ce lot (gestion des articles), non vérifié |
| E-01-233 | 2027 : contrôles des articles abandonnés | Absent | ❌ | C | suit E-01-223 |
| E-01-241 | 2027 : article choisi par numéro ERP / PDM | Absent | ❌ | C | — |
| E-01-242 | 2027 : recherche dans les définitions de fonction | — | ? | - | hors du domaine de ce lot, non vérifié |
| E-01-244 | 2027 : macro de fenêtre sur une nouvelle page | Macro de page crée ses pages | ◐ | C | pas d'entrée « macro de fenêtre sur nouvelle page » |
| E-01-245 | 2027 : tri gardé des objets de remplacement | Jeux de valeurs des macros | ? | - | hors du domaine de ce lot (macros), non vérifié |
| E-01-246 | 2027 : graphisme changé par jeu de valeurs | Jeux de valeurs : textes et articles | ◐ | C | pas de graphisme commandé par un jeu de valeurs (guide `07-macros.md`) |
| E-01-247 | 2027 : copie des fichiers référencés à la sauvegarde | Voir E-01-132 | ◐ | C | pas de sauvegarde intégrée |
| E-01-248 | 2027 : info-bulles des zones de saut du PDF | Info-bulle `/Contents` de chaque lien : page visée ou adresse | ✅ | C | `_poser_liens`, `_poser_hyperliens` (`exports/pdf.py`), lot V7-4 |
| E-01-250 | 2027 : recalcul des formules Excel après étiquetage | — | ? | - | export xlsx des gabarits non vérifié sur ce point |
| E-01-257 | 2027 : remplissage à droite des formats de propriétés | Absent | ❌ | C | — |
| E-01-259 | 2027 : position d'appareil d'une borne dans le rapport | — | ? | - | hors du domaine de ce lot (bornes), non vérifié |
| E-01-260 | 2027 : désignations de bornes sur modèles libres | — | ? | - | hors du domaine de ce lot (bornes), non vérifié |
| E-01-261 | 2027 : accessoires alignables dans l'éditeur de bornier | — | ? | - | hors du domaine de ce lot (bornes), non vérifié |
| E-01-262 | 2027 : source et cible d'un câble selon l'ordre du navigateur | — | ? | - | hors du domaine de ce lot (câbles), non vérifié |
| E-01-263 | 2027 : numérotation des câbles et appareils imbriqués | — | ? | - | hors du domaine de ce lot (câbles), non vérifié |
| E-01-264 | 2027 : échange avec TIA Portal 20 et 21 | Export et import AutomationML | ◐ | C | pas d'export direct TIA Portal (AML le remplace) |
| E-01-266 | 2027 : points de montage des poignées | — | ? | - | hors du domaine de ce lot (implantation 3D), non vérifié |
| E-01-267 | 2027 : enregistrer une vue d'espace de montage | — | ? | - | hors du domaine de ce lot (implantation 3D), non vérifié |
| E-01-271 | 2027 : gestionnaire de filerie entre espaces de montage | — | ? | - | hors du domaine de ce lot (routage), non vérifié |
| E-01-272 | 2027 : point d'entrée dans le réseau de routage | — | ? | - | hors du domaine de ce lot (routage), non vérifié |

## Présent et conforme (✅)

- E-01-004 : État conservé à la fermeture (guide `02-ecran.md` (« Enregistré »))
- E-01-015 : Droits sur les réglages (`droits.py`)
- E-01-016 : Exporter les réglages en XML (dossier du profil (`profil.py`))
- E-01-018 : Importer des réglages (`tableau profil …`, `cli.py`)
- E-01-019 : Passer des réglages d'un projet à l'autre par un projet de base (`tableau projet base`)
- E-01-195 : Langues de l'interface (Affichage › Langue, `textes_controles/`)
- E-01-040 : Le projet contient pages et données de base (`Projet.version_standard_id`, `db/projets.py`)
- E-01-044 : Modes d'ouverture (normal, exclusif, lecture seule) (`tableau verrou prendre`, droits `projet.lire`)
- E-01-046 : Projets récents (guide `03-projets-et-pages.md`)
- E-01-048 : Version de base de données d'un projet (`tableau db`, `db/migrer.py`)
- E-01-049 : Mise à niveau des projets après une mise à jour (`db/migrations`)
- E-01-050 : Mise à niveau en lot (`tableau db migrer`)
- E-01-060 : Créer un projet depuis un projet de base (Fichier › Nouveau projet depuis un modèle…)
- E-01-061 : Règles de nom de projet (guide `03-projets-et-pages.md`)
- E-01-068 : Cadre et numérotations repris du projet de base (`standard/schema.py`)
- E-01-070 : Projet de base comme modèle (`projets_base/`, `db/projets_base.py`)
- E-01-072 : Projets de base d'exemple (`exemples/projet_base_demo.py`)
- E-01-073 : Créer un projet de base (`tableau projet base enregistrer`)
- E-01-074 : Échanger des réglages par projet de base (`tableau projet base`)
- E-01-080 : Exporter un projet en XML (`tableau projet exporter-xml`)
- E-01-081 : Importer un projet XML (`tableau projet importer-xml`)
- E-01-090 : Base de gestion des projets (accueil, `GET /profils/{code}/projets`)
- E-01-098 : Onglet propriétés du projet (Projet › Propriétés du projet…)
- E-01-102 : Qui travaille sur quel projet (`tableau verrou lister`, flux SSE)
- E-01-103 : Droits sur la gestion des projets (`droits.py`)
- E-01-207 : Voir les utilisateurs qui éditent (dialogue « Conflit multi-utilisateur »)
- E-01-136 : Sauvegarder les données de base (dossier du profil (git))
- E-01-137 : Archivage long (`exports/pdfa.py`, `format-xml-projet.md`)
- E-01-144 : Définir les zones en administrateur (`tableau utilisateur affecter --projet --structure`)
- E-01-160 : Utilisateurs, groupes, droits (`tableau utilisateur|role|droit`)
- E-01-161 : Groupes prédéfinis (administrateurs, invités) (`droits.py`)
- E-01-162 : Modes de fonctionnement (Eplan ID, Windows…) (inventaire § 1)
- E-01-163 : Base des droits (tables `utilisateur`, `role`, `affectation_role`)
- E-01-239 : 2027 : import ECLASS 13 à 15 (BMEcat 2005.1) (`tableau biblio importer`, inventaire § 3)
- E-01-265 : 2027 : nom d'un « autre système de bus » (inventaire § 4 (systèmes de bus du standard))

## Hors cible (—)

- E-01-001 : Connexion au démarrage (Eplan ID, licence cloud) (compte cloud et licence d'EPLAN ; tableau a sa propre connexion (`api_connexion.py`, `oidc.py`))
- E-01-002 : Reprise des réglages d'une version antérieure (installation Windows ; sans objet pour un serveur web)
- E-01-005 : Contrôle de version d'EPLAN (mise à jour du logiciel installé)
- E-01-006 : Paramètres de ligne de commande au lancement (l'aide d'EPLAN n'en documente aucun ; tableau a sa CLI (guide `17-ligne-de-commande.md`))
- E-01-011 : Stockage de chaque niveau (.xdb) (format de stockage propre à EPLAN)
- E-01-012 : Réglages de module prioritaires sur ceux du projet (ordre de priorité non décrit par la source)
- E-01-017 : Compléter un fichier d'export existant (détail du format d'export d'EPLAN)
- E-01-020 : Enregistrement automatique des compléments (add-ons) (compléments .NET d'EPLAN)
- E-01-021 : Autres fenêtres de réglages (liste générique sans capacité propre)
- E-01-194 : Affichage dans les projets de macros (notion de projet de macros propre à EPLAN)
- E-01-197 : Mémoire graphique (multiéchantillonnage) (réglage de poste Windows)
- E-01-198 : Accès à distance à l'application (Remote Client d'EPLAN ; tableau est un serveur)
- E-01-199 : Pilote SQL Server (pilote ODBC Windows)
- E-01-034 : Importer les schémas d'anciennes versions (migration propre à EPLAN)
- E-01-041 : Fichier de projet et dossier de données (format de fichiers propre à EPLAN)
- E-01-042 : Extensions et états de fichier de projet (format de fichiers propre à EPLAN)
- E-01-043 : Types de projet (schéma, macros) (projets de macros propres à EPLAN)
- E-01-051 : Conversion des anciens modèles de projet (formats d'EPLAN 2.9)
- E-01-091 : Choix et liste de serveurs SQL (`TABLEAU_DB_URL` ; gestion multi-serveur propre à EPLAN)
- E-01-092 : Chargement de dossiers et projets (projets sous forme de fichiers dans EPLAN)
- E-01-097 : Mode lecture et mode édition de la fenêtre (détail d'interface de la gestion des projets d'EPLAN)
- E-01-112 : Réorganiser la base (SQLite ou PostgreSQL s'en chargent)
- E-01-114 : Paramètres de l'action de réparation (API) (action de l'API d'EPLAN)
- E-01-134 : Dépaqueter un projet compacté (format .elp d'EPLAN)
- E-01-135 : Noms de données de base non ASCII (défaut d'index propre à EPLAN)
- E-01-138 : Messages de sauvegarde (messages système d'EPLAN)
- E-01-145 : Zones de travail (API) (API .NET d'EPLAN)
- E-01-157 : Action « subprojects » (API) (action de l'API d'EPLAN)
- E-01-166 : « Groupes » renommés « groupes de droits » (changement de libellé d'EPLAN)
- E-01-167 : Droits (API) (API .NET d'EPLAN)
- E-01-170 : Types et options de licence (licence propriétaire)
- E-01-171 : Exceptions de licence (licence propriétaire)
- E-01-180 : `ProjectManager` (API) (API .NET d'EPLAN)
- E-01-181 : Classe `Project` (API) (API .NET d'EPLAN)
- E-01-182 : Évènements de projet (API) (API .NET d'EPLAN ; équivalent `db/evenements.py`)
- E-01-183 : Exceptions de projet (API) (API .NET d'EPLAN)
- E-01-184 : Réglages (API) (API .NET d'EPLAN)
- E-01-185 : Classes de sauvegarde (API) (API .NET d'EPLAN)
- E-01-186 : Infos utilisateur (API) (API .NET d'EPLAN)
- E-01-190 : Actions de ce domaine (API) (API .NET d'EPLAN)
- E-01-208 : Service `ProjectManagement` (API) (API .NET d'EPLAN)
- E-01-209 : Paramètre d'analyse des unités (API) (API .NET d'EPLAN)
- E-01-210 : Énumérations de `Project` (API) (API .NET d'EPLAN)
- E-01-211 : Identifiants de propriétés du projet (API) (API .NET d'EPLAN)
- E-01-212 : Classes de sous-projets (API) (API .NET d'EPLAN)
- E-01-213 : Énumérations de base et d'authentification (API) (API .NET d'EPLAN)
- E-01-214 : 2027 : confirmation d'écrasement à l'import de schémas (détail d'interface d'EPLAN sans équivalent)
- E-01-215 : 2027 : valeurs dans les dispositions de propriétés (détail d'interface d'EPLAN)
- E-01-216 : 2027 : notifications des messages système (messages système d'EPLAN)
- E-01-217 : 2027 : calque en tête du format (suppose des calques (E-02-097))
- E-01-218 : 2027 : ancienne fenêtre « Éditer le câble » retirée (retrait d'interface d'EPLAN)
- E-01-219 : 2027 : boutons d'applications cloud (services cloud d'EPLAN)
- E-01-220 : 2027 : identifiants de commandes visibles (personnalisation du ruban et API .NET)
- E-01-221 : 2027 : projets de révision par glisser-déposer (formats de fichiers de révision d'EPLAN)
- E-01-226 : 2027 : NC cuivre, centre d'usinage Rittal (décision `docs/architecture/restes.md` (d))
- E-01-228 : 2027 : fenêtre de gestion des articles agrandissable (détail de fenêtre Windows)
- E-01-231 : 2027 : export de tous les schémas de propriétés d'articles (schémas de propriétés d'EPLAN)
- E-01-234 : 2027 : migration des anciennes bases d'articles retirée (formats d'EPLAN)
- E-01-235 : 2027 : messages système de la gestion des articles (messages système d'EPLAN)
- E-01-236 : 2027 : recherche Data Portal avec préfiltrage (service extérieur (Data Portal), restes (b))
- E-01-237 : 2027 : suffixe des fichiers d'articles exportés (format d'export d'EPLAN)
- E-01-238 : 2027 : valeurs par défaut non comptées comme remplies (détail de filtre d'EPLAN)
- E-01-240 : 2027 : contrôler et réparer une base d'articles (base `.alk` d'EPLAN)
- E-01-243 : 2027 : critères de la collection de macros (collection de macros sur disque d'EPLAN)
- E-01-249 : 2027 : images avec l'export DXF (suppose des images de page (E-02-068))
- E-01-251 : 2027 : recherche des sous-classes de repère (fenêtre de numérotation d'EPLAN)
- E-01-252 : 2027 : réglage de compatibilité bornes et broches retiré (compatibilité d'EPLAN)
- E-01-253 : 2027 : moniteur multi-utilisateur retiré (retrait d'EPLAN ; tableau a le dialogue de conflit)
- E-01-254 : 2027 : contrôle 024003 étendu aux capteurs (contrôle du métier fluide)
- E-01-255 : 2027 : assistant IA « Copilot » (service cloud d'EPLAN)
- E-01-256 : 2027 : propriétés de câble vers Harness proD (Harness proD hors périmètre)
- E-01-258 : 2027 : .NET 8 requis (prérequis Windows)
- E-01-268 : 2027 : tessellation des objets 3D (réglage de rendu de poste)
- E-01-269 : 2027 : export partiel pour Smart Production (service EPLAN Smart Production)
- E-01-270 : 2027 : interface Schleuniger retirée (retrait d'EPLAN)
- E-01-273 : 2027 : propriété de bloc des sous-placements 3D (propriétés de bloc de Pro Panel)
- E-01-274 : 2027 : objets de planification de câbles (EPLAN Preplanning hors périmètre)
- E-01-275 : 2027 : fenêtre des jonctions P&I (P&I hors périmètre)
- E-01-276 : 2027 : calque des segments P&I (P&I hors périmètre)
- E-01-277 : 2027 : boucles PCT par segment (Preplanning hors périmètre)
- E-01-278 : 2027 : numérotation des fonctions de boucles PCT (Preplanning hors périmètre)
- E-01-279 : 2027 : grandeurs mesurées modifiables (Preplanning hors périmètre)
- E-01-280 : 2027 : fonctions de boucles PCT sous les objets de planification (Preplanning hors périmètre)
