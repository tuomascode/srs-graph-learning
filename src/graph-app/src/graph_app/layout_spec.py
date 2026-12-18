"""Cytoscape layout options for the layout dropdown."""

from __future__ import annotations

from typing import Any


def layout_by_name(name: str) -> dict[str, Any]:
    n = (name or "circle").lower().strip()
    if n == "dagre":
        return {"name": "dagre", "rankDir": "LR", "nodeSep": 40, "rankSep": 120}
    if n == "breadthfirst":
        return {"name": "breadthfirst", "spacingFactor": 1.2, "padding": 30}
    if n == "cose":
        return {"name": "cose", "padding": 30}
    if n == "grid":
        return {"name": "grid", "padding": 30}
    if n == "preset":
        return {"name": "preset"}
    return {"name": "circle", "padding": 30}
