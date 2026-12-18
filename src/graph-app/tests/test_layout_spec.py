import pytest
from graph_app.layout_spec import layout_by_name


def test_dagre():
    layout = layout_by_name("dagre")
    assert layout["name"] == "dagre"
    assert "rankDir" in layout


def test_breadthfirst():
    layout = layout_by_name("breadthfirst")
    assert layout["name"] == "breadthfirst"


def test_cose():
    layout = layout_by_name("cose")
    assert layout["name"] == "cose"


def test_grid():
    layout = layout_by_name("grid")
    assert layout["name"] == "grid"


def test_circle_default():
    layout = layout_by_name("circle")
    assert layout["name"] == "circle"


def test_unknown_falls_back_to_circle():
    layout = layout_by_name("nonexistent")
    assert layout["name"] == "circle"


def test_none_falls_back():
    layout = layout_by_name(None)
    assert layout["name"] == "circle"


def test_case_insensitive():
    layout = layout_by_name("DAGRE")
    assert layout["name"] == "dagre"
