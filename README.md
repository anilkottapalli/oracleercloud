# Oracle ERP Cloud Agent Starter Repo

A production-oriented starter repository for an Oracle ERP Cloud question-answering agent that:

- uses the OpenAI Python SDK with the Responses API pattern
- targets an Azure OpenAI GPT-5.4 deployment
- routes questions across Oracle ERP Cloud modules including GL, AP, FA, CM, and PO
- iteratively uses tools to discover endpoints, call Oracle REST APIs, inspect local specs, and refine answers
- stores interaction memory and validated mappings so it improves routing and reuse over time

## What this repo gives you

- A multi-tool agent loop using function calling
- A discovery-first Oracle API strategy instead of brittle prompt-only guessing
- A normalized Oracle REST execution client
- A guarded shell tool for Codex-like iterative investigation over local docs/specs
- A memory layer for reusable learnings from past interactions
- A catalog builder for Oracle endpoint knowledge
- Tests and example schemas
- Architecture docs for production hardening

## Supported module intent families in v1 scaffolding

- GL: journals, balances, ledgers, account combinations
- AP: suppliers, invoices, payments
- FA: assets, depreciation, asset books
- CM: bank accounts, bank statements, cash transactions, reconciliations
- PO: purchase orders, suppliers, receipts linkage

The routing and catalog design are generic, so you can extend to more Oracle ERP modules without changing the orchestration pattern.

## Core design

The agent never guesses Oracle endpoints from model memory alone.

It follows this loop:

1. Interpret the business question.
2. Search a local Oracle API catalog for candidate endpoints.
3. Optionally inspect local docs/specs/examples with the shell tool.
4. Call one or more Oracle REST endpoints.
5. Evaluate the returned data.
6. If needed, refine filters or call related endpoints.
7. Save reusable validated knowledge into memory.
8. Return the answer with provenance.

## Learning from interactions

This repo supports **controlled learning**, not silent self-modification.

It can learn and reuse:

- successful question -> endpoint mappings
- common parameter patterns
- field aliases and business synonyms
- entity resolution hints
- module classification examples
- failed attempts and why they failed

It does **not** auto-edit core logic or overwrite canonical Oracle schemas on its own.
All persisted learning is stored as versioned memory artifacts that can be reviewed.



## Oracle authentication

The repo supports both Oracle auth modes:

- `ORACLE_AUTH_TYPE=basic`
- `ORACLE_AUTH_TYPE=bearer`

For Oracle Basic Authentication, set:

```bash
ORACLE_AUTH_TYPE=basic
ORACLE_ERP_BASE_URL=https://YOUR-TENANT.fa.us2.oraclecloud.com
ORACLE_ERP_USERNAME=your_username
ORACLE_ERP_PASSWORD=your_password
```

The runtime builds the correct `Authorization` header automatically.

## Render tools

The package includes render tools for cleaner UI output:

- summary card rendering
- records table rendering
- trace summary rendering
- question-level metrics dashboard rendering

Surfaces:
- HTTP: `/render/capabilities`, `/render/answer`
- MCP: `render_oracle_answer`, `render_records_table`, `render_trace`


## OpenAPI-driven registries

This repo now includes generated registries derived from an Oracle ERP Cloud OpenAPI specification:

- `data/oracle_catalog_seed.json`
- `data/contracts/oracle_openapi_endpoint_registry.json`
- `data/contracts/oracle_openapi_filter_registry.json`
- `data/contracts/oracle_openapi_schema_registry.json`
- `data/contracts/oracle_openapi_module_index.json`

These files give the agent real endpoint, filter, schema-reference, and module-index data so it can choose paths and parameters from the Oracle spec instead of guessing.

## Stack

- Python 3.11+
- `openai` Python SDK
- Azure OpenAI Responses API-compatible setup
- Oracle ERP Cloud REST APIs
- SQLite for local memory and catalog metadata
- Optional vector or search backends later



## Reorganized for ChatGPT

This package now separates the ChatGPT-facing surfaces:

- `app/` — working backend runtime, API, memory, question library, and core agent logic
- `mcp/` — thin MCP-facing entrypoint and tool surface
- `chatgpt_app/` — ChatGPT app packaging templates and tool contracts
- `instruction_bundle/` — reusable governance and response-behavior guidance
- `backend/` — navigation notes for the backend service role

Recommended product shape:

ChatGPT app -> MCP tools -> backend runtime -> Oracle ERP REST + lookups + memory

## Quick start

### 1. Create and activate a virtual environment

```bash
python -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment

Copy `.env.example` to `.env` and fill in values.

### 4. Seed the Oracle catalog

Place Oracle endpoint metadata, docs extracts, or curated JSON into `data/` and run:

```bash
python -m scripts.build_catalog
```

### 5. Start the CLI agent

```bash
python -m app.main
```

## Example question flow

User asks:

> Show unpaid supplier invoices for supplier ABC this month

Expected internal path:

- classify as AP
- search catalog for supplier and invoice resources
- resolve supplier identifier
- call payables invoice resource
- optionally call related payment or installment resource
- summarize totals and open items
- store the successful path for later reuse

## Repository layout

```text
oracle-erp-agent-repo/
  app/
    agent.py
    config.py
    main.py
    orchestration.py
    tools/
      oracle_catalog.py
      oracle_rest.py
      shell_tool.py
    memory/
      store.py
      learner.py
    catalog/
      models.py
  docs/
    architecture.md
    oracle-module-coverage.md
    learning-model.md
    rollout-plan.md
  scripts/
    build_catalog.py
  tests/
    test_router.py
    test_memory.py
    test_catalog.py
  requirements.txt
  .env.example
```

## Notes on Azure model setup

This project assumes you use an Azure OpenAI deployment name for GPT-5.4 and the Azure Responses API-compatible base URL style. Keep the Azure wiring isolated in `app/config.py` and `app/agent.py` so you can swap providers later.

## Notes on Oracle coverage

Oracle publishes a broad REST surface for Fusion Cloud Financials and related resources. This repo is designed around a catalog because endpoint selection across modules is too large to manage safely with prompts alone.

## Production guardrails

- read-only Oracle credentials for the first rollout
- allowlisted shell commands only
- explicit network allowlist for Oracle and Azure
- structured traces for every tool call
- human-review path for persistent learning promotion

## Next milestones

- add OpenAPI ingestion
- add semantic search over Oracle docs
- add business-unit-aware routing
- add approval workflows for write APIs
- add evaluation datasets per module

## Copilot Studio API

This repo includes a FastAPI service for direct use from Microsoft Copilot Studio without Azure API Management. Import `openapi/copilot-studio.swagger.json` as a custom connector, or use the native REST API action flow, then point it to your deployed HTTPS host. See `docs/copilot-studio.md`.


## Grounding artifacts for Copilot Studio

This repo now includes a stricter anti-hallucination package for Copilot deployments:

- richer Swagger spec at `openapi/oracle-grounded-copilot.swagger.json`
- intent, entity, defaults, clarification, unsupported, and provenance contracts under `data/contracts/`
- 100 common question seeds per module under `data/questions/`

Use these artifacts to constrain routing and answer generation before expanding Oracle coverage.


## MCP and Azure package

This repo now includes an MCP-ready wrapper at `app/mcp_server.py`, a seeded 500-question library, and Azure deployment files (`azure.yaml`, `infra/containerapp.yaml`) so you can expose the agent as a remote MCP server or as an HTTP API.


## Runtime wired to OpenAPI registries

The runtime now consults generated OpenAPI endpoint and filter registries during planning. It can search spec-backed endpoints, return endpoint details, and surface supported query capabilities directly from the Oracle OpenAPI metadata.
