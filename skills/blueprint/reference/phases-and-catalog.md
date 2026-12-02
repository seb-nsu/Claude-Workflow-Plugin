<!-- Begleitdatei des Skills bauplan. Der Kern steht in ../SKILL.md und gilt immer. -->

# Bauplan: Phasen und Katalog

## Drei Ebenen

| Ebene | Was | Wann |
| --- | --- | --- |
| **Rolle** | eine Rolle direkt ansprechen („lass den `pricing-analyst` …“) | eine Frage, eine zweite Meinung |
| **Team** | der Skill einer Phase startet mehrere Rollen mit Gegenprüfung | ein Ergebnis, auf das die nächste Phase baut |
| **Workflow** | die Phasen in Reihenfolge | ein Vorhaben von Anfang bis Ende |

Eine direkt angesprochene Rolle arbeitet im Einzelmodus: Sie antwortet im Gespräch, ändert
nichts und sagt am Ende, dass ihre Sicht nicht gegengeprüft ist. Die zehn Regeln gelten
für Teams.

## Workflows und Phasen

Ein Projekt wählt in `.claude/workflow.json` einen Workflow (`workflow`) und Module
(`module`). Ohne Angabe gilt `produkt`.

**Workflow `produkt`**

| Phase | Skill | Übergabe an die nächste Phase |
| --- | --- | --- |
| Erkundung | `workflow:team-erkundung` | Empfehlung weiter, Stopp oder Kurswechsel; Quellen und Annahmen mit IDs |
| Konzept | `workflow:team-konzept` | Konzept, offene Fragen |
| Backlog | `workflow:team-backlog` | Backlog, Arbeitspakete, ADRs, Startaufträge |
| Entwicklung | `/workflow:team-entwicklung` | Pull Request mit belegter Checkliste |
| Abnahme | `workflow:team-abnahme` | Abnahmebericht, Entscheidung über den Merge |
| Pilot | `/workflow:team-pilot` | Befunde echter Nutzer mit IDs |
| Stand-Review | `workflow:review-team` | Bericht, Arbeitspakete |
| Nachziehen | `workflow:nachziehen` | Lessons Learned, Vorschläge |

**Workflow `spiel`**

| Phase | Skill | Übergabe an die nächste Phase |
| --- | --- | --- |
| Design | `workflow:spiel-design` | Design-Dokument, Spezifikation mit Regel-IDs |
| Balancing | `workflow:spiel-balancing` | begründete Werte, Simulationsbericht |
| Produktion | `/workflow:spiel-produktion` | geprüfte Grafiken, Ton und Texte |
| Einbau | `/workflow:team-entwicklung` | Pull Request mit belegter Checkliste |
| Abnahme | `workflow:team-abnahme` | Abnahmebericht |
| Spieltest | `/workflow:team-pilot` | Befunde echter Spieler mit IDs |
| Stand-Review | `workflow:review-team` | Bericht, Arbeitspakete |
| Nachziehen | `workflow:nachziehen` | Lessons Learned, Vorschläge |

Etappen und Startaufträge eines Spiels schneidet `workflow:team-backlog` wie bei einem
Produkt. Eine Marktrecherche für ein Spiel läuft über `workflow:team-erkundung`.

**Module** bringen weitere Rollen in die Phasen: `ki`, `app`, `finanzen`, `godot`. Auch
jedes andere Set lässt sich als Modul zuschalten, zum Beispiel `erkundung` in einem
Spielprojekt. Die Diagramme und alle Rollen stehen in `TEAM.md` des Skills `wer`. Ein
Projekt muss nicht jede Phase durchlaufen; jede Phase kann für sich gestartet werden, wenn
ihre Eingabe vorliegt.

## Katalog und Einstellungen je Phase

Skills und Rollen nennen nie ein bestimmtes Modell oder Programm. Sie arbeiten mit
**Stufen** (wie stark soll gerechnet werden) und **Fähigkeiten** (was muss getan werden
können). Was dahintersteht, löst der Katalog auf, in drei Ebenen:

| Ebene | Ort | Inhalt |
| --- | --- | --- |
| Plugin | `katalog/standard.json` in diesem Skill | Vorgabe: Stufen `stark`, `standard`, `guenstig` |
| Rechner | `~/.claude/workflow/katalog.json` | was die Stufen auf diesem Gerät bedeuten; welche Werkzeuge es hier gibt, wie sie aufgerufen werden, was sie kosten |
| Projekt | `.claude/workflow.json` | nur Auswahl: Stufe je Phase, abgeschaltete Phasen, benötigte Fähigkeiten |

```json
"phasen": {
  "backlog":   { "stufe": "standard" },
  "abnahme":   { "stufe": "stark", "denken": true },
  "erkundung": false,
  "pilot":     false
},
"faehigkeiten": {
  "produktion": ["bild-erzeugen", "pixel-bearbeiten"]
}
```

Statt `stufe` darf ein Projekt als Kurzform `modell` und `aufwand` direkt angeben; die
direkte Angabe geht der Stufe vor.

Die Eingangsprüfung löst alles auf und gibt den Plan der Phase aus. `scripts/katalog.py`
ohne Argumente zeigt den ganzen Katalog des Rechners. Die Teamleitung hält sich an den Plan:

- **Modell und Aufwand:** bei **jedem** Start einer Rolle in dieser Phase als Parameter
  mitgeben (`model`, `effort`). Das gilt für alle Rollen der Phase, auch für
  `reality-checker`. Ohne Angabe laufen die Rollen wie die Hauptsitzung.
- **Tatsächliches Modell:** Nennt der Plan eines („tatsächlich: …“), läuft die Stufe auf
  diesem Rechner über eine Umleitung. Berichte nennen dann dieses Modell.
- **Denken:** Erweitertes Denken lässt sich nicht je Rolle schalten; Rollen erben die
  Einstellung der Sitzung. Weicht die Sitzung von der Vorgabe ab, sag das dem Menschen
  vor dem Start in einem Satz und lass ihn umstellen oder bestätigen.
- **Hauptsitzung:** Die Teamleitung selbst läuft auf dem Modell der Sitzung. Nennt der
  Plan ein anderes, weise einmal darauf hin, dass nur die Rollen umgestellt werden.
- **Ersatz:** Ist eine Stufe auf dem Rechner abgeschaltet, gilt ihre Ersatzkette. Nenne
  dem Menschen den Ersatz vor dem Start.
- **Abgeschaltete Phasen** (`false`): nicht vorschlagen, nicht darauf verweisen, nicht
  darauf warten. Ist `pilot` abgeschaltet, gilt Regel 1 der „Drei Regeln gegen bekannte Fehler“ im Kern nicht. Ist `erkundung`
  abgeschaltet, schlägt `team-konzept` sie nicht vor. Der Mensch kann eine abgeschaltete
  Phase trotzdem ausdrücklich starten; die Eingangsprüfung warnt dann nur.

Phasen laufen nie von selbst. Jede wird vom Menschen gestartet. Abschalten ändert also
nicht, was passiert, sondern worauf das Plugin hinweist und worauf es besteht.

### Fähigkeiten und Werkzeuge

Braucht eine Phase etwas außerhalb von Claude Code (ein Bild erzeugen, eine Pixelgrafik
bearbeiten, ein 3D-Modell auslesen), nennt das Projekt die Fähigkeit. Der Plan sagt je
Fähigkeit, welches Werkzeug auf diesem Rechner gilt. Für die Teamleitung gilt:

1. **Verfügbar:** Werkzeug so aufrufen, wie der Plan es nennt.
2. **Kostet Geld oder braucht Freigabe:** vor jedem Aufruf Anzahl und Kosten nennen und
   auf die Freigabe des Menschen warten. Nie mehrere kostenpflichtige Aufrufe auf eine
   einzige Freigabe hin, wenn die Anzahl nicht genannt war. Die Freigabe als Satz zum
   Abtippen anbieten („ja, 12 Bilder, höchstens 50 Credits“), nicht als Auswahlkarte:
   Nicht jede Sitzung nimmt eine Auswahl als Freigabe an. Nach dem Lauf die tatsächlichen
   Kosten neben die Schätzung stellen.
3. **In der Sitzung zu prüfen** (Werkzeug über MCP): nachsehen, ob der genannte Server
   verbunden ist. Wenn nicht, gilt Punkt 4.
4. **Nicht verfügbar oder Sache des Menschen:** nicht scheitern und nichts nachbauen.
   Die Schritte als Liste ausgeben (was, womit, mit welchen Maßen und Prompts, wohin die
   Datei gehört) und auf das Ergebnis warten.

Werkzeuge ruft die Teamleitung oder der `umsetzer` auf. Prüfrollen erzeugen und ändern
nichts.

**Vier Zustände, die nicht dasselbe sind.** Notizen und Berichte halten je Werkzeug fest,
welcher Zustand erreicht wurde: `ausgewählt` (im Plan genannt), `verfügbar` (auf diesem
Rechner vorhanden und erreichbar), `geladen` (Anleitung gelesen oder Server verbunden),
`ausgeführt` (Aufruf gelaufen, Ergebnis liegt als Datei vor). Nur `ausgeführt` ist ein
Beleg. Ein Werkzeug, das fehlte, wird nie als benutzt gemeldet; ein Ersatz von Hand heißt
Ersatz.

**Namen der Fähigkeiten.** Projekt und Katalog müssen dieselben Namen verwenden. Üblich sind:

| Fähigkeit | bedeutet |
| --- | --- |
| `bild-erzeugen` | Bild aus Prompt und Vorlage (Konzeptblatt, Posenbogen, Hintergrund) |
| `bild-bearbeiten` | vorhandenes Bild ändern: Variante, Ausschnitt ersetzen, verbreitern |
| `3d-modell` | 3D-Modell aus einem Bild |
| `3d-rig` | Skelett für ein 3D-Modell |
| `bewegung-3d` | Bewegung für ein Rig, aus einer Bibliothek oder nach Text |
| `3d-auslesen` | Clip abspielen, Winkel je Knochen und Zeitpunkt auslesen |
| `3d-rendern` | Ansicht eines Modells oder Clips als Bild rendern |
| `pixel-bearbeiten` | Pixelgrafik ausschneiden, übermalen, umfärben, Palette anwenden |
| `sprite-export` | Einzelbilder zu Sprite-Sheets und Animationen zusammensetzen |
| `code-entwurf` | Code-Entwurf von einem Modell außerhalb von Claude |
| `zweitpruefung` | lesende Prüfung eines Diffs durch ein Modell einer anderen Familie (Skill `team-abnahme`) |

**Entwürfe von außen.** Was ein Werkzeug mit der Fähigkeit `code-entwurf` liefert, ist ein
Entwurf, kein Ergebnis. Er landet nur in einem eigenen Ordner unter dem Notizordner des
Laufs, nie direkt im Quellbaum. Übernommen wird er ausschließlich von einer Rolle, die in
Claude Code läuft (Teamleitung oder `umsetzer`): jede Datei lesen, verstehen, gegen die
Regeln der `CLAUDE.md` prüfen, korrigieren, dann gelten Tests und Prüfrollen wie für jeden
anderen Code. Hooks und Schreibrechte greifen so bei der Übernahme. Das ist kein zweiter
Ausführer (siehe unten), sondern ein Werkzeug wie ein Bildgenerator.

**Vorgehen des Projekts.** Hat ein Projekt sein Vorgehen mit den Werkzeugen schon
festgehalten (Lessons Learned, Pipeline-Dokument), nennt es diese Dateien je Phase unter
`anleitungen` in `.claude/workflow.json`. Die Eingangsprüfung zeigt sie an; sie werden vor
dem ersten Schritt gelesen und gehen den allgemeinen Abläufen der Skills vor.

### Ausführer

Jede Stufe hat einen Ausführer. Eingebaut ist `claude`: Rollen laufen als Unteragenten in
Claude Code, Hooks und Schreibrechte gelten. Ein weiterer Ausführer (ein anderes
Agenten-Programm) braucht einen Adapter mit festem Vertrag: Eingabe ist der gemeinsame
Auftrag als Datei, Ausgabe sind Notizdatei und Diff in einem eigenen Arbeitsordner, und
weil Hooks dort nicht greifen, wird der Diff vor der Übernahme gegen den Schreibbereich
geprüft. Solange es keinen Adapter gibt, lehnt der Katalog andere Ausführer ab.
