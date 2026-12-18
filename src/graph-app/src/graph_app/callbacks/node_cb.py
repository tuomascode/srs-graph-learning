"""Add, delete, rename node; sub-map open/create; selection-driven UI updates."""

from __future__ import annotations

import logging
from pathlib import Path

import dash
from dash import Input, Output, State

from graph_app import state as S
from graph_app.data import undo
from graph_app import ui_styles as uis
from graph_app.callbacks._helpers import (
    get_elements,
    get_elements_and_counts,
    make_service,
    push,
    single_selected_id,
    single_top_level,
    toolbar_counts_label,
)
from graph_app.data.slugs import slugify, valid_slug
from graph_app.data.snapshot import snapshot_node_tree

logger = logging.getLogger(__name__)

_DIALOG_HIDDEN = {"display": "none"}
_DIALOG_VISIBLE = {"display": "flex", "position": "fixed", "top": 0, "left": 0, "right": 0, "bottom": 0, "zIndex": 300, "alignItems": "center", "justifyContent": "center", "background": "rgba(0,0,0,0.6)"}
_TYPE_BTN_ACTIVE_CONTENT = {**uis.filter_btn_style("#94e2d5"), "flex": "1"}
_TYPE_BTN_ACTIVE_EXERCISE = {**uis.filter_btn_style("#cba6f7"), "flex": "1"}
_TYPE_BTN_INACTIVE = {**uis.filter_btn_style("#a6adc8"), "flex": "1", "opacity": "0.5"}


def register(app: dash.Dash, map_dir: Path) -> None:

    @app.callback(
        Output(S.NODE_TYPE_DROPDOWN, "value"),
        Input(S.CYTO, "selectedNodeData"),
        State(S.MAP_ROOT, "data"),
    )
    def on_node_selected_set_type(selected: list[dict] | None, map_root: str | None) -> str:
        nid = single_selected_id(selected)
        if not nid or "/" in nid or not map_root:
            return "content"
        return make_service(map_root).read_node_type(nid)

    @app.callback(
        Output(S.STATUS, "children", allow_duplicate=True),
        Input(S.NODE_TYPE_DROPDOWN, "value"),
        State(S.CYTO, "selectedNodeData"),
        State(S.MAP_ROOT, "data"),
        prevent_initial_call=True,
    )
    def on_node_type_change(
        node_type: str | None,
        selected: list[dict] | None,
        map_root: str | None,
    ) -> str:
        nid = single_selected_id(selected)
        if not nid or "/" in nid or not map_root or not node_type:
            return dash.no_update
        make_service(map_root).save_node_type(nid, node_type)
        logger.info("set node type %s=%s", nid, node_type)
        return f"Node type set to «{node_type}» for «{nid}»."

    @app.callback(
        Output(S.BTN_OPEN_SUBMAP, "style"),
        Output(S.BTN_CREATE_SUBMAP, "style"),
        Output(S.BTN_MARK_COMPLETE, "style"),
        Output(S.BTN_MARK_COMPLETE, "children"),
        Output(S.BTN_GROUP_SUBMAP, "style"),
        Input(S.CYTO, "selectedNodeData"),
        State(S.MAP_ROOT, "data"),
    )
    def update_node_action_btns(selected: list[dict] | None, map_root: str | None) -> tuple:
        _none = (uis.SUBMAP_BTN_HIDDEN, uis.CREATE_SUBMAP_BTN_HIDDEN, uis.MARK_COMPLETE_BTN_HIDDEN, "Add to review", uis.GROUP_SUBMAP_BTN_HIDDEN)
        if not selected or not map_root:
            return _none
        if len(selected) > 1:
            all_top_level = all("/" not in (n.get("id") or "") for n in selected)
            if all_top_level:
                return uis.SUBMAP_BTN_HIDDEN, uis.CREATE_SUBMAP_BTN_HIDDEN, uis.MARK_COMPLETE_BTN_HIDDEN, "Add to review", uis.GROUP_SUBMAP_BTN_VISIBLE
            return _none
        nid = selected[0].get("id")
        if not nid:
            return _none
        svc = make_service(map_root)
        if svc.node_has_submap(nid):
            complete = svc.read_learning_complete(nid)
            mark_style = uis.MARK_COMPLETE_BTN_ACTIVE if complete else uis.MARK_COMPLETE_BTN_INACTIVE
            mark_label = "✓ In review" if complete else "Add to review"
            return uis.SUBMAP_BTN_VISIBLE, uis.CREATE_SUBMAP_BTN_HIDDEN, mark_style, mark_label, uis.GROUP_SUBMAP_BTN_HIDDEN
        if (svc.root / nid).is_dir():
            return uis.SUBMAP_BTN_HIDDEN, uis.CREATE_SUBMAP_BTN_VISIBLE, uis.MARK_COMPLETE_BTN_HIDDEN, "Add to review", uis.GROUP_SUBMAP_BTN_HIDDEN
        return _none

    @app.callback(
        Output(S.RENAME_LABEL, "value"),
        Input(S.CYTO, "selectedNodeData"),
    )
    def sync_rename_field(selected: list[dict] | None) -> str:
        return single_selected_id(selected) or ""

    @app.callback(
        Output(S.CYTO, "elements", allow_duplicate=True),
        Output(S.STATUS, "children", allow_duplicate=True),
        Output(S.TOOLBAR_COUNTS, "children", allow_duplicate=True),
        Output(S.UNDO_STACK, "data", allow_duplicate=True),
        Input(S.BTN_RENAME_NODE, "n_clicks"),
        Input(S.RENAME_LABEL, "n_submit"),
        State(S.RENAME_LABEL, "value"),
        State(S.CYTO, "selectedNodeData"),
        State(S.MAP_ROOT, "data"),
        State(S.UNDO_STACK, "data"),
        State(S.EXPAND_DEPTH, "data"),
        prevent_initial_call=True,
    )
    def on_rename_node(
        n_clicks: int,
        n_submit: int,
        new_label: str | None,
        selected: list[dict] | None,
        map_root: str | None,
        undo_stack: list | None,
        expand_depth: int | None,
    ) -> tuple:
        svc = make_service(map_root)
        nid, error = single_top_level(selected, "Select exactly one node to rename.")
        if error:
            return dash.no_update, error, dash.no_update, dash.no_update
        label = (new_label or "").strip()
        if not label:
            return dash.no_update, "Enter a new slug.", dash.no_update, dash.no_update
        new_slug = slugify(label)
        if not valid_slug(new_slug):
            return dash.no_update, "Invalid name — use lowercase letters, numbers, hyphens.", dash.no_update, dash.no_update
        pre_graph_raw = svc.read_graph_raw()
        if not svc.rename_node_dir(nid, new_slug):
            return dash.no_update, f"Could not rename — «{new_slug}» may already exist.", dash.no_update, dash.no_update
        cmd = undo.rename(
            map_root=str(svc.root),
            old_id=nid,
            new_id=new_slug,
            pre_graph_raw=pre_graph_raw,
            description=f"rename «{nid}» → «{new_slug}»",
        )
        logger.info("rename node %s → %s in %s", nid, new_slug, svc.root)
        elements, counts = get_elements_and_counts(svc.root, expand_depth or 0)
        return elements, f"Renamed to «{new_slug}».", counts, push(undo_stack, cmd)

    @app.callback(
        Output(S.NODE_TYPE_DIALOG, "style"),
        Output(S.NODE_TYPE_DIALOG_STATE, "data"),
        Output(S.NEW_NODE_NAME, "value", allow_duplicate=True),
        Output(S.BTN_NODE_TYPE_CONTENT, "style"),
        Output(S.BTN_NODE_TYPE_EXERCISE, "style"),
        Input(S.BTN_NEW_NODE_OPEN, "n_clicks"),
        prevent_initial_call=True,
    )
    def on_open_node_type_dialog(n_clicks: int) -> tuple:
        if not n_clicks:
            return dash.no_update, dash.no_update, dash.no_update, dash.no_update, dash.no_update
        return _DIALOG_VISIBLE, "content", "", _TYPE_BTN_ACTIVE_CONTENT, _TYPE_BTN_INACTIVE

    @app.callback(
        Output(S.NODE_TYPE_DIALOG_STATE, "data", allow_duplicate=True),
        Output(S.BTN_NODE_TYPE_CONTENT, "style", allow_duplicate=True),
        Output(S.BTN_NODE_TYPE_EXERCISE, "style", allow_duplicate=True),
        Input(S.BTN_NODE_TYPE_CONTENT, "n_clicks"),
        Input(S.BTN_NODE_TYPE_EXERCISE, "n_clicks"),
        prevent_initial_call=True,
    )
    def on_pick_node_type(content_clicks: int, exercise_clicks: int) -> tuple:
        trigger = dash.callback_context.triggered[0]["prop_id"].split(".")[0]
        if trigger == S.BTN_NODE_TYPE_EXERCISE:
            return "exercise", _TYPE_BTN_INACTIVE, _TYPE_BTN_ACTIVE_EXERCISE
        return "content", _TYPE_BTN_ACTIVE_CONTENT, _TYPE_BTN_INACTIVE

    @app.callback(
        Output(S.NODE_TYPE_DIALOG, "style", allow_duplicate=True),
        Input(S.BTN_NEW_NODE_DIALOG_CANCEL, "n_clicks"),
        prevent_initial_call=True,
    )
    def on_cancel_node_type_dialog(n_clicks: int) -> dict:
        if not n_clicks:
            return dash.no_update
        return _DIALOG_HIDDEN

    @app.callback(
        Output(S.CYTO, "elements", allow_duplicate=True),
        Output(S.STATUS, "children", allow_duplicate=True),
        Output(S.TOOLBAR_COUNTS, "children", allow_duplicate=True),
        Output(S.NEW_NODE_NAME, "value"),
        Output(S.UNDO_STACK, "data", allow_duplicate=True),
        Output(S.NODE_TYPE_DIALOG, "style", allow_duplicate=True),
        Output(S.PENDING_EXERCISE_NODE, "data", allow_duplicate=True),
        Input(S.BTN_ADD_NODE, "n_clicks"),
        Input(S.NEW_NODE_NAME, "n_submit"),
        State(S.NEW_NODE_NAME, "value"),
        State(S.MAP_ROOT, "data"),
        State(S.UNDO_STACK, "data"),
        State(S.EXPAND_DEPTH, "data"),
        State(S.NODE_TYPE_DIALOG_STATE, "data"),
        prevent_initial_call=True,
    )
    def on_add_node(
        n_clicks: int,
        n_submit: int,
        name: str | None,
        map_root: str | None,
        undo_stack: list | None,
        expand_depth: int | None,
        node_type: str | None,
    ) -> tuple:
        no = (dash.no_update,) * 7
        svc = make_service(map_root)
        if not n_clicks and not n_submit:
            return no
        label = (name or "").strip()
        if not label:
            return dash.no_update, "Enter a name for the new node.", dash.no_update, "", dash.no_update, dash.no_update, dash.no_update
        pre_graph_raw = svc.read_graph_raw()
        try:
            nid = svc.add_concept(label)
        except ValueError:
            return dash.no_update, "Enter a name for the new node.", dash.no_update, "", dash.no_update, dash.no_update, dash.no_update
        node_type = node_type or "content"
        if node_type == "exercise":
            svc.save_node_type(nid, "exercise")
        cmd = undo.add_node(
            map_root=str(svc.root),
            node_id=nid,
            pre_graph_raw=pre_graph_raw,
            description=f"add node «{nid}»",
        )
        logger.info("add node %s (type=%s) in %s", nid, node_type, svc.root)
        elements, counts = get_elements_and_counts(svc.root, expand_depth or 0)
        pending_exercise = nid if node_type == "exercise" else dash.no_update
        return elements, f"Added «{label}».", counts, "", push(undo_stack, cmd), _DIALOG_HIDDEN, pending_exercise

    @app.callback(
        Output(S.CYTO, "elements", allow_duplicate=True),
        Output(S.STATUS, "children", allow_duplicate=True),
        Output(S.TOOLBAR_COUNTS, "children", allow_duplicate=True),
        Output(S.UNDO_STACK, "data", allow_duplicate=True),
        Input(S.BTN_DELETE_NODE, "n_clicks"),
        State(S.CYTO, "selectedNodeData"),
        State(S.MAP_ROOT, "data"),
        State(S.UNDO_STACK, "data"),
        State(S.EXPAND_DEPTH, "data"),
        prevent_initial_call=True,
    )
    def on_delete_node(
        n_clicks: int,
        selected: list[dict] | None,
        map_root: str | None,
        undo_stack: list | None,
        expand_depth: int | None,
    ) -> tuple:
        svc = make_service(map_root)
        if not n_clicks:
            return dash.no_update, dash.no_update, dash.no_update, dash.no_update
        nid, error = single_top_level(selected, "Select exactly one node to delete.")
        if error:
            return dash.no_update, error, dash.no_update, dash.no_update
        pre_graph_raw = svc.read_graph_raw()
        tree_snap = svc.snapshot_node_tree(nid)
        if not svc.delete_concept_by_id(nid):
            return dash.no_update, "Node not found on disk.", dash.no_update, dash.no_update
        cmd = undo.delete_node(
            map_root=str(svc.root),
            node_id=nid,
            snapshot=tree_snap,
            pre_graph_raw=pre_graph_raw,
            description=f"delete node «{nid}»",
        )
        logger.info("delete node %s in %s", nid, svc.root)
        elements, counts = get_elements_and_counts(svc.root, expand_depth or 0)
        return elements, "Node removed.", counts, push(undo_stack, cmd)

    @app.callback(
        Output(S.BTN_OPEN_SUBMAP, "style", allow_duplicate=True),
        Output(S.BTN_CREATE_SUBMAP, "style", allow_duplicate=True),
        Output(S.STATUS, "children", allow_duplicate=True),
        Output(S.UNDO_STACK, "data", allow_duplicate=True),
        Input(S.BTN_CREATE_SUBMAP, "n_clicks"),
        State(S.CYTO, "selectedNodeData"),
        State(S.MAP_ROOT, "data"),
        State(S.UNDO_STACK, "data"),
        prevent_initial_call=True,
    )
    def on_create_submap(
        n_clicks: int,
        selected: list[dict] | None,
        map_root: str | None,
        undo_stack: list | None,
    ) -> tuple:
        if not n_clicks or not selected or len(selected) != 1:
            return dash.no_update, dash.no_update, dash.no_update, dash.no_update
        nid = selected[0].get("id")
        svc = make_service(map_root)
        if not nid or not svc.create_submap(nid):
            return dash.no_update, dash.no_update, "Could not create sub-map.", dash.no_update
        cmd = undo.create_submap(
            map_root=str(svc.root),
            node_id=nid,
            description=f"create sub-map for «{nid}»",
        )
        logger.info("create submap for %s in %s", nid, svc.root)
        return (
            uis.SUBMAP_BTN_VISIBLE,
            uis.CREATE_SUBMAP_BTN_HIDDEN,
            f"Sub-map created for «{nid}». Click Open sub-map ▶ to navigate in.",
            push(undo_stack, cmd),
        )

    @app.callback(
        Output(S.MAP_ROOT, "data", allow_duplicate=True),
        Output(S.NAV_STACK, "data", allow_duplicate=True),
        Output(S.STATUS, "children", allow_duplicate=True),
        Input(S.BTN_OPEN_SUBMAP, "n_clicks"),
        State(S.CYTO, "selectedNodeData"),
        State(S.MAP_ROOT, "data"),
        State(S.NAV_STACK, "data"),
        prevent_initial_call=True,
    )
    def on_open_submap(
        n_clicks: int,
        selected: list[dict] | None,
        map_root: str | None,
        nav_stack: list[str] | None,
    ) -> tuple:
        if not n_clicks:
            return dash.no_update, dash.no_update, dash.no_update
        if not selected or len(selected) != 1:
            return dash.no_update, dash.no_update, "Select exactly one node to open its sub-map."
        nid = selected[0].get("id")
        svc = make_service(map_root)
        if not nid or not svc.node_has_submap(nid):
            return dash.no_update, dash.no_update, "Node has no sub-map."
        new_root = str(svc.root / nid)
        new_stack = (nav_stack or [str(svc.root)]) + [new_root]
        logger.info("open submap %s", new_root)
        return new_root, new_stack, ""

    @app.callback(
        Output(S.SUBMAP_DIALOG, "style"),
        Output(S.SUBMAP_DIALOG_TITLE, "children"),
        Output(S.SUBMAP_DIALOG_INPUT, "value"),
        Output(S.SUBMAP_DIALOG_STATUS, "children"),
        Output(S.SUBMAP_DIALOG_STATE, "data"),
        Input(S.BTN_GROUP_SUBMAP, "n_clicks"),
        State(S.CYTO, "selectedNodeData"),
        State(S.MAP_ROOT, "data"),
        prevent_initial_call=True,
    )
    def on_open_group_submap_dialog(
        n_clicks: int,
        selected: list[dict] | None,
        map_root: str | None,
    ) -> tuple:
        if not n_clicks or not selected or len(selected) < 2:
            return dash.no_update, dash.no_update, dash.no_update, dash.no_update, dash.no_update
        node_ids = [n["id"] for n in selected if n.get("id") and "/" not in n["id"]]
        if len(node_ids) < 2:
            return dash.no_update, dash.no_update, dash.no_update, dash.no_update, dash.no_update
        base = f"{node_ids[0]}-submap"
        suggested = base
        if map_root:
            root = Path(map_root)
            if (root / suggested).exists():
                i = 1
                while (root / f"{base}-{i}").exists():
                    i += 1
                suggested = f"{base}-{i}"
        title = f"Create sub-map from {len(node_ids)} selected nodes"
        return _DIALOG_VISIBLE, title, suggested, "", {"node_ids": node_ids}

    @app.callback(
        Output(S.SUBMAP_DIALOG_STATUS, "children", allow_duplicate=True),
        Output(S.CYTO, "elements", allow_duplicate=True),
        Output(S.TOOLBAR_COUNTS, "children", allow_duplicate=True),
        Output(S.STATUS, "children", allow_duplicate=True),
        Output(S.UNDO_STACK, "data", allow_duplicate=True),
        Output(S.SUBMAP_DIALOG, "style", allow_duplicate=True),
        Input(S.BTN_SUBMAP_DIALOG_CONFIRM, "n_clicks"),
        Input(S.SUBMAP_DIALOG_INPUT, "n_submit"),
        State(S.SUBMAP_DIALOG_INPUT, "value"),
        State(S.SUBMAP_DIALOG_STATE, "data"),
        State(S.MAP_ROOT, "data"),
        State(S.UNDO_STACK, "data"),
        State(S.EXPAND_DEPTH, "data"),
        prevent_initial_call=True,
    )
    def on_group_submap_confirm(
        n_clicks: int,
        n_submit: int,
        name: str | None,
        dialog_state: dict | None,
        map_root: str | None,
        undo_stack: list | None,
        expand_depth: int | None,
    ) -> tuple:
        _no = (dash.no_update,) * 6
        if not n_clicks and not n_submit:
            return _no
        node_ids = (dialog_state or {}).get("node_ids", [])
        if not node_ids or not map_root:
            return ("No nodes selected.",) + (dash.no_update,) * 5
        slug = slugify((name or "").strip())
        if not slug:
            return ("Enter a container node name.",) + (dash.no_update,) * 5
        svc = make_service(map_root)
        pre_graph_raw = svc.read_graph_raw()
        tree_snapshots = {nid: snapshot_node_tree(svc.root, nid) for nid in node_ids}
        ok, error = svc.create_submap_from_nodes(slug, node_ids)
        if not ok:
            return (error,) + (dash.no_update,) * 5
        cmd = undo.group_submap(
            map_root=str(svc.root),
            container_id=slug,
            moved_ids=node_ids,
            tree_snapshots=tree_snapshots,
            pre_graph_raw=pre_graph_raw,
            description=f"group {len(node_ids)} nodes into «{slug}»",
        )
        logger.info("group submap %s from %s in %s", slug, node_ids, svc.root)
        elements, counts = get_elements_and_counts(svc.root, expand_depth or 0)
        return "", elements, counts, f"Created sub-map «{slug}» from {len(node_ids)} nodes.", push(undo_stack, cmd), _DIALOG_HIDDEN

    @app.callback(
        Output(S.SUBMAP_DIALOG, "style", allow_duplicate=True),
        Input(S.BTN_SUBMAP_DIALOG_CANCEL, "n_clicks"),
        prevent_initial_call=True,
    )
    def on_group_submap_cancel(n_clicks: int) -> dict:
        if not n_clicks:
            return dash.no_update
        return _DIALOG_HIDDEN

    @app.callback(
        Output(S.BTN_MARK_COMPLETE, "style", allow_duplicate=True),
        Output(S.BTN_MARK_COMPLETE, "children", allow_duplicate=True),
        Output(S.STATUS, "children", allow_duplicate=True),
        Input(S.BTN_MARK_COMPLETE, "n_clicks"),
        State(S.CYTO, "selectedNodeData"),
        State(S.MAP_ROOT, "data"),
        prevent_initial_call=True,
    )
    def on_mark_complete(
        n_clicks: int,
        selected: list[dict] | None,
        map_root: str | None,
    ) -> tuple:
        if not n_clicks or not selected or len(selected) != 1 or not map_root:
            return dash.no_update, dash.no_update, dash.no_update
        nid = selected[0].get("id")
        if not nid or "/" in nid:
            return dash.no_update, dash.no_update, "Select a top-level node with a sub-map."
        svc = make_service(map_root)
        if not svc.node_has_submap(nid):
            return dash.no_update, dash.no_update, "Node has no sub-map."
        new_value = not svc.read_learning_complete(nid)
        svc.set_learning_complete(nid, new_value)
        style = uis.MARK_COMPLETE_BTN_ACTIVE if new_value else uis.MARK_COMPLETE_BTN_INACTIVE
        label = "✓ In review" if new_value else "Add to review"
        status = f"«{nid}» {'added to' if new_value else 'removed from'} flash-card review."
        logger.info("set learningComplete %s=%s in %s", nid, new_value, svc.root)
        return style, label, status
