"""Projets (modèle v0.2, calqué sur EPLAN) : structure, appareils, fonctions à articles, bornes,
contrôles, nomenclature, révisions (SQLite et PostgreSQL)."""

from __future__ import annotations

import pytest
from sqlalchemy import select

from tableau.bibliotheque.lecture import lire_bibliotheque
from tableau.db.controles import controler_appareils, controler_projet
from tableau.db.depot import ErreurDepot, charger_profil
from tableau.db.depot_bibliotheque import charger_bibliotheque
from tableau.db.depot_projets import (
    ajouter_appareil,
    ajouter_article,
    ajouter_bornes,
    ajouter_fonction,
    appareil_par_repere,
    creer_projet,
    figer_revision,
    lire_structure,
    modifier_appareil,
    nouvelle_revision,
    proposer_identifiant,
    repere_structure,
    supprimer_appareil,
    viser,
)
from tableau.db.journal import ErreurEcriture
from tableau.db.bibliotheque import Article, Fabricant
from tableau.db.modeles import Journal
from tableau.db.nomenclature import calculer
from tableau.db.projets import StatutRevision, texte_structure
from tableau.profil import lire_profil
from tableau.standard.moteur import MoteurStandard

from .conftest import PROFIL_DEMO

S01 = "=A1+S01"


def charger_demo(session, dossier=PROFIL_DEMO):
    lu = lire_profil(dossier)
    moteur = MoteurStandard.depuis_profil(lu.profil)
    profil = charger_profil(session, lu, publier=True).version.profil
    biblio = lire_bibliotheque(dossier)
    if biblio is not None:
        charger_bibliotheque(session, profil, biblio, moteur, lu.profil.organisation.langues)
    session.flush()
    return profil


@pytest.fixture
def projet(session):
    charger_demo(session)
    return creer_projet(session, "demo", "P1", "Projet de démonstration", proprietes={"client": "Exemple"})


def test_creation_du_projet(session, projet):
    assert (projet.langue, projet.version_standard.numero, projet.proprietes) == ("fr", "1", {"client": "Exemple"})
    with pytest.raises(ErreurDepot, match="déjà présent"):
        creer_projet(session, "demo", "P1", "doublon")
    with pytest.raises(ErreurDepot, match="langue"):
        creer_projet(session, "demo", "P2", "x", langue="it")
    with pytest.raises(ErreurDepot, match="inconnu"):
        creer_projet(session, "inconnu", "P2", "x")


def test_lire_structure():
    assert lire_structure("=A1+S01&EFS") == {"=": "A1", "+": "S01", "&": "EFS"}
    assert lire_structure("==G1=A1.B2++B1+S01#X") == {"==": "G1", "=": "A1.B2", "++": "B1", "+": "S01", "#": "X"}
    assert lire_structure(None) == lire_structure("") == {}
    with pytest.raises(ErreurDepot, match="répété"):
        lire_structure("=A1=A2")
    with pytest.raises(ErreurDepot, match="illisible"):
        lire_structure("A1+S01")
    with pytest.raises(ErreurDepot, match="illisible"):
        lire_structure("=A1-K1")


def test_reperes_de_structure(session, projet):
    s01 = repere_structure(session, projet, "+", "S01", "Armoire de commande")
    assert (s01.texte, s01.description, s01.ordre) == ("+S01", {"fr": "Armoire de commande"}, 0)
    assert repere_structure(session, projet, "+", "S01") is s01
    assert repere_structure(session, projet, "+", "S02").ordre == 1
    with pytest.raises(ErreurDepot, match="aspect inconnu"):
        repere_structure(session, projet, "%", "S01")
    with pytest.raises(ErreurDepot, match="invalide"):
        repere_structure(session, projet, "+", "S 01")
    with pytest.raises(ErreurDepot, match="inconnu"):
        repere_structure(session, projet, "=", "A9", creer=False)
    # Le type de document (&) ne qualifie que les pages.
    with pytest.raises(ErreurDepot, match="non admis"):
        ajouter_appareil(session, projet, structure="=A1&EFS", article="volta:RL-24-1W")


def test_appareil_depuis_un_article(session, projet):
    k1 = ajouter_appareil(session, projet, structure=S01, article="volta:RL-24-1W", libelle="Relais de commande")
    assert (k1.identifiant, k1.repere, texte_structure(k1)) == ("-K1", "=A1+S01-K1", S01)
    assert (k1.installation.code, k1.lieu.code, k1.libelle) == ("A1", "S01", {"fr": "Relais de commande"})
    # Fonctions et points tirés du modèle de fonctions de l'article ; la principale porte l'article.
    assert [(f.nom, f.est_principale) for f in k1.fonctions] == [("bobine", True), ("contact", False)]
    assert [(p.marquage, p.point_logique) for p in k1.fonctions[0].points] == [("A1", "A1"), ("A2", "A2")]
    assert [p.marquage for p in k1.fonctions[1].points] == ["11", "12", "14"]
    assert [af.article.cle for af in k1.fonctions[0].articles] == ["volta:RL-24-1W"]
    assert k1.fonctions[1].articles == [] and k1.fonctions[0].definition.code == "bobine"
    assert (k1.fonctions[0].repere, k1.principales) == ("=A1+S01-K1", [k1.fonctions[0]])

    with pytest.raises(ErreurDepot, match="refusé"):
        ajouter_appareil(session, projet, identifiant="21K5", article="volta:RL-24-1W")
    with pytest.raises(ErreurDepot, match="absent"):
        ajouter_appareil(session, projet, article="volta:inconnu")

    # Sans article : une fonction principale de la définition donnée.
    a = ajouter_appareil(session, projet, identifiant="-A1", structure=S01, definition="port_ethernet")
    assert [(f.nom, [p.marquage for p in f.points]) for f in a.fonctions] == [("port_ethernet", ["port"])]
    f = ajouter_fonction(session, a, "port_ethernet", nom="E2", marquages={"port": "X2"})
    assert (f.est_principale, [p.marquage for p in f.points], f.ordre) == (False, ["X2"], 1)

    # Liste d'articles d'une fonction principale.
    af = ajouter_article(session, k1.fonctions[0], "volta:VR-30", 2)
    assert [(x.article.cle, x.quantite, x.ordre) for x in k1.fonctions[0].articles] == [("volta:RL-24-1W", 1, 0), ("volta:VR-30", 2, 1)]
    assert af.ordre == 1
    with pytest.raises(ErreurDepot, match="principale"):
        ajouter_article(session, k1.fonctions[1], "volta:VR-30")
    with pytest.raises(ErreurDepot, match="quantité"):
        ajouter_article(session, k1.fonctions[0], "volta:VR-30", 0)
    assert appareil_par_repere(projet, "=A1+S01-K1") is k1 and appareil_par_repere(projet, "-K1") is k1


def test_article_par_reference_seule(session, projet):
    """Une référence sans `fabricant:` suffit quand un seul article de la bibliothèque la porte (casse ignorée)."""
    k1 = ajouter_appareil(session, projet, structure=S01, article="rl-24-1w")
    assert [af.article.cle for af in k1.fonctions[0].articles] == ["volta:RL-24-1W"]
    # Le code complet reste résolu tel quel.
    k2 = ajouter_appareil(session, projet, structure=S01, article="volta:RL-24-1W")
    assert [af.article.cle for af in k2.fonctions[0].articles] == ["volta:RL-24-1W"]
    with pytest.raises(ErreurDepot, match="absent de la bibliothèque"):
        ajouter_appareil(session, projet, article="INCONNU-123")

    # Même référence chez deux fabricants : refus, avec les codes possibles.
    volta = k1.fonctions[0].articles[0].article
    autre = Fabricant(profil_id=volta.profil_id, code="autre", nom="Autre")
    session.add(Article(profil_id=volta.profil_id, fabricant=autre, reference="RL-24-1W", categorie=volta.categorie,
                        empreinte="x"))
    session.flush()
    with pytest.raises(ErreurDepot, match=r"ambiguë.*autre:RL-24-1W, volta:RL-24-1W"):
        ajouter_appareil(session, projet, article="RL-24-1W")
    k3 = ajouter_appareil(session, projet, structure=S01, article="volta:RL-24-1W")
    assert [af.article.cle for af in k3.fonctions[0].articles] == ["volta:RL-24-1W"]


def test_proposer_identifiant(session, projet):
    ajouter_appareil(session, projet, structure=S01, article="volta:RL-24-1W")
    from tableau.db.depot_bibliotheque import article_par_cle

    relais = article_par_cle(session, projet.profil, "volta:RL-24-1W")
    alim = article_par_cle(session, projet.profil, "volta:PS-24-5")
    assert proposer_identifiant(session, projet, S01, relais) == "-K2"
    assert proposer_identifiant(session, projet, {"=": "A1", "+": "S01"}, relais) == "-K2"
    assert proposer_identifiant(session, projet, "=A2", relais) == "-K1"  # unicité par structure
    assert proposer_identifiant(session, projet, S01, alim) == "-G1"
    assert proposer_identifiant(session, projet, S01, lettre="X") == "-X1"
    with pytest.raises(ErreurDepot, match="lettre"):
        proposer_identifiant(session, projet, S01)
    assert ajouter_appareil(session, projet, structure=S01, article="volta:RL-24-1W").identifiant == "-K2"
    assert ajouter_appareil(session, projet, structure="=A2", article="volta:RL-24-1W").repere == "=A2-K1"


def test_bornes(session, projet):
    x1 = ajouter_appareil(session, projet, identifiant="-X1", structure=S01)
    bornes = ajouter_bornes(session, x1, "acme:TB-2.5-GR", 3)
    assert [f.repere for f in bornes] == ["=A1+S01-X1:1", "=A1+S01-X1:2", "=A1+S01-X1:3"]
    assert all(f.est_principale and [a.article.cle for a in f.articles] == ["acme:TB-2.5-GR"] for f in bornes)
    assert [p.marquage for p in bornes[0].points] == ["1", "2"] and bornes[0].proprietes == {"niveau": 1}
    suite = ajouter_bornes(session, x1, "acme:TB-2.5-PE", 2)
    assert [f.designation for f in suite] == ["4", "5"]
    with pytest.raises(ErreurDepot, match="déjà présente"):
        ajouter_bornes(session, x1, "acme:TB-2.5-GR", 1, debut=2)
    with pytest.raises(ErreurDepot, match="pas une borne"):
        ajouter_bornes(session, x1, "volta:RL-24-1W", 1)
    assert not [c for c in controler_appareils(session, projet) if c.gravite.value == "erreur"]
    # Un relais n'est pas un bornier.
    k1 = ajouter_appareil(session, projet, structure=S01, article="volta:RL-24-1W")
    with pytest.raises(ErreurDepot, match="pas un bornier"):
        ajouter_bornes(session, k1, "acme:TB-2.5-GR", 1)
    assert [f.designation for f in k1.fonctions] == [None, None]


def test_controle_des_designations_de_bornes(session, projet):
    x1 = ajouter_appareil(session, projet, identifiant="-X1", structure=S01)
    b1, b2, b3 = ajouter_bornes(session, x1, "acme:TB-2.5-GR", 3)

    def doublons():
        return [c.message for c in controler_appareils(session, projet) if c.regle == "appareil.designation"]

    # Étages d'une même borne à plusieurs niveaux : même désignation, niveaux distincts, admis.
    b2.designation, b2.proprietes = "1", {"niveau": 2}
    session.flush()
    assert doublons() == []
    # Même désignation et même niveau : doublon signalé.
    b3.designation = "1"
    b3.proprietes = {"niveau": 2}
    session.flush()
    assert doublons() == ["désignation 1 (niveau 2) en double"]


def test_controles_doublon_de_repere(session, projet):
    ajouter_appareil(session, projet, structure=S01, article="volta:RL-24-1W")
    k2 = ajouter_appareil(session, projet, structure=S01, article="volta:RL-24-1W")
    ajouter_appareil(session, projet, structure="=A2", article="volta:RL-24-1W")  # même identifiant, autre structure
    assert not any(c.regle == "reperage.doublon" for c in controler_projet(session, projet))
    modifier_appareil(session, k2, identifiant="-K1")
    doublons = [c for c in controler_projet(session, projet) if c.regle == "reperage.doublon"]
    assert [(c.gravite.value, c.objet) for c in doublons] == [("erreur", "=A1+S01-K1")]
    # Une lettre qui ne correspond pas à la catégorie de l'article : avertissement.
    ajouter_appareil(session, projet, identifiant="-F9", structure=S01, article="volta:RL-24-1W")
    assert any(c.objet == "=A1+S01-F9" and c.gravite.value == "avertissement" for c in controler_projet(session, projet))
    with pytest.raises(ErreurDepot, match="refusé"):
        modifier_appareil(session, k2, identifiant="K1")
    assert session.scalar(select(Journal).where(Journal.entite == "appareil", Journal.action == "modification")) is not None


def test_nomenclature(session, projet):
    x1 = ajouter_appareil(session, projet, identifiant="-X1", structure=S01)
    ajouter_bornes(session, x1, "acme:TB-2.5-GR", 3)
    ajouter_appareil(session, projet, structure=S01, article="volta:RL-24-1W", libelle="Relais", proprietes={"etat": "neuf"})
    ajouter_appareil(session, projet, structure="=A1+S02", article="volta:PS-24-5")
    ajouter_appareil(session, projet, structure=S01, article="acme:KIT-X10")

    n = calculer(session, projet)
    x11 = [l for l in n.lignes if l.repere == "=A1+S01-X1:1"]
    assert [(l.type, l.article, l.quantite) for l in x11] == [("article", "acme:TB-2.5-GR", 1), ("accessoire", "acme:MK-5", 1)]
    assert x11[0].premiere and not x11[1].premiere and x11[0].nb_lignes_position == 2 and x11[0].structure == S01
    k1 = next(l for l in n.lignes if l.repere == "=A1+S01-K1")
    assert (k1.fournisseur, k1.reference_fournisseur, k1.prix) == ("direct", "RL24W", 12.40)
    assert (k1.identifiants, k1.libelle, k1.proprietes, k1.montant) == ({"interne": "D-0101"}, "Relais", {"etat": "neuf"}, 12.4)
    kit = [l for l in n.lignes if l.repere == "=A1+S01-X2"]
    assert [(l.type, l.article, l.quantite) for l in kit] == [
        ("article", "acme:KIT-X10", 1), ("composant", "acme:TB-2.5-GR", 10), ("composant", "acme:EP-2.5", 1),
        ("composant", "acme:STOP-35", 2)]
    assert n.totaux()["acme:MK-5"] == 3 and n.totaux()["acme:TB-2.5-GR"] == 13

    r = calculer(session, projet, regrouper=True)
    tb = next(l for l in r.lignes if l.article == "acme:TB-2.5-GR")
    assert tb.quantite == 13 and tb.reperes == ["=A1+S01-X1:1", "=A1+S01-X1:2", "=A1+S01-X1:3", "=A1+S01-X2"]
    assert next(l for l in r.lignes if l.article == "acme:MK-5").quantite == 3
    assert len({l.article for l in r.lignes}) == len(r.lignes)

    s02 = calculer(session, projet, structure="+S02")
    assert [l.repere for l in s02.lignes] == ["=A1+S02-G1"]
    assert {l.repere for l in calculer(session, projet, structure="+S01").lignes} >= {"=A1+S01-K1", "=A1+S01-X1:2"}
    # Filtre par aspect : +S0 ne trouve pas +S01 ; un niveau inférieur (+S01.R1) reste dans +S01.
    assert calculer(session, projet, structure="+S0").lignes == []
    ajouter_appareil(session, projet, structure="=A1+S01.R1", article="volta:PS-24-5")
    assert "=A1+S01.R1-G1" in {l.repere for l in calculer(session, projet, structure="+S01").lignes}
    assert [l.repere for l in calculer(session, projet, structure="=A1+S02").lignes] == ["=A1+S02-G1"]
    assert calculer(session, projet, structure="=A2+S02").lignes == []


def test_supprimer_appareil(session, projet):
    k1 = ajouter_appareil(session, projet, structure=S01, article="volta:RL-24-1W")
    supprimer_appareil(session, k1)
    assert projet.appareils == []
    assert ajouter_appareil(session, projet, structure=S01, article="volta:RL-24-1W").identifiant == "-K1"


def test_revisions_instantane_diff_et_visas(session, projet):
    k1 = ajouter_appareil(session, projet, structure=S01, article="volta:RL-24-1W")
    r1 = nouvelle_revision(session, projet, "Premier jet")
    assert r1.indice == "0.1"
    with pytest.raises(ErreurDepot, match="déjà ouverte"):
        nouvelle_revision(session, projet, "autre")
    with pytest.raises(ErreurDepot, match="figer d'abord"):
        viser(session, r1, "etabli")
    figer_revision(session, r1)
    assert r1.statut is StatutRevision.FIGEE and r1.diff == {"ajoutes": [], "modifies": [], "supprimes": [], "premiere": True}
    assert [a["repere"] for a in r1.instantane["appareils"]] == ["=A1+S01-K1"]
    assert r1.instantane["structures"] == ["+S01", "=A1"] and r1.instantane["standard"]["version"] == "1"
    viser(session, r1, "etabli", "DR")
    with pytest.raises(ErreurDepot, match="déjà apposé"):
        viser(session, r1, "etabli")
    with pytest.raises(ErreurDepot, match="inconnue"):
        viser(session, r1, "signe")
    assert any(c.regle == "revision.visa" for c in controler_projet(session, projet))

    ajouter_appareil(session, projet, structure=S01, article="volta:PS-24-5")
    ajouter_article(session, k1.principales[0], "volta:VR-30")
    r2 = nouvelle_revision(session, projet, "Ajout alimentation")
    assert r2.indice == "0.2"
    figer_revision(session, r2)
    assert r2.diff["ajoutes"] == [{"objet": "=A1+S01-G1"}]
    assert [d["objet"] for d in r2.diff["modifies"]] == ["=A1+S01-K1"] and "fonctions" in r2.diff["modifies"][0]["champs"]

    # Validation refusée tant qu'il reste une erreur (ici un doublon de repère).
    ajouter_appareil(session, projet, identifiant="-K1", structure=S01, article="volta:RL-24-1W")
    r3 = nouvelle_revision(session, projet, "Validation", evenement="validation")
    assert r3.indice == "1.0"
    with pytest.raises(ErreurDepot, match="validation refusée"):
        figer_revision(session, r3)

    # Une révision figée ne change plus.
    r2.description = "réécrite"
    with pytest.raises(ErreurEcriture, match="figée"):
        session.flush()
    session.rollback()


def test_export_nomenclature_xlsx_et_csv(session, projet, tmp_path):
    import openpyxl

    from tableau.db.depot_projets import moteur_projet
    from tableau.exports.contexte import contexte_nomenclature
    from tableau.exports.moteur import ErreurExport, exporter

    x1 = ajouter_appareil(session, projet, identifiant="-X1", structure=S01)
    ajouter_bornes(session, x1, "acme:TB-2.5-GR", 4)
    ajouter_appareil(session, projet, structure=S01, article="volta:PS-24-5")
    ajouter_appareil(session, projet, structure="=A1+S02", article="volta:PS-24-5")
    r = nouvelle_revision(session, projet, "Premier jet")
    figer_revision(session, r)
    viser(session, r, "etabli", "DR")
    g = next(x for x in moteur_projet(projet).standard.exports if x.code == "nomenclature")
    ctx = contexte_nomenclature(session, projet, "+S01", options=g.options)
    nom, contenu = exporter(g, ctx, "xlsx")
    assert nom == "Nomenclature_P1+S01_0.1.xlsx"
    (tmp_path / "n.xlsx").write_bytes(contenu)
    wb = openpyxl.load_workbook(tmp_path / "n.xlsx")
    assert wb.sheetnames == ["Couverture", "Matériel"]
    couverture = wb["Couverture"]
    assert couverture["A3"].value == "Projet de démonstration — +S01"
    assert [c.value for c in couverture[7]][:5] == ["0.1", couverture["B7"].value, "Premier jet", "DR", None]
    lignes = [[c.value for c in row] for row in wb["Matériel"].iter_rows(min_row=2)]
    assert ["=A1+S01-G1", "Alimentation 24 V DC 5 A", 1, "Volta Composants (fictif) PS-24-5"] in [l[:4] for l in lignes]
    tb = next(l for l in lignes if l[3] == "ACME Électrique (fictif) TB-2.5-GR")
    assert tb[2] == 4 and tb[0].startswith("=A1+S01-X1:1, ")
    assert next(l for l in lignes if l[3] == "ACME Électrique (fictif) MK-5")[2] == 4  # accessoire fixe de la borne
    tout = contexte_nomenclature(session, projet, options=g.options)
    assert next(l for l in tout["lignes"] if l["article"] == "volta:PS-24-5")["quantite"] == 2  # regroupé : deux armoires
    nom_csv, csv_ = exporter(g, ctx, "csv")
    texte = csv_.decode("utf-8-sig").splitlines()
    assert nom_csv.endswith(".csv") and texte[0].startswith("Repère;Désignation") and ";" in texte[1]
    with pytest.raises(ErreurExport, match="non prévu"):
        exporter(g, ctx, "pdf")


from .test_profil import PROFILS_EXTERNES


@pytest.mark.parametrize("dossier", PROFILS_EXTERNES or [pytest.param(None, marks=pytest.mark.skip("TABLEAU_PROFILS vide"))])
def test_profils_externes_exports(session, dossier, tmp_path):
    """Pour un profil hors dépôt : chaque gabarit de nomenclature et de schéma s'exporte sur un projet minimal."""
    from tableau.db.depot_projets import moteur_projet
    from tableau.exports.contexte import contexte_nomenclature, contexte_schema
    from tableau.exports.moteur import ecrire

    charger_demo(session, dossier)
    lu = lire_profil(dossier)
    projet = creer_projet(session, lu.profil.code, "TEST", "Projet de test")
    r = nouvelle_revision(session, projet, "Essai")
    figer_revision(session, r)
    for g in moteur_projet(projet).standard.exports:
        if g.type == "nomenclature":
            for f in g.formats:
                assert ecrire(g, contexte_nomenclature(session, projet, options=g.options), tmp_path, f).stat().st_size > 0
        elif g.type == "schema":
            for f in g.formats:
                assert ecrire(g, contexte_schema(session, projet, options=g.options), tmp_path, f).stat().st_size > 0


def test_evolution_du_schema_ne_change_pas_une_version_publiee(session, profil_demo):
    """Une version publiée par un noyau plus ancien (sans un champ ajouté depuis) se recharge sans erreur."""
    v = charger_profil(session, profil_demo, publier=True).version
    ancien = json_copie(v.contenu)
    del ancien["standard"]["revision"]["visas"]
    session.execute(type(v).__table__.update().where(type(v).id == v.id).values(contenu=ancien, empreinte="0" * 64))
    session.expire_all()
    assert charger_profil(session, profil_demo).action == "inchangee"


def json_copie(d):
    import json

    return json.loads(json.dumps(d))
