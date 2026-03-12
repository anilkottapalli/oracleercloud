from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List


class OracleQueryMapper:
    def __init__(self, mapping_json_path: str, aliases_json_path: str):
        self.mapping_json_path = mapping_json_path
        self.aliases_json_path = aliases_json_path
        self._mapping_data = self._load_json_dict(mapping_json_path)
        self._aliases_data = self._load_json_dict(aliases_json_path)
        self._endpoint_mappings: List[Dict[str, Any]] = self._mapping_data.get('endpoints', [])
        self._alias_modules: Dict[str, Dict[str, List[str]]] = self._aliases_data.get('modules', {})
        self._defaults: Dict[str, Any] = self._aliases_data.get('defaults', {}).get('common', {})

    @staticmethod
    def _load_json_dict(path_str: str) -> Dict[str, Any]:
        path = Path(path_str)
        if not path.exists():
            return {}
        data = json.loads(path.read_text(encoding='utf-8'))
        return data if isinstance(data, dict) else {}

    @staticmethod
    def _normalize_path(path: str) -> str:
        normalized = (path or '').strip()
        prefixes = (
            '/fscmRestApi/resources/latest',
            'fscmRestApi/resources/latest',
        )
        for prefix in prefixes:
            if normalized.startswith(prefix):
                normalized = normalized[len(prefix):]
                break
        if normalized and not normalized.startswith('/'):
            normalized = f'/{normalized}'
        return normalized or '/'

    @staticmethod
    def _format_literal(value: Any) -> str:
        if isinstance(value, bool):
            return 'true' if value else 'false'
        if isinstance(value, (int, float)):
            return str(value)
        return f"'{str(value).replace("'", "''")}'"

    @classmethod
    def _format_q_expression(cls, field: str, operator: str, value: Any) -> str:
        if operator.lower() == 'in' and isinstance(value, list):
            items = ','.join(cls._format_literal(item) for item in value)
            return f"{field} in ({items})"
        if operator.lower() == 'like':
            return f"{field} like {cls._format_literal(value)}"
        return f"{field}{operator}{cls._format_literal(value)}"

    def _find_endpoint_mapping(self, module_hint: str | None, path: str, method: str) -> Dict[str, Any] | None:
        normalized_path = self._normalize_path(path)
        normalized_module = (module_hint or '').strip().upper()
        method = method.upper()
        for item in self._endpoint_mappings:
            if str(item.get('method', 'GET')).upper() != method:
                continue
            if self._normalize_path(str(item.get('path', ''))) != normalized_path:
                continue
            item_module = str(item.get('module', '')).upper()
            if normalized_module and item_module and item_module != normalized_module:
                continue
            return dict(item)
        return None

    def _alias_candidates(self, module: str, entity_key: str) -> List[str]:
        module_aliases = self._alias_modules.get(module.upper(), {})
        return list(module_aliases.get(entity_key, []))

    @staticmethod
    def _choose_first(candidates: List[str], allowed: List[str]) -> str:
        allowed_set = set(allowed)
        for candidate in candidates:
            if candidate in allowed_set:
                return candidate
        return ''

    def _build_registry_query(
        self,
        *,
        module_hint: str | None,
        resolved_entities: Dict[str, Any],
        endpoint_profile: Dict[str, Any],
    ) -> Dict[str, Any]:
        module = str(module_hint or endpoint_profile.get('module') or '').upper()
        queryable_fields = endpoint_profile.get('queryable_fields', []) or []
        supported_params = endpoint_profile.get('supported_query_params', []) or []
        finders = endpoint_profile.get('finders', []) or []

        params: Dict[str, Any] = {}
        applied_entities: Dict[str, Dict[str, Any]] = {}
        warnings: List[str] = []
        q_expressions: List[str] = []
        finder_attempts: List[Dict[str, Any]] = []

        for param_name, value in self._defaults.items():
            if not supported_params or param_name in supported_params:
                params[param_name] = value

        for finder in finders:
            finder_params = dict(params)
            finder_applied: Dict[str, Dict[str, Any]] = {}
            for entity_key, value in resolved_entities.items():
                aliases = self._alias_candidates(module, entity_key)
                variable_name = self._choose_first(aliases, finder.get('variables', []))
                if not variable_name:
                    continue
                finder_params.setdefault('finder', f"{finder['name']};")
                suffix = finder_params['finder'].split(';', 1)[1] if ';' in finder_params['finder'] else ''
                parts = [part for part in suffix.split(',') if part]
                parts.append(f'{variable_name}={value}')
                finder_params['finder'] = f"{finder['name']};" + ','.join(parts)
                finder_applied[entity_key] = {
                    'target': 'finder',
                    'field': variable_name,
                    'value': value,
                }
            if finder_applied:
                finder_attempts.append({
                    'name': f"finder:{finder['name']}",
                    'params': finder_params,
                    'applied_entities': finder_applied,
                })

        for entity_key, value in resolved_entities.items():
            aliases = self._alias_candidates(module, entity_key)
            param_name = self._choose_first(aliases, supported_params)
            if param_name and param_name not in {'q', 'finder'}:
                params[param_name] = value
                applied_entities[entity_key] = {
                    'target': 'param',
                    'field': param_name,
                    'value': value,
                }
                continue

            field_name = self._choose_first(aliases, queryable_fields)
            if field_name:
                q_expressions.append(self._format_q_expression(field_name, '=', value))
                applied_entities[entity_key] = {
                    'target': 'q',
                    'field': field_name,
                    'value': value,
                }
                continue

            warnings.append(f'missing_target_field:{entity_key}')

        if q_expressions and (not supported_params or 'q' in supported_params):
            q_params = dict(params)
            q_params['q'] = ';'.join(q_expressions)
        else:
            q_params = dict(params)

        attempts: List[Dict[str, Any]] = []
        attempts.extend(finder_attempts)
        if q_expressions:
            attempts.append({
                'name': 'q_primary',
                'params': q_params,
                'applied_entities': applied_entities,
            })

        base_params = dict(params)
        if base_params and not attempts:
            attempts.append({
                'name': 'param_primary',
                'params': base_params,
                'applied_entities': applied_entities,
            })

        selected = attempts[0] if attempts else {'name': 'unmapped', 'params': params, 'applied_entities': applied_entities}
        status = 'ready' if selected.get('params') else 'needs_clarification'
        return {
            'status': status,
            'path': endpoint_profile.get('path', self._normalize_path('')),
            'method': endpoint_profile.get('method', 'GET'),
            'params': selected.get('params', {}),
            'applied_entities': selected.get('applied_entities', {}),
            'warnings': warnings,
            'attempts': [
                {
                    'name': attempt.get('name'),
                    'params': attempt.get('params', {}),
                    'applied_entities': attempt.get('applied_entities', {}),
                }
                for attempt in attempts
            ],
            'planner': 'registry_aliases',
        }

    def build_query(
        self,
        *,
        module_hint: str | None,
        path: str,
        method: str,
        resolved_entities: Dict[str, Any],
        endpoint_profile: Dict[str, Any],
    ) -> Dict[str, Any]:
        normalized_path = self._normalize_path(path)
        registry_result = self._build_registry_query(
            module_hint=module_hint,
            resolved_entities=resolved_entities,
            endpoint_profile=endpoint_profile,
        )
        endpoint_mapping = self._find_endpoint_mapping(module_hint, path, method)
        if endpoint_mapping:
            registry_result['mapping_name'] = endpoint_mapping.get('name')
        else:
            registry_result['mapping_name'] = None
        registry_result.setdefault('missing_required_entities', [])
        registry_result['path'] = normalized_path
        registry_result['method'] = method.upper()
        return registry_result
