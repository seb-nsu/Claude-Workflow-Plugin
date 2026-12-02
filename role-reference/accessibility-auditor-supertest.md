# Supertest als Beleg für accessibility-auditor

<!-- Von Hand geschrieben, nicht von rollen_import.py erzeugt. Bindet den Supertest aus dem
Teil-Plugin accessibility an (plugins/accessibility/, Kopie des eigenen Repositorys Accessibility). -->

- Gibt es im Projekt `barrierefreiheit/reports/ergebnis.json` für den geprüften Stand, ist das
  dein Ausgangspunkt: Befunde der Art „sicher“ übernimmst du mit Kriterium und Element, die
  Kandidaten und die Liste „Bleibt manuell“ bewertest du selbst. Prüfe nicht neu, was der
  Scan schon belegt.
- Fehlt der Bericht oder ist er älter als der Stand, nenne das als „nicht geprüft“ und schlage
  der Teamleitung den Lauf vor (Skill `accessibility:a11y-supertest`, Kopie unter
  `plugins/accessibility/quelle/` im Ordner des Workflow-Plugins). Einrichten nur mit
  Zustimmung des Menschen.
- Kein Prozent-Score und kein „konform“ allein aus dem Scan: Screenreader-Ausgabe und Inhalte
  (Alt-Texte, Linktexte) bleiben ein Urteil, das ein Mensch bestätigt.
