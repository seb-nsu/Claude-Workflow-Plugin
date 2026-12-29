# Handbuch des Workflow-Plugins

Deutsche Fassung. Maßgeblich ist das englische [handbook.md](handbook.md).

Einstieg und Installation stehen im [README](../README.de.md). Maßgeblich für Teams ist der
Skill `blueprint`; dieses Handbuch beschreibt Einzelheiten für Menschen.

## Verwenden: Prüfungen, Kennzahlen, Bauplan

### Prüfungen in der CI des Projekts

`setup-project` bietet die Vorlage `templates/workflow-check.yml` an. Sie lässt bei
jedem Pull Request `weaknesses.py` (geschwächte Prüfungen, schließende Schlüsselwörter) und
den Abgleich der Übergabe laufen. Damit prüft die Maschine, was sonst nur im Skill steht.
Begründete Ausnahmen markiert der Mensch mit dem Label `weakening-justified`.

Dazu zwei Vorlagen für die Sicherheit, die `setup-project` anbietet:
`templates/security.yml` sucht mit gitleaks (Version und Prüfsumme fest) nach Geheimnissen
in jedem Pull Request und legt den Bericht als Artefakt ab; `templates/dependabot.yml`
hält npm-, pip- und Actions-Abhängigkeiten aktuell, kleine Updates gebündelt.

### Kennzahlen

Nach jedem Lauf zählt `skills/retro/scripts/metrics.py collect` Funde je Rolle und
Anläufe aus den Notizen und schreibt sie nach `<notes_dir>/metrics.csv`.
`metrics.py evaluate` zeigt, welche Rollen über mehrere Läufe nichts finden, wie viele
Abnahme-Runden ein Paket brauchte und, soweit angegeben, was es gekostet hat. Kosten werden
nie geschätzt. Mit `--json` gibt das Skript die Zahlen maschinenlesbar aus.

### Aufbau des Bauplans

Jeder Team-Skill lädt den Bauplan. Deshalb steht in `skills/blueprint/SKILL.md` nur der Kern
(Regeln, Begriffe, Strenge, Plan der Phase, Nach dem Lauf; höchstens 240 Zeilen, vom Test
geprüft). Phasen und Katalog, Abschluss und Teilen sowie Technik und Projekt stehen in
`skills/blueprint/reference/` und werden nur bei Bedarf gelesen.

## Katalog: Stufen und Fähigkeiten

Skills und Rollen nennen kein Modell und kein Programm. Sie arbeiten mit Stufen und
Fähigkeiten; der Katalog löst sie auf.

| Ebene | Ort | Inhalt |
| --- | --- | --- |
| Plugin | `skills/blueprint/catalog/standard.json` | Vorgabe: Stufen `strong`, `standard`, `cheap` |
| Rechner | `~/.claude/workflow/katalog.json` | Bedeutung der Stufen auf diesem Gerät, Ersatzketten, Werkzeuge mit Aufruf, Kosten und Freigabe |
| Projekt | `.claude/workflow.json` | Auswahl: Stufe je Phase, abgeschaltete Phasen, benötigte Fähigkeiten |

Im Projekt:

```json
"phases": {
  "backlog":    { "tier": "standard" },
  "acceptance": { "tier": "strong", "thinking": true },
  "discovery":  false
},
"capabilities": { "production": ["image-generate", "pixel-edit"] }
```

Eine Rolle kann in einem Projekt günstiger laufen als ihre Phase, aber erst nach einer
bestandenen Modellprobe in genau diesem Projekt (`skills/retro/reference/model-probe.md`).
`retro` trägt sie dann selbst ein; ohne `checked` und `evidence` gilt der Eintrag nicht:

```json
"role_tiers": { "evidence-collector": { "tier": "cheap", "checked": "2026-12-02",
                                        "evidence": "docs/retro/2026-12-02/model-probe.md" } }
```

Auf dem Rechner (Vorlage: `skills/blueprint/catalog/machine.example.json`):

```json
"tiers": { "strong": { "model": "opus", "effort": "max", "fallback": ["standard"] } },
"tools": { "meshy":    { "capabilities": ["image-generate", "3d-rig", "3d-motion"], "kind": "mcp",
                         "mcp": "meshy", "cost": "Credits", "approval": true },
           "deepseek": { "capabilities": ["code-draft"], "kind": "api", "env": "DEEPSEEK_API_KEY",
                         "call": "python3 …/code_draft.py …", "cost": "Tokens", "approval": true } }
```

Das Beispiel enthält die ganze Kette eines Pixel-Art-Spiels: Bilder und Posen über eine
Bild-API oder den Chat des Menschen, Rigs und Bewegungen über einen 3D-Dienst, Winkel und
Renderings über ein 3D-Programm, Sprites über ein Pixel-Programm (je als MCP-Server oder
Kommandozeile) und Code-Entwürfe über ein fremdes Modell.

- `python3 skills/blueprint/scripts/catalog.py` zeigt, was auf diesem Rechner gilt; die
  Eingangsprüfung zeigt vor jedem Lauf den Plan der Phase.
- **Ersatz:** Ist eine Stufe abgeschaltet, gilt ihre Ersatzkette. Für eine Fähigkeit
  gilt das erste verfügbare Werkzeug; fehlt alles, gibt der Skill die Schritte als Liste
  für den Menschen aus.
- **Kosten:** Werkzeuge mit `cost` oder `approval` werden nur nach Freigabe mit
  genannter Anzahl aufgerufen. Die Freigabe kommt als Satz zum Abtippen, nicht als Karte.
- **MCP-Server:** `katalog.py` sieht nach, ob der Server in `.mcp.json` oder
  `~/.claude.json` steht; ob er verbunden ist, prüft die Sitzung.
- **Code-Entwurf von außen:** Die Fähigkeit `code-draft` ruft ein fremdes Modell über
  `skills/team-development/scripts/code_draft.py` auf (jede Schnittstelle im Format
  `chat/completions`). Der Entwurf landet nur in einem eigenen Ordner; ein `implementer` in
  Claude Code prüft und korrigiert ihn, danach laufen Tests, `code-reviewer` und
  `ai-generated-code-auditor`. Der Pull Request nennt, was übernommen, geändert und
  verworfen wurde.
- **Zweitprüfung:** Die Fähigkeit `second-opinion` lässt in der Abnahme ein Modell einer
  anderen Familie (Codex, Cursor) den Diff lesen, über
  `skills/team-acceptance/scripts/second_opinion.py`. Das Programm läuft nur lesend; ändert es
  doch eine Datei, wird die Antwort verworfen. Es bekommt Kriterien und Diff, nicht den Text
  des Pull Requests. Seine Befunde zählen erst, wenn eine Rolle sie am Code belegt hat.
- **Vorgehen des Projekts:** Unter `guides` nennt das Projekt je Phase die Dateien,
  in denen es seine Pipeline festhält (zum Beispiel die Lessons Learned). Sie gehen den
  allgemeinen Abläufen vor.
- **Denken** gilt je Sitzung, nicht je Rolle; der Skill weist auf Abweichungen hin.
- **Kurzform:** `model` und `effort` direkt in der Phase, ohne Katalog.
- **Nur Claude-Modelle als `model`.** Läuft eine Stufe über eine Umleitung auf ein
  anderes Modell, steht das tatsächliche Modell unter `actual` und erscheint in den
  Berichten. Andere Agenten-Programme als Ausführer sind vorgesehen, aber nicht gebaut.
- Abgeschaltete Phasen werden nicht vorgeschlagen und nicht abgewartet; ausdrücklich
  starten lassen sie sich weiterhin.

## Strenge

Ein Schalter im Projekt stellt ein, wie viel Aufwand jedes Team treibt:

| `rigor` | Team | Gegenprüfung | Dokumente |
| --- | --- | --- | --- |
| `light` | höchstens zwei Fachrollen und `reality-checker` | nur kritische Funde | knapp |
| `standard` | zwei bis drei Fachrollen und `reality-checker` | kritische und wichtige Funde | wie im Skill |
| `full` | volles Rollenset | jeder Fund | ausführlich |

```json
"rigor": "light",
"phases": { "acceptance": { "rigor": "full" } }
```

Eine Phase kann strenger sein als der Rest. Die zehn Regeln des Bauplans gelten in jeder
Strenge: `light` spart Rollen und Text, nicht Belege. Ohne Angabe richtet sich die Größe
des Teams wie bisher nach dem Anlass.

## Was über alle Phasen gilt

- **Belege je Stand.** Ein Beleg nennt den Commit, für den er gilt.
- **Kein Fall, kein Befund.** Ein Befund nennt die Eingabe oder Lage, die zum falschen
  Ergebnis führt. Befunde haben eine Art: `bug`, `risk`, `load`, `missing test`,
  `rule`, `lean`.
- **So wenig neuer Code wie möglich.** Der `implementer` geht eine feste Leiter durch (muss
  es das geben, gibt es das schon, kann es die Plattform …) und meldet Weggelassenes und
  Abkürzungen. Der `guardrails-reviewer` sucht zusätzlich nach Code, den es nicht braucht.
- **Fünf Zustände:** integriert, fertig, abgenommen, ausgeliefert, veröffentlicht.
- **Umfang mit Ausgangswert:** `team-backlog` hält den Umfang je Release fest, jede
  Änderung kommt datiert dazu, `retro` stellt beides nebeneinander.
- **Verbesserungen mit Maß:** `retro` prüft zuerst die alten und hält höchstens drei
  neue fest.

## Drei Regeln gegen bekannte Fehler

1. **Pilot vor dem zweiten Release.** Erst benutzen Menschen das erste Release, dann wird
   weitergebaut.
2. **Umfang nach Abnahme.** Ein Release ist höchstens so groß, wie es sich in einer Woche
   selbst durchprüfen lässt.
3. **Vom ersten Tag an veröffentlichbar.** Keine persönlichen Angaben, echten Domains
   oder Geheimnisse im Repository.

## Graphen

- **Ablauf und Rollen:** je Workflow ein Mermaid-Diagramm in `skills/who/TEAM.md`, erzeugt.
- **IDs über alle Phasen:** Quellen `Q-`, Annahmen `A-`, Stories und Regeln nach dem
  Muster des Projekts (`id_pattern`), Befunde aus dem Pilot `F-`.
- **Rückverfolgung:** `skills/graph/scripts/traceability.py` sucht die IDs des Backlogs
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

- Rollenset: godot-game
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
name: example
description: "What the role is for and when it is used."
tools: Read, Grep, Glob, Bash, Write
abbrev: BX
phase: review, acceptance
set: core
workflow: product, game
writes: only notes file
write_access: notes
source: own
---
```

Zulässige Phasen: `discovery`, `concept`, `backlog`, `development`, `acceptance`, `pilot`,
`review`, `retro`, `design`, `balancing`, `production`. `workflow` ist `product`,
`game`, beides oder `module` (dann entscheidet `set` über das Modul). Ein optionales Feld
`hint` in `sources/agency-agents.json` schränkt den Originaltext einer Rolle ein.
Rollen, die nur ein Projekt braucht, gehören nicht hierher, sondern nach `.claude/agents/`
des Projekts (Vorlage im Skill `setup-project`).

**Rolle aus agency-agents übernehmen:** Die Datei im Original lesen, in
`sources/agency-agents.json` eintragen, dann:

```
git clone https://github.com/msitarzewski/agency-agents /tmp/agency-agents
git -C /tmp/agency-agents checkout <commit aus sources/agency-agents.json>
python3 tools/role_import.py /tmp/agency-agents
python3 tools/team_overview.py
```

Der Originaltext wird vollständig übernommen. Davor steht ein fester Rahmen: Die Rolle
gibt nur die Sichtweise vor, der gemeinsame Auftrag und die Regeln des Projekts gehen vor.
Erzeugte Rollendateien nicht von Hand bearbeiten.

Damit jede Rolle beim Start wenig kostet, lagert das Skript Codebeispiele und die Abschnitte
zu Lieferergebnissen, erweiterten Fähigkeiten, Kommunikationsstil, Erfolgskennzahlen und
Lernen nach `role-reference/<rolle>.md` aus. Im Rollentext steht an der Stelle ein Verweis;
die Rolle liest die Datei bei Bedarf (der Bauplan nennt den absoluten Pfad). Ein Test prüft,
dass keine Zeile des Originals verloren geht. Von Hand geschriebene Begleitdateien heißen
`role-reference/<rolle>-<thema>.md` und werden im Rollentext als Pflichtlektüre genannt,
zum Beispiel die Prüfliste nach Angriffsklassen für den `appsec-engineer`
(nach Cloudflares security-audit-skill, MIT).

**Nach jeder Änderung an Rollen:**

```
python3 tools/team_overview.py
python3 -m unittest discover -s tools -p "test_*.py"
```

Die CI prüft beides.

## Eingangsprüfung

Jeder Team-Skill beginnt mit `skills/blueprint/scripts/entry_check.py --phase <phase>`. Das
Skript prüft, ob das Projekt die Grundlage für die Phase hat (CLAUDE.md, Abschnitt „Team“,
Regeln, Prüfbefehl, Backlog mit IDs und Akzeptanzkriterien), und nennt zu jeder Lücke die
Abhilfe. Bei Fehlern startet das Team nicht.

## Was technisch durchgesetzt wird

Hooks unter `hooks/` laufen bei jedem Schreib- und Shell-Aufruf (Node, keine
Abhängigkeiten):

| Regel | Gilt für | Quelle |
| --- | --- | --- |
| Schreiben nur im eigenen Bereich | jede Rolle mit `write_access` in den Kopfzeilen | Rollendatei, `write_paths` im Projekt |
| Erzeugte Dateien nicht von Hand ändern | alle, auch die Hauptsitzung | `locked` in `.claude/workflow.json` |
| Kein commit, reset, push | Prüfrollen, Testautor, Doku-Nachzieher | fest |
| Kein push, kein Pull Request | Umsetzer | fest |
| Prüfbefehl vor jedem Commit | alle | `pre_commit` in `.claude/workflow.json` |
| Kein Code aus dem Netz in einen Interpreter (`curl … \| sh`, `base64 -d \| sh`, `eval $(curl …)`) | jede Rolle | fest (`hooks/guard.mjs`) |
| Kein Schreiben auf `.claude/settings*.json`, `.claude/hooks/`, `.claude/agents/`, `.claude/workflow.json`, `.mcp.json`, `.git/hooks/`, `.git/config`, Shell-Startdateien, `.ssh/authorized_keys` | jede Rolle, über Schreiben und über die Shell | fest (`hooks/guard.mjs`) |
| Nichts dauerhaft einrichten (`crontab` außer `-l`, Aufgabenplanung, Autostart) | jede Rolle | fest (`hooks/guard.mjs`) |
| Pull Requests nur als Entwurf, Text aus einer Datei, kein `closes #…` (`gh pr create`, `gh pr edit`, `gh api …/pulls`) | alle, auch die Hauptsitzung, in Projekten mit `.claude/workflow.json`; abschaltbar mit `"pr_rules": false` | fest (`hooks/pull-request.mjs`) |
| Nachprüfung beim Ende: geänderte Dateien laut `git status` liegen im Bereich der Rolle, sonst macht die Rolle ihre Änderung rückgängig (fängt auch Schreiben über die Shell) | jede Rolle mit `write_access`, in Git-Projekten | fest (`hooks/post-check.mjs`) |
| Keine Testkonfiguration ändern (pytest.ini, tox.ini, setup.cfg, conftest.py, vitest-, jest-, playwright-Konfiguration, `.github/workflows/`) | Rollen mit `write_access: code` | fest, außer `write_paths.implementer` nennt die Datei ausdrücklich |

Die Hooks greifen nur, wo eine Rolle oder das Projekt es verlangt. Ohne
`.claude/workflow.json` und außerhalb von Rollen ändert sich nichts; die Hauptsitzung ist
von den festen Sperren ausgenommen, damit `setup-project` möglich bleibt. Die festen
Sperren für Rollen **versagen geschlossen**: Ist die Eingabe unlesbar oder schlägt die
Prüfung fehl, wird der Aufruf abgelehnt. Die übrigen Regeln lassen den Aufruf bei einem
eigenen Fehler durch.

[geprüft: Claude Code 2.1.334, 2026-12-02] Claude Code gibt den Hooks für Rollen des
Plugins `agent_type` = `workflow:<rolle>` mit, auch bei SubagentStart und SubagentStop.

In Codex und Cursor laufen dieselben Hook-Dateien über `hooks/adapter.mjs` (`hooks/codex-hooks.json`,
`hooks/cursor-hooks.json`, erzeugt von `tools/ports.py`). Der Adapter übersetzt die Eingabe in die Form
von Claude Code (einen Codex-Patch in eine Prüfung je Datei, `beforeShellExecution` von Cursor in einen
Shell-Aufruf) und die Antwort zurück; eine Freigabe gibt er nie weiter. Nicht übernommen: `rtk.mjs`.
[nicht geprüft] Ob Codex und Cursor die Rolle in den Aufrufen einer Rolle nennen; der Adapter merkt sich
die Rolle ab ihrem Start unter ihrer Kennung. Bis ein Probelauf das bestätigt, prüft der Mensch dort jede
Änderung einer Rolle. Einzelheiten: README, "In anderen Agenten-Programmen".

### Kürzere Shell-Ausgaben mit rtk

`hooks/rtk.mjs` schreibt Shell-Befehle über `rtk rewrite` um, wenn
[rtk](https://github.com/rtk-ai/rtk) installiert ist (Windows: `winget install rtk-ai.rtk`).
Nicht `rtk init -g` ausführen, sonst laufen zwei Hooks. Der Prüfbefehl wird nie
umgeschrieben, weil seine Ausgabe der Beleg ist. Abschalten mit `"rtk": false` in
`.claude/workflow.json`. Ohne rtk ändert sich nichts.

Unter Windows führt Claude Code Befehle mit dem Werkzeug PowerShell aus. Die Regeln für Befehle gelten auch dort, rtk nicht.

`rtk.mjs` und die Prüfung vor dem Commit (`commit-check.mjs`) sind im Daily-Plugin gleich.
Da `workflow` von `daily` abhängt, sind beide Hooks aktiv; `once.mjs` sorgt dafür, dass je
Befehl nur einer arbeitet (Marke je `tool_use_id` im temporären Ordner).

Schreibzugriffe über die Shell (Umleitungen, `sed -i`) hält vorher nur die Sperre für die
geschützten Ziele auf; alle übrigen fängt die Nachprüfung beim Ende der Rolle.

## Schreibrechte

| `write_access` | Darf schreiben | Standard, änderbar unter `write_paths` |
| --- | --- | --- |
| `notes` | Notizen und Belege | `docs/<phase>/**`, dazu `write_paths.notes` |
| `tests` | Tests, Testdaten, Notizen, offene Fragen | übliche Testordner und -namen, oder `write_paths.tests` |
| `docs` | Dokumentation außer `CLAUDE.md` | `docs/**`, `*.md`, `CHANGELOG*` |
| `code` | alles außer Tests und `CLAUDE.md` | einschränkbar über `write_paths.implementer` |

Prüfrollen haben außerdem nur die Werkzeuge `Read, Grep, Glob, Bash, Write`, also kein
`Edit`.
