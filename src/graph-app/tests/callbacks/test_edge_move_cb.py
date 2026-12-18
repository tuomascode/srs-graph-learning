"""edge_cb (add / remove / flip edges) and move_cb (move nodes up / into a sub-map)."""

import json

import dash
import pytest

from cb_harness import fs_snapshot
from graph_app import ui_styles as uis
from graph_app.data.service import MapService

NU = dash.no_update
STATUS = "status.children"
UNDO = "undo-stack.data"
DL_ALG = {"source": "deep-learning", "target": "algorithms"}


def _sel(*ids):
    return [{"id": i} for i in ids]


def _edges(root):
    return [(e["source"], e["target"]) for e in json.loads((root / "graph.json").read_text()).get("edges", [])]


# --- add edge --------------------------------------------------------------------


def test_add_edge_in_selection_order(cb, map_dir):
    out = cb.outputs("on_add_edge", 1, _sel("pito", "algorithms"), str(map_dir), [], 0)
    assert out[STATUS] == "Connected."
    assert ("pito", "algorithms") in _edges(map_dir)
    assert out["toolbar-counts.children"].endswith("2 edges")


@pytest.mark.parametrize("selected, message", [
    (None, "Select exactly two concepts, then Add edge (or press e)."),
    (_sel("pito"), "Select two concepts (right-click to multi-select), then Add edge."),
    (_sel("pito", "algorithms", "deep-learning"), "Pick exactly two nodes — you have 3 selected (right-click to adjust)."),
    (_sel("pito", "pito"), "Could not read two distinct nodes."),
    (_sel("pito", "algorithms/easy"), "Navigate into the sub-map to edit expanded nodes."),
    (_sel("deep-learning", "algorithms"), "That connection already exists."),
    (_sel("algorithms", "deep-learning"), "That connection already exists."),  # either direction
])
def test_add_edge_rejected(cb, map_dir, selected, message):
    before = fs_snapshot(map_dir)
    out = cb.outputs("on_add_edge", 1, selected, str(map_dir), [], 0)
    assert out[STATUS] == message
    assert out[UNDO] is NU
    assert fs_snapshot(map_dir) == before


# --- remove edges ----------------------------------------------------------------


def test_remove_edge(cb, map_dir):
    out = cb.outputs("on_remove_edges", 1, [DL_ALG], str(map_dir), [], 0)
    assert out[STATUS] == "Removed selected edge(s)."
    assert _edges(map_dir) == []


def test_remove_edge_matches_either_direction(cb, map_dir):
    cb("on_remove_edges", 1, [{"source": "algorithms", "target": "deep-learning"}], str(map_dir), [], 0)
    assert _edges(map_dir) == []


def test_remove_edge_keeps_the_others(cb, map_dir):
    cb("on_add_edge", 1, _sel("pito", "algorithms"), str(map_dir), [], 0)
    cb("on_remove_edges", 1, [DL_ALG], str(map_dir), [], 0)
    assert _edges(map_dir) == [("pito", "algorithms")]


def test_remove_expanded_edge_rejected(cb, map_dir):
    out = cb.outputs("on_remove_edges", 1, [{"source": "algorithms/hard", "target": "algorithms/easy"}], str(map_dir), [], 0)
    assert out[STATUS] == "Navigate into the sub-map to edit expanded nodes."
    assert _edges(map_dir) == [("deep-learning", "algorithms")]


def test_remove_without_selection_is_inert(cb, map_dir):
    assert cb("on_remove_edges", 1, [], str(map_dir), [], 0) == (NU,) * 4


# --- flip edge -------------------------------------------------------------------


def test_flip_edge_reverses_direction_and_keeps_label(cb, map_dir):
    svc = MapService(map_dir)
    svc.save_edges([{**DL_ALG, "label": "uses"}])
    out = cb.outputs("on_flip_edge", 1, [DL_ALG], None, str(map_dir), [], 0)
    assert out[STATUS] == "Flipped edge direction."
    assert json.loads((map_dir / "graph.json").read_text())["edges"] == [
        {"source": "algorithms", "target": "deep-learning", "label": "uses"}]
    assert out["pending-edge-select.data"] == [["algorithms", "deep-learning"]]


def test_consecutive_flip_uses_pending_pairs_when_selection_was_cleared(cb, map_dir):
    pending = cb.outputs("on_flip_edge", 1, [DL_ALG], None, str(map_dir), [], 0)["pending-edge-select.data"]
    cb("on_flip_edge", 2, [], pending, str(map_dir), [], 0)
    assert _edges(map_dir) == [("deep-learning", "algorithms")]


def test_flip_unknown_edge(cb, map_dir):
    out = cb.outputs("on_flip_edge", 1, [{"source": "pito", "target": "algorithms"}], None, str(map_dir), [], 0)
    assert out[STATUS] == "No matching edge to flip."
    assert out[UNDO] is NU


def test_flip_expanded_edge_rejected(cb, map_dir):
    out = cb.outputs("on_flip_edge", 1, [{"source": "algorithms/hard", "target": "algorithms/easy"}], None, str(map_dir), [], 0)
    assert out[STATUS] == "Navigate into the sub-map to edit expanded nodes."


def test_flip_with_nothing_selected_or_pending_is_inert(cb, map_dir):
    assert cb("on_flip_edge", 1, [], None, str(map_dir), [], 0) == (NU,) * 5


def test_new_edge_selection_clears_pending_pairs(cb):
    assert cb("on_edge_selection_changed", [DL_ALG]) is None
    assert cb("on_edge_selection_changed", []) is NU


# --- move section ----------------------------------------------------------------


def test_move_section_hidden_without_selection(cb, map_dir):
    assert cb("update_move_section", None, [str(map_dir)], str(map_dir)) == (
        uis.MOVE_SECTION_HIDDEN, uis.MOVE_UP_BTN_HIDDEN, [])


def test_move_section_offers_unselected_nodes_as_targets(cb, map_dir):
    style, up, options = cb("update_move_section", _sel("pito"), [str(map_dir)], str(map_dir))
    assert style == uis.MOVE_SECTION_VISIBLE
    assert up == uis.MOVE_UP_BTN_HIDDEN  # at the top-level map
    assert sorted(o["value"] for o in options) == ["algorithms", "deep-learning"]


def test_move_up_button_shown_inside_a_submap(cb, map_dir):
    sub = map_dir / "algorithms"
    assert cb("update_move_section", _sel("easy"), [str(map_dir), str(sub)], str(sub))[1] == uis.MOVE_UP_BTN_VISIBLE


# --- move up / into --------------------------------------------------------------


def test_move_up_to_parent_map(cb, map_dir):
    sub = map_dir / "algorithms"
    out = cb.outputs("on_move_up", 1, _sel("easy"), str(sub), [str(map_dir), str(sub)], [], 0)
    assert out[STATUS] == "Moved 1 node(s) up to parent map."
    assert (map_dir / "easy").is_dir() and not (sub / "easy").exists()
    assert ("hard", "easy") not in _edges(sub)


@pytest.mark.parametrize("selected, nav, message", [
    (_sel("easy"), "top", "Cannot move up — already at root."),
    (None, "sub", "Cannot move up — already at root."),
    (_sel("easy/depth"), "sub", "Navigate into the sub-map to edit expanded nodes."),
])
def test_move_up_rejected(cb, map_dir, selected, nav, message):
    sub = map_dir / "algorithms"
    stack = [str(map_dir)] if nav == "top" else [str(map_dir), str(sub)]
    out = cb.outputs("on_move_up", 1, selected, str(sub), stack, [], 0)
    assert out[STATUS] == message


def test_move_up_slug_conflict(cb, map_dir):
    MapService(map_dir).add_concept("easy")
    sub = map_dir / "algorithms"
    out = cb.outputs("on_move_up", 1, _sel("easy"), str(sub), [str(map_dir), str(sub)], [], 0)
    assert out[STATUS] == "Move failed — check for slug conflicts."
    assert (sub / "easy").is_dir()


def test_move_into_submap_drops_edges_to_outside(cb, map_dir):
    out = cb.outputs("on_move_into", 1, _sel("deep-learning"), "pito", str(map_dir), [], 0)
    assert out[STATUS] == "Moved 1 node(s) into «pito»."
    assert (map_dir / "pito" / "deep-learning").is_dir()
    assert _edges(map_dir) == []
    assert out["move-into-target.value"] is None


@pytest.mark.parametrize("selected, target, message", [
    (None, "pito", "Select nodes and a target node."),
    (_sel("pito"), None, "Select nodes and a target node."),
    (_sel("algorithms/easy"), "pito", "Navigate into the sub-map to edit expanded nodes."),
    (_sel("pito"), "algorithms/easy", "Navigate into the sub-map to edit expanded nodes."),
    (_sel("pito"), "pito", "Move failed — check for slug conflicts."),
    (_sel("pito"), "missing", "Move failed — check for slug conflicts."),
])
def test_move_into_rejected(cb, map_dir, selected, target, message):
    before = fs_snapshot(map_dir)
    out = cb.outputs("on_move_into", 1, selected, target, str(map_dir), [], 0)
    assert out[STATUS] == message
    assert fs_snapshot(map_dir) == before
