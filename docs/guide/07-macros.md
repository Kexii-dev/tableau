# Macros

Une macro est un morceau de schéma réutilisable du profil : un départ moteur, un raccordement de capteur. Comme dans
EPLAN, elle peut avoir des **variantes** (A, B…) et des **jeux de valeurs** (24 V, 230 V) qui remplissent ses
textes et ses articles.

## Insérer une macro

1. **Insertion › Insérer une macro…** ouvre l'onglet **Macros** du panneau gauche.
2. Choisissez la **macro**, sa **variante**, son **jeu de valeurs**, la **rotation** et, si besoin, « Miroir
   (macro retournée) ».
3. Options : « Insérer aussi le bord de macro » (le cadre de la macro reste sur la page) et « Reprendre les adresses
   automate ».
4. « Insérer », puis un clic sur la page : la macro est posée à partir de son point d'insertion.
   <kbd>Échap</kbd> abandonne.

Les repères déjà pris dans le projet sont **renumérotés** à l'insertion (`-K1` devient `-K2`), et le message le dit.

## Suivre les macros insérées

Chaque insertion garde son lien avec sa macro. La liste « Macros insérées » de l'onglet Macros dit si elle est à
jour ou périmée (la macro du profil a changé depuis). Clic droit sur une insertion :

- « Aller à la page » ;
- « Mettre à jour » : refait l'insertion sur la nouvelle macro ;
- « Variante et jeu de valeurs… » : **échange la variante** (une autre de même représentation, par exemple la
  verticale contre l'horizontale), choisit un **autre jeu de valeurs** (24 V → 48 V) ou change les **valeurs des
  variables**, comme l'objet de remplacement et « Variante tauschen » d'EPLAN. La macro est reposée au même endroit ;
  les repères et ce que vous avez changé dans le projet restent (en cas de conflit, la même fenêtre que la mise à
  jour vous laisse choisir). Un autre jeu efface les valeurs saisies à l'insertion, sauf celles que vous changez
  dans la même fenêtre ;
- « Détacher… » : le contenu reste, le lien est oublié.

« Mettre à jour les macros » met à jour toutes les insertions périmées.

**Objets de remplacement sur la page.** Une macro de fenêtre ou de symbole dont la macro a des jeux de valeurs ou des
variables montre sur sa page une **ancre** verte, en haut à gauche de son point d'insertion, comme l'objet de
remplacement d'EPLAN. Un clic sur l'ancre **sélectionne les objets associés** (ceux que la macro a posés et qui sont
encore là) ; un double-clic ouvre « Variante et jeu de valeurs… » pour lui **affecter un autre jeu de valeurs** ; le
clic droit propose aussi « Mettre à jour » et « Détacher… » (l'ancre disparaît, le contenu reste). L'ancre est un objet
d'édition : elle n'est ni imprimée ni exportée, et **Affichage › Objets de remplacement** la masque ou la montre (comme
le calque des objets de remplacement d'EPLAN). En ligne de commande : `tableau macro inserees … --remplacements`.

## Créer une macro

1. **Insertion › Bord de macro** (<kbd>K</kbd>) : cliquez deux coins autour du schéma à reprendre, puis le point
   d'insertion.
2. Sélectionnez le bord : <kbd>E</kbd> lui donne son nom et sa variante, <kbd>O</kbd> ajoute ou retire des objets à la
   main.
3. <kbd>Entrée</kbd> (ou clic droit › « Créer la macro ») crée la macro. La fenêtre qui s'ouvre propose
   « Enregistrer dans le profil » ou « Télécharger » le fichier de la macro.

Un contenu posé à la main avant la macro peut lui être rattaché : sélectionnez-le, clic droit › « Rattacher à une
macro… ».

## Macros de symbole

Un article peut proposer des **macros de symbole** (un appareil dessiné avec ses textes et ses bornes). Elles
apparaissent dans la fenêtre « Sélection de symboles » quand vous posez une fonction de cet article.
