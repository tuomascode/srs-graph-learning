from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from graph_app.data.edges import patch_graph_json, read_edges, save_edges
from graph_app.data.images import list_node_images
from graph_app.data.migration import ensure_dir_mode
from graph_app.data.nodes import count_subgraph_nodes, node_dirs
from graph_app.data.slugs import humanise_slug, valid_slug


def node_has_submap(map_dir: Path, node_id: str) -> bool:
    return (map_dir / node_id / "graph.json").is_file()


def read_learning_complete(node_dir: Path) -> bool:
    path = node_dir / "graph.json"
    if not path.is_file():
        return False
    try:
        return bool(json.loads(path.read_text(encoding="utf-8")).get("learningComplete", False))
    except json.JSONDecodeError:
        return False


def set_learning_complete(node_dir: Path, value: bool) -> None:
    def _apply(data: dict[str, Any]) -> None:
        if value:
            data["learningComplete"] = True
        else:
            data.pop("learningComplete", None)

    patch_graph_json(node_dir / "graph.json", _apply)


def create_submap_from_nodes(
    map_dir: Path, container_slug: str, node_ids: list[str]
) -> tuple[bool, str]:
    """Create a new container node with a sub-map containing the given nodes.

    Fails with an error string if the container name is taken, any node is
    missing, or any selected node has an edge to a non-selected node.
    """
    if not valid_slug(container_slug):
        return False, f"Invalid slug «{container_slug}» — use lowercase letters, numbers, hyphens."
    container_dir = map_dir / container_slug
    if container_dir.exists():
        return False, f"Name «{container_slug}» already exists."

    id_set = set(node_ids)
    for nid in node_ids:
        if not (map_dir / nid / "index.md").is_file():
            return False, f"Node «{nid}» not found."

    edges = read_edges(map_dir)
    cross = [e for e in edges if (e["source"] in id_set) != (e["target"] in id_set)]
    if cross:
        outside = sorted(
            {e["source"] if e["source"] not in id_set else e["target"] for e in cross}
        )
        return False, f"Selected nodes are connected to unselected node(s): {', '.join(outside)}. Remove these edges first."

    container_dir.mkdir()
    (container_dir / "index.md").write_text("", encoding="utf-8")

    internal = [e for e in edges if e["source"] in id_set and e["target"] in id_set]
    (container_dir / "graph.json").write_text(
        json.dumps({"edges": internal}, indent=2) + "\n", encoding="utf-8"
    )

    for nid in node_ids:
        shutil.move(str(map_dir / nid), str(container_dir / nid))

    remaining = [e for e in edges if e["source"] not in id_set and e["target"] not in id_set]
    save_edges(map_dir, remaining)

    return True, ""


def create_submap(map_dir: Path, node_id: str) -> bool:
    node_dir = map_dir / node_id
    if not node_dir.is_dir():
        return False
    graph_path = node_dir / "graph.json"
    if graph_path.exists():
        return False
    graph_path.write_text('{"edges": []}\n', encoding="utf-8")
    return True


def load_map_state(map_dir: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    ensure_dir_mode(map_dir)
    dirs = node_dirs(map_dir)
    node_ids = {d.name for d in dirs}
    _graph_path = map_dir / "graph.json"
    _nodes_meta: dict[str, Any] = {}
    if _graph_path.is_file():
        try:
            _raw = json.loads(_graph_path.read_text(encoding="utf-8"))
            _nodes_meta = _raw.get("nodes", {}) if isinstance(_raw, dict) else {}
            if not isinstance(_nodes_meta, dict):
                _nodes_meta = {}
        except json.JSONDecodeError:
            pass
    nodes: list[dict[str, Any]] = [
        {
            "id": d.name,
            "label": humanise_slug(d.name),
            "has_submap": (d / "graph.json").is_file() and bool(node_dirs(d)),
            "subgraph_size": count_subgraph_nodes(map_dir, d.name),
            "has_images": bool(list_node_images(d)),
            "node_type": _nodes_meta.get(d.name, {}).get("nodeType", "content"),
            "learning_complete": read_learning_complete(d),
        }
        for d in dirs
    ]
    edges_raw = read_edges(map_dir)
    edges: list[dict[str, str]] = []
    for e in edges_raw:
        s, t = e["source"], e["target"]
        if s in node_ids and t in node_ids and s != t:
            row: dict[str, str] = {"source": s, "target": t}
            if e.get("label"):
                row["label"] = e["label"]
            edges.append(row)
    seen: set[tuple[str, str]] = set()
    deduped: list[dict[str, str]] = []
    for e in edges:
        a, b = e["source"], e["target"]
        key = (a, b)
        if key in seen:
            continue
        seen.add(key)
        row = {"source": a, "target": b}
        if e.get("label"):
            row["label"] = e["label"]
        deduped.append(row)
    return nodes, deduped


def _build_node_element(n: dict[str, Any], node_id: str, depth: int | None = None) -> dict[str, Any]:
    sub_size = int(n.get("subgraph_size", 0))
    has_sub = bool(n.get("has_submap", False))
    display_size = 18 + (4 if has_sub else 0) + min(sub_size * 2, 32)
    data: dict[str, Any] = {"id": node_id, "label": n["label"], "size": display_size}
    if depth is not None:
        data["depth"] = depth
    elem: dict[str, Any] = {"data": data}
    classes = []
    if has_sub:
        classes.append("has-submap")
    if n.get("has_images"):
        classes.append("has-images")
    if n.get("node_type") == "category":
        classes.append("is-category")
    if n.get("node_type") == "exercise":
        classes.append("is-exercise")
    if n.get("learning_complete"):
        classes.append("in-review")
    if classes:
        elem["classes"] = " ".join(classes)
    return elem


def load_expanded_elements(map_dir: Path, expand_depth: int = 0, selected_edges: set[tuple[str, str]] | None = None) -> list[dict[str, Any]]:
    elements: list[dict[str, Any]] = []
    queue: list[tuple[Path, str, int]] = [(map_dir, "", 0)]
    while queue:
        current_dir, prefix, depth = queue.pop(0)
        nodes, edges = load_map_state(current_dir)
        for n in nodes:
            full_id = f"{prefix}/{n['id']}" if prefix else n["id"]
            elem = _build_node_element(n, full_id, depth=depth)
            elements.append(elem)
            has_sub = bool(n.get("has_submap", False))
            if has_sub and depth < expand_depth:
                queue.append((current_dir / n["id"], full_id, depth + 1))
        for i, e in enumerate(edges):
            src = f"{prefix}/{e['source']}" if prefix else e["source"]
            tgt = f"{prefix}/{e['target']}" if prefix else e["target"]
            eid = f"e-{src}-{tgt}-{i}".replace("/", "-")
            edge_data: dict[str, Any] = {"id": eid, "source": src, "target": tgt}
            if e.get("label"):
                edge_data["label"] = e["label"]
            elem: dict[str, Any] = {"data": edge_data}
            if selected_edges and (src, tgt) in selected_edges:
                elem["selected"] = True
            elements.append(elem)
    return elements


def to_cytoscape_elements(
    nodes: list[dict[str, Any]], edges: list[dict[str, Any]], selected_edges: set[tuple[str, str]] | None = None
) -> list[dict[str, Any]]:
    elements: list[dict[str, Any]] = []
    for n in nodes:
        elements.append(_build_node_element(n, n["id"]))
    for i, e in enumerate(edges):
        eid = f"e-{e['source']}-{e['target']}-{i}"
        edge_data: dict[str, Any] = {"id": eid, "source": e["source"], "target": e["target"]}
        if e.get("label"):
            edge_data["label"] = e["label"]
        elem: dict[str, Any] = {"data": edge_data}
        if selected_edges and (e["source"], e["target"]) in selected_edges:
            elem["selected"] = True
        elements.append(elem)
    return elements
