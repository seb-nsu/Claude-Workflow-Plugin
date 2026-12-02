# Team

<!-- Erzeugt von tools/team_uebersicht.py aus agents/*.md und plugins/workflow-*/agents/*.md. Nicht von Hand bearbeiten. -->

65 Rollen in zwei Workflows und 5 Modulen. Jede Rolle lässt sich auf drei
Ebenen nutzen: einzeln ansprechen („lass den `pricing-analyst` …“), über den Team-Skill
einer Phase oder im ganzen Workflow. Welchen Workflow und welche Module ein Projekt
nutzt, steht in seiner `.claude/workflow.json` (`workflow`, `module`).

## Workflow `produkt`: Produktentwicklung

Durchgezogene Pfeile sind Übergaben, gestrichelte Rückwege. In jedem Kasten stehen
der Skill der Phase und die Kernrollen; Rollen aus Modulen kommen je Projekt dazu.

```mermaid
flowchart TB
  erkundung["ERKUNDUNG<br/>/workflow:team-erkundung<br/>———<br/>business-strategist<br/>data-privacy-officer<br/>kaeufer<br/>pricing-analyst<br/>product-manager<br/>reality-checker<br/>research-synthesist<br/>trend-researcher"]
  konzept["KONZEPT<br/>/workflow:team-konzept<br/>———<br/>appsec-engineer<br/>data-privacy-officer<br/>master-plan-architect<br/>privacy-engineer<br/>product-manager<br/>reality-checker<br/>research-synthesist<br/>software-architect<br/>trend-researcher<br/>ux-researcher"]
  backlog["BACKLOG<br/>/workflow:team-backlog<br/>———<br/>appsec-engineer<br/>master-plan-architect<br/>privacy-engineer<br/>product-manager<br/>project-manager-senior<br/>reality-checker<br/>software-architect<br/>sprint-prioritizer<br/>testautor"]
  entwicklung["ENTWICKLUNG<br/>/workflow:team-entwicklung<br/>———<br/>doku-nachzieher<br/>leitplanken-pruefer<br/>reality-checker<br/>testautor<br/>umsetzer"]
  abnahme["ABNAHME<br/>/workflow:team-abnahme<br/>———<br/>accessibility-auditor<br/>ai-generated-code-auditor<br/>api-tester<br/>appsec-engineer<br/>code-reviewer<br/>database-optimizer<br/>evidence-collector<br/>frontend-developer<br/>leitplanken-pruefer<br/>minimal-change-engineer<br/>reality-checker<br/>test-automation-engineer<br/>ui-finish-gate-reviewer"]
  pilot["PILOT<br/>/workflow:team-pilot<br/>———<br/>evidence-collector<br/>feedback-synthesizer<br/>persona-walkthrough<br/>reality-checker<br/>ux-researcher"]
  review["STAND-REVIEW<br/>/workflow:review-team<br/>———<br/>accessibility-auditor<br/>ai-generated-code-auditor<br/>api-tester<br/>appsec-engineer<br/>backend-architect<br/>code-reviewer<br/>codebase-archaeologist<br/>database-optimizer<br/>evidence-collector<br/>frontend-developer<br/>persona-walkthrough<br/>privacy-engineer<br/>reality-checker<br/>secrets-credential-engineer<br/>software-architect<br/>test-automation-engineer<br/>ui-finish-gate-reviewer<br/>ux-researcher<br/>workflow-optimizer"]
  nachziehen["NACHZIEHEN<br/>/workflow:nachziehen<br/>———<br/>codebase-archaeologist<br/>doku-nachzieher<br/>feedback-synthesizer<br/>secrets-credential-engineer<br/>workflow-optimizer"]
  erkundung -->|"Empfehlung: weiter, Stopp oder Kurswechsel"| konzept
  konzept -->|"Konzept, offene Fragen"| backlog
  backlog -->|"Backlog, Arbeitspakete, Startauftrag"| entwicklung
  entwicklung -->|"Pull Request mit Checkliste"| abnahme
  abnahme -->|"Abnahmebericht, Merge"| pilot
  pilot -->|"Befunde echter Nutzer"| review
  review -->|"Bericht, Arbeitspakete"| nachziehen
  abnahme -.->|"nicht abgenommen"| entwicklung
  pilot -.->|"Befunde ändern das nächste Release"| backlog
  review -.->|"Arbeitspakete"| entwicklung
  nachziehen -.->|"Lessons Learned"| erkundung
```

### Kernrollen (35)

| Rolle | Kürzel | Phasen | Wofür | Schreibt | Quelle |
| --- | --- | --- | --- | --- | --- |
| `evidence-collector` | BE | abnahme, pilot, review | Prüft jeden Fund der anderen Rollen gegen Beleg und Quelle und nimmt fehlende Belege auf. Einsatz in jedem Review und jeder Abnahme, nach den Fachrollen. | nur Notizdatei und Belege | agency-agents/testing/testing-evidence-collector.md |
| `reality-checker` | RC | erkundung, konzept, backlog, entwicklung, abnahme, pilot, review, design, balancing, produktion | Prüft als Letzter das fertige Ergebnis eines Teams kritisch: kein Fund ohne Beleg, Zählungen und Querverweise stimmen, nichts übertrieben oder geschönt. Einsatz am Ende jeder Phase. | nur Notizdatei und Belege | agency-agents/testing/testing-reality-checker.md |
| `workflow-optimizer` | WF | review, nachziehen | Prüft den Entwicklungsablauf: Engpässe, doppelte Arbeit, fehlende Prüfungen, Vorschläge für Lessons Learned. Einsatz im Stand-Review und beim Nachziehen. | nur Notizdatei und Belege | agency-agents/testing/testing-workflow-optimizer.md |
| `project-manager-senior` | PJ | backlog | Sicht auf realistischen Umfang, also Aufgaben nur aus der Spezifikation, nichts hinzugedichtet, Luxus gestrichen. Einsatz im Backlog gegen wachsenden Umfang. | nur Notizdatei und Belege | agency-agents/project-management/project-manager-senior.md |
| `sprint-prioritizer` | SP | backlog | Sicht auf Reihenfolge, Abhängigkeiten, Aufwand und Schnitt der Stories in Releases. Einsatz im Backlog. | nur Notizdatei und Belege | agency-agents/product/product-sprint-prioritizer.md |
| `doku-nachzieher` | DN | entwicklung, nachziehen | Zieht nach einer Umsetzung die Dokumentation nach (Status im Backlog, CHANGELOG, ADRs, Runbooks, offene Fragen, Lessons Learned). Einsatz am Ende eines Arbeitspakets und beim Nachziehen. Schreibt nur Dokumentation. | nur Dokumentation | eigen |
| `leitplanken-pruefer` | LP | entwicklung, abnahme | Prüft einen Diff oder Pull Request gegen die Regeln der CLAUDE.md des Projekts und nennt jede Abweichung mit Datei und Zeile. Einsatz in Entwicklung und Abnahme. Ändert nichts am Projekt. | nur Notizdatei | eigen |
| `testautor` | TE | backlog, entwicklung | Schreibt Tests und Golden Cases aus den Akzeptanzkriterien, bevor es die Implementierung gibt. Einsatz zu Beginn jedes Arbeitspakets in der Entwicklung. Schreibt nur im Testordner. | nur Tests und Testdaten | eigen |
| `umsetzer` | UM | entwicklung | Setzt eine Scheibe eines Arbeitspakets im zugewiesenen Bereich um, bis die vorhandenen Tests grün sind. Einsatz in der Entwicklung, nachdem der Testautor die Tests geschrieben hat. Schreibt nur im zugewiesenen Modulbereich. | nur zugewiesener Modulbereich | eigen |
| `business-strategist` | BS | erkundung | Sicht auf Geschäftsmodell, Wettbewerbsposition und Markteintritt, mit ausdrücklichen Verzichtsentscheidungen. Einsatz in der Erkundung einer Idee. | nur Notizdatei und Belege | agency-agents/specialized/business-strategist.md |
| `data-privacy-officer` | DP | erkundung, konzept | Sicht des Datenschutzes nach DSGVO, also Rechtsgrundlage, Datensparsamkeit, Folgenabschätzung und Auftragsverarbeitung. Einsatz in Erkundung und Konzept bei Personendaten. | nur Notizdatei und Belege | agency-agents/specialized/data-privacy-officer.md |
| `kaeufer` | KF | erkundung | Spielt im simulierten Käuferpanel genau einen Käufer nach einem festen Auftrag und schreibt eine Antwortdatei. Einsatz nur über das Käuferpanel der Erkundung, nie einzeln für eine Einschätzung. | nur die eigene Antwortdatei des Panels | eigen |
| `pricing-analyst` | PA | erkundung | Sicht auf Preis und Marge mit Kosten, Wettbewerbspreisen und Kundennutzen, immer mit Rechenweg. Einsatz in der Erkundung und bei Preisfragen. | nur Notizdatei und Belege | agency-agents/specialized/specialized-pricing-analyst.md |
| `research-synthesist` | RS | erkundung, konzept | Prüft Quellen bis zur Primärquelle, bewertet ihr Gewicht und fasst Widersprüche ehrlich zusammen. Einsatz in Erkundung und Konzept, wenn Aussagen auf Recherche beruhen. | nur Notizdatei und Belege | agency-agents/research/research-synthesist.md |
| `master-plan-architect` | MP | konzept, backlog | Plankritiker, der ein Konzept oder einen Umsetzungsplan gegen den echten Stand des Projekts prüft und mindestens drei Schwachstellen benennt. Einsatz im Konzept und im Konzept-Review. Führt keinen Code aus. | nur Notizdatei und Belege | agency-agents/specialized/specialized-master-plan-architect.md |
| `product-manager` | PM | erkundung, konzept, backlog | Sicht des Produkts, also Problem, Zielgruppe, Nutzen, Umfang und Abgrenzung. Einsatz in Konzept und Backlog. | nur Notizdatei und Belege | agency-agents/product/product-manager.md |
| `software-architect` | SA | konzept, backlog, review | Sicht auf Machbarkeit, Architektur, Schnitt in Arbeitspakete und Architekturentscheidungen. Einsatz in Konzept, Backlog und Review. | nur Notizdatei und Belege | agency-agents/engineering/engineering-software-architect.md |
| `trend-researcher` | TR | erkundung, konzept | Sicht auf Markt und Wettbewerb mit Quellen zu vergleichbaren Lösungen und Trends. Einsatz im Konzept. | nur Notizdatei und Belege | agency-agents/product/product-trend-researcher.md |
| `codebase-archaeologist` | AR | review, nachziehen | Findet stille Abweichungen in Code, der über viele KI-Sitzungen entstanden ist, also Doku gegen Code, toter Code, fast gleiche Bezeichner und überholte Annahmen. Einsatz im Stand-Review und beim Nachziehen. | nur Notizdatei und Belege | agency-agents/specialized/specialized-codebase-archaeologist.md |
| `secrets-credential-engineer` | SC | review, nachziehen | Sucht Geheimnisse und Zugangsdaten in Code, Konfiguration und Git-Historie und sagt, was beim Anbieter zu erneuern ist. Einsatz vor einer Veröffentlichung und im Review. | nur Notizdatei und Belege | agency-agents/security/security-secrets-credential-engineer.md |
| `feedback-synthesizer` | FS | pilot, nachziehen | Wertet Rückmeldungen echter Nutzer oder Spieler aus, bündelt sie zu Befunden mit Häufigkeit und ordnet sie Stories zu. Einsatz nach einem Nutzertest oder Spieltest. | nur Notizdatei und Belege | agency-agents/product/product-feedback-synthesizer.md |
| `persona-walkthrough` | PW | pilot, review | Geht eine Oberfläche oder ein Spiel aus Sicht einer fest beschriebenen Persona Schritt für Schritt durch und trennt deren Gedanken von der Einordnung. Einsatz vor einem Nutzertest oder Spieltest, um offensichtliche Hürden vorab zu finden. | nur Notizdatei und Belege | agency-agents/design/design-persona-walkthrough.md |
| `ai-generated-code-auditor` | KA | abnahme, review | Sucht die typischen Fehler von KI-geschriebenem Code, also Geheimnisse im Quelltext, fehlende oder löchrige Zeilenrechte und Prompt-Injection. Einsatz in Abnahme und Review, besonders bei Supabase und bei KI-Funktionen. | nur Notizdatei und Belege | agency-agents/security/security-ai-generated-code-auditor.md |
| `minimal-change-engineer` | MC | abnahme | Prüft einen Diff auf Umfang, also ob nur geändert wurde, was die Aufgabe verlangt, ohne Umbauten und Zusatzfunktionen nebenbei. Einsatz in der Abnahme. | nur Notizdatei und Belege | agency-agents/engineering/engineering-minimal-change-engineer.md |
| `accessibility-auditor` | AC | abnahme, review | Sicht auf Barrierefreiheit nach WCAG, Tastaturbedienung und Kontraste. Einsatz in Abnahme und Review, wenn Oberfläche betroffen ist. | nur Notizdatei und Belege | agency-agents/testing/testing-accessibility-auditor.md |
| `api-tester` | AT | abnahme, review | Sicht auf Schnittstellen, also Verträge, Fehlerfälle, Rechteprüfung und Grenzwerte. Einsatz in Abnahme und Review von Anwendungen mit API. | nur Notizdatei und Belege | agency-agents/testing/testing-api-tester.md |
| `appsec-engineer` | SE | konzept, backlog, abnahme, review | Sicht auf Sicherheit, also Rechte, Eingaben, Geheimnisse, Abhängigkeiten und Bedrohungsmodell. Einsatz in Konzept, Backlog, Abnahme und Review. | nur Notizdatei und Belege | agency-agents/security/security-appsec-engineer.md |
| `backend-architect` | BA | review | Sicht auf Schnitt der Module, Schnittstellen und Datenfluss im Backend. Einsatz im Review von Web-Anwendungen. | nur Notizdatei und Belege | agency-agents/engineering/engineering-backend-architect.md |
| `code-reviewer` | CR | abnahme, review | Sicht auf Korrektheit, Lesbarkeit, Fehlerbehandlung und Struktur von Code. Einsatz in Abnahme und Review von Software. | nur Notizdatei und Belege | agency-agents/engineering/engineering-code-reviewer.md |
| `database-optimizer` | DB | abnahme, review | Sicht auf Datenmodell, Abfragen, Indizes und Migrationen. Einsatz in Abnahme und Review, wenn Schema oder Abfragen betroffen sind. | nur Notizdatei und Belege | agency-agents/engineering/engineering-database-optimizer.md |
| `frontend-developer` | FE | abnahme, review | Sicht auf Frontend-Code, also Aufbau der Komponenten, Zustand und Datenfluss, Bundle-Größe und Ladeverhalten. Einsatz in Abnahme und Review von Web-Anwendungen mit eigener Oberfläche. | nur Notizdatei und Belege | agency-agents/engineering/engineering-frontend-developer.md |
| `privacy-engineer` | DS | konzept, backlog, review | Sicht auf Datenschutz, also Personendaten, Zweckbindung, Löschung und Protokolle. Einsatz in Konzept, Backlog und Review bei Anwendungen mit Personendaten. | nur Notizdatei und Belege | agency-agents/engineering/engineering-privacy-engineer.md |
| `test-automation-engineer` | TM | abnahme, review | Sicht auf Ende-zu-Ende-Tests mit Playwright, also stabile Selektoren, eigene Testdaten, keine festen Wartezeiten. Einsatz in Abnahme und Review von Web-Anwendungen. | nur Notizdatei und Belege | agency-agents/testing/testing-test-automation-engineer.md |
| `ui-finish-gate-reviewer` | UF | abnahme, review | Prüft, ob eine Oberfläche beliebig und austauschbar wirkt, und verlangt Lade-, Leer-, Fehler- und Fokuszustände. Einsatz in Abnahme und Review bei neuer Oberfläche. | nur Notizdatei und Belege | agency-agents/design/design-ui-finish-gate-reviewer.md |
| `ux-researcher` | UX | konzept, pilot, review | Sicht der Nutzer, also Aufgabenfluss je Persona, Verständlichkeit und Hürden. Einsatz in Konzept und Review. | nur Notizdatei und Belege | agency-agents/design/design-ux-researcher.md |

## Workflow `spiel`: Spieleentwicklung

Durchgezogene Pfeile sind Übergaben, gestrichelte Rückwege. In jedem Kasten stehen
der Skill der Phase und die Kernrollen; Rollen aus Modulen kommen je Projekt dazu.

```mermaid
flowchart TB
  design["DESIGN<br/>/workflow:spiel-design<br/>———<br/>economy-designer<br/>game-designer<br/>historian<br/>level-designer<br/>narrative-designer<br/>narratologist<br/>reality-checker"]
  balancing["BALANCING<br/>/workflow:spiel-balancing<br/>———<br/>economy-designer<br/>game-designer<br/>reality-checker<br/>statistician"]
  produktion["PRODUKTION<br/>/workflow:spiel-produktion<br/>———<br/>game-audio-engineer<br/>image-prompt-engineer<br/>reality-checker<br/>technical-artist"]
  entwicklung["EINBAU<br/>/workflow:team-entwicklung<br/>———<br/>doku-nachzieher<br/>leitplanken-pruefer<br/>reality-checker<br/>testautor<br/>umsetzer"]
  abnahme["ABNAHME<br/>/workflow:team-abnahme<br/>———<br/>ai-generated-code-auditor<br/>code-reviewer<br/>evidence-collector<br/>godot-gameplay-scripter<br/>leitplanken-pruefer<br/>minimal-change-engineer<br/>reality-checker"]
  pilot["SPIELTEST<br/>/workflow:team-pilot<br/>———<br/>evidence-collector<br/>feedback-synthesizer<br/>persona-walkthrough<br/>reality-checker<br/>statistician"]
  review["STAND-REVIEW<br/>/workflow:review-team<br/>———<br/>ai-generated-code-auditor<br/>code-reviewer<br/>codebase-archaeologist<br/>economy-designer<br/>evidence-collector<br/>game-audio-engineer<br/>game-designer<br/>godot-gameplay-scripter<br/>historian<br/>image-prompt-engineer<br/>level-designer<br/>narrative-designer<br/>narratologist<br/>persona-walkthrough<br/>reality-checker<br/>secrets-credential-engineer<br/>software-architect<br/>technical-artist<br/>workflow-optimizer"]
  nachziehen["NACHZIEHEN<br/>/workflow:nachziehen<br/>———<br/>codebase-archaeologist<br/>doku-nachzieher<br/>feedback-synthesizer<br/>secrets-credential-engineer<br/>workflow-optimizer"]
  design -->|"Design-Dokument, Spezifikation mit Regel-IDs"| balancing
  balancing -->|"Begründete Startwerte, Simulationsbericht"| produktion
  produktion -->|"Geprüfte Grafiken, Ton, Texte"| entwicklung
  entwicklung -->|"Pull Request mit Checkliste"| abnahme
  abnahme -->|"Abnahmebericht, Merge"| pilot
  pilot -->|"Befunde echter Spieler"| review
  review -->|"Bericht, Arbeitspakete"| nachziehen
  abnahme -.->|"nicht abgenommen"| entwicklung
  pilot -.->|"Werte nachstellen"| balancing
  review -.->|"Arbeitspakete"| entwicklung
  nachziehen -.->|"Lessons Learned"| design
```

### Kernrollen (28)

Rollen aus dem Teil-Plugin `workflow-spiel` (installieren mit `/plugin install workflow-spiel@seb-nsu`) heißen `workflow-spiel:<rolle>`, die übrigen `workflow:<rolle>`.

| Rolle | Kürzel | Phasen | Wofür | Schreibt | Quelle |
| --- | --- | --- | --- | --- | --- |
| `evidence-collector` | BE | abnahme, pilot, review | Prüft jeden Fund der anderen Rollen gegen Beleg und Quelle und nimmt fehlende Belege auf. Einsatz in jedem Review und jeder Abnahme, nach den Fachrollen. | nur Notizdatei und Belege | agency-agents/testing/testing-evidence-collector.md |
| `reality-checker` | RC | erkundung, konzept, backlog, entwicklung, abnahme, pilot, review, design, balancing, produktion | Prüft als Letzter das fertige Ergebnis eines Teams kritisch: kein Fund ohne Beleg, Zählungen und Querverweise stimmen, nichts übertrieben oder geschönt. Einsatz am Ende jeder Phase. | nur Notizdatei und Belege | agency-agents/testing/testing-reality-checker.md |
| `workflow-optimizer` | WF | review, nachziehen | Prüft den Entwicklungsablauf: Engpässe, doppelte Arbeit, fehlende Prüfungen, Vorschläge für Lessons Learned. Einsatz im Stand-Review und beim Nachziehen. | nur Notizdatei und Belege | agency-agents/testing/testing-workflow-optimizer.md |
| `project-manager-senior` | PJ | backlog | Sicht auf realistischen Umfang, also Aufgaben nur aus der Spezifikation, nichts hinzugedichtet, Luxus gestrichen. Einsatz im Backlog gegen wachsenden Umfang. | nur Notizdatei und Belege | agency-agents/project-management/project-manager-senior.md |
| `doku-nachzieher` | DN | entwicklung, nachziehen | Zieht nach einer Umsetzung die Dokumentation nach (Status im Backlog, CHANGELOG, ADRs, Runbooks, offene Fragen, Lessons Learned). Einsatz am Ende eines Arbeitspakets und beim Nachziehen. Schreibt nur Dokumentation. | nur Dokumentation | eigen |
| `leitplanken-pruefer` | LP | entwicklung, abnahme | Prüft einen Diff oder Pull Request gegen die Regeln der CLAUDE.md des Projekts und nennt jede Abweichung mit Datei und Zeile. Einsatz in Entwicklung und Abnahme. Ändert nichts am Projekt. | nur Notizdatei | eigen |
| `testautor` | TE | backlog, entwicklung | Schreibt Tests und Golden Cases aus den Akzeptanzkriterien, bevor es die Implementierung gibt. Einsatz zu Beginn jedes Arbeitspakets in der Entwicklung. Schreibt nur im Testordner. | nur Tests und Testdaten | eigen |
| `umsetzer` | UM | entwicklung | Setzt eine Scheibe eines Arbeitspakets im zugewiesenen Bereich um, bis die vorhandenen Tests grün sind. Einsatz in der Entwicklung, nachdem der Testautor die Tests geschrieben hat. Schreibt nur im zugewiesenen Modulbereich. | nur zugewiesener Modulbereich | eigen |
| `godot-gameplay-scripter` | GS | abnahme, review | Sicht auf Szenenaufbau, Hotspots, Z-Sortierung und Trigger in Godot-Projekten. Einsatz im Review von Godot-Spielen. | nur Notizdatei und Belege | agency-agents/game-development/godot/godot-gameplay-scripter.md |
| `master-plan-architect` | MP | konzept, backlog | Plankritiker, der ein Konzept oder einen Umsetzungsplan gegen den echten Stand des Projekts prüft und mindestens drei Schwachstellen benennt. Einsatz im Konzept und im Konzept-Review. Führt keinen Code aus. | nur Notizdatei und Belege | agency-agents/specialized/specialized-master-plan-architect.md |
| `software-architect` | SA | konzept, backlog, review | Sicht auf Machbarkeit, Architektur, Schnitt in Arbeitspakete und Architekturentscheidungen. Einsatz in Konzept, Backlog und Review. | nur Notizdatei und Belege | agency-agents/engineering/engineering-software-architect.md |
| `codebase-archaeologist` | AR | review, nachziehen | Findet stille Abweichungen in Code, der über viele KI-Sitzungen entstanden ist, also Doku gegen Code, toter Code, fast gleiche Bezeichner und überholte Annahmen. Einsatz im Stand-Review und beim Nachziehen. | nur Notizdatei und Belege | agency-agents/specialized/specialized-codebase-archaeologist.md |
| `secrets-credential-engineer` | SC | review, nachziehen | Sucht Geheimnisse und Zugangsdaten in Code, Konfiguration und Git-Historie und sagt, was beim Anbieter zu erneuern ist. Einsatz vor einer Veröffentlichung und im Review. | nur Notizdatei und Belege | agency-agents/security/security-secrets-credential-engineer.md |
| `feedback-synthesizer` | FS | pilot, nachziehen | Wertet Rückmeldungen echter Nutzer oder Spieler aus, bündelt sie zu Befunden mit Häufigkeit und ordnet sie Stories zu. Einsatz nach einem Nutzertest oder Spieltest. | nur Notizdatei und Belege | agency-agents/product/product-feedback-synthesizer.md |
| `persona-walkthrough` | PW | pilot, review | Geht eine Oberfläche oder ein Spiel aus Sicht einer fest beschriebenen Persona Schritt für Schritt durch und trennt deren Gedanken von der Einordnung. Einsatz vor einem Nutzertest oder Spieltest, um offensichtliche Hürden vorab zu finden. | nur Notizdatei und Belege | agency-agents/design/design-persona-walkthrough.md |
| `ai-generated-code-auditor` | KA | abnahme, review | Sucht die typischen Fehler von KI-geschriebenem Code, also Geheimnisse im Quelltext, fehlende oder löchrige Zeilenrechte und Prompt-Injection. Einsatz in Abnahme und Review, besonders bei Supabase und bei KI-Funktionen. | nur Notizdatei und Belege | agency-agents/security/security-ai-generated-code-auditor.md |
| `minimal-change-engineer` | MC | abnahme | Prüft einen Diff auf Umfang, also ob nur geändert wurde, was die Aufgabe verlangt, ohne Umbauten und Zusatzfunktionen nebenbei. Einsatz in der Abnahme. | nur Notizdatei und Belege | agency-agents/engineering/engineering-minimal-change-engineer.md |
| `economy-designer` | EC | design, balancing, review | Sicht auf die Spielwirtschaft, also Quellen und Senken jeder Währung, Begründung jedes Werts und Simulation verschiedener Spielertypen. Einsatz im Balancing von Wirtschaftssimulationen. | nur Notizdatei und Belege | agency-agents/game-development/economy-designer.md |
| `game-audio-engineer` | AU | produktion, review | Sicht auf Ton im Spiel, also Geräusche als Rückmeldung zum Spielzustand, Musikwechsel, einheitliche Lautstärke und Benennung. Einsatz in der Produktion und im Review, sobald ein Spiel Ton hat oder plant. | nur Notizdatei und Belege | agency-agents/game-development/game-audio-engineer.md |
| `game-designer` | GD | design, balancing, review | Sicht auf Rätsel-Logik, Fairness und Hinweise eines Spiels. Einsatz im Review von Spielen. | nur Notizdatei und Belege | agency-agents/game-development/game-designer.md |
| `historian` | HI | design, review | Prüft historische Schauplätze, Epochen und Anspielungen auf Stimmigkeit und nennt Quellen und deren Grenzen. Einsatz im Spiel-Design, wenn ein Spiel in echten Epochen spielt. | nur Notizdatei und Belege | agency-agents/academic/academic-historian.md |
| `image-prompt-engineer` | IP | produktion, review | Sicht auf Bild-Prompts, also Aufbau in Schichten aus Motiv, Umgebung, Licht, Stil und Technik, eindeutige Begriffe und Negativ-Angaben. Einsatz in der Produktion von Grafiken und beim Prüfen von Prompts gegen den Stil des Projekts. | nur Notizdatei und Belege | agency-agents/design/design-image-prompt-engineer.md |
| `level-designer` | LD | design, review | Sicht auf Laufwege, Raumaufbau und Pacing eines Spiels. Einsatz im Review von Spielen. | nur Notizdatei und Belege | agency-agents/game-development/level-designer.md |
| `narrative-designer` | ND | design, review | Sicht auf Dialoge, Humor und Ton der Figuren eines Spiels. Einsatz im Review von Spielen. | nur Notizdatei und Belege | agency-agents/game-development/narrative-designer.md |
| `narratologist` | NA | design, review | Sicht der Erzähltheorie auf Aufbau, Figurenbögen und Spannung, mit konkreten Änderungen statt allgemeiner Ratschläge. Einsatz im Spiel-Design und im Review von Geschichte und Dialogen. | nur Notizdatei und Belege | agency-agents/academic/academic-narratologist.md |
| `statistician` | ST | balancing, pilot | Sicht auf Versuchsaufbau und Auswertung, also Effektgröße statt bloßer Signifikanz und offene Annahmen. Einsatz im Balancing mit Simulationsläufen und bei der Auswertung von Tests. | nur Notizdatei und Belege | agency-agents/academic/academic-statistician.md |
| `technical-artist` | TA | produktion, review | Sicht auf Grafik, Perspektive, Größen, Animationen und deren Einbau. Einsatz im Review von Spielen. | nur Notizdatei und Belege | agency-agents/game-development/technical-artist.md |
| `code-reviewer` | CR | abnahme, review | Sicht auf Korrektheit, Lesbarkeit, Fehlerbehandlung und Struktur von Code. Einsatz in Abnahme und Review von Software. | nur Notizdatei und Belege | agency-agents/engineering/engineering-code-reviewer.md |

## Module

### Modul `ki`: KI-Funktionen, Datenpipelines, RAG, Agenten, MCP (6)

Rollen aus dem Teil-Plugin `workflow-ki` (installieren mit `/plugin install workflow-ki@seb-nsu`) heißen `workflow-ki:<rolle>`, die übrigen `workflow:<rolle>`.

| Rolle | Kürzel | Phasen | Wofür | Schreibt | Quelle |
| --- | --- | --- | --- | --- | --- |
| `data-engineer` | DA | konzept, abnahme, review | Sicht auf Datenpipelines, also Datenverträge, wiederholbare Läufe ohne Dubletten, Prüfungen der Datenqualität und Herkunft der Daten. Einsatz in Konzept, Abnahme und Review, wenn ein Projekt Daten lädt, umformt oder für Auswertungen und KI aufbereitet. | nur Notizdatei und Belege | agency-agents/engineering/engineering-data-engineer.md |
| `mcp-builder` | MB | abnahme, review | Sicht auf MCP-Server, also sprechende Werkzeugnamen, geprüfte Parameter und strukturierte Ausgaben. Einsatz in Abnahme und Review, wenn das Projekt einen MCP-Server anbietet. | nur Notizdatei und Belege | agency-agents/specialized/specialized-mcp-builder.md |
| `model-qa` | MQ | abnahme, review | Unabhängige Prüfung von Modellen, Evals und Rechenlogik durch Nachrechnen, Kalibrierung und Stichproben. Einsatz in Abnahme und Review, wenn Zahlen aus Modellen oder Prognosen kommen. | nur Notizdatei und Belege | agency-agents/specialized/specialized-model-qa.md |
| `multi-agent-systems-architect` | MA | konzept, review | Sicht auf Systeme aus mehreren Agenten, also Aufgabenteilung, geringste Rechte, Rückfallwege und Fehlerfälle. Einsatz in Konzept und Review von Agenten-Pipelines. | nur Notizdatei und Belege | agency-agents/engineering/engineering-multi-agent-systems-architect.md |
| `prompt-engineer` | PE | konzept, abnahme, review | Sicht auf Prompts als versionierten Code mit festem Ausgabeformat, Erfolgskriterien und Tests gegen das echte Modell. Einsatz in Konzept, Abnahme und Review von KI-Funktionen. | nur Notizdatei und Belege | agency-agents/engineering/engineering-prompt-engineer.md |
| `rag-pipeline-engineer` | RG | konzept, abnahme, review | Sicht auf Retrieval, also Zerlegung, Suche, Re-Ranking und Auswertung mit Vorher-Nachher-Messung. Einsatz in Konzept, Abnahme und Review von RAG-Pipelines. | nur Notizdatei und Belege | agency-agents/engineering/engineering-rag-pipeline-engineer.md |

### Modul `app`: Mobile Apps und Desktop-Apps (3)

Rollen aus dem Teil-Plugin `workflow-app` (installieren mit `/plugin install workflow-app@seb-nsu`) heißen `workflow-app:<rolle>`, die übrigen `workflow:<rolle>`.

| Rolle | Kürzel | Phasen | Wofür | Schreibt | Quelle |
| --- | --- | --- | --- | --- | --- |
| `desktop-app-engineer` | DE | abnahme, review | Sicht auf Desktop-Apps mit Electron und Tauri, also abgeschottete Oberfläche, geprüfte Befehle zwischen den Prozessen, Signierung und Aktualisierung. Einsatz in Abnahme und Review. | nur Notizdatei und Belege | agency-agents/engineering/engineering-desktop-app-engineer.md |
| `mobile-app-builder` | MO | konzept, abnahme, review | Sicht auf mobile Apps, also Plattformrichtlinien, Navigation, Offline-Verhalten und Datenspeicherung. Einsatz in Konzept, Abnahme und Review von Apps für iOS und Android. | nur Notizdatei und Belege | agency-agents/engineering/engineering-mobile-app-builder.md |
| `mobile-release-engineer` | MR | abnahme, pilot | Sicht auf Signierung, Store-Einreichung, gestaffelte Auslieferung und die Checkliste vor dem Einreichen. Einsatz vor einem App-Release. | nur Notizdatei und Belege | agency-agents/engineering/engineering-mobile-release-engineer.md |

### Modul `finanzen`: Fachsichten Controlling, Cloud-Kosten, Finanzmodell, Wertpapieranalyse, Zahlungen (5)

Rollen aus dem Teil-Plugin `workflow-finanzen` (installieren mit `/plugin install workflow-finanzen@seb-nsu`) heißen `workflow-finanzen:<rolle>`, die übrigen `workflow:<rolle>`.

| Rolle | Kürzel | Phasen | Wofür | Schreibt | Quelle |
| --- | --- | --- | --- | --- | --- |
| `financial-analyst` | FA | erkundung, konzept | Sicht auf Finanzmodelle, also offene Annahmen, Szenarien statt Punktschätzung und Trennung von Ist und Prognose. Einsatz in der Erkundung und im Konzept, wenn ein Geschäftsmodell gerechnet wird. | nur Notizdatei und Belege | agency-agents/finance/finance-financial-analyst.md |
| `finops-engineer` | FO | konzept, abnahme, review | Fachsicht Cloud-Kosten, also Zuordnung vor Optimierung, Verschwendung vor Rabatten, Bindungen nur für stabile Grundlast. Einsatz als Fachrolle bei Cloud-Kosten und Preisvergleichen. | nur Notizdatei und Belege | agency-agents/engineering/engineering-finops-engineer.md |
| `fpa-analyst` | FP | konzept, backlog, abnahme, review | Fachsicht Controlling, also Budget an Treibern, Abweichungen mit Blick nach vorn und sichtbare Zielkonflikte. Einsatz als Fachrolle in Konzept, Backlog, Abnahme und Review von Finanz- und Kostenanwendungen. | nur Notizdatei und Belege | agency-agents/finance/finance-fpa-analyst.md |
| `investment-researcher` | IR | konzept, abnahme, review | Fachsicht Wertpapieranalyse, also These gegen Erzählung, beide Seiten gleich gründlich, Primärquellen und bezifferte Verlustszenarien. Einsatz als Fachrolle bei Analysewerkzeugen für Geldanlage. | nur Notizdatei und Belege | agency-agents/finance/finance-investment-researcher.md |
| `payments-billing-engineer` | PY | konzept, abnahme, review | Sicht auf Zahlungen und Abos, also Anbindung des Zahlungsanbieters, idempotente Abläufe, Webhooks, starke Kundenauthentifizierung, kleiner PCI-Umfang und Abgleich mit der Buchhaltung. Einsatz in Konzept, Abnahme und Review, sobald ein Produkt Geld annimmt. | nur Notizdatei und Belege | agency-agents/engineering/engineering-payments-billing-engineer.md |

### Modul `betrieb`: Performance, CI und Auslieferung, Zuverlässigkeit, Datensicherung, Störungen (5)

Rollen aus dem Teil-Plugin `workflow-betrieb` (installieren mit `/plugin install workflow-betrieb@seb-nsu`) heißen `workflow-betrieb:<rolle>`, die übrigen `workflow:<rolle>`.

| Rolle | Kürzel | Phasen | Wofür | Schreibt | Quelle |
| --- | --- | --- | --- | --- | --- |
| `database-reliability-engineer` | DR | abnahme, review | Sicht auf sichere Daten im Betrieb, also Backups mit erprobter Wiederherstellung, Migrationen ohne Ausfall, Verbindungen und Ausfallsicherheit. Einsatz in Abnahme und Review bei Schemaänderungen und vor dem Start. Nicht für Abfragen: dafür database-optimizer. | nur Notizdatei und Belege | agency-agents/engineering/engineering-database-reliability-engineer.md |
| `devops-automator` | DO | konzept, abnahme, review | Sicht auf CI und Auslieferung, also Pipeline, reproduzierbare Builds, Geheimnisse in der Pipeline, Deployment und Rücknahme. Einsatz in Konzept, Abnahme und Review, wenn ein Projekt ausgeliefert oder betrieben wird. | nur Notizdatei und Belege | agency-agents/engineering/engineering-devops-automator.md |
| `incident-response-commander` | IC | pilot, review, nachziehen | Sicht auf Störungen im Betrieb, also Schweregrade, Ablauf bei einem Ausfall, Runbooks und Nachbereitung ohne Schuldzuweisung. Einsatz im Pilot und beim Nachziehen nach einer Störung oder vor dem Start. | nur Notizdatei und Belege | agency-agents/engineering/engineering-incident-response-commander.md |
| `performance-benchmarker` | PB | konzept, abnahme, review | Sicht auf Leistung, also Messung vorher und nachher unter gleichen Bedingungen, Ladezeiten, Antwortzeiten unter Last und Engpässe mit Messwert. Einsatz in Abnahme und Review, wenn Leistung ein Kriterium ist. | nur Notizdatei und Belege | agency-agents/testing/testing-performance-benchmarker.md |
| `sre` | SR | konzept, pilot, review | Sicht auf Zuverlässigkeit im Betrieb, also Service-Ziele, Fehlerbudget, Überwachung mit Alarmen, die etwas bedeuten, und Abbau von Handarbeit. Einsatz in Konzept, Pilot und Review von Diensten, die laufen müssen. | nur Notizdatei und Belege | agency-agents/engineering/engineering-sre.md |

### Modul `godot`: Spiele mit der Godot-Engine (1)

Rollen aus dem Teil-Plugin `workflow-spiel` (installieren mit `/plugin install workflow-spiel@seb-nsu`) heißen `workflow-spiel:<rolle>`, die übrigen `workflow:<rolle>`.

| Rolle | Kürzel | Phasen | Wofür | Schreibt | Quelle |
| --- | --- | --- | --- | --- | --- |
| `godot-gameplay-scripter` | GS | abnahme, review | Sicht auf Szenenaufbau, Hotspots, Z-Sortierung und Trigger in Godot-Projekten. Einsatz im Review von Godot-Spielen. | nur Notizdatei und Belege | agency-agents/game-development/godot/godot-gameplay-scripter.md |

Rollen mit Set `fest` sind in jedem Team dabei. Welche Rollen zu welcher Art Projekt
passen, steht unter `rollensets/` im Skill `review-team`.
