"""editor_cb: the full-page exercise editor (open/close, pick/cycle exercise,
load/save/delete, exercise images). Helper-level tests live in tests/test_editor_cb.py."""

import base64

import dash
import pytest

from graph_app.data.service import MapService

NU = dash.no_update
EDITOR_STATUS = "editor-status.children"
PNG = b"\x89PNG\r\n\x1a\nfake"
PNG_URI = "data:image/png;base64," + base64.b64encode(PNG).decode()


@pytest.fixture
def exercises(map_dir):
    """Two exercise nodes (ex-a, ex-b) next to the existing content nodes."""
    svc = MapService(map_dir)
    for nid in ("ex-a", "ex-b"):
        svc.add_concept(nid)
        svc.save_node_type(nid, "exercise")
        svc.write_index_body(nid, f"# Task\n{nid} task\n\n# Answer\n{nid} answer")
    return ["ex-a", "ex-b"]


def _opts(ids):
    return [{"label": i, "value": i} for i in ids]


# --- open / close / pick ---------------------------------------------------------


@pytest.mark.parametrize("trigger, display", [("btn-editor-open.n_clicks", "flex"), ("btn-editor-close.n_clicks", "none")])
def test_toggle_editor(cb, trigger, display):
    assert cb("toggle_editor", 1, 1, triggered=trigger)["display"] == display


def test_dropdown_lists_only_exercise_nodes(cb, map_dir, exercises):
    assert cb("populate_editor_node_dd", 1, None, str(map_dir))[0] == _opts(exercises)


def test_opening_presets_selected_exercise_node_with_its_options(cb, map_dir, exercises):
    assert cb("populate_editor_node_dd", 1, [{"id": "ex-b"}], str(map_dir)) == (_opts(exercises), "ex-b")
    assert cb("populate_editor_node_dd", 1, [{"id": "pito"}], str(map_dir)) == (_opts(exercises), NU)
    assert cb("populate_editor_node_dd", 1, None, str(map_dir)) == (_opts(exercises), NU)


def test_new_exercise_node_opens_the_editor_on_it(cb, map_dir, exercises):
    out = cb.outputs("open_editor_for_new_exercise", "ex-b", str(map_dir))
    assert out["editor-page.style"]["display"] == "flex"
    assert out["editor-node-dd.options"] == _opts(exercises)
    assert out["editor-node-dd.value"] == "ex-b"
    assert cb("open_editor_for_new_exercise", None, str(map_dir)) == (NU, NU, NU)


@pytest.mark.parametrize("trigger, current, expected", [
    ("btn-editor-ex-next.n_clicks", "a", "b"),
    ("btn-editor-ex-next.n_clicks", "c", "a"),   # wraps forward
    ("btn-editor-ex-prev.n_clicks", "a", "c"),   # wraps backward
    ("btn-editor-ex-prev.n_clicks", "b", "a"),
    ("btn-editor-ex-next.n_clicks", "gone", "b"),  # unknown current → treated as first
])
def test_cycle_exercise(cb, trigger, current, expected):
    assert cb("cycle_exercise", 1, 1, _opts(["a", "b", "c"]), current, triggered=trigger) == expected


def test_cycle_exercise_without_options(cb):
    assert cb("cycle_exercise", 1, 0, [], None, triggered="btn-editor-ex-next.n_clicks") is NU


# --- content ---------------------------------------------------------------------


def test_load_exercise_content_fills_textarea_and_preview(cb, map_dir, exercises):
    text, preview = cb("load_exercise_content", "ex-a", str(map_dir))
    assert "ex-a task" in text and preview == text
    assert cb("load_exercise_content", None, str(map_dir)) == ("", "")


def test_live_preview_mirrors_textarea(cb):
    assert cb("live_preview", "# hi") == "# hi"
    assert cb("live_preview", None) == ""


def test_save_exercise_writes_index_and_pushes_undo(cb, map_dir, exercises):
    out = cb.outputs("on_save_exercise", 1, "# Task\nnew", "ex-a", str(map_dir), [])
    assert out[EDITOR_STATUS] == "Saved «ex-a»."
    assert MapService(map_dir).read_index_body("ex-a") == "# Task\nnew"
    assert out["undo-stack.data"][-1]["old_content"].startswith("# Task\nex-a task")


def test_save_exercise_with_empty_textarea_writes_empty_body(cb, map_dir, exercises):
    cb("on_save_exercise", 1, None, "ex-a", str(map_dir), [])
    assert MapService(map_dir).read_index_body("ex-a") == ""


@pytest.mark.parametrize("args", [(0, "x", "ex-a"), (1, "x", None)])
def test_save_exercise_needs_click_and_node(cb, map_dir, exercises, args):
    assert cb("on_save_exercise", *args, str(map_dir), []) == (NU, NU)


def test_delete_exercise_moves_selection_to_next(cb, map_dir, exercises):
    out = cb.outputs("on_delete_exercise", 1, "ex-a", str(map_dir), [], 0)
    assert not (map_dir / "ex-a").exists()
    assert out["editor-node-dd.options"] == _opts(["ex-b"])
    assert out["editor-node-dd.value"] == "ex-b"
    assert out[EDITOR_STATUS] == "Deleted «ex-a»."


def test_delete_last_exercise_clears_selection(cb, map_dir, exercises):
    cb("on_delete_exercise", 1, "ex-a", str(map_dir), [], 0)
    out = cb.outputs("on_delete_exercise", 1, "ex-b", str(map_dir), [], 0)
    assert out["editor-node-dd.options"] == [] and out["editor-node-dd.value"] is None


def test_delete_missing_exercise(cb, map_dir):
    out = cb.outputs("on_delete_exercise", 1, "nope", str(map_dir), [], 0)
    assert out[EDITOR_STATUS] == "Node not found on disk."
    assert out["undo-stack.data"] is NU


# --- notebooks -------------------------------------------------------------------


def test_notebooks_listed_for_selected_exercise(cb, map_dir, exercises):
    assert cb("on_exercise_selected_notebooks", "ex-a", str(map_dir)) == []
    (map_dir / "ex-a" / "work.ipynb").write_text('{"cells": [], "metadata": {}, "nbformat": 4, "nbformat_minor": 5}')
    assert len(cb("on_exercise_selected_notebooks", "ex-a", str(map_dir))) == 1


# --- images ----------------------------------------------------------------------


def _paste(cb, map_dir, node_id="ex-a", img_type="task", content=PNG_URI):
    return cb.outputs("on_exercise_image_paste", {"node_id": node_id, "content": content, "img_type": img_type}, str(map_dir))


def test_paste_saves_numbered_image_and_selects_it(cb, map_dir, exercises):
    out = _paste(cb, map_dir)
    assert out[EDITOR_STATUS] == "Image saved: image-task-01.png"
    assert (map_dir / "ex-a" / "image-task-01.png").read_bytes() == PNG
    assert out["editor-image-dd.value"] == "image-task-01.png"
    out = _paste(cb, map_dir, img_type="answer")
    assert out["editor-image-dd.value"] == "image-answer-01.png"
    assert out["editor-image-type-dd.value"] == "answer"
    assert [o["value"] for o in out["editor-image-dd.options"]] == ["image-answer-01.png", "image-task-01.png"]


def test_paste_jpeg_gets_jpg_extension(cb, map_dir, exercises):
    out = _paste(cb, map_dir, content="data:image/jpeg;base64," + base64.b64encode(b"jpg").decode())
    assert out["editor-image-dd.value"] == "image-task-01.jpg"


@pytest.mark.parametrize("content", ["", "no-comma-here"])
def test_paste_ignores_malformed_data(cb, map_dir, exercises, content):
    assert all(v is NU for v in _paste(cb, map_dir, content=content).values())


def test_paste_reports_undecodable_base64(cb, map_dir, exercises):
    assert _paste(cb, map_dir, content="data:image/png;base64,abc")[EDITOR_STATUS] == \
        "Image paste failed: could not decode data."
    assert not list((map_dir / "ex-a").glob("image-*"))


def test_paste_of_junk_saves_no_empty_image(cb, map_dir, exercises):
    _paste(cb, map_dir, content="data:image/png;base64,@@@")
    assert all(p.stat().st_size > 0 for p in (map_dir / "ex-a").glob("image-*"))


def test_selecting_an_image_sets_its_type(cb):
    assert cb("on_editor_image_dd_changed", "image-answer-03.png") == "answer"
    assert cb("on_editor_image_dd_changed", "image-task-01.png") == "task"
    assert cb("on_editor_image_dd_changed", None) == "task"


def test_images_panel_follows_selected_exercise(cb, map_dir, exercises):
    _paste(cb, map_dir)
    opts, val, type_val, children = cb("on_exercise_selected_images", "ex-a", str(map_dir))
    assert val == "image-task-01.png" and type_val == "task" and len(children) == 1
    assert cb("on_exercise_selected_images", None, str(map_dir)) == ([], None, "task", [])


def test_delete_image(cb, map_dir, exercises):
    _paste(cb, map_dir)
    out = cb.outputs("on_exercise_image_delete", 1, "image-task-01.png", "ex-a", str(map_dir))
    assert out[EDITOR_STATUS] == "Deleted: image-task-01.png"
    assert not (map_dir / "ex-a" / "image-task-01.png").exists()
    assert out["editor-image-dd.options"] == []


def test_retype_image(cb, map_dir, exercises):
    _paste(cb, map_dir)
    out = cb.outputs("on_exercise_image_rename", 1, "answer", "image-task-01.png", "ex-a", str(map_dir))
    assert out[EDITOR_STATUS] == "Renamed to: image-answer-01.png"
    assert (map_dir / "ex-a" / "image-answer-01.png").read_bytes() == PNG
    assert out["editor-image-dd.value"] == "image-answer-01.png"


def test_retype_unparseable_image_reports_error(cb, map_dir, exercises):
    (map_dir / "ex-a" / "photo.png").write_bytes(PNG)
    out = cb.outputs("on_exercise_image_rename", 1, "answer", "photo.png", "ex-a", str(map_dir))
    assert out[EDITOR_STATUS] == "Cannot parse exercise image filename: 'photo.png'"


def test_retype_image_never_overwrites_another_image(cb, map_dir, exercises):
    _paste(cb, map_dir, img_type="task")
    _paste(cb, map_dir, img_type="answer", content="data:image/png;base64," + base64.b64encode(b"answer").decode())
    out = cb.outputs("on_exercise_image_rename", 1, "answer", "image-task-01.png", "ex-a", str(map_dir))
    assert out[EDITOR_STATUS] == "image-answer-01.png already exists."
    contents = sorted(p.read_bytes() for p in (map_dir / "ex-a").glob("image-*"))
    assert contents == sorted([PNG, b"answer"])
