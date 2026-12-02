---
name: uebergabe
description: Schreibt am Ende einer Sitzung eine kurze Übergabe (Stand, Pfade, Belege, Offenes, nächster Schritt) für eine frische Sitzung. Vor dem Schließen, vor /clear oder bei "Übergabe", "Stand festhalten", "morgen weiter".
---

# Übergabe

Eine Übergabe ist das Gedächtnis zwischen zwei Sitzungen. Sie beschreibt, was ist, nicht
was geplant war. Eine frische Sitzung mit `daily:weiter` braucht danach nur diese Seite
statt des ganzen Verlaufs.

**Ergebnis:** `<notizordner>/uebergabe/<JJJJ-MM-TT>-<kurzname>.md` und
`<notizordner>/uebergabe/AKTUELL.md`, die auf sie zeigt. `notizordner` steht in
`.claude/workflow.json`; ohne Angabe gilt `docs`. Andere Dateien ändert dieser Skill nicht.

## 1. Stand erheben

Aus dem Repository, nicht aus dem Gespräch:

- Branch und Commit (`git rev-parse --abbrev-ref HEAD`, `git rev-parse --short HEAD`).
- Geänderte Pfade seit der letzten Übergabe oder seit dem Abzweig vom Hauptzweig.
- Nicht committete Änderungen (`git status --porcelain`, ohne den Übergabeordner). Gibt es
  welche, frage, ob sie zuerst committet werden sollen. Bleiben sie, heißt die Kopfzeile
  `Arbeitsverzeichnis: ungesichert`.
- Ergebnis des Prüfbefehls für genau diesen Stand. Lief er in dieser Sitzung schon auf genau
  diesem Stand (danach keine Änderung), übernimm das Ergebnis statt neu zu prüfen. Lief er
  nicht, steht da „nicht gelaufen“, nicht „grün“.

## 2. Schreiben

Die Kopfzeilen haben eine feste Form, weil `weiter` sie liest (auch das Workflow-Plugin):

```markdown
# Übergabe <JJJJ-MM-TT> – <worum es ging>

- Stand: `<commit>` auf `<branch>`
- Arbeitsverzeichnis: <sauber | ungesichert>
- Prüfbefehl: `<befehl>` → <grün | rot | nicht gelaufen>
- Zustand: <in Arbeit | fertig>

## Geändert

- `<pfad>`: <was und warum, ein Halbsatz>

## Belege

- <Aussage> → <Testname oder Ausgabe>

## Entscheidungen

- <Entscheidung>, getroffen von <Mensch>, weil <Grund>

## Offen

- <Punkt>, zuständig: <Mensch | nächste Sitzung>
- blockiert: <Grund>, braucht: <was freischaltet>

## Nächster Schritt

<Ein Schritt, so genau, dass eine frische Sitzung ihn ohne Rückfrage ausführt.>
```

Regeln:

- **Belege gelten nur für den genannten Stand.** Ein Testlauf von vor drei Commits zählt nicht.
- **Nichts erfinden.** Kein Häkchen ohne Beleg, keine Entscheidung, die der Mensch nicht
  getroffen hat. Nicht Geprüftes steht unter „Offen“ als „nicht geprüft“.
- **Kurz:** höchstens eine Seite. Leere Abschnitte weglassen, außer „Nächster Schritt“.
- Keine Geheimnisse, keine persönlichen Angaben.
- **Neue Erkenntnis fürs Projekt** (Prüfbefehl, Fallstrick, Konvention), die in die
  CLAUDE.md gehört: als eigene Zeile unter „Offen“ vorschlagen, nicht selbst eintragen.

## 3. Zeiger setzen

Schreibe `AKTUELL.md` neu:

```markdown
# Aktueller Stand

Neueste Übergabe: [<JJJJ-MM-TT>-<kurzname>](<JJJJ-MM-TT>-<kurzname>.md)

Für eine frische Sitzung: `/daily:weiter` ausführen.
```

## 4. Melden

Nenne in zwei, drei Sätzen Stand, Offenes und den nächsten Schritt. Frage, ob die Übergabe
committet werden soll.
