"""Export STEP (ISO 10303-21, protocole d'application AP214 « automotive_design ») du modèle 3D d'une armoire (Pro Panel,
étape 4), écrit à la main, comme l'export STEP du montage 3D d'EPLAN Pro Panel.

Le fichier est tiré de la **scène** (`tableau.db.depot_3d.scene`), comme la visionneuse et l'export glTF ; il
s'ouvre dans les logiciels de CAO (FreeCAD, et ceux qui lisent l'AP214, comme EPLAN lui-même à l'import).

- Unité : le millimètre ; repère de la scène (x à droite, y en haut, z vers l'avant), porte **fermée**.
- Chaque objet est une **pièce** (`PRODUCT`) nommée par son repère (`-K1`) ou sa désignation (`P1`, `R1`), l'article en
  description ; sa forme est un **solide B-rep** (`MANIFOLD_SOLID_BREP`) parallélépipédique en faces planes, dans son
  propre repère (coin en 0), posé dans l'assemblage de l'armoire par une transformation
  (`NEXT_ASSEMBLY_USAGE_OCCURRENCE`, `ITEM_DEFINED_TRANSFORMATION`). L'armoire est une pièce de cinq parois (fond,
  côtés, dessus, dessous) ; la porte, la plaque, les rails, les goulottes, les accessoires et les appareils (et les
  appareils de porte) sont des boîtes à leurs cotes.
- Couleurs : celles de la scène (`STYLED_ITEM`, `COLOUR_RGB`), dans une représentation de présentation.
- Les **modèles 3D d'article** glTF et STL (des maillages de triangles) ne passent **pas** en STEP : un appareil y
  est sa boîte englobante (les dimensions de son article), comme dans les contrôles de collision ; un maillage en
  STEP (faces triangulées) serait lourd et peu utile à la CAO.
- Un modèle tiré d'un **fichier STEP du fabricant** (Pro Panel, suite : `tableau.bibliotheque.step`) garde, lui, ses
  **solides** : `exporter_step_solides` assemble alors l'armoire avec OpenCASCADE (processus séparé, AP214, noms et
  couleurs), les solides du fabricant posés comme dans la visionneuse et les autres objets en boîtes ; sans
  OpenCASCADE ou sans tel modèle, c'est l'export écrit à la main ci-dessous.
- Les fils routés et les usinages ne sont pas exportés.

Les textes non ASCII sont codés comme la norme le veut (`\\X2\\…\\X0\\`).

Validé par un vrai noyau : relu par OpenCASCADE (STEPControl_Reader), chaque solide est valide (BRepCheck_Analyzer) et
garde le volume et la boîte englobante de son pavé ; test facultatif `test_step_occ_demo`
(OpenCASCADE : extra facultatif `step`, `uv sync --extra step`).
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

SCHEMA = "AUTOMOTIVE_DESIGN { 1 0 10303 214 1 1 1 1 }"


def _texte(t: Any) -> str:
    """Chaîne STEP : apostrophe doublée, barre oblique inverse doublée, hors ASCII en \\X2\\hhhh\\X0\\."""
    sortie, large = [], []

    def vider() -> None:
        if large:
            sortie.append("\\X2\\" + "".join(f"{ord(c):04X}" for c in large) + "\\X0\\")
            large.clear()

    for c in str(t if t is not None else ""):
        if 0x20 <= ord(c) <= 0x7E:
            vider()
            sortie.append("''" if c == "'" else "\\\\" if c == "\\" else c)
        elif ord(c) <= 0xFFFF:
            large.append(c)
        else:  # hors du plan multilingue de base : paire de substitution UTF-16
            v = ord(c) - 0x10000
            large += [chr(0xD800 + (v >> 10)), chr(0xDC00 + (v & 0x3FF))]
    vider()
    return "'" + "".join(sortie) + "'"


def _reel(v: float) -> str:
    """Réel STEP : toujours un point décimal (`600.`, `1.5`, `-0.25`)."""
    v = round(float(v), 6) + 0.0
    return f"{v:.6f}".rstrip("0")


def _lineaire(hexa: str) -> tuple[float, float, float]:
    h = hexa.lstrip("#")
    return tuple(round(int(h[i:i + 2], 16) / 255, 4) for i in (0, 2, 4))  # type: ignore[return-value]


class _Fichier:
    def __init__(self) -> None:
        self.lignes: list[str] = []

    def __call__(self, entite: str) -> str:
        self.lignes.append(entite)
        return f"#{len(self.lignes)}"

    def liste(self, refs: list[str]) -> str:
        return "(" + ",".join(refs) + ")"


# Faces d'une boîte (coins repérés par (i, j, k) ∈ {0, 1}³) : normale extérieure et quatre coins dans le sens
# trigonométrique vu de l'extérieur.
_FACES = (
    ((-1, 0, 0), ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0))),
    ((1, 0, 0), ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1))),
    ((0, -1, 0), ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1))),
    ((0, 1, 0), ((0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0))),
    ((0, 0, -1), ((0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0))),
    ((0, 0, 1), ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1))),
)


def _boite(f: _Fichier, nom: str, origine: tuple[float, float, float], taille: tuple[float, float, float]) -> str:
    """Solide B-rep d'une boîte (coin `origine`, cotes `taille`, mm) → référence du MANIFOLD_SOLID_BREP."""
    t = [max(float(c), 0.01) for c in taille]

    def coin(i: int, j: int, k: int) -> tuple[float, float, float]:
        return (origine[0] + i * t[0], origine[1] + j * t[1], origine[2] + k * t[2])

    points, sommets = {}, {}
    for i in (0, 1):
        for j in (0, 1):
            for k in (0, 1):
                c = coin(i, j, k)
                points[(i, j, k)] = f(f"CARTESIAN_POINT('',({','.join(_reel(x) for x in c)}))")
                sommets[(i, j, k)] = f(f"VERTEX_POINT('',{points[(i, j, k)]})")
    directions: dict[tuple[int, int, int], str] = {}

    def direction(d: tuple[int, int, int]) -> str:
        if d not in directions:
            directions[d] = f(f"DIRECTION('',({','.join(_reel(x) for x in d)}))")
        return directions[d]

    aretes: dict[tuple, str] = {}

    def arete(a: tuple[int, int, int], b: tuple[int, int, int]) -> tuple[str, bool]:
        cle = (min(a, b), max(a, b))
        if cle not in aretes:
            debut, fin = cle
            d = tuple(fin[n] - debut[n] for n in range(3))
            longueur = sum(abs(d[n]) * t[n] for n in range(3))
            vecteur = f(f"VECTOR('',{direction(d)},{_reel(longueur)})")  # type: ignore[arg-type]
            ligne = f(f"LINE('',{points[debut]},{vecteur})")
            aretes[cle] = f(f"EDGE_CURVE('',{sommets[debut]},{sommets[fin]},{ligne},.T.)")
        return aretes[cle], a == cle[0]

    faces = []
    for normale, coins in _FACES:
        orientees = []
        for n in range(4):
            e, sens = arete(coins[n], coins[(n + 1) % 4])
            orientees.append(f(f"ORIENTED_EDGE('',*,*,{e},{'.T.' if sens else '.F.'})"))
        boucle = f(f"EDGE_LOOP('',{f.liste(orientees)})")
        bord = f(f"FACE_OUTER_BOUND('',{boucle},.T.)")
        u = coins[1][0] - coins[0][0], coins[1][1] - coins[0][1], coins[1][2] - coins[0][2]
        repere = f(f"AXIS2_PLACEMENT_3D('',{points[coins[0]]},{direction(normale)},{direction(u)})")  # type: ignore[arg-type]
        plan = f(f"PLANE('',{repere})")
        faces.append(f(f"ADVANCED_FACE('',({bord}),{plan},.T.)"))
    coque = f(f"CLOSED_SHELL('',{f.liste(faces)})")
    return f(f"MANIFOLD_SOLID_BREP({_texte(nom)},{coque})")


def exporter_step(scene: dict[str, Any], nom_fichier: str = "armoire.step", horodatage: datetime | None = None) -> bytes:
    """Scène 3D (JSON de `tableau.db.depot_3d.scene`) → fichier STEP AP214 (texte ISO 10303-21, ASCII)."""
    f = _Fichier()
    contexte_app = f("APPLICATION_CONTEXT('core data for automotive mechanical design processes')")
    f(f"APPLICATION_PROTOCOL_DEFINITION('international standard','automotive_design',2000,{contexte_app})")
    contexte_produit = f(f"PRODUCT_CONTEXT('',{contexte_app},'mechanical')")
    contexte_def = f(f"PRODUCT_DEFINITION_CONTEXT('part definition',{contexte_app},'design')")
    mm = f("(LENGTH_UNIT()NAMED_UNIT(*)SI_UNIT(.MILLI.,.METRE.))")
    rad = f("(NAMED_UNIT(*)PLANE_ANGLE_UNIT()SI_UNIT($,.RADIAN.))")
    sr = f("(NAMED_UNIT(*)SI_UNIT($,.STERADIAN.)SOLID_ANGLE_UNIT())")
    incertitude = f(f"UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(1.E-03),{mm},'distance_accuracy_value','confusion accuracy')")
    ctx = f(f"(GEOMETRIC_REPRESENTATION_CONTEXT(3)GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT(({incertitude}))"
            f"GLOBAL_UNIT_ASSIGNED_CONTEXT(({mm},{rad},{sr}))REPRESENTATION_CONTEXT('Context #1','3D Context with UNIT and UNCERTAINTY'))")
    origine = f("CARTESIAN_POINT('',(0.,0.,0.))")
    axe_z = f("DIRECTION('',(0.,0.,1.))")
    axe_x = f("DIRECTION('',(1.,0.,0.))")
    styles: list[str] = []
    couleurs: dict[str, str] = {}

    def style(solide: str, hexa: str) -> None:
        if hexa not in couleurs:
            r, g, b = _lineaire(hexa)
            c = f(f"COLOUR_RGB('',{_reel(r)},{_reel(g)},{_reel(b)})")
            remplissage = f(f"FILL_AREA_STYLE('',(FILL_AREA_STYLE_COLOUR('',{c})))")
            cote = f(f"SURFACE_SIDE_STYLE('',(SURFACE_STYLE_FILL_AREA({remplissage})))")
            couleurs[hexa] = f(f"PRESENTATION_STYLE_ASSIGNMENT((SURFACE_STYLE_USAGE(.BOTH.,{cote})))")
        styles.append(f(f"STYLED_ITEM('color',({couleurs[hexa]}),{solide})"))

    def piece(identifiant: str, nom: str, description: str, solides: list[str]) -> tuple[str, str, str]:
        """Pièce : produit, définition et représentation (repère local + solides) → (définition, représentation,
        repère local)."""
        produit = f(f"PRODUCT({_texte(identifiant)},{_texte(nom)},{_texte(description)},({contexte_produit}))")
        f(f"PRODUCT_RELATED_PRODUCT_CATEGORY('part',$,({produit}))")
        formation = f(f"PRODUCT_DEFINITION_FORMATION('','',{produit})")
        definition = f(f"PRODUCT_DEFINITION('design','',{formation},{contexte_def})")
        forme = f(f"PRODUCT_DEFINITION_SHAPE('','',{definition})")
        local = f(f"AXIS2_PLACEMENT_3D('',{origine},{axe_z},{axe_x})")
        if solides:
            rep_brep = f(f"ADVANCED_BREP_SHAPE_REPRESENTATION({_texte(nom)},({local},{','.join(solides)}),{ctx})")
        else:
            rep_brep = f(f"SHAPE_REPRESENTATION({_texte(nom)},({local}),{ctx})")
        f(f"SHAPE_DEFINITION_REPRESENTATION({forme},{rep_brep})")
        return definition, rep_brep, local

    a = scene.get("armoire")
    titre = scene.get("lieu") or scene.get("nom_page") or (a["designation"] if a else "armoire")
    rep_racine_items: list[str] = []
    # Assemblage : la représentation de l'armoire porte un repère par pièce posée.
    produit_racine = f(f"PRODUCT({_texte(titre)},{_texte(titre)},'armoire (tableau, Pro Panel)',({contexte_produit}))")
    f(f"PRODUCT_RELATED_PRODUCT_CATEGORY('assembly',$,({produit_racine}))")
    formation = f(f"PRODUCT_DEFINITION_FORMATION('','',{produit_racine})")
    def_racine = f(f"PRODUCT_DEFINITION('design','',{formation},{contexte_def})")
    forme_racine = f(f"PRODUCT_DEFINITION_SHAPE('','',{def_racine})")
    local_racine = f(f"AXIS2_PLACEMENT_3D('',{origine},{axe_z},{axe_x})")
    rep_racine_items.append(local_racine)
    rep_racine = f("")  # rempli à la fin (une référence vers l'avant est permise)
    poses: list[tuple[str, str, str, str, str, tuple[float, float, float]]] = []

    def poser(identifiant: str, nom: str, description: str, boites: list[tuple[str, tuple, tuple]], couleur: str,
              position: tuple[float, float, float]) -> None:
        solides = []
        for nom_solide, coin, taille in boites:
            s = _boite(f, nom_solide, coin, taille)
            style(s, couleur)
            solides.append(s)
        definition, rep, local = piece(identifiant, nom, description, solides)
        poses.append((identifiant, nom, definition, rep, local, position))

    teintes = scene["couleurs"]
    if a:
        w, h, d, e = a["largeur"], a["hauteur"], a["profondeur"], a["paroi"]
        parois = [("fond", (0, 0, 0), (w, h, e)), ("gauche", (0, 0, 0), (e, h, d)), ("droite", (w - e, 0, 0), (e, h, d)),
                  ("dessus", (0, h - e, 0), (w, e, d)), ("dessous", (0, 0, 0), (w, e, d))]
        poser(a["designation"], a["designation"], a.get("article") or "armoire",
              [(f"{a['designation']} {n}", c, t) for n, c, t in parois], teintes["armoire"], (0.0, 0.0, 0.0))
    noms_vus: dict[str, int] = {}
    for x in scene["elements"]:
        if x["type"] == "armoire":
            continue
        nom = x["nom"]
        n = noms_vus[nom] = noms_vus.get(nom, 0) + 1
        identifiant = nom if n == 1 else f"{nom} ({n})"
        poser(identifiant, nom, x.get("article") or x["type"], [(nom, (0, 0, 0), (x["largeur"], x["hauteur"], x["profondeur"]))],
              x.get("couleur") or teintes.get(x["type"], "#888888"), (x["x"], x["y"], x["z"]))
    for identifiant, nom, definition, rep, _local, (px, py, pz) in poses:
        # Comme OpenCASCADE : la transformation va du repère de l'assemblage au repère de pose, tous deux dans la
        # représentation de l'assemblage ; la pièce (rep_1) y est posée (rep_2).
        point = f(f"CARTESIAN_POINT('',({_reel(px)},{_reel(py)},{_reel(pz)}))")
        cible = f(f"AXIS2_PLACEMENT_3D('',{point},{axe_z},{axe_x})")
        rep_racine_items.append(cible)
        occurrence = f(f"NEXT_ASSEMBLY_USAGE_OCCURRENCE({_texte(identifiant)},{_texte(nom)},'',{def_racine},{definition},$)")
        transformation = f(f"ITEM_DEFINED_TRANSFORMATION('','',{local_racine},{cible})")
        poses_rel = f(f"(REPRESENTATION_RELATIONSHIP('','',{rep},{rep_racine})REPRESENTATION_RELATIONSHIP_WITH_TRANSFORMATION"
                      f"({transformation})SHAPE_REPRESENTATION_RELATIONSHIP())")
        forme_occ = f(f"PRODUCT_DEFINITION_SHAPE('','',{occurrence})")
        f(f"CONTEXT_DEPENDENT_SHAPE_REPRESENTATION({poses_rel},{forme_occ})")
    f.lignes[int(rep_racine[1:]) - 1] = f"SHAPE_REPRESENTATION({_texte(titre)},{f.liste(rep_racine_items)},{ctx})"
    f(f"SHAPE_DEFINITION_REPRESENTATION({forme_racine},{rep_racine})")
    if styles:
        f(f"MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION('',{f.liste(styles)},{ctx})")
    quand = (horodatage or datetime.now(UTC)).strftime("%Y-%m-%dT%H:%M:%S")
    entete = [
        "ISO-10303-21;", "HEADER;",
        f"FILE_DESCRIPTION(({_texte('tableau : modèle 3D de ' + str(titre))}),'2;1');",
        f"FILE_NAME({_texte(nom_fichier)},'{quand}',('tableau'),(''),'tableau (Pro Panel)','tableau','');",
        f"FILE_SCHEMA(('{SCHEMA}'));", "ENDSEC;", "DATA;",
    ]
    corps = [f"#{i}={ligne};" for i, ligne in enumerate(f.lignes, 1)]
    return ("\n".join([*entete, *corps, "ENDSEC;", "END-ISO-10303-21;"]) + "\n").encode("ascii")


def exporter_step_solides(session, scene: dict[str, Any], nom_fichier: str = "armoire.step",
                          horodatage: datetime | None = None) -> tuple[bytes, int]:
    """Export STEP de la scène avec les **solides des fabricants** (modèles 3D d'article tirés d'un fichier STEP) :
    assemblage écrit par OpenCASCADE, les autres objets en boîtes. Rend (contenu, nombre d'objets en solides du
    fabricant) ; aucun tel modèle, ou OpenCASCADE absent : l'export écrit à la main (`exporter_step`), 0."""
    from sqlalchemy import select

    from tableau.bibliotheque import step
    from tableau.bibliotheque.modeles_3d import depuis_colonnes, echelle, produit
    from tableau.db.bibliotheque import FichierModele3D

    voulus = {x["modele"]["empreinte"] for x in scene["elements"] if x.get("modele")}
    sources: dict[str, bytes] = {}
    if voulus and step.disponible():
        requete = select(FichierModele3D.empreinte, FichierModele3D.source).where(
            FichierModele3D.empreinte.in_(voulus), FichierModele3D.source.is_not(None))
        sources = {e: s for e, s in session.execute(requete)}
    if not sources:
        return exporter_step(scene, nom_fichier, horodatage), 0
    teintes = scene["couleurs"]
    elements: list[dict[str, Any]] = []
    a = scene.get("armoire")
    if a:
        w, h, d, e = a["largeur"], a["hauteur"], a["profondeur"], a["paroi"]
        for n, (x, y, z), (lx, ly, lz) in [("fond", (0, 0, 0), (w, h, e)), ("gauche", (0, 0, 0), (e, h, d)),
                                           ("droite", (w - e, 0, 0), (e, h, d)), ("dessus", (0, h - e, 0), (w, e, d)),
                                           ("dessous", (0, 0, 0), (w, e, d))]:
            elements.append({"nom": f"{a['designation']} {n}", "boite": [x, y, z, lx, ly, lz],
                             "couleur": _lineaire(teintes["armoire"])})
    solides = 0
    for x in scene["elements"]:
        if x["type"] == "armoire":
            continue
        couleur = _lineaire(x.get("couleur") or teintes.get(x["type"], "#888888"))
        m = x.get("modele")
        if m and m["empreinte"] in sources:
            # la matrice de la scène pose le maillage (mètres, glTF) ; le solide du fabricant est lu en mm
            mat = produit(depuis_colonnes(m["matrice"]), echelle(0.001))
            elements.append({"nom": x["nom"], "step": sources[m["empreinte"]], "matrice": mat, "couleur": couleur})
            solides += 1
        else:
            elements.append({"nom": x["nom"], "boite": [x["x"], x["y"], x["z"], x["largeur"], x["hauteur"], x["profondeur"]],
                             "couleur": couleur})
    titre = scene.get("lieu") or scene.get("nom_page") or (a["designation"] if a else "armoire")
    return step.assembler(str(titre), elements), solides


def nom_fichier_step(page) -> str:
    from tableau.exports.dxf import nom_fichier_dxf

    return nom_fichier_dxf(page).removesuffix(".dxf") + ".step"


__all__ = ["exporter_step", "exporter_step_solides", "nom_fichier_step"]
