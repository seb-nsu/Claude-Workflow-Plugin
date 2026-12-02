"""Tests for skills/team-development/scripts/code_draft.py against a local fake server."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "skills" / "team-development" / "scripts" / "code_draft.py"

ANSWER = """Here is the draft.

### File: game/scripts/door.gd
```gdscript
extends Node
# ASSUMPTION: door starts closed
var open := false
```

### File: ../outside.gd
```gdscript
evil
```

## Open items
- none
"""


class Fake(BaseHTTPRequestHandler):
    received: list[dict] = []

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers["Content-Length"])
        Fake.received.append({"path": self.path, "auth": self.headers.get("Authorization"),
                              "data": json.loads(self.rfile.read(length))})
        content = json.dumps({"model": "fake-1", "usage": {"total_tokens": 42},
                              "choices": [{"message": {"content": ANSWER}}]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, *_: object) -> None:
        pass


class CodeDraft(unittest.TestCase):
    def setUp(self) -> None:
        self.folder = Path(tempfile.mkdtemp())
        (self.folder / "brief.md").write_text("Build the door.", encoding="utf-8")
        (self.folder / "rules.md").write_text("GDScript only.", encoding="utf-8")
        self.server = HTTPServer(("127.0.0.1", 0), Fake)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        Fake.received = []

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()

    def run_script(self, *args: str, env_extra: dict | None = None) -> subprocess.CompletedProcess:
        base = f"http://127.0.0.1:{self.server.server_address[1]}"
        env = {k: v for k, v in os.environ.items() if not k.lower().endswith("_proxy")}
        env.update(env_extra or {})
        return subprocess.run([sys.executable, str(SCRIPT), "--brief", str(self.folder / "brief.md"),
                               "--base-url", base, "--model", "fake-1", "--env", "TEST_DRAFT_KEY",
                               *args], capture_output=True, text=True, env=env, cwd=self.folder)

    def test_draft_lands_only_in_the_target_folder_and_unsafe_paths_are_rejected(self) -> None:
        target = self.folder / "draft" / "s1"
        run = self.run_script("--target", str(target), "--context", str(self.folder / "rules.md"),
                              env_extra={"TEST_DRAFT_KEY": "secret"})
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertTrue((target / "files/game/scripts/door.gd").read_text().startswith("extends Node"))
        self.assertFalse((self.folder / "draft" / "outside.gd").exists())
        log = json.loads((target / "log.json").read_text())
        self.assertEqual(log["files"], ["game/scripts/door.gd"])
        self.assertEqual(log["rejected"], ["../outside.gd"])
        self.assertEqual(log["usage"], {"total_tokens": 42})
        request = Fake.received[0]
        self.assertEqual(request["path"], "/chat/completions")
        self.assertEqual(request["auth"], "Bearer secret")
        self.assertIn("GDScript only.", request["data"]["messages"][1]["content"])
        self.assertNotIn("secret", (target / "brief.md").read_text() + (target / "log.json").read_text())

    def test_dry_run_sends_nothing(self) -> None:
        target = self.folder / "dry"
        run = self.run_script("--target", str(target), "--dry-run")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(Fake.received, [])
        self.assertIn("Build the door.", (target / "brief.md").read_text())

    def test_without_key_and_with_full_target_folder_it_stops(self) -> None:
        target = self.folder / "z"
        self.assertEqual(self.run_script("--target", str(target)).returncode, 2)
        self.assertEqual(Fake.received, [])
        self.assertFalse(target.exists())
        target.mkdir()
        (target / "old.md").write_text("old", encoding="utf-8")
        self.assertEqual(self.run_script("--target", str(target), env_extra={"TEST_DRAFT_KEY": "x"}).returncode, 2)
        self.assertEqual(Fake.received, [])


if __name__ == "__main__":
    unittest.main()
