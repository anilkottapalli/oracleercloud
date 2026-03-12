# Copilot Studio API

This repo now includes a direct HTTPS API for Microsoft Copilot Studio. You do not need Azure API Management.

## What Copilot Studio needs

Copilot Studio can call a public REST API by importing an OpenAPI or Swagger file into a custom connector, and Microsoft also supports adding REST API actions directly from an uploaded API specification. This repo includes a Swagger 2.0 file because custom connectors have long required Swagger/OpenAPI 2.0, while Microsoft has also introduced direct REST API action creation and newer OpenAPI v3 support in recent releases. Keep the included Swagger file as the safest baseline for connector import.

## Endpoints

- `GET /health`
- `POST /oracle/query`
- `GET /swagger/copilot-studio.json`

## Authentication

This API supports a simple shared secret in the `x-api-key` header.

Set `CONNECTOR_API_KEY` in the deployment environment. If you leave it empty, the API runs without connector authentication.

## Example request

```json
{
  "question": "Show unpaid AP invoices for supplier ABC this month",
  "module_hint": "AP",
  "session_id": "teams-123",
  "user_context": {
    "business_unit": "US Operations",
    "ledger": "Vision Operations"
  }
}
```

## Run locally

```bash
uvicorn app.copilot_api:app --host 0.0.0.0 --port 8000 --reload
```

## Deploy without APIM

You can deploy this API directly to Azure App Service or Azure Container Apps and use the public HTTPS URL in Copilot Studio.

### Option A: Azure Container Apps

- Build a container image
- Deploy it to Azure Container Apps
- Expose ingress over HTTPS
- Set environment variables for Azure OpenAI, Oracle ERP, and `CONNECTOR_API_KEY`
- Replace `REPLACE_WITH_YOUR_HOST` in `openapi/copilot-studio.swagger.json` with your public host name

### Option B: Azure App Service

- Deploy the app with startup command:
  `uvicorn app.copilot_api:app --host 0.0.0.0 --port 8000`
- Configure the same environment variables
- Update the Swagger host value

## Add to Copilot Studio

### Custom connector path

1. In Copilot Studio, go to **Tools**.
2. Choose **Add a tool** > **New tool** > **Custom connector**.
3. Import `openapi/copilot-studio.swagger.json`.
4. Configure the API key auth using the `x-api-key` header if enabled.
5. Add the connector action to the agent.

### Native REST API action path

1. In Copilot Studio, choose **Add action**.
2. Select the **REST API** option.
3. Upload the same API specification.
4. Point it at your deployed HTTPS host.

## Notes

- Keep the API read-only until you add approval flows for write actions.
- For better latency in Copilot Studio, keep `/oracle/query` focused on common read scenarios and move long-running exploration to a background worker later.
