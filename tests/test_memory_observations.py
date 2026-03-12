from app.memory.store import MemoryStore


def test_memory_store_records_question_observation(repo_tmp_path):
    store = MemoryStore(str(repo_tmp_path / 'memory.db'))
    store.record_question_observation(
        question='Show unpaid invoices',
        module_hint='AP',
        session_id='s1',
        user_id='u1',
        details={'seed_matches': []},
    )
    with store._connect() as conn:
        rows = conn.execute('SELECT question, module_hint, session_id, user_id FROM question_observations').fetchall()
    assert rows == [('Show unpaid invoices', 'AP', 's1', 'u1')]
