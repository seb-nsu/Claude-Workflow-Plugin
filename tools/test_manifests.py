"""Die drei Manifeste (Claude Code, Marketplace, offenes Format) widersprechen sich nicht."""
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
KERN = "Teams aus Rollen für jede Phase von der Idee bis zum Review"
# Eigene Plugins im selben Paket, ohne Rollen des Workflow-Plugins.
EIGENSTAENDIG = {"daily", "spuernase", "backlog-check", "accessibility"}


def lesen(pfad: str) -> dict:
    return json.loads((WURZEL / pfad).read_text(encoding="utf-8"))


class Manifeste(unittest.TestCase):
    def setUp(self) -> None:
        self.claude = lesen(".claude-plugin/plugin.json")
        self.offen = lesen("plugin.json")
        self.markt = lesen(".claude-plugin/marketplace.json")
        self.markt_offen = lesen(".agents/plugins/marketplace.json")

    def test_name_und_herkunft_gleich(self) -> None:
        self.assertEqual(self.claude["name"], self.offen["name"])
        self.assertEqual(self.claude.get("repository"), self.offen.get("repository"))
        self.assertEqual(self.claude.get("author"), self.offen.get("author"))
        self.assertEqual(self.markt["name"], self.markt_offen["name"])
        for markt in (self.markt, self.markt_offen):
            self.assertIn(self.claude["name"], [p["name"] for p in markt["plugins"]])

    def test_beschreibungen_haben_denselben_kern(self) -> None:
        eintrag = next(p for p in self.markt["plugins"] if p["name"] == self.claude["name"])
        for text in (self.claude["description"], self.offen["description"], eintrag["description"]):
            self.assertIn(KERN, text)

    def test_teil_plugins_stehen_im_marketplace(self) -> None:
        eintraege = {p["name"]: p for p in self.markt["plugins"]}
        teile = sorted(WURZEL.glob("plugins/*/.claude-plugin/plugin.json"))
        self.assertEqual({d.parent.parent.name for d in teile} & EIGENSTAENDIG, EIGENSTAENDIG)
        self.assertTrue(teile)
        for datei in teile:
            daten = json.loads(datei.read_text(encoding="utf-8"))
            self.assertEqual(daten["name"], datei.parent.parent.name)
            self.assertIn(daten["name"], eintraege)
            self.assertEqual(eintraege[daten["name"]]["source"], f"./plugins/{daten['name']}")
            if daten["name"] not in EIGENSTAENDIG:
                self.assertTrue(daten["name"].startswith("workflow-"), "Präfix workflow- nötig, sonst greift der Hook nicht")

    def test_daily_an_workflow_optional_und_haengt_von_daily_ab(self) -> None:
        eintraege = {p["name"]: p for p in self.markt["plugins"]}
        self.assertIs(eintraege["daily"].get("defaultEnabled", True), True)
        self.assertEqual(self.claude.get("dependencies"), ["daily"])
        for name, eintrag in eintraege.items():
            if name.startswith("workflow"):
                self.assertIs(eintrag.get("defaultEnabled"), False, name)
            if name.startswith("workflow-"):
                daten = lesen(f"plugins/{name}/.claude-plugin/plugin.json")
                self.assertEqual(daten.get("dependencies"), ["workflow"], name)

    def test_veroeffentlichung_vollstaendig(self) -> None:
        self.assertTrue((WURZEL / "LICENSE").exists())
        for datei in [WURZEL / ".claude-plugin/plugin.json", *WURZEL.glob("plugins/*/.claude-plugin/plugin.json")]:
            daten = json.loads(datei.read_text(encoding="utf-8"))
            for feld in ("description", "author", "homepage", "repository", "license"):
                self.assertIn(feld, daten, f"{datei}: {feld}")

    def test_spuernase_aus_dem_paket(self) -> None:
        # Spürnase startet aus dem Paket, nicht aus einem weiteren Repository.
        for datei, wurzel in ((".mcp.json", "${CLAUDE_PLUGIN_ROOT}/plugins/spuernase/quelle"),
                              ("plugins/spuernase/.mcp.json", "${CLAUDE_PLUGIN_ROOT}/quelle")):
            server = lesen(datei)["mcpServers"]["spuernase"]
            self.assertTrue(server["args"][1].startswith(wurzel + "["), datei)
        quelle = WURZEL / "plugins" / "spuernase" / "quelle"
        herkunft = json.loads((quelle / "HERKUNFT.json").read_text(encoding="utf-8"))
        self.assertIn(f'version = "{herkunft["version"]}"', (quelle / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertTrue((quelle / "spuernase" / "mcp_server.py").exists())

    def test_werkzeuge_aus_dem_paket(self) -> None:
        # Backlog-Check und Accessibility liegen als Kopie im Paket; die Skills rufen sie dort auf.
        for name, datei in (("backlog-check", "src/backlog_check/cli.py"), ("accessibility", "tests/supertest.spec.ts")):
            quelle = WURZEL / "plugins" / name / "quelle"
            herkunft = json.loads((quelle / "HERKUNFT.json").read_text(encoding="utf-8"))
            self.assertTrue(herkunft["version"], name)
            self.assertTrue((quelle / datei).exists(), name)
            self.assertTrue((quelle / "LICENSE").exists(), name)
        aufruf = "${CLAUDE_PLUGIN_ROOT}/plugins/backlog-check/scripts/backlog_pruefen.py"
        for skill in ("team-backlog", "team-abnahme"):
            self.assertIn(aufruf, (WURZEL / "skills" / skill / "SKILL.md").read_text(encoding="utf-8"), skill)
        self.assertTrue((WURZEL / "plugins/accessibility/skills/a11y-supertest/SKILL.md").exists())


if __name__ == "__main__":
    unittest.main()


class Version(unittest.TestCase):
    def test_eine_version_fuer_das_ganze_paket(self) -> None:
        lauf = subprocess.run([sys.executable, str(WURZEL / "tools" / "version.py")], capture_output=True, text=True)
        self.assertEqual(lauf.returncode, 0, "Versionen der Manifeste weichen ab: " + lauf.stdout)
        self.assertRegex(lauf.stdout.strip(), r"^\d+\.\d+\.\d+$")
