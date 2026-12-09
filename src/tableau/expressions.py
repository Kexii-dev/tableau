"""Évaluateur d'expressions sûr, pour les formules du standard.

Exemples : `ceil_norm(I/3)` (section d'un conducteur DC), `ceil(nb_bornes/3)`
(quantité d'accessoires), et en mode logique `nb_bornes > 10 and nb_ponts == 0`
(condition d'une règle d'accessoire).

Seuls les nombres, les variables fournies, les opérateurs arithmétiques et une
liste blanche de fonctions sont acceptés ; le mode `logique` ajoute les
comparaisons, `and`, `or`, `not` et `a if c else b`. Aucun `eval` Python.
"""

from __future__ import annotations

import ast
import math
import operator
from collections.abc import Callable, Mapping

from tableau.constats import msg

_OPERATEURS_BINAIRES: dict[type[ast.operator], Callable[[float, float], float]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}

_OPERATEURS_UNAIRES: dict[type[ast.unaryop], Callable[[float], float]] = {
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}

_COMPARAISONS: dict[type[ast.cmpop], Callable[[float, float], bool]] = {
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
}

EXPOSANT_MAX = 1000
"""Exposant de `**` admis, en valeur absolue (`9**9**9` est refusé au lieu de figer le processus)."""
BITS_MAX = 10_000
"""Taille d'un entier calculé, en bits (environ 3000 chiffres)."""
LONGUEUR_MAX = 100_000
"""Longueur d'un texte calculé (répétition `'x'*n`, concaténation, `joindre`, `remplacer`)."""


class _TropGrand(Exception):
    """Résultat d'une fonction qui dépasserait les bornes (converti en `ErreurExpression` avec la source)."""


def _arrondir(x: float, chiffres: int | None = None) -> float:
    # `round(5, -10**9)` calculerait 10**(10**9) : le nombre de chiffres est borné comme un exposant.
    if chiffres is None:
        return round(x)
    if isinstance(chiffres, int) and abs(chiffres) > EXPOSANT_MAX:
        raise _TropGrand
    return round(x, chiffres)


FONCTIONS_DE_BASE: dict[str, Callable[..., float]] = {
    "ceil": math.ceil,
    "floor": math.floor,
    "round": _arrondir,
    "min": min,
    "max": max,
    "abs": abs,
    # Fonctions mathématiques des propriétés calculées d'EPLAN (angles en degrés, comme les angles de tableau) :
    "sqrt": math.sqrt,
    "exp": math.exp,
    "log": math.log,
    "frac": lambda x: math.fmod(x, 1),
    "sin": lambda a: math.sin(math.radians(a)),
    "cos": lambda a: math.cos(math.radians(a)),
    "tan": lambda a: math.tan(math.radians(a)),
    "asin": lambda x: math.degrees(math.asin(x)),
    "acos": lambda x: math.degrees(math.acos(x)),
    "atan": lambda x: math.degrees(math.atan(x)),
    "sinh": math.sinh,
    "cosh": math.cosh,
    "tanh": math.tanh,
}


class ErreurExpression(ValueError):
    pass


def _entier(v: object) -> bool:
    return isinstance(v, int)  # bool compris


def _borner(v: object, source: str) -> object:
    """Refuse un résultat hors bornes : entier trop long, texte ou liste trop longs, nombre complexe."""
    if (_entier(v) and v.bit_length() > BITS_MAX) or (isinstance(v, (str, list, tuple)) and len(v) > LONGUEUR_MAX):
        raise ErreurExpression(msg("expression.trop_grand", source=source))
    if isinstance(v, complex):  # (-8) ** 0.5
        raise ErreurExpression(msg("expression.calcul", source=source, erreur="complex"))
    return v


def _operer(op: type[ast.operator], a: object, b: object, source: str) -> object:
    """Opération binaire bornée **avant** le calcul : `**` (exposant, taille du résultat), `*` (taille d'un produit
    d'entiers, d'une répétition de texte ; pas de répétition de liste) ; `%` d'un texte (mise en forme) refusé."""
    if op is ast.Pow and isinstance(b, (int, float)):
        if abs(b) > EXPOSANT_MAX:
            raise ErreurExpression(msg("expression.exposant", source=source, max=EXPOSANT_MAX))
        if _entier(a) and _entier(b) and b > 0 and a.bit_length() * b > BITS_MAX:
            raise ErreurExpression(msg("expression.trop_grand", source=source))
    elif op is ast.Mult:
        if isinstance(a, (list, tuple)) or isinstance(b, (list, tuple)):
            raise ErreurExpression(msg("expression.calcul", source=source, erreur="[…] *"))
        if _entier(a) and _entier(b):
            if a.bit_length() + b.bit_length() > BITS_MAX:
                raise ErreurExpression(msg("expression.trop_grand", source=source))
        elif isinstance(a, str) or isinstance(b, str):
            texte, n = (a, b) if isinstance(a, str) else (b, a)
            if _entier(n) and len(texte) * max(n, 0) > LONGUEUR_MAX:
                raise ErreurExpression(msg("expression.trop_grand", source=source))
    elif op is ast.Mod and isinstance(a, str):
        raise ErreurExpression(msg("expression.calcul", source=source, erreur="'…' %"))
    return _borner(_OPERATEURS_BINAIRES[op](a, b), source)


def _calculer(visiter: Callable[[ast.AST], object], arbre: ast.AST, source: str) -> object:
    """Évalue l'arbre ; toute erreur de calcul devient une `ErreurExpression` (jamais d'exception Python brute)."""
    try:
        return visiter(arbre)
    except ErreurExpression:
        raise
    except ZeroDivisionError as exc:
        raise ErreurExpression(f"division par zéro dans {source!r}") from exc
    except _TropGrand as exc:
        raise ErreurExpression(msg("expression.trop_grand", source=source)) from exc
    except TypeError as exc:
        raise ErreurExpression(f"types incompatibles dans {source!r} : {exc}") from exc
    except (OverflowError, ValueError, RecursionError, MemoryError) as exc:
        raise ErreurExpression(msg("expression.calcul", source=source, erreur=type(exc).__name__)) from exc


def _analyser(source: str) -> ast.Expression:
    try:
        return ast.parse(source, mode="eval")
    except (SyntaxError, ValueError, RecursionError, MemoryError) as exc:
        raise ErreurExpression(msg("expression.invalide", source=source)) from exc


def variables_de(source: str) -> set[str]:
    """Noms de variables utilisés par une expression (hors appels de fonction)."""
    arbre = _analyser(source)
    fonctions = {
        n.func.id for n in ast.walk(arbre) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
    }
    return {n.id for n in ast.walk(arbre) if isinstance(n, ast.Name)} - fonctions


def evaluer(
    source: str,
    variables: Mapping[str, float],
    fonctions: Mapping[str, Callable[..., float]] | None = None,
    logique: bool = False,
) -> float:
    """Évalue `source`. Avec `logique=True`, les comparaisons et opérateurs booléens sont admis."""
    fonctions_admises = {**FONCTIONS_DE_BASE, **(fonctions or {})}
    arbre = _analyser(source)

    def visiter(noeud: ast.AST) -> float:
        match noeud:
            case ast.Expression(body=corps):
                return visiter(corps)
            case ast.Constant(value=v) if isinstance(v, (int, float)) and not isinstance(v, bool):
                return v
            case ast.Name(id=nom):
                if nom not in variables:
                    raise ErreurExpression(f"variable inconnue : {nom}")
                return variables[nom]
            case ast.BinOp(left=g, op=op, right=d) if type(op) in _OPERATEURS_BINAIRES:
                return _operer(type(op), visiter(g), visiter(d), source)
            case ast.UnaryOp(op=op, operand=x) if type(op) in _OPERATEURS_UNAIRES:
                return _OPERATEURS_UNAIRES[type(op)](visiter(x))
            case ast.UnaryOp(op=ast.Not(), operand=x) if logique:
                return not visiter(x)
            case ast.BoolOp(op=op, values=valeurs) if logique:
                if isinstance(op, ast.And):
                    return all(visiter(v) for v in valeurs)
                return any(visiter(v) for v in valeurs)
            case ast.Compare(left=g, ops=ops, comparators=droites) if logique and all(
                type(o) in _COMPARAISONS for o in ops
            ):
                gauche = visiter(g)
                for o, d in zip(ops, droites):
                    droite = visiter(d)
                    if not _COMPARAISONS[type(o)](gauche, droite):
                        return False
                    gauche = droite
                return True
            case ast.IfExp(test=t, body=alors, orelse=sinon) if logique:
                return visiter(alors) if visiter(t) else visiter(sinon)
            case ast.Call(func=ast.Name(id=nom), args=args, keywords=[]):
                if nom not in fonctions_admises:
                    raise ErreurExpression(f"fonction non autorisée : {nom}")
                return _borner(fonctions_admises[nom](*(visiter(a) for a in args)), source)
            case _:
                raise ErreurExpression(f"élément non autorisé dans {source!r} : {ast.dump(noeud)}")

    return _calculer(visiter, arbre, source)  # type: ignore[return-value]


_NOEUDS_ARITHMETIQUES = (
    ast.Expression, ast.Constant, ast.Name, ast.Load, ast.BinOp, ast.UnaryOp, ast.Call,
    *_OPERATEURS_BINAIRES, *_OPERATEURS_UNAIRES,
)
_NOEUDS_LOGIQUES = (*_NOEUDS_ARITHMETIQUES, ast.BoolOp, ast.And, ast.Or, ast.Not, ast.Compare, ast.IfExp, *_COMPARAISONS)


def verifier(
    source: str, variables_admises: set[str], fonctions_admises: set[str] = frozenset(), logique: bool = False
) -> list[str]:
    """Contrôle statique d'une expression. Retourne la liste des problèmes."""
    try:
        arbre = _analyser(source)
    except ErreurExpression as exc:
        return [exc.args[0]]
    problemes: list[str] = []
    admis = _NOEUDS_LOGIQUES if logique else _NOEUDS_ARITHMETIQUES
    for noeud in ast.walk(arbre):
        if not isinstance(noeud, admis) or (isinstance(noeud, ast.Constant) and not (
            isinstance(noeud.value, (int, float)) and not isinstance(noeud.value, bool)
        )):
            problemes.append(msg("expression.element", source=source, element=type(noeud).__name__))
            break
    toutes_fonctions = set(FONCTIONS_DE_BASE) | set(fonctions_admises)
    for noeud in ast.walk(arbre):
        if isinstance(noeud, ast.Call):
            if not isinstance(noeud.func, ast.Name) or noeud.func.id not in toutes_fonctions:
                problemes.append(msg("expression.fonction", source=source))
    for nom in variables_de(source) - variables_admises:
        problemes.append(msg("expression.variable", nom=nom, source=source))
    return problemes


# --- mode « valeur » : colonnes d'export, textes d'armoire type ---------------------

def _aplatir(parties) -> list[object]:
    resultat: list[object] = []
    for p in parties:
        resultat.extend(_aplatir(p) if isinstance(p, (list, tuple)) else [p])
    return resultat


def chaine(v: object, decimal: str = ".") -> str:
    """Valeur écrite dans un texte : un nombre décimal au séparateur `decimal` (« 1,5 » en français et en allemand,
    « 1.5 » en anglais), comme EPLAN écrit une propriété numérique selon la langue ; le reste par `str`."""
    if isinstance(v, float):
        return str(v).replace(".", decimal)
    return str(v)


def _texte(v: object = "", decimal: str = ".") -> str:
    if v is None:
        return ""
    return f"{v:g}".replace(".", decimal) if isinstance(v, float) else str(v)


def _joindre(decimal: str, sep: object, *parties: object) -> str:
    morceaux = [chaine(p, decimal) for p in _aplatir(parties) if p not in (None, "")]
    sep = str(sep)
    if sum(map(len, morceaux)) + len(sep) * max(len(morceaux) - 1, 0) > LONGUEUR_MAX:
        raise _TropGrand
    return sep.join(morceaux)


def _remplacer(v: object, ancien: object, nouveau: object) -> str | None:
    if v is None:
        return None
    v, ancien, nouveau = str(v), str(ancien), str(nouveau)
    n = v.count(ancien) if ancien else len(v) + 1
    if len(v) + n * (len(nouveau) - len(ancien)) > LONGUEUR_MAX:
        raise _TropGrand
    return v.replace(ancien, nouveau)


def _table(v: object, *paires: object) -> object:
    """Table de remplacement (« Ersetzungstabelle » d'EPLAN) : `table(v, cle1, valeur1, cle2, valeur2…, [defaut])`.
    La première clé égale à `v` (en nombre ou en texte : `1` et `"1"` se valent, `True` vaut `1`) donne sa valeur ;
    sinon `defaut` s'il est donné (nombre impair d'arguments après `v`), sinon `v` tel quel. Sert aussi à écrire un
    nombre ou un booléen en texte : `table(rempli, True, "oui", False, "non")`."""
    cles, defaut = (paires[:-1], paires[-1]) if len(paires) % 2 else (paires, v)
    for cle, valeur in zip(cles[::2], cles[1::2], strict=True):
        if v == cle or (v is not None and cle is not None and chaine(v) == chaine(cle)):
            return valeur
    return defaut


FONCTIONS_VALEUR: dict[str, Callable[..., object]] = {
    "table": _table,
    "texte": _texte,
    "joindre": lambda sep, *parties: _joindre(".", sep, *parties),
    "remplacer": _remplacer,
    "defaut": lambda *valeurs: next((v for v in valeurs if v not in (None, "")), None),
    "majuscule": lambda v: None if v is None else str(v).upper(),
    "minuscule": lambda v: None if v is None else str(v).lower(),
    "nombre": lambda v: None if v in (None, "") else float(v),
    "longueur": lambda v: len(v) if v is not None else 0,
}

_NOEUDS_VALEUR = (
    *_NOEUDS_LOGIQUES, ast.Attribute, ast.Subscript, ast.Tuple, ast.List,
)


def _constante_valeur(v: object) -> bool:
    return v is None or isinstance(v, (str, int, float, bool))


def verifier_valeur(source: str, racines: set[str], fonctions_admises: set[str] = frozenset()) -> list[str]:
    """Contrôle statique d'une expression de valeur : nœuds admis, racines et fonctions connues."""
    try:
        arbre = _analyser(source)
    except ErreurExpression as exc:
        return [exc.args[0]]
    problemes: list[str] = []
    fonctions = set(FONCTIONS_DE_BASE) | set(FONCTIONS_VALEUR) | set(fonctions_admises)
    for noeud in ast.walk(arbre):
        if not isinstance(noeud, _NOEUDS_VALEUR) or (isinstance(noeud, ast.Constant) and not _constante_valeur(noeud.value)):
            problemes.append(msg("expression.element", source=source, element=type(noeud).__name__))
            break
        if isinstance(noeud, ast.Call) and (not isinstance(noeud.func, ast.Name) or noeud.func.id not in fonctions or noeud.keywords):
            problemes.append(msg("expression.fonction", source=source))
        if isinstance(noeud, ast.Subscript) and not isinstance(noeud.slice, ast.Constant):
            problemes.append(msg("expression.indice", source=source))
    for nom in variables_de(source) - set(racines):
        problemes.append(msg("expression.nom", nom=nom, source=source, liste=", ".join(sorted(racines))))
    return problemes


def evaluer_valeur(
    source: str, contexte: Mapping[str, object], fonctions: Mapping[str, Callable[..., object]] | None = None,
    decimal: str = ".",
) -> object:
    """Évalue une expression de valeur (texte, nombre, booléen ou `None`).

    En plus du mode logique : chaînes, `a.b` et `a["b"]` **sur des dictionnaires seulement**
    (aucun attribut d'objet Python), `+` de chaînes, et les fonctions de `FONCTIONS_VALEUR`.
    Une clé absente vaut `None` ; un nom racine absent est une erreur. `decimal` : séparateur décimal des nombres
    écrits dans un texte (`texte`, `joindre`, `+` d'une chaîne), celui de la langue de la sortie.
    """
    locales: dict[str, Callable[..., object]] = {}
    if decimal != ".":
        locales = {"texte": lambda v="": _texte(v, decimal), "joindre": lambda sep, *parties: _joindre(decimal, sep, *parties)}
    fonctions_admises = {**FONCTIONS_DE_BASE, **FONCTIONS_VALEUR, **locales, **(fonctions or {})}
    arbre = _analyser(source)

    def cle(objet: object, nom: object) -> object:
        if objet is None:
            return None
        if isinstance(objet, Mapping):
            return objet.get(nom)
        if isinstance(objet, (list, tuple)) and isinstance(nom, int):
            return objet[nom] if -len(objet) <= nom < len(objet) else None
        raise ErreurExpression(f"accès {nom!r} impossible sur une valeur simple dans {source!r}")

    def visiter(noeud: ast.AST) -> object:
        match noeud:
            case ast.Expression(body=corps):
                return visiter(corps)
            case ast.Constant(value=v) if _constante_valeur(v):
                return v
            case ast.Name(id=nom):
                if nom not in contexte:
                    raise ErreurExpression(f"nom inconnu : {nom}")
                return contexte[nom]
            case ast.Attribute(value=objet, attr=nom):
                return cle(visiter(objet), nom)
            case ast.Subscript(value=objet, slice=ast.Constant(value=nom)):
                return cle(visiter(objet), nom)
            case ast.Tuple(elts=elements) | ast.List(elts=elements):
                return [visiter(e) for e in elements]
            case ast.BinOp(left=g, op=ast.Add(), right=d):
                a, b = visiter(g), visiter(d)
                if isinstance(a, str) or isinstance(b, str):
                    return _borner(f"{'' if a is None else chaine(a, decimal)}{'' if b is None else chaine(b, decimal)}", source)
                return _operer(ast.Add, a, b, source)
            case ast.BinOp(left=g, op=op, right=d) if type(op) in _OPERATEURS_BINAIRES:
                return _operer(type(op), visiter(g), visiter(d), source)
            case ast.UnaryOp(op=ast.Not(), operand=x):
                return not visiter(x)
            case ast.UnaryOp(op=op, operand=x) if type(op) in _OPERATEURS_UNAIRES:
                return _OPERATEURS_UNAIRES[type(op)](visiter(x))
            case ast.BoolOp(op=ast.And(), values=valeurs):
                resultat: object = True
                for v in valeurs:
                    resultat = visiter(v)
                    if not resultat:
                        return resultat
                return resultat
            case ast.BoolOp(op=ast.Or(), values=valeurs):
                resultat = False
                for v in valeurs:
                    resultat = visiter(v)
                    if resultat:
                        return resultat
                return resultat
            case ast.Compare(left=g, ops=ops, comparators=droites) if all(type(o) in _COMPARAISONS for o in ops):
                gauche = visiter(g)
                for o, d in zip(ops, droites):
                    droite = visiter(d)
                    if not _COMPARAISONS[type(o)](gauche, droite):
                        return False
                    gauche = droite
                return True
            case ast.IfExp(test=t, body=alors, orelse=sinon):
                return visiter(alors) if visiter(t) else visiter(sinon)
            case ast.Call(func=ast.Name(id=nom), args=args, keywords=[]):
                if nom not in fonctions_admises:
                    raise ErreurExpression(f"fonction non autorisée : {nom}")
                return _borner(fonctions_admises[nom](*(visiter(a) for a in args)), source)
            case _:
                raise ErreurExpression(f"élément non autorisé dans {source!r} : {type(noeud).__name__}")

    return _calculer(visiter, arbre, source)
