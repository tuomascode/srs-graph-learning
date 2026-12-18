/**
 * Pure stats functions, extracted so they can be tested without React rendering.
 * Used by SummaryTab and ScheduleTab.
 */

/**
 * Nodes belonging to a scope: every node whose id starts with `scopeId + "/"`.
 * scopeId = null means all nodes.
 */
export function nodesInScope(nodes, scopeId) {
  return scopeId === null ? nodes : nodes.filter((n) => n.id.startsWith(scopeId + "/"));
}

/**
 * Aggregate card counts for a single scope.
 * scopeId: scope node id (e.g. "neural-networks"). All nodes whose id starts
 *   with `scopeId + "/"` belong to this scope.
 */
export function scopeStats(nodes, scopeId, today, scopes = []) {
  const sNodes = nodesInScope(nodes, scopeId);
  let total = 0, reviewed = 0, reps = 0, dueToday = 0;

  for (const node of sNodes) {
    if (node.nodeType !== "category") {
      const s = node.flashCards.content;
      total++;
      if (s.repetitions > 0) reviewed++;
      reps += s.repetitions;
      if (s.nextReview <= today) dueToday++;
    }
  }

  const scope = scopes.find((s) => s.id === scopeId);
  if (scope) {
    const gs = scope.graphCard.state;
    total++;
    if (gs.repetitions > 0) reviewed++;
    reps += gs.repetitions;
    if (gs.nextReview <= today) dueToday++;
  }

  return { nodeCount: sNodes.length, total, reviewed, reps, dueToday };
}

/**
 * Count cards due today, broken down by study type, for a scope.
 * scopeId = null aggregates across all nodes/scopes.
 * Returns { content, exercises, graph }.
 */
export function dueTodayByType(nodes, scopeId, today, scopes = []) {
  const sNodes = nodesInScope(nodes, scopeId);
  let content = 0, exercises = 0, graph = 0;

  for (const node of sNodes) {
    if (node.nodeType === "category") continue;
    const due = node.flashCards.content.nextReview <= today;
    if (!due) continue;
    if (node.nodeType === "exercise") exercises++;
    else content++;
  }

  const matchingScopes = scopeId === null ? scopes : scopes.filter((s) => s.id === scopeId);
  for (const scope of matchingScopes) {
    if (scope.graphCard.state.nextReview <= today) graph++;
  }

  return { content, exercises, graph };
}

/**
 * Count cards due on a specific date for a scope (or all nodes when scopeId is null).
 * isToday: when true, counts cards due on or before dateStr (catch-up); otherwise
 *   counts only cards due exactly on dateStr (scheduled).
 */
export function countDue(nodes, scopeId, dateStr, isToday, scopes = []) {
  const sNodes = nodesInScope(nodes, scopeId);
  let count = 0;
  for (const node of sNodes) {
    if (node.nodeType !== "category") {
      const r = node.flashCards.content.nextReview;
      if (isToday ? r <= dateStr : r === dateStr) count++;
    }
  }

  const matchingScopes = scopeId === null ? scopes : scopes.filter((s) => s.id === scopeId);
  for (const scope of matchingScopes) {
    const r = scope.graphCard.state.nextReview;
    if (isToday ? r <= dateStr : r === dateStr) count++;
  }

  return count;
}

/**
 * New (first-rated) content/exercise cards introduced on `date` — the client-side
 * twin of the server's stats.newCardsToday, for back-dated sessions.
 */
export function newCardsIntroducedOn(nodes, date) {
  return nodes.filter((n) => n.nodeType !== "category" && n.flashCards.content.introducedOn === date).length;
}
