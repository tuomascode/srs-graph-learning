"""Full-page exercise editor callbacks.

Exercise nodes are ordinary nodes (nodeType "exercise") with task/answer
content in their own index.md; this editor is a focused full-screen view
onto that same content, restricted to nodes of that type.
"""

from __future__ import annotations

import base64
import logging
from pathlib import Path

import dash
from dash import Input, Output, State, html

logger = logging.getLogger(__name__)

from graph_app import state as S
from graph_app.data import undo
from graph_app import ui_styles as uis
from graph_app.callbacks._helpers import get_elements_and_counts, make_service, notebook_children, push
from graph_app.data.images import list_node_exercise_images


def _ex_images_ui(svc, node_id: str, top_map_dir: Path) -> tuple:
    """Return (dd_options, dd_value, type_value, img_children) for the image panel."""
    images = list_node_exercise_images(svc.root / node_id)
    if not images:
        return [], None, "task", []
    # Compute URL prefix relative to the startup map dir so submap nodes resolve correctly.
    try:
        url_prefix = str((svc.root / node_id).relative_to(top_map_dir)).replace("\\", "/")
    except ValueError:
        url_prefix = node_id
    opts = [{"label": d["filename"], "value": d["filename"]} for d in images]
    first = images[0]
    children = [
        html.Div([
            html.P(
                f"{d['img_type']} {d['seq']}",
                style={"fontSize": "10px", "color": "#a6adc8", "margin": "8px 0 2px", "textTransform": "uppercase"},
            ),
            html.Img(
                src=f"/_images/{url_prefix}/{d['filename']}",
                style={"maxWidth": "100%", "display": "block", "borderRadius": "4px"},
            ),
        ])
        for d in images
    ]
    return opts, first["filename"], first["img_type"], children


_EDITOR_HIDDEN = {"display": "none"}
_EDITOR_VISIBLE = {
    "display": "flex",
    "flexDirection": "column",
    "position": "fixed",
    "top": 0,
    "left": 0,
    "right": 0,
    "bottom": 0,
    "zIndex": 200,
    "background": uis.BG_PAGE,
}


def register(app: dash.Dash, map_dir: Path) -> None:

    @app.callback(
        Output("editor-page", "style"),
        Input(S.BTN_EDITOR_OPEN, "n_clicks"),
        Input(S.BTN_EDITOR_CLOSE, "n_clicks"),
        prevent_initial_call=True,
    )
    def toggle_editor(open_clicks: int, close_clicks: int) -> dict:
        trigger = dash.callback_context.triggered[0]["prop_id"].split(".")[0]
        return _EDITOR_VISIBLE if trigger == S.BTN_EDITOR_OPEN else _EDITOR_HIDDEN

    # Options and value in one callback: as two, the value could land before the
    # options and dcc.Dropdown would drop it as invalid (first open showed no node).
    @app.callback(
        Output(S.EDITOR_NODE_DD, "options"),
        Output(S.EDITOR_NODE_DD, "value"),
        Input(S.BTN_EDITOR_OPEN, "n_clicks"),
        State(S.CYTO, "selectedNodeData"),
        State(S.MAP_ROOT, "data"),
        prevent_initial_call=True,
    )
    def populate_editor_node_dd(
        n_clicks: int,
        selected_data: list[dict] | None,
        map_root: str | None,
    ) -> tuple:
        if not n_clicks or not map_root:
            return [], dash.no_update
        svc = make_service(map_root)
        options = [{"label": nid, "value": nid} for nid in svc.list_exercise_nodes()]
        if not selected_data:
            return options, dash.no_update
        node = selected_data[0] if isinstance(selected_data, list) else selected_data
        node_id = node.get("id", "")
        if node_id and svc.read_node_type(node_id) == "exercise":
            return options, node_id
        return options, dash.no_update

    @app.callback(
        Output("editor-page", "style", allow_duplicate=True),
        Output(S.EDITOR_NODE_DD, "options", allow_duplicate=True),
        Output(S.EDITOR_NODE_DD, "value", allow_duplicate=True),
        Input(S.PENDING_EXERCISE_NODE, "data"),
        State(S.MAP_ROOT, "data"),
        prevent_initial_call=True,
    )
    def open_editor_for_new_exercise(pending_node_id: str | None, map_root: str | None) -> tuple:
        if not pending_node_id or not map_root:
            return dash.no_update, dash.no_update, dash.no_update
        svc = make_service(map_root)
        opts = [{"label": nid, "value": nid} for nid in svc.list_exercise_nodes()]
        return _EDITOR_VISIBLE, opts, pending_node_id

    @app.callback(
        Output(S.EDITOR_TEXTAREA, "value"),
        Output(S.EDITOR_PREVIEW_MD, "children"),
        Input(S.EDITOR_NODE_DD, "value"),
        State(S.MAP_ROOT, "data"),
    )
    def load_exercise_content(node_id: str | None, map_root: str | None) -> tuple:
        if not node_id or not map_root:
            return "", ""
        svc = make_service(map_root)
        content = svc.read_index_body(node_id)
        return content, content

    @app.callback(
        Output(S.EDITOR_PREVIEW_MD, "children", allow_duplicate=True),
        Input(S.EDITOR_TEXTAREA, "value"),
        prevent_initial_call=True,
    )
    def live_preview(content: str | None) -> str:
        return content or ""

    @app.callback(
        Output(S.EDITOR_STATUS, "children"),
        Output(S.UNDO_STACK, "data", allow_duplicate=True),
        Input(S.BTN_EDITOR_SAVE, "n_clicks"),
        State(S.EDITOR_TEXTAREA, "value"),
        State(S.EDITOR_NODE_DD, "value"),
        State(S.MAP_ROOT, "data"),
        State(S.UNDO_STACK, "data"),
        prevent_initial_call=True,
    )
    def on_save_exercise(
        n_clicks: int,
        content: str | None,
        node_id: str | None,
        map_root: str | None,
        undo_stack: list | None,
    ) -> tuple:
        if not n_clicks or not node_id or not map_root:
            return dash.no_update, dash.no_update
        svc = make_service(map_root)
        old_content = svc.read_index_body(node_id)
        svc.write_index_body(node_id, content or "")
        cmd = undo.save_notes(
            map_root=str(svc.root),
            node_id=node_id,
            old_content=old_content,
            description=f"save exercise «{node_id}»",
        )
        logger.info("save exercise %s", node_id)
        return f"Saved «{node_id}».", push(undo_stack, cmd)

    @app.callback(
        Output(S.CYTO, "elements", allow_duplicate=True),
        Output(S.TOOLBAR_COUNTS, "children", allow_duplicate=True),
        Output(S.EDITOR_NODE_DD, "options", allow_duplicate=True),
        Output(S.EDITOR_NODE_DD, "value", allow_duplicate=True),
        Output(S.EDITOR_STATUS, "children", allow_duplicate=True),
        Output(S.UNDO_STACK, "data", allow_duplicate=True),
        Input(S.BTN_EDITOR_DELETE, "n_clicks"),
        State(S.EDITOR_NODE_DD, "value"),
        State(S.MAP_ROOT, "data"),
        State(S.UNDO_STACK, "data"),
        State(S.EXPAND_DEPTH, "data"),
        prevent_initial_call=True,
    )
    def on_delete_exercise(
        n_clicks: int,
        node_id: str | None,
        map_root: str | None,
        undo_stack: list | None,
        expand_depth: int | None,
    ) -> tuple:
        no = (dash.no_update,) * 6
        if not n_clicks or not node_id or not map_root:
            return no
        svc = make_service(map_root)
        pre_graph_raw = svc.read_graph_raw()
        tree_snap = svc.snapshot_node_tree(node_id)
        if not svc.delete_concept_by_id(node_id):
            return dash.no_update, dash.no_update, dash.no_update, dash.no_update, "Node not found on disk.", dash.no_update
        cmd = undo.delete_node(
            map_root=str(svc.root),
            node_id=node_id,
            snapshot=tree_snap,
            pre_graph_raw=pre_graph_raw,
            description=f"delete exercise node «{node_id}»",
        )
        logger.info("delete exercise node %s in %s", node_id, svc.root)
        elements, counts = get_elements_and_counts(svc.root, expand_depth or 0)
        exercises = svc.list_exercise_nodes()
        opts = [{"label": nid, "value": nid} for nid in exercises]
        next_val = exercises[0] if exercises else None
        return elements, counts, opts, next_val, f"Deleted «{node_id}».", push(undo_stack, cmd)

    @app.callback(
        Output(S.EDITOR_NODE_DD, "value", allow_duplicate=True),
        Input(S.BTN_EDITOR_EX_PREV, "n_clicks"),
        Input(S.BTN_EDITOR_EX_NEXT, "n_clicks"),
        State(S.EDITOR_NODE_DD, "options"),
        State(S.EDITOR_NODE_DD, "value"),
        prevent_initial_call=True,
    )
    def cycle_exercise(
        prev_clicks: int,
        next_clicks: int,
        options: list | None,
        current_val: str | None,
    ) -> str | None:
        if not options:
            return dash.no_update
        trigger = dash.callback_context.triggered[0]["prop_id"].split(".")[0]
        values = [o["value"] for o in options]
        try:
            idx = values.index(current_val)
        except ValueError:
            idx = 0
        if trigger == S.BTN_EDITOR_EX_PREV:
            idx = (idx - 1) % len(values)
        else:
            idx = (idx + 1) % len(values)
        return values[idx]

    # ------------------------------------------------------------------
    # Exercise-node task/answer image management
    # ------------------------------------------------------------------

    # Clientside: "Paste task" / "Paste answer" buttons read clipboard and queue exercise image data
    app.clientside_callback(
        """
        function(task_clicks, answer_clicks, node_id) {
            var ctx = window.dash_clientside.callback_context;
            if (!ctx || !ctx.triggered || !ctx.triggered.length) return window.dash_clientside.no_update;
            var triggered_id = ctx.triggered[0].prop_id.split(".")[0];
            var img_type = triggered_id === "btn-editor-paste-task" ? "task" : "answer";
            if (!node_id) return window.dash_clientside.no_update;
            navigator.clipboard.read().then(function(clipItems) {
                for (var i = 0; i < clipItems.length; i++) {
                    var mimeType = null;
                    for (var t = 0; t < clipItems[i].types.length; t++) {
                        if (clipItems[i].types[t].startsWith("image/")) {
                            mimeType = clipItems[i].types[t];
                            break;
                        }
                    }
                    if (!mimeType) continue;
                    clipItems[i].getType(mimeType).then(function(blob) {
                        var reader = new FileReader();
                        reader.onload = function(e) {
                            window._exercise_pasted_image_data = {
                                content: e.target.result,
                                node_id: node_id,
                                img_type: img_type,
                            };
                        };
                        reader.readAsDataURL(blob);
                    });
                    break;
                }
            }).catch(function(err) {
                console.warn("[paste-btn] clipboard read failed:", err);
            });
            return window.dash_clientside.no_update;
        }
        """,
        Output(S.EDITOR_CURRENT_EX, "data"),
        Input(S.BTN_EDITOR_PASTE_TASK, "n_clicks"),
        Input(S.BTN_EDITOR_PASTE_ANSWER, "n_clicks"),
        State(S.EDITOR_NODE_DD, "value"),
        prevent_initial_call=True,
    )

    # Clientside: poll window._exercise_pasted_image_data → EXERCISE_IMAGE_PASTE_STORE
    app.clientside_callback(
        """
        function(n_intervals) {
            var d = window._exercise_pasted_image_data;
            if (!d) return window.dash_clientside.no_update;
            window._exercise_pasted_image_data = null;
            return d;
        }
        """,
        Output(S.EXERCISE_IMAGE_PASTE_STORE, "data"),
        Input(S.FS_POLL, "n_intervals"),
        prevent_initial_call=True,
    )

    @app.callback(
        Output(S.EDITOR_IMAGE_DD, "options"),
        Output(S.EDITOR_IMAGE_DD, "value"),
        Output(S.EDITOR_IMAGE_TYPE_DD, "value"),
        Output(S.EDITOR_IMAGES, "children"),
        Input(S.EDITOR_NODE_DD, "value"),
        State(S.MAP_ROOT, "data"),
        prevent_initial_call=True,
    )
    def on_exercise_selected_images(node_id: str | None, map_root: str | None) -> tuple:
        if not node_id or not map_root:
            return [], None, "task", []
        svc = make_service(map_root)
        return _ex_images_ui(svc, node_id, map_dir)

    @app.callback(
        Output(S.EDITOR_NOTEBOOKS, "children"),
        Input(S.EDITOR_NODE_DD, "value"),
        State(S.MAP_ROOT, "data"),
        prevent_initial_call=True,
    )
    def on_exercise_selected_notebooks(node_id: str | None, map_root: str | None) -> list:
        if not node_id or not map_root:
            return []
        return notebook_children(make_service(map_root).root / node_id)

    @app.callback(
        Output(S.EDITOR_IMAGE_TYPE_DD, "value", allow_duplicate=True),
        Input(S.EDITOR_IMAGE_DD, "value"),
        prevent_initial_call=True,
    )
    def on_editor_image_dd_changed(filename: str | None) -> str:
        if not filename:
            return "task"
        for part in ("answer", "task"):
            if f"image-{part}-" in filename:
                return part
        return "task"

    @app.callback(
        Output(S.EDITOR_IMAGE_DD, "options", allow_duplicate=True),
        Output(S.EDITOR_IMAGE_DD, "value", allow_duplicate=True),
        Output(S.EDITOR_IMAGE_TYPE_DD, "value", allow_duplicate=True),
        Output(S.EDITOR_IMAGES, "children", allow_duplicate=True),
        Output(S.EDITOR_STATUS, "children", allow_duplicate=True),
        Input(S.EXERCISE_IMAGE_PASTE_STORE, "data"),
        State(S.MAP_ROOT, "data"),
        prevent_initial_call=True,
    )
    def on_exercise_image_paste(
        paste_data: dict | None,
        map_root: str | None,
    ) -> tuple:
        nu = dash.no_update
        if not paste_data or not map_root:
            return nu, nu, nu, nu, nu
        node_id = paste_data.get("node_id", "")
        content = paste_data.get("content", "")
        img_type = paste_data.get("img_type", "task")
        if not node_id or not content or "," not in content:
            return nu, nu, nu, nu, nu

        header, _, b64 = content.partition(",")
        mime = header.split(":")[1].split(";")[0] if ":" in header else "image/png"
        ext = mime.split("/")[-1] if "/" in mime else "png"
        ext = "jpg" if ext == "jpeg" else ext
        try:
            data = base64.b64decode(b64, validate=True)
            if not data:
                raise ValueError("empty image data")
        except Exception:
            return nu, nu, nu, nu, "Image paste failed: could not decode data."

        svc = make_service(map_root)
        filename = svc.save_node_exercise_image(node_id, img_type, data, ext)
        logger.info("exercise image pasted to %s: %s", node_id, filename)

        opts, val, type_val, children = _ex_images_ui(svc, node_id, map_dir)
        return opts, filename, img_type, children, f"Image saved: {filename}"

    @app.callback(
        Output(S.EDITOR_IMAGE_DD, "options", allow_duplicate=True),
        Output(S.EDITOR_IMAGE_DD, "value", allow_duplicate=True),
        Output(S.EDITOR_IMAGE_TYPE_DD, "value", allow_duplicate=True),
        Output(S.EDITOR_IMAGES, "children", allow_duplicate=True),
        Output(S.EDITOR_STATUS, "children", allow_duplicate=True),
        Input(S.BTN_EDITOR_IMAGE_DELETE, "n_clicks"),
        State(S.EDITOR_IMAGE_DD, "value"),
        State(S.EDITOR_NODE_DD, "value"),
        State(S.MAP_ROOT, "data"),
        prevent_initial_call=True,
    )
    def on_exercise_image_delete(
        n_clicks: int,
        img_filename: str | None,
        node_id: str | None,
        map_root: str | None,
    ) -> tuple:
        nu = dash.no_update
        if not n_clicks or not img_filename or not node_id or not map_root:
            return nu, nu, nu, nu, nu
        svc = make_service(map_root)
        svc.delete_node_exercise_image(node_id, img_filename)
        logger.info("exercise image deleted %s: %s", node_id, img_filename)
        opts, val, type_val, children = _ex_images_ui(svc, node_id, map_dir)
        return opts, val, type_val, children, f"Deleted: {img_filename}"

    @app.callback(
        Output(S.EDITOR_IMAGE_DD, "options", allow_duplicate=True),
        Output(S.EDITOR_IMAGE_DD, "value", allow_duplicate=True),
        Output(S.EDITOR_IMAGE_TYPE_DD, "value", allow_duplicate=True),
        Output(S.EDITOR_IMAGES, "children", allow_duplicate=True),
        Output(S.EDITOR_STATUS, "children", allow_duplicate=True),
        Input(S.BTN_EDITOR_IMAGE_RENAME, "n_clicks"),
        State(S.EDITOR_IMAGE_TYPE_DD, "value"),
        State(S.EDITOR_IMAGE_DD, "value"),
        State(S.EDITOR_NODE_DD, "value"),
        State(S.MAP_ROOT, "data"),
        prevent_initial_call=True,
    )
    def on_exercise_image_rename(
        n_clicks: int,
        new_type: str | None,
        img_filename: str | None,
        node_id: str | None,
        map_root: str | None,
    ) -> tuple:
        nu = dash.no_update
        if not n_clicks or not img_filename or not node_id or not map_root:
            return nu, nu, nu, nu, nu

        svc = make_service(map_root)
        try:
            new_name = svc.rename_node_exercise_image(node_id, img_filename, new_type or "task")
        except ValueError as e:
            return nu, nu, nu, nu, str(e)
        logger.info("exercise image retyped %s: %s → %s", node_id, img_filename, new_name)

        opts, val, type_val, children = _ex_images_ui(svc, node_id, map_dir)
        return opts, new_name, type_val, children, f"Renamed to: {new_name}"
