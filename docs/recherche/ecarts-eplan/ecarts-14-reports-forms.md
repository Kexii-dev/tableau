# Écarts EPLAN : rapports, formulaires, étiquetage (14-reports-forms)

D'après la référence EPLAN d'OpenECraft, fork Wildness7471, branche docs/eplan-reference, MIT/Apache-2.0 ; sources eplan.help 2027. Vérifié dans tableau le 2026-12-08 par lecture du code et de la doc (aucun test lancé). Lot B12 (articles et rapports) le même jour : E-14-036 passée à ✅, 6 lignes B reportées (raison dans la ligne). Lot « rapports intégrés, découpage, modèles » du 2026-12-11 : E-14-001, E-14-010, E-14-025 et E-14-032 passées à ✅ (et avec elles E-14-026 et E-14-028), tests à l'appui (`tests/test_rapports_integres.py`, `tests/test_rapports_decoupage_modeles.py`).

Remarque de fond : dans tableau, un **formulaire** est une description YAML du standard (`standard/schema.py` `Formulaire` : source, filtre, tri, groupe, en-tête, colonnes en expressions) et un **rapport** du projet en est l'instance (`db/schemas.py` `Rapport` : formulaire, filtre de structure, structure et numéro des pages). Les données viennent de sources ouvertes (`exports/sources.py`), pas d'une liste fixe de types de rapport. Il n'y a pas d'éditeur graphique de formulaires.

## Comptes

| ✅ | ◐ | ❌ | — | ? | Total |
|---|---|---|---|---|---|
| 36 | 30 | 28 | 9 | 0 | 103 |

| Prio A | Prio B | Prio C |
|---|---|---|
| 0 | 2 | 56 |

## Écarts (◐, ❌, ?)

| ID | Capacité EPLAN (courte) | tableau | État | Prio | Où / ce qui manque |
|---|---|---|---|---|---|
| E-14-001 | Rapport en pages, en rapport intégré ou en fichier | oui | ✅ | B | rapports en pages (`db/depot_rapports.py`), gabarits d'export, et rapport intégré dans une page de schéma (E-14-032) |
| E-14-010 | Tri des pages par repère de structure (un bloc par lieu, par fonction) | découpage du rapport | ✅ | B | `Rapport.decoupage` (migration 0088 : aucun, `installation`, `lieu`, `installation_lieu`) : un bloc de pages par repère principal, sous la structure du rapport complétée du repère, numéroté depuis la première page (`depot_rapports.blocs`) ; fenêtre des rapports (liste à l'ajout, ▤ sur un rapport), `tableau rapport ajouter --decoupage`, `rapport decouper`, `PATCH /rapports/{id}` ; défaut : aucun, rapports existants inchangés. Choix : aspects `=` et `+` seulement ; profondeur = repère principal (`+S01.R1` avec `+S01`) ; ce qui n'a pas le repère n'est dans aucun bloc, signalé par `rapport.decoupage_sans_repere` (EPLAN les range dans un bloc sans repère) Décidé par David le 2026-12-11 : pas de bloc « sans lieu » (avertissement seulement) ; chaque bloc repart de la même première page. |
| E-14-025 | Modèles de rapports | modèles du projet | ✅ | B | `ModeleRapport` (migration 0089) : réglages nommés (formulaire, filtre, structure, première page, découpage) rangés dans le projet, créés de zéro ou depuis un rapport (☆) ; fichier d'échange du projet, donc repris d'un projet de base ; fenêtre des rapports (section « Modèles de rapports »), `tableau rapport modele …`, `/projets/{id}/modeles-rapports`. Choix : le tri reste celui du formulaire (un rapport n'a pas de tri propre) Décidé par David le 2026-12-11 : « Générer depuis les modèles » remet le rapport aux réglages du modèle. |
| E-14-032 | Rapports intégrés (posés dans une page) | objet de page « rapport » | ✅ | B | `ObjetGraphique` de type `rapport` (migration 0087 : `filtre`, `donnees`) : Insertion › Rapport intégré, cadre, formulaire et filtre (touche E), sélection, déplacement, copier-coller, annuler ; rendu écran, PDF (langue de sortie comprise), DXF ; actualisé avec « Actualiser tout » ou seul ; XML, macros, instantané ; `tableau rapport integrer`, `integres`, `retirer-integre`. Choix (EPLAN ne décrit pas le débordement) : les lignes hors du cadre ne sont pas dessinées, une dernière ligne dit combien il en manque, contrôle `rapport.integre_tronque` ; d'un seul tenant (rapport d'ensemble), un titre par groupe ; jamais figé, comme EPLAN. Non fait : l'option « page courante seulement » Décidé par David le 2026-12-11 : contenu trop long coupé, « … n ligne(s) non affichée(s) ». |
| E-14-036 | Figer des pages de rapport | rapport figé | ✅ | B | lot B12 : `Rapport.fige` (migration 0071), `depot_rapports.figer_rapport` ; figé, le rapport garde ses pages, « actualiser » le passe, le régénérer est refusé ; ❄ dans la fenêtre des rapports, `POST /rapports/{id}/figer`, `tableau rapport figer [--degeler]`. Écart voulu : EPLAN supprime le bloc et garde les pages, tableau garde le rapport marqué figé (dégel sans supprimer de pages) ; pas de filtre « page de rapport figée » dans le navigateur de pages |
| E-14-041 | Contenu d'un formulaire : éléments fixes et textes de remplacement | expressions ✅, graphisme fixe limité | ◐ | B | colonnes et en-tête en expressions ; seul graphisme : logo de page de garde et plan de perçage (`dessin`) ; **reportée (lot B12)** : éléments graphiques fixes de formulaire, avec l'éditeur de formulaires (E-14-042) |
| E-14-042 | Créer, contrôler, documenter un formulaire | YAML + `tableau profil verifier` | ◐ | B | pas d'éditeur graphique de formulaires ; doc dans `docs/architecture/format-profil.md` ; **reportée (lot B12)** : éditeur graphique de formulaires, plusieurs jours |
| E-14-006 | Rapport graphique (diagramme de séquence) | non | ❌ | C | — |
| E-14-007 | Appareils complexes (énergie) dans la liste d'appareils | non | ❌ | C | — |
| E-14-011 | Page de départ et numérotation par bloc | numéro de la première page | ◐ | C | `Rapport.numero` ; chaque bloc d'un rapport découpé (E-14-010) repart de ce numéro dans sa structure ; pas de numéro de départ propre à chaque repère |
| E-14-014 | Formulaire de la fonction principale prioritaire | non | ❌ | C | un câble ou un bornier ne porte pas son propre formulaire |
| E-14-017 | Choix manuel des appareils | filtre en expression | ◐ | C | `Formulaire.filtre` ; pas de liste à cocher |
| E-14-018 | Plan de raccordement pour une plaque de montage | non | ❌ | C | — |
| E-14-019 | Limites de sortie (câbles, borniers, fiches au-delà de N) | filtre par ligne | ◐ | C | pas de seuil par appareil |
| E-14-020 | Masquer les parties de repère identiques à la structure de la page | non | ❌ | C | rien trouvé dans `depot_rapports.py`, `exports/contexte.py` |
| E-14-021 | Groupe de sortie, décalage de page de départ | non | ❌ | C | — |
| E-14-022 | Plusieurs fonctions combinées sur une page | non | ❌ | C | `groupe` ouvre toujours une nouvelle page |
| E-14-080 | Dialogue de tri des pages | partiel | ◐ | C | découpage par installation, lieu ou les deux (E-14-010) ; pas de choix de profondeur ni d'autres aspects |
| E-14-081 | Sous-pages dans les noms de pages de rapport | non | ❌ | C | `numero_suivant` incrémente le nombre final seulement |
| E-14-083 | Propriétés des rapports et modèles | liste des rapports | ◐ | C | formulaire, filtre, pages, date de génération (`tableau rapport lister`) ; pas de tableau de propriétés |
| E-14-026 | Générer depuis un modèle | oui | ✅ | C | « Générer depuis les modèles » (`depot_rapports.generer_depuis_modeles`, `tableau rapport modele generer [NOM…]`) : crée le rapport du modèle ou remet le sien à ses réglages, puis génère ; EPLAN supprime l'ancien rapport et en refait un, tableau garde le même rapport |
| E-14-027 | Modèles conditionnels selon un filtre de projet | non | ❌ | C | — |
| E-14-028 | Export et import des modèles | fichier XML | ✅ | C | `exporter_modeles` / `importer_modeles` (« Exporter… », « Importer… », `tableau rapport modele exporter`, `importer [--remplacer]`) ; nom déjà pris : laissé ou remplacé ; formulaire absent du standard du projet : non repris |
| E-14-030 | Projet source et projet de rapports | non | ❌ | C | — |
| E-14-034 | Actualisation à l'ouverture | non | ❌ | C | actualisation à la demande seulement (`docs/guide/09-rapports-et-nomenclatures.md`) |
| E-14-035 | Filtre des pages modifiées | non | ❌ | C | — |
| E-14-038 | Arbre des rapports | liste | ◐ | C | fenêtre des rapports (liste, ↻, ×) ; pas d'arbre par type ni de rapports intégrés |
| E-14-039 | Réglages des articles pour les rapports (éclatement, combinaison) | règles fixes | ◐ | C | ensembles et accessoires listés en lignes ; pas de réglage du niveau d'éclatement |
| E-14-044 | Formulaires statiques et dynamiques (zones) | en-tête et tableau | ◐ | C | pas de pied de données ni de pied de page |
| E-14-045 | Zones conditionnelles | non | ❌ | C | — |
| E-14-046 | Formulaires conditionnels (sous-formulaires) | non | ❌ | C | — |
| E-14-047 | Formulaires suivants | non | ❌ | C | — |
| E-14-048 | Sens de remplissage (8 combinaisons) | lignes de haut en bas | ❌ | C | — |
| E-14-049 | Intertitres tirés des propriétés de tri | changement de page par groupe | ◐ | C | `Formulaire.groupe` ouvre une page, pas un intertitre |
| E-14-050 | Formulaire de plan d'affectation de câble (dessin des extrémités) | plan de câbles en tableau | ◐ | C | pas de dessin des extrémités ni des blindages |
| E-14-051 | Plans de bornes et de fiches : tableaux de câbles | colonnes destinations | ◐ | C | destinations extérieures et intérieures en texte (`contexte.py`) ; pas de bloc de câble |
| E-14-052 | Plans de raccordement (cibles sur plusieurs niveaux) | collections `connexions`, `extremites` | ◐ | C | pas de suivi à travers plusieurs niveaux |
| E-14-053 | Graphismes selon valeurs ou définitions de fonction | non | ❌ | C | — |
| E-14-054 | Quantités par emballage dans la nomenclature | `ceil` dans les expressions | ◐ | C | la quantité par emballage n'existe pas dans l'article |
| E-14-085 | Sommes (sous-total, report, total) | totaux de nomenclature | ◐ | C | `totaux` (lignes, montant) ; pas de report de page |
| E-14-086 | Dialogue de choix des textes de remplacement | non | ❌ | C | expressions écrites à la main |
| E-14-087 | Textes de remplacement d'une zone dynamique (cadres, ajustement) | alignement par colonne | ◐ | C | `ColonneFormulaire.alignement`, `largeur` |
| E-14-088 | Regrouper sur une ligne selon des propriétés | nomenclature regroupée | ◐ | C | `--regrouper` pour la nomenclature seulement |
| E-14-090 | Affectation de graphisme : index → graphisme | non | ❌ | C | — |
| E-14-091 | Affectation de graphisme : propriété et valeur → graphisme | non | ❌ | C | — |
| E-14-092 | Affectation de graphisme : définition de fonction → graphisme | non | ❌ | C | — |
| E-14-093 | Propriété « connexions » des formulaires de câble | non | ❌ | C | — |
| E-14-094 | Aides d'affichage de l'éditeur de formulaires | non | ❌ | C | pas d'éditeur de formulaires (E-14-042) |
| E-14-056 | Numérotation des colonnes et lignes | par page | ◐ | C | `GrilleFolio` ; pas de numérotation continue sur le projet ni par structure |
| E-14-057 | Numérotation GOST des chemins | partielle | ◐ | C | libellés de colonnes libres (ordre inversé possible), `sens_report`, reprise GOST ; pas de numérotation continue entre pages |
| E-14-061 | Graphismes de ponts générés (plans de bornes) | colonne `ponts` en texte | ◐ | C | pas de dessin du pont |
| E-14-062 | Graphisme de symbole dans un formulaire | non | ❌ | C | — |
| E-14-063 | Cadres d'alignement des textes de remplacement | non | ❌ | C | — |
| E-14-064 | Zones de texte dynamiques (retour à la ligne) | non | ❌ | C | aucun retour à la ligne dans `depot_rapports.py` ni `schemas/rendu.py` (grep) |
| E-14-065 | Graphismes fixes, fourches, lignes de câble des plans de raccordement | non | ❌ | C | — |
| E-14-068 | Structure du fichier : en-tête, étiquettes, pied | cellules + tableau | ◐ | C | `FeuilleExport.cellules` et `tableau` ; pas d'étiquettes côte à côte ni de pied répété |
| E-14-069 | Éléments de format (saut de page au changement de repère…) | expressions | ◐ | C | pas de saut de page ni d'action |
| E-14-071 | Sortie Excel avec modèle à repères | xlsx écrit de zéro | ◐ | C | `GabaritExport` n'a pas de fichier modèle Excel |
| E-14-072 | Dialogue de sortie (schéma, langue, fichier) | Fichier › Exporter › Listes du profil | ◐ | C | pas de choix de langue (langue du projet) |
| E-14-096 | Onglet fichier de l'étiquetage | xlsx, csv, encodage | ◐ | C | pas de sortie XML ni de variables de chemin |
| E-14-097 | En-tête et pied de l'étiquetage | cellules libres | ◐ | C | — |
| E-14-098 | Onglet étiquette (étiquettes côte à côte, lignes par étiquette) | non | ❌ | C | — |
| E-14-100 | Réglages des données d'articles de l'étiquetage | règles fixes | ◐ | C | voir E-14-039 |
| E-14-101 | Élément « propriété » (longueur, coupe) | expressions | ◐ | C | coupe à N caractères : non vérifié |
| E-14-102 | Texte d'étiquetage des machines de confection de fils | liste de fils du profil | ◐ | C | gabarit d'export « liste de fils » ; pas de format machine (Komax…) |

## Présent (✅)

- E-14-002 : types de rapport (sources ouvertes `nomenclature`, `schema`, `projet` et leurs collections, `exports/sources.py` ; plus large que la liste fixe d'EPLAN)
- E-14-003 : rapports par appareil (bornier, câble, fiche : `Formulaire.groupe`, une page par appareil)
- E-14-004 : rapports de vue d'ensemble, plusieurs fois le même avec des filtres différents (`Rapport.filtre`)
- E-14-005 : nomenclature et nomenclature récapitulative (`tableau nomenclature --regrouper`, `db/nomenclature.py`)
- E-14-008 : pages de rapport rangées dans la structure des pages (`Rapport.structure`)
- E-14-009 : bloc de rapport (`Rapport`, pages régénérées ensemble)
- E-14-012 : ordre de génération (`Rapport.ordre`)
- E-14-013 : formulaire par rapport (`Rapport.formulaire`)
- E-14-015 : formulaire propre à chaque bloc (chaque rapport a son formulaire)
- E-14-016 : filtre, tri, saut de page (`Formulaire.filtre`, `tri`, `groupe`)
- E-14-023 : description des pages de rapport (`Formulaire.titre`, expression)
- E-14-082 : dialogue « Nouveau rapport » (formulaire, première page, structure, filtre ; `docs/guide/09-rapports-et-nomenclatures.md`)
- E-14-029 : générer tous les rapports (« Actualiser tout », `tableau rapport generer`)
- E-14-033 : actualisation manuelle (↻ par rapport, « Actualiser tout »)
- E-14-037 : supprimer un rapport et ses pages (×, `tableau rapport supprimer`)
- E-14-040 : formulaires et cartouches comme données de base (`Standard.formulaires`, `Standard.cartouches`)
- E-14-043 : propriétés d'un formulaire (`Formulaire` : libellé, cartouche, hauteur de ligne, taille du texte, options)
- E-14-084 : copier un formulaire ou un cartouche (bloc YAML à copier sous un autre code)
- E-14-089 : éléments de la description automatique (`titre` en expression, `groupe` disponible)
- E-14-055 : création et propriétés d'un cartouche (`GabaritCartouche` : format, orientation, grille, champs, textes fixes)
- E-14-058 : textes spéciaux (champs `source` du cartouche, `textes_fixes`, page x/N)
- E-14-059 : texte de remplacement = élément + propriété (`ligne.<champ>` dans les expressions)
- E-14-060 : sortes d'éléments (racines et collections déclarées par source, `exports/sources.py`)
- E-14-066 : export de données de fabrication et d'étiquettes (gabarits d'export xlsx/csv du profil)
- E-14-067 : marche à suivre (gabarit du profil → Fichier › Exporter › Listes du profil ou `tableau exporter`)
- E-14-070 : sortie texte (csv, délimiteur, encodage utf-8, utf-8-sig, cp1252)
- E-14-095 : schéma d'étiquetage lié à un type de données (`GabaritExport.type`)
- E-14-099 : séparateur (`joindre(sep, …)` des expressions)
- E-14-103 : élément de calcul (expressions arithmétiques, `expressions.py`)

## Hors cible (—)

- E-14-079 : extensions de fichiers de formulaire propres à EPLAN (`.f..`) ; ici un formulaire YAML avec sa source
- E-14-024 : synchronisation du formulaire avec les données de base à l'ouverture (le projet suit sa version du standard)
- E-14-031 : ligne propre à OpenECraft (sortie de pages vers un autre projet), sans capacité EPLAN distincte de E-14-030
- E-14-073, E-14-074, E-14-075 : actions et classe .NET d'EPLAN (équivalents : `tableau exporter`, `tableau rapport generer`)
- E-14-076, E-14-077, E-14-078 : API .NET des rapports (équivalent : API HTTP des rapports)
