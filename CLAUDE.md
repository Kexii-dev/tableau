# Consignes pour les agents

## Interface de l'éditeur

- Refonte terminée (étapes 1 à 7 du § 10 de [`docs/ui/refonte-interface.md`](docs/ui/refonte-interface.md)) : toute évolution de l'interface suit ses règles (barre de menus, registre d'actions, menus contextuels, écran d'accueil). Maquettes de référence dans `docs/ui/maquettes/`.

## Tests

- `pytest -n auto` est plafonné à 6 workers (`tests/conftest.py`, variable `TABLEAU_TEST_WORKERS`). Ne pas passer de nombre plus grand.
- Ne jamais lancer deux suites complètes en même temps (SQLite et PostgreSQL l'une après l'autre, pas en arrière-plan en parallèle) : le 17/11/2026 cela a saturé la mémoire et gelé la machine.
