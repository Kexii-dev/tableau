"""Bloc Contrôles du panneau droit : chaque message (clic ou Entrée) mène à son objet, sur sa page — même page ou
autre page, même appareil ou non, à chaque clic (pas seulement au premier)."""

from __future__ import annotations

import pytest

from .test_ui_contextuels_accueil import NODE, _fonction, _js, _node

pytestmark = pytest.mark.skipif(NODE is None, reason="node absent")

SCHEMA = """
const schema = {
  pages: [{ id: "p1", nom_complet: "=A1+S01/1" }, { id: "p2", nom_complet: "=A1+S01/2" }, { id: "p10", nom_complet: "=A1+S01/10" },
          { id: "ve", nom_complet: "=A1+S01/9" }, { id: "imp", nom_complet: "=A1+S01/7" }],
  appareils: [
    { repere: "=A1+FELD-B1", fonctions: [
      { nom: "capteur", principale: true, placements: [{ id: "b1", page: "p2", type: "boite_noire" }] },
      { nom: "2", principale: false, placements: [{ id: "b1-2", page: "p10", type: "placement" }] },
      { nom: "PE", principale: false, placements: [] } ] },
    { repere: "=A1+FELD-B11", fonctions: [
      { nom: "capteur", principale: true, placements: [{ id: "b11", page: "p1", type: "placement" }] } ] },
    { repere: "=A1+S01-X6", fonctions: [
      { nom: "fiche", principale: true, placements: [{ id: "x6-ve", page: "ve", type: "boite_noire", representation: "vue_ensemble" }] },
      { nom: "1", principale: false, placements: [{ id: "x6-ve", page: "ve", type: "boite_noire", representation: "vue_ensemble" },
                                                  { id: "x6-1", page: "p2", type: "placement" }] },
      { nom: "3", principale: false, placements: [{ id: "x6-ve", page: "ve", type: "boite_noire", representation: "vue_ensemble" }] } ] },
    { repere: "=A1+S01-F1", fonctions: [
      { nom: "disjoncteur", principale: true, placements: [{ id: "f1", page: "p1", type: "placement" }] } ] },
    { repere: "=A1+S01-G2", fonctions: [{ nom: "alim", principale: true, placements: [] }] },
  ],
};
"""


def test_cible_de_l_objet_d_un_message():
    js = _js()
    script = SCHEMA + _fonction(js, "cibleObjet") + """
const r = {};
for (const o of ["=A1+S01/10", "=A1+S01/1.3", "=A1+FELD-B1", "=A1+FELD-B1:2", "=A1+FELD-B1:PE", "=A1+FELD-B11",
                 "=A1+S01-X6:3 (3)", "=A1+S01-X6:1 (1)", "=A1+S01-X6", "=A1+S01-G2", "+S01", "DEMO"]) {
  const c = cibleObjet(o, schema);
  r[o] = c.page ? "page:" + c.page : c.placement ? "pl:" + c.placement.id : "filtre:" + c.filtre;
}
console.log(JSON.stringify(r));"""
    r = _node(script)
    assert r["=A1+S01/10"] == "page:p10" and r["=A1+S01/1.3"] == "page:p1"  # page (sans confondre /1 et /10)
    assert r["=A1+FELD-B1"] == "pl:b1"  # appareil : sa fonction principale
    assert r["=A1+FELD-B1:2"] == "pl:b1-2"  # la fonction nommée
    assert r["=A1+FELD-B1:PE"] == "pl:b1"  # fonction non placée : l'appareil
    assert r["=A1+FELD-B11"] == "pl:b11"  # repère le plus long, pas -B1
    assert r["=A1+S01-X6:3 (3)"] == "pl:x6-ve"  # seule représentation : la vue d'ensemble
    assert r["=A1+S01-X6:1 (1)"] == "pl:x6-1"  # schéma avant vue d'ensemble
    assert r["=A1+S01-X6"] == "pl:x6-ve"
    assert r["=A1+S01-G2"] == "filtre:=A1+S01-G2"  # non placé : navigateur d'appareils filtré
    assert r["+S01"] == "filtre:+S01" and r["DEMO"] == "filtre:DEMO"


def test_chaque_clic_mene_a_son_objet():
    """Suite de messages (autre page, même page, même appareil, page seule, non placé) : chacun navigue ; deux clics
    rapprochés pendant un chargement lent : la dernière page choisie l'emporte, sans sélection posée sur la mauvaise."""
    js = _js()
    fonctions = "".join(_fonction(js, n) for n in ("cibleObjet", "allerVers", "allerRepresentation"))
    script = SCHEMA + """
const etat = { schema, page: "p1", selection: null };
const journal = [];
let lent = 0;
async function choisirPage(id) {
  etat.page = id; etat.selection = null; journal.push("page:" + id);
  if (lent) await new Promise((r) => setTimeout(r, lent));
}
function marquerSelection() { journal.push("sel:" + etat.page + "/" + etat.selection.id); }
function filtrerAppareils(r) { journal.push("filtre:" + r); }
""" + fonctions + """
(async () => {
  for (const o of ["=A1+FELD-B1", "=A1+FELD-B1:2", "=A1+FELD-B1", "=A1+S01-F1", "=A1+FELD-B11", "=A1+S01/2", "=A1+S01-G2"])
    await allerVers(o);
  const suite = journal.splice(0);
  lent = 30;
  const a = allerVers("=A1+FELD-B1"); const b = allerVers("=A1+FELD-B1:2");
  await Promise.all([a, b]);
  console.log(JSON.stringify({ suite, rapide: journal, page: etat.page, selection: etat.selection }));
})();"""
    r = _node(script)
    assert r["suite"] == ["page:p2", "sel:p2/b1", "page:p10", "sel:p10/b1-2", "page:p2", "sel:p2/b1",
                          "page:p1", "sel:p1/f1", "sel:p1/b11", "page:p2", "filtre:=A1+S01-G2"]
    assert r["page"] == "p10" and r["selection"] == {"type": "placement", "id": "b1-2"}
    assert "sel:p10/b1" not in r["rapide"] and r["rapide"][-1] == "sel:p10/b1-2"


def test_page_lente_ne_remplace_pas_la_derniere_choisie():
    js = _js()
    corps = _fonction(js, "afficherPage")
    i = corps.index("const page = etat.page;")
    assert corps.index("if (etat.page !== page) return;") < corps.index("zone.innerHTML = contenu;") and i > 0
