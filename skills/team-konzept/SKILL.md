---
name: team-konzept
description: Macht aus einer Idee ein belegtes Konzept. Klärt die Idee im Gespräch, lässt Rollen wie Produkt, Markt, Nutzer, Architektur und Sicherheit sie aus ihrer Sicht ausarbeiten und führt das Ergebnis zu einem Konzeptdokument zusammen. Verwenden bei einer neuen Projektidee oder einer größeren Erweiterung. Nicht für die Frage, ob sich eine Idee lohnt: dafür team-erkundung. Nicht für Spiele: dafür spiel-design.
---

# Team Konzept

Lade zuerst den Skill `workflow:bauplan`. Er gilt vollständig.

**Zuerst die Eingangsprüfung** aus dem Bauplan mit `--phase konzept`. Bei Fehlern
startet das Team nicht.

**Ergebnis:** ein Konzept unter `docs/konzept/`, eine Liste offener Fragen und die Notizen
der Rollen. **Schreibrecht:** Die Rollen schreiben nur Notizen. Das Konzept schreibt die
Teamleitung. Am Code ändert in dieser Phase niemand etwas.

## 1. Idee klären (Teamleitung mit dem Menschen)

Gibt es einen Bericht aus `workflow:team-erkundung`, ist er die Grundlage: Empfehlung,
kleinster erster Schritt, Quellen (`Q-`) und Annahmen (`A-`). Das Konzept verweist auf
diese IDs, statt Markt und Wettbewerb neu zu recherchieren. Gibt es keinen und geht es um
ein neues Produkt, schlage die Erkundung zuerst vor.

Stelle Fragen, eine nach der anderen, bis diese Punkte in je ein bis zwei Sätzen feststehen.
Was der Mensch schon gesagt hat oder im Repo steht, fragst du nicht noch einmal.

- Welches Problem wird gelöst, für wen?
- Woran erkennt man, dass es gelöst ist?
- Was gehört ausdrücklich nicht dazu?
- Welche festen Vorgaben gibt es (Technik, Betrieb, Recht, Zeit, Budget)?
- Was existiert schon (Code, Daten, Vorgängerprojekte, gemeinsame Bausteine)?

Halte das Ergebnis als `docs/konzept/<JJJJ-MM-TT>/notizen/00-gemeinsamer-auftrag.md` fest,
zusammen mit Umfang, Quellen, Schreibzielen und dem Notizformat unten. Lass den Menschen
den Auftrag bestätigen, bevor Rollen starten.

## 2. Rollen

| Rolle | Sicht | Wann |
| --- | --- | --- |
| `product-manager` | Problem, Zielgruppe, Nutzen, Umfang, Abgrenzung | immer |
| `software-architect` | Machbarkeit, Architektur, Risiken, Alternativen | immer |
| `trend-researcher` | Markt, Wettbewerb, vergleichbare Lösungen | bei neuen Produkten |
| `ux-researcher` | Personas, Aufgabenfluss, Hürden | bei Oberfläche |
| `appsec-engineer` | Bedrohungen, Rechte, Schutzbedarf | bei Anmeldung, Mandanten, Schnittstellen |
| `privacy-engineer` | Personendaten, Zweck, Löschung | bei Personendaten |
| `master-plan-architect` | prüft den Entwurf gegen den Bestand, nennt mindestens drei Schwachstellen | bei Erweiterung eines bestehenden Projekts |
| `research-synthesist` | prüft die Quellen | wenn das Konzept auf Recherche beruht und keine Erkundung vorliegt |
| Rollen der Module (`prompt-engineer`, `rag-pipeline-engineer`, `multi-agent-systems-architect`, `mobile-app-builder`, `fpa-analyst` …) | Sicht ihres Fachs | wenn das Modul im Projekt zugeschaltet ist |
| Fachrolle des Projekts | fachliche Richtigkeit | sobald es eine gibt |
| `reality-checker` | prüft das fertige Konzept | immer, zuletzt |

Für eine kleine Erweiterung reichen `product-manager`, `software-architect` und
`reality-checker`.

**Beleg in dieser Phase:** Quelle mit Link oder Fundstelle für jede Aussage über Markt,
Recht, Technik oder Bestand. Was nicht belegt ist, heißt **Annahme** und wird so
gekennzeichnet. Schätzungen nennen ihre Grundlage.

**Notizformat je Rolle:** Abschnitte „Empfehlung“ (höchstens zehn Punkte), „Risiken“,
„Offene Fragen an den Menschen“, „Annahmen“, „Quellen“. IDs mit Rollenkürzel.

Starte die Rollen parallel mit dem Startsatz aus dem Bauplan. Sammle danach die offenen
Fragen aller Rollen, entferne Doppelungen und stelle sie dem Menschen gebündelt, bevor du
das Konzept schreibst.

## 3. Konzept schreiben (Teamleitung)

Hat das Projekt schon eine Gliederung für Konzepte, verwende sie. Sonst:

1. Ausgangslage und Problem
2. Ziele und Erfolgskriterien (messbar)
3. Nutzer und ihre Aufgaben
4. Umfang und Abgrenzung
5. Lösung im Überblick
6. Architektur und Technik, mit Alternativen und Begründung
7. Sicherheit, Datenschutz, Betrieb
8. Risiken und Annahmen
9. Vorgehen in Phasen oder Releases, mit Kriterien je Phase
10. Offene Fragen

Jeder Abschnitt bekommt eine Nummer, auf die das Backlog später verweist. Widersprechen
sich Rollen, steht beides im Konzept mit einer Empfehlung, und der Mensch entscheidet.

## 4. Reality-Check und Übergabe

`workflow:reality-checker` prüft das Konzept gegen Notizen und Quellen: unbelegte Aussagen,
Ziele ohne Messgröße, Widersprüche, Umfang ohne Abgrenzung, Risiken ohne Maßnahme.
Befunde einarbeiten.

Übergabe an `workflow:team-backlog`: das Konzept, die Liste der offenen Fragen
(`docs/offene-fragen.md` oder der Ort, den das Projekt dafür hat) und die Entscheidungen
des Menschen aus Schritt 2.

Ein Konzept-Review mit vollem Rollenset (`workflow:review-team`, Art Konzept-Review) lohnt
sich vor dem Backlog, wenn das Projekt groß ist oder das Konzept überarbeitet wurde.

<!-- rueckmeldung:anfang (erzeugt von tools/rueckmeldung.py, nicht von Hand ändern) -->
## Rückmeldung zum Skill

Weicht `team-konzept` von dem ab, was hier steht: lies `${CLAUDE_PLUGIN_ROOT}/pruefung/rueckmeldung.md`
und halte es so fest. Nach außen nur mit Zustimmung des Menschen.
<!-- rueckmeldung:ende -->
