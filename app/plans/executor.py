from __future__ import annotations

from typing import Any, Dict, List


class PlanExecutor:
    def __init__(self, *, oracle_client: Any, query_mapper: Any, capability_index: Any) -> None:
        self.oracle = oracle_client
        self.query_mapper = query_mapper
        self.capability_index = capability_index

    @staticmethod
    def _extract_records(payload: Dict[str, Any]) -> List[Dict[str, Any]]:
        items = payload.get("items")
        if isinstance(items, list):
            return [item for item in items if isinstance(item, dict)]
        return []

    @staticmethod
    def _structured_partial_response(
        *,
        answer: str,
        module: str,
        intent_id: str | None = None,
        plan_id: str | None = None,
        resolved_entities: Dict[str, Any] | None = None,
        filters_applied: Dict[str, Any] | None = None,
        endpoint_calls: List[Dict[str, Any]] | None = None,
        warnings: List[str] | None = None,
        confidence: float = 0.5,
        status: str = "success",
        data: Dict[str, Any] | None = None,
    ) -> Dict[str, Any]:
        return {
            "status": status,
            "answer": answer.strip(),
            "module": module,
            "intent_id": intent_id,
            "plan_id": plan_id,
            "confidence": confidence,
            "resolved_entities": resolved_entities or {},
            "defaults_applied": {},
            "filters_applied": filters_applied or {},
            "endpoint_calls": endpoint_calls or [],
            "warnings": warnings or [],
            "disambiguation_options": [],
            "data": data or {},
        }

    def _execute_oracle_attempts(self, *, attempts: List[Dict[str, Any]]) -> tuple[Dict[str, Any] | None, List[Dict[str, Any]]]:
        history: List[Dict[str, Any]] = []
        successful: Dict[str, Any] | None = None
        for attempt in attempts:
            params = attempt.get("params") or {}
            if not params:
                continue
            result = self.oracle.call(
                method=attempt.get("method", "GET"),
                path=attempt.get("path", ""),
                params=params,
            )
            record = {
                "name": attempt.get("name"),
                "path": attempt.get("path"),
                "params": params,
                "status_code": result.get("status_code"),
                "error": result.get("error"),
            }
            history.append(record)
            if result.get("status_code") == 200:
                successful = {"attempt": attempt, "result": result}
                break
            if attempt.get("stop_on_timeout") and result.get("status_code") == 504:
                break
        return successful, history

    def execute(self, *, detected: Dict[str, Any], plan: Dict[str, Any], capability: Dict[str, Any]) -> Dict[str, Any]:
        mode = str(plan.get("execution_mode") or "").strip()
        if mode == "diagnostic_first":
            return self._execute_diagnostic_first(detected=detected, plan=plan, capability=capability)
        if mode == "primary_key_lookup":
            return self._execute_primary_key_lookup(detected=detected, plan=plan, capability=capability)
        return self._structured_partial_response(
            answer="I recognized the intent, but there is no deterministic executor configured for this plan yet.",
            module=str(detected.get("module") or plan.get("module") or "UNKNOWN"),
            intent_id=detected.get("intent_id"),
            plan_id=plan.get("plan_id"),
            resolved_entities=detected.get("resolved_entities") or {},
            warnings=["unsupported_execution_mode"],
            confidence=0.4,
            status="error",
            data={"plan": plan, "capability": capability},
        )

    def _execute_diagnostic_first(self, *, detected: Dict[str, Any], plan: Dict[str, Any], capability: Dict[str, Any]) -> Dict[str, Any]:
        resolved = detected.get("resolved_entities") or {}
        resolution = detected.get("resolution_metadata") or {}
        mapping = self.query_mapper.build_query(
            module_hint=detected.get("module") or plan.get("module"),
            path=plan.get("path") or capability.get("path"),
            method=plan.get("method", "GET"),
            resolved_entities=resolved,
            endpoint_profile=capability,
        )
        mapping.setdefault("candidate_endpoint", capability.get("path") or plan.get("path"))
        mapping.setdefault("operation_id", capability.get("operation_id"))
        mapping.setdefault("supported_query_params", capability.get("supported_query_params", []))
        mapping.setdefault("query_capabilities", capability.get("query_capabilities", {}))
        mapping.setdefault("queryable_fields", capability.get("queryable_fields", []))
        mapping.setdefault("finders", capability.get("finders", []))
        mapping.setdefault("tags", capability.get("tags", []))
        mapping.setdefault("response_schema_refs", capability.get("response_schema_refs", []))
        mapping.setdefault("response_fields", capability.get("response_fields", []))

        endpoint_calls = [{
            "step": 1,
            "resource": capability.get("resource") or plan.get("path", "").strip('/'),
            "path": mapping.get("candidate_endpoint", plan.get("path")),
            "purpose": "execute deterministic diagnostic-first Oracle lookup using registry-backed metadata",
            "status_code": None,
        }]

        requested_ledger = resolved.get("ledger_name")
        unsupported_fields = {warning.split(":", 1)[1] for warning in mapping.get("warnings", []) if isinstance(warning, str) and warning.startswith("missing_target_field:")}
        if requested_ledger and "ledger_name" in unsupported_fields:
            return self._structured_partial_response(
                answer="I resolved the ledger context, but the selected GL journal batch endpoint does not expose a validated ledger filter, so I stopped before sending a likely-incorrect Oracle query.",
                module=str(detected.get("module") or plan.get("module") or "UNKNOWN"),
                intent_id=detected.get("intent_id"),
                plan_id=plan.get("plan_id"),
                resolved_entities=resolved,
                filters_applied={},
                endpoint_calls=endpoint_calls,
                warnings=list(mapping.get("warnings", [])) + ["ledger_filter_not_supported_for_endpoint"],
                confidence=0.78,
                status="needs_clarification",
                data={**mapping, "entity_resolution": resolution, "plan_stage": "ledger_resolution"},
            )

        if mapping.get("status") != "ready":
            return self._structured_partial_response(
                answer="I identified the endpoint and plan, but I still need complete validated filter inputs before I can call Oracle safely.",
                module=str(detected.get("module") or plan.get("module") or "UNKNOWN"),
                intent_id=detected.get("intent_id"),
                plan_id=plan.get("plan_id"),
                resolved_entities=resolved,
                filters_applied=mapping.get("applied_entities", {}),
                endpoint_calls=endpoint_calls,
                warnings=mapping.get("warnings", []),
                confidence=float(detected.get("confidence") or 0.72),
                status="needs_clarification",
                data={**mapping, "entity_resolution": resolution},
            )

        attempts = [
            {
                "name": attempt.get("name", "mapped_primary"),
                "path": mapping.get("candidate_endpoint", plan.get("path")),
                "method": plan.get("method", "GET"),
                "params": dict(attempt.get("params") or {}),
                "stop_on_timeout": attempt.get("name", "").startswith("finder:"),
            }
            for attempt in (mapping.get("attempts") or [])
            if attempt.get("params")
        ]
        if not attempts:
            attempts = [{
                "name": "mapped_primary",
                "path": mapping.get("candidate_endpoint", plan.get("path")),
                "method": plan.get("method", "GET"),
                "params": dict(mapping.get("params") or {}),
            }]

        successful_attempt, attempt_history = self._execute_oracle_attempts(attempts=attempts)
        if attempt_history:
            endpoint_calls[0]["status_code"] = attempt_history[-1].get("status_code")

        if successful_attempt is not None:
            endpoint_calls[0]["status_code"] = successful_attempt["result"].get("status_code")
            records = self._extract_records(successful_attempt["result"].get("payload", {}))
            return self._structured_partial_response(
                answer=f"I queried Oracle ERP and found {len(records)} matching records.",
                module=str(detected.get("module") or plan.get("module") or "UNKNOWN"),
                intent_id=detected.get("intent_id"),
                plan_id=plan.get("plan_id"),
                resolved_entities=resolved,
                filters_applied=successful_attempt["attempt"].get("params", {}),
                endpoint_calls=endpoint_calls,
                warnings=mapping.get("warnings", []),
                confidence=0.9,
                status="success",
                data={
                    **mapping,
                    "oracle_result": successful_attempt["result"],
                    "record_count": len(records),
                    "records": records[:25],
                    "attempt_history": attempt_history,
                    "selected_attempt": successful_attempt["attempt"].get("name"),
                    "entity_resolution": resolution,
                },
            )

        last_result = attempt_history[-1] if attempt_history else {}
        return self._structured_partial_response(
            answer="I built the deterministic Oracle query, but the Oracle ERP request did not succeed.",
            module=str(detected.get("module") or plan.get("module") or "UNKNOWN"),
            intent_id=detected.get("intent_id"),
            plan_id=plan.get("plan_id"),
            resolved_entities=resolved,
            filters_applied=dict(mapping.get("params") or {}),
            endpoint_calls=endpoint_calls,
            warnings=list(mapping.get("warnings", [])) + ["oracle_request_failed"],
            confidence=0.55,
            status="error",
            data={**mapping, "oracle_result": last_result, "attempt_history": attempt_history, "entity_resolution": resolution},
        )

    def _execute_primary_key_lookup(self, *, detected: Dict[str, Any], plan: Dict[str, Any], capability: Dict[str, Any]) -> Dict[str, Any]:
        resolved = detected.get("resolved_entities") or {}
        resolution = detected.get("resolution_metadata") or {}
        missing = detected.get("missing_required_entities") or []
        if missing:
            return self._structured_partial_response(
                answer="I recognized the lookup intent, but I still need the primary key value before I can call Oracle.",
                module=str(detected.get("module") or plan.get("module") or "UNKNOWN"),
                intent_id=detected.get("intent_id"),
                plan_id=plan.get("plan_id"),
                resolved_entities=resolved,
                warnings=[f"missing_required_entity:{name}" for name in missing],
                confidence=0.7,
                status="needs_clarification",
                data={**capability, "entity_resolution": resolution},
            )

        primary_finder = next((finder for finder in capability.get("finders", []) if finder.get("name") == "PrimaryKey"), None)
        finder_var = ((primary_finder or {}).get("variables") or [None])[0]
        entity_name = missing[0] if missing else next(iter(resolved.keys()), None)
        entity_value = resolved.get(entity_name) if entity_name else None
        if not finder_var or entity_value in (None, ""):
            return self._structured_partial_response(
                answer="I found the endpoint, but the capability profile is missing the primary key finder variable for deterministic execution.",
                module=str(detected.get("module") or plan.get("module") or "UNKNOWN"),
                intent_id=detected.get("intent_id"),
                plan_id=plan.get("plan_id"),
                resolved_entities=resolved,
                warnings=["missing_primary_key_finder"],
                confidence=0.45,
                status="error",
                data={**capability, "entity_resolution": resolution},
            )

        params = {"onlyData": True, "limit": 1, "finder": f"PrimaryKey;{finder_var}={entity_value}"}
        attempt = {"name": "finder:PrimaryKey", "path": capability.get("path") or plan.get("path"), "method": plan.get("method", "GET"), "params": params}
        result = self.oracle.call(method=attempt["method"], path=attempt["path"], params=params)
        endpoint_calls = [{
            "step": 1,
            "resource": capability.get("resource") or plan.get("path", "").strip('/'),
            "path": capability.get("path") or plan.get("path"),
            "purpose": "execute deterministic primary-key Oracle lookup",
            "status_code": result.get("status_code"),
        }]
        history = [{"name": attempt["name"], "path": attempt["path"], "params": params, "status_code": result.get("status_code"), "error": result.get("error")}]
        base_data = {**capability, "oracle_result": result, "attempt_history": history, "selected_attempt": attempt["name"], "entity_resolution": resolution}
        if result.get("status_code") == 200:
            records = self._extract_records(result.get("payload", {}))
            return self._structured_partial_response(
                answer=f"I queried Oracle ERP and found {len(records)} matching records.",
                module=str(detected.get("module") or plan.get("module") or "UNKNOWN"),
                intent_id=detected.get("intent_id"),
                plan_id=plan.get("plan_id"),
                resolved_entities=resolved,
                filters_applied=params,
                endpoint_calls=endpoint_calls,
                confidence=0.92,
                status="success",
                data={**base_data, "record_count": len(records), "records": records[:25]},
            )
        return self._structured_partial_response(
            answer="I built the deterministic Oracle primary-key query, but the Oracle ERP request did not succeed.",
            module=str(detected.get("module") or plan.get("module") or "UNKNOWN"),
            intent_id=detected.get("intent_id"),
            plan_id=plan.get("plan_id"),
            resolved_entities=resolved,
            filters_applied=params,
            endpoint_calls=endpoint_calls,
            warnings=["oracle_request_failed"],
            confidence=0.55,
            status="error",
            data=base_data,
        )
