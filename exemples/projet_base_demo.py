"""Projet de base du profil de démonstration (« Basisprojekt » d'EPLAN) : `profil-demo/projets_base/coffret.xml`.

    uv run python exemples/projet_base_demo.py

Structure =A1 (installation) +S01 (coffret), page de garde, sommaire et nomenclature (rapports à générer dans le
nouveau projet : « Actualiser »), une page multipolaire vide par emplacement prévu (alimentation, commande). Le
fichier est le fichier d'échange XML du projet (`tableau.exports.xml_projet`) : `tableau projet base nouveau demo
coffret CODE` en tire un nouveau projet."""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

from tableau.bibliotheque.lecture import lire_bibliotheque
from tableau.db.base import creer_moteur, fabrique_sessions, ouvrir_session
from tableau.db.depot import charger_profil
from tableau.db.depot_bibliotheque import charger_bibliotheque
from tableau.db.depot_projets import creer_projet, repere_structure
from tableau.db.depot_rapports import ajouter_rapport
from tableau.db.depot_schemas import creer_page
from tableau.db.migrer import migrer
from tableau.exports.xml_projet import exporter_xml
from tableau.profil import lire_profil
from tableau.standard.moteur import MoteurStandard

PROFIL = Path(__file__).parent / "profil-demo"


def main(sortie: Path = PROFIL / "projets_base" / "coffret.xml") -> None:
    with tempfile.TemporaryDirectory() as d:
        url = f"sqlite:///{d}/base.db"
        migrer(url)
        with ouvrir_session(fabrique_sessions(creer_moteur(url)), "demo") as s:
            lu = lire_profil(PROFIL)
            profil = charger_profil(s, lu, publier=True).version.profil
            charger_bibliotheque(s, profil, lire_bibliotheque(PROFIL), MoteurStandard.depuis_profil(lu.profil),
                                 lu.profil.organisation.langues)
            p = creer_projet(s, "demo", "BASE-COFFRET", "Coffret (projet de base)")
            repere_structure(s, p, "=", "A1", "Installation")
            repere_structure(s, p, "+", "S01", "Coffret")
            creer_page(s, p, "0", "Page de garde", "=A1+S01", "garde")
            creer_page(s, p, "1", "Alimentation", "=A1+S01")
            creer_page(s, p, "2", "Commande", "=A1+S01")
            ajouter_rapport(s, p, "sommaire", "1", structure="=A1&RAP")
            ajouter_rapport(s, p, "nomenclature", "100", structure="=A1&RAP")
            s.flush()
            sortie.parent.mkdir(exist_ok=True)
            sortie.write_bytes(exporter_xml(s, p))
            s.rollback()
    print(f"projet de base écrit : {sortie}")


if __name__ == "__main__":
    main(*(Path(a) for a in sys.argv[1:2]))
