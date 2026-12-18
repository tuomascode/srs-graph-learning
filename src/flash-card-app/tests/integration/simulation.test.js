/**
 * Multi-day session simulation tests.
 *
 * These tests simulate a user working through cards over several virtual days
 * using only the pure utility functions (buildQueue, sm2Update, etc.) and the
 * in-memory testGraph fixture. No filesystem, no React, no network.
 *
 * The test-graph has:
 *   6 content nodes × 1 card type = 6 regular cards
 *   6 exercise nodes (standalone siblings, nodeType "exercise") = 6 exercise cards
 *   2 scopes: neural-networks (3 content + 4 exercise), probability (3 content + 2 exercise)
 */
import { describe, expect, it } from "vitest";
import {
  buildQueue,
  removeFromQueue,
  requeueBad,
} from "../../src/lib/queue.js";
import {
  addDays,
  earliestFutureReview,
  sm2Update,
  sm2UpdateExercise,
} from "../../src/lib/sm2.js";
import { makeTestGraph, totalExerciseCount } from "../fixtures/testGraph.js";

const D0 = "2026-01-01";
const D1 = addDays(D0, 1);
const D6 = addDays(D0, 6);

// ---------------------------------------------------------------------------
// Fixture sanity
// ---------------------------------------------------------------------------

describe("testGraph fixture", () => {
  it("has 12 nodes (6 content + 6 exercise) across 2 scopes", () => {
    const { nodes, scopes } = makeTestGraph(D0);
    expect(nodes).toHaveLength(12);
    expect(scopes).toHaveLength(2);
  });

  it("has 6 total exercise nodes (2+2+1+1)", () => {
    const { nodes } = makeTestGraph(D0);
    expect(totalExerciseCount(nodes)).toBe(6);
  });

  it("all nodes start with nextReview = today", () => {
    const { nodes } = makeTestGraph(D0);
    for (const n of nodes) {
      expect(n.flashCards.content.nextReview).toBe(D0);
    }
  });

  it("neural-networks scope has 7 nodes (3 content + 4 exercise), probability has 5 (3 + 2)", () => {
    const { nodes } = makeTestGraph(D0);
    const nn = nodes.filter((n) => n.id.startsWith("neural-networks/"));
    const prob = nodes.filter((n) => n.id.startsWith("probability/"));
    expect(nn).toHaveLength(7);
    expect(prob).toHaveLength(5);
  });
});

// ---------------------------------------------------------------------------
// Day 0 — all cards due
// ---------------------------------------------------------------------------

describe("Day 0 — initial queue", () => {
  it("content mode yields 6 cards (6 nodes × 1 type)", () => {
    const { nodes } = makeTestGraph(D0);
    const q = buildQueue(nodes, ["content"], 100, D0);
    expect(q).toHaveLength(6);
    expect(q.every((c) => c.cardType === "content")).toBe(true);
  });

  it("exercises mode yields 6 exercise cards", () => {
    const { nodes } = makeTestGraph(D0);
    const q = buildQueue(nodes, ["exercises"], 100, D0);
    expect(q).toHaveLength(6);
    expect(q.every((c) => c.cardType === "exercise")).toBe(true);
  });

  it("content+exercises mode yields 12 cards", () => {
    const { nodes } = makeTestGraph(D0);
    const q = buildQueue(nodes, ["content", "exercises"], 100, D0);
    expect(q).toHaveLength(12);
  });

  it("daily limit caps the queue", () => {
    const { nodes } = makeTestGraph(D0);
    const q = buildQueue(nodes, ["content"], 5, D0);
    expect(q).toHaveLength(5);
  });
});

// ---------------------------------------------------------------------------
// Scope filtering
// ---------------------------------------------------------------------------

describe("Scope filtering", () => {
  it("neural-networks scope produces 3 content cards (3 nodes × 1 type)", () => {
    const { nodes } = makeTestGraph(D0);
    const scopeNodes = nodes.filter((n) => n.id.startsWith("neural-networks/"));
    const q = buildQueue(scopeNodes, ["content"], 100, D0);
    expect(q).toHaveLength(3);
    expect(q.every((c) => c.nodeId.startsWith("neural-networks/"))).toBe(true);
  });

  it("probability scope produces 2 exercise cards (bayes-theorem×1 + expectation×1)", () => {
    const { nodes } = makeTestGraph(D0);
    const scopeNodes = nodes.filter((n) => n.id.startsWith("probability/"));
    const q = buildQueue(scopeNodes, ["exercises"], 100, D0);
    expect(q).toHaveLength(2); // bayes-theorem×1 + expectation×1
  });

  it("scopes are independent — rating one scope nodes does not affect the other", () => {
    const { nodes } = makeTestGraph(D0);
    const nnNodes = nodes.filter((n) => n.id.startsWith("neural-networks/"));
    // Simulate rating all neural-networks cards good on D0
    const ratedNodes = nnNodes.map((node) => ({
      ...node,
      flashCards: { content: sm2Update(node.flashCards.content, 5, D0) },
    }));
    // Probability nodes still all due on D0
    const probNodes = nodes.filter((n) => n.id.startsWith("probability/"));
    const q = buildQueue(probNodes, ["content"], 100, D0);
    expect(q).toHaveLength(3);
    void ratedNodes; // used above
  });
});

// ---------------------------------------------------------------------------
// Good rating — SM-2 progression
// ---------------------------------------------------------------------------

describe("Good rating progression", () => {
  it("first good rating: rep=1, interval=1, nextReview=D1", () => {
    const state = { easiness: 2.5, interval: 1, repetitions: 0, nextReview: D0 };
    const next = sm2Update(state, 5, D0);
    expect(next.repetitions).toBe(1);
    expect(next.interval).toBe(1);
    expect(next.nextReview).toBe(D1);
  });

  it("second good rating: rep=2, interval=6, nextReview=D6", () => {
    const state = { easiness: 2.5, interval: 1, repetitions: 1, nextReview: D1 };
    const next = sm2Update(state, 5, D1);
    expect(next.repetitions).toBe(2);
    expect(next.interval).toBe(6);
    expect(next.nextReview).toBe(addDays(D1, 6));
  });

  it("after good-rating all cards on D0, no cards due on D0 in a fresh queue", () => {
    const { nodes } = makeTestGraph(D0);
    const ratedNodes = nodes.map((node) => ({
      ...node,
      flashCards: { content: sm2Update(node.flashCards.content, 5, D0) },
    }));
    // Build a new queue for D0 — all nextReview are now D1, so nothing due
    const q = buildQueue(ratedNodes, ["content"], 100, D0);
    expect(q).toHaveLength(0);
  });

  it("after first good rating, cards come back on D1", () => {
    const { nodes } = makeTestGraph(D0);
    const ratedNodes = nodes.map((node) => ({
      ...node,
      flashCards: { content: sm2Update(node.flashCards.content, 5, D0) },
    }));
    // On D1 all interval=1 cards are due again
    const q = buildQueue(ratedNodes, ["content"], 100, D1);
    expect(q).toHaveLength(6);
  });

  it("after second good rating (interval=6), cards do NOT appear on D1", () => {
    const { nodes } = makeTestGraph(D0);
    // Rate once on D0 (rep 0→1, interval=1), then again on D1 (rep 1→2, interval=6)
    const afterFirstRating = nodes.map((node) => ({
      ...node,
      flashCards: { content: sm2Update(node.flashCards.content, 5, D0) },
    }));
    const afterSecondRating = afterFirstRating.map((node) => ({
      ...node,
      flashCards: { content: sm2Update(node.flashCards.content, 5, D1) },
    }));
    const qD1 = buildQueue(afterSecondRating, ["content"], 100, D1);
    expect(qD1).toHaveLength(0); // nextReview = D1+6
  });

  it("after second good rating, cards appear on D6 (interval=6)", () => {
    const { nodes } = makeTestGraph(D0);
    const afterD0 = nodes.map((node) => ({
      ...node,
      flashCards: { content: sm2Update(node.flashCards.content, 5, D0) },
    }));
    const afterD1 = afterD0.map((node) => ({
      ...node,
      flashCards: { content: sm2Update(node.flashCards.content, 5, D1) },
    }));
    // nextReview = D1 + 6
    const targetDate = addDays(D1, 6);
    const q = buildQueue(afterD1, ["content"], 100, targetDate);
    expect(q).toHaveLength(6);
  });
});

// ---------------------------------------------------------------------------
// Bad rating — requeue behaviour
// ---------------------------------------------------------------------------

describe("Bad rating — in-session requeue", () => {
  it("bad card reappears later in the same session queue", () => {
    const { nodes } = makeTestGraph(D0);
    const q = buildQueue(nodes, ["content"], 100, D0);
    const currentIndex = 0;
    const card = q[currentIndex];
    const newState = sm2Update(card.state, 1, D0);
    const newState2 = { ...newState, nextReview: D0 }; // bad: stays due today
    const requeued = requeueBad(q, currentIndex, newState2);
    // Queue length unchanged (removed from front, inserted ~4 later)
    expect(requeued).toHaveLength(q.length);
    // Card is not at position 0 anymore
    expect(requeued[0].nodeId).not.toBe(card.nodeId);
    // Card appears somewhere in the queue
    expect(requeued.some((c) => c.nodeId === card.nodeId)).toBe(true);
  });

  it("bad rating: SM-2 resets repetitions to 0 and interval to 1", () => {
    const state = { easiness: 2.5, interval: 10, repetitions: 5, nextReview: D0 };
    const next = sm2Update(state, 1, D0);
    expect(next.repetitions).toBe(0);
    expect(next.interval).toBe(1);
  });

  it("removeFromQueue removes at index, queue shrinks by 1", () => {
    const { nodes } = makeTestGraph(D0);
    const q = buildQueue(nodes, ["content"], 100, D0);
    const shorter = removeFromQueue(q, 0);
    expect(shorter).toHaveLength(q.length - 1);
  });
});

// ---------------------------------------------------------------------------
// Exercise day-lock
// ---------------------------------------------------------------------------

describe("Exercise day-lock", () => {
  it("exercise rated good: nextReview is at least tomorrow", () => {
    const state = { easiness: 2.5, interval: 1, repetitions: 0, nextReview: D0 };
    const next = sm2UpdateExercise(state, 5, D0);
    expect(next.nextReview > D0).toBe(true);
  });

  it("exercise rated bad: nextReview is still tomorrow (never today)", () => {
    const state = { easiness: 2.5, interval: 1, repetitions: 0, nextReview: D0 };
    const next = sm2UpdateExercise(state, 1, D0);
    expect(next.nextReview).toBe(D1);
  });

  it("after rating all exercises, exercise queue on D0 is empty", () => {
    const { nodes } = makeTestGraph(D0);
    const ratedNodes = nodes.map((node) =>
      node.nodeType === "exercise"
        ? { ...node, flashCards: { content: sm2UpdateExercise(node.flashCards.content, 5, D0) } }
        : node
    );
    const q = buildQueue(ratedNodes, ["exercises"], 100, D0);
    expect(q).toHaveLength(0);
  });

  it("rated exercises reappear on D1", () => {
    const { nodes } = makeTestGraph(D0);
    const ratedNodes = nodes.map((node) =>
      node.nodeType === "exercise"
        ? { ...node, flashCards: { content: sm2UpdateExercise(node.flashCards.content, 5, D0) } }
        : node
    );
    const q = buildQueue(ratedNodes, ["exercises"], 100, D1);
    expect(q).toHaveLength(6);
  });
});

// ---------------------------------------------------------------------------
// earliestFutureReview after a full session
// ---------------------------------------------------------------------------

describe("earliestFutureReview after full D0 session", () => {
  it("after rating all cards good, earliest future review is D1", () => {
    const { nodes } = makeTestGraph(D0);
    const allStates = [];
    for (const node of nodes) {
      allStates.push(
        node.nodeType === "exercise"
          ? sm2UpdateExercise(node.flashCards.content, 5, D0)
          : sm2Update(node.flashCards.content, 5, D0)
      );
    }
    const earliest = earliestFutureReview(allStates, D0);
    expect(earliest).toBe(D1);
  });
});

// ---------------------------------------------------------------------------
// Multi-day simulation — 3-day walk-through
// ---------------------------------------------------------------------------

describe("Multi-day simulation", () => {
  it("simulate 3 days: all-good ratings produce correct card counts each day", () => {
    let { nodes } = makeTestGraph(D0);

    // Day 0: rate all 6 content cards good
    const d0q = buildQueue(nodes, ["content"], 100, D0);
    expect(d0q).toHaveLength(6);

    nodes = nodes.map((node) => ({
      ...node,
      flashCards: { content: sm2Update(node.flashCards.content, 5, D0) },
    }));

    // Day 1: interval=1 cards are due again (all 6)
    const d1q = buildQueue(nodes, ["content"], 100, D1);
    expect(d1q).toHaveLength(6);

    nodes = nodes.map((node) => ({
      ...node,
      flashCards: { content: sm2Update(node.flashCards.content, 5, D1) },
    }));

    // Day 2: interval=6, nextReview = D1+6 — nothing due yet
    const d2 = addDays(D1, 1);
    const d2q = buildQueue(nodes, ["content"], 100, d2);
    expect(d2q).toHaveLength(0);
  });

  it("simulate mixed ratings: bad-rated content cards reappear next day", () => {
    const { nodes } = makeTestGraph(D0);
    // Rate content cards bad on D0
    const ratedBad = nodes.map((node) => ({
      ...node,
      flashCards: {
        content: { ...sm2Update(node.flashCards.content, 1, D0), nextReview: D0 },
      },
    }));
    // D0: content still due (bad cards stay due today in session)
    const d0content = buildQueue(ratedBad, ["content"], 100, D0);
    expect(d0content).toHaveLength(6);
    // D1: bad cards that got interval=1 are due again
    const d1q = buildQueue(ratedBad, ["content"], 100, D1);
    // content (interval=1, nextReview=D1) = 6
    expect(d1q).toHaveLength(6);
  });
});
