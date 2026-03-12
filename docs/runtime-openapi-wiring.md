# Runtime wiring to OpenAPI registries

This repo now wires the runtime to the generated Oracle OpenAPI registries.

New tool surfaces:
- `search_openapi_registry`
- `get_openapi_endpoint_details`
- `suggest_openapi_filters`

For GL journal-by-period/source questions, the fast path now uses the OpenAPI registry to return:
- endpoint path
- operation id
- tags
- supported query params
- query capabilities
- response schema refs

This reduces guessing and grounds planning in the uploaded Oracle spec.
