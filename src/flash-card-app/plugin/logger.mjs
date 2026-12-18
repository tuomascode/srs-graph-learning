import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const LOG_DIR = process.env.FLASHCARD_LOG_DIR
  ? path.resolve(process.env.FLASHCARD_LOG_DIR)
  : path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..", "..", "logs");
const LOG_PATH = path.join(LOG_DIR, "flashcard-app.log");

let fileLogging = null; // null=untried, true=ok, false=failed

function tryEnableFileLogging() {
  try {
    fs.mkdirSync(LOG_DIR, { recursive: true });
    fileLogging = true;
  } catch {
    fileLogging = false;
    console.error(`[logger] Cannot write logs to ${LOG_DIR} — logging to stderr only`);
  }
}

export function log(level, message, data = {}) {
  if (fileLogging === null) tryEnableFileLogging();
  const record = JSON.stringify({ ts: new Date().toISOString(), level, message, ...data });
  if (fileLogging) {
    try {
      fs.appendFileSync(LOG_PATH, record + "\n", "utf8");
    } catch {
      fileLogging = false;
    }
  }
  if (!fileLogging) console.error(record);
}
