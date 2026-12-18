"""Shared utilities for all callback modules."""

from __future__ import annotations

from pathlib import Path

from dash import dcc, html

from graph_app.data.nodes import read_node_positions
from graph_app.data.notebooks import list_node_notebooks, load_notebook, parse_notebook
from graph_app.data.service import MapService
from graph_app.data.slugs import humanise_slug
from graph_app.data.submap import load_expanded_elements, load_map_state, to_cytoscape_elements

_UNDO_STACK_MAX = 20

EXPANDED_NODE_MSG = "Navigate into the sub-map to edit expanded nodes."


def single_selected_id(selected: list[dict] | None) -> str | None:
    """Id of the only selected node; None when nothing, several, or an id-less node is selected."""
    if not selected or len(selected) != 1:
        return None
    return selected[0].get("id") or None


def single_top_level(selected: list[dict] | None, select_msg: str) -> tuple[str | None, str | None]:
    """(node_id, None) for exactly one top-level node, else (None, status message to show)."""
    if not selected or len(selected) != 1:
        return None, select_msg
    nid = selected[0].get("id")
    if not nid:
        return None, "Could not read node id."
    if "/" in nid:
        return None, EXPANDED_NODE_MSG
    return nid, None


def resolve_root(map_root: str | None, default: Path) -> Path:
    return Path(map_root) if map_root else default


def map_mtime(root: Path) -> float:
    """Return the max mtime across the map directory and its graph.json (detects node add/remove and edge changes)."""
    try:
        t = root.stat().st_mtime
        gj = root / "graph.json"
        if gj.is_file():
            t = max(t, gj.stat().st_mtime)
        return t
    except OSError:
        return 0.0


def make_service(map_root: str) -> MapService:
    return MapService(Path(map_root))


def breadcrumb_children(nav_stack: list[str]) -> list:
    parts = [humanise_slug(Path(p).name) for p in nav_stack]
    children = []
    for i, part in enumerate(parts):
        if i > 0:
            children.append(html.Span(" › ", style={"opacity": "0.4", "margin": "0 2px"}))
        weight = "bold" if i == len(parts) - 1 else "normal"
        children.append(html.Span(part, style={"fontWeight": weight, "fontSize": "12px"}))
    return children


def inject_saved_positions(elements: list, root: Path) -> bool:
    """Mutate elements in-place, adding saved position data. Returns True if any injected."""
    positions = read_node_positions(root)
    if not positions:
        return False
    for elem in elements:
        node_id = elem.get("data", {}).get("id")
        if node_id and node_id in positions:
            elem["position"] = positions[node_id]
    return True


def get_elements_with_positions(root: Path) -> tuple[list, bool, str]:
    """Returns (elements, has_positions, counts_label) from a single load_map_state call."""
    nodes, edges = load_map_state(root)
    elements = to_cytoscape_elements(nodes, edges)
    has_positions = inject_saved_positions(elements, root)
    return elements, has_positions, f"{len(nodes)} nodes · {len(edges)} edges"


def get_elements(root: Path, expand_depth: int = 0, selected_edges: set[tuple[str, str]] | None = None) -> list:
    if expand_depth > 0:
        return load_expanded_elements(root, expand_depth, selected_edges)
    nodes, edges = load_map_state(root)
    return to_cytoscape_elements(nodes, edges, selected_edges)


def get_elements_and_counts(
    root: Path, expand_depth: int = 0, selected_edges: set[tuple[str, str]] | None = None
) -> tuple[list, str]:
    """Single load_map_state call returning (elements, toolbar_counts_label)."""
    if expand_depth > 0:
        elements = load_expanded_elements(root, expand_depth, selected_edges)
        nodes, edges = load_map_state(root)
    else:
        nodes, edges = load_map_state(root)
        elements = to_cytoscape_elements(nodes, edges, selected_edges)
    return elements, f"{len(nodes)} nodes · {len(edges)} edges"


def toolbar_counts_label(root: Path) -> str:
    nodes, edges = load_map_state(root)
    return f"{len(nodes)} nodes · {len(edges)} edges"


def push(stack: list | None, cmd: dict) -> list:
    s = list(stack or [])
    s.append(cmd)
    return s[-_UNDO_STACK_MAX:]


_NB_MUTED = {"fontFamily": "monospace", "fontSize": "11px", "color": "#6c7086"}
_NB_PRE = {"whiteSpace": "pre-wrap", "wordBreak": "break-word", "fontFamily": "monospace", "fontSize": "12px", "margin": 0}
_NB_CODE_BOX = {**_NB_PRE, "flex": "1", "minWidth": 0, "background": "#181825", "color": "#cdd6f4", "border": "1px solid #313244", "borderRadius": "4px", "padding": "6px 8px"}


def _nb_output(out: dict):
    if out["kind"] == "image":
        return html.Img(src=out["src"], style={"maxWidth": "100%", "display": "block", "borderRadius": "4px", "background": "#ffffff"})
    color = "#f38ba8" if out["kind"] == "error" else "#bac2de"
    return html.Pre(out["text"], style={**_NB_PRE, "color": color})


def _nb_cell(cell: dict):
    if cell["type"] == "markdown":
        return dcc.Markdown(cell["source"], mathjax=True)
    count = cell["execution_count"]
    return html.Div([
        html.Div(
            style={"display": "flex", "gap": "8px"},
            children=[
                html.Span(f"[{count if count is not None else ' '}]", style={**_NB_MUTED, "width": "40px", "flexShrink": 0, "textAlign": "right", "paddingTop": "7px"}),
                html.Pre(cell["source"], style=_NB_CODE_BOX),
            ],
        ),
        html.Div(
            [_nb_output(o) for o in cell["outputs"]],
            style={"marginLeft": "48px", "marginTop": "6px", "display": "flex", "flexDirection": "column", "gap": "6px"},
        ),
    ], style={"marginBottom": "10px"})


def notebook_children(node_dir: Path) -> list:
    """Return Dash children rendering every *.ipynb in *node_dir* (editor and node preview panels)."""
    children = []
    for filename in list_node_notebooks(node_dir):
        children.append(html.P(filename, style={**_NB_MUTED, "margin": "12px 0 6px"}))
        nb = load_notebook(node_dir / filename)
        if nb is None:
            children.append(html.P(f"Could not load {filename} (invalid JSON).", style={"fontSize": "12px", "color": "#f38ba8"}))
            continue
        children.extend(_nb_cell(c) for c in parse_notebook(nb))
    return children
