"""Boîte noire, câbles et fiches, comme EPLAN : repère transmis par la boîte noire à ce qui est posé dedans (imbrication,
« Schachteln » : `-H1` dans `-U1` devient `-U1-H1`), reprise du repère par la gauche (« BMK-Übernahme »), contenu supprimé
avec la boîte, modèles de fonction en double (P007016), appareils raccordés comme source et cible d'un câble
(« Angeschlossene Geräte als Quelle und Ziel verwenden »), blindage de représentation externe, changement d'article
d'un câble qui change ses conducteurs."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from tableau.constats import Gravite
from tableau.db.base import ouvrir_session
from tableau.db.controles import controler_appareils
from tableau.db.depot import ErreurDepot
from tableau.db.depot_boites_noires import (
    appareil_a_reprendre,
    poser_boite_noire,
    poser_symbole_dans_boite,
    poser_symbole_sans_repere,
    redimensionner,
    symboles_de_boite,
)
from tableau.db.depot_cables import (
    affecter_conducteurs,
    changer_article_cable,
    conducteur_par_designation,
    conducteurs_de,
    controler_cable,
    creer_cable,
    lire_cable,
    modifier_cable,
    poser_blindage,
    poser_cable,
    regler_blindage,
    verifier_article_cable,
)
from tableau.db.depot_fiches import apparier_fiches, creer_fiche
from tableau.db.depot_projets import (
    ajouter_appareil,
    ajouter_bornes,
    creer_bornier,
    creer_projet,
    modifier_appareil,
)
from tableau.db.depot_schemas import (
    calculer_schema,
    creer_page,
    deplacer,
    placer,
    supprimer,
)
from tableau.regles import VERIFIABLES_EN_LIGNE, regle

from .test_cables import _fonction as _fonction_ap
from .test_cables import _scene as _scene_cables
from .test_projets import charger_demo
from .test_schemas import DOC, S01

ARTICLE_DOUBLE = """
  # Contacteur dont les deux contacts à fermeture ont reçu les mêmes désignations (P007016 d'EPLAN).
  - fabricant: volta
    reference: KM-DOUBLE
    designation: {fr: "Contacteur, modèles en double", de: "Schütz, doppelte Schablonen", en: "Contactor, duplicate templates"}
    categorie: relais/interface
    fonctions:
      - definition: bobine
        nom: bobine
        principale: true
        points: [{marquage: A1, point: A1}, {marquage: A2, point: A2}]
      - definition: contact_no
        nom: contact1
        points: [{marquage: "13", point: entree}, {marquage: "14", point: sortie}]
      - definition: contact_no
        nom: contact2
        points: [{marquage: "13", point: entree}, {marquage: "14", point: sortie}]
"""


@pytest.fixture
def profil(copie_demo):
    f = copie_demo / "bibliotheque" / "articles" / "appareils.yaml"
    f.write_text(f.read_text(encoding="utf-8") + ARTICLE_DOUBLE, encoding="utf-8")
    return copie_demo


@pytest.fixture
def projet(session, profil):
    charger_demo(session, profil)
    p = creer_projet(session, "demo", "P1", "Projet un")
    ajouter_appareil(session, p, identifiant="-A9", structure=S01, lettre="A")
    ajouter_appareil(session, p, identifiant="-A8", structure=S01, lettre="A")
    ajouter_appareil(session, p, identifiant="-K1", structure="=A2+S05", article="volta:RL-24-1W")
    ajouter_appareil(session, p, identifiant="-K2", structure=S01, article="volta:RL-24-1W")
    return p


def _ap(projet, identifiant):
    return next(a for a in projet.appareils if a.identifiant.endswith(identifiant))


def _f(ap, nom):
    return next(f for f in ap.fonctions if f.nom == nom)


def _regles(session, projet, code):
    return [c for c in controler_appareils(session, projet) if c.regle == code]


# --- 1 et 2. repère transmis par la boîte : imbrication ------------------------------------------------------


def test_symbole_d_un_autre_appareil_dans_la_boite(session, projet):
    page = creer_page(session, projet, "21", "x", DOC)
    a9, k1 = _ap(projet, "-A9"), _ap(projet, "-K1")
    b = poser_boite_noire(session, page, a9.fonctions[0], 30, 40, largeur=60, hauteur=40, designations=["24V"])
    # La bobine de -K1 posée dans la boîte : -K1 prend le repère et la structure de la boîte (EPLAN : =A1+S01-A9-K1).
    p = poser_symbole_dans_boite(session, b, 50, 50, fonction=_f(k1, "bobine"))
    assert (k1.identifiant, k1.repere, k1.imbrique_dans) == ("-A9-K1", "=A1+S01-A9-K1", a9)
    assert symboles_de_boite(b) == [p]
    # Renvois et liste de liaisons le montrent ainsi ; la syntaxe du repère est admise (repère subordonné).
    assert not [c for c in controler_appareils(session, projet) if c.objet == "=A1+S01-A9-K1" and c.gravite is Gravite.ERREUR]
    # La boîte renommée : l'appareil imbriqué suit.
    modifier_appareil(session, a9, identifiant="-A5")
    assert k1.identifiant == "-A5-K1"
    # Sorti de la boîte : il reprend son dernier niveau (EPLAN : -U1-H2 redevient -H2), structure gardée.
    deplacer(session, p, 200, 50)
    assert (k1.identifiant, k1.imbrique_dans, k1.repere) == ("-K1", None, "=A1+S01-K1")
    # Remis dedans par un placement ordinaire, puis la boîte rétrécie le laisse dehors.
    deplacer(session, p, 80, 70)
    assert k1.identifiant == "-A5-K1"
    redimensionner(session, b, largeur=40, hauteur=40)
    assert k1.identifiant == "-K1"
    # La boîte qui bouge emporte ce qui est posé dedans, sans changer l'imbrication.
    deplacer(session, p, 50, 50)
    deplacer(session, b, 130, 40)
    assert (p.x, p.y) == (150, 50) and k1.identifiant == "-A5-K1"


def test_boite_dans_la_boite_et_plusieurs_boites(session, projet):
    page = creer_page(session, projet, "21", "x", DOC)
    a9, a8, k1, k2 = (_ap(projet, x) for x in ("-A9", "-A8", "-K1", "-K2"))
    poser_boite_noire(session, page, a9.fonctions[0], 30, 40, largeur=80, hauteur=60, designations=["1"])
    poser_boite_noire(session, page, a8.fonctions[0], 50, 60, largeur=30, hauteur=30, designations=["1"])
    # Une boîte dans une boîte s'imbrique aussi ; ce qui est dans la boîte intérieure prend les deux niveaux.
    placer(session, page, _f(k2, "bobine"), 60, 70)
    assert (a8.identifiant, k2.identifiant) == ("-A9-A8", "-A9-A8-K2")
    # -K1 dans les boîtes de deux appareils (sur deux pages) : imbriqué dans la première, signalé.
    placer(session, page, _f(k1, "bobine"), 35, 45)
    page2 = creer_page(session, projet, "22", "y", DOC)
    a7 = ajouter_appareil(session, projet, identifiant="-A7", structure=S01, lettre="A")
    poser_boite_noire(session, page2, a7.fonctions[0], 30, 40, largeur=60, hauteur=40, designations=["1"])
    placer(session, page2, _f(k1, "contact"), 50, 50)
    assert k1.identifiant == "-A9-K1"
    c = _regles(session, projet, "boite_noire.imbrication")
    assert [(x.objet, x.gravite) for x in c] == [("=A1+S01-A9-K1", Gravite.AVERTISSEMENT)]
    assert "imbriqué dans =A1+S01-A9, pas dans =A1+S01-A7" in c[0].message
    r = regle("boite_noire.imbrication")
    assert r.en_ligne and r.libelle["de"] == "Betriebsmittel in Black Boxes mehrerer Betriebsmittel" and "ß" not in str(r.libelle)


def test_imbrication_reglable_par_categorie(session, copie_demo):
    """`reperage.imbrication` du standard (onglet « Vererbung » d'EPLAN) : sans « appareils », un relais posé dans la
    boîte garde son repère."""
    f = copie_demo / "standard" / "reperage.yaml"
    f.write_text(f.read_text(encoding="utf-8").replace("  numerotation: premier_libre\n",
                                                        "  numerotation: premier_libre\n  imbrication: [fiches]\n"),
                 encoding="utf-8")
    charger_demo(session, copie_demo)
    p = creer_projet(session, "demo", "P1", "Projet un")
    a9 = ajouter_appareil(session, p, identifiant="-A9", structure=S01, lettre="A")
    k1 = ajouter_appareil(session, p, identifiant="-K1", structure=S01, article="volta:RL-24-1W")
    page = creer_page(session, p, "21", "x", DOC)
    b = poser_boite_noire(session, page, a9.fonctions[0], 30, 40, largeur=60, hauteur=40, designations=["1"])
    poser_symbole_dans_boite(session, b, 50, 50, fonction=_f(k1, "bobine"))
    assert k1.identifiant == "-K1" and k1.imbrique_dans is None


# --- 3. reprise du repère par la gauche --------------------------------------------------------------------------


def test_reprise_du_repere(session, projet):
    page = creer_page(session, projet, "21", "x", DOC)
    a9, k1 = _ap(projet, "-A9"), _ap(projet, "-K1")
    placer(session, page, _f(k1, "bobine"), 100, 150)
    # Le symbole sans repère reprend celui du symbole à sa gauche, à la même hauteur (EPLAN, IEC : depuis la gauche).
    p = poser_symbole_sans_repere(session, page, 140, 150, symbole="contact_no", nom="aux")
    assert p.fonction.appareil is k1 and p.fonction.nom == "aux" and not p.fonction.est_principale
    assert appareil_a_reprendre(page, 100, 200, "dessus") is k1  # depuis le dessus, à la même abscisse
    with pytest.raises(ErreurDepot, match="aucun repère à reprendre"):
        poser_symbole_sans_repere(session, page, 140, 300, symbole="contact_no")
    # Dans une boîte : seuls comptent les symboles de la boîte (-K1, dehors à gauche, est ignoré), sinon la boîte.
    b = poser_boite_noire(session, page, a9.fonctions[0], 160, 140, largeur=60, hauteur=30, designations=["1"])
    q = poser_symbole_sans_repere(session, page, 190, 150, symbole="contact_no")
    assert q.fonction.appareil is a9 and q in symboles_de_boite(b)
    assert appareil_a_reprendre(page, 210, 150) is a9


# --- 4. contenu supprimé avec la boîte ------------------------------------------------------------------------------


def test_contenu_supprime_avec_la_boite(session, projet):
    page = creer_page(session, projet, "21", "x", DOC)
    a9, a8, k1 = _ap(projet, "-A9"), _ap(projet, "-A8"), _ap(projet, "-K1")
    b = poser_boite_noire(session, page, a9.fonctions[0], 30, 40, largeur=80, hauteur=60, designations=["1"])
    poser_boite_noire(session, page, a8.fonctions[0], 70, 60, largeur=30, hauteur=30, designations=["1"])
    p = poser_symbole_dans_boite(session, b, 50, 50, symbole="contact_no", nom="aux")
    placer(session, page, _f(k1, "bobine"), 40, 80)
    assert k1.identifiant == "-A9-K1"
    supprimer(session, b, contenu=True)
    session.expire_all()
    # Symboles et boîte posés dedans partent avec elle ; les fonctions restent (non placées), -K1 reprend son repère.
    assert not page.placements and not page.boites_noires
    assert p.fonction in a9.fonctions and k1.identifiant == "-K1" and a8.identifiant == "-A8"
    # Sans contenu : la boîte seule.
    b = poser_boite_noire(session, page, a9.fonctions[0], 30, 40, largeur=80, hauteur=60, designations=["1"])
    placer(session, page, _f(k1, "bobine"), 40, 80)
    supprimer(session, b)
    session.expire_all()
    assert len(page.placements) == 1 and k1.identifiant == "-K1"


# --- 5. modèles de fonction en double (P007016) --------------------------------------------------------------------


def test_modeles_de_fonction_en_double(session, projet):
    km = ajouter_appareil(session, projet, identifiant="-Q1", structure=S01, article="volta:KM-DOUBLE")
    c = [x for x in controler_appareils(session, projet, [km]) if x.regle == "appareil.modele_double"]
    assert [(x.objet, x.gravite) for x in c] == [("=A1+S01-Q1", Gravite.AVERTISSEMENT)]
    assert c[0].message == "modèles de fonction en double : contact1, contact2 ont les mêmes désignations de points (13 14)"
    assert not _regles(session, projet, "appareil.modele_double")[1:]  # -K1, -K2 : un seul contact chacun
    r = regle("appareil.modele_double")
    assert r.libelle["de"] == "Doppelte Funktionsschablonen" and "appareil.modele_double" in VERIFIABLES_EN_LIGNE


# --- 6. appareils raccordés comme source et cible ------------------------------------------------------------------


def test_appareils_raccordes_comme_source_et_cible(session, projet):
    """-X1:1 → -X2:1 (fiche mâle) ; -X3:1 (fiche femelle, appariée à -X2) → -X5:1 coupée par le câble -W1. Les broches
    sautées, la source du câble est -X1, au-delà de la fiche ; la liste de liaisons montre toujours les broches."""
    p = projet
    x1 = creer_bornier(session, p, "-X1", S01)
    ajouter_bornes(session, x1, "acme:TB-2.5-GR", 1)
    x5 = creer_bornier(session, p, "-X5", S01)
    ajouter_bornes(session, x5, "acme:TB-2.5-GR", 1)
    x2 = creer_fiche(session, p, "acme:CON-M12-4M", "-X2", S01)
    x3 = creer_fiche(session, p, "acme:CON-M12-4F", "-X3", S01)
    apparier_fiches(session, x2, x3)
    page = creer_page(session, p, "1", "Fiches", DOC)
    placer(session, page, _fonction_ap(x1, "etage", "1"), 57.5, 60)
    placer(session, page, _fonction_ap(x2, "1", "1"), 57.5, 100)
    placer(session, page, _fonction_ap(x3, "1", "1"), 77.5, 100)
    placer(session, page, _fonction_ap(x5, "etage", "1"), 77.5, 140)
    w1 = creer_cable(session, p, "acme:CBL-4X0.5-CY", "-W1", S01)
    poser_cable(session, page, w1, 70, 125, 90, 125)
    affecter_conducteurs(session, w1)
    x = lire_cable(session, w1)
    assert (x["source"], x["cible"], x["appareils_raccordes"]) == (["=A1+S01-X3"], ["=A1+S01-X5"], False)
    modifier_cable(session, w1, raccordes=True)
    x = lire_cable(session, w1)
    assert (x["source"], x["cible"], x["appareils_raccordes"]) == (["=A1+S01-X1"], ["=A1+S01-X5"], True)
    k = next(k["connexion"] for k in x["conducteurs"] if k["connexion"])
    assert (k["de"], k["de_appareil"], k["de_fiche"], k["de_broche"]) == ("=A1+S01-X1:1", "=A1+S01-X1", "=A1+S01-X3", "1")
    # La liste de liaisons et le plan de câble : broches dans la liste, appareils raccordés dans le plan.
    sc = calculer_schema(session, p)
    assert any(c.a.designation == "=A1+S01-X3:1" or c.b.designation == "=A1+S01-X3:1" for c in sc.connexions_listees())
    from tableau.exports.contexte import contexte_schema

    ctx = contexte_schema(session, p)
    assert next(c for c in ctx["cables"] if c["cable"] == "=A1+S01-W1")["source"] == "=A1+S01-X1"
    modifier_cable(session, w1, raccordes=False)
    assert "appareils_raccordes" not in w1.proprietes


# --- 7. blindage de représentation externe -----------------------------------------------------------------------


def test_blindage_externe(session):
    """Blindage relié aux deux bouts (deux pages) de représentation externe : ses connexions sortent de la liste de
    liaisons et du navigateur des connexions (EPLAN : « externe Verbindung »)."""
    sc0 = _scene_cables(session)
    p, page, x1 = sc0["projet"], sc0["page"], sc0["x1"]
    ajouter_bornes(session, x1, "acme:TB-2.5-PE", 1)
    placer(session, page, _fonction_ap(x1, "etage", "6"), 117.5, 60)
    x9 = creer_bornier(session, p, "-X9", "=A1+S02")
    ajouter_bornes(session, x9, "acme:TB-2.5-PE", 1)
    page2 = creer_page(session, p, "2", "Suite", S01)
    placer(session, page2, _fonction_ap(x9, "etage", "1"), 117.5, 60)
    w3 = creer_cable(session, p, "acme:CBL-4X0.5-CY", "-W3", "=A1")
    b = poser_blindage(session, page, w3, 55, 125, 120, 125, "fin", "haut", nom="SH")
    poser_blindage(session, page2, w3, 55, 125, 120, 125, "fin", "haut", nom="SH")
    sh = conducteur_par_designation(w3, "SH")
    sc = calculer_schema(session, p)
    blindees = sc.cables[w3.id].blindes[sh.id]
    assert len(blindees) == 2 and not sc.connexions_externes
    regler_blindage(session, b, externe=True)
    assert sh.proprietes["externe"] is True
    sc = calculer_schema(session, p)
    assert set(sc.connexions_externes) == set(sc.cables[w3.id].blindes[sh.id])
    listees = sc.connexions_listees()
    assert len(listees) == len(sc.resultat.connexions) - 2
    from tableau.exports.contexte import contexte_schema

    ctx = contexte_schema(session, p)
    assert all(c["conducteur"] != "SH" for c in ctx["connexions"])
    x = lire_cable(session, w3, sc)
    assert next(k for k in x["conducteurs"] if k["designation"] == "SH")["externe"] is True
    regler_blindage(session, b, externe=False)
    assert "externe" not in sh.proprietes


# --- 8. changement d'article d'un câble qui change les conducteurs ----------------------------------------------


def test_changement_d_article_qui_change_les_conducteurs(session):
    sc0 = _scene_cables(session)
    p, page = sc0["projet"], sc0["page"]
    w2 = creer_cable(session, p, "acme:CBL-7G0.75-NR", "-W2", "=A1")
    poser_cable(session, page, w2, 50, 115, 110, 105)
    affecter_conducteurs(session, w2)  # 1, 2, 3, 4 et GNYE affectés ; 5, 6 libres
    art = next(af.article for f in w2.principales for af in f.articles)
    from tableau.db.depot_projets import _article

    nouveau = _article(session, p.profil, "acme:CBL-5G1.5")
    r = verifier_article_cable(w2, nouveau)
    assert r["repris"] == ["GNYE"] and r["crees"] == ["BK", "BN", "GY", "BU"] and r["retires"] == ["5", "6"]
    assert [x.split(" ")[0] for x in r["hors_article"]] == ["=A1-W2:1", "=A1-W2:2", "=A1-W2:3", "=A1-W2:4"]
    assert r["conflits"] == []
    r = changer_article_cable(session, w2, "acme:CBL-5G1.5")
    assert r["ecrit"] and art.cle == "acme:CBL-7G0.75-NR"
    assert [f.designation for f in conducteurs_de(w2)] == ["BK", "BN", "GY", "BU", "GNYE", "1", "2", "3", "4"]
    gnye = conducteur_par_designation(w2, "GNYE")
    assert gnye.affectation is not None and gnye.proprietes["section"] == 1.5 and gnye.proprietes["role"] == "PE"
    assert conducteur_par_designation(w2, "1").affectation is not None  # affecté : gardé, hors du modèle de l'article
    # Les conducteurs gardés hors de l'article sont signalés (EPLAN : connexion qui ne recouvre aucun modèle).
    c = [x for x in controler_cable(w2) if x.regle == "cable.hors_article"]
    assert c[0].message == ("conducteur 1 hors du modèle de fonctions de l'article acme:CBL-5G1.5 "
                                         "(gardé après le changement d'article)")
    assert len(c) == 4 and "cable.hors_article" in VERIFIABLES_EN_LIGNE
    # Les nouveaux conducteurs, libres, s'affectent ; retour à l'article d'origine : 1 à 4 reprennent leur modèle.
    r = changer_article_cable(session, w2, "acme:CBL-7G0.75-NR")
    assert r["repris"] == ["GNYE", "1", "2", "3", "4"] and r["crees"] == ["5", "6"] and r["retires"] == ["BK", "BN", "GY", "BU"]
    assert not [x for x in controler_cable(w2) if x.regle == "cable.hors_article"]
    # Conflit : un conducteur affecté de même désignation mais d'une autre forme ne peut pas être repris ; rien n'est écrit.
    un = conducteur_par_designation(w2, "GNYE")
    un.definition = next(f for f in conducteurs_de(_cable_blinde(session, p)) if f.type == "blindage").definition
    with pytest.raises(ErreurDepot, match="n'a pas la même forme"):
        changer_article_cable(session, w2, "acme:CBL-5G1.5")
    assert next(af.article.cle for f in w2.principales for af in f.articles) == "acme:CBL-7G0.75-NR"


def _cable_blinde(session, p):
    return creer_cable(session, p, "acme:CBL-4X0.5-CY", "-W8", "=A1")


# --- API, ligne de commande, échange XML, macro -----------------------------------------------------------------


@pytest.fixture
def base(fabrique, url_base, profil):
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        charger_demo(s, profil)
        p = creer_projet(s, "demo", "P1", "Projet un")
        ajouter_appareil(s, p, identifiant="-A9", structure=S01, lettre="A")
        ajouter_appareil(s, p, identifiant="-K1", structure=S01, article="volta:RL-24-1W")
        page = creer_page(s, p, "21", "x", DOC)
        x1 = creer_bornier(s, p, "-X1", S01)
        ajouter_bornes(s, x1, "acme:TB-2.5-GR", 4)
        creer_cable(s, p, "acme:CBL-7G0.75-NR", "-W2", S01)
        creer_cable(s, p, "acme:CBL-4X0.5-CY", "-W3", S01)
        s.commit()
        return url, str(p.id), str(page.id)


def test_api(base):
    from tableau.api import creer_app

    url, projet, page = base
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    schema = c.get(f"/projets/{projet}/schema").json()
    ap = {a["repere"]: a for a in schema["appareils"]}
    a9 = ap["=A1+S01-A9"]
    k1 = {f["nom"]: f for f in ap["=A1+S01-K1"]["fonctions"]}
    b = c.post(f"/pages/{page}/boites_noires", json={"fonction": a9["fonctions"][0]["id"], "x": 30, "y": 40, "largeur": 60,
                                                     "hauteur": 40, "designations": ["1"]}).json()["id"]
    r = c.post(f"/boites_noires/{b}/symboles", json={"fonction": k1["bobine"]["id"], "x": 50, "y": 50})
    assert r.status_code == 200, r.text
    reperes = {a["repere"] for a in c.get(f"/projets/{projet}/schema").json()["appareils"]}
    assert "=A1+S01-A9-K1" in reperes
    r = c.post(f"/pages/{page}/symboles_sans_repere", json={"symbole": "contact_no", "x": 70, "y": 50, "nom": "aux"})
    assert r.status_code == 200, r.text
    assert c.post(f"/pages/{page}/symboles_sans_repere", json={"symbole": "contact_no", "x": 300, "y": 300}).status_code == 422
    # La boîte supprimée part avec ce qui est dedans ; -K1 reprend son repère.
    assert c.delete(f"/boites_noires/{b}").status_code == 200
    schema = c.get(f"/projets/{projet}/schema").json()
    assert "=A1+S01-K1" in {a["repere"] for a in schema["appareils"]}
    assert not [x for p in schema["pages"] for x in p.get("placements", [])]
    # Câble : appareils raccordés ; changement d'article qui change les conducteurs (rapport).
    w2 = next(a for a in schema["appareils"] if a["repere"] == "=A1+S01-W2")["id"]
    assert c.patch(f"/appareils/{w2}/cable", json={"appareils_raccordes": True}).status_code == 200
    assert c.get(f"/appareils/{w2}/cable").json()["appareils_raccordes"] is True
    r = c.patch(f"/projets/{projet}/appareils", json={"appareils": [w2], "valeurs": {"article": "acme:CBL-5G1.5"}})
    assert r.status_code == 200, r.text
    rapport = r.json()["articles"][0]
    assert rapport["crees"] == ["BK", "BN", "GY", "BU"] and rapport["retires"] == ["1", "2", "3", "4", "5", "6"]
    assert {x["regle"] for x in c.get("/profils/demo/projets/P1/controles").json()} >= {"appareil.article"}


def test_cli(base, capsys):
    from tableau.cli import main

    url, _, _ = base
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "boite-noire", "poser", "demo", "P1", "21", "30", "40", "--largeur", "60", "--hauteur", "40",
                 "--point", "1", "--", "-A9"]) == 0
    capsys.readouterr()
    assert main([*db, "boite-noire", "symbole", "demo", "P1", "21", "50", "50", "--de-appareil=-K1", "--de", "bobine",
                 "--", "-A9"]) == 0
    assert "=A1+S01-A9-K1 (bobine)" in capsys.readouterr().out
    assert main([*db, "symbole", "reprendre", "demo", "P1", "21", "70", "50", "--symbole", "contact_no", "--nom", "aux"]) == 0
    assert "=A1+S01-A9-K1 (aux) : symbole contact_no" in capsys.readouterr().out
    assert main([*db, "boite-noire", "supprimer", "demo", "P1", "21", "--", "-A9"]) == 0
    assert "avec 2 objet(s) posé(s) dedans" in capsys.readouterr().out
    assert main([*db, "cable", "regler", "demo", "P1", "--raccordes", "oui", "--", "-W2"]) == 0
    assert "source et cible sans les broches" in capsys.readouterr().out
    assert main([*db, "cable", "regler", "demo", "P1", "--blindage", "SH", "--externe", "oui", "--", "-W3"]) == 0
    assert "représentation externe" in capsys.readouterr().out
    assert main([*db, "appareil", "modifier", "demo", "P1", "--article", "acme:CBL-5G1.5", "--", "-W2"]) == 0
    assert "créés : BK, BN, GY, BU ; retirés : 1, 2, 3, 4, 5, 6" in capsys.readouterr().out


def test_echange_xml_et_instantane_gardent_l_imbrication(session, projet):
    from tableau.db.depot_projets import projet_par_code
    from tableau.db.depot_xml import importer_xml
    from tableau.db.instantane import instantane
    from tableau.exports.xml_projet import exporter_xml

    page = creer_page(session, projet, "21", "x", DOC)
    a9, k1 = _ap(projet, "-A9"), _ap(projet, "-K1")
    b = poser_boite_noire(session, page, a9.fonctions[0], 30, 40, largeur=60, hauteur=40, designations=["1"])
    poser_symbole_dans_boite(session, b, 50, 50, fonction=_f(k1, "bobine"))
    assert next(a for a in instantane(session, projet)["appareils"] if a["repere"] == "=A1+S01-A9-K1")["imbrique_dans"] == "=A1+S01-A9"
    importer_xml(session, exporter_xml(session, projet), "COPIE")
    copie = projet_par_code(session, projet.profil, "COPIE")
    k = next(a for a in copie.appareils if a.identifiant == "-A9-K1")
    assert k.imbrique_dans.identifiant == "-A9"
    # Une macro de la boîte écrit le dernier niveau (-K1) : l'insertion le réimbrique.
    from tableau.db.depot_macros import creer_macro

    m = creer_macro(session, page, "boite-a9", boite=b)
    assert {a["identifiant"] for a in m["appareils"]} == {"-A9", "-K1"}
