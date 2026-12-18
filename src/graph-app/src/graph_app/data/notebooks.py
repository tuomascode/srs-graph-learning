"""Jupyter notebook helpers: list a node's notebooks and normalise them for rendering.

Mirrors flash-card-app's src/lib/notebook.js so both apps render the same cells.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import quote

_ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
_BASE64_IMAGE_MIMES = ("image/png", "image/jpeg")
# Same character set JS encodeURIComponent leaves unescaped.
_URI_SAFE = "-_.!~*'()"


def list_node_notebooks(node_dir: Path) -> list[str]:
    """Return sorted ``*.ipynb`` filenames present in *node_dir*."""
    if not node_dir.is_dir():
        return []
    return sorted(p.name for p in node_dir.iterdir() if p.is_file() and p.suffix.lower() == ".ipynb")


def load_notebook(path: Path) -> dict | None:
    """Return the notebook JSON at *path*, or None when it is unreadable or not valid JSON."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None


def _join_text(v) -> str:
    if isinstance(v, list):
        return "".join(v)
    return v or ""


def _parse_rich_output(data: dict) -> dict | None:
    for mime in _BASE64_IMAGE_MIMES:
        if data.get(mime):
            b64 = re.sub(r"\s", "", _join_text(data[mime]))
            return {"kind": "image", "src": f"data:{mime};base64,{b64}"}
    if data.get("image/svg+xml"):
        svg = quote(_join_text(data["image/svg+xml"]), safe=_URI_SAFE)
        return {"kind": "image", "src": f"data:image/svg+xml;charset=utf-8,{svg}"}
    # text/html (e.g. pandas tables) is deliberately not rendered — raw HTML injection.
    if data.get("text/plain"):
        return {"kind": "text", "text": _join_text(data["text/plain"])}
    return None


def _parse_output(out: dict) -> dict | None:
    kind = out.get("output_type")
    if kind == "stream":
        return {"kind": "text", "text": _join_text(out.get("text"))}
    if kind == "error":
        tb = _ANSI_RE.sub("", "\n".join(out.get("traceback") or []))
        return {"kind": "error", "text": tb or f"{out.get('ename')}: {out.get('evalue')}"}
    if kind in ("display_data", "execute_result"):
        return _parse_rich_output(out.get("data") or {})
    return None


def parse_notebook(nb) -> list[dict]:
    """Normalise an nbformat-4 notebook into renderable cells.

    Returns ``[{"type": "markdown"|"code", "source", "execution_count"?, "outputs"}]``
    where each output is ``{"kind": "text"|"error", "text"}`` or ``{"kind": "image", "src"}``.
    """
    if not isinstance(nb, dict):
        return []
    cells = []
    for cell in nb.get("cells") or []:
        if cell.get("cell_type") == "markdown":
            cells.append({"type": "markdown", "source": _join_text(cell.get("source")), "outputs": []})
        elif cell.get("cell_type") == "code":
            outputs = [_parse_output(o) for o in cell.get("outputs") or []]
            cells.append({
                "type": "code",
                "source": _join_text(cell.get("source")),
                "execution_count": cell.get("execution_count"),
                "outputs": [o for o in outputs if o is not None],
            })
    return cells
