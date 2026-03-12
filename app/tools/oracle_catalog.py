from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List

from app.catalog.models import CatalogSearchResult, EndpointCandidate


class OracleCatalog:
    def __init__(self, seed_json_path: str):
        self.seed_json_path = seed_json_path
        self._data = self._load_seed()

    def _load_seed(self) -> List[Dict]:
        path = Path(self.seed_json_path)
        if not path.exists():
            return []
        return json.loads(path.read_text(encoding="utf-8"))

    def search(self, query: str, module_hint: str | None = None, limit: int = 8) -> CatalogSearchResult:
        q = query.lower()
        candidates: List[EndpointCandidate] = []

        for item in self._data:
            haystack = " ".join(
                [
                    item.get("module", ""),
                    item.get("business_object", ""),
                    item.get("description", ""),
                    " ".join(item.get("likely_filters", [])),
                    item.get("path", ""),
                    item.get("method", ""),
                    item.get("operation_id", ""),
                    " ".join(item.get("tags", [])),
                ]
            ).lower()
            if module_hint and item.get("module", "").lower() != module_hint.lower():
                if q not in haystack:
                    continue
            if any(token in haystack for token in q.split()):
                candidates.append(EndpointCandidate(**item))

        if module_hint:
            candidates.sort(key=lambda c: (c.module.lower() != module_hint.lower(), c.path))
        else:
            candidates.sort(key=lambda c: (c.module, c.path))

        return CatalogSearchResult(query=query, candidates=candidates[:limit])
