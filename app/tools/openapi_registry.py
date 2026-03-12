from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional


class OpenAPIRegistry:
    def __init__(
        self,
        endpoint_registry_path: str,
        filter_registry_path: str,
        module_index_path: str,
        schema_registry_path: str | None = None,
    ) -> None:
        self.endpoint_registry_path = endpoint_registry_path
        self.filter_registry_path = filter_registry_path
        self.module_index_path = module_index_path
        self.schema_registry_path = schema_registry_path or ''
        self.endpoints: List[Dict[str, Any]] = self._load_json_list(endpoint_registry_path)
        self.filters: List[Dict[str, Any]] = self._load_json_list(filter_registry_path)
        self.module_index: Dict[str, Any] = self._load_json_dict(module_index_path)
        self.schema_registry: List[Dict[str, Any]] = self._load_json_list(schema_registry_path) if schema_registry_path else []
        self.schema_index: Dict[str, Dict[str, Any]] = {
            str(item.get('name')): item for item in self.schema_registry if item.get('name')
        }

    @staticmethod
    def _load_json_list(path_str: str | None) -> List[Dict[str, Any]]:
        if not path_str:
            return []
        path = Path(path_str)
        if not path.exists():
            return []
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []

    @staticmethod
    def _load_json_dict(path_str: str) -> Dict[str, Any]:
        path = Path(path_str)
        if not path.exists():
            return {}
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}

    @staticmethod
    def _tokenize(text: str) -> List[str]:
        return re.findall(r"[a-z0-9_\-/]+", text.lower())

    @staticmethod
    def _normalize_registry_path(path: str) -> str:
        normalized = (path or "").strip()
        prefixes = (
            "/fscmRestApi/resources/latest",
            "fscmRestApi/resources/latest",
        )
        for prefix in prefixes:
            if normalized.startswith(prefix):
                normalized = normalized[len(prefix):]
                break
        if normalized and not normalized.startswith("/"):
            normalized = f"/{normalized}"
        return normalized or "/"

    @staticmethod
    def _extract_queryable_fields(filter_item: Dict[str, Any]) -> List[str]:
        q_param = next((p for p in filter_item.get('query_params', []) if p.get('name') == 'q'), {})
        description = q_param.get('description', '')
        fields = re.findall(r'<li>([^;<]+);', description)
        seen: List[str] = []
        for field in fields:
            if field not in seen:
                seen.append(field)
        return seen

    @staticmethod
    def _extract_finder_definitions(filter_item: Dict[str, Any]) -> List[Dict[str, Any]]:
        finder_param = next((p for p in filter_item.get('query_params', []) if p.get('name') == 'finder'), {})
        description = finder_param.get('description', '')
        if not description:
            return []
        names = re.findall(r'<li>([^:<>]+): Finds', description)
        variables = re.findall(r'Finder Variables: <ul>(.*)', description)
        variable_block = variables[0] if variables else description
        finder_variables = re.findall(r'<li>([^;<]+);', variable_block)
        definitions: List[Dict[str, Any]] = []
        for finder_name in names:
            definitions.append({
                'name': finder_name.strip(),
                'variables': finder_variables,
            })
        return definitions

    def _response_fields(self, endpoint: Dict[str, Any]) -> List[str]:
        fields: List[str] = []
        for ref in endpoint.get('response_schema_refs', []):
            name = str(ref).split('/')[-1]
            schema_names = [name]
            if name and not name.endswith('-item-response'):
                schema_names.append(f'{name}-item-response')
            for schema_name in schema_names:
                schema = self.schema_index.get(schema_name)
                if not schema:
                    continue
                for field in schema.get('properties', []) or []:
                    if field not in fields:
                        fields.append(field)
        return fields

    def search(self, query: str, module_hint: Optional[str] = None, limit: int = 8) -> Dict[str, Any]:
        q_tokens = set(self._tokenize(query))
        results: List[Dict[str, Any]] = []
        for ep in self.endpoints:
            module = ep.get("module", "")
            if module_hint and module.lower() != module_hint.lower():
                continue
            haystack = " ".join(
                [
                    module,
                    ep.get("path", ""),
                    ep.get("method", ""),
                    ep.get("operation_id", ""),
                    ep.get("business_object", ""),
                    ep.get("description", ""),
                    " ".join(ep.get("tags", [])),
                    " ".join(ep.get("likely_filters", [])),
                ]
            ).lower()
            overlap = sum(1 for tok in q_tokens if tok in haystack)
            if overlap == 0 and query.lower() not in haystack:
                continue
            item = dict(ep)
            item["score"] = overlap
            results.append(item)
        results.sort(key=lambda x: (-int(x.get("score", 0)), x.get("path", ""), x.get("method", "")))
        return {
            "query": query,
            "module_hint": module_hint,
            "total_matches": len(results),
            "matches": results[:limit],
        }

    def endpoint_details(self, path: str, method: str = "GET") -> Dict[str, Any]:
        method = method.upper()
        normalized_path = self._normalize_registry_path(path)
        for ep in self.endpoints:
            if self._normalize_registry_path(ep.get("path", "")) == normalized_path and ep.get("method") == method:
                return dict(ep)
        return {}

    def suggest_filters(
        self,
        module_hint: Optional[str] = None,
        path: Optional[str] = None,
        method: str = "GET",
        entity_keys: Optional[List[str]] = None,
        limit: int = 10,
    ) -> Dict[str, Any]:
        method = method.upper()
        entity_keys = entity_keys or []
        candidates = self.filters
        if module_hint:
            candidates = [f for f in candidates if f.get("module", "").lower() == module_hint.lower()]
        if path:
            normalized_path = self._normalize_registry_path(path)
            candidates = [
                f for f in candidates
                if self._normalize_registry_path(f.get("path", "")) == normalized_path and f.get("method") == method
            ]
        if not candidates:
            return {"matches": []}

        scored: List[Dict[str, Any]] = []
        for item in candidates:
            query_params = [qp.get("name") for qp in item.get("query_params", []) if qp.get("name")]
            score = sum(1 for k in entity_keys if k in query_params)
            score += 1 if item.get("supports_q") else 0
            score += 1 if item.get("supports_fields") else 0
            x = dict(item)
            x['queryable_fields'] = self._extract_queryable_fields(item)
            x['finders'] = self._extract_finder_definitions(item)
            x['finder_names'] = [finder['name'] for finder in x['finders']]
            x["score"] = score
            scored.append(x)
        scored.sort(key=lambda x: (-int(x.get("score", 0)), x.get("path", "")))
        return {"matches": scored[:limit]}

    def endpoint_profile(self, path: str, method: str = 'GET', module_hint: str | None = None) -> Dict[str, Any]:
        endpoint = self.endpoint_details(path=path, method=method)
        filters = self.suggest_filters(
            module_hint=module_hint or endpoint.get('module'),
            path=path,
            method=method,
            entity_keys=[],
            limit=1,
        ).get('matches', [])
        top_filter = filters[0] if filters else {}
        return {
            'module': endpoint.get('module') or module_hint,
            'path': endpoint.get('path') or self._normalize_registry_path(path),
            'method': method.upper(),
            'operation_id': endpoint.get('operation_id'),
            'resource': endpoint.get('resource'),
            'tags': endpoint.get('tags', []),
            'supported_query_params': [qp.get('name') for qp in top_filter.get('query_params', [])],
            'query_params': top_filter.get('query_params', []),
            'queryable_fields': top_filter.get('queryable_fields', []),
            'finders': top_filter.get('finders', []),
            'query_capabilities': {
                'supports_q': top_filter.get('supports_q'),
                'supports_fields': top_filter.get('supports_fields'),
                'supports_expand': top_filter.get('supports_expand'),
                'supports_onlyData': top_filter.get('supports_onlyData'),
                'supports_finder': top_filter.get('supports_finder'),
            },
            'response_schema_refs': endpoint.get('response_schema_refs', []),
            'response_fields': self._response_fields(endpoint),
        }
