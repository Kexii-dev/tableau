# Projets et pages

## Créer un projet

**Fichier › Nouveau projet…** (<kbd>Ctrl+N</kbd> ; dans un navigateur web, qui garde <kbd>Ctrl+N</kbd> pour une nouvelle fenêtre : <kbd>Alt+N</kbd>) demande :

- le **profil** : le standard et la bibliothèque à suivre ;
- le **code** du projet (lettres, chiffres, `-`, `_`, `.`), par exemple `TC-02` ;
- le **titre**, repris par le cartouche ;
- la **langue du projet** : celle des textes dessinés (par défaut, celle du profil) ;
- les premiers **repères de structure**, par exemple `=A1+S01` (installation `=A1`, lieu de montage `+S01`).

Pour repartir d'un projet existant : **Fichier › Nouveau projet depuis un modèle…**. Le projet choisi est copié en
entier sous un nouveau code (sans ses révisions). Un projet enregistré par **Projet › Créer un projet de base…**
est aussi proposé là, comme un projet de base d'EPLAN.

Pour ouvrir un projet : **Fichier › Ouvrir un projet…** (<kbd>Ctrl+O</kbd>), **Fichier › Projets récents**, ou
l'écran d'accueil (**Fichier › Accueil**).

## Propriétés du projet

**Projet › Propriétés du projet…** montre le code, le profil, la langue, et permet de changer le titre et les
propriétés libres (client, numéro d'affaire, lieu…). Le cartouche et les rapports les lisent.

Les **propriétés définies** par le standard du profil (comme les propriétés définies par l'utilisateur d'EPLAN)
apparaissent sous leur nom affiché, rangées par catégorie, avec le bon champ : oui/non, nombre, date (AAAA-MM-JJ,
ou JJ.MM.AAAA), liste de choix (liste déroulante, ou valeurs proposées quand une autre valeur est admise). Une valeur
hors type ou hors liste est refusée avec la raison. Il en va de même dans les propriétés de la page et, pour les
appareils, dans l'édition en masse (la liste de choix est proposée sous la valeur).

**Projet › Statistiques du projet…** (onglet « Statistik » d'EPLAN) liste chaque type de page, même absent du projet :
nombre de pages, date de la dernière modification (de la page ou d'un objet posé dessus) et pages de rapport figées ;
puis les pages créées, les pages de rapport générées, le total, les espaces de montage (lieux qui ont une page
d'implantation) et le nombre d'appareils. Ligne de commande : `tableau projet statistiques PROFIL PROJET`.

## Renommer ou supprimer un projet

Comme le menu « Organiser » de la gestion de projets d'EPLAN :

- **Projet › Renommer le projet…** (ou clic droit sur un projet de l'écran d'accueil) change son **code** ; il doit
  rester unique dans le profil. Le titre se change dans les propriétés du projet.
- **Projet › Supprimer le projet…** (ou clic droit sur un projet de l'accueil) supprime le projet **définitivement**,
  avec toutes ses pages, ses appareils, ses révisions et ses rapports. La fenêtre dit ce qui va disparaître et
  demande de **retaper le code du projet** : la suppression ne se fait pas par mégarde, et elle ne s'annule pas. Il
  faut le droit « Supprimer un projet » (administrateur par défaut) ; si un autre utilisateur travaille dans le projet
  (il y tient une page), la suppression est refusée en le nommant. Le journal garde la trace de la suppression.

Pour garder une copie avant de supprimer : clic droit › **Exporter le projet XML**.

## Passer au standard actif

Un projet suit la version du standard de son profil qui était active à sa création. Quand une version plus récente est
publiée, le contrôle du projet le signale, et **Projet › Passer au standard actif…** y fait passer le projet (comme la
synchronisation des données de base d'EPLAN). La fenêtre montre d'abord la version actuelle et la nouvelle, et ce qui
bloquerait : un cartouche, un formulaire de page de garde ou de rapport, ou la langue du projet absents de la nouvelle
version. Un schéma de vérification absent n'est qu'un avertissement : celui du standard s'applique alors.

## Repères de structure

Les repères de structure suivent la norme IEC 81346, comme dans EPLAN : `==` fonction supérieure, `=` installation,
`++` lieu d'installation, `+` lieu de montage, `&` documentation, `#` champ libre. Une armoire est un lieu de montage
`+`.

**Projet › Repères de structure…** les liste avec leur description. « + Repère de structure » en ajoute un. Chaque
page et chaque appareil porte sa structure ; un appareil sans structure prend celle de sa page.

Dans cette liste, comme dans la gestion des structures d'EPLAN :

- **↑** et **↓** changent l'**ordre** d'un repère parmi ceux de son aspect ; **Trier** les range par code (`A2` avant
  `A10`). L'arborescence des pages et l'ordre des pages suivent cet ordre.
- **✎** renomme le repère (partout où il sert) ou change sa description.
- L'**usage** de chaque repère est affiché (« Verwendung prüfen » d'EPLAN) : le nombre de pages, d'appareils et
  d'objets qui le citent (`3×`, détail au survol), « inutilisé », ou « inutilisé \* » quand un sous-repère
  (`+S02.T1` sous `+S02`) est utilisé. Toujours à jour, rien n'est stocké ; `tableau structure lister` le donne aussi.
- **✕** supprime un repère **inutilisé** (marqué « inutilisé ») : aucune page, aucun appareil, aucun rôle ni cadre de
  structure ne le cite. **Supprimer les inutilisés** les retire tous, après la liste.

Supprimer ou déplacer un repère s'annule par **Édition › Annuler**.

## Cadre de structure

**Insertion › Cadre de structure** dessine un rectangle en trait mixte qui porte une structure, comme le
« Strukturkasten » d'EPLAN : cliquer deux coins, puis saisir la structure (`=A2+S02`, sans `&`). Un appareil **créé**
dans le cadre (symbole posé, repère proposé ou saisi sans structure) prend cette structure à la place de celle de la
page, pour les aspects donnés. On évite ainsi de saisir la structure appareil par appareil quand une page montre une
partie d'une autre installation ou d'un autre lieu. <kbd>E</kbd> sur le cadre change sa structure (les appareils déjà
créés gardent la leur) ; renommer un repère dans la liste des structures met le cadre à jour.

## Ajouter une page

**Fichier › Nouvelle page…**, le bouton « + Nouvelle page » du panneau Projet, ou le clic droit sur une page de
l'arborescence (« Nouvelle page avant… », « Nouvelle page après… »). La fenêtre demande :

- le **numéro** de la page (le suivant libre est proposé) et son **nom** ;
- sa **structure** : les repères existants sont proposés ;
- son **type** :

| Type | Usage |
|---|---|
| multipolaire | le schéma développé, avec autoconnexion et renvois |
| unifilaire | vue d'ensemble en un trait (départs, protections) |
| vue d'ensemble | vue d'ensemble d'un appareil, d'un automate |
| graphique (dessin libre) | dessin sans valeur électrique |
| implantation | armoire, plaque, rails, à l'échelle (voir [Implantation](10-implantation-3d-fabrication.md)) |
| topologie (plan de situation) | réseau des chemins de câbles entre les armoires, à l'échelle (voir [Topologie](06-bornes-cables-fiches.md#topologie-entre-armoires)) |
| page de garde | la page de titre, d'après un formulaire du profil |

Une page d'implantation demande en plus son **échelle** (1:5 par exemple) et sa **vue** (face, porte, côté gauche,
côté droit). Les pages de rapport ne se créent pas ici : voir [Rapports](09-rapports-et-nomenclatures.md).

![Une page de garde](images/garde.jpg)

## Renommer ou supprimer une page

Clic droit sur la page dans l'arborescence :

- « Renommer… » change son nom (le numéro et la structure restent) ;
- « Propriétés de la page… » ouvre la fenêtre des propriétés (voir ci-dessous) ; une page de rapport, ou une page
  en lecture seule, se montre dans le panneau Propriétés : nom, type, structure, indice de révision ;
- « Supprimer la page… » (aussi **Fichier › Supprimer la page…**) : la page et ce qui y est dessiné. Les appareils
  restent dans le projet ; leurs symboles deviennent « non placés ». La suppression s'annule par <kbd>Ctrl+Z</kbd>.

« Vérifié / validé… » (clic droit dans une zone vide de la page, ou fenêtre **Projet › Révisions…**) : qui a vérifié
et validé la page ouverte, et quand.

## Propriétés de la page

Comme les « Seiteneigenschaften » d'EPLAN, tout se change après la création : **numéro**, **structure** (tous les
repères, `=A1+S01&EFS` ; vide : aucun), **nom**, **type**, **cadre** (cartouche du standard), **formulaire** d'une page
de garde, **échelle** et **vue** d'une page d'implantation, **propriétés libres** (`nom=valeur ; nom=valeur`, une
valeur vide retire la propriété).

- Le nom complet (structure et numéro) reste unique dans le projet : un nom déjà pris est refusé.
- Le **type** ne change que sur une page vide ou qui ne porte que du dessin libre : un symbole posé appartient au type
  de page où il a été posé (bibliothèque multipolaire, unifilaire, implantation…).
- **Les appareils de la page suivent sa structure** (case cochée par défaut) : un appareil qui a la structure de la
  page et dont tous les symboles sont sur cette page change de structure avec elle (`=A1-K1` → `=A2-K1`). Un appareil
  dessiné aussi sur une autre page garde la sienne. Si son repère est déjà pris dans la nouvelle structure, rien
  n'est écrit : le message nomme le repère.
- Les renvois croisés, « page x/N » et l'ordre des pages se recalculent tout seuls ; <kbd>Ctrl+Z</kbd> annule.
- **Dernière modification** (« Bearbeitet am / von » d'EPLAN) : la date et l'auteur du dernier changement de la page
  ou d'un objet posé dessus, tenus à jour seuls. Le cartouche et le texte spécial les lisent (`page.modifie_le`,
  `page.modifie_par`).

## Texte spécial

**Insertion › Texte spécial**, puis un clic sur la page : un texte qui écrit **la valeur à jour d'une propriété** du
projet ou de la page, n'importe où sur la page et pas seulement dans le cartouche, comme le texte spécial d'EPLAN :
numéro de page, « page x/N », nombre de pages, titre ou code du projet, structure, indice et date de révision, visas,
propriétés libres du projet et de la page… La fenêtre liste les propriétés avec leur valeur sur cette page, puis la
hauteur, l'angle et l'alignement du texte. Le texte suit tout seul (une page ajoutée change « page x/N ») ; il ne se
traduit pas et ne se saisit pas : <kbd>E</kbd> ou un double-clic change la propriété affichée. Sans valeur, rien
n'est imprimé ; l'éditeur montre alors la propriété entre chevrons (`‹projet.client›`). En ligne de commande :
`tableau page dessin PROFIL PROJET PAGE special X Y --texte page.page_x_sur_n`.

## Flèches d'une ligne

Une ligne ou une polyligne ouverte du dessin libre peut finir en **flèche**, comme la ligne d'EPLAN : sélectionnez-la,
<kbd>D</kbd> (clic droit › « Trait… ») › **Flèches** : aucune, au début, à la fin, aux deux bouts. La pointe, pleine,
suit l'axe du dernier segment ; elle passe telle quelle au PDF et au DXF. En ligne de commande :
`tableau page dessin PROFIL PROJET PAGE ligne X Y --x2 X --y2 Y --fleches fin`.

## Numéroter les pages

**Projet › Numéroter les pages…**, ou clic droit sur une page ou un niveau de structure de l'arborescence
(« Seiten nummerieren » d'EPLAN) :

- **Pages** : les pages choisies (<kbd>Maj</kbd>+clic dans l'arborescence pour en choisir plusieurs), la structure
  visée, ou tout le projet. Les pages de rapport se numérotent par leur rapport : elles sont laissées de côté.
- **Valeur de départ** et **pas** : 1, 2, 3… ou 10, 20, 30…
- **Garder l'intervalle** : les écarts restent (pages 1, 2, 3, 8 depuis 2 → 2, 3, 4, 9) ; le pas est ignoré.
- **Garder le texte** : `A1` → `A5` ; décoché, le texte devant le numéro tombe (`5`).
- **Sous-pages** (`10a`, `10b`, `10.1` : même numéro principal) : gardées (`3a`, `3b`), numérotées à la suite dans
  leur style (`3a`, `3b`, `3c` ; `3.1`, `3.2`) ou changées en pages principales (`3`, `4`).
- **Par structure** (coché) : chaque structure repart de la valeur de départ ; décoché, la numérotation court sur tout
  le projet.
- **Aperçu du résultat** : la liste avant → après. Un nom qui tomberait sur une autre page est marqué `*` : rien
  n'est écrit tant qu'il en reste un (changer la valeur de départ, le pas ou la sélection). Une page qui changerait
  de nom mais que vous ne pouvez pas écrire (verrouillée par un collègue, hors de vos droits) est marquée `×`, avec
  la raison : l'aperçu ne propose pas d'écrire, son bouton **Retirer les pages bloquées** refait l'aperçu sans elles.
  Une page verrouillée qui garde son nom ne gêne pas. L'aperçu se montre toujours dans ces deux cas, même décoché.

## Copier ou déplacer des pages

Dans l'arborescence, clic droit sur une page (ou sur plusieurs, choisies par <kbd>Maj</kbd>+clic) : **Copier les
pages** (<kbd>Ctrl+C</kbd>) ou **Couper les pages** (<kbd>Ctrl+X</kbd> : elles s'estompent jusqu'au collage). Puis
clic droit sur un niveau de structure ou une page : **Coller les pages…** (<kbd>Ctrl+V</kbd>). La fenêtre « adapter la
structure » demande :

- la **structure d'arrivée** : ses repères remplacent ceux de chaque page (`=A2` : `=A1+S01/3` → `=A2+S01/…`) ;
- le **premier numéro** (vide : les copies vont à la suite de la plus haute page de la structure d'arrivée ; les
  pages déplacées gardent leur numéro s'il est libre), ou les **numéros** page par page (`10, 10a, 11`) ;
- pour une copie, le **mode d'insertion des repères** : renuméroter si le repère est pris (défaut), ne pas modifier,
  numéroter, numéroter avec marque « ? » (comme [Coller](04-symboles-et-appareils.md)).

L'aperçu montre les noms d'arrivée (pour un déplacement, une page verrouillée par un collègue est marquée `×` et peut
être retirée, comme pour la numérotation). **Copier** recrée le contenu des pages : symboles, liaisons, textes, appareils
avec leurs articles. Dans la même structure, un repère déjà pris est renuméroté (`-K1` → `-K2`) ; dans une autre
structure, il reste (`=A2-K1`). Un appareil dessiné sur plusieurs pages copiées n'est créé qu'une fois.
**Déplacer** (couper, coller) change la structure et le numéro des pages ; leurs appareils suivent, comme dans les
propriétés de la page. Une copie ou un déplacement s'annule d'un seul <kbd>Ctrl+Z</kbd>.

**D'un projet à l'autre** : copiez les pages, ouvrez un autre projet du même profil (même bibliothèque d'articles et
de symboles), puis **Coller les pages…** : la même fenêtre les copie dans ce projet, avec leurs appareils ; le projet
d'origine n'est pas modifié. Des pages coupées ne se collent que dans leur projet. En ligne de commande :
`tableau page copier PROFIL PROJET_CIBLE PAGE… --depuis PROJET_SOURCE`.

En ligne de commande : `tableau page modifier`, `page numeroter`, `page copier`, `page deplacer` (voir
[Ligne de commande](17-ligne-de-commande.md)).

## Importer

- **Fichier › Importer › Projet XML…** crée un projet depuis un fichier d'échange de tableau.
- **Fichier › Importer › Fusionner un projet XML…** ajoute dans le projet ouvert ce qu'un fichier d'échange apporte
  (par exemple un lot dessiné par un sous-traitant).
- **Fichier › Importer › DXF dans la page…** pose un dessin DXF (une façade, un plan) en dessin libre sur la page.
