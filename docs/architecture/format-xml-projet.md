# Format d'échange XML du projet (version 1)

Le projet entier dans un fichier XML, comme l'export et l'import de projet d'EPLAN : pour le transmettre, l'archiver hors base ou le recréer sous un autre code, dans le même profil ou dans un autre. Écriture : [`exports/xml_projet.py`](../../src/tableau/exports/xml_projet.py) ; lecture et import : [`db/depot_xml.py`](../../src/tableau/db/depot_xml.py).

```bash
tableau projet exporter-xml PROFIL PROJET [--sortie F|DOSSIER] [--revisions]
tableau --acteur moi projet importer-xml PROFIL NOUVEAU_CODE FICHIER.xml [--titre T] [--simuler]
tableau --acteur moi projet fusionner-xml PROFIL PROJET FICHIER.xml [--pages-existantes refuser|ajouter|ecraser] [--simuler]
```

API : `GET /projets/{id}/projet.xml?revisions=true`, `POST /profils/{code}/projets.xml?code_projet=NOUVEAU` (corps : le fichier, `application/xml` ; `?titre=`, `?simuler=true`), fusion `POST /projets/{id}/projet.xml?pages_existantes=refuser|ajouter|ecraser` (`?simuler=true`) ; éditeur : bouton « Fusionner XML… ».

## Principes

- **UTF-8, sans espace de noms, sans DOCTYPE.** À la lecture, une déclaration DOCTYPE ou d'entité est refusée (ni entité externe, ni expansion d'entités), comme pour l'import AutomationML ; taille bornée (200 Mo).
- **Version** : attribut `format` de la racine. Un fichier d'une version supérieure à celle du programme est refusé ; une version future ajoutera des éléments ou attributs facultatifs sans changer le sens des existants (sinon elle incrémente `format`). Limite : l'import refuse tout élément inconnu dans une `<page>` ; un élément de page ajouté ne sera donc lu que par un programme qui le connaît.
- **Références internes par identifiant du fichier**, jamais par UUID de la base : `A3` (appareil), `A3.F2` (fonction), `A3.F2.P1` (point de connexion), `P4` (page), `P4.7` (objet posé sur la page), `P4.7.2` (point de connexion d'appareil d'une boîte noire), `R1` (rapport). Ces identifiants n'ont de sens que dans le fichier.
- **Bibliothèque par clé** : article par `fabricant:référence` (`acme:TB-2.5-GR`), définition de fonction et symbole par code. La bibliothèque elle-même n'est pas dans le fichier : elle vit dans le profil.
- **Ordre stable** : appareils par repère, fonctions par rang, pages dans l'ordre du projet, objets d'une page dans l'ordre où elle les tient ; pas d'horodatage d'export. Deux exports du même projet sont identiques, et un projet importé puis réexporté redonne le même fichier (au code près) : le fichier se compare et se versionne.
- **Valeurs** : un attribut absent vaut « vide » (`None`) ; booléens `true`/`false` ; nombres sans perte (`2.5`, `0.1`, `5`) ; dates ISO 8601. Les dictionnaires libres (propriétés, textes multilingues) sont des éléments ; une valeur qui n'est pas un texte porte `type="json"`. Les contenus structurés (page de rapport générée, liens d'une macro insérée, instantané de révision) sont du JSON canonique (clés triées) dans un élément.

## Arborescence

```xml
<projet-tableau format="1" profil="demo" version-standard="1" empreinte-standard="…">
  <projet code="DEMO" titre="…" langue="fr" schema-controle="etude" nuages-revision="true" traduction-saisie="true">
    <proprietes><propriete nom="client">Exemple SA</propriete></proprietes>
    <notes>…</notes>
    <positions>{"depart": 1, "identiques": true, "numeros": {…}, "pas": 1, "reprise": "aucune"}</positions>  <!-- numéros de position enregistrés (JSON), absents s'ils sont calculés -->
  </projet>
  <structures>
    <structure aspect="=" code="A1" ordre="0"><description><texte langue="fr">…</texte></description></structure>
  </structures>
  <appareils>
    <appareil id="A1" identifiant="-K1" structure="=A1+S01" repere-manuel="true">
      <libelle><texte langue="fr">Relais</texte></libelle>
      <proprietes>…</proprietes>
      <notes>…</notes>
      <fonction id="A1.F1" nom="bobine" designation="…" definition="bobine-relais" principale="true" ordre="0"
                gabarit="volta:RL-24-1W#0" adresse="%I0.0" mnemonique="…" station="…" chassis="…" emplacement="…"
                bus="…" adresse-station="…">
        <libelle>…</libelle> <proprietes>…</proprietes>
        <article cle="volta:RL-24-1W" quantite="1" ordre="0"/>
        <point id="A1.F1.P1" marquage="A1" point-logique="a1" nature="…" ordre="0" gabarit="0"/>
        <affectation de="A5.F1.P2" vers="A9.F3.P1" texte="-X1:5 → -B1:1" automatique="true"/>
      </fonction>
      <pont a="A1.F2" b="A1.F3" type="enfichable" article="acme:PONT-2" quantite="1"><proprietes/></pont>
      <liaison-bus a="A4.F9" b="A6.F4" cable="A12"><proprietes/></liaison-bus>  <!-- liaison de bus du port A de cet appareil -->
    </appareil>
  </appareils>
  <modeles-rapports>    <!-- modèles de rapports du projet (facultatif) ; même élément que le fichier de modèles seul -->
    <modele nom="Borniers" formulaire="plan-bornier" numero="300" filtre="+S01" structure="=A1&amp;RAP" decoupage="lieu"/>
  </modeles-rapports>
  <rapports>
    <!-- decoupage (facultatif) : installation, lieu, installation_lieu ; modele (facultatif) : nom du modèle dont il est tiré -->
    <rapport id="R1" formulaire="sommaire" structure="=A1&amp;RAP" filtre="+S01" numero="1" ordre="0" genere-le="…"/>  <!-- fige="true" : rapport figé (E-14-036) -->
  </rapports>
  <pages>
    <page id="P1" numero="1" structure="=A1+S01" type="multipolaire" cartouche="A3" ordre="0"
          formulaire="garde" echelle="5" cotes="true" vue="porte" rapport="R1">
      <nom><texte langue="fr">…</texte></nom> <proprietes/> <contenu>{JSON d'une page de rapport}</contenu>
      <symbole id="P1.1" fonction="A1.F1" symbole="bobine" x="70" y="110" rotation="90" miroir="true" principal="true" conducteurs="3">
        <textes><texte nom="…">…</texte></textes>
      </symbole>
      <boite-noire id="P1.2" fonction="A3.F1" x="…" y="…" largeur="…" hauteur="…" principal="true">
        <point-appareil id="P1.2.1" point="A3.F4.P1" cote="haut" position="5" ordre="0"/>
      </boite-noire>
      <liaison type="t" x="…" y="…" rotation="90" cibles="bas,gauche" representation="point"/>  <!-- point ou t propre au nœud -->
      <liaison type="double" x="…" y="…" cibles="bas,droite,gauche"/>
      <ligne-liaison x1="…" y1="…" x2="…" y2="…"><sommet x="…" y="…"/></ligne-liaison>
      <interruption cle="+24V" x="…" y="…" direction="droite" source-etoile="true" tous-renvois="true"/>  <!-- étoile, tous les renvois : absents = faux (chaîne) -->
      <definition-potentiel x="…" y="…" nom="…" nature="DC" role="…" tension="24V" couleur="RD" section="1.5"/>
      <coupure x="…" y="…"/>  <!-- point de coupure (« Verbindung unterbrechen » d'EPLAN) : coupe la liaison de l'autoconnecting -->
      <definition-liaison x="…" y="…" numero="…" couleur="…" section="…" type-conducteur="…" paire="1.1" externe="true" automatique="true" inverse="true" garder-fil="true"/>
      <definition-cable fonction="A7.F1" x1="…" y1="…" x2="…" y2="…"/>
      <blindage fonction="A8.F6" x1="…" y1="…" x2="…" y2="…" raccord="fin" direction="haut"/>
      <objet type="polyligne" x="…" y="…" largeur="…" hauteur="…" x2="…" y2="…" epaisseur="0.5" style="tirets" ferme="true">
        <contenu>texte d'un texte, d'une note ou d'un cadre</contenu>
        <sommet x="…" y="…"/>
      </objet>
      <objet type="texte" x="…" y="…" boite="P1.2"><contenu>texte libre de la boîte noire P1.2</contenu></objet>
      <objet type="texte" x="…" y="…" taille-texte="5" angle="90"><contenu>texte de 5 mm, écrit de bas en haut</contenu></objet>
      <objet type="rectangle" x="…" y="…" largeur="…" hauteur="…" rempli="true"/>
      <!-- rapport intégré : formulaire dans <contenu>, filtre de structure, lignes de la dernière actualisation
           (JSON, facultatif : absent ou illisible, le rapport se recalcule à la prochaine actualisation) -->
      <objet type="rapport" x="…" y="…" largeur="180" hauteur="60" filtre="+S01"><contenu>plan-bornier</contenu><donnees>{JSON}</donnees></objet>
      <bord-macro nom="depart-moteur" variante="B" type="fenetre" usage="referencant" x="…" y="…" largeur="…" hauteur="…" insertion-x="…" insertion-y="…">
        <description><texte langue="fr">Départ moteur</texte></description>
      </bord-macro>
      <objet-implantation id="P7.3" type="rail" designation="R1" x="…" y="…" largeur="…" hauteur="…" article="acme:TS35-7.5"/>
      <placement-implantation fonction="A1.F1" x="…" y="…" largeur="…" hauteur="…" rotation="90" rail="P7.3" rang-article="1" adaptateur="acme:SV-AD-63" poles="L2-L3">
        <degagements>{"bas":30.0,"droite":0.0,"gauche":10.0,"haut":30.0}</degagements>  <!-- propres au placement -->
      </placement-implantation>
      <accessoire-implantation type="butee" designation="B1" x="…" y="…" largeur="…" hauteur="…" rail="P7.3" article="…"
                               source-objet="P7.3" source-fonction="A9.F1"/>
      <!-- page de topologie : points de routage et cibles, puis les chemins qui les visent -->
      <objet-topologie id="P9.1" type="point" designation="PR1" x="…" y="…" structure="+S01" longueur="…"/>
      <objet-topologie id="P9.2" type="cible" x="…" y="…" appareil="A12"/>
      <objet-topologie id="P9.3" type="chemin" designation="CR1" x="…" y="…" longueur="30" depart="P9.1" arrivee="P9.2">
        <proprietes><propriete nom="type_chemin">goulotte</propriete><propriete nom="section">2000</propriete></proprietes>
        <sommet x="…" y="…"/><sommet x="…" y="…"/>
      </objet-topologie>
    </page>
  </pages>
  <insertions>
    <insertion id="M1" code="depart-relais" type="fenetre" variante="A" jeu="24V" structure="…" adresses="reprendre" page="P3"
               x="…" y="…" numero="…" version="2" empreinte="…" inseree-le="…">
      <valeurs>{JSON}</valeurs> <appareils>{JSON}</appareils> <objets>{JSON}</objets> <pages>{JSON}</pages>
    </insertion>
    <insertion id="M2" liee="M1" rotation="90" code="depart-relais" variante="B" page="P7" …/>
  </insertions>
  <messages>
    <message regle="appareil.sans_article" objet="=A1+S01-K9" gravite="avertissement" schema="complet"><texte>…</texte><commentaire>…</commentaire></message>
  </messages>
  <barres-phase>   <!-- liaisons par barre de phase : les points de connexion réunis par chaque barre -->
    <barre-phase designation="BP1" article="volta:PK-3P-12" quantite="1">
      <point ref="A4.F1.P1"/><point ref="A5.F1.P1"/>
    </barre-phase>
  </barres-phase>
  <fournitures>   <!-- articles du projet sans appareil (« Projektartikel » d'EPLAN) -->
    <fourniture article="acme:PG-M20" quantite="12"/>
    <fourniture article="acme:TS35-7.5" quantite="2.5" structure="+S01" remarque="à livrer en vrac"/>
  </fournitures>
  <traces-routage>   <!-- tracés imposés du routage (Pro Panel) -->
    <trace lieu="+S01" cle="-K1:A1|-X1:3" fige="true"><passages>{JSON}</passages> <points>{JSON}</points> <porteurs>{JSON}</porteurs></trace>
    <trace lieu="+S01" cle="cable:-W1" dessine="true">…</trace>
  </traces-routage>
  <routages>   <!-- réglages du routage de chaque lieu de montage -->
    <routage lieu="+S01"><parametres>{JSON}</parametres></routage>
  </routages>
  <revisions>   <!-- avec --revisions seulement -->
    <revision numero="1" indice="1.0" base-indice="…" evenement="validation" date="2026-11-15" figee-le="…"
              verifie-par="AB" verifie-le="2026-11-16" valide-par="CD" valide-le="2026-11-17">
      <description>…</description> <visas>{JSON}</visas> <instantane>{JSON}</instantane> <diff>{JSON}</diff>
      <revision-page page="P2" nom="=A1+S01/1" indice="1.0" verifie-par="AB" verifie-le="2026-11-16"><champs>{JSON}</champs> <description>…</description> <motif>…</motif></revision-page>
    </revision>
  </revisions>
</projet-tableau>
```

Implantation : `vue` d'une page d'implantation (`porte`, `gauche`, `droite` ; absente : face) ; objets `porte`,
`decoupe`, `zone_interdite` (zone interdite au perçage, sans article), `entree_cable` (entrée de câble, presse-étoupe : un câble vers le terrain y entre dans l'armoire), `passage` (passage de câblage), `plage` (plage de routage) et `chemin` (chemin de routage des fils : ses profondeurs `z`, `z2` et sa `section_utile` dans ses
`<proprietes>`) ; le routage des fils et des câbles lui-même n'est pas échangé (il se recalcule : `tableau implantation router`), ses réglages le sont (`<routages>` : un `<routage>` par lieu de montage, ses `parametres` avec les surcharges du dialogue « Router les fils » ; importé, le routage est périmé jusqu'au prochain calcul) ; ses tracés imposés, eux, le sont (`<traces-routage>` : un `<trace>` par fil `de|vers` ou câble `cable:-W1` d'un lieu de montage, avec ses `passages`, et, figé (`fige`) ou dessiné (`dessine`), ses `points` et `porteurs`) ; la `forme` d'une découpe ronde ou en contour libre est dans ses `<proprietes>`, avec les sommets `points` d'un contour (`type="json"`), les usinages des pièces ne sont pas échangés (ils se recalculent des gabarits de perçage de la bibliothèque : `tableau implantation usinages`) ; `rang-article` d'un appareil placé (article supplémentaire de la fonction ; absent : l'article principal) ;
`source-objet` (rail) ou `source-fonction` d'un accessoire posé depuis la liste d'accessoires de leur article (compté
avec lui dans la nomenclature). Attributs facultatifs : le `format` ne change pas.

Une fiche d'un câble confectionné porte `cable` (identifiant du câble dans le fichier) et `fiche-cable` (son nom dans l'article, `X1`) sur son `<appareil>`. Un appareil imbriqué dans la boîte noire d'un autre (`-U1-H1`) porte `imbrique-dans` (identifiant de l'appareil de la boîte). Une fiche mâle appariée à une fiche femelle d'un autre repère porte `fiche-appariee` (identifiant de la fiche femelle) ; une fiche intermédiaire d'une chaîne le porte aussi (vers la fiche suivante), et une fiche d'un câble confectionné enfichée dans une embase de même. Les réglages d'un câble (`ordre_affectation`, `pe_multiples`, `entree_armoire`, `longueur_exterieure`, `appareils_raccordes`) sont des propriétés de son `<appareil>`, ceux d'un blindage (`externe`, `appareils_raccordes`) des propriétés de sa `<fonction>` ; l'indice de paire d'une connexion est l'attribut `paire` du `<definition-liaison>`, sa représentation externe l'attribut `externe="true"` ; celle d'une autre fonction est la propriété `externe` de sa `<fonction>`. Attributs facultatifs : le `format` ne change pas.

Un `<symbole>` ou une `<boite-noire>` qui n'est pas la représentation câblée porte `type-representation` : `paire` (renvoi de paire) ou `vue_ensemble` (vue d'ensemble, sur une page de type `vue_ensemble`, où elle l'est toujours) ; absent, la représentation est `principale`. Son affichage des renvois croisés (« Querverweisanzeige ») est `affichage-renvois` (`jamais`, `toujours` ; absent : automatique). Un `<objet>` texte, note ou cadre porte son hyperlien dans `lien` (site, courriel ou document) ; un texte ou une note sa hauteur `taille-texte` (mm), son `angle` (degrés, sens trigonométrique) et son `alignement` sur son point (`centre`, `droite` ; absent : à gauche) ; une forme fermée `rempli="true"` (surface remplie) ; une polyligne fermée ses **îlots** (contours intérieurs : un `<ilot>` de trois `<sommet>` au moins chacun, après ses sommets ; surface trouée remplie en pair-impair). Une `<page>` porte le vérifié / validé saisi dans ses propriétés : `verifie-par`, `verifie-le`, `valide-par`, `valide-le`. Attributs facultatifs : le `format` ne change pas.

Ce que chaque élément porte est exactement le modèle de données ([modèle](modele-de-donnees.md)) : `appareil` ↔ `Appareil`, `fonction` ↔ `Fonction` (bornes, conducteurs de câble, broches de fiche, cartes et points d'automate sont des fonctions), `symbole` ↔ `PlacementSymbole`, `objet` ↔ `ObjetGraphique`, etc. Les noms d'attribut sont ceux des colonnes, `_` remplacé par `-`. Une structure (`structure="=A1+S01&EFS"`) est le texte du repère de structure, dont chaque aspect doit être déclaré dans `<structures>`.

Liens particuliers :

- `fonction/@gabarit` : `clé d'article#rang` du modèle de fonction de l'article dont la fonction est tirée ; `point/@gabarit` : rang du point dans ce modèle. Retrouvés dans le profil cible s'il a l'article, laissés vides sinon.
- `affectation/@de`, `@vers` : les deux points de connexion de la connexion affectée au conducteur ; absents pour une affectation orpheline (sa connexion avait disparu), qui le reste à l'import.
- `objet/@boite` : texte ou graphique libre d'une boîte noire de la même page (il la suit et disparaît avec elle).
- `objet/textes` : texte multilingue d'un texte, d'une note ou d'un cadre (`<textes><texte langue="de">Not-Halt</texte></textes>`), à côté du texte saisi `contenu`.
- `message/@schema` : message traité pour ce seul schéma de vérification ; absent, pour tous.
- `revision-page` : révision de page (indice propre à la page, champs changés, vérifié et validé, description et motif de la modification de la page, facultatifs) ; `@page` désigne la page du fichier, `@nom` son nom au figeage (une page disparue depuis n'a plus de `@page`).
- `bord-macro` : bord de macro (Makrokasten d'EPLAN) avec le nom de la macro, sa variante (A à P), son type (`fenetre` ou `symbole`) et son point d'insertion (`insertion-x`, `insertion-y`, en mm sur la page) ; `usage="referencant"` pour un bord référençant (absent : définissant) ; `attribution-manuelle="true"` et l'élément `objets` (JSON, `[table, "ref:<identifiant>"]`) pour les objets affectés à la main.
- `ligne-liaison/sommet` : coudes d'une ligne de liaison dessinée, du premier bout vers le second ; `liaison/@type` : `angle`, `t` ou `double` (un autre type est refusé à l'import).
- `insertion/@rotation` : macro tournée entière à l'insertion (0, 90, 180, 270) ; `insertion/@miroir="true"` : macro retournée ; `insertion/@liee` : insertion de la même macro dont celle-ci pose une autre représentation (implantation d'une macro de schéma), écrite après elle.
- Liens d'une macro insérée (`appareils`, `objets`, `pages`) : chaque UUID d'un objet du projet y devient `ref:<identifiant>` et redevient, à l'import, l'UUID de l'objet recréé.

Ce qui **n'est pas** dans le fichier : la bibliothèque et le standard (le profil), le journal et les auteurs des écritures (le projet importé commence son propre journal ; un message traité l'est au nom de l'acteur de l'import), les verrous, les révisions en brouillon (seules les révisions figées, et seulement avec `--revisions`).

## Import

- Le projet est créé sous le code donné (défaut : celui du fichier), qui ne doit pas être pris dans le profil cible, sur la **version active** du standard du profil cible (défaut : le profil du fichier). Un autre profil ou une autre version du standard que celle de l'export est signalé (constat `import.profil` ou `import.standard`).
- **Liaison de bus** (topologie de bus) : écrite avec l'appareil de son port A (`a`, `b` : les ports de bus, `cable` : le câble de bus, facultatif, et ses `<proprietes>`) ; le port A doit être une fonction de cet appareil. Les données de bus d'un port (système, sens, maître), les pôles d'un point multipolaire (ses `point`) et la carte CPU d'une station (`propriete nom="cpu"` de la boîte d'automate) suivent la fonction.
- **Jeu de barres** : un `objet-implantation` de `type` `jeu_barres` ; ses réglages sont ses `<proprietes>` (`poles`, `entraxe`, `barre_hauteur`, `barre_epaisseur`, `supports`, `article_support`, `courant`), `article` la barre. Un `placement-implantation` peut viser un jeu de barres par `rail` ; `adaptateur` : l'article de son adaptateur (absent du profil cible : constat, l'appareil reste sans adaptateur) ; `poles` : les pôles du jeu choisis pour l'appareil, une plage consécutive avec un tiret (`L1`, `L2-L3`, `L1-L3`) ou des pôles non consécutifs joints par `+` (`L1+N`, `L1+L3+N`) ; à la lecture, les deux notations se combinent (`L1-L2+N`) et l'écriture rend la forme canonique (plage si les pôles sont consécutifs, sinon `+`), d'où un aller-retour identique ; absent : par défaut, le nombre de pôles de l'appareil depuis L1 ; illisible ou pôle répété : refusé.
- **Fournitures** (`fournitures/fourniture`) : `article` (clé `fabricant:reference`, obligatoire) `quantite` (absente : 1 ; illisible : refus ; en mètres pour un câble non confectionné, un rail, une goulotte, une barre), `structure` (rattachement facultatif, `+S01` ou `=A1+S01` ; absente : projet entier ; mal formée : refus ; réécrite dans l'ordre des aspects) et `remarque` (texte libre, absente : aucune). Article absent du profil cible : la fourniture n'est pas posée (constat `import.article_absent`). Fusion dans un projet existant : une fourniture du même article **et de la même structure** y reste telle quelle, les autres entrent.
- **Barres de phase** (`barres-phase/barre-phase`) : `designation`, `article`, `quantite`, un `<point ref>` par point de connexion réuni (identifiant du point dans le fichier) ; les connexions portées se recalculent.
- **Réseau de topologie** (`objet-topologie`, sur une page de type `topologie` dont l'`echelle` est celle de la page) : `type` `point` (point de routage ; `structure` : point de routage de structure), `cible` (`appareil` : l'appareil placé) ou `chemin` (`depart`, `arrivee` : les points ou cibles de ses bouts ; `<sommet>` : son tracé en mm ; propriétés `type_chemin`, `section`, `genere`) ; `longueur` : longueur de routage saisie (m). Refus : deux points de structure pour une même structure, deux cibles pour un même appareil (`refus.xml.topologie_double`). À la fusion dans un projet existant, une désignation prise est renumérotée, une structure déjà représentée donne un point de routage simple et une cible en double n'est pas reprise. Le **routage mémorisé n'est pas échangé** : il se recalcule (Router).
- **Article absent** du profil cible : non posé (la fonction, le pont ou l'objet d'implantation reste, sans cet article), constat `import.article_absent`.
- **Refus, sans rien écrire** : fichier mal formé, DOCTYPE ou entité, version de format inconnue, code déjà pris, langue absente du profil, définition de fonction ou symbole absent du profil, identifiant en double, référence inconnue ou d'un autre type, structure non déclarée ou déclarée deux fois, aspect inconnu, page en double, type de page inconnu, élément inconnu dans une page, valeur énumérée inconnue (type de liaison, type ou usage d'un bord de macro, alignement, affichage des renvois, vue, type de représentation), rail d'une autre page, rotation d'une insertion hors de 0, 90, 180 et 270, révision sans date ou de numéro manquant ou en double, îlot de moins de trois sommets, nombre ou date illisible.
- Droits et verrous de toute écriture (créer un projet demande `projet.creer`), vérification en ligne au commit comprise. `--simuler` joue l'import puis l'annule et donne le même rapport.
- Contrôle : le projet recréé a le **même instantané** que l'original (`tableau.db.instantane`, au code près), donc les mêmes constats et les mêmes nuages de révision ; réexporté, il redonne le même fichier.

## Fusion dans un projet existant

Comme l'insertion d'une macro de page d'EPLAN (`.emp`, du XML) ou la copie de pages d'un autre projet, le fichier peut être **fusionné** dans un projet existant (`fusionner_xml`) au lieu de recréer un projet :

- **Structures** : un repère de même aspect et code est celui du projet ; les autres sont créés.
- **Appareils** : un appareil de même repère complet (structure et identifiant) est **le même appareil**, comme dans EPLAN où le repère fait l'appareil. Ses fonctions de même nom et désignation sont reprises (leurs points par marquage ; un point absent refuse la fusion), les autres lui sont ajoutées ; ses propriétés et ses articles restent ceux du projet (constat `import.fusion_appareil` si le fichier diffère). Ponts et liaisons de bus déjà présents ne sont pas doublés.
- **Pages** : ajoutées après les pages du projet. Un nom de page déjà pris **refuse** la fusion (défaut, rien n'est écrit : EPLAN demande s'il faut écraser) ; avec `--pages-existantes ajouter`, la page prend le **numéro libre suivant** de son emplacement (après le plus grand numéro entier de sa structure, comme l'insertion d'une macro de page sans écraser) et le rapport le dit (`import.page_renumerotee`). Avec `--pages-existantes ecraser`, la page du projet est **remplacée** par celle du fichier, à sa place : son contenu est supprimé, ses appareils restent, non placés (constat `import.page_ecrasee`, avec le nombre d'objets supprimés) ; une page de rapport, verrouillée ou figée ne s'écrase pas (refus).
- **Barres de phase** : une désignation déjà prise est renumérotée (`BP2`…) ; un point qui tient déjà à une barre du projet y reste (la barre du fichier vient sans lui, ou pas du tout si elle n'a plus de point).
- **Tracés imposés** : un tracé de même fil ou câble dans le même lieu de montage est celui du projet (il reste) ; les autres sont ajoutés.
- **Non repris** : les rapports et leurs pages (ils se génèrent dans le projet, « Actualiser »), les révisions du fichier (le projet garde son historique, constat `import.fusion_revisions`), les propriétés, la langue et les réglages du projet ; un message traité déjà présent n'est pas doublé.
- Articles absents : constats, comme l'import ; fichier incohérent, référence inconnue, page en double : **refus sans rien écrire**. Droits, verrous (le projet doit être libre) et vérification en ligne de toute écriture : une fonction représentée deux fois en représentation principale après la fusion est refusée au commit, comme toute saisie.
- Rapport : `comptes` (éléments créés), `repris` (éléments du fichier qui sont des objets du projet : structures, appareils, fonctions, points, pages de rapport non reprises), `constats`.
