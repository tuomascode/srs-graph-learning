"""notes_cb (notes field, file path, save, left preview panel) and image_cb
(node image paste / list / delete / rename)."""

import base64

import dash
import pytest

from graph_app import ui_styles as uis
from graph_app.data.service import MapService

NU = dash.no_update
STATUS = "status.children"
PNG = b"\x89PNG\r\n\x1a\nfake"
PNG_URI = "data:image/png;base64," + base64.b64encode(PNG).decode()
HIDDEN = {"display": "none"}


def _sel(*ids):
    return [{"id": i} for i in ids]


def _img_srcs(children):
    return [c.src for c in children]


# --- notes field / file path -----------------------------------------------------


def test_notes_field_shows_selected_node_body(cb, map_dir):
    MapService(map_dir).write_index_body("pito", "Pito notes")
    assert cb("sync_meta_fields", _sel("pito"), str(map_dir)) == "Pito notes"


def test_notes_field_reads_expanded_node_from_its_submap(cb, map_dir):
    MapService(map_dir / "algorithms").write_index_body("easy", "Easy notes")
    assert cb("sync_meta_fields", _sel("algorithms/easy"), str(map_dir)) == "Easy notes"


@pytest.mark.parametrize("selected", [None, [], _sel("pito", "algorithms"), [{}]])
def test_notes_field_empty_without_single_selection(cb, map_dir, selected):
    assert cb("sync_meta_fields", selected, str(map_dir)) == ""


def test_filepath_display(cb, map_dir):
    assert cb("sync_filepath_display", _sel("pito"), str(map_dir)) == str(map_dir / "pito" / "index.md")
    assert cb("sync_filepath_display", _sel("algorithms/easy"), str(map_dir)) == \
        str(map_dir / "algorithms" / "easy" / "index.md")
    assert cb("sync_filepath_display", None, str(map_dir)) == ""


# --- save notes ------------------------------------------------------------------


def test_save_notes_writes_body(cb, map_dir):
    out = cb.outputs("on_save_meta", 1, "New body", _sel("pito"), str(map_dir), [], 0, False)
    assert out[STATUS] == "Notes saved."
    assert MapService(map_dir).read_index_body("pito") == "New body"
    assert out["node-preview-md.children"] is NU  # panel closed → preview untouched


def test_save_notes_refreshes_open_preview_with_image_urls(cb, map_dir):
    out = cb.outputs("on_save_meta", 1, "![fig](fig.png)", _sel("pito"), str(map_dir), [], 0, True)
    assert out["node-preview-md.children"] == "![fig](/_images/pito/fig.png)"


@pytest.mark.parametrize("selected, message", [
    (None, "Select exactly one node to save notes."),
    (_sel("pito", "algorithms"), "Select exactly one node to save notes."),
    ([{}], "Could not read node id."),
    (_sel("algorithms/easy"), "Navigate into the sub-map to edit expanded nodes."),
])
def test_save_notes_rejected(cb, map_dir, selected, message):
    before = (map_dir / "pito" / "index.md").read_bytes()
    out = cb.outputs("on_save_meta", 1, "x", selected, str(map_dir), [], 0, False)
    assert out[STATUS] == message
    assert (map_dir / "pito" / "index.md").read_bytes() == before


# --- left preview panel ----------------------------------------------------------


def test_notes_panel_toggle(cb):
    assert cb("toggle_notes_panel", 1, False) is True
    assert cb("toggle_notes_panel", 1, True) is False
    assert cb("toggle_notes_panel", 1, None) is True


def test_left_panel_closed(cb, map_dir):
    out = cb.outputs("update_left_panel", False, _sel("pito"), str(map_dir))
    assert out["left-node-panel.style"] == HIDDEN
    assert out["node-preview-md.children"] is NU


def test_left_panel_shows_notes_title_and_images(cb, map_dir):
    svc = MapService(map_dir)
    svc.write_index_body("pito", "Body ![a](a.png)")
    svc.save_node_image("pito", PNG, "png")
    out = cb.outputs("update_left_panel", True, _sel("pito"), str(map_dir))
    assert out["left-node-panel.style"] == uis.left_panel_style()
    assert out["node-preview-md.children"] == "Body ![a](/_images/pito/a.png)"
    assert out["left-panel-title.children"] == "Pito"
    assert _img_srcs(out["node-images.children"]) == ["/_images/pito/image-001.png"]


def test_left_panel_inside_submap_uses_full_image_path(cb, map_dir):
    sub = map_dir / "algorithms"
    MapService(sub).save_node_image("easy", PNG, "png")
    out = cb.outputs("update_left_panel", True, _sel("easy"), str(sub))
    assert _img_srcs(out["node-images.children"]) == ["/_images/algorithms/easy/image-001.png"]


def test_left_panel_expanded_node_image_links(cb, map_dir):
    MapService(map_dir / "algorithms").write_index_body("easy", "![a](a.png)")
    out = cb.outputs("update_left_panel", True, _sel("algorithms/easy"), str(map_dir))
    assert out["node-preview-md.children"] == "![a](/_images/algorithms/easy/a.png)"


def test_left_panel_without_single_selection(cb, map_dir):
    out = cb.outputs("update_left_panel", True, _sel("pito", "algorithms"), str(map_dir))
    assert out["node-preview-md.children"] == "*Select a node to view its notes.*"
    assert out["node-images.children"] == []


def test_left_panel_node_without_notes(cb, map_dir):
    MapService(map_dir).write_index_body("pito", "")
    out = cb.outputs("update_left_panel", True, _sel("pito"), str(map_dir))
    assert out["node-preview-md.children"] == "*No notes yet.*"


def _panel_items(children):
    """Flatten panel children to ('img', src) / ('md', text) / ('label', text)."""
    out = []
    for c in children:
        if type(c).__name__ == "Img":
            out.append(("img", c.src))
        elif type(c).__name__ == "Markdown":
            out.append(("md", c.children))
        else:
            out.append(("label", c.children))
    return out


def test_left_panel_image_only_exercise_orders_task_before_answer(cb, map_dir):
    svc = MapService(map_dir)
    svc.write_index_body("pito", "")
    for t in ("answer", "task", "task"):
        svc.save_node_exercise_image("pito", t, PNG, "png")
    out = cb.outputs("update_left_panel", True, _sel("pito"), str(map_dir))
    assert out["node-preview-md.children"] == ""
    assert _panel_items(out["node-images.children"]) == [
        ("label", "Task images"),
        ("img", "/_images/pito/image-task-01.png"),
        ("img", "/_images/pito/image-task-02.png"),
        ("label", "Answer"),
        ("img", "/_images/pito/image-answer-01.png"),
    ]


def test_left_panel_exercise_text_split_around_images(cb, map_dir):
    svc = MapService(map_dir)
    svc.write_index_body("pito", "# Task\n\nSolve it.\n\n# answer\n\nIt is 42.")
    svc.save_node_exercise_image("pito", "task", PNG, "png")
    svc.save_node_exercise_image("pito", "answer", PNG, "png")
    svc.save_node_image("pito", PNG, "png")
    out = cb.outputs("update_left_panel", True, _sel("pito"), str(map_dir))
    assert out["node-preview-md.children"] == "# Task\n\nSolve it."
    assert _panel_items(out["node-images.children"]) == [
        ("label", "Task images"),
        ("img", "/_images/pito/image-task-01.png"),
        ("label", "Answer"),
        ("md", "It is 42."),
        ("img", "/_images/pito/image-answer-01.png"),
        ("img", "/_images/pito/image-001.png"),
    ]


def test_left_panel_exercise_without_answer_section(cb, map_dir):
    svc = MapService(map_dir)
    svc.write_index_body("pito", "Only a task.")
    svc.save_node_exercise_image("pito", "task", PNG, "png")
    out = cb.outputs("update_left_panel", True, _sel("pito"), str(map_dir))
    assert out["node-preview-md.children"] == "Only a task."
    assert _panel_items(out["node-images.children"]) == [
        ("label", "Task images"), ("img", "/_images/pito/image-task-01.png"),
    ]


def test_left_panel_expanded_exercise_node_images(cb, map_dir):
    MapService(map_dir / "algorithms").save_node_exercise_image("easy", "task", PNG, "png")
    out = cb.outputs("update_left_panel", True, _sel("algorithms/easy"), str(map_dir))
    assert ("img", "/_images/algorithms/easy/image-task-01.png") in _panel_items(out["node-images.children"])


def test_save_notes_refresh_splits_exercise_answer(cb, map_dir):
    MapService(map_dir).save_node_exercise_image("pito", "answer", PNG, "png")
    out = cb.outputs("on_save_meta", 1, "Q?\n# Answer\nA.", _sel("pito"), str(map_dir), [], 0, True)
    assert out["node-preview-md.children"] == "Q?"
    assert _panel_items(out["node-images.children"]) == [
        ("label", "Answer"), ("md", "A."), ("img", "/_images/pito/image-answer-01.png"),
    ]


def test_left_panel_notebooks(cb, map_dir):
    assert cb("update_left_panel_notebooks", False, _sel("pito"), str(map_dir)) is NU
    assert cb("update_left_panel_notebooks", True, None, str(map_dir)) == []
    (map_dir / "algorithms" / "easy" / "nb.ipynb").write_text("not json")
    children = cb("update_left_panel_notebooks", True, _sel("algorithms/easy"), str(map_dir))
    assert children[-1].children == "Could not load nb.ipynb (invalid JSON)."


# --- node images -----------------------------------------------------------------


def _paste(cb, map_dir, node_id="pito", content=PNG_URI, panel_open=False):
    return cb.outputs("on_image_paste", {"node_id": node_id, "content": content}, str(map_dir), panel_open)


def test_image_section_hidden_without_images(cb, map_dir):
    assert cb("on_node_selected_images", _sel("pito"), str(map_dir)) == (HIDDEN, [], None)
    assert cb("on_node_selected_images", _sel("algorithms/easy"), str(map_dir)) == (HIDDEN, [], None)


def test_paste_image_shows_manage_section(cb, map_dir):
    out = _paste(cb, map_dir, panel_open=True)
    assert out[STATUS] == "Image saved: image-001.png"
    assert (map_dir / "pito" / "image-001.png").read_bytes() == PNG
    assert out["image-manage-section.style"] != HIDDEN
    assert out["image-list-dd.value"] == "image-001.png"
    assert _img_srcs(out["node-images.children"]) == ["/_images/pito/image-001.png"]
    assert _paste(cb, map_dir)["image-list-dd.options"] == [
        {"label": f, "value": f} for f in ("image-001.png", "image-002.png")]


def test_paste_image_with_panel_closed_leaves_preview(cb, map_dir):
    out = _paste(cb, map_dir, panel_open=False)
    assert out["node-preview-md.children"] is NU and out["node-images.children"] is NU


@pytest.mark.parametrize("paste", [None, {"node_id": "", "content": PNG_URI}, {"node_id": "pito", "content": "nocomma"}])
def test_paste_ignores_incomplete_data(cb, map_dir, paste):
    assert all(v is NU for v in cb("on_image_paste", paste, str(map_dir), False))


@pytest.mark.parametrize("b64", ["abc", "@@@", ""])
def test_paste_reports_bad_base64(cb, map_dir, b64):
    assert _paste(cb, map_dir, content=f"data:image/png;base64,{b64}")[STATUS] == \
        "Image paste failed: could not decode data."
    assert not list((map_dir / "pito").glob("image-*"))


def test_delete_image(cb, map_dir):
    _paste(cb, map_dir)
    out = cb.outputs("on_image_delete", 1, "image-001.png", _sel("pito"), str(map_dir), False)
    assert out[STATUS] == "Deleted: image-001.png"
    assert not (map_dir / "pito" / "image-001.png").exists()
    assert out["image-manage-section.style"] == HIDDEN


def test_delete_image_ignored_for_expanded_node(cb, map_dir):
    assert all(v is NU for v in cb("on_image_delete", 1, "x.png", _sel("algorithms/easy"), str(map_dir), False))


def test_rename_image_keeps_suffix(cb, map_dir):
    _paste(cb, map_dir)
    out = cb.outputs("on_image_rename", 1, None, " diagram ", "image-001.png", _sel("pito"), str(map_dir), False)
    assert out[STATUS] == "Renamed to: diagram.png"
    assert (map_dir / "pito" / "diagram.png").read_bytes() == PNG
    assert out["image-list-dd.value"] == "diagram.png"
    assert out["image-rename-input.value"] == ""


def test_rename_image_by_pressing_enter(cb, map_dir):
    _paste(cb, map_dir)
    cb("on_image_rename", None, 1, "via-enter", "image-001.png", _sel("pito"), str(map_dir), False)
    assert (map_dir / "pito" / "via-enter.png").is_file()


@pytest.mark.parametrize("stem, message", [
    ("   ", "Enter a new name."),
    ("../escape", "Invalid stem: '../escape'"),
    ("a/b", "Invalid stem: 'a/b'"),
])
def test_rename_image_rejected(cb, map_dir, stem, message):
    _paste(cb, map_dir)
    out = cb.outputs("on_image_rename", 1, None, stem, "image-001.png", _sel("pito"), str(map_dir), False)
    assert out[STATUS] == message
    assert (map_dir / "pito" / "image-001.png").is_file()


def test_rename_image_never_overwrites_another_image(cb, map_dir):
    _paste(cb, map_dir)
    _paste(cb, map_dir, content="data:image/png;base64," + base64.b64encode(b"second").decode())
    out = cb.outputs("on_image_rename", 1, None, "image-001", "image-002.png", _sel("pito"), str(map_dir), False)
    assert out[STATUS] == "image-001.png already exists."
    contents = sorted(p.read_bytes() for p in (map_dir / "pito").glob("*.png"))
    assert contents == sorted([PNG, b"second"])
