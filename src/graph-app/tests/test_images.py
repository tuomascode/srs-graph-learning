"""Tests for data/images.py — list, save, and rewrite helpers."""

import pytest
from pathlib import Path

from graph_app.data.images import (
    delete_node_exercise_image,
    delete_node_image,
    list_node_exercise_images,
    list_node_images,
    parse_node_exercise_image,
    rename_node_exercise_image,
    rename_node_image,
    rewrite_image_refs,
    save_node_exercise_image,
    save_node_image,
)


# --- list_node_images ---

def test_list_empty_dir(tmp_path):
    assert list_node_images(tmp_path) == []


def test_list_filters_image_exts(tmp_path):
    (tmp_path / "a.png").write_bytes(b"")
    (tmp_path / "b.jpg").write_bytes(b"")
    (tmp_path / "notes.md").write_bytes(b"")
    (tmp_path / "data.json").write_bytes(b"")
    result = list_node_images(tmp_path)
    assert result == ["a.png", "b.jpg"]


def test_list_sorted(tmp_path):
    for name in ["image-003.png", "image-001.png", "image-002.png"]:
        (tmp_path / name).write_bytes(b"")
    assert list_node_images(tmp_path) == ["image-001.png", "image-002.png", "image-003.png"]


def test_list_nonexistent_dir(tmp_path):
    assert list_node_images(tmp_path / "missing") == []


def test_list_all_supported_exts(tmp_path):
    for ext in ("png", "jpg", "jpeg", "gif", "webp", "svg"):
        (tmp_path / f"file.{ext}").write_bytes(b"")
    result = list_node_images(tmp_path)
    assert len(result) == 6


# --- save_node_image ---

def test_save_first_image(tmp_path):
    filename = save_node_image(tmp_path, b"\x89PNG", "png")
    assert filename == "image-001.png"
    assert (tmp_path / filename).read_bytes() == b"\x89PNG"


def test_save_sequential(tmp_path):
    (tmp_path / "image-001.png").write_bytes(b"")
    filename = save_node_image(tmp_path, b"data", "png")
    assert filename == "image-002.png"


def test_save_skips_gaps(tmp_path):
    (tmp_path / "image-001.png").write_bytes(b"")
    (tmp_path / "image-002.png").write_bytes(b"")
    (tmp_path / "image-004.png").write_bytes(b"")
    filename = save_node_image(tmp_path, b"data", "png")
    assert filename == "image-003.png"


def test_save_preserves_ext(tmp_path):
    filename = save_node_image(tmp_path, b"GIF89a", "gif")
    assert filename.endswith(".gif")


def test_save_strips_dot_from_ext(tmp_path):
    filename = save_node_image(tmp_path, b"data", ".jpg")
    assert filename == "image-001.jpg"


# --- rewrite_image_refs ---

def test_rewrite_bare_filename(tmp_path):
    md = "text\n![alt](diagram.png)\nmore"
    result = rewrite_image_refs(md, "my-node")
    assert "/_images/my-node/diagram.png" in result


def test_rewrite_dotslash_prefix(tmp_path):
    md = "![x](./photo.jpg)"
    result = rewrite_image_refs(md, "alpha")
    assert "/_images/alpha/photo.jpg" in result


def test_rewrite_does_not_touch_http_urls():
    md = "![x](https://example.com/img.png)"
    assert rewrite_image_refs(md, "node") == md


def test_rewrite_does_not_touch_already_absolute():
    md = "![x](/_images/other-node/img.png)"
    assert rewrite_image_refs(md, "node") == md


def test_rewrite_no_images_unchanged():
    md = "# heading\n\nsome text with no images"
    assert rewrite_image_refs(md, "node") == md


def test_rewrite_multiple_images():
    md = "![a](a.png) and ![b](./b.gif)"
    result = rewrite_image_refs(md, "n")
    assert "/_images/n/a.png" in result
    assert "/_images/n/b.gif" in result


# --- delete_node_image ---

def test_delete_removes_file(tmp_path):
    f = tmp_path / "image-001.png"
    f.write_bytes(b"data")
    delete_node_image(tmp_path, "image-001.png")
    assert not f.exists()


def test_delete_missing_file_noop(tmp_path):
    delete_node_image(tmp_path, "nonexistent.png")  # must not raise


# --- rename_node_image ---

def test_rename_basic(tmp_path):
    (tmp_path / "image-001.png").write_bytes(b"data")
    new_name = rename_node_image(tmp_path, "image-001.png", "diagram")
    assert new_name == "diagram.png"
    assert (tmp_path / "diagram.png").exists()
    assert not (tmp_path / "image-001.png").exists()


def test_rename_preserves_extension(tmp_path):
    (tmp_path / "photo.jpg").write_bytes(b"data")
    new_name = rename_node_image(tmp_path, "photo.jpg", "my-photo")
    assert new_name == "my-photo.jpg"


def test_rename_rejects_slash_in_stem(tmp_path):
    (tmp_path / "img.png").write_bytes(b"data")
    with pytest.raises(ValueError):
        rename_node_image(tmp_path, "img.png", "sub/dir")


def test_rename_rejects_dotdot_in_stem(tmp_path):
    (tmp_path / "img.png").write_bytes(b"data")
    with pytest.raises(ValueError):
        rename_node_image(tmp_path, "img.png", "../escape")


# --- list_node_exercise_images ---

def test_list_node_exercise_images_empty_dir(tmp_path):
    assert list_node_exercise_images(tmp_path) == []


def test_list_node_exercise_images_nonexistent_dir(tmp_path):
    assert list_node_exercise_images(tmp_path / "missing") == []


def test_list_node_exercise_images_ignores_plain_images(tmp_path):
    (tmp_path / "image-task-01.png").write_bytes(b"")
    (tmp_path / "image-001.png").write_bytes(b"")
    result = list_node_exercise_images(tmp_path)
    assert len(result) == 1
    assert result[0]["filename"] == "image-task-01.png"


def test_list_node_exercise_images_sorted_by_type_then_seq(tmp_path):
    for name in ["image-task-02.png", "image-answer-01.png", "image-task-01.png"]:
        (tmp_path / name).write_bytes(b"")
    result = list_node_exercise_images(tmp_path)
    assert [d["filename"] for d in result] == [
        "image-answer-01.png",
        "image-task-01.png",
        "image-task-02.png",
    ]


# --- save_node_exercise_image ---

def test_save_node_exercise_first_task(tmp_path):
    filename = save_node_exercise_image(tmp_path, "task", b"\x89PNG", "png")
    assert filename == "image-task-01.png"
    assert (tmp_path / filename).read_bytes() == b"\x89PNG"


def test_save_node_exercise_per_type_numbering(tmp_path):
    save_node_exercise_image(tmp_path, "task", b"", "png")
    filename = save_node_exercise_image(tmp_path, "answer", b"", "png")
    assert filename == "image-answer-01.png"


def test_save_node_exercise_sequential_same_type(tmp_path):
    save_node_exercise_image(tmp_path, "task", b"", "png")
    filename = save_node_exercise_image(tmp_path, "task", b"", "png")
    assert filename == "image-task-02.png"


def test_save_node_exercise_invalid_type(tmp_path):
    with pytest.raises(ValueError):
        save_node_exercise_image(tmp_path, "wrong", b"", "png")


# --- delete_node_exercise_image ---

def test_delete_node_exercise_image(tmp_path):
    f = tmp_path / "image-task-01.png"
    f.write_bytes(b"data")
    delete_node_exercise_image(tmp_path, "image-task-01.png")
    assert not f.exists()


def test_delete_node_exercise_image_noop(tmp_path):
    delete_node_exercise_image(tmp_path, "nonexistent.png")  # must not raise


# --- rename_node_exercise_image ---

def test_rename_node_exercise_basic(tmp_path):
    (tmp_path / "image-task-01.png").write_bytes(b"data")
    new_name = rename_node_exercise_image(tmp_path, "image-task-01.png", "answer")
    assert new_name == "image-answer-01.png"
    assert (tmp_path / "image-answer-01.png").exists()
    assert not (tmp_path / "image-task-01.png").exists()


def test_rename_node_exercise_invalid_type(tmp_path):
    (tmp_path / "image-task-01.png").write_bytes(b"data")
    with pytest.raises(ValueError):
        rename_node_exercise_image(tmp_path, "image-task-01.png", "wrong")


def test_rename_node_exercise_unparseable_name(tmp_path):
    (tmp_path / "plain.png").write_bytes(b"data")
    with pytest.raises(ValueError):
        rename_node_exercise_image(tmp_path, "plain.png", "answer")


# --- parse_node_exercise_image ---

def test_parse_node_exercise_image_valid(tmp_path):
    assert parse_node_exercise_image("image-task-01.png") == ("task", 1)


def test_parse_node_exercise_image_answer(tmp_path):
    assert parse_node_exercise_image("image-answer-02.png") == ("answer", 2)


def test_parse_node_exercise_image_invalid(tmp_path):
    assert parse_node_exercise_image("just-a-plain-image.png") is None
