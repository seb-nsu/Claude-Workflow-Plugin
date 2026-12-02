# Wege für Umbau und Leistung

Zwei Arten von Arbeit brauchen einen anderen Anfang als eine neue Funktion. Bei beiden
reicht es nicht, Tests für das Neue zu schreiben: Ein Umbau soll das Verhalten gerade
nicht ändern, und eine Leistungsverbesserung lässt sich nur mit einer Messung belegen.

Gilt für `team-entwicklung` und `kleine-aenderung`. Die Teamleitung nennt den Weg im
gemeinsamen Auftrag (`Weg: umbau` oder `Weg: leistung`) und dem Menschen vor dem Start in
einem Satz. Eine Story mischt die Wege nicht mit einer neuen Funktion: Umbau und neue
Funktion sind getrennte Scheiben mit getrennten Commits, der Umbau zuerst.

## Umbau: erst das Verhalten festhalten

Ein Umbau (Code verschieben, zusammenführen, aufteilen, umbenennen, eine Abhängigkeit
tauschen) hat ein einziges Kriterium: **Das beobachtbare Verhalten bleibt gleich.**

1. **Stellen finden.** Liste jede Stelle, die der Umbau berührt, und ihre Aufrufer (Code-Graph
   über `workflow:graph`, sonst Suche). Was dort hängt, gehört in den Auftrag.
2. **Charakterisierungstests.** Der `testautor` schreibt Tests, die das heutige Verhalten
   festhalten, auch wo es seltsam wirkt: normale Fälle, Grenzfälle, Fehlerwege,
   Ausgaben im Wortlaut (Golden Files), Nebenwirkungen wie geschriebene Dateien oder
   Aufrufe nach außen. Anders als sonst sind diese Tests **auf dem alten Stand grün**.
   Fehlt eine Testmöglichkeit (Code nicht aufrufbar), nennt er die kleinste Naht, die ein
   Test bräuchte; die Teamleitung entscheidet mit dem Menschen.
3. **Gegenprobe.** Der `testautor` zeigt für mindestens einen Test je berührter Stelle,
   dass er anschlägt: in einer Wegwerf-Kopie des Projekts außerhalb des Arbeitsordners
   einen Wert im Code ändern, Test rot. Im Projekt selbst ändert er keinen Code, auch nicht
   kurz (Schreibrecht nur für Tests). Ein Test, der bei falschem Verhalten grün bleibt,
   hält nichts fest.
4. **Eigener Commit** mit den Charakterisierungstests, vor jeder Änderung am Code.
5. **Umbauen.** Der `umsetzer` baut um; die Charakterisierungstests ändert niemand. Wird
   einer rot, ist das eine Verhaltensänderung: anhalten und dem Menschen zeigen. Will der
   Mensch die Änderung, wird sie eine eigene Story mit eigenem Kriterium.
6. **Abnahme.** Die Charakterisierungstests sind unverändert und grün (`schwaechen.py`
   zeigt jede Änderung daran). Seltsames Verhalten, das die Tests festhalten, steht als
   offene Frage im Pull Request, nicht als stille Korrektur.

## Leistung: vorher messen, nachher gleich messen

Eine Leistungsverbesserung (Ladezeit, Antwortzeit, Speicher, Durchsatz) ist nur so gut
wie ihre Messung. Ohne Zahl vorher und Zahl nachher unter gleichen Bedingungen gibt es
keinen Beleg.

1. **Kriterium mit Zahl.** Das Kriterium nennt Kennzahl, Zielwert und Bedingung, zum
   Beispiel „p95 der Antwortzeit von /berichte unter 1 s bei 20 gleichzeitigen Anfragen
   auf dem Testdatensatz“. Fehlt die Zahl, klärt die Teamleitung sie mit dem Menschen,
   bevor etwas geändert wird.
2. **Messbefehl.** Ein Befehl, der die Kennzahl ausgibt: `messbefehl` in
   `.claude/workflow.json`, sonst im gemeinsamen Auftrag. Er läuft lokal oder gegen eine
   eigens freigegebene Testumgebung, nie gegen Produktion.
3. **Vorher messen.** Auf dem Ausgangsstand mindestens fünf Läufe nach einem Aufwärmlauf,
   gleiche Maschine, gleiche Daten, gleicher Build-Modus. Notiert werden Median, Streuung
   (kleinster und größter Wert), Commit, Befehl und Bedingungen in
   `belege/gemeinsam/messung-vorher.md`. Streut die Messung so stark, dass der Zielwert
   darin verschwindet, erst die Messung stabil machen.
4. **Ursache vor Änderung.** Erst messen, wo die Zeit hingeht (Profiler, Abfrageplan,
   Netzwerk-Wasserfall), dann ändern. Eine Vermutung ohne Messung ist eine Hypothese im
   Sinne von `workflow:fehlersuche` und wird einzeln geprüft.
5. **Funktion bleibt.** Die vorhandenen Tests bleiben grün; wo das Verhalten berührt wird,
   gilt zusätzlich der Umbau-Weg.
6. **Nachher gleich messen.** Derselbe Befehl, dieselben Bedingungen, dieselbe Zahl der
   Läufe, in `messung-nachher.md`. Eine Verbesserung zählt nur, wenn sie größer ist als
   die Streuung beider Messungen. Der Pull Request nennt beide Zahlen nebeneinander.
7. **Abnahme.** Die Abnahme misst selbst noch einmal (Skill `team-abnahme`). Ist das Modul
   `betrieb` zugeschaltet, prüft der `performance-benchmarker` Aufbau und Auswertung der
   Messung.
