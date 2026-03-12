from __future__ import annotations

import json
import os
import time
import uuid
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import Depends, FastAPI, Header, HTTPException, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.dashboard import render_question_metrics_dashboard
from app.rendering import render_response_bundle, render_records_table


class QueryRequest(BaseModel):
    question: str = Field(..., description="Natural-language Oracle ERP Cloud question.")
    session_id: Optional[str] = Field(None, description="Optional client session identifier.")
    module_hint: Optional[str] = Field(None, description="Optional Oracle module hint such as GL, AP, FA, CM, or PO.")
    user_id: Optional[str] = Field(None, description="Optional stable caller identifier for defaults and memory.")
    user_context: Dict[str, Any] = Field(default_factory=dict, description="Optional business context such as business unit, ledger, supplier, or locale.")
    default_values: Dict[str, Any] = Field(default_factory=dict, description="Optional explicit defaults the caller is allowed to apply.")
    lookup_values: Dict[str, List[str]] = Field(default_factory=dict, description="Optional lookup dictionaries or choice lists from the caller.")
    response_mode: str = Field(default="concise", description="Response verbosity: concise or detailed.")


class TraceStep(BaseModel):
    step: int
    resource: str
    path: str
    purpose: str
    status_code: Optional[int] = None


class DisambiguationOption(BaseModel):
    type: str
    label: str
    value: Optional[str] = None


class QuestionHint(BaseModel):
    id: str
    module: str
    question: str
    intent_id: str
    score: Optional[int] = None


class RenderRequest(BaseModel):
    payload: Dict[str, Any] = Field(..., description="Previously returned Oracle query payload or compatible dict.")
    include_table: bool = Field(default=True, description="Include table rendering when records are present.")
    include_trace: bool = Field(default=True, description="Include trace summary rendering.")
    table_title: str = Field(default="Results", description="Optional title when rendering a standalone table.")
    records: List[Dict[str, Any]] = Field(default_factory=list, description="Optional explicit records list for table rendering.")


class RenderResponse(BaseModel):
    renderings: Dict[str, Any]


class QuestionMetricsDashboardRequest(BaseModel):
    payload: Dict[str, Any] = Field(..., description="Oracle answer payload to summarize into useful metrics.")
    metric_fields: List[str] = Field(default_factory=list, description="Optional numeric fields to aggregate.")
    dimension_fields: List[str] = Field(default_factory=list, description="Optional categorical fields for breakdowns.")
    top_n: int = Field(default=10, description="Maximum rows or bars to render.")


class QueryResponse(BaseModel):
    request_id: str
    status: str = "success"
    answer: str
    session_id: Optional[str] = None
    module: Optional[str] = None
    module_hint: Optional[str] = None
    intent_id: Optional[str] = None
    plan_id: Optional[str] = None
    confidence: float = 0.5
    resolved_entities: Dict[str, Any] = Field(default_factory=dict)
    defaults_applied: Dict[str, Any] = Field(default_factory=dict)
    filters_applied: Dict[str, Any] = Field(default_factory=dict)
    endpoint_calls: List[TraceStep] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    disambiguation_options: List[DisambiguationOption] = Field(default_factory=list)
    data: Dict[str, Any] = Field(default_factory=dict)
    matched_questions: List[QuestionHint] = Field(default_factory=list)
    latency_ms: int


app = FastAPI(
    title="Oracle ERP Copilot API",
    version="2.1.0",
    description=(
        "Thin HTTPS API for Microsoft Copilot Studio and MCP wrappers. It accepts a natural-language "
        "Oracle ERP Cloud question and returns a grounded answer, clarification, or unsupported result."
    ),
)


@lru_cache(maxsize=1)
def get_runtime():
    from app.agent import build_runtime
    return build_runtime()


@lru_cache(maxsize=1)
def get_connector_api_key() -> str:
    return os.environ.get("CONNECTOR_API_KEY", "")


@lru_cache(maxsize=1)
def get_runtime_environment() -> str:
    return os.environ.get("APP_ENV", os.environ.get("ENVIRONMENT", "development")).strip().lower()


async def require_api_key(x_api_key: str | None = Header(default=None, alias="x-api-key")) -> None:
    expected = get_connector_api_key()
    if not expected:
        if get_runtime_environment() in {"development", "dev", "local", "test"}:
            return
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="CONNECTOR_API_KEY must be configured outside development environments.",
        )
    if x_api_key != expected:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing x-api-key header.",
        )


@app.get("/health", summary="Health check", tags=["system"])
def health() -> Dict[str, str]:
    return {"status": "ok"}


def _match_hints(runtime: Any, request: QueryRequest) -> List[Dict[str, Any]]:
    if not hasattr(runtime, "question_library"):
        return []
    return runtime.question_library.search(request.question, request.module_hint, limit=3).get("matches", [])


def _normalize_runtime_output(result: Any, request: QueryRequest, request_id: str, latency_ms: int, question_matches: Optional[List[Dict[str, Any]]] = None) -> QueryResponse:
    hints = [
        {"id": m.get("id"), "module": m.get("module"), "question": m.get("question"), "intent_id": m.get("intent_id"), "score": m.get("score")}
        for m in (question_matches or [])
    ]
    if isinstance(result, dict):
        payload = dict(result)
        payload.setdefault("request_id", request_id)
        payload.setdefault("status", "success")
        payload.setdefault("answer", "No answer was produced.")
        payload.setdefault("session_id", request.session_id)
        payload.setdefault("module", request.module_hint)
        payload.setdefault("module_hint", request.module_hint)
        payload.setdefault("latency_ms", latency_ms)
        payload.setdefault("defaults_applied", request.default_values)
        payload.setdefault("resolved_entities", {})
        payload.setdefault("filters_applied", {})
        payload.setdefault("endpoint_calls", [])
        payload.setdefault("warnings", [])
        payload.setdefault("disambiguation_options", [])
        payload.setdefault("data", {})
        payload.setdefault("matched_questions", hints)
        payload.setdefault("confidence", 0.5)
        return QueryResponse(**payload)

    return QueryResponse(
        request_id=request_id,
        status="success",
        answer=str(result),
        session_id=request.session_id,
        module=request.module_hint,
        module_hint=request.module_hint,
        latency_ms=latency_ms,
        defaults_applied=request.default_values,
        matched_questions=hints,
    )


@app.post("/oracle/query", response_model=QueryResponse, summary="Ask Oracle ERP", tags=["oracle"])
def ask_oracle(request: QueryRequest, _: None = Depends(require_api_key)) -> QueryResponse:
    runtime = get_runtime()
    question_matches = _match_hints(runtime, request)
    if hasattr(runtime, "learner") and hasattr(runtime.learner, "capture_observation"):
        runtime.learner.capture_observation(
            question=request.question,
            module_hint=request.module_hint,
            session_id=request.session_id,
            user_id=request.user_id,
            details={"seed_matches": question_matches[:3], "response_mode": request.response_mode},
        )
    request_id = str(uuid.uuid4())
    envelope = {
        "question": request.question.strip(),
        "module_hint": request.module_hint,
        "user_id": request.user_id,
        "user_context": request.user_context,
        "default_values": request.default_values,
        "lookup_values": request.lookup_values,
        "response_mode": request.response_mode,
    }
    started = time.perf_counter()
    answer = runtime.ask(json.dumps(envelope, ensure_ascii=False))
    latency_ms = int((time.perf_counter() - started) * 1000)
    return _normalize_runtime_output(answer, request, request_id, latency_ms, question_matches=question_matches)


@app.get("/swagger/copilot-studio.json", summary="Connector swagger", tags=["system"])
def get_swagger(_: None = Depends(require_api_key)) -> JSONResponse:
    swagger_path = Path(__file__).resolve().parent.parent / "openapi" / "copilot-studio.swagger.json"
    if not swagger_path.exists():
        raise HTTPException(status_code=404, detail="Swagger file not found.")
    return JSONResponse(content=json.loads(swagger_path.read_text(encoding="utf-8")))


@app.get("/question-library/summary", summary="Question library summary", tags=["questions"])
def question_library_summary(_: None = Depends(require_api_key)) -> Dict[str, Any]:
    runtime = get_runtime()
    if not hasattr(runtime, "question_library"):
        return {"total_questions": 0, "modules": {}}
    return runtime.question_library.summary()


@app.post("/question-library/search", summary="Search seeded question library", tags=["questions"])
def question_library_search(request: QueryRequest, _: None = Depends(require_api_key)) -> Dict[str, Any]:
    runtime = get_runtime()
    if not hasattr(runtime, "question_library"):
        return {"query": request.question, "module_hint": request.module_hint, "total_matches": 0, "matches": []}
    return runtime.question_library.search(request.question, request.module_hint, limit=10)


@app.get("/render/capabilities", summary="List supported render tools", tags=["render"])
def render_capabilities(_: None = Depends(require_api_key)) -> Dict[str, Any]:
    return {
        "renderers": [
            {"name": "summary_card", "description": "Compact business summary card for an Oracle answer payload."},
            {"name": "table", "description": "Table renderer for records lists."},
            {"name": "trace_summary", "description": "Trace renderer for plan and endpoint calls."},
            {"name": "response_bundle", "description": "Build summary, optional table, and trace together."},
        ]
    }


@app.post("/render/answer", response_model=RenderResponse, summary="Render Oracle answer payload", tags=["render"])
def render_answer(request: RenderRequest, _: None = Depends(require_api_key)) -> RenderResponse:
    payload = dict(request.payload)
    renderings = render_response_bundle(
        payload,
        include_table=request.include_table,
        include_trace=request.include_trace,
    )
    if request.records:
        renderings["table"] = render_records_table(request.records, title=request.table_title)
    return RenderResponse(renderings=renderings)


@app.post("/render/question-dashboard", summary="Render useful metrics for one user question result", tags=["render"])
def render_question_dashboard(request: QuestionMetricsDashboardRequest, _: None = Depends(require_api_key)) -> Dict[str, Any]:
    dashboard = render_question_metrics_dashboard(
        request.payload,
        metric_fields=request.metric_fields or None,
        dimension_fields=request.dimension_fields or None,
        top_n=request.top_n,
    )
    return {"dashboard": dashboard}
