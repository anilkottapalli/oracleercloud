# Backend service

This folder documents the backend service role in the ChatGPT-facing architecture.

The live Python implementation remains under `app/` so the existing API, tests, and entrypoints continue to work.
Use this folder as the navigation point for the reorganized architecture:

- `app/` — core backend runtime, API, planner, memory, and MCP implementation
- `mcp/` — thin MCP-facing wrapper and tool surface
- `chatgpt_app/` — ChatGPT app-facing metadata and integration notes
- `instruction_bundle/` — reusable governance, clarification, and answer-formatting guidance

## Runtime entrypoints

- HTTP API: `app/copilot_api.py`
- MCP server: `app/mcp_server.py`
- CLI: `app/main.py`
