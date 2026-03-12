# GL journal by period/source plan

This package now includes a specific intent and starter plan for questions like:

- Get journals created for period JAN-26 for source SAP Concur
- Show journal batches for ledger HOOPP Ledger and accounting period DEC-25

## Intent
- `gl_journal_by_period_and_source_lookup`

## Plan
- `GL_JOURNAL_BATCH_001`

## Current behavior
The runtime returns a structured partial response with:
- `module`
- `intent_id`
- `plan_id`
- `resolved_entities`
- `filters_applied`
- `endpoint_calls`
- `warnings`

It no longer asks the user conversational questions like “Would you like me to proceed...”.

## Next tenant-specific step
Fill the actual Oracle query field names in:
- `data/contracts/gl_journal_registry.sample.json`
