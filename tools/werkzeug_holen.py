#!/usr/bin/env python3
"""Backlog-Check und Accessibility ins Paket holen: Quelltext aus einem Klon nach
plugins/<plugin>/quelle/ kopieren.

Beide Werkzeuge liegen als Kopie im Paket, damit Fremde ohne Zugriff auf weitere Repositories
auskommen und die Team-Skills sie aus dem Plugin-Ordner aufrufen können. Neue Version holen:

    python3 tools/werkzeug_holen.py backlog-check <pfad-zum-backlog-check-klon>
    python3 tools/werkzeug_holen.py accessibility <pfad-zum-accessibility-klon>

Kopiert wird, was zum Ausführen und Lesen nötig ist (siehe WERKZEUGE); Tests der Werkzeuge,
Entwicklungsdateien und die Regeln ihrer Repositories (CLAUDE.md) bleiben dort. Der Commit
landet in quelle/HERKUNFT.json. Beim Accessibility-Werkzeug wird dessen Skill mit einem
Abschnitt zum Einrichten aus dem Paket nach plugins/accessibility/skills/ geschrieben; der
Wortlaut des Originals bleibt vollständig. Nur Standardbibliothek.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
UNNOETIG = shutil.ignore_patterns("__pycache__", "*.pyc", "node_modules", "reports", "test-results",
                                  "playwright-report", ".DS_Store")

MIT = """MIT License

Copyright (c) 2026 seb-nsu

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""

# Abschnitt, der im Skill des Accessibility-Werkzeugs nach der ersten Überschrift eingefügt wird.
A11Y_EINRICHTEN = """## Im Paket

Der Supertest liegt als Kopie in diesem Plugin unter `quelle/` (zwei Ebenen über diesem
Skill-Ordner; im Workflow-Plugin unter `${CLAUDE_PLUGIN_ROOT}/plugins/accessibility/quelle/`).
Alle Pfade unten (`docs/`, `tests/`, `a11y.config.ts`, `npm run …`) beziehen sich auf eine
Arbeitskopie davon, nie auf den Plugin-Ordner selbst.

- **Einrichten (einmal je Projekt, mit Zustimmung des Menschen):** `quelle/` ohne
  `HERKUNFT.json` nach `<projekt>/barrierefreiheit/` kopieren und dort `npm ci` und
  `npx playwright install chromium` ausführen. Voraussetzung: Node 22.18 oder neuer.
  `node_modules/` und `reports/` gehören in die `.gitignore`.
- **Schon eingerichtet:** Gibt es `barrierefreiheit/a11y.config.ts`, diese Kopie benutzen und
  nicht neu kopieren; Seiten, Zustände und Baseline darin gehören dem Projekt.
- **CI:** Die Vorlage liegt in `barrierefreiheit/.github/workflows/barrierefreiheit.yml`. Sie wirkt
  erst unter `.github/workflows/` des Projekts, mit `working-directory: barrierefreiheit`.
- **Im Workflow-Plugin:** Die Rolle `accessibility-auditor` liest `reports/ergebnis.json` und
  den Bericht und bewertet die Kandidaten und die Liste „Bleibt manuell“ (Phase 4).
"""

WERKZEUGE = {
    "backlog-check": {
        "repository": "Backlog-Check",
        "pruefen": ("pyproject.toml", "src/backlog_check"),
        "teile": ("LICENSE", "README.md", "pyproject.toml", "src", "docs/KONZEPT.md"),
        "version": ("pyproject.toml", r'^version\s*=\s*"([^"]+)"'),
        # Veröffentlicht: keine Namen und keine privaten Repositories im Paket.
        "streichen": {"docs/KONZEPT.md": "## Verwendung durch "},
    },
    "accessibility": {
        "repository": "Accessibility",
        "pruefen": ("package.json", "tests/supertest.spec.ts"),
        "teile": ("README.md", "package.json", "package-lock.json", "a11y.config.ts", "a11y-baseline.json",
                  "playwright.config.ts", "tsconfig.json", "supertest.sh", "supertest.bat", ".gitignore",
                  "demo", "docs", "scripts", "templates", "tests", ".github/workflows/barrierefreiheit.yml"),
        "version": ("package.json", r'"version"\s*:\s*"([^"]+)"'),
        # Veröffentlicht: keine echten Domains in Demodaten (Regel 3 des Bauplans).
        "ersetzen": {"@beispiel.de": "@example.org", "example.de": "example.org"},
    },
}


def git(klon: Path, *befehl: str) -> str:
    return subprocess.run(["git", *befehl], cwd=klon, capture_output=True, text=True).stdout.strip()


def a11y_skill(original: str) -> str:
    """Original-Skill mit dem Abschnitt zum Einrichten nach der ersten Überschrift."""
    teile = re.split(r"(?m)^(# .+\n)", original, maxsplit=1)
    if len(teile) != 3:
        return original.rstrip("\n") + "\n\n" + A11Y_EINRICHTEN
    vorne, titel, rest = teile
    absatz, _, danach = rest.lstrip("\n").partition("\n\n")
    return f"{vorne}{titel}\n{absatz}\n\n{A11Y_EINRICHTEN}\n{danach}"


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("werkzeug", choices=sorted(WERKZEUGE))
    a.add_argument("klon", help="Ordner eines Klons auf dem gewünschten Stand")
    args = a.parse_args()
    art = WERKZEUGE[args.werkzeug]
    klon = Path(args.klon).resolve()
    if not all((klon / p).exists() for p in art["pruefen"]):
        print(f"{klon} ist kein Klon von {art['repository']}.", file=sys.stderr)
        return 1
    commit = git(klon, "rev-parse", "HEAD")
    sauber = not git(klon, "status", "--porcelain")

    ziel = WURZEL / "plugins" / args.werkzeug
    quelle = ziel / "quelle"
    if quelle.exists():
        shutil.rmtree(quelle)
    quelle.mkdir(parents=True)
    for teil in art["teile"]:
        von, nach = klon / teil, quelle / teil
        nach.parent.mkdir(parents=True, exist_ok=True)
        if von.is_dir():
            shutil.copytree(von, nach, ignore=UNNOETIG)
        else:
            shutil.copy2(von, nach)
    angepasst = []
    for datei, ueberschrift in art.get("streichen", {}).items():
        pfad = quelle / datei
        text = pfad.read_text(encoding="utf-8")
        neu = re.sub(rf"(?ms)^{re.escape(ueberschrift)}.*?(?=^## |\Z)", "", text)
        if neu != text:
            pfad.write_text(neu.rstrip("\n") + "\n", encoding="utf-8")
            angepasst.append(f"{datei}: Abschnitt „{ueberschrift.strip('# ')}…“ entfernt (privates Projekt)")
    for alt, neu in art.get("ersetzen", {}).items():
        geaendert = 0
        for pfad in sorted(quelle.rglob("*")):
            try:
                text = pfad.read_text(encoding="utf-8") if pfad.is_file() else None
            except UnicodeDecodeError:
                continue
            if text and alt in text:
                pfad.write_text(text.replace(alt, neu), encoding="utf-8")
                geaendert += 1
        if geaendert:
            angepasst.append(f"„{alt}“ durch „{neu}“ ersetzt in {geaendert} Dateien (keine echten Domains)")
    lizenz = "LICENSE"
    if (quelle / "LICENSE").exists():
        text = (quelle / "LICENSE").read_text(encoding="utf-8")
        neu = re.sub(r"(?m)^(Copyright \(c\) \d{4}) .+$", r"\1 seb-nsu", text)
        if neu != text:
            (quelle / "LICENSE").write_text(neu, encoding="utf-8")
            angepasst.append("LICENSE: Rechteinhaber als seb-nsu (derselbe Inhaber, ohne vollen Namen)")
    if not (quelle / "LICENSE").exists():
        # Das Accessibility-Repository hat (Stand 2026-12-02) keine Lizenzdatei; im Paket gilt MIT.
        (quelle / "LICENSE").write_text(MIT, encoding="utf-8")
        lizenz = "LICENSE (MIT, im Paket ergänzt; das Repository hat keine)"
    if args.werkzeug == "accessibility":
        original = (klon / ".claude" / "skills" / "a11y-supertest" / "SKILL.md").read_text(encoding="utf-8")
        (ziel / "skills" / "a11y-supertest").mkdir(parents=True, exist_ok=True)
        (ziel / "skills" / "a11y-supertest" / "SKILL.md").write_text(a11y_skill(original), encoding="utf-8")

    datei, muster = art["version"]
    treffer = re.search(muster, (quelle / datei).read_text(encoding="utf-8"), re.M)
    herkunft = {"repository": art["repository"], "commit": commit or None, "sauber": sauber,
                "version": treffer.group(1) if treffer else "", "lizenz": lizenz, "angepasst": angepasst, "teile": list(art["teile"])}
    (quelle / "HERKUNFT.json").write_text(json.dumps(herkunft, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{art['repository']} {herkunft['version']} ({(commit or '?')[:8]}) nach {quelle.relative_to(WURZEL)} geholt.")
    if not sauber:
        print("Achtung: Der Klon hatte nicht committete Änderungen.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
