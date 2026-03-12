from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict


class ExecutionPlanRegistry:
    def __init__(self, path: str) -> None:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        self.payload = payload if isinstance(payload, dict) else {"version": 1, "plans": []}
        self._plans = {item.get("plan_id"): item for item in self.payload.get("plans", []) if item.get("plan_id")}

    def get(self, plan_id: str) -> Dict[str, Any]:
        return dict(self._plans.get(plan_id, {}))
