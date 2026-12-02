#!/usr/bin/env python3
"""Prozessbild des Pakets als SVG: Plugins, Skills, Rollen, Hooks und wie man sie anspricht.

Die Rollen je Phase kommen aus den Kopfzeilen unter agents/ und plugins/workflow-*/agents/
(wie skills/wer/TEAM.md), Phasen und Übergaben aus tools/team_uebersicht.py. Der Rest
(Daily, Hooks, Werkzeuge) steht hier fest und folgt README und hooks.json.

Aufruf:
    python3 tools/prozessbild.py            # docs/bilder/prozessbild.svg schreiben
    python3 tools/prozessbild.py --pruefen  # Exit 1, wenn das Bild nicht dem Stand entspricht
Nur Standardbibliothek.
"""
from __future__ import annotations

import argparse
import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from team_uebersicht import MODULE, WORKFLOWS, liste, rollen_laden  # noqa: E402

WURZEL = Path(__file__).resolve().parent.parent
ZIEL = WURZEL / "docs" / "bilder" / "prozessbild.svg"

BREITE = 1200
RAND = 32          # Abstand des Bildes zum Rand
INNEN = 24         # Innenabstand einer Sektion
MONO = 11.5        # Schriftgröße für Befehle und Rollen
MONO_ZEICHEN = 0.61  # Breite eines Zeichens der Monospace-Schrift in em (vorsichtig geschätzt)
SANS_ZEICHEN = 0.54  # mittlere Breite eines Zeichens der Sans-Schrift in em

# Skills mit disable-model-invocation: true (nur vom Menschen gestartet).
NUR_MENSCH = {"team-entwicklung", "kleine-aenderung", "team-pilot", "spiel-produktion"}

STIL = """
  :root, svg {
    --grund: #ffffff; --text: #1f2328; --leise: #59636e; --linie: #d1d9e0;
    --karte: #f6f8fa; --chip: #ffffff; --chip-rand: #d1d9e0;
    --daily: #1f6feb; --daily-hell: #ddf4ff;
    --workflow: #8250df; --workflow-hell: #fbefff;
    --werkzeug: #0f8a7e; --werkzeug-hell: #dcf7f2;
    --hook: #bc4c00; --hook-hell: #fff1e5;
    --teil: #bf3989; --teil-hell: #ffeff7;
  }
  @media (prefers-color-scheme: dark) {
    :root, svg {
      --grund: #0d1117; --text: #e6edf3; --leise: #9198a1; --linie: #3d444d;
      --karte: #151b23; --chip: #0d1117; --chip-rand: #3d444d;
      --daily: #4493f8; --daily-hell: #0c2d6b;
      --workflow: #ab7df8; --workflow-hell: #2c1a4d;
      --werkzeug: #3ec4b1; --werkzeug-hell: #0b3530;
      --hook: #f0883e; --hook-hell: #3d2410;
      --teil: #f778ba; --teil-hell: #42112b;
    }
  }
  text { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif; fill: var(--text); }
  .mono { font-family: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, "DejaVu Sans Mono", monospace; }
  .leise { fill: var(--leise); }
  .titel { font-size: 30px; font-weight: 700; }
  .untertitel { font-size: 15px; fill: var(--leise); }
  .h2 { font-size: 20px; font-weight: 700; }
  .h3 { font-size: 14px; font-weight: 700; }
  .klein { font-size: 12px; }
  .mini { font-size: 11px; }
  .grund { fill: var(--grund); }
  .karte { fill: var(--karte); stroke: var(--linie); }
  .chip { fill: var(--chip); stroke: var(--chip-rand); }
  .chip-teil { fill: var(--teil-hell); stroke: var(--teil); }
  .t-teil { fill: var(--teil); }
  .pfeil { stroke: var(--leise); stroke-width: 1.6; fill: none; }
  .rueck { stroke: var(--leise); stroke-width: 1.4; fill: none; stroke-dasharray: 5 4; }
"""

FARBEN = ("daily", "workflow", "werkzeug", "hook", "teil")


def mono_breite(text: str, groesse: float = MONO) -> float:
    return len(text) * groesse * MONO_ZEICHEN


def sans_breite(text: str, groesse: float) -> float:
    return len(text) * groesse * SANS_ZEICHEN


def umbrechen(text: str, breite: float, groesse: float) -> list[str]:
    zeilen: list[str] = []
    aktuell = ""
    for wort in text.split():
        probe = f"{aktuell} {wort}".strip()
        if aktuell and sans_breite(probe, groesse) > breite:
            zeilen.append(aktuell)
            aktuell = wort
        else:
            aktuell = probe
    if aktuell:
        zeilen.append(aktuell)
    return zeilen


class Bild:
    def __init__(self) -> None:
        self.teile: list[str] = []

    def add(self, s: str) -> None:
        self.teile.append(s)

    def text(self, x: float, y: float, inhalt: str, klasse: str = "", **attr: str) -> None:
        extra = "".join(f' {k.replace("_", "-")}="{v}"' for k, v in attr.items())
        k = f' class="{klasse}"' if klasse else ""
        self.add(f'<text x="{x:.1f}" y="{y:.1f}"{k}{extra}>{escape(inhalt)}</text>')

    def absatz(self, x: float, y: float, inhalt: str, breite: float, groesse: float = 12,
               klasse: str = "klein", abstand: float = 1.4) -> float:
        """Umgebrochener Text; gibt die y-Position unter dem letzten Grundstrich zurück."""
        for zeile in umbrechen(inhalt, breite, groesse):
            self.text(x, y, zeile, klasse)
            y += groesse * abstand
        return y

    def rechteck(self, x: float, y: float, b: float, h: float, r: float = 10, klasse: str = "",
                 stil: str = "") -> None:
        k = f' class="{klasse}"' if klasse else ""
        s = f' style="{stil}"' if stil else ""
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{b:.1f}" height="{h:.1f}" rx="{r}"{k}{s}/>')

    def pfeil(self, punkte: list[tuple[float, float]], rueck: bool = False) -> None:
        d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in punkte)
        klasse = "rueck" if rueck else "pfeil"
        self.add(f'<path d="{d}" class="{klasse}" marker-end="url(#spitze)"/>')

    # --- Bausteine -----------------------------------------------------------------------

    def befehl(self, x: float, y: float, befehl: str, farbe: str, nur_mensch: bool = False) -> float:
        """Pille für einen Slash-Befehl. Gefüllt: Mensch oder Modell; Umriss mit Figur: nur Mensch."""
        b = mono_breite(befehl) + 20 + (16 if nur_mensch else 0)
        if nur_mensch:
            self.rechteck(x, y, b, 24, 12, stil=f"fill: var(--grund); stroke: var(--{farbe}); stroke-width: 1.6")
            self.mensch(x + 13, y + 12, farbe)
            self.text(x + 26, y + 16, befehl, "mono", style=f"font-size:{MONO}px; fill: var(--{farbe}); font-weight:600")
        else:
            self.rechteck(x, y, b, 24, 12, stil=f"fill: var(--{farbe})")
            self.text(x + 10, y + 16, befehl, "mono", style=f"font-size:{MONO}px; fill: var(--grund); font-weight:600")
        return b

    def mensch(self, cx: float, cy: float, farbe: str) -> None:
        self.add(f'<circle cx="{cx:.1f}" cy="{cy - 3.5:.1f}" r="2.6" style="fill: var(--{farbe})"/>')
        self.add(f'<path d="M{cx - 4.5:.1f},{cy + 5.5:.1f} a4.5,4.2 0 0 1 9,0 z" style="fill: var(--{farbe})"/>')

    def rolle(self, x: float, y: float, name: str, teil: bool = False, breite: float | None = None) -> float:
        b = breite if breite is not None else mono_breite(name, 11) + 14
        self.rechteck(x, y, b, 20, 6, "chip-teil" if teil else "chip")
        self.text(x + 7, y + 14, name, "mono t-teil" if teil else "mono", style="font-size:11px")
        return b

    def marke(self, x: float, y: float, inhalt: str, farbe: str) -> float:
        """Kleines Etikett (Werkzeug, Hook)."""
        b = mono_breite(inhalt, 10.5) + 14
        self.rechteck(x, y, b, 18, 9, stil=f"fill: var(--{farbe}-hell); stroke: var(--{farbe})")
        self.text(x + 7, y + 13, inhalt, "mono", style=f"font-size:10.5px; fill: var(--{farbe}); font-weight:600")
        return b

    def sektion(self, y: float, h: float, farbe: str, name: str, hinweis: str) -> None:
        x, b = RAND, BREITE - 2 * RAND
        self.rechteck(x, y, b, h, 16, stil=f"fill: var(--{farbe}-hell); fill-opacity: .45; stroke: var(--{farbe}); stroke-width: 1.5")
        self.rechteck(x, y, 8, h, 4, stil=f"fill: var(--{farbe})")
        self.text(x + INNEN, y + 34, name, "h2 mono", style=f"fill: var(--{farbe})")
        self.text(x + INNEN + mono_breite(name, 20) + 14, y + 34, hinweis, "klein leise")

    def svg(self, hoehe: float) -> str:
        kopf = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{BREITE}" height="{hoehe:.0f}" '
                f'viewBox="0 0 {BREITE} {hoehe:.0f}" role="img" aria-labelledby="titel beschreibung">\n'
                '<title id="titel">Prozessbild des Workflow-Pakets</title>\n'
                '<desc id="beschreibung">Plugins daily, workflow, Teil-Plugins und Werkzeuge mit ihren '
                'Skills, Rollen und Hooks und wie sie angesprochen werden.</desc>\n'
                f'<style>{STIL}</style>\n<defs><marker id="spitze" viewBox="0 0 10 10" refX="9" refY="5" '
                'markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
                '<path d="M0,0 L10,5 L0,10 z" style="fill: var(--leise)"/></marker></defs>\n'
                f'<rect width="{BREITE}" height="{hoehe:.0f}" class="grund"/>\n')
        return kopf + "\n".join(self.teile) + "\n</svg>\n"


# --- Inhalt ---------------------------------------------------------------------------------

def kopf(bild: Bild, y: float) -> float:
    bild.text(RAND, y + 30, "Das Workflow-Paket auf einen Blick", "titel")
    bild.text(RAND, y + 56, "Welche Plugins, Skills und Rollen es gibt und wie sie angesprochen werden", "untertitel")
    y += 82
    # Legende in zwei Spalten
    spalte = (BREITE - 2 * RAND) / 2
    eintraege = [
        ("befehl", "Slash-Befehl; startet auch von selbst, wenn die Aufgabe passt."),
        ("mensch", "Slash-Befehl, den nur der Mensch startet (teuer oder nach außen)."),
        ("rolle", "Rolle: Unteragent mit eigener Notizdatei und festem Schreibrecht."),
        ("teil", "Rolle aus einem Teil-Plugin (workflow-spiel, -ki, -app, -finanzen, -betrieb)."),
        ("hook", "Hook: läuft automatisch bei einem Ereignis und setzt Regeln durch."),
        ("werkzeug", "Werkzeug: Prüfprogramm oder MCP-Server für Skills und Rollen."),
    ]
    bild.rechteck(RAND, y, BREITE - 2 * RAND, 3 * 30 + 22, 12, "karte")
    for i, (art, erklaerung) in enumerate(eintraege):
        x = RAND + 18 + (i % 2) * spalte
        zy = y + 12 + (i // 2) * 30
        if art == "befehl":
            b = bild.befehl(x, zy, "/skill", "workflow")
        elif art == "mensch":
            b = bild.befehl(x, zy, "/skill", "workflow", nur_mensch=True)
        elif art == "rolle":
            b = bild.rolle(x, zy + 2, "rolle")
        elif art == "teil":
            b = bild.rolle(x, zy + 2, "rolle", teil=True)
        else:
            b = bild.marke(x, zy + 3, art, art)
        bild.text(x + 96, zy + 16, erklaerung, "klein")
        del b
    return y + 3 * 30 + 22


def daily(bild: Bild, y: float) -> float:
    h = 364
    bild.sektion(y, h, "daily", "daily", "für jede Sitzung · nach der Installation an · ohne Rollen-Teams")
    x0 = RAND + INNEN
    breite = BREITE - 2 * RAND - 2 * INNEN
    oy = y + 58
    # Kreislauf einer Sitzung
    bild.text(x0, oy + 4, "Kreislauf einer Sitzung", "h3")
    ky = oy + 18
    luecke = 46
    kb = [(breite - 2 * luecke) * 0.3, (breite - 2 * luecke) * 0.4, (breite - 2 * luecke) * 0.3]
    xs = [x0, x0 + kb[0] + luecke, x0 + kb[0] + kb[1] + 2 * luecke]
    kh = 124
    for x, b in zip(xs, kb):
        bild.rechteck(x, ky, b, kh, 10, "karte")
    bild.text(xs[0] + 14, ky + 24, "1  Anfangen", "h3")
    bild.befehl(xs[0] + 14, ky + 36, "/daily:weiter", "daily")
    bild.absatz(xs[0] + 14, ky + 80, "gleicht die letzte Übergabe mit dem Repository ab und nennt den nächsten Schritt",
                kb[0] - 28, 11.5)
    bild.text(xs[1] + 14, ky + 24, "2  Arbeiten", "h3")
    b = bild.befehl(xs[1] + 14, ky + 36, "/daily:fehlersuche", "daily")
    bild.text(xs[1] + 22 + b, ky + 52, "erst die Ursache, dann der Fix mit Test", "mini leise")
    b = bild.befehl(xs[1] + 14, ky + 68, "/daily:kleine-aenderung", "daily", nur_mensch=True)
    bild.pfeil([(xs[1] + 14 + b + 4, ky + 80), (xs[1] + 14 + b + 22, ky + 80)])
    r = bild.rolle(xs[1] + 14 + b + 26, ky + 70, "pruefer")
    bild.text(xs[1] + 14 + b + 32 + r, ky + 84, "frische Prüfung", "mini leise")
    bild.text(xs[1] + 14, ky + 106, "Test zuerst, dann Prüfbefehl", "mini leise")
    bild.text(xs[2] + 14, ky + 24, "3  Aufhören", "h3")
    bild.befehl(xs[2] + 14, ky + 36, "/daily:uebergabe", "daily")
    bild.absatz(xs[2] + 14, ky + 80, "hält Stand, Pfade, Belege, Offenes und den nächsten Schritt fest",
                kb[2] - 28, 11.5)
    for i in range(2):
        bild.pfeil([(xs[i] + kb[i] + 4, ky + kh / 2), (xs[i + 1] - 4, ky + kh / 2)])
    unten = ky + kh
    bild.pfeil([(xs[2] + kb[2] / 2, unten + 4), (xs[2] + kb[2] / 2, unten + 22),
                (xs[0] + kb[0] / 2, unten + 22), (xs[0] + kb[0] / 2, unten + 6)], rueck=True)
    bild.text(xs[1] + kb[1] / 2, unten + 17, "nächste Sitzung: dasselbe Übergabeformat liest auch /workflow:weiter",
              "mini leise", text_anchor="middle")
    # Hooks darunter
    hy = unten + 44
    bild.text(x0, hy + 4, "Hooks, automatisch", "h3")
    hooks = [
        ("Sitzungsstart", "claude-md", "Hinweis, wenn die CLAUDE.md fehlt, falsch geschrieben oder sehr lang ist"),
        ("vor git commit", "vor-commit", "Der Prüfbefehl des Projekts muss grün sein, sonst kein Commit"),
        ("jeder Bash-Befehl", "rtk", "Kürzere Befehlsausgaben, wenn rtk installiert ist"),
    ]
    hb = (breite - 2 * 14) / 3
    for i, (wann, name, was) in enumerate(hooks):
        hx = x0 + i * (hb + 14)
        bild.rechteck(hx, hy + 16, hb, 74, 10, stil="fill: var(--hook-hell); stroke: var(--hook)")
        m = bild.marke(hx + 10, hy + 26, name, "hook")
        bild.text(hx + 18 + m, hy + 39, wann, "mini mono leise")
        bild.absatz(hx + 10, hy + 64, was, hb - 20, 11.5, "mini", 1.35)
    return y + h


def phasenkarte(bild: Bild, x: float, y: float, b: float, h: float, nummer: int, titel: str, skill: str,
                rollen: list[dict[str, str]], werkzeuge: list[str], uebergabe: str) -> None:
    bild.rechteck(x, y, b, h, 12, "karte")
    bild.add(f'<path d="M{x:.1f},{y + 12:.1f} a12,12 0 0 1 12,-12 h{b - 24:.1f} a12,12 0 0 1 12,12 v22 h{-b:.1f} z" '
             'style="fill: var(--workflow)"/>')
    bild.text(x + 12, y + 23, f"{nummer}  {titel.upper()}", "h3", style="fill: var(--grund); letter-spacing: .5px")
    bild.befehl(x + 10, y + 44, f"/workflow:{skill}", "workflow", nur_mensch=skill in NUR_MENSCH)
    ry = y + 78
    for r in rollen:
        bild.rolle(x + 10, ry, r["name"], teil=r["plugin"] != "workflow", breite=b - 20)
        ry += 23
    ry += 4
    wx = x + 10
    for w in werkzeuge:
        wx += bild.marke(wx, ry, w, "werkzeug") + 6
    if werkzeuge:
        ry += 24
    bild.add(f'<line x1="{x + 10:.1f}" y1="{y + h - 46:.1f}" x2="{x + b - 10:.1f}" y2="{y + h - 46:.1f}" '
             'style="stroke: var(--linie)"/>')
    bild.absatz(x + 12, y + h - 28, f"→ {uebergabe}", b - 24, 11.5, "klein leise", 1.3)


def karten_hoehe(anzahl_rollen: int, werkzeuge: bool) -> float:
    return 78 + anzahl_rollen * 23 + 4 + (24 if werkzeuge else 0) + 52


def werkzeuge_der_phase(rollen: list[dict[str, str]], phase: str) -> list[str]:
    w = []
    if any("spuernase" in r.get("tools", "") for r in rollen):
        w.append("spuernase")
    if phase in ("backlog", "abnahme"):
        w.append("backlog-check")
    if phase == "abnahme":
        w.append("a11y-supertest")
    return w


def phasen_rollen(alle: list[dict[str, str]], phase: str, workflow: str) -> list[dict[str, str]]:
    return [r for r in alle if phase in liste(r["phase"]) and workflow in liste(r["workflow"])]


def produkt(bild: Bild, alle: list[dict[str, str]], x0: float, y: float, breite: float) -> float:
    daten = WORKFLOWS["produkt"]
    phasen = daten["phasen"]
    luecke = 32
    b = (breite - 3 * luecke) / 4
    rollen = {p[0]: phasen_rollen(alle, p[0], "produkt") for p in phasen}
    werkzeuge = {p[0]: werkzeuge_der_phase(rollen[p[0]], p[0]) for p in phasen}
    h1 = max(karten_hoehe(len(rollen[p[0]]), bool(werkzeuge[p[0]])) for p in phasen[:4])
    h2 = max(karten_hoehe(len(rollen[p[0]]), bool(werkzeuge[p[0]])) for p in phasen[4:])
    reihe_luecke = 74
    y2 = y + h1 + reihe_luecke
    orte: dict[str, tuple[float, float, float]] = {}
    for i, (phase, titel, skill, uebergabe) in enumerate(phasen):
        if i < 4:
            x, yy, h = x0 + i * (b + luecke), y, h1
        else:
            x, yy, h = x0 + (7 - i) * (b + luecke), y2, h2  # zweite Reihe läuft zurück
        orte[phase] = (x, yy, h)
        phasenkarte(bild, x, yy, b, h, i + 1, titel, skill, rollen[phase], werkzeuge[phase], uebergabe)
    # Übergaben
    for i in range(3):
        x, yy, _ = orte[phasen[i][0]]
        bild.pfeil([(x + b + 4, yy + 17), (x + b + luecke - 4, yy + 17)])
    for i in range(4, 7):
        x, yy, _ = orte[phasen[i][0]]
        bild.pfeil([(x - 4, yy + 17), (x - luecke + 4, yy + 17)])
    # Entwicklung → Abnahme (senkrecht, rechts)
    x, _, _ = orte["entwicklung"]
    mitte = y + h1 + reihe_luecke / 2
    bild.pfeil([(x + b * 0.35, y + h1 + 4), (x + b * 0.35, y2 - 4)])
    # Rückwege
    bild.pfeil([(x + b * 0.65, y2 - 4), (x + b * 0.65, y + h1 + 4)], rueck=True)
    bild.text(x + b * 0.65 + 6, mitte + 4, "nicht abgenommen", "mini leise")
    xp, _, _ = orte["pilot"]
    xb, _, _ = orte["backlog"]
    bild.pfeil([(xp + b * 0.5, y2 - 4), (xb + b * 0.5, y + h1 + 4)], rueck=True)
    bild.text(xp + b * 0.5 + 6, mitte - 6, "Befunde ändern", "mini leise")
    bild.text(xp + b * 0.5 + 6, mitte + 8, "das nächste Release", "mini leise")
    xr, _, _ = orte["review"]
    bild.pfeil([(xr + b * 0.75, y2 - 4), (xr + b * 0.75, mitte + 14), (x + b * 0.5, mitte + 14),
                (x + b * 0.5, y + h1 + 4)], rueck=True)
    bild.text(xr + b * 0.75 + 6, mitte + 28, "Arbeitspakete", "mini leise")
    xn, _, _ = orte["nachziehen"]
    bild.pfeil([(xn + b * 0.5, y2 - 4), (xn + b * 0.5, y + h1 + 4)], rueck=True)
    bild.text(xn + b * 0.5 + 6, mitte + 4, "Lessons Learned", "mini leise")
    return y2 + h2


def spiel(bild: Bild, alle: list[dict[str, str]], x0: float, y: float, breite: float) -> float:
    daten = WORKFLOWS["spiel"]
    phasen = daten["phasen"]
    luecke = 32
    b = (breite - 3 * luecke) / 4
    rollen = {p[0]: phasen_rollen(alle, p[0], "spiel") for p in phasen}
    werkzeuge = {p[0]: werkzeuge_der_phase(rollen[p[0]], p[0]) for p in phasen[:3]}
    h = max(karten_hoehe(len(rollen[p[0]]), bool(werkzeuge[p[0]])) for p in phasen[:3])
    for i, (phase, titel, skill, uebergabe) in enumerate(phasen[:3]):
        x = x0 + i * (b + luecke)
        phasenkarte(bild, x, y, b, h, i + 1, titel, skill, rollen[phase], werkzeuge[phase], uebergabe)
        if i < 2:
            bild.pfeil([(x + b + 4, y + 17), (x + b + luecke - 4, y + 17)])
    # Rest: dieselben Team-Skills wie im Produkt-Workflow, dazu Spielrollen
    x = x0 + 3 * (b + luecke)
    bild.rechteck(x, y, b, h, 12, stil="fill: var(--karte); stroke: var(--workflow); stroke-dasharray: 6 4")
    bild.text(x + 12, y + 23, "4–8  WEITER WIE OBEN", "h3", style="fill: var(--workflow)")
    ty = bild.absatz(x + 12, y + 44, "Einbau, Abnahme, Spieltest, Stand-Review und Nachziehen nutzen dieselben "
                     "Team-Skills. Dazu kommen Spielrollen:", b - 24, 11.5)
    produkt_namen = {p[0]: {r["name"] for r in phasen_rollen(alle, p[0], "produkt")} for p in phasen}
    ty += 2
    for phase, titel, _, _ in phasen[3:]:
        neu = [r for r in rollen[phase] if r["name"] not in produkt_namen[phase]]
        if not neu:
            continue
        bild.text(x + 12, ty + 4, titel, "mini leise")
        ty += 10
        for r in neu[:4]:
            bild.rolle(x + 10, ty, r["name"], teil=r["plugin"] != "workflow", breite=b - 20)
            ty += 23
        if len(neu) > 4:
            bild.text(x + 12, ty + 10, f"… und {len(neu) - 4} weitere", "mini leise")
            ty += 18
        ty += 8
    bild.pfeil([(x0 + 3 * (b + luecke) - luecke + 4, y + 17), (x - 4, y + 17)])
    return y + max(h, ty - y + 8)


def spiel_hoehe(alle: list[dict[str, str]]) -> float:
    phasen = WORKFLOWS["spiel"]["phasen"]
    rollen = {p[0]: phasen_rollen(alle, p[0], "spiel") for p in phasen}
    return max(karten_hoehe(len(rollen[p[0]]), bool(werkzeuge_der_phase(rollen[p[0]], p[0])))
               for p in phasen[:3])


def module(bild: Bild, alle: list[dict[str, str]], x0: float, y: float, breite: float) -> float:
    luecke = 16
    namen = list(MODULE)
    b = (breite - (len(namen) - 1) * luecke) / len(namen)
    gruppen = {m: [r for r in alle if r.get("set") == m] for m in namen}
    h = 80 + max(len(g) for g in gruppen.values()) * 23 + 8
    for i, m in enumerate(namen):
        x = x0 + i * (b + luecke)
        bild.rechteck(x, y, b, h, 12, "karte")
        plugin = gruppen[m][0]["plugin"] if gruppen[m] else ""
        bild.text(x + 12, y + 22, m, "h3 mono")
        bild.text(x + 12 + mono_breite(m, 14) + 8, y + 22, f"aus {plugin}", "mini t-teil")
        bild.absatz(x + 12, y + 42, MODULE[m], b - 24, 11, "mini leise", 1.3)
        ry = y + 72
        for r in gruppen[m]:
            bild.rolle(x + 10, ry, r["name"], teil=r["plugin"] != "workflow", breite=b - 20)
            ry += 23
    return y + h


def ablauf_team(bild: Bild, x0: float, y: float, breite: float) -> float:
    schritte = [
        ("Eingangsprüfung", "Fehlt dem Projekt etwas für die Phase, startet das Team nicht"),
        ("Auftrag", "gemeinsam für alle Rollen: Gegenstand, Stand, Umfang, Schreibziele je Rolle"),
        ("Rollen parallel", "je Rolle ein Unteragent mit eigener Notizdatei und Belegen"),
        ("Zusammenführen", "die Hauptsitzung leitet, zählt jeden Fund einmal"),
        ("reality-checker", "prüft das fertige Ergebnis zuletzt gegen die Belege"),
        ("Übergabe", "Dokument, mit dem die nächste Phase ohne Rückfrage weiterkommt"),
    ]
    luecke = 22
    b = (breite - (len(schritte) - 1) * luecke) / len(schritte)
    h = 92
    for i, (titel, was) in enumerate(schritte):
        x = x0 + i * (b + luecke)
        bild.rechteck(x, y, b, h, 10, stil="fill: var(--grund); stroke: var(--workflow)")
        bild.add(f'<circle cx="{x + 18:.1f}" cy="{y + 19:.1f}" r="10" style="fill: var(--workflow)"/>')
        bild.text(x + 18, y + 23.5, str(i + 1), "klein", style="fill: var(--grund); font-weight:700",
                  text_anchor="middle")
        bild.text(x + 34, y + 24, titel, "klein mono" if titel == "reality-checker" else "klein",
                  style="font-weight:700")
        bild.absatz(x + 10, y + 46, was, b - 20, 11, "mini leise", 1.35)
        if i:
            bild.pfeil([(x - luecke + 3, y + h / 2), (x - 3, y + h / 2)])
    return y + h


def workflow(bild: Bild, alle: list[dict[str, str]], y: float) -> float:
    start = y
    x0 = RAND + INNEN
    breite = BREITE - 2 * RAND - 2 * INNEN
    teile: list[tuple[str, float]] = []  # Platzhalter für die Sektion, Höhe kennen wir erst am Ende
    index = len(bild.teile)
    y += 58
    # Einstieg und Werkzeugkasten
    bild.text(x0, y + 4, "Einmal je Projekt", "h3")
    b = bild.befehl(x0, y + 16, "/workflow:projekt-einrichten", "workflow")
    bild.pfeil([(x0 + b + 6, y + 28), (x0 + b + 30, y + 28)])
    bild.text(x0 + b + 36, y + 32, ".claude/workflow.json: Workflow produkt oder spiel, Module, Prüfbefehl",
              "klein mono", style="font-size:11.5px")
    y += 62
    bild.text(x0, y + 4, "Jederzeit", "h3")
    zeile = [
        ("/workflow:wer", False, "wer passt zu meiner Aufgabe?"),
        ("/workflow:bauplan", False, "Regeln für jedes Team"),
        ("/workflow:graph", False, "Story → Code → Test → Doku"),
    ]
    x = x0
    for befehl, mensch, was in zeile:
        b = bild.befehl(x, y + 16, befehl, "workflow", nur_mensch=mensch)
        bild.text(x + b + 8, y + 32, was, "mini leise")
        x += b + 8 + sans_breite(was, 11) + 28
    y += 58
    bild.text(x0, y + 4, "In der Sitzung (wie daily, mit Rollen; dasselbe Übergabeformat)", "h3")
    x = x0
    for befehl, mensch in [("/workflow:weiter", False), ("/workflow:uebergabe", False),
                           ("/workflow:fehlersuche", False), ("/workflow:kleine-aenderung", True)]:
        x += bild.befehl(x, y + 16, befehl, "workflow", nur_mensch=mensch) + 12
    y += 58
    # Drei Ebenen
    bild.text(x0, y + 4, "Drei Wege, Rollen anzusprechen", "h3")
    ebenen = [
        ("Rolle einzeln", "„Lass den pricing-analyst den Preis prüfen“: eine Frage, eine zweite Meinung"),
        ("Team einer Phase", "ein Team-Skill startet mehrere Rollen und liefert ein belegtes Ergebnis"),
        ("ganzer Workflow", "die Phasen unten der Reihe nach, von der Idee bis zum Review"),
    ]
    eb = (breite - 2 * 16) / 3
    for i, (titel, was) in enumerate(ebenen):
        ex = x0 + i * (eb + 16)
        bild.rechteck(ex, y + 16, eb, 62, 10, "karte")
        bild.text(ex + 12, y + 38, titel, "klein", style="font-weight:700")
        bild.absatz(ex + 12, y + 56, was, eb - 24, 11.5, "mini leise", 1.35)
    y += 96
    bild.text(x0, y + 4, "So läuft jeder Team-Skill", "h3")
    y = ablauf_team(bild, x0, y + 16, breite) + 34
    # Produkt
    bild.text(x0, y + 4, "Workflow produkt: Produktentwicklung", "h3")
    bild.text(x0 + 290, y + 4, "durchgezogen: Übergabe · gestrichelt: Rückweg · Etiketten: genutzte Werkzeuge",
              "mini leise")
    y = produkt(bild, alle, x0, y + 18, breite) + 36
    # Spiel
    bild.text(x0, y + 4, "Workflow spiel: Spieleentwicklung", "h3")
    bild.text(x0 + 290, y + 4, "Rollen aus workflow-spiel", "mini t-teil")
    y = spiel(bild, alle, x0, y + 18, breite) + 36
    # Module
    bild.text(x0, y + 4, "Module: je Projekt zuschalten, ihre Rollen kommen in den passenden Phasen dazu", "h3")
    y = module(bild, alle, x0, y + 18, breite) + 36
    # Hooks
    bild.text(x0, y + 4, "Hooks: setzen die Regeln durch, ohne dass jemand sie aufruft", "h3")
    hooks = [
        ("Write, Edit", "schreibrecht", "Eine Rolle schreibt nur in ihren Bereich: Notizen, Tests, Doku oder Code."),
        ("Bash", "befehle", "Rollen dürfen nicht committen oder pushen; Prüfbefehl vor jedem Commit; Schutzregeln."),
        ("gh pr", "pullrequest", "Pull Requests nur als Entwurf, Text aus einer Datei, ohne schließende Schlüsselwörter."),
        ("Rolle startet, endet", "nachpruefung", "Vergleicht git status: was eine Rolle außerhalb ihres Bereichs ändert, nimmt sie zurück."),
        ("Bash", "rtk", "Kürzere Befehlsausgaben; gleich wie in daily und nur einmal je Befehl."),
    ]
    hb = (breite - 4 * 14) / 5
    hh = 116
    for i, (wann, name, was) in enumerate(hooks):
        hx = x0 + i * (hb + 14)
        bild.rechteck(hx, y + 18, hb, hh, 10, stil="fill: var(--hook-hell); stroke: var(--hook)")
        bild.marke(hx + 10, y + 28, name, "hook")
        bild.text(hx + 10, y + 64, wann, "mini mono leise")
        bild.absatz(hx + 10, y + 82, was, hb - 20, 11, "mini", 1.35)
    y += 18 + hh + 24
    hoehe = y - start
    # Sektion als Hintergrund vor den Inhalt setzen
    inhalt = bild.teile[index:]
    del bild.teile[index:]
    bild.sektion(start, hoehe, "workflow", "workflow",
                 "Teams aus Rollen von der Idee bis zum Review · je Projekt einschalten · bringt daily und Spürnase mit")
    bild.teile.extend(inhalt)
    del teile
    return y


def werkzeuge(bild: Bild, alle: list[dict[str, str]], y: float) -> float:
    h = 236
    bild.sektion(y, h, "werkzeug", "werkzeuge", "liegen als Kopie im Paket · einzeln installierbar, wenn workflow aus ist")
    x0 = RAND + INNEN
    breite = BREITE - 2 * RAND - 2 * INNEN
    recherche = [r["name"] for r in alle if "spuernase" in r.get("tools", "")]
    karten = [
        ("spuernase", "MCP-Server, startet mit workflow",
         "Web-Recherche ohne API-Schlüssel: Meta-Suche, jede URL lesen, auch PDF. Braucht uv.",
         f"{len(recherche)} Rollen mit Web-Recherche nutzen ihn zuerst, etwa:",
         ["pricing-analyst", "ux-researcher"]),
        ("backlog-check", "/backlog-check:backlog-check",
         "Prüft das Backlog gegen feste Regeln, ohne KI: Kriterien, Größe, Abhängigkeiten, Dubletten.",
         "team-backlog lässt es vor dem reality-checker laufen, team-abnahme legt die Ausgabe als Beleg ab.",
         []),
        ("accessibility", "/accessibility:a11y-supertest",
         "Barrierefreiheits-Supertest nach WCAG 2.2 AA und EN 301 549 mit axe-core und Playwright.",
         "team-abnahme startet ihn bei neuer Oberfläche; den Bericht bewertet:",
         ["accessibility-auditor"]),
    ]
    luecke = 18
    b = (breite - 2 * luecke) / 3
    for i, (name, aufruf, was, wie, rollen) in enumerate(karten):
        x = x0 + i * (b + luecke)
        ky = y + 54
        bild.rechteck(x, ky, b, h - 72, 12, stil="fill: var(--grund); stroke: var(--werkzeug)")
        bild.marke(x + 12, ky + 12, name, "werkzeug")
        if aufruf.startswith("/"):
            bild.befehl(x + 12, ky + 40, aufruf, "werkzeug")
        else:
            bild.text(x + 12, ky + 57, aufruf, "klein", style="font-weight:700; fill: var(--werkzeug)")
        ty = bild.absatz(x + 12, ky + 86, was, b - 24, 11.5, "mini", 1.35)
        ty = bild.absatz(x + 12, ty + 4, wie, b - 24, 11.5, "mini leise", 1.35)
        rx = x + 12
        for r in rollen:
            rx += bild.rolle(rx, ty - 6, r) + 6
    return y + h


def erzeugen() -> str:
    alle, fehler = rollen_laden()
    if fehler:
        raise SystemExit("Kopfzeilen der Rollen fehlerhaft:\n" + "\n".join(fehler))
    bild = Bild()
    y = kopf(bild, 18) + 24
    y = daily(bild, y) + 24
    y = workflow(bild, alle, y) + 24
    y = werkzeuge(bild, alle, y) + 20
    bild.text(BREITE - RAND, y + 4, "Erzeugt von tools/prozessbild.py aus den Kopfzeilen der Rollen",
              "mini leise", text_anchor="end")
    return bild.svg(y + 22)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--pruefen", action="store_true", help="nur prüfen, ob das Bild aktuell ist")
    args = parser.parse_args()
    neu = erzeugen()
    if args.pruefen:
        alt = ZIEL.read_text(encoding="utf-8") if ZIEL.exists() else ""
        if alt != neu:
            print(f"{ZIEL.relative_to(WURZEL)} ist veraltet: python3 tools/prozessbild.py", file=sys.stderr)
            return 1
        print("Prozessbild aktuell.")
        return 0
    ZIEL.parent.mkdir(parents=True, exist_ok=True)
    ZIEL.write_text(neu, encoding="utf-8")
    print(f"geschrieben: {ZIEL.relative_to(WURZEL)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
