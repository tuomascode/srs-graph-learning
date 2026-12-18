import { daysBetween, scheduleInDays, sm2Update, sm2UpdateExercise, todayString } from "./sm2.js";
import { topoSortFirstEncounter } from "./topoSort.js";

/**
 * Build a session queue from nodes.
 *
 * modes: string[] — subset of "content" | "exercises" | "graphs"
 * limit: max number of NEW (unstudied, seenCount === 0) content + exercise
 *   cards per day — the two share one daily budget
 * edges: directed edges from /api/graph for topological ordering
 * newCardsToday: new content/exercise cards already introduced today (see
 *   fs-api.mjs stats.newCardsToday) — subtracted from `limit` so the budget
 *   survives a queue rebuild (e.g. the refresh button or a page reload).
 *
 * Returns Card[]:
 *   { nodeId, cardType, label, content, neighbours, flashMetaId, state }
 *
 * First-encounter content/exercise cards (seenCount === 0) are ordered
 * topologically so that parent nodes appear before their children, then
 * capped to the remaining shared daily new-card budget. All other due cards
 * (reviews and graph cards) are NOT subject to the daily limit and follow in
 * full, sorted by nextReview date.
 */
export function isNewCard(c) {
  return (c.cardType === "content" || c.cardType === "exercise") && (c.state.seenCount ?? 0) === 0;
}
export function buildQueue(nodes, modes, limit, today = todayString(), scopes = [], edges = [], newCardsToday = 0) {
  const cards = [];

  for (const node of nodes) {
    if (modes.includes("content") && node.nodeType !== "category" && node.nodeType !== "exercise") {
      cards.push(makeCard(node, "content"));
    }
    if (modes.includes("exercises") && node.nodeType === "exercise") {
      cards.push(makeCard(node, "exercise"));
    }
  }

  if (modes.includes("graphs")) {
    for (const scope of scopes) {
      cards.push({
        nodeId: scope.id,
        cardType: "graph",
        label: scope.label,
        content: scope.content ?? "",
        flashMetaId: scope.flashMetaId,
        state: scope.graphCard.state,
        neighbours: [],
      });
    }
  }

  const due = cards.filter((c) => c.state.nextReview <= today);

  const firstEncounter = due.filter(isNewCard);
  const rest = due
    .filter((c) => !isNewCard(c))
    .sort((a, b) => a.state.nextReview.localeCompare(b.state.nextReview));

  // All real content node IDs (any seenCount) — used to distinguish category/structural
  // nodes from actual card nodes when resolving transitive edges through excluded nodes.
  const allContentNodeIds = new Set(
    nodes.filter((n) => n.nodeType !== "category").map((n) => n.id)
  );

  const remainingNewBudget = Math.max(0, limit - newCardsToday);
  const newCards = topoSortFirstEncounter(firstEncounter, edges, allContentNodeIds).slice(0, remainingNewBudget);
  return [...newCards, ...rest];
}

function makeCard(node, cardType) {
  // Exercise nodes carry one card, stored in the "content" flash-card bucket
  // (see fs-api.mjs handlePostFlashMeta) since each exercise node has exactly one card.
  const stateKey = cardType === "exercise" ? "content" : cardType;
  return {
    nodeId: node.id,
    cardType,
    label: node.label,
    content: node.content,
    images: node.images ?? [],
    taskImages: node.taskImages ?? [],
    answerImages: node.answerImages ?? [],
    notebooks: node.notebooks ?? [],
    neighbours: node.neighbours,
    flashMetaId: node.flashMetaId,
    state: node.flashCards[stateKey],
  };
}

// How many positions ahead a bad/come-back-later card is reinserted.
// With offset 2: A → B, C, A (A reappears as the 3rd card).
export const REQUEUE_OFFSET = 2;

/**
 * Requeue a bad card REQUEUE_OFFSET positions later.
 * Mutates a copy of the queue — returns the new array.
 * currentIndex: index of the card that was rated bad.
 */
export function requeueBad(queue, currentIndex, newState) {
  const card = { ...queue[currentIndex], state: newState, requeueKey: (queue[currentIndex].requeueKey ?? 0) + 1 };
  const without = [...queue.slice(0, currentIndex), ...queue.slice(currentIndex + 1)];
  const insertAt = Math.min(currentIndex + REQUEUE_OFFSET, without.length);
  without.splice(insertAt, 0, card);
  return without;
}

/**
 * Rate the card at currentIndex. Returns the card's new SM-2 state and the
 * resulting queue: bad content cards stay due today and are requeued; exercises
 * are never repeated same-day, so they always leave the queue.
 */
export function applyRating(queue, currentIndex, quality, today = todayString()) {
  const card = queue[currentIndex];
  const newState = nextCardState(card, quality, today);
  if (card.cardType !== "exercise" && quality < 3) {
    return { newState, queue: requeueBad(queue, currentIndex, newState) };
  }
  return { newState, queue: removeFromQueue(queue, currentIndex) };
}

/** Schedule the card at currentIndex exactly `days` ahead; it always leaves the queue. */
export function applyCustomInterval(queue, currentIndex, days, today = todayString()) {
  const newState = scheduleInDays(queue[currentIndex].state, days, today);
  return { newState, queue: removeFromQueue(queue, currentIndex) };
}

/** The SM-2 state a card would be persisted with if rated `quality` today. */
export function nextCardState(card, quality, today = todayString()) {
  if (card.cardType === "exercise") return sm2UpdateExercise(card.state, quality, today);
  const newState = sm2Update(card.state, quality, today);
  if (quality < 3) newState.nextReview = today;
  return newState;
}

/** Days until next review for each rating: { 1: bad, 3: neutral, 5: good }. */
export function previewIntervals(card, today = todayString()) {
  const result = {};
  for (const quality of [1, 3, 5]) {
    result[quality] = daysBetween(today, nextCardState(card, quality, today).nextReview);
  }
  return result;
}

/**
 * Remove a card from the queue (after good/neutral rating).
 * Returns the new array.
 */
export function removeFromQueue(queue, currentIndex) {
  return [...queue.slice(0, currentIndex), ...queue.slice(currentIndex + 1)];
}
