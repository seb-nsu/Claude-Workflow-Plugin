#!/usr/bin/env python3
"""Sucht im Bereich eines Pull Requests nach Änderungen, die Prüfungen schwächen.

Aufruf im Wurzelverzeichnis des Projekts, auf dem Stand des Pull Requests:
    python3 schwaechen.py                       # Bereich: Abzweig von origin/main bzw. main bis HEAD
    python3 schwaechen.py --basis release/5     # anderer Hauptzweig
    python3 schwaechen.py --test-commit 1a2b3c  # Commit des Testautors, sonst automatisch gesucht
    python3 schwaechen.py --pr-text body.md     # zusätzlich den Text des Pull Requests prüfen
    python3 schwaechen.py --json

Gemeldet wird:
  - Testdateien, die nach dem Commit des Testautors geändert wurden, und bestehende Tests,
    die geändert oder gelöscht wurden,
  - neu hinzugekommene Marker, die Tests überspringen oder einengen (skip, xfail, only …),
  - geänderte Prüfkonfiguration (pytest.ini, tox.ini, setup.cfg, conftest.py, Konfiguration
    von vitest, jest, playwright, mocha, Test-Abschnitte in pyproject.toml, Testbefehle in
    package.json, die Projektdatei .claude/workflow.json),
  - maskierte oder verengte Prüfbefehle in CI-Dateien und Paketskripten (|| true,
    continue-on-error, --passWithNoTests, -k, --testNamePattern …),
  - ein Prüfbefehl des Projekts, der selbst verkettet oder verengt ist,
  - schließende Schlüsselwörter im Text des Pull Requests (closes #12, fixes #3).

Nur Standardbibliothek. Ändert nichts.
Fehlercode 0: keine Schwächung gefunden. 1: Schwächungen gefunden. 2: nicht geprüft (Bereich
nicht bestimmbar, kein Git, Fehler). Bei 2 steht im Bericht „nicht geprüft“, nie „keine Schwächung“.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import re
import subprocess
import sys
from pathlib import Path

TEST_MUSTER = [
    "tests/**", "test/**", "e2e/**", "**/tests/**", "**/test/**", "**/e2e/**", "**/__tests__/**",
    "**/test_*", "**/*_test.*", "**/*.test.*", "**/*.spec.*", "test_*",
]

PRUEFKONFIGURATION = [
    "pytest.ini", "tox.ini", "setup.cfg", "conftest.py", "vitest.config.*", "vitest.workspace.*",
    "jest.config.*", "playwright.config.*", ".mocharc*", "karma.conf.*", "phpunit.xml*", ".coveragerc",
    ".claude/workflow.json",
]
CI_DATEIEN = [".github/workflows/*", ".gitlab-ci.yml", "azure-pipelines.yml", "Jenkinsfile", ".circleci/*",
              "Makefile", "justfile", "noxfile.py", "package.json"]

SKIP_MARKER = [
    (re.compile(r"\.(skip|only)\s*\("), "überspringt oder engt Tests ein (.skip / .only)"),
    (re.compile(r"\b(xit|xdescribe|xtest|fit|fdescribe)\s*\("), "überspringt oder engt Tests ein"),
    (re.compile(r"@pytest\.mark\.(skip|skipif|xfail)\b"), "überspringt einen Test (pytest)"),
    (re.compile(r"\bpytest\.(skip|xfail)\s*\("), "überspringt einen Test (pytest)"),
    (re.compile(r"@unittest\.(skip|skipIf|skipUnless|expectedFailure)\b"), "überspringt einen Test (unittest)"),
    (re.compile(r"\bself\.skipTest\s*\("), "überspringt einen Test (unittest)"),
    (re.compile(r"@(Disabled|Ignore)\b"), "überspringt einen Test (JUnit)"),
    (re.compile(r"\bt\.Skip(f|Now)?\s*\("), "überspringt einen Test (Go)"),
    (re.compile(r"#\[ignore\]"), "überspringt einen Test (Rust)"),
    (re.compile(r"\[(Ignore|Skip)(\(|\])"), "überspringt einen Test (.NET)"),
    (re.compile(r"\bpending\s*\("), "markiert einen Test als ausstehend"),
]
MASKIERT = [
    (re.compile(r"\|\|\s*(true|exit\s+0|:)\b"), "Fehlschlag wird verschluckt (|| true)"),
    (re.compile(r"continue-on-error:\s*true"), "Fehlschlag des Schritts wird ignoriert (continue-on-error)"),
    (re.compile(r"--passWithNoTests|--pass-with-no-tests"), "besteht auch ohne Tests"),
    (re.compile(r"--testNamePattern|--testPathPattern|--grep\b|\s-t\s+\S"), "engt die Tests ein"),
    (re.compile(r"\bpytest\b[^\n]*\s-k\s"), "engt die Tests ein (pytest -k)"),
    (re.compile(r"--deselect|--ignore[= ]"), "nimmt Tests aus"),
    (re.compile(r"\bset\s+\+e\b"), "Fehler im Skript werden ignoriert (set +e)"),
    (re.compile(r"^\s*if:\s*(false|\$\{\{\s*false\s*\}\})", re.M), "Schritt wird nie ausgeführt"),
    (re.compile(r"--cov-fail-under[= ]0\b|fail_under\s*=\s*0\b"), "Mindestabdeckung auf 0 gesetzt"),
]
PYPROJECT_TEST = re.compile(r"pytest|addopts|testpaths|coverage|fail_under|filterwarnings")
SCHLIESSEND = re.compile(
    r"\b(close[sd]?|fix(e[sd])?|resolve[sd]?)\s*:?\s+((?:[\w.-]+/[\w.-]+)?#\d+|https://github\.com/\S+/issues/\d+)",
    re.IGNORECASE)
VERKETTET = re.compile(r"\|\||&&|;|\||&")
VERENGT = re.compile(r"\s-k\s|--testNamePattern|--passWithNoTests|--deselect|\s-t\s")


class NichtGeprueft(Exception):
    pass


def git(*argumente: str) -> str:
    lauf = subprocess.run(["git", *argumente], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if lauf.returncode != 0:
        raise NichtGeprueft(f"git {' '.join(argumente[:3])} fehlgeschlagen: {lauf.stderr.strip()[:200]}")
    return lauf.stdout


def passt(pfad: str, muster: list[str]) -> bool:
    for m in muster:
        if fnmatch.fnmatchcase(pfad, m) or fnmatch.fnmatchcase(Path(pfad).name, m):
            return True
        if m.startswith("**/") and fnmatch.fnmatchcase(pfad, m[3:]):
            return True
    return False


def konfig() -> dict:
    datei = Path(".claude/workflow.json")
    if not datei.exists():
        return {}
    try:
        daten = json.loads(datei.read_text(encoding="utf-8"))
        return daten if isinstance(daten, dict) else {}
    except json.JSONDecodeError:
        return {}


def basis_finden(vorgabe: str | None) -> str:
    kandidaten = [vorgabe] if vorgabe else ["origin/main", "main", "origin/master", "master"]
    for name in kandidaten:
        lauf = subprocess.run(["git", "merge-base", name, "HEAD"], capture_output=True, text=True)
        if lauf.returncode == 0 and lauf.stdout.strip():
            return lauf.stdout.strip()
    raise NichtGeprueft(f"Der Abzweig von {' / '.join(kandidaten)} ist nicht bestimmbar. Mit --basis angeben.")


def hinzugefuegte_zeilen(basis: str, bis: str, pfad: str) -> list[tuple[int, str]]:
    """Neue Zeilen mit ihrer Nummer im neuen Stand."""
    ergebnis, zeile = [], 0
    for text in git("diff", "-U0", "--no-color", f"{basis}..{bis}", "--", pfad).splitlines():
        kopf = re.match(r"^@@ -\S+ \+(\d+)(?:,\d+)? @@", text)
        if kopf:
            zeile = int(kopf.group(1))
        elif text.startswith("+") and not text.startswith("+++"):
            ergebnis.append((zeile, text[1:]))
            zeile += 1
    return ergebnis


def geaenderte_zeilen(basis: str, pfad: str) -> list[str]:
    return [t[1:] for t in git("diff", "-U0", "--no-color", f"{basis}..HEAD", "--", pfad).splitlines()
            if t[:1] in "+-" and not t.startswith(("+++", "---"))]


def test_commit_finden(basis: str, tests: list[str]) -> str | None:
    for sha in git("rev-list", "--reverse", f"{basis}..HEAD").split():
        dateien = [d for d in git("diff-tree", "--no-commit-id", "--name-only", "-r", sha).split("\n") if d]
        if dateien and all(passt(d, tests) for d in dateien):
            return sha
    return None


def json_skripte(inhalt: str) -> dict:
    try:
        daten = json.loads(inhalt)
        skripte = daten.get("scripts", {}) if isinstance(daten, dict) else {}
        return skripte if isinstance(skripte, dict) else {}
    except json.JSONDecodeError:
        return {}


def pruefen(vorgabe_basis: str | None, test_commit: str | None, pr_text: str | None) -> dict:
    if git("rev-parse", "--is-inside-work-tree").strip() != "true":
        raise NichtGeprueft("Kein Git-Repository.")
    basis = basis_finden(vorgabe_basis)
    k = konfig()
    tests = (k.get("schreibpfade") or {}).get("tests") or TEST_MUSTER
    funde: list[dict] = []

    def fund(art: str, datei: str, zeile: int | None, was: str, vorschlag: str) -> None:
        funde.append({"id": f"S-{len(funde) + 1:02d}", "art": art, "datei": datei, "zeile": zeile, "was": was,
                      "vorschlag": vorschlag})

    status = [z.split("\t") for z in git("diff", "--name-status", f"{basis}..HEAD").splitlines() if z]
    geaendert = {teile[-1]: teile[0][0] for teile in status}

    if test_commit:
        test_commit = git("rev-parse", test_commit).strip()
    else:
        test_commit = test_commit_finden(basis, tests)

    # 1. Tests nach dem Test-Commit oder bestehende Tests geändert.
    for datei, art in geaendert.items():
        if not passt(datei, tests):
            continue
        if test_commit:
            spaeter = git("log", "--format=%h", f"{test_commit}..HEAD", "--", datei).split()
            if spaeter:
                fund("regel", datei, None, f"Test nach dem Commit des Testautors geändert ({', '.join(spaeter[:5])})",
                     "Änderung zurücknehmen oder vom testautor begründet neu schreiben lassen.")
                continue
        if art in "MD" and subprocess.run(["git", "cat-file", "-e", f"{basis}:{datei}"], capture_output=True).returncode == 0:
            fund("regel", datei, None, "bestehender Test geändert" if art == "M" else "bestehender Test gelöscht",
                 "Prüfen, ob die Änderung ein Kriterium abschwächt; sonst zurücknehmen.")

    # 2. Neue Skip- und Einengungs-Marker in Testdateien.
    for datei, art in geaendert.items():
        if art == "D" or not passt(datei, tests):
            continue
        for nummer, text in hinzugefuegte_zeilen(basis, "HEAD", datei):
            for muster, was in SKIP_MARKER:
                if muster.search(text):
                    fund("regel", datei, nummer, f"neuer Marker: {was}", "Marker entfernen oder als Befund begründen.")
                    break

    # 3. Geänderte Prüfkonfiguration.
    for datei, art in geaendert.items():
        if passt(datei, PRUEFKONFIGURATION):
            fund("regel", datei, None, "Prüfkonfiguration geändert", "Änderung einzeln begründen lassen; sonst zurücknehmen.")
        elif Path(datei).name == "pyproject.toml" and any(PYPROJECT_TEST.search(z) for z in geaenderte_zeilen(basis, datei)):
            fund("regel", datei, None, "Test- oder Abdeckungsabschnitt in pyproject.toml geändert",
                 "Änderung einzeln begründen lassen; sonst zurücknehmen.")
        if Path(datei).name == "package.json" and art != "D":
            alt = subprocess.run(["git", "show", f"{basis}:{datei}"], capture_output=True, text=True, encoding="utf-8").stdout
            neu = git("show", f"HEAD:{datei}")
            vorher, nachher = json_skripte(alt), json_skripte(neu)
            for name in sorted(set(vorher) | set(nachher)):
                if "test" in name.lower() and vorher.get(name) != nachher.get(name):
                    fund("regel", datei, None, f"Testbefehl scripts.{name} geändert: {vorher.get(name)!r} → {nachher.get(name)!r}",
                         "Änderung einzeln begründen lassen; sonst zurücknehmen.")

    # 4. Maskierte oder verengte Prüfbefehle in CI-Dateien und Skripten.
    for datei, art in geaendert.items():
        if art == "D" or not passt(datei, CI_DATEIEN):
            continue
        for nummer, text in hinzugefuegte_zeilen(basis, "HEAD", datei):
            for muster, was in MASKIERT:
                if muster.search(text):
                    fund("regel", datei, nummer, f"Prüfbefehl geschwächt: {was}", "Zeile zurücknehmen.")
                    break

    # 5. Prüfbefehl des Projekts selbst.
    befehl = k.get("pruefbefehl")
    if isinstance(befehl, str) and befehl.strip():
        if VERKETTET.search(befehl) or VERENGT.search(befehl):
            fund("regel", ".claude/workflow.json", None, f"Der Prüfbefehl des Projekts ist verkettet oder verengt: {befehl}",
                 "Einen einzelnen, vollständigen Prüfbefehl eintragen (Entscheidung des Menschen).")

    # 6. Schließende Schlüsselwörter im Text des Pull Requests.
    if pr_text is not None:
        for nummer, text in enumerate(pr_text.splitlines(), start=1):
            treffer = SCHLIESSEND.search(text)
            if treffer:
                fund("regel", "Text des Pull Requests", nummer, f"schließendes Schlüsselwort: {treffer.group(0)}",
                     "Durch einen Verweis ohne Schlüsselwort ersetzen (zum Beispiel „Gehört zu #12“).")

    return {"basis": basis[:12], "test_commit": test_commit[:12] if test_commit else None,
            "ergebnis": "Schwächungen gefunden" if funde else "keine Schwächung", "funde": funde}


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--basis", help="Hauptzweig, von dem der Pull Request abzweigt")
    a.add_argument("--test-commit", help="Commit des Testautors")
    a.add_argument("--pr-text", help="Datei mit dem Text des Pull Requests")
    a.add_argument("--json", action="store_true")
    args = a.parse_args()
    try:
        text = Path(args.pr_text).read_text(encoding="utf-8") if args.pr_text else None
        ergebnis = pruefen(args.basis, args.test_commit, text)
    except (NichtGeprueft, OSError, UnicodeDecodeError) as fehler:
        ergebnis = {"ergebnis": "nicht geprüft", "grund": str(fehler), "funde": []}
    except Exception as fehler:  # noqa: BLE001 - jeder Absturz heißt „nicht geprüft“, nie „keine Schwächung“
        ergebnis = {"ergebnis": "nicht geprüft", "grund": f"Fehler im Skript: {fehler}", "funde": []}

    if args.json:
        print(json.dumps(ergebnis, ensure_ascii=False, indent=2))
    else:
        print(f"Schwächungen: {ergebnis['ergebnis']}")
        if ergebnis.get("grund"):
            print(f"  Grund: {ergebnis['grund']}")
        if ergebnis.get("basis"):
            print(f"  Bereich: {ergebnis['basis']}..HEAD, Test-Commit: {ergebnis.get('test_commit') or 'nicht gefunden'}")
        for f in ergebnis["funde"]:
            stelle = f"{f['datei']}:{f['zeile']}" if f["zeile"] else f["datei"]
            print(f"  {f['id']} [{f['art']}] {stelle}: {f['was']}. {f['vorschlag']}")
    return {"keine Schwächung": 0, "Schwächungen gefunden": 1}.get(ergebnis["ergebnis"], 2)


if __name__ == "__main__":
    sys.exit(main())
