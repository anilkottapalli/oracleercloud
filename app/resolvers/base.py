from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict


class ResolverRegistry:
    def __init__(self, path: str) -> None:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        self.payload = payload if isinstance(payload, dict) else {"version": 1, "modules": {}}

    def module_config(self, module: str) -> Dict[str, Any]:
        return dict((self.payload.get("modules") or {}).get(module, {}))


class BaseModuleResolver:
    def __init__(self, module: str, config: Dict[str, Any]) -> None:
        self.module = module
        self.config = config

    def resolve(self, entities: Dict[str, Any]) -> Dict[str, Any]:
        resolved = dict(entities)
        applied = []
        for field_name, aliases in (self.config.get("aliases") or {}).items():
            value = resolved.get(field_name)
            if value in (None, ""):
                continue
            normalized_key = self._normalize_key(str(value))
            mapped_value = aliases.get(normalized_key)
            if mapped_value and mapped_value != value:
                resolved[field_name] = mapped_value
                applied.append({"field": field_name, "from": value, "to": mapped_value, "strategy": "alias"})
        return {"resolved_entities": resolved, "applied": applied, "warnings": [], "metadata": {}}

    @staticmethod
    def _normalize_key(value: str) -> str:
        return re.sub(r"\s+", " ", value.strip().lower())
