"""Tests für tools/team_uebersicht.py. Aufruf: python3 -m unittest discover -s tools -p "test_*.py"."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import team_uebersicht as tu

GUT = """---
name: beispiel
description: "Prüft etwas: mit Doppelpunkt."
tools: Read, Grep
kuerzel: BX
phase: review, abnahme
set: fest
workflow: produkt, spiel
schreibt: nur Notizdatei
schreibrecht: notizen
quelle: eigen
---

Text.
"""


class KopfLesen(unittest.TestCase):
    def schreiben(self, inhalt: str) -> Path:
        ordner = Path(tempfile.mkdtemp())
        pfad = ordner / "beispiel.md"
        pfad.write_text(inhalt, encoding="utf-8")
        return pfad

    def test_liest_felder_und_entfernt_anfuehrungszeichen(self) -> None:
        kopf = tu.kopf_lesen(self.schreiben(GUT))
        self.assertEqual(kopf["name"], "beispiel")
        self.assertEqual(kopf["description"], "Prüft etwas: mit Doppelpunkt.")
        self.assertEqual(kopf["phase"], "review, abnahme")

    def test_unmaskierter_doppelpunkt_ist_ein_fehler(self) -> None:
        kaputt = GUT.replace('"Prüft etwas: mit Doppelpunkt."', "Prüft etwas: mit Doppelpunkt.")
        with self.assertRaisesRegex(ValueError, "Anführungszeichen"):
            tu.kopf_lesen(self.schreiben(kaputt))

    def test_fehlende_kopfzeilen_sind_ein_fehler(self) -> None:
        with self.assertRaisesRegex(ValueError, "Kopfzeilen fehlen"):
            tu.kopf_lesen(self.schreiben("Nur Text.\n"))


class Bestand(unittest.TestCase):
    """Prüft die Rollen, die tatsächlich im Repository liegen."""

    def test_rollen_sind_vollstaendig_und_eindeutig(self) -> None:
        rollen, fehler = tu.rollen_laden()
        self.assertEqual(fehler, [])
        self.assertGreaterEqual(len(rollen), 3)

    def test_feste_rollen_sind_vorhanden(self) -> None:
        rollen, _ = tu.rollen_laden()
        fest = {r["name"] for r in rollen if r["set"] == "fest"}
        self.assertEqual(fest, {"evidence-collector", "reality-checker", "workflow-optimizer"})

    def test_jede_phase_jedes_workflows_hat_skill_und_rolle(self) -> None:
        rollen, _ = tu.rollen_laden()
        for name, daten in tu.WORKFLOWS.items():
            for phase, _, skill, _ in daten["phasen"]:
                self.assertTrue((tu.WURZEL / "skills" / skill / "SKILL.md").exists(), skill)
                self.assertTrue(tu.rollen_der_phase(rollen, phase, name), f"{name}/{phase}")

    def test_diagramm_enthaelt_alle_phasen_und_uebergaben(self) -> None:
        rollen, _ = tu.rollen_laden()
        for name, daten in tu.WORKFLOWS.items():
            text = "\n".join(tu.diagramm(rollen, name))
            for _, _, skill, _ in daten["phasen"]:
                self.assertIn(f"/workflow:{skill}", text)
            self.assertEqual(text.count("-->"), len(daten["phasen"]) - 1)

    def test_jede_rolle_ist_ueber_workflow_oder_modul_erreichbar(self) -> None:
        rollen, _ = tu.rollen_laden()
        for r in rollen:
            werte = tu.liste(r["workflow"])
            self.assertTrue(set(werte) & set(tu.WORKFLOWS) or r["set"] in tu.MODULE, r["name"])

    def test_modulrollen_stehen_nicht_im_kern(self) -> None:
        rollen, _ = tu.rollen_laden()
        text = "\n".join(tu.diagramm(rollen, "produkt"))
        self.assertNotIn("rag-pipeline-engineer", text)
        self.assertIn("business-strategist", text)

if __name__ == "__main__":
    unittest.main()
