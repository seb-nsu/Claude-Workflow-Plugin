"""Tests für tools/probe.py mit einem nachgebauten Agenten-Programm (WP-10, WP-16).

Sie belegen die Auswertung, nicht, dass `claude -p` so ausgibt wie der Nachbau.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
SKRIPT = WURZEL / "tools" / "probe.py"

NACHBAU = r'''
import json, os, sys
from pathlib import Path
args = sys.argv[1:]
if "--version" in args:
    print("9.9.9 (Nachbau)"); sys.exit(0)
if os.environ.get("NACHBAU_ABSTURZ"):
    print("kaputt", file=sys.stderr); sys.exit(3)
auftrag = args[args.index("-p") + 1]
plugin = args[args.index("--plugin-dir") + 1]
befehle = [] if os.environ.get("NACHBAU_OHNE_PLUGIN") else ["workflow:weiter", "workflow:uebergabe"]
pfad = os.environ.get("NACHBAU_FREMDE_KOPIE") or plugin
print(json.dumps({"type": "system", "subtype": "init", "model": "nachbau-1", "slash_commands": befehle,
                  "plugins": [] if not befehle else [{"name": "workflow", "path": pfad}]}))
skill = "weiter" if "stehen geblieben" in auftrag or "zuletzt" in auftrag else "uebergabe"
if os.environ.get("NACHBAU_FALSCH"):
    skill = "wer"
print(json.dumps({"type": "assistant", "message": {"content": [
    {"type": "tool_use", "name": "Skill", "input": {"skill": "workflow:" + skill}},
    {"type": "tool_use", "name": "Bash", "input": {"command": "python3 x/eingang.py --phase entwicklung"}}]}}))
if skill == "uebergabe":
    Path("docs/uebergabe").mkdir(parents=True, exist_ok=True)
    Path("docs/uebergabe/AKTUELL.md").write_text("x", encoding="utf-8")
print(json.dumps({"type": "result", "result": "Antworttext wird nicht bewertet"}))
'''


class Probe(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.ordner = Path(self._tmp.name)
        (self.ordner / "nachbau.py").write_text(NACHBAU, encoding="utf-8")
        self.umgebung = {**os.environ, "PROBE_ERGEBNISSE": str(self.ordner / "erg"),
                         "PROBE_AUSFUEHRER": f"{sys.executable} {self.ordner / 'nachbau.py'}"}

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def lauf(self, *argumente: str, **zusatz: str) -> tuple[int, str, dict | None]:
        p = subprocess.run([sys.executable, str(SKRIPT), *argumente], capture_output=True, text=True,
                           env={**self.umgebung, **zusatz}, cwd=WURZEL)
        dateien = sorted((self.ordner / "erg").glob("*.json"))
        return p.returncode, p.stdout, json.loads(dateien[-1].read_text(encoding="utf-8")) if dateien else None

    def test_ausloesen_zaehlt_treffer_am_werkzeugaufruf(self) -> None:
        code, _, daten = self.lauf("ausloesen", "--skill", "weiter")
        self.assertEqual(code, 0)
        self.assertEqual(daten["skills"]["weiter"]["ergebnis"], "2 von 2")
        self.assertEqual(daten["programmversion"], "9.9.9 (Nachbau)")

    def test_ausloesen_falscher_skill_null_treffer(self) -> None:
        _, _, daten = self.lauf("ausloesen", "--skill", "weiter", NACHBAU_FALSCH="1")
        self.assertEqual(daten["skills"]["weiter"]["treffer"], 0)

    def test_plugin_nicht_geladen_ist_nicht_ausgefuehrt_und_nie_null_prozent(self) -> None:
        _, _, daten = self.lauf("ausloesen", "--skill", "weiter", NACHBAU_OHNE_PLUGIN="1")
        e = daten["skills"]["weiter"]
        self.assertEqual(e["ergebnis"], "nicht ausgeführt")
        self.assertIn("nicht geladen", e["grund"])

    def test_fremde_kopie_ist_nicht_ausgefuehrt(self) -> None:
        _, _, daten = self.lauf("ausloesen", "--skill", "weiter", NACHBAU_FREMDE_KOPIE="/irgendwo/anders")
        self.assertIn("Kopie", daten["skills"]["weiter"]["grund"])

    def test_absturz_ist_nicht_ausgefuehrt(self) -> None:
        _, _, daten = self.lauf("ausloesen", "--skill", "uebergabe", NACHBAU_ABSTURZ="1")
        self.assertEqual(daten["skills"]["uebergabe"]["ergebnis"], "nicht ausgeführt")

    def test_vergleich_mit_vier_ergebnissen(self) -> None:
        code, ausgabe, daten = self.lauf("vergleich", "--basis", "HEAD")
        self.assertEqual(code, 0, ausgabe)
        erlaubt = {"bestanden", "nicht bestanden", "nicht anwendbar", "nicht ausgeführt"}
        for zeile in daten["aufgaben"].values():
            self.assertIn(zeile["basis"]["ergebnis"], erlaubt)
            self.assertIn(zeile["neu"]["ergebnis"], erlaubt)
        self.assertEqual(daten["aufgaben"]["V1-stand"]["neu"]["ergebnis"], "bestanden")
        self.assertEqual(daten["aufgaben"]["V3-wer"]["neu"]["ergebnis"], "nicht bestanden")

    def test_vergleich_eine_seite_nicht_ausgefuehrt_entscheidet_nichts(self) -> None:
        _, _, daten = self.lauf("vergleich", "--basis", "gibt-es-nicht")
        for zeile in daten["aufgaben"].values():
            self.assertEqual(zeile["basis"]["ergebnis"], "nicht ausgeführt")
            self.assertTrue(zeile["vergleich"].startswith("keine Entscheidung"))


class Aufgaben(unittest.TestCase):
    def test_aufgabenmenge_ist_eingefroren(self) -> None:
        sys.path.insert(0, str(WURZEL / "tools"))
        import probe  # noqa: PLC0415
        gespeichert = (WURZEL / "pruefung" / "vergleich" / "aufgaben.sha256").read_text(encoding="utf-8").split()[0]
        self.assertEqual(gespeichert, probe.aufgaben_hash(), "Aufgaben geändert: `python3 tools/probe.py einfrieren`")

    def test_auftraege_nennen_den_skill_nicht(self) -> None:
        ausloesen = json.loads((WURZEL / "pruefung" / "ausloesen.json").read_text(encoding="utf-8"))
        vergleich = json.loads((WURZEL / "pruefung" / "vergleich" / "aufgaben.json").read_text(encoding="utf-8"))
        paare = [(s, a) for s, liste in ausloesen.items() if not s.startswith("_") for a in liste]
        paare += [(a["erwartet"]["skill"], a["auftrag"]) for a in vergleich["aufgaben"]]
        for skill, auftrag in paare:
            self.assertNotRegex(auftrag.lower(), rf"\b{re.escape(skill)}\b|workflow:|übergabe", f"{skill}: {auftrag}")

    def test_jeder_vom_modell_aufrufbare_skill_hat_zwei_bis_drei_auftraege(self) -> None:
        ausloesen = json.loads((WURZEL / "pruefung" / "ausloesen.json").read_text(encoding="utf-8"))
        for datei in (WURZEL / "skills").glob("*/SKILL.md"):
            name = datei.parent.name
            nur_mensch = "disable-model-invocation: true" in datei.read_text(encoding="utf-8").split("\n---", 1)[0]
            if nur_mensch:
                self.assertNotIn(name, ausloesen)
            else:
                self.assertIn(len(ausloesen.get(name, [])), (2, 3), name)


if __name__ == "__main__":
    unittest.main()


class AbhaengigkeitDaily(unittest.TestCase):
    def test_daily_wird_mitgeladen(self) -> None:
        # workflow hängt von daily ab; ohne zweites --plugin-dir lädt Claude Code es nicht.
        sys.path.insert(0, str(WURZEL / "tools"))
        import probe
        gesehen: list[list[str]] = []

        def lauf(aufruf, **_):
            gesehen.append(aufruf)
            return subprocess.CompletedProcess(aufruf, 0, stdout="", stderr="")

        alt = probe.subprocess.run
        probe.subprocess.run = lauf
        try:
            with tempfile.TemporaryDirectory() as ordner:
                probe.sitzung(["claude"], "Auftrag", WURZEL, Path(ordner), None)
        finally:
            probe.subprocess.run = alt
        aufruf = gesehen[0]
        ordner = [aufruf[i + 1] for i, a in enumerate(aufruf) if a == "--plugin-dir"]
        self.assertEqual(ordner, [str(WURZEL), str(WURZEL / "plugins" / "daily")])
