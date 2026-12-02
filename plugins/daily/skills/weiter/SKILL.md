---
name: weiter
description: Nimmt die Arbeit in einer frischen Sitzung wieder auf: gleicht die letzte Übergabe mit dem Repository ab und nennt den nächsten Schritt. Zu Beginn einer Sitzung oder bei "weiter", "wo waren wir", "mach da weiter".
---

# Weiter

Eine neue Sitzung weiß nichts von der letzten. Dieser Skill stellt den Anschluss her und
prüft dabei, ob die Übergabe noch stimmt.

**Ergebnis:** ein kurzer Bericht im Gespräch (Stand, Abweichungen, nächster Schritt) und,
wenn sich etwas geändert hat, eine berichtigte Übergabe. Am Code ändert dieser Skill
nichts.

## 1. Abgleich

Führe im Wurzelverzeichnis des Projekts aus:

```
python3 ${CLAUDE_PLUGIN_ROOT}/skills/weiter/scripts/abgleich.py
```

Das Skript liest die neueste Übergabe (`<notizordner>/uebergabe/AKTUELL.md`, ohne Angabe
`docs`) und vergleicht sie mit Branch, Commit und Arbeitsverzeichnis. Es ändert nichts.

- **Keine Übergabe gefunden:** Stelle den Stand selbst fest: letzte fünf Commits,
  offene Branches, nicht committete Änderungen. Biete an, mit `daily:uebergabe` eine
  erste Übergabe anzulegen.
- **Keine Abweichungen:** weiter mit Schritt 3.
- **Abweichungen:** Schritt 2.

## 2. Abweichungen klären

Die Übergabe ist eine Behauptung von gestern. Bei jedem Widerspruch gilt das Repository.

| Abweichung | Was tun |
| --- | --- |
| Commits seit der Übergabe | Commit-Nachrichten und geänderte Dateien lesen. Belege der Übergabe gelten für diese Dateien nicht mehr. |
| Anderer Branch | Fragen, auf welchem Branch gearbeitet werden soll. Nicht selbst wechseln, wenn nicht committete Änderungen vorliegen. |
| Nicht committete Änderungen | Dem Menschen zeigen. Committen oder verwerfen entscheidet er. |
| Genannte Pfade fehlen | Nachsehen, ob umbenannt oder gelöscht, und festhalten. |
| Commit unbekannt | Nichts annehmen. Fragen, ob dies der richtige Klon ist. |

Kam seit der Übergabe etwas dazu, führe den Prüfbefehl des Projekts aus (`pruefbefehl` in
`.claude/workflow.json`, sonst der Befehl aus der CLAUDE.md). Sein Ergebnis gilt für den
jetzigen Stand.

Entscheidungen des Menschen aus der letzten Sitzung bleiben gültig, auch wenn sich Dateien
geändert haben. Zurücknehmen kann nur er sie.

## 3. Bericht und nächster Schritt

Nenne knapp: Stand (Branch, Commit), Abweichungen und wie sie geklärt sind, was offen ist,
den nächsten Schritt aus der Übergabe.

Beginne nicht von selbst mit dem nächsten Schritt; lass ihn bestätigen. Gab es
Abweichungen, schreibe mit `daily:uebergabe` eine berichtigte Übergabe, bevor die Arbeit
weitergeht. Die alte bleibt liegen.
