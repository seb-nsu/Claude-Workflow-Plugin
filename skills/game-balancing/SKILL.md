---
name: spiel-balancing
description: Begründet und prüft die Zahlenwerte eines Spiels. Jeder Wert bekommt eine Herleitung, Simulationsläufe zeigen, ob Wirtschaft und Fortschritt stabil sind, und was nur ein Spieltest klären kann, wird als Annahme ausgewiesen. Verwenden bei Wirtschaftssimulationen, Fortschrittssystemen, nach einem Spieltest oder wenn Werte geändert werden sollen.
---

# Spiel-Balancing

Lade zuerst den Skill `workflow:bauplan`. Er gilt vollständig.

**Zuerst die Eingangsprüfung** aus dem Bauplan mit `--phase balancing`.

**Ergebnis:** `docs/balancing/<JJJJ-MM-TT>/bericht.md` mit Vorschlägen für Werte, jeder
mit Herleitung und Simulationsbeleg. **Schreibrecht:** nur Notizen und Belege. Die Werte
selbst ändert danach `/workflow:team-entwicklung`, an dem Ort, den das Projekt dafür hat
(Datenblatt, Konfiguration), nie im Code.

Simulationen zeigen, ob eine Wirtschaft kippt. Ob das Spiel Spaß macht, zeigen sie nicht.
Dieser Skill hält beides auseinander.

## 1. Rahmen

- **Werte und ihr Ort:** Datenblatt, Konfigurationsdateien, Tabellen.
- **Zielkurven:** Was soll wann erreichbar sein (erstes Erfolgserlebnis, Mitte, Endspiel)?
  Fehlen sie, kläre sie mit dem Menschen, bevor Rollen starten.
- **Simulationswerkzeuge des Projekts** (Bots, Probeläufe, Tabellenrechner) mit Aufruf.
  Gibt es keine, ist ihr Fehlen der erste Befund; schlage ein kleines Skript vor.
- **Befunde aus dem letzten Spieltest** (F-IDs), falls vorhanden.

## 2. Gemeinsame Belege

Führe die Simulationen einmal für den geprüften Stand aus und lege die Ergebnisse unter
`belege/gemeinsam/` ab: Verlauf von Geld und Fortschritt je Spielertyp, Zeitpunkte der
Meilensteine, Anteil gescheiterter Läufe. Feste Seeds, damit der Lauf wiederholbar ist.

## 3. Rollen

| Rolle | Aufgabe |
| --- | --- |
| `economy-designer` | je Währung Quellen und Senken, Verhältnis im Zeitverlauf, Werte ohne Begründung, Spielertypen |
| `statistician` | Reichen die Läufe für die Aussage? Streuung, Ausreißer, Effektgröße statt Einzelwert |
| `game-designer` | Passen die Verläufe zu den Zielkurven und zur Kernschleife? Dominante Strategien? |
| `reality-checker` | prüft den Bericht gegen die Simulationsdaten |

**Beleg in dieser Phase:** Simulationsergebnis als abgelegte Datei mit Seed und Befehl,
Formel mit Fundstelle in der Spezifikation (Regel-ID), Protokoll eines Spieltests.

## 4. Bericht

```markdown
## Zustand
| Kennzahl | Ziel | Ist (Median, Spanne über n Läufe) | Beleg |

## Vorschläge
| Wert (Ort) | alt | neu | Herleitung (Regel-ID, Zielkurve) | Simulationsbeleg vorher/nachher |

## Nur im Spieltest klärbar
| A-ID | Annahme | wie der Spieltest sie prüft |

## Nicht geprüft
```

- Kein Vorschlag ohne Vorher-Nachher-Lauf.
- Eine Änderung je Lauf, sonst ist die Wirkung nicht zuzuordnen.
- Alles, was Spielgefühl betrifft (zu schwer, zu langsam, langweilig), geht als Annahme
  an `/workflow:team-pilot` und wird hier nicht entschieden.

## 5. Übergabe

An `/workflow:team-entwicklung`: die bestätigten Vorschläge als Arbeitspaket. Golden-Tests
und Simulationsgrenzen, die sich dadurch ändern, nennt der Bericht ausdrücklich, damit
niemand Erwartungswerte still anpasst.

<!-- rueckmeldung:anfang (erzeugt von tools/rueckmeldung.py, nicht von Hand ändern) -->
## Rückmeldung zum Skill

Weicht `spiel-balancing` von dem ab, was hier steht: lies `${CLAUDE_PLUGIN_ROOT}/pruefung/rueckmeldung.md`
und halte es so fest. Nach außen nur mit Zustimmung des Menschen.
<!-- rueckmeldung:ende -->
