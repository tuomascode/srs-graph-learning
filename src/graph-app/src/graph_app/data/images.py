"""Node image helpers: list, save, and rewrite markdown image references."""

from __future__ import annotations

import re
from pathlib import Path

_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg"}
_LOCAL_IMG_RE = re.compile(
    r'(!\[[^\]]*\])\((?!https?://|/_images/)\.?/?([^/\)]+)\)',
)
# Matches exercise-node task/answer image filenames: image-{task|answer}-{nn}.{ext}
_EX_IMG_RE = re.compile(r'^image-(task|answer)-(\d{2,})\.[^.]+$')


def list_node_images(node_dir: Path) -> list[str]:
    """Return sorted image filenames present in *node_dir*, excluding exercise task/answer images."""
    if not node_dir.is_dir():
        return []
    return sorted(
        p.name for p in node_dir.iterdir()
        if p.is_file() and p.suffix.lower() in _IMAGE_EXTS and not _EX_IMG_RE.match(p.name)
    )


def save_node_image(node_dir: Path, data: bytes, ext: str) -> str:
    """Write *data* to the next unused ``image-NNN.ext`` in *node_dir* and return the filename."""
    ext = ext.lstrip(".")
    existing = {p.stem for p in node_dir.iterdir() if p.is_file() and p.stem.startswith("image-")}
    n = 1
    while f"image-{n:03d}" in existing:
        n += 1
    filename = f"image-{n:03d}.{ext}"
    (node_dir / filename).write_bytes(data)
    return filename


def delete_node_image(node_dir: Path, filename: str) -> None:
    """Delete *filename* from *node_dir* (no-op if the file is missing)."""
    p = node_dir / filename
    if p.is_file():
        p.unlink()


def rename_node_image(node_dir: Path, old_name: str, new_stem: str) -> str:
    """Rename *old_name* to ``new_stem + original_suffix`` and return the new filename."""
    if "/" in new_stem or ".." in new_stem:
        raise ValueError(f"Invalid stem: {new_stem!r}")
    new_name = new_stem + Path(old_name).suffix
    _rename_no_clobber(node_dir, old_name, new_name)
    return new_name


def _rename_no_clobber(node_dir: Path, old_name: str, new_name: str) -> None:
    if new_name != old_name and (node_dir / new_name).exists():
        raise ValueError(f"{new_name} already exists.")
    (node_dir / old_name).rename(node_dir / new_name)


def rewrite_image_refs(markdown: str, node_id: str) -> str:
    """Rewrite relative image paths in *markdown* to ``/_images/<node_id>/<filename>``."""
    def _replace(m: re.Match) -> str:
        return f"{m.group(1)}(/_images/{node_id}/{m.group(2)})"
    return _LOCAL_IMG_RE.sub(_replace, markdown)


# ---------------------------------------------------------------------------
# Exercise-node task/answer image helpers
#
# Exercise nodes are ordinary nodes (nodeType "exercise"); their task/answer
# images live directly in the node directory as image-{task|answer}-{nn}.ext.
# ---------------------------------------------------------------------------

def list_node_exercise_images(node_dir: Path) -> list[dict]:
    """Return sorted list of {filename, img_type, seq} task/answer images in *node_dir*."""
    if not node_dir.is_dir():
        return []
    result = []
    for p in node_dir.iterdir():
        if not p.is_file() or p.suffix.lower() not in _IMAGE_EXTS:
            continue
        m = _EX_IMG_RE.match(p.name)
        if m:
            result.append({"filename": p.name, "img_type": m.group(1), "seq": int(m.group(2))})
    return sorted(result, key=lambda d: (d["img_type"], d["seq"]))


def save_node_exercise_image(node_dir: Path, img_type: str, data: bytes, ext: str) -> str:
    """Save *data* as ``image-{img_type}-{nn:02d}.{ext}`` in *node_dir* and return filename."""
    if img_type not in ("task", "answer"):
        raise ValueError(f"img_type must be 'task' or 'answer', got {img_type!r}")
    ext = ext.lstrip(".")
    existing_seqs = {d["seq"] for d in list_node_exercise_images(node_dir) if d["img_type"] == img_type}
    n = 1
    while n in existing_seqs:
        n += 1
    filename = f"image-{img_type}-{n:02d}.{ext}"
    node_dir.mkdir(parents=True, exist_ok=True)
    (node_dir / filename).write_bytes(data)
    return filename


def delete_node_exercise_image(node_dir: Path, filename: str) -> None:
    """Delete *filename* from *node_dir* (no-op if missing)."""
    p = node_dir / filename
    if p.is_file():
        p.unlink()


def rename_node_exercise_image(node_dir: Path, old_name: str, new_type: str) -> str:
    """Retype exercise image to ``image-{new_type}-{seq}{ext}`` and return new filename."""
    if new_type not in ("task", "answer"):
        raise ValueError(f"img_type must be 'task' or 'answer', got {new_type!r}")
    m = _EX_IMG_RE.match(old_name)
    if not m:
        raise ValueError(f"Cannot parse exercise image filename: {old_name!r}")
    seq = m.group(2)
    ext = Path(old_name).suffix
    new_name = f"image-{new_type}-{seq}{ext}"
    _rename_no_clobber(node_dir, old_name, new_name)
    return new_name


def parse_node_exercise_image(filename: str) -> tuple[str, int] | None:
    """Parse (img_type, seq) from an exercise image filename, or None if not parseable."""
    m = _EX_IMG_RE.match(filename)
    if not m:
        return None
    return m.group(1), int(m.group(2))
