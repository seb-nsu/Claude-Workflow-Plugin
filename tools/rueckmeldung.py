#!/usr/bin/env python3
"""Fester Rückmelde-Block am Ende jedes Skills (WP-11).

    python3 tools/rueckmeldung.py --schreiben   # Block in jedem Skill erzeugen oder erneuern
    python3 tools/rueckmeldung.py               # nur prüfen; Fehlercode 1 bei Abweichung

Der Block wird erzeugt und wörtlich geprüft, damit er nicht auseinanderläuft. Er ist kurz,
weil er in jedem Skill mitgeladen wird; der ganze Text steht in pruefung/rueckmeldung.md.
Von Hand nicht ändern, sondern hier.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
ANFANG = "<!-- rueckmeldung:anfang (erzeugt von tools/rueckmeldung.py, nicht von Hand ändern) -->"
ENDE = "<!-- rueckmeldung:ende -->"

VORLAGE = """{anfang}
## Rückmeldung zum Skill

Weicht `{name}` von dem ab, was hier steht: lies `${{CLAUDE_PLUGIN_ROOT}}/pruefung/rueckmeldung.md`
und halte es so fest. Nach außen nur mit Zustimmung des Menschen.
{ende}
"""


def block(name: str) -> str:
    return VORLAGE.format(anfang=ANFANG, ende=ENDE, name=name)


def soll(text: str, name: str) -> str:
    if ANFANG in text and ENDE in text:
        vorher = text[: text.index(ANFANG)].rstrip("\n")
        nachher = text[text.index(ENDE) + len(ENDE):].lstrip("\n")
        rest = ("\n" + nachher) if nachher.strip() else ""
        return f"{vorher}\n\n{block(name)}{rest}"
    return text.rstrip("\n") + "\n\n" + block(name)


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--schreiben", action="store_true")
    args = a.parse_args()
    abweichend = []
    for datei in sorted((WURZEL / "skills").glob("*/SKILL.md")):
        text = datei.read_text(encoding="utf-8")
        neu = soll(text, datei.parent.name)
        if neu != text:
            if args.schreiben:
                datei.write_text(neu, encoding="utf-8")
            else:
                abweichend.append(datei.parent.name)
    if abweichend:
        print("Rückmelde-Block fehlt oder weicht ab: " + ", ".join(abweichend))
        print("Beheben mit: python3 tools/rueckmeldung.py --schreiben")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
