// Atelier d'articles (Outils › Atelier d'articles), comme la gestion des articles d'EPLAN et la création d'une macro 3D
// dans EPLAN Pro Panel : chercher et ouvrir les articles de la bibliothèque du profil, en créer un par un formulaire
// clair (fabricant, référence, désignations fr/de/en, catégorie, attributs, dimensions, fixation, fonctions et points de
// raccordement, accessoires, gabarit de perçage), l'importer (EDZ, BMEcat, XML d'EPLAN ; modèle glb, STL ou STEP) ou le
// DESSINER sans fichier du fabricant : gabarits paramétriques de métier ou profil de côté dessiné en 2D (grille en mm,
// accrochage, cotes) extrudé sur la largeur. Aperçu 3D en direct : orbite, zoom, vues normalisées, cotes, points de
// raccordement nommés, perçages, rail DIN 35 et plaque fantômes, thème de l'éditeur. Les points de raccordement et les
// perçages se posent d'un clic sur le modèle. L'article s'écrit dans bibliotheque/articles/atelier.yaml du profil avec
// son modèle glb (bibliotheque/modeles_3d/atelier/), puis la bibliothèque est rechargée : il se pose aussitôt.
// La géométrie est calculée par le serveur (tableau.bibliotheque.atelier) : l'aperçu est le fichier qui sera écrit.
// three.js r170 (MIT) de vendor/, comme la vue 3D de l'armoire. Textes en fr, de, en (TEXTES ci-dessous).

import * as THREE from "./vendor/three.module.min.js";
import { DESIGNATIONS, designationProposee, empreinteSaisie, reproposerDesignation, saisieApresEnregistrement } from "./atelier_saisie.js";

const TEXTES = {
  fr: {
    titre: "Atelier d'articles", profil: "Profil {p}", fichier_atelier: "écrit dans {f}", lecture_seule: "Lecture seule : {r}",
    nouvel_article: "Nouvel article", t_nouvel_article: "Créer un article : vide, depuis un fichier fabricant (EDZ, BMEcat), depuis un modèle 3D, copie de l'article ouvert, ou dessiné par un gabarit", fermer: "Fermer", aide: "Aide",
    chercher: "Chercher un article (référence, désignation)", aucun_article: "Aucun article trouvé.", articles_importes: "Articles de {f}",
    choisir_gabarit: "Dessiner avec un gabarit (sans fichier)", sans_gabarit: "Aucun (fichier 3D ou boîte aux dimensions)", m3d_paquet: "Le paquet {f} contient le modèle {m} : sortez-le du zip, puis « Choisir un fichier 3D… ».",
    g_borne: "Borne sur rail", g_modulaire: "Appareil modulaire DIN", g_boitier: "Boîtier vissé", g_alimentation: "Alimentation sur rail",
    g_bouton: "Bouton ou voyant Ø 22 (porte)", g_presse_etoupe: "Presse-étoupe", g_rail: "Rail DIN", g_goulotte: "Goulotte", g_profil: "Profil dessiné (extrudé)",
    d_borne: "Largeur, hauteur, profondeur, points par côté", d_modulaire: "Modules de 17,5 ou 18 mm, bornes haut et bas",
    d_boitier: "Pavé à couvercle, 4 trous de fixation", d_alimentation: "Bornier entrée et sortie, ouïes",
    d_bouton: "Collerette, tête, blocs de contacts, découpe Ø 22,3", d_presse_etoupe: "M12 à M63, découpe de passage",
    d_rail: "35 × 7,5, 35 × 15 ou 15 × 5,5", d_goulotte: "Longueur, section, doigts", d_profil: "Dessiner le profil de côté (forme en marches)",
    o_forme: "Forme", o_article: "Article", o_raccordement: "Raccordement", o_percage: "Perçage", o_accessoires: "Accessoires",
    v_face: "Face", v_dessus: "Dessus", v_cote: "Côté", v_iso: "Iso", v_ajuster: "Ajuster",
    b_cotes: "Cotes", b_rail: "Rail fantôme", b_points: "Points", b_percages: "Perçages",
    m_orbite: "Orbite", m_point: "Placer un point", m_percage: "Placer un perçage",
    aide_orbite: "Glisser : tourner · clic droit ou Maj + glisser : déplacer · molette : zoom",
    aide_point: "Cliquer sur le modèle pour poser le point {m} · Échap : fin",
    aide_percage: "Cliquer sur le plan de montage (vue de face) pour poser un usinage {u} · Échap : fin",
    depot_titre: "Déposer le fichier", depot_modele: "Modèle 3D (STEP, glb, STL) → ajouté à {c}", depot_catalogue: "Fichier fabricant (EDZ, BMEcat, zip) → nouvel article",
    n_titre: "Créer un article", n_vide: "Vide", n_vide_d: "Une boîte aux dimensions, fiche à remplir",
    n_fabricant: "Depuis un fichier fabricant (EDZ, BMEcat)…", n_fabricant_d: "EDZ, BMEcat, XML d'EPLAN ou paquet CADENAS (.zip). Ouvre un nouvel article avec la fiche du fichier (désignation, dimensions, attributs, points). Le modèle 3D s'ajoute ensuite : Forme › Modèle 3D.",
    n_modele: "Depuis un modèle 3D (STEP, glb, STL)…", n_modele_d: "Ouvre un nouvel article aux dimensions du modèle.",
    n_copier: "Copier l'article ouvert", n_copier_d: "Même fiche et même modèle 3D, à enregistrer sous une nouvelle référence.",
    m3d_titre: "Modèle 3D", m3d_choisir: "Choisir un fichier 3D…", m3d_remplacer: "Remplacer le fichier…", m3d_retirer: "Retirer le modèle",
    m3d_formats: "STEP (.stp, .step), glb ou STL", m3d_deposer: "ou déposez le fichier 3D ici",
    m3d_aucun: "Aucun modèle 3D : l'article est dessiné comme une boîte à ses dimensions (plus bas). Choisissez le fichier 3D du fabricant, ou un gabarit pour le dessiner.",
    m3d_gabarit: "Modèle dessiné par le gabarit « {g} ». Un fichier 3D choisi ici le remplace.",
    m3d_nouveau: "pas encore enregistré : « Enregistrer dans le profil » l'écrit avec l'article", m3d_enregistre: "enregistré avec l'article",
    m3d_retire_info: "Modèle retiré : à l'enregistrement, l'article n'aura plus de modèle 3D.",
    m3d_rotation_fixe: "Rotation enregistrée : {r}. Pour la changer, choisissez à nouveau le fichier.",
    src_step: "STEP du fabricant, converti pour l'aperçu", src_step_brut: "STEP, sans aperçu", src_glb: "glTF binaire (glb)", src_stl: "STL",
    t_m3d_choisir: "Ajoute ou remplace le modèle 3D de l'article ouvert ; ses dimensions sont lues sur le modèle",
    t_m3d_retirer: "L'article n'aura plus de modèle 3D : il sera dessiné comme une boîte à ses dimensions",
    msg_modele_ajoute: "Modèle 3D « {f} » ajouté à {c}. « Enregistrer dans le profil » pour l'écrire.",
    msg_nouveau_modele: "Nouvel article depuis {f} : dimensions lues sur le modèle.",
    msg_nouveau_catalogue: "Nouvel article depuis {f} : {c} ({n} article(s) dans le fichier, liste à gauche). Le modèle 3D n'est pas repris : l'ajouter dans Forme › Modèle 3D.",
    msg_catalogue_vide: "Aucun article lu dans {f}.", msg_copie: "Copie de {c} : saisir une nouvelle référence, puis enregistrer.",
    msg_format: "« {f} » : format non reconnu. Modèle 3D : STEP (.stp, .step), glb, STL. Fichier fabricant : EDZ, BMEcat ou XML d'EPLAN (.xml), paquet CADENAS (.zip).",
    msg_pas_modele: "« {f} » n'est pas un modèle 3D (STEP, glb, STL). Un fichier fabricant (EDZ, BMEcat) s'ouvre par Nouvel article › Depuis un fichier fabricant.",
    msg_retire: "Modèle 3D retiré de {c} : l'article est une boîte à ses dimensions (à enregistrer).",
    gabarit: "Gabarit", parametres: "Paramètres", aucun_gabarit: "Pas de gabarit : le modèle 3D ci-dessus, sinon une boîte aux dimensions.",
    rotation_modele: "Rotation (quarts de tour)", sans_apercu: "Aucun aperçu (STEP sans conversion sur le serveur).",
    p_largeur: "Largeur", p_hauteur: "Hauteur", p_profondeur: "Profondeur", p_profondeur_rail: "Profondeur au-dessus du rail",
    mesure_appui: "Appui sur le rail trouvé à {p} mm de la face avant : le modèle fait {t} mm hors tout, son crochet entre dans le rail.",
    mesure_boite: "Appui sur le rail non trouvé : profondeur de la boîte du modèle ({t} mm). À vérifier (fiche du fabricant).",
    mesure_fiche: "Appui sur le rail non trouvé : la profondeur de la fiche est gardée ({p} mm) ; boîte du modèle : {t} mm.",
    mesure_manuelle: "Profondeur saisie à la main gardée ; le modèle propose {p} mm.", prendre: "Prendre {p} mm",
    p_points_haut: "Points en haut", p_points_bas: "Points en bas",
    p_couleur: "Couleur", p_couleur_poussoir: "Couleur des poussoirs", p_modules: "Modules", p_pas: "Pas du module", p_type: "Type",
    p_bornes_haut: "Bornes en haut", p_bornes_bas: "Bornes en bas", p_trou: "Ø des trous", p_marge: "Entraxe au bord", p_bornes: "Bornes",
    p_couleur_couvercle: "Couleur du couvercle", p_tension: "Tension de sortie", p_courant: "Courant de sortie", p_collerette: "Ø de la collerette",
    p_blocs: "Blocs de contacts", p_collerette_metal: "Collerette métal", p_filetage: "Filetage", p_longueur_filetage: "Longueur filetée",
    p_longueur: "Longueur", p_profil: "Profil", p_perfore: "Perforé", p_pas_doigts: "Pas des doigts", p_face_avant: "Face avant",
    p_manette: "Manette", p_fixation: "Fixation",
    c_gris: "gris", c_gris_fonce: "gris foncé", c_anthracite: "anthracite", c_noir: "noir", c_blanc: "blanc", c_beige: "beige", c_bleu: "bleu",
    c_vert_jaune: "vert-jaune", c_jaune: "jaune", c_orange: "orange", c_rouge: "rouge", c_vert: "vert", c_aucune: "aucune", c_metal: "métal",
    t_disjoncteur: "disjoncteur", t_differentiel: "différentiel", t_interrupteur: "interrupteur", t_contacteur: "contacteur", t_bloc: "bloc auxiliaire",
    t_poussoir: "bouton-poussoir", t_voyant: "voyant", t_arret_urgence: "arrêt d'urgence",
    f_rail_din_35: "rail DIN 35", f_rail_din_15: "rail DIN 15", f_vis: "vissé", f_porte: "porte", f_rack_19: "baie 19\"", f_aucune: "aucune", f_autre: "autre",
    profil_titre: "Profil de côté", profil_aide: "Glisser un sommet · clic sur un côté : ajouter un sommet · double-clic : supprimer · flèches : 0,5 mm",
    profil_din: "Modèle DIN", profil_rectangle: "Rectangle", profil_nouveau: "Nouveau contour", profil_miroir: "Symétrie haut/bas",
    profil_dessin: "Cliquer les sommets ; cliquer le premier (ou Entrée) pour fermer · Échap : abandon",
    profil_sommet: "Sommet {n}", profil_d: "Profondeur", profil_y: "Hauteur", profil_dos: "dos (rail)", profil_avant: "face avant",
    fabricant: "Fabricant", nouveau_fabricant: "Nouveau fabricant…", code_fabricant: "Code du fabricant", nom_fabricant: "Nom du fabricant",
    reference: "Référence", designation: "Désignation", categorie: "Catégorie", fixation: "Fixation", dimensions: "Dimensions",
    dimensions_gabarit: "Données par le gabarit : modifier ses paramètres (onglet Forme).", degagements: "Dégagements",
    haut: "haut", bas: "bas", gauche: "gauche", droite: "droite", attributs: "Attributs", nom: "Nom", valeur: "Valeur",
    ajouter_attribut: "+ Attribut", notes: "Notes", supprimer: "Supprimer",
    abandonne: "Article abandonné (plus livré)", remplacant: "Article de remplacement", remplacant_aide: "fabricant:référence, proposé par « Changer d'article »",
    propriete: "Filtre par propriété", propriete_aide: "Ex. In>=10 ; fabricant=acme ; Ue~24 ; fonction=contact_no (= != < <= > >= ~)",
    schemas_filtre: "Schéma de filtre", schema_aucun: "— aucun schéma de filtre —", enregistrer_schema: "Enregistrer le schéma de filtre…",
    supprimer_schema: "Supprimer le schéma de filtre", nom_schema: "Nom du schéma", schema_enregistre: "Schéma de filtre {n} enregistré",
    q_supprimer_schema: "Supprimer le schéma de filtre {n} ?",
    schemas_filtre_aide: "Recherche, origine et filtre par propriété, gardés pour cet utilisateur (dans ce navigateur)",
    est_abandonne: "Abandonné : le contrôle du projet signale les appareils qui le portent.",
    points: "Points de raccordement", marquage: "Marquage", x: "x", y: "y", z: "retrait", ajouter_point: "+ Point",
    placer: "Placer sur le modèle", fonctions: "Fonctions", ajouter_fonction: "+ Fonction", definition: "Définition",
    principale: "principale", niveau: "Étage", point_logique: "Point {p}", aucun_point: "Aucun point : « + Point » puis un clic sur le modèle.",
    fonctions_aide: "Chaque point logique de la définition reçoit le marquage d'un point de raccordement.",
    usinages: "Usinages", ajouter_usinage: "+ Usinage", type_usinage: "Type", diametre: "Ø", filetage: "Filetage", rayon: "Rayon",
    pas: "Pas", bout: "Bout", toujours: "Percer même sur rail", u_trou: "trou", u_taraudage: "taraudage", u_decoupe_ronde: "découpe ronde",
    u_decoupe_rectangulaire: "découpe rectangulaire", aucun_usinage: "Aucun usinage.",
    accessoires: "Accessoires (ajoutés à la nomenclature)", article: "Article", quantite: "Quantité", implantation: "Proposé en implantation",
    i_aucune: "—", i_butee: "butée", i_plaque_extremite: "plaque d'extrémité", i_separateur: "séparateur", ajouter_accessoire: "+ Accessoire",
    verifier: "Vérifier", enregistrer: "Enregistrer dans le profil", valide: "Article valide.", erreurs: "{n} erreur(s)",
    avertissements: "{n} avertissement(s)", yaml: "YAML écrit", ecrit: "Article {c} écrit dans {f} ; bibliothèque rechargée : il se pose tout de suite.",
    remplacer: "Remplacer", surcharger: "Enregistrer la surcharge",
    g_titre: "Gestion des articles", filtre: "Filtre", flt_tous: "Tous les articles", flt_atelier: "De l'atelier", flt_fichier: "D'autres fichiers",
    flt_surcharge: "Surchargés", flt_masque: "Masqués", badge_atelier: "atelier", badge_surcharge: "surcharge", badge_masque: "masqué",
    flt_abandonne: "Abandonnés", badge_abandonne: "abandonné",
    origine_atelier: "Défini dans {f}", origine_fichier: "Défini dans {f} (jamais réécrit) : l'enregistrer écrit une surcharge dans articles/atelier.yaml.",
    origine_surcharge: "Surcharge, dans articles/atelier.yaml, de l'article de {f}.", original_modifie: "L'original a changé depuis la surcharge : la revoir, ou revenir à l'original.",
    est_masque: "Masqué : plus proposé à la sélection (les projets qui l'emploient le gardent).",
    cmd_ouvrir: "Ouvrir", cmd_copier: "Copier", cmd_supprimer: "Supprimer…", cmd_masquer: "Masquer…", cmd_afficher: "Afficher à nouveau", cmd_original: "Revenir à l'original…",
    t_commandes: "Commandes de l'article : clic droit ou Maj+F10 sur la liste",
    q_supprimer: "Supprimer {c} de {f} ? Son modèle 3D et son dessin sont retirés.",
    q_masquer: "{c} est défini dans {f}, qui n'est jamais réécrit : il sera masqué (plus proposé à la sélection ; réversible : Afficher à nouveau).",
    q_original: "Retirer la surcharge de {c} ? L'article de {f} reprend effet.", confirmer: "Confirmer",
    fait_supprime: "{c} supprimé de {f} ; bibliothèque rechargée.", fait_masque: "{c} masqué ({f}) ; bibliothèque rechargée.",
    fait_affiche: "{c} de nouveau proposé à la sélection.", fait_original: "Surcharge de {c} retirée : l'original reprend effet.",
    ecrit_surcharge: "Surcharge de {c} écrite dans {f} ; bibliothèque rechargée : elle l'emporte sur l'original.",
    saisie_gardee: "Modifié pendant l'enregistrement : la fiche garde la saisie, à enregistrer encore.",
    fiche_ouverte: "{c} · {f}", nouveau: "Nouvel article",
    chargement: "Chargement…", sans_webgl: "Aperçu 3D indisponible (WebGL absent).", ecriture_impossible: "Écriture dans le profil impossible : {r}",
    refus_lecture: "Éditeur en lecture seule", point_pose: "Point {m} posé ({x} ; {y} ; {z} mm)", usinage_pose: "Usinage posé ({x} ; {y} mm)",
  },
  de: {
    titre: "Artikelwerkstatt", profil: "Profil {p}", fichier_atelier: "geschrieben in {f}", lecture_seule: "Nur lesen: {r}",
    nouvel_article: "Neuer Artikel", t_nouvel_article: "Artikel anlegen: leer, aus einer Herstellerdatei (EDZ, BMEcat), aus einem 3D-Modell, als Kopie des geöffneten Artikels oder mit einer Vorlage gezeichnet", fermer: "Schliessen", aide: "Hilfe",
    chercher: "Artikel suchen (Bestellnummer, Bezeichnung)", aucun_article: "Kein Artikel gefunden.", articles_importes: "Artikel aus {f}",
    choisir_gabarit: "Mit einer Vorlage zeichnen (ohne Datei)", sans_gabarit: "Keine (3D-Datei oder Quader in den Abmessungen)", m3d_paquet: "Das Paket {f} enthält das Modell {m}: aus dem Zip entpacken, dann „3D-Datei wählen…“.",
    g_borne: "Reihenklemme", g_modulaire: "Reiheneinbaugerät DIN", g_boitier: "Geschraubtes Gehäuse", g_alimentation: "Hutschienen-Netzteil",
    g_bouton: "Taster oder Leuchtmelder Ø 22 (Tür)", g_presse_etoupe: "Kabelverschraubung", g_rail: "Tragschiene", g_goulotte: "Kabelkanal", g_profil: "Gezeichnetes Profil (extrudiert)",
    d_borne: "Breite, Höhe, Tiefe, Punkte je Seite", d_modulaire: "Teilungseinheiten 17,5 oder 18 mm, Klemmen oben und unten",
    d_boitier: "Quader mit Deckel, 4 Befestigungslöcher", d_alimentation: "Klemmen Eingang und Ausgang, Lüftungsschlitze",
    d_bouton: "Frontring, Kopf, Kontaktblöcke, Ausbruch Ø 22,3", d_presse_etoupe: "M12 bis M63, Durchbruch",
    d_rail: "35 × 7,5, 35 × 15 oder 15 × 5,5", d_goulotte: "Länge, Querschnitt, Finger", d_profil: "Seitenprofil zeichnen (Stufenform)",
    o_forme: "Form", o_article: "Artikel", o_raccordement: "Anschlüsse", o_percage: "Bohrbild", o_accessoires: "Zubehör",
    v_face: "Vorne", v_dessus: "Oben", v_cote: "Seite", v_iso: "Iso", v_ajuster: "Einpassen",
    b_cotes: "Bemassung", b_rail: "Schiene", b_points: "Punkte", b_percages: "Bohrungen",
    m_orbite: "Drehen", m_point: "Punkt setzen", m_percage: "Bohrung setzen",
    aide_orbite: "Ziehen: drehen · Rechtsklick oder Umschalt + Ziehen: verschieben · Mausrad: Zoom",
    aide_point: "Auf das Modell klicken, um den Punkt {m} zu setzen · Esc: fertig",
    aide_percage: "Auf die Montageebene klicken (Vorderansicht), um eine Bearbeitung {u} zu setzen · Esc: fertig",
    depot_titre: "Datei ablegen", depot_modele: "3D-Modell (STEP, glb, STL) → zu {c} hinzugefügt", depot_catalogue: "Herstellerdatei (EDZ, BMEcat, zip) → neuer Artikel",
    n_titre: "Artikel anlegen", n_vide: "Leer", n_vide_d: "Quader in den Abmessungen, Datenblatt ausfüllen",
    n_fabricant: "Aus einer Herstellerdatei (EDZ, BMEcat)…", n_fabricant_d: "EDZ, BMEcat, EPLAN-XML oder CADENAS-Paket (.zip). Öffnet einen neuen Artikel mit den Daten der Datei (Bezeichnung, Abmessungen, Merkmale, Anschlüsse). Das 3D-Modell kommt danach dazu: Form › 3D-Modell.",
    n_modele: "Aus einem 3D-Modell (STEP, glb, STL)…", n_modele_d: "Öffnet einen neuen Artikel in den Abmessungen des Modells.",
    n_copier: "Geöffneten Artikel kopieren", n_copier_d: "Gleiche Daten und gleiches 3D-Modell, unter einer neuen Bestellnummer speichern.",
    m3d_titre: "3D-Modell", m3d_choisir: "3D-Datei wählen…", m3d_remplacer: "Datei ersetzen…", m3d_retirer: "Modell entfernen",
    m3d_formats: "STEP (.stp, .step), glb oder STL", m3d_deposer: "oder die 3D-Datei hier ablegen",
    m3d_aucun: "Kein 3D-Modell: der Artikel wird als Quader in seinen Abmessungen gezeichnet (unten). Die 3D-Datei des Herstellers wählen oder eine Vorlage zum Zeichnen.",
    m3d_gabarit: "Modell von der Vorlage „{g}“ gezeichnet. Eine hier gewählte 3D-Datei ersetzt es.",
    m3d_nouveau: "noch nicht gespeichert: „Im Profil speichern“ schreibt es mit dem Artikel", m3d_enregistre: "mit dem Artikel gespeichert",
    m3d_retire_info: "Modell entfernt: nach dem Speichern hat der Artikel kein 3D-Modell mehr.",
    m3d_rotation_fixe: "Gespeicherte Drehung: {r}. Zum Ändern die Datei erneut wählen.",
    src_step: "STEP des Herstellers, für die Vorschau umgewandelt", src_step_brut: "STEP, ohne Vorschau", src_glb: "glTF binär (glb)", src_stl: "STL",
    t_m3d_choisir: "Fügt das 3D-Modell des geöffneten Artikels hinzu oder ersetzt es; die Abmessungen werden am Modell gelesen",
    t_m3d_retirer: "Der Artikel hat dann kein 3D-Modell mehr: er wird als Quader in seinen Abmessungen gezeichnet",
    msg_modele_ajoute: "3D-Modell „{f}“ zu {c} hinzugefügt. „Im Profil speichern“ schreibt es.",
    msg_nouveau_modele: "Neuer Artikel aus {f}: Abmessungen am Modell gelesen.",
    msg_nouveau_catalogue: "Neuer Artikel aus {f}: {c} ({n} Artikel in der Datei, Liste links). Das 3D-Modell wird nicht übernommen: unter Form › 3D-Modell hinzufügen.",
    msg_catalogue_vide: "Kein Artikel in {f} gelesen.", msg_copie: "Kopie von {c}: neue Bestellnummer eingeben, dann speichern.",
    msg_format: "„{f}“: Format nicht erkannt. 3D-Modell: STEP (.stp, .step), glb, STL. Herstellerdatei: EDZ, BMEcat oder EPLAN-XML (.xml), CADENAS-Paket (.zip).",
    msg_pas_modele: "„{f}“ ist kein 3D-Modell (STEP, glb, STL). Eine Herstellerdatei (EDZ, BMEcat) öffnet man über Neuer Artikel › Aus einer Herstellerdatei.",
    msg_retire: "3D-Modell von {c} entfernt: der Artikel ist ein Quader in seinen Abmessungen (zu speichern).",
    gabarit: "Vorlage", parametres: "Parameter", aucun_gabarit: "Keine Vorlage: das 3D-Modell oben, sonst ein Quader in den Abmessungen.",
    rotation_modele: "Drehung (Vierteldrehungen)", sans_apercu: "Keine Vorschau (STEP ohne Umwandlung auf dem Server).",
    p_largeur: "Breite", p_hauteur: "Höhe", p_profondeur: "Tiefe", p_profondeur_rail: "Tiefe über der Schiene",
    mesure_appui: "Auflage auf der Schiene {p} mm hinter der Front gefunden: das Modell ist {t} mm tief, sein Haken greift in die Schiene.",
    mesure_boite: "Keine Auflage auf der Schiene gefunden: Tiefe der Modellbox ({t} mm). Prüfen (Herstellerdatenblatt).",
    mesure_fiche: "Keine Auflage auf der Schiene gefunden: die Tiefe des Artikels bleibt ({p} mm); Modellbox: {t} mm.",
    mesure_manuelle: "Von Hand eingegebene Tiefe bleibt; das Modell schlägt {p} mm vor.", prendre: "{p} mm übernehmen",
    p_points_haut: "Punkte oben", p_points_bas: "Punkte unten",
    p_couleur: "Farbe", p_couleur_poussoir: "Farbe der Drücker", p_modules: "Teilungseinheiten", p_pas: "Teilung", p_type: "Typ",
    p_bornes_haut: "Klemmen oben", p_bornes_bas: "Klemmen unten", p_trou: "Lochdurchmesser", p_marge: "Randabstand", p_bornes: "Klemmen",
    p_couleur_couvercle: "Deckelfarbe", p_tension: "Ausgangsspannung", p_courant: "Ausgangsstrom", p_collerette: "Frontring Ø",
    p_blocs: "Kontaktblöcke", p_collerette_metal: "Frontring Metall", p_filetage: "Gewinde", p_longueur_filetage: "Gewindelänge",
    p_longueur: "Länge", p_profil: "Profil", p_perfore: "Gelocht", p_pas_doigts: "Fingerteilung", p_face_avant: "Front",
    p_manette: "Kipphebel", p_fixation: "Befestigung",
    c_gris: "grau", c_gris_fonce: "dunkelgrau", c_anthracite: "anthrazit", c_noir: "schwarz", c_blanc: "weiss", c_beige: "beige", c_bleu: "blau",
    c_vert_jaune: "grün-gelb", c_jaune: "gelb", c_orange: "orange", c_rouge: "rot", c_vert: "grün", c_aucune: "keine", c_metal: "Metall",
    t_disjoncteur: "Leitungsschutzschalter", t_differentiel: "FI-Schutzschalter", t_interrupteur: "Lastschalter", t_contacteur: "Schütz", t_bloc: "Hilfsblock",
    t_poussoir: "Drucktaster", t_voyant: "Leuchtmelder", t_arret_urgence: "Not-Halt",
    f_rail_din_35: "Tragschiene 35", f_rail_din_15: "Tragschiene 15", f_vis: "geschraubt", f_porte: "Tür", f_rack_19: "19-Zoll-Rack", f_aucune: "keine", f_autre: "andere",
    profil_titre: "Seitenprofil", profil_aide: "Eckpunkt ziehen · Klick auf eine Seite: Eckpunkt einfügen · Doppelklick: löschen · Pfeiltasten: 0,5 mm",
    profil_din: "DIN-Vorlage", profil_rectangle: "Rechteck", profil_nouveau: "Neue Kontur", profil_miroir: "Oben/unten spiegeln",
    profil_dessin: "Eckpunkte anklicken; den ersten (oder Enter) anklicken, um zu schliessen · Esc: abbrechen",
    profil_sommet: "Eckpunkt {n}", profil_d: "Tiefe", profil_y: "Höhe", profil_dos: "Rückseite (Schiene)", profil_avant: "Front",
    fabricant: "Hersteller", nouveau_fabricant: "Neuer Hersteller…", code_fabricant: "Herstellerkürzel", nom_fabricant: "Herstellername",
    reference: "Bestellnummer", designation: "Bezeichnung", categorie: "Kategorie", fixation: "Befestigung", dimensions: "Abmessungen",
    dimensions_gabarit: "Von der Vorlage vorgegeben: ihre Parameter ändern (Register Form).", degagements: "Abstände",
    haut: "oben", bas: "unten", gauche: "links", droite: "rechts", attributs: "Eigenschaften", nom: "Name", valeur: "Wert",
    ajouter_attribut: "+ Eigenschaft", notes: "Bemerkungen", supprimer: "Löschen",
    abandonne: "Auslaufartikel (nicht mehr lieferbar)", remplacant: "Ersatzartikel", remplacant_aide: "Hersteller:Typ, von «Artikel tauschen» vorgeschlagen",
    propriete: "Eigenschaftsfilter", propriete_aide: "Z. B. In>=10; fabricant=acme; Ue~24; fonction=contact_no (= != < <= > >= ~)",
    schemas_filtre: "Filterschema", schema_aucun: "— kein Filterschema —", enregistrer_schema: "Filterschema speichern…",
    supprimer_schema: "Filterschema löschen", nom_schema: "Name des Schemas", schema_enregistre: "Filterschema {n} gespeichert",
    q_supprimer_schema: "Filterschema {n} löschen?",
    schemas_filtre_aide: "Suche, Herkunft und Eigenschaftsfilter, für diesen Benutzer gespeichert (in diesem Browser)",
    est_abandonne: "Ausgelaufen: die Projektprüfung meldet die Betriebsmittel, die ihn tragen.",
    points: "Anschlusspunkte", marquage: "Bezeichnung", x: "x", y: "y", z: "Tiefe", ajouter_point: "+ Punkt",
    placer: "Am Modell setzen", fonctions: "Funktionen", ajouter_fonction: "+ Funktion", definition: "Definition",
    principale: "Hauptfunktion", niveau: "Etage", point_logique: "Punkt {p}", aucun_point: "Kein Punkt: «+ Punkt», dann ein Klick auf das Modell.",
    fonctions_aide: "Jeder logische Punkt der Definition erhält die Bezeichnung eines Anschlusspunkts.",
    usinages: "Bearbeitungen", ajouter_usinage: "+ Bearbeitung", type_usinage: "Typ", diametre: "Ø", filetage: "Gewinde", rayon: "Radius",
    pas: "Teilung", bout: "Ende", toujours: "Auch auf Schiene bohren", u_trou: "Bohrung", u_taraudage: "Gewinde", u_decoupe_ronde: "Rundausbruch",
    u_decoupe_rectangulaire: "Rechteckausbruch", aucun_usinage: "Keine Bearbeitung.",
    accessoires: "Zubehör (in die Stückliste)", article: "Artikel", quantite: "Menge", implantation: "Im Aufbau vorgeschlagen",
    i_aucune: "—", i_butee: "Endhalter", i_plaque_extremite: "Abschlussplatte", i_separateur: "Trennplatte", ajouter_accessoire: "+ Zubehör",
    verifier: "Prüfen", enregistrer: "Im Profil speichern", valide: "Artikel gültig.", erreurs: "{n} Fehler",
    avertissements: "{n} Warnung(en)", yaml: "Geschriebenes YAML", ecrit: "Artikel {c} in {f} geschrieben; Bibliothek neu geladen: er ist sofort platzierbar.",
    remplacer: "Ersetzen", surcharger: "Überschreibung speichern",
    g_titre: "Artikelverwaltung", filtre: "Filter", flt_tous: "Alle Artikel", flt_atelier: "Aus der Werkstatt", flt_fichier: "Aus anderen Dateien",
    flt_surcharge: "Überschrieben", flt_masque: "Ausgeblendet", badge_atelier: "Werkstatt", badge_surcharge: "überschrieben", badge_masque: "ausgeblendet",
    flt_abandonne: "Ausgelaufen", badge_abandonne: "ausgelaufen",
    origine_atelier: "Definiert in {f}", origine_fichier: "Definiert in {f} (nie überschrieben): Speichern schreibt eine Überschreibung in articles/atelier.yaml.",
    origine_surcharge: "Überschreibung des Artikels aus {f} in articles/atelier.yaml.", original_modifie: "Das Original wurde seit der Überschreibung geändert: prüfen oder zum Original zurückkehren.",
    est_masque: "Ausgeblendet: wird nicht mehr zur Auswahl angeboten (Projekte, die ihn verwenden, behalten ihn).",
    cmd_ouvrir: "Öffnen", cmd_copier: "Kopieren", cmd_supprimer: "Löschen…", cmd_masquer: "Ausblenden…", cmd_afficher: "Wieder einblenden", cmd_original: "Zum Original zurückkehren…",
    t_commandes: "Befehle des Artikels: Rechtsklick oder Umschalt+F10 in der Liste",
    q_supprimer: "{c} aus {f} löschen? Sein 3D-Modell und seine Zeichnung werden entfernt.",
    q_masquer: "{c} ist in {f} definiert, das nie überschrieben wird: er wird ausgeblendet (nicht mehr zur Auswahl angeboten; umkehrbar: Wieder einblenden).",
    q_original: "Überschreibung von {c} entfernen? Der Artikel aus {f} gilt wieder.", confirmer: "Bestätigen",
    fait_supprime: "{c} aus {f} gelöscht; Stammdaten neu geladen.", fait_masque: "{c} ausgeblendet ({f}); Stammdaten neu geladen.",
    fait_affiche: "{c} wird wieder zur Auswahl angeboten.", fait_original: "Überschreibung von {c} entfernt: das Original gilt wieder.",
    ecrit_surcharge: "Überschreibung von {c} in {f} geschrieben; Stammdaten neu geladen: sie ersetzt das Original.",
    saisie_gardee: "Während des Speicherns geändert: die Eingabe bleibt erhalten, bitte nochmals speichern.",
    fiche_ouverte: "{c} · {f}", nouveau: "Neuer Artikel",
    chargement: "Laden…", sans_webgl: "3D-Vorschau nicht verfügbar (kein WebGL).", ecriture_impossible: "Schreiben ins Profil nicht möglich: {r}",
    refus_lecture: "Editor nur lesend", point_pose: "Punkt {m} gesetzt ({x}; {y}; {z} mm)", usinage_pose: "Bearbeitung gesetzt ({x}; {y} mm)",
  },
  en: {
    titre: "Part workshop", profil: "Profile {p}", fichier_atelier: "written to {f}", lecture_seule: "Read-only: {r}",
    nouvel_article: "New part", t_nouvel_article: "Create a part: empty, from a manufacturer file (EDZ, BMEcat), from a 3D model, as a copy of the open part, or drawn by a template", fermer: "Close", aide: "Help",
    chercher: "Search a part (part number, description)", aucun_article: "No part found.", articles_importes: "Parts in {f}",
    choisir_gabarit: "Draw with a template (no file)", sans_gabarit: "None (3D file or box with the dimensions)", m3d_paquet: "The package {f} contains the model {m}: extract it from the zip, then “Choose a 3D file…”.",
    g_borne: "Rail terminal block", g_modulaire: "DIN modular device", g_boitier: "Screwed housing", g_alimentation: "DIN rail power supply",
    g_bouton: "Ø 22 push button or pilot light (door)", g_presse_etoupe: "Cable gland", g_rail: "DIN rail", g_goulotte: "Wire duct", g_profil: "Drawn profile (extruded)",
    d_borne: "Width, height, depth, points per side", d_modulaire: "17.5 or 18 mm modules, terminals top and bottom",
    d_boitier: "Box with cover, 4 fixing holes", d_alimentation: "Input and output terminals, vents",
    d_bouton: "Bezel, head, contact blocks, Ø 22.3 cut-out", d_presse_etoupe: "M12 to M63, through cut-out",
    d_rail: "35 × 7.5, 35 × 15 or 15 × 5.5", d_goulotte: "Length, section, fingers", d_profil: "Draw the side profile (stepped shape)",
    o_forme: "Shape", o_article: "Part", o_raccordement: "Connections", o_percage: "Drilling", o_accessoires: "Accessories",
    v_face: "Front", v_dessus: "Top", v_cote: "Side", v_iso: "Iso", v_ajuster: "Fit",
    b_cotes: "Dimensions", b_rail: "Ghost rail", b_points: "Points", b_percages: "Drillings",
    m_orbite: "Orbit", m_point: "Place a point", m_percage: "Place a drilling",
    aide_orbite: "Drag: rotate · right click or Shift + drag: pan · wheel: zoom",
    aide_point: "Click the model to place point {m} · Esc: done",
    aide_percage: "Click the mounting plane (front view) to place a {u} · Esc: done",
    depot_titre: "Drop the file", depot_modele: "3D model (STEP, glb, STL) → added to {c}", depot_catalogue: "Manufacturer file (EDZ, BMEcat, zip) → new part",
    n_titre: "Create a part", n_vide: "Empty", n_vide_d: "A box with the dimensions, data to fill in",
    n_fabricant: "From a manufacturer file (EDZ, BMEcat)…", n_fabricant_d: "EDZ, BMEcat, EPLAN XML or CADENAS package (.zip). Opens a new part with the data of the file (description, dimensions, attributes, connection points). The 3D model is added afterwards: Shape › 3D model.",
    n_modele: "From a 3D model (STEP, glb, STL)…", n_modele_d: "Opens a new part with the dimensions of the model.",
    n_copier: "Copy the open part", n_copier_d: "Same data and same 3D model, to save under a new part number.",
    m3d_titre: "3D model", m3d_choisir: "Choose a 3D file…", m3d_remplacer: "Replace the file…", m3d_retirer: "Remove the model",
    m3d_formats: "STEP (.stp, .step), glb or STL", m3d_deposer: "or drop the 3D file here",
    m3d_aucun: "No 3D model: the part is drawn as a box with its dimensions (below). Choose the manufacturer's 3D file, or a template to draw it.",
    m3d_gabarit: "Model drawn by the template “{g}”. A 3D file chosen here replaces it.",
    m3d_nouveau: "not saved yet: “Save to the profile” writes it with the part", m3d_enregistre: "saved with the part",
    m3d_retire_info: "Model removed: once saved, the part has no 3D model any more.",
    m3d_rotation_fixe: "Saved rotation: {r}. To change it, choose the file again.",
    src_step: "manufacturer STEP, converted for the preview", src_step_brut: "STEP, no preview", src_glb: "binary glTF (glb)", src_stl: "STL",
    t_m3d_choisir: "Adds or replaces the 3D model of the open part; its dimensions are read from the model",
    t_m3d_retirer: "The part will have no 3D model: it is drawn as a box with its dimensions",
    msg_modele_ajoute: "3D model “{f}” added to {c}. “Save to the profile” writes it.",
    msg_nouveau_modele: "New part from {f}: dimensions read from the model.",
    msg_nouveau_catalogue: "New part from {f}: {c} ({n} part(s) in the file, list on the left). The 3D model is not taken over: add it in Shape › 3D model.",
    msg_catalogue_vide: "No part read from {f}.", msg_copie: "Copy of {c}: enter a new part number, then save.",
    msg_format: "“{f}”: format not recognised. 3D model: STEP (.stp, .step), glb, STL. Manufacturer file: EDZ, BMEcat or EPLAN XML (.xml), CADENAS package (.zip).",
    msg_pas_modele: "“{f}” is not a 3D model (STEP, glb, STL). A manufacturer file (EDZ, BMEcat) opens with New part › From a manufacturer file.",
    msg_retire: "3D model removed from {c}: the part is a box with its dimensions (to save).",
    gabarit: "Template", parametres: "Parameters", aucun_gabarit: "No template: the 3D model above, otherwise a box with the dimensions.",
    rotation_modele: "Rotation (quarter turns)", sans_apercu: "No preview (STEP without conversion on the server).",
    p_largeur: "Width", p_hauteur: "Height", p_profondeur: "Depth", p_profondeur_rail: "Depth above the rail",
    mesure_appui: "Rail seat found {p} mm behind the front: the model is {t} mm deep overall, its hook goes into the rail.",
    mesure_boite: "No rail seat found: depth of the model box ({t} mm). To be checked (manufacturer data sheet).",
    mesure_fiche: "No rail seat found: the part depth is kept ({p} mm); model box: {t} mm.",
    mesure_manuelle: "Depth typed by hand kept; the model proposes {p} mm.", prendre: "Use {p} mm",
    p_points_haut: "Points at the top", p_points_bas: "Points at the bottom",
    p_couleur: "Colour", p_couleur_poussoir: "Push-lever colour", p_modules: "Modules", p_pas: "Module pitch", p_type: "Type",
    p_bornes_haut: "Terminals at the top", p_bornes_bas: "Terminals at the bottom", p_trou: "Hole Ø", p_marge: "Edge distance", p_bornes: "Terminals",
    p_couleur_couvercle: "Cover colour", p_tension: "Output voltage", p_courant: "Output current", p_collerette: "Bezel Ø",
    p_blocs: "Contact blocks", p_collerette_metal: "Metal bezel", p_filetage: "Thread", p_longueur_filetage: "Thread length",
    p_longueur: "Length", p_profil: "Profile", p_perfore: "Perforated", p_pas_doigts: "Finger pitch", p_face_avant: "Front face",
    p_manette: "Toggle", p_fixation: "Mounting",
    c_gris: "grey", c_gris_fonce: "dark grey", c_anthracite: "anthracite", c_noir: "black", c_blanc: "white", c_beige: "beige", c_bleu: "blue",
    c_vert_jaune: "green-yellow", c_jaune: "yellow", c_orange: "orange", c_rouge: "red", c_vert: "green", c_aucune: "none", c_metal: "metal",
    t_disjoncteur: "circuit breaker", t_differentiel: "RCD", t_interrupteur: "switch disconnector", t_contacteur: "contactor", t_bloc: "auxiliary block",
    t_poussoir: "push button", t_voyant: "pilot light", t_arret_urgence: "emergency stop",
    f_rail_din_35: "DIN rail 35", f_rail_din_15: "DIN rail 15", f_vis: "screwed", f_porte: "door", f_rack_19: "19\" rack", f_aucune: "none", f_autre: "other",
    profil_titre: "Side profile", profil_aide: "Drag a vertex · click a side: add a vertex · double-click: delete · arrows: 0.5 mm",
    profil_din: "DIN template", profil_rectangle: "Rectangle", profil_nouveau: "New outline", profil_miroir: "Mirror top/bottom",
    profil_dessin: "Click the vertices; click the first one (or Enter) to close · Esc: cancel",
    profil_sommet: "Vertex {n}", profil_d: "Depth", profil_y: "Height", profil_dos: "back (rail)", profil_avant: "front",
    fabricant: "Manufacturer", nouveau_fabricant: "New manufacturer…", code_fabricant: "Manufacturer code", nom_fabricant: "Manufacturer name",
    reference: "Part number", designation: "Description", categorie: "Category", fixation: "Mounting", dimensions: "Dimensions",
    dimensions_gabarit: "Given by the template: change its parameters (Shape tab).", degagements: "Clearances",
    haut: "top", bas: "bottom", gauche: "left", droite: "right", attributs: "Attributes", nom: "Name", valeur: "Value",
    ajouter_attribut: "+ Attribute", notes: "Notes", supprimer: "Delete",
    abandonne: "Discontinued part (no longer supplied)", remplacant: "Replacement part", remplacant_aide: "manufacturer:reference, offered by \"Change part\"",
    propriete: "Property filter", propriete_aide: "E.g. In>=10; fabricant=acme; Ue~24; fonction=contact_no (= != < <= > >= ~)",
    schemas_filtre: "Filter scheme", schema_aucun: "— no filter scheme —", enregistrer_schema: "Save filter scheme…",
    supprimer_schema: "Delete filter scheme", nom_schema: "Name of the scheme", schema_enregistre: "Filter scheme {n} saved",
    q_supprimer_schema: "Delete filter scheme {n}?",
    schemas_filtre_aide: "Search, origin and property filter, kept for this user (in this browser)",
    est_abandonne: "Discontinued: the project check reports the devices that carry it.",
    points: "Connection points", marquage: "Designation", x: "x", y: "y", z: "depth", ajouter_point: "+ Point",
    placer: "Place on the model", fonctions: "Functions", ajouter_fonction: "+ Function", definition: "Definition",
    principale: "main", niveau: "Level", point_logique: "Point {p}", aucun_point: "No point: \"+ Point\" then a click on the model.",
    fonctions_aide: "Each logical point of the definition gets the designation of a connection point.",
    usinages: "Machining", ajouter_usinage: "+ Machining", type_usinage: "Type", diametre: "Ø", filetage: "Thread", rayon: "Radius",
    pas: "Pitch", bout: "End", toujours: "Drill even on a rail", u_trou: "hole", u_taraudage: "tapped hole", u_decoupe_ronde: "round cut-out",
    u_decoupe_rectangulaire: "rectangular cut-out", aucun_usinage: "No machining.",
    accessoires: "Accessories (added to the bill of materials)", article: "Part", quantite: "Quantity", implantation: "Proposed in the layout",
    i_aucune: "—", i_butee: "end stop", i_plaque_extremite: "end plate", i_separateur: "separator", ajouter_accessoire: "+ Accessory",
    verifier: "Check", enregistrer: "Save to the profile", valide: "Part valid.", erreurs: "{n} error(s)",
    avertissements: "{n} warning(s)", yaml: "Written YAML", ecrit: "Part {c} written to {f}; library reloaded: it can be placed right away.",
    remplacer: "Replace", surcharger: "Save the override",
    g_titre: "Parts management", filtre: "Filter", flt_tous: "All parts", flt_atelier: "From the workshop", flt_fichier: "From other files",
    flt_surcharge: "Overridden", flt_masque: "Hidden", badge_atelier: "workshop", badge_surcharge: "override", badge_masque: "hidden",
    flt_abandonne: "Discontinued", badge_abandonne: "discontinued",
    origine_atelier: "Defined in {f}", origine_fichier: "Defined in {f} (never rewritten): saving writes an override in articles/atelier.yaml.",
    origine_surcharge: "Override, in articles/atelier.yaml, of the part from {f}.", original_modifie: "The original has changed since the override: review it, or revert to the original.",
    est_masque: "Hidden: no longer offered for selection (projects using it keep it).",
    cmd_ouvrir: "Open", cmd_copier: "Copy", cmd_supprimer: "Delete…", cmd_masquer: "Hide…", cmd_afficher: "Show again", cmd_original: "Revert to original…",
    t_commandes: "Part commands: right-click or Shift+F10 in the list",
    q_supprimer: "Delete {c} from {f}? Its 3D model and drawing are removed.",
    q_masquer: "{c} is defined in {f}, which is never rewritten: it will be hidden (no longer offered for selection; reversible: Show again).",
    q_original: "Remove the override of {c}? The part from {f} takes effect again.", confirmer: "Confirm",
    fait_supprime: "{c} deleted from {f}; library reloaded.", fait_masque: "{c} hidden ({f}); library reloaded.",
    fait_affiche: "{c} offered for selection again.", fait_original: "Override of {c} removed: the original takes effect again.",
    ecrit_surcharge: "Override of {c} written to {f}; library reloaded: it wins over the original.",
    saisie_gardee: "Changed while saving: the form keeps your input, save it again.",
    fiche_ouverte: "{c} · {f}", nouveau: "New part",
    chargement: "Loading…", sans_webgl: "3D preview unavailable (no WebGL).", ecriture_impossible: "Writing to the profile impossible: {r}",
    refus_lecture: "Editor is read-only", point_pose: "Point {m} placed ({x}; {y}; {z} mm)", usinage_pose: "Machining placed ({x}; {y} mm)",
  },
};

const UNITES = { tension: "V", courant: "A", modules: "", points_haut: "", points_bas: "", bornes: "", blocs: "" };
const COULEUR_POINT = "#1f8f4e";
const COULEUR_POINT_CHOISI = "#0a84ff";
const COULEUR_PERCAGE = "#d0302a";
const SNAP = 0.5;
/** Extensions acceptées (comme `POST …/atelier/importer`) : modèle 3D de l'article, fichier du fabricant. */
const EXT_MODELE = ["stp", "step", "glb", "stl"];
const EXT_CATALOGUE = ["edz", "zip", "xml", "bmecat"];

let A = null;

const arr = (v, pas = 0.01) => Math.round(v / pas) * pas;
const fmt = (v) => (Math.round(v * 100) / 100).toLocaleString(A?.langue || "fr", { maximumFractionDigits: 2 });
const nombre = (v) => { const x = parseFloat(String(v ?? "").replace(",", ".")); return Number.isFinite(x) ? x : null; };

function ta(cle, p = {}) {
  const s = TEXTES[A?.langue]?.[cle] ?? TEXTES.fr[cle] ?? cle;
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

function champ(libelle, controle, unite = "") {
  return h("label", { class: "at-champ" }, h("span", { class: "at-libelle" }, libelle), controle, unite ? h("span", { class: "at-unite" }, unite) : null);
}

function liste(valeur, options, onchange, attrs = {}) {
  const s = h("select", { ...attrs, onchange: () => onchange(s.value) });
  for (const o of options) s.append(h("option", { value: o.valeur, texte: o.libelle }));
  s.value = valeur ?? "";
  return s;
}

function saisie(valeur, onchange, attrs = {}) {
  const i = h("input", { value: valeur ?? "", ...attrs });
  i.addEventListener("input", () => onchange(i.value));
  return i;
}

// --- Ouverture -----------------------------------------------------------------------------------------------

/** Ouvre l'atelier dans le <dialog> `hote`. `ctx` : api, profil, langue, ecriture (écriture permise à l'acteur),
 *  message(texte, erreur), confirmer(texte, ok). */
export async function ouvrirAtelier(hote, ctx) {
  if (!A || A.hote !== hote || A.profil !== ctx.profil) {
    A = { hote, ...ctx, info: null, liste: [], importes: [], onglet: "forme", mode: "orbite", vues: { cotes: true, rail: true, points: true, percages: true },
          manuel: new Set(), suivi: 0 };
    construire();
  } else Object.assign(A, ctx);
  const messageEditeur = ctx.message;
  A.message = (texte, erreur = false) => { afficherEtat(texte, erreur); messageEditeur?.(texte, erreur); };
  if (!hote.open) hote.showModal();
  try {
    A.info = await A.api(`/profils/${A.profil}/atelier`);
  } catch (e) { A.message(e.message, true); return; }
  retraduire();
  await initialiser3d();
  if (!A.article) nouvelArticle("borne");
  chercher("");
}

/** Langue de l'interface changée : l'atelier se réécrit. */
export function retraduireAtelier(langue) {
  if (!A) return;
  A.langue = langue;
  if (A.hote.open) retraduire();
}

/** Thème changé : fond de la scène, étiquettes. */
export function teinterAtelier() {
  if (!A?.scene) return;
  A.scene.background = new THREE.Color(couleurTheme("--fond-3d", "#e9ecf0"));
  dessinerAnnotations();
  rendre();
}

function couleurTheme(nom, defaut) {
  return getComputedStyle(A.hote).getPropertyValue(nom).trim() || defaut;
}

function construire() {
  const d = A.hote;
  d.replaceChildren();
  d.setAttribute("aria-labelledby", "at-titre");
  d.addEventListener("cancel", (ev) => {  // Échap : d'abord le mode en cours (point, perçage, dessin du contour)
    if (A.profilDessin || A.mode !== "orbite") { ev.preventDefault(); A.profilDessin = null; choisirMode("orbite"); dessinerProfil(); }
  });
  const entete = h("header", { class: "at-entete" },
    h("strong", { id: "at-titre" }), h("span", { class: "at-sous-titre", id: "at-sous-titre" }),
    h("span", { class: "at-espace" }),
    h("button", { id: "at-nouveau", class: "at-bouton", "aria-haspopup": "menu", onclick: (ev) => menuNouveau(ev.currentTarget) }),
    // Deux sélecteurs de fichier, chacun avec ses formats : le modèle 3D de l'article ouvert (ou d'un nouvel article),
    // le fichier fabricant (nouvel article).
    h("input", { id: "at-fichier-modele", type: "file", hidden: true, accept: EXT_MODELE.map((x) => `.${x}`).join(","),
                 onchange: (ev) => { const f = ev.target.files?.[0]; ev.target.value = ""; if (f) recevoirFichier(f, A.choixModele || "modele"); } }),
    h("input", { id: "at-fichier-fabricant", type: "file", hidden: true, accept: EXT_CATALOGUE.map((x) => `.${x}`).join(","),
                 onchange: (ev) => { const f = ev.target.files?.[0]; ev.target.value = ""; if (f) recevoirFichier(f, "fabricant"); } }),
    h("button", { id: "at-aide", class: "at-bouton", onclick: () => window.open(`/guide/19-atelier-articles?langue=${A.langue}`, "_blank", "noopener") }),
    h("button", { id: "at-fermer", class: "at-bouton", onclick: () => A.hote.close() }));
  const gauche = h("aside", { class: "at-liste" },
    h("h3", { id: "at-gestion-titre" }),
    h("input", { id: "at-chercher", type: "search", oninput: (ev) => { clearTimeout(A.minChercher); A.minChercher = setTimeout(() => chercher(ev.target.value), 180); } }),
    // Gestion des articles (« Artikelverwaltung » d'EPLAN) : filtre par origine, commandes au clic droit sur la liste.
    h("select", { id: "at-filtre", class: "at-filtre", onchange: (ev) => { A.filtre = ev.target.value; chercher($a("#at-chercher").value); } }),
    // Filtre par propriété (filtres de la gestion des articles d'EPLAN) : `In>=10 ; fabricant=acme`.
    h("input", { id: "at-propriete", type: "search", class: "mono", oninput: (ev) => { clearTimeout(A.minChercher); A.minChercher = setTimeout(() => { A.propriete = ev.target.value.trim(); chercher($a("#at-chercher").value); }, 300); } }),
    // Schémas de filtre (« Filterschema » d'EPLAN, gardé par utilisateur) : recherche, origine et filtre par propriété.
    h("div", { class: "at-schemas" },
      h("select", { id: "at-schema-filtre", class: "at-filtre", onchange: (ev) => appliquerSchema(ev.target.value) }),
      h("button", { id: "at-schema-enregistrer", class: "at-bouton petit", onclick: () => enregistrerSchema() }, "+"),
      h("button", { id: "at-schema-supprimer", class: "at-bouton petit", onclick: () => supprimerSchema() }, "✕")),
    h("section", { id: "at-importes", hidden: true }, h("h3", { id: "at-importes-titre" }), h("ul", { class: "at-articles", id: "at-importes-liste" })),
    h("ul", { class: "at-articles", id: "at-articles", role: "listbox" }));
  const barre = h("div", { class: "at-barre", role: "toolbar" },
    h("div", { class: "at-groupe", role: "group" }, ...["face", "dessus", "cote", "iso", "ajuster"].map((v) =>
      h("button", { class: "at-bouton petit", "data-vue": v, onclick: () => vueNormalisee(v) }))),
    h("div", { class: "at-groupe", role: "group" }, ...["cotes", "rail", "points", "percages"].map((v) =>
      h("button", { class: "at-bouton petit", "data-bascule": v, "aria-pressed": "true", onclick: (ev) => basculer(v, ev.currentTarget) }))),
    h("div", { class: "at-groupe", role: "group" }, ...["orbite", "point", "percage"].map((m) =>
      h("button", { class: "at-bouton petit", "data-mode": m, "aria-pressed": m === "orbite" ? "true" : "false", onclick: () => choisirMode(m) }))));
  const zone = h("div", { class: "at-zone", id: "at-zone" },
    h("div", { class: "at-profil", id: "at-profil", hidden: true },
      h("div", { class: "at-profil-barre" }, h("strong", { id: "at-profil-titre" }),
        ...["din", "rectangle", "nouveau", "miroir"].map((x) => h("button", { class: "at-bouton petit", "data-profil": x, onclick: () => actionProfil(x) })),
        h("span", { class: "at-espace" }), h("span", { class: "mono at-coord", id: "at-profil-coord" })),
      h("div", { class: "at-profil-svg", id: "at-profil-svg" }),
      h("div", { class: "at-profil-pied" }, h("span", { id: "at-profil-aide" }), h("span", { id: "at-profil-sommet" }))),
    h("div", { class: "at-toile", id: "at-toile" }),
    h("div", { class: "at-depot", id: "at-depot", hidden: true }));
  const centre = h("div", { class: "at-centre" }, barre, zone, h("p", { class: "at-aide", id: "at-aide-mode", role: "status" }));
  const onglets = h("div", { class: "at-onglets", role: "tablist" }, ...["forme", "article", "raccordement", "percage", "accessoires"].map((o) =>
    h("button", { role: "tab", "data-onglet": o, onclick: () => choisirOnglet(o) })));
  const fiche = h("section", { class: "at-fiche" }, h("div", { class: "at-fiche-tete", id: "at-fiche-tete" }), onglets,
    h("div", { class: "at-onglet", id: "at-onglet", role: "tabpanel" }),
    h("footer", { class: "at-pied" }, h("div", { class: "at-constats", id: "at-constats", "aria-live": "polite" }),
      h("div", { class: "at-boutons" }, h("button", { id: "at-verifier", class: "at-bouton", onclick: () => verifier() }),
        h("button", { id: "at-enregistrer", class: "at-bouton at-principal", onclick: () => enregistrer() }))));
  // Bandeau d'état : le dernier message de l'atelier (fichier ajouté, nouvel article, format refusé…) reste lisible
  // dans la fenêtre, au-dessus de laquelle le message de l'éditeur ne s'affiche pas.
  const etat = h("p", { class: "at-etat", id: "at-etat", role: "status", "aria-live": "polite", hidden: true });
  d.append(entete, etat, h("div", { class: "at-corps" }, gauche, centre, fiche));
  // Glisser-déposer d'un fichier sur tout l'atelier : le cadre dit d'avance ce que chaque genre de fichier va faire
  // (le nom du fichier n'est connu qu'au dépôt) ; après le dépôt, un message dit ce qui a été fait.
  d.addEventListener("dragover", (ev) => {
    if (![...(ev.dataTransfer?.types || [])].includes("Files")) return;
    ev.preventDefault();
    const z = d.querySelector("#at-depot");
    if (z.hidden) {
      z.replaceChildren(h("strong", { texte: ta("depot_titre") }), h("span", { texte: ta("depot_modele", { c: cleAffichee() }) }),
                        h("span", { texte: ta("depot_catalogue") }));
      z.hidden = false;
    }
  });
  // Le cadre se retire quand on le quitte, ou quand le fichier sort de la fenêtre.
  d.addEventListener("dragleave", (ev) => {
    if (ev.target === d.querySelector("#at-depot") || !ev.relatedTarget || !d.contains(ev.relatedTarget)) d.querySelector("#at-depot").hidden = true;
  });
  d.addEventListener("drop", (ev) => {
    ev.preventDefault();
    d.querySelector("#at-depot").hidden = true;
    const f = ev.dataTransfer?.files?.[0];
    if (f) recevoirFichier(f, "fenetre");
  });
  d.addEventListener("keydown", (ev) => clavierProfil(ev));
}

function $a(sel) { return A.hote.querySelector(sel); }

/** Message dans le bandeau d'état de l'atelier (gardé jusqu'au suivant ; une erreur en rouge). */
function afficherEtat(texte, erreur) {
  const p = $a("#at-etat");
  if (!p) return;
  p.textContent = texte;
  p.classList.toggle("erreur", !!erreur);
  p.hidden = !texte;
}

function retraduire() {
  $a("#at-titre").textContent = ta("titre");
  const i = A.info;
  $a("#at-sous-titre").textContent = i ? `${ta("profil", { p: A.profil })} · ${i.ecriture_profil ? ta("fichier_atelier", { f: i.fichier }) : ta("lecture_seule", { r: i.raison || "" })}` : "";
  $a("#at-nouveau").textContent = `${ta("nouvel_article")} ▾`;
  $a("#at-nouveau").title = ta("t_nouvel_article");
  $a("#at-aide").textContent = ta("aide");
  $a("#at-fermer").textContent = ta("fermer");
  $a("#at-gestion-titre").textContent = ta("g_titre");
  $a("#at-gestion-titre").title = ta("t_commandes");
  const filtre = $a("#at-filtre");
  filtre.replaceChildren(...["tous", "atelier", "fichier", "surcharge", "masque", "abandonne"].map((f) => h("option", { value: f === "tous" ? "" : f, texte: ta(`flt_${f}`) })));
  filtre.value = A.filtre || "";
  filtre.setAttribute("aria-label", ta("filtre"));
  const prop = $a("#at-propriete");
  prop.placeholder = ta("propriete_aide");
  prop.title = ta("propriete_aide");
  prop.setAttribute("aria-label", ta("propriete"));
  $a("#at-schema-filtre").setAttribute("aria-label", ta("schemas_filtre"));
  $a("#at-schema-filtre").title = ta("schemas_filtre_aide");
  for (const [id, cle] of [["#at-schema-enregistrer", "enregistrer_schema"], ["#at-schema-supprimer", "supprimer_schema"]]) {
    $a(id).title = ta(cle);
    $a(id).setAttribute("aria-label", ta(cle));
  }
  remplirSchemas($a("#at-schema-filtre").value);
  $a("#at-chercher").placeholder = ta("chercher");
  $a("#at-chercher").setAttribute("aria-label", ta("chercher"));
  $a("#at-importes-titre").textContent = ta("articles_importes", { f: A.importesNom || "" });
  for (const b of A.hote.querySelectorAll("[data-vue]")) b.textContent = ta(`v_${b.dataset.vue}`);
  for (const b of A.hote.querySelectorAll("[data-bascule]")) b.textContent = ta(`b_${b.dataset.bascule}`);
  for (const b of A.hote.querySelectorAll("[data-mode]")) b.textContent = ta(`m_${b.dataset.mode}`);
  for (const b of A.hote.querySelectorAll("[data-onglet]")) b.textContent = ta(`o_${b.dataset.onglet}`);
  for (const b of A.hote.querySelectorAll("[data-profil]")) b.textContent = ta(`profil_${b.dataset.profil}`);
  $a("#at-profil-titre").textContent = ta("profil_titre");
  $a("#at-verifier").textContent = ta("verifier");
  $a("#at-enregistrer").textContent = ta("enregistrer");
  etatEnregistrer();
  afficherAideMode();
  afficherListe();
  afficherTete();
  afficherOnglet();
  dessinerProfil();
  dessinerAnnotations();
}

function etatEnregistrer() {
  const b = $a("#at-enregistrer");
  const raison = !A.ecriture ? ta("refus_lecture") : !A.info?.ecriture_profil ? ta("ecriture_impossible", { r: A.info?.raison || "" })
    : A.enregistrement === "surcharge" ? ta("origine_fichier", { f: A.fichier || "" }) : "";
  // Un article d'un autre fichier s'enregistre en surcharge (atelier.yaml) : le bouton n'est grisé que sans écriture.
  b.disabled = !A.ecriture || !A.info?.ecriture_profil;
  b.title = raison;
}

// --- Schémas de filtre de la gestion des articles -----------------------------------------------------------
// Comme EPLAN (schémas de filtre gardés par utilisateur) : un nom → recherche, filtre par origine et filtre par
// propriété, gardés dans le navigateur de l'utilisateur, par profil.

const cleSchemas = () => `tableau.atelier.schemas_filtre.${A.profil}`;
function schemasFiltre() {
  try { return JSON.parse(localStorage.getItem(cleSchemas()) || "{}") || {}; } catch { return {}; }
}
function garderSchemas(s) {
  try { localStorage.setItem(cleSchemas(), JSON.stringify(s)); } catch { /* stockage indisponible */ }
}
function remplirSchemas(choisi = "") {
  const sel = $a("#at-schema-filtre");
  const s = schemasFiltre();
  sel.replaceChildren(h("option", { value: "", texte: ta("schema_aucun") }),
                      ...Object.keys(s).sort().map((n) => h("option", { value: n, texte: n })));
  sel.value = s[choisi] ? choisi : "";
  $a("#at-schema-supprimer").disabled = !sel.value;
}
function appliquerSchema(nom) {
  const s = schemasFiltre()[nom];
  $a("#at-schema-supprimer").disabled = !s;
  if (!s) return;
  A.filtre = s.filtre || "";
  A.propriete = s.propriete || "";
  $a("#at-filtre").value = A.filtre;
  $a("#at-propriete").value = A.propriete;
  $a("#at-chercher").value = s.q || "";
  chercher(s.q || "");
}
async function enregistrerSchema() {
  if (!A.saisir) return;
  const v = await A.saisir({ titre: ta("enregistrer_schema"), champs: [
    { nom: "nom", libelle: ta("nom_schema"), requis: true, valeur: $a("#at-schema-filtre").value }] });
  if (!v?.nom) return;
  const s = schemasFiltre();
  s[v.nom] = { q: $a("#at-chercher").value.trim(), filtre: A.filtre || "", propriete: A.propriete || "" };
  garderSchemas(s);
  remplirSchemas(v.nom);
  A.message(ta("schema_enregistre", { n: v.nom }));
}
async function supprimerSchema() {
  const nom = $a("#at-schema-filtre").value;
  if (!nom || !await A.confirmer(ta("q_supprimer_schema", { n: nom }), ta("supprimer"))) return;
  const s = schemasFiltre();
  delete s[nom];
  garderSchemas(s);
  remplirSchemas("");
}

// --- Liste des articles -------------------------------------------------------------------------------------

async function chercher(q) {
  // Gestion des articles : tous les articles du profil, masqués compris, avec leur fichier et leur nature.
  const params = new URLSearchParams({ limite: "300" });
  if (q) params.set("q", q);
  if (A.filtre) params.set("filtre", A.filtre);
  if (A.propriete) params.set("propriete", A.propriete);
  try {
    A.liste = (await A.api(`/profils/${A.profil}/atelier/gestion?${params}`)).articles;
  } catch (e) { A.message(e.message, true); A.liste = []; }
  afficherListe();
}

function texteLangue(textes) {
  if (!textes || typeof textes !== "object") return textes || "";
  return textes[A.langue] || textes.fr || Object.values(textes)[0] || "";
}

function afficherListe() {
  const ul = $a("#at-articles");
  if (!ul) return;
  ul.replaceChildren();
  if (!A.liste.length) ul.append(h("li", { class: "at-vide", texte: ta("aucun_article") }));
  for (const a of A.liste) {
    const badges = [a.nature === "atelier" ? "atelier" : null, a.nature === "surcharge" ? "surcharge" : null, a.masque ? "masque" : null,
                    a.abandonne ? "abandonne" : null].filter(Boolean);
    ul.append(h("li", { role: "option", tabindex: "0", "aria-selected": a.cle === A.cle ? "true" : "false",
                        class: [a.cle === A.cle ? "choisi" : "", a.masque ? "masque" : "", a.abandonne ? "abandonne" : ""].filter(Boolean).join(" "),
                        title: [a.fichier || "", a.remplacant ? `→ ${a.remplacant}` : ""].filter(Boolean).join(" "),
                        onclick: () => ouvrirFiche(a.cle), ondblclick: () => ouvrirFiche(a.cle),
                        oncontextmenu: (ev) => { ev.preventDefault(); menuArticle(a, ev.clientX, ev.clientY); },
                        onkeydown: (ev) => {
                          if (ev.key === "Enter") ouvrirFiche(a.cle);
                          else if (ev.key === "ContextMenu" || (ev.key === "F10" && ev.shiftKey)) {
                            ev.preventDefault();
                            const r = ev.currentTarget.getBoundingClientRect();
                            menuArticle(a, r.left + 16, r.bottom);
                          } else if (ev.key === "Delete") { ev.preventDefault(); supprimerArticle(a); }
                        } },
      h("span", { class: "mono at-cle", texte: a.cle }),
      h("span", { class: "at-categorie" }, ...badges.map((b) => h("span", { class: `at-badge ${b}`, texte: ta(`badge_${b}`) })), badges.length ? " " : "", a.categorie || ""),
      h("span", { class: "at-designation", texte: texteLangue(a.designation) })));
  }
  const imp = $a("#at-importes");
  imp.hidden = !A.importes.length;
  const ui = $a("#at-importes-liste");
  ui.replaceChildren(...A.importes.map((x, i) => h("li", { tabindex: "0", onclick: () => reprendreImporte(i) },
    h("span", { class: "mono at-cle", texte: x.cle }), h("span", { class: "at-designation", texte: texteLangue(x.article.designation) }),
    h("span", { class: "at-categorie", texte: x.existe ? "≠" : "+" }))));
}

// --- Article courant ----------------------------------------------------------------------------------------

function articleVide() {
  return { fabricant: A.info?.fabricants?.[0]?.code || "", reference: "", designation: { fr: "", de: "", en: "" }, categorie: "",
           attributs: {}, dimensions: { largeur: 10, hauteur: 10, profondeur: 10 }, fixation: null, fonctions: [], accessoires: [],
           percage: { usinages: [] } };
}

function oublierOrigine() {
  A.nature = null;
  A.enregistrement = null;
  A.surcharge = null;
  A.masque = false;
}

function nouvelArticle(gabarit) {
  A.cle = null;
  A.fichier = null;
  A.modifiable = true;
  oublierOrigine();
  A.base = {};
  A.article = articleVide();
  A.rac = {};
  A.modele = null;
  A.modeleExistant = null;
  A.retire = false;
  A.paquet = null;
  A.fabricantNouveau = null;
  A.manuel = new Set();
  A.attributsProposes = new Set();
  A.dessin = gabarit ? { gabarit, parametres: defauts(gabarit) } : null;
  A.apercu = null;
  A.profilPoints = null;
  if (gabarit) A.article.designation = reproposerDesignation(A.article.designation, null, designationProposee(gabarit, A.dessin.parametres));
  if (gabarit === "profil") A.dessin.parametres.points = null;
  A.onglet = "forme";
  A.constats = null;
  afficherListe();
  afficherTete();
  afficherOnglet();
  etatEnregistrer();
  if (A.dessin) apercu(); else poserBoite();
}

function defauts(gabarit) {
  const g = A.info?.gabarits?.find((x) => x.code === gabarit);
  return Object.fromEntries((g?.parametres || []).filter((p) => p.type !== "profil").map((p) => [p.nom, p.defaut]));
}

async function ouvrirFiche(cle, { avantChargement = null } = {}) {
  let f;
  try { f = await A.api(`/profils/${A.profil}/atelier/articles/${encodeURIComponent(cle)}`); } catch (e) { A.message(e.message, true); return; }
  avantChargement?.();
  chargerFiche(f.article, { cle, fichier: f.fichier, modifiable: f.modifiable, dessin: f.dessin, modele: f.modele });
  A.nature = f.nature;
  A.enregistrement = f.enregistrement;
  A.surcharge = f.surcharge;
  A.masque = !!f.masque;
  afficherTete();
  etatEnregistrer();
}

function chargerFiche(article, { cle = null, fichier = null, modifiable = true, dessin = null, modele = null, fabricant = null } = {}) {
  oublierOrigine();
  A.cle = cle;
  A.fichier = fichier;
  A.modifiable = modifiable;
  A.base = structuredClone(article);
  const a = structuredClone(article);
  A.rac = { ...(a.dimensions?.raccordements || {}) };
  A.article = { ...articleVide(), ...a, designation: { fr: "", de: "", en: "", ...(a.designation || {}) },
                dimensions: a.dimensions ? { largeur: a.dimensions.largeur, hauteur: a.dimensions.hauteur, profondeur: a.dimensions.profondeur }
                  : { largeur: 10, hauteur: 10, profondeur: 10 },
                attributs: { ...(a.attributs || {}) }, fonctions: a.fonctions || [], accessoires: a.accessoires || [],
                percage: a.percage ? { ...a.percage, usinages: [...(a.percage.usinages || [])] } : { usinages: [] } };
  A.modele = null;
  A.modeleExistant = modele;
  A.retire = false;
  A.fabricantNouveau = fabricant;
  // Un article rouvert garde ce qui a été saisi : le gabarit ne réécrit que ses dimensions et son modèle.
  A.manuel = new Set(["raccordements", "fonctions", "percage", "categorie", "fixation", "attributs"]);
  A.attributsProposes = new Set();
  A.dessin = dessin ? structuredClone(dessin) : null;
  A.apercu = null;
  A.profilPoints = dessin?.parametres?.points || null;
  A.constats = null;
  afficherListe();
  afficherTete();
  afficherOnglet();
  etatEnregistrer();
  if (A.dessin) apercu();
  else if (modele?.url) chargerModeleUrl(modele);
  else poserBoite();
}

function afficherTete() {
  const t = $a("#at-fiche-tete");
  if (!t || !A.article) return;
  const cle = cleAffichee();
  const ecrire = A.ecriture && A.info?.ecriture_profil;
  const ligne = A.cle ? { cle: A.cle, nature: A.nature, fichier: A.fichier, masque: A.masque } : null;
  const origine = !A.cle ? ta("nouveau")
    : A.nature === "surcharge" ? ta("origine_surcharge", { f: A.fichier || "" })
    : A.nature === "fichier" ? ta("origine_fichier", { f: A.fichier || "" })
    : A.fichier ? ta("origine_atelier", { f: A.fichier }) : "";
  // Commandes de l'article ouvert (mêmes que le menu contextuel de la liste) : revenir à l'original, afficher, supprimer.
  const commandes = !ligne ? [] : [
    A.nature === "surcharge" ? h("button", { class: "at-bouton petit", disabled: !ecrire, onclick: () => revenirOriginal(ligne), texte: ta("cmd_original") }) : null,
    A.masque ? h("button", { class: "at-bouton petit", disabled: !ecrire, onclick: () => gerer("afficher", ligne), texte: ta("cmd_afficher") }) : null,
    !A.masque ? h("button", { class: "at-bouton petit at-danger", disabled: !ecrire, onclick: () => supprimerArticle(ligne),
                             texte: A.nature === "fichier" || A.nature === "surcharge" ? ta("cmd_masquer") : ta("cmd_supprimer") }) : null,
  ].filter(Boolean);
  // replaceChildren écrirait « null » pour une mention absente : seulement les éléments présents.
  t.replaceChildren(...[h("div", { class: "at-tete-ligne" }, h("strong", { class: "mono", texte: cle }), h("span", { class: "at-espace" }), ...commandes),
    h("span", { class: A.nature === "surcharge" || A.nature === "fichier" ? "at-alerte" : "at-discret", texte: origine }),
    A.surcharge?.original_modifie ? h("span", { class: "at-alerte", texte: ta("original_modifie") }) : null,
    A.masque ? h("span", { class: "at-alerte", texte: ta("est_masque") }) : null,
    A.base?.abandonne ? h("span", { class: "at-alerte", texte: ta("est_abandonne") }) : null].filter(Boolean));
}

// --- Gestion des articles : menu contextuel et commandes ----------------------------------------------------

/** Menu contextuel d'un article de la liste (règles du § 5 de la refonte : en tête l'article en gris, action
 *  principale en gras, « Supprimer » en dernier en rouge ; Échap, clic dehors). */
function menuArticle(a, x, y) {
  fermerMenuNouveau();
  const ecrire = A.ecriture && A.info?.ecriture_profil;
  const raison = !A.ecriture ? ta("refus_lecture") : !A.info?.ecriture_profil ? ta("ecriture_impossible", { r: A.info?.raison || "" }) : "";
  const m = h("div", { class: "at-menu contextuel", role: "menu", id: "at-menu" });
  const entree = (faire, titre, { principal = false, danger = false, ecrit = false } = {}) => h("button", {
    role: "menuitem", class: `at-menu-entree${principal ? " principal" : ""}${danger ? " danger" : ""}`,
    "aria-disabled": ecrit && !ecrire ? "true" : null, title: ecrit && !ecrire ? raison : null,
    onclick: () => { if (ecrit && !ecrire) return; fermerMenuNouveau(); faire(); } }, h("span", { class: "at-menu-titre", texte: titre }));
  const autre = a.nature === "fichier" || a.nature === "surcharge";
  m.append(h("div", { class: "at-menu-tete", texte: `${a.cle}${a.fichier ? ` · ${a.fichier}` : ""}` }),
    entree(() => ouvrirFiche(a.cle), ta("cmd_ouvrir"), { principal: true }),
    entree(async () => { await ouvrirFiche(a.cle); copierArticle(); }, ta("cmd_copier")));
  const gestion = [
    a.nature === "surcharge" ? entree(() => revenirOriginal(a), ta("cmd_original"), { ecrit: true }) : null,
    a.masque ? entree(() => gerer("afficher", a), ta("cmd_afficher"), { ecrit: true }) : null,
  ].filter(Boolean);
  if (gestion.length) m.append(h("hr"), ...gestion);
  if (!a.masque) m.append(h("hr"), entree(() => supprimerArticle(a), autre ? ta("cmd_masquer") : ta("cmd_supprimer"), { danger: true, ecrit: true }));
  m.style.left = `${x}px`;
  m.style.top = `${y}px`;
  A.hote.append(m);
  const l = m.getBoundingClientRect();  // reste dans la fenêtre, repositionné près des bords
  if (l.right > innerWidth - 8) m.style.left = `${Math.max(8, innerWidth - l.width - 8)}px`;
  if (l.bottom > innerHeight - 8) m.style.top = `${Math.max(8, innerHeight - l.height - 8)}px`;
  m.querySelector("button")?.focus();
  setTimeout(() => document.addEventListener("pointerdown", fermerMenuDehors, { once: true }), 0);
  m.addEventListener("keydown", (ev) => {
    const b = [...m.querySelectorAll("button")];
    const i = b.indexOf(document.activeElement);
    if (ev.key === "ArrowDown") { ev.preventDefault(); b[(i + 1) % b.length].focus(); }
    if (ev.key === "ArrowUp") { ev.preventDefault(); b[(i - 1 + b.length) % b.length].focus(); }
    if (ev.key === "Escape") { ev.preventDefault(); ev.stopPropagation(); fermerMenuNouveau(); }
  });
}

/** « Supprimer » : article de l'atelier retiré de atelier.yaml ; article d'un autre fichier masqué (son fichier n'est
 *  jamais réécrit). Confirmation, puis seconde confirmation si un projet l'emploie (le serveur les nomme). */
async function supprimerArticle(a) {
  if (!A.ecriture || !A.info?.ecriture_profil) return;
  const autre = a.nature === "fichier" || a.nature === "surcharge";
  const texte = ta(autre ? "q_masquer" : "q_supprimer", { c: a.cle, f: a.fichier || "" });
  if (!await A.confirmer(texte, autre ? ta("cmd_masquer") : ta("cmd_supprimer"))) return;
  await gerer("supprimer", a);
}

async function revenirOriginal(a) {
  if (!A.ecriture || !A.info?.ecriture_profil) return;
  if (!await A.confirmer(ta("q_original", { c: a.cle, f: a.fichier || "" }), ta("cmd_original"))) return;
  await gerer("original", a);
}

/** Commande de la gestion des articles (`supprimer`, `masquer`, `afficher`, `original`) ; 409 `utilise` : les
 *  projets qui emploient l'article, à confirmer. La liste et la fiche se relisent ensuite. */
async function gerer(action, a, confirmer = false) {
  if (!A.ecriture || !A.info?.ecriture_profil) return;
  let r;
  try {
    r = await A.api(`/profils/${A.profil}/atelier/gestion/${action}`, { method: "POST", body: { cle: a.cle, confirmer } });
  } catch (e) {
    if (e.statut === 409 && e.utilise && !confirmer) {
      if (await A.confirmer(e.message, ta("confirmer"))) return gerer(action, a, true);
      return;
    }
    A.message(e.message, true);
    return;
  }
  A.message(ta(`fait_${r.action}`, { c: a.cle, f: r.fichier }));
  A.info = await A.api(`/profils/${A.profil}/atelier`);
  await chercher($a("#at-chercher").value);
  if (A.cle === a.cle) {
    if (r.action === "supprime") nouvelArticle(null);
    else await ouvrirFiche(a.cle);
  }
}

/** Clé de l'article ouvert, telle qu'elle s'écrira (`fabricant:référence`). */
function cleAffichee() {
  return A?.cle || `${A?.article?.fabricant || "?"}:${A?.article?.reference || "…"}`;
}

function choisirOnglet(o) {
  A.onglet = o;
  afficherOnglet();
}

function afficherOnglet() {
  const p = $a("#at-onglet");
  if (!p || !A.article) return;
  for (const b of A.hote.querySelectorAll("[data-onglet]")) {
    b.setAttribute("aria-selected", b.dataset.onglet === A.onglet ? "true" : "false");
    b.classList.toggle("actif", b.dataset.onglet === A.onglet);
  }
  const contenu = { forme: ongletForme, article: ongletArticle, raccordement: ongletRaccordement, percage: ongletPercage, accessoires: ongletAccessoires }[A.onglet]();
  p.replaceChildren(...[contenu].flat());
  afficherConstats();
  $a("#at-profil").hidden = A.dessin?.gabarit !== "profil";
  redimensionner();
}

function menuNouveau(ancre) {
  fermerMenuNouveau();
  const m = h("div", { class: "at-menu", role: "menu", id: "at-menu" });
  const entree = (faire, titre, detail) => h("button", { role: "menuitem", class: "at-menu-entree", onclick: () => { fermerMenuNouveau(); faire(); } },
    h("span", { class: "at-menu-titre", texte: titre }), detail ? h("span", { class: "at-menu-detail", texte: detail }) : null);
  // Créer : vide, depuis un fichier (fabricant ou modèle 3D), copie ; puis dessiner avec un gabarit.
  m.append(h("div", { class: "at-menu-tete", texte: ta("n_titre") }),
    entree(() => nouvelArticle(null), ta("n_vide"), ta("n_vide_d")),
    entree(() => $a("#at-fichier-fabricant").click(), ta("n_fabricant"), ta("n_fabricant_d")),
    entree(() => choisirFichierModele("nouveau"), ta("n_modele"), ta("n_modele_d")),
    entree(() => copierArticle(), ta("n_copier"), ta("n_copier_d")),
    h("hr"), h("div", { class: "at-menu-tete", texte: ta("choisir_gabarit") }));
  for (const g of A.info?.gabarits || []) m.append(entree(() => nouvelArticle(g.code), ta(`g_${g.code}`), ta(`d_${g.code}`)));
  const r = ancre.getBoundingClientRect();
  m.style.left = `${r.left}px`;
  m.style.top = `${r.bottom + 4}px`;
  m.style.maxHeight = `${Math.max(200, innerHeight - r.bottom - 16)}px`;
  A.hote.append(m);
  // Reste dans la fenêtre : aligné sur le bord droit du bouton s'il déborderait à droite.
  const l = m.getBoundingClientRect();
  if (l.right > innerWidth - 8) m.style.left = `${Math.max(8, r.right - l.width)}px`;
  m.querySelector("button")?.focus();
  setTimeout(() => document.addEventListener("pointerdown", fermerMenuDehors, { once: true }), 0);
  m.addEventListener("keydown", (ev) => {
    const b = [...m.querySelectorAll("button")];
    const i = b.indexOf(document.activeElement);
    if (ev.key === "ArrowDown") { ev.preventDefault(); b[(i + 1) % b.length].focus(); }
    if (ev.key === "ArrowUp") { ev.preventDefault(); b[(i - 1 + b.length) % b.length].focus(); }
    if (ev.key === "Escape") { ev.preventDefault(); ev.stopPropagation(); fermerMenuNouveau(); ancre.focus(); }
  });
}
function fermerMenuDehors(ev) { if (!ev.target.closest?.("#at-menu")) fermerMenuNouveau(); }
function fermerMenuNouveau() { A.hote.querySelector("#at-menu")?.remove(); }

// --- Onglet Forme : gabarit et paramètres -------------------------------------------------------------------

function libelleChoix(nom, v) {
  if (nom.startsWith("couleur") || nom === "face_avant") return ta(`c_${v}`);
  if (nom === "type") return ta(`t_${v}`);
  if (nom === "fixation") return ta(`f_${v}`);
  if (nom === "filetage") return `M${v}`;
  if (nom === "pas") return `${fmt(v)} mm`;
  return String(v);
}

function ongletForme() {
  const sortie = [blocModele3d()];
  const options = [{ valeur: "", libelle: ta("sans_gabarit") }, ...(A.info?.gabarits || []).map((g) => ({ valeur: g.code, libelle: ta(`g_${g.code}`) }))];
  sortie.push(champ(ta("gabarit"), liste(A.dessin?.gabarit || "", options, (v) => {
    if (!v) { A.dessin = null; A.modele = null; A.retire = !!A.base?.modele_3d; afficherOnglet(); poserBoite(); return; }
    // Désignation : ce que proposait l'ancien gabarit (langue par langue) cède la place ; ce qui a été tapé reste.
    const avant = A.dessin ? designationProposee(A.dessin.gabarit, A.dessin.parametres) : null;
    A.dessin = { gabarit: v, parametres: defauts(v) };
    A.modele = null;
    // Autre gabarit : ce qu'il propose remplace ce que proposait le précédent (points, fonctions, perçage, catégorie).
    A.manuel = new Set();
    A.rac = {};
    A.pointCourant = null;
    A.article.fonctions = [];
    A.article.percage = { usinages: [] };
    A.article.categorie = "";
    A.article.designation = reproposerDesignation(A.article.designation, avant, designationProposee(v, A.dessin.parametres));
    afficherOnglet();
    apercu();
  })));
  if (!A.dessin) {
    sortie.push(h("p", { class: "at-discret", texte: ta("aucun_gabarit") }));
    sortie.push(blocDimensions(true));
    return sortie;
  }
  const g = A.info.gabarits.find((x) => x.code === A.dessin.gabarit);
  sortie.push(h("h3", { texte: ta("parametres") }));
  const grille = h("div", { class: "at-grille" });
  for (const p of g.parametres) {
    if (p.type === "profil") continue;
    const v = A.dessin.parametres[p.nom] ?? p.defaut;
    const changer = (x) => {
      // La désignation proposée suit le paramètre (type d'appareil, tension…), sans écraser ce qui a été tapé.
      const avant = designationProposee(A.dessin.gabarit, A.dessin.parametres);
      A.dessin.parametres[p.nom] = x;
      A.article.designation = reproposerDesignation(A.article.designation, avant, designationProposee(A.dessin.gabarit, A.dessin.parametres));
      apercu();
    };
    let c;
    if (p.type === "booleen") {
      c = h("input", { type: "checkbox", checked: !!v, onchange: (ev) => changer(ev.target.checked) });
      grille.append(h("label", { class: "at-case" }, c, h("span", { texte: ta(`p_${p.nom}`) })));
      continue;
    }
    if (p.type === "choix") c = liste(String(v), p.choix.map((x) => ({ valeur: String(x), libelle: libelleChoix(p.nom, x) })), changer);
    else c = saisie(v, (x) => { if (nombre(x) !== null) changer(nombre(x)); }, { inputmode: "decimal", size: 6, class: "mono", type: "text" });
    const unite = p.nom in UNITES ? UNITES[p.nom] : (p.type === "nombre" ? "mm" : "");
    grille.append(champ(ta(`p_${p.nom}`), c, unite));
  }
  sortie.push(grille, blocDimensions(false));
  if (A.dessin.gabarit === "profil") sortie.push(h("p", { class: "at-discret", texte: ta("profil_aide") }));
  return sortie;
}

// --- Onglet Forme : modèle 3D de l'article ------------------------------------------------------------------

/** Taille d'un fichier lisible (« 34 ko », « 1,2 Mo »). */
function tailleFichier(n) {
  if (!(n > 0)) return "";
  if (n < 1024) return `${n} o`;
  if (n < 1024 * 1024) return `${fmt(Math.round(n / 102.4) / 10)} ko`;
  return `${fmt(Math.round(n / 104857.6) / 10)} Mo`;
}

/** Fichier 3D de l'article ouvert : `{ nom, taille, source, nouveau, rotation }`, ou null (dessin, boîte). */
function fichierModele() {
  if (A.modele) {
    const source = A.modele.source === "step" || A.modele.source === "stp" ? (A.modele.octets ? "step" : "step_brut") : A.modele.format;
    return { nom: A.modele.nom, taille: A.modele.taille, source, nouveau: true, rotation: A.modele.rotation };
  }
  if (A.dessin || A.retire) return null;
  const m = A.base?.modele_3d;
  const fichier = A.modeleExistant?.fichier || m?.fichier;
  if (!fichier) return null;
  const e = A.modeleExistant || {};
  const source = e.source === "step" ? "step" : /\.(stp|step)$/i.test(fichier) ? "step_brut" : (e.format || fichier.split(".").pop().toLowerCase());
  return { nom: fichier.split("/").pop(), taille: e.taille, source, nouveau: false, rotation: m?.rotation };
}

/** Section « Modèle 3D » de l'onglet Forme : le fichier de l'article (nom, taille, source), le choisir, le déposer,
 *  le tourner par quarts de tour, le retirer ; sans fichier, ce que l'article montre à la place. */
function blocModele3d() {
  const f = fichierModele();
  const b = h("section", { class: "at-modele3d", "aria-labelledby": "at-m3d-titre" }, h("h3", { id: "at-m3d-titre", texte: ta("m3d_titre") }));
  if (f) {
    const details = [tailleFichier(f.taille), ta(`src_${f.source}`), ta(f.nouveau ? "m3d_nouveau" : "m3d_enregistre")].filter(Boolean).join(" · ");
    b.append(h("p", { class: "at-m3d-fichier" }, h("strong", { class: "mono", texte: f.nom })), h("p", { class: "at-discret", texte: details }));
    if (A.modele?.avertissement) b.append(h("p", { class: "at-alerte", texte: A.modele.avertissement }));
  } else if (A.dessin) {
    b.append(h("p", { class: "at-discret", texte: ta("m3d_gabarit", { g: ta(`g_${A.dessin.gabarit}`) }) }));
  } else {
    b.append(h("p", { class: "at-discret", texte: ta(A.retire ? "m3d_retire_info" : "m3d_aucun") }));
    // Article repris d'un paquet CADENAS : son modèle STEP est dans le zip, l'import ne le reprend pas.
    if (A.paquet && !A.cle) b.append(h("p", { class: "at-alerte", texte: ta("m3d_paquet", { f: A.paquet.nom, m: A.paquet.modeles.join(", ") }) }));
  }
  const boutons = h("div", { class: "at-ligne" },
    h("button", { class: "at-bouton", id: "at-m3d-choisir", title: ta("t_m3d_choisir"), texte: ta(f ? "m3d_remplacer" : "m3d_choisir"),
                  onclick: () => choisirFichierModele("modele") }));
  if (f || A.dessin) {
    boutons.append(h("button", { class: "at-bouton at-danger", id: "at-m3d-retirer", title: ta("t_m3d_retirer"), texte: ta("m3d_retirer"),
                                 onclick: () => retirerModele() }));
  }
  b.append(boutons);
  // Zone de dépôt visible : un modèle 3D seulement (un fichier fabricant ouvre un nouvel article : voir le menu).
  const zone = h("div", { class: "at-depot-modele", role: "button", tabindex: "0", title: ta("t_m3d_choisir"),
                          onclick: () => choisirFichierModele("modele"),
                          onkeydown: (ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); choisirFichierModele("modele"); } },
                          ondragover: (ev) => { ev.preventDefault(); ev.stopPropagation(); zone.classList.add("survol"); $a("#at-depot").hidden = true; },
                          ondragleave: () => zone.classList.remove("survol"),
                          ondrop: (ev) => {
                            ev.preventDefault(); ev.stopPropagation(); zone.classList.remove("survol");
                            const x = ev.dataTransfer?.files?.[0];
                            if (x) recevoirFichier(x, "modele");
                          } },
    h("span", { texte: ta("m3d_deposer") }), h("span", { class: "at-discret", texte: ta("m3d_formats") }));
  b.append(zone);
  if (A.modele) {
    b.append(h("div", { class: "at-ligne" }, h("span", { class: "at-libelle", texte: ta("rotation_modele") }),
      ...["x", "y", "z"].map((axe, i) => h("button", { class: "at-bouton petit", texte: `${axe} +90°`, onclick: () => tournerModele(i) })),
      h("span", { class: "mono", texte: `[${(A.modele.rotation || [0, 0, 0]).join(", ")}]` })));
  } else if (f && f.rotation && f.rotation.some((x) => Number(x))) {
    b.append(h("p", { class: "at-discret", texte: ta("m3d_rotation_fixe", { r: `[${f.rotation.join(", ")}]` }) }));
  }
  return b;
}

function choisirFichierModele(but) {
  A.choixModele = but;
  $a("#at-fichier-modele").click();
}

/** Plus de modèle 3D (ni fichier ni gabarit) : l'article redevient une boîte à ses dimensions. */
function retirerModele() {
  A.modele = null;
  A.dessin = null;
  A.retire = !!A.base?.modele_3d;
  A.profilPoints = null;
  A.apercu = null;
  afficherOnglet();
  poserBoite();
  A.message(ta("msg_retire", { c: cleAffichee() }));
}

/** Nouvel article : copie de l'article ouvert (fiche, dessin et modèle 3D), à enregistrer sous une autre référence. */
function copierArticle() {
  if (!A.article) return;
  const avant = cleAffichee();
  A.cle = null;
  A.fichier = null;
  A.modifiable = true;
  oublierOrigine();
  A.article.reference = "";
  A.constats = null;
  A.onglet = "article";
  afficherListe();
  afficherTete();
  afficherOnglet();
  etatEnregistrer();
  A.message(ta("msg_copie", { c: avant }));
}

function surRailDin(fixation) { return fixation === "rail_din_35" || fixation === "rail_din_15"; }

function blocDimensions(editable) {
  const d = A.article.dimensions;
  const b = h("div", { class: "at-dims" }, h("h3", { texte: ta("dimensions") }));
  const ligne = h("div", { class: "at-grille trois" });
  for (const k of ["largeur", "hauteur", "profondeur"]) {
    const i = saisie(d[k], (x) => {
      if (!(nombre(x) > 0)) return;
      d[k] = nombre(x);
      if (k === "profondeur") A.manuel.add("profondeur");
      // Un modèle affiché reste (posé par sa face avant) : seuls le rail et la plaque fantômes suivent.
      if (A.modele?.octets || (A.modeleExistant?.url && !A.modele)) dessinerAnnotations(); else poserBoite();
    }, { inputmode: "decimal", size: 6, class: "mono", disabled: !editable });
    const libelle = k === "profondeur" && surRailDin(A.article.fixation) && !A.apercu?.profil_couche ? ta("p_profondeur_rail") : ta(`p_${k}`);
    ligne.append(champ(libelle, i, "mm"));
  }
  b.append(ligne);
  if (!editable) b.append(h("p", { class: "at-discret", texte: ta("dimensions_gabarit") }));
  const prop = editable && !A.dessin && A.modele?.proposition;
  if (prop) {
    const t = decimal(A.modele.mesure.dimensions.profondeur), p = decimal(prop.valeur);
    if (A.manuel.has("profondeur") && Math.abs(prop.valeur - d.profondeur) > 0.05) {
      b.append(h("p", { class: "at-discret" }, ta("mesure_manuelle", { p }), " ",
        h("button", { class: "at-bouton petit", texte: ta("prendre", { p }), onclick: () => {
          A.manuel.delete("profondeur"); appliquerMesure(); afficherOnglet(); dessinerAnnotations(); } })));
    } else if (surRailDin(A.article.fixation)) {
      b.append(h("p", { class: prop.source === "boite" ? "at-alerte" : "at-discret", texte: ta(`mesure_${prop.source}`, { p, t }) }));
    }
  }
  return b;
}

function decimal(v) { return A.langue === "en" ? String(v) : String(v).replace(".", ","); }

/** Dimensions d'un modèle importé (`A.modele.mesure`, lue par le serveur sur le modèle tourné) : largeur et hauteur
 *  de sa boîte ; profondeur, sur un rail DIN, comptée au-dessus du rail (plan d'appui trouvé, sinon celle de la fiche,
 *  sinon la boîte) : le crochet du modèle plonge dans le rail. Une profondeur saisie à la main est gardée. */
function propositionProfondeur() {
  const m = A.modele?.mesure;
  if (!m?.dimensions) return null;
  const f = A.article.fixation;
  const appui = surRailDin(f) ? m.appui?.[f] : null;
  if (appui) return { valeur: appui.hauteur, source: "appui", axe: appui.axe };
  const fiche = Number(A.base?.dimensions?.profondeur);
  if (surRailDin(f) && fiche > 0) return { valeur: fiche, source: "fiche" };
  return { valeur: m.dimensions.profondeur, source: "boite" };
}

function appliquerMesure() {
  const m = A.modele?.mesure;
  if (A.dessin || !m?.dimensions) return;
  const d = A.article.dimensions;
  d.largeur = m.dimensions.largeur;
  d.hauteur = m.dimensions.hauteur;
  A.modele.proposition = propositionProfondeur();
  if (!A.manuel.has("profondeur")) d.profondeur = A.modele.proposition.valeur;
}

// --- Onglet Article -----------------------------------------------------------------------------------------

function ongletArticle() {
  const a = A.article;
  const fabricants = [...(A.info?.fabricants || []).map((f) => ({ valeur: f.code, libelle: `${f.code} — ${f.nom}` }))];
  if (A.fabricantNouveau) fabricants.push({ valeur: A.fabricantNouveau.code, libelle: `${A.fabricantNouveau.code} — ${A.fabricantNouveau.nom} (+)` });
  fabricants.push({ valeur: "__nouveau", libelle: ta("nouveau_fabricant") });
  const sortie = [];
  const fab = liste(a.fabricant, fabricants, (v) => {
    if (v === "__nouveau") { A.fabricantNouveau = A.fabricantNouveau || { code: "", nom: "" }; a.fabricant = A.fabricantNouveau.code; }
    else a.fabricant = v;
    afficherOnglet(); afficherTete();
  });
  sortie.push(champ(ta("fabricant"), fab));
  if (A.fabricantNouveau && (a.fabricant === A.fabricantNouveau.code)) {
    sortie.push(h("div", { class: "at-grille" },
      champ(ta("code_fabricant"), saisie(A.fabricantNouveau.code, (v) => { A.fabricantNouveau.code = v.trim().toLowerCase(); a.fabricant = A.fabricantNouveau.code; afficherTete(); }, { class: "mono", pattern: "[a-z0-9_.\\-]+", onchange: () => afficherOnglet() })),
      champ(ta("nom_fabricant"), saisie(A.fabricantNouveau.nom, (v) => { A.fabricantNouveau.nom = v; }))));
  }
  sortie.push(champ(ta("reference"), saisie(a.reference, (v) => { a.reference = v.trim(); afficherTete(); }, { class: "mono" })));
  const des = h("div", { class: "at-grille une" });
  for (const l of ["fr", "de", "en"]) des.append(champ(`${ta("designation")} (${l})`, saisie(a.designation[l], (v) => { a.designation[l] = v; })));
  sortie.push(des);
  const cat = saisie(a.categorie, (v) => { a.categorie = v.trim(); A.manuel.add("categorie"); }, { list: "at-categories", class: "mono" });
  sortie.push(champ(ta("categorie"), cat), h("datalist", { id: "at-categories" }, ...(A.info?.categories || []).map((c) => h("option", { value: c }))));
  sortie.push(champ(ta("fixation"), liste(a.fixation || "", [{ valeur: "", libelle: "—" }, ...(A.info?.fixations || []).map((f) => ({ valeur: f, libelle: ta(`f_${f}`) }))],
    (v) => { a.fixation = v || null; A.manuel.add("fixation"); appliquerMesure(); afficherOnglet(); dessinerAnnotations(); })));
  sortie.push(blocDimensions(!A.dessin));
  const deg = a.degagements || {};
  const ld = h("div", { class: "at-grille quatre" });
  for (const k of ["haut", "bas", "gauche", "droite"]) {
    ld.append(champ(ta(k), saisie(deg[k] ?? "", (v) => { a.degagements = { ...(a.degagements || {}), [k]: nombre(v) ?? 0 }; }, { inputmode: "decimal", size: 4, class: "mono" }), "mm"));
  }
  sortie.push(h("h3", { texte: ta("degagements") }), ld);
  sortie.push(h("h3", { texte: ta("attributs") }));
  const t = h("table", { class: "at-table" }, h("thead", {}, h("tr", {}, h("th", { texte: ta("nom") }), h("th", { texte: ta("valeur") }), h("th"))));
  const tb = h("tbody");
  for (const [k, v] of Object.entries(a.attributs)) {
    let nomCourant = k;
    tb.append(h("tr", {},
      h("td", {}, saisie(k, (x) => { const val = a.attributs[nomCourant]; delete a.attributs[nomCourant]; nomCourant = x.trim(); if (nomCourant) a.attributs[nomCourant] = val; A.manuel.add("attributs"); }, { class: "mono", size: 12 })),
      h("td", {}, saisie(typeof v === "object" ? JSON.stringify(v) : v, (x) => { a.attributs[nomCourant] = x; A.manuel.add("attributs"); }, { size: 14 })),
      h("td", {}, h("button", { class: "at-bouton petit at-danger", "aria-label": ta("supprimer"), texte: "×", onclick: () => { delete a.attributs[nomCourant]; A.manuel.add("attributs"); afficherOnglet(); } }))));
  }
  t.append(tb);
  sortie.push(t, h("button", { class: "at-bouton petit", texte: ta("ajouter_attribut"), onclick: () => { let n = "attribut", k = 1; while (`${n}${k}` in a.attributs) k++; a.attributs[`${n}${k}`] = ""; afficherOnglet(); } }));
  // Article abandonné (« Auslaufartikel » d'EPLAN) et son article de remplacement (« Ersatzartikel »).
  sortie.push(h("label", { class: "at-case" }, h("input", { type: "checkbox", checked: !!a.abandonne, onchange: (ev) => { a.abandonne = ev.target.checked; } }),
    h("span", { texte: ta("abandonne") })));
  sortie.push(champ(ta("remplacant"), saisie(a.remplacant || "", (v) => { a.remplacant = v.trim() || null; }, { class: "mono", placeholder: ta("remplacant_aide"), title: ta("remplacant_aide") })));
  sortie.push(champ(ta("notes"), h("textarea", { rows: 2, value: a.notes || "", oninput: (ev) => { a.notes = ev.target.value || null; } })));
  return sortie;
}

// --- Onglet Raccordement : points et fonctions --------------------------------------------------------------

function marquagesConnus() { return Object.keys(A.rac); }

function ongletRaccordement() {
  const sortie = [h("h3", { texte: ta("points") })];
  const t = h("table", { class: "at-table" }, h("thead", {}, h("tr", {}, ...["marquage", "x", "y", "z"].map((k) => h("th", { texte: ta(k) })), h("th"), h("th"))));
  const tb = h("tbody");
  const marques = marquagesConnus();
  if (!marques.length) sortie.push(h("p", { class: "at-discret", texte: ta("aucun_point") }));
  for (const m of marques) {
    const p = A.rac[m];
    let courant = m;
    const tr = h("tr", { class: A.pointCourant === m ? "choisi" : "", onclick: (ev) => { if (ev.target.tagName !== "INPUT" && ev.target.tagName !== "BUTTON") { A.pointCourant = courant; afficherOnglet(); dessinerAnnotations(); } } },
      h("td", {}, saisie(m, (x) => { x = x.trim(); if (!x || (x !== courant && x in A.rac)) return; A.rac[x] = A.rac[courant]; delete A.rac[courant]; renommerMarquage(courant, x); courant = x; A.pointCourant = x; A.manuel.add("raccordements"); dessinerAnnotations(); }, { class: "mono", size: 4 })),
      ...["x", "y", "z"].map((k) => h("td", {}, saisie(p[k], (x) => { if (nombre(x) !== null && nombre(x) >= 0) { A.rac[courant][k] = nombre(x); A.manuel.add("raccordements"); dessinerAnnotations(); } }, { class: "mono", size: 5, inputmode: "decimal" }))),
      h("td", {}, h("button", { class: "at-bouton petit", texte: "⌖", title: ta("placer"), "aria-label": ta("placer"), onclick: () => { A.pointCourant = courant; choisirMode("point"); } })),
      h("td", {}, h("button", { class: "at-bouton petit at-danger", texte: "×", "aria-label": ta("supprimer"), onclick: () => { delete A.rac[courant]; A.manuel.add("raccordements"); afficherOnglet(); dessinerAnnotations(); } })));
    tb.append(tr);
  }
  t.append(tb);
  sortie.push(t, h("div", { class: "at-ligne" },
    h("button", { class: "at-bouton petit", texte: ta("ajouter_point"), onclick: () => { const m = prochainMarquage(); A.rac[m] = { x: 0, y: 0, z: 0 }; A.pointCourant = m; A.manuel.add("raccordements"); afficherOnglet(); choisirMode("point"); } }),
    h("button", { class: "at-bouton petit", texte: ta("placer"), disabled: !A.pointCourant, onclick: () => choisirMode("point") })));
  // Fonctions
  sortie.push(h("h3", { texte: ta("fonctions") }), h("p", { class: "at-discret", texte: ta("fonctions_aide") }));
  const defs = A.info?.definitions || [];
  const options = defs.filter((d) => d.points.length).map((d) => ({ valeur: d.code, libelle: `${texteLangue(d.libelle) || d.code} (${d.code})` }));
  const dl = h("datalist", { id: "at-marquages" }, ...marques.map((m) => h("option", { value: m })));
  sortie.push(dl);
  A.article.fonctions.forEach((f, i) => {
    const d = defs.find((x) => x.code === f.definition);
    const bloc = h("div", { class: "at-fonction" });
    bloc.append(h("div", { class: "at-ligne" },
      liste(f.definition, options, (v) => { f.definition = v; const dd = defs.find((x) => x.code === v); f.points = (dd?.points || []).map((p, k) => ({ marquage: f.points?.[k]?.marquage || "", point: p })); A.manuel.add("fonctions"); afficherOnglet(); }, { "aria-label": ta("definition") }),
      saisie(typeof f.nom === "object" ? texteLangue(f.nom) : f.nom, (v) => { f.nom = v; A.manuel.add("fonctions"); }, { size: 10, "aria-label": ta("nom") }),
      h("label", { class: "at-case" }, h("input", { type: "radio", name: "at-principale", checked: !!f.principale, onchange: () => { A.article.fonctions.forEach((x) => { delete x.principale; }); f.principale = true; A.manuel.add("fonctions"); } }), h("span", { texte: ta("principale") })),
      h("button", { class: "at-bouton petit at-danger", texte: "×", "aria-label": ta("supprimer"), onclick: () => { A.article.fonctions.splice(i, 1); A.manuel.add("fonctions"); afficherOnglet(); } })));
    const pts = h("div", { class: "at-points" });
    const logiques = d?.points || [];
    // Points de la fonction : chaque point saisi (un même point logique peut revenir : borne à 3 conducteurs)
    f.points = f.points || [];
    f.points.forEach((p, k) => {
      pts.append(h("label", { class: "at-point" }, liste(p.point, logiques.map((x) => ({ valeur: x, libelle: x })), (v) => { p.point = v; A.manuel.add("fonctions"); }, { "aria-label": ta("point_logique", { p: k + 1 }) }),
        h("span", { texte: "→" }), saisie(p.marquage, (v) => { p.marquage = v.trim(); A.manuel.add("fonctions"); }, { list: "at-marquages", size: 4, class: "mono", "aria-label": ta("marquage") }),
        h("button", { class: "at-bouton mini at-danger", texte: "×", "aria-label": ta("supprimer"), onclick: () => { f.points.splice(k, 1); A.manuel.add("fonctions"); afficherOnglet(); } })));
    });
    pts.append(h("button", { class: "at-bouton mini", texte: "+", "aria-label": ta("ajouter_point"), onclick: () => { f.points.push({ marquage: "", point: logiques[f.points.length % Math.max(1, logiques.length)] || "" }); afficherOnglet(); } }));
    bloc.append(pts);
    sortie.push(bloc);
  });
  sortie.push(h("button", { class: "at-bouton petit", texte: ta("ajouter_fonction"), onclick: () => {
    const d = defs.find((x) => x.points.length);
    if (!d) return;
    A.article.fonctions.push({ definition: d.code, nom: d.code, ...(A.article.fonctions.length ? {} : { principale: true }), points: d.points.map((p) => ({ marquage: "", point: p })) });
    A.manuel.add("fonctions");
    afficherOnglet();
  } }));
  return sortie;
}

function renommerMarquage(avant, apres) {
  for (const f of A.article.fonctions) for (const p of f.points || []) if (p.marquage === avant) p.marquage = apres;
}

function prochainMarquage() {
  let n = 1;
  while (String(n) in A.rac) n++;
  return String(n);
}

// --- Onglet Perçage -----------------------------------------------------------------------------------------

function ongletPercage() {
  const pc = A.article.percage;
  const sortie = [h("h3", { texte: ta("usinages") })];
  if (!pc.usinages.length) sortie.push(h("p", { class: "at-discret", texte: ta("aucun_usinage") }));
  pc.usinages.forEach((u, i) => {
    const maj = (k, v) => { if (v === null || v === "") delete u[k]; else u[k] = v; A.manuel.add("percage"); dessinerAnnotations(); };
    const num = (k, taille = 4) => saisie(u[k] ?? "", (x) => maj(k, nombre(x)), { size: taille, class: "mono", inputmode: "decimal", "aria-label": ta(k === "x" || k === "y" ? k : k) });
    const ligne = h("div", { class: "at-usinage" },
      liste(u.type, (A.info?.usinages || []).map((x) => ({ valeur: x, libelle: ta(`u_${x}`) })), (v) => { u.type = v; if (v === "taraudage" && !u.filetage) u.filetage = "M4"; if (v === "decoupe_rectangulaire") { u.largeur ??= 20; u.hauteur ??= 20; } else if (!u.diametre && v !== "taraudage") u.diametre = 5; A.manuel.add("percage"); afficherOnglet(); dessinerAnnotations(); }, { "aria-label": ta("type_usinage") }));
    if (u.type === "taraudage") ligne.append(champ(ta("filetage"), saisie(u.filetage || "M4", (x) => maj("filetage", x.trim() || "M4"), { size: 4, class: "mono" })));
    else if (u.type === "decoupe_rectangulaire") ligne.append(champ("L", num("largeur")), champ("H", num("hauteur")), champ(ta("rayon"), num("rayon", 3)));
    else ligne.append(champ(ta("diametre"), num("diametre")));
    ligne.append(champ("x", num("x", 5)), champ("y", num("y", 5)));
    if (A.apercu?.profil_couche || u.pas) ligne.append(champ(ta("pas"), num("pas")), champ(ta("bout"), num("bout")));
    ligne.append(h("button", { class: "at-bouton petit at-danger", texte: "×", "aria-label": ta("supprimer"), onclick: () => { pc.usinages.splice(i, 1); A.manuel.add("percage"); afficherOnglet(); dessinerAnnotations(); } }));
    sortie.push(ligne);
  });
  sortie.push(h("div", { class: "at-ligne" },
    h("button", { class: "at-bouton petit", texte: ta("ajouter_usinage"), onclick: () => { choisirMode("percage"); } }),
    h("label", { class: "at-case" }, h("input", { type: "checkbox", checked: !!pc.toujours, onchange: (ev) => { pc.toujours = ev.target.checked; A.manuel.add("percage"); } }), h("span", { texte: ta("toujours") }))));
  return sortie;
}

// --- Onglet Accessoires -------------------------------------------------------------------------------------

function ongletAccessoires() {
  const acc = A.article.accessoires;
  const sortie = [h("h3", { texte: ta("accessoires") }), h("datalist", { id: "at-cles" }, ...A.liste.map((a) => h("option", { value: a.cle }, texteLangue(a.designation))))];
  acc.forEach((x, i) => {
    sortie.push(h("div", { class: "at-ligne" },
      saisie(x.article, (v) => { x.article = v.trim(); }, { list: "at-cles", class: "mono", size: 18, "aria-label": ta("article") }),
      saisie(x.quantite ?? 1, (v) => { x.quantite = nombre(v) || 1; }, { size: 3, class: "mono", inputmode: "decimal", "aria-label": ta("quantite") }),
      liste(x.implantation || "", ["", "butee", "plaque_extremite", "separateur"].map((v) => ({ valeur: v, libelle: ta(`i_${v || "aucune"}`) })),
        (v) => { if (v) x.implantation = v; else delete x.implantation; }, { "aria-label": ta("implantation") }),
      h("button", { class: "at-bouton petit at-danger", texte: "×", "aria-label": ta("supprimer"), onclick: () => { acc.splice(i, 1); afficherOnglet(); } })));
  });
  sortie.push(h("button", { class: "at-bouton petit", texte: ta("ajouter_accessoire"), onclick: () => { acc.push({ article: "", quantite: 1 }); afficherOnglet(); } }));
  return sortie;
}

// --- Aperçu (serveur) ---------------------------------------------------------------------------------------

function apercu() {
  clearTimeout(A.minApercu);
  A.minApercu = setTimeout(async () => {
    if (!A.dessin) return;
    const n = ++A.suivi;
    const parametres = { ...A.dessin.parametres };
    if (A.dessin.gabarit === "profil") parametres.points = A.profilPoints || A.dessin.parametres.points || null;
    let r;
    try {
      r = await A.api(`/profils/${A.profil}/atelier/apercu`, { method: "POST", body: { gabarit: A.dessin.gabarit, parametres } });
    } catch (e) { if (n === A.suivi) { A.constats = { erreurs: [e.message], avertissements: [] }; afficherConstats(); } return; }
    if (n !== A.suivi) return;
    appliquerApercu(r);
  }, 140);
}

function appliquerApercu(r) {
  A.apercu = r;
  const a = A.article;
  const { raccordements, ...dims } = r.dimensions;
  a.dimensions = dims;
  if (raccordements && !A.manuel.has("raccordements")) A.rac = { ...raccordements };
  if (!A.manuel.has("fonctions") && r.fonctions?.length) a.fonctions = structuredClone(r.fonctions);
  if (!A.manuel.has("percage")) a.percage = r.percage ? structuredClone(r.percage) : { usinages: [] };
  if (!A.manuel.has("fixation")) a.fixation = r.fixation || null;
  if (!A.manuel.has("categorie") && r.categorie) a.categorie = r.categorie;
  if (!A.manuel.has("attributs")) {
    for (const k of A.attributsProposes) delete a.attributs[k];
    A.attributsProposes = new Set(Object.keys(r.attributs || {}));
    Object.assign(a.attributs, r.attributs || {});
  }
  if (A.dessin?.gabarit === "profil") {
    A.profilPoints = r.profil;
    A.dessin.parametres.points = r.profil;
    dessinerProfil();
  }
  if (!A.constats?.ecrit) A.constats = null;
  if (A.onglet !== "forme" || !document.activeElement?.closest?.(".at-onglet")) afficherOnglet();
  else afficherConstats();
  chargerGlb(base64(r.glb), "glb", null);
}

function base64(s) {
  const b = atob(s);
  const u = new Uint8Array(b.length);
  for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i);
  return u.buffer;
}

// --- Import ---------------------------------------------------------------------------------------------------

/** Genre d'un fichier d'après son extension : `modele` (3D), `catalogue` (fichier du fabricant) ou null. */
function genreFichier(nom) {
  const ext = String(nom || "").toLowerCase().split(".").pop();
  return EXT_MODELE.includes(ext) ? "modele" : EXT_CATALOGUE.includes(ext) ? "catalogue" : null;
}

/** Fichier choisi ou déposé. `but` : `modele` (section Modèle 3D : ajouté à l'article ouvert), `nouveau` (Nouvel
 *  article › Depuis un modèle 3D), `fabricant` (Nouvel article › Depuis un fichier fabricant) ou `fenetre` (déposé
 *  sur l'atelier : un modèle va à l'article ouvert, un fichier fabricant ouvre un nouvel article). Chaque cas finit
 *  par un message qui dit ce qui a été fait ; un format inconnu, par la liste des formats acceptés. */
async function recevoirFichier(fichier, but) {
  const genre = genreFichier(fichier.name);
  if (!genre) { A.message(ta("msg_format", { f: fichier.name }), true); return; }
  if (genre === "catalogue" && (but === "modele" || but === "nouveau")) { A.message(ta("msg_pas_modele", { f: fichier.name }), true); return; }
  if (genre === "modele" && but === "fabricant") but = "nouveau";
  let r;
  try {
    r = await A.api(`/profils/${A.profil}/atelier/importer?nom=${encodeURIComponent(fichier.name)}`,
                    { method: "POST", type: "application/octet-stream", body: fichier });
  } catch (e) { A.message(e.message, true); return; }
  if (r.genre === "catalogue") { recevoirCatalogue(r, fichier); return; }
  if (but === "nouveau") nouvelArticle(null);
  // Modèle 3D : l'article ouvert prend ce modèle (dimensions lues), à la place d'un gabarit ou d'un autre fichier.
  A.dessin = null;
  A.retire = false;
  A.profilPoints = null;
  A.manuel.add("raccordements");
  A.modele = { jeton: r.jeton, format: r.format, source: r.source || r.format, nom: fichier.name, taille: fichier.size,
               rotation: [0, 0, 0], avertissement: r.avertissement,
               mesure: r.dimensions ? { dimensions: r.dimensions, appui: r.appui || {} } : null };
  if (!A.article.reference) A.article.reference = fichier.name.replace(/\.[^.]+$/, "");
  appliquerMesure();
  A.onglet = "forme";
  afficherTete();
  afficherOnglet();
  A.message(but === "nouveau" ? ta("msg_nouveau_modele", { f: fichier.name }) : ta("msg_modele_ajoute", { f: fichier.name, c: cleAffichee() }));
  if (r.apercu) { A.modele.octets = base64(r.apercu); chargerGlb(A.modele.octets, r.format, "importe"); } else poserBoite();
}

/** Fichier du fabricant lu : ses articles en tête de la liste, le premier ouvert comme nouvel article. */
function recevoirCatalogue(r, fichier) {
  A.importes = r.articles;
  A.importesNom = fichier.name;
  $a("#at-importes-titre").textContent = ta("articles_importes", { f: fichier.name });
  afficherListe();
  if (!r.articles.length) A.message(ta("msg_catalogue_vide", { f: fichier.name }), true);
  else {
    reprendreImporte(0);
    A.message(ta("msg_nouveau_catalogue", { f: fichier.name, c: r.articles[0].cle, n: r.articles.length }));
  }
  A.paquet = r.modeles_paquet?.length ? { nom: fichier.name, modeles: r.modeles_paquet } : null;
  if (A.paquet) afficherOnglet();
  if (r.constats?.length) { A.constats = { erreurs: [], avertissements: r.constats }; afficherConstats(); }
}

function reprendreImporte(i) {
  const x = A.importes[i];
  chargerFiche(x.article, { fabricant: x.fabricant });
  A.manuel = new Set();
  A.cle = null;
  if (x.fabricant) A.fabricantNouveau = { ...x.fabricant };
  afficherTete();
}

async function tournerModele(axe) {
  const modele = A.modele;
  const r = modele.rotation;
  r[axe] = (r[axe] + 90) % 360;
  const voulue = String(r);
  // Le serveur relit la boîte et le plan d'appui sur le rail du modèle tourné.
  if (modele.mesure) {
    try {
      const m = await A.api(`/profils/${A.profil}/atelier/modele`, { method: "POST", body: { jeton: modele.jeton, rotation: [...r] } });
      if (A.modele !== modele || String(modele.rotation) !== voulue) return;  // tourné encore entre-temps
      if (m.dimensions) { modele.mesure = { dimensions: m.dimensions, appui: m.appui || {} }; appliquerMesure(); }
    } catch (e) { A.message(e.message, true); }
  }
  if (modele.octets) chargerGlb(modele.octets, modele.format, "importe");
  afficherOnglet();
}

// --- Vérifier, enregistrer ------------------------------------------------------------------------------------

function articleSaisi() {
  const a = structuredClone(A.base || {});
  const s = A.article;
  a.fabricant = s.fabricant;
  a.reference = s.reference;
  a.designation = Object.fromEntries(Object.entries(s.designation).filter(([, v]) => v && v.trim()));
  a.categorie = s.categorie || "";
  if (s.fixation) a.fixation = s.fixation; else delete a.fixation;
  const attributs = Object.fromEntries(Object.entries(s.attributs).filter(([k, v]) => k && v !== "" && v !== null));
  if (Object.keys(attributs).length) a.attributs = attributs; else delete a.attributs;
  a.dimensions = { largeur: s.dimensions.largeur, hauteur: s.dimensions.hauteur, profondeur: s.dimensions.profondeur };
  for (const k of ["profondeur_montage", "profondeur_utile", "section_utile", "reserve_raccordement"]) if (A.base?.dimensions?.[k] !== undefined) a.dimensions[k] = A.base.dimensions[k];
  if (A.dessin?.gabarit === "goulotte" && A.apercu) a.dimensions.section_utile = A.apercu.dimensions.section_utile;
  const rac = Object.fromEntries(Object.entries(A.rac).filter(([m]) => m));
  if (Object.keys(rac).length) a.dimensions.raccordements = rac;
  const deg = s.degagements && Object.fromEntries(Object.entries(s.degagements).filter(([, v]) => v));
  if (deg && Object.keys(deg).length) a.degagements = deg; else delete a.degagements;
  if (s.percage?.usinages?.length) a.percage = { ...s.percage, usinages: s.percage.usinages.map((u) => Object.fromEntries(Object.entries(u).filter(([, v]) => v !== null && v !== undefined))) };
  else delete a.percage;
  a.fonctions = (s.fonctions || []).map((f) => ({ ...f, points: (f.points || []).filter((p) => p.marquage && p.point) }));
  if (!a.fonctions.length) delete a.fonctions;
  a.accessoires = (s.accessoires || []).filter((x) => x.article);
  if (!a.accessoires.length) delete a.accessoires;
  if (s.notes) a.notes = s.notes; else delete a.notes;
  if (s.abandonne) a.abandonne = true; else delete a.abandonne;
  if (s.remplacant) a.remplacant = s.remplacant; else delete a.remplacant;
  if (A.dessin || A.modele || A.retire) delete a.modele_3d;
  return a;
}

function corpsEnvoi(remplacer = false) {
  const corps = { article: articleSaisi(), remplacer };
  if (A.dessin) {
    const parametres = { ...A.dessin.parametres };
    if (A.dessin.gabarit === "profil") parametres.points = A.profilPoints || parametres.points;
    corps.dessin = { gabarit: A.dessin.gabarit, parametres };
  } else if (A.modele) corps.modele = { jeton: A.modele.jeton, rotation: A.modele.rotation };
  if (A.fabricantNouveau && A.fabricantNouveau.code === corps.article.fabricant) corps.fabricant = A.fabricantNouveau;
  return corps;
}

async function verifier() {
  try {
    const r = await A.api(`/profils/${A.profil}/atelier/valider`, { method: "POST", body: corpsEnvoi() });
    A.constats = r;
  } catch (e) { A.constats = { erreurs: [e.message], avertissements: [] }; }
  afficherConstats();
}

async function enregistrer(remplacer = false) {
  if (!A.ecriture || !A.info?.ecriture_profil) return;
  // La fiche se relit du serveur après l'écriture (plusieurs allers-retours : écriture, bibliothèque rechargée, liste,
  // fiche). Ce qui est saisi entre-temps modifie encore ces objets-ci : l'empreinte prise à l'envoi dira s'il faut
  // les garder plutôt que la fiche relue (avant, un nom de fonction renommé pendant ce temps était perdu).
  const saisie = etatSaisie();
  const envoyee = empreinteSaisie(saisie);
  let r;
  try {
    r = await A.api(`/profils/${A.profil}/atelier/articles`, { method: "POST", body: corpsEnvoi(remplacer) });
  } catch (e) {
    if (e.statut === 409 && e.existe && !remplacer) {
      // Article d'un autre fichier : la confirmation écrit une surcharge dans atelier.yaml (le message le dit).
      if (await A.confirmer(e.message, ta(A.enregistrement === "surcharge" ? "surcharger" : "remplacer"))) return enregistrer(true);
      return;
    }
    A.constats = { erreurs: [e.message], avertissements: [] };
    afficherConstats();
    A.message(e.message, true);
    return;
  }
  const ecrit = ta(r.action === "surcharge" ? "ecrit_surcharge" : "ecrit", { c: r.cle, f: r.fichier });
  A.message(ecrit);
  A.constats = { valide: true, erreurs: [], avertissements: (r.constats || []).filter((c) => c.objet === r.cle || String(c.texte || "").includes(r.cle)).map((c) => c.texte || c.message) };
  A.fabricantNouveau = null;
  A.info = await A.api(`/profils/${A.profil}/atelier`);
  await chercher($a("#at-chercher").value);
  const garder = { dessin: A.dessin, profil: A.profilPoints };
  // saisie locale relevée juste avant que la fiche relue la remplace (un champ peut aussi remplacer un objet entier)
  let locale = null;
  await ouvrirFiche(r.cle, { avantChargement: () => { locale = etatSaisie(); } });
  if (!A.dessin && garder.dessin) A.dessin = garder.dessin;
  const { etat, gardee } = saisieApresEnregistrement(envoyee, locale || etatSaisie(), etatSaisie());  if (gardee) {
    A.article = etat.article;
    A.rac = etat.rac;
    A.dessin = etat.dessin;
    A.profilPoints = etat.profil;
    A.manuel = etat.manuel;
    afficherOnglet();
    dessinerAnnotations();
    if (A.dessin) apercu();
  }
  A.constats = { valide: true, erreurs: [], avertissements: gardee ? [ta("saisie_gardee")] : [], ecrit };
  afficherConstats();
}

/** Saisie de la fiche ouverte : les objets mêmes que modifient les champs (pas une copie). */
function etatSaisie() {
  return { article: A.article, rac: A.rac, dessin: A.dessin, profil: A.profilPoints, manuel: A.manuel };
}

function afficherConstats() {
  const z = $a("#at-constats");
  if (!z) return;
  z.replaceChildren();
  const c = A.constats;
  if (!c) return;
  if (c.ecrit) z.append(h("p", { class: "at-ok", texte: c.ecrit }));
  else if (c.valide && !c.erreurs?.length) z.append(h("p", { class: "at-ok", texte: ta("valide") }));
  if (c.erreurs?.length) z.append(h("p", { class: "at-erreur", texte: ta("erreurs", { n: c.erreurs.length }) }), h("ul", {}, ...c.erreurs.map((x) => h("li", { texte: x }))));
  if (c.avertissements?.length) z.append(h("p", { class: "at-alerte", texte: ta("avertissements", { n: c.avertissements.length }) }), h("ul", {}, ...c.avertissements.map((x) => h("li", { texte: x }))));
  if (c.yaml) z.append(h("details", {}, h("summary", { texte: ta("yaml") }), h("pre", { class: "mono", texte: c.yaml })));
}

// --- Vue 3D ---------------------------------------------------------------------------------------------------

async function initialiser3d() {
  if (A.rendu !== undefined) { redimensionner(); return; }
  const hote = $a("#at-toile");
  // WebGL d'abord (ombres, matériaux) ; sans lui (poste sans accélération, bureau à distance), le SVGRenderer de
  // three.js, comme la vue 3D de l'armoire : même scène, faces triées, sans ombres.
  let webgl = false;
  try { webgl = !!document.createElement("canvas").getContext("webgl2"); } catch { /* pas de WebGL */ }
  let r = null;
  if (webgl) {
    try {
      r = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
      r.setPixelRatio(window.devicePixelRatio || 1);
      r.shadowMap.enabled = true;
      r.shadowMap.type = THREE.PCFSoftShadowMap;
      r.outputColorSpace = THREE.SRGBColorSpace;
      r.toneMapping = THREE.ACESFilmicToneMapping;
      r.toneMappingExposure = 1.05;
    } catch { r = null; }
  }
  A.svg = !r;
  if (!r) {
    try {
      const { SVGRenderer } = await import("./vendor/SVGRenderer.js");
      r = new SVGRenderer();
      r.setQuality("high");
    } catch { A.rendu = null; hote.append(h("p", { class: "at-discret", texte: ta("sans_webgl") })); return; }
  }
  hote.append(r.domElement, h("div", { class: "at-etiquettes", id: "at-etiquettes" }));
  A.rendu = r;
  const sc = new THREE.Scene();
  sc.background = new THREE.Color(couleurTheme("--fond-3d", "#e9ecf0"));
  A.scene = sc;
  A.camera = new THREE.PerspectiveCamera(28, 1, 0.5, 50000);
  if (A.svg) sc.add(new THREE.AmbientLight("#ffffff", 0.5));
  else sc.add(new THREE.HemisphereLight("#ffffff", "#7c8592", 1.25));
  const soleil = new THREE.DirectionalLight("#ffffff", A.svg ? 0.75 : 2.1);
  if (!A.svg) {
    soleil.castShadow = true;
    soleil.shadow.mapSize.set(2048, 2048);
    soleil.shadow.bias = -0.0004;
  }
  sc.add(soleil, soleil.target);
  A.soleil = soleil;
  const contre = new THREE.DirectionalLight("#dfe8ff", A.svg ? 0.3 : 0.7);
  contre.position.set(-1, 0.4, -0.6);
  sc.add(contre);
  A.groupeModele = new THREE.Group();
  A.groupeDecor = new THREE.Group();
  A.groupeAnnot = new THREE.Group();
  sc.add(A.groupeModele, A.groupeDecor, A.groupeAnnot);
  A.vue = { cible: new THREE.Vector3(), theta: 0.72, phi: 0.38, distance: 300 };
  brancherSouris(r.domElement);
  new ResizeObserver(() => redimensionner()).observe(hote);
  redimensionner();
}

function redimensionner() {
  if (!A?.rendu) return;
  const hote = $a("#at-toile");
  const w = Math.max(hote.clientWidth, 50), hh = Math.max(hote.clientHeight, 50);
  A.taille = [w, hh];
  A.rendu.setSize(w, hh, false);
  A.rendu.domElement.style.width = "100%";
  A.rendu.domElement.style.height = "100%";
  A.camera.aspect = w / hh;
  A.camera.updateProjectionMatrix();
  rendre();
}

function rendre() {
  if (!A?.rendu) return;
  const v = A.vue;
  const c = A.camera;
  c.position.set(v.cible.x + v.distance * Math.cos(v.phi) * Math.sin(v.theta), v.cible.y + v.distance * Math.sin(v.phi),
                 v.cible.z + v.distance * Math.cos(v.phi) * Math.cos(v.theta));
  c.up.set(0, 1, 0);
  c.lookAt(v.cible);
  c.near = Math.max(0.1, v.distance / 200);
  c.far = v.distance * 50;
  c.updateProjectionMatrix();
  c.updateMatrixWorld();
  A.rendu.render(A.scene, c);
  // Étiquettes (cotes, marquages) : HTML posé sur la projection de leur point, net à toute échelle.
  const [w, hh] = A.taille || [1, 1];
  for (const e of A.etiquettes || []) {
    const p = e.pos.clone().project(c);
    const dehors = p.z > 1 || Math.abs(p.x) > 1.2 || Math.abs(p.y) > 1.2;
    e.el.hidden = dehors;
    if (!dehors) e.el.style.transform = `translate(${((p.x + 1) / 2) * w}px, ${((1 - p.y) / 2) * hh}px) translate(-50%, -50%)`;
  }
}

function dims() { return A.article?.dimensions || { largeur: 10, hauteur: 10, profondeur: 10 }; }

function vueNormalisee(v) {
  const angles = { face: [0, 0], dessus: [0, Math.PI / 2 - 0.0001], cote: [Math.PI / 2, 0], iso: [0.72, 0.38] }[v];
  if (angles) [A.vue.theta, A.vue.phi] = angles;
  ajuster();
}

function ajuster() {
  if (!A.rendu) return;
  const d = dims();
  const taille = Math.max(d.largeur, d.hauteur, d.profondeur);
  A.vue.cible.set(d.largeur / 2, d.hauteur / 2, -d.profondeur / 2);
  const allonge = Math.max(d.largeur, d.hauteur) > 8 * Math.min(d.largeur, d.hauteur) ? 0.75 : 1;
  A.vue.distance = (taille * 1.25 * allonge) / Math.tan(THREE.MathUtils.degToRad(A.camera.fov / 2)) / Math.min(1.4, A.camera.aspect > 1 ? 1.2 : A.camera.aspect + 0.2);
  rendre();
}

function brancherSouris(toile) {
  let glisse = null;
  toile.addEventListener("contextmenu", (ev) => ev.preventDefault());
  toile.addEventListener("pointerdown", (ev) => {
    toile.setPointerCapture(ev.pointerId);
    glisse = { x: ev.clientX, y: ev.clientY, x0: ev.clientX, y0: ev.clientY, pan: ev.button === 2 || ev.shiftKey, bouge: false };
  });
  toile.addEventListener("pointermove", (ev) => {
    if (!glisse) return;
    const dx = ev.clientX - glisse.x, dy = ev.clientY - glisse.y;
    glisse.x = ev.clientX; glisse.y = ev.clientY;
    if (Math.hypot(ev.clientX - glisse.x0, ev.clientY - glisse.y0) > 4) glisse.bouge = true;
    if (!glisse.bouge) return;
    const v = A.vue;
    if (glisse.pan) {
      const k = v.distance * 0.0016;
      const droite = new THREE.Vector3().setFromMatrixColumn(A.camera.matrixWorld, 0);
      const haut = new THREE.Vector3().setFromMatrixColumn(A.camera.matrixWorld, 1);
      v.cible.addScaledVector(droite, -dx * k).addScaledVector(haut, dy * k);
    } else {
      v.theta -= dx * 0.008;
      v.phi = Math.max(-1.55, Math.min(1.55, v.phi + dy * 0.008));
    }
    rendre();
  });
  toile.addEventListener("pointerup", (ev) => {
    const g = glisse;
    glisse = null;
    if (g && !g.bouge && ev.button === 0 && A.mode !== "orbite") placer(ev);
  });
  toile.addEventListener("wheel", (ev) => {
    ev.preventDefault();
    A.vue.distance *= Math.exp(ev.deltaY * 0.0012);
    rendre();
  }, { passive: false });
}

function rayon(ev) {
  const r = A.rendu.domElement.getBoundingClientRect();
  const ndc = new THREE.Vector2(((ev.clientX - r.left) / r.width) * 2 - 1, -((ev.clientY - r.top) / r.height) * 2 + 1);
  const ray = new THREE.Raycaster();
  ray.setFromCamera(ndc, A.camera);
  return ray;
}

function placer(ev) {
  const d = dims();
  const ray = rayon(ev);
  if (A.mode === "point") {
    const cibles = [];
    A.groupeModele.traverse((o) => { if (o.isMesh) cibles.push(o); });
    const hit = ray.intersectObjects(cibles, false)[0];
    let p = hit?.point;
    if (!p) {  // à côté du modèle : sur la face avant
      p = new THREE.Vector3();
      if (!ray.ray.intersectPlane(new THREE.Plane(new THREE.Vector3(0, 0, 1), 0), p)) return;
    }
    const m = A.pointCourant || prochainMarquage();
    const bornes = (v, max) => Math.max(0, Math.min(max, arr(v, SNAP)));
    A.rac[m] = { x: bornes(p.x, d.largeur), y: bornes(p.y, d.hauteur), z: bornes(-p.z, d.profondeur) };
    A.pointCourant = m;
    A.manuel.add("raccordements");
    A.message(ta("point_pose", { m, x: fmt(A.rac[m].x), y: fmt(A.rac[m].y), z: fmt(A.rac[m].z) }));
    // point suivant : le prochain marquage libre, pour enchaîner les clics
    A.pointCourant = prochainMarquage();
    if (A.onglet === "raccordement") afficherOnglet();
    dessinerAnnotations();
    afficherAideMode();
    return;
  }
  if (A.mode === "percage") {
    const z = A.apercu?.plan_montage ?? -d.profondeur;
    const p = new THREE.Vector3();
    if (!ray.ray.intersectPlane(new THREE.Plane(new THREE.Vector3(0, 0, 1), -z), p)) return;
    const u = { type: A.typeUsinage || "trou", x: arr(p.x, SNAP), y: arr(p.y, SNAP) };
    if (u.type === "taraudage") u.filetage = "M4";
    else if (u.type === "decoupe_rectangulaire") Object.assign(u, { largeur: 20, hauteur: 20 });
    else u.diametre = u.type === "decoupe_ronde" ? 22.3 : 4.5;
    A.article.percage.usinages.push(u);
    A.manuel.add("percage");
    A.message(ta("usinage_pose", { x: fmt(u.x), y: fmt(u.y) }));
    if (A.onglet === "percage") afficherOnglet();
    dessinerAnnotations();
  }
}

function choisirMode(m) {
  A.mode = m;
  for (const b of A.hote.querySelectorAll("[data-mode]")) b.setAttribute("aria-pressed", b.dataset.mode === m ? "true" : "false");
  if (m === "point" && !A.pointCourant) A.pointCourant = prochainMarquage();
  if (m === "percage") { A.vues.percages = true; vueNormalisee("face"); }
  if (m === "point" && A.onglet !== "raccordement") { A.onglet = "raccordement"; afficherOnglet(); }
  if (m === "percage" && A.onglet !== "percage") { A.onglet = "percage"; afficherOnglet(); }
  A.rendu && (A.rendu.domElement.style.cursor = m === "orbite" ? "grab" : "crosshair");
  opaciteModele(m === "percage" ? 0.35 : 1);
  afficherAideMode();
  dessinerAnnotations();
}

function afficherAideMode() {
  const p = $a("#at-aide-mode");
  if (!p) return;
  p.textContent = A.mode === "point" ? ta("aide_point", { m: A.pointCourant || "" })
    : A.mode === "percage" ? ta("aide_percage", { u: ta(`u_${A.typeUsinage || "trou"}`) }) : ta("aide_orbite");
}

function basculer(v, bouton) {
  A.vues[v] = !A.vues[v];
  bouton.setAttribute("aria-pressed", A.vues[v] ? "true" : "false");
  dessinerAnnotations();
}

function opaciteModele(o) {
  A.groupeModele?.traverse((x) => {
    if (!x.isMesh || !x.material) return;
    x.material.transparent = o < 1;
    x.material.opacity = o;
    x.material.depthWrite = o >= 1;
  });
  rendre();
}

function viderGroupe(g) {
  for (const o of [...g.children]) {
    g.remove(o);
    o.traverse((x) => { x.geometry?.dispose?.(); if (x.material) [x.material].flat().forEach((m) => { m.map?.dispose?.(); m.dispose?.(); }); });
  }
}

/** Modèle glb (ArrayBuffer) dans le repère de l'article (mm) : un aperçu du serveur est en mètres, déjà posé ; un
 *  fichier importé est tourné puis ramené au coin bas gauche avant (le défaut de `origine`). */
async function chargerGlb(octets, format, genre) {
  if (!A.rendu) return;
  const gen = (A.genModele = (A.genModele || 0) + 1);
  let objet;
  try {
    if (format === "stl") {
      const { STLLoader } = await import("./vendor/STLLoader.js");
      objet = new THREE.Mesh(new STLLoader().parse(octets), new THREE.MeshStandardMaterial({ color: "#b9bec5", roughness: 0.55 }));
    } else {
      const { GLTFLoader } = await import("./vendor/GLTFLoader.js");
      objet = (await new GLTFLoader().parseAsync(octets.slice(0), "")).scene;
    }
  } catch (e) { A.message(e.message, true); return; }
  if (gen !== A.genModele) return;
  const conteneur = new THREE.Group();
  if (genre === "importe") {
    if (format !== "stl") objet.scale.setScalar(A.modele?.unite === "mm" ? 1 : 1000);
    const r = A.modele.rotation || [0, 0, 0];
    const pivot = new THREE.Group();
    pivot.add(objet);
    // Autour de x, puis y, puis z (axes fixes), comme `rotation_xyz` du serveur : ordre « ZYX » de three.js.
    pivot.rotation.set(THREE.MathUtils.degToRad(r[0]), THREE.MathUtils.degToRad(r[1]), THREE.MathUtils.degToRad(r[2]), "ZYX");
    pivot.updateMatrixWorld(true);
    const b = new THREE.Box3().setFromObject(pivot);
    pivot.position.set(-b.min.x, -b.min.y, -b.max.z);
    conteneur.add(pivot);
    if (!A.modele.mesure) {  // sans mesure du serveur : la boîte du modèle affiché
      const taille = b.getSize(new THREE.Vector3());
      A.article.dimensions = { largeur: arr(taille.x), hauteur: arr(taille.y), profondeur: arr(taille.z) };
      if (A.onglet === "forme" || A.onglet === "article") afficherOnglet();
    }
  } else if (genre === "existant") {
    conteneur.add(objet);
  } else {
    objet.scale.setScalar(1000);
    conteneur.add(objet);
  }
  poserModele(conteneur);
}

async function chargerModeleUrl(m) {
  try {
    const r = await fetch(m.url, { credentials: "same-origin" });
    if (!r.ok) throw new Error(`${m.url} : ${r.status}`);
    const octets = await r.arrayBuffer();
    let objet;
    if (m.format === "stl") {
      const { STLLoader } = await import("./vendor/STLLoader.js");
      objet = new THREE.Mesh(new STLLoader().parse(octets), new THREE.MeshStandardMaterial({ color: "#b9bec5", roughness: 0.55 }));
    } else {
      const { GLTFLoader } = await import("./vendor/GLTFLoader.js");
      objet = (await new GLTFLoader().parseAsync(octets, "")).scene;
    }
    const g = new THREE.Group();
    if (m.matrice) { objet.matrixAutoUpdate = false; const p = new THREE.Group(); p.matrixAutoUpdate = false; p.matrix.fromArray(m.matrice); p.add(objet); g.add(p); }
    else g.add(objet);
    poserModele(g);
  } catch (e) { A.message(e.message, true); poserBoite(); }
}

function poserBoite() {
  if (!A.rendu) return;
  const d = dims();
  const m = new THREE.Mesh(new THREE.BoxGeometry(d.largeur, d.hauteur, d.profondeur),
                           new THREE.MeshStandardMaterial({ color: "#a8b3c2", roughness: 0.6, transparent: true, opacity: 0.85 }));
  m.position.set(d.largeur / 2, d.hauteur / 2, -d.profondeur / 2);
  const g = new THREE.Group();
  g.add(m);
  poserModele(g);
}

function poserModele(conteneur) {
  viderGroupe(A.groupeModele);
  conteneur.traverse((o) => {
    if (!o.isMesh) return;
    o.castShadow = true;
    o.receiveShadow = true;
    if (o.material) {
      o.material = o.material.clone();
      o.material.side = THREE.FrontSide;
      if (o.material.metalness > 0.3) o.material.envMapIntensity = 1;
    }
    // Arêtes vives (vue CAO) : seulement celles des angles marqués
    const aretes = new THREE.LineSegments(new THREE.EdgesGeometry(o.geometry, 28),
                                          new THREE.LineBasicMaterial({ color: "#1c2128", transparent: true, opacity: 0.32 }));
    o.add(aretes);
  });
  A.groupeModele.add(conteneur);
  const premier = !A.dejaAjuste;
  A.dejaAjuste = true;
  dessinerAnnotations();
  if (premier || A.dimsAvant !== JSON.stringify(dims())) ajuster();
  A.dimsAvant = JSON.stringify(dims());
  opaciteModele(A.mode === "percage" ? 0.35 : 1);
}

/** Étiquette HTML d'un point de la scène (cote, marquage), posée par rendre(). */
function etiquette(texte, pos, classe = "") {
  const el = h("span", { class: `at-etiquette ${classe}`, texte });
  $a("#at-etiquettes")?.append(el);
  const e = { el, pos: new THREE.Vector3(...pos) };
  A.etiquettes.push(e);
  return e;
}

function ligne(points, couleur, opacite = 1, tirets = false) {
  const g = new THREE.BufferGeometry().setFromPoints(points.map((p) => new THREE.Vector3(...p)));
  const m = tirets ? new THREE.LineDashedMaterial({ color: couleur, dashSize: 2, gapSize: 1.4, transparent: opacite < 1, opacity: opacite })
    : new THREE.LineBasicMaterial({ color: couleur, transparent: opacite < 1, opacity: opacite, depthTest: true });
  const l = new THREE.Line(g, m);
  if (tirets) l.computeLineDistances();
  return l;
}

/** Cotes, points de raccordement, perçages, rail DIN et plaque fantômes. */
function dessinerAnnotations() {
  if (!A?.rendu || !A.article) return;
  viderGroupe(A.groupeAnnot);
  viderGroupe(A.groupeDecor);
  A.etiquettes = [];
  $a("#at-etiquettes")?.replaceChildren();
  const d = dims();
  const L = d.largeur, H = d.hauteur, P = d.profondeur;
  const taille = Math.max(L, H, P);
  const sombre = document.documentElement.dataset.theme === "sombre"
    || (!document.documentElement.dataset.theme && window.matchMedia?.("(prefers-color-scheme: dark)").matches);
  const encre = sombre ? "#d5dbe3" : "#38414c";
  const fixation = A.article.fixation;
  const couche = !!A.apercu?.profil_couche && !!A.dessin;
  // Plaque (ou porte) fantôme qui reçoit l'ombre
  const surRail = (fixation === "rail_din_35" || fixation === "rail_din_15") && !couche;
  const zPlaque = fixation === "porte" ? (A.apercu?.plan_montage ?? -2) : -P - (surRail ? (fixation === "rail_din_15" ? 5.5 : 7.5) : 0);
  const marge = Math.max(taille * 0.6, 40);
  const plaque = new THREE.Mesh(new THREE.PlaneGeometry(L + 2 * marge, H + 2 * marge), A.svg ? new THREE.MeshBasicMaterial({ color: encre, transparent: true, opacity: 0.07 }) : new THREE.ShadowMaterial({ opacity: sombre ? 0.45 : 0.22 }));
  plaque.position.set(L / 2, H / 2, zPlaque - 0.05);
  plaque.receiveShadow = true;
  A.groupeDecor.add(plaque);
  const bordPlaque = ligne([[-marge, -marge, zPlaque], [L + marge, -marge, zPlaque], [L + marge, H + marge, zPlaque], [-marge, H + marge, zPlaque], [-marge, -marge, zPlaque]], encre, 0.18);
  A.groupeDecor.add(bordPlaque);
  // Lumière cadrée sur l'article (ombre propre)
  const s = A.soleil;
  s.position.set(L / 2 + taille * 1.2, H / 2 + taille * 1.8, taille * 2.2);
  s.target.position.set(L / 2, H / 2, -P / 2);
  const cam = s.shadow.camera;
  cam.left = -taille * 1.5; cam.right = taille * 1.5; cam.top = taille * 1.5; cam.bottom = -taille * 1.5; cam.near = 0.1; cam.far = taille * 8;
  cam.updateProjectionMatrix();
  // Rail DIN fantôme (profil chapeau, translucide) derrière un appareil sur rail
  if (A.vues.rail && surRail) {
    const yr = A.apercu?.rail ?? (A.modele && !A.dessin ? A.modele.proposition?.axe : null) ?? H / 2;
    const [w, pr] = fixation === "rail_din_15" ? [15, 5.5] : [35, 7.5];
    const aile = w > 20 ? 5 : 2.5, e = 1;
    const mat = new THREE.MeshStandardMaterial({ color: "#a9b0b8", metalness: 0.6, roughness: 0.35, transparent: true, opacity: 0.55 });
    const long = L + Math.max(60, taille * 0.8);
    const x0 = L / 2 - long / 2;
    const zp = -P - pr;
    const boite = (y0, y1, z0, z1) => { const m = new THREE.Mesh(new THREE.BoxGeometry(long, y1 - y0, z1 - z0), mat); m.position.set(x0 + long / 2, yr - w / 2 + (y0 + y1) / 2, (z0 + z1) / 2); m.receiveShadow = true; return m; };
    A.groupeDecor.add(boite(aile, w - aile, zp, zp + e), boite(aile, aile + e, zp, -P), boite(w - aile - e, w - aile, zp, -P),
                      boite(0, aile + e, -P - e, -P), boite(w - aile - e, w, -P - e, -P));
  }
  // Cotes
  if (A.vues.cotes) {
    const o = Math.max(2.5, taille * 0.07);
    const coteL = [[0, -o, 0], [L, -o, 0]], coteH = [[-o, 0, 0], [-o, H, 0]], coteP = [[L + o, 0, 0], [L + o, 0, -P]];
    A.groupeAnnot.add(ligne([[0, 0, 0], [0, -o * 1.25, 0]], encre, 0.5), ligne([[L, 0, 0], [L, -o * 1.25, 0]], encre, 0.5),
      ligne(coteL, encre), ligne([[0, 0, 0], [-o * 1.25, 0, 0]], encre, 0.5), ligne([[0, H, 0], [-o * 1.25, H, 0]], encre, 0.5), ligne(coteH, encre),
      ligne([[L, 0, 0], [L + o * 1.25, 0, 0]], encre, 0.5), ligne([[L, 0, -P], [L + o * 1.25, 0, -P]], encre, 0.5), ligne(coteP, encre));
    for (const [pts, val] of [[coteL, L], [coteH, H], [coteP, P]]) {
      etiquette(`${fmt(val)} mm`, [(pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2, (pts[0][2] + pts[1][2]) / 2], "cote");
    }
    // flèches (petits cônes)
    const fleche = (p, dir) => {
      const c = new THREE.Mesh(new THREE.ConeGeometry(o * 0.12, o * 0.4, 12), new THREE.MeshBasicMaterial({ color: encre }));
      c.position.set(...p);
      c.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), new THREE.Vector3(...dir).normalize());
      c.translateY(-o * 0.2);
      A.groupeAnnot.add(c);
    };
    fleche(coteL[0], [-1, 0, 0]); fleche(coteL[1], [1, 0, 0]); fleche(coteH[0], [0, -1, 0]); fleche(coteH[1], [0, 1, 0]);
    fleche(coteP[0], [0, 0, 1]); fleche(coteP[1], [0, 0, -1]);
  }
  // Points de raccordement
  if (A.vues.points) {
    const r = Math.max(0.55, taille * 0.012);
    for (const [m, p] of Object.entries(A.rac)) {
      const choisi = m === A.pointCourant;
      const boule = new THREE.Mesh(new THREE.SphereGeometry(choisi ? r * 1.35 : r, 20, 14),
                                   new THREE.MeshBasicMaterial({ color: choisi ? COULEUR_POINT_CHOISI : COULEUR_POINT, depthTest: false, transparent: true, opacity: 0.95 }));
      boule.renderOrder = 9;
      boule.position.set(p.x, p.y, -p.z);
      A.groupeAnnot.add(boule);
      const dy = p.y >= H - 0.01 ? 1 : p.y <= 0.01 ? -1 : 0;
      etiquette(m, [p.x, p.y + dy * r * 3.2, -p.z + (dy ? 0 : r * 3)], choisi ? "point choisi" : "point");
    }
  }
  // Perçages : dans le plan de montage (plaque ou porte), en rouge
  if (A.vues.percages) {
    const z = (A.apercu?.plan_montage ?? (fixation === "porte" ? -2 : -P)) - 0.2;
    for (const u of A.article.percage?.usinages || []) {
      const xs = [u.x];
      if (u.pas && L > 0) {  // profilé : répété le long de la barre
        const debut = u.bout || 0, fin = L - (u.bout || 0);
        const n = Math.max(1, Math.ceil((fin - debut) / u.pas));
        xs.length = 0;
        for (let k = 0; k <= n; k++) xs.push(debut + (fin - debut) * k / n);
      }
      for (const x of xs) {
        if (u.type === "decoupe_rectangulaire") {
          const w = u.largeur || 10, hh = u.hauteur || 10;
          A.groupeAnnot.add(ligne([[x - w / 2, u.y - hh / 2, z], [x + w / 2, u.y - hh / 2, z], [x + w / 2, u.y + hh / 2, z], [x - w / 2, u.y + hh / 2, z], [x - w / 2, u.y - hh / 2, z]], COULEUR_PERCAGE));
        } else {
          const dia = u.type === "taraudage" ? (parseFloat(String(u.filetage || "M4").slice(1)) || 4) : (u.diametre || 5);
          const pts = [];
          for (let k = 0; k <= 40; k++) pts.push([x + (dia / 2) * Math.cos(k * Math.PI / 20), u.y + (dia / 2) * Math.sin(k * Math.PI / 20), z]);
          A.groupeAnnot.add(ligne(pts, COULEUR_PERCAGE));
          const c = Math.max(dia * 0.7, 1.5);
          A.groupeAnnot.add(ligne([[x - c, u.y, z], [x + c, u.y, z]], COULEUR_PERCAGE, 0.6), ligne([[x, u.y - c, z], [x, u.y + c, z]], COULEUR_PERCAGE, 0.6));
        }
      }
    }
  }
  rendre();
}

// --- Profil dessiné (2D) ---------------------------------------------------------------------------------------

const NS = "http://www.w3.org/2000/svg";
function s(tag, attrs = {}, ...enfants) {
  const el = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) if (v !== null && v !== undefined) el.setAttribute(k, v);
  for (const e of enfants) if (e) el.append(e instanceof Node ? e : document.createTextNode(String(e)));
  return el;
}

function pointsProfil() {
  return A.profilPoints || A.dessin?.parametres?.points || null;
}

function actionProfil(x) {
  const pts = pointsProfil() || [];
  const H = pts.length ? Math.max(...pts.map((p) => p[1])) : 85;
  const P = pts.length ? Math.max(...pts.map((p) => p[0])) : 69;
  if (x === "din") A.profilPoints = null;  // le serveur reprend le profil DIN 43880
  if (x === "rectangle") A.profilPoints = [[0, 0], [P, 0], [P, H], [0, H]];
  if (x === "nouveau") { A.profilDessin = []; dessinerProfil(); $a("#at-profil-aide").textContent = ta("profil_dessin"); return; }
  if (x === "miroir") {  // la moitié haute reportée en bas, par rapport au milieu
    const yc = H / 2;
    const haut = pts.filter((p) => p[1] >= yc - 1e-6);
    if (haut.length >= 2) {
      const ordre = [...haut].sort((a, b) => (a[0] - b[0]) || (a[1] - b[1]));
      const bas = ordre.map((p) => [p[0], arr(2 * yc - p[1])]).reverse();
      A.profilPoints = [...ordre.filter((p) => p[1] > yc + 1e-6).sort((a, b) => b[0] - a[0] || b[1] - a[1]).reverse(), ...bas.filter((p) => p[1] < yc - 1e-6)];
      A.profilPoints = enveloppe(A.profilPoints);
    }
  }
  if (A.dessin) A.dessin.parametres.points = A.profilPoints;
  A.sommet = null;
  apercu();
  dessinerProfil();
}

/** Contour ordonné autour de son centre (pour la symétrie : sommets triés par angle). */
function enveloppe(pts) {
  const cx = pts.reduce((a, p) => a + p[0], 0) / pts.length, cy = pts.reduce((a, p) => a + p[1], 0) / pts.length;
  return [...pts].sort((a, b) => Math.atan2(a[1] - cy, a[0] - cx) - Math.atan2(b[1] - cy, b[0] - cx));
}

function dessinerProfil() {
  const hote = $a("#at-profil-svg");
  if (!hote || A.dessin?.gabarit !== "profil") return;
  const pts = A.profilDessin || pointsProfil() || [];
  const H = Math.max(10, ...pts.map((p) => p[1])), P = Math.max(10, ...pts.map((p) => p[0]));
  const m = Math.max(H, P) * 0.09 + 4;
  const vx = -m - 4, vy = -(H + m), vw = P + 2 * m + 4, vh = H + 2 * m;
  const svg = s("svg", { viewBox: `${vx} ${vy} ${vw} ${vh}`, class: "at-svg", role: "img", "aria-label": ta("profil_titre") });
  const span = Math.max(vw, vh);
  // Grille : 1 mm (fine), 5 mm, 10 mm (avec cotes)
  const g = s("g", { class: "at-grille-svg" });
  const pasFin = span > 260 ? 5 : 1;
  for (let x = Math.ceil(vx / pasFin) * pasFin; x <= vx + vw; x += pasFin) g.append(s("line", { x1: x, y1: vy, x2: x, y2: vy + vh, class: x % 10 === 0 ? "fort" : x % 5 === 0 ? "moyen" : "fin" }));
  for (let y = Math.ceil(vy / pasFin) * pasFin; y <= vy + vh; y += pasFin) g.append(s("line", { x1: vx, y1: y, x2: vx + vw, y2: y, class: y % 10 === 0 ? "fort" : y % 5 === 0 ? "moyen" : "fin" }));
  svg.append(g);
  const fs = span * 0.026;
  // axes : dos (rail) à gauche, face avant à droite
  svg.append(s("line", { x1: 0, y1: vy, x2: 0, y2: vy + vh, class: "axe" }), s("line", { x1: vx, y1: 0, x2: vx + vw, y2: 0, class: "axe" }));
  svg.append(s("text", { x: 1, y: vy + fs * 1.3, class: "at-svg-texte", "font-size": fs }, ta("profil_dos")));
  // rail DIN 35 fantôme au dos
  if ((A.dessin.parametres.fixation || "rail_din_35") === "rail_din_35") {
    const yc = H / 2;
    svg.append(s("path", { class: "rail", d: `M 0 ${-(yc - 12.5)} L -7.5 ${-(yc - 12.5)} L -7.5 ${-(yc + 12.5)} L 0 ${-(yc + 12.5)} M -1 ${-(yc - 17.5)} L -1 ${-(yc + 17.5)}` }));
  }
  if (pts.length) {
    const d = pts.map((p, i) => `${i ? "L" : "M"} ${p[0]} ${-p[1]}`).join(" ") + (A.profilDessin ? "" : " Z");
    svg.append(s("path", { d, class: A.profilDessin ? "contour ouvert" : "contour" }));
  }
  if (!A.profilDessin && pts.length >= 3) {
    // côtés cliquables (ajout d'un sommet) et cotes de chaque côté
    pts.forEach((p, i) => {
      const q = pts[(i + 1) % pts.length];
      const cote = s("line", { x1: p[0], y1: -p[1], x2: q[0], y2: -q[1], class: "cote-cible" });
      cote.addEventListener("pointerdown", (ev) => { ev.stopPropagation(); insererSommet(i + 1, ev, svg); });
      svg.append(cote);
      const lg = Math.hypot(q[0] - p[0], q[1] - p[1]);
      if (lg >= Math.max(2.5, span * 0.03)) {
        const mx = (p[0] + q[0]) / 2, my = -(p[1] + q[1]) / 2;
        const nx = (q[1] - p[1]) / lg, ny = (q[0] - p[0]) / lg;  // extérieur (sens trigonométrique, y inversé)
        svg.append(s("text", { x: mx + nx * fs * 0.9, y: my + ny * fs * 0.9 + fs * 0.35, class: "at-svg-cote", "font-size": fs * 0.85, "text-anchor": "middle" }, fmt(lg)));
      }
    });
    // cotes hors tout
    svg.append(s("text", { x: P / 2, y: m * 0.75, class: "at-svg-texte", "font-size": fs, "text-anchor": "middle" }, `${ta("profil_d")} ${fmt(P)} mm`),
               s("text", { x: P + m * 0.55, y: -H / 2, class: "at-svg-texte", "font-size": fs, "text-anchor": "middle", transform: `rotate(-90 ${P + m * 0.55} ${-H / 2})` }, `${ta("profil_y")} ${fmt(H)} mm`));
  }
  const r = span * 0.011;
  pts.forEach((p, i) => {
    const c = s("circle", { cx: p[0], cy: -p[1], r: i === A.sommet ? r * 1.5 : r, class: i === A.sommet ? "sommet choisi" : "sommet", tabindex: "0" });
    c.addEventListener("pointerdown", (ev) => { ev.stopPropagation(); if (A.profilDessin) { if (i === 0 && pts.length >= 3) fermerDessin(); return; } A.sommet = i; glisserSommet(); });
    c.addEventListener("dblclick", (ev) => { ev.stopPropagation(); supprimerSommet(i); });
    svg.append(c);
  });
  svg.addEventListener("pointermove", (ev) => {
    const q = versMm(ev, svg);
    $a("#at-profil-coord").textContent = `${ta("profil_d")} ${fmt(q[0])} · ${ta("profil_y")} ${fmt(q[1])} mm`;
  });
  svg.addEventListener("pointerdown", (ev) => {
    if (!A.profilDessin) { A.sommet = null; dessinerProfil(); return; }
    const q = versMm(ev, svg);
    A.profilDessin.push(q);
    dessinerProfil();
  });
  hote.replaceChildren(svg);
  if (!A.profilDessin) $a("#at-profil-aide").textContent = ta("profil_aide");
  const sm = $a("#at-profil-sommet");
  sm.replaceChildren();
  if (A.sommet !== null && A.sommet !== undefined && pts[A.sommet]) {
    const p = pts[A.sommet];
    sm.append(h("span", { texte: ta("profil_sommet", { n: A.sommet + 1 }) }),
      saisie(p[0], (v) => { if (nombre(v) !== null) { p[0] = nombre(v); profilChange(false); } }, { size: 5, class: "mono", "aria-label": ta("profil_d") }),
      saisie(p[1], (v) => { if (nombre(v) !== null) { p[1] = nombre(v); profilChange(false); } }, { size: 5, class: "mono", "aria-label": ta("profil_y") }));
  }
}

function versMm(ev, svg) {
  const pt = svg.createSVGPoint();
  pt.x = ev.clientX; pt.y = ev.clientY;
  const q = pt.matrixTransform(svg.getScreenCTM().inverse());
  const pas = ev.altKey ? 0.1 : SNAP;
  return [arr(Math.max(0, q.x), pas), arr(Math.max(0, -q.y), pas)];
}

function glisserSommet() {
  // Écoute sur la fenêtre : le dessin 2D peut être refait pendant le glissé (son <svg> change).
  const pts = A.profilPoints = (pointsProfil() || []).map((p) => [...p]);
  const i = A.sommet;
  let bouge = false;
  const bouger = (e) => { bouge = true; pts[i] = versMm(e, $a("#at-profil-svg svg")); profilChange(true); };
  const fin = () => { window.removeEventListener("pointermove", bouger); window.removeEventListener("pointerup", fin); if (bouge) profilChange(false); else dessinerProfil(); };
  window.addEventListener("pointermove", bouger);
  window.addEventListener("pointerup", fin);
  $a("#at-profil-svg svg")?.querySelectorAll(".sommet").forEach((c, k) => c.classList.toggle("choisi", k === i));
}

function insererSommet(i, ev, svg) {
  const pts = A.profilPoints = (pointsProfil() || []).map((p) => [...p]);
  pts.splice(i, 0, versMm(ev, svg));
  A.sommet = i;
  dessinerProfil();
  glisserSommet();
}

function supprimerSommet(i) {
  const pts = (pointsProfil() || []).map((p) => [...p]);
  if (pts.length <= 3) return;
  pts.splice(i, 1);
  A.profilPoints = pts;
  A.sommet = null;
  profilChange(false);
}

function fermerDessin() {
  if ((A.profilDessin || []).length >= 3) A.profilPoints = A.profilDessin;
  A.profilDessin = null;
  profilChange(false);
}

let minuteurProfil = null;
function profilChange(enCours) {
  if (A.dessin) A.dessin.parametres.points = A.profilPoints;
  if (enCours) {  // pendant le glissé : le dessin 2D tout de suite, l'aperçu 3D un peu après
    const svg = $a("#at-profil-svg svg");
    const contour = svg?.querySelector(".contour");
    if (contour) contour.setAttribute("d", A.profilPoints.map((p, i) => `${i ? "L" : "M"} ${p[0]} ${-p[1]}`).join(" ") + " Z");
    const c = svg?.querySelectorAll(".sommet")[A.sommet];
    if (c) { c.setAttribute("cx", A.profilPoints[A.sommet][0]); c.setAttribute("cy", -A.profilPoints[A.sommet][1]); }
    clearTimeout(minuteurProfil);
    minuteurProfil = setTimeout(apercu, 60);
    return;
  }
  dessinerProfil();
  apercu();
}

function clavierProfil(ev) {
  if (A.dessin?.gabarit !== "profil" || ev.target.closest?.("input, textarea, select")) return;
  if (A.profilDessin && ev.key === "Enter") { ev.preventDefault(); fermerDessin(); return; }
  const i = A.sommet;
  const pts = pointsProfil();
  if (i === null || i === undefined || !pts?.[i]) return;
  const pas = ev.altKey ? 0.1 : SNAP;
  const dep = { ArrowLeft: [-pas, 0], ArrowRight: [pas, 0], ArrowUp: [0, pas], ArrowDown: [0, -pas] }[ev.key];
  if (dep) {
    ev.preventDefault();
    A.profilPoints = pts.map((p) => [...p]);
    A.profilPoints[i] = [arr(Math.max(0, pts[i][0] + dep[0])), arr(Math.max(0, pts[i][1] + dep[1]))];
    profilChange(false);
  } else if (ev.key === "Delete" || ev.key === "Backspace") { ev.preventDefault(); supprimerSommet(i); }
}

export const _essai = { TEXTES, DESIGNATIONS };
