from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from filelock import FileLock


def patch_graph_json(path: Path, fn) -> None:  # type: ignore[type-arg]
    """Read graph.json at *path*, pass parsed dict to fn for in-place mutation, write back.
    Acquires a file lock so concurrent callbacks cannot corrupt the file.
    """
    with FileLock(path.with_suffix(".lock"), timeout=5):
        if path.is_file():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                data = {}
        else:
            data = {}
        fn(data)
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def read_edges(map_dir: Path) -> list[dict[str, Any]]:
    path = map_dir / "graph.json"
    if not path.is_file():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []
    raw = data.get("edges", [])
    out: list[dict[str, Any]] = []
    for e in raw:
        if isinstance(e, dict) and "source" in e and "target" in e:
            entry: dict[str, Any] = {"source": str(e["source"]), "target": str(e["target"])}
            if isinstance(e.get("label"), str) and e["label"].strip():
                entry["label"] = e["label"].strip()
            out.append(entry)
    return out


def read_graph_raw(map_dir: Path) -> str:
    path = map_dir / "graph.json"
    if not path.is_file():
        return '{"edges": []}\n'
    return path.read_text(encoding="utf-8")


def write_graph_raw(map_dir: Path, raw: str) -> None:
    map_dir.mkdir(parents=True, exist_ok=True)
    path = map_dir / "graph.json"
    with FileLock(path.with_suffix(".lock"), timeout=5):
        path.write_text(raw, encoding="utf-8")


def save_edges(map_dir: Path, edges: list) -> None:
    map_dir.mkdir(parents=True, exist_ok=True)
    seen: set[tuple[str, str]] = set()
    serial: list[dict[str, str]] = []
    for e in edges:
        if isinstance(e, dict):
            a, b = str(e["source"]), str(e["target"])
            label = str(e.get("label", "")).strip()
        else:
            a, b = str(e[0]), str(e[1])
            label = ""
        if a == b:
            continue
        if (a, b) in seen:
            continue
        seen.add((a, b))
        entry: dict[str, str] = {"source": a, "target": b}
        if label:
            entry["label"] = label
        serial.append(entry)
    def _apply(data: dict[str, Any]) -> None:
        data["edges"] = serial

    patch_graph_json(map_dir / "graph.json", _apply)
