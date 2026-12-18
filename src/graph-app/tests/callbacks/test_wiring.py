"""Every component id a callback refers to must exist in the layout.

Dash only reports a missing id in the browser console at runtime, so a typo
in state.py or a component removed from layout.py otherwise ships silently.
"""

from graph_app.layout import build_layout

# In the layout but used by no Python callback: drag handles for assets/panel_resize.js.
JS_ONLY_IDS = {"left-panel-resize", "right-panel-resize"}
# Referenced by nothing at all (no callback, JS or CSS) as of 2026-10-28:
# two never-read dcc.Stores and an unused Div id. Candidates for removal.
UNREFERENCED_IDS = {"editor-open", "node-type-store", "left-notes-section"}


def _layout_ids(component) -> set[str]:
    ids: set[str] = set()

    def walk(c):
        if isinstance(c, (list, tuple)):
            for x in c:
                walk(x)
            return
        if hasattr(c, "to_plotly_json"):
            if getattr(c, "id", None):
                ids.add(c.id)
            walk(getattr(c, "children", None))

    walk(component)
    return ids


def _callback_ids(app) -> set[str]:
    ids: set[str] = set()
    for entry in app.callback_map.values():
        outputs = entry["output"] if isinstance(entry["output"], list) else [entry["output"]]
        ids.update(o.component_id for o in outputs)
        ids.update(dep["id"] for dep in entry["inputs"] + entry["state"])
    return ids


def test_every_callback_id_exists_in_layout(app, map_dir):
    missing = _callback_ids(app) - _layout_ids(build_layout(map_dir))
    assert not missing, f"callbacks reference ids missing from the layout: {sorted(missing)}"


def test_unused_layout_ids_are_known(app, map_dir):
    unused = _layout_ids(build_layout(map_dir)) - _callback_ids(app)
    assert unused == JS_ONLY_IDS | UNREFERENCED_IDS
