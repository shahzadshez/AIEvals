import json
import time
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.data import PURCHASES
from app.main import create_app
from app.records import write_record
from app.tools import issue_refund_ticket


TOKEN = "test-secret"


class FakeAgent:
    def __init__(self, *, error=None, delay=0, continuing=True):
        self.calls = []
        self.error = error
        self.delay = delay
        self.continuing = continuing

    def invoke(self, payload, config):
        if self.delay:
            time.sleep(self.delay)
        if self.error:
            raise self.error
        self.calls.append((payload, config))
        call = {"name": "get_user_purchase_history", "args": {"customer_id": "user123"}, "id": "secret-call-id"}
        tool_result = SimpleNamespace(name="get_user_purchase_history", content='{"book": {"price": 23}}')
        return {
            "messages": [SimpleNamespace(tool_calls=[call]), tool_result],
            "structured_response": SimpleNamespace(answer="How can I help with the refund?", conversation=self.continuing),
        }


@pytest.fixture
def client_factory(tmp_path: Path):
    clients = []

    def create(agent: FakeAgent | None = None):
        instance = agent or FakeAgent()
        app = create_app(agent_factory=lambda: instance, token=TOKEN, gemini_key="fake-gemini-key", record_dir=tmp_path)
        test_client = TestClient(app)
        test_client.__enter__()
        clients.append(test_client)
        return test_client, instance

    yield create
    for test_client in clients:
        test_client.__exit__(None, None, None)


def test_health_is_public_and_minimal(client_factory):
    test_client, _ = client_factory()
    response = test_client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["request_id"] == response.headers["X-Request-ID"]


def test_startup_requires_both_credentials(monkeypatch):
    monkeypatch.delenv("HOSTED_AGENT_TOKEN", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    app = create_app(agent_factory=FakeAgent)
    try:
        with TestClient(app):
            assert False, "startup should fail without credentials"
    except RuntimeError as error:
        assert "HOSTED_AGENT_TOKEN" in str(error)


def test_authentication_and_request_validation_have_request_ids(tmp_path, client_factory):
    test_client, _ = client_factory()
    missing = test_client.post("/v1/chat", json={"message": "Hello"})
    assert missing.status_code == 401
    assert missing.json()["request_id"] == missing.headers["X-Request-ID"]
    invalid_token = test_client.post("/v1/chat", headers={"Authorization": "Bearer wrong"}, json={"message": "Hello"})
    assert invalid_token.status_code == 401
    assert invalid_token.json()["request_id"] == invalid_token.headers["X-Request-ID"]
    invalid = test_client.post("/v1/chat", headers={"Authorization": f"Bearer {TOKEN}"}, json={"message": "  "})
    assert invalid.status_code == 422
    assert invalid.json()["request_id"] == invalid.headers["X-Request-ID"]
    assert (tmp_path / f"{missing.json()['request_id']}.json").exists()
    assert (tmp_path / f"{invalid_token.json()['request_id']}.json").exists()
    assert (tmp_path / f"{invalid.json()['request_id']}.json").exists()


def test_success_ids_continuity_tool_sanitizing_and_recording(tmp_path, client_factory):
    test_client, agent = client_factory()
    headers = {"Authorization": f"Bearer {TOKEN}"}
    first = test_client.post("/v1/chat", headers=headers, json={"message": "I need a refund"})
    first_body = first.json()
    assert first.status_code == 200, first.text
    assert first_body["request_id"] == first.headers["X-Request-ID"]
    assert first_body["conversation_id"]
    assert first_body["conversation_status"] == "in_progress"
    assert first_body["tool_calls"][0]["name"] == "get_user_purchase_history"
    assert "id" not in first_body["tool_calls"][0]
    assert first_body["tool_calls"][1]["result"]

    second = test_client.post("/v1/chat", headers=headers,
                              json={"message": "user123", "conversation_id": first_body["conversation_id"]})
    assert second.status_code == 200
    assert second.json()["conversation_id"] == first_body["conversation_id"]
    assert first_body["request_id"] != second.json()["request_id"]
    assert agent.calls[0][1]["configurable"]["thread_id"] == agent.calls[1][1]["configurable"]["thread_id"]

    record = json.loads((tmp_path / f"{first_body['request_id']}.json").read_text(encoding="utf-8"))
    assert record["agent_input"] == "I need a refund"
    assert record["answer"] == first_body["answer"]
    assert record["duration_seconds"] >= 0


def test_agent_error_is_recorded(tmp_path, client_factory):
    test_client, _ = client_factory(FakeAgent(error=ValueError("model error")))
    response = test_client.post("/v1/chat", headers={"Authorization": f"Bearer {TOKEN}"}, json={"message": "hello"})
    assert response.status_code == 502
    record = json.loads((tmp_path / f"{response.headers['X-Request-ID']}.json").read_text(encoding="utf-8"))
    assert record["answer"] is None
    assert record["conversation_status"] == "error"
    assert "ValueError" in record["error"]


def test_completed_conversation_status(client_factory):
    test_client, _ = client_factory(FakeAgent(continuing=False))
    response = test_client.post("/v1/chat", headers={"Authorization": f"Bearer {TOKEN}"}, json={"message": "Thanks"})
    assert response.status_code == 200, response.text
    assert response.json()["conversation_status"] == "completed"


def test_timeout_returns_service_error_and_records_it(tmp_path, monkeypatch, client_factory):
    monkeypatch.setenv("AGENT_REQUEST_TIMEOUT_SECONDS", "0.02")
    test_client, _ = client_factory(FakeAgent(delay=0.15))
    response = test_client.post("/v1/chat", headers={"Authorization": f"Bearer {TOKEN}"}, json={"message": "hello"})
    assert response.status_code == 504
    assert "timed out" in response.json()["detail"]
    record = json.loads((tmp_path / f"{response.headers['X-Request-ID']}.json").read_text(encoding="utf-8"))
    assert record["conversation_status"] == "error"
    assert "timed out" in record["error"]


def test_provider_timeout_is_returned_as_504_and_recorded(tmp_path, client_factory):
    class ProviderTimeout(Exception):
        pass

    test_client, _ = client_factory(FakeAgent(error=ProviderTimeout("deadline reached")))
    response = test_client.post("/v1/chat", headers={"Authorization": f"Bearer {TOKEN}"}, json={"message": "hello"})
    assert response.status_code == 504
    assert "timed out" in response.json()["detail"]
    record = json.loads((tmp_path / f"{response.headers['X-Request-ID']}.json").read_text(encoding="utf-8"))
    assert "timed out" in record["error"]


def test_request_record_is_written_atomically(tmp_path):
    record = {"request_id": "request-1", "answer": "done"}
    write_record(record, tmp_path)
    assert json.loads((tmp_path / "request-1.json").read_text(encoding="utf-8")) == record
    assert list(tmp_path.iterdir()) == [tmp_path / "request-1.json"]


def test_sample_refund_tool_has_no_external_side_effect():
    before = dict(PURCHASES["user123"])
    result = issue_refund_ticket.invoke({"customer_id": "user123", "items": [{"name": "pen"}]})
    assert "ticket issued" in result["message"]
    assert PURCHASES["user123"] == before
