"""MapService — single entry-point for all map filesystem operations.

Wraps the individual data/* functions with a pre-bound root Path.
Keeps filesystem details encapsulated so the storage backend can be
swapped without touching callers.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from graph_app.data.edges import read_edges, read_graph_raw, save_edges, write_graph_raw
from graph_app.data.move import move_nodes_into_submap, move_nodes_up
from graph_app.data.nodes import (
    add_concept,
    delete_concept_by_id,
    list_all_node_ids,
    list_exercise_nodes,
    read_node_positions,
    read_node_type,
    rename_node_dir,
    save_node_positions,
    save_node_type,
)
from graph_app.data.snapshot import restore_node_tree, snapshot_node_tree
from graph_app.data.submap import (
    create_submap,
    create_submap_from_nodes,
    load_expanded_elements,
    load_map_state,
    node_has_submap,
    read_learning_complete,
    set_learning_complete,
    to_cytoscape_elements,
)
from graph_app.data.images import (
    delete_node_exercise_image,
    delete_node_image,
    list_node_exercise_images,
    list_node_images,
    parse_node_exercise_image,
    rename_node_exercise_image,
    rename_node_image,
    rewrite_image_refs,
    save_node_exercise_image,
    save_node_image,
)
from graph_app.data.slugs import read_index_body, write_index_body


class MapService:
    """All filesystem operations for a single map directory."""

    def __init__(self, root: Path) -> None:
        self._root = root

    @property
    def root(self) -> Path:
        return self._root

    # --- graph state ---

    def load_map_state(self) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        return load_map_state(self._root)

    def load_expanded_elements(self, expand_depth: int = 0) -> list[dict[str, Any]]:
        return load_expanded_elements(self._root, expand_depth)

    def to_cytoscape_elements(
        self,
        nodes: list[dict[str, Any]],
        edges: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        return to_cytoscape_elements(nodes, edges)

    # --- nodes ---

    def add_concept(self, label: str) -> str:
        return add_concept(self._root, label)

    def delete_concept_by_id(self, node_id: str) -> bool:
        return delete_concept_by_id(self._root, node_id)

    def rename_node_dir(self, old_id: str, new_id: str) -> bool:
        return rename_node_dir(self._root, old_id, new_id)

    def read_node_type(self, slug: str) -> str:
        return read_node_type(self._root, slug)

    def save_node_type(self, slug: str, node_type: str) -> None:
        save_node_type(self._root, slug, node_type)

    def list_all_node_ids(self) -> list[str]:
        return list_all_node_ids(self._root)

    def list_exercise_nodes(self) -> list[str]:
        return list_exercise_nodes(self._root)

    def read_node_positions(self) -> dict[str, dict[str, float]]:
        return read_node_positions(self._root)

    def save_node_positions(self, positions: dict[str, dict[str, float]]) -> None:
        save_node_positions(self._root, positions)

    # --- submap ---

    def node_has_submap(self, node_id: str) -> bool:
        return node_has_submap(self._root, node_id)

    def create_submap(self, node_id: str) -> bool:
        return create_submap(self._root, node_id)

    def create_submap_from_nodes(self, container_slug: str, node_ids: list[str]) -> tuple[bool, str]:
        return create_submap_from_nodes(self._root, container_slug, node_ids)

    def read_learning_complete(self, node_id: str) -> bool:
        return read_learning_complete(self._root / node_id)

    def set_learning_complete(self, node_id: str, value: bool) -> None:
        set_learning_complete(self._root / node_id, value)

    # --- images ---

    def list_node_images(self, node_id: str) -> list[str]:
        return list_node_images(self._root / node_id)

    def save_node_image(self, node_id: str, data: bytes, ext: str) -> str:
        return save_node_image(self._root / node_id, data, ext)

    def delete_node_image(self, node_id: str, filename: str) -> None:
        delete_node_image(self._root / node_id, filename)

    def rename_node_image(self, node_id: str, old_name: str, new_stem: str) -> str:
        return rename_node_image(self._root / node_id, old_name, new_stem)

    def rewrite_image_refs(self, markdown: str, node_id: str) -> str:
        return rewrite_image_refs(markdown, node_id)

    # --- exercise-node task/answer images ---

    def list_node_exercise_images(self, node_id: str) -> list[dict]:
        return list_node_exercise_images(self._root / node_id)

    def save_node_exercise_image(self, node_id: str, img_type: str, data: bytes, ext: str) -> str:
        return save_node_exercise_image(self._root / node_id, img_type, data, ext)

    def delete_node_exercise_image(self, node_id: str, filename: str) -> None:
        delete_node_exercise_image(self._root / node_id, filename)

    def rename_node_exercise_image(self, node_id: str, old_name: str, new_type: str) -> str:
        return rename_node_exercise_image(self._root / node_id, old_name, new_type)

    def parse_node_exercise_image(self, filename: str):
        return parse_node_exercise_image(filename)

    # --- notes ---

    def read_index_body(self, node_id: str) -> str:
        return read_index_body(self._root, node_id)

    def write_index_body(self, node_id: str, body: str) -> None:
        write_index_body(self._root, node_id, body)

    # --- edges ---

    def read_edges(self) -> list[dict[str, Any]]:
        return read_edges(self._root)

    def save_edges(self, edges: list) -> None:
        save_edges(self._root, edges)

    def read_graph_raw(self) -> str:
        return read_graph_raw(self._root)

    def write_graph_raw(self, raw: str) -> None:
        write_graph_raw(self._root, raw)

    # --- snapshots ---

    def snapshot_node_tree(self, node_id: str) -> dict[str, str]:
        return snapshot_node_tree(self._root, node_id)

    def restore_node_tree(self, node_id: str, snapshot: dict[str, str]) -> None:
        restore_node_tree(self._root, node_id, snapshot)

    # --- move (cross-directory ops) ---

    def move_nodes_up(self, node_ids: list[str], parent_dir: Path) -> bool:
        return move_nodes_up(self._root, node_ids, parent_dir)

    def move_nodes_into_submap(self, node_ids: list[str], target_node_id: str) -> bool:
        return move_nodes_into_submap(self._root, node_ids, target_node_id)
