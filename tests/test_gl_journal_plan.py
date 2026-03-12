from pathlib import Path


def test_gl_plan_strings_present():
    src = (Path(__file__).resolve().parents[1] / "app" / "orchestration.py").read_text(encoding="utf-8")
    assert "gl_journal_by_period_and_source_lookup" in src
    assert "GL_JOURNAL_BATCH_001" in src
    assert "/fscmRestApi/resources/latest/journalBatches" in src
    assert "Would you like me to proceed with defaults or validate the filters more thoroughly?" not in src


def test_gl_registry_sample_exists():
    path = Path(__file__).resolve().parents[1] / "data" / "contracts" / "gl_journal_registry.sample.json"
    assert path.exists()
