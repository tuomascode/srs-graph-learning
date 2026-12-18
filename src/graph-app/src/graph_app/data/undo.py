"""Undo commands: every command type is declared together with its inverse.

Callbacks build commands through the builders below (e.g. ``undo.rename(...)``)
and push them onto the UNDO_STACK store; undo_cb calls ``apply_inverse``. A
builder can only exist for a type registered with an inverse and the fields
that inverse reads, so a new command type cannot ship without an undo — the
gap that let ``flip_edge`` silently do nothing (fixed 2026-10-28).
"""

from __future__ import annotations

import shutil
from collections.abc import Callable
from pathlib import Path

from graph_app.data.service import MapService

_COMMON_FIELDS = ("map_root", "description")
_INVERSES: dict[str, Callable[[dict], None]] = {}


def _command(type_: str, inverse: Callable[[dict], None], *fields: str) -> Callable[..., dict]:
    """Register *inverse* for *type_* and return a builder that requires *fields*."""
    required = set(_COMMON_FIELDS) | set(fields)
    _INVERSES[type_] = inverse

    def build(**values) -> dict:
        missing = required - values.keys()
        if missing:
            raise TypeError(f"undo command {type_!r} missing fields: {sorted(missing)}")
        return {"type": type_, **values}

    build.__name__ = type_
    return build


def apply_inverse(cmd: dict) -> None:
    try:
        inverse = _INVERSES[cmd["type"]]
    except KeyError:
        raise ValueError(f"no inverse registered for undo command type {cmd.get('type')!r}") from None
    inverse(cmd)


def command_types() -> set[str]:
    return set(_INVERSES)


def _svc(cmd: dict) -> MapService:
    return MapService(Path(cmd["map_root"]))


def _restore_graph(cmd: dict) -> None:
    _svc(cmd).write_graph_raw(cmd["pre_graph_raw"])


def _undo_add_node(cmd: dict) -> None:
    node_dir = Path(cmd["map_root"]) / cmd["node_id"]
    if node_dir.is_dir():
        shutil.rmtree(node_dir)
    _restore_graph(cmd)


def _undo_delete_node(cmd: dict) -> None:
    _svc(cmd).restore_node_tree(cmd["node_id"], cmd["snapshot"])
    _restore_graph(cmd)


def _undo_rename(cmd: dict) -> None:
    _svc(cmd).rename_node_dir(cmd["new_id"], cmd["old_id"])
    _restore_graph(cmd)


def _undo_save_notes(cmd: dict) -> None:
    _svc(cmd).write_index_body(cmd["node_id"], cmd["old_content"])


def _undo_create_submap(cmd: dict) -> None:
    graph_path = Path(cmd["map_root"]) / cmd["node_id"] / "graph.json"
    if graph_path.exists():
        graph_path.unlink()


def _restore_moved(svc: MapService, cmd: dict, dest_dir: Path) -> None:
    """Put moved node trees back under svc.root and remove their copies in dest_dir."""
    for nid in cmd["moved_ids"]:
        svc.restore_node_tree(nid, cmd["tree_snapshots"][nid])
    for nid in cmd["moved_ids"]:
        node_dir = dest_dir / nid
        if node_dir.exists():
            shutil.rmtree(node_dir)


def _undo_move_up(cmd: dict) -> None:
    svc = _svc(cmd)
    parent_root = Path(cmd["parent_root"])
    _restore_moved(svc, cmd, parent_root)
    svc.write_graph_raw(cmd["src_pre_raw"])
    MapService(parent_root).write_graph_raw(cmd["parent_pre_raw"])


def _undo_move_into(cmd: dict) -> None:
    svc = _svc(cmd)
    target_dir = Path(cmd["map_root"]) / cmd["target_node_id"]
    _restore_moved(svc, cmd, target_dir)
    svc.write_graph_raw(cmd["src_pre_raw"])
    MapService(target_dir).write_graph_raw(cmd["target_pre_raw"])


def _undo_group_submap(cmd: dict) -> None:
    svc = _svc(cmd)
    for nid in cmd["moved_ids"]:
        svc.restore_node_tree(nid, cmd["tree_snapshots"][nid])
    container_dir = Path(cmd["map_root"]) / cmd["container_id"]
    if container_dir.exists():
        shutil.rmtree(container_dir)
    svc.write_graph_raw(cmd["pre_graph_raw"])


add_node = _command("add_node", _undo_add_node, "node_id", "pre_graph_raw")
delete_node = _command("delete_node", _undo_delete_node, "node_id", "snapshot", "pre_graph_raw")
rename = _command("rename", _undo_rename, "old_id", "new_id", "pre_graph_raw")
add_edge = _command("add_edge", _restore_graph, "pre_graph_raw")
remove_edge = _command("remove_edge", _restore_graph, "pre_graph_raw")
flip_edge = _command("flip_edge", _restore_graph, "pre_graph_raw")
save_notes = _command("save_notes", _undo_save_notes, "node_id", "old_content")
create_submap = _command("create_submap", _undo_create_submap, "node_id")
move_up = _command("move_up", _undo_move_up,
                   "parent_root", "moved_ids", "tree_snapshots", "src_pre_raw", "parent_pre_raw")
move_into = _command("move_into", _undo_move_into,
                     "target_node_id", "moved_ids", "tree_snapshots", "src_pre_raw", "target_pre_raw")
group_submap = _command("group_submap", _undo_group_submap,
                        "container_id", "moved_ids", "tree_snapshots", "pre_graph_raw")
