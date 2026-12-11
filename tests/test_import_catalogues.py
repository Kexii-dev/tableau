"""Import de catalogues fabricant (BMEcat 1.2 et 2005, EDZ d'EPLAN) vers la bibliothèque du profil sur disque :
fichier YAML produit, rapprochement nouveau / modifié / inchangé / conflit / ailleurs, simulation, `--remplacer`,
sécurité (DOCTYPE, entités, archive traversante, zip bomb), chargement en base (SQLite et PostgreSQL)."""

import io
import json
import zipfile
from pathlib import Path

import pytest
import yaml

from tableau.bibliotheque.catalogues import (
    ErreurCatalogue,
    importer_catalogue,
    lire_archive,
    lire_catalogue,
    lire_correspondance,
)
from tableau.bibliotheque.controle import verifier_bibliotheque
from tableau.bibliotheque.lecture import lire_bibliotheque
from tableau.bibliotheque.schema import Article
from tableau.cli import main
from tableau.constats import Gravite
from tableau.profil import lire_profil
from tableau.standard.moteur import MoteurStandard

DONNEES = Path(__file__).resolve().parent / "donnees"
BMECAT_12 = DONNEES / "bmecat-1.2.xml"
BMECAT_2005 = DONNEES / "bmecat-2005.xml"
CORRESPONDANCE = DONNEES / "correspondance.yaml"
EDZ_XML = DONNEES / "edz-articles.xml"


def _edz(dossier: Path, entrees: dict[str, bytes] | None = None, nom: str = "articles.edz") -> Path:
    """Archive EDZ minimale : le fichier d'articles d'EPLAN, plus une image et une macro qui ne sont pas lues."""
    if entrees is None:
        entrees = {"items/edz-articles.xml": EDZ_XML.read_bytes(), "images/BECK.KL-2.5.png": b"\x89PNG",
                   "macros/BECK.KL-2.5.ema": b"macro"}
    chemin = dossier / nom
    with zipfile.ZipFile(chemin, "w", zipfile.ZIP_DEFLATED) as z:
        for n, contenu in entrees.items():
            z.writestr(n, contenu)
    return chemin


def _lignes(r):
    return {x.cle: x for x in r.lignes}


def _produit(r) -> dict:
    return yaml.safe_load(r.fichier.read_text(encoding="utf-8"))


def _erreurs(dossier):
    lu = lire_profil(dossier)
    b = lire_bibliotheque(dossier).bibliotheque
    constats = verifier_bibliotheque(b, MoteurStandard.depuis_profil(lu.profil), lu.profil.organisation.langues)
    return [c for c in constats if c.gravite is Gravite.ERREUR], constats


# --- BMEcat 1.2 ---------------------------------------------------------------------------------


def test_bmecat_12_nouveaux_et_article_saisi_a_la_main(copie_demo):
    appareils = copie_demo / "bibliotheque" / "articles" / "appareils.yaml"
    avant = appareils.read_bytes()
    r = importer_catalogue(copie_demo, BMECAT_12, categories=CORRESPONDANCE)
    assert r.format == "bmecat" and r.ecrit
    assert r.fichier == copie_demo / "bibliotheque" / "catalogues" / "bmecat-1.2.yaml"
    lignes = _lignes(r)
    assert {k: x.etat for k, x in lignes.items()} == {
        "volta:RL-24-1W": "ailleurs", "volta:RL-230-1W": "nouveau", "volta:SK-1": "nouveau"}
    # Article saisi à la main (appareils.yaml) : jamais réécrit, différences rapportées.
    assert appareils.read_bytes() == avant
    relais = lignes["volta:RL-24-1W"]
    assert relais.fichier == appareils
    sorts = {c.chemin: c.sort for c in relais.champs}
    assert sorts["designation.de"] == "conflit" and sorts["identifiants.gtin"] == "complete"
    assert "offres.grossiste" not in sorts  # même offre que la bibliothèque : inchangée
    contenu = _produit(r)
    assert "fabricants" not in contenu  # fabricant reconnu à son nom, fournisseur aussi
    articles = {f"{a['fabricant']}:{a['reference']}": a for a in contenu["articles"]}
    assert set(articles) == {"volta:RL-230-1W", "volta:SK-1"}
    a = articles["volta:RL-230-1W"]
    assert a["designation"] == {"de": "Koppelrelais 230 V AC, 1 Wechsler"}
    assert a["categorie"] == "relais/interface" and a["classe_etim"] == "EC001437"
    assert a["dimensions"] == {"largeur": 6.2, "hauteur": 90.0, "profondeur": 70.0}
    assert a["attributs"] == {"U_bobine": "230 V", "unite_commande": "C62"}
    assert a["identifiants"] == {"gtin": "4012345000009"}
    assert a["image"] == "images/RL-230-1W.jpg" and a["fiche_technique"].endswith("RL-230-1W.pdf")
    assert a["offres"] == [{"fournisseur": "grossiste", "reference": "100 500 230", "prix": 14.2, "devise": "CHF",
                            "quantite_min": 10.0}]  # prix net_list préféré
    # GTIN faux : non repris ; sans classe : catégorie vide, signalée.
    sk = articles["volta:SK-1"]
    assert "identifiants" not in sk and sk["categorie"] == ""
    regles = {(c.regle, c.objet) for c in r.constats}
    assert ("import.gtin", "volta:SK-1") in regles and ("import.categorie", "volta:SK-1") in regles
    # Le profil se relit et se vérifie : la catégorie vide est un avertissement, pas une erreur.
    erreurs, constats = _erreurs(copie_demo)
    assert erreurs == []
    assert ("bibliotheque.categorie_vide", "volta:SK-1") in {(c.regle, c.objet) for c in constats}


def test_simulation_n_ecrit_rien(copie_demo):
    r = importer_catalogue(copie_demo, BMECAT_12, simuler=True)
    assert not r.ecrit and not r.fichier.exists()
    assert not (copie_demo / "bibliotheque" / "catalogues").exists()
    assert r.compte()["nouveau"] == 2


# --- BMEcat 2005 --------------------------------------------------------------------------------


def test_bmecat_2005_multilingue_et_nouveau_fabricant(copie_demo):
    r = importer_catalogue(copie_demo, BMECAT_2005, categories=CORRESPONDANCE)
    assert r.fabricants == ["nordfabrik-elektro-gmbh"] and r.fournisseurs == ["nordfabrik-elektro-gmbh"]
    contenu = _produit(r)
    assert contenu["fabricants"] == [{"code": "nordfabrik-elektro-gmbh", "nom": "Nordfabrik Elektro GmbH"}]
    articles = {a["reference"]: a for a in contenu["articles"]}
    assert set(articles) == {"LS-C16-1", "NF-KL-4"}  # le produit `delete` n'est pas importé
    ls = articles["LS-C16-1"]
    assert ls["designation"] == {"de": "Leitungsschutzschalter C16, 1-polig", "en": "Miniature circuit breaker C16, 1-pole",
                                 "fr": "Disjoncteur modulaire C16, 1 pôle"}
    assert ls["notes"] == "Leitungsschutzschalter für Hutschiene."
    assert ls["categorie"] == "disjoncteur_modulaire"
    assert (ls["classe_etim"], ls["classe_eclass"]) == ("EC000042", "27-14-19-01")
    assert ls["dimensions"] == {"largeur": 17.5, "hauteur": 85.0, "profondeur": 69.0}  # 6,9 cm → 69 mm
    assert ls["attributs"]["In"] == "16 A" and ls["attributs"]["EF000006"] == "EV000149"
    assert ls["attributs"]["document.others"] == "LS-C16-1_montage.pdf"
    assert (ls["image"], ls["fiche_technique"]) == ("LS-C16-1.png", "LS-C16-1_de.pdf")
    assert ls["identifiants"] == {"gtin": "4012345000016"}
    assert ls["offres"] == [{"fournisseur": "nordfabrik-elektro-gmbh", "reference": "NF-LS-C16", "prix": 8.9, "devise": "EUR"}]
    # Sans MANUFACTURER_PID : la référence est celle du fournisseur.
    assert articles["NF-KL-4"]["categorie"] == ""
    assert {c.regle for c in r.constats} >= {"import.suppression", "import.cle", "import.categorie"}
    assert Article.model_validate(ls).cle == "nordfabrik-elektro-gmbh:LS-C16-1"
    assert _erreurs(copie_demo)[0] == []


def test_reimport_inchange_modifie_conflit_et_remplacer(copie_demo, tmp_path):
    r = importer_catalogue(copie_demo, BMECAT_2005, categories=CORRESPONDANCE)
    base = json.loads(r.fichier.with_name("bmecat-2005.import.json").read_text())
    assert base["format"] == "bmecat" and "nordfabrik-elektro-gmbh:LS-C16-1" in base["articles"]
    # Même catalogue : tout est inchangé, le fichier ne bouge pas.
    avant = r.fichier.read_text()
    r = importer_catalogue(copie_demo, BMECAT_2005, categories=CORRESPONDANCE)
    assert r.compte()["inchange"] == 2 and r.fichier.read_text() == avant
    # Correction à la main dans le fichier d'import (désignation, catégorie remplie) ; nouveau prix au catalogue.
    contenu = yaml.safe_load(r.fichier.read_text())
    ls = next(a for a in contenu["articles"] if a["reference"] == "LS-C16-1")
    ls["designation"]["fr"] = "Disjoncteur C16 1P"
    kl = next(a for a in contenu["articles"] if a["reference"] == "NF-KL-4")
    kl["categorie"] = "borne/passage"
    r.fichier.write_text(yaml.safe_dump(contenu, allow_unicode=True, sort_keys=False))
    catalogue = tmp_path / "bmecat-2005.xml"
    catalogue.write_text(BMECAT_2005.read_text().replace("<PRICE_AMOUNT>8.90", "<PRICE_AMOUNT>9.40"))
    r = importer_catalogue(copie_demo, catalogue, categories=CORRESPONDANCE)
    ligne = _lignes(r)["nordfabrik-elektro-gmbh:LS-C16-1"]
    assert ligne.etat == "conflit"
    assert {c.chemin: c.sort for c in ligne.champs} == {"designation.fr": "conflit", "offres.nordfabrik-elektro-gmbh": "modifie"}
    assert _lignes(r)["nordfabrik-elektro-gmbh:NF-KL-4"].etat == "inchange"  # catégorie : le catalogue n'en donne pas
    articles = {a["reference"]: a for a in _produit(r)["articles"]}
    assert articles["LS-C16-1"]["designation"]["fr"] == "Disjoncteur C16 1P"  # saisi à la main : gardé
    assert articles["LS-C16-1"]["offres"][0]["prix"] == 9.4  # valeur du dernier import : mise à jour
    assert articles["NF-KL-4"]["categorie"] == "borne/passage"
    # --remplacer : les valeurs du catalogue priment sur les corrections du fichier d'import.
    r = importer_catalogue(copie_demo, catalogue, categories=CORRESPONDANCE, remplacer=True)
    ligne = _lignes(r)["nordfabrik-elektro-gmbh:LS-C16-1"]
    assert ligne.etat == "modifie" and [(c.chemin, c.sort) for c in ligne.champs] == [("designation.fr", "remplace")]
    articles = {a["reference"]: a for a in _produit(r)["articles"]}
    assert articles["LS-C16-1"]["designation"]["fr"] == "Disjoncteur modulaire C16, 1 pôle"
    assert articles["NF-KL-4"]["categorie"] == "borne/passage"  # champ que le catalogue ne donne pas : jamais touché


def test_remplacer_ne_reecrit_pas_un_fichier_saisi_a_la_main(copie_demo):
    appareils = copie_demo / "bibliotheque" / "articles" / "appareils.yaml"
    avant = appareils.read_bytes()
    r = importer_catalogue(copie_demo, BMECAT_12, remplacer=True)
    assert _lignes(r)["volta:RL-24-1W"].etat == "ailleurs"
    assert {c.sort for c in _lignes(r)["volta:RL-24-1W"].champs} <= {"conflit", "complete"}
    assert appareils.read_bytes() == avant


# --- EDZ ----------------------------------------------------------------------------------------


def test_edz_articles_dimensions_et_modele_de_fonctions(copie_demo, tmp_path):
    r = importer_catalogue(copie_demo, _edz(tmp_path), categories=CORRESPONDANCE)
    assert r.format == "edz" and r.compte()["nouveau"] == 2
    articles = {a["reference"]: a for a in _produit(r)["articles"]}
    kl = articles["KL-2.5"]
    assert kl["fabricant"] == "acme"  # table de correspondance : BECK → acme
    assert kl["designation"] == {"de": "Durchgangsklemme 2,5 mm²", "en": "Feed-through terminal 2.5 mm²",
                                 "fr": "Borne de passage 2,5 mm²"}
    assert kl["categorie"] == "borne"  # groupe de produits EPLAN 1/3
    assert kl["dimensions"] == {"largeur": 5.2, "hauteur": 42.5, "profondeur": 47.0}
    assert kl["attributs"] == {"numero_article_eplan": "BECK.KL-2.5", "unite_commande": "Stück", "Nennquerschnitt": "2.5 mm²"}
    assert kl["image"] == "$(MD_IMG)\\BECK.KL-2.5.png"
    assert kl["offres"] == [{"fournisseur": "grossiste", "reference": "KL-2.5"}]
    assert kl["fonctions"] == [{"definition": "borne", "nom": "borne", "principale": True,
                                "points": [{"marquage": "1", "point": "entree"}, {"marquage": "2", "point": "sortie"}]}]
    bk = articles["BK-900"]
    assert bk["degagements"] == {"haut": 20.0, "bas": 20.0}
    # Point de connexion d'appareil EPLAN (1302/1/1) sans autre fonction : la boîte noire de l'appareil.
    assert bk["fonctions"] == [{"definition": "boite_noire", "nom": "boite_noire", "principale": True,
                                "points": [{"marquage": "X1", "point": "X1"}]}]
    regles = {c.regle for c in r.constats}
    assert "import.archive" in regles and "import.fonctions" not in regles
    assert _erreurs(copie_demo)[0] == []


def test_edz_sans_table_et_xml_seul(copie_demo):
    r = importer_catalogue(copie_demo, EDZ_XML, simuler=True)
    assert r.format == "edz"
    assert sorted(x.cle for x in r.lignes) == ["beck:BK-900", "beck:KL-2.5"]  # fabricant BECK ajouté
    assert r.fabricants == ["beck"]


def test_format_impose_contraire_au_contenu(tmp_path):
    corr = lire_correspondance(None)
    with pytest.raises(ErreurCatalogue, match="racine 'BMECAT' inattendue"):
        lire_catalogue(BMECAT_12.read_bytes(), "x.xml", "edz", corr, "fr")
    with pytest.raises(ErreurCatalogue, match="archive zip"):
        lire_catalogue(_edz(tmp_path).read_bytes(), "x.edz", "bmecat", corr, "fr")
    with pytest.raises(ErreurCatalogue, match="aucun fichier d'articles"):
        lire_catalogue(_edz(tmp_path, {"a.xml": b"<autre/>"}).read_bytes(), "x.edz", None, corr, "fr")


# --- EDZ 7-Zip (format réel d'EPLAN Data Portal et de CADENAS PARTcommunity) --------------------------
#
# Archive fabriquée ici (aucune donnée de fabricant) avec la structure des EDZ réels : `items/partxml/*.part.xml`
# (un article par fichier), `*.accessorylist.xml`, `*.manufacturer.xml`, `manifest.xml`, `items/picture/…`,
# `items/macro/….ema` (macros EPLAN, non lues).

PART_7Z = """<?xml version="1.0" encoding="utf-8" ?>
<partsmanagement count="1" length-unit="mm" weight-unit="kg" type="EPLAN.PartsManagement">
 <part P_ARTICLE_PARTNR="BECK.KL-3L" P_ARTICLE_TYPENR="KL-3L" P_ARTICLE_ORDERNR="KL-3L" P_ARTICLE_MANUFACTURER="BECK"
  P_ARTICLE_DESCR1="de_DE@Durchgangsreihenklemme;en_US@Feed-through terminal block;fr_FR@Borne de passage;"
  P_ARTICLE_NOTE="de_DE@3-Leiter-Klemme, fiktiv;fr_FR@Borne 3 conducteurs, fictive;"
  P_ARTICLE_MACRO="$(MD_MACROS)\\BECK\\KL-3L_3D.ema" P_ARTICLE_GROUPSYMBOLMACRO="$(MD_MACROS)\\BECK\\KL-3L.ema"
  P_ARTICLE_HEIGHT="59.2" P_ARTICLE_WIDTH="5.2" P_ARTICLE_DEPTH="39.5" P_ARTICLE_INSTALLATION_DEPTH="0"
  P_ARTICLE_PRODUCTTOPGROUP="1" P_ARTICLE_PRODUCTGROUP="3" P_ARTICLE_PRODUCTSUBGROUP="4"
  P_ARTICLE_QUANTITYUNIT="de_DE@Stück;en_US@Piece;fr_FR@Pièce;" P_ARTICLE_WEIGHT="0.006"
  P_ARTICLE_PICTUREFILE="$(MD_IMG)\\BECK\\KL-3L.jpg"
  P_ARTICLE_EXTERNAL_DOCUMENT_1="https://exemple.invalid/KL-3L&#10;de_DE@Datenblatt;fr_FR@Fiche technique;"
  P_ARTICLE_IDENTCODE="1234567890128" P_ARTICLE_IDENTTYPE="GTIN" P_ARTICLE_SPACING_LEFT="0">
  <freeproperty pos="90" P_ARTICLE_FREE_DATA_DESCRIPTION="de_DE@eCl@@ss;en_US@eCl@@ss;"
   P_ARTICLE_FREE_DATA_VALUE="de_DE@27141120;en_US@27141120;" P_ARTICLE_FREE_DATA_UNIT="11.0"/>
  <freeproperty pos="95" P_ARTICLE_FREE_DATA_DESCRIPTION="de_DE@Lebenszyklusstatus;"/>
  <accessoryposition necessary="1" partnr="BECK.Abschluss" parttype="13" pos="1"/>
  <accessoryposition necessary="0" partnr="BECK.Brücker" parttype="13" pos="2"/>
  <variant P_ARTICLE_VARIANT="1" P_ARTICLE_VOLTAGE="800,0 V" P_ARTICLE_ELECTRICALCURRENT="24,0 A"
   P_ARTICLE_CONNECTIONCROSSSECTION="2,5 mm²" P_ARTICLE_CROSSSECTIONTILL="4,0 mm²" P_ARTICLE_POWERDISSIPATION="0"
   P_ARTICLE_COLOR="de_DE@grau;en_US@gray;fr_FR@gris;">
   <functiontemplate connectionDesignation="b&#10;a&#10;c" functiondefcategory="100" functiondefgroup="8"
    functiondefid="1" pos="1"/>
  </variant>
 </part>
</partsmanagement>"""
PLAQUE_7Z = """<?xml version="1.0" encoding="utf-8" ?>
<partsmanagement length-unit="mm"><part P_ARTICLE_PARTNR="BECK.AP-3L" P_ARTICLE_TYPENR="AP-3L"
 P_ARTICLE_MANUFACTURER="BECK" P_ARTICLE_DESCR1="fr_FR@Plaque d'extrémité;"/></partsmanagement>"""
LISTE_7Z = """<?xml version="1.0" encoding="utf-8" ?>
<partsmanagement><accessorylist P_PART_ACCESSORYLIST_NAME="BECK.Abschluss">
 <accessorylistposition partnr="BECK.AP-3L" pos="1" variant="1"/></accessorylist></partsmanagement>"""
LISTE_7Z_2 = """<?xml version="1.0" encoding="utf-8" ?>
<partsmanagement><accessorylist P_PART_ACCESSORYLIST_NAME="BECK.Brücker">
 <accessorylistposition partnr="BECK.BR-2" pos="1" variant="1"/>
 <accessorylistposition partnr="BECK.BR-3" pos="2" variant="1"/></accessorylist></partsmanagement>"""
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32


def _entrees_7z() -> dict[str, bytes]:
    return {"items/partxml/BECK.KL-3L.part.xml": PART_7Z.encode(), "items/partxml/BECK.AP-3L.part.xml": PLAQUE_7Z.encode(),
            "items/partxml/BECK.Abschluss.accessorylist.xml": LISTE_7Z.encode(),
            "items/partxml/BECK.Brücker.accessorylist.xml": LISTE_7Z_2.encode(),
            "items/partxml/BECK.manufacturer.xml": b'<partsmanagement><address P_PART_ADDRESS_SHORTNAME="BECK"/></partsmanagement>',
            "manifest.xml": b'<manifest version="2.0"><packages/></manifest>',
            "items/picture/BECK/KL-3L.jpg": PNG,  # PNG nommé .jpg, comme dans des EDZ réels
            "items/macro/BECK/KL-3L.ema": b"<macro/>", "items/macro/BECK/KL-3L_3D.ema": b"<macro/>"}


def _edz_7z(dossier: Path, entrees: dict[str, bytes] | None = None, nom: str = "BECK.KL-3L.edz",
            mot_de_passe: str | None = None, chemins_libres: bool = False) -> Path:
    """EDZ 7-Zip synthétique ; `chemins_libres` : py7zr laisse écrire des chemins qu'il refuse d'habitude (`..`)."""
    py7zr = pytest.importorskip("py7zr")
    chemin = dossier / nom
    with pytest.MonkeyPatch.context() as mp:
        if chemins_libres:
            mp.setattr("py7zr.py7zr.check_archive_path", lambda _nom: True)
        _ecrire_7z(py7zr, chemin, entrees, mot_de_passe)
    return chemin


def _ecrire_7z(py7zr, chemin: Path, entrees: dict[str, bytes] | None, mot_de_passe: str | None) -> None:
    with py7zr.SevenZipFile(chemin, "w", password=mot_de_passe) as z:
        for n, contenu in (entrees or _entrees_7z()).items():
            z.writestr(contenu, n)


def test_edz_7z_article_complet(copie_demo, tmp_path):
    archive = _edz_7z(tmp_path)
    assert archive.read_bytes()[:6] == b"7z\xbc\xaf\x27\x1c"
    r = importer_catalogue(copie_demo, archive, categories=CORRESPONDANCE)
    assert r.format == "edz" and r.compte()["nouveau"] == 2
    articles = {a["reference"]: a for a in _produit(r)["articles"]}
    kl = articles["KL-3L"]
    assert kl["fabricant"] == "acme" and kl["categorie"] == "borne"
    assert kl["designation"] == {"de": "Durchgangsreihenklemme", "en": "Feed-through terminal block", "fr": "Borne de passage"}
    assert kl["notes"] == "Borne 3 conducteurs, fictive"
    assert kl["classe_eclass"] == "27-14-11-20"  # propriété libre eCl@@ss (@ doublé d'EPLAN), unité = version ECLASS
    assert kl["identifiants"] == {"gtin": "1234567890128"}
    assert kl["fiche_technique"] == "https://exemple.invalid/KL-3L"
    assert kl["dimensions"] == {"largeur": 5.2, "hauteur": 59.2, "profondeur": 39.5}
    assert kl["attributs"] == {"numero_article_eplan": "BECK.KL-3L", "unite_commande": "Pièce", "poids": "0.006 kg",
                               "Un": "800 V", "In": "24 A", "section_nominale": "2.5 mm²", "section_max": "4 mm²",
                               "couleur": "GY"}
    assert kl["accessoires"] == [{"article": "acme:AP-3L"}]  # nécessaire : repris ; la liste « Brücker » non
    assert kl["image"] == "images/beck.kl-3l/KL-3L.png"  # extension prise du contenu
    assert (copie_demo / "bibliotheque" / "images" / "beck.kl-3l" / "KL-3L.png").read_bytes() == PNG
    notes = {c.regle: c.message for c in r.constats}
    assert "2 accessoire(s) proposé(s) au choix" in notes["import.accessoires"]
    assert "(.ema, .xml)" in notes["import.archive"]  # macros et manifest non lus
    assert "100/8/1" in notes["import.fonctions"]
    assert _erreurs(copie_demo)[0] == []


def test_edz_7z_enveloppe_zip_et_paquet_cadenas(copie_demo, tmp_path):
    edz = _edz_7z(tmp_path).read_bytes()
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w") as z:  # `<réf>_edz.zip` : l'EDZ seul
        z.writestr("BECK.KL-3L.edz", edz)
    enveloppe = tampon.getvalue()
    corr = lire_correspondance(None)
    genre, fiches, notes = lire_catalogue(enveloppe, "KL-3L_edz.zip", None, corr, "fr")
    assert genre == "edz" and sorted(f.reference for f in fiches) == ["AP-3L", "KL-3L"]
    assert any("BECK.KL-3L.edz trouvée" in n.message for n in notes)
    paquet = tmp_path / "BECK_KL3L.zip"  # paquet CADENAS : modèle STEP, readme et le zip de l'EDZ
    with zipfile.ZipFile(paquet, "w") as z:
        z.writestr("KL-3L.stp", b"ISO-10303-21;")
        z.writestr("readme.txt", b"conditions")
        z.writestr("KL-3L_edz.zip", enveloppe)
    r = importer_catalogue(copie_demo, paquet, simuler=True)
    assert r.compte()["nouveau"] == 2
    assert any("KL-3L.stp" in c.message and c.regle == "import.paquet" for c in r.constats)
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w") as z:
        z.writestr("a.edz", edz)
        z.writestr("b.edz", edz)
    with pytest.raises(ErreurCatalogue, match="plusieurs archives EDZ"):
        lire_catalogue(tampon.getvalue(), "x.zip", None, corr, "fr")


def test_edz_7z_refus(tmp_path):
    corr = lire_correspondance(None)
    with pytest.raises(ErreurCatalogue, match="chemin hors de l'archive"):
        lire_archive(_edz_7z(tmp_path, {"items/../../evade.xml": b"<partsmanagement/>"}, chemins_libres=True).read_bytes())
    with pytest.raises(ErreurCatalogue, match="démesurément"):
        lire_archive(_edz_7z(tmp_path, {"items/bombe.xml": b"<a>" + b" " * (20 * 1024 * 1024) + b"</a>"}).read_bytes())
    with pytest.raises(ErreurCatalogue, match="chiffrée"):
        lire_archive(_edz_7z(tmp_path, nom="c.edz", mot_de_passe="secret").read_bytes())
    with pytest.raises(ErreurCatalogue, match="illisible"):
        lire_archive(b"7z\xbc\xaf\x27\x1c" + b"\x00" * 40)
    with pytest.raises(ErreurCatalogue, match="archive zip ou 7-Zip"):
        lire_catalogue(_edz_7z(tmp_path).read_bytes(), "x.edz", "bmecat", corr, "fr")


def test_edz_7z_sans_py7zr(tmp_path, monkeypatch):
    import builtins

    archive = _edz_7z(tmp_path).read_bytes()
    importer = builtins.__import__

    def sans(nom, *args, **kwargs):
        if nom.startswith("py7zr"):
            raise ImportError(nom)
        return importer(nom, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", sans)
    with pytest.raises(ErreurCatalogue, match="extra `edz`"):
        lire_archive(archive)


# --- Sécurité -----------------------------------------------------------------------------------

DOCTYPE = b"""<?xml version="1.0"?>
<!DOCTYPE BMECAT [<!ENTITY x "xxxxxxxxxx"><!ENTITY y "&x;&x;&x;&x;">]>
<BMECAT version="1.2"><HEADER/><T_NEW_CATALOG/></BMECAT>"""
EXTERNE = b"""<?xml version="1.0"?>
<!DOCTYPE partsmanagement SYSTEM "file:///etc/passwd"><partsmanagement/>"""


def test_doctype_et_entites_refuses(tmp_path):
    corr = lire_correspondance(None)
    with pytest.raises(ErreurCatalogue, match="DOCTYPE"):
        lire_catalogue(DOCTYPE, "x.xml", None, corr, "fr")
    with pytest.raises(ErreurCatalogue, match="DOCTYPE"):
        lire_catalogue(EXTERNE, "x.xml", None, corr, "fr")
    with pytest.raises(ErreurCatalogue, match="DOCTYPE"):
        lire_catalogue(_edz(tmp_path, {"items/a.xml": EXTERNE}).read_bytes(), "x.edz", None, corr, "fr")
    with pytest.raises(ErreurCatalogue, match="illisible"):
        lire_catalogue(b"<BMECAT>", "x.xml", None, corr, "fr")


@pytest.mark.parametrize("nom", ["../evade.xml", "/etc/evade.xml", "items/../../evade.xml", "C:/evade.xml", "..\\evade.xml"])
def test_archive_traversante_refusee(tmp_path, nom):
    archive = _edz(tmp_path, {"items/edz-articles.xml": EDZ_XML.read_bytes(), nom: b"<partsmanagement/>"})
    with pytest.raises(ErreurCatalogue, match="chemin hors de l'archive"):
        lire_archive(archive.read_bytes())
    assert not (tmp_path.parent / "evade.xml").exists()


def test_zip_bomb_refusee(tmp_path):
    archive = _edz(tmp_path, {"items/bombe.xml": b"<a>" + b" " * (20 * 1024 * 1024) + b"</a>"})
    with pytest.raises(ErreurCatalogue, match="démesurément"):
        lire_archive(archive.read_bytes())


def test_archive_illisible(tmp_path):
    with pytest.raises(ErreurCatalogue):
        lire_archive(b"PK\x03\x04pas une archive")
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w") as z:
        for i in range(3):
            z.writestr(f"items/{i}.txt", b"x")
    assert lire_archive(tampon.getvalue()) == ([], ["items/0.txt", "items/1.txt", "items/2.txt"])


def test_table_de_correspondance_invalide(tmp_path):
    f = tmp_path / "t.yaml"
    f.write_text("inconnu: {a: b}\n")
    with pytest.raises(ErreurCatalogue, match="correspondance"):
        lire_correspondance(f)


# --- Ligne de commande et chargement ----------------------------------------------------------------


def test_cli_importer(copie_demo, capsys):
    code = main(["biblio", "importer", str(copie_demo), str(BMECAT_12), "--categories", str(CORRESPONDANCE), "--simuler"])
    sortie = capsys.readouterr().out
    assert code == 0 and "nouveau   volta:RL-230-1W" in sortie and "simulation : rien d'écrit" in sortie
    assert "ailleurs  volta:RL-24-1W" in sortie and "conflit   designation.de" in sortie
    code = main(["biblio", "importer", str(copie_demo), str(BMECAT_12), "--sortie", "volta"])
    assert code == 0 and (copie_demo / "bibliotheque" / "catalogues" / "volta.yaml").is_file()
    assert main(["biblio", "verifier", str(copie_demo)]) == 0
    capsys.readouterr()
    assert main(["biblio", "importer", str(copie_demo), str(BMECAT_12), "--format", "edz"]) == 1
    assert "refusé" in capsys.readouterr().err


def test_bibliotheque_importee_se_charge_en_base(session, copie_demo, tmp_path):
    from tableau.db.depot import charger_profil
    from tableau.db.depot_bibliotheque import article_par_cle, charger_bibliotheque

    importer_catalogue(copie_demo, BMECAT_2005, categories=CORRESPONDANCE)
    importer_catalogue(copie_demo, _edz(tmp_path), categories=CORRESPONDANCE)
    lu = lire_profil(copie_demo)
    profil = charger_profil(session, lu, publier=True).version.profil
    r = charger_bibliotheque(session, profil, lire_bibliotheque(copie_demo), MoteurStandard.depuis_profil(lu.profil),
                             ["fr", "de", "en"])
    session.commit()
    assert r.compteurs[("article", "créé(s)")] == 53
    ls = article_par_cle(session, profil, "nordfabrik-elektro-gmbh:LS-C16-1")
    assert ls.categorie == "disjoncteur_modulaire" and ls.attributs["In"] == {"valeur": 16, "unite": "A"}
    assert article_par_cle(session, profil, "nordfabrik-elektro-gmbh:NF-KL-4").categorie == ""
    kl = article_par_cle(session, profil, "acme:KL-2.5")
    assert [(g.nom, [p.marquage for p in g.points]) for g in kl.fonctions] == [("borne", ["1", "2"])]
