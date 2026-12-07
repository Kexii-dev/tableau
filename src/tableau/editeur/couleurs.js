// Contraste des couleurs tirées des données (teinte d'un fil, d'un conducteur, d'un câble) sur le fond du thème, clair
// ou sombre (docs/ui/guide-visuel.md, § 9 de la refonte) : les variables du thème sont vérifiées par test, une couleur
// venue des données ne l'est pas d'avance. `couleurLisible` garde la teinte et l'éclaircit sur un fond sombre (ou
// l'assombrit sur un fond clair) juste assez pour atteindre le contraste voulu (3:1, celui des éléments graphiques en
// WCAG 2.1 AA). Un fil noir reste noir sur le fond clair, et devient gris clair sur le fond sombre.

/** [r, g, b] (0 à 255) d'une couleur `#rgb` ou `#rrggbb` ; `null` sinon. */
export function rgb(couleur) {
  const m = /^#([0-9a-f]{3}|[0-9a-f]{6})$/i.exec(String(couleur || "").trim());
  if (!m) return null;
  const h = m[1].length === 3 ? [...m[1]].map((c) => c + c).join("") : m[1];
  return [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16));
}

/** Luminance relative (WCAG 2.1) d'une couleur `#rrggbb`. */
export function luminance(couleur) {
  const c = rgb(couleur);
  if (!c) return null;
  const [r, g, b] = c.map((v) => {
    const s = v / 255;
    return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

/** Rapport de contraste (1 à 21) de deux couleurs. */
export function contraste(a, b) {
  const la = luminance(a), lb = luminance(b);
  if (la === null || lb === null) return null;
  return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05);
}

const hexa = (c) => "#" + c.map((v) => Math.round(v).toString(16).padStart(2, "0")).join("");

/** La couleur, mêlée au blanc (fond sombre) ou au noir (fond clair) par pas de 5 % jusqu'au contraste `minimum` avec
 *  `fond` ; telle quelle si elle l'atteint déjà, ou si l'une des deux n'est pas une couleur `#rrggbb`. */
export function couleurLisible(couleur, fond, minimum = 3) {
  const c = rgb(couleur), f = luminance(fond);
  if (!c || f === null || contraste(couleur, fond) >= minimum) return couleur;
  // Fond sombre : on éclaircit ; fond clair : on assombrit (le côté où le contraste peut monter le plus haut).
  const cible = (f + 0.05) / 0.05 > 1.05 / (f + 0.05) ? [0, 0, 0] : [255, 255, 255];
  for (let t = 0.05; t <= 1.0001; t += 0.05) {
    const m = hexa(c.map((v, i) => v + (cible[i] - v) * t));
    if (contraste(m, fond) >= minimum) return m;
  }
  return hexa(cible);
}
