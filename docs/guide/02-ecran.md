# L'écran

L'éditeur est rangé comme un logiciel de bureau : une barre de menus, une barre d'outils, un panneau à gauche, la page
au centre, un panneau à droite et une barre d'état en bas.

![L'éditeur sur une page de schéma](images/schema.jpg)

## La barre de titre et les menus

En haut à gauche : le code et le titre du projet, puis la page ouverte. Un clic sur le nom du projet ouvre son menu
(accueil, ouvrir, nouveau projet depuis un modèle, projets
récents, propriétés). Les flèches ◀ ▶ passent à la page précédente ou suivante.

Les menus suivent l'ordre habituel :

| Menu | Ce qu'on y trouve |
|---|---|
| Fichier | projets, pages, importer, exporter |
| Édition | annuler, presse-papiers, sélection, supprimer au clic, édition en masse, recherche |
| Affichage | zoom, grille et son pas, nuages de révision, vue 3D, langue, thème |
| Insertion | les outils de dessin, l'implantation, un nouvel appareil, une macro |
| Projet | repères de structure, révisions, rapports, numérotation, propriétés |
| Outils | contrôles, traduction, comparaison de révisions, utilisateurs |
| Fenêtre | panneaux, navigateurs, onglets des pages |
| Aide | raccourcis clavier, ce guide, version |

Une entrée grisée existe, mais ne peut pas servir maintenant : survolez-la, l'info-bulle dit pourquoi (lecture seule,
page verrouillée, rien de sélectionné…).

Au clavier : <kbd>Alt</kbd> ou <kbd>F10</kbd> donne la main à la barre de menus, les flèches s'y déplacent,
<kbd>Entrée</kbd> choisit, <kbd>Échap</kbd> ferme.

## La recherche

Le champ en haut à droite (<kbd>Ctrl+K</kbd>) trouve une commande, une page, un repère d'appareil ou un projet.
Tapez quelques lettres (« nomencl », « -K1 », « révis ») et <kbd>Entrée</kbd>. C'est souvent le plus rapide quand
on ne sait plus dans quel menu se trouve une commande.

Un appareil trouvé mène à sa fonction principale (la bobine d'un relais, par exemple) : la page s'ouvre et l'appareil
est sélectionné. La dernière ligne, « Filtrer les appareils », filtre plutôt le navigateur d'appareils.

## Rechercher et remplacer dans le projet

**Édition › Rechercher dans le projet…** (<kbd>Ctrl+F</kbd>) ouvre l'onglet **Résultats** du panneau gauche, comme la
recherche d'EPLAN. Tapez le terme et **Chercher** : tableau parcourt les repères d'appareil (et les clés
d'interruption), les textes de fonction et d'appareil dans chaque langue, les propriétés libres (appareils,
fonctions, pages, projet), les adresses et mnémoniques automate, les textes libres, les numéros de liaison, les noms
de potentiel, les descriptions des pages et des révisions. « Chercher dans » limite la recherche à certaines de ces
catégories ; « Page ouverte seulement » à la page affichée.

Le terme est trouvé n'importe où dans le texte, sans tenir compte des majuscules ; cochez « Respecter la casse » ou
« Mot entier » au besoin. Les jokers d'EPLAN marchent : `*` pour plusieurs caractères (`pomp*`), `?` pour un seul
(`-K?`) ; un `*` ou un `?` à chercher tel quel s'écrit entre crochets (`[*]`).

Chaque ligne de la liste donne l'objet (repère ou page), la propriété, la valeur trouvée et la page. Un clic ouvre la
page et sélectionne l'objet. Une valeur grisée ne peut pas être remplacée : une révision figée, ou la description
d'une page de rapport.

« Trier par » range la liste par ordre du projet (pages dans l'ordre, objets de haut en bas), par objet, par
propriété, par valeur ou par page ; « Ordre inverse » la retourne. Les numéros se suivent par valeur (`-K2` avant
`-K10`). **Édition › Exporter les résultats (CSV)** (ou le bouton de l'onglet) télécharge la liste dans cet ordre :
objet, propriété, valeur, page et, pour une valeur grisée, la raison ; le fichier s'ouvre dans Excel. En ligne de
commande : `tableau rechercher demo P1 pompe --tri valeur --csv > resultats.csv`.

**Édition › Remplacer…** (<kbd>Ctrl+H</kbd>, ou le bouton de l'onglet) demande le terme et le texte de remplacement,
puis remplace dans les résultats cochés ou dans tous. Seul le terme trouvé change, dans la langue où il a été trouvé :
les traductions ne bougent pas. C'est une seule opération : <kbd>Ctrl+Z</kbd> défait tout le remplacement. Un objet
que vous ne pouvez pas modifier (page ou appareil verrouillé par un collègue, droit manquant, repère refusé par le
standard ou déjà pris) reste tel quel et s'affiche en tête de la liste avec la raison.

La liste suit le projet : après <kbd>Ctrl+Z</kbd> ou <kbd>Ctrl+Y</kbd>, ou une modification faite par un collègue, la
recherche se relance d'elle-même (les résultats cochés qui restent le restent), sans déplacer le curseur.

## La barre d'outils

De gauche à droite : nouvelle page et ouvrir un projet, annuler et rétablir, la sélection, les outils de la page, le zoom, puis
à droite l'action principale (sur un schéma : **Exporter PDF**). Les outils changent avec le type de page : sur une
page d'implantation, vous avez l'armoire, la plaque, les rails, les goulottes. Survolez un bouton : l'info-bulle donne
son nom et sa touche.

## Le panneau gauche

Cinq onglets :

- **Projet** : l'arborescence des pages, rangées par repère de structure, le bouton « + Nouvelle page » et les vues du
  projet (implantation de l'armoire, rapports). « Liste » montre les pages en tableau, comme la vue liste du
  navigateur de pages d'EPLAN : une ligne par page (page, description, type ; structure, numéro, formulaire, échelle au
  choix dans « Colonnes »), triée d'un clic sur un en-tête et filtrée ; un clic ouvre la page, le clic droit donne son
  menu. « Arbre » revient à l'arborescence ; le choix est retenu.
- **Navigateurs** : les appareils (en arbre ou en liste), et selon la page le navigateur d'implantation, puis les
  navigateurs de nomenclature (articles du projet et fournitures), de câbles, de fiches, de bus et des potentiels.
- **Macros** : insérer une macro du profil et suivre les macros déjà insérées.
- **Insertion** : le centre d'insertion (symboles, articles, macros, favoris) ; voir [Poser un symbole d'abord](04-symboles-et-appareils.md#poser-un-symbole-d-abord).
- **Résultats** : rechercher et remplacer dans le projet (voir ci-dessus).

**Fenêtre › Navigateurs** ouvre directement un navigateur. **Fenêtre › Panneau gauche** et
**Fenêtre › Panneau droit** les replient ou les rouvrent ; leur largeur se règle en tirant leur bord.
**Fenêtre › Réinitialiser la disposition** remet tout en place.

## La page et ses onglets

Chaque page ouverte a son onglet au-dessus de la page. Un clic dans l'arborescence remplace la page de l'onglet actif ;
<kbd>Ctrl</kbd> + clic ou le clic du milieu l'ouvre dans un nouvel onglet. Passez d'un onglet à l'autre avec
<kbd>Ctrl+Tab</kbd> et fermez avec <kbd>Ctrl+W</kbd>. Dans un navigateur web qui garde ces touches pour lui, prenez
<kbd>Alt+PgDn</kbd>, <kbd>Alt+PgUp</kbd> et <kbd>Alt+W</kbd>. Le clic droit sur un onglet propose aussi « Fermer les
autres onglets » et « Déplacer à gauche / à droite » (<kbd>Ctrl+Maj+←</kbd> / <kbd>Ctrl+Maj+→</kbd>).

Pour se déplacer sur la page : la molette zoome autour du pointeur, le bouton du milieu ou <kbd>Alt</kbd> + glisser déplace
la vue, <kbd>PgUp</kbd> et
<kbd>PgDn</kbd> changent de page. **Affichage › Ajuster à la fenêtre** montre la page entière.

## Le panneau droit

- **Propriétés** : ce qui est sélectionné (repère, type, article, renvois), ou la page quand rien ne l'est.
- **Contrôles** : les messages du contrôle du projet. Voir [Contrôles](11-controles.md).

## La barre d'état

De gauche à droite :

- le mode : « Écriture » et votre nom, « Lecture seule », ou la page verrouillée par un collègue ;
- la page et sa position dans le projet (un clic montre les pages) ;
- la position du pointeur en mm (en mm réels sur une implantation) ;
- l'accrochage à la grille (un clic règle la grille et son pas) et le zoom ;
- l'outil en cours et ce qu'il attend de vous (« Cliquer sur la page pour placer… ») ;
- la sélection, le nombre d'erreurs et d'avertissements du contrôle ;
- « Enregistré » : chaque modification part tout de suite au serveur, il n'y a pas de bouton Enregistrer ;
- la langue de l'interface.

## Menus contextuels

Le clic droit sur un objet ouvre son menu : l'objet visé en tête, l'action principale en gras (c'est aussi celle du
double-clic), la touche à droite de chaque entrée, **Supprimer** en dernier et en rouge. Au clavier :
<kbd>Maj+F10</kbd> ou la touche <kbd>Menu</kbd>.

![Menu contextuel d'un relais](images/menu-contextuel.jpg)

## Thème et langue

**Affichage › Thème** choisit le thème clair, le thème sombre ou celui du système. La page reste toujours une feuille
blanche. **Affichage › Langue** passe l'interface en français, en allemand ou en anglais ; la langue des textes du
projet ne change pas (voir [Traduction](12-traduction.md)).

![Le menu Affichage](images/menu-affichage.jpg)

## Raccourcis clavier

**Aide › Raccourcis clavier** donne la liste complète, tirée des menus. Les plus utiles :

| Touche | Action |
|---|---|
| <kbd>Ctrl+Z</kbd> / <kbd>Ctrl+Y</kbd> | annuler / rétablir |
| <kbd>Ctrl+X</kbd> <kbd>Ctrl+C</kbd> <kbd>Ctrl+V</kbd> <kbd>Ctrl+D</kbd> | couper, copier, coller, dupliquer |
| <kbd>Suppr</kbd> | supprimer la sélection |
| <kbd>Ctrl+A</kbd> | tout sélectionner sur la page |
| <kbd>Ctrl+B</kbd> | point de coupure (interrompre une liaison de l'autoconnexion) |
| <kbd>Ctrl+K</kbd> | rechercher |
| <kbd>Ctrl+F</kbd> / <kbd>Ctrl+H</kbd> | rechercher / remplacer dans le projet |
| <kbd>S</kbd> | outil de sélection |
| <kbd>Échap</kbd> | quitter l'outil en cours |
| <kbd>R</kbd> / <kbd>M</kbd> | pivoter / miroir de l'objet choisi |
| <kbd>Tab</kbd> | variante suivante du symbole |
| <kbd>F2</kbd> | renommer le repère de l'appareil choisi |
| <kbd>PgUp</kbd> / <kbd>PgDn</kbd> | page précédente / suivante |
| <kbd>F1</kbd> | ce guide |

Les lettres seules choisissent un outil de dessin : <kbd>A</kbd> angle, <kbd>J</kbd> dérivation en T, <kbd>F</kbd>
ligne de liaison, <kbd>B</kbd> boîte noire, <kbd>W</kbd> câble, <kbd>I</kbd> interruption, <kbd>P</kbd> potentiel,
<kbd>T</kbd> texte… Elles sont toutes dans le menu **Insertion**.
