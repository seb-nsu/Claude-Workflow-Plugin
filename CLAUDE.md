# Workflow-Plugin

Claude-Code-Plugin, das Arbeit in Teams aus Rollen organisiert: von der Idee über Backlog,
Entwicklung und Abnahme bis zum Review. Rollen laufen als Unteragenten mit eigener Sicht und
festgelegtem Schreibrecht; Hooks setzen die Regeln durch. Das Repository ist zugleich der
Marketplace für das ganze Paket: `daily` (schlankes Gegenstück für jede Sitzung, standardmäßig an),
`workflow` (hängt von `daily` ab, standardmäßig aus), `spuernase`, `backlog-check`, `accessibility`
und die Teil-Plugins.

## Befehle

- Prüfen: `python3 tools/team_uebersicht.py --pruefen && python3 -m unittest discover -s tools -p "test_*.py" && python3 -m unittest discover -s plugins/daily/tests -p "test_*.py"`
- Spürnase nachziehen: `python3 tools/spuernase_holen.py <pfad-zum-klon>`
- Backlog-Check oder Accessibility nachziehen: `python3 tools/werkzeug_holen.py backlog-check|accessibility <pfad-zum-klon>`
- Release: `python3 tools/version.py <x.y.z>` (alle Manifeste gleich); ohne neue Version kommt nichts an
- Icons neu erzeugen: `python3 tools/icons.py` (Pillow)
- Rückmelde-Block in allen Skills: `python3 tools/rueckmeldung.py` (mit `--schreiben` erneuern)
- Probelauf: `pruefung/probelauf.md`

## Aufbau

- `skills/<name>/SKILL.md`: Skills; `skills/bauplan/`: gemeinsame Regeln, Katalog der Stufen
- `agents/`: Kernrollen; `plugins/workflow-*/agents/`: Rollen für Spiel und Module als Teil-Plugins
  (`workflow-ruhend` als Reserve). Alle 57 erzeugt aus agency-agents mit `tools/rollen_import.py`
- `plugins/daily/`: Daily-Plugin mit eigenen Tests unter `plugins/daily/tests/`
- `plugins/spuernase/`: Spürnase als Plugin; `quelle/` ist eine Kopie (nicht von Hand ändern), die
  auch `.mcp.json` des Workflow-Plugins startet
- `plugins/backlog-check/`, `plugins/accessibility/`: eigene Prüfwerkzeuge als Plugins; `quelle/` ist
  eine Kopie (nicht von Hand ändern), die auch `team-backlog`, `team-abnahme` und `accessibility-auditor` nutzen
- `rollen-referenz/`: ausgelagerte Teile der Rollentexte (erzeugt) und Begleitdateien `<rolle>-<thema>.md` (von Hand)
- `hooks/`: Schreibrecht, Befehle, Pull-Request-Regeln, rtk (Node, nur Standardbibliothek)
- `skills/wer/TEAM.md`: erzeugt aus den Kopfzeilen der Rollen
- `quellen/`: Herkunft und Lizenzen; `docs/backlog.csv`: Backlog WP-xx
- `docs/handbuch.md`: Einzelheiten für Menschen; das README bleibt Einstieg; `CONTRIBUTING.md` für Beitragende
- `tools/umfang/`: eingefrorener Umfang (Namen, Zeilen-Hashes, `ersetzt.json`), geprüft von `tools/umfang.py`

## Regeln

- Rollen unter `agents/` und `TEAM.md` nicht von Hand ändern, sondern neu erzeugen.
- Kein Umfang geht verloren: Text verschieben statt löschen; Umformulierungen in
  `tools/umfang/ersetzt.json`, Neues mit `python3 tools/umfang.py --schreiben` aufnehmen.
- Jede Rolle ist ein Unteragent und lädt ihren ganzen Text: Rollentexte kurz halten.
- Hooks versagen bei eigenem Fehler offen, die Schutzregeln für Rollen geschlossen.
- Neue Idee aus einem fremden Repo: Herkunft und Lizenz unter `quellen/` festhalten, eigener Text.
- Format der Übergabe nur zusammen mit dem Daily-Plugin ändern (`tools/test_gleiche_teile.py` prüft es).
- Gleich in Daily und Workflow: `abgleich.py`, `rtk.mjs`, `commitpruefung.mjs`, `einmal.mjs`. Die
  Skills `weiter`, `uebergabe`, `kleine-aenderung`, `fehlersuche` sind bewusst verschiedene Fassungen.
- Veröffentlicht: keine Namen, privaten Repositories, Pfade oder Adressen in Inhalten. Umformulierte
  persönliche Zeilen stehen in `ersetzt.json` nur als `alt_kurz`.
