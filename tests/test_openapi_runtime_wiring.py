from pathlib import Path


def test_runtime_wiring_strings_present():
    src = (Path(__file__).resolve().parents[1] / "app" / "orchestration.py").read_text(encoding="utf-8")
    assert "search_openapi_registry" in src
    assert "get_openapi_endpoint_details" in src
    assert "suggest_openapi_filters" in src
    assert "build_mapped_oracle_query" in src
    assert "tenant_filter_mapping_required" in src


def test_openapi_registry_loader_exists():
    path = Path(__file__).resolve().parents[1] / "app" / "tools" / "openapi_registry.py"
    assert path.exists()
