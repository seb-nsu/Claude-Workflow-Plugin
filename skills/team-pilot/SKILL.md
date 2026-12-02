---
name: team-pilot
description: Bereitet einen Test mit echten Nutzern oder Spielern vor und wertet ihn aus. Vorher findet ein simulierter Durchgang je Persona die offensichtlichen Hürden, danach werden die echten Rückmeldungen zu Befunden mit IDs gebündelt und Stories zugeordnet. Verwenden nach dem ersten Release, vor und nach einem Nutzertest, Pilot oder Spieltest.
disable-model-invocation: true
---

# Team Pilot

Lade zuerst den Skill `workflow:bauplan`. Er gilt vollständig.

**Zuerst die Eingangsprüfung** aus dem Bauplan mit `--phase pilot`.

Diese Phase gibt es, weil „gebaut“ nicht „abgenommen“ ist: Grüne Tests zeigen, dass der
Code tut, was die Kriterien sagen. Ob Menschen damit zurechtkommen oder Spaß haben, zeigt
nur ein Test mit Menschen. Das Team ersetzt diesen Test nicht. Es sorgt dafür, dass er
sich lohnt und dass seine Ergebnisse nicht verloren gehen.

**Regel des Bauplans:** Nach dem ersten Release wird kein zweites gebaut, bevor der Pilot
ausgewertet ist.

**Ergebnis:** `docs/pilot/<JJJJ-MM-TT>/` mit Leitfaden, Vorab-Durchgang und, nach dem
Test, dem Auswertungsbericht. **Schreibrecht:** nur Notizen und Belege.

## Teil A: Vor dem Test

### A1. Rahmen

- **Personas und Aufgaben** aus dem Projekt (Konzept, Nutzertest-Leitfaden, Spieltest-
  Plan). Gibt es keine, schreibe mit dem Menschen zwei bis drei Personas mit je drei
  Aufgaben; erfinde sie nicht allein.
- **Stand:** der Commit, den die Testpersonen sehen werden, lauffähig gestartet.
- **Was der Test klären soll:** die Annahmen aus Erkundung und Konzept (A-IDs), dazu
  Werte, die nur Nutzer klären (Schwellen, Fristen, Balancing).

### A2. Vorab-Durchgang

| Rolle | Aufgabe |
| --- | --- |
| `persona-walkthrough` | je Persona die Aufgaben in der laufenden Anwendung durchgehen, eine Notizdatei je Persona |
| `evidence-collector` | Aufnahme zu jeder gemeldeten Hürde |
| `ux-researcher` | Leitfaden prüfen: Sind die Aufgaben neutral formuliert, messbar, in der Zeit machbar? |
| `accessibility-auditor` | nur bei Zielgruppen mit Einschränkungen oder Pflicht zur Barrierefreiheit |
| `mobile-release-engineer` (Modul `app`) | nur wenn der Pilot über einen App-Store oder TestFlight läuft |
| `reality-checker` | prüft die Liste der Hürden |

Bei Spielen spielt `persona-walkthrough` als Spieler-Persona („spielt zum ersten Mal,
kennt das Genre nicht“) den Anfang; `game-designer` ersetzt den `ux-researcher`.

Ergebnis ist `vorab.md`: Hürden, die vor dem Test behoben werden sollten (jede mit
Aufnahme), und Hürden, die bewusst für den Test stehen bleiben. Alle heißen **Hypothese**.
Sie zählen nicht für ein Gate und nicht als Testergebnis.

### A3. Leitfaden

Schreibe oder ergänze den Leitfaden für den Menschen, der den Test leitet: Aufgaben je
Persona, was beobachtet und notiert wird, wann geholfen werden darf, ein Protokollblatt
je Person mit festen Feldern (Aufgabe, geschafft ja/nein, Zeit, Zitat, Beobachtung).
Das feste Format ist die Voraussetzung für Teil B.

## Teil B: Nach dem Test

### B1. Material

Die ausgefüllten Protokolle liegen im Repository (ohne Klarnamen: „Person 1“). Fehlen
sie, endet der Lauf hier mit der Bitte darum. Es wird nichts aus dem Gedächtnis oder aus
dem Vorab-Durchgang rekonstruiert.

### B2. Auswertung

| Rolle | Aufgabe |
| --- | --- |
| `feedback-synthesizer` | Rückmeldungen zu Befunden bündeln, jeder mit ID (`F-01`), Zahl der Personen und Zitat |
| `statistician` | nur bei Messwerten: Was lässt sich bei dieser Personenzahl sagen, was nicht? |
| `product-manager` oder `game-designer` | Befunde Stories, Regeln oder Annahmen zuordnen |
| `reality-checker` | prüft den Bericht gegen die Protokolle |

### B3. Bericht

```markdown
# Pilot <Datum>: <n> Personen, Stand <sha>

## Ergebnis je Aufgabe
| Persona | Aufgabe | geschafft | Zeit (Median) | Beobachtung |

## Befunde
| ID | Befund | Personen | Beleg (Protokoll, Zitat) | betrifft (Story, Regel, Annahme) | Vorschlag |

## Annahmen
| A-ID | bestätigt / widerlegt / offen | Beleg |

## Vorab-Hypothesen
| Hypothese | eingetreten? |

## Folgen für das nächste Release
```

- Jeder Befund nennt, wie viele von wie vielen Personen ihn zeigten. Bei zwei bis fünf
  Personen gibt es keine Prozentwerte.
- Die Tabelle „Vorab-Hypothesen“ zeigt, wie gut der simulierte Durchgang war. Treffen
  seine Hypothesen über mehrere Piloten nicht ein, wird die Rolle gestrichen.
- Hat das Projekt eigene Messgrößen für den Test (zum Beispiel Aufgabenerfolg und SUS je
  Persona als Gate), trägt der Mensch die Werte dort ein. Das Team rechnet sie nicht aus
  simulierten Durchgängen.

### B4. Übergabe

An `workflow:team-backlog`: Befunde mit F-IDs. Stories, die aus einem Befund entstehen,
nennen die F-ID; so zeigt die Rückverfolgung, welche Rückmeldung zu welcher Änderung
geführt hat. Bei Spielen gehen Befunde zu Werten an `workflow:spiel-balancing`.

<!-- rueckmeldung:anfang (erzeugt von tools/rueckmeldung.py, nicht von Hand ändern) -->
## Rückmeldung zum Skill

Weicht `team-pilot` von dem ab, was hier steht: lies `${CLAUDE_PLUGIN_ROOT}/pruefung/rueckmeldung.md`
und halte es so fest. Nach außen nur mit Zustimmung des Menschen.
<!-- rueckmeldung:ende -->
