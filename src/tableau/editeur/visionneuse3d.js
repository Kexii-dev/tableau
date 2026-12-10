// Visionneuse 3D de l'armoire (Pro Panel, étape 1), comme la vue 3D du montage d'EPLAN Pro Panel. La scène vient du
// serveur (`GET /pages/{id}/3d`, mm ; x à droite, y en haut, z vers la porte) : armoire translucide, porte pivotante,
// plaque, rails, goulottes, accessoires et appareils en pavés, couleurs par type. Orbite (glisser), panoramique
// (clic droit ou Maj + glisser), zoom (molette), sélection d'un objet (clic), porte ouverte ou fermée, objets en
// collision marqués en rouge. three.js (MIT) est embarqué dans vendor/ : l'éditeur ne charge rien de l'extérieur.
// Sans WebGL (poste sans accélération graphique, bureau à distance), le rendu passe par le SVGRenderer de three.js
// (même scène, faces triées, plus lent) : la visionneuse reste utilisable.
// Pro Panel, étape 2 : les chemins de routage (trait mixte violet) et les fils routés (lignes brisées de la couleur du
// fil) sont dessinés ; les goulottes deviennent translucides pour laisser voir les fils qu'elles portent.
// Pro Panel, étape 3 : les usinages des pièces (trous, taraudages, découpes) sont posés à plat sur la face extérieure
// de la plaque, de la porte (ils tournent avec elle) et des parois.
// Pro Panel, étape 4 : un élément dont l'article a un modèle 3D (`modele` : URL du fichier de la bibliothèque, format
// glb ou stl, matrice de pose en mm) est dessiné par ce modèle (GLTFLoader ou STLLoader de three.js r170, embarqués
// dans vendor/, chargés à la première utilisation ; un fichier par empreinte, gardé en mémoire). Le pavé reste l'objet
// de l'élément, invisible : sélection (lancer de rayon), collisions et marques se font sur la boîte de l'article ; ses
// arêtes réapparaissent quand l'élément est choisi ou en collision. Sans fichier lisible, le pavé reste affiché.
// Pro Panel, suite : les passages de câblage (Verdrahtungsdurchbrüche) sont des pavés orange en fil de fer, de
// l'ouverture vue de face sur la profondeur qu'ils traversent (côté avant `z`, côté arrière `z2`). Les plages de
// routage (Verlegebereiche) sont des pavés bleu-vert translucides à arêtes ; les fils y vont en ligne droite de leur
// entrée à leur sortie (ou en équerre), et un fil de forte section rejoint sa goulotte en diagonale : ce sont les
// points du tracé routé, dessinés tels quels.
// Tracé dessiné (comme les points de contrôle d'une connexion « frei verlegt » d'EPLAN Pro Panel) : en mode dessin, on
// clique les points de passage d'un fil, chacun accroché (magnétisme, à quelques pixels) au raccordement d'un fil, à
// l'axe d'un porteur du réseau (goulotte, chemin, passage de câblage ; ses bouts et son milieu d'abord) ou au pavé d'une
// plage ; sinon le point est libre, sur le plan parallèle à la plaque du point précédent (orbite pour changer de vue).
// Aperçu en direct ; les points se déplacent (glisser), s'insèrent sur un segment (Ctrl + clic), se suppriment
// (Alt + clic). L'éditeur valide le tracé (`PUT /pages/{id}/routage/traces`, `points`).
// Courbes (comme la courbe d'une connexion « frei verlegt » d'EPLAN) : au point choisi (ou au dernier), Origine et Fin
// règlent la courbure, Tab et Maj + Tab tournent la tangente ; l'aperçu dessine la courbe (`courbe_trace.js`, même calcul
// que le serveur), sa longueur et son plus petit rayon. Le fil sort de ses raccordements dans leur direction (`sens` du
// fil : départ tangent, comme EPLAN). A (« Kurvenverlauf tangential ausrichten » d'EPLAN) : le point réglé s'aligne
// tangentiellement sur l'arête ou l'axe de l'objet cliqué ensuite (Maj : sens inverse, Échap : abandon).
// Dégagements de montage (bouton « Einbauabstände » de la vue 3D d'EPLAN Pro Panel) : à la demande
// (`montrerDegagements`), un volume bleu transparent autour de chaque appareil qui en a (`degagements` de l'élément :
// haut, bas, gauche, droite vus de face, sur la profondeur du pavé). Affichage seulement, hors sélection.

import * as THREE from "./vendor/three.module.min.js";
import { PAS_ANGLE, PAS_TENSION, borner, construire, echantillonner, points as pointsCourbe, sensEffectif } from "./courbe_trace.js";
import { couleurLisible } from "./couleurs.js";

const ROUGE = new THREE.Color("#d0302a");
// Sélection : même bleu que --selection de la page (editeur.css) ; le fil en cours de tracé garde sa couleur (DESSIN).
const SURLIGNE = new THREE.Color("#0a84ff");
const DESSIN = "#e8590c";
const COULEURS_ACCROCHE = { raccordement: "#2f6fd0", goulotte: "#2e9c3e", chemin: "#2e9c3e", passage: "#2e9c3e", plage: "#26b3ad", libre: "#5a5f66" };
const SEUIL_ACCROCHE = 12;
/** Distance (px) à l'écran sous laquelle un point s'accroche. */
const arrondi = (v) => Math.round(v * 10) / 10;

/** Rendu WebGL, sinon SVG (`mode` : "webgl" ou "svg"). */
async function creerRendu() {
  // WebGL essayé d'abord sur une toile d'essai : sans lui, three.js n'est pas sollicité (pas d'erreur en console).
  let webgl = false;
  try { webgl = !!document.createElement("canvas").getContext("webgl2"); } catch { /* pas de WebGL */ }
  if (webgl) {
    try {
      const r = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
      r.setPixelRatio(window.devicePixelRatio || 1);
      return { rendu: r, mode: "webgl" };
    } catch { /* contexte refusé : rendu SVG */ }
  }
  const { SVGRenderer } = await import("./vendor/SVGRenderer.js");
  const r = new SVGRenderer();
  r.setQuality("high");
  return { rendu: r, mode: "svg" };
}

/** Visionneuse dans l'élément `hote`. `surSelection(element | null)` : un objet cliqué (élément de la scène). */
export async function creerVisionneuse(hote, { surSelection = () => {} } = {}) {
  const { rendu, mode } = await creerRendu();
  hote.append(rendu.domElement);
  const scene3 = new THREE.Scene();
  // Fond de la scène : la variable --fond-3d du thème de l'éditeur (clair ou sombre), relue par `teinter()`.
  const fondTheme = () => getComputedStyle(hote).getPropertyValue("--fond-3d").trim() || "#e9ecf0";
  scene3.background = new THREE.Color(fondTheme());
  const camera = new THREE.PerspectiveCamera(35, 1, 5, 200000);
  if (mode === "webgl") scene3.add(new THREE.HemisphereLight("#ffffff", "#8a8f99", 1.6));
  else scene3.add(new THREE.AmbientLight("#ffffff", 0.55));  // le rendu SVG ignore la lumière d'hémisphère
  const soleil = new THREE.DirectionalLight("#ffffff", mode === "webgl" ? 1.6 : 0.7);
  scene3.add(soleil);
  const contenu = new THREE.Group();
  scene3.add(contenu);

  const vue = { cible: new THREE.Vector3(), distance: 2000, azimut: 0.55, elevation: 0.35 };
  let donnees = null, porteGroupe = null, porteAngle = 0, porteVoulue = 0, ouverture = 110, sens = -1;
  let choisi = null, fautifs = new Set(), animation = null;
  const objets = new Map();  // id d'élément → maillage
  const parCle = new Map();  // `fonction:rang` → [maillages]
  const fils = new Map();  // clé du fil → ligne
  let filChoisi = null, filsVisibles = true, nUsinages = 0, degagementsVisibles = false;
  const volumesDegagement = [];
  const fichiers = new Map();  // empreinte → promesse du modèle 3D lu (Object3D modèle, ou null)
  let generation = 0;  // scène affichée : un modèle arrivé après une nouvelle scène est ignoré
  let dessin = null;  // mode « Dessiner le tracé » : { de, vers, pts: [{ p, porteur, courbe }], survol, prise, actif, groupe, rappels }

  function taille() {
    const l = hote.clientWidth || 1, h = hote.clientHeight || 1;
    rendu.setSize(l, h, false);
    if (mode === "svg") Object.assign(rendu.domElement.style, { width: "100%", height: "100%" });
    camera.aspect = l / h;
    camera.updateProjectionMatrix();
    dessiner();
  }

  function placerCamera() {
    const c = Math.cos(vue.elevation);
    camera.position.set(vue.cible.x + vue.distance * c * Math.sin(vue.azimut), vue.cible.y + vue.distance * Math.sin(vue.elevation),
                        vue.cible.z + vue.distance * c * Math.cos(vue.azimut));
    camera.lookAt(vue.cible);
    soleil.position.copy(camera.position).add(new THREE.Vector3(400, 1200, 300));
  }

  function dessiner() {
    placerCamera();
    rendu.render(scene3, camera);
  }

  function vider() {
    generation += 1;
    // Géométries des modèles 3D partagées avec le fichier gardé en mémoire : seuls leurs matériaux sont libérés.
    const partagees = new Set();
    contenu.traverse((o) => { if (o.userData.modele) o.userData.modele.traverse((x) => partagees.add(x)); });
    contenu.traverse((o) => { if (!partagees.has(o)) o.geometry?.dispose(); o.material?.dispose?.(); });
    contenu.clear();
    objets.clear();
    parCle.clear();
    fils.clear();
    volumesDegagement.length = 0;
    porteGroupe = null;
    if (dessin) dessin.groupe = null;
  }

  function pave(e, parent, decalage = [0, 0]) {
    const g = new THREE.BoxGeometry(Math.max(e.largeur, 0.2), Math.max(e.hauteur, 0.2), Math.max(e.profondeur, 0.2));
    const m = new THREE.MeshStandardMaterial({ color: e.couleur, roughness: 0.7, metalness: e.type === "barre" ? 0.6 : ["rail", "plaque", "porte"].includes(e.type) ? 0.2 : 0 });
    if (e.type === "porte") { m.transparent = true; m.opacity = 0.35; m.depthWrite = false; }
    if (e.type === "goulotte" && donnees.fils?.length) { m.transparent = true; m.opacity = 0.3; m.depthWrite = false; }
    const mesh = new THREE.Mesh(g, m);
    mesh.position.set(e.x + e.largeur / 2 - decalage[0], e.y + e.hauteur / 2, e.z + e.profondeur / 2 - decalage[1]);
    const aretes = new THREE.LineSegments(new THREE.EdgesGeometry(g), new THREE.LineBasicMaterial({ color: "#2b2f36", transparent: true, opacity: 0.45 }));
    mesh.add(aretes);
    mesh.userData.element = e;
    parent.add(mesh);
    objets.set(e.id, mesh);
    if (e.degagements) volumeDegagement(e, parent, decalage);
    if (e.cle) parCle.set(e.cle, [...(parCle.get(e.cle) || []), mesh]);
    if (e.modele?.url) poserModele(e, mesh, parent, decalage);
    return mesh;
  }

  /** Fichier de modèle 3D lu une fois par empreinte : la scène du glb, ou un maillage de la géométrie STL. */
  function lireModele(m) {
    if (!fichiers.has(m.empreinte)) {
      fichiers.set(m.empreinte, (async () => {
        const r = await fetch(m.url, { credentials: "same-origin" });
        if (!r.ok) throw new Error(`${m.url} : ${r.status}`);
        const octets = await r.arrayBuffer();
        if (m.format === "stl") {
          const { STLLoader } = await import("./vendor/STLLoader.js");
          return new THREE.Mesh(new STLLoader().parse(octets));
        }
        const { GLTFLoader } = await import("./vendor/GLTFLoader.js");
        return (await new GLTFLoader().parseAsync(octets, "")).scene;
      })().catch((err) => { console.warn("modèle 3D illisible, pavé gardé :", err.message); return null; }));
    }
    return fichiers.get(m.empreinte);
  }

  /** Modèle 3D d'un élément : copie du fichier posée par sa matrice (mm, porte fermée), à côté du pavé qui devient
   * invisible (il reste la cible de la sélection). Matériaux propres à l'élément (surlignage) ; un STL prend la
   * couleur du type d'objet. */
  async function poserModele(e, mesh, parent, decalage) {
    const gen = generation;
    const modele = await lireModele(e.modele);
    if (!modele || gen !== generation || objets.get(e.id) !== mesh) return;
    const copie = modele.clone(true);
    const materiaux = [];
    copie.traverse((o) => {
      if (!o.isMesh) return;
      o.material = o.material && !Array.isArray(o.material) && e.modele.format === "glb" ? o.material.clone()
        : new THREE.MeshStandardMaterial({ color: e.couleur, roughness: 0.6, metalness: 0 });
      if (o.material.side !== undefined) o.material.side = THREE.DoubleSide;
      o.userData.element = e;
      materiaux.push(o.material);
    });
    copie.matrixAutoUpdate = false;
    copie.matrix.fromArray(e.modele.matrice);
    copie.matrix.premultiply(new THREE.Matrix4().makeTranslation(-decalage[0], 0, -decalage[1]));
    copie.matrixWorldNeedsUpdate = true;
    parent.add(copie);
    Object.assign(mesh.material, { transparent: true, opacity: 0, depthWrite: false });
    mesh.userData.modele = copie;
    mesh.userData.materiaux = materiaux;
    couleurs();
  }

  function armoire(a) {
    const mat = new THREE.MeshStandardMaterial({ color: donnees.couleurs.armoire, transparent: true, opacity: 0.18, depthWrite: false,
                                                 side: THREE.DoubleSide });
    const { largeur: w, hauteur: h, profondeur: d, paroi: p } = a;
    const groupe = new THREE.Group();
    for (const [cx, cy, cz, l, ht, pr] of [[w / 2, h / 2, p / 2, w, h, p], [p / 2, h / 2, d / 2, p, h, d], [w - p / 2, h / 2, d / 2, p, h, d],
                                          [w / 2, h - p / 2, d / 2, w, p, d], [w / 2, p / 2, d / 2, w, p, d]]) {
      const m = new THREE.Mesh(new THREE.BoxGeometry(l, ht, pr), mat);
      m.position.set(cx, cy, cz);
      m.userData.element = { ...a, type: "armoire", nom: a.designation };
      groupe.add(m);
    }
    const contour = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(w, h, d)),
                                           new THREE.LineBasicMaterial({ color: "#59606b" }));
    contour.position.set(w / 2, h / 2, d / 2);
    groupe.add(contour);
    contenu.add(groupe);
  }

  /** Chemin de routage : trait mixte du début à la fin. */
  function chemin(c) {
    const g = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(...c.de), new THREE.Vector3(...c.a)]);
    const ligne = new THREE.Line(g, new THREE.LineDashedMaterial({ color: c.couleur, dashSize: 12, gapSize: 5, linewidth: 2 }));
    ligne.computeLineDistances();
    ligne.renderOrder = 9;
    ligne.userData.chemin = c;
    contenu.add(ligne);
  }

  /** Passage de câblage : arêtes de l'ouverture sur sa profondeur traversée. */
  function passage(x) {
    const prof = Math.max(Math.abs(x.z - x.z2), 0.5);
    const g = new THREE.EdgesGeometry(new THREE.BoxGeometry(Math.max(x.largeur, 0.5), Math.max(x.hauteur, 0.5), prof));
    const arretes = new THREE.LineSegments(g, new THREE.LineBasicMaterial({ color: x.couleur }));
    arretes.position.set(x.centre[0], x.centre[1], (x.z + x.z2) / 2);
    arretes.renderOrder = 9;
    arretes.userData.passage = x;
    contenu.add(arretes);
  }

  /** Dégagements de montage d'un appareil : pavé bleu transparent (arêtes tiretées) qui entoure le sien de ses
   *  dégagements de face, sur sa profondeur ; montré par `montrerDegagements`. */
  function volumeDegagement(e, parent, decalage) {
    const d = e.degagements;
    const l = e.largeur + d.gauche + d.droite, h = e.hauteur + d.haut + d.bas, p = Math.max(e.profondeur, 0.2);
    const boite = new THREE.BoxGeometry(Math.max(l, 0.2), Math.max(h, 0.2), p);
    const corps = new THREE.Mesh(boite, new THREE.MeshBasicMaterial({ color: "#4f7fb3", transparent: true, opacity: 0.15, depthWrite: false }));
    const aretes = new THREE.LineSegments(new THREE.EdgesGeometry(boite), new THREE.LineDashedMaterial({ color: "#4f7fb3", dashSize: 6, gapSize: 4 }));
    aretes.computeLineDistances();
    for (const o of [corps, aretes]) {
      o.position.set(e.x - d.gauche + l / 2 - decalage[0], e.y - d.bas + h / 2, e.z + p / 2 - decalage[1]);
      o.renderOrder = 7;
      o.userData.degagement = e.id;
      o.visible = degagementsVisibles;
      parent.add(o);
      volumesDegagement.push(o);
    }
  }

  /** Plage de routage : pavé translucide et ses arêtes, du coin `de` au coin `a`. */
  function plage(x) {
    const taille = [0, 1, 2].map((i) => Math.max(Math.abs(x.a[i] - x.de[i]), 0.5));
    const boite = new THREE.BoxGeometry(...taille);
    const centre = [0, 1, 2].map((i) => (x.a[i] + x.de[i]) / 2);
    const corps = new THREE.Mesh(boite, new THREE.MeshBasicMaterial({ color: x.couleur, transparent: true, opacity: 0.12,
                                                                        depthWrite: false }));
    const arretes = new THREE.LineSegments(new THREE.EdgesGeometry(boite), new THREE.LineBasicMaterial({ color: x.couleur }));
    for (const o of [corps, arretes]) {
      o.position.set(...centre);
      o.renderOrder = 8;
      o.userData.plage = x;
      contenu.add(o);
    }
  }

  /** Couleur d'un fil sur le fond du thème : sa teinte (données), éclaircie sur le fond sombre ou assombrie sur le fond
   *  clair juste assez pour un contraste de 3:1 (un fil noir reste visible en thème sombre, un fil blanc en thème clair). */
  const teinteFil = (f) => couleurLisible(f.couleur_affichage, fondTheme(), 3);

  /** Fil routé : ligne brisée de la couleur du fil. */
  function fil(f) {
    if ((f.points || []).length < 2) return;
    const g = new THREE.BufferGeometry().setFromPoints(f.points.map((p) => new THREE.Vector3(...p)));
    // Câble routé en entier (finitions) : un faisceau, trait plus épais que celui d'un fil.
    const ligne = new THREE.Line(g, new THREE.LineBasicMaterial({ color: teinteFil(f), linewidth: f.cable ? 5 : 2 }));
    ligne.userData.fil = f;
    ligne.visible = filsVisibles;
    ligne.renderOrder = 10;  // rendu SVG (peintre) : les fils après les goulottes qui les portent, donc visibles
    contenu.add(ligne);
    fils.set(f.cle, ligne);
  }

  /** Usinage (Pro Panel, étape 3) : trou, taraudage ou découpe, à plat sur la face extérieure de sa pièce. */
  function usinage(u, parent, decalage = [0, 0]) {
    // Contour libre (finitions) : le polygone de ses sommets, depuis le centre de sa boîte.
    const g = u.contour ? new THREE.ShapeGeometry(new THREE.Shape(u.contour.map(([px, py]) => new THREE.Vector2(px, py))))
      : u.rond ? new THREE.CircleGeometry(Math.max(u.diametre / 2, 0.5), 32)
      : new THREE.PlaneGeometry(Math.max(u.largeur, 0.5), Math.max(u.hauteur, 0.5));
    const m = new THREE.MeshBasicMaterial({ color: u.type === "taraudage" ? "#1e5631" : "#1d1d1f", side: THREE.DoubleSide,
                                            polygonOffset: true, polygonOffsetFactor: -2 });
    const mesh = new THREE.Mesh(g, m);
    const [x, y, z] = u.position;
    mesh.position.set(x - decalage[0], y, z - decalage[1]);
    if (u.normale === "x") mesh.rotation.y = Math.PI / 2;
    mesh.renderOrder = 8;
    mesh.userData.usinage = u;
    parent.add(mesh);
    nUsinages += 1;
  }

  function couleursFils() {
    for (const [cle, ligne] of fils) {
      const sel = filChoisi === cle;
      ligne.material.color.set(sel ? SURLIGNE : teinteFil(ligne.userData.fil));
      ligne.material.linewidth = sel ? 4 : 2;
      ligne.material.opacity = filChoisi && !sel ? 0.35 : 1;
      ligne.material.transparent = !!filChoisi && !sel;
      ligne.visible = filsVisibles;
    }
  }

  function couleurs() {
    for (const [id, mesh] of objets) {
      const m = mesh.material;
      const fautif = fautifs.has(id), sel = choisi !== null && (choisi === id || mesh.userData.element.cle === choisi);
      for (const x of [m, ...(mesh.userData.materiaux || [])]) {
        x.emissive?.set(sel ? SURLIGNE : fautif ? ROUGE : "#000000");
        x.emissiveIntensity = sel ? 0.75 : fautif ? 0.6 : 0;
      }
      mesh.children[0].material.color.set(sel ? SURLIGNE : fautif ? ROUGE : "#2b2f36");
      mesh.children[0].material.opacity = sel || fautif ? 1 : 0.45;
      // Modèle 3D : la boîte de l'article (celle des collisions) n'est montrée que choisie ou en collision.
      if (mesh.userData.modele) mesh.children[0].visible = sel || fautif;
    }
    couleursFils();
    dessiner();
  }

  /** Affiche la scène (JSON du serveur) ; `garderVue` : garde caméra, porte et sélection (scène actualisée). */
  function afficher(s, garderVue = false) {
    const premiere = !donnees || !garderVue;
    donnees = s;
    vider();
    if (s.armoire) armoire(s.armoire);
    if (s.porte) {
      porteGroupe = new THREE.Group();
      porteGroupe.position.set(s.porte.axe[0], 0, s.porte.axe[1]);
      ouverture = s.porte.ouverture;
      sens = s.porte.charniere === "gauche" ? -1 : 1;
      contenu.add(porteGroupe);
    }
    for (const e of s.elements) {
      if (e.type === "armoire") continue;
      if (e.porte && porteGroupe) pave(e, porteGroupe, s.porte.axe);
      else pave(e, contenu);
    }
    nUsinages = 0;
    for (const u of s.usinages || []) {
      if (u.porte && porteGroupe) usinage(u, porteGroupe, s.porte.axe);
      else usinage(u, contenu);
    }
    for (const c of s.chemins || []) chemin(c);
    for (const x of s.passages || []) passage(x);
    for (const x of s.plages || []) plage(x);
    for (const f of s.fils || []) fil(f);
    if (filChoisi !== null && !fils.has(filChoisi)) filChoisi = null;
    fautifs = new Set(s.constats.flatMap((c) => c.elements));
    if (premiere) {
      porteAngle = porteVoulue = 0;
      recentrer(false);
    }
    if (porteGroupe) porteGroupe.rotation.y = sens * THREE.MathUtils.degToRad(porteAngle);
    if (choisi !== null && !objets.has(choisi) && !parCle.has(choisi)) choisi = null;
    if (dessin) apercu();
    couleurs();
  }

  function recentrer(redessiner = true) {
    const boite = new THREE.Box3().setFromObject(contenu);
    if (boite.isEmpty()) return;
    const centre = boite.getCenter(new THREE.Vector3()), dim = boite.getSize(new THREE.Vector3());
    vue.cible.copy(centre);
    vue.distance = Math.max(dim.x, dim.y, dim.z) * 2.4 + 200;
    vue.azimut = 0.55; vue.elevation = 0.35;
    if (redessiner) dessiner();
  }

  /** Porte ouverte (vrai), fermée (faux) ou basculée (sans argument), animée. */
  function porte(ouverte) {
    if (!porteGroupe) return false;
    porteVoulue = (ouverte ?? porteVoulue === 0) ? ouverture : 0;
    cancelAnimationFrame(animation);
    const pas = () => {
      const ecart = porteVoulue - porteAngle;
      porteAngle = Math.abs(ecart) < 1 ? porteVoulue : porteAngle + ecart * 0.2;
      porteGroupe.rotation.y = sens * THREE.MathUtils.degToRad(porteAngle);
      dessiner();
      if (porteAngle !== porteVoulue) animation = requestAnimationFrame(pas);
    };
    pas();
    return porteVoulue !== 0;
  }

  /** Surligne un élément (id) ou les placements d'une fonction (`fonction:rang`) ; null : rien. */
  function selectionner(id) {
    choisi = id && (objets.has(id) || parCle.has(id)) ? id : null;
    couleurs();
    return choisi !== null;
  }

  // --- tracé dessiné --------------------------------------------------------------------------------------------

  const toile = rendu.domElement;

  function rayonSouris(ev) {
    const r = toile.getBoundingClientRect();
    const souris = new THREE.Vector2(((ev.clientX - r.left) / r.width) * 2 - 1, -((ev.clientY - r.top) / r.height) * 2 + 1);
    const rayon = new THREE.Raycaster();
    rayon.setFromCamera(souris, camera);
    return rayon;
  }

  /** Position à l'écran (px de la page) d'un point 3D, et s'il est devant la caméra. */
  function ecran(p) {
    const v = new THREE.Vector3(...p).project(camera);
    const r = toile.getBoundingClientRect();
    return { x: r.left + ((v.x + 1) / 2) * r.width, y: r.top + ((1 - v.y) / 2) * r.height, devant: v.z < 1 };
  }

  function ecart(p, ev) {
    const e = ecran(p);
    return e.devant ? Math.hypot(e.x - ev.clientX, e.y - ev.clientY) : Infinity;
  }

  /** Raccordements accrochables : les bouts des fils de la scène (routés ou non), et ceux du fil dessiné. */
  function raccordements() {
    const sortie = [dessin.de, dessin.vers];
    for (const f of [...(donnees?.fils || []), ...(donnees?.routage?.non_routes || [])]) if (f.bouts) sortie.push(...f.bouts);
    return sortie;
  }

  /** Point accroché sous la souris : raccordement, axe d'un porteur (bouts et milieu d'abord), plage ; sinon libre,
   * sur le plan z = `zRef` (parallèle à la plaque). */
  function accrocher(ev, zRef) {
    let mieux = null;
    for (const p of raccordements()) {
      const d = ecart(p, ev);
      if (d <= SEUIL_ACCROCHE && (!mieux || d < mieux.d)) mieux = { d, p: p.map(arrondi), porteur: null, type: "raccordement" };
    }
    if (mieux) return mieux;
    const rayon = rayonSouris(ev).ray;
    for (const x of donnees?.porteurs || []) {
      if (x.type === "plage") continue;
      const surSegment = new THREE.Vector3();
      rayon.distanceSqToSegment(new THREE.Vector3(...x.de), new THREE.Vector3(...x.a), undefined, surSegment);
      const milieu = x.de.map((v, i) => (v + x.a[i]) / 2);
      let p = surSegment.toArray();
      const remarquable = [x.de, x.a, milieu].find((q) => ecart(q, ev) <= SEUIL_ACCROCHE);
      if (remarquable) p = [...remarquable];
      const d = ecart(p, ev);
      if (d <= SEUIL_ACCROCHE && (!mieux || d < mieux.d)) mieux = { d, p: p.map(arrondi), porteur: x.nom, type: x.type };
    }
    if (mieux) return mieux;
    for (const x of donnees?.porteurs || []) {
      if (x.type !== "plage") continue;
      const min = x.de.map((v, i) => Math.min(v, x.a[i])), max = x.de.map((v, i) => Math.max(v, x.a[i]));
      const entree = rayon.intersectBox(new THREE.Box3(new THREE.Vector3(...min), new THREE.Vector3(...max)), new THREE.Vector3());
      if (!entree) continue;
      // Au milieu de l'épaisseur du pavé, à l'aplomb du point visé.
      const p = [entree.x, entree.y, (min[2] + max[2]) / 2].map((v, i) => arrondi(Math.min(max[i], Math.max(min[i], v))));
      return { d: 0, p, porteur: x.nom, type: "plage" };
    }
    const q = new THREE.Vector3();
    if (!rayon.intersectPlane(new THREE.Plane(new THREE.Vector3(0, 0, 1), -zRef), q)) return null;
    return { d: 0, p: q.toArray().map(arrondi), porteur: null, type: "libre" };
  }

  /** Points de l'aperçu : raccordement de départ, points de passage (et le point survolé à ajouter), arrivée. */
  function suite(avecSurvol = true) {
    const pts = dessin.pts.map((x) => x.p);
    if (avecSurvol && survolAjoute()) pts.push(dessin.survol.p);
    return [dessin.de, ...pts, dessin.vers];
  }

  const survolAjoute = () => dessin.survol && dessin.prise === null && dessin.alignement === null && dessin.survol.type !== "raccordement";

  /** Directions de sortie des raccordements, bouts alignés sur une arête compris. */
  const sensVu = () => sensEffectif(dessin.sens, dessin.bouts.depart, dessin.bouts.arrivee);

  /** Position visée par l'alignement en cours : un point de passage (son rang) ou un bout (`depart`, `arrivee`). */
  const posAlignement = () => (dessin.alignement === "depart" ? dessin.de : dessin.alignement === "arrivee" ? dessin.vers
    : dessin.pts[dessin.alignement]?.p);

  /** Courbe de chaque point de passage (et null pour le point survolé à ajouter). */
  function reglages(avecSurvol = true) {
    const r = dessin.pts.map((x) => x.courbe);
    if (avecSurvol && survolAjoute()) r.push(null);
    return r;
  }

  function oterApercu() {
    if (!dessin?.groupe) return;
    dessin.groupe.traverse((o) => { o.geometry?.dispose(); o.material?.dispose?.(); });
    contenu.remove(dessin.groupe);
    dessin.groupe = null;
  }

  function apercu() {
    oterApercu();
    const g = new THREE.Group();
    const ligne = (points, tirets) => {
      const geo = new THREE.BufferGeometry().setFromPoints(points.map((p) => new THREE.Vector3(...p)));
      const l = new THREE.Line(geo, tirets ? new THREE.LineDashedMaterial({ color: DESSIN, dashSize: 8, gapSize: 5, depthTest: false })
        : new THREE.LineBasicMaterial({ color: DESSIN, linewidth: 3, depthTest: false }));
      if (tirets) l.computeLineDistances();
      l.renderOrder = 12;
      g.add(l);
    };
    const c = construire(suite(), reglages(), sensVu());
    const troncons = c.troncons.map((q) => pointsCourbe({ noeuds: [q[0], q[q.length - 1]], troncons: [q] }));
    ligne(troncons.slice(0, -1).flatMap((x, i) => (i ? x.slice(1) : x)), false);
    ligne(troncons[troncons.length - 1], true);  // vers l'arrivée : en tirets
    const taille = Math.max(4, vue.distance / 250);
    const cube = (p, couleur, k = 1) => {
      const m = new THREE.Mesh(new THREE.BoxGeometry(taille * k, taille * k, taille * k),
                               new THREE.MeshBasicMaterial({ color: couleur, depthTest: false }));
      m.position.set(...p);
      m.renderOrder = 13;
      g.add(m);
    };
    dessin.pts.forEach((x, i) => cube(x.p, i === dessin.actif ? DESSIN : x.porteur ? COULEURS_ACCROCHE.goulotte : COULEURS_ACCROCHE.libre,
                                      x.courbe ? 1.25 : 1));
    for (const p of [dessin.de, dessin.vers]) cube(p, COULEURS_ACCROCHE.raccordement, 0.8);
    if (dessin.survol && dessin.prise === null && dessin.alignement === null) cube(dessin.survol.p, COULEURS_ACCROCHE[dessin.survol.type] || DESSIN, 0.6);
    if (dessin.arete) {  // arête visée pour l'alignement : un trait le long de sa direction, au point réglé (ou au bout)
      const p = posAlignement(), k = taille * 12;
      if (p) ligne([p.map((v, i) => v - dessin.arete.dir[i] * k), p.map((v, i) => v + dessin.arete.dir[i] * k)], true);
    }
    dessin.groupe = g;
    contenu.add(g);
    dessin.rappels.surChange?.(etatDessin());
  }

  /** État du dessin : points, porteurs et courbes, longueur dessinée (de raccordement à raccordement, courbes
   * comprises), plus petit rayon des courbes, point survolé, point choisi (celui que règlent Origine, Fin et Tab). */
  function etatDessin() {
    if (!dessin) return null;
    const fait = echantillonner(suite(false), reglages(false), sensVu()), vu = echantillonner(suite(), reglages(), sensVu());
    return { cle: dessin.cle, points: dessin.pts.map((x) => x.p), porteurs: dessin.pts.map((x) => x.porteur), bouts: { ...dessin.bouts },
             courbes: dessin.pts.map((x) => x.courbe), longueur: Math.round(fait.longueur), apercu: Math.round(vu.longueur),
             rayon: fait.rayon, trace: fait.points, survol: dessin.survol, actif: dessin.actif, regle: rangRegle(), alignement: dessin.alignement,
             arete: dessin.arete?.nom ?? null };
  }

  /** Point que règlent Origine, Fin et Tab : le point choisi, sinon le dernier (null : aucun point). */
  function rangRegle() {
    return dessin.actif ?? (dessin.pts.length ? dessin.pts.length - 1 : null);
  }

  /** Courbure du point réglé : `sens` +1 (Origine : plus courbe), -1 (Fin : vers le coin vif). */
  function courber(sens) {
    const i = dessin ? rangRegle() : null;
    if (i === null) return false;
    const x = dessin.pts[i], c = borner((x.courbe?.tension || (x.courbe?.aligne ? 1 : 0)) + sens * PAS_TENSION, x.courbe?.angle || 0);
    x.courbe = c.tension > 0 ? { ...c, ...(x.courbe?.aligne ? { aligne: x.courbe.aligne } : {}) } : null;  // coin vif : sans alignement
    dessin.actif = i;
    apercu();
    dessiner();
    return true;
  }

  /** Tangente du point réglé tournée de `sens` × 15° (Tab, Maj + Tab) ; un coin vif devient d'abord courbe ; un point
   * aligné sur une arête perd son alignement (la tangente redevient celle de la courbe). */
  function tournerTangente(sens) {
    const i = dessin ? rangRegle() : null;
    if (i === null) return false;
    const x = dessin.pts[i];
    x.courbe = borner(x.courbe?.tension || 1, (x.courbe?.angle || 0) + sens * PAS_ANGLE);
    dessin.actif = i;
    apercu();
    dessiner();
    return true;
  }

  /** Alignement tangentiel (« Kurvenverlauf tangential ausrichten » d'EPLAN) : le prochain clic sur l'arête d'un objet
   * (ou l'axe d'une goulotte, d'un chemin) aligne la courbe au point réglé. Rend le rang du point (null : aucun point). */
  function aligner() {
    const i = dessin ? rangRegle() : null;
    if (i === null) return null;
    dessin.alignement = i;
    dessin.actif = i;
    dessin.survol = null;
    toile.style.cursor = "cell";
    apercu();
    dessiner();
    return i;
  }

  /** Alignement d'un bout raccordé (`depart`, `arrivee`) : le prochain clic sur une arête l'aligne (EPLAN : le bout de
   * la courbe, puis l'arête). */
  function alignerBout(bout) {
    if (!dessin) return null;
    dessin.alignement = bout;
    dessin.survol = null;
    toile.style.cursor = "cell";
    apercu();
    dessiner();
    return bout;
  }

  /** Retire l'alignement du bout visé par l'alignement en cours (il suit de nouveau son raccordement) ; faux sinon. */
  function retirerAlignementBout() {
    if (!dessin || !["depart", "arrivee"].includes(dessin.alignement)) return false;
    const bout = dessin.alignement;
    dessin.bouts[bout] = null;
    annulerAlignement();
    dessin.rappels.surAligner?.({ bout, nom: null });
    return true;
  }

  /** Abandonne l'alignement en cours ; faux s'il n'y en avait pas. */
  function annulerAlignement() {
    if (!dessin || dessin.alignement === null) return false;
    dessin.alignement = null;
    dessin.arete = null;
    toile.style.cursor = "crosshair";
    apercu();
    dessiner();
    return true;
  }

  /** Arête sous la souris : l'axe d'un porteur (goulotte, chemin) près du curseur, sinon l'arête la plus proche du
   * point touché sur la face d'un objet (pavé de l'élément). { dir : vecteur unitaire, nom } ou null. */
  function areteSous(ev) {
    let mieux = null;
    const rayon = rayonSouris(ev);
    for (const x of donnees?.porteurs || []) {
      if (x.type === "plage" || x.type === "passage") continue;
      const q = new THREE.Vector3();
      rayon.ray.distanceSqToSegment(new THREE.Vector3(...x.de), new THREE.Vector3(...x.a), undefined, q);
      const d = ecart(q.toArray(), ev), u = new THREE.Vector3(...x.a).sub(new THREE.Vector3(...x.de));
      if (d <= SEUIL_ACCROCHE && u.lengthSq() > 1e-9 && (!mieux || d < mieux.d)) mieux = { d, dir: u.normalize().toArray(), nom: x.nom };
    }
    if (mieux) return mieux;
    const touches = rayon.intersectObjects([...objets.values(), ...[...objets.values()].map((m) => m.userData.modele).filter(Boolean)], true)
      .filter((t) => t.object.userData.element && t.object.userData.element.type !== "armoire");
    const t = touches.find((y) => !["porte", "plaque"].includes(y.object.userData.element.type)) || touches[0];
    if (!t) return null;
    const e = t.object.userData.element, mesh = objets.get(e.id) || t.object, prm = mesh.geometry?.parameters;
    if (!prm) return null;
    const demi = [prm.width / 2, prm.height / 2, prm.depth / 2], local = mesh.worldToLocal(t.point.clone()).toArray();
    const face = [0, 1, 2].reduce((k, j) => (Math.abs(local[j]) / demi[j] > Math.abs(local[k]) / demi[k] ? j : k), 0);
    const [a, b] = [0, 1, 2].filter((j) => j !== face);
    const axe = demi[b] - Math.abs(local[b]) <= demi[a] - Math.abs(local[a]) ? a : b;  // l'arête la plus proche
    const v = new THREE.Vector3(axe === 0 ? 1 : 0, axe === 1 ? 1 : 0, axe === 2 ? 1 : 0).transformDirection(mesh.matrixWorld);
    return { d: 0, dir: v.toArray(), nom: e.nom || e.type };
  }

  /** Direction d'alignement au point `i` (ou au bout `depart`, `arrivee`) : celle de l'arête, orientée dans le sens du
   * tracé (Maj : inversée). */
  function orienter(dir, i, inverse) {
    const n = suite(false), dernier = n.length - 1;
    const [a, b] = i === "depart" ? [n[0], n[1]] : i === "arrivee" ? [n[dernier - 1], n[dernier]] : [n[i], n[i + 2]];
    const ref = b.map((v, k) => v - a[k]);
    const s = (dir[0] * ref[0] + dir[1] * ref[1] + dir[2] * ref[2] < 0 ? -1 : 1) * (inverse ? -1 : 1);
    return dir.map((v) => Math.round(s * v * 10000) / 10000 + 0);
  }

  /** Mode « Dessiner le tracé » du fil `f` : `cle`, `de` et `vers` (ses raccordements), `sens` (leurs directions de
   * sortie), `points` et `porteurs` d'un tracé dessiné existant (à modifier). Rappels : `surChange(état)`, `surValider()`
   * (clic sur le raccordement d'arrivée), `surAligner(résultat)` (arête choisie ou non). */
  function dessinerTrace(f, rappels = {}) {
    finirDessin(false);
    dessin = { cle: f.cle, de: f.de, vers: f.vers, sens: f.sens || null,
               bouts: { depart: f.aligneDepart ?? null, arrivee: f.aligneArrivee ?? null },
               pts: (f.points || []).map((p, i) => ({ p: [...p], porteur: f.porteurs?.[i] ?? null, courbe: f.courbes?.[i] ?? null })),
               survol: null, prise: null, actif: null, alignement: null, arete: null, groupe: null, rappels };
    toile.style.cursor = "crosshair";
    apercu();
    dessiner();
    return etatDessin();
  }

  function finirDessin(redessiner = true) {
    if (!dessin) return;
    oterApercu();
    dessin = null;
    toile.style.cursor = "";
    if (redessiner) dessiner();
  }

  /** Retire le point choisi, sinon le dernier ; rend faux s'il n'y en avait aucun. */
  function retirerPoint() {
    if (!dessin || !dessin.pts.length) return false;
    dessin.pts.splice(dessin.actif ?? dessin.pts.length - 1, 1);
    dessin.actif = null;
    apercu();
    dessiner();
    return true;
  }

  /** Rang du point de passage sous la souris (null : aucun). */
  function pointSous(ev) {
    let rang = null, min = 9;
    dessin.pts.forEach((x, i) => { const d = ecart(x.p, ev); if (d < min) { min = d; rang = i; } });
    return rang;
  }

  /** Rang où insérer un point : le segment de l'aperçu le plus proche de la souris, à l'écran. */
  function segmentSous(ev) {
    const tous = suite(false);
    let rang = dessin.pts.length, min = Infinity;
    for (let i = 1; i < tous.length; i++) {
      const a = ecran(tous[i - 1]), b = ecran(tous[i]);
      const dx = b.x - a.x, dy = b.y - a.y, n = dx * dx + dy * dy;
      const t = n ? Math.max(0, Math.min(1, ((ev.clientX - a.x) * dx + (ev.clientY - a.y) * dy) / n)) : 0;
      const d = Math.hypot(a.x + t * dx - ev.clientX, a.y + t * dy - ev.clientY);
      if (d < min) { min = d; rang = i - 1; }
    }
    return rang;
  }

  /** Profondeur du plan d'un point libre : celle du point d'avant (le raccordement de départ pour le premier). */
  function zReference(rang = dessin.pts.length) {
    return (dessin.pts[rang - 1]?.p ?? dessin.de)[2];
  }

  /** Clic en mode dessin : supprimer (Alt), insérer sur un segment (Ctrl), choisir un point, valider (raccordement
   * d'arrivée), sinon ajouter un point à la fin. */
  function cliquerDessin(ev) {
    if (dessin.alignement !== null) {  // alignement tangentiel : l'arête cliquée, ou un raccordement (son bout)
      const i = dessin.alignement;
      const bout = [["depart", dessin.de], ["arrivee", dessin.vers]].find(([, p]) => ecart(p, ev) <= SEUIL_ACCROCHE)?.[0];
      if (bout) { alignerBout(bout); dessin.rappels.surChange?.(etatDessin()); return; }
      const a = areteSous(ev);
      if (!a) { dessin.rappels.surAligner?.(null); return; }
      if (i === "depart" || i === "arrivee") {
        dessin.bouts[i] = orienter(a.dir, i, ev.shiftKey);
        annulerAlignement();
        dessin.rappels.surAligner?.({ bout: i, nom: a.nom });
        return;
      }
      const x = dessin.pts[i];
      x.courbe = { tension: x.courbe?.tension || 1, angle: 0, aligne: orienter(a.dir, i, ev.shiftKey) };
      annulerAlignement();
      dessin.rappels.surAligner?.({ point: i, nom: a.nom });
      return;
    }
    const rang = pointSous(ev);
    if (ev.altKey) {
      if (rang !== null) { dessin.actif = rang; retirerPoint(); }
      return;
    }
    if (ev.ctrlKey || ev.metaKey) {
      const avant = segmentSous(ev);
      const x = accrocher(ev, zReference(avant));
      if (x) { dessin.pts.splice(avant, 0, { p: x.p, porteur: x.porteur, courbe: null }); dessin.actif = avant; }
    } else if (rang !== null) {
      dessin.actif = rang;
    } else {
      const x = accrocher(ev, zReference());
      if (!x) return;
      if (x.type === "raccordement" && Math.hypot(...x.p.map((v, i) => v - dessin.vers[i])) < 0.5) {
        dessin.rappels.surValider?.();
        return;
      }
      dessin.pts.push({ p: x.p, porteur: x.porteur, courbe: null });
      dessin.actif = null;
    }
    dessin.survol = null;
    apercu();
    dessiner();
  }

  // Orbite, panoramique, zoom ; un clic sans glisser sélectionne (en mode dessin : pose un point).
  let glisse = null;
  toile.addEventListener("contextmenu", (ev) => ev.preventDefault());
  toile.addEventListener("pointerdown", (ev) => {
    toile.setPointerCapture(ev.pointerId);
    if (dessin && dessin.alignement === null && ev.button === 0 && !ev.shiftKey && !ev.altKey && !ev.ctrlKey) {
      const rang = pointSous(ev);
      if (rang !== null) {  // un point de passage pris : on le glisse (pas d'orbite)
        dessin.prise = rang;
        dessin.actif = rang;
        return;
      }
    }
    glisse = { x: ev.clientX, y: ev.clientY, x0: ev.clientX, y0: ev.clientY, pan: ev.button === 2 || ev.shiftKey };
  });
  toile.addEventListener("pointermove", (ev) => {
    if (dessin && dessin.prise !== null) {
      const x = accrocher(ev, dessin.pts[dessin.prise].p[2]);
      if (x && x.type !== "raccordement") {
        dessin.pts[dessin.prise] = { ...dessin.pts[dessin.prise], p: x.p, porteur: x.porteur };
        apercu();
        dessiner();
      }
      return;
    }
    if (dessin && !glisse && dessin.alignement !== null) {
      dessin.arete = areteSous(ev);
      apercu();
      dessiner();
      return;
    }
    if (dessin && !glisse) {
      dessin.survol = accrocher(ev, zReference());
      apercu();
      dessiner();
      return;
    }
    if (!glisse) return;
    const dx = ev.clientX - glisse.x, dy = ev.clientY - glisse.y;
    glisse.x = ev.clientX; glisse.y = ev.clientY;
    if (glisse.pan) {
      const echelle = (2 * vue.distance * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2))) / (hote.clientHeight || 1);
      const droite = new THREE.Vector3().setFromMatrixColumn(camera.matrix, 0);
      const haut = new THREE.Vector3().setFromMatrixColumn(camera.matrix, 1);
      vue.cible.addScaledVector(droite, -dx * echelle).addScaledVector(haut, dy * echelle);
    } else {
      vue.azimut -= dx * 0.008;
      vue.elevation = Math.max(-1.5, Math.min(1.5, vue.elevation + dy * 0.008));
    }
    dessiner();
  });
  toile.addEventListener("pointerup", (ev) => {
    if (dessin && dessin.prise !== null) {
      dessin.prise = null;
      apercu();
      dessiner();
      return;
    }
    const g = glisse;
    glisse = null;
    if (!g || Math.hypot(ev.clientX - g.x0, ev.clientY - g.y0) > 4 || ev.button !== 0) return;
    if (dessin) { cliquerDessin(ev); return; }
    const rayon = rayonSouris(ev);
    // Un appareil devant (ou dans) la porte ou sur la plaque l'emporte sur la porte et la plaque qui le portent.
    const touches = rayon.intersectObjects([...objets.values()], false);
    const touche = touches.find((t) => !["porte", "plaque"].includes(t.object.userData.element.type)) || touches[0];
    const e = touche?.object.userData.element || null;
    selectionner(e ? e.cle || e.id : null);
    surSelection(e);
  });
  toile.addEventListener("wheel", (ev) => {
    ev.preventDefault();
    vue.distance = Math.max(50, Math.min(100000, vue.distance * (ev.deltaY < 0 ? 0.88 : 1 / 0.88)));
    dessiner();
  }, { passive: false });
  const observateur = new ResizeObserver(taille);
  observateur.observe(hote);
  taille();

  /** Surligne un fil routé (sa clé `de|vers`) ; null : aucun. */
  function selectionnerFil(cle) {
    filChoisi = cle && fils.has(cle) ? cle : null;
    couleurs();
    return filChoisi !== null;
  }

  /** Montre ou cache les dégagements de montage des appareils. */
  function montrerDegagements(oui) {
    degagementsVisibles = !!oui;
    for (const o of volumesDegagement) o.visible = degagementsVisibles;
    dessiner();
  }

  /** Montre ou cache les fils routés. */
  function montrerFils(oui) {
    filsVisibles = !!oui;
    couleurs();
  }

  return {
    afficher, porte, selectionner, selectionnerFil, montrerFils, montrerDegagements, recentrer, mode, dessinerTrace, finirDessin, retirerPoint,
    etatDessin, courber, tournerTangente, aligner, alignerBout, retirerAlignementBout, annulerAlignement,
    /** Reprend le fond du thème de l'éditeur (Affichage › Thème, ou thème du système changé). */
    teinter() { scene3.background = new THREE.Color(fondTheme()); couleursFils(); dessiner(); },
    get porteOuverte() { return porteVoulue !== 0; },
    /** État pour la vérification : éléments affichés, porte, sélection, caméra. */
    etat: () => ({ elements: objets.size, modeles: [...objets.values()].filter((m) => m.userData.modele).length, porte: porteAngle, choisi, fautifs: [...fautifs], distance: vue.distance,
                   fils: fils.size, filsVisibles, filChoisi, chemins: (donnees?.chemins || []).length,
                   passages: (donnees?.passages || []).length, plages: (donnees?.plages || []).length, usinages: nUsinages,
                   degagements: volumesDegagement.length / 2, degagementsVisibles,
                   dessin: etatDessin() }),
    detruire() {
      cancelAnimationFrame(animation);
      observateur.disconnect();
      finirDessin(false);
      vider();
      rendu.dispose?.();
      toile.remove();
    },
  };
}
