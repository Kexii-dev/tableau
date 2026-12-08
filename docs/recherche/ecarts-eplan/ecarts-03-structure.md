# Écarts EPLAN : repères de structure (03)

D'après la référence EPLAN d'OpenECraft, fork Wildness7471, branche docs/eplan-reference, MIT/Apache-2.0 ; sources eplan.help 2027. État de tableau relevé le 2026-12-08 dans le code (`src/tableau`) et la documentation (`docs/`), sans lancer de test ni de serveur. Lot V6-4 : E-03-036 et E-03-039 passées à ✅ ; E-03-028 complétée (colonne usage), reste ◐.

Légende : ✅ présent et conforme ; ◐ partiel ; ❌ absent ; — hors cible ; ? non vérifié. Priorité (◐ et ❌ seulement) : A = rencontré chaque semaine en schéma ou en armoire, son absence bloque ou gêne nettement ; B = utile, moins fréquent ; C = rare, avancé ou confort.

## Comptes

| ✅ | ◐ | ❌ | — | ? | Total | A | B | C |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 21 | 10 | 12 | 15 | 0 | 58 | 0 | 2 | 20 |

## Écarts et points non vérifiés

| ID | Capacité EPLAN (courte) | tableau | État | Prio | Où / ce qui manque |
|---|---|---|---|---|---|
| E-03-002 | Normes suivies (IEC 81346, EN 61355, ISO 1219, NFPA, GOST) | IEC 81346 complet ; NFPA et GOST par le cadre (sens de report, reprise GOST) | ◐ | C | ISO 1219 (fluide) hors périmètre ; pas de jeu de règles NEC ; voir `docs/architecture/inventaire-eplan.md` § 4 |
| E-03-004 | Schéma de structure dans les propriétés du projet | Pas de schéma de structure par projet : tous les aspects sont toujours admis | ◐ | B | pas de choix par projet des blocs utilisés pour les pages et par type d'appareil (`ASPECTS`, `ASPECTS_APPAREIL` figés dans `db/projets.py`) ; reportée (lot B4) : schéma de structure par projet = migration et contrôle de tous les aspects saisis, plus d'une demi-journée ; à décider (quels blocs par défaut) |
| E-03-008 | Séparateurs de sous-repères au choix | Point seul | ◐ | C | pas d'autre séparateur par bloc (`_CODE_STRUCTURE` = `[A-Za-z0-9_.]`) |
| E-03-009 | Signe de tête choisi par bloc | `=`, `+`, `-`, `:` réglables dans le standard ; `==`, `++`, `&`, `#` fixes | ◐ | C | `Prefixes`, `standard/schema.py` ; pas de `≠` ni de choix pour les autres blocs |
| E-03-010 | Caractères réservés dans les repères | Jeu de caractères plus étroit que celui d'EPLAN (lettres, chiffres, `_`, `.`) | ◐ | C | `_CODE_STRUCTURE` ; espaces et accents refusés, EPLAN les admet |
| E-03-011 | Bloc identifiant, descriptif ou absent | Tout bloc renseigné est identifiant | ❌ | B | pas de bloc descriptif (gardé comme description sans entrer dans le nom) ; reportée (lot B4) : bloc descriptif = changement du repère complet (texte calculé, renvois, rapports), plus d'une demi-journée |
| E-03-013 | Niveaux de l'arbre des navigateurs masquables | Arbre des pages par structure, sans réglage | ❌ | C | pas de réglage des niveaux montrés (`remplirPages`, `afficherArbrePages` de `editeur.js`) |
| E-03-014 | Copie entre projets de structures différentes | Fusion XML : structures du fichier reprises telles quelles | ◐ | C | `tableau projet fusionner-xml` ; pas d'adaptation au schéma cible (descriptif, absent) |
| E-03-057 | Export et import des schémas de structure | Via projet de base ou XML seulement | ◐ | C | pas d'échange du seul schéma de structure (il n'existe pas) |
| E-03-017 | Identifiant d'objet de page (EN 61355-1, `-K01.Q01&EFS/1`) | Pages sans aspect produit | ❌ | C | `ASPECTS` des pages sans `-` |
| E-03-018 | Cadre de structure (Strukturkasten) qui complète le repère | cadre de structure (objet graphique `structure`) | ✅ | B | lot B4 : Insertion › Cadre de structure ; un appareil créé dedans prend sa structure, aspect par aspect (`depot_pose.structure_page`) ; suit le renommage d'un repère ; les appareils déjà créés gardent la leur |
| E-03-019 | Propriétés identifiantes et descriptives du cadre de structure | Absent | ❌ | C | suit E-03-018 |
| E-03-020 | Renvois croisés entre cadres de structure | Absent | ❌ | C | suit E-03-018 |
| E-03-021 | Échelle des textes d'un cadre de structure | Absent | ❌ | C | suit E-03-018 |
| E-03-022 | Insérer un cadre de structure | Insertion › Cadre de structure | ✅ | C | lot B4 : deux coins puis la structure ; `POST /pages/{id}/objets` type `structure` |
| E-03-023 | Cadre en polyligne, coin rentrant | Absent | ❌ | C | suit E-03-018 |
| E-03-024 | Cadres de structure imbriqués | Imbrication réservée aux boîtes noires | ❌ | C | `reperage.imbrication` (appareils, borniers, fiches, câbles) ; suit E-03-018 |
| E-03-025 | Onglet repère d'un cadre de structure | Absent | ❌ | C | suit E-03-018 |
| E-03-028 | Colonnes de la gestion (description, nom d'origine, usage…) | Repère, description multilingue, usage (nombre) | ◐ | C | pas de nom d'origine après renommage |
| E-03-032 | Ordonner les repères (glisser) | ordre modifiable | ✅ | B | lot B4 : ↑ ↓ et Trier dans Projet › Repères de structure, `tableau structure deplacer|trier`, `POST /projets/{id}/structures/{repère}/deplacer` ; l'ordre des pages suit ; annulable |
| E-03-033 | Renommer un repère et ses sous-repères | Renommage propagé aux pages et appareils | ◐ | C | `modifier_repere_structure` ; les sous-repères (`A1.B2` sous `A1`) ne suivent pas |
| E-03-034 | Fusion par renommage vers un repère existant | Refusée | ❌ | C | `refus.projets.modifier_repere_structure.2` |
| E-03-035 | Rechercher et remplacer dans les repères | Absent | ❌ | C | — |
| E-03-036 | Contrôler l'usage d'un repère | Usage affiché dans la gestion des structures : nombre d'usages (pages, appareils, objets, rôles, cadres), « inutilisé », « inutilisé \* » si un sous-repère est utilisé ; toujours à jour, non stocké | ✅ | C | `compter_usages_reperes`, `sous_reperes_utilises` (`db/depot_organiser.py`), `usages` et `sous_reperes_utilises` des structures du schéma, `tableau structure lister` (lot V6-4) |
| E-03-038 | Supprimer un repère inutilisé | suppression d'un repère inutilisé | ✅ | B | lot B4 : ✕ et « Supprimer les inutilisés », `tableau structure supprimer [--inutilises]`, `DELETE /projets/{id}/structures/{repère}` ; refus nommant ce qui l'utilise ; annulable |
| E-03-039 | Trier les repères | Bouton **Trier** de la gestion des structures : par code, ordre naturel (`A2` avant `A10`), d'un aspect ou de tous ; ordre gardé, l'ordre des pages suit | ✅ | C | `trier_reperes_structure`, `POST /projets/{id}/structures-trier`, `tableau structure trier` (déjà fait, constaté au lot V6-4) ; critères d'EPLAN non documentés |
| E-03-041 | Protection en écriture d'un repère | Droits d'écriture par structure | ◐ | C | affectations de rôle par structure (`db/acces.py`) ; pas de verrou propre au repère |
| E-03-042 | Ajouter aux résultats de recherche depuis la gestion | Absent | ❌ | C | pas de liste de résultats de recherche persistante |
| E-03-058 | Ordre mémorisé des repères | colonne `ordre` modifiable | ✅ | B | lot B4 : voir E-03-032 |

## Présent et conforme (✅)

- E-03-001 : Structure du projet = structure des pages + des appareils (`_Structure` dans `db/projets.py` (`==`, `=`, `++`, `+`, `#`, `&` pour les pages))
- E-03-003 : Structure fixée par le projet de base (`tableau projet base nouveau`, `db/projets_base.py`)
- E-03-005 : Étendre ou réduire la structure après création (`structure ajouter`, `appliquer_structure` (`db/depot_projets.py`) ; rien à « réduire »)
- E-03-006 : Blocs de repérage (affectation, installation, lieu, document…) (`COLONNES_ASPECT`, `db/projets.py` ; guide `03-projets-et-pages.md`)
- E-03-007 : Sous-repères dans un bloc (`RepereStructure.code`, `db/projets.py`)
- E-03-012 : Nom complet de page et d'appareil (`=AP+ST1/6`, `=AP+ST1-F6`) (`nom_page`, `texte_structure` ; `page.nom_complet` du cartouche)
- E-03-015 : Repérage étendu (aspects fonction, lieu, produit) (repère complet `=A1+S01-K1`, `standard/reperage.py`)
- E-03-026 : Blocs utilisables pour la numérotation (`numerotation_reperes` (ordre `structure`), `portee_unicite`)
- E-03-027 : Gestion des repères de structure (`afficherStructures`, `editeur.js` ; Projet › Repères de structure…)
- E-03-030 : Créer un repère (`tableau structure ajouter`, `POST /projets/{id}/structures`)
- E-03-031 : Créer un repère en travaillant (`appliquer_structure(..., creer=True)`, `db/depot_projets.py`)
- E-03-037 : Contrôle de syntaxe des repères à la saisie (règles de repère en ligne, `db/en_ligne.py` ; `docs/guide/11-controles.md`)
- E-03-043 : Choisir un repère existant dans une liste (« sa structure : les repères existants sont proposés » (guide `03-projets-et-pages.md`))
- E-03-044 : Fenêtre « Nouveau repère » (`ajouterStructure`, `editeur.js`)

## Hors cible (—)

- E-03-016 : Contournement : cadre de structure autour de la page (contournement propre à EPLAN)
- E-03-029 : Repère vide en tête de liste (sans équivalent utile : un objet sans repère d'un bloc n'en porte pas)
- E-03-040 : Descriptions reprises de la pré-planification (module Preplanning d'EPLAN, hors périmètre)
- E-03-045 : Noms complet et visible tenus à jour (NameService) (API .NET d'EPLAN ; l'équivalent fonctionnel existe (imbrication, `standard/reperage.py`))
- E-03-046 : Recalcul de tous les noms d'une page ou d'un projet (API) (API .NET d'EPLAN)
- E-03-047 : Objet qui donne son nom (API) (API .NET d'EPLAN)
- E-03-048 : Repères imbriqués (API) (API .NET d'EPLAN ; fonction faite (`reperage.imbrication`))
- E-03-049 : Retrait des structures superflues du nom visible (API) (API .NET d'EPLAN)
- E-03-050 : Renommer un appareil, repère par défaut (API) (API .NET d'EPLAN ; fonction faite)
- E-03-051 : Liste triée des objets logiques d'une page (API) (API .NET d'EPLAN)
- E-03-052 : Classe `LocationBox` (API) (API .NET d'EPLAN)
- E-03-053 : Propriétés de `LocationBox` (API) (API .NET d'EPLAN)
- E-03-054 : Classe `Location` (API) (API .NET d'EPLAN ; équivalent : `RepereStructure`)
- E-03-055 : Propriétés de `Location` (API) (API .NET d'EPLAN)
- E-03-056 : Classe `NameService` (API) (API .NET d'EPLAN)
