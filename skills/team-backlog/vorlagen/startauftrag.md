## <Arbeitspaket oder Release>: <Kurzname>

```
Lies CLAUDE.md, <Konzept oder Pflichtenheft> und <Arbeitspakete> vollständig.
Setze <Arbeitspaket> mit dem Skill /workflow:team-entwicklung um.

Stories: <IDs>
Reihenfolge: 1. <…>, 2. <…>, 3. <…>
Betroffene Bereiche: <Module oder Ordner>
Nicht anfassen: <gemeinsame Pfade, erzeugte Dateien, fremde Bereiche>

Bestehende Tests und Golden Cases müssen ohne Änderung der Erwartungswerte grün bleiben.
Arbeite im Branch <release/n-kurzname>.
Stoppe, wenn alle automatisch prüfbaren Akzeptanzkriterien erfüllt und die Prüfbefehle
des Projekts grün sind. Öffne dann einen Pull Request gegen main mit den
Akzeptanzkriterien als Checkliste; markiere manuelle Kriterien als offen.
```

Das nächste Paket erst beauftragen, wenn der Pull Request dieses Pakets abgenommen
(`workflow:team-abnahme`) und gemergt ist.
