// Repères d'alignement et aimant des pages de schéma, pendant la pose et le déplacement d'un symbole (comme les
// lignes d'aide de l'accrochage d'EPLAN). Deux points de connexion alignés et face à face se relient seuls
// (autoconnexion, `tableau.schemas.autoconnexion.relier`) : un point décalé de 2,5 mm casse la liaison.
// Un point : { x, y, direction } (mm de la page, y vers le bas ; direction : haut, bas, gauche, droite, ou null pour
// un point sans sens : extrémité de ligne de liaison, potentiel, point de blindage).
// - `reperes` : pour chaque point qui bouge, le point de la page aligné le plus proche dans sa direction de sortie ;
//   `liaison` vrai s'il s'y reliera (règle de `relier` : face à face, aucun point horizontal ou vertical entre eux, et
//   aucun point de coupure posé entre les deux : `coupures`, positions { x, y } ou [x, y], comme `relier(points, coupures)`).
// - `aimanter` : la position (point d'insertion, ou décalage d'un déplacement) accrochée sur un alignement à moins de
//   `seuil` mm, sur la grille du serveur seulement ; sinon la position de la grille.
// Sans dépendance (module pur).

export const RAYON_AIMANT_SCHEMA = 6;  // px à l'écran
export const TOLERANCE_ALIGNEMENT = 0.1;  // mm : « aligné »
export const GRILLE_SERVEUR = 2.5;  // le serveur aligne toute position sur ce pas (`geometrie.aligner`)
const DISTINCT = 0.01;  // `autoconnexion.TOLERANCE` : deux points plus proches sont confondus
const TOLERANCE_COUPURE = 0.5;  // `autoconnexion.coupe` : un point de coupure à moins de 0,5 mm de la liaison la coupe
const VECTEURS = { droite: [1, 0], gauche: [-1, 0], bas: [0, 1], haut: [0, -1] };
export const OPPOSE = { droite: "gauche", gauche: "droite", bas: "haut", haut: "bas" };
const HORIZONTAL = ["gauche", "droite"];

const horizontale = (d) => HORIZONTAL.includes(d);
const surGrille = (v, pas = GRILLE_SERVEUR) => Math.abs(v / pas - Math.round(v / pas)) < 1e-6;
const arrondi = (v) => Math.round(v * 1e4) / 1e4;

/** Le point de `points` le plus proche devant `p` dans la direction `d` (même ligne ou même colonne, à
 *  TOLERANCE_ALIGNEMENT près), avec sa distance ; `filtre` écarte des points. null si aucun. */
function devant(p, d, points, filtre = () => true) {
  const [vx, vy] = VECTEURS[d];
  let mieux = null;
  for (const q of points) {
    if (q === p || !filtre(q)) continue;
    const travers = vx ? Math.abs(q.y - p.y) : Math.abs(q.x - p.x);
    if (travers >= TOLERANCE_ALIGNEMENT) continue;
    const loin = (q.x - p.x) * vx + (q.y - p.y) * vy;
    if (loin <= DISTINCT) continue;
    // Points confondus devant : celui qui regarde vers p d'abord (l'ordre de `relier`).
    const face = q.direction === OPPOSE[d];
    if (!mieux || loin < mieux.loin - 1e-9 || (Math.abs(loin - mieux.loin) <= 1e-9 && face && !mieux.face)) mieux = { q, loin, face };
  }
  return mieux;
}

const xy = (c) => (Array.isArray(c) ? c : [c.x, c.y]);

/** Un point de coupure est-il posé sur la liaison droite a–b, entre ses deux bouts (pas sur un bout) ? Même règle que
 *  `autoconnexion.coupe` (tolérance de 0,5 mm autour du tronçon). */
export function coupee(a, b, coupures = []) {
  const horiz = Math.abs(a.y - b.y) < DISTINCT;
  for (const c of coupures) {
    const [x, y] = xy(c);
    const dessus = horiz
      ? Math.abs(y - a.y) <= TOLERANCE_COUPURE && Math.min(a.x, b.x) - TOLERANCE_COUPURE <= x && x <= Math.max(a.x, b.x) + TOLERANCE_COUPURE
      : Math.abs(x - a.x) <= TOLERANCE_COUPURE && Math.min(a.y, b.y) - TOLERANCE_COUPURE <= y && y <= Math.max(a.y, b.y) + TOLERANCE_COUPURE;
    if (dessus && Math.hypot(x - a.x, y - a.y) > DISTINCT && Math.hypot(x - b.x, y - b.y) > DISTINCT) return true;
  }
  return false;
}

/** Partenaire d'autoconnexion de `p` (direction d) : le premier point « de même sens d'axe » devant lui (horizontal sur
 *  une ligne, vertical sur une colonne), s'il le regarde et qu'aucun point de `coupures` n'est posé entre eux ; null
 *  sinon (rien devant, un point qui bloque, ou une coupure). */
export function partenaire(p, tous, coupures = []) {
  if (!VECTEURS[p.direction]) return null;
  const axe = horizontale(p.direction);
  const premier = devant(p, p.direction, tous, (q) => !!VECTEURS[q.direction] && horizontale(q.direction) === axe);
  if (!premier || premier.q.direction !== OPPOSE[p.direction]) return null;
  return coupee(p, premier.q, coupures) ? null : premier.q;
}

/** Repères des points `mobiles` (positions absolues) vers les points `fixes` de la page : [{ de, a, liaison, mobile,
 *  cible }] (`de`, `a` : [x, y]). Un point sans direction cherche dans les quatre. `coupures` : points de coupure de la
 *  page (aux positions où ils seront) ; une liaison coupée n'est qu'un alignement (pas vert). */
export function reperes(mobiles, fixes, coupures = []) {
  const tous = [...fixes, ...mobiles];
  const out = [];
  for (const m of mobiles) {
    for (const d of VECTEURS[m.direction] ? [m.direction] : Object.keys(VECTEURS)) {
      const lie = VECTEURS[m.direction] ? partenaire(m, tous, coupures) : null;
      if (lie && !mobiles.includes(lie)) { out.push({ de: [m.x, m.y], a: [lie.x, lie.y], liaison: true, mobile: m, cible: lie }); continue; }
      const proche = devant(m, d, fixes);
      if (proche) out.push({ de: [m.x, m.y], a: [proche.q.x, proche.q.y], liaison: false, mobile: m, cible: proche.q });
    }
  }
  return out;
}

/** Position accrochée : `brut` [x, y] (position non arrondie : point d'insertion, ou décalage d'un déplacement),
 *  `grille` [x, y] (la même arrondie à la grille de l'éditeur), `relatifs` : les points qui bougent, relatifs à cette
 *  position. Sur chaque axe, l'alignement le plus proche à moins de `seuil` mm d'un point de la page qui lui fait face
 *  (direction opposée, devant lui) l'emporte sur la grille, s'il tombe sur la grille du serveur.
 *  { x, y, accroche: { x, y } }. */
export function aimanter(relatifs, fixes, brut, grille, seuil) {
  const res = { x: grille[0], y: grille[1], accroche: { x: false, y: false } };
  if (!(seuil > 0)) return res;
  for (const axe of ["x", "y"]) {
    const i = axe === "x" ? 0 : 1;
    let mieux = null;
    for (const m of relatifs) {
      if (!VECTEURS[m.direction]) continue;
      // Aligner sur x (même colonne) sert un point vertical ; sur y (même ligne), un point horizontal.
      if (horizontale(m.direction) !== (axe === "y")) continue;
      const [vx, vy] = VECTEURS[m.direction];
      for (const f of fixes) {
        if (f.direction !== OPPOSE[m.direction]) continue;
        const v = (axe === "x" ? f.x - m.x : f.y - m.y);
        const ecart = Math.abs(v - brut[i]);
        if (ecart > seuil || !surGrille(v)) continue;
        const px = grille[0] + m.x, py = grille[1] + m.y;  // le point, à la position de la grille
        if ((f.x - px) * vx + (f.y - py) * vy <= DISTINCT) continue;  // derrière lui
        if (!mieux || ecart < mieux.ecart) mieux = { ecart, v };
      }
    }
    if (mieux) { res[axe] = arrondi(mieux.v); res.accroche[axe] = true; }
  }
  return res;
}

/** Les points relatifs `relatifs` placés en (x, y). */
export function placer(relatifs, x, y) {
  return relatifs.map((p) => ({ ...p, x: arrondi(p.x + x), y: arrondi(p.y + y) }));
}
