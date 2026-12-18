import { describe, expect, it } from "vitest";
import { addDays } from "../../src/lib/sm2.js";
import { REQUEUE_OFFSET, applyCustomInterval, applyRating, buildQueue, previewIntervals, removeFromQueue, requeueBad } from "../../src/lib/queue.js";

const TODAY = "2026-05-20";
const FUTURE = "2026-05-30";
const ALL = ["content", "exercises"];
const ALL_MODES = ["content", "exercises", "graphs"];

function makeScope(id, nextReview = TODAY) {
  return {
    id,
    label: id,
    content: `Overview of ${id}.`,
    flashMetaId: `meta-${id}`,
    graphCard: { state: { easiness: 2.5, interval: 1, repetitions: 0, nextReview } },
  };
}

function makeNode(id, contentReview = TODAY, nodeType = "content") {
  return {
    id,
    label: id,
    content: "content",
    neighbours: [],
    flashMetaId: `meta-${id}`,
    nodeType,
    flashCards: {
      content: { easiness: 2.5, interval: 1, repetitions: 0, nextReview: contentReview },
    },
  };
}

function makeExerciseNode(id, exerciseReview = TODAY) {
  return makeNode(id, exerciseReview, "exercise");
}

describe("buildQueue", () => {
  it("excludes cards with future nextReview", () => {
    const nodes = [makeNode("a", TODAY), makeNode("b", FUTURE)];
    const q = buildQueue(nodes, ["content"], 100, TODAY);
    expect(q.map((c) => c.cardType + "-" + c.nodeId)).toEqual(["content-a"]);
  });

  it("respects mode=content", () => {
    const nodes = [makeNode("a")];
    const q = buildQueue(nodes, ["content"], 100, TODAY);
    expect(q).toHaveLength(1);
    expect(q[0].cardType).toBe("content");
  });

  it("respects daily limit", () => {
    const nodes = [makeNode("a"), makeNode("b"), makeNode("c")];
    const q = buildQueue(nodes, ["content"], 3, TODAY);
    expect(q).toHaveLength(3);
  });

  it("sorts by nextReview ascending", () => {
    const nodes = [
      makeNode("late", "2026-05-20"),
      makeNode("early", "2026-05-15"),
    ];
    const q = buildQueue(nodes, ["content"], 100, TODAY);
    expect(q[0].nodeId).toBe("early");
    expect(q[1].nodeId).toBe("late");
  });
});

describe("buildQueue — exercise cards", () => {
  it("includes exercise cards when exercises mode selected", () => {
    const nodes = [makeExerciseNode("a", TODAY)];
    const q = buildQueue(nodes, ["exercises"], 100, TODAY);
    const exCards = q.filter((c) => c.cardType === "exercise");
    expect(exCards).toHaveLength(1);
    expect(exCards[0].nodeId).toBe("a");
  });

  it("excludes exercise cards when exercises mode not selected", () => {
    const nodes = [makeExerciseNode("a", TODAY)];
    const q = buildQueue(nodes, ["content"], 100, TODAY);
    expect(q.filter((c) => c.cardType === "exercise")).toHaveLength(0);
  });

  it("exercise nodes produce no content card, even when content mode is selected", () => {
    const nodes = [makeExerciseNode("a", TODAY)];
    const q = buildQueue(nodes, ALL_MODES, 100, TODAY);
    expect(q.filter((c) => c.cardType === "content")).toHaveLength(0);
  });

  it("excludes exercise cards with future nextReview", () => {
    const nodes = [makeExerciseNode("a", FUTURE)];
    const q = buildQueue(nodes, ALL, 100, TODAY);
    expect(q.filter((c) => c.cardType === "exercise")).toHaveLength(0);
  });

  it("exercises can be selected alongside other modes", () => {
    const nodes = [makeExerciseNode("a", TODAY), makeNode("b", TODAY)];
    const q = buildQueue(nodes, ALL, 100, TODAY);
    expect(q.some((c) => c.cardType === "exercise")).toBe(true);
    expect(q.some((c) => c.cardType === "content")).toBe(true);
  });

  it("new exercise cards share the same daily budget as new content cards", () => {
    const nodes = [makeExerciseNode("a", TODAY), makeExerciseNode("b", TODAY)];
    const q = buildQueue(nodes, ALL, 1, TODAY);
    expect(q).toHaveLength(1);
  });

  it("new content and new exercises together are capped by one shared budget", () => {
    const nodes = [makeNode("content-a", TODAY), makeExerciseNode("ex-a", TODAY)];
    const q = buildQueue(nodes, ALL, 1, TODAY);
    expect(q).toHaveLength(1);
  });
});

describe("buildQueue — category nodes", () => {
  it("category node produces no content card", () => {
    const node = makeNode("a", TODAY, "category");
    const q = buildQueue([node], ["content"], 100, TODAY);
    expect(q.some((c) => c.cardType === "content")).toBe(false);
  });

  it("content node produces a content card", () => {
    const node = makeNode("a", TODAY, "content");
    const q = buildQueue([node], ["content"], 100, TODAY);
    expect(q.some((c) => c.cardType === "content")).toBe(true);
  });

  it("node with missing nodeType (undefined) is treated as content", () => {
    const node = { ...makeNode("a"), nodeType: undefined };
    const q = buildQueue([node], ["content"], 100, TODAY);
    expect(q.some((c) => c.cardType === "content")).toBe(true);
  });

  it("category node produces no exercise card", () => {
    const node = makeNode("a", TODAY, "category");
    const q = buildQueue([node], ["exercises"], 100, TODAY);
    expect(q.some((c) => c.cardType === "exercise")).toBe(false);
  });
});

describe("requeueBad", () => {
  function makeQueue(ids) {
    return ids.map((id) => ({ nodeId: id, state: {} }));
  }

  it("moves card ~2 positions later (3rd card: A, B, C, A)", () => {
    const q = makeQueue(["a", "b", "c", "d", "e", "f", "g"]);
    const result = requeueBad(q, 0, {});
    expect(result[0].nodeId).toBe("b");
    expect(result[2].nodeId).toBe("a");
  });

  it("does not place card at index 0 (next)", () => {
    const q = makeQueue(["a", "b", "c"]);
    const result = requeueBad(q, 0, {});
    expect(result[0].nodeId).not.toBe("a");
  });

  it("handles queue of 2 without crashing", () => {
    const q = makeQueue(["a", "b"]);
    const result = requeueBad(q, 0, {});
    expect(result).toHaveLength(2);
  });

  it("queue of 2: bad card goes to end, not front", () => {
    const q = makeQueue(["a", "b"]);
    const result = requeueBad(q, 0, {});
    expect(result[0].nodeId).toBe("b");
    expect(result[1].nodeId).toBe("a");
  });

  it("increments requeueKey on each bad rating", () => {
    const q = makeQueue(["a", "b", "c"]);
    const r1 = requeueBad(q, 0, {});
    const r2 = requeueBad(r1, r1.findIndex((c) => c.nodeId === "a"), {});
    const a1 = r1.find((c) => c.nodeId === "a");
    const a2 = r2.find((c) => c.nodeId === "a");
    expect(a1.requeueKey).toBe(1);
    expect(a2.requeueKey).toBe(2);
  });

  it("updates card state", () => {
    const q = makeQueue(["a", "b", "c", "d", "e"]);
    const newState = { easiness: 1.5 };
    const result = requeueBad(q, 0, newState);
    const requeued = result.find((c) => c.nodeId === "a");
    expect(requeued.state).toEqual(newState);
  });
});

describe("removeFromQueue", () => {
  it("removes card at index", () => {
    const q = [{ nodeId: "a" }, { nodeId: "b" }, { nodeId: "c" }];
    const result = removeFromQueue(q, 1);
    expect(result.map((c) => c.nodeId)).toEqual(["a", "c"]);
  });
});

describe("review action (requeueBad with unchanged state)", () => {
  function makeCard(id, repetitions = 0) {
    return { nodeId: id, state: { easiness: 2.5, interval: 1, repetitions, nextReview: TODAY } };
  }

  it("requeues card ~2 positions later (3rd card: A, B, C, A)", () => {
    const q = [makeCard("a"), makeCard("b"), makeCard("c"), makeCard("d"), makeCard("e")];
    const original = q[0].state;
    const result = requeueBad(q, 0, original);
    expect(result[0].nodeId).toBe("b");
    expect(result[2].nodeId).toBe("a");
  });

  it("state is unchanged after requeue (repetitions stays 0)", () => {
    const q = [makeCard("a", 0), makeCard("b"), makeCard("c"), makeCard("d"), makeCard("e")];
    const original = q[0].state;
    const result = requeueBad(q, 0, original);
    const requeued = result.find((c) => c.nodeId === "a");
    expect(requeued.state.repetitions).toBe(0);
    expect(requeued.state).toEqual(original);
  });

  it("review does not affect other cards", () => {
    const q = [makeCard("a"), makeCard("b"), makeCard("c")];
    const result = requeueBad(q, 0, q[0].state);
    expect(result.find((c) => c.nodeId === "b").state.repetitions).toBe(0);
    expect(result.find((c) => c.nodeId === "c").state.repetitions).toBe(0);
  });

  it("card with repetitions > 0 would still be requeued (review is a UI-only gate)", () => {
    const q = [makeCard("a", 2), makeCard("b"), makeCard("c"), makeCard("d"), makeCard("e")];
    const result = requeueBad(q, 0, q[0].state);
    const requeued = result.find((c) => c.nodeId === "a");
    expect(requeued.state.repetitions).toBe(2);
  });
});

describe("buildQueue — topological ordering (seenCount=0 content cards)", () => {
  function makeNodeSeen(id, seenCount, contentReview = TODAY) {
    return {
      ...makeNode(id, contentReview),
      flashCards: {
        content: { easiness: 2.5, interval: 1, repetitions: 0, nextReview: contentReview, seenCount },
      },
    };
  }

  it("A→B: parent appears before child when both are first-encounter", () => {
    const nodes = [makeNodeSeen("b", 0), makeNodeSeen("a", 0)];
    const edges = [{ source: "a", target: "b" }];
    const q = buildQueue(nodes, ["content"], 100, TODAY, [], edges);
    const ids = q.map((c) => c.nodeId);
    expect(ids.indexOf("a")).toBeLessThan(ids.indexOf("b"));
  });

  it("chain A→B→C: produces order a, b, c", () => {
    const nodes = [makeNodeSeen("c", 0), makeNodeSeen("b", 0), makeNodeSeen("a", 0)];
    const edges = [{ source: "a", target: "b" }, { source: "b", target: "c" }];
    const q = buildQueue(nodes, ["content"], 100, TODAY, [], edges);
    const ids = q.map((c) => c.nodeId);
    expect(ids.indexOf("a")).toBeLessThan(ids.indexOf("b"));
    expect(ids.indexOf("b")).toBeLessThan(ids.indexOf("c"));
  });

  it("diamond A→{B,C}→D: A first, D last", () => {
    const nodes = ["a", "b", "c", "d"].map((id) => makeNodeSeen(id, 0));
    const edges = [
      { source: "a", target: "b" },
      { source: "a", target: "c" },
      { source: "b", target: "d" },
      { source: "c", target: "d" },
    ];
    const q = buildQueue(nodes, ["content"], 100, TODAY, [], edges);
    const ids = q.map((c) => c.nodeId);
    expect(ids[0]).toBe("a");
    expect(ids[ids.length - 1]).toBe("d");
  });

  it("cycle A↔B: no crash, both cards present", () => {
    const nodes = [makeNodeSeen("a", 0), makeNodeSeen("b", 0)];
    const edges = [{ source: "a", target: "b" }, { source: "b", target: "a" }];
    expect(() => buildQueue(nodes, ["content"], 100, TODAY, [], edges)).not.toThrow();
    const q = buildQueue(nodes, ["content"], 100, TODAY, [], edges);
    expect(q.map((c) => c.nodeId).sort()).toEqual(["a", "b"]);
  });

  it("parent seenCount>0 does not constrain child (seenCount=0): child appears before parent", () => {
    const nodes = [makeNodeSeen("parent", 3), makeNodeSeen("child", 0)];
    const edges = [{ source: "parent", target: "child" }];
    const q = buildQueue(nodes, ["content"], 100, TODAY, [], edges);
    const ids = q.map((c) => c.nodeId);
    expect(ids.indexOf("child")).toBeLessThan(ids.indexOf("parent"));
  });

  it("new exercises are topo-sorted with content: a → ex → b yields a, ex, b", () => {
    const exerciseNode = makeExerciseNode("ex", "2026-05-01");
    const nodes = [makeNodeSeen("b", 0, "2026-05-02"), exerciseNode, makeNodeSeen("a", 0)];
    const edges = [{ source: "a", target: "ex" }, { source: "ex", target: "b" }];
    const q = buildQueue(nodes, ALL, 100, TODAY, [], edges);
    expect(q.map((c) => [c.nodeId, c.cardType])).toEqual([["a", "content"], ["ex", "exercise"], ["b", "content"]]);
  });

  it("no edges: cards ordered by nextReview date (original behaviour preserved)", () => {
    const nodes = [
      makeNodeSeen("late", 0, "2026-05-20"),
      makeNodeSeen("early", 0, "2026-05-15"),
    ];
    const q = buildQueue(nodes, ["content"], 100, TODAY, [], []);
    expect(q[0].nodeId).toBe("early");
    expect(q[1].nodeId).toBe("late");
  });

  it("excluded intermediate node (e.g. category): root → excluded → leaf preserves root before leaf", () => {
    // excluded-bridge is not in nodes at all (simulates a category node or missing node)
    const nodes = [makeNodeSeen("leaf", 0), makeNodeSeen("root", 0)];
    const edges = [
      { source: "root", target: "excluded-bridge" },
      { source: "excluded-bridge", target: "leaf" },
    ];
    const q = buildQueue(nodes, ["content"], 100, TODAY, [], edges);
    const ids = q.map((c) => c.nodeId);
    expect(ids.indexOf("root")).toBeLessThan(ids.indexOf("leaf"));
  });

  it("already-seen node (seenCount>0) does NOT act as a bridge: child of seen node is unconstrained", () => {
    // seen-parent has seenCount=2 → in rest, not in firstEncounter
    // seen-parent is a real card so traversal stops at it — grandparent should not constrain child
    const nodes = [
      makeNodeSeen("grandparent", 0, "2026-05-10"),
      makeNodeSeen("seen-parent", 2),
      makeNodeSeen("child", 0, "2026-05-05"),
    ];
    const edges = [
      { source: "grandparent", target: "seen-parent" },
      { source: "seen-parent", target: "child" },
    ];
    const q = buildQueue(nodes, ["content"], 100, TODAY, [], edges);
    const ids = q.map((c) => c.nodeId);
    // child is unconstrained (seen-parent blocks propagation from grandparent),
    // so date order alone decides: child is older and comes first
    expect(ids.slice(0, 2)).toEqual(["child", "grandparent"]);
  });

  it("already-seen cards (seenCount>0) sorted by date regardless of edges", () => {
    const nodes = [
      makeNodeSeen("b", 2, "2026-05-15"),
      makeNodeSeen("a", 1, "2026-05-20"),
    ];
    const edges = [{ source: "a", target: "b" }];
    const q = buildQueue(nodes, ["content"], 100, TODAY, [], edges);
    // Both seenCount>0, so both in rest sorted by date. b (earlier date) first.
    expect(q[0].nodeId).toBe("b");
    expect(q[1].nodeId).toBe("a");
  });
});

describe("buildQueue — graph cards", () => {
  it("emits one graph card per due scope when mode=graphs", () => {
    const scopes = [makeScope("nn"), makeScope("prob")];
    const q = buildQueue([], ["graphs"], 100, TODAY, scopes);
    expect(q.filter((c) => c.cardType === "graph")).toHaveLength(2);
  });

  it("excludes graph cards with future nextReview", () => {
    const scopes = [makeScope("nn", TODAY), makeScope("prob", FUTURE)];
    const q = buildQueue([], ["graphs"], 100, TODAY, scopes);
    const graphs = q.filter((c) => c.cardType === "graph");
    expect(graphs).toHaveLength(1);
    expect(graphs[0].nodeId).toBe("nn");
  });

  it("excludes graph cards when graphs mode not selected", () => {
    const scopes = [makeScope("nn")];
    const q = buildQueue([], ALL, 100, TODAY, scopes);
    expect(q.filter((c) => c.cardType === "graph")).toHaveLength(0);
  });

  it("graph cards are not limited by the daily new-card limit", () => {
    const nodes = [makeNode("a")];
    const scopes = [makeScope("nn"), makeScope("prob")];
    // Only 1 new content card fits the limit; both graph cards still show.
    const q = buildQueue(nodes, ["content", "graphs"], 1, TODAY, scopes);
    expect(q.filter((c) => c.cardType === "content")).toHaveLength(1);
    expect(q.filter((c) => c.cardType === "graph")).toHaveLength(2);
  });

  it("emitted graph card carries label, content, flashMetaId, nodeId", () => {
    const scope = makeScope("nn");
    const q = buildQueue([], ["graphs"], 100, TODAY, [scope]);
    expect(q[0].label).toBe("nn");
    expect(q[0].content).toBe("Overview of nn.");
    expect(q[0].flashMetaId).toBe("meta-nn");
    expect(q[0].nodeId).toBe("nn");
    expect(q[0].cardType).toBe("graph");
  });

  it("no graph cards when scopes array is empty", () => {
    const q = buildQueue([], ["graphs"], 100, TODAY, []);
    expect(q).toHaveLength(0);
  });
});

describe("buildQueue — newCardsToday budget", () => {
  function makeNodeSeen(id, seenCount, contentReview = TODAY) {
    return {
      ...makeNode(id, contentReview),
      flashCards: {
        content: { easiness: 2.5, interval: 1, repetitions: 0, nextReview: contentReview, seenCount },
      },
    };
  }

  it("newCardsToday shrinks the new-card budget", () => {
    const nodes = [makeNodeSeen("a", 0), makeNodeSeen("b", 0), makeNodeSeen("c", 0)];
    const q = buildQueue(nodes, ["content"], 3, TODAY, [], [], 2);
    expect(q).toHaveLength(1);
  });

  it("newCardsToday >= limit admits zero new cards but leaves reviews untouched", () => {
    const nodes = [
      makeNodeSeen("new-a", 0),
      makeNodeSeen("new-b", 0),
      makeNodeSeen("review-a", 3),
    ];
    const q = buildQueue(nodes, ["content"], 2, TODAY, [], [], 5);
    expect(q.filter((c) => (c.state.seenCount ?? 0) === 0)).toHaveLength(0);
    expect(q.map((c) => c.nodeId)).toEqual(["review-a"]);
  });

  it("already-seen content reviews, already-seen exercise reviews, and graph cards are never capped by newCardsToday", () => {
    const seenExercise = {
      ...makeExerciseNode("ex-a", TODAY),
      flashCards: {
        content: { easiness: 2.5, interval: 1, repetitions: 1, nextReview: TODAY, seenCount: 3 },
      },
    };
    const nodes = [makeNodeSeen("review-a", 2), seenExercise];
    const scopes = [makeScope("nn")];
    const q = buildQueue(nodes, ALL_MODES, 1, TODAY, scopes, [], 10);
    expect(q).toHaveLength(3);
  });

  it("a brand-new exercise IS capped by newCardsToday, unlike an already-seen one", () => {
    const nodes = [makeExerciseNode("new-ex", TODAY)];
    const q = buildQueue(nodes, ["exercises"], 1, TODAY, [], [], 1);
    expect(q).toHaveLength(0);
  });

  it("a queue rebuild (simulated refresh) never exceeds the daily new-card limit in total", () => {
    const limit = 2;
    const allNew = [makeNodeSeen("a", 0), makeNodeSeen("b", 0), makeNodeSeen("c", 0), makeNodeSeen("d", 0)];

    // First build of the day: nothing introduced yet.
    const firstBuild = buildQueue(allNew, ["content"], limit, TODAY, [], [], 0);
    expect(firstBuild).toHaveLength(limit);

    // User rates the two shown cards; they leave the unseen pool and the
    // introduced-today count on disk goes up accordingly.
    const introducedToday = firstBuild.length;

    // App is refreshed: queue rebuilt from scratch with the remaining unseen
    // nodes, now knowing how many were already introduced today.
    const introducedIds = new Set(firstBuild.map((c) => c.nodeId));
    const remainingNodes = allNew.filter((n) => !introducedIds.has(n.id));
    const secondBuild = buildQueue(remainingNodes, ["content"], limit, TODAY, [], [], introducedToday);

    expect(secondBuild).toHaveLength(0);
    expect(introducedToday + secondBuild.length).toBeLessThanOrEqual(limit);
  });
});

describe("buildQueue — study order", () => {
  function node(id, seenCount, nextReview = TODAY) {
    return {
      ...makeNode(id, nextReview),
      flashCards: {
        content: { easiness: 2.5, interval: 1, repetitions: 0, nextReview, seenCount },
      },
    };
  }
  const ids = (q) => q.map((c) => c.nodeId);

  it("unseen cards come before seen reviews, even long-overdue ones", () => {
    const nodes = [node("overdue-review", 3, "2026-05-01"), node("new-a", 0), node("new-b", 0)];
    const q = buildQueue(nodes, ["content"], 100, TODAY);
    expect(ids(q)).toEqual(["new-a", "new-b", "overdue-review"]);
  });

  it("unseen exercises also come before seen reviews", () => {
    const seenExercise = {
      ...makeExerciseNode("seen-ex", "2026-05-01"),
      flashCards: { content: { easiness: 2.5, interval: 1, repetitions: 1, nextReview: "2026-05-01", seenCount: 2 } },
    };
    const nodes = [seenExercise, makeExerciseNode("new-ex")];
    const q = buildQueue(nodes, ["exercises"], 100, TODAY);
    expect(ids(q)).toEqual(["new-ex", "seen-ex"]);
  });

  it("edge A → B shows A first even when B is older and listed first", () => {
    const nodes = [node("b", 0, "2026-05-01"), node("a", 0, "2026-05-19")];
    const q = buildQueue(nodes, ["content"], 100, TODAY, [], [{ source: "a", target: "b" }]);
    expect(ids(q)).toEqual(["a", "b"]);
  });

  it("reversing the edge reverses the order", () => {
    const nodes = [node("a", 0), node("b", 0)];
    const q = buildQueue(nodes, ["content"], 100, TODAY, [], [{ source: "b", target: "a" }]);
    expect(ids(q)).toEqual(["b", "a"]);
  });

  it("daily budget keeps the parent, not the older child", () => {
    const nodes = [node("b", 0, "2026-05-01"), node("a", 0, "2026-05-19")];
    const q = buildQueue(nodes, ["content"], 1, TODAY, [], [{ source: "a", target: "b" }]);
    expect(ids(q)).toEqual(["a"]);
  });

  it("depth-first: a parent's whole subtree precedes its next sibling", () => {
    const nodes = [node("r", 0), node("x", 0, "2026-05-01"), node("x1", 0), node("y", 0, "2026-05-02")];
    const edges = [
      { source: "r", target: "x" },
      { source: "r", target: "y" },
      { source: "x", target: "x1" },
    ];
    const q = buildQueue(nodes, ["content"], 100, TODAY, [], edges);
    expect(ids(q)).toEqual(["r", "x", "x1", "y"]);
  });

  it("a child reached from a cycle still follows its parent", () => {
    // a ↔ b is a cycle; c hangs off b and is the oldest card
    const nodes = [node("a", 0, "2026-05-10"), node("b", 0, "2026-05-11"), node("c", 0, "2026-05-01")];
    const edges = [
      { source: "a", target: "b" },
      { source: "b", target: "a" },
      { source: "b", target: "c" },
    ];
    const q = buildQueue(nodes, ["content"], 100, TODAY, [], edges);
    expect(ids(q)).toEqual(["a", "b", "c"]);
  });

  it("a root pointing into a cycle is still shown first", () => {
    const nodes = [node("r", 0, "2026-05-19"), node("a", 0, "2026-05-01"), node("b", 0, "2026-05-02")];
    const edges = [
      { source: "r", target: "a" },
      { source: "a", target: "b" },
      { source: "b", target: "a" },
    ];
    const q = buildQueue(nodes, ["content"], 100, TODAY, [], edges);
    expect(ids(q)).toEqual(["r", "a", "b"]);
  });
});

describe("applyRating", () => {
  const TOMORROW = "2026-05-21";
  function queueOf(...cards) { return cards; }
  function card(nodeId, cardType = "content") {
    return {
      nodeId,
      cardType,
      state: { easiness: 2.5, interval: 1, repetitions: 0, nextReview: TODAY, seenCount: 0 },
    };
  }

  it("bad content card stays due today and is requeued REQUEUE_OFFSET later", () => {
    const q = queueOf(card("a"), card("b"), card("c"), card("d"));
    const { newState, queue } = applyRating(q, 0, 1, TODAY);
    expect(newState.nextReview).toBe(TODAY);
    expect(queue.map((c) => c.nodeId)).toEqual(["b", "c", "a", "d"]);
    expect(queue[REQUEUE_OFFSET].state).toBe(newState);
  });

  it("neutral and good content cards are removed and scheduled for tomorrow", () => {
    for (const quality of [3, 5]) {
      const { newState, queue } = applyRating(queueOf(card("a"), card("b")), 0, quality, TODAY);
      expect(newState.nextReview).toBe(TOMORROW);
      expect(queue.map((c) => c.nodeId)).toEqual(["b"]);
    }
  });

  it("bad exercise is removed, not requeued, and scheduled for tomorrow", () => {
    const q = queueOf(card("ex", "exercise"), card("b"), card("c"));
    const { newState, queue } = applyRating(q, 0, 1, TODAY);
    expect(newState.nextReview).toBe(TOMORROW);
    expect(queue.map((c) => c.nodeId)).toEqual(["b", "c"]);
  });

  it("good exercise is removed", () => {
    const { queue } = applyRating(queueOf(card("ex", "exercise"), card("b")), 0, 5, TODAY);
    expect(queue.map((c) => c.nodeId)).toEqual(["b"]);
  });

  it("increments seenCount so the card is no longer new", () => {
    const { newState } = applyRating(queueOf(card("a")), 0, 5, TODAY);
    expect(newState.seenCount).toBe(1);
  });
});

describe("applyCustomInterval", () => {
  const card = (nodeId, cardType = "content") => ({
    nodeId,
    cardType,
    state: { easiness: 2.5, interval: 1, repetitions: 0, nextReview: TODAY, seenCount: 0 },
  });

  it("removes the card and schedules it exactly n days ahead", () => {
    for (const cardType of ["content", "exercise", "graph"]) {
      const { newState, queue } = applyCustomInterval([card("a", cardType), card("b")], 0, 4, TODAY);
      expect(newState.nextReview).toBe(addDays(TODAY, 4));
      expect(newState.seenCount).toBe(1);
      expect(queue.map((c) => c.nodeId)).toEqual(["b"]);
    }
  });
});

describe("previewIntervals", () => {
  const newState = { easiness: 2.5, interval: 1, repetitions: 0, nextReview: TODAY, seenCount: 0 };
  const matureState = { easiness: 2.5, interval: 6, repetitions: 2, nextReview: TODAY, seenCount: 3 };

  it("new content card: bad stays today, neutral/good tomorrow", () => {
    const card = { nodeId: "a", cardType: "content", state: newState };
    expect(previewIntervals(card, TODAY)).toEqual({ 1: 0, 3: 1, 5: 1 });
  });

  it("mature content card: neutral/good grow the interval by the updated easiness", () => {
    const card = { nodeId: "a", cardType: "content", state: matureState };
    expect(previewIntervals(card, TODAY)).toEqual({ 1: 0, 3: 14, 5: 16 });
  });

  it("exercise card: bad is never same-day", () => {
    const card = { nodeId: "e", cardType: "exercise", state: newState };
    expect(previewIntervals(card, TODAY)[1]).toBe(1);
  });

  it("matches the nextReview applyRating actually persists", () => {
    for (const cardType of ["content", "exercise", "graph"]) {
      for (const state of [newState, matureState]) {
        const card = { nodeId: "x", cardType, state };
        const preview = previewIntervals(card, TODAY);
        for (const quality of [1, 3, 5]) {
          const { newState: persisted } = applyRating([card], 0, quality, TODAY);
          expect(persisted.nextReview).toBe(addDays(TODAY, preview[quality]));
        }
      }
    }
  });
});
