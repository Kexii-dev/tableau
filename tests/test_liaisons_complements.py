"""Liaisons, compléments comme EPLAN : lignes de liaison dessinées à la main (en plus de l'autoconnecting),
ordre de câblage choisi au nœud (cibles d'un T ou d'un angle), modification d'un potentiel depuis le
navigateur des potentiels, numérotation par point de départ et d'arrivée, renvoi d'un pont entre bornes de
pages différentes ; contrôles, en ligne, rendu, XML, instantané, macros, API et ligne de commande."""

from __future__ import annotations

import pytest

from tableau.db.depot import ErreurDepot
from tableau.db.depot_borniers import ajouter_pont
from tableau.db.depot_liaisons import numeroter_liaisons
from tableau.db.depot_schemas import (
    ajouter_liaison,
    calculer_schema,
    cibles_liaison,
    constats_lignes_liaison,
    definir_liaison,
    definir_potentiel,
    deplacer,
    deplacer_ligne_liaison,
    dessiner_liaison,
    modifier_potentiel,
    origine_liaison,
    placer,
    potentiels_du_projet,
    regler_cibles,
    segments_page,
    supprimer,
    tourner,
)
from tableau.schemas.rendu import rendre_page

from .test_liaisons import A1, A2, G1M, G1P, K11, X1, _connexion, _numeros, _regle
from .test_schemas import _fonction, _schema, projet_demo

X2, X3, X4 = (f"=A1+S01-X1:{n}" for n in (2, 3, 4))


@pytest.fixture
def projet(session):
    return projet_demo(session)


def _cles(sc) -> set[tuple[str, str]]:
    return {c.cle for c in sc.resultat.connexions}


def _bornes_3_4(session, projet, page):
    """-X1:3 en (150, 80) haut / (150, 90) bas, -X1:4 en (180, 120) haut / (180, 130) bas : pas alignés."""
    placer(session, page, _fonction(projet, "-X1", designation="3"), 147.5, 80)
    placer(session, page, _fonction(projet, "-X1", designation="4"), 177.5, 120)


# --- lignes de liaison dessinées ----------------------------------------------------------------------


def test_ligne_de_liaison_entre_points_non_alignes(session, projet):
    s = _schema(session, projet)
    p21 = s["p21"]
    _bornes_3_4(session, projet, p21)
    assert (X3, X4) not in _cles(calculer_schema(session, projet))  # pas alignés : l'autoconnecting ne relie rien
    li = dessiner_liaison(session, p21, 150.8, 90.6, 180, 120)  # le bout s'accroche au point le plus proche
    assert (li.x1, li.y1, li.x2, li.y2) == (150, 90, 180, 120)
    sc = calculer_schema(session, projet)
    c = _connexion(sc, X3, X4)
    assert c.potentiel.designations == [X3, X4]
    oblique = [sg for sg in sc.segments[p21.id] if sg.ligne == li.id]
    assert len(oblique) == 1 and (oblique[0].x1, oblique[0].y1, oblique[0].x2, oblique[0].y2) == (150, 90, 180, 120)
    assert not [x for x in sc.constats if x.regle == "schema.ligne_liaison"]
    # Un point de définition de liaison se pose sur la ligne oblique et vaut pour sa connexion.
    definir_liaison(session, p21, 165, 105, numero="W9")
    assert _connexion(calculer_schema(session, projet), X3, X4).numero == "W9"
    # Déplacée (les deux bouts suivent) : elle ne touche plus rien ; un bout remis sur son point la relie.
    deplacer(session, li, 155, 90)
    assert (li.x1, li.y1, li.x2, li.y2) == (155, 90, 185, 120)
    sc = calculer_schema(session, projet)
    assert (X3, X4) not in _cles(sc) and [x.regle for x in sc.constats].count("schema.ligne_liaison") == 1
    deplacer_ligne_liaison(session, li, 150, 90, 180, 120)
    assert (X3, X4) in _cles(calculer_schema(session, projet))
    with pytest.raises(ErreurDepot, match="longueur nulle"):
        dessiner_liaison(session, p21, 150, 90, 150.5, 90.5)
    supprimer(session, li)
    assert (X3, X4) not in _cles(calculer_schema(session, projet))


def test_ligne_de_liaison_controles(session, projet):
    s = _schema(session, projet)
    p21 = s["p21"]
    _bornes_3_4(session, projet, p21)
    libre = dessiner_liaison(session, p21, 150, 80, 160, 70)  # second bout sur aucun point
    constats = [x for x in calculer_schema(session, projet).constats if x.regle == "schema.ligne_liaison"]
    assert len(constats) == 1 and "(160, 70)" in constats[0].message and constats[0].objet == "=A1+S01&EFS/21.3"
    assert [x.regle for x in constats_lignes_liaison(p21)] == ["schema.ligne_liaison"]  # vérifiable en ligne (page touchée)
    # Doublon d'une liaison de l'autoconnecting (mêmes deux points) : pas de seconde connexion.
    avant = len(segments_page(session, p21))
    dessiner_liaison(session, p21, 35, 55, 35, 65)
    assert len(segments_page(session, p21)) == avant
    sc = calculer_schema(session, projet)
    assert sorted(c.cle for c in sc.resultat.connexions if G1P in c.cle) == [(G1P, A1)]
    # Rendu : la ligne est un objet de l'éditeur, son bout libre marqué.
    svg = rendre_page(p21, sc, editeur=True)
    assert f'data-type="ligne_liaison" data-id="{libre.id}"' in svg and 'data-libre="true"' in svg and "bout-libre" in svg
    assert 'class="bout-libre"' not in rendre_page(p21, sc)


def test_ligne_de_liaison_en_ligne(session, projet):
    from tableau.db.en_ligne import constats_locaux
    from tableau.regles import CATALOGUE, VERIFIABLES_EN_LIGNE

    assert "schema.ligne_liaison" in VERIFIABLES_EN_LIGNE and "schema.ligne_liaison" in CATALOGUE
    s = _schema(session, projet)
    dessiner_liaison(session, s["p21"], 150, 80, 160, 70)
    assert "schema.ligne_liaison" in [c.regle for c in constats_locaux(session, projet, [], [s["p21"]])]


# --- ordre de câblage choisi au nœud ----------------------------------------------------------------------


def test_ordre_de_lecture_par_defaut(session, projet):
    _schema(session, projet)
    sc = calculer_schema(session, projet)
    assert {(G1P, A1), (A1, X1)} <= _cles(sc)


def test_ordre_choisi_au_t(session, projet):
    s = _schema(session, projet)
    t = s["t"]  # T tourné de 270° : bras haut (-G1:+), bas (-K1:A1), droite (vers -X1:1)
    regler_cibles(session, t, "droite,bas")
    assert (cibles_liaison(t), origine_liaison(t), t.cibles) == (["droite", "bas"], "haut", "bas,gauche")
    sc = calculer_schema(session, projet)
    assert (G1P, X1) in _cles(sc) and (X1, A1) in _cles(sc) and (G1P, A1) not in _cles(sc)
    # Origine en bas : la chaîne part de -K1:A1, et garde son sens (départ → arrivée).
    regler_cibles(session, t, ["haut", "droite"])
    sc = calculer_schema(session, projet)
    assert {(A1, G1P), (G1P, X1)} <= _cles(sc)
    # Les chemins graphiques suivent : -G1:+ → -X1:1 passe par le T et l'angle.
    regler_cibles(session, t, "droite,bas")
    sc = calculer_schema(session, projet)
    assert [(g.x1, g.y1, g.x2, g.y2) for g in sc.segments_connexion(_connexion(sc, G1P, X1))[s["p21"].id]] == [
        (35, 55, 35, 65), (35, 65, 100, 65), (100, 65, 100, 80)]
    # Liste de liaisons (numérotation) : de la source à la cible.
    numeroter_liaisons(session, projet)
    assert set(_numeros(calculer_schema(session, projet))) >= {(G1P, X1), (X1, A1)}
    for mauvais in ("droite,droite", "gauche,bas", "droite"):
        with pytest.raises(ErreurDepot, match="cibles"):
            regler_cibles(session, t, mauvais)
    # Le nœud tourne avec ses cibles ; vide : retour à l'ordre de lecture.
    tourner(session, t, rotation=90)
    assert cibles_liaison(t) == ["gauche", "haut"]
    regler_cibles(session, t, None)
    assert t.cibles is None and cibles_liaison(t) == []


def test_ordre_choisi_a_l_angle(session, projet):
    s = _schema(session, projet)
    sc = calculer_schema(session, projet)
    assert (G1M, A2) in _cles(sc)
    angle = next(x for x in s["p21"].liaisons if (x.x, x.y) == (45, 105))  # bras gauche et haut
    regler_cibles(session, angle, "haut")  # de la gauche (-K1:A2) vers le haut (-G1:-)
    assert origine_liaison(angle) == "gauche"
    sc = calculer_schema(session, projet)
    assert (A2, G1M) in _cles(sc) and (G1M, A2) not in _cles(sc)
    with pytest.raises(ErreurDepot, match="cibles"):
        regler_cibles(session, angle, "haut,gauche")
    noeud = ajouter_liaison(session, s["p21"], "t", 200, 150, cibles="droite,bas")
    assert cibles_liaison(noeud) == ["droite", "bas"]
    svg = rendre_page(s["p21"], calculer_schema(session, projet), editeur=True)
    assert f'data-id="{noeud.id}"' in svg and 'data-cibles="droite,bas"' in svg and "cible-noeud" in svg


# --- potentiel modifié depuis le navigateur ------------------------------------------------------------


def test_modifier_un_potentiel_sans_point_de_definition(session, projet):
    s = _schema(session, projet)
    ecrits = modifier_potentiel(session, projet, "-K1:A2", nom="0V", nature="DC", type="moins", section="0,75")
    assert len(ecrits) == 1 and ecrits[0].page is s["p21"] and (ecrits[0].x, ecrits[0].y) == (40, 105)  # milieu de la 1re liaison
    p = calculer_schema(session, projet).potentiel_point(next(pt.id for pt in _fonction(projet, "-K1", "bobine").points
                                                              if pt.marquage == "A2"))
    assert (p.nom, p.nature, p.role, p.couleur, p.section) == ("0V", "DC", "moins", "BU", 0.75)  # couleur du rôle
    # Deuxième modification : le même point, pas un nouveau ; une valeur vide efface.
    assert modifier_potentiel(session, projet, "0V", couleur="WH", section="") == ecrits
    nav = next(x for x in potentiels_du_projet(session, projet) if x["nom"] == "0V")
    assert (nav["couleur"], nav["section"], len(nav["definitions"])) == ("WH", None, 1)
    with pytest.raises(ErreurDepot, match="couleur"):
        modifier_potentiel(session, projet, "0V", couleur="XX")
    with pytest.raises(ErreurDepot, match="rôle"):
        modifier_potentiel(session, projet, "0V", role="L1")
    with pytest.raises(ErreurDepot, match="inconnu"):
        modifier_potentiel(session, projet, "P99", nom="x")
    with pytest.raises(ErreurDepot, match="propriétés"):
        modifier_potentiel(session, projet, "0V", forme="x")
    # Tout effacé : le point est retiré.
    assert modifier_potentiel(session, projet, "0V", nom="", nature="", role="", couleur="") == []
    assert s["p21"].definitions == []


def test_modifier_un_potentiel_ecrit_sur_ses_points(session, projet):
    s = _schema(session, projet)
    d1 = definir_potentiel(session, s["p21"], 35, 60, tension="+24VDC")
    d2 = definir_potentiel(session, s["p22"], 100, 65, nom="+24VDC")
    numero = next(x["numero"] for x in potentiels_du_projet(session, projet) if G1P in [b["designation"] for b in x["bornes"]])
    ecrits = modifier_potentiel(session, projet, f"P{numero}", nature="DC", role="plus", section=1.5)
    assert set(ecrits) == {d1, d2} and all((d.nature, d.role, d.section) == ("DC", "plus", 1.5) for d in ecrits)
    assert (d1.tension, d2.nom) == ("+24VDC", "+24VDC")  # ce qui n'est pas donné reste
    c = _connexion(calculer_schema(session, projet), X1, K11)
    assert (c.couleur, c.section) == ("RD", 1.5)
    assert not [x for x in calculer_schema(session, projet).constats if x.regle == "potentiel.contradiction"]


# --- numérotation par point de départ et d'arrivée ------------------------------------------------------


def test_numerotation_depart_arrivee(session, projet):
    _schema(session, projet)
    _regle(projet, type="depart_arrivee", gabarit=None)
    numeroter_liaisons(session, projet)
    assert _numeros(calculer_schema(session, projet)) == {
        (G1P, A1): "-G1:+/-K1:A1", (G1M, A2): "-G1:-/-K1:A2", (A1, X1): "-K1:A1/-X1:1", (X1, K11): "-X1:1/-K1:11"}
    _regle(projet, type="depart_arrivee", gabarit="{depart_appareil}{depart_point}-{arrivee_appareil}{arrivee_point}"
                                                  "[.{arrivee_page}{arrivee_colonne}]")
    numeroter_liaisons(session, projet, "tout")
    assert _numeros(calculer_schema(session, projet))[(X1, K11)] == "-X11--K111.222"


def test_numerotation_depart_arrivee_suit_l_ordre_au_noeud(session, projet):
    s = _schema(session, projet)
    regler_cibles(session, s["t"], "droite,bas")
    _regle(projet, type="depart_arrivee", gabarit=None)
    numeroter_liaisons(session, projet)
    numeros = _numeros(calculer_schema(session, projet))
    assert numeros[(G1P, X1)] == "-G1:+/-X1:1" and numeros[(X1, A1)] == "-X1:1/-K1:A1"


def test_regle_depart_arrivee_du_standard(profil_demo):
    from tableau.standard.moteur import verifier_profil
    from tableau.standard.schema import RegleNumerotationLiaisons

    assert RegleNumerotationLiaisons(type="depart_arrivee").gabarit_effectif == "{depart}/{arrivee}"
    p = profil_demo.profil

    def avec(**regle):
        standard = p.standard.model_copy(update={"liaisons": p.standard.liaisons.model_copy(
            update={"numerotation": RegleNumerotationLiaisons(**regle)})})
        return [c.regle for c in verifier_profil(p.model_copy(update={"standard": standard}))]

    assert "liaisons.gabarit" not in avec(type="depart_arrivee")
    assert "liaisons.gabarit" not in avec(type="depart_arrivee", gabarit="{depart_point}-{arrivee_point}")
    assert "liaisons.gabarit" in avec(type="depart_arrivee", gabarit="{depart}")  # sans arrivée : doublons
    assert "liaisons.gabarit" in avec(type="depart_arrivee", gabarit="{depart}/{cible}")  # jeton inconnu


# --- renvoi d'un pont entre bornes de pages différentes -------------------------------------------------


def test_renvoi_d_un_pont_entre_pages(session, projet):
    s = _schema(session, projet)
    b1, b2 = _fonction(projet, "-X1", designation="1"), _fonction(projet, "-X1", designation="2")
    placer(session, s["p22"], b2, 147.5, 80)
    ajouter_pont(session, b1, b2, "enfichable")
    sc = calculer_schema(session, projet)
    assert sc.ponts == {}
    (r21,), (r22,) = sc.renvois_pont[s["p21"].id], sc.renvois_pont[s["p22"].id]
    assert (r21.vers, r21.renvoi.texte, r21.point, r21.direction) == ("-X1:2", "/22.3", (100, 80), "gauche")
    assert (r22.vers, r22.renvoi.texte, r22.point) == ("-X1:1", "/21.2", (150, 80))
    svg = rendre_page(s["p21"], sc)
    assert 'data-renvoi="true"' in svg and 'data-lien-page="=A1+S01&amp;EFS/22"' in svg and "-X1:2 /22.3" in svg
    # Les deux bornes sur la même page : le pont est dessiné, sans renvoi.
    placer(session, s["p21"], b2, 117.5, 80)
    sc = calculer_schema(session, projet)
    assert len(sc.ponts[s["p21"].id]) == 1 and sc.renvois_pont == {}


# --- échange XML, instantané de révision, macros -----------------------------------------------------------


def test_xml_et_instantane(session, projet):
    from tableau.db.depot_projets import projet_par_code
    from tableau.db.depot_xml import importer_xml
    from tableau.db.instantane import _zones, instantane
    from tableau.exports.xml_projet import exporter_xml

    s = _schema(session, projet)
    _bornes_3_4(session, projet, s["p21"])
    dessiner_liaison(session, s["p21"], 150, 90, 180, 120)
    regler_cibles(session, s["t"], "droite,bas")
    i = instantane(session, projet)
    page = i["pages"]["=A1+S01&EFS/21"]
    assert page["lignes_liaison"] == ["150,90/180,120"] and "t@35,65/270>bas,gauche" in page["liaisons"]
    assert any(k.startswith("ligne_liaison|") for k in _zones(s["p21"]))
    xml = exporter_xml(session, projet)
    assert b"<ligne-liaison" in xml and b'cibles="bas,gauche"' in xml
    importer_xml(session, xml, code="P2")
    copie = projet_par_code(session, projet.profil, "P2")
    j = instantane(session, copie)
    assert j["pages"]["=A1+S01&EFS/21"]["lignes_liaison"] == page["lignes_liaison"]
    assert j["pages"]["=A1+S01&EFS/21"]["liaisons"] == page["liaisons"]
    sc = calculer_schema(session, copie)
    assert {(X3, X4), (G1P, X1), (X1, A1)} <= _cles(sc)


def test_macro(session, copie_demo):
    from tableau.bibliotheque.lecture import lire_bibliotheque
    from tableau.bibliotheque.schema import LiaisonMacro
    from tableau.db.depot_bibliotheque import charger_bibliotheque
    from tableau.db.depot_macros import creer_macro, ecrire_macro, inserer_macro
    from tableau.db.depot_projets import ajouter_appareil, ajouter_bornes, creer_projet
    from tableau.db.depot_schemas import creer_page
    from tableau.profil import lire_profil
    from tableau.standard.moteur import MoteurStandard

    from .test_projets import charger_demo

    profil = charger_demo(session, copie_demo)
    p = creer_projet(session, "demo", "P1", "Projet un")
    x1 = ajouter_appareil(session, p, identifiant="-X1", structure="=A1+S01")
    ajouter_bornes(session, x1, "acme:TB-2.5-GR", 4)
    page = creer_page(session, p, "1", "Bornes", "=A1+S01")
    _bornes_3_4(session, p, page)
    dessiner_liaison(session, page, 150, 90, 180, 120)
    ajouter_liaison(session, page, "t", 150, 60, cibles="droite,bas")
    m = creer_macro(session, page, "lignes", (140, 50, 200, 140))
    v = m["variantes"][0]
    assert v["lignes_liaison"] == [{"x1": 10, "y1": 40, "x2": 40, "y2": 70}]
    assert v["liaisons"] == [{"type": "t", "x": 10, "y": 10, "cibles": "droite,bas"}]
    ecrire_macro(copie_demo / "bibliotheque" / "macros" / "lignes.yaml", m)
    charger_bibliotheque(session, profil, lire_bibliotheque(copie_demo), MoteurStandard.depuis_profil(lire_profil(copie_demo).profil))
    p2 = creer_page(session, p, "2", "Copie", "=A1+S01")
    inserer_macro(session, p2, "lignes", 140, 50)
    assert [(li.x1, li.y1, li.x2, li.y2) for li in p2.lignes_liaison] == [(150, 90, 180, 120)]
    assert [s.cibles for s in p2.liaisons] == ["droite,bas"]
    assert ("=A1+S01-X2:3", "=A1+S01-X2:4") in _cles(calculer_schema(session, p))
    with pytest.raises(ValueError, match="cibles"):
        LiaisonMacro(type="angle", x=0, y=0, cibles="droite,bas")


# --- API et ligne de commande ---------------------------------------------------------------------------


def test_api(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session
    
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        projet = projet_demo(s)
        sc = _schema(s, projet)
        _bornes_3_4(s, projet, sc["p21"])
        s.commit()
        ids = {"projet": str(projet.id), "p21": str(sc["p21"].id), "t": str(sc["t"].id)}
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    r = c.post(f"/pages/{ids['p21']}/lignes_liaison", json={"x1": 150, "y1": 90, "x2": 180, "y2": 120})
    assert r.status_code == 200
    ligne = r.json()["id"]
    assert r.headers["X-Tableau-Constats"] == "[]"
    connexions = c.get(f"/projets/{ids['projet']}/connexions").json()
    assert any((x["de"], x["vers"]) == (X3, X4) for x in connexions)
    assert c.patch(f"/lignes_liaison/{ligne}", json={"x2": 160, "y2": 70}).status_code == 200
    assert not any((x["de"], x["vers"]) == (X3, X4) for x in c.get(f"/projets/{ids['projet']}/connexions").json())
    assert c.post(f"/pages/{ids['p21']}/lignes_liaison", json={"x1": 150, "y1": 90, "x2": 150, "y2": 90}).status_code == 422
    assert 'data-type="ligne_liaison"' in c.get(f"/pages/{ids['p21']}.svg", params={"editeur": True}).text
    assert c.delete(f"/pages/{ids['p21']}").status_code == 422
    assert c.delete(f"/lignes_liaison/{ligne}").json() == {"id": ligne}
    # Ordre au nœud.
    assert c.patch(f"/liaisons/{ids['t']}", json={"cibles": "droite,bas"}).status_code == 200
    connexions = {(x["de"], x["vers"]) for x in c.get(f"/projets/{ids['projet']}/connexions").json()}
    assert {(G1P, X1), (X1, A1)} <= connexions
    assert c.patch(f"/liaisons/{ids['t']}", json={"cibles": "gauche,bas"}).status_code == 422
    r = c.post(f"/pages/{ids['p21']}/liaisons", json={"type": "angle", "x": 200, "y": 150, "cibles": "bas"})
    assert r.status_code == 200
    # Potentiel modifié depuis le navigateur.
    r = c.patch(f"/projets/{ids['projet']}/potentiels/-K1:A2", json={"nom": "0V", "type": "moins", "nature": "DC"})
    assert r.status_code == 200 and len(r.json()["definitions"]) == 1
    nav = next(x for x in c.get(f"/projets/{ids['projet']}/potentiels").json() if x["nom"] == "0V")
    assert (nav["role"], nav["couleur"]) == ("moins", "BU")
    assert c.patch(f"/projets/{ids['projet']}/potentiels/0V", json={"couleur": "XX"}).status_code == 422
    assert c.patch(f"/projets/{ids['projet']}/potentiels/P99", json={"nom": "x"}).status_code == 422


def test_cli(tmp_path, capsys):
    from tableau.cli import main
    from tableau.db.base import creer_moteur, fabrique_sessions, ouvrir_session

    url = f"sqlite:///{tmp_path / 'cli.db'}"
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    with ouvrir_session(fabrique_sessions(creer_moteur(url)), "test") as s:
        projet = projet_demo(s)
        sc = _schema(s, projet)
        _bornes_3_4(s, projet, sc["p21"])
        s.commit()
    capsys.readouterr()
    assert main([*db, "liaisons", "dessiner", "demo", "P1", "21", "150", "90", "180", "120"]) == 0
    assert "ligne de liaison sur =A1+S01&EFS/21 (150, 90) → (180, 120)" in capsys.readouterr().out
    assert main([*db, "liaisons", "dessiner", "demo", "P1", "21", "150", "80", "160", "70"]) == 0
    sortie = capsys.readouterr().out
    assert "ne relie rien" in sortie
    assert main([*db, "liaisons", "noeud", "demo", "P1", "21", "35", "65", "--cibles", "droite,bas"]) == 0
    assert "de haut vers droite, puis bas" in capsys.readouterr().out
    assert main([*db, "liaisons", "noeud", "demo", "P1", "21", "35", "65", "--cibles", "gauche,bas"]) == 1
    assert main([*db, "liaisons", "noeud", "demo", "P1", "21", "200", "150", "--type", "angle", "--cibles", "bas"]) == 0
    assert "symbole de liaison angle" in capsys.readouterr().out
    assert main([*db, "liaisons", "lister", "demo", "P1"]) == 0
    sortie = capsys.readouterr().out
    assert f"{G1P:<20} {X1:<20}" in sortie and f"{X3:<20} {X4:<20}" in sortie
    assert main([*db, "liaisons", "noeud", "demo", "P1", "21", "35", "65", "--lecture"]) == 0
    assert "ordre de lecture" in capsys.readouterr().out
    assert main([*db, "potentiel", "modifier", "demo", "P1", "--nom", "0V", "--type", "moins", "--nature", "DC", "--", "-K1:A2"]) == 0
    assert "1 point(s) de définition écrit(s)" in capsys.readouterr().out
    assert main([*db, "potentiel", "lister", "demo", "P1"]) == 0
    assert any(l.split()[1:5] == ["0V", "DC", "moins", "BU"] for l in capsys.readouterr().out.splitlines())
    assert main([*db, "potentiel", "modifier", "demo", "P1", "0V"]) == 1
    assert main([*db, "potentiel", "modifier", "demo", "P1", "0V", "--couleur", "XX"]) == 1
