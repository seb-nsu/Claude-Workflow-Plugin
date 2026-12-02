## Team

Die Arbeit in Teams folgt dem Plugin `workflow` (Skill `workflow:bauplan`).

- **Rollenset Review:** `<rolle>`, `<rolle>`, `<rolle>`, dazu `evidence-collector`,
  `workflow-optimizer`, `reality-checker`
- **Rollenset Abnahme:** `leitplanken-pruefer`, `<fachrolle oder code-reviewer>`,
  `reality-checker`
- **Eigene Rollen:** `<name>` unter `.claude/agents/` (prüft gegen `<dokument>`)
- **Beleg:** <was hier als Beleg zählt>
- **Prüfbefehle:** `<befehl>` (dieselben Prüfungen wie die CI)
- **Schreibbereiche:**
  - Prüfrollen: nur `docs/<phase>/<Datum>/`
  - `testautor`: `<testordner>`
  - `umsetzer`: je Scheibe laut gemeinsamem Auftrag, übliche Bereiche `<ordner>`, `<ordner>`
  - `doku-nachzieher`: `docs/`, `CHANGELOG.md`
- **Nicht anfassen:** <erzeugte Dateien und ihr Erzeuger, gemeinsame Pfade>
- **Rückverfolgung:** `docs/rueckverfolgung.md`, neu erzeugen mit `<befehl>`
- **Graph:** <werkzeug oder „keiner“>, Ausgabe unter `<ordner>`, neu bauen mit `<befehl>`
- **Orte:** Konzept `<pfad>`, Backlog `<pfad>`, Arbeitspakete `<pfad>`, Entscheidungen
  `<pfad>`, offene Fragen `<pfad>`, Lessons Learned `<pfad>`
