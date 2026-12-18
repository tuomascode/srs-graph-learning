import { describe, expect, it } from "vitest";
import { GRAPH_STUDY_ENABLED, graphScopesFor } from "../../src/lib/config.js";
import { dueTodayByType, scopeStats } from "../../src/lib/stats.js";
import { todayString } from "../../src/lib/sm2.js";
import { makeTestGraph } from "../fixtures/testGraph.js";

// Regression test for: ScopePicker/SummaryTab/ScheduleTab passed the real
// `scopes` array straight into stats.js's graph-aware functions regardless of
// GRAPH_STUDY_ENABLED, so a due graph card still showed up as a "G:N" badge
// (and inflated "N due" totals) even while graph study was toggled off.
// GRAPH_STUDY_ENABLED is currently false — these tests assert against that.

describe("graphScopesFor", () => {
  it("returns an empty array while graph study is disabled", () => {
    expect(GRAPH_STUDY_ENABLED).toBe(false);
    expect(graphScopesFor([{ id: "a" }])).toEqual([]);
  });

  it("a due graph card does not leak into dueTodayByType while graph study is disabled", () => {
    const today = todayString();
    const { nodes, scopes } = makeTestGraph(today);
    // Sanity check the fixture actually has a due graph card to begin with —
    // otherwise this test would pass for the wrong reason.
    expect(scopes.some((s) => s.graphCard.state.nextReview <= today)).toBe(true);

    const byType = dueTodayByType(nodes, null, today, graphScopesFor(scopes));
    expect(byType.graph).toBe(0);
  });

  it("a due graph card does not inflate scopeStats totals while graph study is disabled", () => {
    const today = todayString();
    const { nodes, scopes } = makeTestGraph(today);
    const scopeId = scopes[0].id;

    const withRealScopes = scopeStats(nodes, scopeId, today, scopes);
    const withGuardedScopes = scopeStats(nodes, scopeId, today, graphScopesFor(scopes));

    expect(withGuardedScopes.total).toBe(withRealScopes.total - 1);
    expect(withGuardedScopes.dueToday).toBeLessThanOrEqual(withRealScopes.dueToday);
  });
});
