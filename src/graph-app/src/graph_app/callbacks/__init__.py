"""Register all callback modules with the Dash app."""

from __future__ import annotations

from pathlib import Path

import dash

from graph_app.callbacks import (
    edge_cb,
    editor_cb,
    graph_cb,
    image_cb,
    move_cb,
    node_cb,
    notes_cb,
    position_cb,
    undo_cb,
)


def register_all(app: dash.Dash, map_dir: Path) -> None:
    graph_cb.register(app, map_dir)
    node_cb.register(app, map_dir)
    edge_cb.register(app, map_dir)
    notes_cb.register(app, map_dir)
    move_cb.register(app, map_dir)
    undo_cb.register(app, map_dir)
    editor_cb.register(app, map_dir)
    position_cb.register(app, map_dir)
    image_cb.register(app, map_dir)
