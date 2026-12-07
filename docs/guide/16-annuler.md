# Annuler et rétablir

**Édition › Annuler** (<kbd>Ctrl+Z</kbd>) défait la dernière opération ; **Édition › Rétablir** (<kbd>Ctrl+Y</kbd>
ou <kbd>Ctrl+Maj+Z</kbd>) la refait. Le menu dit ce qui sera annulé : « Annuler : Déplacer 3 objets »,
« Rétablir : Coller 3 objets ». Les deux boutons fléchés de la barre d'outils font de même.

## Ce qu'il faut savoir

- La pile est **gardée par le serveur**, par projet et par utilisateur : elle survit au rechargement de la page et à
  la fermeture du navigateur.
- Elle garde les **100 dernières opérations**. Une nouvelle opération vide ce qui restait à rétablir.
- Un geste compte pour une opération : déplacer trois objets ensemble s'annule d'un coup.
- Si l'opération touchait une autre page, l'éditeur ouvre cette page pour vous montrer ce qui revient.
- On n'annule que **ses propres** opérations. Si un collègue a modifié depuis un objet de l'opération, elle ne peut
  plus être annulée : le message dit qui l'a modifié, rien n'est changé, et la pile est vidée jusqu'à cette opération
  (les plus anciennes ne s'annulent plus non plus). Une page verrouillée par un collègue refuse aussi l'annulation.
- Ne s'annulent pas : la création ou la suppression d'un projet (import XML et projet de base compris), tout ce qui
  touche une révision (nouvelle révision, figer, viser, vérifier, valider), les changements de la bibliothèque du
  profil et des utilisateurs, et une opération géante (plus de 50 000 objets).

## Les commandes faites hors de l'éditeur

Les commandes `tableau` qui modifient un projet (et la fusion d'un projet XML, l'import d'un DXF) rejoignent la même
pile : <kbd>Ctrl+Z</kbd> dans l'éditeur annule aussi une commande lancée sous le même nom d'utilisateur. Inversement,
en ligne de commande :

```
uv run tableau --acteur moi historique demo DEMO
uv run tableau --acteur moi annuler demo DEMO
uv run tableau --acteur moi annuler demo DEMO --nombre 3
uv run tableau --acteur moi retablir demo DEMO
```

`historique` montre ce qui est à annuler et à rétablir, la plus récente d'abord.
