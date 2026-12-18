# Contributing

Thanks for your interest. This is a small personal project, so please open an issue to discuss anything larger than a bug fix before you write the code.

## Setup

You need uv, Python 3.11+, Node.js 22.12+ and bash.

```bash
uv sync --group dev                    # Python deps, including pytest
(cd src/flash-card-app && npm install) # JS deps
./ds start test                        # both apps on the bundled test map
```

To work on your own maps, run `./setup <dir>` or copy `.env.example` to `.env`. Set `GRAPH_APP_DEBUG=true` in `.env` for Dash hot reload.

## Tests

```bash
./src/ci.sh                            # everything, with coverage (what CI runs)
uv run pytest                          # graph-app only
(cd src/flash-card-app && npm test)    # flash-card-app only
```

`./src/ci.sh` must pass before a change is merged.

The project is developed test-first. Please follow these conventions:

- **Tests come with the change.** A bug fix starts with a test that fails without it.
- **graph-app callbacks** are tested in `src/graph-app/tests/callbacks/` through the `cb(name, …)` / `cb.outputs(name, …)` fixtures from `cb_harness.py`, which run on a temporary copy of `graphs/test-graph/`. Adding or removing a callback means updating the count in `test_cb_harness.py`; a new component id must exist in the layout (`test_wiring.py` checks this). Callback line coverage must stay at or above 90 %.
- **Undoable actions** declare their command in `data/undo.py` and get a round-trip case in `test_undo_roundtrip.py`; `test_undo_registry.py` fails until they do.
- **Known bugs found by a test but not fixed** are marked `pytest.mark.xfail(strict=True, reason="BUG: …")`, so the marker fails once someone fixes the bug.
- **flash-card-app**: Vitest unit tests in `tests/unit/`, React Testing Library tests in `tests/component/`. UI changes should also be checked by hand; `tests/MANUAL_TEST_CHECKLIST.md` lists the flows worth clicking through.

## Code style

- Keep changes small and focused; don't refactor beyond what the change needs.
- Comments explain *why*, not what.
- No databases: all state lives in the map folder ([docs/content-format.md](docs/content-format.md)).
- A change to the content format needs a CHANGELOG entry and, if old maps would break, a migration in `src/graph-app/src/graph_app/data/migration.py`.

## Pull requests

1. Branch from `main`.
2. Add an entry under **Unreleased** in [CHANGELOG.md](CHANGELOG.md) for anything a user would notice.
3. Run `./src/ci.sh`.
4. Open the PR with a short description of what changed and how you checked it.

[docs/architecture.md](docs/architecture.md) is the best place to start reading the code.

The repo includes a [CLAUDE.md](CLAUDE.md) and a `/feature` command (`.claude/commands/feature.md`) for contributors who use Claude Code; they hold the same conventions as this file.
