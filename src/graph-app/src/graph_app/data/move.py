from __future__ import annotations

import shutil
from pathlib import Path

from graph_app.data.edges import read_edges, save_edges


def _move_nodes(map_dir: Path, node_ids: list[str], dest_dir: Path) -> bool:
    id_set = set(node_ids)
    for nid in node_ids:
        if not (map_dir / nid / "index.md").is_file():
            return False
        if (dest_dir / nid).exists():
            return False
    src_edges = read_edges(map_dir)
    for nid in node_ids:
        shutil.move(str(map_dir / nid), str(dest_dir / nid))
    remaining = [e for e in src_edges if e["source"] not in id_set and e["target"] not in id_set]
    save_edges(map_dir, remaining)
    dest_edges = read_edges(dest_dir)
    internal = [e for e in src_edges if e["source"] in id_set and e["target"] in id_set]
    save_edges(dest_dir, dest_edges + internal)
    return True


def move_nodes_up(map_dir: Path, node_ids: list[str], parent_dir: Path) -> bool:
    return _move_nodes(map_dir, node_ids, parent_dir)


def move_nodes_into_submap(map_dir: Path, node_ids: list[str], target_node_id: str) -> bool:
    if target_node_id in node_ids:
        return False
    target_dir = map_dir / target_node_id
    if not target_dir.is_dir():
        return False
    return _move_nodes(map_dir, node_ids, target_dir)
