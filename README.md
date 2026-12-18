# SRS Graph Learning

[![CI](https://github.com/tuomascode/srs-graph-learning/actions/workflows/ci.yml/badge.svg)](https://github.com/tuomascode/srs-graph-learning/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Build concept maps of what you are learning, then review them as spaced-repetition flash cards that follow the map's prerequisite order.

![Graph editor: a map of neural-network topics, each node a concept with its own notes and sub-map](docs/screenshots/graph-app.png)

<p align="center">
  <img src="docs/screenshots/flash-card.png" alt="Flash card: the answer side of a Jacobian matrix card with KaTeX math and Bad / Neutral / Good ratings" width="520">
</p>

Two local web apps work on the same folder of Markdown files:

| App | What it does | URL |
|-----|--------------|-----|
| **graph-app** | Draw and edit concept maps; each node is a folder with notes, images and optional sub-maps | http://localhost:8050 |
| **flash-card-app** | SM-2 spaced-repetition review of the maps you mark as ready | http://localhost:5173 |

Everything lives on the filesystem as plain files you can keep in git. There is no database and no account.

> **Status:** a personal tool at v0.x. It works daily for its author, but expect changes, including to the content format (announced in [CHANGELOG.md](CHANGELOG.md)).

---

## Why

Flash-card apps treat cards as an unordered pile. Learning a subject is not like that: you need to know what a gradient is before Newton's method makes sense.

Here the **map is the structure**. An edge `A → B` means "learn A before B", and the flash-card queue is a topological sort over those edges, so new cards come in prerequisite order. The map also stays useful on its own, as an overview of a subject you can zoom into through nested sub-maps.

## Features

**graph-app**
- Nodes and directed edges, with several layouts (cose, dagre, breadthfirst, circle, grid) and saved positions
- Nested sub-maps: any node can hold its own map; open it, expand it inline, or move nodes between levels
- Markdown + LaTeX notes per node, pasted images (Ctrl+V), and Jupyter notebooks rendered inline
- Exercise nodes with a task / answer format and a full-page editor
- Undo, multi-select, keyboard-driven editing ([shortcuts](#keyboard-shortcuts)); picks up edits made to the files outside the app

**flash-card-app**
- SM-2 scheduling with Bad / Neutral / Good ratings, or a manual "review again in *n* days"
- Content cards (from node notes), exercise cards (from exercise nodes) and graph cards (draw a whole sub-map from memory), with KaTeX math, images and notebooks
- Daily limit on new cards, statistics, and a freeze mode for time away
- Printable PDF of today's cards, and "review as of" a past date to enter cards you did on paper

## Quickstart

Prerequisites: [uv](https://docs.astral.sh/uv/getting-started/installation/), Python 3.11+, [Node.js](https://nodejs.org) 22.12+ with npm, and bash (Linux, macOS, or WSL on Windows).

```bash
git clone https://github.com/tuomascode/srs-graph-learning.git
cd srs-graph-learning
./setup ~/my-maps
```

`./setup`:
1. installs the dependencies (`uv sync`, `npm install`);
2. copies a small starter map to `~/my-maps/template-graph/` (skipped if the folder is not empty);
3. writes `.env`, pointing both apps at that map (asks before overwriting);
4. starts both apps.

Open http://localhost:8050, rename the template nodes and write your own notes. To try the apps on a fuller example first, run `./ds start test`.

> **Behind a corporate TLS proxy?** Add `--system-certs` to the `uv sync` call in `setup`.

### Day-to-day: `./ds`

```bash
./ds start          # graph-app on :8050, flash-card-app on :5173
./ds start test     # same, on the bundled test map
./ds stop
./ds status
./ds test           # Python and JavaScript test suites
./ds diff           # uncommitted changes in your content repo
./ds push ["msg"]   # commit and push your content repo
```

Logs go to `logs/graph-app.log` and `logs/flash-card.log`.

---

## Your content

A map is a folder. Each node is a sub-folder with an `index.md`; edges live in `graph.json`:

```
my-map/
  graph.json                 # edges between the nodes in this folder
  flash-settings.json        # {"dailyLimit": 20}
  gradient-descent/
    index.md                 # notes: the back of the content card
  newtons-method/
    index.md
    graph.json               # this node has a sub-map; "learningComplete": true opts it into review
    hessian-matrix/
      index.md
      flash-meta.json        # review state, written by the flash-card app
```

The graph-app creates and edits all of this for you. The conventions worth knowing:

- **Reviewing:** a sub-map's cards appear in the flash-card app only once its `graph.json` has `"learningComplete": true`. Build the map first, then opt it in.
- **Hints:** a `# hint` heading in `index.md` splits the note. The text under it is shown on the front of the card, the rest after flipping.
- **Exercises:** an exercise node's `index.md` is split at `# Answer`: the task is above it, the solution below.

The full format (`graph.json`, `flash-meta.json`, node types, images, notebooks) is in [docs/content-format.md](docs/content-format.md).

**Keep your maps in their own git repository**, separate from this code. Point `.env` at a folder inside it and set `CONTENT_REPO` to the repository root; `./ds diff` and `./ds push` then show and commit your changes there. Your review history is part of the content (`flash-meta.json`), so it travels with your notes.

## Configuration

Settings are read from the environment, or from `.env` in the repo root (see [.env.example](.env.example)):

| Variable | Default | Purpose |
|----------|---------|---------|
| `GRAPH_APP_MAP_DIR` | *required* | Map folder for graph-app |
| `FLASHCARD_MAP_DIR` | *required* | Map folder for flash-card-app (normally the same) |
| `CONTENT_REPO` | unset | Git repo used by `./ds diff` / `./ds push` |
| `GRAPH_APP_HOST` | `127.0.0.1` | graph-app bind address. Keep it local: see [SECURITY.md](SECURITY.md) |
| `GRAPH_APP_PORT` | `8050` | graph-app port |
| `GRAPH_APP_DEBUG` | `false` | Flask debug mode and hot reload, for development only |

## Keyboard shortcuts

**graph-app** (ignored while typing in a text field). Left-click selects a node; right-click adds or removes one from the selection; drag selects a box.

| Key | Action | Key | Action |
|-----|--------|-----|--------|
| `n` | New node (`1` content / `2` exercise, `Esc` cancels) | `o` | Open the selected node's sub-map (or create one) |
| `d` | Delete the selected node | `b` | Back to the parent map |
| `e` | Add an edge from the first to the second selected node | `x` | Expand sub-maps inline |
| `f` | Flip the selected edge | `u` / `m` | Move selection up to the parent map / into a node |
| `r` | Remove selected edges | `c` | Extend the selection to all descendants |
| `s`, `Ctrl+S` | Save notes | `l` | Re-apply the layout |
| `z` | Undo | `w` / `Shift+W` | Load / save node positions |
| `p` | Show the selected node in the left panel | `q` | Open / close the exercise editor (`[` `]` previous / next) |

**flash-card-app:** `Space` flips the card.

---

## Development

See [CONTRIBUTING.md](CONTRIBUTING.md) for setting up, running the tests and sending changes, and [docs/architecture.md](docs/architecture.md) for how the two apps fit together.

## License

[MIT](LICENSE)
