"""node_cb: add/delete/rename nodes, node type, sub-map create/open/group, review toggle."""

import json

import dash
import pytest

from graph_app import ui_styles as uis
from graph_app.data.service import MapService

NU = dash.no_update
STATUS = "status.children"
UNDO = "undo-stack.data"
EXPANDED = [{"id": "algorithms/easy"}]

def _sel(*ids):
    return [{"id": i} for i in ids]


def _graph(root):
    return json.loads((root / "graph.json").read_text())


# --- node type -----------------------------------------------------------------


def test_node_type_dropdown_follows_selection(cb, map_dir):
    MapService(map_dir).save_node_type("pito", "exercise")
    assert cb("on_node_selected_set_type", _sel("pito"), str(map_dir)) == "exercise"
    assert cb("on_node_selected_set_type", _sel("algorithms"), str(map_dir)) == "content"


@pytest.mark.parametrize("selected", [None, [], _sel("pito", "algorithms"), EXPANDED])
def test_node_type_dropdown_defaults_to_content(cb, map_dir, selected):
    assert cb("on_node_selected_set_type", selected, str(map_dir)) == "content"


def test_node_type_change_is_saved(cb, map_dir):
    status = cb("on_node_type_change", "exercise", _sel("pito"), str(map_dir))
    assert status == "Node type set to «exercise» for «pito»."
    assert MapService(map_dir).read_node_type("pito") == "exercise"


@pytest.mark.parametrize("selected", [None, _sel("pito", "algorithms"), EXPANDED])
def test_node_type_change_ignored_without_single_top_level_node(cb, map_dir, selected):
    before = (map_dir / "graph.json").read_bytes()
    assert cb("on_node_type_change", "exercise", selected, str(map_dir)) is NU
    assert (map_dir / "graph.json").read_bytes() == before


@pytest.mark.parametrize("clicked, expected", [
    ("btn-node-type-exercise.n_clicks", "exercise"),
    ("btn-node-type-content.n_clicks", "content"),
])
def test_pick_node_type_in_dialog(cb, clicked, expected):
    assert cb("on_pick_node_type", 1, 1, triggered=clicked)[0] == expected


# --- action buttons ------------------------------------------------------------


def _buttons(cb, map_dir, selected):
    out = cb.outputs("update_node_action_btns", selected, str(map_dir))
    return (out["btn-open-submap.style"], out["btn-create-submap.style"], out["btn-mark-complete.style"],
            out["btn-mark-complete.children"], out["btn-group-submap.style"])


def test_buttons_for_node_with_submap_in_review(cb, map_dir):
    assert _buttons(cb, map_dir, _sel("pito")) == (
        uis.SUBMAP_BTN_VISIBLE, uis.CREATE_SUBMAP_BTN_HIDDEN, uis.MARK_COMPLETE_BTN_ACTIVE, "✓ In review", uis.GROUP_SUBMAP_BTN_HIDDEN)


def test_buttons_for_node_with_submap_not_in_review(cb, map_dir):
    assert _buttons(cb, map_dir, _sel("algorithms")) == (
        uis.SUBMAP_BTN_VISIBLE, uis.CREATE_SUBMAP_BTN_HIDDEN, uis.MARK_COMPLETE_BTN_INACTIVE, "Add to review", uis.GROUP_SUBMAP_BTN_HIDDEN)


def test_buttons_for_leaf_node_offer_create_submap(cb, map_dir):
    MapService(map_dir).add_concept("leaf")
    assert _buttons(cb, map_dir, _sel("leaf")) == (
        uis.SUBMAP_BTN_HIDDEN, uis.CREATE_SUBMAP_BTN_VISIBLE, uis.MARK_COMPLETE_BTN_HIDDEN, "Add to review", uis.GROUP_SUBMAP_BTN_HIDDEN)


def test_buttons_for_several_top_level_nodes_offer_grouping(cb, map_dir):
    assert _buttons(cb, map_dir, _sel("pito", "algorithms"))[4] == uis.GROUP_SUBMAP_BTN_VISIBLE


@pytest.mark.parametrize("selected", [None, [], _sel("pito", "algorithms/easy"), _sel("missing-node")])
def test_buttons_all_hidden_otherwise(cb, map_dir, selected):
    assert _buttons(cb, map_dir, selected) == (
        uis.SUBMAP_BTN_HIDDEN, uis.CREATE_SUBMAP_BTN_HIDDEN, uis.MARK_COMPLETE_BTN_HIDDEN, "Add to review", uis.GROUP_SUBMAP_BTN_HIDDEN)


# --- rename --------------------------------------------------------------------


def _rename(cb, map_dir, label, selected=None):
    return cb.outputs("on_rename_node", 1, None, label, selected if selected is not None else _sel("pito"), str(map_dir), [], 0)


def test_rename_field_mirrors_single_selection(cb):
    assert cb("sync_rename_field", _sel("pito")) == "pito"
    assert cb("sync_rename_field", _sel("pito", "algorithms")) == ""


def test_rename_slugifies_and_moves_dir(cb, map_dir):
    out = _rename(cb, map_dir, "Pito Two")
    assert out[STATUS] == "Renamed to «pito-two»."
    assert (map_dir / "pito-two").is_dir() and not (map_dir / "pito").exists()
    assert out[UNDO][-1]["type"] == "rename"
    assert any(e["data"]["id"] == "pito-two" for e in out["cyto.elements"] if "source" not in e["data"])


@pytest.mark.parametrize("label, selected, message", [
    ("x", _sel("pito", "algorithms"), "Select exactly one node to rename."),
    ("x", [{}], "Could not read node id."),
    ("x", EXPANDED, "Navigate into the sub-map to edit expanded nodes."),
    ("   ", None, "Enter a new slug."),
    ("!!!", None, "Invalid name — use lowercase letters, numbers, hyphens."),
    ("algorithms", None, "Could not rename — «algorithms» may already exist."),
])
def test_rename_rejected(cb, map_dir, label, selected, message):
    out = _rename(cb, map_dir, label, selected)
    assert out[STATUS] == message
    assert out[UNDO] is NU
    assert (map_dir / "pito").is_dir()


# --- add node ------------------------------------------------------------------


def test_open_node_type_dialog_resets_to_content(cb):
    out = cb.outputs("on_open_node_type_dialog", 1)
    assert out["node-type-dialog.style"]["display"] == "flex"
    assert out["node-type-dialog-state.data"] == "content"
    assert out["new-node-name.value"] == ""


def test_cancel_node_type_dialog_hides_it(cb):
    assert cb("on_cancel_node_type_dialog", 1) == {"display": "none"}
    assert cb("on_cancel_node_type_dialog", 0) is NU


def test_add_content_node(cb, map_dir):
    out = cb.outputs("on_add_node", 1, None, "New Idea", str(map_dir), [], 0, "content")
    assert out[STATUS] == "Added «New Idea»."
    assert (map_dir / "new-idea" / "index.md").is_file()
    assert out["new-node-name.value"] == ""
    assert out["node-type-dialog.style"] == {"display": "none"}
    assert out["pending-exercise-node.data"] is NU
    assert MapService(map_dir).read_node_type("new-idea") == "content"


def test_add_exercise_node_opens_it_in_the_editor(cb, map_dir):
    out = cb.outputs("on_add_node", 1, None, "Drill", str(map_dir), [], 0, "exercise")
    assert out["pending-exercise-node.data"] == "drill"
    assert MapService(map_dir).read_node_type("drill") == "exercise"


def test_add_node_by_pressing_enter(cb, map_dir):
    out = cb.outputs("on_add_node", None, 1, "Via Enter", str(map_dir), [], 0, None)
    assert (map_dir / "via-enter").is_dir()
    assert out[UNDO][-1]["type"] == "add_node"


@pytest.mark.parametrize("name", ["", "   ", None, "!!!"])
def test_add_node_needs_a_name(cb, map_dir, name):
    before = sorted(p.name for p in map_dir.iterdir())
    out = cb.outputs("on_add_node", 1, None, name, str(map_dir), [], 0, "content")
    assert out[STATUS] == "Enter a name for the new node."
    assert out[UNDO] is NU
    assert sorted(p.name for p in map_dir.iterdir()) == before


# --- delete --------------------------------------------------------------------


def test_delete_node_removes_dir_and_its_edges(cb, map_dir):
    out = cb.outputs("on_delete_node", 1, _sel("algorithms"), str(map_dir), [], 0)
    assert out[STATUS] == "Node removed."
    assert not (map_dir / "algorithms").exists()
    assert _graph(map_dir)["edges"] == []


@pytest.mark.parametrize("selected, message", [
    (None, "Select exactly one node to delete."),
    (_sel("pito", "algorithms"), "Select exactly one node to delete."),
    ([{}], "Could not read node id."),
    (EXPANDED, "Navigate into the sub-map to edit expanded nodes."),
    (_sel("missing-node"), "Node not found on disk."),
])
def test_delete_node_rejected(cb, map_dir, selected, message):
    out = cb.outputs("on_delete_node", 1, selected, str(map_dir), [], 0)
    assert out[STATUS] == message
    assert out[UNDO] is NU


# --- sub-maps ------------------------------------------------------------------


def test_create_submap_on_leaf(cb, map_dir):
    MapService(map_dir).add_concept("leaf")
    out = cb.outputs("on_create_submap", 1, _sel("leaf"), str(map_dir), [])
    assert (map_dir / "leaf" / "graph.json").is_file()
    assert out["btn-open-submap.style"] == uis.SUBMAP_BTN_VISIBLE
    assert out["btn-create-submap.style"] == uis.CREATE_SUBMAP_BTN_HIDDEN
    assert out[UNDO][-1]["type"] == "create_submap"


def test_create_submap_fails_when_one_exists(cb, map_dir):
    out = cb.outputs("on_create_submap", 1, _sel("pito"), str(map_dir), [])
    assert out[STATUS] == "Could not create sub-map."
    assert out[UNDO] is NU


def test_open_submap_pushes_nav_stack(cb, map_dir):
    out = cb.outputs("on_open_submap", 1, _sel("algorithms"), str(map_dir), [str(map_dir)])
    assert out["map-root.data"] == str(map_dir / "algorithms")
    assert out["nav-stack.data"] == [str(map_dir), str(map_dir / "algorithms")]


def test_open_submap_with_empty_nav_stack_starts_from_current_root(cb, map_dir):
    out = cb.outputs("on_open_submap", 1, _sel("algorithms"), str(map_dir), None)
    assert out["nav-stack.data"] == [str(map_dir), str(map_dir / "algorithms")]


@pytest.mark.parametrize("selected, message", [
    (_sel("pito", "algorithms"), "Select exactly one node to open its sub-map."),
    (None, "Select exactly one node to open its sub-map."),
    (_sel("missing-node"), "Node has no sub-map."),
])
def test_open_submap_rejected(cb, map_dir, selected, message):
    out = cb.outputs("on_open_submap", 1, selected, str(map_dir), [str(map_dir)])
    assert out[STATUS] == message
    assert out["map-root.data"] is NU


def test_group_dialog_suggests_free_name(cb, map_dir):
    out = cb.outputs("on_open_group_submap_dialog", 1, _sel("pito", "algorithms"), str(map_dir))
    assert out["submap-dialog-input.value"] == "pito-submap"
    assert out["submap-dialog-state.data"] == {"node_ids": ["pito", "algorithms"]}
    assert out["submap-dialog-title.children"] == "Create sub-map from 2 selected nodes"
    (map_dir / "pito-submap").mkdir()
    (map_dir / "pito-submap-1").mkdir()
    out = cb.outputs("on_open_group_submap_dialog", 1, _sel("pito", "algorithms"), str(map_dir))
    assert out["submap-dialog-input.value"] == "pito-submap-2"


def test_group_dialog_ignores_expanded_nodes(cb, map_dir):
    out = cb.outputs("on_open_group_submap_dialog", 1, _sel("pito", "algorithms/easy"), str(map_dir))
    assert out["submap-dialog.style"] is NU


def test_group_confirm_moves_nodes_into_container(cb, map_dir):
    out = cb.outputs("on_group_submap_confirm", 1, None, "Learning Stuff",
                     {"node_ids": ["algorithms", "deep-learning"]}, str(map_dir), [], 0)
    assert out[STATUS] == "Created sub-map «learning-stuff» from 2 nodes."
    assert (map_dir / "learning-stuff" / "algorithms").is_dir()
    assert out["submap-dialog.style"] == {"display": "none"}


@pytest.mark.parametrize("name, state, message", [
    ("x", None, "No nodes selected."),
    ("   ", {"node_ids": ["algorithms", "deep-learning"]}, "Enter a container node name."),
    ("pito", {"node_ids": ["algorithms", "deep-learning"]}, "Name «pito» already exists."),
    ("grp", {"node_ids": ["pito", "algorithms"]},
     "Selected nodes are connected to unselected node(s): deep-learning. Remove these edges first."),
])
def test_group_confirm_rejected(cb, map_dir, name, state, message):
    out = cb.outputs("on_group_submap_confirm", 1, None, name, state, str(map_dir), [], 0)
    assert out["submap-dialog-status.children"] == message
    assert out[UNDO] is NU


def test_group_dialog_cancel(cb):
    assert cb("on_group_submap_cancel", 1) == {"display": "none"}


# --- review toggle -------------------------------------------------------------


def test_mark_complete_toggles_learning_complete(cb, map_dir):
    out = cb.outputs("on_mark_complete", 1, _sel("algorithms"), str(map_dir))
    assert out["btn-mark-complete.children"] == "✓ In review"
    assert out[STATUS] == "«algorithms» added to flash-card review."
    assert _graph(map_dir / "algorithms")["learningComplete"] is True
    out = cb.outputs("on_mark_complete", 1, _sel("algorithms"), str(map_dir))
    assert out["btn-mark-complete.style"] == uis.MARK_COMPLETE_BTN_INACTIVE
    assert out[STATUS] == "«algorithms» removed from flash-card review."
    assert not _graph(map_dir / "algorithms").get("learningComplete")


@pytest.mark.parametrize("selected, message", [
    (EXPANDED, "Select a top-level node with a sub-map."),
    (_sel("leaf"), "Node has no sub-map."),
])
def test_mark_complete_rejected(cb, map_dir, selected, message):
    MapService(map_dir).add_concept("leaf")
    assert cb.outputs("on_mark_complete", 1, selected, str(map_dir))[STATUS] == message


# --- inert without a click -------------------------------------------------------


@pytest.mark.parametrize("name, args", [
    ("on_add_node", (None, None, "x", "{root}", [], 0, "content")),
    ("on_delete_node", (0, _sel("pito"), "{root}", [], 0)),
    ("on_create_submap", (0, _sel("pito"), "{root}", [])),
    ("on_open_submap", (0, _sel("pito"), "{root}", [])),
    ("on_group_submap_confirm", (0, None, "x", {"node_ids": ["a", "b"]}, "{root}", [], 0)),
    ("on_mark_complete", (0, _sel("pito"), "{root}")),
])
def test_no_click_changes_nothing(cb, map_dir, name, args):
    from cb_harness import fs_snapshot
    before = fs_snapshot(map_dir)
    args = tuple(str(map_dir) if a == "{root}" else a for a in args)
    result = cb(name, *args)
    values = result if isinstance(result, tuple) else (result,)
    assert all(v is NU for v in values)
    assert fs_snapshot(map_dir) == before
