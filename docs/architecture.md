# Architecture

Two independent local web apps share one thing: a map folder on disk ([content-format.md](content-format.md)). They never talk to each other. Either can run alone, and edits made by one show up in the other on its next read.

```
                    ┌──────────────────────── map folder ────────────────────────┐
                    │ node folders · index.md · graph.json · images · *.ipynb    │
                    │ flash-meta.json · flash-settings.json                      │
                    └───────▲────────────────────────────────────────▲───────────┘
                 read/write │                                        │ read/write
          ┌─────────────────┴───────────┐          ┌─────────────────┴───────────────┐
          │ graph-app (Python, Dash)    │          │ flash-card-app (Vite + React)   │
          │ Flask server :8050          │          │ Vite dev server :5173           │
          │ callbacks → data/ layer     │          │ plugin/fs-api.mjs → /api/*      │
          └─────────────▲───────────────┘          └─────────────────▲───────────────┘
                        │ browser                                    │ browser
```

Both servers bind to `127.0.0.1` and have no authentication: see [SECURITY.md](../SECURITY.md).

## graph-app (`src/graph-app/`)

An installable Python package (`graph-app` console script), built on Dash and Dash Cytoscape.

```
src/graph-app/
  pyproject.toml               # script: graph-app = graph_app.app:main
  src/graph_app/
    app.py                     # CLI, map-dir resolution, app factory, /_images/ route
    layout.py                  # Dash layout only (no callbacks)
    state.py                   # component id constants
    layout_spec.py, stylesheet.py, ui_styles.py
    callbacks/                 # one module per UI area: graph, node, edge, notes, move,
                               #   undo, editor (exercises), image, position; _helpers.py
    data/                      # all filesystem access
      service.py               #   MapService: one map folder; the callbacks' entry point
      nodes.py, edges.py, slugs.py, submap.py, move.py
      images.py, notebooks.py
      snapshot.py, undo.py     #   undo = command builders + inverses over file snapshots
      migration.py             #   upgrades of old layouts on load
  assets/                      # client-side JS (keyboard shortcuts, panel resize) and CSS
  tests/                       # pytest; tests/callbacks/ drives callbacks through a harness
```

**Data flow.** The browser holds the current map path and an undo stack in `dcc.Store`s. Each user action fires a Dash callback, which builds a `MapService` for that path, changes the files, pushes an undo command, and returns fresh Cytoscape elements. There is no in-memory model to keep in sync; the files are re-read on every action.

**External changes.** A `dcc.Interval` polls every 2 s and compares file modification times per browser session, so edits made in a text editor, by `git pull` or by the flash-card app appear without a reload.

**Undo.** Each undoable action declares a command in `data/undo.py`: a builder, its inverse, and the fields it needs. Inverses restore `graph.json` contents and node-folder snapshots. `test_undo_registry.py` fails if an action has no round-trip test.

**Images.** `/_images/<path>` serves files from inside the map folder only (requests that resolve outside it get 403).

## flash-card-app (`src/flash-card-app/`)

A React single-page app. There is no separate backend: a Vite plugin adds a small filesystem API to the dev server.

```
src/flash-card-app/
  vite.config.js               # loads ../../.env, registers react + fs-api plugins
  plugin/
    fs-api.mjs                 # /api/* routes: walk the map, read/write review state
    logger.mjs
  src/
    App.jsx                    # screens: scope picker → mode picker → session → done
    hooks/                     # useGraph (loads /api/graph), useSession (queue + ratings)
    components/                # scope / mode pickers, NotebookView, PrintView
    components/card/           # CardView (content and exercise cards; graph cards, switched off
                               #   by GRAPH_STUDY_ENABLED in lib/config.js), ScopeGraph mini-map
    components/stats/          # statistics page and tabs
    lib/
      sm2.js                   # SM-2 scheduling
      queue.js, topoSort.js    # due cards + new cards in prerequisite order
      parse.js                 # "# hint" / "# Answer" splitting
      notebook.js, print.js, stats.js, humanise.js, config.js
  tests/                       # Vitest: unit/, component/ (Testing Library), integration/
```

**API** (served by `plugin/fs-api.mjs`; every path is confined to the map folder):

| Route | Purpose |
|-------|---------|
| `GET /api/graph` | Walk the map: nodes, edges, scopes (`learningComplete` folders), review state, stats. Creates missing `flash-meta.json` files in ready scopes. |
| `POST /api/flash-meta` | Save one card's new SM-2 state after a rating (optional `reviewDate` for back-dated sessions) |
| `GET` / `POST /api/settings` | Read / update `flash-settings.json` |
| `POST /api/freeze`, `POST /api/unfreeze` | Pause the schedule; unfreezing shifts all due dates by the days frozen |
| `GET /api/node-content` | A node's `index.md` |
| `GET /api/node-image` | A node image |
| `GET /api/node-notebook` | A `*.ipynb` file, fetched when an exercise card is flipped |

**Data flow.** On load the app fetches `/api/graph` once and builds the session queue in the browser (`lib/queue.js`): due reviews first, then new cards up to the daily limit, ordered by a topological sort over the edges so that prerequisites come first. Each rating computes the new SM-2 state in the browser and writes it with `POST /api/flash-meta`.

## Tooling

| Path | Purpose |
|------|---------|
| `setup` | First-run script: dependencies, starter map, `.env`, start |
| `ds` | Start / stop / status, tests, and `diff` / `push` for a separate content repo |
| `src/ci.sh` | Both test suites with coverage; fails if callback coverage drops below 90 % |
| `graphs/template-graph/` | Starter map copied by `./setup` |
| `graphs/test-graph/` | Fixture map for the tests and `./ds start test` |
