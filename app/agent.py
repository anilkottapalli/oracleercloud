from __future__ import annotations

import json
from typing import Any, Dict, List

from openai import AzureOpenAI

from app.config import load_config
from app.tools.oracle_catalog import search_catalog
from app.tools.oracle_rest import execute_oracle_rest


class OracleERPAgent:
    """Multi-step ReAct-style Oracle ERP agent using tool calls."""

    def __init__(self) -> None:
        config = load_config()
        self.client = AzureOpenAI(
            api_key=config.azure.api_key,
            api_version=config.azure.api_version,
            azure_endpoint=config.azure.endpoint,
        )
        self.model = config.azure.deployment_gpt54
        self.tools: List[Dict[str, Any]] = [
            {
                "type": "function",
                "function": {
                    "name": "search_catalog",
                    "description": "Search for the correct Oracle REST endpoint URL and query parameters for a module (AP, GL, CM).",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {"type": "string"},
                            "module_hint": {"type": ["string", "null"]},
                            "limit": {"type": "integer"},
                        },
                        "required": ["query"],
                        "additionalProperties": False,
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "execute_oracle_rest",
                    "description": "Execute a GET request to Oracle ERP Cloud. Requires the full path and optional query string.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "path": {"type": "string"},
                            "q": {
                                "type": ["string", "null"],
                                "description": "The Oracle 'q' filter string",
                            },
                        },
                        "required": ["path"],
                        "additionalProperties": False,
                    },
                },
            },
        ]

    def chat(self, user_query: str) -> str:
        messages: List[Dict[str, Any]] = [
            {
                "role": "system",
                "content": (
                    "You are a grounded Oracle ERP Agent. "
                    "1. ALWAYS search the catalog first. "
                    "2. If you need an ID from one response to call another API, do it in steps. "
                    "3. NEVER hallucinate data; if the tool returns empty, say so."
                ),
            },
            {"role": "user", "content": user_query},
        ]

        for _ in range(5):
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=self.tools,
            )
            msg = response.choices[0].message
            messages.append(msg.model_dump(exclude_none=True))

            if not msg.tool_calls:
                return msg.content or "No response generated."

            for tool_call in msg.tool_calls:
                args = json.loads(tool_call.function.arguments or "{}")
                if tool_call.function.name == "search_catalog":
                    result = search_catalog(**args)
                else:
                    result = execute_oracle_rest(**args)

                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": json.dumps(result),
                    }
                )

        return "I reached the maximum number of reasoning steps before finalizing an answer."


def build_runtime():
    from app.orchestration import OracleAgentRuntime

    config = load_config()
    return OracleAgentRuntime(config)
