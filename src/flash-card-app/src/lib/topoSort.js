/**
 * Sort first-encounter content/exercise cards using DFS pre-order on the provided edges.
 * Order: parent → first child's full subtree → next sibling subtree (depth-first).
 * Edges are resolved transitively through structural nodes not in the card set
 * (e.g. category nodes): if A→excluded→B, an effective edge A→B is added.
 * Already-seen card nodes (seenCount > 0) are NOT traversed through.
 * Sibling tie-breaking is by nextReview date. Cycles are broken at their oldest
 * card; anything downstream of a cycle still follows its parents.
 */
export function topoSortFirstEncounter(cards, edges, allContentNodeIds = new Set()) {
  if (cards.length === 0) return [];
  const cardIds = new Set(cards.map((c) => c.nodeId));
  const { children, parents } = adjacency(effectiveEdges(edges, cardIds, allContentNodeIds), cardIds);
  const byReview = new Map(cards.map((c) => [c.nodeId, c.state.nextReview]));
  const byDate = (a, b) => byReview.get(a).localeCompare(byReview.get(b));
  const order = dfsPreOrder(children, parents, byDate);
  const cardMap = new Map(cards.map((c) => [c.nodeId, c]));
  return order.map((id) => cardMap.get(id));
}

function adjacency(edges, ids = []) {
  const children = new Map([...ids].map((id) => [id, []]));
  const parents = new Map([...ids].map((id) => [id, []]));
  for (const { source, target } of edges) {
    if (!children.has(source)) children.set(source, []);
    if (!parents.has(target)) parents.set(target, []);
    children.get(source).push(target);
    parents.get(target).push(source);
  }
  return { children, parents };
}

/**
 * Every node reachable from `start` (exclusive) along `adj`. `include` decides
 * what is collected, `through` whether the walk continues past a node.
 */
function walk(start, adj, include, through = include) {
  const found = new Set();
  const seen = new Set();
  const stack = [...(adj.get(start) ?? [])];
  while (stack.length > 0) {
    const id = stack.pop();
    if (seen.has(id)) continue;
    seen.add(id);
    if (include(id)) found.add(id);
    if (through(id)) stack.push(...(adj.get(id) ?? []));
  }
  return found;
}

/**
 * Edges between cards, threading through structural nodes (neither a
 * first-encounter card nor a real content node) to their nearest card ancestors.
 */
function effectiveEdges(edges, cardIds, allContentNodeIds) {
  const { parents: rawParents } = adjacency(edges);
  const isStructural = (id) => !cardIds.has(id) && !allContentNodeIds.has(id);
  const out = new Map();
  for (const { source, target } of edges) {
    if (!cardIds.has(target)) continue;
    const sources = cardIds.has(source)
      ? [source]
      : isStructural(source)
        ? walk(source, rawParents, (id) => cardIds.has(id), isStructural)
        : [];
    for (const s of sources) out.set(`${s}\0${target}`, { source: s, target });
  }
  return [...out.values()];
}

/** DFS pre-order from the roots; a node is deferred until all its parents are visited. */
function dfsPreOrder(children, parents, byDate) {
  const result = [];
  const visited = new Set();
  function enter(id) {
    visited.add(id);
    result.push(id);
    [...children.get(id)].sort(byDate).forEach(visit);
  }
  function visit(id) {
    if (visited.has(id)) return;
    if (parents.get(id).some((p) => !visited.has(p))) return;
    enter(id);
  }
  [...parents.keys()].filter((id) => parents.get(id).length === 0).sort(byDate).forEach(visit);
  // Nodes left unvisited sit in or below a cycle. Break a cycle that nothing
  // unvisited outside it points into, otherwise its descendants would be forced
  // ahead of their parents.
  const unvisited = (id) => !visited.has(id);
  for (;;) {
    const remaining = [...parents.keys()].filter(unvisited);
    if (remaining.length === 0) break;
    const breakAt = remaining
      .filter((id) => {
        const down = walk(id, children, unvisited);
        return [...walk(id, parents, unvisited)].every((a) => down.has(a));
      })
      .sort(byDate)[0];
    enter(breakAt);
  }
  return result;
}
