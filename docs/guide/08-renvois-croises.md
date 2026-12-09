# Renvois croisés

Les renvois croisés se calculent seuls : vous n'avez rien à saisir. Ils suivent le cadre de la page (colonnes, ou
lignes pour un cadre horizontal comme en NFPA). Un objet posé **hors du cadre** (dans la marge) n'a pas de colonne :
son renvoi ne donne que la page (`/12`), comme dans EPLAN.

## Bobine et contacts

Quand la bobine de `-K1` est sur la page 2 et un de ses contacts sur la page 4 :

- sous la bobine, l'**image des contacts** liste les contacts de `-K1` avec la page et la colonne où chacun est
  dessiné (`/4.3`) ;
- à côté du contact, le renvoi montre où est la bobine (`/2.5`).

L'image des contacts suit l'article de l'appareil et la forme prévue par le symbole de la bobine.

## Régler l'affichage d'un renvoi

Sélectionnez le symbole et tapez <kbd>Q</kbd> (ou clic droit › « Renvois croisés… ») : l'affichage des renvois
(automatique, toujours, jamais) et le repère affiché.

## Renvoi de paire

Une fonction peut être dessinée une seconde fois pour la lisibilité, par exemple un contact repris sur la page du
moteur. Sélectionnez ce second symbole et tapez <kbd>V</kbd> (« Renvoi de paire ») : il renvoie à la représentation
câblée, qui lui renvoie. Il ne crée ni liaison, ni seconde ligne de nomenclature.

## Interruptions

Deux interruptions de même clé se renvoient l'une à l'autre (voir [Liaisons](05-liaisons-et-potentiels.md#interruptions)).
Quand une clé revient sur plus de deux pages, deux façons de renvoyer, comme dans EPLAN :

- **En chaîne** (par défaut) : les interruptions vont par paires, dans l'ordre des pages puis de gauche à droite — la
  première avec la deuxième, la troisième avec la quatrième… Une dernière restée seule renvoie à celle qui la précède.
- **En étoile** : clic droit sur une interruption › « Source d'étoile ». Elle liste toutes les autres, qui ne
  renvoient plus qu'à elle. Une seule source par clé : s'il y en a plusieurs, la première compte et le contrôle
  `schema.interruption_etoile` signale les autres. Décocher la case rend la chaîne.

« Afficher tous les renvois » (même menu) fait lister à une interruption toutes les autres de sa clé, quel que soit le
mode — utile sur la première flèche d'une chaîne. En ligne de commande :
`tableau liaisons interruption PROFIL PROJET PAGE X Y --etoile oui|non --tous oui|non` (avec `--cle`, pose
l'interruption si elle n'existe pas) affiche les renvois de toute la clé.

Les projets créés avant cette version gardent leurs renvois « tous vers tous » : leurs interruptions dont la clé
revient plus de deux fois ont reçu « Afficher tous les renvois ».

## Naviguer par les renvois

- Clic droit sur un symbole › « Aller à » : toutes les représentations de l'appareil, avec leur page, puis
  l'implantation et le navigateur.
- Dans le navigateur d'appareils, les numéros de page à côté d'une fonction (`/2 /4`) mènent à chaque symbole.
- Dans le PDF exporté, les renvois sont des liens cliquables (voir [Exporter](13-exports.md)).

## Vues d'ensemble

Une page de type **vue d'ensemble** montre un appareil en entier (un automate, un moteur) en représentation
« vue d'ensemble » : elle renvoie aux pages où chaque point est câblé, et réciproquement, sans créer de liaison.
Pour un automate, « Vue d'ensemble… » de la fenêtre de la carte la pose sur une page.
