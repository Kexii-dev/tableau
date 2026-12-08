# Écarts EPLAN : révisions et commentaires (19)

D'après la référence EPLAN d'OpenECraft, fork Wildness7471, branche docs/eplan-reference, MIT/Apache-2.0 ; sources eplan.help 2027. État de tableau relevé le 2026-12-08 dans le code (`src/tableau`) et la documentation (`docs/`), sans lancer de test ni de serveur.

Légende : ✅ présent et conforme ; ◐ partiel ; ❌ absent ; — hors cible ; ? non vérifié. Priorité (◐ et ❌ seulement) : A = rencontré chaque semaine en schéma ou en armoire, son absence bloque ou gêne nettement ; B = utile, moins fréquent ; C = rare, avancé ou confort.

## Comptes

| ✅ | ◐ | ❌ | — | ? | Total | A | B | C |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 19 | 17 | 19 | 13 | 0 | 68 | 0 | 8 | 28 |

## Écarts et points non vérifiés

| ID | Capacité EPLAN (courte) | tableau | État | Prio | Où / ce qui manque |
|---|---|---|---|---|---|
| E-19-001 | Commentaires posés sur les pages (texte, rectangle, polygone) | Objet « note » : un texte sans auteur ni statut | ◐ | B | `TYPES_OBJET_GRAPHIQUE` (`db/schemas.py`) ; manque l'objet commentaire (auteur, date, statut, réponses, forme) |
| E-19-002 | Annotation par un relecteur sans licence (PDF) | Export PDF seulement, aucun retour | ❌ | B | pas de reprise des annotations d'un PDF relu |
| E-19-003 | Navigateur des commentaires | Absent | ❌ | C | — |
| E-19-004 | Commentaires non placés | Absent | ❌ | C | — |
| E-19-005 | Propriétés d'un commentaire (auteur, dates, statut) | Absent | ❌ | C | `ObjetGraphique` n'a que les colonnes `Trace` (créé/modifié par) |
| E-19-006 | États de relecture (accepté, rejeté, terminé…) | Absent | ❌ | C | — |
| E-19-007 | Historique des modifications d'un commentaire | Journal général des écritures | ◐ | C | `db/journal.py` trace chaque écriture ; pas de vue par commentaire |
| E-19-008 | Commentaire dessiné en nuage | Nuages réservés aux révisions | ◐ | C | `db/nuages.py` ; pas de style de trait « nuage » pour le dessin libre |
| E-19-009 | Supprimer des commentaires | Notes supprimables une à une | ◐ | C | pas de suppression de tous les commentaires d'un coup |
| E-19-010 | Calques des commentaires (affichés, imprimés) | Pas de calques | ❌ | C | voir E-02-097 |
| E-19-013 | Import des commentaires d'un PDF | Absent | ❌ | B | pas de lecture des annotations PDF |
| E-19-014 | Le PDF porte la relecture | PDF navigable exporté | ◐ | C | `exports/pdf.py` ; l'aller est fait, pas le retour (E-19-013) |
| E-19-020 | Deux méthodes : suivi des modifications et comparaison de propriétés | Instantané figé + écart à l'état courant ; comparaison de révisions ou de projets | ◐ | B | pas de journal de révision dédié ni de « projet de révision » ; l'écart est recalculé à partir des instantanés |
| E-19-023 | Pages en brouillon avec filigrane | Marque de modification et nuages, sans filigrane | ◐ | C | `page.modification`, `page.modifiee` du cartouche ; pas de filigrane |
| E-19-024 | Données de révision par page, projet, zone | Projet : indice, date, description ; page : indice seulement | ◐ | B | `RevisionPage` (`db/projets.py`) sans description ni motif par page ; pas de zone de travail |
| E-19-025 | Garder ou non les données de révision à la copie de pages ou de macros | Absent | ❌ | C | — |
| E-19-027 | Terminer des pages (indice, description, motif par page) | Indice de page automatique au figeage | ◐ | B | pas de saisie de description ni de motif de modification par page (`db/revisions_pages.py`) |
| E-19-028 | Propriété « plus haut indice » des pages | Indice du projet et indice de chaque page | ◐ | C | pas de champ calculé « indice le plus haut » au cartouche |
| E-19-030 | Zones de travail définies et révisions | Absent | ❌ | C | voir E-01-140 |
| E-19-035 | Retrouver un changement par le texte de sa marque | Absent | ❌ | C | marque non cherchable par Ctrl+K |
| E-19-036 | Marques de suppression | Nuage à l'emplacement d'un objet supprimé | ◐ | C | zone de l'objet supprimé nuagée ; pas d'objet « marque de suppression » nommé |
| E-19-037 | Modifier, déplacer, retirer une marque de suppression | Absent | ❌ | C | nuages calculés, non éditables |
| E-19-038 | Liste des pages supprimées | Absent | ❌ | C | non trouvé dans `db/revisions_pages.py` |
| E-19-039 | Effacer les données de révision (suivi) | Nuages effacés d'office au passage à l'indice suivant | ◐ | C | pas d'effacement sur commande |
| E-19-040 | Effacer les données de comparaison | Comparaison non stockée | ◐ | C | pas de marques de comparaison écrites dans le projet |
| E-19-043 | Schémas de comparaison (propriétés comparées par catégorie) | Absent | ❌ | C | toutes les propriétés sont comparées |
| E-19-045 | Correspondance des repères de structure renommés | Absent | ❌ | C | un renommage de structure apparaît en suppression + ajout |
| E-19-046 | Réglages du suivi des modifications | Affichage des nuages par projet | ◐ | C | pas de texte de filigrane ni de format de marque |
| E-19-047 | Réglages de la comparaison de propriétés | Absent | ❌ | C | — |
| E-19-048 | Aspect graphique des marques (ajouté, changé, supprimé) | Nuage unique | ◐ | C | pas de style par sorte de changement |
| E-19-050 | Élément compteur (chiffres, lettres, remplissage) | Compteurs numériques seulement | ◐ | B | `Indices.lire` n'accepte que `[0-9]+` : pas d'indice alphabétique (A, B, C), courant sur les cartouches |
| E-19-053 | Description de la modification de chaque page | Absent | ❌ | B | voir E-19-027 |
| E-19-054 | Modifier les données de révision | Vérifié et validé modifiables ; description de page absente | ◐ | C | `tableau page verification` ; pas d'édition de la description d'une révision figée relevée |
| E-19-056 | Fenêtre de correspondance des structures | Absent | ❌ | C | suit E-19-045 |
| E-19-058 | Objet marque de suppression et ses propriétés | Absent | ❌ | C | suit E-19-036 |
| E-19-066 | Fenêtres de modification des marques et de choix d'indice | Absent | ❌ | C | — |

## Présent et conforme (✅)

- E-19-011 : Textes de commentaire traduisibles (`ObjetGraphique.textes`, traduction des textes libres (inventaire § 11))
- E-19-021 : Ce qui compte comme changement (`db/nuages.py`, zones des instantanés)
- E-19-026 : Créer une révision (`tableau revision creer`, Projet › Révisions…)
- E-19-029 : Terminer le projet (`tableau revision figer`, droit `revision.figer`)
- E-19-031 : Lever la protection en écriture (`Revision.instantane` ; le projet reste modifiable, la révision figée ne bouge plus)
- E-19-032 : Projets de référence (`revision comparer`, guide `14-revisions-et-travail-a-plusieurs.md`)
- E-19-033 : Sortes de marques de révision (`db/nuages.py`)
- E-19-034 : Montrer ou cacher les marques (`Projet.nuages_revision`)
- E-19-041 : Rétablir des marques effacées (`db/nuages.py` : rien n'est perdu, les nuages se déduisent des instantanés)
- E-19-042 : Comparer les propriétés de deux projets (`tableau revision comparer`, rapport en page `comparaison`)
- E-19-044 : Identification par propriétés (pas par ID interne) (`comparer`, `db/instantane.py`)
- E-19-049 : Schéma de numérotation de l'indice de révision (`RegleRevision`, `standard/revision.py`)
- E-19-051 : Élément séparateur (`RegleRevision.format`)
- E-19-052 : Fenêtre « Créer une révision » (`POST …/revisions`, fenêtre des révisions)
- E-19-055 : Vue d'ensemble des révisions en sortie (collection `revisions_pages`, source `projet`)
- E-19-057 : Résultats de la comparaison (Outils › Comparer des révisions…)
- E-19-059 : Approbation d'une révision (`revision verifier|valider`, `revision.visas`)
- E-19-065 : Propriétés porteuses des données de révision (`valeurs_cartouche`, `schemas/rendu.py`)
- E-19-068 : Emplacement des commandes de révision (guide `14-revisions-et-travail-a-plusieurs.md`)

## Hors cible (—)

- E-19-012 : Objet commentaire (API) (API .NET d'EPLAN)
- E-19-015 : Espace de noms des comparaisons (API) (API .NET d'EPLAN ; équivalent `GET …/comparaison`)
- E-19-016 : Objet comparaison (API) (API .NET d'EPLAN)
- E-19-017 : Entrée de comparaison (API) (API .NET d'EPLAN ; tableau donne nature, objet, propriété)
- E-19-018 : Détail de comparaison (API) (API .NET d'EPLAN ; tableau donne valeur avant et après)
- E-19-019 : Sortes de changement (ajouté, supprimé, modifié) (énumération de l'API .NET ; équivalent `NATURES`, `db/instantane.py`)
- E-19-022 : Types de fichiers de projet (elk, ell, elr, elt) (formats de fichiers propres à EPLAN)
- E-19-067 : Marques parasites dans les vieux projets (défaut de migration propre à EPLAN)
- E-19-060 : Service de révision (API) (API .NET d'EPLAN)
- E-19-061 : Choix des données de comparaison à effacer (API) (API .NET d'EPLAN)
- E-19-062 : Information de changement (date, auteur) (API) (API .NET d'EPLAN ; équivalent `Trace`, `db/base.py`)
- E-19-063 : Synchroniser types de représentation et articles (API) (API .NET d'EPLAN ; rien à synchroniser dans le modèle de tableau)
- E-19-064 : Action « synchronize » (API) (API .NET d'EPLAN)
