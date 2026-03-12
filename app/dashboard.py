from __future__ import annotations

from collections import Counter
from typing import Any, Dict, List


def _coerce_number(value: Any) -> float | None:
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value.replace(",", ""))
        except Exception:
            return None
    return None


def _extract_records(payload: Dict[str, Any]) -> List[Dict[str, Any]]:
    data = payload.get("data", {}) or {}
    records = data.get("records", [])
    if isinstance(records, list):
        return [r for r in records if isinstance(r, dict)]
    return []


def render_question_metrics_dashboard(
    payload: Dict[str, Any],
    *,
    metric_fields: List[str] | None = None,
    dimension_fields: List[str] | None = None,
    top_n: int = 10,
) -> Dict[str, Any]:
    metric_fields = metric_fields or ["amount", "entered_amount", "accounted_amount", "debit", "credit"]
    dimension_fields = dimension_fields or [
        "period_name", "source", "journal_source", "currency", "status",
        "posting_status", "supplier", "business_unit", "ledger", "category"
    ]

    data = payload.get("data", {}) or {}
    records = _extract_records(payload)

    summary_cards: List[Dict[str, Any]] = []
    charts: List[Dict[str, Any]] = []
    tables: List[Dict[str, Any]] = []
    warnings: List[str] = list(payload.get("warnings", []))

    summary_cards.append({"label": "Returned Records", "value": len(records)})
    if "count" in data:
        summary_cards.append({"label": "Reported Count", "value": data.get("count")})
    if payload.get("module"):
        summary_cards.append({"label": "Module", "value": payload.get("module")})
    if payload.get("intent_id"):
        summary_cards.append({"label": "Intent", "value": payload.get("intent_id")})

    for key in ["period_name", "journal_source", "source", "currency", "ledger", "business_unit", "supplier"]:
        if key in data:
            summary_cards.append({"label": key.replace("_", " ").title(), "value": data.get(key)})

    metric_summaries = []
    for field in metric_fields:
        vals = []
        for row in records:
            if field in row:
                n = _coerce_number(row.get(field))
                if n is not None:
                    vals.append(n)
        if vals:
            metric_summaries.append({
                "field": field,
                "sum": round(sum(vals), 2),
                "avg": round(sum(vals) / len(vals), 2),
                "min": round(min(vals), 2),
                "max": round(max(vals), 2),
                "count": len(vals),
            })

    if metric_summaries:
        primary = metric_summaries[0]
        summary_cards.append({"label": f"Total {primary['field']}".replace("_", " ").title(), "value": primary["sum"]})
        charts.append({
            "type": "bar",
            "title": "Metric Totals",
            "labels": [m["field"] for m in metric_summaries[:top_n]],
            "values": [m["sum"] for m in metric_summaries[:top_n]],
        })
        tables.append({
            "type": "table",
            "title": "Metric Summary",
            "columns": ["field", "sum", "avg", "min", "max", "count"],
            "rows": [[m["field"], m["sum"], m["avg"], m["min"], m["max"], m["count"]] for m in metric_summaries[:top_n]],
        })

    for dim in dimension_fields:
        counts = Counter()
        for row in records:
            if dim in row and row.get(dim) not in (None, ""):
                counts[str(row.get(dim))] += 1
        if counts:
            top_items = counts.most_common(top_n)
            charts.append({
                "type": "bar",
                "title": f"Breakdown by {dim}".replace("_", " ").title(),
                "labels": [k for k, _ in top_items],
                "values": [v for _, v in top_items],
            })
            tables.append({
                "type": "table",
                "title": f"Top {dim}".replace("_", " ").title(),
                "columns": [dim, "count"],
                "rows": [[k, v] for k, v in top_items],
            })

    if records:
        first = records[0]
        preferred_cols = [c for c in [
            "journal_batch", "journal_name", "period_name", "source", "journal_source",
            "posting_status", "status", "currency", "amount", "entered_amount",
            "accounted_amount", "supplier", "po_number", "invoice_number"
        ] if c in first]
        if not preferred_cols:
            preferred_cols = list(first.keys())[:8]
        tables.append({
            "type": "table",
            "title": "Returned Records Preview",
            "columns": preferred_cols,
            "rows": [[row.get(col, "") for col in preferred_cols] for row in records[:top_n]],
        })
    else:
        warnings.append("No records found in payload.data.records for record-level metrics")

    filters_applied = payload.get("filters_applied", {}) or {}
    resolved_entities = payload.get("resolved_entities", {}) or {}
    if filters_applied or resolved_entities:
        tables.append({
            "type": "table",
            "title": "Applied Context",
            "columns": ["kind", "key", "value"],
            "rows": (
                [["filter", k, v] for k, v in list(filters_applied.items())[:top_n]] +
                [["entity", k, v] for k, v in list(resolved_entities.items())[:top_n]]
            ),
        })

    return {
        "type": "question_metrics_dashboard",
        "summary_cards": summary_cards,
        "charts": charts,
        "tables": tables,
        "warnings": warnings,
    }
