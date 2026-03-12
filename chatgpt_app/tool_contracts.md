# Tool contracts

## query_oracle_erp
Input:
- `question` (required)
- `module_hint` (optional)
- `context` (optional object)

Output:
- grounded answer
- status
- module
- matched question hints when available
- trace/provenance block when supported by the backend

## search_common_questions
Input:
- `query`
- `module_hint` (optional)
- `limit` (optional)

Output:
- matching seeded questions with module and intent metadata

## get_question_library_summary
Output:
- total question count
- counts by module
- manifest/version details when available

## get_supported_modules
Output:
- module list

## get_supported_intents
Input:
- `module_hint` (optional)

Output:
- distinct supported intents inferred from the seeded question library


## render_oracle_answer
Input:
- Oracle answer payload
- include_table
- include_trace

Output:
- summary card
- optional records table
- optional trace summary

## render_records_table
Input:
- records
- title
- limit

Output:
- simple table structure

## render_trace
Input:
- Oracle answer payload

Output:
- trace summary for plan and endpoint calls


## render_question_dashboard
Input:
- payload
- metric_fields (optional)
- dimension_fields (optional)
- top_n

Output:
- useful metrics dashboard for the specific returned answer payload
- includes counts, metric totals, breakdowns, and preview tables
