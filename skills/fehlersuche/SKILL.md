---
name: fehlersuche
description: Findet die Ursache eines Fehlers, bevor etwas geändert wird. Erst eine Feedback-Schleife bauen, die den Fehler zuverlässig zeigt, dann Hypothesen einzeln prüfen, dann mit Test beheben. Verwenden bei Fehlern, Abstürzen, falschen Ergebnissen, roten Tests oder Leistungseinbrüchen, deren Ursache noch nicht klar ist, und immer, bevor ein zweiter Lösungsversuch gestartet wird.
---

# Fehlersuche

Raten kostet mehr als Suchen. Kein Fix, bevor die Ursache belegt ist. Dieser Skill braucht
kein Team: Die Hauptsitzung oder der `umsetzer` folgt ihm selbst. Eine kürzere Fassung steht im
Daily-Plugin; die beiden sind bewusst verschieden und werden nicht angeglichen.

## 1. Schleife bauen

Baue einen Weg, der den Fehler mit einem Befehl zeigt und schnell wiederholbar ist. Davor
nichts anderes tun.

- Bevorzugt: ein fehlschlagender Test an der Stelle, an der der Fehler sichtbar wird.
- Sonst: ein kurzes Skript, ein `curl`, ein CLI-Aufruf mit festen Eingaben, ein Vergleich
  zweier Ausgaben, ein Testlauf im Browser mit Playwright.
- Selten auftretende Fehler: Wiederholungen erhöhen (Schleife mit 50 Läufen, fester Seed),
  bis der Fehler in den meisten Läufen auftritt.

Die Schleife muss das Symptom zeigen, das der Mensch beschrieben hat, nicht ein ähnliches.
Gelingt keine Schleife, halte an und sag, was fehlt (Zugang, Daten, Umgebung).

Gibt es eine Version, in der es noch ging, grenze mit `git bisect run <schleife>` ein.

## 2. Hypothesen prüfen

1. Lies die Fehlermeldung und den Stacktrace vollständig.
2. Schreibe drei bis fünf Hypothesen auf, jede mit einer Vorhersage: „Wenn X die Ursache
   ist, dann zeigt Y …“.
3. Prüfe eine nach der anderen, mit einer Änderung oder Messung pro Lauf. Gezielte
   Ausgaben an den Grenzen (Eingabe, Zwischenergebnis, Ausgabe) helfen; markiere sie mit
   einem gemeinsamen Präfix, damit sie sich später finden und entfernen lassen.
4. Widerlegte Hypothesen streichen und nennen. Nichts beheben, was nicht bestätigt ist.

Nach drei erfolglosen Runden: anhalten und mit dem Menschen sprechen. Oft ist dann eine
Annahme über den Aufbau falsch, nicht der Code an der untersuchten Stelle.

## 3. Beheben

1. Mache die Schleife zu einem dauerhaften Test, wenn sie es noch nicht ist. Er ist rot.
   Im Team schreibt ihn der `testautor`, nicht der `umsetzer` (Bauplan).
2. Behebe die Ursache an der Stelle, an der sie entsteht, nicht dort, wo sie auffällt.
3. Test grün, danach den vollen Prüfbefehl des Projekts (`pruefbefehl` in
   `.claude/workflow.json`) ausführen.
4. Entferne alle Ausgaben mit dem Präfix aus Schritt 2.

## 4. Melden

Ursache in einem Satz, Beleg (Testname), Änderung, widerlegte Hypothesen in einer Zeile.
War die Ursache ein Fallstrick, der wiederkommen kann, schlage einen Eintrag für
`docs/lessons-learned.md` vor (`workflow:nachziehen`).

<!-- rueckmeldung:anfang (erzeugt von tools/rueckmeldung.py, nicht von Hand ändern) -->
## Rückmeldung zum Skill

Weicht `fehlersuche` von dem ab, was hier steht: lies `${CLAUDE_PLUGIN_ROOT}/pruefung/rueckmeldung.md`
und halte es so fest. Nach außen nur mit Zustimmung des Menschen.
<!-- rueckmeldung:ende -->
