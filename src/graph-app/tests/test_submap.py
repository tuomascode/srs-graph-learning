import json
import pytest
from pathlib import Path
from graph_app.data.submap import (
    node_has_submap, create_submap, create_submap_from_nodes,
    load_map_state, to_cytoscape_elements,
    load_expanded_elements, read_learning_complete, set_learning_complete,
)
from graph_app.data.edges import read_edges, save_edges
from graph_app.data.nodes import save_node_type


def _make_node(map_dir: Path, name: str) -> Path:
    d = map_dir / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "index.md").write_text("", encoding="utf-8")
    return d


def test_node_has_submap_false_without_graph(tmp_path):
    _make_node(tmp_path, "a")
    assert not node_has_submap(tmp_path, "a")


def test_create_and_detect_submap(tmp_path):
    _make_node(tmp_path, "a")
    assert create_submap(tmp_path, "a")
    assert node_has_submap(tmp_path, "a")


def test_create_submap_idempotent(tmp_path):
    _make_node(tmp_path, "a")
    create_submap(tmp_path, "a")
    assert not create_submap(tmp_path, "a")


def test_load_map_state_empty(tmp_path):
    nodes, edges = load_map_state(tmp_path)
    assert nodes == []
    assert edges == []


def test_load_map_state_with_nodes_and_edges(tmp_path):
    _make_node(tmp_path, "alpha")
    _make_node(tmp_path, "beta")
    save_edges(tmp_path, [{"source": "alpha", "target": "beta"}])
    nodes, edges = load_map_state(tmp_path)
    assert len(nodes) == 2
    assert len(edges) == 1


def test_to_cytoscape_elements_structure(tmp_path):
    nodes = [{"id": "a", "label": "A", "has_submap": False, "subgraph_size": 0}]
    edges = [{"source": "a", "target": "a"}]
    elements = to_cytoscape_elements(nodes, [])
    assert any(e["data"]["id"] == "a" for e in elements)


def test_load_map_state_filters_dangling_edges(tmp_path):
    _make_node(tmp_path, "alpha")
    save_edges(tmp_path, [{"source": "alpha", "target": "ghost"}])
    _, edges = load_map_state(tmp_path)
    assert edges == []


def test_to_cytoscape_elements_is_exercise_class(tmp_path):
    _make_node(tmp_path, "a")
    save_node_type(tmp_path, "a", "exercise")
    nodes, _ = load_map_state(tmp_path)
    elements = to_cytoscape_elements(nodes, [])
    node_elem = next(e for e in elements if e["data"]["id"] == "a")
    assert "is-exercise" in node_elem.get("classes", "")


def test_to_cytoscape_elements_content_node_no_exercise_class(tmp_path):
    _make_node(tmp_path, "a")
    nodes, _ = load_map_state(tmp_path)
    elements = to_cytoscape_elements(nodes, [])
    node_elem = next(e for e in elements if e["data"]["id"] == "a")
    assert "is-exercise" not in node_elem.get("classes", "")


def test_to_cytoscape_elements_is_category_class(tmp_path):
    _make_node(tmp_path, "a")
    (tmp_path / "graph.json").write_text(
        '{"edges": [], "nodes": {"a": {"nodeType": "category"}}}', encoding="utf-8"
    )
    nodes, _ = load_map_state(tmp_path)
    elements = to_cytoscape_elements(nodes, [])
    node_elem = next(e for e in elements if e["data"]["id"] == "a")
    assert "is-category" in node_elem.get("classes", "")


def test_to_cytoscape_elements_content_no_category_class(tmp_path):
    _make_node(tmp_path, "a")
    nodes, _ = load_map_state(tmp_path)
    elements = to_cytoscape_elements(nodes, [])
    node_elem = next(e for e in elements if e["data"]["id"] == "a")
    assert "is-category" not in node_elem.get("classes", "")
def test_create_submap_nonexistent_node_returns_false(tmp_path):
    assert not create_submap(tmp_path, "ghost")


def test_load_map_state_preserves_edge_label(tmp_path):
    _make_node(tmp_path, "a")
    _make_node(tmp_path, "b")
    save_edges(tmp_path, [{"source": "a", "target": "b", "label": "relates"}])
    _, edges = load_map_state(tmp_path)
    assert edges[0].get("label") == "relates"


def test_load_map_state_deduplicates_edges(tmp_path):
    _make_node(tmp_path, "a")
    _make_node(tmp_path, "b")
    gj = tmp_path / "graph.json"
    gj.write_text('{"edges":[{"source":"a","target":"b"},{"source":"a","target":"b"}]}', encoding="utf-8")
    _, edges = load_map_state(tmp_path)
    assert len(edges) == 1


def test_to_cytoscape_elements_with_submap_class(tmp_path):
    nodes = [{"id": "a", "label": "A", "has_submap": True, "subgraph_size": 2}]
    elements = to_cytoscape_elements(nodes, [])
    node_elem = next(e for e in elements if e["data"]["id"] == "a")
    assert node_elem.get("classes") == "has-submap"


def test_to_cytoscape_elements_includes_edges(tmp_path):
    nodes = [
        {"id": "a", "label": "A", "has_submap": False, "subgraph_size": 0},
        {"id": "b", "label": "B", "has_submap": False, "subgraph_size": 0},
    ]
    edges = [{"source": "a", "target": "b"}]
    elements = to_cytoscape_elements(nodes, edges)
    edge_elems = [e for e in elements if "source" in e["data"]]
    assert len(edge_elems) == 1
    assert edge_elems[0]["data"]["source"] == "a"


def test_to_cytoscape_elements_edge_label(tmp_path):
    nodes = [
        {"id": "a", "label": "A", "has_submap": False, "subgraph_size": 0},
        {"id": "b", "label": "B", "has_submap": False, "subgraph_size": 0},
    ]
    edges = [{"source": "a", "target": "b", "label": "causes"}]
    elements = to_cytoscape_elements(nodes, edges)
    edge_elem = next(e for e in elements if "source" in e["data"])
    assert edge_elem["data"].get("label") == "causes"


def test_load_expanded_elements_flat(tmp_path):
    _make_node(tmp_path, "alpha")
    _make_node(tmp_path, "beta")
    save_edges(tmp_path, [{"source": "alpha", "target": "beta"}])
    elements = load_expanded_elements(tmp_path, expand_depth=0)
    node_ids = {e["data"]["id"] for e in elements if "source" not in e["data"]}
    assert node_ids == {"alpha", "beta"}
    edge_elems = [e for e in elements if "source" in e["data"]]
    assert len(edge_elems) == 1


def test_load_expanded_elements_depth1(tmp_path):
    parent = _make_node(tmp_path, "parent")
    (parent / "graph.json").write_text('{"edges":[]}', encoding="utf-8")
    _make_node(parent, "child")
    elements = load_expanded_elements(tmp_path, expand_depth=1)
    node_ids = {e["data"]["id"] for e in elements if "source" not in e["data"]}
    assert "parent" in node_ids
    assert "parent/child" in node_ids


def test_load_expanded_elements_depth0_does_not_expand(tmp_path):
    parent = _make_node(tmp_path, "parent")
    (parent / "graph.json").write_text('{"edges":[]}', encoding="utf-8")
    _make_node(parent, "child")
    elements = load_expanded_elements(tmp_path, expand_depth=0)
    node_ids = {e["data"]["id"] for e in elements if "source" not in e["data"]}
    assert "parent" in node_ids
    assert "parent/child" not in node_ids


def test_load_expanded_elements_node_depth_field(tmp_path):
    _make_node(tmp_path, "node")
    elements = load_expanded_elements(tmp_path, expand_depth=0)
    node_elem = next(e for e in elements if "source" not in e["data"])
    assert node_elem["data"]["depth"] == 0


def test_to_cytoscape_elements_in_review_class(tmp_path):
    nodes = [{"id": "a", "label": "A", "has_submap": False, "subgraph_size": 0, "learning_complete": True}]
    elements = to_cytoscape_elements(nodes, [])
    node_elem = elements[0]
    assert "in-review" in node_elem.get("classes", "")


def test_load_expanded_elements_in_review_class(tmp_path):
    node_dir = _make_node(tmp_path, "sub")
    (node_dir / "graph.json").write_text('{"edges": [], "learningComplete": true}', encoding="utf-8")
    _make_node(node_dir, "child")
    elements = load_expanded_elements(tmp_path, expand_depth=0)
    sub_elem = next(e for e in elements if e["data"].get("id") == "sub")
    assert "in-review" in sub_elem.get("classes", "")


def test_read_learning_complete_missing_file(tmp_path):
    assert read_learning_complete(tmp_path / "no-such-node") is False


def test_read_learning_complete_false_when_absent(tmp_path):
    node_dir = tmp_path / "node"
    node_dir.mkdir()
    (node_dir / "graph.json").write_text('{"edges": []}', encoding="utf-8")
    assert read_learning_complete(node_dir) is False


def test_read_learning_complete_true_when_set(tmp_path):
    node_dir = tmp_path / "node"
    node_dir.mkdir()
    (node_dir / "graph.json").write_text('{"edges": [], "learningComplete": true}', encoding="utf-8")
    assert read_learning_complete(node_dir) is True


def test_set_learning_complete_roundtrip(tmp_path):
    node_dir = tmp_path / "node"
    node_dir.mkdir()
    (node_dir / "graph.json").write_text('{"edges": []}', encoding="utf-8")
    set_learning_complete(node_dir, True)
    assert read_learning_complete(node_dir) is True
    set_learning_complete(node_dir, False)
    assert read_learning_complete(node_dir) is False


def test_has_images_class_assigned(tmp_path):
    _make_node(tmp_path, "a")
    (tmp_path / "a" / "image-001.png").write_bytes(b"")
    nodes, _ = load_map_state(tmp_path)
    elements = to_cytoscape_elements(nodes, [])
    node_elem = next(e for e in elements if e["data"]["id"] == "a")
    assert "has-images" in node_elem.get("classes", "")


def test_no_images_no_class(tmp_path):
    _make_node(tmp_path, "a")
    nodes, _ = load_map_state(tmp_path)
    elements = to_cytoscape_elements(nodes, [])
    node_elem = next(e for e in elements if e["data"]["id"] == "a")
    assert "has-images" not in node_elem.get("classes", "")


def test_images_and_in_review_classes_simultaneous(tmp_path):
    """Node with images and in-review gets both indicator classes."""
    _make_node(tmp_path, "a")
    (tmp_path / "a" / "image-001.png").write_bytes(b"")
    (tmp_path / "a" / "graph.json").write_text('{"edges": [], "learningComplete": true}', encoding="utf-8")
    nodes, _ = load_map_state(tmp_path)
    elements = to_cytoscape_elements(nodes, [])
    node_elem = next(e for e in elements if e["data"]["id"] == "a")
    classes = node_elem.get("classes", "")
    assert "has-images" in classes
    assert "in-review" in classes


# --- create_submap_from_nodes tests ---

def test_create_submap_from_nodes_happy_path(tmp_path):
    _make_node(tmp_path, "alpha")
    _make_node(tmp_path, "beta")
    save_edges(tmp_path, [{"source": "alpha", "target": "beta"}])
    ok, err = create_submap_from_nodes(tmp_path, "group", ["alpha", "beta"])
    assert ok, err
    assert (tmp_path / "group" / "index.md").is_file()
    assert (tmp_path / "group" / "graph.json").is_file()
    assert (tmp_path / "group" / "alpha" / "index.md").is_file()
    assert (tmp_path / "group" / "beta" / "index.md").is_file()
    data = json.loads((tmp_path / "group" / "graph.json").read_text())
    assert data["edges"] == [{"source": "alpha", "target": "beta"}]
    assert read_edges(tmp_path) == []


def test_create_submap_from_nodes_name_conflict(tmp_path):
    _make_node(tmp_path, "alpha")
    _make_node(tmp_path, "beta")
    _make_node(tmp_path, "group")
    ok, err = create_submap_from_nodes(tmp_path, "group", ["alpha", "beta"])
    assert not ok
    assert "already exists" in err


def test_create_submap_from_nodes_cross_boundary_edge(tmp_path):
    _make_node(tmp_path, "alpha")
    _make_node(tmp_path, "beta")
    _make_node(tmp_path, "gamma")
    save_edges(tmp_path, [
        {"source": "alpha", "target": "beta"},
        {"source": "beta", "target": "gamma"},
    ])
    ok, err = create_submap_from_nodes(tmp_path, "group", ["alpha", "beta"])
    assert not ok
    assert "gamma" in err


def test_create_submap_from_nodes_internal_edges_preserved(tmp_path):
    _make_node(tmp_path, "a")
    _make_node(tmp_path, "b")
    _make_node(tmp_path, "c")
    save_edges(tmp_path, [
        {"source": "a", "target": "b"},
        {"source": "b", "target": "c"},
    ])
    ok, _ = create_submap_from_nodes(tmp_path, "container", ["a", "b", "c"])
    assert ok
    data = json.loads((tmp_path / "container" / "graph.json").read_text())
    assert len(data["edges"]) == 2


def test_create_submap_from_nodes_parent_edges_cleaned(tmp_path):
    _make_node(tmp_path, "x")
    _make_node(tmp_path, "y")
    save_edges(tmp_path, [{"source": "x", "target": "y"}])
    ok, _ = create_submap_from_nodes(tmp_path, "pkg", ["x", "y"])
    assert ok
    assert read_edges(tmp_path) == []
    assert not (tmp_path / "x").exists()
    assert not (tmp_path / "y").exists()
