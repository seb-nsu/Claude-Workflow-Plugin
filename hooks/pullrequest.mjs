// Regeln für Pull Requests, technisch statt nur als Text im Skill (WP-01, Ablauf Punkt 3).
//
// Gilt für jeden Aufruf (auch die Hauptsitzung), aber nur in Projekten mit
// .claude/workflow.json und nicht, wenn dort "pr_regeln": false steht.
//
//   gh pr create     nur mit --draft, Text nur aus einer Datei (--body-file / -F),
//                    kein schließendes Schlüsselwort in Titel oder Text
//   gh pr edit       Text nur aus einer Datei, kein schließendes Schlüsselwort
//   gh api …/pulls   (neuer Pull Request) nur mit draft=true und body=@<datei>,
//                    kein schließendes Schlüsselwort
//
// Bei einem eigenen Fehler lässt der Hook den Aufruf durch (wie die übrigen Regeln außer
// schutz.mjs). Eine genannte, aber nicht lesbare Textdatei führt zur Ablehnung, weil sich
// der Text dann nicht prüfen lässt.

import fs from "node:fs";
import path from "node:path";

export const SCHLIESSEND = /\b(close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s*:?\s+((?:[\w.-]+\/[\w.-]+)?#\d+|https:\/\/github\.com\/\S+\/issues\/\d+)/i;

// Zerlegt eine Befehlszeile in Wörter, mit einfachen und doppelten Anführungszeichen.
export function woerter(befehl) {
  const ergebnis = [];
  let aktuell = "";
  let quote = null;
  let begonnen = false;
  for (let i = 0; i < befehl.length; i += 1) {
    const z = befehl[i];
    if (quote) {
      if (z === quote) quote = null;
      else if (z === "\\" && quote === '"' && i + 1 < befehl.length) aktuell += befehl[++i];
      else aktuell += z;
    } else if (z === "'" || z === '"') {
      quote = z;
      begonnen = true;
    } else if (/\s/.test(z)) {
      if (begonnen || aktuell) ergebnis.push(aktuell);
      aktuell = "";
      begonnen = false;
    } else if (z === "\\" && i + 1 < befehl.length) {
      aktuell += befehl[++i];
      begonnen = true;
    } else {
      aktuell += z;
      begonnen = true;
    }
  }
  if (begonnen || aktuell) ergebnis.push(aktuell);
  return ergebnis;
}

// Teilt an ;, &&, || und | in einzelne Befehle (ohne Rücksicht auf Anführungszeichen im
// Text; der Text gehört ohnehin in eine Datei).
function befehle(zeile) {
  return zeile.split(/\s*(?:;|&&|\|\||\|)\s*/).filter(Boolean);
}

function wert(liste, namen) {
  for (let i = 0; i < liste.length; i += 1) {
    for (const name of namen) {
      if (liste[i] === name && i + 1 < liste.length) return liste[i + 1];
      if (name.startsWith("--") && liste[i].startsWith(`${name}=`)) return liste[i].slice(name.length + 1);
    }
  }
  return null;
}

function dateiText(datei, cwd) {
  if (datei === "-") return { fehler: "Der Text kommt von der Standardeingabe und lässt sich nicht prüfen. Eine Datei angeben." };
  try {
    return { text: fs.readFileSync(path.resolve(cwd, datei), "utf8") };
  } catch {
    return { fehler: `Die Textdatei ${datei} ist nicht lesbar; der Text lässt sich nicht prüfen.` };
  }
}

function schluesselwort(text, wo) {
  const treffer = SCHLIESSEND.exec(text || "");
  return treffer
    ? `${wo} enthält das schließende Schlüsselwort „${treffer[0]}“. Pull Requests schließen nichts automatisch; `
      + "schreibe stattdessen „Gehört zu #12“. Geschlossen wird erst nach Abnahme und Entscheidung des Menschen."
    : null;
}

function ghPr(w, cwd) {
  const unter = w[2];
  if (unter !== "create" && unter !== "edit") return null;
  if (unter === "create" && !w.includes("--draft") && !w.includes("-d")) {
    return "Pull Requests werden bis zur Abnahme als Entwurf geöffnet: `gh pr create --draft …`.";
  }
  if (w.some((x) => x === "--body" || x === "-b" || x.startsWith("--body="))) {
    return "Der Text eines Pull Requests wird als Datei übergeben (`--body-file <datei>`), nie in der Befehlszeile.";
  }
  if (unter === "create" && w.some((x) => x === "--fill" || x === "-f" || x === "--fill-first" || x === "--fill-verbose")) {
    return "`--fill` übernimmt Text aus den Commits ungeprüft. Den Text als Datei übergeben (`--body-file <datei>`).";
  }
  const titel = wert(w, ["--title", "-t"]);
  const grundTitel = schluesselwort(titel, "Der Titel");
  if (grundTitel) return grundTitel;
  const datei = wert(w, ["--body-file", "-F"]);
  if (unter === "create" && !datei) {
    return "Der Text eines Pull Requests wird als Datei übergeben: `gh pr create --draft --body-file <datei>`.";
  }
  if (datei) {
    const gelesen = dateiText(datei, cwd);
    if (gelesen.fehler) return gelesen.fehler;
    return schluesselwort(gelesen.text, `Die Textdatei ${datei}`);
  }
  return null;
}

function ghApi(w, cwd) {
  const pfad = w.slice(2).find((x) => !x.startsWith("-") && /(^|\/)repos\/[^/]+\/[^/]+\/pulls\/?$/.test(x));
  if (!pfad) return null;
  const felder = {};
  for (let i = 2; i < w.length; i += 1) {
    if (["-f", "-F", "--field", "--raw-field"].includes(w[i]) && i + 1 < w.length) {
      const [name, ...rest] = w[i + 1].split("=");
      felder[name] = rest.join("=");
      i += 1;
    }
  }
  const methode = (wert(w, ["-X", "--method"]) || (Object.keys(felder).length ? "POST" : "GET")).toUpperCase();
  if (methode !== "POST") return null;
  if (felder.draft !== "true") {
    return "Pull Requests werden bis zur Abnahme als Entwurf geöffnet: `-F draft=true` angeben.";
  }
  const grundTitel = schluesselwort(felder.title, "Der Titel");
  if (grundTitel) return grundTitel;
  if (felder.body === undefined) return null;
  if (!felder.body.startsWith("@")) {
    return "Der Text eines Pull Requests wird als Datei übergeben (`-F body=@<datei>`), nie in der Befehlszeile.";
  }
  const gelesen = dateiText(felder.body.slice(1), cwd);
  if (gelesen.fehler) return gelesen.fehler;
  return schluesselwort(gelesen.text, `Die Textdatei ${felder.body.slice(1)}`);
}

export function prPruefen(befehl, cwd) {
  for (const teil of befehle(befehl)) {
    const w = woerter(teil.trim());
    const start = w.indexOf("gh");
    if (start < 0) continue;
    const rest = w.slice(start);
    const grund = rest[1] === "pr" ? ghPr(rest, cwd) : rest[1] === "api" ? ghApi(rest, cwd) : null;
    if (grund) return grund;
  }
  return null;
}
