# Traduction

Il y a deux langues à ne pas confondre :

- la **langue de l'interface** (menus, messages) : **Affichage › Langue**, propre à chaque utilisateur ;
- la **langue du projet** : celle des textes dessinés sur les pages, des rapports et du PDF. Elle se choisit à la
  création du projet.

Les textes du projet (noms de pages, libellés des appareils, textes libres) sont **multilingues**, comme dans EPLAN :
chacun peut porter une valeur en français, en allemand, en anglais. La page montre la valeur dans la langue du
projet.

## Traduire le projet

**Outils › Traduire le projet** remplit les langues manquantes depuis le **dictionnaire du profil**. La fenêtre
demande :

- le **segment** : traduire l'entrée entière, phrase par phrase, ou mot par mot (par défaut : le réglage du
  standard) ;
- la **casse des traductions** : comme le dictionnaire, en majuscules, en minuscules, ou la première lettre en
  majuscule ;
- « respecter la casse » à la recherche dans le dictionnaire.

Le message final donne le nombre de textes traduits et de segments absents du dictionnaire. Le bouton « Traduire »
du bloc Contrôles fait la même chose.

## Retirer une traduction

**Outils › Retirer une traduction…** (« Übersetzung entfernen » d'EPLAN) : cocher une ou plusieurs langues ; leurs
textes sont retirés de tous les textes du projet (structures, appareils, fonctions, noms de pages, textes libres du
dessin), même ceux qui ne sont pas affichés. La langue du projet n'est pas proposée. **Édition › Annuler** les rend.
Les langues restent celles du profil : **Traduire le projet** les remplirait de nouveau depuis le dictionnaire.
Ligne de commande : `tableau projet retirer-traduction PROFIL PROJET --langue de [--simuler]`.

## Traduire à la saisie

**Outils › Traduire à la saisie** (case à cocher) : chaque texte saisi reçoit aussitôt ses autres langues, s'il est
dans le dictionnaire (« Bei Eingabe übersetzen » d'EPLAN).

**Outils › Test de saisie…** (« Testeingabe » d'EPLAN) : un texte saisi est traduit dans chaque langue de traduction
du projet, avec ses réglages (segment, casse), sans rien écrire ; une langue sans traduction montre les mots absents
du dictionnaire. La fenêtre reste ouverte pour essayer un autre texte. Ligne de commande :
`tableau dictionnaire tester demo DEMO "Arrêt d'urgence" --langue de`.

## Compléter le dictionnaire

Les textes absents du dictionnaire s'exportent en CSV, se complètent (par un traducteur, dans un tableur), puis
reviennent dans le dictionnaire du profil :

```
uv run tableau dictionnaire exporter demo DEMO --fichier a-traduire.csv --langue de
uv run tableau dictionnaire importer exemples/profil-demo a-traduire.csv
uv run tableau --acteur moi projet traduire demo DEMO
```

Options de l'import (celles du dictionnaire d'EPLAN) : `--existantes completer` (défaut : les langues du fichier
remplacent les mêmes langues, les autres restent), `--existantes ecraser` (toutes les langues du mot-clé sont
remplacées par celles du fichier) ou `--existantes garder` (une traduction présente n'est jamais changée, seules les
langues manquantes s'ajoutent) ; `--sans-nouvelles` n'ajoute aucun mot-clé nouveau.

Après l'import, rechargez le profil (`uv run tableau --acteur moi profil charger exemples/profil-demo`) pour que le dictionnaire en base soit à jour.
