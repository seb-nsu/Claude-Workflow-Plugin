// Hook für SubagentStart und SubagentStop: Nachprüfung über git status.
//
// schreibrecht.mjs prüft Write und Edit, bevor sie laufen. Über die Shell (`echo > datei`,
// `sed -i`) kann eine Rolle aber trotzdem schreiben (Probelauf 2.12.2026). Diese Lücke
// schließt die Nachprüfung:
//
//   SubagentStart  Für Rollen mit "schreibrecht" den Stand festhalten: jede geänderte oder neue
//                  Datei laut `git status` mit dem Hash ihres Inhalts.
//   SubagentStop   Den Stand erneut lesen. Jede Datei, die neu geändert, gelöscht oder seit dem
//                  Start anders ist, wird gegen den Bereich der Rolle geprüft (bereichPruefen,
//                  gesperrte Pfade, Schutzziele). Liegt eine außerhalb, endet die Rolle noch
//                  nicht: Sie bekommt die Liste und macht ihre eigenen Änderungen rückgängig.
//
// Während eine Rolle läuft, können auch die Hauptsitzung oder andere Rollen Dateien ändern.
// Darum macht die Rolle nur rückgängig, was sie selbst geändert hat, und nennt den Rest im
// Bericht. Ein zweites Mal hält der Hook dieselbe Rolle nicht auf, er meldet die Dateien dann
// der Hauptsitzung.
//
// Fail open: Ohne Git, ohne Stand vom Start oder bei einem eigenen Fehler prüft der Hook nichts.
// Das Tor vor dem Schreiben bleibt schreibrecht.mjs; das hier ist die Kontrolle danach.

import crypto from "node:crypto";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { bereichPruefen, eingabeLesen, konfigLesen, passt, rolleFinden, wurzelFinden } from "./gemeinsam.mjs";
import { zielPruefen } from "./schutz.mjs";

const GROSS = 20 * 1024 * 1024;
const ABLAGE = path.join(os.tmpdir(), "workflow-nachpruefung");
const HOECHSTENS = 30;

function beenden() {
  process.exit(0);
}

/** {relativer Pfad: Hash des Inhalts oder "-" für gelöscht} aller Dateien, die git status nennt. */
export function standLesen(wurzel) {
  const roh = execFileSync("git", ["status", "--porcelain=v1", "-z", "--untracked-files=all"], {
    cwd: wurzel, encoding: "utf8", maxBuffer: 64 * 1024 * 1024, stdio: ["ignore", "pipe", "ignore"],
  });
  const teile = roh.split("\0");
  const stand = {};
  for (let i = 0; i < teile.length; i++) {
    const eintrag = teile[i];
    if (eintrag.length < 4) continue;
    const art = eintrag.slice(0, 2);
    const relativ = eintrag.slice(3);
    if (art[0] === "R" || art[0] === "C") i += 1; // alter Name folgt als eigener Eintrag
    stand[relativ] = hashVon(path.join(wurzel, relativ));
  }
  return stand;
}

function hashVon(datei) {
  try {
    const info = fs.statSync(datei);
    if (!info.isFile()) return "-";
    if (info.size > GROSS) return `groesse:${info.size}:${info.mtimeMs}`;
    return crypto.createHash("sha1").update(fs.readFileSync(datei)).digest("hex");
  } catch {
    return "-";
  }
}

/** Dateien, die seit dem Start neu im Stand sind, anders aussehen oder wieder sauber sind. */
export function geaendert(vorher, nachher) {
  const namen = new Set([...Object.keys(vorher), ...Object.keys(nachher)]);
  return [...namen].filter((n) => vorher[n] !== nachher[n]).sort();
}

const ablageDatei = (eingabe) => path.join(
  ABLAGE, `${String(eingabe.session_id || "ohne").replace(/[^\w-]/g, "")}-${String(eingabe.agent_id).replace(/[^\w-]/g, "")}.json`,
);

/** Stände abgebrochener Rollen nach zwei Tagen entfernen. */
function aufraeumen() {
  const grenze = Date.now() - 2 * 24 * 3600 * 1000;
  for (const name of fs.readdirSync(ABLAGE)) {
    const datei = path.join(ABLAGE, name);
    try {
      if (fs.statSync(datei).mtimeMs < grenze) fs.rmSync(datei, { force: true });
    } catch { /* egal */ }
  }
}

function verstoesse(rolle, dateien, wurzel, konfig) {
  const liste = [];
  for (const relativ of dateien) {
    let grund = zielPruefen(path.join(wurzel, relativ));
    if (!grund) {
      for (const eintrag of konfig.gesperrt || []) {
        const muster = typeof eintrag === "string" ? eintrag : eintrag.pfad;
        if (muster && passt(relativ, [muster])) grund = `${relativ} ist im Projekt als erzeugte oder gesperrte Datei eingetragen.`;
      }
    }
    if (!grund) grund = bereichPruefen(rolle, relativ, konfig);
    if (grund) liste.push(relativ);
  }
  return liste;
}

function main() {
  const eingabe = eingabeLesen();
  if (!eingabe || !eingabe.agent_type || !eingabe.agent_id) beenden();
  const wurzel = wurzelFinden(eingabe.cwd || process.cwd());
  if (!fs.existsSync(path.join(wurzel, ".git"))) beenden();
  const rolle = rolleFinden(eingabe.agent_type, wurzel);
  if (!rolle) beenden();
  const datei = ablageDatei(eingabe);

  if (eingabe.hook_event_name === "SubagentStart") {
    fs.mkdirSync(ABLAGE, { recursive: true });
    aufraeumen();
    fs.writeFileSync(datei, JSON.stringify({ wurzel, stand: standLesen(wurzel) }));
    beenden();
  }
  if (eingabe.hook_event_name !== "SubagentStop" || !fs.existsSync(datei)) beenden();

  const gemerkt = JSON.parse(fs.readFileSync(datei, "utf8"));
  const konfig = konfigLesen(wurzel);
  const ausserhalb = verstoesse(rolle, geaendert(gemerkt.stand, standLesen(gemerkt.wurzel)), wurzel, konfig);
  const liste = ausserhalb.slice(0, HOECHSTENS).map((d) => `- ${d}`).join("\n")
    + (ausserhalb.length > HOECHSTENS ? `\n- … und ${ausserhalb.length - HOECHSTENS} weitere` : "");

  if (!ausserhalb.length) {
    fs.rmSync(datei, { force: true });
    beenden();
  }
  if (!eingabe.stop_hook_active) {
    // Stand bleibt liegen: Beim nächsten Ende wird wieder gegen den Start verglichen.
    process.stdout.write(JSON.stringify({
      decision: "block",
      reason: `Nachprüfung über git status: Seit deinem Start wurden Dateien außerhalb deines Bereichs `
        + `(Schreibrecht „${rolle.schreibrecht}“) geändert:\n${liste}\n`
        + "Hast du eine davon geändert, auch über die Shell, mach genau diese Änderung rückgängig und melde "
        + "sie der Teamleitung als Vorschlag. Dateien, die du nicht angefasst hast, lässt du unverändert und "
        + "nennst sie in deinem Bericht. Dann beende deine Arbeit.",
    }));
    beenden();
  }
  fs.rmSync(datei, { force: true });
  process.stdout.write(JSON.stringify({
    systemMessage: `workflow: Nach dem Ende von ${rolle.name} sind Dateien außerhalb ihres Bereichs geändert `
      + `(Quelle unklar, Rolle oder Hauptsitzung):\n${liste}`,
  }));
  beenden();
}

try {
  main();
} catch (fehler) {
  process.stderr.write(`workflow: Nachprüfung übersprungen (${fehler.message})\n`);
  process.exit(0);
}
