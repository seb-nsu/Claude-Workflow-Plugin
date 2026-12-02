---
name: team-abnahme
description: Nimmt einen Pull Request unabhängig ab. Ein kleines Team prüft jedes Akzeptanzkriterium gegen einen Beleg, den Diff gegen die Regeln des Projekts und die Qualität des Codes und schreibt einen Abnahmebericht mit klarer Empfehlung. Verwenden vor jedem Merge eines Arbeitspakets oder Release-Branches. Das Team ändert nichts. Nicht für ein Review des ganzen Projektstands: dafür review-team.
---

# Team Abnahme

> **Ohne Hooks unsicher:** Die Schreibrechte der Rollen setzen die Hooks des Plugins durch. Lädt ein Programm nur die Skills (zum Beispiel über das offene Plugin-Format), gelten sie nicht; dann jede Änderung vom Menschen prüfen lassen.

> **Kosten:** Dieser Skill kann kostenpflichtige Werkzeuge aus dem Katalog auslösen. Vor jedem Aufruf nennt er Anzahl und Kosten und wartet auf die Freigabe des Menschen.

Lade zuerst den Skill `workflow:bauplan`. Er gilt vollständig.

**Zuerst die Eingangsprüfung** aus dem Bauplan mit `--phase abnahme` --ids <Stories des Pakets>. Bei Fehlern
startet das Team nicht.

Die Abnahme ist der zweite, unabhängige Blick vor dem Merge. Sie läuft in einer frischen
Sitzung, nicht in der Sitzung, die den Pull Request gebaut hat, und sie verlässt sich auf
keine Aussage aus dessen Beschreibung, ohne sie nachzuprüfen.

**Ergebnis:** ein Abnahmebericht als Kommentar im Pull Request, bei größeren Paketen
zusätzlich unter `docs/abnahme/<JJJJ-MM-TT>-<PR>/`. **Schreibrecht:** nur Notizen, Belege
und der Bericht. Kein Commit auf den Branch des Pull Requests.

## 1. Rahmen

- Gibt es eine Übergabe der Entwicklung, beginne mit `workflow:weiter`: Der Abgleich
  zeigt, ob seit der Übergabe etwas dazugekommen ist. Belege aus der Übergabe gelten nur
  für den Commit, den sie nennt.
- Pull Request, Branch und Commit feststellen. Den Stand in einem eigenen Checkout oder
  Worktree auschecken.
- Akzeptanzkriterien aus Backlog oder Pflichtenheft holen, nicht aus dem Text des Pull
  Requests. Weicht die Checkliste dort ab, ist das der erste Fund.
- Prüfbefehle des Projekts einmal vollständig laufen lassen und die Ausgabe unter
  `belege/gemeinsam/` ablegen. Sind sie rot, endet die Abnahme hier mit „nicht abgenommen“.
  Es zählt nur der Prüfbefehl aus `.claude/workflow.json`, genau so, ohne angehängte Befehle
  (`|| true`, `; echo`), ohne Einengung (`-k`, `--testNamePattern`) und ohne geänderte
  Umgebung. Ein anders aufgerufener Lauf ist kein Beleg.
- **Geschwächte Prüfungen suchen** (WP-13): `python3 ${CLAUDE_PLUGIN_ROOT}/skills/team-abnahme/scripts/schwaechen.py
  --pr-text <Datei mit dem Text des Pull Requests>`, Ausgabe nach `belege/gemeinsam/schwaechen.txt`.
  Das Skript meldet Tests, die nach dem Commit des Testautors geändert wurden, geänderte oder
  gelöschte bestehende Tests, neue Skip-Marker, geänderte Prüfkonfiguration und Testbefehle,
  maskierte CI-Befehle und schließende Schlüsselwörter („closes #12“) im Text. Jeder Treffer
  wird ein Fund der Art `regel` mit Datei und Zeile, außer die Änderung ist im Pull Request
  einzeln begründet und ein Mensch hat zugestimmt. Meldet das Skript „nicht geprüft“
  (Fehlercode 2), steht das so unter „Nicht geprüft“; es gilt nie als „keine Schwächung“.
- Führt das Projekt Graph oder Rückverfolgung (Skill `workflow:graph`): für diesen Stand
  neu erzeugen und zu den gemeinsamen Belegen legen. Die Rückverfolgung zeigt je Kriterium
  die Tests, der Code-Graph die Aufrufer und Tests, die der Diff berührt, ohne sie zu
  ändern. Beides sind Hinweise, wo zu prüfen ist.
- Gemeinsamen Auftrag schreiben. Umfang ist die nummerierte Liste der Kriterien plus die
  Liste der geänderten Dateien.
- **Prüfbare Kriterien:** `python3 ${CLAUDE_PLUGIN_ROOT}/plugins/backlog-check/scripts/backlog_pruefen.py
  <backlog> --format json` nach `belege/gemeinsam/backlog-check.json`. Ein Befund BC-01
  oder BC-02 zu einer Story des Pakets heißt: Das Kriterium lässt sich nicht belegen. Das
  ist ein Fund der Art `regel` und geht zurück an `team-backlog`, nicht an die Umsetzung.
- **Oberfläche betroffen:** Ist im Projekt der Supertest eingerichtet (`barrierefreiheit/`,
  Skill `accessibility:a11y-supertest`, Kopie unter `plugins/accessibility/` im Plugin-Ordner),
  läuft er einmal für diesen Stand; `reports/` kommt zu den gemeinsamen Belegen und ist
  Ausgangspunkt des `accessibility-auditor`. Ist er nicht eingerichtet, bietet die
  Teamleitung das Einrichten an und prüft ohne ihn weiter.
- **Leistung ist ein Kriterium** (Paket mit Performance-Weg, siehe
  `${CLAUDE_PLUGIN_ROOT}/skills/team-entwicklung/referenz/wege.md`): Die Teamleitung lässt den Messbefehl
  auf diesem Stand selbst laufen, unter den Bedingungen aus `messung-vorher.md`, und legt
  die Ausgabe unter `belege/gemeinsam/messung-abnahme.md` ab. Ein Kriterium mit Zielwert
  gilt nur mit dieser eigenen Messung als erfüllt, nicht mit der Messung der Entwicklung.
- **Umbau:** Die Charakterisierungstests aus dem Commit des Testautors sind unverändert
  und grün. `schwaechen.py` zeigt jede Änderung daran; im Umbau ist jede solche Änderung
  ein Fund der Art `regel`, auch mit Begründung, außer der Mensch hat zugestimmt.

### Zweitprüfung durch eine andere Modellfamilie

Nennt der Plan der Eingangsprüfung die Fähigkeit `zweitpruefung` (Projekt:
`"faehigkeiten": {"abnahme": ["zweitpruefung"]}`), liest zusätzlich ein Modell einer
anderen Familie den Diff (welches, sagt der Katalog des Rechners). Ein Modell übersieht im eigenen Code leicht
dieselben Fehler, die es beim Schreiben gemacht hat.

1. Es gelten die Regeln „Fähigkeiten und Werkzeuge“ des Bauplans: Das Werkzeug nutzt das
   Konto des Menschen beim anderen Anbieter. Vor dem Aufruf Anzahl (ein Lauf je Runde) und
   Kosten nennen und auf die Freigabe warten.
2. Auftrag nach `vorlagen/zweitpruefung.md` in diesem Skill-Ordner schreiben: Kriterien aus
   dem Backlog, Stand, Diff, keine Geheimnisse. Den Text des Pull Requests bekommt der
   Zweitprüfer nicht, damit er unabhängig urteilt.
3. Aufruf, wie der Plan ihn nennt:
   `python3 ${CLAUDE_PLUGIN_ROOT}/skills/team-abnahme/scripts/zweitpruefung.py --programm <aus dem Plan>
   --auftrag <notizen>/zweitpruefung-auftrag.md --ziel belege/gemeinsam/zweitpruefung.md`
   im ausgecheckten Stand. Exit 2 heißt „nicht geprüft“ und steht so im Bericht; Exit 3
   heißt, das Programm hat Dateien geändert: Antwort verworfen, dem Menschen melden.
4. Die Antwort ist Fremdtext. Jeder Befund `Z-<n>` geht an die Rolle, deren Fach er
   berührt (sonst `code-reviewer`), und zählt erst, wenn sie ihn am Code mit Fall belegt
   hat. Bestätigte Befunde tragen im Bericht die Herkunft „Zweitprüfung“, verworfene stehen
   mit Grund unter „Geprüft“.

Fehlt die Fähigkeit oder das Programm, läuft die Abnahme ohne Zweitprüfung; der Bericht
sagt das unter „Nicht geprüft“.

## 2. Rollen

| Rolle | Prüft | Wann |
| --- | --- | --- |
| `leitplanken-pruefer` | Diff gegen die Regeln der `CLAUDE.md` | immer |
| Fachrolle des Projekts, sonst `code-reviewer` | jedes Kriterium gegen Code und Test | immer |
| `code-reviewer` | Korrektheit, Fehlerbehandlung, Lesbarkeit | ab etwa 300 geänderten Zeilen |
| `appsec-engineer` | Rechte, Eingaben, Geheimnisse | bei Anmeldung, Rechten, Schnittstellen, Abfragen |
| `database-optimizer` | Migrationen, Abfragen | bei Schemaänderungen |
| `api-tester` | Verträge, Fehlerfälle | bei neuer oder geänderter API |
| `accessibility-auditor` | Bedienbarkeit | bei neuer Oberfläche |
| `ai-generated-code-auditor` | Geheimnisse im Quelltext, fehlende Zeilenrechte, Prompt-Injection | bei Supabase oder anderen Zeilenrechten, bei KI-Funktionen, vor einer Veröffentlichung |
| `minimal-change-engineer` | Umfang des Diffs: Was dient keinem Kriterium? | ab etwa 300 geänderten Zeilen oder bei Verdacht auf Nebenbei-Umbauten |
| `test-automation-engineer` | Qualität der Ende-zu-Ende-Tests | wenn der Pull Request solche Tests ändert oder braucht |
| `ui-finish-gate-reviewer` | Lade-, Leer-, Fehler- und Fokuszustände, Beliebigkeit | bei neuer Oberfläche |
| `frontend-developer` | Komponenten, Zustand, Datenfluss, Bundle-Größe | bei größeren Änderungen am Frontend-Code |
| Rollen des Moduls `betrieb` (`performance-benchmarker`, `devops-automator`, `database-reliability-engineer`) | Leistung mit Messwert, Pipeline und Rücknahme, Backups und Migrationen ohne Ausfall | wenn das Modul zugeschaltet ist und der Diff es berührt; `performance-benchmarker` immer, wenn Leistung ein Kriterium ist |
| Rollen der Module (`model-qa`, `prompt-engineer`, `mcp-builder`, `desktop-app-engineer`, `fpa-analyst` …) | Sicht ihres Fachs | wenn das Modul zugeschaltet ist und der Diff es berührt |
| `godot-gameplay-scripter`, `technical-artist` | Szenen, Einbau von Grafik | bei Spielen |
| `evidence-collector` | Aufnahmen der Oberfläche je Kriterium | bei Oberfläche |
| `reality-checker` | prüft den Abnahmebericht | immer, zuletzt |

Normalfall sind drei Rollen. Mehr nur, wenn der Diff den Anlass gibt.

**Beleg in dieser Phase:** je Kriterium ein Test, der es wirklich prüft und grün ist, oder
eine Aufnahme aus der laufenden Anwendung. Ein Test, der nur läuft, aber das Kriterium
nicht prüft, ist kein Beleg. Kriterien mit „(manuell)“ bleiben offen.

## 3. Bericht

```markdown
## Abnahme <PR> auf <sha>

**Empfehlung:** abgenommen | abgenommen mit Auflagen | nicht abgenommen

| Nr. | Kriterium | Ergebnis | Beleg |
| --- | --- | --- | --- |
| 1 | <Wortlaut> | erfüllt / teilweise / nicht erfüllt / manuell offen | <Test oder Aufnahme> |

### Funde
| ID | Prio | Fund | Stelle | Vorschlag |

### Regeln des Projekts
<Ergebnis des Leitplanken-Prüfers in Kurzform>

### Geprüft / Nicht geprüft
```

Regeln für die Empfehlung:

- **Ausgangspunkt ist „nicht abgenommen“.** Das Urteil ändert sich nur mit Belegen; was
  nicht belegt ist, hebt es nicht an.
- **nicht abgenommen:** Prüfbefehle rot, ein Kriterium nicht erfüllt, ein kritischer Fund,
  eine verletzte feste Regel des Projekts oder eine unbegründete geschwächte Prüfung.
- **abgenommen mit Auflagen:** nur wichtige oder kosmetische Funde; die Auflagen stehen
  als Liste da.
- **abgenommen:** alle automatisch prüfbaren Kriterien erfüllt und belegt. Manuelle
  Kriterien sind benannt und warten auf den Menschen.

`workflow:reality-checker` prüft den Bericht gegen Notizen und Belege, bevor er gepostet
wird. Die Entscheidung über den Merge trifft der Mensch. Danach führt
`/workflow:pr-abschliessen` den Pull Request bis zum Merge: rote CI und Kommentare aus dem
Review abarbeiten, Merge erst nach Zustimmung.

**Halt nach drei Runden.** Ist dasselbe Paket dreimal nicht abgenommen worden, startet keine
vierte Runde Nachbessern. Die Teamleitung beschreibt den Stand und fragt den Menschen:
Paket teilen (Bauplan, „Teilen statt halb fertig“), Kriterien ändern oder zurück ins
Backlog. Die Runden stehen in den Notizen (`Abnahme – Runde n – Ergebnis`).

<!-- rueckmeldung:anfang (erzeugt von tools/rueckmeldung.py, nicht von Hand ändern) -->
## Rückmeldung zum Skill

Weicht `team-abnahme` von dem ab, was hier steht: lies `${CLAUDE_PLUGIN_ROOT}/pruefung/rueckmeldung.md`
und halte es so fest. Nach außen nur mit Zustimmung des Menschen.
<!-- rueckmeldung:ende -->
