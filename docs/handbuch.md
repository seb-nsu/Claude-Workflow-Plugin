# Handbuch des Workflow-Plugins

Einstieg und Installation stehen im [README](../README.md). Maßgeblich für Teams ist der
Skill `bauplan`; dieses Handbuch beschreibt Einzelheiten für Menschen.

## Verwenden: Prüfungen, Kennzahlen, Bauplan

### Prüfungen in der CI des Projekts

`projekt-einrichten` bietet die Vorlage `vorlagen/workflow-pruefung.yml` an. Sie lässt bei
jedem Pull Request `schwaechen.py` (geschwächte Prüfungen, schließende Schlüsselwörter) und
den Abgleich der Übergabe laufen. Damit prüft die Maschine, was sonst nur im Skill steht.
Begründete Ausnahmen markiert der Mensch mit dem Label `schwaechung-begruendet`.

Dazu zwei Vorlagen für die Sicherheit, die `projekt-einrichten` anbietet:
`vorlagen/sicherheit.yml` sucht mit gitleaks (Version und Prüfsumme fest) nach Geheimnissen
in jedem Pull Request und legt den Bericht als Artefakt ab; `vorlagen/dependabot.yml`
hält npm-, pip- und Actions-Abhängigkeiten aktuell, kleine Updates gebündelt.

### Kennzahlen

Nach jedem Lauf zählt `skills/nachziehen/scripts/kennzahlen.py erheben` Funde je Rolle und
Anläufe aus den Notizen und schreibt sie nach `<notizordner>/kennzahlen.csv`.
`kennzahlen.py auswerten` zeigt, welche Rollen über mehrere Läufe nichts finden, wie viele
Abnahme-Runden ein Paket brauchte und, soweit angegeben, was es gekostet hat. Kosten werden
nie geschätzt. Mit `--json` gibt das Skript die Zahlen maschinenlesbar aus.

### Aufbau des Bauplans

Jeder Team-Skill lädt den Bauplan. Deshalb steht in `skills/bauplan/SKILL.md` nur der Kern
(Regeln, Begriffe, Strenge, Plan der Phase, Nach dem Lauf; höchstens 240 Zeilen, vom Test
geprüft). Phasen und Katalog, Abschluss und Teilen sowie Technik und Projekt stehen in
`skills/bauplan/referenz/` und werden nur bei Bedarf gelesen.

## Katalog: Stufen und Fähigkeiten

Skills und Rollen nennen kein Modell und kein Programm. Sie arbeiten mit Stufen und
Fähigkeiten; der Katalog löst sie auf.

| Ebene | Ort | Inhalt |
| --- | --- | --- |
| Plugin | `skills/bauplan/katalog/standard.json` | Vorgabe: Stufen `stark`, `standard`, `guenstig` |
| Rechner | `~/.claude/workflow/katalog.json` | Bedeutung der Stufen auf diesem Gerät, Ersatzketten, Werkzeuge mit Aufruf, Kosten und Freigabe |
| Projekt | `.claude/workflow.json` | Auswahl: Stufe je Phase, abgeschaltete Phasen, benötigte Fähigkeiten |

Im Projekt:

```json
"phasen": {
  "backlog":   { "stufe": "standard" },
  "abnahme":   { "stufe": "stark", "denken": true },
  "erkundung": false
},
"faehigkeiten": { "produktion": ["bild-erzeugen", "pixel-bearbeiten"] }
```

Eine Rolle kann in einem Projekt günstiger laufen als ihre Phase, aber erst nach einer
bestandenen Modellprobe in genau diesem Projekt (`skills/nachziehen/referenz/modellprobe.md`).
`nachziehen` trägt sie dann selbst ein; ohne `geprueft` und `beleg` gilt der Eintrag nicht:

```json
"rollen_stufen": { "evidence-collector": { "stufe": "guenstig", "geprueft": "2026-12-02",
                                           "beleg": "docs/nachziehen/2026-12-02/modellprobe.md" } }
```

Auf dem Rechner (Vorlage: `skills/bauplan/katalog/rechner.beispiel.json`):

```json
"stufen":    { "stark": { "modell": "opus", "aufwand": "max", "ersatz": ["standard"] } },
"werkzeuge": { "meshy":    { "faehigkeiten": ["bild-erzeugen", "3d-rig", "bewegung-3d"], "art": "mcp",
                             "mcp": "meshy", "kostet": "Credits", "freigabe": true },
               "deepseek": { "faehigkeiten": ["code-entwurf"], "art": "api", "umgebung": "DEEPSEEK_API_KEY",
                             "aufruf": "python3 …/code_entwurf.py …", "kostet": "Token", "freigabe": true } }
```

Das Beispiel enthält die ganze Kette eines Pixel-Art-Spiels: Bilder und Posen über eine
Bild-API oder den Chat des Menschen, Rigs und Bewegungen über einen 3D-Dienst, Winkel und
Renderings über ein 3D-Programm, Sprites über ein Pixel-Programm (je als MCP-Server oder
Kommandozeile) und Code-Entwürfe über ein fremdes Modell.

- `python3 skills/bauplan/scripts/katalog.py` zeigt, was auf diesem Rechner gilt; die
  Eingangsprüfung zeigt vor jedem Lauf den Plan der Phase.
- **Ersatz:** Ist eine Stufe abgeschaltet, gilt ihre Ersatzkette. Für eine Fähigkeit
  gilt das erste verfügbare Werkzeug; fehlt alles, gibt der Skill die Schritte als Liste
  für den Menschen aus.
- **Kosten:** Werkzeuge mit `kostet` oder `freigabe` werden nur nach Freigabe mit
  genannter Anzahl aufgerufen. Die Freigabe kommt als Satz zum Abtippen, nicht als Karte.
- **MCP-Server:** `katalog.py` sieht nach, ob der Server in `.mcp.json` oder
  `~/.claude.json` steht; ob er verbunden ist, prüft die Sitzung.
- **Code-Entwurf von außen:** Die Fähigkeit `code-entwurf` ruft ein fremdes Modell über
  `skills/team-entwicklung/scripts/code_entwurf.py` auf (jede Schnittstelle im Format
  `chat/completions`). Der Entwurf landet nur in einem eigenen Ordner; ein `umsetzer` in
  Claude Code prüft und korrigiert ihn, danach laufen Tests, `code-reviewer` und
  `ai-generated-code-auditor`. Der Pull Request nennt, was übernommen, geändert und
  verworfen wurde.
- **Zweitprüfung:** Die Fähigkeit `zweitpruefung` lässt in der Abnahme ein Modell einer
  anderen Familie (Codex, Cursor) den Diff lesen, über
  `skills/team-abnahme/scripts/zweitpruefung.py`. Das Programm läuft nur lesend; ändert es
  doch eine Datei, wird die Antwort verworfen. Es bekommt Kriterien und Diff, nicht den Text
  des Pull Requests. Seine Befunde zählen erst, wenn eine Rolle sie am Code belegt hat.
- **Vorgehen des Projekts:** Unter `anleitungen` nennt das Projekt je Phase die Dateien,
  in denen es seine Pipeline festhält (zum Beispiel die Lessons Learned). Sie gehen den
  allgemeinen Abläufen vor.
- **Denken** gilt je Sitzung, nicht je Rolle; der Skill weist auf Abweichungen hin.
- **Kurzform:** `modell` und `aufwand` direkt in der Phase, ohne Katalog.
- **Nur Claude-Modelle als `modell`.** Läuft eine Stufe über eine Umleitung auf ein
  anderes Modell, steht das tatsächliche Modell unter `echt` und erscheint in den
  Berichten. Andere Agenten-Programme als Ausführer sind vorgesehen, aber nicht gebaut.
- Abgeschaltete Phasen werden nicht vorgeschlagen und nicht abgewartet; ausdrücklich
  starten lassen sie sich weiterhin.

## Strenge

Ein Schalter im Projekt stellt ein, wie viel Aufwand jedes Team treibt:

| `strenge` | Team | Gegenprüfung | Dokumente |
| --- | --- | --- | --- |
| `leicht` | höchstens zwei Fachrollen und `reality-checker` | nur kritische Funde | knapp |
| `standard` | zwei bis drei Fachrollen und `reality-checker` | kritische und wichtige Funde | wie im Skill |
| `voll` | volles Rollenset | jeder Fund | ausführlich |

```json
"strenge": "leicht",
"phasen": { "abnahme": { "strenge": "voll" } }
```

Eine Phase kann strenger sein als der Rest. Die zehn Regeln des Bauplans gelten in jeder
Strenge: `leicht` spart Rollen und Text, nicht Belege. Ohne Angabe richtet sich die Größe
des Teams wie bisher nach dem Anlass.

## Was über alle Phasen gilt

- **Belege je Stand.** Ein Beleg nennt den Commit, für den er gilt.
- **Kein Fall, kein Befund.** Ein Befund nennt die Eingabe oder Lage, die zum falschen
  Ergebnis führt. Befunde haben eine Art: `fehler`, `risiko`, `last`, `test fehlt`,
  `regel`, `schlank`.
- **So wenig neuer Code wie möglich.** Der `umsetzer` geht eine feste Leiter durch (muss
  es das geben, gibt es das schon, kann es die Plattform …) und meldet Weggelassenes und
  Abkürzungen. Der `leitplanken-pruefer` sucht zusätzlich nach Code, den es nicht braucht.
- **Fünf Zustände:** integriert, fertig, abgenommen, ausgeliefert, veröffentlicht.
- **Umfang mit Ausgangswert:** `team-backlog` hält den Umfang je Release fest, jede
  Änderung kommt datiert dazu, `nachziehen` stellt beides nebeneinander.
- **Verbesserungen mit Maß:** `nachziehen` prüft zuerst die alten und hält höchstens drei
  neue fest.

## Drei Regeln gegen bekannte Fehler

1. **Pilot vor dem zweiten Release.** Erst benutzen Menschen das erste Release, dann wird
   weitergebaut.
2. **Umfang nach Abnahme.** Ein Release ist höchstens so groß, wie es sich in einer Woche
   selbst durchprüfen lässt.
3. **Vom ersten Tag an veröffentlichbar.** Keine persönlichen Angaben, echten Domains
   oder Geheimnisse im Repository.

## Graphen

- **Ablauf und Rollen:** je Workflow ein Mermaid-Diagramm in `skills/wer/TEAM.md`, erzeugt.
- **IDs über alle Phasen:** Quellen `Q-`, Annahmen `A-`, Stories und Regeln nach dem
  Muster des Projekts (`id_muster`), Befunde aus dem Pilot `F-`.
- **Rückverfolgung:** `skills/graph/scripts/rueckverfolgung.py` sucht die IDs des Backlogs
  in Tests, Code, Doku und Commits und schreibt eine Tabelle mit Lücken und einem
  Diagramm je Epic. Nur Standardbibliothek, läuft in jedem Repository mit IDs.
- **Code- und Wissensgraph:** graphify oder code-review-graph werden je Projekt
  eingerichtet, nicht mit dem Plugin ausgeliefert. Der Skill `graph` sagt, welches
  Werkzeug wozu passt und wie die Teams es in jeder Phase verwenden.

Ein Graph ist eine Ansicht, keine Quelle. Als Beleg zählt die Datei mit Zeile.

## Was das Projekt beisteuert

In der `CLAUDE.md` des Projekts einen Abschnitt „Team“ anlegen:

```markdown
## Team

- Rollenset: godot-spiel
- Beleg: Screenshot oder GIF aus dem laufenden Spiel, Messwert als Datei, Datei mit Zeile
- Schreibbereiche: Prüfrollen nur `docs/review/<Datum>/`
- Prüfbefehle: `python3 tools/alles_pruefen.py`
- Eigene Rollen: keine
```

Fachrollen, die nur ein Projekt braucht, liegen dort unter `.claude/agents/`.

## Rollen pflegen

**Eigene Rolle anlegen:** Datei `agents/<name>.md` mit diesen Kopfzeilen schreiben.
`name`, `description`, `tools` und `color` wertet Claude Code aus; die übrigen Felder sind
für die Übersicht.

```yaml
---
name: beispiel
description: "Wofür die Rolle da ist und wann sie eingesetzt wird."
tools: Read, Grep, Glob, Bash, Write
kuerzel: BX
phase: review, abnahme
set: fest
workflow: produkt, spiel
schreibt: nur Notizdatei
schreibrecht: notizen
quelle: eigen
---
```

Zulässige Phasen: `erkundung`, `konzept`, `backlog`, `entwicklung`, `abnahme`, `pilot`,
`review`, `nachziehen`, `design`, `balancing`, `produktion`. `workflow` ist `produkt`,
`spiel`, beides oder `modul` (dann entscheidet `set` über das Modul). Ein optionales Feld
`hinweis` in `quellen/agency-agents.json` schränkt den Originaltext einer Rolle ein.
Rollen, die nur ein Projekt braucht, gehören nicht hierher, sondern nach `.claude/agents/`
des Projekts (Vorlage im Skill `projekt-einrichten`).

**Rolle aus agency-agents übernehmen:** Die Datei im Original lesen, in
`quellen/agency-agents.json` eintragen, dann:

```
git clone https://github.com/msitarzewski/agency-agents /tmp/agency-agents
git -C /tmp/agency-agents checkout <commit aus quellen/agency-agents.json>
python3 tools/rollen_import.py /tmp/agency-agents
python3 tools/team_uebersicht.py
```

Der Originaltext wird vollständig übernommen. Davor steht ein fester Rahmen: Die Rolle
gibt nur die Sichtweise vor, der gemeinsame Auftrag und die Regeln des Projekts gehen vor.
Erzeugte Rollendateien nicht von Hand bearbeiten.

Damit jede Rolle beim Start wenig kostet, lagert das Skript Codebeispiele und die Abschnitte
zu Lieferergebnissen, erweiterten Fähigkeiten, Kommunikationsstil, Erfolgskennzahlen und
Lernen nach `rollen-referenz/<rolle>.md` aus. Im Rollentext steht an der Stelle ein Verweis;
die Rolle liest die Datei bei Bedarf (der Bauplan nennt den absoluten Pfad). Ein Test prüft,
dass keine Zeile des Originals verloren geht. Von Hand geschriebene Begleitdateien heißen
`rollen-referenz/<rolle>-<thema>.md` und werden im Rollentext als Pflichtlektüre genannt,
zum Beispiel die Prüfliste nach Angriffsklassen für den `appsec-engineer`
(nach Cloudflares security-audit-skill, MIT).

**Nach jeder Änderung an Rollen:**

```
python3 tools/team_uebersicht.py
python3 -m unittest discover -s tools -p "test_*.py"
```

Die CI prüft beides.

## Eingangsprüfung

Jeder Team-Skill beginnt mit `skills/bauplan/scripts/eingang.py --phase <phase>`. Das
Skript prüft, ob das Projekt die Grundlage für die Phase hat (CLAUDE.md, Abschnitt „Team“,
Regeln, Prüfbefehl, Backlog mit IDs und Akzeptanzkriterien), und nennt zu jeder Lücke die
Abhilfe. Bei Fehlern startet das Team nicht.

## Was technisch durchgesetzt wird

Hooks unter `hooks/` laufen bei jedem Schreib- und Shell-Aufruf (Node, keine
Abhängigkeiten):

| Regel | Gilt für | Quelle |
| --- | --- | --- |
| Schreiben nur im eigenen Bereich | jede Rolle mit `schreibrecht` in den Kopfzeilen | Rollendatei, `schreibpfade` im Projekt |
| Erzeugte Dateien nicht von Hand ändern | alle, auch die Hauptsitzung | `gesperrt` in `.claude/workflow.json` |
| Kein commit, reset, push | Prüfrollen, Testautor, Doku-Nachzieher | fest |
| Kein push, kein Pull Request | Umsetzer | fest |
| Prüfbefehl vor jedem Commit | alle | `vor_commit` in `.claude/workflow.json` |
| Kein Code aus dem Netz in einen Interpreter (`curl … \| sh`, `base64 -d \| sh`, `eval $(curl …)`) | jede Rolle | fest (`hooks/schutz.mjs`) |
| Kein Schreiben auf `.claude/settings*.json`, `.claude/hooks/`, `.claude/agents/`, `.claude/workflow.json`, `.mcp.json`, `.git/hooks/`, `.git/config`, Shell-Startdateien, `.ssh/authorized_keys` | jede Rolle, über Schreiben und über die Shell | fest (`hooks/schutz.mjs`) |
| Nichts dauerhaft einrichten (`crontab` außer `-l`, Aufgabenplanung, Autostart) | jede Rolle | fest (`hooks/schutz.mjs`) |
| Pull Requests nur als Entwurf, Text aus einer Datei, kein `closes #…` (`gh pr create`, `gh pr edit`, `gh api …/pulls`) | alle, auch die Hauptsitzung, in Projekten mit `.claude/workflow.json`; abschaltbar mit `"pr_regeln": false` | fest (`hooks/pullrequest.mjs`) |
| Nachprüfung beim Ende: geänderte Dateien laut `git status` liegen im Bereich der Rolle, sonst macht die Rolle ihre Änderung rückgängig (fängt auch Schreiben über die Shell) | jede Rolle mit `schreibrecht`, in Git-Projekten | fest (`hooks/nachpruefung.mjs`) |
| Keine Testkonfiguration ändern (pytest.ini, tox.ini, setup.cfg, conftest.py, vitest-, jest-, playwright-Konfiguration, `.github/workflows/`) | Rollen mit `schreibrecht: code` | fest, außer `schreibpfade.umsetzer` nennt die Datei ausdrücklich |

Die Hooks greifen nur, wo eine Rolle oder das Projekt es verlangt. Ohne
`.claude/workflow.json` und außerhalb von Rollen ändert sich nichts; die Hauptsitzung ist
von den festen Sperren ausgenommen, damit `projekt-einrichten` möglich bleibt. Die festen
Sperren für Rollen **versagen geschlossen**: Ist die Eingabe unlesbar oder schlägt die
Prüfung fehl, wird der Aufruf abgelehnt. Die übrigen Regeln lassen den Aufruf bei einem
eigenen Fehler durch.

[geprüft: Claude Code 2.1.334, 2026-12-02] Claude Code gibt den Hooks für Rollen des
Plugins `agent_type` = `workflow:<rolle>` mit, auch bei SubagentStart und SubagentStop.

### Kürzere Shell-Ausgaben mit rtk

`hooks/rtk.mjs` schreibt Shell-Befehle über `rtk rewrite` um, wenn
[rtk](https://github.com/rtk-ai/rtk) installiert ist (Windows: `winget install rtk-ai.rtk`).
Nicht `rtk init -g` ausführen, sonst laufen zwei Hooks. Der Prüfbefehl wird nie
umgeschrieben, weil seine Ausgabe der Beleg ist. Abschalten mit `"rtk": false` in
`.claude/workflow.json`. Ohne rtk ändert sich nichts.

`rtk.mjs` und die Prüfung vor dem Commit (`commitpruefung.mjs`) sind im Daily-Plugin gleich.
Da `workflow` von `daily` abhängt, sind beide Hooks aktiv; `einmal.mjs` sorgt dafür, dass je
Befehl nur einer arbeitet (Marke je `tool_use_id` im temporären Ordner).

Schreibzugriffe über die Shell (Umleitungen, `sed -i`) hält vorher nur die Sperre für die
geschützten Ziele auf; alle übrigen fängt die Nachprüfung beim Ende der Rolle.

## Schreibrechte

| `schreibrecht` | Darf schreiben | Standard, änderbar unter `schreibpfade` |
| --- | --- | --- |
| `notizen` | Notizen und Belege | `docs/<phase>/**`, dazu `schreibpfade.notizen` |
| `tests` | Tests, Testdaten, Notizen, offene Fragen | übliche Testordner und -namen, oder `schreibpfade.tests` |
| `doku` | Dokumentation außer `CLAUDE.md` | `docs/**`, `*.md`, `CHANGELOG*` |
| `code` | alles außer Tests und `CLAUDE.md` | einschränkbar über `schreibpfade.umsetzer` |

Prüfrollen haben außerdem nur die Werkzeuge `Read, Grep, Glob, Bash, Write`, also kein
`Edit`.
