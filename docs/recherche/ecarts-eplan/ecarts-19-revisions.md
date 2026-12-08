# Écarts EPLAN : révisions et commentaires (19)

D'après la référence EPLAN d'OpenECraft, fork Wildness7471, branche docs/eplan-reference, MIT/Apache-2.0 ; sources eplan.help 2027. État de tableau relevé le 2026-12-08 dans le code (mis à jour après le lot B3 du 08/12) (`src/tableau`) et la documentation (`docs/`), sans lancer de test ni de serveur.

Légende : ✅ présent et conforme ; ◐ partiel ; ❌ absent ; — hors cible ; ? non vérifié. Priorité (◐ et ❌ seulement) : A = rencontré chaque semaine en schéma ou en armoire, son absence bloque ou gêne nettement ; B = utile, moins fréquent ; C = rare, avancé ou confort.

## Comptes

| ✅ | ◐ | ❌ | — | ? | Total | A | B | C |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 32 | 10 | 13 | 13 | 0 | 68 | 0 | 1 | 22 |

## Écarts et points non vérifiés

| ID | Capacité EPLAN (courte) | tableau | État | Prio | Où / ce qui manque |
|---|---|---|---|---|---|
| E-19-004 | Commentaires non placés | Absent | ❌ | C | — |
| E-19-007 | Historique des modifications d'un commentaire | Journal général des écritures | ◐ | C | `db/journal.py` trace chaque écriture ; pas de vue par commentaire |
| E-19-008 | Commentaire dessiné en nuage | Nuages réservés aux révisions | ◐ | C | `db/nuages.py` ; pas de style de trait « nuage » pour le dessin libre |
| E-19-010 | Calques des commentaires (affichés, imprimés) | Pas de calques | ❌ | C | voir E-02-097 |
| E-19-020 | Deux méthodes : suivi des modifications et comparaison de propriétés | Instantané figé + écart à l'état courant ; comparaison de révisions ou de projets | ◐ | B | pas de journal de révision dédié ni de « projet de révision » ; l'écart est recalculé à partir des instantanés. **Reportée** (lot B3) : un projet de révision séparé est une décision de conception (tableau fige des instantanés du projet lui-même, la comparaison les relit) et dépasse le lot |
| E-19-023 | Pages en brouillon avec filigrane | Marque de modification et nuages, sans filigrane | ◐ | C | `page.modification`, `page.modifiee` du cartouche ; pas de filigrane |
| E-19-025 | Garder ou non les données de révision à la copie de pages ou de macros | Absent | ❌ | C | — |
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
| E-19-056 | Fenêtre de correspondance des structures | Absent | ❌ | C | suit E-19-045 |
| E-19-058 | Objet marque de suppression et ses propriétés | Absent | ❌ | C | suit E-19-036 |
| E-19-066 | Fenêtres de modification des marques et de choix d'indice | Absent | ❌ | C | — |

## Présent et conforme (✅)

- E-19-001 : Commentaires posés sur les pages (texte, rectangle, polygone) (`tableau.db.commentaires`, table `commentaire`, Insertion › Commentaire ; lot B3)
- E-19-002 : Annotation par un relecteur sans licence (PDF) (export PDF marqué page par page, `tableau commentaire importer`, Outils › Commentaires › Commentaires d'un PDF relu… ; lot B3)
- E-19-003 : Navigateur des commentaires (Outils › Commentaires › Commentaires… : liste filtrée par état, saut à la page, propriétés, menu contextuel ; lot B3)
- E-19-005 : Propriétés d'un commentaire (auteur, dates, statut) (auteur, `cree_le`, `modifie_le`, texte, état, réponses ; fenêtre des propriétés ; lot B3)
- E-19-006 : États de relecture (accepté, rejeté, terminé…) (les six d'EPLAN, `STATUTS_COMMENTAIRE` ; repris des états de relecture d'Acrobat à l'import ; lot B3)
- E-19-009 : Supprimer des commentaires (un à un, ou d'un coup par projet, page, état, origine : `DELETE /projets/{id}/commentaires`, `commentaire supprimer --tous` ; lot B3)
- E-19-013 : Import des commentaires d'un PDF (`importer_pdf` : notes, zones de texte, formes, surlignages, polygones, réponses `/IRT`, états ; ajouter ou remplacer ; lot B3)
- E-19-014 : Le PDF porte la relecture (`/PieceInfo /Tableau` sur chaque page exportée ; retour par l'import des annotations ; lot B3)
- E-19-024 : Données de révision par page, projet, zone (projet : indice, date, description ; page : indice, description et motif de la modification, `RevisionPage.description`, `motif`, migration 0062 ; zone de travail : voir E-19-030 ; lot B3)
- E-19-027 : Terminer des pages (indice, description, motif par page) (au figeage : indice de chaque page modifiée, motif commun et description par page (`pages` de l'API) ; tableau fige les pages modifiées avec la révision du projet, sans sélection de pages ; lot B3)
- E-19-050 : Élément compteur (chiffres, lettres, remplissage) (`lettres_majeur`, `lettres_mineur` de `RegleRevision` : compteur alphanumérique comme les colonnes d'un tableur ; remplissage `{majeur:02}` ; format `{majeur}` seul : A, B, C ; lot B3)
- E-19-053 : Description de la modification de chaque page (`tableau revision decrire`, `PATCH /revisions/{id}/pages/{page}`, bouton « Description de la modification… » ; lot B3)
- E-19-054 : Modifier les données de révision (description et motif de chaque page révisée modifiables après le figeage, l'indice figé ; vérifié et validé ; lot B3)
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
