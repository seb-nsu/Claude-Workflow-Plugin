# Genre-Bausteine

Je Genre die Fragen, die das Spiel prägen, mit der üblichen Antwort als Ausgangspunkt. Die
Teamleitung nutzt den passenden Baustein in Schritt 1 als Fragenliste und weicht bewusst
ab, wo das Spiel anders sein soll. Jede Abweichung gehört mit Grund ins Design-Dokument.

Aufbau und Idee stammen aus den Genre-Bausteinen von Claude-Code-Game-Studios (MIT, siehe
`quellen/weitere-quellen.md` im Plugin). Die Texte hier sind neu geschrieben und auf die
Arbeit mit Regel-IDs und Annahmen zugeschnitten.

Fehlt ein Genre, schreibe für das Projekt einen eigenen Baustein nach demselben Muster und
lege ihn zu den Design-Dokumenten.

## Management und Tycoon

**Entscheidungen, die das Spiel prägen**

- Was führt der Spieler? Ein Ort, den er einrichtet (üblich) · eine Kette, deren
  Verhältnisse das Rätsel sind · ein Unternehmen, das über Menüs und Berichte geführt wird.
- Was steht auf dem Spiel? Das Geld kann ausgehen (üblich) · Wertung nach fester Zeit ohne
  Scheitern · Sandkasten.
- Wie geht es voran? Neues wird durch Ziele freigeschaltet (üblich) · neuer Standort mit
  Vorteilen aus dem alten · feste Szenarien.
- Wie vergeht die Zeit? In Tagen oder Quartalen mit Abschluss (üblich) · durchlaufend.

**Was der Spieler immer sehen muss**

- Einnahmen und Ausgaben, jede mit ihrer Herkunft. Er muss erkennen können, warum das
  Geld gesunken ist.
- Ein Ziel für jetzt, eines für den Abschnitt, eines für die Partie.
- Wo es hakt: Warteschlangen, Leerlauf, Engpässe sind sichtbar, bevor ein Bericht sie nennt.

**Regeln, die eine ID brauchen**

- Jede Geldquelle und jede Geldsenke, mit Formel.
- Was eine Entscheidung sofort kostet und was sie laufend kostet.
- Wann und wodurch etwas freigeschaltet wird.
- Verhalten von Rivalen oder Markt, falls vorhanden, als Regel und nicht als Stimmung.
- Was beim Abschluss eines Abschnitts berechnet und gespeichert wird.

**Annahmen für den Spieltest**

- Der Spieler findet den nächsten Engpass selbst.
- Die erste Erweiterung fühlt sich verdient an und kommt nicht zu früh.
- Nach einem Fehlkauf will der Spieler weitermachen und nicht neu starten.

**Zuerst weglassen:** Personal mit eigenen Bedürfnissen, Forschungsbäume, mehrere
Währungen, Kredite, mehrere Standorte, Szenario-Editor.

## Idle und inkrementell

**Entscheidungen, die das Spiel prägen**

- Was tut der Spieler aktiv? Klicken oder antippen am Anfang, dann kaufen und umschichten
  (üblich) · nur Entscheidungen, kein Klicken.
- Läuft es weiter, wenn das Spiel zu ist? Ja, mit Obergrenze (üblich) · nein.
- Gibt es einen Neustart mit dauerhaftem Vorteil? Ja, ab einem klaren Punkt (üblich) · nein.
- Gibt es ein Ende? Ein Ziel, das die Partie abschließt · offen.

**Was der Spieler immer sehen muss**

- Was er pro Sekunde bekommt und was der nächste Kauf daran ändert.
- Wie weit der nächste erreichbare Kauf entfernt ist, als Zeit und nicht nur als Zahl.
- Nach einer Pause: was in der Abwesenheit passiert ist.

**Regeln, die eine ID brauchen**

- Die Kostenkurve jedes Kaufs und die Ertragskurve jeder Quelle, als Formel.
- Die Obergrenze für Ertrag in Abwesenheit.
- Was ein Neustart behält, was er löscht und wie der dauerhafte Vorteil berechnet wird.
- Darstellung großer Zahlen und der Punkt, an dem die Rechengenauigkeit endet.

**Annahmen für den Spieltest**

- Es gibt in den ersten Minuten keine Wartezeit ohne Entscheidung.
- Der erste Neustart fühlt sich wie ein Gewinn an, nicht wie ein Verlust.
- Der Spieler kommt nach einer Pause von selbst zurück.

**Zuerst weglassen:** mehrere Neustart-Ebenen, Ereignisse mit Zeitlimit, Automatisierung
der Automatisierung, Bestenlisten.

## Aufbau- und Kolonie-Simulation

**Entscheidungen, die das Spiel prägen**

- Wen steuert der Spieler? Er setzt Aufträge, die Bewohner führen sie aus (üblich) · er
  steuert direkt.
- Was bedroht die Siedlung? Mangel, der sich ankündigt (üblich) · Angriffe · nichts.
- Wie fein sind die Bewohner? Namen und wenige Bedürfnisse (üblich) · anonyme Masse ·
  ausgearbeitete Einzelne.
- Wie endet eine Partie? Ziel erreicht · offen · Untergang als Teil der Geschichte.

**Was der Spieler immer sehen muss**

- Vorräte mit Richtung: steigt, fällt, reicht noch wie lange.
- Wer gerade nichts tun kann und warum.
- Die nächste Bedrohung, bevor sie eintrifft.

**Regeln, die eine ID brauchen**

- Verbrauch und Erzeugung je Bewohner und Gebäude.
- Die Reihenfolge, in der Aufträge vergeben werden, und was bei Gleichstand gilt.
- Auslöser, Vorwarnzeit und Wirkung jeder Bedrohung.
- Was passiert, wenn ein Bedürfnis nicht erfüllt wird, in Stufen.

**Annahmen für den Spieltest**

- Der Spieler versteht ohne Erklärung, warum ein Bewohner untätig ist.
- Ein Rückschlag wird als eigene Fehlentscheidung gelesen, nicht als Willkür.
- Die Siedlung bleibt bei doppelter Größe überschaubar.

**Zuerst weglassen:** Beziehungen zwischen Bewohnern, Handel mit anderen Siedlungen,
Jahreszeiten mit eigenen Regeln, Kampf im Einzelnen, Geländeverformung.

## Fabrik und Automation

**Entscheidungen, die das Spiel prägen**

- Was ist das Rätsel? Verhältnisse und Durchsatz (üblich) · Platz · Reihenfolge.
- Gibt es Druck von außen? Nein, der Spieler setzt das Tempo (üblich) · Gegner · Fristen.
- Wie wächst die Fabrik? Neue Stufen brauchen die Erzeugnisse der alten (üblich).
- Muss alte Technik ersetzt werden? Sie bleibt nützlich (üblich) · sie wird überholt.

**Was der Spieler immer sehen muss**

- Wo Material steht und wo es fehlt, an der Stelle selbst.
- Durchsatz je Abschnitt, nicht nur Bestand.
- Was die nächste Stufe verlangt und wie viel davon schon läuft.

**Regeln, die eine ID brauchen**

- Jede Rezeptur: Eingänge, Ausgänge, Dauer.
- Durchsatz jedes Transportmittels und was bei Stau geschieht.
- Reihenfolge der Berechnung je Zeitschritt. Davon hängt ab, ob dieselbe Anlage immer
  dasselbe liefert.
- Freischaltungen und ihre Kosten.

**Annahmen für den Spieltest**

- Der Spieler erkennt einen Stau, ohne Zahlen zu lesen.
- Umbauen macht Freude und fühlt sich nicht wie Strafe an.
- Die Fabrik läuft bei zehnfacher Größe noch flüssig. Das ist auch eine technische Annahme
  und gehört früh gemessen.

**Zuerst weglassen:** Flüssigkeiten, Strom mit eigenem Netz, Züge, Baupläne zum Kopieren,
Gegner.

## Point-and-Click-Adventure

**Entscheidungen, die das Spiel prägen**

- Kann der Spieler scheitern oder sich in eine Sackgasse spielen? Nein (üblich).
- Wie viele Aktionen gibt es? Ansehen und Benutzen (üblich) · Verbenleiste · eine Aktion.
- Wie hilft das Spiel, wenn jemand festhängt? Hinweise in Stufen, die der Spieler selbst
  abruft (üblich) · Figuren geben Hinweise · gar nicht.
- Wie hängen die Rätsel zusammen? Mehrere offene Stränge je Abschnitt (üblich) · eine Kette.

**Was der Spieler immer sehen muss**

- Womit er etwas tun kann. Klickflächen sind auffindbar, ohne den Bildschirm abzusuchen.
- Was er bei sich trägt und was er zuletzt erreicht hat.
- Dass eine falsche Kombination verstanden und abgelehnt wurde, möglichst mit einem
  Hinweis in der Ablehnung.

**Regeln, die eine ID brauchen**

- Jedes Rätsel: Voraussetzungen, Lösung, Folge. Daraus entsteht das Abhängigkeitsdiagramm.
- Jede Bedingung, die einen Raum, einen Dialog oder einen Gegenstand freigibt.
- Die Hinweisstufen je Rätsel im Wortlaut.
- Was nach dem Laden eines Spielstands gilt.

**Annahmen für den Spieltest**

- Jedes Rätsel ist mit dem lösbar, was der Spieler bis dahin gesehen hat.
- Niemand hängt länger fest, als der erste Hinweis braucht.
- Der Humor trägt auch beim zweiten Lesen einer Ablehnung.

**Zuerst weglassen:** Rätsel mit Zeitdruck, Geschicklichkeitseinlagen, verzweigte
Enden, mehrere spielbare Figuren.
