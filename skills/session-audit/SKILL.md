---
name: sitzung-auswerten
description: Wertet den Verlauf einer Claude-Code-Sitzung aus, wenn ein Skill nicht oder falsch ausgelöst hat, eine Rolle fehlte, ein Hook ablehnte oder ein Lauf anders verlief als beschrieben. Liefert eine Zeitleiste mit Zeilenbelegen, ordnet die Abweichung einer Ursache zu und hält sie als Rückmeldung fest. Verwenden nach einem misslungenen oder überraschenden Lauf, besonders bei Probeläufen. Nicht für Fehler im Code des Projekts: dafür fehlersuche.
---

# Sitzung auswerten

Wenn ein Lauf schiefgeht, raten wir sonst die Ursache. Dieser Skill liest stattdessen den
Verlauf der Sitzung und belegt mit Zeilen, was geschah: welcher Skill in der Liste stand
und aufgerufen wurde, welche Rollen liefen, welcher Hook ablehnte, welches Werkzeug
scheiterte. Er ändert nichts am Projekt und nichts am Plugin.

**Ergebnis:** `docs/sitzungen/<JJJJ-MM-TT>-<kurz-id>/auswertung.md` mit Zeitleiste,
Abweichung, Ursache und Vorschlag, dazu eine Rückmeldung nach
`${CLAUDE_PLUGIN_ROOT}/pruefung/rueckmeldung.md`.

## 1. Verlauf finden

- Der Mensch nennt die Sitzung (Zeitpunkt, erster Auftrag oder Kennung). Ohne Angabe:
  `python3 ${CLAUDE_PLUGIN_ROOT}/skills/sitzung-auswerten/scripts/sitzung_auswerten.py --liste <Projektordner>`
  zeigt die letzten zehn Sitzungen; frag, welche gemeint ist. Die laufende Sitzung ist
  meist nicht die gesuchte.
- Lies den Verlauf nie vollständig in den Kontext. Er enthält Dateiinhalte, Ausgaben und
  oft Persönliches.

## 2. Zeitleiste erzeugen

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/skills/sitzung-auswerten/scripts/sitzung_auswerten.py <verlauf.jsonl> \
  --skill <betroffener Skill> --ziel docs/sitzungen/<Datum>-<kurz-id>/zeitleiste.md
```

Das Skript nennt je Eintrag die Zeile der Verlaufsdatei, Aufträge gekürzt, Skills,
Slash-Befehle, Rollen mit Modell, Hooks mit Ergebnis, Fehler und Ablehnungen und die Zahl
der Werkzeugaufrufe. Für eine Stelle, die mehr Kontext braucht, lies gezielt diese eine
Zeile (`sed -n '<n>p'`), nicht die Umgebung.

## 3. Erwartung danebenlegen

Die Erwartung kommt aus dem Plugin, nicht aus der Erinnerung:

- die Beschreibung des Skills im Kopf seiner `SKILL.md` (wann er auslösen soll und wann
  nicht) und, für Skills nur für den Menschen, `disable-model-invocation`,
- die Punkte des Skills in `${CLAUDE_PLUGIN_ROOT}/pruefung/probelauf.md` (G1 bis G9, N1 bis
  N6 und die eigenen),
- `.claude/workflow.json` des Projekts (Workflow, Module, abgeschaltete Phasen) und der
  Plan der Phase, falls er im Verlauf steht.

## 4. Ursache zuordnen

Je Abweichung genau eine Ursache, mit Zeile als Beleg:

| Ursache | Erkennbar an |
| --- | --- |
| nicht in der Liste | Skill fehlt in der Skill-Liste: Plugin aus, Teil-Plugin nicht installiert, Skill nur für den Menschen |
| Beschreibung trifft nicht | Skill stand in der Liste, der Auftrag passte, kein Aufruf; oder ein anderer Skill wurde gewählt |
| falscher Skill | Aufruf eines verwechselbaren Skills (siehe „Nicht für …“ in den Beschreibungen) |
| Anweisung nicht befolgt | Skill aufgerufen, ein Schritt fehlt oder lief anders (Punkt aus `probelauf.md` nennen) |
| Hook | Ablehnung oder Fehler eines Hooks; zu Recht (Regel griff) oder zu Unrecht |
| Werkzeug oder Umgebung | Fehler eines Werkzeugs, fehlende Freigabe, fehlendes Programm |
| Auftrag unklar | der Auftrag des Menschen ließ mehrere Lesarten zu |

Bleibt die Ursache offen, steht sie als „nicht feststellbar“ da, mit dem, was fehlt.
Keine Vermutung als Ursache.

## 5. Festhalten

- `auswertung.md`: Sitzung, Stand des Plugins (Version oder Commit), Programmversion,
  Modell, Abweichung, Ursache mit Zeile, Vorschlag (Beschreibung schärfen, Schritt im
  Skill klarer, Hook anpassen, Probelauf-Punkt ergänzen).
- Rückmeldung nach `pruefung/rueckmeldung.md`: als Zeile im Protokoll von `probelauf.md`
  oder als Eintrag im Backlog des Plugins. Eine Abweichung, die sich prüfen lässt, wird
  zusätzlich ein bereinigtes Beispiel für die Auslöse-Probe (`pruefung/ausloesen.json`).
- Die Zeitleiste ist bereinigt, so gut ein Muster das kann. Lies sie, bevor etwas davon
  nach außen geht; ein Issue nur mit Zustimmung des Menschen.

<!-- rueckmeldung:anfang (erzeugt von tools/rueckmeldung.py, nicht von Hand ändern) -->
## Rückmeldung zum Skill

Weicht `sitzung-auswerten` von dem ab, was hier steht: lies `${CLAUDE_PLUGIN_ROOT}/pruefung/rueckmeldung.md`
und halte es so fest. Nach außen nur mit Zustimmung des Menschen.
<!-- rueckmeldung:ende -->
