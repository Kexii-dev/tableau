// Éditeur de symboles (Outils › Éditeur de symboles), comme l'éditeur de symboles d'EPLAN : ouvrir un symbole de la
// bibliothèque du profil ou en créer un, le DESSINER sur sa grille (ligne, rectangle, cercle, arc, polyligne, texte),
// sélectionner, déplacer, supprimer, annuler et rétablir, poser ses points de connexion (ports : nom, direction, point
// logique de la définition), saisir ses propriétés (code, définition, noms fr/de/en, référence IEC 60617, variantes,
// grille, cadre), puis l'enregistrer dans bibliotheque/symboles/editeur.yaml du profil : la bibliothèque est rechargée,
// le symbole se pose aussitôt. Un symbole d'un autre fichier n'est jamais réécrit : celui de l'éditeur le remplace.
// Le serveur lit et écrit le SVG (tableau.bibliotheque.dessin_symbole) : ici, seulement des formes en mm.
// Règles de docs/ui/refonte-interface.md : barre de menus, barre d'outils, menus contextuels et clavier lisent un seul
// registre (ACTIONS) ; les menus sont ceux de l'éditeur (ctx.ouvrirMenu). Textes en fr, de, en (TEXTES ci-dessous).

const TEXTES = {
  fr: {
    titre: "Éditeur de symboles", profil: "Profil {p}", ecrit_dans: "écrit dans {f}", lecture_seule: "Lecture seule : {r}",
    refus_lecture: "Éditeur en lecture seule", menus: "Menus de l'éditeur de symboles", outils: "Outils de dessin",
    m_symbole: "Symbole", m_edition: "Édition", m_affichage: "Affichage", m_insertion: "Insertion", m_aide: "Aide",
    a_nouveau: "Nouveau symbole", a_copier_sous: "Copier le symbole sous un nouveau code", a_enregistrer: "Enregistrer dans le profil",
    a_verifier: "Vérifier", a_supprimer_symbole: "Supprimer le symbole…", a_original: "Revenir à l'original…", a_fermer: "Fermer",
    a_annuler: "Annuler", a_retablir: "Rétablir", a_copier: "Copier", a_coller: "Coller", a_dupliquer: "Dupliquer",
    a_supprimer: "Supprimer", a_tout: "Tout sélectionner", a_premier_plan: "Mettre au premier plan", a_arriere_plan: "Mettre à l'arrière-plan",
    a_zoom_plus: "Zoom avant", a_zoom_moins: "Zoom arrière", a_ajuster: "Ajuster à la fenêtre", a_grille: "Grille",
    a_cadre_auto: "Cadre automatique", a_selection: "Sélection", a_ligne: "Ligne", a_rectangle: "Rectangle", a_cercle: "Cercle",
    a_arc: "Arc de cercle", a_polyligne: "Polyligne", a_texte: "Texte", a_port: "Point de connexion (port)", a_guide: "Guide d'utilisation",
    a_proprietes: "Propriétés", a_renommer: "Renommer le port", a_inserer: "Insérer", a_ouvrir: "Ouvrir",
    r_indisponible: "Indisponible ici", r_rien: "Rien de sélectionné", r_pas_editeur: "Ce symbole n'est pas dans symboles/editeur.yaml",
    touche_ctrl: "Ctrl", touche_suppr: "Suppr", touche_echap: "Échap", touche_maj: "Maj",
    chercher: "Chercher un symbole (code, nom)", bibliotheque: "Bibliothèque de symboles", aucun_symbole: "Aucun symbole trouvé.",
    badge_editeur: "éditeur", badge_surcharge: "remplacé", badge_base: "base",
    origine_nouveau: "Nouveau symbole : il s'écrira dans {f}.", origine_editeur: "Défini dans {f}.",
    origine_fichier: "Défini dans {f} (jamais réécrit) : l'enregistrer l'écrit dans symboles/editeur.yaml, qui l'emporte.",
    origine_surcharge: "Dans symboles/editeur.yaml ; remplace le symbole de {f}.", origine_base: "Lu dans la base : le profil n'a pas de dossier lisible.",
    s_selection: "Sélection", s_symbole: "Symbole", s_ports: "Points de connexion", s_controle: "Contrôle",
    rien: "Rien de sélectionné. Cliquer une forme ou un port, ou choisir un outil de dessin.", n_objets: "{n} objets sélectionnés",
    f_ligne: "Ligne", f_rectangle: "Rectangle", f_cercle: "Cercle", f_arc: "Arc de cercle", f_polyligne: "Polyligne", f_texte: "Texte",
    f_brut: "Élément gardé tel quel", f_port: "Port {n}", brut_aide: "Élément que l'éditeur ne redessine pas (groupe, tracé libre, transformation) : il se déplace et se supprime, mais ne se modifie pas.",
    largeur: "Largeur", hauteur: "Hauteur", rayon: "Rayon", angle_debut: "Début (°)", angle_fin: "Fin (°)", centre_x: "Centre x", centre_y: "Centre y",
    ferme: "Contour fermé", plein: "Plein", trait: "Trait", t_continu: "continu", t_tirete: "tireté", t_pointille: "pointillé", t_mixte: "mixte", t_autre: "autre ({v})",
    texte: "Texte", taille: "Hauteur du texte", ancre: "Alignement", an_start: "à gauche", an_middle: "centré", an_end: "à droite",
    nom_port: "Nom", direction: "Direction", point: "Point logique", d_haut: "haut", d_bas: "bas", d_gauche: "gauche", d_droite: "droite",
    point_inconnu: "{p} (absent de la définition)", aucun_port: "Aucun port : outil « Point de connexion » (P), puis un clic sur la grille.",
    code: "Code", code_aide: "Lettres minuscules, chiffres, tirets ; il nomme le symbole dans la bibliothèque.", definition: "Définition de fonction",
    nom_langue: "Nom ({l})", ref_iec: "Réf. IEC 60617", ref_aide: "Numéro seulement (S00305…) : le dessin normatif n'est pas reproduit.",
    representation: "Représentation", rep_multipolaire: "multipolaire", rep_unifilaire: "unifilaire", rep_vue_ensemble: "vue d'ensemble",
    grille: "Grille", variantes: "Variantes admises", variantes_aide: "A à D : tourné de 0, 90, 180, 270° ; E à H : les mêmes en miroir. Sans aucun miroir coché, ceux des variantes cochées sont repris (règle de la bibliothèque).",
    cadre: "Cadre du symbole", cadre_auto: "Automatique (dessin et ports, sur la grille)", cadre_ajuster: "Ajuster au dessin",
    verifier: "Vérifier", enregistrer: "Enregistrer dans le profil", valide: "Symbole valide.", erreurs: "{n} erreur(s)", avertissements: "{n} avertissement(s)", yaml: "YAML écrit",
    ecrit: "Symbole {c} écrit dans {f} ; bibliothèque rechargée : il se pose tout de suite.",
    ecrit_surcharge: "Symbole {c} écrit dans {f} ; bibliothèque rechargée : il remplace l'original.",
    remplacer: "Remplacer", confirmer: "Confirmer", abandonner: "Abandonner", q_abandonner: "Le symbole {c} a des modifications non enregistrées. Les abandonner ?",
    q_supprimer: "Supprimer le symbole {c} de {f} ?", q_original: "Retirer {c} de symboles/editeur.yaml ? Le symbole de {f} reprend effet.",
    fait_supprime: "Symbole {c} supprimé ; bibliothèque rechargée.", fait_original: "Symbole {c} : l'original reprend effet.",
    sans_code: "Saisir le code du symbole avant d'enregistrer.", sans_nom: "(sans code)", copie: "Copie de {c} : saisir un nouveau code, puis enregistrer.",
    e_coord: "X {x} · Y {y} mm", e_grille: "Grille {g} mm", e_pas: "Accrochage", pas_libre: "libre", e_zoom: "Zoom {z} %", e_sel: "{n} sélectionné(s)",
    e_modifie: "Modifié", e_enregistre: "Enregistré", e_nouveau: "Non enregistré", origine: "Point d'insertion (0 ; 0)",
    aide_selection: "Clic : sélectionner · Maj + clic : ajouter · glisser : déplacer ou encadrer · flèches : déplacer d'un pas · clic droit : menu",
    aide_ligne: "Ligne : cliquer le premier point, puis le second · Échap : fin", aide_rectangle: "Rectangle : cliquer un coin, puis le coin opposé · Échap : fin",
    aide_cercle: "Cercle : cliquer le centre, puis un point du cercle · Échap : fin", aide_arc: "Arc : cliquer le centre, le début, puis la fin (sens des aiguilles d'une montre) · Échap : fin",
    aide_polyligne: "Polyligne : cliquer les sommets ; double-clic ou Entrée pour finir, clic sur le premier sommet pour fermer · Retour arrière : retirer le dernier · Échap : abandon",
    aide_texte: "Texte : cliquer l'endroit où l'écrire · Échap : fin", aide_port: "Port : cliquer un point de la grille ; nom, direction et point logique se règlent à droite · Échap : fin",
    saisir_texte: "Texte du symbole", chargement: "Chargement…",
  },
  de: {
    titre: "Symboleditor", profil: "Profil {p}", ecrit_dans: "geschrieben in {f}", lecture_seule: "Nur lesen: {r}",
    refus_lecture: "Editor im Nur-Lese-Modus", menus: "Menüs des Symboleditors", outils: "Zeichenwerkzeuge",
    m_symbole: "Symbol", m_edition: "Bearbeiten", m_affichage: "Ansicht", m_insertion: "Einfügen", m_aide: "Hilfe",
    a_nouveau: "Neues Symbol", a_copier_sous: "Symbol unter neuem Code kopieren", a_enregistrer: "Im Profil speichern",
    a_verifier: "Prüfen", a_supprimer_symbole: "Symbol löschen…", a_original: "Zum Original zurückkehren…", a_fermer: "Schliessen",
    a_annuler: "Rückgängig", a_retablir: "Wiederherstellen", a_copier: "Kopieren", a_coller: "Einfügen", a_dupliquer: "Duplizieren",
    a_supprimer: "Löschen", a_tout: "Alles markieren", a_premier_plan: "In den Vordergrund", a_arriere_plan: "In den Hintergrund",
    a_zoom_plus: "Vergrössern", a_zoom_moins: "Verkleinern", a_ajuster: "In Fenster einpassen", a_grille: "Raster",
    a_cadre_auto: "Rahmen automatisch", a_selection: "Auswahl", a_ligne: "Linie", a_rectangle: "Rechteck", a_cercle: "Kreis",
    a_arc: "Kreisbogen", a_polyligne: "Polylinie", a_texte: "Text", a_port: "Anschlusspunkt", a_guide: "Benutzerhandbuch",
    a_proprietes: "Eigenschaften", a_renommer: "Anschluss umbenennen", a_inserer: "Einfügen", a_ouvrir: "Öffnen",
    r_indisponible: "Hier nicht verfügbar", r_rien: "Nichts markiert", r_pas_editeur: "Dieses Symbol steht nicht in symboles/editeur.yaml",
    touche_ctrl: "Strg", touche_suppr: "Entf", touche_echap: "Esc", touche_maj: "Umschalt",
    chercher: "Symbol suchen (Code, Name)", bibliotheque: "Symbolbibliothek", aucun_symbole: "Kein Symbol gefunden.",
    badge_editeur: "Editor", badge_surcharge: "ersetzt", badge_base: "Datenbank",
    origine_nouveau: "Neues Symbol: es wird in {f} geschrieben.", origine_editeur: "Definiert in {f}.",
    origine_fichier: "Definiert in {f} (wird nie überschrieben): Speichern schreibt es in symboles/editeur.yaml, das Vorrang hat.",
    origine_surcharge: "In symboles/editeur.yaml; ersetzt das Symbol aus {f}.", origine_base: "Aus der Datenbank gelesen: das Profil hat keinen lesbaren Ordner.",
    s_selection: "Auswahl", s_symbole: "Symbol", s_ports: "Anschlusspunkte", s_controle: "Prüfung",
    rien: "Nichts markiert. Eine Form oder einen Anschluss anklicken oder ein Zeichenwerkzeug wählen.", n_objets: "{n} Objekte markiert",
    f_ligne: "Linie", f_rectangle: "Rechteck", f_cercle: "Kreis", f_arc: "Kreisbogen", f_polyligne: "Polylinie", f_texte: "Text",
    f_brut: "Unverändert übernommenes Element", f_port: "Anschluss {n}", brut_aide: "Element, das der Editor nicht neu zeichnet (Gruppe, freier Pfad, Transformation): es lässt sich verschieben und löschen, aber nicht ändern.",
    largeur: "Breite", hauteur: "Höhe", rayon: "Radius", angle_debut: "Anfang (°)", angle_fin: "Ende (°)", centre_x: "Mittelpunkt x", centre_y: "Mittelpunkt y",
    ferme: "Geschlossene Kontur", plein: "Gefüllt", trait: "Linienart", t_continu: "durchgezogen", t_tirete: "gestrichelt", t_pointille: "gepunktet", t_mixte: "strichpunktiert", t_autre: "andere ({v})",
    texte: "Text", taille: "Texthöhe", ancre: "Ausrichtung", an_start: "links", an_middle: "zentriert", an_end: "rechts",
    nom_port: "Name", direction: "Richtung", point: "Logischer Punkt", d_haut: "oben", d_bas: "unten", d_gauche: "links", d_droite: "rechts",
    point_inconnu: "{p} (fehlt in der Definition)", aucun_port: "Kein Anschluss: Werkzeug „Anschlusspunkt“ (P), dann ein Klick auf das Raster.",
    code: "Code", code_aide: "Kleinbuchstaben, Ziffern, Bindestriche; er benennt das Symbol in der Bibliothek.", definition: "Funktionsdefinition",
    nom_langue: "Name ({l})", ref_iec: "Ref. IEC 60617", ref_aide: "Nur die Nummer (S00305…): die normative Zeichnung wird nicht wiedergegeben.",
    representation: "Darstellung", rep_multipolaire: "allpolig", rep_unifilaire: "einpolig", rep_vue_ensemble: "Übersicht",
    grille: "Raster", variantes: "Zulässige Varianten", variantes_aide: "A bis D: um 0, 90, 180, 270° gedreht; E bis H: dieselben gespiegelt. Ohne markierte Spiegelung gelten die Spiegelungen der markierten Varianten (Regel der Bibliothek).",
    cadre: "Symbolrahmen", cadre_auto: "Automatisch (Grafik und Anschlüsse, auf dem Raster)", cadre_ajuster: "An Grafik anpassen",
    verifier: "Prüfen", enregistrer: "Im Profil speichern", valide: "Symbol gültig.", erreurs: "{n} Fehler", avertissements: "{n} Warnung(en)", yaml: "Geschriebenes YAML",
    ecrit: "Symbol {c} in {f} geschrieben; Bibliothek neu geladen: es lässt sich sofort platzieren.",
    ecrit_surcharge: "Symbol {c} in {f} geschrieben; Bibliothek neu geladen: es ersetzt das Original.",
    remplacer: "Ersetzen", confirmer: "Bestätigen", abandonner: "Verwerfen", q_abandonner: "Das Symbol {c} hat nicht gespeicherte Änderungen. Verwerfen?",
    q_supprimer: "Symbol {c} aus {f} löschen?", q_original: "{c} aus symboles/editeur.yaml entfernen? Das Symbol aus {f} gilt wieder.",
    fait_supprime: "Symbol {c} gelöscht; Bibliothek neu geladen.", fait_original: "Symbol {c}: das Original gilt wieder.",
    sans_code: "Vor dem Speichern den Code des Symbols eingeben.", sans_nom: "(ohne Code)", copie: "Kopie von {c}: neuen Code eingeben, dann speichern.",
    e_coord: "X {x} · Y {y} mm", e_grille: "Raster {g} mm", e_pas: "Fang", pas_libre: "frei", e_zoom: "Zoom {z} %", e_sel: "{n} markiert",
    e_modifie: "Geändert", e_enregistre: "Gespeichert", e_nouveau: "Nicht gespeichert", origine: "Einfügepunkt (0 ; 0)",
    aide_selection: "Klick: markieren · Umschalt + Klick: hinzufügen · Ziehen: verschieben oder aufziehen · Pfeile: um einen Schritt verschieben · Rechtsklick: Menü",
    aide_ligne: "Linie: ersten Punkt anklicken, dann den zweiten · Esc: fertig", aide_rectangle: "Rechteck: eine Ecke anklicken, dann die gegenüberliegende · Esc: fertig",
    aide_cercle: "Kreis: Mittelpunkt anklicken, dann einen Punkt des Kreises · Esc: fertig", aide_arc: "Bogen: Mittelpunkt, Anfang, dann Ende anklicken (im Uhrzeigersinn) · Esc: fertig",
    aide_polyligne: "Polylinie: Eckpunkte anklicken; Doppelklick oder Enter zum Beenden, Klick auf den ersten Punkt zum Schliessen · Rücktaste: letzten entfernen · Esc: abbrechen",
    aide_texte: "Text: Stelle anklicken · Esc: fertig", aide_port: "Anschluss: einen Rasterpunkt anklicken; Name, Richtung und logischer Punkt rechts einstellen · Esc: fertig",
    saisir_texte: "Text des Symbols", chargement: "Wird geladen…",
  },
  en: {
    titre: "Symbol editor", profil: "Profile {p}", ecrit_dans: "written to {f}", lecture_seule: "Read-only: {r}",
    refus_lecture: "Editor is read-only", menus: "Symbol editor menus", outils: "Drawing tools",
    m_symbole: "Symbol", m_edition: "Edit", m_affichage: "View", m_insertion: "Insert", m_aide: "Help",
    a_nouveau: "New symbol", a_copier_sous: "Copy the symbol under a new code", a_enregistrer: "Save to profile",
    a_verifier: "Check", a_supprimer_symbole: "Delete symbol…", a_original: "Revert to the original…", a_fermer: "Close",
    a_annuler: "Undo", a_retablir: "Redo", a_copier: "Copy", a_coller: "Paste", a_dupliquer: "Duplicate",
    a_supprimer: "Delete", a_tout: "Select all", a_premier_plan: "Bring to front", a_arriere_plan: "Send to back",
    a_zoom_plus: "Zoom in", a_zoom_moins: "Zoom out", a_ajuster: "Fit to window", a_grille: "Grid",
    a_cadre_auto: "Automatic frame", a_selection: "Select", a_ligne: "Line", a_rectangle: "Rectangle", a_cercle: "Circle",
    a_arc: "Circular arc", a_polyligne: "Polyline", a_texte: "Text", a_port: "Connection point (port)", a_guide: "User guide",
    a_proprietes: "Properties", a_renommer: "Rename port", a_inserer: "Insert", a_ouvrir: "Open",
    r_indisponible: "Not available here", r_rien: "Nothing selected", r_pas_editeur: "This symbol is not in symboles/editeur.yaml",
    touche_ctrl: "Ctrl", touche_suppr: "Del", touche_echap: "Esc", touche_maj: "Shift",
    chercher: "Find a symbol (code, name)", bibliotheque: "Symbol library", aucun_symbole: "No symbol found.",
    badge_editeur: "editor", badge_surcharge: "overridden", badge_base: "database",
    origine_nouveau: "New symbol: it will be written to {f}.", origine_editeur: "Defined in {f}.",
    origine_fichier: "Defined in {f} (never rewritten): saving writes it to symboles/editeur.yaml, which takes precedence.",
    origine_surcharge: "In symboles/editeur.yaml; overrides the symbol from {f}.", origine_base: "Read from the database: the profile has no readable folder.",
    s_selection: "Selection", s_symbole: "Symbol", s_ports: "Connection points", s_controle: "Check",
    rien: "Nothing selected. Click a shape or a port, or pick a drawing tool.", n_objets: "{n} objects selected",
    f_ligne: "Line", f_rectangle: "Rectangle", f_cercle: "Circle", f_arc: "Circular arc", f_polyligne: "Polyline", f_texte: "Text",
    f_brut: "Element kept as is", f_port: "Port {n}", brut_aide: "Element the editor does not redraw (group, free path, transform): it can be moved and deleted, but not edited.",
    largeur: "Width", hauteur: "Height", rayon: "Radius", angle_debut: "Start (°)", angle_fin: "End (°)", centre_x: "Centre x", centre_y: "Centre y",
    ferme: "Closed outline", plein: "Filled", trait: "Line style", t_continu: "solid", t_tirete: "dashed", t_pointille: "dotted", t_mixte: "dash-dot", t_autre: "other ({v})",
    texte: "Text", taille: "Text height", ancre: "Alignment", an_start: "left", an_middle: "centred", an_end: "right",
    nom_port: "Name", direction: "Direction", point: "Logical point", d_haut: "up", d_bas: "down", d_gauche: "left", d_droite: "right",
    point_inconnu: "{p} (not in the definition)", aucun_port: "No port: “Connection point” tool (P), then click the grid.",
    code: "Code", code_aide: "Lowercase letters, digits, hyphens; it names the symbol in the library.", definition: "Function definition",
    nom_langue: "Name ({l})", ref_iec: "IEC 60617 ref.", ref_aide: "Number only (S00305…): the normative drawing is not reproduced.",
    representation: "Representation", rep_multipolaire: "multi-line", rep_unifilaire: "single-line", rep_vue_ensemble: "overview",
    grille: "Grid", variantes: "Allowed variants", variantes_aide: "A to D: rotated by 0, 90, 180, 270°; E to H: the same mirrored. With no mirror ticked, the mirrors of the ticked variants apply (library rule).",
    cadre: "Symbol frame", cadre_auto: "Automatic (drawing and ports, on the grid)", cadre_ajuster: "Fit to drawing",
    verifier: "Check", enregistrer: "Save to profile", valide: "Symbol is valid.", erreurs: "{n} error(s)", avertissements: "{n} warning(s)", yaml: "YAML written",
    ecrit: "Symbol {c} written to {f}; library reloaded: it can be placed right away.",
    ecrit_surcharge: "Symbol {c} written to {f}; library reloaded: it overrides the original.",
    remplacer: "Replace", confirmer: "Confirm", abandonner: "Discard", q_abandonner: "Symbol {c} has unsaved changes. Discard them?",
    q_supprimer: "Delete symbol {c} from {f}?", q_original: "Remove {c} from symboles/editeur.yaml? The symbol from {f} applies again.",
    fait_supprime: "Symbol {c} deleted; library reloaded.", fait_original: "Symbol {c}: the original applies again.",
    sans_code: "Enter the symbol code before saving.", sans_nom: "(no code)", copie: "Copy of {c}: enter a new code, then save.",
    e_coord: "X {x} · Y {y} mm", e_grille: "Grid {g} mm", e_pas: "Snap", pas_libre: "free", e_zoom: "Zoom {z} %", e_sel: "{n} selected",
    e_modifie: "Modified", e_enregistre: "Saved", e_nouveau: "Not saved", origine: "Insertion point (0 ; 0)",
    aide_selection: "Click: select · Shift + click: add · drag: move or box-select · arrows: move by one step · right-click: menu",
    aide_ligne: "Line: click the first point, then the second · Esc: done", aide_rectangle: "Rectangle: click a corner, then the opposite corner · Esc: done",
    aide_cercle: "Circle: click the centre, then a point on the circle · Esc: done", aide_arc: "Arc: click the centre, the start, then the end (clockwise) · Esc: done",
    aide_polyligne: "Polyline: click the vertices; double-click or Enter to finish, click the first vertex to close · Backspace: remove the last · Esc: cancel",
    aide_texte: "Text: click where to write it · Esc: done", aide_port: "Port: click a grid point; set name, direction and logical point on the right · Esc: done",
    saisir_texte: "Symbol text", chargement: "Loading…",
  },
};

const NS = "http://www.w3.org/2000/svg";
const LETTRES = ["A", "B", "C", "D", "E", "F", "G", "H"];
const MIROIR = { A: "E", B: "F", C: "G", D: "H" };
const DIRECTIONS = ["haut", "bas", "gauche", "droite"];
const VECTEUR = { haut: [0, -1], bas: [0, 1], gauche: [-1, 0], droite: [1, 0] };
const TRAITS = { continu: null, tirete: "2 1", pointille: ".5 1", mixte: "2 .6 .4 .6" };
const REPRESENTATIONS = ["multipolaire", "unifilaire", "vue_ensemble"];
const DIVISIONS = [1, 2, 5, 10, 0];
const ENCRE = "#000";  // le dessin, noir sur papier blanc dans les deux thèmes, comme la page (rendu.py)
const PILE_MAX = 200;

const ICONES = {
  nouveau: '<path d="M7 3.5h7l4 4V19a1.5 1.5 0 0 1-1.5 1.5h-9A1.5 1.5 0 0 1 6 19V5A1.5 1.5 0 0 1 7.5 3.5z"/><path d="M12 10.5v6M9 13.5h6"/>',
  annuler: '<path d="M9 14L4 9l5-5"/><path d="M4 9h10.5a5.5 5.5 0 0 1 0 11H11"/>',
  retablir: '<path d="M15 14l5-5-5-5"/><path d="M20 9H9.5a5.5 5.5 0 0 0 0 11H13"/>',
  selection: '<path d="M6 3.5v14.6l3.8-3.5 2.7 6 2.4-1.1-2.7-5.9 5.2-.3z"/>',
  ligne: '<path d="M5 19L19 5"/>', rectangle: '<rect x="4.5" y="6.5" width="15" height="11" rx="1"/>', cercle: '<circle cx="12" cy="12" r="7.5"/>',
  arc: '<path d="M5 19A14 14 0 0 1 19 5"/>', polyligne: '<path d="M4 18l5-9 5 6 6-10"/>', texte: '<path d="M6 6h12M12 6v13M9.5 19h5"/>',
  port: '<circle cx="12" cy="12" r="3"/><path d="M12 3v6M12 15v6"/>',
  supprimer: '<path d="M5 7h14M10 7V4.5h4V7M7 7l1 12.5h8L17 7M10.5 10.5v6M13.5 10.5v6"/>',
  zoom_plus: '<circle cx="11" cy="11" r="6.5"/><path d="M16 16l4.5 4.5M8 11h6M11 8v6"/>', zoom_moins: '<circle cx="11" cy="11" r="6.5"/><path d="M16 16l4.5 4.5M8 11h6"/>',
  ajuster: '<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>',
};

let S = null;

// --- Registre d'actions : menus, barre d'outils, menus contextuels et clavier le lisent -----------------------------

const ACTIONS = {
  nouveau: { cle: "a_nouveau", icone: "nouveau", faire: () => nouveauSymbole() },
  copier_sous: { cle: "a_copier_sous", faire: () => copierSymbole() },
  enregistrer: { cle: "a_enregistrer", touche: "Ctrl+S", ecriture: true, faire: () => enregistrer() },
  verifier: { cle: "a_verifier", faire: () => verifier() },
  original: { cle: "a_original", ecriture: true, actif: () => S.origine?.nature === "surcharge", faire: () => supprimerSymbole(S.origine) },
  supprimer_symbole: { cle: "a_supprimer_symbole", ecriture: true, danger: true, actif: () => S.origine?.nature === "editeur",
                       raison: "r_pas_editeur", faire: () => supprimerSymbole(S.origine) },
  fermer: { cle: "a_fermer", faire: () => fermer() },
  annuler: { cle: "a_annuler", touche: "Ctrl+Z", icone: "annuler", actif: () => S.pile.length > 0, faire: () => annuler() },
  retablir: { cle: "a_retablir", touche: "Ctrl+Y", icone: "retablir", actif: () => S.refaire.length > 0, faire: () => retablir() },
  copier: { cle: "a_copier", touche: "Ctrl+C", actif: () => S.sel.size > 0, raison: "r_rien", faire: () => copier() },
  coller: { cle: "a_coller", touche: "Ctrl+V", actif: () => !!S.presse, faire: () => coller() },
  dupliquer: { cle: "a_dupliquer", touche: "Ctrl+D", actif: () => S.sel.size > 0, raison: "r_rien", faire: () => { copier(); coller(); } },
  supprimer: { cle: "a_supprimer", touche: "Delete", icone: "supprimer", danger: true, actif: () => S.sel.size > 0, raison: "r_rien", faire: () => supprimerSelection() },
  tout: { cle: "a_tout", touche: "Ctrl+A", actif: () => S.formes.length + S.ports.length > 0, faire: () => { S.sel = new Set([...S.formes, ...S.ports]); rafraichir(); } },
  premier_plan: { cle: "a_premier_plan", actif: () => formesChoisies().length > 0, raison: "r_rien", faire: () => ordonner(true) },
  arriere_plan: { cle: "a_arriere_plan", actif: () => formesChoisies().length > 0, raison: "r_rien", faire: () => ordonner(false) },
  zoom_plus: { cle: "a_zoom_plus", touche: "+", icone: "zoom_plus", faire: () => zoomer(1.25) },
  zoom_moins: { cle: "a_zoom_moins", touche: "-", icone: "zoom_moins", faire: () => zoomer(0.8) },
  ajuster: { cle: "a_ajuster", touche: "0", icone: "ajuster", faire: () => { ajuster(); dessiner(); } },
  grille: { cle: "a_grille", coche: () => S.grilleVisible, faire: () => { S.grilleVisible = !S.grilleVisible; dessiner(); } },
  cadre_auto: { cle: "a_cadre_auto", coche: () => S.boiteAuto, faire: () => { marquer(); S.boiteAuto = !S.boiteAuto; rafraichir(); } },
  outil_selection: { cle: "a_selection", touche: "S", icone: "selection", outil: "selection", faire: () => choisirOutil("selection") },
  outil_ligne: { cle: "a_ligne", touche: "G", icone: "ligne", outil: "ligne", faire: () => choisirOutil("ligne") },
  outil_rectangle: { cle: "a_rectangle", touche: "U", icone: "rectangle", outil: "rectangle", faire: () => choisirOutil("rectangle") },
  outil_cercle: { cle: "a_cercle", touche: "C", icone: "cercle", outil: "cercle", faire: () => choisirOutil("cercle") },
  outil_arc: { cle: "a_arc", touche: "A", icone: "arc", outil: "arc", faire: () => choisirOutil("arc") },
  outil_polyligne: { cle: "a_polyligne", touche: "Y", icone: "polyligne", outil: "polyligne", faire: () => choisirOutil("polyligne") },
  outil_texte: { cle: "a_texte", touche: "T", icone: "texte", outil: "texte", faire: () => choisirOutil("texte") },
  outil_port: { cle: "a_port", touche: "P", icone: "port", outil: "port", faire: () => choisirOutil("port") },
  guide: { cle: "a_guide", touche: "F1", faire: () => window.open(`/guide/04-symboles-et-appareils?langue=${S.langue}#editeur-de-symboles`, "_blank", "noopener") },
};

const OUTILS = ["outil_selection", "outil_ligne", "outil_rectangle", "outil_cercle", "outil_arc", "outil_polyligne", "outil_texte", "outil_port"];

const MENUS = [
  { cle: "m_symbole", entrees: ["nouveau", "copier_sous", "|", "verifier", "enregistrer", "|", "original", "supprimer_symbole", "|", "fermer"] },
  { cle: "m_edition", entrees: ["annuler", "retablir", "|", "copier", "coller", "dupliquer", "|", "tout", "|", "premier_plan", "arriere_plan", "|", "supprimer"] },
  { cle: "m_affichage", entrees: ["zoom_plus", "zoom_moins", "ajuster", "|", "grille", "cadre_auto"] },
  { cle: "m_insertion", entrees: ["outil_selection", "|", "outil_ligne", "outil_rectangle", "outil_cercle", "outil_arc", "outil_polyligne", "outil_texte", "|", "outil_port"] },
  { cle: "m_aide", entrees: ["guide"] },
];

const BARRE = [
  ["nouveau"], ["annuler", "retablir"],
  ["outil_selection", "outil_ligne", "outil_rectangle", "outil_cercle", "outil_arc", "outil_polyligne", "outil_texte", "outil_port"],
  ["supprimer"], ["zoom_moins", "zoom_plus", "ajuster"],
];

// --- Outils de base -------------------------------------------------------------------------------------------

function ts(cle, p = {}) {
  const s = TEXTES[S?.langue]?.[cle] ?? TEXTES.fr[cle] ?? cle;
  return s.replace(/\{(\w+)\}/g, (_, k) => (p[k] ?? ""));
}

/** Élément HTML : `h("button", { class: "x", onclick }, "texte", enfant…)`. */
function h(tag, attrs = {}, ...enfants) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k === "class") el.className = v;
    else if (k === "texte") el.textContent = v;
    else if (k in el && typeof v !== "string") el[k] = v;
    else el.setAttribute(k, v === true ? "" : v);
  }
  for (const e of enfants.flat()) if (e !== null && e !== undefined && e !== false) el.append(e instanceof Node ? e : String(e));
  return el;
}

/** Élément SVG. */
function sv(tag, attrs = {}, ...enfants) {
  const el = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) if (v !== null && v !== undefined && v !== false) el.setAttribute(k, v);
  for (const e of enfants.flat()) if (e) el.append(e);
  return el;
}

const $s = (sel) => S.hote.querySelector(sel);
const arr = (v) => { const x = Math.round(v * 1000) / 1000; return x === 0 ? 0 : x; };
const nombre = (v) => { const x = parseFloat(String(v ?? "").replace(",", ".")); return Number.isFinite(x) ? x : null; };
const fmt = (v) => arr(v).toLocaleString(S?.langue || "fr", { maximumFractionDigits: 3, useGrouping: false });
const rad = (a) => a * Math.PI / 180;
const estPort = (o) => o.type === undefined;
const formesChoisies = () => S.formes.filter((f) => S.sel.has(f));
const portsChoisis = () => S.ports.filter((p) => S.sel.has(p));
const peutEcrire = () => !!S.ecriture && !!S.info?.ecriture_profil;

function texteTouche(touche) {
  if (!touche) return "";
  const noms = { Ctrl: ts("touche_ctrl"), Delete: ts("touche_suppr"), Escape: ts("touche_echap"), Shift: ts("touche_maj") };
  return touche.split("+").map((x) => noms[x] ?? x).join("+");
}

function etatAction(a) {
  if (a.ecriture && !peutEcrire()) return { actif: false, raison: !S.ecriture ? ts("refus_lecture") : ts("lecture_seule", { r: S.info?.raison || "" }) };
  if (a.actif && !a.actif()) return { actif: false, raison: ts(a.raison || "r_indisponible") };
  return { actif: true, raison: "" };
}

function executer(id) {
  const a = ACTIONS[id];
  const e = etatAction(a);
  if (!e.actif) { S.message(e.raison, true); return; }
  try {
    const r = a.faire();
    if (r?.catch) r.catch((err) => S.message(err.message, true));
  } catch (err) { S.message(err.message, true); }
}

/** Entrée du registre (ou sous-menu, ou séparateur) telle que le composant menu de l'éditeur la dessine. */
function entreeMenu(e) {
  if (e === "|") return "|";
  if (typeof e !== "string") return e;
  const a = ACTIONS[e];
  const s = etatAction(a);
  return { libelle: ts(a.cle), detail: texteTouche(a.touche), actif: s.actif, raison: s.raison, coche: a.coche ? !!a.coche() : a.outil ? S.outil === a.outil : undefined,
           groupe: a.outil ? "outil" : undefined, danger: !!a.danger, faire: () => executer(e) };
}

// --- Ouverture -----------------------------------------------------------------------------------------------

/** Ouvre l'éditeur de symboles dans le <dialog> `hote`. `ctx` : api, profil, langue, ecriture (écriture permise à
 *  l'acteur), message(texte, erreur), confirmer(texte, ok), saisir(…), ouvrirMenu, fermerMenus (menus de l'éditeur). */
export async function ouvrirSymboles(hote, ctx) {
  const neuf = !S || S.hote !== hote || S.profil !== ctx.profil;
  if (neuf) {
    S = { hote, ...ctx, info: null, filtre: "", outil: "selection", trace: null, sel: new Set(), pile: [], refaire: [], modifie: false,
          formes: [], ports: [], boite: [0, 0, 10, 10], boiteAuto: true, origine: null, sym: null, division: 2, grilleVisible: true,
          vue: { cx: 5, cy: 5, echelle: 12 }, presse: null, constats: null, curseur: null, boitesBrut: new WeakMap() };
  } else Object.assign(S, ctx);
  const messageEditeur = ctx.message;
  S.message = (texte, erreur = false) => { afficherBandeau(texte, erreur); messageEditeur?.(texte, erreur); };
  if (!hote.open) hote.showModal();
  if (neuf) hote.replaceChildren(h("p", { class: "at-vide", texte: ts("chargement") }));
  if (!hote.dataset.branche) { hote.dataset.branche = "1"; brancher(); }
  try {
    S.info = await S.api(`/profils/${S.profil}/editeur-symboles`);
  } catch (e) { S.message(e.message, true); return; }
  if (!S.sym) viderSymbole();
  construire();
  ajuster();
  rafraichir();
}

/** Langue de l'interface changée : l'éditeur de symboles se réécrit. */
export function retraduireSymboles(langue) {
  if (!S) return;
  S.langue = langue;
  if (S.hote.open && S.info) { construire(); rafraichir(); }
}

function symboleVide() {
  return { code: "", definition: S.info?.definitions?.[0]?.code || "", nom: {}, ref: "", representation: "multipolaire", grille: 2.5,
           admises: [...LETTRES], variantesOrigine: [], admisesOrigine: [...LETTRES], autres: {} };
}

function viderSymbole() {
  S.sym = symboleVide();
  S.formes = [];
  S.ports = [];
  S.boite = [0, 0, 10, 10];
  S.boiteAuto = true;
  S.origine = null;
  S.sel = new Set();
  S.pile = [];
  S.refaire = [];
  S.modifie = false;
  S.constats = null;
  S.trace = null;
}

async function abandonner() {
  if (!S.modifie) return true;
  return S.confirmer(ts("q_abandonner", { c: S.sym.code || ts("sans_nom") }), ts("abandonner"));
}

async function nouveauSymbole() {
  if (!await abandonner()) return;
  viderSymbole();
  ajuster();
  rafraichir();
  $s("#es-code")?.focus();
}

async function ouvrirSymbole(code) {
  if (!await abandonner()) return;
  let f;
  try { f = await S.api(`/profils/${S.profil}/editeur-symboles/symboles/${encodeURIComponent(code)}`); } catch (e) { S.message(e.message, true); return; }
  chargerFiche(f);
  ajuster();
  rafraichir();
}

function chargerFiche(f) {
  const y = f.symbole;
  const autres = {};
  for (const k of ["dessins", "transformations", "image_contacts", "origine", "attribution"]) if (y[k] !== undefined) autres[k] = y[k];
  S.sym = { code: y.code, definition: y.definition, nom: { ...(y.nom || {}) }, ref: y.ref_iec60617 || "", representation: y.representation || "multipolaire",
            grille: y.grille || 2.5, admises: [...f.admises], variantesOrigine: y.variantes || [], admisesOrigine: [...f.admises], autres };
  S.formes = f.dessin.formes.map((x) => ({ ...x, attrs: { ...(x.attrs || {}) } }));
  S.ports = (y.ports || []).map((p) => ({ ...p }));
  S.boite = f.dessin.boite || boiteAuto();
  S.boiteAuto = !f.dessin.boite || S.boite.every((v, i) => arr(v) === arr(boiteAuto()[i]));
  S.origine = { code: f.code, nature: f.nature, fichier: f.fichier, original: f.original };
  S.sel = new Set();
  S.pile = [];
  S.refaire = [];
  S.modifie = false;
  S.constats = null;
  S.trace = null;
}

function copierSymbole() {
  marquer();
  const avant = S.sym.code;
  S.sym.code = avant ? `${avant}-copie` : "";
  S.origine = null;
  rafraichir();
  S.message(ts("copie", { c: avant || ts("sans_nom") }));
  $s("#es-code")?.focus();
}

async function fermer() {
  if (!await abandonner()) return;
  S.modifie = false;
  S.fermerMenus?.();
  S.hote.close();
}

// --- Annuler, rétablir --------------------------------------------------------------------------------------------

function instantane() {
  return JSON.stringify({ sym: S.sym, formes: S.formes, ports: S.ports, boite: S.boite, boiteAuto: S.boiteAuto, origine: S.origine });
}

/** À appeler AVANT une modification. `cle` : les modifications successives de même clé (saisie d'un champ) ne font
 *  qu'un pas d'annulation. */
function marquer(cle = null) {
  if (cle && S.derniereCle === cle) { S.modifie = true; return; }
  S.derniereCle = cle;
  S.pile.push(instantane());
  if (S.pile.length > PILE_MAX) S.pile.shift();
  S.refaire = [];
  S.modifie = true;
}

function restaurer(texte) {
  const d = JSON.parse(texte);
  Object.assign(S, { sym: d.sym, formes: d.formes, ports: d.ports, boite: d.boite, boiteAuto: d.boiteAuto, origine: d.origine });
  S.sel = new Set();
  S.trace = null;
  S.derniereCle = null;
  S.modifie = true;
}

function annuler() {
  if (!S.pile.length) return;
  S.refaire.push(instantane());
  restaurer(S.pile.pop());
  rafraichir();
}

function retablir() {
  if (!S.refaire.length) return;
  S.pile.push(instantane());
  restaurer(S.refaire.pop());
  rafraichir();
}

// --- Géométrie ----------------------------------------------------------------------------------------------------

const pasGrille = () => (S.sym.grille > 0 ? S.sym.grille : 2.5);
const pasAccrochage = () => (S.division ? pasGrille() / S.division : 0.01);
const accrocher = (v, pas = pasAccrochage()) => arr(Math.round(v / pas) * pas);

function pointArc(f, a) { return [f.cx + f.r * Math.cos(rad(a)), f.cy + f.r * Math.sin(rad(a))]; }
function angleDe(cx, cy, x, y) { return arr(((Math.atan2(y - cy, x - cx) * 180 / Math.PI) % 360 + 360) % 360); }
function cheminArc(f) {
  const [x1, y1] = pointArc(f, f.a1), [x2, y2] = pointArc(f, f.a2);
  const grand = (((f.a2 - f.a1) % 360) + 360) % 360 > 180 ? 1 : 0;
  return `M${arr(x1)} ${arr(y1)} A${arr(f.r)} ${arr(f.r)} 0 ${grand} 1 ${arr(x2)} ${arr(y2)}`;
}

/** Points qui bornent la forme (les mêmes que `dessin_symbole._etendue` du serveur). */
function etendue(f) {
  switch (f.type) {
    case "ligne": return [[f.x1, f.y1], [f.x2, f.y2]];
    case "rectangle": return [[f.x, f.y], [f.x + f.l, f.y + f.h]];
    case "cercle": return [[f.cx - f.r, f.cy - f.r], [f.cx + f.r, f.cy + f.r]];
    case "arc": {
      const a1 = ((f.a1 % 360) + 360) % 360, e = ((((f.a2 - f.a1) % 360) + 360) % 360) || 360;
      return [a1, a1 + e, ...[0, 90, 180, 270, 360, 450, 540, 630].filter((q) => q > a1 && q < a1 + e)].map((a) => pointArc(f, a));
    }
    case "polyligne": return f.points.map((p) => [p[0], p[1]]);
    case "texte": {
      const t = f.taille || 3, l = 0.55 * t * f.texte.length, ancre = f.attrs?.["text-anchor"];
      const x0 = f.x - (ancre === "end" ? l : ancre === "middle" ? l / 2 : 0);
      return [[x0, f.y - t], [x0 + l, f.y]];
    }
    default: {
      const b = S.boitesBrut.get(f);
      return b ? [[b.x, b.y], [b.x + b.l, b.y + b.h]] : [];
    }
  }
}

function boiteDe(objets) {
  const pts = objets.flatMap((o) => (estPort(o) ? [[o.x, o.y]] : etendue(o)));
  if (!pts.length) return null;
  const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]);
  return { x0: Math.min(...xs), y0: Math.min(...ys), x1: Math.max(...xs), y1: Math.max(...ys) };
}

/** Cadre automatique : boîte du dessin et des ports, agrandie jusqu'à la grille. */
function boiteAuto() {
  const b = boiteDe([...S.formes, ...S.ports]);
  if (!b) return [0, 0, 10, 10];
  const g = pasGrille();
  const x0 = arr(Math.floor(b.x0 / g + 1e-9) * g), y0 = arr(Math.floor(b.y0 / g + 1e-9) * g);
  const x1 = arr(Math.ceil(b.x1 / g - 1e-9) * g), y1 = arr(Math.ceil(b.y1 / g - 1e-9) * g);
  return [x0, y0, arr(Math.max(x1 - x0, g)), arr(Math.max(y1 - y0, g))];
}

function deplacer(o, dx, dy) {
  if (estPort(o)) { o.x = arr(o.x + dx); o.y = arr(o.y + dy); return; }
  switch (o.type) {
    case "ligne": o.x1 = arr(o.x1 + dx); o.y1 = arr(o.y1 + dy); o.x2 = arr(o.x2 + dx); o.y2 = arr(o.y2 + dy); break;
    case "rectangle": case "texte": o.x = arr(o.x + dx); o.y = arr(o.y + dy); break;
    case "cercle": case "arc": o.cx = arr(o.cx + dx); o.cy = arr(o.cy + dy); break;
    case "polyligne": o.points = o.points.map((p) => [arr(p[0] + dx), arr(p[1] + dy)]); break;
    default: {  // élément gardé tel quel : déplacé par un groupe de translation (un seul, mis à jour)
      const m = /^<g transform="translate\(([-\d.]+) ([-\d.]+)\)">([\s\S]*)<\/g>$/.exec(o.svg);
      const [x, y, corps] = m ? [parseFloat(m[1]) + dx, parseFloat(m[2]) + dy, m[3]] : [dx, dy, o.svg];
      o.svg = `<g transform="translate(${arr(x)} ${arr(y)})">${corps}</g>`;
    }
  }
}

/** Poignées d'une forme : `{ x, y, vers(x, y) }` (la forme est modifiée en place ; les constantes sont celles du début
 *  du glisser). */
function poignees(f) {
  const d = (x, y, cx, cy) => arr(Math.max(Math.hypot(x - cx, y - cy), 0.1));
  switch (f.type) {
    case "ligne": return [{ x: f.x1, y: f.y1, vers: (x, y) => { if (x !== f.x2 || y !== f.y2) { f.x1 = x; f.y1 = y; } } },
                          { x: f.x2, y: f.y2, vers: (x, y) => { if (x !== f.x1 || y !== f.y1) { f.x2 = x; f.y2 = y; } } }];
    case "rectangle": return [[0, 0], [1, 0], [1, 1], [0, 1]].map(([i, j]) => {
      const ox = f.x + (1 - i) * f.l, oy = f.y + (1 - j) * f.h;
      return { x: f.x + i * f.l, y: f.y + j * f.h, vers: (x, y) => {
        if (x === ox || y === oy) return;
        f.x = Math.min(x, ox); f.y = Math.min(y, oy); f.l = arr(Math.abs(x - ox)); f.h = arr(Math.abs(y - oy));
      } };
    });
    case "cercle": return [{ x: f.cx + f.r, y: f.cy, vers: (x, y) => { f.r = d(x, y, f.cx, f.cy); } }];
    case "arc": {
      const milieu = f.a1 + ((((f.a2 - f.a1) % 360) + 360) % 360) / 2;
      const [x1, y1] = pointArc(f, f.a1), [x2, y2] = pointArc(f, f.a2), [xm, ym] = pointArc(f, milieu);
      return [{ x: x1, y: y1, vers: (x, y) => { const a = angleDe(f.cx, f.cy, x, y); if (a !== f.a2) f.a1 = a; } },
              { x: x2, y: y2, vers: (x, y) => { const a = angleDe(f.cx, f.cy, x, y); if (a !== f.a1) f.a2 = a; } },
              { x: xm, y: ym, vers: (x, y) => { f.r = d(x, y, f.cx, f.cy); } }];
    }
    case "polyligne": return f.points.map((p, i) => ({ x: p[0], y: p[1], vers: (x, y) => { f.points[i] = [x, y]; } }));
    default: return [];
  }
}

// --- Construction de la fenêtre -----------------------------------------------------------------------------------

function brancher() {
  const d = S.hote;
  d.setAttribute("aria-labelledby", "es-titre");
  d.addEventListener("cancel", (ev) => {  // Échap : le tracé en cours, puis l'outil, puis la sélection ; jamais une fermeture sans demander
    ev.preventDefault();
    if (!echapper()) fermer();
  });
  d.addEventListener("keydown", (ev) => clavier(ev));
  new ResizeObserver(() => { if (S.hote.open && $s("#es-svg")) dessiner(); }).observe(d);
  // Un menu refermé (Échap, choix, clic ailleurs) rend le focus à la fenêtre : sans cela il tombe sur <body> et le
  // clavier de l'éditeur de symboles (Ctrl+Z, Suppr, flèches) ne répond plus.
  const menus = document.querySelector("#menus");
  if (menus) new MutationObserver(() => {
    if (!menus.hidden) { if (d.contains(document.activeElement) && !menus.contains(document.activeElement)) S.retourFocus = document.activeElement; return; }
    if (!d.open || (d.contains(document.activeElement) && document.activeElement !== d)) return;
    const r = S.retourFocus?.isConnected ? S.retourFocus : $s("#es-svg");
    r?.focus({ preventScroll: true });
  }).observe(menus, { attributes: true, attributeFilter: ["hidden"] });
}

function construire() {
  const d = S.hote;
  const entete = h("header", { class: "at-entete es-entete" },
    h("strong", { id: "es-titre", texte: ts("titre") }),
    h("nav", { class: "barre-menus-fenetre", role: "menubar", "aria-label": ts("menus") }, ...MENUS.map((m, i) =>
      h("button", { type: "button", role: "menuitem", "aria-haspopup": "menu", "aria-expanded": "false", tabindex: i ? "-1" : "0", texte: ts(m.cle),
                    onclick: (ev) => basculerMenu(ev.currentTarget, m),
                    onpointerenter: (ev) => { if (menuOuvert() && ev.currentTarget.getAttribute("aria-expanded") !== "true") ouvrirMenuBarre(ev.currentTarget, m); },
                    onkeydown: (ev) => toucheBarre(ev, m) }))),
    h("span", { class: "at-sous-titre", id: "es-sous-titre" }),
    h("span", { class: "at-espace" }),
    h("button", { type: "button", class: "at-bouton", texte: ts("a_fermer"), onclick: () => executer("fermer") }));
  const barre = h("div", { class: "at-barre es-barre", role: "toolbar", "aria-label": ts("outils") },
    ...BARRE.map((groupe) => h("div", { class: "at-groupe", role: "group" }, ...groupe.map((id) => {
      const b = h("button", { type: "button", class: "bouton-icone", "data-action": id, onclick: () => executer(id) });
      b.innerHTML = `<svg class="icone" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" focusable="false">${ICONES[ACTIONS[id].icone] || ""}</svg>`;
      return b;
    }))),
    h("span", { class: "at-espace" }),
    h("button", { type: "button", class: "at-bouton at-principal", "data-action": "enregistrer", texte: ts("enregistrer"), onclick: () => executer("enregistrer") }));
  const gauche = h("aside", { class: "at-liste" },
    h("h3", { texte: ts("bibliotheque") }),
    h("input", { id: "es-chercher", type: "search", placeholder: ts("chercher"), "aria-label": ts("chercher"), value: S.filtre,
                 oninput: (ev) => { S.filtre = ev.target.value; afficherListe(); } }),
    h("ul", { class: "at-articles es-symboles", id: "es-liste", role: "listbox", "aria-label": ts("bibliotheque") }));
  const svg = sv("svg", { id: "es-svg", class: "es-svg", tabindex: "0", role: "application", "aria-label": ts("titre") });
  svg.addEventListener("pointerdown", appui);
  svg.addEventListener("pointermove", mouvement);
  svg.addEventListener("pointerup", relache);
  svg.addEventListener("dblclick", (ev) => { if (S.outil === "polyligne" && S.trace) { ev.preventDefault(); finirPolyligne(); } });
  svg.addEventListener("wheel", (ev) => { ev.preventDefault(); zoomer(ev.deltaY < 0 ? 1.15 : 1 / 1.15, versMm(ev)); }, { passive: false });
  svg.addEventListener("contextmenu", (ev) => { ev.preventDefault(); menuContextuel(ev); });
  svg.addEventListener("pointerleave", () => { S.curseur = null; afficherBarreEtat(); });
  const centre = h("section", { class: "at-centre" }, barre, h("div", { class: "at-zone es-zone" }, svg), h("p", { class: "at-aide", id: "es-aide" }));
  const droite = h("aside", { class: "at-fiche" },
    h("div", { class: "at-fiche-tete" }, h("strong", { id: "es-nom" }), h("span", { class: "at-sous-titre", id: "es-origine" })),
    h("div", { class: "at-onglet es-panneau", id: "es-panneau" }),
    h("div", { class: "at-pied" },
      h("button", { type: "button", class: "at-bouton", "data-action": "verifier", texte: ts("verifier"), onclick: () => executer("verifier") }),
      h("div", { class: "at-constats", id: "es-constats", "aria-live": "polite" })));
  const etat = h("footer", { class: "es-etat-barre", id: "es-etat-barre" },
    h("span", { class: "mono", id: "es-coord" }), h("span", { id: "es-grille" }),
    h("label", { class: "es-pas" }, h("span", { texte: ts("e_pas") }),
      h("select", { id: "es-pas", onchange: (ev) => { S.division = Number(ev.target.value); afficherBarreEtat(); } })),
    h("span", { id: "es-zoom" }), h("span", { id: "es-nb" }), h("span", { class: "at-espace" }), h("span", { id: "es-enregistre", role: "status" }));
  d.replaceChildren(entete, h("p", { class: "at-etat", id: "es-bandeau", role: "status", hidden: true }),
    h("div", { class: "at-corps" }, gauche, centre, droite), etat);
}

function afficherBandeau(texte, erreur) {
  const p = S && $s("#es-bandeau");
  if (!p) return;
  p.textContent = texte;
  p.classList.toggle("erreur", !!erreur);
  p.hidden = !texte;
}

/** Tout réafficher d'après l'état (dessin, panneaux, barres). */
function rafraichir() {
  if (!$s("#es-svg")) return;
  S.derniereCle = null;  // la saisie d'un autre champ, ou d'un autre objet, est un autre pas d'annulation
  if (S.boiteAuto) S.boite = boiteAuto();
  dessiner();
  if (S.boiteAuto) {  // les éléments gardés tels quels ne sont mesurés qu'une fois dessinés
    const b = boiteAuto();
    if (b.some((v, i) => v !== S.boite[i])) { S.boite = b; dessiner(); }
  }
  afficherListe();
  afficherTete();
  afficherPanneau();
  afficherConstats();
  afficherBarres();
}

function afficherBarres() {
  for (const b of S.hote.querySelectorAll("[data-action]")) {
    const a = ACTIONS[b.dataset.action], e = etatAction(a);
    const nom = ts(a.cle) + (a.touche ? ` (${texteTouche(a.touche)})` : "");
    if (b.classList.contains("bouton-icone")) b.setAttribute("aria-label", nom);
    b.title = e.actif ? nom : `${nom} — ${e.raison}`;
    b.setAttribute("aria-disabled", e.actif ? "false" : "true");
    if (a.outil) b.setAttribute("aria-pressed", S.outil === a.outil ? "true" : "false");
    if (a.touche) b.setAttribute("aria-keyshortcuts", a.touche);
  }
  $s("#es-aide").textContent = ts(`aide_${S.outil}`);
  afficherBarreEtat();
}

function afficherBarreEtat() {
  if (!$s("#es-coord")) return;
  $s("#es-coord").textContent = S.curseur ? ts("e_coord", { x: fmt(S.curseur[0]), y: fmt(S.curseur[1]) }) : ts("e_coord", { x: "–", y: "–" });
  $s("#es-grille").textContent = ts("e_grille", { g: fmt(pasGrille()) });
  const pas = $s("#es-pas");
  pas.replaceChildren(...DIVISIONS.map((dv) => h("option", { value: String(dv), texte: dv ? `${fmt(pasGrille() / dv)} mm` : ts("pas_libre") })));
  pas.value = String(S.division);
  $s("#es-zoom").textContent = ts("e_zoom", { z: Math.round(S.vue.echelle / 12 * 100) });
  $s("#es-nb").textContent = S.sel.size ? ts("e_sel", { n: S.sel.size }) : "";
  const e = $s("#es-enregistre");
  e.textContent = S.modifie ? `● ${ts("e_modifie")}` : S.origine ? ts("e_enregistre") : ts("e_nouveau");
  e.classList.toggle("es-modifie", S.modifie);
}

function afficherTete() {
  $s("#es-sous-titre").textContent = [ts("profil", { p: S.profil }),
    !S.ecriture ? ts("refus_lecture") : S.info.ecriture_profil ? ts("ecrit_dans", { f: S.info.fichier }) : ts("lecture_seule", { r: S.info.raison || "" })].join(" · ");
  $s("#es-nom").textContent = S.sym.code || ts("sans_nom");
  const o = S.origine;
  $s("#es-origine").textContent = !o ? ts("origine_nouveau", { f: S.info.fichier })
    : o.nature === "base" ? ts("origine_base") : ts(`origine_${o.nature}`, { f: o.nature === "surcharge" ? o.original : o.fichier });
}

// --- Liste des symboles ---------------------------------------------------------------------------------------

function texteLangue(textes) {
  return textes?.[S.langue] || textes?.fr || Object.values(textes || {})[0] || "";
}

function afficherListe() {
  const ul = $s("#es-liste");
  if (!ul) return;
  const q = S.filtre.trim().toLowerCase();
  const trouves = S.info.symboles.filter((x) => !q || x.code.toLowerCase().includes(q) || Object.values(x.nom || {}).some((n) => String(n).toLowerCase().includes(q)));
  ul.replaceChildren(...trouves.map((x) => {
    const b = x.apercu?.boite || [0, 0, 10, 10];
    const vignette = sv("svg", { class: "es-vignette", viewBox: `${b[0] - 1} ${b[1] - 1} ${b[2] + 2} ${b[3] + 2}`, "aria-hidden": "true" });
    const g = sv("g", { fill: "none", stroke: "currentColor", "stroke-width": ".5", "stroke-linecap": "round" });
    g.innerHTML = x.apercu?.contenu || "";  // réécrit par la liste blanche du serveur (svg.contenu_sur)
    vignette.append(g);
    const choisi = S.origine?.code === x.code;
    return h("li", { role: "option", tabindex: "0", class: choisi ? "choisi" : "", "aria-selected": choisi ? "true" : "false",
                     onclick: () => ouvrirSymbole(x.code),
                     oncontextmenu: (ev) => { ev.preventDefault(); menuSymbole(x, { x: ev.clientX, y: ev.clientY }); },
                     onkeydown: (ev) => {
                       if (ev.key === "Enter") { ev.preventDefault(); ouvrirSymbole(x.code); }
                       if (ev.key === "ContextMenu" || (ev.key === "F10" && ev.shiftKey)) {
                         ev.preventDefault(); ev.stopPropagation();
                         const r = ev.currentTarget.getBoundingClientRect();
                         menuSymbole(x, { x: r.left + 24, y: r.bottom - 4 }, true);
                       }
                     } },
      h("span", { class: "at-cle mono" }, vignette, x.code),
      h("span", { class: "at-categorie" }, x.nature !== "fichier" ? h("span", { class: `at-badge ${x.nature === "surcharge" ? "surcharge" : ""}`, texte: ts(`badge_${x.nature}`) }) : null),
      h("span", { class: "at-designation", texte: texteLangue(x.nom) }));
  }));
  if (!trouves.length) ul.append(h("li", { class: "at-vide", texte: ts("aucun_symbole") }));
}

/** Menu contextuel d'un symbole de la liste (§ 5 : le symbole en tête, « Ouvrir » en gras, « Supprimer » en dernier). */
function menuSymbole(x, position, clavier = false) {
  const ecrire = peutEcrire();
  const raison = etatAction({ ecriture: true }).raison;
  const o = { code: x.code, nature: x.nature, fichier: x.fichier, original: x.fichier };
  const entrees = [
    { libelle: ts("a_ouvrir"), faire: () => ouvrirSymbole(x.code) },
    { libelle: ts("a_copier_sous"), faire: async () => { await ouvrirSymbole(x.code); if (S.origine?.code === x.code) copierSymbole(); } },
  ];
  if (x.nature === "surcharge") entrees.push("|", { libelle: ts("a_original"), actif: ecrire, raison, faire: () => supprimerSymbole(o) });
  if (x.nature === "editeur") entrees.push("|", { libelle: ts("a_supprimer_symbole"), danger: true, actif: ecrire, raison, faire: () => supprimerSymbole(o) });
  S.ouvrirMenu(entrees, position, { contexte: true, focus: clavier ? "premier" : null, entete: { titre: x.code, sous: x.fichier || ts(`badge_${x.nature}`) } });
}

// --- Dessin ---------------------------------------------------------------------------------------------------

function versMm(ev) {
  const svg = $s("#es-svg");
  const m = svg.getScreenCTM();
  if (!m) return [0, 0];
  const p = new DOMPoint(ev.clientX, ev.clientY).matrixTransform(m.inverse());
  return [p.x, p.y];
}

function ajuster() {
  const svg = S.hote.querySelector("#es-svg");
  const b = S.boiteAuto ? boiteAuto() : S.boite;
  const l = svg?.clientWidth || 800, ht = svg?.clientHeight || 600;
  S.vue.cx = b[0] + b[2] / 2;
  S.vue.cy = b[1] + b[3] / 2;
  S.vue.echelle = Math.max(2, Math.min(40, Math.min(l / (b[2] + 20), ht / (b[3] + 20))));
}

function zoomer(facteur, autour = null) {
  const e = Math.max(1.5, Math.min(120, S.vue.echelle * facteur));
  if (autour) {  // le point sous le curseur reste en place
    S.vue.cx = autour[0] + (S.vue.cx - autour[0]) * S.vue.echelle / e;
    S.vue.cy = autour[1] + (S.vue.cy - autour[1]) * S.vue.echelle / e;
  }
  S.vue.echelle = e;
  dessiner();
  afficherBarreEtat();
}

function elementForme(f) {
  const style = { ...(f.attrs || {}) };
  switch (f.type) {
    case "ligne": return sv("line", { x1: f.x1, y1: f.y1, x2: f.x2, y2: f.y2, ...style });
    case "rectangle": return sv("rect", { x: f.x, y: f.y, width: f.l, height: f.h, ...style });
    case "cercle": return sv("circle", { cx: f.cx, cy: f.cy, r: f.r, ...style });
    case "arc": return sv("path", { d: cheminArc(f), ...style });
    case "polyligne": return sv(f.ferme ? "polygon" : "polyline", { points: f.points.map((p) => `${p[0]},${p[1]}`).join(" "), ...style });
    case "texte": {
      const el = sv("text", { x: f.x, y: f.y, "font-size": f.taille, stroke: "none", fill: ENCRE, "font-family": "sans-serif", ...style });
      el.textContent = f.texte;
      return el;
    }
    default: {
      const g = sv("g");
      g.innerHTML = f.svg;  // réécrit par la liste blanche du serveur (dessin_symbole)
      return g;
    }
  }
}

function elementPort(p, i, px) {
  const [dx, dy] = VECTEUR[p.direction] || [0, -1];
  const g = sv("g", { class: `es-port${S.sel.has(p) ? " choisi" : ""}`, "data-p": i });
  const nom = sv("text", { x: p.x + dx * 2.5 + (dx ? dx * 4 * px : 7 * px), y: p.y + dy * 2.5 + (dx ? -5 * px : 4 * px), "font-size": 12 * px, "text-anchor": dx < 0 ? "end" : "start" });
  nom.textContent = p.nom;
  g.append(sv("line", { x1: p.x, y1: p.y, x2: p.x + dx * 2.5, y2: p.y + dy * 2.5 }), sv("circle", { cx: p.x, cy: p.y, r: 4.5 * px }), nom,
    sv("circle", { class: "es-cible", cx: p.x, cy: p.y, r: 9 * px }));
  return g;
}

function dessiner() {
  const svg = $s("#es-svg");
  if (!svg) return;
  const l = (svg.clientWidth || 800) / S.vue.echelle, ht = (svg.clientHeight || 600) / S.vue.echelle;
  const x0 = S.vue.cx - l / 2, y0 = S.vue.cy - ht / 2;
  svg.setAttribute("viewBox", `${x0} ${y0} ${l} ${ht}`);
  const px = 1 / S.vue.echelle;  // un pixel, en mm
  const fond = sv("g", { class: "es-fond" }, sv("rect", { class: "es-papier", x: x0, y: y0, width: l, height: ht }));
  const g = pasGrille();
  if (S.grilleVisible && g * S.vue.echelle >= 5) {
    let d = "";
    for (let x = Math.ceil(x0 / g) * g; x <= x0 + l; x += g) d += `M${arr(x)} ${y0}V${y0 + ht}`;
    for (let y = Math.ceil(y0 / g) * g; y <= y0 + ht; y += g) d += `M${x0} ${arr(y)}H${x0 + l}`;
    fond.append(sv("path", { class: "es-grille", d }));
  }
  const titre = sv("title");
  titre.textContent = ts("origine");
  fond.append(sv("path", { class: "es-axe", d: `M${x0} 0H${x0 + l}M0 ${y0}V${y0 + ht}` }),
    sv("g", { class: "es-origine" }, titre, sv("circle", { cx: 0, cy: 0, r: 5 * px }), sv("path", { d: `M${-9 * px} 0H${9 * px}M0 ${-9 * px}V${9 * px}` })),
    sv("rect", { class: "es-cadre", x: S.boite[0], y: S.boite[1], width: S.boite[2], height: S.boite[3] }));
  const formes = sv("g", { class: "es-formes", fill: "none", stroke: ENCRE, "stroke-width": ".35", "stroke-linecap": "round" });
  const cibles = sv("g", { class: "es-cibles" });
  const surbrillance = sv("g", { class: "es-surbrillance" });
  svg.replaceChildren(fond, formes);
  S.formes.forEach((f, i) => {
    const el = elementForme(f);
    formes.append(el);
    let cible;
    if (f.type === "texte" || f.type === "brut") {
      let b = null;
      try { b = el.getBBox(); } catch { /* pas encore affiché */ }
      if (f.type === "brut" && b) S.boitesBrut.set(f, { x: b.x, y: b.y, l: b.width, h: b.height });
      cible = sv("rect", { x: b?.x ?? 0, y: b?.y ?? 0, width: Math.max(b?.width ?? 0, 2 * px), height: Math.max(b?.height ?? 0, 2 * px), class: "es-cible plein" });
    } else {
      cible = elementForme({ ...f, attrs: {} });
      cible.setAttribute("class", `es-cible${f.attrs?.fill && f.attrs.fill !== "none" ? " plein" : ""}`);
    }
    cible.dataset.f = i;
    cibles.append(cible);
    if (S.sel.has(f)) {
      const s = f.type === "texte" || f.type === "brut" ? cible.cloneNode() : elementForme({ ...f, attrs: {} });
      s.setAttribute("class", "es-choisi");
      surbrillance.append(s);
    }
  });
  const ports = sv("g", { class: "es-ports" }, S.ports.map((p, i) => elementPort(p, i, px)));
  const dessus = sv("g", { class: "es-dessus" });
  const seule = S.sel.size === 1 ? formesChoisies()[0] : null;
  if (seule && S.outil === "selection") {
    poignees(seule).forEach((p, i) => dessus.append(sv("circle", { class: "es-poignee", cx: p.x, cy: p.y, r: 4.5 * px, "data-poignee": i })));
  }
  const apercu = elementApercu(px);
  if (apercu) dessus.append(apercu);
  if (S.cadreSel) {
    const c = S.cadreSel;
    dessus.append(sv("rect", { class: "es-rect-sel", x: Math.min(c.x0, c.x1), y: Math.min(c.y0, c.y1), width: Math.abs(c.x1 - c.x0), height: Math.abs(c.y1 - c.y0) }));
  }
  svg.append(surbrillance, ports, cibles, dessus);
  // Les ports passent devant les cibles des formes : un port posé sur un trait se saisit d'abord.
  cibles.append(...[...ports.querySelectorAll(".es-cible")].map((c) => { const k = c.cloneNode(); k.dataset.p = c.parentNode.dataset.p; return k; }));
}

/** Tracé en cours (outil de dessin) : la forme telle qu'elle serait créée au point du curseur. */
function elementApercu(px) {
  const t = S.trace, c = S.pointeur;
  if (!t) {
    if (S.outil !== "selection" && c) return sv("circle", { class: "es-viseur", cx: c[0], cy: c[1], r: 3 * px });
    return null;
  }
  const g = sv("g", { class: "es-apercu" });
  const f = formeDuTrace(c || t.points.at(-1), true);
  if (f) g.append(elementForme({ ...f, attrs: {} }));
  if (S.outil === "arc" && t.points.length >= 1 && c) g.append(sv("line", { x1: t.points[0][0], y1: t.points[0][1], x2: c[0], y2: c[1], class: "es-rayon" }));
  for (const p of t.points) g.append(sv("circle", { class: "es-viseur", cx: p[0], cy: p[1], r: 3 * px }));
  return g;
}

// --- Outils de dessin ---------------------------------------------------------------------------------------------

function choisirOutil(outil) {
  S.outil = outil;
  S.trace = null;
  if (outil !== "selection") S.sel = new Set();
  dessiner();
  afficherPanneau();
  afficherBarres();
  $s("#es-svg")?.focus({ preventScroll: true });
}

/** Échap : abandonne le tracé, sinon revient à la sélection, sinon vide la sélection. Faux s'il n'y avait rien. */
function echapper() {
  if (menuOuvert()) { S.fermerMenus(); return true; }
  if (S.trace) { S.trace = null; dessiner(); return true; }
  if (S.outil !== "selection") { choisirOutil("selection"); return true; }
  if (S.sel.size) { S.sel = new Set(); rafraichir(); return true; }
  return false;
}

const styleParDefaut = (type) => (["rectangle", "cercle", "arc", "polyligne"].includes(type) ? { fill: "none" } : {});

/** Forme que donnerait le tracé en cours avec `p` pour dernier point ; `apercu` : même incomplète (arc sans fin). */
function formeDuTrace(p, apercu = false) {
  const t = S.trace;
  if (!t || !p) return null;
  const [a, b] = t.points;
  const attrs = styleParDefaut(S.outil);
  switch (S.outil) {
    case "ligne": return a[0] === p[0] && a[1] === p[1] ? null : { type: "ligne", x1: a[0], y1: a[1], x2: p[0], y2: p[1], attrs };
    case "rectangle": return a[0] === p[0] || a[1] === p[1] ? null
      : { type: "rectangle", x: Math.min(a[0], p[0]), y: Math.min(a[1], p[1]), l: arr(Math.abs(p[0] - a[0])), h: arr(Math.abs(p[1] - a[1])), attrs };
    case "cercle": { const r = arr(Math.hypot(p[0] - a[0], p[1] - a[1])); return r > 0 ? { type: "cercle", cx: a[0], cy: a[1], r, attrs } : null; }
    case "arc": {
      if (!b) { const r = arr(Math.hypot(p[0] - a[0], p[1] - a[1])); return apercu && r > 0 ? { type: "cercle", cx: a[0], cy: a[1], r, attrs } : null; }
      const r = arr(Math.hypot(b[0] - a[0], b[1] - a[1])), a1 = angleDe(a[0], a[1], b[0], b[1]), a2 = angleDe(a[0], a[1], p[0], p[1]);
      return r > 0 && a1 !== a2 ? { type: "arc", cx: a[0], cy: a[1], r, a1, a2, attrs } : null;
    }
    case "polyligne": {
      const pts = apercu ? [...t.points, p] : t.points;
      return pts.length >= 2 ? { type: "polyligne", points: pts.map((q) => [q[0], q[1]]), ferme: false, attrs } : null;
    }
    default: return null;
  }
}

function ajouterForme(f) {
  marquer();
  S.formes.push(f);
  S.sel = new Set([f]);
  S.trace = null;
  rafraichir();
}

function finirPolyligne(ferme = false) {
  const t = S.trace;
  if (!t) return;
  // le double-clic a posé deux fois le dernier sommet : les sommets confondus à la suite sont retirés
  const pts = t.points.filter((p, i) => i === 0 || p[0] !== t.points[i - 1][0] || p[1] !== t.points[i - 1][1]);
  S.trace = null;
  if (pts.length < 2) { dessiner(); return; }
  ajouterForme({ type: "polyligne", points: pts, ferme: ferme && pts.length >= 3, attrs: styleParDefaut("polyligne") });
}

function prochainPort(x, y) {
  const definition = S.info.definitions.find((d) => d.code === S.sym.definition);
  const pris = new Set(S.ports.map((p) => p.point)), noms = new Set(S.ports.map((p) => p.nom));
  const point = (definition?.points || []).find((p) => !pris.has(p)) || definition?.points?.[0] || "";
  let nom = point && !noms.has(point) ? point : "";
  for (let n = 1; !nom; n++) if (!noms.has(String(n))) nom = String(n);
  // direction : le côté du dessin où le port se trouve (vers l'extérieur)
  const b = boiteDe(S.formes);
  let direction = "haut";
  if (b) {
    const cx = (b.x0 + b.x1) / 2, cy = (b.y0 + b.y1) / 2, rx = (x - cx) / Math.max(b.x1 - b.x0, 1), ry = (y - cy) / Math.max(b.y1 - b.y0, 1);
    direction = Math.abs(rx) > Math.abs(ry) ? (rx < 0 ? "gauche" : "droite") : (ry <= 0 ? "haut" : "bas");
  }
  return { nom, x, y, direction, point };
}

async function clicOutil(p) {
  const t = S.trace;
  switch (S.outil) {
    case "texte": {
      const v = await S.saisir({ titre: ts("a_texte"), champs: [{ nom: "texte", libelle: ts("saisir_texte"), valeur: "" }] });
      const texte = v?.texte?.trim();
      if (texte) ajouterForme({ type: "texte", x: p[0], y: p[1], texte, taille: 2.5, attrs: {} });
      return;
    }
    case "port": {
      const g = pasGrille(), x = accrocher(p[0], g), y = accrocher(p[1], g);
      if (S.ports.some((q) => q.x === x && q.y === y)) return;  // deux ports au même endroit : refusé par la bibliothèque
      marquer();
      const port = prochainPort(x, y);
      S.ports.push(port);
      S.sel = new Set([port]);
      rafraichir();
      return;
    }
    case "polyligne":
      if (!t) S.trace = { points: [p] };
      else if (t.points.length >= 3 && p[0] === t.points[0][0] && p[1] === t.points[0][1]) { finirPolyligne(true); return; }
      else t.points.push(p);
      break;
    case "arc":
      if (!t) S.trace = { points: [p] };
      else if (t.points.length === 1) { if (p[0] !== t.points[0][0] || p[1] !== t.points[0][1]) t.points.push(p); }
      else { const f = formeDuTrace(p); if (f) { ajouterForme(f); return; } }
      break;
    default:
      if (!t) S.trace = { points: [p], appui: true };
      else { const f = formeDuTrace(p); if (f) { ajouterForme(f); return; } }
  }
  dessiner();
}

// --- Souris -------------------------------------------------------------------------------------------------------

function appui(ev) {
  const svg = ev.currentTarget;
  svg.focus({ preventScroll: true });
  S.fermerMenus?.();
  const brut = versMm(ev);
  if (ev.button === 1 || (ev.button === 0 && ev.altKey)) {  // bouton du milieu, ou Alt + glisser : déplacer la vue
    ev.preventDefault();
    svg.setPointerCapture(ev.pointerId);
    S.glisser = { genre: "vue", x: ev.clientX, y: ev.clientY, cx: S.vue.cx, cy: S.vue.cy };
    return;
  }
  if (ev.button !== 0) return;
  const p = [accrocher(brut[0]), accrocher(brut[1])];
  if (S.outil !== "selection") { clicOutil(p).catch((e) => S.message(e.message, true)); return; }
  svg.setPointerCapture(ev.pointerId);
  const cible = ev.target.closest?.("[data-poignee],[data-p],[data-f]");
  if (cible?.dataset.poignee !== undefined) {
    const f = formesChoisies()[0];
    S.glisser = { genre: "poignee", vers: poignees(f)[Number(cible.dataset.poignee)].vers, marque: false };
    return;
  }
  const objet = cible ? (cible.dataset.p !== undefined ? S.ports[Number(cible.dataset.p)] : S.formes[Number(cible.dataset.f)]) : null;
  if (objet) {
    if (ev.shiftKey) { if (S.sel.has(objet)) S.sel.delete(objet); else S.sel.add(objet); }
    else if (!S.sel.has(objet)) S.sel = new Set([objet]);
    S.glisser = { genre: "deplacer", depart: brut, fait: [0, 0], marque: false };
    rafraichir();
    return;
  }
  S.glisser = { genre: "cadre", ajout: ev.shiftKey };
  S.cadreSel = { x0: brut[0], y0: brut[1], x1: brut[0], y1: brut[1] };
}

function mouvement(ev) {
  const brut = versMm(ev);
  const g = S.glisser;
  if (g?.genre === "vue") {
    S.vue.cx = g.cx - (ev.clientX - g.x) / S.vue.echelle;
    S.vue.cy = g.cy - (ev.clientY - g.y) / S.vue.echelle;
    dessiner();
    return;
  }
  const pas = S.outil === "port" ? pasGrille() : pasAccrochage();
  const p = [accrocher(brut[0], pas), accrocher(brut[1], pas)];
  S.curseur = p;
  S.pointeur = p;
  afficherBarreEtat();
  if (!g) { if (S.outil !== "selection") dessiner(); return; }
  if (g.genre === "poignee") {
    if (!g.marque) { marquer(); g.marque = true; }
    g.vers(p[0], p[1]);
    rafraichirDessin();
  } else if (g.genre === "deplacer") {
    // un port reste sur la grille : la sélection qui en contient un se déplace par pas de grille
    const pasD = portsChoisis().length ? pasGrille() : pasAccrochage();
    const dx = accrocher(brut[0] - g.depart[0], pasD), dy = accrocher(brut[1] - g.depart[1], pasD);
    if (dx === g.fait[0] && dy === g.fait[1]) return;
    if (!g.marque) { marquer(); g.marque = true; }
    for (const o of S.sel) deplacer(o, dx - g.fait[0], dy - g.fait[1]);
    g.fait = [dx, dy];
    rafraichirDessin();
  } else if (g.genre === "cadre") {
    S.cadreSel.x1 = brut[0];
    S.cadreSel.y1 = brut[1];
    dessiner();
  }
}

/** Pendant un glisser : le dessin seul (le panneau se réécrit au relâcher, pour ne pas perdre le focus d'un champ). */
function rafraichirDessin() {
  if (S.boiteAuto) S.boite = boiteAuto();
  dessiner();
}

function relache(ev) {
  const g = S.glisser;
  S.glisser = null;
  if (ev.currentTarget.hasPointerCapture?.(ev.pointerId)) ev.currentTarget.releasePointerCapture(ev.pointerId);
  if (S.outil !== "selection") {
    // appuyer, glisser, relâcher vaut deux clics pour une ligne, un rectangle ou un cercle
    const t = S.trace;
    if (ev.button === 0 && t?.appui && ["ligne", "rectangle", "cercle"].includes(S.outil)) {
      t.appui = false;
      const brut = versMm(ev), f = formeDuTrace([accrocher(brut[0]), accrocher(brut[1])]);
      if (f) ajouterForme(f);
    }
    return;
  }
  if (!g) return;
  if (g.genre === "cadre") {
    const c = S.cadreSel;
    S.cadreSel = null;
    const x0 = Math.min(c.x0, c.x1), x1 = Math.max(c.x0, c.x1), y0 = Math.min(c.y0, c.y1), y1 = Math.max(c.y0, c.y1);
    const trouves = x1 - x0 < 2 / S.vue.echelle && y1 - y0 < 2 / S.vue.echelle ? [] : [...S.formes, ...S.ports].filter((o) => {
      const b = boiteDe([o]);
      return b && b.x0 <= x1 && b.x1 >= x0 && b.y0 <= y1 && b.y1 >= y0;
    });
    S.sel = new Set(g.ajout ? [...S.sel, ...trouves] : trouves);
  }
  rafraichir();
}

// --- Édition ------------------------------------------------------------------------------------------------------

function supprimerSelection() {
  if (!S.sel.size) return;
  marquer();
  S.formes = S.formes.filter((f) => !S.sel.has(f));
  S.ports = S.ports.filter((p) => !S.sel.has(p));
  S.sel = new Set();
  rafraichir();
}

function copier() {
  if (!S.sel.size) return;
  S.presse = JSON.stringify({ formes: formesChoisies(), ports: portsChoisis() });
  S.decalage = 0;
  afficherBarres();
}

function nomLibre(nom, pris) {
  if (!pris.has(nom)) return nom;
  const m = /^(.*?)(\d+)$/.exec(nom);
  for (let n = m ? Number(m[2]) + 1 : 2; ; n++) {
    const essai = `${m ? m[1] : nom}${n}`;
    if (!pris.has(essai)) return essai;
  }
}

function coller() {
  if (!S.presse) return;
  marquer();
  const d = JSON.parse(S.presse), g = pasGrille();
  S.decalage = (S.decalage || 0) + g;
  const pris = new Set(S.ports.map((p) => p.nom));
  for (const p of d.ports) { p.nom = nomLibre(p.nom, pris); pris.add(p.nom); }
  for (const o of [...d.formes, ...d.ports]) deplacer(o, S.decalage, S.decalage);
  S.formes.push(...d.formes);
  S.ports.push(...d.ports);
  S.sel = new Set([...d.formes, ...d.ports]);
  if (S.outil !== "selection") S.outil = "selection";
  rafraichir();
}

function ordonner(devant) {
  const choisies = formesChoisies();
  if (!choisies.length) return;
  marquer();
  const autres = S.formes.filter((f) => !S.sel.has(f));
  S.formes = devant ? [...autres, ...choisies] : [...choisies, ...autres];
  rafraichir();
}

function deplacerSelection(dx, dy) {
  if (!S.sel.size) return;
  const pas = portsChoisis().length ? pasGrille() : pasAccrochage();
  marquer();
  for (const o of S.sel) deplacer(o, dx * pas, dy * pas);
  rafraichir();
}

// --- Clavier, menus -----------------------------------------------------------------------------------------------

function clavier(ev) {
  if (ev.defaultPrevented || ev.target.closest?.("#menus")) return;
  const champ = ["INPUT", "SELECT", "TEXTAREA"].includes(ev.target.tagName);
  const ctrl = ev.ctrlKey || ev.metaKey;
  if (ev.key === "F10" && !ev.shiftKey && !ctrl && !ev.altKey) {  // F10 : la barre de menus
    ev.preventDefault();
    S.hote.querySelector(".barre-menus-fenetre button")?.focus();
    return;
  }
  if ((ev.key === "ContextMenu" || (ev.key === "F10" && ev.shiftKey)) && !champ) {  // menu contextuel au clavier (§ 5)
    ev.preventDefault();
    ev.stopPropagation();
    menuContextuel(null);
    return;
  }
  if (ctrl && !ev.altKey) {
    const combo = `Ctrl+${ev.key.length === 1 ? ev.key.toUpperCase() : ev.key}`;
    const id = ev.key.toLowerCase() === "z" && ev.shiftKey ? "retablir" : Object.keys(ACTIONS).find((k) => ACTIONS[k].touche === combo);
    if (!id || (champ && id !== "enregistrer")) return;  // dans un champ : Ctrl+C, Ctrl+Z… restent ceux du champ
    ev.preventDefault();
    if (etatAction(ACTIONS[id]).actif) executer(id);
    return;
  }
  if (champ || ev.altKey) return;
  if (S.outil === "polyligne" && S.trace) {
    if (ev.key === "Enter") { ev.preventDefault(); finirPolyligne(); return; }
    if (ev.key === "Backspace") { ev.preventDefault(); S.trace.points.pop(); if (!S.trace.points.length) S.trace = null; dessiner(); return; }
  }
  const fleche = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[ev.key];
  if (fleche && S.sel.size && !ev.target.closest?.("[role=menubar], [role=listbox], button")) { ev.preventDefault(); deplacerSelection(...fleche); return; }
  if ((ev.key === "Delete" || ev.key === "Backspace") && S.sel.size && !ev.target.closest?.("button, [role=listbox]")) { ev.preventDefault(); supprimerSelection(); return; }
  if (ev.target.closest?.("[role=listbox], [role=menubar]")) return;
  const k = ev.key.length === 1 ? ev.key.toUpperCase() : ev.key;
  const id = Object.keys(ACTIONS).find((x) => ACTIONS[x].touche === k);
  if (id && id !== "guide") { ev.preventDefault(); if (etatAction(ACTIONS[id]).actif) executer(id); }
}

const menuOuvert = () => !!document.querySelector("#menus .menu");

function ouvrirMenuBarre(bouton, m, focus = null) {
  S.ouvrirMenu(m.entrees.map(entreeMenu), bouton, { etiquette: ts(m.cle), focus });
  bouton.setAttribute("aria-expanded", "true");
}

function basculerMenu(bouton, m) {
  if (bouton.getAttribute("aria-expanded") === "true") S.fermerMenus();
  else ouvrirMenuBarre(bouton, m);
}

function toucheBarre(ev, m) {
  const boutons = [...S.hote.querySelectorAll(".barre-menus-fenetre button")];
  const i = boutons.indexOf(ev.currentTarget);
  if (ev.key === "ArrowRight" || ev.key === "ArrowLeft") {
    ev.preventDefault();
    ev.stopPropagation();
    boutons[(i + (ev.key === "ArrowRight" ? 1 : -1) + boutons.length) % boutons.length].focus();
  } else if (ev.key === "ArrowDown" || ev.key === "Enter" || ev.key === " ") {
    ev.preventDefault();
    ev.stopPropagation();
    ouvrirMenuBarre(ev.currentTarget, m, "premier");
  }
}

/** Menu contextuel du dessin (§ 5) : l'objet visé en tête, l'action principale d'abord, « Supprimer » en dernier.
 *  `ev` : le clic droit (qui sélectionne l'objet s'il ne l'était pas) ; nul : au clavier, sur la sélection. */
function menuContextuel(ev) {
  let position;
  if (ev) {
    const cible = ev.target.closest?.("[data-p],[data-f]");
    const objet = cible ? (cible.dataset.p !== undefined ? S.ports[Number(cible.dataset.p)] : S.formes[Number(cible.dataset.f)]) : null;
    if (objet && !S.sel.has(objet)) { S.sel = new Set([objet]); S.outil = "selection"; S.trace = null; rafraichir(); }
    if (!objet && S.sel.size) { S.sel = new Set(); rafraichir(); }
    position = { x: ev.clientX, y: ev.clientY };
  } else {
    const r = $s("#es-svg").getBoundingClientRect(), b = boiteDe([...S.sel]);
    position = b ? { x: r.left + ((b.x0 + b.x1) / 2 - (S.vue.cx - r.width / S.vue.echelle / 2)) * S.vue.echelle,
                     y: r.top + ((b.y0 + b.y1) / 2 - (S.vue.cy - r.height / S.vue.echelle / 2)) * S.vue.echelle }
      : { x: r.left + r.width / 2, y: r.top + r.height / 2 };
  }
  const choisis = [...S.sel];
  let entrees, entete;
  if (!choisis.length) {
    entete = { titre: S.sym.code || ts("sans_nom"), sous: ts("titre"), mono: false };
    entrees = ["coller", { libelle: ts("a_inserer"), sous: OUTILS.slice(1).map(entreeMenu) }, "|", "tout", "ajuster"].map(entreeMenu);
  } else if (choisis.length === 1 && estPort(choisis[0])) {
    const p = choisis[0];
    const definition = S.info.definitions.find((d) => d.code === S.sym.definition);
    entete = { titre: p.nom, sous: `${ts("a_port")} · ${p.point}` };
    entrees = [
      { libelle: ts("a_renommer"), detail: "F2", faire: () => viserChamp("#es-port-nom") },
      { libelle: ts("direction"), sous: DIRECTIONS.map((d) => ({ libelle: ts(`d_${d}`), coche: p.direction === d, groupe: "direction",
                                                                faire: () => { marquer(); p.direction = d; rafraichir(); } })) },
      { libelle: ts("point"), sous: (definition?.points || []).map((pt) => ({ libelle: pt, coche: p.point === pt, groupe: "point", mono: true,
                                                                             faire: () => { marquer(); p.point = pt; rafraichir(); } })) },
      "|", "copier", "dupliquer", "|", "supprimer"].map(entreeMenu);
  } else {
    const un = choisis.length === 1 ? choisis[0] : null;
    entete = un ? { titre: ts(`f_${un.type}`), sous: un.type === "texte" ? un.texte : "", mono: false } : { titre: ts("n_objets", { n: choisis.length }), mono: false };
    entrees = [{ libelle: ts("a_proprietes"), faire: () => viserChamp("#es-panneau input, #es-panneau select") }, "|", "copier", "dupliquer", "|",
               "premier_plan", "arriere_plan", "|", "supprimer"].map(entreeMenu);
  }
  S.ouvrirMenu(entrees, position, { contexte: true, focus: ev ? null : "premier", entete });
}

function viserChamp(selecteur) {
  const c = $s(selecteur);
  c?.focus();
  c?.select?.();
}

// --- Panneau de droite : sélection, symbole, ports ---------------------------------------------------------------

function champ(libelle, controle, aide = "") {
  return h("label", { class: "at-champ" }, h("span", { class: "at-libelle", texte: libelle }), controle, aide ? h("span", { class: "at-unite es-aide-champ", texte: aide }) : null);
}

/** Champ de nombre : la valeur s'applique à la validation du champ (Entrée, Tab), un pas d'annulation à la fois. */
function champNombre(libelle, valeur, appliquer, { min = null, id = null } = {}) {
  const i = h("input", { type: "text", inputmode: "decimal", class: "mono", value: fmt(valeur).replace(/\s/g, ""), id,
                         onchange: () => {
                           const v = nombre(i.value);
                           if (v === null || (min !== null && v < min)) { i.value = fmt(valeur); return; }
                           marquer();
                           appliquer(arr(v));
                           rafraichir();
                         } });
  return champ(libelle, i);
}

function champTexte(libelle, valeur, appliquer, { id = null, aide = "", cle = null, mono = false, apres = null } = {}) {
  const i = h("input", { type: "text", value: valeur ?? "", id, class: mono ? "mono" : "",
                         oninput: () => { marquer(cle || `champ:${libelle}`); appliquer(i.value); (apres || apresSaisie)(); } });
  return champ(libelle, i, aide);
}

/** Après une saisie de texte : le dessin et les barres suivent, le panneau n'est pas réécrit (le champ garde le focus). */
function apresSaisie() {
  dessiner();
  afficherTete();
  afficherBarreEtat();
}

function champListe(libelle, valeur, options, appliquer, { id = null } = {}) {
  const s = h("select", { id, onchange: () => { marquer(); appliquer(s.value); rafraichir(); } }, ...options.map((o) => h("option", { value: o.valeur, texte: o.libelle })));
  s.value = valeur ?? "";
  return champ(libelle, s);
}

function champTrait(f) {
  const actuel = f.attrs["stroke-dasharray"] ?? null;
  const connu = Object.keys(TRAITS).find((k) => TRAITS[k] === actuel);
  const options = Object.keys(TRAITS).map((k) => ({ valeur: k, libelle: ts(`t_${k}`) }));
  if (!connu) options.push({ valeur: "autre", libelle: ts("t_autre", { v: actuel }) });
  return champListe(ts("trait"), connu || "autre", options, (v) => {
    if (v === "autre") return;
    if (TRAITS[v]) f.attrs["stroke-dasharray"] = TRAITS[v]; else delete f.attrs["stroke-dasharray"];
  });
}

function casePlein(f) {
  const plein = !!f.attrs.fill && f.attrs.fill !== "none";
  return h("label", { class: "at-case" }, h("input", { type: "checkbox", checked: plein, onchange: (ev) => { marquer(); f.attrs.fill = ev.target.checked ? ENCRE : "none"; rafraichir(); } }), ts("plein"));
}

function proprietesForme(f) {
  const n = (libelle, cle, options) => champNombre(libelle, f[cle], (v) => { f[cle] = v; }, options);
  const grille = (...c) => h("div", { class: "at-grille" }, ...c);
  switch (f.type) {
    case "ligne": return [grille(n("x1", "x1"), n("y1", "y1"), n("x2", "x2"), n("y2", "y2")), champTrait(f)];
    case "rectangle": return [grille(n("x", "x"), n("y", "y"), n(ts("largeur"), "l", { min: 0.01 }), n(ts("hauteur"), "h", { min: 0.01 })), champTrait(f), casePlein(f)];
    case "cercle": return [grille(n(ts("centre_x"), "cx"), n(ts("centre_y"), "cy"), n(ts("rayon"), "r", { min: 0.01 })), champTrait(f), casePlein(f)];
    case "arc": return [grille(n(ts("centre_x"), "cx"), n(ts("centre_y"), "cy"), n(ts("rayon"), "r", { min: 0.01 })),
                        grille(champNombre(ts("angle_debut"), f.a1, (v) => { if (((v % 360) + 360) % 360 !== f.a2) f.a1 = ((v % 360) + 360) % 360; }),
                               champNombre(ts("angle_fin"), f.a2, (v) => { if (((v % 360) + 360) % 360 !== f.a1) f.a2 = ((v % 360) + 360) % 360; })), champTrait(f)];
    case "polyligne": return [h("label", { class: "at-case" }, h("input", { type: "checkbox", checked: f.ferme, disabled: f.points.length < 3,
                                                                           onchange: (ev) => { marquer(); f.ferme = ev.target.checked; rafraichir(); } }), ts("ferme")),
                              champTrait(f), casePlein(f)];
    case "texte": return [champTexte(ts("texte"), f.texte, (v) => { if (v.trim()) f.texte = v; }, { cle: "texte-forme" }),
                          grille(n("x", "x"), n("y", "y"), champNombre(ts("taille"), f.taille ?? 3, (v) => { f.taille = v; }, { min: 0.1 }),
                                 champListe(ts("ancre"), f.attrs["text-anchor"] || "start", ["start", "middle", "end"].map((a) => ({ valeur: a, libelle: ts(`an_${a}`) })),
                                            (v) => { if (v === "start") delete f.attrs["text-anchor"]; else f.attrs["text-anchor"] = v; }))];
    default: return [h("p", { class: "es-note", texte: ts("brut_aide") })];
  }
}

function optionsPoints(valeur) {
  const definition = S.info.definitions.find((d) => d.code === S.sym.definition);
  const points = definition?.points || [];
  return [...points.map((p) => ({ valeur: p, libelle: p })), ...(valeur && !points.includes(valeur) ? [{ valeur, libelle: ts("point_inconnu", { p: valeur }) }] : [])];
}

function proprietesPort(p) {
  const g = pasGrille();
  return [
    champTexte(ts("nom_port"), p.nom, (v) => { if (v.trim()) p.nom = v.trim().slice(0, 40); }, { id: "es-port-nom", cle: "port-nom", mono: true }),
    h("div", { class: "at-grille" },
      champNombre("x", p.x, (v) => { p.x = accrocher(v, g); }), champNombre("y", p.y, (v) => { p.y = accrocher(v, g); }),
      champListe(ts("direction"), p.direction, DIRECTIONS.map((d) => ({ valeur: d, libelle: ts(`d_${d}`) })), (v) => { p.direction = v; }),
      champListe(ts("point"), p.point, optionsPoints(p.point), (v) => { p.point = v; })),
  ];
}

/** Variantes admises d'après les lettres déclarées (la règle de `tableau.schemas.geometrie.variantes_admises`). */
function admisesDe(declarees) {
  const l = new Set(declarees.filter((x) => LETTRES.includes(x)));
  if (!l.size) return [...LETTRES];
  l.add("A");
  if (!LETTRES.slice(4).some((x) => l.has(x))) for (const v of [...l]) l.add(MIROIR[v]);
  return LETTRES.filter((x) => l.has(x));
}

/** Ce qui s'écrit dans `variantes` : la déclaration d'origine si rien n'a changé ; rien pour A à H ; sinon les
 *  lettres droites quand les miroirs en découlent, ou toutes les lettres cochées. */
function variantesDeclarees() {
  const s = S.sym, a = s.admises;
  if (a.join("") === s.admisesOrigine.join("")) return s.variantesOrigine;
  if (a.length === 8) return [];
  const droites = a.filter((x) => MIROIR[x]);
  return admisesDe(droites).join("") === a.join("") ? droites : a;
}

function basculerVariante(lettre, cochee) {
  marquer();
  const l = new Set(S.sym.admises);
  if (cochee) l.add(lettre); else l.delete(lettre);
  l.add("A");
  S.sym.admises = admisesDe(LETTRES.filter((x) => l.has(x)));
  rafraichir();
}

function section(titre, ...contenu) {
  return h("section", { class: "es-section" }, h("h3", { texte: titre }), ...contenu);
}

function afficherPanneau() {
  const z = $s("#es-panneau");
  if (!z) return;
  const actif = document.activeElement?.id && z.contains(document.activeElement) ? document.activeElement.id : null;
  const s = S.sym, choisis = [...S.sel];
  const un = choisis.length === 1 ? choisis[0] : null;
  const selection = !choisis.length ? [h("p", { class: "es-note", texte: ts("rien") })]
    : !un ? [h("p", { class: "es-note", texte: ts("n_objets", { n: choisis.length }) })]
      : [h("p", { class: "es-objet", texte: estPort(un) ? ts("f_port", { n: un.nom }) : ts(`f_${un.type}`) }), ...(estPort(un) ? proprietesPort(un) : proprietesForme(un))];
  const definitions = S.info.definitions.map((d) => ({ valeur: d.code, libelle: texteLangue(d.libelle) ? `${d.code} — ${texteLangue(d.libelle)}` : d.code }));
  if (s.definition && !definitions.some((d) => d.valeur === s.definition)) definitions.unshift({ valeur: s.definition, libelle: s.definition });
  const langues = [...new Set([...(S.info.langues || ["fr"]), ...Object.keys(s.nom)])];
  const symbole = [
    champTexte(ts("code"), s.code, (v) => { s.code = v.trim(); }, { id: "es-code", aide: ts("code_aide"), cle: "code", mono: true }),
    champListe(ts("definition"), s.definition, definitions, (v) => { s.definition = v; }, { id: "es-definition" }),
    ...langues.map((l) => champTexte(ts("nom_langue", { l }), s.nom[l], (v) => { s.nom[l] = v; }, { id: `es-nom-${l}`, cle: `nom-${l}` })),
    champTexte(ts("ref_iec"), s.ref, (v) => { s.ref = v; }, { id: "es-ref", aide: ts("ref_aide"), cle: "ref", mono: true }),
    h("div", { class: "at-grille" },
      champListe(ts("representation"), s.representation, REPRESENTATIONS.map((r) => ({ valeur: r, libelle: ts(`rep_${r}`) })), (v) => { s.representation = v; }),
      champNombre(ts("grille"), s.grille, (v) => { s.grille = v; }, { min: 0.1, id: "es-grille-champ" })),
    h("fieldset", { class: "es-variantes" }, h("legend", { class: "at-libelle", texte: ts("variantes") }),
      ...LETTRES.map((l) => h("label", { class: "at-case" }, h("input", { type: "checkbox", checked: s.admises.includes(l), disabled: l === "A",
                                                                         onchange: (ev) => basculerVariante(l, ev.target.checked) }), l)),
      h("p", { class: "es-note", texte: ts("variantes_aide") })),
    h("fieldset", { class: "es-cadre-champs" }, h("legend", { class: "at-libelle", texte: ts("cadre") }),
      h("label", { class: "at-case" }, h("input", { type: "checkbox", checked: S.boiteAuto, onchange: () => executer("cadre_auto") }), ts("cadre_auto")),
      h("div", { class: "at-grille quatre" }, ...["x", "y", ts("largeur"), ts("hauteur")].map((nom, i) => {
        const c = champNombre(nom, S.boite[i], (v) => { S.boite[i] = v; }, { min: i > 1 ? 0.01 : null });
        c.querySelector("input").disabled = S.boiteAuto;
        return c;
      })),
      S.boiteAuto ? null : h("button", { type: "button", class: "at-bouton petit", texte: ts("cadre_ajuster"), onclick: () => { marquer(); S.boite = boiteAuto(); rafraichir(); } })),
  ];
  const ports = S.ports.length ? [h("table", { class: "at-table es-table-ports" },
    h("thead", {}, h("tr", {}, h("th", { texte: ts("nom_port") }), h("th", { texte: ts("point") }), h("th", { texte: ts("direction") }), h("th", { texte: "x ; y" }))),
    h("tbody", {}, ...S.ports.map((p) => h("tr", { class: S.sel.has(p) ? "choisi" : "", onclick: () => { S.sel = new Set([p]); S.outil = "selection"; rafraichir(); } },
      h("td", { class: "mono", texte: p.nom }), h("td", { class: "mono", texte: p.point }), h("td", { texte: ts(`d_${p.direction}`) }),
      h("td", { class: "mono", texte: `${fmt(p.x)} ; ${fmt(p.y)}` })))))]
    : [h("p", { class: "es-note", texte: ts("aucun_port") })];
  z.replaceChildren(section(ts("s_selection"), ...selection), section(ts("s_symbole"), ...symbole), section(ts("s_ports"), ...ports));
  if (actif) z.querySelector(`#${CSS.escape(actif)}`)?.focus();
}

// --- Vérifier, enregistrer, supprimer -----------------------------------------------------------------------------

function symboleSaisi() {
  const s = S.sym;
  const d = { code: s.code.trim(), definition: s.definition };
  const nom = Object.fromEntries(Object.entries(s.nom).map(([k, v]) => [k, String(v || "").trim()]).filter(([, v]) => v));
  if (Object.keys(nom).length) d.nom = nom;
  if (s.ref.trim()) d.ref_iec60617 = s.ref.trim();
  if (s.representation !== "multipolaire") d.representation = s.representation;
  const variantes = variantesDeclarees();
  if (variantes.length) d.variantes = variantes;
  if (s.grille !== 2.5) d.grille = s.grille;
  Object.assign(d, s.autres);
  if (S.ports.length) d.ports = S.ports.map((p) => ({ nom: p.nom, x: p.x, y: p.y, direction: p.direction, point: p.point }));
  return d;
}

function corpsEnvoi(remplacer = false) {
  return { symbole: symboleSaisi(), dessin: { formes: S.formes, boite: S.boiteAuto ? boiteAuto() : S.boite }, remplacer };
}

async function verifier() {
  try {
    S.constats = await S.api(`/profils/${S.profil}/editeur-symboles/valider`, { method: "POST", body: corpsEnvoi() });
  } catch (e) { S.constats = { erreurs: [e.message], avertissements: [] }; }
  afficherConstats();
}

async function enregistrer(remplacer = false) {
  if (!peutEcrire()) return;
  if (!S.sym.code.trim()) { S.message(ts("sans_code"), true); $s("#es-code")?.focus(); return; }
  let r;
  try {
    r = await S.api(`/profils/${S.profil}/editeur-symboles/symboles`, { method: "POST", body: corpsEnvoi(remplacer) });
  } catch (e) {
    if (e.statut === 409 && e.existe && !remplacer) {
      if (await S.confirmer(e.message, ts("remplacer"))) return enregistrer(true);
      return;
    }
    S.constats = { erreurs: [e.message], avertissements: [] };
    afficherConstats();
    S.message(e.message, true);
    return;
  }
  const ecrit = ts(r.action === "surcharge" ? "ecrit_surcharge" : "ecrit", { c: r.code, f: r.fichier });
  S.message(ecrit);
  await relireBibliotheque();
  try { chargerFiche(await S.api(`/profils/${S.profil}/editeur-symboles/symboles/${encodeURIComponent(r.code)}`)); } catch (e) { S.message(e.message, true); }
  S.constats = { valide: true, erreurs: [], ecrit,
                 avertissements: (r.constats || []).filter((c) => c.objet === r.code).map((c) => c.texte || c.message) };
  rafraichir();
}

async function relireBibliotheque() {
  try { S.info = await S.api(`/profils/${S.profil}/editeur-symboles`); } catch (e) { S.message(e.message, true); }
}

/** Supprime le symbole `o` (`code`, `nature`, `fichier`) de symboles/editeur.yaml : un symbole propre disparaît, un
 *  symbole qui en remplaçait un autre lui rend la place. Posé dans des projets (409 `utilise`) : à confirmer. */
async function supprimerSymbole(o, confirmer = false) {
  if (!o || !peutEcrire()) return;
  if (!confirmer) {
    const question = o.nature === "surcharge" ? ts("q_original", { c: o.code, f: o.original || o.fichier || "" }) : ts("q_supprimer", { c: o.code, f: S.info.fichier });
    if (!await S.confirmer(question, ts(o.nature === "surcharge" ? "confirmer" : "a_supprimer"))) return;
  }
  let r;
  try {
    r = await S.api(`/profils/${S.profil}/editeur-symboles/supprimer`, { method: "POST", body: { code: o.code, confirmer } });
  } catch (e) {
    if (e.statut === 409 && e.utilise && !confirmer) {
      if (await S.confirmer(e.message, ts("confirmer"))) return supprimerSymbole(o, true);
      return;
    }
    S.message(e.message, true);
    return;
  }
  S.message(ts(`fait_${r.action}`, { c: o.code }));
  await relireBibliotheque();
  if (S.origine?.code === o.code) {
    if (r.action === "original") {
      try { chargerFiche(await S.api(`/profils/${S.profil}/editeur-symboles/symboles/${encodeURIComponent(o.code)}`)); } catch { viderSymbole(); }
    } else viderSymbole();
    ajuster();
  }
  rafraichir();
}

function afficherConstats() {
  const z = $s("#es-constats");
  if (!z) return;
  z.replaceChildren();
  const c = S.constats;
  if (!c) return;
  if (c.ecrit) z.append(h("p", { class: "at-ok", texte: c.ecrit }));
  else if (c.valide && !c.erreurs?.length) z.append(h("p", { class: "at-ok", texte: ts("valide") }));
  if (c.erreurs?.length) z.append(h("p", { class: "at-erreur", texte: ts("erreurs", { n: c.erreurs.length }) }), h("ul", {}, ...c.erreurs.map((x) => h("li", { texte: x }))));
  if (c.avertissements?.length) z.append(h("p", { class: "at-alerte", texte: ts("avertissements", { n: c.avertissements.length }) }), h("ul", {}, ...c.avertissements.map((x) => h("li", { texte: x }))));
  if (c.yaml) z.append(h("details", {}, h("summary", { texte: ts("yaml") }), h("pre", { class: "mono", texte: c.yaml })));
}

export const _essai = { TEXTES, ACTIONS, MENUS, BARRE, admisesDe };
