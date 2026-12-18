import { useCallback, useEffect, useState } from "react";

/**
 * Fetches /api/graph on mount and on each call to refresh().
 * Returns { status, nodes, scopes, settings, stats, error, refreshing, version, refresh }
 */
export function useGraph() {
  const [fetchKey, setFetchKey] = useState(0);
  const [version, setVersion] = useState(0);
  const [refreshing, setRefreshing] = useState(false);
  const [state, setState] = useState({
    status: "loading",
    nodes: [],
    edges: [],
    scopes: [],
    settings: { dailyLimit: 20, frozenSince: null },
    stats: null,
    error: null,
  });

  useEffect(() => {
    setRefreshing(fetchKey > 0);
    fetch("/api/graph")
      .then((r) => {
        if (!r.ok) throw new Error(`Server error ${r.status}`);
        return r.json();
      })
      .then(({ nodes, edges, scopes, settings, stats }) => {
        setState({
          status: "ready",
          nodes: nodes ?? [],
          edges: edges ?? [],
          scopes: scopes ?? [],
          settings: settings ?? { dailyLimit: 20, frozenSince: null },
          stats: stats ?? null,
          error: null,
        });
        setVersion((v) => v + 1);
        setRefreshing(false);
      })
      .catch((e) => {
        setState((prev) => ({ ...prev, status: "error", error: e.message }));
        setRefreshing(false);
      });
  }, [fetchKey]);

  const refresh = useCallback(() => setFetchKey((k) => k + 1), []);

  return { ...state, refreshing, version, refresh };
}
