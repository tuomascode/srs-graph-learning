// Graph study recalls a scope's whole sub-graph from its overview. Off by
// default — flip to true to offer it again in the study-mode picker.
export const GRAPH_STUDY_ENABLED = false;

// stats.js's scopeStats/dueTodayByType/countDue only fold in graph-card data
// when given a non-empty scopes array — pass their `scopes` argument through
// this helper so due-count badges/totals stay toggle-agnostic-correct instead
// of leaking graph counts into the UI while graph study is disabled.
export function graphScopesFor(scopes) {
  return GRAPH_STUDY_ENABLED ? scopes : [];
}
