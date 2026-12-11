# Befehlszeile {#ligne-de-commande}

Alles, was der Editor kann, geht auch mit dem Befehl `tableau`: um eine Datenbank vorzubereiten, eine wiederkehrende
Aufgabe zu automatisieren oder ohne Browser zu arbeiten. Jeder Befehl hat seine Hilfe:

```
uv run tableau --help
uv run tableau projet --help
uv run tableau projet creer --help
```

## Gemeinsame Optionen {#options-communes}

| Option | Zweck |
|---|---|
| `--db URL` | die Datenbank (sonst die Variable `TABLEAU_DB_URL`) |
| `--acteur NOM` | Pflicht für jeden schreibenden Befehl: der Name, der ins Protokoll geschrieben wird; sobald die Rechteverwaltung aktiv ist, ein angemeldeter Benutzer, dessen Rechte geprüft werden |
| `--langue fr`, `de`, `en` | die Sprache der Meldungen und der Hilfe |

Sie stehen **vor** dem Befehl: `tableau --acteur moi projet creer …`.

Ein Kennzeichen, das mit `-` beginnt, steht nach `--`, damit es nicht als Option gelesen wird:

```
uv run tableau --acteur moi symbole placer demo DEMO 1 100 60 --variante B -- -K1
```

## Die Befehle {#les-commandes}

Jede Zeile nennt eine Gruppe und ihre Unterbefehle (`tableau projet creer`, `tableau projet lister`…). Die einzelnen
Optionen stehen in `--help`.

### Datenbank, Profil und Bibliothek {#base-profil-et-bibliotheque}

| Befehl | Wozu |
|---|---|
| `db migrer` | die Tabellen anlegen oder aktualisieren |
| `profil verifier`, `charger` | ein Profil auf der Festplatte prüfen; es in die Datenbank laden (Norm und Bibliothek) |
| `biblio verifier`, `charger` | nur die Bibliothek prüfen; sie neu laden (Profil bereits geladen) |
| `biblio chercher` | einen Artikel suchen (Bestellnummer, Kennung, Lieferanten-Bestellnummer) |
| `biblio importer` | einen BMEcat- oder EDZ-Herstellerkatalog in eine Artikeldatei des Profils umwandeln; die EDZ-Datei (zip oder 7-Zip, die des EPLAN Data Portal) kann im heruntergeladenen zip von CADENAS PARTcommunity bleiben, dessen STEP-Modell gemeldet wird, zum Vernetzen mit `biblio step` |
| `biblio step` | das 3D-STEP-Modell eines Herstellers vernetzen (benötigt das Extra `step`) |
| `biblio articles` | Artikelverwaltung: alle Artikel des Profils, ausgeblendete eingeschlossen, mit ihrer Datei und Herkunft (`--filtre atelier\|fichier\|surcharge\|masque\|abandonne`, `--propriete "In>=10;fabricant=acme"`) |
| `biblio supprimer`, `masquer`, `afficher`, `original` | einen Artikel der Werkstatt löschen oder einen Artikel aus einer anderen Datei ausblenden (`--confirmer`, wenn ein Projekt ihn verwendet); wieder einblenden; seine Überschreibung entfernen |
| `repere verifier`, `convertir` | Kennzeichen nach der Norm prüfen; alte Kennzeichen umwandeln |
| `regles lister`, `schema` | der Katalog der Prüfregeln; das Prüfschema eines Profils |
| `dictionnaire lister`, `exporter`, `tester`, `importer` | das Übersetzungswörterbuch (siehe [Übersetzung](12-traduction.md)) |

### Projekte {#projets}

| Befehl | Wozu |
|---|---|
| `projet creer`, `lister`, `montrer`, `modifier` | ein Projekt anlegen, die Projekte auflisten, seinen Inhalt und seine Eigenschaften anzeigen |
| `projet renommer`, `supprimer` | den Projektcode ändern; das Projekt endgültig löschen (`--confirmer CODE`) |
| `projet standard` | das Projekt auf die aktive Version des Standards umstellen (`--simuler`: Vorschau) |
| `projet base lister`, `nouveau`, `enregistrer` | die Basisprojekte des Profils: von einem ausgehen, eines speichern |
| `projet controler`, `schema-controle` | das Projekt prüfen; sein Prüfschema anzeigen oder ändern |
| `message lister`, `traiter`, `rouvrir`, `nettoyer` | die Meldungen der Prüfung: als bearbeitet markieren, wieder öffnen, gegenstandslose Markierungen löschen |
| `projet exporter-xml`, `importer-xml`, `fusionner-xml` | der XML-Austausch (siehe [Exportieren](13-exports.md)) |
| `projet traduire` | fehlende Sprachen aus dem Wörterbuch ergänzen |
| `projet retirer-traduction` | Übersetzungen einer oder mehrerer Sprachen entfernen (`--langue`, wiederholbar; nicht die Projektsprache; rückgängig machbar) |
| `projet statistiques` | Seiten pro Seitentyp (letzte Änderung, eingefrorene Auswertungen) und Summen |
| `structure ajouter` | ein Strukturkennzeichen hinzufügen |
| `structure lister`, `modifier`, `supprimer` | Kennzeichen in ihrer Reihenfolge; umbenennen, beschreiben; ein nicht verwendetes löschen (`--inutilises`: alle) |
| `structure deplacer`, `trier` | Reihenfolge der Kennzeichen eines Aspekts (die Seitenreihenfolge folgt) |

### Schaltplan {#schema}

| Befehl | Wozu |
|---|---|
| `page ajouter`, `lister` | eine Seite anlegen (allpolig, Aufbau, Deckblatt…), die Seiten auflisten |
| `page dessin` | eine freie Grafik platzieren (Text, Notiz, Rahmen, Linie, Rechteck, Kreis, Ellipse, Polylinie) |
| `page verification` | geprüft / freigegeben der Seite |
| `page modifier`, `numeroter`, `copier`, `deplacer` | Seiteneigenschaften (Nummer, Struktur, Typ, Plotrahmen…); Seiten nummerieren mit Vorschau (`--simuler`); Seiten mit Inhalt kopieren; Seiten verschieben (Struktur, Nummern) |
| `page dxf`, `importer-dxf` | Seiten als DXF exportieren; eine DXF auf eine Seite legen |
| `appareil ajouter`, `article`, `modifier`, `supprimer` | die Betriebsmittel; `modifier` übernimmt die Massenbearbeitung (alles oder nichts) |
| `appareil numeroter` | die Kennzeichen nach der Norm nummerieren |
| `appareil importer` | Betriebsmittel aus einer Tabelle (CSV, XLSX) mit einem Feldzuordnungsschema importieren |
| `appareil externe`, `representations`, `vue-ensemble` | externe Darstellung, Paar-Querverweise, Übersichtsdarstellung |
| `appareil representation`, `fonction`, `echanger`, `selection` | Darstellungsart normal, extern oder grafisch, nicht platzierte Funktion, zwei Kennzeichen tauschen, Geräteauswahl |
| `appareil nouveau-repere` | neues BMK ermitteln (nächster freier Zähler seines Kennbuchstabens) |
| `symbole placer`, `variante`, `variantes`, `remplacer` | ein Symbol platzieren, seine Variante ändern (A bis H), es ersetzen |
| `symbole reprendre`, `representation`, `renvois` | BMK des Nachbarn übernehmen, Darstellungsart, Anzeige der Querverweise |
| `boite-noire poser`, `point`, `symbole`, `representation`, `supprimer` | die Blackboxen und ihre Anschlusspunkte |
| `liaisons numeroter`, `lister`, `modifier`, `interruptions`, `dessiner`, `definir`, `noeud`, `interruption`, `couper`, `echanger`, `garder-fil` | Nummern (Vorschau, gewählte Seiten), Verbindungs- und Unterbrechungspunkt-Navigator, Verbindungslinien, Verbindungsdefinitionspunkte, Reihenfolge am Knoten, Querverweise der Unterbrechungsstellen (Kette, Stern), Verbindungsunterbrechungen, Quelle und Ziel vertauschen, Ader zwischen zwei Klemmen derselben Klemmleiste behalten |
| `potentiel lister`, `modifier` | die Potenziale |
| `macro lister`, `inserer`, `inserees`, `actualiser`, `changer` | ein Makro einfügen und seine Einfügungen verfolgen, Variante oder Wertesatz tauschen (siehe [Makros](07-macros.md)) |
| `macro rattacher`, `oublier` | einen Inhalt mit seinem Makro verknüpfen oder davon lösen |
| `macro creer`, `bord`, `bord-objets`, `bords`, `generer` | ein Makro aus einer Seite oder aus ihren Makrokästen erstellen |

### Klemmen, Kabel, Stecker, SPS {#bornes-cables-fiches-automates}

| Befehl | Wozu |
|---|---|
| `bornier bornes`, `montrer`, `numeroter`, `deplacer` | Klemmen hinzufügen, die Klemmleiste anzeigen, neu nummerieren, umsortieren |
| `bornier trier`, `decaler` | Klemmen sortieren (numerisch, alphanumerisch, seitenorientiert), Bezeichnungen um einen Wert verschieben |
| `bornier controler` | Klemmleiste prüfen: die Meldungen der Klemmleiste und ihrer Klemmen |
| `bornier pont`, `reserve`, `principale` | Brücken, Reserveklemmen, Hauptklemme |
| `bornier article`, `modifier` | Massenbearbeitung der Klemmen |
| `bornier permuter`, `accessoire`, `retirer-accessoire`, `commuter`, `type-potentiel` | innen / aussen vertauschen, aneinanderreihbares Zubehör, Schaltbrücke, Potenzialtyp einer Etage |
| `cable ajouter`, `regler`, `montrer` | ein Kabel anlegen, seine Einstellungen, seine Adern |
| `topologie point`, `cible`, `chemin`, `modifier`, `supprimer`, `router` | Topologienetz zwischen Schränken: Routingpunkte und -strecken, Ziele, Befehl Routen (`--etat`: ohne zu schreiben) |
| `implantation jeu-barres`, `implantation adaptateur`, `implantation poles` | Sammelschienensystem (Pole, Mittenabstand, Träger, Strom), Adapter eines auf die Schienen gesetzten Betriebsmittels, belegte Pole (`L1`, `L2-L3`, `L1+N`; auch `placer --poles`) |
| `barre-phase creer`, `lister`, `modifier`, `supprimer` | Phasenschienenverbindungen: von einer Schiene getragene Verbindungen |
| `cable generer`, `supprimer-automatiques` | Kabel automatisch erzeugen, automatisch erzeugte Kabel löschen |
| `cable poser`, `blindage` | die Kabeldefinition und den Schirm auf der Seite zeichnen |
| `cable affecter`, `echanger`, `changer-article`, `article` | die Adern zuordnen, tauschen, den Artikel tauschen, konfektionierter Artikel |
| `fiche ajouter`, `broches`, `montrer`, `apparier`, `enficher` | die Stecker und ihre Stifte |
| `fiche trier`, `deplacer` | Stifte sortieren, einen Stift verschieben |
| `automate ajouter`, `regler`, `changer-article` | die SPS-Karten |
| `automate station`, `stations`, `relier`, `delier`, `bus` | CPU, Stationen und Bustopologie |
| `automate points`, `point`, `adresser`, `montrer`, `vue-ensemble` | Anschlüsse, Adressen, E/A-Liste |
| `automate aml`, `importer-aml`, `mnemoniques` | AutomationML-Austausch; Symboltabelle als CSV, oder Zuordnungsliste SDF, SEQ, ASC |
| `automate liste-affectation`, `mnemoniques-auto`, `deplacer` | Zuordnungsliste für das SPS-Programm; symbolische Adressen per Zielverfolgung; SPS-Ein-/Ausgänge verschieben |

### Aufbau und Fertigung {#implantation-et-fabrication}

| Befehl | Wozu |
|---|---|
| `implantation regler`, `montrer` | Massstab der Seite; Aufbau-Navigator |
| `implantation objet`, `decoupe` | Gehäuse, Montageplatte, Tragschiene, Kabelkanal, Tür, Ausschnitt, Weg, Sperrfläche |
| `implantation chemin`, `passage`, `plage`, `trace` | Routing-Einstellungen: Wege, Durchgänge, Bereiche, vorgegebene Verläufe |
| `implantation placer`, `tourner`, `deplacer`, `retirer` | ein Betriebsmittel (oder eine Klemmleiste) platzieren und bearbeiten |
| `implantation degagements` | Einbauabstände eines platzierten Betriebsmittels |
| `implantation serrer`, `dimensions` | lückenlos auf einer Tragschiene aufreihen; Artikelabmessungen der Platzierungen aktualisieren |
| `implantation zone` | Geltungsbereich einer Sperrfläche: Bohrung, Platzierung (gesperrter Bereich) oder beides |
| `implantation legende` | Schaltschranklegende einer Montageplatte: Positionsnummern, Fenster- oder Seitenlegende |
| `implantation poids` | Gesamtgewicht jedes Schaltschranks (platzierte Artikel, Gehäuse, Montageplatte, Profile anteilig nach Länge) |
| `implantation thermique` | Thermische Auslegung: Verlustleistung, Erwärmung und Kühlbedarf jedes Schaltschranks |
| `implantation accessoires`, `accessoire` | vorgeschlagenes Tragschienenzubehör; Endhalter, Abschlussplatte, Trennplatte |
| `implantation router` | die Drähte in den Kabelkanälen routen: Längen, Wege |
| `implantation usinages` | Bohrplan, DXF, CSV, Maschinendateien, Bohrschablone PDF 1:1 |
| `implantation fils-machine` | Datei der gerouteten Drähte für eine Drahtkonfektionierung |
| `implantation exporter-3d` | 3D-Modell: glTF, STEP oder JSON-Szene |

### Ausgaben {#sorties}

| Befehl | Wozu |
|---|---|
| `nomenclature` | die berechnete Stückliste |
| `fourniture ajouter`, `lister`, `modifier`, `supprimer` | Projektartikel: Artikel des Projekts ohne Betriebsmittel (siehe [Projektartikel](09-rapports-et-nomenclatures.md#fournitures)) |
| `positions` | Positionen der Stückliste nummerieren (siehe [Positionen nummerieren](09-rapports-et-nomenclatures.md#numeroter-les-positions)) |
| `rapport ajouter`, `lister`, `generer`, `lignes`, `supprimer`, `figer`, `decouper` | die Auswertungen als Seiten (siehe [Auswertungen](09-rapports-et-nomenclatures.md)) |
| `rapport modele ajouter`, `depuis`, `lister`, `supprimer`, `exporter`, `importer`, `generer` | die Auswertungsvorlagen des Projekts (siehe [Auswertungsvorlagen](09-rapports-et-nomenclatures.md#modeles-de-rapports)) |
| `rapport integrer`, `integres`, `retirer-integre` | die in eine Seite eingebetteten Auswertungen (siehe [Eingebettete Auswertung](09-rapports-et-nomenclatures.md#rapport-integre-dans-une-page)) |
| `exporter` | eine Liste nach einer Exportvorlage des Profils |
| `pdf` | das PDF des Projekts |

### Revisionen, Rückgängig, Mehrbenutzerbetrieb {#revisions-annulation-travail-a-plusieurs}

| Befehl | Wozu |
|---|---|
| `revision creer`, `figer`, `viser`, `montrer` | eine Revision eröffnen, abschliessen und mit Visum versehen; die Revisionen auflisten |
| `revision verifier`, `valider` | geprüft von und freigegeben von, auf einer abgeschlossenen Revision oder einer Seite |
| `revision pages`, `nuages`, `comparer` | Seitenrevisionen, Revisionswolken, Vergleich zweier Revisionen oder zweier Projekte |
| `revision decrire` | Beschreibung und Änderungsgrund einer revidierten Seite |
| `commentaire ajouter`, `lister`, `modifier`, `repondre`, `supprimer`, `importer` | Kommentare; `importer` übernimmt die Kommentare eines geprüften PDF |
| `annuler`, `retablir`, `historique` | der Rückgängig-Stapel (siehe [Rückgängig und Wiederherstellen](16-annuler.md)) |
| `rechercher`, `remplacer` | Text im Projekt suchen und in einem einzigen rückgängig machbaren Vorgang ersetzen (siehe [Im Projekt suchen und ersetzen](02-ecran.md#rechercher-et-remplacer-dans-le-projet)) |
| `verrou lister`, `prendre`, `liberer`, `nettoyer` | die Sperren; `prendre --forcer` übernimmt die eines anderen, `nettoyer` löscht die abgelaufenen |

### Benutzer und Server {#utilisateurs-et-serveur}

| Befehl | Wozu |
|---|---|
| `utilisateur ajouter`, `lister`, `montrer`, `modifier` | einen Benutzer anmelden, anzeigen, umbenennen oder deaktivieren |
| `utilisateur affecter`, `role`, `mot-de-passe` | eine Rolle zuweisen oder entziehen; das Anmeldepasswort |
| `utilisateur delier-oidc` | die Verknüpfung mit dem Konto des Identitätsanbieters (OIDC) lösen: Realm gewechselt, Konto neu angelegt |
| `role initialiser`, `lister`, `creer`, `modifier`, `supprimer` | die Rollen (siehe [Rechte](15-droits.md)) |
| `droit lister` | der Katalog der Rechte |
| `session lister`, `revoquer` | die Anmeldesitzungen am Editor; eine davon schliessen, die eines Benutzers oder die abgelaufenen |
| `api` | den Server des Editors starten |

## Beispiele {#exemples}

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

`--simuler` zeigt, was sich ändern würde, ohne etwas zu schreiben: zuerst ausprobieren, etwa vor einer Nummerierung
oder einem Import.
