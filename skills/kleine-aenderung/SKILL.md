---
name: kleine-aenderung
description: Kurzer Weg für eine kleine, klar umrissene Änderung wie einen Tippfehler, einen Fehler mit eindeutigem Fall oder eine kleine Korrektur. Eine Rolle setzt um, der Prüfbefehl läuft, eine frische Prüfrolle nimmt in Kurzform ab. Verwenden, wenn die Änderung höchstens etwa 50 Zeilen an einer Stelle umfasst und nichts Heikles berührt. Nicht für Arbeitspakete mit mehreren Stories: dafür team-entwicklung.
disable-model-invocation: true
---

# Kleine Änderung

> **Ohne Hooks unsicher:** Die Schreibrechte der Rollen setzen die Hooks des Plugins durch. Lädt ein Programm nur die Skills (zum Beispiel über das offene Plugin-Format), gelten sie nicht; dann jede Änderung vom Menschen prüfen lassen.

Lade zuerst den Skill `workflow:bauplan`. Er gilt vollständig, auch Belegpflicht und
„Kein Fall, kein Befund“. Dieser Skill spart Rollen und Text, nicht Belege.

**Zuerst die Eingangsprüfung** aus dem Bauplan mit `--phase entwicklung`, bei einer Story
zusätzlich `--ids <ID>`. Bei Fehlern startet nichts.

## 1. Passt der kurze Weg?

Alle Punkte müssen zutreffen. Trifft einer nicht zu, sag das dem Menschen und schlage
`/workflow:team-entwicklung` vor; der kurze Weg ist dann zu Ende.

- höchstens etwa 50 geänderte Zeilen an einer Stelle (eine Datei oder ein Modul),
- kein neues Akzeptanzkriterium nötig: ein Tippfehler, eine Textkorrektur oder ein Fehler
  mit eindeutigem Fall („diese Eingabe führt zu diesem falschen Ergebnis“),
  ist der Fall noch unklar, zuerst `workflow:fehlersuche`,
- nichts an Anmeldung, Rechten, Geld, Migrationen, öffentlichen Schnittstellen,
  Geheimnissen oder Prüfkonfiguration,
- kein Werkzeug, das Geld kostet.

Nenne dem Menschen in einem Satz, warum der kurze Weg passt, und den Fall.

## 2. Umsetzen

- **Fehler mit Fall:** Zuerst schreibt `workflow:testautor` einen Test, der den Fall
  nachstellt und aus dem erwarteten Grund rot ist. Bei Tippfehlern und reinem Text
  entfällt das.
- **Kleiner Umbau oder kleine Leistungsverbesserung:** Es gilt der passende Weg aus
  `${CLAUDE_PLUGIN_ROOT}/skills/team-entwicklung/referenz/wege.md`. Statt des roten Tests
  schreibt der `testautor` Charakterisierungstests, die auf dem alten Stand grün sind,
  oder die Teamleitung misst vorher. Ohne Test oder Messung vorher ist es kein kurzer Weg.
- Dann setzt `workflow:umsetzer` um, auf der Stufe `guenstig`, mit dem Fall, dem Test und
  der Stelle als Auftrag. Er ändert keinen Test.
- Danach läuft der Prüfbefehl aus `.claude/workflow.json`, genau so, ohne Einengung. Bleibt
  er nach zwei Anläufen rot, halte an und frage den Menschen.
- Wächst der Diff über die Grenze aus Schritt 1 hinaus, halte an: Das ist keine kleine
  Änderung mehr.

## 3. Abnahme in Kurzform

- `python3 ${CLAUDE_PLUGIN_ROOT}/skills/team-abnahme/scripts/schwaechen.py` über den
  Bereich der Änderung. Jeder Treffer ist ein Befund der Art `regel`; „nicht geprüft“
  heißt nicht „sauber“.
- `workflow:code-reviewer` als frischer Unteragent auf der Stufe `standard` liest Fall,
  Test und Diff samt Aufrufern der geänderten Funktion und meldet Befunde mit Art und
  Fall. Er schreibt nur seine Notiz.
- Ein kritischer oder wichtiger Befund beendet den kurzen Weg: Befund dem Menschen zeigen
  und `/workflow:team-entwicklung` oder `workflow:team-abnahme` vorschlagen.

Ablage: `docs/entwicklung/<JJJJ-MM-TT>-klein-<kurzname>/` mit Fall, Ausgabe des
Prüfbefehls, Ausgabe von `schwaechen.py` und der Notiz des Prüfers. Der Zustand heißt
höchstens `fertig`, nie `abgenommen`.

## 4. Abschließen

Committe mit einer Nachricht, die den Fall nennt. Pull Request nur auf Anweisung, dann als
Entwurf mit Text aus einer Datei und ohne schließendes Schlüsselwort (die Hooks lehnen
anderes ab). Melde dem Menschen in zwei, drei Sätzen: Fall, Änderung, Belege und was nicht
geprüft wurde. Eine Übergabe mit `workflow:uebergabe` nur, wenn die Sitzung danach endet.

<!-- rueckmeldung:anfang (erzeugt von tools/rueckmeldung.py, nicht von Hand ändern) -->
## Rückmeldung zum Skill

Weicht `kleine-aenderung` von dem ab, was hier steht: lies `${CLAUDE_PLUGIN_ROOT}/pruefung/rueckmeldung.md`
und halte es so fest. Nach außen nur mit Zustimmung des Menschen.
<!-- rueckmeldung:ende -->
