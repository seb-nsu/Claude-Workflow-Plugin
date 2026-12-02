# Spürnase (Plugin)

Web-Recherche für Claude Code ohne API-Schlüssel, als MCP-Server: Meta-Suche über Suchmaschinen
und Communities (Reddit, Hacker News, Stack Overflow, GitHub, arXiv, Nachrichten, YouTube), jede
URL lesen samt PDF und Feeds, Suche innerhalb einer Website, Crawl über `explore`. Nur lesend:
kein Login, keine Cookies, nichts wird gepostet.

```
/plugin marketplace add seb-nsu/Claude-Workflow-Plugin
/plugin install spuernase@seb-nsu
```

- Voraussetzung: [`uv`](https://docs.astral.sh/uv/). Beim ersten Start baut `uvx` Spürnase aus
  `quelle/` in diesem Ordner; nichts muss von Hand installiert werden.
- Zugriffsmodus über `SPUERNASE_MODE`: `full` (Standard: AMP, Jina, Wayback), `extended` (nur AMP
  und Wayback) oder `strict` (keine Umwege).
- Das Workflow-Plugin bringt denselben Server schon mit. Ist `workflow` an, braucht es dieses
  Plugin nicht; beide zusammen starten den Server zweimal.
- Der Skill `spuernase` beschreibt die Kommandozeile (`spuernase research …`) für den Fall, dass
  Spürnase außerhalb von Claude Code installiert ist.

Herkunft: `quelle/` ist eine Kopie des Spürnase-Quelltexts (Version und Commit in
`quelle/HERKUNFT.json`), geholt mit `tools/spuernase_holen.py`. Lizenz MIT, siehe
`quelle/LICENSE`. Die ausführliche Beschreibung steht in `quelle/README.md`.
