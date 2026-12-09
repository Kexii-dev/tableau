# Exporter

Tout se trouve dans **Fichier › Exporter**. Le bouton **Exporter PDF** de la barre d'outils (sauf sur une page d'implantation) fait le PDF du
projet.

## PDF du projet

**Fichier › Exporter › PDF du projet** ouvre ses réglages (retenus pour la fois suivante) :

- **Signets des pages** : par structure, par type de page, ou à plat ;
- **Signets par appareil** : un signet vers chaque représentation de chaque appareil ;
- **Zoom au saut vers un objet** et la hauteur de la vue en mm : un clic sur un renvoi zoome sur l'objet visé ;
- **Copier les documents liés à côté du PDF** : un `.zip` avec le PDF et les fiches techniques liées ;
- **Format d'archivage PDF/A** (PDF/A-2b), pour l'archivage à long terme (sans documents liés copiés) ;
- **Sortie** : en couleur, en **noir et blanc** (tout en noir sur blanc ; les fonds très clairs restent blancs) ou en
  **niveaux de gris** (« Ausgabe » d'EPLAN). Les images (photos, logos en pixels) gardent leurs couleurs, comme dans
  EPLAN. La page seule en SVG accepte le même réglage (`/pages/{id}.svg?couleur=noir_blanc`) ;
- **Langue de sortie** : la langue du projet, ou une autre de ses langues (« PDF-Ausgabesprache » d'EPLAN). Les
  textes multilingues (noms de pages, libellés des appareils, textes des fonctions, textes libres, cartouche,
  signets) s'y écrivent ; un texte sans traduction garde la langue du projet (**Outils › Traduire le projet** d'abord,
  voir [Traduction](12-traduction.md)). Le fichier prend le suffixe de la langue (`P1-de.pdf`). Les pages de rapport
  sont recalculées dans cette langue pour le PDF (titres, désignations, libellés, séparateur décimal), sans changer le
  projet ; un rapport **figé**, ou dont le nombre de pages a changé depuis la génération (à actualiser), garde son
  contenu.

Le PDF garde les renvois croisés et le sommaire **cliquables** (chaque zone de saut porte une info-bulle : la page visée ou l'adresse du lien), et montre les nuages de révision s'ils sont affichés.

Pour une partie seulement :

- **Fichier › Exporter › PDF de la page** : la page ouverte ;
- clic droit sur une page de l'arborescence › « Exporter » › « PDF de la structure » : toutes les pages de sa
  structure.

## DXF

**Fichier › Exporter › DXF de la page** : la page ouverte en DXF, pour un autre logiciel de DAO. En ligne de commande,
`tableau page dxf` exporte plusieurs pages d'un coup.

## Listes du profil

**Fichier › Exporter › Listes du profil** : les listes que le profil définit (nomenclature pour l'achat, liste de fils
pour la machine de confection…), au format du tableur.

## Modèle 3D et usinages

Sur une page d'implantation :

- **Fichier › Exporter › Modèle 3D glTF (.glb)** : pour une visionneuse 3D ;
- **Fichier › Exporter › Modèle 3D STEP (.step)** : pour un logiciel de CAO mécanique ;
- **Fichier › Exporter › Usinages…** : plans de perçage en DXF, CSV, et fichiers des machines (voir
  [Implantation](10-implantation-3d-fabrication.md#usinages-et-plan-de-percage)).

## Projet XML

Le fichier d'échange XML contient tout le projet (pages, appareils, câbles, implantation, rapports). Il sert à
archiver, à transmettre à un collègue sur une autre base, ou à faire un projet modèle. Les révisions figées s'y
joignent avec `projet exporter-xml --revisions`.

- Exporter : sur l'écran d'accueil, clic droit sur le projet › « Exporter le projet XML ».
- Importer : **Fichier › Importer › Projet XML…** (voir [Projets et pages](03-projets-et-pages.md#importer)).

## En ligne de commande

```
uv run tableau pdf demo DEMO --sortie DEMO.pdf
uv run tableau pdf demo DEMO --structure +S01 --pdfa --sortie S01.pdf
uv run tableau projet exporter-xml demo DEMO --sortie DEMO.xml
uv run tableau projet importer-xml demo DEMO2 DEMO.xml
```
