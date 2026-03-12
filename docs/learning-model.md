# Learning model

## What learning means here

The system improves by remembering validated interaction patterns.
It does not self-rewrite application code or silently alter Oracle contracts.

## Memory classes

- endpoint_success_pattern
- field_alias
- entity_resolution_hint
- failure_pattern
- module_classifier_example

## Promotion policy

1. Candidate memory is stored after successful runs.
2. Repeated successful reuse increases confidence.
3. Promoted memory can be included in default retrieval.
4. Human review is recommended before broad rollout across tenants.

## Why this matters

This gives you practical improvement from usage while avoiding uncontrolled drift.
