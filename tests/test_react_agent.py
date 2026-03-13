from __future__ import annotations

from types import SimpleNamespace

from app.agent import OracleERPAgent
from app.tools.oracle_catalog import search_catalog
from app.tools.oracle_rest import execute_oracle_rest


def test_search_catalog_wrapper_uses_supplied_seed(repo_tmp_path) -> None:
    seed = repo_tmp_path / "catalog.json"
    seed.write_text(
        '[{"module":"AP","method":"GET","path":"/invoices","business_object":"Invoices","description":"Payables invoices","likely_filters":["vendorId"],"child_resources":[]}]',
        encoding="utf-8",
    )

    result = search_catalog("invoice", seed_json_path=str(seed))

    assert result["query"] == "invoice"
    assert result["candidates"]
    assert result["candidates"][0]["path"] == "/invoices"


def test_execute_oracle_rest_wrapper_returns_items(monkeypatch) -> None:
    class DummyClient:
        def call(self, **kwargs):
            assert kwargs["method"] == "GET"
            assert kwargs["path"] == "/invoices"
            assert kwargs["params"] == {"q": "InvoiceId=1"}
            return {"status_code": 200, "url": "x", "payload": {"items": [{"InvoiceId": 1}]}}

    monkeypatch.setattr("app.tools.oracle_rest.OracleRestClient", lambda *_args, **_kwargs: DummyClient())

    result = execute_oracle_rest(path="/invoices", q="InvoiceId=1")

    assert result["items"] == [{"InvoiceId": 1}]
    assert result["status_code"] == 200


def test_react_agent_chat_runs_tool_loop(monkeypatch) -> None:
    calls = []

    def fake_search_catalog(**kwargs):
        calls.append(("search_catalog", kwargs))
        return {"candidates": [{"path": "/suppliers"}]}

    def fake_execute_oracle_rest(**kwargs):
        calls.append(("execute_oracle_rest", kwargs))
        return {"items": [{"SupplierId": 1001}]}

    class FakeCompletions:
        def __init__(self):
            self.turn = 0

        def create(self, **_kwargs):
            self.turn += 1
            if self.turn == 1:
                msg = SimpleNamespace(
                    content=None,
                    tool_calls=[
                        SimpleNamespace(
                            id="c1",
                            function=SimpleNamespace(name="search_catalog", arguments='{"query":"supplier invoices"}'),
                        )
                    ],
                    model_dump=lambda exclude_none=True: {"role": "assistant", "content": None},
                )
            elif self.turn == 2:
                msg = SimpleNamespace(
                    content=None,
                    tool_calls=[
                        SimpleNamespace(
                            id="c2",
                            function=SimpleNamespace(name="execute_oracle_rest", arguments='{"path":"/suppliers","q":"SupplierNumber=1001"}'),
                        )
                    ],
                    model_dump=lambda exclude_none=True: {"role": "assistant", "content": None},
                )
            else:
                msg = SimpleNamespace(content="Done", tool_calls=None, model_dump=lambda exclude_none=True: {"role": "assistant", "content": "Done"})

            return SimpleNamespace(choices=[SimpleNamespace(message=msg)])

    class FakeAzureOpenAI:
        def __init__(self, *args, **kwargs):
            self.chat = SimpleNamespace(completions=FakeCompletions())

    monkeypatch.setattr("app.agent.AzureOpenAI", FakeAzureOpenAI)
    monkeypatch.setattr("app.agent.search_catalog", fake_search_catalog)
    monkeypatch.setattr("app.agent.execute_oracle_rest", fake_execute_oracle_rest)

    agent = OracleERPAgent()
    answer = agent.chat("Get supplier invoices")

    assert answer == "Done"
    assert calls[0][0] == "search_catalog"
    assert calls[1][0] == "execute_oracle_rest"
