from __future__ import annotations

import json
import os
from typing import Any, Dict, List

from app.agent import build_runtime
from app.dashboard import render_question_metrics_dashboard
from app.rendering import render_records_table as build_records_table, render_response_bundle, render_trace_summary

MCP_IMPORT_ERROR: Exception | None = None
try:
    from mcp.server.fastmcp import FastMCP
except Exception as exc:  # pragma: no cover - optional dependency for packaging/runtime
    FastMCP = None  # type: ignore[assignment]
    MCP_IMPORT_ERROR = exc


def _runtime():
    return build_runtime()


def _normalize_context(context: Dict[str, Any] | None = None) -> Dict[str, Any]:
    return context or {}


if FastMCP is not None:
    mcp = FastMCP(os.environ.get("MCP_SERVER_NAME", "oracle-erp-agent"))

    @mcp.tool()
    def get_supported_modules() -> Dict[str, List[str]]:
        return {"modules": ["GL", "AP", "CM", "FA", "PO"]}

    @mcp.tool()
    def get_question_library_summary() -> Dict[str, Any]:
        runtime = _runtime()
        return runtime.question_library.summary()

    @mcp.tool()
    def search_common_questions(query: str, module_hint: str | None = None, limit: int = 10) -> Dict[str, Any]:
        runtime = _runtime()
        return runtime.question_library.search(query=query, module_hint=module_hint, limit=limit)

    @mcp.tool()
    def get_supported_intents(module_hint: str | None = None, limit: int = 50) -> Dict[str, Any]:
        runtime = _runtime()
        library = runtime.question_library.search(query="status lookup summary exception", module_hint=module_hint, limit=limit)
        intents = []
        seen = set()
        for match in library.get("matches", []):
            intent = match.get("intent_id")
            if intent and intent not in seen:
                intents.append({
                    "intent_id": intent,
                    "module": match.get("module"),
                    "question": match.get("question"),
                    "expected_plan_family": match.get("expected_plan_family"),
                })
                seen.add(intent)
        return {"module_hint": module_hint, "intents": intents}

    @mcp.tool()
    def query_oracle_erp(question: str, module_hint: str | None = None, context: Dict[str, Any] | None = None) -> Dict[str, Any]:
        runtime = _runtime()
        envelope = {
            "question": question,
            "module_hint": module_hint,
            "user_context": _normalize_context(context),
            "response_mode": "concise",
        }
        result = runtime.ask(json.dumps(envelope, ensure_ascii=False))
        if isinstance(result, dict):
            return result
        return {
            "status": "success",
            "answer": str(result),
            "module": module_hint,
            "matched_questions": runtime.question_library.search(question, module_hint, limit=3).get("matches", []),
        }

    @mcp.tool()
    def render_oracle_answer(payload: Dict[str, Any], include_table: bool = True, include_trace: bool = True) -> Dict[str, Any]:
        return render_response_bundle(payload, include_table=include_table, include_trace=include_trace)

    @mcp.tool()
    def render_records_table(records: List[Dict[str, Any]], title: str = "Results", limit: int = 25) -> Dict[str, Any]:
        return build_records_table(records, title=title, limit=limit)

    @mcp.tool()
    def render_trace(payload: Dict[str, Any]) -> Dict[str, Any]:
        return render_trace_summary(payload)

    @mcp.tool()
    def render_question_dashboard(payload: Dict[str, Any], metric_fields: List[str] | None = None, dimension_fields: List[str] | None = None, top_n: int = 10) -> Dict[str, Any]:
        return render_question_metrics_dashboard(
            payload,
            metric_fields=metric_fields,
            dimension_fields=dimension_fields,
            top_n=top_n,
        )


def run_stdio() -> None:
    if FastMCP is None:
        raise RuntimeError(f"MCP dependency not installed: {MCP_IMPORT_ERROR}")
    mcp.run()
