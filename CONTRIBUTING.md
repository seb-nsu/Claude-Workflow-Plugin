# Mitmachen

Danke fürs Mitmachen. Das Paket ist auf Deutsch geschrieben; Issues und Pull Requests dürfen
auch auf Englisch sein (contributions in English are welcome).

## Fehler melden und Ideen vorschlagen

- **Fehler:** Issue mit der Vorlage „Fehler“. Wichtig sind die Version (`/plugin` zeigt sie),
  der Befehl oder Skill, was passiert ist und was du erwartet hast.
- **Idee:** Issue mit der Vorlage „Idee“. Sag, welches Problem sie löst und für wen.
- **Sicherheitslücke:** nicht als Issue, sondern über „Report a vulnerability“ im Reiter
  „Security“ des Repositorys.

## Änderungen beitragen

1. Fork, eigener Branch, kleine Änderungen mit einem Zweck.
2. Vor dem Pull Request prüfen (Python 3, Node.js, Git):

   ```
   python3 tools/team_uebersicht.py --pruefen
   python3 -m unittest discover -s tools -p "test_*.py"
   python3 -m unittest discover -s plugins/daily/tests -p "test_*.py"
   ```

3. Im Pull Request sagen, was sich ändert, warum, und wie du es geprüft hast.

## Regeln des Pakets

Die vollständigen Regeln stehen in [`CLAUDE.md`](CLAUDE.md). Die wichtigsten:

- **Kein Umfang geht verloren.** Text verschieben statt löschen. Wer eine Zeile eines Skills,
  einer Rolle oder des README umformuliert, trägt das Paar in `tools/umfang/ersetzt.json` ein;
  `python3 tools/umfang.py` prüft das.
- **Rollen nicht von Hand ändern.** Sie werden mit `tools/rollen_import.py` erzeugt,
  `skills/wer/TEAM.md` mit `tools/team_uebersicht.py`.
- **Gleiche Teile gleich halten.** `abgleich.py`, `rtk.mjs`, `commitpruefung.mjs` und
  `einmal.mjs` stehen in Daily und Workflow; eine Änderung gehört in beide. Die Skills
  `weiter`, `uebergabe`, `kleine-aenderung` und `fehlersuche` sind dagegen bewusst
  verschiedene Fassungen.
- **Hooks** nur mit der Standardbibliothek von Node. Bei eigenem Fehler lassen sie durch;
  die Schutzregeln für Rollen lehnen ab.
- **Fremde Ideen:** Herkunft und Lizenz unter `quellen/` festhalten, eigener Text.
- **Spürnase** unter `plugins/spuernase/quelle/` ist eine Kopie; Änderungen gehören ins
  Spürnase-Projekt und kommen mit `tools/spuernase_holen.py` herein.

## Versionen

Alle Plugins tragen dieselbe Version. Ein Release setzt sie mit
`python3 tools/version.py <x.y.z>`: Patch für Fehlerbehebungen, Minor für Neues, Major,
wenn sich das Format der Übergabe, `.claude/workflow.json` oder ein Befehl so ändert, dass
bestehende Projekte angepasst werden müssen.
