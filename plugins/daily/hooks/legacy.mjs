// Version 1.x used German names in .claude/workflow.json, in the machine catalog and in the
// header of roles. Version 2.0 uses English names. fromLegacy() maps the old names to the new
// ones, so existing projects keep working. An English key wins if both are present.
//
// This file and legacy-de.json are the same in the daily plugin and the workflow plugin
// (test: tools/test_shared_parts.py). Node standard library only.

import fs from "node:fs";

const MAP = JSON.parse(fs.readFileSync(new URL("./legacy-de.json", import.meta.url), "utf8"));

export function fromLegacy(value) {
  if (Array.isArray(value)) return value.map(fromLegacy);
  if (typeof value === "string") return Object.hasOwn(MAP.values, value) ? MAP.values[value] : value;
  if (!value || typeof value !== "object") return value;
  const result = {};
  for (const [key, inner] of Object.entries(value)) {
    if (Object.hasOwn(MAP.keys, key)) continue;
    result[key] = fromLegacy(inner);
  }
  for (const [key, inner] of Object.entries(value)) {
    const english = Object.hasOwn(MAP.keys, key) ? MAP.keys[key] : null;
    if (english && !Object.hasOwn(result, english)) result[english] = fromLegacy(inner);
  }
  return result;
}
