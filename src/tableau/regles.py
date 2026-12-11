"""Catalogue des règles de contrôle du noyau (modèle §5).

Chaque constat porte un **code de règle** (`reperage.doublon`, `cable.pe`…). Le catalogue
recense ces codes : titre court, domaine, gravité d'origine et portée. Il ne contient
**pas** les messages : ceux-ci restent écrits là où le contrôle est calculé, avec leurs
valeurs (le catalogue dit *quelle* règle, le constat dit *quoi*).

Il sert à deux choses, comme la gestion des messages d'EPLAN :

* un **schéma de contrôle** du standard (`Standard.controles`) s'y réfère pour activer
  ou désactiver une règle et en changer la gravité ; une règle inconnue du catalogue est
  signalée au chargement du profil ;
* la documentation : `tableau regles lister` donne la liste complète.

La **portée** dit où la règle est émise : `standard` (cohérence du standard lui-même),
`bibliotheque` (articles, symboles, macros…) ou `projet`.

Le catalogue dit aussi si une règle **peut être vérifiée en ligne**, pendant la saisie, comme
l'« Online-Prüfung » d'EPLAN (`en_ligne`) : les règles de portée locale, que l'on calcule sur l'objet touché
(un appareil, une page), et certaines règles globales (potentiels, liaisons, câbles, doublons entre cartes) calculées
sur le seul périmètre de l'écriture, jamais en recalculant le projet. Un schéma de
vérification qui déclare en ligne une règle qui ne le peut pas est refusé au chargement du profil.
"""

from __future__ import annotations

from dataclasses import dataclass

from tableau.constats import Gravite

PORTEES = ("standard", "bibliotheque", "projet")

DOMAINES = (
    "standard", "bibliotheque", "reperage", "appareil", "schema", "cable", "fiche",
    "automate", "implantation", "nomenclature", "projet", "traduction",
)
"""Familles de règles, dans l'esprit des catégories de contrôle d'EPLAN."""


@dataclass(frozen=True, slots=True)
class RegleControle:
    code: str
    domaine: str
    gravite: Gravite
    """Gravité d'origine, celle qu'émet le noyau si le schéma de contrôle n'en impose pas d'autre."""
    libelle: dict[str, str]
    portee: str = "projet"
    variable: bool = False
    """La règle est émise tantôt en erreur, tantôt en avertissement, selon le cas : une gravité
    réglée dans le schéma s'applique alors à **toutes** ses occurrences."""
    en_ligne: bool = False
    """La règle peut être vérifiée en ligne, à chaque saisie (`tableau.db.en_ligne`)."""


VERIFIABLES_EN_LIGNE = frozenset({
    # appareil touché : son repère, ses fonctions, ses articles
    "reperage.syntaxe", "reperage.lettre", "reperage.lettre_categorie", "reperage.doublon", "reperage.marque",
    "appareil.principales", "appareil.designation", "appareil.article", "appareil.article_abandonne", "appareil.point_double", "appareil.modele_double",
    "boite_noire.imbrication",
    # bornier touché : bornes principales et auxiliaires
    "borne.sans_principale", "borne.principales", "borne.article_auxiliaire",
    # fiche touchée : ses broches
    "fiche.sans_definition", "fiche.doublon", "fiche.designation", "fiche.appariement", "fiche.appariement_incomplet",
    # appareil touché : une seule représentation câblée par fonction (la seconde : renvoi de paire)
    "schema.representation_doublon",
    # câble touché : fiches de son article (câble confectionné), son entrée dans l'armoire
    "cable.confection", "cable.entree", "cable.hors_article",
    # carte d'automate touchée : ses points
    "automate.sans_boite", "automate.format", "automate.designation", "automate.bus_sans_nom", "automate.bus",
    "automate.type_signal", "automate.hors_format", "automate.sans_adresse", "automate.a_supprimer",
    # ports de bus de la carte touchée (plage d'adresse, liaisons) ; pôles de ses points multipolaires
    "automate.bus_plage", "automate.port_double", "automate.liaison_bus", "automate.poles",
    # interfaces de bus de la carte touchée : port principal, données contradictoires, nom d'interface
    "automate.interface_principal", "automate.interface_contradiction", "automate.interface_sans_nom",
    # page de schéma touchée : ses symboles placés, ses lignes de liaison dessinées
    "schema.variante", "schema.port", "schema.ligne_liaison", "schema.ligne_sur_point",
    # page touchée : ses bords de macro
    "macro.bord_double", "macro.bord_vide", "macro.bord_symbole", "macro.bord_reference",
    # page d'implantation touchée : ce qui y est posé
    "implantation.chevauchement", "implantation.hors_plaque", "implantation.rail_plein", "implantation.dimensions",
    "implantation.vue", "implantation.depassement", "implantation.degagement", "implantation.zone_verrouillee",
    "implantation.jeu_barres", "implantation.jeu_barres_poles", "implantation.adaptateur",
    # lieu de montage d'une page d'implantation touchée : son modèle 3D (Pro Panel)
    "implantation.collision", "implantation.profondeur", "implantation.porte", "implantation.vue_cote",
    # réseau de routage du lieu de montage (Pro Panel, étape 2) ; le routage lui-même demande le schéma : hors ligne
    "implantation.chemin", "implantation.plage",
    # usinages des pièces du lieu de montage (Pro Panel, étape 3)
    "implantation.usinage_hors_piece", "implantation.usinage_chevauchement", "implantation.usinage_bord",
    "implantation.usinage_zone_interdite", "implantation.usinage_sans_gabarit",
})
"""Règles de portée locale, calculées sur l'appareil ou la page touchés."""

EN_LIGNE_SCHEMA = frozenset({
    # potentiels et liaisons des pages touchées (et de leurs voisines par un renvoi d'interruption)
    "potentiel.contradiction", "schema.tension_bobine", "liaison.contradiction", "liaison.doublon",
    # câbles dessinés sur les pages touchées, ou touchés eux-mêmes : toutes leurs pages
    "cable.conducteur_manquant", "cable.orpheline", "cable.pe", "cable.pe_multiples", "cable.section", "cable.role",
    "cable.blindage", "cable.brochage", "cable.paire", "cable.blindage_paire", "cable.hors_cable", "cable.trait",
    "cable.non_affecte", "cable.double",
})
"""Règles **globales** vérifiables en ligne sur un **périmètre** : le schéma n'est calculé que sur les pages que
l'écriture touche (celles des appareils touchés comprises), leurs voisines par un renvoi d'interruption et toutes
les pages des câbles qui y sont dessinés, jamais sur le projet entier (`tableau.db.en_ligne`). Un potentiel qui
traverse d'autres pages n'y est vu qu'en partie : le contrôle du projet (hors ligne) reste la référence."""

EN_LIGNE_AUTOMATE = frozenset({
    "automate.adresse_doublon", "automate.mnemonique_doublon", "automate.emplacement_doublon", "automate.station_doublon",
})
"""Doublons entre cartes d'automate, vérifiables en ligne : la carte touchée est comparée aux cartes de sa station
(adresses, mnémoniques, emplacements) et aux cartes de ses bus (adresses de station), pas au projet entier."""

EN_LIGNE_GLOBALES = EN_LIGNE_SCHEMA | EN_LIGNE_AUTOMATE

VERIFIABLES_EN_LIGNE = VERIFIABLES_EN_LIGNE | EN_LIGNE_GLOBALES
"""Toutes les règles vérifiables en ligne. Restent hors ligne celles qui demandent le projet entier (point non
raccordé, renvoi orphelin, nomenclature, topologie de bus, clés de potentiel…), comme les contrôles coûteux d'EPLAN."""


def _r(code: str, domaine: str, gravite: Gravite, fr: str, de: str, en: str, portee: str = "projet",
       variable: bool = False) -> RegleControle:
    return RegleControle(code, domaine, gravite, {"fr": fr, "de": de, "en": en}, portee, variable, code in VERIFIABLES_EN_LIGNE)


E, A, I = Gravite.ERREUR, Gravite.AVERTISSEMENT, Gravite.INFO

_REGLES: tuple[RegleControle, ...] = (
    # --- cohérence du standard ---------------------------------------------------------
    _r("standard.chargement", "standard", E, "standard illisible", "Standard nicht ladbar", "standard not loadable", "standard"),
    _r("standard.doublon", "standard", E, "code en double dans le standard", "Doppelter Code im Standard", "duplicate code in the standard", "standard"),
    _r("controles.schema", "standard", E, "schéma de contrôle inconnu", "Unbekanntes Prüflaufschema", "unknown check run", "standard"),
    _r("controles.regle", "standard", E, "règle de contrôle inconnue du catalogue", "Prüfung nicht im Katalog", "check not in the catalog", "standard"),
    _r("reperage.syntaxe", "reperage", E, "syntaxe de repère invalide", "Ungültige BMK-Syntax", "invalid DT syntax", "standard", variable=True),
    _r("reperage.renvoi", "reperage", E, "syntaxe de renvoi incomplète", "Unvollständige Querverweis-Syntax", "incomplete cross-reference syntax", "standard"),
    _r("reperage.ancienne", "reperage", E, "ancienne syntaxe incomplète", "Unvollständige Altsyntax", "incomplete legacy syntax", "standard"),
    _r("reperage.deplacement", "reperage", A, "politique de déplacement incohérente", "Unstimmige Verschiebe-Regel", "inconsistent move rule", "standard"),
    _r("numerotation_reperes.lettre", "reperage", A, "lettre de classe inconnue", "Unbekannter Kennbuchstabe", "unknown identifying letter"),
    _r("numerotation_reperes.ordre", "reperage", A, "ordre de numérotation risqué", "Riskante Nummerierungsfolge", "risky numbering order", "standard"),
    _r("numerotation_reperes.syntaxe", "reperage", A, "repère non formé à la numérotation", "BMK nicht bildbar", "DT cannot be formed by numbering"),
    _r("lettres.categorie", "standard", E, "catégorie d'article liée à deux lettres", "Artikelkategorie doppelt zugeordnet", "part category assigned to two letters", "standard"),
    _r("conducteurs.couleur", "standard", E, "couleur de conducteur inconnue", "Unbekannte Aderfarbe", "unknown conductor color", "standard"),
    _r("conducteurs.ordre", "standard", E, "ordre des conducteurs", "Aderreihenfolge", "conductor order", "standard", variable=True),
    _r("conducteurs.section", "standard", E, "règle de section invalide", "Ungültige Querschnittsregel", "invalid cross-section rule", "standard", variable=True),
    _r("potentiel.gabarit", "standard", E, "gabarit de nom de potentiel invalide", "Ungültige Potenzialnamen-Vorlage", "invalid potential name template", "standard"),
    _r("liaisons.gabarit", "standard", E, "gabarit de numérotation des liaisons invalide", "Ungültige Verbindungsnummern-Vorlage", "invalid connection numbering template", "standard", variable=True),
    _r("revision.format", "standard", E, "format d'indice de révision invalide", "Ungültiges Revisionsindex-Format", "invalid revision index format", "standard"),
    _r("cartouche.source", "standard", A, "source de champ de cartouche inconnue", "Unbekannte Schriftfeld-Quelle", "unknown title block field source", "standard"),
    _r("export.type", "standard", A, "type de gabarit d'export inconnu", "Unbekannter Exporttyp", "unknown export template type", "standard"),
    _r("export.source", "standard", E, "collection d'export inconnue", "Unbekannte Exportsammlung", "unknown export collection", "standard"),
    _r("export.expression", "standard", E, "expression d'export invalide", "Ungültiger Exportausdruck", "invalid export expression", "standard"),
    _r("export.csv", "standard", E, "export csv sans tableau", "CSV-Export ohne Tabelle", "CSV export without a table", "standard"),
    _r("formulaire.type", "standard", E, "type de formulaire inconnu", "Unbekannter Formulartyp", "unknown form type", "standard"),
    _r("formulaire.source", "standard", E, "collection de formulaire inconnue", "Unbekannte Formularsammlung", "unknown form collection", "standard"),
    _r("formulaire.cartouche", "standard", E, "cartouche de formulaire absent", "Schriftfeld des Formulars fehlt", "form title block missing", "standard"),
    _r("formulaire.expression", "standard", E, "expression de formulaire invalide", "Ungültiger Formularausdruck", "invalid form expression", "standard"),
    _r("formulaire.logo", "standard", E, "logo de page de garde invalide", "Ungültiges Deckblatt-Logo", "invalid title page logo", "standard"),
    _r("automates.format", "standard", E, "format d'adresse par défaut absent", "Standard-Adressformat fehlt", "default address format missing", "standard"),
    _r("automates.gabarit", "standard", E, "gabarit d'adresse automate invalide", "Ungültige SPS-Adressvorlage", "invalid PLC address template", "standard"),
    _r("traduction", "traduction", A, "libellé du standard sans traduction", "Stammdatentext ohne Übersetzung", "standard text without translation", "standard"),
    # --- bibliothèque --------------------------------------------------------------------
    _r("bibliotheque.doublon", "bibliotheque", E, "élément de bibliothèque en double", "Doppeltes Stammdatenelement", "duplicate library item", "bibliotheque"),
    _r("bibliotheque.surcharge", "bibliotheque", A, "surcharge ou masque d'article à revoir", "Zu prüfende Artikelüberschreibung oder -ausblendung", "part override or hiding to review", "bibliotheque"),
    _r("bibliotheque.reference", "bibliotheque", E, "référence inconnue", "Unbekannte Referenz", "unknown reference", "bibliotheque"),
    _r("bibliotheque.identifiant", "bibliotheque", E, "identifiant d'article invalide", "Ungültige Artikelkennung", "invalid part number", "bibliotheque"),
    _r("bibliotheque.composition", "bibliotheque", E, "composition d'ensemble invalide", "Ungültige Baugruppen-Zusammensetzung", "invalid assembly composition", "bibliotheque"),
    _r("bibliotheque.accessoire", "bibliotheque", E, "accessoire inconnu", "Unbekanntes Zubehör", "unknown accessory", "bibliotheque"),
    _r("bibliotheque.definition", "bibliotheque", E, "définition de fonction invalide", "Ungültige Funktionsdefinition", "invalid function definition", "bibliotheque", variable=True),
    _r("bibliotheque.fonction", "bibliotheque", E, "modèle de fonctions d'article invalide", "Ungültige Artikelfunktionen", "invalid part function template", "bibliotheque", variable=True),
    _r("bibliotheque.symbole", "bibliotheque", E, "symbole invalide", "Ungültiges Symbol", "invalid symbol", "bibliotheque", variable=True),
    _r("bibliotheque.macro", "bibliotheque", E, "macro invalide", "Ungültiges Makro", "invalid macro", "bibliotheque", variable=True),
    _r("bibliotheque.variante", "bibliotheque", E, "variante de symbole non admise ou dessin de variante invalide",
       "Unzulässige Symbolvariante oder ungültige Variantengrafik", "symbol variant not allowed or invalid variant graphics", "bibliotheque"),
    _r("bibliotheque.cable", "bibliotheque", E, "article de câble invalide", "Ungültiger Kabelartikel", "invalid cable part", "bibliotheque", variable=True),
    _r("bibliotheque.fiche", "bibliotheque", E, "article de fiche invalide", "Ungültiger Steckerartikel", "invalid plug part", "bibliotheque", variable=True),
    _r("bibliotheque.automate", "bibliotheque", E, "article d'automate invalide", "Ungültiger SPS-Artikel", "invalid PLC part", "bibliotheque", variable=True),
    _r("bibliotheque.remplacant", "bibliotheque", E, "article abandonné ou article de remplacement à revoir",
       "Zu prüfender Auslauf- oder Ersatzartikel", "discontinued or replacement part to review", "bibliotheque", variable=True),
    _r("bibliotheque.categorie_vide", "bibliotheque", A, "article sans catégorie", "Artikel ohne Kategorie", "part without category", "bibliotheque"),
    _r("bibliotheque.modele_3d", "bibliotheque", A, "modèle 3D d'article aux cotes différentes de l'article",
       "3D-Modell mit anderen Abmessungen als der Artikel", "3D model of a part with dimensions other than the part", "bibliotheque"),
    _r("bibliotheque.categorie", "bibliotheque", I, "catégorie d'article hors table des lettres", "Artikelkategorie ohne Kennbuchstaben", "part category without identifying letter", "bibliotheque"),
    _r("dictionnaire.doublon", "traduction", A, "entrée de dictionnaire en double", "Doppelter Wörterbucheintrag", "duplicate dictionary entry", "bibliotheque"),
    _r("dictionnaire.langue", "traduction", A, "langue de dictionnaire hors du profil", "Wörterbuchsprache nicht im Profil", "dictionary language not in the profile", "bibliotheque"),
    _r("dictionnaire.vide", "traduction", A, "entrée de dictionnaire sans traduction", "Wörterbucheintrag ohne Übersetzung", "dictionary entry without translation", "bibliotheque"),
    # --- repérage et appareils du projet ---------------------------------------------------
    _r("reperage.lettre", "reperage", E, "lettre absente de la table des lettres", "Kennbuchstabe nicht in der Tabelle", "identifying letter not in the letter table"),
    _r("reperage.doublon", "reperage", E, "repère en double", "Doppeltes BMK", "duplicate DT"),
    _r("reperage.marque", "reperage", A, "repère marqué « ? » à numéroter", "BMK mit Merker »?« zu nummerieren", "DT flagged “?” to be numbered"),
    _r("reperage.lettre_categorie", "reperage", A, "lettre incohérente avec la catégorie de l'article", "Kennbuchstabe passt nicht zur Artikelkategorie", "identifying letter does not match the part category"),
    _r("reperage.conversion", "reperage", E, "conversion d'un ancien repère", "Umsetzung eines Alt-BMK", "conversion of a legacy DT", variable=True),
    _r("reperage.collision", "reperage", A, "collision après conversion", "Kollision nach der Umsetzung", "collision after conversion"),
    _r("appareil.principales", "appareil", E, "fonctions principales sans désignation", "Hauptfunktionen ohne Bezeichnung", "main functions without designation"),
    _r("appareil.designation", "appareil", E, "désignation de fonction en double", "Doppelte Funktionsbezeichnung", "duplicate function designation"),
    _r("appareil.article", "appareil", I, "appareil sans article", "Betriebsmittel ohne Artikel", "device without part"),
    _r("appareil.article_abandonne", "appareil", A, "article abandonné", "Auslaufartikel", "discontinued part"),
    # P007004 d'EPLAN : des désignations identiques sont admises, signalées par ce message réglable.
    _r("appareil.point_double", "appareil", A, "désignation de point de connexion en double", "Doppelte Anschlussbezeichnung",
       "duplicate connection point designation"),
    # P007016 d'EPLAN : deux modèles de fonction de l'appareil aux mêmes désignations de points (gravité à vérifier).
    _r("appareil.modele_double", "appareil", A, "modèles de fonction en double", "Doppelte Funktionsschablonen",
       "duplicate function templates"),
    _r("boite_noire.imbrication", "appareil", A, "appareil dans les boîtes noires de plusieurs appareils",
       "Betriebsmittel in Black Boxes mehrerer Betriebsmittel", "device inside the black boxes of several devices"),
    _r("borne.sans_principale", "appareil", E, "borne sans borne principale", "Klemme ohne Hauptklemme", "terminal without main terminal"),
    _r("borne.principales", "appareil", E, "borne à plusieurs bornes principales", "Klemme mit mehreren Hauptklemmen", "terminal with several main terminals"),
    _r("borne.article_auxiliaire", "appareil", A, "borne auxiliaire avec un article", "Nebenklemme mit Artikel", "auxiliary terminal with a part"),
    _r("projet.vide", "projet", I, "projet sans appareil", "Projekt ohne Betriebsmittel", "project without device"),
    _r("projet.standard", "projet", I, "projet sur une version non active du standard", "Projekt auf nicht aktiver Standardversion", "project on an inactive version of the standard"),
    _r("revision.visa", "projet", A, "visa manquant sur une révision figée", "Fehlender Prüfvermerk", "missing sign-off on a frozen revision"),
    _r("nomenclature.article", "nomenclature", A, "article manquant dans la nomenclature", "Fehlender Artikel in der Stückliste", "missing part in the bill of materials"),
    _r("nomenclature.longueur", "nomenclature", A, "longueur manquante dans la nomenclature", "Fehlende Länge in der Stückliste", "missing length in the bill of materials"),
    _r("traduction.manquante", "traduction", I, "texte sans traduction dans une langue du projet", "Text ohne Übersetzung in einer Projektsprache", "text without translation in a project language"),
    # --- schéma --------------------------------------------------------------------------
    _r("schema.port", "schema", E, "port de symbole inconnu", "Unbekannter Symbolanschluss", "unknown symbol connection point"),
    _r("schema.variante", "schema", E, "variante non admise par le symbole placé", "Symbolvariante vom Symbol nicht zugelassen", "variant not allowed by the placed symbol"),
    _r("schema.definition", "schema", A, "définition absente d'un objet du schéma", "Fehlende Definition im Schaltplan", "missing definition of a schematic object"),
    _r("schema.definition_liaison", "schema", A, "définition de liaison mal posée", "Verbindungsdefinition falsch platziert", "connection definition point misplaced"),
    _r("schema.ligne_liaison", "schema", A, "ligne de liaison dont un bout n'est sur aucun point de connexion",
       "Verbindungslinie mit offenem Ende", "connection line with an end on no connection point"),
    _r("schema.ligne_sur_point", "schema", A, "ligne de liaison passant sur un point de connexion sans le raccorder",
       "Verbindungslinie über einem Anschluss, den sie nicht verbindet",
       "connection line running over a connection point it does not connect"),
    _r("schema.textes", "schema", A, "textes qui se chevauchent", "Überlappende Texte", "overlapping texts"),
    _r("schema.interruption", "schema", A, "interruption de liaison orpheline", "Verwaiste Unterbrechungsstelle", "orphan interruption point"),
    _r("schema.interruption_etoile", "schema", A, "plusieurs sources d'étoile pour une même interruption",
       "Mehrere Sternquellen für eine Unterbrechungsstelle", "several star sources for one interruption point"),
    _r("schema.non_raccorde", "schema", A, "point de connexion non raccordé", "Nicht angeschlossener Anschlusspunkt", "connection point not connected"),
    _r("schema.non_represente", "schema", I, "appareil sans représentation", "Betriebsmittel ohne Darstellung", "device without representation"),
    _r("macro.bord_double", "schema", E, "bord de macro en double (nom et variante)", "Makrokasten doppelt (Name und Variante)", "duplicate macro box (name and variant)"),
    _r("macro.bord_vide", "schema", A, "bord de macro vide", "Leerer Makrokasten", "empty macro box"),
    _r("macro.bord_reference", "schema", A, "bord de macro référençant une macro inconnue",
       "Referenzierender Makrokasten ohne Makro", "referencing macro box without macro"),
    _r("macro.bord_symbole", "schema", E, "bord de macro de symbole sans représentation unique",
       "Symbolmakro-Kasten ohne eindeutige Darstellung", "symbol macro box without a single representation"),
    _r("schema.tension_bobine", "schema", E, "tension de bobine différente du potentiel", "Spulenspannung weicht vom Potenzial ab", "coil voltage differs from the potential"),
    _r("potentiel.contradiction", "schema", E, "potentiels contradictoires", "Widersprüchliche Potenziale", "contradictory potentials"),
    _r("potentiel.cles", "schema", A, "clés de potentiel incohérentes", "Unstimmige Potenzialschlüssel", "inconsistent potential keys"),
    _r("borne.type_potentiel", "schema", A, "type de potentiel de borne contraire au potentiel", "Potenzialtyp der Klemme passt nicht zum Potenzial",
       "terminal potential type does not match the potential"),
    _r("liaison.contradiction", "schema", E, "liaisons contradictoires", "Widersprüchliche Verbindungen", "contradictory connections"),
    _r("liaison.doublon", "schema", A, "liaison en double", "Doppelte Verbindung", "duplicate connection"),
    _r("liaison.coupure_orpheline", "schema", A, "point de coupure sur aucune liaison de l'autoconnecting",
       "Verbindungsunterbrechung auf keiner Autoconnecting-Verbindung", "break point on no autoconnect connection"),
    _r("unifilaire.doublon", "schema", E, "fonction représentée deux fois en unifilaire", "Funktion doppelt einpolig dargestellt", "function shown twice in single-line"),
    _r("schema.representation_doublon", "schema", E, "fonction à deux représentations principales",
       "Funktion mit zwei Hauptdarstellungen", "function with two main representations"),
    _r("schema.vue_ensemble_doublon", "schema", E, "fonction deux fois en vue d'ensemble", "Funktion doppelt in der Übersicht", "function twice in the overview"),
    _r("schema.vue_ensemble_seule", "schema", A, "vue d'ensemble sans représentation multipolaire",
       "Übersichtsdarstellung ohne mehrpolige Darstellung", "overview without multi-line representation"),
    _r("schema.paire_seule", "schema", A, "renvoi de paire sans représentation principale", "Paarverweis ohne Hauptdarstellung", "pair cross-reference without main representation"),
    _r("unifilaire.sans_multipolaire", "schema", A, "unifilaire sans représentation multipolaire", "Einpolig ohne mehrpolige Darstellung", "single-line without multi-line representation"),
    _r("garde.formulaire", "schema", E, "formulaire de page de garde invalide", "Ungültiges Deckblattformular", "invalid title page form", variable=True),
    # --- câbles --------------------------------------------------------------------------
    _r("cable.conducteur_manquant", "cable", A, "conducteur manquant", "Fehlende Ader", "missing conductor"),
    _r("cable.orpheline", "cable", A, "affectation de conducteur orpheline", "Verwaiste Aderzuordnung", "orphan conductor assignment"),
    _r("cable.pe", "cable", E, "conducteur PE mal affecté", "PE-Ader falsch zugeordnet", "PE conductor wrongly assigned", variable=True),
    _r("cable.section", "cable", A, "section de conducteur insuffisante", "Zu kleiner Aderquerschnitt", "conductor cross-section too small"),
    _r("cable.double", "cable", A, "câble représenté deux fois", "Kabel doppelt dargestellt", "cable shown twice"),
    _r("cable.hors_cable", "cable", A, "connexion coupée hors d'un câble", "Geschnittene Verbindung ohne Kabel", "cut connection outside a cable"),
    _r("cable.trait", "cable", A, "trait de câble mal posé", "Kabeldefinitionslinie falsch platziert", "cable definition line misplaced"),
    _r("cable.non_affecte", "cable", I, "câble sans conducteur affecté", "Kabel ohne zugeordnete Ader", "cable without assigned conductor"),
    _r("cable.role", "cable", A, "conducteur d'un autre rôle (N…)", "Ader mit anderem Potenzialtyp (N…)", "conductor of another role (N…)"),
    _r("cable.blindage", "cable", A, "blindage mal raccordé", "Schirm falsch angeschlossen", "shield wrongly connected"),
    _r("cable.brochage", "cable", E, "conducteur hors du brochage du câble confectionné", "Ader nicht nach Steckerbelegung des Kabels", "conductor outside the pin assignment of the assembled cable"),
    _r("cable.confection", "cable", A, "fiche du câble confectionné absente", "Stecker des vorkonfektionierten Kabels fehlt", "plug of the assembled cable missing"),
    _r("cable.pe_multiples", "cable", A, "plusieurs conducteurs PE coupés", "Mehrere PE-Adern geschnitten", "several PE conductors intersected"),
    _r("cable.paire", "cable", A, "paire de conducteurs séparée", "Aderpaar getrennt", "conductor pair split"),
    _r("cable.blindage_paire", "cable", A, "conducteur hors de son blindage de paire", "Ader ausserhalb ihres Paarschirms",
       "conductor outside its pair shield"),
    _r("cable.entree", "cable", A, "entrée de câble inconnue", "Unbekannte Kabeleinführung", "unknown cable entry"),
    _r("cable.hors_article", "cable", A, "conducteur hors du modèle de fonctions de l'article du câble",
       "Ader ohne Funktionsschablone im Kabelartikel", "cable connection without function template in the cable part"),
    # --- fiches --------------------------------------------------------------------------
    _r("fiche.designation", "fiche", E, "désignation de broche invalide", "Ungültige Stiftbezeichnung", "invalid pin designation"),
    _r("fiche.doublon", "fiche", E, "broche en double", "Doppelter Stift", "duplicate pin"),
    _r("fiche.sans_definition", "fiche", A, "fiche sans définition", "Stecker ohne Steckerdefinition", "plug without plug definition"),
    _r("fiche.represente_plusieurs_fois", "fiche", A, "fiche représentée plusieurs fois", "Stecker mehrfach dargestellt", "plug shown several times"),
    _r("fiche.cable_conducteurs", "fiche", A, "plus de broches raccordées que de conducteurs", "Mehr Stifte als Adern", "more pins connected than conductors"),
    _r("fiche.appariement", "fiche", E, "appariement de fiches invalide", "Ungültige Steckerpaarung", "invalid plug pairing"),
    _r("fiche.appariement_incomplet", "fiche", I, "broche sans contrepartie dans la fiche appariée", "Stift ohne Gegenstück im Gegenstecker", "pin without counterpart in the mating plug"),
    _r("fiche.non_placee", "fiche", I, "broche non placée", "Stift nicht platziert", "pin not placed"),
    # --- automates -----------------------------------------------------------------------
    _r("automate.format", "automate", E, "format d'adresse inconnu", "Unbekanntes Adressformat", "unknown address format"),
    _r("automate.designation", "automate", E, "désignation de point automate invalide", "Ungültige SPS-Anschlussbezeichnung", "invalid PLC connection point designation"),
    _r("automate.adresse_doublon", "automate", E, "adresse automate en double", "Doppelte SPS-Adresse", "duplicate PLC address"),
    _r("automate.station_doublon", "automate", E, "adresse de station en double", "Doppelte Stationsadresse", "duplicate station address"),
    _r("automate.emplacement_doublon", "automate", E, "emplacement occupé deux fois", "Steckplatz doppelt belegt", "slot occupied twice"),
    _r("automate.vue_ensemble_doublon", "automate", E, "carte deux fois en vue d'ensemble", "Karte doppelt in der Übersicht", "card twice in the overview"),
    _r("automate.type_signal", "automate", E, "type de signal incohérent", "Unstimmiger Signaltyp", "inconsistent signal type", variable=True),
    _r("automate.hors_format", "automate", A, "adresse hors format", "Adresse ausserhalb des Formats", "address outside the format"),
    _r("automate.a_supprimer", "automate", A, "carte ou point automate marqué pour suppression",
       "SPS-Karte oder -Anschluss zum Löschen markiert", "PLC card or connection point marked for deletion"),
    _r("automate.mnemonique_doublon", "automate", A, "mnémonique en double", "Doppeltes Symbol (Mnemonik)", "duplicate symbolic address"),
    _r("automate.sans_boite", "automate", A, "point automate sans boîte", "SPS-Anschluss ohne SPS-Kasten", "PLC connection point without PLC box"),
    _r("automate.sans_multipolaire", "automate", A, "carte sans représentation multipolaire", "Karte ohne mehrpolige Darstellung", "card without multi-line representation"),
    _r("automate.bus", "automate", A, "bus de terrain incohérent", "Unstimmiger Feldbus", "inconsistent fieldbus"),
    _r("automate.bus_sans_nom", "automate", I, "point de bus sans nom de bus", "Busanschluss ohne Busnamen", "bus connection point without bus name"),
    _r("automate.sans_adresse", "automate", I, "point automate sans adresse", "SPS-Anschluss ohne Adresse", "PLC connection point without address"),
    _r("automate.sans_emplacement", "automate", I, "carte sans emplacement", "Karte ohne Steckplatz", "card without slot"),
    _r("automate.sans_vue_ensemble", "automate", I, "carte absente de la vue d'ensemble", "Karte nicht in der Übersicht", "card missing from the overview"),
    _r("automate.non_place", "automate", I, "point automate non placé", "SPS-Anschluss nicht platziert", "PLC connection point not placed"),
    # topologie de bus, points multipolaires, réglages par CPU
    _r("automate.bus_plage", "automate", E, "adresse de station hors de la plage du système de bus",
       "Stationsadresse nicht im Bereich des Bussystems", "station address outside the bus system range", variable=True),
    _r("automate.port_double", "automate", E, "port de bus relié deux fois", "Busport doppelt verbunden", "bus port connected twice"),
    _r("automate.liaison_bus", "automate", E, "liaison de bus incohérente", "Unstimmige Busverbindung", "inconsistent bus connection",
       variable=True),
    _r("automate.bus_maitres", "automate", E, "bus à plusieurs maîtres", "Bus mit mehreren Mastern", "bus with several masters"),
    _r("automate.bus_sans_maitre", "automate", A, "bus sans maître", "Bus ohne Master", "bus without a master"),
    _r("automate.bus_systeme", "automate", A, "systèmes de bus différents sur un bus", "Verschiedene Bussysteme auf einem Bus",
       "different bus systems on one bus"),
    _r("automate.bus_non_relie", "automate", I, "station non reliée au maître du bus", "Station nicht mit dem Busmaster verbunden",
       "station not connected to the bus master"),
    _r("automate.cpu_doublon", "automate", E, "nom de CPU attribué plusieurs fois", "CPU-Name mehrfach vergeben",
       "CPU name assigned several times"),
    _r("automate.cpu_inconnue", "automate", A, "CPU inconnue dans la station", "Unbekannte CPU in der Station",
       "unknown CPU in the station"),
    _r("automate.carte_sans_cpu", "automate", A, "carte sans CPU dans une station à plusieurs CPU",
       "Karte ohne CPU in einer Station mit mehreren CPUs", "card without CPU in a station with several CPUs"),
    # interfaces de bus, réseaux physiques et logiques
    _r("automate.interface_principal", "automate", E, "interface de bus sans port principal, ou à plusieurs",
       "Busschnittstelle ohne oder mit mehreren Hauptanschlüssen", "bus interface without or with several main bus ports"),
    _r("automate.interface_contradiction", "automate", A, "données contradictoires dans une interface de bus",
       "Widersprüchliche Angaben in einer Busschnittstelle", "contradictory data in a bus interface"),
    _r("automate.interface_sans_nom", "automate", A, "port de bus Ethernet sans nom d'interface",
       "Ethernet-Busport ohne Busschnittstellennamen", "Ethernet bus port without bus interface name"),
    _r("automate.reseau_sans_nom", "automate", I, "réseau physique sans nom", "Physisches Netz ohne Namen",
       "physical network without name"),
    _r("automate.reseau_physique", "automate", E, "réseau physique incohérent", "Unstimmiges physisches Netz",
       "inconsistent physical network"),
    _r("automate.reseau_non_relie", "automate", A, "ports d'un réseau physique non reliés entre eux",
       "Busports eines physischen Netzes nicht miteinander verbunden", "bus ports of a physical network not connected to each other"),
    _r("automate.reseau_station_doublon", "automate", E, "adresse de station en double dans un réseau physique",
       "Stationsadresse doppelt in einem physischen Netz", "station address duplicated in a physical network"),
    _r("automate.reseau_logique", "automate", A, "réseau logique sur plusieurs réseaux physiques",
       "Logisches Netz in mehreren physischen Netzen", "logical network in several physical networks"),
    _r("automate.poles", "automate", A, "pôles d'un point multipolaire non représentés", "Pole eines mehrpoligen Anschlusses nicht dargestellt",
       "poles of a multi-pole connection point not represented"),
    _r("automate.aml_sans_article", "automate", A, "carte importée (AML) sans article", "Karte ohne Artikel importiert (AML)", "card imported (AML) without part"),
    _r("automate.aml_article_different", "automate", I, "article différent dans le fichier AML, non modifié",
       "Anderer Artikel in der AML-Datei, nicht geändert", "different part in the AML file, not changed"),
    # --- implantation ---------------------------------------------------------------------
    _r("implantation.doublon", "implantation", A, "appareil placé deux fois", "Betriebsmittel doppelt platziert", "device placed twice"),
    _r("implantation.chevauchement", "implantation", A, "chevauchement en implantation", "Überlappung im Montageaufbau", "overlap in the panel layout"),
    _r("implantation.hors_plaque", "implantation", A, "objet hors de la plaque", "Objekt ausserhalb der Montageplatte", "object outside the mounting panel"),
    _r("implantation.rail_plein", "implantation", A, "rail plein", "Tragschiene voll", "mounting rail full"),
    _r("implantation.sans_dimensions", "implantation", A, "article sans dimensions", "Artikel ohne Abmessungen", "part without dimensions"),
    _r("implantation.dimensions", "implantation", I, "dimensions reprises par défaut", "Abmessungen ersatzweise übernommen", "dimensions taken by default"),
    _r("implantation.non_place", "implantation", I, "article non placé", "Artikel nicht platziert", "part not placed"),
    _r("implantation.vue", "implantation", A, "appareil placé dans une autre vue que sa fixation",
       "Betriebsmittel in einer Ansicht platziert, die nicht zur Befestigung passt", "device placed in a view that does not match its mounting"),
    _r("implantation.degagement", "implantation", A, "appareil dans un dégagement de montage", "Betriebsmittel im Einbauabstand",
       "device within a mounting clearance"),
    _r("implantation.zone_verrouillee", "implantation", A, "appareil dans une zone verrouillée (placement interdit)",
       "Betriebsmittel im gesperrten Bereich", "device within a locked area"),
    _r("implantation.thermique", "implantation", A, "armoire trop chaude (température intérieure au-dessus de l'admise)",
       "Schaltschrank zu warm (Innentemperatur über der zulässigen)", "enclosure too hot (internal temperature above the permitted one)"),
    _r("implantation.thermique_repartition", "implantation", A, "pertes mal réparties entre le haut et le bas de l'armoire",
       "Ungleiche Verlustleistungsverteilung im Schaltschrank", "unequal dissipation layout in the enclosure"),
    _r("implantation.depassement", "implantation", A, "dépasse de la porte ou de l'armoire", "Ragt über Tür oder Gehäuse hinaus", "protrudes beyond the door or the enclosure"),
    # Pro Panel (modèle 3D tiré de l'implantation)
    _r("implantation.collision", "implantation", A, "collision en 3D", "Kollision im 3D-Aufbau", "3D collision"),
    _r("implantation.profondeur", "implantation", A, "plus profond que l'armoire ou la plaque", "Tiefer als Gehäuse oder Montageplatte", "deeper than the enclosure or the mounting panel"),
    _r("implantation.porte", "implantation", A, "appareil de porte contre la plaque, porte fermée",
       "Türgerät stösst bei geschlossener Tür an die Montageplatte", "door device hits the mounting panel with the door closed"),
    _r("implantation.vue_cote", "implantation", A, "vue de côté incompatible avec la face", "Seitenansicht passt nicht zur Vorderansicht", "side view does not match the front view"),
    # Pro Panel, étape 2 (routage des fils)
    _r("implantation.chemin", "implantation", A, "chemin de routage relié à rien", "Routingpfad ohne Verbindung", "routing path connected to nothing"),
    _r("implantation.non_routable", "implantation", A, "connexion non routable", "Verbindung nicht routbar", "connection cannot be routed"),
    _r("implantation.remplissage", "implantation", A, "goulotte trop remplie", "Kabelkanal überfüllt", "wire duct overfilled"),
    _r("implantation.routage_perime", "implantation", I, "routage des fils périmé", "Drahtrouting veraltet", "wire routing out of date"),
    # Topologie entre armoires (module Topology d'EPLAN) : réseau de chemins de routage et son routage mémorisé
    _r("topologie.chemin", "cable", A, "chemin ou point de routage de la topologie relié à rien",
       "Routingstrecke oder Routingpunkt der Topologie ohne Verbindung", "topology routing path or point connected to nothing"),
    _r("topologie.non_routable", "cable", A, "connexion ou câble non routable dans la topologie",
       "Verbindung oder Kabel in der Topologie nicht routbar", "connection or cable cannot be routed in the topology"),
    _r("topologie.routage_perime", "cable", I, "routage de la topologie périmé", "Topologie-Routing veraltet",
       "topology routing out of date"),
    # Pro Panel, étape 3 (usinages des pièces : plaque, porte, parois)
    _r("implantation.usinage_hors_piece", "implantation", A, "usinage hors de sa pièce", "Bearbeitung ausserhalb des Bauteils", "machining outside its part"),
    _r("implantation.usinage_chevauchement", "implantation", A, "usinages qui se chevauchent", "Bearbeitungen überschneiden sich", "overlapping machinings"),
    _r("implantation.usinage_bord", "implantation", A, "usinage trop près du bord", "Bearbeitung zu nah am Rand", "machining too close to the edge"),
    # Pro Panel, finitions (zones interdites au perçage, câbles routés en entier)
    _r("implantation.usinage_zone_interdite", "implantation", A, "usinage dans une zone interdite au perçage",
       "Bearbeitung in einer Sperrfläche", "machining in a restricted area"),
    _r("implantation.usinage_sans_gabarit", "implantation", I, "appareil sur une pièce usinée sans gabarit de perçage",
       "Betriebsmittel auf einer NC-relevanten Fläche ohne Bohrbild", "device on an NC-relevant surface without a drilling pattern"),
    _r("implantation.longueur_cable", "implantation", I, "longueur de câble saisie ≠ longueur routée",
       "eingegebene Kabellänge ≠ geroutete Länge", "entered cable length ≠ routed length"),
    # Pro Panel, suite (tracés imposés, rayons de courbure)
    _r("implantation.trace_impose", "implantation", A, "tracé imposé impossible", "Verlegestreckenvorgabe nicht einhaltbar",
       "routing track specification cannot be met"),
    _r("implantation.trace_collision", "implantation", A, "tracé dessiné au travers d'un objet",
       "Gezeichnete Verlegestrecke durch ein Objekt", "drawn routing track through an item"),
    _r("implantation.rayon_courbure", "implantation", A, "rayon de courbure minimal non tenu", "Minimaler Biegeradius unterschritten",
       "minimum bending radius not met"),
    _r("implantation.plage", "implantation", A, "objet dans une plage de routage", "Objekt in einem Verlegebereich",
       "item in a routing range"),
    # jeux de barres et liaisons par barre de phase
    _r("implantation.jeu_barres", "implantation", A, "appareil qui dépasse du jeu de barres",
       "Betriebsmittel ragt über das Sammelschienensystem hinaus", "device overhanging the busbar system"),
    _r("implantation.jeu_barres_poles", "implantation", A, "pôles pris hors du jeu de barres, ou moins que ceux de l'appareil",
       "Belegte Pole ausserhalb des Sammelschienensystems oder weniger als die des Betriebsmittels",
       "poles taken outside the busbar system, or fewer than the device's"),
    _r("implantation.adaptateur", "implantation", I, "appareil sur un jeu de barres sans adaptateur",
       "Betriebsmittel auf Sammelschienensystem ohne Adapter", "device on a busbar system without adapter"),
    _r("barre_phase.vide", "schema", A, "barre de phase sans connexion du schéma", "Phasenschiene ohne Verbindung im Schaltplan",
       "phase busbar without schematic connection"),
    _r("barre_phase.article", "schema", I, "barre de phase sans article", "Phasenschiene ohne Artikel", "phase busbar without part"),
    # articles du projet sans appareil (fournitures)
    _r("fourniture.article_abandonne", "appareil", A, "fourniture dont l'article est abandonné", "Projektartikel ist ein Auslaufartikel",
       "project part is discontinued"),
    _r("rapport.decoupage_sans_repere", "schema", A, "rapport découpé par repère de structure : appareils sans ce repère, dans aucun bloc",
       "Nach Strukturkennzeichen aufgeteilte Auswertung: Betriebsmittel ohne dieses Kennzeichen, in keinem Block",
       "report split by structure identifier: devices without that identifier, in no block"),
    # rapports intégrés (posés dans une page de schéma)
    _r("rapport.integre_tronque", "schema", A, "rapport intégré dont le cadre ne montre pas toutes les lignes",
       "Eingebettete Auswertung, deren Rahmen nicht alle Zeilen zeigt", "embedded report whose frame does not show every row"),
    _r("rapport.integre_formulaire", "schema", E, "rapport intégré dont le formulaire est absent du standard",
       "Eingebettete Auswertung, deren Formular im Standard fehlt", "embedded report whose form is missing from the standard"),
    # Pro Panel, suite (formats machine, modèles STEP de fabricant)
    _r("implantation.usinage_outil", "implantation", E, "usinage sans outil sur la machine", "Bearbeitung ohne Werkzeug auf der Maschine",
       "machining without a tool on the machine"),
    _r("implantation.usinage_format", "implantation", A, "usinage que le format de la machine n'écrit pas",
       "Bearbeitung, die das Maschinenformat nicht ausgibt", "machining not written by the machine format"),
    # Confection des fils (machines de fils du standard)
    _r("implantation.fil_machine", "implantation", A, "fil hors des limites de la machine de fils ou non routé",
       "Draht ausserhalb der Grenzen der Drahtmaschine oder nicht verlegt", "wire outside the limits of the wire machine or not routed"),
    _r("bibliotheque.modele_3d_step", "bibliotheque", A, "modèle 3D STEP non converti (OpenCASCADE absent)",
       "STEP-3D-Modell nicht umgewandelt (OpenCASCADE fehlt)", "STEP 3D model not converted (OpenCASCADE missing)", "bibliotheque"),
)

CATALOGUE: dict[str, RegleControle] = {r.code: r for r in _REGLES}
assert VERIFIABLES_EN_LIGNE <= CATALOGUE.keys(), sorted(VERIFIABLES_EN_LIGNE - CATALOGUE.keys())

NON_REGLABLES = frozenset({"controles.schema", "controles.regle", "standard.chargement"})
"""Règles que le schéma de contrôle ne peut ni désactiver ni abaisser : sans elles, un schéma
fautif se cacherait lui-même."""


def regle(code: str) -> RegleControle | None:
    return CATALOGUE.get(code)


def par_domaine() -> dict[str, list[RegleControle]]:
    groupes: dict[str, list[RegleControle]] = {d: [] for d in DOMAINES}
    for r in _REGLES:
        groupes.setdefault(r.domaine, []).append(r)
    return {d: v for d, v in groupes.items() if v}


__all__ = ["CATALOGUE", "DOMAINES", "NON_REGLABLES", "PORTEES", "VERIFIABLES_EN_LIGNE", "RegleControle", "par_domaine", "regle"]
