import { useCallback, useMemo, useState } from "react";
import { applyCustomInterval, applyRating, buildQueue, isNewCard, requeueBad } from "../lib/queue.js";
import { earliestFutureReview, todayString } from "../lib/sm2.js";

async function postFlashMeta(nodeId, cardType, state, today) {
  const body = { nodeId, cardType, state };
  if (today !== todayString()) body.reviewDate = today;
  const res = await fetch("/api/flash-meta", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`flash-meta POST failed: ${res.status}`);
}

async function postSettings(settings) {
  const res = await fetch("/api/settings", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(settings),
  });
  if (!res.ok) throw new Error(`settings POST failed: ${res.status}`);
}

/**
 * Manages the flashcard session queue.
 *
 * @param {object[]} nodes - from useGraph
 * @param {string[]} modes - subset of "content" | "exercises" | "graphs"
 * @param {number} initialLimit - dailyLimit from settings
 * @param {number} newCardsToday - new content cards already introduced today (from graph.stats)
 * @param {string} today - session date; an earlier date back-dates every rating to that day
 * @returns session interface
 */
export function useSession(nodes, modes, initialLimit, scopes = [], edges = [], newCardsToday = 0, today = todayString()) {
  const [dailyLimit, setDailyLimitState] = useState(initialLimit);
  const [queue, setQueue] = useState(() => buildQueue(nodes, modes, initialLimit, today, scopes, edges, newCardsToday));
  const [currentIndex] = useState(0);
  const [newCardsTodayCount, setNewCardsTodayCount] = useState(newCardsToday);

  const currentCard = queue.length > 0 ? queue[currentIndex] : null;
  const isDone = queue.length === 0;

  // All card states (content, exercises, graph) for next-review calculation
  const allCardStates = useMemo(() => {
    const states = [];
    for (const node of nodes) {
      states.push(node.flashCards.content);
    }
    for (const scope of scopes) {
      states.push(scope.graphCard.state);
    }
    return states;
  }, [nodes, scopes]);

  const nextReviewDate = useMemo(
    () => earliestFutureReview(allCardStates, today),
    [allCardStates, today]
  );

  const commit = useCallback(
    async ({ newState, queue: nextQueue }) => {
      await postFlashMeta(currentCard.nodeId, currentCard.cardType, newState, today);

      // A card is only ever "new" once — after this rating its seenCount is > 0,
      // so a later re-rating (e.g. after a bad-requeue) naturally won't recount it.
      // Content and exercise cards share the same daily new-card budget.
      if (isNewCard(currentCard)) setNewCardsTodayCount((n) => n + 1);

      setQueue(nextQueue);
    },
    [currentCard, today]
  );

  const rate = useCallback(
    async (quality) => {
      if (!currentCard) return;
      await commit(applyRating(queue, currentIndex, quality, today));
    },
    [queue, currentCard, currentIndex, commit, today]
  );

  const schedule = useCallback(
    async (days) => {
      if (!currentCard) return;
      await commit(applyCustomInterval(queue, currentIndex, days, today));
    },
    [queue, currentCard, currentIndex, commit, today]
  );

  // Requeue without updating metadata — used when user reviews a first-encounter card
  const review = useCallback(() => {
    if (!currentCard) return;
    setQueue((prev) => requeueBad(prev, currentIndex, currentCard.state));
  }, [currentCard, currentIndex]);

  const reloadCurrentCard = useCallback((newContent) => {
    setQueue((prev) => prev.map((c, i) =>
      i === currentIndex ? { ...c, content: newContent, reloadKey: (c.reloadKey ?? 0) + 1 } : c
    ));
  }, [currentIndex]);

  const setDailyLimit = useCallback(
    async (n) => {
      const clamped = Math.max(1, n);
      setDailyLimitState(clamped);
      await postSettings({ dailyLimit: clamped }).catch(console.error);
      // Rebuild queue with new limit, preserving cards already seen
      setQueue(buildQueue(nodes, modes, clamped, today, scopes, edges, newCardsToday));
    },
    [nodes, modes, scopes, edges, newCardsToday, today]
  );

  return { currentCard, isDone, rate, schedule, review, reloadCurrentCard, remaining: queue.length, dailyLimit, setDailyLimit, nextReviewDate, newCardsTodayCount };
}
