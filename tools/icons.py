#!/usr/bin/env python3
"""Icons der Plugins erzeugen (.claude-plugin/icon.png, 512 × 512 px).

Schlichte Platzhalter: farbige Fläche mit Kürzel. Wer eigene Bilder hat, legt sie an dieselbe
Stelle (quadratisches PNG, 512 bis 2048 px, unter 2 MB). Braucht Pillow; nur von Hand aufrufen:
    python3 tools/icons.py
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

WURZEL = Path(__file__).resolve().parent.parent
GROESSE = 512
SCHRIFT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# Ordner des Plugins: (Hintergrund, Kürzel, Zusatz unten)
ICONS = {
    ".": ("#3b4cc0", "W", ""),
    "plugins/daily": ("#0f8b7e", "D", ""),
    "plugins/spuernase": ("#c26a12", "S", ""),
    "plugins/backlog-check": ("#2f7d32", "B", ""),
    "plugins/accessibility": ("#1f5fa8", "A", ""),
    "plugins/workflow-spiel": ("#5b3fa8", "W", "Spiel"),
    "plugins/workflow-ki": ("#5b3fa8", "W", "KI"),
    "plugins/workflow-app": ("#5b3fa8", "W", "App"),
    "plugins/workflow-finanzen": ("#5b3fa8", "W", "Finanzen"),
    "plugins/workflow-betrieb": ("#5b3fa8", "W", "Betrieb"),
    "plugins/workflow-ruhend": ("#6b6f80", "W", "Reserve"),
}


def zeichnen(farbe: str, kuerzel: str, zusatz: str) -> Image.Image:
    bild = Image.new("RGBA", (GROESSE, GROESSE), (0, 0, 0, 0))
    stift = ImageDraw.Draw(bild)
    stift.rounded_rectangle((0, 0, GROESSE - 1, GROESSE - 1), radius=96, fill=farbe)
    gross = ImageFont.truetype(SCHRIFT, 300 if not zusatz else 250)
    hoehe = 230 if zusatz else GROESSE // 2
    stift.text((GROESSE // 2, hoehe), kuerzel, font=gross, fill="white", anchor="mm")
    if zusatz:
        klein = ImageFont.truetype(SCHRIFT, 64 if len(zusatz) < 7 else 56)
        stift.text((GROESSE // 2, 420), zusatz, font=klein, fill="white", anchor="mm")
    return bild


def main() -> None:
    for ordner, (farbe, kuerzel, zusatz) in ICONS.items():
        ziel = WURZEL / ordner / ".claude-plugin" / "icon.png"
        zeichnen(farbe, kuerzel, zusatz).save(ziel, optimize=True)
        print(ziel.relative_to(WURZEL))


if __name__ == "__main__":
    main()
