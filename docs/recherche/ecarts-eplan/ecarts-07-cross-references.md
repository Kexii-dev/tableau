# Écarts EPLAN : renvois croisés (07)

D'après la référence EPLAN d'OpenECraft, fork Wildness7471, branche docs/eplan-reference, MIT/Apache-2.0 ; sources eplan.help 2027. État de tableau relevé le 2026-12-08 dans le code (`src/tableau`) et la documentation (`docs/`), sans lancer de test ni de serveur.

Légende : ✅ présent et conforme ; ◐ partiel ; ❌ absent ; — hors cible ; ? non vérifié. Priorité (◐ et ❌ seulement) : A = rencontré chaque semaine en schéma ou en armoire, son absence bloque ou gêne nettement ; B = utile, moins fréquent ; C = rare, avancé ou confort.

## Comptes

| ✅ | ◐ | ❌ | — | ? | Total | A | B | C |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 15 | 15 | 8 | 11 | 2 | 51 | 0 | 2 | 21 |

## Écarts et points non vérifiés

| ID | Capacité EPLAN (courte) | tableau | État | Prio | Où / ce qui manque |
|---|---|---|---|---|---|
| E-07-005 | Composant hors du cadre : pas de colonne | Colonne ramenée à la plus proche | ◐ | C | `Cadre.colonne` borne l'indice (`schemas/geometrie.py`) au lieu d'omettre la colonne |
| E-07-008 | Ordre par désignation de point (numériques d'abord) | Ordre de tri non relevé | ? | - | tri des renvois non retrouvé dans `db/depot_schemas.py` lors de cette lecture ; à tester sur un appareil à contacts `13` et `A1` |
| E-07-011 | Seulement le premier renvoi par type de représentation | Toujours la liste complète | ❌ | C | pas de réglage |
| E-07-017 | Renvoi en étoile (une source, les autres pointent vers elle) | Chaque interruption liste toutes les autres | ◐ | B | `renvois_interruption` (`db/depot_schemas.py` l. 1814) : pas de source désignée, pas de mode étoile |
| E-07-018 | Renvoi en chaîne (1→2, 3→4…) | Même calcul « tous vers tous » | ◐ | B | pas de mode chaîne ; sur un potentiel traversant beaucoup de pages, la liste s'allonge |
| E-07-019 | Réglages d'affichage des interruptions (ligne, colonne, nombre) | Renvois posés côte à côte | ◐ | C | `_renvois_cote_a_cote`, `schemas/rendu.py` ; pas de matrice réglable |
| E-07-025 | Renvoi vers la liste des repères | Absent | ❌ | C | pas de renvoi imprimé vers une page de rapport |
| E-07-026 | Renvois avec la plaque de montage (implantation) | Navigation seulement | ◐ | C | « Aller à » schéma ↔ implantation (guide `10-implantation-3d-fabrication.md`) ; pas de renvoi imprimé sur les pages |
| E-07-027 | Renvoi manuel (texte libre) | Absent | ❌ | C | pas de propriété « renvoi manuel » |
| E-07-029 | Renvois externes (sous-projets) | Pas de sous-projets | ❌ | C | suit E-01-150 (sous-projets absents) |
| E-07-031 | Disposition et séparateurs des renvois | Séparateurs par la syntaxe du standard | ◐ | C | `syntaxe_renvoi` (`standard/schema.py`) ; pas de disposition en matrice ni par colonne |
| E-07-032 | Préfixe par sorte de renvoi (type de page cible) | Absent | ❌ | C | pas de marque distincte pour un renvoi vers une vue d'ensemble ou un unifilaire |
| E-07-033 | Structure complète dans le renvoi | Structure ajoutée si elle diffère de la page | ◐ | C | `renvoi` (`db/depot_schemas.py` l. 1653) ; pas d'option « toujours la structure complète » |
| E-07-034 | Règles d'abréviation (repère, même page) | Structure omise si identique | ◐ | C | pas d'option sur le repère ni sur la page identique |
| E-07-035 | Autres options (parenthèses GOST, inversion ligne/colonne) | Parenthèses possibles par la syntaxe | ◐ | C | `syntaxe_renvoi` admet `({folio}.{colonne})` ; pas d'inversion ni de suppression du séparateur de document |
| E-07-036 | Quel type de représentation renvoie à quel autre | Règles fixes du noyau | ◐ | C | pas de table de réglage |
| E-07-037 | Réglages de l'image des contacts par projet et par appareil | Forme donnée par le symbole de la bobine | ◐ | C | dessin `image_contacts` du symbole (`bibliotheque/schema.py`) ; pas de réglage projet ni appareil |
| E-07-038 | Image des contacts ou liste de renvois, par appareil | Image des contacts | ◐ | C | pas de choix par appareil ni d'alignement « dans le chemin » |
| E-07-039 | Ordre de tri dans l'image des contacts | Ordre non relevé | ? | - | non vérifié dans le code lors de cette lecture |
| E-07-040 | Tableau de l'image des contacts (en-têtes NO/NF, taille) | Absent | ❌ | C | pas de forme tabulaire réglable |
| E-07-041 | Options de l'image (propre renvoi, image symbolique, vertical) | Image symbolique faite | ◐ | C | `image_contacts` des symboles ; autres options absentes |
| E-07-042 | Position de l'image d'un composant (décalages X, Y) | Sous la bobine, fixe | ◐ | C | pas de décalage réglable |
| E-07-043 | Image des contacts tirée d'un formulaire | Absent | ❌ | C | — |
| E-07-049 | Textes de fonction identiques remplacés dans les rapports | Absent | ❌ | C | formulaires de rapport sans caractère de remplacement |
| E-07-050 | Nom d'interface de bus dans les informations de cible | Interfaces de bus faites | ◐ | C | « Busschnittstelle: Name » existe (inventaire § 4) ; affichage dans les cibles non vérifié |

## Présent et conforme (✅)

- E-07-001 : Quatre sortes de renvois (appareil, image des contacts, paire, interruption) (`calculer_schema`, `db/depot_schemas.py` ; guide `08-renvois-croises.md`)
- E-07-002 : Éléments d'un même appareil = même repère et même définition (modèle appareil → fonctions (`db/projets.py`))
- E-07-003 : Renvois tenus à jour en continu (`calculer_schema` à chaque affichage et export)
- E-07-004 : Propriété « affichage des renvois » (automatique, jamais, toujours) (`affichage_renvois`, touche Q, `tableau symbole renvois`)
- E-07-006 : Affichage selon le cadre et les réglages (`syntaxe_renvoi`, `sens_report` du gabarit de cartouche)
- E-07-007 : Fonction principale et auxiliaires se renvoient (image des contacts sous la bobine, renvoi au contact (guide 08))
- E-07-009 : Renvoi créé en donnant le même repère (`repere_affiche`, `PATCH /placements/{id}`)
- E-07-010 : Renvois entre multipolaire et unifilaire (`_renvois_unifilaire`, `db/depot_schemas.py`)
- E-07-012 : Renvoi de paire (`type_representation` paire, touche V)
- E-07-013 : Effet du renvoi de paire sur les renvois principaux (inventaire § 4)
- E-07-014 : Paire impossible entre types de pages : vues d'ensemble (`appareil vue-ensemble`, page `vue_ensemble`)
- E-07-016 : Interruptions de même nom se renvoient (`Interruption.cle`, `db/schemas.py`)
- E-07-024 : Renvois automate (vue d'ensemble ↔ schéma) (vue d'ensemble automate, inventaire § 4)
- E-07-030 : Composition d'un renvoi (repère, page, colonne/ligne) (`renvoi`, `Reperage.renvoi`, structure ajoutée quand elle diffère)
- E-07-045 : Grille du cadre, base des renvois (gabarit de cartouche, `schemas/geometrie.py`)

## Hors cible (—)

- E-07-015 : Types de représentation supplémentaires (fluide, P&I) (fluide et EPLAN Preplanning hors périmètre de tableau)
- E-07-020 : Propriétés d'interruption (API) (API .NET d'EPLAN)
- E-07-021 : Classe `InterruptionPoint` (API) (API .NET d'EPLAN)
- E-07-022 : Filtre d'interruptions (API) (API .NET d'EPLAN)
- E-07-023 : Base de vérification des interruptions (API) (API .NET d'EPLAN ; le contrôle d'interruption seule existe)
- E-07-028 : Renvois multipolaire ↔ fluide ↔ P&I (fluide et P&I hors périmètre)
- E-07-044 : Classe `ContactImage` (API) (API .NET d'EPLAN)
- E-07-046 : Compatibilité : reprise des désignations de points (compatibilité avec d'anciennes versions d'EPLAN)
- E-07-047 : Compatibilité : réglage « Superior » hors norme (compatibilité avec d'anciennes versions d'EPLAN)
- E-07-048 : Compatibilité : bornes en fonction principale (compatibilité avec d'anciennes versions d'EPLAN)
- E-07-051 : Bornes réparties dans les données de faisceau (Harness proD, hors périmètre)
