# Révisions et travail à plusieurs

## Révisions du projet

Une **révision** est un état du projet daté et nommé (1.0 « Première édition », 1.1 « Modification client »). On
l'ouvre, on travaille, puis on la **fige** : son contenu ne bouge plus et reste consultable et comparable.

**Projet › Révisions…** ouvre la fenêtre des révisions.

![La fenêtre des révisions](images/dialogue-revisions.jpg)

Sous « Révision du projet » :

- la liste des révisions, figées ou en cours ;
- « Nouvelle révision » ouvre la suivante ;
- « Figer la révision » fige celle en cours (il faut le droit de figer) ;
- « Viser… » appose un visa (établi, vérifié, approuvé…, selon le profil) ;
- « Vérifier la révision » et « Valider la révision » inscrivent qui a vérifié et validé, et quand.

## Révision de chaque page

Chaque page a son propre **indice** : il monte quand la page a été modifiée depuis la dernière révision figée. Le
cartouche l'affiche. Sous « Révision de la page » : l'historique de la page, « Vérifier la page »,
« Valider la page », et « Vérifié / validé… » pour corriger ces mentions à la main.

## Nuages de révision

« Afficher les nuages de révision » (ou **Affichage › Nuages de révision**) entoure d'un nuage tout ce qui a changé
depuis la dernière révision figée, avec l'indice de la révision. Les nuages vont aussi dans le PDF.

## Comparer deux révisions

Sous « Comparer » (ou **Outils › Comparer des révisions…**) : choisissez « De » et « À » (une révision figée, ou
l'état courant), puis « Comparer ». Le tableau liste chaque différence : nature (ajout, suppression, modification),
type d'objet, objet, propriété, valeur avant et après.

## Travailler à plusieurs

Plusieurs dessinateurs peuvent ouvrir le même projet en même temps, chacun dans son navigateur.

- **La page ouverte vous est réservée.** Un collègue qui l'ouvre la voit en lecture seule : la barre d'état dit
  « Verrouillée par » et votre nom. Dès que vous changez de page ou fermez l'onglet, elle redevient libre.
- Les **modifications des autres** arrivent seules : un message signale ce qui a changé, et « Recharger » remet
  l'écran à jour quand il le faut.
- Si deux personnes touchent le même objet, la fenêtre **Conflit multi-utilisateur** dit qui le tient et depuis
  quand. Avec le droit de reprendre un verrou, « Reprendre et enregistrer » passe outre ; sinon, fermez : la page
  s'ouvre en lecture seule.
- Chacun **annule ses propres opérations** seulement (voir [Annuler et rétablir](16-annuler.md)).

Pour réserver un projet ou une page plus longtemps (ici 720 minutes, une nuit) :

```
uv run tableau --acteur paul verrou prendre demo DEMO --page =A1+S01/3 --duree 720 --note "reprise du départ"
uv run tableau verrou lister demo DEMO
uv run tableau --acteur paul verrou liberer demo DEMO --page =A1+S01/3
```

## En ligne de commande

```
uv run tableau --acteur moi revision creer demo DEMO "Modification client" --evenement validation
uv run tableau --acteur moi revision figer demo DEMO
uv run tableau revision comparer demo DEMO --de 1.0 --a 1.1
```

La première révision validée porte le numéro 1.0, la suivante 1.1 : la comparaison demande donc deux révisions
figées. Sans `--evenement`, la révision est un brouillon (0.1, 0.2…).
