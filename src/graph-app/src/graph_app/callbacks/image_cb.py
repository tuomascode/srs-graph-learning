"""Clipboard image paste, image list population, delete, and rename."""

from __future__ import annotations

import base64
import logging
from pathlib import Path

import dash
from dash import Input, Output, State

from graph_app.callbacks._helpers import make_service, single_selected_id
from graph_app.callbacks.notes_cb import left_panel_body
from graph_app import state as S

logger = logging.getLogger(__name__)

_SECTION_HIDDEN = {"display": "none"}
_SECTION_VISIBLE = {"marginTop": "0"}

_CLIENTSIDE_POLL = """
function(n_intervals) {
    var d = window._pasted_image_data;
    if (!d) return window.dash_clientside.no_update;
    window._pasted_image_data = null;
    return d;
}
"""


def _image_dd_options(images: list[str]) -> list[dict]:
    return [{"label": f, "value": f} for f in images]


def _section_and_dd(svc_root: Path, nid: str) -> tuple[dict, list[dict], str | None]:
    """Return (section_style, dd_options, dd_value) for a node."""
    if "/" in nid or not (svc_root / nid).is_dir():
        return _SECTION_HIDDEN, [], None
    from graph_app.data.images import list_node_images
    images = list_node_images(svc_root / nid)
    if not images:
        return _SECTION_HIDDEN, [], None
    opts = _image_dd_options(images)
    return _SECTION_VISIBLE, opts, images[0]


def register(app: dash.Dash, map_dir: Path) -> None:
    app.clientside_callback(
        _CLIENTSIDE_POLL,
        Output(S.IMAGE_PASTE_STORE, "data"),
        Input(S.FS_POLL, "n_intervals"),
        prevent_initial_call=True,
    )

    @app.callback(
        Output(S.IMAGE_MANAGE_SECTION, "style"),
        Output(S.IMAGE_LIST_DD, "options"),
        Output(S.IMAGE_LIST_DD, "value"),
        Input(S.CYTO, "selectedNodeData"),
        State(S.MAP_ROOT, "data"),
    )
    def on_node_selected_images(selected: list[dict] | None, map_root: str | None) -> tuple:
        nid = single_selected_id(selected)
        if not nid or not map_root:
            return _SECTION_HIDDEN, [], None
        svc = make_service(map_root)
        return _section_and_dd(svc.root, nid)

    @app.callback(
        Output(S.NODE_PREVIEW_MD, "children", allow_duplicate=True),
        Output(S.NODE_IMAGES, "children", allow_duplicate=True),
        Output(S.IMAGE_MANAGE_SECTION, "style", allow_duplicate=True),
        Output(S.IMAGE_LIST_DD, "options", allow_duplicate=True),
        Output(S.IMAGE_LIST_DD, "value", allow_duplicate=True),
        Output(S.STATUS, "children", allow_duplicate=True),
        Input(S.IMAGE_PASTE_STORE, "data"),
        State(S.MAP_ROOT, "data"),
        State(S.NODE_PANEL_OPEN, "data"),
        prevent_initial_call=True,
    )
    def on_image_paste(
        paste_data: dict | None,
        map_root: str | None,
        node_panel_open: bool | None,
    ) -> tuple:
        nu = dash.no_update
        if not paste_data or not map_root:
            return nu, nu, nu, nu, nu, nu
        node_id = paste_data.get("node_id", "")
        content = paste_data.get("content", "")
        if not node_id or not content or "," not in content:
            return nu, nu, nu, nu, nu, nu

        header, _, b64 = content.partition(",")
        mime = header.split(":")[1].split(";")[0] if ":" in header else "image/png"
        ext = mime.split("/")[-1] if "/" in mime else "png"
        ext = "jpg" if ext == "jpeg" else ext

        try:
            data = base64.b64decode(b64, validate=True)
            if not data:
                raise ValueError("empty image data")
        except Exception:
            return nu, nu, nu, nu, nu, "Image paste failed: could not decode data."

        svc = make_service(map_root)
        filename = svc.save_node_image(node_id, data, ext)
        logger.info("image pasted to %s/%s", node_id, filename)

        section_style, opts, dd_val = _section_and_dd(svc.root, node_id)

        if node_panel_open:
            preview, images = left_panel_body(svc.root, node_id, map_dir)
        else:
            preview, images = nu, nu

        return preview, images, section_style, opts, dd_val, f"Image saved: {filename}"

    @app.callback(
        Output(S.NODE_PREVIEW_MD, "children", allow_duplicate=True),
        Output(S.NODE_IMAGES, "children", allow_duplicate=True),
        Output(S.IMAGE_MANAGE_SECTION, "style", allow_duplicate=True),
        Output(S.IMAGE_LIST_DD, "options", allow_duplicate=True),
        Output(S.IMAGE_LIST_DD, "value", allow_duplicate=True),
        Output(S.STATUS, "children", allow_duplicate=True),
        Input(S.BTN_IMAGE_DELETE, "n_clicks"),
        State(S.IMAGE_LIST_DD, "value"),
        State(S.CYTO, "selectedNodeData"),
        State(S.MAP_ROOT, "data"),
        State(S.NODE_PANEL_OPEN, "data"),
        prevent_initial_call=True,
    )
    def on_image_delete(
        n_clicks: int,
        filename: str | None,
        selected: list[dict] | None,
        map_root: str | None,
        node_panel_open: bool | None,
    ) -> tuple:
        nu = dash.no_update
        nid = single_selected_id(selected)
        if not n_clicks or not filename or not nid or "/" in nid or not map_root:
            return nu, nu, nu, nu, nu, nu

        svc = make_service(map_root)
        svc.delete_node_image(nid, filename)
        logger.info("image deleted %s/%s", nid, filename)

        section_style, opts, dd_val = _section_and_dd(svc.root, nid)

        if node_panel_open:
            preview, images = left_panel_body(svc.root, nid, map_dir)
        else:
            preview, images = nu, nu

        return preview, images, section_style, opts, dd_val, f"Deleted: {filename}"

    @app.callback(
        Output(S.NODE_PREVIEW_MD, "children", allow_duplicate=True),
        Output(S.NODE_IMAGES, "children", allow_duplicate=True),
        Output(S.IMAGE_MANAGE_SECTION, "style", allow_duplicate=True),
        Output(S.IMAGE_LIST_DD, "options", allow_duplicate=True),
        Output(S.IMAGE_LIST_DD, "value", allow_duplicate=True),
        Output(S.IMAGE_RENAME_INPUT, "value"),
        Output(S.STATUS, "children", allow_duplicate=True),
        Input(S.BTN_IMAGE_RENAME, "n_clicks"),
        Input(S.IMAGE_RENAME_INPUT, "n_submit"),
        State(S.IMAGE_RENAME_INPUT, "value"),
        State(S.IMAGE_LIST_DD, "value"),
        State(S.CYTO, "selectedNodeData"),
        State(S.MAP_ROOT, "data"),
        State(S.NODE_PANEL_OPEN, "data"),
        prevent_initial_call=True,
    )
    def on_image_rename(
        n_clicks: int,
        n_submit: int,
        new_stem: str | None,
        filename: str | None,
        selected: list[dict] | None,
        map_root: str | None,
        node_panel_open: bool | None,
    ) -> tuple:
        nu = dash.no_update
        nid = single_selected_id(selected)
        if (not n_clicks and not n_submit) or not filename or not nid or "/" in nid or not map_root:
            return nu, nu, nu, nu, nu, nu, nu
        stem = (new_stem or "").strip()
        if not stem:
            return nu, nu, nu, nu, nu, nu, "Enter a new name."

        svc = make_service(map_root)
        try:
            new_name = svc.rename_node_image(nid, filename, stem)
        except ValueError as e:
            return nu, nu, nu, nu, nu, nu, str(e)
        logger.info("image renamed %s/%s → %s", nid, filename, new_name)

        section_style, opts, dd_val = _section_and_dd(svc.root, nid)
        dd_val = new_name

        if node_panel_open:
            preview, images = left_panel_body(svc.root, nid, map_dir)
        else:
            preview, images = nu, nu

        return preview, images, section_style, opts, dd_val, "", f"Renamed to: {new_name}"
