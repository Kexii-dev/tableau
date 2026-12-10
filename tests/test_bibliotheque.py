"""Bibliothèque sur disque : schéma, contrôles."""


import pytest
import yaml
from pydantic import ValidationError

from tableau.bibliotheque.controle import (
    gtin_valide,
    verifier_bibliotheque,
    verifier_svg,
)
from tableau.bibliotheque.lecture import lire_bibliotheque
from tableau.bibliotheque.schema import Article, Composant, Grandeur
from tableau.constats import Gravite
from tableau.profil import ErreurProfil

from .conftest import PROFIL_DEMO


@pytest.fixture
def biblio():
    return lire_bibliotheque(PROFIL_DEMO).bibliotheque


def _regles(constats, gravite=Gravite.ERREUR):
    return [c.regle for c in constats if c.gravite is gravite]


def _modifier(dossier, fichier, fn):
    chemin = dossier / "bibliotheque" / fichier
    donnees = yaml.safe_load(chemin.read_text())
    fn(donnees)
    chemin.write_text(yaml.safe_dump(donnees, allow_unicode=True, sort_keys=False))


# --- schéma --------------------------------------------------------------------


@pytest.mark.parametrize(
    "brut, attendu",
    [
        ("24 V DC", {"valeur": 24, "unite": "V", "nature": "DC"}),
        ("24 VDC", {"valeur": 24, "unite": "V", "nature": "DC"}),
        ("0,75 mm²", {"valeur": 0.75, "unite": "mm²"}),
        ("1.5 mm2", {"valeur": 1.5, "unite": "mm²"}),
        ("24..60 VDC", {"min": 24, "max": 60, "unite": "V", "nature": "DC"}),
        ("C", {"valeur": "C"}),
        (2, {"valeur": 2}),
        ("5678-1234", {"valeur": "5678-1234"}),
        ("10 parsecs", {"valeur": "10 parsecs"}),
    ],
)
def test_grandeur(brut, attendu):
    assert Grandeur.model_validate(brut).model_dump(exclude_none=True) == attendu


def test_grandeur_unite_inconnue():
    with pytest.raises(ValidationError):
        Grandeur(valeur=1, unite="furlong")


def test_article_forme():
    base = {"fabricant": "f", "reference": "r", "designation": {"fr": "x"}, "categorie": "c"}
    with pytest.raises(ValidationError, match="statut"):
        Article.model_validate({**base, "statut": "valide"})
    with pytest.raises(ValidationError, match="est_ensemble"):
        Article.model_validate({**base, "composition": [{"article": "f:s"}]})


def test_lecture_demo(biblio):
    assert len(biblio.articles) == 49
    relais = biblio.article("volta:RL-24-1W")
    assert relais.attributs["U_bobine"].nature == "DC"
    assert [f.nom for f in relais.fonctions] == ["bobine", "contact"]
    assert [x.article for x in biblio.article("acme:TB-2.5-GR").accessoires] == ["acme:MK-5"]


def test_lecture_erreur_situee(copie_demo):
    _modifier(copie_demo, "articles/bornes.yaml", lambda d: d["articles"][0].update(categorie="Pas Bon"))
    with pytest.raises(ErreurProfil, match=r"articles/bornes.yaml : articles.0.categorie"):
        lire_bibliotheque(copie_demo)


def test_sans_bibliotheque(tmp_path):
    assert lire_bibliotheque(tmp_path) is None


# --- contrôles --------------------------------------------------------------------


def test_demo_sans_erreur(biblio, moteur, profil_demo):
    constats = verifier_bibliotheque(biblio, moteur, profil_demo.profil.organisation.langues)
    assert [c for c in constats if c.gravite is not Gravite.INFO] == []


def test_gtin():
    assert gtin_valide("4006381333931")
    assert not gtin_valide("4006381333932")
    assert not gtin_valide("12345")


def test_svg():
    assert verifier_svg('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"><line/></svg>') == []
    assert verifier_svg("<svg>") != []
    assert any("viewBox" in p for p in verifier_svg("<svg/>"))
    assert any("script" in p for p in verifier_svg('<svg viewBox="0 0 1 1"><script>x</script></svg>'))
    assert any("onclick" in p for p in verifier_svg('<svg viewBox="0 0 1 1"><rect onclick="x"/></svg>'))
    assert any("externe" in p for p in verifier_svg('<svg viewBox="0 0 1 1"><use href="http://x/y#z"/></svg>'))


_SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10">{}</svg>'


@pytest.mark.parametrize("corps, motif", [
    ("<?x ><img src=x onerror=alert(1)>?>", "instruction"),       # analysée en HTML par innerHTML : <img> actif
    ("<!-- --><line/>", "commentaire"),
    ("<text><![CDATA[<img src=x onerror=alert(1)>]]></text>", "CDATA"),
    ('<rect fill="URL(http://x/y)"/>', "externe"),
    ('<rect style="fill: Url ( //x/y )"/>', "externe"),
    ('<rect style="fill:u\\72l(//x)"/>', "externe"),                # échappement CSS
    ('<use href=" JavaScript:alert(1)"/>', "externe"),
    ('<use xmlns:xl="http://www.w3.org/1999/xlink" xl:href="data:image/svg+xml,x"/>', "externe"),
    ('<rect ONLOAD="alert(1)"/>', "ONLOAD"),
])
def test_svg_charges_refusees(corps, motif):
    problemes = verifier_svg(_SVG.format(corps))
    assert any(motif in str(p) for p in problemes), problemes


def test_svg_doctype_refuse():
    source = '<!DOCTYPE svg [<!ENTITY a "aaaa">]><svg viewBox="0 0 1 1"><text>&a;</text></svg>'
    assert any("DTD" in str(p) for p in verifier_svg(source))
    hors_racine = '<?xml version="1.0"?><?x ><img src=x onerror=alert(1)>?><svg viewBox="0 0 1 1"/><!-- -->'
    assert {str(p).split()[0] for p in verifier_svg(hors_racine)} == {"instruction", "commentaire"}
    assert verifier_svg('<?xml version="1.0"?><svg viewBox="0 0 1 1"/>') == []


def test_svg_reecrit_par_liste_blanche():
    from tableau.bibliotheque.svg import contenu_sur

    assert verifier_svg(_SVG.format('<rect fill="url(#motif)" width="1"/><use href="#a"/>')) == []
    assert contenu_sur(_SVG.format("<?x ><img src=x onerror=alert(1)>?><line x1=\"0\" />")) == '<line x1="0"/>'
    assert contenu_sur(_SVG.format('<rect fill="URL(http://x)" width="1" onclick="x" data-x="1"/>')) == '<rect width="1"/>'
    assert contenu_sur(_SVG.format("<text>a<![CDATA[<b>]]> &amp; c</text>")) == "<text>a&lt;b&gt; &amp; c</text>"
    assert contenu_sur(_SVG.format('<script>alert(1)</script><g><foreignObject><img/></foreignObject></g>')) == "<g></g>"
    assert contenu_sur(_SVG.format('<use href="javascript:x"/><use href="#a"/>')) == '<use/><use href="#a"/>'
    assert contenu_sur("<svg><line/>") == "" and contenu_sur('<!DOCTYPE svg><svg viewBox="0 0 1 1"/>') == ""
    assert contenu_sur('<html xmlns="http://www.w3.org/1999/xhtml"><img/></html>') == ""


def test_controles_references(biblio, moteur):
    articles = list(biblio.articles)
    a0 = articles[0]
    articles[0] = a0.model_copy(update={"fabricant": "inconnu", "identifiants": {"gtin": "4006381333932", "zzz": "1"}})
    articles += [a0.model_copy(update={"reference": r}) for r in ("COPIE", "COPIE2")]  # mêmes identifiants
    articles[1] = articles[1].model_copy(update={"accessoires": [Composant(article="acme:NEXISTE-PAS")]})
    b = biblio.model_copy(update={"articles": articles})
    messages = [c.message for c in verifier_bibliotheque(b, moteur) if c.gravite is Gravite.ERREUR]
    assert any("fabricant 'inconnu'" in m for m in messages)
    assert any("clé de contrôle" in m for m in messages)
    assert any("schéma d'identifiant 'zzz'" in m for m in messages)
    assert any("déjà porté par" in m for m in messages)
    assert any("accessoire 'acme:NEXISTE-PAS'" in m for m in messages)


def test_motif_identifiant(copie_demo, moteur):
    _modifier(copie_demo, "articles/bornes.yaml", lambda d: d["articles"][0]["identifiants"].update(interne="X-1"))
    constats = verifier_bibliotheque(lire_bibliotheque(copie_demo).bibliotheque, moteur)
    assert any("motif" in c.message for c in constats if c.gravite is Gravite.ERREUR)


def test_ordre_ports_symbole(copie_demo, moteur):
    """Contrôle « ordre des conducteurs du symbole ≠ standard » : N avant L est refusé."""

    def inverser(d):
        prise = next(s for s in d["symboles"] if s["code"] == "prise")
        prise["ports"][0]["x"], prise["ports"][1]["x"] = 10, 5
    _modifier(copie_demo, "symboles.yaml", inverser)
    constats = verifier_bibliotheque(lire_bibliotheque(copie_demo).bibliotheque, moteur)
    ordre = [c for c in constats if c.regle == "conducteurs.ordre"]
    assert len(ordre) == 1 and "N → L1" in ordre[0].message and ordre[0].objet == "prise (haut)"


def test_fonction_point_inconnu(copie_demo, moteur):
    _modifier(copie_demo, "articles/appareils.yaml", lambda d: d["articles"][0]["fonctions"][0]["points"][0].update(point="A9"))
    constats = verifier_bibliotheque(lire_bibliotheque(copie_demo).bibliotheque, moteur)
    assert any("point 'A9'" in c.message for c in constats)


def test_accessoire_de_lui_meme(copie_demo, moteur):
    _modifier(copie_demo, "articles/bornes.yaml", lambda d: d["articles"][0].update(accessoires=[{"article": "acme:TB-2.5-GR"}]))
    constats = verifier_bibliotheque(lire_bibliotheque(copie_demo).bibliotheque, moteur)
    assert "bibliotheque.accessoire" in _regles(constats)


def test_symbole_importe_exige_attribution():
    from tableau.bibliotheque.schema import Symbole

    with pytest.raises(ValidationError, match="attribution"):
        Symbole(code="s", definition="d", geometrie="<svg/>", origine="qelectrotech")
