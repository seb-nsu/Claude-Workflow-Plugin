---
name: kleine-aenderung
description: Kurzer Weg für eine kleine, klar umrissene Änderung (Tippfehler, Fehler mit eindeutigem Fall, kleine Korrektur) mit Test zuerst, Prüfbefehl und optionaler Prüfung durch eine frische Prüfrolle. Für Änderungen bis etwa 50 Zeilen an einer Stelle, die nichts Heikles berühren.
disable-model-invocation: true
---

# Kleine Änderung

Die Hauptsitzung setzt selbst um. Dieser Skill spart Text und Rollen, nicht Belege.

## 1. Passt der kurze Weg?

Alle Punkte müssen zutreffen, sonst sag das und hör hier auf:

- höchstens etwa 50 geänderte Zeilen an einer Stelle (eine Datei oder ein Modul),
- ein Tippfehler, eine Textkorrektur oder ein Fehler mit eindeutigem Fall („diese Eingabe
  führt zu diesem falschen Ergebnis“); ist der Fall unklar, zuerst `daily:fehlersuche`,
- nichts an Anmeldung, Rechten, Geld, Migrationen, öffentlichen Schnittstellen,
  Geheimnissen oder der Prüfkonfiguration.

Nenne in einem Satz, warum der kurze Weg passt, und den Fall.

## 2. Umsetzen

1. **Fehler mit Fall:** Schreibe zuerst einen Test, der den Fall nachstellt, und zeige,
   dass er aus dem erwarteten Grund rot ist. Bei Tippfehlern und reinem Text entfällt das.
2. Ändere den Code. Den neuen Test änderst du dabei nicht.
3. Führe den Prüfbefehl aus (`pruefbefehl` in `.claude/workflow.json`, sonst aus der
   CLAUDE.md), genau so, ohne Einengung auf einzelne Tests. Bleibt er nach zwei Anläufen
   rot, halte an und frage.
4. Wächst der Diff über die Grenze aus Schritt 1, halte an: Das ist keine kleine Änderung mehr.

## 3. Prüfung (optional)

`pruefer` in `.claude/workflow.json` legt fest, ob sie läuft: `immer`, `nie` oder ohne Angabe
fragen. Sie kostet einen Unteragenten. Läuft sie: starte
`daily:pruefer` mit Fall, Test und Diff. Ein kritischer oder wichtiger Befund wird dem
Menschen gezeigt, bevor committet wird.

## 4. Abschließen

Committe mit einer Nachricht, die den Fall nennt. Push und Pull Request nur auf Anweisung.
Melde in zwei, drei Sätzen: Fall, Änderung, Beleg (Prüfbefehl grün, Testname) und was
nicht geprüft wurde. Endet die Sitzung danach, schreibe eine Übergabe mit `daily:uebergabe`.
