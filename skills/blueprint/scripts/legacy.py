"""German names from version 1.x: mapped to the English names of 2.0.

The mapping lives in `hooks/legacy-de.json` of the plugin and is shared with the hooks
(`hooks/legacy.mjs`), so that hooks and scripts read an old `.claude/workflow.json` the same way.
An English key wins if both are present. Standard library only.
"""
from __future__ import annotations

import json
from pathlib import Path

MAP_FILE = Path(__file__).resolve().parents[3] / "hooks" / "legacy-de.json"


def _load() -> dict:
    try:
        data = json.loads(MAP_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


MAP = _load()
KEYS: dict[str, str] = MAP.get("keys", {})
VALUES: dict[str, str] = MAP.get("values", {})


def from_legacy(value):
    if isinstance(value, list):
        return [from_legacy(v) for v in value]
    if isinstance(value, str):
        return VALUES.get(value, value)
    if not isinstance(value, dict):
        return value
    result = {k: from_legacy(v) for k, v in value.items() if k not in KEYS}
    for key, inner in value.items():
        english = KEYS.get(key)
        if english and english not in result:
            result[english] = from_legacy(inner)
    return result


def legacy_keys(value, prefix: str = "") -> list[str]:
    """German keys found anywhere in the value, as dotted paths (for a hint to rename them)."""
    found = []
    if isinstance(value, dict):
        for key, inner in value.items():
            if key in KEYS:
                found.append(prefix + key)
            found += legacy_keys(inner, f"{prefix}{key}.")
    return found
