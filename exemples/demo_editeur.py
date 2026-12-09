"""Base de démonstration de l'éditeur de pages (profil fictif `demo`).

    uv run python exemples/demo_editeur.py demo.db
    uv run --extra api tableau --db sqlite:///demo.db --acteur demo api --ecriture
    → http://127.0.0.1:8000/editeur/

Un projet `DEMO`, une structure `=A1+S01`, une alimentation -G1, un disjoncteur -F1,
un relais -K1, un bornier -X1 de quatre bornes, un automate compact -A1 (station `API1`, châssis 0,
emplacement 1, adressé dès sa
création depuis l'adresse de départ de son article : %I0.0 à %I0.3, %Q0.0 et %Q0.1 ; mnémoniques et textes
de fonction saisis), dessiné en boîtes d'automate (alimentation L+/M sur la page 1, entrées et sorties sur
la page 2), et deux pages
reliées par une interruption. La page 3 reçoit la macro de fenêtre « départ relais » du profil
(variante A, jeu de valeurs 24V) : ses repères -F1, -K1, -X1 étant déjà pris, elle est renumérotée
à l'insertion (-F2, -K2, -X2), comme dans EPLAN. La page 4 relie un capteur de terrain -B1 (lieu
`+FELD`, hors armoire, dessiné en boîte noire) aux bornes -X1:5 à -X1:9 par le câble -W1 (5G1,5,
12 m) : le trait de câble coupe les cinq liaisons et l'affectation automatique leur donne les
conducteurs BK, BN, GY, BU et GNYE (le bleu, de rôle N, va au potentiel N ; la borne de terre, au potentiel PE,
prend le vert-jaune). La page 5
fait passer deux circuits par la fiche industrielle -X3 (paires broche mâle/femelle, traversantes comme
des bornes) entre les bornes -X1:10/-X1:11 et -X1:12/-X1:13, et reçoit la macro « raccordement par fiche
M12 » sur le terrain (`+FELD`) : bornes -X5, fiche M12 -X51 et câble numéroté -W5, tracé et affecté par la macro (conducteur n sur la
broche n ; le plan de fiche et le plan de câble montrent l'autre bout). Chaque insertion garde son lien vers
sa macro : `tableau macro inserees demo DEMO` dit si elle est à jour, `tableau macro actualiser` la remet à jour. La page 6 montre le module analogique -A2
du même automate (adressé à la suite de -A1 par « adresser » : %IW2, %IW4, %QW2, %QW4) dans sa boîte
d'automate, et l'entrée -A1:I1 dessinée seule par son symbole. Le coupleur -A3 (châssis 1, emplacement 1)
est la station Profinet décentralisée du même automate : ses ports X1 et X2 portent le bus `PN1`, le système
PROFINET et l'adresse 192.168.0.3 ; la CPU -A1, CPU de la station API1, porte le port maître X1 du bus, relié au port X1
du coupleur (navigateur de bus : -A1 puis -A3). Les pages 7.1 et 7.2 sont la porte du coffret (voyant -P1 et bouton -S1 montés en
porte, dont le gabarit de perçage donne la découpe ronde de 22,5 mm ; grille de ventilation découpée à la main, fenêtre
d'afficheur en contour libre et zone interdite au perçage Z1 sur le renfort de la porte) et son
côté gauche (profondeurs ; presse-étoupe M20 découpé dans la paroi). La page 7 est l'implantation du coffret
`+S01` à l'échelle 1:5, avec cotes : coffret, plaque de montage, goulottes 40 × 60, deux rails DIN de 400 mm, entrée de
câble EC1 (presse-étoupe M20) par où le câble du capteur -W1 entre dans le coffret (10 m hors du coffret) ;
les appareils du coffret y sont placés aux dimensions de leur article, accrochés aux rails (le bornier borne
par borne, entre une butée d'extrémité et une plaque d'extrémité), la fiche -X3 tournée de 90° sous la
goulotte du bas, l'alimentation -G2 vissée sur la plaque (Pro Panel, étape 3 : ses taraudages, ceux des rails et les
trous des goulottes sont les usinages de la plaque : `tableau implantation usinages demo DEMO 7`). La page 8 est la vue d'ensemble automate de -A1 : tous ses
points avec adresse, mnémonique et texte de fonction, renvoyant à la page où chacun est câblé (et
réciproquement). La page 9 est le **schéma unifilaire** : le départ moteur -F3 (disjoncteur 3P, dessiné pôle
par pôle sur la page 3 entre les bornes -X1:14 à -X1:16 et le moteur -M1) y tient en un seul trait, avec le
nombre de conducteurs (3) sur la barre oblique ; les deux représentations se renvoient l'une à l'autre,
comme la vue d'ensemble automate. Une **légende** y est dessinée en graphique libre (rectangle, ligne,
cercle, polyligne, textes). La page 10 est une **vue d'ensemble** d'appareils (Übersichtsdarstellung) : le
relais -K1 avec tous ses points (bobine A1 A2, contact 11 12 14), chacun renvoyant à sa page multipolaire, et
la fiche M12 -X6 avec ses broches (vue « Stecker » d'ensemble). La bobine de -K1 est aussi dessinée en
**renvoi de paire** sur la page 2, à côté de son contact : elle renvoie à la bobine câblée de la page 1, qui
lui renvoie en retour, sans connexion ni seconde ligne de nomenclature. Les fiches M12 -X6 (mâle) et -X7
(femelle), dessinées sur la page 5, sont **appariées** (fiches de plusieurs appareils) : leurs broches de même
numéro sont au même potentiel (entre les bornes -X8:1 et -X8:3, -X8:2 et -X8:4) et le plan de fiche les
montre ensemble (« -X6 = -X7 »). La page 0 est la **page de garde** : ni grille ni schéma, le titre du projet,
le client, l'affaire, le nombre de pages, l'indice et le logo, mis en page par le formulaire `garde` du
standard et relus du projet à chaque rendu. Les rapports en pages (`=A1&RAP` :
sommaire, nomenclature, liste de liaisons, plans de bornier, de câble et de fiche, liste des entrées-sorties,
liste d'implantation, rails et goulottes, accessoires de rail, liste des fils routés, plan de perçage des pièces)
sont générés à la fin ; `tableau pdf demo DEMO` en tire le PDF. Aucun fil n'est tracé : les liaisons naissent de l'autoconnecting
entre points alignés et face à face (ports, points de connexion d'appareil, symboles de
liaison, interruptions). Le projet suit enfin le **schéma de vérification** `etude` du standard
(Prüflaufschema : chaque règle activée ou non, avec sa gravité), qui éteint les manques normaux d'un
schéma en cours, puis il est **traduit** par le dictionnaire du profil : les libellés saisis en français
reçoivent leur allemand et leur anglais. Une première édition est enfin **figée** en révision 1.0, puis le
projet est modifié (texte posé sur la page 2, libellé de -K1 changé, bornes -X1:17 et -X1:18 ajoutées et la
première placée) : ces modifications portent leurs **nuages de révision** à l'indice 1.1 sur les pages
concernées et dans le PDF, avec la marque de modification au cartouche, jusqu'au figeage de l'indice
suivant ; le rapport « comparaison » (page 810) les liste.
"""

import sys
from pathlib import Path

from tableau.bibliotheque.lecture import lire_bibliotheque
from tableau.db.base import creer_moteur, fabrique_sessions, ouvrir_session
from tableau.db.depot import charger_profil
from tableau.db.depot_automates import (
    adresser,
    ajouter_points_automate,
    boite_automate_de,
    cartes,
    creer_carte,
    modifier_point_automate,
    point_automate_par_repere,
    poser_vue_ensemble,
    points_automate_de,
    regler_carte,
    relier_ports,
    topologie,
)
from tableau.db.depot_boites_noires import deplacer_point_appareil, poser_boite_noire, redimensionner
from tableau.db.depot_bibliotheque import charger_bibliotheque
from tableau.db.depot_cables import affecter_conducteurs, creer_cable, poser_cable
from tableau.db.depot_fiches import apparier_fiches, creer_fiche
from tableau.db.depot_implantation import ajouter_objet as ajouter_objet_implantation
from tableau.db.depot_implantation import ajouter_accessoire, controler_implantation, placer_appareil, regler_degagements
from tableau.db.depot_macros import etat_insertion, inserer_macro, insertions
from tableau.db.depot_rapports import actualiser, ajouter_rapport
from tableau.db.depot_reperes import numeroter_reperes
from tableau.db.depot_projets import (
    ajouter_appareil,
    ajouter_bornes,
    creer_bornier,
    creer_projet,
    repere_structure,
)
from tableau.db.depot_schemas import (
    ajouter_interruption,
    ajouter_liaison,
    ajouter_objet,
    calculer_schema,
    conducteurs_unifilaire,
    creer_page,
    definir_liaison,
    definir_potentiel,
    placer,
    potentiels_du_projet,
)
from tableau.db.depot_vues_ensemble import poser_vue_ensemble as poser_vue_appareil
from tableau.db.migrer import migrer
from tableau.profil import lire_profil
from tableau.standard.moteur import MoteurStandard

PROFIL = Path(__file__).parent / "profil-demo"
STRUCTURE = "=A1+S01"


def fonction(appareil, nom, designation=None):
    return next(f for f in appareil.fonctions if f.nom == nom and (designation is None or f.designation == designation))


def fonction_principale(appareil):
    return appareil.principales[0]


def main(chemin: str) -> None:
    """`chemin` : fichier SQLite, ou URL de base complète (`postgresql+psycopg://…`, pour les tests)."""
    url = chemin if "://" in chemin else f"sqlite:///{chemin}"
    migrer(url)
    with ouvrir_session(fabrique_sessions(creer_moteur(url)), "demo") as s:
        lu = lire_profil(PROFIL)
        moteur = MoteurStandard.depuis_profil(lu.profil)
        profil = charger_profil(s, lu, publier=True).version.profil
        charger_bibliotheque(s, profil, lire_bibliotheque(PROFIL), moteur, lu.profil.organisation.langues)

        projet = creer_projet(s, "demo", "DEMO", "Coffret de démonstration")
        repere_structure(s, projet, "=", "A1", "Installation de démonstration")
        repere_structure(s, projet, "+", "S01", "Coffret de commande")
        g1 = ajouter_appareil(s, projet, "-G1", STRUCTURE, "volta:PS-24-5", libelle="Alimentation 24 V")
        f1 = ajouter_appareil(s, projet, "-F1", STRUCTURE, "volta:MCB-C10-1P", libelle="Protection 24 V")
        k1 = ajouter_appareil(s, projet, "-K1", STRUCTURE, "volta:RL-24-1W", libelle="Relais de commande")
        x1 = ajouter_appareil(s, projet, "-X1", STRUCTURE, lettre="X", libelle="Bornier de commande")
        ajouter_bornes(s, x1, "acme:TB-2.5-GR", 4)
        a1 = creer_carte(s, projet, "acme:CPU-4E2S", "-A1", STRUCTURE, libelle="Automate", station="API1",
                         chassis="0", emplacement="1")
        for repere, mnemonique, texte in (("-A1:I0", "Retour_K1", "Retour du relais de commande -K1"),
                                          ("-A1:I1", "Arret_urgence", "Arrêt d'urgence"),
                                          ("-A1:Q0", "Ventilateur", "Commande du ventilateur")):
            modifier_point_automate(s, point_automate_par_repere(projet, repere), mnemonique=mnemonique, texte=texte)

        # Page 1 : -G1 → -F1 → -K1 (bobine), retour par le moins ; le plus part vers la page 2.
        p1 = creer_page(s, projet, "1", "Alimentation 24 V", STRUCTURE)
        placer(s, p1, fonction(g1, "sortie"), 45, 30)            # + en (50, 45), - en (60, 45), vers le bas
        placer(s, p1, fonction(f1, "pole-1"), 50, 60)            # 1 en (50, 60) haut, 2 en (50, 80) bas
        ajouter_liaison(s, p1, "angle", 50, 100, rotation=270)   # haut + droite
        ajouter_liaison(s, p1, "t", 100, 100)                    # gauche + droite + bas
        placer(s, p1, fonction(k1, "bobine"), 95, 120)           # A1 en (100, 120), A2 en (100, 140)
        ajouter_liaison(s, p1, "t", 100, 160, rotation=180)      # haut + gauche + droite
        ajouter_liaison(s, p1, "angle", 60, 160, rotation=270)   # haut + droite, remonte vers -G1:-
        # Alimentation de l'automate -A1 en boîte noire : L+ en (130, 120) sous un T du +24 V ;
        # M, déplacé sur le bord gauche, en (125, 160) face au T du 0 V.
        ajouter_liaison(s, p1, "t", 130, 100)                    # gauche + droite + bas
        alim = poser_boite_noire(s, p1, boite_automate_de(a1), 125, 120, designations=["L+", "M"])
        redimensionner(s, alim, hauteur=50)
        deplacer_point_appareil(s, next(pa for pa in alim.points if pa.designation == "M"), "gauche", 40)
        ajouter_interruption(s, p1, "+24V", 200, 100, "gauche")
        definir_potentiel(s, p1, 75, 100, tension="+24VDC", nature="DC", role="plus")
        definir_potentiel(s, p1, 80, 160, tension="0VDC", nature="DC", role="moins")
        definir_liaison(s, p1, 150, 100, numero="W1", couleur="RD", section=1.5)
        ajouter_objet(s, p1, "texte", 30, 230, "Démonstration : liaisons par autoconnecting")

        # Page 2 : le plus revient par l'interruption, passe par -X1:1, le contact de -K1 et -X1:2.
        p2 = creer_page(s, projet, "2", "Commande", STRUCTURE)
        ajouter_interruption(s, p2, "+24V", 40, 60, "droite")
        ajouter_liaison(s, p2, "angle", 80, 60, rotation=90)     # gauche + bas
        placer(s, p2, fonction(x1, "etage", "1"), 77.5, 80)      # 1 en (80, 80), 2 en (80, 90)
        placer(s, p2, fonction(k1, "contact"), 75, 110)          # 14 en (80, 110), 11 en (75, 130)
        placer(s, p2, fonction(x1, "etage", "2"), 72.5, 150)     # 1 en (75, 150), 2 en (75, 160)
        poser_boite_noire(s, p2, boite_automate_de(a1), 70, 180,  # I0 en (75, 180), sous -X1:2
                          designations=["I0", "I1", "I2", "I3", "Q0", "Q1"])

        # Page 3 : le +24 V revient par une interruption et alimente un départ relais inséré par macro.
        p3 = creer_page(s, projet, "3", "Départs", STRUCTURE)
        ajouter_interruption(s, p3, "+24V", 40, 40, "droite")
        ajouter_liaison(s, p3, "angle", 80, 40, rotation=90)     # gauche + bas, au-dessus du point d'insertion
        macro = inserer_macro(s, p3, "depart-relais", 80, 60, variante="A", jeu="24V", valeurs={"libelle": "Ventilateur"})
        s.flush()

        # Page 4 : câble -W1 entre le bornier (-X1:5 à -X1:9, dont une borne de terre) et un capteur de terrain.
        repere_structure(s, projet, "+", "FELD", "Terrain")
        ajouter_bornes(s, x1, "acme:TB-2.5-GR", 4)
        ajouter_bornes(s, x1, "acme:TB-2.5-PE", 1)
        b1 = ajouter_appareil(s, projet, "-B1", "=A1+FELD", "acme:SNS-PNP-M18", libelle="Capteur de position")
        w1 = creer_cable(s, projet, "acme:CBL-5G1.5", "-W1", "=A1", longueur=12, libelle="Câble du capteur")
        p4 = creer_page(s, projet, "4", "Capteur de terrain", STRUCTURE)
        for i, borne in enumerate(("5", "6", "7", "8", "9")):
            placer(s, p4, fonction(x1, "etage", borne), 57.5 + 10 * i, 60)   # 1 en (60 + 10 i, 60), 2 en (60 + 10 i, 70)
        poser_boite_noire(s, p4, fonction(b1, "capteur"), 50, 150, pas=10)   # 1, 2, 3, 4, PE en (60…100, 150)
        definir_potentiel(s, p4, 90, 100, nom="N", nature="AC", role="N")       # le conducteur bleu (rôle N) lui est réservé
        definir_potentiel(s, p4, 100, 100, nom="PE", nature="AC", role="PE")
        poser_cable(s, p4, w1, 50, 115, 110, 105)                            # trait oblique en travers des cinq liaisons
        affectes = affecter_conducteurs(s, w1)

        # Page 5 : fiche -X3 (connecteur 6 pôles + PE, paires broche mâle/femelle) entre deux paires de bornes.
        ajouter_bornes(s, x1, "acme:TB-2.5-GR", 4)                           # -X1:10 à -X1:13
        x3 = creer_fiche(s, projet, "acme:CON-HD-6PE", "-X3", STRUCTURE, libelle="Fiche du coffret")
        p5 = creer_page(s, projet, "5", "Fiche", STRUCTURE)
        for i, (haut, broche, bas) in enumerate((("10", "1", "12"), ("11", "2", "13"))):
            placer(s, p5, fonction(x1, "etage", haut), 57.5 + 20 * i, 60)    # bas en (60 + 20 i, 70)
            placer(s, p5, fonction(x3, broche, broche), 57.5 + 20 * i, 100)  # mâle en (…, 100), femelle en (…, 115)
            placer(s, p5, fonction(x1, "etage", bas), 57.5 + 20 * i, 140)    # haut en (…, 140)
        # Macro « raccordement par fiche M12 » sur le terrain (+FELD) : bornes -X5, fiche -X51 et câble -W5 (trait et
        # conducteurs compris).
        m12 = inserer_macro(s, p5, "fiche-m12", 140, 60, valeurs={"libelle": "Vanne", "longueur": "4"}, structure="=A1+FELD")
        s.flush()

        # Page 6 : module analogique -A2 du même automate, adressé à la suite de -A1 ; entrée -A1:I1 dessinée seule.
        a2 = creer_carte(s, projet, "acme:AIO-2E2S", "-A2", STRUCTURE, libelle="Module analogique", station="API1",
                         chassis="0", emplacement="2")
        modifier_point_automate(s, point_automate_par_repere(projet, "-A2:AI0"), mnemonique="Niveau_cuve", texte="Niveau de la cuve")
        # Coupleur de bus Profinet -A3 : station décentralisée du même automate, sur un second châssis ;
        # ses deux ports X1 et X2 portent le nom du bus et l'adresse de station (comme EPLAN sur le schéma).
        a3 = creer_carte(s, projet, "acme:BK-PN-8E", "-A3", STRUCTURE, libelle="Coupleur Profinet", station="API1",
                         chassis="1", emplacement="1")
        for port in ("X1", "X2"):
            modifier_point_automate(s, point_automate_par_repere(projet, f"-A3:{port}"), bus="PN1", adresse_station="3",
                                    texte="Bus Profinet de terrain")
        adresses = adresser(s, cartes(projet, "API1"))
        p6 = creer_page(s, projet, "6", "Automate", STRUCTURE)
        poser_boite_noire(s, p6, boite_automate_de(a2), 50, 60, pas=10)
        placer(s, p6, point_automate_par_repere(projet, "-A1:I1"), 145, 60)
        s.flush()

        # Page 7 : implantation du coffret +S01 à 1:5 (mm réels, depuis le coin haut gauche de la zone de dessin).
        p7 = creer_page(s, projet, "7", "Implantation du coffret", STRUCTURE, type_="implantation", echelle="1:5")
        p7.cotes = True
        ox, oy = 150, 100                                                                    # coin du coffret
        ajouter_objet_implantation(s, p7, "armoire", ox, oy, article="acme:CF-600x800")       # 600 × 800
        ajouter_objet_implantation(s, p7, "plaque", ox + 35, oy + 35, article="acme:MP-600x800")  # 530 × 730
        for y in (50, 300, 550):                                                             # goulottes horizontales
            ajouter_objet_implantation(s, p7, "goulotte", ox + 50, oy + y, longueur=500, article="acme:GT-40x60")
        for x in (50, 510):                                                                  # goulottes verticales
            ajouter_objet_implantation(s, p7, "goulotte", ox + x, oy + 90, longueur=460, vertical=True, article="acme:GT-40x60")
        r1 = ajouter_objet_implantation(s, p7, "rail", ox + 100, oy + 177.5, longueur=400, article="acme:TS35-7.5")  # axe en 195
        r2 = ajouter_objet_implantation(s, p7, "rail", ox + 100, oy + 427.5, longueur=400, article="acme:TS35-7.5")  # axe en 445
        placer_appareil(s, p7, g1, ox + 110, None, rail=r1)
        for ap in (f1, *(a for a in macro.appareils if a.identifiant == "-F2"), k1, *(a for a in macro.appareils if a.identifiant == "-K2"),
                   a1, a2):
            placer_appareil(s, p7, ap, rail=r1)                                               # à la suite sur le rail
        placer_appareil(s, p7, x1, ox + 110, None, rail=r2)                                   # -X1:1 à -X1:13
        placer_appareil(s, p7, next(a for a in macro.appareils if a.identifiant == "-X2"), rail=r2)
        placer_appareil(s, p7, x3, ox + 250, oy + 640, rotation=90)                            # fiche tournée, sous la goulotte du bas
        # Pro Panel, étape 3 : alimentation -G2 vissée sur la plaque (hors rail) : son gabarit de perçage demande quatre
        # taraudages M4 à la plaque, comme les rails (M5 tous les 250 mm) et les goulottes (Ø 5,5 tous les 300 mm).
        g2 = ajouter_appareil(s, projet, "-G2", STRUCTURE, "volta:PS-24-20", libelle="Alimentation 24 V des capteurs")
        # Dégagements propres au placement (EPLAN : Einbauabstand surchargé) : 10 mm suffisent sous la goulotte du bas.
        for q in placer_appareil(s, p7, g2, ox + 380, oy + 600):
            regler_degagements(s, q, {"haut": 10})
        # Accessoires du rail des bornes, comme EPLAN : butée, puis plaque d'extrémité et butée après la dernière borne.
        ajouter_accessoire(s, r2, "butee", ox + 100, article="acme:STOP-35")
        ajouter_accessoire(s, r2, "plaque_extremite", article="acme:EP-2.5")
        ajouter_accessoire(s, r2, "butee", article="acme:STOP-35")
        # Entrée de câble EC1 (presse-étoupe M20) en bas de la plaque : le câble du capteur -W1, vers le terrain, y entre
        # dans le coffret ; le routage le mène des bornes -X1 jusque-là, 10 m hors du coffret s'y ajoutent.
        ajouter_objet_implantation(s, p7, "entree_cable", ox + 518, oy + 690, article="acme:PG-M20")
        from tableau.db.depot_cables import modifier_cable

        modifier_cable(s, w1, entree="EC1", longueur_exterieure=10)
        s.flush()
        implantation = controler_implantation(s, projet)
        assert not [c for c in implantation if c.regle not in ("implantation.non_place", "implantation.usinage_sans_gabarit")], implantation
        n_places, n_objets = len(p7.placements_implantation), len(p7.objets_implantation)
        n_accessoires = len(p7.accessoires_implantation)

        # Pages 7.1 et 7.2 : la porte du coffret et son côté gauche, comme les vues d'une armoire dans EPLAN. La
        # porte prend la largeur et la hauteur du coffret (son article, sans le recompter) ; le voyant -P1 et le
        # bouton -S1 (articles `fixation: porte`) y sont placés sur leurs découpes. Le côté gauche montre le
        # coffret en profondeur × hauteur et le relais -K1 par sa profondeur.
        p1 = ajouter_appareil(s, projet, "-P1", STRUCTURE, "volta:LED-22-GN", libelle="Sous tension")
        s1 = ajouter_appareil(s, projet, "-S1", STRUCTURE, "volta:PB-22-NO", libelle="Marche")
        p71 = creer_page(s, projet, "7.1", "Porte du coffret", STRUCTURE, type_="implantation", echelle="1:5", vue="porte")
        p71.cotes = True
        ajouter_objet_implantation(s, p71, "porte", ox, oy)                                   # 600 × 800, du coffret
        for i, ap in enumerate((p1, s1)):  # 30 × 30 ; leur gabarit de perçage donne la découpe ronde de 22,5 mm
            placer_appareil(s, p71, ap, ox + 250 + 70 * i, oy + 200)
        # Découpes posées à la main (Pro Panel, étape 3) : grille de ventilation 92 × 92 sur la porte, presse-étoupe
        # M20 (Ø 20,5) sur la paroi gauche, en bas.
        ajouter_objet_implantation(s, p71, "decoupe", ox + 254, oy + 600, largeur=92, hauteur=92)
        # Pro Panel, finitions : fenêtre d'afficheur découpée en contour libre (pentagone, sommets depuis son coin haut
        # gauche) et zone interdite au perçage Z1 sur le renfort horizontal de la porte (aucun usinage n'y tombe).
        ajouter_objet_implantation(s, p71, "decoupe", ox + 150, oy + 330, forme="contour",
                                   points="0,0; 140,0; 140,60; 100,90; 0,90")
        ajouter_objet_implantation(s, p71, "zone_interdite", ox + 40, oy + 470, largeur=520, hauteur=40)
        p72 = creer_page(s, projet, "7.2", "Côté gauche du coffret", STRUCTURE, type_="implantation", echelle="1:5", vue="gauche")
        ajouter_objet_implantation(s, p72, "armoire", ox, oy)                                 # 300 × 800 (profondeur)
        # 70 × 90 (profondeur du relais), à 12 mm du fond comme sur la face (paroi 1,5, plaque 3, rail 7,5 : modèle 3D)
        placer_appareil(s, p72, k1, ox + 12, oy + 150)
        ajouter_objet_implantation(s, p72, "decoupe", ox + 140, oy + 740, largeur=20.5, forme="ronde")
        s.flush()
        implantation = controler_implantation(s, projet)
        assert not [c for c in implantation if c.regle not in ("implantation.non_place", "implantation.usinage_sans_gabarit")], implantation
        from tableau.db.depot_usinage import calculer as calculer_usinages

        usinages = {pc.code: len(pc.usinages) for pc in calculer_usinages(s, p7).pieces}

        # Page 8 : vue d'ensemble automate de -A1 (SPS-Übersicht) : tous ses points avec adresse, mnémonique et
        # texte de fonction, renvoyant à la page où chacun est câblé (et réciproquement).
        p8 = creer_page(s, projet, "8", "Vue d'ensemble -A1", STRUCTURE, type_="vue_ensemble")
        vue = poser_vue_ensemble(s, a1, p8)
        s.flush()

        # Page 9 : schéma unifilaire. Le départ moteur -F3 (disjoncteur 3P) y tient en un trait, avec le
        # nombre de conducteurs sur la barre oblique ; ses trois pôles sont dessinés en multipolaire sur la
        # page 3, et les deux représentations se renvoient l'une à l'autre (comme la vue d'ensemble automate).
        f3 = ajouter_appareil(s, projet, "-F3", STRUCTURE, "volta:MCB-C16-3P", libelle="Départ moteur")
        m1 = ajouter_appareil(s, projet, "-M1", "=A1+FELD", lettre="M", libelle="Moteur de ventilation")
        ajouter_bornes(s, x1, "acme:TB-2.5-GR", 3)                            # -X1:14 à -X1:16
        for i, borne in enumerate(("14", "15", "16")):
            placer(s, p3, fonction(x1, "etage", borne), 157.5 + 20 * i, 60)   # 1 en (160 + 20 i, 60), 2 en (…, 70)
            placer(s, p3, fonction(f3, f"pole-{i + 1}"), 160 + 20 * i, 90)    # entrée en (…, 90), sortie en (…, 110)
        poser_boite_noire(s, p3, fonction_principale(m1), 150, 140, pas=20, designations=["U", "V", "W"])
        p9 = creer_page(s, projet, "9", "Unifilaire", STRUCTURE, type_="unifilaire")
        unifilaire = placer(s, p9, fonction(f3, "pole-1"), 80, 80)            # symbole unifilaire : 3 conducteurs
        placer(s, p9, fonction(g1, "sortie"), 70, 40, conducteurs=2)          # alimentation : + et -
        # Dessin libre (graphique d'EPLAN) : une légende, posée ici sur la page unifilaire.
        ajouter_objet(s, p9, "rectangle", 150, 40, largeur=90, hauteur=45, style="tirets")
        ajouter_objet(s, p9, "texte", 155, 50, "Légende")
        ajouter_objet(s, p9, "ligne", 155, 60, x2=175, y2=60, epaisseur=0.7)
        ajouter_objet(s, p9, "texte", 180, 61, "départ de puissance")
        ajouter_objet(s, p9, "cercle", 155, 65, largeur=10)
        ajouter_objet(s, p9, "texte", 180, 71, "appareil de terrain")
        ajouter_objet(s, p9, "polyligne", 155, 80, points=[(165, 75), (175, 80)], style="mixte")
        ajouter_objet(s, p9, "texte", 180, 81, "liaison de principe")

        # Renvoi de paire (Paarverweis) : la bobine de -K1 dessinée une seconde fois, page 2, près de son contact.
        paire_k1 = placer(s, p2, fonction(k1, "bobine"), 150, 110, type_representation="paire")
        # Fiches de plusieurs appareils : la fiche M12 mâle -X6 enfichée dans la fiche femelle -X7 (page 5).
        x6 = creer_fiche(s, projet, "acme:CON-M12-4M", "-X6", STRUCTURE, libelle="Fiche de la vanne")
        x7 = creer_fiche(s, projet, "acme:CON-M12-4F", "-X7", STRUCTURE, libelle="Embase du coffret")
        apparier_fiches(s, x6, x7)
        x8 = creer_bornier(s, projet, "-X8", STRUCTURE)
        ajouter_bornes(s, x8, "acme:TB-2.5-GR", 4)
        for i in range(2):  # -X8:1 → -X6:1 mâle | -X7:1 femelle → -X8:3 : même potentiel par l'appariement
            placer(s, p5, fonction(x8, "etage", str(i + 1)), 217.5 + 25 * i, 150)       # bas en (220 + 25 i, 160)
            placer(s, p5, fonction(x6, str(i + 1), str(i + 1)), 217.5 + 25 * i, 180)   # mâle : raccord en haut
            placer(s, p5, fonction(x7, str(i + 1), str(i + 1)), 217.5 + 25 * i, 195)   # femelle : raccord en bas
            placer(s, p5, fonction(x8, "etage", str(i + 3)), 217.5 + 25 * i, 225)       # haut en (220 + 25 i, 225)
        # Page 10 : vue d'ensemble (Übersichtsdarstellung) du relais -K1 et de la fiche -X6 : tous leurs points,
        # chacun renvoyant à sa représentation multipolaire (et réciproquement).
        p10 = creer_page(s, projet, "10", "Vues d'ensemble", STRUCTURE, type_="vue_ensemble")
        vue_k1 = poser_vue_appareil(s, k1, p10, 40, 60, pas=10)
        poser_vue_appareil(s, x6, p10, 40, 140, pas=10)

        # Page de garde (Deckblatt) : ni grille ni schéma, les données du projet mises en page par le
        # formulaire `garde` du standard (titre, client, affaire, nombre de pages, indice, visa, logo).
        projet.proprietes = {**projet.proprietes, "client": "Client de démonstration", "affaire": "DEMO-2026"}
        p0 = creer_page(s, projet, "0", "Page de garde", STRUCTURE, type_="garde", formulaire="garde")
        s.flush()

        sc = calculer_schema(s, projet)
        # Renvois croisés unifilaire ↔ multipolaire, et contenu de la page de garde (relu du projet).
        renvois_unifilaire = [r.texte for r in sc.renvois_unifilaire.get(unifilaire.id, [])]
        conducteurs_unifilaire_f3 = conducteurs_unifilaire(unifilaire)
        garde = sc.gardes[p0.id]
        assert renvois_unifilaire and conducteurs_unifilaire_f3 == 3, (renvois_unifilaire, conducteurs_unifilaire_f3)
        assert garde["titre"].startswith("DEMO") and dict(garde["champs"])["Client"] == "Client de démonstration", garde
        renvois_vue = {pa.point.marquage: [r.texte for r in sc.renvois_point_automate.get(pa.id, [])] for pa in vue.points}
        assert renvois_vue["I0"] and renvois_vue["L+"], renvois_vue
        renvois_k1 = [r.texte for r in sc.renvois_vue_ensemble.get(vue_k1.id, [])] + [
            r.texte for pa in vue_k1.points for r in sc.renvois_vue_ensemble.get(pa.id, [])]
        renvois_paire = [r.texte for r in sc.renvois_paire.get(paire_k1.id, [])]
        assert len(renvois_k1) == 2 and renvois_paire, (renvois_k1, renvois_paire)
        p_x8 = {sc.potentiel_point(fonction(x8, "etage", b).points[0].id).numero for b in ("1", "3")}
        assert len(p_x8) == 1, p_x8
        n_liaisons = sum(len(v) for v in sc.segments.values())
        potentiels = [p.libelle for p in sc.resultat.potentiels]
        assert n_liaisons >= 8, f"autoconnecting : {n_liaisons} liaisons seulement"
        assert any("+24VDC" in (x or "") for x in potentiels), potentiels
        cles = {c.cle for c in sc.resultat.connexions}
        assert {("=A1+S01-K1:A2", "=A1+S01-A1:M"), ("=A1+S01-X1:2", "=A1+S01-A1:I0")} <= cles, cles
        assert ("=A1+S01-X2:1", "=A1+S01-K2:A1") in cles and len(macro.renumerotations) == 3, (cles, macro.renumerotations)
        conducteurs = {c.b.designation: c.conducteur for c in sc.resultat.connexions if c.cable == w1.repere}
        assert len(affectes) == 5 and conducteurs["=A1+FELD-B1:PE"] == "GNYE", conducteurs
        assert ("=A1+S01-X3:1", "=A1+S01-X1:12") in cles, cles
        fiche_m12 = {c.b.designation: f"{c.cable}:{c.conducteur}" for c in sc.resultat.connexions if c.b.appareil == "=A1+FELD-X51"}
        assert sorted(fiche_m12.values()) == [f"=A1+FELD-W5:{i}" for i in (1, 2, 3)], fiche_m12
        assert [f.adresse for f in (point_automate_par_repere(projet, r) for r in ("-A1:I3", "-A1:Q1", "-A2:AI1", "-A2:AO0"))] == [
            "%I0.3", "%Q0.1", "%IW4", "%QW2"], adresses
        assert not [c for c in sc.constats if c.regle in ("automate.adresse_doublon", "automate.type_signal",
                                                          "automate.emplacement_doublon", "automate.station_doublon")], sc.constats
        # Topologie de bus (navigateur de bus d'EPLAN) : la CPU -A1 est la CPU de la station API1 (ses réglages valent
        # pour la station) et porte le port maître X1 du bus PN1 (PROFINET), relié au port X1 du coupleur -A3 ; l'ordre
        # des stations se déduit de cette liaison (-A1 puis -A3).
        regler_carte(s, a1, cpu=True)
        (x1_cpu,) = ajouter_points_automate(s, a1, "bus", designations=["X1"])
        modifier_point_automate(s, x1_cpu, bus="PN1", adresse_station="192.168.0.1", systeme="profinet", maitre=True,
                                texte="Bus Profinet de terrain")
        for port, sens in (("X1", "entree"), ("X2", "sortie")):
            modifier_point_automate(s, point_automate_par_repere(projet, f"-A3:{port}"), adresse_station="192.168.0.3",
                                    systeme="profinet", sens=sens)
        relier_ports(s, x1_cpu, point_automate_par_repere(projet, "-A3:X1"))
        ordre_bus = [st["carte"] for t in topologie(projet) for st in t["stations"]]
        assert ordre_bus == ["=A1+S01-A1", "=A1+S01-A3"], ordre_bus
        bus = [f"{f.appareil.identifiant}:{f.designation} {f.bus} station {f.adresse_station}"
               for c in (a1, a3) for f in points_automate_de(c) if f.bus]

        # Rapports en pages (structure &RAP) : sommaire, nomenclature, liste de liaisons, plans de bornier, de câble et de fiche.
        for code, numero in (("sommaire", "1"), ("nomenclature", "100"), ("liste-liaisons", "200"),
                             ("plan-bornier", "300"), ("plan-cable", "400"), ("plan-fiche", "500"), ("liste-es", "600"),
                             ("liste-implantation", "700"), ("rails-goulottes", "710"), ("accessoires-rail", "720"),
                             ("fils-routes", "730"), ("plan-percage", "740"),
                             ("revisions", "800"), ("comparaison", "810")):
            ajouter_rapport(s, projet, code, numero, structure="=A1&RAP")
        rapports_generes = actualiser(s, projet)
        e_s = [f"{f.appareil.identifiant}:{f.designation} {f.adresse}" for c in cartes(projet) for f in points_automate_de(c) if f.adresse]
        # Chaque macro insérée garde son lien vers la macro du profil : `tableau macro inserees|actualiser`.
        liens = [f"{i.code} ({etat_insertion(s, i)})" for i in insertions(s, projet)]
        assert liens and all(x.endswith("(a_jour)") for x in liens), liens

        # Numérotation d'ensemble des repères (« Betriebsmittel nummerieren ») : en mode « manquants »,
        # rien à faire (aucun repère hors syntaxe ni en double) ; en mode « tout », l'aperçu montre ce que
        # la commande changerait — les repères saisis à la main restent, ceux posés par une macro non.
        manquants = numeroter_reperes(s, projet, mode="manquants", simuler=True)
        assert manquants.changements == [] and manquants.conserves, manquants.changements
        apercu = numeroter_reperes(s, projet, mode="tout", simuler=True)
        changes = {c.avant for c in apercu.changements}
        assert all(not next(a for a in projet.appareils if a.repere == r).repere_manuel for r in changes), changes
        assert not changes & set(apercu.conserves), changes
        navigateurs = (len(potentiels_du_projet(s, projet)), len(sc.cables), len(sc.fiches))

        # Schéma de vérification (Prüflaufschema) : le projet suit « etude », qui éteint les manques
        # normaux d'un schéma en cours ; « complet » les laisse tous. Puis traduction du projet par le
        # dictionnaire du profil : les libellés fr reçoivent leur de et leur en.
        from tableau.db.controles import controler_projet
        from tableau.db.depot_bibliotheque import dictionnaire_du_profil
        from tableau.db.traduction import traduire_projet

        complet = len(controler_projet(s, projet, "complet"))
        projet.schema_controle = "etude"
        s.flush()
        etude = len(controler_projet(s, projet))
        assert etude < complet, (etude, complet)
        dico = dictionnaire_du_profil(s, projet.profil)
        traduction = traduire_projet(s, projet, dico)
        assert traduction.traduits, traduction.resume()
        libelle_k1 = dict(k1.libelle)

        # Révision : une première édition est **figée** (elle garde l'instantané du projet), puis le
        # projet est modifié — texte ajouté sur la page 2, libellé du relais -K1 changé, bornes
        # ajoutées au bornier. Comme dans EPLAN, ces modifications laissent leurs **nuages de
        # révision** sur les pages, avec l'indice de la révision ouverte, jusqu'à ce que l'indice
        # suivant soit figé. Le rapport « comparaison » les liste en page.
        from tableau.db.depot_projets import figer_revision, modifier_appareil, nouvelle_revision
        from tableau.db.nuages import nuages_du_projet

        r1 = nouvelle_revision(s, projet, "Première édition", "validation")
        figer_revision(s, r1)
        r2 = nouvelle_revision(s, projet, "Signalisation du défaut", "validation")
        ajouter_objet(s, p2, "texte", 120, 200, "Signalisation du défaut (à câbler)")
        modifier_appareil(s, k1, libelle="Relais de commande et de signalisation")
        ajouter_bornes(s, x1, "acme:TB-2.5-GR", 2)                            # -X1:17 et -X1:18
        placer(s, p2, fonction(x1, "etage", "17"), 117.5, 150)
        s.flush()
        # Pro Panel, étape 2 : routage des fils du coffret dans les goulottes (plus court chemin, réserve de 100 mm à
        # chaque bout), avec un chemin de routage posé à la main entre la goulotte du milieu et celle du bas ;
        # longueurs et chemins mémorisés : liste de liaisons, liste des fils routés (page 730), vue 3D.
        from tableau.db.depot_routage import router

        ajouter_objet_implantation(s, p7, "chemin", ox + 417, oy + 340, longueur=210, vertical=True)   # C1
        routage = router(s, p7)
        fils_routes = [f for f in routage.fils if f["statut"] == "route"]
        assert len(fils_routes) >= 10, [(f["de"], f["vers"], f["statut"]) for f in routage.fils]
        nuages = nuages_du_projet(s, projet)
        assert p2.id in nuages and nuages[p2.id]["zones"], nuages
        rapports_generes = actualiser(s, projet)
        indice_nuages = nuages[p2.id]["indice"]
        n_nuages = sum(len(n["zones"]) for n in nuages.values())
        pages_nuagees = len(nuages)

        # Utilisateurs, rôles et verrous (modèle §9) : `demo` administre, `paul` dessine, `lea` lit.
        # La page 3 est verrouillée par `paul` : ouverte avec `--acteur demo`, l'éditeur la montre en
        # lecture seule, au nom de son détenteur (comme EPLAN).
        from tableau.db.acces import creer_utilisateur
        from tableau.db.verrous import prendre

        creer_utilisateur(s, "demo", "Démo Démo", "DM", roles=["administrateur", "responsable"])
        creer_utilisateur(s, "paul", "Paul Projeteur", "PP", roles=["projeteur"])
        creer_utilisateur(s, "lea", "Léa Lectrice", "LL", roles=["lecteur"])
        verrou = prendre(s, p3, "paul", note="macro en cours de reprise")
        s.commit()
    print(f"base de démonstration écrite : {chemin}")
    print(f"  {n_liaisons} liaisons, potentiels : {', '.join(str(x) for x in potentiels)}")
    print(f"  {macro.resume()}")
    print(f"  {m12.resume()}")
    print("  macros insérées (lien gardé) : " + ", ".join(liens))
    print("  automate API1 : " + ", ".join(e_s))
    print("  bus de terrain : " + ", ".join(bus))
    print("  vue d'ensemble -A1 (page 8) : " + ", ".join(f"{d} → {', '.join(r) or '-'}" for d, r in renvois_vue.items()))
    print(f"  unifilaire (page 9) : -F3 en un trait, {conducteurs_unifilaire_f3} conducteurs, renvoi vers "
          + ", ".join(renvois_unifilaire))
    print("  vue d'ensemble -K1 (page 10) : " + ", ".join(renvois_k1) + " ; renvoi de paire de la bobine (page 2) → "
          + ", ".join(renvois_paire) + " ; fiches appariées -X6 = -X7 (page 5)")
    print(f"  page de garde (page 0) : « {garde['titre']} », " + ", ".join(f"{c} : {v}" for c, v in garde["champs"]))
    print(f"  implantation (page 7, 1:5) : {n_places} appareil(s) placé(s), {n_objets} objet(s) (coffret, plaque, goulottes, rails), "
          f"{n_accessoires} accessoire(s) de rail ; porte (page 7.1) : voyant -P1 et bouton -S1 (découpes de leur gabarit de perçage), grille de ventilation, "
          "fenêtre en contour libre, zone interdite Z1 ; "
          "côté gauche (page 7.2)")
    print("  usinages (Pro Panel, étape 3) : " + ", ".join(f"{c} {n}" for c, n in usinages.items()))
    print(f"  routage des fils (page 7) : {len(fils_routes)} fil(s) routé(s) sur {len(routage.fils)}, "
          f"{sum(f['longueur'] for f in fils_routes) / 1000:.2f} m, chemin de routage C1 ; "
          + ", ".join(f"{x['designation']} {x['taux']:g} %" for x in routage.remplissage if x["taux"] is not None))
    print("  câble -W1 : " + ", ".join(f"{d} → {c}" for d, c in sorted(conducteurs.items())))
    print("  rapports : " + ", ".join(f"{k.split(':', 1)[1]} ({n} p.)" for k, n in rapports_generes.items()))
    print(f"  numérotation des repères (aperçu) : rien à attribuer, {len(apercu.changements)} repère(s) changerai(en)t "
          f"en mode « tout », {len(apercu.conserves)} conservé(s) (posés à la main)")
    print("  navigateurs : {} potentiel(s), {} câble(s), {} fiche(s)".format(*navigateurs))
    print(f"  schéma de contrôle : « complet » → {complet} constat(s), « etude » (celui du projet) → {etude}")
    print(f"  traduction : {traduction.resume()} ; -K1 → " + ", ".join(f"{l} : {v}" for l, v in sorted(libelle_k1.items())))
    print(f"  révisions : {r1.indice} figée, {r2.indice or 'en cours'} ouverte ; nuages de révision : "
          f"{n_nuages} zone(s) sur {pages_nuagees} page(s), indice {indice_nuages}")
    print(f"  utilisateurs : demo (administrateur), paul (projeteur), lea (lecteur) ; page 3 verrouillée "
          f"par {verrou.detenteur} jusqu'à {verrou.expire_le:%H:%M} (UTC)")


if __name__ == "__main__":
    cible = sys.argv[1] if len(sys.argv) > 1 else "demo.db"
    if "://" not in cible and Path(cible).exists():
        sys.exit(f"{cible} existe déjà : la démonstration se crée dans une base neuve. "
                 f"Supprimez ce fichier ou donnez un autre nom (ex. demo-2.db).")
    main(cible)
