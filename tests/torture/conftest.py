"""Campagne de torture (tests adverses avant publication, docs/torture/prompt-campagne.md).

Ces tests sont lents et volontairement agressifs : ils sont ignorés par défaut et ne tournent qu'avec
`TABLEAU_TORTURE=1`. Profils Hypothesis : `torture` (par défaut, borné) et `torture-long`
(`TABLEAU_TORTURE_PROFIL=torture-long`, pour les parseurs)."""

from __future__ import annotations

import os

import pytest

try:
    from hypothesis import HealthCheck, settings

    settings.register_profile(
        "torture", max_examples=200, deadline=None, suppress_health_check=[HealthCheck.too_slow]
    )
    settings.register_profile(
        "torture-long", max_examples=3000, deadline=None, suppress_health_check=[HealthCheck.too_slow]
    )
    settings.load_profile(os.environ.get("TABLEAU_TORTURE_PROFIL", "torture"))
except ImportError:  # Hypothesis n'est pas une dépendance du projet : `uv run --with hypothesis`
    pass

ACTIF = os.environ.get("TABLEAU_TORTURE") == "1"


def pytest_ignore_collect(collection_path, config):
    if not ACTIF and collection_path.suffix == ".py" and collection_path.name.startswith("test_"):
        return True
    return None
