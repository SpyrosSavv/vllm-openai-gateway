from __future__ import annotations

from fastapi.testclient import TestClient

from gateway.app.main import app
from gateway.app.settings import settings


class DummyResponse:
    def __init__(self, status_code: int, data: dict):
        self.status_code = status_code
        self._data = data
        self.content = str(data).encode("utf-8")
        self.headers = {"content-type": "application/json"}
        self.text = str(data)

    def json(self) -> dict:
        return self._data


class DummyClient:
    def __init__(self) -> None:
        self.last_payload: dict | None = None

    async def post(self, _: str, json: dict, headers: dict) -> DummyResponse:
        self.last_payload = json
        return DummyResponse(
            200,
            {
                "id": "chatcmpl-test",
                "choices": [{"message": {"content": "ok"}}],
            },
        )

    async def get(self, _: str, headers: dict) -> DummyResponse:
        return DummyResponse(200, {"data": [{"id": settings.default_model}]})


def test_root_endpoint() -> None:
    with TestClient(app) as client:
        r = client.get("/")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_chat_completions_applies_default_model() -> None:
    dummy = DummyClient()
    with TestClient(app) as client:
        app.state.http_client = dummy
        r = client.post(
            "/v1/chat/completions",
            json={"messages": [{"role": "user", "content": "hello"}]},
        )

    assert r.status_code == 200
    assert dummy.last_payload is not None
    assert dummy.last_payload["model"] == settings.default_model

