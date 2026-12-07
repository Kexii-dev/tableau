# Modèle de données v0.2 : calqué sur EPLAN Electric P8 (2026-11-12)

Remplace le modèle v0.1 là où il s'écartait d'EPLAN (voir `inventaire-eplan.md`). Règle : **le programme suit EPLAN ; une organisation adapte son profil au programme.**

## Décisions de recentrage (2026-11-12)

| Sujet | Décision |
|---|---|
| Liaisons | **Autoconnecting** comme EPLAN : une liaison naît de deux points de connexion alignés et face à face ; angles et dérivations en T sont des symboles de liaison |
| Statut des articles (proposé → validé → obsolète) | **Retiré** |
| Accessoires | **Listes fixes** par article, comme EPLAN ; plus de règles calculées |
| Registre de noms d'hôte, classification des projets | **Retirés** ; un nom d'hôte est une propriété libre de l'appareil |

## Ce qui est gardé (conforme)

- Moteur de standard : repérage IEC 81346, lettres de classe, couleurs, sections, cartouche. Le **profil** joue le rôle du *projet de base* et des *données de base* d'EPLAN.
- Articles : fabricant (avec abréviation), fournisseur, références, prix, données techniques, dimensions, montage, **modèle de fonctions** (fonctions et désignations des points de connexion), ensembles.
- Définitions de fonction et symboles à points de connexion, variantes (rotation, miroir).
- Moteur de graphe pur (potentiels, liaisons), renvois et image des contacts, contrôles, rendu SVG serveur, révisions, journal, gabarits d'export (rapports et étiquetage).

## Le modèle

**Projet** : code, titre, langue (une seule, la langue principale), propriétés libres (`propriétés : {clé: valeur}`), lié à une version du profil.

**Repères de structure** (comme dans EPLAN) : une table d'identifiants par projet, chacun avec un aspect, un code (niveaux séparés par un point : `A1.B2`), une description multilingue et un ordre ; pas de parent en base : le niveau se lit dans le code.
- Aspects : `==` groupe fonctionnel, `=` installation, `++` lieu d'implantation, `+` lieu de montage, `&` type de document, `#` libre.
- **Une armoire n'est plus une table : c'est un lieu de montage `+`.**
- Les sites, installations et locaux disparaissent : ce sont des identifiants `=` ou `++` si l'organisation le veut.

**Page** : repère de structure (tous les aspects : `==`, `=`, `++`, `+`, `#`, `&`), numéro, type, cartouche, propriétés.
- Types : schéma multipolaire, schéma unifilaire, vue d'ensemble, graphique, implantation, page de garde, rapport (fait : [types de page](modele-de-donnees.md#pages-et-représentation) — unifilaire avec renvois croisés vers le multipolaire, page de garde mise en page par un formulaire, dessin libre sur toute page).
- Remplace Document + Folio.

**Appareil** (device) :
- repère d'appareil complet = structure + identifiant (`=A1+S01-K1`) ;
- articles portés par les fonctions principales (`ArticleFonction` : liste ordonnée, avec quantité, par fonction) ;
- propriétés libres (le nom d'hôte, l'acheteur, l'état neuf ou existant deviennent des propriétés libres) ;
- fonctions :
  - une fonction principale et des fonctions auxiliaires, avec leur définition ;
  - désignations des points de connexion, tirées du modèle de fonctions de l'article ou saisies ;
  - une fonction est placée (représentation sur une page) ou non placée.

**Boîte noire** : une fonction d'un appareil sans symbole de bibliothèque, dessinée comme un rectangle portant des points de connexion d'appareil (fait : [modèle implémenté](modele-de-donnees.md#pages-et-représentation)).

**Bornier** (comme EPLAN) :
- une *définition de bornier* `-X1` ;
- **chaque borne est une fonction principale** `-X1:1` du bornier `-X1` (comme EPLAN : même repère, désignation propre), avec son article, son étage, son ordre, la marque « réserve » ;
- ponts entre bornes (pontet, peigne) ;
- numérotation des bornes.

**Câble** : un appareil `-W1` avec une définition de câble, des conducteurs (couleur ou numéro, section) et un blindage. Un conducteur est affecté à une liaison ; le changement d'article reprend les conducteurs (ou les réaffecte au choix, comme « Kabel bearbeiten »), câble confectionné compris ; une fonction ou une connexion peut être de représentation « externe » (fait : [modèle implémenté](modele-de-donnees.md#projet), [format](format-profil.md#bibliothèque)).

**Fiche** (connecteur) : un appareil `-X2` avec une définition de fiche (porte l'article) et des broches mâles, femelles ou paires mâle/femelle, désignées par leur numéro (`-X2:1`) ; une paire est traversante, comme une borne (fait : [modèle implémenté](modele-de-donnees.md#projet), [format](format-profil.md#bibliothèque)).

**Automate** : une carte `-A1` avec une boîte d'automate (porte l'article et les réglages de la carte : automate, adresse de départ, format d'adresse) et des points de connexion automate désignés (`-A1:I0`) avec type de signal (DI, DO, AI, AO, alimentation), adresse, mnémonique et texte de fonction ; adressage depuis l'adresse de départ, liste des entrées-sorties et liste d'affectation (fait : [modèle implémenté](modele-de-donnees.md#projet), [format](format-profil.md#automates)).

**Implantation 2D** : une page d'implantation à l'échelle porte la vue de face d'un lieu de montage : armoire, plaque de montage, rails et goulottes (objets d'implantation, avec article), et les appareils placés aux dimensions de leur article, accrochés aux rails ; navigateur d'implantation, contrôles, rails et goulottes en mètres dans la nomenclature (fait : [modèle implémenté](modele-de-donnees.md#pages-et-représentation), [format](format-profil.md#bibliothèque)).

**Représentation graphique** (sur une page) :
- symbole placé : fonction, variante, position ;
- symboles de liaison : angle, dérivation en T avec sens et ordre de câblage, double dérivation, interruption ; lignes de liaison dessinées à la main ;
- point de définition de potentiel ;
- point de définition de liaison (numéro, couleur, section, type de conducteur) ;
- définitions de câble et blindages, tracés en travers des liaisons ;
- bords de macro ;
- représentations autres que la principale : renvoi de paire (`paire`) et vue d'ensemble (`vue_ensemble`) ;
- textes et graphiques : dessin libre (ligne, rectangle, cercle, ellipse, polyligne, cadre, texte, note) avec épaisseur et style de trait, posable sur toute page.

**Liaisons calculées** à partir de la représentation (autoconnecting) :
- le moteur relie deux points de connexion alignés horizontalement ou verticalement et face à face, sans obstacle entre eux ;
- puis il propage à travers les symboles de liaison ;
- **numérotation des liaisons** selon un format du standard, stockée une fois attribuée, comme dans EPLAN.

**Macros** (remplacent les armoires types ; fait : [format](format-profil.md#macros), [modèle implémenté](modele-de-donnees.md#macros)) :
- macro de fenêtre ou de page : un extrait de page avec ses appareils, sous forme de fichier dans le profil ;
- variantes de représentation ;
- objets de remplacement avec jeux de valeurs (paramètres) ;
- une macro insérée est **copiée**, mais garde un lien vers sa macro : la **mise à jour des macros insérées** (« Makros aktualisieren ») dit ce qui est périmé et remplace le contenu posé, en gardant les repères attribués, les valeurs des variables et la position (choix champ par champ des valeurs changées des deux côtés) ;
- une macro se tourne et se retourne entière à l'insertion ; son bord de macro peut être posé avec elle, et des objets hors du bord peuvent lui être affectés à la main.

**Rapports** : un gabarit de rapport (formulaire) produit soit des pages de rapport dans le projet, soit un fichier (Excel, CSV, étiquetage) (fait : [format](format-profil.md#formulaires-de-rapport-pages), [modèle implémenté](modele-de-donnees.md#pages-et-représentation), PDF navigable avec signets par structure et hyperliens vers un site ou un document, comme l'export PDF d'EPLAN).
- Rapports visés : nomenclature, liste d'appareils, liste de liaisons, plan de bornier, plan de câble, sommaire, liste des révisions.

**Contrôles** : schéma de contrôle réglable dans le standard — chaque message activé ou non, avec sa gravité (fait : [format](format-profil.md#contrôles), [modèle implémenté](modele-de-donnees.md#contrôles-constats)).

**Traduction** : dictionnaire du profil et traduction des textes multilingues du projet (fait : [format](format-profil.md#dictionnaire), [modèle implémenté](modele-de-donnees.md#traduction-dictionnaire)).

## Ordre de reconstruction

1. Retraits : statut des articles, règles d'accessoires (remplacées par des listes fixes), registre de noms, classification.
2. Structure et pages : repères de structure, Page (fusion Document/Folio), appareil rattaché au projet par sa structure. Suppression de Site, Installation, Local, Client, Affaire et Armoire.
3. Autoconnecting et symboles de liaison ; points de définition de liaison ; numérotation des liaisons.
4. Borniers (une borne = une fonction principale désignée), ponts.
5. Boîte noire.
6. Macros, en remplacement des armoires types.
7. Câbles, rapports en pages, PDF.
8. Fiches, automates, implantation 2D.

Les étapes 1 à 8 sont faites.

La base n'est pas en production : les migrations repartent d'une migration initiale v0.2 (`0001_v02`), puis s'enchaînent jusqu'à `0052` ([liste](modele-de-donnees.md)). La base de développement est recréée.
