from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List

from app.catalog.models import CatalogSearchResult, EndpointCandidate
from app.config import load_config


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


def search_catalog(
    query: str,
    module_hint: str | None = None,
    limit: int = 8,
    seed_json_path: str | None = None,
) -> dict:
    """Function-tool wrapper for endpoint discovery used by the ReAct loop."""
    config = load_config()
    catalog = OracleCatalog(seed_json_path or config.paths.oracle_catalog_json)
    result = catalog.search(query=query, module_hint=module_hint, limit=limit)
    return result.model_dump()
