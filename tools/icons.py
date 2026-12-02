#!/usr/bin/env python3
"""Generate the plugins' icons (.claude-plugin/icon.png, 512 × 512 px).

Plain placeholders: coloured area with an abbreviation. Whoever has their own images puts them in the same
place (square PNG, 512 to 2048 px, under 2 MB). Needs Pillow; call by hand only:
    python3 tools/icons.py
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SIZE = 512
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# Folder of the plugin: (background, abbreviation, label below)
ICONS = {
    ".": ("#3b4cc0", "W", ""),
    "plugins/daily": ("#0f8b7e", "D", ""),
    "plugins/spuernase": ("#c26a12", "S", ""),
    "plugins/backlog-check": ("#2f7d32", "B", ""),
    "plugins/accessibility": ("#1f5fa8", "A", ""),
    "plugins/workflow-game": ("#5b3fa8", "W", "Game"),
    "plugins/workflow-ai": ("#5b3fa8", "W", "AI"),
    "plugins/workflow-app": ("#5b3fa8", "W", "App"),
    "plugins/workflow-finance": ("#5b3fa8", "W", "Finance"),
    "plugins/workflow-ops": ("#5b3fa8", "W", "Ops"),
    "plugins/workflow-dormant": ("#6b6f80", "W", "Reserve"),
}


def draw(colour: str, abbreviation: str, label: str) -> Image.Image:
    image = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    pen = ImageDraw.Draw(image)
    pen.rounded_rectangle((0, 0, SIZE - 1, SIZE - 1), radius=96, fill=colour)
    large = ImageFont.truetype(FONT, 300 if not label else 250)
    height = 230 if label else SIZE // 2
    pen.text((SIZE // 2, height), abbreviation, font=large, fill="white", anchor="mm")
    if label:
        small = ImageFont.truetype(FONT, 64 if len(label) < 7 else 56)
        pen.text((SIZE // 2, 420), label, font=small, fill="white", anchor="mm")
    return image


def main() -> None:
    for folder, (colour, abbreviation, label) in ICONS.items():
        target = ROOT / folder / ".claude-plugin" / "icon.png"
        draw(colour, abbreviation, label).save(target, optimize=True)
        print(target.relative_to(ROOT))


if __name__ == "__main__":
    main()
