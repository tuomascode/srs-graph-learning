from __future__ import annotations

import base64
import shutil
from pathlib import Path

_BINARY_PREFIX = "__b64__:"


def snapshot_node_tree(map_dir: Path, node_id: str) -> dict[str, str]:
    node_dir = map_dir / node_id
    if not node_dir.is_dir():
        return {}
    snapshot: dict[str, str] = {}
    for path in node_dir.rglob("*"):
        if path.is_file():
            rel = path.relative_to(node_dir).as_posix()
            try:
                snapshot[rel] = path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, ValueError):
                snapshot[rel] = _BINARY_PREFIX + base64.b64encode(path.read_bytes()).decode()
    return snapshot


def restore_node_tree(map_dir: Path, node_id: str, snapshot: dict[str, str]) -> None:
    node_dir = map_dir / node_id
    if node_dir.exists():
        shutil.rmtree(node_dir)
    for rel, content in snapshot.items():
        target = node_dir / Path(rel)
        target.parent.mkdir(parents=True, exist_ok=True)
        if content.startswith(_BINARY_PREFIX):
            target.write_bytes(base64.b64decode(content[len(_BINARY_PREFIX):]))
        else:
            target.write_text(content, encoding="utf-8")
