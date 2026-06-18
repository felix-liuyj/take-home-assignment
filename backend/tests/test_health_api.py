from __future__ import annotations

from fastapi.testclient import TestClient

from main import app


def test_only_root_health_is_exposed() -> None:
    client = TestClient(app)

    assert client.get("/health").status_code == 200
    assert client.get("/api/health").status_code == 404
