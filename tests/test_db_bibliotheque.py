"""Bibliothèque en base : chargement idempotent, versions, offres, retraits, recherche (SQLite et PostgreSQL)."""

from datetime import date

import pytest
import yaml
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from tableau.bibliotheque.lecture import lire_bibliotheque
from tableau.cli import main
from tableau.db.bibliotheque import (
    Article,
    GabaritFonction,
    IdentifiantArticle,
    OffreFournisseur,
    PortSymbole,
    StatutOffre,
    Symbole,
)
from tableau.db.depot import ErreurDepot, charger_profil
from tableau.db.depot_bibliotheque import (
    article_par_cle,
    charger_bibliotheque,
    chercher_articles,
    nouvelle_offre,
)
from tableau.db.modeles import Journal

from .conftest import PROFIL_DEMO


def _charger(session, dossier, profil_demo, moteur):
    profil = charger_profil(session, profil_demo, publier=True).version.profil
    return profil, charger_bibliotheque(session, profil, lire_bibliotheque(dossier), moteur, ["fr", "de", "en"])


def _modifier(dossier, fichier, fn):
    chemin = dossier / "bibliotheque" / fichier
    donnees = yaml.safe_load(chemin.read_text())
    fn(donnees)
    chemin.write_text(yaml.safe_dump(donnees, allow_unicode=True, sort_keys=False))


def _nb(session, modele):
    return session.scalar(select(func.count()).select_from(modele))


def test_chargement_idempotent(session, profil_demo, moteur):
    profil, r = _charger(session, PROFIL_DEMO, profil_demo, moteur)
    assert r.action == "chargee" and r.compteurs[("article", "créé(s)")] == 49
    session.commit()
    relais = article_par_cle(session, profil, "volta:RL-24-1W")
    assert relais.version == 1
    assert relais.attributs["U_bobine"] == {"valeur": 24, "unite": "V", "nature": "DC"}
    assert [(g.nom, g.definition.code, g.est_principale) for g in relais.fonctions] == [("bobine", "bobine", True), ("contact", "contact_inverseur", False)]
    assert [p.marquage for p in relais.fonctions[1].points] == ["11", "12", "14"]
    assert {o.fournisseur.code for o in relais.offres} == {"direct", "grossiste"}
    prise = session.scalar(select(Symbole).where(Symbole.code == "prise"))
    assert [p.nom for p in prise.ports] == ["L", "N", "PE"]
    assert article_par_cle(session, profil, "acme:TB-2.5-GR").accessoires == [{"article": "acme:MK-5", "quantite": 1.0}]

    journal = _nb(session, Journal)
    r2 = charger_bibliotheque(session, profil, lire_bibliotheque(PROFIL_DEMO), moteur)
    session.commit()
    assert r2.action == "inchangee" and _nb(session, Journal) == journal


def test_modification_version_et_journal(session, profil_demo, moteur, copie_demo):
    profil, _ = _charger(session, PROFIL_DEMO, profil_demo, moteur)
    session.commit()

    def changer(d):
        a = d["articles"][0]
        a["attributs"]["In"] = "32 A"
        a["fonctions"][0]["points"].append({"marquage": "3", "point": "sortie"})
    _modifier(copie_demo, "articles/bornes.yaml", changer)
    r = charger_bibliotheque(session, profil, lire_bibliotheque(copie_demo), moteur)
    session.commit()
    assert r.compteurs[("article", "modifié(s)")] == 1
    borne = article_par_cle(session, profil, "acme:TB-2.5-GR")
    assert borne.version == 2 and borne.attributs["In"]["valeur"] == 32
    assert [p.marquage for p in borne.fonctions[0].points] == ["1", "2", "3"]
    modif = session.scalars(select(Journal).where(Journal.entite == "article", Journal.action == "modification")).all()
    assert any(j.avant.get("version") == 1 and j.apres.get("version") == 2 for j in modif)

    # notes : sans changer de version
    _modifier(copie_demo, "articles/bornes.yaml", lambda d: d["articles"][0].update(notes="à revoir"))
    charger_bibliotheque(session, profil, lire_bibliotheque(copie_demo), moteur)
    assert borne.notes == "à revoir" and borne.version == 2


def test_retrait_supprime_sauf_si_utilise(session, profil_demo, moteur, copie_demo):
    from tableau.db.depot_projets import ajouter_appareil, creer_projet

    profil, _ = _charger(session, PROFIL_DEMO, profil_demo, moteur)
    projet = creer_projet(session, "demo", "P1", "Projet")
    ajouter_appareil(session, projet, "-K1", article="volta:RL-24-1W")
    session.commit()

    def retirer(d):
        d["articles"] = [a for a in d["articles"] if a["reference"] not in ("RL-24-1W", "PS-24-5")]
    _modifier(copie_demo, "articles/appareils.yaml", retirer)
    import shutil

    shutil.rmtree(copie_demo / "bibliotheque" / "macros")  # elles utilisent ces articles
    r = charger_bibliotheque(session, profil, lire_bibliotheque(copie_demo), moteur)
    session.commit()
    assert r.compteurs[("article", "supprimé(s)")] == 1 and r.compteurs[("article", "gardé(s) car utilisé(s)")] == 1
    assert article_par_cle(session, profil, "volta:PS-24-5") is None
    relais = article_par_cle(session, profil, "volta:RL-24-1W")
    assert all(o.statut == StatutOffre.CLOSE for o in relais.offres)


def test_offres_historique(session, profil_demo, moteur, copie_demo):
    profil, _ = _charger(session, PROFIL_DEMO, profil_demo, moteur)
    session.commit()
    _modifier(copie_demo, "articles/bornes.yaml",
              lambda d: d["articles"][0]["offres"][0].update(prix=0.92, valide_du=date(2026, 7, 1)))
    r = charger_bibliotheque(session, profil, lire_bibliotheque(copie_demo), moteur)
    session.commit()
    assert r.compteurs[("offre", "close(s)")] == 1
    borne = article_par_cle(session, profil, "acme:TB-2.5-GR")
    assert borne.version == 1  # un prix ne change pas la version de l'article
    offres = sorted(borne.offres, key=lambda o: o.valide_du)
    assert [(o.prix, o.statut, o.valide_au) for o in offres] == [
        (0.85, StatutOffre.CLOSE, date(2026, 7, 1)),
        (0.92, StatutOffre.ACTIVE, None),
    ]
    # API : une offre identique n'écrit rien, une offre différente clôt l'active
    active = offres[1]
    assert nouvelle_offre(session, borne, active.fournisseur, "100 200 301", 0.92, "CHF", 50, date(2026, 7, 1)) is active
    nouvelle = nouvelle_offre(session, borne, active.fournisseur, "100 200 301", 0.99, "CHF", 50, date(2026, 9, 1))
    assert active.statut == StatutOffre.CLOSE and nouvelle.statut == StatutOffre.ACTIVE
    with pytest.raises(ErreurDepot, match="devise"):
        nouvelle_offre(session, borne, active.fournisseur, "x", 1.0)


def test_unicite_offre_active(session, profil_demo, moteur):
    profil, _ = _charger(session, PROFIL_DEMO, profil_demo, moteur)
    session.commit()
    o = session.scalars(select(OffreFournisseur)).first()
    session.add(OffreFournisseur(article_id=o.article_id, fournisseur_id=o.fournisseur_id, reference_fournisseur="dup",
                                 valide_du=date(2026, 1, 1), statut=StatutOffre.ACTIVE))
    with pytest.raises(IntegrityError):
        session.flush()
    session.rollback()


def test_identifiant_change_d_article(session, profil_demo, moteur, copie_demo):
    profil, _ = _charger(session, PROFIL_DEMO, profil_demo, moteur)
    session.commit()

    def deplacer(d):
        d["articles"][0]["identifiants"].pop("interne")
        d["articles"][1]["identifiants"] = {"interne": "D-0001"}
    _modifier(copie_demo, "articles/bornes.yaml", deplacer)
    charger_bibliotheque(session, profil, lire_bibliotheque(copie_demo), moteur)
    session.commit()
    ident = session.scalar(select(IdentifiantArticle).where(IdentifiantArticle.valeur == "D-0001"))
    assert ident.article.cle == "acme:TB-2.5-PE"


def test_unicite_identifiant(session, profil_demo, moteur):
    profil, _ = _charger(session, PROFIL_DEMO, profil_demo, moteur)
    session.commit()
    ident = session.scalars(select(IdentifiantArticle)).first()
    autre = article_par_cle(session, profil, "acme:MK-5")
    autre.identifiants.append(IdentifiantArticle(profil_id=profil.id, schema=ident.schema, valeur=ident.valeur,
                                                 valeur_normalisee=ident.valeur_normalisee))
    with pytest.raises(IntegrityError):
        session.flush()
    session.rollback()


def test_bibliotheque_refusee(session, profil_demo, moteur, copie_demo):
    profil = charger_profil(session, profil_demo, publier=True).version.profil
    _modifier(copie_demo, "articles/bornes.yaml", lambda d: d["articles"][0].update(accessoires=[{"article": "acme:ABSENT"}]))
    with pytest.raises(ErreurDepot, match="refusée") as exc:
        charger_bibliotheque(session, profil, lire_bibliotheque(copie_demo), moteur)
    assert exc.value.constats[0].regle == "bibliotheque.reference"
    assert _nb(session, Article) == 0


def test_recherche(session, profil_demo, moteur):
    profil, _ = _charger(session, PROFIL_DEMO, profil_demo, moteur)
    assert [a.cle for a in chercher_articles(session, profil, "100200301")] == ["acme:TB-2.5-GR"]
    assert [a.cle for a in chercher_articles(session, profil, "D-0101")] == ["volta:RL-24-1W"]
    assert {a.cle for a in chercher_articles(session, profil, "tb-2.5")} == {
        "acme:TB-2.5-GR", "acme:TB-2.5-PE", "acme:DTB-2.5", "acme:TB-2.5-4P"}
    assert chercher_articles(session, profil, "rien de tel") == []
    # Désignation (toutes langues, accents compris), catégorie, code du fabricant, clé.
    assert [a.cle for a in chercher_articles(session, profil, "extrémité")] == ["acme:EP-2.5"]
    assert [a.cle for a in chercher_articles(session, profil, "ENDKLAMMER")] == ["acme:STOP-35"]
    assert {a.cle for a in chercher_articles(session, profil, "borne/")} == {
        "acme:TB-2.5-GR", "acme:TB-2.5-PE", "acme:DTB-2.5", "acme:TB-2.5-4P"}
    volta = chercher_articles(session, profil, "volta")
    assert volta and all(a.fabricant.code == "volta" for a in volta)
    assert [a.cle for a in chercher_articles(session, profil, "acme:TB-2.5-G")] == ["acme:TB-2.5-GR"]
    assert chercher_articles(session, profil, "50%") == []


def test_suppressions_en_cascade(session, profil_demo, moteur, copie_demo):
    profil, _ = _charger(session, PROFIL_DEMO, profil_demo, moteur)
    session.commit()

    def simplifier(d):
        d["articles"][0]["fonctions"].pop(1)
    _modifier(copie_demo, "articles/appareils.yaml", simplifier)
    _modifier(copie_demo, "symboles.yaml", lambda d: d["symboles"][0]["ports"].pop(1))
    charger_bibliotheque(session, profil, lire_bibliotheque(copie_demo), moteur)
    session.commit()
    assert [g.nom for g in session.scalars(select(GabaritFonction).join(Article).where(Article.reference == "RL-24-1W"))] == ["bobine"]
    assert [p.nom for p in session.scalars(select(PortSymbole).join(Symbole).where(Symbole.code == "bobine"))] == ["A1"]


def test_cli_biblio(tmp_path, capsys):
    db = f"sqlite:///{tmp_path / 'cli.db'}"
    assert main(["--db", db, "db", "migrer"]) == 0
    assert main(["--db", db, "--acteur", "cli", "biblio", "charger", str(PROFIL_DEMO)]) == 1  # profil absent
    assert main(["--db", db, "--acteur", "cli", "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert "article : 49 créé(s)" in capsys.readouterr().out
    assert main(["--db", db, "--acteur", "cli", "biblio", "charger", str(PROFIL_DEMO)]) == 0
    assert "inchangée" in capsys.readouterr().out
    assert main(["--db", db, "biblio", "chercher", "demo", "D-0001"]) == 0
    assert "acme:TB-2.5-GR" in capsys.readouterr().out
    assert main(["biblio", "verifier", str(PROFIL_DEMO)]) == 0


from .test_profil import PROFILS_EXTERNES


@pytest.mark.parametrize("dossier", PROFILS_EXTERNES or [pytest.param(None, marks=pytest.mark.skip("TABLEAU_PROFILS vide"))])
def test_profils_externes_en_base(session, dossier):
    """Charge standard et bibliothèque des profils hors dépôt, deux fois (idempotence)."""
    from tableau.profil import lire_profil
    from tableau.standard.moteur import MoteurStandard

    lu = lire_profil(dossier)
    biblio = lire_bibliotheque(dossier)
    if biblio is None:
        pytest.skip("profil sans bibliothèque")
    moteur = MoteurStandard.depuis_profil(lu.profil)
    profil = charger_profil(session, lu, publier=True).version.profil
    r = charger_bibliotheque(session, profil, biblio, moteur, lu.profil.organisation.langues)
    session.commit()
    assert r.action == "chargee" and _nb(session, Article) == len(biblio.bibliotheque.articles)
    assert charger_bibliotheque(session, profil, biblio, moteur).action == "inchangee"
