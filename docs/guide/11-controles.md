# Contrôles

tableau contrôle le projet en continu, comme la vérification de projet d'EPLAN : repères en double, points de
connexion libres, câbles sans conducteur affecté, bornes sans article, adresses automate en double, objets
d'implantation qui se chevauchent… Les contrôles **avertissent** ; ils n'empêchent pas de dessiner (sauf une erreur
de la vérification en ligne, voir plus bas).

## Lire les messages

Le bloc **Contrôles** du panneau droit, replié par défaut (cliquez son titre ou le compte de la barre d'état), liste
les messages du projet. Une erreur est en rouge, un avertissement en
orange. La barre d'état donne leur nombre ; un clic dessus ouvre la liste. **Outils › Contrôles et schéma de
vérification…** y mène aussi.

- Un clic sur un message (ou <kbd>Entrée</kbd>) mène à l'objet en cause, sur sa page, sélectionné : la fonction nommée
  (`-B1:2`) sinon l'appareil, le schéma avant la vue d'ensemble. Un appareil sans représentation (ou un lieu, `+S01`)
  ouvre le navigateur d'appareils filtré sur son repère.
- L'info-bulle d'un message donne la règle qui l'a produit et sa gravité.

## Limiter la liste

Comme le contrôle d'EPLAN lancé sur une partie du projet :

- clic droit sur une page de l'arborescence › « Contrôler ces pages » (les pages choisies par <kbd>Maj</kbd>+clic si
  elle en est), ou sur un niveau de structure (toutes ses pages) : la liste ne garde que les messages qui touchent ces
  pages, ceux de la page et ceux des appareils qui y sont représentés. Une ligne « Portée » le rappelle en haut de la
  liste ; son bouton « Tout le projet » rend la liste entière. Les messages du projet entier (standard, révision) et
  ceux d'un appareil qui n'est représenté nulle part n'appartiennent à aucune page ;
- la case « Limiter à la sélection » ne garde que les messages des appareils sélectionnés sur la page ou dans la
  liste du navigateur d'appareils ; sans sélection, ceux des pages choisies dans l'arborescence, sinon ceux de la page ouverte. La liste suit la sélection.

Le compte de la barre d'état reste celui du projet entier.

## Textes qui se chevauchent

Sur chaque page de schéma, la règle `schema.textes` (avertissement) signale les textes de propriétés (repère,
article, renvois, désignations des points, textes des câbles et des potentiels, textes libres) qui se
chevauchent, et ceux qu'un trait traverse : une liaison, le trait d'un symbole, un trait du dessin. Un message par
paire, par exemple « textes qui se chevauchent : "=A1+S01-X1:1" et =A1+S01-X1 ":2" » ou « le texte
=A1+S01-F1 "MCB-C10-1P" touche une liaison ». Un clic sur le message ouvre la page et sélectionne le symbole dont
le texte est en cause. **Édition › Décaler les textes** les replace (voir
[Symboles et appareils](04-symboles-et-appareils.md)). La règle se vérifie au contrôle du projet, pas en ligne.

## Choisir le schéma de vérification

La liste « Schéma » choisit le **schéma de vérification** du profil (dans le profil de démonstration : « Toutes les vérifications »,
« En cours d'étude », « Avant livraison ») : il dit quelles règles sont actives et avec quelle gravité. Un projet en cours d'étude tolère ce
qu'une livraison refuse.

## Traiter un message

Un message justifié (une borne de réserve laissée libre, un écart voulu) se **traite** : cochez sa case, ajoutez un
commentaire si vous voulez, et dites s'il est traité pour tous les schémas ou seulement pour celui-ci. Le message
reste dans la liste, grisé, avec qui l'a traité et quand ; « Masquer les traités » les cache. Décochez la case pour
le rouvrir.

## Vérification en ligne

Certaines règles se vérifient au moment de la saisie : un bandeau « Vérification en ligne » apparaît sur la page avec
les messages de la dernière modification. Selon le schéma de vérification, une erreur peut refuser la saisie
(« saisie refusée ») : rien n'est écrit, corrigez puis recommencez.

## En ligne de commande

```
uv run tableau projet controler demo DEMO
uv run tableau projet controler demo DEMO --masquer-traites
uv run tableau projet controler demo DEMO --structure +S01 --page =A1+S02/3
uv run tableau regles lister
```
