# Accessibility (Plugin)

Barrierefreiheits-Supertest nach WCAG 2.2 Stufe AA, jeder Befund zugeordnet zur EN 301 549
(BFSG). Ein Regel-Scan mit axe-core wird mit Skripten kombiniert, die einen Großteil der
sonst manuellen Prüfung übernehmen: Tastatur, Fokus, Reflow, Textabstand, Tooltips,
Formulare, Kontrast- und Dunkelmodus. Snapshot-Vergleich und Baseline zeigen nur Neues.

```
/plugin marketplace add seb-nsu/Claude-Workflow-Plugin
/plugin install accessibility@seb-nsu
```

- Voraussetzung: Node 22.18 oder neuer; Playwright und Chromium installiert der erste Lauf.
- Der Skill `a11y-supertest` führt durch Umfang, automatische Prüfung, manuelle Restliste,
  Bericht und CI. Er richtet den Supertest als Arbeitskopie im Projekt ein
  (`barrierefreiheit/`), weil Seiten, Zustände und Baseline dem Projekt gehören.
- Das Workflow-Plugin nutzt den Supertest über die Rolle `accessibility-auditor` in
  `team-abnahme` und `review-team`, wenn eine Oberfläche betroffen ist.

Herkunft: `quelle/` ist eine Kopie von Accessibility (Version und Commit in
`quelle/HERKUNFT.json`), geholt mit `tools/werkzeug_holen.py`. Lizenz MIT, siehe
`quelle/LICENSE`. Ausführlich: `quelle/README.md`.
