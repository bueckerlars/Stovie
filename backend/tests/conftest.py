import pytest

from stovie.bootstrap.settings import Settings


@pytest.fixture
def settings(tmp_path):
    return Settings(app_secret_key="x" * 32, data_dir=tmp_path / "data", frontend_dir=None)
