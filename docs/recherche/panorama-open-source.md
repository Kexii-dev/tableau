# Panorama open source (2026-11-09)

Objectif : s'inspirer, sans rien copier. Les étoiles et les dates viennent de l'API GitHub.

Légende : **[lu]** = vérifié dans le README ou la doc ; **[déduit]** = notre interprétation.

**Constat [déduit].** Depuis septembre 2026, de nombreux petits « EPLAN libres » sont apparus : moins de 25 étoiles, dépôts de quelques semaines, souvent écrits en grande partie avec une IA. Leur intérêt est dans leurs **choix de conception**, pas dans leur code.

**Licences.**
- GPL et AGPL (WireViz, OpenWiring, TinyCADv4, Lepton) : on peut les étudier, pas reprendre leur code.
- MIT et Apache : réutilisables avec attribution.

## Deux « CablePilot » différents

- **cablepilot.com** (SLAM Logic) : suivi d'installation sur chantier. Voir [inspiration-cablepilot.md](inspiration-cablepilot.md).
- **github.com/mojeee/cablepilot** (site cablepilot.agentflowbind.com) : CAO électrique pour constructeurs d'armoires.
  - Créé le 2026-10-22. **Code source visible, mais licence propriétaire** : clé payante après 30 jours. Les données de bibliothèque sont sous CC BY 4.0.
  - Fonctionnalités [lu] : schéma IEC multi-folios. Listes de bornes, câbles et fils, E/S PLC, nomenclature et implantation 2D/3D générées en direct. Dimensionnement selon l'IEC 60364-5-52. Un fichier JSON par projet, lisible dans un diff Git. Chaque valeur de table cite sa clause de norme, et `docs/to-verify.md` liste ce qui n'est pas vérifié. Local, sans compte, en anglais et en italien.
  - C'est le plus proche de notre idée.

## CAO électrique « type EPLAN »

| Projet | Licence / état | Idée à retenir |
|---|---|---|
| [OpenWiring](https://github.com/elconfa/OpenWiring) | GPL-3.0, v2.0.7, Electron et web | **Gabarits** de repères et de numéros de fil (`{page}{lettre}{n:2}` → `-200K01`). Numéros **verrouillés par défaut**, renumérotation seulement sur demande. Bornes à étages `X1:1A/1B` = 1 article. Ponts fixes ou en peigne avec leur article. Réserves. **Accessoires implicites** (plaque de fin, butées). Câble = **ligne qui traverse des fils**. Renvois appariés par nom, avec un état « orphelin ». Import EPLAN EDZ et QET |
| [KatieCAD](https://github.com/Merecete/KatieCAD) | MIT, Python/Tk | Rapports définis par des **gabarits de colonnes** hors du code (CSV, PDF) |
| [KoperCAD](https://github.com/Herepiggypiggypiggy/KoperCad) | Apache-2.0, Rust | Calculs approximatifs **étiquetés « modèle »** avec leur précision. Comparaison de révisions. Mode mise en service |
| [WireCraft](https://github.com/edo023/WireCraft) | Apache-2.0, Rust | **Chaque commande accepte des paramètres JSON** : on peut la scripter, la tester, la confier à un agent |
| [ecad-view](https://github.com/Canary-ECAD/ecad-view) | MIT, web | Un `.epdz` EPLAN est une archive 7z qui contient des **pages SVG et un `manifest.db` SQLite**. C'est une piste réaliste pour importer ou consulter des projets EPLAN |
| [TinyCADv4](https://github.com/matt123p/TinyCADv4) | GPL-3.0 | Un ancien outil de bureau réécrit pour le navigateur en 2026 |
| [Lepton-EDA](https://github.com/lepton-eda/lepton-eda) | GPL-2.0 | Attributs `clé=valeur` sur les symboles et **exporteurs de netlist interchangeables** : un modèle, N sorties |

## Conception « en code »

- **[Fransys](https://github.com/OleJBondahl/fransys)** (MIT, bêta) [lu]
  - L'armoire est décrite en Python.
  - Le projet est validé contre la bibliothèque, et rien n'est exporté s'il y a une erreur.
  - **Chaque sortie est une fonction pure du modèle.**
  - `release` fige une version, `diff` montre l'écart.
  - Primitives `series` et `parallel`.
- **[Schematika](https://github.com/OleJBondahl/Schematika)** (MIT) : le circuit est décrit comme des données, puis rendu en SVG et PDF avec Typst.

## Harnais et câblage

**[WireViz](https://github.com/wireviz/WireViz)** (GPL-3.0, environ 5 300 étoiles) [lu]
- Un fichier YAML (connecteurs, câbles, connexions) devient un diagramme et une nomenclature.
- Codes couleur IEC 60757 et DIN 47100.
- **`additional_components` avec `qty_multiplier`** : embouts × nombre de fils, gaine × longueur. C'est exactement le mécanisme qu'il faut pour les accessoires de bornier.

**[HarnessForge](https://github.com/ABColliver/HarnessForge-Public)** (sans licence) [lu]
- **Vue logique et vue physique** côte à côte.
- Un **panier « non placés »** pour ce qui figure dans une vue mais pas encore dans l'autre.
- Longueur de fil = parcours + **boucle de service**, d'où la liste de coupe.
- Surlignage du circuit connecté.

**[keito](https://github.com/genkitoyama/keito)** (MIT) [lu]
- Les tableaux sont générés depuis le schéma et **restent éditables, avec retour vers le schéma**.
- Le **ré-export Excel conserve les colonnes ajoutées par l'utilisateur**.
- Somme des charges par alimentation, en rouge en cas de dépassement.

## Implantation

- **[PanelMaster](https://github.com/SuckDuck/PanelMaster_public)** (Apache-2.0, 52 étoiles) [lu]
  - Plusieurs **surfaces de montage** (plaque, porte) avec contraintes paramétriques.
  - On change l'enveloppe et les cotes suivent.
  - Export DXF des perçages.
- **[FreeCAD Cables](https://github.com/sargo-devel/Cables)** (LGPL-3.0) [lu] : les sommets du câble sont attachés aux objets et le câble suit leurs déplacements.
- Aucun outil sérieux et libre de plan de rails DIN.

## Calculs

- **[pandapower](https://github.com/e2nIEE/pandapower)** (BSD, environ 1 300 étoiles, actif) [lu]
  - Réseau décrit en tables.
  - Court-circuit IEC 60909.
  - Protection à maximum de courant.
  - Réutilisable côté serveur Python.
- Dimensionnement IEC 60364-5-52 et sélectivité : seulement des micro-projets peu fiables. **Moteur de règles à écrire nous-mêmes, avec des tables sourcées** [déduit].

## Éditeurs web

| Projet | Licence | Idée à retenir |
|---|---|---|
| [sldeditor](https://github.com/NovaShang/sldeditor) | non claire, React | Liaison **par borne** (pas par boîte englobante). **Jeu de barres = élément à part entière** (étirable, plusieurs piquages). **Nœuds de connectivité calculés à partir de la coïncidence des bornes**, séparés de la géométrie (`compile()`) |
| [ng-diagram SLD](https://github.com/synergycodes/ng-diagram-single-line-diagram) | MIT | Routage orthogonal, symboles IEC |
| [OpenSCD SLD](https://github.com/OMICRONEnergyOSS/oscd-editor-sld) | Apache-2.0 | Éditeur branché sur un format normalisé (IEC 61850) |

## 10 idées à retenir pour tableau

1. **Le schéma est la seule source de vérité.** Toutes les listes en sont des fonctions pures et reproductibles.
2. **Séparer la topologie de la géométrie.** Les potentiels se calculent à partir des bornes ; les listes et les calculs travaillent sur ce graphe.
3. **Des gabarits** pour les repères et les numéros de fil. **Numéros verrouillés par défaut**, renumérotation explicite.
4. **Le bornier comme objet riche** : étages, ponts avec article, réserves, accessoires implicites.
5. **Quantités dérivées dans la nomenclature** (`qty_multiplier`) : embouts, gaine, étiquettes.
6. **Câble = ligne qui traverse des fils.** Conducteurs proposés selon IEC 60757 ou DIN 47100, avec contrôle des doublons.
7. **Une vue logique et une vue physique**, avec un **panier « non placés »**. La longueur de fil vient de l'implantation, plus une boucle de service.
8. **Un format de projet ouvert et lisible dans un diff** (export JSON), avec versions figées et comparaison. Import EPLAN via le `.epdz`.
9. **Des calculs honnêtes** : chaque valeur cite sa clause, ce qui n'est pas vérifié est listé, les estimations sont étiquetées comme telles.
10. **Des commandes scriptables en JSON**, et un **ré-export qui conserve les données ajoutées par l'utilisateur**.
