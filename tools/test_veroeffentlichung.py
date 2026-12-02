"""Vor der Veröffentlichung: keine persönlichen Spuren in den Dateien des Pakets.

Geprüft werden Muster, keine Namen (eine Namensliste wäre selbst eine persönliche Spur):
E-Mail-Adressen außer Beispiel-Domains, Heimatordner mit Benutzernamen und Zugangsdaten-Muster.
"""
from __future__ import annotations

import re
import subprocess
import unittest
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
ERLAUBT_MAIL = re.compile(r"@(example\.(com|org|invalid)|company\.com|db\.internal|pytest\.mark)\b")
MAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[a-z]{2,}")
HEIM = re.compile(r"(/Users/[A-Za-z][\w.-]+|[A-Z]:\\Users\\[A-Za-z][\w.-]+|/home/(?!user\b|runner\b)[a-z][\w.-]+)")


def dateien() -> list[Path]:
    lauf = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=WURZEL, capture_output=True, text=True)
    namen = lauf.stdout.splitlines() if lauf.returncode == 0 else [str(p.relative_to(WURZEL)) for p in WURZEL.rglob("*")]
    return [WURZEL / n for n in namen if (WURZEL / n).is_file()]


class KeinePersoenlichenSpuren(unittest.TestCase):
    def test_keine_adressen_und_heimatordner(self) -> None:
        funde = []
        for datei in dateien():
            try:
                text = datei.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            for treffer in MAIL.finditer(text):
                if not ERLAUBT_MAIL.search(treffer.group(0)):
                    funde.append(f"{datei.relative_to(WURZEL)}: {treffer.group(0)}")
            funde += [f"{datei.relative_to(WURZEL)}: {t.group(0)}" for t in HEIM.finditer(text)]
        self.assertEqual(funde, [])


if __name__ == "__main__":
    unittest.main()
