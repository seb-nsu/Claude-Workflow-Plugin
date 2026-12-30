> **Copy in the workflow package.** Installation as a plugin for Claude Code: see [`../README.md`](../README.md) (`/plugin install spuernase@seb-nsu`). The commands below with `git+https://github.com/seb-nsu/Spuernase` assume access to the Spürnase repository; from this folder it also works with `uvx --from "<path-to-source>[all]" spuernase …`.

# Spürnase

Lese- und Suchzugriff aufs **gesamte** öffentliche Web für KI-Agenten – nicht nur auf eine feste Liste von Plattformen.
Eine CLI (JSON-Ausgabe) plus ein MCP-Server (knappes Markdown, spart Tokens), keine API-Keys nötig, keine Browser-Cookies.

Inspiriert von [Agent-Reach](https://github.com/Panniantong/agent-reach). Das einheitliche Ergebnis-Format
und die Fallback-Ketten sind übernommen. Der Kern ist umgedreht: Agent-Reach ist eine Liste von
Plattform-Kanälen mit einem Web-Fallback. Bei Spürnase ist der **generische Weg der Kern**, und Site-Adapter
liefern nur Zusatzdaten.

## Installation

**Ohne Installation, mit [`uv`](https://docs.astral.sh/uv/):** `uvx` lädt den festen Commit (Version 0.6.1) beim ersten Aufruf und hält ihn
im Zwischenspeicher.

```bash
uvx --from "spuernase[all] @ git+https://github.com/seb-nsu/Spuernase@9fed96b58a6a702aa6b829157c86a6bb1b4345e1" spuernase research "rust async cancellation"
claude mcp add spuernase -- uvx --from "spuernase[pdf,ocr,mcp] @ git+https://github.com/seb-nsu/Spuernase@9fed96b58a6a702aa6b829157c86a6bb1b4345e1" spuernase mcp
```

**Mit pip:**

```bash
pip install "spuernase[all] @ git+https://github.com/seb-nsu/Spuernase@9fed96b58a6a702aa6b829157c86a6bb1b4345e1"   # fester Commit, Version 0.6.1
pip install -e ".[all,dev]"   # Entwicklung
claude mcp add spuernase -- spuernase mcp   # als MCP-Server in Claude Code
```

Neue Version: `version` in `pyproject.toml` und `__version__` in `spuernase/__init__.py` erhöhen (die CI verlangt das,
sobald sich eine ausgelieferte Datei ändert: `python scripts/version_pruefen.py --basis origin/main`). Nach dem Merge
die Befehle oben auf den neuen Commit setzen. Einen Tag erst eintragen, wenn es ihn gibt (bisher nur `v0.3.0`), sonst
schlägt der Befehl fehl. Das Workflow-Plugin enthält eine Kopie und wird dort mit
`python3 tools/fetch_spuernase.py <Pfad zum Klon>` nachgezogen.

Pflicht-Abhängigkeiten: `requests`, `beautifulsoup4`, `lxml`, `markdownify`.
Optional (Extras): `pdf` (PDFs), `ocr` (gescannte PDFs, dazu das Programm `tesseract` mit Sprachpaketen
`deu`/`eng`), `browser` (Playwright für JavaScript-Seiten, dazu Chrome/Chromium oder `playwright install chromium`),
`youtube` (yt-dlp), `mcp` (MCP-Server), `stealth` (curl_cffi und patchright für den Modus `stealth`),
`extract` (trafilatura als zweiter Extraktor), `office` (Word, Excel, PowerPoint und EPUB über
[markitdown](https://github.com/microsoft/markitdown), ab 0.6.0). Alles zusammen: `.[all]`.

## Befehle

```bash
spuernase research "rust async cancellation" --top 5      # suchen + passende Absätze der Top-Seiten
spuernase research "Wärmepumpe Förderung" --lang de --days 30   # deutsch, nur der letzte Monat
spuernase search "vector db benchmark" -s all --text       # Meta-Suche über alle Quellen
spuernase search "lora finetuning" --site reddit.com       # site: + automatisches Routing zur Reddit-API
spuernase search "SAP Quartalszahlen" -s news --lang de --days 7   # Sprache und Zeitraum
spuernase read https://beliebige-seite.de/artikel          # HTML/PDF/Office/EPUB/RSS/JSON → Markdown
spuernase read URL --offset 30000                          # lange Dokumente seitenweise
spuernase read URL -q "Wie hoch ist die Förderung?"        # nur die Absätze, die zur Frage passen
spuernase site-search heise.de "wärmepumpe förderung"      # Suche INNERHALB jeder Website
spuernase crawl https://docs.example.com -q "auth tokens"  # relevanzgesteuertes Crawlen
spuernase feeds https://blog.example.com                   # RSS/Atom finden + lesen
spuernase sitemap example.com --contains /blog/
spuernase github-trending -p woche -l python --text      # GitHub Trending: meiste Sterne diese Woche (tag/woche/monat)
spuernase github-top "topic:llm language:python" -n 20     # meiste Sterne für eine GitHub-Suche
spuernase github-rising --days 7                           # neu angelegt und schnell gewachsen
spuernase providers                                        # welche Quellen aktiv sind
spuernase cache --text                                     # Cache anzeigen (--prune, --clear)
spuernase read URL --mode stealth                          # getarnt: für Seiten hinter Bot-Prüfungen
spuernase messlauf --out messlauf                          # Messlauf gegen echte Seiten (Bericht als JSON und Markdown)
```

## Wie „jede Seite" funktioniert

**Lesen** (`read`): Kette mit Protokoll in `meta.attempts`
1. Site-Adapter (strukturierte APIs, z. B. Kommentarbäume): Reddit, Hacker News, GitHub, Wikipedia, YouTube,
   arXiv, alle StackExchange-Seiten, X (über fxtwitter), Bluesky, **jeder** Mastodon-Server
2. Direkter Abruf + generische Extraktion: Readability-artiges Scoring, entfernt Navigation, Cookie-Banner,
   Sidebars; liefert Titel, Autor, Datum (Meta-Tags, JSON-LD, `<time>`), Feeds, OpenSearch, AMP, Canonical
   - 2b. **Lokaler Browser** (Playwright, optional), wenn die Seite JavaScript braucht, fast leer ist oder den
     Abruf abweist. Läuft auf deinem Rechner, ist in jedem Modus erlaubt und prüft jede Anfrage der Seite
     (Skripte, Frames) gegen den SSRF-Schutz. Bilder, Medien und Schriften lädt er nicht.
   - 2c. **Getarnt** (nur im Modus `stealth`), wenn der Abruf abgewiesen wird oder eine Bot-Prüfung zurückkommt:
     erst ein Abruf mit dem TLS-Fingerabdruck eines echten Chrome (curl_cffi), dann ein Browser ohne
     Automatisierungsmerkmale (patchright), der Cloudflare-Prüfseiten abwartet und das Turnstile-Kästchen anklickt.
3. AMP-Version (oft ohne Paywall und ohne JavaScript)
4. Jina Reader (rendert JavaScript-Seiten; Drittanbieter)
5. Wayback-Machine-Snapshot (bei 403/404)

**Bot-Prüfseiten** (Cloudflare, DataDome, PerimeterX, Imperva, Akamai) zählen nie als Inhalt; im Protokoll steht
`bot_check`.

**Paywalls und Cookie-Wände** zählen nie als Inhalt. Erkannt werden deutsche, englische, französische und spanische
Formulierungen („Jetzt weiterlesen mit SPIEGEL+“, „Z+ (abopflichtiger Inhalt)“, „Zustimmen und weiter“,
„Subscribe to continue reading“ …) und die schema.org-Angabe `isAccessibleForFree: false`. Ein langer Artikel mit
„Jetzt abonnieren“ in der Fußzeile bleibt Inhalt. Je nach Modus probiert Spürnase dann die Umwege, sonst kommt
`ACCESS_DENIED` mit dem Grund (Paywall oder Cookie-Wand).

**Nur passende Absätze:** `read --query` und `research` teilen die Seite in Absätze, bewerten sie nach der Frage
(BM25, ohne Zusatzpaket) und geben nur die besten zurück, in Dokumentreihenfolge, mit `[…]` an Lücken und den
Positionen in `meta.passages`. `research` liefert so standardmäßig höchstens 3.000 Zeichen je Seite
(`--max-chars`, `--full-pages` für den Seitenanfang wie früher).

**Gescannte PDFs:** Seiten ohne Text gehen durch die Texterkennung (Tesseract, Standard `deu+eng`, höchstens 30
Seiten). Welche Seiten erkannt wurden, steht in `metadata.ocr_pages`; fehlt Tesseract, steht der Grund in
`metadata.ocr_note`.

Verglichen werden Wörter ohne Umlaute und Endungen; „für“, „über“ und „können“ zählen nicht. Ein Suchwort ab fünf
Buchstaben findet auch Zusammensetzungen („Zufriedenheit“ in „Kundenzufriedenheit“), mit halbem Gewicht.

**Word, Excel, PowerPoint, EPUB** (Extra `office`): `.docx`, `.xlsx`, `.xls`, `.pptx` und `.epub` werden am Inhalt
erkannt. Die alten Formate `.doc` und `.ppt` und verschlüsselte Dateien gehen nicht.

**Aufbereiten mit Grenzen:** Jede Seite wird in einem eigenen Prozess in Text umgewandelt, der nach 30 Sekunden (PDF:
300, wegen der Texterkennung) beendet wird; höchstens 4 Seiten gleichzeitig. Diese Prozesse haben kein Netz.

**Suchen** (`search`): Provider laufen parallel, Ergebnisse werden per Reciprocal Rank Fusion gemischt und per
kanonischer URL dedupliziert. Treffer, die mehrere Engines liefern, steigen nach oben. Treffer, die mit der Anfrage nur
ein Allerweltswort teilen („Test“, „Vergleich“, „2026“), sinken nach unten. Dieselbe Meldung auf verschiedenen Seiten
mit leicht anderem Titel wird ein Treffer; die übrigen Links stehen in `duplicates`. Titel, die sich in einer Zahl, einer
Verneinung oder auf beiden Seiten in einem Wort unterscheiden, bleiben getrennt.
`--lang de` und `--days 7` gehen an jede Quelle in ihrem eigenen Format (DuckDuckGo Region und Zeitraum, Google
News `when:7d`, Brave `freshness`, SearXNG `time_range`, Hacker News, Reddit, GitHub, Stack Overflow, arXiv,
Wikipedia-Sprache). Danach fallen datierte Treffer, die älter sind, heraus; Treffer ohne Datum bleiben.

| Typ | Provider |
|---|---|
| Ganzes Web | DuckDuckGo, Mojeek, Exa (gehosteter MCP, ohne Key), SearXNG (`SPUERNASE_SEARXNG_URL`), Brave (`BRAVE_API_KEY`) |
| Vertikal | Wikipedia, Hacker News, Reddit, GitHub, Stack Overflow, arXiv, Google News RSS, YouTube (yt-dlp) |

Presets: `auto` (Web + Wikipedia), `web`, `community`, `research`, `news`, `all`.

**Site-Suche** (`site-search`) für Seiten, die keine Suchmaschine gut abdeckt; drei Wege parallel, fusioniert:
Engines mit `site:`, die **eigene Suche der Website** (automatisch über OpenSearch-Discovery gefunden) und
Abgleich gegen Sitemap- und Feed-Einträge.

## Sicherheit

- SSRF-Schutz: nur öffentliche http(s)-Ziele. DNS wird aufgelöst und **jeder Redirect-Hop** neu geprüft.
  Loopback, private Netze, Link-Local/Metadata, `.local` und `.internal` sind blockiert. Die Verbindung geht genau
  an die geprüften Adressen (DNS-Pinning), eine Domain kann also nicht zwischen Prüfung und Abruf auf eine interne
  Adresse umspringen. Das gilt auch für den getarnten Abruf: curl_cffi bekommt die geprüften Adressen über
  `CURLOPT_RESOLVE` und fragt kein eigenes DNS. Grenze: Über einen HTTP-Proxy löst der Proxy den Namen selbst auf,
  im lokalen Browser löst Chrome selbst auf; dort gilt die Prüfung je Anfrage ohne Pinning.
- Cache unter `~/.cache/spuernase`: Einträge älter als 7 Tage werden gelöscht, über 200 MB die ältesten zuerst;
  einzelne Antworten über 20 MB werden nicht gespeichert.
- Office- und EPUB-Dateien: Verlinkte Bilder oder Vorlagen lädt niemand nach. Von markitdown laufen nur die
  Umwandler auf den schon geladenen Bytes, in einem Prozess, in dem Python-Code keine Verbindung öffnen kann.
  Dateien, die entpackt über 128 MB groß wären, werden abgelehnt.
- Größenlimit (15 MB), Zeitlimits, Höflichkeitsabstand pro Host, Rate-Limit-Cooldown pro Provider
- Keine Logins, kein Kopieren von Browser-Cookies, kein Schreiben auf Plattformen
- `SPUERNASE_NO_THIRD_PARTY=1` schaltet alle Dienste ab, die die URL bzw. Anfrage an Dritte schicken
  (Exa, Jina, Wayback, fxtwitter)
- `crawl` respektiert robots.txt immer (auch `Crawl-delay` und `Request-rate`, höchstens 30 Sekunden) und lädt
  parallel (`--workers`, Standard 4), mit Höflichkeitsabstand je Host; einzelne `read`-Aufrufe verhalten sich wie
  ein Browser. `crawl` und die Suche nutzen nie den getarnten Abruf.
- **Zugriffsmodus** für `read` und `research`: legt fest, ob Spürnase gesperrte Seiten umgehen darf
  (`--mode`, Parameter `mode=`, Umgebung `SPUERNASE_MODE`; deutsche Namen gehen auch):

  | Modus | Wege nach dem direkten Abruf | Paywall ohne Volltext |
  |---|---|---|
  | `strict` / `strikt` | keine | `ACCESS_DENIED` |
  | `extended` / `erweitert` | AMP-Version, Wayback Machine | `ACCESS_DENIED`, wenn beide nichts liefern |
  | `full` / `voll` (Standard) | AMP, Jina Reader, Wayback Machine | `ACCESS_DENIED`, wenn alle nichts liefern |
  | `stealth` / `getarnt` | getarnter Abruf und Browser, dann wie `full` | `ACCESS_DENIED`, wenn alle nichts liefern |

  Ein Paywall-Anreißer wird nie als Inhalt ausgegeben. Welcher Weg den Text geliefert hat, steht in
  `items[0].source` (`direct`, `stealth`, `amp`, `wayback` …), der Modus in `meta.mode`. Der Modus `stealth`
  bleibt eine bewusste Wahl: Er umgeht Bot-Prüfungen, nie Logins oder Paywalls (keine Cookies, nichts wird
  gespeichert, keine Lösungsdienste). In der Bibliothek gilt `strict=True` bzw. `SPUERNASE_STRICT=1` noch als
  `mode="strict"`, ist aber veraltet.

## Konfiguration (Umgebungsvariablen)

| Variable | Wirkung |
|---|---|
| `SPUERNASE_SEARXNG_URL` | eigene SearXNG-Instanz (beste Suchqualität, 70+ Engines) |
| `BRAVE_API_KEY`, `GITHUB_TOKEN` | optionale Keys für höhere Limits |
| `SPUERNASE_NO_THIRD_PARTY=1` | keine Drittanbieter-Fallbacks |
| `SPUERNASE_MODE` | Zugriffsmodus als Standard: `strict`, `extended`, `full` oder `stealth` |
| `SPUERNASE_STEALTH_PROFILE`, `SPUERNASE_CHALLENGE_WAIT` | Browser-Fingerabdruck für curl_cffi (`chrome`), Wartezeit auf eine Bot-Prüfung (20 s) |
| `SPUERNASE_EXTRACTOR` | `builtin` (Standard) oder `trafilatura` (Extra `extract`) |
| `SPUERNASE_MCP_FORMAT` | `json`: MCP-Werkzeuge geben das volle Ergebnis als JSON statt knappem Markdown zurück |
| `SPUERNASE_CACHE_TTL` | Cache-Dauer in Sekunden (Standard 1800; Cache unter `~/.cache/spuernase`) |
| `SPUERNASE_CACHE_MAX_MB`, `SPUERNASE_CACHE_MAX_AGE` | Obergrenze des Caches (Standard 200 MB) und Höchstalter in Sekunden (7 Tage) |
| `SPUERNASE_LANG` | Standardsprache der Suche, z. B. `de` |
| `SPUERNASE_BROWSER`, `SPUERNASE_BROWSER_PATH` | lokaler Browser `auto` (Standard) oder `off`; Pfad zu Chrome/Chromium |
| `SPUERNASE_OCR`, `SPUERNASE_OCR_LANG`, `SPUERNASE_OCR_MAX_PAGES` | Texterkennung `auto`/`off`, Sprachen (`deu+eng`), Seitenlimit (30) |
| `SPUERNASE_PREPARE_TIMEOUT`, `SPUERNASE_PREPARE_TIMEOUT_PDF` | Sekunden für das Aufbereiten einer Seite (30) bzw. eines PDFs (300); `0` = ohne Grenze |
| `SPUERNASE_PREPARE_WORKERS` | so viele Seiten werden höchstens gleichzeitig aufbereitet (4, je Prozess von Spürnase) |
| `SPUERNASE_CRAWL_WORKERS` | parallele Abrufe beim Crawlen (4) |
| `SPUERNASE_WIKI_LANG`, `SPUERNASE_NEWS_LANG`, `SPUERNASE_SUB_LANGS` | Sprache für Wikipedia, News, Untertitel |

## GitHub: beliebt und im Kommen

`github-trending` liest die Trending-Seite von GitHub (es gibt dafür keine API) und liefert je Repo die
Sterne insgesamt und die Sterne im Zeitraum (`stars_period`). Ist die Seite nicht lesbar oder hat sich ihr
Aufbau geändert, antwortet stattdessen `github-rising` über die Such-API; `meta.fallback` nennt den Grund.
`github-top` und `github-rising` nutzen die Such-API, `GITHUB_TOKEN` hebt deren Grenzen an. Als Bibliothek:
`from spuernase import github_trends` mit `trending`, `top`, `rising`, `repo`. Im MCP-Server gibt es dafür kein
Werkzeug mehr (spart Kontext). Die Projektlandkarte nutzt die Bibliothek für ihren Eingang und `TRENDS.md`.

## MCP-Server

Fünf Werkzeuge: `search`, `read`, `research`, `site_search`, `explore` (`action`: `crawl`, `feeds`, `sitemap`).
Sie geben knappes Markdown zurück: Titel, URL, Datum, Quelle, Text und wie es weitergeht (`offset=…`). Fehler kommen
als kompaktes JSON mit `error.code` und `error.hint`. `read` liefert standardmäßig höchstens 8.000 Zeichen.
Ein Artikel mit 540 Zeichen Text kostet so rund 660 statt 1.440 Zeichen. Werkzeugbeschreibungen und Anweisungen
zusammen: rund 4.350 statt 6.335 Zeichen je Sitzung (etwa 1.100 statt 1.600 Tokens).

## Stand

Version 0.6.1. Die GitHub-Such-API ist echt getestet; die Trending-Seite nur gegen nachgebautes HTML, weil sie
aus der Arbeitsumgebung gesperrt war. Alle Tests laufen offline gegen eine nachgebaute Website; Browser (Chrome über Playwright) und
Texterkennung (Tesseract) sind dabei echt getestet, ebenso der getarnte Abruf (curl_cffi mit DNS-Pinning) und der
getarnte Browser (patchright) gegen eine nachgebaute Prüfseite. Gegen echtes Cloudflare ist das Turnstile-Klicken
nicht getestet. Ein Lauf gegen das echte Web steht noch aus: `spuernase messlauf` auf einem Rechner mit freiem
Internetzugang. Die Parser für DuckDuckGo, Mojeek und Exa sind nur gegen nachgebautes HTML geprüft; ändert sich
das Layout, meldet der Provider jetzt `UPSTREAM_BROKEN` mit dem Hinweis auf einen veralteten Parser.

## Tests

```bash
pytest -q        # 185 Tests, offline gegen einen lokalen Test-Server mit Beispiel-Website (ohne Browser oder Tesseract werden einige übersprungen)
```

## Grenzen

- Inhalte hinter Logins (Instagram, Facebook, LinkedIn-Profile, Xiaohongshu) liest Spürnase bewusst nicht.
  Dafür bräuchte es Session-Cookies, und genau diese Risiko-Klasse lässt das Tool absichtlich weg.
- Scraping-basierte Provider (DuckDuckGo, Mojeek) können Bot-Challenges liefern. Dann pausiert der Provider
  automatisch, und die übrigen Quellen liefern weiter. Für Dauerbetrieb SearXNG oder Brave konfigurieren.
- JavaScript-only-Seiten brauchen den lokalen Browser (Extra `browser`) oder den Jina-Fallback (Drittanbieter).
- Der Modus `stealth` hilft gegen Prüfungen, die auf Fingerabdruck und Automatisierung schauen. Gegen harte
  Prüfungen (DataDome, Kasada, Akamai mit Verhaltensanalyse) oder gesperrte Rechenzentrums-Adressen hilft er oft
  nicht; dann bleibt es bei `ACCESS_DENIED`. Cloudflare ändert seine Prüfung regelmäßig, der Teil braucht Pflege.
- Die Erkennung von Paywalls und Cookie-Wänden arbeitet mit Wortlauten; eine Seite mit ungewöhnlicher Formulierung
  kann durchrutschen. Neue Wortlaute gehören in `spuernase/extract.py` (`_PAYWALL_STRONG`, `_CONSENT`).
