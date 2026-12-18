import pytest
import json
from pathlib import Path
from graph_app.data.edges import read_edges, save_edges, read_graph_raw, write_graph_raw


def test_read_edges_no_file(tmp_path):
    assert read_edges(tmp_path) == []


def test_save_and_read_edges(tmp_path):
    edges = [{"source": "a", "target": "b"}, {"source": "b", "target": "c", "label": "leads to"}]
    save_edges(tmp_path, edges)
    result = read_edges(tmp_path)
    assert len(result) == 2
    assert any(e.get("label") == "leads to" for e in result)


def test_save_edges_deduplicates_exact_duplicates(tmp_path):
    edges = [{"source": "a", "target": "b"}, {"source": "a", "target": "b"}]
    save_edges(tmp_path, edges)
    result = read_edges(tmp_path)
    assert len(result) == 1


def test_save_edges_preserves_both_directions(tmp_path):
    edges = [{"source": "a", "target": "b"}, {"source": "b", "target": "a"}]
    save_edges(tmp_path, edges)
    result = read_edges(tmp_path)
    assert len(result) == 2
    pairs = {(e["source"], e["target"]) for e in result}
    assert ("a", "b") in pairs
    assert ("b", "a") in pairs


def test_save_edges_preserves_direction(tmp_path):
    save_edges(tmp_path, [{"source": "z", "target": "a"}])
    result = read_edges(tmp_path)
    assert len(result) == 1
    assert result[0]["source"] == "z"
    assert result[0]["target"] == "a"


def test_save_edges_drops_self_loops(tmp_path):
    save_edges(tmp_path, [{"source": "a", "target": "a"}])
    assert read_edges(tmp_path) == []


def test_read_graph_raw_no_file(tmp_path):
    raw = read_graph_raw(tmp_path)
    assert "edges" in raw


def test_write_read_graph_raw(tmp_path):
    write_graph_raw(tmp_path, '{"edges": [{"source": "x", "target": "y"}]}')
    raw = read_graph_raw(tmp_path)
    data = json.loads(raw)
    assert data["edges"][0]["source"] == "x"


def test_save_edges_preserves_extra_keys(tmp_path):
    (tmp_path / "graph.json").write_text('{"meta": "keep", "edges": []}', encoding="utf-8")
    save_edges(tmp_path, [{"source": "a", "target": "b"}])
    data = json.loads((tmp_path / "graph.json").read_text())
    assert data.get("meta") == "keep"


def test_save_edges_accepts_tuple_input(tmp_path):
    save_edges(tmp_path, [("a", "b"), ("b", "c")])
    result = read_edges(tmp_path)
    assert len(result) == 2
    sources = {e["source"] for e in result}
    assert "a" in sources or "b" in sources


def test_save_edges_malformed_existing_json(tmp_path):
    (tmp_path / "graph.json").write_text("not json at all", encoding="utf-8")
    save_edges(tmp_path, [{"source": "a", "target": "b"}])
    result = read_edges(tmp_path)
    assert len(result) == 1
