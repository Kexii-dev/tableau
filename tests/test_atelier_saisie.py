"""Fiche de l'atelier d'articles (défauts trouvés par David le 11/12/2026) : `editeur/atelier_saisie.js` sous node.

1. Ce qui est saisi pendant un enregistrement (renommer une fonction, un marquage, entrée / sortie, principale) ne se
   perd pas quand la fiche se relit du serveur : avant, seul ce qui était saisi après la relecture partait au
   suivant « Enregistrer » (« pôle 1 » gardé, « pôle N » écrit).
2. La désignation proposée par un gabarit suit son type (interrupteur modulaire : plus « Miniature circuit breaker »),
   dans toutes les langues, sans écraser une désignation tapée par l'utilisateur."""

from __future__ import annotations

import json
import shutil
import subprocess

import pytest

from tableau.bibliotheque import atelier

from .test_atelier import EDITEUR

JS = EDITEUR / "atelier_saisie.js"
node = pytest.mark.skipif(shutil.which("node") is None, reason="node absent")


def _node(corps: str):
    script = f"import * as m from {json.dumps(JS.as_uri())};\n{corps}"
    return json.loads(subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True,
                                     check=True).stdout)


def _atelier_js() -> str:
    return (EDITEUR / "atelier.js").read_text(encoding="utf-8")


# --- 1. saisie pendant l'enregistrement -------------------------------------------------------------------------

FICHE = """
const fiche = () => ({
  article: { fabricant: "hag", reference: "MCS510", designation: { fr: "Disjoncteur modulaire" }, fonctions: [
    { definition: "pole", nom: "pôle 1", principale: true, points: [{ marquage: "1", point: "entree" }, { marquage: "2", point: "sortie" }] },
    { definition: "pole", nom: "pôle 2", points: [{ marquage: "3", point: "entree" }, { marquage: "4", point: "sortie" }] }] },
  rac: { 1: { x: 1, y: 2, z: 3 } }, dessin: { gabarit: "modulaire", parametres: { modules: 2, type: "disjoncteur" } },
  profil: null, manuel: new Set(["fonctions"]) });
"""


@node
def test_renommer_pendant_l_enregistrement_garde_les_deux_noms():
    """« pôle 1 » → « pôle Ph » saisi pendant l'aller-retour de l'enregistrement, « pôle 2 » → « pôle N » ensuite :
    la fiche gardée porte les deux noms (et les autres champs de la liste modifiés de même)."""
    sortie = _node(FICHE + """
const locale = fiche();
const envoyee = m.empreinteSaisie(locale);
// pendant l'enregistrement : nom, marquage, point logique, principale
locale.article.fonctions[0].nom = "pôle Ph";
locale.article.fonctions[0].points[1].marquage = "2a";
locale.article.fonctions[1].points[0].point = "sortie";
delete locale.article.fonctions[0].principale; locale.article.fonctions[1].principale = true;
const relue = fiche();  // ce que relit le serveur : la fiche telle qu'envoyée
relue.manuel = new Set(["raccordements"]);
const r = m.saisieApresEnregistrement(envoyee, locale, relue);
// après la relecture, l'utilisateur renomme la seconde fonction dans la fiche affichée
r.etat.article.fonctions[1].nom = "pôle N";
console.log(JSON.stringify({ gardee: r.gardee, fonctions: r.etat.article.fonctions, manuel: [...r.etat.manuel].sort() }));
""")
    assert sortie["gardee"] is True
    f = sortie["fonctions"]
    assert [x["nom"] for x in f] == ["pôle Ph", "pôle N"]
    assert f[0]["points"][1]["marquage"] == "2a" and f[1]["points"][0]["point"] == "sortie"
    assert "principale" not in f[0] and f[1]["principale"] is True
    assert sortie["manuel"] == ["fonctions", "raccordements"]


@node
def test_sans_saisie_pendant_l_enregistrement_la_fiche_relue_s_affiche():
    sortie = _node(FICHE + """
const locale = fiche();
const envoyee = m.empreinteSaisie(locale);
const relue = fiche(); relue.article.version = "2";
const r = m.saisieApresEnregistrement(envoyee, locale, relue);
console.log(JSON.stringify({ gardee: r.gardee, relue: r.etat === relue }));
""")
    assert sortie == {"gardee": False, "relue": True}


def test_enregistrer_garde_la_saisie_faite_pendant_l_aller_retour():
    """L'éditeur prend l'empreinte à l'envoi et décide après la relecture de la fiche (`ouvrirFiche`)."""
    js = _atelier_js()
    corps = js[js.index("async function enregistrer("):js.index("function afficherConstats()")]
    assert "empreinteSaisie(" in corps and "saisieApresEnregistrement(" in corps
    assert corps.index("empreinteSaisie(") < corps.index("A.api(`/profils/${A.profil}/atelier/articles`")
    # saisie locale relevée après la réponse du serveur, juste avant que la fiche relue la remplace
    assert "await ouvrirFiche(r.cle, { avantChargement: () => { locale = etatSaisie(); } });" in corps
    assert corps.index("await ouvrirFiche(r.cle") < corps.index("saisieApresEnregistrement(")
    assert 'from "./atelier_saisie.js"' in js


# --- 2. désignation proposée par le gabarit ----------------------------------------------------------------------


@node
def test_designation_proposee_suit_le_type_du_modulaire_dans_toutes_les_langues():
    sortie = _node("""
console.log(JSON.stringify(Object.fromEntries(["disjoncteur", "differentiel", "interrupteur", "contacteur", "bloc"]
  .map((t) => [t, m.designationProposee("modulaire", { modules: 2, type: t })]))));
""")
    assert sortie["disjoncteur"] == {"fr": "Disjoncteur modulaire", "de": "Leitungsschutzschalter", "en": "Miniature circuit breaker"}
    assert sortie["interrupteur"]["en"] != "Miniature circuit breaker"
    assert sortie["interrupteur"] == {"fr": "Interrupteur modulaire", "de": "Lasttrennschalter", "en": "Modular switch disconnector"}
    # chaque type a sa désignation, dans chaque langue
    for langue in ("fr", "de", "en"):
        assert len({d[langue] for d in sortie.values()}) == 5, langue


@node
def test_chaque_type_de_gabarit_a_sa_designation():
    """Tout gabarit à paramètre `type` (modulaire, bouton) a une désignation par type, en fr, de, en."""
    choix = {code: next(p.choix for p in g.parametres if p.nom == "type") for code, g in atelier.GABARITS.items()
             if any(p.nom == "type" for p in g.parametres)}
    assert set(choix) == {"modulaire", "bouton"}
    sortie = _node(f"""
const choix = {json.dumps(choix)};
console.log(JSON.stringify({{ types: Object.fromEntries(Object.entries(m.DESIGNATIONS_TYPE).map(([g, t]) => [g, Object.keys(t)])),
  bouton: m.designationProposee("bouton", {{ type: "voyant" }}), alim: m.designationProposee("alimentation", {{ tension: 12.5 }}),
  rail: m.designationProposee("rail", {{ profil: "35x15" }}), pe: m.designationProposee("presse_etoupe", {{ filetage: 25 }}),
  gabarits: Object.keys(m.DESIGNATIONS) }}));
""")
    assert {g: sorted(t) for g, t in sortie["types"].items()} == {g: sorted(c) for g, c in choix.items()}
    assert set(sortie["gabarits"]) == set(atelier.GABARITS)
    assert sortie["bouton"]["en"] == "Pilot light Ø 22"
    assert sortie["alim"] == {"fr": "Alimentation 12,5 V DC", "de": "Stromversorgung 12,5 V DC", "en": "Power supply 12.5 V DC"}
    assert sortie["rail"]["de"] == "Tragschiene 35 × 15" and sortie["pe"]["fr"] == "Presse-étoupe M25"


@node
def test_changer_de_type_sans_ecraser_ce_que_l_utilisateur_a_tape():
    """Cas de David : fr et de tapés, en laissé à la proposition du disjoncteur → seul en suit le type interrupteur ;
    une langue vide prend la proposition."""
    sortie = _node("""
const avant = m.designationProposee("modulaire", { type: "disjoncteur" });
const apres = m.designationProposee("modulaire", { type: "interrupteur" });
const tapee = { fr: "Interrupteur modulaire 2P 40 A", de: "Modularschalter 2P 40 A", en: avant.en };
const vide = { fr: "", de: avant.de, en: "Mon texte" };
console.log(JSON.stringify({ tapee: m.reproposerDesignation(tapee, avant, apres), vide: m.reproposerDesignation(vide, avant, apres),
  proposee: m.reproposerDesignation(avant, avant, apres), sans: m.reproposerDesignation(tapee, avant, null) }));
""")
    assert sortie["tapee"] == {"fr": "Interrupteur modulaire 2P 40 A", "de": "Modularschalter 2P 40 A", "en": "Modular switch disconnector"}
    assert sortie["vide"] == {"fr": "Interrupteur modulaire", "de": "Lasttrennschalter", "en": "Mon texte"}
    assert sortie["proposee"] == {"fr": "Interrupteur modulaire", "de": "Lasttrennschalter", "en": "Modular switch disconnector"}
    assert sortie["sans"]["en"] == "Miniature circuit breaker"


def test_l_atelier_repropose_la_designation_a_chaque_parametre():
    """Le changement de gabarit et celui d'un paramètre (type…) passent par `reproposerDesignation`."""
    js = _atelier_js()
    forme = js[js.index("function ongletForme()"):js.index("// --- Onglet Forme : modèle 3D")]
    assert forme.count("reproposerDesignation(") >= 2
    assert "const DESIGNATIONS = {" not in js  # une seule table, dans atelier_saisie.js
