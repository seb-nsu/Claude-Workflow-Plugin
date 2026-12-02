"""Tests für skills/team-entwicklung/scripts/code_entwurf.py gegen einen lokalen Schein-Server."""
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

SKRIPT = Path(__file__).resolve().parent.parent / "skills" / "team-entwicklung" / "scripts" / "code_entwurf.py"

ANTWORT = """Hier der Entwurf.

### Datei: game/skripte/tuer.gd
```gdscript
extends Node
# ASSUMPTION: Tür startet zu
var offen := false
```

### Datei: ../ausserhalb.gd
```gdscript
boese
```

## Offene Punkte
- keine
"""


class Schein(BaseHTTPRequestHandler):
    empfangen: list[dict] = []

    def do_POST(self) -> None:  # noqa: N802
        laenge = int(self.headers["Content-Length"])
        Schein.empfangen.append({"pfad": self.path, "auth": self.headers.get("Authorization"),
                                 "daten": json.loads(self.rfile.read(laenge))})
        inhalt = json.dumps({"model": "schein-1", "usage": {"total_tokens": 42},
                             "choices": [{"message": {"content": ANTWORT}}]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(inhalt)

    def log_message(self, *_: object) -> None:
        pass


class CodeEntwurf(unittest.TestCase):
    def setUp(self) -> None:
        self.ordner = Path(tempfile.mkdtemp())
        (self.ordner / "auftrag.md").write_text("Baue die Tür.", encoding="utf-8")
        (self.ordner / "regeln.md").write_text("Nur GDScript.", encoding="utf-8")
        self.server = HTTPServer(("127.0.0.1", 0), Schein)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        Schein.empfangen = []

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()

    def lauf(self, *argumente: str, umgebung: dict | None = None) -> subprocess.CompletedProcess:
        basis = f"http://127.0.0.1:{self.server.server_address[1]}"
        env = {k: v for k, v in os.environ.items() if not k.lower().endswith("_proxy")}
        env.update(umgebung or {})
        return subprocess.run([sys.executable, str(SKRIPT), "--auftrag", str(self.ordner / "auftrag.md"),
                               "--basis-url", basis, "--modell", "schein-1", "--umgebung", "TEST_ENTWURF_SCHLUESSEL",
                               *argumente], capture_output=True, text=True, env=env, cwd=self.ordner)

    def test_entwurf_landet_nur_im_zielordner_und_unsichere_pfade_werden_verworfen(self) -> None:
        ziel = self.ordner / "entwurf" / "s1"
        lauf = self.lauf("--ziel", str(ziel), "--kontext", str(self.ordner / "regeln.md"),
                         umgebung={"TEST_ENTWURF_SCHLUESSEL": "geheim"})
        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        self.assertTrue((ziel / "dateien/game/skripte/tuer.gd").read_text().startswith("extends Node"))
        self.assertFalse((self.ordner / "entwurf" / "ausserhalb.gd").exists())
        protokoll = json.loads((ziel / "protokoll.json").read_text())
        self.assertEqual(protokoll["dateien"], ["game/skripte/tuer.gd"])
        self.assertEqual(protokoll["verworfen"], ["../ausserhalb.gd"])
        self.assertEqual(protokoll["verbrauch"], {"total_tokens": 42})
        anfrage = Schein.empfangen[0]
        self.assertEqual(anfrage["pfad"], "/chat/completions")
        self.assertEqual(anfrage["auth"], "Bearer geheim")
        self.assertIn("Nur GDScript.", anfrage["daten"]["messages"][1]["content"])
        self.assertNotIn("geheim", (ziel / "auftrag.md").read_text() + (ziel / "protokoll.json").read_text())

    def test_trocken_sendet_nichts(self) -> None:
        ziel = self.ordner / "trocken"
        lauf = self.lauf("--ziel", str(ziel), "--trocken")
        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        self.assertEqual(Schein.empfangen, [])
        self.assertIn("Baue die Tür.", (ziel / "auftrag.md").read_text())

    def test_ohne_schluessel_und_mit_vollem_zielordner_bricht_es_ab(self) -> None:
        ziel = self.ordner / "z"
        self.assertEqual(self.lauf("--ziel", str(ziel)).returncode, 2)
        self.assertEqual(Schein.empfangen, [])
        self.assertFalse(ziel.exists())
        ziel.mkdir()
        (ziel / "alt.md").write_text("alt", encoding="utf-8")
        self.assertEqual(self.lauf("--ziel", str(ziel), umgebung={"TEST_ENTWURF_SCHLUESSEL": "x"}).returncode, 2)
        self.assertEqual(Schein.empfangen, [])


if __name__ == "__main__":
    unittest.main()
