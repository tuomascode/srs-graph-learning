import pytest
from pathlib import Path
from graph_app.data.move import move_nodes_up, move_nodes_into_submap
from graph_app.data.edges import save_edges, read_edges


def _make_node(map_dir: Path, name: str) -> Path:
    d = map_dir / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "index.md").write_text("", encoding="utf-8")
    return d


def test_move_up_basic(tmp_path):
    child_map = tmp_path / "sub"
    child_map.mkdir()
    (child_map / "graph.json").write_text('{"edges":[]}', encoding="utf-8")
    _make_node(child_map, "node-a")
    result = move_nodes_up(child_map, ["node-a"], tmp_path)
    assert result
    assert (tmp_path / "node-a").is_dir()
    assert not (child_map / "node-a").exists()


def test_move_up_conflict_returns_false(tmp_path):
    child_map = tmp_path / "sub"
    child_map.mkdir()
    _make_node(child_map, "node-a")
    _make_node(tmp_path, "node-a")
    result = move_nodes_up(child_map, ["node-a"], tmp_path)
    assert not result


def test_move_up_preserves_internal_edges(tmp_path):
    child_map = tmp_path / "sub"
    child_map.mkdir()
    _make_node(child_map, "a")
    _make_node(child_map, "b")
    save_edges(child_map, [{"source": "a", "target": "b"}])
    move_nodes_up(child_map, ["a", "b"], tmp_path)
    edges = read_edges(tmp_path)
    assert len(edges) == 1


def test_move_into_submap(tmp_path):
    _make_node(tmp_path, "alpha")
    target = _make_node(tmp_path, "container")
    result = move_nodes_into_submap(tmp_path, ["alpha"], "container")
    assert result
    assert (target / "alpha").is_dir()
    assert not (tmp_path / "alpha").exists()


def test_move_into_self_returns_false(tmp_path):
    _make_node(tmp_path, "alpha")
    assert not move_nodes_into_submap(tmp_path, ["alpha"], "alpha")


def test_move_into_conflict_returns_false(tmp_path):
    _make_node(tmp_path, "alpha")
    target = _make_node(tmp_path, "container")
    _make_node(target, "alpha")
    assert not move_nodes_into_submap(tmp_path, ["alpha"], "container")


def test_move_up_node_without_index_md_returns_false(tmp_path):
    child_map = tmp_path / "sub"
    child_map.mkdir()
    (child_map / "ghost").mkdir()
    assert not move_nodes_up(child_map, ["ghost"], tmp_path)


def test_move_into_nonexistent_target_returns_false(tmp_path):
    _make_node(tmp_path, "alpha")
    assert not move_nodes_into_submap(tmp_path, ["alpha"], "does-not-exist")


def test_move_into_node_without_index_md_returns_false(tmp_path):
    (tmp_path / "bare").mkdir()
    target = _make_node(tmp_path, "container")
    assert not move_nodes_into_submap(tmp_path, ["bare"], "container")
