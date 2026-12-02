---
name: projekt-einrichten
description: Richtet ein Repository für die Arbeit mit den Teams dieses Plugins ein. Prüft die CLAUDE.md, legt den Abschnitt Team an, schlägt ein Rollenset vor, erstellt bei Bedarf eine eigene Fachrolle und zeigt, was dem Projekt noch fehlt. Verwenden einmal je Projekt oder wenn sich Rollenset oder Regeln ändern.
---

# Projekt einrichten

Arbeite die Punkte der Reihe nach ab. Ändere nichts ohne Bestätigung; zeige erst den
Befund und den Vorschlag als Ganzes.

## 1. Bestand aufnehmen

Führe zuerst die Eingangsprüfung aus dem Skill `workflow:bauplan` aus
(`scripts/eingang.py --phase entwicklung`). Ihre Fehler und Warnungen sind die Liste, die
dieser Skill abarbeitet. Am Ende läuft sie noch einmal und muss ohne Fehler durchgehen.

Ist das Repository neu und leer, lege zuerst das Gerüst an: `CLAUDE.md` nach
`vorlagen/claude-md.vorlage.md`, die Ordner `docs/konzept/`, `docs/adr/`,
`docs/offene-fragen.md`, `docs/lessons-learned.md`, `CHANGELOG.md`. Regeln und Backlog
entstehen danach mit `workflow:team-konzept` und `workflow:team-backlog`; bis dahin
bleiben die Platzhalter stehen und die Eingangsprüfung für die Entwicklung rot. Das ist
gewollt.

- **`CLAUDE.md`:** Gibt es sie im Wurzelverzeichnis, genau in dieser Schreibweise? Eine
  Datei `Claude.md` oder `claude.md` wird auf Systemen mit Unterscheidung von Groß- und
  Kleinschreibung nicht geladen. Vorschlag: mit `git mv` umbenennen.
- **Regeln:** Welche Abschnitte enthalten feste Regeln? Sind sie als prüfbare Aussagen
  formuliert? Der `leitplanken-pruefer` kann nur prüfen, was dort steht.
- **Prüfbefehle:** Welcher Befehl führt dieselben Prüfungen aus wie die CI? Gibt es
  keinen einzelnen, schlage ein Skript vor.
- **Orte:** Wo liegen Konzept, Backlog, Arbeitspakete, ADRs oder Entscheidungen, offene
  Fragen, Lessons Learned, CHANGELOG? Was fehlt?
- **IDs:** Tragen Stories, Regeln und Arbeitspakete stabile IDs, und stehen sie in
  Commits und Testnamen?
- **Art des Projekts:** Spiel, Web-Anwendung, Bibliothek, Kommandozeile; Oberfläche,
  Anmeldung, Personendaten, API, Datenbank?

## 2. Workflow und Module wählen

Schlage aus dem Bestand vor und lass bestätigen:

- **`workflow`:** `spiel`, wenn das Projekt ein Spiel oder ein Mod ist, sonst `produkt`.
- **`module`:**
  - `ki` bei Sprachmodellen, RAG, Agenten, Evals oder einem MCP-Server,
  - `app` bei mobilen Apps (Expo, React Native) oder Desktop-Apps (Electron, Tauri),
  - `finanzen` bei Kosten-, Controlling-, Finanz- oder Anlagethemen,
  - `betrieb`, wenn das Projekt ausgeliefert und betrieben wird (Deployment, Server,
    Datenbank im Betrieb) oder Leistung ein Kriterium ist,
  - `godot` bei Spielen mit Godot,
  - weitere Sets nach Bedarf, etwa `web` für ein Spiel mit Web-Oberfläche oder
    `erkundung` für die Marktrecherche zu einem Spiel.

Beides kommt in `.claude/workflow.json` (Schritt 4). `/workflow:wer` zeigt danach nur die
Rollen, die zum Projekt gehören.

Die Rollen des Spiel-Workflows und der Module liegen in eigenen Plugins, damit eine Sitzung
nur die Rollen lädt, die das Projekt braucht: `workflow-spiel` (Spiel und `godot`),
`workflow-ki`, `workflow-app`, `workflow-finanzen`, `workflow-betrieb`. Nenne dem Menschen die passenden
(`/plugin install <name>@seb-nsu`) und schlage vor, sie in `.claude/settings.json` des
Projekts unter `enabledPlugins` einzutragen (Schritt 8), damit sie nur dort aktiv sind.

## 3. Abschnitt „Team“ vorschlagen

Schlage nach `vorlagen/team-abschnitt.md` einen Abschnitt für die `CLAUDE.md` vor:

- **Rollenset:** aus den Sets unter `rollensets/` des Skills `review-team`, gekürzt auf
  die Rollen, die zur Art des Projekts passen. Lieber fünf passende als zehn mögliche.
- **Beleg:** was in diesem Projekt als Beleg zählt.
- **Schreibbereiche:** je Rolle, mit den echten Ordnernamen des Projekts.
- **Prüfbefehle.**
- **Nicht anfassen:** erzeugte Dateien, gemeinsame Pfade mit anderen Repositories.

## 4. `.claude/workflow.json`

Lege die Datei nach `vorlagen/workflow.json` an. Sie ist die maschinenlesbare Seite des
Abschnitts „Team“; die Hooks des Plugins und die Eingangsprüfung lesen sie.

- `workflow`, `module`: aus Schritt 2.
- `id_muster`: regulärer Ausdruck für die IDs von Stories oder Regeln, wenn das Projekt
  kein Backlog als CSV führt (zum Beispiel `[A-Z]{2,4}-R[0-9]+`).
- `strenge`: Frage einmal, wie viel Aufwand die Teams treiben sollen: `leicht` (üblich für
  ein Projekt, das ein Mensch allein abnimmt), `standard` oder `voll`. Die Tabelle steht
  im Bauplan. Soll nur ein heikler Teil streng geprüft werden, bekommt die Phase einen
  eigenen Wert (`"abnahme": { "strenge": "voll" }`). Ohne Wunsch bleibt der Eintrag weg.
- `phasen`: Frage, welche Phasen das Projekt nicht braucht (ein Werkzeug für den
  Eigenbedarf zum Beispiel weder `erkundung` noch `pilot`) und trage sie mit `false` ein.
  Frage, ob einzelne Phasen eine bestimmte Stufe bekommen sollen; ohne Wunsch bleibt der
  Eintrag weg. Übliche Wahl: `stark` für `abnahme` und `review`, `guenstig` für
  `nachziehen`.
- `faehigkeiten`: je Phase, was außerhalb von Claude Code gebraucht wird (bei Spielen
  meist `produktion` mit Bild, Pixelgrafik, Ton; `entwicklung` mit `code-entwurf`, wenn
  ein Modell außerhalb von Claude Entwürfe schreiben soll; `abnahme` mit `zweitpruefung`,
  wenn ein Modell einer anderen Familie jeden Pull Request mitliest). Nenne Fähigkeiten, keine
  Programme; die üblichen Namen stehen in `referenz/phasen-und-katalog.md` des Bauplans.
- `anleitungen`: je Phase die Dokumente, in denen das Projekt sein Vorgehen mit diesen
  Werkzeugen schon festhält (Lessons Learned, Pipeline). Frage danach, wenn das Projekt
  schon Grafik oder Ton erzeugt hat; Abschnitte mit `#` dürfen angegeben werden.
- `pruefbefehl`: vollständige Prüfung wie in der CI.
- `messbefehl`: nur wenn Leistung ein Kriterium ist. Ein Befehl, der die Kennzahl
  ausgibt (Ladezeit, Antwortzeit, Speicher), lokal oder gegen eine Testumgebung, nie gegen
  Produktion. Ihn nutzt der Weg `leistung` in der Entwicklung und die Abnahme.
- `vor_commit`: Prüfung vor jedem Commit. Wähle einen Befehl, der in höchstens ein bis
  zwei Minuten durchläuft (Lint und schnelle Tests), sonst wird jeder Commit zur Geduldsprobe.
  Weglassen, wenn es keinen schnellen Befehl gibt.
- `backlog`, `konzept`, `kriterien`: Pfade. `kriterien` nur, wenn die Akzeptanzkriterien
  in einem Dokument statt in einer CSV stehen.
- `schreibpfade`: nur eintragen, was von den Standardwerten abweicht. `tests` für
  ungewöhnliche Testordner, `notizen` für zusätzliche Schreibziele der Prüfrollen (zum
  Beispiel eigene Prüfskripte nach einem festen Namensmuster), `umsetzer` um den Umsetzer
  auf Bereiche zu begrenzen.
- `gesperrt`: erzeugte Dateien mit dem Befehl, der sie neu erzeugt. Übernimm dafür jede
  Regel der `CLAUDE.md`, die „nie von Hand bearbeiten“ sagt.

Zeige dem Menschen nach dem Anlegen, was jetzt technisch durchgesetzt wird und was nicht
(Abschnitt „Was technisch durchgesetzt wird“ in `referenz/technik-und-projekt.md` des Bauplans).

### Katalog des Rechners

Führe `scripts/katalog.py` aus dem Skill `workflow:bauplan` aus und zeige das Ergebnis.
Der Katalog gilt für alle Projekte auf diesem Gerät und wird nicht versioniert.

- Fehlt eine Fähigkeit, die das Projekt braucht, frage, womit der Mensch sie auf diesem
  Rechner erledigt, und schlage den Eintrag vor (Vorlage:
  `katalog/rechner.beispiel.json` im Skill `bauplan`). Schreibe die Datei außerhalb des
  Projekts nur nach ausdrücklicher Zustimmung.
- Zugangsdaten gehören nie in den Katalog, nur der Name der Umgebungsvariable.
- In einer Sitzung ohne den Rechner des Menschen (Cloud) gibt es meist keinen eigenen
  Katalog. Dann gelten die Vorgaben des Plugins, und Fähigkeiten ohne Werkzeug werden zur
  Liste für den Menschen. Das ist richtig so.

## 5. Fachrolle

Frage, ob das Projekt eine Sicht braucht, die keine Rolle des Plugins abdeckt: jemand, der
gegen das Fachkonzept prüft (Controller, Produktverantwortung, Pflegeplanung, Spielleitung).
Das Modul `finanzen` bringt vier fertige Fachsichten mit (`fpa-analyst`, `finops-engineer`,
`financial-analyst`, `investment-researcher`); prüfe zuerst, ob eine davon genügt. Die
eigene Fachrolle bleibt nötig, wenn gegen ein bestimmtes Dokument des Projekts geprüft
werden soll. Wenn ja, lege `.claude/agents/<name>.md` nach `vorlagen/fachrolle.md` an. Die Rolle nennt
die Dokumente, gegen die sie prüft, mit Pfad.

## 6. Weitere automatische Prüfungen

Schreibrechte, gesperrte Pfade und die Prüfung vor dem Commit deckt das Plugin ab. Gehe
die übrigen Regeln der `CLAUDE.md` durch: Was sich als Test, Prüfskript oder CI-Schritt
prüfen lässt, ist dort verlässlicher aufgehoben als bei einer Rolle. Schlage das je Regel
vor. Für einen eigenen Hook in `.claude/settings.json` lies die aktuelle Hook-Dokumentation
von Claude Code und teste ihn einmal mit einer absichtlich fehlerhaften Änderung.

**Prüfungen des Plugins in der CI.** Biete an, `vorlagen/workflow-pruefung.yml` nach
`.github/workflows/` zu kopieren. Dann prüft bei jedem Pull Request die Maschine, was
sonst nur als Anweisung im Skill steht: geschwächte Prüfungen und schließende
Schlüsselwörter (`schwaechen.py`) und den Abgleich der Übergabe (`abgleich.py`). Den
Commit des Plugins in `PLUGIN_REF` festschreiben und das Label `schwaechung-begruendet`
im Repository anlegen; es setzt nur der Mensch. Hat das Projekt GitHub nicht, nenne die
beiden Befehle für seine CI.

**Sicherheit in der CI.** Prüfe, ob `.github/dependabot.yml` und ein Scan auf Geheimnisse
(gitleaks oder vergleichbar) vorhanden sind. Fehlt etwas, biete an:

- `vorlagen/dependabot.yml` nach `.github/dependabot.yml`, nur mit den Ökosystemen, deren
  Dateien es im Projekt gibt (Lockdateien und `.github/workflows/` nachsehen), Unterordner
  mit eigener Lockdatei unter `directories` ergänzen. Den Menschen bitten, in den
  Einstellungen des Repositorys „Dependabot security updates“ einzuschalten.
- `vorlagen/sicherheit.yml` nach `.github/workflows/sicherheit.yml` (gitleaks über die ganze
  Historie, feste Version mit Prüfsumme). Meldet der erste Lauf Funde, zeige sie dem
  Menschen: Ein echtes Geheimnis wird beim Anbieter ungültig gemacht, nicht nur gelöscht.

## 7. Graph und Rückverfolgung

Lade den Skill `workflow:graph`.

- **Rückverfolgung:** Trägt das Projekt IDs im Backlog, erzeuge `docs/rueckverfolgung.md`
  einmal und zeige die Lücken. Schlage vor, den Befehl in das Prüfskript oder die CI
  aufzunehmen.
- **Code- und Wissensgraph:** Empfiehl nach der Tabelle im Skill ein Werkzeug oder keins.
  Richte es nur nach Bestätigung ein und trage Befehl und Ausgabeordner in den Abschnitt
  „Team“ ein.

## 8. Plugin für alle Sitzungen des Projekts

Damit das Plugin auch in Sitzungen verfügbar ist, die nicht auf dem eigenen Rechner
laufen, kann das Projekt Marketplace und Plugin in `.claude/settings.json` eintragen
(`extraKnownMarketplaces`, `enabledPlugins`). Prüfe die genaue Form in der aktuellen
Dokumentation und teste es in einer frischen Sitzung. Funktioniert es in einer Umgebung
nicht, kopiere die benötigten Rollen nach `.claude/agents/` des Projekts.

Das Plugin `workflow` ist nach der Installation aus und wird je Projekt eingeschaltet; `daily`
ist immer an und kommt als Abhängigkeit mit. Die übliche Form, mit den Teil-Plugins aus
Schritt 2:

```json
{
  "extraKnownMarketplaces": {
    "seb-nsu": { "source": { "source": "github", "repo": "seb-nsu/Claude-Workflow-Plugin" } }
  },
  "enabledPlugins": { "workflow@seb-nsu": true, "workflow-spiel@seb-nsu": true }
}
```

Ein Eintrag in den Projekteinstellungen installiert nichts: Wer im Projekt mitarbeitet,
installiert die Plugins einmal selbst (`/plugin install workflow@seb-nsu`).

**Lesefreigabe für die Dateien des Plugins:** Skills und Rollen lesen Begleitdateien im
Ordner des Plugins (`referenz/`, `rollen-referenz/`, `pruefung/rueckmeldung.md`). Er liegt
außerhalb des Projekts; ohne Freigabe fragt Claude Code bei jedem Lesen nach, und in
Sitzungen ohne Oberfläche wird das Lesen abgelehnt (Probelauf 2.12.2026). Schlage dem
Menschen vor, in `.claude/settings.json` unter `permissions.allow` die Regel
`Read(~/.claude/plugins/**)` einzutragen, und trage sie nur mit seiner Zustimmung ein.

## 9. Abschluss

Nach der Bestätigung: Änderungen in einem eigenen Branch committen, Eingangsprüfung noch
einmal ausführen, Pull Request öffnen.
Nenne zum Schluss, was dem Projekt für die einzelnen Phasen noch fehlt (zum Beispiel
„kein Backlog mit Akzeptanzkriterien, `team-entwicklung` hat keine Grundlage“).

<!-- rueckmeldung:anfang (erzeugt von tools/rueckmeldung.py, nicht von Hand ändern) -->
## Rückmeldung zum Skill

Weicht `projekt-einrichten` von dem ab, was hier steht: lies `${CLAUDE_PLUGIN_ROOT}/pruefung/rueckmeldung.md`
und halte es so fest. Nach außen nur mit Zustimmung des Menschen.
<!-- rueckmeldung:ende -->
