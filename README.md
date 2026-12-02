# Workflow-Plugin

Ein Plugin für Claude Code, das Arbeit in Teams aus Rollen organisiert: von der Idee über
Backlog, Entwicklung und Abnahme bis zum Review. Jede Rolle läuft als eigener Unteragent
mit eigener Sicht, eigener Notizdatei und festgelegtem Schreibrecht.

Vorbild ist das Review eines Spielprojekts: sieben Fachrollen, eine
Gegenprüfung der Belege und ein Reality-Check des fertigen Berichts.

![Prozessbild: die Plugins daily und workflow, ihre Skills, Rollen, Hooks und Werkzeuge und wie sie angesprochen werden](docs/bilder/prozessbild.svg)

Das Bild zeigt das ganze Paket: welche Skills es gibt, welche Rollen jeder Team-Skill startet,
welche Hooks von selbst laufen und welche Befehle nur der Mensch startet. Es wird mit
`python3 tools/prozessbild.py` aus den Kopfzeilen der Rollen erzeugt.

## Das Paket

Dieses Repository ist ein Marketplace für Claude Code mit fünf Plugins, die zusammen gehören:

| Plugin | Wofür | Nach der Installation |
| --- | --- | --- |
| `daily` | jede Sitzung: Übergabe und Wiederaufnahme, kleine Änderungen mit Test, Fehlersuche, Prüfbefehl vor Commits, kürzere Befehlsausgaben über rtk ([Einzelheiten](plugins/daily/README.md)) | an |
| `workflow` | Teams aus Rollen von der Idee bis zum Review (alles ab hier) | aus, bis man es im Projekt einschaltet; bringt Daily und Spürnase mit |
| `spuernase` | Web-Recherche ohne API-Schlüssel als MCP-Server ([Einzelheiten](plugins/spuernase/README.md)) | an; nur nötig, wenn Workflow aus ist |
| `backlog-check` | Backlog gegen feste Regeln prüfen, ohne KI ([Einzelheiten](plugins/backlog-check/README.md)) | aus; nur nötig, wenn Workflow aus ist |
| `accessibility` | Barrierefreiheits-Supertest nach WCAG 2.2 AA und EN 301 549 ([Einzelheiten](plugins/accessibility/README.md)) | aus; Workflow nutzt ihn in der Abnahme |

Dazu kommen die Teil-Plugins `workflow-spiel`, `workflow-ki`, `workflow-app`,
`workflow-finanzen`, `workflow-betrieb` und `workflow-ruhend` mit weiteren Rollen (siehe „Installieren“).

**In English:** A Claude Code marketplace with five plugins. `daily` is a lightweight
companion for every session (hand-over notes, resuming work, small changes with a test first,
debugging with a feedback loop, a check command before each commit, shorter command output
via rtk). `workflow` organises work in teams of roles, each running as a subagent with its
own view and write permissions enforced by hooks, from idea to review; switch it on per
project and it brings `daily` along. `spuernase` is a web research MCP server that needs no
API keys. `backlog-check` checks a backlog against fixed rules (no AI), `accessibility` runs a
WCAG 2.2 AA test with axe-core and Playwright. All texts, skills and role frames are in German; most role bodies are English.
Install with `/plugin marketplace add seb-nsu/Claude-Workflow-Plugin`, then
`/plugin install daily@seb-nsu` and optionally `/plugin install workflow@seb-nsu`.

## Die fünf wichtigsten Befehle

| Befehl | Wofür |
| --- | --- |
| `/workflow:projekt-einrichten` | einmal je Repository: prüft die CLAUDE.md, legt Rollenset und Workflow fest |
| `/workflow:team-erkundung <Idee>` | lohnt sich die Idee? Markt, Preis, Datenschutz mit Quellen, Empfehlung |
| `/workflow:team-entwicklung <Story-IDs>` | baut Stories auf einem Branch mit Tests und öffnet einen Pull Request |
| `/workflow:kleine-aenderung <was>` | kurzer Weg für Kleinigkeiten (Tippfehler, eindeutiger Fehler) |
| `/workflow:weiter` | neue Sitzung: wo stand ich, was ist der nächste Schritt? |

Nicht sicher, welche Rolle oder welcher Skill passt? `/workflow:wer` zeigt die Übersicht für das
aktuelle Projekt.

### Beispiel: von der Idee zum Pull Request

```
/workflow:projekt-einrichten
/workflow:team-erkundung Ein Abo für Fahrradreparatur beim Kunden zu Hause
   → Bericht mit Quellen, Empfehlung „weiter“
/workflow:team-konzept
/workflow:team-backlog
   → docs/backlog.csv mit Stories R1-01 … R1-12
/workflow:team-entwicklung R1-01 R1-02
   → Branch, Tests grün, Pull Request mit belegter Checkliste
/workflow:uebergabe          (am Ende der Sitzung)
/workflow:weiter             (am nächsten Tag)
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
Ein Teil-Plugin so eingeschaltet (etwa `workflow-spiel@seb-nsu`) schaltet `workflow` und `daily`
für das Projekt gleich mit ein.

Ist `workflow` an, ist auch `daily` an (Abhängigkeit), und Spürnase kommt mit. Beide
bringen gleiche Hooks mit (rtk, Prüfbefehl vor dem Commit); sie laufen trotzdem nur einmal je
Befehl. Die Skills `weiter`, `uebergabe`, `kleine-aenderung` und `fehlersuche` gibt es in
beiden Fassungen: `/daily:…` kurz und ohne Rollen, `/workflow:…` mit Rollen. Beide schreiben
dasselbe Übergabeformat; `weiter` liest die Übergabe der jeweils anderen Seite.

Wer bisher das Daily-Plugin aus dem eigenen Marketplace `seb-nsu-daily` nutzt, entfernt es
(`/plugin uninstall daily@seb-nsu-daily`). Sonst laufen dessen Hooks zusätzlich.
Wer den Marketplace `seb-nsu` noch aus dem früheren privaten Repository eingetragen hat, entfernt
ihn vorher (`/plugin marketplace remove seb-nsu`) und fügt ihn mit der neuen Adresse wieder hinzu.

Danach stehen die Skills als `/workflow:<name>` und die Rollen als `workflow:<rolle>` zur
Verfügung. Alle Plugins des Pakets tragen dieselbe Version (`version` in `plugin.json`,
gesetzt mit `python3 tools/version.py <x.y.z>`). Beim Aktualisieren kommt ein neuer Stand nur an,
wenn die Version steigt; Commits auf `main` ohne neue Version erreichen die Nutzer nicht.

Rollen für den Spiel-Workflow und die Module liegen in eigenen kleinen Plugins, damit jede
Sitzung nur die Rollen lädt, die das Projekt braucht. Bei Bedarf dazu installieren:

```
/plugin install workflow-spiel@seb-nsu      # Spiel-Workflow und Modul godot
/plugin install workflow-ki@seb-nsu         # Modul ki
/plugin install workflow-app@seb-nsu        # Modul app
/plugin install workflow-finanzen@seb-nsu   # Modul finanzen
/plugin install workflow-betrieb@seb-nsu    # Modul betrieb
```

Sie heißen dann `workflow-spiel:<rolle>` usw. Jedes Teil-Plugin hängt von `workflow` ab:
Wer eines im Projekt einschaltet, bekommt `workflow` und `daily` mit. `workflow-ruhend` ist die Reserve für Rollen,
die laut `nachziehen` über mehrere Läufe nichts beigetragen haben; derzeit ist es leer und wird nur bei Bedarf
installiert.

Skills und Rollen lesen Begleitdateien im Ordner des Plugins. Damit Claude Code dafür
nicht jedes Mal nachfragt (und Sitzungen ohne Oberfläche das Lesen nicht ablehnen), gehört
in die eigenen Einstellungen oder die `.claude/settings.json` des Projekts:

```json
{ "permissions": { "allow": ["Read(~/.claude/plugins/**)"] } }
```

`/workflow:projekt-einrichten` schlägt das vor.

### Web-Recherche mit Spürnase

Das Plugin bringt den MCP-Server [Spürnase](plugins/spuernase/README.md) mit (`.mcp.json`):
Meta-Suche über Suchmaschinen und Communities, Lesen jeder URL samt PDF, Suche innerhalb einer
Website. Die Rollen mit Web-Recherche (`business-strategist`, `data-privacy-officer`, `historian`,
`investment-researcher`, `pricing-analyst`, `product-manager`, `research-synthesist`,
`trend-researcher`, `ux-researcher`) nutzen ihn zuerst; WebSearch und WebFetch bleiben als Ersatz.

- Voraussetzung: [`uv`](https://docs.astral.sh/uv/) auf dem Rechner. Spürnase wird beim ersten Start
  aus dem Quelltext im Paket gebaut (`plugins/spuernase/quelle/`); nichts muss von Hand installiert werden.
- Zugriffsmodus für gesperrte Seiten über die Umgebungsvariable `SPUERNASE_MODE`: `full` (Standard:
  AMP, Jina, Wayback), `extended` (nur AMP und Wayback) oder `strict` (keine Umwege). `stealth`
  (getarnter Abruf gegen Bot-Prüfungen) braucht zusätzlich das Extra `stealth` in `.mcp.json`.
- Die Werkzeuge geben knappes Markdown zurück. Feeds, Sitemap und Crawl laufen über `explore`.
- Neue Spürnase-Version: `python3 tools/spuernase_holen.py <pfad-zum-klon>` kopiert den Quelltext
  ins Paket und hält den Commit in `quelle/HERKUNFT.json` fest. Die Werkzeugnamen der Rollen erzeugt
  `tools/rollen_import.py`.
- Ohne Workflow, nur mit Daily: `/plugin install spuernase@seb-nsu`. Ist `workflow` an, ist das
  eigene Plugin unnötig; beide zusammen starten den Server zweimal.

### Backlog-Check und Barrierefreiheit

Zwei eigene Prüfwerkzeuge liegen als Kopie im Paket und werden von den Team-Skills aufgerufen:

- [Backlog-Check](plugins/backlog-check/README.md) prüft das Backlog gegen die Regeln BC-01 bis
  BC-18 (fehlende oder nicht prüfbare Kriterien, zu große Stories, Zyklen, Dubletten).
  `team-backlog` lässt es vor dem `reality-checker` laufen, `team-abnahme` legt die Ausgabe als
  Beleg ab. Braucht Python 3.11; das Format von `docs/backlog.csv` wird erkannt.
- Der [Barrierefreiheits-Supertest](plugins/accessibility/README.md) prüft nach WCAG 2.2 AA und
  EN 301 549. `team-abnahme` lässt ihn bei neuer Oberfläche laufen, wenn er im Projekt
  eingerichtet ist; der `accessibility-auditor` bewertet dann nur Kandidaten und Restliste.
  Braucht Node 22.18 und Playwright.
- Neue Version: `python3 tools/werkzeug_holen.py backlog-check|accessibility <pfad-zum-klon>`
  kopiert den Quelltext und hält den Commit in `quelle/HERKUNFT.json` fest.

## Aufbau

Drei Ebenen, jede einzeln nutzbar:

| Ebene | Beispiel | Wann |
| --- | --- | --- |
| **Rolle** | „Lass den `pricing-analyst` den Preis für X prüfen“ | eine Frage, eine zweite Meinung; ohne Gegenprüfung |
| **Team** | `/workflow:team-erkundung <Idee>` | ein belegtes Ergebnis für die nächste Phase |
| **Workflow** | Phasen in Reihenfolge | ein Vorhaben von Anfang bis Ende |

Zwei Workflows, je Projekt gewählt in `.claude/workflow.json`:

**`produkt`** – Produktentwicklung

| Phase | Skill | Ergebnis |
| --- | --- | --- |
| Erkundung | `/workflow:team-erkundung` | Markt, Geschäftsmodell, Preis, Datenschutz, wahlweise ein simuliertes Käuferpanel; Empfehlung weiter, Stopp oder Kurswechsel |
| Konzept | `/workflow:team-konzept` | Konzept, offene Fragen |
| Backlog | `/workflow:team-backlog` | Backlog mit Kriterien, Arbeitspakete, ADRs, Startaufträge |
| Entwicklung | `/workflow:team-entwicklung` | Branch mit Tests, Code, Doku; Pull Request mit belegter Checkliste |
| Abnahme | `/workflow:team-abnahme` | Abnahmebericht mit Empfehlung; wahlweise Zweitprüfung durch eine andere Modellfamilie |
| Abschluss | `/workflow:pr-abschliessen` | Pull Request mit grüner CI und beantworteten Kommentaren, Merge nach Zustimmung |
| Pilot | `/workflow:team-pilot` | Vorab-Durchgang je Persona, Auswertung echter Rückmeldungen |
| Stand-Review | `/workflow:review-team` | Bericht mit Arbeitspaketen |
| Nachziehen | `/workflow:nachziehen` | Doku, Lessons Learned, Prüfung vor Veröffentlichung |

**`spiel`** – Spieleentwicklung

| Phase | Skill | Ergebnis |
| --- | --- | --- |
| Design | `/workflow:spiel-design` | Design-Dokument, Spezifikation mit Regel-IDs |
| Balancing | `/workflow:spiel-balancing` | begründete Werte mit Simulationsbeleg |
| Produktion | `/workflow:spiel-produktion` | Aufträge, Erzeugen aus Startbildern (Posen, Bewegungen, Sprite-Sheets) und Prüfung für Grafik, Ton, Texte |
| Einbau, Abnahme, Spieltest, Stand-Review, Nachziehen | wie oben | wie oben |

**Module** (zuschaltbar je Projekt): `ki` (Prompts, RAG, Modellprüfung, Agenten, MCP),
`app` (Mobile, Desktop), `finanzen` (Controlling, Cloud-Kosten, Finanzmodell,
Wertpapieranalyse), `godot`.
Dazu `betrieb` (Performance, CI und Auslieferung, Zuverlässigkeit, Datensicherung,
Störungen); `ki` umfasst auch Datenpipelines, `finanzen` auch Zahlungen und Abos.

**Wege in der Entwicklung:** Für einen Umbau hält der `testautor` zuerst das heutige
Verhalten mit Tests fest, die auf dem alten Stand grün sind; für eine Leistungsverbesserung
wird vorher und nachher unter gleichen Bedingungen gemessen
([`skills/team-entwicklung/referenz/wege.md`](skills/team-entwicklung/referenz/wege.md)).

Dazu `/workflow:bauplan` (Regeln für alle Teams), `/workflow:wer` (Übersicht, gefiltert
auf das Projekt), `/workflow:graph` (Rückverfolgung und Graphen) und
`/workflow:projekt-einrichten` (einmal je Repository).

Für den Anschluss zwischen Sitzungen, ohne Team: `/workflow:uebergabe` hält am Ende den
Stand fest (Commit, geänderte Pfade, Belege, Entscheidungen, Offenes, nächster Schritt),
`/workflow:weiter` gleicht diese Übergabe in einer frischen Sitzung mit dem echten Stand
des Repositorys ab und nennt den nächsten Schritt.

Die Diagramme beider Workflows und alle 65 Rollen stehen in
[`skills/wer/TEAM.md`](skills/wer/TEAM.md), erzeugt aus den Kopfzeilen unter `agents/`.

## Verwenden

```
/workflow:projekt-einrichten          einmal je Repository: Workflow, Module, Team
/workflow:wer                         Übersicht: wen gibt es für dieses Projekt
/workflow:wer Preis für die App festlegen
/workflow:team-erkundung <Idee>       Idee prüfen
/workflow:team-entwicklung            Arbeitspaket laut Startauftrag umsetzen
/workflow:kleine-aenderung            kleine Änderung: eine Rolle, Prüfbefehl, Kurzabnahme
/workflow:team-abnahme                Pull Request abnehmen (frische Sitzung)
/workflow:pr-abschliessen              abgenommenen Pull Request bis zum Merge führen
/workflow:team-pilot                  Nutzertest vorbereiten oder auswerten
/workflow:review-team                 Review des aktuellen Stands
/workflow:uebergabe                   Stand am Ende der Sitzung festhalten
/workflow:weiter                      in einer frischen Sitzung wieder aufnehmen
/workflow:fehlersuche                 Ursache eines Fehlers finden, bevor etwas geändert wird
/workflow:sitzung-auswerten           belegen, warum ein Skill in einer Sitzung falsch lief
```

Alle Skills: `/workflow:bauplan`, `/workflow:wer`, `/workflow:graph`,
`/workflow:projekt-einrichten`, `/workflow:team-erkundung`, `/workflow:team-konzept`,
`/workflow:team-backlog`, `/workflow:team-entwicklung`, `/workflow:kleine-aenderung`, `/workflow:team-abnahme`,
`/workflow:team-pilot`, `/workflow:review-team`, `/workflow:nachziehen`,
`/workflow:spiel-design`, `/workflow:spiel-balancing`, `/workflow:spiel-produktion`,
`/workflow:uebergabe`, `/workflow:weiter`, `/workflow:fehlersuche`,
`/workflow:pr-abschliessen`, `/workflow:sitzung-auswerten`.

### Nur vom Menschen gestartet

Diese Skills tragen `disable-model-invocation: true`. Sie kosten viel oder wirken nach
außen und starten nie von selbst; andere Skills und Rollen nennen sie nur als
Slash-Befehl, den der Mensch eingibt:

- `/workflow:team-entwicklung`
- `/workflow:kleine-aenderung`
- `/workflow:team-pilot`
- `/workflow:spiel-produktion`
- `/workflow:pr-abschliessen`

`/workflow:wer`, `/workflow:bauplan` und `/workflow:team-abnahme` bleiben vom Modell
aufrufbar. Laut Dokumentation von Claude Code nimmt das Feld die Beschreibung des Skills aus
dem Kontext; als Slash-Befehl bleibt er aufrufbar. In einer Sitzung beobachtet ist das noch nicht.
`tools/test_skills.py` prüft die Liste, das Feld und dass niemand einen dieser Skills als
`workflow:<name>` ohne Schrägstrich aufruft.

### In anderen Agenten-Programmen

Neben `.claude-plugin/plugin.json` trägt das Repository ein zweites Manifest nach dem
offenen Plugin-Format (`plugin.json` im Wurzelverzeichnis) und einen zweiten Katalog
(`.agents/plugins/marketplace.json`), beide mit dem Namen `workflow`. Skills und Rollen
gibt es nur einmal; nichts wird als Kopie gepflegt.

| Programm | Skills | Rollen (`agents/`) | Hooks (Schreibrechte, Sperren) |
| --- | --- | --- | --- |
| Claude Code | ja | ja | ja |
| Programme mit offenem Plugin-Format | voraussichtlich ja [nicht geprüft] | voraussichtlich nein | nein |
| Codex | voraussichtlich ja [nicht geprüft] | unklar, ob `agents/` mit eigenen Rollen kollidiert | erst nach Freigabe durch den Menschen; bis dahin greifen die Schreibrechte nicht |

Skills, die ohne Hooks unsicher wären (`team-entwicklung`, `kleine-aenderung`,
`team-abnahme`, `review-team`, `pr-abschliessen`), sagen das in ihrer ersten Zeile. Hooks für Codex werden nur nach
ausdrücklicher Zustimmung gebaut.

## Handbuch

Einzelheiten stehen in [`docs/handbuch.md`](docs/handbuch.md): Katalog der Stufen,
Strenge, Regeln über alle Phasen, Prüfungen in der CI, Kennzahlen, Graphen, was das
Projekt beisteuert, Rollen pflegen, Eingangsprüfung, technische Durchsetzung und
Schreibrechte. Maßgeblich für Teams ist der Skill `bauplan`; das Handbuch beschreibt
ihn für Menschen.

## Erprobung

Die Tests unter `tools/` lesen Dateien: Aufbau der Skills, Verweise auf Rollen, Skripte
und Phasen, die Skripte selbst. Ob eine Sitzung den Anweisungen folgt, zeigt nur ein
echter Lauf. Dafür gibt es [`pruefung/probelauf.md`](pruefung/probelauf.md) mit den
Punkten je Skill und einem Protokoll. Bisher ist nur das Muster von `review-team` an einem
echten Projekt erprobt.

Zwei Läufer helfen dabei, beide von Hand gestartet und nur beratend:

- `tools/probe.py ausloesen`: Auslöse-Probe. Je Skill zwei bis drei deutsche Aufträge aus
  `pruefung/ausloesen.json`, die den Skill nicht nennen. Je Auftrag eine Sitzung ohne
  Oberfläche in einem leeren Wegwerfordner; gezählt wird am Werkzeugaufruf, ob der
  erwartete Skill geladen wurde. Ergebnis unter `pruefung/ergebnisse/`.
- `tools/probe.py vergleich --basis main`: Vergleichslauf. Die festen Aufgaben aus
  `pruefung/vergleich/` laufen einmal mit dem Hauptzweig und einmal mit dem aktuellen
  Stand. Vier Ergebnisse: `bestanden`, `nicht bestanden`, `nicht anwendbar`,
  `nicht ausgeführt` mit Grund.

Beide setzen voraus, dass `claude -p --plugin-dir … --output-format stream-json` das Plugin
lädt und die Skill-Aufrufe ausgibt. Geprüft mit Claude Code 2.1.334: Es lädt, wenn `plugins/daily`
als zweites `--plugin-dir` dabei ist (Abhängigkeit); `probe.py` gibt beide mit. Lädt das Plugin nicht oder
ist eine installierte Kopie gleichen Namens aktiv, steht „nicht ausgeführt“ da, nie
0 Prozent. Jeder Lauf kostet Tokens nach Preisliste.

Lief ein Skill in einer echten Sitzung anders als beschrieben, belegt
`/workflow:sitzung-auswerten` aus dem Verlauf der Sitzung mit Zeilen, was geschah (Skill
gelistet und aufgerufen, Rollen, Hooks, Fehler), und ordnet die Abweichung einer Ursache zu.

Jeder Skill endet mit einem festen Block „Rückmeldung zum Skill“, den
`tools/rueckmeldung.py --schreiben` erzeugt und `tools/test_skills.py` wörtlich prüft.

## Backlog

Offene Erweiterungen des Plugins stehen in [`docs/backlog.csv`](docs/backlog.csv), im selben
Format, das `team-backlog` für Projekte anlegt.

## Quellen

Die meisten Rollen stammen aus agency-agents (`quellen/agency-agents.json`). Ideen und
Aufbau einzelner Teile stammen aus ponytail, Claude-Code-Game-Studios und scrum-skill;
was genau und was bewusst nicht, steht in
[`quellen/weitere-quellen.md`](quellen/weitere-quellen.md).

## Stand und nächste Schritte

Alle Phasen beider Workflows haben einen Skill. Erprobt ist bisher nur das Muster des
Review-Teams (an einem Spielprojekt) mit acht der heute 65 Rollen. Alles andere ist
aus der Arbeitsweise der vorhandenen Projekte abgeleitet und muss sich im ersten echten
Lauf bewähren. `nachziehen` wertet aus, welche Rollen eigene Funde liefern; was über
mehrere Läufe nichts beiträgt, wird ruhend gestellt: Die Rolle wandert ins Plugin
`workflow-ruhend` und bleibt dort abrufbar.

Empfohlene Reihenfolge zum Erproben:

1. `review-team` in einem Projekt mit früherem Review, Vergleich mit dem damaligen Bericht.
2. `projekt-einrichten` und `graph` in einem Projekt mit Backlog als CSV.
3. `team-entwicklung` und `team-abnahme` an einem kleinen Arbeitspaket.
4. `team-pilot` für ein Projekt, das gebaut, aber noch nicht benutzt ist.
5. `team-erkundung` bei der nächsten neuen Idee.

Nicht enthalten: die Graph-Werkzeuge selbst. Die Hooks sind mit Tests abgedeckt. In echten
Sitzungen mit Claude Code liefen: die git-status-Prüfung nach Rollen, die Teil-Plugins, die
Abhängigkeiten zwischen den Plugins, der Prüfbefehl vor dem Commit (einmal, auch wenn Daily
und Workflow aktiv sind) und der Start von Spürnase aus dem Paket.

Die übernommenen Rollen sind englisch und teils auf US-Verhältnisse ausgelegt. Rollen zu
Recht, Finanzen und Geldanlage ersetzen keine Beratung; ihr Rahmen sagt das.

## Sicherheit

- Die Hooks führen den Befehl aus, den `.claude/workflow.json` des Projekts unter `vor_commit`
  nennt. Öffnest du ein fremdes Repository, lies diese Datei, bevor Claude dort committet.
- Spürnase liest nur öffentliche Seiten: kein Login, keine Cookies, nichts wird gepostet.
- Schreibrechte und Sperren für Rollen setzen die Hooks durch; bei einem eigenen Fehler lassen
  Hooks durch, die Schutzregeln für Rollen lehnen ab.

## Quellen und Lizenz

Mitmachen: [`CONTRIBUTING.md`](CONTRIBUTING.md).

Das Paket steht unter der MIT-Lizenz ([`LICENSE`](LICENSE)). Spürnase bringt seine eigene
MIT-Lizenz mit (`plugins/spuernase/quelle/LICENSE`), ebenso Backlog-Check und der
Barrierefreiheits-Supertest (`plugins/backlog-check/quelle/LICENSE`, `plugins/accessibility/quelle/LICENSE`).

Die Rollen mit `quelle: agency-agents/…` stammen aus
[msitarzewski/agency-agents](https://github.com/msitarzewski/agency-agents) (MIT), Stand
siehe `quellen/agency-agents.json`, Lizenztext unter `quellen/LICENSE-agency-agents`.
