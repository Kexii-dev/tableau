# Décisions techniques du lot 1 (2026-11-09)

Une ligne de justification par choix.

| Choix | Pourquoi |
|---|---|
| **Python 3.12+**, paquet `src/tableau` géré par **uv** | Pile connue, outillage rapide ; le moteur de standard est surtout de la manipulation de données. |
| **Pydantic v2** pour le schéma du profil | Validation stricte (`extra="forbid"`) et messages d'erreur lisibles pour les référents qui écrivent le YAML. |
| **YAML**, un dossier par profil | Lisible, commenté, relu en revue de code dans le dépôt de l'organisation. |
| **SQLAlchemy 2 + Alembic**, **PostgreSQL** en service, **SQLite** pour les tests | Types portables (`Uuid`, JSON → JSONB) : tests rapides sans service, mêmes migrations partout. |
| Contenu d'une version du standard stocké **en un document JSON** avec son empreinte | La version est figée et lue d'un bloc ; normaliser en tables n'apporte rien tant que rien ne s'y joint. Les listes en tables viendront si l'interface les édite. |
| **Journal automatique** sur `before_flush` | Impossible d'écrire sans acteur ni sans trace ; l'immuabilité des versions publiées est gardée au même endroit. |
| Évaluateur d'expressions **sur liste blanche** (AST) | Les formules (`ceil_norm(I/3)`, plus tard les quantités d'accessoires) viennent des profils : aucun `eval`. |
| Le **registre des noms** ne réattribue pas un nom libéré | Un nom d'hôte libéré peut survivre dans le DNS, la supervision ou des schémas : la réutilisation doit rester un choix humain. |
| Numérotation des repères : **premier numéro libre** par défaut | Réglable par le standard (`suivant_max`). |
| Conversion des anciens repères : **proposition** de renumérotation en cas de collision, signalée par un avertissement | La décision finale reste humaine (cadrage, réponse 4). |
| Pas d'API HTTP ni d'interface au lot 1 | La ligne de commande suffit à charger et contrôler un profil ; l'API (FastAPI) arrive avec les projets (lot 3). |
