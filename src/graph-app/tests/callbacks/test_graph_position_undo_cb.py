"""graph_cb (layout, expand/collapse, fs polling, map-root change, breadcrumb/back),
position_cb (save/load node positions) and the undo button style."""

import json
import os

import dash
import pytest

from graph_app import ui_styles as uis
from graph_app.data.service import MapService

NU = dash.no_update


def _node_ids(elements):
    return sorted(e["data"]["id"] for e in elements if "source" not in e["data"])


# --- layout ----------------------------------------------------------------------


def test_apply_layout_carries_tick_so_rerun_is_a_new_value(cb):
    assert cb("apply_layout", "dagre", 3) == {"name": "dagre", "rankDir": "LR", "nodeSep": 40, "rankSep": 120, "_t": 3}
    assert cb("apply_layout", None, None)["name"] == "cose"


def test_apply_layout_button_bumps_tick(cb):
    assert cb("on_apply_layout", 1, None) == 1
    assert cb("on_apply_layout", 2, 4) == 5


# --- expand / collapse -----------------------------------------------------------


def test_expand_adds_submap_nodes_and_collapse_removes_them(cb, map_dir):
    elements, layout, depth = cb("on_expand", 1, 0, str(map_dir), "dagre", 2)
    assert depth == 1 and layout["name"] == "dagre" and layout["_t"] == 3
    assert "algorithms/easy" in _node_ids(elements)
    elements, layout, depth = cb("on_collapse", 1, str(map_dir), None, 3)
    assert depth == 0 and layout["_t"] == 4
    assert _node_ids(elements) == ["algorithms", "deep-learning", "pito"]


def test_expand_label(cb):
    assert cb("update_expand_label", 2) == "depth 2"
    assert cb("update_expand_label", 0) == ""
    assert cb("update_expand_label", None) == ""


# --- filesystem polling ----------------------------------------------------------


def test_fs_poll_refreshes_only_when_map_changed(cb, map_dir):
    elements, counts, mtime = cb("on_fs_poll", 1, str(map_dir), 0, None)
    assert counts == "3 nodes · 1 edges"
    assert cb("on_fs_poll", 2, str(map_dir), 0, mtime) == (NU, NU, NU)

    MapService(map_dir).add_concept("fresh")
    later = mtime + 10
    os.utime(map_dir, (later, later))  # don't depend on filesystem mtime resolution
    elements, counts, new_mtime = cb("on_fs_poll", 3, str(map_dir), 0, mtime)
    assert "fresh" in _node_ids(elements) and new_mtime > mtime


def test_fs_poll_without_map_root(cb):
    assert cb("on_fs_poll", 1, None, 0, None) == (NU, NU, NU)


# --- navigation ------------------------------------------------------------------


def test_map_root_change_loads_submap_with_saved_positions(cb, map_dir):
    elements, layout, counts, depth = cb("on_map_root_change", str(map_dir / "algorithms"))
    assert _node_ids(elements) == ["easy", "hard"]
    assert layout["name"] == "preset"  # algorithms/graph.json stores positions
    assert counts == "2 nodes · 1 edges" and depth == 0


def test_map_root_change_without_positions_uses_cose(cb, map_dir):
    raw = json.loads((map_dir / "algorithms" / "graph.json").read_text())
    raw.pop("nodes")
    (map_dir / "algorithms" / "graph.json").write_text(json.dumps(raw))
    assert cb("on_map_root_change", str(map_dir / "algorithms"))[1]["name"] == "cose"


def test_breadcrumb_and_back_button(cb, map_dir):
    _, back = cb("update_breadcrumb", [str(map_dir)])
    assert back == uis.BACK_BTN_HIDDEN
    crumbs, back = cb("update_breadcrumb", [str(map_dir), str(map_dir / "algorithms")])
    assert back == uis.BACK_BTN_VISIBLE
    assert "Algorithms" in str(crumbs)


def test_navigate_back_pops_nav_stack(cb, map_dir):
    stack = [str(map_dir), str(map_dir / "algorithms"), str(map_dir / "algorithms" / "easy")]
    assert cb("on_navigate_back", 1, stack) == (stack[1], stack[:2])
    assert cb("on_navigate_back", 1, stack[:1]) == (NU, NU)


# --- positions -------------------------------------------------------------------


def test_save_positions_keeps_other_node_metadata(cb, map_dir):
    svc = MapService(map_dir)
    svc.save_node_type("pito", "exercise")
    status = cb("on_save_positions", {"pito": {"x": 1.5, "y": 2.5}}, str(map_dir))
    assert status == "Positions saved (1 nodes)."
    assert svc.read_node_positions()["pito"] == {"x": 1.5, "y": 2.5}
    assert svc.read_node_type("pito") == "exercise"


def test_save_positions_ignores_empty(cb, map_dir):
    assert cb("on_save_positions", {}, str(map_dir)) is NU


def test_load_positions(cb, map_dir):
    positions, status = cb("on_load_positions", 1, str(map_dir))
    assert status == f"Positions loaded ({len(positions)} nodes)."
    assert positions["deep-learning"] == {"x": 27.5, "y": 27.5}


def test_load_positions_when_none_saved(cb, map_dir):
    MapService(map_dir).add_concept("leaf")
    (map_dir / "leaf" / "graph.json").write_text('{"edges": []}')
    assert cb("on_load_positions", 1, str(map_dir / "leaf")) == (NU, "No saved positions found.")


# --- undo button -----------------------------------------------------------------


@pytest.mark.parametrize("stack, dimmed", [(None, True), ([], True), ([{"type": "add_node"}], False)])
def test_undo_button_dimmed_when_stack_empty(cb, stack, dimmed):
    assert (cb("update_undo_btn", stack).get("opacity") == "0.35") is dimmed
