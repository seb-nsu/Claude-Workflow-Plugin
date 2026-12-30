# Workflow-Plugin

Deutsche Fassung. Maßgeblich ist das englische [README.md](README.md).

Ein Plugin für Claude Code, das Arbeit in Teams aus Rollen organisiert: von der Idee über
Backlog, Entwicklung und Abnahme bis zum Review. Jede Rolle läuft als eigener Unteragent
mit eigener Sicht, eigener Notizdatei und festgelegtem Schreibrecht.

Vorbild ist das Review eines Spielprojekts: sieben Fachrollen, eine
Gegenprüfung der Belege und ein Reality-Check des fertigen Berichts.

![Prozessbild: die Plugins daily und workflow, ihre Skills, Rollen, Hooks und Werkzeuge und wie sie angesprochen werden](docs/images/process.svg)

Das Bild zeigt das ganze Paket: welche Skills es gibt, welche Rollen jeder Team-Skill startet,
welche Hooks von selbst laufen und welche Befehle nur der Mensch startet. Es wird mit
`python3 tools/process_diagram.py` aus den Kopfzeilen der Rollen erzeugt.

## Das Paket

Dieses Repository ist ein Marketplace für Claude Code mit fünf Plugins, die zusammen gehören:

| Plugin | Wofür | Nach der Installation |
| --- | --- | --- |
| `daily` | jede Sitzung: Übergabe und Wiederaufnahme, kleine Änderungen mit Test, Fehlersuche, Prüfbefehl vor Commits, kürzere Befehlsausgaben über rtk ([Einzelheiten](plugins/daily/README.md)) | an |
| `workflow` | Teams aus Rollen von der Idee bis zum Review (alles ab hier) | aus, bis man es im Projekt einschaltet; bringt Daily und Spürnase mit |
| `spuernase` | Web-Recherche ohne API-Schlüssel als MCP-Server ([Einzelheiten](plugins/spuernase/README.md)) | an; nur nötig, wenn Workflow aus ist |
| `backlog-check` | Backlog gegen feste Regeln prüfen, ohne KI ([Einzelheiten](plugins/backlog-check/README.md)) | aus; nur nötig, wenn Workflow aus ist |
| `accessibility` | Barrierefreiheits-Supertest nach WCAG 2.2 AA und EN 301 549 ([Einzelheiten](plugins/accessibility/README.md)) | aus; Workflow nutzt ihn in der Abnahme |

Dazu kommen die Teil-Plugins `workflow-game`, `workflow-ai`, `workflow-app`,
`workflow-finance`, `workflow-ops` und `workflow-dormant` mit weiteren Rollen (siehe „Installieren“).

**Sprachen:** Seit Version 2.0 sind alle Texte des Plugins (Skills, Rollenrahmen,
Hook-Meldungen, Dokumentation) englisch. Deutsch bleibt wählbar: Alles, was ein Lauf schreibt
(Notizen, Berichte, Übergaben, Commit-Nachrichten, Fragen), folgt `language` in
`.claude/workflow.json`, sonst der Sprache der `CLAUDE.md` des Projekts. Mit
`"language": "de"` schreiben die Teams deutsch. Die deutschen Namen aus Version 1.x
(`pruefbefehl`, `docs/uebergabe/`, `docs/abnahme/` …) werden weiter gelesen.

## Die fünf wichtigsten Befehle

| Befehl | Wofür |
| --- | --- |
| `/workflow:setup-project` | einmal je Repository: prüft die CLAUDE.md, legt Rollenset und Workflow fest |
| `/workflow:team-discovery <Idee>` | lohnt sich die Idee? Markt, Preis, Datenschutz mit Quellen, Empfehlung |
| `/workflow:team-development <Story-IDs>` | baut Stories auf einem Branch mit Tests und öffnet einen Pull Request |
| `/workflow:small-change <was>` | kurzer Weg für Kleinigkeiten (Tippfehler, eindeutiger Fehler) |
| `/workflow:resume` | neue Sitzung: wo stand ich, was ist der nächste Schritt? |

Nicht sicher, welche Rolle oder welcher Skill passt? `/workflow:who` zeigt die Übersicht für das
aktuelle Projekt.

### Beispiel: von der Idee zum Pull Request

```
/workflow:setup-project
/workflow:team-discovery Ein Abo für Fahrradreparatur beim Kunden zu Hause
   → Bericht mit Quellen, Empfehlung „weiter“
/workflow:team-concept
/workflow:team-backlog
   → docs/backlog.csv mit Stories R1-01 … R1-12
/workflow:team-development R1-01 R1-02
   → Branch, Tests grün, Pull Request mit belegter Checkliste
/workflow:handoff            (am Ende der Sitzung)
/workflow:resume             (am nächsten Tag)
```

Jeder Team-Skill startet mit einer Eingangsprüfung. Sie sagt, was dem Projekt für diese Phase
fehlt, und warnt auch, wenn `uv` für die Web-Recherche nicht installiert ist.

## Installieren

Voraussetzungen: eine aktuelle Version von Claude Code (für `dependencies` und
`defaultEnabled` in den Manifesten), Node.js für die Hooks, Python 3 für die Skripte der
Skills, Git und für Spürnase [`uv`](https://docs.astral.sh/uv/).

In Claude Code:

```
/plugin marketplace add seb-nsu/Claude-Workflow-Plugin
/plugin install daily@seb-nsu
/plugin install workflow@seb-nsu
```

`daily` ist danach in jeder Sitzung an. `workflow` ist installiert, aber aus, bis du es
einschaltet: im Menü `/plugin` unter „Installed“ oder nur für ein Projekt in dessen
`.claude/settings.json`:

```json
{ "enabledPlugins": { "workflow@seb-nsu": true } }
```

Dasselbe von der Kommandozeile: `claude plugin enable workflow@seb-nsu --scope project`.
Ein Teil-Plugin so eingeschaltet (etwa `workflow-game@seb-nsu`) schaltet `workflow` und `daily`
für das Projekt gleich mit ein.

Ist `workflow` an, ist auch `daily` an (Abhängigkeit), und Spürnase kommt mit. Beide
bringen gleiche Hooks mit (rtk, Prüfbefehl vor dem Commit); sie laufen trotzdem nur einmal je
Befehl. Die Skills `resume`, `handoff`, `small-change` und `debugging` gibt es in
beiden Fassungen: `/daily:…` kurz und ohne Rollen, `/workflow:…` mit Rollen. Beide schreiben
dasselbe Übergabeformat; `resume` liest die Übergabe der jeweils anderen Seite.

Wer bisher das Daily-Plugin aus dem eigenen Marketplace `seb-nsu-daily` nutzt, entfernt es
(`/plugin uninstall daily@seb-nsu-daily`). Sonst laufen dessen Hooks zusätzlich.
Wer den Marketplace `seb-nsu` noch aus dem früheren privaten Repository eingetragen hat, entfernt
ihn vorher (`/plugin marketplace remove seb-nsu`) und fügt ihn mit der neuen Adresse wieder hinzu.

Danach stehen die Skills als `/workflow:<name>` und die Rollen als `workflow:<rolle>` zur
Verfügung. Alle Plugins des Pakets tragen dieselbe Version (`version` in `plugin.json`,
gesetzt mit `python3 tools/version.py <x.y.z>`). Beim Aktualisieren kommt ein neuer Stand nur an,
wenn die Version steigt; Commits auf `main` ohne neue Version erreichen die Nutzer nicht.
Was neu ist, steht in [`CHANGELOG.md`](CHANGELOG.md) (englisch).

Rollen für den Spiel-Workflow und die Module liegen in eigenen kleinen Plugins, damit jede
Sitzung nur die Rollen lädt, die das Projekt braucht. Bei Bedarf dazu installieren:

```
/plugin install workflow-game@seb-nsu       # Spiel-Workflow und Modul godot
/plugin install workflow-ai@seb-nsu         # Modul ai
/plugin install workflow-app@seb-nsu        # Modul app
/plugin install workflow-finance@seb-nsu    # Modul finance
/plugin install workflow-ops@seb-nsu        # Modul ops
```

Sie heißen dann `workflow-game:<rolle>` usw. Jedes Teil-Plugin hängt von `workflow` ab:
Wer eines im Projekt einschaltet, bekommt `workflow` und `daily` mit. `workflow-dormant` ist die Reserve für Rollen,
die laut `retro` über mehrere Läufe nichts beigetragen haben; derzeit ist es leer und wird nur bei Bedarf
installiert.

Skills und Rollen lesen Begleitdateien im Ordner des Plugins. Damit Claude Code dafür
nicht jedes Mal nachfragt (und Sitzungen ohne Oberfläche das Lesen nicht ablehnen), gehört
in die eigenen Einstellungen oder die `.claude/settings.json` des Projekts:

```json
{ "permissions": { "allow": ["Read(~/.claude/plugins/**)"] } }
```

`/workflow:setup-project` schlägt das vor.

### Web-Recherche mit Spürnase

Das Plugin bringt den MCP-Server [Spürnase](plugins/spuernase/README.md) mit (`.mcp.json`):
Meta-Suche über Suchmaschinen und Communities, Lesen jeder URL samt PDF, Suche innerhalb einer
Website. Die Rollen mit Web-Recherche (`business-strategist`, `data-privacy-officer`, `historian`,
`investment-researcher`, `pricing-analyst`, `product-manager`, `research-synthesist`,
`trend-researcher`, `ux-researcher`) nutzen ihn zuerst; WebSearch und WebFetch bleiben als Ersatz.

- Voraussetzung: [`uv`](https://docs.astral.sh/uv/) auf dem Rechner. Spürnase wird beim ersten Start
  aus dem Quelltext im Paket gebaut (`plugins/spuernase/source/`); nichts muss von Hand installiert werden.
- Zugriffsmodus für gesperrte Seiten über die Umgebungsvariable `SPUERNASE_MODE`: `full` (Standard:
  AMP, Jina, Wayback), `extended` (nur AMP und Wayback) oder `strict` (keine Umwege). `stealth`
  (getarnter Abruf gegen Bot-Prüfungen) braucht zusätzlich das Extra `stealth` in `.mcp.json`.
- Die Werkzeuge geben knappes Markdown zurück. Feeds, Sitemap und Crawl laufen über `explore`.
- Neue Spürnase-Version: `python3 tools/fetch_spuernase.py <pfad-zum-klon>` kopiert den Quelltext
  ins Paket und hält den Commit in `source/ORIGIN.json` fest. Die Werkzeugnamen der Rollen erzeugt
  `tools/role_import.py`.
- Ohne Workflow, nur mit Daily: `/plugin install spuernase@seb-nsu`. Ist `workflow` an, ist das
  eigene Plugin unnötig; beide zusammen starten den Server zweimal.

### Backlog-Check und Barrierefreiheit

Zwei eigene Prüfwerkzeuge liegen als Kopie im Paket und werden von den Team-Skills aufgerufen:

- [Backlog-Check](plugins/backlog-check/README.md) prüft das Backlog gegen die Regeln BC-01 bis
  BC-20 (fehlende oder nicht prüfbare Kriterien, zu große Stories, Zyklen, Dubletten).
  `team-backlog` lässt es vor dem `reality-checker` laufen, `team-acceptance` legt die Ausgabe als
  Beleg ab. Braucht Python 3.11; das Format von `docs/backlog.csv` wird erkannt.
- Der [Barrierefreiheits-Supertest](plugins/accessibility/README.md) prüft nach WCAG 2.2 AA und
  EN 301 549. `team-acceptance` lässt ihn bei neuer Oberfläche laufen, wenn er im Projekt
  eingerichtet ist; der `accessibility-auditor` bewertet dann nur Kandidaten und Restliste.
  Braucht Node 22.18 und Playwright.
- Neue Version: `python3 tools/fetch_tool.py backlog-check|accessibility <pfad-zum-klon>`
  kopiert den Quelltext und hält den Commit in `source/ORIGIN.json` fest.

## Aufbau

Drei Ebenen, jede einzeln nutzbar:

| Ebene | Beispiel | Wann |
| --- | --- | --- |
| **Rolle** | „Lass den `pricing-analyst` den Preis für X prüfen“ | eine Frage, eine zweite Meinung; ohne Gegenprüfung |
| **Team** | `/workflow:team-discovery <Idee>` | ein belegtes Ergebnis für die nächste Phase |
| **Workflow** | Phasen in Reihenfolge | ein Vorhaben von Anfang bis Ende |

Zwei Workflows, je Projekt gewählt in `.claude/workflow.json`:

**`product`** – Produktentwicklung

| Phase | Skill | Ergebnis |
| --- | --- | --- |
| Erkundung | `/workflow:team-discovery` | Markt, Geschäftsmodell, Preis, Datenschutz, wahlweise ein simuliertes Käuferpanel; Empfehlung weiter, Stopp oder Kurswechsel |
| Konzept | `/workflow:team-concept` | Konzept, offene Fragen |
| Backlog | `/workflow:team-backlog` | Backlog mit Kriterien, Arbeitspakete, ADRs, Startaufträge |
| Entwicklung | `/workflow:team-development` | Branch mit Tests, Code, Doku; Pull Request mit belegter Checkliste |
| Abnahme | `/workflow:team-acceptance` | Abnahmebericht mit Empfehlung; wahlweise Zweitprüfung durch eine andere Modellfamilie |
| Abschluss | `/workflow:finish-pr` | Pull Request mit grüner CI und beantworteten Kommentaren, Merge nach Zustimmung |
| Pilot | `/workflow:team-pilot` | Vorab-Durchgang je Persona, Auswertung echter Rückmeldungen |
| Stand-Review | `/workflow:review-team` | Bericht mit Arbeitspaketen |
| Nachziehen | `/workflow:retro` | Doku, Lessons Learned, Prüfung vor Veröffentlichung |

**`game`** – Spieleentwicklung

| Phase | Skill | Ergebnis |
| --- | --- | --- |
| Design | `/workflow:game-design` | Design-Dokument, Spezifikation mit Regel-IDs |
| Balancing | `/workflow:game-balancing` | begründete Werte mit Simulationsbeleg |
| Produktion | `/workflow:game-production` | Aufträge, Erzeugen aus Startbildern (Posen, Bewegungen, Sprite-Sheets) und Prüfung für Grafik, Ton, Texte |
| Einbau, Abnahme, Spieltest, Stand-Review, Nachziehen | wie oben | wie oben |

**Module** (zuschaltbar je Projekt): `ai` (Prompts, RAG, Modellprüfung, Agenten, MCP),
`app` (Mobile, Desktop), `finance` (Controlling, Cloud-Kosten, Finanzmodell,
Wertpapieranalyse), `godot`.
Dazu `ops` (Performance, CI und Auslieferung, Zuverlässigkeit, Datensicherung,
Störungen); `ai` umfasst auch Datenpipelines, `finance` auch Zahlungen und Abos.

**Wege in der Entwicklung:** Für einen Umbau hält der `test-author` zuerst das heutige
Verhalten mit Tests fest, die auf dem alten Stand grün sind; für eine Leistungsverbesserung
wird vorher und nachher unter gleichen Bedingungen gemessen
([`skills/team-development/reference/routes.md`](skills/team-development/reference/routes.md)).

Dazu `/workflow:blueprint` (Regeln für alle Teams), `/workflow:who` (Übersicht, gefiltert
auf das Projekt), `/workflow:graph` (Rückverfolgung und Graphen) und
`/workflow:setup-project` (einmal je Repository).

Für den Anschluss zwischen Sitzungen, ohne Team: `/workflow:handoff` hält am Ende den
Stand fest (Commit, geänderte Pfade, Belege, Entscheidungen, Offenes, nächster Schritt),
`/workflow:resume` gleicht diese Übergabe in einer frischen Sitzung mit dem echten Stand
des Repositorys ab und nennt den nächsten Schritt.

Die Diagramme beider Workflows und alle 65 Rollen stehen in
[`skills/who/TEAM.md`](skills/who/TEAM.md), erzeugt aus den Kopfzeilen unter `agents/`.

## Verwenden

```
/workflow:setup-project               einmal je Repository: Workflow, Module, Team
/workflow:who                         Übersicht: wen gibt es für dieses Projekt
/workflow:who Preis für die App festlegen
/workflow:team-discovery <Idee>       Idee prüfen
/workflow:team-development            Arbeitspaket laut Startauftrag umsetzen
/workflow:small-change                kleine Änderung: eine Rolle, Prüfbefehl, Kurzabnahme
/workflow:team-acceptance             Pull Request abnehmen (frische Sitzung)
/workflow:finish-pr                    abgenommenen Pull Request bis zum Merge führen
/workflow:team-pilot                  Nutzertest vorbereiten oder auswerten
/workflow:review-team                 Review des aktuellen Stands
/workflow:handoff                     Stand am Ende der Sitzung festhalten
/workflow:resume                      in einer frischen Sitzung wieder aufnehmen
/workflow:debugging                   Ursache eines Fehlers finden, bevor etwas geändert wird
/workflow:session-audit               belegen, warum ein Skill in einer Sitzung falsch lief
```

Alle Skills: `/workflow:blueprint`, `/workflow:who`, `/workflow:graph`,
`/workflow:setup-project`, `/workflow:team-discovery`, `/workflow:team-concept`,
`/workflow:team-backlog`, `/workflow:team-development`, `/workflow:small-change`, `/workflow:team-acceptance`,
`/workflow:team-pilot`, `/workflow:review-team`, `/workflow:retro`,
`/workflow:game-design`, `/workflow:game-balancing`, `/workflow:game-production`,
`/workflow:handoff`, `/workflow:resume`, `/workflow:debugging`,
`/workflow:finish-pr`, `/workflow:session-audit`.

### Nur vom Menschen gestartet

Diese Skills tragen `disable-model-invocation: true`. Sie kosten viel oder wirken nach
außen und starten nie von selbst; andere Skills und Rollen nennen sie nur als
Slash-Befehl, den der Mensch eingibt:

- `/workflow:team-development`
- `/workflow:small-change`
- `/workflow:team-pilot`
- `/workflow:game-production`
- `/workflow:finish-pr`

`/workflow:who`, `/workflow:blueprint` und `/workflow:team-acceptance` bleiben vom Modell
aufrufbar. Laut Dokumentation von Claude Code nimmt das Feld die Beschreibung des Skills aus
dem Kontext; als Slash-Befehl bleibt er aufrufbar. In einer Sitzung beobachtet ist das noch nicht.
`tools/test_skills.py` prüft die Liste, das Feld und dass niemand einen dieser Skills als
`workflow:<name>` ohne Schrägstrich aufruft.

### In anderen Agenten-Programmen

Neben `.claude-plugin/plugin.json` trägt das Repository ein zweites Manifest nach dem
offenen Plugin-Format (`plugin.json` im Wurzelverzeichnis) und einen zweiten Katalog
(`.agents/plugins/marketplace.json`), beide mit dem Namen `workflow`. Skills und Rollen
gibt es nur einmal; nichts wird als Kopie gepflegt.
Für Cursor gibt es ein drittes Manifest (`.cursor-plugin/plugin.json`, eines je Plugin) und einen
dritten Katalog (`.cursor-plugin/marketplace.json`). `tools/ports.py` erzeugt sie, die Hook-Dateien
für Codex und Cursor und die Regel für Cursor aus denselben Quellen; die Prüfung in der CI schlägt
fehl, wenn eine veraltet ist.

| Programm | Skills | Rollen (`agents/`) | Hooks (Schreibrechte, Sperren) |
| --- | --- | --- | --- |
| Claude Code | ja | ja | ja |
| Programme mit offenem Plugin-Format | voraussichtlich ja [nicht geprüft] | voraussichtlich nein | nein |
| Codex | ja, über den Katalog [nicht geprüft] | als Codex-Agenten über `tools/ports.py install codex` [nicht geprüft] | über `hooks/codex-hooks.json`, sobald der Mensch ihnen mit `/hooks` vertraut [nicht geprüft] |
| Cursor | ja, über das Plugin [nicht geprüft] | ja, aus `agents/` des Plugins [nicht geprüft] | über `hooks/cursor-hooks.json` [nicht geprüft] |

Skills, die ohne Hooks unsicher wären (`team-development`, `small-change`,
`team-acceptance`, `review-team`, `finish-pr`), sagen das in ihrer ersten Zeile. Hooks für Codex laufen erst,
wenn der Mensch ihnen in Codex vertraut (`/hooks`); Codex fragt erneut, sobald sich ein Hook ändert.

#### Codex

```
codex plugin marketplace add seb-nsu/Claude-Workflow-Plugin
```

Dann in Codex `daily` und `workflow` aus dem Katalog `seb-nsu` installieren (bei Bedarf auch
`spuernase`, `backlog-check`, `accessibility`) und ihren Hooks mit `/hooks` vertrauen. Rollen nimmt
Codex nicht aus einem Plugin. Sie kommen aus einem Klon dieses Repositorys:

```
python3 tools/ports.py install codex --project <dein Projekt>   # oder --user für ~/.codex
python3 tools/ports.py install codex --project <dein Projekt> --with game,ai
```

Das schreibt jede Rolle als `.codex/agents/<rolle>.toml` (Rollentext vollständig, dazu der Ordner des
Klons und das Schreibrecht der Rolle) und einen markierten Block in die `AGENTS.md` des Projekts, der
sagt, wie die Skills Skills und Rollen benennen. `--with` nimmt die Module dazu (`ai`, `app`, `finance`,
`game`, `ops`, `dormant` oder `all`), `--remove` nimmt genau das wieder heraus, was der Installer
hineingelegt hat, `--dry-run` zeigt es nur. Nach einem Update des Klons den Installer erneut aufrufen.

Spürnase als MCP-Server in `~/.codex/config.toml`:

```toml
[mcp_servers.spuernase]
command = "uvx"
args = ["--from", "<klon>/plugins/spuernase/source[pdf,ocr,mcp]", "spuernase", "mcp"]
```

#### Cursor

In Cursor: Customize > Plugins > Import from Repo mit der Adresse dieses Repositorys, dann `daily`
und `workflow` installieren (und die Module als `workflow-<modul>`). Stattdessen aus einem Klon:

```
python3 tools/ports.py install cursor --with game,spuernase   # verlinkt nach ~/.cursor/plugins/local/
```

Das Plugin bringt Skills, Rollen, Hooks, Spürnase und die Regel `ports/cursor/rules/workflow.mdc` mit,
die sagt, wie die Skills Skills und Rollen benennen.

#### Was anders ist als in Claude Code

- Namen: `/workflow:<skill>` ist der Skill `<skill>`, `workflow:<rolle>` und `workflow-<modul>:<rolle>`
  sind der Agent `<rolle>`. `${CLAUDE_PLUGIN_ROOT}` ist der Ordner über `skills/` oder `agents/`.
  Die Regel für Cursor und der Block in `AGENTS.md` sagen das.
- Hooks: dieselben Dateien wie in Claude Code laufen über `hooks/adapter.mjs`, der Eingabe und
  Antwort übersetzt (Schreibrechte, Sperren, Schutzregeln, Regeln für Pull Requests, Prüfbefehl vor dem
  Commit, Nachprüfung einer Rolle). Nicht übernommen: `rtk.mjs` (Codex nimmt einen umgeschriebenen
  Befehl nur zusammen mit einer Freigabe an, die an den Freigaben in Codex vorbeiginge; Cursor hat
  keinen Weg dafür) und in Cursor der Hinweis auf `CLAUDE.md`. Der Adapter gibt nie eine Freigabe weiter.
- Aus Daily wird `repeated-error.mjs` nicht übernommen (der Adapter übersetzt das Ereignis für
  fehlgeschlagene Befehle nicht), und `check-rules.mjs` schützt nur eigene Dateien wie `ruff.toml`.
- Codex ändert Dateien als ein Patch: der Adapter prüft jede Datei darin; einen Patch, den er nicht
  lesen kann, lehnt er für eine Rolle ab.
- Die Rolle: Claude Code nennt sie in jedem Aufruf einer Rolle. Codex und Cursor nennen sie beim
  Start der Rolle; der Adapter merkt sie sich unter der Kennung der Rolle. Ob die späteren Aufrufe diese
  Kennung tragen, ist noch nicht geprüft. Bis ein Probelauf es bestätigt, prüft der Mensch jede
  Änderung einer Rolle.
- Modell je Rolle (`model:` im Kopf) und die Werkzeugliste einer Rolle werden nicht übernommen; es
  gelten die Einstellungen des Programms.
- `daily` und `workflow` bringen beide `handoff`, `resume`, `small-change` und `debugging` mit. Claude
  Code trennt sie über das Präfix; ob Codex und Cursor beide zeigen, ist nicht geprüft.

## Handbuch

Einzelheiten stehen in [`docs/handbook.de.md`](docs/handbook.de.md): Katalog der Stufen,
Strenge, Regeln über alle Phasen, Prüfungen in der CI, Kennzahlen, Graphen, was das
Projekt beisteuert, Rollen pflegen, Eingangsprüfung, technische Durchsetzung und
Schreibrechte. Maßgeblich für Teams ist der Skill `blueprint`; das Handbuch beschreibt
ihn für Menschen.

## Erprobung

Die Tests unter `tools/` lesen Dateien: Aufbau der Skills, Verweise auf Rollen, Skripte
und Phasen, die Skripte selbst. Ob eine Sitzung den Anweisungen folgt, zeigt nur ein
echter Lauf. Dafür gibt es [`evals/trial-run.md`](evals/trial-run.md) mit den
Punkten je Skill und einem Protokoll. Bisher ist nur das Muster von `review-team` an einem
echten Projekt erprobt.

Zwei Läufer helfen dabei, beide von Hand gestartet und nur beratend:

- `tools/probe.py trigger`: Auslöse-Probe. Je Skill zwei bis drei Aufträge aus
  `evals/triggers.json` (deutsch: `triggers.de.json`), die den Skill nicht nennen. Je Auftrag eine Sitzung ohne
  Oberfläche in einem leeren Wegwerfordner; gezählt wird am Werkzeugaufruf, ob der
  erwartete Skill geladen wurde. Ergebnis unter `evals/results/`.
  `--estimate` zeigt Anzahl und Kosten und startet nichts; `--fail-under 80` macht aus dem Ergebnis
  einen Rückgabewert. In GitHub: Actions, „Trigger probe“, nur von Hand.
- `tools/probe.py compare --base main`: Vergleichslauf. Die festen Aufgaben aus
  `evals/comparison/` laufen einmal mit dem Hauptzweig und einmal mit dem aktuellen
  Stand. Vier Ergebnisse: `bestanden`, `nicht bestanden`, `nicht anwendbar`,
  `nicht ausgeführt` mit Grund.

Beide setzen voraus, dass `claude -p --plugin-dir … --output-format stream-json` das Plugin
lädt und die Skill-Aufrufe ausgibt. Geprüft mit Claude Code 2.1.334: Es lädt, wenn `plugins/daily`
als zweites `--plugin-dir` dabei ist (Abhängigkeit); `probe.py` gibt beide mit. Lädt das Plugin nicht oder
ist eine installierte Kopie gleichen Namens aktiv, steht „nicht ausgeführt“ da, nie
0 Prozent. Jeder Lauf kostet Tokens nach Preisliste.

Lief ein Skill in einer echten Sitzung anders als beschrieben, belegt
`/workflow:session-audit` aus dem Verlauf der Sitzung mit Zeilen, was geschah (Skill
gelistet und aufgerufen, Rollen, Hooks, Fehler), und ordnet die Abweichung einer Ursache zu.

Jeder Skill endet mit einem festen Block „Rückmeldung zum Skill“, den
`tools/feedback.py --write` erzeugt und `tools/test_skills.py` wörtlich prüft.

## Backlog

Offene Erweiterungen des Plugins stehen in [`docs/backlog.csv`](docs/backlog.csv), im selben
Format, das `team-backlog` für Projekte anlegt.

## Quellen

Die meisten Rollen stammen aus agency-agents (`sources/agency-agents.json`). Ideen und
Aufbau einzelner Teile stammen aus ponytail, Claude-Code-Game-Studios und scrum-skill;
was genau und was bewusst nicht, steht in
[`sources/other-sources.md`](sources/other-sources.md).

## Stand und nächste Schritte

Alle Phasen beider Workflows haben einen Skill. Erprobt ist bisher nur das Muster des
Review-Teams (an einem Spielprojekt) mit acht der heute 65 Rollen. Alles andere ist
aus der Arbeitsweise der vorhandenen Projekte abgeleitet und muss sich im ersten echten
Lauf bewähren. `retro` wertet aus, welche Rollen eigene Funde liefern; was über
mehrere Läufe nichts beiträgt, wird ruhend gestellt: Die Rolle wandert ins Plugin
`workflow-dormant` und bleibt dort abrufbar.

Empfohlene Reihenfolge zum Erproben:

1. `review-team` in einem Projekt mit früherem Review, Vergleich mit dem damaligen Bericht.
2. `setup-project` und `graph` in einem Projekt mit Backlog als CSV.
3. `team-development` und `team-acceptance` an einem kleinen Arbeitspaket.
4. `team-pilot` für ein Projekt, das gebaut, aber noch nicht benutzt ist.
5. `team-discovery` bei der nächsten neuen Idee.

Nicht enthalten: die Graph-Werkzeuge selbst. Die Hooks sind mit Tests abgedeckt. In echten
Sitzungen mit Claude Code liefen: die git-status-Prüfung nach Rollen, die Teil-Plugins, die
Abhängigkeiten zwischen den Plugins, der Prüfbefehl vor dem Commit (einmal, auch wenn Daily
und Workflow aktiv sind) und der Start von Spürnase aus dem Paket.

Die übernommenen Rollen sind englisch und teils auf US-Verhältnisse ausgelegt. Rollen zu
Recht, Finanzen und Geldanlage ersetzen keine Beratung; ihr Rahmen sagt das.

## Sicherheit

- Die Hooks führen den Befehl aus, den `.claude/workflow.json` des Projekts unter `pre_commit`
  nennt. Öffnest du ein fremdes Repository, lies diese Datei, bevor Claude dort committet.
- Spürnase liest nur öffentliche Seiten: kein Login, keine Cookies, nichts wird gepostet.
- Schreibrechte und Sperren für Rollen setzen die Hooks durch; bei einem eigenen Fehler lassen
  Hooks durch, die Schutzregeln für Rollen lehnen ab.

## Quellen und Lizenz

Mitmachen: [`CONTRIBUTING.md`](CONTRIBUTING.md).

Das Paket steht unter der MIT-Lizenz ([`LICENSE`](LICENSE)). Spürnase bringt seine eigene
MIT-Lizenz mit (`plugins/spuernase/source/LICENSE`), ebenso Backlog-Check und der
Barrierefreiheits-Supertest (`plugins/backlog-check/source/LICENSE`, `plugins/accessibility/source/LICENSE`).

Die Rollen mit `quelle: agency-agents/…` stammen aus
[msitarzewski/agency-agents](https://github.com/msitarzewski/agency-agents) (MIT), Stand
siehe `sources/agency-agents.json`, Lizenztext unter `sources/LICENSE-agency-agents`.
