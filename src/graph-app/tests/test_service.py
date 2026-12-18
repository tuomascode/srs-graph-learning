"""Tests for MapService — verifies every method delegates correctly to the data layer."""

from pathlib import Path

import pytest

from graph_app.data.service import MapService


def _make_node(root: Path, name: str) -> Path:
    d = root / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "index.md").write_text("", encoding="utf-8")
    return d


# --- construction ---


def test_root_property(tmp_path):
    svc = MapService(tmp_path)
    assert svc.root == tmp_path


# --- graph state ---


def test_load_map_state_empty(tmp_path):
    svc = MapService(tmp_path)
    nodes, edges = svc.load_map_state()
    assert nodes == [] and edges == []


def test_load_map_state_with_nodes(tmp_path):
    _make_node(tmp_path, "alpha")
    _make_node(tmp_path, "beta")
    svc = MapService(tmp_path)
    svc.save_edges([{"source": "alpha", "target": "beta"}])
    nodes, edges = svc.load_map_state()
    assert len(nodes) == 2 and len(edges) == 1


def test_load_expanded_elements_flat(tmp_path):
    _make_node(tmp_path, "x")
    svc = MapService(tmp_path)
    elements = svc.load_expanded_elements(expand_depth=0)
    assert any(e["data"]["id"] == "x" for e in elements)


def test_to_cytoscape_elements_roundtrip(tmp_path):
    _make_node(tmp_path, "a")
    svc = MapService(tmp_path)
    nodes, edges = svc.load_map_state()
    elements = svc.to_cytoscape_elements(nodes, edges)
    assert any(e["data"]["id"] == "a" for e in elements)


# --- nodes ---


def test_add_and_delete_concept(tmp_path):
    svc = MapService(tmp_path)
    slug = svc.add_concept("My Concept")
    assert (tmp_path / slug).is_dir()
    assert svc.delete_concept_by_id(slug)
    assert not (tmp_path / slug).exists()


def test_rename_concept(tmp_path):
    svc = MapService(tmp_path)
    svc.add_concept("old")
    assert svc.rename_node_dir("old", "new")
    assert (tmp_path / "new").is_dir()
    assert not (tmp_path / "old").exists()


def test_node_type_round_trip(tmp_path):
    _make_node(tmp_path, "a")
    svc = MapService(tmp_path)
    assert svc.read_node_type("a") == "content"
    svc.save_node_type("a", "category")
    assert svc.read_node_type("a") == "category"


# --- submap ---


def test_create_and_detect_submap(tmp_path):
    _make_node(tmp_path, "parent")
    svc = MapService(tmp_path)
    assert not svc.node_has_submap("parent")
    assert svc.create_submap("parent")
    assert svc.node_has_submap("parent")


# --- notes ---


def test_notes_round_trip(tmp_path):
    _make_node(tmp_path, "n")
    svc = MapService(tmp_path)
    svc.write_index_body("n", "hello world")
    assert svc.read_index_body("n") == "hello world"


# --- edges ---


def test_edges_round_trip(tmp_path):
    _make_node(tmp_path, "a")
    _make_node(tmp_path, "b")
    svc = MapService(tmp_path)
    svc.save_edges([{"source": "a", "target": "b"}])
    edges = svc.read_edges()
    assert len(edges) == 1
    assert edges[0]["source"] == "a"


def test_graph_raw_round_trip(tmp_path):
    _make_node(tmp_path, "x")
    svc = MapService(tmp_path)
    raw = '{"edges": [{"source": "x", "target": "x"}]}\n'
    svc.write_graph_raw(raw)
    assert svc.read_graph_raw() == raw


# --- snapshots ---


def test_snapshot_restore_round_trip(tmp_path):
    _make_node(tmp_path, "n")
    svc = MapService(tmp_path)
    svc.write_index_body("n", "original content")
    snap = svc.snapshot_node_tree("n")
    svc.write_index_body("n", "changed")
    svc.restore_node_tree("n", snap)
    assert svc.read_index_body("n") == "original content"


# --- exercise nodes ---


def test_exercise_nodes_crud(tmp_path):
    _make_node(tmp_path, "gradient-descent")
    svc = MapService(tmp_path)
    assert svc.list_exercise_nodes() == []
    svc.save_node_type("gradient-descent", "exercise")
    assert svc.list_exercise_nodes() == ["gradient-descent"]
    svc.write_index_body("gradient-descent", "# Task\nCompute gradient.")
    assert "Compute gradient." in svc.read_index_body("gradient-descent")
    svc.delete_concept_by_id("gradient-descent")
    assert svc.list_exercise_nodes() == []


# --- move ---


def test_move_nodes_up(tmp_path):
    parent = tmp_path / "parent"
    parent.mkdir()
    child_map = parent / "child-map"
    child_map.mkdir()
    _make_node(child_map, "concept")
    (child_map / "graph.json").write_text('{"edges": []}', encoding="utf-8")
    svc = MapService(child_map)
    assert svc.move_nodes_up(["concept"], parent)
    assert (parent / "concept").is_dir()


def test_move_nodes_into_submap(tmp_path):
    _make_node(tmp_path, "a")
    _make_node(tmp_path, "target")
    svc = MapService(tmp_path)
    assert svc.move_nodes_into_submap(["a"], "target")
    assert (tmp_path / "target" / "a").is_dir()
