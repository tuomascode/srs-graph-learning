"""Harness for calling the app's registered Dash callbacks in-process.

Callbacks are closures inside each module's register(app, map_dir), so they
are reached through app.callback_map instead of being imported. This is the
only file that touches Dash internals (callback_map, __wrapped__,
context_value) — if a Dash upgrade changes them, test_cb_harness.py's canary
fails here first. Fixtures wrapping it live in conftest.py.
"""

from __future__ import annotations

import shutil
from contextvars import copy_context
from pathlib import Path

import dash
from dash._callback_context import context_value
from dash._utils import AttributeDict

TEST_GRAPH = Path(__file__).resolve().parents[4] / "graphs" / "test-graph"


def copy_test_graph(tmp_path: Path) -> Path:
    root = tmp_path / "map"
    shutil.copytree(TEST_GRAPH, root)
    return root


def server_callbacks(app: dash.Dash) -> dict[str, dict]:
    """callback_map entries of server-side callbacks, keyed by function name."""
    out: dict[str, dict] = {}
    for entry in app.callback_map.values():
        fn = getattr(entry.get("callback"), "__wrapped__", None)
        if fn is None:
            continue
        assert fn.__name__ not in out, f"duplicate callback name {fn.__name__}"
        out[fn.__name__] = entry
    return out


def make_cb(app: dash.Dash):
    """Returns cb(name, *args, triggered=None), which runs the named callback's original function.

    `triggered` is a prop id such as "btn-undo.n_clicks", exposed to the
    callback as dash.callback_context.triggered. Multi-output results are
    checked against the declared output count.
    """
    entries = server_callbacks(app)

    def call(name: str, *args, triggered: str | None = None):
        entry = entries[name]
        fn = entry["callback"].__wrapped__

        def run():
            if triggered is not None:
                context_value.set(AttributeDict(triggered_inputs=[{"prop_id": triggered, "value": 1}]))
            return fn(*args)

        result = copy_context().run(run)
        if isinstance(entry["output"], list) and result is not dash.no_update:
            n = len(entry["output"])
            assert isinstance(result, (tuple, list)) and len(result) == n, (
                f"{name} returned {len(result) if isinstance(result, (tuple, list)) else 'a single value'}, "
                f"declares {n} outputs"
            )
        return result

    def outputs(name: str, *args, triggered: str | None = None) -> dict:
        """Like call(), but returns {"component-id.property": value} for each output."""
        declared = entries[name]["output"]
        declared = declared if isinstance(declared, list) else [declared]
        result = call(name, *args, triggered=triggered)
        values = result if len(declared) > 1 else [result]
        if result is dash.no_update:
            values = [dash.no_update] * len(declared)
        return {f"{o.component_id}.{o.component_property}": v for o, v in zip(declared, values)}

    call.outputs = outputs
    return call


def fs_snapshot(root: Path) -> dict[str, bytes]:
    """Every file under root (relative path → bytes), ignoring filelock files."""
    return {
        str(p.relative_to(root)): p.read_bytes()
        for p in sorted(root.rglob("*"))
        if p.is_file() and p.suffix != ".lock"
    }
