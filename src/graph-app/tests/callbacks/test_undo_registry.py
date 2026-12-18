"""data/undo.py: command types, their builders and inverses stay in lockstep."""

import pytest

from graph_app.data import undo
from test_undo_roundtrip import ACTIONS


def test_every_registered_command_type_has_a_round_trip_case():
    assert {expected for *_, expected in ACTIONS.values()} == undo.command_types()


def test_builder_requires_the_fields_its_inverse_reads():
    with pytest.raises(TypeError, match=r"'rename' missing fields: \['new_id', 'pre_graph_raw'\]"):
        undo.rename(map_root="/m", description="d", old_id="a")


def test_builder_returns_plain_json_dict():
    cmd = undo.create_submap(map_root="/m", description="d", node_id="n")
    assert cmd == {"type": "create_submap", "map_root": "/m", "description": "d", "node_id": "n"}


def test_unknown_command_type_is_an_error_not_a_silent_no_op():
    with pytest.raises(ValueError, match="no inverse registered for undo command type 'teleport'"):
        undo.apply_inverse({"type": "teleport", "map_root": "/m", "description": "d"})
