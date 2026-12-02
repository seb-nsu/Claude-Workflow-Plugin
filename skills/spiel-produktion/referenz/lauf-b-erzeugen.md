# Spiel-Produktion, Lauf B. Erzeugen

Gehört zu Schritt 2 im Skill `spiel-produktion`.

### B. Erzeugen

Die Teamleitung erzeugt die Aufträge aus Lauf A mit den Werkzeugen aus dem Plan. Eingabe
sind die Startbilder, die der Mensch liefert (Konzeptblatt, Hintergrund, Gegenstand),
als Original-PNG im Grafikordner des Projekts; Bildschirmfotos und JPEG zurückgeben.

Vorher eine Kostenliste: je Auftrag Werkzeug, Anzahl der Aufrufe mit Wiederholungen,
Kosten, Summe. Erst nach der Freigabe als Satz (Regel im Bauplan) erzeugen, in Stapeln,
und nach jedem Stapel die verbrauchten Kosten nennen. Vorhandenes zuerst wiederverwenden
(Rigs, Clips, Modelle, frühere Posen), bevor neu erzeugt wird.

Üblicher Weg für eine Figur, wenn das Projekt keinen eigenen nennt:

| Schritt | Fähigkeit | Ergebnis |
| --- | --- | --- |
| 1. Startbild prüfen | – | Größe, Hintergrund, Blickrichtung, freigegebenes Konzeptblatt |
| 2. Posen | `bild-erzeugen`, `bild-bearbeiten` | Posenbogen mit höchstens vier Schlüsselposen, Vorlage ist das Konzeptblatt, nicht das Spiel-Sprite |
| 3. Bewegung | `3d-modell`, `3d-rig`, `bewegung-3d` | Rig der Figur oder ein vorhandenes mit gleichem Skelett, Clip aus der Bibliothek |
| 4. Timing und Winkel | `3d-auslesen`, `3d-rendern` | Winkel je Knochen und Bild, Seitenansicht als Vorlage |
| 5. Bilder | `pixel-bearbeiten` und die Skripte des Projekts | Einzelbilder aus dem gemalten Sprite, Bewegung aus dem Clip; Aussehen kommt nie aus dem 3D-Modell |
| 6. Sheet | `sprite-export` | Sprite-Sheet und Animation in den Maßen des Projekts |
| 7. Selbstprüfung | Prüfskripte des Projekts | Umriss, Beine, Löcher, Palette, Größe; Kontaktbogen und GIF |

Tiere und Figuren ohne passendes Skelett: Schlüsselposen Bild für Bild aus Schritt 2,
Zwischenbilder gemalt oder per Skript. Fehlt eine Fähigkeit auf dem Rechner, wird der
Schritt zur Liste für den Menschen (Bauplan), der Rest läuft weiter.

Jede erzeugte Datei bekommt die ID aus der Auftragsliste im Namen und eine Zeile im
Protokoll der Erzeugung. Dem Menschen zeigt die Teamleitung Kontaktbogen und GIF,
eingebaut wird erst nach Lauf C und seinem OK.
