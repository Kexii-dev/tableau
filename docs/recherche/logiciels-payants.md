# Fonctions des grands logiciels payants (2026-11-09)

Objectif : trouver des idées, pas copier.

Légende des sources :
- **[L]** lu ;
- **[M]** page marketing de l'éditeur, non vérifiée ;
- **[C]** connaissance générale ;
- **[D]** déduction.

Les prix ne sont jamais publiés. Les montants viennent de sites tiers et restent indicatifs.

## EPLAN

**Electric P8 [C]**
- Fonctions : renvois, numérotation des fils, borniers et câbles générés, contrôle en temps réel, plus de 100 rapports, macros, révisions.
- Prix : environ 3 500 à 5 000 € par poste et par an, selon un site tiers. Pas de licence perpétuelle pour les nouveaux clients depuis 2022.

**Plateforme 2026 [M]** Le cloud, le Data Portal et eMANAGE sont inclus.

**Plateforme 2027 [M]**
- **Eplan Copilot** (IA) : questions, recherche transversale (« quels projets utilisent cet article ? »), traduction, nomenclatures, contrôles.
- Articles synchronisés entre le cloud et le poste local.
- Export vers Emulate3D, synchronisation avec l'ERP et le PDM.

**Pro Panel [C]**
- Implantation 3D et routage automatique dans les goulottes, avec calcul des longueurs.
- Remplissage des goulottes et jeux de barres.
- Sorties CN : Perforex, Komax, Wire Terminal.

**Cogineer et eBUILD [M]** Génération de schémas **par règles** à partir des macros, sans code.
- Le *Designer* sert à écrire les règles, le *Project Builder* à configurer chaque projet.
- Mini-configurateurs, par exemple un départ moteur avec calcul de la section.
- eBUILD tourne dans le cloud et existe en version gratuite.

**eVIEW [M]** Consultation dans le navigateur, gratuite.
- **Redlining** : les annotations reviennent dans EPLAN sous forme de notifications.
- **Greenlining** : annotations privées.

**Smart Wiring [M]** Guidage du câbleur sur tablette.
- Vue 3D avec un statut rouge ou vert par fil.
- Fonctionne aussi à partir d'une liste Excel provenant d'autres logiciels.
- Lien avec Rittal Wire Terminal.
- Gain revendiqué : environ 50 %, d'après un témoignage client.

**Autres modules** Data Portal, Preplanning, Harness proD, Fluid.

## Zuken E3.series

**Principe [C]** Un seul modèle objet : schéma, câbles, armoire et formboard ne sont que des vues de ce modèle.

**Version 2026 [M]**
- CloudViewer dans le navigateur.
- Rechercher-remplacer sur les attributs.
- PLC Bridge : adresses symboliques.

**Panel Builder 2026 [M]**
- Instructions de câblage et de montage générées.
- **Suivi de plusieurs armoires identiques, avec un historique par armoire.**
- Variantes obtenues en excluant des éléments par attribut.
- Les modifications sont rechargées sans perdre l'avancement.

## WSCAD ELECTRIX AI [M]

**Contenu**
- Six disciplines.
- wscaduniverse : environ 2,2 millions d'articles.

**IA**
- **Implantation d'armoire générée par IA** à partir du schéma, présentée au salon SPS 2025.
- Copilote en langage naturel : nomenclature, détection d'erreurs, macros.

**Prix** IA incluse avec la maintenance. On cite « dès environ 250 USD par mois », chiffre non confirmé.

## SEE Electrical (IGE+XAO, Schneider) [M]

- Gamme du Basic à l'Expert, avec un module 3D Panel+.
- Licences flottantes.
- [D] Bon rapport prix/fonctions et présence en Suisse romande.
- [L] Un avis utilisateur relève des faiblesses sur la numérotation des fils.

## AutoCAD Electrical [M]

- Inclus dans AutoCAD, environ 2 095 USD par an.
- Plus de 65 000 symboles, numérotation, nomenclature.
- [D] Formation facile, mais modèle de données pauvre.

## SOLIDWORKS Electrical [M]

- Schéma synchronisé avec la 3D mécanique.
- Version 2026 : modification en lot des points de connexion, « router les fils sélectionnés », navigation dans les deux sens entre schéma et 3D.

## Siemens Capital X Panel Designer [M]

**Principe**
- **SaaS natif web** pour les PME, avec un mode hors ligne.
- C'est la référence la plus proche de tableau.

**Fonctions**
- Glisser-déposer : les symboles posés côte à côte se câblent tout seuls.
- Numérotation séquentielle des fils.
- **Collaboration en temps réel**, y compris avec les clients et les fournisseurs.
- Trois niveaux d'abonnement.

## Aucotec Engineering Base (successeur d'ELCAD et AUCOPLAN) [M]

- Modèle de données central orienté base, pas fichiers.
- **Saisie tabulaire** à côté du graphique.
- [D] Pensé pour les grandes installations.

## Outils des fabricants, gratuits [M]

**Rittal RiPanel**
- Configurateur d'armoire en 3D avec **prix en direct**.
- Contrôles de plausibilité.
- Commande, puis usinage chez Rittal.

**Phoenix clipx ENGINEER**
- Conception des borniers.
- **Ajout automatique des accessoires manquants** : butées, ponts, repères.
- Échange avec EPLAN.
- Module *assemble* : montage guidé.

**[D]** Ces outils montrent que la cohérence, la commande et le guidage du montage ont de la valeur indépendamment du logiciel de schéma.

## Matrice des fonctions (ordre de grandeur, souvent [C])

Légende : ● natif · ◐ partiel ou par module · ○ absent ou non trouvé · ? inconnu.

| Fonction | EPLAN | E3 | WSCAD | SEE | ACE | SWE | Capital X | EB | Fabricants |
|---|---|---|---|---|---|---|---|---|---|
| Renvois automatiques | ● | ● | ● | ● | ● | ● | ● | ● | ○ |
| Numérotation des fils | ● | ● | ● | ◐ | ● | ● | ● | ● | ○ |
| Bornier généré | ● | ● | ● | ● | ● | ● | ◐ | ● | ● |
| Implantation | ● | ● | ● | ● | ◐ | ● | ◐ | ◐ | ● |
| Routage goulottes et longueurs | ● | ● | ● | ◐ | ○ | ● | ? | ? | ○ |
| Export machine | ● | ● | ● | ◐ | ○ | ◐ | ? | ? | ● |
| Guidage atelier | ● | ● | ◐ | ? | ○ | ○ | ○ | ○ | ● |
| Contrôle en temps réel | ● | ● | ● | ● | ◐ | ● | ◐ | ● | ● |
| Configurateur par règles | ● | ◐ | ◐ | ◐ | ○ | ◐ | ○ | ● | ● |
| Révisions | ● | ● | ● | ● | ◐ | ● | ◐ | ● | ○ |
| Multi-utilisateur | ● | ● | ◐ | ◐ | ○ | ● | ● | ● | ○ |
| Navigateur / cloud | ● | ● | ◐ | ◐ | ○ | ● | ● | ◐ | ● |
| Annotations client | ● | ◐ | ? | ? | ○ | ◐ | ● | ? | ○ |
| IA | ● | ○ | ● | ○ | ◐ | ○ | ○ | ◐ | ○ |
| Traduction des textes | ● | ● | ● | ● | ◐ | ● | ? | ● | ○ |
| Données fabricants | ● | ● | ● | ● | ● | ● | ◐ | ● | ● |
| Calculs | ◐ | ◐ | ◐ | ● | ○ | ◐ | ○ | ◐ | ◐ |
| Lien API / E/S | ● | ● | ● | ● | ● | ● | ? | ● | ○ |

Colonnes abrégées : E3 = Zuken E3.series, ACE = AutoCAD Electrical, SWE = SOLIDWORKS Electrical, EB = Aucotec Engineering Base.

## Limites

- Les gains annoncés (50 %, 95 %, 99 %) sont tous revendiqués par les éditeurs.
- Peu de détails à jour sur Pro Panel 2026.
- Rien trouvé sur l'IA chez Zuken, SEE et SOLIDWORKS.

## Sources

- https://www.eplan.com/de-en/about-us/press/the-eplan-platform-2027-has-arrived/
- https://www.eplan-software.com/company/innovations/eplan-copilot/
- https://eplan-software.com/company/news/now-available-eplan-cogineer-simply-automating-engineering
- https://www.eplanusa.com/solutions/eplan-eview/
- https://eplan-software.com/solutions/eplan-smart-wiring
- https://www.zuken.com/us/resource/zuken-unveils-panel-builder-2026/
- https://www.wscad.com/en/electrix
- https://www.siemens.com/en-us/products/capital/offerings/capital-x-panel-designer/
- https://www.rittal.com/us-en_US/News/RiPanel-Online-Configurator
- https://www.phoenixcontact.com/en-in/products/software-clipx-engineer-1272241
- https://www.ki-syndikat.de/tools/eplan-electric-p8/
