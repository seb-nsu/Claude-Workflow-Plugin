# Daily-Plugin

Deutsche Fassung. Maßgeblich ist das englische [README.md](README.md).

Schlankes Plugin für Claude Code, das in jeder Sitzung mitlaufen kann. Es kostet fest etwa
250 Tokens je Sitzung (drei Skill-Beschreibungen und die Prüfrolle; `small-change` lädt
erst beim Aufruf) und spart dafür lange Verläufe, Herumprobieren und lange Befehlsausgaben.

Für Team-Läufe mit Rollen gibt es im selben Paket das [Workflow-Plugin](../../README.md). Es hängt
von Daily ab: Wer es im Projekt einschaltet, hat beide an. Beide lesen dieselbe
`.claude/workflow.json`; die gemeinsamen Hooks (rtk, Prüfbefehl vor dem Commit) laufen dann
trotzdem nur einmal je Befehl.

## Inhalt

| Teil | Art | Wann | Was es tut |
| --- | --- | --- | --- |
| `/daily:resume` | Skill | Start einer Sitzung | gleicht die letzte Übergabe mit dem Repository ab und nennt den nächsten Schritt |
| `/daily:handoff` | Skill | Ende einer Sitzung, vor `/clear` | schreibt eine einseitige Übergabe nach `docs/handoff/` |
| `/daily:small-change` | Skill, nur von Hand | kleine Korrektur bis etwa 50 Zeilen | Test zuerst, Prüfbefehl, optional frische Prüfung durch `daily:checker` |
| `daily:debugging` | Skill, auch automatisch | Fehler mit unklarer Ursache | erst eine Schleife, die den Fehler zeigt, dann Hypothesen einzeln prüfen, dann Fix mit Test |
| `daily:checker` | Rolle | aus `small-change` | liest Fall, Test, Diff und Aufrufer; ändert nichts |
| `claude-md.mjs` | Hook beim Start | jede Sitzung | meldet fehlende, falsch geschriebene (`Claude.md`) oder sehr lange CLAUDE.md (über 10.000 Zeichen); sonst still |
| `pre-commit.mjs` | Hook vor Bash und PowerShell | `git commit` | führt `pre_commit` aus und verhindert den Commit, wenn er rot ist |
| `check-rules.mjs` | Hook vor Edit, Write, Bash und PowerShell | Änderung an Prüfregeln | stoppt Änderungen an bestehenden Regeln von ESLint, Ruff und mypy; neu anlegen bleibt erlaubt |
| `bypassed-checks.mjs` | Hook vor Bash und PowerShell | `git commit` | meldet neue Stellen, die eine Prüfung umgehen (`noqa`, `ts-ignore`, übersprungene oder gelöschte Tests, gesenkte Abdeckungsgrenze); sperrt nichts, Claude nennt je Stelle einen Grund |
| `repeated-error.mjs` | Hook nach Bash und PowerShell | fehlgeschlagener Befehl | schlägt beim dritten gleichen Fehler einmal `daily:debugging` vor, ohne Modellaufruf |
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

Voraussetzungen: Node.js (für die Hooks) und Python 3 (für `resume`).

### Einrichtung prüfen

Im Projektordner, mit dem Pfad zu einem Klon dieses Repositorys:

```
python3 <Klon>/plugins/daily/scripts/check_setup.py
```

Zeigt, ob die Hooks verdrahtet sind, ob die Plugins dem Katalog entsprechen und ob die nötigen
Schlüssel da sind (nur ob, nie den Wert). Geändert wird nichts. Mit `--repair` bietet das Skript
Aktualisierungen an und fragt vor jeder einzeln.

### rtk (optional, empfohlen)

1. Installieren: `winget install rtk-ai.rtk` (Windows) oder `brew install rtk`.
2. **Nicht** `rtk init -g` ausführen. Das legt einen zweiten Hook an; die Befehle würden
   doppelt umgeschrieben. Wer es schon getan hat, entfernt den rtk-Eintrag unter `hooks`
   in `~/.claude/settings.json`.
3. Nach einer Woche `rtk gain` aufrufen: zeigt, wie viel tatsächlich gespart wurde.

Der Hook gilt nur für Bash, nicht für PowerShell: rtk schreibt Bash-Syntax um und richtet sich nach deinen Allow-Regeln für Bash.

Der Hook dieses Plugins braucht weder Bash noch `jq` und lässt den Prüfbefehl ungekürzt.
Erlaubt wird ein umgeschriebener Befehl nur, wenn deine eigenen Allow-Regeln ihn ohnehin
erlauben; sonst fragt Claude Code wie gewohnt.

### Globale Grundregeln

`templates/global-CLAUDE.de.md` nach `~/.claude/CLAUDE.md` kopieren und anpassen. Sie wird in
jeder Sitzung geladen und kostet etwa 300 Tokens.

In Codex und Cursor: Daily steht in beiden Katalogen des Pakets (`.agents/plugins/marketplace.json`,
`.cursor-plugin/marketplace.json`). Seine Skills und der Prüfbefehl vor dem Commit wirken dort; der Hook
läuft über `hooks/adapter.mjs`. Der Schutz der Prüfregeln gilt dort nur für eigene Dateien (`ruff.toml`),
nicht für Teile einer gemischten Datei (`pyproject.toml`). Nicht übernommen: rtk, der Hinweis auf wiederholte Fehler und in Cursor der Hinweis auf `CLAUDE.md`.
Einzelheiten im README des Pakets, „In anderen Agenten-Programmen“.

## Einstellungen

Alle in `.claude/workflow.json` des Projekts, alle optional (Vorlage: `templates/workflow.json`):

| Schlüssel | Bedeutung | Ohne Angabe |
| --- | --- | --- |
| `check_command` | Prüfbefehl des Projekts; `resume` und `small-change` führen ihn aus, rtk kürzt ihn nicht | Befehl aus der CLAUDE.md |
| `pre_commit` | läuft vor jedem `git commit`; rot verhindert den Commit; rtk kürzt ihn nicht | keine Prüfung |
| `pre_commit_seconds` | Zeitgrenze für `pre_commit` | 600 |
| `notes_dir` | Ordner für `handoff/` | `docs` |
| `rtk` | `false` schaltet den rtk-Hook im Projekt ab | an, wenn rtk installiert ist |
| `claude_md_hint` | `false` schaltet den Hinweis beim Start ab | an |
| `check_rules_guard` | `false` schaltet den Schutz der Prüfregeln ab; setzt nur der Mensch | an |
| `repeated_error_hint` | `false` schaltet den Hinweis beim dritten gleichen Fehler ab | an |
| `bypass_hint` | `false` schaltet die Meldung umgangener Prüfungen vor dem Commit ab | an |
| `required_keys` | Liste von Umgebungsvariablen, die das Projekt braucht, zum Beispiel `["MEINE_API_KEY"]`; nur Namen, nie Werte; liest `check_setup.py` | keine |
| `checker` | `always` oder `never`: ob `small-change` die frische Prüfung startet | fragen |

Die Vorlage setzt `checker` auf `always`; wer lieber gefragt wird, löscht die Zeile.

### Schutz der Prüfregeln

Gestoppt wird jede Änderung an vorhandenen `eslint.config.*`, `.eslintrc*`, `.eslintignore`,
`ruff.toml` und `mypy.ini`. In `pyproject.toml`, `setup.cfg` und `package.json` ist nur der Teil
für diese Werkzeuge gesperrt. Über die Shell erkennt der Hook die üblichen Wege (`>`, `tee`,
`sed -i`, `perl -i`, `cp`, `mv`, `rm`, `truncate`; in PowerShell `Set-Content`, `Out-File`, `Remove-Item` und ähnliche) auf die eigenen Dateien, nicht auf gemischte
Dateien und nicht auf ein Skript, das die Datei schreibt. Versucht Claude, den Schutz mit einem
Schreibwerkzeug abzuschalten, wird auch das gestoppt.

Mit dem Workflow-Plugin zusammen: Es sperrt `setup.cfg` für seine Rollen selbst, dort hält sich der Hook zurück.

### Meldung umgangener Prüfungen

Vor einem `git commit` durchsucht der Hook die Zeilen, die der Commit hinzufügt oder entfernt:

| Art | Erkannt |
| --- | --- |
| Prüfung stummgeschaltet | `noqa`, `type: ignore`, `pyright: ignore`, `eslint-disable`, `@ts-ignore`, `@ts-expect-error`, `@ts-nocheck`, `pragma: no cover`, `istanbul ignore`, `c8 ignore` |
| Test übersprungen | `skip`, `skipif`, `xfail`, `skipTest`, `it.skip`, `test.todo`, `xit`, `t.Skip`, `#[ignore]`, `@Disabled`; auch `.only`, das alle anderen überspringt |
| Test gelöscht | ein Test fehlt in der Datei, oder die ganze Testdatei ist weg |
| Abdeckungsgrenze gesenkt oder entfernt | `fail_under`, `--cov-fail-under`, Grenzen von Jest, Vitest, nyc und c8, `target` in `codecov.yml` |

Der Commit läuft durch. Claude bekommt Datei, Zeile und Art und muss je Stelle einen Grund nennen;
du siehst eine Zeile mit der Anzahl und der ersten Stelle. Nur neue Stellen zählen: Verschobene Zeilen,
eine geänderte Zeile mit gleicher Markierung, umbenannte Tests und Merges werden nicht gemeldet.

Gemessen unter Linux, je `git commit`: etwa 0,1 bis 0,2 Sekunden bei einer kleinen Änderung, 0,3 bis 0,6
Sekunden bei 50.000 geänderten Zeilen. Jeder andere Befehl kostet unter 0,05 Sekunden, fast alles davon der Start von Node.

Grenzen: Muster, kein Parser, also sind falsche Treffer und Lücken möglich. Der Hook läuft vor dem Befehl: Er
berücksichtigt `git add`, `git rm` und `git commit -a` im selben Befehl, aber nicht Dateien, die ein anderer
Teil desselben Befehls ändert (`rm`, ein Formatierer). Abgeschwächte Zusicherungen erkennt er nicht.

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
`tools/test_shared_parts.py` an der Wurzel prüft, dass `reconcile.py`, `rtk.mjs`,
`commit-check.mjs`, `once.mjs` und `adapter.mjs` in Daily und Workflow gleich sind.

Herkunft: `resume`, `handoff`, `small-change`, `reconcile.py` und `pre-commit.mjs`
stammen aus dem Workflow-Plugin und sind gekürzt. `debugging` folgt den Ideen von
diagnosing-bugs (Matt Pocock) und systematic-debugging (superpowers, Jesse Vincent), beide
MIT, eigener Text; Lizenzen unter `sources/`. Die Ideen zu `check-rules.mjs`, `repeated-error.mjs`, `bypassed-checks.mjs` und
`check_setup.py` stehen mit Commit und Lizenz in `sources/other-sources.md` des Pakets. Der rtk-Hook nutzt das Protokoll von
`rtk rewrite`, keinen Code aus rtk.
