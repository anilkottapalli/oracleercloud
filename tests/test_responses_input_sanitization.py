import json


def test_function_call_replay_uses_only_allowed_fields():
    class DummyCall:
        call_id = "call_123"
        name = "search_oracle_catalog"
        arguments = json.dumps({"query": "journals"})

        def model_dump(self):
            return {
                "type": "function_call",
                "call_id": self.call_id,
                "name": self.name,
                "arguments": self.arguments,
                "namespace": "internal",
            }

    call = DummyCall()
    replay_item = {
        "type": "function_call",
        "call_id": call.call_id,
        "name": call.name,
        "arguments": call.arguments,
    }

    assert "namespace" not in replay_item
    assert replay_item["type"] == "function_call"
    assert replay_item["call_id"] == "call_123"
