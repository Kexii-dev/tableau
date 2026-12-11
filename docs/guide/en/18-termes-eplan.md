# EPLAN terms and tableau {#termes-eplan-et-tableau}

tableau follows EPLAN Electric P8 and Pro Panel. The table below gives, for each concept, the EPLAN term in German and
in English, then the tableau term and where to find it.

## Project and master data {#projet-et-donnees-de-base}

| EPLAN (German) | EPLAN (English) | tableau |
|---|---|---|
| Projekt | Project | project |
| Basisprojekt, Projektvorlage | Basic project, Project template | basic project of the profile; **File › New project from a template…** |
| Stammdaten | Master data | profile: standard and library |
| Projekteigenschaften | Project properties | **Project › Project properties…** |
| Strukturkennzeichen | Structure identifier | structure identifier (`=`, `+`, `&`…); **Project › Structure identifiers…** |
| Seite, Seitennavigator | Page, Page navigator | page; **Project** tab of the left panel |
| Schaltplan allpolig / einpolig | Schematic multi-line / single-line | multi-line / single-line page |
| Übersicht | Overview | overview page |
| Titelblatt / Deckblatt | Title page / Cover sheet | title page |
| Plotrahmen | Plot frame | frame and title block of the page (from the profile) |

## Devices and symbols {#appareils-et-symboles}

| EPLAN (German) | EPLAN (English) | tableau |
|---|---|---|
| Betriebsmittel | Device | device |
| Betriebsmittelkennzeichen (BMK) | Device tag (DT) | device tag (`-K1`) |
| Hauptfunktion, Hilfsfunktion | Main function, Auxiliary function | main function, function |
| Artikel, Artikelverwaltung | Part, Parts management | part; library of the profile |
| Symbol, Variante A–H | Symbol, Variant A–H | symbol, variant A to H (<kbd>Tab</kbd>) |
| Symbolauswahl | Symbol selection | "Symbol selection" window |
| Symbol austauschen | Exchange symbol | right-click › "Exchange symbol…" |
| Betriebsmittelnavigator | Device navigator | device navigator |
| Betriebsmittel nummerieren | Number devices | **Project › Number device tags…** |
| Einfügemodus | Insert mode | **Edit › Insert mode…** |
| Darstellungsart extern | Representation type external | external representation |
| Black Box, Geräteanschlusspunkt | Black box, Device connection point | black box, device connection point |
| SPS-Kasten, SPS-Anschluss | PLC box, PLC connection point | PLC box, PLC connection point |

## Connections and cross-references {#liaisons-et-renvois}

| EPLAN (German) | EPLAN (English) | tableau |
|---|---|---|
| Autoconnecting | Autoconnecting | autoconnecting |
| Winkel, T-Knoten, Doppelabzweig | Angle, T-node, Double junction | angle, T junction, double junction |
| Verbindung zeichnen | Draw connection | connection line (<kbd>F</kbd>) |
| Unterbrechungspunkt | Interruption point | interruption point (<kbd>I</kbd>) |
| Verbindung unterbrechen | Break point (interrupt connection) | break point (<kbd>Ctrl+B</kbd>) |
| Quelle und Ziel vertauschen | Exchange source and target | exchange source and target (right-click a connection) |
| Potenzialdefinitionspunkt | Potential definition point | potential definition point (<kbd>P</kbd>) |
| Verbindungsdefinitionspunkt | Connection definition point | connection definition point (<kbd>L</kbd>) |
| Potenzialnavigator | Potential navigator | potential navigator |
| Verbindungen nummerieren | Number connections | **Project › Number connections…** |
| Kabel automatisch erzeugen | Generate cables automatically | **Project › Generate cables…** |
| Alternativer Querschnitt / Durchmesser | Alternative cross-section / diameter | Cable **Settings…** (`14 AWG`) |
| Querverweis | Cross-reference | cross-reference |
| Kontaktspiegel | Contact image | contact image |
| Paarverweis | Pair cross-reference | pair cross-reference (<kbd>V</kbd>) |

## Terminals, cables, plugs {#bornes-cables-fiches}

| EPLAN (German) | EPLAN (English) | tableau |
|---|---|---|
| Klemmleiste, Klemme | Terminal strip, Terminal | terminal strip, terminal |
| Etagenklemme, Hauptklemme | Multi-level terminal, Main terminal | multi-level terminal, main terminal |
| Brücke, Reserveklemme | Jumper, Spare terminal | jumper, spare terminal |
| Sattelbrücke, direkte Verbindung | Saddle jumper, direct connection | saddle jumper, direct connection (created automatically between two connected terminals of a strip) |
| Klemmleiste bearbeiten | Edit terminal strip | terminal strip window |
| Kabel, Kabeldefinition, Ader, Schirm | Cable, Cable definition, Conductor, Shield | cable, cable definition, conductor, shield |
| Topologie, Routingstrecke, Routingpunkt, Routen | Topology, Routing path, Routing point, Route | topology page, routing path, routing point, **Project › Route the topology** |
| Sammelschienensystem, Sammelschienenadapter, Phasenschienenverbindung | Busbar system, Busbar adapter, Phase busbar connection | busbar system, busbar adapter, phase busbar connection (**Convert to phase busbar…**) |
| Kabel bearbeiten | Edit cable | cable panel; "Change part" |
| Stecker, Stift, Buchse | Plug, Pin, Socket | plug, male pin, female pin |

## Macros {#macros}

| EPLAN (German) | EPLAN (English) | tableau |
|---|---|---|
| Fenstermakro, Seitenmakro | Window macro, Page macro | macro; **Macros** tab |
| Makrokasten | Macro box | macro box (<kbd>K</kbd>) |
| Wertesatz | Value set | value set |
| Symbolmakro | Symbol macro | symbol macro |

## Reports, checks, translation {#rapports-controles-traduction}

| EPLAN (German) | EPLAN (English) | tableau |
|---|---|---|
| Auswertungen, Formular | Reports, Form | reports, form; **Project › Reports…** |
| Stückliste | Bill of materials | bill of materials |
| Stückliste-Navigator | Bill of materials navigator | bill of materials navigator (**Window › Navigators**) |
| Projektartikel | Project part | project part: part of the project without a device (**Add project parts…**) |
| Verbindungsliste | Connection list | connection list |
| Klemmenplan, Kabelplan | Terminal diagram, Cable diagram | terminal diagram, cable diagram |
| Prüfläufe, Prüflaufschema | Check runs, Check run scheme | checks, check scheme |
| Meldungsverwaltung | Message management | messages of the Checks block (processed or not) |
| Online-Prüfung | Online check | online check |
| Übersetzen, Wörterbuch | Translate, Dictionary | **Tools › Translate the project**, dictionary of the profile |
| Bei Eingabe übersetzen | Translate on input | **Tools › Translate on input** |

## Revisions and multi-user work {#revisions-et-travail-a-plusieurs}

| EPLAN (German) | EPLAN (English) | tableau |
|---|---|---|
| Revisionsverwaltung | Revision management | **Project › Revisions…** |
| Revisionsmarke, Revisionswolke | Revision marker, Revision cloud | revision cloud |
| Projekte vergleichen | Compare projects | **Tools › Compare revisions…** |
| Rechteverwaltung, Benutzergruppe | Rights management, User group | rights, role; **Tools › Users and roles…** |
| Mehrbenutzerkonflikt | Multi-user conflict | "Multi-user conflict" window |

## Panel layout and Pro Panel {#implantation-et-pro-panel}

| EPLAN (German) | EPLAN (English) | tableau |
|---|---|---|
| Montageaufbau (interaktiv), Montageaufbau-Navigator | Panel layout (interactive), Panel layout navigator | panel layout page, panel layout navigator |
| Bauraum (Pro Panel, 3D) | Layout space | **View › 3D view of the enclosure** |
| Gehäuse, Montageplatte | Enclosure, Mounting panel | enclosure, mounting panel |
| Tragschiene, Kabelkanal | Mounting rail, Wire duct | rail, wire duct |
| Verlegepfad | Routing path | routing path |
| Verlegebereich | Routing range | routing range |
| Verdrahtungsdurchbruch | Wiring opening | wiring opening |
| Sperrfläche | Restricted area | restricted area |
| Routen | Routing | **Project › Route wires…** |
| Bohrbild, Bearbeitung | Drilling pattern, Machining | machining, drilling plan |
