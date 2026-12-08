// Recherche du centre d'insertion avec opérateurs, comme le champ « Suchen » de l'Einfügezentrum d'EPLAN :
// - espace : ET (tous les termes) ;
// - `|` : OU entre groupes de termes (`relais 24 | contacteur` : « relais » et « 24 », ou « contacteur ») ;
// - `-terme` : NON (le texte ne contient pas le terme) ;
// - `*` et `?` : jokers (n'importe quelle suite de caractères, un seul caractère) ;
// - "texte entre guillemets" : terme exact (mot entier, espaces compris) ;
// - casse et accents ignorés (« Bobine » trouve « bobiné »).
// Un terme sans joker est cherché n'importe où dans le texte (sous-chaîne). Sans dépendance (module pur).

/** Texte comparable : minuscules, sans accents. */
export function normaliser(texte) {
  return String(texte ?? "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
}

const echapper = (s) => s.replace(/[.+^${}()[\]\\]/g, "\\$&");

/** Termes d'un groupe : mots séparés par des espaces, ou textes entre guillemets ; `-` devant : négation. */
function termes(groupe) {
  const sortie = [];
  const re = /(-?)(?:"([^"]*)"?|(\S+))/g;
  let m;
  while ((m = re.exec(groupe)) !== null) {
    const exact = m[2] !== undefined;
    const brut = normaliser(exact ? m[2] : m[3]);
    if (!brut || brut === "-") continue;
    let motif = echapper(brut).replace(/\*/g, ".*").replace(/\?/g, ".");
    if (exact) motif = `(?:^|[^\\p{L}\\p{N}])${motif}(?:$|[^\\p{L}\\p{N}])`;
    sortie.push({ non: m[1] === "-", re: new RegExp(motif, "u") });
  }
  return sortie;
}

/** Découpe sur `|` hors des guillemets. */
function groupes(texte) {
  const sortie = [];
  let courant = "", guillemets = false;
  for (const c of texte) {
    if (c === '"') guillemets = !guillemets;
    if (c === "|" && !guillemets) { sortie.push(courant); courant = ""; } else courant += c;
  }
  sortie.push(courant);
  return sortie;
}

/** Prédicat de la recherche `texte` : (chaîne) → vrai si elle convient. Recherche vide : tout convient. */
export function compilerRecherche(texte) {
  const alternatives = groupes(String(texte ?? "")).map(termes).filter((g) => g.length);
  if (!alternatives.length) return () => true;
  return (chaine) => {
    const n = normaliser(chaine);
    return alternatives.some((g) => g.every((x) => x.re.test(n) !== x.non));
  };
}
