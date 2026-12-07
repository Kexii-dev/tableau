# Benutzer und Rechte {#utilisateurs-et-droits}

Die Rechteverwaltung folgt der von EPLAN: **Rechte** (lesen, ändern, eine Revision abschliessen…) werden zu **Rollen**
zusammengefasst (den Benutzergruppen von EPLAN) und den **Benutzern** zugewiesen.

## Die mitgelieferten Rollen {#les-roles-livres}

| Rolle | Was sie erlaubt |
|---|---|
| Lecteur (Leser) | Projekte lesen |
| Projeteur (Projektierer) | Projekte lesen, ändern, anlegen, eine Revision abschliessen |
| Responsable (Verantwortlicher) | zusätzlich: ein Projekt löschen, ein Visum setzen, prüfen, freigeben, die Bibliothek ändern, den Standard laden und veröffentlichen, die Sperre eines anderen übernehmen |
| Administrateur (Administrator) | alles, auch Benutzer und Rollen verwalten |

Eine Rolle wird **für alles**, **für ein Projekt** oder **für eine Struktur eines Projekts** vergeben (`=A1`: nur dort).
Administration, Bibliothek und Standard werden nur für alles vergeben.

Solange kein Administrator angelegt ist, ist die Rechteverwaltung **inaktiv**: alle dürfen alles, wie in EPLAN mit
abgewähltem Kontrollkästchen «Rechteverwaltung aktivieren». Sie wird aktiv, sobald ein aktiver Benutzer die Rolle
Administrator für alles hat (eine nur für ein Projekt vergebene Administratorrolle zählt nicht). Danach muss jeder,
der schreibt, ein angelegter und aktiver Benutzer sein.

Der letzte aktive Administrator kann weder entfernt noch deaktiviert noch gelöscht werden: ernennen Sie zuerst einen
anderen Administrator.

## Einrichten {#mettre-en-place}

```
uv run tableau --acteur dupont role initialiser
uv run tableau --acteur dupont utilisateur ajouter dupont --nom "Jean Dupont" --initiales JD --role administrateur
uv run tableau --acteur dupont utilisateur mot-de-passe dupont
uv run tableau --acteur dupont utilisateur ajouter paul --nom "Paul Martin" --role projeteur
uv run tableau --acteur dupont utilisateur ajouter lea --nom "Léa Roux"
uv run tableau --acteur dupont utilisateur affecter lea lecteur --projet DEMO --profil demo
uv run tableau api --ecriture --authentification mot_de_passe
```

Jeder Befehl, der schreibt, verlangt `--acteur`. Solange die Verwaltung inaktiv ist, wird jeder Name angenommen;
danach muss es der eines angelegten und aktiven Benutzers sein.

Der Editor fragt dann nach Benutzername und Passwort. **Datei › Abmelden** beendet die Sitzung. Eine Anmeldung über
das Firmenverzeichnis (OpenID Connect) ist möglich: siehe `tableau api --help`. Die erste Anmeldung verknüpft den
Benutzer mit seinem Konto im Verzeichnis; ändert sich dieses Konto (Verzeichnis migriert, Konto neu angelegt), wird
die Anmeldung verweigert, bis der Administrator die Verknüpfung löst:
`uv run tableau --acteur admin utilisateur delier-oidc dupont`.

## Im Editor verwalten {#gerer-depuis-l-editeur}

**Extras › Benutzer und Rollen…** (sichtbar für einen Administrator, Server mit `--ecriture` gestartet): die Liste der
Benutzer, ihre Rollen und deren Geltungsbereich. «+ Rolle» weist einem Benutzer eine Rolle zu, für alles, ein Projekt
oder eine Struktur; «Entfernen» nimmt sie weg. Die Benutzer werden in der Befehlszeile angelegt
(`tableau utilisateur ajouter`).

## Nur lesen {#lecture-seule}

Ohne das Recht zu ändern (oder wenn der Server nicht mit `--ecriture` gestartet ist) öffnet sich der Editor **nur
lesend**: die Statusleiste zeigt «Nur lesen», die Änderungsbefehle sind ausgegraut und ihr Tooltip sagt warum. Lesen,
navigieren und das PDF exportieren geht immer.
