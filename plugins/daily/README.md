# Daily-Plugin

Schlankes Plugin für Claude Code, das in jeder Sitzung mitlaufen kann. Es kostet fest etwa
250 Tokens je Sitzung (drei Skill-Beschreibungen und die Prüfrolle; `kleine-aenderung` lädt
erst beim Aufruf) und spart dafür lange Verläufe, Herumprobieren und lange Befehlsausgaben.

Für Team-Läufe mit Rollen gibt es im selben Paket das [Workflow-Plugin](../../README.md). Es hängt
von Daily ab: Wer es im Projekt einschaltet, hat beide an. Beide lesen dieselbe
`.claude/workflow.json`; die gemeinsamen Hooks (rtk, Prüfbefehl vor dem Commit) laufen dann
trotzdem nur einmal je Befehl.

## Inhalt

| Teil | Art | Wann | Was es tut |
| --- | --- | --- | --- |
| `/daily:weiter` | Skill | Start einer Sitzung | gleicht die letzte Übergabe mit dem Repository ab und nennt den nächsten Schritt |
| `/daily:uebergabe` | Skill | Ende einer Sitzung, vor `/clear` | schreibt eine einseitige Übergabe nach `docs/uebergabe/` |
| `/daily:kleine-aenderung` | Skill, nur von Hand | kleine Korrektur bis etwa 50 Zeilen | Test zuerst, Prüfbefehl, optional frische Prüfung durch `daily:pruefer` |
| `daily:fehlersuche` | Skill, auch automatisch | Fehler mit unklarer Ursache | erst eine Schleife, die den Fehler zeigt, dann Hypothesen einzeln prüfen, dann Fix mit Test |
| `daily:pruefer` | Rolle | aus `kleine-aenderung` | liest Fall, Test, Diff und Aufrufer; ändert nichts |
| `claude-md.mjs` | Hook beim Start | jede Sitzung | meldet fehlende, falsch geschriebene (`Claude.md`) oder sehr lange CLAUDE.md (über 10.000 Zeichen); sonst still |
| `vor-commit.mjs` | Hook vor Bash | `git commit` | führt `vor_commit` aus und verhindert den Commit, wenn er rot ist |
| `rtk.mjs` | Hook vor Bash | jeder Befehl | schreibt Befehle über [rtk](https://github.com/rtk-ai/rtk) um; ohne rtk geschieht nichts |

## Installation

```
/plugin marketplace add seb-nsu/Claude-Workflow-Plugin
/plugin install daily@seb-nsu
```

Daily ist danach in jeder Sitzung an.

Nur für ein Projekt statt global: in `.claude/settings.json` des Projekts

```json
{ "enabledPlugins": { "daily@seb-nsu": true } }
```

Voraussetzungen: Node.js (für die Hooks) und Python 3 (für `weiter`).

### rtk (optional, empfohlen)

1. Installieren: `winget install rtk-ai.rtk` (Windows) oder `brew install rtk`.
2. **Nicht** `rtk init -g` ausführen. Das legt einen zweiten Hook an; die Befehle würden
   doppelt umgeschrieben. Wer es schon getan hat, entfernt den rtk-Eintrag unter `hooks`
   in `~/.claude/settings.json`.
3. Nach einer Woche `rtk gain` aufrufen: zeigt, wie viel tatsächlich gespart wurde.

Der Hook dieses Plugins braucht weder Bash noch `jq` und lässt den Prüfbefehl ungekürzt.
Erlaubt wird ein umgeschriebener Befehl nur, wenn deine eigenen Allow-Regeln ihn ohnehin
erlauben; sonst fragt Claude Code wie gewohnt.

### Globale Grundregeln

`vorlagen/globale-CLAUDE.md` nach `~/.claude/CLAUDE.md` kopieren und anpassen. Sie wird in
jeder Sitzung geladen und kostet etwa 250 Tokens.

## Einstellungen

Alle in `.claude/workflow.json` des Projekts, alle optional (Vorlage: `vorlagen/workflow.json`):

| Schlüssel | Bedeutung | Ohne Angabe |
| --- | --- | --- |
| `pruefbefehl` | Prüfbefehl des Projekts; `weiter` und `kleine-aenderung` führen ihn aus, rtk kürzt ihn nicht | Befehl aus der CLAUDE.md |
| `vor_commit` | läuft vor jedem `git commit`; rot verhindert den Commit; rtk kürzt ihn nicht | keine Prüfung |
| `vor_commit_sekunden` | Zeitgrenze für `vor_commit` | 600 |
| `notizordner` | Ordner für `uebergabe/` | `docs` |
| `rtk` | `false` schaltet den rtk-Hook im Projekt ab | an, wenn rtk installiert ist |
| `claude_md_hinweis` | `false` schaltet den Hinweis beim Start ab | an |
| `pruefer` | `immer` oder `nie`: ob `kleine-aenderung` die frische Prüfung startet | fragen |

Die Vorlage setzt `pruefer` auf `immer`; wer lieber gefragt wird, löscht die Zeile.

### Knappe Prüfausgabe

Der Prüfbefehl läuft ungekürzt durch rtk, damit kein Fehler verloren geht. Seine ganze Ausgabe
landet also im Kontext, bei jedem Lauf. Wähle deshalb eine knappe Form, die Fehler vollständig
zeigt und bestandene Tests nur zählt, zum Beispiel:

| Werkzeug | knapp | statt |
| --- | --- | --- |
| pytest | `python3 -m pytest -q` | `pytest -v` |
| unittest | `python3 -m unittest` | mit `-v` |
| npm | `npm test --silent` | `npm test` |

Je nach Werkzeug fehlen dann Warnungen aus bestandenen Tests; Fehler und Zusammenfassung bleiben vollständig.

## Entwicklung

```
python3 -m unittest discover -s tests -p "test_*.py"
```

Im Paket aus dem Wurzelordner: `python3 -m unittest discover -s plugins/daily/tests -p "test_*.py"`.
`tools/test_gleiche_teile.py` an der Wurzel prüft, dass `abgleich.py`, `rtk.mjs`,
`commitpruefung.mjs` und `einmal.mjs` in Daily und Workflow gleich sind.

Herkunft: `weiter`, `uebergabe`, `kleine-aenderung`, `abgleich.py` und `vor-commit.mjs`
stammen aus dem Workflow-Plugin und sind gekürzt. `fehlersuche` folgt den Ideen von
diagnosing-bugs (Matt Pocock) und systematic-debugging (superpowers, Jesse Vincent), beide
MIT, eigener Text; Lizenzen unter `quellen/`. Der rtk-Hook nutzt das Protokoll von
`rtk rewrite`, keinen Code aus rtk.
