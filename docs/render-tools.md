# Render tools

This package includes render tools so Oracle answers can be displayed as business-friendly views.

## Renderers

- `summary_card`
- `table`
- `trace_summary`
- `response_bundle`

## HTTP API

- `GET /render/capabilities`
- `POST /render/answer`

## MCP tools

- `render_oracle_answer`
- `render_records_table`
- `render_trace`


## Question metrics dashboard renderer

Surface:
- HTTP: `POST /render/question-dashboard`
- MCP: `render_question_dashboard`

Purpose:
- summarize useful metrics from the data returned for one user question
