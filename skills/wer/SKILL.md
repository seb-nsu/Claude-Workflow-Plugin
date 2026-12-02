---
name: wer
description: Zeigt, welche Rollen, Teams und Workflows es in diesem Plugin gibt, gefiltert auf das aktuelle Projekt, und schlägt für eine beschriebene Aufgabe die passende Ebene vor (einzelne Rolle, Team einer Phase oder ganzer Workflow). Verwenden bei Fragen wie "wen gibt es", "wen nehme ich für X" oder "welches Team passt". Nicht für das Wiederaufnehmen einer unterbrochenen Arbeit: dafür weiter.
---

# Wer macht was

1. Führe im Wurzelverzeichnis des Projekts `python3 <dieser Skill-Ordner>/scripts/ansicht.py`
   aus. Es gibt aus `TEAM.md` (erzeugt aus den Kopfzeilen der Rollendateien, die
   verlässliche Übersicht) nur den Teil aus, der zum Projekt gehört: den Workflow aus
   `.claude/workflow.json` (ohne Angabe `produkt`), die Rollen der Module unter `module` und
   je nicht zugeschaltetem Modul eine Zeile mit Zweck und Rollennamen. Die ganze Datei
   liefert `--alles`, wenn der Mensch nach allem fragt.
2. Lies in der `CLAUDE.md` den Abschnitt „Team“ und sieh nach, ob es eigene Rollen unter
   `.claude/agents/` gibt; sie gehören dazu.
3. **Zeige nur diese Rollen.** Weise in einem Satz darauf hin, wenn eine Aufgabe eine Rolle
   aus einem nicht zugeschalteten Modul nahelegt. Meldet das Skript keinen Workflow
   (außerhalb eines Projekts oder ohne `workflow.json`), frage, ob es um ein Produkt oder
   ein Spiel geht, und rufe es mit `--workflow produkt` oder `--workflow spiel` erneut auf.

4. **Phasen:** Unter `phasen` abgeschaltete Phasen (`false`) lässt du in Übersicht,
   Diagramm und Vorschlägen weg. Nenne bei den übrigen die eingestellte Stufe und, falls
   gesetzt, die Strenge (`strenge` im Projekt oder in der Phase); was dahintersteht, zeigt
   `scripts/katalog.py` im Skill `bauplan`.

## Ohne Aufgabe

Zeige das Diagramm des Workflows und die Rollen des Projekts als Tabelle, gruppiert nach
Phase: Rolle, Kürzel, Sicht in einem Halbsatz. Nenne darunter die Team-Skills und die
eigenen Rollen des Projekts.

## Mit Aufgabe

Wähle zuerst die Ebene (siehe „Drei Ebenen“ im Skill `workflow:bauplan`):

- **Eine Frage oder zweite Meinung** → eine Rolle direkt. Nenne die Rolle und formuliere
  den Satz, mit dem der Mensch sie anspricht. Sag dazu, dass die Antwort nicht
  gegengeprüft ist.
- **Ein Ergebnis, auf das weitergebaut wird** → das Team der Phase. Nenne Phase, Skill,
  Größe (kein Team, klein, voll) und die Rollen mit je einem Halbsatz, warum. Der
  `reality-checker` ist bei jedem Team dabei.
- **Ein neues Vorhaben** → der Workflow von vorn, also `workflow:team-erkundung` oder
  `workflow:spiel-design`.

Nenne außerdem, was fehlt: Rollen, die sinnvoll wären, aber weder im Plugin noch im
Projekt vorhanden sind.

**Reife:** Passen mehrere Wege, schlage zuerst den erprobten vor (Spalte „Erprobt“ unten,
Stand am Anfang jedes Rollensets). Bei einem unerprobten Skill oder Set sag dazu, dass es
der erste echte Lauf ist und Abweichungen nach `pruefung/probelauf.md` gehören.

Halte den Vorschlag kurz und lass ihn bestätigen, bevor ein Team startet.

## Vorhandene Team-Skills

| Skill | Phase | Workflow | Erprobt |
| --- | --- | --- | --- |
| `workflow:team-erkundung` | Erkundung | produkt | nein |
| `workflow:team-konzept` | Konzept | produkt | nein |
| `workflow:spiel-design` | Design | spiel | nein |
| `workflow:spiel-balancing` | Balancing | spiel | nein |
| `/workflow:spiel-produktion` | Produktion | spiel | nein |
| `workflow:team-backlog` | Backlog, Etappen | beide | nein |
| `/workflow:team-entwicklung` | Entwicklung, Einbau | beide | nein |
| `/workflow:kleine-aenderung` | kleine Änderung mit Kurzabnahme | beide | nein |
| `workflow:team-abnahme` | Abnahme eines Pull Requests | beide | nein |
| `/workflow:pr-abschliessen` | abgenommenen Pull Request bis zum Merge führen | beide | nein |
| `/workflow:team-pilot` | Pilot, Spieltest | beide | nein |
| `workflow:review-team` | Stand-Review, Konzept-Review | beide | Muster an einem Spielprojekt erprobt |
| `workflow:nachziehen` | Nachziehen, Veröffentlichung | beide | nein |

Dazu `workflow:bauplan` (Regeln für alle Teams), `workflow:graph` (Rückverfolgung und
Graphen) und `workflow:projekt-einrichten` (einmal je Repository).

Ohne Team, für den Anschluss zwischen Sitzungen: `workflow:uebergabe` (Stand am Ende
festhalten) und `workflow:weiter` (in einer frischen Sitzung wieder aufnehmen). Fragt der
Mensch „wo waren wir“ oder beginnt eine Sitzung ohne Auftrag, schlage `workflow:weiter` vor.

Ohne Team, bei einem Fehler mit unklarer Ursache: `workflow:fehlersuche` (erst eine Schleife,
die den Fehler zeigt, dann Hypothesen einzeln prüfen, dann Fix mit Test).

Ohne Team, wenn ein Skill, eine Rolle oder ein Hook in einer Sitzung anders lief als
beschrieben: `workflow:sitzung-auswerten` (Zeitleiste aus dem Verlauf mit Zeilenbelegen,
Ursache, Rückmeldung).

Soll vorhandener Code umgebaut oder schneller werden, gilt in `/workflow:team-entwicklung`
und `/workflow:kleine-aenderung` der passende Weg aus
`skills/team-entwicklung/referenz/wege.md`: erst das Verhalten mit Tests festhalten oder erst messen.

Das Diagramm des Workflows steht in der Ausgabe des Skripts, das andere mit `--alles` in
`TEAM.md`. Zeige das passende, wenn nach dem Überblick gefragt wird.

<!-- rueckmeldung:anfang (erzeugt von tools/rueckmeldung.py, nicht von Hand ändern) -->
## Rückmeldung zum Skill

Weicht `wer` von dem ab, was hier steht: lies `${CLAUDE_PLUGIN_ROOT}/pruefung/rueckmeldung.md`
und halte es so fest. Nach außen nur mit Zustimmung des Menschen.
<!-- rueckmeldung:ende -->
