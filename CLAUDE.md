# SRS Graph Learning: notes for Claude Code

Two local web apps over one folder of Markdown files: **graph-app** (`src/graph-app/`, Python + Dash) edits concept maps, and **flash-card-app** (`src/flash-card-app/`, Vite + React) reviews them with SM-2 spaced repetition. They share no code and communicate only through the files.

Read before changing code:
- [docs/architecture.md](docs/architecture.md): module layout, data flow, the `/api/*` routes.
- [docs/content-format.md](docs/content-format.md): the on-disk format, which is the project's public interface.
- [CONTRIBUTING.md](CONTRIBUTING.md): setup and test conventions (the source for the rules below).

## Rules

1. **TDD always.** Write the failing test first, then the code.
   - graph-app: `uv run pytest` from the repo root. Callbacks are tested in `src/graph-app/tests/callbacks/` with the `cb(name, …)` / `cb.outputs(name, …)` fixtures (`cb_harness.py`, on a `tmp_path` copy of `graphs/test-graph/`, never the fixture itself). Adding or removing a callback → update the count in `test_cb_harness.py`; a new component id must exist in the layout (`test_wiring.py`).
   - Undo: a new undoable action declares its command in `data/undo.py` (builder + inverse + required fields) and gets a round-trip case in `ACTIONS` in `test_undo_roundtrip.py`. Choose inputs that change every `graph.json` the inverse restores.
   - A bug found by a test but not fixed now: `pytest.mark.xfail(strict=True, reason="BUG: …")`.
   - flash-card-app: `cd src/flash-card-app && npm test` (Vitest; component tests in `tests/component/`).
   - Everything, with coverage gates (callback coverage ≥ 90 %): `./src/ci.sh`. It must pass before you report a change as done; report the pass counts.
2. **No databases.** All state lives in the map folder.
3. **Content format changes** need an entry in `CHANGELOG.md` and, if existing maps would break, a migration in `data/migration.py`.
4. **Comments explain why**, never what.
5. **Keep changes minimal.** No refactoring or abstraction beyond the task.
6. **Verify UI changes by running the app:** `./ds start test` (graph-app on :8050, flash-card-app on :5173, bundled test map), or `uv run graph-app --test` / `cd src/flash-card-app && npm run dev:test`. Say plainly what you checked in a browser and what you only checked through the API.
7. **Never point the apps or tests at a user's real map** unless asked; use `graphs/test-graph/` or a copy in a temp dir.
8. **User-visible changes** get an entry under *Unreleased* in `CHANGELOG.md`.
9. **Never commit** unless the user explicitly asks.

## Commands

```bash
./setup <dir>        # first run: deps, starter map, .env
./ds start [test]    # both apps; ./ds stop, ./ds status
./src/ci.sh          # both test suites with coverage
```

Configuration comes from `.env` at the repo root (`GRAPH_APP_MAP_DIR`, `FLASHCARD_MAP_DIR` required; see `.env.example`). Neither app starts without a map dir, except in test mode.
