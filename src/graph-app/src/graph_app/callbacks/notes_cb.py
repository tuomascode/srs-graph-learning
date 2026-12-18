"""Read/write index.md notes and manage the left preview panel."""

from __future__ import annotations

import logging
import re
from pathlib import Path

import dash
from dash import Input, Output, State

from graph_app import state as S
from graph_app.data import undo
from graph_app import ui_styles as uis
from dash import dcc, html

from graph_app.callbacks._helpers import (
    get_elements,
    make_service,
    notebook_children,
    push,
    single_selected_id,
    single_top_level,
)
from graph_app.data.images import list_node_exercise_images, list_node_images, rewrite_image_refs
from graph_app.data.slugs import humanise_slug, read_index_body

logger = logging.getLogger(__name__)


def _read_node_body(svc_root: Path, nid: str) -> str:
    # Expanded node IDs contain "/" — read from the sub-root directly.
    if "/" in nid:
        parts = nid.split("/")
        return read_index_body(svc_root.joinpath(*parts[:-1]), parts[-1])
    return read_index_body(svc_root, nid)


def _img_url_prefix(svc_root: Path, nid: str, top_map_dir: Path) -> str:
    """Return the URL path segment used in /_images/<prefix>/<filename>."""
    try:
        return str((svc_root / nid).relative_to(top_map_dir))
    except ValueError:
        return nid


_ANSWER_RE = re.compile(r"^#\s*answer\s*$", re.IGNORECASE | re.MULTILINE)


def _split_answer(md: str) -> tuple[str, str | None]:
    m = _ANSWER_RE.search(md)
    if not m:
        return md.strip(), None
    return md[:m.start()].strip(), md[m.end():].strip()


def _img(src: str) -> html.Img:
    return html.Img(
        src=src,
        style={"maxWidth": "100%", "display": "block", "marginTop": "8px", "borderRadius": "4px"},
    )


def _section_label(text: str) -> html.P:
    return html.P(
        text,
        style={"fontSize": "10px", "color": "#a6adc8", "margin": "12px 0 2px", "textTransform": "uppercase"},
    )


def left_panel_body(svc_root: Path, nid: str, top_map_dir: Path) -> tuple[str, list]:
    """Return (preview markdown, children under it) for the left node panel.

    With task/answer images the order follows flash-card review: task text,
    task images, answer text, answer images, then any other node images.
    """
    node_dir = svc_root.joinpath(*nid.split("/"))
    prefix = _img_url_prefix(svc_root, nid, top_map_dir)
    body = _read_node_body(svc_root, nid)
    plain = [_img(f"/_images/{prefix}/{f}") for f in list_node_images(node_dir)]
    ex_imgs = list_node_exercise_images(node_dir)
    if not ex_imgs:
        return rewrite_image_refs(body or "*No notes yet.*", prefix), plain
    task_md, answer_md = _split_answer(body)
    task = [d for d in ex_imgs if d["img_type"] == "task"]
    answer = [d for d in ex_imgs if d["img_type"] == "answer"]
    children: list = []
    if task:
        children += [_section_label("Task images")] + [_img(f"/_images/{prefix}/{d['filename']}") for d in task]
    if answer_md or answer:
        children.append(_section_label("Answer"))
    if answer_md:
        children.append(dcc.Markdown(rewrite_image_refs(answer_md, prefix), mathjax=True))
    children += [_img(f"/_images/{prefix}/{d['filename']}") for d in answer]
    return rewrite_image_refs(task_md, prefix), children + plain


def register(app: dash.Dash, map_dir: Path) -> None:

    @app.callback(
        Output(S.META_SUMMARY, "value"),
        Input(S.CYTO, "selectedNodeData"),
        State(S.MAP_ROOT, "data"),
    )
    def sync_meta_fields(selected: list[dict] | None, map_root: str | None) -> str:
        nid = single_selected_id(selected)
        if not nid or not map_root:
            return ""
        return _read_node_body(make_service(map_root).root, nid)

    @app.callback(
        Output(S.FILEPATH_DISPLAY, "value"),
        Input(S.CYTO, "selectedNodeData"),
        State(S.MAP_ROOT, "data"),
    )
    def sync_filepath_display(selected: list[dict] | None, map_root: str | None) -> str:
        nid = single_selected_id(selected)
        if not nid or not map_root:
            return ""
        svc = make_service(map_root)
        if "/" in nid:
            return str(svc.root.joinpath(*nid.split("/")) / "index.md")
        return str(svc.root / nid / "index.md")

    @app.callback(
        Output(S.CYTO, "elements", allow_duplicate=True),
        Output(S.STATUS, "children", allow_duplicate=True),
        Output(S.UNDO_STACK, "data", allow_duplicate=True),
        Output(S.NODE_PREVIEW_MD, "children", allow_duplicate=True),
        Output(S.NODE_IMAGES, "children", allow_duplicate=True),
        Input(S.BTN_SAVE_META, "n_clicks"),
        State(S.META_SUMMARY, "value"),
        State(S.CYTO, "selectedNodeData"),
        State(S.MAP_ROOT, "data"),
        State(S.UNDO_STACK, "data"),
        State(S.EXPAND_DEPTH, "data"),
        State(S.NODE_PANEL_OPEN, "data"),
        prevent_initial_call=True,
    )
    def on_save_meta(
        n_clicks: int,
        summary: str | None,
        selected: list[dict] | None,
        map_root: str | None,
        undo_stack: list | None,
        expand_depth: int | None,
        node_panel_open: bool | None,
    ) -> tuple:
        svc = make_service(map_root)
        nu = dash.no_update
        if not n_clicks:
            return nu, nu, nu, nu, nu
        nid, error = single_top_level(selected, "Select exactly one node to save notes.")
        if error:
            return nu, error, nu, nu, nu
        old_content = svc.read_index_body(nid)
        svc.write_index_body(nid, summary or "")
        cmd = undo.save_notes(
            map_root=str(svc.root),
            node_id=nid,
            old_content=old_content,
            description=f"save notes for «{nid}»",
        )
        logger.info("save notes %s (%d chars) in %s", nid, len(summary or ""), svc.root)
        if node_panel_open:
            preview, images = left_panel_body(svc.root, nid, map_dir)
        else:
            preview, images = nu, nu
        return get_elements(svc.root, expand_depth or 0), "Notes saved.", push(undo_stack, cmd), preview, images

    @app.callback(
        Output(S.NODE_PANEL_OPEN, "data"),
        Input(S.BTN_DISPLAY_NODE, "n_clicks"),
        State(S.NODE_PANEL_OPEN, "data"),
        prevent_initial_call=True,
    )
    def toggle_notes_panel(_clicks: int, notes_open: bool | None) -> bool:
        return not (notes_open or False)

    @app.callback(
        Output(S.LEFT_NODE_PANEL, "style"),
        Output(S.NODE_PREVIEW_MD, "style"),
        Output(S.NODE_PREVIEW_MD, "children"),
        Output(S.LEFT_PANEL_TITLE, "children"),
        Output(S.NODE_IMAGES, "children"),
        Input(S.NODE_PANEL_OPEN, "data"),
        Input(S.CYTO, "selectedNodeData"),
        State(S.MAP_ROOT, "data"),
        prevent_initial_call=True,
    )
    def update_left_panel(
        is_notes_open: bool | None,
        selected: list[dict] | None,
        map_root: str | None,
    ) -> tuple:
        if not is_notes_open:
            return {"display": "none"}, dash.no_update, dash.no_update, dash.no_update, dash.no_update
        panel_style = uis.left_panel_style()
        nid = single_selected_id(selected)
        if not nid:
            return panel_style, {}, "*Select a node to view its notes.*", "", []
        svc = make_service(map_root)
        md, images = left_panel_body(svc.root, nid, map_dir)
        label = humanise_slug(nid.split("/")[-1] if "/" in nid else nid)
        return panel_style, {}, md, label, images

    @app.callback(
        Output(S.NODE_NOTEBOOKS, "children"),
        Input(S.NODE_PANEL_OPEN, "data"),
        Input(S.CYTO, "selectedNodeData"),
        State(S.MAP_ROOT, "data"),
        prevent_initial_call=True,
    )
    def update_left_panel_notebooks(
        is_notes_open: bool | None,
        selected: list[dict] | None,
        map_root: str | None,
    ) -> list:
        if not is_notes_open:
            return dash.no_update
        nid = single_selected_id(selected)
        if not nid:
            return []
        return notebook_children(make_service(map_root).root.joinpath(*nid.split("/")))
