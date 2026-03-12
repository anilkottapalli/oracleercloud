from app.rendering import render_records_table, render_response_bundle, render_trace_summary


def test_render_records_table():
    result = render_records_table(
        [{"po_number": "450001", "supplier": "ABC"}],
        title="PO Results",
    )
    assert result["type"] == "table"
    assert result["columns"] == ["po_number", "supplier"]
    assert result["rows"][0][0] == "450001"


def test_render_response_bundle():
    payload = {
        "module": "AP",
        "status": "success",
        "answer": "Found 2 invoices",
        "data": {
            "count": 2,
            "records": [{"invoice_number": "INV-1", "amount": 100}]
        },
        "endpoint_calls": [{"step": 1, "resource": "ap_invoices", "path": "/oracle/ap/invoices", "purpose": "lookup"}],
    }
    bundle = render_response_bundle(payload)
    assert bundle["summary_card"]["type"] == "summary_card"
    assert bundle["table"]["type"] == "table"
    assert bundle["trace"]["type"] == "trace_summary"


def test_render_trace_summary():
    payload = {
        "plan_id": "AP_INV_001",
        "intent_id": "ap_invoice_status_lookup",
        "confidence": 0.9,
        "endpoint_calls": [{"step": 1, "resource": "ap_invoices", "path": "/oracle/ap/invoices", "purpose": "lookup", "status_code": 200}],
    }
    trace = render_trace_summary(payload)
    assert trace["type"] == "trace_summary"
    assert trace["steps"][0]["status_code"] == 200
