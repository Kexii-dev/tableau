"""Moteur de standard : applique un standard chargé et contrôle sa cohérence."""

from __future__ import annotations

from collections.abc import Iterable

from tableau.constats import Constat, Gravite, avertissement, erreur, et, msg
from tableau.expressions import verifier as verifier_expression
from tableau.expressions import verifier_valeur
from tableau.regles import CATALOGUE, NON_REGLABLES
from tableau.standard.conducteurs import ReglesConducteurs
from tableau.standard.gabarit import ErreurGabarit, Gabarit
from tableau.standard.reperage import Reperage
from tableau.standard.revision import ErreurIndice, Indices
from tableau.standard.schema import (
    JETONS_NUMEROTATION,
    JETONS_REPERE,
    FormatAdresse,
    Profil,
    SchemaControle,
    Standard,
    SystemeBus,
    Textes,
)

FORMAT_CEI = FormatAdresse(code="cei", libelle={"fr": "CEI 61131-3", "de": "IEC 61131-3", "en": "IEC 61131-3"})
"""Format d'adresse d'automate quand le standard n'en donne aucun : `%I0.0`, `%Q0.0`, `%IW0`, `%QW0`."""
CHAMPS_FORMAT = ("entree_tor", "sortie_tor", "entree_analogique", "sortie_analogique")


def _sb(code: str, fr: str, adresse: str = "entier", minimum: int = 0, maximum: int = 65535, suffixes=(),
        ethernet: bool = False) -> SystemeBus:
    return SystemeBus(code=code, libelle={"fr": fr, "de": fr, "en": fr}, adresse=adresse, minimum=minimum, maximum=maximum,
                      suffixes=list(suffixes), ethernet=ethernet)


SYSTEMES_BUS: tuple[SystemeBus, ...] = (
    _sb("profinet", "PROFINET", "ip", ethernet=True),
    _sb("ethernet", "Ethernet", "ip", ethernet=True),
    _sb("ethercat", "EtherCAT", minimum=1, maximum=65535, ethernet=True),
    _sb("ethernet_ip", "EtherNet/IP", "ip", ethernet=True),
    _sb("modbus_tcp", "Modbus TCP", "ip", ethernet=True),
    _sb("profibus", "PROFIBUS DP", minimum=0, maximum=126),
    _sb("modbus_rtu", "Modbus RTU", minimum=1, maximum=247),
    _sb("canopen", "CANopen", minimum=1, maximum=127),
    _sb("devicenet", "DeviceNet", minimum=0, maximum=63),
    _sb("asi", "AS-Interface", minimum=1, maximum=31, suffixes=("A", "B")),
    _sb("iolink", "IO-Link", minimum=1, maximum=16),
)
"""Systèmes de bus du noyau et plage d'adresse de station de chacun (PROFIBUS : 0 à 126 ; AS-i : 1 à 31, A/B en
adressage étendu ; Modbus RTU : 1 à 247 ; CANopen : 1 à 127 ; DeviceNet : 0 à 63 ; IO-Link : numéro de port du
maître ; réseaux Ethernet : adresse IP). Le standard les complète ou les remplace (`automates.systemes_bus`)."""

# Entités dont un champ de cartouche peut tirer sa valeur.
SOURCES_CARTOUCHE = {"organisation", "projet", "revision", "visa", "page", "structure"}


def code_systeme_bus(texte: str) -> str:
    """`PROFINET` → `profinet`, `AS-i` → `asi`, `Modbus TCP` → `modbus_tcp`, `EtherNet/IP` → `ethernet_ip`."""
    import re

    t = re.sub(r"[\s/]+", "_", texte.strip().casefold())
    t = t.replace("-", "")
    return {"as_i": "asi", "as_interface": "asi", "asinterface": "asi", "io_link": "iolink", "profibus_dp": "profibus",
            "ethernetip": "ethernet_ip", "pn": "profinet", "pb": "profibus"}.get(t, t)


def adresse_station_valide(systeme: SystemeBus, adresse: str) -> bool:
    """L'adresse de station d'un port est-elle dans la plage de son système de bus ?"""
    import ipaddress
    import re

    a = adresse.strip()
    if systeme.adresse == "texte":
        return bool(a)
    if systeme.adresse == "ip":
        try:
            ipaddress.ip_address(a)
            return True
        except ValueError:
            return False
    m = re.fullmatch(r"(\d+)\s*([A-Za-z]*)", a)
    if m is None or (m.group(2) and m.group(2).upper() not in {x.upper() for x in systeme.suffixes}):
        return False
    return systeme.minimum <= int(m.group(1)) <= systeme.maximum


class Controles:
    """Schéma de vérification appliqué à des constats (« Prüflaufschema » d'EPLAN).

    Sans schéma, rien ne change : chaque constat garde la gravité qu'il porte. Avec un schéma,
    une règle désactivée n'est pas émise et une gravité réglée remplace la gravité d'origine.
    Les règles de `tableau.regles.NON_REGLABLES` passent toujours : un schéma fautif ne peut pas
    se taire lui-même.

    Chaque règle a aussi son **mode** : vérifiée hors ligne (au contrôle du projet, par défaut), en
    ligne (à chaque saisie, `tableau.db.en_ligne`) ou les deux. Une règle absente du schéma n'est
    vérifiée que hors ligne."""

    def __init__(self, schema: SchemaControle | None = None) -> None:
        self.schema = schema
        self.code = schema.code if schema is not None else None
        self.reglages = {r.code: r for r in schema.regles} if schema is not None else {}
        self.regles_en_ligne = frozenset(
            r.code for r in self.reglages.values()
            if r.actif and "en_ligne" in r.mode and r.code in CATALOGUE and CATALOGUE[r.code].en_ligne
        )
        """Règles vérifiées à la saisie : actives, déclarées en ligne et vérifiables en ligne."""

    def gravite(self, regle: str, emise: Gravite) -> Gravite | None:
        """Gravité à donner au constat, ou `None` si la règle est désactivée."""
        r = self.reglages.get(regle)
        if r is None or regle in NON_REGLABLES:
            return emise
        if not r.actif:
            return None
        return r.gravite or emise

    def actif(self, regle: str) -> bool:
        return self.gravite(regle, Gravite.INFO) is not None

    def dans_le_mode(self, regle: str, mode: str) -> bool:
        """La règle est-elle vérifiée dans ce mode (`hors_ligne` ou `en_ligne`) ?"""
        if mode == "en_ligne":
            return regle in self.regles_en_ligne
        r = self.reglages.get(regle)
        return r is None or regle in NON_REGLABLES or "hors_ligne" in r.mode

    def appliquer(self, constats: Iterable[Constat], mode: str | None = "hors_ligne") -> list[Constat]:
        """Constats retenus, à leur gravité réglée. `mode` ne garde que les règles vérifiées dans ce
        mode (`hors_ligne` : contrôle du projet ; `en_ligne` : saisie) ; `None` ne trie pas par mode
        (refus d'une saisie qui contrôle déjà ses propres erreurs, comme celle d'un repère)."""
        retenus: list[Constat] = []
        for c in constats:
            if mode is not None and not self.dans_le_mode(c.regle, mode):
                continue
            g = self.gravite(c.regle, c.gravite)
            if g is None:
                continue
            retenus.append(c if g is c.gravite else Constat(g, c.regle, c.message, c.objet))
        return retenus


class MoteurStandard:
    def __init__(self, standard: Standard, langues: Iterable[str] = ()) -> None:
        self.standard = standard
        self.langues = list(langues)
        self.reperage = Reperage(standard.reperage, standard.lettres)
        self.conducteurs = ReglesConducteurs(standard.conducteurs)
        self.gabarit_potentiel = Gabarit(standard.potentiel.gabarit)
        self.numerotation_reperes = standard.numerotation_reperes
        self.numerotation_liaisons = standard.liaisons.numerotation
        self.gabarit_liaison = Gabarit(self.numerotation_liaisons.gabarit_effectif)
        self.indices = Indices(standard.revision)
        self.schemas_controle = {c.code: c for c in standard.controles}

    @classmethod
    def depuis_profil(cls, profil: Profil) -> MoteurStandard:
        return cls(profil.standard, profil.organisation.langues)

    def controles(self, code: str | None = None) -> Controles:
        """Schéma de contrôle `code`, sinon celui du standard (`controle_defaut`), sinon aucun.

        Un code inconnu lève `ValueError` : l'appelant décide d'en faire un constat ou non."""
        voulu = code if code is not None else self.standard.controle_defaut
        if voulu is None:
            return Controles()
        schema = self.schemas_controle.get(voulu)
        if schema is None:
            connus = ", ".join(sorted(self.schemas_controle)) or "aucun"
            raise ValueError(f"schéma de contrôle inconnu : {voulu!r} (schémas : {connus})")
        return Controles(schema)

    def controles_tolerant(self, code: str | None = None) -> tuple[Controles, list[Constat]]:
        """Comme `controles`, mais un code inconnu donne un constat et le schéma par défaut."""
        try:
            return self.controles(code), []
        except ValueError as exc:
            try:
                return self.controles(), [erreur("controles.schema", str(exc))]
            except ValueError as exc2:
                return Controles(), [erreur("controles.schema", str(exc2))]

    def format_adresse(self, code: str | None = None) -> FormatAdresse:
        """Format d'adresse d'automate `code`, sinon celui du standard, sinon le premier, sinon CEI 61131-3."""
        a = self.standard.automates
        formats = {f.code: f for f in a.formats}
        if code is not None:
            if code in formats:
                return formats[code]
            if code == FORMAT_CEI.code and not formats:
                return FORMAT_CEI
            raise ValueError(f"format d'adresse inconnu : {code!r} (formats : {', '.join(formats) or FORMAT_CEI.code})")
        if a.format is not None and a.format in formats:
            return formats[a.format]
        return a.formats[0] if a.formats else FORMAT_CEI

    def systemes_bus(self) -> dict[str, SystemeBus]:
        """Systèmes de bus connus : ceux du noyau, complétés ou remplacés par ceux du standard."""
        return {**{x.code: x for x in SYSTEMES_BUS}, **{x.code: x for x in self.standard.automates.systemes_bus}}

    def systeme_bus(self, code: str) -> SystemeBus:
        """Système de bus `code` (casse et tirets indifférents : `PROFINET`, `AS-i` → `asi`)."""
        systemes = self.systemes_bus()
        cle = code_systeme_bus(code)
        if cle not in systemes:
            raise ValueError(f"système de bus inconnu : {code!r} ({', '.join(systemes)})")
        return systemes[cle]

    def nom_potentiel(self, tension: str, source: str) -> str:
        """Par exemple `+24VDC` et `-F1` → `+24VDC -F1` (selon le gabarit du standard)."""
        return self.gabarit_potentiel.formater({"tension": tension, "source": source})


def verifier_profil(profil: Profil) -> list[Constat]:
    """Contrôles de cohérence d'un standard. Une erreur bloque sa publication."""
    constats: list[Constat] = []
    s = profil.standard
    try:
        moteur = MoteurStandard.depuis_profil(profil)
    except (ErreurGabarit, ErreurIndice, ValueError) as exc:
        return [erreur("standard.chargement", str(exc))]

    constats += _verifier_doublons(msg("standard.quoi.lettres"), [l.lettre for l in s.lettres])
    constats += _verifier_reperage(moteur)
    constats += _verifier_categories(s)
    constats += _verifier_conducteurs(moteur)
    constats += _verifier_potentiel(moteur)
    constats += _verifier_liaisons(moteur)
    constats += _verifier_revision(moteur)
    constats += _verifier_cartouches(s)
    constats += _verifier_exports(s)
    constats += _verifier_formulaires(s)
    constats += _verifier_automates(s)
    constats += _verifier_doublons(msg("standard.quoi.visas"), [v.code for v in s.revision.visas])
    constats += _verifier_traductions(profil)
    constats += _verifier_controles(s)
    return moteur.controles_tolerant()[0].appliquer(constats)


def _verifier_controles(s: Standard) -> list[Constat]:
    """Cohérence des schémas de vérification : codes uniques, règles connues du catalogue, mode en ligne
    réservé aux règles que le catalogue dit vérifiables en ligne."""
    c: list[Constat] = _verifier_doublons(msg("standard.quoi.schemas_controle"), [x.code for x in s.controles])
    codes = {x.code for x in s.controles}
    if s.controle_defaut is not None and s.controle_defaut not in codes:
        c.append(erreur("controles.schema",
                        msg("controles.schema", controle_defaut=s.controle_defaut, valeur=sorted(codes) or msg("commun.aucun"))))
    for schema in s.controles:
        vus: set[str] = set()
        for r in schema.regles:
            if r.code not in CATALOGUE:
                c.append(erreur("controles.regle", msg("controles.regle.regle_inconnue", code=r.code), schema.code))
            elif r.code in NON_REGLABLES and (not r.actif or r.gravite is not None):
                c.append(avertissement("controles.regle",
                                       msg("controles.regle.regle_non", code=r.code), schema.code))
            elif "en_ligne" in r.mode and not CATALOGUE[r.code].en_ligne:
                c.append(erreur("controles.regle", msg("controles.regle.regle_non_verifiable", code=r.code), schema.code))
            if r.code in vus:
                c.append(erreur("controles.regle", msg("controles.regle.regle_reglee", code=r.code), schema.code))
            vus.add(r.code)
    return c


def _verifier_doublons(quoi: str, codes: list[str]) -> list[Constat]:
    doublons = sorted({c for c in codes if codes.count(c) > 1})
    return [erreur("standard.doublon", msg("standard.doublon", quoi=quoi), c) for c in doublons]


def _verifier_reperage(m: MoteurStandard) -> list[Constat]:
    r = m.standard.reperage
    c: list[Constat] = []
    jetons = m.reperage.gabarit_produit.jetons_obligatoires
    if not {"lettre", "n"} <= jetons:
        c.append(erreur("reperage.syntaxe", msg("reperage.syntaxe.syntaxe_produit")))
    if not r.syntaxe_produit.startswith(r.prefixes.produit):
        c.append(avertissement("reperage.syntaxe", msg("reperage.syntaxe.syntaxe_produit_commence", produit=r.prefixes.produit)))
    if not {"folio", "colonne"} <= m.reperage.gabarit_renvoi.jetons_obligatoires:
        c.append(erreur("reperage.renvoi", msg("reperage.renvoi")))
    for code, g in m.reperage.anciennes.items():
        if not {"lettre", "n"} <= g.jetons_obligatoires:
            c.append(erreur("reperage.ancienne", msg("reperage.ancienne", code=code)))
    if r.politique_deplacement == "renumerote" and "blatt" not in jetons and "folio" not in jetons:
        c.append(avertissement("reperage.deplacement", msg("reperage.deplacement")))
    c += _verifier_exemples("reperage", m.reperage.verifier, r.exemples_valides, r.exemples_invalides)
    c += _verifier_numerotation_reperes(m)
    return c


JETONS_FOLIO = ("blatt", "seite", "folio")


def _verifier_numerotation_reperes(m: MoteurStandard) -> list[Constat]:
    """Numérotation d'ensemble des repères (« Betriebsmittel nummerieren » d'EPLAN)."""
    n = m.numerotation_reperes
    c: list[Constat] = []
    jetons = set(m.reperage.gabarit_produit.jetons)
    inconnus = jetons - JETONS_REPERE
    if inconnus:
        c.append(erreur("reperage.syntaxe", msg("reperage.syntaxe.jetons_inconnus", liste=sorted(inconnus), liste2=', '.join(sorted(JETONS_REPERE)))))
    lettres = {l.lettre for l in m.standard.lettres}
    for lettre in n.exclure_lettres:
        if lettre not in lettres:
            c.append(avertissement("numerotation_reperes.lettre", msg("numerotation_reperes.lettre.lettre_absente"), lettre))
    if n.ordre == "page" and not (set(JETONS_FOLIO) & jetons):
        c.append(avertissement("numerotation_reperes.ordre",
                               msg("numerotation_reperes.ordre.numerotation_page")))
    if n.ordre != "lecture" and m.reperage.regle.portee_unicite == "projet" and not (set(JETONS_FOLIO) & jetons):
        c.append(avertissement("numerotation_reperes.ordre",
                               msg("numerotation_reperes.ordre.numerotation_avec", ordre=n.ordre)))
    return c


def _verifier_categories(s: Standard) -> list[Constat]:
    vues: dict[str, str] = {}
    c: list[Constat] = []
    for l in s.lettres:
        for cat in l.categories_articles:
            if cat in vues and vues[cat] != l.lettre:
                c.append(erreur("lettres.categorie", msg("lettres.categorie", vues=vues[cat], lettre=l.lettre), cat))
            vues.setdefault(cat, l.lettre)
    return c


def _verifier_conducteurs(m: MoteurStandard) -> list[Constat]:
    cond = m.standard.conducteurs
    c: list[Constat] = []
    for r in cond.regles:
        if r.couleur not in m.conducteurs.couleurs:
            c.append(erreur("conducteurs.couleur", msg("conducteurs.couleur", couleur=r.couleur), f"{r.nature}/{r.role}"))
    cles = [f"{r.nature}/{r.role}" for r in cond.regles]
    c += _verifier_doublons(msg("standard.quoi.regles_conducteur"), cles)
    for nature in ("AC", "DC"):
        ordres = [str(r.ordre) for r in cond.regles if r.nature == nature]
        doublons = sorted({o for o in ordres if ordres.count(o) > 1})
        c += [erreur("conducteurs.ordre", msg("conducteurs.ordre.ordre_attribue", o=o, nature=nature)) for o in doublons]
        if ordres and nature not in cond.sections:
            c.append(avertissement("conducteurs.section", msg("conducteurs.section.aucune_regle", nature=nature)))
    for nature, regle in cond.sections.items():
        if regle.formule is not None:
            for p in verifier_expression(regle.formule, {"I"}, {"ceil_norm"}):
                c.append(erreur("conducteurs.section", p, nature))
        if regle.table is not None:
            paliers = regle.table
            if any(a.i_max >= b.i_max or a.section > b.section for a, b in zip(paliers, paliers[1:])):
                c.append(erreur("conducteurs.section", msg("conducteurs.section.table_non"), nature))
    return c


def _verifier_potentiel(m: MoteurStandard) -> list[Constat]:
    inconnus = set(m.gabarit_potentiel.jetons) - {"tension", "source"}
    if inconnus:
        return [erreur("potentiel.gabarit", msg("potentiel.gabarit", liste=sorted(inconnus)))]
    return []


def _verifier_liaisons(m: MoteurStandard) -> list[Constat]:
    c: list[Constat] = []
    for g in m.numerotation_liaisons.formats():
        c += _verifier_format(g, Gabarit(g.gabarit_effectif))
    return list(dict.fromkeys(c))


def _verifier_format(r, gabarit: Gabarit) -> list[Constat]:
    """Un format de numérotation des liaisons (le format général ou celui d'un groupe de formats)."""
    jetons = set(gabarit.jetons)
    inconnus = jetons - JETONS_NUMEROTATION
    if inconnus:
        return [erreur("liaisons.gabarit", msg("liaisons.gabarit.jetons_inconnus",
                                               liste=sorted(inconnus), liste2=', '.join(sorted(JETONS_NUMEROTATION))))]
    c: list[Constat] = []
    obligatoires = gabarit.jetons_obligatoires
    if r.type == "depart_arrivee":
        if "n" not in obligatoires and not ({"depart", "depart_point"} & obligatoires and {"arrivee", "arrivee_point"} & obligatoires):
            c.append(avertissement("liaisons.gabarit", msg("liaisons.gabarit.numerotation_depart")))
    elif r.type != "potentiel" and "n" not in obligatoires:
        c.append(avertissement("liaisons.gabarit", msg("liaisons.gabarit.numerotation_jeton", type=r.type)))
    if r.type == "potentiel" and not ({"n", "potentiel"} & obligatoires):
        c.append(avertissement("liaisons.gabarit", msg("liaisons.gabarit.numerotation_potentiel")))
    if r.type == "page_colonne" and not {"page", "colonne"} <= jetons:
        c.append(avertissement("liaisons.gabarit", msg("liaisons.gabarit.numerotation_page")))
    manquants = [k for k in r.remise_a_zero if k not in jetons]
    if manquants and r.type != "page_colonne":
        c.append(avertissement("liaisons.gabarit", msg("liaisons.gabarit.remise_a_zero", liste=", ".join(manquants))))
    return c


def _verifier_revision(m: MoteurStandard) -> list[Constat]:
    # `{mineur}` est facultatif : un format `{majeur}` seul donne les indices A, B, C des cartouches
    if "majeur" not in m.indices.gabarit.jetons_obligatoires or not m.indices.gabarit.jetons.keys() <= {"majeur", "mineur"}:
        return [erreur("revision.format", msg("revision.format"))]
    return []


def _verifier_cartouches(s: Standard) -> list[Constat]:
    c: list[Constat] = []
    c += _verifier_doublons(msg("standard.quoi.cartouches"), [g.code for g in s.cartouches])
    for g in s.cartouches:
        for champ in g.champs:
            entite = champ.source.split(".", 1)[0]
            if "." not in champ.source or entite not in SOURCES_CARTOUCHE:
                c.append(avertissement("cartouche.source", msg("cartouche.source", source=champ.source), f"{g.code}.{champ.code}"))
    return c


def _verifier_exports(s: Standard) -> list[Constat]:
    from tableau.exports.sources import SOURCES

    c: list[Constat] = _verifier_doublons(msg("standard.quoi.exports"), [g.code for g in s.exports])
    for g in s.exports:
        source = SOURCES.get(g.type)
        if source is None:
            c.append(avertissement("export.type", msg("export.type", type=g.type, liste=sorted(SOURCES)), g.code))
            continue
        racines = set(source.racines)

        def controler(expr: str | None, ou: str, noms: set[str], logique: bool = False) -> None:
            if expr is None:
                return
            for p in verifier_valeur(expr, noms):
                c.append(erreur("export.expression", msg("export.expression", ou=ou, p=p), g.code))

        controler(g.nom_fichier, "nom_fichier", racines)
        for i, f in enumerate(g.feuilles, 1):
            controler(f.nom_valeur, msg("export.ou.feuille_nom", i=i), racines)
            for cel in f.cellules:
                controler(cel.valeur, msg("export.ou.feuille_cellule", i=i, cellule=cel.cellule), racines)
            if f.tableau is not None:
                t = f.tableau
                if t.source not in source.collections:
                    c.append(erreur("export.source", msg("export.source", i=i, source=t.source, liste=sorted(source.collections)), g.code))
                controler(t.filtre, msg("export.ou.feuille_filtre", i=i), racines | {"ligne"})
                for col in t.colonnes:
                    controler(col.valeur, msg("export.ou.feuille_colonne", i=i, entete=col.entete), racines | {"ligne"})
        if "csv" in g.formats and not any(f.tableau for f in g.feuilles):
            c.append(erreur("export.csv", msg("export.csv"), g.code))
    return c


def _verifier_formulaires(s: Standard) -> list[Constat]:
    from tableau.exports.sources import SOURCES

    c: list[Constat] = _verifier_doublons(msg("standard.quoi.formulaires"), [f.code for f in s.formulaires])
    cartouches = {g.code for g in s.cartouches}
    for f in s.formulaires:
        source = SOURCES.get(f.type)
        if source is None:
            c.append(erreur("formulaire.type", msg("formulaire.type", type=f.type, liste=sorted(SOURCES)), f.code))
            continue
        if f.usage == "rapport" and f.source not in source.collections:
            c.append(erreur("formulaire.source", msg("formulaire.source", source=f.source, liste=sorted(source.collections)), f.code))
        if f.cartouche is not None and f.cartouche not in cartouches:
            c.append(erreur("formulaire.cartouche", msg("formulaire.cartouche", cartouche=f.cartouche), f.code))
        racines = set(source.racines)
        if f.usage == "garde":  # une page de garde lit le projet entier : racines et collections
            racines |= set(source.collections)
            c += [erreur("formulaire.logo", p, f.code) for p in _verifier_logo(f.logo)]
        ligne = racines | {"ligne"}
        a_controler = [(f.titre, "titre", racines | {"groupe"}), (f.filtre, "filtre", ligne), (f.groupe, "groupe", ligne)]
        a_controler += [(t, msg("formulaire.ou.tri", i=i), ligne) for i, t in enumerate(f.tri, 1)]
        a_controler += [(ch.valeur, msg("formulaire.ou.entete", libelle=ch.libelle), racines | {"groupe"}) for ch in f.entete]
        a_controler += [(col.valeur, msg("formulaire.ou.colonne", entete=col.entete), ligne) for col in f.colonnes]
        for expr, ou, noms in a_controler:
            # Une expression, ou une par langue (titre, groupe, valeur d'un champ ou d'une colonne).
            for une in ([] if expr is None else [expr] if isinstance(expr, str) else expr.values()):
                for p in verifier_valeur(une, noms):
                    c.append(erreur("formulaire.expression", msg("formulaire.expression", ou=ou, p=p), f.code))
    return c


def _verifier_logo(logo: str | None) -> list[str]:
    """Logo d'une page de garde : même règle que la géométrie d'un symbole (SVG sans script ni ressource)."""
    if not logo:
        return []
    from tableau.bibliotheque.controle import verifier_svg

    return [msg("formulaire.logo", probleme=p) for p in verifier_svg(logo)]


def _verifier_automates(s: Standard) -> list[Constat]:
    a = s.automates
    c: list[Constat] = _verifier_doublons(msg("standard.quoi.formats_adresse"), [f.code for f in a.formats])
    if a.format is not None and a.format not in {f.code for f in a.formats}:
        c.append(erreur("automates.format", msg("automates.format", format=a.format)))
    for f in a.formats:
        gabarits = {}
        for champ in CHAMPS_FORMAT:
            source = getattr(f, champ)
            try:
                g = Gabarit(source)
            except ErreurGabarit as exc:
                c.append(erreur("automates.gabarit", msg("automates.gabarit.message", champ=champ, erreur=exc), f.code))
                continue
            attendus = {"octet", "bit"} if champ.endswith("tor") else {"octet"}
            if set(g.jetons) - {"octet", "bit"}:
                c.append(erreur("automates.gabarit", msg("automates.gabarit.jetons_admis", champ=champ), f.code))
            elif not attendus <= g.jetons_obligatoires:
                c.append(erreur("automates.gabarit", msg("automates.gabarit.attendu",
                                                         champ=champ, liste=et('{' + j + '}' for j in sorted(attendus))), f.code))
            gabarits.setdefault(source, []).append(champ)
        for source, champs in gabarits.items():
            if len(champs) > 1:
                c.append(erreur("automates.gabarit", msg("automates.gabarit.meme_gabarit", liste=et(champs), source=source), f.code))
    return c


def _verifier_traductions(profil: Profil) -> list[Constat]:
    """Un avertissement par (collection, langue) : un libellé manque dans une langue du profil."""
    s = profil.standard
    collections: dict[str, list[tuple[str, Textes]]] = {
        "lettres": [(l.lettre, l.libelle) for l in s.lettres],
        "couleurs": [(c.code, c.libelle) for c in s.conducteurs.couleurs_supplementaires],
    }
    c: list[Constat] = []
    for quoi, textes in collections.items():
        for langue in profil.organisation.langues:
            manquants = [code for code, t in textes if langue not in t]
            if manquants:
                exemples = ", ".join(manquants[:5]) + ("…" if len(manquants) > 5 else "")
                c.append(avertissement("traduction", msg("traduction.libelle", quoi=quoi, n=len(manquants), langue=langue, exemples=exemples)))
    return c


def _verifier_exemples(regle: str, verifier, valides: list[str], invalides: list[str]) -> list[Constat]:
    c: list[Constat] = []
    for e in valides:
        bloquants = [x for x in verifier(e) if x.gravite is Gravite.ERREUR]
        if bloquants:
            c.append(erreur(regle, msg("moteur.exemple_valide", message=bloquants[0].message), e))
    for e in invalides:
        if not any(x.gravite is Gravite.ERREUR for x in verifier(e)):
            c.append(erreur(regle, msg("moteur.exemple_invalide"), e))
    return c
