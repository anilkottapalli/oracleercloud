# Anti-hallucination package

This repo now includes the minimum grounding artifacts needed to keep an Oracle ERP Copilot API from inventing endpoints, fields, defaults, or answers.

## Included artifacts

- `openapi/oracle-grounded-copilot.swagger.json`: external contract for Copilot Studio
- `data/contracts/intent_catalog.schema.json`: schema for intent records
- `data/contracts/endpoint_registry.sample.json`: sample allowed plan registry
- `data/contracts/entity_schema.json`: strict entity resolution rules
- `data/contracts/default_hierarchy.json`: exact precedence for defaults
- `data/contracts/clarification_rules.json`: when to return `needs_clarification`
- `data/contracts/unsupported_questions.json`: out-of-scope families
- `data/contracts/answer_templates.json`: answer-type contracts
- `data/contracts/negative_examples.json`: must-not-route examples
- `data/contracts/provenance_contract.json`: trace requirements
- `data/questions/*.json`: 100 common question seeds per module

## How to use these artifacts

1. Classify the question into a known `intent_id`.
2. Validate required entities against `entity_schema.json`.
3. Apply defaults only through `default_hierarchy.json`.
4. Resolve a plan only from the endpoint registry.
5. If ambiguity remains, return `needs_clarification` with options.
6. Always include provenance fields in the response.

## Design rule

The runtime must never invent Oracle endpoints, silently infer disallowed defaults, or hide missing context.
