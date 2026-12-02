# Rückmeldung zu einem Skill

Jeder Skill dieses Plugins verweist am Ende hierher. Weicht ein Skill von dem ab, was in
ihm steht, halte das fest: als Zeile im Protokoll von `pruefung/probelauf.md` des
Workflow-Plugins oder als Eintrag in dessen `docs/backlog.csv`.

Die Meldung nennt den Skill, den Stand des Plugins, was erwartet war und was geschah, ohne
Daten des Projekts. Scheitert dieselbe Aufgabe wiederholt, heißt das Ergebnis
`wiederholt gescheitert`. Eine Meldung nach außen (Issue, Nachricht) geht nur mit
Zustimmung des Menschen.

Erzeugt wird der Verweis von `tools/rueckmeldung.py`; diese Datei ist die einzige Stelle
für den Text.
