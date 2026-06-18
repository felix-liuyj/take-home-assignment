from __future__ import annotations

import os
from collections.abc import AsyncIterator

import pytest

os.environ["APP_ENV"] = "test"
os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://report:report@127.0.0.1:55432/report_agent",
)
os.environ["DATABASE_SCHEMA"] = os.environ.get("TEST_DATABASE_SCHEMA", "test_report_agent")
os.environ["AUTO_CREATE_TABLES"] = "false"
os.environ["STORAGE_DIR"] = "./test-storage"

from configs import get_settings
from libs.ctrl.db import configure_database, init_models


@pytest.fixture()
async def configured_database(tmp_path) -> AsyncIterator[None]:
    get_settings.cache_clear()
    storage_dir = tmp_path / "storage"
    database_url = os.environ["DATABASE_URL"]
    os.environ["STORAGE_DIR"] = str(storage_dir)
    get_settings.cache_clear()
    configure_database(database_url)
    await init_models(drop_existing=True)
    yield
