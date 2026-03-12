from __future__ import annotations

import re
from typing import Dict

from app.resolvers.base import BaseModuleResolver


class POResolver(BaseModuleResolver):
    def resolve(self, entities: Dict[str, object]) -> Dict[str, object]:
        base = super().resolve(entities)
        resolved = dict(base["resolved_entities"])
        applied = list(base["applied"])
        receipt_id = resolved.get("standard_receipt_id")
        if receipt_id not in (None, ""):
            normalized = re.sub(r"\D", "", str(receipt_id))
            if normalized and normalized != str(receipt_id):
                applied.append({"field": "standard_receipt_id", "from": receipt_id, "to": normalized, "strategy": "numeric_normalization"})
                resolved["standard_receipt_id"] = normalized
        return {"resolved_entities": resolved, "applied": applied, "warnings": [], "metadata": {}}
