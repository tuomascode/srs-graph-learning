"""Dash HTML chrome styles (Catppuccin Mocha palette)."""

from __future__ import annotations

from dash import html

BG_PAGE = "#1e1e2e"
BG_PANEL = "#181825"
FG_TEXT = "#cdd6f4"
BORDER_SUBTLE = "#313244"
ACCENT_BLUE = "#89b4fa"
ACCENT_PEACH = "#fab387"


def action_btn_style(color: str = "#585b70") -> dict:
    return {
        "padding": "3px 9px",
        "fontSize": "11px",
        "cursor": "pointer",
        "background": color,
        "color": "#cdd6f4",
        "border": "none",
        "borderRadius": "4px",
    }


def filter_btn_style(color: str) -> dict:
    return {
        "padding": "3px 10px",
        "fontSize": "11px",
        "cursor": "pointer",
        "background": "transparent",
        "color": color,
        "border": f"1px solid {color}",
        "borderRadius": "4px",
    }


# Show/hide styles for sidebar and toolbar buttons shared by layout.py and the callbacks
# that toggle them, so the initial and toggled states can't drift apart.
BACK_BTN_HIDDEN = {"display": "none"}
BACK_BTN_VISIBLE = {**filter_btn_style("#89dceb"), "fontSize": "10px", "padding": "3px 10px"}
SUBMAP_BTN_HIDDEN = {"display": "none"}
SUBMAP_BTN_VISIBLE = {**filter_btn_style("#f9e2af"), "marginBottom": "4px"}
CREATE_SUBMAP_BTN_HIDDEN = {"display": "none"}
CREATE_SUBMAP_BTN_VISIBLE = {**filter_btn_style("#89b4fa"), "marginBottom": "4px"}
GROUP_SUBMAP_BTN_HIDDEN = {"display": "none"}
GROUP_SUBMAP_BTN_VISIBLE = {**filter_btn_style("#f5c2e7"), "marginBottom": "4px"}
MOVE_SECTION_HIDDEN = {"display": "none"}
MOVE_SECTION_VISIBLE = {"marginTop": "8px"}
MOVE_UP_BTN_HIDDEN = {"display": "none"}
MOVE_UP_BTN_VISIBLE = {**filter_btn_style("#fab387"), "marginBottom": "4px", "width": "100%"}
MARK_COMPLETE_BTN_HIDDEN = {"display": "none"}
MARK_COMPLETE_BTN_ACTIVE = {**filter_btn_style("#a6e3a1"), "marginBottom": "4px"}
MARK_COMPLETE_BTN_INACTIVE = {**filter_btn_style("#a6adc8"), "marginBottom": "4px"}


def dot(color: str, label: str) -> html.Div:
    return html.Div(
        style={"display": "flex", "alignItems": "center", "gap": "6px", "marginBottom": "3px"},
        children=[
            html.Div(
                style={
                    "width": "10px",
                    "height": "10px",
                    "background": color,
                    "borderRadius": "2px",
                    "flexShrink": "0",
                }
            ),
            html.Span(label, style={"fontSize": "10px", "opacity": "0.8"}),
        ],
    )


def page_shell_style() -> dict:
    return {
        "display": "flex",
        "flexDirection": "column",
        "height": "100vh",
        "margin": 0,
        "overflow": "hidden",
        "background": BG_PAGE,
        "color": FG_TEXT,
        "fontFamily": "monospace, sans-serif",
    }


def toolbar_style() -> dict:
    return {
        "padding": "5px 12px",
        "background": BG_PANEL,
        "flexShrink": "0",
        "display": "flex",
        "gap": "10px",
        "alignItems": "center",
        "borderBottom": f"1px solid {BORDER_SUBTLE}",
        "flexWrap": "wrap",
    }


def main_row_style() -> dict:
    return {"display": "flex", "flex": "1", "overflow": "hidden", "minHeight": 0}


def cytoscape_style() -> dict:
    return {"flex": "1", "minWidth": 0}


def side_panel_style() -> dict:
    return {
        # Width is driven by assets/panel_resize.js via a CSS variable so Dash re-renders never reset it.
        "width": "var(--km-right-w, 350px)",
        "boxSizing": "border-box",
        "background": BG_PANEL,
        "padding": "12px",
        "overflowY": "auto",
        "fontSize": "12px",
        "flexShrink": "0",
        "borderLeft": f"1px solid {BORDER_SUBTLE}",
    }


def left_panel_style() -> dict:
    return {
        "width": "var(--km-left-w, 350px)",
        "boxSizing": "border-box",
        "position": "relative",
        "background": BG_PANEL,
        "flexShrink": "0",
        "borderRight": f"1px solid {BORDER_SUBTLE}",
        "display": "flex",
        "flexDirection": "column",
        "overflow": "hidden",
    }


def left_notes_section_style() -> dict:
    return {"flex": "1", "overflowY": "auto", "minHeight": 0, "padding": "16px 20px"}
