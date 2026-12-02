---
name: team-backlog
description: Macht aus einem Konzept oder Pflichtenheft ein Backlog mit prüfbaren Akzeptanzkriterien, Arbeitspaketen, Architekturentscheidungen und Startaufträgen für die Umsetzung. Verwenden, wenn ein Konzept steht und die Umsetzung geplant werden soll, oder wenn ein vorhandenes Backlog geschnitten und geprüft werden soll.
---

# Team Backlog

Lade zuerst den Skill `workflow:bauplan`. Er gilt vollständig.

**Zuerst die Eingangsprüfung** aus dem Bauplan mit `--phase backlog`. Bei Fehlern
startet das Team nicht.

**Ergebnis:** Backlog, Arbeitspakete, ADRs und je Arbeitspaket ein Startauftrag.
**Schreibrecht:** Die Rollen schreiben nur Notizen. Backlog, Arbeitspakete, ADRs und
Startaufträge schreibt die Teamleitung. Am Code ändert in dieser Phase niemand etwas.

## 1. Rahmen

**Zwei Fragen vor allem anderen** (Regeln 1 und 2 im Bauplan):

- Gibt es schon ein Release, das noch kein Mensch außer dem Entwickler benutzt hat? Dann
  kommt zuerst `/workflow:team-pilot`. Plane kein weiteres Release, bevor der Pilot
  ausgewertet ist; seine Befunde (`F-`) sind Eingabe für dieses Backlog.
- Wie viel kann der Mensch in einer Woche selbst abnehmen? Das ist die Obergrenze für das
  nächste Release. Frage danach, wenn es nicht feststeht.

Lies Konzept oder Pflichtenheft, die offenen Fragen und, falls vorhanden, das bestehende
Backlog. Stelle fest, welches Format das Projekt führt, und bleibe dabei. Gibt es noch
keins, verwende `docs/backlog.csv` mit diesen Spalten:

```
id;release;epic;story;akzeptanzkriterien;aufwand;prio;status;konzept
```

- `id`: stabil und sprechend genug für Commits und Testnamen (`R1-03`, `E07-02`).
- `akzeptanzkriterien`: einzeln prüfbar, durch Semikolon oder Zeilenumbruch getrennt; nicht
  automatisch prüfbare tragen den Zusatz „(manuell)“. Zu einer Story mit Logik gehören
  der Gutfall, mindestens ein Fehlerfall und, wo es einen gibt, ein Grenzfall (leer, null,
  letztes Element, Rundung, Zeitzone). Ein Kriterium beschreibt, was man beobachtet, nicht
  wie es gebaut wird.
- `konzept`: Nummer des Konzeptabschnitts, aus dem die Story stammt.
- `status`: `offen`, `in Arbeit`, `erledigt`.

Schreibe den gemeinsamen Auftrag nach
`docs/backlog/<JJJJ-MM-TT>/notizen/00-gemeinsamer-auftrag.md`.

## 2. Erster Schnitt (Teamleitung)

Schreibe einen ersten Entwurf des Backlogs aus dem Konzept: je Konzeptabschnitt die
Stories, je Story die Kriterien. Die Rollen prüfen und ergänzen diesen Entwurf; sie
schreiben kein eigenes Backlog.

## 3. Rollen

| Rolle | Prüft am Entwurf | Wann |
| --- | --- | --- |
| `product-manager` | Deckt jede Story ein Ziel? Fehlt etwas aus dem Konzept? Ist etwas zu viel? | immer |
| `software-architect` | Schnitt entlang echter Modulgrenzen, Abhängigkeiten, nötige ADRs | immer |
| `testautor` | Ist jedes Kriterium prüfbar? Testidee je Kriterium, Golden Cases, was manuell bleibt | immer |
| `sprint-prioritizer` | Reihenfolge, Aufwand, Schnitt in Releases, was parallel laufen kann | ab etwa zwanzig Stories |
| `appsec-engineer` | Fehlende Stories zu Rechten, Eingaben, Geheimnissen, Protokollierung | bei Anmeldung, Mandanten, Schnittstellen |
| `privacy-engineer` | Fehlende Stories zu Auskunft, Löschung, Aufbewahrung | bei Personendaten |
| `project-manager-senior` | Umfang: Was steht nicht in Konzept oder Spezifikation? Was ist Luxus? Passt das Release in eine Woche Abnahme? | immer |
| `master-plan-architect` | Schwachstellen im Plan, Annahmen über den Bestand | bei Umbau eines bestehenden Projekts |
| Fachrolle des Projekts | fachliche Vollständigkeit | sobald es eine gibt |
| `reality-checker` | prüft das fertige Backlog | immer, zuletzt |

Der `testautor` schreibt in dieser Phase noch keine Tests, nur die Testidee je Kriterium in
seine Notiz.

**Beleg in dieser Phase:** Jede Story verweist auf einen Konzeptabschnitt. Jedes Kriterium
hat eine Testidee oder den Zusatz „(manuell)“. Jede Aufwandsangabe nennt ihre Grundlage.

**Notizformat je Rolle:** Tabelle `ID | Story oder Stelle | Befund | Vorschlag`, danach
„Fehlende Stories“ und „Offene Fragen an den Menschen“.

## 4. Zusammenführen

- Befunde einarbeiten, Doppelungen entfernen, fehlende Stories ergänzen.
- **Arbeitspakete** schneiden (`docs/arbeitspakete.md` oder der Ort des Projekts): je
  Paket die Stories, betroffene Module, „Fertig, wenn …“, Abhängigkeiten. Zwei Pakete, die
  parallel laufen sollen, ändern nicht dieselben Dateien.
- **ADRs** für jede Entscheidung, die der `software-architect` nennt: Kontext, Entscheidung,
  Alternativen, Folgen.
- **Abdeckung prüfen:** Tabelle Konzeptabschnitt × Stories. Ein Abschnitt ohne Story ist
  entweder eine Lücke oder gehört ausdrücklich nicht zum Umfang.
- **Betroffene Module:** Führt das Projekt einen Code-Graphen (Skill `workflow:graph`),
  frage ihn je Arbeitspaket ab, was an den betroffenen Modulen hängt, und nimm es in das
  Paket auf. So überschneiden sich Pakete nicht unbemerkt.
- **Erstes Release klein schneiden:** Es enthält den „kleinsten sinnvollen ersten
  Schritt“ aus der Erkundung und endet mit dem Pilot. Spätere Releases sind Entwürfe, bis
  der Pilot ausgewertet ist, und werden so gekennzeichnet.
- **Umfang festhalten:** Schreibe je Release den Umfang als Ausgangswert nach
  `<notizordner>/umfang.md`: Datum, Release, Zahl und IDs der Stories, wer den Umfang
  freigegeben hat. Besteht die Datei schon, ändere den Ausgangswert nicht, sondern hänge
  jede Ergänzung, Teilung oder Streichung als datierte Zeile mit Grund und Zustimmendem an:
  `- <JJJJ-MM-TT> <Release>: <ergänzt | geteilt | gestrichen> <IDs> – Grund: <…> – zugestimmt: <Name oder Rolle des Menschen>`.
  Eine Zeile ohne Zustimmenden ist keine gültige Änderung. So bleibt sichtbar, wenn ein
  Release wächst (Regel 2 in `referenz/release-regeln.md` des Bauplans). Geteilt wird nur auf Entscheidung des Menschen
  (Bauplan, „Teilen statt halb fertig“ in `referenz/abschluss-und-teilen.md`).
- **Release-Ziel festhalten:** Zusammen mit dem Umfang gibt der Mensch je Release ein Ziel
  in ein bis zwei Sätzen frei: was danach für Nutzer anders ist. Es steht über dem
  Ausgangswert in `<notizordner>/umfang.md`. Jede Story nennt, ob sie dem Ziel dient;
  Stories, die ihm dienen, kommen in der Reihenfolge zuerst. Eine Story, die ihm nicht
  dient, braucht einen Grund oder gehört in ein späteres Release.
- **Automatische Prüfung:** Hat das Projekt ein Werkzeug zur Prüfung des Backlogs (zum
  Beispiel `backlog-check`), führe es aus und behebe die Funde, bevor der Reality Checker
  startet.
  Das Paket bringt Backlog-Check mit: `python3 ${CLAUDE_PLUGIN_ROOT}/plugins/backlog-check/scripts/backlog_pruefen.py
  <backlog> --format markdown --suggest` (Python 3.11; das Format von `docs/backlog.csv` wird
  erkannt). Fehler werden behoben, Warnungen behoben oder mit Grund stehen gelassen; die
  Ausgabe geht als Beleg an den `reality-checker`. Ohne Python 3.11 steht die Prüfung als
  „nicht geprüft“ da.

## 5. Startaufträge

Schreibe je Arbeitspaket oder Release einen Startauftrag nach
`vorlagen/startauftrag.md` in die Datei, die das Projekt dafür führt (zum Beispiel
`docs/AUFTRAEGE.md`). Ein Startauftrag muss in einer frischen Sitzung ohne Rückfrage
ausführbar sein.

## 6. Reality-Check und Übergabe

`workflow:reality-checker` prüft: Stories ohne Konzeptbezug, Kriterien ohne Prüfweg,
Zählungen, Pakete mit überlappenden Dateien, Aufwände ohne Grundlage, Konzeptabschnitte
ohne Story.

Übergabe an `/workflow:team-entwicklung`: Backlog, Arbeitspakete, ADRs, Startaufträge.

<!-- rueckmeldung:anfang (erzeugt von tools/rueckmeldung.py, nicht von Hand ändern) -->
## Rückmeldung zum Skill

Weicht `team-backlog` von dem ab, was hier steht: lies `${CLAUDE_PLUGIN_ROOT}/pruefung/rueckmeldung.md`
und halte es so fest. Nach außen nur mit Zustimmung des Menschen.
<!-- rueckmeldung:ende -->
