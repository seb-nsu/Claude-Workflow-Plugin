// SessionStart-Hook: Gibt es im Projekt eine CLAUDE.md in genau dieser Schreibweise?
//
// - Kein Git-Projekt: nichts.
// - CLAUDE.md vorhanden: nichts, außer sie ist sehr lang (sie wird in jeder Sitzung geladen).
//   Gemessen in Zeichen, weil die Kosten an der Textmenge hängen, nicht an der Zahl der Zeilen.
// - Nur claude.md, Claude.md o. Ä.: Hinweis auf Umbenennen. Unter Windows und macOS findet
//   Claude Code die Datei, unter Linux und in Cloud-Sitzungen nicht.
// - Keine Datei: Hinweis, sie zuerst anzulegen.
//
// Die Ausgabe kommt als zusätzlicher Kontext in die Sitzung. Ist alles in Ordnung, gibt der
// Hook nichts aus und kostet keine Tokens. Abschalten je Projekt: "claude_md_hinweis": false
// in .claude/workflow.json.

import fs from "node:fs";
import path from "node:path";
import { eingabeLesen, konfigLesen, warnen, wurzelFinden } from "./gemeinsam.mjs";

export const GRENZE_ZEICHEN = 10000; // etwa 2.500 bis 3.000 Tokens

function melden(text) {
  process.stdout.write(JSON.stringify({
    hookSpecificOutput: { hookEventName: "SessionStart", additionalContext: text },
  }));
  process.exit(0);
}

try {
  const eingabe = eingabeLesen() || {};
  const wurzel = wurzelFinden(eingabe.cwd || process.env.CLAUDE_PROJECT_DIR || process.cwd());
  if (!wurzel) process.exit(0);
  if (konfigLesen(wurzel).claude_md_hinweis === false) process.exit(0);

  // Genaue Namen vergleichen: existsSync ist unter Windows und macOS unempfindlich für Groß- und Kleinschreibung.
  const namen = fs.readdirSync(wurzel);
  if (namen.includes("CLAUDE.md")) {
    const zeichen = fs.readFileSync(path.join(wurzel, "CLAUDE.md"), "utf8").length;
    if (zeichen > GRENZE_ZEICHEN) {
      melden(
        `Hinweis von daily: Die CLAUDE.md dieses Projekts hat ${zeichen} Zeichen (etwa ${Math.round(zeichen / 3.5)} Tokens) und wird in jeder Sitzung geladen. `
        + "Schlage dem Menschen einmal vor, Details in docs/ auszulagern und dort zu verlinken. Nicht ungefragt ändern.",
      );
    }
    process.exit(0);
  }

  const falsch = namen.find((n) => n.toLowerCase() === "claude.md");
  if (falsch) {
    melden(
      `Hinweis von daily: Die Projektdatei heißt "${falsch}" statt "CLAUDE.md". `
      + "Unter Linux und in Cloud-Sitzungen lädt Claude Code sie deshalb nicht. "
      + `Schlage dem Menschen vor, sie umzubenennen (git mv "${falsch}" tmp.md && git mv tmp.md CLAUDE.md).`,
    );
  }

  const agents = namen.includes("AGENTS.md");
  melden(
    "Hinweis von daily: Dieses Projekt hat keine CLAUDE.md. "
    + (agents
      ? "Es gibt eine AGENTS.md. Schlage vor, eine CLAUDE.md mit der Zeile \"@AGENTS.md\" anzulegen. "
      : "Schlage dem Menschen vor, sie zuerst anzulegen (/init oder von Hand): Zweck, Befehle zum Installieren und Prüfen, Aufbau, Regeln. ")
    + "Nicht ungefragt anlegen.",
  );
} catch (fehler) {
  warnen(`CLAUDE.md-Hinweis übersprungen (${fehler.message})`);
  process.exit(0);
}
