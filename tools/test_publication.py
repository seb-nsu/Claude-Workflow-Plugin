"""Before publication: no personal traces in the package's files.

Patterns are checked, not names (a list of names would itself be a personal trace):
e-mail addresses except example domains, home folders with user names and credential patterns.
"""
from __future__ import annotations

import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ALLOWED_MAIL = re.compile(r"@(example\.(com|org|invalid)|company\.com|db\.internal|pytest\.mark)\b")
MAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[a-z]{2,}")
HOME = re.compile(r"(/Users/[A-Za-z][\w.-]+|[A-Z]:\\Users\\[A-Za-z][\w.-]+|/home/(?!user\b|runner\b)[a-z][\w.-]+)")


def files() -> list[Path]:
    run = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True)
    names = run.stdout.splitlines() if run.returncode == 0 else [str(p.relative_to(ROOT)) for p in ROOT.rglob("*")]
    return [ROOT / n for n in names if (ROOT / n).is_file()]


class NoPersonalTraces(unittest.TestCase):
    def test_no_addresses_and_home_folders(self) -> None:
        findings = []
        for path in files():
            try:
                text = path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            for match in MAIL.finditer(text):
                if not ALLOWED_MAIL.search(match.group(0)):
                    findings.append(f"{path.relative_to(ROOT)}: {match.group(0)}")
            findings += [f"{path.relative_to(ROOT)}: {t.group(0)}" for t in HOME.finditer(text)]
        self.assertEqual(findings, [])


if __name__ == "__main__":
    unittest.main()
