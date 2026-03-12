# Azure deployment with Oracle Basic Authentication

This repo supports both bearer and basic Oracle authentication.
For your tenant, use `ORACLE_AUTH_TYPE=basic`.

## Required environment variables

- `AZURE_OPENAI_API_KEY`
- `AZURE_OPENAI_ENDPOINT`
- `AZURE_OPENAI_API_VERSION`
- `AZURE_OPENAI_DEPLOYMENT_GPT54`
- `ORACLE_ERP_BASE_URL`
- `ORACLE_AUTH_TYPE=basic`
- `ORACLE_ERP_USERNAME`
- `ORACLE_ERP_PASSWORD`
- `CONNECTOR_API_KEY`
- `QUESTION_LIBRARY_JSON`
- `MCP_SERVER_NAME`

## Local run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.copilot_api:app --host 0.0.0.0 --port 8000
```

## Azure Container Apps deployment

1. Log in:

```bash
az login
azd auth login
```

2. Deploy from the repo root:

```bash
azd up
```

3. Set or verify secrets in Azure for:
- Azure OpenAI settings
- Oracle Basic Auth credentials
- connector API key

4. Test:
- `/health`
- `/oracle/query`
- MCP tools if using the MCP surface

## Security notes

- Keep Oracle credentials only in Azure app secrets or Key Vault references.
- Do not place Oracle usernames or passwords in ChatGPT app metadata or connector definitions.
- Use a read-only Oracle integration account where possible.
