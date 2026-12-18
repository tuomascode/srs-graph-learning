import pytest
from pathlib import Path
from graph_app.data.slugs import humanise_slug, slugify, valid_slug, read_index_body, write_index_body


def test_humanise_slug_basic():
    assert humanise_slug("random-variables") == "Random Variables"


def test_humanise_slug_single_word():
    assert humanise_slug("statistics") == "Statistics"


def test_slugify_basic():
    assert slugify("Hello World") == "hello-world"


def test_slugify_special_chars():
    assert slugify("Ordinary Least Squares!") == "ordinary-least-squares"


def test_slugify_without_letters_or_digits_is_empty():
    assert slugify("   ") == ""
    assert slugify("!!!") == ""


def test_valid_slug_ok():
    assert valid_slug("hello-world")
    assert valid_slug("a1b2")
    assert valid_slug("abc")


def test_valid_slug_bad():
    assert not valid_slug("")
    assert not valid_slug("-start")
    assert not valid_slug("end-")
    assert not valid_slug("UPPER")
    assert not valid_slug("has space")


def test_read_index_body_missing(tmp_path):
    assert read_index_body(tmp_path, "nonexistent") == ""


def test_write_read_index_body(tmp_path):
    node_dir = tmp_path / "mynode"
    node_dir.mkdir()
    (node_dir / "index.md").write_text("", encoding="utf-8")
    write_index_body(tmp_path, "mynode", "  hello  ")
    assert read_index_body(tmp_path, "mynode") == "hello"


def test_write_index_body_empty_clears(tmp_path):
    node_dir = tmp_path / "mynode"
    node_dir.mkdir()
    (node_dir / "index.md").write_text("old", encoding="utf-8")
    write_index_body(tmp_path, "mynode", "")
    assert read_index_body(tmp_path, "mynode") == ""


def test_write_index_body_no_file_is_noop(tmp_path):
    write_index_body(tmp_path, "nonexistent", "content")
    assert not (tmp_path / "nonexistent" / "index.md").exists()
