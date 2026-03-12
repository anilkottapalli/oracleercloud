from app.memory.store import MemoryStore


def test_memory_store_round_trip(repo_tmp_path):
    db = repo_tmp_path / "memory.db"
    store = MemoryStore(str(db))
    store.record_success_pattern(
        question_pattern="open supplier invoices",
        module="AP",
        endpoint_path="/fscmRestApi/resources/latest/invoices",
        method="GET",
        params={"q": "Status=UNPAID"},
        outcome_summary="Returned unpaid invoices",
    )
    matches = store.search_recent_patterns("supplier")
    assert matches
    assert matches[0]["module"] == "AP"
