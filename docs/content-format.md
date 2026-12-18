# Content format

A **map** is a folder. Both apps read and write it directly; there is no other storage. This format is the project's public interface: changes to it are listed in [CHANGELOG.md](../CHANGELOG.md), and old layouts are migrated automatically where possible.

You rarely need to edit these files by hand (the graph-app does it), but they are plain Markdown and JSON, and editing them in a text editor or through git is fine. The graph-app picks up outside changes on its next poll.

## Folder layout

```
my-map/                            # map root (GRAPH_APP_MAP_DIR / FLASHCARD_MAP_DIR)
  graph.json                       # optional: edges and node metadata for this level
  flash-settings.json              # optional: review settings
  alpha/                           # content node (the default type)
    index.md                       # notes; may contain a "# hint" section
    flash-meta.json                # review state, written by the flash-card app
    image-001.png                  # optional node images (Ctrl+V in graph-app)
  alpha-worked-example/            # exercise node ("nodeType": "exercise" in the parent graph.json)
    index.md                       # task, then "# Answer", then the solution
    image-task-01.png              # optional task / answer images
    image-answer-01.png
    solution.ipynb                 # optional: any *.ipynb is shown on the answer side
  category-node/                   # category node: structure only, no flash cards
    index.md
  submap-container/                # a node with its own sub-map
    index.md
    graph.json                     # edges between child-a and child-b; "learningComplete" lives here
    child-a/
      index.md
    child-b/
      index.md
```

- A **node** is any sub-folder that contains `index.md`. Its id is the folder name (a slug); the label shown in the apps is the slug with `-` replaced by spaces, in title case (`newtons-method` → "Newtons Method").
- Node ids are unique within one folder. When a name is taken, the graph-app adds a numeric suffix (`alpha`, `alpha-1`). Renaming a node renames its folder and updates the edges that refer to it.
- Nesting can go as deep as you like. Each level has its own `graph.json`.

## `graph.json`

```json
{
  "edges": [
    {"source": "alpha", "target": "beta"},
    {"source": "beta", "target": "gamma", "label": "optional label"}
  ],
  "learningComplete": true,
  "nodes": {
    "category-node": {"nodeType": "category"},
    "alpha": {"position": {"x": 120, "y": 80}},
    "alpha-worked-example": {"nodeType": "exercise"}
  }
}
```

| Key | Meaning |
|-----|---------|
| `edges` | Directed links between sibling nodes (slugs in the same folder). `A → B` means "A is a prerequisite of B": in review, new cards from A come before B. `(a, b)` and `(b, a)` are different edges. |
| `learningComplete` | When `true`, every child node of this folder appears in the flash-card app (one **scope**). Absent or `false`: not reviewed. |
| `nodes` | Optional per-node metadata, keyed by slug. |
| `nodes.<slug>.nodeType` | `"content"` (default): one content card. `"exercise"`: one exercise card, reviewed in Exercises mode. `"category"`: no card. |
| `nodes.<slug>.position` | Last saved canvas position (graph-app `Shift+W`). |

## `index.md`

Markdown with LaTeX math (`$…$`, `$$…$$`).

**Content node.** The note is the back of the card; the front asks "What does *Node Name* describe?". An optional `# hint` heading (case-insensitive) splits the file: the text under it is shown on the front before flipping.

```markdown
Main body, shown after the flip.

# hint
A short hint shown on the front.
```

**Exercise node.** The file is split at the `# Answer` heading: everything before it is the task (front), everything after is the solution (back). Without `# Answer` the whole file is the task and there is nothing to reveal.

```markdown
# Task

Problem statement.

# Answer

Solution.
```

## Images and notebooks

| File | Where it is shown |
|------|-------------------|
| `image-*.png` (any name not matching below) | Below the node's notes in graph-app; on the content card |
| `image-task-NN.<ext>` | Exercise front, after the task text |
| `image-answer-NN.<ext>` | Exercise back, after the answer text |
| `*.ipynb` | Answer side of an exercise card, and the graph-app previews, in filename order. Markdown, code, text/error output and PNG/JPEG/SVG images are rendered; HTML output falls back to its plain-text form; widgets are dropped. |

## `flash-meta.json` (schemaVersion 2)

Review state for one node, written by the flash-card app after each rating. It is created automatically for the nodes of a scope the first time the app loads it.

```json
{
  "schemaVersion": 2,
  "id": "3f1c…-uuid-v4",
  "cards": {
    "content": {"easiness": 2.5, "interval": 1, "repetitions": 0, "nextReview": "2026-05-24", "seenCount": 0, "introducedOn": "2026-05-20"},
    "graph":   {"easiness": 2.5, "interval": 1, "repetitions": 0, "nextReview": "2026-05-24", "seenCount": 0}
  },
  "exercises": {}
}
```

- `cards.content` holds the SM-2 state of the node's card, for content and exercise nodes alike. Exercise cards are never rescheduled for the same day.
- `cards.graph` holds the state of a scope's **graph card** (draw the whole sub-map from memory, then flip to compare). Graph study is currently switched off (`GRAPH_STUDY_ENABLED` in `src/flash-card-app/src/lib/config.js`), so nothing is reviewed from it, but the app still creates the entry and keeps it in the format.
- `easiness`, `interval` (days), `repetitions` and `nextReview` (`YYYY-MM-DD`) are the SM-2 state. `seenCount` counts reviews; `introducedOn` is the day the card was first reviewed, which the daily new-card limit uses.
- `exercises` is a legacy field kept for compatibility. Nothing new writes to it.

Commit these files along with your notes if you want your review history kept in git.

## `flash-settings.json`

Optional, at the map root. Missing keys use the defaults.

```json
{"dailyLimit": 20, "frozenSince": null}
```

- `dailyLimit`: maximum number of *new* cards introduced per day; due reviews are not capped.
- `frozenSince`: set by the app's Freeze button. While frozen, the schedule does not advance; unfreezing shifts every due date forward by the time spent frozen.

## Automatic migrations

Opening a map in the graph-app upgrades older layouts in place:

- **`exercises/` folders:** `.md` files under a node's `exercises/` folder become their own sibling exercise nodes, with an edge from the original node, their images moved along, and any matching review state carried over.
- **`concepts.md`:** a single-file map from early versions is split into node folders and then deleted.

Back up or commit your maps before opening them with a new version, as you would with any tool that rewrites files.
