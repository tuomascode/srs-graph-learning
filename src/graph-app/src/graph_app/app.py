"""App factory and CLI entry point."""

from __future__ import annotations

import argparse
import logging
import os
from pathlib import Path

import dash
import dash_cytoscape as cyto
from flask import abort, send_file

from graph_app.callbacks import register_all
from graph_app.layout import build_layout
from graph_app.logging_config import configure_logging

# Resolved at import time so the default is correct regardless of working directory.
# parents: [0]=graph_app/, [1]=src/, [2]=graph-app/, [3]=src/, [4]=repo root
_REPO_ROOT = Path(__file__).resolve().parents[4]


def _load_dotenv() -> None:
    """Load key=value pairs from .env at repo root into os.environ (no-op if missing)."""
    env_path = _REPO_ROOT / ".env"
    if not env_path.exists():
        return
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = val


_load_dotenv()
_TEST_MAP_DIR = str(_REPO_ROOT / "graphs" / "test-graph")


NO_MAP_DIR_MESSAGE = (
    "No map directory configured: set GRAPH_APP_MAP_DIR, or run ./setup <dir> "
    "from the repo root. (--test opens the bundled test graph.)"
)


def _default_map_dir() -> str | None:
    return os.environ.get("GRAPH_APP_MAP_DIR") or None


DEFAULT_MAP_DIR = _default_map_dir()

logger = logging.getLogger(__name__)

cyto.load_extra_layouts()


def create_app(map_dir: Path) -> dash.Dash:
    repo_assets = Path(__file__).resolve().parents[2] / "assets"
    app = dash.Dash(__name__, assets_folder=str(repo_assets))
    app.title = "SRS Graph Learning — Map editor"
    map_root = Path(map_dir).resolve()

    @app.server.route("/_images/<path:relpath>")
    def serve_node_image(relpath: str):
        target = (map_dir / relpath).resolve()
        if not target.is_relative_to(map_root):
            abort(403)
        if not target.is_file():
            abort(404)
        return send_file(target)

    # Callable so a browser reload re-reads the map from disk.
    app.layout = lambda: build_layout(map_dir)
    register_all(app, map_dir)
    return app


def run(map_dir: str | Path | None = None, debug: bool | None = None, log_level: str = "INFO") -> None:
    configure_logging(_REPO_ROOT / "logs", log_level)
    map_dir = map_dir or DEFAULT_MAP_DIR
    if not map_dir:
        raise SystemExit(NO_MAP_DIR_MESSAGE)
    resolved = Path(map_dir).resolve()
    host = os.environ.get("GRAPH_APP_HOST", "127.0.0.1")
    port = int(os.environ.get("GRAPH_APP_PORT", "8050"))
    if debug is None:
        env_val = os.environ.get("GRAPH_APP_DEBUG", "false").lower()
        debug = env_val not in ("0", "false", "no")
    logger.info("startup map_dir=%s debug=%s host=%s port=%s", resolved, debug, host, port)
    app = create_app(resolved)
    logger.info("app ready")
    app.run(debug=debug, host=host, port=port)


def main() -> None:
    parser = argparse.ArgumentParser(description="SRS Graph Learning — map editor (graph-app)")
    parser.add_argument(
        "--map-dir",
        default=DEFAULT_MAP_DIR,
        help="Directory with node subdirectories and graph.json (default: $GRAPH_APP_MAP_DIR)",
    )
    parser.add_argument("--test", action="store_true", help=f"Use test graph ({_TEST_MAP_DIR})")
    parser.add_argument("--no-debug", action="store_true", help="Disable debug mode (overrides GRAPH_APP_DEBUG, which defaults to false)")
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Log verbosity (default: INFO)",
    )
    args = parser.parse_args()
    map_dir = _TEST_MAP_DIR if args.test else args.map_dir
    # --no-debug forces False; otherwise env var GRAPH_APP_DEBUG decides (default False)
    debug = False if args.no_debug else None
    run(map_dir=map_dir, debug=debug, log_level=args.log_level)


if __name__ == "__main__":
    main()
