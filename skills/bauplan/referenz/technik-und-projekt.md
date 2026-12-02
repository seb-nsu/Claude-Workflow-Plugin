<!-- Begleitdatei des Skills bauplan. Der Kern steht in ../SKILL.md und gilt immer. -->

# Bauplan: Technik und Projekt

## Graphen

Führt das Projekt einen Graphen oder eine Rückverfolgung (Skill `workflow:graph`), bringt
die Teamleitung beides vor dem Start auf den geprüften Stand und nennt im gemeinsamen
Auftrag, wo es liegt. Rollen nutzen den Graphen, um Stellen zu finden. Als Beleg nennen sie
die Datei mit Zeile, nicht den Graphen.

Alles, worauf später verwiesen wird, trägt eine ID: Quellen `Q-`, Annahmen `A-`, Stories
und Regeln nach dem Muster des Projekts, Befunde aus dem Pilot `F-`. Die Rückverfolgung
verbindet sie von der Erkundung bis zum Test.

## Was technisch durchgesetzt wird

Das Plugin bringt zwei Hooks mit, die bei jedem Werkzeugaufruf laufen:

- **Schreibrecht:** Jede Rolle hat in ihren Kopfzeilen ein Feld `schreibrecht`
  (`notizen`, `tests`, `doku`, `code`). Ein Schreibversuch außerhalb des Bereichs wird
  abgelehnt, und die Rolle bekommt den Grund genannt. Prüfrollen können also keinen Code
  ändern, der Umsetzer keine Tests, niemand außer der Teamleitung die `CLAUDE.md`.
- **Gesperrte Pfade:** Was das Projekt in `.claude/workflow.json` unter `gesperrt`
  einträgt (erzeugte Dateien), kann niemand von Hand ändern, auch die Hauptsitzung nicht.
- **git:** Prüfrollen, Testautor und Doku-Nachzieher können nicht committen, zurücksetzen
  oder pushen. Der Umsetzer committet, pusht aber nicht.
- **Prüfung vor Commit:** Nennt das Projekt unter `vor_commit` einen Befehl, läuft er vor
  jedem `git commit`. Schlägt er fehl, findet der Commit nicht statt.
- **Feste Sperren für jede Rolle** (`hooks/schutz.mjs`): kein Code aus dem Netz in einen
  Interpreter, kein Schreiben auf Einstellungen, Projektdatei, Git-Hooks und
  Shell-Startdateien (auch nicht über die Shell), nichts dauerhaft einrichten. Rollen mit
  `schreibrecht: code` ändern keine Testkonfiguration. Diese Sperren versagen geschlossen.
- **Pull Requests:** `gh pr create` und `gh api …/pulls` laufen nur als Entwurf, mit dem
  Text aus einer Datei und ohne schließende Schlüsselwörter (`closes #12`). Das gilt auch
  für die Hauptsitzung.

Sonstige Schreibzugriffe über die Shell (Umleitungen, `sed -i`) hält vorher kein Hook auf.
Sie fängt die **Nachprüfung** (`hooks/nachpruefung.mjs`): Beim Start einer Rolle mit
`schreibrecht` hält sie den Stand von `git status` fest, beim Ende vergleicht sie. Liegt eine
geänderte Datei außerhalb des Bereichs, endet die Rolle noch nicht, sondern macht ihre eigene
Änderung rückgängig; was sie nicht selbst geändert hat, nennt sie im Bericht. Beim zweiten
Ende meldet der Hook verbliebene Dateien der Hauptsitzung. Ohne Git prüft er nichts.
Die Kontrolle mit `git status` nach dem Lauf bleibt. Wird ein Aufruf abgelehnt, sucht die Rolle
keinen Umweg, sondern meldet der Teamleitung, was sie gebraucht hätte.

## Was das Projekt beisteuert

In der `CLAUDE.md` des Projekts steht ein Abschnitt „Team“ mit:

- dem Rollenset (Name eines Sets aus diesem Plugin oder eine eigene Liste),
- der Definition von „Beleg“ für dieses Projekt,
- den Schreibbereichen je Rolle,
- den Prüfbefehlen, die vor jedem Ergebnis laufen müssen,
- eigenen Fachrollen unter `.claude/agents/`, falls vorhanden,
- Graph und Rückverfolgung, falls vorhanden, mit dem Befehl zum Neubauen.

Was Maschinen lesen müssen, steht zusätzlich in `.claude/workflow.json`: Prüfbefehl,
Prüfung vor Commit, Pfad des Backlogs, abweichende Schreibbereiche, gesperrte Pfade.

Fehlt der Abschnitt, schlägt die Teamleitung Werte vor, lässt sie bestätigen und verweist
auf `workflow:projekt-einrichten`.
