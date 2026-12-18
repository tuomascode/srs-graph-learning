"""Cytoscape stylesheet (Catppuccin Mocha)."""

from __future__ import annotations

from typing import Any

SS: list[dict[str, Any]] = [
    {
        "selector": "node",
        "style": {
            "label": "data(label)",
            "font-size": "9px",
            "text-wrap": "wrap",
            "text-max-width": "90px",
            "width": "data(size)",
            "height": "data(size)",
            "text-valign": "bottom",
            "text-halign": "center",
            "color": "#cdd6f4",
            "background-color": "#89b4fa",
            "border-width": "1px",
            "border-color": "#74c7ec",
            "border-style": "solid",
            # Full-node pie slot for the has-images flag (inactive → opacity 0)
            "pie-size": "100%",
            "pie-1-background-color": "#f5c2e7",  # right: has-images (pink)
            "pie-1-background-size": 50,
            "pie-1-background-opacity": 0,
        },
    },
    {
        # Unreview sub-graph: orange background; border reserved for selection only
        "selector": "node.has-submap",
        "style": {
            "background-color": "#fab387",
        },
    },
    {
        # In-review sub-graph: bright green overrides orange; implies has-submap
        "selector": "node.in-review",
        "style": {
            "background-color": "#a6e3a1",
        },
    },
    {
        # Exercise nodes: pink background; :not(.has-submap) keeps it off submap nodes
        "selector": "node.is-exercise:not(.has-submap)",
        "style": {
            "background-color": "#f5c2e7",
        },
    },
    {
        # Images: right half pink; :not(.has-submap) keeps pie off submap nodes
        "selector": "node.has-images:not(.has-submap)",
        "style": {
            "pie-1-background-opacity": 0.9,
        },
    },
    {
        "selector": "node.is-category",
        "style": {
            "border-color": "#cba6f7",
            "border-width": "2px",
        },
    },
    {
        "selector": "node.root",
        "style": {
            "shape": "diamond",
            "width": "22px",
            "height": "22px",
            "background-color": "#a6e3a1",
            "border-color": "#94e2d5",
        },
    },
    {
        "selector": "node.leaf",
        "style": {
            "background-color": "#cba6f7",
            "border-color": "#b4befe",
        },
    },
    {
        "selector": "node.cycle",
        "style": {
            "shape": "star",
            "width": "26px",
            "height": "26px",
            "background-color": "#f38ba8",
            "border-color": "#fab387",
            "border-width": "3px",
        },
    },
    {
        "selector": "node.highlighted",
        "style": {
            "border-width": "3px",
            "border-color": "#f9e2af",
        },
    },
    {"selector": "node.dimmed", "style": {"opacity": 0.10}},
    {
        "selector": "node.on-path",
        "style": {
            "background-color": "#f9e2af",
            "border-color": "#fab387",
            "border-width": "3px",
            "width": "24px",
            "height": "24px",
            "color": "#1e1e2e",
            "z-index": 10,
        },
    },
    {
        "selector": "node:selected",
        "style": {
            "border-color": "#f38ba8",
            "border-width": "3px",
            "border-style": "solid",
        },
    },
    {
        "selector": "edge",
        "style": {
            "curve-style": "bezier",
            "target-arrow-shape": "triangle",
            "target-arrow-color": "#45475a",
            "line-color": "#45475a",
            "width": 1.5,
            "label": "data(label)",
            "font-size": "8px",
            "color": "#6c7086",
            "text-rotation": "autorotate",
            "text-margin-y": "-6px",
        },
    },
    {
        "selector": "edge.on-path",
        "style": {
            "line-color": "#f9e2af",
            "width": 3,
            "z-index": 10,
        },
    },
    {"selector": "edge.dimmed", "style": {"opacity": 0.05}},
    {
        "selector": "edge:selected",
        "style": {
            "line-color": "#f9e2af",
            "width": 3,
        },
    },
    {"selector": "node[depth > 0]", "style": {"opacity": 0.75, "border-width": "1px"}},
    {"selector": "node[depth = 1]", "style": {"background-color": "#cba6f7", "border-color": "#b4befe"}},
    {"selector": "node[depth = 2]", "style": {"background-color": "#89dceb", "border-color": "#74c7ec"}},
    {"selector": "node[depth = 3]", "style": {"background-color": "#a6e3a1", "border-color": "#94e2d5"}},
    {"selector": "node[depth > 3]", "style": {"background-color": "#f5c2e7", "border-color": "#f38ba8"}},
]
