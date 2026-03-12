from fastapi.testclient import TestClient

from app.copilot_api import app
import app.copilot_api as copilot_api


class DummyRuntime:
    def ask(self, prompt: str) -> str:
        return f"dummy answer for: {prompt}"


def test_health() -> None:
    client = TestClient(app)
    response = client.get('/health')
    assert response.status_code == 200
    assert response.json()['status'] == 'ok'


def test_query_requires_key_when_configured(monkeypatch) -> None:
    monkeypatch.setattr(copilot_api, 'get_runtime', lambda: DummyRuntime())
    monkeypatch.setattr(copilot_api, 'get_connector_api_key', lambda: 'secret')
    client = TestClient(app)

    response = client.post('/oracle/query', json={'question': 'hello'})
    assert response.status_code == 401


def test_query_success(monkeypatch) -> None:
    monkeypatch.setattr(copilot_api, 'get_runtime', lambda: DummyRuntime())
    monkeypatch.setattr(copilot_api, 'get_connector_api_key', lambda: '')
    monkeypatch.setattr(copilot_api, 'get_runtime_environment', lambda: 'development')
    client = TestClient(app)

    response = client.post(
        '/oracle/query',
        json={
            'question': 'show unpaid ap invoices',
            'module_hint': 'AP',
            'user_context': {'business_unit': 'Vision Operations'},
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert 'dummy answer' in body['answer']
    assert body['module_hint'] == 'AP'


def test_query_requires_key_outside_development(monkeypatch) -> None:
    monkeypatch.setattr(copilot_api, 'get_runtime', lambda: DummyRuntime())
    monkeypatch.setattr(copilot_api, 'get_connector_api_key', lambda: '')
    monkeypatch.setattr(copilot_api, 'get_runtime_environment', lambda: 'production')
    client = TestClient(app)

    response = client.post('/oracle/query', json={'question': 'hello'})
    assert response.status_code == 503
