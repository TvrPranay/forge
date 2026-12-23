import os

os.environ.setdefault("AI_AGENT_SERVICE_TOKEN", "test-token-" + "x" * 32)

from fastapi.testclient import TestClient  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from main import app  # noqa: E402

client = TestClient(app)


def test_health_is_open():
    assert client.get("/health").json() == {"status": "ok"}


def test_status_requires_token():
    assert client.get("/api/v1/status").json()["error"]["code"] == "unauthorized"
    assert client.get("/api/v1/status", headers={"Authorization": "Bearer wrong"}).status_code == 401


def test_status_with_token():
    token = get_settings().service_token.get_secret_value()
    body = client.get("/api/v1/status", headers={"Authorization": f"Bearer {token}"}).json()
    assert body["evaluation_available"] is False


def test_schema_generates():
    assert "/api/v1/status" in app.openapi()["paths"]
