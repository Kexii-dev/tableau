"""Numérotation des liaisons et points de définition de liaison (comme EPLAN : Verbindungen
nummerieren, Verbindungsdefinitionspunkt)."""

from __future__ import annotations

import copy

import pytest

from tableau.db.depot import ErreurDepot
from tableau.db.depot_liaisons import numeroter_liaisons
from tableau.db.depot_schemas import calculer_schema, definir_liaison, definir_potentiel
from tableau.standard.moteur import verifier_profil

from .test_schemas import _schema, projet_demo


@pytest.fixture
def projet(session):
    return projet_demo(session)


G1P, G1M, A1, A2, X1, K11 = (f"=A1+S01-{x}" for x in ("G1:+", "G1:-", "K1:A1", "K1:A2", "X1:1", "K1:11"))


def _connexion(sc, a, b):
    return next(c for c in sc.resultat.connexions if c.cle == (a, b))


def _numeros(sc) -> dict[tuple[str, str], str | None]:
    return {c.cle: c.numero for c in sc.resultat.connexions}


def _regle(projet, **numerotation):
    """Change en mémoire la règle de numérotation du standard (publié, donc figé en base) : le moteur
    est relu depuis le contenu."""
    from sqlalchemy.orm.attributes import set_committed_value

    vs = projet.version_standard
    contenu = copy.deepcopy(vs.contenu)
    contenu["standard"]["liaisons"]["numerotation"].update(numerotation)
    set_committed_value(vs, "contenu", contenu)


def _bouts(segments):
    return [(s.x1, s.y1, s.x2, s.y2) for s in segments]


def test_chemin_d_une_connexion(session, projet):
    s = _schema(session, projet)
    sc = calculer_schema(session, projet)
    p21, p22 = s["p21"].id, s["p22"].id
    # Direct à travers la branche verticale du T.
    assert {k: _bouts(v) for k, v in sc.segments_connexion(_connexion(sc, G1P, A1)).items()} == {
        p21: [(35, 55, 35, 65), (35, 65, 35, 80)]}
    # À travers le T puis l'angle.
    assert _bouts(sc.segments_connexion(_connexion(sc, A1, X1))[p21]) == [(35, 65, 35, 80), (35, 65, 100, 65), (100, 65, 100, 80)]
    # Deux angles.
    assert _bouts(sc.segments_connexion(_connexion(sc, G1M, A2))[p21]) == [(45, 55, 45, 105), (35, 105, 45, 105), (35, 100, 35, 105)]
    # À travers l'interruption : le chemin continue sur la page 22.
    chemin = sc.segments_connexion(_connexion(sc, X1, K11))
    assert {k: _bouts(v) for k, v in chemin.items()} == {p21: [(100, 90, 100, 100)], p22: [(100, 60, 100, 70)]}
    assert [pid for pid, _ in sc.chemins[_connexion(sc, X1, K11)]] == [p21, p22]
    assert len(sc.connexions_segment[sc.chemins[_connexion(sc, A1, X1)][0]]) == 2  # segment commun aux deux connexions du T


def test_definition_manuelle_appliquee(session, projet):
    s = _schema(session, projet)
    definir_potentiel(session, s["p21"], 35, 60, tension="+24VDC", nature="DC", role="plus", section=1)
    # Un point posé sur le segment commun du T vaut pour les deux connexions qui l'empruntent.
    definir_liaison(session, s["p21"], 35, 72.5, section=1.5)
    sc = calculer_schema(session, projet)
    assert _connexion(sc, G1P, A1).section == _connexion(sc, A1, X1).section == 1.5
    assert _connexion(sc, X1, K11).section == 1  # section du potentiel
    # Ses valeurs priment sur celles du potentiel ; la couleur du potentiel reste le défaut.
    definir_liaison(session, s["p21"], 67.5, 65, numero="W7", couleur="BU", type_conducteur="H07V-K")
    sc = calculer_schema(session, projet)
    c = _connexion(sc, A1, X1)
    assert (c.numero, c.couleur, c.section, c.type_conducteur) == ("W7", "BU", 1.5, "H07V-K")
    autre = _connexion(sc, G1P, A1)
    assert (autre.numero, autre.couleur, autre.section, autre.type_conducteur) == (None, "RD", 1.5, None)
    assert not [x for x in sc.constats if x.regle.startswith("liaison.")]


def test_contradiction_et_doublons(session, projet):
    s = _schema(session, projet)
    definir_liaison(session, s["p21"], 35, 60, numero="A")
    definir_liaison(session, s["p21"], 35, 72.5, numero="B")  # segment commun : G1:+ → A1 reçoit A et B
    sc = calculer_schema(session, projet)
    contradictions = [c for c in sc.constats if c.regle == "liaison.contradiction"]
    assert len(contradictions) == 1 and contradictions[0].gravite.value == "erreur" and "A, B" in contradictions[0].message
    assert contradictions[0].objet == f"{G1P} → {A1}" and _connexion(sc, G1P, A1).numero == "A"  # la première, dans l'ordre de lecture
    # B vaut aussi pour A1 → X1 ; posé ailleurs sur une autre connexion : doublon.
    definir_liaison(session, s["p21"], 45, 80, numero="B")
    doublons = [c for c in calculer_schema(session, projet).constats if c.regle == "liaison.doublon"]
    assert len(doublons) == 1 and "B" in doublons[0].message and "2 connexions" in doublons[0].message
    # Hors liaison (après déplacement de la liaison) : signalé.
    from tableau.db.depot_schemas import deplacer

    deplacer(session, s["g1"], 60, 40)
    assert any(c.regle == "schema.definition_liaison" for c in calculer_schema(session, projet).constats)


def test_numerotation_par_connexion(session, projet):
    s = _schema(session, projet)
    poses = numeroter_liaisons(session, projet)
    assert [(d.numero, d.x, d.y, d.automatique, d.page is s["p21"]) for d in poses] == [
        ("1", 35, 60, True, True),      # G1:+ → A1 : premier segment qui n'appartient qu'à elle
        ("2", 45, 80, True, True),      # G1:- → A2
        ("3", 67.5, 65, True, True),    # A1 → X1:1 : le segment commun du T est sauté
        ("4", 100, 95, True, True),     # X1:1 → K1:11 : sur la page de la source
    ]
    sc = calculer_schema(session, projet)
    assert _numeros(sc) == {(G1P, A1): "1", (G1M, A2): "2", (A1, X1): "3", (X1, K11): "4"}
    assert not [c for c in sc.constats if c.regle.startswith("liaison.")]
    # Idempotente : rien de plus.
    assert numeroter_liaisons(session, projet, "manquants") == []
    with pytest.raises(ErreurDepot, match="mode"):
        numeroter_liaisons(session, projet, "partiel")


def test_numerotation_manuelles_conservees_et_tout(session, projet):
    s = _schema(session, projet)
    manuelle = definir_liaison(session, s["p21"], 67.5, 65, numero="1", couleur="BU")
    # Le numéro manuel est réservé : le compteur le saute.
    assert [d.numero for d in numeroter_liaisons(session, projet)] == ["2", "3", "4"]
    assert _numeros(calculer_schema(session, projet))[(A1, X1)] == "1"
    _regle(projet, debut=10)
    assert numeroter_liaisons(session, projet) == []  # rien ne manque : les numéros posés ne bougent pas
    # « tout » retire les automatiques et renumérote depuis 10 ; la manuelle reste.
    poses = numeroter_liaisons(session, projet, "tout")
    assert [d.numero for d in poses] == ["10", "11", "12"]
    assert manuelle in s["p21"].definitions_liaison and manuelle.numero == "1" and not manuelle.automatique
    assert sum(d.automatique for p in (s["p21"], s["p22"]) for d in p.definitions_liaison) == 3
    assert _numeros(calculer_schema(session, projet)) == {(G1P, A1): "10", (G1M, A2): "11", (A1, X1): "1", (X1, K11): "12"}


def test_numerotation_par_potentiel(session, projet):
    s = _schema(session, projet)
    _regle(projet, type="potentiel", gabarit="W{n:02}")
    definir_potentiel(session, s["p21"], 45, 70, tension="0VDC", nature="DC", role="moins")
    numeroter_liaisons(session, projet)
    sc = calculer_schema(session, projet)
    assert _numeros(sc) == {(G1P, A1): "W01", (G1M, A2): "W02", (A1, X1): "W01", (X1, K11): "W01"}
    assert not [c for c in sc.constats if c.regle == "liaison.doublon"]  # voulu au sein d'un potentiel
    # Exclusion d'un rôle de potentiel.
    _regle(projet, exclure_roles=["moins"])
    numeroter_liaisons(session, projet, "tout")
    assert _numeros(calculer_schema(session, projet))[(G1M, A2)] is None


def test_numerotation_page_colonne(session, projet):
    _schema(session, projet)
    _regle(projet, type="page_colonne", gabarit=None)
    numeroter_liaisons(session, projet)
    # A3 paysage, colonnes de 50 mm : x = 35 et 45 en colonne 1, x = 100 en colonne 2 ; page 21.
    assert _numeros(calculer_schema(session, projet)) == {(G1P, A1): "211.1", (G1M, A2): "211.2", (A1, X1): "211.3",
                                                         (X1, K11): "212.1"}


def test_regle_du_standard(profil_demo):
    from tableau.standard.schema import RegleNumerotationLiaisons

    assert RegleNumerotationLiaisons().gabarit_effectif == "{n}"
    assert RegleNumerotationLiaisons(type="page_colonne").gabarit_effectif == "{page}{colonne}.{n}"
    p = profil_demo.profil

    def avec(**regle):
        standard = p.standard.model_copy(update={"liaisons": p.standard.liaisons.model_copy(
            update={"numerotation": RegleNumerotationLiaisons(**regle)})})
        return [c.regle for c in verifier_profil(p.model_copy(update={"standard": standard}))]

    assert "liaisons.gabarit" not in avec(type="potentiel", gabarit="{potentiel}")
    assert "liaisons.gabarit" in avec(gabarit="{n}-{inconnu}")
    assert "liaisons.gabarit" in avec(gabarit="W")  # sans {n} : doublons
    assert "liaisons.gabarit" in avec(type="page_colonne", gabarit="{n}")


def test_export_des_numeros(session, projet):
    from tableau.db.depot_projets import moteur_projet
    from tableau.exports.contexte import contexte_schema
    from tableau.exports.moteur import exporter

    s = _schema(session, projet)
    definir_potentiel(session, s["p21"], 35, 60, tension="+24VDC", nature="DC", role="plus", section=1)
    definir_liaison(session, s["p21"], 67.5, 65, numero="W7", couleur="BU", section=0.75, type_conducteur="H07V-K")
    numeroter_liaisons(session, projet)
    ctx = contexte_schema(session, projet)
    par_cle = {(c["de"], c["vers"]): c for c in ctx["connexions"]}
    w7 = par_cle[(A1, X1)]
    assert (w7["numero"], w7["couleur"], w7["couleur_libelle"], w7["section"], w7["type_conducteur"]) == ("W7", "BU", "bleu", 0.75, "H07V-K")
    assert (par_cle[(G1P, A1)]["numero"], par_cle[(G1P, A1)]["couleur"], par_cle[(G1P, A1)]["section"]) == ("1", "RD", 1)
    assert [c["rang"] for c in ctx["connexions"]] == list(range(1, len(ctx["connexions"]) + 1))
    assert {(e["ici"], e["numero"]) for e in ctx["extremites"] if e["numero"] == "W7"} == {(A1, "W7"), (X1, "W7")}
    gabarits = {g.code: g for g in moteur_projet(projet).standard.exports}
    _, contenu = exporter(gabarits["etiquettes-fils"], ctx, "csv")
    lignes = contenu.decode("utf-8-sig").splitlines()
    assert lignes[0] == "Liaison;Ici;Vers;Couleur;Section" and f"W7;{A1};{X1};BU;0,75" in lignes  # virgule décimale (projet en français)


def test_cli(fabrique, url_base, capsys):
    from tableau.cli import main
    from tableau.db.base import ouvrir_session
    
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        p = projet_demo(s)
        definir_liaison(s, _schema(s, p)["p21"], 67.5, 65, numero="W7")
        s.commit()
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "liaisons", "numeroter", "demo", "P1"]) == 0
    assert "3 liaison(s) numérotée(s) (schéma connexion, gabarit {n}) : 1, 2, 3" in capsys.readouterr().out
    assert main([*db, "liaisons", "numeroter", "demo", "P1"]) == 0
    assert capsys.readouterr().out.startswith("0 liaison(s)")
    assert main([*db, "liaisons", "numeroter", "demo", "P1", "--tout"]) == 0
    assert ": 1, 2, 3" in capsys.readouterr().out
    assert main([*db, "liaisons", "lister", "demo", "P1"]) == 0
    lignes = capsys.readouterr().out.splitlines()
    assert lignes[0].split()[:3] == ["1", G1P, A1] and any(x.split()[:3] == ["W7", A1, X1] for x in lignes)
    assert lignes[-1] == "0 erreur(s), 0 avertissement(s), 0 info(s)"
