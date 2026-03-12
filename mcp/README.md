# MCP layer

This folder is the thin, safe tool surface intended for ChatGPT.

## Exposed tools

- `query_oracle_erp`
- `search_common_questions`
- `get_question_library_summary`
- `get_supported_modules`
- `get_supported_intents`

## Design notes

The MCP layer must stay thin. It should not expose:
- raw Oracle REST execution
- unrestricted shell access
- write-capable tools without approval gates

The implementation currently reuses `app/mcp_server.py`.
