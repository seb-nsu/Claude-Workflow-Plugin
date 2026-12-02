---
name: spiel-produktion
description: Plant, erzeugt und prüft die Inhalte eines Spiels, also Grafiken, Posen, Animationen, Ton, Musik und Texte. Erstellt Prompts und Listen nach dem Stil des Projekts, erzeugt aus Startbildern des Menschen Posen, Bewegungen und Sprite-Sheets mit den Werkzeugen des Rechners, prüft fertige Dateien gegen Stil und Technik und hält fest, was mit welchem Werkzeug erzeugt wurde. Verwenden vor dem Erzeugen von Grafiken oder Ton, zum Erzeugen selbst, beim Prüfen gelieferter Dateien und für die Durchsicht eines Stil- oder Audio-Dokuments.
disable-model-invocation: true
---

# Spiel-Produktion

> **Kosten:** Dieser Skill kann kostenpflichtige Werkzeuge aus dem Katalog auslösen. Vor jedem Aufruf nennt er Anzahl und Kosten und wartet auf die Freigabe des Menschen.

Lade zuerst den Skill `workflow:bauplan`. Er gilt vollständig.

**Zuerst die Eingangsprüfung** aus dem Bauplan mit `--phase produktion`.

**Ergebnis:** je Lauf `docs/produktion/<JJJJ-MM-TT>/` mit Auftragsliste oder Prüfbericht.
**Schreibrecht:** Rollen schreiben nur Notizen und Belege. Prompt-Quellen, Listen und
Dateien ändert die Teamleitung oder `/workflow:team-entwicklung`.

Den Einbau ins Spiel macht `/workflow:team-entwicklung`. Dieser Skill sorgt dafür, dass
das Richtige erzeugt wird, erzeugt es mit den Werkzeugen des Rechners und sorgt dafür,
dass nur Geprüftes dort ankommt.

## 1. Rahmen

Lies zuerst die Dateien, die der Plan der Eingangsprüfung unter „Vorgehen des Projekts“
nennt (`anleitungen.produktion`). Dort steht, wie dieses Projekt mit seinen Werkzeugen
arbeitet, welche Wege gescheitert sind und was es kostet. Was dort steht, geht den
allgemeinen Abläufen in diesem Skill vor. Dann die Dokumente, die den Stil festlegen
(Grafik-Stil, Prompt-Bausteine, Audio-Dokument). Sie gehen jeder Rolle vor. Stelle fest:

- Welche Dateien sind **erzeugt** und werden nie von Hand bearbeitet? Sie gehören unter
  `gesperrt` in `.claude/workflow.json`; nur ihre Quellen werden geändert.
- Wo liegt die eine Liste offener Inhalte? Gibt es mehrere, ist das der erste Befund.
- Welche festen Maße gelten (Auflösung, Palette, Größen, Lautstärke, Formate)?
- Was verlangt die Veröffentlichung (KI-Offenlegung, Lizenzen, Protokoll der Erzeugung)?

Womit erzeugt und bearbeitet wird, steht nicht in diesem Skill, sondern im Plan der
Eingangsprüfung: Das Projekt nennt unter `faehigkeiten.produktion` die Fähigkeiten, der
Katalog des Rechners das Werkzeug dazu. Es gelten die Regeln „Fähigkeiten und Werkzeuge“
im Bauplan, vor allem: kostenpflichtige Aufrufe nur nach Freigabe mit genannter Anzahl,
und fehlt ein Werkzeug, wird aus der Auftragsliste eine Liste für den Menschen.

## 2. Drei Arten von Lauf

Kläre mit dem Menschen, welcher Lauf ansteht, und lies dann nur dessen Datei in diesem
Skill-Ordner. Sie enthält Rollen, Ablauf und Belege des Laufs.

| Lauf | Wann | Datei |
| --- | --- | --- |
| A. Vor dem Erzeugen: Aufträge | Prompts, Maße und Listen, bevor etwas erzeugt wird | `referenz/lauf-a-auftraege.md` |
| B. Erzeugen | Aufträge aus Lauf A mit den Werkzeugen des Rechners erzeugen, nach Kostenliste und Freigabe | `referenz/lauf-b-erzeugen.md` |
| C. Nach dem Erzeugen: Prüfung | gelieferte oder erzeugte Dateien gegen Stil und Technik prüfen | `referenz/lauf-c-pruefung.md` |

Die Reihenfolge ist A, B, C. Eingebaut wird erst nach Lauf C und dem OK des Menschen.

## 3. Regeln

- Kein Bild mit echten Personen, geschützten Figuren oder Marken; Parodie nur nach den
  Regeln des Projekts.
- Jede Erzeugung wird im Protokoll des Projekts festgehalten (Werkzeug, Datum, Prompt-ID),
  wenn die Veröffentlichung das verlangt.
- Erkenntnisse zu Werkzeugen („dieser Begriff wird blockiert“, „diese Ansicht gelingt
  nicht“) gehen als Vorschlag in die Lessons Learned, nicht nur in den Prompt.

## 4. Übergabe

An `/workflow:team-entwicklung`: die geprüften Dateien mit ihren IDs als Arbeitspaket für
den Einbau. Funde der Prüfung, die neue Dateien brauchen, gehen zurück in Lauf A.

<!-- rueckmeldung:anfang (erzeugt von tools/rueckmeldung.py, nicht von Hand ändern) -->
## Rückmeldung zum Skill

Weicht `spiel-produktion` von dem ab, was hier steht: lies `${CLAUDE_PLUGIN_ROOT}/pruefung/rueckmeldung.md`
und halte es so fest. Nach außen nur mit Zustimmung des Menschen.
<!-- rueckmeldung:ende -->
