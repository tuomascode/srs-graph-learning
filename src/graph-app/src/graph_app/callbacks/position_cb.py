"""Node position save / load callbacks."""

from __future__ import annotations

import logging
from pathlib import Path

import dash
from dash import Input, Output, State

from graph_app import state as S
from graph_app.callbacks._helpers import make_service

logger = logging.getLogger(__name__)

_SAVE_JS = """function(n_clicks) {
    if (!n_clicks) return window.dash_clientside.no_update;
    var cy = window.kmGetCy();
    if (!cy) return window.dash_clientside.no_update;
    var positions = {};
    cy.nodes().forEach(function(node) {
        var id = node.id();
        if (id.indexOf("/") === -1) {
            var pos = node.position();
            positions[id] = {x: pos.x, y: pos.y};
        }
    });
    return positions;
}"""

_LOAD_JS = """function(positions) {
    if (!positions || !Object.keys(positions).length) return window.dash_clientside.no_update;
    var cy = window.kmGetCy();
    if (!cy) return window.dash_clientside.no_update;
    cy.nodes().forEach(function(node) {
        var pos = positions[node.id()];
        if (pos) node.position({x: pos.x, y: pos.y});
    });
    cy.fit(undefined, 40);
    return window.dash_clientside.no_update;
}"""


def register(app: dash.Dash, map_dir: Path) -> None:

    # Ctrl+W  ── read cy positions → NODE_POSITIONS store
    app.clientside_callback(
        _SAVE_JS,
        Output(S.NODE_POSITIONS, "data"),
        Input(S.BTN_SAVE_POSITIONS, "n_clicks"),
        prevent_initial_call=True,
    )

    # NODE_POSITIONS store → write to graph.json
    @app.callback(
        Output(S.STATUS, "children", allow_duplicate=True),
        Input(S.NODE_POSITIONS, "data"),
        State(S.MAP_ROOT, "data"),
        prevent_initial_call=True,
    )
    def on_save_positions(
        positions: dict | None,
        map_root: str | None,
    ) -> str:
        if not positions:
            return dash.no_update
        svc = make_service(map_root)
        svc.save_node_positions(positions)
        logger.info("saved positions for %d nodes in %s", len(positions), svc.root)
        return f"Positions saved ({len(positions)} nodes)."

    # Shift+W  ── read graph.json positions → SAVED_POSITIONS_STORE
    @app.callback(
        Output(S.SAVED_POSITIONS_STORE, "data"),
        Output(S.STATUS, "children", allow_duplicate=True),
        Input(S.BTN_LOAD_POSITIONS, "n_clicks"),
        State(S.MAP_ROOT, "data"),
        prevent_initial_call=True,
    )
    def on_load_positions(
        n_clicks: int | None,
        map_root: str | None,
    ) -> tuple:
        if not n_clicks:
            return dash.no_update, dash.no_update
        svc = make_service(map_root)
        positions = svc.read_node_positions()
        if not positions:
            return dash.no_update, "No saved positions found."
        logger.info("loaded positions for %d nodes in %s", len(positions), svc.root)
        return positions, f"Positions loaded ({len(positions)} nodes)."

    # SAVED_POSITIONS_STORE → apply imperatively to cy nodes
    app.clientside_callback(
        _LOAD_JS,
        Output(S.SAVED_POSITIONS_STORE, "data", allow_duplicate=True),
        Input(S.SAVED_POSITIONS_STORE, "data"),
        prevent_initial_call=True,
    )
