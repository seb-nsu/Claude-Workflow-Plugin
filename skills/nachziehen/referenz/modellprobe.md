# Modellprobe: günstigere Stufe für eine Rolle, je Projekt geprüft

Gehört zu Schritt 3 im Skill `nachziehen`. Ziel: Rollen, bei denen eine günstigere Stufe
dasselbe liefert, laufen in diesem Projekt künftig günstiger. Ohne bestandene Probe in
diesem Projekt ändert sich nichts.

## Kandidaten

Die Teamleitung schlägt eine Rolle vor, wenn ihre Arbeit vor allem sammelt, abgleicht oder
nachzieht und sie in mindestens zwei Läufen dieses Projekts eigene Funde hatte. Typisch:
`evidence-collector`, `doku-nachzieher`, `feedback-synthesizer`, `research-synthesist`,
`trend-researcher`, die Käufer des Panels (`kaeufer`). Nie Kandidat sind `reality-checker`,
`umsetzer`, `testautor` und Rollen, deren Urteil die Abnahme trägt (Sicherheit, Datenschutz,
Code-Review), solange der Mensch es nicht ausdrücklich will.

## Ablauf

1. **Referenz:** ein abgeschlossener Lauf dieses Projekts mit der Rolle auf der bisherigen
   Stufe, mit gemeinsamem Auftrag, Commit und Notizdatei.
2. **Probe:** dieselbe Rolle mit demselben Auftrag auf demselben Commit noch einmal starten,
   mit Modell und Aufwand der günstigeren Stufe aus dem Katalog. Notizen in
   `docs/nachziehen/<JJJJ-MM-TT>/modellprobe/<rolle>.md`. Kosten vorher nennen.
3. **Vergleich** durch den `reality-checker` auf der bisherigen Stufe: Jeder bestätigte Fund
   der Referenz mit Priorität kritisch oder wichtig muss in der Probe mit Beleg vorkommen.
   Ergebnis je Fund: gefunden, teilweise, fehlt. Dazu neue Funde der Probe mit Beleg.
4. **Bestanden** heißt: kein kritischer oder wichtiger Fund fehlt, und die Probe hat keinen
   Fund ohne Beleg. Sonst nicht bestanden; die Rolle bleibt, wie sie ist.

Ergebnis als `docs/nachziehen/<JJJJ-MM-TT>/modellprobe.md`: Rolle, Stufen, Commit, Tabelle
der Funde, Urteil, Kosten beider Läufe.

## Eintragen

Bei „bestanden“ trägt die Teamleitung die Stufe ohne Rückfrage in `.claude/workflow.json` ein
und nennt es dem Menschen in einem Satz mit dem Beleg:

```json
"rollen_stufen": {
  "evidence-collector": { "stufe": "guenstig", "geprueft": "2026-12-02",
                          "beleg": "docs/nachziehen/2026-12-02/modellprobe.md" }
}
```

Die Eingangsprüfung übernimmt nur Einträge mit `geprueft` und `beleg`; ein Eintrag ohne
beides gilt nicht und wird als Hinweis gemeldet. Zurücknehmen heißt: Eintrag löschen.
Fällt die Rolle später auf der günstigen Stufe auf (fehlender Fund, den der Mensch oder
eine andere Rolle findet), nimmt `nachziehen` den Eintrag zurück und hält den Grund fest.
