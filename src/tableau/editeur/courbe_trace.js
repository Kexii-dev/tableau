// Courbe d'un tracé dessiné (comme la courbe d'une connexion « frei verlegt » d'EPLAN Pro Panel : courbure réglée à
// chaque point de contrôle par [Home] et [End], pente de la tangente par [Tab] et [Maj] + [Tab]). Même calcul que
// `tableau/courbe_trace.py` côté serveur (comparé par les tests) : à chaque point de passage, `tension` (0 : coin vif ;
// 1 : courbe lisse de type Catmull-Rom ; 2 au plus) et `angle` (degrés, tangente tournée autour de la normale du plan
// du coude, ±90° au plus) ; chaque tronçon est une courbe de Bézier cubique dont les poignées suivent les tangentes,
// longues de tension × longueur du tronçon / 3. Alignement tangentiel (« Kurvenverlauf tangential ausrichten ») : un
// point qui porte `aligne` (direction d'une arête ou d'un axe d'objet) y a cette tangente. Départ tangent : le fil sort
// de chaque raccordement dans sa direction (`sens`, tension TENSION_RACCORDEMENT) ; sans direction, il part droit.
// Sans dépendance (module pur).

export const TENSION_MAX = 2;
export const ANGLE_MAX = 90;
export const PAS_TENSION = 0.25;
export const PAS_ANGLE = 15;
export const TENSION_RACCORDEMENT = 1;
const PAS_LONGUEUR = 200, PAS_COURBURE = 64;

const moins = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const plus = (a, b, k = 1) => [a[0] + k * b[0], a[1] + k * b[1], a[2] + k * b[2]];
const norme = (a) => Math.hypot(a[0], a[1], a[2]);
const vectoriel = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const unitaire = (a) => { const n = norme(a); return n < 1e-9 ? null : [a[0] / n, a[1] / n, a[2] / n]; };
const pareil = (a, b) => a[0] === b[0] && a[1] === b[1] && a[2] === b[2];
const arrondi = (v, k) => Math.round(v * 10 ** k) / 10 ** k;

function tourner(v, axe, angle) {
  const c = Math.cos(angle), s = Math.sin(angle), x = vectoriel(axe, v);
  const k = (axe[0] * v[0] + axe[1] * v[1] + axe[2] * v[2]) * (1 - c);
  return [0, 1, 2].map((i) => v[i] * c + x[i] * s + axe[i] * k);
}

/** Réglages d'un point ramenés à leurs bornes : { tension 0…2, angle −90…90 }. */
export function borner(tension, angle) {
  return { tension: arrondi(Math.min(TENSION_MAX, Math.max(0, +tension || 0)), 3),
           angle: arrondi(Math.min(ANGLE_MAX, Math.max(-ANGLE_MAX, +angle || 0)), 1) };
}

/** Tangente unitaire au point `p` (du point d'avant au point d'après, tournée de `angle` degrés). */
export function tangente(prec, p, suiv, angle = 0) {
  const t = unitaire(moins(suiv, prec)) || unitaire(moins(suiv, p)) || unitaire(moins(p, prec)) || [1, 0, 0];
  if (!angle) return t;
  const axe = unitaire(vectoriel(moins(p, prec), moins(suiv, p))) || unitaire(vectoriel([0, 0, 1], t)) || [0, 1, 0];
  return tourner(t, axe, (angle * Math.PI) / 180);
}

/** Tronçons de la courbe par les `noeuds` (raccordement, points, raccordement) ; `reglages[i]` : { tension, angle,
 * aligne } du point de passage i (null : coin vif) ; `sens` : [direction de sortie du départ, de l'arrivée] (null :
 * inconnue). Un tronçon droit a deux points, un tronçon courbe ses quatre points de Bézier. */
/** Directions de sortie des raccordements après l'alignement des bouts sur une arête (comme `sens_effectif` du serveur) :
 * `depart`, `arrivee` orientées dans le sens du tracé (null : celle du raccordement) ; à l'arrivée, l'opposée. */
export function sensEffectif(sens, depart = null, arrivee = null) {
  let [a, b] = sens || [null, null];
  if (depart) a = depart.map(Number);
  if (arrivee) b = arrivee.map((c) => -Number(c) + 0);
  return a || b ? [a ?? null, b ?? null] : null;
}

export function construire(noeuds, reglages = [], sens = null) {
  const n = noeuds.length, tensions = new Array(n).fill(0), angles = new Array(n).fill(0), tangentes = new Array(n).fill(null);
  const alignes = new Array(n).fill(null);
  for (let i = 1; i < n - 1; i++) {
    const r = reglages[i - 1];
    if (!r) continue;
    ({ tension: tensions[i], angle: angles[i] } = borner(r.tension, r.angle));
    const u = r.aligne ? unitaire(r.aligne.map(Number)) : null;
    if (u) { alignes[i] = u; tensions[i] = tensions[i] || 1; }
  }
  for (let i = 1; i < n - 1; i++) {
    if (alignes[i]) tangentes[i] = alignes[i];
    else if (tensions[i] > 0) tangentes[i] = tangente(noeuds[i - 1], noeuds[i], noeuds[i + 1], angles[i]);
  }
  if (sens && n >= 2) {  // aux raccordements : le fil sort dans la direction du point (et y entre à l'arrivée)
    for (const [i, v, signe] of [[0, sens[0], 1], [n - 1, sens[1], -1]]) {
      const u = v ? unitaire(v.map(Number)) : null;
      if (u) { tangentes[i] = u.map((c) => signe * c); tensions[i] = TENSION_RACCORDEMENT; }
    }
  }
  const troncons = [];
  for (let i = 0; i < n - 1; i++) {
    const a = noeuds[i], b = noeuds[i + 1];
    if (tensions[i] === 0 && tensions[i + 1] === 0) { troncons.push([a, b]); continue; }
    const l = norme(moins(b, a));
    troncons.push([a, tangentes[i] ? plus(a, tangentes[i], (tensions[i] * l) / 3) : a,
                   tangentes[i + 1] ? plus(b, tangentes[i + 1], (-tensions[i + 1] * l) / 3) : b, b]);
  }
  return { noeuds, troncons };
}

function bezier(q, t) {
  const u = 1 - t, k = [u * u * u, 3 * u * u * t, 3 * u * t * t, t * t * t];
  return [0, 1, 2].map((i) => k[0] * q[0][i] + k[1] * q[1][i] + k[2] * q[2][i] + k[3] * q[3][i]);
}

function derivees(q, t) {
  const u = 1 - t;
  const d1 = [0, 1, 2].map((i) => 3 * u * u * (q[1][i] - q[0][i]) + 6 * u * t * (q[2][i] - q[1][i]) + 3 * t * t * (q[3][i] - q[2][i]));
  const d2 = [0, 1, 2].map((i) => 6 * u * (q[2][i] - 2 * q[1][i] + q[0][i]) + 6 * t * (q[3][i] - 2 * q[2][i] + q[1][i]));
  return [d1, d2];
}

const pasAffichage = (q) => Math.max(8, Math.min(48, Math.ceil(norme(moins(q[3], q[0])) / 4)));

/** Polyligne qui dessine la courbe : tronçons droits tels quels, tronçons courbes échantillonnés. */
export function points(c) {
  const sortie = c.noeuds.length ? [c.noeuds[0]] : [];
  for (const q of c.troncons) {
    if (q.length === 2) { sortie.push(q[1]); continue; }
    const n = pasAffichage(q);
    for (let k = 1; k <= n; k++) sortie.push(bezier(q, k / n));
  }
  return sortie;
}

function longueurTroncon(q) {
  if (q.length === 2) return norme(moins(q[1], q[0]));
  let l = 0, avant = q[0];
  for (let k = 1; k <= PAS_LONGUEUR; k++) { const p = bezier(q, k / PAS_LONGUEUR); l += norme(moins(p, avant)); avant = p; }
  return l;
}

/** Longueur réelle de la courbe (mm). */
export function longueur(c) { return c.troncons.reduce((s, q) => s + longueurTroncon(q), 0); }

/** Plus petit rayon de courbure d'un tronçon courbe (mm ; null : droit). */
export function rayonMinimal(q) {
  if (q.length === 2) return null;
  let meilleur = Infinity;
  for (let k = 0; k <= PAS_COURBURE; k++) {
    const [d1, d2] = derivees(q, k / PAS_COURBURE), v = norme(d1);
    if (v < 1e-6) continue;
    const kappa = norme(vectoriel(d1, d2)) / v ** 3;
    if (kappa > 1e-12) meilleur = Math.min(meilleur, 1 / kappa);
  }
  return meilleur === Infinity ? null : meilleur;
}

/** Rayon minimal autour de chaque point courbe : { rang dans les nœuds (0 : raccordement de départ, 1 : premier
 * point, dernier rang : raccordement d'arrivée) → mm }. */
export function rayonsAuxPoints(c) {
  const sortie = {};
  for (let i = 0; i < c.noeuds.length; i++) {
    const rs = [i - 1, i].map((j) => c.troncons[j]).filter((q, k) => q && q.length === 4 && !pareil(q[k === 1 ? 1 : 2], c.noeuds[i]))
      .map(rayonMinimal).filter((r) => r !== null);
    if (rs.length) sortie[i] = Math.min(...rs);
  }
  return sortie;
}

/** Tout d'un coup, pour l'aperçu : polyligne, longueur, plus petit rayon (null : aucune courbe). */
export function echantillonner(noeuds, reglages = [], sens = null) {
  const c = construire(noeuds, reglages, sens);
  const rayons = Object.values(rayonsAuxPoints(c));
  return { points: points(c), longueur: longueur(c), rayon: rayons.length ? Math.min(...rayons) : null, courbe: c.troncons.some((q) => q.length === 4) };
}

/** Marge (mm) : un segment qui frôle un objet à moins de cette distance de sa surface ne le traverse pas. */
export const MARGE_COLLISION = 1;

/** Le segment u → v entre-t-il dans le pavé (mini, maxi) réduit de `marge` de chaque côté ? (méthode des tranches) */
export function traverse(u, v, mini, maxi, marge = MARGE_COLLISION) {
  let t0 = 0, t1 = 1;
  for (let k = 0; k < 3; k++) {
    const a = mini[k] + marge, b = maxi[k] - marge;
    if (a >= b) return false;
    const d = v[k] - u[k];
    if (Math.abs(d) < 1e-12) {
      if (!(a < u[k] && u[k] < b)) return false;
      continue;
    }
    let ta = (a - u[k]) / d, tb = (b - u[k]) / d;
    if (ta > tb) [ta, tb] = [tb, ta];
    t0 = Math.max(t0, ta); t1 = Math.min(t1, tb);
    if (t0 >= t1) return false;
  }
  return true;
}

/** Marge (mm) du pavé qui porte un raccordement du fil : la courbe qui sort de sa face peut en écorner le bord, ce
 * n'est pas une traversée (au plus le quart de sa plus petite dimension). */
export const MARGE_RACCORDEMENT = 5;

const porte = (p, mini, maxi, tolerance = 0.5) => [0, 1, 2].every((k) => mini[k] - tolerance <= p[k] && p[k] <= maxi[k] + tolerance);

/** Rangs des pavés [mini, maxi] que traverse la polyligne (courbe échantillonnée, du raccordement de départ à celui
 * d'arrivée), dans l'ordre du tracé : la vérification de collision d'EPLAN Pro Panel, pour un fil qui passe au travers
 * d'un appareil. Le pavé qui porte un bout du fil a la marge MARGE_RACCORDEMENT. */
export function collisions(pts, boites, marge = MARGE_COLLISION) {
  const marges = boites.map(([mini, maxi]) => (pts.length && (porte(pts[0], mini, maxi) || porte(pts[pts.length - 1], mini, maxi))
    ? Math.max(marge, Math.min(MARGE_RACCORDEMENT, Math.min(...[0, 1, 2].map((k) => maxi[k] - mini[k])) / 4)) : marge));
  const sortie = [];
  for (let j = 0; j + 1 < pts.length; j++) {
    boites.forEach(([mini, maxi], i) => { if (!sortie.includes(i) && traverse(pts[j], pts[j + 1], mini, maxi, marges[i])) sortie.push(i); });
  }
  return sortie;
}
