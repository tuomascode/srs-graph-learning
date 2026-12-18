"""Undo stack management — dim button and apply inverse operations."""

from __future__ import annotations

import logging
from pathlib import Path

import dash
from dash import Input, Output, State

from graph_app import state as S
from graph_app import ui_styles as uis
from graph_app.callbacks._helpers import get_elements_and_counts
from graph_app.data import undo

logger = logging.getLogger(__name__)


def register(app: dash.Dash, map_dir: Path) -> None:

    _btn_base = {
        **uis.filter_btn_style("#a6adc8"),
        "fontSize": "10px",
        "padding": "3px 10px",
    }

    @app.callback(
        Output(S.BTN_UNDO, "style"),
        Input(S.UNDO_STACK, "data"),
    )
    def update_undo_btn(undo_stack: list | None) -> dict:
        if not undo_stack:
            return {**_btn_base, "opacity": "0.35"}
        return _btn_base

    @app.callback(
        Output(S.CYTO, "elements", allow_duplicate=True),
        Output(S.TOOLBAR_COUNTS, "children", allow_duplicate=True),
        Output(S.STATUS, "children", allow_duplicate=True),
        Output(S.UNDO_STACK, "data", allow_duplicate=True),
        Input(S.BTN_UNDO, "n_clicks"),
        State(S.UNDO_STACK, "data"),
        State(S.EXPAND_DEPTH, "data"),
        prevent_initial_call=True,
    )
    def on_undo(n_clicks: int, undo_stack: list | None, expand_depth: int | None) -> tuple:
        if not n_clicks or not undo_stack:
            return dash.no_update, dash.no_update, "Nothing to undo.", undo_stack or []
        cmd = undo_stack[-1]
        new_stack = undo_stack[:-1]
        undo.apply_inverse(cmd)
        logger.info("undo: %s", cmd["description"])
        root = Path(cmd["map_root"])
        elements, counts = get_elements_and_counts(root, expand_depth or 0)
        return elements, counts, f"Undid: {cmd['description']}", new_stack
