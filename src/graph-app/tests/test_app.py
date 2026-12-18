"""App entry point: map-dir resolution, debug default, /_images/ confinement."""

import pytest

from graph_app import app as app_mod


class _FakeApp:
    def __init__(self):
        self.run_kwargs = None

    def run(self, **kwargs):
        self.run_kwargs = kwargs


@pytest.fixture
def fake_app(monkeypatch, tmp_path):
    fake = _FakeApp()
    monkeypatch.setattr(app_mod, "create_app", lambda map_dir: fake)
    monkeypatch.setattr(app_mod, "configure_logging", lambda *a, **k: None)
    return fake


# --- map dir ----------------------------------------------------------------


def test_default_map_dir_uses_env(monkeypatch, tmp_path):
    monkeypatch.setenv("GRAPH_APP_MAP_DIR", str(tmp_path))
    assert app_mod._default_map_dir() == str(tmp_path)


def test_default_map_dir_unset_is_none(monkeypatch):
    monkeypatch.delenv("GRAPH_APP_MAP_DIR", raising=False)
    assert app_mod._default_map_dir() is None


def test_run_without_map_dir_exits_with_setup_hint(monkeypatch, fake_app):
    monkeypatch.setattr(app_mod, "DEFAULT_MAP_DIR", None)
    with pytest.raises(SystemExit) as exc:
        app_mod.run(map_dir=None)
    assert "GRAPH_APP_MAP_DIR" in str(exc.value)
    assert "./setup" in str(exc.value)
    assert fake_app.run_kwargs is None


# --- debug default ------------------------------------------------------------


def test_debug_defaults_to_false(monkeypatch, fake_app, tmp_path):
    monkeypatch.delenv("GRAPH_APP_DEBUG", raising=False)
    app_mod.run(map_dir=tmp_path)
    assert fake_app.run_kwargs["debug"] is False


def test_debug_enabled_by_env(monkeypatch, fake_app, tmp_path):
    monkeypatch.setenv("GRAPH_APP_DEBUG", "true")
    app_mod.run(map_dir=tmp_path)
    assert fake_app.run_kwargs["debug"] is True


# --- /_images/ ----------------------------------------------------------------


@pytest.fixture
def image_client(tmp_path):
    map_dir = tmp_path / "maps"
    (map_dir / "node").mkdir(parents=True)
    (map_dir / "node" / "image-task-01.png").write_bytes(b"inside")
    sibling = tmp_path / "maps-private"
    sibling.mkdir()
    (sibling / "secret.png").write_bytes(b"secret")
    app = app_mod.create_app(map_dir)
    return app.server.test_client()


def test_images_serves_file_inside_map(image_client):
    resp = image_client.get("/_images/node/image-task-01.png")
    assert resp.status_code == 200
    assert resp.data == b"inside"


def test_images_rejects_sibling_dir_with_shared_prefix(image_client):
    resp = image_client.get("/_images/../maps-private/secret.png")
    assert resp.status_code in (403, 404)
    assert resp.data != b"secret"
