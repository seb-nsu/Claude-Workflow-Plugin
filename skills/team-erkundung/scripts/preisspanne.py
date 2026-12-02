#!/usr/bin/env python3
"""Preisspanne nach Van Westendorp aus vier Preisantworten je Person.

Aufruf im Wurzelverzeichnis des Projekts:
    python3 preisspanne.py --antworten docs/erkundung/2026-11-26/panel/antworten [--preis 9.90] [--json]
    python3 preisspanne.py --csv umfrage.csv [--preis 9.90] [--json]

Jede Person nennt vier Preise: zu billig (Zweifel an der Qualität), günstig (gutes Angebot),
teuer (noch denkbar) und zu teuer (kommt nicht in Frage). Quelle sind die Antworten des
Käuferpanels (`preis` in jeder JSON-Datei) oder eine CSV-Datei einer echten Umfrage mit den
Spalten zu_billig, guenstig, teuer, zu_teuer (Trenner Semikolon oder Komma).

Aus den Antworten entstehen vier Anteilskurven über dem Preis. Ihre Schnittpunkte:
  - Untergrenze:      „zu billig“  schneidet „nicht günstig“
  - Optimaler Preis:  „zu billig“  schneidet „zu teuer“
  - Indifferenzpreis: „günstig“    schneidet „teuer“
  - Obergrenze:       „zu teuer“   schneidet „nicht teuer“
Zwischen Unter- und Obergrenze liegt die akzeptable Spanne. Schnittpunkte werden zwischen
zwei genannten Preisen linear eingesetzt. Gibt es keinen Schnitt, heißt der Wert „keiner“.

Antworten mit fehlenden Zahlen oder falscher Reihenfolge zählen nicht und werden genannt.
Unter 30 gültigen Antworten steht ein Hinweis, dass die Spanne grob ist. Panelantworten
sind simuliert; die Spanne ist dann eine Hypothese für eine echte Umfrage.

Nur Standardbibliothek. Fehlercode 0: gelaufen. 1: keine gültige Antwort oder Fehler.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

FELDER = ("zu_billig", "guenstig", "teuer", "zu_teuer")
WENIG = 30


def zahl(wert) -> float | None:
    if isinstance(wert, bool):
        return None
    if isinstance(wert, (int, float)):
        return float(wert)
    if isinstance(wert, str) and wert.strip():
        try:
            return float(wert.strip().replace(",", "."))
        except ValueError:
            return None
    return None


def einordnen(roh: list[tuple[str, dict]]) -> tuple[list[tuple[float, ...]], list[str]]:
    gueltig, verworfen = [], []
    for herkunft, preis in roh:
        werte = tuple(zahl(preis.get(f)) if isinstance(preis, dict) else None for f in FELDER)
        if any(w is None or w < 0 for w in werte) or list(werte) != sorted(werte):
            verworfen.append(herkunft)
        else:
            gueltig.append(werte)
    return gueltig, verworfen


def aus_antworten(ordner: Path) -> list[tuple[str, dict]]:
    if not ordner.is_dir():
        raise SystemExit(f"Fehler: {ordner} ist kein Ordner")
    roh = []
    for pfad in sorted(ordner.glob("*.json")):
        try:
            daten = json.loads(pfad.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            roh.append((pfad.name, {}))
            continue
        roh.append((pfad.name, daten.get("preis", {}) if isinstance(daten, dict) else {}))
    return roh


def aus_csv(pfad: Path) -> list[tuple[str, dict]]:
    text = pfad.read_text(encoding="utf-8-sig")
    trenner = ";" if text.splitlines()[0].count(";") >= text.splitlines()[0].count(",") else ","
    zeilen = list(csv.DictReader(text.splitlines(), delimiter=trenner))
    if zeilen and not set(FELDER) <= set(zeilen[0]):
        raise SystemExit(f"Fehler: {pfad} braucht die Spalten {', '.join(FELDER)}")
    return [(f"Zeile {i}", z) for i, z in enumerate(zeilen, start=2)]


def kurven(antworten: list[tuple[float, ...]], preis: float) -> dict[str, float]:
    n = len(antworten)
    return {
        "zu_billig": sum(a[0] >= preis for a in antworten) / n,
        "guenstig": sum(a[1] >= preis for a in antworten) / n,
        "teuer": sum(a[2] <= preis for a in antworten) / n,
        "zu_teuer": sum(a[3] <= preis for a in antworten) / n,
    }


def schnitt(punkte: list[float], werte: list[dict], erste, zweite) -> float | None:
    """Erster Preis, an dem `erste` nicht mehr über `zweite` liegt (linear zwischen zwei Punkten).

    Liegen beide Kurven über mehrere Preise gleich auf, gilt die Mitte dieses Abschnitts.
    """
    vorher = None
    differenzen = [erste(w) - zweite(w) for w in werte]
    for i, (preis, d) in enumerate(zip(punkte, differenzen)):
        if d == 0:
            ende = i
            while ende + 1 < len(punkte) and differenzen[ende + 1] == 0:
                ende += 1
            return round((preis + punkte[ende]) / 2, 2)
        if vorher is not None and (vorher[1] > 0) != (d > 0):
            p0, d0 = vorher
            return round(p0 + (preis - p0) * d0 / (d0 - d), 2)
        vorher = (preis, d)
    return None


def berechnen(antworten: list[tuple[float, ...]]) -> dict:
    punkte = sorted({w for a in antworten for w in a})
    werte = [kurven(antworten, p) for p in punkte]
    return {
        "untergrenze": schnitt(punkte, werte, lambda w: w["zu_billig"], lambda w: 1 - w["guenstig"]),
        "optimal": schnitt(punkte, werte, lambda w: w["zu_billig"], lambda w: w["zu_teuer"]),
        "indifferenz": schnitt(punkte, werte, lambda w: w["guenstig"], lambda w: w["teuer"]),
        "obergrenze": schnitt(punkte, werte, lambda w: 1 - w["zu_teuer"], lambda w: w["teuer"]),
    }


def preis_einordnen(antworten: list[tuple[float, ...]], ergebnis: dict, preis: float) -> dict:
    w = kurven(antworten, preis)
    unten, oben = ergebnis["untergrenze"], ergebnis["obergrenze"]
    if unten is None or oben is None:
        lage = "nicht bestimmbar (Spanne unvollständig)"
    elif preis < unten:
        lage = "unter der Spanne"
    elif preis > oben:
        lage = "über der Spanne"
    else:
        lage = "in der Spanne"
    return {"preis": preis, "lage": lage, "anteil_zu_billig": round(w["zu_billig"], 3),
            "anteil_zu_teuer": round(w["zu_teuer"], 3)}


def text(ergebnis: dict) -> str:
    def f(wert):
        return "keiner" if wert is None else f"{wert:.2f}"
    z = [f"Gültige Antworten: {ergebnis['gueltig']}"]
    if ergebnis["verworfen"]:
        z.append(f"Nicht gezählt ({len(ergebnis['verworfen'])}): {', '.join(ergebnis['verworfen'])}")
    if ergebnis["gueltig"] < WENIG:
        z.append(f"Hinweis: weniger als {WENIG} Antworten, die Spanne ist grob.")
    z += ["", "| Punkt | Preis |", "| --- | --- |",
          f"| Untergrenze | {f(ergebnis['untergrenze'])} |", f"| Optimaler Preis | {f(ergebnis['optimal'])} |",
          f"| Indifferenzpreis | {f(ergebnis['indifferenz'])} |", f"| Obergrenze | {f(ergebnis['obergrenze'])} |"]
    if "geplant" in ergebnis:
        g = ergebnis["geplant"]
        z += ["", f"Geplanter Preis {g['preis']:.2f}: {g['lage']}. Zu billig für {g['anteil_zu_billig']:.0%}, "
                  f"zu teuer für {g['anteil_zu_teuer']:.0%}."]
    return "\n".join(z)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    quelle = p.add_mutually_exclusive_group(required=True)
    quelle.add_argument("--antworten", help="Ordner mit den Antworten des Käuferpanels")
    quelle.add_argument("--csv", help="CSV einer echten Umfrage")
    p.add_argument("--preis", type=float, help="geplanter Preis, der eingeordnet wird")
    p.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    roh = aus_antworten(Path(a.antworten)) if a.antworten else aus_csv(Path(a.csv))
    antworten, verworfen = einordnen(roh)
    if not antworten:
        print("Fehler: keine gültige Antwort mit vier Preisen", file=sys.stderr)
        return 1
    ergebnis = {"gueltig": len(antworten), "verworfen": verworfen, **berechnen(antworten)}
    if a.preis is not None:
        ergebnis["geplant"] = preis_einordnen(antworten, ergebnis, a.preis)
    print(json.dumps(ergebnis, ensure_ascii=False, indent=2) if a.json else text(ergebnis))
    return 0


if __name__ == "__main__":
    sys.exit(main())
