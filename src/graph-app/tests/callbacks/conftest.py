"""Fixtures for callback tests; the harness itself is in cb_harness.py."""

from __future__ import annotations

from pathlib import Path

import dash
import pytest

from cb_harness import copy_test_graph, make_cb
from graph_app.app import create_app


@pytest.fixture
def map_dir(tmp_path: Path) -> Path:
    return copy_test_graph(tmp_path)


@pytest.fixture
def app(map_dir: Path) -> dash.Dash:
    return create_app(map_dir)


@pytest.fixture
def cb(app: dash.Dash):
    return make_cb(app)
