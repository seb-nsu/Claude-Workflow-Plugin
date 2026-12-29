"""Basic protection of the CI: fixed actions, few rights, secret scan without values in the log."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = sorted((ROOT / ".github" / "workflows").glob("*.y*ml"))
USES = re.compile(r"^\s*(?:-\s+)?uses:\s*(.+?)\s*$", re.M)
FIXED = re.compile(r"^[\w.-]+/[\w./-]+@[0-9a-f]{40} # v\d+\.\d+\.\d+$")

FAKE = """#!{python}
import json, os, sys
from pathlib import Path
Path(os.environ["FAKE_ARGS"]).write_text(json.dumps(sys.argv[1:]), encoding="utf-8")
print("value-of-the-secret"); print("value-of-the-secret", file=sys.stderr)
report = next(a.split("=", 1)[1] for a in sys.argv if a.startswith("--report-path="))
if os.environ["FAKE_REPORT"]:
    Path(report).write_text(os.environ["FAKE_REPORT"], encoding="utf-8")
sys.exit(int(os.environ["FAKE_EXIT"]))
"""
FINDING = {"File": "a/b.py", "Commit": "c" * 40, "RuleID": "generic-api-key", "Secret": "value-of-the-secret",
           "Match": "key=value-of-the-secret", "Email": "someone"}


class Workflows(unittest.TestCase):
    def test_actions_are_fixed_to_a_commit_with_version(self) -> None:
        self.assertTrue(WORKFLOWS)
        for file in WORKFLOWS:
            for use in USES.findall(file.read_text(encoding="utf-8")):
                self.assertRegex(use, FIXED, f"{file.name}: full commit and `# vX.Y.Z` behind it")

    def test_workflows_only_read(self) -> None:
        for file in WORKFLOWS:
            text = file.read_text(encoding="utf-8")
            self.assertRegex(text, r"(?m)^permissions:\n  contents: read$", file.name)
            self.assertNotRegex(text, r":\s*write\b", file.name)


@unittest.skipIf(os.name == "nt", "the fake program needs a shebang")
class SecretReport(unittest.TestCase):
    def report(self, exit_code: int, report: str) -> tuple[int, str, list[str]]:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            (root / "tools").mkdir(parents=True)
            script = root / "tools" / "secret_report.py"
            script.write_bytes((ROOT / "tools" / "secret_report.py").read_bytes())
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            fake, args = Path(tmp) / "gitleaks", Path(tmp) / "args.json"
            fake.write_text(FAKE.replace("{python}", sys.executable), encoding="utf-8")
            fake.chmod(0o755)
            run = subprocess.run([sys.executable, str(script), str(fake)], capture_output=True, text=True,
                                 env={**os.environ, "FAKE_ARGS": str(args), "FAKE_EXIT": str(exit_code),
                                      "FAKE_REPORT": report})
            return run.returncode, run.stdout + run.stderr, json.loads(args.read_text(encoding="utf-8"))

    def test_finding_names_file_and_commit_but_never_the_value(self) -> None:
        code, output, args = self.report(10, json.dumps([FINDING]))
        self.assertEqual(code, 1)
        self.assertIn("a/b.py", output)
        self.assertIn("c" * 40, output)
        self.assertNotIn("value-of-the-secret", output)
        self.assertIn("--redact=100", args)
        self.assertIn("--log-opts=--all", args)

    def test_no_finding(self) -> None:
        self.assertEqual(self.report(0, "[]")[0], 0)

    def test_abort_is_not_checked_and_never_clean(self) -> None:
        for exit_code, report in ((1, ""), (0, ""), (10, "[]"), (0, "broken")):
            code, output, _ = self.report(exit_code, report)
            self.assertEqual(code, 2, output)
            self.assertIn("Not checked", output)
            self.assertNotIn("value-of-the-secret", output)


if __name__ == "__main__":
    unittest.main()
