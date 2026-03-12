# Oracle OpenAPI-driven registry build

This repo now includes generated registries built from the uploaded Oracle ERP Cloud OpenAPI specification.

Source:
- `data/openapi.json`
- title: REST API for Oracle Fusion Cloud Financials
- version: 2025.08.20

Generated outputs:
- `data/oracle_catalog_seed.json`
- `data/contracts/oracle_openapi_endpoint_registry.json`
- `data/contracts/oracle_openapi_filter_registry.json`
- `data/contracts/oracle_openapi_schema_registry.json`
- `data/contracts/oracle_openapi_module_index.json`
- `data/contracts/oracle_openapi_summary.json`

Rebuild command:
```bash
python scripts/build_openapi_registries.py
```

Notes:
- Module assignment is heuristic and optimized for GL, AP, CM, FA, and PO style questions.
- The endpoint registry preserves the real OpenAPI query/path parameters, schema refs, tags, and operation ids so the agent can reason from actual spec metadata instead of invented filters.
- Tenant-specific query field validation is still needed for some resources even when the generic REST path is known.
