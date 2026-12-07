"""PDF/A-2b de l'export PDF (« Archivierungsformat PDF/A » de l'export PDF d'EPLAN, qui écrit du PDF/A-1b).

tableau écrit du **PDF/A-2b** (ISO 19005-2, niveau B : apparence visuelle garantie) plutôt que 1b : CairoSVG dessine
les pages avec des groupes de transparence (opacité des remplissages, masques), que PDF/A-1 interdit et que PDF/A-2
admet ; la conformité B suffit à l'archivage d'un schéma (le niveau A exigerait un PDF balisé, le niveau U du texte
Unicode pour toute police).

Ce que la mise en conformité ajoute au PDF assemblé par pypdf (`rendre_pdfa`) :

- **polices** : CairoSVG (cairo) incorpore déjà chaque police utilisée, en sous-ensemble TrueType ou CFF ; aucune
  police n'est fournie par tableau, celles du système (fontconfig) sont incorporées ; une police non incorporée
  serait refusée (`polices_non_incorporees`) ;
- **profil ICC sRGB** en intention de sortie (`/OutputIntents`, `GTS_PDFA1`) : un profil ICC v2 « matrice + courbes »
  calculé ici à partir de la définition publique de sRGB (IEC 61966-2-1 : primaires adaptées à D50 par Bradford,
  courbe de transfert), sans fichier ni téléchargement (`profil_srgb`) ;
- **métadonnées XMP** (titre, outil, producteur, dates, `pdfaid:part` 2, `pdfaid:conformance` B), non compressées, et
  le dictionnaire `/Info` accordé à elles ; identifiant du fichier (`/ID`) ;
- **annotations** imprimables (`/F 4`) ; les actions `/Launch` (interdites en PDF/A) deviennent des `/URI` (chemin
  relatif tel quel, chemin absolu en `file:`) ; `/Interpolate` des images retiré (interdit).
"""

from __future__ import annotations

import hashlib
import struct
from datetime import datetime, timezone
from urllib.parse import quote
from xml.sax.saxutils import escape

PARTIE = 2
CONFORMITE = "B"
CONDITION_SORTIE = "sRGB IEC61966-2.1"

# sRGB (IEC 61966-2-1) en PCS D50 : colonnes de la matrice RGB → XYZ adaptée par Bradford (valeurs de l'ICC),
# blanc D50 du PCS.
_D50 = (0.9642, 1.0, 0.8249)
_ROUGE = (0.4360747, 0.2225045, 0.0139322)
_VERT = (0.3850649, 0.7168786, 0.0971045)
_BLEU = (0.1430804, 0.0606169, 0.7141733)


def _s15f16(v: float) -> bytes:
    return struct.pack(">i", round(v * 65536))


def _xyz(v: tuple[float, float, float]) -> bytes:
    return b"XYZ \0\0\0\0" + b"".join(_s15f16(c) for c in v)


def _courbe_srgb(n: int = 1024) -> bytes:
    """Courbe de transfert de sRGB (valeur codée → linéaire), `n` points de 0 à 65535."""
    valeurs = []
    for i in range(n):
        v = i / (n - 1)
        lin = v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
        valeurs.append(round(lin * 65535))
    return b"curv\0\0\0\0" + struct.pack(">I", n) + struct.pack(f">{n}H", *valeurs)


def _description(texte: str) -> bytes:
    """`textDescriptionType` d'un profil ICC v2 : ASCII, sans Unicode ni ScriptCode."""
    a = texte.encode("ascii") + b"\0"
    return b"desc\0\0\0\0" + struct.pack(">I", len(a)) + a + b"\0" * 4 + b"\0" * 4 + b"\0" * 2 + b"\0" + b"\0" * 67


def _texte(texte: str) -> bytes:
    return b"text\0\0\0\0" + texte.encode("ascii") + b"\0"


def profil_srgb() -> bytes:
    """Profil ICC v2.1 sRGB d'un écran (`mntr`, RGB → XYZ), matrice et courbes, toujours le même (date fixe)."""
    courbe = _courbe_srgb()
    elements = [
        (b"desc", _description(CONDITION_SORTIE)),
        (b"cprt", _texte("No copyright, use freely")),
        (b"wtpt", _xyz(_D50)),
        (b"rXYZ", _xyz(_ROUGE)),
        (b"gXYZ", _xyz(_VERT)),
        (b"bXYZ", _xyz(_BLEU)),
        (b"rTRC", courbe),
        (b"gTRC", courbe),
        (b"bTRC", courbe),
    ]
    table_taille = 4 + 12 * len(elements)
    decalage = 128 + table_taille
    table, donnees, deja = [], b"", {}
    for sig, contenu in elements:
        if contenu in deja:  # les trois courbes : une seule copie, comme les profils sRGB courants
            table.append(struct.pack(">4sII", sig, *deja[contenu]))
            continue
        while (decalage + len(donnees)) % 4:
            donnees += b"\0"
        place = (decalage + len(donnees), len(contenu))
        deja[contenu] = place
        table.append(struct.pack(">4sII", sig, *place))
        donnees += contenu
    while len(donnees) % 4:
        donnees += b"\0"
    corps = struct.pack(">I", len(elements)) + b"".join(table) + donnees
    taille = 128 + len(corps)
    entete = (struct.pack(">I", taille) + b"\0\0\0\0" + bytes([2, 0x10, 0, 0]) + b"mntrRGB XYZ "
              + struct.pack(">6H", 2026, 1, 1, 0, 0, 0) + b"acsp" + b"\0" * 4 + b"\0" * 4 + b"\0" * 4 + b"\0" * 4
              + b"\0" * 8 + struct.pack(">I", 0) + b"".join(_s15f16(c) for c in _D50) + b"\0" * 4 + b"\0" * 16
              + b"\0" * 28)
    assert len(entete) == 128
    return entete + corps


def _date_pdf(d: datetime) -> str:
    z = d.strftime("%z")
    return d.strftime("D:%Y%m%d%H%M%S") + (f"{z[:3]}'{z[3:]}'" if z else "Z")


def xmp(titre: str, outil: str, producteur: str, date: datetime) -> bytes:
    """Paquet XMP de l'identification PDF/A, du titre et des dates (accordés au dictionnaire `/Info`)."""
    iso = date.isoformat(timespec="seconds")
    return f"""<?xpacket begin="﻿" id="W5M0MpCehiHzreSzNTczkc9d"?>
<x:xmpmeta xmlns:x="adobe:ns:meta/">
<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">
<rdf:Description rdf:about="" xmlns:pdfaid="http://www.aiim.org/pdfa/ns/id/">
<pdfaid:part>{PARTIE}</pdfaid:part>
<pdfaid:conformance>{CONFORMITE}</pdfaid:conformance>
</rdf:Description>
<rdf:Description rdf:about="" xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:format>application/pdf</dc:format>
<dc:title><rdf:Alt><rdf:li xml:lang="x-default">{escape(titre)}</rdf:li></rdf:Alt></dc:title>
</rdf:Description>
<rdf:Description rdf:about="" xmlns:xmp="http://ns.adobe.com/xap/1.0/">
<xmp:CreatorTool>{escape(outil)}</xmp:CreatorTool>
<xmp:CreateDate>{iso}</xmp:CreateDate>
<xmp:ModifyDate>{iso}</xmp:ModifyDate>
<xmp:MetadataDate>{iso}</xmp:MetadataDate>
</rdf:Description>
<rdf:Description rdf:about="" xmlns:pdf="http://ns.adobe.com/pdf/1.3/">
<pdf:Producer>{escape(producteur)}</pdf:Producer>
</rdf:Description>
</rdf:RDF>
</x:xmpmeta>
<?xpacket end="w"?>""".encode("utf-8")


def _uri_document(cible: str) -> str:
    """Cible d'une action `/Launch` en URI : chemin relatif encodé, chemin absolu en `file:`."""
    chemin = cible.replace("\\", "/")
    if chemin.startswith("/"):
        return "file://" + quote(chemin)
    if len(chemin) > 1 and chemin[1] == ":":
        return "file:///" + quote(chemin)
    return quote(chemin)


def _objets(racine):
    """Tous les objets atteignables depuis `racine` (dictionnaires et tableaux), une fois chacun."""
    from pypdf.generic import ArrayObject, DictionaryObject, IndirectObject

    vus: set = set()
    pile = [racine]
    while pile:
        o = pile.pop()
        if isinstance(o, IndirectObject):
            cle = (o.idnum, o.generation)
            if cle in vus:
                continue
            vus.add(cle)
            o = o.get_object()
        if isinstance(o, DictionaryObject):
            yield o
            pile.extend(v for k, v in o.items() if k != "/Parent")
        elif isinstance(o, ArrayObject):
            pile.extend(o)


def polices_non_incorporees(racine) -> list[str]:
    """Noms des polices sans programme incorporé (`/FontFile`, `/FontFile2`, `/FontFile3`), Type 3 à part."""
    absentes = []
    for o in _objets(racine):
        if o.get("/Type") != "/Font" or o.get("/Subtype") in ("/Type0", "/Type3"):
            continue
        fd = o.get("/FontDescriptor")
        fd = fd.get_object() if fd is not None else None
        if fd is None or not any(k in fd for k in ("/FontFile", "/FontFile2", "/FontFile3")):
            absentes.append(str(o.get("/BaseFont")))
    return absentes


def rendre_pdfa(sortie, titre: str, outil: str = "tableau", date: datetime | None = None) -> None:
    """Met le PDF de `sortie` (un `pypdf.PdfWriter` complet : pages, liens, signets) en conformité PDF/A-2b."""
    from pypdf.generic import (ArrayObject, ByteStringObject, DictionaryObject, NameObject, NumberObject,
                               StreamObject, TextStringObject)

    from tableau.constats import msg
    from tableau.db.depot import ErreurDepot

    date = (date or datetime.now(timezone.utc)).replace(microsecond=0)
    for o in list(_objets(sortie.root_object)):
        if o.get("/Type") == "/Annot":
            o[NameObject("/F")] = NumberObject(4)  # imprimable, ni caché ni invisible
        action = o.get("/A")
        if action is not None and action.get_object().get("/S") == "/Launch":
            a = action.get_object()
            cible = str(a.get("/F", ""))
            a.clear()
            a[NameObject("/S")] = NameObject("/URI")
            a[NameObject("/URI")] = TextStringObject(_uri_document(cible))
        if o.get("/Subtype") == "/Image" and "/Interpolate" in o:
            del o["/Interpolate"]
    absentes = polices_non_incorporees(sortie.root_object)
    if absentes:
        raise ErreurDepot(msg("refus.pdf.pdfa_police", liste=", ".join(absentes)))
    icc = StreamObject()
    icc.set_data(profil_srgb())
    icc[NameObject("/N")] = NumberObject(3)
    intention = DictionaryObject({
        NameObject("/Type"): NameObject("/OutputIntent"), NameObject("/S"): NameObject("/GTS_PDFA1"),
        NameObject("/OutputConditionIdentifier"): TextStringObject(CONDITION_SORTIE),
        NameObject("/Info"): TextStringObject(CONDITION_SORTIE),
        NameObject("/RegistryName"): TextStringObject("http://www.color.org"),
        NameObject("/DestOutputProfile"): sortie._add_object(icc),
    })
    sortie.root_object[NameObject("/OutputIntents")] = ArrayObject([sortie._add_object(intention)])
    meta = StreamObject()
    meta.set_data(xmp(titre, outil, outil, date))
    meta[NameObject("/Type")] = NameObject("/Metadata")
    meta[NameObject("/Subtype")] = NameObject("/XML")
    sortie.root_object[NameObject("/Metadata")] = sortie._add_object(meta)
    quand = _date_pdf(date)
    info = sortie._info.get_object() if sortie._info is not None else None
    if info is not None:
        info.clear()
    sortie.add_metadata({"/Title": titre, "/Creator": outil, "/Producer": outil, "/CreationDate": quand,
                         "/ModDate": quand})
    empreinte = hashlib.md5(f"{titre}{quand}".encode(), usedforsecurity=False).digest()
    sortie._ID = ArrayObject([ByteStringObject(empreinte), ByteStringObject(empreinte)])
