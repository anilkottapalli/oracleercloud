# MCP-ready Azure deployment

This package exposes the Oracle ERP agent in two ways:

- HTTP API via `app/copilot_api.py`
- MCP server wrapper via `app/mcp_server.py`

## MCP tools included

- `query_oracle_erp`
- `search_common_questions`
- `get_question_library_summary`
- `get_supported_modules`
- `get_supported_intents`

## Local MCP run

```bash
python -m scripts.run_mcp_server
```

## HTTP run

```bash
uvicorn app.copilot_api:app --host 0.0.0.0 --port 8000
```

## Azure target

Primary target: Azure Container Apps.

Files included:
- `azure.yaml`
- `infra/containerapp.yaml`
- `Dockerfile`

## Required environment variables

- `AZURE_OPENAI_API_KEY`
- `AZURE_OPENAI_ENDPOINT`
- `AZURE_OPENAI_DEPLOYMENT_GPT54`
- `ORACLE_ERP_BASE_URL`
- `ORACLE_AUTH_TYPE`
- `ORACLE_ERP_USERNAME`
- `ORACLE_ERP_PASSWORD`
- `ORACLE_ERP_BEARER_TOKEN` (optional when using bearer auth)
- `CONNECTOR_API_KEY`
- `QUESTION_LIBRARY_JSON`
- `MCP_SERVER_NAME`

## Notes

The MCP wrapper is intentionally narrow. It does not expose raw shell or unrestricted Oracle REST calls as MCP tools.
