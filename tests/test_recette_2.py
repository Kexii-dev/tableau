"""Recette n° 2 du 2026-11-16 (docs/recette-2026-11-16-n2.md) : défauts trouvés en utilisant l'éditeur de bout en bout
(coffret complet, Pro Panel, deux utilisateurs) et corrigés, chacun avec son test de non-régression."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from collections import Counter

import pytest

from .conftest import PROFIL_DEMO

EDITEUR = PROFIL_DEMO.parents[1] / "src" / "tableau" / "editeur"


def _js() -> str:
    return (EDITEUR / "editeur.js").read_text(encoding="utf-8")


def _fonction(js: str, nom: str) -> str:
    """Source d'une fonction de premier niveau de `editeur.js` (de sa déclaration à l'accolade fermante en colonne 0)."""
    debut = re.search(rf"^(?:async )?function {nom}\(", js, re.M)
    assert debut, nom
    return js[debut.start():js.index("\n}\n", debut.start()) + 3]


# --- traductions de l'éditeur : une clé, un texte -----------------------------------------------------------------


def _cles_par_langue(js: str) -> dict[str, list[str]]:
    bloc = js[js.index("const T = {"):js.index("\n};\n", js.index("const T = {"))]
    i, j = bloc.index("\n  de: {"), bloc.index("\n  en: {")
    sans_textes = [re.sub(r'"(?:[^"\\]|\\.)*"|`(?:[^`\\]|\\.)*`', '""', x) for x in (bloc[:i], bloc[i:j], bloc[j:])]
    return {lg: re.findall(r"(?:^|[\s{,])(\w+):\s", x) for lg, x in zip(("fr", "de", "en"), sans_textes)}


def test_editeur_cles_de_traduction_uniques():
    """Une clé définie deux fois dans une langue : la seconde écrasait la première. « identifiant » servait au
    formulaire de connexion et au repère de « + Appareil depuis un article » : en allemand, le repère d'un nouvel
    appareil s'appelait « Benutzername » (et « Identifiant » en français, au lieu de « Repère (vide = proposé) »)."""
    for langue, cles in _cles_par_langue(_js()).items():
        doubles = sorted(k for k, n in Counter(cles).items() if n > 1)
        assert doubles == [], f"{langue} : clés définies deux fois : {doubles}"
    html = (EDITEUR / "index.html").read_text(encoding="utf-8")
    assert 'data-t="identifiant_connexion"></span><input id="connexion-identifiant"' in html
    assert 'data-t="identifiant"></span><input id="na-identifiant"' in html


# --- verrou de page rendu en quittant la page ---------------------------------------------------------------------


def test_editeur_rend_le_verrou_de_la_page_quittee():
    """Ouvrir une page verrouillée par un autre (ou une page de rapport) ne rendait pas le verrou de la page quittée :
    elle restait fermée aux autres (lecture seule chez eux) jusqu'à l'expiration du verrou."""
    js = _js()
    for nom in ("choisirPage", "actualiser"):
        corps = _fonction(js, nom)
        assert "await prendreVerrou(p.id);\n" in corps and "else if (etat.verrou_page !== etat.page" in corps, nom
        assert "await rendreVerrou();" in corps, nom  # actualiser : aussi sur l'accueil (revue du 21/11 b, n° 26)
    assert "await rendreVerrou();" in _fonction(js, "prendreVerrou")  # verrou refusé (409) : la page quittée est rendue


NODE = shutil.which("node")


@pytest.mark.skipif(NODE is None, reason="node absent")
def test_editeur_verrous_dans_node():
    """`prendreVerrou` et `rendreVerrou` exécutés (node, API simulée) : la page quittée est rendue quand la page ouverte
    est refusée (409), et rien n'est rendu deux fois."""
    js = _js()
    script = "\n".join([
        "const appels = []; const etat = { ecriture: true, verrou_page: null };",
        "const message = () => {};",
        "async function api(chemin, o = {}) { appels.push(`${o.method || 'GET'} ${chemin}`);"
        " if (o.method === 'POST' && chemin.includes('/B/')) { const e = new Error('verrouillée'); e.statut = 409; throw e; }"
        " return {}; }",
        _fonction(js, "prendreVerrou"), _fonction(js, "rendreVerrou"),
        "(async () => {",
        "  await prendreVerrou('A');",  # page A : verrou pris
        "  await prendreVerrou('B');",  # page B tenue par un autre : refus, A rendue
        "  const apres_refus = etat.verrou_page;",
        "  await rendreVerrou();",  # plus rien à rendre
        "  await prendreVerrou('C'); await rendreVerrou();",  # page C prise, puis rendue (rapport ouvert ensuite)
        "  console.log(JSON.stringify({ appels, apres_refus, fin: etat.verrou_page }));",
        "})();",
    ])
    sortie = subprocess.run([NODE], input=script, capture_output=True, text=True, timeout=30, check=True).stdout
    r = json.loads(sortie)
    assert r["appels"] == ["POST /pages/A/verrou", "POST /pages/B/verrou", "DELETE /pages/A/verrou",
                           "POST /pages/C/verrou", "DELETE /pages/C/verrou"]
    assert r["apres_refus"] is None and r["fin"] is None


# --- vue 3D : câbles routés nommés dans la liste des fils ---------------------------------------------------------


def test_editeur_cable_route_nomme_dans_la_liste_des_fils():
    """Un câble routé en entier figurait dans la liste des fils routés de la vue 3D sans son repère (« -K1 → -P1 »),
    seulement dans l'infobulle : il se lit désormais « =A1+S01-W1 : -K1 → -P1 »."""
    corps = _fonction(_js(), "listeFils")
    assert '`${f.cable && f.numero ? f.numero + dp() : ""}${f.de} → ${f.vers}`' in corps
