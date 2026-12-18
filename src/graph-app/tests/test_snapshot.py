import pytest
from pathlib import Path
from graph_app.data.snapshot import snapshot_node_tree, restore_node_tree


def _make_node(map_dir: Path, name: str, content: str = "") -> Path:
    d = map_dir / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "index.md").write_text(content, encoding="utf-8")
    return d


def test_snapshot_empty_returns_empty(tmp_path):
    snap = snapshot_node_tree(tmp_path, "ghost")
    assert snap == {}


def test_snapshot_captures_files(tmp_path):
    _make_node(tmp_path, "mynode", "hello")
    snap = snapshot_node_tree(tmp_path, "mynode")
    assert "index.md" in snap
    assert snap["index.md"] == "hello"


def test_restore_recreates_node(tmp_path):
    _make_node(tmp_path, "mynode", "original content")
    snap = snapshot_node_tree(tmp_path, "mynode")
    import shutil
    shutil.rmtree(tmp_path / "mynode")
    restore_node_tree(tmp_path, "mynode", snap)
    assert (tmp_path / "mynode" / "index.md").read_text(encoding="utf-8") == "original content"


def test_restore_replaces_existing(tmp_path):
    _make_node(tmp_path, "mynode", "original")
    snap = snapshot_node_tree(tmp_path, "mynode")
    (tmp_path / "mynode" / "index.md").write_text("changed", encoding="utf-8")
    restore_node_tree(tmp_path, "mynode", snap)
    assert (tmp_path / "mynode" / "index.md").read_text(encoding="utf-8") == "original"


def test_snapshot_captures_nested_files(tmp_path):
    node = _make_node(tmp_path, "mynode")
    sub = node / "exercises"
    sub.mkdir()
    (sub / "01-test.md").write_text("exercise content", encoding="utf-8")
    snap = snapshot_node_tree(tmp_path, "mynode")
    assert "exercises/01-test.md" in snap
