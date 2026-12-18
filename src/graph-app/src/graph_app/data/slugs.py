from __future__ import annotations

import re
from pathlib import Path

_SLUG_RE = re.compile(r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?$")


def humanise_slug(slug: str) -> str:
    return slug.replace("-", " ").title()


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower().strip())
    s = s.strip("-")
    return s


def valid_slug(name: str) -> bool:
    return bool(_SLUG_RE.match(name))


def read_index_body(map_dir: Path, node_id: str) -> str:
    index = map_dir / node_id / "index.md"
    if not index.is_file():
        return ""
    return index.read_text(encoding="utf-8").strip()


def write_index_body(map_dir: Path, node_id: str, body: str) -> None:
    index = map_dir / node_id / "index.md"
    if not index.is_file():
        return
    body = body.strip()
    index.write_text(body + "\n" if body else "", encoding="utf-8")
