# Backlog-Check (Plugin)

Prüft einen Backlog gegen feste Regeln, bevor Stories in die Umsetzung gehen: fehlende oder
nicht prüfbare Akzeptanzkriterien, zu große Stories, versteckte Abhängigkeiten, Zyklen,
mögliche Dubletten und Widersprüche. Jeder Befund nennt Regel und Textstelle. Ohne KI, nur
Python-Standardbibliothek.

```
/plugin marketplace add seb-nsu/Claude-Workflow-Plugin
/plugin install backlog-check@seb-nsu
```

- Voraussetzung: Python 3.11 oder neuer. Aufruf über `scripts/backlog_pruefen.py`, das den
  Quelltext aus `quelle/src` lädt; nichts muss installiert werden.
- Der Skill `backlog-check` beschreibt Aufruf und Umgang mit den Befunden.
- Das Workflow-Plugin ruft dieselbe Kopie in `team-backlog` und `team-abnahme` auf. Ist
  `workflow` an, braucht es dieses Plugin nicht.

Herkunft: `quelle/` ist eine Kopie von Backlog-Check (Version und Commit in
`quelle/HERKUNFT.json`), geholt mit `tools/werkzeug_holen.py`. Lizenz MIT, siehe
`quelle/LICENSE`. Regeln und Formate stehen in `quelle/docs/KONZEPT.md`.
