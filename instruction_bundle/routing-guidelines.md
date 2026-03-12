# Routing guidelines

Use the seeded question library first as a routing hint.
Prefer deterministic plan selection over open-ended endpoint generation.

Order of work:
1. detect module and likely intent family
2. resolve entities and defaults
3. choose approved plan or bridge
4. execute bounded calls
5. validate completeness
6. answer or clarify
