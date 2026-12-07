# Inspiration : Cable Pilot (cablepilot.com), lu le 2026-11-09

> Homonyme : `github.com/mojeee/cablepilot` est un autre produit, une CAO électrique d'armoires. Voir [panorama-open-source.md](panorama-open-source.md).

Ce document cherche des idées à reprendre, pas un produit à copier. Toutes les informations viennent des pages marketing et du blog du site : elles ne sont pas vérifiées sur le produit.

## Ce que c'est

Cable Pilot est un SaaS de SLAM Logic, une entreprise allemande. Il sert à **suivre l'installation** des câbles et des équipements, surtout en chantier naval, mais aussi dans l'industrie et le bâtiment.

**Ce n'est pas un outil de conception.** Il importe les listes de câbles produites par la CAO, puis suit le travail sur le terrain : tirage, raccordement, test et contrôle. Le terrain met à jour les données avec un smartphone et des QR codes.

On est donc plus près d'un **module de suivi de fabrication** que de la conception. Plusieurs idées valent quand même pour la sortie de tableau vers l'atelier.

## Concepts relevés

| Concept | Ce qu'en dit le site |
|---|---|
| Hiérarchie de lieux | navire → zone → pont → compartiment ; filtres et statistiques à chaque niveau |
| Câble | entité centrale : spécification (section, type, nombre de conducteurs), routage, contractant, discipline, système |
| 8 champs de longueur | calculée, route, surlongueur départ, surlongueur arrivée, route + surlongueurs, tirée, installée, raccordée |
| Équipement | étapes ordonnées **Monté → Testé → Raccordé → Contrôlé** ; « raccordé » seulement quand tous les câbles des côtés A et B le sont |
| Bloqueurs | incident avec photo et type (incident, dommage, action corrective), état Nouveau → Assigné → Résolu ; l'étape reste verrouillée tant qu'un bloqueur est ouvert |
| Cable Points | charge de travail calculée depuis la spécification : tirage = longueur × facteur (poids, rigidité, diamètre) ; raccordement selon conducteurs et terminaisons ; avancement et prévision en points restants / vitesse hebdomadaire |
| Dessins indexés | lien bidirectionnel câble ou équipement ↔ pages PDF ; nouvelle révision → éléments liés marqués « dessin mis à jour » |
| Listes et étiquettes | regroupements libres par étiquettes ; listes et repères avec QR code |
| Import | import du fichier d'ingénierie tel quel, colonnes associées par l'IA, colonnes ambiguës **signalées et non devinées**, puis validation humaine |
| Audit | chaque changement d'état est horodaté et attribué à quelqu'un ; dossier de remise exportable par système ou zone |
| Accès externes | le client et l'inspecteur voient, commentent et approuvent en ligne |

## Idées à retenir pour tableau

1. **Garder plusieurs longueurs pour un fil ou un câble.** La longueur calculée sur l'implantation n'est pas la longueur coupée, qui inclut la surlongueur à chaque extrémité. Le modèle doit prévoir ces deux valeurs dès le départ.
2. **Mettre un QR code sur chaque objet.** Repère de fil, étiquette de bornier, plaque d'appareil : le scan ouvre la fiche et le bon folio. C'est le lien naturel entre la conception et l'atelier.
3. **Un index des folios bidirectionnel.** Dans tableau, il est *calculé* : on sait sur quels folios apparaît chaque appareil. Avec une révision, on marque ce qui a changé.
4. **Mesurer l'effort de câblage à partir des données.** Nombre de connexions, sections, embouts, multiconducteurs : on en tire une estimation des heures de câblage. Elle est utile pour l'offre, et c'est le Cable Points de l'atelier.
5. **Un import qui signale ce qu'il ne comprend pas.** Pour reprendre des nomenclatures ou des listes existantes, il vaut mieux demander que deviner.
6. **Un avancement par objet en étapes verrouillées, avec des bloqueurs.** Cela relève du module Fabrication, pas de l'éditeur.
7. **Un accès en lecture et commentaire pour le client.** Le client consulte le projet et fait des annotations (redlining) sur une révision.

## À ne pas reprendre

- La hiérarchie navire, pont, compartiment. Chez nous, ce rôle revient à l'arbre d'emplacement IEC 81346 (`+`), qui est normalisé.
- La tarification au nombre de câbles et l'IA comme argument de vente.

Sources :
- https://cablepilot.com/
- https://cablepilot.com/cable-points-workload-metric-effort-in-shipbuilding/
- https://cablepilot.com/ai-cable-list-import-8-fields-mapped-the-easy-way/
- https://cablepilot.com/shipyard-equipment-installation-lifecycle/
- https://cablepilot.com/features/linked-indexed-drawings/
