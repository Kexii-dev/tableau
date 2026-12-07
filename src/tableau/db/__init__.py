"""Persistance (SQLAlchemy 2, PostgreSQL en service, SQLite pour les tests)."""

from tableau.db import journal as _journal  # noqa: F401  (branche le journal automatique)
from tableau.db import projets as _projets  # noqa: F401  (relations entre modules)
from tableau.db import schemas as _schemas  # noqa: F401  (modèles des schémas)
from tableau.db import messages as _messages  # noqa: F401  (gestion des messages)
from tableau.db import annulation as _annulation  # noqa: F401  (annuler / rétablir de l'éditeur)
