# Écarts EPLAN : traduction (22-translation)

D'après la référence EPLAN d'OpenECraft, fork Wildness7471, branche docs/eplan-reference, MIT/Apache-2.0 ; sources eplan.help 2027. Vérifié dans tableau le 2026-12-08 par lecture du code et de la doc (aucun test lancé). Lot V6-4 : E-22-029 passée à ✅ (retirer une traduction). Lot V7-4 : E-22-010 et E-22-028 passées à ✅ (options d'import du dictionnaire, test de saisie).

Remarque de fond : le dictionnaire de tableau est un fichier YAML du profil (`EntreeDictionnaire`, `bibliotheque/schema.py`), chargé en base ; la traduction est dans `src/tableau/traduction.py` et `src/tableau/db/traduction.py`, les réglages dans `Standard.traduction` (`RegleTraduction`). Un projet a **une** langue d'affichage, fixée à sa création (`docs/guide/12-traduction.md`). La bibliothèque elle-même n'est pas traduite par le dictionnaire (décision, restes § d).

## Comptes

| ✅ | ◐ | ❌ | — | ? | Total |
|---|---|---|---|---|---|
| 14 | 14 | 7 | 9 | 0 | 44 |

| Prio A | Prio B | Prio C |
|---|---|---|
| 0 | 1 | 22 |

## Écarts (◐, ❌, ?)

| ID | Capacité EPLAN (courte) | tableau | État | Prio | Où / ce qui manque |
|---|---|---|---|---|---|
| E-22-014 | Langues de traduction, langue source, langues d'affichage | une langue d'affichage | ◐ | B | langues cibles = langues du profil ; le projet n'affiche qu'une langue (`Projet.langue`), pas deux superposées (schéma bilingue) ni changeable après création ; lot B13 : le PDF peut sortir dans une autre langue du projet (E-21-050) ; **reportée (lot B13)** : plusieurs langues d'affichage = chaque texte dessiné sur plusieurs lignes (rendu, encombrement des textes, chevauchements, cartouche, rapports), plus d'une demi-journée ; changer la langue du projet après création demande une décision (régénérer les rapports, langue de saisie des textes déjà saisis) |
| E-22-004 | Caractères réservés (pour-cent, barre verticale) | paramètres `%n` | ◐ | C | pas de suggestion de coupure par barre verticale |
| E-22-006 | Suggestion de coupure dans un mot-clé | non | ❌ | C | — |
| E-22-007 | Créer et éditer des mots-clés (commentaire, casse) | YAML ou csv | ◐ | C | pas d'éditeur de dictionnaire dans l'interface ; pas de commentaire pour distinguer deux sens |
| E-22-009 | Import et export du dictionnaire | csv | ◐ | C | `tableau dictionnaire exporter / importer` ; pas de .etd ni de texte tabulé Unicode |
| E-22-010 | Options d'import (ajouter, écraser) | ajoute et complète | ✅ | C | `tableau dictionnaire importer --existantes completer/ecraser/garder --sans-nouvelles` (`fusionner_import`) ; pas de demande au cas par cas ni d'entrée en double (un mot-clé n'a qu'un sens) |
| E-22-012 | Liste de correction automatique | non | ❌ | C | — |
| E-22-015 | Textes neutres et textes liés à une langue | textes par langue | ◐ | C | un texte est un dictionnaire langue → texte ; pas d'état « neutre » |
| E-22-016 | Traduction automatique et manuelle | automatique ✅ | ◐ | C | traduction du projet entier (`tableau projet traduire`, Outils › Traduire le projet) ; pas de traduction d'une page ou d'une sélection, pas de dialogue de choix manuel |
| E-22-018 | Options de recherche (casse, écraser, sens multiples) | casse ✅ | ◐ | C | `--casse` ; une traduction existante n'est jamais écrasée ; pas de choix manuel entre plusieurs sens |
| E-22-020 | Retours à la ligne dans le texte traduit | non | ❌ | C | — |
| E-22-021 | Affichage d'une traduction manquante | langue par défaut | ◐ | C | repli sur la langue par défaut (`dans_les_langues`) ; pas de texte de remplacement réglable |
| E-22-022 | Étendue de la traduction (textes libres, propriétés…) | étendue fixe | ◐ | C | structures, libellés d'appareil, textes de fonction, noms de page, textes libres ; pas de réglage |
| E-22-023 | Types de page à traduire | non | ❌ | C | — |
| E-22-025 | Restreindre la saisie aux textes du dictionnaire | non | ❌ | C | — |
| E-22-040 | Langue d'identifiants yy_XX | non | ❌ | C | — |
| E-22-043 | Portée et place des réglages de traduction | standard + projet | ◐ | C | `Standard.traduction` ; seul `traduction_saisie` se règle par projet |
| E-22-026 | Traduction à la saisie et complétion automatique | traduction à la saisie ✅ | ◐ | C | `traduction.a_la_saisie`, Outils › Traduire à la saisie ; pas de complétion automatique |
| E-22-027 | Dialogue de traduction et propositions | non | ❌ | C | — |
| E-22-028 | Test de saisie | non | ✅ | C | Outils › Test de saisie…, `tableau dictionnaire tester`, `GET /projets/{id}/traduction-test` (`tester_saisie`) |
| E-22-041 | Endroits qui ouvrent les dialogues de traduction | fenêtre Traduire | ◐ | C | Outils › Traduire le projet, bouton « Traduire » du bloc Contrôles ; pas depuis un champ de texte |
| E-22-029 | Retirer une traduction (supprimer une langue) | **Outils › Retirer une traduction…** : textes des langues cochées retirés de tous les textes du projet, langue du projet refusée, annulable | ✅ | C | `retirer_traduction` (`db/traduction.py`), `POST /projets/{id}/traduction-retirer`, `tableau projet retirer-traduction` (lot V6-4) ; les langues restent celles du profil (pas de langues par projet dans tableau) |
| E-22-030 | Exporter la liste des mots manquants | projet entier | ◐ | C | `tableau dictionnaire exporter` (segment, langues) ; pas de portée par page ou sélection |
| E-22-032 | Polices de traduction | polices du système | ◐ | C | polices incorporées par cairo au PDF ; pas de réglage de police par langue |

## Présent (✅)

- E-22-001 : dictionnaire multilingue du profil (`EntreeDictionnaire`, `tableau dictionnaire lister`)
- E-22-002 : formes de mots-clés : mot, phrase, entrée entière, signe de fin (`RegleTraduction.segment`, phrase cherchée aussi sans son signe de fin)
- E-22-003 : paramètres `%n` dans les mots-clés (`traduction.py`, `PARAMETRE`)
- E-22-005 : nombres remplacés par des paramètres, sauf au-delà de 10 chiffres (`CHIFFRES_MAX`)
- E-22-011 : mots à ne pas traduire (`ne_pas_traduire`)
- E-22-013 : textes du projet versés au dictionnaire (`dictionnaire exporter --tous` puis `dictionnaire importer`)
- E-22-039 : langues du dictionnaire (langues de l'organisation du profil)
- E-22-017 : réglage de segment (entrée, phrase, mot, séparateurs ; `--segment`)
- E-22-019 : casse de sortie (`casse_sortie` : dictionnaire, majuscules, minuscules, initiale)
- E-22-042 : parties exclues de la traduction (`{{…}}`, affichées sans accolades)
- E-22-031 : importer la liste des mots manquants complétée (`tableau dictionnaire importer`)

## Hors cible (—)

- E-22-008 : fichier de dictionnaire `.db` ou base SQL Server (ici YAML du profil chargé en base)
- E-22-024, E-22-044 : traduction des textes de la gestion des articles et des textes hors projet (décision : la bibliothèque YAML se saisit par langue, restes § d)
- E-22-033 à E-22-038 : actions et API .NET (équivalents : `tableau projet traduire`, `tableau dictionnaire …`, API `textes.csv`)
