# Comment les outils existants modélisent leurs données (2026-11-09)

Légende :
- **[lu]** : constaté dans la documentation ou le code.
- **[déduit]** : interprétation.

## EPLAN Electric P8 / Pro Panel

**Fonction, article, appareil [lu]**
- Un objet devient une *fonction* quand on lui affecte une *définition de fonction*. La définition donne la logique (les points de connexion) et les propriétés par défaut.
- Un symbole placé est un *composant* : une fonction représentée. Une fonction peut aussi exister sans symbole (« non placée »).
- Un *article* regroupe N fonctions. Par exemple, contacteur + bloc auxiliaire = 9 fonctions.
- La fonction principale (la bobine) porte l'article. Les autres fonctions sont auxiliaires.

**Connexions [lu]**
- Deux points qui se font face sont reliés par une ligne *autoconnect*, purement graphique.
- Les *connexions* sont générées à partir du graphique.
- Les nœuds en T et les angles fixent l'ordre de câblage (*target tracking*).
- Chaque connexion a une source et une cible, plus des propriétés par extrémité : dénudage, embout.

**Potentiels [lu]**
- Ils sont définis par des points de définition de potentiel : nom, type L/N/PE, valeur, fréquence.
- Les propriétés se propagent aux connexions. En cas de conflit, le premier point dans l'ordre graphique gagne.

**Calculés ou gérés à part [lu]**
- Les renvois croisés sont calculés, à partir des fonctions qui partagent la même désignation.
- Un bornier est géré par une *définition de bornier* (désignation, article). Il peut exister sans aucune borne.
- Les macros (de fenêtre, de symbole, de page) contiennent des objets réservés avec des jeux de valeurs.

**Révisions [lu]** Deux mécanismes :
- suivi de modifications sur un projet de révision ;
- comparaison avec un projet de référence.

**Pro Panel [lu]**
- Rails, goulottes, découpes.
- Routage dans les goulottes, d'où les longueurs de fil et le taux de remplissage.
- Exports vers les machines.

Sources : https://eplan.help/en-us/infoportal/content/Plattform/2.9/Content/htm/xfctdefbrowsergui_k_prinzip.htm · https://www.eplan.help/en-us/infoportal/content/Plattform/2025/Content/htm/connectionbrowsergui_k_prinzipverbindungen.htm · https://www.eplan.help/en-us/infoportal/content/Plattform/2026/Content/htm/potentialbrowsergui_k_prinzippotenziale.htm

## QElectroTech

Code lu au commit `76472f1`. Licence du code : GPL-2. Collection : environ 9 000 éléments, licence détaillée dans [normes.md](normes.md).

**Format d'élément `.elmt` [lu]**
- XML proche du SVG : primitives graphiques, bornes (`terminal uuid x y orientation`), textes dynamiques.
- `link_type` vaut `simple`, `master`, `slave`, `report` ou `terminal`.

**Renvois croisés [lu]**
- Ils reposent sur un lien explicite maître → esclave : bobine → contacts.
- Il n'existe pas d'article multi-fonctions.

**Conducteurs [lu]**
- Un conducteur relie exactement deux bornes.
- Sa géométrie est une suite de segments.
- Propriétés : couleur, section, type de fil, potentiel, câble et rang dans le câble.

**Câble [lu]** Entité globale au projet, propriétaire de l'affectation de ses conducteurs aux fils.

**Bornier [lu]**
- Hiérarchie : bornier → borne physique (étages) → étage.
- Bornes de réserve hors schéma.
- Ponts dessinés ou manuels.
- Règle sur le nombre de fils par borne.

**Format expérimental `.qetdb` [lu]**
- Fichier SQLite.
- Révisions chaînées par hash, avec un changeset par révision.

## Autres outils

- **KiCad [lu]**
  - UUID sur chaque objet. Les instances de feuilles sont identifiées par un chemin d'UUID.
  - Les symboles sont copiés dans le fichier.
  - La netlist est recalculée depuis la géométrie.
- **SOLIDWORKS Electrical [lu]**
  - Une base SQL Server par projet.
  - Serveur collaboratif pour le travail multi-utilisateur.
- **Zuken E3.series [lu]** Un seul objet en base, vu en schéma, en câble et en armoire, avec des vues toujours synchronisées.
- **Phoenix clipx ENGINEER [lu]** Configurateur de borniers alimenté par un export XML d'EPLAN ou d'AutoCAD Electrical.
- **Open source web [lu]** Aucun équivalent sérieux trouvé : aeCAD est en pré-bêta.

## Éditeur dans le navigateur

**SVG ou Canvas [lu]** SVG et Canvas sont comparables jusqu'à environ 8 000 éléments graphiques à l'écran.

**[déduit]**
- On affiche un folio à la fois, avec environ 500 objets : SVG convient.
- SVG apporte en plus un export PDF et SVG fidèle et la détection native des clics.
- 200 folios × 500 objets, c'est un volume de données, pas d'affichage.

**Licences des bibliothèques [lu]**

| Bibliothèque | Licence |
|---|---|
| maxGraph | Apache-2.0 |
| JointJS (cœur) | MPL-2.0 |
| JointJS+ | commerciale |
| tldraw | propriétaire, à exclure |

Konva, Fabric, X6, React Flow et svg.js sont sous MIT [à revérifier].

**[déduit]** Ces bibliothèques sont pensées pour des graphes nœud-arête, pas pour des fils orthogonaux vers des bornes nommées. Un moteur SVG maison se justifie.

## 3D (STEP)

**[lu]**
- `occt-import-js` et `opencascade.js` : bibliothèques WASM sous LGPL-2.1.
- `cascadio` : conversion de STEP en GLB côté Python.

**[déduit]** Convertir en GLB à l'import de l'article et stocker le GLB et sa boîte englobante. Ne pas lire le STEP dans le navigateur.
