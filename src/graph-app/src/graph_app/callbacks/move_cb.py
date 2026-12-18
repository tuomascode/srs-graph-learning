"""Move-up and move-into-submap callbacks."""

from __future__ import annotations

import logging
from pathlib import Path

import dash
from dash import Input, Output, State

from graph_app import state as S
from graph_app.data import undo
from graph_app import ui_styles as uis
from graph_app.callbacks._helpers import EXPANDED_NODE_MSG, get_elements_and_counts, make_service, push
from graph_app.data.service import MapService

logger = logging.getLogger(__name__)


def register(app: dash.Dash, map_dir: Path) -> None:

    @app.callback(
        Output(S.MOVE_NODES_SECTION, "style"),
        Output(S.BTN_MOVE_UP, "style"),
        Output(S.MOVE_INTO_TARGET, "options"),
        Input(S.CYTO, "selectedNodeData"),
        Input(S.NAV_STACK, "data"),
        State(S.MAP_ROOT, "data"),
    )
    def update_move_section(
        selected: list[dict] | None,
        nav_stack: list[str] | None,
        map_root: str | None,
    ) -> tuple:
        if not selected or not map_root:
            return uis.MOVE_SECTION_HIDDEN, uis.MOVE_UP_BTN_HIDDEN, []
        selected_ids = {n["id"] for n in selected}
        svc = make_service(map_root)
        all_nodes, _ = svc.load_map_state()
        options = [
            {"label": n["label"], "value": n["id"]}
            for n in all_nodes
            if n["id"] not in selected_ids
        ]
        can_go_up = nav_stack is not None and len(nav_stack) > 1
        up_style = uis.MOVE_UP_BTN_VISIBLE if can_go_up else uis.MOVE_UP_BTN_HIDDEN
        return uis.MOVE_SECTION_VISIBLE, up_style, options

    @app.callback(
        Output(S.CYTO, "elements", allow_duplicate=True),
        Output(S.TOOLBAR_COUNTS, "children", allow_duplicate=True),
        Output(S.STATUS, "children", allow_duplicate=True),
        Output(S.UNDO_STACK, "data", allow_duplicate=True),
        Input(S.BTN_MOVE_UP, "n_clicks"),
        State(S.CYTO, "selectedNodeData"),
        State(S.MAP_ROOT, "data"),
        State(S.NAV_STACK, "data"),
        State(S.UNDO_STACK, "data"),
        State(S.EXPAND_DEPTH, "data"),
        prevent_initial_call=True,
    )
    def on_move_up(
        n_clicks: int,
        selected: list[dict] | None,
        map_root: str | None,
        nav_stack: list[str] | None,
        undo_stack: list | None,
        expand_depth: int | None,
    ) -> tuple:
        if not n_clicks:
            return dash.no_update, dash.no_update, dash.no_update, dash.no_update
        if not selected or not map_root or not nav_stack or len(nav_stack) < 2:
            return dash.no_update, dash.no_update, "Cannot move up — already at root.", dash.no_update
        if any("/" in n["id"] for n in selected):
            return dash.no_update, dash.no_update, EXPANDED_NODE_MSG, dash.no_update
        svc = make_service(map_root)
        parent_dir = Path(nav_stack[-2])
        parent_svc = MapService(parent_dir)
        node_ids = [n["id"] for n in selected]
        src_pre_raw = svc.read_graph_raw()
        parent_pre_raw = parent_svc.read_graph_raw()
        tree_snapshots = {nid: svc.snapshot_node_tree(nid) for nid in node_ids}
        if not svc.move_nodes_up(node_ids, parent_dir):
            return dash.no_update, dash.no_update, "Move failed — check for slug conflicts.", dash.no_update
        cmd = undo.move_up(
            map_root=str(svc.root),
            parent_root=str(parent_dir),
            moved_ids=node_ids,
            src_pre_raw=src_pre_raw,
            parent_pre_raw=parent_pre_raw,
            tree_snapshots=tree_snapshots,
            description=f"move {len(node_ids)} node(s) up to parent",
        )
        logger.info("move up %s → %s", node_ids, parent_dir)
        elements, counts = get_elements_and_counts(svc.root, expand_depth or 0)
        return elements, counts, f"Moved {len(node_ids)} node(s) up to parent map.", push(undo_stack, cmd)

    @app.callback(
        Output(S.CYTO, "elements", allow_duplicate=True),
        Output(S.TOOLBAR_COUNTS, "children", allow_duplicate=True),
        Output(S.STATUS, "children", allow_duplicate=True),
        Output(S.MOVE_INTO_TARGET, "value"),
        Output(S.UNDO_STACK, "data", allow_duplicate=True),
        Input(S.BTN_MOVE_INTO, "n_clicks"),
        State(S.CYTO, "selectedNodeData"),
        State(S.MOVE_INTO_TARGET, "value"),
        State(S.MAP_ROOT, "data"),
        State(S.UNDO_STACK, "data"),
        State(S.EXPAND_DEPTH, "data"),
        prevent_initial_call=True,
    )
    def on_move_into(
        n_clicks: int,
        selected: list[dict] | None,
        target_id: str | None,
        map_root: str | None,
        undo_stack: list | None,
        expand_depth: int | None,
    ) -> tuple:
        if not n_clicks:
            return dash.no_update, dash.no_update, dash.no_update, dash.no_update, dash.no_update
        if not selected or not target_id or not map_root:
            return dash.no_update, dash.no_update, "Select nodes and a target node.", dash.no_update, dash.no_update
        if any("/" in n["id"] for n in selected) or "/" in target_id:
            return dash.no_update, dash.no_update, EXPANDED_NODE_MSG, dash.no_update, dash.no_update
        svc = make_service(map_root)
        node_ids = [n["id"] for n in selected]
        src_pre_raw = svc.read_graph_raw()
        target_svc = MapService(svc.root / target_id)
        target_pre_raw = target_svc.read_graph_raw()
        tree_snapshots = {nid: svc.snapshot_node_tree(nid) for nid in node_ids}
        if not svc.move_nodes_into_submap(node_ids, target_id):
            return dash.no_update, dash.no_update, "Move failed — check for slug conflicts.", dash.no_update, dash.no_update
        cmd = undo.move_into(
            map_root=str(svc.root),
            target_node_id=target_id,
            moved_ids=node_ids,
            src_pre_raw=src_pre_raw,
            target_pre_raw=target_pre_raw,
            tree_snapshots=tree_snapshots,
            description=f"move {len(node_ids)} node(s) into «{target_id}»",
        )
        logger.info("move into %s → %s in %s", node_ids, target_id, svc.root)
        elements, counts = get_elements_and_counts(svc.root, expand_depth or 0)
        return elements, counts, f"Moved {len(node_ids)} node(s) into «{target_id}».", None, push(undo_stack, cmd)
