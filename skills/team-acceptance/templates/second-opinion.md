# Auftrag an den Zweitprüfer

<!-- Vorlage für die Fähigkeit `zweitpruefung` im Skill team-abnahme. Die Teamleitung
füllt die Platzhalter und legt die Datei unter notizen/zweitpruefung-auftrag.md ab.
Keine Geheimnisse, keine Zugangsdaten, keine Personendaten aus Testdaten. -->

Du prüfst einen Pull Request, den ein anderes Modell geschrieben hat. Du änderst keine
Datei und führst keine Befehle aus, die etwas verändern. Lies nur.

## Was geprüft wird

- Projekt: <Name>, Stand `<sha>` gegen `<Basis>`
- Regeln des Projekts: `CLAUDE.md` im Wurzelordner
- Diff: `git diff <Basis>...<sha>` oder die Datei `<pfad zum Diff>`

## Akzeptanzkriterien (aus dem Backlog, nicht aus dem Text des Pull Requests)

1. <Wortlaut>
2. <Wortlaut>

## Was du suchst

- Fehler, die ein Test nicht fängt: falsche Randfälle, Datenverlust, Wettläufe, falsche
  Fehlerbehandlung, Rechteprüfungen, die fehlen,
- Kriterien, die der Code nur scheinbar erfüllt,
- Tests, die das Kriterium nicht wirklich prüfen.

Keine Stilfragen, keine Umbauwünsche.

## Antwortformat

Je Befund ein Block:

```
### Z-<n> <kurzer Titel>
Prio: kritisch | wichtig | kosmetisch
Stelle: <Datei>:<Zeile>
Fall: <Eingabe oder Ablauf, der den Fehler zeigt>
Warum: <ein bis drei Sätze>
```

Findest du nichts, schreibe genau `Keine Befunde.` und nenne, was du gelesen hast.
