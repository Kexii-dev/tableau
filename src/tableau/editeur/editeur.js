// Éditeur de pages de tableau (modèle v0.2, calqué sur EPLAN). Le rendu vient du serveur (même SVG
// que l'impression) ; l'éditeur ajoute les interactions et appelle l'API. Rien n'est chargé de l'extérieur : la
// visionneuse 3D (Pro Panel) embarque three.js (MIT) dans vendor/, chargé seulement à son ouverture.
// Pas de fil tracé à la main : les liaisons naissent de l'autoconnecting entre points alignés et
// face à face ; on pose des symboles de liaison (angle, T), des interruptions et des points de définition.
// Une fonction sans symbole se pose en boîte noire (outil B) : un rectangle portant des points de
// connexion d'appareil, reliés par autoconnecting comme les ports d'un symbole.
// Panneau « Macros » : une macro de fenêtre (variante, jeu de valeurs) s'insère d'un clic sur la page ;
// une macro de page crée ses pages. Les variables sans valeur sont demandées.
// Câbles (outil W) : deux clics tracent la définition de câble du câble choisi en travers des liaisons ;
// le panneau du câble montre ses conducteurs (rôle N, PE…, brochage d'un câble confectionné et ses fiches) et
// leurs connexions (affectation automatique dans l'ordre réglé, source ou trait, ou à la main) ; « Blindage » arme
// l'outil de blindage : deux clics dessinent le symbole de blindage, point de blindage au second bout.
// Bord de macro (outil K, Makrokasten d'EPLAN) : deux clics tracent le bord, un troisième pose le point
// d'insertion, puis le nom et la variante de la macro ; sélectionné, E modifie nom et variante, Entrée crée la
// macro (YAML à enregistrer dans la bibliothèque du profil). Entrée sur une boîte noire : sa macro de boîte
// noire. Un texte ou un dessin posé dans une boîte noire lui appartient (il la suit).
// Fiches : l'éditeur de fiche liste les broches (mâle, femelle, paire) avec leurs côtés extérieur
// (mâle) et intérieur (femelle) ; « + broches » ajoute des broches numérotées à la suite.
// Automates : la liste des entrées-sorties d'une carte (« E/S ») montre la structure de l'automate (station,
// châssis, emplacement) et ses points de connexion automate ; adresse, mnémonique et texte de fonction s'y
// saisissent, et pour un point de bus le nom du bus et l'adresse de station ; « Adresser » attribue les
// adresses depuis l'adresse de départ. Sur la page, E sur un point d'une boîte d'automate saisit son adresse
// et son mnémonique.
// Implantation (page de type implantation, à l'échelle) : le navigateur d'implantation liste les appareils du
// lieu de montage, placés (✓) ou non ; un clic sur un appareil non placé puis sur la page le place aux
// dimensions de son article (accroché au rail sous le pointeur ; un bornier pose ses bornes à la suite).
// Outils Plaque, Rail, Goulotte ; R : rail ou goulotte vertical ; D sur un objet sélectionné : sa longueur
// ou sa taille. Positions en mm réels (l'éditeur convertit par l'échelle de la page).
// Vue 3D (Pro Panel, étape 1) : « Vue 3D » du navigateur d'implantation montre l'armoire du lieu de montage en 3D,
// tirée de l'implantation (visionneuse3d.js) ; un objet cliqué en 3D est surligné dans le navigateur d'implantation, et
// inversement ; porte ouverte ou fermée ; collisions 3D listées et marquées en rouge ; export glTF (.glb) et STEP
// (.step, AP214, boîtes nommées par repère) ; modèles 3D d'article affichés à la place des pavés (Pro Panel, étape 4).
// Navigateurs (comme ceux d'EPLAN) : « Navigateur de câbles » (câbles du projet, bouts, longueur,
// conducteurs libres), « Navigateur de fiches » (broches, broches non placées), « Navigateur de bus » (topologie de
// bus : ports, maître, ordre des stations, liaisons et câbles de bus) et « Navigateur des
// potentiels » (bornes du potentiel) ; un clic sur une page saute à cette page, un clic sur le repère
// ouvre la fenêtre du câble, de la fiche ou de la carte. Chaque navigateur ne demande ses données qu'une fois ouvert.
// Vue liste des navigateurs (comme EPLAN) : appareils, implantation, câbles, fiches, potentiels et bornier se montrent en
// tableau, colonnes choisies parmi les propriétés disponibles, tri par un clic sur l'en-tête, filtre texte ; réglages
// retenus par utilisateur et par navigateur. Sélection multiple (Ctrl, Maj) : « Modifier… » écrit une valeur commune
// sur les appareils ou les câbles choisis (libellé, structure, propriété libre, longueur, article : tout ou rien),
// « Numéroter » numérote les repères de la sélection. Glisser-déposer : une fonction non placée (ou une ligne
// d'appareil) se glisse du navigateur d'appareils sur la page, un appareil du navigateur d'implantation sur la page
// d'implantation.
// « Numéroter les repères » (Betriebsmittel nummerieren) montre d'abord l'aperçu des changements, puis
// les applique ; les repères posés à la main sont conservés, selon le standard.
// Révisions : le panneau « Révisions » liste les révisions du projet (vérifié et validé compris : « Vérifier la
// révision », « Valider la révision » sur la dernière figée), la **révision de la page** affichée (indice propre à
// la page, prochain indice si elle a changé, historique ; « Vérifier la page », « Valider la page »), affiche ou
// masque les **nuages de
// révision** (bouton « Nuages » de la barre : les zones modifiées depuis la dernière révision figée, dessinées
// par le serveur dans le SVG comme dans le PDF) et **compare** deux états (deux révisions figées, ou l'une
// d'elles et l'état courant) dans une fenêtre : ajouté, modifié, supprimé, objet par objet.
// Types de page (comme EPLAN) : une page unifilaire ne propose que les symboles unifilaires (un trait pour
// tous les pôles) ; D sur une représentation unifilaire saisit son nombre de conducteurs. Une page de garde
// porte son formulaire, pas de schéma. Le dessin libre (outils Ligne G, Rectangle U, Cercle C, Polyligne Y,
// Texte T) se pose sur toute page ; D sur un dessin saisit style et épaisseur du trait.
// Vues d'ensemble et renvois de paires (comme EPLAN) : sur une page de vue d'ensemble, l'outil Boîte noire pose la
// vue d'ensemble de l'appareil (les points de toutes ses fonctions, renvois vers le multipolaire) ; V sur un symbole
// ou une boîte noire bascule entre représentation principale et renvoi de paire (dessiné, sans connexion). La
// fenêtre de la fiche apparie une fiche mâle à une fiche femelle d'un autre repère (« Apparier… »).

import { PAS_ANGLE, PAS_TENSION, borner as bornerCourbe, construire as construireCourbe, collisions as collisionsCourbe, echantillonner,
  points as pointsCourbe, sensEffectif } from "./courbe_trace.js";
import { PROFIL_DEFAUT, RAYON_AIMANT, aimanter, armoireSous, ecarts as ecartsAimant, empietements, longueurLibre, positionCentree,
  profilPrecedent, tournerDegagements, zoneDegagement } from "./aimant_implantation.js";
import { RAYON_AIMANT_SCHEMA, aimanter as aimanterSchema, placer as placerPoints, reperes as reperesSchema } from "./aimant_schema.js";
import { compilerRecherche } from "./recherche_insertion.js";

const T = {
  fr: {
    nouvelle_page: "+ Page", supprimer_page: "Supprimer la page", selection: "Sélection", angle: "Angle", t: "T",
    interruption: "Interruption", potentiel: "Déf. potentiel", definition_liaison: "Déf. liaison", texte: "Texte",
    supprimer: "Supprimer", ajuster: "Ajuster", appareils: "Appareils", controles: "Contrôles", potentiels: "Potentiels",
    lecture_seule: "lecture seule", ecriture: "écriture", aucun_projet: "Aucun projet dans la base.",
    numero_page: "Numéro de la page :", nom_page: "Nom de la page :", structure_page: "Structure de la page (=A1+S01) :",
    confirmer_suppression_page: "Supprimer la page {p} et ce qui y est dessiné ? Les appareils restent dans le projet, non placés (Ctrl+Z la rend entière).",
    cle: "Clé de l'interruption (nom du potentiel ou de la liaison) :",
    pot_nom: "Nom du potentiel (vide = calculé) :", pot_tension: "Tension (+24VDC, 230VAC…) :", pot_nature: "Nature :",
    pot_role: "Rôle (L1, N, PE, plus, moins, signal…) :", dl_numero: "Numéro de liaison (W1…) :", dl_couleur: "Couleur :",
    dl_section: "Section (mm²) :", texte_objet: "Texte :", aucune_page: "Aucune page : créer une page.",
    aide_selection: "Clic : sélectionner · glisser : déplacer · Tab variante suivante (Maj+Tab précédente) · R tourner · M miroir · Suppr supprimer · PgUp/PgDn : pages",
    aide_placer: "Cliquer sur la page pour placer {f} · variante {v} (admises : {va}) · Tab variante suivante · R tourner · M miroir · Échap annule",
    aide_angle: "Cliquer pour poser un angle ({d}) · R tourner", aide_t: "Cliquer pour poser un T ({d}) · R tourner",
    aide_interruption: "Cliquer pour poser une interruption (liaison vers : {d}) · R tourner",
    aide_potentiel: "Cliquer sur une liaison pour y définir un potentiel",
    aide_definition_liaison: "Cliquer sur une liaison pour définir numéro, couleur, section",
    hors_liaison: "Un point de définition se pose sur une liaison : cliquer sur un trait de liaison",
    aide_texte: "Cliquer pour poser un texte", aide_supprimer: "Cliquer un objet pour le supprimer",
    ligne_liaison: "Ligne de liaison",
    aide_ligne_liaison: "Cliquer un point de connexion, puis l'autre : ils n'ont pas à être alignés (Verbindung zeichnen d'EPLAN)",
    aide_ligne_liaison_fin: "Cliquer ailleurs pour un coude, sur le second point de connexion pour finir (double-clic ou Entrée : finir ici) · Échap annule",
    double: "Double dérivation", selection_symboles: "Sélection de symboles", symbole: "Symbole ou macro de symbole", macro_symbole: "Macro de symbole {m}", aide_placer_macro: "Cliquer sur la page pour poser {f} avec la macro de symbole {m} · rotation {r}° · R tourner · Échap annule", rotation_macro: "rotation {r}° (R tourne)", autre_representation: "La macro {m} a aussi une représentation {r} (variante {v}). L'insérer, liée aux mêmes appareils ?", aide_autre_representation: "Aller sur une page {r} et cliquer pour poser la représentation liée", bornes_ecrasees: "désignations de borne écrasées : {l}", interruptions_ecrasees: "clés d'interruption écrasées : {l}", usage_bord: "Usage du bord", usage_definissant: "définissant (définit la variante)", usage_referencant: "référençant (macro définie ailleurs)", rotation_insertion: "Rotation",
    aide_selection_noeud: " · O (nœud) : ordre de câblage, cibles suivantes",
    aide_reperes_schema: "repères : pointillés vers les points alignés, verts s'ils se relieront ; accroché à l'alignement tout proche · Alt : sans aimant",
    aide_selection_schema: " · glisser un symbole : repères des points alignés (verts : se relieront), aimant (Alt : sans aimant)",
    ordre_noeud: "Ordre au nœud : {o}", ordre_lecture: "ordre de lecture",
    representation_noeud: "Représentation du nœud", representation_projet: "réglage du projet",
    representation_point: "point", representation_t: "T", representation_t_seulement: "Dérivation en T seulement",
    modifier_potentiel: "Modifier le potentiel", pot_type: "Type de potentiel (L1, N, PE, plus, moins…) :",
    pot_couleur: "Couleur :", pot_section: "Section (mm²) :",
    couleur_BK: "Noir", couleur_BN: "Brun", couleur_RD: "Rouge", couleur_OG: "Orange", couleur_YE: "Jaune",
    couleur_GN: "Vert", couleur_BU: "Bleu", couleur_VT: "Violet", couleur_GY: "Gris", couleur_WH: "Blanc",
    couleur_PK: "Rose", couleur_GNYE: "Vert-jaune",
    sans_symbole: "aucun symbole dans la bibliothèque", aucun: "aucun",
    schema_controle: "Schéma :", schema_standard: "du standard", traduire: "Traduire",
    traduction_faite: "{n} texte(s) traduit(s), {a} segment(s) absent(s) du dictionnaire",
    filtre_exemple: "-K1, :1, bobine…",
    segment: "Segment", casse_sortie: "Casse des traductions", casse_dictionnaire: "comme le dictionnaire", casse_majuscules: "majuscules", casse_minuscules: "minuscules", casse_initiale: "première lettre en majuscule", respecter_casse: "Respecter la casse (majuscules et minuscules)", segment_standard: "réglage du standard", segment_entree: "Entrée entière", segment_phrase: "Phrase", segment_mot: "Mot",
    schema_controle_change: "schéma de contrôle : {s}",
    masquer_traites: "Masquer les traités", traite: "traité", marquer_traite_court: "Marquer comme traité",
    marquer_traite: "Marquer comme traité : {m}", rouvrir_constat: "Rouvrir (traité)", rouvrir_constat_l: "Rouvrir, traité : {m}", commentaire_traite: "Commentaire (facultatif) :",
    traite_par: "traité par {p} le {d}", message_traite: "message traité", message_rouvert: "message rouvert",
    traites_masques: "{n} traité(s) masqué(s)",
    en_ligne: "Vérification en ligne",
    en_ligne_refus: "saisie refusée",
    nouvel_appareil: "+ Appareil depuis un article", article: "Article", structure: "Structure", identifiant: "Repère (vide = proposé)",
    libelle: "Libellé", creer: "Créer", appareil_cree: "appareil créé", article_requis: "Choisir un article",
    bornes: "+ bornes", article_borne: "Article de borne :", nombre_bornes: "Nombre de bornes :", aller: "Aller à la page {p}",
    haut: "haut", bas: "bas", gauche: "gauche", droite: "droite", lecture_refusee: "Lecture seule",
    page_verrouillee: "Page verrouillée par {q} depuis {h} : lecture seule",
    reserve_par: "Réservé par {q} : lecture seule",
    reserve_court: "réservé par {q}",
    modifie_par: "{q} a modifié le projet ({n} objet(s))", profil_modifie: "Profil du projet modifié par {q} : macros relues",
    modifie_par_attente: "{q} a modifié le projet : recharger quand vous aurez fini",
    recharger: "Recharger",
    verrou_pris: "{q} a réservé {c}",
    verrou_rendu: "{c} est de nouveau libre",
    aide_lecture: "Lecture seule · clic : sélectionner · PgUp/PgDn : pages · Alt+glisser : déplacer la vue",
    bornier: "Bornier", ouvrir_bornier: "bornier", renumeroter: "Renuméroter", fermer: "Fermer", rang: "Rang", borne: "Borne",
    niveau: "Niv.", exterieur: "Extérieur", interieur: "Intérieur", potentiel_col: "Potentiel", ponts: "Ponts",
    reserve: "Réserve", plus_reserve: "Non réserve", pont_suivante: "Pont ↓", supprimer_pont: "Supprimer le pont vers {b}",
    monter: "Monter", descendre: "Descendre", type_pont: "Type de pont :",
    debut_numerotation: "Numéroter à partir de :", garder_reserves: "Les bornes de réserve gardent leur numéro",
    aucune_suivante: "Aucune borne suivante au même niveau",
    principale_col: "P/A", borne_principale: "Borne principale (porte l'article)", borne_auxiliaire: "Borne auxiliaire",
    rendre_principale: "Faire de cette fonction la borne principale", article_bornes: "Article des bornes cochées",
    tout_cocher: "Tout cocher", aucune_cochee: "Cocher au moins une borne",
    article_des_bornes: "Article pour {n} borne(s) :", bornes_changees: "Article {a} donné à {n} borne(s)",
    proprietes_bornes: "Propriétés des bornes cochées", proprietes_des_bornes: "Propriétés de {n} borne(s)",
    changer_texte_borne: "Changer le texte de fonction", texte_borne: "Texte de fonction (vide : effacé)",
    reserve_bornes: "Réserve", inchangee: "inchangée", oui_reserve: "oui", non_reserve: "non",
    points_bornes: "Désignations de tous les points (séparées par ¶ ou ; — vide : inchangées)", proprietes_libres_bornes: "Propriétés libres (nom=valeur ; nom= : retirée)", article_masse: "Article (vide : inchangé ; les étages suivent l'article)",
    bornes_modifiees: "{n} borne(s) modifiée(s)", texte_col: "Texte",
    numeroter_liaisons: "Numéroter les liaisons", 
    liaisons_numerotees: "{n} liaison(s) numérotée(s)",
    numeroter_reperes: "Numéroter les repères", 
    apercu_reperes: "{n} repère(s) à renuméroter, {c} conservé(s) :\n\n{liste}",
    aucun_repere: "aucun repère à renuméroter ({c} conservé(s))", reperes_numerotes: "{n} repère(s) renuméroté(s)",
    navigateur_cables: "Navigateur de câbles", navigateur_fiches: "Navigateur de fiches", navigateur_potentiels: "Navigateur des potentiels",
    aucun_cable: "aucun câble", aucune_fiche: "aucune fiche", aucun_potentiel: "aucun potentiel",
    navigateur_bus: "Navigateur de bus", aucun_port_bus: "aucun port de bus", systeme_bus: "Système de bus",
    col_ordre_station: "Ordre", col_carte: "Carte", col_port: "Port", sens_port: "Sens", sens_entree: "entrée", sens_sortie: "sortie",
    sens_aucun: "les deux", maitre_bus: "Maître", col_relie_a: "Relié à", col_cable_bus: "Câble de bus", relier_ports: "Relier",
    delier_ports: "Délier", relier_deux_ports: "Choisir deux ports à relier", aucune_liaison_bus: "aucune liaison de bus",
    delier_confirmer: "Retirer {n} liaison(s) de bus ?", donnees_bus: "Données de bus", poles_point: "Pôles",
    poles_aide: "Pôles, séparés par des virgules ({d} : la désignation) :", format_station: "de la station", cpu: "CPU",
    navigateur_automates: "Navigateur automate", aucun_point_automate: "aucun point automate", col_chassis: "Châssis",
    col_emplacement: "Emplacement", col_voie: "Voie", mnemoniques_auto: "Mnémoniques automatiques",
    format_mnemonique: "Format ({nom}, {identifiant}, {repere}, {point}, {adresse}, {carte}) :", remplacer_mnemoniques: "Remplacer les mnémoniques déjà saisis",
    mnemoniques_auto_rapport: "{a} mnémonique(s) écrit(s), {i} ignoré(s), {c} en conflit", deplacer_es: "Déplacer les E/S",
    point_cible: "Point cible :", toute_la_voie: "Toute la voie", es_deplacees: "{n} point(s) déplacé(s)", choisir_un_point: "Choisir un point automate",
    aucun_point_compatible: "aucun autre point du même type de signal", format_fichier: "Format :", importer_affectation: "Importer une liste d'affectation",
    affectation_importee: "{a} appliqué(s), {i} ignoré(s), {c} en conflit", affectation_conflits: "Conflits : rien n'est écrit. Écrire quand même ce qui s'applique ?",
    modifier_point_automate: "Modifier le point", voie: "Voie",
    station: "Station", carte_cpu: "CPU de la station", format_station_libelle: "Format d'adresse de la station (porté par la CPU) :",
    carte_sans_station: "carte sans station", changer_article: "Changer l'article",
    echanger_conducteur: "Échanger sa connexion avec ce conducteur", conducteurs_echanges: "connexions des conducteurs {a} et {b} échangées", position_hors_article: "— gardé hors article —",
    reseau_physique: "Réseau physique", interface_bus: "Interface de bus", port_principal: "Port principal",
    col_origine: "Origine", origine_schema: "schéma", origine_saisie: "saisie", noms_cpu: "Noms de CPU (séparés par des virgules) :",
    changer_article_rapport: "{r} point(s) repris, {t} en trop (gardés), {m} créé(s). Changer l'article ?", en_trop: "En trop",
    conducteurs_libres: "{n} libre(s) sur {t}", broches_n: "{n} broche(s)", broches_libres: "{n} non placée(s)",
    bornes_n: "{n} borne(s)", non_place: "non placé",
    boite_noire: "Boîte noire", aide_boite_noire: "Cliquer sur la page pour poser la boîte noire de {f} (coin haut gauche) · R : bord des points ({d}) · Échap annule",
    aide_boite_noire_vide: "Boîte noire : choisir une fonction dans le panneau des appareils",
    sans_symbole_bn: "aucun symbole dans la bibliothèque : se place en boîte noire",
    designations_libres: "Points de connexion libres (désignations séparées par des virgules) :",
    taille_boite: "Largeur × hauteur (mm) :", nouveau_point: "Désignation du nouveau point :", designation_point: "Désignation du point :",
    aide_selection_bn: " · boîte noire : D taille, N nouveau point, S symbole dans la boîte · point : E désignation (point automate : adresse et mnémonique)",
    fonction_du_point: "Fonction de l'appareil :", symbole_dans_boite: "Symbole dans la boîte noire",
    autre_appareil: "ou fonction d'un autre appareil (repère, imbriqué : -U1-H1) :", reprise: "Reprise du repère",
    aide_reprise: "Cliquer pour poser un symbole sans repère : il reprend le repère du symbole à sa gauche, ou de la boîte noire",
    reprise_gardee: " · {s} gardé (H pour changer)",
    symbole_reprise: "Symbole (code) :", direction_reprise: "Sens de la reprise :", reprise_gauche: "depuis la gauche",
    reprise_dessus: "depuis le dessus", reprise_droite: "depuis la droite (GOST)", reprise_dessous: "depuis le dessous (GOST)",
    reprise_boites_seulement: "seulement depuis les boîtes (Nur aus Kästen)", raccordes: "appareils raccordés comme source et cible (broches sautées)",
    appareil_inconnu: "appareil inconnu : {r}", raccordes_info: "source et cible sans les broches", blindage_externe: "externe", aide_blindage_externe: "Représentation externe : relié aux deux bouts, sa connexion sort de la liste de liaisons",
    article_cable_rapport: "{c} : {r}", repris: "repris", crees: "créés", retires: "retirés", hors_article: "gardés hors article",
    fonction_dans_boite: "Fonction représentée :", nouvelle_fonction: "(nouvelle fonction de l'appareil)",
    symbole_nouvelle_fonction: "Code du symbole (nouvelle fonction) :", nom_nouvelle_fonction: "Nom de la nouvelle fonction :",
    macros: "Macros", macro: "Macro", variante: "Variante", jeu: "Jeu de valeurs", inserer: "Insérer", sans_jeu: "(aucun)", reprendre_adresses: "Reprendre les adresses automate",
    aide_macro: "Cliquer sur la page pour insérer la macro {m} (point d'insertion) · Échap annule",
    valeur_variable: "Valeur de {v} ({d}) :", macro_inseree: "macro {m} insérée : {n} appareil(s)", renumerote: "renuméroté",
    aucune_macro: "aucune macro dans le profil", macro_page: "page", macro_fenetre: "fenêtre",
    macros_inserees: "Macros insérées", actualiser_macros: "Mettre à jour les macros", aucune_insertion: "aucune macro insérée",
    insertion_retournee: "↔ retournée",
    a_jour: "à jour", perimee: "périmée", introuvable: "macro absente du profil", mettre_a_jour: "Mettre à jour",
    detacher: "Détacher de la macro", confirmer_detacher: "Détacher l'insertion de {m} ? Le contenu posé reste.",
    macro_actualisee: "macro {m} mise à jour : {n} appareil(s) conservé(s), {r} refait(s), {a} ajouté(s), {s} supprimé(s)",
    macros_a_jour: "aucune insertion périmée",
    miroir_macro: "Miroir (macro retournée)", inserer_bord: "Insérer aussi le bord de macro",
    miroir_macro_aide: " · miroir {m} (M retourne)", oui: "oui", non: "non",
    conflits_macro: "Mise à jour de {m} : valeurs changées dans le projet et dans la macro",
    conflits_texte: "Pour chaque champ, garder la valeur du projet ou prendre celle de la macro.",
    valeur_projet: "projet : {v}", valeur_macro: "macro : {v}", champ_libelle: "libellé", champ_propriete: "propriété {p}",
    affectations_perdues: "affectation de conducteur perdue : {l}",
    donnees_perdues: "données du projet non reprises (fonction ou borne disparue) : {l}",
    bords_reaffectes: "affectation manuelle du bord gardée : {l}", bords_perdus: "objets sans successeur, retirés de l'affectation manuelle du bord : {l}",
    pages_conservees: "page(s) gardée(s), le projet y a posé autre chose : {l}",
    aide_affectation_bord: "Affectation manuelle au bord {b} : cliquer un objet l'ajoute ou le retire ({n} affecté(s)) · Entrée enregistre · Échap annule",
    affectation_bord: "bord {b} : {n} objet(s) affecté(s) à la main", attribution_manuelle: "Affectation manuelle des objets",
    cable: "Câble", affecter: "Affecter", ouvrir_cable: "câble", aide_cable_vide: "Câble : choisir un câble dans le panneau des appareils",
    aide_cable: "Cliquer deux points pour tracer la définition de câble de {c} en travers des liaisons · Échap annule",
    aide_cable_fin: "Cliquer le second point du trait de {c} · Échap annule", libre: "libre", sans_conducteur: "sans conducteur",
    orpheline: "connexion disparue : {t}", desaffecter: "Désaffecter", affecter_a: "affecter…", longueur: "longueur",
    confectionne: "confectionné", ordre_source: "ordre : source (comme EPLAN)", ordre_trait: "ordre : sens du trait",
    brochage: "brochage", role_conducteur: "rôle {r} : réservé aux connexions {r}", point_blindage: "point de blindage",
    blindage: "Blindage", raccord_fin: "point au bout", raccord_debut: "point au début", raccord_aucun: "sans point",
    aide_blindage: "Cliquer deux points pour dessiner le blindage de {c} en travers des liaisons (point de blindage au second) · Échap annule",
    aide_blindage_fin: "Cliquer le second bout du blindage de {c}, qui porte le point de blindage · Échap annule",
    conducteurs_affectes: "{n} conducteur(s) affecté(s)", 
    fiche: "Fiche", ouvrir_fiche: "fiche", broche: "Broche", type_col: "Type", placee: "Placée", plus_broches: "+ broches", cable_conducteur: "Câble : conducteur",
    type_broches: "Type de broches :", nombre_broches: "Nombre de broches :",
    automate: "Automate", ouvrir_automate: "E/S", point: "Point", signal: "Signal", adresse: "Adresse", mnemonique: "Mnémonique",
    texte_fonction: "Texte de fonction", raccordement: "Raccordement", place: "Placé", adresser: "Adresser", plus_points: "+ points",
    bus: "Bus", adresse_station: "Adresse de station",
    type_points: "Type de signal :", nombre_points: "Nombre de points, ou désignations (L+, M) :",
    debut_adresse: "Adresse de départ (octet ; vide : celle de la carte) :", adresses_changees: "{n} adresse(s) changée(s)",
    adresse_point: "Adresse de {p} (vide : effacer) :", mnemonique_point: "Mnémonique de {p} (vide : effacer) :",
    reglages_carte: "station {a} · châssis {c} · emplacement {e} · départ {d} · format {f}",
    importer_dxf: "Importer DXF…", importer_dxf_titre: "Importer un DXF sur la page (éléments graphiques)",
    dxf_x: "Point d'insertion x (mm) :", dxf_y: "Point d'insertion y (mm) :", dxf_echelle: "Échelle :",
    dxf_importe: "{n} élément(s) graphique(s) importé(s) (unités du fichier : {u})",
    dxf_hors: "{n} hors de la feuille : vérifier l'échelle et le point d'insertion",
    dxf_calques: "Calques à importer (cadre et cartouche d'un export de tableau décochés : la page a les siens)",
    dxf_calque: "calque {c} ({n})", dxf_aucun_calque: "choisir au moins un calque",
    dxf_calques_page: "calque(s) {l} importé(s) : cadre et cartouche doublés", dxf_cotes: "{n} cote(s) éclatée(s)",
    dxf_hachures: "{n} hachure(s) (pleine : surface remplie, à motif : lignes)", dxf_ilots: "{n} îlot(s) : surface trouée",
    dxf_non_gerees: "non importé : {l}",
    fusionner_xml: "Fusionner XML…", fusionner_xml_titre: "Fusionner un projet XML dans ce projet",
    pages_existantes: "Page de même nom :", pages_refuser: "refuser la fusion", pages_ajouter: "l'ajouter au numéro suivant", pages_ecraser: "écraser la page du projet",
    xml_fusionne: "{p} page(s) et {a} appareil(s) ajoutés, {r} appareil(s) repris",
    taille_texte: "Hauteur du texte (mm) :", angle_texte: "Angle (°) :", rempli: "Surface remplie",
    alignement_texte: "Alignement :", alignement_gauche: "à gauche", alignement_centre: "centré", alignement_droite: "à droite",
    pdf: "PDF", dxf: "DXF", rapports: "Rapports", actualiser: "Actualiser tout", formulaire: "Formulaire", premiere_page: "Première page",
    structure_pages: "Structure des pages", filtre_donnees: "Filtre des données", ajouter_rapport: "Ajouter le rapport",
    aucun_rapport: "aucun rapport", pages_n: "{n} page(s)", regenerer: "Régénérer", rapports_actualises: "rapports actualisés",
    confirmer_suppression_rapport: "Supprimer le rapport {r} et ses pages ?", page_rapport: "page de rapport : générée, non modifiable (actualiser le rapport)",
    navigateur_implantation: "Navigateur d'implantation", armoire: "Armoire", echelle: "Échelle", cotes: "Cotes", plaque: "Plaque", rail: "Rail",
    goulotte: "Goulotte", type_page: "Type de page :", echelle_page: "Échelle (1:5, 1:10…) :",
    aide_implanter: "Cliquer sur la page pour placer {f} ({d} mm) : sur un rail, il s'y accroche · Échap annule",
    aide_rail: "Cliquer le début du rail ({d}) : accroché au bord de la plaque ou au bout d'un profilé, longueur jusqu'au bord opposé ou au profilé suivant · R : horizontal / vertical · Alt : sans aimant",
    aide_goulotte: "Cliquer le début de la goulotte ({d}) : accrochée au bord de la plaque ou au bout d'un profilé, longueur jusqu'au bord opposé ou au profilé suivant · R : horizontal / vertical · Alt : sans aimant",
    aide_plaque: "Cliquer dans l'armoire : la plaque s'y centre (ailleurs : son coin haut gauche) · Alt : sans aimant", aide_armoire: "Cliquer le coin haut gauche de l'armoire · Alt : sans aimant",
    longueur_jusqua: "Proposée : jusqu'à {b}", ecart_precedent: "Écart à {p} (mm)", plaque_centree: "Plaque centrée dans l'armoire {a}",
    objet_centre: "{o} centré dans l'armoire {a}", objets_alignes: "{n} objets alignés", objets_repartis: "{n} objets répartis",
    a_centrer_armoire: "Centrer dans l'armoire", a_aligner: "Aligner et répartir", a_aligner_gauche: "Aligner à gauche", a_aligner_centre: "Centrer horizontalement",
    a_aligner_droite: "Aligner à droite", a_aligner_haut: "Aligner en haut", a_aligner_milieu: "Centrer verticalement", a_aligner_bas: "Aligner en bas",
    a_repartir_horizontal: "Répartir horizontalement", a_repartir_vertical: "Répartir verticalement",
    r_centrer_armoire: "Sélectionner un objet d'implantation (pas une armoire) sur une page qui a une armoire",
    r_aligner: "Sélectionner au moins deux objets d'implantation", r_repartir: "Sélectionner au moins trois objets d'implantation",
    op_aligner: "Aligner", op_repartir: "Répartir", op_centrer: "Centrer",
    a_decaler_textes: "Décaler les textes", a_decaler_textes_titre: "Replacer les textes de propriétés qui se chevauchent ou touchent un trait (une seule opération, Ctrl+Z)",
    op_decaler_textes: "Décaler les textes de", textes_decales: "Textes décalés : {n} symbole(s)", textes_restants: "{n} conflit(s) restent (Outils › Contrôles)",
    aucun_texte_decale: "Aucun texte à décaler", a_disposition_textes: "Disposition des textes…", textes_article: "Référence d'article",
    // Propriétés affichées (onglet « Anzeige » d'EPLAN) ; rechercher et remplacer dans le projet (« Suchen », « Ersetzen »)
    proprietes_affichees: "Propriétés affichées", proprietes_affichees_aide: "Cochées : écrites près du symbole, dans cet ordre (↑ ↓)",
    aff_repere: "Repère", aff_libelle: "Texte de fonction", aff_technique: "Caractéristiques techniques", aff_adresse: "Adresse et mnémonique automate",
    aff_points: "Désignations des points de connexion", aff_article: "Référence d'article", aff_renvois: "Renvois croisés", aff_prop: "Propriété {n}",
    proprietes_du_standard: "Propriétés du standard", position_bloc: "Place du bloc", position_droite: "à droite du symbole",
    position_gauche: "à gauche du symbole", position_haut: "au-dessus", position_bas: "au-dessous", alignement_bloc: "Alignement des lignes",
    a_rechercher_projet: "Rechercher dans le projet…", a_remplacer_projet: "Remplacer…", op_remplacer: "Remplacer", onglet_resultats: "Résultats",
    titre_resultats: "Résultats de recherche", recherche_terme: "Rechercher", recherche_casse: "Respecter la casse", recherche_mot_entier: "Mot entier",
    recherche_page_seule: "Page ouverte seulement", recherche_categories: "Chercher dans", recherche_jokers: "Jokers : * plusieurs caractères, ? un caractère",
    a_chercher: "Chercher", recherche_bilan: "{n} résultat(s)", recherche_tronquee: "{n} résultats (liste tronquée)", recherche_choisis: "{n} choisi(s)",
    cat_repere: "Repères", cat_libelle: "Textes de fonction", cat_proprietes: "Propriétés", cat_automate: "Adresses automate", cat_texte: "Textes libres",
    cat_liaison: "Numéros de liaison", cat_potentiel: "Potentiels", cat_page: "Pages", cat_revision: "Révisions",
    rch_identifiant: "Repère", rch_libelle: "Texte", rch_proprietes: "Propriété", rch_contenu: "Texte", rch_textes: "Texte", rch_numero: "Numéro de liaison",
    rch_nom: "Nom", rch_cle: "Interruption", rch_adresse: "Adresse", rch_mnemonique: "Mnémonique", rch_description: "Description",
    resultat_choisir: "Choisir pour remplacer", resultat_non_modifiable: "Non modifiable : {r}", resultat_aller: "Aller à l'objet",
    remplacer_par: "Remplacer par", remplacer_portee: "Remplacer dans", remplacer_choisis: "les résultats choisis ({n})", remplacer_tous: "tous les résultats",
    remplacer_bilan: "{n} valeur(s) remplacée(s), {r} refusée(s) (Ctrl+Z annule)", remplacer_refuse: "Refusé : {r}",
    textes_vertical: "Texte vertical", textes_standard: "comme le standard", textes_oui: "oui", textes_non: "non",
    textes_replacer: "Remettre les textes à leur place par défaut",
    article_armoire: "Article de l'armoire :", horizontal: "horizontal", vertical: "vertical",
    longueur_mm: "Longueur (mm) :", article_objet: "Article (vide : aucun) :", taille_plaque: "Largeur × hauteur (mm) :",
    article_plaque: "Article de la plaque :", placer_tout: "placer", sans_dimensions: "article sans dimensions",
    place_ailleurs: "placé sur {p}", lieu: "lieu {l}", occupe: "{n} app., {o}/{l} mm",
    butee: "Butée d'extrémité", plaque_extremite: "Plaque d'extrémité", separateur: "Séparateur", aucun_appareil: "aucun appareil à placer",
    aide_selection_impl: " · implantation : glisser le long du rail, D : longueur ou taille, R ou Tab : tourner un appareil, un rail, une goulotte (horizontal / vertical), N : accessoire sur un rail, glisser : accroché aux bords et milieux des voisins (Alt : sans aimant), plusieurs objets : Édition › Aligner et répartir",
    prop_touches_implantation: "R ou Tab tourner (appareil, rail, goulotte, chemin) · D longueur ou taille · N accessoire sur un rail · Suppr supprimer", miroir_implantation: "Pas de miroir sur une implantation : R ou Tab tourne l'objet",
    accessoire_rail: "Accessoire du rail :",
    porte: "Porte", decoupe: "Découpe", vue: "Vue", vue_face: "face", vue_porte: "porte", vue_gauche: "côté gauche", vue_droite: "côté droit",
    vue_3d: "Vue 3D", vue_3d_titre: "Armoire en 3D", ouvrir_porte: "Ouvrir la porte", fermer_porte: "Fermer la porte",
    recentrer: "Recentrer", exporter_glb: "Exporter (.glb)", exporter_step: "Exporter (.step)", accessoire: "Accessoire", appareil_porte: "Appareil de porte",
    aide_3d: "Glisser : tourner · clic droit ou Maj + glisser : déplacer · molette : zoom · clic : sélectionner · double-clic sur un fil de la liste : tracé imposé · « Dessiner le tracé » : ses points de passage, à la souris · Échap : fermer",
    aide_porte: "Cliquer le coin haut gauche de la porte (dimensions de l'armoire du lieu, ou de l'article)",
    aide_decoupe: "Cliquer le coin haut gauche de la découpe", taille_decoupe: "Largeur × hauteur de la découpe (mm) :",
    entree_cable: "Entrée de câble", aide_entree_cable: "Cliquer le centre de l'entrée de câble (presse-étoupe)",
    article_entree: "Article (presse-étoupe) :", diametre_entree: "Diamètre sans article (mm) :", dl_paire: "Indice de paire :", dl_externe: "Représentation externe",
    aide_connexion_externe: "Comme EPLAN : la connexion sort de la liste de liaisons, du navigateur des connexions et des contrôles de câble ; elle reste dans le bornier.",
    externe_court: "ext.", aide_fonction_externe: "Clic droit : représentation externe ou normale (comme EPLAN : connexions hors de la liste de liaisons et des contrôles, article hors de la nomenclature)",
    nom_blindage: "Blindage :", ordre_broches: "ordre : broches de la fiche", pe_multiples: "plusieurs PE admis",
    entree_info: "entrée {e}", exterieure_info: "{l} m hors de l'armoire", enfichee: "enfichée : {r}",
    paire_conducteur: "paire {p}", sous_blindage: "sous le blindage {b}", blindage_exterieur: "blindage extérieur (global)",
    blindage_de_paire: "blindage de paire", reglages_cable: "Réglages…", creer_article: "Créer l'article…",
    entree_armoire: "Entrée dans l'armoire :", aide_entree: "câble vers le terrain : désignation de l'entrée de câble (EC1, vue de face ou de côté) ; par plusieurs lieux de montage : EC1;EC5;EC6 (une par bout dans un lieu, deux par lieu traversé)",
    longueur_exterieure: "Longueur hors de l'armoire (m) :", reference_article: "Référence :", fabricant_article: "Fabricant :",
    article_cree: "Article {c} ({n} fiche(s)) : à enregistrer dans bibliotheque/catalogues/ du profil",
    enregistrer_profil: "Enregistrer dans le profil", remplacer: "Remplacer",
    profil_ecrit: "Écrit dans le profil : {f} ; bibliothèque rechargée", profil_remplace: "Remplacé dans le profil : {f} ; bibliothèque rechargée",
    chaine: "chaîne {r}", enficher: "Enficher…", embase: "Embase :",
    zone_interdite: "Zone interdite", aide_zone_interdite: "Cliquer le coin haut gauche de la zone interdite au perçage",
    taille_zone: "Largeur × hauteur de la zone interdite (mm) :",
    portee_zone: "Interdit :", portee_percage: "le perçage (usinages)", portee_placement: "le placement d'appareils (zone verrouillée)",
    a_bilan_thermique: "Conception thermique…", a_thermique_armoire: "Conception thermique…", a_simultaneite: "Facteur de simultanéité…",
    thermique_titre: "Conception thermique", thermique_armoire_titre: "Conception thermique {a}",
    thermique_aide: "Puissance dissipée des appareils placés (attribut P_dissipee de l'article × facteur de simultanéité) et échauffement de l'armoire (IEC/TR 60890, tôle d'acier). Valeurs indicatives.",
    th_installation: "Installation :", th_t_ext: "Température extérieure (°C) :", th_t_int_max: "Température intérieure admise (°C) :",
    th_simultaneite: "Facteur de simultanéité (0 à 1) :", th_inst_libre: "seule, libre de tous côtés", th_inst_mural: "seule, contre un mur",
    th_inst_extremite_libre: "en bout de rangée, libre", th_inst_extremite_murale: "en bout de rangée, contre un mur",
    th_inst_milieu_libre: "au milieu d'une rangée, libre", th_inst_milieu_mural: "au milieu d'une rangée, contre un mur",
    th_inst_milieu_mural_couvert: "au milieu d'une rangée, contre un mur, toit couvert",
    th_champ: "{l} · armoire {a} : {p} W dissipés par {n} appareil(s)", th_echauffement: "A = {s} m² · échauffement {dt} K : {ti} °C dedans pour {te} °C dehors ({tm} °C admis)",
    th_refroidir: "Refroidissement à prévoir : {q} W", th_sans_dims: "Échauffement non calculé : l'armoire n'a pas d'article avec largeur, hauteur et profondeur.",
    th_sans_valeur: "Placés sans puissance dissipée : {l}", th_appareil: "  {r} : {p} W × {q} × {f} = {w} W", th_aucun: "Aucune page d'implantation dans le projet.",
    simultaneite_titre: "Facteur de simultanéité {r}", simultaneite_libelle: "Facteur (0 à 1 ; vide : celui de l'armoire) :",
    a_importer_appareils: "Appareils d'un tableur…", ia_titre: "Importer des appareils ({f})",
    ia_aide: "{n} ligne(s). Affecter chaque champ du fichier à une propriété : le repère est obligatoire, l'article donne les fonctions. Les appareils créés sont non placés.",
    ia_ignorer: "(ignoré)", ia_prop_repere: "repère", ia_prop_article: "article", ia_prop_definition: "définition de fonction", ia_prop_borne: "désignation de borne",
    ia_prop_libelle: "texte de l'appareil", ia_schema: "Schéma d'affectation gardé (remplace les champs ci-dessous) :", ia_mettre_a_jour: "Appareils déjà présents : reprendre leur texte",
    ia_enregistrer: "Garder ce schéma dans le projet sous le nom :", ia_fait: "{c} appareil(s) ou borne(s) créé(s), {r} repris, {k} conflit(s)",
    ia_conflits: "Rien n'est écrit : {k} conflit(s).", ia_forcer: "Écrire les lignes sans conflit",
    portee_tout: "le perçage et le placement", a_legende_armoire: "Légende d'armoire…", legende_titre: "Légende d'armoire {p}",
    legende_aide: "Avec une légende, chaque appareil de la plaque porte un numéro de position à la place de son repère.",
    legende_mode: "Légende :", legende_aucune: "aucune (repères écrits)", legende_fenetre: "légende de fenêtre (sur la page)",
    legende_page: "légende de page (rapport « Légende d'armoire »)", legende_x: "Légende de fenêtre, X (mm ; vide : à droite de la plaque) :",
    legende_y: "Légende de fenêtre, Y (mm ; vide : en haut de la plaque) :", a_dimensions_pose: "Saisir les dimensions et placer…",
    dimensions_pose_titre: "Dimensions de {r}", dimensions_pose_aide: "L'article {a} n'a pas de dimensions : saisir celles à placer (avant rotation).",
    forme_contour: "contour libre (sommets)", points_contour: "Sommets x,y; x,y; … (mm depuis le coin haut gauche, y vers le bas) :",
    article_porte: "Article de la porte (vide : dimensions de l'armoire) :", article_supp: "article {n}",
    accessoires_proposes: "Accessoires proposés", poser: "Poser", ne_pas_poser: "Ne pas poser",
    accessoires_aide: "Accessoires de rail de la liste d'accessoires de l'article : cochés, ils sont posés sur le rail et comptés avec l'article.",
    proposition: "{q} × {n} {a} · rail {r} · de {s}", accessoires_poses: "{n} accessoire(s) posé(s)",
    monte_porte: "monté en porte",
    usinages: "Usinages", usinages_titre: "Usinages et plan de perçage", piece_usinee: "Pièce",
    exporter_dxf_piece: "DXF de la pièce", exporter_csv_usinages: "CSV", exporter_zip_usinages: "Tout (.zip)",
    machine_usinage: "Machine", machine_aucune: "(aucune)",
    format_machine_csv: "CSV", format_machine_dxf: "DXF NC", format_machine_gcode: "G-code ISO", format_machine_gabarit: "gabarit de lignes",
    machine_detail: "machine {n}, fichiers .{e}", exporter_nc_usinages: "Fichiers de la machine",
    usinages_resume: "{n} pièce(s), {u} usinage(s)", usinages_aucune_piece: "aucune pièce usinée (plaque, porte, paroi)",
    usinages_aucun: "aucun usinage sur cette pièce", usinages_orphelins: "{n} usinage(s) sur aucune pièce",
    aide_usinages: "Cotes en mm depuis le coin bas gauche de la pièce (centre des usinages) · clic sur une ligne : la montrer · Échap : fermer",
    col_numero: "N°", col_usinage: "Usinage", col_cote: "Cote", col_profondeur: "Prof.", col_pour: "Pour",
    col_remarque: "Remarque", usinage_exception: "{m} : remplace {u}", usinage_programme: "{m} : sous-programme {p} (au lieu de {u})",
    usinage_passage: "passage de câblage",
    usinage_ersatz: "découpe de remplacement (zone {z}), déplacée depuis {x} ; {y}",
    type_trou: "trou", type_taraudage: "taraudage", type_decoupe_ronde: "découpe ronde", type_decoupe_rectangulaire: "découpe",
    type_decoupe_contour: "découpe (contour libre)",
    forme_decoupe: "Forme", forme_rectangulaire: "rectangulaire", forme_ronde: "ronde (diamètre = largeur)",
    taille_decoupe_ronde: "Largeur × hauteur, ou diamètre d'une découpe ronde (mm) :",
    chemin: "Chemin de routage", aide_chemin: "Cliquer le début du chemin de routage ({d}) : accroché aux bords, longueur jusqu'au voisin · R : horizontal / vertical · Alt : sans aimant",
    z_chemin: "Devant la plaque au début (mm) :", z2_chemin: "Devant la plaque à la fin (mm ; vide : comme au début) :",
    section_utile: "Section utile (mm² ; vide : sans contrôle de remplissage) :",
    router: "Router les fils…", fils_routes: "Fils routés", routage_absent: "fils non routés",
    routage_a_jour: "{n} fil(s) routé(s), {r} non routable(s) · {m} m", routage_perime: "routage périmé : router à nouveau",
    routage_fait: "routage : {n} fil(s) routé(s), {r} non routable(s)",
    rg_aide: "Champ vide : réglage du standard (en indication).", rg_standard: "standard ({v})", rg_nombre: "Nombre positif attendu",
    rg_reserve: "Réserve à chaque extrémité (mm)", rg_longueur_supplementaire: "Longueur supplémentaire par fil (mm)",
    rg_distance_max: "Distance maximale au réseau de routage (mm)", rg_tolerance_goulottes: "Tolérance entre goulottes (mm)",
    rg_remplissage_max: "Remplissage maximal des goulottes (%)", rg_remplissage_alerte: "Seuil d'alerte du remplissage (%)",
    rg_longueur_passage: "Longueur par passage de câblage (mm)", rg_rayon_facteur: "Rayon de courbure minimal (× diamètre)",
    rg_courbure_longueur: "Rayons de courbure dans la longueur", rg_diagonale_section: "Raccordement diagonal à partir de la section (mm²)",
    rg_diagonale_aide: "0 : jamais, raccordement toujours orthogonal.", rg_trace_plage: "Pose dans les plages de routage",
    rg_diagonal: "diagonale (au plus court)", rg_orthogonal: "orthogonale",
    passage: "Passage de câblage", aide_passage: "Cliquer le coin haut gauche du passage de câblage (ouverture de la plaque, d'un rail ou d'une goulotte)",
    taille_passage: "Largeur × hauteur de l'ouverture (mm) :", capacite_passage: "Capacité (mm² ; vide : largeur × hauteur) :",
    longueur_passage: "Longueur ajoutée à chaque fil (mm ; vide : le standard) :",
    z_passage: "Côté avant, devant la plaque (mm) :", z2_passage: "Côté arrière (mm ; négatif : derrière la plaque) :",
    trace_impose: "Tracé imposé", trace_passages: "Passer par (dans l'ordre : G1;C2;PC1 ; vide : aucun) :",
    trace_figer: "figer le tracé routé actuel", trace_fait: "tracé imposé enregistré : router à nouveau",
    trace_aide: "double-clic sur un fil : tracé imposé", statut_trace_impossible: "tracé imposé impossible",
    trace_fige: "tracé figé", fil_passages: "passages {l} (+{mm} mm)", fil_rayon: "rayon de courbure {r} mm",
    fil_rayon_serre: "trop serré : {l}",
    trace_dessine: "tracé dessiné", dessiner_trace: "Dessiner le tracé",
    dessin_etat: "{n} point(s) · {mm} mm dessinés", dessin_accroche: "accroché à {p}", dessin_raccordement: "raccordement",
    dessin_libre: "point libre (plan z = {z} mm)",
    dessin_aide: "Clic : ajouter un point · Ctrl + clic : insérer sur le segment · glisser un point : le déplacer · Alt + clic ou Suppr : supprimer le point choisi · Retour arrière : annuler le dernier point · Échap : quitter · Origine, Fin : courbure au point choisi (ou au dernier) · Tab, Maj + Tab : tourner sa tangente · A : l'aligner tangentiellement sur l'arête d'un objet (Maj + clic : sens inverse) · clic sur le raccordement d'arrivée ou Entrée : valider · glisser ailleurs : tourner, Maj + glisser : déplacer",
    dessin_valider: "Valider (Entrée)", dessin_annuler_point: "Annuler le point (⌫)", dessin_effacer: "Retirer le tracé",
    dessin_quitter: "Quitter (Échap)", dessin_choisir: "Choisir d'abord un fil dans la liste des fils routés",
    dessin_sans_bouts: "{f} : raccordements inconnus (appareil non placé, ou router d'abord)",
    dessin_fait: "tracé dessiné enregistré et routé : {f} · {mm} mm", dessin_retire: "tracé dessiné retiré, fil routé au plus court",
    raison_hors_porteur: "point hors de {m}", raison_plaque: "traverse {m} hors d'un passage de câblage", raison_objet: "point dans {m}",
    raison_inconnu: "{m} absent du réseau", raison_fige: "un bout a bougé", raison_sans_chemin: "aucun chemin",
    dessin_courbe: "P{p} : courbure {k}, tangente {a}°", dessin_vif: "P{p} : coin vif (Origine : courbe)", dessin_rayon: "rayon mini {r} mm", dessin_collision: "traverse {o}",
    fil_courbes: "courbes {l}",
    dessin_aligner: "Aligner sur une arête (A)", dessin_aligner_choisir: "P{p} : cliquer l'arête d'un objet ou l'axe d'une goulotte (Maj : sens inverse, Échap : abandonner), ou un raccordement pour aligner son bout",
    dessin_aligner_bout: "{b} : cliquer l'arête d'un objet ou l'axe d'une goulotte (Maj : sens inverse, Suppr : suivre le raccordement, Échap : abandonner)",
    dessin_bout_aligne_fait: "{b} aligné tangentiellement sur {o}", dessin_bout_libre: "{b} : suit de nouveau la direction du raccordement",
    dessin_depart: "Bout de départ", dessin_arrivee: "Bout d'arrivée",
    dessin_aligne: "P{p} : aligné tangentiellement, courbure {k}", dessin_aligne_fait: "P{p} aligné tangentiellement sur {o}",
    dessin_sans_arete: "aucune arête d'objet sous le curseur", dessin_aligner_point: "Ajouter d'abord un point de passage",
    degagements_montage: "Dégagements de montage", degagements_montage_titre: "Montrer autour des appareils placés leurs dégagements de montage (hachure bleue ; affichage de l'éditeur, pas imprimé)",
    a_degagements_appareil: "Dégagements de montage…", degagements_titre: "Dégagements de montage {r}", degagement_haut: "Haut (mm)",
    degagement_bas: "Bas (mm)", degagement_gauche: "Gauche (mm)", degagement_droite: "Droite (mm)", degagements_article: "Ceux de l'article",
    degagements_aide: "Espace à laisser libre autour de l'appareil, vu de face avant rotation (il tourne avec l'appareil). Propres à ce placement, ou ceux de l'article.",
    empietement_degagement: "Dégagement de montage : {n} trop près", degagements_3d: "Dégagements", degagements_3d_titre: "Montrer les dégagements de montage des appareils en volumes transparents",
    traces_page: "Tracés dessinés", traces_page_titre: "Afficher sur la page les tracés dessinés du lieu de montage (affichage de l'éditeur, pas imprimé) ; clic sur un tracé : l'ouvrir dans l'outil « Dessiner le tracé »",
    traces_page_survol: "{f} · {mm} mm · clic : modifier le tracé", traces_page_aucun: "aucun tracé dessiné dans ce lieu de montage",
    aide_trace: "Tracé dessiné vu de face : clic : ajouter un point (accroché aux raccordements, aux goulottes, chemins, passages et plages ; sinon libre, à la profondeur réglée) · Ctrl + clic : insérer · glisser un point : le déplacer · Suppr : supprimer le point choisi · Retour arrière : annuler le dernier point · Échap : quitter · Origine, Fin : courbure · Tab, Maj + Tab : tangente · A : alignement tangentiel sur l'arête d'un objet (Maj + clic : sens inverse) · clic sur le raccordement d'arrivée ou Entrée : valider · Alt + glisser : déplacer la vue",
    trace2d_face: "Le tracé se dessine sur la vue de face d'un lieu de montage", trace2d_sans_fils: "Aucun fil à dessiner : router d'abord le lieu de montage",
    trace2d_fil: "Fil ou câble", trace2d_z: "Profondeur des points libres (mm) :", trace2d_z_precedent: "comme le point précédent",
    trace2d_z_devant: "devant {p}", trace2d_z_derriere: "derrière {p}", trace2d_z_plage: "dans la plage {p}",
    plage: "Plage de routage", aide_plage: "Cliquer le coin haut gauche de la plage de routage (les fils y vont au plus court, par exemple derrière la plaque)",
    taille_plage: "Largeur × hauteur (mm) :", z_plage: "Face avant du pavé (mm ; négatif : derrière la plaque ; vide : -10) :",
    z2_plage: "Face arrière du pavé (mm ; vide : -50) :", fil_plages: "plages {l}", fil_diagonal: "raccordement en diagonale",
    statut_non_place: "non placé", statut_trop_loin: "trop loin d'une goulotte", statut_sans_chemin: "sans chemin",
    renvoi_absent: "la page {p} n'est pas dans ce projet",
    ligne: "Ligne", rectangle: "Rectangle", cercle: "Cercle", polyligne: "Polyligne",
    aide_ligne: "Cliquer les deux bouts de la ligne · Échap annule",
    aide_rectangle: "Cliquer le coin haut gauche, puis le coin opposé · Échap annule",
    bord_macro: "Bord de macro", nom_macro: "Nom de la macro (code) :", variante_macro: "Variante (A à P) :",
    description_macro: "Description (nom de la macro) :",
    aide_bord_macro: "Cliquer deux coins du bord de macro, puis le point d'insertion · Échap annule",
    aide_bord_macro_insertion: "Cliquer le point d'insertion de la macro · Échap annule",
    aide_selection_bord: " · bord de macro : E nom et variante, O affecter des objets, Entrée crée la macro · boîte noire : Entrée, sa macro",
    macro_creee: "Macro {c} ({t}) : variantes {v}, {n} appareil(s) — à enregistrer dans bibliotheque/macros/ du profil",
    telecharger: "Télécharger",
    aide_cercle: "Cliquer le centre, puis un point du cercle · Échap annule",
    aide_polyligne: "Cliquer les sommets · double-clic ou Entrée termine · Échap annule",
    style_trait: "Style du trait :", epaisseur_trait: "Épaisseur du trait (mm) :",
    nb_conducteurs: "Nombre de conducteurs (vide : les pôles de l'appareil) :",
    aide_selection_dessin: " · dessin : D style et épaisseur · unifilaire : D nombre de conducteurs · V renvoi de paire · Q renvois croisés (affichage, repère affiché) · texte : E texte et hyperlien, Ctrl+clic ouvre un hyperlien",
    representation_paire: "{r} : renvoi de paire (dessiné, sans connexion ; renvoie à la représentation principale)",
    representation_principale: "{r} : représentation principale",
    appariee: "appariée à {r}", apparier: "Apparier…",
    fiche_femelle: "Fiche femelle :",
    fiche_inconnue: "fiche inconnue : {r}",
    formulaire_garde: "Formulaire de la page de garde :",
    page_garde: "page de garde : elle porte son formulaire, pas de schéma (le dessin libre y est admis)",
    sans_symbole_page: "aucun symbole pour ce type de page (unifilaire / multipolaire)",
    revisions: "Révisions", nuages: "Nuages", afficher_nuages: "Afficher les nuages de révision",
    aucune_revision: "aucune révision", aucun_nuage: "aucune modification depuis la dernière révision figée",
    nuages_resume: "{n} nuage(s) sur {p} page(s), indice {i}", nuages_page: "{n} zone(s) sur cette page",
    nuages_affiches: "nuages affichés", nuages_masques: "nuages masqués",
    verifier_revision: "Vérifier la révision", valider_revision: "Valider la révision",
    verifier_page: "Vérifier la page", valider_page: "Valider la page", revision_page: "Révision de la page",
    page_indice: "Page {p} : indice {i}", page_sans_revision: "Page {p} : pas encore révisée",
    page_modifiee: "modifiée, prochain indice {i}", verifie_par: "vérifié {s}", valide_par: "validé {s}",
    revision_signee: "révision {i} : {e}", page_signee: "page {p} : {e}", rien_a_signer: "aucune révision figée",
    verification_page: "Vérifié / validé…", proprietes_page: "Propriétés de la page", non_verifiee: "ni vérifiée ni validée",
    verifie_par_champ: "Vérifié par", verifie_le_champ: "Vérifié le", valide_par_champ: "Validé par", valide_le_champ: "Validé le",
    date_aide: "AAAA-MM-JJ ; vide : aujourd'hui (nom vide : effacé)",
    renvois_croises: "Renvois croisés", affichage_renvois: "Affichage des renvois", renvois_automatique: "automatique",
    renvois_jamais: "jamais", renvois_toujours: "toujours", repere_affiche: "Repère affiché (renvoi de paire d'un autre appareil)",
    fonction_affichee: "Fonction de l'appareil affiché (s'il y en a plusieurs)", paire_autre_repere: "renvoi de paire de {r}",
    hyperlien: "Hyperlien (site, courriel ou document)", lien_document: "document {l} : il s'ouvre depuis le PDF",
    portee_traite: "Traité pour", portee_tous: "tous les schémas", portee_schema: "ce schéma",
    schema_seul: "schéma {s} seulement",
    comparer: "Comparer", comparer_de: "De", comparer_a: "À", etat_courant: "état courant",
    comparaison: "Comparaison {a} → {b}", aucune_difference: "aucune différence",
    nature: "Nature", type_objet: "Type", objet_col: "Objet", propriete: "Propriété", avant: "Avant", apres: "Après",
    en_cours: "en cours", figee: "figée",
    erreur_serveur: "Erreur du serveur ({s}) : l'opération n'a pas abouti. Le détail est dans le journal du serveur (la console où tourne « tableau api »).",
    connexion: "Connexion", identifiant_connexion: "Identifiant", mot_de_passe: "Mot de passe", se_connecter: "Se connecter",
    deconnexion: "Déconnexion", se_connecter_avec: "Se connecter avec {n}",
    administration: "Utilisateurs", admin_titre: "Utilisateurs, rôles et portées", admin_affecter: "+ Rôle",
    admin_aide: "Un rôle vaut pour tout, pour un projet, ou pour un repère de structure d'un projet (=A1 : seulement là). Administration, bibliothèque et standard ne se donnent que pour tout.",
    admin_utilisateur: "Utilisateur", admin_role: "Rôle", admin_portee: "Portée", admin_tout: "tout",
    admin_projet_tout: "(tout : tous les projets)", admin_structure: "Repère de structure",
    admin_structure_aide: "Vide : tout le projet ; =A1 : seulement =A1 et ses niveaux inférieurs",
    admin_retirer: "Retirer", admin_aucun_role: "aucun rôle", admin_affecte: "rôle {r} donné à {u} ({p})",
    admin_confirmer_retirer: "Retirer le rôle {r} à {u} ({p}) ?", admin_retire: "rôle {r} retiré à {u} ({p})", admin_structure_sans_projet: "un repère de structure se donne avec un projet",
    projet_lecture_seule: "Projet {c} : lecture seule (droit projet.ecrire absent)",
    vue_arbre: "Arbre", vue_liste: "Liste", colonnes: "Colonnes", filtrer: "Filtrer…", aucun_resultat: "aucune ligne ne correspond au filtre",
    col_repere: "Repère", col_type: "Type", col_fonctions: "Fonctions", col_placees: "Placées", col_pages: "Pages",
    col_manuel: "Repère à la main", col_longueur: "Longueur (m)", col_section: "Section", col_conducteurs: "Conducteurs",
    col_libres: "Libres", col_source: "Source", col_cible: "Cible", col_lieu_source: "Lieu source", col_lieu_cible: "Lieu cible",
    col_ordre: "Ordre d'affectation", col_confectionne: "Confectionné", col_reference: "Référence", col_broches: "Broches",
    col_appariee: "Appariée à", col_role: "Rôle", col_tension: "Tension", col_couleur: "Couleur", col_bornes: "Bornes",
    col_liste_bornes: "Liste des bornes", col_sources: "Sources", col_dimensions: "Dimensions (mm)", col_etat: "État",
    col_appareil: "Appareil", col_fonction: "Fonction", col_nom: "Nom", col_identifiant: "Identifiant (sans structure)", trier: "Trier (second clic : sens inverse)", type_cable: "câble", type_fiche: "fiche", type_automate: "automate",
    type_bornier: "bornier", type_appareil: "appareil", place_ici: "placé ici",
    modifier_selection: "Modifier…", numeroter_selection: "Numéroter", em_titre: "Modifier {n} objet(s)",
    em_aide: "Chaque champ montre la valeur commune des lignes choisies, ou <<Différentes valeurs>> ; seuls les champs changés (cochés) s'écrivent sur toutes (tout ou rien) ; vide : la valeur est effacée.",
    em_differentes: "<<Différentes valeurs>>", renommes: "réaffectés", fiches_reprises: "fiches reprises", fiches_creees: "fiches créées",
    fiches_retirees: "fiches retirées", fiches_detachees: "fiches détachées",
    propriete_libre: "Propriété libre", longueur_m: "Longueur (m)", appliquer: "Appliquer", em_rien: "Cocher au moins un champ",
    em_nom_propriete: "Nom de la propriété libre", modifies_n: "{n} objet(s) modifié(s)",
    pages_numerotation: "Pages à numéroter :",
    apercu_reperes_selection: "Sélection : {s}\n\n",
    glisser_fonction: "Glisser sur la page pour placer",
    ok: "OK", annuler: "Annuler", ajouter: "Ajouter", apercu: "Aperçu…", page: "Page", description: "Description",
    champ_requis: "{c} : valeur requise", nombre_attendu: "{c} : nombre attendu", valeur_invalide: "{c} : valeur invalide ({v})",
    un_champ_au_moins: "Remplir au moins un champ", depuis: "depuis {h}",
    refus_verrou: "Refusé : {c} verrouillé par {q} depuis {h}", refus_verrou_f: "Refusé : {c} verrouillée par {q} depuis {h}",
    conflit_titre: "Conflit multi-utilisateur",
    conflit_texte: "{c} est en cours de modification par un autre utilisateur : votre saisie n'a pas été enregistrée.",
    conflit_texte_droit: "Vous pouvez reprendre son verrou (votre saisie est alors enregistrée) ou fermer : la page s'ouvre en lecture seule.",
    conflit_texte_lecture: "Fermer : la page s'ouvre en lecture seule ; votre saisie est abandonnée.",
    conflit_identifiant: "Identifiant", conflit_nom: "Nom", conflit_courriel: "Courriel", conflit_cible: "Objet",
    conflit_depuis: "Depuis", conflit_fermer: "Fermer", conflit_reprendre: "Reprendre et enregistrer",
    nouveau_projet: "+ Projet", nouveau_projet_titre: "Nouveau projet", profil: "Profil", code_projet: "Code du projet",
    titre_projet: "Titre", langue_projet: "Langue du projet", langue_du_profil: "celle du profil",
    structures_projet: "Repères de structure", structures_projet_aide: "Créés avec le projet (exemple : =A1+S01) ; d'autres s'ajoutent ensuite dans le panneau Structures",
    projet_existe: "le projet {c} existe déjà dans ce profil", projet_cree: "projet {c} créé", aucun_profil: "aucun profil publié dans la base",
    structures: "Structures", ajouter_structure: "+ Repère de structure", aucune_structure: "aucun repère de structure",
    repere_structure: "Repère", repere_structure_aide: "Un ou plusieurs aspects : =A1, +S01, =A1+S01, &EFS",
    modifier_structure: "Modifier le repère", code_structure: "Code (après {a})",
    code_structure_aide: "Renommé partout où il sert (pages, appareils)",
    structures_ajoutees: "repère(s) {s}", structure_modifiee: "repère {s} modifié",
    structure_inutilisee: "inutilisé", monter_structure: "Monter", descendre_structure: "Descendre",
    supprimer_structure: "Supprimer le repère", r_structure_utilisee: "Repère utilisé (pages, appareils…) : il ne se supprime pas",
    supprimer_structure_texte: "Supprimer le repère de structure {s} ?", structure_supprimee: "repère {s} supprimé",
    trier_structures: "Trier", structures_triees: "Repères triés par code",
    nettoyer_structures: "Supprimer les inutilisés", aucune_structure_inutilisee: "Aucun repère inutilisé",
    nettoyer_structures_texte: "Supprimer les {n} repère(s) qu'aucune page ni aucun appareil n'utilise ?\n{s}",
    structures_supprimees: "{n} repère(s) supprimé(s)",
    a_renommer_projet: "Renommer le projet…", projet_renomme: "Projet renommé {c}",
    a_supprimer_projet: "Supprimer le projet…", r_droit_supprimer_projet: "Droit « Supprimer un projet » requis",
    supprimer_projet_texte: "Le projet {c} « {t} » sera supprimé définitivement : {p} page(s), {a} appareil(s), {r} révision(s), {n} objet(s) en tout. Cette suppression ne s'annule pas.",
    supprimer_projet_confirmation: "Retaper le code du projet ({c}) pour confirmer", projet_supprime: "Projet {c} supprimé",
    a_passer_standard: "Passer au standard actif…", standard_a_jour: "Le projet suit déjà le standard actif ({v})",
    standard_passage: "Standard du projet : {de} → {vers}", standard_passe: "Projet passé au standard {v}",
    a_cadre_structure: "Cadre de structure", cadre_structure_aide: "Les appareils créés dans le cadre prennent cette structure à la place de celle de la page (aspects donnés seulement, sans &).",
    aide_cadre_structure: "Cliquer le coin haut gauche, puis le coin opposé, puis saisir la structure · Échap annule",
    nouvelle_page_titre: "Nouvelle page", structure_aide: "Repères existants proposés ; un repère nouveau se crée dans le panneau Structures",
    seulement_implantation: "page d'implantation seulement", seulement_garde: "page de garde seulement",
    page_existe: "la page {p} existe déjà",
    type_page_multipolaire: "multipolaire", type_page_unifilaire: "unifilaire", type_page_vue_ensemble: "vue d'ensemble",
    type_page_graphique: "graphique (dessin libre)", type_page_implantation: "implantation", type_page_garde: "page de garde",
    taille_sans_article: "sans article seulement (largeur × hauteur)", article_ou_taille: "Donner un article ou une taille",
    trait: "Trait", trait_continu: "continu", trait_tirets: "tirets", trait_mixte: "mixte", trait_pointille: "pointillé",
    pont_enfichable: "enfichable", pont_a_vis: "à vis (à étrier)", pont_fil: "fil", pont_general: "général", pont_commutable: "commutable",
    pont_ouvrir: "Ouvrir le pont commutable vers {b}", pont_fermer: "Fermer le pont commutable vers {b}",
    categorie_col: "Catégorie", adresse_automate_col: "Adresse API", cotes_permutes: "intérieur et extérieur permutés",
    borne_ouverte: "ouverte", borne_verrou: "verrou de commutation", accessoire_ligne: "accessoire",
    categorie_borne_passage: "passage", categorie_borne_sectionnable: "sectionnable", categorie_borne_commutation: "commutation",
    categorie_borne_diode: "diode", categorie_borne_fusible: "fusible", categorie_borne_terre: "terre (PE)",
    categorie_borne_neutre: "neutre (N)", categorie_borne_potentiel: "potentiel", categorie_borne_capteur: "capteur",
    categorie_bornes: "Catégorie", categorie_article: "celle de l'article", adresse_automate_bornes: "Adresse automate (vide : inchangée ; - : recherchée)",
    ouverte_bornes: "Borne sectionnable", ouverte_oui: "ouverte", ouverte_non: "fermée", verrou_bornes: "Verrou de commutation", verrou_oui: "posé", verrou_non: "retiré",
    accessoire_titre: "Accessoire alignable", accessoire_article: "Article (plaque d'extrémité, butée, cloison)", accessoire_position: "Position",
    accessoire_avant: "avant la borne", accessoire_apres: "après la borne", accessoire_nombre: "Nombre", accessoire_borne: "Borne",
    accessoires_ajoutes: "Accessoire {a} ajouté à {n} borne(s)", bornes_permutees: "Intérieur et extérieur permutés sur {n} borne(s)",
    accessoire_bornes: "Accessoire…", permuter_bornes: "Permuter int./ext.", retirer_accessoire: "Retirer l'accessoire",
    motif_bornes: "Motif de numérotation (L1;L2;N;PE, 1-12 — vide : nombre)", prefixe_numerotation: "Préfixe",
    pas_numerotation: "Pas", garder_terre: "Les bornes de terre (PE) gardent leur désignation",
    schema_numerotation: "Schéma de numérotation (L1;L2;L3;N;PE, 1-12 — vide : numéros)",
    a_borne_permuter: "Permuter intérieur / extérieur", a_borne_accessoire: "Ajouter un accessoire…", a_borne_ouverte: "Borne ouverte",
    a_accessoire_deplacer: "Attacher à une autre borne…", a_accessoire_retirer: "Retirer l'accessoire",
    broche_male: "mâle", broche_femelle: "femelle", broche_paire: "paire mâle-femelle", aucun_appariement: "(aucune : retirer l'appariement)",
    point_automate: "Point {p}", traiter_message: "Message traité",
    mode_numerotation: "Numéroter", mode_liaisons_manquants: "seulement les liaisons sans numéro",
    mode_liaisons_tout: "tout renuméroter (les numéros automatiques sont retirés)",
    mode_reperes_manquants: "seulement les repères à attribuer, hors syntaxe ou en double", mode_reperes_tout: "tous les repères (sauf ceux posés à la main)",
    mode_affecter_manquants: "seulement les conducteurs non affectés", mode_affecter_tout: "tout réaffecter (les affectations automatiques sont retirées)",
    pages_numerotation_aide: "Vide : tout le projet ; sinon des numéros séparés par des virgules (21, 22)",
    creer_revision: "Nouvelle révision", figer_revision: "Figer la révision", viser_revision: "Viser…", viser: "Viser",
    evenement: "Événement", evenement_brouillon: "brouillon (état de travail)", evenement_validation: "validation (visas, erreurs traitées)",
    evenement_refonte: "refonte", brouillon_ouvert: "une révision est déjà ouverte : la figer d'abord", aucun_brouillon: "aucune révision ouverte",
    revision_ouverte: "révision {i} ouverte", confirmer_figer: "Figer la révision {i} « {d} » ? Son instantané ne changera plus.",
    revision_figee: "Révision {i} figée", bilan_constats: "{e} erreur(s), {a} avertissement(s), {i} info(s), dont {t} traité(s)",
    revision: "Révision", etape_visa: "Visa",
    tous_visas: "tous les visas de cette révision sont apposés", visa_appose: "visa {e} apposé sur {i}",
    vue_ensemble_automate: "Vue d'ensemble…", aucune_page_vue_ensemble: "aucune page de vue d'ensemble : en créer une (+ Page, type vue d'ensemble)",
    cote_points: "Bord des points", vue_ensemble_automate_titre: "Vue d'ensemble automate {r}",
    aide_page_verrouillee: "clic : sélectionner · PgUp/PgDn : pages · Alt+glisser : déplacer la vue",
    projet: "Projet", page_precedente: "Page précédente (PgUp)", page_suivante: "Page suivante (PgDn)", touche_supprimer: "Suppr", nuages_revision: "Nuages de révision",
    acc_sur_rail: "rail {r}", acc_source: "accessoire de {s}", aide_implanter_porte: "Cliquer sur la vue de porte pour placer {f} ({d} mm) · Échap annule", aide_implanter_libre: "Cliquer sur la page pour placer {f} ({d} mm) · Échap annule",
    gravite_erreur: "erreur", gravite_avertissement: "avertissement", gravite_info: "info", titre_document: "tableau — éditeur de pages",
    // Barre de menus, registre d'actions, recherche (refonte de l'interface, étapes 1 et 2)
    menu_fichier: "Fichier", menu_edition: "Édition", menu_affichage: "Affichage", menu_insertion: "Insertion", menu_projet: "Projet",
    menu_outils: "Outils", menu_fenetre: "Fenêtre", menu_aide: "Aide", menu_principal: "Menu principal", outils_page: "Outils de la page",
    a_nouveau_projet: "Nouveau projet…", a_ouvrir_projet: "Ouvrir un projet…", a_ouvrir: "Ouvrir", a_projets_recents: "Projets récents",
    a_aucun_recent: "Aucun projet récent", a_accueil: "Accueil", a_nouvelle_page: "Nouvelle page…", a_supprimer_page: "Supprimer la page…",
    a_importer: "Importer", a_importer_dxf: "DXF dans la page…", a_fusionner_xml: "Fusionner un projet XML…", a_exporter: "Exporter",
    a_exporter_pdf: "PDF du projet", pdf_signets: "Signets des pages", pdf_signets_structure: "par structure", pdf_signets_type: "par type de page", pdf_signets_plat: "à plat", pdf_zoom: "Zoom au saut vers un objet", pdf_zoom_hauteur: "Hauteur de la vue (mm)", pdf_signets_appareils: "Signets par appareil (vers chaque représentation)", pdf_documents: "Copier les documents liés à côté du PDF (zip)", pdf_pdfa: "Format d'archivage PDF/A (PDF/A-2b)", pdf_pdfa_documents: "PDF/A : les documents liés ne sont pas copiés dans ce format", pdf_documents_faits: "zip téléchargé : {n} document(s) lié(s) copié(s)", pdf_documents_manquants: "non copié(s), lien gardé : {l}", exporter_pdf_court: "Exporter PDF", a_exporter_dxf: "DXF de la page", a_exporter_listes: "Listes du profil",
    a_exporter_glb: "Modèle 3D glTF (.glb)", a_exporter_step: "Modèle 3D STEP (.step)", a_usinages: "Usinages…",
    a_remplacer_symbole: "Remplacer le symbole…", nouveau_symbole: "Nouveau symbole", r_un_symbole: "Aucun autre symbole pour cette fonction",
    symbole_remplace: "{r} : symbole {a} remplacé par {b}", symbole_remplace_a: "{r} : symbole {a} remplacé par {b}, variante A (variante {v} non admise)",
    a_renommer_repere: "Renommer le repère…", repere_identifiant: "Repère (dans sa structure)", repere_renomme: "{a} renommé {n}",
    a_echanger_reperes: "Échanger les repères", reperes_echanges: "Repères échangés : {a} ↔ {b}", r_deux_appareils: "Choisir deux appareils",
    op_echanger: "Échanger les repères de", op_nouvelle_fonction: "Nouvelle fonction",
    a_nouvelle_fonction: "Nouvelle fonction…", nf_definition: "Définition de fonction", nf_nom: "Nom (vide : celui de la définition)",
    nf_designation: "Désignation (facultative)", fonction_ajoutee: "{r} : fonction {f} ajoutée, non placée", graphique_court: "graph.",
    a_selection_appareils: "Sélection d'appareils…", sa_article: "Article", sa_exacte: "mêmes fonctions", sa_couvre: "+{n} fonction(s) libre(s)",
    sa_groupe: "même groupe", sa_besoins: "Fonctions de l'appareil : {b}", sa_aucun: "Aucun article ne convient aux fonctions de {r}",
    sa_actuel: "actuel", a_representation_graphique: "Représentation graphique", prop_graphique: "Représentation graphique",
    op_renommer: "Renommer", a_exporter_pdf_page: "PDF de la page",
    a_annuler_quoi: "Annuler : {o}", a_retablir_quoi: "Rétablir : {o}", r_rien_a_annuler: "Rien à annuler",
    r_rien_a_retablir: "Rien à rétablir", annule: "Annulé : {o}", retabli: "Rétabli : {o}",
    commentaire: "Commentaire", commentaire_rectangle: "Commentaire en rectangle", commentaire_polygone: "Commentaire en polygone",
    aide_commentaire: "Cliquer où poser le commentaire · Échap annule", aide_commentaire_rectangle: "Cliquer deux coins · Échap annule",
    aide_commentaire_polygone: "Cliquer les sommets · double-clic ou Entrée termine · Échap annule",
    a_commentaire: "Commentaire", a_commentaires_menu: "Commentaires", a_commentaires: "Commentaires…",
    a_importer_commentaires: "Commentaires d'un PDF relu…", importer_commentaires_titre: "Reprendre les annotations d'un PDF relu comme commentaires",
    a_supprimer_commentaires: "Supprimer les commentaires…", r_sans_commentaire: "Aucun commentaire dans le projet",
    a_commentaire_proprietes: "Propriétés du commentaire…", a_commentaire_repondre: "Répondre…", a_commentaire_aller: "Aller au commentaire",
    a_commentaire_supprimer: "Supprimer le commentaire", a_etat_relecture: "État de relecture", sel_commentaire: "Commentaire",
    commentaires_titre: "Commentaires", commentaire_texte: "Texte", commentaire_de: "Commentaire de {a}",
    commentaire_dates: "Créé le {c} · modifié le {m}", commentaire_pdf: "importé d'un PDF", commentaire_reponse: "Réponse",
    etat_relecture: "État de relecture", tous_etats: "Tous", commentaires_resume: "{n} commentaire(s) sur {t}", n_reponses: "{n} réponse(s)",
    aucun_commentaire: "Aucun commentaire", commentaires_importes: "{i} commentaire(s) importé(s), {s} déjà importé(s), {h} hors des pages du projet",
    remplacer_commentaires_pdf: "Remplacer les commentaires importés d'un PDF auparavant (sinon : ajouter)",
    confirmer_supprimer_commentaires: "Supprimer les {n} commentaire(s) {q} ?", commentaires_etat: "à l'état « {e} »", commentaires_projet: "du projet",
    commentaires_supprimes: "{n} commentaire(s) supprimé(s)", polygone_trois_sommets: "Un polygone a trois sommets au moins",
    relecture_aucun: "Sans état", relecture_en_cours: "En cours", relecture_accepte: "Accepté", relecture_rejete: "Rejeté",
    relecture_annule: "Annulé", relecture_termine: "Terminé",
    decrire_page: "Description de la modification…", decrire_page_aide: "Vide : la description de la révision ({d}).",
    description_page: "Description de la modification de la page", motif_modification: "Motif de la modification",
    page_decrite: "page {p} : description de la modification enregistrée", motif_page: "motif : {m}",
    op_ajouter: "Ajouter", op_supprimer: "Supprimer", op_deplacer: "Déplacer", op_pivoter: "Pivoter", op_modifier: "Modifier",
    op_coller: "Coller", op_couper: "Couper", op_dupliquer: "Dupliquer", op_page: "la page {p}",
    op_fusionner: "Fusionner", op_importer: "Importer", op_numeroter: "Numéroter", op_copier: "Copier", op_cli: "{o} (ligne de commande)",
    r_presse_papiers_vide: "Presse-papiers vide", r_rien_a_copier: "Aucun objet sélectionné sur la page",
    a_mode_insertion: "Mode d'insertion…", mode_insertion_texte: "Repères des appareils collés",
    mode_insertion_mode: "Mode", insertion_inchanges: "Ne pas modifier", insertion_numeroter: "Numéroter",
    insertion_marquer: "Numéroter avec marque « ? »", format_numerotation: "Format de numérotation",
    numerotes_tous: "Tous les types d'appareils", numerotes_appareils: "Appareils généraux", numerotes_borniers: "Borniers",
    numerotes_fiches: "Fiches", numerotes_cables: "Câbles", numeroter_prefixe: "Numéroter le préfixe s'il existe",
    numeroter_prefixe_aide: "Numéroter seulement : 3K1 devient 4K1 au lieu de 3K2 (syntaxe de repère à préfixe)",
    toujours_ce_mode: "Toujours utiliser ce mode", toujours_ce_mode_aide: "Ne plus demander ; Édition › Mode d'insertion… pour changer",
    aide_coller: "Cliquer sur la page pour poser {n} objet(s) (coin haut gauche) · Échap annule",
    a_ligne_rapport: "Ligne de nomenclature", ligne_rapport: "Ligne", ligne_n: "ligne {n}",
    aucune_ligne_rapport: "{r} n'est sur aucune page de rapport (actualiser les rapports)", ligne_rapport_visee: "{r} : ligne {n}",
    copie: "{n} objet(s) copié(s)", coupe: "{n} objet(s) coupé(s)", colle: "{n} objet(s) collé(s)",
    duplique: "{n} objet(s) dupliqué(s)", renumerote_liste: "renuméroté : {l}", non_copies: "{n} non copié(s) (points de boîte, bords de macro, accessoires)",
    tout_selectionne: "{n} objets sélectionnés", a_pas_grille: "Pas de la grille", pas_grille: "{d} mm",
    grille_titre: "Grille de {d} mm : les points posés s'y accrochent", etat_grille_menu: "Grille et accrochage",
    a_annuler: "Annuler", a_retablir: "Rétablir", a_couper: "Couper", a_copier: "Copier", a_coller: "Coller", a_dupliquer: "Dupliquer",
    a_tout_selectionner: "Tout sélectionner", a_outil_supprimer: "Supprimer au clic", a_edition_masse: "Édition en masse…",
    a_rechercher: "Rechercher…", a_zoom_avant: "Zoom avant", a_zoom_arriere: "Zoom arrière", a_zoom_ajuster: "Ajuster à la fenêtre",
    a_grille: "Grille", a_vue_3d: "Vue 3D de l'armoire", a_page_precedente: "Page précédente", a_page_suivante: "Page suivante",
    a_langue: "Langue", langue_fr: "Français (FR)", langue_de: "Allemand (DE)", langue_en: "Anglais (EN)",
    a_theme: "Thème", theme_clair: "Clair", theme_sombre: "Sombre", theme_systeme: "Celui du système", theme_choisi: "Thème : {t}",
    vide_page_titre: "Aucune page ouverte", vide_page_aide: "Choisissez une page dans l'arborescence du projet, à gauche.",
    vide_projet_titre: "Ce projet n'a pas encore de page", vide_projet_aide: "Créez la première page : Fichier › Nouvelle page…",
    vide_constats_titre: "Aucun constat", vide_constats_aide: "Le projet passe toutes les règles du schéma de vérification choisi.",
    vide_constats_masques: "Tous les constats sont traités et masqués.",
    a_t: "Dérivation en T", a_potentiel: "Définition de potentiel", a_definition_liaison: "Définition de liaison", a_implantation: "Implantation",
    a_nouvel_appareil: "Nouvel appareil…", a_macro: "Insérer une macro…", a_structures: "Repères de structure…", a_revisions: "Révisions…",
    a_rapports: "Rapports…", a_numeroter_reperes: "Numéroter les repères…", a_numeroter_liaisons: "Numéroter les liaisons…",
    a_creer_projet_base: "Créer un projet de base…", projet_base_aide: "Le projet (pages, structure, appareils, rapports) écrit dans le dossier du profil : « Nouveau projet depuis un modèle » le propose.",
    nom_projet_base: "Nom du projet de base", modele_base: "Projet de base {b} ({p})", modele_copie: "Copie de {c} — {t}",
    a_proprietes_projet: "Propriétés du projet…",
    proprietes_projet_aide: "Propriétés libres lues par le cartouche et les rapports ; une valeur vidée retire la propriété.", nouvelle_propriete: "Nouvelle propriété", nouvelle_propriete_indication: "nom, par ex. client", valeur_propriete: "Valeur", projet_modifie: "Propriétés du projet {c} enregistrées",
    proprietes_projet_texte: "Code : {c}\nTitre : {t}\nProfil : {p}\nLangue : {l}\nPages : {n}\nAppareils : {a}",
    a_controles: "Contrôles et schéma de vérification…", a_traduire: "Traduire le projet", a_traduction_saisie: "Traduire à la saisie", traduction_saisie_active: "Traduction à la saisie activée pour ce projet", traduction_saisie_inactive: "Traduction à la saisie désactivée pour ce projet", a_comparer: "Comparer des révisions…",
    a_atelier: "Atelier d'articles…", a_administration: "Utilisateurs et rôles…", a_panneau_gauche: "Panneau gauche", a_panneau_droit: "Panneau droit",
    a_navigateurs: "Navigateurs", a_nav_appareils: "Navigateur d'appareils", a_reinitialiser_disposition: "Réinitialiser la disposition",
    a_raccourcis: "Raccourcis clavier", a_documentation: "Guide d'utilisation", a_a_propos: "À propos de tableau",
    aide_fenetre: "Aide sur cette fenêtre (F1)",
    a_propos_texte: "tableau {v}\nLogiciel libre (licence AGPL-3.0 ou ultérieure) de schémas électriques et de fabrication d'armoires, sur le modèle d'EPLAN Electric P8 et Pro Panel.\nCode source : https://github.com/Kexii-dev/tableau",
    a_pivoter: "Pivoter", a_miroir: "Miroir", a_variante_suivante: "Variante suivante", a_representation_externe: "Représentation externe",
    a_creer_macro: "Créer la macro", a_rattacher_macro: "Rattacher à une macro…", rattacher_macro_texte: "Le contenu choisi a été posé avant le lien avec sa macro : rattaché, il se mettra à jour avec elle (Macros insérées › Mettre à jour).", rattacher_variante_bord: "celle du bord de macro", rattacher_variante_page: "la première du type de page", rattacher_apercu: "Macro {m}, variante {v}, point d'insertion ({x} ; {y}) : {o} objet(s), {n} appareil(s) retrouvé(s).", rattacher_non_retrouves: "Non retrouvé(s), créé(s) à la mise à jour : {l}.", rattacher: "Rattacher", macro_rattachee: "Contenu rattaché à la macro {m} : à mettre à jour dans Macros insérées", a_modifier_bord: "Nom et variante du bord…", a_affecter_bord: "Affecter des objets au bord",
    r_lecture: "Projet en lecture seule", r_page_verrouillee: "Page verrouillée par {q}", r_reserve: "Réservé par {q}", r_page_lecture: "Page en lecture seule",
    r_indisponible: "Pas encore disponible dans tableau", r_sans_projet: "Aucun projet ouvert", r_sans_page: "Aucune page ouverte", r_accueil: "Écran d'accueil : ouvrir le projet d'abord",
    r_implantation: "Sur une page d'implantation seulement", r_selection_liste: "Choisir des appareils ou des câbles dans la vue liste d'un navigateur",
    r_sans_selection: "Rien n'est sélectionné", r_premiere_page: "Première page", r_derniere_page: "Dernière page",
    r_sans_listes: "Le profil ne définit aucune liste", r_bord_ou_boite: "Sélectionner un bord de macro ou une boîte noire", r_bord: "Sélectionner un bord de macro",
    touche_ctrl: "Ctrl", touche_maj: "Maj", touche_page_prec: "PgUp", touche_page_suiv: "PgDn", touche_entree: "Entrée", touche_echap: "Échap",
    recherche_indication: "Rechercher…", aide_f1: "F1 : aide", recherche_aucun: "Aucun résultat",
    recherche_appareil: "Appareil · {p}", recherche_filtrer: "Filtrer les appareils : {f}", raccourci_menus: "Barre de menus (puis flèches, Entrée, Échap)",
    raccourci_echap: "Quitter l'outil, fermer un menu", raccourci_touche: "Touche", raccourci_action: "Commande",
    raccourcis_aide: "Les lettres seules agissent sur la page ; sur un objet sélectionné, R, M, Tab, E, D, O, V et Suppr le modifient.",
    // Barre d'outils, barre d'état, panneaux, dialogues (refonte de l'interface, étapes 3 et 4)
    onglet_projet: "Projet", onglet_navigateurs: "Navigateurs", onglet_macros: "Macros", pages_projet: "Pages du projet",
    nouvelle_page_plus: "+ Nouvelle page", vues_projet: "Vues du projet", macro_insertion: "Insérer une macro",
    panneau_gauche_nom: "Panneau du projet", panneau_droit_nom: "Panneau des propriétés", proprietes: "Propriétés",
    nouvel_appareil_aide: "Crée un appareil depuis un article du catalogue. Repère vide : le suivant libre est proposé.",
    revision_projet: "Révision du projet", rapports_projet: "Rapports du projet", nouveau_rapport: "Nouveau rapport",
    a_ouvrir_implantation: "Implantation de l'armoire",
    r_sans_implantation: "Aucune page d'implantation — créez-en une avec Nouvelle page…, type « implantation »",
    creer_implantation: "Aucune page d'implantation — cliquer pour en créer une",
    fam_points_liaison: "Points de liaison", fam_points_definition: "Points de définition", autres_outils: "{f} : choisir l'outil",
    actualiser_rapports_titre: "Regénère les pages de tous les rapports d'après le schéma", outils_page_type: "Outils de la page ({p})",
    barre_schema: "schéma", barre_implantation: "implantation", barre_garde: "page de garde", barre_rapport: "rapport",
    g_fichiers: "Projet et pages", g_historique: "Historique", g_selection: "Sélection", g_liaisons: "Liaisons", g_appareils: "Appareils et macros",
    g_dessin: "Dessin libre", g_relecture: "Relecture", g_effacer: "Effacer", g_vue: "Vue", g_montage: "Armoire et plaque", g_cablage: "Rails et câblage", g_fils: "Fils",
    barre_etat: "Barre d'état", poignee_gauche: "Largeur du panneau du projet", poignee_droite: "Largeur du panneau des propriétés",
    largeur_px: "{l} pixels", etat_aucune_page: "Aucune page", etat_page: "{p} · {i}/{n}", etat_page_titre: "Pages du projet : clic pour les voir",
    etat_accrochage: "Accrochage {d} mm", etat_accrochage_titre: "Les points posés s'accrochent à une grille de {d} mm",
    etat_curseur: "X {x} · Y {y} mm", etat_curseur_vide: "X — · Y — mm",
    etat_curseur_titre: "Position du pointeur sur la page (mm ; mm réels sur une implantation)", etat_zoom: "{z} %",
    etat_zoom_nom: "Zoom {z} % : changer", etat_zoom_titre: "Zoom (100 % : taille réelle de la page)", nom_outil_placer: "Placer un symbole",
    nom_outil_implanter: "Implanter un appareil", nom_outil_macro: "Insérer une macro", nom_outil_coller: "Coller", nom_outil_blindage: "Blindage",
    etat_selection: "Sélection : {o}", etat_sans_constat: "Aucun constat", etat_controles: "{e} erreur(s), {a} avertissement(s)",
    etat_controles_ok: "Aucune erreur ni avertissement", etat_controles_titre: "Clic : ouvrir les contrôles", etat_lecture: "Lecture seule",
    etat_lecture_titre: "Projet en lecture seule : rien ne peut être modifié", etat_ecriture: "Écriture",
    etat_ecriture_titre: "Projet en écriture : chaque modification est enregistrée aussitôt", etat_verrouillee: "Verrouillée par {q}",
    etat_enregistrement: "Enregistrement…", etat_non_enregistre: "Non enregistré", etat_enregistre: "Enregistré",
    etat_enregistre_titre: "Toutes les modifications sont enregistrées sur le serveur", etat_enregistre_le: " (dernière à {h})",
    type_page_rapport: "rapport", prop_repere: "Repère", prop_nom: "Nom", prop_type: "Type", prop_echelle: "Échelle", prop_formulaire: "Formulaire",
    prop_indice: "Indice de révision", prop_rang: "Position", prop_aucune_selection: "Cliquer un objet de la page pour voir ses propriétés.",
    prop_touches_selection: "R tourner · M miroir · Tab variante · E, D, O selon l'objet · Suppr supprimer", prop_fonction: "Fonction",
    prop_representation: "Représentation", prop_points: "Points de connexion", prop_externe: "Représentation externe", prop_general: "Général",
    prop_renvois: "Renvois", prop_article: "Article", prop_aucun_renvoi: "Aucune autre représentation de l'appareil.",
    prop_sans_article: "Aucun article", prop_designation_objet: "Désignation", prop_taille: "Taille", prop_voir_schema: "Voir dans le schéma ({p}) →", prop_voir_implantation: "Voir dans l'implantation ({p}) →",
    sel_placement: "Symbole", sel_liaison: "Point de liaison", sel_ligne_liaison: "Ligne de liaison", sel_interruption: "Point d'interruption",
    sel_definition: "Définition de potentiel", sel_definition_liaison: "Définition de liaison", sel_objet: "Objet graphique",
    sel_boite_noire: "Boîte noire", sel_point_appareil: "Point de connexion", sel_definition_cable: "Définition de câble", sel_blindage: "Blindage",
    sel_implantation: "Appareil implanté", sel_objet_implantation: "Objet d'implantation", sel_accessoire_implantation: "Accessoire",
    sel_bord_macro: "Bord de macro", titre_nouvel_appareil: "Nouvel appareil",
    // Refonte, étapes 5 et 6 : menus contextuels, onglets des pages, écran d'accueil
    menu_contextuel_de: "Menu de {o}", n_objets: "{n} objets", n_appareils: "{n} appareils", n_cables: "{n} câbles", n_ports: "{n} ports",
    a_proprietes: "Propriétés…", a_modifier_appareil: "Propriétés de l'appareil…", a_changer_article: "Changer d'article…",
    a_aller_a: "Aller à", a_aller_au_symbole: "Aller au symbole", a_dans_navigateur: "Dans le navigateur d'appareils ({r})",
    a_variante: "Variante", variante_n: "Variante {v}", a_renvois_croises: "Renvois croisés…", a_renvoi_paire: "Renvoi de paire",
    a_nb_conducteurs: "Nombre de conducteurs…", a_taille_boite: "Taille de la boîte…", a_point_boite: "Nouveau point de connexion…",
    a_symbole_boite: "Symbole dans la boîte…", a_representation_noeud: "Représentation du nœud…", a_ordre_noeud: "Ordre de câblage suivant",
    a_cle_interruption: "Renommer l'interruption…", a_modifier_texte: "Modifier le texte…", a_style_trait: "Trait…", a_ouvrir_lien: "Ouvrir le lien",
    a_modifier_point: "Renommer le point…", a_connexion_externe: "Connexion externe", a_source_etoile: "Source d'étoile", a_tous_renvois: "Afficher tous les renvois", a_ouvrir_cable: "Ouvrir le câble",
    a_affecter_cable: "Affecter les conducteurs…", a_changer_article_cable: "Changer l'article du câble…", a_reglages_cable: "Réglages du câble…", a_generer_cables: "Générer les câbles…", a_supprimer_cables_auto: "Supprimer les câbles automatiques…", generer_cables_titre: "Générer les câbles", generer_pages: "Pages (vide : tout le projet) :", generer_pages_aide: "Noms séparés par des virgules ; seules les connexions qui changent de lieu de montage (+S01 → +FELD) sont câblées", generer_article: "Article (vide : choisi) :", generer_completer: "Seulement compléter les câbles existants", cables_generes: "{c} câble(s) créé(s), {k} complété(s), {l} connexion(s) laissée(s)", cables_laisses: "Laissées : {l}", supprimer_cables_auto_texte: "Supprimer les {n} câble(s) générés automatiquement ({l}) ? Les câbles manuels restent.", aucun_cable_auto: "Aucun câble généré automatiquement", cables_auto_supprimes: "{n} câble(s) automatique(s) supprimé(s)", section_alternative: "Section alternative (14 AWG) :", section_alternative_info: "alt. {s}", cable_automatique: "Généré automatiquement", cable_automatique_info: "automatique",
    a_voir_implantation: "Voir dans l'implantation", a_voir_schema: "Voir dans le schéma", a_accessoires_proposes: "Accessoires proposés…",
    a_dimensions_objet: "Dimensions…", a_article_objet: "Changer l'article…", a_accessoire_rail: "Accessoire de rail…", a_potentiel_proprietes: "Propriétés du potentiel…",
    a_surligner_potentiel: "Surligner le potentiel", a_potentiel_navigateur: "Ouvrir dans le navigateur des potentiels",
    a_supprimer_segment: "Supprimer le segment", a_quitter_outil: "Terminer l'outil", a_proprietes_page: "Propriétés de la page…",
    a_inserer: "Insérer", a_ouvrir_page: "Ouvrir", a_ouvrir_page_onglet: "Ouvrir dans un nouvel onglet", a_renommer_page: "Renommer…",
    a_couper_pages: "Couper les pages", a_copier_pages: "Copier les pages", a_coller_pages: "Coller les pages…",
    a_numeroter_pages: "Numéroter les pages…", r_presse_pages_vide: "Aucune page copiée ou coupée", r_couper_autre_projet: "Des pages coupées ne se collent que dans leur projet : copiez-les pour les reprendre dans un autre projet", pages_autre_projet: "pages du projet {p}",
    r_page_rapport_seule: "Une page de rapport naît de son rapport",
    pages_en_presse: "{n} page(s) {m} : Coller les pages sur une structure ou une page de l'arborescence",
    pages_mode_copiees: "copiée(s)", pages_mode_coupees: "coupée(s)", pages_choisies_n: "{n} page(s) choisie(s) (Maj+clic)",
    proprietes_page_titre: "Propriétés de la page {p}", cartouche_page: "Cadre (cartouche)",
    proprietes_libres: "Propriétés libres", proprietes_libres_aide: "nom=valeur, séparées par « ; » (nom= : retirée)",
    appareils_suivent: "Les appareils de la page suivent sa structure", page_proprietes_ecrites: "Page {p} modifiée",
    appareils_suivis: "Appareils qui ont suivi : {l}", type_page_aide: "Le type ne change que sur une page sans contenu de schéma",
    numeroter_pages_titre: "Numéroter les pages", portee_pages: "Pages", portee_selection: "Pages choisies ({n})",
    portee_structure: "Structure {s}", portee_projet: "Tout le projet", debut_numero: "Valeur de départ", pas_numero: "Pas",
    garder_intervalle: "Garder l'intervalle", garder_intervalle_aide: "1, 2, 3, 8 depuis 2 → 2, 3, 4, 9 (le pas est ignoré)",
    garder_texte: "Garder le texte", sous_pages: "Sous-pages (10a, 10.1)", sous_pages_garder: "Garder",
    sous_pages_numeroter: "Numéroter à la suite", sous_pages_principales: "Changer en pages principales",
    par_structure: "Par structure", apercu_resultat: "Aperçu du résultat",
    apercu_pages_titre: "Aperçu : {n} page(s), {c} changée(s)", apercu_conflit: "* nom déjà pris : rien n'est écrit tant qu'il en reste",
    apercu_bloquee: "× page qui ne peut pas être écrite (verrouillée par un autre utilisateur, ou hors de vos droits) : la validation serait refusée. Retirez ces pages ou choisissez « Pages choisies » sans elles dans l'arborescence.",
    apercu_retirer_bloquees: "Retirer les {n} page(s) bloquée(s)",
    pages_numerotees: "{n} page(s) numérotée(s)", coller_pages_titre: "Coller {n} page(s) : adapter la structure",
    structure_cible: "Structure d'arrivée", structure_cible_aide: "Ses aspects remplacent ceux de chaque page (=A2 : =A1+S01 → =A2+S01)",
    premier_numero: "Premier numéro", premier_numero_aide: "Vide : à la suite de la structure (copie) ou numéro gardé (déplacement)",
    numeros_pages: "Numéros, un par page", numeros_pages_aide: "Séparés par des virgules, dans l'ordre des pages ; vide : par le premier numéro",
    insertion_nouveaux: "Renuméroter si le repère est pris", pages_collees: "{n} page(s) copiée(s)", pages_deplacees: "{n} page(s) déplacée(s)",
    repere_renumerotes: "renumérotés : {l}",
    a_nouvelle_page_avant: "Nouvelle page avant…", a_nouvelle_page_apres: "Nouvelle page après…", a_exporter_pdf_structure: "PDF de la structure",
    a_exporter_dxf_page: "DXF de la page", a_ouvrir_bornier: "Ouvrir le bornier", a_ouvrir_fiche: "Ouvrir la fiche", a_ouvrir_automate: "Ouvrir la carte", a_automates: "Automates", a_mnemoniques_auto: "Mnémoniques automatiques…", a_deplacer_es: "Déplacer les E/S…", a_importer_affectation: "Importer une liste d'affectation…", a_exporter_affectation: "Exporter la liste d'affectation", a_modifier_point_automate: "Modifier le point…", r_un_point_automate: "choisir un point automate",
    a_placer_page: "Placer sur la page", a_placer_implantation: "Placer sur l'implantation", a_ajouter_bornes: "Ajouter des bornes…",
    a_ajouter_broches: "Ajouter des broches…", a_ajouter_points: "Ajouter des points…", a_numeroter_selection: "Numéroter les repères…",
    a_edition_masse_objets: "Modifier les appareils…", a_supprimer_appareil: "Supprimer…", a_placer_fonction: "Placer",
    a_placer_boite_noire: "Placer en boîte noire", a_choisir_implantation: "Placer ou sélectionner", a_modifier_port_bus: "Données de bus du port…",
    a_relier_ports: "Relier les ports…", a_delier_ports: "Délier les ports…", a_borne_principale: "Borne principale", a_borne_reserve: "Borne de réserve",
    a_borne_pont: "Pont vers la borne suivante…", a_borne_monter: "Monter", a_borne_descendre: "Descendre", a_renumeroter_bornier: "Renuméroter le bornier",
    a_proprietes_bornes: "Propriétés des bornes…", a_supprimer_borne: "Supprimer la borne…", a_supprimer_broche: "Supprimer la broche…", a_aller_insertion: "Aller à la page", a_actualiser_insertion: "Mettre à jour",
    a_detacher_insertion: "Détacher…", a_onglet_suivant: "Onglet suivant", a_onglet_precedent: "Onglet précédent", a_fermer_onglet: "Fermer l'onglet",
    a_fermer_autres_onglets: "Fermer les autres onglets", a_deplacer_onglet_gauche: "Déplacer à gauche", a_deplacer_onglet_droite: "Déplacer à droite",
    a_menu_projet: "Projet ouvert", a_nouveau_depuis_modele: "Nouveau projet depuis un modèle…", a_importer_projet_xml: "Projet XML…",
    a_copier_projet: "Nouveau projet depuis celui-ci…", a_exporter_projet_xml: "Exporter le projet XML",
    r_sans_appareil: "Aucun appareil", r_sans_fonction: "Aucune fonction", r_vue_ensemble: "Pas sur une vue d'ensemble",
    r_une_variante: "Une seule variante admise", r_sans_potentiel: "Aucun potentiel", r_page_rapport: "Page de rapport (générée)",
    r_sans_structure: "Page sans structure", r_rien_a_placer: "Toutes les fonctions sont placées, ou pas de page de schéma ouverte",
    r_page_schema: "Ouvrir une page de schéma", r_deux_ports: "Choisir deux ports", r_deja_principale: "Déjà la borne principale",
    r_premiere_borne: "Première borne", r_derniere_borne: "Dernière borne", r_un_onglet: "Un seul onglet ouvert", r_premier_onglet: "Premier onglet",
    r_dernier_onglet: "Dernier onglet", r_aucun_projet_modele: "Aucun projet à copier", r_profil_sans_version: "Profil sans version active",
    potentiel_court: "Potentiel", potentiel_surligne: "Potentiel {p} surligné (Échap pour effacer)", aucun_accessoire_propose: "Aucun accessoire proposé",
    rien_a_implanter: "{r} : rien à placer (fonctions placées ou sans dimensions)", page_renommee: "Page {p} renommée",
    confirmer_supprimer_appareil: "Supprimer l'appareil {r}, ses fonctions et toutes leurs représentations ?",
    confirmer_supprimer_appareils: "Supprimer {n} appareils ({r}), leurs fonctions et toutes leurs représentations ?",
    appareils_supprimes: "{n} appareil(s) supprimé(s)", confirmer_supprimer_borne: "Supprimer la borne {r} (tous ses étages), ses symboles et ses ponts ?",
    confirmer_supprimer_broche: "Supprimer la broche {r} et ses symboles ?", borne_supprimee: "Borne {r} supprimée", broche_supprimee: "Broche {r} supprimée", etat_selection_multiple: "{n} objets sélectionnés (Maj+clic : ajouter ou retirer)",
    raccourci_contextuel: "Menu contextuel de la sélection ou de l'élément actif", touche_menu: "Menu", raccourci_clic: "clic",
    raccourci_selection_multiple: "Ajouter à la sélection ou en retirer", onglets_pages: "Pages ouvertes",
    onglet_aide: "Clic du milieu : fermer · glisser : déplacer · clic droit : menu",
    onglets_vide: "Aucune page ouverte : choisissez une page dans l'arborescence du projet.", nom_projet_aide: "Accueil, autre projet, propriétés", lecture_partielle: "Lecture limitée aux structures {s} : le reste du projet n'est pas affiché",
    recherche_projet: "Projet · {p}", importer: "Importer", importer_projet_xml_titre: "Importer un projet XML…",
    code_projet_vide: "Code du projet (vide : celui du fichier)", titre_projet_vide: "Titre (vide : celui du fichier)",
    projet_importe: "Projet {c} importé ({n} remarque(s))", modele_aide: "Un projet de base du profil, ou la copie complète d'un projet (pages, appareils, macros, révisions exclues), sous un nouveau code.",
    modele_source: "Modèle", projet_cree_depuis: "Projet {c} créé depuis {m}",
    accueil_bonjour: "Bonjour", accueil_bonjour_nom: "Bonjour {n}", accueil_sous: "Reprenez un projet ou démarrez-en un nouveau.",
    accueil_modele_sous: "Projet de base du profil ou copie d'un projet", accueil_importer_sous: "Fichier d'échange de projet (.xml)", accueil_profils: "Profils",
    accueil_profil_nouveau: "Nouveau projet dans le profil {p}", accueil_n_projets: "{n} projet(s)", accueil_recents: "Projets récents",
    accueil_tous: "Tous les projets", accueil_filtrer: "Filtrer les projets", accueil_vide: "Aucun projet pour l'instant : créez le premier.",
    accueil_retour: "Revenir au projet {p} →", accueil_pages: "{n} page(s)", accueil_modifie: "modifié {d}", accueil_par: "par {q}",
    accueil_ouvert: "Ouvert", accueil_sans_revision: "Sans révision", accueil_revision_figee: "Rév. {i}",
    accueil_revision_en_cours: "Révision {i} en cours", accueil_revision_brouillon: "Révision en cours", accueil_version: "tableau {v}",
    accueil_col_projet: "Projet", accueil_col_modifie: "Modifié", accueil_col_pages: "Pages", accueil_col_appareils: "Appareils",
    accueil_col_revision: "Révision",
    // Pose « symbole d'abord » et centre d'insertion
    a_inserer_symbole: "Symbole…", a_centre_insertion: "Centre d'insertion…", onglet_insertion: "Insertion",
    centre_insertion: "Centre d'insertion", ci_rechercher: "Chercher un symbole, un article ou une macro", ci_genre: "Afficher",
    ci_symboles: "Symboles", ci_articles: "Articles", ci_macros: "Macros", ci_favoris: "Favoris", ci_categorie: "Catégorie",
    ci_toutes: "Toutes", ci_favori: "Favori (ajouter ou retirer)", ci_vide: "Rien à afficher",
    ci_aide: "Cliquer sur un symbole ou un article (ou Entrée), puis sur la page, ou le glisser sur la page : l'appareil est créé à la pose avec le repère suivant. Chaque clic pose le suivant ; Échap termine.",
    ci_tout: "Tout", ci_aide_recherche: "Espace : et · | : ou · -mot : sans · * ? : jokers · \"texte exact\"",
    ci_page_schema: "Ouvrir une page de schéma pour poser un symbole", ci_proprietes: "Propriétés : {s}", ci_repere: "Repère",
    ci_repere_aide: "Proposé par la numérotation ; un repère existant ajoute la fonction à cet appareil", ci_texte_fonction: "Texte de fonction",
    ci_pose: "{r} posé · cliquer pour le suivant, Échap termine",
    aide_poser_symbole: "Cliquer sur la page pour poser {f} (nouvel appareil, repère proposé) · variante {v} (admises : {va}) · Tab variante suivante · R tourner · M miroir · Échap termine",
  },
  de: {
    nouvelle_page: "+ Seite", supprimer_page: "Seite löschen", selection: "Auswahl", angle: "Winkel", t: "T",
    interruption: "Unterbrechung", potentiel: "Potenzialdef.", definition_liaison: "Verbindungsdef.", texte: "Text",
    supprimer: "Löschen", ajuster: "Einpassen", appareils: "Betriebsmittel", controles: "Prüfungen", potentiels: "Potenziale",
    lecture_seule: "nur lesen", ecriture: "schreiben", aucun_projet: "Kein Projekt in der Datenbank.",
    numero_page: "Seitennummer:", nom_page: "Seitenname:", structure_page: "Struktur der Seite (=A1+S01):",
    confirmer_suppression_page: "Seite {p} mit ihrem Inhalt löschen? Die Betriebsmittel bleiben im Projekt, nicht platziert (Strg+Z stellt sie wieder her).",
    cle: "Unterbrechungsschlüssel (Potenzial- oder Verbindungsname):",
    pot_nom: "Potenzialname (leer = berechnet):", pot_tension: "Spannung (+24VDC, 230VAC…):", pot_nature: "Art:",
    pot_role: "Rolle (L1, N, PE, plus, moins, signal…):", dl_numero: "Verbindungsnummer (W1…):", dl_couleur: "Farbe:",
    dl_section: "Querschnitt (mm²):", texte_objet: "Text:", aucune_page: "Keine Seite: Seite anlegen.",
    aide_selection: "Klick: auswählen · ziehen: verschieben · Tab nächste Variante (Umschalt+Tab vorherige) · R drehen · M spiegeln · Entf löschen · Bild↑/Bild↓: Seiten",
    aide_placer: "Auf die Seite klicken, um {f} zu platzieren · Variante {v} (zulässig: {va}) · Tab nächste Variante · R drehen · M spiegeln · Esc bricht ab",
    aide_angle: "Klicken, um einen Winkel zu setzen ({d}) · R drehen", aide_t: "Klicken, um ein T zu setzen ({d}) · R drehen",
    aide_interruption: "Klicken, um eine Unterbrechung zu setzen (Verbindung nach: {d}) · R drehen",
    aide_potentiel: "Auf eine Verbindung klicken, um ein Potenzial zu definieren",
    aide_definition_liaison: "Auf eine Verbindung klicken, um Nummer, Farbe, Querschnitt zu definieren",
    hors_liaison: "Ein Definitionspunkt wird auf eine Verbindung gesetzt: auf eine Verbindungslinie klicken",
    aide_texte: "Klicken, um einen Text zu setzen", aide_supprimer: "Objekt anklicken, um es zu löschen",
    ligne_liaison: "Verbindungslinie",
    aide_ligne_liaison: "Einen Anschluss klicken, dann den anderen: sie müssen nicht fluchten (Verbindung zeichnen)",
    aide_ligne_liaison_fin: "Woanders klicken für einen Knick, auf den zweiten Anschluss zum Abschliessen (Doppelklick oder Enter: hier abschliessen) · Esc bricht ab",
    double: "Doppelabzweig", selection_symboles: "Symbolauswahl", symbole: "Symbol oder Symbolmakro", macro_symbole: "Symbolmakro {m}", aide_placer_macro: "Auf die Seite klicken, um {f} mit dem Symbolmakro {m} zu platzieren · Drehung {r}° · R drehen · Esc bricht ab", rotation_macro: "Drehung {r}° (R dreht)", autre_representation: "Das Makro {m} hat auch eine Darstellung {r} (Variante {v}). Mit denselben Betriebsmitteln verknüpft einfügen?", aide_autre_representation: "Auf eine Seite {r} wechseln und klicken, um die verknüpfte Darstellung zu platzieren", bornes_ecrasees: "Klemmenbezeichnungen überschrieben: {l}", interruptions_ecrasees: "Unterbrechungspunkte überschrieben: {l}", usage_bord: "Verwendung des Makrokastens", usage_definissant: "definierend (definiert die Variante)", usage_referencant: "referenzierend (Makro anderswo definiert)", rotation_insertion: "Drehung",
    aide_selection_noeud: " · O (Knoten): Verdrahtungsreihenfolge, nächste Ziele",
    aide_reperes_schema: "Hilfslinien: gestrichelt zu fluchtenden Anschlüssen, grün, wenn sie sich verbinden; rastet an nahen Fluchten ein · Alt: ohne Fangen",
    aide_selection_schema: " · Symbol ziehen: Hilfslinien zu fluchtenden Anschlüssen (grün: verbinden sich), Fangen (Alt: ohne Fangen)",
    ordre_noeud: "Reihenfolge am Knoten: {o}", ordre_lecture: "Lesereihenfolge",
    representation_noeud: "Darstellung des Knotens", representation_projet: "Projekteinstellung",
    representation_point: "Punkt", representation_t: "T", representation_t_seulement: "Nur T-Abzweig",
    modifier_potentiel: "Potenzial bearbeiten", pot_type: "Potenzialtyp (L1, N, PE, plus, moins…):",
    pot_couleur: "Farbe:", pot_section: "Querschnitt (mm²):",
    couleur_BK: "Schwarz", couleur_BN: "Braun", couleur_RD: "Rot", couleur_OG: "Orange", couleur_YE: "Gelb",
    couleur_GN: "Grün", couleur_BU: "Blau", couleur_VT: "Violett", couleur_GY: "Grau", couleur_WH: "Weiss",
    couleur_PK: "Rosa", couleur_GNYE: "Grün-Gelb",
    sans_symbole: "kein Symbol in der Bibliothek", aucun: "keine",
    schema_controle: "Prüfschema:", schema_standard: "aus dem Standard", traduire: "Übersetzen",
    traduction_faite: "{n} Text(e) übersetzt, {a} Segment(e) nicht im Wörterbuch",
    filtre_exemple: "-K1, :1, Spule…",
    segment: "Segment", casse_sortie: "Gross-/Kleinschreibung der Übersetzung", casse_dictionnaire: "gemäss Wörterbuch", casse_majuscules: "Grossbuchstaben", casse_minuscules: "Kleinbuchstaben", casse_initiale: "erster Buchstabe gross", respecter_casse: "Gross-/Kleinschreibung beachten", segment_standard: "Einstellung des Standards", segment_entree: "Gesamter Eintrag", segment_phrase: "Satz", segment_mot: "Wort",
    schema_controle_change: "Prüfschema: {s}",
    masquer_traites: "Erledigte ausblenden", traite: "erledigt", marquer_traite_court: "Als erledigt markieren",
    marquer_traite: "Als erledigt markieren: {m}", rouvrir_constat: "Wieder öffnen (erledigt)", rouvrir_constat_l: "Wieder öffnen, erledigt: {m}", commentaire_traite: "Kommentar (optional):",
    traite_par: "erledigt von {p} am {d}", message_traite: "Meldung erledigt", message_rouvert: "Meldung wieder offen",
    traites_masques: "{n} erledigte ausgeblendet",
    en_ligne: "Online-Prüfung",
    en_ligne_refus: "Eingabe verhindert",
    nouvel_appareil: "+ Betriebsmittel aus Artikel", article: "Artikel", structure: "Struktur", identifiant: "BMK (leer = Vorschlag)",
    libelle: "Bezeichnung", creer: "Anlegen", appareil_cree: "Betriebsmittel angelegt", article_requis: "Artikel wählen",
    bornes: "+ Klemmen", article_borne: "Klemmenartikel:", nombre_bornes: "Anzahl Klemmen:", aller: "Zur Seite {p}",
    haut: "oben", bas: "unten", gauche: "links", droite: "rechts", lecture_refusee: "Nur lesen",
    page_verrouillee: "Seite von {q} seit {h} gesperrt: nur lesen",
    reserve_par: "Von {q} reserviert: nur lesen",
    reserve_court: "reserviert von {q}",
    modifie_par: "{q} hat das Projekt geändert ({n} Objekt(e))", profil_modifie: "Projektprofil von {q} geändert: Makros neu gelesen",
    modifie_par_attente: "{q} hat das Projekt geändert: nach Ihrer Eingabe aktualisieren",
    recharger: "Aktualisieren",
    verrou_pris: "{q} hat {c} reserviert",
    verrou_rendu: "{c} ist wieder frei",
    aide_lecture: "Nur lesen · Klick: auswählen · Bild↑/Bild↓: Seiten · Alt+Ziehen: Ansicht verschieben",
    bornier: "Klemmleiste", ouvrir_bornier: "Klemmleiste", renumeroter: "Nummerieren", fermer: "Schliessen", rang: "Pos.",
    borne: "Klemme", niveau: "Etage", exterieur: "Extern", interieur: "Intern", potentiel_col: "Potenzial", ponts: "Brücken",
    reserve: "Reserve", plus_reserve: "Keine Reserve", pont_suivante: "Brücke ↓", supprimer_pont: "Brücke nach {b} löschen",
    monter: "Nach oben", descendre: "Nach unten", type_pont: "Brückentyp:",
    debut_numerotation: "Nummerieren ab:", garder_reserves: "Reserveklemmen behalten ihre Nummer",
    aucune_suivante: "Keine folgende Klemme auf derselben Etage",
    principale_col: "H/N", borne_principale: "Hauptklemme (trägt den Artikel)", borne_auxiliaire: "Nebenklemme",
    rendre_principale: "Zur Hauptklemme machen", article_bornes: "Artikel der markierten Klemmen",
    tout_cocher: "Alle markieren", aucune_cochee: "Mindestens eine Klemme markieren",
    article_des_bornes: "Artikel für {n} Klemme(n):", bornes_changees: "Artikel {a} an {n} Klemme(n) vergeben",
    proprietes_bornes: "Eigenschaften der markierten Klemmen", proprietes_des_bornes: "Eigenschaften von {n} Klemme(n)",
    changer_texte_borne: "Funktionstext ändern", texte_borne: "Funktionstext (leer: gelöscht)",
    reserve_bornes: "Reserve", inchangee: "unverändert", oui_reserve: "ja", non_reserve: "nein",
    points_bornes: "Anschlussbezeichnungen (alle, getrennt durch ¶ oder ; — leer: unverändert)", proprietes_libres_bornes: "Freie Eigenschaften (Name=Wert; Name=: entfernt)", article_masse: "Artikel (leer: unverändert; die Etagen folgen dem Artikel)",
    bornes_modifiees: "{n} Klemme(n) geändert", texte_col: "Text",
    numeroter_liaisons: "Verbindungen nummerieren", 
    liaisons_numerotees: "{n} Verbindung(en) nummeriert",
    numeroter_reperes: "Betriebsmittel nummerieren", 
    apercu_reperes: "{n} BMK neu zu nummerieren, {c} behalten:\n\n{liste}",
    aucun_repere: "kein BMK neu zu nummerieren ({c} behalten)", reperes_numerotes: "{n} BMK neu nummeriert",
    navigateur_cables: "Kabel-Navigator", navigateur_fiches: "Stecker-Navigator", navigateur_potentiels: "Potenzial-Navigator",
    aucun_cable: "kein Kabel", aucune_fiche: "kein Stecker", aucun_potentiel: "kein Potenzial",
    navigateur_bus: "Bus-Navigator", aucun_port_bus: "kein Busport", systeme_bus: "Bussystem",
    col_ordre_station: "Reihenfolge", col_carte: "Karte", col_port: "Port", sens_port: "Richtung", sens_entree: "Eingang", sens_sortie: "Ausgang",
    sens_aucun: "beide", maitre_bus: "Master", col_relie_a: "Verbunden mit", col_cable_bus: "Buskabel", relier_ports: "Verbinden",
    delier_ports: "Trennen", relier_deux_ports: "Zwei Ports zum Verbinden wählen", aucune_liaison_bus: "keine Busverbindung",
    delier_confirmer: "{n} Busverbindung(en) entfernen?", donnees_bus: "Busdaten", poles_point: "Pole",
    poles_aide: "Pole, durch Kommas getrennt ({d}: die Bezeichnung):", format_station: "der Station", cpu: "CPU",
    navigateur_automates: "SPS-Navigator", aucun_point_automate: "kein SPS-Anschluss", col_chassis: "Baugruppenträger",
    col_emplacement: "Steckplatz", col_voie: "Kanal", mnemoniques_auto: "Automatische symbolische Adressen",
    format_mnemonique: "Format ({nom}, {identifiant}, {repere}, {point}, {adresse}, {carte}):", remplacer_mnemoniques: "Eingegebene symbolische Adressen ersetzen",
    mnemoniques_auto_rapport: "{a} symbolische Adresse(n) geschrieben, {i} ignoriert, {c} im Konflikt", deplacer_es: "SPS-Ein-/Ausgänge verschieben",
    point_cible: "Zielanschluss:", toute_la_voie: "Ganzer Kanal", es_deplacees: "{n} Anschluss/Anschlüsse verschoben", choisir_un_point: "Einen SPS-Anschluss wählen",
    aucun_point_compatible: "kein anderer Anschluss mit gleichem Signaltyp", format_fichier: "Format:", importer_affectation: "Zuordnungsliste importieren",
    affectation_importee: "{a} angewendet, {i} ignoriert, {c} im Konflikt", affectation_conflits: "Konflikte: nichts wird geschrieben. Trotzdem schreiben, was passt?",
    modifier_point_automate: "Anschluss bearbeiten", voie: "Kanal",
    station: "Station", carte_cpu: "CPU der Station", format_station_libelle: "Adressformat der Station (von der CPU getragen):",
    carte_sans_station: "Karte ohne Station", changer_article: "Artikel tauschen",
    echanger_conducteur: "Verbindung mit dieser Ader tauschen", conducteurs_echanges: "Verbindungen der Adern {a} und {b} getauscht", position_hors_article: "— ohne Funktionsschablone behalten —",
    reseau_physique: "Physisches Netz", interface_bus: "Busschnittstelle", port_principal: "Hauptanschluss",
    col_origine: "Herkunft", origine_schema: "Schaltplan", origine_saisie: "Eingabe", noms_cpu: "CPU-Namen (durch Kommas getrennt):",
    changer_article_rapport: "{r} Anschlüsse übernommen, {t} überzählig (behalten), {m} erstellt. Artikel tauschen?", en_trop: "Überzählig",
    conducteurs_libres: "{n} frei von {t}", broches_n: "{n} Pin(s)", broches_libres: "{n} nicht platziert",
    bornes_n: "{n} Klemme(n)", non_place: "nicht platziert",
    boite_noire: "Black Box", aide_boite_noire: "Auf die Seite klicken, um die Black Box von {f} zu setzen (linke obere Ecke) · R: Seite der Anschlüsse ({d}) · Esc bricht ab",
    aide_boite_noire_vide: "Black Box: eine Funktion in der Betriebsmittelliste wählen",
    sans_symbole_bn: "kein Symbol in der Bibliothek: wird als Black Box gesetzt",
    designations_libres: "Freie Geräteanschlusspunkte (Bezeichnungen, durch Kommas getrennt):",
    taille_boite: "Breite × Höhe (mm):", nouveau_point: "Bezeichnung des neuen Anschlusses:", designation_point: "Bezeichnung des Anschlusses:",
    aide_selection_bn: " · Black Box: D Grösse, N neuer Anschluss, S Symbol in der Box · Anschluss: E Bezeichnung (SPS-Anschluss: Adresse und symbolische Adresse)",
    fonction_du_point: "Funktion des Betriebsmittels:", symbole_dans_boite: "Symbol in der Black Box",
    autre_appareil: "oder Funktion eines anderen Betriebsmittels (BMK, verschachtelt: -U1-H1):", reprise: "BMK-Übernahme",
    aide_reprise: "Klicken, um ein Symbol ohne BMK zu setzen: es übernimmt das BMK des Symbols links davon oder der Black Box",
    reprise_gardee: " · {s} beibehalten (H zum Ändern)",
    symbole_reprise: "Symbol (Code):", direction_reprise: "Suchrichtung:", reprise_gauche: "von links",
    reprise_dessus: "von oben", reprise_droite: "von rechts (GOST)", reprise_dessous: "von unten (GOST)",
    reprise_boites_seulement: "nur aus Kästen", raccordes: "angeschlossene Geräte als Quelle und Ziel verwenden (Stifte übersprungen)",
    appareil_inconnu: "Unbekanntes Betriebsmittel: {r}", raccordes_info: "Quelle und Ziel ohne Stifte", blindage_externe: "extern", aide_blindage_externe: "Darstellungsart extern: beidseitig angeschlossen, ihre Verbindung erscheint nicht in der Verbindungsliste",
    article_cable_rapport: "{c}: {r}", repris: "übernommen", crees: "erzeugt", retires: "entfernt", hors_article: "ohne Funktionsschablone behalten",
    fonction_dans_boite: "Dargestellte Funktion:", nouvelle_fonction: "(neue Funktion des Betriebsmittels)",
    symbole_nouvelle_fonction: "Symbolcode (neue Funktion):", nom_nouvelle_fonction: "Name der neuen Funktion:",
    macros: "Makros", macro: "Makro", variante: "Variante", jeu: "Wertesatz", inserer: "Einfügen", sans_jeu: "(keiner)", reprendre_adresses: "SPS-Adressen übernehmen",
    aide_macro: "Auf die Seite klicken, um das Makro {m} einzufügen (Einfügepunkt) · Esc bricht ab",
    valeur_variable: "Wert von {v} ({d}):", macro_inseree: "Makro {m} eingefügt: {n} Betriebsmittel", renumerote: "umnummeriert",
    aucune_macro: "kein Makro im Profil", macro_page: "Seite", macro_fenetre: "Fenster",
    macros_inserees: "Eingefügte Makros", actualiser_macros: "Makros aktualisieren", aucune_insertion: "kein eingefügtes Makro",
    insertion_retournee: "↔ gespiegelt",
    a_jour: "aktuell", perimee: "veraltet", introuvable: "Makro nicht im Profil", mettre_a_jour: "Aktualisieren",
    detacher: "Vom Makro lösen", confirmer_detacher: "Einfügung von {m} lösen? Der eingefügte Inhalt bleibt.",
    macro_actualisee: "Makro {m} aktualisiert: {n} Betriebsmittel behalten, {r} neu erstellt, {a} hinzugefügt, {s} gelöscht",
    macros_a_jour: "keine veraltete Einfügung",
    miroir_macro: "Spiegeln (Makro gespiegelt)", inserer_bord: "Makrokasten mit einfügen",
    miroir_macro_aide: " · gespiegelt {m} (M spiegelt)", oui: "ja", non: "nein",
    conflits_macro: "Aktualisierung von {m}: im Projekt und im Makro geänderte Werte",
    conflits_texte: "Für jedes Feld den Wert des Projekts behalten oder den des Makros übernehmen.",
    valeur_projet: "Projekt: {v}", valeur_macro: "Makro: {v}", champ_libelle: "Bezeichnung", champ_propriete: "Eigenschaft {p}",
    affectations_perdues: "Aderzuordnung verloren: {l}",
    donnees_perdues: "Projektdaten nicht übernommen (Funktion oder Klemme entfallen): {l}",
    bords_reaffectes: "Manuelle Objektzuordnung des Makrokastens beibehalten: {l}", bords_perdus: "Objekte ohne Nachfolger, aus der manuellen Zuordnung des Makrokastens entfernt: {l}",
    pages_conservees: "Seite(n) beibehalten, das Projekt hat dort anderes platziert: {l}",
    aide_affectation_bord: "Manuelle Objektzuordnung zum Makrokasten {b}: Klick auf ein Objekt fügt es hinzu oder entfernt es ({n} zugeordnet) · Enter speichert · Esc bricht ab",
    affectation_bord: "Makrokasten {b}: {n} Objekt(e) manuell zugeordnet", attribution_manuelle: "Manuelle Objektzuordnung",
    cable: "Kabel", affecter: "Zuordnen", ouvrir_cable: "Kabel", aide_cable_vide: "Kabel: ein Kabel in der Betriebsmittelliste wählen",
    aide_cable: "Zwei Punkte klicken, um die Kabeldefinition von {c} quer über die Verbindungen zu ziehen · Esc bricht ab",
    aide_cable_fin: "Zweiten Punkt der Linie von {c} klicken · Esc bricht ab", libre: "frei", sans_conducteur: "ohne Ader",
    orpheline: "Verbindung verschwunden: {t}", desaffecter: "Zuordnung lösen", affecter_a: "zuordnen…", longueur: "Länge",
    confectionne: "konfektioniert", ordre_source: "Reihenfolge: Quelle (wie EPLAN)", ordre_trait: "Reihenfolge: Linienrichtung",
    brochage: "Belegung", role_conducteur: "Potenzialtyp {r}: nur für {r}-Verbindungen", point_blindage: "Schirmanschluss",
    blindage: "Schirm", raccord_fin: "Anschluss am Ende", raccord_debut: "Anschluss am Anfang", raccord_aucun: "ohne Anschluss",
    aide_blindage: "Zwei Punkte klicken, um den Schirm von {c} quer über die Verbindungen zu zeichnen (Anschluss am zweiten) · Esc bricht ab",
    aide_blindage_fin: "Zweites Ende des Schirms von {c} klicken (mit Schirmanschluss) · Esc bricht ab",
    conducteurs_affectes: "{n} Ader(n) zugeordnet", 
    fiche: "Stecker", ouvrir_fiche: "Stecker", broche: "Pin", type_col: "Typ", placee: "Platziert", plus_broches: "+ Pins", cable_conducteur: "Kabel: Ader",
    type_broches: "Pintyp:", nombre_broches: "Anzahl Pins:",
    automate: "SPS", ouvrir_automate: "E/A", point: "Anschluss", signal: "Signal", adresse: "Adresse", mnemonique: "Symbolische Adresse",
    texte_fonction: "Funktionstext", raccordement: "Verbunden mit", place: "Platziert", adresser: "Adressieren", plus_points: "+ Anschlüsse",
    bus: "Bus", adresse_station: "Stationsadresse",
    type_points: "Signaltyp:", nombre_points: "Anzahl Anschlüsse oder Bezeichnungen (L+, M):",
    debut_adresse: "Startadresse (Byte; leer: die der Karte):", adresses_changees: "{n} Adresse(n) geändert",
    adresse_point: "Adresse von {p} (leer: löschen):", mnemonique_point: "Symbolische Adresse von {p} (leer: löschen):",
    reglages_carte: "Station {a} · Baugruppenträger {c} · Steckplatz {e} · Start {d} · Format {f}",
    importer_dxf: "DXF importieren…", importer_dxf_titre: "DXF auf der Seite importieren (Grafikelemente)",
    dxf_x: "Einfügepunkt x (mm):", dxf_y: "Einfügepunkt y (mm):", dxf_echelle: "Massstab:",
    dxf_importe: "{n} Grafikelement(e) importiert (Einheiten der Datei: {u})",
    dxf_hors: "{n} ausserhalb des Blatts: Massstab und Einfügepunkt prüfen",
    dxf_calques: "Zu importierende Layer (Rahmen und Schriftfeld eines tableau-Exports abgewählt: die Seite hat eigene)",
    dxf_calque: "Layer {c} ({n})", dxf_aucun_calque: "mindestens einen Layer wählen",
    dxf_calques_page: "Layer {l} importiert: Rahmen und Schriftfeld doppelt", dxf_cotes: "{n} Bemassung(en) aufgelöst",
    dxf_hachures: "{n} Schraffur(en) (voll: gefüllte Fläche, mit Muster: Linien)", dxf_ilots: "{n} Insel(n): gelochte Fläche",
    dxf_non_gerees: "nicht importiert: {l}",
    fusionner_xml: "XML zusammenführen…", fusionner_xml_titre: "XML-Projekt in dieses Projekt zusammenführen",
    pages_existantes: "Seite mit gleichem Namen:", pages_refuser: "Zusammenführung ablehnen", pages_ajouter: "mit nächster Nummer anhängen", pages_ecraser: "Seite des Projekts überschreiben",
    xml_fusionne: "{p} Seite(n) und {a} Betriebsmittel hinzugefügt, {r} Betriebsmittel übernommen",
    taille_texte: "Schrifthöhe (mm):", angle_texte: "Winkel (°):", rempli: "Fläche füllen",
    alignement_texte: "Ausrichtung:", alignement_gauche: "links", alignement_centre: "zentriert", alignement_droite: "rechts",
    pdf: "PDF", dxf: "DXF", rapports: "Auswertungen", actualiser: "Alle aktualisieren", formulaire: "Formular", premiere_page: "Erste Seite",
    structure_pages: "Struktur der Seiten", filtre_donnees: "Filter der Daten", ajouter_rapport: "Auswertung hinzufügen",
    aucun_rapport: "keine Auswertung", pages_n: "{n} Seite(n)", regenerer: "Neu erzeugen", rapports_actualises: "Auswertungen aktualisiert",
    confirmer_suppression_rapport: "Auswertung {r} und ihre Seiten löschen?", page_rapport: "Auswertungsseite: erzeugt, nicht änderbar (Auswertung aktualisieren)",
    navigateur_implantation: "Montageaufbau-Navigator", armoire: "Gehäuse", echelle: "Massstab", cotes: "Bemassung", plaque: "Montageplatte", rail: "Tragschiene",
    goulotte: "Kabelkanal", type_page: "Seitentyp:", echelle_page: "Massstab (1:5, 1:10…):",
    aide_implanter: "Auf die Seite klicken, um {f} zu platzieren ({d} mm): auf einer Tragschiene rastet es ein · Esc bricht ab",
    aide_rail: "Anfang der Tragschiene klicken ({d}): fängt am Plattenrand oder am Ende eines Profils, Länge bis zum Gegenrand oder zum nächsten Profil · R: waagerecht / senkrecht · Alt: ohne Fang",
    aide_goulotte: "Anfang des Kabelkanals klicken ({d}): fängt am Plattenrand oder am Ende eines Profils, Länge bis zum Gegenrand oder zum nächsten Profil · R: waagerecht / senkrecht · Alt: ohne Fang",
    aide_plaque: "Ins Gehäuse klicken: die Montageplatte wird darin zentriert (sonst: ihre linke obere Ecke) · Alt: ohne Fang", aide_armoire: "Linke obere Ecke des Gehäuses klicken · Alt: ohne Fang",
    longueur_jusqua: "Vorgeschlagen: bis {b}", ecart_precedent: "Abstand zu {p} (mm)", plaque_centree: "Montageplatte im Gehäuse {a} zentriert",
    objet_centre: "{o} im Gehäuse {a} zentriert", objets_alignes: "{n} Objekte ausgerichtet", objets_repartis: "{n} Objekte verteilt",
    a_centrer_armoire: "Im Gehäuse zentrieren", a_aligner: "Ausrichten und verteilen", a_aligner_gauche: "Linksbündig ausrichten", a_aligner_centre: "Horizontal zentrieren",
    a_aligner_droite: "Rechtsbündig ausrichten", a_aligner_haut: "Oben ausrichten", a_aligner_milieu: "Vertikal zentrieren", a_aligner_bas: "Unten ausrichten",
    a_repartir_horizontal: "Horizontal verteilen", a_repartir_vertical: "Vertikal verteilen",
    r_centrer_armoire: "Ein Aufbauobjekt (kein Gehäuse) auf einer Seite mit Gehäuse auswählen",
    r_aligner: "Mindestens zwei Aufbauobjekte auswählen", r_repartir: "Mindestens drei Aufbauobjekte auswählen",
    op_aligner: "Ausrichten", op_repartir: "Verteilen", op_centrer: "Zentrieren",
    a_decaler_textes: "Texte verschieben", a_decaler_textes_titre: "Überlappende oder von Linien berührte Eigenschaftstexte neu anordnen (ein Vorgang, Strg+Z)",
    op_decaler_textes: "Texte verschieben von", textes_decales: "Texte verschoben: {n} Symbol(e)", textes_restants: "{n} Konflikt(e) bleiben (Extras › Prüfungen)",
    aucun_texte_decale: "Keine Texte zu verschieben", a_disposition_textes: "Eigenschaftsanordnung…", textes_article: "Artikelnummer",
    proprietes_affichees: "Angezeigte Eigenschaften", proprietes_affichees_aide: "Angehakt: beim Symbol geschrieben, in dieser Reihenfolge (↑ ↓)",
    aff_repere: "Betriebsmittelkennzeichen", aff_libelle: "Funktionstext", aff_technique: "Technische Kenngrössen", aff_adresse: "SPS-Adresse und Symbolische Adresse",
    aff_points: "Anschlussbezeichnungen", aff_article: "Artikelnummer", aff_renvois: "Querverweise", aff_prop: "Eigenschaft {n}",
    proprietes_du_standard: "Eigenschaften aus dem Standard", position_bloc: "Position des Blocks", position_droite: "rechts vom Symbol",
    position_gauche: "links vom Symbol", position_haut: "oberhalb", position_bas: "unterhalb", alignement_bloc: "Ausrichtung der Zeilen",
    a_rechercher_projet: "Im Projekt suchen…", a_remplacer_projet: "Ersetzen…", op_remplacer: "Ersetzen", onglet_resultats: "Suchergebnisse",
    titre_resultats: "Suchergebnisse", recherche_terme: "Suchen nach", recherche_casse: "Gross-/Kleinschreibung beachten", recherche_mot_entier: "Nur ganze Wörter",
    recherche_page_seule: "Nur geöffnete Seite", recherche_categories: "Suchen in", recherche_jokers: "Platzhalter: * mehrere Zeichen, ? ein Zeichen",
    a_chercher: "Suchen", recherche_bilan: "{n} Ergebnis(se)", recherche_tronquee: "{n} Ergebnisse (Liste gekürzt)", recherche_choisis: "{n} ausgewählt",
    cat_repere: "Betriebsmittelkennzeichen", cat_libelle: "Funktionstexte", cat_proprietes: "Eigenschaften", cat_automate: "SPS-Adressen", cat_texte: "Freie Texte",
    cat_liaison: "Verbindungsnummern", cat_potentiel: "Potenziale", cat_page: "Seiten", cat_revision: "Revisionen",
    rch_identifiant: "BMK", rch_libelle: "Text", rch_proprietes: "Eigenschaft", rch_contenu: "Text", rch_textes: "Text", rch_numero: "Verbindungsnummer",
    rch_nom: "Name", rch_cle: "Unterbrechungspunkt", rch_adresse: "Adresse", rch_mnemonique: "Symbolische Adresse", rch_description: "Beschreibung",
    resultat_choisir: "Zum Ersetzen auswählen", resultat_non_modifiable: "Nicht änderbar: {r}", resultat_aller: "Zum Objekt springen",
    remplacer_par: "Ersetzen durch", remplacer_portee: "Ersetzen in", remplacer_choisis: "den ausgewählten Ergebnissen ({n})", remplacer_tous: "allen Ergebnissen",
    remplacer_bilan: "{n} Wert(e) ersetzt, {r} abgelehnt (Strg+Z macht rückgängig)", remplacer_refuse: "Abgelehnt: {r}",
    textes_vertical: "Senkrechter Text", textes_standard: "wie im Standard", textes_oui: "ja", textes_non: "nein",
    textes_replacer: "Texte an ihre Standardposition zurücksetzen",
    article_armoire: "Artikel des Gehäuses:", horizontal: "waagerecht", vertical: "senkrecht",
    longueur_mm: "Länge (mm):", article_objet: "Artikel (leer: keiner):", taille_plaque: "Breite × Höhe (mm):",
    article_plaque: "Artikel der Montageplatte:", placer_tout: "platzieren", sans_dimensions: "Artikel ohne Abmessungen",
    place_ailleurs: "platziert auf {p}", lieu: "Ort {l}", occupe: "{n} Betriebsmittel, {o}/{l} mm",
    accessoire_rail: "Schienenzubehör:",
    butee: "Endhalter", plaque_extremite: "Abschlussplatte", separateur: "Trennwand", aucun_appareil: "kein Betriebsmittel zu platzieren",
    porte: "Tür", decoupe: "Ausbruch", vue: "Ansicht", vue_face: "vorne", vue_porte: "Tür", vue_gauche: "links", vue_droite: "rechts",
    vue_3d: "3D-Ansicht", vue_3d_titre: "Gehäuse in 3D", ouvrir_porte: "Tür öffnen", fermer_porte: "Tür schliessen",
    recentrer: "Zentrieren", exporter_glb: "Exportieren (.glb)", exporter_step: "Exportieren (.step)", accessoire: "Zubehör", appareil_porte: "Türgerät",
    aide_3d: "Ziehen: drehen · Rechtsklick oder Umschalt + ziehen: verschieben · Mausrad: Zoom · Klick: auswählen · Doppelklick auf einen Draht der Liste: Verlegestreckenvorgabe · «Verlegestrecke zeichnen»: Stützpunkte mit der Maus · Esc: schliessen",
    aide_porte: "Linke obere Ecke der Tür klicken (Abmessungen des Gehäuses am Ort oder des Artikels)",
    aide_decoupe: "Linke obere Ecke des Ausbruchs klicken", taille_decoupe: "Breite × Höhe des Ausbruchs (mm):",
    entree_cable: "Kabeleinführung", aide_entree_cable: "Mitte der Kabeleinführung (Kabelverschraubung) klicken",
    article_entree: "Artikel (Kabelverschraubung):", diametre_entree: "Durchmesser ohne Artikel (mm):", dl_paire: "Paarindex:", dl_externe: "Darstellungsart extern",
    aide_connexion_externe: "Wie EPLAN: die Verbindung erscheint nicht in der Verbindungsliste, im Verbindungsnavigator und in den Kabelprüfungen; sie bleibt in der Klemmleiste.",
    externe_court: "ext.", aide_fonction_externe: "Rechtsklick: Darstellungsart extern oder normal (wie EPLAN: Verbindungen ausserhalb der Verbindungsliste und der Prüfungen, Artikel ausserhalb der Stückliste)",
    nom_blindage: "Schirm:", ordre_broches: "Reihenfolge: Steckerreihenfolge", pe_multiples: "mehrere PE-Adern zulässig",
    entree_info: "Einführung {e}", exterieure_info: "{l} m ausserhalb des Schranks", enfichee: "gesteckt: {r}",
    paire_conducteur: "Paar {p}", sous_blindage: "unter Schirm {b}", blindage_exterieur: "Aussenschirm (gesamt)",
    blindage_de_paire: "Paarschirm", reglages_cable: "Einstellungen…", creer_article: "Artikel erzeugen…",
    entree_armoire: "Einführung in den Schrank:", aide_entree: "Kabel ins Feld: Bezeichnung der Kabeleinführung (EC1, Front- oder Seitenansicht); über mehrere Einbauorte: EC1;EC5;EC6 (eine je Ende in einem Einbauort, zwei je durchquertem Einbauort)",
    longueur_exterieure: "Länge ausserhalb des Schranks (m):", reference_article: "Bestellnummer:", fabricant_article: "Hersteller:",
    article_cree: "Artikel {c} ({n} Stecker): in bibliotheque/catalogues/ des Profils speichern",
    enregistrer_profil: "Im Profil speichern", remplacer: "Ersetzen",
    profil_ecrit: "Im Profil gespeichert: {f}; Stammdaten neu geladen", profil_remplace: "Im Profil ersetzt: {f}; Stammdaten neu geladen",
    chaine: "Kette {r}", enficher: "Stecken…", embase: "Einbaubuchse:",
    zone_interdite: "Sperrfläche", aide_zone_interdite: "Linke obere Ecke der Sperrfläche (keine Bearbeitung) klicken",
    taille_zone: "Breite × Höhe der Sperrfläche (mm):",
    portee_zone: "Gesperrt:", portee_percage: "Bohrung (Bearbeitung)", portee_placement: "Platzierung von Betriebsmitteln (gesperrter Bereich)",
    a_bilan_thermique: "Thermische Auslegung…", a_thermique_armoire: "Thermische Auslegung…", a_simultaneite: "Gleichzeitigkeitsfaktor…",
    thermique_titre: "Thermische Auslegung", thermique_armoire_titre: "Thermische Auslegung {a}",
    thermique_aide: "Verlustleistung der platzierten Betriebsmittel (Attribut P_dissipee des Artikels × Gleichzeitigkeitsfaktor) und Erwärmung des Schaltschranks (IEC/TR 60890, Stahlblech). Richtwerte.",
    th_installation: "Aufstellungsart:", th_t_ext: "Aussentemperatur (°C):", th_t_int_max: "Zulässige Innentemperatur (°C):",
    th_simultaneite: "Gleichzeitigkeitsfaktor (0 bis 1):", th_inst_libre: "Einzelgehäuse, allseitig freistehend", th_inst_mural: "Einzelgehäuse für Wandanbau",
    th_inst_extremite_libre: "Anfangs- oder Endgehäuse, freistehend", th_inst_extremite_murale: "Anfangs- oder Endgehäuse für Wandanbau",
    th_inst_milieu_libre: "Mittelgehäuse, freistehend", th_inst_milieu_mural: "Mittelgehäuse für Wandanbau",
    th_inst_milieu_mural_couvert: "Mittelgehäuse für Wandanbau, Dachfläche abgedeckt",
    th_champ: "{l} · Schaltschrank {a}: {p} W Verlustleistung von {n} Betriebsmittel(n)", th_echauffement: "A = {s} m² · Erwärmung {dt} K: {ti} °C innen bei {te} °C aussen ({tm} °C zulässig)",
    th_refroidir: "Kühlleistung vorsehen: {q} W", th_sans_dims: "Erwärmung nicht berechnet: der Schaltschrank hat keinen Artikel mit Breite, Höhe und Tiefe.",
    th_sans_valeur: "Platziert ohne Verlustleistung: {l}", th_appareil: "  {r}: {p} W × {q} × {f} = {w} W", th_aucun: "Keine Aufbauseite im Projekt.",
    simultaneite_titre: "Gleichzeitigkeitsfaktor {r}", simultaneite_libelle: "Faktor (0 bis 1; leer: der des Schaltschranks):",
    a_importer_appareils: "Betriebsmittel aus einer Tabelle…", ia_titre: "Betriebsmittel importieren ({f})",
    ia_aide: "{n} Zeile(n). Jedes Feld der Datei einer Eigenschaft zuordnen: das BMK ist Pflicht, der Artikel gibt die Funktionen. Die erzeugten Betriebsmittel sind unplatziert.",
    ia_ignorer: "(ignoriert)", ia_prop_repere: "BMK", ia_prop_article: "Artikel", ia_prop_definition: "Funktionsdefinition", ia_prop_borne: "Klemmenbezeichnung",
    ia_prop_libelle: "Text des Betriebsmittels", ia_schema: "Gespeichertes Zuordnungsschema (ersetzt die Felder unten):", ia_mettre_a_jour: "Vorhandene Betriebsmittel: Text übernehmen",
    ia_enregistrer: "Dieses Schema im Projekt speichern unter:", ia_fait: "{c} Betriebsmittel oder Klemme(n) erzeugt, {r} übernommen, {k} Konflikt(e)",
    ia_conflits: "Nichts geschrieben: {k} Konflikt(e).", ia_forcer: "Konfliktfreie Zeilen schreiben",
    portee_tout: "Bohrung und Platzierung", a_legende_armoire: "Schaltschranklegende…", legende_titre: "Schaltschranklegende {p}",
    legende_aide: "Mit einer Legende trägt jedes Betriebsmittel der Platte eine Positionsnummer statt seines BMK.",
    legende_mode: "Legende:", legende_aucune: "keine (BMK beschriftet)", legende_fenetre: "Fensterlegende (auf der Seite)",
    legende_page: "Seitenlegende (Auswertung « Schaltschranklegende »)", legende_x: "Fensterlegende, X (mm; leer: rechts der Platte):",
    legende_y: "Fensterlegende, Y (mm; leer: oben an der Platte):", a_dimensions_pose: "Abmessungen eingeben und platzieren…",
    dimensions_pose_titre: "Abmessungen von {r}", dimensions_pose_aide: "Der Artikel {a} hat keine Abmessungen: die zu platzierenden eingeben (vor der Drehung).",
    forme_contour: "freie Kontur (Eckpunkte)", points_contour: "Eckpunkte x,y; x,y; … (mm ab linker oberer Ecke, y nach unten):",
    article_porte: "Artikel der Tür (leer: Abmessungen des Gehäuses):", article_supp: "Artikel {n}",
    accessoires_proposes: "Vorgeschlagenes Zubehör", poser: "Platzieren", ne_pas_poser: "Nicht platzieren",
    accessoires_aide: "Schienenzubehör aus der Zubehörliste des Artikels: angehakt wird es auf der Tragschiene platziert und mit dem Artikel gezählt.",
    proposition: "{q} × {n} {a} · Schiene {r} · von {s}", accessoires_poses: "{n} Zubehör platziert",
    monte_porte: "Türeinbau",
    usinages: "Bearbeitungen", usinages_titre: "Bearbeitungen und Bohrplan", piece_usinee: "Bauteil",
    exporter_dxf_piece: "DXF des Bauteils", exporter_csv_usinages: "CSV", exporter_zip_usinages: "Alles (.zip)",
    machine_usinage: "Maschine", machine_aucune: "(keine)",
    format_machine_csv: "CSV", format_machine_dxf: "NC-DXF", format_machine_gcode: "G-Code ISO", format_machine_gabarit: "Zeilenvorlage",
    machine_detail: "Maschine {n}, Dateien .{e}", exporter_nc_usinages: "Dateien der Maschine",
    usinages_resume: "{n} Bauteil(e), {u} Bearbeitung(en)", usinages_aucune_piece: "kein bearbeitetes Bauteil (Platte, Tür, Seitenwand)",
    usinages_aucun: "keine Bearbeitung auf diesem Bauteil", usinages_orphelins: "{n} Bearbeitung(en) auf keinem Bauteil",
    aide_usinages: "Masse in mm ab der linken unteren Ecke des Bauteils (Mitte der Bearbeitungen) · Klick auf eine Zeile: zeigen · Esc: schliessen",
    col_numero: "Nr.", col_usinage: "Bearbeitung", col_cote: "Mass", col_profondeur: "Tiefe", col_pour: "Für",
    col_remarque: "Bemerkung", usinage_exception: "{m}: ersetzt {u}", usinage_programme: "{m}: Unterprogramm {p} (statt {u})",
    usinage_passage: "Verdrahtungsdurchbruch",
    usinage_ersatz: "Ersatzdurchbruch (Sperrfläche {z}), verschoben von {x}; {y}",
    type_trou: "Bohrung", type_taraudage: "Gewinde", type_decoupe_ronde: "Rundausbruch", type_decoupe_rectangulaire: "Ausbruch",
    type_decoupe_contour: "Ausbruch (freie Kontur)",
    forme_decoupe: "Form", forme_rectangulaire: "rechteckig", forme_ronde: "rund (Durchmesser = Breite)",
    taille_decoupe_ronde: "Breite × Höhe, oder Durchmesser eines Rundausbruchs (mm):",
    chemin: "Routingpfad", aide_chemin: "Anfang des Routingpfads klicken ({d}): fängt an Kanten, Länge bis zum Nachbarn · R: waagerecht / senkrecht · Alt: ohne Fang",
    z_chemin: "Vor der Montageplatte am Anfang (mm):", z2_chemin: "Vor der Montageplatte am Ende (mm; leer: wie am Anfang):",
    section_utile: "Nutzquerschnitt (mm²; leer: ohne Füllgradprüfung):",
    router: "Drähte routen…", fils_routes: "Geroutete Drähte", routage_absent: "Drähte nicht geroutet",
    routage_a_jour: "{n} Draht/Drähte geroutet, {r} nicht routbar · {m} m", routage_perime: "Routing veraltet: neu routen",
    routage_fait: "Routing: {n} Draht/Drähte geroutet, {r} nicht routbar",
    rg_aide: "Leeres Feld: Einstellung des Standards (als Hinweis).", rg_standard: "Standard ({v})", rg_nombre: "Positive Zahl erwartet",
    rg_reserve: "Reserve je Ende (mm)", rg_longueur_supplementaire: "Zusätzliche Länge je Draht (mm)",
    rg_distance_max: "Maximaler Abstand zum Routingpfadnetz (mm)", rg_tolerance_goulottes: "Toleranz zwischen Kabelkanälen (mm)",
    rg_remplissage_max: "Maximaler Füllgrad der Kabelkanäle (%)", rg_remplissage_alerte: "Warnschwelle des Füllgrads (%)",
    rg_longueur_passage: "Länge je Verdrahtungsdurchbruch (mm)", rg_rayon_facteur: "Minimaler Biegeradius (× Durchmesser)",
    rg_courbure_longueur: "Biegeradien in der Länge berücksichtigen", rg_diagonale_section: "Diagonaler Verbindungsverlauf ab Verbindungsquerschnitt (mm²)",
    rg_diagonale_aide: "0: nie, Anschluss immer orthogonal.", rg_trace_plage: "Verlegeart im Verlegebereich",
    rg_diagonal: "diagonal (auf kürzestem Weg)", rg_orthogonal: "orthogonal",
    passage: "Verdrahtungsdurchbruch", aide_passage: "Linke obere Ecke des Verdrahtungsdurchbruchs klicken (Öffnung in Montageplatte, Tragschiene oder Kabelkanal)",
    taille_passage: "Breite × Höhe der Öffnung (mm):", capacite_passage: "Kapazität (mm²; leer: Breite × Höhe):",
    longueur_passage: "Zusatzlänge je Draht (mm; leer: Standard):",
    z_passage: "Vorderseite, vor der Platte (mm):", z2_passage: "Rückseite (mm; negativ: hinter der Platte):",
    trace_impose: "Verlegestreckenvorgabe", trace_passages: "Verlegen über (in dieser Reihenfolge: G1;C2;PC1; leer: keine):",
    trace_figer: "aktuelle Verlegestrecke fixieren", trace_fait: "Verlegestreckenvorgabe gespeichert: neu routen",
    trace_aide: "Doppelklick auf einen Draht: Verlegestreckenvorgabe", statut_trace_impossible: "Vorgabe nicht einhaltbar",
    trace_fige: "fixierte Verlegestrecke", fil_passages: "Durchbrüche {l} (+{mm} mm)", fil_rayon: "Biegeradius {r} mm",
    fil_rayon_serre: "zu eng: {l}",
    trace_dessine: "gezeichnete Verlegestrecke", dessiner_trace: "Verlegestrecke zeichnen",
    dessin_etat: "{n} Punkt(e) · {mm} mm gezeichnet", dessin_accroche: "gefangen an {p}", dessin_raccordement: "Anschlusspunkt",
    dessin_libre: "freier Punkt (Ebene z = {z} mm)",
    dessin_aide: "Klick: Punkt hinzufügen · Strg + Klick: auf dem Segment einfügen · Punkt ziehen: verschieben · Alt + Klick oder Entf: gewählten Punkt löschen · Rücktaste: letzten Punkt zurücknehmen · Esc: beenden · Pos1, Ende: Krümmung am gewählten (oder letzten) Stützpunkt · Tab, Umschalt + Tab: Tangente drehen · A: Kurvenverlauf tangential an einer Objektkante ausrichten (Umschalt + Klick: Gegenrichtung) · Klick auf den Zielanschluss oder Enter: übernehmen · sonst ziehen: drehen, Umschalt + ziehen: verschieben",
    dessin_valider: "Übernehmen (Enter)", dessin_annuler_point: "Punkt zurücknehmen (⌫)", dessin_effacer: "Vorgabe entfernen",
    dessin_quitter: "Beenden (Esc)", dessin_choisir: "Zuerst einen Draht in der Liste der gerouteten Drähte wählen",
    dessin_sans_bouts: "{f}: Anschlusspunkte unbekannt (Betriebsmittel nicht platziert, oder zuerst routen)",
    dessin_fait: "gezeichnete Verlegestrecke gespeichert und geroutet: {f} · {mm} mm", dessin_retire: "gezeichnete Verlegestrecke entfernt, kürzester Weg geroutet",
    raison_hors_porteur: "Punkt ausserhalb von {m}", raison_plaque: "durchquert {m} ausserhalb eines Verdrahtungsdurchbruchs", raison_objet: "Punkt in {m}",
    raison_inconnu: "{m} nicht im Routingpfadnetz", raison_fige: "ein Ende wurde verschoben", raison_sans_chemin: "kein Weg",
    dessin_courbe: "P{p}: Krümmung {k}, Tangente {a}°", dessin_vif: "P{p}: Ecke (Pos1: Kurve)", dessin_rayon: "kleinster Radius {r} mm", dessin_collision: "durchquert {o}",
    fil_courbes: "Kurven {l}",
    dessin_aligner: "Tangential ausrichten (A)", dessin_aligner_choisir: "P{p}: Kante eines Objekts oder Achse eines Kabelkanals anklicken (Umschalt: Gegenrichtung, Esc: abbrechen) oder einen Anschluss, um sein Ende auszurichten",
    dessin_aligner_bout: "{b}: Kante eines Objekts oder Achse eines Kabelkanals anklicken (Umschalt: Gegenrichtung, Entf: dem Anschluss folgen, Esc: abbrechen)",
    dessin_bout_aligne_fait: "{b} tangential an {o} ausgerichtet", dessin_bout_libre: "{b}: folgt wieder der Richtung des Anschlusses",
    dessin_depart: "Anfang", dessin_arrivee: "Ende",
    dessin_aligne: "P{p}: tangential ausgerichtet, Krümmung {k}", dessin_aligne_fait: "P{p} tangential an {o} ausgerichtet",
    dessin_sans_arete: "keine Objektkante unter dem Cursor", dessin_aligner_point: "Zuerst einen Stützpunkt setzen",
    degagements_montage: "Einbauabstände", degagements_montage_titre: "Die Einbauabstände um die platzierten Betriebsmittel anzeigen (blaue Schraffur; nur im Editor, nicht gedruckt)",
    a_degagements_appareil: "Einbauabstände…", degagements_titre: "Einbauabstände {r}", degagement_haut: "Oben (mm)",
    degagement_bas: "Unten (mm)", degagement_gauche: "Links (mm)", degagement_droite: "Rechts (mm)", degagements_article: "Die des Artikels",
    degagements_aide: "Freizuhaltender Raum um das Betriebsmittel, Vorderansicht vor der Drehung (er dreht sich mit). Eigene der Platzierung oder die des Artikels.",
    empietement_degagement: "Einbauabstand: {n} zu nah", degagements_3d: "Einbauabstände", degagements_3d_titre: "Die Einbauabstände der Betriebsmittel als transparente Körper anzeigen",
    traces_page: "Gezeichnete Strecken", traces_page_titre: "Gezeichnete Verlegestrecken des Montageorts auf der Seite anzeigen (nur im Editor, nicht gedruckt); Klick auf eine Strecke: im Werkzeug «Verlegestrecke zeichnen» öffnen",
    traces_page_survol: "{f} · {mm} mm · Klick: Strecke bearbeiten", traces_page_aucun: "keine gezeichnete Verlegestrecke in diesem Montageort",
    aide_trace: "Gezeichnete Verlegestrecke in der Vorderansicht: Klick: Punkt hinzufügen (gefangen an Anschlusspunkten, Kabelkanälen, Routingpfaden, Durchbrüchen und Verlegebereichen; sonst frei, in der eingestellten Tiefe) · Strg + Klick: einfügen · Punkt ziehen: verschieben · Entf: gewählten Punkt löschen · Rücktaste: letzten Punkt zurücknehmen · Esc: beenden · Pos1, Ende: Krümmung · Tab, Umschalt + Tab: Tangente · A: tangential an einer Objektkante ausrichten (Umschalt + Klick: Gegenrichtung) · Klick auf den Zielanschluss oder Enter: übernehmen · Alt + ziehen: Ansicht verschieben",
    trace2d_face: "Die Verlegestrecke wird in der Vorderansicht eines Montageorts gezeichnet", trace2d_sans_fils: "Kein Draht zu zeichnen: zuerst den Montageort routen",
    trace2d_fil: "Draht oder Kabel", trace2d_z: "Tiefe freier Punkte (mm):", trace2d_z_precedent: "wie der vorherige Punkt",
    trace2d_z_devant: "vor {p}", trace2d_z_derriere: "hinter {p}", trace2d_z_plage: "im Verlegebereich {p}",
    plage: "Verlegebereich", aide_plage: "Linke obere Ecke des Verlegebereichs klicken (Drähte werden darin auf kürzestem Weg verlegt, z. B. hinter der Platte)",
    taille_plage: "Breite × Höhe (mm):", z_plage: "Vorderseite des Quaders (mm; negativ: hinter der Platte; leer: -10):",
    z2_plage: "Rückseite des Quaders (mm; leer: -50):", fil_plages: "Verlegebereiche {l}", fil_diagonal: "diagonaler Verbindungsverlauf",
    statut_non_place: "nicht platziert", statut_trop_loin: "zu weit von einem Kabelkanal", statut_sans_chemin: "kein Weg",
    renvoi_absent: "Seite {p} ist nicht in diesem Projekt",
    aide_selection_impl: " · Aufbau: entlang der Schiene ziehen, D: Länge oder Grösse, R oder Tab: Betriebsmittel, Tragschiene, Kabelkanal drehen (waagerecht / senkrecht), N: Schienenzubehör, ziehen: fängt an Kanten und Mitten der Nachbarn (Alt: ohne Fang), mehrere Objekte: Bearbeiten › Ausrichten und verteilen",
    prop_touches_implantation: "R oder Tab drehen (Betriebsmittel, Tragschiene, Kabelkanal, Routingpfad) · D Länge oder Grösse · N Schienenzubehör · Entf löschen", miroir_implantation: "Kein Spiegeln im Aufbau: R oder Tab dreht das Objekt",
    ligne: "Linie", rectangle: "Rechteck", cercle: "Kreis", polyligne: "Polylinie",
    aide_ligne: "Beide Enden der Linie klicken · Esc bricht ab",
    aide_rectangle: "Linke obere Ecke, dann die Gegenecke klicken · Esc bricht ab",
    bord_macro: "Makrokasten", nom_macro: "Makroname (Code):", variante_macro: "Variante (A bis P):",
    description_macro: "Beschreibung (Name des Makros):",
    aide_bord_macro: "Zwei Ecken des Makrokastens, dann den Einfügepunkt klicken · Esc bricht ab",
    aide_bord_macro_insertion: "Einfügepunkt des Makros klicken · Esc bricht ab",
    aide_selection_bord: " · Makrokasten: E Name und Variante, O Objekte zuordnen, Enter erzeugt das Makro · Black Box: Enter, ihr Makro",
    macro_creee: "Makro {c} ({t}): Varianten {v}, {n} Betriebsmittel — in bibliotheque/macros/ des Profils speichern",
    telecharger: "Herunterladen",
    aide_cercle: "Mittelpunkt, dann einen Punkt des Kreises klicken · Esc bricht ab",
    aide_polyligne: "Eckpunkte klicken · Doppelklick oder Enter beendet · Esc bricht ab",
    style_trait: "Linienart:", epaisseur_trait: "Linienstärke (mm):",
    nb_conducteurs: "Anzahl Adern (leer: die Pole des Betriebsmittels):",
    aide_selection_dessin: " · Grafik: D Linienart und -stärke · einpolig: D Anzahl Adern · V Paarverweis · Q Querverweise (Anzeige, BMK-Anzeige) · Text: E Text und Hyperlink, Strg+Klick öffnet einen Hyperlink",
    representation_paire: "{r}: Paarverweis (nur gezeichnet, ohne Verbindung; verweist auf die Hauptdarstellung)",
    representation_principale: "{r}: Hauptdarstellung",
    appariee: "gepaart mit {r}", apparier: "Paaren…",
    fiche_femelle: "Buchsenstecker:",
    fiche_inconnue: "Stecker unbekannt: {r}",
    formulaire_garde: "Formular des Deckblatts:",
    page_garde: "Deckblatt: es trägt sein Formular, keinen Schaltplan (Grafik ist erlaubt)",
    sans_symbole_page: "kein Symbol für diesen Seitentyp (einpolig / allpolig)",
    revisions: "Revisionen", nuages: "Wolken", afficher_nuages: "Revisionswolken anzeigen",
    aucune_revision: "keine Revision", aucun_nuage: "keine Änderung seit der letzten eingefrorenen Revision",
    nuages_resume: "{n} Wolke(n) auf {p} Seite(n), Index {i}", nuages_page: "{n} Bereich(e) auf dieser Seite",
    nuages_affiches: "Wolken angezeigt", nuages_masques: "Wolken ausgeblendet",
    verifier_revision: "Revision prüfen", valider_revision: "Revision freigeben",
    verifier_page: "Seite prüfen", valider_page: "Seite freigeben", revision_page: "Seitenrevision",
    page_indice: "Seite {p}: Index {i}", page_sans_revision: "Seite {p}: noch nicht revidiert",
    page_modifiee: "geändert, nächster Index {i}", verifie_par: "geprüft {s}", valide_par: "freigegeben {s}",
    revision_signee: "Revision {i}: {e}", page_signee: "Seite {p}: {e}", rien_a_signer: "keine eingefrorene Revision",
    verification_page: "Geprüft / freigegeben…", proprietes_page: "Seiteneigenschaften", non_verifiee: "weder geprüft noch freigegeben",
    verifie_par_champ: "Geprüft von", verifie_le_champ: "Geprüft am", valide_par_champ: "Freigegeben von", valide_le_champ: "Freigegeben am",
    date_aide: "JJJJ-MM-TT; leer: heute (Name leer: gelöscht)",
    renvois_croises: "Querverweise", affichage_renvois: "Querverweisanzeige", renvois_automatique: "automatisch",
    renvois_jamais: "nie", renvois_toujours: "immer", repere_affiche: "BMK (Anzeige) (Paarverweis eines anderen Betriebsmittels)",
    fonction_affichee: "Funktion des angezeigten Betriebsmittels (bei mehreren)", paire_autre_repere: "Paarverweis von {r}",
    hyperlien: "Hyperlink (Website, E-Mail oder Dokument)", lien_document: "Dokument {l}: wird aus dem PDF geöffnet",
    portee_traite: "Erledigt für", portee_tous: "alle Prüfschemata", portee_schema: "dieses Prüfschema",
    schema_seul: "nur Prüfschema {s}",
    comparer: "Vergleichen", comparer_de: "Von", comparer_a: "Bis", etat_courant: "aktueller Stand",
    comparaison: "Vergleich {a} → {b}", aucune_difference: "kein Unterschied",
    nature: "Art", type_objet: "Typ", objet_col: "Objekt", propriete: "Eigenschaft", avant: "Vorher", apres: "Nachher",
    en_cours: "laufend", figee: "eingefroren",
    erreur_serveur: "Serverfehler ({s}): Der Vorgang wurde nicht ausgeführt. Einzelheiten stehen im Serverprotokoll (der Konsole, in der »tableau api« läuft).",
    connexion: "Anmeldung", identifiant_connexion: "Benutzername", mot_de_passe: "Passwort", se_connecter: "Anmelden",
    deconnexion: "Abmelden", se_connecter_avec: "Anmelden mit {n}",
    administration: "Benutzer", admin_titre: "Benutzer, Rollen und Geltungsbereiche", admin_affecter: "+ Rolle",
    admin_aide: "Eine Rolle gilt für alles, für ein Projekt oder für ein Strukturkennzeichen eines Projekts (=A1: nur dort). Verwaltung, Stammdaten und Norm werden nur für alles vergeben.",
    admin_utilisateur: "Benutzer", admin_role: "Rolle", admin_portee: "Geltungsbereich", admin_tout: "alles",
    admin_projet_tout: "(alles: alle Projekte)", admin_structure: "Strukturkennzeichen",
    admin_structure_aide: "Leer: ganzes Projekt; =A1: nur =A1 und seine Unterebenen",
    admin_retirer: "Entfernen", admin_aucun_role: "keine Rolle", admin_affecte: "Rolle {r} an {u} vergeben ({p})",
    admin_confirmer_retirer: "Rolle {r} von {u} entfernen ({p})?", admin_retire: "Rolle {r} von {u} entfernt ({p})", admin_structure_sans_projet: "ein Strukturkennzeichen wird mit einem Projekt vergeben",
    projet_lecture_seule: "Projekt {c}: nur lesen (Recht projet.ecrire fehlt)",
    vue_arbre: "Baum", vue_liste: "Liste", colonnes: "Spalten", filtrer: "Filtern…", aucun_resultat: "keine Zeile passt zum Filter",
    col_repere: "BMK", col_type: "Typ", col_fonctions: "Funktionen", col_placees: "Platziert", col_pages: "Seiten",
    col_manuel: "BMK von Hand", col_longueur: "Länge (m)", col_section: "Querschnitt", col_conducteurs: "Adern",
    col_libres: "Frei", col_source: "Quelle", col_cible: "Ziel", col_lieu_source: "Ort Quelle", col_lieu_cible: "Ort Ziel",
    col_ordre: "Zuordnungsreihenfolge", col_confectionne: "Konfektioniert", col_reference: "Bestellnummer", col_broches: "Stifte",
    col_appariee: "Gepaart mit", col_role: "Typ", col_tension: "Spannung", col_couleur: "Farbe", col_bornes: "Anschlüsse",
    col_liste_bornes: "Liste der Anschlüsse", col_sources: "Quellen", col_dimensions: "Abmessungen (mm)", col_etat: "Status",
    col_appareil: "Betriebsmittel", col_fonction: "Funktion", col_nom: "Name", col_identifiant: "Kennzeichen (ohne Struktur)", trier: "Sortieren (zweiter Klick: umgekehrt)", type_cable: "Kabel", type_fiche: "Stecker", type_automate: "SPS",
    type_bornier: "Klemmleiste", type_appareil: "Betriebsmittel", place_ici: "hier platziert",
    modifier_selection: "Bearbeiten…", numeroter_selection: "Nummerieren", em_titre: "{n} Objekt(e) bearbeiten",
    em_aide: "Jedes Feld zeigt den gemeinsamen Wert der gewählten Zeilen oder <<Verschiedene Werte>>; nur die geänderten (markierten) Felder werden in alle geschrieben (alles oder nichts); leer: der Wert wird gelöscht.",
    em_differentes: "<<Verschiedene Werte>>", renommes: "neu zugeordnet", fiches_reprises: "Stecker übernommen", fiches_creees: "Stecker erzeugt",
    fiches_retirees: "Stecker entfernt", fiches_detachees: "Stecker gelöst",
    propriete_libre: "Freie Eigenschaft", longueur_m: "Länge (m)", appliquer: "Anwenden", em_rien: "Mindestens ein Feld markieren",
    em_nom_propriete: "Name der freien Eigenschaft", modifies_n: "{n} Objekt(e) bearbeitet",
    pages_numerotation: "Zu nummerierende Seiten:",
    apercu_reperes_selection: "Auswahl: {s}\n\n",
    glisser_fonction: "Auf die Seite ziehen, um zu platzieren",
    ok: "OK", annuler: "Abbrechen", ajouter: "Hinzufügen", apercu: "Vorschau…", page: "Seite", description: "Beschreibung",
    champ_requis: "{c}: Wert erforderlich", nombre_attendu: "{c}: Zahl erwartet", valeur_invalide: "{c}: ungültiger Wert ({v})",
    un_champ_au_moins: "Mindestens ein Feld ausfüllen", depuis: "seit {h}",
    refus_verrou: "Abgelehnt: {c} von {q} seit {h} gesperrt", refus_verrou_f: "Abgelehnt: {c} von {q} seit {h} gesperrt",
    conflit_titre: "Mehrbenutzer-Konflikt",
    conflit_texte: "{c} wird von einem anderen Benutzer bearbeitet: Ihre Eingabe wurde nicht gespeichert.",
    conflit_texte_droit: "Sie können seine Sperre übernehmen (Ihre Eingabe wird dann gespeichert) oder schliessen: die Seite öffnet sich schreibgeschützt.",
    conflit_texte_lecture: "Schliessen: die Seite öffnet sich schreibgeschützt; Ihre Eingabe wird verworfen.",
    conflit_identifiant: "Anmeldename", conflit_nom: "Name", conflit_courriel: "E-Mail", conflit_cible: "Objekt",
    conflit_depuis: "Seit", conflit_fermer: "Schliessen", conflit_reprendre: "Übernehmen und speichern",
    nouveau_projet: "+ Projekt", nouveau_projet_titre: "Neues Projekt", profil: "Profil", code_projet: "Projektcode",
    titre_projet: "Titel", langue_projet: "Projektsprache", langue_du_profil: "die des Profils",
    structures_projet: "Strukturkennzeichen", structures_projet_aide: "Mit dem Projekt angelegt (Beispiel: =A1+S01); weitere im Bereich Strukturen",
    projet_existe: "Projekt {c} gibt es in diesem Profil schon", projet_cree: "Projekt {c} angelegt", aucun_profil: "kein veröffentlichtes Profil in der Datenbank",
    structures: "Strukturen", ajouter_structure: "+ Strukturkennzeichen", aucune_structure: "kein Strukturkennzeichen",
    repere_structure: "Kennzeichen", repere_structure_aide: "Ein oder mehrere Aspekte: =A1, +S01, =A1+S01, &EFS",
    modifier_structure: "Kennzeichen ändern", code_structure: "Code (nach {a})",
    code_structure_aide: "Überall umbenannt, wo es verwendet wird (Seiten, Betriebsmittel)",
    structures_ajoutees: "Kennzeichen {s}", structure_modifiee: "Kennzeichen {s} geändert",
    structure_inutilisee: "nicht verwendet", monter_structure: "Nach oben", descendre_structure: "Nach unten",
    supprimer_structure: "Kennzeichen löschen", r_structure_utilisee: "Kennzeichen wird verwendet (Seiten, Betriebsmittel…): es lässt sich nicht löschen",
    supprimer_structure_texte: "Strukturkennzeichen {s} löschen?", structure_supprimee: "Kennzeichen {s} gelöscht",
    trier_structures: "Sortieren", structures_triees: "Kennzeichen nach Code sortiert",
    nettoyer_structures: "Nicht verwendete löschen", aucune_structure_inutilisee: "Kein nicht verwendetes Kennzeichen",
    nettoyer_structures_texte: "Die {n} Kennzeichen löschen, die keine Seite und kein Betriebsmittel verwendet?\n{s}",
    structures_supprimees: "{n} Kennzeichen gelöscht",
    a_renommer_projet: "Projekt umbenennen…", projet_renomme: "Projekt umbenannt in {c}",
    a_supprimer_projet: "Projekt löschen…", r_droit_supprimer_projet: "Recht «Projekt löschen» erforderlich",
    supprimer_projet_texte: "Das Projekt {c} «{t}» wird endgültig gelöscht: {p} Seite(n), {a} Betriebsmittel, {r} Revision(en), {n} Objekt(e) insgesamt. Das Löschen lässt sich nicht rückgängig machen.",
    supprimer_projet_confirmation: "Projektcode ({c}) zur Bestätigung erneut eingeben", projet_supprime: "Projekt {c} gelöscht",
    a_passer_standard: "Auf aktiven Standard umstellen…", standard_a_jour: "Das Projekt folgt bereits dem aktiven Standard ({v})",
    standard_passage: "Standard des Projekts: {de} → {vers}", standard_passe: "Projekt auf Standard {v} umgestellt",
    a_cadre_structure: "Strukturkasten", cadre_structure_aide: "Im Kasten erzeugte Betriebsmittel erhalten diese Struktur statt derjenigen der Seite (nur die angegebenen Aspekte, ohne &).",
    aide_cadre_structure: "Linke obere Ecke, dann die Gegenecke klicken, dann die Struktur eingeben · Esc bricht ab",
    nouvelle_page_titre: "Neue Seite", structure_aide: "Vorhandene Kennzeichen vorgeschlagen; ein neues entsteht im Bereich Strukturen",
    seulement_implantation: "nur Montageaufbau-Seite", seulement_garde: "nur Deckblatt",
    page_existe: "Seite {p} gibt es schon",
    type_page_multipolaire: "allpolig", type_page_unifilaire: "einpolig", type_page_vue_ensemble: "Übersicht",
    type_page_graphique: "Grafik (freies Zeichnen)", type_page_implantation: "Montageaufbau", type_page_garde: "Deckblatt",
    taille_sans_article: "nur ohne Artikel (Breite × Höhe)", article_ou_taille: "Artikel oder Grösse angeben",
    trait: "Linie", trait_continu: "durchgezogen", trait_tirets: "gestrichelt", trait_mixte: "strichpunktiert", trait_pointille: "gepunktet",
    pont_enfichable: "steckbar", pont_a_vis: "geschraubt (Sattelbrücke)", pont_fil: "Draht", pont_general: "allgemein", pont_commutable: "Schaltbrücke",
    pont_ouvrir: "Schaltbrücke zu {b} öffnen", pont_fermer: "Schaltbrücke zu {b} schliessen",
    categorie_col: "Kategorie", adresse_automate_col: "SPS-Adresse", cotes_permutes: "innen und aussen vertauscht",
    borne_ouverte: "geöffnet", borne_verrou: "Schaltsperre", accessoire_ligne: "Zubehör",
    categorie_borne_passage: "Durchgang", categorie_borne_sectionnable: "Trennklemme", categorie_borne_commutation: "Schaltklemme",
    categorie_borne_diode: "Diode", categorie_borne_fusible: "Sicherung", categorie_borne_terre: "Schutzleiter (PE)",
    categorie_borne_neutre: "Neutralleiter (N)", categorie_borne_potentiel: "Potenzial", categorie_borne_capteur: "Initiator",
    categorie_bornes: "Kategorie", categorie_article: "die des Artikels", adresse_automate_bornes: "SPS-Adresse (leer: unverändert; -: ermittelt)",
    ouverte_bornes: "Trennklemme", ouverte_oui: "geöffnet", ouverte_non: "geschlossen", verrou_bornes: "Schaltsperre", verrou_oui: "gesetzt", verrou_non: "aufgehoben",
    accessoire_titre: "Aneinanderreihbares Zubehör", accessoire_article: "Artikel (Abschlussplatte, Endklammer, Trennplatte)", accessoire_position: "Position",
    accessoire_avant: "vor der Klemme", accessoire_apres: "nach der Klemme", accessoire_nombre: "Anzahl", accessoire_borne: "Klemme",
    accessoires_ajoutes: "Zubehör {a} bei {n} Klemme(n) hinzugefügt", bornes_permutees: "Innen und aussen bei {n} Klemme(n) vertauscht",
    accessoire_bornes: "Zubehör…", permuter_bornes: "Innen/aussen vertauschen", retirer_accessoire: "Zubehör entfernen",
    motif_bornes: "Nummerierungsmuster (L1;L2;N;PE, 1-12 — leer: Anzahl)", prefixe_numerotation: "Präfix",
    pas_numerotation: "Schrittweite", garder_terre: "Schutzleiterklemmen (PE) behalten ihre Bezeichnung",
    schema_numerotation: "Nummerierungsschema (L1;L2;L3;N;PE, 1-12 — leer: Nummern)",
    a_borne_permuter: "Innen / aussen vertauschen", a_borne_accessoire: "Zubehör hinzufügen…", a_borne_ouverte: "Klemme geöffnet",
    a_accessoire_deplacer: "An andere Klemme anhängen…", a_accessoire_retirer: "Zubehör entfernen",
    broche_male: "Stift", broche_femelle: "Buchse", broche_paire: "Stift-Buchse-Paar", aucun_appariement: "(keiner: Paarung aufheben)",
    point_automate: "Anschluss {p}", traiter_message: "Meldung erledigt",
    mode_numerotation: "Nummerieren", mode_liaisons_manquants: "nur Verbindungen ohne Nummer",
    mode_liaisons_tout: "alles neu nummerieren (automatische Nummern werden entfernt)",
    mode_reperes_manquants: "nur zu vergebende BMK, ausserhalb der Syntax oder doppelt", mode_reperes_tout: "alle BMK (ausser manuell gesetzten)",
    mode_affecter_manquants: "nur nicht zugeordnete Adern", mode_affecter_tout: "alles neu zuordnen (automatische Zuordnungen werden entfernt)",
    pages_numerotation_aide: "Leer: ganzes Projekt; sonst Nummern durch Kommas getrennt (21, 22)",
    creer_revision: "Neue Revision", figer_revision: "Revision abschliessen", viser_revision: "Visum setzen…", viser: "Visum setzen",
    evenement: "Ereignis", evenement_brouillon: "Entwurf (Arbeitsstand)", evenement_validation: "Freigabe (Visa, Fehler erledigt)",
    evenement_refonte: "Überarbeitung", brouillon_ouvert: "eine Revision ist schon offen: zuerst abschliessen", aucun_brouillon: "keine offene Revision",
    revision_ouverte: "Revision {i} eröffnet", confirmer_figer: "Revision {i} «{d}» abschliessen? Ihr Stand ändert sich danach nicht mehr.",
    revision_figee: "Revision {i} abgeschlossen", bilan_constats: "{e} Fehler, {a} Warnung(en), {i} Info(s), davon {t} erledigt",
    revision: "Revision", etape_visa: "Visum",
    tous_visas: "alle Visa dieser Revision sind gesetzt", visa_appose: "Visum {e} auf {i} gesetzt",
    vue_ensemble_automate: "Übersicht…", aucune_page_vue_ensemble: "keine Übersichtsseite: eine anlegen (+ Seite, Typ Übersicht)",
    cote_points: "Seite der Anschlüsse", vue_ensemble_automate_titre: "SPS-Übersicht {r}",
    aide_page_verrouillee: "Klick: auswählen · Bild↑/Bild↓: Seiten · Alt+Ziehen: Ansicht verschieben",
    projet: "Projekt", page_precedente: "Vorherige Seite (Bild↑)", page_suivante: "Nächste Seite (Bild↓)", touche_supprimer: "Entf", nuages_revision: "Revisionswolken",
    acc_sur_rail: "Schiene {r}", acc_source: "Zubehör von {s}", aide_implanter_porte: "Auf die Türansicht klicken, um {f} zu platzieren ({d} mm) · Esc bricht ab", aide_implanter_libre: "Auf die Seite klicken, um {f} zu platzieren ({d} mm) · Esc bricht ab",
    gravite_erreur: "Fehler", gravite_avertissement: "Warnung", gravite_info: "Hinweis", titre_document: "tableau — Seiteneditor",
    // Barre de menus, registre d'actions, recherche (refonte de l'interface, étapes 1 et 2)
    menu_fichier: "Datei", menu_edition: "Bearbeiten", menu_affichage: "Ansicht", menu_insertion: "Einfügen", menu_projet: "Projekt",
    menu_outils: "Extras", menu_fenetre: "Fenster", menu_aide: "Hilfe", menu_principal: "Hauptmenü", outils_page: "Seitenwerkzeuge",
    a_nouveau_projet: "Neues Projekt…", a_ouvrir_projet: "Projekt öffnen…", a_ouvrir: "Öffnen", a_projets_recents: "Zuletzt geöffnete Projekte",
    a_aucun_recent: "Kein zuletzt geöffnetes Projekt", a_accueil: "Startseite", a_nouvelle_page: "Neue Seite…", a_supprimer_page: "Seite löschen…",
    a_importer: "Importieren", a_importer_dxf: "DXF in die Seite…", a_fusionner_xml: "XML-Projekt zusammenführen…", a_exporter: "Exportieren",
    a_exporter_pdf: "PDF des Projekts", pdf_signets: "Lesezeichen der Seiten", pdf_signets_structure: "nach Struktur", pdf_signets_type: "nach Seitentyp", pdf_signets_plat: "flach", pdf_zoom: "Zoom beim Springen verwenden", pdf_zoom_hauteur: "Zoomstufe (mm)", pdf_signets_appareils: "Lesezeichen pro Betriebsmittel (zu jeder Darstellung)", pdf_documents: "Extern verknüpfte Dokumente neben das PDF kopieren (ZIP)", pdf_pdfa: "Archivierungsformat PDF/A (PDF/A-2b)", pdf_pdfa_documents: "PDF/A: Verknüpfte Dokumente werden in diesem Format nicht kopiert", pdf_documents_faits: "ZIP heruntergeladen: {n} verknüpfte(s) Dokument(e) kopiert", pdf_documents_manquants: "nicht kopiert, Link beibehalten: {l}", exporter_pdf_court: "PDF exportieren", a_exporter_dxf: "DXF der Seite", a_exporter_listes: "Listen des Profils",
    a_exporter_glb: "3D-Modell glTF (.glb)", a_exporter_step: "3D-Modell STEP (.step)", a_usinages: "Bearbeitungen…",
    a_remplacer_symbole: "Symbol tauschen…", nouveau_symbole: "Neues Symbol", r_un_symbole: "Kein anderes Symbol für diese Funktion",
    symbole_remplace: "{r}: Symbol {a} durch {b} ersetzt", symbole_remplace_a: "{r}: Symbol {a} durch {b} ersetzt, Variante A (Variante {v} nicht zulässig)",
    a_renommer_repere: "Kennzeichen umbenennen…", repere_identifiant: "Kennzeichen (in seiner Struktur)", repere_renomme: "{a} umbenannt in {n}",
    a_echanger_reperes: "BMK tauschen", reperes_echanges: "Kennzeichen getauscht: {a} ↔ {b}", r_deux_appareils: "Zwei Betriebsmittel wählen",
    op_echanger: "BMK tauschen von", op_nouvelle_fonction: "Neue Funktion",
    a_nouvelle_fonction: "Neue Funktion…", nf_definition: "Funktionsdefinition", nf_nom: "Name (leer: der der Funktionsdefinition)",
    nf_designation: "Bezeichnung (optional)", fonction_ajoutee: "{r}: Funktion {f} hinzugefügt, nicht platziert", graphique_court: "graf.",
    a_selection_appareils: "Geräteauswahl…", sa_article: "Artikel", sa_exacte: "gleiche Funktionen", sa_couvre: "+{n} freie Funktion(en)",
    sa_groupe: "gleiche Gruppe", sa_besoins: "Funktionen des Betriebsmittels: {b}", sa_aucun: "Kein Artikel passt zu den Funktionen von {r}",
    sa_actuel: "aktuell", a_representation_graphique: "Darstellungsart grafisch", prop_graphique: "Grafische Darstellung",
    op_renommer: "Umbenennen", a_exporter_pdf_page: "PDF der Seite",
    a_annuler_quoi: "Rückgängig: {o}", a_retablir_quoi: "Wiederherstellen: {o}", r_rien_a_annuler: "Nichts rückgängig zu machen",
    r_rien_a_retablir: "Nichts wiederherzustellen", annule: "Rückgängig gemacht: {o}", retabli: "Wiederhergestellt: {o}",
    commentaire: "Kommentar", commentaire_rectangle: "Kommentar als Rechteck", commentaire_polygone: "Kommentar als Polygon",
    aide_commentaire: "Klicken, wo der Kommentar hin soll · Esc bricht ab", aide_commentaire_rectangle: "Zwei Ecken klicken · Esc bricht ab",
    aide_commentaire_polygone: "Eckpunkte klicken · Doppelklick oder Enter beendet · Esc bricht ab",
    a_commentaire: "Kommentar", a_commentaires_menu: "Kommentare", a_commentaires: "Kommentare…",
    a_importer_commentaires: "Kommentare aus einem geprüften PDF…", importer_commentaires_titre: "Die Kommentare eines geprüften PDF als Kommentare übernehmen",
    a_supprimer_commentaires: "Kommentare löschen…", r_sans_commentaire: "Keine Kommentare im Projekt",
    a_commentaire_proprietes: "Eigenschaften des Kommentars…", a_commentaire_repondre: "Antworten…", a_commentaire_aller: "Zum Kommentar gehen",
    a_commentaire_supprimer: "Kommentar löschen", a_etat_relecture: "Status", sel_commentaire: "Kommentar",
    commentaires_titre: "Kommentare", commentaire_texte: "Text", commentaire_de: "Kommentar von {a}",
    commentaire_dates: "Erstellt am {c} · geändert am {m}", commentaire_pdf: "aus einem PDF importiert", commentaire_reponse: "Antwort",
    etat_relecture: "Status", tous_etats: "Alle", commentaires_resume: "{n} Kommentar(e) von {t}", n_reponses: "{n} Antwort(en)",
    aucun_commentaire: "Keine Kommentare", commentaires_importes: "{i} Kommentar(e) importiert, {s} bereits importiert, {h} ausserhalb der Projektseiten",
    remplacer_commentaires_pdf: "Früher aus einem PDF importierte Kommentare überschreiben (sonst: hinzufügen)",
    confirmer_supprimer_commentaires: "{n} Kommentar(e) {q} löschen?", commentaires_etat: "mit Status «{e}»", commentaires_projet: "des Projekts",
    commentaires_supprimes: "{n} Kommentar(e) gelöscht", polygone_trois_sommets: "Ein Polygon hat mindestens drei Eckpunkte",
    relecture_aucun: "Kein Status", relecture_en_cours: "In Bearbeitung", relecture_accepte: "Angenommen", relecture_rejete: "Abgelehnt",
    relecture_annule: "Abgebrochen", relecture_termine: "Abgeschlossen",
    decrire_page: "Beschreibung der Seitenänderung…", decrire_page_aide: "Leer: die Beschreibung der Revision ({d}).",
    description_page: "Beschreibung der Seitenänderung", motif_modification: "Änderungsgrund",
    page_decrite: "Seite {p}: Beschreibung der Änderung gespeichert", motif_page: "Grund: {m}",
    op_ajouter: "Hinzufügen", op_supprimer: "Löschen", op_deplacer: "Verschieben", op_pivoter: "Drehen", op_modifier: "Ändern",
    op_coller: "Einfügen", op_couper: "Ausschneiden", op_dupliquer: "Duplizieren", op_page: "Seite {p}",
    op_fusionner: "Zusammenführen", op_importer: "Importieren", op_numeroter: "Nummerieren", op_copier: "Kopieren", op_cli: "{o} (Befehlszeile)",
    r_presse_papiers_vide: "Zwischenablage leer", r_rien_a_copier: "Kein Objekt auf der Seite ausgewählt",
    a_mode_insertion: "Einfügemodus…", mode_insertion_texte: "Kennzeichen der eingefügten Betriebsmittel",
    mode_insertion_mode: "Modus", insertion_inchanges: "Nicht verändern", insertion_numeroter: "Nummerieren",
    insertion_marquer: "Nummerieren mit Merker »?«", format_numerotation: "Nummerierungsformat",
    numerotes_tous: "Alle Betriebsmitteltypen", numerotes_appareils: "Allgemeine Geräte", numerotes_borniers: "Klemmenleisten",
    numerotes_fiches: "Stecker", numerotes_cables: "Kabel", numeroter_prefixe: "Bevorzugt Vorziffern nummerieren",
    numeroter_prefixe_aide: "Nur beim Nummerieren: 3K1 wird 4K1 statt 3K2 (Kennzeichensyntax mit Vorziffer)",
    toujours_ce_mode: "Diesen Einfügemodus immer verwenden", toujours_ce_mode_aide: "Nicht mehr fragen; Bearbeiten › Einfügemodus… zum Ändern",
    aide_coller: "Auf die Seite klicken, um {n} Objekt(e) abzulegen (obere linke Ecke) · Esc bricht ab",
    a_ligne_rapport: "Stücklistenzeile", ligne_rapport: "Zeile", ligne_n: "Zeile {n}",
    aucune_ligne_rapport: "{r} steht auf keiner Auswertungsseite (Auswertungen aktualisieren)", ligne_rapport_visee: "{r}: Zeile {n}",
    copie: "{n} Objekt(e) kopiert", coupe: "{n} Objekt(e) ausgeschnitten", colle: "{n} Objekt(e) eingefügt",
    duplique: "{n} Objekt(e) dupliziert", renumerote_liste: "neu nummeriert: {l}", non_copies: "{n} nicht kopiert (Black-Box-Punkte, Makrokästen, Zubehör)",
    tout_selectionne: "{n} Objekte ausgewählt", a_pas_grille: "Rasterabstand", pas_grille: "{d} mm",
    grille_titre: "Raster {d} mm: gesetzte Punkte rasten darin ein", etat_grille_menu: "Raster und Fang",
    a_annuler: "Rückgängig", a_retablir: "Wiederherstellen", a_couper: "Ausschneiden", a_copier: "Kopieren", a_coller: "Einfügen", a_dupliquer: "Duplizieren",
    a_tout_selectionner: "Alles auswählen", a_outil_supprimer: "Löschen per Klick", a_edition_masse: "Massenbearbeitung…",
    a_rechercher: "Suchen…", a_zoom_avant: "Vergrössern", a_zoom_arriere: "Verkleinern", a_zoom_ajuster: "Ins Fenster einpassen",
    a_grille: "Raster", a_vue_3d: "3D-Ansicht des Schaltschranks", a_page_precedente: "Vorherige Seite", a_page_suivante: "Nächste Seite",
    a_langue: "Sprache", langue_fr: "Französisch (FR)", langue_de: "Deutsch (DE)", langue_en: "Englisch (EN)",
    a_theme: "Farbschema", theme_clair: "Hell", theme_sombre: "Dunkel", theme_systeme: "Wie das System", theme_choisi: "Farbschema: {t}",
    vide_page_titre: "Keine Seite geöffnet", vide_page_aide: "Wählen Sie links eine Seite im Projektbaum.",
    vide_projet_titre: "Dieses Projekt hat noch keine Seite", vide_projet_aide: "Erste Seite anlegen: Datei › Neue Seite…",
    vide_constats_titre: "Keine Befunde", vide_constats_aide: "Das Projekt erfüllt alle Regeln des gewählten Prüfschemas.",
    vide_constats_masques: "Alle Befunde sind erledigt und ausgeblendet.",
    a_t: "T-Verbindung", a_potentiel: "Potenzialdefinitionspunkt", a_definition_liaison: "Verbindungsdefinitionspunkt", a_implantation: "Montageaufbau",
    a_nouvel_appareil: "Neues Betriebsmittel…", a_macro: "Makro einfügen…", a_structures: "Strukturkennzeichen…", a_revisions: "Revisionen…",
    a_rapports: "Auswertungen…", a_numeroter_reperes: "Betriebsmittel nummerieren…", a_numeroter_liaisons: "Verbindungen nummerieren…",
    a_creer_projet_base: "Basisprojekt erstellen…", projet_base_aide: "Das Projekt (Seiten, Struktur, Betriebsmittel, Auswertungen) wird in den Profilordner geschrieben: »Neues Projekt aus Vorlage« bietet es an.",
    nom_projet_base: "Name des Basisprojekts", modele_base: "Basisprojekt {b} ({p})", modele_copie: "Kopie von {c} — {t}",
    a_proprietes_projet: "Projekteigenschaften…",
    proprietes_projet_aide: "Freie Eigenschaften für Schriftfeld und Auswertungen; ein geleerter Wert entfernt die Eigenschaft.", nouvelle_propriete: "Neue Eigenschaft", nouvelle_propriete_indication: "Name, z. B. Kunde", valeur_propriete: "Wert", projet_modifie: "Projekteigenschaften von {c} gespeichert",
    proprietes_projet_texte: "Code: {c}\nTitel: {t}\nProfil: {p}\nSprache: {l}\nSeiten: {n}\nGeräte: {a}",
    a_controles: "Prüfungen und Prüfschema…", a_traduire: "Projekt übersetzen", a_traduction_saisie: "Bei Eingabe übersetzen", traduction_saisie_active: "Übersetzung bei Eingabe für dieses Projekt eingeschaltet", traduction_saisie_inactive: "Übersetzung bei Eingabe für dieses Projekt ausgeschaltet", a_comparer: "Revisionen vergleichen…",
    a_atelier: "Artikelwerkstatt…", a_administration: "Benutzer und Rollen…", a_panneau_gauche: "Linker Bereich", a_panneau_droit: "Rechter Bereich",
    a_navigateurs: "Navigatoren", a_nav_appareils: "Betriebsmittel-Navigator", a_reinitialiser_disposition: "Anordnung zurücksetzen",
    a_raccourcis: "Tastenkürzel", a_documentation: "Benutzerhandbuch", a_a_propos: "Über tableau",
    aide_fenetre: "Hilfe zu diesem Fenster (F1)",
    a_propos_texte: "tableau {v}\nFreie Software (Lizenz AGPL-3.0 oder später) für Elektroschaltpläne und Schaltschrankbau, nach dem Vorbild von EPLAN Electric P8 und Pro Panel.\nQuellcode: https://github.com/Kexii-dev/tableau",
    a_pivoter: "Drehen", a_miroir: "Spiegeln", a_variante_suivante: "Nächste Variante", a_representation_externe: "Darstellungsart extern",
    a_creer_macro: "Makro erstellen", a_rattacher_macro: "Einem Makro zuordnen…", rattacher_macro_texte: "Der gewählte Inhalt wurde vor der Verknüpfung mit seinem Makro platziert: zugeordnet, wird er mit ihm aktualisiert (Eingefügte Makros › Makros aktualisieren).", rattacher_variante_bord: "die des Makrokastens", rattacher_variante_page: "die erste des Seitentyps", rattacher_apercu: "Makro {m}, Variante {v}, Einfügepunkt ({x}; {y}): {o} Objekt(e), {n} Betriebsmittel gefunden.", rattacher_non_retrouves: "Nicht gefunden, beim Aktualisieren erzeugt: {l}.", rattacher: "Zuordnen", macro_rattachee: "Inhalt dem Makro {m} zugeordnet: unter Eingefügte Makros aktualisieren", a_modifier_bord: "Name und Variante des Makrokastens…", a_affecter_bord: "Objekte dem Makrokasten zuordnen",
    r_lecture: "Projekt schreibgeschützt", r_page_verrouillee: "Seite gesperrt von {q}", r_reserve: "Reserviert von {q}", r_page_lecture: "Seite schreibgeschützt",
    r_indisponible: "In tableau noch nicht verfügbar", r_sans_projet: "Kein Projekt geöffnet", r_sans_page: "Keine Seite geöffnet", r_accueil: "Startbildschirm: zuerst das Projekt öffnen",
    r_implantation: "Nur auf einer Montageaufbau-Seite", r_selection_liste: "Betriebsmittel oder Kabel in der Listenansicht eines Navigators auswählen",
    r_sans_selection: "Nichts ausgewählt", r_premiere_page: "Erste Seite", r_derniere_page: "Letzte Seite",
    r_sans_listes: "Das Profil definiert keine Listen", r_bord_ou_boite: "Einen Makrokasten oder eine Black Box auswählen", r_bord: "Einen Makrokasten auswählen",
    touche_ctrl: "Strg", touche_maj: "Umschalt", touche_page_prec: "Bild↑", touche_page_suiv: "Bild↓", touche_entree: "Eingabe", touche_echap: "Esc",
    recherche_indication: "Suchen…", aide_f1: "F1: Hilfe", recherche_aucun: "Keine Treffer",
    recherche_appareil: "Betriebsmittel · {p}", recherche_filtrer: "Betriebsmittel filtern: {f}", raccourci_menus: "Menüleiste (dann Pfeiltasten, Eingabe, Esc)",
    raccourci_echap: "Werkzeug verlassen, Menü schliessen", raccourci_touche: "Taste", raccourci_action: "Befehl",
    raccourcis_aide: "Einzelne Buchstaben wirken auf die Seite; auf einem ausgewählten Objekt ändern R, M, Tab, E, D, O, V und Entf es.",
    // Barre d'outils, barre d'état, panneaux, dialogues (refonte de l'interface, étapes 3 et 4)
    onglet_projet: "Projekt", onglet_navigateurs: "Navigatoren", onglet_macros: "Makros", pages_projet: "Seiten des Projekts",
    nouvelle_page_plus: "+ Neue Seite", vues_projet: "Projektansichten", macro_insertion: "Makro einfügen", panneau_gauche_nom: "Projektbereich",
    panneau_droit_nom: "Eigenschaftenbereich", proprietes: "Eigenschaften",
    nouvel_appareil_aide: "Legt ein Betriebsmittel aus einem Artikel des Katalogs an. BMK leer: das nächste freie wird vorgeschlagen.",
    revision_projet: "Projektrevision", rapports_projet: "Auswertungen des Projekts", nouveau_rapport: "Neue Auswertung",
    a_ouvrir_implantation: "Schrankaufbau",
    r_sans_implantation: "Keine Montageaufbau-Seite — legen Sie eine mit Neue Seite…, Typ „Montageaufbau“ an",
    creer_implantation: "Keine Montageaufbau-Seite — klicken, um eine anzulegen",
    fam_points_liaison: "Verbindungspunkte", fam_points_definition: "Definitionspunkte", autres_outils: "{f}: Werkzeug wählen",
    actualiser_rapports_titre: "Erzeugt die Seiten aller Auswertungen aus dem Schaltplan neu", outils_page_type: "Seitenwerkzeuge ({p})",
    barre_schema: "Schaltplan", barre_implantation: "Montageaufbau", barre_garde: "Deckblatt", barre_rapport: "Auswertung",
    g_fichiers: "Projekt und Seiten", g_historique: "Verlauf", g_selection: "Auswahl", g_liaisons: "Verbindungen", g_appareils: "Betriebsmittel und Makros",
    g_dessin: "Grafik", g_relecture: "Prüfung", g_effacer: "Löschen", g_vue: "Ansicht", g_montage: "Schrank und Montageplatte", g_cablage: "Schienen und Verdrahtung",
    g_fils: "Leiter", barre_etat: "Statusleiste", poignee_gauche: "Breite des Projektbereichs", poignee_droite: "Breite des Eigenschaftenbereichs",
    largeur_px: "{l} Pixel", etat_aucune_page: "Keine Seite", etat_page: "{p} · {i}/{n}", etat_page_titre: "Seiten des Projekts: Klick zum Anzeigen",
    etat_accrochage: "Fang {d} mm", etat_accrochage_titre: "Gesetzte Punkte rasten in einem Raster von {d} mm ein", etat_curseur: "X {x} · Y {y} mm",
    etat_curseur_vide: "X — · Y — mm", etat_curseur_titre: "Zeigerposition auf der Seite (mm; im Montageaufbau echte mm)", etat_zoom: "{z} %",
    etat_zoom_nom: "Zoom {z} %: ändern", etat_zoom_titre: "Zoom (100 %: echte Grösse der Seite)", nom_outil_placer: "Symbol platzieren",
    nom_outil_implanter: "Betriebsmittel platzieren", nom_outil_macro: "Makro einfügen", nom_outil_coller: "Einfügen", nom_outil_blindage: "Schirm", etat_selection: "Auswahl: {o}",
    etat_sans_constat: "Keine Meldung", etat_controles: "{e} Fehler, {a} Warnung(en)", etat_controles_ok: "Keine Fehler und keine Warnungen",
    etat_controles_titre: "Klick: Prüfungen öffnen", etat_lecture: "Nur lesen",
    etat_lecture_titre: "Projekt schreibgeschützt: nichts kann geändert werden", etat_ecriture: "Schreiben",
    etat_ecriture_titre: "Projekt beschreibbar: jede Änderung wird sofort gespeichert", etat_verrouillee: "Gesperrt von {q}",
    etat_enregistrement: "Speichern…", etat_non_enregistre: "Nicht gespeichert", etat_enregistre: "Gespeichert",
    etat_enregistre_titre: "Alle Änderungen sind auf dem Server gespeichert", etat_enregistre_le: " (zuletzt um {h})",
    type_page_rapport: "Auswertung", prop_repere: "BMK", prop_nom: "Name", prop_type: "Typ", prop_echelle: "Massstab", prop_formulaire: "Formular",
    prop_indice: "Revisionsindex", prop_rang: "Position", prop_aucune_selection: "Ein Objekt der Seite anklicken, um seine Eigenschaften zu sehen.",
    prop_touches_selection: "R drehen · M spiegeln · Tab Variante · E, D, O je nach Objekt · Entf löschen", prop_fonction: "Funktion",
    prop_representation: "Darstellung", prop_points: "Anschlüsse", prop_externe: "Externe Darstellung", prop_general: "Allgemein",
    prop_renvois: "Querverweise", prop_article: "Artikel", prop_aucun_renvoi: "Keine weitere Darstellung des Betriebsmittels.",
    prop_sans_article: "Kein Artikel", prop_designation_objet: "Bezeichnung", prop_taille: "Grösse", prop_voir_schema: "Im Schaltplan zeigen ({p}) →", prop_voir_implantation: "Im Montageaufbau zeigen ({p}) →",
    sel_placement: "Symbol", sel_liaison: "Verbindungspunkt", sel_ligne_liaison: "Verbindungslinie", sel_interruption: "Unterbrechungspunkt",
    sel_definition: "Potenzialdefinitionspunkt", sel_definition_liaison: "Verbindungsdefinitionspunkt", sel_objet: "Grafisches Objekt",
    sel_boite_noire: "Black Box", sel_point_appareil: "Geräteanschlusspunkt", sel_definition_cable: "Kabeldefinition", sel_blindage: "Schirm",
    sel_implantation: "Platziertes Betriebsmittel", sel_objet_implantation: "Montageaufbau-Objekt", sel_accessoire_implantation: "Zubehör",
    sel_bord_macro: "Makrokasten", titre_nouvel_appareil: "Neues Betriebsmittel",
    menu_contextuel_de: "Menü von {o}", n_objets: "{n} Objekte", n_appareils: "{n} Betriebsmittel", n_cables: "{n} Kabel", n_ports: "{n} Ports",
    a_proprietes: "Eigenschaften…", a_modifier_appareil: "Betriebsmitteleigenschaften…", a_changer_article: "Artikel tauschen…",
    a_aller_a: "Gehe zu", a_aller_au_symbole: "Gehe zu Symbol", a_dans_navigateur: "Im Betriebsmittel-Navigator ({r})",
    a_variante: "Variante", variante_n: "Variante {v}", a_renvois_croises: "Querverweise…", a_renvoi_paire: "Paarverweis",
    a_nb_conducteurs: "Anzahl Leiter…", a_taille_boite: "Grösse der Black Box…", a_point_boite: "Neuer Geräteanschlusspunkt…",
    a_symbole_boite: "Symbol in die Black Box…", a_representation_noeud: "Darstellung des Knotens…", a_ordre_noeud: "Nächste Verbindungsreihenfolge",
    a_cle_interruption: "Unterbrechungspunkt umbenennen…", a_modifier_texte: "Text bearbeiten…", a_style_trait: "Linie…", a_ouvrir_lien: "Link öffnen",
    a_modifier_point: "Anschlusspunkt umbenennen…", a_connexion_externe: "Externe Verbindung", a_source_etoile: "Sternquelle", a_tous_renvois: "Alle Querverweise anzeigen", a_ouvrir_cable: "Kabel öffnen",
    a_affecter_cable: "Adern zuordnen…", a_changer_article_cable: "Kabelartikel tauschen…", a_reglages_cable: "Kabeleinstellungen…", a_generer_cables: "Kabel automatisch erzeugen…", a_supprimer_cables_auto: "Automatisch erzeugte Kabel löschen…", generer_cables_titre: "Kabel automatisch erzeugen", generer_pages: "Seiten (leer: ganzes Projekt):", generer_pages_aide: "Namen durch Kommas getrennt; nur Verbindungen, die den Einbauort wechseln (+S01 → +FELD), werden verkabelt", generer_article: "Artikel (leer: ausgewählt):", generer_completer: "Nur vorhandene Kabel vervollständigen", cables_generes: "{c} Kabel erzeugt, {k} vervollständigt, {l} Verbindung(en) ausgelassen", cables_laisses: "Ausgelassen: {l}", supprimer_cables_auto_texte: "Die {n} automatisch erzeugten Kabel ({l}) löschen? Manuelle Kabel bleiben.", aucun_cable_auto: "Kein automatisch erzeugtes Kabel", cables_auto_supprimes: "{n} automatische(s) Kabel gelöscht", section_alternative: "Alternativer Querschnitt (14 AWG):", section_alternative_info: "alt. {s}", cable_automatique: "Automatisch erzeugt", cable_automatique_info: "automatisch",
    a_voir_implantation: "Im Montageaufbau zeigen", a_voir_schema: "Im Schaltplan zeigen", a_accessoires_proposes: "Vorgeschlagenes Zubehör…",
    a_dimensions_objet: "Abmessungen…", a_article_objet: "Artikel tauschen…", a_accessoire_rail: "Schienenzubehör…", a_potentiel_proprietes: "Potenzialeigenschaften…",
    a_surligner_potentiel: "Potenzial hervorheben", a_potentiel_navigateur: "Im Potenzial-Navigator öffnen",
    a_supprimer_segment: "Segment löschen", a_quitter_outil: "Werkzeug beenden", a_proprietes_page: "Seiteneigenschaften…",
    a_inserer: "Einfügen", a_ouvrir_page: "Öffnen", a_ouvrir_page_onglet: "In neuem Tab öffnen", a_renommer_page: "Umbenennen…",
    a_couper_pages: "Seiten ausschneiden", a_copier_pages: "Seiten kopieren", a_coller_pages: "Seiten einfügen…",
    a_numeroter_pages: "Seiten nummerieren…", r_presse_pages_vide: "Keine Seite kopiert oder ausgeschnitten", r_couper_autre_projet: "Ausgeschnittene Seiten werden nur in ihr Projekt eingefügt: kopieren Sie sie, um sie in ein anderes Projekt zu übernehmen", pages_autre_projet: "Seiten des Projekts {p}",
    r_page_rapport_seule: "Eine Auswertungsseite entsteht aus ihrer Auswertung",
    pages_en_presse: "{n} Seite(n) {m}: Seiten einfügen auf einer Struktur oder Seite des Baums",
    pages_mode_copiees: "kopiert", pages_mode_coupees: "ausgeschnitten", pages_choisies_n: "{n} Seite(n) gewählt (Umschalt+Klick)",
    proprietes_page_titre: "Seiteneigenschaften {p}", cartouche_page: "Plotrahmen",
    proprietes_libres: "Freie Eigenschaften", proprietes_libres_aide: "Name=Wert, getrennt durch «;» (leerer Wert: entfernt)",
    appareils_suivent: "Die Betriebsmittel der Seite folgen ihrer Struktur", page_proprietes_ecrites: "Seite {p} geändert",
    appareils_suivis: "Mitgenommene Betriebsmittel: {l}", type_page_aide: "Der Seitentyp wechselt nur auf einer Seite ohne Schaltplaninhalt",
    numeroter_pages_titre: "Seiten nummerieren", portee_pages: "Seiten", portee_selection: "Gewählte Seiten ({n})",
    portee_structure: "Struktur {s}", portee_projet: "Ganzes Projekt", debut_numero: "Startwert", pas_numero: "Schrittweite",
    garder_intervalle: "Intervall beibehalten", garder_intervalle_aide: "1, 2, 3, 8 ab 2 → 2, 3, 4, 9 (die Schrittweite wird ignoriert)",
    garder_texte: "Text beibehalten", sous_pages: "Unterseiten (10a, 10.1)", sous_pages_garder: "Beibehalten",
    sous_pages_numeroter: "Fortlaufend nummerieren", sous_pages_principales: "In Hauptseiten umwandeln",
    par_structure: "Strukturorientiert", apercu_resultat: "Vorschau des Ergebnisses",
    apercu_pages_titre: "Vorschau: {n} Seite(n), {c} geändert", apercu_conflit: "* Name schon vergeben: nichts wird geschrieben, solange einer bleibt",
    apercu_bloquee: "× Seite kann nicht geschrieben werden (von einem anderen Benutzer gesperrt oder ausserhalb Ihrer Rechte): die Ausführung würde abgelehnt. Entfernen Sie diese Seiten oder wählen Sie im Seitennavigator «Gewählte Seiten» ohne sie.",
    apercu_retirer_bloquees: "{n} gesperrte Seite(n) entfernen",
    pages_numerotees: "{n} Seite(n) nummeriert", coller_pages_titre: "{n} Seite(n) einfügen: Struktur anpassen",
    structure_cible: "Zielstruktur", structure_cible_aide: "Ihre Strukturkennzeichen ersetzen die jeder Seite (=A2: =A1+S01 → =A2+S01)",
    premier_numero: "Erste Seitennummer", premier_numero_aide: "Leer: anhängen in der Struktur (Kopie) oder Nummer beibehalten (Verschieben)",
    numeros_pages: "Nummern, eine pro Seite", numeros_pages_aide: "Durch Kommas getrennt, in der Reihenfolge der Seiten; leer: ab der ersten Nummer",
    insertion_nouveaux: "Neu nummerieren, wenn das Kennzeichen vergeben ist", pages_collees: "{n} Seite(n) kopiert", pages_deplacees: "{n} Seite(n) verschoben",
    repere_renumerotes: "neu nummeriert: {l}",
    a_nouvelle_page_avant: "Neue Seite davor…", a_nouvelle_page_apres: "Neue Seite danach…", a_exporter_pdf_structure: "PDF der Struktur",
    a_exporter_dxf_page: "DXF der Seite", a_ouvrir_bornier: "Klemmleiste öffnen", a_ouvrir_fiche: "Stecker öffnen", a_ouvrir_automate: "Karte öffnen", a_automates: "SPS", a_mnemoniques_auto: "Automatische symbolische Adressen…", a_deplacer_es: "SPS-Ein-/Ausgänge verschieben…", a_importer_affectation: "Zuordnungsliste importieren…", a_exporter_affectation: "Zuordnungsliste exportieren", a_modifier_point_automate: "Anschluss bearbeiten…", r_un_point_automate: "einen SPS-Anschluss wählen",
    a_placer_page: "Auf der Seite platzieren", a_placer_implantation: "Im Montageaufbau platzieren", a_ajouter_bornes: "Klemmen hinzufügen…",
    a_ajouter_broches: "Stifte hinzufügen…", a_ajouter_points: "Anschlüsse hinzufügen…", a_numeroter_selection: "Betriebsmittel nummerieren…",
    a_edition_masse_objets: "Betriebsmittel bearbeiten…", a_supprimer_appareil: "Löschen…", a_placer_fonction: "Platzieren",
    a_placer_boite_noire: "Als Black Box platzieren", a_choisir_implantation: "Platzieren oder auswählen", a_modifier_port_bus: "Busdaten des Ports…",
    a_relier_ports: "Ports verbinden…", a_delier_ports: "Ports trennen…", a_borne_principale: "Hauptklemme", a_borne_reserve: "Reserveklemme",
    a_borne_pont: "Brücke zur nächsten Klemme…", a_borne_monter: "Nach oben", a_borne_descendre: "Nach unten", a_renumeroter_bornier: "Klemmleiste neu nummerieren",
    a_proprietes_bornes: "Klemmeneigenschaften…", a_supprimer_borne: "Klemme löschen…", a_supprimer_broche: "Stift löschen…", a_aller_insertion: "Gehe zur Seite", a_actualiser_insertion: "Aktualisieren",
    a_detacher_insertion: "Lösen…", a_onglet_suivant: "Nächster Tab", a_onglet_precedent: "Vorheriger Tab", a_fermer_onglet: "Tab schliessen",
    a_fermer_autres_onglets: "Andere Tabs schliessen", a_deplacer_onglet_gauche: "Nach links verschieben", a_deplacer_onglet_droite: "Nach rechts verschieben",
    a_menu_projet: "Geöffnetes Projekt", a_nouveau_depuis_modele: "Neues Projekt aus Vorlage…", a_importer_projet_xml: "Projekt-XML…",
    a_copier_projet: "Neues Projekt daraus…", a_exporter_projet_xml: "Projekt-XML exportieren",
    r_sans_appareil: "Kein Betriebsmittel", r_sans_fonction: "Keine Funktion", r_vue_ensemble: "Nicht in einer Übersichtsdarstellung",
    r_une_variante: "Nur eine Variante zulässig", r_sans_potentiel: "Kein Potenzial", r_page_rapport: "Auswertungsseite (generiert)",
    r_sans_structure: "Seite ohne Struktur", r_rien_a_placer: "Alle Funktionen platziert, oder keine Schaltplanseite geöffnet",
    r_page_schema: "Eine Schaltplanseite öffnen", r_deux_ports: "Zwei Ports wählen", r_deja_principale: "Bereits Hauptklemme",
    r_premiere_borne: "Erste Klemme", r_derniere_borne: "Letzte Klemme", r_un_onglet: "Nur ein Tab geöffnet", r_premier_onglet: "Erster Tab",
    r_dernier_onglet: "Letzter Tab", r_aucun_projet_modele: "Kein Projekt zum Kopieren", r_profil_sans_version: "Profil ohne aktive Version",
    potentiel_court: "Potenzial", potentiel_surligne: "Potenzial {p} hervorgehoben (Esc zum Löschen)", aucun_accessoire_propose: "Kein Zubehör vorgeschlagen",
    rien_a_implanter: "{r}: nichts zu platzieren (Funktionen platziert oder ohne Abmessungen)", page_renommee: "Seite {p} umbenannt",
    confirmer_supprimer_appareil: "Betriebsmittel {r}, seine Funktionen und alle ihre Darstellungen löschen?",
    confirmer_supprimer_appareils: "{n} Betriebsmittel ({r}), ihre Funktionen und alle ihre Darstellungen löschen?",
    appareils_supprimes: "{n} Betriebsmittel gelöscht", confirmer_supprimer_borne: "Klemme {r} (alle Etagen), ihre Symbole und Brücken löschen?",
    confirmer_supprimer_broche: "Stift {r} und seine Symbole löschen?", borne_supprimee: "Klemme {r} gelöscht", broche_supprimee: "Stift {r} gelöscht", etat_selection_multiple: "{n} Objekte ausgewählt (Umschalt+Klick: hinzufügen oder entfernen)",
    raccourci_contextuel: "Kontextmenü der Auswahl oder des aktiven Elements", touche_menu: "Menütaste", raccourci_clic: "Klick",
    raccourci_selection_multiple: "Zur Auswahl hinzufügen oder daraus entfernen", onglets_pages: "Geöffnete Seiten",
    onglet_aide: "Mittelklick: schliessen · ziehen: verschieben · Rechtsklick: Menü",
    onglets_vide: "Keine Seite geöffnet: eine Seite im Projektbaum wählen.", nom_projet_aide: "Startseite, anderes Projekt, Eigenschaften", lecture_partielle: "Lesen beschränkt auf die Strukturen {s}: der Rest des Projekts wird nicht angezeigt",
    recherche_projet: "Projekt · {p}", importer: "Importieren", importer_projet_xml_titre: "Projekt-XML importieren…",
    code_projet_vide: "Projektkürzel (leer: das der Datei)", titre_projet_vide: "Titel (leer: der der Datei)",
    projet_importe: "Projekt {c} importiert ({n} Hinweis(e))", modele_aide: "Ein Basisprojekt des Profils oder die vollständige Kopie eines Projekts (Seiten, Betriebsmittel, Makros, ohne Revisionen) unter einem neuen Kürzel.",
    modele_source: "Vorlage", projet_cree_depuis: "Projekt {c} aus {m} angelegt",
    accueil_bonjour: "Guten Tag", accueil_bonjour_nom: "Guten Tag, {n}", accueil_sous: "Ein Projekt fortsetzen oder ein neues beginnen.",
    accueil_modele_sous: "Basisprojekt des Profils oder Kopie eines Projekts", accueil_importer_sous: "Projekt-Austauschdatei (.xml)", accueil_profils: "Profile",
    accueil_profil_nouveau: "Neues Projekt im Profil {p}", accueil_n_projets: "{n} Projekt(e)", accueil_recents: "Zuletzt geöffnete Projekte",
    accueil_tous: "Alle Projekte", accueil_filtrer: "Projekte filtern", accueil_vide: "Noch kein Projekt: das erste anlegen.",
    accueil_retour: "Zurück zum Projekt {p} →", accueil_pages: "{n} Seite(n)", accueil_modifie: "geändert {d}", accueil_par: "von {q}",
    accueil_ouvert: "Geöffnet", accueil_sans_revision: "Ohne Revision", accueil_revision_figee: "Rev. {i}",
    accueil_revision_en_cours: "Revision {i} in Arbeit", accueil_revision_brouillon: "Revision in Arbeit", accueil_version: "tableau {v}",
    accueil_col_projet: "Projekt", accueil_col_modifie: "Geändert", accueil_col_pages: "Seiten", accueil_col_appareils: "Betriebsmittel",
    accueil_col_revision: "Revision",
    a_inserer_symbole: "Symbol…", a_centre_insertion: "Einfügezentrum…", onglet_insertion: "Einfügen",
    centre_insertion: "Einfügezentrum", ci_rechercher: "Symbol, Artikel oder Makro suchen", ci_genre: "Anzeigen",
    ci_symboles: "Symbole", ci_articles: "Artikel", ci_macros: "Makros", ci_favoris: "Favoriten", ci_categorie: "Kategorie",
    ci_toutes: "Alle", ci_favori: "Favorit (hinzufügen oder entfernen)", ci_vide: "Nichts anzuzeigen",
    ci_aide: "Auf ein Symbol oder einen Artikel klicken (oder Enter), dann auf die Seite, oder auf die Seite ziehen: das Betriebsmittel wird beim Platzieren mit dem nächsten BMK erzeugt. Jeder Klick platziert das nächste; Esc beendet.",
    ci_tout: "Alle", ci_aide_recherche: "Leerzeichen: und · |: oder · -Wort: ohne · * ?: Platzhalter · \"genauer Begriff\"",
    ci_page_schema: "Eine Schaltplanseite öffnen, um ein Symbol zu platzieren", ci_proprietes: "Eigenschaften: {s}", ci_repere: "BMK",
    ci_repere_aide: "Von der Nummerierung vorgeschlagen; ein bestehendes BMK fügt die Funktion diesem Betriebsmittel hinzu", ci_texte_fonction: "Funktionstext",
    ci_pose: "{r} platziert · klicken für das nächste, Esc beendet",
    aide_poser_symbole: "Auf die Seite klicken, um {f} zu platzieren (neues Betriebsmittel, BMK vorgeschlagen) · Variante {v} (zulässig: {va}) · Tab nächste Variante · R drehen · M spiegeln · Esc beendet",
  },
  en: {
    nouvelle_page: "+ Page", supprimer_page: "Delete page", selection: "Selection", angle: "Angle", t: "T",
    interruption: "Interruption point", potentiel: "Potential def.", definition_liaison: "Connection def.", texte: "Text",
    supprimer: "Delete", ajuster: "Fit", appareils: "Devices", controles: "Checks", potentiels: "Potentials",
    lecture_seule: "read-only", ecriture: "write", aucun_projet: "No project in the database.",
    numero_page: "Page number:", nom_page: "Page name:", structure_page: "Page structure (=A1+S01):",
    confirmer_suppression_page: "Delete page {p} and what is drawn on it? Devices stay in the project, unplaced (Ctrl+Z brings it back).",
    cle: "Interruption point key (potential or connection name):",
    pot_nom: "Potential name (empty = computed):", pot_tension: "Voltage (+24VDC, 230VAC…):", pot_nature: "Nature:",
    pot_role: "Role (L1, N, PE, plus, moins, signal…):", dl_numero: "Connection number (W1…):", dl_couleur: "Colour:",
    dl_section: "Cross-section (mm²):", texte_objet: "Text:", aucune_page: "No page: create a page.",
    aide_selection: "Click: select · drag: move · Tab next variant (Shift+Tab previous) · R rotate · M mirror · Del delete · PgUp/PgDn: pages",
    aide_placer: "Click on the page to place {f} · variant {v} (allowed: {va}) · Tab next variant · R rotate · M mirror · Esc cancels",
    aide_angle: "Click to place an angle ({d}) · R rotate", aide_t: "Click to place a T ({d}) · R rotate",
    aide_interruption: "Click to place an interruption point (connection towards: {d}) · R rotate",
    aide_potentiel: "Click on a connection to define a potential on it",
    aide_definition_liaison: "Click on a connection to define number, colour, cross-section",
    hors_liaison: "A definition point goes on a connection: click on a connection line",
    aide_texte: "Click to place a text", aide_supprimer: "Click an object to delete it",
    ligne_liaison: "Connection line",
    aide_ligne_liaison: "Click a connection point, then the other: they need not be aligned (EPLAN's Draw connection)",
    aide_ligne_liaison_fin: "Click elsewhere for a bend, on the second connection point to finish (double-click or Enter: finish here) · Esc cancels",
    double: "Double junction", selection_symboles: "Symbol selection", symbole: "Symbol or symbol macro", macro_symbole: "Symbol macro {m}", aide_placer_macro: "Click on the page to place {f} with symbol macro {m} · rotation {r}° · R rotate · Esc cancels", rotation_macro: "rotation {r}° (R rotates)", autre_representation: "Macro {m} also has a {r} representation (variant {v}). Insert it, linked to the same devices?", aide_autre_representation: "Go to a {r} page and click to place the linked representation", bornes_ecrasees: "terminal designations overwritten: {l}", interruptions_ecrasees: "interruption points overwritten: {l}", usage_bord: "Macro box usage", usage_definissant: "defining (defines the variant)", usage_referencant: "referencing (macro defined elsewhere)", rotation_insertion: "Rotation",
    aide_selection_noeud: " · O (node): wiring order, next targets",
    aide_reperes_schema: "guides: dotted lines to aligned connection points, green if they will connect; snaps to a nearby alignment · Alt: no snapping",
    aide_selection_schema: " · drag a symbol: guides to aligned connection points (green: will connect), snapping (Alt: no snapping)",
    ordre_noeud: "Order at node: {o}", ordre_lecture: "reading order",
    representation_noeud: "Node representation", representation_projet: "project setting",
    representation_point: "dot", representation_t: "T", representation_t_seulement: "T-junction only",
    modifier_potentiel: "Edit potential", pot_type: "Potential type (L1, N, PE, plus, moins…):",
    pot_couleur: "Colour:", pot_section: "Cross-section (mm²):",
    couleur_BK: "Black", couleur_BN: "Brown", couleur_RD: "Red", couleur_OG: "Orange", couleur_YE: "Yellow",
    couleur_GN: "Green", couleur_BU: "Blue", couleur_VT: "Violet", couleur_GY: "Grey", couleur_WH: "White",
    couleur_PK: "Pink", couleur_GNYE: "Green-yellow",
    sans_symbole: "no symbol in the library", aucun: "none",
    schema_controle: "Scheme:", schema_standard: "standard", traduire: "Translate",
    traduction_faite: "{n} text(s) translated, {a} segment(s) missing from the dictionary",
    filtre_exemple: "-K1, :1, coil…",
    segment: "Segment", casse_sortie: "Case of the translations", casse_dictionnaire: "according to dictionary", casse_majuscules: "upper case", casse_minuscules: "lower case", casse_initiale: "first letter upper case", respecter_casse: "Case-sensitive", segment_standard: "standard setting", segment_entree: "Entire entry", segment_phrase: "Sentence", segment_mot: "Word",
    schema_controle_change: "check scheme: {s}",
    masquer_traites: "Hide processed", traite: "processed", marquer_traite_court: "Mark as processed",
    marquer_traite: "Mark as processed: {m}", rouvrir_constat: "Reopen (processed)", rouvrir_constat_l: "Reopen, processed: {m}", commentaire_traite: "Comment (optional):",
    traite_par: "processed by {p} on {d}", message_traite: "message processed", message_rouvert: "message reopened",
    traites_masques: "{n} processed hidden",
    en_ligne: "Online check",
    en_ligne_refus: "input refused",
    nouvel_appareil: "+ Device from a part", article: "Part", structure: "Structure", identifiant: "Device tag (empty = proposed)",
    libelle: "Label", creer: "Create", appareil_cree: "device created", article_requis: "Choose a part",
    bornes: "+ terminals", article_borne: "Terminal part:", nombre_bornes: "Number of terminals:", aller: "Go to page {p}",
    haut: "top", bas: "bottom", gauche: "left", droite: "right", lecture_refusee: "Read-only",
    page_verrouillee: "Page locked by {q} since {h}: read-only",
    reserve_par: "Reserved by {q}: read-only",
    reserve_court: "reserved by {q}",
    modifie_par: "{q} changed the project ({n} object(s))", profil_modifie: "Project profile changed by {q}: macros reloaded",
    modifie_par_attente: "{q} changed the project: reload when you are done",
    recharger: "Reload",
    verrou_pris: "{q} reserved {c}",
    verrou_rendu: "{c} is free again",
    aide_lecture: "Read-only · click: select · PgUp/PgDn: pages · Alt+drag: pan the view",
    bornier: "Terminal strip", ouvrir_bornier: "terminal strip", renumeroter: "Renumber", fermer: "Close", rang: "Row", borne: "Terminal",
    niveau: "Lvl.", exterieur: "External", interieur: "Internal", potentiel_col: "Potential", ponts: "Jumpers",
    reserve: "Spare", plus_reserve: "Not spare", pont_suivante: "Jumper ↓", supprimer_pont: "Delete jumper to {b}",
    monter: "Move up", descendre: "Move down", type_pont: "Jumper type:",
    debut_numerotation: "Number starting from:", garder_reserves: "Spare terminals keep their number",
    aucune_suivante: "No next terminal on the same level",
    principale_col: "M/A", borne_principale: "Main terminal (carries the part)", borne_auxiliaire: "Auxiliary terminal",
    rendre_principale: "Make this function the main terminal", article_bornes: "Part of the checked terminals",
    tout_cocher: "Check all", aucune_cochee: "Check at least one terminal",
    article_des_bornes: "Part for {n} terminal(s):", bornes_changees: "Part {a} assigned to {n} terminal(s)",
    proprietes_bornes: "Properties of the checked terminals", proprietes_des_bornes: "Properties of {n} terminal(s)",
    changer_texte_borne: "Change the function text", texte_borne: "Function text (empty: cleared)",
    reserve_bornes: "Spare", inchangee: "unchanged", oui_reserve: "yes", non_reserve: "no",
    points_bornes: "Connection point designations (all, separated by ¶ or ; — empty: unchanged)", proprietes_libres_bornes: "User-defined properties (name=value; name=: removed)", article_masse: "Part (empty: unchanged; the levels follow the part)",
    bornes_modifiees: "{n} terminal(s) modified", texte_col: "Text",
    numeroter_liaisons: "Number connections",
    liaisons_numerotees: "{n} connection(s) numbered",
    numeroter_reperes: "Number device tags",
    apercu_reperes: "{n} device tag(s) to renumber, {c} kept:\n\n{liste}",
    aucun_repere: "no device tag to renumber ({c} kept)", reperes_numerotes: "{n} device tag(s) renumbered",
    navigateur_cables: "Cable navigator", navigateur_fiches: "Plug navigator", navigateur_potentiels: "Potential navigator",
    aucun_cable: "no cable", aucune_fiche: "no plug", aucun_potentiel: "no potential",
    navigateur_bus: "Bus navigator", aucun_port_bus: "no bus port", systeme_bus: "Bus system",
    col_ordre_station: "Order", col_carte: "Card", col_port: "Port", sens_port: "Direction", sens_entree: "input", sens_sortie: "output",
    sens_aucun: "both", maitre_bus: "Master", col_relie_a: "Connected to", col_cable_bus: "Bus cable", relier_ports: "Connect",
    delier_ports: "Disconnect", relier_deux_ports: "Choose two ports to connect", aucune_liaison_bus: "no bus connection",
    delier_confirmer: "Remove {n} bus connection(s)?", donnees_bus: "Bus data", poles_point: "Poles",
    poles_aide: "Poles, separated by commas ({d}: the designation):", format_station: "from the station", cpu: "CPU",
    navigateur_automates: "PLC navigator", aucun_point_automate: "no PLC point", col_chassis: "Rack",
    col_emplacement: "Slot", col_voie: "Channel", mnemoniques_auto: "Automatic symbolic addresses",
    format_mnemonique: "Format ({nom}, {identifiant}, {repere}, {point}, {adresse}, {carte}):", remplacer_mnemoniques: "Replace symbolic addresses already entered",
    mnemoniques_auto_rapport: "{a} symbolic address(es) written, {i} ignored, {c} in conflict", deplacer_es: "Move PLC inputs/outputs",
    point_cible: "Target point:", toute_la_voie: "Whole channel", es_deplacees: "{n} point(s) moved", choisir_un_point: "Choose a PLC point",
    aucun_point_compatible: "no other point of the same signal type", format_fichier: "Format:", importer_affectation: "Import an assignment list",
    affectation_importee: "{a} applied, {i} ignored, {c} in conflict", affectation_conflits: "Conflicts: nothing is written. Write what applies anyway?",
    modifier_point_automate: "Edit point", voie: "Channel",
    station: "Station", carte_cpu: "CPU of the station", format_station_libelle: "Address format of the station (carried by the CPU):",
    carte_sans_station: "card without a station", changer_article: "Change part",
    echanger_conducteur: "Exchange its connection with this conductor", conducteurs_echanges: "connections of conductors {a} and {b} exchanged", position_hors_article: "— kept without template —",
    reseau_physique: "Physical network", interface_bus: "Bus interface", port_principal: "Main bus port",
    col_origine: "Origin", origine_schema: "schematic", origine_saisie: "entered", noms_cpu: "CPU names (separated by commas):",
    changer_article_rapport: "{r} point(s) kept, {t} surplus (kept), {m} created. Change the part?", en_trop: "Surplus",
    conducteurs_libres: "{n} free of {t}", broches_n: "{n} pin(s)", broches_libres: "{n} not placed",
    bornes_n: "{n} terminal(s)", non_place: "not placed",
    boite_noire: "Black box", aide_boite_noire: "Click on the page to place the black box of {f} (top left corner) · R: side of the points ({d}) · Esc cancels",
    aide_boite_noire_vide: "Black box: choose a function in the devices panel",
    sans_symbole_bn: "no symbol in the library: placed as a black box",
    designations_libres: "Free connection points (designations separated by commas):",
    taille_boite: "Width × height (mm):", nouveau_point: "Designation of the new point:", designation_point: "Point designation:",
    aide_selection_bn: " · black box: D size, N new point, S symbol in the box · point: E designation (PLC point: address and symbolic address)",
    fonction_du_point: "Device function:", symbole_dans_boite: "Symbol in the black box",
    autre_appareil: "or function of another device (DT, nested: -U1-H1):", reprise: "Adopt device tag",
    aide_reprise: "Click to place a symbol without DT: it adopts the DT of the symbol to its left, or of the black box",
    reprise_gardee: " · {s} kept (H to change)",
    symbole_reprise: "Symbol (code):", direction_reprise: "Search direction:", reprise_gauche: "from the left",
    reprise_dessus: "from above", reprise_droite: "from the right (GOST)", reprise_dessous: "from below (GOST)",
    reprise_boites_seulement: "only from boxes", raccordes: "use connected devices as source and target (pins skipped)",
    appareil_inconnu: "unknown device: {r}", raccordes_info: "source and target without pins", blindage_externe: "external", aide_blindage_externe: "External representation type: connected on both sides, its connection leaves the connection list",
    article_cable_rapport: "{c}: {r}", repris: "kept", crees: "created", retires: "removed", hors_article: "kept without template",
    fonction_dans_boite: "Function shown:", nouvelle_fonction: "(new function of the device)",
    symbole_nouvelle_fonction: "Symbol code (new function):", nom_nouvelle_fonction: "Name of the new function:",
    macros: "Macros", macro: "Macro", variante: "Variant", jeu: "Value set", inserer: "Insert", sans_jeu: "(none)", reprendre_adresses: "Adopt PLC addresses",
    aide_macro: "Click on the page to insert macro {m} (insertion point) · Esc cancels",
    valeur_variable: "Value of {v} ({d}):", macro_inseree: "macro {m} inserted: {n} device(s)", renumerote: "renumbered",
    aucune_macro: "no macro in the profile", macro_page: "page", macro_fenetre: "window",
    macros_inserees: "Inserted macros", actualiser_macros: "Update macros", aucune_insertion: "no macro inserted",
    insertion_retournee: "↔ mirrored",
    a_jour: "up to date", perimee: "outdated", introuvable: "macro missing from the profile", mettre_a_jour: "Update",
    detacher: "Detach from the macro", confirmer_detacher: "Detach the insertion of {m}? The placed content remains.",
    macro_actualisee: "macro {m} updated: {n} device(s) kept, {r} redone, {a} added, {s} deleted",
    macros_a_jour: "no outdated insertion",
    miroir_macro: "Mirror (macro flipped)", inserer_bord: "Also insert the macro box",
    miroir_macro_aide: " · mirror {m} (M flips)", oui: "yes", non: "no",
    conflits_macro: "Update of {m}: values changed in the project and in the macro",
    conflits_texte: "For each field, keep the project value or take the macro value.",
    valeur_projet: "project: {v}", valeur_macro: "macro: {v}", champ_libelle: "label", champ_propriete: "property {p}",
    affectations_perdues: "conductor assignment lost: {l}",
    donnees_perdues: "project data not carried over (function or terminal removed): {l}",
    bords_reaffectes: "manual object assignment of the macro box kept: {l}", bords_perdus: "objects without successor, removed from the manual assignment of the macro box: {l}",
    pages_conservees: "page(s) kept, the project placed other objects on them: {l}",
    aide_affectation_bord: "Manual object assignment to macro box {b}: clicking an object adds or removes it ({n} assigned) · Enter saves · Esc cancels",
    affectation_bord: "macro box {b}: {n} object(s) assigned manually", attribution_manuelle: "Manual object assignment",
    cable: "Cable", affecter: "Assign", ouvrir_cable: "cable", aide_cable_vide: "Cable: choose a cable in the devices panel",
    aide_cable: "Click two points to draw the cable definition of {c} across the connections · Esc cancels",
    aide_cable_fin: "Click the second point of the line of {c} · Esc cancels", libre: "free", sans_conducteur: "no conductor",
    orpheline: "connection gone: {t}", desaffecter: "Unassign", affecter_a: "assign…", longueur: "length",
    confectionne: "assembled", ordre_source: "order: source (as in EPLAN)", ordre_trait: "order: line direction",
    brochage: "pin assignment", role_conducteur: "role {r}: reserved for {r} connections", point_blindage: "shield point",
    blindage: "Shield", raccord_fin: "point at the end", raccord_debut: "point at the start", raccord_aucun: "no point",
    aide_blindage: "Click two points to draw the shield of {c} across the connections (shield point at the second) · Esc cancels",
    aide_blindage_fin: "Click the second end of the shield of {c}, which carries the shield point · Esc cancels",
    conducteurs_affectes: "{n} conductor(s) assigned",
    fiche: "Plug", ouvrir_fiche: "plug", broche: "Pin", type_col: "Type", placee: "Placed", plus_broches: "+ pins", cable_conducteur: "Cable: conductor",
    type_broches: "Pin type:", nombre_broches: "Number of pins:",
    automate: "PLC", ouvrir_automate: "I/O", point: "Point", signal: "Signal", adresse: "Address", mnemonique: "Symbolic address",
    texte_fonction: "Function text", raccordement: "Connection", place: "Placed", adresser: "Address", plus_points: "+ points",
    bus: "Bus", adresse_station: "Station address",
    type_points: "Signal type:", nombre_points: "Number of points, or designations (L+, M):",
    debut_adresse: "Start address (byte; empty: the card's):", adresses_changees: "{n} address(es) changed",
    adresse_point: "Address of {p} (empty: clear):", mnemonique_point: "Symbolic address of {p} (empty: clear):",
    reglages_carte: "station {a} · rack {c} · slot {e} · start {d} · format {f}",
    importer_dxf: "Import DXF…", importer_dxf_titre: "Import a DXF onto the page (graphical elements)",
    dxf_x: "Insertion point x (mm):", dxf_y: "Insertion point y (mm):", dxf_echelle: "Scale:",
    dxf_importe: "{n} graphical element(s) imported (file units: {u})",
    dxf_hors: "{n} outside the sheet: check the scale and the insertion point",
    dxf_calques: "Layers to import (frame and title block of a tableau export unchecked: the page has its own)",
    dxf_calque: "layer {c} ({n})", dxf_aucun_calque: "choose at least one layer",
    dxf_calques_page: "layer(s) {l} imported: frame and title block doubled", dxf_cotes: "{n} dimension(s) exploded",
    dxf_hachures: "{n} hatch(es) (solid: filled surface, patterned: lines)", dxf_ilots: "{n} island(s): area with holes",
    dxf_non_gerees: "not imported: {l}",
    fusionner_xml: "Merge XML…", fusionner_xml_titre: "Merge an XML project into this project",
    pages_existantes: "Page with the same name:", pages_refuser: "refuse the merge", pages_ajouter: "append it with the next number", pages_ecraser: "overwrite the project page",
    xml_fusionne: "{p} page(s) and {a} device(s) added, {r} device(s) reused",
    taille_texte: "Font height (mm):", angle_texte: "Angle (°):", rempli: "Fill surface",
    alignement_texte: "Alignment:", alignement_gauche: "left", alignement_centre: "centred", alignement_droite: "right",
    pdf: "PDF", dxf: "DXF", rapports: "Reports", actualiser: "Update all", formulaire: "Form", premiere_page: "First page",
    structure_pages: "Page structure", filtre_donnees: "Data filter", ajouter_rapport: "Add report",
    aucun_rapport: "no report", pages_n: "{n} page(s)", regenerer: "Regenerate", rapports_actualises: "reports updated",
    confirmer_suppression_rapport: "Delete report {r} and its pages?", page_rapport: "report page: generated, not editable (update the report)",
    navigateur_implantation: "Panel layout navigator", armoire: "Enclosure", echelle: "Scale", cotes: "Dimensions", plaque: "Mounting panel", rail: "Rail",
    goulotte: "Wire duct", type_page: "Page type:", echelle_page: "Scale (1:5, 1:10…):",
    aide_implanter: "Click on the page to place {f} ({d} mm): on a rail, it snaps onto it · Esc cancels",
    aide_rail: "Click the start of the rail ({d}): snaps to the panel edge or the end of a profile, length up to the opposite edge or the next profile · R: horizontal / vertical · Alt: no snapping",
    aide_goulotte: "Click the start of the wire duct ({d}): snaps to the panel edge or the end of a profile, length up to the opposite edge or the next profile · R: horizontal / vertical · Alt: no snapping",
    aide_plaque: "Click inside the enclosure: the mounting panel is centred in it (elsewhere: its top left corner) · Alt: no snapping", aide_armoire: "Click the top left corner of the enclosure · Alt: no snapping",
    longueur_jusqua: "Proposed: up to {b}", ecart_precedent: "Gap to {p} (mm)", plaque_centree: "Mounting panel centred in enclosure {a}",
    objet_centre: "{o} centred in enclosure {a}", objets_alignes: "{n} objects aligned", objets_repartis: "{n} objects distributed",
    a_centrer_armoire: "Centre in the enclosure", a_aligner: "Align and distribute", a_aligner_gauche: "Align left", a_aligner_centre: "Centre horizontally",
    a_aligner_droite: "Align right", a_aligner_haut: "Align top", a_aligner_milieu: "Centre vertically", a_aligner_bas: "Align bottom",
    a_repartir_horizontal: "Distribute horizontally", a_repartir_vertical: "Distribute vertically",
    r_centrer_armoire: "Select a layout object (not an enclosure) on a page that has an enclosure",
    r_aligner: "Select at least two layout objects", r_repartir: "Select at least three layout objects",
    op_aligner: "Align", op_repartir: "Distribute", op_centrer: "Centre",
    a_decaler_textes: "Shift texts", a_decaler_textes_titre: "Move property texts that overlap or touch a line (one operation, Ctrl+Z)",
    op_decaler_textes: "Shift texts of", textes_decales: "Texts shifted: {n} symbol(s)", textes_restants: "{n} conflict(s) remain (Tools › Checks)",
    aucun_texte_decale: "No texts to shift", a_disposition_textes: "Text arrangement…", textes_article: "Part number",
    proprietes_affichees: "Displayed properties", proprietes_affichees_aide: "Checked: written next to the symbol, in this order (↑ ↓)",
    aff_repere: "Device tag", aff_libelle: "Function text", aff_technique: "Technical characteristics", aff_adresse: "PLC address and symbolic address",
    aff_points: "Connection point designations", aff_article: "Part number", aff_renvois: "Cross-references", aff_prop: "Property {n}",
    proprietes_du_standard: "Properties from the standard", position_bloc: "Block position", position_droite: "right of the symbol",
    position_gauche: "left of the symbol", position_haut: "above", position_bas: "below", alignement_bloc: "Line alignment",
    a_rechercher_projet: "Find in project…", a_remplacer_projet: "Replace…", op_remplacer: "Replace", onglet_resultats: "Results",
    titre_resultats: "Search results", recherche_terme: "Find what", recherche_casse: "Match case", recherche_mot_entier: "Whole word",
    recherche_page_seule: "Open page only", recherche_categories: "Search in", recherche_jokers: "Placeholders: * several characters, ? one character",
    a_chercher: "Find", recherche_bilan: "{n} result(s)", recherche_tronquee: "{n} results (list cut)", recherche_choisis: "{n} selected",
    cat_repere: "Device tags", cat_libelle: "Function texts", cat_proprietes: "Properties", cat_automate: "PLC addresses", cat_texte: "Free texts",
    cat_liaison: "Connection numbers", cat_potentiel: "Potentials", cat_page: "Page names", cat_revision: "Revisions",
    rch_identifiant: "Device tag", rch_libelle: "Text", rch_proprietes: "Property", rch_contenu: "Text", rch_textes: "Text", rch_numero: "Connection number",
    rch_nom: "Name", rch_cle: "Interruption point", rch_adresse: "Address", rch_mnemonique: "Symbolic address", rch_description: "Revision description",
    resultat_choisir: "Select for replace", resultat_non_modifiable: "Not modifiable: {r}", resultat_aller: "Go to the object",
    remplacer_par: "Replace with", remplacer_portee: "Replace in", remplacer_choisis: "the selected results ({n})", remplacer_tous: "all results",
    remplacer_bilan: "{n} value(s) replaced, {r} refused (Ctrl+Z undoes)", remplacer_refuse: "Refused: {r}",
    textes_vertical: "Vertical text", textes_standard: "as in the standard", textes_oui: "yes", textes_non: "no",
    textes_replacer: "Put the texts back in their default place",
    article_armoire: "Enclosure part:", horizontal: "horizontal", vertical: "vertical",
    longueur_mm: "Length (mm):", article_objet: "Part (empty: none):", taille_plaque: "Width × height (mm):",
    article_plaque: "Mounting panel part:", placer_tout: "place", sans_dimensions: "part without dimensions",
    place_ailleurs: "placed on {p}", lieu: "location {l}", occupe: "{n} dev., {o}/{l} mm",
    butee: "End stop", plaque_extremite: "End plate", separateur: "Separator", aucun_appareil: "no device to place",
    aide_selection_impl: " · layout: drag along the rail, D: length or size, R or Tab: rotate a device, a rail, a wire duct (horizontal / vertical), N: accessory on a rail, drag: snaps to the edges and centres of neighbours (Alt: no snapping), several objects: Edit › Align and distribute",
    prop_touches_implantation: "R or Tab rotate (device, rail, wire duct, routing path) · D length or size · N accessory on a rail · Del delete", miroir_implantation: "No mirroring on a layout: R or Tab rotates the object",
    accessoire_rail: "Rail accessory:",
    porte: "Door", decoupe: "Cut-out", vue: "View", vue_face: "front", vue_porte: "door", vue_gauche: "left side", vue_droite: "right side",
    vue_3d: "3D view", vue_3d_titre: "Enclosure in 3D", ouvrir_porte: "Open the door", fermer_porte: "Close the door",
    recentrer: "Recentre", exporter_glb: "Export (.glb)", exporter_step: "Export (.step)", accessoire: "Accessory", appareil_porte: "Door device",
    aide_3d: "Drag: rotate · right click or Shift + drag: pan · wheel: zoom · click: select · double-click a wire in the list: routing track specification · “Draw routing track”: its control points, with the mouse · Esc: close",
    aide_porte: "Click the top left corner of the door (dimensions of the enclosure of the location, or of the part)",
    aide_decoupe: "Click the top left corner of the cut-out", taille_decoupe: "Width × height of the cut-out (mm):",
    entree_cable: "Cable entry", aide_entree_cable: "Click the centre of the cable entry (cable gland)",
    article_entree: "Part (cable gland):", diametre_entree: "Diameter without part (mm):", dl_paire: "Pair index:", dl_externe: "External representation",
    aide_connexion_externe: "As in EPLAN: the connection is left out of the connection list, the connections navigator and the cable checks; it stays in the terminal strip.",
    externe_court: "ext.", aide_fonction_externe: "Right-click: external or normal representation (as in EPLAN: connections left out of the connection list and checks, part left out of the bill of materials)",
    nom_blindage: "Shield:", ordre_broches: "order: plug pin order", pe_multiples: "multiple PE allowed",
    entree_info: "entry {e}", exterieure_info: "{l} m outside the enclosure", enfichee: "plugged: {r}",
    paire_conducteur: "pair {p}", sous_blindage: "under shield {b}", blindage_exterieur: "outer shield (overall)",
    blindage_de_paire: "pair shield", reglages_cable: "Settings…", creer_article: "Create part…",
    entree_armoire: "Entry into the enclosure:", aide_entree: "field cable: designation of the cable entry (EC1, front or side view); through several mounting locations: EC1;EC5;EC6 (one per end in a location, two per location passed through)",
    longueur_exterieure: "Length outside the enclosure (m):", reference_article: "Part number:", fabricant_article: "Manufacturer:",
    article_cree: "Part {c} ({n} plug(s)): to be saved in the profile's bibliotheque/catalogues/",
    enregistrer_profil: "Save in the profile", remplacer: "Replace",
    profil_ecrit: "Saved in the profile: {f}; library reloaded", profil_remplace: "Replaced in the profile: {f}; library reloaded",
    chaine: "chain {r}", enficher: "Plug in…", embase: "Socket:",
    zone_interdite: "Restricted area", aide_zone_interdite: "Click the top left corner of the area where drilling is forbidden",
    taille_zone: "Width × height of the restricted area (mm):",
    portee_zone: "Forbidden:", portee_percage: "drilling (machining)", portee_placement: "placing devices (locked area)",
    a_bilan_thermique: "Thermal design…", a_thermique_armoire: "Thermal design…", a_simultaneite: "Simultaneity factor…",
    thermique_titre: "Thermal design", thermique_armoire_titre: "Thermal design {a}",
    thermique_aide: "Power dissipation of the placed devices (part attribute P_dissipee × simultaneity factor) and temperature rise of the enclosure (IEC/TR 60890, sheet steel). Reference values.",
    th_installation: "Installation:", th_t_ext: "Outside temperature (°C):", th_t_int_max: "Permitted inside temperature (°C):",
    th_simultaneite: "Simultaneity factor (0 to 1):", th_inst_libre: "single, free-standing on all sides", th_inst_mural: "single, wall-mounted",
    th_inst_extremite_libre: "first or last of a row, free-standing", th_inst_extremite_murale: "first or last of a row, wall-mounted",
    th_inst_milieu_libre: "middle of a row, free-standing", th_inst_milieu_mural: "middle of a row, wall-mounted",
    th_inst_milieu_mural_couvert: "middle of a row, wall-mounted, roof covered",
    th_champ: "{l} · enclosure {a}: {p} W dissipated by {n} device(s)", th_echauffement: "A = {s} m² · temperature rise {dt} K: {ti} °C inside for {te} °C outside ({tm} °C permitted)",
    th_refroidir: "Plan cooling of {q} W", th_sans_dims: "Temperature rise not calculated: the enclosure has no part with width, height and depth.",
    th_sans_valeur: "Placed without power dissipation: {l}", th_appareil: "  {r}: {p} W × {q} × {f} = {w} W", th_aucun: "No panel layout page in the project.",
    simultaneite_titre: "Simultaneity factor {r}", simultaneite_libelle: "Factor (0 to 1; empty: that of the enclosure):",
    a_importer_appareils: "Devices from a spreadsheet…", ia_titre: "Import devices ({f})",
    ia_aide: "{n} row(s). Assign each field of the file to a property: the device tag is required, the part gives the functions. Created devices are unplaced.",
    ia_ignorer: "(ignored)", ia_prop_repere: "device tag", ia_prop_article: "part", ia_prop_definition: "function definition", ia_prop_borne: "terminal designation",
    ia_prop_libelle: "device text", ia_schema: "Saved assignment scheme (replaces the fields below):", ia_mettre_a_jour: "Devices already present: take their text",
    ia_enregistrer: "Keep this scheme in the project under the name:", ia_fait: "{c} device(s) or terminal(s) created, {r} kept, {k} conflict(s)",
    ia_conflits: "Nothing written: {k} conflict(s).", ia_forcer: "Write the rows without conflict",
    portee_tout: "drilling and placing", a_legende_armoire: "Enclosure legend…", legende_titre: "Enclosure legend {p}",
    legende_aide: "With a legend, each device of the panel shows an item number instead of its device tag.",
    legende_mode: "Legend:", legende_aucune: "none (device tags written)", legende_fenetre: "window legend (on the page)",
    legende_page: "page legend (report « Enclosure legend »)", legende_x: "Window legend, X (mm; empty: right of the panel):",
    legende_y: "Window legend, Y (mm; empty: top of the panel):", a_dimensions_pose: "Enter dimensions and place…",
    dimensions_pose_titre: "Dimensions of {r}", dimensions_pose_aide: "Part {a} has no dimensions: enter those to place (before rotation).",
    forme_contour: "free contour (vertices)", points_contour: "Vertices x,y; x,y; … (mm from the top left corner, y downwards):",
    article_porte: "Door part (empty: enclosure dimensions):", article_supp: "part {n}",
    accessoires_proposes: "Proposed accessories", poser: "Place", ne_pas_poser: "Do not place",
    accessoires_aide: "Rail accessories from the part's accessory list: checked, they are placed on the rail and counted with the part.",
    proposition: "{q} × {n} {a} · rail {r} · from {s}", accessoires_poses: "{n} accessory(ies) placed",
    monte_porte: "door-mounted",
    usinages: "Machining", usinages_titre: "Machining and drilling plan", piece_usinee: "Part",
    exporter_dxf_piece: "DXF of the part", exporter_csv_usinages: "CSV", exporter_zip_usinages: "All (.zip)",
    machine_usinage: "Machine", machine_aucune: "(none)",
    format_machine_csv: "CSV", format_machine_dxf: "NC DXF", format_machine_gcode: "ISO G-code", format_machine_gabarit: "line template",
    machine_detail: "machine {n}, .{e} files", exporter_nc_usinages: "Machine files",
    usinages_resume: "{n} part(s), {u} machining operation(s)", usinages_aucune_piece: "no machined part (mounting panel, door, side wall)",
    usinages_aucun: "no machining on this part", usinages_orphelins: "{n} machining operation(s) on no part",
    aide_usinages: "Dimensions in mm from the bottom left corner of the part (centre of the machining) · click a row: show it · Esc: close",
    col_numero: "No.", col_usinage: "Machining", col_cote: "Dimension", col_profondeur: "Depth", col_pour: "For",
    col_remarque: "Remark", usinage_exception: "{m}: replaces {u}", usinage_programme: "{m}: subprogram {p} (instead of {u})",
    usinage_passage: "wiring opening",
    usinage_ersatz: "replacement cut-out (restricted area {z}), moved from {x}; {y}",
    type_trou: "hole", type_taraudage: "thread", type_decoupe_ronde: "round cut-out", type_decoupe_rectangulaire: "cut-out",
    type_decoupe_contour: "cut-out (free contour)",
    forme_decoupe: "Shape", forme_rectangulaire: "rectangular", forme_ronde: "round (diameter = width)",
    taille_decoupe_ronde: "Width × height, or diameter of a round cut-out (mm):",
    chemin: "Routing path", aide_chemin: "Click the start of the routing path ({d}): snaps to edges, length up to the neighbour · R: horizontal / vertical · Alt: no snapping",
    z_chemin: "In front of the panel at the start (mm):", z2_chemin: "In front of the panel at the end (mm; empty: as at the start):",
    section_utile: "Usable cross-section (mm²; empty: no fill check):",
    router: "Route wires…", fils_routes: "Routed wires", routage_absent: "wires not routed",
    routage_a_jour: "{n} wire(s) routed, {r} not routable · {m} m", routage_perime: "routing outdated: route again",
    routage_fait: "routing: {n} wire(s) routed, {r} not routable",
    rg_aide: "Empty field: setting of the standard (shown as a hint).", rg_standard: "standard ({v})", rg_nombre: "Positive number expected",
    rg_reserve: "Reserve at each end (mm)", rg_longueur_supplementaire: "Additional length per wire (mm)",
    rg_distance_max: "Maximum distance to the routing path network (mm)", rg_tolerance_goulottes: "Tolerance between wire ducts (mm)",
    rg_remplissage_max: "Maximum fill level of wire ducts (%)", rg_remplissage_alerte: "Fill level warning threshold (%)",
    rg_longueur_passage: "Length per wiring opening (mm)", rg_rayon_facteur: "Minimum bending radius (× diameter)",
    rg_courbure_longueur: "Bending radii in the length", rg_diagonale_section: "Diagonal connection from cross-section (mm²)",
    rg_diagonale_aide: "0: never, always an orthogonal connection.", rg_trace_plage: "Routing type in routing range",
    rg_diagonal: "diagonal (shortest way)", rg_orthogonal: "orthogonal",
    passage: "Wiring opening", aide_passage: "Click the top left corner of the wiring opening (through the mounting plate, a rail or a wire duct)",
    taille_passage: "Width × height of the opening (mm):", capacite_passage: "Capacity (mm²; empty: width × height):",
    longueur_passage: "Extra length per wire (mm; empty: the standard):",
    z_passage: "Front side, in front of the plate (mm):", z2_passage: "Rear side (mm; negative: behind the plate):",
    trace_impose: "Routing track specification", trace_passages: "Route through (in order: G1;C2;PC1; empty: none):",
    trace_figer: "fix the current routed track", trace_fait: "routing track specification saved: route again",
    trace_aide: "double-click a wire: routing track specification", statut_trace_impossible: "specification cannot be met",
    trace_fige: "fixed track", fil_passages: "wiring openings {l} (+{mm} mm)", fil_rayon: "bending radius {r} mm",
    fil_rayon_serre: "too tight: {l}",
    trace_dessine: "drawn track", dessiner_trace: "Draw routing track",
    dessin_etat: "{n} point(s) · {mm} mm drawn", dessin_accroche: "snapped to {p}", dessin_raccordement: "connection point",
    dessin_libre: "free point (plane z = {z} mm)",
    dessin_aide: "Click: add a point · Ctrl + click: insert on the segment · drag a point: move it · Alt + click or Delete: remove the chosen point · Backspace: undo the last point · Esc: quit · Home, End: curvature at the chosen (or last) control point · Tab, Shift + Tab: turn its tangent · A: align the curve run tangentially to an object edge (Shift + click: reverse direction) · click the target connection point or Enter: confirm · drag elsewhere: rotate, Shift + drag: pan",
    dessin_valider: "Confirm (Enter)", dessin_annuler_point: "Undo point (⌫)", dessin_effacer: "Remove track",
    dessin_quitter: "Quit (Esc)", dessin_choisir: "Choose a wire in the list of routed wires first",
    dessin_sans_bouts: "{f}: connection points unknown (device not placed, or route first)",
    dessin_fait: "drawn routing track saved and routed: {f} · {mm} mm", dessin_retire: "drawn routing track removed, shortest route taken",
    raison_hors_porteur: "point off {m}", raison_plaque: "crosses {m} outside a wiring opening", raison_objet: "point inside {m}",
    raison_inconnu: "{m} not in the routing path network", raison_fige: "one end has moved", raison_sans_chemin: "no route",
    dessin_courbe: "P{p}: curvature {k}, tangent {a}°", dessin_vif: "P{p}: sharp corner (Home: curve)", dessin_rayon: "smallest radius {r} mm", dessin_collision: "passes through {o}",
    fil_courbes: "curves {l}",
    dessin_aligner: "Align tangentially (A)", dessin_aligner_choisir: "P{p}: click an object edge or the axis of a wire duct (Shift: reverse direction, Esc: cancel), or a connection point to align its end",
    dessin_aligner_bout: "{b}: click an object edge or the axis of a wire duct (Shift: reverse direction, Del: follow the connection point, Esc: cancel)",
    dessin_bout_aligne_fait: "{b} aligned tangentially to {o}", dessin_bout_libre: "{b}: follows the connection point direction again",
    dessin_depart: "Start", dessin_arrivee: "End",
    dessin_aligne: "P{p}: aligned tangentially, curvature {k}", dessin_aligne_fait: "P{p} aligned tangentially to {o}",
    dessin_sans_arete: "no object edge under the cursor", dessin_aligner_point: "Add a control point first",
    degagements_montage: "Mounting clearances", degagements_montage_titre: "Show the mounting clearances around the placed devices (blue hatching; editor display, not printed)",
    a_degagements_appareil: "Mounting clearances…", degagements_titre: "Mounting clearances {r}", degagement_haut: "Top (mm)",
    degagement_bas: "Bottom (mm)", degagement_gauche: "Left (mm)", degagement_droite: "Right (mm)", degagements_article: "Those of the part",
    degagements_aide: "Space to keep free around the device, front view before rotation (it turns with the device). Specific to this placement, or those of the part.",
    empietement_degagement: "Mounting clearance: {n} too close", degagements_3d: "Clearances", degagements_3d_titre: "Show the mounting clearances of the devices as transparent volumes",
    traces_page: "Drawn tracks", traces_page_titre: "Show the drawn routing tracks of the mounting location on the page (editor display, not printed); click a track: open it in the “Draw routing track” tool",
    traces_page_survol: "{f} · {mm} mm · click: edit the track", traces_page_aucun: "no drawn routing track in this mounting location",
    aide_trace: "Drawn routing track in front view: click: add a point (snapped to connection points, wire ducts, routing paths, wiring openings and routing ranges; otherwise free, at the set depth) · Ctrl + click: insert · drag a point: move it · Delete: remove the chosen point · Backspace: undo the last point · Esc: quit · Home, End: curvature · Tab, Shift + Tab: tangent · A: align tangentially to an object edge (Shift + click: reverse direction) · click the target connection point or Enter: confirm · Alt + drag: pan",
    trace2d_face: "The routing track is drawn on the front view of a mounting location", trace2d_sans_fils: "No wire to draw: route the mounting location first",
    trace2d_fil: "Wire or cable", trace2d_z: "Depth of free points (mm):", trace2d_z_precedent: "like the previous point",
    trace2d_z_devant: "in front of {p}", trace2d_z_derriere: "behind {p}", trace2d_z_plage: "in routing range {p}",
    plage: "Routing range", aide_plage: "Click the top left corner of the routing range (wires take the shortest way through it, e.g. behind the plate)",
    taille_plage: "Width × height (mm):", z_plage: "Front face of the cuboid (mm; negative: behind the plate; empty: -10):",
    z2_plage: "Rear face of the cuboid (mm; empty: -50):", fil_plages: "routing ranges {l}", fil_diagonal: "diagonal connection",
    statut_non_place: "not placed", statut_trop_loin: "too far from a wire duct", statut_sans_chemin: "no path",
    renvoi_absent: "page {p} is not in this project",
    ligne: "Line", rectangle: "Rectangle", cercle: "Circle", polyligne: "Polyline",
    aide_ligne: "Click both ends of the line · Esc cancels",
    aide_rectangle: "Click the top left corner, then the opposite corner · Esc cancels",
    bord_macro: "Macro box", nom_macro: "Macro name (code):", variante_macro: "Variant (A to P):",
    description_macro: "Description (macro name):",
    aide_bord_macro: "Click two corners of the macro box, then the insertion point · Esc cancels",
    aide_bord_macro_insertion: "Click the insertion point of the macro · Esc cancels",
    aide_selection_bord: " · macro box: E name and variant, O assign objects, Enter creates the macro · black box: Enter, its macro",
    macro_creee: "Macro {c} ({t}): variants {v}, {n} device(s) — to be saved in the profile's bibliotheque/macros/",
    telecharger: "Download",
    aide_cercle: "Click the centre, then a point of the circle · Esc cancels",
    aide_polyligne: "Click the vertices · double-click or Enter finishes · Esc cancels",
    style_trait: "Line style:", epaisseur_trait: "Line width (mm):",
    nb_conducteurs: "Number of conductors (empty: the device's poles):",
    aide_selection_dessin: " · drawing: D style and width · single-line: D number of conductors · V pair cross-reference · Q cross-references (display, displayed DT) · text: E text and hyperlink, Ctrl+click opens a hyperlink",
    representation_paire: "{r}: pair cross-reference (drawn, without connection; refers to the main representation)",
    representation_principale: "{r}: main representation",
    appariee: "paired with {r}", apparier: "Pair…",
    fiche_femelle: "Female plug:",
    fiche_inconnue: "unknown plug: {r}",
    formulaire_garde: "Title page form:",
    page_garde: "title page: it carries its form, no schematic (free drawing is allowed)",
    sans_symbole_page: "no symbol for this page type (single-line / multi-line)",
    revisions: "Revisions", nuages: "Clouds", afficher_nuages: "Show revision clouds",
    aucune_revision: "no revision", aucun_nuage: "no change since the last frozen revision",
    nuages_resume: "{n} cloud(s) on {p} page(s), index {i}", nuages_page: "{n} area(s) on this page",
    nuages_affiches: "clouds shown", nuages_masques: "clouds hidden",
    verifier_revision: "Check the revision", valider_revision: "Approve the revision",
    verifier_page: "Check the page", valider_page: "Approve the page", revision_page: "Page revision",
    page_indice: "Page {p}: index {i}", page_sans_revision: "Page {p}: not revised yet",
    page_modifiee: "modified, next index {i}", verifie_par: "checked {s}", valide_par: "approved {s}",
    revision_signee: "revision {i}: {e}", page_signee: "page {p}: {e}", rien_a_signer: "no frozen revision",
    verification_page: "Checked / approved…", proprietes_page: "Page properties", non_verifiee: "neither checked nor approved",
    verifie_par_champ: "Checked by", verifie_le_champ: "Checked on", valide_par_champ: "Approved by", valide_le_champ: "Approved on",
    date_aide: "YYYY-MM-DD; empty: today (empty name: cleared)",
    renvois_croises: "Cross-references", affichage_renvois: "Cross-reference display", renvois_automatique: "automatic",
    renvois_jamais: "never", renvois_toujours: "always", repere_affiche: "Displayed DT (pair cross-reference of another device)",
    fonction_affichee: "Function of the displayed device (if several)", paire_autre_repere: "pair cross-reference of {r}",
    hyperlien: "Hyperlink (website, e-mail or document)", lien_document: "document {l}: opens from the PDF",
    portee_traite: "Processed for", portee_tous: "all schemes", portee_schema: "this scheme",
    schema_seul: "scheme {s} only",
    comparer: "Compare", comparer_de: "From", comparer_a: "To", etat_courant: "current state",
    comparaison: "Comparison {a} → {b}", aucune_difference: "no difference",
    nature: "Nature", type_objet: "Type", objet_col: "Object", propriete: "Property", avant: "Before", apres: "After",
    en_cours: "in progress", figee: "frozen",
    erreur_serveur: "Server error ({s}): the operation did not complete. The details are in the server log (the console where “tableau api” runs).",
    connexion: "Sign in", identifiant_connexion: "User name", mot_de_passe: "Password", se_connecter: "Sign in",
    deconnexion: "Sign out", se_connecter_avec: "Sign in with {n}",
    administration: "Users", admin_titre: "Users, roles and scopes", admin_affecter: "+ Role",
    admin_aide: "A role applies to everything, to a project, or to a structure identifier of a project (=A1: only there). Administration, master data and standard are only granted for everything.",
    admin_utilisateur: "User", admin_role: "Role", admin_portee: "Scope", admin_tout: "everything",
    admin_projet_tout: "(everything: all projects)", admin_structure: "Structure identifier",
    admin_structure_aide: "Empty: whole project; =A1: only =A1 and its sub-levels",
    admin_retirer: "Remove", admin_aucun_role: "no role", admin_affecte: "role {r} given to {u} ({p})",
    admin_confirmer_retirer: "Remove role {r} from {u} ({p})?", admin_retire: "role {r} removed from {u} ({p})", admin_structure_sans_projet: "a structure identifier needs a project",
    projet_lecture_seule: "Project {c}: read-only (right projet.ecrire missing)",
    vue_arbre: "Tree", vue_liste: "List", colonnes: "Columns", filtrer: "Filter…", aucun_resultat: "no row matches the filter",
    col_repere: "Device tag", col_type: "Type", col_fonctions: "Functions", col_placees: "Placed", col_pages: "Pages",
    col_manuel: "Manual device tag", col_longueur: "Length (m)", col_section: "Cross-section", col_conducteurs: "Conductors",
    col_libres: "Free", col_source: "Source", col_cible: "Target", col_lieu_source: "Source location", col_lieu_cible: "Target location",
    col_ordre: "Assignment order", col_confectionne: "Assembled", col_reference: "Reference", col_broches: "Pins",
    col_appariee: "Paired with", col_role: "Role", col_tension: "Voltage", col_couleur: "Colour", col_bornes: "Terminals",
    col_liste_bornes: "Terminal list", col_sources: "Sources", col_dimensions: "Size (mm)", col_etat: "Status",
    col_appareil: "Device", col_fonction: "Function", col_nom: "Name", col_identifiant: "Identifier (without structure)", trier: "Sort (second click: reverse order)", type_cable: "cable", type_fiche: "plug", type_automate: "PLC",
    type_bornier: "terminal strip", type_appareil: "device", place_ici: "placed here",
    modifier_selection: "Edit…", numeroter_selection: "Number", em_titre: "Edit {n} object(s)",
    em_aide: "Each field shows the common value of the chosen rows, or <<Different values>>; only the changed (checked) fields are written to all of them (all or nothing); empty: the value is cleared.",
    em_differentes: "<<Different values>>", renommes: "reassigned", fiches_reprises: "plugs kept", fiches_creees: "plugs created",
    fiches_retirees: "plugs removed", fiches_detachees: "plugs detached",
    propriete_libre: "User-defined property", longueur_m: "Length (m)", appliquer: "Apply", em_rien: "Check at least one field",
    em_nom_propriete: "Name of the user-defined property", modifies_n: "{n} object(s) modified",
    pages_numerotation: "Pages to number:",
    apercu_reperes_selection: "Selection: {s}\n\n",
    glisser_fonction: "Drag onto the page to place",
    ok: "OK", annuler: "Cancel", ajouter: "Add", apercu: "Preview…", page: "Page", description: "Description",
    champ_requis: "{c}: value required", nombre_attendu: "{c}: number expected", valeur_invalide: "{c}: invalid value ({v})",
    un_champ_au_moins: "Fill in at least one field", depuis: "since {h}",
    refus_verrou: "Refused: {c} locked by {q} since {h}", refus_verrou_f: "Refused: {c} locked by {q} since {h}",
    conflit_titre: "Multi-user conflict",
    conflit_texte: "{c} is being edited by another user: your input was not saved.",
    conflit_texte_droit: "You can take over the lock (your input is then saved) or close: the page opens read-only.",
    conflit_texte_lecture: "Close: the page opens read-only; your input is discarded.",
    conflit_identifiant: "Logon name", conflit_nom: "Name", conflit_courriel: "E-mail", conflit_cible: "Object",
    conflit_depuis: "Since", conflit_fermer: "Close", conflit_reprendre: "Take over and save",
    nouveau_projet: "+ Project", nouveau_projet_titre: "New project", profil: "Profile", code_projet: "Project code",
    titre_projet: "Title", langue_projet: "Project language", langue_du_profil: "the profile's",
    structures_projet: "Structure identifiers", structures_projet_aide: "Created with the project (example: =A1+S01); others are added later in the Structures panel",
    projet_existe: "project {c} already exists in this profile", projet_cree: "project {c} created", aucun_profil: "no profile published in the database",
    structures: "Structures", ajouter_structure: "+ Structure identifier", aucune_structure: "no structure identifier",
    repere_structure: "Identifier", repere_structure_aide: "One or more aspects: =A1, +S01, =A1+S01, &EFS",
    modifier_structure: "Edit the identifier", code_structure: "Code (after {a})",
    code_structure_aide: "Renamed wherever it is used (pages, devices)",
    structures_ajoutees: "identifier(s) {s}", structure_modifiee: "identifier {s} modified",
    structure_inutilisee: "unused", monter_structure: "Move up", descendre_structure: "Move down",
    supprimer_structure: "Delete identifier", r_structure_utilisee: "Identifier in use (pages, devices…): it cannot be deleted",
    supprimer_structure_texte: "Delete structure identifier {s}?", structure_supprimee: "identifier {s} deleted",
    trier_structures: "Sort", structures_triees: "Identifiers sorted by code",
    nettoyer_structures: "Delete unused", aucune_structure_inutilisee: "No unused identifier",
    nettoyer_structures_texte: "Delete the {n} identifier(s) that no page and no device uses?\n{s}",
    structures_supprimees: "{n} identifier(s) deleted",
    a_renommer_projet: "Rename project…", projet_renomme: "Project renamed {c}",
    a_supprimer_projet: "Delete project…", r_droit_supprimer_projet: "Right “Delete a project” required",
    supprimer_projet_texte: "Project {c} “{t}” will be deleted permanently: {p} page(s), {a} device(s), {r} revision(s), {n} object(s) in all. This deletion cannot be undone.",
    supprimer_projet_confirmation: "Type the project code ({c}) again to confirm", projet_supprime: "Project {c} deleted",
    a_passer_standard: "Switch to the active standard…", standard_a_jour: "The project already follows the active standard ({v})",
    standard_passage: "Project standard: {de} → {vers}", standard_passe: "Project switched to standard {v}",
    a_cadre_structure: "Structure box", cadre_structure_aide: "Devices created inside the box take this structure instead of the page's (given aspects only, without &).",
    aide_cadre_structure: "Click the top left corner, then the opposite corner, then enter the structure · Esc cancels",
    nouvelle_page_titre: "New page", structure_aide: "Existing identifiers proposed; a new identifier is created in the Structures panel",
    seulement_implantation: "panel layout page only", seulement_garde: "title page only",
    page_existe: "page {p} already exists",
    type_page_multipolaire: "multi-line", type_page_unifilaire: "single-line", type_page_vue_ensemble: "overview",
    type_page_graphique: "graphics (free drawing)", type_page_implantation: "panel layout", type_page_garde: "title page",
    taille_sans_article: "without a part only (width × height)", article_ou_taille: "Give a part or a size",
    trait: "Line", trait_continu: "solid", trait_tirets: "dashed", trait_mixte: "dash-dot", trait_pointille: "dotted",
    pont_enfichable: "plug-in", pont_a_vis: "screw (saddle)", pont_fil: "wire", pont_general: "general", pont_commutable: "switching",
    pont_ouvrir: "Open the switching jumper to {b}", pont_fermer: "Close the switching jumper to {b}",
    categorie_col: "Category", adresse_automate_col: "PLC address", cotes_permutes: "internal and external swapped",
    borne_ouverte: "open", borne_verrou: "switching lock", accessoire_ligne: "accessory",
    categorie_borne_passage: "feed-through", categorie_borne_sectionnable: "isolating", categorie_borne_commutation: "switching",
    categorie_borne_diode: "diode", categorie_borne_fusible: "fuse", categorie_borne_terre: "ground (PE)",
    categorie_borne_neutre: "neutral (N)", categorie_borne_potentiel: "potential", categorie_borne_capteur: "sensor",
    categorie_bornes: "Category", categorie_article: "the part's", adresse_automate_bornes: "PLC address (empty: unchanged; -: determined)",
    ouverte_bornes: "Isolating terminal", ouverte_oui: "open", ouverte_non: "closed", verrou_bornes: "Switching lock", verrou_oui: "set", verrou_non: "removed",
    accessoire_titre: "Alignable accessory", accessoire_article: "Part (end plate, end clamp, partition)", accessoire_position: "Position",
    accessoire_avant: "before the terminal", accessoire_apres: "after the terminal", accessoire_nombre: "Quantity", accessoire_borne: "Terminal",
    accessoires_ajoutes: "Accessory {a} added to {n} terminal(s)", bornes_permutees: "Internal and external swapped on {n} terminal(s)",
    accessoire_bornes: "Accessory…", permuter_bornes: "Swap int./ext.", retirer_accessoire: "Remove the accessory",
    motif_bornes: "Numbering pattern (L1;L2;N;PE, 1-12 — empty: quantity)", prefixe_numerotation: "Prefix",
    pas_numerotation: "Step", garder_terre: "Ground terminals (PE) keep their designation",
    schema_numerotation: "Numbering scheme (L1;L2;L3;N;PE, 1-12 — empty: numbers)",
    a_borne_permuter: "Swap internal / external", a_borne_accessoire: "Add an accessory…", a_borne_ouverte: "Terminal opened",
    a_accessoire_deplacer: "Attach to another terminal…", a_accessoire_retirer: "Remove the accessory",
    broche_male: "male", broche_femelle: "female", broche_paire: "male-female pair", aucun_appariement: "(none: remove the pairing)",
    point_automate: "Point {p}", traiter_message: "Message processed",
    mode_numerotation: "Number", mode_liaisons_manquants: "only connections without a number",
    mode_liaisons_tout: "renumber everything (automatic numbers are removed)",
    mode_reperes_manquants: "only device tags to assign, off-syntax or duplicated", mode_reperes_tout: "all device tags (except manually set ones)",
    mode_affecter_manquants: "only unassigned conductors", mode_affecter_tout: "reassign everything (automatic assignments are removed)",
    pages_numerotation_aide: "Empty: the whole project; otherwise numbers separated by commas (21, 22)",
    creer_revision: "New revision", figer_revision: "Freeze the revision", viser_revision: "Sign off…", viser: "Sign off",
    evenement: "Event", evenement_brouillon: "draft (work in progress)", evenement_validation: "approval (sign-offs, errors processed)",
    evenement_refonte: "redesign", brouillon_ouvert: "a revision is already open: freeze it first", aucun_brouillon: "no open revision",
    revision_ouverte: "revision {i} opened", confirmer_figer: "Freeze revision {i} \"{d}\"? Its snapshot will no longer change.",
    revision_figee: "Revision {i} frozen", bilan_constats: "{e} error(s), {a} warning(s), {i} info(s), of which {t} processed",
    revision: "Revision", etape_visa: "Sign-off",
    tous_visas: "all sign-offs of this revision are done", visa_appose: "sign-off {e} applied to {i}",
    vue_ensemble_automate: "Overview…", aucune_page_vue_ensemble: "no overview page: create one (+ Page, type overview)",
    cote_points: "Side of the points", vue_ensemble_automate_titre: "PLC overview {r}",
    aide_page_verrouillee: "click: select · PgUp/PgDn: pages · Alt+drag: pan the view",
    projet: "Project", page_precedente: "Previous page (PgUp)", page_suivante: "Next page (PgDn)", touche_supprimer: "Del", nuages_revision: "Revision clouds",
    acc_sur_rail: "rail {r}", acc_source: "accessory of {s}", aide_implanter_porte: "Click on the door view to place {f} ({d} mm) · Esc cancels", aide_implanter_libre: "Click on the page to place {f} ({d} mm) · Esc cancels",
    gravite_erreur: "error", gravite_avertissement: "warning", gravite_info: "info", titre_document: "tableau — page editor",
    // Barre de menus, registre d'actions, recherche (refonte de l'interface, étapes 1 et 2)
    menu_fichier: "File", menu_edition: "Edit", menu_affichage: "View", menu_insertion: "Insert", menu_projet: "Project",
    menu_outils: "Tools", menu_fenetre: "Window", menu_aide: "Help", menu_principal: "Main menu", outils_page: "Page tools",
    a_nouveau_projet: "New project…", a_ouvrir_projet: "Open project…", a_ouvrir: "Open", a_projets_recents: "Recent projects",
    a_aucun_recent: "No recent project", a_accueil: "Home", a_nouvelle_page: "New page…", a_supprimer_page: "Delete page…",
    a_importer: "Import", a_importer_dxf: "DXF into the page…", a_fusionner_xml: "Merge an XML project…", a_exporter: "Export",
    a_exporter_pdf: "Project PDF", pdf_signets: "Page bookmarks", pdf_signets_structure: "by structure", pdf_signets_type: "by page type", pdf_signets_plat: "flat", pdf_zoom: "Use zoom when jumping to an object", pdf_zoom_hauteur: "Zoom level (mm)", pdf_signets_appareils: "Bookmarks per device (to each representation)", pdf_documents: "Copy linked documents next to the PDF (zip)", pdf_pdfa: "Archiving format PDF/A (PDF/A-2b)", pdf_pdfa_documents: "PDF/A: linked documents are not copied in this format", pdf_documents_faits: "zip downloaded: {n} linked document(s) copied", pdf_documents_manquants: "not copied, link kept: {l}", exporter_pdf_court: "Export PDF", a_exporter_dxf: "Page DXF", a_exporter_listes: "Profile lists",
    a_exporter_glb: "glTF 3D model (.glb)", a_exporter_step: "STEP 3D model (.step)", a_usinages: "Machining…",
    a_remplacer_symbole: "Exchange symbol…", nouveau_symbole: "New symbol", r_un_symbole: "No other symbol for this function",
    symbole_remplace: "{r}: symbol {a} replaced by {b}", symbole_remplace_a: "{r}: symbol {a} replaced by {b}, variant A (variant {v} not allowed)",
    a_renommer_repere: "Rename device tag…", repere_identifiant: "Tag (within its structure)", repere_renomme: "{a} renamed {n}",
    a_echanger_reperes: "Exchange device tags", reperes_echanges: "Tags exchanged: {a} ↔ {b}", r_deux_appareils: "Choose two devices",
    op_echanger: "Exchange tags of", op_nouvelle_fonction: "New function",
    a_nouvelle_fonction: "New function…", nf_definition: "Function definition", nf_nom: "Name (empty: the definition's)",
    nf_designation: "Designation (optional)", fonction_ajoutee: "{r}: function {f} added, unplaced", graphique_court: "graph.",
    a_selection_appareils: "Device selection…", sa_article: "Part", sa_exacte: "same functions", sa_couvre: "+{n} free function(s)",
    sa_groupe: "same group", sa_besoins: "Functions of the device: {b}", sa_aucun: "No part matches the functions of {r}",
    sa_actuel: "current", a_representation_graphique: "Graphical representation", prop_graphique: "Graphical representation",
    op_renommer: "Rename", a_exporter_pdf_page: "Page PDF",
    a_annuler_quoi: "Undo: {o}", a_retablir_quoi: "Redo: {o}", r_rien_a_annuler: "Nothing to undo",
    r_rien_a_retablir: "Nothing to redo", annule: "Undone: {o}", retabli: "Redone: {o}",
    commentaire: "Comment", commentaire_rectangle: "Rectangle comment", commentaire_polygone: "Polygon comment",
    aide_commentaire: "Click where to place the comment · Esc cancels", aide_commentaire_rectangle: "Click two corners · Esc cancels",
    aide_commentaire_polygone: "Click the vertices · double-click or Enter finishes · Esc cancels",
    a_commentaire: "Comment", a_commentaires_menu: "Comments", a_commentaires: "Comments…",
    a_importer_commentaires: "Comments from a reviewed PDF…", importer_commentaires_titre: "Take over the annotations of a reviewed PDF as comments",
    a_supprimer_commentaires: "Delete comments…", r_sans_commentaire: "No comments in the project",
    a_commentaire_proprietes: "Comment properties…", a_commentaire_repondre: "Reply…", a_commentaire_aller: "Go to the comment",
    a_commentaire_supprimer: "Delete comment", a_etat_relecture: "Review state", sel_commentaire: "Comment",
    commentaires_titre: "Comments", commentaire_texte: "Text", commentaire_de: "Comment by {a}",
    commentaire_dates: "Created {c} · modified {m}", commentaire_pdf: "imported from a PDF", commentaire_reponse: "Reply",
    etat_relecture: "Review state", tous_etats: "All", commentaires_resume: "{n} comment(s) of {t}", n_reponses: "{n} reply(ies)",
    aucun_commentaire: "No comments", commentaires_importes: "{i} comment(s) imported, {s} already imported, {h} outside the project pages",
    remplacer_commentaires_pdf: "Overwrite the comments imported from a PDF before (otherwise: add)",
    confirmer_supprimer_commentaires: "Delete the {n} comment(s) {q}?", commentaires_etat: "in state \"{e}\"", commentaires_projet: "of the project",
    commentaires_supprimes: "{n} comment(s) deleted", polygone_trois_sommets: "A polygon has at least three vertices",
    relecture_aucun: "No state", relecture_en_cours: "In progress", relecture_accepte: "Accepted", relecture_rejete: "Rejected",
    relecture_annule: "Cancelled", relecture_termine: "Completed",
    decrire_page: "Description of page modification…", decrire_page_aide: "Empty: the description of the revision ({d}).",
    description_page: "Description of the page modification", motif_modification: "Reason for change",
    page_decrite: "page {p}: description of the modification saved", motif_page: "reason: {m}",
    op_ajouter: "Add", op_supprimer: "Delete", op_deplacer: "Move", op_pivoter: "Rotate", op_modifier: "Change",
    op_coller: "Paste", op_couper: "Cut", op_dupliquer: "Duplicate", op_page: "page {p}",
    op_fusionner: "Merge", op_importer: "Import", op_numeroter: "Number", op_copier: "Copy", op_cli: "{o} (command line)",
    r_presse_papiers_vide: "Clipboard empty", r_rien_a_copier: "No object selected on the page",
    a_mode_insertion: "Insert mode…", mode_insertion_texte: "Device tags of the pasted devices",
    mode_insertion_mode: "Mode", insertion_inchanges: "Do not change", insertion_numeroter: "Number",
    insertion_marquer: "Number with “?” flag", format_numerotation: "Numbering format",
    numerotes_tous: "All device types", numerotes_appareils: "General devices", numerotes_borniers: "Terminal strips",
    numerotes_fiches: "Plugs", numerotes_cables: "Cables", numeroter_prefixe: "Preferably number prefix digits",
    numeroter_prefixe_aide: "Number only: 3K1 becomes 4K1 instead of 3K2 (device tag syntax with a prefix)",
    toujours_ce_mode: "Always use this insert mode", toujours_ce_mode_aide: "Do not ask again; Edit › Insert mode… to change",
    aide_coller: "Click on the page to place {n} object(s) (top left corner) · Esc cancels",
    a_ligne_rapport: "Parts list line", ligne_rapport: "Line", ligne_n: "line {n}",
    aucune_ligne_rapport: "{r} is on no report page (update the reports)", ligne_rapport_visee: "{r}: line {n}",
    copie: "{n} object(s) copied", coupe: "{n} object(s) cut", colle: "{n} object(s) pasted",
    duplique: "{n} object(s) duplicated", renumerote_liste: "renumbered: {l}", non_copies: "{n} not copied (box points, macro boxes, accessories)",
    tout_selectionne: "{n} objects selected", a_pas_grille: "Grid spacing", pas_grille: "{d} mm",
    grille_titre: "{d} mm grid: placed points snap to it", etat_grille_menu: "Grid and snap",
    a_annuler: "Undo", a_retablir: "Redo", a_couper: "Cut", a_copier: "Copy", a_coller: "Paste", a_dupliquer: "Duplicate",
    a_tout_selectionner: "Select all", a_outil_supprimer: "Delete on click", a_edition_masse: "Bulk edit…",
    a_rechercher: "Search…", a_zoom_avant: "Zoom in", a_zoom_arriere: "Zoom out", a_zoom_ajuster: "Fit to window",
    a_grille: "Grid", a_vue_3d: "3D view of the enclosure", a_page_precedente: "Previous page", a_page_suivante: "Next page",
    a_langue: "Language", langue_fr: "French (FR)", langue_de: "German (DE)", langue_en: "English (EN)",
    a_theme: "Theme", theme_clair: "Light", theme_sombre: "Dark", theme_systeme: "Same as system", theme_choisi: "Theme: {t}",
    vide_page_titre: "No page open", vide_page_aide: "Choose a page in the project tree on the left.",
    vide_projet_titre: "This project has no page yet", vide_projet_aide: "Create the first page: File › New page…",
    vide_constats_titre: "No findings", vide_constats_aide: "The project passes every rule of the selected check scheme.",
    vide_constats_masques: "All findings are handled and hidden.",
    a_t: "T junction", a_potentiel: "Potential definition point", a_definition_liaison: "Connection definition point", a_implantation: "Panel layout",
    a_nouvel_appareil: "New device…", a_macro: "Insert macro…", a_structures: "Structure identifiers…", a_revisions: "Revisions…",
    a_rapports: "Reports…", a_numeroter_reperes: "Number device tags…", a_numeroter_liaisons: "Number connections…",
    a_creer_projet_base: "Create basic project…", projet_base_aide: "The project (pages, structure, devices, reports) is written to the profile folder: “New project from a template” offers it.",
    nom_projet_base: "Basic project name", modele_base: "Basic project {b} ({p})", modele_copie: "Copy of {c} — {t}",
    a_proprietes_projet: "Project properties…",
    proprietes_projet_aide: "User-defined properties read by the title block and reports; clearing a value removes the property.", nouvelle_propriete: "New property", nouvelle_propriete_indication: "name, e.g. customer", valeur_propriete: "Value", projet_modifie: "Project properties of {c} saved",
    proprietes_projet_texte: "Code: {c}\nTitle: {t}\nProfile: {p}\nLanguage: {l}\nPages: {n}\nDevices: {a}",
    a_controles: "Checks and check scheme…", a_traduire: "Translate the project", a_traduction_saisie: "Translate on input", traduction_saisie_active: "Translation on input switched on for this project", traduction_saisie_inactive: "Translation on input switched off for this project", a_comparer: "Compare revisions…",
    a_atelier: "Part workshop…", a_administration: "Users and roles…", a_panneau_gauche: "Left panel", a_panneau_droit: "Right panel",
    a_navigateurs: "Navigators", a_nav_appareils: "Device navigator", a_reinitialiser_disposition: "Reset layout",
    a_raccourcis: "Keyboard shortcuts", a_documentation: "User guide", a_a_propos: "About tableau",
    aide_fenetre: "Help on this window (F1)",
    a_propos_texte: "tableau {v}\nFree software (AGPL-3.0-or-later licence) for electrical schematics and control panel building, modelled on EPLAN Electric P8 and Pro Panel.\nSource code: https://github.com/Kexii-dev/tableau",
    a_pivoter: "Rotate", a_miroir: "Mirror", a_variante_suivante: "Next variant", a_representation_externe: "External representation",
    a_creer_macro: "Create the macro", a_rattacher_macro: "Attach to a macro…", rattacher_macro_texte: "The chosen content was placed before the link to its macro: once attached, it is updated with it (Inserted macros › Update macros).", rattacher_variante_bord: "that of the macro box", rattacher_variante_page: "the first one of the page type", rattacher_apercu: "Macro {m}, variant {v}, insertion point ({x}; {y}): {o} object(s), {n} device(s) found.", rattacher_non_retrouves: "Not found, created on update: {l}.", rattacher: "Attach", macro_rattachee: "Content attached to macro {m}: update it in Inserted macros", a_modifier_bord: "Name and variant of the macro box…", a_affecter_bord: "Assign objects to the macro box",
    r_lecture: "Project is read-only", r_page_verrouillee: "Page locked by {q}", r_reserve: "Reserved by {q}", r_page_lecture: "Page is read-only",
    r_indisponible: "Not yet available in tableau", r_sans_projet: "No project open", r_sans_page: "No page open", r_accueil: "Start screen: open the project first",
    r_implantation: "On a panel layout page only", r_selection_liste: "Select devices or cables in the list view of a navigator",
    r_sans_selection: "Nothing selected", r_premiere_page: "First page", r_derniere_page: "Last page",
    r_sans_listes: "The profile defines no lists", r_bord_ou_boite: "Select a macro box or a black box", r_bord: "Select a macro box",
    touche_ctrl: "Ctrl", touche_maj: "Shift", touche_page_prec: "PgUp", touche_page_suiv: "PgDn", touche_entree: "Enter", touche_echap: "Esc",
    recherche_indication: "Search…", aide_f1: "F1: help", recherche_aucun: "No results",
    recherche_appareil: "Device · {p}", recherche_filtrer: "Filter devices: {f}", raccourci_menus: "Menu bar (then arrows, Enter, Esc)",
    raccourci_echap: "Leave the tool, close a menu", raccourci_touche: "Key", raccourci_action: "Command",
    raccourcis_aide: "Single letters act on the page; on a selected object, R, M, Tab, E, D, O, V and Del change it.",
    // Barre d'outils, barre d'état, panneaux, dialogues (refonte de l'interface, étapes 3 et 4)
    onglet_projet: "Project", onglet_navigateurs: "Navigators", onglet_macros: "Macros", pages_projet: "Project pages",
    nouvelle_page_plus: "+ New page", vues_projet: "Project views", macro_insertion: "Insert a macro", panneau_gauche_nom: "Project panel",
    panneau_droit_nom: "Properties panel", proprietes: "Properties",
    nouvel_appareil_aide: "Creates a device from a catalogue part. Empty DT: the next free one is proposed.", revision_projet: "Project revision",
    rapports_projet: "Project reports", nouveau_rapport: "New report", a_ouvrir_implantation: "Panel layout",
    r_sans_implantation: "No panel layout page — create one with New page…, type “panel layout”",
    creer_implantation: "No panel layout page — click to create one",
    fam_points_liaison: "Connection points", fam_points_definition: "Definition points", autres_outils: "{f}: choose the tool",
    actualiser_rapports_titre: "Regenerates the pages of every report from the schematic", outils_page_type: "Page tools ({p})",
    barre_schema: "schematic", barre_implantation: "panel layout", barre_garde: "title page", barre_rapport: "report",
    g_fichiers: "Project and pages", g_historique: "History", g_selection: "Selection", g_liaisons: "Connections", g_appareils: "Devices and macros",
    g_dessin: "Graphics", g_relecture: "Review", g_effacer: "Erase", g_vue: "View", g_montage: "Enclosure and plate", g_cablage: "Rails and wiring", g_fils: "Wires",
    barre_etat: "Status bar", poignee_gauche: "Width of the project panel", poignee_droite: "Width of the properties panel",
    largeur_px: "{l} pixels", etat_aucune_page: "No page", etat_page: "{p} · {i}/{n}", etat_page_titre: "Project pages: click to show them",
    etat_accrochage: "Snap {d} mm", etat_accrochage_titre: "Placed points snap to a {d} mm grid", etat_curseur: "X {x} · Y {y} mm",
    etat_curseur_vide: "X — · Y — mm", etat_curseur_titre: "Pointer position on the page (mm; real mm on a panel layout)", etat_zoom: "{z}%",
    etat_zoom_nom: "Zoom {z}%: change", etat_zoom_titre: "Zoom (100%: real size of the page)", nom_outil_placer: "Place a symbol",
    nom_outil_implanter: "Place a device", nom_outil_macro: "Insert a macro", nom_outil_coller: "Paste", nom_outil_blindage: "Shield", etat_selection: "Selection: {o}",
    etat_sans_constat: "No message", etat_controles: "{e} error(s), {a} warning(s)", etat_controles_ok: "No errors or warnings",
    etat_controles_titre: "Click: open the checks", etat_lecture: "Read-only", etat_lecture_titre: "Read-only project: nothing can be changed",
    etat_ecriture: "Editing", etat_ecriture_titre: "Project open for editing: every change is saved at once", etat_verrouillee: "Locked by {q}",
    etat_enregistrement: "Saving…", etat_non_enregistre: "Not saved", etat_enregistre: "Saved",
    etat_enregistre_titre: "All changes are saved on the server", etat_enregistre_le: " (last at {h})", type_page_rapport: "report",
    prop_repere: "DT", prop_nom: "Name", prop_type: "Type", prop_echelle: "Scale", prop_formulaire: "Form", prop_indice: "Revision index",
    prop_rang: "Position", prop_aucune_selection: "Click an object on the page to see its properties.",
    prop_touches_selection: "R rotate · M mirror · Tab variant · E, D, O depending on the object · Del delete", prop_fonction: "Function",
    prop_representation: "Representation", prop_points: "Connection points", prop_externe: "External representation", prop_general: "General",
    prop_renvois: "Cross-references", prop_article: "Part", prop_aucun_renvoi: "No other representation of the device.",
    prop_sans_article: "No part", prop_designation_objet: "Designation", prop_taille: "Size", prop_voir_schema: "Show in the schematic ({p}) →", prop_voir_implantation: "Show in the panel layout ({p}) →",
    sel_placement: "Symbol", sel_liaison: "Connection point", sel_ligne_liaison: "Connection line", sel_interruption: "Interruption point",
    sel_definition: "Potential definition point", sel_definition_liaison: "Connection definition point", sel_objet: "Graphical object",
    sel_boite_noire: "Black box", sel_point_appareil: "Device connection point", sel_definition_cable: "Cable definition", sel_blindage: "Shield",
    sel_implantation: "Placed device", sel_objet_implantation: "Layout object", sel_accessoire_implantation: "Accessory",
    sel_bord_macro: "Macro box", titre_nouvel_appareil: "New device",
    menu_contextuel_de: "Menu of {o}", n_objets: "{n} objects", n_appareils: "{n} devices", n_cables: "{n} cables", n_ports: "{n} ports",
    a_proprietes: "Properties…", a_modifier_appareil: "Device properties…", a_changer_article: "Change part…",
    a_aller_a: "Go to", a_aller_au_symbole: "Go to symbol", a_dans_navigateur: "In the device navigator ({r})",
    a_variante: "Variant", variante_n: "Variant {v}", a_renvois_croises: "Cross-references…", a_renvoi_paire: "Pair cross-reference",
    a_nb_conducteurs: "Number of conductors…", a_taille_boite: "Black box size…", a_point_boite: "New connection point…",
    a_symbole_boite: "Symbol in the black box…", a_representation_noeud: "Node representation…", a_ordre_noeud: "Next wiring order",
    a_cle_interruption: "Rename interruption point…", a_modifier_texte: "Edit text…", a_style_trait: "Line…", a_ouvrir_lien: "Open link",
    a_modifier_point: "Rename connection point…", a_connexion_externe: "External connection", a_source_etoile: "Star source", a_tous_renvois: "Display all cross-references", a_ouvrir_cable: "Open cable",
    a_affecter_cable: "Assign conductors…", a_changer_article_cable: "Change cable part…", a_reglages_cable: "Cable settings…", a_generer_cables: "Generate cables…", a_supprimer_cables_auto: "Delete automatic cables…", generer_cables_titre: "Generate cables", generer_pages: "Pages (empty: whole project):", generer_pages_aide: "Names separated by commas; only connections that change mounting location (+S01 → +FELD) are cabled", generer_article: "Part (empty: selected):", generer_completer: "Only complete existing cables", cables_generes: "{c} cable(s) created, {k} completed, {l} connection(s) left out", cables_laisses: "Left out: {l}", supprimer_cables_auto_texte: "Delete the {n} automatically generated cable(s) ({l})? Manual cables stay.", aucun_cable_auto: "No automatically generated cable", cables_auto_supprimes: "{n} automatic cable(s) deleted", section_alternative: "Alternative cross-section (14 AWG):", section_alternative_info: "alt. {s}", cable_automatique: "Automatically generated", cable_automatique_info: "automatic",
    a_voir_implantation: "Show in the panel layout", a_voir_schema: "Show in the schematic", a_accessoires_proposes: "Suggested accessories…",
    a_dimensions_objet: "Size…", a_article_objet: "Change part…", a_accessoire_rail: "Rail accessory…", a_potentiel_proprietes: "Potential properties…",
    a_surligner_potentiel: "Highlight potential", a_potentiel_navigateur: "Open in the potential navigator",
    a_supprimer_segment: "Delete segment", a_quitter_outil: "End tool", a_proprietes_page: "Page properties…",
    a_inserer: "Insert", a_ouvrir_page: "Open", a_ouvrir_page_onglet: "Open in a new tab", a_renommer_page: "Rename…",
    a_couper_pages: "Cut pages", a_copier_pages: "Copy pages", a_coller_pages: "Paste pages…",
    a_numeroter_pages: "Number pages…", r_presse_pages_vide: "No page copied or cut", r_couper_autre_projet: "Cut pages are pasted only into their project: copy them to take them into another project", pages_autre_projet: "pages of project {p}",
    r_page_rapport_seule: "A report page comes from its report",
    pages_en_presse: "{n} page(s) {m}: Paste pages on a structure or a page of the tree",
    pages_mode_copiees: "copied", pages_mode_coupees: "cut", pages_choisies_n: "{n} page(s) chosen (Shift+click)",
    proprietes_page_titre: "Page properties {p}", cartouche_page: "Plot frame",
    proprietes_libres: "Free properties", proprietes_libres_aide: "name=value, separated by semicolons (empty value: removed)",
    appareils_suivent: "The page's devices follow its structure", page_proprietes_ecrites: "Page {p} changed",
    appareils_suivis: "Devices that followed: {l}", type_page_aide: "The type only changes on a page without schematic content",
    numeroter_pages_titre: "Number pages", portee_pages: "Pages", portee_selection: "Chosen pages ({n})",
    portee_structure: "Structure {s}", portee_projet: "Whole project", debut_numero: "Start value", pas_numero: "Increment",
    garder_intervalle: "Keep interval", garder_intervalle_aide: "1, 2, 3, 8 from 2 → 2, 3, 4, 9 (the increment is ignored)",
    garder_texte: "Keep text", sous_pages: "Subpages (10a, 10.1)", sous_pages_garder: "Retain",
    sous_pages_numeroter: "Number consecutively", sous_pages_principales: "Convert into main pages",
    par_structure: "Structure-oriented", apercu_resultat: "Preview of result",
    apercu_pages_titre: "Preview: {n} page(s), {c} changed", apercu_conflit: "* name already taken: nothing is written while one remains",
    apercu_bloquee: "× page that cannot be written (locked by another user, or outside your rights): the command would be refused. Remove these pages or choose “Chosen pages” without them in the page navigator.",
    apercu_retirer_bloquees: "Remove {n} blocked page(s)",
    pages_numerotees: "{n} page(s) numbered", coller_pages_titre: "Paste {n} page(s): adapt structure",
    structure_cible: "Target structure", structure_cible_aide: "Its identifiers replace those of each page (=A2: =A1+S01 → =A2+S01)",
    premier_numero: "First number", premier_numero_aide: "Empty: appended to the structure (copy) or number kept (move)",
    numeros_pages: "Numbers, one per page", numeros_pages_aide: "Separated by commas, in page order; empty: from the first number",
    insertion_nouveaux: "Renumber if the tag is taken", pages_collees: "{n} page(s) copied", pages_deplacees: "{n} page(s) moved",
    repere_renumerotes: "renumbered: {l}",
    a_nouvelle_page_avant: "New page before…", a_nouvelle_page_apres: "New page after…", a_exporter_pdf_structure: "PDF of the structure",
    a_exporter_dxf_page: "DXF of the page", a_ouvrir_bornier: "Open terminal strip", a_ouvrir_fiche: "Open plug", a_ouvrir_automate: "Open card", a_automates: "PLC", a_mnemoniques_auto: "Automatic symbolic addresses…", a_deplacer_es: "Move PLC inputs/outputs…", a_importer_affectation: "Import an assignment list…", a_exporter_affectation: "Export the assignment list", a_modifier_point_automate: "Edit point…", r_un_point_automate: "choose a PLC point",
    a_placer_page: "Place on the page", a_placer_implantation: "Place in the panel layout", a_ajouter_bornes: "Add terminals…",
    a_ajouter_broches: "Add pins…", a_ajouter_points: "Add points…", a_numeroter_selection: "Number device tags…",
    a_edition_masse_objets: "Edit devices…", a_supprimer_appareil: "Delete…", a_placer_fonction: "Place",
    a_placer_boite_noire: "Place as a black box", a_choisir_implantation: "Place or select", a_modifier_port_bus: "Port bus data…",
    a_relier_ports: "Connect ports…", a_delier_ports: "Disconnect ports…", a_borne_principale: "Main terminal", a_borne_reserve: "Spare terminal",
    a_borne_pont: "Jumper to the next terminal…", a_borne_monter: "Move up", a_borne_descendre: "Move down", a_renumeroter_bornier: "Renumber terminal strip",
    a_proprietes_bornes: "Terminal properties…", a_supprimer_borne: "Delete terminal…", a_supprimer_broche: "Delete pin…", a_aller_insertion: "Go to the page", a_actualiser_insertion: "Update",
    a_detacher_insertion: "Detach…", a_onglet_suivant: "Next tab", a_onglet_precedent: "Previous tab", a_fermer_onglet: "Close tab",
    a_fermer_autres_onglets: "Close other tabs", a_deplacer_onglet_gauche: "Move left", a_deplacer_onglet_droite: "Move right",
    a_menu_projet: "Open project", a_nouveau_depuis_modele: "New project from a template…", a_importer_projet_xml: "Project XML…",
    a_copier_projet: "New project from this one…", a_exporter_projet_xml: "Export project XML",
    r_sans_appareil: "No device", r_sans_fonction: "No function", r_vue_ensemble: "Not on an overview",
    r_une_variante: "Only one variant allowed", r_sans_potentiel: "No potential", r_page_rapport: "Report page (generated)",
    r_sans_structure: "Page without structure", r_rien_a_placer: "All functions placed, or no schematic page open",
    r_page_schema: "Open a schematic page", r_deux_ports: "Choose two ports", r_deja_principale: "Already the main terminal",
    r_premiere_borne: "First terminal", r_derniere_borne: "Last terminal", r_un_onglet: "Only one tab open", r_premier_onglet: "First tab",
    r_dernier_onglet: "Last tab", r_aucun_projet_modele: "No project to copy", r_profil_sans_version: "Profile without an active version",
    potentiel_court: "Potential", potentiel_surligne: "Potential {p} highlighted (Esc to clear)", aucun_accessoire_propose: "No accessory suggested",
    rien_a_implanter: "{r}: nothing to place (functions placed or without dimensions)", page_renommee: "Page {p} renamed",
    confirmer_supprimer_appareil: "Delete device {r}, its functions and all their representations?",
    confirmer_supprimer_appareils: "Delete {n} devices ({r}), their functions and all their representations?",
    appareils_supprimes: "{n} device(s) deleted", confirmer_supprimer_borne: "Delete terminal {r} (all its levels), its symbols and its jumpers?",
    confirmer_supprimer_broche: "Delete pin {r} and its symbols?", borne_supprimee: "Terminal {r} deleted", broche_supprimee: "Pin {r} deleted", etat_selection_multiple: "{n} objects selected (Shift+click: add or remove)",
    raccourci_contextuel: "Context menu of the selection or of the active element", touche_menu: "Menu key", raccourci_clic: "click",
    raccourci_selection_multiple: "Add to the selection or remove from it", onglets_pages: "Open pages",
    onglet_aide: "Middle click: close · drag: move · right click: menu",
    onglets_vide: "No page open: choose a page in the project tree.", nom_projet_aide: "Home, other project, properties", lecture_partielle: "Reading limited to the structures {s}: the rest of the project is not shown",
    recherche_projet: "Project · {p}", importer: "Import", importer_projet_xml_titre: "Import a project XML…",
    code_projet_vide: "Project code (empty: the one in the file)", titre_projet_vide: "Title (empty: the one in the file)",
    projet_importe: "Project {c} imported ({n} remark(s))", modele_aide: "A basic project of the profile, or a full copy of a project (pages, devices, macros, revisions excluded), under a new code.",
    modele_source: "Template", projet_cree_depuis: "Project {c} created from {m}",
    accueil_bonjour: "Hello", accueil_bonjour_nom: "Hello {n}", accueil_sous: "Pick up a project or start a new one.",
    accueil_modele_sous: "Basic project of the profile or copy of a project", accueil_importer_sous: "Project exchange file (.xml)", accueil_profils: "Profiles",
    accueil_profil_nouveau: "New project in profile {p}", accueil_n_projets: "{n} project(s)", accueil_recents: "Recent projects",
    accueil_tous: "All projects", accueil_filtrer: "Filter projects", accueil_vide: "No project yet: create the first one.",
    accueil_retour: "Back to project {p} →", accueil_pages: "{n} page(s)", accueil_modifie: "modified {d}", accueil_par: "by {q}",
    accueil_ouvert: "Open", accueil_sans_revision: "No revision", accueil_revision_figee: "Rev. {i}",
    accueil_revision_en_cours: "Revision {i} in progress", accueil_revision_brouillon: "Revision in progress", accueil_version: "tableau {v}",
    accueil_col_projet: "Project", accueil_col_modifie: "Modified", accueil_col_pages: "Pages", accueil_col_appareils: "Devices",
    accueil_col_revision: "Revision",
    a_inserer_symbole: "Symbol…", a_centre_insertion: "Insert center…", onglet_insertion: "Insert",
    centre_insertion: "Insert center", ci_rechercher: "Search a symbol, part or macro", ci_genre: "Show",
    ci_symboles: "Symbols", ci_articles: "Parts", ci_macros: "Macros", ci_favoris: "Favorites", ci_categorie: "Category",
    ci_toutes: "All", ci_favori: "Favorite (add or remove)", ci_vide: "Nothing to show",
    ci_aide: "Click a symbol or a part (or press Enter), then the page, or drag it onto the page: the device is created on placement with the next DT. Each click places the next one; Esc ends.",
    ci_tout: "All", ci_aide_recherche: "Space: and · |: or · -word: without · * ?: placeholders · \"exact term\"",
    ci_page_schema: "Open a schematic page to place a symbol", ci_proprietes: "Properties: {s}", ci_repere: "DT",
    ci_repere_aide: "Proposed by numbering; an existing DT adds the function to that device", ci_texte_fonction: "Function text",
    ci_pose: "{r} placed · click for the next one, Esc ends",
    aide_poser_symbole: "Click on the page to place {f} (new device, DT proposed) · variant {v} (allowed: {va}) · Tab next variant · R rotate · M mirror · Esc ends",
  },
};

const DIRECTIONS = ["haut", "droite", "bas", "gauche"];
const BASE_LIAISON = { angle: ["droite", "bas"], t: ["gauche", "droite", "bas"], double: ["gauche", "droite", "bas", "haut"] };
const CHEMINS = { placement: "placements", liaison: "liaisons", ligne_liaison: "lignes_liaison", interruption: "interruptions",
                  definition: "definitions",
                  definition_liaison: "definitions_liaison", objet: "objets", boite_noire: "boites_noires",
                  point_appareil: "points_appareil", definition_cable: "definitions_cable", blindage: "blindages",
                  implantation: "placements_implantation", objet_implantation: "objets_implantation",
                  accessoire_implantation: "accessoires_implantation", bord_macro: "bords_macro" };
const OUTILS_DESSIN = ["ligne", "rectangle", "cercle", "polyligne", "cadre_structure"];
const OUTILS_POSE = ["placer", "boite_noire", "macro", "angle", "t", "double", "ligne_liaison", "interruption", "potentiel", "definition_liaison", "texte",
                     "cable", "blindage", "reprise", "coller",
                     "implanter", "rail", "goulotte", "chemin", "plaque", "bord_macro", ...OUTILS_DESSIN,
                     "commentaire", "commentaire_rectangle", "commentaire_polygone"];
const OUTILS_IMPLANTATION = ["implanter", "rail", "goulotte", "chemin", "armoire", "plaque", "porte", "decoupe", "zone_interdite",
                             "entree_cable", "passage", "plage", "trace"];
/** Objets d'implantation qui pivotent (R, Tab) : horizontal ↔ vertical autour de leur début (`orienter` du serveur). */
const LINEAIRES_IMPLANTATION = ["rail", "goulotte", "chemin"];
/** Objets d'implantation sans article (comme à la pose) : chemin et plage de routage, zone interdite au perçage. */
const SANS_ARTICLE_IMPLANTATION = ["chemin", "plage", "zone_interdite"];
const OUTILS_FONCTION = ["placer", "boite_noire"];
// --- registre d'actions (docs/ui/refonte-interface.md, § 7) -----------------------------------------------
// Une action = une entrée de menu, un bouton de barre, une entrée de menu contextuel et une touche : la barre de
// menus, les boutons (`data-action`), la recherche, la fenêtre des raccourcis et le clavier lisent tous ce registre.
// - `cle` : libellé (clé de `T`) ; `titre` : info-bulle (clé de `T`).
// - `touche` : affichée dans les menus. Une lettre d'outil (`outil`) est aussi celle de `clavier()` (`TOUCHES` en est
//   tiré) ; `Ctrl+…` est traitée par `raccourciClavier()` ; Suppr, PgUp, R, M, Tab, Entrée… restent traitées par
//   `clavier()` (selon l'outil et la sélection) et ne sont ici qu'affichées.
// - `ecriture` : `true` (projet en écriture) ou `"page"` (page en écriture) : sinon l'entrée est grisée, avec la raison ;
//   `"global"` : écriture hors projet (créer ou importer un projet), indépendante des droits du projet ouvert.
// - `page` : agit sur la page ou sa sélection (comme `ecriture: "page"`) : grisée sur l'écran d'accueil, qui la cache.
// - `actif()` : faux → grisée, `raison` (clé de `T`) en info-bulle ; `visible()` : faux → absente (droits, connexion).
// - `coche()` : case à cocher (`menuitemcheckbox`) ; avec `groupe`, bouton radio (`menuitemradio`) du groupe.
// - `faire(objet)` : l'action ; `objet` : l'objet visé par un menu contextuel (étape 5).
const projetOuvert = () => !!etat.projet;
/** Écriture hors de tout projet (créer, importer un projet) : l'éditeur en écriture et, droits gérés, `projet.creer`
 *  parmi les droits du compte — pas les droits du projet ouvert (`etat.ecriture`), revue du 21/11 b, n° 25. */
const ecritureGlobale = () => !!etat.config?.ecriture && (!etat.config.gestion_droits || !!etat.config.droits?.includes("projet.creer"));
const projetCourant = () => etat.projets?.find((x) => x.id === etat.projet) || null;

/** Droit de supprimer ce projet : pour tout, ou par un rôle donné pour ce projet (le serveur tranche, 403 sinon). */
function peutSupprimerProjet(p) {
  const c = etat.config;
  if (!p || !c?.ecriture) return false;
  return !c.gestion_droits || !!c.droits?.includes("projet.supprimer")
    || (c.portees || []).some((x) => x.projet === p.id && !x.structure && x.droits?.includes("projet.supprimer"));
}
const pageOuverte = () => !!pageCourante() && !surAccueil();  // l'écran d'accueil cache la page
const surImplantation = () => pageCourante()?.type === "implantation";
/** Page de schéma (ni rapport, ni garde, ni implantation) : ses textes se contrôlent et se décalent. */
const pageSchema = (p) => !!p && !p.rapport && ["multipolaire", "unifilaire", "vue_ensemble"].includes(p.type);
const pageImplantation = () => (etat.schema?.pages || []).find((p) => p.type === "implantation");
const peutCreerImplantation = () => !!etat.schema && etatAction(ACTIONS.nouvelle_page).actif
  && (etat.schema.projet?.types_page || []).includes("implantation");
const SANS_PROJET = { actif: projetOuvert, raison: "r_sans_projet" };
const SANS_PAGE = { actif: pageOuverte, raison: "r_sans_page", page: true };
const IMPLANTATION = { actif: surImplantation, raison: "r_implantation" };
const outil = (nom, touche = null, plus = {}) => ({ cle: nom, touche, outil: nom, groupe: "outil", ecriture: "page", icone: nom,
  coche: () => etat.outil === nom, faire: () => choisirOutil(nom), ...plus });
const outilImplantation = (nom, plus = {}) => outil(nom, null, { ...IMPLANTATION, ...plus });
/** Action d'un bouton d'un dialogue ou d'un volet du panneau gauche : active si le bouton est montré (un volet d'onglet
 *  masqué ou un dialogue fermé ne grise pas l'action : la recherche la trouve). Bouton d'un dialogue fermé : l'action
 *  ouvre le dialogue sur ce bouton au lieu d'agir (revue du 21/11 b, n° 24) — signer une révision, créer un appareil
 *  avec des champs qu'on ne voit pas, se confirme à l'écran, comme dans EPLAN où ces commandes passent par leur boîte. */
const boutonPanneau = (id, cle, faire, plus = {}) => ({ cle, bouton: id, actif: () => projetOuvert() && !$(id)?.closest("[hidden]:not(.volet)"),
  raison: "r_sans_projet", faire: (...args) => {
    const d = $(id)?.closest("dialog");
    if (d && !d.open) return ouvrirDialogue(`#${d.id}`, id);
    return faire(...args);
  }, ...plus });
/** Touche de la sélection rejouée telle quelle (`clavier()` en garde seul la logique) : menus contextuels (étape 5). */
const toucher = (key) => () => window.dispatchEvent(new KeyboardEvent("keydown", { key }));
const selectionDe = (...types) => () => !!etat.selection && (!types.length || types.includes(etat.selection.type));
// Menus contextuels (étape 5) : l'action reçoit l'objet visé (`contexteDe`) ; `deType` : visible sur ces types,
// `contexte` (dans `ctx`) : hors de la recherche (rien à viser).
const deType = (...types) => (o) => !!o && types.includes(o.type);
const ctx = (cle, plus = {}) => ({ cle, contexte: true, ...plus });
/** Les cinq types de ponts d'EPLAN (enfichable, à vis ou à étrier, câblé, général, commutable). */
const TYPES_PONT = ["enfichable", "a_vis", "fil", "general", "commutable"];
/** Catégories de borne (« Klemmenkategorie » d'EPLAN) ; sectionnable et commutation s'ouvrent. */
const CATEGORIES_BORNE = ["passage", "sectionnable", "commutation", "diode", "fusible", "terre", "neutre", "potentiel", "capteur"];
const BORNES_OUVRABLES = ["sectionnable", "commutation"];
const ctxTouche = (cle, touche, types, plus = {}) => ctx(cle, { touche, ecriture: "page", visible: deType(...types), faire: toucher(touche), ...plus });
const aOnglets = (n = 1) => (etat.onglets?.pages.length ?? 0) >= n;
/** Pas de grille proposés (mm) : multiples de la grille du serveur (2,5 mm) sur un schéma, mm réels sur une implantation. */
const PAS_GRILLE = [0.5, 1, 2.5, 5, 10];
/** Sélection de la page à copier, couper ou dupliquer (outil de sélection). */
const selectionCopiable = () => pageOuverte() && etat.outil === "selection" && !!etat.selection;
/** Objets d'implantation et appareils placés de la sélection : ce qui s'aligne et se répartit. */
const alignables = () => selectionCourante().filter((x) => ["objet_implantation", "implantation"].includes(x.type));
/** Aligner (gauche, centre, droite, haut, milieu, bas : au moins 2 objets) ou répartir (horizontal, vertical : 3). */
const alignement = (mode, n = 2) => ({ cle: n === 3 ? `a_repartir_${mode}` : `a_aligner_${mode}`, ecriture: "page", ...IMPLANTATION,
  actif: () => surImplantation() && alignables().length >= n, raison: n === 3 ? "r_repartir" : "r_aligner",
  faire: () => alignerSelection(mode, n === 3) });
const ALIGNER = { cle: "a_aligner", sous: ["aligner_gauche", "aligner_centre", "aligner_droite", "|", "aligner_haut", "aligner_milieu",
                                         "aligner_bas", "|", "repartir_horizontal", "repartir_vertical", "|", "centrer_armoire"],
                  visible: () => surImplantation() };

const ACTIONS = {
  // Fichier
  // Ctrl+N (affiché, comme EPLAN et l'application de bureau) : un navigateur web le garde pour une nouvelle fenêtre ;
  // Alt+N y marche, comme Alt+W et Alt+Page suiv. pour les onglets.
  nouveau_projet: { cle: "a_nouveau_projet", touche: "Ctrl+N", autres: ["Alt+N"], ecriture: "global", icone: "nouveau_projet",
                    faire: () => nouveauProjet() },
  ouvrir_projet: { cle: "a_ouvrir_projet", touche: "Ctrl+O", icone: "ouvrir_projet", actif: () => etat.projets.length > 0, raison: "r_sans_projet",
                   faire: () => ouvrirProjet() },
  accueil: { cle: "a_accueil", icone: "accueil", coche: () => document.body.classList.contains("accueil"), faire: () => montrerAccueil(true) },
  menu_projet: ctx("a_menu_projet", { visible: () => !!etat.projet, faire: () => menuProjet({ detail: 0 }) }),
  nouveau_depuis_modele: { cle: "a_nouveau_depuis_modele", ecriture: "global", icone: "modele",
                           actif: () => etat.projets.length > 0 || (etat.profils || []).some((p) => p.version_active),
                           raison: "r_aucun_projet_modele", faire: () => nouveauDepuisModele() },
  importer_projet_xml: { cle: "a_importer_projet_xml", titre: "importer_projet_xml_titre", ecriture: "global", icone: "importer",
                         faire: () => $("#fichier-projet-xml").click() },
  nouvelle_page: { cle: "a_nouvelle_page", ecriture: true, icone: "nouvelle_page", ...SANS_PROJET, faire: () => nouvellePage() },
  supprimer_page: { cle: "a_supprimer_page", ecriture: "page", ...SANS_PAGE, faire: () => supprimerPage() },
  importer_dxf: { cle: "a_importer_dxf", titre: "importer_dxf_titre", ecriture: "page", ...SANS_PAGE, faire: () => $("#fichier-dxf").click() },
  // Import d'appareils d'un tableur (« Gerätedaten importieren » d'EPLAN) : schéma d'affectation des champs, appareils non placés.
  importer_appareils: { cle: "a_importer_appareils", ecriture: true, ...SANS_PROJET, faire: () => $("#fichier-appareils").click() },
  fusionner_xml: { cle: "a_fusionner_xml", titre: "fusionner_xml_titre", ecriture: true, ...SANS_PROJET, faire: () => $("#fichier-xml").click() },
  exporter_pdf: { cle: "a_exporter_pdf", court: "exporter_pdf_court", icone: "exporter_pdf", ...SANS_PROJET, faire: () => ouvrirPdf() },
  exporter_dxf: { cle: "a_exporter_dxf", ...SANS_PAGE, faire: () => telechargerDxf() },
  exporter_pdf_page: { cle: "a_exporter_pdf_page", ...SANS_PAGE, faire: (o) => ouvrirPdfPage(o?.page || pageCourante()) },
  exporter_glb: { cle: "a_exporter_glb", ...IMPLANTATION, faire: () => { window.location.href = `/pages/${etat.page}.glb`; } },
  exporter_step: { cle: "a_exporter_step", ...IMPLANTATION, faire: () => { window.location.href = `/pages/${etat.page}.step`; } },
  usinages: { cle: "a_usinages", icone: "usinages", ...IMPLANTATION, faire: () => ouvrirUsinages() },
  deconnexion: { cle: "deconnexion", visible: () => etat.moi?.authentification === "mot_de_passe", faire: () => seDeconnecter() },
  // Édition : annuler / rétablir (pile du serveur, par projet et par utilisateur), presse-papiers de la sélection
  annuler: { cle: "a_annuler", touche: "Ctrl+Z", icone: "annuler", ecriture: true, page: true, libelle: () => libelleHistorique("annuler"),
             actif: () => !!etat.schema?.historique?.annuler, raison: "r_rien_a_annuler", faire: () => rejouer("annuler") },
  retablir: { cle: "a_retablir", touche: "Ctrl+Y", autres: ["Ctrl+Shift+Z"], icone: "retablir", ecriture: true, page: true,
              libelle: () => libelleHistorique("retablir"), actif: () => !!etat.schema?.historique?.retablir,
              raison: "r_rien_a_retablir", faire: () => rejouer("retablir") },
  couper: { cle: "a_couper", touche: "Ctrl+X", ecriture: "page", actif: selectionCopiable, raison: "r_rien_a_copier",
            faire: () => couperSelection() },
  copier: { cle: "a_copier", touche: "Ctrl+C", page: true, actif: selectionCopiable, raison: "r_rien_a_copier", faire: () => copierSelection() },
  coller: { cle: "a_coller", touche: "Ctrl+V", ecriture: "page", actif: () => pageOuverte() && !!etat.pressePapiers && !pageCourante()?.rapport,
            raison: "r_presse_papiers_vide", faire: () => collerPressePapiers() },
  mode_insertion: { cle: "a_mode_insertion", faire: () => demanderModeInsertion(false, true) },
  dupliquer: { cle: "a_dupliquer", touche: "Ctrl+D", ecriture: "page", actif: selectionCopiable, raison: "r_rien_a_copier",
               faire: () => dupliquerSelection() },
  supprimer_selection: { cle: "supprimer", touche: "Delete", ecriture: "page", actif: selectionDe(), raison: "r_sans_selection", danger: true,
                         faire: () => supprimerSelection(etat.selection) },
  tout_selectionner: { cle: "a_tout_selectionner", touche: "Ctrl+A", page: true, actif: () => pageOuverte() && etat.outil === "selection",
                       raison: "r_sans_page", faire: () => toutSelectionner() },
  outil_selection: { ...outil("selection", "s"), ecriture: undefined, page: true },
  outil_supprimer: outil("supprimer", null, { cle: "a_outil_supprimer" }),
  edition_masse: { cle: "a_edition_masse", ecriture: true, page: true, actif: () => selectionNavigateurs().ids.length > 0, raison: "r_selection_liste",
                   faire: () => { const s = selectionNavigateurs(); ouvrirEditionMasse(s.ids, s.cables); } },
  rechercher: { cle: "a_rechercher", touche: "Ctrl+K", faire: () => ouvrirRecherche() },
  // « Suchen » et « Ersetzen » d'EPLAN : textes, repères, propriétés du projet → onglet Résultats (Suchergebnisse)
  rechercher_projet: { cle: "a_rechercher_projet", touche: "Ctrl+F", ...SANS_PROJET, faire: () => ouvrirResultats() },
  remplacer_projet: { cle: "a_remplacer_projet", touche: "Ctrl+H", ecriture: true, ...SANS_PROJET, faire: () => remplacerDansProjet() },
  // Affichage
  zoom_avant: { cle: "a_zoom_avant", icone: "zoom_avant", ...SANS_PAGE, faire: () => zoomer(1.25) },
  zoom_arriere: { cle: "a_zoom_arriere", icone: "zoom_arriere", ...SANS_PAGE, faire: () => zoomer(0.8) },
  zoom_ajuster: { cle: "a_zoom_ajuster", icone: "zoom_ajuster", ...SANS_PAGE, faire: () => { ajusterVue(); appliquerVue(); } },
  grille: { cle: "a_grille", ...SANS_PAGE, coche: () => grille.afficher, faire: () => reglerGrille({ afficher: !grille.afficher }) },
  ...Object.fromEntries(PAS_GRILLE.map((d) => [`pas_grille_${String(d).replace(".", "_")}`, {
    cle: "pas_grille", libelle: () => t("pas_grille", { d: decimal(d, Number.isInteger(d) ? 0 : 1) }), groupe: "pas_grille", contexte: true, ...SANS_PAGE,
    visible: () => pasPossibles().includes(d), coche: () => pasGrille() === d, faire: () => reglerGrille({ pas: d }) }])),
  nuages: { cle: "nuages_revision", ecriture: true, ...SANS_PROJET, coche: () => !!etat.schema?.nuages?.afficher,
            faire: () => basculerNuages(!etat.schema?.nuages?.afficher) },
  traces_page: { cle: "traces_page", titre: "traces_page_titre", icone: "traces_page", ...IMPLANTATION, coche: () => !!etat.tracesPage,
                 faire: () => basculerTracesPage() },
  degagements: { cle: "degagements_montage", titre: "degagements_montage_titre", ...IMPLANTATION, coche: () => etat.degagements,
                 faire: () => basculerDegagements() },
  vue_3d: { cle: "a_vue_3d", court: "vue_3d", icone: "vue_3d", ...IMPLANTATION, faire: () => ouvrirVue3d() },
  page_precedente: { cle: "a_page_precedente", touche: "PageUp", actif: () => indicePage() > 0, raison: "r_premiere_page",
                     faire: () => changerPage(-1) },
  page_suivante: { cle: "a_page_suivante", touche: "PageDown", actif: () => indicePage() < (etat.schema?.pages.length ?? 0) - 1,
                   raison: "r_derniere_page", faire: () => changerPage(1) },
  langue_fr: { cle: "langue_fr", groupe: "langue", coche: () => etat.langue === "fr", faire: () => changerLangue("fr") },
  langue_de: { cle: "langue_de", groupe: "langue", coche: () => etat.langue === "de", faire: () => changerLangue("de") },
  langue_en: { cle: "langue_en", groupe: "langue", coche: () => etat.langue === "en", faire: () => changerLangue("en") },
  theme_clair: { cle: "theme_clair", groupe: "theme", coche: () => themeChoisi() === "clair", faire: () => changerTheme("clair") },
  theme_sombre: { cle: "theme_sombre", groupe: "theme", coche: () => themeChoisi() === "sombre", faire: () => changerTheme("sombre") },
  theme_systeme: { cle: "theme_systeme", groupe: "theme", coche: () => themeChoisi() === "systeme", faire: () => changerTheme("systeme") },
  // Insertion : les outils de la barre, avec leur touche (inchangée)
  outil_angle: outil("angle", "a"),
  outil_t: outil("t", "j", { cle: "a_t" }),
  outil_double: outil("double", "x"),
  outil_ligne_liaison: outil("ligne_liaison", "f"),
  outil_boite_noire: outil("boite_noire", "b"),
  outil_reprise: outil("reprise", "h"),
  outil_cable: outil("cable", "w"),
  outil_interruption: outil("interruption", "i"),
  outil_potentiel: outil("potentiel", "p", { cle: "a_potentiel" }),
  outil_definition_liaison: outil("definition_liaison", "l", { cle: "a_definition_liaison" }),
  outil_texte: outil("texte", "t"),
  outil_ligne: outil("ligne", "g"),
  outil_rectangle: outil("rectangle", "u"),
  outil_cercle: outil("cercle", "c"),
  outil_polyligne: outil("polyligne", "y"),
  outil_bord_macro: outil("bord_macro", "k"),
  // Cadre de structure (« Strukturkasten » d'EPLAN) : un rectangle qui donne sa structure aux appareils créés dedans.
  outil_cadre_structure: outil("cadre_structure", null, { cle: "a_cadre_structure" }),
  outil_armoire: outilImplantation("armoire"),
  outil_plaque: outilImplantation("plaque"),
  outil_rail: outilImplantation("rail"),
  outil_goulotte: outilImplantation("goulotte"),
  outil_chemin: outilImplantation("chemin"),
  outil_porte: outilImplantation("porte"),
  outil_decoupe: outilImplantation("decoupe"),
  outil_zone_interdite: outilImplantation("zone_interdite"),
  outil_entree_cable: outilImplantation("entree_cable"),
  outil_passage: outilImplantation("passage"),
  outil_plage: outilImplantation("plage"),
  outil_trace: outilImplantation("trace", { cle: "dessiner_trace" }),
  nouvel_appareil: { cle: "a_nouvel_appareil", ecriture: true, icone: "nouvel_appareil", ...SANS_PROJET,
                     faire: () => ouvrirDialogue("#nouvel-appareil", "#na-article") },
  macro: { cle: "a_macro", ecriture: true, icone: "macro", ...SANS_PROJET, faire: () => montrerOnglet("macros", "#ma-macro") },
  // Pose « symbole d'abord » (Einfügezentrum, Symbolauswahl d'EPLAN) : le centre d'insertion, ouvert sur les symboles.
  inserer_symbole: { cle: "a_inserer_symbole", ecriture: "page", ...SANS_PAGE, faire: () => ouvrirCentreInsertion("symboles") },
  centre_insertion: { cle: "a_centre_insertion", ecriture: true, ...SANS_PROJET, faire: () => ouvrirCentreInsertion() },
  // Projet
  structures: { cle: "a_structures", ...SANS_PROJET, faire: () => ouvrirDialogue("#structures") },
  revisions: { cle: "a_revisions", ...SANS_PROJET, faire: () => ouvrirDialogue("#revisions") },
  rapports: { cle: "a_rapports", ...SANS_PROJET, faire: () => ouvrirDialogue("#rapports") },
  // Pas encore de page d'implantation : la crée (Nouvelle page…, type implantation choisi) si l'on peut écrire.
  ouvrir_implantation: { cle: "a_ouvrir_implantation", actif: () => !!pageImplantation() || peutCreerImplantation(), raison: "r_sans_implantation",
                         faire: () => (pageImplantation() ? choisirPage(pageImplantation().id) : nouvellePage({ type: "implantation" })) },
  numeroter_reperes: { cle: "a_numeroter_reperes", ecriture: true, ...SANS_PROJET, faire: () => numeroterReperes() },
  numeroter_liaisons: { cle: "a_numeroter_liaisons", ecriture: true, ...SANS_PROJET, faire: () => numeroterLiaisons() },
  // Câbles automatiques (« Kabel automatisch erzeugen », « Automatisch erzeugte Kabel löschen » d'EPLAN).
  generer_cables: { cle: "a_generer_cables", ecriture: true, ...SANS_PROJET, faire: () => genererCables() },
  supprimer_cables_auto: { cle: "a_supprimer_cables_auto", ecriture: true, ...SANS_PROJET, faire: () => supprimerCablesAuto() },
  router_fils: { cle: "router", ecriture: true, icone: "router_fils", ...IMPLANTATION, faire: () => routerFils() },
  bilan_thermique: { cle: "a_bilan_thermique", ...SANS_PROJET, faire: () => conceptionThermique() },
  proprietes_projet: { cle: "a_proprietes_projet", ...SANS_PROJET, faire: () => proprietesProjet() },
  renommer_projet: { cle: "a_renommer_projet", ecriture: true, ...SANS_PROJET, faire: () => renommerProjet(projetCourant()) },
  passer_standard: { cle: "a_passer_standard", ecriture: true, ...SANS_PROJET, faire: () => passerStandard() },
  supprimer_projet: { cle: "a_supprimer_projet", ecriture: true, danger: true,
                      actif: () => projetOuvert() && peutSupprimerProjet(projetCourant()), raison: "r_droit_supprimer_projet",
                      faire: () => supprimerProjet(projetCourant()) },
  creer_projet_base: { cle: "a_creer_projet_base", ecriture: true, ...SANS_PROJET, faire: () => creerProjetBase() },
  // Outils
  controles: { cle: "a_controles", ...SANS_PROJET, faire: () => montrerControles("#choix-controle") },
  traduire: { cle: "a_traduire", ecriture: true, ...SANS_PROJET, faire: () => traduireProjet() },
  traduction_saisie: { cle: "a_traduction_saisie", ecriture: true, ...SANS_PROJET, coche: () => !!etat.schema?.traduction_saisie?.active,
                       faire: () => basculerTraductionSaisie(!etat.schema?.traduction_saisie?.active) },
  comparer_revisions: { cle: "a_comparer", ...SANS_PROJET, faire: () => comparerDialogue() },
  // Commentaires de relecture (Kommentare d'EPLAN) : fenêtre, import des annotations d'un PDF relu, suppression d'un coup
  commentaires: { cle: "a_commentaires", ...SANS_PROJET, faire: () => ouvrirCommentaires() },
  importer_commentaires: { cle: "a_importer_commentaires", titre: "importer_commentaires_titre", ecriture: true, ...SANS_PROJET,
                           faire: () => $("#fichier-commentaires").click() },
  supprimer_commentaires: { cle: "a_supprimer_commentaires", ecriture: true, ...SANS_PROJET,
                            actif: () => !!etat.schema?.commentaires?.length, raison: "r_sans_commentaire", faire: () => supprimerCommentaires() },
  outil_commentaire: outil("commentaire", null, { icone: "commentaire" }),
  outil_commentaire_rectangle: outil("commentaire_rectangle", null, { icone: "commentaire" }),
  outil_commentaire_polygone: outil("commentaire_polygone", null, { icone: "commentaire" }),
  commentaire_proprietes: ctx("a_commentaire_proprietes", { faire: (o) => proprietesCommentaire(o.commentaire) }),
  commentaire_repondre: ctx("a_commentaire_repondre", { ecriture: true, faire: (o) => repondreCommentaire(o.commentaire) }),
  commentaire_aller: ctx("a_commentaire_aller", { visible: (o) => o?.commentaire?.page !== etat.page, faire: (o) => allerAuCommentaire(o.commentaire) }),
  commentaire_supprimer: ctx("a_commentaire_supprimer", { ecriture: true, danger: true,
                                                          faire: (o) => ecrire(`/commentaires/${o.id}`, "DELETE") }),
  atelier_articles: { cle: "a_atelier", faire: () => ouvrirAtelierArticles() },
  administration: { cle: "a_administration",
                    visible: () => !!(etat.config?.ecriture && etat.config.gestion_droits && etat.config.droits?.includes("administration")),
                    faire: () => ouvrirAdministration() },
  // Fenêtre
  panneau_gauche: { cle: "a_panneau_gauche", icone: "panneau_gauche", coche: () => !$("#gauche").hidden, faire: () => montrerPanneau("gauche", $("#gauche").hidden) },
  panneau_droit: { cle: "a_panneau_droit", icone: "panneau_droit", coche: () => !$("#droite").hidden, faire: () => montrerPanneau("droite", $("#droite").hidden) },
  nav_appareils: { cle: "a_nav_appareils", faire: () => ouvrirNavigateur("#nav-appareils", $("#filtre").hidden ? "#appareils-liste" : "#filtre") },
  nav_implantation: { cle: "navigateur_implantation", ...IMPLANTATION, faire: () => ouvrirNavigateur("#implantation") },
  nav_cables: { cle: "navigateur_cables", ...SANS_PROJET, faire: () => ouvrirNavigateur("#nav-cables") },
  nav_fiches: { cle: "navigateur_fiches", ...SANS_PROJET, faire: () => ouvrirNavigateur("#nav-fiches") },
  nav_bus: { cle: "navigateur_bus", ...SANS_PROJET, faire: () => ouvrirNavigateur("#nav-bus") },
  nav_automates: { cle: "navigateur_automates", ...SANS_PROJET, faire: () => ouvrirNavigateur("#nav-automates") },
  mnemoniques_auto: { cle: "a_mnemoniques_auto", ecriture: true, ...SANS_PROJET, faire: () => mnemoniquesAutomatiques() },
  importer_affectation: { cle: "a_importer_affectation", ecriture: true, ...SANS_PROJET, faire: () => $("#fichier-affectation").click() },
  exporter_affectation: { cle: "a_exporter_affectation", ...SANS_PROJET, faire: () => exporterAffectation() },
  nav_potentiels: { cle: "navigateur_potentiels", ...SANS_PROJET, faire: () => ouvrirNavigateur("#nav-potentiels") },
  reinitialiser_disposition: { cle: "a_reinitialiser_disposition", faire: () => reinitialiserDisposition() },
  // Aide
  raccourcis: { cle: "a_raccourcis", faire: () => montrerRaccourcis() },
  documentation: { cle: "a_documentation", touche: "F1", faire: () => ouvrirGuide(chapitreAide()) },
  a_propos: { cle: "a_a_propos", faire: () => aPropos() },
  // Onglets des pages ouvertes (zone centrale, § 3) : Ctrl+Tab et Ctrl+W dans l'application de bureau ; dans un
  // navigateur web, qui les garde pour ses propres onglets, Alt+Page suiv., Alt+Page préc. et Alt+W.
  onglet_suivant: { cle: "a_onglet_suivant", touche: "Ctrl+Tab", autres: ["Alt+PageDown"], actif: () => aOnglets(2),
                    raison: "r_un_onglet", faire: () => changerOnglet(1) },
  onglet_precedent: { cle: "a_onglet_precedent", touche: "Ctrl+Shift+Tab", autres: ["Alt+PageUp"], actif: () => aOnglets(2),
                      raison: "r_un_onglet", faire: () => changerOnglet(-1) },
  fermer_onglet: { cle: "a_fermer_onglet", touche: "Ctrl+W", autres: ["Alt+W"], actif: (o) => !!(o?.page || etat.page),
                   raison: "r_sans_page", faire: (o) => fermerOnglet(o?.page?.id ?? etat.page) },
  fermer_autres_onglets: { cle: "a_fermer_autres_onglets", actif: () => aOnglets(2), raison: "r_un_onglet",
                           faire: (o) => fermerAutresOnglets(o?.page?.id ?? etat.page) },
  deplacer_onglet_gauche: ctx("a_deplacer_onglet_gauche", { touche: "Ctrl+Shift+ArrowLeft", actif: (o) => rangOnglet(o) > 0,
                                                             raison: "r_premier_onglet", faire: (o) => deplacerOnglet(o.page.id, -1) }),
  deplacer_onglet_droite: ctx("a_deplacer_onglet_droite", { touche: "Ctrl+Shift+ArrowRight",
                                                             actif: (o) => rangOnglet(o) >= 0 && rangOnglet(o) < (etat.onglets?.pages.length ?? 0) - 1,
                                                             raison: "r_dernier_onglet", faire: (o) => deplacerOnglet(o.page.id, 1) }),
  // Menus contextuels (étape 5, § 5) : touches de la sélection, inchangées (rejouées par `toucher`)
  pivoter: { cle: "a_pivoter", touche: "r", ecriture: "page",
             actif: () => [etat.selection, ...(etat.selectionPlus || [])].some(tournable),
             raison: "r_sans_selection", faire: () => tournerSelection(),
             // menu contextuel d'un objet d'implantation : seulement ceux qui pivotent (rail, goulotte, chemin)
             visible: (o) => o?.type !== "objet_implantation" || LINEAIRES_IMPLANTATION.includes(o.objet) },
  miroir: { cle: "a_miroir", touche: "m", ecriture: "page", actif: selectionDe("placement"), raison: "r_sans_selection", faire: toucher("m") },
  // Implantation : la variante d'un appareil placé, d'un rail, d'une goulotte est son orientation (Tab vaut R).
  variante_suivante: { cle: "a_variante_suivante", touche: "Tab", ecriture: "page",
                       actif: () => !!etat.selection && etat.selection.type !== "interruption" && tournable(etat.selection),
                       raison: "r_sans_selection", faire: toucher("Tab") },
  creer_macro: { cle: "a_creer_macro", touche: "Enter", ecriture: "page", actif: selectionDe("bord_macro", "boite_noire"),
                 raison: "r_bord_ou_boite", faire: toucher("Enter") },
  modifier_bord: { cle: "a_modifier_bord", touche: "e", ecriture: "page", actif: selectionDe("bord_macro"), raison: "r_bord", faire: toucher("e") },
  affecter_bord: { cle: "a_affecter_bord", touche: "o", ecriture: "page", actif: selectionDe("bord_macro"), raison: "r_bord", faire: toucher("o") },
  // Contenu posé avant le lien (copie, ancienne insertion) : rattaché à sa macro du profil pour la mise à jour des macros.
  rattacher_macro: ctx("a_rattacher_macro", { ecriture: "page", visible: deType("bord_macro", "selection_multiple"),
                                              faire: (o) => rattacherMacro(o) }),
  // L'ancien clic droit du panneau des appareils (représentation externe) : une case du menu contextuel de la fonction.
  representation_externe: { cle: "a_representation_externe", ecriture: true, coche: (o) => !!o?.f?.externe, actif: (o) => !!o?.f,
                            raison: "r_sans_fonction", faire: (o) => basculerExterne(o.f), contexte: true },
  // Type de représentation « graphique » (dessin seul, évalué comme une externe), comme EPLAN.
  representation_graphique: { cle: "a_representation_graphique", ecriture: true, coche: (o) => !!o?.f?.graphique, actif: (o) => !!o?.f && o.f.type !== "blindage",
                              raison: "r_sans_fonction", faire: (o) => basculerGraphique(o.f), contexte: true },
  // « BMK tauschen » d'EPLAN : deux appareils (navigateur, ou deux symboles de la page) échangent leurs repères complets.
  echanger_reperes: ctx("a_echanger_reperes", { ecriture: true, actif: (o) => o?.ids?.length === 2, raison: "r_deux_appareils",
                                                faire: (o) => echangerReperes(o.ids) }),
  nouvelle_fonction: ctx("a_nouvelle_fonction", { ecriture: true, visible: (o) => o?.genre === "appareil", faire: (o) => nouvelleFonction(o.ap) }),
  selection_appareils: ctx("a_selection_appareils", { ecriture: true, visible: (o) => !!o?.ap && !o.ap.cable && !o.ap.fiche && !o.ap.automate,
                                                      faire: (o) => selectionAppareils(o.ap) }),
  proprietes: ctx("a_proprietes", { faire: (o) => montrerProprietes(o) }),
  modifier_appareil: ctx("a_modifier_appareil", { ecriture: true, actif: (o) => !!o?.ap, raison: "r_sans_appareil",
                                                   faire: (o) => ouvrirEditionMasse([o.ap.id], !!o.ap.cable) }),
  remplacer_symbole: ctx("a_remplacer_symbole", { ecriture: "page", visible: deType("placement"), actif: (o) => symbolesRemplacement(o).length > 1,
                                                   raison: "r_un_symbole", faire: (o) => remplacerSymbole(o) }),
  renommer_repere: ctx("a_renommer_repere", { touche: "F2", ecriture: true, page: true, visible: (o) => !!o?.ap, faire: (o) => renommerRepere(o.ap) }),
  changer_article: ctx("a_changer_article", { ecriture: true, visible: (o) => !!o?.ap && !o.ap.fiche, faire: (o) => changerArticleAppareil(o.ap) }),
  renvois_croises: ctxTouche("a_renvois_croises", "q", ["placement", "boite_noire"]),
  renvoi_paire: ctxTouche("a_renvoi_paire", "v", ["placement", "boite_noire"], {
    coche: (o) => !!o?.paire, actif: (o) => o?.typePage !== "vue_ensemble", raison: "r_vue_ensemble" }),
  nb_conducteurs: ctxTouche("a_nb_conducteurs", "d", ["placement"], { visible: (o) => o?.type === "placement" && !!o.unifilaire }),
  taille_boite: ctxTouche("a_taille_boite", "d", ["boite_noire"]),
  point_boite: ctxTouche("a_point_boite", "n", ["boite_noire"]),
  symbole_boite: ctxTouche("a_symbole_boite", "s", ["boite_noire"], { actif: (o) => !o?.vueEnsemble, raison: "r_vue_ensemble" }),
  representation_noeud: ctxTouche("a_representation_noeud", "d", ["liaison"], { visible: (o) => o?.type === "liaison" && o.noeud === "t" }),
  ordre_noeud: ctxTouche("a_ordre_noeud", "o", ["liaison"]),
  cle_interruption: ctx("a_cle_interruption", { ecriture: "page", visible: deType("interruption"), faire: (o) => modifierInterruption(o) }),
  // Renvois des interruptions comme EPLAN : chaîne par défaut (1↔2, 3↔4…), étoile autour d'une source cochée.
  source_etoile: ctx("a_source_etoile", { ecriture: "page", visible: deType("interruption"), coche: (o) => !!o?.sourceEtoile,
                                           faire: (o) => ecrire(`/interruptions/${o.id}`, "PATCH", { source_etoile: !o.sourceEtoile }) }),
  tous_renvois: ctx("a_tous_renvois", { ecriture: "page", visible: deType("interruption"), coche: (o) => !!o?.tousRenvois,
                                         faire: (o) => ecrire(`/interruptions/${o.id}`, "PATCH", { tous_renvois: !o.tousRenvois }) }),
  modifier_texte: ctxTouche("a_modifier_texte", "e", ["objet"], { visible: (o) => o?.type === "objet" && ["texte", "note", "cadre", "structure"].includes(o.objet) }),
  style_trait: ctxTouche("a_style_trait", "d", ["objet"]),
  ouvrir_lien: ctx("a_ouvrir_lien", { visible: (o) => !!o?.lien, faire: (o) => ouvrirLien(o.lien) }),
  modifier_point: ctxTouche("a_modifier_point", "e", ["point_appareil"]),
  connexion_externe: ctx("a_connexion_externe", { ecriture: "page", visible: deType("definition_liaison"), coche: (o) => !!o?.externe,
                                                   faire: (o) => ecrire(`/definitions_liaison/${o.id}`, "PATCH", { externe: !o.externe }) }),
  ouvrir_cable: ctx("a_ouvrir_cable", { actif: (o) => !!o?.cable, raison: "r_sans_appareil", faire: (o) => montrerCable(o.cable) }),
  affecter_cable: ctx("a_affecter_cable", { ecriture: true, actif: (o) => !!o?.cable, raison: "r_sans_appareil",
                                            faire: async (o) => { await montrerCable(o.cable); await affecterCable(); } }),
  changer_article_cable: ctx("a_changer_article_cable", { ecriture: true, actif: (o) => !!o?.cable, raison: "r_sans_appareil",
                                                          faire: async (o) => { await montrerCable(o.cable); await changerArticleCable(); } }),
  reglages_cable: ctx("a_reglages_cable", { ecriture: true, actif: (o) => !!o?.cable, raison: "r_sans_appareil",
                                            faire: async (o) => { await montrerCable(o.cable); await reglerCable(); } }),
  voir_implantation: ctx("a_voir_implantation", { visible: (o) => !!autreRepresentation(o, true), faire: (o) => allerRepresentation(autreRepresentation(o, true)) }),
  voir_schema: ctx("a_voir_schema", { visible: (o) => !!autreRepresentation(o, false), faire: (o) => allerRepresentation(autreRepresentation(o, false)) }),
  accessoires_proposes: ctx("a_accessoires_proposes", { ecriture: "page", visible: (o) => o?.type === "implantation" || (o?.type === "objet_implantation" && o.objet === "rail"),
                                                        faire: (o) => accessoiresProposes(o) }),
  dimensions_objet: ctxTouche("a_dimensions_objet", "d", ["objet_implantation"]),
  // Légende d'armoire d'une plaque ou d'une porte (numéros de position, légende de fenêtre ou de page, comme EPLAN).
  // Conception thermique (Pro Panel) : réglages du champ portés par l'armoire, facteur de simultanéité d'un appareil.
  thermique_armoire: ctx("a_thermique_armoire", { ecriture: "page", visible: (o) => o?.type === "objet_implantation" && o.objet === "armoire",
                                                  faire: (o) => conceptionThermique(o.id) }),
  simultaneite_appareil: ctx("a_simultaneite", { ecriture: true, visible: (o) => !!appareilImplantation(o),
                                                 faire: (o) => reglerSimultaneite(appareilImplantation(o)) }),
  legende_armoire: ctx("a_legende_armoire", { ecriture: "page", visible: (o) => o?.type === "objet_implantation" && ["plaque", "porte"].includes(o.objet),
                                              faire: (o) => reglerLegende(o) }),
  // Appareil sans dimensions dans l'article : les saisir pour le poser (dialogue « Abmessungen » d'EPLAN).
  dimensions_pose: ctx("a_dimensions_pose", { ecriture: "page", visible: (o) => o?.type === "implantation_nav" && !o.fImpl?.largeur
                                              && !o.fImpl?.placements.length && !o.fImpl?.rang, faire: (o) => saisirDimensionsPose(o.fImpl) }),
  // Dégagements de montage d'un appareil placé (Einbauabstand du placement d'EPLAN) : propres au placement, ou ceux de l'article.
  degagements_appareil: ctx("a_degagements_appareil", { ecriture: "page", visible: deType("implantation"), faire: (o) => reglerDegagements(o) }),
  // Propriétés de l'objet › article (Pro Panel) : l'article d'un rail, d'une goulotte, d'une plaque… après la pose.
  article_objet: ctx("a_article_objet", { ecriture: "page",
                                          visible: (o) => o?.type === "objet_implantation" && !SANS_ARTICLE_IMPLANTATION.includes(o.objet),
                                          faire: (o) => changerArticleObjet(o.id, o.el?.dataset.article || "", o.el?.dataset.designation) }),
  accessoire_rail: ctxTouche("a_accessoire_rail", "n", ["objet_implantation"], { visible: (o) => o?.type === "objet_implantation" && o.objet === "rail" }),
  // Implantation (Pro Panel) : plaque centrée dans son armoire ; aligner et répartir une sélection, en une opération.
  // Textes de propriétés (« Eigenschaftsanordnung » d'EPLAN) : replacer ceux qui se chevauchent, en une opération ;
  // disposition d'un symbole (article, texte vertical, place par défaut).
  decaler_textes: { cle: "a_decaler_textes", titre: "a_decaler_textes_titre", ecriture: "page", page: true,
                    actif: (o) => pageOuverte() && pageSchema(o?.page || pageCourante()), raison: "r_page_schema",
                    faire: (o) => decalerTextes(o) },
  disposition_textes: ctx("a_disposition_textes", { ecriture: "page", visible: deType("placement"), faire: (o) => dispositionTextes(o) }),
  centrer_armoire: { cle: "a_centrer_armoire", ecriture: "page", ...IMPLANTATION, actif: (o) => surImplantation() && !!objetACentrer(o),
                     raison: "r_centrer_armoire", visible: (o) => o?.type !== "objet_implantation" || o.objet !== "armoire",
                     faire: (o) => centrerDansArmoire(objetACentrer(o)) },
  aligner_gauche: alignement("gauche"),
  aligner_centre: alignement("centre"),
  aligner_droite: alignement("droite"),
  aligner_haut: alignement("haut"),
  aligner_milieu: alignement("milieu"),
  aligner_bas: alignement("bas"),
  repartir_horizontal: alignement("horizontal", 3),
  repartir_vertical: alignement("vertical", 3),
  potentiel_proprietes: ctx("a_potentiel_proprietes", { ecriture: true, actif: (o) => o?.potentiel != null || !!o?.definition, raison: "r_sans_potentiel",
                                                        faire: (o) => proprietesPotentiel(o) }),
  surligner_potentiel: ctx("a_surligner_potentiel", { actif: (o) => o?.potentiel != null, raison: "r_sans_potentiel",
                                                      coche: (o) => o?.potentiel != null && etat.surligne === o.potentiel, faire: (o) => surlignerPotentiel(o.potentiel) }),
  potentiel_navigateur: ctx("a_potentiel_navigateur", { actif: (o) => o?.potentiel != null, raison: "r_sans_potentiel",
                                                        faire: (o) => potentielDansNavigateur(o) }),
  supprimer_segment: ctx("a_supprimer_segment", { touche: "Delete", ecriture: "page", danger: true, faire: () => supprimerSelection(etat.selection) }),
  quitter_outil: ctx("a_quitter_outil", { touche: "Escape", visible: () => etat.outil !== "selection", faire: () => choisirOutil("selection") }),
  proprietes_page: ctx("a_proprietes_page", { actif: (o) => !!(o?.page || pageCourante()), raison: "r_sans_page", faire: (o) => proprietesPage(o?.page) }),
  // Pages (arborescence, onglets)
  ouvrir_page: ctx("a_ouvrir_page", { faire: (o) => ouvrirPageOnglet(o.page.id, false) }),
  ouvrir_page_onglet: ctx("a_ouvrir_page_onglet", { faire: (o) => ouvrirPageOnglet(o.page.id, true) }),
  renommer_page: ctx("a_renommer_page", { ecriture: true, actif: (o) => !!o?.page && !o.page.rapport, raison: "r_page_rapport",
                                          faire: (o) => renommerPage(o.page) }),
  nouvelle_page_avant: ctx("a_nouvelle_page_avant", { ecriture: true, faire: (o) => nouvellePage({ reference: o.page, sens: -1 }) }),
  nouvelle_page_apres: ctx("a_nouvelle_page_apres", { ecriture: true, faire: (o) => nouvellePage({ reference: o.page, sens: 1 }) }),
  exporter_pdf_structure: ctx("a_exporter_pdf_structure", { actif: (o) => !!o?.page?.structure, raison: "r_sans_structure",
                                                            faire: (o) => window.open(`/projets/${etat.projet}/pdf?structure=${encodeURIComponent(o.page.structure)}`, "_blank") }),
  exporter_dxf_page: ctx("a_exporter_dxf_page", { faire: (o) => { window.location.href = `/pages/${o.page.id}.dxf`; } }),
  supprimer_page_objet: ctx("a_supprimer_page", { ecriture: true, danger: true, faire: (o) => supprimerPage(o.page) }),
  // Presse-papiers des pages (navigateur de pages d'EPLAN) : couper ou copier les pages visées (Maj+clic : plusieurs),
  // coller sur un niveau de structure ou une page (fenêtre « adapter la structure », aperçu des noms d'arrivée).
  couper_pages: ctx("a_couper_pages", { ecriture: true, actif: (o) => pagesVisees(o).some((p) => !p.rapport), raison: "r_page_rapport_seule",
                                        faire: (o) => pagesEnPresse(o, "couper") }),
  copier_pages: ctx("a_copier_pages", { actif: (o) => pagesVisees(o).some((p) => !p.rapport), raison: "r_page_rapport_seule",
                                        faire: (o) => pagesEnPresse(o, "copier") }),
  coller_pages: ctx("a_coller_pages", { ecriture: true, actif: () => !!etat.pressePages?.ids.length, raison: "r_presse_pages_vide",
                                        faire: (o) => collerPages(o) }),
  numeroter_pages: { cle: "a_numeroter_pages", ecriture: true, ...SANS_PROJET, faire: (o) => numeroterPages(o) },
  // Appareils, fonctions et lignes des navigateurs
  ouvrir_bornier: ctx("a_ouvrir_bornier", { visible: (o) => o?.genre === "bornier", faire: (o) => ouvrirBornier(o.ap.id) }),
  ouvrir_cable_appareil: ctx("a_ouvrir_cable", { visible: (o) => o?.genre === "cable", faire: (o) => montrerCable(o.ap.id) }),
  ouvrir_fiche: ctx("a_ouvrir_fiche", { visible: (o) => o?.genre === "fiche", faire: (o) => ouvrirFiche(o.ap.id) }),
  ouvrir_automate: ctx("a_ouvrir_automate", { visible: (o) => o?.genre === "automate" || !!o?.carte, faire: (o) => ouvrirAutomate(o.carte || o.ap.id) }),
  placer_page: ctx("a_placer_page", { ecriture: "page", actif: (o) => !!premiereNonPlacee(o) && (o.typePage ?? "") !== "implantation" && !!o.typePage,
                                      raison: "r_rien_a_placer", faire: (o) => { const f = premiereNonPlacee(o); armerPlacement(o.ap, f, symbolesPage(f).length ? "placer" : "boite_noire"); } }),
  placer_implantation: ctx("a_placer_implantation", { ecriture: true, visible: (o) => !!o?.ap && !o.ap.cable, actif: () => !!pageImplantation(),
                                                      raison: "r_sans_implantation", faire: (o) => placerSurImplantation(o.ap) }),
  ajouter_bornes: ctx("a_ajouter_bornes", { ecriture: true, visible: (o) => o?.genre === "bornier" || (o?.genre === "appareil" && !!o.ap?.fonctions.some((f) => !f.definition)),
                                            faire: (o) => ajouterBornes(o.ap) }),
  ajouter_broches: ctx("a_ajouter_broches", { ecriture: true, visible: (o) => o?.genre === "fiche", faire: (o) => ajouterBroches(o.ap) }),
  ajouter_points: ctx("a_ajouter_points", { ecriture: true, visible: (o) => o?.genre === "automate", faire: (o) => ajouterPointsAutomate(o.ap) }),
  numeroter_selection: ctx("a_numeroter_selection", { ecriture: true, faire: (o) => numeroterReperes(o.ids || [o.ap.id]) }),
  edition_masse_objets: ctx("a_edition_masse_objets", { ecriture: true, actif: (o) => !!o?.ids?.length, raison: "r_sans_appareil",
                                                        faire: (o) => ouvrirEditionMasse(o.ids, !!o.cables) }),
  supprimer_appareil: ctx("a_supprimer_appareil", { ecriture: true, danger: true, faire: (o) => supprimerAppareils(o.ids || [o.ap.id]) }),
  placer_fonction: ctx("a_placer_fonction", { ecriture: "page", actif: (o) => !!o?.typePage && o.typePage !== "implantation", raison: "r_page_schema",
                                              faire: (o) => armerPlacement(o.ap, o.f) }),
  placer_boite_noire: ctx("a_placer_boite_noire", { ecriture: "page", actif: (o) => !!o?.typePage && o.typePage !== "implantation", raison: "r_page_schema",
                                                    faire: (o) => armerBoiteNoire(o.ap, o.f) }),
  choisir_implantation: ctx("a_choisir_implantation", { faire: (o) => choisirImplantation(o.x, o.fImpl) }),
  modifier_port_bus: ctx("a_modifier_port_bus", { ecriture: true, faire: (o) => modifierPortBus(o.ligne) }),
  modifier_point_automate: ctx("a_modifier_point_automate", { ecriture: true, faire: (o) => modifierPointAutomate(o.ligne) }),
  mnemoniques_auto_points: ctx("a_mnemoniques_auto", { ecriture: true, faire: (o) => mnemoniquesAutomatiques(o.ids) }),
  deplacer_es: ctx("a_deplacer_es", { ecriture: true, actif: (o) => (o?.ids?.length ?? 0) >= 1 && (o?.ids?.length ?? 0) <= 2,
                                      raison: "r_un_point_automate", faire: (o) => deplacerEs(o.ids) }),
  relier_ports: ctx("a_relier_ports", { ecriture: true, actif: (o) => (o?.ids?.length ?? 0) >= 2, raison: "r_deux_ports", faire: (o) => relierPorts(o.ids) }),
  delier_ports: ctx("a_delier_ports", { ecriture: true, faire: (o) => delierPorts(o.ids, o.lignes) }),
  borne_principale: ctx("a_borne_principale", { ecriture: true, actif: (o) => !o?.borne?.principale, raison: "r_deja_principale",
                                                faire: (o) => actionBornier(`/bornes/${o.borne.id}/principale`, "POST", {}) }),
  borne_reserve: ctx("a_borne_reserve", { ecriture: true, coche: (o) => !!o?.borne?.reserve,
                                          faire: (o) => actionBornier(`/bornes/${o.borne.id}/reserve`, "POST", { reserve: !o.borne.reserve }) }),
  borne_pont: ctx("a_borne_pont", { ecriture: true, faire: (o) => pontVersSuivante(o) }),
  borne_monter: ctx("a_borne_monter", { ecriture: true, actif: (o) => (o?.borne?.rang ?? 0) > 1, raison: "r_premiere_borne",
                                        faire: (o) => actionBornier(`/bornes/${o.borne.id}/deplacer`, "POST", { position: o.borne.rang - 1 }) }),
  borne_descendre: ctx("a_borne_descendre", { ecriture: true, actif: (o) => (o?.borne?.rang ?? 0) < (o?.rangs ?? 0), raison: "r_derniere_borne",
                                              faire: (o) => actionBornier(`/bornes/${o.borne.id}/deplacer`, "POST", { position: o.borne.rang + 1 }) }),
  renumeroter_bornier: ctx("a_renumeroter_bornier", { ecriture: true, faire: () => renumeroterBornier() }),
  proprietes_bornes: ctx("a_proprietes_bornes", { ecriture: true, faire: () => proprietesDesBornes() }),
  borne_permuter: ctx("a_borne_permuter", { ecriture: true, coche: (o) => !!o?.borne?.cotes_permutes, faire: (o) => permuterBornes(o?.borne) }),
  borne_accessoire: ctx("a_borne_accessoire", { ecriture: true, faire: (o) => accessoireBornes(o?.borne) }),
  borne_ouverte: ctx("a_borne_ouverte", { ecriture: true, visible: (o) => BORNES_OUVRABLES.includes(o?.borne?.categorie),
                                          coche: (o) => !!o?.borne?.ouverte,
                                          faire: (o) => actionBornier(`/appareils/${o.bornier.id}/bornes`, "PATCH",
                                                                      { bornes: [o.borne.id], valeurs: { ouverte: !o.borne.ouverte } }) }),
  accessoire_deplacer: ctx("a_accessoire_deplacer", { ecriture: true, faire: (o) => deplacerAccessoire(o.accessoire, o.bornier) }),
  accessoire_retirer: ctx("a_accessoire_retirer", { ecriture: true, danger: true,
                                                    faire: (o) => actionBornier(`/bornes/${o.accessoire.borne_id}/accessoires/${o.accessoire.index}`, "DELETE") }),
  // Borne (navigateur d'appareils, éditeur de bornier) ou broche ajoutée : DELETE /fonctions/{id} ; ce qui vient de l'article
  // de l'appareil est refusé par le serveur (message tel quel).
  supprimer_borne: ctx("a_supprimer_borne", { ecriture: true, danger: true,
                                              visible: (o) => !!o?.borne || o?.f?.type === "borne" || !!o?.f?.type?.startsWith("broche_"),
                                              libelle: (o) => (o?.f?.type?.startsWith("broche_") ? t("a_supprimer_broche") : ""),
                                              faire: (o) => supprimerBorneOuBroche(o, o.f?.type?.startsWith("broche_") ? "broche" : "borne") }),
  ouvrir_projet_objet: ctx("a_ouvrir", { faire: (o) => ouvrirDepuisAccueil(o.projet.id) }),
  copier_projet: ctx("a_copier_projet", { ecriture: true, faire: (o) => nouveauDepuisModele(o.projet.id) }),
  // Organiser (gestion de projets d'EPLAN) : renommer (code), supprimer définitivement (droit projet.supprimer).
  renommer_projet_objet: ctx("a_renommer_projet", { actif: () => !!etat.config?.ecriture, raison: "r_lecture", faire: (o) => renommerProjet(o.projet) }),
  supprimer_projet_objet: ctx("a_supprimer_projet", { danger: true, actif: (o) => peutSupprimerProjet(o?.projet),
                                                      raison: "r_droit_supprimer_projet", faire: (o) => supprimerProjet(o.projet) }),
  exporter_projet_xml: ctx("a_exporter_projet_xml", { faire: (o) => { window.location.href = `/projets/${o.projet.id}/projet.xml`; } }),
  aller_insertion: ctx("a_aller_insertion", { actif: (o) => !!o?.insertion?.page_id, raison: "r_sans_page", faire: (o) => choisirPage(o.insertion.page_id) }),
  actualiser_insertion: ctx("a_actualiser_insertion", { ecriture: true, visible: (o) => o?.insertion?.etat === "perimee", faire: (o) => actualiserInsertion(o.insertion) }),
  detacher_insertion: ctx("a_detacher_insertion", { ecriture: true, danger: true, faire: (o) => detacherInsertion(o.insertion) }),
  // Panneaux du navigateur gauche (étape 4 : dialogues ouverts par le menu Projet)
  creer_appareil: boutonPanneau("#na-creer", "creer", () => nouvelAppareil(), { ecriture: true }),
  inserer_macro: boutonPanneau("#ma-inserer", "inserer", () => armerMacro(), { ecriture: "page" }),
  actualiser_macros: boutonPanneau("#ma-actualiser", "actualiser_macros", () => actualiserInsertions(), { ecriture: true }),
  ajouter_rapport: boutonPanneau("#ra-ajouter", "ajouter_rapport", () => ajouterRapport(), { ecriture: true }),
  actualiser_rapports: boutonPanneau("#ra-actualiser", "actualiser", () => actualiserRapports(),
                                     { ecriture: true, icone: "actualiser", titre: "actualiser_rapports_titre" }),
  ajouter_structure: boutonPanneau("#st-ajouter", "ajouter_structure", () => ajouterStructure(), { ecriture: true }),
  trier_structures: boutonPanneau("#st-trier", "trier_structures", () => trierStructures(), { ecriture: true }),
  nettoyer_structures: boutonPanneau("#st-nettoyer", "nettoyer_structures", () => nettoyerStructures(), { ecriture: true }),
  creer_revision: boutonPanneau("#rev-creer", "creer_revision", () => creerRevision(), { ecriture: true }),
  figer_revision: boutonPanneau("#rev-figer", "figer_revision", () => figerRevision(), { ecriture: true }),
  viser_revision: boutonPanneau("#rev-viser", "viser_revision", () => viserRevision(), { ecriture: true }),
  verifier_revision: boutonPanneau("#rev-verifier", "verifier_revision", () => signerRevision("verifie", false), { ecriture: true }),
  valider_revision: boutonPanneau("#rev-valider", "valider_revision", () => signerRevision("valide", false), { ecriture: true }),
  decrire_page: boutonPanneau("#rev-decrire-page", "decrire_page", () => decrireRevisionPage(), { ecriture: true }),
  verifier_page: boutonPanneau("#rev-verifier-page", "verifier_page", () => signerRevision("verifie", true), { ecriture: true }),
  valider_page: boutonPanneau("#rev-valider-page", "valider_page", () => signerRevision("valide", true), { ecriture: true }),
  verification_page: boutonPanneau("#rev-proprietes-page", "verification_page", () => verificationPage(), { ecriture: true }),
  comparer: boutonPanneau("#rev-comparer", "comparer", () => comparerRevisions()),
};
// Touches des outils (une lettre, sans Ctrl), tirées du registre : `clavier()` les lit.
const TOUCHES = Object.fromEntries(Object.values(ACTIONS).filter((a) => a.outil && a.touche).map((a) => [a.touche, a.outil]));

// Barre de menus (§ 4) : ids du registre, "|" séparateur, { cle, sous } sous-menu (tableau, ou fonction qui le rend :
// entrées calculées { libelle, faire, coche, actif, raison }).
const MENUS = [
  { cle: "menu_fichier", entrees: [
    "nouveau_projet", "nouveau_depuis_modele", "ouvrir_projet", { cle: "a_projets_recents", sous: () => entreesProjetsRecents() }, "accueil", "|",
    "nouvelle_page", "supprimer_page", "|",
    { cle: "a_importer", sous: ["importer_projet_xml", "|", "importer_dxf", "fusionner_xml", "importer_appareils", "importer_commentaires"] },
    { cle: "a_exporter", sous: ["exporter_pdf", "exporter_pdf_page", "exporter_dxf", { cle: "a_exporter_listes", sous: () => entreesListes() }, "|",
                                 "exporter_glb", "exporter_step", "usinages"] }, "|",
    "deconnexion"] },
  { cle: "menu_edition", entrees: [
    "annuler", "retablir", "|", "couper", "copier", "coller", "dupliquer", "supprimer_selection", "mode_insertion", "|",
    "outil_selection", "tout_selectionner", "outil_supprimer", "|", { cle: "a_aligner", sous: ALIGNER.sous, ...IMPLANTATION }, "decaler_textes", "|",
    "edition_masse", "rechercher", "rechercher_projet", "remplacer_projet"] },
  { cle: "menu_affichage", entrees: [
    "zoom_avant", "zoom_arriere", "zoom_ajuster", "grille", { cle: "a_pas_grille", sous: () => entreesPasGrille(), ...SANS_PAGE }, "|", "nuages", "traces_page", "degagements", "vue_3d", "usinages", "|",
    "page_precedente", "page_suivante", "|", { cle: "a_langue", sous: ["langue_fr", "langue_de", "langue_en"] },
    { cle: "a_theme", sous: ["theme_clair", "theme_sombre", "|", "theme_systeme"] }] },
  { cle: "menu_insertion", entrees: [
    "outil_angle", "outil_t", "outil_double", "outil_ligne_liaison", "outil_boite_noire", "outil_reprise", "outil_cable",
    "outil_interruption", "outil_potentiel", "outil_definition_liaison", "|",
    "outil_texte", "outil_ligne", "outil_rectangle", "outil_cercle", "outil_polyligne", "outil_bord_macro", "outil_cadre_structure", "|",
    { cle: "a_commentaire", sous: ["outil_commentaire", "outil_commentaire_rectangle", "outil_commentaire_polygone"] }, "|",
    { cle: "a_implantation", sous: ["outil_armoire", "outil_plaque", "outil_rail", "outil_goulotte", "outil_chemin", "outil_porte",
                                     "outil_decoupe", "outil_zone_interdite", "outil_entree_cable", "outil_passage", "outil_plage",
                                     "outil_trace"], ...IMPLANTATION }, "|",
    "inserer_symbole", "centre_insertion", "nouvel_appareil", "macro"] },
  { cle: "menu_projet", entrees: [
    "structures", "revisions", "rapports", "|", "numeroter_pages", "numeroter_reperes", "numeroter_liaisons", "|", "generer_cables", "supprimer_cables_auto", "|",
    "router_fils", "bilan_thermique", "|", { cle: "a_automates", sous: ["nav_automates", "mnemoniques_auto", "|", "importer_affectation", "exporter_affectation"] }, "|",
    "proprietes_projet", "renommer_projet", "passer_standard", "creer_projet_base", "|", "supprimer_projet"] },
  { cle: "menu_outils", entrees: ["controles", "traduire", "traduction_saisie", "comparer_revisions", "|", { cle: "a_commentaires_menu", sous: ["commentaires", "importer_commentaires", "supprimer_commentaires"] }, "|", "atelier_articles", "|", "administration"] },
  { cle: "menu_fenetre", entrees: [
    "panneau_gauche", "panneau_droit", "|",
    { cle: "a_navigateurs", sous: ["nav_appareils", "nav_implantation", "nav_cables", "nav_fiches", "nav_bus", "nav_automates", "nav_potentiels"] }, "|",
    "onglet_suivant", "onglet_precedent", "fermer_onglet", "fermer_autres_onglets", "|",
    "reinitialiser_disposition"] },
  { cle: "menu_aide", entrees: ["raccourcis", "documentation", "|", "a_propos"] },
];

// Menus contextuels (étape 5, § 5) : type de l'objet visé → ids d'actions (même syntaxe que MENUS ; un sous-menu
// `sous` peut être une fonction de l'objet qui rend des entrées calculées). Ordre : éditer · naviguer · presse-papiers ·
// transformer · supprimer (en dernier, en rouge) ; la première action est l'action principale (en gras, double-clic).
const ALLER_A = { cle: "a_aller_a", sous: (o) => entreesAllerA(o) };
const VARIANTE = { cle: "a_variante", sous: (o) => entreesVariantes(o), actif: (o) => (o?.variantes?.length ?? 0) > 1, raison: "r_une_variante" };
const INSERER = { cle: "a_inserer", sous: (o) => entreesInsertion(o), actif: (o) => !!o?.typePage && o.typePage !== "rapport", raison: "r_page_rapport" };
const POTENTIEL = ["potentiel_proprietes", "surligner_potentiel", "potentiel_navigateur", "numeroter_liaisons"];
const APPAREIL_PAGE = ["proprietes", "modifier_appareil", "renommer_repere", "changer_article", "selection_appareils"];
const MENUS_CONTEXTUELS = {
  // Page : symboles, boîtes noires et bords de macro
  placement: () => [...APPAREIL_PAGE, "|", ALLER_A, "renvois_croises", "|", "couper", "copier", "dupliquer", "|", "remplacer_symbole", VARIANTE, "pivoter", "miroir",
                    "variante_suivante", "renvoi_paire", "nb_conducteurs", "representation_externe", "representation_graphique", "|", "disposition_textes", "decaler_textes", "|",
                    "supprimer_selection"],
  boite_noire: () => [...APPAREIL_PAGE, "|", ALLER_A, "renvois_croises", "|", "couper", "copier", "dupliquer", "|", "taille_boite", "point_boite", "symbole_boite",
                      "creer_macro", "renvoi_paire", "representation_externe", "|", "supprimer_selection"],
  bord_macro: () => ["modifier_bord", "affecter_bord", "creer_macro", "rattacher_macro", "|", "supprimer_selection"],
  point_appareil: () => ["modifier_point", "proprietes", "|", ALLER_A, "|", "supprimer_selection"],
  // Liaisons et potentiels
  liaison: () => ["representation_noeud", "ordre_noeud", "|", "couper", "copier", "dupliquer", "|", "pivoter", "variante_suivante", "|", "supprimer_selection"],
  ligne_liaison: () => [...POTENTIEL, "|", "couper", "copier", "dupliquer", "|", "supprimer_segment"],
  fil: () => [...POTENTIEL],
  definition: () => [...POTENTIEL, "|", "couper", "copier", "dupliquer", "|", "supprimer_selection"],
  definition_liaison: () => ["numeroter_liaisons", "connexion_externe", "|", "couper", "copier", "dupliquer", "|", "supprimer_selection"],
  interruption: () => ["cle_interruption", "source_etoile", "tous_renvois", "|", "couper", "copier", "dupliquer", "|", "pivoter", "|", "supprimer_selection"],
  // Câbles
  definition_cable: () => ["ouvrir_cable", "proprietes", "|", ALLER_A, "|", "couper", "copier", "dupliquer", "|", "affecter_cable", "changer_article_cable", "reglages_cable",
                           "|", "supprimer_selection"],
  blindage: () => ["ouvrir_cable", "reglages_cable", "|", "couper", "copier", "dupliquer", "|", "supprimer_selection"],
  // Textes et dessin libre
  objet: () => ["modifier_texte", "style_trait", "ouvrir_lien", "|", "couper", "copier", "dupliquer", "|", "supprimer_selection"],
  // Implantation
  implantation: () => [...APPAREIL_PAGE, "|", ALLER_A, "voir_schema", "|", "couper", "copier", "dupliquer", "|", "accessoires_proposes", "degagements_appareil", "simultaneite_appareil",
                       "vue_3d", "|", "pivoter", "|", "supprimer_selection"],
  objet_implantation: () => ["dimensions_objet", "article_objet", "legende_armoire", "thermique_armoire", "accessoire_rail", "accessoires_proposes", "centrer_armoire", "|", "vue_3d", "|", "couper", "copier", "dupliquer", "|",
                             "pivoter", "|", "supprimer_selection"],
  accessoire_implantation: () => ["vue_3d", "|", "supprimer_selection"],
  // Plusieurs objets de la page (Maj+clic) : les actions communes
  selection_multiple: () => ["edition_masse_objets", "rattacher_macro", "echanger_reperes", "|", "couper", "copier", "dupliquer", "|", ALIGNER, "pivoter", "decaler_textes", "|",
                             "supprimer_selection"],
  // Commentaire de relecture (page ou fenêtre des commentaires)
  commentaire: () => ["commentaire_proprietes", "commentaire_repondre", "commentaire_aller", "|",
                      { cle: "a_etat_relecture", sous: (o) => entreesStatutCommentaire(o) }, "|", "commentaire_supprimer"],
  // Zone vide de la page
  page_vide: () => ["quitter_outil", "|", "proprietes_page", "verification_page", "|", "coller", "tout_selectionner", "|", INSERER, "decaler_textes", "|",
                    "zoom_ajuster", "zoom_avant", "zoom_arriere", "|", "page_precedente", "page_suivante"],
  // Arborescence des pages et onglets des pages ouvertes
  page: () => ["ouvrir_page", "ouvrir_page_onglet", "|", "renommer_page", "proprietes_page", "|", "nouvelle_page_avant",
               "nouvelle_page_apres", "|", "couper_pages", "copier_pages", "coller_pages", "|", "numeroter_pages", "decaler_textes", "|",
               { cle: "a_exporter", sous: ["exporter_pdf_page", "exporter_pdf_structure", "exporter_dxf_page"] }, "|", "supprimer_page_objet"],
  // Niveau de structure de l'arborescence des pages
  structure_pages: () => ["coller_pages", "numeroter_pages", "|", "exporter_pdf_structure"],
  onglet: () => ["ouvrir_page", "|", "fermer_onglet", "fermer_autres_onglets", "|", "deplacer_onglet_gauche", "deplacer_onglet_droite", "|",
                 "renommer_page", "proprietes_page"],
  // Navigateurs
  appareil: () => ["ouvrir_bornier", "ouvrir_cable_appareil", "ouvrir_fiche", "ouvrir_automate", "modifier_appareil", "renommer_repere", "|",
                   { cle: "a_aller_au_symbole", sous: (o) => entreesAllerA(o) }, "|", "placer_page", "placer_implantation",
                   "nouvelle_fonction", "ajouter_bornes", "ajouter_broches", "ajouter_points", "|", "changer_article", "selection_appareils",
                   "numeroter_selection", "|", "supprimer_appareil"],
  appareils: () => ["edition_masse_objets", "numeroter_selection", "echanger_reperes", "|", "supprimer_appareil"],
  fonction: () => ["placer_fonction", "placer_boite_noire", "|", ALLER_A, "|", "representation_externe", "representation_graphique", "|", "supprimer_borne"],
  implantation_nav: () => ["choisir_implantation", "dimensions_pose", "simultaneite_appareil", "|", ALLER_A, "voir_schema", "|", "vue_3d"],
  cable: () => ["ouvrir_cable", "modifier_appareil", "|", ALLER_A, "|", "affecter_cable", "changer_article_cable", "reglages_cable", "|",
                "supprimer_appareil"],
  cables: () => ["edition_masse_objets", "|", "supprimer_appareil"],
  fiche: () => ["ouvrir_fiche", "modifier_appareil", "|", ALLER_A, "|", "ajouter_broches", "|", "supprimer_appareil"],
  port_bus: () => ["modifier_port_bus", "ouvrir_automate", "|", "relier_ports", "delier_ports"],
  point_automate: () => ["modifier_point_automate", "ouvrir_automate", "|", "mnemoniques_auto_points", "deplacer_es"],
  potentiel: () => ["potentiel_proprietes", "surligner_potentiel", "|", { cle: "a_aller_a", sous: (o) => entreesPagesPotentiel(o) }, "|",
                    "numeroter_liaisons"],
  borne: () => ["borne_principale", "borne_reserve", "borne_ouverte", "borne_pont", "|", "borne_monter", "borne_descendre", "|",
                "borne_permuter", "borne_accessoire", "|", "renumeroter_bornier", "proprietes_bornes", "|", "supprimer_borne"],
  // Accessoire alignable dans la rangée d'un bornier (éditeur de bornier)
  accessoire_bornier: () => ["accessoire_deplacer", "|", "accessoire_retirer"],
  insertion: () => ["aller_insertion", "actualiser_insertion", "|", "detacher_insertion"],
  // Écran d'accueil : un projet (vignette, liste)
  projet: () => ["ouvrir_projet_objet", "|", "renommer_projet_objet", "copier_projet", "exporter_projet_xml", "|", "supprimer_projet_objet"],
};
// --- barre d'outils (étape 3) : groupes d'actions du registre selon le type de page ---------------------------------
// Chaque bouton lit son action : libellé (`cle`, ou `court` pour un bouton à texte), touche, icône (`icone` → ICONES),
// état (grisé avec la raison, case cochée = outil actif). Les outils d'implantation ne viennent que sur une page
// d'implantation ; une page de rapport (générée) ne garde que la sélection et la vue ; une page de garde, le dessin libre.
// `{ groupe, ids }` : groupe séparé du suivant (`role="group"` nommé) ; `familles` : variantes d'un même outil rangées
// derrière un seul bouton à liste déroulante (comme les menus déroulants d'EPLAN), qui montre la variante utilisée en
// dernier ; `principale` : l'action à texte à droite, à contour comme les secondaires (seul l'outil actif est coloré) ;
// `secondaires` : à sa gauche.
const GROUPES_COMMUNS = [{ groupe: "g_fichiers", ids: ["nouvelle_page", "ouvrir_projet"] },
                         { groupe: "g_historique", ids: ["annuler", "retablir"] }];
const GROUPE_VUE = { groupe: "g_vue", ids: ["zoom_arriere", "zoom_avant", "zoom_ajuster"] };
const GROUPE_DESSIN = { groupe: "g_dessin", ids: ["outil_texte", "outil_ligne", "outil_rectangle", "outil_cercle", "outil_polyligne"] };
const BARRES_OUTILS = {
  schema: { groupes: [...GROUPES_COMMUNS, { groupe: "g_selection", ids: ["outil_selection"] },
    { groupe: "g_liaisons", ids: ["outil_angle", "outil_t", "outil_double", "outil_ligne_liaison", "outil_interruption",
                                  "outil_potentiel", "outil_definition_liaison"],
      familles: [{ cle: "fam_points_liaison", ids: ["outil_angle", "outil_t", "outil_double"] },
                 { cle: "fam_points_definition", ids: ["outil_potentiel", "outil_definition_liaison"] }] },
    { groupe: "g_appareils", ids: ["outil_cable", "outil_reprise", "outil_boite_noire", "outil_bord_macro", "outil_cadre_structure", "nouvel_appareil", "macro"] },
    GROUPE_DESSIN,
    { groupe: "g_relecture", ids: ["outil_commentaire", "outil_commentaire_rectangle", "outil_commentaire_polygone"] },
    { groupe: "g_effacer", ids: ["outil_supprimer"] }, GROUPE_VUE], principale: "exporter_pdf" },
  implantation: { groupes: [...GROUPES_COMMUNS, { groupe: "g_selection", ids: ["outil_selection"] },
    { groupe: "g_montage", ids: ["outil_armoire", "outil_plaque", "outil_porte", "outil_decoupe", "outil_zone_interdite"] },
    { groupe: "g_cablage", ids: ["outil_rail", "outil_goulotte", "outil_chemin", "outil_passage", "outil_plage", "outil_entree_cable"] },
    { groupe: "g_fils", ids: ["outil_trace", "traces_page", "router_fils"] },
    GROUPE_DESSIN, { groupe: "g_effacer", ids: ["outil_supprimer"] }, GROUPE_VUE],
    secondaires: ["usinages"], principale: "vue_3d" },
  garde: { groupes: [...GROUPES_COMMUNS, { groupe: "g_selection", ids: ["outil_selection"] }, GROUPE_DESSIN,
    { groupe: "g_effacer", ids: ["outil_supprimer"] }, GROUPE_VUE], principale: "exporter_pdf" },
  rapport: { groupes: [...GROUPES_COMMUNS, { groupe: "g_selection", ids: ["outil_selection"] }, GROUPE_VUE],
    secondaires: ["actualiser_rapports"], principale: "exporter_pdf" },
};

// Icônes de la barre d'outils, de la barre d'état et des panneaux : dessin maison au trait (grille de 24, trait de
// 1,75 arrondi, couleur du texte), affichées à 20 px dans des cibles de 32 px. Un point plein : `PLEIN`.
const PLEIN = 'fill="currentColor" stroke="none"';
const FEUILLE = '<path d="M14 3H6.5A1.5 1.5 0 0 0 5 4.5v15A1.5 1.5 0 0 0 6.5 21h11a1.5 1.5 0 0 0 1.5-1.5V8z"/><path d="M14 3v5h5"/>';
const ICONES = {
  nouvelle_page: `${FEUILLE}<path d="M12 11.5v6M9 14.5h6"/>`,
  nouveau_projet: '<path d="M3.5 18.5v-12A1.5 1.5 0 0 1 5 5h4l2 2h8a1.5 1.5 0 0 1 1.5 1.5v3"/><path d="M3.5 18.5A1.5 1.5 0 0 0 5 20h8"/><path d="M18 14v6M15 17h6"/>',
  ouvrir_projet: '<path d="M3.5 18.5v-12A1.5 1.5 0 0 1 5 5h4l2 2h7a1.5 1.5 0 0 1 1.5 1.5V10"/><path d="M3.5 18.5l2.6-6.9A1.5 1.5 0 0 1 7.5 10.6h12.6a1 1 0 0 1 .94 1.33L18.7 18.5a1.5 1.5 0 0 1-1.42 1H5a1.5 1.5 0 0 1-1.5-1z"/>',
  annuler: '<path d="M9 14L4 9l5-5"/><path d="M4 9h10.5a5.5 5.5 0 0 1 0 11H11"/>',
  retablir: '<path d="M15 14l5-5-5-5"/><path d="M20 9H9.5a5.5 5.5 0 0 0 0 11H13"/>',
  selection: '<path d="M6 3.5v14.6l3.8-3.5 2.7 6 2.4-1.1-2.7-5.9 5.2-.3z"/>',
  angle: `<path d="M7 3.5V17h13.5"/><circle cx="7" cy="17" r="2.1" ${PLEIN}/>`,
  t: `<path d="M3.5 8h17M12 8v12.5"/><circle cx="12" cy="8" r="2.1" ${PLEIN}/>`,
  double: `<path d="M3.5 12h17M12 3.5v17"/><circle cx="12" cy="12" r="2.1" ${PLEIN}/>`,
  ligne_liaison: '<path d="M5.6 18H10V6h8.4"/><circle cx="4" cy="18" r="1.6"/><circle cx="20" cy="6" r="1.6"/>',
  interruption: '<path d="M3 12h7.5"/><path d="M10.5 7.5l6 4.5-6 4.5z"/><path d="M20.5 6.5v11"/>',
  potentiel: '<path d="M3 18.5h18"/><path d="M8 18.5V5l8 3.2L8 11.4"/>',
  definition_liaison: '<path d="M3 12h4.5M16.5 12H21"/><path d="M12 7.5l4.5 4.5-4.5 4.5L7.5 12z"/>',
  cable: '<path d="M3 9h18M3 15h18"/><ellipse cx="12" cy="12" rx="3.2" ry="7.5"/>',
  reprise: `<path d="M9.5 5.5H19a1.5 1.5 0 0 1 1.5 1.5v10a1.5 1.5 0 0 1-1.5 1.5H9.5L3.5 12z"/><circle cx="9.5" cy="12" r="1.4" ${PLEIN}/>`,
  boite_noire: '<rect x="5" y="6.5" width="14" height="11" rx="1" stroke-dasharray="2.6 2.4"/><path d="M9 3v3.5M15 3v3.5M9 17.5V21M15 17.5V21"/>',
  bord_macro: '<rect x="3.5" y="4.5" width="17" height="15" rx="1" stroke-dasharray="4.5 2.2 .6 2.2"/><path d="M8.5 15V9l3.5 3.5L15.5 9v6"/>',
  nouvel_appareil: '<rect x="4.5" y="8" width="10" height="10" rx="1"/><path d="M9.5 3.5V8M9.5 18v2.5"/><path d="M18.5 3v6M15.5 6h6"/>',
  macro: '<rect x="3.5" y="8.5" width="11.5" height="11.5" rx="1.5"/><path d="M8.5 8.5V5.5A1.5 1.5 0 0 1 10 4h8.5A1.5 1.5 0 0 1 20 5.5V14a1.5 1.5 0 0 1-1.5 1.5H15"/>',
  texte: '<path d="M5 7V4.5h14V7M12 4.5v15M9 19.5h6"/>',
  ligne: '<path d="M6.1 17.9L17.9 6.1"/><circle cx="5" cy="19" r="1.6"/><circle cx="19" cy="5" r="1.6"/>',
  rectangle: '<rect x="4" y="6" width="16" height="12" rx="1"/>',
  cadre_structure: '<rect x="3.5" y="4.5" width="17" height="15" rx="1" stroke-dasharray="5 1.6 .6 1.6 .6 1.6"/><path d="M7 9.5h4M7 12h4M14.5 8v5M12 10.5h5"/>',
  cercle: '<circle cx="12" cy="12" r="7.5"/>',
  commentaire: `<path d="M4 5h16v10h-9l-4 4v-4H4z"/><path d="M8 9h8M8 12h5"/>`,
  polyligne: `<path d="M4 18l5-9.5 5 6L20 5.5"/><circle cx="4" cy="18" r="1.5" ${PLEIN}/><circle cx="9" cy="8.5" r="1.5" ${PLEIN}/><circle cx="14" cy="14.5" r="1.5" ${PLEIN}/><circle cx="20" cy="5.5" r="1.5" ${PLEIN}/>`,
  supprimer: '<path d="M4.5 7h15M9.5 7V4.5h5V7M6.5 7l.85 12.1A1.5 1.5 0 0 0 8.85 20.5h6.3a1.5 1.5 0 0 0 1.5-1.4L17.5 7M10 11v5.5M14 11v5.5"/>',
  zoom_avant: '<circle cx="10.5" cy="10.5" r="6.5"/><path d="M20 20l-4.9-4.9M7.5 10.5h6M10.5 7.5v6"/>',
  zoom_arriere: '<circle cx="10.5" cy="10.5" r="6.5"/><path d="M20 20l-4.9-4.9M7.5 10.5h6"/>',
  zoom_ajuster: '<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/><rect x="8.5" y="8.5" width="7" height="7" rx="1"/>',
  armoire: '<rect x="4.5" y="3" width="15" height="16" rx="1"/><path d="M12 3v16M10 10v2M14 10v2M6.5 19v2M17.5 19v2"/>',
  plaque: `<rect x="4" y="4" width="16" height="16" rx="1"/><circle cx="7.5" cy="7.5" r="1.1" ${PLEIN}/><circle cx="16.5" cy="7.5" r="1.1" ${PLEIN}/><circle cx="7.5" cy="16.5" r="1.1" ${PLEIN}/><circle cx="16.5" cy="16.5" r="1.1" ${PLEIN}/>`,
  porte: `<path d="M5 3.5h9v17H5z"/><path d="M14 3.5l5.5 2.3v12.4L14 20.5"/><circle cx="11.5" cy="12" r="1.1" ${PLEIN}/>`,
  decoupe: '<rect x="4" y="4" width="16" height="16" rx="1"/><circle cx="12" cy="12" r="4" stroke-dasharray="2.2 1.9"/>',
  zone_interdite: '<rect x="4" y="4" width="16" height="16" rx="1"/><path d="M4 11l7-7M4 18L18 4M10 20l10-10M17 20l3-3"/>',
  entree_cable: '<circle cx="12" cy="15" r="5.5"/><circle cx="12" cy="15" r="2"/><path d="M12 2.5V8M9.5 5.5L12 8l2.5-2.5"/>',
  passage: '<rect x="8" y="4.5" width="8" height="15" rx="1"/><path d="M3 12h17.5M18 9.5l2.5 2.5-2.5 2.5"/>',
  plage: '<rect x="3.5" y="5" width="17" height="14" rx="2" stroke-dasharray="3 2.4"/><path d="M7.5 10h9M7.5 14h6"/>',
  rail: '<path d="M3 9.5h3.5V7h11v2.5H21v5h-3.5V17h-11v-2.5H3z"/><path d="M9.5 12h1M13.5 12h1"/>',
  goulotte: '<path d="M3 7h18v10H3z"/><path d="M6.5 7v5M10 7v5M14 7v5M17.5 7v5"/>',
  chemin: '<path d="M6.5 17.5c0-5.5 3-5.5 5.5-5.5s5.5 0 5.5-5.5" stroke-dasharray="2.4 2.6"/><circle cx="6.5" cy="19" r="1.6"/><circle cx="17.5" cy="5" r="1.6"/>',
  trace: `<path d="M4 19c3-.5 3-8 7-8s3.2 6 6.5 6c2.2 0 2.5-6.5 3-11"/><circle cx="4" cy="19" r="1.6" ${PLEIN}/>`,
  traces_page: '<path d="M12 4l8.5 4.5L12 13 3.5 8.5z"/><path d="M3.5 12.5L12 17l8.5-4.5M3.5 16.5L12 21l8.5-4.5"/>',
  router_fils: '<circle cx="5.5" cy="5.5" r="2"/><circle cx="18.5" cy="18.5" r="2"/><path d="M7.5 5.5h6a3 3 0 0 1 0 6h-3a3 3 0 0 0 0 6h6"/>',
  vue_3d: '<path d="M12 3l8 4.5v9L12 21l-8-4.5v-9z"/><path d="M4 7.5l8 4.5 8-4.5M12 12v9"/>',
  usinages: '<circle cx="12" cy="12" r="7.5"/><circle cx="12" cy="12" r="2.5"/><path d="M12 2v4M12 18v4M2 12h4M18 12h4"/>',
  exporter_pdf: `${FEUILLE}<path d="M12 11v6.5M9.3 14.8l2.7 2.7 2.7-2.7"/>`,
  actualiser: '<path d="M19.5 11A7.5 7.5 0 0 0 6 6.5M4.5 13A7.5 7.5 0 0 0 18 17.5"/><path d="M5.5 3v4h4M18.5 21v-4h-4"/>',
  panneau_gauche: '<rect x="3.5" y="4.5" width="17" height="15" rx="1.5"/><path d="M9.5 4.5v15M6 8h1M6 11h1"/>',
  panneau_droit: '<rect x="3.5" y="4.5" width="17" height="15" rx="1.5"/><path d="M14.5 4.5v15M17 8h1M17 11h1"/>',
  fermer: '<path d="M6.5 6.5l11 11M17.5 6.5l-11 11"/>',
  accueil: '<path d="M4 10.5L12 4l8 6.5"/><path d="M6 9v9.5A1.5 1.5 0 0 0 7.5 20h9a1.5 1.5 0 0 0 1.5-1.5V9"/><path d="M10 20v-5.5h4V20"/>',
  modele: '<rect x="7.5" y="3.5" width="12" height="13" rx="1.5"/><path d="M4.5 7.5v11A1.5 1.5 0 0 0 6 20h9.5"/><path d="M11 8h5M11 11.5h5"/>',
  importer: `${FEUILLE}<path d="M12 17.5V11M9.3 13.7L12 11l2.7 2.7"/>`,
  chevron: '<path d="M9.5 6l6 6-6 6"/>',
  ecriture: '<path d="M4 20h4.2L19 9.2 14.8 5 4 15.8z"/><path d="M13 6.8l4.2 4.2"/>',
  lecture: '<path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z"/><circle cx="12" cy="12" r="3"/>',
  verrou: '<rect x="5" y="10.5" width="14" height="10" rx="1.5"/><path d="M8 10.5V7.5a4 4 0 0 1 8 0v3"/>',
  erreur: '<circle cx="12" cy="12" r="8.5"/><path d="M9 9l6 6M15 9l-6 6"/>',
  avertissement: '<path d="M10.3 4.3L2.9 17.5A2 2 0 0 0 4.6 20.5h14.8a2 2 0 0 0 1.7-3L13.7 4.3a2 2 0 0 0-3.4 0z"/><path d="M12 9.5v4M12 17h.01"/>',
  ok: '<circle cx="12" cy="12" r="8.5"/><path d="M8.3 12.3l2.5 2.5 5-5.3"/>',
  langue: '<circle cx="12" cy="12" r="8.5"/><path d="M3.5 12h17M12 3.5c2.4 2.4 3.5 5.3 3.5 8.5s-1.1 6.1-3.5 8.5c-2.4-2.4-3.5-5.3-3.5-8.5s1.1-6.1 3.5-8.5z"/>',
  curseur: '<path d="M12 3v5.5M12 15.5V21M3 12h5.5M15.5 12H21"/><circle cx="12" cy="12" r="1.2"/>',
  accrochage: `<circle cx="5.5" cy="5.5" r="1.3" ${PLEIN}/><circle cx="12" cy="5.5" r="1.3" ${PLEIN}/><circle cx="18.5" cy="5.5" r="1.3" ${PLEIN}/><circle cx="5.5" cy="12" r="1.3" ${PLEIN}/><circle cx="18.5" cy="12" r="1.3" ${PLEIN}/><circle cx="5.5" cy="18.5" r="1.3" ${PLEIN}/><circle cx="12" cy="18.5" r="1.3" ${PLEIN}/><circle cx="18.5" cy="18.5" r="1.3" ${PLEIN}/><circle cx="12" cy="12" r="3"/>`,
  page_schema: `${FEUILLE}<path d="M8.5 12.5h3v4.5h4"/>`,
  page_implantation: '<rect x="5" y="3" width="14" height="16" rx="1"/><path d="M7.5 7h9M7.5 11h9M7.5 15h9M7 19v2M17 19v2"/>',
  page_rapport: `${FEUILLE}<path d="M8.5 12h7M8.5 15h7M8.5 18h4"/>`,
  page_garde: `${FEUILLE}<path d="M8.5 15.5h7M8.5 18h4"/><rect x="8.5" y="9" width="4" height="3.5" rx=".5"/>`,
};

const NS = "http://www.w3.org/2000/svg";

const etat = {
  langue: lireMemo("tableau.langue") || "fr",
  ecriture: false, projets: [], projet: null, profil: null, schema: null, page: null, verrou_page: null,
  outil: "selection", fonction: null, rotation: 0, variante: "A", selection: null, glisse: null, zoom: 1, decalage: [20, 20],
  derniereCle: "", articleBorne: lireMemo("tableau.article_borne") || "", bornier: null, macros: [], macro: null,
  cable: null, debutCable: null, fiche: null, automate: null, implantation: null, aPlacer: null, vue3d: null, dessin: null,
  selNav: {}, ancreNav: {}, tracesPage: lireMemo("tableau.traces_page") === "1", degagements: lireMemo("tableau.degagements") !== "0",
};
const $ = (s) => document.querySelector(s);
const t = (cle, v = {}) => (T[etat.langue][cle] ?? T.fr[cle] ?? cle).replace(/\{(\w+)\}/g, (_, k) => v[k] ?? "");
/** Deux-points entre un objet et son texte, selon la typographie de la langue : « objet : texte » en français,
 *  « Objekt: Text », « object: text » en allemand et en anglais (pas d'espace avant). */
const dp = () => (etat.langue === "fr" ? " : " : ": ");

/** Horodatage ISO 8601 de l'API (avec fuseau) en heure locale, dans la langue de l'interface. */
function heureLocale(iso, jour = false) {
  if (!iso) return "";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  const locale = { de: "de-CH", en: "en-GB" }[etat.langue] || "fr-CH";
  return jour ? d.toLocaleDateString(locale) : d.toLocaleString(locale, { dateStyle: "short", timeStyle: "short" });
}

function lireMemo(cle) { try { return localStorage.getItem(cle); } catch { return null; } }
function ecrireMemo(cle, v) { try { localStorage.setItem(cle, v); } catch { /* stockage indisponible */ } }
/** Message d'un constat dans la langue de l'interface (`texte`, rendu par le serveur), à défaut le texte source. */
const texteConstat = (c) => c.texte ?? c.message;
/** Texte multilingue dans la langue de l'interface, puis le français, puis la première langue par ordre alphabétique
 *  (même règle que `dans_les_langues` du serveur ; le JSON de PostgreSQL arrive les clés triées, « de » avant « fr »). */
function texteLangue(v) {
  if (!v || typeof v !== "object") return v || "";
  return v[etat.langue] || v.fr || Object.keys(v).sort().map((k) => v[k]).find(Boolean) || "";
}
const tourner = (d, rotation) => DIRECTIONS[(DIRECTIONS.indexOf(d) + rotation / 90) % 4];

// Variantes de symbole A à H, comme EPLAN : A B C D tournées de 0, 90, 180, 270° (sens trigonométrique),
// E F G H les mêmes en miroir. L'éditeur ne manie que les lettres ; le serveur seul les traduit en rotation
// et miroir (tableau.schemas.geometrie.VARIANTES) et refuse une variante que le symbole n'admet pas.
const VARIANTES = ["A", "B", "C", "D", "E", "F", "G", "H"];
function varianteSuivante(v, admises, pas = 1) {
  const liste = VARIANTES.filter((x) => admises.includes(x));
  if (!liste.length) return "A";
  const i = liste.indexOf(v);
  return i < 0 ? liste[0] : liste[(i + pas + liste.length) % liste.length];
}
// R : quart de tour dans la même moitié (A→B→C→D, E→F→G→H) ; M : moitié miroir (A↔E, B↔F…).
function varianteTournee(v, admises) {
  const i = VARIANTES.indexOf(v), base = i < 4 ? 0 : 4;
  for (let k = 1; k <= 4; k++) {
    const w = VARIANTES[base + ((i - base + k) % 4)];
    if (admises.includes(w)) return w;
  }
  return v;
}
const varianteMiroir = (v) => VARIANTES[(VARIANTES.indexOf(v) + 4) % 8];

// Authentification (mode `mot_de_passe` du serveur) : le jeton de session est un cookie HttpOnly
// que le navigateur joint seul ; chaque requête porte l'en-tête X-Tableau, exigé par le serveur sur
// les écritures par cookie (protection CSRF). Une réponse 401 ouvre l'écran de connexion.
// X-Tableau-Client : identifiant de cet onglet, repris dans les événements du flux en direct (l'onglet
// auteur d'une modification ne se la signale pas).
const CLIENT = globalThis.crypto?.randomUUID?.() ?? String(Math.random()).slice(2);
const ENTETES = { "Content-Type": "application/json", "X-Tableau": "1", "X-Tableau-Client": CLIENT };

// Accept-Language : la langue de l'interface, dans laquelle le serveur rend les messages du contrôle (`texte` de
// chaque constat, comme EPLAN) ; `message` reste le texte source (clé d'un message traité).
/** Appel de l'API ; une écriture (hors verrous et connexion) est suivie dans la barre d'état (en cours, enregistrée,
 *  refusée). */
async function api(chemin, options = {}) {
  const methode = (options.method || "GET").toUpperCase();
  if (methode === "GET" || /\/verrou$|^\/(connexion|deconnexion)$/.test(chemin)) return appelApi(chemin, options);
  // Simulation (aperçu d'un import, d'un changement d'article, d'une numérotation) : rien n'est écrit ni annulable,
  // la barre d'état n'annonce pas « Enregistré ».
  if (estSimulation(chemin, options)) return appelApi(chemin, options);
  // Toute écriture de l'éditeur rejoint la pile d'annulation de l'utilisateur (sauf annuler et rétablir eux-mêmes) ;
  // le verbe et le geste en cours (`operation`) donnent son libellé et regroupent les écritures d'un même geste.
  if (!/\/(annuler|retablir)$/.test(chemin)) {
    options = { ...options, entetes: { "X-Tableau-Annulable": operation.cle || "1",
                                       ...(operation.groupe ? { "X-Tableau-Groupe": operation.groupe } : {}) } };
  }
  enregistrement.enCours++;
  afficherEnregistrement();
  try {
    const r = await appelApi(chemin, options);
    enregistrement.erreur = null;
    enregistrement.le = new Date();
    return r;
  } catch (e) {
    enregistrement.erreur = e.message;
    throw e;
  } finally {
    enregistrement.enCours--;
    afficherEnregistrement();
  }
}

function estSimulation(chemin, options = {}) {
  return /[?&]simuler=true(&|$)/.test(chemin) || (!options.type && options.body?.simuler === true);
}

async function appelApi(chemin, options = {}) {
  // `type` : le corps est un fichier envoyé tel quel (import DXF, fusion XML), de ce type de contenu.
  const r = await fetch(chemin, { credentials: "same-origin", ...options,
    headers: { ...ENTETES, "Accept-Language": etat.langue, ...(options.type ? { "Content-Type": options.type } : {}), ...(options.entetes || {}) },
    body: options.type ? options.body : options.body ? JSON.stringify(options.body) : undefined });
  // Vérification en ligne (comme l'Online-Prüfung d'EPLAN) : chaque écriture renvoie ses constats
  // dans l'en-tête X-Tableau-Constats, refus compris (422).
  const enLigne = r.headers.get("X-Tableau-Constats");
  if (enLigne !== null) {
    try { etat.en_ligne = { constats: JSON.parse(enLigne), refus: r.status === 422 }; } catch { /* en-tête illisible */ }
  }
  if (r.status === 401 && chemin !== "/connexion") {
    demanderConnexion();
    throw new Error(t("connexion"));
  }
  if (!r.ok) {
    let corps = {};
    try { corps = await r.json(); } catch { /* corps non JSON */ }
    const e = new Error(detailErreur(r, corps));
    e.statut = r.status;
    e.detenteur = corps?.detenteur ?? null;  // refus de verrou (409) : qui le tient, quoi, depuis quand
    e.cible = corps?.cible ?? null;  // nommée dans la langue de l'interface (catalogue du serveur)
    e.cible_feminin = !!corps?.cible_feminin;  // accord en français : « page … verrouillée »
    e.pris_le = corps?.pris_le ?? null;
    e.portee = corps?.portee ?? null;  // conflit de saisie : ce qu'on peut reprendre, et qui le tient
    e.cible_id = corps?.cible_id ?? null;
    e.utilisateur = corps?.utilisateur ?? null;
    e.existe = !!corps?.existe;  // écriture dans le profil : déjà dans le fichier, à confirmer (409)
    e.utilise = corps?.utilise ?? null;  // gestion des articles : projets qui emploient l'article, à confirmer (409)
    throw e;
  }
  return r.headers.get("content-type")?.includes("json") ? r.json() : r.text();
}

/** Texte d'une réponse en erreur : le `detail` JSON de l'API s'il y en a un ; sinon, pour une erreur du serveur
 *  (500 sans détail, « Internal Server Error »), un message traduit qui renvoie au journal du serveur plutôt que
 *  le texte brut du statut HTTP. */
function detailErreur(r, corps) {
  const detail = corps?.detail;
  if (typeof detail === "string" && detail.trim()) return detail;
  if (detail != null && typeof detail !== "string") return JSON.stringify(detail);
  if (r.status >= 500) return t("erreur_serveur", { s: r.status });
  return r.statusText || t("erreur_serveur", { s: r.status });
}

/** Écran de connexion : à la réussite, l'éditeur repart de zéro (projet et page gardés dans l'URL). Avec un
 *  fournisseur d'identité OpenID Connect configuré sur le serveur, un bouton y part (et revient ici). */
function demanderConnexion() {
  const d = $("#connexion");
  if (d.open) return;
  $("#connexion-erreur").textContent = "";
  d.showModal();
  $("#connexion-identifiant").focus();
  fetch("/connexion/methodes", { headers: ENTETES, credentials: "same-origin" }).then((r) => (r.ok ? r.json() : null))
    .then((m) => {
      const b = $("#connexion-oidc");
      b.hidden = !m?.oidc;
      if (m?.oidc) {
        b.dataset.nom = m.oidc.nom;
        b.textContent = t("se_connecter_avec", { n: m.oidc.nom });
      }
    }).catch(() => {});
}

function connexionOidc() {
  const retour = location.pathname + location.search + location.hash;
  location.href = `/connexion/oidc?retour=${encodeURIComponent(retour)}`;
}

async function seConnecter(ev) {
  ev.preventDefault();
  try {
    await api("/connexion", { method: "POST",
      body: { identifiant: $("#connexion-identifiant").value.trim(), mot_de_passe: $("#connexion-mdp").value } });
    $("#connexion-mdp").value = "";
    location.reload();
  } catch (e) {
    $("#connexion-mdp").value = "";
    $("#connexion-erreur").textContent = e.message;
  }
}

async function seDeconnecter() {
  if (etat.verrou_page) await api(`/pages/${etat.verrou_page}/verrou`, { method: "DELETE" }).catch(() => {});
  for (const hote of [...reservations.keys()]) await rendreReserve(hote);
  await api("/deconnexion", { method: "POST" }).catch(() => {});
  location.reload();
}

/** Mode et utilisateur de la requête (`GET /moi`) : nom de l'utilisateur connecté, déconnexion. */
function afficherMode() {
  const c = etat.config, moi = etat.moi;
  if (!c || !moi) return;
  const qui = moi.utilisateur?.nom || moi.acteur || "";
  // Pastille de la barre d'état : écriture (crayon), lecture seule (œil), page verrouillée par un autre (cadenas).
  const verrou = etat.ecriture && verrouAutre();
  const m = $("#mode");
  m.className = `etat-mode ${verrou ? "verrouillee" : etat.ecriture ? "ecriture" : "lecture"}`;
  m.innerHTML = icone(verrou ? "verrou" : etat.ecriture ? "ecriture" : "lecture", 14);
  const texte = document.createElement("span");
  texte.textContent = (etat.ecriture ? t("etat_ecriture") : t("etat_lecture")) + (qui ? `${dp()}${qui}` : "");
  m.append(texte);
  m.dataset.bulle = verrou ? t("page_verrouillee", { q: verrou.detenteur, h: heureLocale(verrou.pris_le) })
    : t(etat.ecriture ? "etat_ecriture_titre" : "etat_lecture_titre");
  m.tabIndex = 0;
  if (!$("#connexion-oidc").hidden) $("#connexion-oidc").textContent = t("se_connecter_avec", { n: $("#connexion-oidc").dataset.nom });
}

/** Bandeau de message. `texte` : le texte, ou une fonction qui l'écrit (`() => t("…")`) : le bandeau affiché se
 *  réécrit alors dans la nouvelle langue quand on en change (`retraduireMessage`). */
function message(texte, erreur = false) {
  if (erreur && $("#connexion").open) return;  // l'écran de connexion dit déjà ce qui manque
  const m = $("#message");
  message.source = typeof texte === "function" ? texte : null;
  m.textContent = message.source ? message.source() : texte;
  m.className = "visible" + (erreur ? " erreur" : "");
  clearTimeout(message.minuteur);
  message.minuteur = setTimeout(() => (m.className = ""), erreur ? 5000 : 1800);
}

/** Changement de langue : le message encore affiché se réécrit dans la nouvelle langue (s'il vient de `t`). */
function retraduireMessage() {
  const m = $("#message");
  if (message.source && m.classList.contains("visible")) m.textContent = message.source();
}

// --- fenêtre de saisie (remplace prompt, confirm et alert) ----------------------------------------------
// Un seul composant : un formulaire de plusieurs champs (texte, nombre, liste déroulante quand les valeurs sont
// connues, case à cocher), validé avant envoi (champ requis, motif, contrôle du formulaire entier), Entrée valide,
// Échap annule, le focus va au premier champ et revient où il était. Libellés traduits (FR, DE, EN) par l'appelant.

/** Ouvre la fenêtre de saisie. `champs` : [{ nom, libelle, type ("texte", "nombre", "liste", "case"), valeur,
 *  options ([{ valeur, libelle }], ou fonction des valeurs saisies pour une liste qui dépend d'un autre champ),
 *  requis, motif (RegExp), aide, suggestions (liste proposée sous un champ texte) }]. `valider(valeurs)` rend un
 *  message d'erreur ou rien. Résout avec les valeurs (textes rognés, booléens des cases), ou `null` si annulé. */
function saisir({ titre = "", texte = "", champs = [], ok = t("ok"), annuler = t("annuler"), valider = null, envoyer = null,
                 danger = false } = {}) {
  const d = $("#saisie");
  if (d.open) return Promise.resolve(null);  // une seule saisie à la fois
  const avant = document.activeElement;
  // Titre de la fenêtre sans les points de suspension du bouton qui l'ouvre (« Réglages… » → « Réglages -W1 »).
  $("#saisie-titre").textContent = titre.replace(/…/g, "");
  $("#saisie-texte").textContent = texte;
  $("#saisie-erreur").textContent = "";
  $("#saisie-ok").textContent = ok;
  $("#saisie-ok").classList?.toggle("danger", !!danger);  // suppression, retrait : bouton rouge (§ 8, bouton danger)
  $("#saisie-annuler").textContent = annuler;
  $("#saisie-annuler").hidden = annuler === null;
  const hote = $("#saisie-champs");
  hote.replaceChildren();
  const entrees = {};
  const valeurs = () => Object.fromEntries(champs.map((c) => [c.nom, c.type === "case" ? entrees[c.nom].checked
    : c.type === "ordre" ? [...entrees[c.nom].querySelectorAll("input:checked")].map((x) => x.value)
      : c.codes ? codeDeLibelle(c.codes, entrees[c.nom].value.trim()) : entrees[c.nom].value.trim()]));
  const remplir = (c) => {
    const s = entrees[c.nom], garde = s.value;
    const liste = typeof c.options === "function" ? c.options(valeurs()) : c.options || [];
    s.replaceChildren(...liste.map((o) => {
      const e = document.createElement("option");
      e.value = o.valeur;
      e.textContent = o.libelle ?? o.valeur;
      return e;
    }));
    if (liste.some((o) => String(o.valeur) === garde)) s.value = garde;
  };
  for (const c of champs) {
    const l = document.createElement(c.type === "ordre" ? "div" : "label");
    const span = document.createElement("span");
    span.textContent = (c.libelle || c.nom).replace(/\s*:\s*$/, "");
    let e;
    if (c.type === "ordre") {
      e = champOrdre(c);
      l.className = "ordre-champ";
    } else if (c.type === "liste") {
      e = document.createElement("select");
    } else {
      e = document.createElement("input");
      e.type = c.type === "case" ? "checkbox" : "text";
      if (c.type === "nombre") e.inputMode = "decimal";
      if (c.indication) e.placeholder = c.indication;
      if (c.suggestions?.length || c.codes?.length || c.articles) {
        const dl = document.createElement("datalist");
        dl.id = `saisie-liste-${c.nom}`;
        const garnir = (liste) => dl.replaceChildren(...liste.map((v) => Object.assign(document.createElement("option"),
          typeof v === "object" ? { value: v.valeur, textContent: v.libelle } : { value: v })));
        garnir(c.codes ? c.codes.map((o) => o.libelle) : c.suggestions || []);
        // Article : recherche dans la bibliothèque du profil au fil de la frappe (comme « + Appareil »).
        if (c.articles) e.addEventListener("input", () => rechercherArticles(e.value.trim(), garnir));
        e.setAttribute("list", dl.id);
        e.autocomplete = "off";
        l.append(dl);
      }
    }
    e.name = c.nom;
    entrees[c.nom] = e;
    if (c.type === "case") { l.className = "case"; l.append(e, span); } else l.append(span, e);
    hote.append(l);
    if (c.aide) {
      const a = document.createElement("p");
      a.className = "aide";
      a.textContent = c.aide;
      hote.append(a);
    }
  }
  for (const c of champs) {
    const e = entrees[c.nom];
    if (c.type === "ordre") continue;
    if (c.type === "liste") { remplir(c); if (c.valeur != null) e.value = String(c.valeur); }
    else if (c.type === "case") e.checked = !!c.valeur;
    else e.value = c.codes ? libelleDeCode(c.codes, c.valeur ?? "") : c.valeur ?? "";
    e.addEventListener("input", () => e.removeAttribute("aria-invalid"));
    e.addEventListener("change", () => { for (const x of champs) if (x !== c && typeof x.options === "function") remplir(x); });
  }
  const controler = () => {
    const v = valeurs();
    for (const c of champs) {
      const x = v[c.nom], e = entrees[c.nom];
      let faute = null;
      if (c.requis && c.type !== "case" && !x) faute = t("champ_requis", { c: (c.libelle || c.nom).replace(/\s*:\s*$/, "") });
      else if (x && c.type === "nombre" && !/^-?\d+([.,]\d+)?$/.test(x)) faute = t("nombre_attendu", { c: (c.libelle || c.nom).replace(/\s*:\s*$/, "") });
      else if (x && c.motif && !c.motif.test(x)) faute = t("valeur_invalide", { c: (c.libelle || c.nom).replace(/\s*:\s*$/, ""), v: x });
      if (faute) { e.setAttribute("aria-invalid", "true"); e.focus(); return faute; }
    }
    return valider?.(v) || null;
  };
  // La promesse se résout dès la validation (Entrée, OK) ou l'annulation (Annuler, Échap), sans attendre l'événement
  // `close` : un navigateur dont la vue n'est pas rendue (volet masqué) ne le délivre pas toujours, et les écritures
  // partaient alors plus tard d'un coup. `fini` empêche une double soumission (Entrée répétée, double clic sur OK).
  return new Promise((resoudre) => {
    let fini = false;
    const terminer = (resultat) => {
      if (fini) return;
      fini = true;
      $("#saisie-formulaire").onsubmit = (ev) => ev.preventDefault();
      $("#saisie-annuler").onclick = null;
      d.oncancel = null;
      d.onclose = null;
      if (d.open) d.close();
      if (avant?.isConnected) avant.focus?.();
      resoudre(resultat);
    };
    let envoi = false;
    $("#saisie-formulaire").onsubmit = async (ev) => {
      ev.preventDefault();
      if (fini || envoi) return;
      const faute = controler();
      if (faute) { $("#saisie-erreur").textContent = faute; return; }
      if (!envoyer) { terminer(valeurs()); return; }
      // `envoyer` (facultatif) : la saisie part au serveur avant de fermer la fenêtre ; un refus (texte rendu) s'affiche
      // dans la fenêtre, restée ouverte avec ce qui a été saisi, au lieu de la fermer et de tout faire refaire.
      envoi = true;
      $("#saisie-ok").disabled = true;
      try {
        const refus = await envoyer(valeurs());
        if (refus) { $("#saisie-erreur").textContent = refus; return; }
        terminer(valeurs());
      } finally {
        envoi = false;
        $("#saisie-ok").disabled = false;
      }
    };
    $("#saisie-annuler").onclick = () => terminer(null);
    // Entrée valide aussi depuis une liste déroulante ou une case (le navigateur ne le fait que dans un champ texte).
    $("#saisie-formulaire").onkeydown = (ev) => {
      if (ev.key === "Enter" && ["SELECT", "INPUT"].includes(ev.target.tagName) && ev.target.type !== "text") {
        ev.preventDefault();
        $("#saisie-formulaire").requestSubmit();
      }
    };
    d.oncancel = (ev) => { ev.preventDefault(); terminer(null); };  // Échap
    // Fermée autrement (par le navigateur). L'événement `close` d'une saisie précédente peut n'arriver qu'après
    // l'ouverture de celle-ci (volet masqué, saisies enchaînées) : la fenêtre est alors ouverte, il ne la ferme pas.
    d.onclose = () => { if (!d.open) terminer(null); };
    d.showModal();
    const premier = champs.length ? entrees[champs[0].nom] : $("#saisie-ok");
    premier.focus();
    premier.select?.();
  });
}

/** Liste ordonnée à cocher d'une saisie (`type: "ordre"`, `options` : { valeur, libelle, coche }) : chaque ligne a sa
 *  case et ses boutons ↑ ↓ ; Alt+↑ / Alt+↓ sur une case la déplace aussi. La valeur : les cochées, dans l'ordre. */
function champOrdre(c) {
  const g = document.createElement("div");
  g.className = "ordre";
  g.setAttribute("role", "group");
  g.setAttribute("aria-label", c.libelle || c.nom);
  const deplacer = (ligne, sens) => {
    const autre = sens < 0 ? ligne.previousElementSibling : ligne.nextElementSibling;
    if (!autre) return;
    if (sens < 0) g.insertBefore(ligne, autre); else g.insertBefore(autre, ligne);
    ligne.querySelector("input").focus();
  };
  for (const o of c.options || []) {
    const ligne = document.createElement("div");
    ligne.className = "ordre-ligne";
    const l = document.createElement("label");
    l.className = "case";
    const x = document.createElement("input");
    x.type = "checkbox";
    x.value = o.valeur;
    x.checked = !!o.coche;
    x.addEventListener("keydown", (ev) => {
      if (ev.altKey && (ev.key === "ArrowUp" || ev.key === "ArrowDown")) { ev.preventDefault(); deplacer(ligne, ev.key === "ArrowUp" ? -1 : 1); }
    });
    const span = document.createElement("span");
    span.textContent = o.libelle ?? o.valeur;
    l.append(x, span);
    const boutons = [["monter", -1, "↑"], ["descendre", 1, "↓"]].map(([cle, sens, signe]) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "pas";
      b.textContent = signe;
      b.title = t(cle);
      b.setAttribute("aria-label", `${t(cle)}${dp()}${o.libelle ?? o.valeur}`);
      b.onclick = () => deplacer(ligne, sens);
      return b;
    });
    ligne.append(l, ...boutons);
    g.append(ligne);
  }
  return g;
}

// --- rechercher et remplacer dans le projet (« Suchen », « Ersetzen » d'EPLAN) ------------------------------------
// GET /projets/{id}/rechercher : repères, textes de fonction, propriétés, adresses automate, textes libres, numéros de
// liaison, potentiels, pages, révisions ; la liste (onglet Résultats, « Suchergebnisse ») mène à chaque objet sur sa page.
// POST /projets/{id}/remplacer : dans les résultats cochés ou dans tous, une seule opération (Ctrl+Z) ; refus listés.

const CATEGORIES_RECHERCHE = ["repere", "libelle", "proprietes", "automate", "texte", "liaison", "potentiel", "page", "revision"];
const resultats = { liste: [], choisis: new Set(), options: null, tronquee: false, refuses: [] };

function ouvrirResultats() {
  montrerOnglet("resultats", "#re-terme");
  const champ = $("#re-terme");
  const choisi = String(window.getSelection?.() || "").trim();
  if (choisi && choisi.length <= 80 && !choisi.includes("\n")) champ.value = choisi;
  champ.select();
}

function optionsRecherche() {
  const categories = CATEGORIES_RECHERCHE.filter((c) => $(`#re-cat-${c}`)?.checked);
  return { terme: $("#re-terme").value.trim(), casse: $("#re-casse").checked, mot_entier: $("#re-mot").checked,
           categories: categories.length === CATEGORIES_RECHERCHE.length || !categories.length ? null : categories,
           pages: $("#re-page").checked && etat.page ? [etat.page] : null };
}

async function chercherDansProjet(options = optionsRecherche(), refuses = [], relance = false) {
  if (!etat.projet || !options.terme) return;
  const q = new URLSearchParams({ terme: options.terme, casse: String(!!options.casse), mot_entier: String(!!options.mot_entier) });
  if (options.categories) q.set("categories", options.categories.join(","));
  for (const p of options.pages || []) q.append("page", p);
  try {
    const r = await api(`/projets/${etat.projet}/rechercher?${q}`);
    // Relance : les résultats cochés qui restent le restent.
    const choisis = new Set(relance ? r.resultats.filter((x) => x.modifiable && resultats.choisis.has(x.id)).map((x) => x.id) : []);
    Object.assign(resultats, { liste: r.resultats, tronquee: r.tronquee, options, choisis, refuses });
  } catch (e) { if (!relance) message(e.message, true); return; }
  afficherResultats();
}

/** Relance la recherche active de l'onglet Résultats après un changement du projet (annuler, rétablir, modification ou
 *  verrou reçus en direct) : la liste suit le projet au lieu de montrer l'état d'avant. Sans prendre le focus : s'il
 *  était dans la liste, il revient au même rang ; ailleurs, il n'est pas touché. Regroupé pour une rafale d'événements. */
function relancerRecherche() {
  if (!resultats.options?.terme || !etat.projet) return;
  clearTimeout(relancerRecherche.minuteur);
  relancerRecherche.minuteur = setTimeout(async () => {
    const ul = $("#re-liste");
    const cibles = () => [...(ul?.querySelectorAll("input, button") || [])];
    const rang = cibles().indexOf(document.activeElement);
    await chercherDansProjet(resultats.options, [], true);
    if (rang >= 0 && !ul.contains(document.activeElement)) {
      const liste = cibles();
      liste[Math.min(rang, liste.length - 1)]?.focus({ preventScroll: true });
    }
  }, 150);
}

/** « Texte (fr) », « Propriété (tension) », « Repère ». */
function libelleChampResultat(champ) {
  const [nom, ...reste] = champ.split(".");
  const suite = reste.join(".");
  return T.fr[`rch_${nom}`] ? `${t(`rch_${nom}`)}${suite ? ` (${suite})` : ""}` : champ;
}

function afficherResultats() {
  const ul = $("#re-liste");
  if (!ul) return;
  ul.replaceChildren();
  ul.setAttribute("aria-label", t("titre_resultats"));
  for (const r of resultats.liste) {
    const li = document.createElement("li");
    li.className = r.modifiable ? "resultat" : "resultat non-modifiable";
    const c = document.createElement("input");
    c.type = "checkbox";
    c.checked = resultats.choisis.has(r.id);
    c.disabled = !r.modifiable;
    c.setAttribute("aria-label", `${t("resultat_choisir")}${dp()}${r.nom} ${r.valeur}`);
    c.onchange = () => { if (c.checked) resultats.choisis.add(r.id); else resultats.choisis.delete(r.id); bilanResultats(); };
    const b = document.createElement("button");
    b.type = "button";
    b.className = "aller-resultat";
    b.title = r.modifiable ? t("resultat_aller") : t("resultat_non_modifiable", { r: r.raison || "" });
    for (const [classe, texte] of [["r-nom", r.nom], ["r-champ", libelleChampResultat(r.champ)], ["r-valeur", r.valeur],
                                   ["r-page", r.nom_page && r.nom_page !== r.nom ? r.nom_page : ""]]) {
      const x = document.createElement("span");
      x.className = classe;
      x.textContent = texte;
      if (texte) b.append(x);
    }
    b.onclick = () => allerResultat(r).catch((e) => message(e.message, true));
    li.append(c, b);
    ul.append(li);
  }
  const refus = $("#re-refuses");
  refus.replaceChildren(...resultats.refuses.map((r) => {
    const li = document.createElement("li");
    li.textContent = `${r.nom} · ${libelleChampResultat(r.champ)} — ${t("remplacer_refuse", { r: r.raison })}`;
    return li;
  }));
  refus.hidden = !resultats.refuses.length;
  bilanResultats();
}

function bilanResultats() {
  const n = resultats.liste.length;
  $("#re-bilan").textContent = !resultats.options ? "" : !n ? t("recherche_aucun")
    : [t(resultats.tronquee ? "recherche_tronquee" : "recherche_bilan", { n }),
       resultats.choisis.size ? t("recherche_choisis", { n: resultats.choisis.size }) : ""].filter(Boolean).join(" · ");
}

/** Saut à l'objet d'un résultat : sa page, l'objet sélectionné (comme la liste des résultats d'EPLAN). */
async function allerResultat(r) {
  if (r.page && r.cible) return allerRepresentation({ page: r.page, id: r.cible, type: r.cible_type });
  if (r.page) { if (r.page !== etat.page) await choisirPage(r.page); return; }
  if (r.type === "revision") return executer("revisions");
  if (r.type === "projet") return executer("proprietes_projet");
  message(() => t("non_place"));
}

async function remplacerDansProjet() {
  const o = resultats.options || optionsRecherche();
  const n = resultats.choisis.size;
  const v = await saisir({ titre: t("a_remplacer_projet"), texte: t("recherche_jokers"), champs: [
    { nom: "terme", libelle: t("recherche_terme"), requis: true, valeur: o.terme || $("#re-terme").value.trim() },
    { nom: "par", libelle: t("remplacer_par"), valeur: "" },
    { nom: "portee", libelle: t("remplacer_portee"), type: "liste", valeur: n ? "choisis" : "tous",
      options: [...(n ? [{ valeur: "choisis", libelle: t("remplacer_choisis", { n }) }] : []), { valeur: "tous", libelle: t("remplacer_tous") }] },
    { nom: "casse", libelle: t("recherche_casse"), type: "case", valeur: !!o.casse },
    { nom: "mot_entier", libelle: t("recherche_mot_entier"), type: "case", valeur: !!o.mot_entier }] });
  if (v === null) return;
  const options = { ...o, terme: v.terme, casse: v.casse, mot_entier: v.mot_entier };
  const corps = { terme: v.terme, remplacement: v.par, casse: v.casse, mot_entier: v.mot_entier, categories: o.categories,
                  pages: o.pages, ...(v.portee === "choisis" ? { resultats: [...resultats.choisis] } : {}) };
  const r = await enOperation("remplacer", () => ecrire(`/projets/${etat.projet}/remplacer`, "POST", corps));
  if (!r) return;
  message(() => t("remplacer_bilan", { n: r.remplaces.length, r: r.refuses.length }), r.refuses.length > 0);
  montrerOnglet("resultats");
  $("#re-terme").value = v.terme;
  $("#re-casse").checked = v.casse;
  $("#re-mot").checked = v.mot_entier;
  await chercherDansProjet(options, r.refuses);  // ce qui reste : les refusés, ou ce que le remplacement contient encore
}

let rechercheSaisie = 0;
async function rechercherArticles(q, garnir) {
  const n = ++rechercheSaisie;
  if (q.length < 2 || !etat.profil) return;
  try {
    const liste = await api(`/profils/${etat.profil}/articles?q=${encodeURIComponent(q)}&limite=30`);
    if (n === rechercheSaisie) garnir(liste.map((a) => ({ valeur: a.cle, libelle: texteLangue(a.designation) })));
  } catch { /* recherche indisponible : saisie libre */ }
}

/** Désignations de points libres d'une boîte noire (séparées par des virgules) ; `null` si annulé. */
async function demanderDesignations() {
  const v = await saisir({ titre: t("boite_noire"), champs: [{ nom: "d", libelle: t("designations_libres"), aide: "1, 2, 3, 4" }] });
  return v === null ? null : v.d.split(",").map((d) => d.trim()).filter(Boolean);
}

/** Une seule valeur (comme l'ancien `prompt`) : la valeur rognée, `null` si annulé ou vide. */
async function demander(cle, defaut = "", autres = {}) {
  const v = await saisir({ titre: autres.titre || "", champs: [{ nom: "v", libelle: t(cle), valeur: defaut, ...autres.champ }] });
  return v === null ? null : v.v || null;
}

/** Oui / non (comme l'ancien `confirm`) : vrai si l'utilisateur valide. */
async function confirmer(texte, ok = t("ok")) {
  const danger = [t("supprimer"), t("detacher"), t("admin_retirer")].includes(ok);
  return (await saisir({ texte, ok, danger })) !== null;
}

/** Choix entre plusieurs façons de faire (« tout » ou « manquants ») : la valeur choisie, `null` si annulé. */
async function choisirMode(titre, options, defaut) {
  const v = await saisir({ titre, champs: [{ nom: "mode", libelle: t("mode_numerotation"), type: "liste", options, valeur: defaut }] });
  return v?.mode ?? null;
}

const options_ = (liste) => liste.map((x) => (typeof x === "object" ? x : { valeur: x, libelle: x }));
const RE_TAILLE = /^([\d.,]+)\s*[x×*]\s*([\d.,]+)$/;
const RE_DECOUPE = /^(?:Ø\s*)?([\d.,]+)(?:\s*[x×*]\s*([\d.,]+))?$/;

/** Sommets d'un contour libre `x,y; x,y; …` (ou `x y; …`, virgule décimale) → [[x, y], …], sinon null. */
function lirePoints(texte) {
  const sommets = String(texte || "").split(/[;\n]/).map((s) => s.trim()).filter(Boolean).map((s) => {
    const p = s.split(/\s+/).length > 1 ? s.split(/\s+/) : s.split(",");
    return p.length === 2 ? p.map((x) => nombre(x)) : null;
  });
  return sommets.length >= 3 && sommets.every((p) => p && p.every((x) => Number.isFinite(x))) ? sommets : null;
}
const textePoints = (points) => (points || []).map(([x, y]) => `${x},${y}`).join("; ");

/** Forme et taille d'une découpe (dialogue de saisie) : `22 × 22`, `Ø 22,5` / `22,5` pour une découpe ronde, ou les
 * sommets d'un contour libre (`0,0; 60,0; 30,40`). */
async function saisirDecoupe(forme, taille, points = "") {
  const v = await saisir({ titre: t("decoupe"), champs: [
    { nom: "forme", libelle: t("forme_decoupe"), type: "liste", valeur: forme,
      options: ["rectangulaire", "ronde", "contour"].map((x) => ({ valeur: x, libelle: t(`forme_${x}`) })) },
    { nom: "taille", libelle: t("taille_decoupe_ronde"), motif: RE_DECOUPE, valeur: taille },
    { nom: "points", libelle: t("points_contour"), valeur: points }],
    valider: (x) => (x.forme === "contour" ? (lirePoints(x.points) ? null : t("points_contour"))
      : (x.taille && RE_DECOUPE.test(x.taille.trim()) ? null : t("taille_decoupe_ronde"))) });
  if (v === null) return null;
  if (v.forme === "contour") {
    const pts = lirePoints(v.points);
    return pts ? { forme: "contour", points: pts, texte: taille, textePoints: v.points.trim() } : null;
  }
  const m = v.taille.trim().match(RE_DECOUPE);
  if (!m) return null;
  const l = nombre(m[1]), h = m[2] ? nombre(m[2]) : l;
  if (!(l > 0 && h > 0)) return null;
  return { forme: v.forme, largeur: l, hauteur: v.forme === "ronde" ? l : h, texte: v.taille.trim() };
}
/** « 600 × 800 » → [600, 800] (virgule décimale admise), sinon null. */
function lireTaille(v) {
  const m = v?.match(RE_TAILLE);
  return m ? [+m[1].replace(",", "."), +m[2].replace(",", ".")] : null;
}
const nombre = (v) => +String(v).replace(",", ".");
/** Nombre écrit pour une saisie, dans la langue de l'interface : virgule décimale en français et en allemand (« 4,5 »),
 *  point en anglais, comme EPLAN suit les réglages régionaux. */
const nombreSaisi = (v) => (v === "" || v === null || v === undefined ? "" : etat.langue === "en" ? String(v) : String(v).replace(".", ","));
/** Texte du serveur portant des nombres (« Ø 5.5 », « 92 × 92 R2.5 ») : virgule décimale en français et en allemand. */
const texteNombres = (s) => (s == null ? "" : etat.langue === "en" ? String(s) : String(s).replace(/(\d)\.(\d)/g, "$1,$2"));

/** Remarque d'un usinage du plan de perçage : exception de perçage de la machine choisie (usinage remplacé, ou fait
 *  par un sous-programme de la machine), découpe de remplacement d'un profilé déplacée hors d'une zone interdite. */
function remarqueUsinage(x) {
  const r = x.remplace;
  // Découpe d'un passage de câblage (Verdrahtungsdurchbruch) : dite comme telle, la colonne « Pour » ne nomme que PC1.
  const passage = x.passage ? t("usinage_passage") : "";
  if (!r) return passage;
  const zone = (z) => t("usinage_ersatz", { z: z.zone, x: nombreSaisi(z.x), y: nombreSaisi(z.y) });
  if (r.motif === "zone") return [passage, zone(r)].filter(Boolean).join(" · ");
  const avant = `${t(`type_${r.type}`)} ${texteNombres(r.cote)}`;
  return [passage, x.programme ? t("usinage_programme", { m: r.machine, p: x.programme, u: avant })
    : t("usinage_exception", { m: r.machine, u: avant }), r.avant?.motif === "zone" ? zone(r.avant) : null].filter(Boolean).join(" · ");
}
/** Hauteur par défaut d'un texte (3,5 mm) ou d'une note (2,2 mm), celle du rendu. */
const TAILLE_TEXTE_DEFAUT = { texte: 3.5, note: 2.2 };
/** Champs « Format » d'un texte ou d'une note (onglet « Format » d'EPLAN) : hauteur, angle, alignement. */
function champsFormatTexte(type, taille = "", angle = "", alignement = "") {
  return [{ nom: "taille", libelle: t("taille_texte"), type: "nombre", valeur: nombreSaisi(taille || TAILLE_TEXTE_DEFAUT[type] || 3.5),
            suggestions: ["2.5", "3.5", "5", "7"].map(nombreSaisi) },
          { nom: "angle", libelle: t("angle_texte"), type: "nombre", valeur: nombreSaisi(angle || 0),
            suggestions: ["0", "90", "180", "270"] },
          { nom: "alignement", libelle: t("alignement_texte"), type: "liste", valeur: alignement || "gauche",
            options: ["gauche", "centre", "droite"].map((a) => ({ valeur: a, libelle: t(`alignement_${a}`) })) }];
}
/** Corps de la requête du format saisi : la hauteur par défaut et l'angle nul restent vides (rendu par défaut). */
function corpsFormatTexte(type, v) {
  const taille = v.taille ? nombre(v.taille) : null, angle = v.angle ? nombre(v.angle) : null;
  return { taille_texte: taille && taille !== (TAILLE_TEXTE_DEFAUT[type] || 3.5) ? taille : null, angle: angle || null,
           alignement: v.alignement && v.alignement !== "gauche" ? v.alignement : null };
}

/** Verrou d'un autre utilisateur sur le projet ou sur la page affichée (modèle §9) : le **contenu de la page**
 *  passe en lecture seule (outils de pose, suppression de la page) et le détenteur est nommé, comme EPLAN ouvre
 *  en lecture ce qu'un autre a verrouillé. Le reste (révisions, messages, numérotation, navigateurs, autres pages)
 *  ne suit que les droits et les verrous que le serveur applique : son refus (409, détenteur nommé) fait foi. */
function verrouAutre() {
  const vp = etat.schema?.verrou_projet;
  if (vp && !vp.a_moi) return vp;
  const p = pageCourante();
  return p?.verrou && !p.verrou.a_moi ? p.verrou : null;
}

/** Prend le verrou de la page ouverte (et rend celui de la précédente). */
async function prendreVerrou(id) {
  if (!etat.ecriture || !id || etat.verrou_page === id) return;
  if (etat.page_hors_droits === id) { document.body.classList.add("verrouillee"); await rendreVerrou(); return; }
  try {
    await api(`/pages/${id}/verrou`, { method: "POST", body: {} });
    if (etat.verrou_page) await api(`/pages/${etat.verrou_page}/verrou`, { method: "DELETE" }).catch(() => {});
    etat.verrou_page = id;
  } catch (e) {
    if (e.statut === 403) {
      // Droit d'écrire limité à d'autres structures du projet (=A1 seulement…) : la page s'ouvre en lecture seule,
      // le refus du serveur dit pourquoi.
      etat.page_hors_droits = id;
      document.body.classList.add("verrouillee");
      if (etat.outil !== "selection") choisirOutil("selection");
    }
    message(e.message, true);
    await rendreVerrou();  // page prise entre-temps par un autre : la page quittée ne reste pas verrouillée
  }
}

/** Rend le verrou de la page quittée quand la page ouverte n'en prend pas (verrouillée par un autre, rapport) :
 *  sinon la page quittée resterait fermée aux autres jusqu'à l'expiration du verrou. */
async function rendreVerrou() {
  const id = etat.verrou_page;
  if (!id) return;
  etat.verrou_page = null;
  await api(`/pages/${id}/verrou`, { method: "DELETE" }).catch(() => {});
}

/** Écriture du contenu de la page affichée permise ici (mode écriture, page non verrouillée par un autre). */
function ecriturePage() { return etat.ecriture && !verrouAutre() && etat.page_hors_droits !== etat.page; }

async function ecrire(chemin, methode, corps) {
  if (!etat.ecriture) { message(() => t("lecture_refusee"), true); return null; }
  let r;
  try {
    r = await api(chemin, { method: methode, body: corps });
  } catch (e) {
    message(texteRefus(e), true);
    afficherEnLigne();
    if (e.statut === 409 && e.detenteur) {
      // Conflit de saisie : dialogue nommant qui travaille sur ces données ; reprise du verrou sous droit.
      if (await resoudreConflit(e)) return ecrire(chemin, methode, corps);
    }
    if (e.statut === 409) actualiser();  // le verrou vient d'apparaître : la page passe en lecture seule
    return null;
  }
  // L'écriture a réussi : un rechargement en échec ne la fait pas passer pour refusée (l'utilisateur la referait) ;
  // il est signalé, et la prochaine actualisation rattrape l'affichage (revue du 21/11 b, n° 27).
  try {
    await recharger();
  } catch (e) {
    message(e.message, true);
    actualiser();
  }
  return r;
}

/** Refus du serveur tel quel : droit (403), verrou d'un autre (409, détenteur nommé), saisie refusée (422). */
function texteRefus(e) {
  return e.statut === 409 && e.detenteur
    ? () => t(e.cible_feminin ? "refus_verrou_f" : "refus_verrou", { c: e.cible || "", q: e.detenteur, h: heureLocale(e.pris_le) })
    : e.message;
}

/** Droit de reprendre le verrou d'un autre (`verrou.forcer`) ; sans gestion des droits, tout acteur l'a. */
function peutForcer() {
  const c = etat.config || {};
  return !c.gestion_droits || !!c.droits?.includes("verrou.forcer");
}

/** Dialogue de conflit multi-utilisateur, comme le « Mehrbenutzer-Konflikt » d'EPLAN : qui tient les données
 *  (identifiant, nom, courriel), quoi et depuis quand. « Fermer » laisse la page en lecture seule (la saisie est
 *  abandonnée) ; « Reprendre et enregistrer », sous le droit `verrou.forcer`, reprend le verrou puis rejoue la
 *  saisie refusée. Résout à vrai si la saisie doit être rejouée. */
function resoudreConflit(e) {
  const d = $("#conflit");
  if (d.open) return Promise.resolve(false);
  const u = e.utilisateur || {};
  const forcer = peutForcer() && e.portee && e.cible_id;
  $("#conflit-texte").textContent = `${t("conflit_texte", { c: e.cible || "" })} ${t(forcer ? "conflit_texte_droit" : "conflit_texte_lecture")}`;
  const ligne = document.createElement("tr");
  for (const v of [u.identifiant || e.detenteur, u.nom || "", u.courriel || "", e.cible || "", heureLocale(e.pris_le)]) {
    const td = document.createElement("td");
    td.textContent = v;
    ligne.append(td);
  }
  $("#conflit tbody").replaceChildren(ligne);
  $("#conflit-erreur").textContent = "";
  $("#conflit-reprendre").hidden = !forcer;
  d.showModal();
  return new Promise((fin) => {
    const terminer = (rejouer) => { d.close(); fin(rejouer); };
    $("#conflit-fermer").onclick = () => terminer(false);
    d.oncancel = () => fin(false);
    $("#conflit-reprendre").onclick = async () => {
      try {
        await api(`/${e.portee}s/${e.cible_id}/verrou`, { method: "POST", body: { forcer: true } });
        if (e.portee === "page") etat.verrou_page = e.cible_id;
        terminer(true);
        actualiser();  // la page n'est plus en lecture seule : bandeau, outils et aide suivent le verrou repris
      } catch (x) { $("#conflit-erreur").textContent = x.message; }
    };
  });
}

/** Bandeau de la vérification en ligne : les constats de la dernière saisie (une erreur l'a refusée,
 *  un avertissement l'a laissée passer), et une marque sur l'appareil fautif, dans la liste et sur la
 *  page. Mis à jour à chaque écriture, sans attendre le contrôle du projet. */
function afficherEnLigne() {
  const bandeau = $("#en-ligne");
  const { constats = [], refus = false } = etat.en_ligne || {};
  bandeau.innerHTML = "";
  bandeau.hidden = !constats.length;
  if (constats.length) {
    const titre = document.createElement("strong");
    titre.textContent = t("en_ligne") + (refus ? ` — ${t("en_ligne_refus")}` : "");
    bandeau.append(titre);
    for (const c of constats) {
      const ligne = document.createElement("div");
      ligne.className = c.gravite;
      ligne.textContent = `${c.objet ? c.objet + dp() : ""}${texteConstat(c)}`;
      ligne.title = `${c.regle} (${t(`gravite_${c.gravite}`)})`;
      if (c.objet) ligne.onclick = () => allerVers(c.objet, c);
      bandeau.append(ligne);
    }
  }
  marquerFautifs();
}

function marquerFautifs() {
  const constats = etat.en_ligne?.constats || [];
  const gravites = {};
  for (const c of constats) if (c.objet && gravites[c.objet] !== "erreur") gravites[c.objet] = c.gravite;
  document.querySelectorAll(".fautif").forEach((e) => e.classList.remove("fautif", "erreur", "avertissement", "info"));
  for (const li of document.querySelectorAll("#appareils li[data-repere]")) {
    const g = gravites[li.dataset.repere];
    if (g) li.classList.add("fautif", g);
  }
  const s = svg();
  if (!s || !etat.schema) return;
  for (const ap of etat.schema.appareils) {
    const g = gravites[ap.repere];
    if (!g) continue;
    for (const f of ap.fonctions) {
      for (const pl of f.placements) s.querySelector(`[data-id="${pl.id}"]`)?.classList.add("fautif", g);
    }
  }
}

// --- travail à plusieurs, comme EPLAN : réservation d'un appareil, modifications signalées en direct -------
// Ouvrir la fenêtre d'un appareil (bornier, fiche, automate, câble, propriétés) le réserve : un autre
// utilisateur l'ouvre en lecture seule au nom du détenteur ; fermer la fenêtre le rend. Le refus définitif
// reste celui du serveur (409 sur toute écriture qui touche l'appareil, y compris depuis une page).

const reservations = new Map();  // fenêtre → ids des appareils qu'elle a réservés

function ecritureSur(hote) { return etat.ecriture && !hote.dataset.reservePar && !hote.dataset.refus; }

/** Fenêtre en lecture seule : réservée par `detenteur` (409, il est nommé), ou refusée pour une autre raison
 *  (`refus` : le message du serveur tel quel, 403 droit d'écrire, par exemple) ; ni l'un ni l'autre : en écriture. */
function marquerReserve(hote, detenteur, ids, refus = null) {
  if (detenteur) hote.dataset.reservePar = detenteur; else delete hote.dataset.reservePar;
  if (refus && !detenteur) hote.dataset.refus = refus; else delete hote.dataset.refus;
  hote.dataset.appareils = (ids || []).join(",");
  hote.classList.toggle("reserve-autre", !!(detenteur || refus));
  let note = hote.querySelector(":scope > .note-reserve");
  if (!note) {
    note = document.createElement("p");
    note.className = "note-reserve";
    note.setAttribute("role", "status");
    hote.prepend(note);
  }
  note.hidden = !(detenteur || refus);
  note.textContent = detenteur ? t("reserve_par", { q: detenteur }) : refus || "";
}

/** Réserve les appareils `ids` pour la fenêtre `hote` (tout ou rien) ; sinon la passe en lecture seule. */
async function reserver(hote, ids) {
  const avant = reservations.get(hote);
  if (avant && avant.join() === ids.join()) return;
  await rendreReserve(hote);
  if (!etat.ecriture || !ids.length) { marquerReserve(hote, null, ids); return; }
  const pris = [];
  try {
    for (const id of ids) {
      await api(`/appareils/${id}/verrou`, { method: "POST", body: {} });
      pris.push(id);
    }
    reservations.set(hote, pris);
    marquerReserve(hote, null, ids);
  } catch (e) {
    for (const id of pris) await api(`/appareils/${id}/verrou`, { method: "DELETE" }).catch(() => {});
    // 409 : réservé par un autre, nommé ; sinon (403 droit d'écrire, autre refus) : le refus réel, pas « Réservé par ? ».
    if (e.statut === 409 && e.detenteur) marquerReserve(hote, e.detenteur, ids);
    else { marquerReserve(hote, null, ids, e.message); message(e.message, true); }
  }
}

async function rendreReserve(hote) {
  const ids = reservations.get(hote);
  reservations.delete(hote);
  marquerReserve(hote, null, []);
  for (const id of ids || []) await api(`/appareils/${id}/verrou`, { method: "DELETE" }).catch(() => {});
}

// Flux d'événements du projet (Server-Sent Events, `GET /projets/{id}/evenements`) : chaque commit d'un
// autre utilisateur est signalé (son nom), la page et les navigateurs se rechargent ; pendant une saisie en
// cours, l'éditeur propose seulement de recharger. Les verrous pris ou rendus apparaissent aussitôt.

let flux = null;

function suivreProjet() {
  flux?.close();
  flux = null;
  if (!etat.projet || typeof EventSource === "undefined") return;
  flux = new EventSource(`/projets/${etat.projet}/evenements`);
  const lire = (f) => (e) => { try { f(JSON.parse(e.data)); } catch (x) { console.error(x); } };
  flux.addEventListener("modification", lire(recevoirModification));
  flux.addEventListener("verrou", lire(recevoirVerrou));
  flux.addEventListener("profil", lire(recevoirProfil));
  flux.addEventListener("debordement", () => actualiser());
  flux.addEventListener("fin", () => { flux.close(); demanderConnexion(); });
}

function saisieEnCours() {
  const actif = document.activeElement;
  return !!(etat.glisse || etat.dessin || etat.debutCable
            || (actif && ["INPUT", "TEXTAREA", "SELECT"].includes(actif.tagName) && actif.closest("#zone, #gauche, dialog")));
}

function signaler(texte, proposer = false) {
  const d = $("#signal");
  d.querySelector("span").textContent = texte;
  $("#signal-recharger").hidden = !proposer;
  d.hidden = false;
  clearTimeout(signaler.minuteur);
  if (!proposer) signaler.minuteur = setTimeout(() => (d.hidden = true), 4000);
}

function recevoirModification(ev) {
  if (ev.client === CLIENT) return;  // modification faite depuis cet onglet
  if (saisieEnCours()) { signaler(t("modifie_par_attente", { q: ev.auteur }), true); return; }
  signaler(t("modifie_par", { q: ev.auteur, n: ev.nombre }));
  actualiser();
}

/** Le profil du projet a changé à côté (rechargé en ligne de commande, par exemple) : les macros et l'état des macros
 *  insérées (« périmée ») se relisent, sans attendre un rechargement de la page. */
function recevoirProfil(ev) {
  if (ev.client === CLIENT) return;
  signaler(t("profil_modifie", { q: ev.auteur || "" }));
  chargerMacros().then(() => { if (!saisieEnCours()) actualiser(); });
}

function nomCible(ev) {
  if (ev.portee === "appareil") return etat.schema?.appareils.find((a) => a.id === ev.cible)?.repere ?? ev.portee;
  if (ev.portee === "page") return etat.schema?.pages.find((p) => p.id === ev.cible)?.nom_complet ?? ev.portee;
  return etat.schema?.projet.code ?? ev.portee;
}

function recevoirVerrou(ev) {
  if (ev.client === CLIENT) return;
  if (ev.detenteur && ev.detenteur === etat.moi?.acteur && ev.auteur === etat.moi?.acteur) return;  // même utilisateur, autre onglet
  signaler(ev.action === "pris" ? t("verrou_pris", { q: ev.detenteur, c: nomCible(ev) }) : t("verrou_rendu", { c: nomCible(ev) }));
  // Un appareil rendu : la fenêtre ouverte en lecture seule sur lui tente de le réserver à son tour.
  if (ev.action === "rendu" && ev.portee === "appareil") {
    for (const hote of document.querySelectorAll(".reserve-autre")) {
      const ids = (hote.dataset.appareils || "").split(",").filter(Boolean);
      if (ids.includes(ev.cible)) reserver(hote, ids).then(() => actualiser());
    }
  }
  if (!saisieEnCours()) actualiser();
}

/** Recharge le schéma, la page, les navigateurs et les fenêtres ouvertes (regroupé : un seul rechargement
 *  pour une rafale d'événements). */
function actualiser() {
  clearTimeout(actualiser.minuteur);
  actualiser.minuteur = setTimeout(async () => {
    if (!etat.projet) return;
    try {
      await recharger();
      relancerRecherche();  // onglet Résultats : modification ou verrou reçus en direct
      const verrou = verrouAutre();
      document.body.classList.toggle("verrouillee", !!verrou);
      if (verrou && etat.outil !== "selection") choisirOutil("selection"); else aide();
      rafraichirBarres();
      const p = pageCourante();
      // Sur l'écran d'accueil, la page est cachée : son verrou n'est ni repris ni gardé (revue du 21/11 b, n° 26).
      if (!verrou && p && !p.rapport && !surAccueil()) await prendreVerrou(p.id);
      else if (etat.verrou_page !== etat.page || surAccueil()) await rendreVerrou();
      if ($("#bornier").open) await afficherBornier();
      if ($("#fiche").open) await afficherFiche();
      if ($("#automate").open) await afficherAutomate();
    } catch (e) { message(e.message, true); }
  }, 250);
}

// --- choix du projet et de la page ---------------------------------------------------------

function options(select, liste, valeur, libelle) {
  select.innerHTML = "";
  for (const x of liste) {
    const o = document.createElement("option");
    o.value = valeur(x);
    o.textContent = libelle(x);
    select.append(o);
  }
}

async function demarrer() {
  traduire();
  const config = await api("/config");
  etat.config = config;
  etat.moi = await api("/moi");
  try { etat.regles = Object.fromEntries((await api("/regles")).map((r) => [r.code, r.libelle])); } catch { etat.regles = {}; }
  marquerVues();  // réglages des navigateurs : par utilisateur
  etat.ecriture = config.ecriture;
  document.body.classList.toggle("lecture", !config.ecriture);
  aide();
  rafraichirBarres();
  const memo = new URLSearchParams(location.hash.slice(1));
  await chargerProjets(memo.get("projet"), memo.get("page"));
}

/** Liste des projets de tous les profils ; `voulu` : le projet à ouvrir (sinon le premier). */
async function chargerProjets(voulu, page) {
  const projets = [];
  etat.profils = await api("/profils");
  for (const p of etat.profils) for (const x of await api(`/profils/${p.code}/projets`)) projets.push({ profil: p.code, ...x });
  etat.projets = projets;
  options($("#choix-projet"), projets, (x) => x.id, (x) => `${x.code} — ${x.titre}`);
  document.body.classList.remove("demarrage");  // la liste est là : l'accueil ou le projet se montrent
  // Sans projet voulu (adresse, création) : l'écran d'accueil (§ 6), pas le premier projet de la liste.
  if (!projets.some((x) => x.id === voulu)) {
    $("#choix-projet").value = etat.projet || "";
    afficherTitreProjet();
    montrerAccueil(true);
    return;
  }
  $("#choix-projet").value = voulu;
  await choisirProjet(page);
}

const RE_STRUCTURE = /^((==|=|\+\+|\+|&|#)[A-Za-z0-9_.]+)+$/;

// Créer un projet (comme « Projekt anlegen » d'EPLAN) : profil, code, titre, langue, et ses premiers repères de
// structure. Droit `projet.creer` (refus du serveur sinon).
async function nouveauProjet(profilVoulu = null) {
  if (!ecritureGlobale()) { message(() => t("lecture_refusee"), true); return; }
  let profils;
  try {
    profils = (await Promise.all((await api("/profils")).map((p) => api(`/profils/${p.code}`)))).filter((p) => p.version_active);
  } catch (e) { message(e.message, true); return; }
  if (!profils.length) { message(() => t("aucun_profil"), true); return; }
  const v = await saisir({ titre: t("nouveau_projet_titre"), ok: t("creer"), champs: [
    { nom: "profil", libelle: t("profil"), type: "liste", valeur: profilVoulu || etat.profil || profils[0].code,
      options: profils.map((p) => ({ valeur: p.code, libelle: `${p.code} — ${p.nom}` })) },
    { nom: "code", libelle: t("code_projet"), requis: true, motif: /^[\w.-]+$/ },
    { nom: "titre", libelle: t("titre_projet"), requis: true },
    { nom: "langue", libelle: t("langue_projet"), type: "liste",
      options: (x) => [{ valeur: "", libelle: t("langue_du_profil") },
                       ...(profils.find((p) => p.code === x.profil)?.langues || []).map((l) => ({ valeur: l, libelle: l.toUpperCase() }))] },
    { nom: "structures", libelle: t("structures_projet"), valeur: "=A1+S01", motif: RE_STRUCTURE, aide: t("structures_projet_aide") },
  ], valider: (x) => (etat.projets.some((p) => p.profil === x.profil && p.code === x.code) ? t("projet_existe", { c: x.code }) : null) });
  if (v === null) return;
  let r;
  try {
    r = await api(`/profils/${v.profil}/projets`, { method: "POST",
      body: { code: v.code, titre: v.titre, langue: v.langue || null, structures: v.structures || null } });
  } catch (e) { message(e.message, true); return; }
  message(() => t("projet_cree", { c: v.code }));
  await chargerProjets(r.id);
}

// --- repères de structure du projet (=, +, & …), comme la gestion des structures d'EPLAN -----------------

function afficherStructures() {
  const ul = $("#structures-liste");
  ul.replaceChildren();
  const liste = etat.schema.structures || [];
  if (!liste.length) ul.innerHTML = `<li>${t("aucune_structure")}</li>`;
  for (const r of liste) {
    const li = document.createElement("li");
    li.innerHTML = '<span class="code"></span><span class="desc"></span>';
    li.querySelector(".code").textContent = r.texte;
    li.querySelector(".desc").textContent = r.description || "";
    if (!r.utilise) li.querySelector(".desc").append(Object.assign(document.createElement("span"), { className: "etiquette neutre", textContent: t("structure_inutilisee") }));
    if (etat.ecriture) {
      // Ordre parmi les repères de l'aspect (glisser dans la gestion des structures d'EPLAN) : l'ordre des pages suit.
      const freres = liste.filter((x) => x.aspect === r.aspect);
      const rang = freres.indexOf(r);
      const haut = bouton("↑", () => deplacerStructure(r, rang - 1), t("monter_structure"));
      const bas = bouton("↓", () => deplacerStructure(r, rang + 1), t("descendre_structure"));
      haut.disabled = rang <= 0;
      bas.disabled = rang >= freres.length - 1;
      const b = bouton("✎", () => modifierStructure(r), t("modifier_structure"));
      const sup = bouton("✕", () => supprimerStructure(r), r.utilise ? t("r_structure_utilisee") : t("supprimer_structure"));
      sup.disabled = !!r.utilise;
      sup.classList.add("danger");
      for (const x of [haut, bas, b, sup]) { x.classList.add("ecriture"); x.setAttribute("aria-label", `${x.title} ${r.texte}`); }
      li.append(haut, bas, b, sup);
    }
    ul.append(li);
  }
}

async function deplacerStructure(r, position) {
  await ecrire(`/projets/${etat.projet}/structures/${encodeURIComponent(r.texte)}/deplacer`, "POST", { position });
}

async function supprimerStructure(r) {
  if (!(await confirmer(t("supprimer_structure_texte", { s: r.texte }), t("supprimer")))) return;
  const res = await ecrire(`/projets/${etat.projet}/structures/${encodeURIComponent(r.texte)}`, "DELETE");
  if (res) message(() => t("structure_supprimee", { s: res.supprime }));
}

async function trierStructures() {
  if (await ecrire(`/projets/${etat.projet}/structures-trier`, "POST", {})) message(() => t("structures_triees"));
}

/** Supprimer les repères inutilisés : la liste d'abord (simulation), puis la confirmation. */
async function nettoyerStructures() {
  let apercu;
  try { apercu = await api(`/projets/${etat.projet}/structures-inutilisees`, { method: "POST", body: { simuler: true } }); }
  catch (e) { message(e.message, true); return; }
  if (!apercu.structures.length) { message(() => t("aucune_structure_inutilisee")); return; }
  if (!(await confirmer(t("nettoyer_structures_texte", { n: apercu.structures.length, s: apercu.structures.join(" ") }), t("supprimer")))) return;
  const r = await ecrire(`/projets/${etat.projet}/structures-inutilisees`, "POST", {});
  if (r) message(() => t("structures_supprimees", { n: r.structures.length }));
}

async function ajouterStructure() {
  const v = await saisir({ titre: t("ajouter_structure"), ok: t("ajouter"), champs: [
    { nom: "repere", libelle: t("repere_structure"), requis: true, motif: RE_STRUCTURE, aide: t("repere_structure_aide") },
    { nom: "description", libelle: t("description") }] });
  if (v === null) return;
  const r = await ecrire(`/projets/${etat.projet}/structures`, "POST", { repere: v.repere, description: v.description || null });
  if (r) message(() => t("structures_ajoutees", { s: r.structures.join(" ") }));
}

async function modifierStructure(r) {
  const v = await saisir({ titre: `${t("modifier_structure")} ${r.texte}`, champs: [
    { nom: "code", libelle: t("code_structure", { a: r.aspect }), valeur: r.code, requis: true, motif: /^[A-Za-z0-9_.]+$/,
      aide: t("code_structure_aide") },
    { nom: "description", libelle: t("description"), valeur: r.description || "" }] });
  if (v === null) return;
  const res = await ecrire(`/projets/${etat.projet}/structures/${encodeURIComponent(r.texte)}`, "PATCH", v);
  if (res) message(() => t("structure_modifiee", { s: res.structure }));
}

async function choisirProjet(page) {
  etat.projet = $("#choix-projet").value || null;
  etat.profil = etat.projets.find((x) => x.id === etat.projet)?.profil;
  etat.selection = null;
  etat.selectionPlus = [];
  etat.surligne = null;
  afficherTitreProjet();
  if (!etat.projet) return;
  if (surAccueil()) montrerAccueil(false);
  await reglerDroitsProjet();
  noterProjetRecent(etat.projet);
  chargerListes();
  suivreProjet();
  await chargerMacros();
  await chargerSchema();
  // Onglets retenus pour ce projet : la page de l'adresse, sinon celle de l'onglet actif.
  etat.page = null;
  etat.sansPage = false;
  const active = chargerOnglets();
  remplirPages(page ?? active);
  await choisirPage();
}

/** Bandeau : le projet ouvert, discret (le choix d'un projet est à l'accueil et dans Fichier) ; clic : son menu. */
function afficherTitreProjet() {
  const p = etat.projets?.find((x) => x.id === etat.projet);
  const b = $("#nom-projet");
  b.hidden = !p;
  if (!p) return;
  b.replaceChildren();
  const code = document.createElement("span");
  code.className = "mono";
  code.textContent = p.code;
  const titre = document.createElement("span");
  titre.className = "nom-projet-titre";
  titre.textContent = p.titre;
  // Lecture limitée à des structures (zone de travail d'EPLAN : « % » devant le nom du projet) : le serveur ne
  // donne que la partie lisible ; le signe le rappelle.
  const partiel = (p.lecture_partielle || []).join(", ");
  if (partiel) {
    const signe = document.createElement("span");
    signe.className = "projet-partiel mono";
    signe.textContent = "%";
    signe.setAttribute("aria-hidden", "true");
    b.append(signe);
  }
  b.append(code, titre);
  const aide = partiel ? t("lecture_partielle", { s: partiel }) : "";
  b.setAttribute("aria-label", `${t("projet")}${dp()}${p.code} — ${p.titre}${aide ? " — " + aide : ""}`);
  b.removeAttribute("title");
  b.dataset.bulle = `${p.code} — ${p.titre}`;
  b.dataset.bulleRaison = aide || t("nom_projet_aide");
}

function menuProjet(ev) {
  const b = $("#nom-projet");
  if (menus.pile[0]?.ancre === b) { fermerMenus(0, true); return; }
  menus.retour = b;
  ouvrirMenu(["accueil", "ouvrir_projet", { cle: "a_projets_recents", sous: () => entreesProjetsRecents() }, "|", "proprietes_projet",
              "nouveau_depuis_modele"], b, { etiquette: t("projet"), focus: ev.detail === 0 ? "premier" : null });
  b.setAttribute("aria-expanded", "true");
}

function remplirPages(page) {
  const pages = etat.schema.pages;
  options($("#choix-page"), pages, (p) => p.id, (p) => `${p.nom_complet}${p.nom ? " — " + p.nom : ""}`);
  const voulue = page ?? etat.page;
  if (voulue && pages.some((p) => p.id === voulue)) $("#choix-page").value = voulue;
  else if (etat.sansPage) $("#choix-page").value = "";  // tous les onglets fermés : aucune page
}

/** Projet et page de l'adresse (`#projet=…&page=…`) ouverts s'ils ne sont pas ceux affichés. */
async function suivreAdresse() {
  const a = new URLSearchParams(location.hash.slice(1));
  const projet = a.get("projet") || null, page = a.get("page") || null;
  if (!projet || !etat.projets?.some((x) => x.id === projet)) return;
  if (projet !== etat.projet) {
    $("#choix-projet").value = projet;
    await choisirProjet(page);
  } else if (page && page !== etat.page && etat.schema?.pages.some((p) => p.id === page)) {
    await choisirPage(page);
  }
}

async function choisirPage(id) {
  if (id) $("#choix-page").value = id;
  const change = etat.page !== ($("#choix-page").value || null);
  etat.page = $("#choix-page").value || null;
  if (etat.page) etat.sansPage = false;
  if (change) { etat.selection = null; etat.selectionPlus = []; }
  if (surAccueil()) montrerAccueil(false);
  noterOnglet(etat.page);
  location.hash = new URLSearchParams({ projet: etat.projet || "", page: etat.page || "" });
  const p = pageCourante();
  const verrou = verrouAutre();
  document.body.classList.toggle("verrouillee", !!verrou);
  if (verrou) message(() => t("page_verrouillee", { q: verrou.detenteur, h: heureLocale(verrou.pris_le) }), true);
  if (!verrou && p && !p.rapport) await prendreVerrou(p.id);
  else if (etat.verrou_page !== etat.page) await rendreVerrou();
  if (verrou && etat.outil !== "selection") choisirOutil("selection"); else aide();
  if (p && !$("#na-structure").value) $("#na-structure").value = p.structure;
  if (p?.rapport) message(() => t("page_rapport"));
  else if (p?.type === "garde") message(() => t("page_garde"));
  document.body.classList.toggle("page-garde", p?.type === "garde");
  document.body.classList.toggle("page-implantation", p?.type === "implantation");
  if (p?.type !== "implantation" && OUTILS_IMPLANTATION.includes(etat.outil)) choisirOutil("selection");
  afficherRevisionPage();
  rafraichirBarres();
  afficherArbrePages();
  afficherCentreInsertion();  // symboles de la bibliothèque du type de la page
  await afficherPage(true);
  afficherProprietes();
  await chargerImplantation();
}

function pageCourante() { return etat.schema?.pages.find((p) => p.id === etat.page); }

/** Droits de l'utilisateur dans le projet choisi (rôles pour tout, pour ce projet ou pour l'une de ses
 *  structures) : sans `projet.ecrire` ici, le projet s'ouvre en lecture seule. Le serveur vérifie de toute façon
 *  chaque écriture selon la structure de l'objet écrit. */
async function reglerDroitsProjet() {
  const c = etat.config;
  if (!c?.ecriture || !c.gestion_droits) return;
  try {
    const d = await api(`/config?projet=${etat.projet}`);
    etat.ecriture = d.droits.includes("projet.ecrire");
  } catch { etat.ecriture = c.ecriture; }
  document.body.classList.toggle("lecture", !etat.ecriture);
  if (!etat.ecriture) message(() => t("projet_lecture_seule", { c: etat.projets.find((x) => x.id === etat.projet)?.code || "" }));
  afficherMode();
}

// --- utilisateurs, rôles et portées (droit `administration`), comme la gestion des droits d'EPLAN -----------

function textePortee(a) {
  return a.projet ? `${a.code_projet}${a.structure ? " " + a.structure : ""}` : t("admin_tout");
}

// Outils › Atelier d'articles (atelier.js, chargé à la première ouverture) : bibliothèque du profil du projet ouvert, sinon
// du premier profil. L'écriture dans le profil demande l'éditeur en écriture et le droit `bibliotheque.ecrire`.
async function ouvrirAtelierArticles() {
  let profil = etat.profil;
  if (!profil) {
    try { profil = (await api("/profils"))[0]?.code; } catch (e) { message(e.message, true); return; }
  }
  if (!profil) { message(() => t("aucun_projet"), true); return; }
  fermerMenus();
  if (!etat.atelier) etat.atelier = await import("./atelier.js");
  const c = etat.config || {};
  const ecriture = !!etat.ecriture && (!c.gestion_droits || !!c.droits?.includes("bibliotheque.ecrire"));
  await etat.atelier.ouvrirAtelier($("#atelier"), { api, profil, langue: etat.langue, ecriture, message, confirmer });
}

async function ouvrirAdministration() {
  const d = $("#admin");
  const corps = d.querySelector("tbody");
  let utilisateurs;
  try { utilisateurs = await api("/utilisateurs"); } catch (e) { message(e.message, true); return; }
  etat.admin_utilisateurs = utilisateurs;
  corps.replaceChildren();
  for (const u of utilisateurs) {
    const lignes = u.affectations.length ? u.affectations : [null];
    lignes.forEach((a, i) => {
      const tr = document.createElement("tr");
      if (!u.actif) tr.className = "inactif";
      const cellule = (texte) => { const td = document.createElement("td"); td.textContent = texte; tr.append(td); return td; };
      cellule(i ? "" : `${u.identifiant} — ${u.nom}`);
      cellule(a ? a.role : t("admin_aucun_role"));
      cellule(a ? textePortee(a) : "");
      const td = cellule("");
      if (a) td.append(bouton(t("admin_retirer"), () => retirerAffectation(u, a)));
      corps.append(tr);
    });
  }
  if (!d.open) d.showModal();
}

async function affecterRole() {
  let roles;
  try { roles = await api("/roles"); } catch (e) { message(e.message, true); return; }
  const utilisateurs = etat.admin_utilisateurs || [];
  const v = await saisir({ titre: t("admin_affecter"), ok: t("ajouter"), champs: [
    { nom: "utilisateur", libelle: t("admin_utilisateur"), type: "liste",
      options: utilisateurs.map((u) => ({ valeur: u.identifiant, libelle: `${u.identifiant} — ${u.nom}` })) },
    { nom: "role", libelle: t("admin_role"), type: "liste", options: roles.map((r) => ({ valeur: r.code, libelle: `${r.code} — ${r.nom}` })) },
    { nom: "projet", libelle: t("projet"), type: "liste", valeur: etat.projet || "",
      options: [{ valeur: "", libelle: t("admin_projet_tout") }, ...(etat.projets || []).map((p) => ({ valeur: p.id, libelle: `${p.code} — ${p.titre}` }))] },
    { nom: "structure", libelle: t("admin_structure"), motif: RE_STRUCTURE, aide: t("admin_structure_aide") },
  ], valider: (x) => (x.structure && !x.projet ? t("admin_structure_sans_projet") : null),
  // Un refus du serveur (repère absent du projet…) reste dans la fenêtre, la saisie gardée.
  envoyer: async (x) => {
    try {
      const a = await api(`/utilisateurs/${encodeURIComponent(x.utilisateur)}/affectations`, { method: "POST",
        body: { role: x.role, projet: x.projet || null, structure: x.structure || null } });
      message(() => t("admin_affecte", { r: a.role, u: x.utilisateur, p: textePortee(a) }));
      return null;
    } catch (e) { return e.message; }
  } });
  if (v === null) return;
  await ouvrirAdministration();
}

async function retirerAffectation(u, a) {
  if (!await confirmer(t("admin_confirmer_retirer", { r: a.role, u: u.identifiant, p: textePortee(a) }), t("admin_retirer"))) return;
  try {
    await api(`/affectations/${a.id}`, { method: "DELETE" });
    message(() => t("admin_retire", { r: a.role, u: u.identifiant, p: textePortee(a) }));
  } catch (e) { message(e.message, true); }
  await ouvrirAdministration();
}

async function changerPage(sens) {
  const pages = etat.schema?.pages || [];
  const i = pages.findIndex((p) => p.id === etat.page);
  const j = i + sens;
  if (j >= 0 && j < pages.length) await choisirPage(pages[j].id);
}

async function chargerSchema() {
  etat.schema = await api(`/projets/${etat.projet}/schema`);
  afficherStructures();
  afficherAppareils();
  afficherRapports();
  afficherRevisions();
  if ($("#commentaires")?.open) afficherListeCommentaires();
  afficherInsertions();
  afficherControles();
  afficherEnLigne();
  afficherArbrePages();
  afficherVuesProjet();
  afficherProprietes();
  await afficherCable();
  await chargerNavigateurs();
}

async function recharger() {
  await chargerSchema();
  remplirPages();
  if (etat.page !== ($("#choix-page").value || null)) return choisirPage();
  await afficherPage(false);
  // Objet sans fonction (rail, plaque…) : son panneau Propriétés se lit sur la page, redessinée après le schéma.
  if (etat.selection?.type === "objet_implantation") afficherProprietes();
  await chargerImplantation();
  rafraichirBarres();  // Annuler / Rétablir : le haut de la pile est venu avec le schéma
}

// --- panneaux --------------------------------------------------------------------------------

// Symboles utilisables sur la page courante : une page unifilaire ne reçoit que des symboles
// unifilaires, les autres que des multipolaires (comme les bibliothèques d'EPLAN) ; une page de vue d'ensemble
// d'abord ses symboles de vue d'ensemble, puis les multipolaires.
function symbolesPage(f) {
  const type = pageCourante()?.type;
  const voulues = type === "unifilaire" ? ["unifilaire"] : type === "vue_ensemble" ? ["vue_ensemble", "multipolaire"] : ["multipolaire"];
  const rep = (sy) => sy.representation || "multipolaire";
  return (f.symboles || []).filter((sy) => voulues.includes(rep(sy))).sort((a, b) => voulues.indexOf(rep(a)) - voulues.indexOf(rep(b)));
}

/** Nom d'une fonction dans la langue de l'interface quand le profil le donne en multilingue, sinon tel quel. */
const nomAffiche = (f) => f.nom_affiche || f.nom;

function nomFonction(f) {
  return (f.designation ? `:${f.designation} ` : "") + nomAffiche(f) + (f.principale && f.definition !== "borne" ? " ★" : "")
    + (f.adresse ? ` ${f.adresse}` : "") + (f.mnemonique ? ` « ${f.mnemonique} »` : "");
}

function afficherAppareils() {
  const ul = $("#appareils");
  const filtre = $("#filtre").value.toLowerCase();
  ul.innerHTML = "";
  const liste = vueDe("appareils") === "liste";
  ul.hidden = $("#filtre").hidden = liste;
  $("#appareils-liste").hidden = !liste;
  if (!etat.schema) return;
  if (liste) { listeAppareils(); return; }
  const numeros = Object.fromEntries(etat.schema.pages.map((p) => [p.id, p]));
  for (const ap of etat.schema.appareils) {
    const texte = `${ap.repere} ${ap.libelle} ${ap.fonctions.map((f) => `${f.nom} ${nomAffiche(f)} ${f.designation || ""}`).join(" ")}`;
    if (filtre && !texte.toLowerCase().includes(filtre)) continue;
    const li = document.createElement("li");
    li.dataset.repere = ap.repere;
    li.innerHTML = `<div class="ap-tete"><span class="repere"></span> <span class="lib"></span></div>`;
    li.querySelector(".repere").textContent = ap.repere;
    li.querySelector(".lib").textContent = ap.libelle || "";
    li.firstChild._contexte = () => contexteAppareil(ap);
    if (ap.verrou && !ap.verrou.a_moi) {
      const r = document.createElement("span");
      r.className = "reserve";
      r.textContent = t("reserve_court", { q: ap.verrou.detenteur });
      r.title = t("depuis", { h: heureLocale(ap.verrou.pris_le) });
      li.firstChild.append(r);
    }
    const bornier = ap.fonctions.some((f) => f.type === "borne" || f.type === "definition_bornier");
    if (etat.ecriture && (bornier || ap.fonctions.some((f) => !f.definition))) {
      const b = document.createElement("button");
      b.className = "bornes";
      b.textContent = t("bornes");
      b.onclick = () => ajouterBornes(ap);
      li.firstChild.append(b);
    }
    if (ap.cable) {
      const b = document.createElement("button");
      b.className = "ouvrir-cable";
      b.textContent = t("ouvrir_cable");
      b.onclick = () => ouvrirCable(ap.id);
      li.firstChild.append(b);
    }
    if (ap.fiche) {
      if (etat.ecriture) {
        const plus = bouton(t("plus_broches"), () => ajouterBroches(ap));
        plus.className = "bornes";
        li.firstChild.append(plus);
      }
      const b = bouton(t("ouvrir_fiche"), () => ouvrirFiche(ap.id));
      b.className = "ouvrir-fiche";
      li.firstChild.append(b);
    }
    if (ap.automate) {
      if (etat.ecriture) {
        const plus = bouton(t("plus_points"), () => ajouterPointsAutomate(ap));
        plus.className = "bornes";
        li.firstChild.append(plus);
      }
      const b = bouton(t("ouvrir_automate"), () => ouvrirAutomate(ap.id));
      b.className = "ouvrir-automate";
      li.firstChild.append(b);
    }
    if (ap.fonctions.some((f) => f.type === "borne")) {
      const b = document.createElement("button");
      b.className = "ouvrir-bornier";
      b.textContent = t("ouvrir_bornier");
      b.onclick = () => ouvrirBornier(ap.id);
      li.firstChild.append(b);
    }
    for (const f of ap.fonctions) {
      const symboles = symbolesPage(f);
      if (!f.symboles.length && !f.placements.length && f.definition === null && ap.fonctions.length > 1) continue;
      if (f.type === "conducteur" || f.type === "blindage") continue;  // dans le panneau du câble
      const d = document.createElement("div");
      const choisie = etat.fonction?.id === f.id || (f.type === "definition_cable" && etat.outil === "cable" && etat.cable === ap.id);
      d.className = "fn" + (choisie ? " choisie" : "") + (symboles.length || f.type === "definition_cable" ? "" : " sans-symbole");
      d.innerHTML = `<span></span><span class="place"></span>`;
      d.firstChild.textContent = nomFonction(f) + (f.externe ? ` (${t("externe_court")})` : f.graphique ? ` (${t("graphique_court")})` : "");
      if (!symboles.length) d.title = t(f.symboles.length ? "sans_symbole_page" : "sans_symbole_bn");
      // Type de représentation « externe », comme EPLAN : connexions hors de la liste de liaisons, du navigateur et
      // des contrôles, article hors de la nomenclature. Une case du menu contextuel de la fonction (clic droit).
      if (f.externe || f.graphique) d.classList.add("externe");
      d._contexte = () => (f.type === "definition_cable" ? contexteAppareil(ap) : contexteFonction(ap, f));
      const place = d.lastChild;
      for (const pl of f.placements) {
        const a = document.createElement("span");
        a.textContent = `/${numeros[pl.page]?.numero ?? "?"} `;
        a.title = t("aller", { p: numeros[pl.page]?.nom_complet ?? "?" });
        a.onclick = async (ev) => {
          ev.stopPropagation();
          await allerRepresentation(pl);
        };
        place.append(a);
      }
      // Sans symbole (ou outil Boîte noire actif) : la fonction se pose en boîte noire.
      if (etat.ecriture) {
        d.onclick = () => (f.type === "definition_cable" ? armerCable(ap)
          : (symboles.length || (f.macros || []).length) && etat.outil !== "boite_noire" ? armerPlacement(ap, f) : armerBoiteNoire(ap, f));
        // Glisser-déposer, comme EPLAN : une fonction non placée se glisse du navigateur sur la page.
        if (!f.placements.length && f.type !== "definition_cable") {
          d.draggable = true;
          d.title = d.title || t("glisser_fonction");
          d.ondragstart = (ev) => {
            ev.dataTransfer.setData(MIME_GLISSER, JSON.stringify({ genre: "fonction", id: f.id }));
            ev.dataTransfer.effectAllowed = "copy";
          };
        }
      }
      li.append(d);
    }
    ul.append(li);
  }
  listeAuClavier(ul, ".ap-tete, .fn");
}

const majuscule = (s) => (s ? s[0].toLocaleUpperCase() + s.slice(1) : s);

/** Contexte d'un appareil d'un navigateur (arbre ou liste) ; plusieurs lignes choisies : leurs actions communes. */
function contexteAppareil(ap, choisis = [ap]) {
  const p = pageCourante();
  if (choisis.length > 1) {
    const cables = choisis.every((a) => a.cable);
    return { type: "appareils", objet: { type: "appareils", ids: choisis.map((a) => a.id), cables, page: p,
             entete: { titre: t(cables ? "n_cables" : "n_appareils", { n: choisis.length }), mono: false } } };
  }
  const genre = genreAppareil(ap);
  return { type: genre === "cable" ? "cable" : genre === "fiche" ? "fiche" : "appareil",
           objet: { type: "appareil", ap, genre, cable: genre === "cable" ? ap.id : null, typePage: p?.rapport ? "rapport" : p?.type, page: p,
                    entete: { titre: ap.repere, sous: [majuscule(t(`type_${genre}`)), ap.article || texteLangue(ap.libelle)].filter(Boolean).join(" · ") } } };
}

function contexteFonction(ap, f) {
  const p = pageCourante();
  return { type: "fonction", objet: { type: "fonction", ap, f, typePage: p?.rapport ? "rapport" : p?.type, page: p,
           entete: { titre: `${ap.repere}${f.designation ? ":" + f.designation : ""}`, sous: nomAffiche(f) + (f.externe ? ` (${t("externe_court")})` : f.graphique ? ` (${t("graphique_court")})` : "") } } };
}

// Vue liste du navigateur d'appareils : une ligne par appareil, colonnes au choix (propriétés libres comprises),
// sélection multiple pour l'édition en masse et la numérotation des repères choisis ; une ligne se glisse sur la
// page pour y placer la première fonction non placée de l'appareil.
const FONCTIONS_CABLE = ["conducteur", "blindage"];
function nonPlacees(ap) {
  return ap.fonctions.filter((f) => !f.placements.length && !FONCTIONS_CABLE.includes(f.type) && f.type !== "definition_cable");
}
function genreAppareil(ap) {
  return ap.cable ? "cable" : ap.fiche ? "fiche" : ap.automate ? "automate"
    : ap.fonctions.some((f) => f.type === "borne") ? "bornier" : "appareil";
}
function ouvrirAppareil(ap) {
  const g = genreAppareil(ap);
  if (g === "cable") ouvrirCable(ap.id);
  else if (g === "fiche") ouvrirFiche(ap.id);
  else if (g === "automate") ouvrirAutomate(ap.id);
  else if (g === "bornier") ouvrirBornier(ap.id);
}

function listeAppareils() {
  const numeros = Object.fromEntries(etat.schema.pages.map((p) => [p.id, p]));
  const utiles = (ap) => ap.fonctions.filter((f) => !FONCTIONS_CABLE.includes(f.type));
  const pages = (ap) => [...new Map(ap.fonctions.flatMap((f) => f.placements).filter((pl) => numeros[pl.page])
    .map((pl) => [pl.page, { id: pl.page, nom_page: numeros[pl.page].nom_complet, rang: numeros[pl.page].rang }])).values()]
    .sort((a, b) => (a.rang ?? 0) - (b.rang ?? 0));
  const proprietes = [...new Set(etat.schema.appareils.flatMap((ap) => Object.keys(ap.proprietes || {})))].sort();
  const placees = (ap) => utiles(ap).filter((f) => f.placements.length).length;
  vueListe({
    nav: "appareils", hote: $("#appareils-liste"), lignes: etat.schema.appareils, id: (ap) => ap.id, vide: "aucun_appareil",
    ouvrir: ouvrirAppareil,
    menu: (choisis, ap) => contexteAppareil(ap, choisis),
    classe: (ap) => (nonPlacees(ap).length ? "non-placee" : ""),
    glisser: (ap) => (nonPlacees(ap).length ? { genre: "appareil", id: ap.id } : null),
    colonnes: [
      colonne("repere", t("col_repere"), (ap) => ap.repere, { rendu: (ap, td) => {
        td.innerHTML = '<span class="repere"></span>';
        td.firstChild.textContent = ap.repere;
      } }),
      colonne("libelle", t("libelle"), (ap) => ap.libelle),
      colonne("structure", t("structure"), (ap) => ap.structure, { defaut: false }),
      colonne("identifiant", t("col_identifiant"), (ap) => ap.identifiant, { defaut: false }),
      colonne("type", t("col_type"), (ap) => t(`type_${genreAppareil(ap)}`), { defaut: false }),
      colonne("article", t("article"), (ap) => ap.article),
      colonne("fonctions", t("col_fonctions"), (ap) => utiles(ap).map(nomFonction).join(", "), { defaut: false }),
      colonne("placees", t("col_placees"), placees, { rendu: (ap, td) => { td.textContent = `${placees(ap)}/${utiles(ap).length}`; } }),
      colonne("pages", t("col_pages"), (ap) => pages(ap).map((p) => p.nom_page).join(" "), { rendu: cellulePages(pages) }),
      colonne("manuel", t("col_manuel"), (ap) => (ap.manuel ? "✓" : ""), { defaut: false }),
      ...proprietes.map((k) => colonne(`propriete:${k}`, k, (ap) => ap.proprietes?.[k] ?? null, { defaut: false })),
    ],
    actions: [
      { texte: t("modifier_selection"), ecriture: true, faire: (ids) => ouvrirEditionMasse(ids, false) },
      { texte: t("numeroter_selection"), ecriture: true, titre: t("numeroter_reperes"), faire: (ids) => numeroterReperes(ids) },
    ],
  });
}

// Panneau des contrôles : le schéma de vérification du projet (Prüflaufschema), puis ses constats.
// Gestion des messages, comme EPLAN : une case « traité » par constat (avec un commentaire), pour tous les
// schémas ou pour le seul schéma du projet (« Traité pour ») ; un message traité reste listé, grisé, mais ne
// bloque plus la validation d'une révision.
function afficherControles() {
  remplirSchemasControle();
  // « ce schéma » n'a de sens que si le projet suit un schéma de vérification
  const portee = $("#portee-traite");
  portee.querySelector('option[value="schema"]').disabled = !etat.schema.controles?.actif;
  if (!etat.schema.controles?.actif) portee.value = "tous";
  const ul = $("#constats");
  ul.innerHTML = "";
  const constats = etat.schema.constats;
  const masquer = $("#masquer-traites").checked;
  const visibles = masquer ? constats.filter((c) => !c.traite) : constats;
  if (!visibles.length) ul.append(etatVide("ok", t("vide_constats_titre"), t(constats.length ? "vide_constats_masques" : "vide_constats_aide"), "li", "ok"));
  for (const c of visibles) {
    const li = document.createElement("li");
    li.className = c.gravite + (c.traite ? " traite" : "");
    const caseTraite = document.createElement("input");
    caseTraite.type = "checkbox";
    caseTraite.checked = !!c.traite;
    caseTraite.disabled = !etat.ecriture;
    const libelle = `${c.objet ? c.objet + dp() : ""}${texteConstat(c)}`;
    caseTraite.title = t(c.traite ? "rouvrir_constat" : "marquer_traite_court");
    caseTraite.setAttribute("aria-label", t(c.traite ? "rouvrir_constat_l" : "marquer_traite", { m: libelle }));
    caseTraite.onclick = (e) => { e.stopPropagation(); basculerTraite(c, caseTraite); };
    // Zone cliquable de 24 px autour de la case (§ 9) : le clic sur la marge coche aussi.
    const zone = document.createElement("span");
    zone.className = "case-zone";
    zone.onclick = (e) => { e.stopPropagation(); if (e.target === zone && !caseTraite.disabled) caseTraite.click(); };
    zone.append(caseTraite);
    const texte = document.createElement("span");
    texte.textContent = libelle;
    li.append(zone, texte);
    if (c.traite && c.commentaire) {
      const com = document.createElement("em");
      com.className = "commentaire";
      com.textContent = c.commentaire;
      li.append(com);
    }
    // Libellé de la règle (catalogue `GET /regles`) et message dans la langue de l'interface, comme EPLAN.
    const regle = texteLangue(etat.regles?.[c.regle]);
    li.dataset.regle = c.regle;  // code interne (débogage), hors de l'infobulle
    li.title = `${regle || texteConstat(c)} (${t(`gravite_${c.gravite}`)})`
      + (c.traite ? ` — ${t("traite_par", { p: c.traite_par, d: heureLocale(c.traite_le) })}` : "")
      + (c.schema_traite ? ` (${t("schema_seul", { s: c.schema_traite })})` : "");
    if (c.objet) {
      li.dataset.objet = c.objet;
      li.onclick = () => allerVers(c.objet, c);
      li.tabIndex = 0;  // au clavier aussi (barre d'état › contrôles) : Entrée va à l'objet
      li.onkeydown = (e) => { if (e.key === "Enter" && e.target === li) { e.preventDefault(); allerVers(c.objet, c); } };
    }
    ul.append(li);
  }
  const caches = constats.length - visibles.length;
  if (caches) {
    const li = document.createElement("li");
    li.className = "masques";
    li.textContent = t("traites_masques", { n: caches });
    ul.append(li);
  }
  afficherCompteControles();
}

async function basculerTraite(c, caseTraite) {
  if (c.traite) {
    const r = await ecrire(`/messages/${c.marquage}`, "DELETE");
    if (r) message(() => t("message_rouvert"));
    else caseTraite.checked = true;
    return;
  }
  const v = await saisir({ titre: t("traiter_message"), texte: `${c.objet ? c.objet + dp() : ""}${texteConstat(c)}`,
    champs: [{ nom: "commentaire", libelle: t("commentaire_traite") },
             { nom: "portee", libelle: t("portee_traite"), type: "liste", valeur: $("#portee-traite").value,
               options: [{ valeur: "tous", libelle: t("portee_tous") },
                         ...(etat.schema.controles?.actif ? [{ valeur: "schema", libelle: t("portee_schema") }] : [])] }] });
  if (v === null) { caseTraite.checked = false; return; }
  const r = await ecrire(`/projets/${etat.projet}/messages`, "POST",
    { regle: c.regle, objet: c.objet, message: c.message, commentaire: v.commentaire, portee: v.portee });
  if (r) message(() => t("message_traite"));
  else caseTraite.checked = false;
}

// Schémas de vérification proposés par le standard ; le choix est enregistré sur le projet,
// comme le schéma de contrôle choisi dans les réglages d'un projet EPLAN.
function remplirSchemasControle() {
  const choix = $("#choix-controle");
  const c = etat.schema?.controles;
  $("#barre-controles").hidden = !c;
  if (!c) return;
  choix.innerHTML = "";
  const defaut = document.createElement("option");
  defaut.value = "";
  defaut.textContent = `${t("schema_standard")}${c.defaut ? ` (${c.defaut})` : ""}`;
  choix.append(defaut);
  for (const s of c.schemas) {
    const o = document.createElement("option");
    o.value = s.code;
    o.textContent = `${texteLangue(s.libelle) || s.code} (${s.regles})`;
    choix.append(o);
  }
  choix.value = c.choisi || "";
  choix.disabled = !etat.ecriture;
}

async function choisirSchemaControle() {
  const schema = $("#choix-controle").value || null;
  const r = await ecrire(`/projets/${etat.projet}/schema-controle`, "POST", { schema });
  if (r) message(() => t("schema_controle_change", { s: r.actif || t("aucun") }));
}

async function traduireProjet() {
  if (!etat.projet) return;
  // Segment, comme le réglage « Segment » de la traduction d'EPLAN : entrée entière, phrase ou mot.
  // Casse, comme ses réglages : respecter la casse à la recherche, casse des traductions écrites.
  const v = await saisir({ titre: t("traduire"), champs: [{ nom: "segment", libelle: t("segment"), type: "liste", valeur: "",
    options: ["", "entree", "phrase", "mot"].map((s) => ({ valeur: s, libelle: t(s ? `segment_${s}` : "segment_standard") })) },
    { nom: "casse_sortie", libelle: t("casse_sortie"), type: "liste", valeur: "",
      options: ["", "dictionnaire", "majuscules", "minuscules", "initiale"].map((s) => ({ valeur: s, libelle: t(s ? `casse_${s}` : "segment_standard") })) },
    { nom: "casse", libelle: t("respecter_casse"), type: "case", valeur: false }] });
  if (!v) return;
  const r = await ecrire(`/projets/${etat.projet}/traduire`, "POST", { ...(v.segment ? { segment: v.segment } : {}),
    ...(v.casse_sortie ? { casse_sortie: v.casse_sortie } : {}), ...(v.casse ? { casse: true } : {}) });
  if (r) message(() => t("traduction_faite", { n: r.traduits.length, a: r.absents.length }));
}

// --- navigateurs (câbles, fiches, potentiels), comme les navigateurs d'EPLAN ---------------------
// Un panneau par famille : la liste du projet, et un clic qui saute à la page où l'objet est posé.
// Chaque navigateur ne demande ses données que s'il est ouvert.

const NAVIGATEURS = [
  { details: "#nav-cables", charger: () => afficherCables() },
  { details: "#nav-fiches", charger: () => afficherFiches() },
  { details: "#nav-bus", charger: () => afficherBus() },
  { details: "#nav-automates", charger: () => afficherAutomates() },
  { details: "#nav-potentiels", charger: () => afficherPotentiels() },
];

async function chargerNavigateurs() {
  for (const n of NAVIGATEURS) if ($(n.details)?.open) await n.charger();
}

function lienPage(page, nom) {
  const a = document.createElement("a");
  a.className = "page";
  a.textContent = nom;
  a.title = t("aller", { p: nom });
  a.onclick = (ev) => { ev.stopPropagation(); choisirPage(page); };
  return a;
}

// --- vue liste des navigateurs, comme EPLAN : colonnes, tri, filtre, sélection multiple ------------------
// Chaque navigateur montre ses objets en tableau (la vue liste d'EPLAN) : « Colonnes » choisit les colonnes
// parmi les propriétés disponibles (propriétés libres des appareils comprises), un clic sur l'en-tête trie
// (second clic : sens inverse), le champ filtre les lignes. Sélection : clic, Ctrl+clic (ajouter, retirer),
// Maj+clic (plage) ; les boutons de la barre agissent sur la sélection (édition en masse, numérotation).
// Glisser une ligne d'appareil ou d'implantation sur la page la place.
// Les réglages (colonnes, tri, filtre, vue arbre ou liste) sont retenus **par utilisateur et par navigateur**
// dans le stockage local du navigateur web, comme EPLAN garde la mise en page de ses navigateurs dans les
// réglages de l'utilisateur du poste : préférences d'affichage, sans effet sur le projet ni sur les autres ;
// un stockage indisponible (navigation privée) ne gêne rien, les réglages par défaut s'appliquent.

const MIME_GLISSER = "application/x-tableau";

function cleReglages(nav) {
  const qui = etat.moi?.utilisateur?.identifiant || etat.moi?.acteur || etat.config?.acteur || "-";
  return `tableau.navigateur.${qui}.${nav}`;
}
function lireReglages(nav) {
  try { return JSON.parse(lireMemo(cleReglages(nav)) || "null") || {}; } catch { return {}; }
}
function ecrireReglages(nav, modifs) { ecrireMemo(cleReglages(nav), JSON.stringify({ ...lireReglages(nav), ...modifs })); }

function comparerValeurs(a, b, sens = 1) {
  const vide = (v) => v === null || v === undefined || v === "";
  if (vide(a) || vide(b)) return vide(a) - vide(b);  // les cases vides à la fin, dans les deux sens
  if (typeof a === "number" && typeof b === "number") return sens * (a - b);
  return sens * String(a).localeCompare(String(b), undefined, { numeric: true, sensitivity: "base" });
}

/** Colonne d'un navigateur : `cle`, `titre`, `val(ligne)` (tri, filtre et texte affiché), `rendu(ligne, td)` (contenu
 *  propre : liens, boutons), `defaut: false` (masquée tant qu'on ne la choisit pas), `fixe` (toujours là, sans tri),
 *  `entete(th)`, `classe` (classe des cellules : `ecriture`). */
const colonne = (cle, titre, val, autres = {}) => ({ cle, titre, val, ...autres });

function cellulePages(pages) {
  return (l, td) => {
    const liste = pages(l);
    if (!liste.length) { td.textContent = t("non_place"); td.className = "vide"; return; }
    for (const pg of liste) { td.append(lienPage(pg.id, pg.nom_page), " "); }
  };
}

/** Vue liste d'un navigateur. `cfg` : `nav` (nom des réglages), `hote`, `colonnes`, `lignes`, `id(ligne)`, `vide`
 *  (texte sans ligne), `classe(ligne)`, `surClic(ligne)`, `ouvrir(ligne)` (double-clic), `glisser(ligne)` (charge à
 *  déposer sur la page, ou rien), `actions` ([{texte, faire(ids), ecriture, titre}], sur la sélection). */
function vueListe(cfg) {
  const r = { colonnes: cfg.colonnes.filter((c) => c.defaut !== false && !c.fixe).map((c) => c.cle), tri: null, sens: 1, filtre: "",
              ...lireReglages(cfg.nav) };
  const sel = (etat.selNav[cfg.nav] ||= new Set());
  const presents = new Set(cfg.lignes.map(cfg.id));
  for (const id of [...sel]) if (!presents.has(id)) sel.delete(id);
  const barre = document.createElement("div");
  barre.className = "barre-liste";
  const filtre = document.createElement("input");
  filtre.type = "search";
  filtre.className = "filtre-liste";
  filtre.placeholder = t("filtrer");
  filtre.value = r.filtre || "";
  const choix = document.createElement("details");
  choix.className = "choix-colonnes";
  choix.innerHTML = "<summary></summary><div></div>";
  choix.firstChild.textContent = t("colonnes");
  for (const c of cfg.colonnes.filter((x) => !x.fixe)) {
    const l = document.createElement("label");
    const k = document.createElement("input");
    k.type = "checkbox";
    k.checked = r.colonnes.includes(c.cle);
    k.onchange = () => {
      r.colonnes = cfg.colonnes.filter((x) => !x.fixe && (x === c ? k.checked : r.colonnes.includes(x.cle))).map((x) => x.cle);
      ecrireReglages(cfg.nav, { colonnes: r.colonnes });
      rendreTable();
    };
    l.append(k, ` ${c.titre}`);
    choix.lastChild.append(l);
  }
  const actions = document.createElement("span");
  actions.className = "actions-liste";
  for (const a of cfg.actions || []) {
    const b = bouton(a.texte, () => a.faire([...sel]), a.titre);
    b.dataset.texte = a.texte;
    if (a.ecriture) b.classList.add("ecriture");
    actions.append(b);
  }
  barre.append(filtre, choix, actions);
  const table = document.createElement("table");
  table.className = "liste";
  const cadre = document.createElement("div");
  cadre.className = "cadre-liste";
  cadre.append(table);
  cfg.hote.replaceChildren(barre, cadre);
  let visibles = [];

  const colonnesVues = () => {
    const vues = cfg.colonnes.filter((c) => c.fixe || r.colonnes.includes(c.cle));
    return vues.some((c) => !c.fixe) ? vues : [cfg.colonnes.find((c) => !c.fixe), ...vues].filter(Boolean);
  };
  function majActions() {
    for (const b of actions.children) {
      b.disabled = !sel.size;
      b.textContent = b.dataset.texte + (sel.size ? ` (${sel.size})` : "");
    }
  }
  function rendreTable() {
    const cols = colonnesVues();
    const tr = document.createElement("tr");
    for (const c of cols) {
      const th = document.createElement("th");
      if (c.classe) th.className = c.classe;
      if (c.entete) c.entete(th); else th.textContent = c.titre;
      if (c.val && !c.fixe) {
        th.classList.add("triable");
        th.title = t("trier");
        if (r.tri === c.cle) th.dataset.sens = r.sens > 0 ? "▲" : "▼";
        th.onclick = () => {
          r.sens = r.tri === c.cle ? -r.sens : 1;
          r.tri = c.cle;
          ecrireReglages(cfg.nav, { tri: r.tri, sens: r.sens });
          rendreTable();
        };
      }
      tr.append(th);
    }
    const thead = document.createElement("thead");
    thead.append(tr);
    table.replaceChildren(thead, document.createElement("tbody"));
    rendreCorps();
  }
  function rendreCorps() {
    const cols = colonnesVues();
    const tbody = table.tBodies[0];
    const f = (r.filtre || "").trim().toLowerCase();
    visibles = cfg.lignes.filter((l) => !f || cols.some((c) => c.val && String(c.val(l) ?? "").toLowerCase().includes(f)));
    const tri = cfg.colonnes.find((c) => c.cle === r.tri && c.val);
    if (tri) {
      visibles = visibles.map((l, i) => [l, i]).sort(([a, i], [b, j]) => comparerValeurs(tri.val(a), tri.val(b), r.sens) || i - j)
        .map(([l]) => l);
    }
    tbody.replaceChildren();
    if (!visibles.length) {
      const td = document.createElement("td");
      td.colSpan = cols.length;
      td.className = "vide";
      td.textContent = t(cfg.lignes.length ? "aucun_resultat" : cfg.vide || "aucun");
      tbody.insertRow().append(td);
    }
    for (const l of visibles) {
      const tr = tbody.insertRow();
      const id = cfg.id(l);
      tr.dataset.id = id;
      tr.className = cfg.classe?.(l) || "";
      tr.classList.toggle("choisie", sel.has(id));
      for (const c of cols) {
        const td = tr.insertCell();
        if (c.classe) td.classList.add(...c.classe.split(" "));
        if (c.rendu) c.rendu(l, td); else td.textContent = c.val(l) ?? "";
      }
      tr.onclick = (ev) => cliquer(ev, l, id);
      if (cfg.ouvrir) tr.ondblclick = (ev) => { if (!ev.target.closest("button, a, input, select")) cfg.ouvrir(l); };
      tr.tabIndex = -1;
      if (cfg.menu) {
        // Clic droit : la ligne choisie si elle ne l'était pas ; plusieurs choisies : le menu porte sur toutes.
        tr._contexte = () => {
          if (!sel.has(id)) {
            sel.clear();
            sel.add(id);
            etat.ancreNav[cfg.nav] = id;
            for (const x of table.tBodies[0].rows) x.classList.toggle("choisie", sel.has(x.dataset.id));
            majActions();
          }
          const choisies = cfg.lignes.filter((x) => sel.has(cfg.id(x)));
          return cfg.menu(choisies.length ? choisies : [l], l);
        };
      }
      const charge = etat.ecriture ? cfg.glisser?.(l) : null;
      if (charge) {
        tr.draggable = true;
        tr.title = t("glisser_fonction");
        tr.ondragstart = (ev) => {
          ev.dataTransfer.setData(MIME_GLISSER, JSON.stringify(charge));
          ev.dataTransfer.effectAllowed = "copy";
        };
      }
    }
    majActions();
    const premiere = tbody.querySelector("tr[data-id]");
    if (premiere) premiere.tabIndex = 0;
  }
  // Lignes au clavier : ↑ ↓ Origine Fin (Maj : étendre le choix), Espace : choisir, Entrée : ouvrir, touche Menu.
  table.addEventListener("keydown", (ev) => {
    const tr = ev.target.closest?.("tr[data-id]");
    if (!tr || ev.target !== tr) return;
    const lignes = [...table.tBodies[0].rows].filter((x) => x.dataset.id);
    const i = lignes.indexOf(tr), k = ev.key;
    const aller = (x) => { if (!x) return; for (const y of lignes) y.tabIndex = -1; x.tabIndex = 0; x.focus(); return x; };
    const l = (x) => visibles.find((v) => cfg.id(v) === x.dataset.id);
    if (k === "ArrowDown" || k === "ArrowUp" || k === "Home" || k === "End") {
      const x = aller({ ArrowDown: lignes[i + 1], ArrowUp: lignes[i - 1], Home: lignes[0], End: lignes.at(-1) }[k]);
      if (x && ev.shiftKey) cliquer({ target: x, shiftKey: true, ctrlKey: true }, l(x), x.dataset.id);
    } else if (k === " ") cliquer({ target: tr, ctrlKey: true }, l(tr), tr.dataset.id);
    else if (k === "Enter" && cfg.ouvrir) cfg.ouvrir(l(tr));
    else if (k === "Enter") cliquer({ target: tr }, l(tr), tr.dataset.id);
    else return;
    ev.preventDefault();
    ev.stopPropagation();
  });
  function cliquer(ev, l, id) {
    if (ev.target.closest("button, a, input, select")) return;
    const ordre = visibles.map(cfg.id);
    const ancre = ordre.indexOf(etat.ancreNav[cfg.nav]);
    if (ev.shiftKey && ancre >= 0) {
      const [i, j] = [ancre, ordre.indexOf(id)].sort((a, b) => a - b);
      if (!ev.ctrlKey && !ev.metaKey) sel.clear();
      for (const x of ordre.slice(i, j + 1)) sel.add(x);
    } else if (ev.ctrlKey || ev.metaKey) {
      if (sel.has(id)) sel.delete(id); else sel.add(id);
      etat.ancreNav[cfg.nav] = id;
    } else {
      sel.clear();
      sel.add(id);
      etat.ancreNav[cfg.nav] = id;
      cfg.surClic?.(l, ev);
    }
    for (const tr of table.tBodies[0].rows) tr.classList.toggle("choisie", sel.has(tr.dataset.id));
    majActions();
  }
  filtre.oninput = () => { r.filtre = filtre.value; ecrireReglages(cfg.nav, { filtre: r.filtre }); rendreCorps(); };
  rendreTable();
}

/** Vue arbre ou liste d'un navigateur qui a les deux (appareils, implantation), retenue par utilisateur. */
function vueDe(nav) { return lireReglages(nav).vue === "liste" ? "liste" : "arbre"; }
function marquerVues() {
  for (const v of document.querySelectorAll(".vues")) {
    const vue = vueDe(v.dataset.nav);
    for (const b of v.querySelectorAll("button")) b.classList.toggle("actif", b.dataset.vue === vue);
  }
}

async function chargerListe(chemin) {
  if (!etat.projet) return null;
  try { return await api(chemin); } catch (e) { message(e.message, true); return null; }
}

async function afficherCables() {
  const liste = await chargerListe(`/projets/${etat.projet}/cables`);
  if (!liste) { $("#cables-liste").replaceChildren(); return; }
  const lien = (c, td) => {
    const s = document.createElement("span");
    s.className = "repere";
    s.textContent = c.repere;
    s.onclick = () => ouvrirCable(c.id);
    td.append(s);
  };
  const pages = (c) => [...new Map(c.traits.map((x) => [x.page, { id: x.page, nom_page: x.nom_page }])).values()];
  const libres = (c) => c.conducteurs.filter((x) => !x.affecte).length;
  vueListe({
    nav: "cables", hote: $("#cables-liste"), lignes: liste, id: (c) => c.id, vide: "aucun_cable", ouvrir: (c) => montrerCable(c.id),
    menu: (choisis, c) => {
      const aps = choisis.map((x) => etat.schema.appareils.find((a) => a.id === x.id)).filter(Boolean);
      return aps.length ? contexteAppareil(aps.find((a) => a.id === c.id) || aps[0], aps) : null;
    },
    colonnes: [
      colonne("repere", t("col_repere"), (c) => c.repere, { rendu: lien }),
      colonne("libelle", t("libelle"), (c) => c.libelle, { defaut: false }),
      colonne("type", t("col_type"), (c) => c.type),
      colonne("article", t("article"), (c) => c.article, { defaut: false }),
      colonne("longueur", t("col_longueur"), (c) => c.longueur),
      colonne("section", t("col_section"), (c) => c.section, { defaut: false }),
      colonne("conducteurs", t("col_conducteurs"), (c) => c.nb_conducteurs, { defaut: false }),
      colonne("libres", t("col_libres"), libres, { rendu: (c, td) => { td.textContent = `${libres(c)}/${c.conducteurs.length}`; } }),
      colonne("source", t("col_source"), (c) => c.source.join(", ")),
      colonne("cible", t("col_cible"), (c) => c.cible.join(", ")),
      colonne("source_lieu", t("col_lieu_source"), (c) => c.source_lieu.join(", "), { defaut: false }),
      colonne("cible_lieu", t("col_lieu_cible"), (c) => c.cible_lieu.join(", "), { defaut: false }),
      colonne("ordre", t("col_ordre"), (c) => c.ordre_affectation, { defaut: false }),
      colonne("confectionne", t("col_confectionne"), (c) => (c.confectionne ? "✓" : ""), { defaut: false }),
      colonne("pages", t("col_pages"), (c) => pages(c).map((p) => p.nom_page).join(" "), { rendu: cellulePages(pages) }),
    ],
    actions: [{ texte: t("modifier_selection"), ecriture: true, faire: (ids) => ouvrirEditionMasse(ids, true) }],
  });
}

async function afficherFiches() {
  const liste = await chargerListe(`/projets/${etat.projet}/fiches`);
  if (!liste) { $("#fiches-liste").replaceChildren(); return; }
  vueListe({
    nav: "fiches", hote: $("#fiches-liste"), lignes: liste, id: (f) => f.id, vide: "aucune_fiche", ouvrir: (f) => ouvrirFiche(f.id),
    menu: (choisis, f) => {
      const ap = etat.schema.appareils.find((a) => a.id === f.id);
      return ap ? contexteAppareil(ap) : null;
    },
    colonnes: [
      colonne("repere", t("col_repere"), (f) => f.repere, { rendu: (f, td) => {
        const s = document.createElement("span");
        s.className = "repere";
        s.textContent = f.repere;
        s.onclick = () => ouvrirFiche(f.id);
        td.append(s);
      } }),
      colonne("libelle", t("libelle"), (f) => f.libelle, { defaut: false }),
      colonne("reference", t("col_reference"), (f) => f.reference),
      colonne("article", t("article"), (f) => f.article, { defaut: false }),
      colonne("structure", t("structure"), (f) => f.structure, { defaut: false }),
      colonne("broches", t("col_broches"), (f) => f.nb_broches),
      colonne("libres", t("col_libres"), (f) => f.nb_libres),
      colonne("appariee", t("col_appariee"), (f) => f.appariee?.repere, { defaut: false }),
      colonne("role", t("col_role"), (f) => f.role, { defaut: false }),
      colonne("pages", t("col_pages"), (f) => f.pages.map((p) => p.nom_page).join(" "), { rendu: cellulePages((f) => f.pages) }),
    ],
  });
}

// Navigateur de bus (navigateur « Topologie de bus » d'EPLAN) : un port de bus par ligne, regroupés par bus, les
// stations dans l'ordre déduit des liaisons depuis le maître ; un clic sur la carte ouvre sa liste d'E/S. Les données
// d'un port sont ses données effectives (celles du port principal de son interface de bus complètent les siennes) ;
// les liaisons sont saisies ou déduites des lignes du schéma (origine « schéma »), le réseau physique est celui du
// groupe de ports reliés. Sur la sélection : « Relier » deux ports (câble de bus au choix), « Délier » (liaisons
// saisies seulement : une liaison dessinée se retire au schéma), « Modifier » les données de bus saisies d'un port
// (bus, système, adresse de station, réseau physique, interface de bus, port principal, sens, maître).
async function afficherBus() {
  const r = await chargerListe(`/projets/${etat.projet}/bus`);
  if (!r) { $("#bus-liste").replaceChildren(); return; }
  etat.bus = r;
  const lignes = [];
  for (const b of r.topologie) {
    for (const st of b.stations) {
      for (const pt of st.ports) {
        lignes.push({ ...pt, bus: b.bus, bus_maitre: b.maitre, systeme: pt.systeme ?? b.systeme, ordre: st.ordre, carte: st.carte,
                      carte_id: st.id });
      }
    }
  }
  const lienCarte = (l, td) => {
    const s = document.createElement("span");
    s.className = "repere";
    s.textContent = l.carte;
    s.onclick = () => ouvrirAutomate(l.carte_id);
    td.append(s);
  };
  vueListe({
    nav: "bus", hote: $("#bus-liste"), lignes, id: (l) => l.id, vide: "aucun_port_bus",
    ouvrir: (l) => etat.ecriture && modifierPortBus(l), classe: (l) => (l.maitre ? "maitre" : ""),
    menu: (choisis, l) => ({ type: "port_bus", objet: { type: "port_bus", ligne: l, ids: choisis.map((x) => x.id), lignes, carte: l.carte_id,
                             entete: { titre: choisis.length > 1 ? t("n_ports", { n: choisis.length }) : `${l.carte} ${l.port}`,
                                       sous: [l.bus, libelleSystemeBus(l.systeme)].filter(Boolean).join(" · "), mono: choisis.length < 2 } } }),
    colonnes: [
      colonne("bus", t("bus"), (l) => l.bus ?? ""),
      colonne("systeme", t("systeme_bus"), (l) => libelleSystemeBus(l.systeme)),
      colonne("ordre", t("col_ordre_station"), (l) => (l.ordre ?? "")),
      colonne("carte", t("col_carte"), (l) => l.carte, { rendu: lienCarte }),
      colonne("port", t("col_port"), (l) => l.port),
      colonne("adresse_station", t("adresse_station"), (l) => l.adresse_station ?? ""),
      colonne("sens", t("sens_port"), (l) => (l.sens ? t(`sens_${l.sens}`) : "")),
      colonne("maitre", t("maitre_bus"), (l) => (l.maitre ? "✓" : "")),
      colonne("relie", t("col_relie_a"), (l) => l.relie_a.map((x) => x.port).join(", ")),
      colonne("cable", t("col_cable_bus"), (l) => l.relie_a.map((x) => x.cable).filter(Boolean).join(", ")),
      colonne("origine", t("col_origine"), (l) => [...new Set(l.relie_a.flatMap((x) => x.origines))]
        .map((o) => t(`origine_${o}`)).join(", ")),
      colonne("reseau_physique", t("reseau_physique"), (l) => l.reseau_physique ?? l.reseau_physique_calcule ?? ""),
      colonne("interface", t("interface_bus"), (l) => l.interface ?? "", { defaut: false }),
      colonne("principal", t("port_principal"), (l) => (l.principal ? "✓" : ""), { defaut: false }),
    ],
    actions: [
      { texte: t("relier_ports"), ecriture: true, faire: (ids) => relierPorts(ids) },
      { texte: t("delier_ports"), ecriture: true, faire: (ids) => delierPorts(ids, lignes) },
    ],
  });
}

// Navigateur automate (navigateur « SPS » d'EPLAN et dialogue « Adressen / Zuordnungslisten ») : un point automate
// par ligne, toutes les cartes de toutes les CPU du projet ; trier par carte, adresse, voie ou châssis donne les vues
// d'EPLAN (par repère, par adresse, par voie, par châssis). Double-clic : saisie du point (adresse, mnémonique, texte,
// voie). Sur la sélection : mnémoniques automatiques (suivi des cibles), déplacer les E/S vers un autre point
// (« SPS-Ein-/Ausgänge verschieben » : mnémonique, texte et représentations échangés, l'adresse reste au point),
// liste d'affectation importée ou exportée (SDF, SEQ, ASC de STEP 7, csv).
async function afficherAutomates() {
  const r = await chargerListe(`/projets/${etat.projet}/automates`);
  if (!r) { $("#automates-liste").replaceChildren(); return; }
  const lignes = [];
  for (const c of r) {
    for (const pt of c.points) {
      lignes.push({ ...pt, carte: c.repere, carte_id: c.id, station: c.station, chassis: c.chassis, emplacement: c.emplacement,
                    cpu: c.nom_cpu ?? (c.traitee_par ?? []).join(", ") });
    }
  }
  etat.pointsAutomate = lignes;
  const lienCarte = (l, td) => {
    const s = document.createElement("span");
    s.className = "repere";
    s.textContent = l.carte;
    s.onclick = () => ouvrirAutomate(l.carte_id);
    td.append(s);
  };
  vueListe({
    nav: "automates", hote: $("#automates-liste"), lignes, id: (l) => l.id, vide: "aucun_point_automate",
    ouvrir: (l) => etat.ecriture && modifierPointAutomate(l), classe: (l) => (l.representations ? "" : "libre"),
    menu: (choisis, l) => ({ type: "point_automate", objet: { type: "point_automate", ligne: l, ids: choisis.map((x) => x.id), carte: l.carte_id,
                             entete: { titre: choisis.length > 1 ? t("n_objets", { n: choisis.length }) : l.repere,
                                       sous: [l.adresse, l.mnemonique].filter(Boolean).join(" · "), mono: choisis.length < 2 } } }),
    colonnes: [
      colonne("station", t("station"), (l) => l.station ?? ""),
      colonne("cpu", t("cpu"), (l) => l.cpu ?? "", { defaut: false }),
      colonne("chassis", t("col_chassis"), (l) => l.chassis ?? ""),
      colonne("emplacement", t("col_emplacement"), (l) => l.emplacement ?? ""),
      colonne("carte", t("col_carte"), (l) => l.carte, { rendu: lienCarte }),
      colonne("point", t("point"), (l) => l.point ?? ""),
      colonne("type", t("signal"), (l) => l.type ?? ""),
      colonne("adresse", t("adresse"), (l) => l.adresse ?? ""),
      colonne("mnemonique", t("mnemonique"), (l) => l.mnemonique ?? ""),
      colonne("texte", t("texte_fonction"), (l) => l.texte ?? ""),
      colonne("voie", t("col_voie"), (l) => l.voie ?? ""),
      colonne("cibles", t("raccordement"), (l) => l.cibles.join(", ")),
      colonne("pages", t("col_pages"), (l) => l.pages.join(" "), { defaut: false }),
    ],
    actions: [
      { texte: t("mnemoniques_auto"), ecriture: true, faire: (ids) => mnemoniquesAutomatiques(ids) },
      { texte: t("deplacer_es"), ecriture: true, faire: (ids) => deplacerEs(ids) },
    ],
  });
}

/** Saisie d'un point automate depuis le navigateur : adresse, mnémonique, texte de fonction, voie. */
async function modifierPointAutomate(l) {
  const v = await saisir({ titre: `${t("modifier_point_automate")} ${l.repere}`, champs: [
    { nom: "adresse", libelle: t("adresse"), valeur: l.adresse ?? "" },
    { nom: "mnemonique", libelle: t("mnemonique"), valeur: l.mnemonique ?? "" },
    { nom: "texte", libelle: t("texte_fonction"), valeur: l.texte ?? "" },
    { nom: "voie", libelle: t("voie"), valeur: l.voie ?? "" }] });
  if (v === null) return;
  if (await ecrire(`/points_automate/${l.id}`, "PATCH", v)) await afficherAutomates();
}

/** Mnémoniques par suivi des cibles (EPLAN : symbolische Adresse automatisch) : des points choisis, sinon de tous. */
async function mnemoniquesAutomatiques(ids = []) {
  const jetons = Object.fromEntries(["nom", "identifiant", "repere", "point", "adresse", "carte"].map((k) => [k, `{${k}}`]));
  const v = await saisir({ titre: t("mnemoniques_auto"), champs: [
    { nom: "format", libelle: t("format_mnemonique", jetons), valeur: lireMemo("tableau.format_mnemonique") || "{nom}", requis: true },
    { nom: "remplacer", libelle: t("remplacer_mnemoniques"), type: "case", valeur: false }] });
  if (v === null) return;
  ecrireMemo("tableau.format_mnemonique", v.format);
  const r = await ecrire(`/projets/${etat.projet}/mnemoniques_automatiques`, "POST",
                         { points: ids, format: v.format, remplacer: !!v.remplacer });
  if (!r) return;
  message(() => t("mnemoniques_auto_rapport", { a: r.appliques.length, i: r.ignores.length, c: r.conflits.length })
    + (r.conflits.length ? `\n${r.conflits.map((c) => `${c.point}${dp()}${c.mnemonique} (${c.autre})`).join("\n")}` : ""), r.conflits.length > 0);
  await afficherAutomates();
  if ($("#automate").open) await afficherAutomate();
}

/** Déplacer les E/S (« SPS-Ein-/Ausgänge verschieben ») : deux points choisis s'échangent ; un seul, la cible se choisit
 *  parmi les points de même type de signal (toute la voie au choix). */
async function deplacerEs(ids) {
  const points = etat.pointsAutomate || [];
  const source = points.find((p) => p.id === ids[0]);
  if (!source) { message(() => t("choisir_un_point"), true); return; }
  let cible = ids[1];
  let voie = false;
  if (!cible) {
    const options = points.filter((p) => p.id !== source.id && p.type === source.type)
      .map((p) => ({ valeur: p.id, libelle: `${p.repere}${p.adresse ? " " + p.adresse : ""}${p.mnemonique ? " · " + p.mnemonique : ""}` }));
    if (!options.length) { message(() => t("aucun_point_compatible"), true); return; }
    const v = await saisir({ titre: `${t("deplacer_es")} ${source.repere}`, champs: [
      { nom: "cible", libelle: t("point_cible"), type: "liste", valeur: options[0].valeur, options },
      { nom: "voie", libelle: t("toute_la_voie"), type: "case", valeur: false }] });
    if (v === null) return;
    cible = v.cible;
    voie = !!v.voie;
  }
  const r = await ecrire(`/projets/${etat.projet}/deplacer_points_automate`, "POST", { source: source.id, cible, voie });
  if (!r) return;
  message(() => t("es_deplacees", { n: r.paires.length }));
  await recharger();
}

/** Liste d'affectation pour le logiciel d'automate : SDF, SEQ, ASC (STEP 7) ou csv, du projet entier. */
async function exporterAffectation() {
  const v = await saisir({ titre: t("a_exporter_affectation"), champs: [
    { nom: "format", libelle: t("format_fichier"), type: "liste", valeur: lireMemo("tableau.format_affectation") || "sdf",
      options: ["sdf", "seq", "asc", "csv"].map((x) => ({ valeur: x, libelle: x.toUpperCase() })) }] });
  if (v === null) return;
  ecrireMemo("tableau.format_affectation", v.format);
  window.location.href = `/projets/${etat.projet}/liste_affectation?format=${v.format}`;
}

/** Import (synchronisation) d'une liste d'affectation : rapprochement par adresse ; la simulation montre d'abord le
 *  rapport, les conflits demandent confirmation (écrire ce qui s'applique). */
async function importerAffectation(fichier) {
  if (!etat.projet || !fichier) return;
  if (!etat.ecriture) { message(() => t("lecture_refusee"), true); return; }
  const octets = new Uint8Array(await fichier.arrayBuffer());
  let bin = "";
  for (let i = 0; i < octets.length; i += 0x8000) bin += String.fromCharCode(...octets.subarray(i, i + 0x8000));
  const corps = { contenu_base64: btoa(bin), nom: fichier.name };
  let r;
  try { r = await api(`/projets/${etat.projet}/mnemoniques`, { method: "POST", body: { ...corps, simuler: true } }); }
  catch (e) { message(e.message, true); return; }
  const bilan = t("affectation_importee", { a: r.appliques.length, i: r.ignores.length, c: r.conflits.length });
  if (!r.appliques.length) { message(bilan, r.conflits.length > 0); return; }
  const details = r.conflits.map((c) => `${c.adresse || "-"}${dp()}${c.motif}`).join("\n");
  if (!(await confirmer(r.conflits.length ? `${bilan}\n${details}\n${t("affectation_conflits")}` : bilan))) return;
  const fin = await ecrire(`/projets/${etat.projet}/mnemoniques`, "POST", { ...corps, forcer: true });
  if (fin) { message(() => t("affectation_importee", { a: fin.appliques.length, i: fin.ignores.length, c: fin.conflits.length })); await recharger(); }
}

/** Libellé d'un système de bus (« PROFINET »), comme dans la saisie ; à défaut son code. */
function libelleSystemeBus(code) {
  if (!code) return "";
  const x = (etat.bus?.systemes || []).find((y) => y.code === code);
  return (x && texteLangue(x.libelle)) || code;
}

async function relierPorts(ids) {
  if (ids.length !== 2) { message(() => t("relier_deux_ports"), true); return; }
  const v = await saisir({ titre: t("relier_ports"), champs: [
    { nom: "cable", libelle: t("col_cable_bus"), type: "liste", valeur: "",
      options: [{ valeur: "", libelle: t("aucun_cable") }, ...etat.bus.cables.map((c) => ({ valeur: c.id, libelle: c.repere }))] }] });
  if (v === null) return;
  if (await ecrire(`/projets/${etat.projet}/liaisons_bus`, "POST", { a: ids[0], b: ids[1], cable: v.cable || null })) await afficherBus();
}

async function delierPorts(ids, lignes) {
  const liaisons = new Set(lignes.filter((l) => ids.includes(l.id)).flatMap((l) => l.relie_a.map((x) => x.liaison))
    .filter(Boolean));
  if (!liaisons.size) { message(() => t("aucune_liaison_bus"), true); return; }
  if (!(await confirmer(t("delier_confirmer", { n: liaisons.size })))) return;
  for (const id of liaisons) if (!(await ecrire(`/liaisons_bus/${id}`, "DELETE"))) break;
  await afficherBus();
}

async function modifierPortBus(l) {
  const s = l.saisi ?? l;  // données saisies sur le port (sans celles du port principal de son interface)
  const v = await saisir({ titre: `${t("donnees_bus")} ${l.repere}`, champs: [
    { nom: "bus", libelle: t("bus"), valeur: s.bus ?? "" },
    { nom: "systeme", libelle: t("systeme_bus"), type: "liste", valeur: s.systeme ?? "",
      options: [{ valeur: "", libelle: "—" }, ...etat.bus.systemes.map((x) => ({ valeur: x.code, libelle: texteLangue(x.libelle) || x.code }))] },
    { nom: "adresse_station", libelle: t("adresse_station"), valeur: s.adresse_station ?? "" },
    { nom: "reseau_physique", libelle: t("reseau_physique"), valeur: s.reseau_physique ?? "" },
    { nom: "interface", libelle: t("interface_bus"), valeur: s.interface ?? "" },
    { nom: "principal", libelle: t("port_principal"), type: "case", valeur: !!s.principal },
    { nom: "sens", libelle: t("sens_port"), type: "liste", valeur: s.sens ?? "",
      options: [{ valeur: "", libelle: t("sens_aucun") }, { valeur: "entree", libelle: t("sens_entree") }, { valeur: "sortie", libelle: t("sens_sortie") }] },
    { nom: "maitre", libelle: t("maitre_bus"), type: "case", valeur: !!s.maitre }] });
  if (v === null) return;
  if (await ecrire(`/points_automate/${l.id}`, "PATCH", v)) await afficherBus();
}

async function afficherPotentiels() {
  const liste = await chargerListe(`/projets/${etat.projet}/potentiels`);
  if (!liste) { $("#potentiels").replaceChildren(); return; }
  const colonnes = [
    colonne("nom", t("col_nom"), (p) => p.nom, { rendu: (p, td) => {
      td.innerHTML = '<span class="repere"></span>';
      td.firstChild.textContent = p.nom;
      if (p.couleur) {
        const c = document.createElement("span");
        c.className = "couleur";
        c.textContent = p.couleur;
        td.append(c);
      }
    } }),
    colonne("tension", t("col_tension"), (p) => p.tension),
    colonne("nature", t("nature"), (p) => p.nature, { defaut: false }),
    colonne("role", t("col_role"), (p) => p.role),
    colonne("couleur", t("col_couleur"), (p) => p.couleur, { defaut: false }),
    colonne("section", t("col_section"), (p) => p.section, { defaut: false }),
    colonne("bornes", t("col_bornes"), (p) => p.bornes.length),
    colonne("liste_bornes", t("col_liste_bornes"), (p) => p.bornes.map((b) => b.designation).join(", "), { defaut: false }),
    colonne("sources", t("col_sources"), (p) => p.sources.join(", "), { defaut: false }),
    colonne("pages", t("col_pages"), (p) => p.pages.map((x) => x.nom_page).join(" "), { rendu: cellulePages((p) => p.pages) }),
  ];
  if (etat.ecriture) {
    colonnes.push(colonne("modifier", "", null, { fixe: true, classe: "ecriture", rendu: (p, td) => {
      const b = bouton("✎", () => modifierPotentiel(p), t("modifier_potentiel"));
      b.classList.add("modifier-potentiel");
      td.append(b);
    } }));
  }
  vueListe({ nav: "potentiels", hote: $("#potentiels"), lignes: liste, id: (p) => String(p.numero), vide: "aucun_potentiel",
             ouvrir: (p) => etat.ecriture && modifierPotentiel(p), colonnes,
             menu: (choisis, p) => ({ type: "potentiel", objet: { type: "potentiel", ligne: p, potentiel: p.numero, nomPotentiel: p.nom,
                                      entete: { titre: p.nom, sous: [t("potentiel_court"), p.tension, p.role].filter(Boolean).join(" · ") } } }) });
}

// Modification d'un potentiel depuis le navigateur, comme EPLAN : nom, type, couleur, section, écrits sur ses
// points de définition de potentiel (un point est posé sur sa première liaison s'il n'en a pas).
async function modifierPotentiel(p) {
  const actuels = { nom: p.definitions.length ? p.nom : "", tension: p.tension, role: p.role, nature: p.nature,
                    couleur: p.couleur, section: p.section };
  const v = await saisir({ titre: `${t("modifier_potentiel")} ${p.nom}`, champs: champsPotentiel(actuels, "pot_type") });
  if (v === null) return;
  const valeurs = {};
  for (const [champ, x] of Object.entries(v)) if (x !== String(actuels[champ] ?? "")) valeurs[champ] = x;
  if (!Object.keys(valeurs).length) return;
  if (await ecrire(`/projets/${etat.projet}/potentiels/${p.numero}`, "PATCH", valeurs)) await afficherPotentiels();
}

/** Champs d'un potentiel (pose d'une définition, navigateur des potentiels) : nature et rôle en listes. */
function champsPotentiel(v = {}, cleRole = "pot_role") {
  return [
    { nom: "nom", libelle: t("pot_nom"), valeur: v.nom ?? "" },
    { nom: "tension", libelle: t("pot_tension"), valeur: v.tension ?? "", suggestions: ["24VDC", "+24VDC", "230VAC", "400VAC", "0V"] },
    { nom: "nature", libelle: t("pot_nature"), type: "liste", valeur: v.nature ?? "",
      options: [{ valeur: "", libelle: "—" }, { valeur: "AC" }, { valeur: "DC" }] },
    { nom: "role", libelle: t(cleRole), valeur: v.role ?? "", suggestions: ROLES_POTENTIEL },
    { nom: "couleur", libelle: t("pot_couleur"), valeur: v.couleur ?? "", codes: couleursNommees() },
    { nom: "section", libelle: t("pot_section"), type: "nombre", valeur: v.section ?? "" },
  ];
}
const ROLES_POTENTIEL = ["L1", "L2", "L3", "N", "PE", "PEN", "plus", "moins", "signal"];
const COULEURS = ["BK", "BN", "RD", "OG", "YE", "GN", "BU", "VT", "GY", "WH", "PK", "GNYE"];
/** Couleurs de conducteur (codes IEC 60757) avec leur nom dans la langue de l'éditeur, pour les champs `codes` de `saisir`. */
const couleursNommees = () => COULEURS.map((c) => ({ valeur: c, libelle: t(`couleur_${c}`) }));
/** Libellé affiché d'un code (`RD` → « Rouge ») ; un code hors liste reste tel quel. */
function libelleDeCode(codes, x) {
  const o = codes.find((o) => String(o.valeur).toUpperCase() === String(x).toUpperCase());
  return o ? o.libelle : String(x);
}
/** Code d'un libellé saisi (« rouge » → `RD`, `rd` → `RD`) ; un texte hors liste reste tel quel. */
function codeDeLibelle(codes, x) {
  const o = codes.find((o) => [o.libelle, o.valeur].some((l) => String(l).toLowerCase() === x.toLowerCase()));
  return o ? o.valeur : x;
}

/** Cible de l'objet d'un message (contrôles, constats) : `=A1+S01/2.3` → la page ; un repère d'appareil, seul ou avec
 *  sa fonction (`=A1+S01-K1`, `=A1+S01-X6:3 (3)`, `=A1+FELD-B1:PE`) → une représentation, celle de la fonction nommée
 *  d'abord, puis la fonction principale, une vue d'ensemble en dernier ; sinon (appareil non placé, lieu `+S01`,
 *  projet) → le repère à filtrer dans le navigateur d'appareils. */
function cibleObjet(objet, schema) {
  const page = schema.pages.find((p) => objet === p.nom_complet || objet.startsWith(p.nom_complet + "."));
  if (page) return { page: page.id };
  const ap = (schema.appareils || []).filter((a) => objet === a.repere || objet.startsWith(a.repere + ":") || objet.startsWith(a.repere + " "))
    .sort((a, b) => b.repere.length - a.repere.length)[0];
  if (!ap) return { filtre: objet };
  const nom = objet.slice(ap.repere.length).replace(/^:/, "").replace(/\s*\(.*\)\s*$/, "").trim();
  const fonctions = ap.fonctions || [];
  const connues = (x) => (x.placements || []).filter((pl) => schema.pages.some((p) => p.id === pl.page));
  const groupe = [nom ? fonctions.filter((f) => f.nom === nom || f.nom_affiche === nom) : [],
                  fonctions.filter((f) => f.principale), fonctions]
    .map((g) => g.flatMap(connues)).find((g) => g.length);
  const pl = groupe && (groupe.find((x) => x.representation !== "vue_ensemble") || groupe[0]);
  return pl ? { placement: pl } : { filtre: ap.repere };
}

/** Va à l'objet d'un message : sa page, ou sa représentation sélectionnée (même page ou non, à chaque clic). */
async function allerVers(objet, constat = null) {
  const c = cibleObjet(objet, etat.schema);
  const cible = constat?.parametres?.cible;
  if (c.page && cible && CHEMINS[constat.parametres.cible_type]) {  // texte qui se chevauche : son symbole sélectionné
    await allerRepresentation({ page: c.page, id: cible, type: constat.parametres.cible_type });
    return;
  }
  if (c.page) await choisirPage(c.page);
  else if (c.placement) await allerRepresentation(c.placement);
  else filtrerAppareils(c.filtre);
}

// --- page ----------------------------------------------------------------------------------------

async function afficherPage(ajuster) {
  const zone = $("#page");
  if (!etat.page) {
    // État vide : une icône, ce qui manque, le geste pour en sortir (§ 8, finitions).
    const cle = etat.schema?.pages.length ? "vide_page" : "vide_projet";
    zone.innerHTML = `<p class="vide page-absente" role="status"><span class="etat-vide-icone">${icone("page_schema", 22)}</span>`
      + `<strong>${t(`${cle}_titre`)}</strong><span>${t(`${cle}_aide`)}</span></p>`;
    zone.style.transform = "";
    return;
  }
  const page = etat.page;
  const contenu = await api(`/pages/${page}.svg?editeur=true`);
  // Une autre page choisie pendant le chargement (deux messages des contrôles cliqués de suite, par exemple) :
  // la dernière choisie l'emporte, une réponse plus lente ne la remplace pas.
  if (etat.page !== page) return;
  zone.innerHTML = contenu;
  svg().addEventListener("pointerdown", appui);
  svg().addEventListener("dblclick", doubleClicPage);
  marquerSurligne();
  if (ajuster) ajusterVue();
  appliquerVue();
  if (etat.selection) marquerSelection();
  if (etat.affectation) marquerAffectation();
  marquerFautifs();
  appliquerDegagements();
  if (etat.trace2d) {  // tracé dessiné en cours : redessiné sur la page rechargée, quitté sur une autre page
    if (String(etat.trace2d.page) === String(etat.page)) dessinerTrace2d(); else choisirOutil("selection");
  }
  afficherTracesPage();
  afficherCommentaires();
}

function svg() { return $("#page svg"); }

function coordonnees(ev) {
  const s = svg();
  const p = s.createSVGPoint();
  p.x = ev.clientX; p.y = ev.clientY;
  const r = p.matrixTransform(s.getScreenCTM().inverse());
  // Accrochage à la grille (2,5 mm, ou le pas choisi : un multiple, que le serveur garde) ; implantation : repère de la page.
  const d = surImplantation() ? 2.5 : pasGrille();
  return [Math.round(r.x / d) * d, Math.round(r.y / d) * d];
}

function ajusterVue() {
  const s = svg();
  if (!s) return;
  const zone = $("#zone").getBoundingClientRect();
  const vb = s.viewBox.baseVal;
  // Fenêtre très étroite (ou zone masquée) : un zoom minimum, jamais nul ni négatif.
  etat.zoom = Math.min(ZOOM_MAX, Math.max(ZOOM_MIN, Math.min((zone.width - 40) / vb.width, (zone.height - 40) / vb.height)));
  etat.decalage = [(zone.width - vb.width * etat.zoom) / 2, (zone.height - vb.height * etat.zoom) / 2];
}

function appliquerVue() {
  const s = svg();
  if (!s) return;
  const vb = s.viewBox.baseVal;
  s.setAttribute("width", vb.width);
  s.setAttribute("height", vb.height);
  $("#page").style.transform = `translate(${etat.decalage[0]}px, ${etat.decalage[1]}px) scale(${etat.zoom})`;
  afficherZoom();
  dessinerGrille();
}

function zoomer(facteur, cx, cy) {
  const zone = $("#zone").getBoundingClientRect();
  cx ??= zone.width / 2; cy ??= zone.height / 2;
  const [dx, dy] = etat.decalage;
  facteur = Math.min(ZOOM_MAX, Math.max(ZOOM_MIN, etat.zoom * facteur)) / etat.zoom;
  etat.decalage = [cx - (cx - dx) * facteur, cy - (cy - dy) * facteur];
  etat.zoom *= facteur;
  appliquerVue();
}

// --- outils ---------------------------------------------------------------------------------------

function directionsOutil() {
  if (etat.outil === "interruption" || etat.outil === "boite_noire") return [tourner(etat.outil === "boite_noire" ? "haut" : "gauche", etat.rotation)];
  return (BASE_LIAISON[etat.outil] || []).map((d) => tourner(d, etat.rotation));
}

function aide() {
  const d = directionsOutil().map((x) => t(x)).join(" + ");
  const verrou = etat.ecriture && verrouAutre();
  const base = verrou ? t("page_verrouillee", { q: verrou.detenteur, h: heureLocale(verrou.pris_le) }) + " · " + t("aide_page_verrouillee")
    : !etat.ecriture ? t("aide_lecture") : etat.outil === "placer" && etat.fonction?.macro
    ? t("aide_placer_macro", { f: etat.fonction.libelle, m: etat.fonction.macro, r: etat.rotation })
      + t("miroir_macro_aide", { m: t(etat.fonction.miroir ? "oui" : "non") })
    : etat.outil === "placer" && etat.fonction?.nouveau
    ? t("aide_poser_symbole", { f: etat.fonction.libelle, v: etat.variante, va: (etat.fonction.variantes || ["A"]).join(" ") })
    : etat.outil === "placer"
    ? t("aide_placer", { f: etat.fonction?.libelle, v: etat.variante, va: (etat.fonction?.variantes || ["A"]).join(" ") })
    : etat.affectation ? t("aide_affectation_bord", { b: etat.affectation.nom, n: etat.affectation.objets.size })
    : etat.outil === "coller" ? t("aide_coller", { n: etat.collage?.extrait?.objets ?? 0 })
      + (etat.collage?.choix ? " · " + t(`insertion_${etat.collage.choix.mode}`) : "")
    : etat.outil === "macro" ? t("aide_macro", { m: nomMacro(etat.macro?.code) }) + " · "
      + t("rotation_macro", { r: ((etat.macro?.rotation || 0) + etat.rotation) % 360 })
      + t("miroir_macro_aide", { m: t(etat.macro?.miroir ? "oui" : "non") })
    : etat.outil === "boite_noire" ? (etat.fonction ? t("aide_boite_noire", { f: etat.fonction.libelle, d }) : t("aide_boite_noire_vide"))
    : etat.outil === "cable" ? (etat.cable ? t(etat.debutCable ? "aide_cable_fin" : "aide_cable", { c: repereCable() }) : t("aide_cable_vide"))
    : etat.outil === "ligne_liaison" ? t(etat.debutCable ? "aide_ligne_liaison_fin" : "aide_ligne_liaison")
    : etat.outil === "blindage" ? (etat.cable ? t(etat.debutCable ? "aide_blindage_fin" : "aide_blindage", { c: repereCable() }) : t("aide_cable_vide"))
    : etat.outil === "implanter" ? t(cleAideImplanter(etat.aPlacer?.fixation), { f: etat.aPlacer?.libelle, d: `${nombreSaisi(etat.aPlacer?.largeur)} × ${nombreSaisi(etat.aPlacer?.hauteur)}` })
    : ["rail", "goulotte", "chemin"].includes(etat.outil) ? t(`aide_${etat.outil}`, { d: t(etat.rotation % 180 ? "vertical" : "horizontal") })
    : etat.outil === "bord_macro" ? t(etat.dessin?.fin ? "aide_bord_macro_insertion" : "aide_bord_macro")
    : etat.outil === "reprise" && etat.reprise ? t("aide_reprise") + t("reprise_gardee", { s: etat.reprise.symbole })
    : t(`aide_${etat.outil}`, { d }) + (etat.outil === "selection" ? t("aide_selection_noeud") + t("aide_selection_bn") + t("aide_selection_dessin") + t("aide_selection_bord")
      + (pageCourante()?.type === "implantation" ? t("aide_selection_impl") : "") : "");
  // Schéma : repères d'alignement des points de connexion et aimant, pendant la pose et le déplacement.
  const ecrit = etat.ecriture && !verrou;
  const complet = base + (ecrit && poseSchemaAimantee() ? " · " + t("aide_reperes_schema") : "")
    + (ecrit && etat.outil === "selection" && pageSchema(pageCourante()) ? t("aide_selection_schema") : "");
  $("#aide").textContent = aideCourte(complet);
  $("#aide").dataset.complet = complet;  // l'aide entière : bulle de l'outil (barre d'état), F1 pour le guide
  afficherOutilEtat();
}

/** Aide de la barre d'état réduite à l'essentiel : les deux premières indications du mode, « Échap annule » s'il y est,
 *  puis « F1 : aide » ; la liste entière des touches reste dans la bulle de l'outil et le guide (F1). */
function aideCourte(complet) {
  const parts = complet.split(" · ");
  if (parts.length <= 3) return complet;
  const echap = parts.slice(2).find((x) => x.startsWith(texteTouche("Escape")));
  return [...parts.slice(0, 2), ...(echap ? [echap] : []), t("aide_f1")].join(" · ");
}

function choisirOutil(outil) {
  if (!ecriturePage() && outil !== "selection") outil = "selection";
  finirTrace2d();  // tracé dessiné de la page : quitté (ou recommencé, outil choisi de nouveau)
  if (outil !== etat.outil) etat.rotation = 0;
  etat.outil = outil;
  if (outil !== "selection" && etat.affectation) { etat.affectation = null; marquerAffectation(); }
  if (!OUTILS_FONCTION.includes(outil)) etat.fonction = null;
  etat.reprise = null;  // reprise du repère : réarmée, ses réglages sont redemandés
  if (outil !== "macro") etat.macro = null;
  if (outil !== "coller") etat.collage = null;
  if (outil !== "implanter") etat.aPlacer = null;
  etat.debutCable = null;
  etat.coudes = [];
  etat.dessin = null;
  document.body.className = document.body.className.replace(/\boutil-\S+/g, "").trim() + ` outil-${outil}`;
  actualiserBarreOutils();
  effacerFantome();
  aide();
  afficherAppareils();
  afficherImplantation();
  if (outil === "trace") commencerTrace2d().catch((e) => { message(e.message, true); choisirOutil("selection"); });
  // Outil de pose d'implantation : R et Tab agissent sur la page (l'objet à poser suit le pointeur), comme un placement armé.
  if (OUTILS_AIMANT.includes(outil) && surImplantation()) focaliserPage();
}

/** Page verrouillée par un autre : rien ne s'y pose (message nommant le détenteur). */
function pageLibre() {
  const v = etat.ecriture && verrouAutre();
  if (v) message(() => t("page_verrouillee", { q: v.detenteur, h: heureLocale(v.pris_le) }), true);
  return ecriturePage();
}

async function armerPlacement(ap, f, outil = "placer") {
  if (!pageLibre()) return;
  // Sélection de symboles (Symbolauswahl d'EPLAN) : les symboles de la fonction et les macros de symbole proposées.
  const symboles = symbolesPage(f);
  let symbole = null, macro = null;
  if (outil === "placer" && (symboles.length > 1 || (f.macros || []).length)) {
    const v = await saisir({ titre: t("selection_symboles"), champs: [{ nom: "choix", libelle: t("symbole"), type: "liste",
      valeur: symboles[0]?.code || `macro:${f.macros[0].code}`,
      options: [...symboles.map((sy) => ({ valeur: sy.code, libelle: libelleSymbole(sy) })),
                ...(f.macros || []).map((m) => ({ valeur: `macro:${m.code}`,
                                                 libelle: t("macro_symbole", { m: texteLangue(m.nom) || m.code }) }))] }] });
    if (v === null) return;
    if (v.choix.startsWith("macro:")) macro = v.choix.slice(6); else symbole = v.choix;
  }
  choisirOutil(outil);
  etat.fonction = { id: f.id, appareil: ap.id, libelle: `${ap.repere}${f.designation ? ":" + f.designation : ""} ${nomAffiche(f)}`, points: f.points || [],
                    type: f.type,  // boîte d'automate : ses points sont les fonctions de la carte, pas de points libres demandés
                    symbole, macro, variantes: (symboles.find((sy) => sy.code === symbole) || symboles[0])?.variantes || ["A"] };
  etat.variante = "A";
  aide();
  afficherAppareils();
  focaliserPage();  // le symbole suit le pointeur sur la page : Tab, R, M s'y appliquent (armé depuis un navigateur)
}

/** Focus sur la zone de dessin (clic sur la page, placement armé) : ses touches s'appliquent (`focusSurPage`). */
function focaliserPage() {
  const z = $("#zone");
  if (z && document.activeElement !== z && !z.closest("[hidden]")) z.focus({ preventScroll: true });
}

function armerBoiteNoire(ap, f) { armerPlacement(ap, f, "boite_noire"); }

// --- pose « symbole d'abord » et centre d'insertion (Einfügezentrum d'EPLAN) ----------------------------------------
// On choisit un symbole (ou un article) dans le centre d'insertion, on clique sur la page : la boîte de propriétés
// s'ouvre avec le repère proposé par la numérotation en ligne (`GET /pages/{id}/repere_propose`), modifiable, et le
// texte de fonction ; à la validation, appareil, fonction et symbole sont créés en une écriture (un seul Ctrl+Z).
// L'outil reste armé : chaque clic pose le même symbole avec le repère suivant ; Échap termine (pose en série).

/** Corps commun de la pose d'essai et de la pose : symbole et/ou article. */
const corpsNouveau = (f) => ({ ...(f.symbole ? { symbole: f.symbole } : {}), ...(f.article ? { article: f.article } : {}) });

/** Arme la pose d'un symbole (ou d'un article) sans appareil préalable, sur la page de schéma courante. */
function armerSymbole({ symbole = null, article = null, libelle = "", variantes = ["A"] }) {
  if (!pageSchema(pageCourante())) { message(() => t("ci_page_schema"), true); return; }
  if (!pageLibre()) return;
  choisirOutil("placer");
  etat.fonction = { nouveau: true, symbole, article, libelle, variantes: variantes.length ? variantes : ["A"], points: [] };
  etat.variante = etat.fonction.variantes[0];
  aide();
  focaliserPage();
}

/** Clic sur la page avec un symbole armé : propriétés (repère proposé, texte de fonction), puis la pose. Annuler la
 *  boîte ne pose rien et garde l'outil armé. */
async function poserNouveau(x, y) {
  const f = etat.fonction;
  let prop = {};
  try {
    prop = await api(`/pages/${etat.page}/repere_propose?${new URLSearchParams({ x, y, ...corpsNouveau(f) })}`);
  } catch { prop = {}; }
  const v = await saisir({ titre: t("ci_proprietes", { s: f.libelle }), texte: prop.raison || "", champs: [
    { nom: "repere", libelle: t("ci_repere"), valeur: prop.repere || "", requis: true, aide: t("ci_repere_aide") },
    { nom: "texte", libelle: t("ci_texte_fonction"), valeur: "" }] });
  if (v === null || etat.fonction !== f) return;
  const r = await ecrire(`/pages/${etat.page}/placements`, "POST",
                         { x, y, variante: etat.variante, repere: v.repere, ...(v.texte ? { texte: v.texte } : {}), ...corpsNouveau(f) });
  if (r) {
    etat.selection = { type: "placement", id: r.id };
    marquerSelection();
    message(() => t("ci_pose", { r: v.repere }));
  }
  aide();
}

const MEMO_FAVORIS = "tableau.favoris_insertion";

function favorisInsertion() {
  try {
    const l = JSON.parse(lireMemo(MEMO_FAVORIS) || "[]");
    return new Set(Array.isArray(l) ? l : []);
  } catch { return new Set(); }
}

function basculerFavori(cle) {
  const f = favorisInsertion();
  if (f.has(cle)) f.delete(cle); else f.add(cle);
  ecrireMemo(MEMO_FAVORIS, JSON.stringify([...f]));
  afficherCentreInsertion();
}

/** Articles du profil pour le centre d'insertion (chargés une fois par profil). */
async function articlesProfil() {
  if (etat.articlesProfil?.profil !== etat.profil) {
    let liste = [];
    try { liste = etat.profil ? await api(`/profils/${etat.profil}/articles?limite=500`) : []; } catch { liste = []; }
    etat.articlesProfil = { profil: etat.profil, liste };
  }
  return etat.articlesProfil.liste;
}

/** Éléments du centre d'insertion : { cle (genre:code), genre, code, libelle, categorie, …ce qu'il faut pour poser }.
 *  Symboles : ceux de la bibliothèque de la page courante (multipolaire, unifilaire, vue d'ensemble), classés par
 *  définition de fonction ; articles : par catégorie ; macros : par type. */
function elementsCentre() {
  const type = pageCourante()?.type;
  const voulues = type === "unifilaire" ? ["unifilaire"] : type === "vue_ensemble" ? ["vue_ensemble", "multipolaire"] : ["multipolaire"];
  const symboles = (etat.symbolesProfil?.profil === etat.profil ? etat.symbolesProfil.liste : [])
    .filter((sy) => voulues.includes(sy.representation || "multipolaire"))
    .map((sy) => ({ cle: `symbole:${sy.code}`, genre: "symboles", code: sy.code, libelle: libelleSymbole(sy),
                    categorie: texteLangue(sy.definition_libelle) || sy.definition || "", variantes: sy.variantes || ["A"] }));
  const articles = (etat.articlesProfil?.profil === etat.profil ? etat.articlesProfil.liste : [])
    .map((a) => ({ cle: `article:${a.cle}`, genre: "articles", code: a.cle,
                   libelle: texteLangue(a.designation) ? `${texteLangue(a.designation)} (${a.cle})` : a.cle,
                   categorie: (a.categorie || "").split("/")[0] }));
  const macros = (etat.macros || []).map((m) => ({ cle: `macro:${m.code}`, genre: "macros", code: m.code,
                                                   libelle: texteLangue(m.nom) ? `${texteLangue(m.nom)} (${m.code})` : m.code,
                                                   categorie: t(m.type === "page" ? "macro_page" : "macro_fenetre") }));
  return [...symboles, ...articles, ...macros];
}

/** Liste du centre d'insertion, filtrée par genre, catégorie et texte cherché (nom, code, catégorie). */
function afficherCentreInsertion() {
  const ul = $("#ci-liste");
  if (!ul) return;
  const genre = $("#ci-genre").value || "symboles";
  const favoris = favorisInsertion();
  const tous = elementsCentre();
  const duGenre = genre === "favoris" ? tous.filter((e) => favoris.has(e.cle)) : genre === "tout" ? tous : tous.filter((e) => e.genre === genre);
  // Catégories du genre choisi (liste refaite quand elles changent, le choix gardé).
  const choix = $("#ci-categorie"), garde = choix.value;
  const categories = [...new Set(duGenre.map((e) => e.categorie).filter(Boolean))].sort((a, b) => a.localeCompare(b));
  const cle = [genre, etat.langue, ...categories].join("\n");
  if (choix.dataset.cle !== cle) {
    choix.replaceChildren(new Option(t("ci_toutes"), ""), ...categories.map((c) => new Option(c, c)));
    choix.value = categories.includes(garde) ? garde : "";
    choix.dataset.cle = cle;
  }
  // Recherche avec opérateurs, comme l'Einfügezentrum d'EPLAN (recherche_insertion.js) : espace ET, | OU, -mot NON,
  // * et ? jokers, "terme exact" ; casse et accents ignorés.
  const convient = compilerRecherche($("#ci-filtre").value);
  const liste = duGenre.filter((e) => (!choix.value || e.categorie === choix.value) && convient(`${e.libelle} ${e.code} ${e.categorie}`));
  ul.replaceChildren();
  for (const e of liste) {
    const li = document.createElement("li");
    li.setAttribute("role", "option");
    li.tabIndex = 0;
    li.dataset.cle = e.cle;
    const etoile = document.createElement("button");
    etoile.type = "button";
    etoile.className = "ci-favori";
    etoile.textContent = favoris.has(e.cle) ? "★" : "☆";
    etoile.setAttribute("aria-pressed", String(favoris.has(e.cle)));
    etoile.setAttribute("aria-label", t("ci_favori"));
    etoile.title = t("ci_favori");
    etoile.onclick = (ev) => { ev.stopPropagation(); basculerFavori(e.cle); };
    const nom = document.createElement("span");
    nom.textContent = e.libelle;
    const cat = document.createElement("small");
    cat.textContent = genre === "favoris" || genre === "tout" ? `${t(`ci_${e.genre}`)} · ${e.categorie}` : e.categorie;
    li.append(etoile, nom, cat);
    // Glisser sur la page (E-04-003) : le symbole ou l'article s'y pose sous le pointeur, puis l'outil reste armé.
    li.draggable = true;
    li.ondragstart = (ev) => {
      ev.dataTransfer.setData(MIME_GLISSER, JSON.stringify({ genre: "insertion", cle: e.cle }));
      ev.dataTransfer.effectAllowed = "copy";
    };
    li.onclick = () => lancerInsertion(e);
    li.onkeydown = (ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); lancerInsertion(e); } };
    ul.append(li);
  }
  if (!liste.length) {
    const li = document.createElement("li");
    li.className = "vide";
    li.textContent = t("ci_vide");
    ul.append(li);
  }
}

/** Lance la pose de l'élément choisi : symbole → pose d'abord ; article → appareil créé avec l'article à la pose ;
 *  macro → l'insertion de macro existante (onglet Macros). */
async function lancerInsertion(e) {
  if (!etat.ecriture) { message(() => t("lecture_refusee"), true); return; }
  if (e.genre === "macros") {
    $("#ma-macro").value = e.code;
    choisirMacro();
    await armerMacro();
    return;
  }
  armerSymbole(e.genre === "symboles" ? { symbole: e.code, libelle: e.libelle, variantes: e.variantes }
    : { article: e.code, libelle: e.libelle });
}

/** Symboles et articles du profil chargés (une fois par profil), puis la liste du centre d'insertion. */
async function chargerCentreInsertion() {
  await Promise.all([symbolesProfil(), articlesProfil()]);
  afficherCentreInsertion();
}

/** Ouvre le centre d'insertion (onglet du panneau gauche), sur un genre s'il est donné. */
async function ouvrirCentreInsertion(genre = null) {
  if (genre) $("#ci-genre").value = genre;
  montrerOnglet("insertion", "#ci-filtre");
  await chargerCentreInsertion();
}

function brancherCentreInsertion() {
  $("#ci-filtre").addEventListener("input", afficherCentreInsertion);
  $("#ci-genre").onchange = afficherCentreInsertion;
  $("#ci-categorie").onchange = afficherCentreInsertion;
  $("#onglet-insertion").addEventListener("click", () => chargerCentreInsertion().catch(() => {}));
  // Flèche bas depuis la recherche : la liste ; flèches dans la liste : élément suivant ou précédent.
  $("#ci-filtre").addEventListener("keydown", (ev) => {
    if (ev.key === "ArrowDown") { ev.preventDefault(); $("#ci-liste li[tabindex]")?.focus(); }
  });
  $("#ci-liste").addEventListener("keydown", (ev) => {
    const li = ev.target.closest?.("li");
    if (!li || !["ArrowDown", "ArrowUp"].includes(ev.key)) return;
    ev.preventDefault();
    (ev.key === "ArrowDown" ? li.nextElementSibling : li.previousElementSibling)?.focus();
  });
}

function cible(ev) {
  const objet = ev.target.closest("[data-type]");
  return { objet, type: objet?.dataset.type, id: objet?.dataset.id };
}

// Aperçu de l'objet à poser, sous le pointeur.
function effacerFantome() { svg()?.querySelectorAll(".fantome, g.reperes-aimant").forEach((e) => e.remove()); }

function fantome(ev) {
  const s = svg();
  if (ev?.clientX !== undefined) fantome.dernier = ev;
  if (s && ev?.clientX !== undefined && poseAimantee()) {  // implantation : aperçu accroché (aimant), repères et cotes
    effacerFantome();
    dessinerPose(calculerPose(ev));
    return;
  }
  if (!s || !ev || !OUTILS_POSE.includes(etat.outil)) return;
  effacerFantome();
  const pose = poseSchema(ev);  // schéma : point d'insertion accroché (aimant), points posés et repères d'alignement
  const [x, y] = pose ? [pose.x, pose.y] : coordonnees(ev);
  const g = document.createElementNS(NS, "g");
  g.setAttribute("class", "fantome");
  if (etat.outil === "coller") { apercuCollage(ev, s, g, x, y); return; }
  g.style.stroke = "var(--selection)";  // l'objet à poser, de la couleur de la sélection (editeur.css)
  g.setAttribute("stroke-width", ".35");
  g.setAttribute("fill", "none");
  const bras = { droite: [5, 0], gauche: [-5, 0], bas: [0, 5], haut: [0, -5] };
  const e = echellePage();
  if (etat.outil === "implanter" && etat.aPlacer && e) {
    const [px, py] = coordonneesPage(ev);
    const [w, h] = [etat.aPlacer.largeur / e, etat.aPlacer.hauteur / e];
    g.innerHTML = `<rect x="${px - w / 2}" y="${py - h / 2}" width="${w}" height="${h}"/>`;
    s.append(g);
    return;
  }
  if (etat.outil === "bord_macro" && etat.dessin) {  // bord, puis point d'insertion (croix cerclée)
    const [x1, y1] = etat.dessin.debut;
    const [x2, y2] = etat.dessin.fin || [x, y];
    g.setAttribute("stroke", "#0a7a3e");
    g.innerHTML = `<rect x="${Math.min(x1, x2)}" y="${Math.min(y1, y2)}" width="${Math.abs(x2 - x1)}" height="${Math.abs(y2 - y1)}" stroke-dasharray="4 1 1 1"/>`
      + (etat.dessin.fin ? `<circle cx="${x}" cy="${y}" r="1.2"/><line x1="${x - 2}" y1="${y}" x2="${x + 2}" y2="${y}"/><line x1="${x}" y1="${y - 2}" x2="${x}" y2="${y + 2}"/>` : "");
    s.append(g);
    return;
  }
  if (["commentaire_rectangle", "commentaire_polygone"].includes(etat.outil) && etat.dessin) {
    const [x1, y1] = etat.dessin.debut;
    g.setAttribute("stroke", "#c77700");
    g.innerHTML = etat.outil === "commentaire_rectangle"
      ? `<rect x="${Math.min(x1, x)}" y="${Math.min(y1, y)}" width="${Math.abs(x - x1)}" height="${Math.abs(y - y1)}" stroke-dasharray="2 1"/>`
      : `<polyline points="${[...etat.dessin.points, [x, y], [x1, y1]].map(([px, py]) => `${px},${py}`).join(" ")}" stroke-dasharray="2 1"/>`;
    s.append(g);
    return;
  }
  if (OUTILS_DESSIN.includes(etat.outil) && etat.dessin) {
    const [x1, y1] = etat.dessin.debut;
    g.innerHTML = etat.outil === "rectangle" || etat.outil === "cadre_structure"
      ? `<rect x="${Math.min(x1, x)}" y="${Math.min(y1, y)}" width="${Math.abs(x - x1)}" height="${Math.abs(y - y1)}"/>`
      : etat.outil === "cercle"
      ? `<circle cx="${x1}" cy="${y1}" r="${Math.hypot(x - x1, y - y1)}"/>`
      : etat.outil === "polyligne"
      ? `<polyline points="${[...etat.dessin.points, [x, y]].map(([px, py]) => `${px},${py}`).join(" ")}" />`
      : `<line x1="${x1}" y1="${y1}" x2="${x}" y2="${y}"/>`;
    s.append(g);
    return;
  }
  let contenu = etat.outil === "boite_noire"
    ? `<rect x="${x}" y="${y}" width="20" height="20" stroke-dasharray="6 1.5 1 1.5"/>`
    : etat.outil === "ligne_liaison" && etat.debutCable
      ? `<polyline points="${[etat.debutCable, ...(etat.coudes || []), [x, y]].map(([px, py]) => `${px},${py}`).join(" ")}"/>`
    : (etat.outil === "cable" || etat.outil === "blindage") && etat.debutCable
      ? `<line x1="${etat.debutCable[0]}" y1="${etat.debutCable[1]}" x2="${x}" y2="${y}"/>`
    : directionsOutil().map((d) => `<line x1="${x}" y1="${y}" x2="${x + bras[d][0]}" y2="${y + bras[d][1]}"/>`).join("");
  if (!contenu) contenu = `<line x1="${x - 2}" y1="${y}" x2="${x + 2}" y2="${y}"/><line x1="${x}" y1="${y - 2}" x2="${x}" y2="${y + 2}"/>`;
  g.innerHTML = contenu + `<circle cx="${x}" cy="${y}" r=".8"/>`;
  s.append(g);
  if (pose) dessinerReperesSchema(pose.points, pose.reperes);
}

async function appui(ev) {
  // Alt + glisser : la vue ; pendant une pose d'implantation ou de symbole, Alt + clic pose sans aimant (bouton du
  // milieu : la vue).
  if (ev.button === 1 || (ev.button === 0 && ev.altKey && !poseAimantee() && !poseSchemaAimantee())) return panoramique(ev);
  if (ev.button !== 0) return;
  if ((ev.ctrlKey || ev.metaKey) && suivreHyperlien(ev)) return;  // Ctrl+clic sur un hyperlien, comme EPLAN
  const c = cible(ev);
  const pose = poseSchema(ev);  // schéma : le point d'insertion de l'aperçu (aimant), sinon la grille
  const [x, y] = pose ? [pose.x, pose.y] : coordonnees(ev);
  const p = `/pages/${etat.page}`;
  switch (etat.outil) {
    case "trace":  // tracé dessiné d'un fil, vu de face
      appuiTrace2d(ev);
      return;
    case "placer":
      if (etat.fonction?.nouveau) {  // symbole d'abord : propriétés, pose, et l'outil reste armé (pose en série)
        await poserNouveau(x, y);
        return;
      }
      if (etat.fonction) {
        const f = etat.fonction;
        const r = await ecrire(`${p}/placements`, "POST", f.macro  // macro de symbole : tournée par R
          ? { fonction: f.id, x, y, macro: f.macro, rotation: etat.rotation, miroir: !!f.miroir }
          : { fonction: f.id, x, y, variante: etat.variante, ...(f.symbole ? { symbole: f.symbole } : {}) });
        if (r) etat.selection = f.macro ? null : { type: "placement", id: r.id };
      }
      choisirOutil("selection");
      marquerSelection();
      return;
    case "boite_noire": {
      if (!etat.fonction) { message(() => t("aide_boite_noire_vide"), true); return; }
      const corps = { fonction: etat.fonction.id, x, y, cote: directionsOutil()[0] };
      // Sur une page de vue d'ensemble, la boîte montre les points de toutes les fonctions de l'appareil
      // (vue d'ensemble automate pour une carte : ses points de connexion automate).
      if (pageCourante()?.type === "vue_ensemble" && etat.fonction.appareil) {
        const r = await ecrire(`${p}/vue_ensemble`, "POST", { appareil: etat.fonction.appareil, x, y, cote: corps.cote });
        if (r) etat.selection = { type: "boite_noire", id: r.id };
        choisirOutil("selection");
        marquerSelection();
        return;
      }
      if (demanderPointsLibres(etat.fonction)) {  // sans modèle de fonctions : points libres
        const v = await demanderDesignations();
        if (v === null) return;
        corps.designations = v;
      }
      const r = await ecrire(`${p}/boites_noires`, "POST", corps);
      if (r) etat.selection = { type: "boite_noire", id: r.id };
      choisirOutil("selection");
      marquerSelection();
      return;
    }
    case "cable": {
      if (!etat.cable) { message(() => t("aide_cable_vide"), true); return; }
      if (!etat.debutCable) { etat.debutCable = [x, y]; aide(); return; }
      const [x1, y1] = etat.debutCable;
      etat.debutCable = null;
      if (x1 === x && y1 === y) { aide(); return; }
      const r = await ecrire(`${p}/definitions_cable`, "POST", { cable: etat.cable, x1, y1, x2: x, y2: y });
      if (r) etat.selection = { type: "definition_cable", id: r.id };
      choisirOutil("selection");
      marquerSelection();
      return;
    }
    case "blindage": {  // symbole de blindage : point de blindage au second bout, sa liaison part vers le bas
      if (!etat.cable) { message(() => t("aide_cable_vide"), true); return; }
      if (!etat.debutCable) { etat.debutCable = [x, y]; aide(); return; }
      const [x1, y1] = etat.debutCable;
      etat.debutCable = null;
      if (x1 === x && y1 === y) { aide(); return; }
      // Câble à plusieurs blindages (global et de paire) : le nom du blindage ; même nom sur plusieurs pages : un seul blindage.
      let nom = null;
      if ((etat.cableBlindages || []).length > 1) {
        const v = await saisir({ titre: t("blindage"), champs: [{ nom: "nom", libelle: t("nom_blindage"), type: "liste",
          valeur: etat.cableBlindages[0], options: etat.cableBlindages.map((b) => ({ valeur: b, libelle: b })) }] });
        if (v === null) return;
        nom = v.nom;
      }
      const r = await ecrire(`${p}/blindages`, "POST", { cable: etat.cable, x1, y1, x2: x, y2: y, raccord: "fin", direction: "bas", nom });
      if (r) etat.selection = { type: "blindage", id: r.id };
      choisirOutil("selection");
      marquerSelection();
      return;
    }
    case "implanter": {
      if (!etat.aPlacer) return;
      await implanter(etat.aPlacer.cle, etat.aPlacer.id, etat.aPlacer.largeur, etat.aPlacer.hauteur, ev, etat.aPlacer.rang,
                      etat.aPlacer.saisie);
      return;
    }
    case "rail":
    case "goulotte": {
      // Début accroché (bord de la plaque, bout d'un profilé), longueur proposée jusqu'au bord opposé ou au premier
      // profilé rencontré (aperçu) ; longueur et écart au profilé précédent se corrigent au clavier.
      const pose = calculerPose(ev);
      const outil = etat.outil;
      const v = await saisir({ titre: t(outil), champs: [...champsPose(pose),
        { nom: "article", libelle: t("article_objet"), valeur: lireMemo(`tableau.article_${outil}`) || "", articles: true },
        { nom: "vertical", libelle: t("vertical"), type: "case", valeur: pose.vertical }] });
      if (v === null) return;
      ecrireMemo(`tableau.longueur_${outil}`, v.longueur);
      ecrireMemo(`tableau.article_${outil}`, v.article);
      const [x, y] = debutPose(pose, v);
      const r = await ecrire(`${p}/objets_implantation`, "POST", { type: outil, x, y,
        longueur: nombre(v.longueur), vertical: v.vertical, article: v.article || null });
      if (r) { etat.selection = { type: "objet_implantation", id: r.id }; retenirTaillePose(outil, r.id); }
      // Posé et sélectionné, l'outil se referme (comme un symbole posé) : R, Tab, D, N, Suppr visent l'objet posé, pas
      // le suivant ; l'outil armé gardait R pour lui et laissait Tab quitter la page.
      choisirOutil("selection");
      marquerSelection();
      if (r?.propositions?.length) proposerAccessoires("objets_implantation", r.propositions);
      return;
    }
    case "chemin": {  // chemin de routage (Pro Panel) : segment du réseau de routage des fils, sans article
      const pose = calculerPose(ev);  // comme un rail : début accroché, longueur proposée
      const v = await saisir({ titre: t("chemin"), champs: [...champsPose(pose),
        { nom: "z", libelle: t("z_chemin"), type: "nombre", valeur: lireMemo("tableau.z_chemin") || "30" },
        { nom: "vertical", libelle: t("vertical"), type: "case", valeur: pose.vertical }] });
      if (v === null) return;
      ecrireMemo("tableau.longueur_chemin", v.longueur);
      ecrireMemo("tableau.z_chemin", v.z);
      const [x, y] = debutPose(pose, v);
      const r = await ecrire(`${p}/objets_implantation`, "POST", { type: "chemin", x, y,
        longueur: nombre(v.longueur), vertical: v.vertical, ...(v.z ? { z: nombre(v.z) } : {}) });
      if (r) etat.selection = { type: "objet_implantation", id: r.id };
      choisirOutil("selection");  // comme le rail : les touches visent le chemin posé
      marquerSelection();
      return;
    }
    case "entree_cable": {  // entrée de câble (presse-étoupe) : où un câble vers le terrain entre dans l'armoire
      const pose = calculerPose(ev);  // centre accroché (aimant)
      const [rx, ry] = [pose.x + pose.boite.l / 2, pose.y + pose.boite.h / 2];
      const v = await saisir({ titre: t("entree_cable"), champs: [
        { nom: "article", libelle: t("article_entree"), articles: true },
        { nom: "diametre", libelle: t("diametre_entree"), type: "nombre", valeur: lireMemo("tableau.diametre_entree") || "20" }] });
      if (v === null) return;
      ecrireMemo("tableau.diametre_entree", v.diametre);
      const d = v.article ? null : nombre(v.diametre) || 20;
      const r = await ecrire(`${p}/objets_implantation`, "POST", { type: "entree_cable", x: Math.round((rx - (d || 0) / 2) * 10) / 10,
        y: Math.round((ry - (d || 0) / 2) * 10) / 10, article: v.article || null, ...(d ? { largeur: d, hauteur: d } : {}) });
      if (r) etat.selection = { type: "objet_implantation", id: r.id };
      choisirOutil("selection");
      marquerSelection();
      return;
    }
    case "passage": {  // passage de câblage (Verdrahtungsdurchbruch) : ouverture traversée par les fils, et sa découpe
      const { x: rx, y: ry } = calculerPose(ev);  // coin accroché (aimant)
      const v = await saisir({ titre: t("passage"), champs: [
        { nom: "taille", libelle: t("taille_passage"), requis: true, motif: RE_TAILLE, valeur: lireMemo("tableau.taille_passage") || "60 × 40" },
        { nom: "capacite", libelle: t("capacite_passage"), type: "nombre", valeur: "" },
        { nom: "longueur_supplementaire", libelle: t("longueur_passage"), type: "nombre", valeur: "" }] });
      const m = v && lireTaille(v.taille);
      if (!m) return;
      ecrireMemo("tableau.taille_passage", v.taille);
      const r = await ecrire(`${p}/objets_implantation`, "POST", { type: "passage", x: rx, y: ry, largeur: m[0],
        hauteur: m[1], ...(v.capacite ? { capacite: nombre(v.capacite) } : {}),
        ...(v.longueur_supplementaire ? { longueur_supplementaire: nombre(v.longueur_supplementaire) } : {}) });
      if (r) etat.selection = { type: "objet_implantation", id: r.id };
      choisirOutil("selection");
      marquerSelection();
      return;
    }
    case "plage": {  // plage de routage (Verlegebereich) : pavé du réseau où les fils vont au plus court
      const { x: rx, y: ry } = calculerPose(ev);  // coin accroché (aimant)
      const v = await saisir({ titre: t("plage"), champs: [
        { nom: "taille", libelle: t("taille_plage"), requis: true, motif: RE_TAILLE, valeur: lireMemo("tableau.taille_plage") || "200 × 300" },
        { nom: "z", libelle: t("z_plage"), type: "nombre", valeur: "" },
        { nom: "z2", libelle: t("z2_plage"), type: "nombre", valeur: "" }] });
      const m = v && lireTaille(v.taille);
      if (!m) return;
      ecrireMemo("tableau.taille_plage", v.taille);
      const r = await ecrire(`${p}/objets_implantation`, "POST", { type: "plage", x: rx, y: ry, largeur: m[0],
        hauteur: m[1], ...(v.z ? { z: nombre(v.z) } : {}), ...(v.z2 ? { z2: nombre(v.z2) } : {}) });
      if (r) etat.selection = { type: "objet_implantation", id: r.id };
      choisirOutil("selection");
      marquerSelection();
      return;
    }
    case "porte":
    case "zone_interdite":
    case "decoupe": {
      const { x: rx, y: ry } = calculerPose(ev);  // coin accroché (aimant)
      const outil = etat.outil;
      const corps = { type: etat.outil, x: rx, y: ry };
      if (etat.outil === "decoupe") {  // rectangulaire, ronde ou contour libre (Pro Panel : usinage de la pièce)
        const v = await saisirDecoupe(lireMemo("tableau.forme_decoupe") || "rectangulaire", lireMemo("tableau.taille_decoupe") || "22 × 22",
                                      lireMemo("tableau.points_decoupe") || "0,0; 60,0; 60,30; 30,45; 0,30");
        if (!v) return;
        ecrireMemo("tableau.forme_decoupe", v.forme);
        if (v.forme === "contour") {
          ecrireMemo("tableau.points_decoupe", v.textePoints);
          Object.assign(corps, { forme: "contour", points: v.points });
        } else {
          ecrireMemo("tableau.taille_decoupe", v.texte);
          Object.assign(corps, { largeur: v.largeur, hauteur: v.hauteur, forme: v.forme });
        }
      } else if (etat.outil === "zone_interdite") {  // Sperrfläche : aucun usinage (perçage), aucun appareil (placement), ou les deux
        const v = await saisir({ titre: t("zone_interdite"), champs: [
          { nom: "taille", libelle: t("taille_zone"), requis: true, motif: RE_TAILLE, valeur: lireMemo("tableau.taille_zone") || "100 × 60" },
          champPortee(lireMemo("tableau.portee_zone") || "percage")] });
        const m = v && lireTaille(v.taille);
        if (!m) return;
        ecrireMemo("tableau.taille_zone", v.taille);
        ecrireMemo("tableau.portee_zone", v.portee);
        Object.assign(corps, { largeur: m[0], hauteur: m[1], portee: v.portee });
      } else {
        const v = await saisir({ titre: t("porte"), champs: [{ nom: "article", libelle: t("article_porte"), articles: true }] });
        if (v === null) return;
        corps.article = v.article || null;
      }
      const r = await ecrire(`${p}/objets_implantation`, "POST", corps);
      if (r) { etat.selection = { type: "objet_implantation", id: r.id }; retenirTaillePose(outil, r.id); }
      choisirOutil("selection");
      marquerSelection();
      return;
    }
    case "armoire":  // armoire (ou coffret) : ses dimensions servent à la porte et aux vues de côté
    case "plaque": {
      // Coin accroché (aimant) ; une plaque cliquée dans une armoire s'y centre (le serveur la centre à sa taille).
      const pose = calculerPose(ev);
      const [rx, ry] = pose.centrer ? coordonneesReelles(ev).map((v) => Math.round(v * 10) / 10) : [pose.x, pose.y];
      const type = etat.outil;
      // Armoire sur une vue de côté : toujours les dimensions de l'armoire du lieu, jamais recomptée en nomenclature.
      const cote = type === "armoire" && (etat.implantation?.vue || "face") !== "face";
      const v = cote ? { article: "", taille: "" } : await saisir({ titre: t(type), champs: [
        { nom: "article", libelle: t(`article_${type}`), valeur: lireMemo(`tableau.article_${type}`) || "", articles: true },
        { nom: "taille", libelle: t("taille_plaque"), valeur: lireMemo(`tableau.dims_${type}`) || TAILLES_POSE[type], motif: RE_TAILLE,
          aide: t("taille_sans_article") }],
        valider: (x) => (!x.article && !x.taille ? t("article_ou_taille") : null) });
      if (v === null) return;
      const corps = { type, x: rx, y: ry, article: v.article || null, ...(pose.centrer ? { centrer: true } : {}) };
      if (!corps.article && !cote) [corps.largeur, corps.hauteur] = lireTaille(v.taille);
      else if (corps.article) ecrireMemo(`tableau.article_${type}`, corps.article);
      const r = await ecrire(`${p}/objets_implantation`, "POST", corps);
      if (r) {
        etat.selection = { type: "objet_implantation", id: r.id };
        retenirTaillePose(type, r.id);
        if (pose.centrer) message(() => t("plaque_centree", { a: pose.armoire.designation }));
      }
      choisirOutil("selection");
      marquerSelection();
      return;
    }
    case "coller":
      return poserCollage(ev);
    case "macro": {
      const corps = etat.macro;
      choisirOutil("selection");
      // Page d'implantation : point d'insertion en mm réels, comme les objets d'implantation.
      const [mx, my] = pageCourante()?.type === "implantation" ? coordonneesReelles(ev).map(arrondir) : [x, y];
      if (corps) await insererMacro(`${p}/macros`, { ...corps, x: mx, y: my, rotation: ((corps.rotation || 0) + etat.rotation) % 360 });
      return;
    }
    case "angle":
    case "t":
    case "double":
      return ecrire(`${p}/liaisons`, "POST", { type: etat.outil, x, y, rotation: etat.rotation });
    case "ligne_liaison": {  // Verbindung zeichnen d'EPLAN : un point de connexion, des coudes, l'autre point
      if (!etat.debutCable) { etat.debutCable = [x, y]; etat.coudes = []; aide(); return; }
      const double = ev.detail >= 2;
      const [px, py] = etat.coudes.at(-1) || etat.debutCable;
      if (px === x && py === y && !double) return;
      if (!double && !surPointConnexion(x, y)) { etat.coudes.push([x, y]); aide(); return; }  // un coude
      return terminerLigneLiaison(x, y);
    }
    case "interruption": {
      const cle = await demander("cle", etat.derniereCle, { titre: t("interruption"), champ: { requis: true,
        suggestions: [...new Set((etat.schema?.potentiels || []).map((x) => x.nom).filter(Boolean))] } });
      if (!cle) return;
      etat.derniereCle = cle;
      return ecrire(`${p}/interruptions`, "POST", { cle, x, y, direction: directionsOutil()[0] });
    }
    case "potentiel": {  // une seule fenêtre, la même qu'en modification : nom, tension, nature, rôle, couleur, section
      if (!surUneLiaison(x, y)) { message(() => t("hors_liaison"), true); return; }  // avant la saisie, pas après
      const v = await saisir({ titre: t("potentiel"), champs: champsPotentiel(),
                               valider: (x) => (Object.values(x).some(Boolean) ? null : t("un_champ_au_moins")) });
      if (v === null) return;
      await ecrire(`${p}/definitions`, "POST", { x, y, nom: v.nom || null, tension: v.tension || null, nature: v.nature || null,
                                                 role: v.role || null, couleur: v.couleur.toUpperCase() || null,
                                                 section: v.section || null });
      return;
    }
    case "definition_liaison": {
      if (!surUneLiaison(x, y)) { message(() => t("hors_liaison"), true); return; }  // avant la saisie, pas après
      const v = await saisir({ titre: t("definition_liaison"), champs: [
        { nom: "numero", libelle: t("dl_numero") },
        { nom: "couleur", libelle: t("dl_couleur"), codes: couleursNommees() },
        { nom: "section", libelle: t("dl_section"), type: "nombre", suggestions: ["0.5", "0.75", "1", "1.5", "2.5", "4", "6"] },
        { nom: "paire", libelle: t("dl_paire") },
        { nom: "externe", libelle: t("dl_externe"), type: "case", aide: t("aide_connexion_externe") }],
        valider: (x) => (Object.values(x).some(Boolean) ? null : t("un_champ_au_moins")) });
      if (v === null) return;
      await ecrire(`${p}/definitions_liaison`, "POST", { x, y, numero: v.numero || null, couleur: v.couleur.toUpperCase() || null,
                                                         section: v.section ? v.section.replace(",", ".") : null,
                                                         paire: v.paire || null, externe: v.externe });
      return;
    }
    case "reprise": {  // symbole sans repère : il reprend celui de son voisin (BMK-Übernahme d'EPLAN)
      // Réglages demandés au premier clic, gardés tant que l'outil reste armé (comme les réglages de la reprise
      // d'EPLAN) ; réarmer l'outil (H) les redemande. Symbole, sens et « boîtes seulement » sont aussi retenus.
      const v = etat.reprise || await saisirReprise();
      if (!v?.symbole) return;
      etat.reprise = v;
      aide();
      await ecrire(`${p}/symboles_sans_repere`, "POST", { x, y, symbole: v.symbole, nom: v.nom || null, direction: v.direction || null,
                                                         ...(v.boites ? { boites_seulement: true } : {}) });
      return;
    }
    case "texte": {  // texte et son format (hauteur, angle, alignement), comme la saisie d'un texte d'EPLAN
      const v = await saisir({ titre: t("texte"), champs: [{ nom: "contenu", libelle: t("texte_objet"), requis: true },
                                                           ...champsFormatTexte("texte")] });
      if (v?.contenu) await ecrire(`${p}/objets`, "POST", { type: "texte", contenu: v.contenu, x, y, boite: boiteSous(x, y),
                                                           ...corpsFormatTexte("texte", v) });
      return;
    }
    case "bord_macro":
      return await poserBordMacro(x, y);
    case "commentaire":  // commentaire de relecture (Kommentar d'EPLAN) : texte, rectangle, polygone
    case "commentaire_rectangle":
    case "commentaire_polygone":
      return await poserCommentaire(x, y, ev);
    // Dessin libre : deux clics (ligne, rectangle, cercle) ou une suite de clics (polyligne).
    case "ligne":
    case "rectangle":
    case "cercle":
    case "polyligne":
    case "cadre_structure":
      return await poserDessin(x, y, ev);
    case "supprimer":
      if (CHEMINS[c.type]) await ecrire(`/${CHEMINS[c.type]}/${c.id}`, "DELETE");
      return;
    default:
      if (etat.affectation) return basculerAffectation(c);
      if (await suivreRenvoi(ev)) return;
      if (ev.target.dataset?.poignee && c.type === "boite_noire" && ecriturePage()) return redimensionnerBoite(c.objet, x, y);
      if (ev.shiftKey && CHEMINS[c.type]) return basculerDansSelection(c);  // Maj+clic : sélection multiple
      if (!CHEMINS[c.type] && etat.outil === "selection") return selectionRectangle(ev);  // glissé depuis le vide
      return selectionner({ ...c, ev }, x, y);
  }
}

/** Un point de connexion est-il sous (x, y) ? Port de symbole, point d'appareil, symbole de liaison, interruption,
 *  point de blindage : la ligne de liaison s'y termine (ailleurs, le clic pose un coude). */
function surPointConnexion(x, y) {
  const s = svg();
  if (!s) return false;
  const ici = (a, b) => Math.abs(a - x) < 0.6 && Math.abs(b - y) < 0.6;
  for (const c of s.querySelectorAll("circle.port, circle.point-blindage")) {
    if (ici(+c.getAttribute("cx"), +c.getAttribute("cy"))) return true;
  }
  for (const g of s.querySelectorAll('[data-type="liaison"], [data-type="interruption"], [data-type="point_appareil"]')) {
    if (ici(+g.dataset.x, +g.dataset.y)) return true;
  }
  return false;
}

/** Une liaison passe-t-elle par (x, y) ? Traits des liaisons (automatiques ou dessinées) de la page affichée, à
 *  0,5 mm près, comme le serveur (`Segment.contient`) : un point de définition ne se pose que là. */
function surUneLiaison(x, y, tolerance = 0.5) {
  const s = svg();
  if (!s) return true;  // rien à vérifier ici : le serveur tranche
  const surTroncon = ([x1, y1], [x2, y2]) => {
    const dx = x2 - x1, dy = y2 - y1, l2 = dx * dx + dy * dy;
    const k = l2 ? Math.max(0, Math.min(1, ((x - x1) * dx + (y - y1) * dy) / l2)) : 0;
    return Math.hypot(x - (x1 + k * dx), y - (y1 + k * dy)) <= tolerance;
  };
  for (const l of s.querySelectorAll("line.fil")) {
    const a = ["x1", "y1", "x2", "y2"].map((n) => +l.getAttribute(n));
    if (surTroncon([a[0], a[1]], [a[2], a[3]])) return true;
  }
  for (const pl of s.querySelectorAll("polyline.fil")) {
    if (pl.closest('[data-type="interruption"]')) continue;  // flèche d'une interruption, dessinée dans son repère
    const pts = (pl.getAttribute("points") || "").trim().split(/\s+/).map((c) => c.split(",").map(Number));
    for (let i = 1; i < pts.length; i++) if (surTroncon(pts[i - 1], pts[i])) return true;
  }
  return false;
}

/** Ligne de liaison terminée en (x, y) : premier point, coudes posés, second point (Entrée : au dernier coude). */
async function terminerLigneLiaison(x, y) {
  if (!etat.debutCable) return;
  const [x1, y1] = etat.debutCable;
  const coudes = [...(etat.coudes || [])];
  if (x === undefined) [x, y] = coudes.pop() || [x1, y1];
  while (coudes.length && coudes.at(-1)[0] === x && coudes.at(-1)[1] === y) coudes.pop();
  etat.debutCable = null;
  etat.coudes = [];
  if (x1 === x && y1 === y && !coudes.length) { aide(); return; }
  const r = await ecrire(`/pages/${etat.page}/lignes_liaison`, "POST", { x1, y1, x2: x, y2: y, points: coudes });
  if (r) etat.selection = { type: "ligne_liaison", id: r.id };
  aide();
  marquerSelection();
}

// Dessin libre (graphique d'EPLAN) : il se pose sur toute page, y compris une page de garde.
async function poserDessin(x, y, ev) {
  const p = `/pages/${etat.page}`;
  if (etat.outil === "polyligne") {
    etat.dessin ??= { debut: [x, y], points: [[x, y]] };
    if (!ev?.detail || ev.detail < 2) {
      if (etat.dessin.points.at(-1)[0] !== x || etat.dessin.points.at(-1)[1] !== y) etat.dessin.points.push([x, y]);
      aide();
      return;
    }
    return terminerPolyligne();
  }
  if (!etat.dessin) { etat.dessin = { debut: [x, y], points: [[x, y]] }; aide(); return; }
  const [x1, y1] = etat.dessin.debut;
  etat.dessin = null;
  const corps = { type: etat.outil, x: x1, y: y1 };
  if (etat.outil === "ligne") {
    if (x1 === x && y1 === y) return;
    Object.assign(corps, { x2: x, y2: y });
  } else if (etat.outil === "rectangle" || etat.outil === "cadre_structure") {
    Object.assign(corps, { x: Math.min(x1, x), y: Math.min(y1, y), largeur: Math.abs(x - x1), hauteur: Math.abs(y - y1) });
    if (!corps.largeur || !corps.hauteur) return;
    if (etat.outil === "cadre_structure") {  // sa structure : celle des appareils qui y naîtront (sans &)
      const v = await saisir({ titre: t("a_cadre_structure").replace(/…$/, ""), texte: t("cadre_structure_aide"), champs: [
        { nom: "structure", libelle: t("repere_structure"), requis: true, motif: RE_STRUCTURE,
          valeur: (pageCourante()?.structure || "").replace(/&[A-Za-z0-9_.]+/, ""), aide: t("repere_structure_aide") }] });
      if (v === null) return;
      Object.assign(corps, { type: "structure", contenu: v.structure });
    }
  } else {  // cercle : premier clic au centre, second sur le cercle
    const r = Math.round(Math.hypot(x - x1, y - y1) / 2.5) * 2.5;
    if (!r) return;
    Object.assign(corps, { x: x1 - r, y: y1 - r, largeur: 2 * r });
  }
  corps.boite = boiteSous(corps.x, corps.y);
  const r = await ecrire(`${p}/objets`, "POST", corps);
  if (r) etat.selection = { type: "objet", id: r.id };
  choisirOutil("selection");
  marquerSelection();
}

// Boîte noire sous le point (x, y) : un texte ou un dessin qui y naît lui appartient, comme dans EPLAN.
function boiteSous(x, y) {
  for (const b of svg()?.querySelectorAll('[data-type="boite_noire"]') || []) {
    const [bx, by, w, h] = [+b.dataset.x, +b.dataset.y, +b.dataset.largeur, +b.dataset.hauteur];
    if (x >= bx && x <= bx + w && y >= by && y <= by + h) return b.dataset.id;
  }
  return null;
}

// Bord de macro (Makrokasten d'EPLAN) : deux coins, puis le point d'insertion (la poignée), puis nom et variante.
/** Nom (code) et variante (A à P) d'un bord de macro. */
function champsBordMacro(nom, variante, usage = "definissant") {
  return [{ nom: "nom", libelle: t("nom_macro"), valeur: nom, requis: true, motif: /^[\w.-]+$/ },
          { nom: "variante", libelle: t("variante_macro"), type: "liste", valeur: variante.toUpperCase(),
            options: [..."ABCDEFGHIJKLMNOP"].map((x) => ({ valeur: x })) },
          // Usage du bord, comme EPLAN : il définit la variante, ou montre une macro définie ailleurs.
          { nom: "usage", libelle: t("usage_bord"), type: "liste", valeur: usage,
            options: ["definissant", "referencant"].map((x) => ({ valeur: x, libelle: t(`usage_${x}`) })) }];
}

/** Symboles de la bibliothèque du profil, nommés dans la langue de l'interface (chargés une fois par profil). */
async function symbolesProfil() {
  if (etat.symbolesProfil?.profil !== etat.profil) {
    let liste = [];
    try { liste = etat.profil ? await api(`/profils/${etat.profil}/symboles`) : []; } catch { liste = []; }
    etat.symbolesProfil = { profil: etat.profil, liste };
  }
  return etat.symbolesProfil.liste;
}

/** Libellé d'un symbole : son nom, puis son code (« Contact NO (contact-no) »), comme la sélection de symboles d'EPLAN. */
const libelleSymbole = (sy) => (texteLangue(sy.nom) ? `${texteLangue(sy.nom)} (${sy.code})` : sy.code);

/** Réglages de la reprise du repère : symbole (liste des symboles du profil), nom, sens, « boîtes seulement ». */
async function saisirReprise() {
  const symboles = await symbolesProfil();
  const v = await saisir({ titre: t("reprise"), champs: [
    { nom: "symbole", libelle: t("symbole_reprise"), requis: true, valeur: lireMemo("tableau.symbole_reprise") || "",
      suggestions: symboles.map((sy) => ({ valeur: sy.code, libelle: libelleSymbole(sy) })) },
    { nom: "nom", libelle: t("nom_nouvelle_fonction") },
    { nom: "direction", libelle: t("direction_reprise"), type: "liste", valeur: lireMemo("tableau.sens_reprise") || "",
      options: [{ valeur: "", libelle: "—" }, { valeur: "gauche", libelle: t("reprise_gauche") },
                { valeur: "dessus", libelle: t("reprise_dessus") }, { valeur: "droite", libelle: t("reprise_droite") },
                { valeur: "dessous", libelle: t("reprise_dessous") }] },
    { nom: "boites", libelle: t("reprise_boites_seulement"), type: "case", valeur: lireMemo("tableau.boites_reprise") === "1" }] });
  if (!v?.symbole) return null;
  ecrireMemo("tableau.symbole_reprise", v.symbole);
  ecrireMemo("tableau.sens_reprise", v.direction || "");
  ecrireMemo("tableau.boites_reprise", v.boites ? "1" : "");
  return v;
}

async function poserBordMacro(x, y) {
  if (!etat.dessin) { etat.dessin = { debut: [x, y] }; aide(); return; }
  if (!etat.dessin.fin) {
    if (x === etat.dessin.debut[0] || y === etat.dessin.debut[1]) return;
    etat.dessin.fin = [x, y];
    aide();
    return;
  }
  const [[x1, y1], [x2, y2]] = [etat.dessin.debut, etat.dessin.fin];
  etat.dessin = null;
  const v = await saisir({ titre: t("bord_macro"), champs: champsBordMacro(lireMemo("tableau.nom_macro") || "", "A") });
  if (v === null) { choisirOutil("selection"); return; }
  const { nom, variante, usage } = v;
  ecrireMemo("tableau.nom_macro", nom);
  const r = await ecrire(`/pages/${etat.page}/bords_macro`, "POST", {
    nom, variante, usage, x: Math.min(x1, x2), y: Math.min(y1, y2), largeur: Math.abs(x2 - x1), hauteur: Math.abs(y2 - y1),
    insertion: { x, y } });
  if (r) etat.selection = { type: "bord_macro", id: r.id };
  choisirOutil("selection");
  marquerSelection();
}

// Macro créée depuis un bord de macro (toutes les variantes du nom) ou depuis une boîte noire : son YAML, et
// « Enregistrer dans le profil » qui l'écrit dans bibliotheque/macros/ du profil et recharge la bibliothèque, comme
// EPLAN écrit la macro dans la bibliothèque de macros (ou téléchargée, pour un profil en lecture seule).
async function montrerMacroCreee(chemin) {
  // Un refus (bord référençant sans bord définissant, boîte vide…) est dit, pas laissé dans la console.
  let r;
  try { r = await api(chemin); } catch (e) { message(e.message, true); return; }
  if (!r) return;
  const m = r.macro;
  montrerYamlCree(t("macro_creee", { c: m.code, t: m.type, v: m.variantes.map((v) => v.code).join(" "), n: (m.appareils || []).length }),
                  r.yaml, `${m.code}.yaml`, chemin, {});
}

/** Droit d'écrire dans la bibliothèque du profil (`bibliotheque.ecrire`) ; sans gestion des droits, tout acteur l'a. */
function peutEcrireProfil() {
  const c = etat.config || {};
  return !!etat.ecriture && (!c.gestion_droits || !!c.droits?.includes("bibliotheque.ecrire"));
}

/** Dialogue du YAML créé (macro ou article) : téléchargement, et écriture dans le profil par `POST chemin`. */
function montrerYamlCree(titre, yaml, nomFichier, chemin, corps) {
  $("#macro-creee-titre").textContent = titre;
  $("#macro-creee pre").textContent = yaml;
  $("#macro-creee-telecharger").onclick = () => {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([yaml], { type: "application/yaml" }));
    a.download = nomFichier;
    a.click();
    URL.revokeObjectURL(a.href);
  };
  const bouton = $("#macro-creee-profil");
  bouton.hidden = !peutEcrireProfil();
  bouton.onclick = () => ecrireDansProfil(chemin, corps);
  $("#macro-creee").showModal();
}

/** Écrit la macro ou l'article dans le profil ; déjà écrit : confirmation, puis réécriture (`remplacer`). */
async function ecrireDansProfil(chemin, corps) {
  let r;
  try {
    r = await api(chemin, { method: "POST", body: corps });
  } catch (e) {
    if (e.statut === 409 && e.existe && !corps.remplacer) {
      if (await confirmer(e.message, t("remplacer"))) return ecrireDansProfil(chemin, { ...corps, remplacer: true });
      return;
    }
    message(e.message, true);
    return;
  }
  $("#macro-creee").close();
  message(() => t(r.remplace ? "profil_remplace" : "profil_ecrit", { f: r.fichier }));
  await chargerMacros();  // la macro écrite est tout de suite proposée à l'insertion
}

async function terminerPolyligne() {
  const points = etat.dessin?.points || [];
  etat.dessin = null;
  if (points.length < 2) { choisirOutil("selection"); return; }
  const [[x, y], ...suite] = points;
  const r = await ecrire(`/pages/${etat.page}/objets`, "POST", { type: "polyligne", x, y, points: suite });
  if (r) etat.selection = { type: "objet", id: r.id };
  choisirOutil("selection");
  marquerSelection();
}

// Hyperliens (comme EPLAN : Ctrl+clic) : un texte qui porte data-lien-url ouvre le site, le courriel ou le document
// dans un nouvel onglet. Un document désigné par un chemin relatif ne s'ouvre que depuis le PDF (relatif au PDF).
function suivreHyperlien(ev) {
  const url = ev.target.closest("[data-lien-url]")?.dataset.lienUrl;
  if (!url) return false;
  if (!/^(https?|mailto|ftp|file):/i.test(url)) { message(() => t("lien_document", { l: url })); return true; }
  window.open(url, "_blank", "noopener");
  return true;
}

// Renvois cliquables (comme le PDF navigable) : un texte qui porte data-lien-page saute à cette page.
async function suivreRenvoi(ev) {
  const el = ev.target.closest("[data-lien-page]");
  const nom = el?.dataset.lienPage;
  if (!nom) return false;
  const cible = (etat.schema?.pages || []).find((p) => p.nom_complet === nom);
  if (!cible) { message(() => t("renvoi_absent", { p: nom }), true); return true; }
  await choisirPage(cible.id);
  return true;
}

function marquerSelection() {
  afficherProprietes();
  afficherSelectionEtat();
  const s = svg();
  if (!s) return;
  s.querySelectorAll(".selection").forEach((e) => e.classList.remove("selection"));
  if (!etat.selection) etat.selectionPlus = [];
  for (const x of selectionCourante()) s.querySelector(`[data-id="${x.id}"]`)?.classList.add("selection");
  if (etat.vue3d && etat.selection && etat.selection.id !== etat.vue3d.choisi) {
    if (etat.vue3d.scene?.elements.some((x) => x.id === etat.selection.id)) choisir3d(etat.selection.id);
  }
}

function selectionner(c, x, y) {
  const groupe = selectionCourante();
  if (groupe.length > 1 && groupe.some((g) => g.id === c.id) && ecriturePage()) return deplacerSelection({ ...c }, x, y, groupe);
  etat.selectionPlus = [];
  if (!CHEMINS[c.type]) { etat.selection = null; marquerSelection(); return; }
  etat.selection = { type: c.type, id: c.id };
  if ((c.type === "definition_cable" || c.type === "blindage") && c.objet.dataset.cable !== etat.cable) ouvrirCable(c.objet.dataset.cable);
  marquerSelection();
  if (!ecriturePage()) return;  // page verrouillée par un autre : sélection seulement
  const el = c.objet;
  // Implantation : positions en mm réels, dans le groupe mis à l'échelle (déplacement au millimètre).
  const reel = Boolean(el.dataset.echelle);
  const lire = (e) => (reel ? coordonneesReelles(e).map(arrondir) : coordonnees(e));
  const debut = reel ? lire(c.ev) : [x, y];
  const origine = el.getAttribute("transform") || "";
  const depart = position(el);
  // Implantation : aimant et repères (Alt : grille seule), depuis la position non arrondie du pointeur.
  const aimant = reel ? aimantDeplacement([el]) : null;
  const brut = reel ? coordonneesReelles(c.ev) : null;
  // Schéma : repères des points de connexion alignés et aimant (Alt : grille seule).
  const aimantS = reel ? null : aimantSchema([el]);
  const brutS = aimantS ? coordonneesPage(c.ev) : null;
  let parti = false;  // le pointeur a quitté le point de départ
  let decalage = null;
  const deplacer = (e) => {
    const [x2, y2] = lire(e);
    decalage = [x2 - debut[0], y2 - debut[1]];
    if (aimant || aimantS) {  // un clic sans glisser ne déplace pas (l'aimant tirerait l'objet vers son voisin)
      if (!parti && Math.hypot(e.clientX - c.ev.clientX, e.clientY - c.ev.clientY) < 3) { decalage = [0, 0]; return; }
      parti = true;
    }
    if (aimant) {
      const [bx, by] = coordonneesReelles(e);
      decalage = aimant.decaler(e, [bx - brut[0], by - brut[1]]);
    } else if (aimantS) {
      const [bx, by] = coordonneesPage(e);
      decalage = aimantS.decaler(e, decalage, [bx - brutS[0], by - brutS[1]]);
    }
    el.setAttribute("transform", `translate(${decalage[0]} ${decalage[1]}) ${origine}`);
  };
  const lacher = async () => {
    window.removeEventListener("pointermove", deplacer);
    window.removeEventListener("pointerup", lacher);
    effacerReperes();
    if (!decalage || (decalage[0] === 0 && decalage[1] === 0)) { el.setAttribute("transform", origine); if (!origine) el.removeAttribute("transform"); return; }
    await ecrire(`/${CHEMINS[c.type]}/${c.id}`, "PATCH", { x: depart[0] + decalage[0], y: depart[1] + decalage[1] });
  };
  window.addEventListener("pointermove", deplacer);
  window.addEventListener("pointerup", lacher);
}

// Poignée de taille d'une boîte noire (coin bas droit) : les points suivent leur bord.
function redimensionnerBoite(el, x0, y0) {
  const rect = el.querySelector("rect.boite-noire");
  const [w0, h0] = [+el.dataset.largeur, +el.dataset.hauteur];
  let taille = null;
  const bouger = (e) => {
    const [x, y] = coordonnees(e);
    taille = [Math.max(2.5, w0 + x - x0), Math.max(2.5, h0 + y - y0)];
    rect.setAttribute("width", taille[0]);
    rect.setAttribute("height", taille[1]);
  };
  const fin = async () => {
    window.removeEventListener("pointermove", bouger);
    window.removeEventListener("pointerup", fin);
    if (taille && (taille[0] !== w0 || taille[1] !== h0)) await ecrire(`/boites_noires/${el.dataset.id}`, "PATCH", { largeur: taille[0], hauteur: taille[1] });
    else { rect.setAttribute("width", w0); rect.setAttribute("height", h0); }
  };
  window.addEventListener("pointermove", bouger);
  window.addEventListener("pointerup", fin);
}

/** Appareil d'une boîte noire de la page (sa fonction : `data-fonction`). */
function appareilDeBoite(el) {
  const f = el?.dataset.fonction;
  return f ? etat.schema?.appareils.find((a) => a.fonctions.some((x) => x.id === f)) : null;
}

async function toucheBoiteNoire(k, sel, el) {
  // Renvoi de paire (Paarverweis d'EPLAN) : V bascule la représentation entre principale et renvoi de paire ;
  // sur une page de vue d'ensemble, la représentation reste une vue d'ensemble.
  if ((sel.type === "placement" || sel.type === "boite_noire") && k === "v" && pageCourante()?.type !== "vue_ensemble") {
    const paire = el?.dataset.representation !== "paire";
    const r = await ecrire(`/${CHEMINS[sel.type]}/${sel.id}`, "PATCH", { type_representation: paire ? "paire" : "principale" });
    if (r) message(() => t(paire ? "representation_paire" : "representation_principale", { r: el?.dataset.appareil || "" }));
    return true;
  }
  // Renvois croisés (« Querverweisanzeige » d'EPLAN) : affichage des renvois ; sur une page multipolaire, le repère
  // affiché fait du symbole le renvoi de paire d'une fonction d'un autre appareil (« BMK (Anzeige) »).
  if ((sel.type === "placement" || sel.type === "boite_noire") && k === "q") {
    const paire = pageCourante()?.type === "multipolaire";  // symbole ou boîte noire (« BMK (Anzeige) » d'EPLAN)
    const v = await saisir({ titre: `${t("renvois_croises")} ${el?.dataset.appareil || ""}`, champs: [
      { nom: "affichage_renvois", libelle: t("affichage_renvois"), type: "liste", valeur: el?.dataset.renvois || "automatique",
        options: ["automatique", "jamais", "toujours"].map((a) => ({ valeur: a, libelle: t(`renvois_${a}`) })) },
      ...(paire ? [{ nom: "repere_affiche", libelle: t("repere_affiche"), valeur: "",
                     suggestions: (etat.schema?.appareils || []).map((a) => a.repere) },
                   { nom: "fonction_affichee", libelle: t("fonction_affichee") }] : [])] });
    if (v === null) return true;
    const corps = { affichage_renvois: v.affichage_renvois };
    if (v.repere_affiche) Object.assign(corps, { repere_affiche: v.repere_affiche, fonction_affichee: v.fonction_affichee || null });
    if (await ecrire(`/${CHEMINS[sel.type]}/${sel.id}`, "PATCH", corps) && v.repere_affiche)
      message(() => t("paire_autre_repere", { r: v.repere_affiche }));
    return true;
  }
  // Cadre de structure : sa structure (les appareils déjà créés dedans gardent la leur).
  if (sel.type === "objet" && k === "e" && el?.dataset.objet === "structure") {
    const v = await saisir({ titre: t("a_cadre_structure").replace(/…$/, ""), texte: t("cadre_structure_aide"), champs: [
      { nom: "structure", libelle: t("repere_structure"), requis: true, motif: RE_STRUCTURE,
        valeur: el.querySelector("text")?.textContent || "", aide: t("repere_structure_aide") }] });
    if (v !== null) await ecrire(`/objets/${sel.id}`, "PATCH", { contenu: v.structure });
    return true;
  }
  // Texte, note ou cadre : texte et hyperlien (site, courriel ou document, comme l'hyperlien d'EPLAN).
  if (sel.type === "objet" && k === "e" && ["texte", "note", "cadre"].includes(el?.dataset.objet)) {
    // Texte, note : hauteur, angle et alignement (« Schrifthöhe », « Winkel », « Ausrichtung » d'EPLAN) ; la hauteur par
    // défaut est affichée (3,5 ou 2,2), les nombres dans la langue de l'interface (« 4,5 »).
    const format = el.dataset.objet !== "cadre";
    const v = await saisir({ titre: t("texte"), champs: [
      { nom: "contenu", libelle: t("texte"), valeur: el.dataset.source ?? (el.querySelector("text")?.textContent || ""), requis: el.dataset.objet !== "cadre" },
      { nom: "lien", libelle: t("hyperlien"), valeur: el.dataset.lien || "" },
      ...(format ? champsFormatTexte(el.dataset.objet, el.dataset.taille, el.dataset.angle, el.dataset.alignement) : [])] });
    if (v === null) return true;
    await ecrire(`/objets/${sel.id}`, "PATCH", { contenu: v.contenu, lien: v.lien || null,
      ...(format ? corpsFormatTexte(el.dataset.objet, v) : {}) });
    return true;
  }
  if (sel.type === "placement" && k === "d" && el?.dataset.unifilaire) {  // unifilaire : nombre de conducteurs
    const v = await saisir({ titre: el.dataset.appareil || "", champs: [{ nom: "n", libelle: t("nb_conducteurs"), type: "nombre",
                                                                        valeur: el.dataset.conducteurs || "" }] });
    if (v === null) return true;
    await ecrire(`/placements/${sel.id}`, "PATCH", { conducteurs: v.n });
    return true;
  }
  if (sel.type === "objet" && k === "d") {  // dessin libre : style et épaisseur du trait ; surface remplie (forme fermée)
    const fermee = ["rectangle", "cercle", "ellipse"].includes(el?.dataset.objet)
      || (el?.dataset.objet === "polyligne" && !!el.querySelector("polygon"));
    const v = await saisir({ titre: t("trait"), champs: [
      { nom: "style", libelle: t("style_trait"), type: "liste", valeur: el?.dataset.style || "continu",
        options: ["continu", "tirets", "mixte", "pointille"].map((s) => ({ valeur: s, libelle: t(`trait_${s}`) })) },
      { nom: "epaisseur", libelle: t("epaisseur_trait"), type: "nombre", valeur: el?.dataset.epaisseur || "0.35",
        suggestions: ["0.18", "0.25", "0.35", "0.5", "0.7"] },
      ...(fermee ? [{ nom: "rempli", libelle: t("rempli"), type: "case", valeur: !!el.dataset.rempli }] : [])] });
    if (v === null) return true;
    await ecrire(`/objets/${sel.id}`, "PATCH", { style: v.style || null, epaisseur: v.epaisseur ? nombre(v.epaisseur) : null,
      ...(fermee ? { rempli: !!v.rempli } : {}) });
    return true;
  }
  if (sel.type === "objet_implantation" && k === "d" && el?.dataset.objet === "chemin") {  // chemin de routage
    const o = etat.implantation?.objets.find((x) => x.id === sel.id) || {};
    const v = await saisir({ titre: `${t("chemin")} ${o.designation || ""}`, champs: [
      { nom: "longueur", libelle: t("longueur_mm"), type: "nombre", requis: true, valeur: String(o.longueur ?? "") },
      { nom: "z", libelle: t("z_chemin"), type: "nombre", valeur: String(o.z ?? "") },
      { nom: "z2", libelle: t("z2_chemin"), type: "nombre", valeur: o.z2 == null ? "" : String(o.z2) },
      { nom: "section_utile", libelle: t("section_utile"), type: "nombre", valeur: o.section_utile == null ? "" : String(o.section_utile) }] });
    if (v === null) return true;
    await ecrire(`/objets_implantation/${sel.id}`, "PATCH", { longueur: nombre(v.longueur), z: v.z || null, z2: v.z2 || null,
      section_utile: v.section_utile || null });
    return true;
  }
  if (sel.type === "objet_implantation" && k === "d" && el?.dataset.objet === "passage") {  // passage de câblage
    const o = etat.implantation?.objets.find((x) => x.id === sel.id) || {};
    const v = await saisir({ titre: `${t("passage")} ${o.designation || ""}`, champs: [
      { nom: "taille", libelle: t("taille_passage"), requis: true, motif: RE_TAILLE, valeur: `${o.largeur} × ${o.hauteur}` },
      { nom: "z", libelle: t("z_passage"), type: "nombre", valeur: nombreSaisi(o.z) },
      { nom: "z2", libelle: t("z2_passage"), type: "nombre", valeur: nombreSaisi(o.z2) },
      { nom: "capacite", libelle: t("capacite_passage"), type: "nombre", valeur: nombreSaisi(o.capacite) },
      { nom: "longueur_supplementaire", libelle: t("longueur_passage"), type: "nombre",
        valeur: nombreSaisi(o.longueur_supplementaire) }] });
    const m = v && lireTaille(v.taille);
    if (!m) return true;
    const n = (x) => (x === "" || x == null ? null : nombre(x));
    await ecrire(`/objets_implantation/${sel.id}`, "PATCH", { largeur: m[0], hauteur: m[1], z: n(v.z), z2: n(v.z2),
      capacite: n(v.capacite), longueur_supplementaire: n(v.longueur_supplementaire) });
    return true;
  }
  if (sel.type === "objet_implantation" && k === "d" && el?.dataset.objet === "plage") {  // plage de routage
    const o = etat.implantation?.objets.find((x) => x.id === sel.id) || {};
    const v = await saisir({ titre: `${t("plage")} ${o.designation || ""}`, champs: [
      { nom: "taille", libelle: t("taille_plage"), requis: true, motif: RE_TAILLE, valeur: `${o.largeur} × ${o.hauteur}` },
      { nom: "z", libelle: t("z_plage"), type: "nombre", valeur: nombreSaisi(o.z) },
      { nom: "z2", libelle: t("z2_plage"), type: "nombre", valeur: nombreSaisi(o.z2) }] });
    const m = v && lireTaille(v.taille);
    if (!m) return true;
    const n = (x) => (x === "" || x == null ? null : nombre(x));
    await ecrire(`/objets_implantation/${sel.id}`, "PATCH", { largeur: m[0], hauteur: m[1], z: n(v.z), z2: n(v.z2) });
    return true;
  }
  if (sel.type === "objet_implantation" && k === "d" && el?.dataset.objet === "zone_interdite") {  // taille et portée d'une zone
    const o = etat.implantation?.objets.find((x) => x.id === sel.id) || {};
    const v = await saisir({ titre: `${t("zone_interdite")} ${o.designation || ""}`, champs: [
      { nom: "taille", libelle: t("taille_zone"), requis: true, motif: RE_TAILLE, valeur: `${el.dataset.largeur} × ${el.dataset.hauteur}` },
      champPortee(o.portee || "percage")] });
    const m = v && lireTaille(v.taille);
    if (m) await ecrire(`/objets_implantation/${sel.id}`, "PATCH", { largeur: m[0], hauteur: m[1], portee: v.portee });
    return true;
  }
  if (sel.type === "objet_implantation" && k === "d" && el?.dataset.objet === "decoupe") {  // forme et taille d'une découpe
    const o = etat.implantation?.objets.find((x) => x.id === sel.id) || {};
    const v = await saisirDecoupe(o.forme || "rectangulaire", o.forme === "ronde" ? `Ø ${o.largeur}` : `${o.largeur} × ${o.hauteur}`,
                                  o.points ? textePoints(o.points) : "");
    if (v?.forme === "contour") await ecrire(`/objets_implantation/${sel.id}`, "PATCH", { forme: "contour", points: v.points });
    else if (v) await ecrire(`/objets_implantation/${sel.id}`, "PATCH", { forme: v.forme, largeur: v.largeur, hauteur: v.hauteur });
    return true;
  }
  if (sel.type === "objet_implantation" && k === "d") {  // longueur d'un rail ou d'une goulotte, taille d'une plaque
    if (["rail", "goulotte"].includes(el.dataset.objet)) {
      const l = Math.max(+el.dataset.largeur, +el.dataset.hauteur);
      const v = await demander("longueur_mm", String(l), { titre: t(el.dataset.objet), champ: { type: "nombre", requis: true } });
      if (v) await ecrire(`/objets_implantation/${sel.id}`, "PATCH", { longueur: nombre(v) });
    } else {
      const m = lireTaille(await demander("taille_plaque", `${el.dataset.largeur} × ${el.dataset.hauteur}`,
                                          { titre: t(el.dataset.objet), champ: { requis: true, motif: RE_TAILLE } }));
      if (m) await ecrire(`/objets_implantation/${sel.id}`, "PATCH", { largeur: m[0], hauteur: m[1] });
    }
    return true;
  }
  if (sel.type === "boite_noire" && k === "d") {
    const m = lireTaille(await demander("taille_boite", `${el.dataset.largeur} × ${el.dataset.hauteur}`,
                                        { titre: t("boite_noire"), champ: { requis: true, motif: RE_TAILLE } }));
    if (m) await ecrire(`/boites_noires/${sel.id}`, "PATCH", { largeur: m[0], hauteur: m[1] });
    return true;
  }
  if (sel.type === "objet_implantation" && k === "n" && el?.dataset.objet === "rail") {  // accessoire de rail
    const v = await saisir({ titre: t("rail"), champs: [
      { nom: "type", libelle: t("accessoire_rail"), type: "liste", valeur: lireMemo("tableau.accessoire") || "butee",
        options: ["butee", "plaque_extremite", "separateur"].map((x) => ({ valeur: x, libelle: t(x) })) },
      { nom: "article", libelle: t("article_objet"), articles: true }] });
    if (v === null) return true;
    ecrireMemo("tableau.accessoire", v.type);
    ecrireMemo(`tableau.article_${v.type}`, v.article);
    await ecrire(`/objets_implantation/${sel.id}/accessoires`, "POST", { type: v.type, article: v.article || null });
    return true;
  }
  if (sel.type === "boite_noire" && k === "n") {
    // Une désignation déjà posée en ajoute une seconde (désignations en double, comme EPLAN) ; boîte noire de
    // plusieurs fonctions : le point peut être celui d'une autre fonction de l'appareil.
    const ap = appareilDeBoite(el);
    const champs = [{ nom: "designation", libelle: t("nouveau_point"), requis: true }];
    const autres = ap && !el?.dataset.vueEnsemble ? ap.fonctions.filter((f) => f.type !== "boite_automate") : [];
    if (autres.length > 1) {
      champs.push({ nom: "fonction", libelle: t("fonction_du_point"), type: "liste", valeur: el.dataset.fonction,
                    options: autres.map((f) => ({ valeur: f.id, libelle: (f.designation ? `:${f.designation} ` : "") + nomAffiche(f) })) });
    }
    const v = await saisir({ titre: t("boite_noire"), champs });
    if (!v?.designation) return true;
    const corps = { designation: v.designation };
    if (v.fonction && v.fonction !== el.dataset.fonction) corps.fonction = v.fonction;
    await ecrire(`/boites_noires/${sel.id}/points`, "POST", corps);
    return true;
  }
  if (sel.type === "boite_noire" && k === "s" && !el?.dataset.vueEnsemble) {
    // Symbole posé dans la boîte (EPLAN : il prend le repère de la boîte) : une fonction de l'appareil qui a un symbole,
    // ou une nouvelle fonction tirée d'un symbole de la bibliothèque. Posé au centre de la boîte, à déplacer ensuite.
    const ap = appareilDeBoite(el);
    if (!ap) return true;
    const avec = ap.fonctions.filter((f) => (f.symboles || []).length && f.id !== el.dataset.fonction);
    const v = await saisir({ titre: t("symbole_dans_boite"), champs: [
      { nom: "fonction", libelle: t("fonction_dans_boite"), type: "liste", valeur: avec[0]?.id || "",
        options: [...avec.map((f) => ({ valeur: f.id, libelle: (f.designation ? `:${f.designation} ` : "") + nomAffiche(f) })),
                  { valeur: "", libelle: t("nouvelle_fonction") }] },
      { nom: "symbole", libelle: t("symbole_nouvelle_fonction") },
      { nom: "nom", libelle: t("nom_nouvelle_fonction") },
      { nom: "autre", libelle: t("autre_appareil") }] });
    if (v === null || (!v.fonction && !v.symbole && !v.autre)) return true;
    const [x, y] = [+el.dataset.x + +el.dataset.largeur / 2, +el.dataset.y + +el.dataset.hauteur / 2];
    let corps = v.fonction ? { fonction: v.fonction, x, y } : { symbole: v.symbole, nom: v.nom || null, x, y };
    if (v.autre) {  // un autre appareil posé dans la boîte en reprend le repère (EPLAN : -H1 dans -U1 devient -U1-H1)
      const autre = etat.schema.appareils.find((a) => a.repere === v.autre || a.identifiant === v.autre);
      const f = autre && (autre.fonctions.find((g) => (g.symboles || []).length && !(g.placements || []).length)
                          || autre.fonctions.find((g) => (g.symboles || []).length));
      if (!f) { message(() => t("appareil_inconnu", { r: v.autre }), true); return true; }
      corps = { fonction: f.id, x, y };
    }
    await ecrire(`/boites_noires/${sel.id}/symboles`, "POST", corps);
    return true;
  }
  if (sel.type === "point_appareil" && k === "e" && el?.dataset.automate) {  // point de connexion automate
    const p = el.dataset.designation;
    const v = await saisir({ titre: t("point_automate", { p }), champs: [
      { nom: "adresse", libelle: t("adresse_point", { p }), valeur: el.dataset.adresse },
      { nom: "mnemonique", libelle: t("mnemonique_point", { p }), valeur: el.dataset.mnemonique }] });
    if (v === null) return true;
    await ecrire(`/points_automate/${el.dataset.automate}`, "PATCH", v);
    return true;
  }
  if (sel.type === "point_appareil" && k === "e") {
    const designation = await demander("designation_point", el.dataset.designation, { champ: { requis: true } });
    if (designation) await ecrire(`/points_appareil/${sel.id}`, "PATCH", { designation });
    return true;
  }
  return false;
}

// Position et orientation d'un objet : attributs data-x, data-y, data-rotation, data-miroir et
// data-direction posés par le rendu serveur.
function position(el) {
  return [+el.dataset.x, +el.dataset.y];
}

// Ordres de câblage d'un nœud, comme les variantes du T d'EPLAN avec indication des cibles : chaque couple
// (1re cible, 2e cible) d'un T, chaque cible d'un angle, puis l'ordre de lecture (vide).
function ciblesSuivantes(bras, actuelles) {
  const options = [];
  if (bras.length === 3) {
    for (const a of bras) for (const b of bras) if (a !== b) options.push(`${a},${b}`);
  } else if (bras.length === 4) {  // double dérivation : trois cibles
    for (const a of bras) for (const b of bras) for (const c of bras) if (new Set([a, b, c]).size === 3) options.push(`${a},${b},${c}`);
  } else {
    options.push(...bras);
  }
  options.push("");
  return options[(options.indexOf(actuelles) + 1) % options.length];
}

/** Supprime l'objet sélectionné sur la page (Suppr, Édition › Supprimer) ; sélection multiple : tous ses objets. */
async function supprimerSelection(sel) {
  if (!sel) return;
  const choisis = sel === etat.selection ? selectionCourante() : [sel];
  etat.selection = null;
  etat.selectionPlus = [];
  marquerSelection();  // barre d'état et propriétés : plus de sélection
  // Plusieurs objets : un seul geste, une seule opération à annuler.
  await enOperation("supprimer", async () => {
    for (const x of choisis) if (!(await ecrire(`/${CHEMINS[x.type]}/${x.id}`, "DELETE"))) break;
  }, choisis.length > 1);
}

async function tournerSelection() {
  const choisis = selectionCourante();
  if (choisis.length > 1) {
    await enOperation("pivoter", async () => {
      for (const x of choisis) if (tournable(x)) await tournerObjet(x);
    }, true);
    return;
  }
  if (etat.selection) await tournerObjet(etat.selection);
}

/** Objet que R tourne : symbole, nœud, interruption, appareil placé ; rail, goulotte, chemin de routage. */
function tournable(x) {
  if (["placement", "liaison", "implantation", "interruption"].includes(x?.type)) return true;
  return x?.type === "objet_implantation"
    && LINEAIRES_IMPLANTATION.includes(svg()?.querySelector(`[data-id="${x.id}"]`)?.dataset.objet);
}

/** R (`sens` 1) ou Maj+Tab (`sens` -1, appareil placé : quart de tour en arrière). */
async function tournerObjet(sel, sens = 1) {
  const el = sel && svg()?.querySelector(`[data-id="${sel.id}"]`);
  if (!el) return;
  const chemin = `/${CHEMINS[sel.type]}/${sel.id}`;
  if (sel.type === "placement" || sel.type === "liaison") {
    await ecrire(chemin, "PATCH", { variante: varianteTournee(el.dataset.variante, el.dataset.variantes.split(" ")) });
  } else if (sel.type === "implantation") {
    await ecrire(chemin, "PATCH", { rotation: (+el.dataset.rotation + 360 + 90 * sens) % 360 });
  } else if (sel.type === "objet_implantation") {  // rail, goulotte, chemin : horizontal ↔ vertical ; le reste : refusé, dit
    await ecrire(chemin, "PATCH", { vertical: +el.dataset.largeur >= +el.dataset.hauteur });
  } else if (sel.type === "interruption") {
    await ecrire(chemin, "PATCH", { direction: tourner(el.dataset.direction, 90) });
  }
}

function panoramique(ev) {
  ev.preventDefault();
  const debut = [ev.clientX, ev.clientY, ...etat.decalage];
  const bouger = (e) => { etat.decalage = [debut[2] + e.clientX - debut[0], debut[3] + e.clientY - debut[1]]; appliquerVue(); };
  const fin = () => { window.removeEventListener("pointermove", bouger); window.removeEventListener("pointerup", fin); };
  window.addEventListener("pointermove", bouger);
  window.addEventListener("pointerup", fin);
}

/** Éléments qui gardent leurs touches (Suppr, Retour arrière, Tab, Entrée, lettres) : champs, boutons, liens, lignes et
 *  cellules de navigateur, entrées d'arbre, de liste et de menu, onglets. */
const INTERACTIFS = 'input, select, textarea, button, a[href], summary, tr, [role="treeitem"], [role="row"], [role="gridcell"], '
  + '[role="option"], [role="menuitem"], [role="menuitemcheckbox"], [role="menuitemradio"], [role="tab"], [role="checkbox"], '
  + '[role="radio"], [role="slider"], [role="separator"], [role="button"], [role="link"]';

/** Les touches de la page ne s'appliquent que si le focus est sur la page (la zone de dessin, focalisée au clic) ou
 *  nulle part (`body`) : focus sur une ligne de navigateur, l'arborescence des pages, un bouton, un élément éditable…,
 *  Suppr ne supprime pas la sélection de la page, Tab parcourt l'interface, Entrée reste à l'élément. Une touche rejouée
 *  par un menu contextuel (`toucher`, envoyée à `window`) s'applique. */
function focusSurPage(cible) {
  if (!(cible instanceof Element) || cible === document.body || cible === document.documentElement) return true;
  if (cible.isContentEditable || cible.closest(INTERACTIFS)) return false;
  return !!cible.closest("#zone");  // ailleurs, tout élément focalisable ([tabindex]) garde ses touches
}

async function clavier(ev) {
  if (["INPUT", "SELECT", "TEXTAREA"].includes(ev.target.tagName) || ev.target.isContentEditable || ev.ctrlKey || ev.metaKey
      || ev.altKey || document.querySelector("dialog[open]")) return;
  if (surAccueil()) {  // écran d'accueil : Échap revient au projet ouvert, les touches de la page ne s'appliquent pas
    if (ev.key === "Escape" && etat.projet) montrerAccueil(false);
    return;
  }
  // Échap (quitter l'outil, le tracé, la vue 3D) vaut partout ; les autres touches, sur la page seulement.
  if (ev.key !== "Escape" && !focusSurPage(ev.target)) return;
  const k = ev.key.toLowerCase();
  // Tracé dessiné : Entrée valide, Retour arrière annule le dernier point, Suppr le point choisi, Échap quitte l'outil
  // comme le bouton « Quitter (Échap) » (EPLAN : Échap termine l'action en cours ; une étape en cours, l'alignement
  // sur une arête, est d'abord abandonnée).
  if (etat.vue3d?.dessin) {
    const v = etat.vue3d.visionneuse;
    if (["Enter", "Escape", "Backspace", "Delete", "Home", "End", "Tab"].includes(ev.key)) ev.preventDefault();
    if (ev.key === "Escape" && v.annulerAlignement()) return;  // alignement en cours : abandonné
    if (ev.key === "Delete" && v.retirerAlignementBout()) return;  // bout visé : il suit de nouveau son raccordement
    if (k === "a") alignerDessin3d();  // alignement tangentiel sur une arête (« Kurvenverlauf tangential ausrichten »)
    else if (ev.key === "Enter") validerDessin().catch((e) => message(e.message, true));
    else if (ev.key === "Backspace" || ev.key === "Delete") v.retirerPoint();
    else if (ev.key === "Escape") finirDessin3d();
    else if (ev.key === "Home" || ev.key === "End") v.courber(ev.key === "Home" ? 1 : -1);  // courbure, comme EPLAN
    else if (ev.key === "Tab") v.tournerTangente(ev.shiftKey ? -1 : 1);  // pente de la tangente
    return;
  }
  if (etat.trace2d) {  // tracé dessiné sur la page d'implantation : mêmes touches
    if (["Enter", "Escape", "Backspace", "Delete", "Home", "End", "Tab"].includes(ev.key)) ev.preventDefault();
    if (ev.key === "Escape" && annulerAlignement2d()) return;
    if (ev.key === "Delete" && retirerAlignementBout2d()) return;
    if (k === "a") aligner2d();
    else if (ev.key === "Enter") validerTrace2d().catch((e) => message(e.message, true));
    else if (ev.key === "Backspace" || ev.key === "Delete") retirerPoint2d(ev.key === "Delete");
    else if (ev.key === "Escape") choisirOutil("selection");
    else if (ev.key === "Home" || ev.key === "End") courber2d(ev.key === "Home" ? 1 : -1);
    else if (ev.key === "Tab") tournerTangente2d(ev.shiftKey ? -1 : 1);
    return;
  }
  if (etat.vue3d) {  // vue 3D ouverte : Échap la ferme, les touches de la page ne s'appliquent pas
    if (ev.key === "Escape") fermerVue3d();
    return;
  }
  if (etat.usinages) {  // usinages ouverts : Échap les ferme
    if (ev.key === "Escape") fermerUsinages();
    return;
  }
  if (etat.affectation && (ev.key === "Escape" || ev.key === "Enter")) {  // affectation manuelle au bord de macro
    ev.preventDefault();
    return ev.key === "Enter" ? enregistrerAffectation() : finirAffectation();
  }
  if (ev.key === "Escape") {  // l'outil, puis le surlignage d'un potentiel, puis la sélection multiple
    if (etat.outil === "selection" && etat.surligne != null) { etat.surligne = null; marquerSurligne(); }
    else if (etat.outil === "selection" && selectionCourante().length > 1) { etat.selectionPlus = []; marquerSelection(); }
    choisirOutil("selection");
    return;
  }
  if (etat.outil === "macro" && etat.macro && k === "m") {
    etat.macro.miroir = !etat.macro.miroir;
    $("#ma-miroir").checked = etat.macro.miroir;  // la case du panneau suit la touche M
    aide();
    if (fantome.dernier) fantome(fantome.dernier);
    return;
  }
  if (etat.outil === "placer" && etat.fonction?.macro && k === "m") {
    etat.fonction.miroir = !etat.fonction.miroir;
    aide();
    if (fantome.dernier) fantome(fantome.dernier);  // points et repères de la macro retournée
    return;
  }
  if (ev.key === "Enter" && etat.outil === "polyligne") { ev.preventDefault(); return terminerPolyligne(); }
  if (ev.key === "Enter" && etat.outil === "commentaire_polygone" && etat.dessin) { ev.preventDefault(); return terminerCommentairePolygone(); }
  if (ev.key === "Enter" && etat.outil === "ligne_liaison" && etat.debutCable) { ev.preventDefault(); return terminerLigneLiaison(); }
  if (ev.key === "PageUp") { ev.preventDefault(); return changerPage(-1); }
  if (ev.key === "PageDown") { ev.preventDefault(); return changerPage(1); }
  if (etat.outil === "placer" && etat.fonction && !etat.fonction.macro && ["tab", "r", "m"].includes(k)) {  // variante du symbole à poser
    ev.preventDefault();
    const admises = etat.fonction.variantes;
    const v = k === "tab" ? varianteSuivante(etat.variante, admises, ev.shiftKey ? -1 : 1)
      : k === "r" ? varianteTournee(etat.variante, admises) : varianteMiroir(etat.variante);
    if (admises.includes(v)) etat.variante = v;
    aide();
    if (fantome.dernier) fantome(fantome.dernier);  // points et repères de la nouvelle variante
    return;
  }
  if (k === "r" && OUTILS_POSE.includes(etat.outil)) {
    etat.rotation = (etat.rotation + 90) % 360;
    aide();
    if (fantome.dernier) fantome(fantome.dernier);  // l'aperçu tourne tout de suite (profilé : nouvelle longueur proposée)
    return;
  }
  const sel = etat.selection;
  // S d'une boîte noire sélectionnée pose un symbole dedans ; ailleurs, S reste l'outil de sélection.
  const symboleDansBoite = k === "s" && sel?.type === "boite_noire" && etat.outil === "selection";
  if (TOUCHES[k] && !symboleDansBoite) { choisirOutil(TOUCHES[k]); return; }
  if (!sel || !ecriturePage()) return;
  // Une touche de la sélection (E, Q, D, O…) ouvre souvent une saisie : sans cela, le caractère tapé arrive dans son
  // premier champ, dont le texte est sélectionné, et le remplace (E sur un texte n'en gardait que « e »).
  if (ev.key.length === 1) ev.preventDefault();
  if (ev.key === "Delete" || ev.key === "Backspace") {
    ev.preventDefault();
    await supprimerSelection(sel);
  } else if (k === "r") {
    await tournerSelection();
  } else if (ev.key === "Enter" && (sel.type === "bord_macro" || sel.type === "boite_noire")) {
    ev.preventDefault();
    await montrerMacroCreee(`/${CHEMINS[sel.type]}/${sel.id}/macro`);
  } else if (k === "o" && sel.type === "bord_macro") {  // affecter des objets au bord, dedans ou dehors
    await commencerAffectation(sel.id);
  } else if (k === "e" && sel.type === "bord_macro") {  // nom et variante du bord de macro
    const el = svg()?.querySelector(`[data-id="${sel.id}"]`);
    // Description (« Beschreibung » d'EPLAN) : le nom de la macro créée depuis le bord. Celle d'un bord inséré est le nom
    // de la macro d'origine : renommé, le bord la perd (champ vidé), sauf si elle est saisie.
    const description = el?.dataset.description || "";
    const v = await saisir({ titre: t("bord_macro"), champs: [
      ...champsBordMacro(el?.dataset.nom || "", el?.dataset.variante || "A", el?.dataset.usage || "definissant"),
      { nom: "description", libelle: t("description_macro"), valeur: description },
      // Décocher l'affectation manuelle l'abandonne : le bord contient de nouveau ce qui est dedans.
      ...(el?.dataset.attribution ? [{ nom: "attribution_manuelle", libelle: t("attribution_manuelle"), type: "case", valeur: true }] : [])] });
    if (v === null) return;
    if (v.description === description) {  // inchangée : le serveur la retire si le bord est renommé
      delete v.description;
    }
    await ecrire(`/bords_macro/${sel.id}`, "PATCH", v);
  } else if (await toucheBoiteNoire(k, sel, svg()?.querySelector(`[data-id="${sel.id}"]`))) {
    // touches de la boîte noire traitées
  } else if (k === "d" && sel.type === "liaison") {  // T en point ou en T, propre au nœud (« Als Punkt darstellen »)
    const el = svg()?.querySelector(`[data-id="${sel.id}"]`);
    if (!el || el.dataset.noeud !== "t") { message(() => t("representation_t_seulement"), true); return; }
    const v = await saisir({ titre: t("representation_noeud"), champs: [
      { nom: "representation", libelle: t("representation_noeud"), type: "liste", valeur: el.dataset.representation || "",
        options: [{ valeur: "", libelle: t("representation_projet") }, { valeur: "point", libelle: t("representation_point") },
                  { valeur: "t", libelle: t("representation_t") }] }] });
    if (v !== null) await ecrire(`/liaisons/${sel.id}`, "PATCH", { representation: v.representation || null });
  } else if (k === "o" && sel.type === "liaison") {  // ordre de câblage choisi au nœud (cibles d'EPLAN)
    const el = svg()?.querySelector(`[data-id="${sel.id}"]`);
    if (!el) return;
    const cibles = ciblesSuivantes(el.dataset.bras.split(" "), el.dataset.cibles || "");
    if (await ecrire(`/liaisons/${sel.id}`, "PATCH", { cibles })) {
      message(() => t("ordre_noeud", { o: cibles ? cibles.replaceAll(",", " → ") : t("ordre_lecture") }));
    }
  } else if (k === "m" && sel.type === "placement") {
    // Comme le placement : un symbole sans variante miroir (E à H non admises) reste tel quel, sans requête refusée.
    const el = svg().querySelector(`[data-id="${sel.id}"]`);
    const v = varianteMiroir(el.dataset.variante);
    if (el.dataset.variantes.split(" ").includes(v)) await ecrire(`/placements/${sel.id}`, "PATCH", { variante: v });
  } else if (k === "tab" && (sel.type === "placement" || sel.type === "liaison")) {  // Tab d'EPLAN : variante suivante
    ev.preventDefault();
    const el = svg().querySelector(`[data-id="${sel.id}"]`);
    const v = varianteSuivante(el.dataset.variante, el.dataset.variantes.split(" "), ev.shiftKey ? -1 : 1);
    if (v !== el.dataset.variante) await ecrire(`/${CHEMINS[sel.type]}/${sel.id}`, "PATCH", { variante: v });
  } else if (k === "tab" && ["implantation", "objet_implantation"].includes(sel.type) && tournable(sel)) {
    // Implantation : la variante est l'orientation (Pro Panel) ; Maj+Tab tourne un appareil dans l'autre sens.
    ev.preventDefault();
    await tournerObjet(sel, ev.shiftKey ? -1 : 1);
  } else if (k === "m" && ["implantation", "objet_implantation", "accessoire_implantation"].includes(sel.type)) {
    message(() => t("miroir_implantation"));  // vue de face à l'échelle : rien ne se retourne en miroir
  }
}

// --- Édition : annuler / rétablir, presse-papiers, tout sélectionner, sélection au rectangle, grille -----------------
// Comme EPLAN. La pile d'annulation est tenue par le serveur, par projet et par utilisateur (`tableau.db.annulation`) :
// chaque écriture de l'éditeur la rejoint (`api` envoie X-Tableau-Annulable, et X-Tableau-Groupe pour les écritures d'un
// même geste) ; le haut de la pile vient avec le schéma (`etat.schema.historique`) et donne les libellés « Annuler :
// Déplacer -K1 ». Le presse-papiers garde un extrait de la sélection (JSON du serveur : une macro sans lien) ; il est
// retenu pour les autres onglets (stockage du navigateur) et copié en texte dans le presse-papiers du système quand il
// est disponible ; Ctrl+V lit d'abord celui du système (événement `paste`), sinon le presse-papiers interne.

/** Écriture en cours : verbe du libellé d'annulation (`coller`…) et geste (plusieurs écritures, une opération). */
const operation = { cle: null, groupe: null };

async function enOperation(cle, faire, groupe = false) {
  const avant = { ...operation };
  operation.cle = cle;
  if (groupe) operation.groupe = globalThis.crypto?.randomUUID?.() ?? String(Math.random()).slice(2);
  try { return await faire(); } finally { Object.assign(operation, avant); }
}

/** Libellé d'une opération de la pile : « Déplacer -K1 », « Supprimer 3 objets », « Ajouter la page 7 » ; une opération
 *  de la ligne de commande du même utilisateur (même pile) : « Fusionner 12 objets (ligne de commande) ». */
function texteOperation(o) {
  const l = o?.libelle || {};
  const verbe = T.fr[`op_${l.cle}`] ? t(`op_${l.cle}`) : t("op_modifier");
  const quoi = l.type === "page" ? t("op_page", { p: l.objet || "" })
    : l.objet || (l.type && T.fr[`sel_${l.type}`] ? t(`sel_${l.type}`) : "") || (l.n ? t("n_objets", { n: l.n }) : "");
  const texte = quoi ? `${verbe} ${quoi}` : verbe;
  return l.origine === "cli" ? t("op_cli", { o: texte }) : texte;  // opération venue de la ligne de commande
}

function libelleHistorique(sens) {
  const o = etat.schema?.historique?.[sens];
  return o ? t(`a_${sens}_quoi`, { o: texteOperation(o) }) : t(`a_${sens}`);
}

/** La pile reçoit aussi les commandes de la ligne de commande du même utilisateur (autre processus, relayées par le
 *  flux en direct) : relue aussi quand la fenêtre revient au premier plan, au cas où un événement aurait manqué. */
async function relireHistorique() {
  if (!etat.projet || !etat.schema || rejouer.enCours) return;
  try {
    const h = await appelApi(`/projets/${etat.projet}/historique`);
    if (etat.schema && JSON.stringify(h) !== JSON.stringify(etat.schema.historique)) {
      etat.schema.historique = h;
      rafraichirBarres();
    }
  } catch { /* hors ligne ou déconnecté : la pile se relira au prochain rechargement */ }
}
window.addEventListener("focus", relireHistorique);
document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible") relireHistorique(); });

/** Annuler (Ctrl+Z) ou rétablir (Ctrl+Y) la dernière opération de l'utilisateur ; une autre page touchée s'ouvre. */
async function rejouer(sens) {
  if (rejouer.enCours || !etat.projet) return;
  rejouer.enCours = true;
  try {
    const r = await api(`/projets/${etat.projet}/${sens}`, { method: "POST" });
    etat.selection = null;
    etat.selectionPlus = [];
    try {
      await recharger();
    } catch (x) {  // annulation faite : un rechargement en échec ne doit pas la faire refaire (n° 27)
      message(x.message, true);
      actualiser();
      return;
    }
    if (r.page && r.page !== etat.page && etat.schema.pages.some((p) => p.id === r.page)) await ouvrirPageOnglet(r.page, false);
    rafraichirBarres();
    relancerRecherche();  // onglet Résultats : la liste suit l'annulation (ou le rétablissement)
    message(() => t(sens === "annuler" ? "annule" : "retabli", { o: texteOperation(r) }));
  } catch (e) {
    // Verrou de la page tenu par un autre (409 avec détenteur) ; objet changé depuis par un autre (409, pile vidée).
    message(e.statut === 409 && e.detenteur
      ? () => t(e.cible_feminin ? "refus_verrou_f" : "refus_verrou", { c: e.cible || "", q: e.detenteur, h: heureLocale(e.pris_le) })
      : e.message, true);
    if (e.statut === 409) actualiser();
  } finally {
    rejouer.enCours = false;
  }
}

const MEMO_PRESSE_PAPIERS = "tableau.presse_papiers";
const pressePapiers = { extrait: null, coupe: false, brut: null, apercu: null };
const estExtrait = (x) => x?.format === "tableau/presse-papiers" && !!x.macro;

/** Presse-papiers interne (ou celui qu'un autre onglet a retenu) : `{ extrait, coupe }`, ou null. */
function lirePressePapiers() {
  const brut = lireMemo(MEMO_PRESSE_PAPIERS);
  if (brut && brut !== pressePapiers.brut) {
    try {
      const x = JSON.parse(brut);
      if (estExtrait(x?.extrait)) Object.assign(pressePapiers, { extrait: x.extrait, coupe: !!x.coupe, brut, apercu: x.apercu || null });
    } catch { /* mémo illisible : le presse-papiers interne reste */ }
  }
  etat.pressePapiers = !!pressePapiers.extrait;  // Coller grisé ou non (registre)
  return pressePapiers.extrait ? pressePapiers : null;
}

function garderExtrait(e, coupe, systeme = true, apercu = pressePapiers.apercu) {
  const brut = JSON.stringify({ extrait: e, coupe, apercu });
  Object.assign(pressePapiers, { extrait: e, coupe, brut, apercu });
  etat.pressePapiers = true;
  ecrireMemo(MEMO_PRESSE_PAPIERS, brut);
  if (!systeme) return;
  try { navigator.clipboard?.writeText(JSON.stringify(e))?.catch(() => {}); } catch { /* presse-papiers du système indisponible */ }
}

const idsSelection = () => selectionCourante().map((x) => x.id);
const texteCopie = (cle, n, ignores = 0) => [t(cle, { n }), ignores ? t("non_copies", { n: ignores }) : ""].filter(Boolean).join(" · ");

async function copierSelection() {
  try {
    const apercu = apercuSelection();
    const e = await appelApi(`/pages/${etat.page}/extrait`, { method: "POST", body: { objets: idsSelection() } });
    garderExtrait(e, false, true, apercu);
    rafraichirBarres();
    message(() => texteCopie("copie", e.objets, e.ignores));
  } catch (err) { message(err.message, true); }
}

async function couperSelection() {
  const apercu = apercuSelection();
  const e = await enOperation("couper", () => ecrire(`/pages/${etat.page}/couper`, "POST", { objets: idsSelection() }));
  if (!e) return;
  etat.selection = null;
  etat.selectionPlus = [];
  marquerSelection();
  garderExtrait(e, true, true, apercu);
  rafraichirBarres();
  message(() => texteCopie("coupe", e.objets, e.ignores));
}

/** Dessin de la sélection (clones SVG sans identifiants) pour l'aperçu du collage ; `implantation` : dessiné en mm réels
 *  dans le groupe d'implantation. Trop gros pour la mémoire du navigateur : rien (l'aperçu montre alors le cadre). */
function apercuSelection() {
  const s = svg();
  if (!s) return null;
  const ids = new Set(idsSelection());
  const html = objetsSelectionnables().filter((el) => ids.has(el.dataset.id)).map((el) => {
    const c = el.cloneNode(true);
    for (const x of [c, ...c.querySelectorAll("*")]) {
      x.removeAttribute("data-id");
      x.removeAttribute("data-type");
      x.removeAttribute("id");
      x.classList?.remove("selection");
    }
    return c.outerHTML;
  }).join("");
  return html && html.length < 200000 ? { svg: html, implantation: surImplantation() } : null;
}

// --- Coller : mode d'insertion (« Einfügemodus » d'EPLAN) et extrait accroché au pointeur ------------------
// EPLAN demande, au collage d'éléments qui portent des appareils, comment numéroter leurs repères : ne pas modifier,
// numéroter (-F1 → -F23), numéroter avec marque « ? » (-F1 → -?F23), le format (quels types d'appareils), le préfixe ;
// « Toujours utiliser ce mode » ne pose plus la question (Édition › Mode d'insertion… la rouvre). Puis l'extrait suit
// le pointeur jusqu'au clic ; Échap annule.
const MEMO_MODE_INSERTION = "tableau.mode_insertion";
const MODES_INSERTION = ["inchanges", "numeroter", "marquer"];
const TYPES_NUMEROTES = ["tous", "appareils", "borniers", "fiches", "cables"];

function lireModeInsertion() {
  try {
    const x = JSON.parse(lireMemo(MEMO_MODE_INSERTION) || "null");
    if (x && MODES_INSERTION.includes(x.mode)) return { types: "tous", prefixe: false, toujours: false, ...x };
  } catch { /* mémo illisible : la question est reposée */ }
  return null;
}

/** Fenêtre « Mode d'insertion » ; rend { mode, types, prefixe, toujours }, ou null si annulée. Le mode retenu avec
 *  « Toujours utiliser ce mode » est rendu sans question, sauf `forcer` (menu Édition). */
async function demanderModeInsertion(coupe = false, forcer = false) {
  const m = lireModeInsertion();
  if (m?.toujours && !forcer) return m;
  const v = await saisir({ titre: t("a_mode_insertion"), texte: t("mode_insertion_texte"), champs: [
    { nom: "mode", libelle: t("mode_insertion_mode"), type: "liste", valeur: m?.mode || (coupe ? "inchanges" : "numeroter"),
      options: MODES_INSERTION.map((x) => ({ valeur: x, libelle: t(`insertion_${x}`) })) },
    { nom: "types", libelle: t("format_numerotation"), type: "liste", valeur: m?.types || "tous",
      options: TYPES_NUMEROTES.map((x) => ({ valeur: x, libelle: t(`numerotes_${x}`) })) },
    { nom: "prefixe", libelle: t("numeroter_prefixe"), type: "case", valeur: !!m?.prefixe, aide: t("numeroter_prefixe_aide") },
    { nom: "toujours", libelle: t("toujours_ce_mode"), type: "case", valeur: !!m?.toujours, aide: t("toujours_ce_mode_aide") }] });
  if (v === null) return null;
  ecrireMemo(MEMO_MODE_INSERTION, JSON.stringify(v));
  return v;
}

/** Coller (Ctrl+V) : le presse-papiers (celui du système s'il porte un extrait de tableau, sinon l'interne) ; un extrait
 *  qui porte des appareils demande d'abord le mode d'insertion, puis il suit le pointeur jusqu'au clic (Échap annule). */
async function collerPressePapiers(systeme = null) {
  const pp = lirePressePapiers();
  let e = pp?.extrait || null, coupe = !!pp?.coupe, apercu = pp?.apercu || null;
  if (estExtrait(systeme) && JSON.stringify(systeme) !== JSON.stringify(e)) { e = systeme; coupe = false; apercu = null; }
  if (!e) { message(() => t("r_presse_papiers_vide"), true); return; }
  if (!pageLibre()) return;
  let choix = null;
  if ((e.macro?.appareils || []).length) {
    choix = await demanderModeInsertion(coupe);
    if (!choix) return;
  }
  choisirOutil("coller");
  if (etat.outil !== "coller") return;
  etat.collage = { extrait: e, coupe, apercu, choix };
  aide();
  if (fantome.dernier) fantome(fantome.dernier);
}

/** Aperçu de l'extrait sous le pointeur : son dessin (copié de la page), sinon son cadre, coin haut gauche au point. */
function apercuCollage(ev, s, g, x, y) {
  const c = etat.collage;
  if (!c) return;
  const e = c.extrait, impl = surImplantation(), hote = impl ? s.querySelector("g.impl") : s;
  g.classList.add("apercu-collage");
  if (!hote) return;
  const [px, py] = impl ? coordonneesReelles(ev).map(arrondir) : [x, y];
  if (c.apercu?.svg && !!c.apercu.implantation === impl) {
    g.setAttribute("transform", `translate(${px - (e.x ?? 0)} ${py - (e.y ?? 0)})`);
    g.innerHTML = c.apercu.svg;
  } else {
    g.classList.add("cadre-collage");
    g.innerHTML = `<rect x="${px}" y="${py}" width="${Math.max(e.largeur || 0, 1)}" height="${Math.max(e.hauteur || 0, 1)}"/>`;
  }
  hote.append(g);
}

/** Clic : l'extrait est posé, coin haut gauche au point (mm réels sur une implantation), selon le mode d'insertion. */
async function poserCollage(ev) {
  const c = etat.collage;
  choisirOutil("selection");
  if (!c) return;
  const { extrait: e, coupe, choix } = c;
  const [x, y] = surImplantation() ? coordonneesReelles(ev).map(arrondir) : coordonnees(ev);
  // ce qui a été coupé dans ce projet, collé sans modifier : les mêmes appareils
  const appareils = !choix ? (coupe && e.projet === etat.projet ? "existants" : "nouveaux")
    : choix.mode === "inchanges" && coupe && e.projet === etat.projet ? "existants" : choix.mode;
  const corps = { extrait: e, x, y, appareils, prefixe: !!choix?.prefixe,
                  ...(choix && choix.types && choix.types !== "tous" ? { types: [choix.types] } : {}) };
  const r = await enOperation("coller", () => ecrire(`/pages/${etat.page}/coller`, "POST", corps));
  if (!r) return;
  if (coupe) garderExtrait(e, false, false);  // recollé ensuite : une copie
  selectionnerPoses(r, "colle");
}

async function dupliquerSelection() {
  const d = surImplantation() ? 20 : 10;
  const r = await enOperation("dupliquer", () => ecrire(`/pages/${etat.page}/dupliquer`, "POST", { objets: idsSelection(), dx: d, dy: d }));
  if (r) selectionnerPoses(r, "duplique");
}

function selectionnerPoses(r, cle) {
  choisirObjets((r.poses || []).filter((x) => CHEMINS[x.type]));
  const renum = (r.renumerotations || []).map((x) => `${x.avant} → ${x.apres}`).join(", ");
  message(() => [t(cle, { n: (r.poses || []).length }), renum ? t("renumerote_liste", { l: renum }) : ""].filter(Boolean).join(" · "));
}

/** Objets de la page qu'on sélectionne : ceux de premier niveau (un point ou un texte d'une boîte noire suit sa boîte). */
function objetsSelectionnables() {
  const s = svg();
  if (!s) return [];
  return [...s.querySelectorAll("[data-type][data-id]")].filter((el) => CHEMINS[el.dataset.type]
    && !el.parentElement.closest("[data-type][data-id]") && !el.closest(".fantome, .grille"));
}

function choisirObjets(liste, ajouter = false) {
  const choisis = ajouter ? selectionCourante() : [];
  for (const x of liste) if (!choisis.some((y) => y.id === x.id)) choisis.push({ type: x.type, id: x.id });
  etat.selection = choisis[0] || null;
  etat.selectionPlus = choisis.slice(1);
  marquerSelection();
}

/** Tout sélectionner (Ctrl+A) : chaque objet de la page. */
function toutSelectionner() {
  const els = objetsSelectionnables();
  choisirObjets(els.map((el) => ({ type: el.dataset.type, id: el.dataset.id })));
  message(() => t("tout_selectionne", { n: els.length }));
}

/** Rectangle englobant d'un élément de la page, dans le repère de la page. */
function boiteDansPage(el) {
  const s = svg();
  let b;
  try { b = el.getBBox(); } catch { return null; }
  const m = s.getScreenCTM()?.inverse().multiply(el.getScreenCTM());
  if (!m) return null;
  const pts = [[b.x, b.y], [b.x + b.width, b.y], [b.x, b.y + b.height], [b.x + b.width, b.y + b.height]].map(([x, y]) => {
    const p = s.createSVGPoint();
    p.x = x; p.y = y;
    return p.matrixTransform(m);
  });
  return { x1: Math.min(...pts.map((p) => p.x)), y1: Math.min(...pts.map((p) => p.y)),
           x2: Math.max(...pts.map((p) => p.x)), y2: Math.max(...pts.map((p) => p.y)) };
}

/** Sélection au rectangle, glissé depuis le vide de la page, comme EPLAN et la CAO : de gauche à droite, les objets
 *  entièrement dedans ; de droite à gauche, ceux qu'il touche. Maj : ajoutés à la sélection. Un simple clic dans le
 *  vide vide la sélection. */
function selectionRectangle(ev) {
  const s = svg();
  const depart = coordonneesPage(ev), ecran = [ev.clientX, ev.clientY], ajouter = ev.shiftKey;
  let rect = null, fin = depart;
  const croise = () => fin[0] < depart[0];
  const bouger = (e) => {
    if (!rect && Math.hypot(e.clientX - ecran[0], e.clientY - ecran[1]) < 4) return;
    fin = coordonneesPage(e);
    if (!rect) {
      rect = document.createElementNS(NS, "rect");
      rect.setAttribute("class", "rectangle-selection");
      s.append(rect);
    }
    rect.classList.toggle("croise", croise());
    rect.setAttribute("x", Math.min(depart[0], fin[0]));
    rect.setAttribute("y", Math.min(depart[1], fin[1]));
    rect.setAttribute("width", Math.abs(fin[0] - depart[0]));
    rect.setAttribute("height", Math.abs(fin[1] - depart[1]));
  };
  const lacher = () => {
    window.removeEventListener("pointermove", bouger);
    window.removeEventListener("pointerup", lacher);
    if (!rect) {
      if (!ajouter) { etat.selection = null; etat.selectionPlus = []; marquerSelection(); }
      return;
    }
    rect.remove();
    const [x1, x2] = [depart[0], fin[0]].sort((a, b) => a - b), [y1, y2] = [depart[1], fin[1]].sort((a, b) => a - b);
    const touche = croise();
    const pris = objetsSelectionnables().filter((el) => {
      const b = boiteDansPage(el);
      if (!b) return false;
      return touche ? b.x2 >= x1 && b.x1 <= x2 && b.y2 >= y1 && b.y1 <= y2
        : b.x1 >= x1 - 1e-6 && b.x2 <= x2 + 1e-6 && b.y1 >= y1 - 1e-6 && b.y2 <= y2 + 1e-6;
    });
    choisirObjets(pris.map((el) => ({ type: el.dataset.type, id: el.dataset.id })), ajouter);
  };
  window.addEventListener("pointermove", bouger);
  window.addEventListener("pointerup", lacher);
}

/** Glisser un objet d'une sélection multiple : toute la sélection suit, une seule opération à annuler. */
function deplacerSelection(c, x, y, groupe) {
  const s = svg();
  const els = groupe.map((g) => s.querySelector(`[data-id="${g.id}"]`)).filter((el) => el && el.dataset.x !== undefined);
  const reel = Boolean(c.objet.dataset.echelle);
  const lire = (e) => (reel ? coordonneesReelles(e).map(arrondir) : coordonnees(e));
  const debut = reel ? lire(c.ev) : [x, y];
  const origines = els.map((el) => el.getAttribute("transform") || "");
  const aimant = reel ? aimantDeplacement(els) : null;  // implantation : la sélection s'accroche comme un seul bloc
  const brut = reel ? coordonneesReelles(c.ev) : null;
  const aimantS = reel ? null : aimantSchema(els);  // schéma : repères des points alignés de toute la sélection
  const brutS = aimantS ? coordonneesPage(c.ev) : null;
  let parti = false;  // le pointeur a quitté le point de départ
  let decalage = null;
  const deplacer = (e) => {
    const [x2, y2] = lire(e);
    decalage = [x2 - debut[0], y2 - debut[1]];
    if (aimant || aimantS) {
      if (!parti && Math.hypot(e.clientX - c.ev.clientX, e.clientY - c.ev.clientY) < 3) { decalage = [0, 0]; return; }
      parti = true;
    }
    if (aimant) {
      const [bx, by] = coordonneesReelles(e);
      decalage = aimant.decaler(e, [bx - brut[0], by - brut[1]]);
    } else if (aimantS) {
      const [bx, by] = coordonneesPage(e);
      decalage = aimantS.decaler(e, decalage, [bx - brutS[0], by - brutS[1]]);
    }
    els.forEach((el, i) => el.setAttribute("transform", `translate(${decalage[0]} ${decalage[1]}) ${origines[i]}`));
  };
  const lacher = async () => {
    window.removeEventListener("pointermove", deplacer);
    window.removeEventListener("pointerup", lacher);
    effacerReperes();
    if (!decalage || (decalage[0] === 0 && decalage[1] === 0)) {
      els.forEach((el, i) => (origines[i] ? el.setAttribute("transform", origines[i]) : el.removeAttribute("transform")));
      return;
    }
    await enOperation("deplacer", async () => {
      const restants = [...els];
      while (restants.length) {
        const el = restants[0];
        try {
          await api(`/${CHEMINS[el.dataset.type]}/${el.dataset.id}`, { method: "PATCH",
                                                                         body: { x: +el.dataset.x + decalage[0], y: +el.dataset.y + decalage[1] } });
          restants.shift();
        } catch (e) {
          // Même traitement que les autres écritures (`ecrire`) : refus nommé, dialogue de conflit sur un verrou
          // d'un autre (409), reprise sous droit puis suite du déplacement.
          message(texteRefus(e), true);
          afficherEnLigne();
          if (e.statut === 409 && e.detenteur && await resoudreConflit(e)) continue;
          if (e.statut === 409) actualiser();
          break;
        }
      }
    }, true);
    await recharger();
  };
  window.addEventListener("pointermove", deplacer);
  window.addEventListener("pointerup", lacher);
}

/** Contexte de l'objet seul sélectionné sur la page (F2), ou null. */
function objetSelectionPage() {
  if (!etat.selection || selectionCourante().length !== 1) return null;
  const el = svg()?.querySelector(`[data-id="${etat.selection.id}"]`);
  return el ? contexteObjetPage(el) : null;
}

/** Renommer le repère (F2) : le dernier niveau, dans la structure de l'appareil ; refusé s'il est déjà pris. */
async function renommerRepere(ap) {
  const v = await saisir({ titre: t("a_renommer_repere").replace(/…$/, ""), champs: [
    { nom: "identifiant", libelle: t("repere_identifiant"), valeur: ap.identifiant, requis: true }] });
  if (!v || !v.identifiant.trim() || v.identifiant.trim() === ap.identifiant) return;
  const r = await enOperation("renommer", () => ecrire(`/appareils/${ap.id}`, "PATCH", { identifiant: v.identifiant.trim() }));
  if (r) message(() => t("repere_renomme", { a: ap.repere, n: r.repere }));
}

/** Échanger les repères de deux appareils (« BMK tauschen » d'EPLAN), en une opération. */
async function echangerReperes(ids) {
  if (ids?.length !== 2) { message(() => t("r_deux_appareils"), true); return; }
  const r = await enOperation("echanger", () => ecrire(`/appareils/${ids[0]}/echanger`, "POST", { avec: ids[1] }));
  if (r) message(() => t("reperes_echanges", { a: r.repere, b: r.repere_avec }));
}

/** Définitions de fonction du profil (chargées une fois par profil). */
async function definitionsProfil() {
  if (etat.definitionsProfil?.profil !== etat.profil) {
    let liste = [];
    try { liste = etat.profil ? await api(`/profils/${etat.profil}/definitions`) : []; } catch { liste = []; }
    etat.definitionsProfil = { profil: etat.profil, liste };
  }
  return etat.definitionsProfil.liste;
}

/** Navigateur d'appareils › Nouvelle fonction… : fonction non placée d'une définition quelconque (« Neu » d'EPLAN),
 *  posée ensuite comme les autres (glisser, Placer sur la page). */
async function nouvelleFonction(ap) {
  const defs = (await definitionsProfil()).filter((d) => d.creable);
  if (!defs.length) return;
  const v = await saisir({ titre: `${t("a_nouvelle_fonction")} ${ap.repere}`, champs: [
    { nom: "definition", libelle: t("nf_definition"), type: "liste", valeur: defs[0].code,
      options: defs.map((d) => ({ valeur: d.code, libelle: texteLangue(d.libelle) ? `${texteLangue(d.libelle)} (${d.code})` : d.code })) },
    { nom: "nom", libelle: t("nf_nom"), valeur: "" },
    { nom: "designation", libelle: t("nf_designation"), valeur: "" }] });
  if (!v?.definition) return;
  const r = await enOperation("nouvelle_fonction", () => ecrire(`/appareils/${ap.id}/fonctions`, "POST",
    { definition: v.definition, ...(v.nom ? { nom: v.nom } : {}), ...(v.designation ? { designation: v.designation } : {}) }));
  if (r) message(() => t("fonction_ajoutee", { r: ap.repere, f: r.nom + (r.designation ? `:${r.designation}` : "") }));
}

/** Sélection d'appareils (« Geräteauswahl » d'EPLAN) : les articles dont le modèle de fonctions convient aux fonctions
 *  de l'appareil, les plus proches d'abord ; l'article choisi s'affecte comme « Changer d'article ». */
async function selectionAppareils(ap) {
  const r = await api(`/appareils/${ap.id}/selection`);
  if (!r.articles.length) { message(() => t("sa_aucun", { r: ap.repere }), true); return; }
  const genre = (x) => (x.correspondance === "exacte" ? t("sa_exacte") : x.correspondance === "couvre" ? t("sa_couvre", { n: x.en_trop }) : t("sa_groupe"));
  const v = await saisir({ titre: `${t("a_selection_appareils")} ${ap.repere}`,
    texte: t("sa_besoins", { b: Object.entries(r.besoins).map(([k, n]) => `${k} × ${n}`).join(", ") }), champs: [
      { nom: "article", libelle: t("sa_article"), type: "liste", valeur: r.actuel || r.articles[0].article,
        options: r.articles.map((x) => ({ valeur: x.article, libelle: [x.article, x.designation, genre(x), x.article === r.actuel ? t("sa_actuel") : ""]
          .filter(Boolean).join(" · ") })) }] });
  if (!v?.article || v.article === r.actuel) return;
  const w = await ecrire(`/projets/${etat.projet}/appareils`, "PATCH", { appareils: [ap.id], valeurs: { article: v.article } });
  if (w) message(() => [t("modifies_n", { n: w.modifies.length }), ...(w.articles || []).map(texteRapportArticle)].join(" — "));
}

/** PDF d'une seule page (Fichier › Exporter, menu de la page). */
function ouvrirPdfPage(p) {
  if (p) window.open(`/projets/${etat.projet}/pdf?page=${encodeURIComponent(p.nom_complet)}`, "_blank");
}

// Grille (Affichage › Grille, barre d'état) : points tous les `pas` mm, affichés ou non (retenu par navigateur web) ; les
// points posés s'y accrochent. Schéma : 2,5, 5 ou 10 mm (multiples de la grille du serveur) ; implantation : mm réels.
const grille = { afficher: false, pas: {} };
try {
  const g = JSON.parse(lireMemo("tableau.grille") || "{}");
  grille.afficher = !!g.afficher;
  grille.pas = g.pas && typeof g.pas === "object" ? g.pas : {};
} catch { /* mémo illisible : grille par défaut */ }
const genreGrille = () => (surImplantation() ? "implantation" : "schema");
const pasPossibles = () => (surImplantation() ? [0.5, 1, 5, 10] : [2.5, 5, 10]);
function pasGrille() {
  const d = grille.pas[genreGrille()];
  return pasPossibles().includes(d) ? d : pasPossibles()[0];
}
const entreesPasGrille = () => pasPossibles().map((d) => `pas_grille_${String(d).replace(".", "_")}`);

function reglerGrille({ afficher, pas }) {
  if (afficher !== undefined) grille.afficher = afficher;
  if (pas !== undefined) grille.pas[genreGrille()] = pas;
  ecrireMemo("tableau.grille", JSON.stringify(grille));
  dessinerGrille();
  rafraichirBarres();
}

/** Points de la grille sur la page (sous le pointeur, sans le gêner) ; à faible zoom, un point sur deux, quatre… */
function dessinerGrille() {
  const s = svg();
  if (!s) return;
  s.querySelector("g.grille")?.remove();
  if (!grille.afficher) return;
  const impl = surImplantation() ? s.querySelector("g.impl") : null;
  const echelle = impl ? echellePage() || 1 : 1;
  const pxParUnite = etat.zoom / echelle;
  let d = pasGrille();
  while (d * pxParUnite < 6) d *= 2;
  const vb = s.viewBox.baseVal;
  let coins = [[vb.x, vb.y], [vb.x + vb.width, vb.y + vb.height]];
  if (impl) {  // coins de la page dans le repère du groupe d'implantation (mm réels)
    const m = impl.getCTM()?.inverse();
    if (!m) return;
    coins = coins.map(([x, y]) => { const p = s.createSVGPoint(); p.x = x; p.y = y; const q = p.matrixTransform(m); return [q.x, q.y]; });
  }
  const [x1, x2] = [coins[0][0], coins[1][0]].sort((a, b) => a - b), [y1, y2] = [coins[0][1], coins[1][1]].sort((a, b) => a - b);
  const r = Math.max(0.05, 0.9 / pxParUnite);
  const g = document.createElementNS(NS, "g");
  g.setAttribute("class", "grille");
  g.setAttribute("aria-hidden", "true");
  g.innerHTML = `<defs><pattern id="motif-grille" x="0" y="0" width="${d}" height="${d}" patternUnits="userSpaceOnUse">`
    + `<circle cx="0" cy="0" r="${r}"/><circle cx="${d}" cy="0" r="${r}"/><circle cx="0" cy="${d}" r="${r}"/><circle cx="${d}" cy="${d}" r="${r}"/>`
    + `</pattern></defs><rect x="${x1}" y="${y1}" width="${x2 - x1}" height="${y2 - y1}" fill="url(#motif-grille)"/>`;
  (impl || s).append(g);
}

// --- pages, appareils, bornes ----------------------------------------------------------------------

/** Structures du projet proposées dans une liste : combinaisons déjà employées par les pages et les appareils,
 *  puis chaque repère seul (les repères se créent dans le panneau Structures). */
function structuresConnues() {
  const s = etat.schema;
  if (!s) return [];
  const employees = [...s.pages.map((p) => p.structure), ...s.appareils.map((a) => a.structure)].filter(Boolean);
  // Combinaison du premier repère de chaque aspect (=A1+S01&EFS), puis chaque repère seul.
  const premiers = [...new Map(s.structures.map((r) => [r.aspect, r.texte])).values()].join("");
  return [...new Set([...employees, premiers, ...s.structures.map((r) => r.texte)].filter(Boolean))];
}

// Créer une page : une seule fenêtre (numéro, nom, structure, type ; échelle et vue d'une page d'implantation,
// formulaire d'une page de garde).
async function nouvellePage({ reference = null, sens = 1, type = null } = {}) {
  const pages = etat.schema.pages, courante = reference || pageCourante();
  const nums = pages.filter((p) => p.structure === (courante?.structure ?? p.structure))
    .map((p) => parseInt(p.numero, 10)).filter((n) => !Number.isNaN(n));
  // Avant / après une page (menu contextuel de l'arborescence) : le numéro libre le plus proche de ce côté-là.
  let numero = String(nums.length ? Math.max(...nums) + 1 : 1);
  const n = reference ? parseInt(reference.numero, 10) : NaN;
  if (!Number.isNaN(n)) {
    let k = n + sens;
    while (k > 0 && nums.includes(k)) k += sens;
    numero = k > 0 ? String(k) : "";
  }
  const gardes = (etat.schema.projet.formulaires || []).filter((x) => x.usage === "garde");
  const types = etat.schema.projet.types_page || ["multipolaire"];
  const structures = structuresConnues();
  const v = await saisir({ titre: t("nouvelle_page_titre"), ok: t("creer"), champs: [
    { nom: "numero", libelle: t("numero_page"), valeur: numero, requis: true },
    { nom: "nom", libelle: t("nom_page") },
    { nom: "structure", libelle: t("structure_page"), valeur: courante?.structure ?? pages[0]?.structure ?? structures[0] ?? "",
      suggestions: structures, aide: t("structure_aide") },
    { nom: "type", libelle: t("type_page"), type: "liste",
      valeur: type && types.includes(type) ? type : courante?.type && types.includes(courante.type) ? courante.type : types[0],
      options: types.map((x) => ({ valeur: x, libelle: t(`type_page_${x}`) })) },
    { nom: "echelle", libelle: t("echelle_page"), valeur: courante?.echelle || "1:5", aide: t("seulement_implantation"),
      motif: /^\d+([.,]\d+)?(\s*:\s*\d+([.,]\d+)?)?$/ },
    { nom: "vue", libelle: t("vue"), type: "liste", valeur: "face", aide: t("seulement_implantation"),
      options: ["face", "porte", "gauche", "droite"].map((x) => ({ valeur: x, libelle: t(`vue_${x}`) })) },
    ...(gardes.length ? [{ nom: "formulaire", libelle: t("formulaire_garde"), type: "liste", aide: t("seulement_garde"),
                           options: gardes.map((g) => ({ valeur: g.code, libelle: g.libelle })) }] : []),
  ], valider: (x) => (pages.some((p) => p.numero === x.numero && (p.structure || "") === x.structure)
    ? t("page_existe", { p: `${x.structure}/${x.numero}` }) : null) });
  if (v === null) return;
  const impl = v.type === "implantation";
  const r = await ecrire(`/projets/${etat.projet}/pages`, "POST", { numero: v.numero, nom: v.nom, structure: v.structure || null,
    type: v.type, echelle: impl ? v.echelle || null : null, vue: impl ? v.vue : null,
    formulaire: v.type === "garde" ? v.formulaire || null : null });
  if (r) await choisirPage(r.id);
}

async function supprimerPage(page = null) {
  const p = page || pageCourante();
  if (!p || !(await confirmer(t("confirmer_suppression_page", { p: p.nom_complet }), t("supprimer")))) return;
  const i = etat.schema.pages.indexOf(p);
  const r = await ecrire(`/pages/${p.id}?vider=true`, "DELETE");  // avec son contenu, comme EPLAN
  if (!r) return;
  etat.onglets.pages = etat.onglets.pages.filter((x) => x !== p.id);
  if (p.id !== etat.page) { ecrireOnglets(); afficherOnglets(); return; }
  const pages = etat.schema.pages;
  await choisirPage(pages[Math.min(i, pages.length - 1)]?.id || "");
}

// La recherche se fait côté serveur (référence, désignation, catégorie, fabricant, identifiants).
let rechercheArticles = 0;
async function chercherArticles(ev) {
  const q = (ev?.target || $("#na-article")).value.trim();
  if (!etat.profil) return;
  const n = ++rechercheArticles;
  let liste;
  try {
    liste = await api(`/profils/${etat.profil}/articles?limite=30${q ? `&q=${encodeURIComponent(q)}` : ""}`);
  } catch { return; /* catalogue indisponible */ }
  if (n !== rechercheArticles) return; // une recherche plus récente est partie
  options($("#na-articles"), liste, (a) => a.cle, (a) => `${texteLangue(a.designation)} (${a.categorie})`);
}

async function nouvelAppareil() {
  const article = $("#na-article").value.trim();
  if (!article) { message(() => t("article_requis"), true); return; }
  const corps = { article, structure: $("#na-structure").value.trim() || null, identifiant: $("#na-identifiant").value.trim() || null,
                  libelle: $("#na-libelle").value.trim() || null };
  const r = await ecrire(`/projets/${etat.projet}/appareils`, "POST", corps);
  if (!r) return;
  const ap = etat.schema.appareils.find((a) => a.id === r.id);
  message(() => `${t("appareil_cree")}${dp()}${ap?.repere ?? ""}`);
  $("#na-identifiant").value = "";
  $("#na-libelle").value = "";
  $("#filtre").value = ap?.repere ?? "";
  afficherAppareils();
  // L'appareil créé : dans le navigateur d'appareils (filtré sur son repère), prêt à placer.
  $("#nouvel-appareil").close();
  ACTIONS.nav_appareils.faire();
}

async function ajouterBornes(ap) {
  const v = await saisir({ titre: `${t("bornes")} ${ap.repere}`, champs: [
    // L'article des bornes du bornier d'abord (celui d'où il vient), sinon le dernier article de borne saisi.
    { nom: "article", libelle: t("article_borne"), valeur: ap.article || etat.articleBorne, requis: true, articles: true },
    { nom: "nombre", libelle: t("nombre_bornes"), valeur: "1", requis: true, motif: /^[1-9]\d*$/ },
    // Motif de numérotation (« Neue Funktionen » d'EPLAN) : une borne par désignation, le nombre est alors ignoré.
    { nom: "motif", libelle: t("motif_bornes"), valeur: "", indication: "L1;L2;L3;N;PE" }] });
  if (v === null) return;
  etat.articleBorne = v.article;
  ecrireMemo("tableau.article_borne", v.article);
  await ecrire(`/appareils/${ap.id}/bornes`, "POST", { article: v.article, nombre: +v.nombre, motif: v.motif || null });
}

// --- éditeur de bornier : bornes dans l'ordre, côtés extérieur (point 1) et intérieur (point 2) ---------

async function ouvrirBornier(id) {
  etat.bornier = id;
  await reserver($("#bornier"), [id]);
  await afficherBornier();
  if (!$("#bornier").open) $("#bornier").showModal();
}

async function actionBornier(chemin, methode, corps) {
  if (await ecrire(chemin, methode, corps)) await afficherBornier();
}

function bouton(texte, action, titre) {
  const b = document.createElement("button");
  b.textContent = texte;
  if (titre) b.title = titre;
  b.onclick = action;
  return b;
}

async function afficherBornier() {
  let b;
  try { b = await api(`/appareils/${etat.bornier}/bornier`); } catch (e) { message(e.message, true); return; }
  $("#bornier-titre").textContent = `${t("bornier")} ${b.repere}`;
  const rangs = Math.max(0, ...b.bornes.map((x) => x.rang));
  // Rangée comme l'éditeur de bornier d'EPLAN : les accessoires alignables (plaque d'extrémité, butée) en lignes grisées,
  // avant la première ligne ou après la dernière ligne de leur borne.
  const ligneAccessoire = (a, rang) => ({ id: `acc:${a.borne_id}:${a.index}`, accessoire: a, rang, borne: "", niveau: null, principale: true,
                                          article: a.article, texte: a.designation, exterieur: [], interieur: [], potentiel: null,
                                          ponts: [], categorie: "", adresse_automate: null });
  const lignes = [];
  b.bornes.forEach((x, i) => {
    const premiere = i === 0 || b.bornes[i - 1].rang !== x.rang, derniere = i === b.bornes.length - 1 || b.bornes[i + 1].rang !== x.rang;
    const acc = b.accessoires.filter((a) => a.borne === x.borne && b.bornes.find((y) => y.rang === x.rang && y.id === a.borne_id));
    if (premiere) lignes.push(...acc.filter((a) => a.position === "avant").map((a) => ligneAccessoire(a, x.rang)));
    lignes.push(x);
    if (derniere) lignes.push(...acc.filter((a) => a.position !== "avant").map((a) => ligneAccessoire(a, x.rang)));
  });
  // Navigateur de bornier en vue liste (colonnes, tri, filtre) ; la case de chaque borne (sur sa première ligne)
  // choisit les bornes de l'édition en masse de l'article.
  const choix = (x, td) => {
    if (x.accessoire) return;
    const i = b.bornes.indexOf(x);
    if (i > 0 && b.bornes[i - 1].rang === x.rang) return;
    const c = document.createElement("input");
    c.type = "checkbox";
    c.className = "choix-borne";
    c.value = x.id;
    td.append(c);
  };
  const actions = (x, td) => {
    if (x.accessoire) {
      td.append(bouton("✕", () => actionBornier(`/bornes/${x.accessoire.borne_id}/accessoires/${x.accessoire.index}`, "DELETE"),
                       t("retirer_accessoire")));
      return;
    }
    const i = b.bornes.indexOf(x);
    if (!x.principale) td.append(bouton("★", () => actionBornier(`/bornes/${x.id}/principale`, "POST", {}), t("rendre_principale")));
    td.append(bouton(x.reserve ? t("plus_reserve") : t("reserve"),
                     () => actionBornier(`/bornes/${x.id}/reserve`, "POST", { reserve: !x.reserve })));
    td.append(bouton(t("pont_suivante"), async () => {
      const suivante = b.bornes.slice(i + 1).find((y) => y.rang > x.rang && y.niveau === x.niveau);
      if (!suivante) { message(() => t("aucune_suivante"), true); return; }
      const type = await demander("type_pont", "enfichable", { titre: `${x.borne} → ${suivante.borne}`, champ: { type: "liste",
        options: TYPES_PONT.map((p) => ({ valeur: p, libelle: t(`pont_${p}`) })) } });
      if (type) await actionBornier(`/appareils/${b.id}/ponts`, "POST", { a: x.id, b: suivante.id, type });
    }));
    for (const p of x.ponts) {
      if (p.type === "commutable")  // pont commutable : ouvert ou fermé (« Schaltbrücke » d'EPLAN)
        td.append(bouton(p.ouvert ? `⊘ ${p.vers_borne}` : `⇌ ${p.vers_borne}`, () => actionBornier(`/ponts/${p.id}`, "PATCH", { ouvert: !p.ouvert }),
                         t(p.ouvert ? "pont_fermer" : "pont_ouvrir", { b: p.vers })));
      td.append(bouton(`✕ ${p.vers_borne}`, () => actionBornier(`/ponts/${p.id}`, "DELETE"), t("supprimer_pont", { b: p.vers })));
    }
    if (x.rang > 1) td.append(bouton("↑", () => actionBornier(`/bornes/${x.id}/deplacer`, "POST", { position: x.rang - 1 }), t("monter")));
    if (x.rang < rangs) td.append(bouton("↓", () => actionBornier(`/bornes/${x.id}/deplacer`, "POST", { position: x.rang + 1 }), t("descendre")));
  };
  vueListe({
    nav: "bornier", hote: $("#bornier-liste"), lignes, id: (x) => x.id,
    menu: (choisis, x) => (x.accessoire
      ? { type: "accessoire_bornier", objet: { type: "accessoire_bornier", accessoire: x.accessoire, bornier: b,
                                               entete: { titre: x.accessoire.designation || x.accessoire.article, sous: `${t("accessoire_ligne")} · ${b.repere}:${x.accessoire.borne}` } } }
      : { type: "borne", objet: { type: "borne", borne: x, bornier: b, rangs,
                                  entete: { titre: `${b.repere}:${x.borne}`, sous: [t(x.principale ? "borne_principale" : "borne_auxiliaire"), x.article].filter(Boolean).join(" · ") } } }),
    classe: (x) => [x.accessoire ? "accessoire" : "", x.reserve ? "reserve" : "", x.principale ? "" : "auxiliaire"].join(" ").trim(),
    colonnes: [
      colonne("choix", "", null, { fixe: true, classe: "ecriture", rendu: choix, entete: (th) => {
        const tout = document.createElement("input");
        tout.type = "checkbox";
        tout.title = t("tout_cocher");
        tout.onchange = () => { for (const c of $("#bornier-liste").querySelectorAll(".choix-borne")) c.checked = tout.checked; };
        th.append(tout);
      } }),
      colonne("rang", t("rang"), (x) => x.rang),
      colonne("borne", t("borne"), (x) => x.borne),
      colonne("niveau", t("niveau"), (x) => x.niveau),
      colonne("principale", t("principale_col"), (x) => (x.principale ? "P" : "A"), { rendu: (x, td) => {
        td.textContent = x.principale ? "P" : "A";
        td.title = t(x.principale ? "borne_principale" : "borne_auxiliaire");
      } }),
      colonne("article", t("article"), (x) => x.article),
      colonne("texte", t("texte_col"), (x) => x.texte),
      colonne("exterieur", t("exterieur"), (x) => x.exterieur.join(", ")),
      colonne("interieur", t("interieur"), (x) => x.interieur.join(", ")),
      colonne("potentiel", t("potentiel_col"), (x) => x.potentiel),
      colonne("ponts", t("ponts"), (x) => x.ponts.map((p) => `${p.vers_borne} (${t(`pont_${p.type}`)}${p.ouvert ? ` ${t("borne_ouverte")}` : ""})`).join(", ")),
      colonne("categorie", t("categorie_col"), (x) => (x.accessoire ? t("accessoire_ligne") : [
        t(`categorie_borne_${x.categorie}`), x.ouverte ? t("borne_ouverte") : "", x.verrou ? "🔒" : "", x.cotes_permutes ? "⇄" : ""].filter(Boolean).join(" ")),
              { rendu: (x, td) => {
                td.textContent = x.accessoire ? t("accessoire_ligne") : [t(`categorie_borne_${x.categorie}`), x.ouverte ? t("borne_ouverte") : "",
                                                                         x.verrou ? "🔒" : "", x.cotes_permutes ? "⇄" : ""].filter(Boolean).join(" ");
                if (x.cotes_permutes) td.title = t("cotes_permutes");
              } }),
      colonne("adresse_automate", t("adresse_automate_col"), (x) => x.adresse_automate),
      colonne("actions", "", null, { fixe: true, classe: "ecriture", rendu: actions }),
    ],
  });
}

async function articleDesBornes() {
  const ids = [...document.querySelectorAll("#bornier .choix-borne:checked")].map((c) => c.value);
  if (!ids.length) { message(() => t("aucune_cochee"), true); return; }
  const article = await demander("article_des_bornes", etat.articleBorne, { titre: t("article_bornes"),
                                                                          champ: { libelle: t("article_des_bornes", { n: ids.length }), requis: true, articles: true } });
  if (!article) return;
  etat.articleBorne = article;
  if (await ecrire(`/appareils/${etat.bornier}/bornes/article`, "POST", { article, bornes: ids })) {
    message(() => t("bornes_changees", { a: article, n: ids.length }));
    await afficherBornier();
  }
}

// Édition en masse des propriétés des bornes cochées (« Klemmleiste bearbeiten » d'EPLAN) : texte de fonction,
// réserve, propriétés libres, article (les étages suivent l'article), désignations de tous les points ; tout ou rien.
async function proprietesDesBornes() {
  const ids = [...document.querySelectorAll("#bornier .choix-borne:checked")].map((c) => c.value);
  if (!ids.length) { message(() => t("aucune_cochee"), true); return; }
  const v = await saisir({ titre: t("proprietes_des_bornes", { n: ids.length }), champs: [
    { nom: "changer_texte", libelle: t("changer_texte_borne"), type: "case", valeur: false },
    { nom: "texte", libelle: t("texte_borne"), valeur: "" },
    { nom: "reserve", libelle: t("reserve_bornes"), type: "liste", valeur: "",
      options: [{ valeur: "", libelle: t("inchangee") }, { valeur: "oui", libelle: t("oui_reserve") }, { valeur: "non", libelle: t("non_reserve") }] },
    { nom: "proprietes", libelle: t("proprietes_libres_bornes"), valeur: "" },
    { nom: "article", libelle: t("article_masse"), valeur: "", articles: true },
    { nom: "points", libelle: t("points_bornes"), valeur: "", indication: "1;2" },
    { nom: "categorie", libelle: t("categorie_bornes"), type: "liste", valeur: "",
      options: [{ valeur: "", libelle: t("inchangee") }, { valeur: "-", libelle: t("categorie_article") },
                ...CATEGORIES_BORNE.map((c) => ({ valeur: c, libelle: t(`categorie_borne_${c}`) }))] },
    { nom: "ouverte", libelle: t("ouverte_bornes"), type: "liste", valeur: "",
      options: [{ valeur: "", libelle: t("inchangee") }, { valeur: "oui", libelle: t("ouverte_oui") }, { valeur: "non", libelle: t("ouverte_non") }] },
    { nom: "verrou", libelle: t("verrou_bornes"), type: "liste", valeur: "",
      options: [{ valeur: "", libelle: t("inchangee") }, { valeur: "oui", libelle: t("verrou_oui") }, { valeur: "non", libelle: t("verrou_non") }] },
    { nom: "adresse_automate", libelle: t("adresse_automate_bornes"), valeur: "", indication: "%I0.0" }] });
  if (v === null) return;
  const valeurs = {};
  if (v.categorie) valeurs.categorie = v.categorie === "-" ? "" : v.categorie;
  if (v.ouverte) valeurs.ouverte = v.ouverte === "oui";
  if (v.verrou) valeurs.verrou = v.verrou === "oui";
  if (v.adresse_automate) valeurs.adresse_automate = v.adresse_automate === "-" ? "" : v.adresse_automate;
  if (v.changer_texte) valeurs.texte = v.texte;
  if (v.points) valeurs.points = v.points;  // « Anschlussbezeichnungen (alle) » : ¶ entre les désignations
  if (v.reserve) valeurs.reserve = v.reserve === "oui";
  const proprietes = {};
  for (const morceau of v.proprietes.split(";")) {
    const i = morceau.indexOf("=");
    if (i > 0) proprietes[morceau.slice(0, i).trim()] = morceau.slice(i + 1).trim() || null;
  }
  if (Object.keys(proprietes).length) valeurs.proprietes = proprietes;
  if (v.article) valeurs.article = v.article;
  if (!Object.keys(valeurs).length) return;
  if (await ecrire(`/appareils/${etat.bornier}/bornes`, "PATCH", { bornes: ids, valeurs })) {
    message(() => t("bornes_modifiees", { n: ids.length }));
    await afficherBornier();
  }
}

// Schéma de numérotation (EPLAN) : préfixe et pas, ou table de désignations remises dans l'ordre ; seulement les bornes
// cochées s'il y en a.
async function renumeroterBornier() {
  const ids = [...document.querySelectorAll("#bornier .choix-borne:checked")].map((c) => c.value);
  const v = await saisir({ titre: t("renumeroter"), champs: [
    { nom: "debut", libelle: t("debut_numerotation"), valeur: "1", requis: true, motif: /^\d+$/ },
    { nom: "pas", libelle: t("pas_numerotation"), valeur: "1", requis: true, motif: /^[1-9]\d*$/ },
    { nom: "prefixe", libelle: t("prefixe_numerotation"), valeur: "" },
    { nom: "schema", libelle: t("schema_numerotation"), valeur: "", indication: "L1;L2;L3;N;PE" },
    { nom: "garder", libelle: t("garder_reserves"), type: "case", valeur: true },
    { nom: "terre", libelle: t("garder_terre"), type: "case", valeur: false }] });
  if (v === null) return;
  await actionBornier(`/appareils/${etat.bornier}/numeroter`, "POST", { debut: +v.debut, pas: +v.pas, prefixe: v.prefixe,
    schema: v.schema || null, garder_reserves: v.garder, garder_terre: v.terre, bornes: ids.length ? ids : null });
}

// Bornes visées : celles cochées dans l'éditeur de bornier, sinon celle du menu contextuel.
function bornesVisees(borne) {
  const ids = [...document.querySelectorAll("#bornier .choix-borne:checked")].map((c) => c.value);
  return ids.length ? ids : borne ? [borne.id] : [];
}

// « Intérieur / extérieur permuter » d'EPLAN.
async function permuterBornes(borne) {
  const ids = bornesVisees(borne);
  if (!ids.length) { message(() => t("aucune_cochee"), true); return; }
  if (await ecrire(`/appareils/${etat.bornier}/bornes/permuter`, "POST", { bornes: ids })) {
    message(() => t("bornes_permutees", { n: ids.length }));
    await afficherBornier();
  }
}

// Accessoire alignable (plaque d'extrémité, butée, cloison) avant ou après les bornes visées, comme EPLAN.
async function accessoireBornes(borne) {
  const ids = bornesVisees(borne);
  if (!ids.length) { message(() => t("aucune_cochee"), true); return; }
  const v = await saisir({ titre: t("accessoire_titre"), champs: [
    { nom: "article", libelle: t("accessoire_article"), valeur: etat.articleAccessoire || "", requis: true, articles: true },
    { nom: "position", libelle: t("accessoire_position"), type: "liste", valeur: "apres",
      options: ["avant", "apres"].map((p) => ({ valeur: p, libelle: t(`accessoire_${p}`) })) },
    { nom: "nombre", libelle: t("accessoire_nombre"), valeur: "1", requis: true, motif: /^[1-9]\d*$/ }] });
  if (v === null) return;
  etat.articleAccessoire = v.article;
  if (await ecrire(`/appareils/${etat.bornier}/bornes/accessoires`, "POST", { bornes: ids, article: v.article, position: v.position, nombre: +v.nombre })) {
    message(() => t("accessoires_ajoutes", { a: v.article, n: ids.length }));
    await afficherBornier();
  }
}

// Détacher un accessoire de sa borne et l'attacher à une autre (glisser-déposer de l'éditeur de bornier d'EPLAN).
async function deplacerAccessoire(a, b) {
  const principales = b.bornes.filter((x) => x.principale);
  const v = await saisir({ titre: t("a_accessoire_deplacer"), champs: [
    { nom: "cible", libelle: t("accessoire_borne"), type: "liste", valeur: a.borne_id,
      options: principales.map((x) => ({ valeur: x.id, libelle: `${b.repere}:${x.borne}` })) },
    { nom: "position", libelle: t("accessoire_position"), type: "liste", valeur: a.position,
      options: ["avant", "apres"].map((p) => ({ valeur: p, libelle: t(`accessoire_${p}`) })) }] });
  if (v === null) return;
  await actionBornier(`/bornes/${a.borne_id}/accessoires/${a.index}/deplacer`, "POST", { cible: v.cible, position: v.position });
}

// --- éditeur de fiche : broches dans l'ordre, côtés extérieur (mâle) et intérieur (femelle) -------------

async function ouvrirFiche(id) {
  etat.fiche = id;
  await reserver($("#fiche"), [id]);
  await afficherFiche();
  if (!$("#fiche").open) $("#fiche").showModal();
}

async function afficherFiche() {
  let x;
  try { x = await api(`/appareils/${etat.fiche}/fiche`); } catch (e) { message(e.message, true); return; }
  $("#fiche-titre").textContent = `${t("fiche")} ${x.repere}` + (x.reference ? ` (${x.reference})` : "")
    + (x.chaine.length > 2 ? ` · ${t("chaine", { r: x.chaine.join(" = ") })}` : x.appariee ? ` · ${t("appariee", { r: x.appariee.repere })}` : "");
  etat.ficheAppariee = x.appariee;
  $("#fiche-apparier").hidden = !ecritureSur($("#fiche"));
  $("#fiche-enficher").hidden = !ecritureSur($("#fiche"));
  const tbody = $("#fiche tbody");
  tbody.innerHTML = "";
  for (const b of x.broches) {
    const tr = document.createElement("tr");
    if (!b.representations) tr.className = "libre";
    // Câble raccordé à la broche (de chaque côté) et son conducteur, comme le plan de fiche d'EPLAN.
    const cables = b.raccords.filter((r) => r.cable).map((r) => r.conducteur ? `${r.cable}:${r.conducteur}` : r.cable);
    for (const c of [b.rang, b.broche ?? "", b.type, b.exterieur.join(", "), b.interieur.join(", "), cables.join(", "),
                     b.potentiel ?? "", b.representations ? "✓" : ""]) {
      const td = document.createElement("td");
      td.textContent = c;
      tr.append(td);
    }
    tbody.append(tr);
  }
}

// Fiches de plusieurs appareils (comme EPLAN) : la fiche mâle s'apparie à une fiche femelle d'un autre repère ;
// le plan de fiche les montre ensemble (côté extérieur la mâle, côté intérieur la femelle).
async function apparierFiche() {
  const fiches = etat.schema.appareils.filter((a) => a.fiche && a.id !== etat.fiche);
  const v = await saisir({ titre: t("apparier"), champs: [{ nom: "femelle", libelle: t("fiche_femelle"), type: "liste",
    valeur: fiches.find((a) => a.repere === etat.ficheAppariee?.repere)?.id ?? "",
    options: [{ valeur: "", libelle: t("aucun_appariement") }, ...fiches.map((a) => ({ valeur: a.id, libelle: a.repere }))] }] });
  if (v === null) return;
  if (!v.femelle) await ecrire(`/appareils/${etat.fiche}/apparier`, "DELETE");
  else await ecrire(`/appareils/${etat.fiche}/apparier`, "POST", { femelle: v.femelle });
  await afficherFiche();
}

// Connecteur de câble enfiché : la fiche (d'un câble confectionné) dans l'embase d'un appareil ; la fiche mâle des
// deux porte l'appariement.
async function enficherFiche() {
  const fiches = etat.schema.appareils.filter((a) => a.fiche && a.id !== etat.fiche);
  const v = await saisir({ titre: t("enficher"), champs: [{ nom: "embase", libelle: t("embase"), type: "liste", requis: true,
    valeur: fiches[0]?.id ?? "", options: fiches.map((a) => ({ valeur: a.id, libelle: a.repere })) }] });
  if (v === null || !v.embase) return;
  await ecrire(`/appareils/${etat.fiche}/enficher`, "POST", { embase: v.embase });
  await afficherFiche();
}

async function ajouterBroches(ap) {
  const v = await saisir({ titre: `${t("plus_broches")} ${ap.repere}`, champs: [
    { nom: "type", libelle: t("type_broches"), type: "liste", valeur: "male",
      options: ["male", "femelle", "paire"].map((x) => ({ valeur: x, libelle: t(`broche_${x}`) })) },
    { nom: "nombre", libelle: t("nombre_broches"), valeur: "1", requis: true, motif: /^[1-9]\d*$/ }] });
  if (v === null) return;
  await ecrire(`/appareils/${ap.id}/broches`, "POST", { type: v.type, nombre: +v.nombre });
}

// --- liste des entrées-sorties d'une carte d'automate : adresse, mnémonique, texte de fonction saisis ---------

async function ouvrirAutomate(id) {
  etat.automate = id;
  await reserver($("#automate"), [id]);
  await afficherAutomate();
  if (!$("#automate").open) $("#automate").showModal();
}

function champAutomate(pt, cle) {
  const td = document.createElement("td");
  if (!ecritureSur($("#automate"))) { td.textContent = pt[cle] ?? ""; return td; }
  const i = document.createElement("input");
  i.value = pt[cle] ?? "";
  i.size = cle === "texte" ? 24 : cle === "mnemonique" ? 16 : cle === "bus" ? 10 : 8;
  i.onchange = async () => {
    if (await ecrire(`/points_automate/${pt.id}`, "PATCH", { [cle]: i.value.trim() })) await afficherAutomate();
  };
  td.append(i);
  return td;
}

async function afficherAutomate() {
  let x;
  try { x = await api(`/appareils/${etat.automate}/automate`); } catch (e) { message(e.message, true); return; }
  etat.carteAutomate = x;
  $("#automate-titre").textContent = `${t("automate")} ${x.repere}` + (x.reference ? ` (${x.reference})` : "") + " · "
    + t("reglages_carte", { a: x.station ?? "-", c: x.chassis ?? "-", e: x.emplacement ?? "-", d: x.adresse_depart ?? "-", f: x.format ?? "-" })
    + (x.format_source === "station" ? ` (${t("format_station")})` : "") + (x.cpu ? ` · ${t("cpu")}` : "")
    + ((x.noms_cpu ?? []).length ? ` ${x.noms_cpu.join(", ")}` : "");
  const tbody = $("#automate tbody");
  tbody.innerHTML = "";
  for (const pt of x.points) {
    const tr = document.createElement("tr");
    if (!pt.representations) tr.className = "libre";
    const td = (c) => { const e = document.createElement("td"); e.textContent = c; return e; };
    // Un point de bus porte le nom du bus et son adresse de station (saisis) à la place de l'adresse d'E/S.
    const bus = pt.type === "bus";
    // Point multipolaire : ses pôles (un point de connexion par conducteur) entre crochets.
    const nom = td((pt.point ?? "") + (pt.poles.length > 1 ? ` [${pt.poles.join(" ")}]` : ""));
    if (ecritureSur($("#automate"))) {
      const b = bouton("✎", () => polesAutomate(pt), t("poles_point"));
      b.classList.add("modifier-poles");
      nom.append(" ", b);
    }
    tr.append(td(pt.rang), nom, td(pt.type), champAutomate(pt, "adresse"), champAutomate(pt, "mnemonique"),
              champAutomate(pt, "texte"), bus ? champAutomate(pt, "bus") : td(""), bus ? champAutomate(pt, "adresse_station") : td(""),
              td(pt.cibles.join(", ")), td(pt.potentiel ?? ""), td(pt.pages.join(" ")));
    tbody.append(tr);
  }
}

// Pôles d'un point multipolaire (EPLAN : point représenté en multipolaire, un point de connexion par conducteur) :
// désignations séparées par des virgules, `{d}` vaut la désignation du point ; un seul pôle : unipolaire.
async function polesAutomate(pt) {
  const v = await saisir({ titre: `${t("poles_point")} ${pt.point ?? ""}`, champs: [
    { nom: "poles", libelle: t("poles_aide"), valeur: pt.poles.join(", "), requis: true }] });
  if (v === null) return;
  if (await ecrire(`/points_automate/${pt.id}`, "PATCH", { poles: v.poles })) await afficherAutomate();
}

// Réglages par CPU, comme EPLAN : la carte est une CPU (« SPS-Karte ist CPU »), son format d'adresse (porté par la
// CPU, hérité par les cartes qu'elle traite) et les noms de CPU (« CPU: Name » : celui de la CPU, ou ceux des CPU qui
// traitent la carte dans une station à plusieurs CPU).
async function stationAutomate() {
  const x = etat.carteAutomate;
  if (!x?.station) { message(() => t("carte_sans_station"), true); return; }
  const v = await saisir({ titre: `${t("station")} ${x.station}`, champs: [
    { nom: "cpu", libelle: t("carte_cpu"), type: "case", valeur: !!x.cpu },
    { nom: "cpus", libelle: t("noms_cpu"), valeur: (x.noms_cpu ?? []).join(", ") },
    { nom: "format", libelle: t("format_station_libelle"), valeur: x.cpu ? (x.format_carte ?? "") : "" }] });
  if (v === null) return;
  const corps = { cpu: !!v.cpu, cpus: v.cpus };
  if (v.cpu) corps.format = v.format;
  if (await ecrire(`/appareils/${x.id}/automate`, "PATCH", corps)) await afficherAutomate();
}

// Changement d'article de la carte : points repris par désignation (adresses, mnémoniques gardés), en trop gardés,
// manquants créés ; la simulation montre d'abord le rapport.
async function changerArticleAutomate() {
  const v = await saisir({ titre: t("changer_article"), champs: [
    { nom: "article", libelle: t("article"), requis: true, articles: true }] });
  if (v === null) return;
  let r;
  try { r = await api(`/appareils/${etat.automate}/changer_article`, { method: "POST", body: { article: v.article, simuler: true } }); }
  catch (e) { message(e.message, true); return; }
  if (r.conflits.length) { message(r.conflits.map((c) => `${c.point}${dp()}${c.motif}`).join("\n"), true); return; }
  const texte = t("changer_article_rapport", { r: r.repris.length, t: r.en_trop.length, m: r.manquants.length })
    + (r.en_trop.length ? `\n${t("en_trop")}${dp()}${r.en_trop.map((x) => x.point).join(", ")}` : "");
  if (!(await confirmer(texte))) return;
  if (await ecrire(`/appareils/${etat.automate}/changer_article`, "POST", { article: v.article })) await afficherAutomate();
}

async function adresserAutomate() {
  const v = await saisir({ titre: t("adresser"), champs: [{ nom: "debut", libelle: t("debut_adresse"), motif: /^\d+$/ }] });
  if (v === null) return;
  const r = await ecrire(`/projets/${etat.projet}/adresser`, "POST", { cartes: [etat.automate], debut: v.debut || null });
  if (r) { message(() => t("adresses_changees", { n: r.changements.length })); await afficherAutomate(); }
}

// Vue d'ensemble automate (comme EPLAN) : la carte et tous ses points de connexion automate, posés sur une page
// de vue d'ensemble (renvois vers le multipolaire). Même requête que l'outil Boîte noire sur une telle page.
async function vueEnsembleAutomate() {
  const pages = etat.schema.pages.filter((p) => p.type === "vue_ensemble");
  if (!pages.length) { message(() => t("aucune_page_vue_ensemble"), true); return; }
  const v = await saisir({ titre: t("vue_ensemble_automate_titre", { r: etat.schema.appareils.find((a) => a.id === etat.automate)?.repere || "" }),
                           ok: t("poser"), champs: [
    { nom: "page", libelle: t("page"), type: "liste", valeur: pages.some((p) => p.id === etat.page) ? etat.page : pages[0].id,
      options: pages.map((p) => ({ valeur: p.id, libelle: `${p.nom_complet}${p.nom ? " — " + p.nom : ""}` })) },
    { nom: "x", libelle: "x (mm)", type: "nombre", valeur: "40", requis: true },
    { nom: "y", libelle: "y (mm)", type: "nombre", valeur: "60", requis: true },
    { nom: "cote", libelle: t("cote_points"), type: "liste", valeur: "haut",
      options: ["haut", "bas", "gauche", "droite"].map((c) => ({ valeur: c, libelle: t(c) })) }] });
  if (v === null) return;
  const r = await ecrire(`/pages/${v.page}/vue_ensemble`, "POST", { appareil: etat.automate, x: nombre(v.x), y: nombre(v.y), cote: v.cote });
  if (!r) return;
  $("#automate").close();
  etat.selection = { type: "boite_noire", id: r.id };
  await choisirPage(v.page);
  marquerSelection();
}

async function ajouterPointsAutomate(ap) {
  const x = await saisir({ titre: `${t("plus_points")} ${ap.repere}`, champs: [
    { nom: "type", libelle: t("type_points"), type: "liste", valeur: "DI",
      options: ["DI", "DO", "AI", "AO", "alimentation", "bus"].map((s) => ({ valeur: s })) },
    { nom: "n", libelle: t("nombre_points"), valeur: "1", requis: true }] });
  if (x === null) return;
  const { type, n: v } = x;
  const corps = /^\d+$/.test(v) ? { type, nombre: +v } : { type, designations: v };
  await ecrire(`/appareils/${ap.id}/points_automate`, "POST", corps);
}

// --- implantation : navigateur d'implantation, échelle, placement aux dimensions de l'article ---------------

function echellePage() { const g = svg()?.querySelector("g.impl"); return g ? +g.dataset.echelle : 0; }
/** Accrochage en mm réels sur une implantation : 0,5 mm, ou le pas de la grille choisi. */
const arrondir = (v) => { const d = surImplantation() ? pasGrille() : 0.5; return Math.round(Math.round(v / d) * d * 10) / 10; };

function coordonneesPage(ev) {
  const s = svg();
  const p = s.createSVGPoint();
  p.x = ev.clientX; p.y = ev.clientY;
  const r = p.matrixTransform(s.getScreenCTM().inverse());
  return [r.x, r.y];
}

function coordonneesReelles(ev) {
  // Coordonnées dans le groupe d'implantation (mm réels) : la matrice du groupe porte l'origine et l'échelle.
  const g = svg()?.querySelector("g.impl");
  if (!g) return coordonneesPage(ev);
  const p = svg().createSVGPoint();
  p.x = ev.clientX; p.y = ev.clientY;
  const r = p.matrixTransform(g.getScreenCTM().inverse());
  return [r.x, r.y];
}

// --- aimant et repères d'alignement (Pro Panel : accrochage, pose sur la surface de montage) ----------------------
// Pendant la pose et le déplacement, l'objet s'accroche aux bords et aux milieux des voisins (armoire, plaque,
// profilés, appareils) dans un rayon de RAYON_AIMANT px ; une ligne pointillée montre l'alignement trouvé, une cote
// l'écart au voisin ou au bord de la surface. Alt maintenu : sans aimant (grille seule). Calcul : aimant_implantation.js.
const OUTILS_AIMANT = ["rail", "goulotte", "chemin", "armoire", "plaque", "porte", "decoupe", "zone_interdite", "entree_cable",
                       "passage", "plage", "implanter"];
const poseAimantee = () => surImplantation() && OUTILS_AIMANT.includes(etat.outil) && (etat.outil !== "implanter" || !!etat.aPlacer);
/** Taille de l'objet à poser, tant que l'article n'est pas choisi : celle du dernier posé (retenue), sinon un défaut. */
const TAILLES_POSE = { armoire: "600 × 800", plaque: "500 × 700", porte: "600 × 800", decoupe: "22 × 22", zone_interdite: "100 × 60",
                       passage: "60 × 40", plage: "200 × 300" };
const MEMO_TAILLE_POSE = { decoupe: "tableau.taille_decoupe", zone_interdite: "tableau.taille_zone", passage: "tableau.taille_passage",
                           plage: "tableau.taille_plage" };

/** Rectangles de la page d'implantation (mm réels) : objets et appareils placés, sauf les ids de `exclus` ; un appareil
 *  porte ses dégagements de montage vus sur la page (`dg`). */
function rectsImplantation(exclus = new Set()) {
  const g = svg()?.querySelector("g.impl");
  if (!g) return [];
  return [...g.querySelectorAll(':scope > [data-type="objet_implantation"], :scope > [data-type="implantation"]')]
    .filter((el) => !exclus.has(el.dataset.id))
    .map((el) => ({ id: el.dataset.id, type: el.dataset.type === "implantation" ? "appareil" : el.dataset.objet,
                    x: +el.dataset.x, y: +el.dataset.y, l: +el.dataset.largeur, h: +el.dataset.hauteur, rail: el.dataset.rail || null,
                    designation: el.dataset.designation || el.dataset.appareil || "", dg: lireDegagements(el.dataset.degagements) }));
}

/** `data-degagements` (« haut bas gauche droite ») → { haut, bas, gauche, droite } ; null sans dégagement. */
function lireDegagements(texte) {
  if (!texte) return null;
  const [haut, bas, gauche, droite] = texte.split(" ").map(Number);
  return { haut, bas, gauche, droite };
}

/** Rayon de l'aimant en mm réels : RAYON_AIMANT px à l'écran, au zoom et à l'échelle de la page ; 25 mm au plus (vue
 *  très réduite : l'objet ne saute pas de plusieurs centimètres). */
function seuilAimant() { return Math.min(25, (RAYON_AIMANT / (etat.zoom || 1)) * (echellePage() || 1)); }

/** La boîte accrochée aux voisins (sauf Alt : grille seule) ; un axe sans accroche suit la grille. */
function accrocher(boite, voisins, libre, points = {}) {
  const a = libre ? { x: boite.x, y: boite.y, accroche: { x: false, y: false }, guides: [] } : aimanter(boite, voisins, seuilAimant(), points);
  if (!a.accroche.x) a.x = arrondir(a.x);
  if (!a.accroche.y) a.y = arrondir(a.y);
  return a;
}

function effacerReperes() { svg()?.querySelectorAll("g.reperes-aimant").forEach((e) => e.remove()); }

/** Repères (lignes pointillées) et cotes d'écart, dans le groupe d'implantation (mm réels). */
function dessinerReperes(guides, cotes = []) {
  effacerReperes();
  const g = svg()?.querySelector("g.impl");
  if (!g || (!guides.length && !cotes.length)) return;
  const e = echellePage() || 1;
  const r = document.createElementNS(NS, "g");
  r.setAttribute("class", "reperes-aimant");
  const morceaux = guides.map((x) => (x.axe === "x"
    ? `<line class="repere-aimant" x1="${x.v}" y1="${x.de - 5 * e}" x2="${x.v}" y2="${x.a + 5 * e}"`
    : `<line class="repere-aimant" x1="${x.de - 5 * e}" y1="${x.v}" x2="${x.a + 5 * e}" y2="${x.v}"`)
    + ` stroke-width="${0.25 * e}" stroke-dasharray="${1.5 * e} ${e}"/>`);
  for (const c of cotes.filter((x) => x.v > 0)) {
    const [x1, y1, x2, y2] = c.axe === "x" ? [c.de, c.en, c.a, c.en] : [c.en, c.de, c.en, c.a];
    const b = 0.8 * e;  // petits traits d'extrémité
    const bouts = c.axe === "x" ? `M${x1} ${y1 - b}V${y1 + b}M${x2} ${y2 - b}V${y2 + b}` : `M${x1 - b} ${y1}H${x1 + b}M${x2 - b} ${y2}H${x2 + b}`;
    morceaux.push(`<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke-width="${0.2 * e}"/>`,
                  `<path d="${bouts}" stroke="var(--aimant)" stroke-width="${0.2 * e}"/>`,
                  c.axe === "x"
                    ? `<text x="${(x1 + x2) / 2}" y="${y1 - 0.8 * e}" font-size="${2.2 * e}" text-anchor="middle" stroke-width="${0.6 * e}">${nombreSaisi(c.v)}</text>`
                    : `<text x="${x1 + 1.2 * e}" y="${(y1 + y2) / 2}" font-size="${2.2 * e}" dominant-baseline="middle" stroke-width="${0.6 * e}">${nombreSaisi(c.v)}</text>`);
  }
  r.innerHTML = morceaux.join("");
  g.append(r);
}

/** Ce qui suit un objet déplacé : le contenu d'une armoire, d'une plaque ou d'une porte, les appareils d'un rail. */
function suitDans(o, r) {
  if (r.type === "rail") return o.rail === r.id;
  return ["armoire", "plaque", "porte"].includes(r.type) && o.x >= r.x - 0.05 && o.y >= r.y - 0.05
    && o.x + o.l <= r.x + r.l + 0.05 && o.y + o.h <= r.y + r.h + 0.05;
}

/** Aimant d'un déplacement (glisser un objet, ou une sélection) : `decaler(ev, [dx, dy])` rend le décalage accroché
 *  et dessine les repères ; null hors des objets d'implantation. */
function aimantDeplacement(els) {
  if (!surImplantation()) return null;
  const ids = new Set(els.filter((el) => ["objet_implantation", "implantation"].includes(el.dataset.type)).map((el) => el.dataset.id));
  const tous = rectsImplantation();
  const bouge = tous.filter((r) => ids.has(r.id));
  if (!bouge.length) return null;
  for (const r of bouge) for (const o of tous) if (suitDans(o, r)) ids.add(o.id);
  const voisins = tous.filter((r) => !ids.has(r.id));
  const x0 = Math.min(...bouge.map((r) => r.x)), y0 = Math.min(...bouge.map((r) => r.y));
  const b0 = { x: x0, y: y0, l: Math.max(...bouge.map((r) => r.x + r.l)) - x0, h: Math.max(...bouge.map((r) => r.y + r.h)) - y0,
               dg: bouge.length === 1 ? bouge[0].dg : null };  // un appareil seul : l'aimant tient compte de ses dégagements
  return {
    decaler(ev, [dx, dy]) {
      if (ev.altKey) raccourciClavier.alt = false;  // Alt tenu pour l'aimant : pas la barre de menus au relâché
      const a = accrocher({ ...b0, x: b0.x + dx, y: b0.y + dy }, voisins, ev.altKey);
      const boite = { ...b0, x: a.x, y: a.y };
      dessinerReperes(a.guides, ev.altKey ? [] : ecartsAimant(boite, voisins));
      if (bouge.length === 1 && bouge[0].type === "appareil") dessinerEmpietements(boite, voisins);
      return [Math.round((a.x - b0.x) * 10) / 10, Math.round((a.y - b0.y) * 10) / 10];
    },
  };
}

/** Pose en cours sur l'implantation, accrochée (aimant), sous le pointeur : coin haut gauche (`x`, `y`), rectangle
 *  vu (`boite`), repères, cotes ; profilé (rail, goulotte, chemin) : longueur proposée jusqu'au bord opposé de la
 *  surface ou au premier profilé (`butee`), profilé précédent (`precedent`, écart) ; plaque dans une armoire : centrée
 *  (`centrer`, `armoire`). */
function calculerPose(ev) {
  const [rx, ry] = coordonneesReelles(ev);
  const libre = !!ev.altKey;
  if (libre) raccourciClavier.alt = false;
  const outil = etat.outil;
  const rects = rectsImplantation();
  if (LINEAIRES_IMPLANTATION.includes(outil)) {
    const vertical = etat.rotation % 180 !== 0;
    const profil = nombre(lireMemo(`tableau.profil_${outil}`) || 0) || PROFIL_DEFAUT[outil];
    const debut = vertical ? { x: rx, y: ry, l: profil, h: 0 } : { x: rx, y: ry, l: 0, h: profil };
    const a = accrocher(debut, rects, libre, vertical ? { y: ["debut"] } : { x: ["debut"] });
    const lib = longueurLibre(rects, a.x, a.y, vertical, profil);
    const longueur = lib?.longueur || nombre(lireMemo(`tableau.longueur_${outil}`) || 0) || (outil === "chemin" ? 200 : 400);
    const boite = vertical ? { x: a.x, y: a.y, l: profil, h: longueur } : { x: a.x, y: a.y, l: longueur, h: profil };
    return { x: a.x, y: a.y, boite, guides: a.guides, cotes: libre ? [] : ecartsAimant(boite, rects), vertical, profil, longueur,
             butee: lib?.butee || null, precedent: profilPrecedent(rects, a.x, a.y, vertical, longueur) };
  }
  let [l, h] = outil === "implanter" ? (etat.rotation % 180 ? [etat.aPlacer.hauteur, etat.aPlacer.largeur] : [etat.aPlacer.largeur, etat.aPlacer.hauteur])
    : outil === "entree_cable" ? Array(2).fill(nombre(lireMemo("tableau.diametre_entree") || 20) || 20)
    : lireTaille(lireMemo(`tableau.dims_${outil}`) || lireMemo(MEMO_TAILLE_POSE[outil]) || "") || lireTaille(TAILLES_POSE[outil]);
  if (outil === "porte") {  // la porte prend les dimensions de l'armoire (du lieu)
    const ar = armoireSous(rects, rx, ry) || rects.find((r) => r.type === "armoire");
    if (ar) [l, h] = [ar.l, ar.h];
  }
  if (outil === "plaque" && !libre) {  // cliquée dans une armoire : centrée
    const ar = armoireSous(rects, rx, ry);
    if (ar) {
      const [x, y] = positionCentree(ar, l, h);
      const boite = { x, y, l, h };
      return { x, y, boite, centrer: true, armoire: ar, cotes: ecartsAimant(boite, rects),
               guides: [{ axe: "x", v: ar.x + ar.l / 2, de: ar.y, a: ar.y + ar.h }, { axe: "y", v: ar.y + ar.h / 2, de: ar.x, a: ar.x + ar.l }] };
    }
  }
  // appareil, entrée de câble : centrés sur le pointeur ; les autres : leur coin haut gauche
  const centre = outil === "implanter" || outil === "entree_cable";
  // appareil : ses dégagements de montage (rotation comprise) comptent pour l'aimant et l'aperçu des empiètements
  const dg = outil === "implanter" && etat.aPlacer?.degagements ? tournerDegagements(etat.aPlacer.degagements, etat.rotation) : null;
  const a = accrocher({ x: centre ? rx - l / 2 : rx, y: centre ? ry - h / 2 : ry, l, h, dg }, rects, libre);
  const boite = { x: a.x, y: a.y, l, h, dg };
  return { x: a.x, y: a.y, boite, guides: a.guides, cotes: libre ? [] : ecartsAimant(boite, rects),
           empietements: outil === "implanter" ? empietements(boite, rects) : [] };
}

/** Aperçu de la pose (fantôme accroché, repères, cotes ; longueur proposée d'un profilé et ce qui l'arrête). */
function dessinerPose(pose) {
  const g = svg()?.querySelector("g.impl");
  if (!g) return;
  const e = echellePage() || 1;
  const f = document.createElementNS(NS, "g");
  f.setAttribute("class", "fantome fantome-implantation");
  f.setAttribute("stroke", "var(--selection)");
  f.setAttribute("stroke-width", 0.35 * e);
  const { x, y, l, h, dg } = pose.boite;
  f.innerHTML = `<rect x="${x}" y="${y}" width="${l}" height="${h}"/>`;
  if (dg && Object.values(dg).some((v) => v > 0)) {  // dégagements de l'appareil à poser : tireté autour
    const z = zoneDegagement(pose.boite);
    f.insertAdjacentHTML("beforeend", `<rect class="fantome-degagement" x="${z.x}" y="${z.y}" width="${z.l}" height="${z.h}" `
      + `stroke-dasharray="${2 * e} ${1.5 * e}" stroke-width="${0.25 * e}"/>`);
  }
  if (pose.longueur) {  // longueur proposée, et ce qui l'arrête
    const tx = document.createElementNS(NS, "text");
    for (const [k, v] of Object.entries({ x: x + l / 2, y: y + h / 2, "font-size": 2.5 * e, "text-anchor": "middle", "dominant-baseline": "middle",
                                          stroke: "none", fill: "var(--selection)" })) tx.setAttribute(k, v);
    if (pose.vertical) tx.setAttribute("transform", `rotate(-90 ${x + l / 2} ${y + h / 2})`);
    tx.textContent = `${nombreSaisi(pose.longueur)} mm` + (pose.butee ? ` → ${pose.butee.designation}` : "");
    f.append(tx);
  }
  g.append(f);
  dessinerReperes(pose.guides || [], pose.cotes || []);
  if (pose.empietements) dessinerEmpietements(pose.boite, null, pose.empietements);
}

/** Empiètements de dégagement pendant la pose ou le déplacement d'un appareil (comme la vérification de collision à la
 *  pose d'EPLAN, qui compte les dégagements) : l'appareil et le voisin en cause cerclés de la couleur d'alerte, le
 *  voisin nommé dans la barre d'état. Le contrôle `implantation.degagement` le dit ensuite dans les constats. */
function dessinerEmpietements(boite, voisins, liste = empietements(boite, voisins)) {
  const g = svg()?.querySelector("g.reperes-aimant") || (() => {
    const r = document.createElementNS(NS, "g");
    r.setAttribute("class", "reperes-aimant");
    svg()?.querySelector("g.impl")?.append(r);
    return r;
  })();
  if (!g) return;
  const e = echellePage() || 1;
  for (const { r } of liste) {
    g.insertAdjacentHTML("beforeend", `<rect class="empietement" x="${r.x}" y="${r.y}" width="${r.l}" height="${r.h}" stroke-width="${0.5 * e}"/>`);
  }
  if (liste.length) {
    g.insertAdjacentHTML("beforeend", `<rect class="empietement" x="${boite.x}" y="${boite.y}" width="${boite.l}" height="${boite.h}" stroke-width="${0.5 * e}"/>`);
    message(() => t("empietement_degagement", { n: liste.map(({ r }) => r.designation || r.type).join(", ") }));
  }
}

// --- repères d'alignement et aimant du schéma (lignes d'aide de l'accrochage d'EPLAN) ---------------------------
// Pendant la pose d'un symbole, d'une macro, d'un symbole de liaison ou d'une interruption, et pendant le déplacement
// d'un symbole ou d'une sélection : une ligne pointillée relie chaque point de connexion qui bouge au point aligné le
// plus proche dans sa direction de sortie, verte s'ils se relieront (autoconnexion : face à face, rien entre eux) ;
// à moins de RAYON_AIMANT_SCHEMA px (et d'une demi-maille), la pose s'accroche sur l'alignement. Alt maintenu : grille
// seule. Calcul : aimant_schema.js ; points du symbole ou de la macro à poser : `POST /pages/{id}/points_pose`.
const OUTILS_REPERES_SCHEMA = ["placer", "macro", "angle", "t", "double", "interruption"];
const poseSchemaAimantee = () => pageSchema(pageCourante()) && OUTILS_REPERES_SCHEMA.includes(etat.outil)
  && (etat.outil !== "placer" || !!etat.fonction) && (etat.outil !== "macro" || !!etat.macro);
const DIRECTIONS_POINT = new Set(["haut", "bas", "gauche", "droite"]);

/** Points de connexion de la page (mm), sauf ceux des éléments `exclus` (déplacés) : ports des symboles, symboles de
 *  liaison, interruptions, points d'appareil des boîtes noires, points de blindage, potentiels, bouts des lignes de
 *  liaison ; { x, y, direction } (null : sans sens). Sans exclus, gardés tant que la page affichée reste la même. */
function pointsSchema(exclus = []) {
  const s = svg();
  if (!s) return [];
  if (!exclus.length && pointsSchema.cache?.svg === s) return pointsSchema.cache.liste;
  const liste = collecterPoints(s, (n) => !exclus.some((el) => el.contains(n)));
  if (!exclus.length) pointsSchema.cache = { svg: s, liste };
  return liste;
}

/** Points de connexion du dessin `s` dont l'élément satisfait `dehors`. */
function collecterPoints(s, dehors) {
  const liste = [];
  const point = (x, y, direction = null) => { if (Number.isFinite(x) && Number.isFinite(y)) liste.push({ x, y, direction }); };
  for (const c of s.querySelectorAll("circle.port")) if (dehors(c)) point(+c.getAttribute("cx"), +c.getAttribute("cy"), c.dataset.direction || null);
  for (const g of s.querySelectorAll('[data-type="liaison"]')) {
    if (dehors(g)) for (const d of (g.dataset.bras || "").split(" ").filter(Boolean)) point(+g.dataset.x, +g.dataset.y, d);
  }
  for (const g of s.querySelectorAll('[data-type="interruption"]')) if (dehors(g)) point(+g.dataset.x, +g.dataset.y, g.dataset.direction || null);
  for (const g of s.querySelectorAll('[data-type="point_appareil"]')) {
    const c = g.querySelector("circle.point-appareil");
    if (c && dehors(g)) point(+c.getAttribute("cx"), +c.getAttribute("cy"), g.dataset.cote || null);
  }
  for (const c of s.querySelectorAll("circle.point-blindage")) if (dehors(c)) point(+c.getAttribute("cx"), +c.getAttribute("cy"));
  for (const g of s.querySelectorAll('[data-type="definition"]')) if (dehors(g)) point(+g.dataset.x, +g.dataset.y);
  for (const g of s.querySelectorAll('[data-type="ligne_liaison"]')) {
    const f = g.querySelector(".fil");
    if (!f || !dehors(g)) continue;
    if (f.tagName === "line") { point(+f.getAttribute("x1"), +f.getAttribute("y1")); point(+f.getAttribute("x2"), +f.getAttribute("y2")); continue; }
    const pts = (f.getAttribute("points") || "").trim().split(/\s+/).map((p) => p.split(",").map(Number));
    if (pts.length) { point(...pts[0]); point(...pts.at(-1)); }
  }
  return liste;
}

/** Points de connexion de ce qui est à poser, relatifs au point d'insertion : bras du symbole de liaison ou sens de
 *  l'interruption (connus de l'éditeur) ; symbole ou macro : demandés au serveur une fois par orientation (l'aperçu
 *  se redessine à la réponse), [] en attendant. */
function pointsAPoser() {
  if (["angle", "t", "double", "interruption"].includes(etat.outil)) return directionsOutil().map((d) => ({ x: 0, y: 0, direction: d }));
  let corps = null;
  if (etat.outil === "placer" && etat.fonction) {
    const f = etat.fonction;
    corps = f.nouveau ? { variante: etat.variante, ...corpsNouveau(f) }  // symbole d'abord : pose d'essai sans appareil
      : f.macro ? { fonction: f.id, macro: f.macro, rotation: etat.rotation, miroir: !!f.miroir }
      : { fonction: f.id, variante: etat.variante, ...(f.symbole ? { symbole: f.symbole } : {}) };
  } else if (etat.outil === "macro" && etat.macro) {
    const m = etat.macro;
    corps = { code: m.code, variante: m.variante || null, jeu: m.jeu || null, valeurs: m.valeurs || {}, miroir: !!m.miroir,
              rotation: ((m.rotation || 0) + etat.rotation) % 360, ...(m.liee ? { liee: m.liee } : {}) };
  }
  if (!corps) return [];
  const cle = `${etat.page}|${JSON.stringify(corps)}`;
  const cache = (pointsAPoser.cache ??= new Map());
  if (cache.has(cle)) return cache.get(cle) || [];
  cache.set(cle, null);  // demandé
  appelApi(`/pages/${etat.page}/points_pose`, { method: "POST", body: corps })
    .then((r) => { cache.set(cle, r?.points || []); if (fantome.dernier && poseSchemaAimantee()) fantome(fantome.dernier); })
    .catch(() => cache.set(cle, []));
  return [];
}

/** Rayon de l'aimant du schéma en mm : RAYON_AIMANT_SCHEMA px à l'écran, moins d'une demi-maille de la grille. */
function seuilAimantSchema() { return Math.min(RAYON_AIMANT_SCHEMA / (etat.zoom || 1), pasGrille() / 2 - 0.01); }

/** Pose en cours sur une page de schéma, sous le pointeur : point d'insertion (`x`, `y` : la grille, ou l'alignement
 *  de l'aimant), points de connexion posés (`points`) et repères ; null hors de ces outils. Alt : grille seule. */
function poseSchema(ev) {
  if (!poseSchemaAimantee() || ev?.clientX === undefined || !svg()) return null;
  const relatifs = pointsAPoser();
  const grillee = coordonnees(ev);
  const fixes = pointsSchema();
  const libre = !!ev.altKey;
  if (libre) raccourciClavier.alt = false;  // Alt tenu pour l'aimant : pas la barre de menus au relâché
  const a = libre ? { x: grillee[0], y: grillee[1] } : aimanterSchema(relatifs, fixes, coordonneesPage(ev), grillee, seuilAimantSchema());
  const points = placerPoints(relatifs, a.x, a.y);
  return { x: a.x, y: a.y, points, reperes: libre ? [] : reperesSchema(points, fixes) };
}

function effacerReperesSchema() { svg()?.querySelectorAll(":scope > g.reperes-schema").forEach((e) => e.remove()); }

/** Repères du schéma : marqueur sur les points qui bougent, ligne pointillée vers le point aligné et son marqueur ;
 *  vert (classe `liaison`) quand les deux se relieront. */
function dessinerReperesSchema(points, reperes) {
  effacerReperesSchema();
  const s = svg();
  if (!s || (!points.length && !reperes.length)) return;
  const g = document.createElementNS(NS, "g");
  g.setAttribute("class", "reperes-aimant reperes-schema");
  const rond = (x, y, cls) => `<circle class="${cls}" cx="${x}" cy="${y}" r=".9"/>`;
  g.innerHTML = points.map((p) => rond(p.x, p.y, "point-pose")).join("")
    + reperes.map((r) => `<line class="${r.liaison ? "repere-liaison" : "repere-aimant"}" x1="${r.de[0]}" y1="${r.de[1]}" x2="${r.a[0]}" `
                        + `y2="${r.a[1]}"/>${rond(r.a[0], r.a[1], r.liaison ? "cible liaison" : "cible")}`).join("");
  s.append(g);
}

/** Aimant d'un déplacement sur le schéma (glisser un symbole ou une sélection) : `decaler(ev, grille, brut)` rend le
 *  décalage accroché ([dx, dy]) et dessine les repères ; null si rien de ce qui bouge n'a de point de connexion. */
function aimantSchema(els) {
  if (!pageSchema(pageCourante())) return null;
  const s = svg();
  if (!s || !els.length) return null;
  const fixes = pointsSchema(els);
  const mobiles = collecterPoints(s, (n) => els.some((el) => el.contains(n))).filter((p) => DIRECTIONS_POINT.has(p.direction));
  if (!mobiles.length) return null;
  return {
    decaler(ev, grille, brut) {
      const libre = !!ev.altKey;
      if (libre) raccourciClavier.alt = false;
      const a = libre ? { x: grille[0], y: grille[1] } : aimanterSchema(mobiles, fixes, brut, grille, seuilAimantSchema());
      const points = placerPoints(mobiles, a.x, a.y);
      dessinerReperesSchema(libre ? [] : points, libre ? [] : reperesSchema(points, fixes));
      return [a.x, a.y];
    },
  };
}

/** Retient la taille (armoire, plaque…) ou le profil (rail, goulotte, chemin) de l'objet posé, pour l'aperçu suivant. */
function retenirTaillePose(outil, id) {
  const el = svg()?.querySelector(`[data-id="${id}"]`);
  if (!el) return;
  const [l, h] = [+el.dataset.largeur, +el.dataset.hauteur];
  if (LINEAIRES_IMPLANTATION.includes(outil)) ecrireMemo(`tableau.profil_${outil}`, String(Math.min(l, h)));
  else if (outil !== "porte" && outil !== "entree_cable") ecrireMemo(`tableau.dims_${outil}`, `${l} × ${h}`);
}

/** Objet à centrer dans l'armoire : celui du menu contextuel, sinon le seul sélectionné ; pas une armoire, et il faut
 *  une armoire sur la page. Rend { id, designation } ou null. */
function objetACentrer(o) {
  if (!surImplantation()) return null;
  const sel = o?.type === "objet_implantation" ? o : selectionCourante().length === 1 && etat.selection.type === "objet_implantation" ? etat.selection : null;
  const el = sel && svg()?.querySelector(`[data-type="objet_implantation"][data-id="${sel.id}"]`);
  if (!el || el.dataset.objet === "armoire" || !svg().querySelector('g.impl > [data-objet="armoire"]')) return null;
  return { id: sel.id, designation: el.dataset.designation };
}

/** Centrer dans l'armoire (plaque posée à l'œil) : ce qui est dessus suit ; Ctrl+Z l'annule. */
async function centrerDansArmoire(o) {
  if (!o) return;
  const r = await enOperation("centrer", () => ecrire(`/objets_implantation/${o.id}/centrer`, "POST", {}));
  if (r) message(() => t("objet_centre", { o: o.designation, a: r.armoire }));
}

/** Décaler les textes (« Eigenschaftsanordnung » d'EPLAN) : textes de fonction qui se chevauchent ou touchent un trait,
 *  replacés autour de leur symbole par le serveur, en une seule opération (Ctrl+Z). Visés : le symbole du menu contextuel,
 *  sinon les symboles de la sélection, sinon toute la page (page de l'arborescence, zone vide). */
async function decalerTextes(o) {
  const page = o?.page || pageCourante();
  if (!pageSchema(page)) return;
  let objets = null;
  if (o?.type === "placement") objets = [o.id];
  else if (!o?.page || o.type === "selection_multiple") {
    const choisis = String(page.id) === String(etat.page) ? selectionCourante().filter((x) => x.type === "placement") : [];
    if (choisis.length) objets = choisis.map((x) => x.id);
  }
  const r = await enOperation("decaler_textes", () => ecrire(`/pages/${page.id}/decaler_textes`, "POST", objets ? { objets } : {}));
  if (!r) return;
  message(() => (r.ids.length ? t("textes_decales", { n: r.ids.length }) : t("aucun_texte_decale"))
    + (r.restants ? ` · ${t("textes_restants", { n: r.restants })}` : ""));
}

/** Disposition des textes d'un symbole placé : article, texte vertical (oui, non, comme le standard), place par défaut. */
async function dispositionTextes(o) {
  const el = o?.el?.closest?.("[data-type]") || svg()?.querySelector(`[data-type="placement"][data-id="${o.id}"]`);
  const bloc = el?.querySelector("[data-textes]");
  let aff = null;  // propriétés affichées (GET /placements/{id}/proprietes_affichees) ; indisponibles : le reste du dialogue
  try { aff = await api(`/placements/${o.id}/proprietes_affichees`); } catch (e) { message(e.message, true); }
  const choix = (nom) => ({ nom, libelle: t(`textes_${nom}`), type: "liste", valeur: bloc?.dataset[`reglage${nom[0].toUpperCase()}${nom.slice(1)}`] || "standard",
                            options: ["standard", "oui", "non"].map((v) => ({ valeur: v, libelle: t(`textes_${v}`) })) });
  const standard = (v) => ({ valeur: "standard", libelle: `${t("textes_standard")} (${v})` });
  const champs = [choix("article"), choix("vertical")];
  if (aff) {
    champs.push(
      { nom: "proprietes", libelle: t("proprietes_affichees"), type: "ordre", aide: t("proprietes_affichees_aide"),
        options: ordreProprietes(aff).map((d) => ({ valeur: d.cle, libelle: libelleProprieteAffichee(d), coche: aff.proprietes.includes(d.cle) })) },
      { nom: "du_standard", libelle: t("proprietes_du_standard"), type: "case", valeur: aff.reglees === null },
      { nom: "position", libelle: t("position_bloc"), type: "liste", valeur: aff.position_reglee || "standard",
        options: [standard(t(`position_${aff.standard.position}`)), ...["droite", "gauche", "haut", "bas"].map((v) => ({ valeur: v, libelle: t(`position_${v}`) }))] },
      { nom: "alignement", libelle: t("alignement_bloc"), type: "liste", valeur: aff.alignement_reglee || "standard",
        options: [standard(t(`alignement_${aff.standard.alignement || ({ droite: "gauche", gauche: "droite" }[aff.standard.position] || "centre")}`)),
                  ...["gauche", "centre", "droite"].map((v) => ({ valeur: v, libelle: t(`alignement_${v}`) }))] });
  }
  champs.push({ nom: "replacer", libelle: t("textes_replacer"), type: "case", valeur: false });
  const v = await saisir({ titre: `${t("a_disposition_textes").replace("…", "")} ${el?.dataset.appareil || ""}`, champs });
  if (v === null) return;
  const textes = { article: v.article === "standard" ? null : v.article, vertical: v.vertical === "standard" ? null : v.vertical };
  if (aff) {
    const memes = (a, b) => a.length === b.length && a.every((x, i) => x === b[i]);
    // « Propriétés du standard » cochée et liste inchangée : le réglage du standard (il suivra ses changements)
    textes.proprietes = v.du_standard && memes(v.proprietes, aff.standard.proprietes) ? null
      : v.du_standard && memes(v.proprietes, aff.proprietes) ? null : v.proprietes;
    textes.position = v.position === "standard" ? null : v.position;
    textes.alignement = v.alignement === "standard" ? null : v.alignement;
  }
  if (v.replacer) Object.assign(textes, { dx: null, dy: null });
  await ecrire(`/placements/${o.id}`, "PATCH", { textes });
}

/** Propriétés qu'on peut écrire près du symbole, les affichées d'abord dans leur ordre, puis les autres. */
function ordreProprietes(aff) {
  const par = Object.fromEntries(aff.disponibles.map((d) => [d.cle, d]));
  return [...aff.proprietes.map((c) => par[c] || { cle: c, valeur: null }), ...aff.disponibles.filter((d) => !aff.proprietes.includes(d.cle))];
}

/** « Texte de fonction », « Propriété tension (230 V) ». */
function libelleProprieteAffichee(d) {
  const nom = d.cle.startsWith("prop.") ? t("aff_prop", { n: d.cle.slice(5) }) : t(`aff_${d.cle}`);
  return d.valeur ? `${nom} (${d.valeur})` : nom;
}

/** Aligner ou répartir la sélection (objets d'implantation, appareils placés) : une seule opération (Ctrl+Z). */
async function alignerSelection(mode, repartir = false) {
  const objets = alignables();
  const r = await enOperation(repartir ? "repartir" : "aligner", () => ecrire(`/pages/${etat.page}/implantation/aligner`, "POST",
                                                                             { objets, ...(repartir ? { repartir: mode } : { mode }) }));
  if (r) message(() => t(repartir ? "objets_repartis" : "objets_alignes", { n: objets.length }));
}

/** Champs du dialogue de pose d'un profilé : longueur proposée, écart au profilé précédent (s'il y en a un). */
function champsPose(pose) {
  const champs = [{ nom: "longueur", libelle: t("longueur_mm"), type: "nombre", requis: true, valeur: nombreSaisi(pose.longueur),
                    aide: pose.butee ? t("longueur_jusqua", { b: pose.butee.designation }) : "" }];
  if (pose.precedent) {
    champs.push({ nom: "ecart", libelle: t("ecart_precedent", { p: pose.precedent.precedent.designation }), type: "nombre",
                  valeur: nombreSaisi(pose.precedent.ecart) });
  }
  return champs;
}

/** Début du profilé posé : celui de l'aperçu, décalé si l'écart au profilé précédent a été changé au clavier. */
function debutPose(pose, v) {
  let { x, y } = pose;
  const p = pose.precedent;
  if (p && v.ecart !== undefined && v.ecart !== "" && !!v.vertical === pose.vertical && nombre(v.ecart) !== p.ecart) {
    if (pose.vertical) x = Math.round((p.precedent.x + p.precedent.l + nombre(v.ecart)) * 10) / 10;
    else y = Math.round((p.precedent.y + p.precedent.h + nombre(v.ecart)) * 10) / 10;
  }
  return [x, y];
}

async function chargerImplantation() {
  const p = pageCourante();
  etat.implantation = null;
  if (p?.type === "implantation") {
    try { etat.implantation = await api(`/pages/${p.id}/implantation`); } catch (e) { message(e.message, true); }
    lireRoutage(p.id);
  }
  afficherImplantation();
  if (etat.vue3d) await (p?.type === "implantation" ? chargerVue3d(true) : fermerVue3d());
  if (etat.usinages) await (p?.type === "implantation" ? chargerUsinages().catch((e) => message(e.message, true)) : fermerUsinages());
}

// --- usinages (Pro Panel, étape 3) ----------------------------------------------------------------------------
// `GET /pages/{id}/usinages` : pièces du lieu de montage (plaque, porte, parois) et leurs usinages, calculés depuis les
// gabarits de perçage des articles et les découpes ; le plan de perçage de la pièce choisie vient en SVG
// (`/usinages/{pièce}.svg`), les exports de fabrication en DXF, CSV et zip.

async function ouvrirUsinages() {
  if (pageCourante()?.type !== "implantation") return;
  etat.usinages = { donnees: null, piece: etat.usinages?.piece ?? null, machine: etat.usinages?.machine ?? "" };
  $("#vue-usinages").hidden = false;
  try {
    await chargerUsinages();
  } catch (e) {
    fermerUsinages();
    message(e.message, true);
  }
}

async function chargerUsinages() {
  const u = etat.usinages, page = etat.page;
  if (!u || !page) return;
  const q = u.machine ? `?machine=${encodeURIComponent(u.machine)}` : "";
  const d = await api(`/pages/${page}/usinages${q}`);
  if (etat.usinages !== u || etat.page !== page) return;
  u.donnees = d;
  // Machines d'usinage du standard (Pro Panel, suite : formats machine) : ses exceptions de perçage, ses fichiers.
  const sm = $("#vu-machine");
  sm.replaceChildren();
  const aucune = document.createElement("option");
  aucune.value = "";
  aucune.textContent = t("machine_aucune");
  sm.append(aucune);
  for (const m of d.postprocesseurs || []) {
    const o = document.createElement("option");
    o.value = m.nom;
    // Nom lisible du standard (`libelle`, comme le nom d'un post-processeur d'EPLAN) et format dit dans la langue ; la
    // clé et l'extension des fichiers en info-bulle.
    o.textContent = `${m.libelle || m.nom} (${t(`format_machine_${m.format}`)})`;
    o.title = t("machine_detail", { n: m.nom, e: m.extension });
    sm.append(o);
  }
  sm.value = u.machine;
  const sel = $("#vu-piece");
  sel.replaceChildren();
  for (const pc of d.pieces) {
    const o = document.createElement("option");
    o.value = pc.code;
    o.textContent = `${pc.nom} (${pc.usinages.length})`;
    sel.append(o);
  }
  const n = d.pieces.reduce((a, pc) => a + pc.usinages.length, 0);
  $("#vu-titre").textContent = [d.lieu, d.pieces.length ? t("usinages_resume", { n: d.pieces.length, u: n }) : t("usinages_aucune_piece"),
    d.orphelins.length ? t("usinages_orphelins", { n: d.orphelins.length }) : ""].filter(Boolean).join(" · ");
  const ul = $("#vu-constats");
  ul.replaceChildren();
  for (const c of d.constats) {
    const li = document.createElement("li");
    li.className = c.gravite;
    li.textContent = `${c.objet ? c.objet + dp() : ""}${texteConstat(c)}`;
    ul.append(li);
  }
  // La pièce gardée, sinon celle de la page affichée (la porte sur la vue de porte), sinon la première.
  const choisie = d.pieces.find((x) => x.code === u.piece) || d.pieces.find((x) => x.page === page) || d.pieces[0];
  for (const b of ["#vu-dxf", "#vu-csv", "#vu-zip"]) $(b).disabled = !choisie;
  $("#vu-nc").disabled = !choisie || !u.machine;
  await afficherPiece(choisie?.code ?? null);
}

async function afficherPiece(code) {
  const u = etat.usinages;
  if (!u) return;
  u.piece = code;
  const pc = u.donnees?.pieces.find((x) => x.code === code);
  $("#vu-piece").value = code ?? "";
  const tb = $("#vu-liste");
  tb.replaceChildren();
  if (!pc) { $("#vu-plan").replaceChildren(); return; }
  const tete = document.createElement("tr");
  for (const k of ["col_numero", "col_usinage", "x", "y", "col_cote", "col_profondeur", "col_pour", "col_remarque"]) {
    const th = document.createElement("th");
    th.textContent = ["x", "y"].includes(k) ? `${k.toUpperCase()} (mm)` : t(k);
    tete.append(th);
  }
  tb.append(tete);
  for (const x of pc.usinages) {
    const tr = document.createElement("tr");
    tr.dataset.numero = x.numero;
    for (const v of [x.numero, t(`type_${x.type}`), nombreSaisi(x.x), nombreSaisi(x.y), texteNombres(x.cote),
                     x.profondeur == null ? "" : nombreSaisi(x.profondeur), x.source, remarqueUsinage(x)]) {
      const td = document.createElement("td");
      td.textContent = v;
      tr.append(td);
    }
    tr.onclick = () => montrerUsinage(x.numero);
    tb.append(tr);
  }
  if (!pc.usinages.length) {
    const tr = document.createElement("tr"), td = document.createElement("td");
    td.colSpan = 8;
    td.textContent = t("usinages_aucun");
    tr.append(td);
    tb.append(tr);
  }
  const q = u.machine ? `?machine=${encodeURIComponent(u.machine)}` : "";
  const svg = await api(`/pages/${etat.page}/usinages/${encodeURIComponent(code)}.svg${q}`);
  if (etat.usinages === u && u.piece === code) $("#vu-plan").innerHTML = svg;  // SVG du serveur (textes échappés)
}

/** Surligne un usinage (son numéro) dans le plan et dans la liste. */
function montrerUsinage(numero) {
  for (const el of document.querySelectorAll("#vu-plan [data-numero]")) el.classList.toggle("choisi", +el.dataset.numero === numero);
  for (const tr of document.querySelectorAll("#vu-liste tr[data-numero]")) tr.classList.toggle("choisi", +tr.dataset.numero === numero);
}

function fermerUsinages() {
  etat.usinages = null;
  $("#vue-usinages").hidden = true;
}

function exporterUsinages(quoi) {
  const u = etat.usinages;
  if (!u?.piece || !etat.page) return;
  const base = `/pages/${etat.page}/usinages`;
  const q = u.machine ? `machine=${encodeURIComponent(u.machine)}` : "";
  window.location.href = quoi === "dxf" ? `${base}/${encodeURIComponent(u.piece)}.dxf${q ? "?" + q : ""}`
    : quoi === "csv" ? `${base}.csv?piece=${encodeURIComponent(u.piece)}${q ? "&" + q : ""}`
    : quoi === "nc" ? `${base}.nc?${q}` : `${base}.zip${q ? "?" + q : ""}`;
}

/** Aide de l'outil de placement selon la fixation de l'article : un appareil de porte se pose sur la vue de porte,
 *  un appareil de rail (ou un bornier) s'accroche au rail, un autre (vissé) se pose où l'on clique. */
function cleAideImplanter(fixation) {
  if (fixation === "porte") return "aide_implanter_porte";
  return !fixation || fixation.startsWith("rail") ? "aide_implanter" : "aide_implanter_libre";
}

function armerImplantation(cle, id, libelle, largeur, hauteur, rang = null, fixation = null, degagements = null, saisie = false) {
  choisirOutil("implanter");
  // `saisie` : dimensions saisies pour un article qui n'en a pas (envoyées avec la pose)
  etat.aPlacer = { cle, id, libelle, largeur, hauteur, rang, fixation, degagements, saisie, cle_unite: rang === null ? null : `${id}:${rang}` };
  aide();
  afficherImplantation();
}

function afficherImplantation() {
  const x = etat.implantation;
  const uo = $("#im-objets"), ua = $("#im-appareils");
  uo.innerHTML = ""; ua.innerHTML = "";
  if (!x) { $("#im-liste").replaceChildren(); return; }
  if (document.activeElement !== $("#im-echelle")) $("#im-echelle").value = x.texte_echelle;
  $("#im-cotes").checked = x.cotes;
  $("#im-vue").value = x.vue || "face";
  $("#im-echelle").disabled = $("#im-cotes").disabled = $("#im-vue").disabled = !ecriturePage();
  for (const o of x.objets) {
    const li = document.createElement("li");
    // Longueurs du serveur au séparateur décimal de la langue (« 154,9/400 mm » en français et en allemand).
    const n = nombreSaisi;
    const taille = o.longueur ? `${n(o.longueur)} mm` : `${n(o.largeur)} × ${n(o.hauteur)} mm`;
    li.textContent = `${o.designation} ${t(o.type)} ${taille}`
      + (o.type === "rail" ? ` · ${t("occupe", { n: o.appareils, o: n(o.occupe), l: n(o.longueur) })}` : "") + (o.reference ? ` · ${o.reference}` : "");
    li.dataset.id = o.id;
    li.classList.toggle("choisie3d", etat.vue3d?.choisi === o.id);
    li.onclick = () => { if (etat.vue3d) choisir3d(o.id); else selectionnerSurPage("objet_implantation", o.id); };
    li._contexte = () => {
      const el = svg()?.querySelector(`[data-id="${o.id}"]`);
      if (!el) return null;
      selectionnerSurPage("objet_implantation", o.id);
      const c = contexteObjetPage(el);
      return { type: c.type, objet: c };
    };
    uo.append(li);
  }
  for (const a of x.accessoires || []) {
    const li = document.createElement("li");
    li.textContent = `${a.designation} ${t(a.type)} ${nombreSaisi(a.epaisseur)} mm · ${t("acc_sur_rail", { r: a.rail })}`
      + (a.reference ? ` · ${a.reference}` : "") + (a.source ? ` · ${t("acc_source", { s: a.source })}` : "");
    uo.append(li);
  }
  const liste = vueDe("implantation") === "liste";
  ua.hidden = liste;
  $("#im-liste").hidden = !liste;
  if (liste) { listeImplantation(x); return; }
  if (!x.appareils.length) ua.innerHTML = `<li>${t("aucun_appareil")}</li>`;
  for (const ap of x.appareils) {
    const li = document.createElement("li");
    li.innerHTML = `<span class="ap"></span>`;
    li.firstChild.textContent = ap.repere + (ap.libelle ? ` — ${ap.libelle}` : "");
    const libres = ap.fonctions.filter((f) => !f.placements.length && f.largeur);
    if ((ap.bornier || ap.fonctions.some((f) => f.plusieurs)) && libres.length > 1 && ecriturePage()) {
      const b = bouton(t("placer_tout"), () => armerImplantation("appareil", ap.id, ap.repere, libres[0].largeur, libres[0].hauteur, null, null,
                                                                   libres[0].degagements));
      b.className = "placer-tout";
      li.append(b);
    }
    for (const f of ap.fonctions) {
      const d = document.createElement("div");
      const ici = f.placements.filter((q) => q.page === x.id);
      d.className = "fn" + (f.placements.length ? " place" : "") + (f.largeur ? "" : " impossible")
        + (etat.aPlacer?.cle_unite === f.cle ? " choisie" : "") + (f.rang ? " supp" : "")
        + (etat.vue3d?.choisi === f.cle ? " choisie3d" : "");
      d.dataset.cle = f.cle;
      const nom = (ap.bornier ? `:${f.designation}` : f.repere.slice(f.repere.lastIndexOf("-")))
        + (f.rang ? ` + ${t("article_supp", { n: f.rang + 1 })}` : "") + (f.fixation === "porte" ? ` (${t("monte_porte")})` : "");
      const etatTexte = ici.length ? "✓" + (ici[0].rail ? ` ${ici[0].rail}` : "")
        : f.placements.length ? t("place_ailleurs", { p: f.placements[0].nom_page }) : f.largeur ? `${nombreSaisi(f.largeur)} × ${nombreSaisi(f.hauteur)}` : t("sans_dimensions");
      d.innerHTML = "<span></span><span></span>";
      d.firstChild.textContent = `${f.placements.length ? "✓" : "☐"} ${nom}${f.article ? " · " + f.article.split(":")[1] : ""}`;
      d.lastChild.textContent = etatTexte.replace(/^✓/, "");
      d.onclick = () => choisirImplantation(x, f);
      d._contexte = () => contexteImplantation(x, ap, f);
      if (!f.placements.length && f.largeur && ecriturePage()) {
        d.draggable = true;
        d.title = t("glisser_fonction");
        d.ondragstart = (ev) => {
          ev.dataTransfer.setData(MIME_GLISSER, JSON.stringify(chargeImplantation(f)));
          ev.dataTransfer.effectAllowed = "copy";
        };
      }
      li.append(d);
    }
    ua.append(li);
  }
  listeAuClavier(uo, "li[data-id]");
  listeAuClavier(ua, ".fn");
}

function selectionnerSurPage(type, id) {
  if (!svg()?.querySelector(`[data-id="${id}"]`)) return;
  etat.selection = { type, id };
  etat.selectionPlus = [];
  marquerSelection();
}

/** Contexte d'une fonction du navigateur d'implantation : la placer ou la sélectionner, voir le schéma, la 3D. */
function contexteImplantation(x, ap, f) {
  const schema = etat.schema?.appareils.find((a) => a.repere === ap.repere || a.id === ap.id);
  const fs = schema?.fonctions.find((g) => g.id === f.id) || null;
  return { type: "implantation_nav", objet: { type: "implantation_nav", x, f, ap: schema, fImpl: f, page: pageCourante(),
           pl: f.placements[0] ? { id: f.placements[0].id } : null, ...(fs ? { f: fs, fImplantation: f } : {}),
           entete: { titre: f.repere, sous: [f.article, f.placements.length ? t("place_ici") : t("non_place")].filter(Boolean).join(" · ") } } };
}

const chargeImplantation = (f) => ({ genre: "implantation", cle: "fonction", id: f.id, rang: f.rang || 0, largeur: f.largeur, hauteur: f.hauteur });

/** Clic sur une fonction du navigateur d'implantation : la sélectionner (placée ici), y aller (placée ailleurs), ou
 *  armer son placement (non placée). */
async function choisirImplantation(x, f) {
  if (etat.vue3d) { choisir3d(f.cle); return; }  // vue 3D ouverte : surligner l'appareil en 3D
  const ici = f.placements.filter((q) => q.page === x.id);
  if (ici.length) { etat.selection = { type: "implantation", id: ici[0].id }; marquerSelection(); return; }
  if (f.placements.length) { etat.selection = { type: "implantation", id: f.placements[0].id }; await choisirPage(f.placements[0].page); return; }
  if (f.largeur && pageLibre()) armerImplantation("fonction", f.id, f.repere, f.largeur, f.hauteur, f.rang || 0, f.fixation, f.degagements);
  else if (!f.largeur && !f.rang && pageLibre() && ecriturePage()) await saisirDimensionsPose(f);  // dimensions saisies à la pose
}

// Vue liste du navigateur d'implantation : une ligne par fonction à placer (appareil, borne), colonnes et tri au choix ;
// une ligne non placée se glisse sur la page d'implantation.
function listeImplantation(x) {
  const lignes = x.appareils.flatMap((ap) => ap.fonctions.map((f) => ({ ap, f })));
  const etatTexte = ({ f }) => {
    const ici = f.placements.filter((q) => q.page === x.id);
    return ici.length ? t("place_ici") : f.placements.length ? t("place_ailleurs", { p: f.placements[0].nom_page })
      : f.largeur ? t("non_place") : t("sans_dimensions");
  };
  vueListe({
    nav: "implantation", hote: $("#im-liste"), lignes, id: ({ f }) => f.cle || f.id, vide: "aucun_appareil",
    classe: ({ f }) => (f.placements.length ? "place" : f.largeur ? "non-placee" : "impossible"),
    surClic: ({ f }) => choisirImplantation(x, f),
    glisser: ({ f }) => (!f.placements.length && f.largeur ? chargeImplantation(f) : null),
    menu: (choisis, { ap, f }) => contexteImplantation(x, ap, f),
    colonnes: [
      colonne("repere", t("col_repere"), ({ f }) => f.repere),
      colonne("appareil", t("col_appareil"), ({ ap }) => ap.libelle, { defaut: false }),
      colonne("fonction", t("col_fonction"), ({ f }) => nomAffiche(f), { defaut: false }),
      colonne("article", t("article"), ({ f }) => f.article + (f.rang ? ` (${t("article_supp", { n: f.rang + 1 })})` : "")),
      colonne("dimensions", t("col_dimensions"), ({ f }) => (f.largeur ? f.largeur * f.hauteur : null),
              { rendu: ({ f }, td) => { td.textContent = f.largeur ? `${nombreSaisi(f.largeur)} × ${nombreSaisi(f.hauteur)}` : ""; } }),
      colonne("etat", t("col_etat"), etatTexte),
      colonne("rail", t("rail"), ({ f }) => f.placements.find((q) => q.page === x.id)?.rail ?? null, { defaut: false }),
      colonne("pages", t("col_pages"), ({ f }) => f.placements.map((q) => q.nom_page).join(" "),
              { defaut: false, rendu: cellulePages(({ f }) => [...new Map(f.placements.map((q) => [q.page, { id: q.page, nom_page: q.nom_page }])).values()]) }),
    ],
  });
}

/** Pose un appareil ou une fonction sur la page d'implantation, centré sous le pointeur (outil ou glisser-déposer). */
async function implanter(cle, id, largeur, hauteur, ev, rang = null, saisie = false) {
  const [rx, ry] = coordonneesReelles(ev);
  // Rotation en cours (touche R) : à 90 et 270, les dimensions de l'article s'échangent.
  const tourne = etat.rotation % 180 !== 0;
  const [w, h] = tourne ? [hauteur, largeur] : [largeur, hauteur];
  // Centré sur le pointeur, accroché aux voisins (aimant ; Alt : grille seule).
  const a = accrocher({ x: rx - w / 2, y: ry - h / 2, l: w, h }, rectsImplantation(), !!ev.altKey);
  const corps = { [cle]: id, x: a.x, y: a.y, rotation: etat.rotation };
  if (rang !== null && rang !== undefined && cle === "fonction") corps.article = rang;  // un placement par article
  if (saisie) Object.assign(corps, { largeur, hauteur });  // article sans dimensions : celles saisies, avant rotation
  const r = await ecrire(`/pages/${etat.page}/implantation`, "POST", corps);
  if (r) etat.selection = { type: "implantation", id: r.ids[0] };
  choisirOutil("selection");
  marquerSelection();
  if (r?.propositions?.length) proposerAccessoires("placements_implantation", r.propositions);
}

/** Fenêtre des accessoires proposés (liste d'accessoires de l'article d'un rail ou d'un appareil posé, comme EPLAN) :
 *  les cochés sont posés sur le rail, rattachés à leur source. */
function proposerAccessoires(type, propositions) {
  if (!etat.ecriture) return;
  const ul = $("#accessoires-liste");
  ul.replaceChildren();
  for (const [i, p] of propositions.entries()) {
    const li = document.createElement("li");
    li.innerHTML = `<label><input type="checkbox" checked data-i="${i}"> <span></span></label>`;
    li.querySelector("span").textContent = t("proposition", { q: p.quantite, n: t(p.type), a: p.reference + (p.designation ? ` — ${p.designation}` : ""),
                                                             r: p.rail, s: p.source });
    ul.append(li);
  }
  $("#accessoires-formulaire").onsubmit = async (ev) => {
    ev.preventDefault();
    $("#accessoires").close();
    const choisis = [...ul.querySelectorAll("input:checked")].map((c) => propositions[+c.dataset.i]);
    let n = 0;
    for (const cible of [...new Set(choisis.map((p) => p.cible))]) {
      const articles = choisis.filter((p) => p.cible === cible).map((p) => p.article);
      const r = await ecrire(`/${type}/${cible}/propositions`, "POST", { articles });
      n += r?.ids?.length || 0;
    }
    if (n) message(() => t("accessoires_poses", { n }));
  };
  $("#accessoires-fermer").onclick = () => $("#accessoires").close();
  $("#accessoires").showModal();
}

// --- vue 3D de l'armoire (Pro Panel, étape 1) ------------------------------------------------------------
// La scène vient du serveur (`GET /pages/{id}/3d`) ; three.js n'est chargé qu'à la première ouverture.

async function ouvrirVue3d() {
  const p = pageCourante();
  if (p?.type !== "implantation") return;
  if (!etat.vue3d) {
    const { creerVisionneuse } = await import("./visionneuse3d.js");
    $("#vue-3d").hidden = false;
    etat.vue3d = { visionneuse: await creerVisionneuse($("#v3d-toile"), { surSelection: (e) => selection3d(e) }), choisi: null, scene: null };
    etat.vue3d.visionneuse.montrerDegagements($("#v3d-degagements").getAttribute("aria-pressed") === "true");
  }
  try {
    await chargerVue3d(false);
  } catch (e) {
    fermerVue3d();
    message(e.message, true);
  }
}

async function chargerVue3d(garder) {
  const v = etat.vue3d;
  if (!v || !etat.page) return;
  let s;
  try { s = await api(`/pages/${etat.page}/3d`); } catch (e) { if (!garder) throw e; message(e.message, true); return; }
  v.scene = s;
  v.visionneuse.afficher(s, garder);
  $("#v3d-titre").textContent = [s.lieu, s.armoire ? `${s.armoire.designation} ${[s.armoire.largeur, s.armoire.hauteur, s.armoire.profondeur].map(nombreSaisi).join(" × ")} mm` : ""]
    .filter(Boolean).join(" · ");
  $("#v3d-porte").disabled = !s.porte;
  $("#v3d-porte").textContent = t(v.visionneuse.porteOuverte ? "fermer_porte" : "ouvrir_porte");
  const ul = $("#v3d-constats");
  ul.replaceChildren();
  for (const c of s.constats) {
    const li = document.createElement("li");
    li.className = c.gravite;
    li.textContent = texteConstat(c);
    li.title = c.objet || "";
    li.onclick = () => choisir3d(c.elements[0]);
    ul.append(li);
  }
  if (v.choisi) choisir3d(v.choisi);
  listeFils(s);
  afficherRoutage(s.routage);
}

// --- routage des fils (Pro Panel, étape 2) -------------------------------------------------------------------
// `POST /pages/{id}/routage` route les fils du lieu de montage ; l'état (à jour, périmé) vient de `GET /pages/{id}/routage`
// et de la scène 3D, qui porte les fils routés.

function texteRoutage(r) {
  if (!r || r.etat === "absent") return t("routage_absent");
  if (r.etat === "perime") return t("routage_perime");
  return t("routage_a_jour", { n: r.routes, r: r.non_routables, m: nombreSaisi(((r.longueur_totale || 0) / 1000).toFixed(2)) });
}

function afficherRoutage(r) {
  for (const el of [$("#im-routage"), $("#v3d-routage")]) {
    el.textContent = texteRoutage(r);
    el.classList.toggle("perime", r?.etat === "perime");
  }
}

async function lireRoutage(page) {
  try {
    const r = await api(`/pages/${page}/routage`);
    if (page === etat.page) afficherRoutage(r);
  } catch { afficherRoutage(null); }
}

const REGLAGES_ROUTAGE = ["reserve", "longueur_supplementaire", "distance_max", "tolerance_goulottes", "remplissage_max",
                          "remplissage_alerte", "longueur_passage", "rayon_facteur", "diagonale_section"];

/** Champs du dialogue « Router les fils » (les réglages de « Verbindungen routen » d'EPLAN) : vides, les réglages du
 * standard (montrés en indication) ; remplis, ceux du dernier routage qui les remplaçait. */
function champsRoutage(lu) {
  const std = lu?.standard || {}, p = lu?.parametres || {}, pris = new Set(p.surcharges || []);
  const garde = (k) => (pris.has(k) ? p[k] : null);
  const choix = (k, options) => ({ nom: k, libelle: t(`rg_${k}`), type: "liste", valeur: garde(k) === null ? "" : String(garde(k)),
    options: [{ valeur: "", libelle: t("rg_standard", { v: options.find((o) => o.valeur === String(std[k]))?.libelle ?? "" }) }, ...options] });
  return [
    ...REGLAGES_ROUTAGE.map((k) => ({ nom: k, libelle: t(`rg_${k}`), type: "nombre", valeur: nombreSaisi(garde(k)),
                                     indication: std[k] !== undefined ? t("rg_standard", { v: nombreSaisi(std[k]) }) : "",
                                     ...(k === "diagonale_section" ? { aide: t("rg_diagonale_aide") } : {}) })),
    choix("courbure_longueur", [{ valeur: "true", libelle: t("oui") }, { valeur: "false", libelle: t("non") }]),
    choix("trace_plage", [{ valeur: "diagonal", libelle: t("rg_diagonal") }, { valeur: "orthogonal", libelle: t("rg_orthogonal") }]),
  ];
}

/** Corps de `POST /pages/{id}/routage` : les réglages saisis seulement (un champ vide garde le standard). */
function corpsRoutage(v) {
  const corps = {};
  for (const k of REGLAGES_ROUTAGE) if (v[k] !== "") corps[k] = nombre(v[k]);
  if (v.courbure_longueur !== "") corps.courbure_longueur = v.courbure_longueur === "true";
  if (v.trace_plage !== "") corps.trace_plage = v.trace_plage;
  return corps;
}

async function routerFils() {
  if (!etat.page || pageCourante()?.type !== "implantation") return;
  const page = etat.page;
  let lu = null;
  try { lu = await api(`/pages/${page}/routage`); } catch { lu = null; }
  const v = await saisir({ titre: t("router"), texte: t("rg_aide"), champs: champsRoutage(lu), ok: t("router").replace(/…/g, ""),
    valider: (x) => (REGLAGES_ROUTAGE.some((k) => x[k] !== "" && !(nombre(x[k]) >= 0)) ? t("rg_nombre") : null) });
  if (v === null || etat.page !== page) return;
  const r = await ecrire(`/pages/${page}/routage`, "POST", corpsRoutage(v));
  if (!r) return;
  afficherRoutage(r);
  message(() => t("routage_fait", { n: r.routes, r: r.non_routables }));
}

/** Nom d'un point d'une courbe routée (`courbes[].point` : 0 le raccordement de départ, puis les points de passage P1…
 *  comme dans l'outil de dessin, le dernier le raccordement d'arrivée) : les raccordements par leur nom, pas « P0 ». */
function nomPointCourbe(f, i) {
  const n = f.trace?.points?.length ?? 0;
  return i === 0 ? f.de : i === n + 1 ? f.vers : `P${i}`;
}

function listeFils(s) {
  const ul = $("#v3d-fils ul");
  ul.replaceChildren();
  const titreTrace = (f) => (f.trace ? `${t("trace_impose")}${dp()}${f.trace.fige ? t("trace_fige")
    : f.trace.dessine ? `${t("trace_dessine")} (${f.trace.points.length})` : f.trace.passages.join(";")}` : "");
  for (const f of s.fils || []) {
    const li = document.createElement("li");
    li.dataset.cle = f.cle;
    const teinte = document.createElement("span");
    teinte.className = "teinte";
    teinte.style.background = f.couleur_affichage;
    li.append(teinte, [`${f.cable && f.numero ? f.numero + dp() : ""}${f.de} → ${f.vers}`, [f.couleur, f.section != null ? `${nombreSaisi(f.section)} mm²` : null].filter(Boolean).join(" ") || null,
      `${f.longueur} mm`, f.chemin].filter(Boolean).join(" · "));
    li.title = [f.numero ? `${f.numero}` : "", titreTrace(f),
                f.passages?.length ? t("fil_passages", { l: f.passages.join(", "), mm: nombreSaisi(f.longueur_passages) }) : "",
                f.plages?.length ? t("fil_plages", { l: f.plages.join(", ") }) : "",
                f.raccordement === "diagonal" ? t("fil_diagonal") : "",
                f.rayon_courbure ? t("fil_rayon", { r: nombreSaisi(f.rayon_courbure) }) : "",
                f.courbure_serree?.length ? t("fil_rayon_serre", { l: f.courbure_serree.join(", ") }) : "",
                f.courbes?.length ? t("fil_courbes", { l: f.courbes.map((c) => `${nomPointCourbe(f, c.point)} ${nombreSaisi(c.rayon)} mm`).join(", ") }) : "",
                f.collisions?.length ? t("dessin_collision", { o: f.collisions.join(", ") }) : "",
                t("trace_aide")].filter(Boolean).join(" · ");
    if (f.trace) li.classList.add("trace-impose");
    if (f.collisions?.length) li.classList.add("collision");  // traverse un objet : signalé, à revoir
    li.onclick = () => choisirFil(f.cle);
    li.ondblclick = () => imposerTrace(f);
    ul.append(li);
  }
  // Fils et câbles non routés, avec leur statut (tracé imposé impossible compris) : double-clic pour corriger le tracé.
  const nonRoutes = s.routage?.non_routes || [];
  for (const f of nonRoutes) {
    const li = document.createElement("li");
    li.dataset.cle = f.cle;
    li.className = "non-route" + (f.trace ? " trace-impose" : "");
    li.textContent = [`${f.cable && f.numero ? f.numero + dp() : ""}${f.de} → ${f.vers}`, t(`statut_${f.statut}`), f.manque || null]
      .filter(Boolean).join(" · ");
    li.title = [titreTrace(f), f.raison ? t(`raison_${f.raison}`, { m: f.manque || "" }) : "", t("trace_aide")].filter(Boolean).join(" · ");
    li.onclick = () => choisirFil(f.cle);
    li.ondblclick = () => imposerTrace(f);
    ul.append(li);
  }
  $("#v3d-fils").hidden = !((s.fils || []).length + nonRoutes.length) || $("#v3d-fils-bouton").getAttribute("aria-pressed") === "false";
}

/** Tracé imposé d'un fil ou d'un câble (Verlegestreckenvorgabe d'EPLAN) : porteurs à traverser, ou tracé figé. */
async function imposerTrace(f) {
  if (!etat.page) return;
  const cle = f.cable ? `cable:${f.cle}` : f.cle;
  const v = await saisir({ titre: `${t("trace_impose")} · ${f.de} → ${f.vers}`, champs: [
    { nom: "passages", libelle: t("trace_passages"), valeur: (f.trace?.passages || []).join(";") },
    { nom: "fige", libelle: t("trace_figer"), type: "case", valeur: !!f.trace?.fige }] });
  if (v === null) return;
  const r = await ecrire(`/pages/${etat.page}/routage/traces`, "PUT", { cle, passages: v.passages || "", fige: !!v.fige });
  if (!r) return;
  afficherRoutage(r);
  message(() => t("trace_fait"));
}

function choisirFil(cle) {
  const v = etat.vue3d;
  if (!v) return;
  const oui = v.visionneuse.selectionnerFil(cle);
  v.fil = cle;  // fil choisi (routé ou non) : celui que « Dessiner le tracé » dessine
  for (const li of document.querySelectorAll("#v3d-fils li")) li.classList.toggle("choisi", li.dataset.cle === cle);
  const f = v.scene?.fils.find((x) => x.cle === cle);
  if (oui && f) message(`${f.de} → ${f.vers} · ${f.longueur} mm · ${f.chemin}`);
}

// --- tracé dessiné (comme les points de contrôle d'une connexion « frei verlegt » d'EPLAN Pro Panel) ----------------
// Le fil choisi dans la liste se dessine point par point dans la vue 3D (accroché aux porteurs et aux raccordements) ;
// Entrée valide : `PUT /pages/{id}/routage/traces` (`points`, `router`), le lieu est routé de nouveau aussitôt.

function filDeLaScene(cle) {
  const s = etat.vue3d?.scene;
  return [...(s?.fils || []), ...(s?.routage?.non_routes || [])].find((x) => x.cle === cle);
}

function commencerDessin() {
  const v = etat.vue3d;
  if (!v || !etat.page) return;
  const f = filDeLaScene(v.fil);
  if (!f) { message(() => t("dessin_choisir"), true); return; }
  if (!f.bouts) { message(() => t("dessin_sans_bouts", { f: `${f.de} → ${f.vers}` }), true); return; }
  const tr = f.trace?.dessine ? f.trace : null;
  v.dessin = { f };
  v.visionneuse.dessinerTrace({ cle: f.cle, de: f.bouts[0], vers: f.bouts[1], sens: f.sens, points: tr?.points, porteurs: tr?.porteurs,
                                courbes: tr?.courbes, aligneDepart: tr?.aligne_depart, aligneArrivee: tr?.aligne_arrivee },
                              { surChange: afficherDessin, surValider: () => validerDessin().catch((e) => message(e.message, true)),
                                surAligner: messageAlignement });
  v.dessin.depart = JSON.stringify(v.visionneuse.etatDessin().points);  // points du dernier routage
  $("#v3d-dessin").hidden = false;
  $("#v3d-aide").textContent = t("dessin_aide");
  afficherDessin(v.visionneuse.etatDessin());
}

const OBJETS_PLEINS = ["appareil", "borne", "appareil_porte", "accessoire", "rail"];

/** Objets pleins que traverse la courbe dessinée (vérification de collision d'EPLAN Pro Panel ; même calcul que le
 * contrôle `implantation.trace_collision` du serveur, `courbe_trace.collisions`). */
function objetsTraverses(scene, pts) {
  const pleins = (scene?.elements || []).filter((x) => OBJETS_PLEINS.includes(x.type));
  const boites = pleins.map((x) => [[x.x, x.y, x.z], [x.x + x.largeur, x.y + x.hauteur, x.z + x.profondeur]]);
  return [...new Set(collisionsCourbe(pts || [], boites).map((i) => pleins[i].nom))];
}

/** Ce que la barre du dessin signale : pourquoi le dernier routage n'a pas tenu le tracé (tant que ses points n'ont
 * pas changé), puis les objets que la courbe traverse, recalculés à chaque point. */
function problemesDessin(f, e, depart, scene) {
  const sortie = [];
  if (f.statut === "trace_impossible" && depart === JSON.stringify(e.points)) {
    sortie.push([t("statut_trace_impossible"), f.raison ? t(`raison_${f.raison}`, { m: f.manque || "" }) : ""].filter(Boolean).join(" · "));
  }
  const noms = objetsTraverses(scene, e.trace);
  if (noms.length) sortie.push(t("dessin_collision", { o: noms.join(", ") }));
  return sortie;
}

/** Barre d'état du dessin (3D et 2D) : les morceaux joints par « · », les problèmes en rouge. */
function ecrireEtatDessin(el, morceaux, problemes = []) {
  el.replaceChildren();
  for (const m of morceaux.filter(Boolean)) el.append(el.childNodes.length ? " · " : "", m);
  for (const p of problemes) {
    const s = document.createElement("span");
    s.className = "probleme";
    s.textContent = p;
    el.append(el.childNodes.length ? " · " : "", s);
  }
}

/** Alignement tangentiel fait (point ou bout raccordé, et objet), retiré d'un bout, ou refusé (aucune arête). */
function messageAlignement(r) {
  if (r?.bout && !r.nom) message(() => t("dessin_bout_libre", { b: t(`dessin_${r.bout}`) }));
  else if (r?.bout) message(() => t("dessin_bout_aligne_fait", { b: t(`dessin_${r.bout}`), o: r.nom }));
  else if (r) message(() => t("dessin_aligne_fait", { p: r.point + 1, o: r.nom }));
  else message(() => t("dessin_sans_arete"), true);
}

/** Texte de l'alignement en cours : point de passage (`P2`) ou bout raccordé visé. */
function texteAlignement(i) {
  return i === "depart" || i === "arrivee" ? t("dessin_aligner_bout", { b: t(`dessin_${i}`) }) : t("dessin_aligner_choisir", { p: i + 1 });
}

/** Bouts raccordés alignés sur une arête, pour `PUT …/routage/traces` (null : la direction du raccordement). */
function boutsDessin(e) {
  return { aligne_depart: e.bouts?.depart ?? null, aligne_arrivee: e.bouts?.arrivee ?? null };
}

function alignerDessin3d() {
  const v = etat.vue3d;
  if (!v?.dessin) return;
  if (v.visionneuse.aligner() === null) message(() => t("dessin_aligner_point"), true);
}

function afficherDessin(e) {
  const d = etat.vue3d?.dessin, f = d?.f;
  if (!f || !e) return;
  if (e.alignement !== null && e.alignement !== undefined) {
    ecrireEtatDessin($("#v3d-dessin-etat"), [`${f.de} → ${f.vers}`, texteAlignement(e.alignement), e.arete || ""]);
    return;
  }
  const x = e.survol;
  const accroche = !x ? "" : x.type === "libre" ? t("dessin_libre", { z: nombreSaisi(x.p[2]) })
    : x.type === "raccordement" ? t("dessin_raccordement") : t("dessin_accroche", { p: x.porteur });
  ecrireEtatDessin($("#v3d-dessin-etat"), [`${f.de} → ${f.vers}`, t("dessin_etat", { n: e.points.length, mm: nombreSaisi(e.apercu) }),
                                           texteCourbe(e), accroche], problemesDessin(f, e, d.depart, etat.vue3d.scene));
}

/** Réglage de la courbe au point réglé (Origine, Fin, Tab) et plus petit rayon des courbes du tracé. */
function texteCourbe(e) {
  if (e.regle === null || e.regle === undefined) return "";
  const c = e.courbes[e.regle];
  const point = c?.aligne ? t("dessin_aligne", { p: e.regle + 1, k: nombreSaisi(c.tension) }) : c ? t("dessin_courbe", { p: e.regle + 1, k: nombreSaisi(c.tension), a: nombreSaisi(c.angle) })
    : t("dessin_vif", { p: e.regle + 1 });
  return e.rayon ? `${point} · ${t("dessin_rayon", { r: nombreSaisi(Math.round(e.rayon * 10) / 10) })}` : point;
}

/** Points d'un tracé dessiné pour `PUT …/routage/traces` : position, porteur accroché, courbe (tension, angle). */
function pointsDessin(e) {
  return e.points.map((p, i) => ({ point: p, porteur: e.porteurs[i], ...(e.courbes[i] ? { tension: e.courbes[i].tension, angle: e.courbes[i].angle } : {}),
                                  ...(e.courbes[i]?.aligne ? { aligne: e.courbes[i].aligne } : {}) }));
}

function finirDessin3d() {
  const v = etat.vue3d;
  if (!v?.dessin) return;
  v.visionneuse.finirDessin();
  v.dessin = null;
  $("#v3d-dessin").hidden = true;
  $("#v3d-aide").textContent = t("aide_3d");
}

/** Résultat d'un tracé enregistré : longueur routée, ou pourquoi il ne tient pas. */
function messageDessin(r, f, dessine) {
  const x = [...(r.liste || []), ...(r.liste_cables || [])].find((y) => y.cle === f.cle);
  if (x?.statut === "trace_impossible") {
    message(() => `${f.de} → ${f.vers}${dp()}${t("statut_trace_impossible")} · ${t(`raison_${x.raison}`, { m: x.manque || "" })}`, true);
  } else {
    message(() => (dessine ? t("dessin_fait", { f: `${f.de} → ${f.vers}`, mm: x?.longueur ?? "" }) : t("dessin_retire")));
  }
}

async function validerDessin() {
  const v = etat.vue3d;
  const d = v?.dessin;
  if (!d) return;
  const e = v.visionneuse.etatDessin();
  const cle = d.f.cable ? `cable:${d.f.cle}` : d.f.cle;
  const points = pointsDessin(e);
  const r = await ecrire(`/pages/${etat.page}/routage/traces`, "PUT", { cle, points, router: true, ...boutsDessin(e) });
  if (!r) return;  // refusé (point hors de son porteur…) : le dessin reste ouvert
  finirDessin3d();
  afficherRoutage(r);
  await chargerVue3d(true);
  messageDessin(r, d.f, points.length > 0);
}

async function effacerDessin() {
  const v = etat.vue3d;
  const d = v?.dessin;
  if (!d) return;
  finirDessin3d();
  if (!d.f.trace) return;
  const cle = d.f.cable ? `cable:${d.f.cle}` : d.f.cle;
  const r = await ecrire(`/pages/${etat.page}/routage/traces?cle=${encodeURIComponent(cle)}&router=true`, "DELETE");
  if (!r) return;
  afficherRoutage(r);
  await chargerVue3d(true);
  messageDessin(r, d.f, false);
}

// --- tracé dessiné sur la page d'implantation (vue de face) --------------------------------------------------------
// Même outil que dans la visionneuse 3D, vu de face : le fil choisi se dessine point par point sur la page ; un point
// s'accroche (12 px, ou sur le profil d'une goulotte) au raccordement d'un fil, à l'axe d'un porteur (bouts et milieu
// d'abord ; sa profondeur est celle de l'axe), à un passage de câblage ou à une plage (sa profondeur : celle des
// points libres, ramenée dans le passage ; le milieu de la plage) ; sinon il est libre, à la profondeur réglée dans
// la barre (devant ou derrière la plaque, dans une plage, ou comme le point précédent). Glisser un point le déplace,
// Ctrl + clic insère, Suppr retire le point choisi ; Origine, Fin et Tab règlent la courbe ; Entrée valide et route.
// Repère : x 3D = x de la page − ox, y 3D = oy − y de la page (`origine` de la page de face dans la scène 3D).

const SEUIL_2D = 12;
const COULEURS_2D = { raccordement: "#2f6fd0", goulotte: "#2e9c3e", chemin: "#2e9c3e", passage: "#2e9c3e", plage: "#26b3ad", libre: "#5a5f66" };
const arrondi1 = (v) => Math.round(v * 10) / 10;

function versPage2d(p) { const [ox, oy] = etat.trace2d.origine; return [p[0] + ox, oy - p[1]]; }

/** Position à l'écran (px) d'un point 3D vu de face. */
function ecran2d(p) {
  const g = svg()?.querySelector("g.impl");
  const [x, y] = versPage2d(p);
  const q = svg().createSVGPoint();
  q.x = x; q.y = y;
  const r = q.matrixTransform(g.getScreenCTM());
  return { x: r.x, y: r.y };
}

function ecart2d(p, ev) { const e = ecran2d(p); return Math.hypot(e.x - ev.clientX, e.y - ev.clientY); }

/** Souris en coordonnées 3D vues de face (x, y). */
function souris2d(ev) { const [rx, ry] = coordonneesReelles(ev); const [ox, oy] = etat.trace2d.origine; return [rx - ox, oy - ry]; }

/** Profondeur des points libres : celle réglée dans la barre, sinon celle du point d'avant (le départ pour le premier). */
function zLibre2d(rang = etat.trace2d.pts.length) {
  const d = etat.trace2d;
  return d.z ?? (d.pts[rang - 1]?.p ?? d.de)[2];
}

/** Point accroché sous la souris (raccordement, porteur, plage, sinon libre). */
function accrocher2d(ev, rang) {
  const d = etat.trace2d, s = d.scene, [mx, my] = souris2d(ev), z = zLibre2d(rang);
  let mieux = null;
  for (const p of [d.de, d.vers, ...[...(s.fils || []), ...(s.routage?.non_routes || [])].flatMap((f) => f.bouts || [])]) {
    const e = ecart2d(p, ev);
    if (e <= SEUIL_2D && (!mieux || e < mieux.d)) mieux = { d: e, p: p.map(arrondi1), porteur: null, type: "raccordement" };
  }
  if (mieux) return mieux;
  for (const x of s.porteurs || []) {
    if (x.type === "plage") continue;
    if (x.type === "passage") {  // vu de face, un passage est son ouverture : le point y prend la profondeur réglée
      const b = x.boite, dedans = b && mx >= b[0] && mx <= b[2] && my >= b[1] && my <= b[3];
      const zs = [x.de[2], x.a[2]], e = ecart2d(x.de, ev);
      if (dedans || e <= SEUIL_2D) {
        const p = [x.de[0], x.de[1], Math.min(Math.max(...zs), Math.max(Math.min(...zs), z))].map(arrondi1);
        if (!mieux || e < mieux.d) mieux = { d: dedans ? 0 : e, p, porteur: x.nom, type: x.type };
      }
      continue;
    }
    const u = [x.a[0] - x.de[0], x.a[1] - x.de[1]], n = u[0] * u[0] + u[1] * u[1];
    const t = n ? Math.max(0, Math.min(1, ((mx - x.de[0]) * u[0] + (my - x.de[1]) * u[1]) / n)) : 0;
    let p = x.de.map((v, i) => v + t * (x.a[i] - v));
    const milieu = x.de.map((v, i) => (v + x.a[i]) / 2);
    const remarquable = [x.de, x.a, milieu].find((q) => ecart2d(q, ev) <= SEUIL_2D);
    if (remarquable) p = [...remarquable];
    const e = ecart2d(p, ev), mm = Math.hypot(p[0] - mx, p[1] - my);
    if ((e <= SEUIL_2D || mm <= (x.demi_profil || 0)) && (!mieux || e < mieux.d)) mieux = { d: e, p: p.map(arrondi1), porteur: x.nom, type: x.type };
  }
  if (mieux) return mieux;
  for (const x of s.porteurs || []) {
    if (x.type !== "plage") continue;
    const min = x.de.map((v, i) => Math.min(v, x.a[i])), max = x.de.map((v, i) => Math.max(v, x.a[i]));
    if (mx < min[0] || mx > max[0] || my < min[1] || my > max[1]) continue;
    return { d: 0, p: [mx, my, (min[2] + max[2]) / 2].map(arrondi1), porteur: x.nom, type: "plage" };
  }
  return { d: 0, p: [mx, my, z].map(arrondi1), porteur: null, type: "libre" };
}

function survolAjoute2d() { const d = etat.trace2d; return d.survol && d.prise === null && d.alignement === null && d.survol.type !== "raccordement"; }

/** Nœuds de la courbe (départ, points, arrivée), courbe de chaque point et directions de sortie des raccordements. */
function noeuds2d(avecSurvol = true) {
  const d = etat.trace2d, pts = d.pts.map((x) => x.p), r = d.pts.map((x) => x.courbe);
  if (avecSurvol && survolAjoute2d()) { pts.push(d.survol.p); r.push(null); }
  return { noeuds: [d.de, ...pts, d.vers], reglages: r, sens: sensEffectif(d.f.sens || null, d.bouts.depart, d.bouts.arrivee) };
}

// Alignement tangentiel (« Kurvenverlauf tangential ausrichten » d'EPLAN), vu de face : A, puis clic sur l'arête d'un
// objet (la plus proche du curseur dans le plus petit objet qui le contient : horizontale ou verticale) ou sur l'axe
// d'une goulotte, d'un chemin ; la direction suit le sens du tracé, Maj l'inverse.

/** Arête sous la souris : { dir, nom } ou null. */
function arete2d(ev) {
  const d = etat.trace2d, s = d.scene, [mx, my] = souris2d(ev);
  let mieux = null;
  for (const x of s.porteurs || []) {
    if (x.type === "plage" || x.type === "passage") continue;
    const u = x.a.map((v, i) => v - x.de[i]), n2 = u[0] * u[0] + u[1] * u[1], n3 = Math.hypot(...u);
    if (n3 < 1e-9) continue;
    const k = n2 ? Math.max(0, Math.min(1, ((mx - x.de[0]) * u[0] + (my - x.de[1]) * u[1]) / n2)) : 0;
    const e = ecart2d(x.de.map((v, i) => v + k * u[i]), ev);
    if (e <= SEUIL_2D && (!mieux || e < mieux.d)) mieux = { d: e, dir: u.map((v) => v / n3), nom: x.nom };
  }
  if (mieux) return mieux;
  const marge = SEUIL_2D * (echellePage() || 1) / 4;
  const sous = (s.elements || []).filter((e) => (!e.page || String(e.page) === String(d.page)) && e.type !== "armoire"
    && mx >= e.x - marge && mx <= e.x + e.largeur + marge && my >= e.y - marge && my <= e.y + e.hauteur + marge)
    .sort((a, b) => a.largeur * a.hauteur - b.largeur * b.hauteur);
  const e = sous[0];
  if (!e) return null;
  const verticale = Math.min(Math.abs(mx - e.x), Math.abs(e.x + e.largeur - mx)) <= Math.min(Math.abs(my - e.y), Math.abs(e.y + e.hauteur - my));
  return { d: 0, dir: verticale ? [0, 1, 0] : [1, 0, 0], nom: e.nom || e.type };
}

/** Direction au point `i` (ou au bout `depart`, `arrivee`) : celle de l'arête, dans le sens du tracé (Maj : inversée). */
function orienter2d(dir, i, inverse) {
  const { noeuds } = noeuds2d(false), n = noeuds.length - 1;
  const [a, b] = i === "depart" ? [noeuds[0], noeuds[1]] : i === "arrivee" ? [noeuds[n - 1], noeuds[n]] : [noeuds[i], noeuds[i + 2]];
  const ref = b.map((v, k) => v - a[k]);
  const s = (dir[0] * ref[0] + dir[1] * ref[1] + dir[2] * ref[2] < 0 ? -1 : 1) * (inverse ? -1 : 1);
  return dir.map((v) => Math.round(s * v * 10000) / 10000 + 0);
}

function aligner2d() {
  const d = etat.trace2d, i = rangRegle2d();
  if (!d) return;
  if (i === null) { message(() => t("dessin_aligner_point"), true); return; }
  d.alignement = i;
  d.actif = i;
  d.survol = null;
  dessinerTrace2d();
}

/** Retire l'alignement du bout visé par l'alignement en cours (il suit de nouveau son raccordement) ; faux sinon. */
function retirerAlignementBout2d() {
  const d = etat.trace2d;
  if (!d || !["depart", "arrivee"].includes(d.alignement)) return false;
  const bout = d.alignement;
  d.bouts[bout] = null;
  annulerAlignement2d();
  messageAlignement({ bout, nom: null });
  return true;
}

function annulerAlignement2d() {
  const d = etat.trace2d;
  if (!d || d.alignement === null) return false;
  d.alignement = null;
  d.arete = null;
  dessinerTrace2d();
  return true;
}

/** Le tracé sur la page : les autres tracés dessinés du lieu (pâles), la courbe en cours, ses points, le survol. */
function dessinerTrace2d() {
  const g = svg()?.querySelector("g.impl");
  svg()?.querySelector("g.trace2d")?.remove();
  const d = etat.trace2d;
  if (!g || !d || String(etat.page) !== String(d.page)) return;
  const e = echellePage() || 1, trait = 0.35 * e;
  const gr = document.createElementNS(NS, "g");
  gr.setAttribute("class", "trace2d");
  gr.setAttribute("pointer-events", "none");
  const ligne = (pts, couleur, largeur, tirets, opacite = 1) => {
    const l = document.createElementNS(NS, "polyline");
    l.setAttribute("points", pts.map((p) => versPage2d(p).map((v) => +v.toFixed(2)).join(",")).join(" "));
    l.setAttribute("fill", "none");
    l.setAttribute("stroke", couleur);
    l.setAttribute("stroke-width", largeur);
    l.setAttribute("stroke-opacity", opacite);
    if (tirets) l.setAttribute("stroke-dasharray", `${2 * e} ${1.2 * e}`);
    gr.append(l);
  };
  const carre = (p, couleur, k = 1) => {
    const [x, y] = versPage2d(p), c = 1.4 * e * k;
    const r = document.createElementNS(NS, "rect");
    for (const [a, v] of [["x", x - c / 2], ["y", y - c / 2], ["width", c], ["height", c], ["fill", couleur], ["stroke", "#fff"], ["stroke-width", trait / 2]]) r.setAttribute(a, v);
    gr.append(r);
  };
  for (const f of d.scene.fils || []) if (f.trace?.dessine && f.cle !== d.f.cle && f.points?.length > 1) ligne(f.points, "#e8590c", trait, false, 0.35);
  const { noeuds, reglages, sens } = noeuds2d();
  const c = construireCourbe(noeuds, reglages, sens);
  const troncons = c.troncons.map((q) => pointsCourbe({ noeuds: [q[0], q[q.length - 1]], troncons: [q] }));
  if (troncons.length > 1) ligne(troncons.slice(0, -1).flatMap((x, i) => (i ? x.slice(1) : x)), "#e8590c", 2.2 * trait, false);
  ligne(troncons[troncons.length - 1], "#e8590c", 1.6 * trait, true);
  d.pts.forEach((x, i) => carre(x.p, i === d.actif ? "#e8590c" : x.porteur ? COULEURS_2D.goulotte : COULEURS_2D.libre, x.courbe ? 1.25 : 1));
  for (const p of [d.de, d.vers]) carre(p, COULEURS_2D.raccordement, 0.8);
  if (d.survol && d.prise === null && d.alignement === null) carre(d.survol.p, COULEURS_2D[d.survol.type] || "#e8590c", 0.6);
  const vise = d.alignement === "depart" ? d.de : d.alignement === "arrivee" ? d.vers : d.pts[d.alignement]?.p;
  if (d.alignement !== null && d.arete && vise) {  // arête visée : un trait le long de sa direction
    const p = vise, k = 15 * e;
    ligne([p.map((v, i) => v - d.arete.dir[i] * k), p.map((v, i) => v + d.arete.dir[i] * k)], "#2f6fd0", trait, true);
  }
  g.append(gr);
  afficherTrace2d();
}

/** État du dessin, comme celui de la visionneuse 3D (même barre de texte, mêmes points envoyés au serveur). */
function etatTrace2d() {
  const d = etat.trace2d;
  const a = noeuds2d(false), b = noeuds2d();
  const fait = echantillonner(a.noeuds, a.reglages, a.sens), vu = echantillonner(b.noeuds, b.reglages, b.sens);
  return { points: d.pts.map((x) => x.p), porteurs: d.pts.map((x) => x.porteur), courbes: d.pts.map((x) => x.courbe), bouts: { ...d.bouts },
           longueur: Math.round(fait.longueur), apercu: Math.round(vu.longueur), rayon: fait.rayon, trace: fait.points, survol: d.survol,
           actif: d.actif, regle: d.actif ?? (d.pts.length ? d.pts.length - 1 : null), alignement: d.alignement,
           arete: d.arete?.nom ?? null };
}

function afficherTrace2d() {
  const d = etat.trace2d;
  if (!d) return;
  const e = etatTrace2d(), x = e.survol;
  if (e.alignement !== null) {
    ecrireEtatDessin($("#trace2d-etat"), [`${d.f.de} → ${d.f.vers}`, texteAlignement(e.alignement), e.arete || ""]);
    return;
  }
  const accroche = !x ? "" : x.type === "libre" ? t("dessin_libre", { z: nombreSaisi(x.p[2]) })
    : x.type === "raccordement" ? t("dessin_raccordement") : t("dessin_accroche", { p: x.porteur }) + ` (z = ${nombreSaisi(x.p[2])} mm)`;
  ecrireEtatDessin($("#trace2d-etat"), [`${d.f.de} → ${d.f.vers}`, t("dessin_etat", { n: e.points.length, mm: nombreSaisi(e.apercu) }),
                                        texteCourbe(e), accroche], problemesDessin(d.f, e, d.depart, d.scene));
}

/** Profondeurs proposées pour les points libres : devant et derrière la plaque, au milieu de chaque plage. */
function profondeurs2d(s) {
  const sortie = [{ valeur: "", libelle: t("trace2d_z_precedent") }];
  for (const p of (s.elements || []).filter((x) => x.type === "plaque")) {
    sortie.push({ valeur: arrondi1(p.z + p.profondeur + 20), libelle: t("trace2d_z_devant", { p: p.nom || "" }) });
    sortie.push({ valeur: arrondi1(p.z - 20), libelle: t("trace2d_z_derriere", { p: p.nom || "" }) });
  }
  for (const x of s.plages || []) sortie.push({ valeur: arrondi1((x.de[2] + x.a[2]) / 2), libelle: t("trace2d_z_plage", { p: x.nom }) });
  return sortie;
}

function remplirProfondeurs2d() {
  const sel = $("#trace2d-z-choix");
  sel.replaceChildren(...profondeurs2d(etat.trace2d.scene).map((o) => {
    const x = document.createElement("option");
    x.value = o.valeur;
    x.textContent = o.valeur === "" ? o.libelle : `${o.libelle} (${nombreSaisi(o.valeur)} mm)`;
    return x;
  }));
  sel.value = "";
  $("#trace2d-z").value = "";
}

async function commencerTrace2d() {
  const pg = pageCourante();
  const quitter = () => { if (etat.outil === "trace") choisirOutil("selection"); };
  if (pg?.type !== "implantation") { quitter(); return; }
  let s;
  try { s = await api(`/pages/${pg.id}/3d`); } catch (e) { message(e.message, true); quitter(); return; }
  const vue = (s.pages || []).find((x) => String(x.id) === String(pg.id));
  if (!vue?.origine) { message(() => t("trace2d_face"), true); quitter(); return; }
  const fils = [...(s.fils || []), ...(s.routage?.non_routes || [])].filter((f) => f.bouts);
  if (!fils.length) { message(() => t("trace2d_sans_fils"), true); quitter(); return; }
  const voulu = [etat.trace2dFil, etat.vue3d?.fil].find((c) => c && fils.some((f) => f.cle === c)) || fils[0].cle;
  const direct = etat.trace2dDirect && fils.some((f) => f.cle === etat.trace2dDirect) ? etat.trace2dDirect : null;
  etat.trace2dDirect = null;  // tracé cliqué sur la page : ouvert sans demander le fil
  const v = direct ? { fil: direct } : await saisir({ titre: t("dessiner_trace"), champs: [{ nom: "fil", libelle: t("trace2d_fil"), type: "liste", valeur: voulu,
    options: fils.map((f) => ({ valeur: f.cle, libelle: `${f.cable && f.numero ? f.numero + dp() : ""}${f.de} → ${f.vers}`
      + (f.trace?.dessine ? ` (${t("trace_dessine")})` : "") })) }] });
  if (v === null || etat.outil !== "trace" || etat.page !== pg.id) { quitter(); return; }
  const f = fils.find((x) => x.cle === v.fil);
  etat.trace2dFil = f.cle;
  const tr = f.trace?.dessine ? f.trace : null;
  etat.trace2d = { page: pg.id, origine: vue.origine, scene: s, f, de: f.bouts[0], vers: f.bouts[1], survol: null, prise: null, actif: null, z: null,
                   alignement: null, arete: null, bouts: { depart: tr?.aligne_depart ?? null, arrivee: tr?.aligne_arrivee ?? null },
                   pts: (tr?.points || []).map((p, i) => ({ p: [...p], porteur: tr.porteurs?.[i] ?? null, courbe: tr.courbes?.[i] ?? null })) };
  etat.trace2d.depart = JSON.stringify(etat.trace2d.pts.map((x) => x.p));  // points du dernier routage
  remplirProfondeurs2d();
  $("#trace2d").hidden = false;
  aide();
  dessinerTrace2d();
}

function finirTrace2d() {
  if (!etat.trace2d) return;
  etat.trace2d = null;
  svg()?.querySelector("g.trace2d")?.remove();
  $("#trace2d").hidden = true;
  afficherTracesPage();
}

/** Retire le point choisi, sinon le dernier ; faux s'il n'y en avait aucun. */
function retirerPoint2d() {
  const d = etat.trace2d;
  if (!d || !d.pts.length) return false;
  d.pts.splice(d.actif ?? d.pts.length - 1, 1);
  d.actif = null;
  dessinerTrace2d();
  return true;
}

function rangRegle2d() { const d = etat.trace2d; return d ? d.actif ?? (d.pts.length ? d.pts.length - 1 : null) : null; }

function courber2d(sens) {
  const i = rangRegle2d();
  if (i === null) return;
  const x = etat.trace2d.pts[i], c = bornerCourbe((x.courbe?.tension || (x.courbe?.aligne ? 1 : 0)) + sens * PAS_TENSION, x.courbe?.angle || 0);
  x.courbe = c.tension > 0 ? { ...c, ...(x.courbe?.aligne ? { aligne: x.courbe.aligne } : {}) } : null;  // coin vif : sans alignement
  etat.trace2d.actif = i;
  dessinerTrace2d();
}

function tournerTangente2d(sens) {
  const i = rangRegle2d();
  if (i === null) return;
  const x = etat.trace2d.pts[i];
  x.courbe = bornerCourbe(x.courbe?.tension || 1, (x.courbe?.angle || 0) + sens * PAS_ANGLE);
  etat.trace2d.actif = i;
  dessinerTrace2d();
}

function pointSous2d(ev) {
  let rang = null, min = 9;
  etat.trace2d.pts.forEach((x, i) => { const e = ecart2d(x.p, ev); if (e < min) { min = e; rang = i; } });
  return rang;
}

/** Rang où insérer un point : le segment (entre nœuds) le plus proche de la souris, à l'écran. */
function segmentSous2d(ev) {
  const { noeuds } = noeuds2d(false);
  let rang = etat.trace2d.pts.length, min = Infinity;
  for (let i = 1; i < noeuds.length; i++) {
    const a = ecran2d(noeuds[i - 1]), b = ecran2d(noeuds[i]);
    const dx = b.x - a.x, dy = b.y - a.y, n = dx * dx + dy * dy;
    const k = n ? Math.max(0, Math.min(1, ((ev.clientX - a.x) * dx + (ev.clientY - a.y) * dy) / n)) : 0;
    const e = Math.hypot(a.x + k * dx - ev.clientX, a.y + k * dy - ev.clientY);
    if (e < min) { min = e; rang = i - 1; }
  }
  return rang;
}

/** Clic sur la page en mode tracé : prendre un point (glisser), insérer (Ctrl), valider (raccordement d'arrivée),
 * sinon ajouter un point à la fin. */
function appuiTrace2d(ev) {
  const d = etat.trace2d;
  if (!d) return;
  ev.preventDefault();
  if (d.alignement !== null) {  // alignement tangentiel : l'arête cliquée, ou un raccordement (son bout)
    const i = d.alignement;
    const bout = [["depart", d.de], ["arrivee", d.vers]].find(([, p]) => ecart2d(p, ev) <= SEUIL_2D)?.[0];
    if (bout) { d.alignement = bout; d.arete = null; dessinerTrace2d(); return; }
    const a = arete2d(ev);
    if (!a) { messageAlignement(null); return; }
    if (i === "depart" || i === "arrivee") {
      d.bouts[i] = orienter2d(a.dir, i, ev.shiftKey);
      d.alignement = null;
      d.arete = null;
      dessinerTrace2d();
      messageAlignement({ bout: i, nom: a.nom });
      return;
    }
    const x = d.pts[i];
    x.courbe = { tension: x.courbe?.tension || 1, angle: 0, aligne: orienter2d(a.dir, i, ev.shiftKey) };
    d.alignement = null;
    d.arete = null;
    dessinerTrace2d();
    messageAlignement({ point: i, nom: a.nom });
    return;
  }
  if (ev.ctrlKey || ev.metaKey) {
    const avant = segmentSous2d(ev);
    const x = accrocher2d(ev, avant);
    if (x.type !== "raccordement") { d.pts.splice(avant, 0, { p: x.p, porteur: x.porteur, courbe: null }); d.actif = avant; }
    d.survol = null;
    dessinerTrace2d();
    return;
  }
  const rang = pointSous2d(ev);
  if (rang !== null) {  // un point pris : glissé, ou choisi s'il ne bouge pas
    d.prise = rang;
    d.actif = rang;
    const x0 = ev.clientX, y0 = ev.clientY;
    let bouge = false;
    const bouger = (e) => {
      if (!bouge && Math.hypot(e.clientX - x0, e.clientY - y0) < 3) return;
      bouge = true;
      const x = accrocher2d(e, rang);
      if (x.type !== "raccordement") d.pts[rang] = { ...d.pts[rang], p: x.p, porteur: x.porteur };
      dessinerTrace2d();
    };
    const fin = () => {
      window.removeEventListener("pointermove", bouger);
      window.removeEventListener("pointerup", fin);
      d.prise = null;
      dessinerTrace2d();
    };
    window.addEventListener("pointermove", bouger);
    window.addEventListener("pointerup", fin);
    dessinerTrace2d();
    return;
  }
  const x = accrocher2d(ev);
  if (x.type === "raccordement" && Math.hypot(...x.p.map((v, i) => v - d.vers[i])) < 0.5) {
    validerTrace2d().catch((e) => message(e.message, true));
    return;
  }
  if (x.type === "raccordement") return;  // un autre raccordement : pas un point de passage
  d.pts.push({ p: x.p, porteur: x.porteur, courbe: null });
  d.actif = null;
  d.survol = null;
  dessinerTrace2d();
}

let survol2dDemande = false;
function survolTrace2d(ev) {
  const d = etat.trace2d;
  if (!d || d.prise !== null || survol2dDemande || !svg()?.querySelector("g.impl")) return;
  survol2dDemande = true;
  requestAnimationFrame(() => {
    survol2dDemande = false;
    if (!etat.trace2d) return;
    if (etat.trace2d.alignement !== null) etat.trace2d.arete = arete2d(ev);
    else etat.trace2d.survol = accrocher2d(ev);
    dessinerTrace2d();
  });
}

async function validerTrace2d() {
  const d = etat.trace2d;
  if (!d) return;
  const cle = d.f.cable ? `cable:${d.f.cle}` : d.f.cle;
  const e = etatTrace2d(), points = pointsDessin(e);
  const r = await ecrire(`/pages/${d.page}/routage/traces`, "PUT", { cle, points, router: true, ...boutsDessin(e) });
  if (!r) { dessinerTrace2d(); return; }  // refusé : le dessin reste ouvert
  choisirOutil("selection");
  afficherRoutage(r);
  if (etat.vue3d) await chargerVue3d(true);
  messageDessin(r, d.f, points.length > 0);
}

async function effacerTrace2d() {
  const d = etat.trace2d;
  if (!d) return;
  choisirOutil("selection");
  if (!d.f.trace) return;
  const cle = d.f.cable ? `cable:${d.f.cle}` : d.f.cle;
  const r = await ecrire(`/pages/${d.page}/routage/traces?cle=${encodeURIComponent(cle)}&router=true`, "DELETE");
  if (!r) return;
  afficherRoutage(r);
  if (etat.vue3d) await chargerVue3d(true);
  messageDessin(r, d.f, false);
}

// --- tracés dessinés affichés sur la page d'implantation (hors de l'outil) ------------------------------------------
// Bouton « Tracés dessinés » : les fils et câbles du lieu dont le tracé est dessiné sont montrés sur la vue de face
// (la courbe routée ; en tirets rouges, par ses points, un tracé impossible), comme la visionneuse 3D les montre ; un
// clic sur un tracé l'ouvre dans l'outil « Dessiner le tracé ». Affichage de l'éditeur seulement : EPLAN montre les
// connexions routées dans l'espace de montage 3D, pas sur les vues 2D imprimées (le SVG et le PDF de la page restent
// sans tracé).

let generationTracesPage = 0;

async function afficherTracesPage(annoncer = false) {
  const gen = ++generationTracesPage;
  svg()?.querySelector("g.traces-page")?.remove();
  const pg = pageCourante();
  if (!etat.tracesPage || pg?.type !== "implantation" || etat.trace2d) return;
  let s;
  try { s = await api(`/pages/${pg.id}/3d`); } catch { return; }  // (lieu sans objet : rien à montrer)
  const g = svg()?.querySelector("g.impl");
  const vue = (s.pages || []).find((x) => String(x.id) === String(pg.id));
  if (gen !== generationTracesPage || !g || !vue?.origine || etat.trace2d || String(etat.page) !== String(pg.id)) return;
  svg().querySelector("g.traces-page")?.remove();
  const [ox, oy] = vue.origine, e = echellePage() || 1;
  const page = (p) => `${+(p[0] + ox).toFixed(2)},${+(oy - p[1]).toFixed(2)}`;
  const gr = document.createElementNS(NS, "g");
  gr.setAttribute("class", "traces-page");
  const perime = s.routage?.etat === "perime";  // routage périmé : le tracé montré est celui du dernier routage, pâli
  const routes = (s.fils || []).filter((f) => f.trace?.dessine && f.points?.length > 1).map((f) => ({ f, pts: f.points, ok: true }));
  const impossibles = (s.routage?.non_routes || []).filter((f) => f.trace?.dessine && f.bouts)
    .map((f) => ({ f, pts: [f.bouts[0], ...(f.trace.points || []), f.bouts[1]], ok: false }));
  for (const { f, pts, ok } of [...routes, ...impossibles]) {
    const a = document.createElementNS(NS, "g");
    a.setAttribute("class", "trace-page");
    a.dataset.cle = f.cle;
    const titre = document.createElementNS(NS, "title");
    titre.textContent = ok ? t("traces_page_survol", { f: `${f.de} → ${f.vers}`, mm: nombreSaisi(f.longueur) })
      : `${f.de} → ${f.vers} · ${t("statut_trace_impossible")}${f.raison ? " · " + t(`raison_${f.raison}`, { m: f.manque || "" }) : ""}`;
    if (perime) titre.textContent += ` · ${t("routage_perime")}`;  // tracé du dernier routage : un porteur a pu bouger
    a.append(titre);
    for (const [couleur, largeur, opacite] of [["transparent", 3 * e, 1], [ok ? "#e8590c" : "#d0302a", 0.5 * e, perime ? 0.4 : 0.85]]) {
      const l = document.createElementNS(NS, "polyline");
      for (const [k, v] of [["points", pts.map(page).join(" ")], ["fill", "none"], ["stroke", couleur], ["stroke-width", largeur],
                            ["stroke-opacity", opacite], ["stroke-linejoin", "round"]]) l.setAttribute(k, v);
      if (!ok && couleur !== "transparent") l.setAttribute("stroke-dasharray", `${2 * e} ${1.2 * e}`);
      l.setAttribute("pointer-events", couleur === "transparent" ? "stroke" : "none");
      a.append(l);
    }
    a.addEventListener("pointerdown", (ev) => {
      if (ev.button !== 0 || ev.altKey || etat.outil !== "selection") return;
      ev.stopPropagation();
      ev.preventDefault();
      if (!ecriturePage()) { message(titre.textContent); return; }
      etat.trace2dDirect = f.cle;
      choisirOutil("trace");
    });
    gr.append(a);
  }
  g.append(gr);
  if (annoncer && !routes.length && !impossibles.length) message(() => t("traces_page_aucun"));
}

function fermerVue3d() {
  if (!etat.vue3d) return;
  finirDessin3d();
  etat.vue3d.visionneuse.detruire();
  etat.vue3d = null;
  $("#vue-3d").hidden = true;
  afficherImplantation();
}

/** Surligne un élément (id) ou une fonction placée (`fonction:rang`) en 3D et dans le navigateur d'implantation. */
function choisir3d(cle) {
  const v = etat.vue3d;
  if (!v) return;
  const e = v.scene?.elements.find((x) => x.id === cle);  // un placement d'appareil : la fonction placée
  if (e?.cle) cle = e.cle;
  v.choisi = v.visionneuse.selectionner(cle) ? cle : null;
  marquerNavigateur3d();
}

function marquerNavigateur3d() {
  const cle = etat.vue3d?.choisi ?? null;
  let vu = null;
  for (const el of document.querySelectorAll("#im-appareils .fn[data-cle], #im-objets li[data-id]")) {
    const oui = cle !== null && (el.dataset.cle === cle || el.dataset.id === cle);
    el.classList.toggle("choisie3d", oui);
    if (oui && !vu) vu = el;
  }
  vu?.scrollIntoView({ block: "nearest" });
}

/** Objet cliqué en 3D : surligné dans le navigateur ; placé sur la page affichée, il y est aussi sélectionné. */
function selection3d(e) {
  const v = etat.vue3d;
  v.choisi = e ? e.cle || e.id : null;
  marquerNavigateur3d();
  if (e && e.page === etat.page) {
    const type = ["appareil", "borne", "appareil_porte"].includes(e.type) ? "implantation"
      : e.type === "accessoire" ? "accessoire_implantation" : "objet_implantation";
    etat.selection = { type, id: e.id };
    marquerSelection();
  }
  if (e) message(`${e.nom}${e.article ? ` · ${e.article}` : ""} · ${e.largeur} × ${e.hauteur} × ${e.profondeur} mm`
    + (e.nom_page && e.page !== etat.page ? ` · ${e.nom_page}` : ""));
}

async function reglerImplantation(corps) {
  if (etat.page) await ecrire(`/pages/${etat.page}/implantation`, "PATCH", corps);
}

async function numeroterLiaisons() {
  if (!etat.projet) return;
  const mode = await choisirMode(t("numeroter_liaisons"), [{ valeur: "manquants", libelle: t("mode_liaisons_manquants") },
                                                            { valeur: "tout", libelle: t("mode_liaisons_tout") }], "manquants");
  if (!mode) return;
  const r = await ecrire(`/projets/${etat.projet}/numeroter-liaisons`, "POST", { mode });
  if (r) message(() => t("liaisons_numerotees", { n: r.poses.length })
    + (r.bornes?.length ? " · " + t("bornes_ecrasees", { l: r.bornes.map((b) => `${b.avant} → ${b.apres}`).join(", ") }) : "")
    + (r.interruptions?.length ? " · " + t("interruptions_ecrasees", { l: r.interruptions.map((b) => `${b.avant} → ${b.apres}`).join(", ") }) : ""));
}

// --- numérotation des repères (« Betriebsmittel nummerieren ») : aperçu, puis application ------------

// Numérotation d'une sélection (comme EPLAN) : depuis le navigateur d'appareils, les appareils choisis ; depuis la
// barre, les pages données (vide : tout le projet).
async function numeroterReperes(appareils) {
  if (!etat.projet) return;
  if (!etat.ecriture) { message(() => t("lecture_refusee"), true); return; }
  const corps = {};
  const v = await saisir({ titre: t("numeroter_reperes"), ok: t("apercu"), champs: [
    ...(Array.isArray(appareils) ? [] : [{ nom: "pages", libelle: t("pages_numerotation"), aide: t("pages_numerotation_aide") }]),
    { nom: "mode", libelle: t("mode_numerotation"), type: "liste", valeur: "manquants",
      options: [{ valeur: "manquants", libelle: t("mode_reperes_manquants") }, { valeur: "tout", libelle: t("mode_reperes_tout") }] }] });
  if (v === null) return;
  if (Array.isArray(appareils)) corps.appareils = appareils;
  else if (v.pages) corps.pages = v.pages.split(",").map((x) => x.trim()).filter(Boolean);
  corps.mode = v.mode;
  let apercu;
  try {
    apercu = await api(`/projets/${etat.projet}/numeroter-reperes`, { method: "POST", body: { ...corps, simuler: true } });
  } catch (e) { message(e.message, true); return; }
  if (!apercu.changements.length) { message(() => t("aucun_repere", { c: apercu.conserves.length })); return; }
  const lignes = apercu.changements.slice(0, 30).map((c) => `${c.avant} → ${c.apres}${c.page ? "   " + c.page : ""}`);
  if (apercu.changements.length > lignes.length) lignes.push("…");
  const choisis = apercu.pages || apercu.appareils;
  const entete = choisis ? t("apercu_reperes_selection", { s: choisis.join(", ") }) : "";
  if (!(await confirmer(entete + t("apercu_reperes", { n: apercu.changements.length, c: apercu.conserves.length, liste: lignes.join("\n") }),
                        t("appliquer")))) return;
  const r = await ecrire(`/projets/${etat.projet}/numeroter-reperes`, "POST", corps);
  if (r) message(() => t("reperes_numerotes", { n: r.changements.length }));
}

// --- édition en masse des propriétés (navigateurs d'appareils et de câbles), comme EPLAN ----------------------
// Plusieurs lignes choisies, une fenêtre, comme EPLAN : chaque champ montre la valeur commune des lignes, ou
// « <<Différentes valeurs>> » quand elles en ont plusieurs ; seuls les champs changés (cochés d'eux-mêmes à la saisie)
// s'écrivent sur toutes. Le serveur écrit tout ou rien (`PATCH /projets/{id}/appareils`).

const CHAMPS_MASSE = { libelle: "#em-libelle", structure: "#em-structure", longueur: "#em-longueur", article: "#em-article" };

// Valeur commune des appareils choisis : { valeur } si toutes égales, { differentes: true } sinon.
function valeurCommune(choisis, val) {
  const v = [...new Set(choisis.map((a) => val(a) ?? ""))];
  return v.length === 1 ? { valeur: String(v[0]) } : { differentes: true };
}

// Champ de la fenêtre d'édition en masse : la valeur commune, ou vide avec « <<Différentes valeurs>> » en indication.
function montrerCommune(champ, commune) {
  if (champ.dataset.indication === undefined) champ.dataset.indication = champ.placeholder || "";
  champ.value = commune.differentes ? "" : commune.valeur;
  champ.placeholder = commune.differentes ? t("em_differentes") : champ.dataset.indication;
  champ.classList.toggle("differentes", !!commune.differentes);
}

function ouvrirEditionMasse(ids, cables) {
  if (!ids.length) return;
  const choisis = etat.schema.appareils.filter((a) => ids.includes(a.id));
  etat.edition = { ids, cables, choisis };
  $("#em-titre").textContent = t("em_titre", { n: ids.length });
  montrerCommune($("#em-libelle"), valeurCommune(choisis, (a) => a.libelle));
  montrerCommune($("#em-structure"), valeurCommune(choisis, (a) => a.structure));
  montrerCommune($("#em-longueur"), cables ? valeurCommune(choisis, (a) => a.proprietes?.longueur) : { valeur: "" });
  montrerCommune($("#em-article"), valeurCommune(choisis, (a) => a.article));
  $("#em-prop-nom").value = "";
  montrerCommune($("#em-prop-valeur"), { valeur: "" });
  options($("#em-proprietes"), [...new Set(etat.schema.appareils.flatMap((a) => Object.keys(a.proprietes || {})))].sort(),
          (k) => k, (k) => k);
  for (const c of $("#edition-masse").querySelectorAll("input[data-champ]")) c.checked = false;
  for (const l of $("#edition-masse").querySelectorAll(".em-cable")) l.hidden = !cables;
  $("#edition-masse").showModal();
  reserver($("#edition-masse"), ids).then(() => { $("#em-appliquer").disabled = !ecritureSur($("#edition-masse")); });
}

// Propriété libre choisie : sa valeur commune, ou « <<Différentes valeurs>> ».
function montrerProprieteMasse() {
  const nom = $("#em-prop-nom").value.trim();
  if (!etat.edition) return;
  montrerCommune($("#em-prop-valeur"), nom ? valeurCommune(etat.edition.choisis, (a) => a.proprietes?.[nom]) : { valeur: "" });
}

async function appliquerEditionMasse(ev) {
  ev.preventDefault();
  const coche = (champ) => $(`#edition-masse input[data-champ="${champ}"]`).checked;
  const valeurs = {};
  for (const [champ, sel] of Object.entries(CHAMPS_MASSE)) {
    if (coche(champ) && (etat.edition.cables || champ !== "longueur")) valeurs[champ] = $(sel).value.trim();
  }
  if (coche("propriete")) {
    const nom = $("#em-prop-nom").value.trim();
    if (!nom) { message(() => t("em_nom_propriete"), true); return; }
    valeurs.proprietes = { [nom]: $("#em-prop-valeur").value.trim() };
  }
  if (!Object.keys(valeurs).length) { message(() => t("em_rien"), true); return; }
  const r = await ecrire(`/projets/${etat.projet}/appareils`, "PATCH", { appareils: etat.edition.ids, valeurs });
  if (!r) return;
  $("#edition-masse").close();
  message(() => [t("modifies_n", { n: r.modifies.length }), ...(r.articles || []).map(texteRapportArticle)].join(" — "));
}

// Rapport d'un changement d'article, comme EPLAN : conducteurs (et fiches d'un câble confectionné) repris, réaffectés,
// créés, retirés, gardés hors article ; points d'une carte d'automate ; article d'un autre appareil.
function texteRapportArticle(a) {
  if (a.cable) {
    return t("article_cable_rapport", { c: a.cable, r: ["repris", "renommes", "crees", "retires", "hors_article", "fiches_reprises",
                                                         "fiches_creees", "fiches_retirees", "fiches_detachees"]
      .filter((k) => a[k]?.length).map((k) => `${t(k)} ${a[k].join(", ")}`).join(" · ") });
  }
  if (a.carte) {
    return t("article_cable_rapport", { c: a.carte, r: [["repris", "repris"], ["crees", "manquants"], ["hors_article", "en_trop"]]
      .filter(([, k]) => a[k]?.length).map(([l, k]) => `${t(l)} ${a[k].map((x) => x.point).join(", ")}`).join(" · ") });
  }
  return t("article_cable_rapport", { c: a.appareil, r: `${a.avant || "—"} → ${a.apres}` });
}

// --- glisser-déposer depuis les navigateurs, comme EPLAN ----------------------------------------------------
// Une fonction non placée (navigateur d'appareils) se dépose sur une page de schéma : son symbole, ou une boîte noire
// si elle n'en a pas pour ce type de page ; une ligne d'appareil y dépose sa première fonction non placée. Sur une
// page d'implantation, l'appareil ou la fonction se pose aux dimensions de son article, centré sous le pointeur.

function glisserSurPage(ev) {
  if (!etat.page || !ecriturePage() || !ev.dataTransfer.types.includes(MIME_GLISSER)) return;
  ev.preventDefault();
  ev.dataTransfer.dropEffect = "copy";
}

async function deposerSurPage(ev) {
  if (!etat.page || !ev.dataTransfer.types.includes(MIME_GLISSER)) return;
  ev.preventDefault();
  let charge;
  try { charge = JSON.parse(ev.dataTransfer.getData(MIME_GLISSER)); } catch { return; }
  const p = `/pages/${etat.page}`;
  if (charge.genre === "insertion") {  // centre d'insertion : symbole ou article posé là, macro armée
    const e = elementsCentre().find((x) => x.cle === charge.cle);
    if (!e) return;
    await lancerInsertion(e);
    if (e.genre !== "macros" && etat.fonction?.nouveau) {
      const [x, y] = coordonnees(ev);
      await poserNouveau(x, y);
    }
    return;
  }
  if (pageCourante()?.type === "implantation") {
    const fonctions = etat.implantation?.appareils.flatMap((a) => a.fonctions) || [];
    const f = charge.genre === "implantation" ? charge
      : fonctions.find((x) => x.id === charge.id) || nonPlaceesSchema(charge).map((x) => fonctions.find((y) => y.id === x.id)).find(Boolean);
    if (!f?.largeur) { message(() => t("sans_dimensions"), true); return; }
    await implanter(f.genre === "implantation" ? f.cle : "fonction", f.id, f.largeur, f.hauteur, ev, f.rang ?? null);
    return;
  }
  const f = charge.genre === "fonction" ? fonctionDuSchema(charge.id) : nonPlaceesSchema(charge)[0];
  if (!f) return;
  const [x, y] = coordonnees(ev);
  const ap = etat.schema.appareils.find((a) => a.fonctions.includes(f));
  let r;
  if (symbolesPage(f).length) {
    r = await ecrire(`${p}/placements`, "POST", { fonction: f.id, x, y, variante: "A" });
    if (r) etat.selection = { type: "placement", id: r.id };
  } else {
    const corps = { fonction: f.id, x, y, cote: "haut" };
    if (demanderPointsLibres(f)) {
      const v = await demanderDesignations();
      if (v === null) return;
      corps.designations = v;
    }
    r = await ecrire(`${p}/boites_noires`, "POST", corps);
    if (r) etat.selection = { type: "boite_noire", id: r.id };
  }
  if (r) { marquerSelection(); message(`${ap?.repere ?? ""} ${nomFonction(f)}`); }
}

// Points libres demandés pour une boîte noire sans points : pas sur une vue d'ensemble (points de toutes les
// fonctions de l'appareil) ni pour une boîte d'automate (points de connexion automate de la carte).
function demanderPointsLibres(f) {
  return !(f.points || []).length && f.type !== "boite_automate" && pageCourante()?.type !== "vue_ensemble";
}

function fonctionDuSchema(id) {
  for (const ap of etat.schema?.appareils || []) for (const f of ap.fonctions) if (f.id === id) return f;
  return null;
}
function nonPlaceesSchema(charge) {
  const ap = etat.schema?.appareils.find((a) => a.id === charge.id);
  return ap ? nonPlacees(ap) : [];
}

// --- câbles : outil W et panneau du câble (conducteurs, affectation) ----------------------------------

function repereCable() { return etat.schema?.appareils.find((a) => a.id === etat.cable)?.repere ?? ""; }

async function armerCable(ap) {
  etat.cable = ap.id;
  choisirOutil("cable");
  await reserver($("#cable"), [ap.id]);
  await afficherCable();
}

async function ouvrirCable(id) {
  etat.cable = id;
  await reserver($("#cable"), [id]);
  await afficherCable();
}

async function afficherCable() {
  const panneau = $("#cable");
  if (!etat.cable || !etat.schema?.appareils.some((a) => a.id === etat.cable)) {
    panneau.hidden = true;
    etat.cable = null;
    rendreReserve(panneau);
    return;
  }
  const ecriture = ecritureSur(panneau);
  let c;
  try { c = await api(`/appareils/${etat.cable}/cable`); } catch (e) { message(e.message, true); panneau.hidden = true; return; }
  panneau.hidden = false;
  $("#cable-titre").textContent = c.repere;
  $("#cable-info").textContent = [c.type, c.longueur ? `${c.longueur} m` : null, c.confectionne ? t("confectionne") : null,
                                  c.source.length || c.cible.length ? `${c.source.join(", ") || "?"} → ${c.cible.join(", ") || "?"}` : null,
                                  c.pe_multiples ? t("pe_multiples") : null,
                                  c.appareils_raccordes ? t("raccordes_info") : null,
                                  c.entree ? t("entree_info", { e: c.entree }) : null,
                                  c.longueur_exterieure ? t("exterieure_info", { l: c.longueur_exterieure }) : null,
                                  c.section_alternative ? t("section_alternative_info", { s: c.section_alternative.texte }) : null,
                                  c.automatique ? t("cable_automatique_info") : null]
    .filter(Boolean).join(" · ");
  etat.cableDonnees = c;
  etat.cableBlindages = c.conducteurs.filter((x) => x.type === "blindage").map((x) => x.designation);
  // Ordre d'affectation automatique (comme EPLAN : l'appareil source ; le sens du trait ; l'ordre des broches de la fiche).
  const ordre = $("#cable-ordre");
  options(ordre, ["source", "trait", "broches"], (o) => o, (o) => t(`ordre_${o}`));
  ordre.value = c.ordre_affectation;
  ordre.disabled = !ecriture;
  ordre.onchange = () => ecrire(`/appareils/${etat.cable}/cable`, "PATCH", { ordre: ordre.value });
  $("#cable-blindage").hidden = !c.conducteurs.some((x) => x.type === "blindage");
  // Câble confectionné : ses fiches (clic : la fiche).
  const fiches = $("#cable-fiches");
  fiches.innerHTML = "";
  for (const f of c.fiches) {
    const li = document.createElement("li");
    li.textContent = `${f.nom}${dp()}${f.repere}${f.article ? " (" + f.article + ")" : ""}`
      + (f.enfichee.length ? ` · ${t("enfichee", { r: f.enfichee.join(" = ") })}` : "");
    li.onclick = () => ouvrirFiche(f.id);
    fiches.append(li);
  }
  const ul = $("#cable-conducteurs");
  ul.innerHTML = "";
  const libres = c.conducteurs.filter((x) => !x.affecte && x.type === "conducteur");
  for (const x of c.conducteurs) {
    const li = document.createElement("li");
    li.innerHTML = `<span class="cond"></span><span class="role"></span><span class="lien"></span>`;
    li.firstChild.textContent = x.designation;
    li.firstChild.title = [x.type, x.section ? `${x.section} mm²` : null, x.section_alternative?.texte ?? null, x.debut || x.fin ? `${t("brochage")} ${[x.debut, x.fin].filter(Boolean).join(" → ")}` : null,
                           x.paire ? t("paire_conducteur", { p: x.paire }) : null, x.blinde_par ? t("sous_blindage", { b: x.blinde_par }) : null,
                           x.type === "blindage" ? t(x.exterieur ? "blindage_exterieur" : "blindage_de_paire") : null]
      .filter(Boolean).join(" · ");
    li.children[1].textContent = [x.role, x.paire ? `P${x.paire}` : null, x.blinde_par ? `⌒${x.blinde_par}` : null].filter(Boolean).join(" ");
    li.children[1].title = x.role ? t("role_conducteur", { r: x.role }) : "";
    const lien = li.lastChild;
    if (x.connexion) lien.textContent = `${x.connexion.de} → ${x.connexion.vers}${x.dessine ? " (" + t("point_blindage") + ")" : ""}`;
    else if (x.orpheline) { lien.textContent = t("orpheline", { t: x.texte }); lien.className = "orpheline"; }
    else { lien.textContent = t("libre"); lien.className = "libre"; }
    if (x.affecte && !x.dessine && ecriture) li.append(bouton("✕", () => ecrire(`/conducteurs/${x.id}/affectation`, "DELETE"), t("desaffecter")));
    // Échange des connexions de deux conducteurs, comme les flèches et l'échange de « Kabel bearbeiten » d'EPLAN.
    const partenaires = c.conducteurs.filter((y) => y.id !== x.id && !y.dessine && (x.affecte || y.affecte));
    if (ecriture && !x.dessine && partenaires.length) {
      const avec = document.createElement("select");
      options(avec, [{ id: "", designation: "⇄" }, ...partenaires], (y) => y.id, (y) => y.designation);
      avec.title = t("echanger_conducteur");
      avec.onchange = async () => {
        if (!avec.value) return;
        const y = partenaires.find((p) => p.id === avec.value);
        if (await ecrire(`/conducteurs/${x.id}/echanger`, "POST", { avec: avec.value })) {
          message(() => t("conducteurs_echanges", { a: x.designation, b: y?.designation ?? "" }));
        }
      };
      li.append(avec);
    }
    ul.append(li);
  }
  // Blindages dessinés : bout du point de blindage et direction de sa liaison.
  for (const b of c.blindages) {
    const li = document.createElement("li");
    li.innerHTML = `<span class="cond"></span><span class="lien"></span>`;
    li.firstChild.textContent = b.conducteur;
    li.lastChild.textContent = `${t("blindage")} ${b.nom_page}`;
    li.lastChild.onclick = () => choisirPage(b.page);
    if (ecriture) {
      const raccord = document.createElement("select");
      options(raccord, ["fin", "debut", ""], (r) => r, (r) => t(r ? `raccord_${r}` : "raccord_aucun"));
      raccord.value = b.raccord || "";
      raccord.title = t("point_blindage");
      raccord.onchange = () => ecrire(`/blindages/${b.id}`, "PATCH", { raccord: raccord.value || null });
      const sens = document.createElement("select");
      options(sens, DIRECTIONS, (d) => d, (d) => t(d));
      sens.value = b.direction;
      sens.onchange = () => ecrire(`/blindages/${b.id}`, "PATCH", { direction: sens.value });
      // Réglages du blindage, comme EPLAN : représentation externe, appareils raccordés comme source et cible.
      const sh = c.conducteurs.find((x) => x.designation === b.conducteur && x.type === "blindage");
      const caseBlindage = (cle, libelle, aideTexte) => {
        const l = document.createElement("label");
        const e = document.createElement("input");
        e.type = "checkbox";
        e.checked = !!sh?.[cle];
        e.onchange = () => ecrire(`/blindages/${b.id}`, "PATCH", { [cle]: e.checked });
        l.title = aideTexte;
        l.append(e, ` ${libelle}`);
        return l;
      };
      li.append(raccord, sens, caseBlindage("externe", t("blindage_externe"), t("aide_blindage_externe")),
                caseBlindage("appareils_raccordes", "⇥", t("raccordes")));
    }
    ul.append(li);
  }
  // Connexions coupées sans conducteur : affectation à la main d'un conducteur libre.
  for (const k of c.coupees.filter((k) => !k.conducteur)) {
    const li = document.createElement("li");
    li.innerHTML = `<span class="cond">—</span><span class="libre"></span>`;
    li.lastChild.textContent = `${k.de} → ${k.vers} (${t("sans_conducteur")})`;
    if (ecriture && libres.length) {
      const choix = document.createElement("select");
      options(choix, [{ id: "", designation: t("affecter_a") }, ...libres], (x) => x.id, (x) => x.designation);
      choix.onchange = () => choix.value && ecrire(`/conducteurs/${choix.value}/affectation`, "POST", { a: k.a, b: k.b });
      li.append(choix);
    }
    ul.append(li);
  }
}

// Réglages du câble, comme EPLAN : plusieurs conducteurs PE admis ; câble vers le terrain : entrée dans l'armoire
// (objet d'implantation) et longueur hors de l'armoire.
async function reglerCable() {
  const c = etat.cableDonnees;
  if (!etat.cable || !c) return;
  const v = await saisir({ titre: `${t("reglages_cable")} ${c.repere}`, champs: [
    { nom: "pe", libelle: t("pe_multiples"), type: "case", valeur: !!c.pe_multiples },
    { nom: "raccordes", libelle: t("raccordes"), type: "case", valeur: !!c.appareils_raccordes },
    { nom: "entree", libelle: t("entree_armoire"), valeur: c.entree || "", aide: t("aide_entree") },
    { nom: "exterieure", libelle: t("longueur_exterieure"), type: "nombre", valeur: c.longueur_exterieure ?? "" },
    { nom: "section_alt", libelle: t("section_alternative"), valeur: c.section_alternative?.texte ?? "" },
    ...(c.automatique ? [{ nom: "automatique", libelle: t("cable_automatique"), type: "case", valeur: true }] : []),
    ...c.conducteurs.filter((x) => x.type === "conducteur").map((x) => ({ nom: `alt_${x.id}`, libelle: `${x.designation} — ${t("section_alternative")}`,
                                                                       valeur: x.section_alternative?.texte ?? "" }))] });
  if (v === null) return;
  // Réglages du câble et sections alternatives des conducteurs : un seul geste, une seule opération à annuler.
  await enOperation(null, async () => {
    const ok = await ecrire(`/appareils/${etat.cable}/cable`, "PATCH", {
      pe_multiples: v.pe, appareils_raccordes: v.raccordes, entree: v.entree || null,
      longueur_exterieure: v.exterieure ? v.exterieure.replace(",", ".") : null, section_alternative: v.section_alt || null,
      ...(c.automatique ? { automatique: !!v.automatique } : {}) });
    if (!ok) return;
    for (const x of c.conducteurs.filter((x) => x.type === "conducteur")) {
      const avant = x.section_alternative?.texte ?? "", apres = v[`alt_${x.id}`] ?? "";
      if (apres !== avant) await ecrire(`/conducteurs/${x.id}`, "PATCH", { section_alternative: apres || null });
    }
  }, true);
}

// « Artikel erzeugen » d'EPLAN : l'article de câble confectionné tiré du câble du schéma (fiches, brochage), en YAML,
// écrit dans la bibliothèque du profil (bibliotheque/catalogues/articles-crees.yaml) qui est rechargée.
async function creerArticleCable() {
  const c = etat.cableDonnees;
  if (!etat.cable || !c) return;
  const v = await saisir({ titre: `${t("creer_article")} ${c.repere}`, champs: [
    { nom: "reference", libelle: t("reference_article"), requis: true, valeur: `${(c.type || "CABLE").split(" ")[0]}-${c.longueur || ""}M` },
    { nom: "fabricant", libelle: t("fabricant_article"), valeur: (c.article || "").split(":")[0] }] });
  if (v === null) return;
  const q = new URLSearchParams({ reference: v.reference, ...(v.fabricant ? { fabricant: v.fabricant } : {}) });
  let r;
  try { r = await api(`/appareils/${etat.cable}/article_cable?${q}`); } catch (e) { message(e.message, true); return; }
  montrerYamlCree(t("article_cree", { c: r.cle, n: (r.article.fiches || []).length }), r.yaml, `${r.cle.replace(":", "_")}.yaml`,
                  `/appareils/${etat.cable}/article_cable`, { reference: v.reference, ...(v.fabricant ? { fabricant: v.fabricant } : {}) });
}

// Changement d'article du câble, comme « Kabel bearbeiten » d'EPLAN : le nouvel article, puis, pour chaque conducteur
// affecté, la position du nouvel article qui reçoit sa connexion (les flèches d'EPLAN ; par défaut la même désignation).
// Câble confectionné compris : ses fiches suivent l'article. Le serveur refuse tout en cas de conflit.
async function changerArticleCable() {
  const c = etat.cableDonnees;
  if (!etat.cable || !c) return;
  const choix = await saisir({ titre: `${t("changer_article")} ${c.repere}`, champs: [
    { nom: "article", libelle: t("article"), requis: true, articles: true, valeur: c.article || "" }] });
  if (choix === null || !choix.article) return;
  let simule;
  try {
    simule = await api(`/appareils/${etat.cable}/changer_article`, { method: "POST", body: { article: choix.article, simuler: true } });
  } catch (e) { message(e.message, true); return; }
  const positions = [...simule.repris, ...simule.crees];
  const affectes = c.conducteurs.filter((x) => x.affecte && !x.dessine);
  const v = await saisir({ titre: `${t("changer_article")} ${c.repere} → ${choix.article}`, texte: texteRapportArticle(simule),
    champs: affectes.map((x) => ({ nom: x.id, libelle: `${x.designation}${x.connexion ? ` (${x.connexion.de} → ${x.connexion.vers})` : ""}`,
      type: "liste", valeur: positions.includes(x.designation) ? x.designation : "",
      options: [{ valeur: "", libelle: t("position_hors_article") }, ...positions.map((p) => ({ valeur: p }))] })) });
  if (v === null) return;
  const correspondances = Object.fromEntries(affectes.filter((x) => v[x.id] && v[x.id] !== x.designation)
    .map((x) => [x.designation, v[x.id]]));
  const r = await ecrire(`/appareils/${etat.cable}/changer_article`, "POST", { article: choix.article, correspondances });
  if (r) message(() => texteRapportArticle(r));
}

// « Kabel automatisch erzeugen » d'EPLAN : génère, numérote et choisit l'article des câbles des connexions qui changent
// de lieu de montage (pages données, sinon tout le projet) ; trait posé et conducteurs affectés. Annulable d'un coup.
async function genererCables() {
  if (!etat.projet) return;
  const v = await saisir({ titre: t("generer_cables_titre"), champs: [
    { nom: "pages", libelle: t("generer_pages"), aide: t("generer_pages_aide") },
    { nom: "article", libelle: t("generer_article"), articles: true },
    { nom: "completer", libelle: t("generer_completer"), type: "case", valeur: false }] });
  if (v === null) return;
  const corps = { seulement_completer: !!v.completer };
  if (v.pages) corps.pages = v.pages.split(",").map((x) => x.trim()).filter(Boolean);
  if (v.article) corps.article = v.article;
  const r = await ecrire(`/projets/${etat.projet}/generer-cables`, "POST", corps);
  if (r) message(() => t("cables_generes", { c: r.crees.length, k: r.completes.length, l: r.laissees.length })
    + (r.laissees.length ? " · " + t("cables_laisses", { l: r.laissees.map((x) => `${x.connexion} (${x.raison})`).join(" ; ") }) : ""));
}

// « Automatisch erzeugte Kabel löschen » d'EPLAN : les câbles générés (marqués automatiques) sont retirés, traits compris.
async function supprimerCablesAuto() {
  if (!etat.projet) return;
  let cables;
  try { cables = (await api(`/projets/${etat.projet}/cables`)).filter((c) => c.automatique); } catch (e) { message(e.message, true); return; }
  if (!cables.length) { message(() => t("aucun_cable_auto")); return; }
  if (!(await confirmer(t("supprimer_cables_auto_texte", { n: cables.length, l: cables.map((c) => c.repere).join(", ") }), t("supprimer")))) return;
  const r = await ecrire(`/projets/${etat.projet}/supprimer-cables-automatiques`, "POST", {});
  if (r) message(() => t("cables_auto_supprimes", { n: r.supprimes.length }));
}

async function affecterCable() {
  if (!etat.cable) return;
  const mode = await choisirMode(t("affecter"), [{ valeur: "manquants", libelle: t("mode_affecter_manquants") },
                                                { valeur: "tout", libelle: t("mode_affecter_tout") }], "manquants");
  if (!mode) return;
  const r = await ecrire(`/appareils/${etat.cable}/affecter`, "POST", { mode });
  if (r) message(() => t("conducteurs_affectes", { n: r.affectations.length }));
}

// --- macros : variante de représentation, jeu de valeurs, valeurs des variables -----------------------

async function chargerMacros() {
  try { etat.macros = etat.profil ? await api(`/profils/${etat.profil}/macros`) : []; } catch { etat.macros = []; }
  remplirMacros();
  chargerCentreInsertion().catch(() => {});
}

/** Liste des macros (nom et type dans la langue de l'interface), variantes et jeux ; refaite au changement de langue,
 *  les choix gardés. */
function remplirMacros() {
  const choix = $("#ma-macro");
  const [macro, variante, jeu] = [choix.value, $("#ma-variante").value, $("#ma-jeu").value];
  options(choix, etat.macros || [], (m) => m.code, (m) => `${texteLangue(m.nom) || m.code} (${t(m.type === "page" ? "macro_page" : "macro_fenetre")})`);
  if (!etat.macros?.length) choix.innerHTML = `<option value="">${t("aucune_macro")}</option>`;
  else if (etat.macros.some((m) => m.code === macro)) choix.value = macro;
  choisirMacro();
  if (choix.value === macro) {
    if ([...$("#ma-variante").options].some((o) => o.value === variante)) $("#ma-variante").value = variante;
    if ([...$("#ma-jeu").options].some((o) => o.value === jeu)) $("#ma-jeu").value = jeu;
  }
}

function macroChoisie() { return etat.macros.find((m) => m.code === $("#ma-macro").value); }

function choisirMacro() {
  const m = macroChoisie();
  options($("#ma-variante"), m?.variantes || [], (v) => v.code, (v) => `${v.code}${texteLangue(v.nom) ? " — " + texteLangue(v.nom) : ""}`
    + (v.representation ? ` (${t(`type_page_${v.representation}`)})` : ""));
  options($("#ma-jeu"), [{ nom: "" }, ...(m?.jeux || [])], (j) => j.nom, (j) => j.nom || t("sans_jeu"));
}

async function preparerMacro() {
  // Valeurs : jeu choisi, puis défaut ; les variables sans valeur sont demandées, toutes dans une fenêtre.
  const m = macroChoisie();
  if (!m) return null;
  const jeu = m.jeux.find((j) => j.nom === $("#ma-jeu").value);
  const manquantes = m.variables.filter((v) => jeu?.valeurs[v.nom] === undefined && v.defaut === null);
  let valeurs = {};
  if (manquantes.length) {
    valeurs = await saisir({ titre: `${t("macro")} ${m.code}`, champs: manquantes.map((v) => (
      { nom: v.nom, libelle: t("valeur_variable", { v: `{${v.nom}}`, d: texteLangue(v.description) || v.nom }) })) });
    if (valeurs === null) return null;
  }
  return { code: m.code, type: m.type, variante: $("#ma-variante").value || null, jeu: jeu?.nom || null, valeurs,
           rotation: +($("#ma-rotation").value || 0),  // macro tournée entière autour de son point d'insertion
           // Macro retournée entière (M pendant la pose) ; bord de macro posé avec elle (« insérer aussi le bord »).
           miroir: $("#ma-miroir").checked, bord: $("#ma-bord").checked,
           // Adresses automate de la macro reprises, ou laissées vides (option d'EPLAN à l'insertion).
           adresses: $("#ma-adresses").checked ? "reprendre" : "vider" };
}

async function insererMacro(chemin, corps) {
  const r = await ecrire(chemin, "POST", corps);
  if (!r) return;
  const renum = r.renumerotations.map((x) => `${x.avant} → ${x.apres}`).join(", ");
  message(() => t("macro_inseree", { m: nomMacro(r.macro), n: r.appareils.length }) + (renum ? ` · ${t("renumerote")}${dp()}${renum}` : "")
    + ((r.avertissements || []).length ? " · " + r.avertissements.join(" · ") : ""), (r.avertissements || []).length > 0);
  if (r.type === "page" && r.pages.length) await choisirPage(r.pages[0].id);
  // Autre représentation de la macro (son implantation, par exemple) : EPLAN la propose aussitôt.
  const autre = (r.autres_representations || [])[0];
  if (autre && r.insertion && await confirmer(t("autre_representation", { m: r.macro, v: autre.variante,
                                                                         r: t(`type_page_${autre.representation}`) }), t("inserer"))) {
    choisirOutil("macro");
    etat.macro = { code: r.macro, type: r.type, variante: autre.variante, jeu: null, valeurs: {}, adresses: "reprendre",
                   rotation: 0, liee: r.insertion };
    aide();
    message(() => t("aide_autre_representation", { r: t(`type_page_${autre.representation}`) }));
  }
}

// --- macros insérées : état (à jour, périmée) et mise à jour, comme « Makros aktualisieren » d'EPLAN ---

/** Nom d'une macro du profil dans la langue de l'interface, à défaut son code (comme EPLAN nomme une macro par sa
 *  description). */
function nomMacro(code) {
  return texteLangue(etat.macros?.find((m) => m.code === code)?.nom) || code;
}

function afficherInsertions() {
  const ul = $("#ma-insertions");
  ul.innerHTML = "";
  const liste = etat.schema.insertions || [];
  if (!liste.length) { ul.innerHTML = `<li>${t("aucune_insertion")}</li>`; return; }
  for (const i of liste) {
    const li = document.createElement("li");
    li.className = i.etat;
    const ou = i.page || i.structure || "";
    const a = document.createElement("a");
    // Nom de la macro, variante et jeu ; une insertion retournée (miroir) ou tournée le dit.
    const orientation = [i.miroir ? t("insertion_retournee") : "", i.rotation ? `${i.rotation}°` : ""].filter(Boolean).join(" ");
    a.textContent = `${nomMacro(i.macro)} ${i.variante}${i.jeu ? "/" + i.jeu : ""}${orientation ? " " + orientation : ""}`
      + `${ou ? " · " + ou : ""} · ${t(i.etat)}`;
    a.title = i.appareils.join(", ");
    if (i.page_id) a.onclick = () => choisirPage(i.page_id);
    li.append(a);
    li._contexte = () => ({ type: "insertion", objet: { type: "insertion", insertion: i,
                            entete: { titre: nomMacro(i.macro), sous: [i.variante, ou, t(i.etat)].filter(Boolean).join(" · "), mono: false } } });
    if (etat.ecriture) {
      if (i.etat === "perimee") {
        const g = document.createElement("button");
        g.textContent = "↻";
        g.title = t("mettre_a_jour");
        g.onclick = () => actualiserInsertion(i);
        li.append(g);
      }
      const x = document.createElement("button");
      x.textContent = "×";
      x.title = t("detacher");
      x.onclick = async () => (await confirmer(t("confirmer_detacher", { m: nomMacro(i.macro) }), t("detacher"))) && ecrire(`/insertions/${i.id}`, "DELETE");
      li.append(x);
    }
    ul.append(li);
  }
}

function messageActualisation(r) {
  message(() => t("macro_actualisee", { m: nomMacro(r.macro), n: r.conserves.length, r: r.refaits.length, a: r.ajoutes.length,
                                  s: r.supprimes.length })
    + ((r.affectations_perdues || []).length ? " · " + t("affectations_perdues", { l: r.affectations_perdues.join(", ") }) : "")
    + ((r.bords_reaffectes || []).length ? " · " + t("bords_reaffectes", { l: r.bords_reaffectes.join(", ") }) : "")
    + ((r.bords_perdus || []).length ? " · " + t("bords_perdus", { l: r.bords_perdus.join(", ") }) : "")
    + ((r.donnees_perdues || []).length ? " · " + t("donnees_perdues", { l: r.donnees_perdues.join(", ") }) : "")
    + ((r.pages_conservees || []).length ? " · " + t("pages_conservees", { l: r.pages_conservees.join(", ") }) : ""),
    (r.bords_perdus || []).length > 0 || (r.pages_conservees || []).length > 0 || (r.donnees_perdues || []).length > 0);
}

function texteValeur(v) {
  if (v === null || v === undefined || v === "") return "—";
  return typeof v === "object" ? (texteLangue(v) || JSON.stringify(v)) : String(v);
}

// Mise à jour d'une insertion, champ par champ comme le dialogue d'EPLAN : une simulation donne les valeurs changées à
// la fois dans le projet et dans la macro ; pour chacune, on garde celle du projet ou on prend celle de la macro.
async function actualiserInsertion(i) {
  let sim;
  try { sim = await api(`/insertions/${i.id}/actualiser`, { method: "POST", body: { simulation: true } }); }
  catch (e) { message(e.message, true); return; }
  const choix = {};
  if (sim.conflits?.length) {
    const v = await saisir({ titre: t("conflits_macro", { m: nomMacro(i.macro) }), texte: t("conflits_texte"), ok: t("mettre_a_jour"),
      champs: sim.conflits.map((c, k) => ({
        nom: `c${k}`, type: "liste", valeur: c.choix,
        libelle: `${c.appareil} · ${c.champ === "libelle" ? t("champ_libelle") : t("champ_propriete", { p: c.champ.replace(/^proprietes\./, "") })}`,
        options: [{ valeur: "projet", libelle: t("valeur_projet", { v: texteValeur(c.projet) }) },
                  { valeur: "macro", libelle: t("valeur_macro", { v: texteValeur(c.macro) }) }] })) });
    if (v === null) return;
    sim.conflits.forEach((c, k) => { choix[c.cle] = v[`c${k}`]; });
  }
  const r = await ecrire(`/insertions/${i.id}/actualiser`, "POST", { choix });
  if (r) messageActualisation(r);
}

// --- affectation manuelle d'objets à un bord de macro (« Objekte dem Makrokasten zuordnen » d'EPLAN) ------------
// O sur un bord sélectionné : on part de ce que le bord met dans sa macro ; un clic ajoute ou retire un objet de la
// page, dedans ou hors du bord ; Entrée enregistre (le bord ne contient plus que les objets affectés), Échap annule.

const TYPES_AFFECTABLES = ["placement", "boite_noire", "liaison", "ligne_liaison", "interruption", "definition", "definition_liaison",
                           "objet", "definition_cable", "blindage", "objet_implantation", "implantation"];

async function commencerAffectation(id) {
  let r;
  try { r = await api(`/bords_macro/${id}/objets`); } catch (e) { message(e.message, true); return; }
  const el = svg()?.querySelector(`[data-id="${id}"]`);
  etat.affectation = { bord: id, nom: el?.dataset.nom || "", objets: new Map(r.objets.map((o) => [o.id, o.type])) };
  marquerAffectation();
  aide();
}

function marquerAffectation() {
  const s = svg();
  if (!s) return;
  s.querySelectorAll(".affecte").forEach((e) => e.classList.remove("affecte"));
  for (const id of etat.affectation?.objets.keys() || []) s.querySelector(`[data-id="${id}"]`)?.classList.add("affecte");
}

function basculerAffectation(c) {
  if (!TYPES_AFFECTABLES.includes(c.type)) return;
  const objets = etat.affectation.objets;
  if (objets.has(c.id)) objets.delete(c.id); else objets.set(c.id, CHEMINS[c.type]);
  marquerAffectation();
  aide();
}

async function enregistrerAffectation() {
  const { bord, nom, objets } = etat.affectation;
  finirAffectation();
  const r = await ecrire(`/bords_macro/${bord}/objets`, "PUT",
                         { mode: "remplacer", objets: [...objets].map(([id, type]) => ({ type, id })) });
  if (r) message(() => t("affectation_bord", { b: nom, n: r.objets.length }));
}

function finirAffectation() {
  etat.affectation = null;
  marquerAffectation();
  aide();
}

async function actualiserInsertions() {
  const r = await ecrire(`/projets/${etat.projet}/insertions/actualiser`, "POST", {});
  if (!r) return;
  if (!r.length) { message(() => t("macros_a_jour")); return; }
  for (const x of r) messageActualisation(x);
}

async function armerMacro() {
  const corps = await preparerMacro();
  if (!corps) return;
  if (corps.type === "page") {
    // Macro de page : ses pages sont créées à la suite de la structure de la page courante.
    await insererMacro(`/projets/${etat.projet}/macros`, { ...corps, structure: pageCourante()?.structure || null });
    return;
  }
  if (!etat.page) { message(() => t("aucune_page"), true); return; }
  choisirOutil("macro");
  etat.macro = corps;
  aide();
  focaliserPage();  // la macro suit le pointeur : M (miroir) s'applique sur la page
}

// --- rapports en pages (formulaires du standard) et PDF ------------------------------------------

function afficherRapports() {
  const ul = $("#rapports-liste");
  ul.innerHTML = "";
  const formulaires = etat.schema.projet.formulaires.filter((f) => f.usage !== "garde");
  const libelle = (code) => etat.schema.projet.formulaires.find((f) => f.code === code)?.libelle || code;
  // Liste refaite quand les formulaires ou leurs libellés changent (langue de l'interface), le choix gardé.
  const choixFormulaire = $("#ra-formulaire"), cle = formulaires.map((f) => `${f.code}\t${f.libelle}`).join("\n");
  if (choixFormulaire.dataset.cle !== cle) {
    const garde = choixFormulaire.value;
    options(choixFormulaire, formulaires, (f) => f.code, (f) => f.libelle);
    if (formulaires.some((f) => f.code === garde)) choixFormulaire.value = garde;
    choixFormulaire.dataset.cle = cle;
  }
  if (!etat.schema.rapports.length) ul.innerHTML = `<li>${t("aucun_rapport")}</li>`;
  for (const r of etat.schema.rapports) {
    const li = document.createElement("li");
    const a = document.createElement("a");
    a.textContent = `${libelle(r.formulaire)}${r.filtre ? " " + r.filtre : ""} · ${t("pages_n", { n: r.pages.length })}`;
    a.title = r.pages.map((p) => p.nom_complet).join(", ");
    if (r.pages.length) {
      // Lien vers la première page du rapport : la fenêtre se ferme sur la page ouverte ; au clavier aussi.
      const ouvrir = () => { $("#rapports").close(); choisirPage(r.pages[0].id); };
      a.onclick = ouvrir;
      a.tabIndex = 0;
      a.setAttribute("role", "link");
      a.onkeydown = (e) => { if (e.key === "Enter") { e.preventDefault(); ouvrir(); } };
    }
    li.append(a);
    if (etat.ecriture) {
      const g = document.createElement("button");
      g.textContent = "↻";
      g.title = t("regenerer");
      g.onclick = () => ecrire(`/rapports/${r.id}/generer`, "POST", {});
      const x = document.createElement("button");
      x.textContent = "×";
      x.title = t("supprimer");
      x.onclick = async () => (await confirmer(t("confirmer_suppression_rapport", { r: libelle(r.formulaire) }), t("supprimer")))
        && ecrire(`/rapports/${r.id}`, "DELETE");
      li.append(g, x);
    }
    ul.append(li);
  }
}

async function ajouterRapport() {
  const r = await ecrire(`/projets/${etat.projet}/rapports`, "POST", {
    formulaire: $("#ra-formulaire").value, numero: $("#ra-numero").value.trim() || "1",
    structure: $("#ra-structure").value.trim() || null, filtre: $("#ra-filtre").value.trim() || null,
  });
  if (r?.pages.length) {
    $("#rapports").close();
    await choisirPage(r.pages[0].id);
  }
}

async function actualiserRapports() {
  // Un double-clic envoyait deux actualisations à la fois : la seconde, qui supprimait les mêmes pages, était refusée.
  if (actualiserRapports.enCours) return;
  actualiserRapports.enCours = true;
  try {
    if (await ecrire(`/projets/${etat.projet}/rapports/actualiser`, "POST", {})) message(() => t("rapports_actualises"));
  } finally {
    actualiserRapports.enCours = false;
  }
}

// Export PDF du projet, comme la fenêtre d'export PDF d'EPLAN : signets (arborescence des pages par structure, par type
// de page ou à plat) et zoom au saut (« Zoom verwenden », hauteur de la vue en mm, 120 proposés, désactivé par défaut),
// signets par appareil, documents liés copiés à côté du PDF (zip, « Extern verknüpfte Dokumente in Ausgabeverzeichnis
// kopieren »), format d'archivage PDF/A (sans documents liés, comme EPLAN) ; réglages retenus par navigateur.
async function ouvrirPdf() {
  if (!etat.projet) return;
  const memo = (() => { try { return JSON.parse(lireMemo("tableau.pdf") || "{}"); } catch { return {}; } })();
  const v = await saisir({ titre: t("a_exporter_pdf"), ok: t("exporter_pdf_court"), champs: [
    { nom: "signets", libelle: t("pdf_signets"), type: "liste", valeur: memo.signets || "structure",
      options: ["structure", "type", "plat"].map((x) => ({ valeur: x, libelle: t(`pdf_signets_${x}`) })) },
    { nom: "appareils", libelle: t("pdf_signets_appareils"), type: "case", valeur: !!memo.appareils },
    { nom: "zoom", libelle: t("pdf_zoom"), type: "case", valeur: !!memo.zoom },
    { nom: "hauteur", libelle: t("pdf_zoom_hauteur"), type: "nombre", valeur: nombreSaisi(memo.hauteur ?? 120) },
    { nom: "documents", libelle: t("pdf_documents"), type: "case", valeur: !!memo.documents },
    { nom: "pdfa", libelle: t("pdf_pdfa"), type: "case", valeur: !!memo.pdfa }],
    valider: (x) => (x.zoom && !(nombre(x.hauteur) > 0) ? t("nombre_attendu", { c: t("pdf_zoom_hauteur") })
                     : x.pdfa && x.documents ? t("pdf_pdfa_documents") : null) });
  if (v === null) return;
  const hauteur = nombre(v.hauteur) > 0 ? nombre(v.hauteur) : 120;
  ecrireMemo("tableau.pdf", JSON.stringify({ signets: v.signets, zoom: v.zoom, hauteur, appareils: v.appareils, documents: v.documents, pdfa: v.pdfa }));
  const q = new URLSearchParams({ signets: v.signets, ...(v.zoom ? { zoom: String(hauteur) } : {}),
                                  ...(v.appareils ? { appareils: "true" } : {}), ...(v.documents ? { documents: "true" } : {}),
                                  ...(v.pdfa ? { pdfa: "true" } : {}) });
  if (!v.documents) { window.open(`/projets/${etat.projet}/pdf?${q}`, "_blank"); return; }
  // Zip du PDF et des documents liés : téléchargé ; les documents introuvables ou refusés sont dits.
  const r = await fetch(`/projets/${etat.projet}/pdf?${q}`, { credentials: "same-origin",
                                                               headers: { ...ENTETES, "Accept-Language": etat.langue } });
  if (!r.ok) {
    let corps = {};
    try { corps = await r.json(); } catch { /* corps non JSON */ }
    message(detailErreur(r, corps), true);
    return;
  }
  const rapport = (() => { try { return JSON.parse(decodeURIComponent(r.headers.get("X-Tableau-Documents") || "{}")); } catch { return {}; } })();
  const nom = /filename\*=UTF-8''([^;]+)/.exec(r.headers.get("Content-Disposition") || "")?.[1];
  const a = document.createElement("a");
  a.href = URL.createObjectURL(await r.blob());
  a.download = nom ? decodeURIComponent(nom) : "projet.zip";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  const manquants = [...(rapport.absents || []), ...(rapport.refuses || [])];
  message(() => t("pdf_documents_faits", { n: (rapport.copies || []).length })
          + (manquants.length ? " — " + t("pdf_documents_manquants", { l: manquants.join(", ") }) : ""), manquants.length > 0);
}

// Export DXF de la page affichée (comme l'export DXF/DWG d'EPLAN) : le navigateur télécharge le fichier.
function telechargerDxf() {
  if (etat.page) window.location.href = `/pages/${etat.page}.dxf`;
}

/** Calques du cadre et du cartouche d'un DXF exporté par tableau (`depot_dxf.CALQUES_PAGE`). */
const CALQUES_PAGE_DXF = ["CADRE", "CARTOUCHE"];

// Import DXF sur la page affichée, comme « Einfügen > Grafik > DXF/DWG » d'EPLAN : le plan devient des éléments
// graphiques de la page (schéma compris), à partir du point d'insertion, à l'échelle donnée.
async function importerDxf(fichier) {
  if (!etat.page || !fichier) return;
  if (!etat.ecriture) { message(() => t("lecture_refusee"), true); return; }
  // Origine du DXF (y vers le haut) au coin bas gauche de la feuille par défaut, comme l'origine d'une page
  // d'EPLAN : un plan exporté par tableau revient à sa place. Une page d'implantation compte depuis le haut de sa
  // zone de dessin (mm réels) : 0.
  const pageSchema = etat.schema.pages.find((p) => p.id === etat.page)?.type !== "implantation";
  const hauteur = pageSchema ? svg()?.viewBox.baseVal.height || 0 : 0;
  // Calques du fichier (lecture à blanc, rien d'écrit), à cocher comme dans le dialogue d'import d'EPLAN. Ceux du cadre et
  // du cartouche d'un export de tableau (CADRE, CARTOUCHE) sont décochés : la page a déjà les siens.
  let calques = [];
  try {
    const lu = await api(`/pages/${etat.page}/dxf?simuler=true`, { method: "POST", body: fichier, type: "application/dxf" });
    calques = Object.entries(lu.calques || {});
  } catch (e) { message(e.message, true); return; }
  const v = await saisir({ titre: t("importer_dxf_titre"), texte: calques.length > 1 ? t("dxf_calques") : "", champs: [
    { nom: "x", libelle: t("dxf_x"), type: "nombre", valeur: "0" },
    { nom: "y", libelle: t("dxf_y"), type: "nombre", valeur: String(hauteur) },
    { nom: "echelle", libelle: t("dxf_echelle"), type: "nombre", valeur: "1" },
    ...(calques.length > 1 ? calques.map(([c, n], k) => ({ nom: `calque_${k}`, type: "case", valeur: !CALQUES_PAGE_DXF.includes(c),
                                                             libelle: t("dxf_calque", { c, n }) })) : [])],
    valider: (x) => (calques.length > 1 && !calques.some((_, k) => x[`calque_${k}`]) ? t("dxf_aucun_calque") : null) });
  if (v === null) return;
  const q = new URLSearchParams({ x: nombre(v.x || 0), y: nombre(v.y || 0), echelle: nombre(v.echelle || 1) });
  const choisis = calques.filter((_, k) => v[`calque_${k}`]).map(([c]) => c);
  if (calques.length > 1 && choisis.length < calques.length) for (const c of choisis) q.append("calque", c);
  try {
    const r = await api(`/pages/${etat.page}/dxf?${q}`, { method: "POST", body: fichier, type: "application/dxf" });
    await recharger();
    message(() => [t("dxf_importe", { n: r.objets, u: r.unites }),
                   ...(r.hors_feuille ? [t("dxf_hors", { n: r.hors_feuille })] : []),
                   ...(r.calques_page?.length ? [t("dxf_calques_page", { l: r.calques_page.join(", ") })] : []),
                   ...(r.cotes ? [t("dxf_cotes", { n: r.cotes })] : []),
                   ...(r.hachures ? [t("dxf_hachures", { n: r.hachures })] : []),
                   ...(r.ilots ? [t("dxf_ilots", { n: r.ilots })] : []),
                   ...(Object.keys(r.non_gerees || {}).length
                     ? [t("dxf_non_gerees", { l: Object.entries(r.non_gerees).map(([e, n]) => `${e} ×${n}`).join(", ") })] : [])]
      .join(" · "), r.hors_feuille > 0 || r.calques_page?.length > 0);
  } catch (e) { message(e.message, true); afficherEnLigne(); }
}

// Fusion d'un projet XML dans le projet ouvert, comme l'insertion d'une macro de page d'EPLAN : appareils de même
// repère repris, pages ajoutées ; une page de même nom refuse la fusion ou prend le numéro libre suivant.
async function fusionnerXml(fichier) {
  if (!etat.projet || !fichier) return;
  if (!etat.ecriture) { message(() => t("lecture_refusee"), true); return; }
  const v = await saisir({ titre: t("fusionner_xml_titre"), champs: [
    { nom: "pages", libelle: t("pages_existantes"), type: "liste", valeur: "refuser",
      options: ["refuser", "ajouter", "ecraser"].map((x) => ({ valeur: x, libelle: t(`pages_${x}`) })) }] });
  if (v === null) return;
  try {
    const r = await api(`/projets/${etat.projet}/projet.xml?pages_existantes=${v.pages}`,
                        { method: "POST", body: fichier, type: "application/xml" });
    await recharger();
    message(() => t("xml_fusionne", { p: r.comptes.page || 0, a: r.comptes.appareil || 0, r: r.repris.appareil || 0 }));
  } catch (e) { message(e.message, true); afficherEnLigne(); }
}

// --- révisions : nuages et comparaison (Revisionswolken, Projektvergleich) ------------------------

function afficherRevisions() {
  const n = etat.schema.nuages || { pages: [], revisions: [] };
  const ul = $("#rev-liste");
  ul.innerHTML = "";
  if (!n.revisions.length) ul.innerHTML = `<li>${t("aucune_revision")}</li>`;
  for (const r of n.revisions) {
    const li = document.createElement("li");
    const indice = r.indice || `(${r.base_indice || "—"})`;
    li.textContent = `${indice} · ${r.date} · ${r.description} [${r.statut === "figee" ? t("figee") : t("en_cours")}]`
      + signatures(r);
    li.title = [...Object.entries(r.visas).map(([c, v]) => `${c} ${v.par} ${v.le}`),
      ...(r.pages || []).map((p) => `${p.page} ${p.affichage}`)].join(", ");
    ul.append(li);
  }
  afficherRevisionPage();
  $("#rev-nuages").checked = n.afficher;
  $("#rev-etat").textContent = n.total
    ? t("nuages_resume", { n: n.total, p: n.pages.length, i: n.indice })
    : t("aucun_nuage");
  const figees = n.revisions.filter((r) => r.statut === "figee" && r.indice);
  const choix = [...figees.map((r) => ({ v: r.indice, l: r.indice })), { v: "", l: t("etat_courant") }];
  options($("#rev-de"), choix, (c) => c.v, (c) => c.l);
  options($("#rev-a"), choix, (c) => c.v, (c) => c.l);
  $("#rev-de").value = figees.length ? figees[figees.length - 1].indice : "";
  $("#rev-a").value = "";
  $("#rev-creer").hidden = !!brouillonOuvert();
  $("#rev-figer").hidden = !brouillonOuvert();
  $("#rev-viser").hidden = !figees.length;
}

/** « vérifié … · validé … » d'une révision ou d'une révision de page (propriétés distinctes des visas). */
function signatures(r) {
  const morceaux = [];
  if (r.verifie_par) morceaux.push(t("verifie_par", { s: `${r.verifie_par} ${r.verifie_le || ""}`.trim() }));
  if (r.valide_par) morceaux.push(t("valide_par", { s: `${r.valide_par} ${r.valide_le || ""}`.trim() }));
  return morceaux.length ? ` · ${morceaux.join(" · ")}` : "";
}

const derniereFigee = () => [...(etat.schema.nuages?.revisions || [])].reverse().find((r) => r.statut === "figee");

/** Révision de la page affichée (révision de page, comme EPLAN) : son indice propre, l'indice qu'elle
 *  recevra si elle a changé, et son historique avec vérifié / validé. */
function afficherRevisionPage() {
  const n = etat.schema.nuages || {};
  const page = pageCourante();
  const ul = $("#rev-page-liste");
  ul.innerHTML = "";
  if (!page) { $("#rev-page").textContent = ""; return; }
  const info = (n.indices_pages || {})[page.id];
  const nuage = (n.pages || []).find((p) => p.page === page.id);
  let texte = info ? t("page_indice", { p: page.nom_complet || page.numero, i: info.indice || "—" })
    : t("page_sans_revision", { p: page.nom_complet || page.numero });
  if (nuage) texte += ` (${t("page_modifiee", { i: nuage.indice })})`;
  $("#rev-page").textContent = texte;
  for (const e of [...(info?.historique || [])].reverse()) {
    const li = document.createElement("li");
    li.textContent = `${e.affichage} · ${e.revision || e.revision_numero} · ${e.date} · ${e.description}`
      + (e.motif ? ` · ${t("motif_page", { m: e.motif })}` : "") + signatures(e);
    li.title = e.champs.join(", ");
    ul.append(li);
  }
  $("#rev-signer-page").hidden = !info;
  // Vérifié / validé des propriétés de la page (EPLAN : « Geprüft von », « Freigegeben von »), sans révision figée.
  const v = page.verification || {};
  $("#rev-verification-page").textContent = t("proprietes_page") + signatures(v).replace(/^ · /, dp())
    + (v.verifie_par || v.valide_par ? "" : `${dp()}${t("non_verifiee")}`);
}

/** Vérifié / validé de la page, saisis à tout moment dans ses propriétés (comme EPLAN) ; vide : effacé. */
async function verificationPage() {
  const page = pageCourante();
  if (!page) return;
  const v0 = page.verification || {};
  const date = { motif: /^(\d{4}-\d{2}-\d{2})?$/, aide: t("date_aide") };
  const v = await saisir({ titre: `${t("verification_page")} ${page.nom_complet || page.numero}`, champs: [
    { nom: "verifie_par", libelle: t("verifie_par_champ"), valeur: v0.verifie_par || "" },
    { nom: "verifie_le", libelle: t("verifie_le_champ"), valeur: v0.verifie_le || "", ...date },
    { nom: "valide_par", libelle: t("valide_par_champ"), valeur: v0.valide_par || "" },
    { nom: "valide_le", libelle: t("valide_le_champ"), valeur: v0.valide_le || "", ...date }] });
  if (v === null) return;
  // Seuls les champs changés partent : un utilisateur qui n'a que le droit de vérifier peut vérifier.
  const corps = Object.fromEntries(Object.entries(v).filter(([k, x]) => x !== (v0[k] || "")).map(([k, x]) => [k, x || null]));
  if (Object.keys(corps).length && await ecrire(`/pages/${page.id}/verification`, "PATCH", corps))
    message(() => t("page_signee", { p: page.nom_complet || page.numero, e: t("verification_page").replace(/\s*…$/, "") }));
}

async function signerRevision(etape, surPage) {
  const page = pageCourante();
  let id, corps = {};
  if (surPage) {
    const info = (etat.schema.nuages?.indices_pages || {})[page?.id];
    if (!info) { message(() => t("rien_a_signer"), true); return; }
    id = info.derniere.revision_id;
    corps = { page: page.id };
  } else {
    const r = derniereFigee();
    if (!r) { message(() => t("rien_a_signer"), true); return; }
    id = r.id;
  }
  const r = await ecrire(`/revisions/${id}/${etape === "verifie" ? "verifier" : "valider"}`, "POST", corps);
  if (!r) return;
  const e = t(etape === "verifie" ? "verifie_par" : "valide_par", { s: "" }).trim();
  message(() => surPage ? t("page_signee", { p: page.nom_complet || page.numero, e }) : t("revision_signee", { i: r.indice || r.numero, e }));
}

// Révision du projet, comme EPLAN : ouvrir (brouillon, indice proposé par le standard), figer (instantané, révisions
// de page ; les constats reviennent avec leur état traité), viser une révision figée (étapes du standard).
const brouillonOuvert = () => (etat.schema.nuages?.revisions || []).find((r) => r.statut !== "figee");

async function creerRevision() {
  if (brouillonOuvert()) { message(() => t("brouillon_ouvert"), true); return; }
  const v = await saisir({ titre: t("creer_revision"), ok: t("creer"), champs: [
    { nom: "description", libelle: t("description"), requis: true },
    { nom: "evenement", libelle: t("evenement"), type: "liste", valeur: "brouillon",
      options: ["brouillon", "validation", "refonte"].map((e) => ({ valeur: e, libelle: t(`evenement_${e}`) })) }] });
  if (v === null) return;
  const r = await ecrire(`/projets/${etat.projet}/revisions`, "POST", v);
  if (r) message(() => t("revision_ouverte", { i: r.indice || `(${r.base_indice || "—"})` }));
}

async function figerRevision() {
  const b = brouillonOuvert();
  if (!b) { message(() => t("aucun_brouillon"), true); return; }
  // Comme la fenêtre « Beschreibung der Seitenänderung » d'EPLAN : le motif des pages révisées ; la description de
  // chaque page se reprend ensuite (Révisions › Description de la modification…), à défaut celle de la révision.
  const v = await saisir({ titre: t("figer_revision"), ok: t("figer_revision"),
    texte: t("confirmer_figer", { i: b.indice || `(${b.base_indice || "—"})`, d: b.description }),
    champs: [{ nom: "motif", libelle: t("motif_modification") }] });
  if (v === null) return;
  const r = await ecrire(`/revisions/${b.id}/figer`, "POST", v.motif.trim() ? { motif: v.motif } : {});
  if (!r) return;
  const n = (g) => r.constats.filter((c) => c.gravite === g).length;
  const traites = r.constats.filter((c) => c.traite).length;
  const lignes = r.constats.map((c) => `${c.traite ? "✓ " : "  "}${t(`gravite_${c.gravite}`)}${dp()}${c.objet ? c.objet + dp() : ""}${texteConstat(c)}`
    + (c.traite ? `  [${t("traite_par", { p: c.traite_par, d: heureLocale(c.traite_le) })}]` : ""));
  await saisir({ titre: t("revision_figee", { i: r.revision.indice || r.revision.numero }), annuler: null,
    texte: t("bilan_constats", { e: n("erreur"), a: n("avertissement"), i: n("info"), t: traites })
      + (lignes.length ? "\n\n" + lignes.join("\n") : "") });
}

async function viserRevision() {
  const figees = (etat.schema.nuages?.revisions || []).filter((r) => r.statut === "figee");
  if (!figees.length) { message(() => t("rien_a_signer"), true); return; }
  const visas = etat.schema.projet.visas || [];
  const nom = (r) => r.indice || String(r.numero);
  const v = await saisir({ titre: t("viser_revision"), ok: t("viser"), champs: [
    { nom: "revision", libelle: t("revision"), type: "liste", valeur: figees[figees.length - 1].id,
      options: figees.map((r) => ({ valeur: r.id, libelle: `${nom(r)} · ${r.description}` })) },
    { nom: "etape", libelle: t("etape_visa"), type: "liste",
      options: (x) => visas.filter((e) => !(figees.find((r) => r.id === x.revision)?.visas || {})[e.code])
        .map((e) => ({ valeur: e.code, libelle: e.libelle })) }],
    valider: (x) => (x.etape ? null : t("tous_visas")) });
  if (v === null) return;
  // Le visa est celui de l'utilisateur connecté, du jour (l'API refuse les initiales d'un autre).
  const r = await ecrire(`/revisions/${v.revision}/viser`, "POST", { etape: v.etape });
  if (r) message(() => t("visa_appose", { e: visas.find((e) => e.code === v.etape)?.libelle || v.etape, i: nom(r) }));
}

/** Description et motif de la modification de la page dans sa dernière révision figée (« Revisionsdaten nachbearbeiten »
 *  d'EPLAN : lignes de page, indice figé, description et motif libres). Vide : la description revient à celle de la révision. */
async function decrireRevisionPage() {
  const page = pageCourante();
  const info = (etat.schema.nuages?.indices_pages || {})[page?.id];
  if (!info) { message(() => t("rien_a_signer"), true); return; }
  const e = info.derniere;
  const v = await saisir({ titre: `${t("decrire_page")} ${page.nom_complet || page.numero} (${e.affichage})`,
    texte: t("decrire_page_aide", { d: e.description_revision || "" }), champs: [
      { nom: "description", libelle: t("description_page"), valeur: e.description_page || "" },
      { nom: "motif", libelle: t("motif_modification"), valeur: e.motif || "" }] });
  if (v === null) return;
  if (await ecrire(`/revisions/${e.revision_id}/pages/${page.id}`, "PATCH", v))
    message(() => t("page_decrite", { p: page.nom_complet || page.numero }));
}

// --- commentaires de relecture (Kommentare d'EPLAN) -------------------------------------------------------------
// Texte, rectangle ou polygone posés sur la page, avec auteur, état de relecture et réponses ; ils ne font pas partie
// du schéma (pas de nuage de révision). Dessinés par l'éditeur par-dessus le rendu du serveur.

const STATUTS_COMMENTAIRE = ["aucun", "en_cours", "accepte", "rejete", "annule", "termine"];
const OUTILS_COMMENTAIRE = ["commentaire", "commentaire_rectangle", "commentaire_polygone"];
const commentairesPage = (id = etat.page) => (etat.schema?.commentaires || []).filter((c) => c.page === id);
const commentaireParId = (id) => (etat.schema?.commentaires || []).find((c) => c.id === id);

function afficherCommentaires() {
  const s = svg();
  if (!s) return;
  s.querySelector("g.commentaires")?.remove();
  const liste = commentairesPage();
  if (!liste.length) return;
  const g = document.createElementNS(NS, "g");
  g.setAttribute("class", "commentaires");
  for (const c of liste) {
    const a = document.createElementNS(NS, "g");
    a.setAttribute("class", `commentaire statut-${c.statut}`);
    a.dataset.commentaire = c.id;
    const titre = document.createElementNS(NS, "title");
    titre.textContent = texteCommentaire(c);
    a.append(titre);
    const forme = c.forme === "rectangle" ? document.createElementNS(NS, "rect")
      : c.forme === "polygone" ? document.createElementNS(NS, "polygon") : null;
    if (c.forme === "rectangle") {
      for (const [k, v] of [["x", c.x], ["y", c.y], ["width", c.largeur], ["height", c.hauteur]]) forme.setAttribute(k, v);
    } else if (forme) {
      forme.setAttribute("points", [[c.x, c.y], ...(c.points || [])].map(([x, y]) => `${x},${y}`).join(" "));
    }
    if (forme) { forme.setAttribute("class", "commentaire-forme"); a.append(forme); }
    // Bulle au point du commentaire (coin d'un rectangle, premier sommet d'un polygone) : la cible du clic.
    const bulle = document.createElementNS(NS, "path");
    bulle.setAttribute("class", "commentaire-bulle");
    bulle.setAttribute("d", `M${c.x} ${c.y}h6v4h-3.5l-1.5 1.8v-1.8h-1z`);
    a.append(bulle);
    a.addEventListener("pointerdown", (ev) => {
      if (ev.button !== 0 || etat.outil !== "selection") return;
      ev.stopPropagation();
    });
    a.addEventListener("dblclick", (ev) => { ev.stopPropagation(); proprietesCommentaire(c); });
    g.append(a);
  }
  s.append(g);
}

function texteCommentaire(c) {
  return [`${c.auteur} · ${t(`relecture_${c.statut}`)} · ${heureLocale(c.cree_le)}`, c.texte,
          ...(c.reponses || []).map((r) => `↳ ${r.auteur} ${heureLocale(r.le)}${dp()}${r.texte}`)].filter(Boolean).join("\n");
}

function contexteCommentaire(c) {
  return { type: "commentaire", id: c.id, commentaire: c,
           entete: { titre: t("commentaire_de", { a: c.auteur }), sous: (c.texte || t(`commentaire_${c.forme}`)).slice(0, 60) } };
}

/** Pose d'un commentaire : texte au clic ; rectangle en deux clics ; polygone en clics successifs (double-clic ou
 *  Entrée termine). Comme EPLAN, le texte d'un commentaire texte est saisi d'abord, celui d'une forme après. */
async function poserCommentaire(x, y, ev) {
  if (etat.outil === "commentaire") {
    const v = await saisir({ titre: t("commentaire"), champs: [{ nom: "texte", libelle: t("commentaire_texte"), requis: true }] });
    if (v?.texte) await ecrire(`/pages/${etat.page}/commentaires`, "POST", { forme: "texte", x, y, texte: v.texte });
    return;
  }
  if (etat.outil === "commentaire_polygone") {
    etat.dessin ??= { debut: [x, y], points: [[x, y]] };
    if (!ev?.detail || ev.detail < 2) {
      if (etat.dessin.points.at(-1)[0] !== x || etat.dessin.points.at(-1)[1] !== y) etat.dessin.points.push([x, y]);
      aide();
      return;
    }
    return terminerCommentairePolygone();
  }
  if (!etat.dessin) { etat.dessin = { debut: [x, y], points: [[x, y]] }; aide(); return; }
  const [x1, y1] = etat.dessin.debut;
  etat.dessin = null;
  const corps = { forme: "rectangle", x: Math.min(x1, x), y: Math.min(y1, y), largeur: Math.abs(x - x1), hauteur: Math.abs(y - y1) };
  if (!corps.largeur || !corps.hauteur) return;
  await texteDeForme(corps);
}

async function terminerCommentairePolygone() {
  const points = etat.dessin?.points || [];
  etat.dessin = null;
  if (points.length < 3) { message(() => t("polygone_trois_sommets"), true); return; }
  const [[x, y], ...suite] = points;
  await texteDeForme({ forme: "polygone", x, y, points: suite });
}

async function texteDeForme(corps) {
  const v = await saisir({ titre: t(`commentaire_${corps.forme}`), champs: [{ nom: "texte", libelle: t("commentaire_texte") }] });
  if (v === null) return;
  await ecrire(`/pages/${etat.page}/commentaires`, "POST", { ...corps, texte: v.texte });
}

/** Propriétés d'un commentaire, comme EPLAN : auteur et dates affichés, texte et état modifiables, réponses listées ;
 *  une réponse s'ajoute une à une. */
async function proprietesCommentaire(c) {
  if (!c) return;
  const reponses = (c.reponses || []).map((r) => `↳ ${r.auteur} · ${heureLocale(r.le)}${dp()}${r.texte}`).join("\n");
  const v = await saisir({ titre: t("commentaire_de", { a: c.auteur }),
    texte: [t("commentaire_dates", { c: heureLocale(c.cree_le), m: heureLocale(c.modifie_le) })
            + (c.origine === "pdf" ? ` · ${t("commentaire_pdf")}` : ""), reponses].filter(Boolean).join("\n\n"),
    champs: [
      { nom: "texte", libelle: t("commentaire_texte"), valeur: c.texte },
      { nom: "statut", libelle: t("etat_relecture"), type: "liste", valeur: c.statut,
        options: STATUTS_COMMENTAIRE.map((s) => ({ valeur: s, libelle: t(`relecture_${s}`) })) },
      { nom: "reponse", libelle: t("commentaire_reponse") }] });
  if (v === null || !etat.ecriture) return;
  const corps = Object.fromEntries(["texte", "statut"].filter((k) => v[k] !== c[k]).map((k) => [k, v[k]]));
  if (Object.keys(corps).length && !(await ecrire(`/commentaires/${c.id}`, "PATCH", corps))) return;
  if (v.reponse.trim()) await ecrire(`/commentaires/${c.id}/reponses`, "POST", { texte: v.reponse });
}

async function repondreCommentaire(c) {
  const v = await saisir({ titre: t("a_commentaire_repondre"), texte: texteCommentaire(c),
                           champs: [{ nom: "texte", libelle: t("commentaire_reponse"), requis: true }] });
  if (v?.texte) await ecrire(`/commentaires/${c.id}/reponses`, "POST", { texte: v.texte });
}

function entreesStatutCommentaire(o) {
  const raison = raisonPage();
  return STATUTS_COMMENTAIRE.map((s) => ({ libelle: t(`relecture_${s}`), groupe: "relecture", coche: o?.commentaire?.statut === s,
    actif: !raison, raison, faire: () => (o.commentaire.statut === s ? null : ecrire(`/commentaires/${o.id}`, "PATCH", { statut: s })) }));
}

/** Fenêtre des commentaires (navigateur des commentaires d'EPLAN) : tous ceux du projet, filtrés par état ; un clic
 *  ouvre la page du commentaire, le double-clic ses propriétés, le clic droit son menu. */
function afficherListeCommentaires() {
  const ul = $("#com-liste");
  if (!ul) return;
  const filtre = $("#com-filtre").value;
  const liste = (etat.schema?.commentaires || []).filter((c) => !filtre || c.statut === filtre);
  ul.innerHTML = "";
  $("#com-etat").textContent = t("commentaires_resume", { n: liste.length, t: (etat.schema?.commentaires || []).length });
  for (const c of liste) {
    const li = document.createElement("li");
    li.tabIndex = 0;
    li.textContent = `${c.page_nom} · ${c.auteur} · [${t(`relecture_${c.statut}`)}] · ${c.texte || t(`commentaire_${c.forme}`)}`
      + (c.reponses?.length ? ` (${t("n_reponses", { n: c.reponses.length })})` : "");
    li.title = texteCommentaire(c);
    li._contexte = () => ({ type: "commentaire", objet: contexteCommentaire(c) });
    li.addEventListener("click", () => allerAuCommentaire(c));
    li.addEventListener("dblclick", () => proprietesCommentaire(c));
    li.addEventListener("keydown", (ev) => { if (ev.key === "Enter") allerAuCommentaire(c); });
    ul.append(li);
  }
  if (!liste.length) ul.innerHTML = `<li>${t("aucun_commentaire")}</li>`;
}

async function allerAuCommentaire(c) {
  if (etat.page !== c.page) await choisirPage(c.page);
  const el = svg()?.querySelector(`[data-commentaire="${c.id}"]`);
  el?.classList.add("surligne");
  setTimeout(() => el?.classList.remove("surligne"), 1500);
}

async function importerCommentairesPdf(fichier) {
  if (!etat.projet || !fichier) return;
  if (!etat.ecriture) { message(() => t("lecture_refusee"), true); return; }
  const dejaPdf = (etat.schema?.commentaires || []).some((c) => c.origine === "pdf");
  let remplacer = false;
  if (dejaPdf) {  // EPLAN demande s'il faut ajouter ou écraser
    const v = await saisir({ titre: t("a_importer_commentaires"), champs: [
      { nom: "remplacer", libelle: t("remplacer_commentaires_pdf"), type: "case", valeur: false }] });
    if (v === null) return;
    remplacer = v.remplacer;
  }
  try {
    const r = await api(`/projets/${etat.projet}/commentaires.pdf?remplacer=${remplacer}`, { method: "POST", body: fichier, type: "application/pdf" });
    await recharger();
    message(() => t("commentaires_importes", { i: r.importes, s: r.sautes, h: r.hors_projet }), r.hors_projet > 0);
    if (r.importes) ouvrirCommentaires();
  } catch (e) { message(e.message, true); afficherEnLigne(); }
}

async function supprimerCommentaires() {
  const filtre = $("#com-filtre")?.value || "";
  const n = (etat.schema?.commentaires || []).filter((c) => !filtre || c.statut === filtre).length;
  if (!n) { message(() => t("aucun_commentaire"), true); return; }
  const quoi = filtre ? t("commentaires_etat", { e: t(`relecture_${filtre}`) }) : t("commentaires_projet");
  if (!(await confirmer(t("confirmer_supprimer_commentaires", { n, q: quoi }), t("supprimer")))) return;
  const r = await ecrire(`/projets/${etat.projet}/commentaires${filtre ? `?statut=${filtre}` : ""}`, "DELETE");
  if (r) message(() => t("commentaires_supprimes", { n: r.supprimes }));
}

function ouvrirCommentaires() {
  afficherListeCommentaires();
  ouvrirDialogue("#commentaires", "#com-filtre");
}

/** Traduction à la saisie du projet (« Bei Eingabe übersetzen » d'EPLAN) : un texte saisi reçoit aussitôt ses autres langues. */
async function basculerTraductionSaisie(active) {
  const r = await ecrire(`/projets/${etat.projet}`, "PATCH", { traduction_saisie: active });
  if (r) message(() => r.traduction_saisie.active ? t("traduction_saisie_active") : t("traduction_saisie_inactive"));
}

/** Rattache à sa macro du profil un contenu posé avant le lien (menu contextuel d'un bord de macro ou d'une sélection) :
 *  macro, variante et valeurs des variables choisies, point d'insertion recalé par le serveur ; un aperçu dit ce qui sera
 *  retrouvé, puis l'insertion (périmée) rejoint « Macros insérées », où « Mettre à jour » la reprend. */
async function rattacherMacro(o) {
  const page = etat.page;
  if (!page) return;
  const bord = o?.type === "bord_macro" ? o.id : null;
  const objets = bord ? null : selectionCourante().filter((x) => CHEMINS[x.type]).map((x) => ({ type: CHEMINS[x.type], id: x.id }));
  const macros = (etat.macros || []).filter((m) => m.type !== "page");
  if (!macros.length) { message(() => t("aucune_macro"), true); return; }
  const nomBord = bord ? document.querySelector(`[data-type="bord_macro"][data-id="${bord}"]`)?.dataset.nom : null;
  const choix = await saisir({ titre: t("a_rattacher_macro"), texte: t("rattacher_macro_texte"), champs: [
    { nom: "macro", libelle: t("macro"), type: "liste", valeur: macros.some((m) => m.code === nomBord) ? nomBord : macros[0].code,
      options: macros.map((m) => ({ valeur: m.code, libelle: texteLangue(m.nom) || m.code })) }] });
  if (!choix) return;
  const m = macros.find((x) => x.code === choix.macro);
  const v = await saisir({ titre: texteLangue(m.nom) || m.code, champs: [
    { nom: "variante", libelle: t("variante"), type: "liste", valeur: "",
      options: [{ valeur: "", libelle: bord ? t("rattacher_variante_bord") : t("rattacher_variante_page") },
                ...m.variantes.map((x) => ({ valeur: x.code, libelle: `${x.code} ${texteLangue(x.nom) || ""}`.trim() }))] },
    ...m.variables.map((x) => ({ nom: `var_${x.nom}`, libelle: texteLangue(x.description) || x.nom, valeur: x.defaut ?? "" }))] });
  if (!v) return;
  const corps = { macro: m.code, ...(bord ? { bord } : { objets }), ...(v.variante ? { variante: v.variante } : {}),
                  valeurs: Object.fromEntries(m.variables.map((x) => [x.nom, v[`var_${x.nom}`]])) };
  let apercu;
  try { apercu = await api(`/pages/${page}/insertions`, { method: "POST", body: { ...corps, simuler: true } }); }
  catch (e) { message(e.message, true); return; }
  const texte = t("rattacher_apercu", { m: texteLangue(m.nom) || m.code, v: apercu.variante, x: nombreSaisi(apercu.x), y: nombreSaisi(apercu.y),
                                        n: Object.keys(apercu.appareils).length, o: apercu.objets })
              + (apercu.non_retrouves.length ? " " + t("rattacher_non_retrouves", { l: apercu.non_retrouves.join(", ") }) : "");
  if (!(await confirmer(texte, t("rattacher")))) return;
  const r = await ecrire(`/pages/${page}/insertions`, "POST", corps);
  if (r) message(() => t("macro_rattachee", { m: texteLangue(m.nom) || m.code }));
}

async function basculerNuages(afficher) {
  const n = await ecrire(`/projets/${etat.projet}/nuages`, "POST", { afficher });
  if (n) message(() => n.afficher ? t("nuages_affiches") : t("nuages_masques"));
}

async function comparerRevisions(de = $("#rev-de").value, a = $("#rev-a").value) {
  const p = new URLSearchParams({ de, a });
  const r = await api(`/projets/${etat.projet}/comparaison?${p}`);
  $("#comparaison-titre").textContent = t("comparaison", { a: r.de, b: r.a }) + ` — ${r.resume}`;
  const tb = $("#comparaison tbody");
  tb.innerHTML = "";
  if (!r.lignes.length) {
    const tr = document.createElement("tr");
    const td = document.createElement("td");
    td.colSpan = 6;
    td.textContent = t("aucune_difference");
    tr.append(td);
    tb.append(tr);
  }
  for (const l of r.lignes) {
    const tr = document.createElement("tr");
    for (const v of [l.nature, l.famille, l.objet, l.champ, l.avant, l.apres]) {
      const td = document.createElement("td");
      td.textContent = v;
      tr.append(td);
    }
    tb.append(tr);
  }
  $("#comparaison").showModal();
}

// --- actions du registre : exécution, état, fonctions propres aux menus ---------------------------------------

/** Visible, active, et sinon pourquoi (info-bulle de l'entrée grisée) : lecture seule, page verrouillée, contexte. */
/** Libellé d'une action dans la langue de l'interface ; calculé pour certaines (« Annuler : Déplacer -K1 »). */
function nomAction(a, objet) { return a.libelle?.(objet) || t(a.cle); }

function etatAction(a, objet) {
  if (!a || (a.visible && !a.visible(objet))) return { visible: false, actif: false, raison: null };
  let raison = null;
  if ((a.page || a.ecriture === "page") && surAccueil()) raison = t("r_accueil");  // page cachée : rien n'y agit
  else if (a.ecriture === "global" ? !ecritureGlobale() : a.ecriture && !etat.ecriture) raison = t("r_lecture");
  else if (a.ecriture === "page" && !ecriturePage()) {
    const v = verrouAutre();
    raison = v ? t("r_page_verrouillee", { q: v.detenteur }) : t("r_page_lecture");
  }
  if (!raison && a.ecriture) {
    const q = tenuParAutre(objet);
    if (q) raison = t("r_reserve", { q });
    else if (objet?.type === "borne" && $("#bornier")?.dataset.refus) raison = $("#bornier").dataset.refus;
  }
  if (!raison && a.actif && !a.actif(objet)) raison = t(a.raison || "r_indisponible");
  return { visible: true, actif: !raison, raison };
}

/** Détenteur d'un verrou d'un autre sur l'objet d'une entrée : la page de l'arborescence ou de l'onglet, l'appareil
 *  d'un navigateur (bornier, câble, fiche), le bornier ouvert pour une borne ; sinon null. Le serveur refuserait
 *  l'écriture (409) : l'entrée est grisée d'avance, détenteur nommé, comme pour la page affichée. */
function tenuParAutre(o) {
  const autre = (v) => (v && !v.a_moi ? v.detenteur || "?" : null);
  if (o?.type === "page" || o?.type === "onglet") return autre(o.page?.verrou);
  if (o?.type === "borne") return $("#bornier")?.dataset.reservePar || null;  // (refus 403 : voir `etatAction`)
  if (o?.ap) return autre(o.ap.verrou);
  return null;
}

/** Exécute une action du registre (menu, bouton, touche, recherche, menu contextuel) ; grisée : dit pourquoi. */
function executer(id, objet) {
  const a = ACTIONS[id];
  const e = etatAction(a, objet);
  if (!e.visible) return;
  if (!e.actif) { message(e.raison, true); return; }
  try {
    const r = a.faire(objet);
    if (r?.catch) r.catch((err) => message(err.message, true));
  } catch (err) { message(err.message, true); }
}

/** Texte d'une touche du registre dans la langue de l'interface (« Ctrl+N », « Strg+N », « Suppr », « PgUp »). */
function texteTouche(touche) {
  if (!touche) return "";
  const noms = { Ctrl: t("touche_ctrl"), Shift: t("touche_maj"), Delete: t("touche_supprimer"), PageUp: t("touche_page_prec"),
                 PageDown: t("touche_page_suiv"), Enter: t("touche_entree"), Escape: t("touche_echap"), Tab: "Tab", Alt: "Alt",
                 ArrowLeft: "←", ArrowRight: "→", ArrowUp: "↑", ArrowDown: "↓" };
  return touche.split("+").map((x) => noms[x] ?? x.toUpperCase()).join("+");
}

const indicePage = () => (etat.schema?.pages || []).findIndex((p) => p.id === etat.page);

/** Raccourcis avec Ctrl du registre (Ctrl+K partout ; les autres hors d'un champ), F10 et Alt seul : la barre de
 *  menus. Une action grisée laisse la touche au navigateur (Ctrl+C, Ctrl+Z dans un champ). */
function raccourciClavier(ev) {
  if (ev.key !== "Alt") raccourciClavier.alt = false;
  // Menu contextuel au clavier (§ 5) : touche Menu ou Maj+F10, sur ce qui a le focus ou sur la sélection de la page.
  if (ev.key === "ContextMenu" || (ev.key === "F10" && ev.shiftKey && !ev.ctrlKey && !ev.altKey && !ev.metaKey)) {
    if (["INPUT", "SELECT", "TEXTAREA"].includes(ev.target.tagName) || ev.target.closest?.("#menus")) return;
    const modale = document.querySelector("dialog[open]");
    if (modale && !modale.contains(document.activeElement)) return;
    if (menuContextuelClavier()) ev.preventDefault();
    return;
  }
  if (ev.key === "F1" && !ev.shiftKey && !ev.ctrlKey && !ev.altKey && !ev.metaKey) {
    ev.preventDefault();  // F1 : le guide (le chapitre de la fenêtre ouverte), pas l'aide du navigateur
    fermerMenus();
    executer("documentation");
    return;
  }
  if (document.querySelector("dialog[open]")) return;
  if (ev.key === "F10" && !ev.shiftKey && !ev.ctrlKey && !ev.altKey) {
    ev.preventDefault();
    entrerBarreMenus();
    return;
  }
  if (ev.key === "Alt" && !ev.repeat) { raccourciClavier.alt = !ev.ctrlKey && !ev.shiftKey && !ev.metaKey; return; }
  if (ev.key === "F2" && !ev.ctrlKey && !ev.altKey && !ev.shiftKey && !ev.metaKey && focusSurPage(ev.target)) {
    const o = objetSelectionPage();  // F2, focus sur la page : renommer le repère de l'objet sélectionné
    if (o && etatAction(ACTIONS.renommer_repere, o).actif) { ev.preventDefault(); executer("renommer_repere", o); }
    return;
  }
  const ctrl = ev.ctrlKey || ev.metaKey;
  if (!ctrl && !ev.altKey) return;
  if (ctrl && ev.altKey) return;  // AltGr (Ctrl+Alt) : un caractère (@, #), pas un raccourci
  const combo = [ctrl ? "Ctrl" : null, ev.altKey ? "Alt" : null, ev.shiftKey ? "Shift" : null,
                 ev.key.length === 1 ? ev.key.toUpperCase() : ev.key].filter(Boolean).join("+");
  const id = Object.keys(ACTIONS).find((k) => ACTIONS[k].touche === combo || ACTIONS[k].autres?.includes(combo));
  if (id === "coller" && !["INPUT", "SELECT", "TEXTAREA"].includes(ev.target.tagName) && !ev.target.isContentEditable
      && pageOuverte() && ecriturePage() && typeBarre() !== "rapport") {
    // Ctrl+V : l'événement `paste` qui suit porte le presse-papiers du système (un extrait copié dans une autre fenêtre) ;
    // sans lui (presse-papiers refusé), le presse-papiers interne.
    clearTimeout(collage.minuteur);
    collage.minuteur = setTimeout(() => { collage.minuteur = 0; executer("coller"); }, 80);
    return;
  }
  if (!id || !etatAction(ACTIONS[id]).actif) return;
  if (!["rechercher", "rechercher_projet"].includes(id)
      && (["INPUT", "SELECT", "TEXTAREA"].includes(ev.target.tagName) || ev.target.isContentEditable)) return;
  ev.preventDefault();
  fermerMenus();
  executer(id);
}
raccourciClavier.alt = false;
const collage = { minuteur: 0 };

/** Ctrl+V sur la page : le texte du presse-papiers du système, s'il est un extrait de tableau, sinon l'interne. */
function surColler(ev) {
  if (!collage.minuteur) return;
  clearTimeout(collage.minuteur);
  collage.minuteur = 0;
  ev.preventDefault();
  let x = null;
  try { x = JSON.parse(ev.clipboardData?.getData("text/plain") || "null"); } catch { x = null; }
  if (!estExtrait(x) && !lirePressePapiers()) { message(() => t("r_presse_papiers_vide"), true); return; }
  collerPressePapiers(estExtrait(x) ? x : null).catch((e) => message(e.message, true));
}

/** Alt relâché seul (sans autre touche entre-temps) : la barre de menus, comme une application de bureau. */
function altRelache(ev) {
  if (ev.key !== "Alt" || !raccourciClavier.alt) return;
  raccourciClavier.alt = false;
  if (document.querySelector("dialog[open]")) return;
  ev.preventDefault();
  if (document.activeElement?.closest?.("#barre-menus") && !menus.pile.length) quitterBarreMenus();
  else entrerBarreMenus();
}

// Fichier › Ouvrir un projet, Projets récents (retenus par navigateur web, comme les autres préférences).
async function ouvrirProjet() {
  const v = await saisir({ titre: t("a_ouvrir_projet"), ok: t("a_ouvrir"), champs: [
    { nom: "projet", libelle: t("projet"), type: "liste", valeur: etat.projet,
      options: etat.projets.map((p) => ({ valeur: p.id, libelle: `${p.code} — ${p.titre}` })) }] });
  if (v) await ouvrirProjetId(v.projet);
}

async function ouvrirProjetId(id) {
  if (!id || id === etat.projet || !etat.projets.some((p) => p.id === id)) return;
  $("#choix-projet").value = id;
  await choisirProjet();
}

function projetsRecents() {
  try { return JSON.parse(lireMemo("tableau.projets_recents") || "[]").filter((id) => typeof id === "string"); } catch { return []; }
}

function noterProjetRecent(id) {
  if (id) ecrireMemo("tableau.projets_recents", JSON.stringify([id, ...projetsRecents().filter((x) => x !== id)].slice(0, 8)));
}

function entreesProjetsRecents() {
  const projets = projetsRecents().map((id) => etat.projets.find((p) => p.id === id)).filter(Boolean);
  if (!projets.length) return [{ libelle: t("a_aucun_recent"), actif: false }];
  return projets.map((p) => ({ libelle: `${p.code} — ${p.titre}`, groupe: "projet", coche: p.id === etat.projet,
                               faire: () => ouvrirProjetId(p.id) }));
}

// Fichier › Exporter › Listes du profil : les gabarits d'export du standard (nomenclature, liste de fils…).
async function chargerListes() {
  const profil = etat.profil;
  if (!profil || etat.listes?.profil === profil) return;
  etat.listes = { profil, gabarits: [] };
  try {
    const s = await api(`/profils/${profil}/standard`);
    if (etat.listes.profil === profil) etat.listes.gabarits = s.contenu?.standard?.exports || s.contenu?.exports || [];
  } catch { /* profil sans standard lisible : pas de liste */ }
}

function entreesListes() {
  const p = etat.projets.find((x) => x.id === etat.projet);
  const gabarits = etat.listes?.profil === etat.profil ? etat.listes.gabarits : [];
  if (!p || !gabarits.length) return [{ libelle: t("a_exporter_listes"), actif: false, raison: t(p ? "r_sans_listes" : "r_sans_projet") }];
  return gabarits.flatMap((g) => (g.formats || ["xlsx"]).map((f) => ({
    libelle: `${texteLangue(g.libelle) || g.code} (${f.toUpperCase()})`,
    faire: () => { window.location.href = `/profils/${encodeURIComponent(p.profil)}/projets/${encodeURIComponent(p.code)}/exports/${encodeURIComponent(g.code)}?format=${f}`; },
  })));
}

// Projet › Propriétés du projet (« Projekteigenschaften » d'EPLAN) : titre et propriétés libres (lues par le cartouche et
// les rapports) modifiables ; une valeur vidée retire la propriété ; une nouvelle se saisit par son nom et sa valeur.
// Lecture seule : l'affichage seul.
async function proprietesProjet() {
  const p = etat.projets.find((x) => x.id === etat.projet);
  if (!p) return;
  const texte = t("proprietes_projet_texte", { c: p.code, t: p.titre, p: p.profil, l: (p.langue || "—").toUpperCase(),
    n: etat.schema?.pages.length ?? 0, a: etat.schema?.appareils.length ?? 0 });
  let proprietes = {};
  try { proprietes = (await api(`/profils/${encodeURIComponent(p.profil)}/projets/${encodeURIComponent(p.code)}`)).proprietes || {}; }
  catch { /* propriétés illisibles : le titre seul */ }
  if (!etat.ecriture) {
    const lignes = Object.entries(proprietes).map(([k, v]) => `${k}${dp()}${v}`);
    await saisir({ titre: `${t("a_proprietes_projet")} ${p.code}`, annuler: null, ok: t("fermer"), texte: [texte, ...lignes].join("\n") });
    return;
  }
  const cles = Object.keys(proprietes).sort();
  const v = await saisir({ titre: `${t("a_proprietes_projet")} ${p.code}`, texte: t("proprietes_projet_aide"), ok: t("appliquer"), champs: [
    { nom: "titre", libelle: t("titre_projet"), requis: true, valeur: p.titre || "" },
    ...cles.map((k, i) => ({ nom: `p${i}`, libelle: k, valeur: String(proprietes[k] ?? "") })),
    { nom: "nouvelle_cle", libelle: t("nouvelle_propriete"), indication: t("nouvelle_propriete_indication") },
    { nom: "nouvelle_valeur", libelle: t("valeur_propriete") }],
    valider: (x) => (x.nouvelle_valeur && !x.nouvelle_cle ? t("nouvelle_propriete") : null) });
  if (v === null) return;
  const changees = {};
  cles.forEach((k, i) => { if (v[`p${i}`] !== String(proprietes[k] ?? "")) changees[k] = v[`p${i}`]; });
  if (v.nouvelle_cle) changees[v.nouvelle_cle] = v.nouvelle_valeur;
  const corps = { ...(v.titre !== p.titre ? { titre: v.titre } : {}), ...(Object.keys(changees).length ? { proprietes: changees } : {}) };
  if (!Object.keys(corps).length) return;
  const r = await ecrire(`/projets/${etat.projet}`, "PATCH", corps);
  if (!r) return;
  p.titre = r.titre;
  options($("#choix-projet"), etat.projets, (x) => x.id, (x) => `${x.code} — ${x.titre}`);
  $("#choix-projet").value = etat.projet;
  afficherTitreProjet();
  message(() => t("projet_modifie", { c: r.code }));
}

/** Projet › Renommer le projet… (Organiser › Renommer d'EPLAN) : son code ; le titre se change dans les propriétés. */
async function renommerProjet(p) {
  if (!p) return;
  const v = await saisir({ titre: `${t("a_renommer_projet").replace(/…$/, "")} ${p.code}`, ok: t("op_renommer"), champs: [
    { nom: "code", libelle: t("code_projet"), valeur: p.code, requis: true, motif: /^[\w.-]+$/ }],
    valider: (x) => (x.code !== p.code && etat.projets.some((q) => q.profil === p.profil && q.code === x.code) ? t("projet_existe", { c: x.code }) : null) });
  if (v === null || v.code === p.code) return;
  let r;
  try { r = await api(`/projets/${p.id}`, { method: "PATCH", body: { code: v.code } }); }
  catch (e) { message(texteRefus(e), true); return; }
  p.code = r.code;
  options($("#choix-projet"), etat.projets, (x) => x.id, (x) => `${x.code} — ${x.titre}`);
  $("#choix-projet").value = etat.projet || "";
  afficherTitreProjet();
  if (surAccueil()) afficherAccueil();
  message(() => t("projet_renomme", { c: r.code }));
}

/** Supprimer un projet (Organiser › Supprimer d'EPLAN) : bilan de ce qui disparaît, puis le code du projet retapé ;
 *  définitif, non annulable. Le projet ouvert supprimé : retour à l'accueil. */
async function supprimerProjet(p) {
  if (!p) return;
  let b;
  try { b = await api(`/projets/${p.id}/suppression`); } catch (e) { message(e.message, true); return; }
  const v = await saisir({ titre: `${t("a_supprimer_projet").replace(/…$/, "")} ${p.code}`, ok: t("supprimer"), danger: true,
    texte: t("supprimer_projet_texte", { c: p.code, t: p.titre, p: b.pages, a: b.appareils, r: b.revisions, n: b.objets }),
    champs: [{ nom: "confirmation", libelle: t("supprimer_projet_confirmation", { c: p.code }), requis: true }],
    valider: (x) => (x.confirmation.trim() === p.code ? null : t("supprimer_projet_confirmation", { c: p.code })) });
  if (v === null) return;
  try { await api(`/projets/${p.id}`, { method: "DELETE", body: { confirmation: v.confirmation.trim() } }); }
  catch (e) { message(texteRefus(e), true); return; }
  ecrireMemo("tableau.projets_recents", JSON.stringify(projetsRecents().filter((x) => x !== p.id)));
  if (p.id === etat.projet) {  // le projet ouvert n'existe plus : l'éditeur repart de l'accueil
    location.replace(location.pathname);
    return;
  }
  etat.projets = etat.projets.filter((x) => x.id !== p.id);
  options($("#choix-projet"), etat.projets, (x) => x.id, (x) => `${x.code} — ${x.titre}`);
  $("#choix-projet").value = etat.projet || "";
  if (surAccueil()) afficherAccueil();
  message(() => t("projet_supprime", { c: p.code }));
}

/** Projet › Passer au standard actif… (« Stammdaten synchronisieren » d'EPLAN) : de quelle version vers laquelle, ce
 *  qui bloquerait (cartouche, formulaire, langue absents), puis le passage. */
async function passerStandard() {
  let r;
  try { r = await api(`/projets/${etat.projet}/standard`); } catch (e) { message(e.message, true); return; }
  if (r.a_jour) { message(() => t("standard_a_jour", { v: r.vers })); return; }
  const lignes = [t("standard_passage", { de: r.de, vers: r.vers }), ...r.bloquants.map((x) => `✕ ${x}`), ...r.avertissements.map((x) => `⚠ ${x}`)];
  if (r.bloquants.length) { await saisir({ titre: t("a_passer_standard").replace(/…$/, ""), annuler: null, ok: t("fermer"), texte: lignes.join("\n") }); return; }
  if ((await saisir({ titre: t("a_passer_standard").replace(/…$/, ""), ok: t("appliquer"), texte: lignes.join("\n") })) === null) return;
  const res = await ecrire(`/projets/${etat.projet}/standard`, "POST", {});
  if (res?.applique) message(() => t("standard_passe", { v: res.vers }));
}

// Outils › Comparer des révisions : les deux états dans une fenêtre, puis la comparaison.
async function comparerDialogue() {
  const figees = (etat.schema?.nuages?.revisions || []).filter((r) => r.statut === "figee" && r.indice);
  const choix = [...figees.map((r) => ({ valeur: r.indice, libelle: r.indice })), { valeur: "", libelle: t("etat_courant") }];
  const v = await saisir({ titre: t("a_comparer"), ok: t("comparer"), champs: [
    { nom: "de", libelle: t("comparer_de"), type: "liste", options: choix, valeur: figees.at(-1)?.indice ?? "" },
    { nom: "a", libelle: t("comparer_a"), type: "liste", options: choix, valeur: "" }] });
  if (v !== null) await comparerRevisions(v.de, v.a);
}

/** Appareils (ou câbles) choisis dans la vue liste d'un navigateur : Édition › Édition en masse. */
function selectionNavigateurs() {
  const app = [...(etat.selNav.appareils || [])], cab = [...(etat.selNav.cables || [])];
  return app.length ? { ids: app, cables: false } : { ids: cab, cables: true };
}

/** Clic droit sur une fonction du panneau des appareils : représentation externe ou normale (comme EPLAN). */
async function basculerExterne(f) {
  if (f) await ecrire(`/fonctions/${f.id}/externe`, "PATCH", { externe: !f.externe });
}

/** Représentation graphique d'une fonction (case du menu contextuel) : graphique ↔ normale. */
async function basculerGraphique(f) {
  if (f) await ecrire(`/fonctions/${f.id}/representation`, "PATCH", { representation: f.graphique ? "normale" : "graphique" });
}

/** Affichage › Dégagements de montage (page d'implantation ; « Einbauabstände » de la vue d'EPLAN) : la couche des
 *  dégagements (`g.degagements` de la page) montrée ou cachée, retenu par navigateur web ; montrée par défaut. */
function basculerDegagements() {
  etat.degagements = !etat.degagements;
  ecrireMemo("tableau.degagements", etat.degagements ? "1" : "0");
  appliquerDegagements();
}

function appliquerDegagements() {
  svg()?.querySelector("g.impl g.degagements")?.toggleAttribute("hidden", !etat.degagements);
}

/** Dégagements de montage d'un appareil placé : propres au placement (vus de face avant rotation), ou ceux de l'article
 *  (case cochée). Comme EPLAN, où le dégagement est une propriété du placement reprise de l'article. */
async function reglerDegagements(o) {
  const el = svg()?.querySelector(`g.impl [data-type="implantation"][data-id="${o.id}"]`);
  if (!el) return;
  const [haut, bas, gauche, droite] = (el.dataset.degagementsSource || "0 0 0 0").split(" ");
  const propres = !!el.dataset.degagementsPropres;
  const champ = (nom, valeur) => ({ nom, libelle: t(`degagement_${nom}`), valeur: nombreSaisi(+valeur), type: "nombre" });
  const v = await saisir({ titre: t("degagements_titre", { r: el.dataset.appareil || "" }), texte: t("degagements_aide"),
                           champs: [champ("haut", haut), champ("bas", bas), champ("gauche", gauche), champ("droite", droite),
                                    { nom: "article", libelle: t("degagements_article"), type: "case", valeur: !propres }] });
  if (v === null) return;
  const corps = v.article ? { degagements: null }
    : { degagements: Object.fromEntries(["haut", "bas", "gauche", "droite"].map((k) => [k, nombre(v[k]) ?? 0])) };
  await ecrire(`/placements_implantation/${o.id}`, "PATCH", corps);
}

/** Portée d'une zone interdite : usinages (Sperrfläche de perçage), placement d'appareils (zone verrouillée d'EPLAN), ou les deux. */
function champPortee(valeur) {
  return { nom: "portee", libelle: t("portee_zone"), type: "liste", valeur,
           options: ["percage", "placement", "tout"].map((p) => ({ valeur: p, libelle: t(`portee_${p}`) })) };
}

/** Légende d'armoire d'une plaque (ou d'une porte), comme EPLAN : numéros de position à la place des repères, légende
 *  de fenêtre dessinée sur la page (position en mm réels, vide : à droite de la plaque) ou légende de page (rapport). */
async function reglerLegende(o) {
  const x = etat.implantation?.objets.find((y) => y.id === o.id) || {};
  const v = await saisir({ titre: t("legende_titre", { p: x.designation || "" }), texte: t("legende_aide"), champs: [
    { nom: "legende", libelle: t("legende_mode"), type: "liste", valeur: x.legende || "",
      options: ["", "fenetre", "page"].map((m) => ({ valeur: m, libelle: t(`legende_${m || "aucune"}`) })) },
    { nom: "x", libelle: t("legende_x"), type: "nombre", valeur: nombreSaisi(x.legende_x) },
    { nom: "y", libelle: t("legende_y"), type: "nombre", valeur: nombreSaisi(x.legende_y) }] });
  if (v === null) return;
  const n = (z) => (z === "" || z == null ? null : nombre(z));
  await ecrire(`/objets_implantation/${o.id}`, "PATCH", { legende: v.legende || null, legende_x: n(v.x), legende_y: n(v.y) });
}

const INSTALLATIONS_ARMOIRE = ["libre", "mural", "extremite_libre", "extremite_murale", "milieu_libre", "milieu_mural", "milieu_mural_couvert"];

/** Texte du bilan thermique d'un champ (lieu de montage) : puissance, échauffement, refroidissement, appareils comptés. */
function texteBilanThermique(b, detail = true) {
  const n = (v) => nombreSaisi(v);
  const l = [t("th_champ", { l: b.lieu || "—", a: b.armoire || "—", p: n(b.puissance), n: b.appareils.length })];
  if (b.t_int !== null) {
    l.push(t("th_echauffement", { s: n(b.surface), dt: n(b.echauffement), ti: n(b.t_int), te: n(b.t_ext), tm: n(b.t_int_max) }));
    if (b.refroidissement > 0) l.push(t("th_refroidir", { q: n(b.refroidissement) }));
  } else l.push(t("th_sans_dims"));
  if (b.sans_valeur.length) l.push(t("th_sans_valeur", { l: b.sans_valeur.join(", ") }));
  if (detail) for (const a of b.appareils) l.push(t("th_appareil", { r: a.repere, p: n(a.p_unitaire), q: n(a.quantite), f: n(a.facteur), w: n(a.puissance) }));
  return l.join("\n");
}

/** Conception thermique (« Thermische Auslegung » d'EPLAN Pro Panel) : sans armoire, le bilan de chaque lieu de montage ;
 *  avec l'armoire d'un lieu, son bilan et ses réglages (installation, températures, facteur de simultanéité). */
async function conceptionThermique(armoire = null) {
  if (!etat.projet) return;
  const r = await api(`/projets/${etat.projet}/thermique`);
  if (!armoire) {
    await saisir({ titre: t("thermique_titre"), annuler: null, ok: t("fermer"),
                   texte: [t("thermique_aide"), ...(r.champs.length ? r.champs.map((b) => texteBilanThermique(b)) : [t("th_aucun")])].join("\n\n") });
    return;
  }
  const b = r.champs.find((x) => x.armoire_id === armoire);
  if (!b) return;
  const v = await saisir({ titre: t("thermique_armoire_titre", { a: b.armoire }), texte: `${t("thermique_aide")}\n\n${texteBilanThermique(b, false)}`, champs: [
    { nom: "installation", libelle: t("th_installation"), type: "liste", valeur: b.installation,
      options: (r.installations || INSTALLATIONS_ARMOIRE).map((i) => ({ valeur: i, libelle: t(`th_inst_${i}`) })) },
    { nom: "t_ext", libelle: t("th_t_ext"), type: "nombre", valeur: nombreSaisi(b.t_ext) },
    { nom: "t_int_max", libelle: t("th_t_int_max"), type: "nombre", valeur: nombreSaisi(b.t_int_max) },
    { nom: "simultaneite", libelle: t("th_simultaneite"), type: "nombre", valeur: nombreSaisi(b.simultaneite) }] });
  if (v === null) return;
  const z = (x) => (x === "" ? null : nombre(x));
  await ecrire(`/objets_implantation/${armoire}`, "PATCH", { thermique: { installation: v.installation, t_ext: z(v.t_ext),
                                                                          t_int_max: z(v.t_int_max), simultaneite: z(v.simultaneite) } });
}

/** Appareil visé par un menu contextuel d'implantation (appareil placé sur la page, ou ligne du navigateur). */
function appareilImplantation(o) {
  if (o?.type === "implantation_nav") return o.ap?.id ? { id: o.ap.id, repere: o.ap.repere } : null;
  if (o?.type !== "implantation") return null;
  const ap = etat.implantation?.appareils.find((a) => a.fonctions.some((f) => f.placements.some((q) => q.id === o.id)));
  return ap ? { id: ap.id, repere: ap.repere } : null;
}

/** Facteur de simultanéité propre à un appareil (conception thermique) ; vide : celui de l'armoire. */
async function reglerSimultaneite(ap) {
  if (!ap) return;
  const r = await api(`/projets/${etat.projet}/thermique`);
  const compte = r.champs.flatMap((b) => b.appareils).find((a) => a.appareil === ap.repere && a.facteur_propre);
  const v = await saisir({ titre: t("simultaneite_titre", { r: ap.repere }), champs: [
    { nom: "f", libelle: t("simultaneite_libelle"), type: "nombre", valeur: compte ? nombreSaisi(compte.facteur) : "" }] });
  if (v === null) return;
  await ecrire(`/appareils/${ap.id}`, "PATCH", { simultaneite: v.f === "" ? null : nombre(v.f) });
}

/** Import d'appareils d'un tableur (« Gerätedaten importieren » d'EPLAN) : aperçu du fichier, schéma d'affectation des
 *  champs (proposé d'après les noms, ou gardé dans le projet), puis import ; s'il reste des conflits, rien n'est écrit
 *  sauf à écrire les lignes sans conflit. */
async function importerAppareilsTableur(fichier) {
  if (!etat.projet || !fichier) return;
  if (!etat.ecriture) { message(() => t("lecture_refusee"), true); return; }
  const format = (fichier.name.split(".").pop() || "csv").toLowerCase();
  try {
    const a = await api(`/projets/${etat.projet}/appareils_tableur/apercu?format=${encodeURIComponent(format)}&simuler=true`,
                        { method: "POST", body: fichier, type: "application/octet-stream" });
    const proprietes = ["", ...a.proprietes].map((p) => ({ valeur: p, libelle: p ? t(`ia_prop_${p}`) : t("ia_ignorer") }));
    const champs = a.champs.map((c, i) => ({ nom: `c${i}`, libelle: c, type: "liste", valeur: a.schema[c] || "", options: proprietes }));
    if (a.schemas.length) {
      champs.unshift({ nom: "schema", libelle: t("ia_schema"), type: "liste", valeur: "",
                       options: [{ valeur: "", libelle: "—" }, ...a.schemas.map((n) => ({ valeur: n }))] });
    }
    champs.push({ nom: "mettre_a_jour", libelle: t("ia_mettre_a_jour"), type: "case", valeur: false },
                { nom: "enregistrer", libelle: t("ia_enregistrer"), valeur: "" });
    const v = await saisir({ titre: t("ia_titre", { f: fichier.name }), texte: t("ia_aide", { n: a.total }), champs });
    if (v === null) return;
    const affectation = Object.fromEntries(a.champs.map((c, i) => [c, v[`c${i}`]]).filter(([, p]) => p));
    const q = new URLSearchParams({ format, mettre_a_jour: String(!!v.mettre_a_jour) });
    if (v.schema) q.set("schema", v.schema); else q.set("affectation", JSON.stringify(affectation));
    if (v.enregistrer) q.set("enregistrer", v.enregistrer);
    const envoyer = (forcer) => api(`/projets/${etat.projet}/appareils_tableur?${q}${forcer ? "&forcer=true" : ""}`,
                                    { method: "POST", body: fichier, type: "application/octet-stream" });
    let r = await envoyer(false);
    if (!r.ecrit && r.conflits.length) {
      const liste = r.conflits.slice(0, 20).map((x) => `${x.ligne} · ${x.repere || "—"}${dp()}${x.motif}`).join("\n");
      const ok = await saisir({ titre: t("ia_titre", { f: fichier.name }), texte: `${t("ia_conflits", { k: r.conflits.length })}\n\n${liste}`,
                                ok: t("ia_forcer"), champs: [] });
      if (ok === null || !r.crees.length) return;
      r = await envoyer(true);
    }
    await recharger();
    message(() => t("ia_fait", { c: r.crees.length, r: r.repris.length, k: r.conflits.length }), r.conflits.length > 0);
  } catch (e) { message(e.message, true); afficherEnLigne(); }
}

/** Article sans dimensions (dialogue « Abmessungen » d'EPLAN) : largeur × hauteur saisies, puis la pose comme un autre. */
async function saisirDimensionsPose(f) {
  const v = await saisir({ titre: t("dimensions_pose_titre", { r: f.repere }), texte: t("dimensions_pose_aide", { a: f.article || "" }),
                           champs: [{ nom: "taille", libelle: t("taille_plaque"), requis: true, motif: RE_TAILLE,
                                      valeur: lireMemo("tableau.dimensions_pose") || "50 × 80" }] });
  const m = v && lireTaille(v.taille);
  if (!m) return;
  ecrireMemo("tableau.dimensions_pose", v.taille);
  armerImplantation("fonction", f.id, f.repere, m[0], m[1], f.rang || 0, f.fixation, f.degagements, true);
}

/** Affichage › Tracés dessinés (page d'implantation) : affichage de l'éditeur, retenu par navigateur web. */
function basculerTracesPage() {
  etat.tracesPage = !etat.tracesPage;
  ecrireMemo("tableau.traces_page", etat.tracesPage ? "1" : "0");
  afficherTracesPage(etat.tracesPage);
}

function changerLangue(langue) {
  etat.langue = langue;
  ecrireMemo("tableau.langue", etat.langue);
  traduire();
  retraduireMessage();
  afficherMode();
  choisirOutil(etat.outil);
  remplirMacros();
  afficherCentreInsertion();
  etat.atelier?.retraduireAtelier?.(langue);
  // Tout ce qui porte du texte se redessine dans la nouvelle langue : panneaux (macros, rapports, révisions),
  // navigateurs, contrôles et la page elle-même.
  if (etat.schema) recharger().catch((e) => message(e.message, true));
}

// Thème de l'interface (Affichage › Thème) : clair, sombre, ou celui du système (prefers-color-scheme). Retenu par
// navigateur web (`tableau.theme`, lecture protégée) ; theme.js le pose avant le premier rendu. La page dessinée reste
// du papier blanc ; la vue 3D reprend le fond du thème.
function themeChoisi() {
  const v = lireMemo("tableau.theme");
  return v === "clair" || v === "sombre" ? v : "systeme";
}
function changerTheme(theme) {
  if (theme === "clair" || theme === "sombre") document.documentElement.dataset.theme = theme;
  else delete document.documentElement.dataset.theme;
  ecrireMemo("tableau.theme", theme);
  teinterVue3d();
  message(() => t("theme_choisi", { t: t(`theme_${theme}`) }));
}
function teinterVue3d() { etat.vue3d?.visionneuse?.teinter?.(); etat.atelier?.teinterAtelier?.(); }
// Le thème du système change (jour / nuit) alors que l'éditeur suit le système : la vue 3D suit aussi.
window.matchMedia?.("(prefers-color-scheme: dark)").addEventListener?.("change", teinterVue3d);

// Fenêtre : panneaux gauche et droit montrés ou masqués (retenu par navigateur web), sections du panneau gauche.
function montrerPanneau(cote, oui, retenir = true) {
  const el = $(`#${cote}`);
  $(`#poignee-${cote}`).hidden = !oui;
  $(`#rouvrir-${cote}`).hidden = oui;
  if (el.hidden === !oui) return;
  // Le focus était dans le panneau replié : il passe au bouton qui le rouvre.
  const focus = !oui && el.contains(document.activeElement);
  el.hidden = !oui;
  if (retenir) ecrireMemo(`tableau.panneau_${cote}`, oui ? "1" : "0");
  if (focus) $(`#rouvrir-${cote}`).focus();
  appliquerVue();
}

/** Fenêtre › Réinitialiser la disposition : panneaux montrés à leur largeur, onglet Projet, sections dépliées. */
function reinitialiserDisposition() {
  ecrireMemo("tableau.disposition", "{}");
  montrerPanneau("gauche", true);
  montrerPanneau("droite", true);
  appliquerDisposition();
  for (const n of NAVIGATEURS) $(n.details).open = false;
  for (const v of document.querySelectorAll(".volet")) v.scrollTop = 0;
}

// Aide › Raccourcis clavier : tirés du registre (touche et libellé traduits), par menu.
function montrerRaccourcis() {
  const corps = $("#raccourcis-corps");
  corps.replaceChildren();
  const p = document.createElement("p");
  p.className = "em-aide";
  p.textContent = t("raccourcis_aide");
  corps.append(p);
  const table = document.createElement("table");
  table.className = "liste";
  const ligne = (touche, texte, entete = false) => {
    const tr = document.createElement("tr");
    for (const [i, v] of [touche, texte].entries()) {
      const c = document.createElement(entete ? "th" : "td");
      if (i === 0 && !entete) { const k = document.createElement("kbd"); k.textContent = v; c.append(k); } else c.textContent = v;
      tr.append(c);
    }
    return tr;
  };
  table.append(ligne(t("raccourci_touche"), t("raccourci_action"), true));
  table.append(ligne("Alt, F10", t("raccourci_menus")), ligne(texteTouche("Escape"), t("raccourci_echap")),
               ligne(`${texteTouche("Shift")}+F10, ${t("touche_menu")}`, t("raccourci_contextuel")),
               ligne(`${texteTouche("Shift")}+${t("raccourci_clic")}`, t("raccourci_selection_multiple")));
  const vus = new Set();
  for (const id of [...idsDesMenus(), ...Object.keys(ACTIONS)]) {
    const a = ACTIONS[id];
    if (vus.has(id) || !a?.touche || !a.faire || (!a.contexte && !etatAction(a).visible)) continue;  // pas les fonctions à venir (Ctrl+Z…)
    vus.add(id);
    table.append(ligne([a.touche, ...(a.autres || [])].map(texteTouche).join(" · "), t(a.cle)));
  }
  corps.append(table);
  $("#raccourcis").showModal();
}

// Aide › Guide d'utilisation (F1) : le guide (docs/guide) rendu par l'API sous /guide/, dans un nouvel onglet, dans la
// langue de l'interface pour ce qui l'entoure. Une fenêtre ouverte (ou la vue 3D, les usinages) mène à son chapitre ;
// le bouton « ? » de l'en-tête de ces fenêtres aussi. Les ancres sont vérifiées par tests/test_guide.py.
const AIDE_FENETRES = {
  "nouvel-appareil": "04-symboles-et-appareils#creer-un-appareil",
  structures: "03-projets-et-pages#reperes-de-structure",
  revisions: "14-revisions-et-travail-a-plusieurs#revisions-du-projet",
  rapports: "09-rapports-et-nomenclatures#ajouter-un-rapport",
  bornier: "06-bornes-cables-fiches#borniers-et-bornes",
  "edition-masse": "04-symboles-et-appareils#modifier-plusieurs-appareils-a-la-fois",
  fiche: "06-bornes-cables-fiches#fiches-connecteurs",
  automate: "04-symboles-et-appareils#automates",
  accessoires: "10-implantation-3d-fabrication#poser-l-armoire-la-plaque-les-rails",
  "macro-creee": "07-macros#creer-une-macro",
  comparaison: "14-revisions-et-travail-a-plusieurs#comparer-deux-revisions",
  commentaires: "14-revisions-et-travail-a-plusieurs#commentaires-de-relecture",
  conflit: "14-revisions-et-travail-a-plusieurs#travailler-a-plusieurs",
  admin: "15-droits#gerer-depuis-l-editeur",
  raccourcis: "02-ecran#raccourcis-clavier",
  "vue-3d": "10-implantation-3d-fabrication#vue-3d",
  atelier: "19-atelier-articles",
  "vue-usinages": "10-implantation-3d-fabrication#usinages-et-plan-de-percage",
};

/** Chapitre du guide de ce qui est ouvert : fenêtre modale, puis vue 3D ou usinages ; sinon le sommaire (""). */
function chapitreAide() {
  const ouverte = [...document.querySelectorAll("dialog[open]")].pop();
  if (ouverte) return AIDE_FENETRES[ouverte.id] || "";
  for (const id of ["vue-3d", "vue-usinages"]) if ($(`#${id}`) && !$(`#${id}`).hidden) return AIDE_FENETRES[id];
  return "";
}

function ouvrirGuide(chapitre = "") {
  const [page, ancre] = chapitre.split("#");
  window.open(`/guide/${page || ""}?langue=${etat.langue}${ancre ? `#${ancre}` : ""}`, "_blank", "noopener");
}

/** Bouton « ? » dans l'en-tête des fenêtres décrites par le guide (libellé posé par `traduire`). */
function poserAidesFenetres() {
  for (const [id, chapitre] of Object.entries(AIDE_FENETRES)) {
    const tete = document.querySelector(`dialog#${id} header, section#${id} > header`);
    if (!tete || tete.querySelector(".aide-fenetre")) continue;
    const b = document.createElement("button");
    b.type = "button";
    b.className = "aide-fenetre discret";
    b.textContent = "?";
    b.dataset.tLabel = "aide_fenetre";
    b.onclick = () => ouvrirGuide(chapitre);
    const fermer = tete.querySelector(".dialogue-fermer, [id$='-fermer']");
    if (fermer) tete.insertBefore(b, fermer); else tete.append(b);
  }
}
poserAidesFenetres();

async function aPropos() {
  let v = "";
  try { v = (await api("/sante")).version || ""; } catch { /* serveur ancien : sans numéro */ }
  await saisir({ titre: t("a_a_propos"), texte: t("a_propos_texte", { v }), annuler: null, ok: t("fermer") });
}

// --- composant menu (barre de menus, sous-menus ; menus contextuels à l'étape 5) ------------------------------
// HTML et ARIA (menubar, menu, menuitem, menuitemcheckbox, menuitemradio), sans bibliothèque. Un seul hôte (#menus)
// porte la pile des menus ouverts. Clic : ouvre ; survol : passe d'un menu à l'autre quand un menu est ouvert ;
// Alt ou F10 : focus sur la barre ; flèches, Origine, Fin, initiale, Entrée, Espace, Échap, Tab.

const menus = { pile: [], barre: null, retour: null, minuteur: 0 };

/** Ids du registre présents dans la barre de menus (pour la recherche et la fenêtre des raccourcis). */
function idsDesMenus() {
  const ids = [];
  const parcourir = (entrees) => {
    for (const e of typeof entrees === "function" ? [] : entrees) {
      if (typeof e === "string" && e !== "|") ids.push(e);
      else if (e?.sous && typeof e.sous !== "function") parcourir(e.sous);
    }
  };
  for (const m of MENUS) parcourir(m.entrees);
  return ids;
}

/** Chemin « Fichier › Exporter » de chaque id du registre dans la barre (sous-titre des résultats de recherche). */
function cheminsDesMenus() {
  const chemins = {};
  const parcourir = (entrees, chemin) => {
    for (const e of entrees) {
      if (typeof e === "string" && e !== "|") chemins[e] ||= chemin;
      else if (e?.sous && typeof e.sous !== "function") parcourir(e.sous, [...chemin, e.cle]);
    }
  };
  for (const m of MENUS) parcourir(m.entrees, [m.cle]);
  return chemins;
}

/** Entrée de menu prête à dessiner : action du registre, sous-menu ou entrée calculée. */
function decrireEntree(e, objet) {
  if (e === "|") return { separateur: true };
  if (typeof e === "string") {
    const a = ACTIONS[e];
    const s = etatAction(a, objet);
    if (!s.visible) return null;
    return { libelle: nomAction(a, objet), touche: texteTouche(a.touche), actif: s.actif, raison: s.raison || (a.titre ? t(a.titre) : ""),
             coche: a.coche ? !!a.coche(objet) : undefined, radio: !!a.groupe, id: e, danger: !!a.danger, faire: () => executer(e, objet) };
  }
  if (e.sous) {
    if (e.visible && !e.visible(objet)) return null;
    const s = e.actif && !e.actif(objet) ? t(e.raison || "r_indisponible") : null;
    return { libelle: t(e.cle), sous: e.sous, actif: !s, raison: s || "" };
  }
  return { libelle: e.libelle, actif: e.actif !== false && !!e.faire, raison: e.raison || "", coche: e.coche, radio: !!e.groupe,
           detail: e.detail || "", mono: !!e.mono, danger: !!e.danger, faire: e.faire };
}

/** Ouvre un menu (niveau `niveau` de la pile) près de `ancre` (élément ou { x, y }). `focus` : "premier", "dernier"
 *  ou rien (souris). Rend l'élément du menu. */
function ouvrirMenu(entrees, ancre, { niveau = 0, etiquette = "", focus = null, objet = null, entete = null, contexte = false } = {}) {
  fermerMenus(niveau);
  const hote = $("#menus");
  // Menu ouvert dans une fenêtre modale (bornier…) : le reste de la page y est inerte, l'hôte des menus passe dedans.
  const modale = [...document.querySelectorAll("dialog[open]")].at(-1) || document.body;
  if (niveau === 0 && hote.parentElement !== modale) modale.append(hote);
  hote.hidden = false;
  const m = document.createElement("div");
  m.className = "menu" + (contexte ? " menu-contextuel" : "");
  m.setAttribute("role", "menu");
  m.tabIndex = -1;
  if (etiquette) m.setAttribute("aria-label", etiquette);
  const liste = (typeof entrees === "function" ? entrees(objet) : entrees).map((e) => decrireEntree(e, objet)).filter(Boolean);
  // Séparateurs : ni en tête, ni en fin, ni deux à la suite (entrées absentes : droits, mode de connexion).
  const propre = liste.filter((e, i) => !e.separateur || (i > 0 && i < liste.length - 1 && !liste[i - 1].separateur));
  while (propre.at(-1)?.separateur) propre.pop();
  while (propre[0]?.separateur) propre.shift();
  // Menu contextuel (§ 5) : l'objet visé en tête, en gris ; l'action principale (la première) en gras.
  if (entete) {
    const h = document.createElement("div");
    h.className = "menu-entete";
    h.setAttribute("role", "presentation");
    const a = document.createElement("span");
    a.className = "menu-entete-titre" + (entete.mono === false ? "" : " mono");
    a.textContent = entete.titre || "";
    h.append(a);
    if (entete.sous) {
      const b = document.createElement("span");
      b.className = "menu-entete-sous";
      b.textContent = entete.sous;
      h.append(b);
    }
    const s = document.createElement("div");
    s.className = "menu-sep";
    s.setAttribute("role", "separator");
    m.append(h, s);
  }
  if (contexte) {
    const premiere = propre.find((e) => !e.separateur && !e.sous && e.coche === undefined);
    if (premiere) premiere.principale = true;
  }
  const avecCoche = propre.some((e) => e.coche !== undefined);
  for (const e of propre) {
    if (e.separateur) {
      const s = document.createElement("div");
      s.className = "menu-sep";
      s.setAttribute("role", "separator");
      m.append(s);
      continue;
    }
    const it = document.createElement("div");
    it.className = "menu-entree" + (e.principale ? " principale" : "") + (e.danger ? " danger" : "");
    it.tabIndex = -1;
    it.setAttribute("role", e.coche === undefined ? "menuitem" : e.radio ? "menuitemradio" : "menuitemcheckbox");
    if (e.coche !== undefined) it.setAttribute("aria-checked", String(!!e.coche));
    if (!e.actif) it.setAttribute("aria-disabled", "true");
    if (e.raison) it.title = e.raison;
    if (e.id) it.dataset.action = e.id;
    const coche = document.createElement("span");
    coche.className = "menu-coche";
    coche.setAttribute("aria-hidden", "true");
    coche.textContent = e.coche ? (e.radio ? "●" : "✓") : "";
    const libelle = document.createElement("span");
    libelle.className = "menu-libelle";
    libelle.textContent = e.libelle;
    if (e.mono) libelle.classList.add("mono");
    const fin = document.createElement("span");
    fin.className = e.sous ? "menu-fleche" : "menu-touche";
    fin.setAttribute("aria-hidden", "true");
    fin.textContent = e.sous ? "›" : e.touche || e.detail || "";
    if (e.touche) it.setAttribute("aria-keyshortcuts", e.touche);
    else if (e.detail) it.setAttribute("aria-label", `${e.libelle} ${e.detail}`);
    if (avecCoche) it.append(coche);
    it.append(libelle, fin);
    if (e.sous) {
      it.setAttribute("aria-haspopup", "menu");
      it.setAttribute("aria-expanded", "false");
    }
    it._entree = e;
    it.addEventListener("pointerenter", () => survolerEntree(it, niveau));
    it.addEventListener("click", (ev) => { ev.stopPropagation(); activerEntree(it, niveau, false); });
    m.append(it);
  }
  m.addEventListener("keydown", (ev) => toucheMenu(ev, niveau));
  hote.append(m);
  menus.pile[niveau] = { el: m, ancre: ancre instanceof Element ? ancre : null, objet };
  placerMenu(m, ancre, niveau);
  const items = entreesDe(m);
  if (focus === "premier") items[0]?.focus();
  else if (focus === "dernier") items.at(-1)?.focus();
  else m.focus({ preventScroll: true });
  return m;
}

function entreesDe(m) { return [...m.querySelectorAll(":scope > .menu-entree")]; }

/** Sous le bouton de la barre ; à droite de l'entrée d'un sous-menu (à gauche s'il déborde) ; toujours dans la fenêtre. */
function placerMenu(m, ancre, niveau) {
  const marge = 6, l = innerWidth, h = innerHeight;
  m.style.maxHeight = `${h - 2 * marge}px`;
  const r = m.getBoundingClientRect();
  let x, y;
  if (ancre instanceof Element) {
    const a = ancre.getBoundingClientRect();
    if (niveau === 0) { x = a.left; y = a.top > h / 2 && a.bottom + r.height + marge > h ? a.top - r.height - 2 : a.bottom + 2; } else {
      x = a.right - 2;
      y = a.top - 5;
      if (x + r.width > l - marge) x = a.left - r.width + 2;
    }
  } else {
    // Menu contextuel au pointeur : à droite et en dessous, retourné à gauche ou au-dessus près d'un bord.
    x = ancre.x + 2 + r.width > l - marge && ancre.x - r.width - 2 >= marge ? ancre.x - r.width - 2 : ancre.x + 2;
    y = ancre.y + 2 + r.height > h - marge && ancre.y - r.height - 2 >= marge ? ancre.y - r.height - 2 : ancre.y + 2;
  }
  x = Math.max(marge, Math.min(x, l - r.width - marge));
  y = Math.max(marge, Math.min(y, h - r.height - marge));
  m.style.left = `${Math.round(x)}px`;
  m.style.top = `${Math.round(y)}px`;
}

/** Ferme les menus à partir du niveau `niveau` (tous par défaut) ; `rendreFocus` : le focus revient où il était. */
function fermerMenus(niveau = 0, rendreFocus = false) {
  clearTimeout(menus.minuteur);
  while (menus.pile.length > niveau) {
    const n = menus.pile.pop();
    n?.el.remove();
    n?.ancre?.setAttribute("aria-expanded", "false");
  }
  if (niveau === 0) {
    $("#menus").hidden = true;
    if (menus.barre !== null) {
      for (const b of $("#barre-menus").children) b.classList.remove("ouvert");
      menus.barre = null;
    }
    if (rendreFocus) {
      const r = menus.retour;
      menus.retour = null;
      if (r?.isConnected && r !== document.body) r.focus({ preventScroll: true }); else document.activeElement?.blur?.();
    }
  }
}

function ouvrirSousMenu(it, niveau, focus) {
  const e = it._entree;
  if (!e.sous || !e.actif) return;
  if (menus.pile[niveau + 1]?.ancre === it) {
    if (focus) entreesDe(menus.pile[niveau + 1].el)[0]?.focus();
    return;
  }
  ouvrirMenu(e.sous, it, { niveau: niveau + 1, etiquette: e.libelle, focus: focus ? "premier" : null, objet: menus.pile[niveau]?.objet });
  it.setAttribute("aria-expanded", "true");
  if (!focus) it.focus({ preventScroll: true });
}

function survolerEntree(it, niveau) {
  it.focus({ preventScroll: true });
  clearTimeout(menus.minuteur);
  menus.minuteur = setTimeout(() => {
    if (!it.isConnected) return;
    if (it._entree.sous) ouvrirSousMenu(it, niveau, false);
    else fermerMenus(niveau + 1);
  }, it._entree.sous ? 160 : 250);
}

function activerEntree(it, niveau, clavier) {
  const e = it._entree;
  if (!e.actif) { if (clavier && e.raison) message(e.raison, true); return; }
  if (e.sous) { ouvrirSousMenu(it, niveau, true); return; }
  fermerMenus(0, true);
  e.faire();
}

function toucheMenu(ev, niveau) {
  const m = menus.pile[niveau]?.el;
  if (!m) return;
  const items = entreesDe(m);
  const i = items.indexOf(document.activeElement);
  const aller = (j) => items[(j + items.length) % items.length]?.focus();
  const k = ev.key;
  let fait = true;
  if (k === "ArrowDown") aller(i + 1);
  else if (k === "ArrowUp") aller(i < 0 ? -1 : i - 1);
  else if (k === "Home") aller(0);
  else if (k === "End") aller(-1);
  else if (k === "ArrowRight") {
    if (i >= 0 && items[i]._entree.sous) ouvrirSousMenu(items[i], niveau, true);
    else if (menus.barre !== null) changerMenuBarre(1, true);
  } else if (k === "ArrowLeft") {
    if (niveau > 0) { const a = menus.pile[niveau].ancre; fermerMenus(niveau); a?.focus(); }
    else if (menus.barre !== null) changerMenuBarre(-1, true);
  } else if (k === "Enter" || k === " ") { if (i >= 0) activerEntree(items[i], niveau, true); }
  else if (k === "Escape") {
    if (niveau > 0) { const a = menus.pile[niveau].ancre; fermerMenus(niveau); a?.focus(); }
    else if (menus.barre !== null) { const b = $("#barre-menus").children[menus.barre]; fermerMenus(0); b.focus(); }
    else fermerMenus(0, true);
  } else if (k === "Tab" || k === "Alt" || k === "F10") fermerMenus(0, true);
  else if (k.length === 1 && /\S/.test(k) && !ev.ctrlKey && !ev.metaKey && !ev.altKey) {
    // initiale : l'entrée suivante qui commence par cette lettre
    const n = items.length, c = k.toLocaleLowerCase();
    for (let d = 1; d <= n; d++) {
      const it = items[(i + d + n) % n];
      if (it.querySelector(".menu-libelle").textContent.trim().toLocaleLowerCase().startsWith(c)) { it.focus(); break; }
    }
  } else fait = false;
  if (fait) ev.preventDefault();
  ev.stopPropagation();  // un menu ouvert garde le clavier : ni outil, ni Suppr sur la page
}

// Barre de menus : boutons construits depuis MENUS (libellés par `data-t`), un seul arrêt de tabulation (roving).
function construireBarreMenus() {
  const nav = $("#barre-menus");
  nav.replaceChildren(...MENUS.map((m, i) => {
    const b = document.createElement("button");
    b.type = "button";
    b.id = `menu-${m.cle}`;
    b.dataset.t = m.cle;
    b.textContent = t(m.cle);
    b.tabIndex = i ? -1 : 0;
    b.setAttribute("role", "menuitem");
    b.setAttribute("aria-haspopup", "menu");
    b.setAttribute("aria-expanded", "false");
    b.addEventListener("pointerdown", (ev) => {
      if (ev.button !== 0) return;
      ev.preventDefault();  // le focus est donné par ouvrirMenuBarre, sans perdre celui à rendre
      if (menus.barre === i) fermerMenus(0, true); else ouvrirMenuBarre(i, null);
    });
    b.addEventListener("click", (ev) => { if (ev.detail === 0) (menus.barre === i ? fermerMenus(0, true) : ouvrirMenuBarre(i, "premier")); });
    b.addEventListener("pointerenter", () => { if (menus.barre !== null && menus.barre !== i) ouvrirMenuBarre(i, null); });
    b.addEventListener("keydown", (ev) => toucheBarre(ev, i));
    return b;
  }));
}

function ouvrirMenuBarre(i, focus) {
  const boutons = [...$("#barre-menus").children];
  if (menus.barre === null && !boutons.includes(document.activeElement) && !document.activeElement?.closest?.("#menus")) {
    menus.retour = document.activeElement;
  }
  const b = boutons[i];
  for (const x of boutons) x.tabIndex = x === b ? 0 : -1;
  b.focus({ preventScroll: true });
  ouvrirMenu(MENUS[i].entrees, b, { etiquette: t(MENUS[i].cle), focus: focus || null });  // ferme le menu ouvert
  menus.barre = i;
  for (const x of boutons) x.classList.toggle("ouvert", x === b);
  b.setAttribute("aria-expanded", "true");
  if (!focus) b.focus({ preventScroll: true });
}

function changerMenuBarre(sens, focus) {
  const n = MENUS.length, boutons = [...$("#barre-menus").children];
  let i = menus.barre ?? 0;
  do i = (i + sens + n) % n; while (boutons[i].hidden && i !== menus.barre);
  ouvrirMenuBarre(i, focus ? "premier" : null);
}

function toucheBarre(ev, i) {
  const tous = [...$("#barre-menus").children];
  const boutons = tous.filter((b) => !b.hidden), n = boutons.length;  // menus masqués (accueil) sautés
  const k = ev.key;
  i = boutons.indexOf(tous[i]);
  const allerA = (j) => {
    j = (j + n) % n;
    if (menus.barre !== null) { ouvrirMenuBarre(tous.indexOf(boutons[j]), null); return; }
    for (const x of tous) x.tabIndex = -1;
    boutons[j].tabIndex = 0;
    boutons[j].focus();
  };
  let fait = true;
  if (k === "ArrowRight") allerA(i + 1);
  else if (k === "ArrowLeft") allerA(i - 1);
  else if (k === "Home") allerA(0);
  else if (k === "End") allerA(n - 1);
  else if (k === "ArrowDown" || k === "Enter" || k === " ") ouvrirMenuBarre(tous.indexOf(boutons[i]), "premier");
  else if (k === "ArrowUp") ouvrirMenuBarre(tous.indexOf(boutons[i]), "dernier");
  else if (k === "Escape" || k === "Alt" || k === "F10") { if (menus.barre !== null && k === "Escape") fermerMenus(0); else quitterBarreMenus(); }
  else if (k === "Tab") { fermerMenus(0); fait = false; }
  else if (k.length === 1 && /\S/.test(k) && !ev.ctrlKey && !ev.metaKey && !ev.altKey) {
    // initiale : le menu qui commence par cette lettre (« F » : Fichier)
    const c = k.toLocaleLowerCase();
    for (let d = 1; d <= n; d++) {
      const j = (i + d) % n;
      if (boutons[j].textContent.toLocaleLowerCase().startsWith(c)) { allerA(j); break; }
    }
  } else fait = false;
  if (fait) ev.preventDefault();
  if (k !== "Tab") ev.stopPropagation();  // la barre garde le clavier : pas d'outil choisi par une lettre
}

function entrerBarreMenus() {
  const boutons = [...$("#barre-menus").children].filter((b) => !b.hidden);
  if (!boutons.length) return;
  fermerMenus(0);
  if (!boutons.includes(document.activeElement)) menus.retour = document.activeElement;
  const b = boutons.find((x) => x.tabIndex === 0) || boutons[0];
  for (const x of $("#barre-menus").children) x.tabIndex = x === b ? 0 : -1;
  b.focus();
}

function quitterBarreMenus() {
  fermerMenus(0);
  const r = menus.retour;
  menus.retour = null;
  if (r?.isConnected && r !== document.body) r.focus(); else document.activeElement?.blur?.();
}

// --- recherche (Ctrl+K) : commandes du registre par leur libellé traduit, pages, repères ------------------------

const sansAccents = (s) => s.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();

function resultatsRecherche(q) {
  const n = sansAccents(q.trim());
  if (!n) return [];
  const mots = n.split(/\s+/);
  const trouve = (texte) => { const x = sansAccents(texte); return mots.every((m) => x.includes(m)) ? (x.startsWith(mots[0]) ? 0 : 1) : -1; };
  const chemins = cheminsDesMenus();
  const res = [];
  for (const [id, a] of Object.entries(ACTIONS)) {
    if (a.contexte) continue;
    const s = etatAction(a);
    if (!s.visible) continue;
    const libelle = t(a.cle).replace(/…$/, "");
    const chemin = (chemins[id] || []).map((c) => t(c)).join(" › ");
    if (trouve(`${libelle} ${chemin}`) < 0) continue;  // « exporter pdf » : le chemin du menu compte aussi
    res.push({ rang: trouve(libelle) === 0 ? 0 : 1, libelle: t(a.cle), detail: chemin, touche: texteTouche(a.touche),
               actif: s.actif, raison: s.raison, faire: () => executer(id) });
  }
  for (const p of etat.schema?.pages || []) {
    const libelle = `${p.nom_complet}${p.nom ? " — " + p.nom : ""}`;
    const rang = trouve(libelle);
    if (rang >= 0) res.push({ rang: rang + 2, libelle, detail: t("page"), actif: true, faire: () => choisirPage(p.id) });
  }
  for (const p of etat.projets || []) {  // projets (écran d'accueil, ou un autre projet) : par code, titre, profil
    if (!p.code) continue;
    const libelle = `${p.code} — ${p.titre}`;
    const rang = trouve(`${libelle} ${p.profil || ""}`);
    if (rang >= 0) res.push({ rang: rang + (etat.schema ? 3 : 0), libelle, detail: t("recherche_projet", { p: p.profil || "" }),
                              actif: true, faire: () => ouvrirDepuisAccueil(p.id) });
  }
  // Appareils : chacun mène à sa fonction principale (sinon à sa première représentation), comme un renvoi croisé ;
  // « -K1 » trouve -K1 en tête, puis -K10, -K11… (six au plus, le filtre du navigateur en dessous montre le reste)
  const appareils = [];
  for (const a of etat.schema?.appareils || []) {
    const rang = trouve(`${a.identifiant || a.repere} ${a.repere} ${a.libelle || ""}`);
    if (rang < 0) continue;
    const exact = [a.identifiant, a.repere].some((x) => x && sansAccents(x) === n);
    const fonctions = a.fonctions || [];
    const pl = [...fonctions.filter((f) => f.principale), ...fonctions].flatMap((f) => f.placements || [])[0];
    const page = pl && etat.schema.pages.find((x) => x.id === pl.page);
    appareils.push({ rang: exact ? 0 : rang + 2, libelle: `${a.repere}${a.libelle ? " — " + a.libelle : ""}`,
                     detail: t("recherche_appareil", { p: page ? page.nom_complet : t("non_place") }),
                     actif: !!page, raison: t("non_place"), faire: () => allerRepresentation(pl) });
  }
  res.push(...appareils.sort((a, b) => a.rang - b.rang || a.libelle.localeCompare(b.libelle, undefined, { numeric: true })).slice(0, 6));
  // Repère : filtre le navigateur d'appareils (une seule entrée, après les commandes et les pages)
  if ((etat.schema?.appareils || []).some((a) => sansAccents(`${a.repere} ${a.libelle || ""}`).includes(n))) {
    res.push({ rang: 4, libelle: t("recherche_filtrer", { f: q.trim() }), detail: t("appareils"), actif: true,
               faire: () => { montrerPanneau("gauche", true); ecrireReglages("appareils", { vue: "arbre" }); marquerVues();
                              $("#filtre").value = q.trim(); afficherAppareils(); } });
  }
  return res.sort((a, b) => a.rang - b.rang || !a.actif - !b.actif).slice(0, 12);
}

const recherche = { resultats: [], choisi: -1 };

function afficherRecherche() {
  const champ = $("#recherche"), ul = $("#recherche-liste");
  recherche.resultats = resultatsRecherche(champ.value);
  recherche.choisi = recherche.resultats.findIndex((r) => r.actif);
  ul.replaceChildren();
  if (!champ.value.trim()) { fermerRecherche(); return; }
  if (!recherche.resultats.length) {
    const li = document.createElement("li");
    li.className = "vide";
    li.textContent = t("recherche_aucun");
    ul.append(li);
  }
  recherche.resultats.forEach((r, i) => {
    const li = document.createElement("li");
    li.id = `recherche-${i}`;
    li.setAttribute("role", "option");
    if (!r.actif) { li.setAttribute("aria-disabled", "true"); li.title = r.raison || ""; }
    li.innerHTML = '<span class="r-libelle"></span><span class="r-detail"></span><kbd></kbd>';
    li.children[0].textContent = r.libelle;
    li.children[1].textContent = r.detail || "";
    li.children[2].textContent = r.touche || "";
    if (!r.touche) li.children[2].remove();
    li.addEventListener("pointerdown", (ev) => ev.preventDefault());
    li.addEventListener("click", () => choisirRecherche(i));
    li.addEventListener("pointermove", () => { if (r.actif && recherche.choisi !== i) { recherche.choisi = i; marquerRecherche(); } });
    ul.append(li);
  });
  ul.hidden = false;
  champ.setAttribute("aria-expanded", "true");
  marquerRecherche();
}

function marquerRecherche() {
  const champ = $("#recherche");
  for (const li of $("#recherche-liste").children) li.setAttribute("aria-selected", String(li.id === `recherche-${recherche.choisi}`));
  if (recherche.choisi >= 0) {
    champ.setAttribute("aria-activedescendant", `recherche-${recherche.choisi}`);
    $(`#recherche-${recherche.choisi}`)?.scrollIntoView({ block: "nearest" });
  } else champ.removeAttribute("aria-activedescendant");
}

function fermerRecherche() {
  $("#recherche-liste").hidden = true;
  $("#recherche").setAttribute("aria-expanded", "false");
  $("#recherche").removeAttribute("aria-activedescendant");
}

function choisirRecherche(i) {
  const r = recherche.resultats[i];
  if (!r) return;
  if (!r.actif) { message(r.raison, true); return; }
  const champ = $("#recherche");
  champ.value = "";
  fermerRecherche();
  const retour = recherche.retour;
  recherche.retour = null;
  if (retour?.isConnected && retour !== document.body) retour.focus({ preventScroll: true }); else champ.blur();
  r.faire();
}

function ouvrirRecherche() {
  const champ = $("#recherche");
  if (document.activeElement !== champ) recherche.retour = document.activeElement;
  champ.focus();
  champ.select();
  if (champ.value.trim()) afficherRecherche();
}

function toucheRecherche(ev) {
  const n = recherche.resultats.length;
  const aller = (sens) => {
    if (!n) return;
    let j = recherche.choisi;
    for (let k = 0; k < n; k++) {
      j = (j + sens + n) % n;
      if (recherche.resultats[j].actif) break;
    }
    recherche.choisi = j;
    marquerRecherche();
  };
  if (ev.key === "ArrowDown") { ev.preventDefault(); if ($("#recherche-liste").hidden) afficherRecherche(); else aller(1); }
  else if (ev.key === "ArrowUp") { ev.preventDefault(); aller(-1); }
  else if (ev.key === "Enter") { ev.preventDefault(); if (recherche.choisi >= 0) choisirRecherche(recherche.choisi); }
  else if (ev.key === "Escape") {
    ev.preventDefault();
    if (!$("#recherche-liste").hidden) { fermerRecherche(); return; }
    ev.target.value = "";
    const r = recherche.retour;
    recherche.retour = null;
    if (r?.isConnected && r !== document.body) r.focus(); else ev.target.blur();
  }
}

function traduire() {
  document.documentElement.lang = etat.langue;
  document.title = t("titre_document");
  for (const el of document.querySelectorAll("[data-t]")) el.textContent = t(el.dataset.t);
  for (const el of document.querySelectorAll("[data-t-title]")) el.title = t(el.dataset.tTitle);
  for (const el of document.querySelectorAll("[data-t-label]")) el.setAttribute("aria-label", t(el.dataset.tLabel));
  for (const el of document.querySelectorAll(".aide-fenetre")) el.dataset.bulle = t("aide_fenetre");
  fermerMenus();
  $("#barre-menus").setAttribute("aria-label", t("menu_principal"));
  $("#barre-etat").setAttribute("aria-label", t("barre_etat"));
  $("#onglets-gauche").setAttribute("aria-label", t("panneau_gauche_nom"));
  for (const cote of ["gauche", "droite"]) $(`#poignee-${cote}`).setAttribute("aria-label", t(`poignee_${cote}`));
  $("#recherche").placeholder = t("recherche_indication");
  $("#recherche").setAttribute("aria-label", t("a_rechercher"));
  $("#recherche-liste").setAttribute("aria-label", t("a_rechercher"));
  $("#recherche-touche").textContent = texteTouche(ACTIONS.rechercher.touche);
  // Boutons des barres et des panneaux : libellé de l'action du registre pour les lecteurs d'écran (« ◀ », icône)
  // et en info-bulle (maison pour un bouton à icône). La barre d'outils et les vues du projet posent les leurs.
  for (const b of document.querySelectorAll("[data-action]")) {
    if (b.closest("#barre-outils, #vues-projet")) continue;
    const a = ACTIONS[b.dataset.action];
    if (!b.dataset.t) b.setAttribute("aria-label", t(a.cle));
    if (b.dataset.icone) { b.innerHTML = icone(b.dataset.icone, 18); poserBulle(b, b.dataset.action); }
    else if (!b.dataset.tTitle) b.title = [t(a.cle), texteTouche(a.touche)].filter(Boolean).join(" · ");
  }
  $("#filtre").placeholder = t("filtre_exemple");
  $("#na-article").placeholder = "volta:RL-24-1W";
  rafraichirBarres();
  afficherArbrePages();
  afficherVuesProjet();
  afficherProprietes();
  afficherOnglets();
  afficherResultats();
  afficherTitreProjet();
  afficherAccueil();
  afficherEtatAccueil();
  $("#accueil-filtre").placeholder = t("accueil_filtrer");
}

// --- barre d'outils à icônes (étape 3) ---------------------------------------------------------------------------
// Construite depuis BARRES_OUTILS selon le type de page, refaite quand le type, la langue ou le mode change ; l'état
// des boutons (grisé, enfoncé) suit le registre (`etatAction`). Un seul arrêt de tabulation (`role="toolbar"`), puis
// flèches, Origine, Fin. Info-bulle maison : libellé, touche, raison d'une action grisée.

/** Icône `nom` (ICONES) en SVG au trait, décorative : le bouton porte son nom (`aria-label`). */
function icone(nom, taille = 20) {
  return `<svg class="icone" viewBox="0 0 24 24" width="${taille}" height="${taille}" aria-hidden="true" focusable="false">${ICONES[nom] || ""}</svg>`;
}

/** État vide (aucun constat, rien de sélectionné…) : une icône dans un rond, un titre, un mot d'aide. */
function etatVide(nomIcone, titre, aide = "", balise = "div", classe = "") {
  const el = document.createElement(balise);
  el.className = `etat-vide${classe ? " " + classe : ""}`;
  el.innerHTML = `<span class="etat-vide-icone">${icone(nomIcone, 20)}</span><strong></strong>${aide ? "<span></span>" : ""}`;
  el.querySelector("strong").textContent = titre;
  if (aide) el.querySelector("span:last-child").textContent = aide;
  return el;
}

/** Barre de la page ouverte : schéma, implantation, rapport (page générée), garde (dessin libre seulement). */
function typeBarre(p = pageCourante()) {
  if (!p) return "schema";
  if (p.rapport || p.type === "rapport") return "rapport";
  return ["implantation", "garde"].includes(p.type) ? p.type : "schema";
}

/** Libellé, touche et raison d'une action posés sur un élément : son nom accessible et son info-bulle. */
function poserBulle(el, id, { nom = true } = {}) {
  const a = ACTIONS[id], e = etatAction(a);
  if (nom) el.setAttribute("aria-label", nomAction(a));
  el.dataset.bulle = nomAction(a);
  if (a.touche) { el.dataset.bulleTouche = texteTouche(a.touche); el.setAttribute("aria-keyshortcuts", a.touche); }
  else { delete el.dataset.bulleTouche; el.removeAttribute("aria-keyshortcuts"); }
  const raison = !e.actif ? e.raison : a.titre ? t(a.titre) : "";
  if (raison) el.dataset.bulleRaison = raison; else delete el.dataset.bulleRaison;
  el.removeAttribute("title");
  return e;
}

/** Bouton d'une action du registre : icône seule (outils) ou icône et texte court (action principale, secondaires). */
function boutonAction(id, { texte = false, classe = "" } = {}) {
  const a = ACTIONS[id];
  const b = document.createElement("button");
  b.type = "button";
  b.className = (texte ? "bouton-texte" : "bouton-icone") + (classe ? ` ${classe}` : "");
  b.dataset.action = id;
  b.tabIndex = -1;
  b.innerHTML = icone(a.icone);
  if (texte) {
    const s = document.createElement("span");
    s.textContent = t(a.court || a.cle);
    b.append(s);
    // Nom accessible gardé quand le texte se replie en icône seule (fenêtre étroite, editeur.css).
    b.setAttribute("aria-label", s.textContent);
  }
  b.onclick = () => executer(b.dataset.action);
  return b;
}

// `dernier` : variante de chaque famille utilisée en dernier (montrée sur son bouton), le temps de la session.
const barreOutils = { cle: null, dernier: {} };

/** Bouton à liste déroulante d'une famille d'outils (BARRES_OUTILS, `familles`) : le bouton montre la variante utilisée
 *  en dernier et la réactive ; la flèche ▾ ouvre la liste des variantes (nom et touche). */
function boutonFamille(f, membres) {
  const fam = document.createElement("div");
  fam.className = "famille-outils";
  fam.dataset.cleFamille = f.cle;
  fam.dataset.ids = membres.join(" ");
  const fleche = document.createElement("button");
  fleche.type = "button";
  fleche.className = "bouton-fleche";
  fleche.dataset.famille = f.cle;
  fleche.tabIndex = -1;
  fleche.setAttribute("aria-haspopup", "menu");
  fleche.setAttribute("aria-expanded", "false");
  fleche.setAttribute("aria-label", t("autres_outils", { f: t(f.cle) }));
  fleche.dataset.bulle = t("autres_outils", { f: t(f.cle) });
  fleche.innerHTML = '<svg class="icone" viewBox="0 0 10 24" width="10" height="20" aria-hidden="true" focusable="false"><path d="M2 10.5l3 3 3-3"/></svg>';
  fleche.onclick = (ev) => menuEtat(fleche, membres, ev);
  fam.append(boutonAction(membres[0]), fleche);
  return fam;
}

/** Variante montrée par une famille : l'outil actif s'il en est, sinon la dernière utilisée, sinon la première. */
function montrerVarianteFamille(fam) {
  const membres = fam.dataset.ids.split(" "), cle = fam.dataset.cleFamille;
  const actif = membres.find((id) => ACTIONS[id].outil && ACTIONS[id].outil === etat.outil);
  if (actif) barreOutils.dernier[cle] = actif;
  const id = membres.includes(barreOutils.dernier[cle]) ? barreOutils.dernier[cle] : membres[0];
  const b = fam.querySelector("button[data-action]");
  if (b.dataset.action === id) return;
  b.dataset.action = id;
  b.innerHTML = icone(ACTIONS[id].icone);
}

/** Boutons de la barre d'outils dans l'ordre de la navigation au clavier (outils, flèches des familles, actions). */
const boutonsBarreOutils = () => [...$("#barre-outils").querySelectorAll("button[data-action], button[data-famille]")];

/** Refait la barre si le type de page, la langue ou le mode a changé, puis l'état de chaque bouton. */
function actualiserBarreOutils() {
  const barre = $("#barre-outils");
  const type = typeBarre();
  const cle = `${type}|${etat.langue}|${etat.ecriture}|${!!etat.config}`;
  if (barreOutils.cle !== cle) {
    barreOutils.cle = cle;
    const def = BARRES_OUTILS[type];
    // En lecture seule, les outils qui écrivent n'ont pas leur place dans la barre (les menus les montrent grisés).
    const montre = (id) => etatAction(ACTIONS[id]).visible && !(ACTIONS[id].ecriture && etat.config && !etat.ecriture);
    const enfants = [];
    for (const g of def.groupes) {
      const ids = g.ids.filter(montre);
      if (!ids.length) continue;
      if (enfants.length) {
        const s = document.createElement("span");
        s.className = "sep";
        s.setAttribute("role", "separator");
        enfants.push(s);
      }
      const groupe = document.createElement("div");
      groupe.className = "groupe-outils";
      groupe.setAttribute("role", "group");
      groupe.setAttribute("aria-label", t(g.groupe));
      for (const id of ids) {
        const f = (g.familles || []).find((x) => x.ids.includes(id));
        if (!f) { groupe.append(boutonAction(id)); continue; }
        const membres = f.ids.filter(montre);
        if (id !== membres[0]) continue;  // la famille vient à la place de sa première variante montrée
        groupe.append(membres.length > 1 ? boutonFamille(f, membres) : boutonAction(id));
      }
      enfants.push(groupe);
    }
    const ressort = document.createElement("span");
    ressort.className = "ressort";
    enfants.push(ressort);
    for (const id of (def.secondaires || []).filter(montre)) enfants.push(boutonAction(id, { texte: true, classe: "secondaire" }));
    enfants.push(boutonAction(def.principale, { texte: true, classe: "secondaire action-page" }));
    const actif = document.activeElement?.closest?.("#barre-outils") ? document.activeElement : null;
    const garde = actif?.dataset.famille ? `[data-famille="${actif.dataset.famille}"]` : actif ? `[data-action="${actif.dataset.action}"]` : null;
    barre.replaceChildren(...enfants);
    if (garde) barre.querySelector(garde)?.focus();
  }
  barre.setAttribute("aria-label", t("outils_page_type", { p: t(`barre_${type}`) }));
  for (const fam of barre.querySelectorAll(".famille-outils")) montrerVarianteFamille(fam);
  const boutons = [...barre.querySelectorAll("button[data-action]")];
  for (const b of boutons) {
    const id = b.dataset.action, a = ACTIONS[id];
    const e = poserBulle(b, id, { nom: !b.classList.contains("action-page") });
    b.setAttribute("aria-disabled", String(!e.actif));
    if (a.outil || a.coche) b.setAttribute("aria-pressed", String(a.outil ? etat.outil === a.outil : !!a.coche()));
  }
  if (!boutonsBarreOutils().some((b) => b.tabIndex === 0)) {
    (boutons.find((b) => b.getAttribute("aria-pressed") === "true") || boutons[0])?.setAttribute("tabindex", "0");
  }
}

/** Flèches, Origine, Fin dans la barre d'outils (un seul arrêt de tabulation, comme une barre de bureau) ; sur un
 *  bouton de famille, flèche vers le bas (ou Alt+bas) ouvre la liste de ses variantes. */
function toucheBarreOutils(ev) {
  const boutons = boutonsBarreOutils();
  const i = boutons.indexOf(document.activeElement);
  if (i < 0) return;
  const k = ev.key, n = boutons.length;
  const fleche = document.activeElement.closest(".famille-outils")?.querySelector(".bouton-fleche");
  if (k === "ArrowDown" && fleche) {
    ev.preventDefault();
    ev.stopPropagation();
    if (menus.pile[0]?.ancre !== fleche) {
      menus.retour = document.activeElement;
      ouvrirMenu(fleche.closest(".famille-outils").dataset.ids.split(" "), fleche, { etiquette: fleche.dataset.bulle, focus: "premier" });
      fleche.setAttribute("aria-expanded", "true");
    }
    return;
  }
  const j = k === "ArrowRight" ? (i + 1) % n : k === "ArrowLeft" ? (i - 1 + n) % n : k === "Home" ? 0 : k === "End" ? n - 1 : null;
  if (j === null) {
    if (k === "Enter" || k === " ") ev.stopPropagation();  // le bouton s'active ; la page ne reçoit pas la touche
    return;
  }
  ev.preventDefault();
  ev.stopPropagation();
  for (const b of boutons) b.tabIndex = -1;
  boutons[j].tabIndex = 0;
  boutons[j].focus();
}

// --- info-bulle maison (barre d'outils, barre d'état, panneaux) : survol (délai), focus au clavier (tout de suite) --

const bulle = { cible: null, minuteur: 0, cachee: 0 };

function montrerBulle(el) {
  const b = $("#bulle");
  if (!el.isConnected || !el.dataset.bulle) return;
  if (menus.pile.length && !el.closest("#menus")) return;  // un menu ouvert : pas de bulle par-dessus
  b.replaceChildren();
  const ligne = document.createElement("span");
  ligne.className = "bulle-ligne";
  const libelle = document.createElement("span");
  libelle.textContent = el.dataset.bulle;
  ligne.append(libelle);
  if (el.dataset.bulleTouche) {
    const k = document.createElement("kbd");
    k.textContent = el.dataset.bulleTouche;
    ligne.append(k);
  }
  b.append(ligne);
  if (el.dataset.bulleRaison) {
    const r = document.createElement("span");
    r.className = "bulle-raison";
    r.textContent = el.dataset.bulleRaison;
    b.append(r);
  }
  b.hidden = false;
  bulle.cible = el;
  el.setAttribute("aria-describedby", "bulle");
  // Sous l'élément (au-dessus dans la barre d'état ou s'il manque la place), toujours dans la fenêtre.
  const r = el.getBoundingClientRect(), m = b.getBoundingClientRect(), marge = 6;
  const dessus = el.closest("#barre-etat") || r.bottom + 8 + m.height > innerHeight - marge;
  const x = Math.max(marge, Math.min(r.left + r.width / 2 - m.width / 2, innerWidth - m.width - marge));
  b.style.left = `${Math.round(x)}px`;
  b.style.top = `${Math.round(dessus ? r.top - m.height - 8 : r.bottom + 8)}px`;
}

function cacherBulle() {
  clearTimeout(bulle.minuteur);
  if (bulle.cible) {
    bulle.cible.removeAttribute("aria-describedby");
    bulle.cible = null;
    bulle.cachee = Date.now();
  }
  $("#bulle").hidden = true;
}

function brancherBulles() {
  document.addEventListener("pointerover", (ev) => {
    const el = ev.target.closest?.("[data-bulle]");
    if (!el || el === bulle.cible) return;
    cacherBulle();
    // Une bulle vient d'être montrée : la suivante tout de suite (on parcourt la barre), sinon après un temps.
    const delai = Date.now() - bulle.cachee < 700 ? 60 : 550;
    bulle.minuteur = setTimeout(() => montrerBulle(el), delai);
  });
  document.addEventListener("pointerout", (ev) => {
    const el = ev.target.closest?.("[data-bulle]");
    if (el && !el.contains(ev.relatedTarget)) cacherBulle();
  });
  document.addEventListener("focusin", (ev) => {
    const el = ev.target.closest?.("[data-bulle]");
    if (el && el.matches(":focus-visible")) { cacherBulle(); montrerBulle(el); }
  });
  document.addEventListener("focusout", () => cacherBulle());
  for (const ev of ["pointerdown", "wheel"]) document.addEventListener(ev, cacherBulle, { capture: true, passive: true });
  document.addEventListener("keydown", (ev) => { if (ev.key === "Escape" && bulle.cible) cacherBulle(); }, true);
  window.addEventListener("scroll", cacherBulle, true);
}

// --- barre d'état (étape 3) -----------------------------------------------------------------------------------
// Mode (écriture, lecture, page verrouillée), page, coordonnées du curseur en mm, accrochage, zoom, outil et son aide,
// sélection, contrôles (cliquables), enregistrement, langue.

/** Pixels CSS par millimètre (96 dpi) : un zoom de 100 % montre la page à sa taille réelle. */
const PX_PAR_MM = 96 / 25.4;
const ZOOM_MIN = 0.05, ZOOM_MAX = 40;

/** Nombre décimal dans la langue de l'interface (virgule en français et en allemand). */
const decimal = (v, n = 1) => texteNombres((Math.round(v * 10 ** n) / 10 ** n).toFixed(n));

function afficherEtatPage() {
  const b = $("#etat-page"), p = pageCourante(), pages = etat.schema?.pages || [];
  if (!p) {
    b.textContent = t("etat_aucune_page");
    b.dataset.bulle = t("etat_aucune_page");
  } else {
    b.textContent = t("etat_page", { p: p.nom_complet, i: indicePage() + 1, n: pages.length });
    b.dataset.bulle = [p.nom || p.nom_complet, t(p.rapport ? "type_page_rapport" : `type_page_${p.type}`)].filter(Boolean).join(" · ");
  }
  b.dataset.bulleRaison = t("etat_page_titre");
  b.setAttribute("aria-label", `${b.textContent}. ${t("etat_page_titre")}`);
  const pas = pasGrille();
  const a = $("#etat-accrochage");
  a.innerHTML = icone("accrochage", 14);
  a.append(document.createTextNode(t("etat_accrochage", { d: decimal(pas, Number.isInteger(pas) ? 0 : 1) })));
  a.dataset.bulle = t(grille.afficher ? "grille_titre" : "etat_accrochage_titre", { d: decimal(pas, Number.isInteger(pas) ? 0 : 1) });
  a.dataset.bulleRaison = t("etat_grille_menu");
  a.setAttribute("aria-label", `${a.textContent}. ${t("etat_grille_menu")}`);
  a.classList.toggle("grille-active", grille.afficher);
  if (!p) afficherCurseur(null);
}

let curseurDemande = null;
/** Coordonnées du pointeur sur la page, en mm (réels sur une page d'implantation), au plus une fois par image. */
function suivreCurseur(ev) {
  if (curseurDemande) { curseurDemande = ev; return; }
  curseurDemande = ev;
  requestAnimationFrame(() => {
    const e = curseurDemande;
    curseurDemande = null;
    afficherCurseur(e);
  });
}

function afficherCurseur(ev) {
  const el = $("#etat-curseur");
  let x = null, y = null;
  if (ev && svg() && !etat.vue3d && !etat.usinages) {
    try { [x, y] = typeBarre() === "implantation" ? coordonneesReelles(ev) : coordonneesPage(ev); } catch { x = null; }
  }
  // Point de collage (Ctrl+V) : le pointeur sur la page, accroché ; gardé (hors de la page) pour le menu contextuel.
  if (x !== null) {
    const [px, py] = coordonnees(ev);
    const [rx, ry] = typeBarre() === "implantation" ? [arrondir(x), arrondir(y)] : [px, py];
    etat.pointeur = { page: etat.page, x: px, y: py, rx, ry, dedans: true };
  } else if (etat.pointeur) etat.pointeur.dedans = false;
  el.innerHTML = icone("curseur", 14);
  el.append(document.createTextNode(x === null ? t("etat_curseur_vide") : t("etat_curseur", { x: decimal(x), y: decimal(y) })));
  el.dataset.bulle = t("etat_curseur_titre");
}

function afficherZoom() {
  const b = $("#etat-zoom");
  const z = Math.round((etat.zoom / PX_PAR_MM) * 100);
  b.textContent = t("etat_zoom", { z });
  b.setAttribute("aria-label", t("etat_zoom_nom", { z }));
  b.dataset.bulle = t("etat_zoom_titre");
}

/** Outil actif (icône, nom) et son aide, coupée à la largeur de la barre ; l'aide entière dans la bulle. */
function afficherOutilEtat() {
  const id = Object.keys(ACTIONS).find((k) => ACTIONS[k].outil === etat.outil);
  const nom = id ? t(ACTIONS[id].cle) : t(`nom_outil_${etat.outil}`);
  $("#etat-outil-icone").innerHTML = icone(ACTIONS[id]?.icone || (etat.outil === "implanter" ? "armoire" : "nouvel_appareil"), 14);
  $("#etat-outil-nom").textContent = nom;
  const zone = $("#etat-outil");
  zone.dataset.bulle = `${nom}${dp()}${$("#aide").dataset.complet ?? $("#aide").textContent}`;
  zone.tabIndex = 0;
}

function afficherSelectionEtat() {
  const el = $("#etat-selection"), s = etat.selection;
  el.hidden = !s;
  if (!s) return;
  const n = selectionCourante().length;
  if (n > 1) {
    el.textContent = t("n_objets", { n });
    el.dataset.bulle = t("etat_selection_multiple", { n });
    return;
  }
  const trouve = trouverRepresentation(s.id);
  el.textContent = trouve ? trouve.ap.repere : t(`sel_${s.type}`);
  el.dataset.bulle = t("etat_selection", { o: trouve ? `${trouve.ap.repere} (${t(`sel_${s.type}`)})` : t(`sel_${s.type}`) });
}

function afficherCompteControles() {
  const b = $("#etat-controles"), constats = (etat.schema?.constats || []).filter((c) => !c.traite);
  const e = constats.filter((c) => c.gravite === "erreur").length, a = constats.filter((c) => c.gravite === "avertissement").length;
  b.replaceChildren();
  b.hidden = !etat.schema;
  const morceau = (nom, n, classe) => {
    const s = document.createElement("span");
    s.className = classe;
    s.innerHTML = icone(nom, 14);
    s.append(document.createTextNode(String(n)));
    b.append(s);
  };
  if (e) morceau("erreur", e, "etat-erreur");
  if (a) morceau("avertissement", a, "etat-avert");
  if (!e && !a) morceau("ok", t("etat_sans_constat"), "etat-ok");
  const texte = e || a ? t("etat_controles", { e, a }) : t("etat_controles_ok");
  b.setAttribute("aria-label", texte);
  b.dataset.bulle = texte;
  b.dataset.bulleRaison = t("etat_controles_titre");
  const compte = $("#controles-compte");
  compte.textContent = e + a ? String(e + a) : "";
  compte.className = "compte" + (e ? " erreur" : a ? " avert" : "");
  compte.setAttribute("aria-label", texte);
}

// Enregistrement : chaque écriture part au serveur aussitôt (pas de fichier à enregistrer) ; la barre dit où on en est.
const enregistrement = { enCours: 0, le: null, erreur: null };

function afficherEnregistrement() {
  const el = $("#etat-enregistrement");
  const verrou = etat.ecriture && verrouAutre();
  let classe, nom, texte, bulleTexte;
  if (etat.config && !etat.ecriture) { classe = "lecture"; nom = "lecture"; texte = t("etat_lecture"); bulleTexte = t("etat_lecture_titre"); }
  else if (verrou) { classe = "avert"; nom = "verrou"; texte = t("etat_verrouillee", { q: verrou.detenteur }); bulleTexte = t("aide_page_verrouillee"); }
  else if (enregistrement.enCours) { classe = "en-cours"; nom = "actualiser"; texte = t("etat_enregistrement"); bulleTexte = texte; }
  else if (enregistrement.erreur) { classe = "erreur"; nom = "erreur"; texte = t("etat_non_enregistre"); bulleTexte = enregistrement.erreur; }
  else {
    classe = "ok"; nom = "ok"; texte = t("etat_enregistre");
    bulleTexte = t("etat_enregistre_titre") + (enregistrement.le ? t("etat_enregistre_le", { h: heureLocale(enregistrement.le.toISOString()) }) : "");
  }
  el.className = `etat-texte etat-enregistrement ${classe}`;
  el.hidden = classe === "lecture";  // la pastille du mode le dit déjà
  el.innerHTML = icone(nom, 14);
  el.append(document.createTextNode(texte));
  el.dataset.bulle = bulleTexte;
  el.tabIndex = 0;
}

function afficherLangueEtat() {
  const b = $("#etat-langue");
  b.innerHTML = icone("langue", 14);
  b.append(document.createTextNode(etat.langue.toUpperCase()));
  b.setAttribute("aria-label", `${t("a_langue")}${dp()}${t(`langue_${etat.langue}`)}`);
  b.dataset.bulle = t("a_langue");
}

/** Petit menu ouvert par un bouton de la barre d'état (zoom, langue) : composant des menus, au-dessus de la barre. */
function menuEtat(b, ids, ev) {
  if (menus.pile[0]?.ancre === b) { fermerMenus(0, true); return; }
  menus.retour = b;
  ouvrirMenu(ids, b, { etiquette: b.dataset.bulle, focus: ev.detail === 0 ? "premier" : null });
  b.setAttribute("aria-expanded", "true");
}

/** Barre d'outils et barre d'état d'un coup (page, mode, verrou, langue ont changé). */
function rafraichirBarres() {
  afficherMode();
  actualiserBarreOutils();
  afficherVuesProjet();  // l'implantation à créer dépend du mode (écriture)
  afficherEtatPage();
  afficherZoom();
  afficherOutilEtat();
  afficherSelectionEtat();
  afficherCompteControles();
  afficherEnregistrement();
  afficherLangueEtat();
}

// --- panneaux (étape 4) : onglets à gauche, Propriétés et Contrôles à droite, largeurs et replis retenus -------------

const DISPOSITION = { gauche: 260, droite: 300, onglet: "projet", blocs: {} };
const LARGEURS = { gauche: [200, 480], droite: [240, 520] };
const ONGLETS = ["projet", "navigateurs", "macros", "insertion", "resultats"];

/** Disposition retenue par navigateur web (largeurs, onglet, sections repliées) ; illisible : celle par défaut. */
function lireDisposition() {
  try {
    const d = JSON.parse(lireMemo("tableau.disposition") || "{}");
    return { ...DISPOSITION, ...(d && typeof d === "object" && !Array.isArray(d) ? d : {}) };
  } catch { return { ...DISPOSITION }; }
}

function ecrireDisposition(modifs) { ecrireMemo("tableau.disposition", JSON.stringify({ ...lireDisposition(), ...modifs })); }

function bornerLargeur(cote, l) {
  const [min, max] = LARGEURS[cote];
  return Math.round(Math.max(min, Math.min(Number(l) || DISPOSITION[cote], max, Math.max(min, innerWidth * 0.4))));
}

function largeurPanneau(cote, l, retenir = true) {
  const v = bornerLargeur(cote, l);
  $(`#${cote}`).style.width = `${v}px`;
  const p = $(`#poignee-${cote}`);
  p.setAttribute("aria-valuenow", String(v));
  p.setAttribute("aria-valuemin", String(LARGEURS[cote][0]));
  p.setAttribute("aria-valuemax", String(LARGEURS[cote][1]));
  p.setAttribute("aria-valuetext", t("largeur_px", { l: v }));
  if (retenir) ecrireDisposition({ [cote]: v });
}

function appliquerDisposition() {
  const d = lireDisposition();
  for (const cote of ["gauche", "droite"]) {
    largeurPanneau(cote, d[cote], false);
    montrerPanneau(cote, lireMemo(`tableau.panneau_${cote}`) !== "0", false);
  }
  montrerOnglet(ONGLETS.includes(d.onglet) ? d.onglet : "projet", null, false);
  // Chaque bloc : l'état retenu, sinon celui d'index.html (Contrôles replié par défaut, Propriétés déplié).
  for (const b of document.querySelectorAll(".bloc-bascule")) {
    const retenu = d.blocs?.[b.getAttribute("aria-controls")];
    // État d'index.html noté au premier passage, avant que la disposition ne le change (réappliquée au changement de langue).
    b.dataset.defaut ??= b.getAttribute("aria-expanded") === "false" ? "replie" : "deplie";
    replierBloc(b, typeof retenu === "boolean" ? !retenu : b.dataset.defaut === "replie", false);
  }
}

/** Poignée entre un panneau et la page : glisser (souris, toucher), flèches (Maj : par grands pas), Origine, Fin ;
 *  double-clic ou Entrée : largeur par défaut. */
function brancherPoignee(cote) {
  const p = $(`#poignee-${cote}`), sens = cote === "gauche" ? 1 : -1;
  p.addEventListener("pointerdown", (ev) => {
    if (ev.button !== 0) return;
    ev.preventDefault();
    p.setPointerCapture(ev.pointerId);
    const x0 = ev.clientX, l0 = $(`#${cote}`).getBoundingClientRect().width;
    document.body.classList.add("redimensionne");
    const bouger = (e) => largeurPanneau(cote, l0 + sens * (e.clientX - x0), false);
    const lacher = (e) => {
      p.removeEventListener("pointermove", bouger);
      p.removeEventListener("pointerup", lacher);
      p.removeEventListener("pointercancel", lacher);
      document.body.classList.remove("redimensionne");
      largeurPanneau(cote, l0 + sens * (e.clientX - x0));
    };
    p.addEventListener("pointermove", bouger);
    p.addEventListener("pointerup", lacher);
    p.addEventListener("pointercancel", lacher);
  });
  p.addEventListener("dblclick", () => largeurPanneau(cote, DISPOSITION[cote]));
  p.addEventListener("keydown", (ev) => {
    const l = $(`#${cote}`).getBoundingClientRect().width, pas = ev.shiftKey ? 48 : 16;
    const v = { ArrowLeft: l - sens * pas, ArrowRight: l + sens * pas, Home: LARGEURS[cote][0], End: LARGEURS[cote][1], Enter: DISPOSITION[cote] }[ev.key];
    if (v === undefined) return;
    ev.preventDefault();
    ev.stopPropagation();
    largeurPanneau(cote, v);
  });
}

/** Onglet du panneau gauche (Projet, Navigateurs, Macros) ; `focus` : élément à atteindre ensuite. */
function montrerOnglet(nom, focus, retenir = true) {
  if (retenir) montrerPanneau("gauche", true);
  for (const o of ONGLETS) {
    const b = $(`#onglet-${o}`), oui = o === nom;
    b.setAttribute("aria-selected", String(oui));
    b.tabIndex = oui ? 0 : -1;
    $(`#volet-${o}`).hidden = !oui;
  }
  if (retenir) ecrireDisposition({ onglet: nom });
  if (focus) (typeof focus === "string" ? $(focus) : focus)?.focus({ preventScroll: false });
}

function toucheOnglets(ev) {
  const i = ONGLETS.indexOf(ev.target.dataset?.onglet);
  if (i < 0) return;
  const n = ONGLETS.length;
  const j = { ArrowRight: (i + 1) % n, ArrowLeft: (i - 1 + n) % n, Home: 0, End: n - 1 }[ev.key];
  if (j === undefined) return;
  ev.preventDefault();
  ev.stopPropagation();
  montrerOnglet(ONGLETS[j], `#onglet-${ONGLETS[j]}`);
}

/** Section repliable du panneau droit (Propriétés, Contrôles). */
function replierBloc(b, replie, retenir = true) {
  const id = b.getAttribute("aria-controls");
  b.setAttribute("aria-expanded", String(!replie));
  $(`#${id}`).hidden = replie;
  b.closest(".bloc").classList.toggle("replie", replie);
  if (retenir) ecrireDisposition({ blocs: { ...lireDisposition().blocs, [id]: !replie } });
}

/** Navigateur du volet Navigateurs (appareils, implantation, câbles…) : ouvert, montré, focus. */
function ouvrirNavigateur(sel, focus) {
  montrerOnglet("navigateurs");
  const el = $(sel);
  if (el.tagName === "DETAILS") el.open = true;
  el.scrollIntoView({ block: "nearest" });
  (focus ? $(focus) : el.querySelector("summary, button, input"))?.focus({ preventScroll: true });
}

/** Contrôles (barre d'état, Outils › Contrôles) : panneau droit montré, section dépliée, focus sur les constats. */
function montrerControles(focus) {
  montrerPanneau("droite", true);
  const b = $("#bloc-controles .bloc-bascule");
  if (b.getAttribute("aria-expanded") === "false") replierBloc(b, false);
  $("#bloc-controles").scrollIntoView({ block: "start" });  // le bloc en vue, titre compris
  const cible = focus ? $(focus) : $("#constats li[tabindex]") || $("#choix-controle");
  cible?.focus({ preventScroll: true });
}

// Volet Projet : arborescence des pages par repère de structure (arbre ARIA : flèches, Origine, Fin, Entrée), vues.

const arbreReplie = new Set((() => { try { return JSON.parse(lireMemo("tableau.arbre_replie") || "[]"); } catch { return []; } })());

function iconePage(p) {
  return p.rapport || p.type === "rapport" ? "page_rapport" : p.type === "implantation" ? "page_implantation"
    : p.type === "garde" ? "page_garde" : "page_schema";
}

function afficherArbrePages() {
  const ul = $("#arbre-pages");
  const focus = ul.contains(document.activeElement);
  ul.replaceChildren();
  ul.setAttribute("aria-label", t("pages_projet"));
  const pages = etat.schema?.pages || [];
  if (!pages.length) {
    const li = document.createElement("li");
    li.className = "vide";
    li.textContent = etat.schema ? t("aucune_page") : t("r_sans_projet");
    ul.append(li);
    return;
  }
  const groupes = new Map();
  for (const p of pages) {
    const cle = p.structure || "—";
    if (!groupes.has(cle)) groupes.set(cle, []);
    groupes.get(cle).push(p);
  }
  const descriptions = Object.fromEntries((etat.schema.structures || []).map((r) => [r.texte, r.description]));
  for (const [structure, liste] of groupes) {
    const replie = arbreReplie.has(`${etat.projet}|${structure}`) && !liste.some((p) => p.id === etat.page);
    const li = document.createElement("li");
    li.setAttribute("role", "treeitem");
    li.setAttribute("aria-expanded", String(!replie));
    li.setAttribute("aria-level", "1");
    li.dataset.structure = structure;
    li.tabIndex = -1;
    const ligne = document.createElement("div");
    ligne.className = "noeud groupe";
    ligne.innerHTML = `<span class="chevron">${icone("chevron", 14)}</span><span class="code mono"></span><span class="desc"></span><span class="nombre"></span>`;
    ligne.querySelector(".code").textContent = structure;
    const desc = structure.match(/[=+&#]+[^=+&#]+/g)?.map((x) => descriptions[x]).filter(Boolean).join(" · ") || "";
    ligne.querySelector(".desc").textContent = desc;
    ligne.querySelector(".nombre").textContent = String(liste.length);
    ligne.onclick = () => basculerGroupe(li);
    li.setAttribute("aria-label", `${structure}${desc ? " " + desc : ""}, ${t("pages_n", { n: liste.length })}`);
    // Niveau de structure (« Seitennavigator » d'EPLAN) : coller les pages copiées ou coupées, numéroter ses pages.
    li._contexte = () => ({ type: "structure_pages", objet: { type: "structure_pages", structure: structure === "—" ? "" : structure,
                                                             pages: liste, page: liste[0], entete: { titre: structure, sous: t("pages_n", { n: liste.length }) } } });
    const sous = document.createElement("ul");
    sous.setAttribute("role", "group");
    for (const p of liste) {
      const it = document.createElement("li");
      it.setAttribute("role", "treeitem");
      it.setAttribute("aria-level", "2");
      it.setAttribute("aria-selected", String(p.id === etat.page));
      it.dataset.page = p.id;
      it.tabIndex = -1;
      const nom = p.nom || t(p.rapport ? "type_page_rapport" : `type_page_${p.type}`);
      it.innerHTML = `<div class="noeud">${icone(iconePage(p), 16)}<span class="numero mono"></span><span class="nom"></span></div>`;
      it.querySelector(".numero").textContent = p.numero;
      it.querySelector(".nom").textContent = nom;
      it.setAttribute("aria-label", `${p.nom_complet} ${nom}`);
      it.dataset.bulle = `${p.nom_complet} — ${nom}`;
      it.classList.toggle("choisie", pagesChoisies().has(p.id));
      it.classList.toggle("coupee", etat.pressePages?.mode === "couper" && etat.pressePages.ids.includes(p.id));
      // Maj+clic : choisir plusieurs pages (couper, copier, numéroter), comme la sélection multiple du navigateur d'EPLAN.
      it.onclick = (ev) => { ev.stopPropagation(); if (ev.shiftKey) choisirPageArbre(p.id); else ouvrirPageOnglet(p.id, ev.ctrlKey || ev.metaKey); };
      it.onauxclick = (ev) => { if (ev.button === 1) { ev.preventDefault(); ev.stopPropagation(); ouvrirPageOnglet(p.id, true); } };
      it.onmousedown = (ev) => { if (ev.button === 1) ev.preventDefault(); };
      it._contexte = () => ({ type: "page", objet: { type: "page", page: p, entete: { titre: p.nom_complet, sous: nom } } });
      sous.append(it);
    }
    li.append(ligne, sous);
    ul.append(li);
  }
  const actif = ul.querySelector('[aria-selected="true"]') || ul.querySelector('[role="treeitem"]');
  if (actif) actif.tabIndex = 0;
  if (focus) actif?.focus({ preventScroll: true });
  ul.querySelector('[aria-selected="true"]')?.scrollIntoView({ block: "nearest" });
}

function basculerGroupe(li, ouvert = li.getAttribute("aria-expanded") !== "true") {
  li.setAttribute("aria-expanded", String(ouvert));
  const cle = `${etat.projet}|${li.dataset.structure}`;
  if (ouvert) arbreReplie.delete(cle); else arbreReplie.add(cle);
  ecrireMemo("tableau.arbre_replie", JSON.stringify([...arbreReplie].slice(-200)));
}

function toucheArbre(ev) {
  const arbre = $("#arbre-pages");
  const visibles = [...arbre.querySelectorAll('[role="treeitem"]')].filter((x) => !x.parentElement.closest('[aria-expanded="false"]'));
  const i = visibles.indexOf(document.activeElement);
  if (i < 0) return;
  const it = visibles[i], groupe = it.getAttribute("aria-level") === "1";
  const aller = (x) => { if (!x) return; for (const y of visibles) y.tabIndex = -1; x.tabIndex = 0; x.focus(); };
  const k = ev.key;
  // Presse-papiers des pages au clavier (Ctrl+X, Ctrl+C, Ctrl+V) et choix de plusieurs pages (Maj+Espace).
  const cmd = (ev.ctrlKey || ev.metaKey) && !ev.altKey ? { x: "couper_pages", c: "copier_pages", v: "coller_pages" }[k.toLowerCase()] : null;
  if (cmd) executer(cmd, it._contexte?.()?.objet);
  else if (k === " " && ev.shiftKey && !groupe) choisirPageArbre(it.dataset.page);
  else if (k === "ArrowDown") aller(visibles[i + 1]);
  else if (k === "ArrowUp") aller(visibles[i - 1]);
  else if (k === "Home") aller(visibles[0]);
  else if (k === "End") aller(visibles.at(-1));
  else if (k === "ArrowRight") { if (groupe && it.getAttribute("aria-expanded") === "false") basculerGroupe(it, true); else if (groupe) aller(visibles[i + 1]); }
  else if (k === "ArrowLeft") { if (groupe && it.getAttribute("aria-expanded") === "true") basculerGroupe(it, false); else if (!groupe) aller(it.parentElement.closest('[role="treeitem"]')); }
  else if (k === "Enter" || k === " ") { if (groupe) basculerGroupe(it); else ouvrirPageOnglet(it.dataset.page, ev.ctrlKey || ev.metaKey); }
  else return;
  ev.preventDefault();
  ev.stopPropagation();
}

/** Vues du projet : implantation, rapports (actions du registre). Les navigateurs ont leur onglet (un seul chemin) ;
 *  Fenêtre › Navigateurs y mène aussi, section dépliée et focalisée (`ouvrirNavigateur`). */
const VUES_PROJET = [["ouvrir_implantation", "page_implantation"], ["rapports", "page_rapport"]];

function afficherVuesProjet() {
  const ul = $("#vues-projet");
  ul.replaceChildren(...VUES_PROJET.map(([id, ic]) => {
    const li = document.createElement("li");
    const b = document.createElement("button");
    b.type = "button";
    b.className = "vue-projet";
    b.dataset.action = id;
    b.innerHTML = icone(ic, 16);
    const s = document.createElement("span");
    s.textContent = t(ACTIONS[id].cle).replace(/…$/, "");
    b.append(s);
    const e = poserBulle(b, id, { nom: false });
    b.setAttribute("aria-disabled", String(!e.actif));
    // Grisée : la bulle dit pourquoi ; implantation à créer : la bulle dit que le clic la crée. Même texte, masqué à
    // l'écran, dans le nom du bouton pour les lecteurs d'écran (la bulle n'est qu'au survol ou au focus).
    const explication = !e.actif ? e.raison : id === "ouvrir_implantation" && !pageImplantation() ? t("creer_implantation") : "";
    if (explication) {
      b.dataset.bulleRaison = explication;
      const l = document.createElement("span");
      l.className = "lecteur-ecran";
      l.textContent = ` — ${explication}`;
      b.append(l);
    } else delete b.dataset.bulle;  // le texte du bouton suffit
    b.onclick = () => executer(id);
    li.append(b);
    return li;
  }));
}

// Panneau droit : propriétés de la sélection (appareil : en-tête, onglets Général / Renvois / Article, lien vers
// l'implantation ou le schéma), ou de la page quand rien n'est sélectionné.

const proprietes = { onglet: "general" };

/** Fonction et appareil d'une représentation (symbole, boîte noire, câble, implantation) d'après son id. */
function trouverRepresentation(id) {
  for (const ap of etat.schema?.appareils || []) {
    for (const f of ap.fonctions) {
      const pl = f.placements.find((x) => x.id === id);
      if (pl) return { ap, f, pl };
    }
  }
  return null;
}

function lignesProprietes(lignes) {
  const dl = document.createElement("dl");
  dl.className = "prop-lignes";
  for (const [cle, valeur, mono] of lignes) {
    if (valeur === undefined || valeur === null || valeur === "") continue;
    const dt = document.createElement("dt");
    dt.textContent = t(cle);
    const dd = document.createElement("dd");
    if (valeur instanceof Node) dd.append(valeur); else dd.textContent = String(valeur);
    if (mono) dd.className = "mono";
    dl.append(dt, dd);
  }
  return dl;
}

function enteteProprietes(badge, titre, sous, mono = true) {
  const d = document.createElement("div");
  d.className = "prop-entete";
  d.innerHTML = '<span class="prop-badge" aria-hidden="true"></span><div><div class="prop-titre"></div><div class="prop-sous"></div></div>';
  const b = d.querySelector(".prop-badge");
  if (badge.startsWith("<")) b.innerHTML = badge; else b.textContent = badge;
  d.querySelector(".prop-titre").textContent = titre;
  if (mono) d.querySelector(".prop-titre").classList.add("mono");
  d.querySelector(".prop-sous").textContent = sous;
  return d;
}

/** Va à une représentation (page et sélection), comme un renvoi croisé. */
async function allerRepresentation(pl) {
  if (pl.page !== etat.page) await choisirPage(pl.page);  // ouvrir une autre page vide la sélection : posée après
  if (etat.page !== pl.page) return;  // une autre page choisie entre-temps
  etat.selection = { type: pl.type || "placement", id: pl.id };
  marquerSelection();
}

function afficherProprietes() {
  const hote = $("#proprietes");
  if (!hote) return;
  hote.replaceChildren();
  const p = pageCourante(), s = etat.selection;
  const numeros = Object.fromEntries((etat.schema?.pages || []).map((x) => [x.id, x]));
  const typePage = (x) => t(x.rapport ? "type_page_rapport" : `type_page_${x.type}`);
  if (!s) {
    if (!p) {
      const cle = etat.schema?.pages.length ? "vide_page" : etat.schema ? "vide_projet" : null;
      if (!cle && etat.projet) return;  // projet en cours de chargement : rien plutôt qu'un faux « aucun projet »
      hote.append(cle ? etatVide("selection", t(`${cle}_titre`), t(`${cle}_aide`)) : etatVide("ouvrir_projet", t("r_sans_projet")));
      return;
    }
    const indice = etat.schema.nuages?.indices_pages?.[p.id]?.indice;
    hote.append(enteteProprietes(icone(iconePage(p), 18), p.nom_complet, `${t("page")} · ${typePage(p)}`),
      lignesProprietes([["prop_nom", p.nom], ["prop_type", typePage(p)], ["structure", p.structure, true],
                        ["prop_echelle", p.echelle, true], ["prop_formulaire", p.formulaire, true], ["prop_indice", indice, true],
                        ["prop_rang", p.rang != null ? `${indicePage() + 1} / ${etat.schema.pages.length}` : null]]));
    const aide = document.createElement("p");
    aide.className = "prop-vide";
    aide.textContent = t("prop_aucune_selection");
    hote.append(aide);
    return;
  }
  const trouve = trouverRepresentation(s.id);
  if (!trouve && s.type === "objet_implantation") {
    proprietesObjetImplantation(hote, s, p);
    return;
  }
  if (!trouve) {
    hote.append(enteteProprietes(icone("selection", 18), t(`sel_${s.type}`), p ? p.nom_complet : "", false));
    const aide = document.createElement("p");
    aide.className = "prop-vide";
    aide.textContent = t(s.type.endsWith("implantation") ? "prop_touches_implantation" : "prop_touches_selection");
    hote.append(aide);
    return;
  }
  const { ap, f, pl } = trouve;
  const lettres = (ap.repere.match(/-([A-Za-z]+)\d*[^-]*$/)?.[1] || ap.repere.replace(/[^A-Za-z]/g, "")).slice(0, 3).toUpperCase() || "?";
  hote.append(enteteProprietes(lettres, ap.repere, ap.libelle || nomFonction(f)));
  const onglets = document.createElement("div");
  onglets.className = "prop-onglets";
  onglets.setAttribute("role", "tablist");
  onglets.setAttribute("aria-label", t("proprietes"));
  const corps = document.createElement("div");
  corps.className = "prop-corps";
  corps.setAttribute("role", "tabpanel");
  corps.id = "prop-volet";
  const ONG = ["general", "renvois", "article"];
  const dessiner = () => {
    for (const b of onglets.children) {
      const oui = b.dataset.onglet === proprietes.onglet;
      b.setAttribute("aria-selected", String(oui));
      b.tabIndex = oui ? 0 : -1;
    }
    corps.setAttribute("aria-labelledby", `prop-onglet-${proprietes.onglet}`);
    corps.replaceChildren();
    if (proprietes.onglet === "general") {
      const page = numeros[pl.page];
      corps.append(lignesProprietes([["prop_repere", ap.repere, true], ["libelle", ap.libelle], ["structure", ap.structure, true],
        ["prop_fonction", nomFonction(f)], ["prop_representation", t(`sel_${pl.type || "placement"}`)],
        ["page", page ? `/${page.numero} · ${page.nom_complet}` : null, true], ["prop_points", (f.points || []).join(" "), true],
        ["prop_externe", f.externe ? t("oui") : null], ["prop_graphique", f.graphique ? t("oui") : null]]));
    } else if (proprietes.onglet === "renvois") {
      const ul = document.createElement("ul");
      ul.className = "prop-renvois";
      for (const g of ap.fonctions) {
        for (const x of g.placements) {
          const page = numeros[x.page];
          const li = document.createElement("li");
          const b = document.createElement("button");
          b.type = "button";
          b.className = "lien" + (x.id === pl.id ? " courant" : "");
          b.innerHTML = '<span class="mono"></span><span></span>';
          b.firstChild.textContent = `/${page?.numero ?? "?"}`;
          b.lastChild.textContent = `${nomFonction(g)} · ${t(`sel_${x.type || "placement"}`)}`;
          b.setAttribute("aria-label", `${page?.nom_complet ?? "?"} — ${b.lastChild.textContent}`);
          if (x.id === pl.id) b.setAttribute("aria-current", "true"); else b.onclick = () => allerRepresentation(x);
          li.append(b);
          ul.append(li);
        }
      }
      if (ul.children.length < 2) {
        const v = document.createElement("p");
        v.className = "prop-vide";
        v.textContent = t("prop_aucun_renvoi");
        corps.append(v);
      }
      corps.append(ul);
    } else {
      const libres = Object.entries(ap.proprietes || {}).map(([k, v]) => [k, typeof v === "object" ? JSON.stringify(v) : v]);
      corps.append(lignesProprietes([["article", ap.article || t("prop_sans_article"), !!ap.article]]));
      if (libres.length) {
        const dl = lignesProprietes([]);
        for (const [k, v] of libres) {
          const dt = document.createElement("dt");
          dt.textContent = k;
          const dd = document.createElement("dd");
          dd.textContent = String(v);
          dl.append(dt, dd);
        }
        corps.append(dl);
      }
    }
  };
  for (const o of ONG) {
    const b = document.createElement("button");
    b.type = "button";
    b.id = `prop-onglet-${o}`;
    b.dataset.onglet = o;
    b.setAttribute("role", "tab");
    b.setAttribute("aria-controls", "prop-volet");
    b.textContent = t(`prop_${o}`);
    b.onclick = () => { proprietes.onglet = o; dessiner(); };
    onglets.append(b);
  }
  onglets.addEventListener("keydown", (ev) => {
    const i = ONG.indexOf(proprietes.onglet), n = ONG.length;
    const j = { ArrowRight: (i + 1) % n, ArrowLeft: (i - 1 + n) % n, Home: 0, End: n - 1 }[ev.key];
    if (j === undefined) return;
    ev.preventDefault();
    ev.stopPropagation();
    proprietes.onglet = ONG[j];
    dessiner();
    onglets.children[j].focus();
  });
  dessiner();
  hote.append(onglets, corps);
  // Voir dans l'implantation (symbole placé dans une armoire) ou dans le schéma (appareil implanté).
  const autre = pl.type === "implantation" ? f.placements.find((x) => x.type !== "implantation") : f.placements.find((x) => x.type === "implantation");
  if (autre) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "prop-voir";
    b.textContent = t(pl.type === "implantation" ? "prop_voir_schema" : "prop_voir_implantation", { p: numeros[autre.page]?.nom_complet ?? "" });
    b.onclick = () => allerRepresentation(autre);
    hote.append(b);
  }
}

/** Propriétés d'un objet d'implantation (rail, goulotte, plaque…) : type, désignation, taille, article, et le
 *  changement d'article (Pro Panel : propriétés de l'objet › article), annulable comme toute écriture. */
function proprietesObjetImplantation(hote, s, p) {
  const el = svg()?.querySelector(`[data-type="objet_implantation"][data-id="${s.id}"]`);
  const objet = el?.dataset.objet || "";
  const designation = el?.dataset.designation || t("sel_objet_implantation");
  hote.append(enteteProprietes(icone("selection", 18), designation, [t(objet), p?.nom_complet].filter(Boolean).join(" · ")));
  const taille = el ? `${el.dataset.largeur} × ${el.dataset.hauteur} mm` : null;
  const sansArticle = SANS_ARTICLE_IMPLANTATION.includes(objet);
  const article = el?.dataset.article || "";
  hote.append(lignesProprietes([["prop_type", t(objet)], ["prop_designation_objet", designation, true], ["prop_taille", taille, true],
                                ["article", sansArticle ? null : article || t("prop_sans_article"), !!article]]));
  if (el && !sansArticle) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "prop-voir";
    b.id = "prop-article-objet";
    b.textContent = t("a_article_objet");
    b.disabled = !etat.ecriture;
    b.onclick = () => changerArticleObjet(s.id, article, el.dataset.designation);
    hote.append(b);
  }
  const aide = document.createElement("p");
  aide.className = "prop-vide";
  aide.textContent = t("prop_touches_implantation");
  hote.append(aide);
}

/** Changer (ou retirer, vide) l'article d'un objet d'implantation posé, avec le sélecteur d'articles de la pose. */
async function changerArticleObjet(id, actuel, designation) {
  const v = await saisir({ titre: `${t("a_article_objet")} ${designation || ""}`.trim(),
                           champs: [{ nom: "article", libelle: t("article_objet"), valeur: actuel || "", articles: true }] });
  if (v === null || (v.article || "") === (actuel || "")) return;
  await ecrire(`/objets_implantation/${id}`, "PATCH", { article: v.article || null });
}

// --- dialogues (étape 4) : structures, révisions, rapports, nouvel appareil -------------------------------------
// Composant maison sur l'élément <dialog> (fenêtre modale du navigateur) : role="dialog", aria-modal, titre lié
// (aria-labelledby), focus au premier champ et piégé (Tab, Maj+Tab bouclent), Échap ou ✕ ferment, clic sur le voile
// aussi, et le focus revient où il était.

function focusables(d) {
  return [...d.querySelectorAll('button, [href], input, select, textarea, summary, [tabindex]:not([tabindex="-1"])')]
    .filter((e) => !e.disabled && !e.closest("[hidden]") && e.getClientRects().length);
}

function ouvrirDialogue(sel, focus) {
  const d = $(sel);
  fermerMenus();
  cacherBulle();
  if (!d.open) {
    d.retour = document.activeElement;
    d.showModal();
  }
  const cible = (focus && $(focus)?.getClientRects().length ? $(focus) : null)
    || focusables(d).find((e) => !e.classList.contains("dialogue-fermer")) || d.querySelector(".dialogue-fermer");
  cible?.focus();
}

function brancherDialogues() {
  for (const d of document.querySelectorAll("dialog.dialogue")) {
    d.setAttribute("role", "dialog");
    d.setAttribute("aria-modal", "true");
    for (const b of d.querySelectorAll("[data-fermer]")) b.addEventListener("click", () => d.close());
    for (const b of d.querySelectorAll(".dialogue-fermer")) b.innerHTML = icone("fermer", 18);
    d.addEventListener("keydown", (ev) => {
      if (ev.key !== "Tab") return;
      const f = focusables(d);
      if (!f.length) return;
      const i = f.indexOf(document.activeElement);
      if (ev.shiftKey && i <= 0) { ev.preventDefault(); f.at(-1).focus(); }
      else if (!ev.shiftKey && i === f.length - 1) { ev.preventDefault(); f[0].focus(); }
    });
    // Clic sur le voile (hors du cadre) : fermer, sans fermer sur une sélection de texte qui y finit.
    let dehors = false;
    d.addEventListener("pointerdown", (ev) => { dehors = ev.target === d; });
    d.addEventListener("click", (ev) => { if (dehors && ev.target === d) d.close(); dehors = false; });
    d.addEventListener("close", () => {
      const r = d.retour;
      d.retour = null;
      if (r?.isConnected && r !== document.body) r.focus({ preventScroll: true });
    });
  }
}

// --- menus contextuels (étape 5, § 5) -------------------------------------------------------------------------
// Un seul composant (`ouvrirMenu`), alimenté par le type de l'objet visé (`MENUS_CONTEXTUELS`) : clic droit, touche
// Menu ou Maj+F10 (sur la sélection ou l'élément qui a le focus), appui long au toucher. En tête, l'objet visé ; la
// première action en gras (celle du double-clic) ; « Supprimer » en dernier, en rouge ; entrées grisées avec leur raison.
// Le clic droit sélectionne l'objet qui ne l'était pas ; sur une sélection multiple, le menu porte sur toute la sélection.

const contextuel = { clavierLe: 0, appui: null };

/** Objets de la page sélectionnés : la sélection principale, puis ceux ajoutés par Maj+clic. */
function selectionCourante() {
  if (!etat.selection) return [];
  return [etat.selection, ...(etat.selectionPlus || []).filter((x) => x.id !== etat.selection.id)];
}

/** Maj+clic sur un objet de la page : ajouté à la sélection, ou retiré s'il y était. */
function basculerDansSelection(c) {
  if (!CHEMINS[c.type]) return;
  const choisis = selectionCourante();
  const i = choisis.findIndex((x) => x.id === c.id);
  if (i >= 0) choisis.splice(i, 1); else choisis.push({ type: c.type, id: c.id });
  etat.selection = choisis[0] || null;
  etat.selectionPlus = choisis.slice(1);
  marquerSelection();
}

/** Appareil d'un objet de la page : sa représentation, sa fonction (`data-fonction`), son câble ou son repère. */
function appareilDeElement(el) {
  const s = etat.schema;
  if (!s || !el) return {};
  const rep = el.dataset.id ? trouverRepresentation(el.dataset.id) : null;
  if (rep) return rep;
  const fonction = el.dataset.fonction;
  let ap = fonction ? s.appareils.find((a) => a.fonctions.some((f) => f.id === fonction)) : null;
  if (!ap && el.dataset.cable) ap = s.appareils.find((a) => a.id === el.dataset.cable);
  if (!ap && el.dataset.appareil) ap = s.appareils.find((a) => a.repere === el.dataset.appareil);
  if (!ap && el.dataset.type === "point_appareil") return appareilDeElement(el.parentElement?.closest("[data-type=boite_noire]"));
  return { ap: ap || null, f: ap?.fonctions.find((f) => f.id === fonction) || null, pl: null };
}

/** Contexte d'un objet de la page (`[data-type]` du rendu) : tout ce que les menus et leurs actions lisent. */
function contexteObjetPage(el) {
  const type = el.dataset.type, id = el.dataset.id;
  const { ap = null, f = null, pl = null } = appareilDeElement(el);
  const p = pageCourante();
  const objet = el.dataset.objet || null;
  const sousType = type === "objet" || type === "objet_implantation" || type === "accessoire_implantation" ? t(objet || "") : "";
  const titre = ap ? ap.repere : type === "objet_implantation" ? el.dataset.designation || t(`sel_${type}`) : t(`sel_${type}`);
  return { type, id, el, ap, f, pl, page: p, typePage: p?.type, genre: ap ? genreAppareil(ap) : null,
           variantes: (el.dataset.variantes || "").split(" ").filter(Boolean), variante: el.dataset.variante || null,
           objet, noeud: el.dataset.noeud || null, unifilaire: !!el.dataset.unifilaire, paire: el.dataset.representation === "paire",
           vueEnsemble: !!el.dataset.vueEnsemble, externe: el.dataset.externe === "true", cle: el.dataset.cle || null,
           sourceEtoile: el.dataset.sourceEtoile === "true", tousRenvois: el.dataset.tousRenvois === "true",
           potentiel: el.dataset.potentiel ? +el.dataset.potentiel : null, definition: type === "definition" ? id : null,
           lien: el.dataset.lienUrl || el.querySelector("[data-lien-url]")?.dataset.lienUrl || null,
           cable: type === "definition_cable" || type === "blindage" ? (el.dataset.cable || ap?.id || null) : null,
           entete: { titre, mono: !!ap || type === "objet_implantation",
                     sous: [ap ? t(`sel_${type}`) : sousType, ap ? (ap.article || texteLangue(ap.libelle)) : ""].filter(Boolean).join(" · ") } };
}

/** Segment de liaison (trait du schéma) sous le pointeur, à quelques pixels près : son potentiel. */
function filSous(ev) {
  const s = svg();
  if (!s) return null;
  const p = s.createSVGPoint();
  p.x = ev.clientX; p.y = ev.clientY;
  const { x, y } = p.matrixTransform(s.getScreenCTM().inverse());
  const tol = 5 / Math.max(etat.zoom, 0.01);
  const pres = ([x1, y1], [x2, y2]) => {
    const dx = x2 - x1, dy = y2 - y1, l2 = dx * dx + dy * dy;
    const k = l2 ? Math.max(0, Math.min(1, ((x - x1) * dx + (y - y1) * dy) / l2)) : 0;
    return Math.hypot(x - (x1 + k * dx), y - (y1 + k * dy)) <= tol;
  };
  for (const l of s.querySelectorAll("line.fil[data-potentiel]")) {
    const a = ["x1", "y1", "x2", "y2"].map((n) => +l.getAttribute(n));
    if (pres([a[0], a[1]], [a[2], a[3]])) return l;
  }
  return null;
}

function contexteFil(l) {
  const nom = l.querySelector("title")?.textContent || `P${l.dataset.potentiel}`;
  const p = pageCourante();
  return { type: "fil", el: l, potentiel: +l.dataset.potentiel, nomPotentiel: nom, page: p, typePage: p?.type,
           entete: { titre: nom, sous: t("potentiel_court") } };
}

function contexteZone() {
  const p = pageCourante();
  if (!p) return null;
  return { type: "page_vide", objet: { type: "page_vide", page: p, typePage: p.rapport ? "rapport" : p.type,
           entete: { titre: p.nom_complet, sous: p.nom || t(p.rapport ? "type_page_rapport" : `type_page_${p.type}`) } } };
}

function contexteSelectionMultiple() {
  const choisis = selectionCourante();
  const ids = [...new Set(choisis.map((x) => trouverRepresentation(x.id)?.ap.id).filter(Boolean))];
  return { type: "selection_multiple", objet: { type: "selection_multiple", ids, cables: false, page: pageCourante(),
           entete: { titre: t("n_objets", { n: choisis.length }), sous: ids.length ? t("n_appareils", { n: ids.length }) : "", mono: false } } };
}

/** Contexte de l'élément visé (clic droit, touche Menu) : objet de la page, ligne d'un navigateur, page de
 *  l'arborescence, onglet… `ev` : clic de la souris (position sur la page) ; sinon le clavier (la sélection). */
function contexteDe(cible, ev = null) {
  if (!cible) return null;
  if (cible.closest?.("#page")) {
    if (!etat.page) return null;
    if (etat.outil !== "selection") return contexteZone();  // outil armé : terminer l'outil, insérer, zoom
    const com = cible.closest?.("[data-commentaire]");
    if (com && commentaireParId(com.dataset.commentaire)) {
      return { type: "commentaire", objet: contexteCommentaire(commentaireParId(com.dataset.commentaire)) };
    }
    let el = cible.closest("[data-type]");
    if (el && (!CHEMINS[el.dataset.type] || !el.dataset.id)) el = null;  // cadre, rapport, garde, nuage, pont : la page
    if (el) {
      const choisis = selectionCourante();
      if (choisis.length > 1 && choisis.some((x) => x.id === el.dataset.id)) return contexteSelectionMultiple();
      if (etat.selection?.id !== el.dataset.id || choisis.length > 1) {
        etat.selection = { type: el.dataset.type, id: el.dataset.id };
        etat.selectionPlus = [];
        marquerSelection();
      }
      const o = contexteObjetPage(el);
      return { type: o.type, objet: o };
    }
    const fil = cible.closest?.("line.fil[data-potentiel]") || (ev && filSous(ev));
    if (fil) return { type: "fil", objet: contexteFil(fil) };
    return contexteZone();
  }
  for (let n = cible; n && n !== document.body; n = n.parentElement) {
    if (typeof n._contexte === "function") {
      const c = n._contexte();
      if (c) c.el = n;
      return c;
    }
  }
  if (cible.closest?.("#zone") && !cible.closest("#vue-3d, #vue-usinages, #trace2d, button")) return contexteZone();
  return null;
}

/** Contexte au clavier : l'élément qui a le focus (arbre, onglet, ligne), sinon la sélection de la page, sinon la page. */
function contexteClavier() {
  const actif = document.activeElement;
  if (actif && actif !== document.body && !actif.closest("#barre-menus, #barre-outils, #barre-etat, #menus")) {
    const c = contexteDe(actif);
    if (c) {
      const r = actif.getBoundingClientRect();
      return { c, position: { x: r.left + Math.min(24, r.width / 2), y: r.bottom - 2 }, retour: actif };
    }
  }
  if (!etat.page || document.body.classList.contains("accueil")) return null;
  // Outil armé (symbole à poser, macro…) : comme le clic droit, le menu de la page (terminer l'outil, zoom), pas
  // celui du dernier objet sélectionné.
  if (etat.outil !== "selection") return { c: contexteZone(), position: centreZone() };
  const choisis = selectionCourante();
  if (choisis.length > 1) {
    const r = svg()?.querySelector(`[data-id="${choisis[0].id}"]`)?.getBoundingClientRect();
    return { c: contexteSelectionMultiple(), position: r ? { x: r.left + r.width / 2, y: r.top + r.height / 2 } : centreZone() };
  }
  const el = etat.selection && svg()?.querySelector(`[data-id="${etat.selection.id}"]`);
  if (el) {
    const o = contexteObjetPage(el);
    const r = el.getBoundingClientRect();
    return { c: { type: o.type, objet: o }, position: { x: r.left + r.width / 2, y: r.top + r.height / 2 } };
  }
  return { c: contexteZone(), position: centreZone() };
}

function centreZone() {
  const r = $("#zone").getBoundingClientRect();
  return { x: r.left + r.width / 2, y: r.top + r.height / 3 };
}

/** Ouvre le menu contextuel du contexte `c` à `position` ({ x, y }) ; `clavier` : focus sur la première entrée. */
async function ouvrirContexte(c, position, { clavier = false, retour = null } = {}) {
  const fabrique = c && MENUS_CONTEXTUELS[c.type];
  if (!fabrique) return false;
  const o = c.objet;
  if (o.definition && o.potentiel == null) {  // définition de potentiel : son potentiel, d'après le navigateur
    const p = (await potentielsDuProjet()).find((x) => x.definitions.some((d) => d.id === o.definition));
    if (p) { o.potentiel = p.numero; o.nomPotentiel = p.nom; o.entete.sous = [o.entete.sous, p.nom].filter(Boolean).join(" · "); }
  }
  cacherBulle();
  fermerRecherche?.();
  menus.retour = retour || (document.activeElement !== document.body ? document.activeElement : null);
  const e = o.entete || {};
  ouvrirMenu(fabrique(o), position, { objet: o, entete: e, contexte: true, focus: clavier ? "premier" : null,
                                      etiquette: t("menu_contextuel_de", { o: [e.titre, e.sous].filter(Boolean).join(" · ") }) });
  return true;
}

/** Clic droit : le menu de l'objet visé ; ailleurs (champ de saisie, barre), le menu du navigateur reste. */
function surMenuContextuel(ev) {
  if (ev.target.closest?.("#menus")) { ev.preventDefault(); return; }
  if (Date.now() - contextuel.clavierLe < 700) { ev.preventDefault(); return; }  // déjà ouvert par la touche Menu
  if (ev.target.closest?.("input, textarea, select, [contenteditable]")) return;
  const c = contexteDe(ev.target, ev);
  if (!c) return;
  ev.preventDefault();
  etat.pointeurContexte = ev.target.closest?.("#page") && etat.pointeur ? { ...etat.pointeur } : null;  // Coller : ici
  ouvrirContexte(c, { x: ev.clientX, y: ev.clientY }).catch((e) => message(e.message, true));
}

/** Boucle de focus d'un dialogue modal (WAI-ARIA, « dialog (modal) ») : Tab après le dernier élément revient au
 *  premier, Maj+Tab avant le premier va au dernier, sans sortir vers la barre du navigateur. Le dialogue visé est
 *  celui qui a le focus, sinon le dernier ouvert. */
function boucleFocus(ev) {
  if (ev.key !== "Tab" || ev.ctrlKey || ev.altKey || ev.metaKey) return;
  const ouverts = [...document.querySelectorAll("dialog[open]")];
  const d = ouverts.find((x) => x.contains(document.activeElement)) || ouverts.at(-1);
  if (!d) return;
  const elements = [...d.querySelectorAll('a[href], button, input, select, textarea, [tabindex]:not([tabindex="-1"]), [contenteditable="true"]')]
    .filter((e) => !e.disabled && e.getClientRects().length && !e.closest("[hidden], [inert]"));
  if (!elements.length) return;
  const ici = document.activeElement;
  if (ev.shiftKey && (ici === elements[0] || !d.contains(ici))) { ev.preventDefault(); elements.at(-1).focus(); }
  else if (!ev.shiftKey && (ici === elements.at(-1) || !d.contains(ici))) { ev.preventDefault(); elements[0].focus(); }
}

/** Touche Menu ou Maj+F10 : le menu de ce qui a le focus, ou de la sélection de la page. */
function menuContextuelClavier() {
  const k = contexteClavier();
  if (!k?.c) return false;
  contextuel.clavierLe = Date.now();
  ouvrirContexte(k.c, k.position, { clavier: true, retour: k.retour }).catch((e) => message(e.message, true));
  return true;
}

/** Appui long au toucher (tablette) : le menu contextuel, comme le clic droit. */
function appuiLong(ev) {
  if (ev.pointerType !== "touch") return;
  clearTimeout(contextuel.appui?.minuteur);
  const debut = { x: ev.clientX, y: ev.clientY, cible: ev.target };
  contextuel.appui = { ...debut, minuteur: setTimeout(() => {
    contextuel.appui = null;
    const c = contexteDe(debut.cible, { clientX: debut.x, clientY: debut.y });
    if (c) { contextuel.clavierLe = Date.now(); ouvrirContexte(c, { x: debut.x, y: debut.y }); }
  }, 550) };
}
function finAppuiLong(ev) {
  const a = contextuel.appui;
  if (!a) return;
  if (ev.type === "pointermove" && Math.hypot(ev.clientX - a.x, ev.clientY - a.y) < 8) return;
  clearTimeout(a.minuteur);
  contextuel.appui = null;
}

/** Double-clic sur un objet de la page : son action principale (la première entrée active de son menu). */
function doubleClicPage(ev) {
  if (etat.outil !== "selection" || ev.button !== 0) return;
  const el = ev.target.closest?.("[data-type]");
  if (!el || !CHEMINS[el.dataset.type] || !el.dataset.id) return;
  const o = contexteObjetPage(el);
  executerPrincipale(o.type, o);
}

function executerPrincipale(type, o) {
  const id = (MENUS_CONTEXTUELS[type]?.(o) || []).find((e) => {
    if (typeof e !== "string" || e === "|") return false;
    const a = ACTIONS[e];
    const s = etatAction(a, o);
    return s.visible && s.actif && !a.coche;
  });
  if (id) executer(id, o);
}

// Sous-menus calculés : Aller à (renvois croisés), Variante, Insérer, pages d'un potentiel.

/** Aller à : les autres représentations de l'appareil (ou de la fonction), page à droite ; l'implantation ; le
 *  navigateur d'appareils filtré sur le repère. */
function entreesAllerA(o) {
  const ap = o?.ap;
  if (!ap) return [{ libelle: t("prop_aucun_renvoi"), actif: false }];
  const pages = Object.fromEntries((etat.schema?.pages || []).map((p) => [p.id, p]));
  const ici = o.pl?.id ?? o.id;
  const autres = [], implantees = [];
  for (const g of o.type === "fonction" ? [o.f] : ap.fonctions) {
    for (const x of g.placements || []) {
      if (x.id === ici) continue;
      const page = pages[x.page];
      const e = { libelle: `${nomFonction(g)} · ${t(`sel_${x.type || "placement"}`)}`, detail: page ? `/${page.numero}` : "",
                  faire: () => allerRepresentation(x) };
      (x.type === "implantation" ? implantees : autres).push(e);
      if (x.type === "implantation") e.libelle = t("prop_voir_implantation", { p: page?.nom_complet ?? "" }).replace(/\s*→$/, "");
    }
  }
  const sorties = autres.length ? autres : [{ libelle: t("prop_aucun_renvoi"), actif: false }];
  return [...sorties, "|", ...implantees, { libelle: t("a_ligne_rapport"), faire: () => allerLigneRapport(ap) },
          { libelle: t("a_dans_navigateur", { r: ap.repere }), faire: () => filtrerAppareils(ap.repere) }];
}

/** Aller à › Ligne de nomenclature : la page de rapport qui porte l'appareil (une nomenclature d'abord ; plusieurs :
 *  au choix), ouverte, la ligne mise en évidence. */
async function allerLigneRapport(ap) {
  let lignes;
  try { lignes = await api(`/appareils/${ap.id}/lignes_rapport`); } catch (e) { message(e.message, true); return; }
  if (!lignes.length) { message(() => t("aucune_ligne_rapport", { r: ap.repere }), true); return; }
  let x = lignes[0];
  if (lignes.length > 1) {
    const v = await saisir({ titre: t("a_ligne_rapport"), champs: [{ nom: "choix", libelle: t("ligne_rapport"), type: "liste", valeur: "0",
      options: lignes.map((l, i) => ({ valeur: String(i), libelle: `${l.nom} · ${l.titre || l.formulaire || ""} · ${t("ligne_n", { n: l.ligne + 1 })}` })) }] });
    if (v === null) return;
    x = lignes[+v.choix];
  }
  if (x.page !== etat.page) await choisirPage(x.page);
  marquerLigneRapport(x.ligne, ap.repere);
}

/** Met en évidence la ligne `i` de la page de rapport ouverte (fond de la ligne). */
function marquerLigneRapport(i, repere) {
  const s = svg();
  s?.querySelectorAll(".ligne-visee").forEach((e) => e.classList.remove("ligne-visee"));
  const g = s?.querySelector(`.ligne-rapport[data-ligne="${i}"]`);
  if (!g) return;
  g.classList.add("ligne-visee");
  message(() => t("ligne_rapport_visee", { r: repere, n: i + 1 }));
}

function raisonPage() {
  const v = verrouAutre();
  return !etat.ecriture ? t("r_lecture") : v ? t("r_page_verrouillee", { q: v.detenteur }) : !ecriturePage() ? t("r_page_lecture") : "";
}

/** Variante › A à H, selon les variantes admises par le symbole ; la variante actuelle cochée. */
function entreesVariantes(o) {
  const raison = raisonPage();
  return VARIANTES.filter((v) => o.variantes.includes(v)).map((v) => ({
    libelle: t("variante_n", { v }), groupe: "variante", coche: v === o.variante, actif: !raison, raison,
    faire: () => (v === o.variante ? null : ecrire(`/${CHEMINS[o.type]}/${o.id}`, "PATCH", { variante: v })) }));
}

/** Insérer › les outils de la page (implantation : ses outils, puis le dessin libre). */
function entreesInsertion(o) {
  const insertion = MENUS.find((m) => m.cle === "menu_insertion").entrees;
  const implantation = insertion.find((e) => e.cle === "a_implantation")?.sous || [];
  if (o?.typePage === "implantation") return [...implantation, "|", ...GROUPE_DESSIN.ids, "|", "macro"];
  if (o?.typePage === "garde") return [...GROUPE_DESSIN.ids];
  return insertion.filter((e) => typeof e === "string" || e.cle !== "a_implantation");
}

/** Pages où passe un potentiel (navigateur des potentiels). */
function entreesPagesPotentiel(o) {
  const pages = o?.ligne?.pages || [];
  if (!pages.length) return [{ libelle: t("aucune_page"), actif: false }];
  return pages.map((p) => ({ libelle: p.nom_page, mono: true, coche: p.id === etat.page, groupe: "page", faire: () => choisirPage(p.id) }));
}

// Actions des menus contextuels.

/** Propriétés : le panneau droit montré, section Propriétés dépliée, focus sur ses onglets. */
function montrerProprietes() {
  montrerPanneau("droite", true);
  const b = $("#bloc-proprietes .bloc-bascule");
  if (b.getAttribute("aria-expanded") === "false") replierBloc(b, false);
  proprietes.onglet = "general";
  afficherProprietes();
  const cible = $("#proprietes [role=tab][aria-selected=true]") || b;
  cible.focus({ preventScroll: true });
  $("#bloc-proprietes").scrollIntoView({ block: "nearest" });
}

/** Câble (panneau du câble, dans les propriétés) : ouvert et montré. */
async function montrerCable(id) {
  await ouvrirCable(id);
  montrerPanneau("droite", true);
  const b = $("#bloc-proprietes .bloc-bascule");
  if (b.getAttribute("aria-expanded") === "false") replierBloc(b, false);
  $("#cable").scrollIntoView({ block: "nearest" });
}

/** Autre représentation d'un appareil : dans l'implantation (`versImplantation`) ou dans le schéma. */
function autreRepresentation(o, versImplantation) {
  if (!o?.ap) return null;
  const ici = o.pl?.id ?? o.id;
  const fonctions = o.f ? [o.f, ...o.ap.fonctions.filter((g) => g !== o.f)] : o.ap.fonctions;
  if (versImplantation && o.type === "implantation") return null;
  if (!versImplantation && o.type !== "implantation" && o.type !== "implantation_nav") return null;
  for (const g of fonctions) {
    const x = (g.placements || []).find((y) => y.id !== ici && (y.type === "implantation") === versImplantation);
    if (x) return x;
  }
  return null;
}

/** Changer d'article : câble et carte d'automate par leur fenêtre (réaffectation, points repris), sinon l'article de
 *  l'appareil (comme l'édition en masse, sur un seul). */
/** Symboles qui peuvent remplacer celui d'une représentation posée (« Symbol austauschen » d'EPLAN) : ceux de la fonction
 *  dans la bibliothèque du type de la page (unifilaire, vue d'ensemble, sinon multipolaire) ; le serveur vérifie le
 *  nombre de points de connexion. */
function symbolesRemplacement(o) {
  const voulues = o?.typePage === "unifilaire" ? ["unifilaire"] : o?.typePage === "vue_ensemble" ? ["vue_ensemble", "multipolaire"] : ["multipolaire"];
  return (o?.f?.symboles || []).filter((sy) => voulues.includes(sy.representation));
}

async function remplacerSymbole(o) {
  const actuel = o.el?.dataset.symbole || "";
  const v = await saisir({ titre: `${t("a_remplacer_symbole").replace(/…$/, "")} ${o.ap?.repere || ""}`.trim(), champs: [
    { nom: "symbole", libelle: t("nouveau_symbole"), type: "liste", valeur: actuel,
      options: symbolesRemplacement(o).map((sy) => ({ valeur: sy.code, libelle: libelleSymbole(sy) })) }] });
  if (v === null || !v.symbole || v.symbole === actuel) return;
  const r = await ecrire(`/placements/${o.id}`, "PATCH", { symbole: v.symbole });
  if (r) message(() => t(r.variante_a ? "symbole_remplace_a" : "symbole_remplace", { r: o.ap?.repere || "", a: actuel, b: r.symbole, v: o.variante || "" }));
}

async function changerArticleAppareil(ap) {
  if (ap.cable) { await montrerCable(ap.id); return changerArticleCable(); }
  if (ap.automate) { await ouvrirAutomate(ap.id); return changerArticleAutomate(); }
  const v = await saisir({ titre: `${t("a_changer_article").replace(/…$/, "")} ${ap.repere}`, champs: [
    { nom: "article", libelle: t("article"), requis: true, articles: true, valeur: ap.article || "" }] });
  if (v === null || !v.article || v.article === ap.article) return;
  const r = await ecrire(`/projets/${etat.projet}/appareils`, "PATCH", { appareils: [ap.id], valeurs: { article: v.article } });
  if (r) message(() => [t("modifies_n", { n: r.modifies.length }), ...(r.articles || []).map(texteRapportArticle)].join(" — "));
}

async function modifierInterruption(o) {
  const v = await saisir({ titre: t("interruption"), champs: [{ nom: "cle", libelle: t("cle"), requis: true, valeur: o.cle || "",
    suggestions: [...new Set((etat.schema?.potentiels || []).map((x) => x.nom).filter(Boolean))] }] });
  if (v?.cle && v.cle !== o.cle) await ecrire(`/interruptions/${o.id}`, "PATCH", { cle: v.cle });
}

function ouvrirLien(url) {
  if (!/^(https?|mailto|ftp|file):/i.test(url)) { message(() => t("lien_document", { l: url })); return; }
  window.open(url, "_blank", "noopener");
}

async function accessoiresProposes(o) {
  const type = o.type === "implantation" ? "placements_implantation" : "objets_implantation";
  const liste = await api(`/${type}/${o.id}/propositions`);
  if (!liste.length) { message(() => t("aucun_accessoire_propose")); return; }
  proposerAccessoires(type, liste);
}

async function potentielsDuProjet() {
  try { return await api(`/projets/${etat.projet}/potentiels`); } catch { return []; }
}

async function proprietesPotentiel(o) {
  const liste = await potentielsDuProjet();
  const p = liste.find((x) => x.numero === o.potentiel) || liste.find((x) => x.definitions.some((d) => d.id === o.definition));
  if (!p) { message(() => t("r_sans_potentiel"), true); return; }
  await modifierPotentiel(p);
}

/** Surligne sur la page les traits d'un potentiel (de nouveau : effacé ; Échap aussi). */
function surlignerPotentiel(n) {
  etat.surligne = etat.surligne === n ? null : n;
  marquerSurligne();
  if (etat.surligne != null) message(() => t("potentiel_surligne", { p: svg()?.querySelector(`[data-potentiel="${n}"] title, [data-potentiel="${n}"]`)?.textContent || `P${n}` }));
}

function marquerSurligne() {
  const s = svg();
  if (!s) return;
  for (const el of s.querySelectorAll(".surligne")) el.classList.remove("surligne");
  if (etat.surligne != null) for (const el of s.querySelectorAll(`[data-potentiel="${etat.surligne}"]`)) el.classList.add("surligne");
}

async function potentielDansNavigateur(o) {
  ecrireReglages("potentiels", { filtre: o.nomPotentiel || "" });
  etat.selNav.potentiels = new Set([String(o.potentiel)]);
  ouvrirNavigateur("#nav-potentiels");
  await afficherPotentiels();
}

/** Navigateur d'appareils (vue arbre) filtré sur un repère. */
function filtrerAppareils(repere) {
  ecrireReglages("appareils", { vue: "arbre" });
  marquerVues();
  $("#filtre").value = repere;
  afficherAppareils();
  ouvrirNavigateur("#nav-appareils", "#filtre");
}

function premiereNonPlacee(o) {
  if (!o?.ap || o.ap.cable) return null;
  return nonPlacees(o.ap)[0] || null;
}

/** Placer sur l'implantation : la page d'implantation ouverte, la première fonction non placée armée. */
async function placerSurImplantation(ap) {
  const p = pageImplantation();
  if (!p) return;
  if (p.id !== etat.page) await choisirPage(p.id);
  const x = etat.implantation;
  const f = x?.appareils.find((a) => a.id === ap.id || a.repere === ap.repere)?.fonctions.find((g) => !g.placements.length && g.largeur);
  if (!f) { message(() => t("rien_a_implanter", { r: ap.repere }), true); return; }
  if (pageLibre()) armerImplantation("fonction", f.id, f.repere, f.largeur, f.hauteur, f.rang || 0, f.fixation, f.degagements);
}

async function supprimerAppareils(ids) {
  const choisis = (etat.schema?.appareils || []).filter((a) => ids.includes(a.id));
  if (!choisis.length) return;
  const texte = choisis.length === 1 ? t("confirmer_supprimer_appareil", { r: choisis[0].repere })
    : t("confirmer_supprimer_appareils", { n: choisis.length, r: choisis.slice(0, 6).map((a) => a.repere).join(", ") + (choisis.length > 6 ? "…" : "") });
  if (!(await confirmer(texte, t("supprimer")))) return;
  let n = 0;
  for (const a of choisis) { if (!(await ecrire(`/appareils/${a.id}`, "DELETE"))) break; n++; }
  if (n) message(() => t("appareils_supprimes", { n }));
}

/** Supprimer une borne (entière : ses étages) ou une broche, après confirmation ; Ctrl+Z la rend avec ses symboles. */
async function supprimerBorneOuBroche(o, genre) {
  const id = o.borne ? o.borne.id : o.f.id;
  const r = o.borne ? `${o.bornier.repere}:${o.borne.borne}` : `${o.ap.repere}:${o.f.designation ?? o.f.nom}`;
  if (!(await confirmer(t(`confirmer_supprimer_${genre}`, { r }), t("supprimer")))) return;
  if (!(await ecrire(`/fonctions/${id}`, "DELETE"))) return;
  message(() => t(`${genre}_supprimee`, { r }));
  if (o.borne) await afficherBornier();
}

async function pontVersSuivante(o) {
  const x = o.borne, b = o.bornier;
  const i = b.bornes.indexOf(x);
  const suivante = b.bornes.slice(i + 1).find((y) => y.rang > x.rang && y.niveau === x.niveau);
  if (!suivante) { message(() => t("aucune_suivante"), true); return; }
  const type = await demander("type_pont", "enfichable", { titre: `${x.borne} → ${suivante.borne}`, champ: { type: "liste",
    options: TYPES_PONT.map((p) => ({ valeur: p, libelle: t(`pont_${p}`) })) } });
  if (type) await actionBornier(`/appareils/${b.id}/ponts`, "POST", { a: x.id, b: suivante.id, type });
}

async function detacherInsertion(i) {
  if (await confirmer(t("confirmer_detacher", { m: nomMacro(i.macro) }), t("detacher"))) await ecrire(`/insertions/${i.id}`, "DELETE");
}

/** Renommer une page (sa description ; numéro et structure inchangés). */
async function renommerPage(p) {
  const v = await saisir({ titre: `${t("a_renommer_page").replace(/…$/, "")} ${p.nom_complet}`, champs: [
    { nom: "nom", libelle: t("nom_page"), valeur: p.nom || "" }] });
  if (v === null || v.nom === (p.nom || "")) return;
  if (await ecrire(`/pages/${p.id}`, "PATCH", { nom: v.nom })) message(() => t("page_renommee", { p: p.nom_complet }));
}

// --- gestion des pages (navigateur de pages d'EPLAN) : propriétés, numéroter, couper, copier, coller ----------------

/** Pages choisies dans l'arborescence (Maj+clic), pour couper, copier ou numéroter plusieurs pages. */
function pagesChoisies() {
  if (!etat.pagesChoisies || etat.pagesChoisies.projet !== etat.projet) etat.pagesChoisies = Object.assign(new Set(), { projet: etat.projet });
  return etat.pagesChoisies;
}

function choisirPageArbre(id) {
  const c = pagesChoisies();
  if (c.has(id)) c.delete(id); else c.add(id);
  // la page ouverte fait partie du premier choix (Maj+clic sur une autre page : les deux)
  if (c.size === 1 && etat.page && !c.has(etat.page) && id !== etat.page && c.has(id)) c.add(etat.page);
  afficherArbrePages();
  message(() => t("pages_choisies_n", { n: c.size }));
}

/** Pages visées par une action de l'arborescence : celles d'un niveau de structure ; les pages choisies si la page
 *  visée en est ; sinon la page visée (ou ouverte). */
function pagesVisees(o) {
  const toutes = etat.schema?.pages || [];
  if (o?.type === "structure_pages") return o.pages || [];
  const p = o?.page || pageCourante();
  if (!p) return [];
  const c = pagesChoisies();
  return c.has(p.id) ? toutes.filter((x) => c.has(x.id)) : [p];
}

/** `nom=valeur ; nom=valeur` → objet (une valeur vide retire la propriété). */
function lireProprietesLibres(texte) {
  const r = {};
  for (const morceau of String(texte || "").split(";")) {
    const i = morceau.indexOf("=");
    if (i > 0) r[morceau.slice(0, i).trim()] = morceau.slice(i + 1).trim();
  }
  return r;
}

/** Propriétés de la page (« Seiteneigenschaften » d'EPLAN) : une page de rapport, ou en lecture seule, se montre
 *  dans le panneau Propriétés ; sinon la fenêtre des propriétés : numéro, structure, description, type, cadre,
 *  formulaire, échelle et vue, propriétés libres ; les appareils de la page suivent sa structure. */
async function proprietesPage(page) {
  const p = page || pageCourante();
  if (p && etat.ecriture && !p.rapport && !(p.verrou && !p.verrou.a_moi)) return modifierProprietesPage(p);
  if (page && page.id !== etat.page) await choisirPage(page.id);
  etat.selection = null;
  etat.selectionPlus = [];
  marquerSelection();
  montrerProprietes();
}

async function modifierProprietesPage(p) {
  const projet = etat.schema.projet;
  const types = projet.types_page || ["multipolaire"];
  const gardes = (projet.formulaires || []).filter((x) => x.usage === "garde");
  const libres = Object.entries(p.proprietes || {}).map(([k, v]) => `${k}=${v}`).join("; ");
  const impl = (x) => x.type === "implantation";
  const v = await saisir({ titre: t("proprietes_page_titre", { p: p.nom_complet }), champs: [
    { nom: "numero", libelle: t("numero_page"), valeur: p.numero, requis: true },
    { nom: "structure", libelle: t("structure_page"), valeur: p.structure || "", suggestions: structuresConnues(), aide: t("structure_aide") },
    { nom: "nom", libelle: t("nom_page"), valeur: p.nom || "" },
    { nom: "type", libelle: t("type_page"), type: "liste", valeur: p.type, aide: t("type_page_aide"),
      options: types.map((x) => ({ valeur: x, libelle: t(`type_page_${x}`) })) },
    { nom: "cartouche", libelle: t("cartouche_page"), type: "liste", valeur: p.cartouche || "",
      options: (projet.cartouches || []).map((x) => ({ valeur: x, libelle: x })) },
    ...(gardes.length ? [{ nom: "formulaire", libelle: t("formulaire_garde"), type: "liste", aide: t("seulement_garde"),
                           valeur: p.formulaire || gardes[0].code, options: gardes.map((g) => ({ valeur: g.code, libelle: g.libelle })) }] : []),
    { nom: "echelle", libelle: t("echelle_page"), valeur: p.echelle || "1:1", aide: t("seulement_implantation"),
      motif: /^\d+([.,]\d+)?(\s*:\s*\d+([.,]\d+)?)?$/ },
    { nom: "vue", libelle: t("vue"), type: "liste", valeur: p.vue || "face", aide: t("seulement_implantation"),
      options: ["face", "porte", "gauche", "droite"].map((x) => ({ valeur: x, libelle: t(`vue_${x}`) })) },
    { nom: "proprietes", libelle: t("proprietes_libres"), valeur: libres, aide: t("proprietes_libres_aide") },
    { nom: "suivre", libelle: t("appareils_suivent"), type: "case", valeur: true },
  ], envoyer: async (x) => {
    const corps = {};
    if (x.numero !== p.numero) corps.numero = x.numero;
    if (x.structure !== (p.structure || "")) corps.structure = x.structure;
    if (x.nom !== (p.nom || "")) corps.nom = x.nom;
    if (x.type !== p.type) corps.type = x.type;
    if (x.cartouche && x.cartouche !== p.cartouche) corps.cartouche = x.cartouche;
    if (x.type === "garde" && x.formulaire && (x.formulaire !== p.formulaire || x.type !== p.type)) corps.formulaire = x.formulaire;
    if (impl(x)) {
      if (x.echelle !== (p.echelle || "1:1")) corps.echelle = x.echelle;
      if (x.vue !== (p.vue || "face")) corps.vue = x.vue;
    }
    const avant = p.proprietes || {}, apres = lireProprietesLibres(x.proprietes);
    const props = { ...Object.fromEntries(Object.keys(avant).filter((k) => !(k in apres)).map((k) => [k, ""])), ...apres };
    if (Object.entries(props).some(([k, val]) => (avant[k] ?? "") !== val)) corps.proprietes = props;
    if (!Object.keys(corps).length) return null;
    corps.suivre = x.suivre;
    let r;
    try {
      r = await api(`/pages/${p.id}`, { method: "PATCH", body: corps });
    } catch (e) { return typeof texteRefus(e) === "function" ? texteRefus(e)() : e.message; }
    await recharger();
    message(() => [t("page_proprietes_ecrites", { p: (r.pages || [])[0]?.nom_complet || p.nom_complet }),
                   ...(r.appareils?.length ? [t("appareils_suivis", { l: r.appareils.map((a) => `${a.avant} → ${a.apres}`).join(", ") })] : [])].join(" — "));
    return null;
  } });
  return v;
}

/** Lignes d'un aperçu (avant → après), `*` devant un nom déjà pris, comme l'aperçu de la numérotation d'EPLAN, `×`
 *  devant une page qui ne pourra pas être écrite (verrou d'un autre utilisateur, droit), avec la raison du serveur. */
function texteApercuPages(lignes) {
  return lignes.map((x) => `${x.conflit ? "* " : x.bloquee ? "× " : "  "}${x.avant}  →  ${x.apres}${x.bloquee ? `  — ${x.bloquee}` : ""}`).join("\n")
    + (lignes.some((x) => x.conflit) ? `\n\n${t("apercu_conflit")}` : "")
    + (lignes.some((x) => x.bloquee) ? `\n\n${t("apercu_bloquee")}` : "");
}

/** Montre l'aperçu ; vrai si l'utilisateur valide, impossible tant qu'un nom est déjà pris ou qu'une page ne peut pas
 *  être écrite (la validation serait refusée en bloc) : le bouton d'écriture n'est alors pas proposé. Avec des pages
 *  bloquées et sans conflit, le bouton propose de les retirer : rend `"retirer"` (l'appelant refait l'aperçu sans elles). */
async function confirmerApercuPages(r, ok) {
  const c = r.lignes.filter((x) => x.change).length;
  const bloquees = r.lignes.filter((x) => x.bloquee).length;
  const retirer = bloquees > 0 && !r.conflits && bloquees < r.lignes.length;
  const seul = r.conflits || (bloquees && !retirer);
  const v = await saisir({ titre: t("apercu_pages_titre", { n: r.lignes.length, c }), texte: texteApercuPages(r.lignes),
                           ok: seul ? t("ok") : retirer ? t("apercu_retirer_bloquees", { n: bloquees }) : ok,
                           annuler: seul ? null : t("annuler") });
  if (v === null || seul) return false;
  return retirer ? "retirer" : true;
}

/** Aperçu (simulation) puis confirmation, jusqu'à une sélection écrivable : « Retirer les pages bloquées » refait
 *  l'aperçu sur les seules pages libres de la simulation, et le montre. Rend le corps à écrire, ou null (annulé, refus). */
async function apercuPagesEcrivable(chemin, corps, montrer, ok) {
  for (;;) {
    let a;
    try { a = await api(chemin, { method: "POST", body: { ...corps, simuler: true } }); }
    catch (e) { message(e.message, true); return null; }
    if (!(montrer || a.conflits || a.bloquees)) return corps;
    const c = await confirmerApercuPages(a, ok);
    if (c !== "retirer") return c ? corps : null;
    const bloquees = new Set(a.lignes.filter((x) => x.bloquee).map((x) => x.id));
    const garder = (corps.pages || a.lignes.map((x) => x.id)).map((id, i) => [id, i]).filter(([id]) => !bloquees.has(id));
    // Les numéros donnés page par page (coller) suivent l'ordre des pages : ceux des pages retirées partent avec elles.
    corps = { ...corps, pages: garder.map(([id]) => id), ...(corps.numeros ? { numeros: garder.map(([, i]) => corps.numeros[i]) } : {}) };
    montrer = true;  // la sélection a changé (et les numéros d'arrivée avec elle) : l'aperçu se montre à nouveau
  }
}

/** Numéroter les pages (« Seiten nummerieren » d'EPLAN) : pages choisies, une structure ou tout le projet ; départ,
 *  pas, intervalle, texte, sous-pages, par structure ; aperçu avant → après (noms pris marqués), puis écriture. */
async function numeroterPages(o) {
  const visees = o?.type === "page" || o?.type === "structure_pages" ? pagesVisees(o) : [];
  const portees = [
    ...(visees.length && o?.type === "page" ? [{ valeur: "selection", libelle: t("portee_selection", { n: visees.length }) }] : []),
    ...(o?.type === "structure_pages" ? [{ valeur: "selection", libelle: t("portee_structure", { s: o.structure || "—" }) }] : []),
    { valeur: "projet", libelle: t("portee_projet") }];
  const v = await saisir({ titre: t("numeroter_pages_titre"), champs: [
    { nom: "portee", libelle: t("portee_pages"), type: "liste", valeur: portees[0].valeur, options: portees },
    { nom: "debut", libelle: t("debut_numero"), valeur: "1", requis: true, motif: /^\d+$/ },
    { nom: "pas", libelle: t("pas_numero"), valeur: "1", requis: true, motif: /^[1-9]\d*$/ },
    { nom: "garder_intervalle", libelle: t("garder_intervalle"), type: "case", valeur: false, aide: t("garder_intervalle_aide") },
    { nom: "garder_texte", libelle: t("garder_texte"), type: "case", valeur: true },
    { nom: "sous_pages", libelle: t("sous_pages"), type: "liste", valeur: "garder",
      options: ["garder", "numeroter", "principales"].map((x) => ({ valeur: x, libelle: t(`sous_pages_${x}`) })) },
    { nom: "par_structure", libelle: t("par_structure"), type: "case", valeur: true },
    { nom: "apercu", libelle: t("apercu_resultat"), type: "case", valeur: true }] });
  if (v === null) return;
  const chemin = `/projets/${etat.projet}/numeroter-pages`;
  const corps = await apercuPagesEcrivable(chemin, {
    debut: +v.debut, pas: +v.pas, garder_intervalle: v.garder_intervalle, garder_texte: v.garder_texte,
    sous_pages: v.sous_pages, par_structure: v.par_structure,
    ...(v.portee === "selection" ? { pages: visees.map((p) => p.id) } : {}) }, v.apercu, t("a_numeroter_pages").replace(/…$/, ""));
  if (!corps) return;
  const r = await enOperation("numeroter", () => ecrire(`/projets/${etat.projet}/numeroter-pages`, "POST", corps));
  if (r) message(() => t("pages_numerotees", { n: r.changees }));
}

/** Couper ou copier des pages : retenues pour « Coller les pages » (les pages coupées restent jusqu'au collage). */
function pagesEnPresse(o, mode) {
  const ids = pagesVisees(o).filter((p) => !p.rapport).map((p) => p.id);
  if (!ids.length) return;
  // Les pages copiées se collent aussi dans un autre projet du profil (copie entre projets, comme EPLAN) : leur nom
  // et leur structure sont retenus, l'arbre de l'autre projet ne les montre pas.
  const pages = pagesVisees(o).filter((p) => !p.rapport).map((p) => ({ id: p.id, nom_complet: p.nom_complet, structure: p.structure }));
  etat.pressePages = { mode, ids, projet: etat.projet, codeProjet: etat.schema?.projet?.code || "", pages };
  afficherArbrePages();
  message(() => t("pages_en_presse", { n: ids.length, m: t(mode === "couper" ? "pages_mode_coupees" : "pages_mode_copiees") }));
}

/** Coller les pages copiées ou coupées sur un niveau de structure (ou la structure d'une page) : fenêtre « adapter la
 *  structure » d'EPLAN (structure d'arrivée, premier numéro ou numéros page par page, mode d'insertion des repères),
 *  aperçu des noms d'arrivée, puis copie (ou déplacement) en une opération. */
async function collerPages(o) {
  const pp = etat.pressePages;
  if (!pp?.ids.length) { message(() => t("r_presse_pages_vide"), true); return; }
  const autre = pp.projet !== etat.projet;
  if (autre && pp.mode !== "copier") { message(() => t("r_couper_autre_projet"), true); return; }
  const sources = autre ? pp.pages : (etat.schema?.pages || []).filter((p) => pp.ids.includes(p.id));
  if (!sources.length) { etat.pressePages = null; message(() => t("r_presse_pages_vide"), true); return; }
  const cible = o?.type === "structure_pages" ? o.structure : o?.page?.structure ?? sources[0].structure ?? "";
  const copie = pp.mode === "copier";
  const v = await saisir({ titre: t("coller_pages_titre", { n: sources.length }),
                           texte: (autre ? t("pages_autre_projet", { p: pp.codeProjet }) + dp() : "") + sources.map((p) => p.nom_complet).join(", "), champs: [
    { nom: "structure", libelle: t("structure_cible"), valeur: cible, suggestions: structuresConnues(), aide: t("structure_cible_aide") },
    { nom: "numero", libelle: t("premier_numero"), valeur: "", motif: /^\d+$/, aide: t("premier_numero_aide") },
    { nom: "numeros", libelle: t("numeros_pages"), valeur: "", aide: t("numeros_pages_aide") },
    ...(copie ? [{ nom: "appareils", libelle: t("mode_insertion_texte"), type: "liste", valeur: "nouveaux",
                   options: ["nouveaux", ...MODES_INSERTION].map((x) => ({ valeur: x, libelle: t(`insertion_${x}`) })) }] : []),
    { nom: "apercu", libelle: t("apercu_resultat"), type: "case", valeur: true }] });
  if (v === null) return;
  const numeros = v.numeros ? v.numeros.split(",").map((x) => x.trim()) : null;
  const chemin = `/projets/${etat.projet}/${copie ? "copier" : "deplacer"}-pages`;
  const corps = await apercuPagesEcrivable(chemin, {
    pages: sources.map((p) => p.id), structure: v.structure || null, numero: v.numero || null, ...(autre ? { source: pp.projet } : {}),
    ...(numeros ? { numeros } : {}), ...(copie ? { appareils: v.appareils } : {}) }, v.apercu, t("a_coller_pages").replace(/…$/, ""));
  if (!corps) return;
  const r = await enOperation(copie ? "copier" : "deplacer", () => ecrire(chemin, "POST", corps));
  if (!r) return;
  if (!copie) etat.pressePages = null;
  pagesChoisies().clear();
  afficherArbrePages();
  const renum = (r.renumerotations || []).map((x) => `${x.avant} → ${x.apres}`).join(", ");
  message(() => [t(copie ? "pages_collees" : "pages_deplacees", { n: r.pages.length }),
                 ...(renum ? [t("repere_renumerotes", { l: renum })] : []),
                 ...(r.appareils?.length && !copie ? [t("appareils_suivis", { l: r.appareils.map((x) => `${x.avant} → ${x.apres}`).join(", ") })] : [])].join(" — "));
  if (copie && r.pages[0]) await choisirPage(r.pages[0].id);
}

/** Liste au clavier (navigateur en arbre, objets d'implantation, macros insérées) : un seul arrêt de tabulation,
 *  flèches, Origine, Fin ; Entrée : le clic ; touche Menu : le menu contextuel. */
function listeAuClavier(hote, selecteur) {
  const items = [...hote.querySelectorAll(selecteur)];
  items.forEach((x, i) => { x.tabIndex = i ? -1 : 0; });
  if (hote._clavier) return;
  hote._clavier = true;
  hote.addEventListener("keydown", (ev) => {
    const tous = [...hote.querySelectorAll(selecteur)].filter((x) => x.getClientRects().length);
    const i = tous.indexOf(document.activeElement);
    if (i < 0) return;
    const aller = (x) => { if (!x) return; for (const y of tous) y.tabIndex = -1; x.tabIndex = 0; x.focus(); };
    const k = ev.key;
    if (k === "ArrowDown") aller(tous[i + 1]);
    else if (k === "ArrowUp") aller(tous[i - 1]);
    else if (k === "Home") aller(tous[0]);
    else if (k === "End") aller(tous.at(-1));
    else if (k === "Enter" || k === " ") tous[i].click();
    else return;
    ev.preventDefault();
    ev.stopPropagation();
  });
  hote.addEventListener("focusin", (ev) => {
    const it = ev.target.closest?.(selecteur);
    if (it) for (const y of hote.querySelectorAll(selecteur)) y.tabIndex = y === it ? 0 : -1;
  });
}

// --- onglets des pages ouvertes (zone centrale, § 3) -------------------------------------------------------------
// Une page s'ouvre dans l'onglet actif (arborescence, renvois, page précédente / suivante), ou dans un nouvel onglet
// (clic du milieu, Ctrl+clic, menu contextuel « Ouvrir dans un nouvel onglet »). Fermer (×, clic du milieu, Ctrl+W),
// réordonner (glisser, Ctrl+Maj+← →), passer d'un onglet à l'autre (Ctrl+Tab, ou Alt+Page suiv. dans un navigateur
// web). Retenus par projet et par navigateur web (`tableau.onglets.<projet>`, lecture protégée).

etat.onglets = { projet: null, pages: [], actif: null, nouveau: false };

function cleOnglets(projet = etat.projet) { return `tableau.onglets.${projet}`; }

function lireOnglets(projet) {
  try {
    const v = JSON.parse(lireMemo(cleOnglets(projet)) || "null");
    return { pages: Array.isArray(v?.pages) ? v.pages.filter((x) => typeof x === "string").slice(0, 40) : [],
             actif: typeof v?.actif === "string" ? v.actif : null };
  } catch { return { pages: [], actif: null }; }
}

function ecrireOnglets() {
  const o = etat.onglets;
  if (o.projet) ecrireMemo(cleOnglets(o.projet), JSON.stringify({ pages: o.pages, actif: o.actif }));
}

/** Projet ouvert : ses onglets retenus (pages encore présentes) ; rend la page active à rouvrir. */
function chargerOnglets() {
  const o = etat.onglets, lu = lireOnglets(etat.projet);
  const ids = new Set((etat.schema?.pages || []).map((p) => p.id));
  o.projet = etat.projet;
  o.pages = lu.pages.filter((id, i, l) => ids.has(id) && l.indexOf(id) === i);
  o.actif = o.pages.includes(lu.actif) ? lu.actif : o.pages[0] || null;
  return o.actif;
}

/** Page affichée : son onglet devient l'onglet actif (créé à la place de l'actif, ou à sa suite si `nouveau`). */
function noterOnglet(id) {
  const o = etat.onglets;
  const nouveau = o.nouveau;
  o.nouveau = false;
  if (id && !o.pages.includes(id)) {
    const i = o.pages.indexOf(o.actif);
    if (nouveau || i < 0) o.pages.splice(i < 0 ? o.pages.length : i + 1, 0, id);
    else o.pages[i] = id;
  }
  o.actif = id || null;
  ecrireOnglets();
  afficherOnglets();
}

async function ouvrirPageOnglet(id, nouveau) {
  if (id === etat.page) { afficherOnglets(); return; }
  etat.onglets.nouveau = !!nouveau && !etat.onglets.pages.includes(id);
  await choisirPage(id);
}

function rangOnglet(o) { return etat.onglets.pages.indexOf(o?.page?.id ?? etat.page); }

async function changerOnglet(sens) {
  const o = etat.onglets, n = o.pages.length;
  if (n < 2) return;
  const i = o.pages.indexOf(etat.page);
  await choisirPage(o.pages[((i < 0 ? 0 : i) + sens + n) % n]);
  $(`#onglets-pages [data-page="${etat.page}"]`)?.focus({ preventScroll: true });
}

async function fermerOnglet(id) {
  const o = etat.onglets, i = o.pages.indexOf(id);
  if (i < 0 && id !== etat.page) return;
  if (i >= 0) o.pages.splice(i, 1);
  if (id !== etat.page) { ecrireOnglets(); afficherOnglets(); return; }
  const suivant = o.pages[Math.min(Math.max(i, 0), o.pages.length - 1)];
  o.actif = suivant || null;
  ecrireOnglets();
  if (suivant) { await choisirPage(suivant); return; }
  etat.sansPage = true;  // plus d'onglet : aucune page (l'arborescence en rouvre une)
  $("#choix-page").value = "";
  await choisirPage();
}

async function fermerAutresOnglets(id) {
  const o = etat.onglets;
  o.pages = o.pages.filter((x) => x === id);
  if (!o.pages.length && id) o.pages = [id];
  ecrireOnglets();
  if (id && id !== etat.page) await choisirPage(id); else afficherOnglets();
}

function deplacerOnglet(id, sens) {
  const o = etat.onglets, i = o.pages.indexOf(id), j = i + sens;
  if (i < 0 || j < 0 || j >= o.pages.length) return;
  [o.pages[i], o.pages[j]] = [o.pages[j], o.pages[i]];
  ecrireOnglets();
  afficherOnglets();
  $(`#onglets-pages [data-page="${id}"]`)?.focus({ preventScroll: true });
}

function afficherOnglets() {
  const barre = $("#onglets-pages");
  if (!barre) return;
  const o = etat.onglets;
  const pages = Object.fromEntries((etat.schema?.pages || []).map((p) => [p.id, p]));
  o.pages = o.pages.filter((id) => pages[id]);
  const focus = barre.contains(document.activeElement) ? document.activeElement.dataset.page : null;
  barre.replaceChildren();
  barre.setAttribute("aria-label", t("onglets_pages"));
  barre.hidden = !etat.projet;
  for (const id of o.pages) {
    const p = pages[id], actif = id === etat.page;
    const nom = p.nom || t(p.rapport ? "type_page_rapport" : `type_page_${p.type}`);
    const b = document.createElement("div");
    b.className = "onglet-page" + (actif ? " actif" : "");
    b.setAttribute("role", "tab");
    b.setAttribute("aria-selected", String(actif));
    b.setAttribute("aria-controls", "zone");
    b.setAttribute("aria-label", `${p.nom_complet} ${nom}`);
    b.dataset.page = id;
    b.dataset.bulle = `${p.nom_complet} — ${nom}`;
    b.dataset.bulleRaison = t("onglet_aide");
    b.tabIndex = actif ? 0 : -1;
    b.draggable = true;
    b.innerHTML = `${icone(iconePage(p), 15)}<span class="onglet-numero mono"></span><span class="onglet-nom"></span>`;
    b.querySelector(".onglet-numero").textContent = p.numero;
    b.querySelector(".onglet-nom").textContent = nom;
    const x = document.createElement("button");
    x.type = "button";
    x.className = "onglet-fermer";
    x.tabIndex = -1;
    x.setAttribute("aria-label", `${t("a_fermer_onglet")} ${p.nom_complet}`);
    x.innerHTML = icone("fermer", 14);
    x.onclick = (ev) => { ev.stopPropagation(); fermerOnglet(id); };
    b.append(x);
    b.onclick = () => { if (!actif) choisirPage(id); };
    b.onauxclick = (ev) => { if (ev.button === 1) { ev.preventDefault(); fermerOnglet(id); } };
    b.onmousedown = (ev) => { if (ev.button === 1) ev.preventDefault(); };  // pas de défilement automatique
    b._contexte = () => ({ type: "onglet", objet: { type: "onglet", page: p, entete: { titre: p.nom_complet, sous: nom } } });
    b.ondragstart = (ev) => { ev.dataTransfer.setData("text/x-tableau-onglet", id); ev.dataTransfer.effectAllowed = "move"; b.classList.add("glisse"); };
    b.ondragend = () => { b.classList.remove("glisse"); for (const y of barre.children) y.classList.remove("avant", "apres"); };
    b.ondragover = (ev) => {
      if (!ev.dataTransfer.types.includes("text/x-tableau-onglet")) return;
      ev.preventDefault();
      const r = b.getBoundingClientRect(), apres = ev.clientX > r.left + r.width / 2;
      b.classList.toggle("apres", apres);
      b.classList.toggle("avant", !apres);
    };
    b.ondragleave = () => b.classList.remove("avant", "apres");
    b.ondrop = (ev) => {
      const de = ev.dataTransfer.getData("text/x-tableau-onglet");
      if (!de || de === id) return;
      ev.preventDefault();
      const r = b.getBoundingClientRect(), apres = ev.clientX > r.left + r.width / 2;
      o.pages.splice(o.pages.indexOf(de), 1);
      o.pages.splice(o.pages.indexOf(id) + (apres ? 1 : 0), 0, de);
      ecrireOnglets();
      afficherOnglets();
    };
    barre.append(b);
  }
  if (focus) barre.querySelector(`[data-page="${focus}"]`)?.focus({ preventScroll: true });
  barre.querySelector(".actif")?.scrollIntoView({ block: "nearest", inline: "nearest" });
}

function toucheOngletsPages(ev) {
  const barre = $("#onglets-pages"), tous = [...barre.querySelectorAll("[role=tab]")];
  const i = tous.indexOf(document.activeElement);
  if (i < 0) return;
  const id = tous[i].dataset.page, k = ev.key;
  const aller = (x) => { if (!x) return; for (const y of tous) y.tabIndex = -1; x.tabIndex = 0; x.focus(); };
  if ((ev.ctrlKey || ev.metaKey) && ev.shiftKey && (k === "ArrowLeft" || k === "ArrowRight")) deplacerOnglet(id, k === "ArrowLeft" ? -1 : 1);
  else if (k === "ArrowRight") aller(tous[(i + 1) % tous.length]);
  else if (k === "ArrowLeft") aller(tous[(i - 1 + tous.length) % tous.length]);
  else if (k === "Home") aller(tous[0]);
  else if (k === "End") aller(tous.at(-1));
  else if (k === "Enter" || k === " ") { if (id !== etat.page) choisirPage(id); }
  else if (k === "Delete") fermerOnglet(id);
  else return;
  ev.preventDefault();
  ev.stopPropagation();
}

// --- écran d'accueil (étape 6, § 6, maquette 0) ------------------------------------------------------------------
// Au démarrage sans projet (ni dans l'adresse), et par Fichier › Accueil : démarrer (nouveau projet, depuis un modèle,
// ouvrir, importer un projet XML), profils, projets récents en vignettes (aperçu de la première page de schéma, pages,
// modification relative et auteur, révision), puis tous les projets dans une liste triable et filtrable. Lecture
// seule : boutons de création grisés, la liste reste. Échap revient au projet ouvert.

const MENUS_ACCUEIL = ["menu_fichier", "menu_edition", "menu_affichage", "menu_outils", "menu_aide"];
const accueil = { tri: "modifie", sens: -1, filtre: "" };
try { Object.assign(accueil, JSON.parse(lireMemo("tableau.accueil") || "{}")); } catch { /* réglage illisible : par défaut */ }

function surAccueil() { return document.body.classList.contains("accueil"); }

function montrerAccueil(oui = true) {
  if (oui && !etat.projets) return;
  if (oui && etat.outil !== "selection") choisirOutil("selection");
  document.body.classList.toggle("accueil", oui);
  $("#accueil").hidden = !oui;
  $("main").hidden = oui;
  $("#barre-outils").hidden = oui;
  $("#titre-projet").hidden = oui;
  $("#titre-accueil").hidden = !oui;
  for (const m of MENUS) $(`#menu-${m.cle}`).hidden = oui && !MENUS_ACCUEIL.includes(m.cle);
  fermerMenus();
  cacherBulle();
  if (oui) {
    afficherAccueil();
    (document.activeElement?.closest?.("#accueil") ? null : $("#accueil-actions button"))?.focus({ preventScroll: true });
    rendreVerrou();  // page cachée : son verrou est rendu aux autres (revue du 21/11 b, n° 26)
  } else {
    appliquerVue();
    const p = pageCourante();
    if (p && !p.rapport && !verrouAutre()) prendreVerrou(p.id);  // retour au projet : la page ouverte est reprise
  }
  afficherEtatAccueil();
}

function ilYa(iso) {
  if (!iso) return "";
  const d = new Date(iso), s = (d.getTime() - Date.now()) / 1000;
  if (Number.isNaN(s)) return "";
  const locale = { de: "de-CH", en: "en-GB" }[etat.langue] || "fr-CH";
  if (Math.abs(s) > 7 * 86400) return heureLocale(iso, true);
  const rtf = new Intl.RelativeTimeFormat(locale, { numeric: "auto" });
  for (const [u, n] of [["day", 86400], ["hour", 3600], ["minute", 60]]) if (Math.abs(s) >= n) return rtf.format(Math.round(s / n), u);
  return rtf.format(0, "minute");
}

function texteRevision(p) {
  const r = p.revision;
  if (!r) return { texte: t("accueil_sans_revision"), classe: "neutre" };
  if (r.statut === "figee") return { texte: t("accueil_revision_figee", { i: r.indice || "—" }), classe: "ok" };
  return { texte: r.indice ? t("accueil_revision_en_cours", { i: r.indice }) : t("accueil_revision_brouillon"), classe: "accent" };
}

function boutonAccueil(id, sous, principal = false, cle = null) {
  const a = ACTIONS[id];
  const b = document.createElement("button");
  b.type = "button";
  b.className = "accueil-action" + (principal ? " principal" : "");
  b.dataset.action = id;
  b.innerHTML = `<span class="accueil-icone">${icone(a.icone || "ouvrir_projet", 20)}</span><span><span class="accueil-action-nom"></span><span class="accueil-action-sous"></span></span>`;
  b.querySelector(".accueil-action-nom").textContent = t(cle || a.cle);
  b.querySelector(".accueil-action-sous").textContent = sous;
  b.setAttribute("aria-label", `${t(cle || a.cle)}, ${sous}`);
  const e = etatAction(a);
  b.setAttribute("aria-disabled", String(!e.actif));
  if (!e.actif) { b.dataset.bulle = t(a.cle); b.dataset.bulleRaison = e.raison; }
  b.onclick = () => executer(id);
  return b;
}

function apercuProjet(p) {
  const d = document.createElement("div");
  d.className = "accueil-apercu";
  d.innerHTML = icone("page_schema", 34);
  if (p.premiere_page) {
    const img = document.createElement("img");
    img.alt = "";
    img.decoding = "async";
    img.onload = () => d.classList.add("charge");
    img.onerror = () => img.remove();
    d.append(img);
    apercuPage(p.premiere_page).then((url) => { if (url) img.src = url; else img.remove(); });
  }
  return d;
}

/** Aperçu d'une page en vignette : son SVG, traits d'un pixel quelle que soit la réduction (sinon invisibles), gardé
 *  pour la session (une image `blob:` isolée : ni script ni identifiants partagés avec l'éditeur). */
const apercus = new Map();
function apercuPage(id) {
  if (!apercus.has(id)) {
    apercus.set(id, api(`/pages/${id}.svg`).then((texte) => {
      const svgTexte = String(texte).replace(/<svg\b[^>]*>/, (m) => `${m}<style>*{vector-effect:non-scaling-stroke}</style>`);
      return URL.createObjectURL(new Blob([svgTexte], { type: "image/svg+xml" }));
    }).catch(() => null));
  }
  return apercus.get(id);
}

function carteProjet(p) {
  const b = document.createElement("button");
  b.type = "button";
  b.className = "accueil-carte" + (p.id === etat.projet ? " ouvert" : "");
  b.append(apercuProjet(p));
  const corps = document.createElement("span");
  corps.className = "accueil-carte-corps";
  corps.innerHTML = '<span class="accueil-carte-titre"><span class="mono"></span><span></span></span><span class="accueil-carte-meta"></span><span class="accueil-etiquettes"></span>';
  corps.querySelector(".mono").textContent = p.code;
  corps.querySelector(".accueil-carte-titre span:last-child").textContent = p.titre;
  corps.querySelector(".accueil-carte-meta").textContent = [t("accueil_pages", { n: p.nb_pages ?? 0 }),
    p.modifie_le ? t("accueil_modifie", { d: ilYa(p.modifie_le) }) : "", p.modifie_par ? t("accueil_par", { q: p.modifie_par }) : ""]
    .filter(Boolean).join(" · ");
  const etiquettes = corps.querySelector(".accueil-etiquettes");
  const r = texteRevision(p);
  for (const [texte, classe] of [[r.texte, r.classe], [p.profil, "neutre"], ...(p.id === etat.projet ? [[t("accueil_ouvert"), "ok"]] : [])]) {
    const s = document.createElement("span");
    s.className = `etiquette ${classe}`;
    s.textContent = texte;
    etiquettes.append(s);
  }
  b.append(corps);
  b.setAttribute("aria-label", `${p.code} — ${p.titre}, ${corps.querySelector(".accueil-carte-meta").textContent}, ${r.texte}`);
  b.onclick = () => ouvrirDepuisAccueil(p.id);
  b._contexte = () => ({ type: "projet", objet: { type: "projet", projet: p, entete: { titre: p.code, sous: p.titre } } });
  return b;
}

async function ouvrirDepuisAccueil(id) {
  if (id === etat.projet) { montrerAccueil(false); return; }
  await ouvrirProjetId(id);
}

const COLONNES_ACCUEIL = [
  ["code", "accueil_col_projet", (p) => `${p.code} ${p.titre}`], ["profil", "profil", (p) => p.profil],
  ["modifie", "accueil_col_modifie", (p) => p.modifie_le || ""], ["pages", "accueil_col_pages", (p) => p.nb_pages ?? 0],
  ["appareils", "accueil_col_appareils", (p) => p.nb_appareils ?? 0], ["revision", "accueil_col_revision", (p) => p.revision?.indice || ""],
];

function afficherAccueil() {
  if ($("#accueil").hidden) return;
  const nom = etat.moi?.utilisateur?.nom;
  $("#accueil-titre").textContent = nom ? t("accueil_bonjour_nom", { n: nom.split(" ")[0] }) : t("accueil_bonjour");
  $("#accueil-retour").hidden = !etat.projet;
  const courant = etat.projets.find((p) => p.id === etat.projet);
  $("#accueil-retour").textContent = courant ? t("accueil_retour", { p: courant.code }) : "";
  $("#accueil-actions").replaceChildren(
    boutonAccueil("nouveau_projet", texteTouche(ACTIONS.nouveau_projet.touche), true),
    boutonAccueil("ouvrir_projet", texteTouche(ACTIONS.ouvrir_projet.touche)),
    boutonAccueil("nouveau_depuis_modele", t("accueil_modele_sous")),
    boutonAccueil("importer_projet_xml", t("accueil_importer_sous"), false, "importer_projet_xml_titre"));
  // Profils : un nouveau projet dans ce profil (ses modèles de pages, rapports et macros).
  const ul = $("#accueil-profils");
  ul.replaceChildren();
  for (const pr of etat.profils || []) {
    const li = document.createElement("li");
    const b = document.createElement("button");
    b.type = "button";
    b.className = "accueil-profil";
    b.innerHTML = '<span class="mono"></span><span class="accueil-profil-nom"></span><span class="accueil-profil-nombre"></span>';
    b.querySelector(".mono").textContent = pr.code;
    b.querySelector(".accueil-profil-nom").textContent = [pr.nom, pr.organisation].filter(Boolean).join(" · ");
    b.querySelector(".accueil-profil-nombre").textContent = t("accueil_n_projets", { n: etat.projets.filter((p) => p.profil === pr.code).length });
    const e = etatAction(ACTIONS.nouveau_projet);
    const actif = e.actif && !!pr.version_active;
    b.setAttribute("aria-disabled", String(!actif));
    b.dataset.bulle = t("accueil_profil_nouveau", { p: pr.code });
    b.setAttribute("aria-label", `${pr.code} ${pr.nom || ""}, ${t("accueil_profil_nouveau", { p: pr.code })}`);
    if (!actif) b.dataset.bulleRaison = e.raison || t("r_profil_sans_version");
    b.onclick = () => (actif ? nouveauProjet(pr.code) : message(b.dataset.bulleRaison, true));
    li.append(b);
    ul.append(li);
  }
  $("#accueil-profils-titre").hidden = !ul.children.length;
  // Projets récents : ceux ouverts ici en dernier, sinon les derniers modifiés.
  const recents = projetsRecents().map((id) => etat.projets.find((p) => p.id === id)).filter(Boolean);
  const parDate = [...etat.projets].sort((a, b) => (b.modifie_le || "").localeCompare(a.modifie_le || ""));
  const cartes = [...recents, ...parDate.filter((p) => !recents.includes(p))].slice(0, 6);
  $("#accueil-cartes").replaceChildren(...cartes.map(carteProjet));
  $("#accueil-vide").hidden = etat.projets.length > 0;
  $("#accueil-recents-titre").hidden = !cartes.length;
  afficherListeAccueil();
}

function afficherListeAccueil() {
  const hote = $("#accueil-liste");
  const f = sansAccents(accueil.filtre.trim());
  const col = COLONNES_ACCUEIL.find((c) => c[0] === accueil.tri) || COLONNES_ACCUEIL[2];
  const lignes = etat.projets.filter((p) => !f || sansAccents(`${p.code} ${p.titre} ${p.profil} ${p.modifie_par || ""}`).includes(f))
    .sort((a, b) => comparerValeurs(col[2](a), col[2](b), accueil.sens) || a.code.localeCompare(b.code));
  const table = document.createElement("table");
  table.className = "accueil-table";
  const tr = document.createElement("tr");
  for (const [cle, titre] of COLONNES_ACCUEIL) {
    const th = document.createElement("th");
    th.scope = "col";
    if (cle === accueil.tri) th.setAttribute("aria-sort", accueil.sens > 0 ? "ascending" : "descending");
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = t(titre);
    if (cle === accueil.tri) b.dataset.sens = accueil.sens > 0 ? "▲" : "▼";
    b.onclick = () => {
      accueil.sens = accueil.tri === cle ? -accueil.sens : cle === "modifie" ? -1 : 1;
      accueil.tri = cle;
      ecrireMemo("tableau.accueil", JSON.stringify({ tri: accueil.tri, sens: accueil.sens }));
      afficherListeAccueil();
      hote.querySelector(`th[aria-sort] button`)?.focus();
    };
    th.append(b);
    tr.append(th);
  }
  const thead = document.createElement("thead");
  thead.append(tr);
  const tbody = document.createElement("tbody");
  for (const p of lignes) {
    const r = tbody.insertRow();
    r.tabIndex = 0;
    r.className = p.id === etat.projet ? "ouvert" : "";
    const rev = texteRevision(p);
    const cellules = [null, p.profil, ilYa(p.modifie_le), String(p.nb_pages ?? 0), String(p.nb_appareils ?? 0), null];
    for (const [i, v] of cellules.entries()) {
      const td = r.insertCell();
      if (i === 0) { td.innerHTML = '<span class="mono"></span> <span></span>'; td.firstChild.textContent = p.code; td.lastChild.textContent = p.titre; }
      else if (i === 5) { const s = document.createElement("span"); s.className = `etiquette ${rev.classe}`; s.textContent = rev.texte; td.append(s); }
      else td.textContent = v;
      if (i === 2 && p.modifie_par) td.title = t("accueil_par", { q: p.modifie_par });
      if (i === 3 || i === 4) td.className = "mono nombre";
    }
    r.onclick = () => ouvrirDepuisAccueil(p.id);
    r.onkeydown = (ev) => {
      if (ev.key === "Enter") { ev.preventDefault(); ouvrirDepuisAccueil(p.id); }
      else if (ev.key === "ArrowDown" || ev.key === "ArrowUp") { ev.preventDefault(); (ev.key === "ArrowDown" ? r.nextElementSibling : r.previousElementSibling)?.focus(); }
    };
    r._contexte = () => ({ type: "projet", objet: { type: "projet", projet: p, entete: { titre: p.code, sous: p.titre } } });
  }
  if (!lignes.length) {
    const td = tbody.insertRow().insertCell();
    td.colSpan = COLONNES_ACCUEIL.length;
    td.className = "vide";
    td.textContent = t(etat.projets.length ? "aucun_resultat" : "aucun_projet");
  }
  table.append(thead, tbody);
  hote.replaceChildren(table);
  $("#accueil-compte").textContent = t("accueil_n_projets", { n: lignes.length });
}

/** Barre d'état de l'accueil : nombre de projets et version (À propos). */
async function afficherEtatAccueil() {
  const el = $("#etat-accueil");
  el.hidden = !surAccueil();
  if (el.hidden) return;
  if (etat.version === undefined) { try { etat.version = (await api("/sante")).version; } catch { etat.version = ""; } }
  el.textContent = [t("accueil_n_projets", { n: etat.projets.length }), etat.version ? t("accueil_version", { v: etat.version }) : ""]
    .filter(Boolean).join(" · ");
}

/** Nouveau projet depuis un modèle : copie complète d'un projet existant (export puis import du XML de projet, comme le
 *  projet de base d'EPLAN) sous un nouveau code et un nouveau titre, dans son profil. */
/** Fichier › Nouveau projet depuis un modèle : depuis un **projet de base** du profil (« Basisprojekt » d'EPLAN,
 *  `projets_base/*.xml` du dossier du profil), ou la copie d'un projet existant (« Nouveau projet depuis celui-ci »). */
async function nouveauDepuisModele(source = null) {
  if (!ecritureGlobale()) { message(() => t("lecture_refusee"), true); return; }
  const bases = [];
  for (const pr of (etat.profils || []).filter((x) => x.version_active)) {
    try {
      for (const b of await api(`/profils/${encodeURIComponent(pr.code)}/projets_base`)) bases.push({ ...b, profil: pr.code });
    } catch { /* profil sans projet de base lisible : seulement les copies */ }
  }
  const options = [...bases.map((b) => ({ valeur: `base:${b.profil}:${b.nom}`, libelle: t("modele_base", { b: b.titre || b.nom, p: b.profil }) })),
                   ...etat.projets.map((p) => ({ valeur: `projet:${p.id}`, libelle: t("modele_copie", { c: p.code, t: p.titre }) }))];
  if (!options.length) { message(() => t("r_aucun_projet_modele"), true); return; }
  const profilDe = (x) => (x.startsWith("base:") ? x.split(":")[1] : etat.projets.find((p) => `projet:${p.id}` === x)?.profil);
  const v = await saisir({ titre: t("a_nouveau_depuis_modele").replace(/…$/, ""), ok: t("creer"), texte: t("modele_aide"), champs: [
    { nom: "source", libelle: t("modele_source"), type: "liste", valeur: source ? `projet:${source}` : options[0].valeur, options },
    { nom: "code", libelle: t("code_projet"), requis: true, motif: /^[\w.-]+$/ },
    { nom: "titre", libelle: t("titre_projet"), requis: true }],
    valider: (x) => (etat.projets.some((p) => p.profil === profilDe(x.source) && p.code === x.code) ? t("projet_existe", { c: x.code }) : null) });
  if (v === null) return;
  try {
    let r, nom;
    if (v.source.startsWith("base:")) {
      const [, pr, base] = v.source.split(":");
      r = await api(`/profils/${encodeURIComponent(pr)}/projets_base/${encodeURIComponent(base)}`, { method: "POST", body: { code: v.code, titre: v.titre } });
      nom = bases.find((b) => b.profil === pr && b.nom === base)?.titre || base;
    } else {
      const src = etat.projets.find((p) => `projet:${p.id}` === v.source);
      const xml = await api(`/projets/${src.id}/projet.xml`);
      r = await api(`/profils/${encodeURIComponent(src.profil)}/projets.xml?code_projet=${encodeURIComponent(v.code)}&titre=${encodeURIComponent(v.titre)}`,
                    { method: "POST", body: xml, type: "application/xml" });
      nom = src.code;
    }
    message(() => t("projet_cree_depuis", { c: v.code, m: nom }));
    await chargerProjets(r.id);
  } catch (e) { message(e.message, true); }
}

/** Projet › Créer un projet de base… (« Basisprojekt erstellen » d'EPLAN) : le projet ouvert écrit dans le dossier du
 *  profil (`projets_base/<nom>.xml`) ; déjà écrit : confirmation, puis remplacement. */
async function creerProjetBase(nom = null, remplacer = false) {
  const p = etat.projets.find((x) => x.id === etat.projet);
  if (!p) return;
  if (nom === null) {
    const v = await saisir({ titre: t("a_creer_projet_base").replace(/…$/, ""), ok: t("creer"), texte: t("projet_base_aide"), champs: [
      { nom: "nom", libelle: t("nom_projet_base"), requis: true, motif: /^[\w-][\w.-]*$/, valeur: p.code.toLowerCase() }] });
    if (v === null) return;
    nom = v.nom;
  }
  try {
    const r = await api(`/projets/${p.id}/projet_base`, { method: "POST", body: { nom, remplacer } });
    message(() => t(r.remplace ? "profil_remplace" : "profil_ecrit", { f: r.fichier }));
  } catch (e) {
    if (e.statut === 409 && e.existe && !remplacer) {
      if (await confirmer(e.message, t("remplacer"))) return creerProjetBase(nom, true);
      return;
    }
    message(e.message, true);
  }
}

/** Fichier › Importer › Projet XML : un nouveau projet tiré d'un fichier d'échange (profil, code et titre). */
async function importerProjetXml(fichier) {
  if (!fichier) return;
  if (!ecritureGlobale()) { message(() => t("lecture_refusee"), true); return; }
  const profils = (etat.profils || []).filter((p) => p.version_active);
  if (!profils.length) { message(() => t("aucun_profil"), true); return; }
  const v = await saisir({ titre: t("importer_projet_xml_titre").replace(/…$/, ""), ok: t("importer"), texte: fichier.name, champs: [
    { nom: "profil", libelle: t("profil"), type: "liste", valeur: etat.profil || profils[0].code,
      options: profils.map((p) => ({ valeur: p.code, libelle: `${p.code} — ${p.nom}` })) },
    { nom: "code", libelle: t("code_projet_vide"), motif: /^[\w.-]*$/ },
    { nom: "titre", libelle: t("titre_projet_vide") }] });
  if (v === null) return;
  const q = new URLSearchParams({ ...(v.code ? { code_projet: v.code } : {}), ...(v.titre ? { titre: v.titre } : {}) });
  try {
    const r = await api(`/profils/${encodeURIComponent(v.profil)}/projets.xml?${q}`, { method: "POST", body: fichier, type: "application/xml" });
    message(() => t("projet_importe", { c: r.projet || v.code, n: (r.constats || []).length }));
    if (r.id) await chargerProjets(r.id);
  } catch (e) { message(e.message, true); afficherEnLigne(); }
}

// --- branchements ----------------------------------------------------------------------------------

$("#choix-projet").onchange = () => choisirProjet();
$("#choix-page").onchange = () => choisirPage();
// Boutons des barres et des panneaux : chacun appelle son action du registre (même logique que menus et touches).
for (const b of document.querySelectorAll("[data-action]")) b.onclick = () => executer(b.dataset.action);
$("#re-formulaire").addEventListener("submit", (ev) => { ev.preventDefault(); chercherDansProjet(); });
for (const [id, a] of Object.entries(ACTIONS)) if (a.bouton) $(a.bouton).onclick = () => executer(id);
construireBarreMenus();
$("#recherche").addEventListener("input", afficherRecherche);
$("#recherche").addEventListener("keydown", toucheRecherche);
$("#recherche").addEventListener("blur", () => setTimeout(fermerRecherche, 0));
$("#recherche").addEventListener("focus", () => { if ($("#recherche").value.trim()) afficherRecherche(); });
$("#raccourcis-fermer").onclick = () => $("#raccourcis").close();
// Menus ouverts : fermés par un clic dehors, la fenêtre quittée ou redimensionnée.
document.addEventListener("pointerdown", (ev) => {
  raccourciClavier.alt = false;
  if (menus.pile.length && !ev.target.closest?.("#menus, #barre-menus, #barre-etat [aria-haspopup], #nom-projet")) fermerMenus();
}, true);
window.addEventListener("blur", () => fermerMenus());
window.addEventListener("resize", () => fermerMenus());
window.addEventListener("keyup", altRelache);
// Menus contextuels (étape 5) : clic droit, appui long au toucher ; fermés au défilement (hors du menu lui-même).
document.addEventListener("contextmenu", surMenuContextuel);
document.addEventListener("keydown", boucleFocus, true);
document.addEventListener("paste", surColler);
lirePressePapiers();  // copié dans un autre onglet : Coller est déjà actif
window.addEventListener("storage", (ev) => { if (ev.key === MEMO_PRESSE_PAPIERS) { lirePressePapiers(); rafraichirBarres(); } });
document.addEventListener("pointerdown", appuiLong, true);
for (const ev of ["pointerup", "pointercancel", "pointermove"]) document.addEventListener(ev, finAppuiLong, true);
// Défilement par l'utilisateur (molette, glisser au toucher), pas celui d'un panneau redessiné en arrière-plan.
for (const type of ["wheel", "touchmove"]) {
  document.addEventListener(type, (ev) => { if (menus.pile.length && !ev.target.closest?.("#menus")) fermerMenus(); },
                            { capture: true, passive: true });
}
// Onglets des pages ouvertes, écran d'accueil, projet du bandeau (étape 6).
$("#onglets-pages").addEventListener("keydown", toucheOngletsPages);
$("#onglets-pages").addEventListener("wheel", (ev) => {  // molette : défilement horizontal des onglets
  if (!ev.deltaY || Math.abs(ev.deltaX) > Math.abs(ev.deltaY)) return;
  ev.preventDefault();
  $("#onglets-pages").scrollLeft += ev.deltaY;
}, { passive: false });
$("#nom-projet").onclick = menuProjet;
$("#accueil-retour").onclick = () => montrerAccueil(false);
$("#accueil-filtre").addEventListener("input", (ev) => { accueil.filtre = ev.target.value; afficherListeAccueil(); });
$("#fichier-projet-xml").onchange = (ev) => { const f = ev.target.files[0]; ev.target.value = ""; importerProjetXml(f); };
// Barre d'outils, barre d'état, panneaux et dialogues (refonte, étapes 3 et 4).
brancherBulles();
brancherDialogues();
for (const cote of ["gauche", "droite"]) brancherPoignee(cote);
appliquerDisposition();
$("#barre-outils").addEventListener("keydown", toucheBarreOutils);
$("#barre-outils").addEventListener("focusin", (ev) => {  // l'arrêt de tabulation suit le dernier bouton atteint
  if (!ev.target.dataset?.action && !ev.target.dataset?.famille) return;
  for (const b of $("#barre-outils").querySelectorAll("button")) b.tabIndex = b === ev.target ? 0 : -1;
});
for (const o of ONGLETS) $(`#onglet-${o}`).onclick = () => montrerOnglet(o);
$("#onglets-gauche").addEventListener("keydown", toucheOnglets);
$("#arbre-pages").addEventListener("keydown", toucheArbre);
$("#arbre-pages").addEventListener("focusin", (ev) => {
  const it = ev.target.closest('[role="treeitem"]');
  if (it) for (const x of $("#arbre-pages").querySelectorAll('[role="treeitem"]')) x.tabIndex = x === it ? 0 : -1;
});
for (const b of document.querySelectorAll(".bloc-bascule")) b.onclick = () => replierBloc(b, b.getAttribute("aria-expanded") === "true");
$("#etat-page").onclick = () => montrerOnglet("projet", $("#arbre-pages [aria-selected=true]") || $("#arbre-pages [role=treeitem]"));
$("#etat-controles").onclick = () => montrerControles();
$("#etat-zoom").onclick = (ev) => menuEtat($("#etat-zoom"), ["zoom_avant", "zoom_arriere", "zoom_ajuster"], ev);
$("#etat-accrochage").onclick = (ev) => menuEtat($("#etat-accrochage"), ["grille", "|", ...entreesPasGrille()], ev);
$("#etat-langue").onclick = (ev) => menuEtat($("#etat-langue"), ["langue_fr", "langue_de", "langue_en"], ev);
$("#na-formulaire").onsubmit = (ev) => ev.preventDefault();  // Entrée : le bouton « Créer » (son action du registre)
$("#zone").addEventListener("pointerdown", (ev) => {  // clic sur la page : elle prend le focus (ses touches s'appliquent)
  if (!ev.target.closest?.(INTERACTIFS) && !ev.target.isContentEditable) focaliserPage();
}, true);
$("#zone").addEventListener("pointermove", suivreCurseur);
$("#zone").addEventListener("pointerleave", () => afficherCurseur(null));
window.addEventListener("resize", () => { for (const cote of ["gauche", "droite"]) largeurPanneau(cote, lireDisposition()[cote], false); });
$("#filtre").oninput = afficherAppareils;
$("#na-article").oninput = chercherArticles;
$("#bornier-fermer").onclick = () => $("#bornier").close();
$("#bornier-numeroter").onclick = renumeroterBornier;
$("#bornier-article").onclick = articleDesBornes;
$("#bornier-proprietes").onclick = proprietesDesBornes;
$("#bornier-accessoire").onclick = () => accessoireBornes(null);
$("#bornier-permuter").onclick = () => permuterBornes(null);
$("#fiche-fermer").onclick = () => $("#fiche").close();
$("#fiche-apparier").onclick = () => apparierFiche();
$("#fiche-enficher").onclick = () => enficherFiche();
$("#automate-fermer").onclick = () => $("#automate").close();
$("#automate-adresser").onclick = adresserAutomate;
$("#automate-station").onclick = stationAutomate;
$("#automate-article").onclick = changerArticleAutomate;
$("#automate-vue-ensemble").onclick = vueEnsembleAutomate;
$("#choix-controle").onchange = choisirSchemaControle;
$("#masquer-traites").checked = lireMemo("tableau.masquer_traites") === "1";
$("#masquer-traites").onchange = () => {
  ecrireMemo("tableau.masquer_traites", $("#masquer-traites").checked ? "1" : "0");
  if (etat.schema) afficherControles();
};
$("#em-formulaire").onsubmit = appliquerEditionMasse;
$("#em-fermer").onclick = () => $("#edition-masse").close();
$("#em-article").oninput = chercherArticles;
$("#em-prop-nom").addEventListener("input", montrerProprieteMasse);
for (const champ of $("#edition-masse").querySelectorAll("input:not([type=checkbox])")) {
  champ.addEventListener("input", () => { const c = champ.closest("label")?.querySelector("input[data-champ]"); if (c) c.checked = true; });
}
for (const v of document.querySelectorAll(".vues")) {
  for (const b of v.querySelectorAll("button")) {
    b.onclick = () => {
      ecrireReglages(v.dataset.nav, { vue: b.dataset.vue });
      marquerVues();
      if (v.dataset.nav === "appareils") afficherAppareils(); else afficherImplantation();
    };
  }
}
$("#zone").addEventListener("dragover", glisserSurPage);
$("#zone").addEventListener("drop", (ev) => deposerSurPage(ev).catch((e) => message(e.message, true)));
for (const n of NAVIGATEURS) $(n.details).ontoggle = () => $(n.details).open && n.charger();
$("#cable-affecter").onclick = affecterCable;
$("#cable-changer-article").onclick = changerArticleCable;
$("#cable-blindage").onclick = () => { if (etat.cable) choisirOutil("blindage"); };
$("#cable-reglages").onclick = () => reglerCable();
$("#cable-article").onclick = () => creerArticleCable();
$("#cable-fermer").onclick = () => {
  etat.cable = null;
  $("#cable").hidden = true;
  rendreReserve($("#cable"));
  if (etat.outil === "cable") choisirOutil("selection");
};
for (const d of ["#bornier", "#fiche", "#automate", "#edition-masse"]) $(d).addEventListener("close", () => rendreReserve($(d)));
$("#signal-recharger").onclick = () => { $("#signal").hidden = true; actualiser(); };
// Page quittée : rendre les verrous tout de suite (sinon ils expirent seuls).
window.addEventListener("pagehide", () => {
  const rendre = (chemin) => fetch(chemin, { method: "DELETE", headers: ENTETES, credentials: "same-origin", keepalive: true }).catch(() => {});
  for (const ids of reservations.values()) for (const id of ids) rendre(`/appareils/${id}/verrou`);
  if (etat.verrou_page) rendre(`/pages/${etat.verrou_page}/verrou`);
});
$("#ma-macro").onchange = choisirMacro;
brancherCentreInsertion();
$("#rev-nuages").onchange = (e) => basculerNuages(e.target.checked);
$("#comparaison-fermer").onclick = () => $("#comparaison").close();
$("#macro-creee-fermer").onclick = () => $("#macro-creee").close();
$("#fichier-dxf").onchange = (ev) => { const f = ev.target.files[0]; ev.target.value = ""; importerDxf(f); };
$("#fichier-commentaires").onchange = (ev) => { const f = ev.target.files[0]; ev.target.value = ""; importerCommentairesPdf(f); };
$("#com-filtre").onchange = () => afficherListeCommentaires();
// Adresse #projet=…&page=… changée à la main (barre d'adresse, lien collé, retour du navigateur) : suivie aussitôt.
window.addEventListener("hashchange", suivreAdresse);
$("#fichier-xml").onchange = (ev) => { const f = ev.target.files[0]; ev.target.value = ""; fusionnerXml(f); };
$("#fichier-appareils").onchange = (ev) => { const f = ev.target.files[0]; ev.target.value = ""; importerAppareilsTableur(f); };
$("#fichier-affectation").onchange = (ev) => { const f = ev.target.files[0]; ev.target.value = ""; importerAffectation(f); };
$("#connexion-formulaire").onsubmit = seConnecter;
$("#connexion").oncancel = (ev) => ev.preventDefault();
$("#connexion-oidc").onclick = connexionOidc;
$("#admin-affecter").onclick = affecterRole;
$("#admin-fermer").onclick = () => $("#admin").close();
$("#im-echelle").onchange = () => reglerImplantation({ echelle: $("#im-echelle").value.trim() });
$("#im-cotes").onchange = () => reglerImplantation({ cotes: $("#im-cotes").checked });
$("#im-vue").onchange = () => reglerImplantation({ vue: $("#im-vue").value });
$("#v3d-fermer").onclick = fermerVue3d;
$("#vu-fermer").onclick = fermerUsinages;
$("#vu-piece").onchange = () => afficherPiece($("#vu-piece").value).catch((e) => message(e.message, true));
$("#vu-dxf").onclick = () => exporterUsinages("dxf");
$("#vu-csv").onclick = () => exporterUsinages("csv");
$("#vu-zip").onclick = () => exporterUsinages("zip");
$("#vu-nc").onclick = () => exporterUsinages("nc");
$("#vu-machine").onchange = (e) => {
  if (!etat.usinages) return;
  etat.usinages.machine = e.target.value;
  chargerUsinages().catch((err) => message(err.message, true));
};
for (const ev of ["wheel", "pointermove", "pointerdown", "dragover", "drop"]) $("#vue-usinages").addEventListener(ev, (e) => e.stopPropagation());
$("#v3d-router").onclick = () => routerFils().catch((e) => message(e.message, true));
$("#v3d-fils-bouton").onclick = () => {
  const b = $("#v3d-fils-bouton"), oui = b.getAttribute("aria-pressed") === "false";
  b.setAttribute("aria-pressed", String(oui));
  etat.vue3d?.visionneuse.montrerFils(oui);
  if (etat.vue3d?.scene) listeFils(etat.vue3d.scene);
};
$("#v3d-recentrer").onclick = () => etat.vue3d?.visionneuse.recentrer();
$("#v3d-degagements").onclick = () => {
  const b = $("#v3d-degagements"), oui = b.getAttribute("aria-pressed") === "false";
  b.setAttribute("aria-pressed", String(oui));
  etat.vue3d?.visionneuse.montrerDegagements(oui);
};
$("#v3d-dessiner").onclick = () => commencerDessin();
$("#v3d-dessin-valider").onclick = () => validerDessin().catch((e) => message(e.message, true));
$("#v3d-dessin-annuler").onclick = () => etat.vue3d?.visionneuse.retirerPoint();
$("#v3d-dessin-effacer").onclick = () => effacerDessin().catch((e) => message(e.message, true));
$("#v3d-dessin-quitter").onclick = () => finirDessin3d();
$("#trace2d-valider").onclick = () => validerTrace2d().catch((e) => message(e.message, true));
$("#trace2d-annuler").onclick = () => retirerPoint2d();
$("#trace2d-effacer").onclick = () => effacerTrace2d().catch((e) => message(e.message, true));
$("#trace2d-quitter").onclick = () => choisirOutil("selection");
$("#trace2d-aligner").onclick = () => aligner2d();
$("#v3d-dessin-aligner").onclick = () => alignerDessin3d();
// Profondeur choisie (liste) ou saisie (Entrée) : le focus quitte le champ, pour que les touches du dessin (Entrée,
// Retour arrière, Origine, Tab, A…) agissent de nouveau ; sans cela, Entrée ne validait plus le tracé.
$("#trace2d-z-choix").onchange = (ev) => {
  $("#trace2d-z").value = nombreSaisi(ev.target.value);
  $("#trace2d-z").dispatchEvent(new Event("input"));
  ev.target.blur();
};
$("#trace2d-z").onkeydown = (ev) => {
  if (ev.key === "Enter" || ev.key === "Escape") { ev.preventDefault(); ev.target.blur(); }
};
$("#trace2d-z").oninput = (ev) => {
  if (!etat.trace2d) return;
  const v = ev.target.value.trim();
  etat.trace2d.z = v === "" || !Number.isFinite(nombre(v)) ? null : nombre(v);
  dessinerTrace2d();
};
for (const ev of ["pointerdown", "wheel"]) $("#trace2d").addEventListener(ev, (e) => e.stopPropagation());
$("#zone").addEventListener("pointermove", survolTrace2d);
$("#v3d-porte").onclick = () => {
  const ouverte = etat.vue3d?.visionneuse.porte();
  $("#v3d-porte").textContent = t(ouverte ? "fermer_porte" : "ouvrir_porte");
};
$("#v3d-glb").onclick = () => {
  if (etat.page) window.location.href = `/pages/${etat.page}.glb${etat.vue3d?.visionneuse.porteOuverte ? "?porte_ouverte=true" : ""}`;
};
$("#v3d-step").onclick = () => {  // porte fermée : le STEP montre l'armoire montée
  if (etat.page) window.location.href = `/pages/${etat.page}.step`;
};
// La vue 3D garde la molette et le pointeur : la page dessous ne zoome ni ne montre de fantôme.
for (const ev of ["wheel", "pointermove", "pointerdown", "dragover", "drop"]) $("#vue-3d").addEventListener(ev, (e) => e.stopPropagation());
$("#zone").addEventListener("wheel", (ev) => {
  ev.preventDefault();
  fermerMenus();  // défilement de la page : un menu contextuel ouvert se ferme
  const r = $("#zone").getBoundingClientRect();
  zoomer(ev.deltaY < 0 ? 1.15 : 1 / 1.15, ev.clientX - r.left, ev.clientY - r.top);
}, { passive: false });
$("#zone").addEventListener("pointermove", fantome);
$("#zone").addEventListener("pointerleave", effacerFantome);
window.addEventListener("keydown", raccourciClavier);
window.addEventListener("keydown", clavier);
window.addEventListener("resize", () => appliquerVue());

choisirOutil("selection");
demarrer().catch((e) => message(e.message, true)).finally(() => document.body.classList.remove("demarrage"));
