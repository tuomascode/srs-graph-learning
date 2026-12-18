/**
 * Splits index.md content on the first "# hint" heading (case-insensitive).
 * Returns { body, hint } where hint is null when no heading is found.
 */
export function parseHint(content) {
  const idx = (content ?? "").search(/^#\s*hint\s*$/im);
  if (idx === -1) return { body: (content ?? "").trim(), hint: null };
  return {
    body: content.slice(0, idx).trim(),
    hint: content.slice(idx).replace(/^#\s*hint\s*\n?/im, "").trim(),
  };
}

/**
 * Splits exercise .md content on the first "# Answer" heading (case-insensitive).
 * Strips a leading "# Task" header from the task body if present.
 * Returns { task, answer } where answer is null when no "# Answer" heading is found.
 */
export function parseExercise(content) {
  const str = content ?? "";
  const answerIdx = str.search(/^#\s*answer\s*$/im);
  const raw = answerIdx === -1 ? str : str.slice(0, answerIdx);
  const task = raw.replace(/^#\s*task\s*\n?/im, "").trim();
  if (answerIdx === -1) return { task, answer: null };
  const answer = str.slice(answerIdx).replace(/^#\s*answer\s*\n?/im, "").trim();
  return { task, answer };
}
