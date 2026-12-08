# Écarts EPLAN : contrôles et gestion des messages (15-checks)

D'après la référence EPLAN d'OpenECraft, fork Wildness7471, branche docs/eplan-reference, MIT/Apache-2.0 ; sources eplan.help 2027. Vérifié dans tableau le 2026-12-08 par lecture du code et de la doc (aucun test lancé).

Remarque de fond : tableau nomme ses règles par code (`reperage.doublon`, `cable.pe`…, catalogue `src/tableau/regles.py`, `tableau regles lister`) au lieu des numéros de message à six chiffres d'EPLAN ; les schémas de vérification vivent dans le standard (`Standard.controles`, `SchemaControle`), chaque règle avec `actif`, `gravite` et `mode` (`hors_ligne`, `en_ligne`).

## Comptes

| ✅ | ◐ | ❌ | — | ? | Total |
|---|---|---|---|---|---|
| 15 | 9 | 7 | 9 | 0 | 40 |

| Prio A | Prio B | Prio C |
|---|---|---|
| 0 | 0 | 16 |

## Écarts (◐, ❌, ?)

| ID | Capacité EPLAN (courte) | tableau | État | Prio | Où / ce qui manque |
|---|---|---|---|---|---|
| E-15-014 | Contrôle hors ligne et sa portée (projet, structure, pages) | projet, structure ou pages | ✅ | B | lot B13 : `tableau projet controler --structure +S01 --page P`, `GET …/controles?structure=&page=`, clic droit sur une page ou un niveau de structure de l'arborescence › « Contrôler ces pages » (ligne « Portée », bouton « Tout le projet ») ; seuls restent les constats qui touchent ces pages (`PorteeConstats` : la page nommée, ou les pages où l'appareil est représenté) ; comme EPLAN, les constats du projet entier et des appareils non représentés n'appartiennent qu'au contrôle du projet ; le calcul reste celui du projet entier (filtre des constats) |
| E-15-023 | Limiter la liste à la sélection | case « Limiter à la sélection » | ✅ | B | lot B13 : case du bloc Contrôles (retenue) : appareils sélectionnés sur la page, sinon choisis dans la liste du navigateur d'appareils, sinon pages choisies dans l'arborescence (Maj+clic), sinon page ouverte ; la liste suit la sélection ; chaque constat porte `pages` et `appareil` (`GET /projets/{id}/schema`) ; pas de point d'exclamation sur les fonctions fautives des navigateurs |
| E-15-001 | Vérification d'un projet revenu d'un partenaire | comparaison de projets | ◐ | C | `tableau revision comparer` (deux projets : ajouté, modifié, supprimé) ; pas de vérification en quatre critères |
| E-15-002 | Projet de comparaison et projet entrant | comparaison de deux projets | ◐ | C | idem |
| E-15-003 | Procédure de vérification en sept étapes | non | ❌ | C | — |
| E-15-004 | Schéma de comparaison des réglages | non | ❌ | C | — |
| E-15-005 | Schéma de comparaison des propriétés | non | ❌ | C | la comparaison porte sur tous les objets, sans choix de propriétés |
| E-15-006 | Schéma de contrôle propre à la vérification | non | ❌ | C | — |
| E-15-007 | Dialogue « Vérifier le projet » | non | ❌ | C | — |
| E-15-008 | Résultat de la vérification (onglets) | rapport de comparaison | ◐ | C | page `comparaison` ; pas de synthèse par critère |
| E-15-012 | Dialogue de réglage des messages et contrôles | YAML du standard | ◐ | C | schéma choisi dans l'éditeur ; son contenu s'édite dans le profil (`tableau regles schema` le montre) |
| E-15-017 | Nombre maximal de messages | non | ❌ | C | — |
| E-15-021 | Indicateur « traité » et recontrôle des seuls messages traités | traité ✅ | ◐ | C | `tableau message traiter`, case « traité » ; pas d'option « contrôler seulement les messages traités » |
| E-15-022 | Filtre de messages (classes, métiers, catégories) | masquer les traités | ◐ | C | pas de filtre par domaine ni par gravité |
| E-15-025 | Texte du message affiché sur le dessin | marque sur l'objet fautif | ◐ | C | vérification en ligne : bandeau et marque dans l'éditeur ; pas de texte sur le dessin |
| E-15-026 | Aide et correction proposée par message | libellé et gabarit | ◐ | C | info-bulle « règle, gravité » ; pas de description longue avec causes et corrections |
| E-15-032 | Contrôles et messages propres par l'API | non | ❌ | C | règles dans le noyau ; pas de point d'extension pour une règle externe |
| E-15-039 | Menu contextuel de la liste (effacer l'affichage…) | aller à l'objet | ◐ | C | pas de « effacer l'affichage » |

## Présent (✅)

- E-15-009 : schéma de vérification nommé (`SchemaControle`, choisi par projet : `tableau projet schema-controle`, liste « Schéma » du panneau)
- E-15-010 : numéro, classe et catégorie d'un message (code `domaine.regle`, domaine, gravité ; `regles.py`)
- E-15-011 : types de contrôle non / hors ligne / en ligne (`actif`, `mode` de `ReglageControle`)
- E-15-013 : catégories erreur, avertissement, note (`Gravite` : erreur, avertissement, info ; gravité changeable par schéma)
- E-15-015 : vérification en ligne pendant la saisie (`db/en_ligne.py`, en-tête `X-Tableau-Constats`, bandeau de l'éditeur)
- E-15-016 : lancer le contrôle avec un schéma (`tableau projet controler --schema`)
- E-15-018 : ce que vérifie le contrôle (repères, points non raccordés, renvois orphelins, potentiels, câbles, fiches, automates, implantation, nomenclature ; `docs/architecture/inventaire-eplan.md` § 10)
- E-15-019 : colonnes de la liste (gravité, règle, objet, message, état traité)
- E-15-020 : saut du message vers l'objet (clic ou Entrée : page ouverte, objet sélectionné ; `docs/guide/11-controles.md`)
- E-15-024 : texte du message dans la langue de l'interface (`textes_controles/fr / de / en.yaml`, `?langue=`)
- E-15-027 : contrôle des données d'articles (`tableau biblio verifier`, `bibliotheque/controle.py`)
- E-15-036 : gestion des messages dans son ensemble (schémas, en ligne et hors ligne, messages traités avec commentaire et portée)
- E-15-040 : catalogue des messages par classe (`tableau regles lister`, par domaine)

## Hors cible (—)

- E-15-028, E-15-029, E-15-035 : messages système d'EPLAN (journal de session Windows) ; tableau a son journal des écritures, d'un autre usage
- E-15-030, E-15-031 : action `check` et service .NET (équivalent : `tableau projet controler`, `GET …/controles`)
- E-15-033, E-15-034, E-15-037, E-15-038 : énumérations et collections de l'API .NET
