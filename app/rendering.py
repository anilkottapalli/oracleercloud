from __future__ import annotations

from typing import Any, Dict, List


def _stringify(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        return str(value)
    return str(value)


def render_summary_card(payload: Dict[str, Any]) -> Dict[str, Any]:
    data = payload.get("data", {}) or {}
    fields = []

    preferred_keys = [
        "count",
        "total_amount",
        "currency",
        "invoice_number",
        "po_number",
        "root_cause",
        "payment_status",
        "business_unit",
    ]

    for key in preferred_keys:
        if key in data:
            fields.append({"label": key.replace("_", " ").title(), "value": _stringify(data.get(key))})

    if not fields:
        for key, value in list(data.items())[:6]:
            fields.append({"label": key.replace("_", " ").title(), "value": _stringify(value)})

    return {
        "type": "summary_card",
        "title": payload.get("module") or payload.get("module_hint") or "Oracle ERP Result",
        "status": payload.get("status", "success"),
        "answer": payload.get("answer", ""),
        "fields": fields,
        "warnings": payload.get("warnings", []),
    }


def render_records_table(records: List[Dict[str, Any]], title: str = "Results", limit: int = 25) -> Dict[str, Any]:
    safe_records = records[: max(1, limit)]
    if not safe_records:
        return {"type": "table", "title": title, "columns": [], "rows": []}

    columns = list(safe_records[0].keys())
    rows = [[_stringify(row.get(col)) for col in columns] for row in safe_records]

    return {
        "type": "table",
        "title": title,
        "columns": columns,
        "rows": rows,
        "row_count": len(safe_records),
    }


def render_trace_summary(payload: Dict[str, Any]) -> Dict[str, Any]:
    endpoint_calls = payload.get("endpoint_calls", []) or []
    trace_rows = []
    for idx, call in enumerate(endpoint_calls, start=1):
        trace_rows.append({
            "step": call.get("step", idx),
            "resource": call.get("resource", ""),
            "path": call.get("path", ""),
            "purpose": call.get("purpose", ""),
            "status_code": call.get("status_code"),
        })

    return {
        "type": "trace_summary",
        "plan_id": payload.get("plan_id"),
        "intent_id": payload.get("intent_id"),
        "confidence": payload.get("confidence", 0.0),
        "warnings": payload.get("warnings", []),
        "steps": trace_rows,
    }


def render_response_bundle(payload: Dict[str, Any], include_table: bool = True, include_trace: bool = True) -> Dict[str, Any]:
    bundle: Dict[str, Any] = {
        "summary_card": render_summary_card(payload),
    }

    data = payload.get("data", {}) or {}
    records = []
    if isinstance(data.get("records"), list):
        records = [r for r in data["records"] if isinstance(r, dict)]

    if include_table:
        bundle["table"] = render_records_table(records, title="Records") if records else {"type": "table", "title": "Records", "columns": [], "rows": []}
    if include_trace:
        bundle["trace"] = render_trace_summary(payload)
    return bundle
