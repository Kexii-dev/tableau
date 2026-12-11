# Ligne de commande

Tout ce que fait l'éditeur se fait aussi par la commande `tableau` : pour préparer une base, automatiser une tâche
répétitive, ou travailler sans navigateur. Chaque commande a son aide :

```
uv run tableau --help
uv run tableau projet --help
uv run tableau projet creer --help
```

## Options communes

| Option | Rôle |
|---|---|
| `--db URL` | la base (sinon la variable `TABLEAU_DB_URL`) |
| `--acteur NOM` | obligatoire pour toute commande qui écrit : le nom écrit dans le journal ; dès que la gestion des droits est active, un utilisateur déclaré dont on suit les droits |
| `--langue fr`, `de`, `en` | la langue des messages et de l'aide |

Elles se placent **avant** la commande : `tableau --acteur moi projet creer …`.

Un repère qui commence par `-` se place après `--`, pour ne pas être lu comme une option :

```
uv run tableau --acteur moi symbole placer demo DEMO 1 100 60 --variante B -- -K1
```

## Les commandes

Chaque ligne donne un groupe et ses sous-commandes (`tableau projet creer`, `tableau projet lister`…). Le détail de
chaque option est dans `--help`.

### Base, profil et bibliothèque

| Commande | Pour |
|---|---|
| `db migrer` | créer ou mettre à jour les tables |
| `profil verifier`, `charger` | contrôler un profil sur disque ; le charger en base (standard et bibliothèque) |
| `biblio verifier`, `charger` | contrôler la bibliothèque seule ; la recharger (profil déjà chargé) |
| `biblio chercher` | chercher un article (référence, identifiant, référence fournisseur) |
| `biblio importer` | convertir un catalogue fabricant BMEcat ou EDZ en fichier d'articles du profil ; l'EDZ (zip ou 7-Zip, celui d'EPLAN Data Portal) peut rester dans le zip téléchargé de CADENAS PARTcommunity, dont le modèle STEP est signalé, à mailler avec `biblio step` |
| `biblio step` | mailler le modèle 3D STEP d'un fabricant (demande l'extra `step`) |
| `biblio articles` | gestion des articles : tous les articles du profil, masqués compris, avec leur fichier et leur origine (`--filtre atelier\|fichier\|surcharge\|masque\|abandonne`, `--propriete "In>=10;fabricant=acme"`) |
| `biblio supprimer`, `masquer`, `afficher`, `original` | supprimer un article de l'atelier ou masquer un article d'un autre fichier (`--confirmer` s'il est employé par un projet) ; l'afficher à nouveau ; retirer sa surcharge |
| `repere verifier`, `convertir` | vérifier des repères selon le standard ; convertir d'anciens repères |
| `regles lister`, `schema` | le catalogue des règles de contrôle ; le schéma de vérification d'un profil |
| `dictionnaire lister`, `exporter`, `tester`, `importer` | le dictionnaire de traduction (voir [Traduction](12-traduction.md)) |

### Projets

| Commande | Pour |
|---|---|
| `projet creer`, `lister`, `montrer`, `modifier` | créer un projet, les lister, voir son contenu, ses propriétés |
| `projet renommer`, `supprimer` | changer le code du projet ; le supprimer définitivement (`--confirmer CODE`) |
| `projet standard` | passer le projet à la version active du standard (`--simuler` : aperçu) |
| `projet base lister`, `nouveau`, `enregistrer` | les projets de base du profil : en partir, en écrire un |
| `projet controler`, `schema-controle` | contrôler le projet ; voir ou changer son schéma de vérification |
| `message lister`, `traiter`, `rouvrir`, `nettoyer` | les messages du contrôle : marquer traité, rouvrir, effacer les marquages sans objet |
| `projet exporter-xml`, `importer-xml`, `fusionner-xml` | l'échange XML (voir [Exporter](13-exports.md)) |
| `projet traduire` | remplir les langues manquantes depuis le dictionnaire |
| `projet retirer-traduction` | retirer les traductions d'une ou plusieurs langues (`--langue`, répétable ; pas la langue du projet ; annulable) |
| `projet statistiques` | pages par type (dernière modification, rapports figés) et totaux |
| `structure ajouter` | ajouter un repère de structure |
| `structure lister`, `modifier`, `supprimer` | repères dans leur ordre ; renommer, décrire ; supprimer un inutilisé (`--inutilises` : tous) |
| `structure deplacer`, `trier` | ordre des repères d'un aspect (l'ordre des pages suit) |

### Schéma

| Commande | Pour |
|---|---|
| `page ajouter`, `lister` | créer une page (multipolaire, implantation, garde…), les lister |
| `page dessin` | poser un dessin libre (texte, note, cadre, ligne, rectangle, cercle, ellipse, polyligne) |
| `page verification` | vérifié / validé de la page |
| `page modifier`, `numeroter`, `copier`, `deplacer` | propriétés de page (numéro, structure, type, cadre…) ; numéroter les pages avec aperçu (`--simuler`) ; copier des pages avec leur contenu ; déplacer des pages (structure, numéros) |
| `page dxf`, `importer-dxf` | exporter des pages en DXF ; poser un DXF sur une page |
| `appareil ajouter`, `article`, `modifier`, `supprimer` | les appareils ; `modifier` fait l'édition en masse (tout ou rien) |
| `appareil numeroter` | numéroter les repères selon le standard |
| `appareil importer` | importer des appareils d'un tableur (CSV, XLSX) avec un schéma d'affectation des champs |
| `appareil externe`, `representations`, `vue-ensemble` | représentation externe, renvois de paire, vue d'ensemble |
| `appareil representation`, `fonction`, `echanger`, `selection` | représentation normale, externe ou graphique, fonction non placée, échanger deux repères, sélection d'appareils |
| `appareil nouveau-repere` | trouver un nouveau repère (prochain compteur libre de sa lettre) |
| `symbole placer`, `variante`, `variantes`, `remplacer` | poser un symbole, changer sa variante (A à H), le remplacer |
| `symbole reprendre`, `representation`, `renvois` | reprise du repère voisin, type de représentation, affichage des renvois |
| `boite-noire poser`, `point`, `symbole`, `representation`, `supprimer` | les boîtes noires et leurs points de connexion |
| `liaisons numeroter`, `lister`, `modifier`, `interruptions`, `dessiner`, `definir`, `noeud`, `interruption`, `couper`, `echanger`, `garder-fil` | numéros (aperçu, pages choisies), navigateurs des connexions et des interruptions, lignes de liaison, points de définition, ordre au nœud, renvois d'interruption (chaîne, étoile), points de coupure, échanger source et cible, garder un fil entre deux bornes d'un même bornier |
| `potentiel lister`, `modifier` | les potentiels |
| `macro lister`, `inserer`, `inserees`, `actualiser`, `changer` | insérer une macro et suivre ses insertions, en échanger la variante ou le jeu de valeurs (voir [Macros](07-macros.md)) |
| `macro rattacher`, `oublier` | lier un contenu à sa macro, ou l'en détacher |
| `macro creer`, `bord`, `bord-objets`, `bords`, `generer` | créer une macro depuis une page ou depuis ses bords de macro |

### Bornes, câbles, fiches, automates

| Commande | Pour |
|---|---|
| `bornier bornes`, `montrer`, `numeroter`, `deplacer` | ajouter des bornes, voir le bornier, renuméroter, réordonner |
| `bornier trier`, `decaler` | trier les bornes (numérique, alphanumérique, selon la page), décaler les désignations d'un écart |
| `bornier controler` | contrôler le bornier : les messages du bornier et de ses bornes |
| `bornier pont`, `reserve`, `principale` | ponts, bornes de réserve, borne principale |
| `bornier article`, `modifier` | édition en masse des bornes |
| `bornier permuter`, `accessoire`, `retirer-accessoire`, `commuter`, `type-potentiel` | permuter intérieur / extérieur, accessoires alignables, pont commutable, type de potentiel d'un étage |
| `cable ajouter`, `regler`, `montrer` | créer un câble, ses réglages, ses conducteurs |
| `cable generer`, `supprimer-automatiques` | générer les câbles automatiquement (« Kabel automatisch erzeugen »), retirer les câbles générés |
| `topologie point`, `cible`, `chemin`, `modifier`, `supprimer`, `router` | réseau de topologie entre armoires : points et chemins de routage, cibles, commande Router (`--etat` : sans écrire) |
| `implantation jeu-barres`, `implantation adaptateur`, `implantation poles` | jeu de barres (pôles, entraxe, supports, courant), adaptateur d'un appareil posé sur les barres, pôles qu'il prend (`L1`, `L2-L3`, `L1+N` ; aussi `placer --poles`) |
| `barre-phase creer`, `lister`, `modifier`, `supprimer` | liaisons par barre de phase (peigne) : connexions portées par une barre |
| `cable poser`, `blindage` | tracer la définition de câble et le blindage sur la page |
| `cable affecter`, `echanger`, `changer-article`, `article` | affecter les conducteurs, les échanger, changer l'article, article confectionné |
| `fiche ajouter`, `broches`, `montrer`, `apparier`, `enficher` | les fiches et leurs broches |
| `fiche trier`, `deplacer` | trier les broches, déplacer une broche |
| `automate ajouter`, `regler`, `changer-article` | les cartes d'automate |
| `automate station`, `stations`, `relier`, `delier`, `bus` | CPU, stations et topologie de bus |
| `automate points`, `point`, `adresser`, `montrer`, `vue-ensemble` | points, adresses, liste des entrées-sorties |
| `automate aml`, `importer-aml`, `mnemoniques` | échange AutomationML ; table de mnémoniques en CSV, ou liste d'affectation SDF, SEQ, ASC |
| `automate liste-affectation`, `mnemoniques-auto`, `deplacer` | liste d'affectation pour le logiciel d'automate ; mnémoniques par suivi des cibles ; déplacer des entrées-sorties |

### Implantation et fabrication

| Commande | Pour |
|---|---|
| `implantation regler`, `montrer` | échelle de la page ; navigateur d'implantation |
| `implantation objet`, `decoupe` | armoire, plaque, rail, goulotte, porte, découpe, chemin, zone interdite |
| `implantation chemin`, `passage`, `plage`, `trace` | réglages du routage : chemins, passages, plages, tracés imposés |
| `implantation placer`, `tourner`, `deplacer`, `retirer` | placer un appareil (ou un bornier) et le manipuler |
| `implantation degagements` | dégagements de montage propres à un appareil placé |
| `implantation serrer`, `dimensions` | aligner sans écart sur un rail ; mettre à jour les dimensions des placements |
| `implantation zone` | portée d'une zone interdite : perçage, placement (zone verrouillée) ou les deux |
| `implantation legende` | légende d'armoire d'une plaque : numéros de position, légende de fenêtre ou de page |
| `implantation poids` | poids total de chaque armoire (articles placés, armoire, plaque, profilés au prorata de leur longueur) |
| `implantation thermique` | conception thermique : puissance dissipée, échauffement et refroidissement de chaque armoire |
| `implantation accessoires`, `accessoire` | accessoires de rail proposés ; butée, plaque d'extrémité, séparateur |
| `implantation router` | router les fils dans les goulottes : longueurs, chemins |
| `implantation usinages` | plan de perçage, DXF, CSV, fichiers machine, gabarit PDF 1:1 |
| `implantation fils-machine` | fichier des fils routés pour une machine de confection |
| `implantation exporter-3d` | modèle 3D : glTF, STEP ou scène JSON |

### Sorties

| Commande | Pour |
|---|---|
| `nomenclature` | la nomenclature calculée |
| `fourniture ajouter`, `lister`, `modifier`, `supprimer` | articles du projet sans appareil (voir [Fournitures](09-rapports-et-nomenclatures.md#fournitures)) |
| `positions` | numéroter les positions de la nomenclature (voir [Numéroter les positions](09-rapports-et-nomenclatures.md#numeroter-les-positions)) |
| `rapport ajouter`, `lister`, `generer`, `lignes`, `supprimer`, `figer`, `decouper` | les rapports en pages (voir [Rapports](09-rapports-et-nomenclatures.md)) |
| `rapport modele ajouter`, `depuis`, `lister`, `supprimer`, `exporter`, `importer`, `generer` | les modèles de rapports du projet (voir [Modèles de rapports](09-rapports-et-nomenclatures.md#modeles-de-rapports)) |
| `rapport integrer`, `integres`, `retirer-integre` | les rapports intégrés dans une page (voir [Rapport intégré](09-rapports-et-nomenclatures.md#rapport-integre-dans-une-page)) |
| `exporter` | une liste d'après un gabarit d'export du profil |
| `pdf` | le PDF du projet |

### Révisions, annulation, travail à plusieurs

| Commande | Pour |
|---|---|
| `revision creer`, `figer`, `viser`, `montrer` | ouvrir, figer et viser une révision ; les lister |
| `revision verifier`, `valider` | vérifié par et validé par, sur une révision figée ou une page |
| `revision pages`, `nuages`, `comparer` | révisions de page, nuages, comparaison de deux révisions ou de deux projets |
| `revision decrire` | description et motif de la modification d'une page révisée |
| `commentaire ajouter`, `lister`, `modifier`, `repondre`, `supprimer`, `importer` | commentaires de relecture ; `importer` reprend les annotations d'un PDF relu |
| `annuler`, `retablir`, `historique` | la pile d'annulation (voir [Annuler et rétablir](16-annuler.md)) |
| `rechercher`, `remplacer` | chercher un texte dans le projet, le remplacer en une seule opération annulable (voir [Rechercher et remplacer dans le projet](02-ecran.md#rechercher-et-remplacer-dans-le-projet)) |
| `verrou lister`, `prendre`, `liberer`, `nettoyer` | les verrous ; `prendre --forcer` reprend celui d'un autre, `nettoyer` efface les expirés |

### Utilisateurs et serveur

| Commande | Pour |
|---|---|
| `utilisateur ajouter`, `lister`, `montrer`, `modifier` | déclarer, voir, renommer ou désactiver un utilisateur |
| `utilisateur affecter`, `role`, `mot-de-passe` | donner ou retirer un rôle ; le mot de passe de connexion |
| `utilisateur delier-oidc` | défaire le lien avec le compte du fournisseur d'identité (OIDC) : changement de realm, compte recréé |
| `role initialiser`, `lister`, `creer`, `modifier`, `supprimer` | les rôles (voir [Droits](15-droits.md)) |
| `droit lister` | le catalogue des droits |
| `session lister`, `revoquer` | les sessions de connexion à l'éditeur ; en fermer une, celles d'un utilisateur, ou les expirées |
| `api` | lancer le serveur de l'éditeur |

## Exemples

```
uv run tableau --acteur moi projet creer demo P1 "Projet un" --propriete client="Client exemple"
uv run tableau --acteur moi structure ajouter demo P1 =A1 --description "Commande"
uv run tableau --acteur moi page ajouter demo P1 1 --structure =A1+S01 --nom "Alimentation"
uv run tableau --acteur moi appareil ajouter demo P1 --structure =A1+S01 --article volta:RL-24-1W
uv run tableau --acteur moi appareil numeroter demo P1 --simuler
uv run tableau --acteur moi liaisons numeroter demo P1
uv run tableau projet controler demo P1
uv run tableau pdf demo P1 --sortie P1.pdf
```

`--simuler` montre ce qui changerait sans rien écrire : à essayer d'abord pour une numérotation ou un import.
