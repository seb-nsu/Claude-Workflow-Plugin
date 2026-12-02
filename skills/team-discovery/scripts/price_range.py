#!/usr/bin/env python3
"""Price range after Van Westendorp from four price answers per person.

Run in the project's root folder:
    python3 price_range.py --answers docs/discovery/2026-11-26/panel/answers [--price 9.90] [--json]
    python3 price_range.py --csv survey.csv [--price 9.90] [--json]

Every person names four prices: too cheap (doubts about quality), cheap (a good deal),
expensive (still conceivable) and too expensive (out of the question). The source is the
answers of the buyer panel (`price` in every JSON file) or a CSV file of a real survey with the
columns too_cheap, cheap, expensive, too_expensive (separator semicolon or comma). The German
columns of version 1.x (zu_billig, guenstig, teuer, zu_teuer) are read too.

The answers give four share curves over the price. Their intersections:
  - Lower bound:        "too cheap"     crosses "not cheap"
  - Optimal price:      "too cheap"     crosses "too expensive"
  - Indifference price: "cheap"         crosses "expensive"
  - Upper bound:        "too expensive" crosses "not expensive"
Between lower and upper bound lies the acceptable range. Intersections are interpolated
linearly between two named prices. Where there is no intersection, the value is "none".

Answers with missing numbers or the wrong order do not count and are named.
Below 30 valid answers a note says that the range is rough. Panel answers are
simulated; the range is then a hypothesis for a real survey.

Standard library only. Exit code 0: ran. 1: no valid answer or an error.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

FIELDS = ("too_cheap", "cheap", "expensive", "too_expensive")
LEGACY_FIELDS = ("zu_billig", "guenstig", "teuer", "zu_teuer")
FEW = 30


def number(value) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str) and value.strip():
        try:
            return float(value.strip().replace(",", "."))
        except ValueError:
            return None
    return None


def field(price: dict, i: int):
    return price.get(FIELDS[i], price.get(LEGACY_FIELDS[i]))


def classify(raw: list[tuple[str, dict]]) -> tuple[list[tuple[float, ...]], list[str]]:
    valid, rejected = [], []
    for origin, price in raw:
        values = tuple(number(field(price, i)) if isinstance(price, dict) else None for i in range(4))
        if any(w is None or w < 0 for w in values) or list(values) != sorted(values):
            rejected.append(origin)
        else:
            valid.append(values)
    return valid, rejected


def from_answers(folder: Path) -> list[tuple[str, dict]]:
    if not folder.is_dir():
        raise SystemExit(f"Error: {folder} is not a folder")
    raw = []
    for path in sorted(folder.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            raw.append((path.name, {}))
            continue
        raw.append((path.name, data.get("price", data.get("preis", {})) if isinstance(data, dict) else {}))
    return raw


def from_csv(path: Path) -> list[tuple[str, dict]]:
    text = path.read_text(encoding="utf-8-sig")
    separator = ";" if text.splitlines()[0].count(";") >= text.splitlines()[0].count(",") else ","
    rows = list(csv.DictReader(text.splitlines(), delimiter=separator))
    if rows and not (set(FIELDS) <= set(rows[0]) or set(LEGACY_FIELDS) <= set(rows[0])):
        raise SystemExit(f"Error: {path} needs the columns {', '.join(FIELDS)}")
    return [(f"Row {i}", z) for i, z in enumerate(rows, start=2)]


def curves(answers: list[tuple[float, ...]], price: float) -> dict[str, float]:
    n = len(answers)
    return {
        "too_cheap": sum(a[0] >= price for a in answers) / n,
        "cheap": sum(a[1] >= price for a in answers) / n,
        "expensive": sum(a[2] <= price for a in answers) / n,
        "too_expensive": sum(a[3] <= price for a in answers) / n,
    }


def intersection(points: list[float], values: list[dict], first, second) -> float | None:
    """First price at which `first` no longer lies above `second` (linear between two points).

    If both curves are equal over several prices, the middle of that stretch applies.
    """
    before = None
    differences = [first(w) - second(w) for w in values]
    for i, (price, d) in enumerate(zip(points, differences)):
        if d == 0:
            end = i
            while end + 1 < len(points) and differences[end + 1] == 0:
                end += 1
            return round((price + points[end]) / 2, 2)
        if before is not None and (before[1] > 0) != (d > 0):
            p0, d0 = before
            return round(p0 + (price - p0) * d0 / (d0 - d), 2)
        before = (price, d)
    return None


def calculate(answers: list[tuple[float, ...]]) -> dict:
    points = sorted({w for a in answers for w in a})
    values = [curves(answers, p) for p in points]
    return {
        "lower_bound": intersection(points, values, lambda w: w["too_cheap"], lambda w: 1 - w["cheap"]),
        "optimal": intersection(points, values, lambda w: w["too_cheap"], lambda w: w["too_expensive"]),
        "indifference": intersection(points, values, lambda w: w["cheap"], lambda w: w["expensive"]),
        "upper_bound": intersection(points, values, lambda w: 1 - w["too_expensive"], lambda w: w["expensive"]),
    }


def place_price(answers: list[tuple[float, ...]], result: dict, price: float) -> dict:
    w = curves(answers, price)
    low, high = result["lower_bound"], result["upper_bound"]
    if low is None or high is None:
        position = "cannot be placed (range incomplete)"
    elif price < low:
        position = "below the range"
    elif price > high:
        position = "above the range"
    else:
        position = "in the range"
    return {"price": price, "position": position, "share_too_cheap": round(w["too_cheap"], 3),
            "share_too_expensive": round(w["too_expensive"], 3)}


def text(result: dict) -> str:
    def f(value):
        return "none" if value is None else f"{value:.2f}"
    z = [f"Valid answers: {result['valid']}"]
    if result["rejected"]:
        z.append(f"Not counted ({len(result['rejected'])}): {', '.join(result['rejected'])}")
    if result["valid"] < FEW:
        z.append(f"Note: fewer than {FEW} answers, the range is rough.")
    z += ["", "| Point | Price |", "| --- | --- |",
          f"| Lower bound | {f(result['lower_bound'])} |", f"| Optimal price | {f(result['optimal'])} |",
          f"| Indifference price | {f(result['indifference'])} |", f"| Upper bound | {f(result['upper_bound'])} |"]
    if "planned" in result:
        g = result["planned"]
        z += ["", f"Planned price {g['price']:.2f}: {g['position']}. Too cheap for {g['share_too_cheap']:.0%}, "
                  f"too expensive for {g['share_too_expensive']:.0%}."]
    return "\n".join(z)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--answers", help="folder with the answers of the buyer panel")
    source.add_argument("--csv", help="CSV of a real survey")
    p.add_argument("--price", type=float, help="planned price to place in the range")
    p.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    raw = from_answers(Path(a.answers)) if a.answers else from_csv(Path(a.csv))
    answers, rejected = classify(raw)
    if not answers:
        print("Error: no valid answer with four prices", file=sys.stderr)
        return 1
    result = {"valid": len(answers), "rejected": rejected, **calculate(answers)}
    if a.price is not None:
        result["planned"] = place_price(answers, result, a.price)
    print(json.dumps(result, ensure_ascii=False, indent=2) if a.json else text(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
