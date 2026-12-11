// Règles de la fiche de l'atelier d'articles sans DOM ni three.js (testées sous node, tests/test_atelier_saisie.py) :
// désignation proposée par un gabarit selon ses paramètres (type, tension, filetage, profil de rail), reprise sans
// écraser ce que l'utilisateur a tapé ; saisie faite pendant un enregistrement, gardée quand la fiche se relit.

/** Désignations proposées pour un article dessiné, par gabarit (dans les trois langues du profil de démonstration). */
export const DESIGNATIONS = {
  borne: { fr: "Borne de passage", de: "Durchgangsklemme", en: "Feed-through terminal block" },
  modulaire: { fr: "Disjoncteur modulaire", de: "Leitungsschutzschalter", en: "Miniature circuit breaker" },
  boitier: { fr: "Appareil en boîtier", de: "Betriebsmittel im Gehäuse", en: "Housed device" },
  alimentation: { fr: "Alimentation 24 V DC", de: "Stromversorgung 24 V DC", en: "Power supply 24 V DC" },
  bouton: { fr: "Bouton-poussoir Ø 22", de: "Drucktaster Ø 22", en: "Push button Ø 22" },
  presse_etoupe: { fr: "Presse-étoupe", de: "Kabelverschraubung", en: "Cable gland" },
  rail: { fr: "Rail DIN 35", de: "Tragschiene 35", en: "DIN rail 35" },
  goulotte: { fr: "Goulotte à fentes", de: "Verdrahtungskanal", en: "Slotted wire duct" },
  profil: { fr: "Appareil modulaire", de: "Reiheneinbaugerät", en: "Modular device" },
};

/** Gabarits dont le paramètre `type` change l'appareil : sa désignation suit le type choisi. */
export const DESIGNATIONS_TYPE = {
  modulaire: {
    disjoncteur: DESIGNATIONS.modulaire,
    differentiel: { fr: "Interrupteur différentiel", de: "Fehlerstrom-Schutzschalter", en: "Residual current device" },
    interrupteur: { fr: "Interrupteur modulaire", de: "Lasttrennschalter", en: "Modular switch disconnector" },
    contacteur: { fr: "Contacteur modulaire", de: "Installationsschütz", en: "Modular contactor" },
    bloc: { fr: "Bloc de contacts auxiliaires", de: "Hilfsschalterblock", en: "Auxiliary contact block" },
  },
  bouton: {
    poussoir: DESIGNATIONS.bouton,
    voyant: { fr: "Voyant lumineux Ø 22", de: "Leuchtmelder Ø 22", en: "Pilot light Ø 22" },
    arret_urgence: { fr: "Arrêt d'urgence Ø 22", de: "Not-Halt-Taster Ø 22", en: "Emergency stop Ø 22" },
  },
};

const RAILS = {
  "35x7.5": { fr: "Rail DIN 35 × 7,5", de: "Tragschiene 35 × 7,5", en: "DIN rail 35 × 7.5" },
  "35x15": { fr: "Rail DIN 35 × 15", de: "Tragschiene 35 × 15", en: "DIN rail 35 × 15" },
  "15x5.5": { fr: "Rail DIN 15 × 5,5", de: "Tragschiene 15 × 5,5", en: "DIN rail 15 × 5.5" },
};

/** Nombre écrit dans la langue (virgule décimale en fr et de). */
function nombre(v, langue) {
  const x = Math.round(Number(v) * 100) / 100;
  const s = String(x);
  return langue === "en" ? s : s.replace(".", ",");
}

const parLangue = (f) => Object.fromEntries(["fr", "de", "en"].map((l) => [l, f(l)]));

/** Désignation que propose le gabarit `gabarit` avec ces `parametres` (fr, de, en), ou null (sans gabarit). */
export function designationProposee(gabarit, parametres = {}) {
  if (!gabarit || !DESIGNATIONS[gabarit]) return null;
  const p = parametres || {};
  const parType = DESIGNATIONS_TYPE[gabarit]?.[p.type];
  if (parType) return { ...parType };
  if (gabarit === "alimentation" && Number.isFinite(Number(p.tension)) && p.tension !== null && p.tension !== "") {
    const t = parLangue((l) => nombre(p.tension, l));
    return { fr: `Alimentation ${t.fr} V DC`, de: `Stromversorgung ${t.de} V DC`, en: `Power supply ${t.en} V DC` };
  }
  if (gabarit === "presse_etoupe" && p.filetage) {
    return parLangue((l) => `${DESIGNATIONS.presse_etoupe[l]} M${p.filetage}`);
  }
  if (gabarit === "rail" && RAILS[p.profil]) return { ...RAILS[p.profil] };
  return { ...DESIGNATIONS[gabarit] };
}

/** Désignation après un changement de gabarit ou de paramètre : chaque langue vide, ou encore égale à ce que
 *  proposait le gabarit (`ancienne`), prend la nouvelle proposition ; une langue tapée par l'utilisateur reste. */
export function reproposerDesignation(designation, ancienne, nouvelle) {
  const r = { ...(designation || {}) };
  if (!nouvelle) return r;
  for (const l of new Set([...Object.keys(r), ...Object.keys(nouvelle)])) {
    const v = String(r[l] ?? "").trim();
    if (!v || (ancienne && v === String(ancienne[l] ?? "").trim())) {
      if (l in nouvelle) r[l] = nouvelle[l];
      else if (v) r[l] = "";
    }
  }
  return r;
}

/** Empreinte de la saisie d'une fiche (`article`, `rac` : points de raccordement, `dessin`, `profil` : profil dessiné). */
export function empreinteSaisie(etat) {
  return JSON.stringify([etat.article, etat.rac, etat.dessin?.gabarit ?? null, etat.dessin?.parametres ?? null, etat.profil ?? null]);
}

/** Après un enregistrement, la fiche se relit du serveur (`relue`). Ce que l'utilisateur a saisi pendant l'aller-retour
 *  ne se perd pas : si la saisie locale (`locale`, les objets que la fiche modifie encore) n'a plus l'empreinte
 *  `envoyee` (prise à l'envoi), elle reste, avec ses choix manuels, au lieu de la fiche relue. → `{ etat, gardee }`. */
export function saisieApresEnregistrement(envoyee, locale, relue) {
  if (empreinteSaisie(locale) === envoyee) return { etat: relue, gardee: false };
  return { etat: { ...locale, manuel: new Set([...(relue.manuel || []), ...(locale.manuel || [])]) }, gardee: true };
}
