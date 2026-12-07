"""Recette n° 3 (docs/recette-2026-11-17-n3.md) : défauts de l'éditeur trouvés dans le navigateur et corrigés —
touche de la sélection tapée dans la saisie qu'elle ouvre, saisies enchaînées fermées par l'événement `close` de la
précédente, page restée en lecture seule après la reprise du verrou, « Longueur » des câbles montrée pour tout
appareil, listes des macros et des rapports restées dans l'ancienne langue, exemple du filtre en français."""

from __future__ import annotations

import json
import subprocess

import pytest

from .test_recette_2_suites import EDITEUR, NODE, _fonction_js, _js, _textes

# --- 1. la touche qui ouvre une saisie n'arrive pas dans son premier champ -------------------------------------


def test_touche_de_la_selection_ne_tape_pas_dans_la_saisie():
    """E sur un texte ouvrait la saisie dans `keydown` ; le caractère « e » arrivait ensuite dans le premier champ,
    dont le texte était sélectionné, et le remplaçait (le texte devenait « e »). Même risque pour E, Q, D, O… :
    toute touche d'un caractère est retenue avant les actions de la sélection."""
    corps = _fonction_js(_js(), "clavier")
    garde = "if (ev.key.length === 1) ev.preventDefault();"
    assert garde in corps
    debut = corps.index("if (!sel || !ecriturePage()) return;")
    assert debut < corps.index(garde) < corps.index("toucheBoiteNoire(") and corps.index(garde) < corps.index('k === "e"')


# --- 2. saisies enchaînées : l'événement `close` de la précédente ne ferme pas la suivante ---------------------


@pytest.mark.skipif(NODE is None, reason="node absent")
def test_saisie_enchainee_pas_fermee_par_le_close_de_la_precedente():
    """« Changer l'article » d'un câble : article, puis réaffectation des conducteurs. L'événement `close` de la
    première saisie arrivait après l'ouverture de la seconde (volet masqué) et la fermait aussitôt : la seconde
    fenêtre n'apparaissait jamais. Un `close` reçu pendant que la fenêtre est ouverte est ignoré ; fermée par le
    navigateur, la saisie se résout toujours à `null`."""
    dom = r"""
    const elements = {};
    function element(id) {
      if (!elements[id]) elements[id] = { id, textContent: "", hidden: false, value: "", children: [], style: {},
        open: false, focus() {}, select() {}, append(...x) { this.children.push(...x); }, replaceChildren() { this.children = []; },
        setAttribute() {}, removeAttribute() {}, addEventListener(ev, f) { (this.ecoutes ||= {})[ev] = f; },
        showModal() { this.open = true; }, close() { this.open = false; /* événement close remis plus tard */ },
        requestSubmit() { this.onsubmit({ preventDefault() {} }); } };
      return elements[id];
    }
    const $ = (s) => element(s.replace("#", ""));
    const document = { activeElement: null, createElement: (tag) => ({ tagName: tag.toUpperCase(), value: "", type: "",
      append() {}, addEventListener(ev, f) { (this.ecoutes ||= {})[ev] = f; }, setAttribute() {}, removeAttribute() {},
      focus() {}, select() {}, replaceChildren() {} }) };
    const t = (c) => c;
    """
    script = "\n".join([dom, _fonction_js(_js(), "saisir"), r"""
    (async () => {
      const r = [];
      const d = $("#saisie");
      const p1 = saisir({ champs: [{ nom: "article", libelle: "Article" }] });
      $("#saisie-formulaire").onsubmit({ preventDefault() {} });
      r.push(await p1);
      let fin2 = "en attente";
      const p2 = saisir({ champs: [{ nom: "BN", libelle: "BN" }] });
      p2.then((v) => { fin2 = v; });
      d.onclose();  // close de la première saisie, remis après l'ouverture de la seconde
      await null; await null;
      r.push(fin2, d.open);
      $("#saisie-formulaire").onsubmit({ preventDefault() {} });
      r.push(await p2);
      const p3 = saisir({ texte: "?" });
      d.open = false; d.onclose();  // fermée par le navigateur
      r.push(await p3);
      console.log(JSON.stringify(r));
    })();
    """])
    sortie = subprocess.run([NODE], input=script, capture_output=True, text=True, timeout=30, check=True).stdout
    assert json.loads(sortie) == [{"article": ""}, "en attente", True, {"BN": ""}, None]


# --- 3. reprise du verrou : la page quitte la lecture seule ------------------------------------------------------


def test_reprise_du_verrou_rafraichit_la_page():
    """« Reprendre et enregistrer » rejouait la saisie, mais le bandeau « Page verrouillée par … : lecture seule » et
    les outils restaient jusqu'au rechargement : la reprise actualise la page."""
    corps = _fonction_js(_js(), "resoudreConflit")
    assert corps.index("terminer(true);") < corps.index("actualiser();")


# --- 4. défauts mineurs ------------------------------------------------------------------------------------------


def test_longueur_cachee_hors_cables():
    """L'attribut `hidden` de « Longueur (m) » était annulé par `display: flex` des lignes de la fenêtre."""
    css = (EDITEUR / "editeur.css").read_text(encoding="utf-8")
    assert "#edition-masse label[hidden] { display: none; }" in css
    assert 'class="em-cable"' in (EDITEUR / "index.html").read_text(encoding="utf-8")


def test_listes_des_macros_et_des_rapports_suivent_la_langue():
    """Macros (« Départ relais (fenêtre) ») et formulaires de rapport restaient en français dans l'interface allemande
    ou anglaise : la liste des rapports n'était refaite que si leur nombre changeait, celle des macros jamais."""
    js = _js()
    rapports = _fonction_js(js, "afficherRapports")
    assert "dataset.cle !== cle" in rapports and "f.libelle" in rapports
    assert "remplirMacros();" in _fonction_js(js, "chargerMacros")
    changement = _fonction_js(js, "changerLangue")  # Affichage › Langue (registre d'actions)
    assert "remplirMacros();" in changement


@pytest.mark.skipif(NODE is None, reason="node absent")
def test_exemple_du_filtre_traduit():
    t = _textes(_js())
    assert [t[x]["filtre_exemple"] for x in ("fr", "de", "en")] == ["-K1, :1, bobine…", "-K1, :1, Spule…", "-K1, :1, coil…"]
    assert '$("#filtre").placeholder = t("filtre_exemple");' in _fonction_js(_js(), "traduire")
