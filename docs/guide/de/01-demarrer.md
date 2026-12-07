# Erste Schritte {#demarrer}

tableau läuft als kleiner Server. Sie arbeiten danach im Webbrowser, unter der Adresse, die der Server anzeigt. Auf
den Arbeitsplätzen der Zeichner ist nichts zu installieren: Nur der Server braucht das Programm.

## Was Sie brauchen {#ce-qu-il-faut}

- Python 3.12 und das Werkzeug `uv` auf dem Server-Rechner.
- Eine Datenbank: eine einfache **SQLite**-Datei zum Ausprobieren oder für die Arbeit allein, **PostgreSQL** für die
  Arbeit zu mehreren.
- Ein in die Datenbank geladenes **Profil**: der Standard und die Bibliothek Ihrer Organisation (Symbole, Artikel,
  Schriftfelder, Formulare für Auswertungen, Kennzeichnungsregeln). Es übernimmt die Rolle von Basisprojekt und
  Stammdaten in EPLAN. Der Ordner `exemples/profil-demo` ist ein Beispiel dafür.

Installieren Sie im Programmordner einmal die Abhängigkeiten:

```
uv sync --all-extras
```

## Mit dem Demoprojekt ausprobieren {#essayer-avec-le-projet-de-demonstration}

Der kürzeste Weg: eine fertige SQLite-Datenbank mit einem vollständigen Schaltkasten (Schaltplan, SPS, Klemmen, Kabel,
Aufbau, Auswertungen, Revisionen).

```
uv run python exemples/demo_editeur.py demo.db
uv run tableau --db sqlite:///demo.db --acteur demo api --ecriture
```

Öffnen Sie danach <http://127.0.0.1:8000/editeur/> im Browser. Der Startbildschirm zeigt das Projekt `DEMO`: Klicken
Sie auf seine Kachel, um es zu öffnen.

![Startbildschirm](images/accueil.jpg)

- `--ecriture` erlaubt Änderungen. Ohne diese Option öffnet sich der Editor schreibgeschützt.
- `--acteur demo` ist der Name, der bei jeder Änderung ins Protokoll geschrieben wird (ohne Anmeldung mit Passwort).
- `--port 8080` ändert den Port; `--hote 0.0.0.0 --hote-autorise serveur.atelier` macht den Server von den anderen Arbeitsplätzen unter diesem Namen erreichbar (ohne `--hote-autorise` werden nur localhost, 127.0.0.1 und [::1] akzeptiert). Ohne Anmeldung mit Passwort handelt jeder, der den Port erreicht, unter dem Namen von `--acteur`.

## Eigene Datenbank vorbereiten {#preparer-sa-propre-base}

1. Wählen Sie die Datenbank. Für SQLite ein Dateipfad; für PostgreSQL die Adresse des Datenbankservers:

   ```
   export TABLEAU_DB_URL=sqlite:///atelier.db
   export TABLEAU_DB_URL=postgresql+psycopg://tableau:motdepasse@serveur:5432/tableau
   ```

   Ohne diese Variable akzeptiert jeder Befehl `--db` mit derselben Adresse.

2. Legen Sie die Tabellen an oder aktualisieren Sie sie (nach jedem Programm-Update wiederholen):

   ```
   uv run tableau db migrer
   ```

3. Laden Sie Ihr Profil und veröffentlichen Sie seine Version des Standards:

   ```
   uv run tableau --acteur moi profil verifier exemples/profil-demo
   uv run tableau --acteur moi profil charger exemples/profil-demo --publier
   ```

4. Starten Sie den Server mit Schreibrecht:

   ```
   uv run tableau --acteur moi api --ecriture
   ```

Ist die Datenbank nicht aktuell, meldet das Programm dies und schlägt `tableau db migrer` vor.

## Mehrbenutzerbetrieb {#travailler-a-plusieurs}

Für mehrere Zeichner nehmen Sie PostgreSQL und die Anmeldung mit Passwort: Jeder arbeitet unter seinem Namen, mit
seinen Rechten. Siehe [Benutzer und Rechte](15-droits.md) und [Revisionen und Mehrbenutzerbetrieb](14-revisions-et-travail-a-plusieurs.md).

```
uv run tableau api --ecriture --authentification mot_de_passe
```

## Wie geht es weiter {#et-ensuite}

- [Der Bildschirm](02-ecran.md), um sich zurechtzufinden.
- [Projekte und Seiten](03-projets-et-pages.md), um Ihr erstes Projekt anzulegen.
