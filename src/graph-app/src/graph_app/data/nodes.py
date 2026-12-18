from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from graph_app.data.edges import patch_graph_json, read_edges, save_edges
from graph_app.data.migration import ensure_dir_mode
from graph_app.data.slugs import slugify, valid_slug


def read_node_type(map_dir: Path, slug: str) -> str:
    path = map_dir / "graph.json"
    if not path.is_file():
        return "content"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data.get("nodes", {}).get(slug, {}).get("nodeType", "content")
    except (json.JSONDecodeError, AttributeError):
        return "content"


def save_node_type(map_dir: Path, slug: str, node_type: str) -> None:
    def _apply(data: dict[str, Any]) -> None:
        nodes_meta = data.get("nodes", {})
        if not isinstance(nodes_meta, dict):
            nodes_meta = {}
        existing = nodes_meta.get(slug, {})
        if not isinstance(existing, dict):
            existing = {}
        if node_type == "content":
            existing.pop("nodeType", None)
        else:
            existing["nodeType"] = node_type
        if existing:
            nodes_meta[slug] = existing
        else:
            nodes_meta.pop(slug, None)
        if nodes_meta:
            data["nodes"] = nodes_meta
        elif "nodes" in data:
            del data["nodes"]

    patch_graph_json(map_dir / "graph.json", _apply)


def list_all_node_ids(map_root: Path) -> list[str]:
    result: list[str] = []
    _collect_node_ids(map_root, map_root, result)
    return sorted(result)


def _collect_node_ids(map_root: Path, current: Path, result: list[str]) -> None:
    for child in sorted(current.iterdir()):
        if child.is_dir() and (child / "index.md").is_file():
            result.append(str(child.relative_to(map_root)).replace("\\", "/"))
            _collect_node_ids(map_root, child, result)


def list_exercise_nodes(map_root: Path) -> list[str]:
    """Return ids (relative to *map_root*, "/"-joined for nested nodes) of every
    node whose own directory-level `nodeType` is `"exercise"`."""
    result: list[str] = []
    _collect_exercise_ids(map_root, map_root, result)
    return sorted(result)


def _collect_exercise_ids(map_root: Path, current: Path, result: list[str]) -> None:
    for child in sorted(current.iterdir()):
        if child.is_dir() and (child / "index.md").is_file():
            if read_node_type(current, child.name) == "exercise":
                result.append(str(child.relative_to(map_root)).replace("\\", "/"))
            _collect_exercise_ids(map_root, child, result)


def node_dirs(map_dir: Path) -> list[Path]:
    if not map_dir.is_dir():
        return []
    return sorted(d for d in map_dir.iterdir() if d.is_dir() and (d / "index.md").is_file())


_count_cache: dict[Path, tuple[float, int]] = {}  # node_dir → (graph_json_mtime, count)


def count_subgraph_nodes(map_dir: Path, node_id: str) -> int:
    node_dir = map_dir / node_id
    graph_json = node_dir / "graph.json"
    if not graph_json.is_file():
        return 0
    try:
        mtime = graph_json.stat().st_mtime
    except OSError:
        return 0
    cached = _count_cache.get(node_dir)
    if cached is not None and cached[0] == mtime:
        return cached[1]
    children = node_dirs(node_dir)
    count = len(children) + sum(count_subgraph_nodes(node_dir, c.name) for c in children)
    _count_cache[node_dir] = (mtime, count)
    return count


def add_concept(map_dir: Path, label: str) -> str:
    ensure_dir_mode(map_dir)
    label = label.strip()
    if not label:
        raise ValueError("empty label")
    map_dir.mkdir(parents=True, exist_ok=True)
    base_slug = slugify(label)
    if not base_slug:
        raise ValueError("label has no letters or digits")
    slug = base_slug
    n = 0
    while (map_dir / slug).exists():
        n += 1
        slug = f"{base_slug}-{n}"
    node_dir = map_dir / slug
    node_dir.mkdir()
    (node_dir / "index.md").write_text("", encoding="utf-8")
    return slug


def delete_concept_by_id(map_dir: Path, node_id: str) -> bool:
    ensure_dir_mode(map_dir)
    node_dir = map_dir / node_id
    if not node_dir.is_dir() or not (node_dir / "index.md").is_file():
        return False
    shutil.rmtree(node_dir)
    edges_raw = read_edges(map_dir)
    filtered = [e for e in edges_raw if e["source"] != node_id and e["target"] != node_id]
    save_edges(map_dir, filtered)
    return True


def rename_node_dir(map_dir: Path, old_id: str, new_id: str) -> bool:
    old_dir = map_dir / old_id
    new_dir = map_dir / new_id
    if not old_dir.is_dir() or not (old_dir / "index.md").is_file():
        return False
    if new_dir.exists():
        return False
    if not valid_slug(new_id):
        return False
    # Patch the nodes map so saved positions / nodeType follow the rename.
    _rename_in_nodes_map(map_dir, old_id, new_id)
    old_dir.rename(new_dir)
    edges = read_edges(map_dir)
    updated: list[dict[str, Any]] = []
    for e in edges:
        entry: dict[str, Any] = dict(e)
        if entry["source"] == old_id:
            entry["source"] = new_id
        if entry["target"] == old_id:
            entry["target"] = new_id
        updated.append(entry)
    save_edges(map_dir, updated)
    return True


def _rename_in_nodes_map(map_dir: Path, old_id: str, new_id: str) -> None:
    path = map_dir / "graph.json"
    if not path.is_file():
        return
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return
    nodes_meta = data.get("nodes", {})
    if not isinstance(nodes_meta, dict) or old_id not in nodes_meta:
        return
    nodes_meta[new_id] = nodes_meta.pop(old_id)
    data["nodes"] = nodes_meta
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def read_node_positions(map_dir: Path) -> dict[str, dict[str, float]]:
    path = map_dir / "graph.json"
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        nodes_meta = data.get("nodes", {})
        if not isinstance(nodes_meta, dict):
            return {}
        result: dict[str, dict[str, float]] = {}
        for slug, meta in nodes_meta.items():
            if isinstance(meta, dict) and isinstance(meta.get("position"), dict):
                pos = meta["position"]
                if "x" in pos and "y" in pos:
                    result[slug] = {"x": float(pos["x"]), "y": float(pos["y"])}
        return result
    except (json.JSONDecodeError, TypeError, ValueError):
        return {}


def save_node_positions(map_dir: Path, positions: dict[str, dict[str, float]]) -> None:
    def _apply(data: dict[str, Any]) -> None:
        nodes_meta = data.get("nodes", {})
        if not isinstance(nodes_meta, dict):
            nodes_meta = {}
        for slug, pos in positions.items():
            existing = nodes_meta.get(slug, {})
            if not isinstance(existing, dict):
                existing = {}
            existing["position"] = {"x": pos["x"], "y": pos["y"]}
            nodes_meta[slug] = existing
        if nodes_meta:
            data["nodes"] = nodes_meta

    patch_graph_json(map_dir / "graph.json", _apply)
