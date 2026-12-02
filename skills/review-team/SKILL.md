---
name: review-team
description: Prüft einen Projektstand mit einem Team aus Rollen als Unteragenten und liefert einen belegten Bericht mit Arbeitspaketen. Verwenden für Stand-Reviews an Meilensteinen und für Konzept-Reviews. Das Team prüft nur und ändert nichts. Nicht für die Abnahme eines einzelnen Pull Requests vor dem Merge: dafür team-abnahme.
---

# Review-Team

> **Ohne Hooks unsicher:** Die Schreibrechte der Rollen setzen die Hooks des Plugins durch. Lädt ein Programm nur die Skills (zum Beispiel über das offene Plugin-Format), gelten sie nicht; dann jede Änderung vom Menschen prüfen lassen.

Ein Team aus Rollen prüft denselben Stand aus verschiedenen Sichten. Jede Rolle schreibt
eigene Notizen mit Belegen, eine Rolle prüft die Belege gegen, die Teamleitung führt
zusammen, der Reality Checker prüft den fertigen Bericht.

Lade zuerst den Skill `workflow:bauplan`. Er gilt vollständig; hier steht nur, was für ein
Review dazukommt.

**Zuerst die Eingangsprüfung** aus dem Bauplan mit `--phase review`. Bei Fehlern
startet das Team nicht.

## 1. Rahmen klären

Stelle aus der `CLAUDE.md` des Projekts (Abschnitt „Team“) und der Anfrage zusammen:

- **Art:** Stand-Review (volles Rollenset) oder Konzept-Review. Für die Abnahme eines Pull
  Requests ist `workflow:team-abnahme` zuständig.
- **Gegenstand und Stand:** Branch und Commit. Geprüft wird ein fester Stand, am besten in
  einem eigenen Checkout oder Worktree.
- **Umfang:** als Liste (Räume, Seiten, Module, Stories, Kapitel). Die Liste ist die
  Grundlage der Abdeckungstabelle.
- **Rollenset:** aus dem Abschnitt „Team“, sonst ein Set aus `rollensets/` in diesem
  Skill-Ordner, ergänzt um die Rollen der Module aus `.claude/workflow.json`. Immer dabei sind `evidence-collector` und `reality-checker`, beim
  Stand-Review auch `workflow-optimizer`.
  Kommt das Set aus `rollensets/`, läuft die Eingangsprüfung mit `--rollenset <set>`;
  ein fehlender Abschnitt „Team“ ist dann nur eine Warnung.
- **Frühere Reviews:** Pfade der Berichte, damit behobene Funde nicht erneut gemeldet
  werden.

Fehlt etwas davon und lässt es sich nicht aus dem Repo ableiten, frage einmal gebündelt
nach. Nenne dabei die Zahl der Rollen.

## 2. Ordner und gemeinsamer Auftrag

Lege `docs/review/<JJJJ-MM-TT>/` mit `notizen/` und `belege/` an. Schreibe
`notizen/00-gemeinsamer-auftrag.md` nach `vorlagen/gemeinsamer-auftrag.md`. Der Auftrag
muss ohne Rückfrage ausführbar sein: genaue Befehle, Pfade und Werkzeuge des Projekts
gehören hinein.

## 3. Gemeinsame Belege zuerst

Hat das Projekt ein Werkzeug, das den Stand für alle sichtbar macht (Aufnahmen aller
Räume oder Seiten, Testlauf mit Abdeckung, Auszug der Datenbank, Diff des Pull Requests),
führe es vor dem Start der Rollen einmal aus und lege das Ergebnis unter
`belege/gemeinsam/` ab. Beschreibe im Auftrag, was dort liegt und unter welchen
Bedingungen es entstanden ist. Das spart jeder Rolle dieselbe Arbeit und verhindert, dass
ein Teil des Umfangs gar nicht aufgenommen wird.

Führt das Projekt eine Rückverfolgung oder einen Graphen (Skill `workflow:graph`), erzeuge
beides für den geprüften Stand neu und lege die Rückverfolgung zu den gemeinsamen Belegen.
Ihre Lücken (Stories ohne Test, als erledigt geführte Stories ohne Fundstelle) sind
Hinweise für die Rollen, wo genauer zu prüfen ist, noch keine Funde.

## 4. Fachrollen starten

Starte je Fachrolle einen Unteragenten (`workflow:<rolle>` oder die Rolle aus
`.claude/agents/` des Projekts), parallel. Jeder bekommt denselben kurzen Startsatz:
Rollen aus Teil-Plugins heißen `workflow-spiel:<rolle>`, `workflow-ki:<rolle>` usw. (siehe `wer`).

> Lies `docs/review/<Datum>/notizen/00-gemeinsamer-auftrag.md` vollständig und prüfe den
> gesamten Umfang aus deiner Sicht. Schreibe nach `notizen/<rolle>.md`, Belege nach
> `belege/<rolle>/`. Trage am Ende deine Zeile der Abdeckungstabelle ein.

Warte, bis alle fertig sind. Lies die Notizen. Kläre leere Zellen der Abdeckungstabelle:
entweder die Rolle noch einmal mit dem fehlenden Teil beauftragen oder die Lücke als
„nicht geprüft“ übernehmen.

## 5. Belege gegenprüfen

Starte `workflow:evidence-collector` mit dem Auftrag, jeden Fund aller Notizdateien gegen
Beleg und Quelle zu prüfen, das Ergebnis je Fund (`bestätigt`, `teilweise`,
`nicht prüfbar`, `falsch`) nach `notizen/belege.md` zu schreiben und fehlende Belege selbst
aufzunehmen.

## 6. Zusammenführen

Schreibe `bericht.md` nach `vorlagen/bericht.md`:

- Doppelungen entfernen, Rollen-IDs in Klammern behalten.
- Jeden Fund genau einmal zählen. Sammelzeilen ausdrücklich als „nicht gezählt“ markieren.
- Funde, die nur `teilweise` bestätigt sind, auch so formulieren; `falsch` streichen;
  `nicht prüfbar` in den Anhang „Nicht geprüft“.
- Eine Regel für die Priorität gleichartiger Fälle festlegen und in den Bericht schreiben.
- Jeder Fund verlinkt seinen Beleg (Bild, Datei mit Zeile, Messwert als abgelegte Datei).
- Alle Pfade relativ zum Review-Ordner.

## 7. Reality-Check

Starte `workflow:reality-checker` mit dem Auftrag, `bericht.md` gegen Notizen, Belege,
Quellen und frühere Reviews zu prüfen und nach `notizen/reality-check.md` zu schreiben:
Gesamturteil, Tabelle der Befunde (Stelle, Problem, Beleg, Korrekturvorschlag), Stichproben
mit Ergebnis „stimmt“, tote Links.

Arbeite jeden Befund ein oder begründe im Kapitel „Reality-Check“ des Berichts, warum
nicht. Korrigiere danach die Zählung im Kurzfazit.

## 8. Arbeitspakete

Schreibe `arbeitspakete.md`:

- Jeder Fund steht in genau einem Paket; eine Liste am Ende weist das nach.
- Je Paket: Funde, was zu tun ist, betroffene Dateien, „Fertig, wenn …“, Aufwand.
- Pakete so schneiden, dass zwei Pakete möglichst nicht dieselben Dateien ändern. Wo das
  nicht geht, Reihenfolge nennen. Wellen angeben, die parallel laufen können.
- Was eine Entscheidung des Menschen braucht, als solche kennzeichnen.

## 9. Abschluss

- Mit `git status` prüfen, dass nur der Review-Ordner neu ist.
- Dem Menschen kurz melden: Zahl der Funde je Priorität, die drei wichtigsten, was nicht
  geprüft wurde, wo Bericht und Arbeitspakete liegen, welche Prüfwerkzeuge entstanden sind.

## Abgrenzung

- **Abnahme eines Pull Requests:** eigener Skill `workflow:team-abnahme` (kleines Team,
  Umfang sind die Akzeptanzkriterien, Ergebnis ist ein Abnahmebericht ohne Arbeitspakete).
- **Konzept-Review:** dieser Skill. Umfang sind die Abschnitte des Konzepts, Rollen aus dem
  Set `konzept` in `rollensets/`, Beleg ist die Stelle im Konzept und eine Quelle oder
  Gegenquelle. Schritt 3 entfällt, Schritt 8 liefert statt Arbeitspaketen die Liste der
  Änderungen am Konzept.

<!-- rueckmeldung:anfang (erzeugt von tools/rueckmeldung.py, nicht von Hand ändern) -->
## Rückmeldung zum Skill

Weicht `review-team` von dem ab, was hier steht: lies `${CLAUDE_PLUGIN_ROOT}/pruefung/rueckmeldung.md`
und halte es so fest. Nach außen nur mit Zustimmung des Menschen.
<!-- rueckmeldung:ende -->
