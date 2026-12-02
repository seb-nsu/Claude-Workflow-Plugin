# Prüfliste nach Angriffsklassen für appsec-engineer

<!-- Von Hand geschrieben, nicht von rollen_import.py erzeugt. Gliederung nach dem
security-audit-skill von Cloudflare (MIT, quellen/LICENSE-cloudflare-security-audit),
eigener Text auf Deutsch. -->

Lies diese Datei vor jeder Sicherheitsprüfung. Sie ersetzt kein Werkzeug und keinen
Scanner, sondern sagt, wo du suchst. Prüfe nur die Klassen, die zum Stack passen, und nenne
im Ergebnis, welche du geprüft hast und welche nicht.

## 1. Klassen wählen

Immer: die Grundklassen aus Abschnitt 2. Dazu je nach Stack (Abschnitt 3):

| Stack oder Merkmal im Projekt | Zusätzliche Klassen |
| --- | --- |
| Web-App oder API (Next.js, FastAPI, Express), Anmeldung, Sitzungen | Web und Anmeldung, Browser |
| Mehrere Kunden oder Salons in einer Datenbank, Export, Löschen | Datentrennung und Lebenszyklus |
| KI-Aufrufe, Agenten, RAG, MCP-Server oder -Client, Werkzeugaufrufe | KI und Agenten |
| Desktop-App (Tauri, Electron, .NET), lokaler Server, Deep Links | Desktop und lokale Schnittstellen |
| CI, Releases, Installer, Plugins, Updates, Abhängigkeiten | Lieferkette und Release |
| Cloud, Container, Terraform, Kubernetes | Cloud und Betrieb |
| Webhooks, Warteschlangen, eigene Protokolle | Nachrichten und Protokolle |
| Fremde Eingaben lösen Rechenarbeit, Speicher oder Kosten aus | Last und Kosten |

Große Projekte nach Teilsystemen trennen; je Teilsystem eine Notiz.

## 2. Grundklassen (immer)

- **Einschleusung:** Weg jeder fremden Eingabe bis zur gefährlichen Stelle verfolgen (SQL,
  HTML, Shell, Vorlagen, Dateipfade, Weiterleitungen, Deserialisierung). Auch indirekt:
  sicher gespeichert, später gefährlich verwendet. Auch über Feldnamen, Schlüssel, Header.
- **Zugriffskontrolle:** Prüft das System die richtige Berechtigung für die richtige
  Ressource? Zweiter Weg zum selben Ergebnis mit schwächerer Prüfung? Angemeldet, aber nicht
  berechtigt? Feld im Request überschreibt Einschränkung? Sammel-, Export- und
  Importoperationen je Eintrag geprüft?
- **Dateien und Ressourcen:** Pfad-Traversal (auch Symlinks, Kodierungen), SSRF (auch über
  Weiterleitungen und DNS), unsichere Deserialisierung, Archive (zip slip), Temp-Dateien,
  Prüfen-dann-Benutzen.
- **Kryptografie und Geheimnisse:** schwacher Zufall für Tokens, Geheimnisse in Code, Logs,
  Fehlermeldungen oder URLs, Vergleich nicht in konstanter Zeit, falscher Modus (ECB, feste
  IV, ohne Authentisierung), Fehlerpfad ohne Verschlüsselung.
- **Geschäftslogik:** Schritte überspringen oder wiederholen, halber Abbruch ohne Rückbau,
  Wettläufe mit Folgen (doppelt buchen, doppelt freigeben), negative oder riesige Mengen,
  Rundung, Zeitgrenzen und Zeitzonen, Verhalten ohne Konfiguration oder bei Ausfall.
- **Missbrauch vorhandener Funktionen:** Export oder Backup als Datenabfluss, Import als
  Umgehung der Prüfungen, Suche, Filter und Sortierung als Orakel, unterschiedliche Fehler
  für „gibt es nicht“ und „kein Zugriff“, Vorschau-Links mit zu viel Reichweite, frei
  wählbare Webhook-URLs.
- **Verkettung:** Was A als geprüft weitergibt, nimmt B als sicher an (Kürzung, Typ,
  Mandant)? Daten werden später in anderem Zusammenhang benutzt (Name wird Pfad, Text wird
  URL)? Rechte wachsen durch Weitergabe, Cache oder Rollenwechsel? Wiederherstellen prüft
  heutige Rechte?
- **Offensichtliches, wörtlich abhaken:** fest eingetragene Passwörter und Schlüssel;
  TODO/FIXME zu Sicherheit; Debug-Modus per Umgebung oder Parameter einschaltbar;
  Testzugänge, die in Produktion gelten; ungeschützte `/admin`, `/debug`, `/metrics`, `/.env`;
  `.env`, `*.pem`, `*.key` im Repository; `.gitignore` deckt Geheimnisse; Abhängigkeiten
  festgeschrieben und ohne bekannte Lücken; `eval`, `exec`, dynamischer Import mit fremder
  Eingabe; CORS `*` mit Zugangsdaten; Cookies ohne `HttpOnly`, `Secure`, `SameSite`;
  offene Weiterleitungen (`redirect`, `next`, `url`); Stacktraces in Fehlerantworten.

## 3. Klassen je Stack

**Web und Anmeldung:** CSRF; Sitzung nach Anmeldung erneuert und bei Abmeldung ungültig;
Cookie-Bereich und Transport; JWT-Signatur, Algorithmus, Ablauf, Zielgruppe; OAuth/OIDC:
`state`, PKCE, Redirect-URI exakt; MFA nicht abschaltbar über Nebenweg; Passwort-Reset und
Kontoverknüpfung; vertrauter `Host`- und `X-Forwarded-*`-Header; private Antworten im Cache.

**Browser:** DOM-XSS (`innerHTML`, `dangerouslySetInnerHTML`), Prototype Pollution,
`postMessage` ohne Herkunftsprüfung, CORS mit Zugangsdaten, Daten im Browser-Speicher nach
Abmeldung, Service Worker mit zu weitem Bereich, WebSocket ohne Herkunftsprüfung.

**Datentrennung und Lebenszyklus:** jede Abfrage mit Mandant oder Eigentümer; Richtlinie und
Abfrage stimmen überein (Row Level Security); signierte Links nur für ein Objekt und befristet;
Suchindex, Cache, Logs und Analyse als Nebenleser; Export und Backup nur im eigenen Bereich;
Import und Wiederherstellen ohne fremde Rechte; Löschen erfasst Kopien, Index und Backups.

**KI und Agenten:** Anweisungen in abgerufenen Texten, Dateien oder Webseiten (indirekte
Prompt-Injektion); Kontext aus anderer Sitzung oder anderem Mandanten; vergiftetes
Gedächtnis; Werkzeugargumente landen ungeprüft in Shell, SQL oder Dateipfad; Agent hat mehr
Rechte als der auslösende Mensch; Freigabe gilt für eine andere Aktion als die ausgeführte;
Schleifen ohne Grenze für Aufrufe und Kosten; MCP-Server und Unteragenten erben Vertrauen;
Modellausgabe wird ungeprüft als HTML, Code oder Befehl verwendet.

**Desktop und lokale Schnittstellen:** Deep Links und eigene URL-Schemata mit Parametern;
Brücke zwischen Webview und nativem Code zu breit (Tauri-Capabilities, Electron
`nodeIntegration`, `contextIsolation`); Webview darf lokale Dateien lesen; lokaler Server
oder Socket ohne Prüfung des Gegenübers (andere Programme, andere Benutzer, Webseiten per
DNS-Rebinding); Helfer mit erhöhten Rechten als Werkzeug Dritter; Installations- und
Update-Pfad.

**Lieferkette und Release:** Paketnamen verwechselbar oder aus falscher Quelle; Actions und
Abhängigkeiten nicht auf Version oder Hash festgelegt; fremder Code (Pull Requests von außen)
in Workflows mit Schreibrechten oder Geheimnissen; Ausdrücke in Workflows mit fremdem Text
(`${{ github.event.* }}` in `run`); Cache und Artefakte zwischen vertrauenswürdigen und
fremden Läufen geteilt; Token mit mehr Rechten als nötig; signiert wird etwas anderes als
gebaut; Update ohne Signaturprüfung oder mit Rückfall auf alte Version; Plugins mit vollen
Rechten.

**Cloud und Betrieb:** Rollen und Dienstkonten mit zu vielen Rechten; Zugriff über
Konto- oder Mandantengrenzen; Metadaten-Dienst aus der Anwendung erreichbar; interne Dienste
von außen erreichbar; Proxy- oder Mesh-Identität fälschbar; Geheimnisse in Umgebung,
Image-Schichten oder Logs; Verhalten, wenn Zugangsdaten ablaufen.

**Nachrichten und Protokolle:** Webhook-Signatur und Zeitstempel geprüft; Absender-Identität
wird zur Anwendungsidentität; Rechte je Nachricht statt je Verbindung; doppelte Zustellung
und Reihenfolge; Dead-Letter-Queues und Fehlerberichte mit Daten.

**Last und Kosten:** reguläre Ausdrücke und Parser mit Rückfallexplosion; Entpacken ohne
Größengrenze; Abfragen, die mit der Eingabe wachsen; unbegrenzte Puffer und Listen; Arbeit
läuft nach Abbruch weiter; teure Arbeit vor der Anmeldung; Kontingente, die sich umgehen
oder zurücksetzen lassen; Wiederholungsschleifen bei Fehlern; KI-Aufrufe ohne Budget.

## 4. Befunde

- **Kein Fall, kein Befund.** Jeder Befund nennt Stelle (Datei und Zeile), den Weg der
  Eingabe bis dorthin und eine konkrete Eingabe oder einen Ablauf, der das Problem zeigt.
- **Bestätigt** nur, wenn der ganze Weg im Code belegt ist. Hängt es an einer Tatsache, die
  du nicht sehen kannst (Einstellung in Produktion, Anbieter, Rechte eines Kontos), steht der
  Befund unter „Nicht geprüft“ mit der fehlenden Tatsache und einer sicheren Prüfung, die der
  Mensch selbst ausführen kann.
- Keine Angriffe gegen fremde oder laufende Systeme, keine echten Zugangsdaten verwenden,
  nichts ausführen, was das Projekt verändert.
- Am Ende eine Zeile je gewählter Klasse: geprüft, mit Befund, ohne Befund oder nicht geprüft.
