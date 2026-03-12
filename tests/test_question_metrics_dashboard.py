from app.dashboard import render_question_metrics_dashboard


def test_render_question_metrics_dashboard():
    payload = {
        "module": "GL",
        "intent_id": "gl_journal_by_source_lookup",
        "filters_applied": {"period_name": "JAN-26", "journal_source": "SAP Concur"},
        "resolved_entities": {"period_name": "JAN-26", "journal_source": "SAP Concur"},
        "data": {
            "count": 3,
            "period_name": "JAN-26",
            "journal_source": "SAP Concur",
            "records": [
                {"journal_name": "J1", "period_name": "JAN-26", "journal_source": "SAP Concur", "currency": "USD", "amount": 100},
                {"journal_name": "J2", "period_name": "JAN-26", "journal_source": "SAP Concur", "currency": "USD", "amount": 200},
                {"journal_name": "J3", "period_name": "JAN-26", "journal_source": "SAP Concur", "currency": "USD", "amount": 50},
            ],
        },
    }
    dashboard = render_question_metrics_dashboard(payload, top_n=5)
    assert dashboard["type"] == "question_metrics_dashboard"
    labels = [c["label"] for c in dashboard["summary_cards"]]
    assert "Returned Records" in labels
    assert any(chart["title"] == "Metric Totals" for chart in dashboard["charts"])
    assert any(table["title"] == "Returned Records Preview" for table in dashboard["tables"])
