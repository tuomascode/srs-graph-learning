from pathlib import Path

import pytest

from graph_app import state as S
from graph_app.data.edges import save_edges
from graph_app.layout import LayoutState, _initial_layout_state, build_layout


def _make_node(map_dir: Path, name: str) -> None:
    d = map_dir / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "index.md").write_text("", encoding="utf-8")


def _find_by_id(component, id_val: str):
    """Recursive DFS over a Dash component tree; returns first match by .id."""
    if getattr(component, "id", None) == id_val:
        return component
    children = getattr(component, "children", None)
    if children is None:
        return None
    if not isinstance(children, list):
        children = [children]
    for child in children:
        result = _find_by_id(child, id_val)
        if result is not None:
            return result
    return None


# --- _initial_layout_state ---


def test_initial_layout_state_empty_map(tmp_path):
    state = _initial_layout_state(tmp_path)
    assert isinstance(state, LayoutState)
    assert state.n_nodes == 0
    assert state.n_edges == 0
    assert state.elements == []
    assert state.nav_stack == [str(tmp_path)]


def test_initial_layout_state_with_nodes(tmp_path):
    _make_node(tmp_path, "alpha")
    _make_node(tmp_path, "beta")
    save_edges(tmp_path, [{"source": "alpha", "target": "beta"}])
    state = _initial_layout_state(tmp_path)
    assert state.n_nodes == 2
    assert state.n_edges == 1
    assert len(state.elements) > 0


def test_initial_layout_state_nav_stack_is_absolute(tmp_path):
    state = _initial_layout_state(tmp_path)
    assert Path(state.nav_stack[0]).is_absolute()


# --- build_layout structural checks ---


def test_build_layout_map_root_store(tmp_path):
    layout = build_layout(tmp_path)
    store = _find_by_id(layout, S.MAP_ROOT)
    assert store is not None
    assert store.data == str(tmp_path)


def test_build_layout_nav_stack_store(tmp_path):
    layout = build_layout(tmp_path)
    store = _find_by_id(layout, S.NAV_STACK)
    assert store is not None
    assert store.data == [str(tmp_path)]


def test_build_layout_cyto_elements_match_state(tmp_path):
    _make_node(tmp_path, "x")
    _make_node(tmp_path, "y")
    state = _initial_layout_state(tmp_path)
    layout = build_layout(tmp_path)
    cyto = _find_by_id(layout, S.CYTO)
    assert cyto is not None
    assert len(cyto.elements) == len(state.elements)


# --- resizable side panels ---


def test_build_layout_left_resize_handle_inside_left_panel(tmp_path):
    layout = build_layout(tmp_path)
    panel = _find_by_id(layout, S.LEFT_NODE_PANEL)
    assert _find_by_id(panel, S.LEFT_PANEL_RESIZE) is not None


def test_build_layout_right_resize_handle_precedes_right_panel(tmp_path):
    from graph_app import ui_styles as uis

    layout = build_layout(tmp_path)
    cyto = _find_by_id(layout, S.CYTO)

    def find_row(component):
        children = getattr(component, "children", None)
        if isinstance(children, list):
            if cyto in children:
                return children
            for c in children:
                row = find_row(c)
                if row is not None:
                    return row
        return None

    row = find_row(layout)
    i = [getattr(c, "id", None) for c in row].index(S.RIGHT_PANEL_RESIZE)
    assert row[i + 1].style == uis.side_panel_style()


def test_panel_widths_use_css_variables():
    from graph_app import ui_styles as uis

    assert uis.left_panel_style()["width"] == "var(--km-left-w, 350px)"
    assert uis.side_panel_style()["width"] == "var(--km-right-w, 350px)"
