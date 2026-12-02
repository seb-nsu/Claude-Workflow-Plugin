"""Aufbau des Plugins: Manifeste, Kopfzeilen der Skills und Rollen, Verweise der Hooks."""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent


def kopf(datei: Path) -> dict[str, str]:
    treffer = re.match(r"---\n(.*?)\n---\n", datei.read_text(encoding="utf-8"), re.S)
    assert treffer, f"{datei} hat keine Kopfzeilen"
    return dict(re.findall(r"^([\w-]+):\s*(.*)$", treffer.group(1), re.M))


class Struktur(unittest.TestCase):
    def test_manifeste(self) -> None:
        plugin = json.loads((WURZEL / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        # Der Marketplace liegt an der Wurzel des Pakets (zwei Ebenen höher).
        markt = json.loads((WURZEL.parent.parent / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
        self.assertEqual(plugin["name"], "daily")
        eintrag = next(p for p in markt["plugins"] if p["name"] == "daily")
        self.assertEqual(eintrag["source"], "./plugins/daily")

    def test_skills(self) -> None:
        skills = sorted(p.parent.name for p in (WURZEL / "skills").glob("*/SKILL.md"))
        self.assertEqual(skills, ["fehlersuche", "kleine-aenderung", "uebergabe", "weiter"])
        for name in skills:
            k = kopf(WURZEL / "skills" / name / "SKILL.md")
            self.assertEqual(k["name"], name)
            # Beschreibungen werden in jeder Sitzung geladen: kurz halten.
            self.assertLess(len(k["description"]), 500, name)

    def test_verweise_auf_skills_existieren(self) -> None:
        bekannt = {p.parent.name for p in (WURZEL / "skills").glob("*/SKILL.md")} | {"pruefer"}
        for datei in list((WURZEL / "skills").glob("*/SKILL.md")) + list((WURZEL / "agents").glob("*.md")):
            for name in re.findall(r"daily:([\w-]+)", datei.read_text(encoding="utf-8")):
                self.assertIn(name, bekannt, f"{datei}: daily:{name}")
            self.assertNotIn("workflow:", datei.read_text(encoding="utf-8").replace("workflow.json", ""), datei)

    def test_rolle(self) -> None:
        k = kopf(WURZEL / "agents" / "pruefer.md")
        self.assertEqual(k["name"], "pruefer")
        self.assertNotIn("Write", k["tools"])
        self.assertNotIn("Edit", k["tools"])

    def test_hooks_verweisen_auf_vorhandene_skripte(self) -> None:
        daten = json.loads((WURZEL / "hooks" / "hooks.json").read_text(encoding="utf-8"))
        for gruppen in daten["hooks"].values():
            for gruppe in gruppen:
                for hook in gruppe["hooks"]:
                    name = re.search(r"/hooks/([\w.-]+)", hook["command"]).group(1)
                    self.assertTrue((WURZEL / "hooks" / name).exists(), name)


if __name__ == "__main__":
    unittest.main()
