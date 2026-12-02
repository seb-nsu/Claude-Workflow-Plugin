"""Was Daily- und Workflow-Plugin gemeinsam haben, bleibt gleich; was verschieden sein darf, bleibt es.

Gleich sein müssen nur die Teile, die dieselbe Aufgabe haben:
- `abgleich.py` von `weiter` (liest die Übergaben beider Plugins),
- `rtk.mjs`, die Logik des Commit-Hooks (`commitpruefung.mjs`) und `einmal.mjs`.
Die Skills sind bewusst verschiedene Fassungen (im Workflow-Plugin mit Rollen) und werden hier
nicht verglichen. Geprüft wird stattdessen das Format: Was beide `uebergabe`-Skills schreiben,
muss `abgleich.py` lesen können.

Sind beide Plugins aktiv, laufen rtk und der Prüfbefehl vor dem Commit nur einmal je Aufruf.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
import uuid
import unittest
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
DAILY = WURZEL / "plugins" / "daily"
NODE = shutil.which("node")

GLEICH = [
    "hooks/rtk.mjs",
    "hooks/einmal.mjs",
    "hooks/commitpruefung.mjs",
    "skills/weiter/scripts/abgleich.py",
]


class GleicheDateien(unittest.TestCase):
    def test_gemeinsame_teile_sind_gleich(self) -> None:
        for teil in GLEICH:
            with self.subTest(teil=teil):
                workflow = (WURZEL / teil).read_bytes()
                daily = (DAILY / teil).read_bytes()
                self.assertEqual(workflow, daily, f"{teil} unterscheidet sich zwischen Workflow und Daily. "
                                 "Änderung in beide Dateien übernehmen.")

    def test_beide_haengen_rtk_und_commitpruefung_an_bash(self) -> None:
        for wurzel, commit_hook in ((WURZEL, "befehle.mjs"), (DAILY, "vor-commit.mjs")):
            daten = json.loads((wurzel / "hooks" / "hooks.json").read_text(encoding="utf-8"))
            befehle = [h["command"] for e in daten["hooks"]["PreToolUse"] if e.get("matcher") == "Bash"
                       for h in e["hooks"]]
            self.assertTrue(any("rtk.mjs" in b for b in befehle), wurzel)
            self.assertTrue(any(commit_hook in b for b in befehle), wurzel)
            self.assertIn("commitpruefung.mjs", (wurzel / "hooks" / commit_hook).read_text(encoding="utf-8"))

    def test_skills_bleiben_verschiedene_fassungen(self) -> None:
        # Kein Angleichen: Die Fassung im Workflow-Plugin arbeitet mit Rollen und ist länger.
        for name in ("weiter", "uebergabe", "kleine-aenderung", "fehlersuche"):
            workflow = (WURZEL / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
            daily = (DAILY / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
            self.assertNotEqual(workflow, daily, name)


def git(ordner: Path, *argumente: str) -> str:
    return subprocess.run(["git", *argumente], cwd=ordner, capture_output=True, text=True, check=True).stdout.strip()


def ausfuellen(vorlage: str, werte: dict[str, str]) -> str:
    text = vorlage
    for platzhalter, wert in werte.items():
        text = text.replace(f"<{platzhalter}>", wert)
    text = re.sub(r"<([^<>|]+?)\s*\|[^<>]*>", lambda m: m.group(1).strip(), text)  # erste Wahl
    return re.sub(r"<[^<>]+>", "Text", text)


@unittest.skipUnless(shutil.which("git"), "git fehlt")
class FormatDerUebergabe(unittest.TestCase):
    """Die Vorlage jedes uebergabe-Skills, ausgefüllt, wird von abgleich.py ohne Beanstandung gelesen."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.projekt = Path(self.tmp.name)
        git(self.projekt, "init", "-q", "-b", "main")
        git(self.projekt, "config", "user.email", "test@example.invalid")
        git(self.projekt, "config", "user.name", "Test")
        (self.projekt / "README.md").write_text("x\n", encoding="utf-8")
        (self.projekt / ".gitignore").write_text("docs/uebergabe/\n", encoding="utf-8")
        git(self.projekt, "add", ".")
        git(self.projekt, "commit", "-q", "-m", "start")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def pruefen(self, skill: Path, skript: Path) -> None:
        bloecke = re.findall(r"```markdown\n(.*?)```", skill.read_text(encoding="utf-8"), re.S)
        self.assertGreaterEqual(len(bloecke), 2, f"{skill}: Vorlage und AKTUELL.md fehlen")
        werte = {"commit": git(self.projekt, "rev-parse", "--short", "HEAD"), "branch": "main",
                 "JJJJ-MM-TT": "2026-12-02", "kurzname": "probe", "pfad": "README.md", "befehl": "true",
                 "ID": "R1-01"}
        ordner = self.projekt / "docs" / "uebergabe"
        ordner.mkdir(parents=True)
        (ordner / "2026-12-02-probe.md").write_text(ausfuellen(bloecke[0], werte), encoding="utf-8")
        aktuell = next(b for b in bloecke[1:] if "Aktueller Stand" in b)
        (ordner / "AKTUELL.md").write_text(ausfuellen(aktuell, werte), encoding="utf-8")
        # Eine ältere Datei, die nach Namen später käme: AKTUELL.md muss den Ausschlag geben.
        (ordner / "2026-12-01-zzz.md").write_text("# alt\n", encoding="utf-8")

        lauf = subprocess.run([sys.executable, str(skript), "--json"], cwd=self.projekt,
                              capture_output=True, text=True)
        self.assertEqual(lauf.returncode, 0, lauf.stderr + lauf.stdout)
        ergebnis = json.loads(lauf.stdout)
        self.assertTrue(ergebnis["uebergabe"].endswith("2026-12-02-probe.md"), ergebnis)
        self.assertEqual(ergebnis["stand"], werte["commit"])
        self.assertEqual(ergebnis["branch"], "main")
        self.assertEqual(ergebnis["pruefbefehl"], "`true` → grün")
        self.assertEqual(ergebnis["belege"], "sauberer Stand")
        self.assertTrue(ergebnis["naechster_schritt"])
        self.assertEqual(ergebnis["abweichungen"], [], ergebnis)
        self.assertEqual(ergebnis["hinweise"], [], ergebnis)

    def test_workflow_uebergabe(self) -> None:
        self.pruefen(WURZEL / "skills" / "uebergabe" / "SKILL.md", WURZEL / "skills" / "weiter" / "scripts" / "abgleich.py")

    def test_daily_uebergabe(self) -> None:
        self.pruefen(DAILY / "skills" / "uebergabe" / "SKILL.md", DAILY / "skills" / "weiter" / "scripts" / "abgleich.py")

    def test_kreuzweise(self) -> None:
        # Wer zwischen den Plugins wechselt, liest die Übergabe der anderen Seite.
        self.pruefen(DAILY / "skills" / "uebergabe" / "SKILL.md", WURZEL / "skills" / "weiter" / "scripts" / "abgleich.py")

    def test_hinweis_nennt_eigenes_plugin(self) -> None:
        for wurzel, name in ((WURZEL, "workflow"), (DAILY, "daily")):
            lauf = subprocess.run([sys.executable, str(wurzel / "skills" / "weiter" / "scripts" / "abgleich.py")],
                                  cwd=self.projekt, capture_output=True, text=True)
            self.assertEqual(lauf.returncode, 1)
            self.assertIn(f"/{name}:uebergabe", lauf.stdout)


@unittest.skipUnless(NODE and shutil.which("git"), "node oder git fehlt")
class NurEinmalJeAufruf(unittest.TestCase):
    """Beide Plugins aktiv: Der Prüfbefehl vor dem Commit läuft einmal, nicht zweimal."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.projekt = Path(self.tmp.name)
        git(self.projekt, "init", "-q")
        (self.projekt / ".claude").mkdir()
        zaehler = self.projekt / "zaehler.txt"
        befehl = f'"{sys.executable}" -c "open(r\'{zaehler}\', \'a\').write(\'1\')"'
        (self.projekt / ".claude" / "workflow.json").write_text(json.dumps({"vor_commit": befehl}), encoding="utf-8")
        self.zaehler = zaehler
        self.kennung = uuid.uuid4().hex

    def tearDown(self) -> None:
        self.tmp.cleanup()
        for marke in (Path(tempfile.gettempdir()) / "claude-hooks-einmal").glob(f"*{self.kennung}*"):
            marke.unlink()

    def hook(self, wurzel: Path, skript: str, tool_use_id: str | None) -> subprocess.CompletedProcess:
        daten = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": str(self.projekt),
                 "session_id": "s1", "tool_input": {"command": "git commit -m test"}}
        if tool_use_id:
            daten["tool_use_id"] = tool_use_id
        return subprocess.run([NODE, str(wurzel / "hooks" / skript)], input=json.dumps(daten), capture_output=True,
                              text=True, env={"PATH": "", "CLAUDE_PLUGIN_ROOT": str(wurzel),
                                              "CLAUDE_PROJECT_DIR": str(self.projekt)})

    def laeufe(self) -> int:
        return len(self.zaehler.read_text()) if self.zaehler.exists() else 0

    def test_gleicher_aufruf_einmal(self) -> None:
        kennung = f"toolu_test_{self.kennung}"
        self.hook(DAILY, "vor-commit.mjs", kennung)
        self.hook(WURZEL, "befehle.mjs", kennung)
        self.assertEqual(self.laeufe(), 1)

    def test_neuer_aufruf_wieder(self) -> None:
        self.hook(DAILY, "vor-commit.mjs", f"toolu_a_{self.kennung}")
        self.hook(WURZEL, "befehle.mjs", f"toolu_b_{self.kennung}")
        self.assertEqual(self.laeufe(), 2)

    def test_ohne_kennung_wie_bisher(self) -> None:
        self.hook(DAILY, "vor-commit.mjs", None)
        self.hook(WURZEL, "befehle.mjs", None)
        self.assertEqual(self.laeufe(), 2)


if __name__ == "__main__":
    unittest.main()
