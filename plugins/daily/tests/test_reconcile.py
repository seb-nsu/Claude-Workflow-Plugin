"""Tests for skills/resume/scripts/reconcile.py in throwaway repositories."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "skills" / "resume" / "scripts" / "reconcile.py"

TEMPLATE = """# Handoff 2026-11-19 – Sign-in

- State: `{state}` on `{branch}`
- Phase: development (team-development)
- Working tree: clean
- Check command: `pytest` → green
- Status: done

## Changed

- `src/signin.py`: sign-in built
{extra}
## Evidence

- R1-01 → `test_signin_happy_path`

## Outcome

- R1-01: Done – `test_signin_happy_path`

## Open

- Sign-out, owner: next session

## Next step

`/workflow:team-acceptance` for R1-01 on this branch.
"""

# The same handoff as written by version 1.x in German.
TEMPLATE_DE = """# Übergabe 2026-11-19 – Anmeldung

- Stand: `{state}` auf `{branch}`
- Arbeitsverzeichnis: ungesichert
- Prüfbefehl: `pytest` → grün

## Geändert

- `src/signin.py`: Login gebaut

## Abschluss

- R1-01: Erledigt – `test_anmeldung_gutfall`
- R1-02: fast fertig

## Offen

- Abmelden, zuständig: nächste Sitzung

## Nächster Schritt

`/workflow:team-abnahme` für R1-01.
"""


class Reconcile(unittest.TestCase):
    def git(self, folder: Path, *args: str) -> str:
        return subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                               "-c", "commit.gpgsign=false", *args], cwd=folder, capture_output=True,
                              text=True, check=True).stdout.strip()

    def project(self) -> Path:
        folder = Path(tempfile.mkdtemp())
        self.git(folder, "init", "-q", "-b", "work")
        (folder / "src").mkdir()
        (folder / "src" / "signin.py").write_text("def sign_in():\n    return True\n", encoding="utf-8")
        self.git(folder, "add", "-A")
        self.git(folder, "commit", "-q", "-m", "R1-01: sign-in")
        return folder

    def handoff(self, folder: Path, state: str, branch: str = "work", extra: str = "", name: str = "2026-11-19-signin.md",
                base: str = "docs", template: str = TEMPLATE, sub: str = "handoff") -> Path:
        target = folder / base / sub / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(template.format(state=state, branch=branch, extra=extra), encoding="utf-8")
        return target

    def run_script(self, folder: Path, *args: str) -> tuple[int, dict]:
        result = subprocess.run([sys.executable, str(SCRIPT), "--json", *args], cwd=folder, capture_output=True, text=True)
        return result.returncode, json.loads(result.stdout)

    def commit(self, folder: Path) -> None:
        self.git(folder, "add", "-A")
        self.git(folder, "commit", "-q", "-m", "handoff")

    def replace(self, target: Path, old: str, new: str) -> None:
        text = target.read_text(encoding="utf-8")
        self.assertIn(old, text)
        target.write_text(text.replace(old, new), encoding="utf-8")

    def test_clean_evidence_without_notes(self) -> None:
        folder = self.project()
        self.handoff(folder, self.git(folder, "rev-parse", "--short", "HEAD"))
        _, data = self.run_script(folder)
        self.assertEqual(data["evidence"], "clean state")
        self.assertEqual(data["notes"], [], data)

    def test_unsaved_state_is_reported(self) -> None:  # WP-15
        folder = self.project()
        target = self.handoff(folder, self.git(folder, "rev-parse", "--short", "HEAD"))
        self.replace(target, "Working tree: clean", "Working tree: unsaved")
        _, data = self.run_script(folder)
        self.assertEqual(data["evidence"], "unsaved state")
        self.assertTrue(any("unsaved state" in a for a in data["differences"]), data)

    def test_without_working_tree_line_not_checked(self) -> None:  # WP-15
        folder = self.project()
        target = self.handoff(folder, self.git(folder, "rev-parse", "--short", "HEAD"))
        self.replace(target, "- Working tree: clean\n", "")
        _, data = self.run_script(folder)
        self.assertEqual(data["evidence"], "not checked")
        self.assertTrue(any("working tree" in h for h in data["notes"]))

    def test_outcome_without_fixed_word(self) -> None:  # WP-03
        folder = self.project()
        target = self.handoff(folder, self.git(folder, "rev-parse", "--short", "HEAD"))
        self.replace(target, "- R1-01: Done – `test_signin_happy_path`\n",
                     "- R1-01: Done – `test_signin_happy_path`\n- R1-02: almost there\n"
                     "- R1-03: Partly done – rest is R1-09\n")
        self.replace(target, "- Sign-out, owner: next session\n",
                     "- Sign-out, owner: next session\n- blocked: waiting\n"
                     "- blocked: interface missing, needs: access to the test API\n")
        _, data = self.run_script(folder)
        notes = " ".join(data["notes"])
        self.assertIn("R1-02", notes)
        self.assertNotIn("R1-01", notes)
        self.assertNotIn("R1-03", notes)
        self.assertIn("blocked: waiting", notes)
        self.assertNotIn("interface", notes)

    def test_without_handoff_exit_code_and_hint(self) -> None:
        code, data = self.run_script(self.project())
        self.assertEqual(code, 1)
        self.assertIsNone(data["handoff"])
        self.assertIn("handoff", data["message"])

    def test_matching_state_has_no_differences(self) -> None:
        folder = self.project()
        state = self.git(folder, "rev-parse", "--short", "HEAD")
        # The handoff is written after the state it names: first unsaved, then committed.
        self.handoff(folder, state)
        code, data = self.run_script(folder)
        self.assertEqual(code, 0)
        self.assertEqual(data["differences"], [], data)
        self.commit(folder)
        code, data = self.run_script(folder)
        self.assertEqual(data["differences"], [], data)
        self.assertNotIn("since", data)
        self.assertEqual(data["state"], state)
        self.assertIn("team-acceptance", data["next_step"])
        self.assertIn("Sign-out", data["open"])

    def test_commits_since_the_handoff_are_reported(self) -> None:
        folder = self.project()
        state = self.git(folder, "rev-parse", "--short", "HEAD")
        self.handoff(folder, state)
        self.commit(folder)
        (folder / "src" / "signout.py").write_text("x = 1\n", encoding="utf-8")
        self.git(folder, "add", "-A")
        self.git(folder, "commit", "-q", "-m", "R1-02")
        code, data = self.run_script(folder)
        self.assertEqual(code, 0)
        self.assertEqual(data["since"]["commits"], 2)
        self.assertEqual(data["since"]["files"], ["src/signout.py"])
        self.assertTrue(any("commits were added" in a for a in data["differences"]))
        self.assertTrue(any("check command" in h for h in data["notes"]))

    def test_other_branch_and_unsaved_changes(self) -> None:
        folder = self.project()
        state = self.git(folder, "rev-parse", "--short", "HEAD")
        self.handoff(folder, state, branch="package-1")
        (folder / "src" / "signin.py").write_text("def sign_in():\n    return False\n", encoding="utf-8")
        code, data = self.run_script(folder)
        self.assertEqual(code, 0)
        self.assertTrue(any("Branch is `work`" in a for a in data["differences"]))
        self.assertTrue(any("uncommitted" in a for a in data["differences"]))
        self.assertEqual(data["unsaved"], ["src/signin.py"])

    def test_unknown_commit(self) -> None:
        folder = self.project()
        self.handoff(folder, "abcdef1")
        self.commit(folder)
        _, data = self.run_script(folder)
        self.assertTrue(any("does not exist in this repository" in a for a in data["differences"]))

    def test_missing_state_and_missing_paths(self) -> None:
        folder = self.project()
        target = self.handoff(folder, "0000000", extra="- `src/does_not_exist.py`: moved\n")
        target.write_text(target.read_text(encoding="utf-8").replace("- State: `0000000` on `work`\n", ""), encoding="utf-8")
        self.commit(folder)
        _, data = self.run_script(folder)
        self.assertIsNone(data["state"])
        self.assertTrue(any("names no state" in a for a in data["differences"]))
        self.assertEqual(data["missing_paths"], ["src/does_not_exist.py"])

    def test_pointer_and_notes_dir_from_the_config(self) -> None:
        folder = self.project()
        state = self.git(folder, "rev-parse", "--short", "HEAD")
        (folder / ".claude").mkdir()
        (folder / ".claude" / "workflow.json").write_text(json.dumps({"notes_dir": "notes"}), encoding="utf-8")
        self.handoff(folder, state, name="2026-11-18-old.md", base="notes")
        self.handoff(folder, state, name="2026-11-20-new.md", base="notes")
        (folder / "notes" / "handoff" / "CURRENT.md").write_text(
            "# Current state\n\nLatest handoff: [old](2026-11-18-old.md)\n", encoding="utf-8")
        _, data = self.run_script(folder)
        self.assertTrue(data["handoff"].endswith("2026-11-18-old.md"), data["handoff"])
        (folder / "notes" / "handoff" / "CURRENT.md").unlink()
        _, data = self.run_script(folder)
        self.assertTrue(data["handoff"].endswith("2026-11-20-new.md"), data["handoff"])

    def test_german_handoff_from_version_1(self) -> None:
        folder = self.project()
        state = self.git(folder, "rev-parse", "--short", "HEAD")
        (folder / ".claude").mkdir()
        (folder / ".claude" / "workflow.json").write_text(json.dumps({"notizordner": "notizen"}), encoding="utf-8")
        self.handoff(folder, state, base="notizen", sub="uebergabe", template=TEMPLATE_DE)
        (folder / "notizen" / "uebergabe" / "AKTUELL.md").write_text(
            "Neueste Übergabe: [x](2026-11-19-signin.md)\n", encoding="utf-8")
        _, data = self.run_script(folder)
        self.assertTrue(data["handoff"].endswith("uebergabe/2026-11-19-signin.md"), data["handoff"])
        self.assertEqual(data["state"], state)
        self.assertEqual(data["branch"], "work")
        self.assertEqual(data["check_command"], "`pytest` → grün")
        self.assertEqual(data["evidence"], "unsaved state")
        self.assertIn("team-abnahme", data["next_step"])
        self.assertIn("Abmelden", data["open"])
        notes = " ".join(data["notes"])
        self.assertIn("R1-02", notes)
        self.assertNotIn("R1-01", notes)

    def test_without_git_only_a_note(self) -> None:
        folder = Path(tempfile.mkdtemp())
        self.handoff(folder, "abcdef1")
        code, data = self.run_script(folder)
        self.assertEqual(code, 0)
        self.assertEqual(data["differences"], [])
        self.assertTrue(any("Not a git repository" in h for h in data["notes"]))


if __name__ == "__main__":
    unittest.main()
