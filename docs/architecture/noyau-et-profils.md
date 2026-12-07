# Noyau et profils

**tableau** est une alternative open source à **EPLAN Electric P8** : une webapp pour concevoir des tableaux électriques de commande, de distribution et de télécommunication.

Deux principes :
- **le programme suit EPLAN** ; une organisation adapte son profil au programme, jamais l'inverse ;
- **le noyau est générique, et chaque organisation y applique un profil.**

## Le noyau (ce dépôt, AGPL-3.0)

- **Modèle de données** ([implémenté](modele-de-donnees.md), [cible v0.2](modele-v0.2-eplan.md)) : projet, repères de structure, appareil, fonction, article de fonction, point de connexion, page, représentation graphique, révision. Liaisons, potentiels et renvois sont calculés.
- **Moteur de standard**, piloté par des données :
  - règle de repérage (IEC 81346 ou autre) ;
  - table des lettres de classe ;
  - règles de couleurs et de sections des conducteurs ;
  - gabarit du nom de potentiel ;
  - règle d'indice de révision et étapes de visa ;
  - gabarits de cartouche et d'export.
- **Bibliothèque** : articles (avec modèle de fonctions et liste fixe d'accessoires), ensembles, fabricants, fournisseurs et offres, identifiants (GTIN, numéros nationaux…), définitions de fonction, symboles, macros de fenêtre et de page (variantes, objets de remplacement, jeux de valeurs).
- **Schéma** : pages typées, symboles placés, symboles de liaison, autoconnecting, points de définition de liaison et numérotation des liaisons, renvois et image des contacts calculés, contrôles, rendu SVG, éditeur dans le navigateur.
- **Rapports** : nomenclature, liste de liaisons, plan de bornes, étiquettes, par gabarits du profil ; formats enfichables (xlsx et csv intégrés).
- Faits ensuite, dans l'ordre du [modèle v0.2](modele-v0.2-eplan.md#ordre-de-reconstruction) : borniers complets, câbles, rapports en pages et PDF, fiches, automates, implantation 2D, puis Pro Panel (routage des fils, usinages, 3D en glTF et STEP). Plus tard : module Fabrication, calculs (IEC 60364).

## Les profils (hors de ce dépôt)

Un profil fournit les **valeurs** d'une organisation ([format](format-profil.md)) :
- son standard (repérage et numérotation des repères, lettres, conducteurs, potentiel, liaisons, révision, cartouches, gabarits d'export, formulaires de rapport, schémas de contrôle, automates, routage, usinage) ;
- sa bibliothèque (articles, fabricants, fournisseurs, schémas d'identifiants, définitions, symboles, macros, dictionnaire de traduction, modèles 3D) ;
- ses projets de base (`projets_base/`, au format d'échange XML).

Un profil est **une donnée, pas un fork** : il se charge dans le noyau, versionné.

Ce qu'EPLAN ne connaît pas ne va pas dans le noyau. Une donnée propre à une organisation (nom d'hôte, acheteur, état neuf ou existant…) devient une **propriété libre** de l'appareil, de la page ou du projet ; le cartouche et les rapports la lisent par son nom.

**Règle :** aucune donnée propre à une organisation dans ce dépôt (ni nom, ni site, ni personne). L'exemple [`exemples/profil-demo/`](../../exemples/profil-demo/) est fictif.

Les fondements de ces choix sont dans [`docs/recherche/`](../recherche/) et dans l'[inventaire EPLAN](inventaire-eplan.md).
