import json
import pytest
from pathlib import Path
from graph_app.data.nodes import (
    add_concept, delete_concept_by_id, rename_node_dir,
    read_node_type, save_node_type, list_exercise_nodes,
    read_node_positions, save_node_positions,
    node_dirs, count_subgraph_nodes,
)
from graph_app.data.edges import save_edges, read_edges


def _make_node(map_dir: Path, name: str) -> Path:
    d = map_dir / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "index.md").write_text("", encoding="utf-8")
    return d


def test_add_concept_creates_dir(tmp_path):
    nid = add_concept(tmp_path, "Hello World")
    assert nid == "hello-world"
    assert (tmp_path / "hello-world" / "index.md").is_file()


def test_add_concept_deduplicates(tmp_path):
    add_concept(tmp_path, "foo")
    nid2 = add_concept(tmp_path, "foo")
    assert nid2 == "foo-1"


def test_add_concept_empty_raises(tmp_path):
    with pytest.raises(ValueError):
        add_concept(tmp_path, "   ")


def test_delete_concept_removes_dir(tmp_path):
    _make_node(tmp_path, "alpha")
    assert delete_concept_by_id(tmp_path, "alpha")
    assert not (tmp_path / "alpha").exists()


def test_delete_concept_removes_edges(tmp_path):
    _make_node(tmp_path, "alpha")
    _make_node(tmp_path, "beta")
    save_edges(tmp_path, [{"source": "alpha", "target": "beta"}])
    delete_concept_by_id(tmp_path, "alpha")
    assert read_edges(tmp_path) == []


def test_delete_nonexistent_returns_false(tmp_path):
    assert not delete_concept_by_id(tmp_path, "ghost")


def test_rename_node(tmp_path):
    _make_node(tmp_path, "old-name")
    assert rename_node_dir(tmp_path, "old-name", "new-name")
    assert (tmp_path / "new-name").is_dir()
    assert not (tmp_path / "old-name").exists()


def test_rename_updates_edges(tmp_path):
    _make_node(tmp_path, "alpha")
    _make_node(tmp_path, "beta")
    save_edges(tmp_path, [{"source": "alpha", "target": "beta"}])
    rename_node_dir(tmp_path, "alpha", "gamma")
    edges = read_edges(tmp_path)
    assert any(e["source"] == "gamma" or e["target"] == "gamma" for e in edges)


def test_rename_conflict_returns_false(tmp_path):
    _make_node(tmp_path, "a")
    _make_node(tmp_path, "b")
    assert not rename_node_dir(tmp_path, "a", "b")


def test_node_dirs(tmp_path):
    _make_node(tmp_path, "alpha")
    _make_node(tmp_path, "beta")
    dirs = node_dirs(tmp_path)
    assert {d.name for d in dirs} == {"alpha", "beta"}


def test_count_subgraph_nodes_empty(tmp_path):
    _make_node(tmp_path, "parent")
    assert count_subgraph_nodes(tmp_path, "parent") == 0


def test_read_node_type_default(tmp_path):
    assert read_node_type(tmp_path, "alpha") == "content"


def test_read_node_type_explicit_category(tmp_path):
    (tmp_path / "graph.json").write_text(
        json.dumps({"edges": [], "nodes": {"alpha": {"nodeType": "category"}}}),
        encoding="utf-8",
    )
    assert read_node_type(tmp_path, "alpha") == "category"


def test_read_node_type_explicit_content(tmp_path):
    (tmp_path / "graph.json").write_text(
        json.dumps({"edges": [], "nodes": {"alpha": {"nodeType": "content"}}}),
        encoding="utf-8",
    )
    assert read_node_type(tmp_path, "alpha") == "content"


def test_read_node_type_missing_slug_defaults_content(tmp_path):
    (tmp_path / "graph.json").write_text(
        json.dumps({"edges": [], "nodes": {"other": {"nodeType": "category"}}}),
        encoding="utf-8",
    )
    assert read_node_type(tmp_path, "alpha") == "content"


def test_save_node_type_category(tmp_path):
    save_edges(tmp_path, [{"source": "a", "target": "b"}])
    save_node_type(tmp_path, "alpha", "category")
    data = json.loads((tmp_path / "graph.json").read_text())
    assert data["nodes"]["alpha"]["nodeType"] == "category"
    assert len(data["edges"]) == 1


def test_save_node_type_content_removes_entry(tmp_path):
    (tmp_path / "graph.json").write_text(
        json.dumps({"edges": [], "nodes": {"alpha": {"nodeType": "category"}}}),
        encoding="utf-8",
    )
    save_node_type(tmp_path, "alpha", "content")
    data = json.loads((tmp_path / "graph.json").read_text())
    assert "nodes" not in data or "alpha" not in data.get("nodes", {})


def test_save_node_type_preserves_edges(tmp_path):
    save_edges(tmp_path, [{"source": "x", "target": "y"}])
    save_node_type(tmp_path, "x", "category")
    edges = read_edges(tmp_path)
    assert any(e["source"] == "x" and e["target"] == "y" for e in edges)


def test_save_node_positions_round_trip(tmp_path):
    save_node_positions(tmp_path, {"alpha": {"x": 10.5, "y": 20.0}, "beta": {"x": -5.0, "y": 100.0}})
    result = read_node_positions(tmp_path)
    assert result["alpha"] == {"x": 10.5, "y": 20.0}
    assert result["beta"] == {"x": -5.0, "y": 100.0}


def test_save_node_positions_no_file(tmp_path):
    assert read_node_positions(tmp_path) == {}


def test_save_node_positions_merges_with_node_type(tmp_path):
    save_node_type(tmp_path, "alpha", "category")
    save_node_positions(tmp_path, {"alpha": {"x": 1.0, "y": 2.0}})
    data = json.loads((tmp_path / "graph.json").read_text())
    assert data["nodes"]["alpha"]["nodeType"] == "category"
    assert data["nodes"]["alpha"]["position"] == {"x": 1.0, "y": 2.0}


def test_save_node_type_does_not_erase_position(tmp_path):
    save_node_positions(tmp_path, {"alpha": {"x": 3.0, "y": 4.0}})
    save_node_type(tmp_path, "alpha", "category")
    data = json.loads((tmp_path / "graph.json").read_text())
    assert data["nodes"]["alpha"]["position"] == {"x": 3.0, "y": 4.0}
    assert data["nodes"]["alpha"]["nodeType"] == "category"


def test_save_node_type_content_keeps_position(tmp_path):
    save_node_positions(tmp_path, {"alpha": {"x": 5.0, "y": 6.0}})
    save_node_type(tmp_path, "alpha", "content")
    data = json.loads((tmp_path / "graph.json").read_text())
    # nodeType removed but position remains
    assert "nodeType" not in data["nodes"]["alpha"]
    assert data["nodes"]["alpha"]["position"] == {"x": 5.0, "y": 6.0}


def test_rename_preserves_position_in_nodes_map(tmp_path):
    _make_node(tmp_path, "alpha")
    save_node_positions(tmp_path, {"alpha": {"x": 7.0, "y": 8.0}})
    rename_node_dir(tmp_path, "alpha", "renamed")
    result = read_node_positions(tmp_path)
    assert "renamed" in result
    assert "alpha" not in result


def test_count_subgraph_nodes_with_children(tmp_path):
    parent = tmp_path / "parent"
    parent.mkdir()
    (parent / "index.md").write_text("", encoding="utf-8")
    (parent / "graph.json").write_text('{"edges":[]}', encoding="utf-8")
    _make_node(parent, "child1")
    _make_node(parent, "child2")
    assert count_subgraph_nodes(tmp_path, "parent") == 2


def test_node_dirs_nonexistent_returns_empty(tmp_path):
    assert node_dirs(tmp_path / "does-not-exist") == []


def test_read_node_type_malformed_json(tmp_path):
    (tmp_path / "graph.json").write_text("not json", encoding="utf-8")
    assert read_node_type(tmp_path, "alpha") == "content"


def test_save_node_type_no_existing_graph_json(tmp_path):
    save_node_type(tmp_path, "alpha", "category")
    import json
    data = json.loads((tmp_path / "graph.json").read_text())
    assert data["nodes"]["alpha"]["nodeType"] == "category"


def test_save_node_type_malformed_existing_json(tmp_path):
    (tmp_path / "graph.json").write_text("not json", encoding="utf-8")
    save_node_type(tmp_path, "alpha", "category")
    import json
    data = json.loads((tmp_path / "graph.json").read_text())
    assert data["nodes"]["alpha"]["nodeType"] == "category"


def test_save_node_type_nodes_not_dict(tmp_path):
    import json
    (tmp_path / "graph.json").write_text(
        json.dumps({"edges": [], "nodes": "invalid"}), encoding="utf-8"
    )
    save_node_type(tmp_path, "alpha", "category")
    data = json.loads((tmp_path / "graph.json").read_text())
    assert data["nodes"]["alpha"]["nodeType"] == "category"


def test_rename_node_nonexistent_old_returns_false(tmp_path):
    assert not rename_node_dir(tmp_path, "ghost", "new-name")


def test_rename_node_invalid_new_slug_returns_false(tmp_path):
    _make_node(tmp_path, "old")
    assert not rename_node_dir(tmp_path, "old", "INVALID SLUG")


def test_rename_node_updates_edge_target(tmp_path):
    _make_node(tmp_path, "alpha")
    _make_node(tmp_path, "beta")
    save_edges(tmp_path, [{"source": "alpha", "target": "beta"}])
    rename_node_dir(tmp_path, "beta", "gamma")
    edges = read_edges(tmp_path)
    assert any(e["target"] == "gamma" for e in edges)


def test_list_exercise_nodes_empty(tmp_path):
    _make_node(tmp_path, "alpha")
    assert list_exercise_nodes(tmp_path) == []


def test_list_exercise_nodes_filters_by_type(tmp_path):
    _make_node(tmp_path, "alpha")
    _make_node(tmp_path, "beta")
    save_node_type(tmp_path, "beta", "exercise")
    assert list_exercise_nodes(tmp_path) == ["beta"]


def test_list_exercise_nodes_nested(tmp_path):
    _make_node(tmp_path, "topic")
    _make_node(tmp_path / "topic", "child-ex")
    save_node_type(tmp_path / "topic", "child-ex", "exercise")
    assert list_exercise_nodes(tmp_path) == ["topic/child-ex"]
