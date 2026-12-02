---
name: nachziehen
description: Schließt ein Arbeitspaket, ein Release oder ein Review ab und prüft ein Repository vor der Veröffentlichung. Zieht die Dokumentation nach, sammelt Lessons Learned, schlägt Änderungen an CLAUDE.md, Rollen und Prüfwerkzeugen vor und wertet aus, welche Rollen etwas gebracht haben. Verwenden nach einem Merge, nach einem Review oder wenn etwas mehrere Runden gebraucht hat. Nicht für eine kurze Übergabe zwischen zwei Sitzungen: dafür uebergabe.
---

# Nachziehen

Lade zuerst den Skill `workflow:bauplan`. Für diese Phase reichen zwei Rollen; ein
größeres Team bringt hier nichts.

**Zuerst die Eingangsprüfung** aus dem Bauplan mit `--phase nachziehen`. Bei Fehlern
startet das Team nicht.

**Ergebnis:** aktuelle Dokumentation, neue Einträge in den Lessons Learned und eine kurze
Liste von Vorschlägen, über die der Mensch entscheidet. **Schreibrecht:** nur
Dokumentation. Die `CLAUDE.md` und alles in diesem Plugin wird nur vorgeschlagen, nicht
geändert.

## 1. Anlass und Material

Stelle zusammen, was seit dem letzten Nachziehen passiert ist:

- gemergte Pull Requests und ihre Commits,
- Notizordner der Läufe (`docs/review/`, `docs/abnahme/`, `docs/entwicklung/`,
  `docs/backlog/`, `docs/konzept/`),
- offene Fragen und `# ASSUMPTION:`-Stellen im Code,
- was der Mensch korrigiert oder zurückgegeben hat.

## 2. Rollen

- `workflow:doku-nachzieher`: Status im Backlog, CHANGELOG, ADRs, Runbooks, offene Fragen.
- `workflow:workflow-optimizer`: Wo gab es mehrere Runden, doppelte Arbeit oder Funde, die
  eine automatische Prüfung hätte fangen können? Auswertung nach Schritt 3.

- `workflow:codebase-archaeologist` (bei größeren Abschlüssen): Wo weichen Dokumentation
  und Code voneinander ab, wo liegt toter Code, wo widersprechen sich Annahmen aus
  verschiedenen Sitzungen? README-Angaben mit Zahlen und Stand werden nachgeprüft.
- `workflow:feedback-synthesizer`: nur wenn Rückmeldungen von Nutzern vorliegen, die noch
  in keinem Pilot-Bericht stehen.

## 3. Auswertung der Läufe

Grundlage sind die Kennzahlen, die jedes Team nach seinem Lauf erhebt. Fehlt ein Lauf,
erhebe ihn nach:

```
python3 <dieser Skill-Ordner>/scripts/kennzahlen.py erheben <Ordner des Laufs> --paket <ID>
python3 <dieser Skill-Ordner>/scripts/kennzahlen.py auswerten
```

`auswerten` zeigt je Rolle Läufe, Funde und Läufe ohne eigenen Fund, je Paket
Abnahme-Runden, höchste Anläufe und Kosten, soweit erhoben. Die Zahlen sind gezählt, nicht
bewertet: Ob ein Fund bestätigt oder umgesetzt wurde, ergänzt der `workflow-optimizer`.

Der `workflow-optimizer` schreibt je Lauf seit dem letzten Nachziehen:

| Rolle | eigene Funde | davon bestätigt | davon umgesetzt | Bemerkung |

und daraus:

- **Rollen ohne eigene Funde** über mehrere Läufe: Vorschlag, sie aus dem Rollenset des
  Projekts zu nehmen.
- **Funde, die immer wiederkehren:** Vorschlag für eine automatische Prüfung (Test,
  Prüfskript, Hook) statt einer Rolle.
- **Lücken in der Abdeckung,** die erst der Mensch gefunden hat: Vorschlag für gemeinsame
  Belege oder eine zusätzliche Rolle.
- **Prüfwerkzeuge,** die in einem Lauf entstanden und nicht übernommen sind.
- **Werkzeuge außerhalb von Claude Code:** geschätzte gegen tatsächliche Kosten, und bei
  Code-Entwürfen, wie viel übernommen, geändert und verworfen wurde. Spart ein Entwurf
  über mehrere Pakete keine Zeit, Vorschlag: `code-entwurf` im Projekt abschalten.
- **Günstigere Stufe je Rolle:** Für Rollen, die vor allem sammeln oder abgleichen, eine
  Modellprobe nach `referenz/modellprobe.md` in diesem Skill-Ordner. Nur bestanden in diesem
  Projekt wird sie unter `rollen_stufen` eingetragen.

## 4. Lessons Learned

Neue Einträge in `docs/lessons-learned.md` (oder der Ort des Projekts), je Eintrag: was
passiert ist, was geholfen hat, was künftig gilt, Verweis auf Fund oder Commit. Keine
Wiederholung vorhandener Einträge; ein bestätigter alter Eintrag bekommt nur den neuen
Verweis.

## 5. Vorschläge

Lege dem Menschen eine kurze Liste vor, je Punkt mit Anlass und konkreter Änderung:

- neue oder geänderte Regel in der `CLAUDE.md` des Projekts,
- Regel, die in mehreren Projekten gilt: Vorschlag für den Bauplan oder eine Rolle in
  diesem Plugin (als Issue oder Pull Request im Plugin-Repository),
- Änderung am Rollenset des Projekts,
- neue automatische Prüfung.

Setze nur um, was der Mensch bestätigt.

### Verbesserungen mit Maß

Vorschläge allein ändern nichts. Deshalb hält das Nachziehen höchstens drei Verbesserungen
am Ablauf fest, an denen sich der nächste Lauf messen lässt, in
`<notizordner>/verbesserungen.md`:

| Datum | Verbesserung | woran man sie erkennt | prüfen bis | Ergebnis |
| --- | --- | --- | --- | --- |

- **Zuerst die alten prüfen.** Bevor neue dazukommen, bekommt jede offene Zeile ein
  Ergebnis: `gewirkt`, `nicht gewirkt`, `nicht geprüft` (mit Grund). Was nicht gewirkt hat,
  wird gestrichen oder ersetzt, nicht stillschweigend weitergeführt.
- **Messbar heißt beobachtbar,** zum Beispiel „höchstens eine Runde Nachbessern je Scheibe“
  oder „kein Fund der Abnahme, den der Prüfbefehl hätte fangen können“. Zahlen, die niemand
  erhoben hat, werden nicht erfunden.
- **Widerlegte Annahmen** (`A-`) aus Erkundung, Konzept oder Design werden hier genannt,
  mit dem Befund (`F-`), der sie widerlegt hat. Sie gehen an `workflow:team-konzept` oder
  `workflow:spiel-design` zurück, nicht nur ins Backlog.
- **Umfang:** Stelle aus `<notizordner>/umfang.md` den Ausgangswert und den Stand je
  Release nebeneinander. Ist ein Release gewachsen, nenne die Zahl und die Gründe aus der
  Datei, ohne Wertung. Jede Änderungszeile nennt Datum, Grund und `zugestimmt: …`. Zeilen
  ohne Zustimmenden meldest du als offene Frage an den Menschen, nicht als Fehler.
- **Abschluss je Story:** Die Statusnotiz einer Story, die du nachziehst, beginnt mit einem
  der fünf Wörter aus dem Bauplan (`Erledigt`, `Teilweise erledigt`, `Nicht erledigt`,
  `Schon erledigt`, `Doppelt`), danach Beleg oder Grund. Blockiertes steht als
  `blockiert: <Grund>, braucht: <was freischaltet>` da und wird ohne diese Freischaltung
  nicht wieder aufgenommen.

## 6. Graph und Rückverfolgung

Führt das Projekt beides (Skill `workflow:graph`), erzeuge es nach dem Nachziehen neu und
committe die Rückverfolgung. Nenne auffällige Lücken: Stories ohne Test, als erledigt
geführte Stories ohne Fundstelle, Module ohne Story, Entscheidungen, auf die nichts
verweist. Aktualisiere Diagramme in der Dokumentation, die aus dem Graphen stammen, und
ihr Datum.

## 7. Vor einer Veröffentlichung

Soll das Repository öffentlich werden oder eine Version an Dritte gehen, läuft zusätzlich
(Regel 3 in `referenz/release-regeln.md` des Bauplans):

- `workflow:secrets-credential-engineer`: Geheimnisse und Zugangsdaten in Code,
  Konfiguration und Git-Historie. Ein Fund in der Historie ist erst erledigt, wenn der
  Wert beim Anbieter erneuert ist.
- `workflow:ai-generated-code-auditor`: Geheimnisse im ausgelieferten Code, Zeilenrechte.
- Die Teamleitung sucht selbst nach persönlichen Angaben (Namen, E-Mail-Adressen,
  Pfade mit Benutzernamen), echten Domains und Demodaten mit Bezug zu echten
  Organisationen, in Dateien und in Commit-Nachrichten.

Ergebnis ist eine Liste: was ersetzt werden muss, was in der Historie steckt, und ob die
Historie erhalten bleiben kann. Die Historie wird nie ohne ausdrückliche Entscheidung des
Menschen umgeschrieben; sie ist der Beleg für das Vorgehen.

<!-- rueckmeldung:anfang (erzeugt von tools/rueckmeldung.py, nicht von Hand ändern) -->
## Rückmeldung zum Skill

Weicht `nachziehen` von dem ab, was hier steht: lies `${CLAUDE_PLUGIN_ROOT}/pruefung/rueckmeldung.md`
und halte es so fest. Nach außen nur mit Zustimmung des Menschen.
<!-- rueckmeldung:ende -->
