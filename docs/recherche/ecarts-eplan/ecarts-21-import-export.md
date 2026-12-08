# Écarts EPLAN : import, export, impression (21-import-export)

D'après la référence EPLAN d'OpenECraft, fork Wildness7471, branche docs/eplan-reference, MIT/Apache-2.0 ; sources eplan.help 2027. Vérifié dans tableau le 2026-12-08 par lecture du code et de la doc (aucun test lancé). Lot V5-4 : E-21-050 complétée (pages de rapport dans la langue de sortie), reste ◐ (langues superposées, reportée). Lot V6-4 : E-21-042 passée à ✅ (mode de couleur du PDF) ; E-21-038 à ◐.

Remarque de fond : l'impression passe par le PDF (ouvert dans le navigateur ou une visionneuse) ; le dialogue d'impression Windows d'EPLAN est hors cible. Les formats d'échange de tableau sont décrits dans `docs/guide/13-exports.md` et `docs/architecture/inventaire-eplan.md` § 9.

## Comptes

| ✅ | ◐ | ❌ | — | ? | Total |
|---|---|---|---|---|---|
| 18 | 30 | 38 | 26 | 0 | 112 |

| Prio A | Prio B | Prio C |
|---|---|---|
| 0 | 4 | 64 |

## Écarts (◐, ❌, ?)

| ID | Capacité EPLAN (courte) | tableau | État | Prio | Où / ce qui manque |
|---|---|---|---|---|---|
| E-21-001 | Édition externe (aller-retour Excel des données du projet) | non | ❌ | B | l'édition en masse se fait dans l'outil (`tableau appareil modifier`, `bornier modifier`) ; aucun import de tableur des fonctions, liaisons ou pages ; **reportée (lot B13)** : un aller-retour sûr demande un format par type d'objet (colonnes, identifiant stable de chaque ligne), la détection des conflits et une écriture annulable ; plus d'une demi-journée, et le choix des objets et colonnes à ouvrir est une décision métier |
| E-21-068 | Projet en XML (EPJ, PXF) | XML propre | ◐ | B | `tableau projet exporter-xml / importer-xml / fusionner-xml` (`docs/architecture/format-xml-projet.md`) ; pas de lecture ni d'écriture des formats EPLAN EPJ/PXF ; **reportée (lot B13)** : EPJ est une base propriétaire, PXF un format sans description publique ; il faut des fichiers réels d'EPLAN pour l'établir (piste : OpenECraft, `tableau-openecraft`) ; plusieurs jours |
| E-21-050 | Langues de sortie du PDF | une langue de sortie | ◐ | B | lot B13 : « Langue de sortie » de la fenêtre d'export PDF, `tableau pdf --langue de`, `GET /projets/{id}/pdf?langue=de` (l'une des langues du projet ; fichier `P1-de.pdf`) : textes multilingues, cartouche et signets dans cette langue (`LANGUE_SORTIE`, `Projet.langue_sortie`) ; lot V5-4 : pages de rapport recalculées dans la langue de sortie sans être écrites (`exports/pdf._rapports_dans_la_langue`, `SchemaCalcule.rapports_sortie` ; noms des pages de rapport dans chaque langue du projet ; un rapport figé ou dont le nombre de pages a changé garde son contenu) ; reste : une liste ordonnée de plusieurs langues de sortie superposées dans un même PDF (**reportée** avec E-22-014, langues d'affichage multiples) |
| E-21-101 | Excel et texte pour les tableaux | sortie ✅ | ◐ | B | gabarits d'export xlsx/csv ; en entrée seulement mnémoniques automate et dictionnaire (csv) ; **reportée (lot B13)** : même chantier que E-21-001 (import de tableur générique, colonnes et identifiants à définir) |
| E-21-002 | Schéma par type d'objet | non | ❌ | C | suit E-21-001 |
| E-21-003 | Réglages du schéma : type de fichier, cible, modèle | non | ❌ | C | suit E-21-001 |
| E-21-004 | Éléments de format du schéma | non | ❌ | C | suit E-21-001 |
| E-21-005 | Dialogue d'export : langue, type de sortie | non | ❌ | C | suit E-21-001 |
| E-21-006 | Éditer dans l'application externe et recharger | non | ❌ | C | suit E-21-001 |
| E-21-007 | Règles du contenu exporté | non | ❌ | C | suit E-21-001 |
| E-21-008 | Colonnes d'information seule | non | ❌ | C | suit E-21-001 |
| E-21-009 | Modèle Excel à repères | non | ❌ | C | les gabarits d'export écrivent un xlsx de zéro |
| E-21-010 | Options de l'export Excel | en-têtes, gras, formats | ◐ | C | `TableauExport.entete`, `ColonneExport.format` ; pas de recalcul de formules |
| E-21-011 | Import des données éditées | non | ❌ | C | suit E-21-001 |
| E-21-012 | Nouveaux objets par nouvelles lignes | non | ❌ | C | suit E-21-001 |
| E-21-013 | Import de données d'articles éditées | import de catalogue | ◐ | C | `tableau biblio importer` (BMEcat, EDZ), pas d'un tableur |
| E-21-106 | Variables de chemin dans les champs de fichier | non | ❌ | C | `GabaritExport.nom_fichier` a des champs ; pas de variables de chemin dans les dialogues |
| E-21-107 | Portée de l'export d'articles | non | ❌ | C | voir E-13-064 |
| E-21-017 | Sous-dossiers d'export | non | ❌ | C | une page → un .dxf, plusieurs → un zip à plat |
| E-21-018 | Filtre de pages de l'export | pages ou structure | ◐ | C | `--page`, `--structure` ; pas de schéma de filtre enregistré |
| E-21-019 | Version DXF/DWG, fichiers de types de ligne et de styles de tracé | DXF R2000 | ◐ | C | version fixe (`exports/dxf.py`), pas de DWG (format fermé, restes § c) |
| E-21-020 | Images à l'export DXF | pas d'image sur les pages | ❌ | C | aucun objet image dans `TYPES_OBJET_GRAPHIQUE` (`db/schemas.py`) |
| E-21-022 | Correspondance des attributs de blocs | non | ❌ | C | — |
| E-21-023 | Correspondance des calques | calques fixes | ◐ | C | `CALQUES` de `exports/dxf.py` ; filtre de calques à l'import ; pas de table réglable |
| E-21-024 | Correspondance des couleurs | non | ❌ | C | — |
| E-21-025 | Correspondance des polices | non | ❌ | C | — |
| E-21-026 | Correspondance des types de ligne | types exportés | ◐ | C | pas de table réglable |
| E-21-027 | Schémas de l'interface DXF/DWG | non | ❌ | C | réglages en options de commande |
| E-21-028 | Import en pages graphiques (un fichier → une page) | import dans une page existante | ◐ | C | `tableau page importer-dxf` sur une page ; pas de création de pages par fichier ni d'import de plusieurs fichiers |
| E-21-029 | Affectation des pages à l'import | non | ❌ | C | suit E-21-028 |
| E-21-030 | Ordre et numéros des pages importées | non | ❌ | C | suit E-21-028 |
| E-21-032 | Adapter l'échelle de la page | échelle de l'import | ◐ | C | `--echelle` ; la page ne s'adapte pas au dessin |
| E-21-108 | Glisser-déposer des dessins | non | ❌ | C | le dépôt sur la page (`deposerSurPage`, `editeur.js`) ne prend que les fonctions du navigateur |
| E-21-035 | Pages en fichiers image | SVG par page | ◐ | C | `GET /pages/{id}.svg` ; pas de BMP, GIF, JPG, PNG, TIFF |
| E-21-036 | Noms et dossiers de l'export image | non | ❌ | C | — |
| E-21-037 | Schéma d'export image | non | ❌ | C | — |
| E-21-038 | Noir et blanc, blancs inversés | Page SVG en noir et blanc ou en gris (`GET /pages/{id}.svg?couleur=noir_blanc`) | ◐ | C | pas d'inversion des blancs ; pas de format image en pixels (E-21-035) |
| E-21-041 | Noms de fichiers, dossiers et filtre du PDF | structure ou pages | ◐ | C | `--structure`, `--page`, `--sortie` |
| E-21-042 | Mode couleur du PDF (couleur, noir et blanc, gris) | Réglage **Sortie** de l'export PDF : en couleur, noir et blanc (tout en noir sur blanc, fonds très clairs blancs, translucides retirés), niveaux de gris (luminance) ; images gardées en couleur, comme EPLAN | ✅ | C | `exports/couleurs.py`, `exporter_pdf(couleur=…)`, `?couleur=`, `tableau pdf --couleur` (lot V6-4) ; pas de liste de numéros de couleur imprimés en noir (EPLAN 8, 255…) : tableau n'a pas de table de couleurs numérotées |
| E-21-043 | Taille de sortie et formats de papier | taille d'origine | ❌ | C | pas de mise à l'échelle vers un format |
| E-21-044 | Marges d'impression dans le PDF | non | ❌ | C | — |
| E-21-047 | Lecture seule et PDF/A | PDF/A ✅ | ◐ | C | PDF/A-2b (`exports/pdfa.py`) ; pas de PDF protégé en écriture |
| E-21-049 | Textes du fichier PDF (noms de types de page) | noms fixes | ◐ | C | noms des types de page dans la langue du projet (`exports/pdf.py`), non modifiables |
| E-21-051 | Pages d'appareil | non | ❌ | C | inventaire § 9 : « pages d'appareil … non faites » |
| E-21-052 | Propriétés des pages d'appareil | non | ❌ | C | suit E-21-051 |
| E-21-053 | Modèles 3D et vues de modèle dans le PDF | non | ❌ | C | la 3D s'exporte en glTF et STEP |
| E-21-069 | Archive de sauvegarde du projet | XML | ◐ | C | export XML (révisions en option) ; pas d'archive avec dialogue de contenu |
| E-21-071 | Fichier de configuration des calques | non | ❌ | C | — |
| E-21-072 | Échange de bibliothèque de symboles | symboles SVG du profil | ◐ | C | pas d'import de bibliothèque EPLAN (.esl) |
| E-21-073 | Macro de fenêtre depuis un DXF/DWG | en deux temps | ❌ | C | import DXF dans une page puis `tableau macro creer` ; pas d'import direct |
| E-21-074 | Favoris, étiquettes, arrangements de propriétés | non | ❌ | C | — |
| E-21-076 | Fichiers de configuration automate | AutomationML | ◐ | C | `tableau automate aml / importer-aml` ; autres formats de logiciels automate absents |
| E-21-077 | AutomationML AR APC | CAEX 3.0 et 2.15 | ◐ | C | conformité au profil AR APC non vérifiée |
| E-21-078 | Listes d'affectation | import csv de mnémoniques | ◐ | C | `tableau automate mnemoniques` ; export par la liste des E/S ; pas de dialogue de synchronisation |
| E-21-079 | XML des articles | lecture | ◐ | C | lu dans l'EDZ, jamais écrit |
| E-21-082 | ECLASS | classe seulement | ◐ | C | classe ECLASS → catégorie ; pas d'import ECLASS complet |
| E-21-083 | Fichier d'export de nomenclature | export ✅ | ◐ | C | import retiré |
| E-21-085 | Modèles de rapports (fichiers de formulaire) | formulaires YAML | ◐ | C | échangés avec le profil, pas en fichiers séparés |
| E-21-087 | JT | non | ❌ | C | — |
| E-21-088 | VRML | non | ❌ | C | glTF (`exports/gltf.py`) à la place |
| E-21-089 | IFC | non | ❌ | C | — |
| E-21-090 | Export et import d'espace de montage | non | ❌ | C | — |
| E-21-091 | Import d'appareils et de connexions de routage (Pro Panel) | non | ❌ | C | — |
| E-21-092 | Données NC, DXF cuivre, fichiers de perçage | usinages ✅ | ◐ | C | DXF, CSV, G-code des usinages (`exports/usinage.py`, `machines.py`) ; cuivre hors périmètre ; pas d'import de gabarits depuis DXF/NC |
| E-21-093 | Formats de machines (Steinhauer, Perforex, Komax…) | gabarit NC réglable | ◐ | C | Perforex et Steinhauer : formats fermés (restes § c) ; pas de format Komax |
| E-21-096 | Commentaires PDF | non | ❌ | C | — |
| E-21-097 | Dictionnaire et liste des mots manquants | csv | ◐ | C | `tableau dictionnaire exporter / importer` ; pas de .etd ni de texte tabulé Unicode |
| E-21-098 | DXF et DWG | DXF ✅ | ◐ | C | DWG absent (format fermé) |
| E-21-099 | Fichiers image | SVG | ◐ | C | voir E-21-035 |

## Présent (✅)

- E-21-015 : DXF pour le graphisme seul (même limite qu'EPLAN : la logique ne passe pas)
- E-21-016 : portée de l'export DXF (une page, plusieurs, toutes → zip ; `tableau page dxf`)
- E-21-021 : blocs à l'export (symboles en BLOCK/INSERT, `exports/dxf.py`)
- E-21-031 : échelle et placement de l'import (unités du fichier, `--echelle`, `--x`, `--y`)
- E-21-033 : insérer un dessin dans une page (`tableau page importer-dxf`, bouton « Importer DXF… »)
- E-21-034 : blocs et attributs à l'import (blocs éclatés en dessin libre)
- E-21-039 : PDF du projet en un fichier, avec logique et liens (`exports/pdf.py`)
- E-21-040 : dialogue d'export PDF (fenêtre de l'éditeur, réglages retenus)
- E-21-045 : sauts (renvois, image des contacts, sommaire cliquables)
- E-21-046 : zoom au saut (`--zoom`, `/FitR`)
- E-21-048 : documents liés copiés, tri de l'arbre des pages (`--documents`, `--signets`)
- E-21-070 : export et import des réglages (profil en fichiers versionnés)
- E-21-080 : EDZ (`tableau biblio importer`)
- E-21-081 : BMEcat (`tableau biblio importer`)
- E-21-084 : données de fabrication et étiquetage (gabarits d'export du profil)
- E-21-086 : STEP (export de l'armoire `exports/step.py`, modèles STEP de fabricant `bibliotheque/step.py`)
- E-21-100 : PDF et PDF/A (`--pdfa`, PDF/A-2b validé veraPDF d'après l'inventaire § 9)

## Hors cible (—)

- E-21-054 : calques et mots de passe PDF (les pages lues n'en disent rien)
- E-21-055 à E-21-061, E-21-109 : impression Windows (imprimantes, copies, assemblage, marges) ; tableau imprime par le PDF
- E-21-014, E-21-062 à E-21-067, E-21-110 à E-21-112 : actions et services .NET d'EPLAN (équivalents : commandes `tableau` et API HTTP)
- E-21-075, E-21-102 : Harness proD, Cable proD (autres produits)
- E-21-094 : tubes et flexibles (hors périmètre de l'armoire, restes § d)
- E-21-095 : préplanification (module EPLAN Preplanning, hors Electric P8)
- E-21-103 : Engineering Configuration (autre produit)
- E-21-104, E-21-105 : eBuild et services cloud
