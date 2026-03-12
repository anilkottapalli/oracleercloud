# ChatGPT app + MCP architecture

This package is organized so ChatGPT integration can evolve in layers:

1. backend runtime in `app/`
2. thin MCP tool layer in `mcp/`
3. ChatGPT app packaging templates in `chatgpt_app/`
4. instruction bundle in `instruction_bundle/`

## Why this split

- MCP handles live tool calls and secure Oracle access
- the app layer presents a stable user-facing surface
- the instruction bundle captures clarification, routing, and answer rules without mixing them into deployment logic

## Azure deployment

Deploy the backend/MCP service to Azure Container Apps or Azure App Service.
Keep Oracle credentials and Azure OpenAI settings in app secrets, not in app metadata files.

## Next tenant-specific work

- fill real Oracle endpoint registry
- add lookup dictionaries and aliases
- promote successful question families into approved multi-hop plans
