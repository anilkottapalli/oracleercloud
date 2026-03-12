# Question metrics dashboard

This renderer summarizes the actual answer payload for a single user question.

## It can show

- returned record count
- top-level filters and resolved entities
- metric totals, averages, min/max
- categorical breakdowns from returned records
- a returned-record preview table

## Surfaces

- HTTP: `POST /render/question-dashboard`
- MCP: `render_question_dashboard`
