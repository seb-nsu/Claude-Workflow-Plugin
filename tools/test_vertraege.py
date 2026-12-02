"""Verträge des Aufbaus: Was Skills und eigene Rollen nicht enthalten dürfen."""
from __future__ import annotations

import re
import unittest
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent

# Skills und eigene Rollen nennen Stufen und Fähigkeiten, nie ein Modell oder Programm.
# Was dahintersteht, gehört in den Katalog.
MODELLE = re.compile(r"\b(opus|sonnet|haiku|fable|gpt[-0-9a-z.]*|gemini|codex|claude-(?:opus|sonnet|haiku|fable)[a-z0-9-]*)\b", re.I)
PROGRAMME = re.compile(r"\b(meshy|aseprite|blender|comfyui|elevenlabs|audacity)\b", re.I)


def eigene_texte() -> list[Path]:
    dateien = [p for p in (WURZEL / "skills").rglob("*.md") if p.name != "TEAM.md"]
    for rolle in (WURZEL / "agents").glob("*.md"):
        if "quelle: eigen" in rolle.read_text(encoding="utf-8")[:900]:
            dateien.append(rolle)
    return dateien


class KeineFestenNamen(unittest.TestCase):
    def test_skills_und_eigene_rollen_nennen_kein_modell_und_kein_programm(self) -> None:
        funde = []
        for datei in eigene_texte():
            for nummer, zeile in enumerate(datei.read_text(encoding="utf-8").splitlines(), start=1):
                for muster in (MODELLE, PROGRAMME):
                    treffer = muster.search(zeile)
                    if treffer:
                        funde.append(f"{datei.relative_to(WURZEL)}:{nummer}: {treffer.group(0)}")
        self.assertEqual(funde, [], "Modell- und Programmnamen gehören in den Katalog, nicht in Skills")

    def test_vorlage_des_projekts_nennt_stufen_statt_modelle(self) -> None:
        text = (WURZEL / "skills/projekt-einrichten/vorlagen/workflow.json").read_text(encoding="utf-8")
        ohne_hinweise = "\n".join(z for z in text.splitlines() if "_hinweis" not in z)
        self.assertIsNone(MODELLE.search(ohne_hinweise))

    def test_hinweise_der_uebernommenen_rollen_nennen_kein_programm_als_pflicht(self) -> None:
        import json
        daten = json.loads((WURZEL / "quellen/agency-agents.json").read_text(encoding="utf-8"))
        for rolle in daten["rollen"]:
            self.assertIsNone(MODELLE.search(rolle.get("hinweis", "")), rolle["name"])


class Katalog(unittest.TestCase):
    def test_vorgabe_hat_die_drei_stufen_mit_geschlossener_ersatzkette(self) -> None:
        import json
        stufen = json.loads((WURZEL / "skills/bauplan/katalog/standard.json").read_text(encoding="utf-8"))["stufen"]
        self.assertEqual(set(stufen), {"stark", "standard", "guenstig"})
        for name, stufe in stufen.items():
            for ersatz in stufe["ersatz"]:
                self.assertIn(ersatz, stufen, name)


if __name__ == "__main__":
    unittest.main()
