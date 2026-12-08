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

Au figeage, la fenêtre demande le **motif de la modification** des pages révisées (facultatif), comme la fenêtre
« Description de la modification de page » d'EPLAN.

L'indice suit la règle du profil : 0.1, 0.2… en brouillon, puis 1.0, 1.1… Le profil peut aussi compter en
**lettres** (A, B, C… Z, AA, comme les colonnes d'un tableur, ou avec ses propres lettres), et se passer du chiffre
après le point : avec le format `{majeur}` seul, chaque révision validée prend la lettre suivante et un brouillon n'a
pas d'indice publié (voir « Révision » dans le format du profil).

## Révision de chaque page

Chaque page a son propre **indice** : il monte quand la page a été modifiée depuis la dernière révision figée. Le
cartouche l'affiche. Sous « Révision de la page » : l'historique de la page, « Vérifier la page »,
« Valider la page », et « Vérifié / validé… » pour corriger ces mentions à la main.

« Description de la modification… » donne à la page sa propre **description** et son **motif** dans sa dernière
révision figée (« le bornier X2 est passé à 2,5 mm² », « demande du client »). Sans description, la page reprend celle
de la révision. On peut les corriger plus tard ; l'indice, lui, ne change plus. Le cartouche les affiche
(`page.revision.description`, `page.revision.motif`), la liste des révisions de page aussi.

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

## Commentaires de relecture

Un **commentaire** est une remarque posée sur une page : il ne fait pas partie du schéma (pas de nuage, pas de
nouvel indice, rien dans les rapports ni dans le PDF). **Insertion › Commentaire** propose trois formes :

- **Commentaire** : cliquez où le poser, puis tapez le texte ;
- **Commentaire en rectangle** : cliquez deux coins, puis tapez le texte (facultatif) ;
- **Commentaire en polygone** : cliquez les sommets, double-cliquez ou appuyez sur Entrée pour finir.

Le commentaire apparaît comme une bulle orange ; il devient vert une fois accepté ou terminé, gris s'il est rejeté
ou annulé. Survolez-le pour lire son texte et ses réponses ; double-cliquez pour ses **propriétés** : auteur, dates
de création et de modification, texte, **état de relecture** (sans état, en cours, accepté, rejeté, annulé,
terminé) et une **réponse** à ajouter. Le clic droit propose aussi « Répondre… », l'état de relecture et
« Supprimer le commentaire ». Comme toute modification, un commentaire s'annule par Ctrl+Z.

**Outils › Commentaires › Commentaires…** ouvre la liste de tous les commentaires du projet, filtrée par état. Un
clic ouvre la page du commentaire, un double-clic ses propriétés. « Supprimer les commentaires… » efface d'un coup
ceux de l'état choisi (ou tous), par exemple à la fin d'une relecture.

### Relecture par PDF

Un relecteur sans tableau peut annoter le PDF du projet :

1. exportez le projet en PDF (**Fichier › Exporter › PDF du projet**) et envoyez-le ;
2. le relecteur ajoute ses notes, rectangles, surlignages ou polygones dans son lecteur PDF (Acrobat Reader,
   Okular, le lecteur de Firefox…), puis renvoie le fichier ;
3. **Outils › Commentaires › Commentaires d'un PDF relu…** (ou **Fichier › Importer**) reprend ses annotations comme
   commentaires, sur la bonne page, avec leur auteur, leurs réponses et leur état de relecture.

Chaque page du PDF exporté par tableau porte la référence de sa page : l'import la retrouve même si des pages ont été
ajoutées depuis. Un PDF venu d'ailleurs est lu page par page dans l'ordre du projet. Un second import du même PDF
saute ce qui l'a déjà été ; si le projet a déjà des commentaires importés d'un PDF, tableau demande s'il faut les
remplacer ou ajouter les nouveaux.

## En ligne de commande

```
uv run tableau --acteur moi revision creer demo DEMO "Modification client" --evenement validation
uv run tableau --acteur moi revision figer demo DEMO
uv run tableau revision comparer demo DEMO --de 1.0 --a 1.1
```

La première révision validée porte le numéro 1.0, la suivante 1.1 : la comparaison demande donc deux révisions
figées. Sans `--evenement`, la révision est un brouillon (0.1, 0.2…).

Description et motif d'une page révisée, commentaires :

```
uv run tableau --acteur moi revision figer demo DEMO --motif "demande du client"
uv run tableau --acteur moi revision decrire demo DEMO =A1+S01/2 --description "bornier X2 en 2,5 mm²"
uv run tableau --acteur moi commentaire ajouter demo DEMO =A1+S01/2 "section à vérifier" --x 120 --y 80
uv run tableau commentaire lister demo DEMO --statut en_cours
uv run tableau --acteur moi commentaire importer demo DEMO projet-relu.pdf
uv run tableau --acteur moi commentaire supprimer demo DEMO --statut termine
```
