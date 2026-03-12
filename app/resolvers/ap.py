from __future__ import annotations

import re
from typing import Dict

from app.resolvers.base import BaseModuleResolver


class APResolver(BaseModuleResolver):
    def resolve(self, entities: Dict[str, object]) -> Dict[str, object]:
        base = super().resolve(entities)
        resolved = dict(base["resolved_entities"])
        applied = list(base["applied"])
        invoice_id = resolved.get("invoice_id")
        if invoice_id not in (None, ""):
            normalized = re.sub(r"\D", "", str(invoice_id))
            if normalized and normalized != str(invoice_id):
                applied.append({"field": "invoice_id", "from": invoice_id, "to": normalized, "strategy": "numeric_normalization"})
                resolved["invoice_id"] = normalized
        return {"resolved_entities": resolved, "applied": applied, "warnings": [], "metadata": {}}
