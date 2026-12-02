---
name: weiter
description: Nimmt die Arbeit an einem Projekt in einer frischen Sitzung wieder auf. Gleicht die letzte Übergabe mit dem echten Stand des Repositorys ab, berichtigt Veraltetes und nennt den nächsten Schritt. Verwenden zu Beginn einer Sitzung, nach einer Pause oder wenn der Mensch "weiter", "wo waren wir" oder "mach da weiter" sagt. Nicht für die Frage, welche Rolle oder welches Team zu einer Aufgabe passt: dafür wer.
---

# Weiter

Eine neue Sitzung weiß nichts von der letzten. Dieser Skill stellt den Anschluss her und
prüft dabei, ob die Übergabe noch stimmt. Er braucht kein Team.

**Ergebnis:** ein kurzer Bericht im Gespräch (Stand, Abweichungen, nächster Schritt) und,
wenn sich etwas geändert hat, eine berichtigte Übergabe. Am Code ändert dieser Skill
nichts.

## 1. Abgleich

Führe im Wurzelverzeichnis des Projekts aus:

```
python3 <dieser Skill-Ordner>/scripts/abgleich.py
```

Das Skript liest die neueste Übergabe und vergleicht sie mit Branch, Commit und
Arbeitsverzeichnis. Es ändert nichts.

- **Keine Übergabe gefunden:** Sag das und stelle den Stand selbst fest: letzte Commits,
  offene Branches, Backlog-Status, jüngste Notizordner. Biete an, mit
  `workflow:uebergabe` eine erste Übergabe anzulegen.
- **Keine Abweichungen:** weiter mit Schritt 3.
- **Abweichungen:** Schritt 2.

## 2. Abweichungen klären

Die Übergabe ist eine Behauptung von gestern. Bei jedem Widerspruch gilt das Repository.

| Abweichung | Was tun |
| --- | --- |
| Commits seit der Übergabe | Commit-Nachrichten und geänderte Dateien lesen. Belege der Übergabe gelten für diese Dateien nicht mehr. |
| Anderer Branch | Fragen, auf welchem Branch gearbeitet werden soll. Nicht selbst wechseln, wenn nicht committete Änderungen vorliegen. |
| Nicht committete Änderungen | Dem Menschen zeigen. Sie gehören entweder committet oder ausdrücklich verworfen; beides entscheidet er. |
| Genannte Pfade fehlen | Nachsehen, ob umbenannt oder gelöscht. In der berichtigten Übergabe festhalten. |
| Commit unbekannt | Nichts annehmen. Fragen, ob dies der richtige Klon ist. |
| Belege bei ungesichertem Stand | Die Belege zählen nicht für `fertig`. Auf einem sauberen Stand neu erheben. |

Hinweise des Skripts (kein Widerspruch, aber zu klären): eine Übergabe ohne Zeile
„Arbeitsverzeichnis“ (ihre Belege gelten als „nicht geprüft“), Zeilen unter „Abschluss“
ohne eines der fünf festen Wörter und Blockiertes ohne „Grund, braucht: …“.

Führe danach den Prüfbefehl des Projekts aus (`pruefbefehl` in `.claude/workflow.json`),
wenn seit der Übergabe etwas dazugekommen ist. Sein Ergebnis gilt für den jetzigen Stand.

Was der Mensch in der letzten Sitzung entschieden hat, bleibt gültig, auch wenn sich
Dateien geändert haben. Entscheidungen werden nur von ihm zurückgenommen.

## 3. Bericht und nächster Schritt

Nenne dem Menschen knapp:

- den Stand (Branch, Commit, Zustand laut Übergabe),
- die Abweichungen und wie sie geklärt sind,
- was offen ist und wer zuständig ist,
- den nächsten Schritt aus der Übergabe, mit dem Skill, der ihn ausführt.

Beginne nicht von selbst mit dem nächsten Schritt. Setup und Abgleich sind keine Freigabe
für Umsetzung, Push oder Veröffentlichung. Lass den Schritt bestätigen.

Gab es Abweichungen, schreibe mit `workflow:uebergabe` eine berichtigte Übergabe für den
jetzigen Stand, bevor die Arbeit weitergeht. Die alte bleibt unverändert liegen.

<!-- rueckmeldung:anfang (erzeugt von tools/rueckmeldung.py, nicht von Hand ändern) -->
## Rückmeldung zum Skill

Weicht `weiter` von dem ab, was hier steht: lies `${CLAUDE_PLUGIN_ROOT}/pruefung/rueckmeldung.md`
und halte es so fest. Nach außen nur mit Zustimmung des Menschen.
<!-- rueckmeldung:ende -->
