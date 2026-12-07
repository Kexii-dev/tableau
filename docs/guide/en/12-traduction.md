# Translation {#traduction}

There are two languages not to be confused:

- the **user interface language** (menus, messages): **View › Language**, specific to each user;
- the **project language**: that of the texts drawn on the pages, of the reports and of the PDF. It is chosen when the
  project is created.

The texts of the project (page names, device labels, free texts) are **multilingual**, as in EPLAN: each one can
carry a value in French, in German, in English. The page shows the value in the project language.

## Translating the project {#traduire-le-projet}

**Tools › Translate the project** fills in the missing languages from the **dictionary of the profile**. The window
asks for:

- the **segment**: translate the entire entry, sentence by sentence, or word by word (by default: the setting of the
  standard);
- the **case of the translations**: according to the dictionary, upper case, lower case, or first letter upper case;
- "case-sensitive" search in the dictionary.

The final message gives the number of translated texts and of segments missing from the dictionary. The "Translate"
button of the Checks block does the same.

## Translating on input {#traduire-a-la-saisie}

**Tools › Translate on input** (check box): each text entered immediately receives its other languages, if it is in
the dictionary ("Translate on input" in EPLAN).

## Completing the dictionary {#completer-le-dictionnaire}

The texts missing from the dictionary are exported to CSV, completed (by a translator, in a spreadsheet), then come
back into the dictionary of the profile:

```
uv run tableau dictionnaire exporter demo DEMO --fichier a-traduire.csv --langue de
uv run tableau dictionnaire importer exemples/profil-demo a-traduire.csv
uv run tableau --acteur moi projet traduire demo DEMO
```

After the import, reload the profile (`uv run tableau --acteur moi profil charger exemples/profil-demo`) so that the dictionary in the database is up to date.
