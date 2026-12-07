"""Écriture YAML des fichiers d'un profil (standard, bibliothèque, macros, dictionnaire) : un seul réglage pour tous.

`yaml.safe_dump(..., allow_unicode=True)` écrit U+0085 (NEL, « … » de cp1252 décodé en latin-1) tel quel, dans une
chaîne simple ou entre apostrophes : PyYAML le relit comme un saut de ligne, replié en espace. Une chaîne qui le
contient est donc écrite entre guillemets, où l'émetteur l'échappe (`\\N`). Les autres chaînes gardent leur rendu
habituel : un fichier ordinaire s'écrit octet pour octet comme avant.
"""

from __future__ import annotations

from typing import Any

import yaml

_A_ECHAPPER = ("\x85",)
"""Caractères qui ne survivent pas à l'aller-retour hors guillemets (U+2028 et U+2029, eux, reviennent intacts)."""


class _Ecrivain(yaml.SafeDumper):
    pass


def _chaine(ecrivain: yaml.SafeDumper, texte: str) -> yaml.ScalarNode:
    if any(c in texte for c in _A_ECHAPPER):
        return ecrivain.represent_scalar("tag:yaml.org,2002:str", texte, style='"')
    return ecrivain.represent_str(texte)


_Ecrivain.add_representer(str, _chaine)


def texte_yaml(donnees: Any, largeur: int | None = 120) -> str:
    """Texte YAML de `donnees` (Unicode lisible, clés dans l'ordre reçu) qui se relit à l'identique par
    `yaml.safe_load`. `largeur` : longueur de ligne visée (None : celle de PyYAML, 80)."""
    return yaml.dump(donnees, Dumper=_Ecrivain, allow_unicode=True, sort_keys=False, width=largeur)
