# Écarts EPLAN ↔ tableau : fabrication (26-manufacturing)

D'après la référence EPLAN d'OpenECraft, fork Wildness7471, branche docs/eplan-reference, MIT/Apache-2.0 ; sources eplan.help 2027. Relevé de tableau le 2026-12-08.

Vérifié par lecture du code et de la doc (aucun test lancé). Abréviations : `US` = `src/tableau/exports/usinage.py`, `MA` = `src/tableau/exports/machines.py`, `DR` = `src/tableau/db/depot_routage.py`, `inv. § 12` = `docs/architecture/inventaire-eplan.md` § 12, `guide 10` = `docs/guide/10-implantation-3d-fabrication.md`. Les formats Rittal Perforex et Steinhauer `.CNC` sont classés « — » : non publiés, écartés par décision (`docs/architecture/restes.md` (c)) ; le G-code ISO, le DXF et le post-processeur `gabarit` en tiennent lieu. Eplan Smart Production est une application web d'EPLAN (service en ligne sous licence) : « — » ligne à ligne.

## Comptes

| Lignes | ✅ | ◐ | ❌ | — | ? | Prio A | Prio B | Prio C |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 96 | 18 | 18 | 9 | 50 | 1 | 0 | 1 | 26 |

Priorités données aux seules lignes ◐ et ❌. A : rencontré chaque semaine en schéma ou en armoire, son absence bloque ou gêne nettement ; B : utile, moins fréquent ; C : rare, avancé ou confort.

## Écarts (◐, ❌, ?)

| ID | Capacité EPLAN (courte) | tableau | État | Prio | Où / ce qui manque |
|---|---|---|---|---|---|
| E-26-001 | Sorties d'usinage : gabarit PDF 1:1, NC, DXF | plan de perçage SVG en mm (imprimable 1:1), PDF du rapport, G-code, DXF, CSV, gabarit de lignes | ◐ | C | `US` `plan_svg`, `MA` ; manque : PDF 1:1 dédié (voir E-26-010) ; formats Rittal/Steinhauer hors cible |
| E-26-002 | Message final d'un export | la CLI écrit les fichiers | ? |  | non vérifié : pas de récapitulatif format/schéma/chemin repéré dans `cli_projets.py` |
| E-26-003 | Export depuis une sélection | par page (lieu de montage) et `--piece` | ◐ | C | `tableau implantation usinages … --piece` ; manque : sélection d'objets quelconques |
| E-26-004 | Pertinence NC portée par la surface | usinages calculés sur plaque, porte, parois | ◐ | C | `db/depot_usinage.py` ; manque : drapeau « usinage » par placement |
| E-26-006 | Taille de champ des surfaces NC | pièce à ses dimensions | ◐ | C | manque : taille de champ réglable |
| E-26-009 | Position zéro des articles de longueur variable | fixations réparties depuis les deux bouts (`bout`, `pas`, `repartition`) | ◐ | C | guide 10 « Usinages » ; manque : choix du bout de référence par projet |
| E-26-011 | Réglages du gabarit : marges et nom de fichier | marges calculées, nom de fichier à champs (machines) | ◐ | C | `US`, `MA` `_nom_fichier` ; manque : marges réglables |
| E-26-012 | Lettres de cote du gabarit | absent | ❌ | C | cotes ordonnées numérotées seulement |
| E-26-018 | Choix d'outil quand aucun ne convient | foret exact, sinon plus grande fraise qui passe ; sans outil signalé | ◐ | C | `MA` `_fraise`, contrôle `implantation.usinage_outil` ; manque : option foret plus petit/plus grand, seuil de fraisage |
| E-26-019 | Ponts de maintien (fins) des grands rectangles fraisés | absent | ❌ | C | aucun pont de maintien dans le G-code |
| E-26-022 | Enregistrement NC d'un contour | contours libres fraisés au centre de l'outil | ◐ | C | `MA` `decaler_contour` ; manque : point de départ, approche |
| E-26-030 | Onglet général DXF (version, page de codes) | R2000 fixe, mm | ◐ | C | `US` docstring ; manque : choix de version et de page de codes |
| E-26-031 | Onglet articles DXF (champs, calques, couleurs) | calques et couleurs fixes | ◐ | C | `US` `COULEURS_DXF` ; manque : noms et couleurs réglables, champs dessinés |
| E-26-032 | DXF : trous et taraudages (centre, texte du diamètre) | cercles sur leur calque ; réglages `dxf` de la machine (lot V7-2) : point au centre, texte du diamètre avec préfixe, taraudage au trou de noyau DIN 13-1 ou au nominal | ✅ | C | `MA` `diametre_noyau`, `US` `piece_en_dxf` ; écart assumé : pas de bascule trou / contour au-delà d'un diamètre, calques fixes (voir E-26-031) |
| E-26-035 | Onglet vue d'une vue de perçage | plan par pièce | ◐ | C | manque : nom, description multilingue, choix de vue |
| E-26-036 | Vues de perçage d'un projet | plan par pièce dans les rapports (`dessin: plan_percage`) | ◐ | C | manque : arborescence des vues de perçage |
| E-26-039 | Machines de confection de fils prises en charge | liste de fils générale et machines de fils au standard (CSV configurable ; Rittal WT par modèle d'import) | ◐ | B | `exports/confection.py` ; **reportée** : formats propres Komax, Schleuniger, CadCabel, Metzner, Steinhauer PWA non publiés (même cas que Perforex et Steinhauer `.CNC`, `restes.md` (c)) — décision à prendre : les classer « — » |
| E-26-042 | Exporter les fils : préalables et déroulé | export du rapport de fils routés | ◐ | C | lié à E-26-041 |
| E-26-043 | Dialogue d'export d'une machine de fils | choix de la machine (Fichier › Exporter › Fils pour une machine de confection…), filtre de structure en CLI et API | ◐ | C | manque : langue, dossier de sortie et sélection de connexions dans le dialogue |
| E-26-044 | Numéros de faisceau triés comme texte | pas de faisceaux | ❌ | C | lié à E-16-158 |
| E-26-045 | Liste des fils retirés | absent | ❌ | C | aucune liste des fils exportés puis supprimés |
| E-26-047 | Onglet général Komax Zeta | absent | ❌ | C | lié à E-26-041 |
| E-26-049 | Correspondance des traitements d'extrémité | embout par section au standard | ◐ | C | `DR` `embout()` ; manque : correspondance vers une commande machine |
| E-26-050 | Table de commandes machine | absent | ❌ | C | lié à E-26-041 |
| E-26-051 | Table de traitements Komax | absent | ❌ | C | lié à E-26-041 |
| E-26-052 | Table des conducteurs Komax | absent | ❌ | C | lié à E-26-041 |
| E-26-053 | Données de fils CadCabel | absent | ❌ | C | lié à E-26-041 |
| E-26-055 | Traitement d'extrémité tiré du modèle de points (2027) | embout par section au standard | ◐ | C | manque : par point de raccordement de l'article |
| E-26-056 | Action ExportProductionWiring | export du rapport de fils par la CLI (`tableau exporter`) | ◐ | C | lié à E-26-041 |

## Présent et conforme (✅)

- E-26-005 : Champ d'usinage NC (`US`, `Piece`)
- E-26-013 : Schémas des exports d'usinage (inv. § 12 « suite (machines) »)
- E-26-014 : Exceptions de perçage par machine (inv. § 12 « suite (routage) »)
- E-26-015 : Table des exceptions de perçage (`standard/schema.py`)
- E-26-016 : Outils d'une fraiseuse (`standard/schema.py` l. 404, inv. § 12)
- E-26-029 : Export DXF NC (`US` `exporter_dxf`)
- E-26-033 : DXF : contours de fraisage (`US` ; nom de calque fixe)
- E-26-034 : Vue de perçage 2D (inv. § 12 « finitions »)
- E-26-037 : Légende des découpes (`US` `exporter_csv`, `exports/sources.py`)
- E-26-038 : Action ExportNCData (inv. § 12)
- E-26-040 : Liste de fils générale (neutre, configurable) (`DR` `lignes_fils`, `exports/sources.py`, `api.py` l. 444)
- E-26-010 : Export du gabarit de perçage PDF 1:1 (lot B14 : `US` `gabarit_pdf`, une page par pièce à la taille du plan ; `GET /pages/{id}/usinages.pdf`, `--pdf`, bouton « Gabarit PDF 1:1 »)
- E-26-041 : Configurer une machine de fils (lot B14 : `routage.machines_fils` du standard, `MachineFils` ; `exports/confection.py`, `GET /projets/{id}/fils_machine`, `tableau implantation fils-machine`, Fichier › Exporter)
- E-26-046 : Onglet général d'une machine de fils (lot B14 : nom de fichier à champs, extension, encodage `utf-8`/`cp1252`/`ascii`, séparateur, fin de ligne)
- E-26-048 : Limites de chaque machine (lot B14 : `longueur_min` — fil plus court écrit à la longueur minimale —, `longueur_max`, `section_min`, `section_max` — hors limites : non écrit, `implantation.fil_machine` ; défauts de la liste générale d'EPLAN)
- E-26-054 : Repérage des fils, trois textes (lot B14 : `routage.reperes` et `reperes` d'une machine, bout source, bout cible, milieu, gabarits à champs ; colonnes `repere_de`, `repere_vers`, `repere_milieu` de la liste des fils routés ; impression directe Komax et gaines de repérage non modélisées)
- E-26-007 : Contrôle de montage : placement sans gabarit de perçage (lot V6-2 : `implantation.usinage_sans_gabarit`, information, vérifiable en ligne : appareil posé hors rail à même une pièce usinée — plaque, porte — dont l'article n'a pas de gabarit de perçage)

## Hors cible (—)

- E-26-008 : Limites de taille des contours fraisés (Steinhauer, Perforex) (propre aux machines Rittal/Steinhauer)
- E-26-017 : Outils du laser Perforex LC (machine Rittal à format fermé)
- E-26-020 : Reprise des ponts (Perforex BC) (machine Rittal à format fermé)
- E-26-021 : Ponts sur le Perforex LC (machine Rittal à format fermé)
- E-26-023 : Dialogue d'export Perforex BC / Secarex (format non publié (`restes.md` (c)))
- E-26-024 : Réglages généraux Perforex BC (idem)
- E-26-025 : Champs de données Perforex (idem)
- E-26-026 : Réglages Perforex LC / Secarex (idem)
- E-26-027 : Export NC Steinhauer (format `.CNC` non publié (`restes.md` (c)))
- E-26-028 : Réglages Steinhauer (séparateur décimal, noms) (idem ; réglages équivalents dans `MA`)
- E-26-057 : Interface Rittal RiPanel Processing Center (interface propriétaire Rittal ; `exports/aml.py` = configuration automate)
- E-26-058 : Déroulé de l'export RiPanel (idem)
- E-26-059 : Réglages de l'interface RiPanel (idem)
- E-26-060 : Action XAMlExportProductionData2RASCenterAction (idem)
- E-26-061 : Action XAMlExportProductionData2SmartMountingAction (idem (page source en 404))
- E-26-062 : Fichier d'export Smart Production (EPDZ) (format d'un service en ligne EPLAN)
- E-26-063 : Lancer l'export Smart Production (idem)
- E-26-064 : Dialogue d'export Smart Production (idem)
- E-26-065 : Smart Production : but et tableau de bord (application web EPLAN sous licence ; besoin voisin dans tableau : visionneuse 3D et liste des fils routés)
- E-26-066 : Smart Production : deux rôles (application web EPLAN sous licence ; besoin voisin dans tableau : visionneuse 3D et liste des fils routés)
- E-26-067 : Smart Production : écran et réglages (application web EPLAN sous licence ; besoin voisin dans tableau : visionneuse 3D et liste des fils routés)
- E-26-068 : Smart Production : réglages du déroulé (application web EPLAN sous licence ; besoin voisin dans tableau : visionneuse 3D et liste des fils routés)
- E-26-069 : Smart Production : état des objets (application web EPLAN sous licence ; besoin voisin dans tableau : visionneuse 3D et liste des fils routés)
- E-26-070 : Smart Production : étape rails et goulottes (application web EPLAN sous licence ; besoin voisin dans tableau : visionneuse 3D et liste des fils routés)
- E-26-071 : Smart Production : étape appareils (application web EPLAN sous licence ; besoin voisin dans tableau : visionneuse 3D et liste des fils routés)
- E-26-072 : Smart Production : étape connexions (application web EPLAN sous licence ; besoin voisin dans tableau : visionneuse 3D et liste des fils routés)
- E-26-073 : Smart Production : verrouiller une connexion (application web EPLAN sous licence ; besoin voisin dans tableau : visionneuse 3D et liste des fils routés)
- E-26-074 : Smart Production : imprimer un repère de fil (application web EPLAN sous licence ; besoin voisin dans tableau : visionneuse 3D et liste des fils routés)
- E-26-075 : Smart Production : modifier une connexion (application web EPLAN sous licence ; besoin voisin dans tableau : visionneuse 3D et liste des fils routés)
- E-26-076 : Smart Production : couleurs des chaînes (application web EPLAN sous licence ; besoin voisin dans tableau : visionneuse 3D et liste des fils routés)
- E-26-077 : Smart Production : étape contrôle (application web EPLAN sous licence ; besoin voisin dans tableau : visionneuse 3D et liste des fils routés)
- E-26-078 : Smart Production : étape modifications (application web EPLAN sous licence ; besoin voisin dans tableau : visionneuse 3D et liste des fils routés)
- E-26-079 : Smart Production : lecteur de code-barres (application web EPLAN sous licence ; besoin voisin dans tableau : visionneuse 3D et liste des fils routés)
- E-26-080 : Smart Production : instructions (application web EPLAN sous licence ; besoin voisin dans tableau : visionneuse 3D et liste des fils routés)
- E-26-081 : Smart Production : annotations (application web EPLAN sous licence ; besoin voisin dans tableau : visionneuse 3D et liste des fils routés)
- E-26-082 : Smart Production : vue 3D de l'ordre (application web EPLAN sous licence ; besoin voisin dans tableau : visionneuse 3D et liste des fils routés)
- E-26-083 : Smart Production : angle de vue (application web EPLAN sous licence ; besoin voisin dans tableau : visionneuse 3D et liste des fils routés)
- E-26-084 : Smart Production : transparence, plein écran, zoom (application web EPLAN sous licence ; besoin voisin dans tableau : visionneuse 3D et liste des fils routés)
- E-26-085 : Smart Production : fils sombres en rouge (application web EPLAN sous licence ; besoin voisin dans tableau : visionneuse 3D et liste des fils routés)
- E-26-086 : Smart Production : plan de coupe (application web EPLAN sous licence ; besoin voisin dans tableau : visionneuse 3D et liste des fils routés)
- E-26-087 : Smart Production : ordres (application web EPLAN sous licence ; besoin voisin dans tableau : visionneuse 3D et liste des fils routés)
- E-26-088 : Smart Production : créer un ordre (application web EPLAN sous licence ; besoin voisin dans tableau : visionneuse 3D et liste des fils routés)
- E-26-089 : Smart Production : mettre à jour un ordre (application web EPLAN sous licence ; besoin voisin dans tableau : visionneuse 3D et liste des fils routés)
- E-26-090 : Smart Production : suivi (application web EPLAN sous licence ; besoin voisin dans tableau : visionneuse 3D et liste des fils routés)
- E-26-091 : Smart Production : réglages administrateur du déroulé (application web EPLAN sous licence ; besoin voisin dans tableau : visionneuse 3D et liste des fils routés)
- E-26-092 : Smart Production : postes de travail (application web EPLAN sous licence ; besoin voisin dans tableau : visionneuse 3D et liste des fils routés)
- E-26-093 : Smart Production : schémas de colonnes et de boutons (application web EPLAN sous licence ; besoin voisin dans tableau : visionneuse 3D et liste des fils routés)
- E-26-094 : Smart Production : réglages administrateur (application web EPLAN sous licence ; besoin voisin dans tableau : visionneuse 3D et liste des fils routés)
- E-26-095 : Smart Production : interface Rittal Wire Terminal (application web EPLAN sous licence ; besoin voisin dans tableau : visionneuse 3D et liste des fils routés)
- E-26-096 : Smart Production : API REST (application web EPLAN sous licence ; besoin voisin dans tableau : visionneuse 3D et liste des fils routés)

## Notes

Aucun écart de priorité A : l'usinage (machines au standard, G-code, DXF, gabarit, exceptions de perçage, outils) est fait ; les manques sont des réglages fins (DXF, ponts de maintien) et, côté fils, les faisceaux et les formats propres des machines de confection (Komax, Schleuniger, CadCabel). Lot B14 (2026-12-08) : gabarit de perçage PDF 1:1, machines de fils au standard (CSV configurable, limites), textes de repérage par bout ; E-26-039 reportée (formats non publiés). Une suite possible et libre de Smart Production serait un mode « atelier » de l'éditeur (cocher appareils et fils posés sur la vue 3D) : idée, pas un écart.
