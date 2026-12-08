# Grille d'écarts EPLAN Electric P8 face à tableau (2026-12-08)

Construite d'après la référence EPLAN publiée par le projet OpenECraft (fork Wildness7471, branche `docs/eplan-reference`, MIT/Apache-2.0, rédigée sans copie à partir d'eplan.help 2027). Un fichier par domaine ; les ID `E-<fichier>-<n>` sont ceux de la référence.

État : ✅ conforme, ◐ partiel, ❌ absent, — hors cible. Priorité : A (bloquant au quotidien), B (utile), C (rare ou confort).

Écarts A (8 décembre) :

| Lot | ID | Sujet |
|---|---|---|
| Pages | E-02-005, 023, 025, 026 | propriétés de page modifiables, renumérotation, copie de pages, menu de l'arborescence |
| Pose d'abord ✅ | E-04-001, 076, E-05-011, 012, E-25-032 | poser un symbole crée l'appareil, pose en série, centre d'insertion (fait : `depot_pose`) |
| Propriétés ✅ | E-11-055, 082, 089 | propriétés affichées près du symbole, rechercher et remplacer dans le projet (fait : `db/recherche.py`, onglet Résultats, Ctrl+F / Ctrl+H) |
| Dégagements ✅ | E-16-009, 109 | dégagements de montage dessinés et contrôlés (fait le 08/12) |
| Articles ✅ | E-13-146 | gestion des articles hors `atelier.yaml` (surcharges et masques dans `atelier.yaml`) |

Domaines non traités : 17 fluide, 18 préplanification, 20 collaboration, 23 interface, 24 automatisation, 27 Harness/Cable proD, 28 EEC.
