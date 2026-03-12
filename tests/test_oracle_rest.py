import httpx

from app.config import OracleConfig
from app.tools.oracle_rest import OracleRestClient


def test_oracle_rest_returns_structured_auth_error() -> None:
    client = OracleRestClient(
        OracleConfig(
            base_url="https://example.oraclecloud.com",
            auth_type="bearer",
            bearer_token="",
        )
    )

    result = client.call(method="GET", path="/invoices")
    assert result["status_code"] == 401
    assert result["error"]["type"] == "auth_config_error"


def test_oracle_rest_returns_structured_request_error(monkeypatch) -> None:
    client = OracleRestClient(
        OracleConfig(
            base_url="https://example.oraclecloud.com",
            auth_type="bearer",
            bearer_token="token",
        )
    )

    class DummyClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def request(self, *args, **kwargs):
            request = httpx.Request("GET", "https://example.oraclecloud.com/fscmRestApi/resources/latest/invoices")
            raise httpx.ConnectError("network down", request=request)

    monkeypatch.setattr(httpx, "Client", DummyClient)

    result = client.call(method="GET", path="/invoices")
    assert result["status_code"] == 503
    assert result["error"]["type"] == "request_error"


def test_oracle_rest_expands_registry_path_to_runtime_url(monkeypatch) -> None:
    client = OracleRestClient(
        OracleConfig(
            base_url="https://example.oraclecloud.com",
            auth_type="bearer",
            bearer_token="token",
        )
    )
    captured = {}

    class DummyResponse:
        def __init__(self, request):
            self.status_code = 200
            self.request = request
            self.headers = {"content-type": "application/json"}

        def json(self):
            return {"items": []}

        @property
        def text(self):
            return '{"items": []}'

    class DummyClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def request(self, method, url, headers=None, params=None, json=None):
            captured['url'] = url
            request = httpx.Request(method, url, params=params)
            return DummyResponse(request)

    monkeypatch.setattr(httpx, "Client", DummyClient)

    result = client.call(method="GET", path="/journalBatches", params={"limit": 1})
    assert result["status_code"] == 200
    assert captured['url'] == "https://example.oraclecloud.com/fscmRestApi/resources/latest/journalBatches"
