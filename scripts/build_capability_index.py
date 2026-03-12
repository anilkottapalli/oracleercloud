from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.tools.openapi_registry import OpenAPIRegistry


def main() -> None:
    root = ROOT
    plans_path = root / 'data' / 'contracts' / 'execution_plans.json'
    output_path = root / 'data' / 'contracts' / 'capability_index.json'
    plans_payload = json.loads(plans_path.read_text(encoding='utf-8'))
    registry = OpenAPIRegistry(
        str(root / 'data' / 'contracts' / 'oracle_openapi_endpoint_registry.json'),
        str(root / 'data' / 'contracts' / 'oracle_openapi_filter_registry.json'),
        str(root / 'data' / 'contracts' / 'oracle_openapi_module_index.json'),
        str(root / 'data' / 'contracts' / 'oracle_openapi_schema_registry.json'),
    )

    plans = []
    for plan in plans_payload.get('plans', []):
        profile = registry.endpoint_profile(plan['path'], plan.get('method', 'GET'), plan.get('module'))
        plans.append({
            'plan_id': plan['plan_id'],
            'intent_id': plan.get('intent_id'),
            'module': plan.get('module'),
            'execution_mode': plan.get('execution_mode'),
            **profile,
        })

    output = {'version': 1, 'plans': plans}
    output_path.write_text(json.dumps(output, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
