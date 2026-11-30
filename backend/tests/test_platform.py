import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import text

from stovie.bootstrap.api_main import create_api_app
from stovie.bootstrap.logging_setup import mask_secrets
from stovie.bootstrap.settings import Settings
from stovie.platform.persistence.alembic_setup import head_revision, upgrade_to_head
from stovie.platform.persistence.engine import create_sqlite_engine
from stovie.platform.storage.blob import FilesystemBlobStorage


def test_settings_secret_required_and_min_length(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("APP_SECRET_KEY", raising=False)
    with pytest.raises(ValidationError):
        Settings()
    with pytest.raises(ValidationError, match="32 characters"):
        Settings(app_secret_key="short")
    monkeypatch.setenv("STOVIE_MODULES__DISABLED", "shopping, ai")
    monkeypatch.setenv("APP_SECRET_KEY", "k" * 32)
    assert Settings().modules_disabled == ["shopping", "ai"]


def test_sqlite_pragmas_and_empty_migrations(tmp_path):
    engine = create_sqlite_engine(tmp_path / "t.db")
    with engine.connect() as c:
        assert c.execute(text("PRAGMA journal_mode")).scalar() == "wal"
        assert c.execute(text("PRAGMA foreign_keys")).scalar() == 1
    upgrade_to_head(engine)  # applies every module's revisions
    assert head_revision() is not None


def test_blob_storage(tmp_path):
    s = FilesystemBlobStorage(tmp_path)
    key = s.put(b"abc")
    assert s.get(key) == b"abc" and key != s.put(b"abc")
    s.delete(key)
    s.delete(key)
    with pytest.raises(KeyError):
        s.get(key)
    for bad in ("../x", "/etc/passwd", "aa/../../x"):
        with pytest.raises(KeyError):
            s.get(bad)


def test_log_masking():
    out = mask_secrets(
        None, "info", {"event": "login", "password": "p", "nested": {"Access_Token": "t", "ok": 1}}
    )
    assert out == {"event": "login", "password": "***", "nested": {"Access_Token": "***", "ok": 1}}


def test_api_app_boots_with_migrations(settings):
    with TestClient(create_api_app(settings), client=("127.0.0.1", 1)) as client:
        assert client.get("/internal/ping").status_code == 200
        assert client.get("/api/v1/system/capabilities").json()["capabilities"]["auth.registration"] is True


def test_version_title_migration_backfills_existing_versions(tmp_path):
    from alembic import command

    from stovie.platform.persistence.alembic_setup import make_alembic_config

    engine = create_sqlite_engine(tmp_path / "m.db")
    cfg = make_alembic_config(engine)
    command.upgrade(cfg, "b195276d2d27")
    rid, v1, v2, uid = "1" * 32, "2" * 32, "3" * 32, "4" * 32
    with engine.begin() as c:
        c.execute(
            text(
                "INSERT INTO recipes (id, title, title_key, tags, source_url, source_text, origin, "
                "is_favorite, current_version_id, created_at) VALUES "
                "(:rid, 'Gulasch', 'gulasch', '[\"Fleisch\"]', 'https://a.example', 'Oma', 'manual', "
                "0, :v2, '2026-01-01')"
            ),
            {"rid": rid, "v2": v2},
        )
        for n, vid in ((1, v1), (2, v2)):
            c.execute(
                text(
                    "INSERT INTO recipe_versions (id, recipe_id, version_no, steps, created_by, created_at) "
                    "VALUES (:vid, :rid, :n, '[]', :uid, '2026-01-01')"
                ),
                {"vid": vid, "rid": rid, "n": n, "uid": uid},
            )
    command.upgrade(cfg, "head")
    with engine.connect() as c:
        rows = c.execute(text("SELECT title, tags, source_url, source_text FROM recipe_versions")).all()
    assert rows == [("Gulasch", '["Fleisch"]', "https://a.example", "Oma")] * 2
