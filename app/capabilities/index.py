from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict


class CapabilityIndex:
    def __init__(self, path: str) -> None:
        self.path = Path(path)
        self.payload = self._load()
        self._plans = {item.get("plan_id"): item for item in self.payload.get("plans", []) if item.get("plan_id")}

    def _load(self) -> Dict[str, Any]:
        if not self.path.exists():
            return {"version": 1, "plans": []}
        data = json.loads(self.path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {"version": 1, "plans": []}

    def get(self, plan_id: str) -> Dict[str, Any]:
        return dict(self._plans.get(plan_id, {}))
