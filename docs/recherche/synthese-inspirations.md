# Synthèse des inspirations (2026-11-09)

Cette page est une **liste de fonctions candidates**, issue des recherches.

Sources :
- [logiciels payants](logiciels-payants.md)
- [panorama open source](panorama-open-source.md)
- [Cable Pilot](inspiration-cablepilot.md)
- [outils existants](outils-existants.md)
- [normes](normes.md)

## Le constat

1. **Les payants sont complets, chers et fermés.** EPLAN coûte environ 3 500 à 5 000 € par poste et par an, et son format est propriétaire.
2. **Le web n'est occupé que par Siemens Capital X**, un SaaS fermé.
3. **Côté open source, il n'y a rien de mûr.** QElectroTech est un logiciel de bureau, et les « EPLAN libres » de 2026 ont quelques semaines d'existence.
4. **Le créneau existe donc** pour un outil web, ouvert, avec un format de projet lisible.

## Ce que tous les outils sérieux font, et qui conditionne le modèle

- **Un seul modèle, plusieurs vues.** Le schéma, les listes, le bornier et l'implantation sont des vues du même modèle (Zuken E3, Engineering Base). Les listes sont des fonctions pures du modèle (Fransys).
- **La topologie est calculée à partir de la géométrie.** Les potentiels et les connexions se déduisent des bornes reliées (EPLAN, KiCad, sldeditor).
- **La séparation article / appareil / fonction / représentation** (EPLAN, IEC 81346).

## Fonctions candidates, par catégorie

### Indispensables : sans elles, l'outil n'est pas crédible

| Fonction | Inspiration |
|---|---|
| Renvois croisés et images de contacts automatiques | EPLAN, tous |
| Numérotation des fils par **gabarit**, **verrouillée par défaut**, renumérotation explicite | OpenWiring |
| Bornier généré, avec étages, ponts (chacun avec son article), réserves et **accessoires implicites** (butées, plaques de fin) | OpenWiring, clipx |
| Câble = ligne qui traverse des fils, conducteurs proposés (IEC 60757, DIN 47100) | OpenWiring, WireViz |
| **Contrôle de cohérence permanent**, en liste de problèmes cliquable comme un linter | EPLAN, CablePilot (GitHub) |
| Rapports : nomenclature, liste de fils, plan de bornes, liste de câbles, sommaire ; colonnes définies par gabarit, export PDF, Excel et CSV | KatieCAD, tous |
| Base d'articles, import des données fabricants en format ouvert (ETIM xChange, BMEcat, CSV) | WSCAD, EPLAN |
| Révisions avec indice, nuages de révision, versions figées et comparaison | EPLAN, Fransys |
| Textes multilingues FR, DE et IT, avec un dictionnaire métier | EPLAN, tous |
| Macros (départ moteur, alimentation 24 V) | EPLAN |

### Différenciantes : le web les fait mieux

| Fonction | Inspiration |
|---|---|
| **Lien partageable** : le client ou l'atelier consulte et annote un objet (redlining) sans licence | eVIEW, Capital X, Cable Pilot |
| **Mode atelier sur tablette** : liste de fils triée par appareil, statut rouge ou vert par fil | Smart Wiring, Panel Builder |
| **QR code** sur chaque repère (fil, bornier, appareil), qui ouvre la fiche et le folio | Cable Pilot |
| **Quantités dérivées** dans la nomenclature (`qty_multiplier` : embouts × fils, gaine × longueur) | WireViz |
| **Plusieurs longueurs** par fil : calculée, surlongueurs, coupée | Cable Pilot, HarnessForge |
| Configurateur **par règles déclaratives** (YAML ou JSON) qui pilote les macros | Cogineer et eBUILD |
| **Saisie tabulaire** à côté du graphique, avec retour vers le schéma | Engineering Base, keito |
| **Recherche transversale** (« quels projets utilisent cet article ? ») avec un simple index | Eplan Copilot |
| **Format de projet ouvert** (JSON exportable, lisible dans un diff) | CablePilot (GitHub), keito |
| Export Excel qui **conserve les colonnes ajoutées par l'utilisateur** | keito |
| Calculs **honnêtes** : chaque valeur cite sa clause de norme, la liste « à vérifier » est publique | CablePilot (GitHub), KoperCAD |
| Commandes scriptables en JSON (API) : tests, automatisation, agents | WireCraft |
| Estimation de la **charge de câblage** à partir des données, pour les offres | Cable Points (Cable Pilot) |
| Nomenclature valorisée (prix importés) | RiPanel |

### Plus tard, ou hors sujet pour commencer

- Implantation 2D : rails, goulottes, taux de remplissage, longueurs estimées. Prévue, mais après le schéma.
- Export vers les machines de câblage (CSV Komax ou Wire Terminal) et DXF de perçage.
- **Import de projets EPLAN** via le `.epdz` (pages SVG et `manifest.db`, repéré dans ecad-view).
- Liste d'E/S d'automate et adressage.
- Calculs : sections (IEC 60364-5-52), chute de tension (4 % selon la NIN 2025), bilan de puissance, échauffement (TR 60890).
- Collaboration en temps réel, mode hors ligne.
- Gadgets pour un petit constructeur : IA qui génère toute l'armoire, copilote généraliste, routage 3D complet, jeux de barres, mise en service virtuelle, faisceaux de câbles, fluide.

## Conséquences pour le modèle de données

1. Le gabarit de numérotation est une donnée ; le numéro attribué est stocké et **verrouillé**.
2. Une **règle d'accessoires** est attachée à l'article ou à la famille, avec un multiplicateur.
3. **Longueurs multiples** pour le fil et le conducteur de câble.
4. Le **commentaire** (annotation) est attaché à un objet et à une révision, pas à des coordonnées.
5. Un **identifiant public court** sert pour les QR codes.
6. Le **statut atelier par fil et par appareil** vit dans le module Fabrication.
7. Les tables de calcul citent leur source : norme, édition, clause, statut vérifié.
8. Le dictionnaire de traduction est une entité, et les textes du projet référencent des termes.

