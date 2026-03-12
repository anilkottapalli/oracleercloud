# Architecture

## Goal

Answer natural-language questions across Oracle ERP Cloud modules such as GL, AP, FA, CM, and PO by selecting the right Oracle REST APIs, calling them iteratively, and synthesizing accurate business answers.

## Architecture layers

### 1. Interaction layer
- CLI or web API receives the question.
- Adds tenant context, user scope, and optional business-unit hints.

### 2. Planning and routing layer
- Uses GPT-5.4 through Azure OpenAI.
- Chooses among discovery, memory, shell inspection, and Oracle execution tools.
- Continues until enough evidence exists for a final answer.

### 3. Discovery layer
- Local Oracle catalog maps business concepts to endpoints.
- Supports exact endpoint matches, module hints, and likely filters.
- Can later be upgraded to OpenAPI ingestion and semantic retrieval.

### 4. Execution layer
- Oracle REST client handles authenticated requests.
- Returns normalized payloads and preserves request provenance.

### 5. Learning layer
- Stores successful mappings and failed attempts.
- Reuses known-good paths for similar questions.
- Keeps learned patterns separate from canonical code and schemas.

## Recommended rollout

1. Read-only questions only.
2. Two modules in production first.
3. Expand with eval sets per module.
4. Add write APIs only with approval gates.
