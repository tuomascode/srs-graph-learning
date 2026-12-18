"""Full Dash layout tree. No callbacks defined here."""

from __future__ import annotations

from pathlib import Path
from typing import NamedTuple

import dash_cytoscape as cyto
from dash import dcc, html

from graph_app import state as S
from graph_app import ui_styles as uis
from graph_app.callbacks._helpers import breadcrumb_children, inject_saved_positions, map_mtime
from graph_app.data.service import MapService
from graph_app.layout_spec import layout_by_name
from graph_app.stylesheet import SS


class LayoutState(NamedTuple):
    nodes: list
    edges: list
    elements: list
    n_nodes: int
    n_edges: int
    nav_stack: list
    has_positions: bool = False


def _initial_layout_state(map_dir: Path) -> LayoutState:
    svc = MapService(map_dir)
    nodes, edges = svc.load_map_state()
    elements = svc.to_cytoscape_elements(nodes, edges)
    # Inject saved positions only into the startup elements. Subsequent
    # get_elements() calls (FS_POLL, mutations) omit positions so Cytoscape
    # preserves wherever the user dragged nodes instead of snapping back.
    has_positions = inject_saved_positions(elements, map_dir)
    return LayoutState(
        nodes=nodes,
        edges=edges,
        elements=elements,
        n_nodes=len(nodes),
        n_edges=len(edges),
        nav_stack=[str(map_dir)],
        has_positions=has_positions,
    )

LAYOUT_OPTIONS = ["dagre", "breadthfirst", "cose", "circle", "grid"]

_FIELD_STYLE = {
    "width": "100%",
    "fontSize": "11px",
    "padding": "6px",
    "background": "#313244",
    "color": "#cdd6f4",
    "border": "1px solid #45475a",
    "borderRadius": "4px",
    "boxSizing": "border-box",
}

_SUBMAP_DIALOG_HIDDEN = {"display": "none"}


def build_layout(map_dir: Path) -> html.Div:
    state = _initial_layout_state(map_dir)
    initial_elements = state.elements
    n_nodes, n_edges = state.n_nodes, state.n_edges
    initial_layout = layout_by_name("preset" if state.has_positions else "cose")
    initial_nav_stack = state.nav_stack

    return html.Div(
        style=uis.page_shell_style(),
        children=[
            # Toolbar
            html.Div(
                style=uis.toolbar_style(),
                children=[
                    html.Div(id=S.BREADCRUMB, children=breadcrumb_children(initial_nav_stack)),
                    html.Button("← Back", id=S.BTN_BACK, n_clicks=0, style=uis.BACK_BTN_HIDDEN),
                    html.Span("│", style={"opacity": "0.3"}),
                    html.Span(
                        f"{n_nodes} nodes · {n_edges} edges",
                        id=S.TOOLBAR_COUNTS,
                        style={"fontSize": "11px", "opacity": "0.6"},
                    ),
                    html.Span("│", style={"opacity": "0.3"}),
                    html.Button(
                        "Undo [z]",
                        id=S.BTN_UNDO,
                        n_clicks=0,
                        style={
                            **uis.filter_btn_style("#a6adc8"),
                            "fontSize": "10px",
                            "padding": "3px 10px",
                            "opacity": "0.35",
                        },
                    ),
                    html.Span("│", style={"opacity": "0.3"}),
                    html.Span("Layout:", style={"fontSize": "11px", "opacity": "0.7"}),
                    dcc.Dropdown(
                        id=S.LAYOUT_PICKER,
                        options=[{"label": n.capitalize(), "value": n} for n in LAYOUT_OPTIONS],
                        value="cose",
                        clearable=False,
                        style={"width": "160px", "fontSize": "11px", "colorScheme": "dark"},
                    ),
                    html.Button(
                        "↺ Layout [l]",
                        id=S.BTN_APPLY_LAYOUT,
                        n_clicks=0,
                        style={
                            **uis.filter_btn_style("#a6adc8"),
                            "fontSize": "10px",
                            "padding": "3px 10px",
                        },
                    ),
                    html.Button(
                        "Load positions [w]",
                        id=S.BTN_LOAD_POSITIONS,
                        n_clicks=0,
                        style={
                            **uis.filter_btn_style("#89b4fa"),
                            "fontSize": "10px",
                            "padding": "3px 10px",
                        },
                    ),
                    html.Button(
                        "Save positions [⇧W]",
                        id=S.BTN_SAVE_POSITIONS,
                        n_clicks=0,
                        style={
                            **uis.filter_btn_style("#a6e3a1"),
                            "fontSize": "10px",
                            "padding": "3px 10px",
                        },
                    ),
                    html.Span("│", style={"opacity": "0.3"}),
                    html.Button(
                        "Expand ▶ [x]",
                        id=S.BTN_EXPAND,
                        n_clicks=0,
                        style={
                            **uis.filter_btn_style("#89dceb"),
                            "fontSize": "10px",
                            "padding": "3px 10px",
                        },
                    ),
                    html.Button(
                        "Collapse ◀",
                        id=S.BTN_COLLAPSE,
                        n_clicks=0,
                        style={
                            **uis.filter_btn_style("#f38ba8"),
                            "fontSize": "10px",
                            "padding": "3px 10px",
                        },
                    ),
                    html.Span("", id=S.EXPAND_DEPTH_LABEL, style={"fontSize": "10px", "opacity": "0.6"}),
                    html.Span("│", style={"opacity": "0.3"}),
                    html.Button(
                        "Display node [p]",
                        id=S.BTN_DISPLAY_NODE,
                        n_clicks=0,
                        style={
                            **uis.filter_btn_style("#cba6f7"),
                            "fontSize": "10px",
                            "padding": "3px 10px",
                        },
                    ),
                    html.Button(
                        "Exercises [q]",
                        id=S.BTN_EDITOR_OPEN,
                        n_clicks=0,
                        style={
                            **uis.filter_btn_style("#89dceb"),
                            "fontSize": "10px",
                            "padding": "3px 10px",
                        },
                    ),
                ],
            ),
            # Main row
            html.Div(
                style=uis.main_row_style(),
                children=[
                    # Left preview panel
                    html.Div(
                        id=S.LEFT_NODE_PANEL,
                        style=uis.left_panel_style(),
                        children=[
                            # Top section: shows node notes OR rendered exercise content
                            html.Div(
                                id=S.LEFT_NOTES_SECTION,
                                style=uis.left_notes_section_style(),
                                children=[
                                    html.P(
                                        id=S.LEFT_PANEL_TITLE,
                                        children="",
                                        style={
                                            "fontSize": "10px",
                                            "color": "#cba6f7",
                                            "margin": "0 0 8px",
                                            "textTransform": "uppercase",
                                            "letterSpacing": "0.04em",
                                        },
                                    ),
                                    html.Hr(style={"borderColor": "#313244", "margin": "0 0 12px"}),
                                    dcc.Markdown(id=S.NODE_PREVIEW_MD, mathjax=True, children=""),
                                    html.Div(id=S.NODE_IMAGES, style={"marginTop": "8px"}),
                                    html.Div(id=S.NODE_NOTEBOOKS, style={"marginTop": "8px"}),
                                ],
                            ),
                            # Inside the panel so it hides with it when "p" toggles the panel off
                            html.Div(id=S.LEFT_PANEL_RESIZE, className="km-resize-handle km-resize-handle-left"),
                        ],
                    ),
                    # Cytoscape graph
                    cyto.Cytoscape(
                        id=S.CYTO,
                        elements=initial_elements,
                        stylesheet=SS,
                        layout=initial_layout,
                        style=uis.cytoscape_style(),
                        autoungrabify=False,
                        autounselectify=False,
                        minZoom=0.05,
                        maxZoom=4.0,
                        wheelSensitivity=0.15,
                        boxSelectionEnabled=True,
                        autoRefreshLayout=False,
                    ),
                    # Sibling, not child: the right panel scrolls, which would carry an absolute handle with it
                    html.Div(id=S.RIGHT_PANEL_RESIZE, className="km-resize-handle"),
                    # Right side panel
                    html.Div(
                        style=uis.side_panel_style(),
                        children=[
                            # Nodes section
                            html.P(
                                "Nodes",
                                style={
                                    "fontSize": "10px",
                                    "color": "#94e2d5",
                                    "margin": "0 0 6px",
                                    "textTransform": "uppercase",
                                    "letterSpacing": "0.04em",
                                },
                            ),
                            html.Button(
                                "+ New node [n]",
                                id=S.BTN_NEW_NODE_OPEN,
                                n_clicks=0,
                                style={**uis.filter_btn_style("#94e2d5"), "marginBottom": "4px"},
                            ),
                            html.P(
                                "n: open dialog · 1/2: pick type · Enter: add",
                                style={"fontSize": "9px", "opacity": "0.45", "margin": "0 0 8px"},
                            ),
                            html.Button(
                                "Delete node [d]",
                                id=S.BTN_DELETE_NODE,
                                n_clicks=0,
                                style={**uis.filter_btn_style("#f38ba8"), "marginBottom": "8px"},
                            ),
                            dcc.Input(
                                id=S.RENAME_LABEL,
                                type="text",
                                placeholder="Select a node to rename…",
                                debounce=False,
                                n_submit=0,
                                style={**_FIELD_STYLE, "marginBottom": "6px"},
                            ),
                            html.Button(
                                "Rename node [Enter]",
                                id=S.BTN_RENAME_NODE,
                                n_clicks=0,
                                style={**uis.filter_btn_style("#f9e2af"), "marginBottom": "8px"},
                            ),
                            html.Button(
                                "Open sub-map ▶ [o]",
                                id=S.BTN_OPEN_SUBMAP,
                                n_clicks=0,
                                style=uis.SUBMAP_BTN_HIDDEN,
                            ),
                            html.Button(
                                "Create sub-map",
                                id=S.BTN_CREATE_SUBMAP,
                                n_clicks=0,
                                style=uis.CREATE_SUBMAP_BTN_HIDDEN,
                            ),
                            html.Button(
                                "Group into sub-map [o]",
                                id=S.BTN_GROUP_SUBMAP,
                                n_clicks=0,
                                style=uis.GROUP_SUBMAP_BTN_HIDDEN,
                            ),
                            html.Button(
                                "Add to review",
                                id=S.BTN_MARK_COMPLETE,
                                n_clicks=0,
                                style=uis.MARK_COMPLETE_BTN_HIDDEN,
                            ),
                            html.Div(
                                id=S.MOVE_NODES_SECTION,
                                style=uis.MOVE_SECTION_HIDDEN,
                                children=[
                                    html.P(
                                        "Move selected",
                                        style={
                                            "fontSize": "10px",
                                            "color": "#fab387",
                                            "margin": "8px 0 4px",
                                            "textTransform": "uppercase",
                                            "letterSpacing": "0.04em",
                                        },
                                    ),
                                    html.Button(
                                        "Move up ↑ [u]",
                                        id=S.BTN_MOVE_UP,
                                        n_clicks=0,
                                        style=uis.MOVE_UP_BTN_HIDDEN,
                                    ),
                                    dcc.Dropdown(
                                        id=S.MOVE_INTO_TARGET,
                                        placeholder="Move into node…",
                                        clearable=True,
                                        style={"fontSize": "11px", "colorScheme": "dark", "marginBottom": "4px"},
                                    ),
                                    html.Button(
                                        "Move into [m]",
                                        id=S.BTN_MOVE_INTO,
                                        n_clicks=0,
                                        style={**uis.filter_btn_style("#b4befe"), "width": "100%"},
                                    ),
                                ],
                            ),
                            html.P(
                                "Left-click: select · right-click: toggle · drag: box-select.",
                                style={"opacity": "0.5", "fontSize": "10px", "marginTop": "6px"},
                            ),
                            # Metadata section
                            html.P(
                                "Metadata",
                                style={
                                    "fontSize": "10px",
                                    "color": "#cba6f7",
                                    "margin": "16px 0 6px",
                                    "textTransform": "uppercase",
                                    "letterSpacing": "0.04em",
                                },
                            ),
                            html.P(
                                "Select one node to edit its notes.",
                                style={"opacity": "0.55", "fontSize": "10px", "marginTop": 0},
                            ),
                            dcc.Input(
                                id=S.FILEPATH_DISPLAY,
                                value="",
                                readOnly=True,
                                style={
                                    **_FIELD_STYLE,
                                    "fontSize": "9px",
                                    "fontFamily": "monospace",
                                    "marginBottom": "8px",
                                    "cursor": "text",
                                    "opacity": "0.6",
                                },
                            ),
                            html.Label(
                                "Node type",
                                style={"fontSize": "10px", "opacity": "0.75", "display": "block", "marginBottom": "3px"},
                            ),
                            dcc.Dropdown(
                                id=S.NODE_TYPE_DROPDOWN,
                                options=[
                                    {"label": "Content", "value": "content"},
                                    {"label": "Category", "value": "category"},
                                ],
                                value="content",
                                clearable=False,
                                style={"fontSize": "11px", "colorScheme": "dark", "marginBottom": "8px"},
                            ),
                            html.Label(
                                "Notes (index.md)",
                                style={"fontSize": "10px", "opacity": "0.75", "display": "block", "marginBottom": "3px"},
                            ),
                            dcc.Textarea(
                                id=S.META_SUMMARY,
                                style={**_FIELD_STYLE, "minHeight": "216px", "resize": "vertical"},
                            ),
                            html.Button(
                                "Save [s]",
                                id=S.BTN_SAVE_META,
                                n_clicks=0,
                                style={**uis.filter_btn_style("#cba6f7"), "marginTop": "6px"},
                            ),
                            # Image management section (shown when node has images)
                            html.Div(
                                id=S.IMAGE_MANAGE_SECTION,
                                style={"display": "none"},
                                children=[
                                    html.P(
                                        "Images",
                                        style={
                                            "fontSize": "10px",
                                            "color": "#89dceb",
                                            "margin": "16px 0 6px",
                                            "textTransform": "uppercase",
                                            "letterSpacing": "0.04em",
                                        },
                                    ),
                                    dcc.Dropdown(
                                        id=S.IMAGE_LIST_DD,
                                        placeholder="Select image…",
                                        clearable=False,
                                        style={"fontSize": "11px", "colorScheme": "dark", "marginBottom": "6px"},
                                    ),
                                    html.Button(
                                        "Delete image",
                                        id=S.BTN_IMAGE_DELETE,
                                        n_clicks=0,
                                        style={**uis.filter_btn_style("#f38ba8"), "marginBottom": "6px", "width": "100%"},
                                    ),
                                    dcc.Input(
                                        id=S.IMAGE_RENAME_INPUT,
                                        type="text",
                                        placeholder="New name (no extension)…",
                                        debounce=False,
                                        n_submit=0,
                                        style={**_FIELD_STYLE, "marginBottom": "6px"},
                                    ),
                                    html.Button(
                                        "Rename image",
                                        id=S.BTN_IMAGE_RENAME,
                                        n_clicks=0,
                                        style={**uis.filter_btn_style("#f9e2af"), "width": "100%"},
                                    ),
                                ],
                            ),
                            # Connect section
                            html.P(
                                "Connect",
                                style={
                                    "fontSize": "10px",
                                    "color": uis.ACCENT_BLUE,
                                    "margin": "16px 0 4px",
                                    "textTransform": "uppercase",
                                    "letterSpacing": "0.04em",
                                },
                            ),
                            html.Button(
                                "Add edge [e]",
                                id=S.BTN_ADD_EDGE,
                                n_clicks=0,
                                style={**uis.filter_btn_style("#a6e3a1"), "marginTop": "2px"},
                            ),
                            html.Button(
                                "Flip edge [f]",
                                id=S.BTN_FLIP_EDGE,
                                n_clicks=0,
                                style={**uis.filter_btn_style("#f9e2af"), "marginTop": "4px"},
                            ),
                            # Decouple section
                            html.P(
                                "Decouple",
                                style={
                                    "fontSize": "10px",
                                    "color": uis.ACCENT_PEACH,
                                    "margin": "12px 0 4px",
                                    "textTransform": "uppercase",
                                    "letterSpacing": "0.04em",
                                },
                            ),
                            html.Hr(style={"borderColor": uis.BORDER_SUBTLE, "margin": "12px 0"}),
                            uis.dot("#89b4fa", "Concept (node)"),
                            uis.dot("#45475a", "Directed link (edge)"),
                            html.Hr(style={"borderColor": uis.BORDER_SUBTLE, "margin": "12px 0"}),
                            html.Button(
                                "Remove edge(s) [r]",
                                id=S.BTN_REMOVE_EDGES,
                                n_clicks=0,
                                style=uis.filter_btn_style("#f38ba8"),
                            ),
                            html.Div(
                                id=S.STATUS,
                                style={"marginTop": "10px", "fontSize": "11px", "opacity": "0.85", "lineHeight": "1.4"},
                            ),
                        ],
                    ),
                ],
            ),
            # Full-page exercise editor overlay
            html.Div(
                id="editor-page",
                style={"position": "fixed", "top": 0, "left": 0, "right": 0, "bottom": 0, "zIndex": 200, "background": uis.BG_PAGE, "display": "none", "flexDirection": "column"},
                children=[
                    # Header
                    html.Div(
                        style={"display": "flex", "alignItems": "center", "justifyContent": "space-between", "padding": "6px 14px", "background": uis.BG_PANEL, "borderBottom": f"1px solid {uis.BORDER_SUBTLE}", "flexShrink": 0},
                        children=[
                            html.Span("Exercise Editor", style={"fontSize": "13px", "fontWeight": "600", "color": uis.FG_TEXT}),
                            html.Button("✕ Close [q]", id=S.BTN_EDITOR_CLOSE, n_clicks=0, style={**uis.filter_btn_style("#f38ba8"), "fontSize": "10px", "padding": "3px 10px"}),
                        ],
                    ),
                    # Controls bar
                    html.Div(
                        style={"display": "flex", "gap": "8px", "alignItems": "center", "padding": "6px 14px", "background": uis.BG_PANEL, "borderBottom": f"1px solid {uis.BORDER_SUBTLE}", "flexShrink": 0, "flexWrap": "wrap"},
                        children=[
                            html.Span("Exercise node:", style={"fontSize": "11px", "opacity": "0.7"}),
                            dcc.Dropdown(id=S.EDITOR_NODE_DD, placeholder="Select exercise node…", clearable=True, style={"width": "300px", "fontSize": "11px", "colorScheme": "dark"}),
                            html.Button("Delete", id=S.BTN_EDITOR_DELETE, n_clicks=0, style=uis.filter_btn_style("#f38ba8")),
                            html.Button("Save [Ctrl+S]", id=S.BTN_EDITOR_SAVE, n_clicks=0, style=uis.filter_btn_style("#cba6f7")),
                            html.Button("◀ [ prev", id=S.BTN_EDITOR_EX_PREV, n_clicks=0, style={**uis.filter_btn_style("#a6adc8"), "fontSize": "10px", "padding": "3px 8px"}),
                            html.Button("next ] ▶", id=S.BTN_EDITOR_EX_NEXT, n_clicks=0, style={**uis.filter_btn_style("#a6adc8"), "fontSize": "10px", "padding": "3px 8px"}),
                            html.Div(id=S.EDITOR_STATUS, style={"fontSize": "11px", "opacity": "0.8", "color": "#a6adc8"}),
                        ],
                    ),
                    # Image management row
                    html.Div(
                        style={"display": "flex", "gap": "8px", "alignItems": "center", "padding": "4px 14px 6px", "background": uis.BG_PANEL, "borderBottom": f"1px solid {uis.BORDER_SUBTLE}", "flexShrink": 0, "flexWrap": "wrap"},
                        children=[
                            html.Span("Image:", style={"fontSize": "11px", "opacity": "0.7"}),
                            dcc.Dropdown(
                                id=S.EDITOR_IMAGE_DD,
                                placeholder="No images",
                                clearable=False,
                                style={"width": "280px", "fontSize": "11px", "colorScheme": "dark"},
                            ),
                            dcc.Dropdown(
                                id=S.EDITOR_IMAGE_TYPE_DD,
                                options=[{"label": "task", "value": "task"}, {"label": "answer", "value": "answer"}],
                                value="task",
                                clearable=False,
                                style={"width": "100px", "fontSize": "11px", "colorScheme": "dark"},
                            ),
                            html.Button("Paste task", id=S.BTN_EDITOR_PASTE_TASK, n_clicks=0, style=uis.filter_btn_style("#89dceb")),
                            html.Button("Paste answer", id=S.BTN_EDITOR_PASTE_ANSWER, n_clicks=0, style=uis.filter_btn_style("#cba6f7")),
                            html.Button("Delete image", id=S.BTN_EDITOR_IMAGE_DELETE, n_clicks=0, style=uis.filter_btn_style("#f38ba8")),
                            html.Button("Retype", id=S.BTN_EDITOR_IMAGE_RENAME, n_clicks=0, style=uis.filter_btn_style("#f9e2af")),
                        ],
                    ),
                    # Split panes
                    html.Div(
                        style={"display": "flex", "flex": "1", "overflow": "hidden", "minHeight": 0},
                        children=[
                            # Editor pane
                            html.Div(
                                style={"flex": "1", "display": "flex", "flexDirection": "column", "borderRight": f"1px solid {uis.BORDER_SUBTLE}", "padding": "8px"},
                                children=[
                                    html.P("Edit", style={"fontSize": "10px", "color": "#89dceb", "margin": "0 0 4px", "textTransform": "uppercase", "letterSpacing": "0.04em", "flexShrink": 0}),
                                    dcc.Textarea(
                                        id=S.EDITOR_TEXTAREA,
                                        style={"flex": "1", "width": "100%", "resize": "none", "background": "#181825", "color": "#cdd6f4", "border": "1px solid #313244", "borderRadius": "4px", "fontFamily": "monospace", "fontSize": "13px", "padding": "8px", "boxSizing": "border-box", "minHeight": 0},
                                    ),
                                ],
                            ),
                            # Preview pane
                            html.Div(
                                style={"flex": "1", "overflowY": "auto", "padding": "8px 16px"},
                                children=[
                                    html.P("Preview", style={"fontSize": "10px", "color": "#cba6f7", "margin": "0 0 4px", "textTransform": "uppercase", "letterSpacing": "0.04em"}),
                                    dcc.Markdown(id=S.EDITOR_PREVIEW_MD, mathjax=True, children=""),
                                    html.Div(id=S.EDITOR_IMAGES, style={"marginTop": "8px"}),
                                    html.Div(id=S.EDITOR_NOTEBOOKS, style={"marginTop": "8px"}),
                                ],
                            ),
                        ],
                    ),
                ],
            ),
            # Group-into-submap modal dialog
            html.Div(
                id=S.SUBMAP_DIALOG,
                style={**_SUBMAP_DIALOG_HIDDEN, "position": "fixed", "top": 0, "left": 0, "right": 0, "bottom": 0, "zIndex": 300, "alignItems": "center", "justifyContent": "center", "background": "rgba(0,0,0,0.6)"},
                children=[
                    html.Div(
                        style={"background": uis.BG_PANEL, "border": f"1px solid {uis.BORDER_SUBTLE}", "borderRadius": "8px", "padding": "20px", "minWidth": "360px", "maxWidth": "480px"},
                        children=[
                            html.P(id=S.SUBMAP_DIALOG_TITLE, children="", style={"fontSize": "13px", "fontWeight": "600", "color": uis.FG_TEXT, "margin": "0 0 12px"}),
                            html.Label("Container node name", style={"fontSize": "10px", "opacity": "0.75", "display": "block", "marginBottom": "4px"}),
                            dcc.Input(
                                id=S.SUBMAP_DIALOG_INPUT,
                                type="text",
                                placeholder="new-submap-name…",
                                debounce=False,
                                n_submit=0,
                                style={**_FIELD_STYLE, "marginBottom": "10px"},
                            ),
                            html.Div(id=S.SUBMAP_DIALOG_STATUS, children="", style={"fontSize": "11px", "color": "#f38ba8", "marginBottom": "10px", "minHeight": "16px"}),
                            html.Div(
                                style={"display": "flex", "gap": "8px", "justifyContent": "flex-end"},
                                children=[
                                    html.Button("Cancel", id=S.BTN_SUBMAP_DIALOG_CANCEL, n_clicks=0, style={**uis.filter_btn_style("#a6adc8"), "fontSize": "11px"}),
                                    html.Button("Create sub-map", id=S.BTN_SUBMAP_DIALOG_CONFIRM, n_clicks=0, style={**uis.filter_btn_style("#f5c2e7"), "fontSize": "11px"}),
                                ],
                            ),
                        ],
                    ),
                ],
            ),
            # New-node type dialog
            html.Div(
                id=S.NODE_TYPE_DIALOG,
                style={**_SUBMAP_DIALOG_HIDDEN, "position": "fixed", "top": 0, "left": 0, "right": 0, "bottom": 0, "zIndex": 300, "alignItems": "center", "justifyContent": "center", "background": "rgba(0,0,0,0.6)"},
                children=[
                    html.Div(
                        style={"background": uis.BG_PANEL, "border": f"1px solid {uis.BORDER_SUBTLE}", "borderRadius": "8px", "padding": "20px", "minWidth": "360px", "maxWidth": "480px"},
                        children=[
                            html.P("Create new node", style={"fontSize": "13px", "fontWeight": "600", "color": uis.FG_TEXT, "margin": "0 0 12px"}),
                            html.Label("Type", style={"fontSize": "10px", "opacity": "0.75", "display": "block", "marginBottom": "4px"}),
                            html.Div(
                                style={"display": "flex", "gap": "8px", "marginBottom": "12px"},
                                children=[
                                    html.Button("Content node [1]", id=S.BTN_NODE_TYPE_CONTENT, n_clicks=0, style={**uis.filter_btn_style("#94e2d5"), "flex": "1"}),
                                    html.Button("Exercise node [2]", id=S.BTN_NODE_TYPE_EXERCISE, n_clicks=0, style={**uis.filter_btn_style("#a6adc8"), "flex": "1"}),
                                ],
                            ),
                            html.Label("Name", style={"fontSize": "10px", "opacity": "0.75", "display": "block", "marginBottom": "4px"}),
                            dcc.Input(
                                id=S.NEW_NODE_NAME,
                                type="text",
                                placeholder="new-node-name…",
                                debounce=False,
                                n_submit=0,
                                style={**_FIELD_STYLE, "marginBottom": "10px"},
                            ),
                            html.Div(
                                style={"display": "flex", "gap": "8px", "justifyContent": "flex-end"},
                                children=[
                                    html.Button("Cancel", id=S.BTN_NEW_NODE_DIALOG_CANCEL, n_clicks=0, style={**uis.filter_btn_style("#a6adc8"), "fontSize": "11px"}),
                                    html.Button("Add node [Enter]", id=S.BTN_ADD_NODE, n_clicks=0, style={**uis.filter_btn_style("#94e2d5"), "fontSize": "11px"}),
                                ],
                            ),
                        ],
                    ),
                ],
            ),
            # Stores
            dcc.Store(id=S.MAP_ROOT, data=str(map_dir)),
            dcc.Store(id=S.NAV_STACK, data=initial_nav_stack),
            dcc.Store(id=S.UNDO_STACK, data=[]),
            dcc.Store(id=S.LAYOUT_TICK, data=0),
            dcc.Store(id=S.EXPAND_DEPTH, data=0),
            dcc.Store(id=S.NODE_PANEL_OPEN, data=True),
            dcc.Store(id=S.EDITOR_OPEN, data=False),
            dcc.Store(id=S.NODE_TYPE_STORE),
            dcc.Store(id=S.PENDING_EDGE_SELECT, data=None),
            dcc.Store(id=S.NODE_POSITIONS, data=None),
            dcc.Store(id=S.SAVED_POSITIONS_STORE, data=None),
            dcc.Store(id=S.LAST_FS_MTIME, data=map_mtime(map_dir)),
            dcc.Store(id=S.SUBMAP_DIALOG_STATE, data={"node_ids": []}),
            dcc.Store(id=S.NODE_TYPE_DIALOG_STATE, data="content"),
            dcc.Store(id=S.PENDING_EXERCISE_NODE, data=None),
            dcc.Store(id=S.IMAGE_PASTE_STORE, data=None),
            dcc.Store(id=S.EXERCISE_IMAGE_PASTE_STORE, data=None),
            dcc.Store(id=S.EDITOR_CURRENT_EX, data=None),
            dcc.Interval(id=S.FS_POLL, interval=2000, n_intervals=0),
        ],
    )
