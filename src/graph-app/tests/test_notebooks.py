"""Tests for data/notebooks.py — mirrors flash-card-app/tests/unit/notebook.test.js."""

import json

from graph_app.data.notebooks import list_node_notebooks, load_notebook, parse_notebook

# Trimmed from a real exercise notebook (exponential random variable statistics).
NOTEBOOK = {
    "nbformat": 4,
    "nbformat_minor": 5,
    "metadata": {"kernelspec": {"language": "python", "name": "python3"}},
    "cells": [
        {
            "cell_type": "code",
            "execution_count": 113,
            "metadata": {},
            "outputs": [],
            "source": ["import numpy as np\n", "import matplotlib.pyplot as plt"],
        },
        {"cell_type": "markdown", "metadata": {}, "source": ["Generate the sample and calculate $E[Y]$:"]},
        {
            "cell_type": "code",
            "execution_count": 114,
            "metadata": {},
            "outputs": [{"output_type": "stream", "name": "stdout", "text": ["Y mean: 1.661\n", "Y var: 4.710\n"]}],
            "source": "print(Y.mean())",
        },
        {
            "cell_type": "code",
            "execution_count": 115,
            "metadata": {},
            "outputs": [{
                "output_type": "display_data",
                "metadata": {},
                "data": {"image/png": "iVBORw0KGgo=\n", "text/plain": ["<Figure size 640x480 with 1 Axes>"]},
            }],
            "source": ["plt.hist(Y)"],
        },
    ],
}


# --- parse_notebook ---


def test_joins_source_and_keeps_cell_order():
    cells = parse_notebook(NOTEBOOK)
    assert [c["type"] for c in cells] == ["code", "markdown", "code", "code"]
    assert cells[0]["source"] == "import numpy as np\nimport matplotlib.pyplot as plt"
    assert cells[1]["source"] == "Generate the sample and calculate $E[Y]$:"
    assert cells[2]["source"] == "print(Y.mean())"


def test_keeps_execution_count_on_code_cells():
    cells = parse_notebook(NOTEBOOK)
    assert cells[0]["execution_count"] == 113
    assert "execution_count" not in cells[1]


def test_stream_output_becomes_text():
    assert parse_notebook(NOTEBOOK)[2]["outputs"] == [{"kind": "text", "text": "Y mean: 1.661\nY var: 4.710\n"}]


def test_image_wins_over_text_plain_as_base64_data_uri():
    assert parse_notebook(NOTEBOOK)[3]["outputs"] == [{"kind": "image", "src": "data:image/png;base64,iVBORw0KGgo="}]


def test_svg_is_uri_encoded_not_base64():
    [cell] = parse_notebook({"cells": [{
        "cell_type": "code", "source": "",
        "outputs": [{"output_type": "display_data", "data": {"image/svg+xml": ["<svg>", "</svg>"]}}],
    }]})
    assert cell["outputs"][0] == {"kind": "image", "src": "data:image/svg+xml;charset=utf-8,%3Csvg%3E%3C%2Fsvg%3E"}


def test_html_only_execute_result_falls_back_to_text_plain():
    [cell] = parse_notebook({"cells": [{
        "cell_type": "code", "source": "df",
        "outputs": [{"output_type": "execute_result", "data": {"text/html": "<table/>", "text/plain": "   a\n0  1"}}],
    }]})
    assert cell["outputs"] == [{"kind": "text", "text": "   a\n0  1"}]


def test_error_output_strips_ansi():
    [cell] = parse_notebook({"cells": [{
        "cell_type": "code", "source": "1/0",
        "outputs": [{
            "output_type": "error", "ename": "ZeroDivisionError", "evalue": "division by zero",
            "traceback": ["\x1b[0;31mZeroDivisionError\x1b[0m: division by zero"],
        }],
    }]})
    assert cell["outputs"] == [{"kind": "error", "text": "ZeroDivisionError: division by zero"}]


def test_drops_raw_cells_and_unsupported_outputs():
    cells = parse_notebook({"cells": [
        {"cell_type": "raw", "source": "raw"},
        {"cell_type": "code", "source": "w", "outputs": [
            {"output_type": "display_data", "data": {"application/vnd.jupyter.widget-view+json": {}}},
        ]},
    ]})
    assert len(cells) == 1
    assert cells[0]["outputs"] == []


def test_non_notebook_returns_empty():
    assert parse_notebook(None) == []
    assert parse_notebook({}) == []


# --- list_node_notebooks / load_notebook ---


def test_list_node_notebooks_sorted_files_only(tmp_path):
    (tmp_path / "b.ipynb").write_text("{}")
    (tmp_path / "a.IPYNB").write_text("{}")
    (tmp_path / "index.md").write_text("x")
    (tmp_path / ".ipynb_checkpoints").mkdir()
    assert list_node_notebooks(tmp_path) == ["a.IPYNB", "b.ipynb"]


def test_list_node_notebooks_missing_dir(tmp_path):
    assert list_node_notebooks(tmp_path / "nope") == []


def test_load_notebook_valid_and_invalid(tmp_path):
    good = tmp_path / "good.ipynb"
    good.write_text(json.dumps(NOTEBOOK))
    bad = tmp_path / "bad.ipynb"
    bad.write_text("{not json")
    assert load_notebook(good) == NOTEBOOK
    assert load_notebook(bad) is None
    assert load_notebook(tmp_path / "missing.ipynb") is None
