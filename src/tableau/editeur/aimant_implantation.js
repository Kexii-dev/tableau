// Aimant et repères d'alignement de l'implantation (comme l'accrochage, « Fangen », et la pose sur une surface de
// montage d'EPLAN Pro Panel). En mm réels, y vers le bas ; un rectangle : { id, type, x, y, l, h }.
// - `aimanter` : la boîte qui bouge (ou l'objet à poser) s'accroche par ses bords et son centre aux bords et aux
//   milieux des voisins (armoire, plaque, profilés, appareils) dans un rayon donné ; chaque accrochage rend son repère
//   (ligne pointillée de l'éditeur).
// - `ecarts` : cotes d'écart au voisin le plus proche, ou au bord intérieur de la surface qui contient la boîte.
// - `longueurLibre`, `surfaceSous`, `armoireSous`, `positionCentree` : même calcul que `tableau.db.depot_implantation`
//   (`longueur_libre`, `surface_sous`, `armoire_sous`, `position_centree`), comparé par les tests.
// Sans dépendance (module pur).

export const RAYON_AIMANT = 8;  // px à l'écran
export const PROFILES = ["rail", "goulotte"];
export const PROFIL_DEFAUT = { rail: 35, goulotte: 40, chemin: 6 };
const TOLERANCE = 0.05;
const mm = (v) => Math.round(v * 10) / 10;

const contient = (o, x, y) => o.x - TOLERANCE <= x && x <= o.x + o.l + TOLERANCE && o.y - TOLERANCE <= y && y <= o.y + o.h + TOLERANCE;
const plusPetit = (liste) => liste.reduce((m, o) => (!m || o.l * o.h < m.l * m.h ? o : m), null);

/** Armoire qui contient le point (la plus petite, si elles s'emboîtent). */
export function armoireSous(rects, x, y) {
  return plusPetit(rects.filter((o) => o.type === "armoire" && contient(o, x, y)));
}

/** Surface de montage sous le point : la plaque qui le contient, sinon l'armoire, sinon la porte. */
export function surfaceSous(rects, x, y) {
  for (const type of ["plaque", "armoire", "porte"]) {
    const o = plusPetit(rects.filter((r) => r.type === type && contient(r, x, y)));
    if (o) return o;
  }
  return null;
}

/** Coin haut gauche d'un rectangle `l` × `h` centré dans `c`. */
export function positionCentree(c, l, h) { return [mm(c.x + (c.l - l) / 2), mm(c.y + (c.h - h) / 2)]; }

/** Longueur proposée d'un profilé posé depuis (x, y) (coin haut gauche), de largeur de profil `profil` : jusqu'au
 *  premier rail ou goulotte dont il croise la bande, devant lui, sinon au bord opposé de la surface sous son début.
 *  { longueur, butee } ou null. */
export function longueurLibre(rects, x, y, vertical = false, profil = 0, sauf = null) {
  const [debut, travers] = vertical ? [y, x] : [x, y];
  const fins = [];
  for (const o of rects) {
    if (o.id === sauf || !PROFILES.includes(o.type)) continue;
    const [oDebut, oTravers, oLarge] = vertical ? [o.y, o.x, o.l] : [o.x, o.y, o.h];
    const croise = Math.min(travers + Math.max(profil, 0), oTravers + oLarge) - Math.max(travers, oTravers);
    if (croise > TOLERANCE && oDebut > debut + TOLERANCE) fins.push([oDebut, o]);
  }
  const s = surfaceSous(rects, x, y);
  if (s) {
    const bord = vertical ? s.y + s.h : s.x + s.l;
    if (bord > debut + TOLERANCE) fins.push([bord, s]);
  }
  if (!fins.length) return null;
  const [fin, butee] = fins.reduce((m, f) => (f[0] < m[0] ? f : m));
  return { longueur: mm(fin - debut), butee };
}

/** Profilé parallèle qui précède un profilé posé en (x, y) : au-dessus (horizontal) ou à gauche (vertical), sur sa
 *  longueur ; { ecart, precedent } (écart entre bords) ou null. */
export function profilPrecedent(rects, x, y, vertical, longueur) {
  let mieux = null;
  for (const o of rects) {
    if (!PROFILES.includes(o.type) && o.type !== "chemin") continue;
    if ((o.h > o.l) !== vertical) continue;  // parallèle
    const [debut, fin, oDebut, oFin, bord, oBord] = vertical
      ? [y, y + longueur, o.y, o.y + o.h, x, o.x + o.l] : [x, x + longueur, o.x, o.x + o.l, y, o.y + o.h];
    if (Math.min(fin, oFin) - Math.max(debut, oDebut) <= TOLERANCE || oBord > bord + TOLERANCE) continue;
    const ecart = mm(bord - oBord);
    if (!mieux || ecart < mieux.ecart) mieux = { ecart, precedent: o };
  }
  return mieux;
}

/** Lignes d'accrochage des voisins : bords (et bouts) et milieux, en x et en y. */
export function lignes(voisins) {
  const x = [], y = [];
  for (const r of voisins) {
    x.push({ v: r.x, r, genre: "bord" }, { v: r.x + r.l / 2, r, genre: "milieu" }, { v: r.x + r.l, r, genre: "bord" });
    y.push({ v: r.y, r, genre: "bord" }, { v: r.y + r.h / 2, r, genre: "milieu" }, { v: r.y + r.h, r, genre: "bord" });
  }
  return { x, y };
}

const POINTS = ["debut", "milieu", "fin"];

/** La boîte { x, y, l, h } accrochée aux voisins dans `seuil` mm : par ses bords et son centre (`points.x`,
 *  `points.y` : parmi debut, milieu, fin). Rend { x, y, accroche: { x, y } (vrai si accroché sur l'axe), guides :
 *  [{ axe, v, de, a }] } (repères : ligne verticale en x = v de y = de à y = a, ou horizontale). À seuil égal, un
 *  bord l'emporte sur un milieu. */
export function aimanter(boite, voisins, seuil, points = {}) {
  const L = lignes(voisins);
  const res = { x: boite.x, y: boite.y, accroche: { x: false, y: false }, guides: [] };
  for (const axe of ["x", "y"]) {
    const taille = axe === "x" ? boite.l : boite.h;
    const pos = boite[axe];
    let mieux = null;
    for (const p of points[axe] || POINTS) {
      const decal = p === "debut" ? 0 : p === "milieu" ? taille / 2 : taille;
      for (const c of L[axe]) {
        const d = Math.abs(pos + decal - c.v);
        const score = d + (c.genre === "milieu" || p === "milieu" ? 1e-3 : 0);
        if (d <= seuil && (!mieux || score < mieux.score - 1e-9)) mieux = { score, v: c.v, decal };
      }
    }
    if (!mieux) continue;
    res[axe] = mm(mieux.v - mieux.decal);
    res.accroche[axe] = true;
    // Repère : chaque voisin aligné sur la ligne retenue (mêmes bords ou milieux), d'un bout à l'autre.
    const b = { ...boite, [axe]: res[axe] };
    const travers = axe === "x" ? ["y", "h"] : ["x", "l"];
    const alignes = L[axe].filter((c) => Math.abs(c.v - mieux.v) < TOLERANCE);
    let de = b[travers[0]], a = b[travers[0]] + b[travers[1]];
    for (const c of alignes) { de = Math.min(de, c.r[travers[0]]); a = Math.max(a, c.r[travers[0]] + c.r[travers[1]]); }
    res.guides.push({ axe, v: mieux.v, de, a });
  }
  return res;
}

/** Cotes d'écart de la boîte : horizontale au voisin le plus proche à gauche ou à droite (qui partage sa bande), ou
 *  au bord intérieur de la surface qui la contient ; verticale de même en haut ou en bas. [{ axe, de, a, en, v }] :
 *  cote de `de` à `a` sur l'axe, placée à `en` sur l'autre axe, de valeur `v`. */
export function ecarts(boite, voisins) {
  const cotes = [];
  const dedans = (c) => c.x <= boite.x + TOLERANCE && c.y <= boite.y + TOLERANCE && c.x + c.l >= boite.x + boite.l - TOLERANCE
    && c.y + c.h >= boite.y + boite.h - TOLERANCE;
  for (const axe of ["x", "y"]) {
    const [p, t, pt, tt] = axe === "x" ? ["x", "l", "y", "h"] : ["y", "h", "x", "l"];
    const debut = boite[p], fin = boite[p] + boite[t];
    let mieux = null;
    const garder = (de, a, en) => { const v = mm(a - de); if (v >= -TOLERANCE && (!mieux || v < mieux.v)) mieux = { axe, de, a, en, v: Math.max(0, v) }; };
    for (const r of voisins) {
      if (dedans(r)) {  // surface qui contient la boîte : écart à ses bords intérieurs
        const en = boite[pt] + boite[tt] / 2;
        garder(r[p], debut, en);
        garder(fin, r[p] + r[t], en);
        continue;
      }
      const bande = Math.min(boite[pt] + boite[tt], r[pt] + r[tt]) - Math.max(boite[pt], r[pt]);
      if (bande <= TOLERANCE) continue;
      const en = Math.max(boite[pt], r[pt]) + bande / 2;
      if (r[p] + r[t] <= debut + TOLERANCE) garder(r[p] + r[t], debut, en);
      else if (r[p] >= fin - TOLERANCE) garder(fin, r[p], en);
    }
    if (mieux) cotes.push(mieux);
  }
  return cotes;
}
