---
name: fehlersuche
description: Findet die Ursache eines Fehlers, bevor etwas geändert wird: Schleife, die den Fehler zeigt, Hypothesen einzeln prüfen, Fix mit Test. Bei Fehlern, roten Tests oder Abstürzen mit unklarer Ursache und vor jedem zweiten Lösungsversuch.
---

# Fehlersuche

Raten kostet mehr als Suchen. Kein Fix, bevor die Ursache belegt ist.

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
2. Behebe die Ursache an der Stelle, an der sie entsteht, nicht dort, wo sie auffällt.
3. Test grün, danach den vollen Prüfbefehl des Projekts ausführen.
4. Entferne alle Ausgaben mit dem Präfix aus Schritt 2.

## 4. Melden

Ursache in einem Satz, Beleg (Testname), Änderung, widerlegte Hypothesen in einer Zeile.
War die Ursache ein Fallstrick, der wiederkommen kann, schlage eine Zeile für die CLAUDE.md vor.
