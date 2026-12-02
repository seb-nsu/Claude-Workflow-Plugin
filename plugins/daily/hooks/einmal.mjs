// Einmal je Werkzeugaufruf: Daily-Plugin und Workflow-Plugin bringen dieselben Bash-Hooks mit
// (rtk, Prüfbefehl vor dem Commit). Sind beide aktiv, starten beide Hooks für denselben Aufruf
// gleichzeitig. Wer zuerst die Marke für diesen Aufruf anlegt, arbeitet; der andere lässt
// durch. Eine Ablehnung des einen reicht, damit der Aufruf nicht stattfindet.
//
// Diese Datei ist in beiden Plugins gleich (Test: tools/test_gleiche_teile.py). Nur
// Node-Standardbibliothek. Ohne tool_use_id in der Eingabe (ältere Claude-Code-Versionen) und
// bei jedem eigenen Fehler gilt "arbeiten": lieber doppelt prüfen als gar nicht.

import fs from "node:fs";
import os from "node:os";
import path from "node:path";

const ORDNER = path.join(os.tmpdir(), "claude-hooks-einmal");
const EIN_TAG = 24 * 60 * 60 * 1000;

function aufraeumen() {
  const grenze = Date.now() - EIN_TAG;
  for (const name of fs.readdirSync(ORDNER)) {
    const datei = path.join(ORDNER, name);
    try {
      if (fs.statSync(datei).mtimeMs < grenze) fs.unlinkSync(datei);
    } catch {
      // gleichzeitig entfernt: egal
    }
  }
}

/** true, wenn dieser Hook die Aufgabe "art" für diesen Werkzeugaufruf übernimmt. */
export function einmal(eingabe, art) {
  const id = eingabe && typeof eingabe.tool_use_id === "string" ? eingabe.tool_use_id : "";
  if (!id) return true;
  try {
    fs.mkdirSync(ORDNER, { recursive: true });
    const name = `${art}-${id}`.replace(/[^A-Za-z0-9_.-]/g, "_");
    fs.closeSync(fs.openSync(path.join(ORDNER, name), "wx"));
    if (Math.random() < 0.02) aufraeumen();
    return true;
  } catch (fehler) {
    return fehler.code !== "EEXIST";
  }
}
