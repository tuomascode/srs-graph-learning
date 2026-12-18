"""Graph navigation, expand/collapse, layout, and filesystem-poll callbacks."""

from __future__ import annotations

from pathlib import Path

import dash
from dash import Input, Output, State

from graph_app import state as S
from graph_app import ui_styles as uis
from graph_app.callbacks._helpers import breadcrumb_children, get_elements, get_elements_and_counts, get_elements_with_positions, map_mtime, resolve_root
from graph_app.layout_spec import layout_by_name


def register(app: dash.Dash, map_dir: Path) -> None:

    @app.callback(
        Output(S.CYTO, "layout"),
        Input(S.LAYOUT_PICKER, "value"),
        Input(S.LAYOUT_TICK, "data"),
        prevent_initial_call=True,
    )
    def apply_layout(name: str | None, tick: int | None) -> dict:
        return {**layout_by_name(name or "cose"), "_t": tick or 0}

    @app.callback(
        Output(S.LAYOUT_TICK, "data"),
        Input(S.BTN_APPLY_LAYOUT, "n_clicks"),
        State(S.LAYOUT_TICK, "data"),
        prevent_initial_call=True,
    )
    def on_apply_layout(n_clicks: int, tick: int | None) -> int:
        return (tick or 0) + 1

    @app.callback(
        Output(S.CYTO, "elements", allow_duplicate=True),
        Output(S.CYTO, "layout", allow_duplicate=True),
        Output(S.EXPAND_DEPTH, "data", allow_duplicate=True),
        Input(S.BTN_EXPAND, "n_clicks"),
        State(S.EXPAND_DEPTH, "data"),
        State(S.MAP_ROOT, "data"),
        State(S.LAYOUT_PICKER, "value"),
        State(S.LAYOUT_TICK, "data"),
        prevent_initial_call=True,
    )
    def on_expand(
        n_clicks: int,
        expand_depth: int | None,
        map_root: str | None,
        layout_name: str | None,
        tick: int | None,
    ) -> tuple:
        if not n_clicks:
            return dash.no_update, dash.no_update, dash.no_update
        new_depth = (expand_depth or 0) + 1
        root = resolve_root(map_root, map_dir)
        new_tick = (tick or 0) + 1
        return get_elements(root, new_depth), {**layout_by_name(layout_name or "cose"), "_t": new_tick}, new_depth

    @app.callback(
        Output(S.CYTO, "elements", allow_duplicate=True),
        Output(S.CYTO, "layout", allow_duplicate=True),
        Output(S.EXPAND_DEPTH, "data", allow_duplicate=True),
        Input(S.BTN_COLLAPSE, "n_clicks"),
        State(S.MAP_ROOT, "data"),
        State(S.LAYOUT_PICKER, "value"),
        State(S.LAYOUT_TICK, "data"),
        prevent_initial_call=True,
    )
    def on_collapse(
        n_clicks: int,
        map_root: str | None,
        layout_name: str | None,
        tick: int | None,
    ) -> tuple:
        if not n_clicks:
            return dash.no_update, dash.no_update, dash.no_update
        root = resolve_root(map_root, map_dir)
        new_tick = (tick or 0) + 1
        return get_elements(root, 0), {**layout_by_name(layout_name or "cose"), "_t": new_tick}, 0

    @app.callback(
        Output(S.EXPAND_DEPTH_LABEL, "children"),
        Input(S.EXPAND_DEPTH, "data"),
    )
    def update_expand_label(expand_depth: int | None) -> str:
        d = expand_depth or 0
        return f"depth {d}" if d > 0 else ""

    @app.callback(
        Output(S.CYTO, "elements", allow_duplicate=True),
        Output(S.TOOLBAR_COUNTS, "children", allow_duplicate=True),
        Output(S.LAST_FS_MTIME, "data"),
        Input(S.FS_POLL, "n_intervals"),
        State(S.MAP_ROOT, "data"),
        State(S.EXPAND_DEPTH, "data"),
        State(S.LAST_FS_MTIME, "data"),
        prevent_initial_call=True,
    )
    def on_fs_poll(
        n_intervals: int,
        map_root: str | None,
        expand_depth: int | None,
        last_mtime: float | None,
    ) -> tuple:
        if not map_root:
            return dash.no_update, dash.no_update, dash.no_update
        root = Path(map_root)
        current = map_mtime(root)
        if last_mtime is not None and current <= last_mtime:
            return dash.no_update, dash.no_update, dash.no_update
        elements, counts = get_elements_and_counts(root, expand_depth or 0)
        return elements, counts, current

    @app.callback(
        Output(S.CYTO, "elements", allow_duplicate=True),
        Output(S.CYTO, "layout", allow_duplicate=True),
        Output(S.TOOLBAR_COUNTS, "children", allow_duplicate=True),
        Output(S.EXPAND_DEPTH, "data", allow_duplicate=True),
        Input(S.MAP_ROOT, "data"),
        prevent_initial_call=True,
    )
    def on_map_root_change(map_root: str | None) -> tuple:
        if not map_root:
            return dash.no_update, dash.no_update, dash.no_update, dash.no_update
        root = Path(map_root)
        elements, has_positions, counts = get_elements_with_positions(root)
        layout_dict = layout_by_name("preset" if has_positions else "cose")
        return elements, layout_dict, counts, 0

    @app.callback(
        Output(S.BREADCRUMB, "children"),
        Output(S.BTN_BACK, "style"),
        Input(S.NAV_STACK, "data"),
    )
    def update_breadcrumb(nav_stack: list[str] | None) -> tuple:
        stack = nav_stack or [str(map_dir)]
        return breadcrumb_children(stack), (uis.BACK_BTN_HIDDEN if len(stack) <= 1 else uis.BACK_BTN_VISIBLE)

    @app.callback(
        Output(S.MAP_ROOT, "data", allow_duplicate=True),
        Output(S.NAV_STACK, "data", allow_duplicate=True),
        Input(S.BTN_BACK, "n_clicks"),
        State(S.NAV_STACK, "data"),
        prevent_initial_call=True,
    )
    def on_navigate_back(n_clicks: int, nav_stack: list[str] | None) -> tuple:
        if not n_clicks or not nav_stack or len(nav_stack) <= 1:
            return dash.no_update, dash.no_update
        new_stack = nav_stack[:-1]
        return new_stack[-1], new_stack
