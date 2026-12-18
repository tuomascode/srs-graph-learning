"""Canary + self-tests for the callback harness in cb_harness.py."""

import dash
import pytest

from cb_harness import fs_snapshot, server_callbacks


def test_canary_all_server_callbacks_reachable_by_unique_name(app):
    # 60 server-side + 6 clientside callbacks as of 2026-10-28. If this count
    # changes because callbacks were added/removed, update it; if it drops to
    # 0, a Dash upgrade changed callback_map/__wrapped__ — fix cb_harness.py.
    entries = server_callbacks(app)
    assert len(entries) == 60
    assert len(app.callback_map) - len(entries) == 6


def test_cb_runs_original_function(cb, map_dir):
    assert cb("sync_rename_field", [{"id": "algorithms"}]) == "algorithms"


def test_cb_rejects_wrong_output_arity(app, cb):
    entry = server_callbacks(app)["on_cancel_node_type_dialog"]
    real = entry["callback"].__wrapped__
    entry["output"] = [entry["output"], entry["output"]]  # pretend it declares two outputs
    try:
        with pytest.raises(AssertionError, match="declares 2 outputs"):
            cb("on_cancel_node_type_dialog", 1)
    finally:
        entry["output"] = entry["output"][0]
    assert entry["callback"].__wrapped__ is real


def test_cb_allows_whole_no_update_for_multi_output(cb):
    # a multi-output callback may return dash.no_update for all outputs at once
    assert cb("on_open_node_type_dialog", 0) == (dash.no_update,) * 5


def test_cb_triggered_sets_callback_context(cb):
    assert cb("on_pick_node_type", 0, 1, triggered="btn-node-type-exercise.n_clicks")[0] == "exercise"
    assert cb("on_pick_node_type", 1, 0, triggered="btn-node-type-content.n_clicks")[0] == "content"


def test_fs_snapshot_detects_change_and_ignores_locks(map_dir):
    before = fs_snapshot(map_dir)
    (map_dir / "graph.lock").write_text("x")
    assert fs_snapshot(map_dir) == before
    (map_dir / "graph.json").write_text("{}")
    assert fs_snapshot(map_dir) != before
