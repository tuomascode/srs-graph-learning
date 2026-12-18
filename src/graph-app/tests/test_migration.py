import json
import threading

import pytest
from pathlib import Path
from graph_app.data.migration import migrate_concepts_md, migrate_node_exercises, ensure_dir_mode


def test_migrate_creates_node_dirs(tmp_path):
    (tmp_path / "concepts.md").write_text("Alpha\nBeta\nGamma\n", encoding="utf-8")
    migrate_concepts_md(tmp_path)
    assert (tmp_path / "alpha" / "index.md").is_file()
    assert (tmp_path / "beta" / "index.md").is_file()
    assert (tmp_path / "gamma" / "index.md").is_file()
    assert not (tmp_path / "concepts.md").exists()


def test_migrate_deduplicates_slugs(tmp_path):
    (tmp_path / "concepts.md").write_text("Foo\nFoo\n", encoding="utf-8")
    migrate_concepts_md(tmp_path)
    assert (tmp_path / "foo").is_dir()
    assert (tmp_path / "foo-1").is_dir()


def test_migrate_label_without_letters_or_digits_becomes_node(tmp_path):
    (tmp_path / "concepts.md").write_text("!!!\n???\n", encoding="utf-8")
    migrate_concepts_md(tmp_path)
    assert sorted(d.name for d in tmp_path.iterdir() if d.is_dir()) == ["node", "node-1"]


def test_migrate_skips_blank_lines(tmp_path):
    (tmp_path / "concepts.md").write_text("\nAlpha\n\n", encoding="utf-8")
    migrate_concepts_md(tmp_path)
    dirs = [d.name for d in tmp_path.iterdir() if d.is_dir()]
    assert dirs == ["alpha"]


def test_ensure_dir_mode_no_concepts(tmp_path):
    ensure_dir_mode(tmp_path)


def test_ensure_dir_mode_triggers_migration(tmp_path):
    (tmp_path / "concepts.md").write_text("MyTopic\n", encoding="utf-8")
    ensure_dir_mode(tmp_path)
    assert (tmp_path / "mytopic" / "index.md").is_file()


def _make_node(tmp_path, node_id):
    node_dir = tmp_path / node_id
    node_dir.mkdir()
    (node_dir / "index.md").write_text("content", encoding="utf-8")
    return node_dir


def test_migrate_node_exercises_unsluggable_filename_becomes_node(tmp_path):
    ex_dir = _make_node(tmp_path, "alpha") / "exercises"
    ex_dir.mkdir()
    (ex_dir / "01-!!!.md").write_text("# Task\nX\n", encoding="utf-8")
    migrate_node_exercises(tmp_path)
    assert (tmp_path / "node" / "index.md").read_text(encoding="utf-8") == "# Task\nX\n"


def test_migrate_node_exercises_md_only(tmp_path):
    node_dir = _make_node(tmp_path, "alpha")
    ex_dir = node_dir / "exercises"
    ex_dir.mkdir()
    (ex_dir / "01-cost-function.md").write_text("# Task\nWhat is J?\n", encoding="utf-8")

    migrate_node_exercises(tmp_path)

    assert (tmp_path / "cost-function" / "index.md").read_text(encoding="utf-8") == "# Task\nWhat is J?\n"
    graph = json.loads((tmp_path / "graph.json").read_text(encoding="utf-8"))
    assert graph["nodes"]["cost-function"]["nodeType"] == "exercise"
    assert {"source": "alpha", "target": "cost-function"} in graph["edges"]
    assert not ex_dir.exists()


def test_migrate_node_exercises_keeps_py_files(tmp_path):
    node_dir = _make_node(tmp_path, "alpha")
    ex_dir = node_dir / "exercises"
    ex_dir.mkdir()
    (ex_dir / "01-cost-function.md").write_text("# Task\n", encoding="utf-8")
    (ex_dir / "02-program.py").write_text("def solve(): pass\n", encoding="utf-8")

    migrate_node_exercises(tmp_path)

    assert (tmp_path / "cost-function").is_dir()
    assert ex_dir.is_dir()
    assert (ex_dir / "02-program.py").is_file()
    assert not (ex_dir / "01-cost-function.md").exists()


def test_migrate_node_exercises_moves_images(tmp_path):
    node_dir = _make_node(tmp_path, "alpha")
    ex_dir = node_dir / "exercises"
    ex_dir.mkdir()
    (ex_dir / "01-cost-function.md").write_text("# Task\n", encoding="utf-8")
    (ex_dir / "01-cost-function-image-task-01.png").write_bytes(b"fake-png")

    migrate_node_exercises(tmp_path)

    new_dir = tmp_path / "cost-function"
    assert (new_dir / "image-task-01.png").is_file()
    assert (new_dir / "image-task-01.png").read_bytes() == b"fake-png"


def test_migrate_node_exercises_migrates_flash_meta_state(tmp_path):
    node_dir = _make_node(tmp_path, "alpha")
    ex_dir = node_dir / "exercises"
    ex_dir.mkdir()
    (ex_dir / "01-cost-function.md").write_text("# Task\n", encoding="utf-8")
    (node_dir / "flash-meta.json").write_text(
        json.dumps({
            "schemaVersion": 2,
            "id": "orig-id",
            "cards": {"content": {"easiness": 2.5, "interval": 1, "repetitions": 0, "nextReview": "2026-01-01", "seenCount": 0}},
            "exercises": {"01-cost-function.md": {"easiness": 2.8, "interval": 6, "repetitions": 3, "nextReview": "2026-02-01", "seenCount": 3}},
        }),
        encoding="utf-8",
    )

    migrate_node_exercises(tmp_path)

    new_meta = json.loads((tmp_path / "cost-function" / "flash-meta.json").read_text(encoding="utf-8"))
    assert new_meta["cards"]["content"]["interval"] == 6
    assert new_meta["cards"]["content"]["nextReview"] == "2026-02-01"
    orig_meta = json.loads((node_dir / "flash-meta.json").read_text(encoding="utf-8"))
    assert "01-cost-function.md" not in orig_meta["exercises"]


def test_migrate_node_exercises_no_exercises_dir_noop(tmp_path):
    _make_node(tmp_path, "alpha")
    migrate_node_exercises(tmp_path)  # should not raise
    assert not (tmp_path / "graph.json").exists()


def test_migrate_node_exercises_idempotent(tmp_path):
    node_dir = _make_node(tmp_path, "alpha")
    ex_dir = node_dir / "exercises"
    ex_dir.mkdir()
    (ex_dir / "01-cost-function.md").write_text("# Task\n", encoding="utf-8")

    migrate_node_exercises(tmp_path)
    migrate_node_exercises(tmp_path)  # second pass: no exercises/ dirs left, no-op

    assert sorted(d.name for d in tmp_path.iterdir() if d.is_dir()) == ["alpha", "cost-function"]


def test_migrate_node_exercises_dedupes_slug_collision(tmp_path):
    _make_node(tmp_path, "cost-function")
    node_dir = _make_node(tmp_path, "alpha")
    ex_dir = node_dir / "exercises"
    ex_dir.mkdir()
    (ex_dir / "01-cost-function.md").write_text("# Task\n", encoding="utf-8")

    migrate_node_exercises(tmp_path)

    assert (tmp_path / "cost-function-1" / "index.md").is_file()


def test_ensure_dir_mode_concurrent_calls_do_not_race(tmp_path):
    """Regression test: two Dash callbacks racing to load the same freshly
    opened sub-map both call ensure_dir_mode before either finishes migrating
    it, which used to crash with FileExistsError on the second mkdir()."""
    node_dir = _make_node(tmp_path, "alpha")
    ex_dir = node_dir / "exercises"
    ex_dir.mkdir()
    (ex_dir / "01-cost-function.md").write_text("# Task\n", encoding="utf-8")

    n_threads = 8
    barrier = threading.Barrier(n_threads)
    errors = []

    def worker():
        barrier.wait()
        try:
            ensure_dir_mode(tmp_path)
        except Exception as e:  # pragma: no cover - failure path under test
            errors.append(e)

    threads = [threading.Thread(target=worker) for _ in range(n_threads)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert not errors
    assert (tmp_path / "cost-function" / "index.md").is_file()
    assert not (ex_dir / "01-cost-function.md").exists()
    # Migrated exactly once, not duplicated by racing threads.
    assert sorted(d.name for d in tmp_path.iterdir() if d.is_dir()) == ["alpha", "cost-function"]
