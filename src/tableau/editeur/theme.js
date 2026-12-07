// Thème choisi (Affichage › Thème : clair, sombre ou système), posé avant le premier rendu pour éviter un éclair
// de la mauvaise couleur. Script classique (pas un module) chargé dans <head> ; editeur.js le change ensuite.
// Stockage indisponible ou valeur inconnue : thème du système.
(function () {
  let theme = null;
  try { theme = localStorage.getItem("tableau.theme"); } catch { /* stockage indisponible */ }
  if (theme === "clair" || theme === "sombre") document.documentElement.dataset.theme = theme;
})();
