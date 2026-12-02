---
name: spiel-design
description: Macht aus einer Spielidee ein Design-Dokument und eine Spezifikation mit Regel-IDs. Rollen für Spielmechanik, Erzählung, Räume, Wirtschaft und historische Stimmigkeit arbeiten zu, die Teamleitung schreibt die Dokumente. Verwenden bei einem neuen Spiel, einer neuen Welt, einem neuen System oder einer größeren Design-Änderung. Nicht für Anwendungen ohne Spiel: dafür team-konzept.
---

# Spiel-Design

Lade zuerst den Skill `workflow:bauplan`. Er gilt vollständig.

**Zuerst die Eingangsprüfung** aus dem Bauplan mit `--phase design`.

**Ergebnis:** Design-Dokument (das Warum) und Spezifikation (das Was, als Regeln mit IDs)
an den Orten des Projekts, dazu offene Fragen. **Schreibrecht:** Rollen schreiben nur
Notizen nach `docs/design/<JJJJ-MM-TT>/notizen/`, die Dokumente schreibt die Teamleitung.

## 1. Rahmen

Kläre mit dem Menschen, soweit es nicht im Repository steht:

- Genre, Plattform, Engine, Zielgruppe, Spieldauer. Gibt es für das Genre einen Baustein
  in `genres.md` in diesem Skill-Ordner, nutze ihn als Fragenliste: Er nennt die
  Entscheidungen, die das Spiel prägen, mit der üblichen Antwort. „Wie üblich“ ist eine
  gültige Antwort; jede Abweichung kommt mit Grund ins Design-Dokument.
- Die Engine mit genauer Version. Was sich in dieser Version gegenüber älteren geändert
  hat (entfallene und umbenannte Schnittstellen), gehört in eine Datei des Projekts, die
  unter `anleitungen` in `.claude/workflow.json` für die Phasen `design` und `entwicklung`
  eingetragen ist. Das Wissen der Rollen über eine Engine ist oft älter als die Engine.
- Die Kernschleife in einem Satz: Was tut der Spieler immer wieder, und warum macht es Spaß?
- Was das Spiel ausdrücklich nicht hat.
- Vorbilder und was von ihnen übernommen oder vermieden wird.
- Grenzen: echte Namen und Marken, Altersfreigabe, Parodie-Regeln, KI-Offenlegung.

### Erst spielen, dann schreiben (wahlweise)

Hängt alles an der Frage, ob die Kernschleife Spaß macht, lohnt sich vor dem
Design-Dokument ein Wegwerf-Prototyp: eine Seite Beschreibung (Kernschleife, erste Minute,
was fehlt), dann die kleinste spielbare Fassung, die genau diese Schleife zeigt. Er
entsteht in einem eigenen Ordner außerhalb des Quellbaums und wird nicht weitergebaut.
Seine Übergabe nennt je Punkt der Beschreibung `gebaut`, `fehlt` oder `kaputt` und endet
mit dem Satz „Noch von keinem Menschen gespielt“, bis der Mensch gespielt hat. Was er
dabei feststellt, sind die ersten Befunde (`F-`) und die ersten bestätigten oder
widerlegten Annahmen (`A-`) für das Design.

## 2. Rollen

| Rolle | Sicht | Wann |
| --- | --- | --- |
| `game-designer` | Kernschleife, Systeme, Regeln, Fairness, Hinweise | immer |
| `narrative-designer` | Dialoge, Ton der Figuren, Humor | bei Geschichte |
| `narratologist` | Aufbau, Figurenbögen, Spannung | bei Geschichte |
| `level-designer` | Räume, Laufwege, Pacing | bei Räumen oder Leveln |
| `economy-designer` | Währungen, Quellen und Senken, Fortschritt | bei Wirtschaft oder Fortschrittssystem |
| `historian` | Epochen, Schauplätze, Anspielungen | bei echten Epochen |
| `software-architect` | Machbarkeit in der Engine, Datenformat, Trennung von Logik und Darstellung | immer |
| `master-plan-architect` | prüft das Design gegen den Bestand, nennt Schwachstellen | bei Änderungen an einem bestehenden Spiel |
| `reality-checker` | prüft die fertigen Dokumente | immer, zuletzt |

**Beleg in dieser Phase:** Stelle im bestehenden Design oder Code, Vergleich mit einem
benannten Vorbild, Quelle bei historischen Aussagen. Was sich nur im Spieltest klärt,
heißt **Annahme** (`A-01`) und kommt auf die Liste für `/workflow:team-pilot`.

## 3. Dokumente

- **Design-Dokument:** Kernschleife, Systeme und ihr Zusammenspiel, Spielerfahrung je
  Abschnitt, Begründungen, bewusst Weggelassenes.
- **Spezifikation:** Regeln einzeln, jede mit stabiler ID nach dem Muster des Projekts
  (zum Beispiel `LIZ-R12`, `R1-03`). Eine Regel ist eine Aussage, die ein Test prüfen
  kann. Formeln stehen vollständig da; Zahlenwerte verweisen auf das Datenblatt und
  werden in `workflow:spiel-balancing` begründet.
- **Rätsel und Abhängigkeiten** (Adventure): Abhängigkeitsdiagramm je Abschnitt; jedes
  Rätsel nennt Lösung, Hinweise in Stufen und was passiert, wenn der Spieler feststeckt.
- **Offene Fragen:** jede mit kleinster plausibler Annahme.

Trage das ID-Muster der Regeln in `.claude/workflow.json` unter `id_muster` ein. Damit
verfolgt `workflow:graph` jede Regel bis in Code und Tests.

## 4. Reality-Check und Übergabe

`workflow:reality-checker` prüft: Regeln ohne ID, Regeln, die kein Test prüfen kann,
Widersprüche zwischen Design und Spezifikation, Spaß-Behauptungen ohne Annahme-Kennung,
Systeme ohne Senke.

Übergabe an `workflow:spiel-balancing` (Werte) und `workflow:team-backlog` (Etappen und
Startaufträge).

<!-- rueckmeldung:anfang (erzeugt von tools/rueckmeldung.py, nicht von Hand ändern) -->
## Rückmeldung zum Skill

Weicht `spiel-design` von dem ab, was hier steht: lies `${CLAUDE_PLUGIN_ROOT}/pruefung/rueckmeldung.md`
und halte es so fest. Nach außen nur mit Zustimmung des Menschen.
<!-- rueckmeldung:ende -->
