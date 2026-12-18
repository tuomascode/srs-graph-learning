import { humaniseSlug } from "./humanise.js";
import { parseExercise, parseHint } from "./parse.js";

/**
 * Turn a session queue into printable sheets — one prompt side and one answer
 * side per card, in queue order. Graph cards are skipped (nothing to print).
 *
 * Returns { key, label, scopeLabel, cardType, prompt: {markdown, images}, answer: {markdown, images, notebooks?} }[]
 */
export function buildPrintSheets(queue) {
  const sheets = [];
  for (const card of queue) {
    if (card.cardType !== "content" && card.cardType !== "exercise") continue;
    const parts = card.nodeId.split("/");
    const base = {
      key: `${card.cardType}:${card.nodeId}`,
      nodeId: card.nodeId,
      label: card.label,
      scopeLabel: parts.length > 1 ? humaniseSlug(parts[parts.length - 2]) : null,
      cardType: card.cardType,
    };
    if (card.cardType === "exercise") {
      const { task, answer } = parseExercise(card.content);
      sheets.push({
        ...base,
        prompt: { markdown: task, images: card.taskImages ?? [] },
        answer: { markdown: answer ?? "", images: card.answerImages ?? [], notebooks: card.notebooks ?? [] },
      });
    } else {
      const { body, hint } = parseHint(card.content);
      sheets.push({
        ...base,
        prompt: { markdown: hint ?? "", images: [] },
        answer: { markdown: body, images: card.images ?? [] },
      });
    }
  }
  return sheets;
}
