"""Add and remove edge callbacks."""

from __future__ import annotations

import logging
from pathlib import Path

import dash
from dash import Input, Output, State

from graph_app import state as S
from graph_app.data import undo
from graph_app.callbacks._helpers import EXPANDED_NODE_MSG, get_elements, get_elements_and_counts, make_service, push, toolbar_counts_label

logger = logging.getLogger(__name__)


def register(app: dash.Dash, map_dir: Path) -> None:

    @app.callback(
        Output(S.CYTO, "elements", allow_duplicate=True),
        Output(S.STATUS, "children", allow_duplicate=True),
        Output(S.TOOLBAR_COUNTS, "children", allow_duplicate=True),
        Output(S.UNDO_STACK, "data", allow_duplicate=True),
        Input(S.BTN_ADD_EDGE, "n_clicks"),
        State(S.CYTO, "selectedNodeData"),
        State(S.MAP_ROOT, "data"),
        State(S.UNDO_STACK, "data"),
        State(S.EXPAND_DEPTH, "data"),
        prevent_initial_call=True,
    )
    def on_add_edge(
        n_clicks: int,
        selected: list[dict] | None,
        map_root: str | None,
        undo_stack: list | None,
        expand_depth: int | None,
    ) -> tuple:
        svc = make_service(map_root)
        if not n_clicks:
            return dash.no_update, dash.no_update, dash.no_update, dash.no_update
        if not selected:
            return dash.no_update, "Select exactly two concepts, then Add edge (or press e).", dash.no_update, dash.no_update
        n_sel = len(selected)
        if n_sel > 2:
            return dash.no_update, f"Pick exactly two nodes — you have {n_sel} selected (right-click to adjust).", dash.no_update, dash.no_update
        if n_sel < 2:
            return dash.no_update, "Select two concepts (right-click to multi-select), then Add edge.", dash.no_update, dash.no_update
        a = selected[0].get("id")
        b = selected[1].get("id")
        if not a or not b or a == b:
            return dash.no_update, "Could not read two distinct nodes.", dash.no_update, dash.no_update
        if "/" in (a or "") or "/" in (b or ""):
            return dash.no_update, EXPANDED_NODE_MSG, dash.no_update, dash.no_update
        nodes, edges = svc.load_map_state()
        pair = (a, b)
        rev = (b, a)
        exists = any(
            (e["source"], e["target"]) in (pair, rev) or (e["target"], e["source"]) in (pair, rev)
            for e in edges
        )
        if exists:
            return dash.no_update, "That connection already exists.", dash.no_update, dash.no_update
        pre_graph_raw = svc.read_graph_raw()
        new_edge: dict[str, str] = {"source": a, "target": b}
        svc.save_edges(list(edges) + [new_edge])
        cmd = undo.add_edge(
            map_root=str(svc.root),
            pre_graph_raw=pre_graph_raw,
            description=f"add edge {a} — {b}",
        )
        logger.info("add edge %s — %s in %s", a, b, svc.root)
        elements, counts = get_elements_and_counts(svc.root, expand_depth or 0)
        return elements, "Connected.", counts, push(undo_stack, cmd)

    @app.callback(
        Output(S.CYTO, "elements", allow_duplicate=True),
        Output(S.STATUS, "children", allow_duplicate=True),
        Output(S.TOOLBAR_COUNTS, "children", allow_duplicate=True),
        Output(S.UNDO_STACK, "data", allow_duplicate=True),
        Output(S.PENDING_EDGE_SELECT, "data", allow_duplicate=True),
        Input(S.BTN_FLIP_EDGE, "n_clicks"),
        State(S.CYTO, "selectedEdgeData"),
        State(S.PENDING_EDGE_SELECT, "data"),
        State(S.MAP_ROOT, "data"),
        State(S.UNDO_STACK, "data"),
        State(S.EXPAND_DEPTH, "data"),
        prevent_initial_call=True,
    )
    def on_flip_edge(
        n_clicks: int,
        selected: list[dict] | None,
        stored_pairs: list[list[str]] | None,
        map_root: str | None,
        undo_stack: list | None,
        expand_depth: int | None,
    ) -> tuple:
        _no = (dash.no_update,) * 5
        svc = make_service(map_root)
        if not n_clicks:
            return _no
        # selectedEdgeData goes to [] after a flip (Cytoscape fires unselect when
        # the old element is replaced). Fall back to the stored post-flip pairs so
        # consecutive flips work without re-clicking.
        if selected:
            to_flip = {(e.get("source"), e.get("target")) for e in selected}
        elif stored_pairs:
            to_flip = {tuple(p) for p in stored_pairs}  # type: ignore[misc]
        else:
            return _no
        if any("/" in (s + t) for s, t in to_flip):
            return dash.no_update, EXPANDED_NODE_MSG, dash.no_update, dash.no_update, dash.no_update
        pre_graph_raw = svc.read_graph_raw()
        _, edges = svc.load_map_state()
        new_edges: list[dict] = []
        flipped_pairs: set[tuple[str, str]] = set()
        for e in edges:
            if (e["source"], e["target"]) in to_flip:
                row: dict = {"source": e["target"], "target": e["source"]}
                if e.get("label"):
                    row["label"] = e["label"]
                new_edges.append(row)
                flipped_pairs.add((e["target"], e["source"]))
            else:
                new_edges.append(e)
        if not flipped_pairs:
            return dash.no_update, "No matching edge to flip.", dash.no_update, dash.no_update, dash.no_update
        svc.save_edges(new_edges)
        cmd = undo.flip_edge(
            map_root=str(svc.root),
            pre_graph_raw=pre_graph_raw,
            description=f"flip {len(flipped_pairs)} edge(s)",
        )
        logger.info("flip %d edge(s) in %s", len(flipped_pairs), svc.root)
        pending = [[s, t] for s, t in flipped_pairs]
        elements, counts = get_elements_and_counts(svc.root, expand_depth or 0, flipped_pairs)
        return elements, "Flipped edge direction.", counts, push(undo_stack, cmd), pending

    @app.callback(
        Output(S.PENDING_EDGE_SELECT, "data", allow_duplicate=True),
        Input(S.CYTO, "selectedEdgeData"),
        prevent_initial_call=True,
    )
    def on_edge_selection_changed(selected: list[dict] | None) -> list | None:
        # Clear the stored pairs once the user explicitly selects a (different) edge,
        # so we don't accidentally use stale pending pairs for an unrelated edge.
        if selected:
            return None
        return dash.no_update

    app.clientside_callback(
        """
        function(pairs) {
            if (!pairs || !pairs.length) return window.dash_clientside.no_update;
            setTimeout(function() {
                var cy = window.kmGetCy();
                if (!cy) return;
                cy.$(':selected').unselect();
                pairs.forEach(function(p) {
                    cy.edges('[source = "' + p[0] + '"][target = "' + p[1] + '"]').select();
                });
            }, 0);
            return window.dash_clientside.no_update;
        }
        """,
        Output(S.PENDING_EDGE_SELECT, "data", allow_duplicate=True),
        Input(S.PENDING_EDGE_SELECT, "data"),
        prevent_initial_call=True,
    )

    @app.callback(
        Output(S.CYTO, "elements", allow_duplicate=True),
        Output(S.STATUS, "children", allow_duplicate=True),
        Output(S.TOOLBAR_COUNTS, "children", allow_duplicate=True),
        Output(S.UNDO_STACK, "data", allow_duplicate=True),
        Input(S.BTN_REMOVE_EDGES, "n_clicks"),
        State(S.CYTO, "selectedEdgeData"),
        State(S.MAP_ROOT, "data"),
        State(S.UNDO_STACK, "data"),
        State(S.EXPAND_DEPTH, "data"),
        prevent_initial_call=True,
    )
    def on_remove_edges(
        n_clicks: int,
        selected: list[dict] | None,
        map_root: str | None,
        undo_stack: list | None,
        expand_depth: int | None,
    ) -> tuple:
        svc = make_service(map_root)
        if not n_clicks or not selected:
            return dash.no_update, dash.no_update, dash.no_update, dash.no_update
        if any("/" in (e.get("source", "") + e.get("target", "")) for e in selected):
            return dash.no_update, EXPANDED_NODE_MSG, dash.no_update, dash.no_update
        pre_graph_raw = svc.read_graph_raw()
        _, edges = svc.load_map_state()
        to_drop = {(e.get("source"), e.get("target")) for e in selected}
        filtered = [
            e for e in edges
            if (e["source"], e["target"]) not in to_drop and (e["target"], e["source"]) not in to_drop
        ]
        svc.save_edges(filtered)
        cmd = undo.remove_edge(
            map_root=str(svc.root),
            pre_graph_raw=pre_graph_raw,
            description=f"remove {len(selected)} edge(s)",
        )
        logger.info("remove %d edge(s) in %s", len(selected), svc.root)
        elements, counts = get_elements_and_counts(svc.root, expand_depth or 0)
        return elements, "Removed selected edge(s).", counts, push(undo_stack, cmd)
