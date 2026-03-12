from __future__ import annotations

import re
from typing import Any, Dict

from app.resolvers.base import BaseModuleResolver


class GLResolver(BaseModuleResolver):
    def resolve(self, entities: Dict[str, Any]) -> Dict[str, Any]:
        base = super().resolve(entities)
        resolved = dict(base["resolved_entities"])
        applied = list(base["applied"])
        period_name = resolved.get("period_name")
        if period_name not in (None, ""):
            normalized_period = self._normalize_period(str(period_name))
            if normalized_period != period_name:
                applied.append({"field": "period_name", "from": period_name, "to": normalized_period, "strategy": "period_normalization"})
                resolved["period_name"] = normalized_period
        metadata = {}
        ledger_name = resolved.get("ledger_name")
        if ledger_name:
            metadata["ledger"] = (self.config.get("ledger_metadata") or {}).get(ledger_name, {"ledger_name": ledger_name})
        return {"resolved_entities": resolved, "applied": applied, "warnings": [], "metadata": metadata}

    @staticmethod
    def _normalize_period(value: str) -> str:
        cleaned = value.strip().upper().replace('/', '-').replace(' ', '-')
        match = re.match(r"^(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)-?(\d{2})$", cleaned)
        if match:
            return f"{match.group(1)}-{match.group(2)}"
        return cleaned
