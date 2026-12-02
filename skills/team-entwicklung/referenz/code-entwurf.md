# Code-Entwurf von außen

Gehört zu Schritt 4 im Skill `team-entwicklung`.

### Mit Code-Entwurf von außen

Nennt der Plan die Fähigkeit `code-entwurf`, und hat der Mensch für dieses Paket zugestimmt,
läuft eine Scheibe so:

1. **Auftrag schreiben:** `.../notizen/entwurf-<scheibe>.md` mit den Kriterien der Scheibe,
   den Testnamen, dem Bereich, den Regeln aus der `CLAUDE.md` und den Schnittstellen, die
   nicht geändert werden dürfen. Als Kontext nur die Dateien, die die Scheibe braucht;
   keine Geheimnisse, keine `.env`, keine persönlichen Daten.
2. **Entwurf holen:** Werkzeug so aufrufen, wie der Plan es nennt, mit Zielordner
   `.../entwurf/<scheibe>/`. Kosten und Anzahl vorher nennen (Regel im Bauplan).
3. **Übernehmen:** `workflow:umsetzer` bekommt Scheibe, Bereich und den Entwurfsordner als
   Vorlage. Er übernimmt nichts ungelesen: Jede Datei wird gegen Kriterien, Regeln und die
   vorhandene Architektur geprüft, Fehler werden korrigiert, Überflüssiges fällt weg. Was
   er ändert oder verwirft, hält er in seiner Notiz fest. Dann wie oben: Tests grün,
   Prüfbefehle grün.
4. **Zusätzlich prüfen:** In Schritt 5 laufen für diese Scheiben außerdem
   `workflow:code-reviewer` und `workflow:ai-generated-code-auditor` mit dem Diff.

Der Entwurfsordner wird nicht committet, wenn das Projekt es nicht verlangt (Notizordner
oder `.gitignore`). In den Pull Request kommt ein Abschnitt „Code-Entwurf“: Werkzeug und
tatsächliches Modell, Kosten, je Scheibe grob übernommen, geändert, verworfen. Daran misst
`workflow:nachziehen`, ob der Entwurf Zeit spart. Ist der Entwurf unbrauchbar, setzt der
`umsetzer` die Scheibe ohne ihn um; ein zweiter Entwurf nur nach Rückfrage.
