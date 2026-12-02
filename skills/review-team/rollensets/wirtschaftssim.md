# Rollenset: Wirtschaftssimulation und Mods

Workflow `spiel`. **Stand: noch nicht in einem echten Review erprobt.** Gedacht für Spiele
mit Spezifikation in Regel-IDs, Datenblatt und Simulationsläufen, auch als Mod für ein
fremdes Spiel.

| Rolle | Kürzel | Sicht | Wann |
| --- | --- | --- | --- |
| `game-designer` | GD | Systeme, Kernschleife, dominante Strategien | immer |
| `economy-designer` | EC | Quellen und Senken, Begründung der Werte | immer |
| `statistician` | ST | Aussagekraft der Simulationsläufe | bei Balancing-Fragen |
| `leitplanken-pruefer` | LP | Regeln der `CLAUDE.md` (Determinismus, Werte nur in Konfiguration, Regel-IDs) | immer |
| `code-reviewer` | CR | Korrektheit, Trennung von Logik und Darstellung | immer |
| `narrative-designer` | ND | Spieltexte, Ton | bei vielen Texten |
| `historian` | HI | Epochen, Technikgeschichte | bei historischem Rahmen |
| `game-audio-engineer` | AU | Ton | wenn das Spiel Ton hat |
| `desktop-app-engineer` | DE | Electron oder Tauri (Modul `app`) | bei Desktop-Ausgabe |
| `codebase-archaeologist` | AR | Spezifikation gegen Code | Stand-Review |
| `workflow-optimizer` | WF | Entwicklungs-Workflow | Stand-Review |
| `evidence-collector` | BE | Belege zu jedem Fund | immer |
| `reality-checker` | RC | prüft den fertigen Bericht | immer |

Für einen Mod gibt es im Plugin keine Rolle, die das fremde Spiel kennt (Einstiegspunkte,
Versionsprüfung, Verträglichkeit mit anderen Mods). Das gehört in eine eigene Fachrolle
des Projekts.

**Beleg:** Regel-ID mit Fundstelle in der Spezifikation, Simulationsergebnis mit Seed und
Befehl, Golden-Test, Datei mit Zeile, Aufnahme aus dem Spiel.

**Gemeinsame Belege vor dem Start:** Simulationsläufe über die volle Spielzeit je
Spielertyp, Testlauf, Rückverfolgung der Regel-IDs (`id_muster`).

**Kategorien:** Regel, Balancing, Wirtschaft, Fortschritt, Bedienung, Texte, Technik,
Leistung, Ton, Dokumentation, Workflow, Sonstiges.
