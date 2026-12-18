import { describe, expect, it } from "vitest";
import { countDue, dueTodayByType, newCardsIntroducedOn, nodesInScope, scopeStats } from "../../src/lib/stats.js";
import { addDays, sm2Update } from "../../src/lib/sm2.js";
import { makeTestGraph } from "../fixtures/testGraph.js";

const D0 = "2026-01-01";
const D1 = addDays(D0, 1);
const D6 = addDays(D0, 6);

// Rate only "content"-type nodes' cards, leaving exercise (and category) nodes
// untouched — mirrors the flash-card-app UI, which never rates two card types
// with the same call.
function rateContentNodes(nodes, quality, today) {
  return nodes.map((node) =>
    node.nodeType === "content" || node.nodeType === undefined
      ? { ...node, flashCards: { content: sm2Update(node.flashCards.content, quality, today) } }
      : node
  );
}

// ---------------------------------------------------------------------------
// Category node filtering — category nodes carry no card; exercise nodes
// (sibling nodes, nodeType "exercise") are counted like any other node.
// ---------------------------------------------------------------------------

function makeCategoryNode(id, today) {
  const st = () => ({ easiness: 2.5, interval: 1, repetitions: 0, nextReview: today });
  return {
    id,
    label: id,
    nodeType: "category",
    flashCards: { content: st() },
  };
}

function makeExerciseNode(id, today) {
  const st = () => ({ easiness: 2.5, interval: 1, repetitions: 0, nextReview: today });
  return {
    id,
    label: id,
    nodeType: "exercise",
    flashCards: { content: st() },
  };
}

describe("category node filtering in scopeStats", () => {
  it("content card on a category node is excluded from total and dueToday", () => {
    const cat = makeCategoryNode("scope/cat-node", D0);
    const ex = makeExerciseNode("scope/ex-node", D0);
    const s = scopeStats([cat, ex], "scope", D0);
    expect(s.total).toBe(1);      // only the exercise node
    expect(s.dueToday).toBe(1);   // exercise is due
  });

  it("reviewed/reps also exclude category content card", () => {
    const cat = makeCategoryNode("scope/cat", D0);
    cat.flashCards.content.repetitions = 2;
    const s = scopeStats([cat], "scope", D0);
    expect(s.reviewed).toBe(0);
    expect(s.reps).toBe(0);
  });

  it("exercise nodes ARE counted", () => {
    const ex = makeExerciseNode("scope/ex", D0);
    const s = scopeStats([ex], "scope", D0);
    expect(s.total).toBe(1);
    expect(s.dueToday).toBe(1);
  });

  it("mixed scope: category + content nodes — category adds nothing to total", () => {
    const { nodes } = makeTestGraph(D0);
    const cat = makeCategoryNode("neural-networks/cat", D0);
    const ex = makeExerciseNode("neural-networks/extra-ex", D0);
    const mixed = [...nodes, cat, ex];
    const nn = scopeStats(mixed, "neural-networks", D0);
    // cat adds 0 to total, ex adds +1
    const nnWithout = scopeStats(nodes, "neural-networks", D0);
    expect(nn.total).toBe(nnWithout.total + 1);
    expect(nn.dueToday).toBe(nnWithout.dueToday + 1);
  });
});

describe("category node filtering in countDue", () => {
  it("content card on category node not counted (isToday=true)", () => {
    const cat = makeCategoryNode("scope/cat", D0);
    const ex = makeExerciseNode("scope/ex", D0);
    expect(countDue([cat, ex], "scope", D0, true)).toBe(1);  // only exercise
  });

  it("content card on category node not counted (exact date)", () => {
    const cat = makeCategoryNode("scope/cat", D0);
    const ex = makeExerciseNode("scope/ex", D0);
    expect(countDue([cat, ex], "scope", D0, false)).toBe(1); // only exercise
  });

  it("exercise nodes counted by countDue", () => {
    const ex = makeExerciseNode("scope/ex", D0);
    expect(countDue([ex], null, D0, true)).toBe(1);
  });
});

// ---------------------------------------------------------------------------
// dueTodayByType
// ---------------------------------------------------------------------------

describe("dueTodayByType — fresh graph", () => {
  it("returns correct per-type counts for a specific scope", () => {
    const { nodes, scopes } = makeTestGraph(D0);
    const nn = dueTodayByType(nodes, "neural-networks", D0, scopes);
    expect(nn.content).toBe(3);    // 3 non-category nodes
    expect(nn.exercises).toBe(4);  // 2+2 exercises
    expect(nn.graph).toBe(1);      // 1 graph card due
  });

  it("scopeId=null aggregates across all nodes and scopes", () => {
    const { nodes, scopes } = makeTestGraph(D0);
    const all = dueTodayByType(nodes, null, D0, scopes);
    expect(all.content).toBe(6);
    expect(all.exercises).toBe(6);
    expect(all.graph).toBe(2);
  });

  it("future graph card excluded when nextReview > today", () => {
    const { nodes, scopes } = makeTestGraph(D0);
    const futureScopes = scopes.map((s) => ({
      ...s,
      graphCard: { state: { ...s.graphCard.state, nextReview: D1 } },
    }));
    const nn = dueTodayByType(nodes, "neural-networks", D0, futureScopes);
    expect(nn.graph).toBe(0);
  });

  it("category node content excluded from content count", () => {
    const { nodes, scopes } = makeTestGraph(D0);
    const catNode = {
      id: "neural-networks/cat",
      label: "cat",
      nodeType: "category",
      flashCards: { content: { nextReview: D0 } },
    };
    const mixed = [...nodes, catNode];
    const nn = dueTodayByType(mixed, "neural-networks", D0, scopes);
    expect(nn.content).toBe(3); // category excluded
  });

  it("without scopes param: graph count is 0 (backward-compatible)", () => {
    const { nodes } = makeTestGraph(D0);
    const nn = dueTodayByType(nodes, "neural-networks", D0);
    expect(nn.graph).toBe(0);
    expect(nn.content).toBe(3);
    expect(nn.exercises).toBe(4);
  });
});

// ---------------------------------------------------------------------------
// graph card counting
// ---------------------------------------------------------------------------

describe("graph card counting in scopeStats", () => {
  it("without scopes param: graph card not counted (backward-compatible)", () => {
    const { nodes } = makeTestGraph(D0);
    const nn = scopeStats(nodes, "neural-networks", D0);
    expect(nn.total).toBe(7); // unchanged: 3 content + 4 exercises
  });

  it("with scopes: graph card added to total", () => {
    const { nodes, scopes } = makeTestGraph(D0);
    const nn = scopeStats(nodes, "neural-networks", D0, scopes);
    expect(nn.total).toBe(8); // +1 graph card
  });

  it("with scopes: due graph card counted in dueToday", () => {
    const { nodes, scopes } = makeTestGraph(D0);
    const nn = scopeStats(nodes, "neural-networks", D0, scopes);
    expect(nn.dueToday).toBe(8); // all content+exercises+graph due
  });

  it("with scopes: reviewed/reps include graph card after rating", () => {
    const { nodes, scopes } = makeTestGraph(D0);
    const ratedScopes = scopes.map((s) => ({
      ...s,
      graphCard: { state: { ...s.graphCard.state, repetitions: 1, nextReview: D1 } },
    }));
    const nn = scopeStats(nodes, "neural-networks", D0, ratedScopes);
    expect(nn.reviewed).toBe(1); // only the graph card has rep > 0
    expect(nn.reps).toBe(1);
    expect(nn.dueToday).toBe(7); // graph card nextReview=D1, not due today
  });
});

describe("graph card counting in countDue", () => {
  it("without scopes param: graph cards not counted (backward-compatible)", () => {
    const { nodes } = makeTestGraph(D0);
    expect(countDue(nodes, null, D0, true)).toBe(12);
  });

  it("with scopes, scopeId=null: all graph cards counted", () => {
    const { nodes, scopes } = makeTestGraph(D0);
    expect(countDue(nodes, null, D0, true, scopes)).toBe(14); // 12 + 2 graph cards
  });

  it("with scopes, specific scopeId: only that scope's graph card counted", () => {
    const { nodes, scopes } = makeTestGraph(D0);
    const nn = countDue(nodes, "neural-networks", D0, true, scopes);
    const pr = countDue(nodes, "probability", D0, true, scopes);
    expect(nn).toBe(8); // 3 content + 4 exercises + 1 graph
    expect(pr).toBe(6); // 3 content + 2 exercises + 1 graph
  });

  it("graph card not counted when nextReview is in future (isToday=true)", () => {
    const { nodes, scopes } = makeTestGraph(D0);
    const futureScopes = scopes.map((s) => ({
      ...s,
      graphCard: { state: { ...s.graphCard.state, nextReview: D1 } },
    }));
    expect(countDue(nodes, null, D0, true, futureScopes)).toBe(12); // graph cards excluded
  });
});

// ---------------------------------------------------------------------------
// scopeStats
// ---------------------------------------------------------------------------

describe("scopeStats — fresh graph", () => {
  it("correct nodeCount for each scope", () => {
    const { nodes } = makeTestGraph(D0);
    const nn = scopeStats(nodes, "neural-networks", D0);
    const pr = scopeStats(nodes, "probability", D0);
    // nodeCount includes exercise nodes — they're real sibling nodes now.
    expect(nn.nodeCount).toBe(7); // 3 content + 4 exercise
    expect(pr.nodeCount).toBe(5); // 3 content + 2 exercise
  });

  it("neural-networks: 3 content cards + 4 exercises = 7 total", () => {
    const { nodes } = makeTestGraph(D0);
    // activation-functions×2 + gradient-descent×2 = 4 exercises
    const nn = scopeStats(nodes, "neural-networks", D0);
    expect(nn.total).toBe(7); // 3×1 content + 4 exercises
  });

  it("probability: 3 content cards + 2 exercises = 5 total", () => {
    const { nodes } = makeTestGraph(D0);
    // bayes-theorem×1 + expectation×1 = 2 exercises
    const pr = scopeStats(nodes, "probability", D0);
    expect(pr.total).toBe(5); // 3×1 content + 2 exercises
  });

  it("fresh graph: reviewed=0, reps=0", () => {
    const { nodes } = makeTestGraph(D0);
    const nn = scopeStats(nodes, "neural-networks", D0);
    expect(nn.reviewed).toBe(0);
    expect(nn.reps).toBe(0);
  });

  it("fresh graph: all cards due today", () => {
    const { nodes } = makeTestGraph(D0);
    const nn = scopeStats(nodes, "neural-networks", D0);
    expect(nn.dueToday).toBe(nn.total);
  });
});

describe("scopeStats — after reviews", () => {
  it("reviewed count increments after good ratings", () => {
    const { nodes } = makeTestGraph(D0);
    const ratedNodes = rateContentNodes(nodes, 5, D0);
    const nn = scopeStats(ratedNodes, "neural-networks", D0);
    // 3 content nodes × 1 card type = 3 cards now reviewed
    expect(nn.reviewed).toBe(3);
  });

  it("dueToday drops to 0 after all content cards rated good (nextReview advanced to D1)", () => {
    const { nodes } = makeTestGraph(D0);
    const ratedNodes = rateContentNodes(nodes, 5, D0);
    const nn = scopeStats(ratedNodes, "neural-networks", D0);
    // Only exercises are still due (not rated)
    expect(nn.dueToday).toBe(4); // 4 exercises still at D0
  });

  it("reps counts total repetitions across all cards in scope", () => {
    const { nodes } = makeTestGraph(D0);
    const ratedNodes = rateContentNodes(nodes, 5, D0); // rep=1
    const nn = scopeStats(ratedNodes, "neural-networks", D0);
    expect(nn.reps).toBe(3); // 3 content nodes × 1 card type × 1 rep each
  });

  it("scope isolation: probability stats unaffected by neural-networks ratings", () => {
    const { nodes } = makeTestGraph(D0);
    const ratedNodes = nodes.map((node) => {
      if (!node.id.startsWith("neural-networks/") || node.nodeType !== "content") return node;
      return { ...node, flashCards: { content: sm2Update(node.flashCards.content, 5, D0) } };
    });
    const pr = scopeStats(ratedNodes, "probability", D0);
    expect(pr.reviewed).toBe(0);
    expect(pr.dueToday).toBe(pr.total);
  });
});

// ---------------------------------------------------------------------------
// countDue
// ---------------------------------------------------------------------------

describe("countDue — fresh graph", () => {
  it("all cards due on D0 (isToday=true includes past-due)", () => {
    const { nodes } = makeTestGraph(D0);
    const total = countDue(nodes, null, D0, true);
    // 6 nodes × 1 content + 6 exercises = 12 total cards
    expect(total).toBe(12);
  });

  it("no cards scheduled for D1 in a fresh graph (all are D0)", () => {
    const { nodes } = makeTestGraph(D0);
    const d1count = countDue(nodes, null, D1, false);
    expect(d1count).toBe(0);
  });

  it("no cards scheduled for D6 in a fresh graph", () => {
    const { nodes } = makeTestGraph(D0);
    expect(countDue(nodes, null, D6, false)).toBe(0);
  });
});

describe("countDue — after reviews", () => {
  it("after good-rating all content cards on D0, 6 scheduled for D1", () => {
    const { nodes } = makeTestGraph(D0);
    const ratedNodes = rateContentNodes(nodes, 5, D0);
    const d1count = countDue(ratedNodes, null, D1, false);
    expect(d1count).toBe(6);
  });

  it("scope filter: neural-networks countDue only counts neural-networks nodes", () => {
    const { nodes } = makeTestGraph(D0);
    const nnCount = countDue(nodes, "neural-networks", D0, true);
    const prCount = countDue(nodes, "probability", D0, true);
    expect(nnCount).toBe(7); // 3 content + 4 exercises
    expect(prCount).toBe(5); // 3 content + 2 exercises
    expect(nnCount + prCount).toBe(12);
  });

  it("isToday=true counts past-due cards too", () => {
    // Create nodes where some nextReview is in the past
    const YESTERDAY = addDays(D0, -1);
    const { nodes } = makeTestGraph(YESTERDAY); // all nextReview = yesterday
    const todayCount = countDue(nodes, null, D0, true);
    expect(todayCount).toBe(12); // past-due included
  });

  it("isToday=false only counts exact date matches", () => {
    const { nodes } = makeTestGraph(D0);
    const ratedNodes = rateContentNodes(nodes, 5, D0); // nextReview=D1
    // Exact match for D1: 6 rated content cards
    const d1exact = countDue(ratedNodes, null, D1, false);
    expect(d1exact).toBe(6);
    // D0 exact: only unrated exercises remain at D0
    const d0exact = countDue(ratedNodes, null, D0, false);
    expect(d0exact).toBe(6);
  });
});

describe("newCardsIntroducedOn", () => {
  const node = (id, nodeType, introducedOn) => ({
    id, nodeType, flashCards: { content: { easiness: 2.5, interval: 1, repetitions: 1, nextReview: D1, introducedOn } },
  });

  it("counts content and exercise nodes introduced on the given date", () => {
    const nodes = [node("s/a", "content", D0), node("s/b", "exercise", D0), node("s/c", "content", D1)];
    expect(newCardsIntroducedOn(nodes, D0)).toBe(2);
    expect(newCardsIntroducedOn(nodes, D1)).toBe(1);
  });

  it("ignores category nodes and never-introduced nodes", () => {
    const nodes = [node("s/cat", "category", D0), node("s/new", "content", undefined)];
    expect(newCardsIntroducedOn(nodes, D0)).toBe(0);
  });
});

describe("nodesInScope", () => {
  const nodes = [{ id: "s/a" }, { id: "s/b/c" }, { id: "st/x" }, { id: "t/y" }];

  it("keeps only nodes under scopeId + '/'", () => {
    expect(nodesInScope(nodes, "s").map((n) => n.id)).toEqual(["s/a", "s/b/c"]);
  });

  it("does not match a scope that is only a string prefix", () => {
    expect(nodesInScope(nodes, "s").map((n) => n.id)).not.toContain("st/x");
  });

  it("returns all nodes when scopeId is null", () => {
    expect(nodesInScope(nodes, null)).toBe(nodes);
  });
});
