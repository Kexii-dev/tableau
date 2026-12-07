# Normes qui structurent les données — synthèse (2026-11-09)

Les normes IEC sont payantes. Cette synthèse repose sur les extraits gratuits (iTeh), la documentation des éditeurs et les formulaires Electrosuisse.
- **[lu]** : constaté dans une source.
- **[déduit]** : interprétation ou souvenir à vérifier.

## IEC 81346-1:2022 / 81346-2:2019 — désignations de référence

**Préfixes [lu]**
- `=` fonction, `+` emplacement, `-` produit.
- `%` type, nouveau en 2022, et `#` autres aspects.

**Modèle d'information [lu]**
- L'annexe A de la 81346-1:2022 fournit un modèle d'information en EXPRESS-G : `object`, `aspect`, `object_occurrence` (fonction, produit, emplacement, type), `reference_designation` (mono ou multi-niveau), `reference_designation_set` et `classification_scheme`.
- C'est presque un schéma de base de données.

**Classes de lettres [lu]**
- L'édition 2019 passe à trois lettres et change le sens du niveau 1. Exemples : `-QAA` contacteur, `-QAB` disjoncteur, `-FCA` fusible, `-XDA` borne, `-WGA` câble de commande.
- Elle n'est pas entièrement compatible avec 2009 (`-KF`, `-QA`, `-FC`, `-XD`). La 81346-2 éd. 3 est en projet.

**Conséquences [déduit]**
- La table des lettres est une donnée versionnée, pas un enum.
- Les désignations se calculent depuis des arbres, ce ne sont pas des chaînes stockées.
- Il y a au moins trois arbres : fonction, emplacement et produit.
- Désignation de borne : `-K1:A1`. Le séparateur `:` reste à confirmer dans le texte.

Sources : https://cdn.standards.iteh.ai/samples/82229/e275183f4d1e4fd89d9e00bb6dde7941/IEC-81346-1-2022.pdf · https://de.wikipedia.org/wiki/IEC_81346

## IEC 61082-1:2014 — documents, folios, renvois

**Contenu [lu]**
- §5.6 identification des pages, §5.7 cartouche, §5.8 renvois.
- Fig. 8 grille de repérage, fig. 26 renvois de la représentation éclatée bobine/contacts.
- §5.20.4 conducteurs de câble, §9.3 tableaux de connexion.
- Annexe B cartouche, annexe C types de documents.

**Format de renvoi [lu]**
- Format EPLAN : `/page.colonne` (`/2.6`), qui devient `.6` sur la même page.
- L'image de contacts sous la bobine relève de l'IEC 60947-4-1 annexe F.

**Conséquences [déduit]** Les renvois se calculent. Le cadre de folio définit la grille des colonnes et des lignes.

Source : https://cdn.standards.iteh.ai/samples/19897/2d9fca205e194863a04013d515c0e149/IEC-61082-1-2014.pdf

## Symboles — IEC 60617, 81714, QElectroTech

**IEC 60617 [lu]**
- Base sur abonnement payant, environ 300 CHF par an.
- Extraction de parties substantielles interdite sans accord écrit de l'IEC.
- Conséquence : on ne peut pas l'embarquer.

**IEC 81714-2 [lu]** Fixe des exigences de bibliothèque, mais aucun format de fichier.

**QElectroTech [lu]** La licence de la collection est dans `ELEMENTS.LICENSE` (lue le 2026-11-09) :
- usage et modification libres à l'intérieur des schémas ;
- CC-BY 3.0 si la collection est redistribuée hors schéma ;
- **interdiction d'utiliser les fichiers comme données d'entraînement de modèles d'apprentissage automatique.**

**Conséquences [déduit]**
- Bibliothèque propre, dessinée selon le graphisme normalisé, avec une référence au numéro IEC 60617 sans en copier le contenu.
- Import de QElectroTech possible, avec attribution.

## Bornes, conducteurs, couleurs

**IEC 61666 [lu]**
- Désignation de borne par aspect : `-` produit, qui reprend le marquage du fabricant, et `=` fonction.
- Notion de *terminal designation set*.
- Codes couleur IEC 60757 (BU, BK…).

**IEC 62491 [lu]** Quatre méthodes de repérage des câbles et conducteurs :
- couleur ;
- identification (désignation du câble) ;
- connexion (borne de destination) ;
- signal.

**IEC 60445:2021 [lu]**
- Neutre en bleu.
- Phases AC de préférence en noir, brun et gris.
- PE en vert-jaune.
- Vert seul et jaune seul restreints.

**IEC 60204-1:2016+A1:2021 [déduit, à vérifier]**
- Couleurs du §13.2.4 : noir pour la puissance, rouge pour la commande AC, bleu pour la commande DC, orange pour les circuits exceptés.
- Sections minimales au tableau 5.

**Conséquences [déduit]**
- Les couleurs et sections par défaut sont des règles configurables, propagées par potentiel.

Sources : https://cdn.standards.iteh.ai/samples/16796/c8a0d7a4fd8a4bdea8d9d83a2eb3a929/IEC-61666-2010.pdf · https://cdn.standards.iteh.ai/samples/15352/1bf4831b5f544219bea2dcc3140710f7/IEC-62491-2008.pdf · https://cdn.standards.iteh.ai/samples/104151/3ed43237dea640b3bde4c5343880117d/IEC-60445-2021.pdf

## EN/IEC 61439-1/-2 — ensembles d'appareillage BT

**Caractéristiques assignées [lu]**
- Ue, Ui, Uimp.
- InA, Inc et Ing (courant de groupe, nouveau en 2020).
- Ipk, Icw, Icc.
- RDF (annexe E) et fn.

**Plaque signalétique [lu]** Norme, fabricant, type ou numéro, date, InA, Un, fn.

**Vérifications [lu]**
- Vérifications de conception 10.2 à 10.13. L'échauffement (10.10) se vérifie par essai, comparaison ou calcul. Le calcul s'appuie sur l'IEC TR 60890:2022 jusqu'à 1600 A.
- Vérifications individuelles 11.2 à 11.10.
- Electrosuisse fournit les formulaires Bauartnachweis et Stücknachweis.

**Annexes utiles au calcul [lu]** Annexe H pertes des câbles, annexe K pertes des barres.

**Conséquences [déduit]**
- Entité Ensemble avec ses caractéristiques.
- Puissance dissipée portée par l'article, ou par pôle.
- Enregistrements de vérification signés.

Sources : https://cdn.standards.iteh.ai/samples/21953/b1610ed72bc440f4806da744c982e495/IEC-61439-1-2020.pdf · https://dev-web.electrosuisse.ch/wp-content/uploads/2024/05/Stuecknachweis-SN-EN-IEC-61439-2021d_V1.pdf

## Suisse

**Textes en vigueur [lu]**
- NIN/NIBT : SN 411000:2025, en vigueur depuis le 2025-01-01, avec le corrigendum COR1 de novembre 2025.
- OIBT : rapport de mesure et d'essai (art. 24) et rapport de sécurité (art. 37).
- OMBT : déclaration de conformité à présenter pendant 10 ans.

**Dimensionnement des câbles [lu]**
- IEC 60364-5-52 : modes de pose A1 à G, facteurs de température et de groupement.
- Iz = Iz tabulé × k1 × k2 × k3.

**Chute de tension** Limite NIN 2025 : **4 %**, confirmée par un praticien le 2026-11-09. Le numéro de clause de la SN 411000:2025 n'est pas encore relevé.

**Conséquences [déduit]**
- Les tables de dimensionnement sont des données de référence versionnées par norme.
- Multilingue DE, FR et IT.

## Données produit

**ETIM [lu]**
- Classification : ETIM 10.0, sous licence ODC-By, libre.
- Échange : ETIM xChange JSON v2.0 (2025-11) remplace BMEcat.
- Premier choix pour la classification.

**Autres classifications [lu]**
- ECLASS 15 est payant, à partir de 700 €. À prévoir comme champ optionnel.
- IEC CDD (61360) : consultation libre, mais seuls les « free attributes » sont réutilisables.

**EPLAN Data Standard [lu]**
- Type d'article : groupe produit, dimensions et dégagements, gabarit de perçage, puissance dissipée.
- **Modèle de fonctions** : définition de fonction, points de connexion et niveaux.
- Format EDZ propriétaire.

**Fabricants [lu]**
- Phoenix Contact diffuse du BMEcat avec ETIM et ECLASS, ainsi que du STEP.
- Siemens diffuse des EDZ et du STEP.

## Fabrication

**[lu]**
- Aucun format ouvert commun pour les machines de câblage. EPLAN vend une interface par machine.
- Rittal Wire Terminal : CSV (source, cible, couleur, section, repère, longueur, magasin).
- Komax : CSV converti en WPCS par TopConvert.

**[déduit]**
- La liste de fils est une vue des connexions, avec un exporteur CSV par machine.
- DXF pour l'usinage des plaques.
