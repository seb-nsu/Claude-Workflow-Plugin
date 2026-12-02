# Daily-Plugin

Schlankes Claude-Code-Plugin für jede Sitzung: Skills `weiter`, `uebergabe`,
`kleine-aenderung`, `fehlersuche`, eine Prüfrolle und drei Hooks. Gegenstück zum
Workflow-Plugin (Teams und Rollen) im selben Paket, das nur für Team-Läufe aktiviert wird und
von Daily abhängt.

## Befehle

- Prüfen: `python3 -m unittest discover -s tests -p "test_*.py"`
- Nur Hooks: `python3 -m unittest tests.test_hooks`

## Aufbau

- `.claude-plugin/`: Manifest; der Marketplace liegt an der Wurzel des Pakets
- `skills/<name>/SKILL.md`: Skills; `weiter/scripts/abgleich.py` ist gleich wie im Workflow-Plugin
- `agents/pruefer.md`: einzige Rolle, nur lesend
- `hooks/`: `claude-md.mjs` (SessionStart), `vor-commit.mjs` und `rtk.mjs` (PreToolUse Bash), gemeinsame Hilfen in `gemeinsam.mjs`;
  `rtk.mjs`, `commitpruefung.mjs` und `einmal.mjs` sind gleich wie im Workflow-Plugin
- `vorlagen/`: globale CLAUDE.md und `.claude/workflow.json` zum Kopieren
- `tests/`: Standardbibliothek von Python, Hooks werden mit Node aufgerufen
- `quellen/`: Lizenzen der Vorbilder für `fehlersuche`

## Regeln

- Feste Kosten klein halten: Jede Skill-Beschreibung wird in jeder Sitzung geladen.
  Beschreibungen unter 500 Zeichen (Test prüft das), keine weiteren Rollen ohne Grund.
- Hooks nur mit Node-Standardbibliothek; bei eigenem Fehler durchlassen (fail open).
- Konfiguration nur über `.claude/workflow.json`, dieselbe Datei wie im Workflow-Plugin.
  Neue Schlüssel im README unter „Einstellungen“ beschreiben.
- Format der Übergabe nicht ändern, ohne `abgleich.py` und das Workflow-Plugin mitzuziehen.
- `abgleich.py`, `rtk.mjs`, `commitpruefung.mjs`, `einmal.mjs`: in beiden Plugins gleich ändern
  (`tools/test_gleiche_teile.py`). Die Skills sind bewusst verschiedene Fassungen, nicht angleichen.
- Texte auf Deutsch, Skill-Namen ohne Umlaute.
