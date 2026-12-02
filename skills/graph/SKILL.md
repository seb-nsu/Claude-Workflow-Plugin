---
name: graph
description: Macht Zusammenhänge eines Projekts sichtbar und für die Teams abfragbar. Erzeugt die Rückverfolgung von Story über Code und Test bis zur Dokumentation anhand der IDs, bindet einen Code- und Wissensgraphen (graphify oder code-review-graph) ein und legt fest, wie die Teams ihn in jeder Phase verwenden. Verwenden für Fragen wie "was hängt an X", "welche Story hat keinen Test", vor einem Review oder einer Abnahme und beim Einrichten eines Projekts.
---

# Graphen

Es gibt drei Arten von Graph. Sie haben verschiedene Quellen und sind verschieden
verlässlich.

| Art | Quelle | Verlässlichkeit | Erzeugt durch |
| --- | --- | --- | --- |
| **Team-Übersicht** | Kopfzeilen der Rollen im Plugin | exakt | `tools/team_uebersicht.py` im Plugin, steht in `TEAM.md` des Skills `wer` |
| **Rückverfolgung** | IDs in Backlog, Code, Tests, Doku, Commits | exakt, soweit IDs verwendet werden | `scripts/rueckverfolgung.py` in diesem Skill |
| **Code- und Wissensgraph** | Code über Syntaxbaum, Dokumente über ein Sprachmodell | Code-Kanten exakt, Dokument-Kanten können fehlen oder geraten sein | graphify oder code-review-graph im Projekt |

**Grundregel:** Ein Graph ist eine Ansicht, keine Quelle. Die Wahrheit steht in Backlog,
Code, Tests und Dokumenten. Eine Kante im Graphen ist nie allein ein Beleg; sie zeigt, wo
der Beleg zu finden ist. Kanten aus Dokumenten prüfst du an der Fundstelle nach, bevor du
dich darauf stützt.

## Rückverfolgung erzeugen

```
python3 <dieser Skill-Ordner>/scripts/rueckverfolgung.py --backlog <pfad/zur/backlog.csv> \
    --ausgabe docs/rueckverfolgung.md
```

Das Skript liest die IDs aus der ersten Spalte des Backlogs und sucht sie in allen
versionierten Textdateien und in den Commit-Nachrichten. Ergebnis:

- je Story die Fundstellen in Tests, Code, Dokumentation und Commits,
- **Lücken:** Stories ohne Test, Stories ohne Code, erledigte Stories ohne beides,
- ein Mermaid-Diagramm je Epic oder Release mit dem Anteil belegter Stories,
- mit `--json <datei>` dieselben Daten zum Weiterverarbeiten.

Die Datei ist erzeugt und wird nicht von Hand bearbeitet. Sie ist nur so gut wie die
Disziplin bei den IDs: Eine Story, deren Test die ID nicht nennt, erscheint als Lücke.
Das ist gewollt, weil es genau diese Disziplin sichtbar macht.

Hat das Projekt kein Backlog als CSV, sondern Regeln oder Arbeitspakete mit IDs in
Markdown, übergib die IDs mit `--ids <datei>` (eine ID je Zeile) oder `--muster <regex>`.

### IDs über alle Phasen

| Präfix | Was | Entsteht in |
| --- | --- | --- |
| `Q-` | Quelle | Erkundung |
| `A-` | Annahme | Erkundung, Konzept, Design, Balancing |
| Muster des Projekts (`R1-03`, `E07-02`, `LIZ-R12`) | Story oder Regel | Backlog, Spiel-Design |
| `F-` | Befund aus Pilot oder Spieltest | Pilot |

Das Muster für Stories und Regeln steht in `.claude/workflow.json` unter `id_muster`
(regulärer Ausdruck). Projekte ohne Backlog als CSV, etwa Spiele mit Regel-IDs in der
Spezifikation, rufen das Skript damit auf:

```
python3 <dieser Skill-Ordner>/scripts/rueckverfolgung.py --muster '<id_muster>' \
    --ausgabe docs/rueckverfolgung.md
```

Für die Kette von der Idee bis zur Änderung genügt, dass jede Stufe die ID der vorigen
nennt: Das Konzept nennt `Q-` und `A-`, die Story den Konzeptabschnitt, der Test die
Story, der Pilot-Befund die Story oder Annahme, die Folge-Story den Befund (`F-`).

## Code- und Wissensgraph einbinden

Welches Werkzeug zu welchem Projekt passt:

| Projekt | Empfehlung |
| --- | --- |
| Großes Code-Repository mit Pull Requests, Review steht im Vordergrund | code-review-graph (Auswirkung einer Änderung, inkrementell, als MCP-Server) |
| Viel Dokumentation neben Code, SQL und Konfiguration, Verständnis steht im Vordergrund | graphify (ein Graph über alles, interaktive `graph.html`, Abfragen nach Pfad und Erklärung) |
| Überwiegend Grafiken, Szenen und Daten, wenig Code | keins; eigene Prüf- und Aufnahmeskripte bringen mehr |
| Unter etwa 5.000 Zeilen | keins |

Nur ein Werkzeug je Projekt. Installation und Aufruf stehen im README des jeweiligen
Werkzeugs und ändern sich; lies es vor dem Einrichten, statt Befehle aus dem Gedächtnis zu
verwenden. Halte im Abschnitt „Team“ der `CLAUDE.md` fest:

```markdown
- **Graph:** <werkzeug>, Ausgabe unter `<ordner>`, neu bauen mit `<befehl>`
- **Rückverfolgung:** `docs/rueckverfolgung.md`, neu erzeugen mit `<befehl>`
```

Ob der Ausgabeordner des Werkzeugs versioniert wird, entscheidet das Projekt. Die
Rückverfolgung wird versioniert, damit Änderungen im Diff sichtbar sind.

## Verwendung in den Phasen

| Phase | Graph wird verwendet für | Wer |
| --- | --- | --- |
| Konzept | Bestand verstehen: welche Module und Dokumente betrifft die Idee | `software-architect` |
| Backlog | Abdeckung Konzeptabschnitt × Story; betroffene Module je Arbeitspaket, damit Pakete sich nicht überschneiden | Teamleitung, `software-architect` |
| Entwicklung | Scheiben schneiden: was hängt an den Stellen, die geändert werden; Aufrufer und Tests einer Funktion | Teamleitung, `umsetzer` |
| Abnahme | Auswirkung des Diffs: welche Aufrufer und Tests sind betroffen, die der Diff nicht anfasst; Kriterium → Test über die Rückverfolgung | `leitplanken-pruefer`, `code-reviewer` |
| Review | Gemeinsamer Beleg vor dem Start der Rollen; zentrale Knoten und Module ohne Tests als Hinweise, wo genauer zu prüfen ist | alle Rollen |
| Erkundung | kein Code-Graph; Quellen und Annahmen bekommen IDs | Teamleitung |
| Pilot, Spieltest | Befunde (`F-`) verweisen auf Stories, Regeln und Annahmen | `feedback-synthesizer` |
| Spiel-Design | Regel-IDs als `id_muster`; Abhängigkeiten von Rätseln und Systemen als Mermaid-Diagramm | Teamleitung, `game-designer` |
| Balancing | Regel-ID → Wert im Datenblatt → Golden-Test | `economy-designer` |
| Produktion | kein Graph; IDs je Motiv und Klang in der Auftragsliste | Teamleitung |
| Nachziehen | Neu bauen; Lücken melden; Diagramm in der Dokumentation aktualisieren | `doku-nachzieher` |

**Vor einem Team-Lauf:** Graph und Rückverfolgung auf den geprüften Stand bringen und im
gemeinsamen Auftrag nennen, wo sie liegen und wie man sie abfragt. Ein Graph von einem
älteren Stand wird nicht verwendet.

**In den Notizen:** Wer einen Fund über den Graphen gefunden hat, nennt als Beleg die
Datei mit Zeile, nicht den Graphen.

## Grafiken für die Dokumentation

- **Ablauf und Rollen:** die Mermaid-Diagramme in `TEAM.md` des Skills `wer`, eines je
  Workflow.
- **Stand des Backlogs:** das Diagramm in `docs/rueckverfolgung.md`.
- **Architektur:** die Ansicht des Graph-Werkzeugs (bei graphify `graph.html`). Für die
  Dokumentation einen Ausschnitt als Mermaid-Diagramm in die Architekturbeschreibung
  übernehmen und dort das Datum des Stands nennen.

Mermaid-Diagramme stehen als Text im Repository, werden von GitHub dargestellt und
ändern sich nachvollziehbar im Diff.

<!-- rueckmeldung:anfang (erzeugt von tools/rueckmeldung.py, nicht von Hand ändern) -->
## Rückmeldung zum Skill

Weicht `graph` von dem ab, was hier steht: lies `${CLAUDE_PLUGIN_ROOT}/pruefung/rueckmeldung.md`
und halte es so fest. Nach außen nur mit Zustimmung des Menschen.
<!-- rueckmeldung:ende -->
