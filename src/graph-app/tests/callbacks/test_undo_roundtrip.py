"""Every action that pushes an undo command must be fully reversed by on_undo.

Each case: snapshot the map → run the action's callback → the map changed and
one command of the expected type was pushed → run on_undo with that stack →
the map is byte-identical to the snapshot and the stack is empty again.
"""

from pathlib import Path

import pytest

from cb_harness import fs_snapshot
from graph_app.data.service import MapService

UNDO = "undo-stack.data"


def _add_leaf(root: Path, node_id: str, node_type: str = "content") -> None:
    svc = MapService(root)
    svc.add_concept(node_id)
    if node_type != "content":
        svc.save_node_type(node_id, node_type)


def _add_connected_exercise(root: Path) -> None:
    _add_leaf(root, "an-exercise", "exercise")
    svc = MapService(root)
    svc.save_edges(svc.load_map_state()[1] + [{"source": "pito", "target": "an-exercise"}])


# name → (setup(map_dir) or None, callback name, args(map_dir, undo_stack), expected command type)
# Each case must change every graph.json its inverse restores (so nodes with
# edges are used), otherwise dropping that restore from the inverse goes unnoticed.
ACTIONS = {
    "add_node": (None, "on_add_node",
                 lambda m, s: (1, None, "brand-new", str(m), s, 0, "content"), "add_node"),
    "add_exercise_node": (None, "on_add_node",
                          lambda m, s: (1, None, "brand-new-ex", str(m), s, 0, "exercise"), "add_node"),
    "delete_node": (None, "on_delete_node",
                    lambda m, s: (1, [{"id": "algorithms"}], str(m), s, 0), "delete_node"),
    "delete_exercise": (_add_connected_exercise, "on_delete_exercise",
                        lambda m, s: (1, "an-exercise", str(m), s, 0), "delete_node"),
    "rename": (None, "on_rename_node",
               lambda m, s: (1, None, "renamed-dl", [{"id": "deep-learning"}], str(m), s, 0), "rename"),
    "add_edge": (None, "on_add_edge",
                 lambda m, s: (1, [{"id": "pito"}, {"id": "algorithms"}], str(m), s, 0), "add_edge"),
    "remove_edge": (None, "on_remove_edges",
                    lambda m, s: (1, [{"source": "deep-learning", "target": "algorithms"}], str(m), s, 0), "remove_edge"),
    "flip_edge": (None, "on_flip_edge",
                  lambda m, s: (1, [{"source": "deep-learning", "target": "algorithms"}], None, str(m), s, 0), "flip_edge"),
    "save_notes": (None, "on_save_meta",
                   lambda m, s: (1, "Rewritten notes.", [{"id": "pito"}], str(m), s, 0, False), "save_notes"),
    "save_exercise": (None, "on_save_exercise",
                      lambda m, s: (1, "# Task\nNew\n\n# Answer\nNew", "pito", str(m), s), "save_notes"),
    "create_submap": (lambda m: _add_leaf(m, "leaf"), "on_create_submap",
                      lambda m, s: (1, [{"id": "leaf"}], str(m), s), "create_submap"),
    "move_up": (None, "on_move_up",
                lambda m, s: (1, [{"id": "hard"}, {"id": "easy"}], str(m / "algorithms"), [str(m), str(m / "algorithms")], s, 0),
                "move_up"),
    "move_into": (None, "on_move_into",
                  lambda m, s: (1, [{"id": "deep-learning"}, {"id": "algorithms"}], "pito", str(m), s, 0), "move_into"),
    "group_submap": (None, "on_group_submap_confirm",
                     lambda m, s: (1, None, "grouped", {"node_ids": ["algorithms", "deep-learning"]}, str(m), s, 0), "group_submap"),
}

# Action name → "BUG: …" reason; marked strict xfail until fixed. (flip_edge was
# here until 2026-10-28.)
KNOWN_BUGS: dict[str, str] = {}


def _params():
    for name in ACTIONS:
        marks = [pytest.mark.xfail(strict=True, reason=KNOWN_BUGS[name])] if name in KNOWN_BUGS else []
        yield pytest.param(name, id=name, marks=marks)


def _run_action(cb, map_dir: Path, name: str, stack: list | None = None) -> list:
    setup, cb_name, args, expected_type = ACTIONS[name]
    out = cb.outputs(cb_name, *args(map_dir, stack or []))
    new_stack = out[UNDO]
    assert isinstance(new_stack, list) and new_stack, f"{name} pushed no undo command (status: {out.get('status.children')})"
    assert new_stack[-1]["type"] == expected_type
    return new_stack


@pytest.mark.parametrize("name", list(_params()))
def test_action_is_fully_undone(cb, map_dir, name):
    setup = ACTIONS[name][0]
    if setup:
        setup(map_dir)
    before = fs_snapshot(map_dir)

    stack = _run_action(cb, map_dir, name)
    assert len(stack) == 1
    assert fs_snapshot(map_dir) != before, f"{name} did not change anything on disk"

    out = cb.outputs("on_undo", 1, stack, 0)
    assert out[UNDO] == []
    assert out["status.children"].startswith("Undid:")
    assert fs_snapshot(map_dir) == before


def test_every_undo_command_type_is_covered():
    # Keep ACTIONS in sync with the command types the callbacks can push.
    produced = {
        "add_node", "delete_node", "rename", "add_edge", "remove_edge", "flip_edge",
        "save_notes", "create_submap", "move_up", "move_into", "group_submap",
    }
    assert {expected for *_, expected in ACTIONS.values()} == produced


def test_undo_is_last_in_first_out(cb, map_dir):
    before = fs_snapshot(map_dir)
    stack = _run_action(cb, map_dir, "rename")
    after_rename = fs_snapshot(map_dir)
    stack = _run_action(cb, map_dir, "add_edge", stack)
    assert [c["type"] for c in stack] == ["rename", "add_edge"]

    stack = cb.outputs("on_undo", 1, stack, 0)[UNDO]
    assert fs_snapshot(map_dir) == after_rename
    stack = cb.outputs("on_undo", 1, stack, 0)[UNDO]
    assert stack == []
    assert fs_snapshot(map_dir) == before


def test_undo_with_empty_stack_changes_nothing(cb, map_dir):
    before = fs_snapshot(map_dir)
    out = cb.outputs("on_undo", 1, [], 0)
    assert out["status.children"] == "Nothing to undo."
    assert out[UNDO] == []
    assert fs_snapshot(map_dir) == before
