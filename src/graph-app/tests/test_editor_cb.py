"""Tests for editor_cb helpers — no Dash app required."""

import json
from pathlib import Path

from dash import dcc, html

from graph_app.callbacks._helpers import notebook_children
from graph_app.callbacks.editor_cb import _ex_images_ui
from graph_app.data.service import MapService


def _make_exercise_image(node_dir: Path, filename: str) -> None:
    node_dir.mkdir(parents=True, exist_ok=True)
    (node_dir / filename).write_bytes(b"\x89PNG")


def test_ex_images_ui_root_level_node(tmp_path):
    """Node at root level: url_prefix == node_id."""
    top = tmp_path / "map"
    node_dir = top / "my-node"
    _make_exercise_image(node_dir, "image-task-01.png")

    svc = MapService(top)
    opts, val, type_val, children = _ex_images_ui(svc, "my-node", top)

    assert val == "image-task-01.png"
    assert type_val == "task"
    img = children[0].children[1]
    assert img.src == "/_images/my-node/image-task-01.png"


def test_ex_images_ui_submap_node(tmp_path):
    """Node inside a submap: url_prefix includes the submap segment."""
    top = tmp_path / "map"
    submap = top / "sub"
    node_dir = submap / "my-node"
    _make_exercise_image(node_dir, "image-task-01.png")

    svc = MapService(submap)
    opts, val, type_val, children = _ex_images_ui(svc, "my-node", top)

    img = children[0].children[1]
    assert img.src == "/_images/sub/my-node/image-task-01.png"


def test_ex_images_ui_deeply_nested(tmp_path):
    """Node two levels deep: url_prefix carries the full relative path."""
    top = tmp_path / "map"
    node_dir = top / "a" / "b" / "my-node"
    _make_exercise_image(node_dir, "image-answer-01.png")

    svc = MapService(top / "a" / "b")
    opts, val, type_val, children = _ex_images_ui(svc, "my-node", top)

    img = children[0].children[1]
    assert img.src == "/_images/a/b/my-node/image-answer-01.png"


def test_ex_images_ui_no_images(tmp_path):
    """Returns empty tuple when no images exist."""
    top = tmp_path / "map"
    svc = MapService(top)
    opts, val, type_val, children = _ex_images_ui(svc, "my-node", top)
    assert opts == []
    assert val is None
    assert children == []


def _flatten(component) -> list:
    """Depth-first list of *component* and all its descendants."""
    out = [component]
    children = getattr(component, "children", None)
    if isinstance(children, (list, tuple)):
        for c in children:
            out.extend(_flatten(c))
    elif children is not None and hasattr(children, "children"):
        out.extend(_flatten(children))
    return out


def test_notebook_children_renders_cells_and_outputs(tmp_path):
    node_dir = tmp_path / "my-node"
    node_dir.mkdir()
    (node_dir / "solution.ipynb").write_text(json.dumps({"cells": [
        {"cell_type": "markdown", "source": "Plot of $Y$"},
        {"cell_type": "code", "execution_count": 3, "source": "plt.hist(Y)", "outputs": [
            {"output_type": "stream", "text": "done\n"},
            {"output_type": "display_data", "data": {"image/png": "iVBORw0KGgo="}},
        ]},
    ]}))

    children = notebook_children(tmp_path / "my-node")
    nodes = [n for c in children for n in _flatten(c)]

    assert children[0].children == "solution.ipynb"
    assert any(isinstance(n, dcc.Markdown) and n.children == "Plot of $Y$" for n in nodes)
    assert any(isinstance(n, html.Pre) and n.children == "plt.hist(Y)" for n in nodes)
    assert any(isinstance(n, html.Span) and n.children == "[3]" for n in nodes)
    assert any(isinstance(n, html.Pre) and n.children == "done\n" for n in nodes)
    assert any(isinstance(n, html.Img) and n.src == "data:image/png;base64,iVBORw0KGgo=" for n in nodes)


def test_notebook_children_no_notebooks(tmp_path):
    (tmp_path / "my-node").mkdir()
    assert notebook_children(tmp_path / "my-node") == []


def test_notebook_children_invalid_json_shows_error_line(tmp_path):
    node_dir = tmp_path / "my-node"
    node_dir.mkdir()
    (node_dir / "broken.ipynb").write_text("{not json")

    children = notebook_children(tmp_path / "my-node")

    assert len(children) == 2
    assert "Could not load broken.ipynb" in children[1].children
