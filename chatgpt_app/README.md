# ChatGPT app layer

This folder is the ChatGPT-facing packaging layer that sits above the MCP server.

## What this layer is for

- describe the app to ChatGPT
- keep the tool list small and stable
- document how the app should present clarification, provenance, and supported-scope messages
- separate product-facing concerns from backend Oracle logic

## Files

- `openai-app.template.json` — starter metadata/template for packaging the app around the MCP tools
- `tool_contracts.md` — human-readable tool contracts for app review and connector work

## Recommended shape

ChatGPT App
-> MCP tools
-> backend runtime
-> Oracle ERP REST + lookup caches
