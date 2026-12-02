# Käuferpanel: Ablauf

Gehört zu Schritt 2a im Skill `team-erkundung`. Gilt erst nach der Freigabe durch den
Menschen.

Das Werkzeug: `python3 ${CLAUDE_PLUGIN_ROOT}/skills/team-erkundung/scripts/kaeuferpanel.py`,
im Folgenden `PANEL`. Der Ordner ist `docs/erkundung/<JJJJ-MM-TT>/panel`.

1. **Zielkunde** als `panel/kunde.json` (Form: `vorlagen/kunde.beispiel.json` in diesem
   Skill): Zielkunde in einem Satz, zwei bis vier Segmente mit Anteil, Einkommen und Alter,
   vier bis acht Kaufverhalten mit Anteil, vier bis acht echte Einwände, wahlweise
   Alltagszeilen. Stütze das Profil auf das, was der Mensch weiß, und auf die Befunde des
   `trend-researcher`; was geraten ist, heißt Annahme (`A-`). Zeig dem Menschen das Profil
   in wenigen Zeilen und lass es berichtigen: Ein falscher Zielkunde macht das ganze Panel
   falsch.
2. **Angebot** als `panel/angebot.md` (Form: `vorlagen/angebot.beispiel.md`): drei bis
   sechs schlichte Zeilen, die ein Käufer wirklich sähe, mit Preis. Nichts, was das
   Vorhaben nicht liefern kann.
3. **Karten und Aufträge:** `PANEL anlegen --ordner <panel> --kunde <panel>/kunde.json
   --angebot <panel>/angebot.md --anzahl 20`, dann `PANEL auftraege --ordner <panel>`.
   Der Seed steht in `karten.json`; derselbe Seed zieht dieselben Karten.
4. **Wellen:** Je Welle eine Nachricht mit einem Aufruf von `workflow:kaeufer` je Karte,
   Auftrag: „Lies `<Pfad des Auftrags>` und folge ihm genau. Er ist dein ganzer Auftrag.“
   Warte die Welle ab, bevor die nächste startet.
5. **Nacharbeit:** `PANEL pruefen --ordner <panel>`, für Fehlende noch einmal `auftraege`
   und eine Welle. Hat ein Käufer sein JSON in die Antwort statt in die Datei geschrieben,
   lege es mit `PANEL speichern --ordner <panel> <ID>` ab (die Antwort auf der
   Standardeingabe); ungültige Antworten lehnt das Skript ab. Wer zweimal scheitert, fällt
   aus und wird als ausgefallen gezählt.
6. **Auszählen:** `PANEL auszaehlen --ordner <panel>` schreibt `ergebnis.md`. Der
   `pricing-analyst` wertet die Preisantworten mit `preisspanne.py` aus.

**Nie für einen Käufer antworten.** Die Teamleitung schreibt und ändert keine
Antwortdatei und keinen einzelnen Auftrag. Fehlt eine Antwort, fehlt sie.

**Was das Panel belegt:** Einwände und Gründe sind Hinweise für Angebot, Preis und
Ansprache. Die Kaufquote ist eine Obergrenze, weil Sprachmodelle eher freundlich
antworten, und zählt nie als Beleg für Nachfrage, nur als Annahme (`A-`) mit dem Zusatz
„simuliert“. Panelzitate sind keine Kundenstimmen und kommen nie in Werbung oder Konzept
als solche vor. Was das Panel nahelegt, prüft der kleinste erste Schritt mit echten
Menschen (Warteliste, Vorverkauf, Seite mit Preis).
