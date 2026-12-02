# Rollenset: Web-Anwendung (Python oder TypeScript)

**Stand: noch nicht in einem echten Review erprobt.**

| Rolle | Kürzel | Sicht | Wann |
| --- | --- | --- | --- |
| `leitplanken-pruefer` | LP | Regeln der `CLAUDE.md` | immer |
| `code-reviewer` | CR | Korrektheit, Lesbarkeit, Fehlerbehandlung | immer |
| `backend-architect` | BA | Schnitt, Schnittstellen, Datenfluss | ab mittlerer Größe |
| `database-optimizer` | DB | Datenmodell, Abfragen, Migrationen | bei eigener Datenbank |
| `appsec-engineer` | SE | Rechte, Eingaben, Geheimnisse, Abhängigkeiten | bei Anmeldung, Mandanten, API |
| `privacy-engineer` | DS | Personendaten, Löschung, Protokolle | bei Personendaten |
| `accessibility-auditor` | AC | Bedienbarkeit, WCAG | bei Oberfläche |
| `api-tester` | AT | Verträge, Fehlerfälle | bei API |
| `ux-researcher` | UX | Aufgabenfluss je Persona | bei Oberfläche |
| `ai-generated-code-auditor` | KA | Geheimnisse, Zeilenrechte, Prompt-Injection | bei Supabase, bei KI-Funktionen |
| `test-automation-engineer` | TM | Ende-zu-Ende-Tests | bei Playwright oder Cypress |
| `ui-finish-gate-reviewer` | UF | Zustände der Oberfläche, Beliebigkeit | bei Oberfläche |
| `frontend-developer` | FE | Komponenten, Zustand, Datenfluss, Bundle-Größe | bei eigenem Frontend-Code |
| `persona-walkthrough` | PW | Durchgang je Persona (Hypothesen) | wenn Personas und Aufgaben vorliegen |
| `codebase-archaeologist` | AR | Abweichungen zwischen Doku und Code | Stand-Review |
| `secrets-credential-engineer` | SC | Geheimnisse in Code und Historie | vor einer Veröffentlichung |
| `workflow-optimizer` | WF | Entwicklungs-Workflow | Stand-Review |
| `evidence-collector` | BE | Belege zu jedem Fund | immer |
| `reality-checker` | RC | prüft den fertigen Bericht | immer |

Aus den Modulen, wenn zugeschaltet:

| Modul | Rollen |
| --- | --- |
| ki | `prompt-engineer`, `rag-pipeline-engineer`, `model-qa`, `multi-agent-systems-architect`, `mcp-builder` |
| app | `mobile-app-builder`, `mobile-release-engineer`, `desktop-app-engineer` |
| finanzen | `fpa-analyst`, `finops-engineer`, `financial-analyst`, `investment-researcher` |
| betrieb | `performance-benchmarker`, `devops-automator`, `sre`, `database-reliability-engineer`, `incident-response-commander` |

Ebenfalls aus Modulen: `data-engineer` (ki) bei Datenpipelines, `payments-billing-engineer`
(finanzen), sobald das Produkt Geld annimmt.

Dazu je Projekt eine eigene Fachrolle unter `.claude/agents/`, die gegen das Fachkonzept
prüft (zum Beispiel Controller, Produktverantwortung). Vorlage im Skill
`projekt-einrichten`.

Für ein volles Review reichen meist fünf bis sechs Fachrollen. Welche, steht im Abschnitt
„Team“ der `CLAUDE.md` des Projekts.

**Beleg:** fehlschlagender oder grüner Test, Ergebnis einer Abfrage als Datei, Aufnahme
aus dem Browser, Datei mit Zeile, Stelle im Pflichtenheft oder ADR.

**Gemeinsame Belege vor dem Start:** Testlauf mit Abdeckung, Ausgabe von Lint und
Typprüfung, Aufnahmen aller Seiten je Rolle des Rechtemodells, Diff seit dem letzten
Review, Rückverfolgung der Story-IDs.

**Kategorien:** Fachlogik, Rechte, Sicherheit, Datenschutz, Daten, Schnittstelle,
Oberfläche, Barrierefreiheit, Betrieb, Tests, Dokumentation, Workflow, Sonstiges.
