# Weitere Quellen

Neben den Rollen aus agency-agents (siehe `agency-agents.json`) stammen Ideen und Aufbau
einzelner Teile aus drei weiteren Projekten. Alle drei stehen unter der MIT-Lizenz; die
Lizenztexte liegen in diesem Ordner. Übernommen wurden Gedanken und Gliederung. Die Texte
in diesem Plugin sind neu und auf Deutsch geschrieben, es wurde kein Code übernommen.

| Projekt | Stand | Was hier davon steckt | Wo |
| --- | --- | --- | --- |
| [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) | `96608e0`, 29.10.2026 | Leiter „so wenig neuer Code wie möglich“, Liste dessen, was nie gestrichen wird, Kommentar für bewusste Abkürzungen, Befundart `schlank`, Grundsatz „kein Fall, kein Befund“, Lesen des berührten Codes statt nur des Diffs | `agents/umsetzer.md`, `agents/leitplanken-pruefer.md`, `skills/bauplan/SKILL.md` |
| [Donchitos/Claude-Code-Game-Studios](https://github.com/Donchitos/Claude-Code-Game-Studios) | `abc0de7`, 09.11.2026 | ein Schalter für die Strenge mit Ausnahme je Phase, Genre-Bausteine als Fragenliste, Prototyp vor dem Design, Engine-Version mit Referenz, Liste für Probeläufe der Skills | `skills/bauplan/` (Strenge), `skills/spiel-design/`, `pruefung/probelauf.md`, `tools/test_skills.py` |
| [kevanwee/scrum-skill](https://github.com/kevanwee/scrum-skill) | `52a6d4c`, 20.10.2026 | Übergabe mit Zeiger auf die neueste, Wiederaufnahme mit Abgleich gegen den echten Stand, Verbesserungen mit Maß und Nachprüfung, Belege je Commit-Stand, vier Zustände für Werkzeuge, getrennte Zustände eines Pakets, Umfang als Ausgangswert mit Änderungen, Gut-, Fehler- und Grenzfall, Prüffrage für Tests | `skills/uebergabe/`, `skills/weiter/`, `skills/nachziehen/SKILL.md`, `skills/bauplan/SKILL.md`, `skills/team-backlog/SKILL.md`, `agents/testautor.md` |

Bewusst nicht übernommen:

- aus ponytail die Anzeige für Kosten und Sitzungen und die Hooks, die die Regeln jedem
  Unteragenten mitgeben (hier gilt die Leiter nur für den `umsetzer`),
- aus Claude-Code-Game-Studios die Rollen, die Hooks und die Projektvorlage (die Rollen
  überschneiden sich mit den vorhandenen und nennen ihr Modell selbst),
- aus scrum-skill Story Points, Planning Poker, Velocity, Burndown und die Bezeichnungen
  Product Owner und Scrum Master.

Nichts aus den drei Projekten wurde ausgeführt. Die Übernahmen beruhen auf dem Lesen der
Quelltexte am 19.11.2026 und sind wie der Rest des Plugins noch in keiner echten Sitzung
erprobt.

## Umsetzung des Backlogs (26.11.2026)

Die Einträge WP-01 bis WP-19 in `docs/backlog.csv` gehen auf diese Quellen zurück. Auch hier
wurden nur Gedanken übernommen und neu auf Deutsch geschrieben; kein Code, kein Text.
Nichts aus den Projekten wurde ausgeführt.

| Quelle | Stand | Lizenz | Was hier davon steckt | Wo |
| --- | --- | --- | --- | --- |
| [ruvnet/ruflo](https://github.com/ruvnet/ruflo) | `337c898` | MIT | feste Sperren für alle Rollen, die geschlossen versagen; Schutz von Projektdatei und Prüfkonfiguration; Suche nach geschwächten Prüfungen; Fremdtext als Daten; Belege nur für einen sauberen Stand; Güte von Quellen; Anläufe je gleicher Prüfung; Skills nur für den Menschen | `hooks/schutz.mjs`, `hooks/schreibrecht.mjs`, `skills/team-abnahme/scripts/schwaechen.py`, `skills/bauplan/SKILL.md`, `skills/team-erkundung/`, `skills/team-entwicklung/` |
| [expo/skills](https://github.com/expo/skills) | `85a340b` | MIT | zweites Manifest im offenen Format; Grenzen und Kostenhinweis je Skill; fester Rückmelde-Block; Auslöse-Probe und Vergleichslauf; Abgrenzung verwechselbarer Skills; Versionsvermerk | `plugin.json`, `.agents/plugins/marketplace.json`, `tools/rueckmeldung.py`, `tools/probe.py`, `tools/test_skills.py`, `pruefung/` |
| [SSW Rules to Better Scrum using GitHub](https://www.ssw.com.au/rules/rules-to-better-scrum-using-github/) | gelesen 19.11.2026 | Webseite, nur Gedanken | Pull Requests als Entwurf ohne schließende Schlüsselwörter; Teilen statt halb fertig; Abschluss mit festem Wort; Zustimmung bei Änderungen des Umfangs | `skills/team-entwicklung/`, `skills/bauplan/SKILL.md`, `skills/uebergabe/`, `skills/team-backlog/`, `skills/nachziehen/` |

## Käuferpanel und Preisspanne (26.11.2026)

Die Einträge WP-21 und WP-22 in `docs/backlog.csv` gehen auf diese Quelle zurück. Übernommen
wurden zwei Gedanken; Skripte und Texte sind neu und auf Deutsch geschrieben, kein Code und
kein Text wurde kopiert. Nichts aus dem Projekt wurde ausgeführt.

| Quelle | Stand | Lizenz | Was hier davon steckt | Wo |
| --- | --- | --- | --- | --- |
| [Jakeschincariol/founder-skill](https://github.com/Jakeschincariol/founder-skill) | `fd9385b`, 06.10.2026 | MIT (`LICENSE-founder-skill`) | simuliertes Käuferpanel mit Karten nach Seed, ein Unteragent je Käufer in Wellen, die Leitung antwortet nie für einen Käufer, Kaufquote nur als Obergrenze; Preisspanne nach Van Westendorp aus vier Preisantworten | `skills/team-erkundung/` (Abschnitt 2a, `scripts/kaeuferpanel.py`, `scripts/preisspanne.py`, `vorlagen/`), `agents/kaeufer.md`, Hinweis im `pricing-analyst` |

Bewusst nicht übernommen: der Board mit drei Linsen nach bekannten Autoren (überschneidet sich
mit `business-strategist` und hängt an Namen), Wettbewerb und Stückkosten (decken
`trend-researcher`, `business-strategist` und `financial-analyst` ab), das errechnete Urteil
des Businessplans (die Regeln für weiter, Stopp und Kurswechsel gelten schon) sowie Marke,
Marketing, Betrieb und Launch (auf ein Ladengeschäft zugeschnitten, außerhalb dieses Plugins).

## Prüfliste nach Angriffsklassen und Fehlersuche (29.11.2026)

Übernommen wurden Gliederung und Prüffragen, kein Code und kein Text: Die Dateien sind neu
und auf Deutsch geschrieben. Nichts aus den Projekten wurde ausgeführt.

| Quelle | Stand | Lizenz | Was hier davon steckt | Wo |
| --- | --- | --- | --- | --- |
| [cloudflare/security-audit-skill](https://github.com/cloudflare/security-audit-skill) | `c1c8a8c`, 14.09.2026 | MIT (`LICENSE-cloudflare-security-audit`) | Angriffsklassen mit Auswahl nach Stack, „Offensichtliches“ als wörtliche Liste, bestätigt nur mit ganzem Weg im Code, fehlende Umgebungstatsache als „nicht geprüft“ mit sicherer Prüfung | `rollen-referenz/appsec-engineer-angriffsklassen.md`, Verweis in `agents/appsec-engineer.md` |
| [mattpocock/skills](https://github.com/mattpocock/skills), diagnosing-bugs | `bbadaa6`, 27.11.2026 | MIT | erst eine Schleife bauen, die den Fehler zuverlässig zeigt | `skills/fehlersuche/` |
| [obra/superpowers](https://github.com/obra/superpowers), systematic-debugging | `22f0b46`, 03.11.2026 | MIT | Ursache vor Fix, Hypothesen einzeln mit Vorhersage, nach drei Runden anhalten | `skills/fehlersuche/` |

Bewusst nicht übernommen: das volle Audit mit sechs Phasen, Unteragenten je Klasse und
Pflicht-Sandbox (zu teuer für jeden Lauf; die Rolle prüft im Rahmen von Abnahme und Review),
die Validatoren und das JSON-Schema für Berichte (die Befundregeln des Bauplans gelten).

## Vergleich mit anderen Paketen: Wege, Zweitprüfung, Abschluss, Sitzungsauswertung (02.12.2026)

Anlass war ein Vergleich mit bekannten Paketen für Claude Code (wshobson/agents,
VoltAgent/awesome-claude-code-subagents, obra/superpowers, gmickel/flow-next, BMAD-METHOD,
github/spec-kit, automazeio/ccpm). Übernommen wurden Gedanken, kein Code und kein Text: Die
Dateien sind neu und auf Deutsch geschrieben. Nichts aus den Projekten wurde ausgeführt.
Die neuen Rollen kommen wie alle übrigen aus agency-agents (`agency-agents.json`).

| Quelle | Stand | Lizenz | Was hier davon steckt | Wo |
| --- | --- | --- | --- | --- |
| [gmickel/flow-next](https://github.com/gmickel/flow-next) | `af188f4`, 02.12.2026 | MIT (`LICENSE-flow-next`) | Umbau erst nach einem Charakterisierungstest, Leistung erst messen und nachher gleich messen, Prüfer aus einer anderen Modellfamilie, einen Pull Request bis zum Merge führen | `skills/team-entwicklung/referenz/wege.md`, `skills/team-abnahme/` (Zweitprüfung, `scripts/zweitpruefung.py`), `skills/pr-abschliessen/` |
| [obra/superpowers](https://github.com/obra/superpowers), diagnosing-superpowers und finishing-a-development-branch | `22f0b46`, 02.12.2026 | MIT (`LICENSE-superpowers`) | eine Sitzung im Nachhinein mit Zeilenbelegen auswerten und bereinigt weitergeben; Abschluss eines Branches mit Entscheidung des Menschen | `skills/sitzung-auswerten/`, `skills/pr-abschliessen/` |

Bewusst nicht übernommen: der unbeaufsichtigte Lauf bis zum Merge ohne Rückfrage (hier merged
nur der Mensch), die Ablage von Spezifikationen unter einem eigenen Ordner (hier gelten Backlog
und Konzept), die Brücke zu Issue-Trackern, Rollen je Programmiersprache oder Framework (der
`umsetzer` übernimmt die Konventionen des Projekts; solche Rollen kosten bei jeder Sitzung
Platz in der Rollenliste) sowie Marketing-, SEO- und Vertriebsrollen.
