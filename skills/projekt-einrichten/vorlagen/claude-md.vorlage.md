# CLAUDE.md – <Projektname>

<Zwei Sätze: was das Projekt ist, für wen, mit welcher Technik.> Antworten und
Dokumentation auf Deutsch.

## Zuerst lesen

- `<docs/konzept/…>`: Zielbild
- `<docs/backlog.csv>`: Stories mit Akzeptanzkriterien und Status
- `<docs/adr/>`: Architekturentscheidungen
- `<docs/offene-fragen.md>`, `<docs/lessons-learned.md>`

## Befehle

```bash
<installieren>
<alle Prüfungen wie in der CI>
<schnelle Prüfung>
<Anwendung starten>
```

## Regeln

Jede Regel ist eine Aussage, die sich an einem Diff prüfen lässt. „Sauber arbeiten“ ist
keine Regel; „Schemaänderungen nur als neue Migration unter `migrations/`“ ist eine.

1. **<Kurzname>:** <prüfbare Aussage>.
2. **<Kurzname>:** <prüfbare Aussage>.
3. **Erzeugte Dateien** (`<pfad>`) nie von Hand bearbeiten, sondern mit `<befehl>` neu
   erzeugen.
4. **Tests:** <wo sie liegen, wie sie heißen, feste Testdaten, Abdeckung>.
5. **IDs:** Jede Story hat eine ID (`<R1-03>`). Sie steht im Commit, im Namen oder
   Kommentar des Tests und im Pull Request.
6. **Unklarheiten:** nicht still entscheiden. Kleinste plausible Annahme treffen, im Code
   mit `# ASSUMPTION:` markieren, in `<docs/offene-fragen.md>` eintragen.

## Arbeitsweise

- Je Arbeitspaket ein Branch `<release/n-kurzname>` und ein Pull Request gegen `main`.
- Die Akzeptanzkriterien sind die Checkliste im Pull Request. Ein Kriterium gilt erst mit
  grünem Test als erfüllt; Kriterien mit „(manuell)“ bleiben offen.
- Vor dem Merge nimmt ein unabhängiges Team den Pull Request ab
  (`/workflow:team-abnahme`).
- Commit-Nachrichten: `<ID>: <was>`.

## Team

<aus vorlagen/team-abschnitt.md>
