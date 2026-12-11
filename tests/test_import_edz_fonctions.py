"""Import EDZ du modèle de fonctions d'EPLAN : points de connexion d'appareil (catégorie 1302) rattachés par leur
description à l'alimentation (700), désignations complètes `X1:1` des borniers à numéros répétés, points restants sur
une boîte noire, fonction sans correspondance laissée de côté (avertissement) sans perdre les autres, positions des
points lues dans la macro 3D (`.ema`). EDZ synthétique écrit ici (fabricant fictif, aucune donnée de fabricant)."""

from __future__ import annotations

import zipfile
from pathlib import Path

import yaml

from tableau.bibliotheque.catalogues import (
    Correspondance,
    _fiche_vers_champs,
    _Referentiel,
    importer_catalogue,
    lire_catalogue,
    point_decrit,
)
from tableau.bibliotheque.lecture import lire_bibliotheque
from tableau.bibliotheque.schema import Fabricant, Fournisseur
from tableau.constats import Gravite

from .conftest import PROFIL_DEMO
from .test_atelier import api  # noqa: F401 — fixture
from .test_import_catalogues import _erreurs


def _point(pos: int, borne: str, numero: str, description: str, ident: int = 1) -> str:
    return (f'<functiontemplate pos="{pos}" functiondefcategory="1302" functiondefgroup="1" functiondefid="{ident}" '
            f'terminalNr="{borne}" connectionDesignation="{numero}" connectiondescription="{description}"/>')


POINTS = [("X1", "1", "L"), ("X1", "2", "N"), ("X1", "3", "PE"), ("X2", "1", "DC+"), ("X2", "2", "DC+"),
          ("X2", "3", "DC-"), ("X2", "4", "DC-"), ("X3", "1", "DI+"), ("X3", "2", "DI-")]


def _part(principale: str = '<functiontemplate pos="1" functiondefcategory="700" functiondefgroup="99" functiondefid="1"/>',
          autres: str = "") -> str:
    points = "".join(_point(k + 2, b, n, d, 2 if d == "PE" else 1) for k, (b, n, d) in enumerate(POINTS))
    return f"""<?xml version="1.0" encoding="utf-8"?>
<partsmanagement length-unit="mm">
 <part P_ARTICLE_PARTNR="BECK.NT-24" P_ARTICLE_TYPENR="NT-24" P_ARTICLE_MANUFACTURER="BECK"
  P_ARTICLE_DESCR1="fr_FR@Alimentation 24 V DC, fictive;" P_ARTICLE_WIDTH="40" P_ARTICLE_HEIGHT="120"
  P_ARTICLE_DEPTH="100" P_ARTICLE_MACRO="$(MD_MACROS)\\BECK\\NT-24_3D.ema">
  <variant P_ARTICLE_VARIANT="1">{principale}{points}{autres}</variant>
 </part>
</partsmanagement>"""


def _macro(points: list[tuple[str, str, float, float, float]]) -> bytes:
    """Macro 3D minimale : le modèle de points de connexion (propriétés P35550…P35563 d'EPLAN Pro Panel)."""
    lignes = "".join(f'<S159x2471><P11 P35550="{n}" P35551="{x}" P35552="{y}" P35553="{z}" P35563="{b}"/></S159x2471>'
                     for b, n, x, y, z in points)
    return f'<?xml version="1.0" encoding="utf-8"?><EplanPxfRoot Type="WindowMacro"><O180><S157x5>{lignes}</S157x5></O180></EplanPxfRoot>'.encode()


def _edz(dossier: Path, part: str, macro: bytes | None = None) -> Path:
    chemin = dossier / "BECK.NT-24.edz"
    with zipfile.ZipFile(chemin, "w") as z:
        z.writestr("items/partxml/BECK.NT-24.part.xml", part)
        if macro is not None:
            z.writestr("items/macro/BECK/NT-24_3D.ema", macro)
            z.writestr("items/macro/BECK/NT-24.ema", b"<macro/>")
    return chemin


def _champs(chemin: Path, corr: Correspondance | None = None, profil: Path = PROFIL_DEMO):
    corr = corr or Correspondance()
    b = lire_bibliotheque(profil).bibliotheque
    _, fiches, notes = lire_catalogue(chemin.read_bytes(), chemin.name, None, corr, "fr")
    cle, champs = _fiche_vers_champs(fiches[0], corr, _Referentiel(list(b.fabricants), {}, Fabricant),
                                     _Referentiel([], {}, Fournisseur), {d.code: d for d in b.definitions}, notes)
    return champs, notes


def test_alimentation_700_et_points_1302_donnent_une_fonction_alimentation_ac_dc(tmp_path):
    champs, notes = _champs(_edz(tmp_path, _part()))
    alim, boite = champs["fonctions"]
    assert alim == {"definition": "alimentation_ac_dc", "nom": "alimentation_ac_dc", "principale": True, "points": [
        {"marquage": "X1:1", "point": "L"}, {"marquage": "X1:2", "point": "N"}, {"marquage": "X1:3", "point": "PE"},
        {"marquage": "X2:1", "point": "plus"}, {"marquage": "X2:2", "point": "plus"},
        {"marquage": "X2:3", "point": "moins"}, {"marquage": "X2:4", "point": "moins"}]}
    # Les points restants : boîte noire du bornier X3, point logique = description du point.
    assert boite == {"definition": "boite_noire", "nom": "X3",
                     "points": [{"marquage": "X3:1", "point": "DI+"}, {"marquage": "X3:2", "point": "DI-"}]}
    assert not [c for c in notes if c.gravite is not Gravite.INFO]


def test_borniers_a_numeros_repetes_designations_completes_uniques(tmp_path):
    champs, _ = _champs(_edz(tmp_path, _part()))
    marquages = [p["marquage"] for f in champs["fonctions"] for p in f["points"]]
    assert len(marquages) == len(set(marquages)) == len(POINTS)
    assert marquages[:3] == ["X1:1", "X1:2", "X1:3"] and "X2:1" in marquages and "X3:1" in marquages


def test_categorie_inconnue_fonctions_gardees_et_avertissement(tmp_path):
    inconnue = '<functiontemplate pos="20" functiondefcategory="4242" functiondefgroup="1" functiondefid="1" connectionDesignation="A1"/>'
    champs, notes = _champs(_edz(tmp_path, _part(autres=inconnue)))
    assert [f["definition"] for f in champs["fonctions"]] == ["alimentation_ac_dc", "boite_noire"]
    avert = [c for c in notes if c.gravite is Gravite.AVERTISSEMENT]
    assert len(avert) == 1 and avert[0].regle == "import.fonctions" and "4242/1/1" in avert[0].texte()
    assert "non reprise" in avert[0].texte()


def test_table_du_profil_prioritaire(tmp_path):
    corr = Correspondance(fonctions={"700/99/1": "alimentation_dc"})
    champs, _ = _champs(_edz(tmp_path, _part()), corr)
    alim, boite = champs["fonctions"]
    assert alim["definition"] == "alimentation_dc" and [p["point"] for p in alim["points"]] == ["plus"] * 2 + ["moins"] * 2
    # L, N, PE et DI vont sur la boîte noire (points logiques : leurs descriptions, toutes différentes).
    assert boite["definition"] == "boite_noire" and [p["marquage"] for p in boite["points"]] == [
        "X1:1", "X1:2", "X1:3", "X3:1", "X3:2"]
    assert boite["nom"] == "boite_noire"  # plusieurs borniers : nom de la définition


def test_alimentation_sans_point_reconnu_devient_boite_noire(tmp_path):
    part = _part().replace('connectiondescription="', 'connectiondescription="Z')  # aucune description connue
    champs, _ = _champs(_edz(tmp_path, part))
    (f,) = champs["fonctions"]
    assert f["definition"] == "boite_noire" and f["principale"] and len(f["points"]) == len(POINTS)


def test_point_decrit_par_nom_ou_role():
    points = [("L", "L1"), ("N", "N"), ("PE", "PE"), ("plus", None), ("moins", None)]
    assert [point_decrit(d, points) for d in ("L", "L1", "n", "PE", "DC+", "+24V", "L+", "DC-", "0V", "M", "−", "DI+")] == [
        "L", "L", "N", "PE", "plus", "plus", "plus", "moins", "moins", "moins", "moins", None]


def test_positions_des_points_lues_dans_la_macro_3d(tmp_path):
    macro = _macro([("X1", "1", 10, 1.5, 80), ("X1", "2", 20, 1.5, 80), ("X3", "1", 30, 118.5, 60.25)])
    champs, notes = _champs(_edz(tmp_path, _part(), macro))
    assert champs["dimensions"]["raccordements"] == {"X1:1": {"x": 10.0, "y": 1.5, "z": 20.0},
                                                    "X1:2": {"x": 20.0, "y": 1.5, "z": 20.0},
                                                    "X3:1": {"x": 30.0, "y": 118.5, "z": 39.75}}
    assert any(c.regle == "import.raccordements" and "NT-24_3D.ema" in c.texte() for c in notes)
    # Hors de l'article (repère inattendu) : rien n'est inventé.
    champs, notes = _champs(_edz(tmp_path, _part(), _macro([("X1", "1", 10, 500, 80)])))
    assert "raccordements" not in champs["dimensions"]
    assert any(c.regle == "import.raccordements" and c.gravite is Gravite.AVERTISSEMENT for c in notes)
    # Sans macro 3D : pas de positions.
    champs, _ = _champs(_edz(tmp_path, _part()))
    assert "raccordements" not in champs["dimensions"]


def test_import_complet_dans_le_profil_de_demo(copie_demo, tmp_path):
    macro = _macro([(b, n, 5 + 3 * k, 1.5, 80) for k, (b, n, _) in enumerate(POINTS)])
    r = importer_catalogue(copie_demo, _edz(tmp_path, _part(), macro))
    (article,) = yaml.safe_load(r.fichier.read_text(encoding="utf-8"))["articles"]
    assert [f["definition"] for f in article["fonctions"]] == ["alimentation_ac_dc", "boite_noire"]
    assert sorted(article["dimensions"]["raccordements"]) == sorted(f"{b}:{n}" for b, n, _ in POINTS)
    assert _erreurs(copie_demo)[0] == []


def test_atelier_import_avertit_et_gabarit_alimentation_ac_dc(api, tmp_path):  # noqa: F811
    c, _, _ = api
    inconnue = '<functiontemplate pos="20" functiondefcategory="4242" functiondefgroup="1" functiondefid="1" connectionDesignation="A1"/>'
    contenu = _edz(tmp_path, _part(autres=inconnue)).read_bytes()
    r = c.post("/profils/demo/atelier/importer?nom=BECK.NT-24.edz", content=contenu).json()
    (x,) = r["articles"]
    assert [f["definition"] for f in x["article"]["fonctions"]] == ["alimentation_ac_dc", "boite_noire"]
    assert any("4242/1/1" in t for t in r["constats"])  # bandeau de l'atelier
    # Gabarit « Alimentation sur rail » : bornes L, N, PE en haut, + et − en bas → alimentation AC/DC.
    r = c.post("/profils/demo/atelier/apercu", json={"gabarit": "alimentation"}).json()
    assert r["fonctions"] == [{"definition": "alimentation_ac_dc", "nom": "alimentation", "principale": True, "points": [
        {"marquage": "L", "point": "L"}, {"marquage": "N", "point": "N"}, {"marquage": "PE", "point": "PE"},
        {"marquage": "+", "point": "plus"}, {"marquage": "-", "point": "moins"}]}]
    assert sorted(r["dimensions"]["raccordements"]) == ["+", "-", "L", "N", "PE"]
