from app.tools.oracle_catalog import OracleCatalog


def test_catalog_search_finds_ap_invoice(repo_tmp_path):
    seed = repo_tmp_path / "seed.json"
    seed.write_text(
        '[{"module":"AP","method":"GET","path":"/invoices","business_object":"Invoices","description":"Payables invoices","likely_filters":["Supplier"],"child_resources":[]}]',
        encoding="utf-8",
    )
    catalog = OracleCatalog(str(seed))
    result = catalog.search("supplier invoice")
    assert result.candidates
    assert result.candidates[0].path == "/invoices"
