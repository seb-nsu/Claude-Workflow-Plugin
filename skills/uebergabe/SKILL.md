---
name: uebergabe
description: Schreibt am Ende einer Sitzung oder eines Laufs eine kurze Übergabe mit Stand, geänderten Pfaden, Belegen, Entscheidungen, offenen Punkten und dem nächsten Schritt, damit eine frische Sitzung ohne Rückfrage weitermachen kann. Verwenden nach jedem Team-Lauf, vor dem Schließen einer Sitzung oder wenn der Mensch "Übergabe", "Stand festhalten" oder "morgen weiter" sagt. Nicht für den Abschluss eines Pakets mit Dokumentation und Lessons Learned: dafür nachziehen.
---

# Übergabe

Eine Übergabe ist das Gedächtnis zwischen zwei Sitzungen. Sie beschreibt, was ist, nicht
was geplant war. Sie braucht kein Team: Die Hauptsitzung schreibt sie selbst.

**Ergebnis:** eine Datei `<notizordner>/uebergabe/<JJJJ-MM-TT>-<kurzname>.md` und die
Datei `<notizordner>/uebergabe/AKTUELL.md`, die auf sie zeigt. `notizordner` steht in
`.claude/workflow.json`; ohne Angabe gilt `docs`. **Schreibrecht:** nur dieser Ordner.

## 1. Stand erheben

Erhebe den Stand aus dem Repository, nicht aus dem Gespräch:

- Branch und Commit (`git rev-parse --short HEAD`, `git rev-parse --abbrev-ref HEAD`).
- Geänderte Pfade seit der letzten Übergabe oder seit dem Abzweig vom Hauptzweig.
- Nicht committete Änderungen (`git status --porcelain`, ohne den Übergabeordner). Gibt es
  welche, frage den Menschen, ob sie zuerst committet werden sollen. Bleiben sie, ist der
  Commit kein Stand: Die Kopfzeile heißt dann `Arbeitsverzeichnis: ungesichert`, und alle
  Belege gelten als „ungesicherter Stand“; sie zählen nicht für `fertig`.
- Ergebnis des Prüfbefehls für genau diesen Commit. Lief er nicht, steht da „nicht
  gelaufen“ und nicht „grün“.

## 2. Schreiben

Die Kopfzeilen haben eine feste Form, weil `workflow:weiter` sie liest:

```markdown
# Übergabe <JJJJ-MM-TT> – <worum es ging>

- Stand: `<commit>` auf `<branch>`
- Phase: <phase und Skill, zum Beispiel entwicklung (team-entwicklung)>
- Arbeitsverzeichnis: <sauber | ungesichert>
- Prüfbefehl: `<befehl>` → <grün | rot | nicht gelaufen>
- Zustand: <in Arbeit | integriert | fertig | abgenommen | ausgeliefert | veröffentlicht>

## Geändert

- `<pfad>`: <was und warum, ein Halbsatz>

## Belege

- <Kriterium oder Aussage> → <Testname, Ausgabe, Aufnahme mit Pfad>

## Entscheidungen

- <Entscheidung>, getroffen von <Mensch | Teamleitung>, weil <Grund>

## Abschluss

- <ID>: <Erledigt | Teilweise erledigt | Nicht erledigt | Schon erledigt | Doppelt> – <Beleg oder Grund; bei Nicht erledigt: entschieden von …>

## Offen

- <Punkt>, zuständig: <Mensch | Rolle | nächste Sitzung>
- blockiert: <Grund>, braucht: <was freischaltet>

## Nächster Schritt

<Ein Schritt, so genau, dass eine frische Sitzung ihn ohne Rückfrage ausführt: welcher
Skill, mit welchen IDs, auf welchem Branch.>
```

Regeln für den Inhalt:

- **Belege gelten für den genannten Stand.** Ein Testlauf von vor drei Commits ist kein
  Beleg für den Stand der Übergabe. Fehlt die Zeile „Arbeitsverzeichnis“, gelten die Belege
  als „nicht geprüft“.
- **Abschluss mit festem Wort.** Jede Story, die in dieser Sitzung ihren Zustand geändert
  hat, steht unter „Abschluss“ mit genau einem der fünf Wörter am Anfang (Bauplan,
  „Abschluss einer Story“ in `referenz/abschluss-und-teilen.md`). Blockiertes steht unter „Offen“ in der Form
  `blockiert: <Grund>, braucht: <was freischaltet>`.
- **Zustände nicht vermischen.** `integriert` (im Branch zusammengeführt), `fertig`
  (Kriterien belegt, Prüfbefehl grün), `abgenommen` (durch `workflow:team-abnahme` und den
  Menschen), `ausgeliefert`, `veröffentlicht` sind fünf verschiedene Dinge.
- **Nichts erfinden.** Kein Häkchen ohne Beleg, keine Entscheidung, die der Mensch nicht
  getroffen hat, keine Abnahme, die nicht stattfand. Was nicht geprüft wurde, steht unter
  „Offen“ als „nicht geprüft“.
- **Kurz.** Eine Übergabe ist eine Seite. Einzelheiten stehen in den Notizordnern der
  Läufe; die Übergabe verweist dorthin.
- Keine Geheimnisse, keine persönlichen Angaben.

## 3. Zeiger setzen

Schreibe `AKTUELL.md` neu:

```markdown
# Aktueller Stand

Neueste Übergabe: [<JJJJ-MM-TT>-<kurzname>](<JJJJ-MM-TT>-<kurzname>.md)

Für eine frische Sitzung: `/workflow:weiter` ausführen. Der Skill gleicht diese Übergabe
mit dem Repository ab und nennt den nächsten Schritt.
```

Ältere Übergaben bleiben liegen. Sie sind der Verlauf des Projekts.

## 4. Melden

Nenne dem Menschen in zwei, drei Sätzen: den Stand, was offen ist und den nächsten Schritt.
Frage, ob die Übergabe committet werden soll, wenn das Projekt seine Notizen versioniert.

<!-- rueckmeldung:anfang (erzeugt von tools/rueckmeldung.py, nicht von Hand ändern) -->
## Rückmeldung zum Skill

Weicht `uebergabe` von dem ab, was hier steht: lies `${CLAUDE_PLUGIN_ROOT}/pruefung/rueckmeldung.md`
und halte es so fest. Nach außen nur mit Zustimmung des Menschen.
<!-- rueckmeldung:ende -->
