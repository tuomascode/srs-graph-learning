from __future__ import annotations

import json
import re
import threading
import uuid
from pathlib import Path

from graph_app.data.edges import patch_graph_json, read_edges, save_edges
from graph_app.data.slugs import slugify


def _unique_ids(labels: list[str]) -> list[tuple[str, str]]:
    used: dict[str, str] = {}
    result: list[tuple[str, str]] = []
    for label in labels:
        base = slugify(label) or "node"
        key = base
        n = 0
        while key in used:
            n += 1
            key = f"{base}-{n}"
        used[key] = label
        result.append((key, label))
    return result


def migrate_concepts_md(map_dir: Path) -> None:
    concepts_path = map_dir / "concepts.md"
    if not concepts_path.is_file():
        return
    lines = [line.strip() for line in concepts_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    pairs = _unique_ids(lines)
    for slug, _ in pairs:
        node_dir = map_dir / slug
        node_dir.mkdir(exist_ok=True)
        index = node_dir / "index.md"
        if not index.is_file():
            index.write_text("", encoding="utf-8")
    concepts_path.unlink()


_EX_FILENAME_RE = re.compile(r"^\d{2,}-(.+)\.md$")
_EX_IMG_RE = re.compile(r"^(.*)-image-(task|answer)-(\d{2,})\.[^.]+$")


def _unique_node_slug(map_dir: Path, base: str, reserved: set[str]) -> str:
    slug = base
    n = 0
    while (map_dir / slug).exists() or slug in reserved:
        n += 1
        slug = f"{base}-{n}"
    return slug


def migrate_node_exercises(map_dir: Path) -> None:
    """Move each `<node>/exercises/*.md` file into its own sibling node.

    Runs lazily/idempotently over the immediate children of *map_dir*. Python
    self-graded exercises (`.py` files from the retired exercise CLI)
    are left untouched; the `exercises/` directory is only removed once empty.
    """
    if not map_dir.is_dir():
        return
    child_dirs = sorted(
        d for d in map_dir.iterdir() if d.is_dir() and (d / "index.md").is_file()
    )
    reserved: set[str] = set()
    new_edges: list[tuple[str, str]] = []
    for node_dir in child_dirs:
        ex_dir = node_dir / "exercises"
        if not ex_dir.is_dir():
            continue
        md_files = sorted(f for f in ex_dir.iterdir() if f.is_file() and f.suffix == ".md")
        if not md_files:
            continue
        meta_path = node_dir / "flash-meta.json"
        meta: dict = {}
        meta_dirty = False
        if meta_path.is_file():
            try:
                meta = json.loads(meta_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                meta = {}

        for md_file in md_files:
            m = _EX_FILENAME_RE.match(md_file.name)
            base = slugify(m.group(1) if m else md_file.stem) or "node"
            new_slug = _unique_node_slug(map_dir, base, reserved)
            reserved.add(new_slug)
            new_dir = map_dir / new_slug
            new_dir.mkdir()
            (new_dir / "index.md").write_text(md_file.read_text(encoding="utf-8"), encoding="utf-8")

            def _set_exercise_type(data: dict, slug: str = new_slug) -> None:
                nodes_meta = data.get("nodes", {})
                if not isinstance(nodes_meta, dict):
                    nodes_meta = {}
                existing = nodes_meta.get(slug, {})
                if not isinstance(existing, dict):
                    existing = {}
                existing["nodeType"] = "exercise"
                nodes_meta[slug] = existing
                data["nodes"] = nodes_meta

            patch_graph_json(map_dir / "graph.json", _set_exercise_type)
            new_edges.append((node_dir.name, new_slug))

            stem = md_file.stem
            for img in list(ex_dir.iterdir()):
                if not img.is_file():
                    continue
                im = _EX_IMG_RE.match(img.name)
                if im and im.group(1) == stem:
                    img_type, seq, ext = im.group(2), im.group(3), img.suffix
                    img.rename(new_dir / f"image-{img_type}-{seq}{ext}")

            state = meta.get("exercises", {}).pop(md_file.name, None)
            if state is not None:
                meta_dirty = True
                now_state = {**state, "seenCount": state.get("seenCount", 0)}
                (new_dir / "flash-meta.json").write_text(
                    json.dumps(
                        {"schemaVersion": 3, "id": str(uuid.uuid4()), "cards": {"content": now_state}},
                        indent=2,
                    )
                    + "\n",
                    encoding="utf-8",
                )

            md_file.unlink()

        if meta_dirty:
            meta_path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")

        remaining = list(ex_dir.iterdir())
        if not remaining:
            ex_dir.rmdir()

    if new_edges:
        edges = read_edges(map_dir)
        edges.extend({"source": s, "target": t} for s, t in new_edges)
        save_edges(map_dir, edges)


_checked: set[Path] = set()
_checked_lock = threading.Lock()


def ensure_dir_mode(map_dir: Path) -> None:
    """Run one-time migrations for *map_dir*, guarded against concurrent Dash
    callbacks racing to migrate the same directory (e.g. two callbacks
    reading the same freshly-opened sub-map before either finishes)."""
    if map_dir in _checked:
        return
    with _checked_lock:
        if map_dir in _checked:  # re-check: another thread may have just finished
            return
        if (map_dir / "concepts.md").is_file():
            migrate_concepts_md(map_dir)
        migrate_node_exercises(map_dir)
        _checked.add(map_dir)
