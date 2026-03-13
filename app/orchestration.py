from __future__ import annotations

import json
import re
from typing import Any, Dict, List

from openai import OpenAI

from app.capabilities.index import CapabilityIndex
from app.config import AppConfig
from app.intent.classifier import DeterministicIntentClassifier
from app.plans.executor import PlanExecutor
from app.resolvers.registry import EntityResolverService
from app.plans.registry import ExecutionPlanRegistry
from app.memory.learner import InteractionLearner
from app.memory.store import MemoryStore
from app.tools.openapi_registry import OpenAPIRegistry
from app.tools.oracle_catalog import OracleCatalog
from app.tools.oracle_rest import OracleRestClient
from app.tools.query_mapper import OracleQueryMapper
from app.tools.question_library import QuestionLibrary
from app.tools.shell_tool import GuardedShellTool


SYSTEM_PROMPT = """
You are an Oracle ERP Cloud analyst agent.

You handle questions across GL, AP, FA, CM, and PO.

Operating rules:
1. Do not invent Oracle endpoints, fields, or parameters.
2. Prefer searching the seeded question library and OpenAPI registries before free-form investigation.
3. Prefer spec-backed filters and schema metadata over prompt-only reasoning.
4. When an endpoint requires tenant-specific filters, use the mapping tool before calling Oracle REST.
5. You may iteratively use tools multiple times.
6. Use the shell tool only to inspect local documentation, schemas, traces, and examples.
7. After a successful path, summarize what was learned and save reusable patterns.
8. If evidence is incomplete, say so plainly.
9. Return the final answer with endpoints called and key assumptions.
""".strip()


class OracleAgentRuntime:
    def __init__(self, config: AppConfig):
        self.config = config
        self.client = OpenAI(
            api_key=config.azure.api_key,
            base_url=f"{config.azure.endpoint.rstrip('/')}/openai/v1/",
        )
        self.catalog = OracleCatalog(config.paths.oracle_catalog_json)
        self.openapi = OpenAPIRegistry(
            endpoint_registry_path=config.paths.openapi_endpoint_registry_json,
            filter_registry_path=config.paths.openapi_filter_registry_json,
            module_index_path=config.paths.openapi_module_index_json,
            schema_registry_path=config.paths.openapi_schema_registry_json,
        )
        self.question_library = QuestionLibrary(config.paths.question_library_json)
        self.oracle = OracleRestClient(config.oracle)
        self.query_mapper = OracleQueryMapper(
            config.paths.tenant_filter_mappings_json,
            config.paths.business_field_aliases_json,
        )
        self.intent_classifier = DeterministicIntentClassifier(config.paths.intent_registry_json)
        self.plan_registry = ExecutionPlanRegistry(config.paths.execution_plans_json)
        self.capability_index = CapabilityIndex(config.paths.capability_index_json)
        self.entity_resolvers = EntityResolverService(config.paths.entity_resolver_registry_json)
        self.plan_executor = PlanExecutor(
            oracle_client=self.oracle,
            query_mapper=self.query_mapper,
            capability_index=self.capability_index,
        )
        self.shell = GuardedShellTool()
        self.memory_store = MemoryStore(config.paths.agent_memory_db)
        self.learner = InteractionLearner(self.memory_store)

    def _resolve_learning_module(self, payload: Dict[str, Any], path: str, method: str) -> str:
        module_hint = str(payload.get("module_hint") or "").strip().upper()
        if module_hint:
            return module_hint

        endpoint = self.openapi.endpoint_details(path=path, method=method)
        module = str(endpoint.get("module") or "").strip().upper()
        return module or "UNKNOWN"

    def tools(self) -> List[Dict[str, Any]]:
        return [
            {
                "type": "function",
                "name": "search_question_library",
                "description": "Search the seeded 500-question library for routing hints and common phrasing.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"},
                        "module_hint": {"type": ["string", "null"]},
                        "limit": {"type": "integer", "minimum": 1, "maximum": 10},
                    },
                    "required": ["query"],
                    "additionalProperties": False,
                },
            },
            {
                "type": "function",
                "name": "search_oracle_catalog",
                "description": "Search the local Oracle ERP endpoint catalog.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"},
                        "module_hint": {"type": ["string", "null"]},
                        "limit": {"type": "integer", "minimum": 1, "maximum": 20},
                    },
                    "required": ["query"],
                    "additionalProperties": False,
                },
            },
            {
                "type": "function",
                "name": "search_openapi_registry",
                "description": "Search the generated OpenAPI endpoint registry for spec-backed endpoint details.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"},
                        "module_hint": {"type": ["string", "null"]},
                        "limit": {"type": "integer", "minimum": 1, "maximum": 20},
                    },
                    "required": ["query"],
                    "additionalProperties": False,
                },
            },
            {
                "type": "function",
                "name": "get_openapi_endpoint_details",
                "description": "Get detailed OpenAPI metadata for a specific endpoint path and method.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "path": {"type": "string"},
                        "method": {"type": "string"},
                    },
                    "required": ["path"],
                    "additionalProperties": False,
                },
            },
            {
                "type": "function",
                "name": "suggest_openapi_filters",
                "description": "Suggest spec-backed query capabilities and filter patterns for an endpoint.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "module_hint": {"type": ["string", "null"]},
                        "path": {"type": ["string", "null"]},
                        "method": {"type": ["string", "null"]},
                        "entity_keys": {"type": ["array", "null"], "items": {"type": "string"}},
                        "limit": {"type": "integer", "minimum": 1, "maximum": 20},
                    },
                    "additionalProperties": False,
                },
            },
            {
                "type": "function",
                "name": "build_mapped_oracle_query",
                "description": "Build tenant-specific Oracle query params from configured business-entity mappings.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "module_hint": {"type": ["string", "null"]},
                        "path": {"type": "string"},
                        "method": {"type": "string"},
                        "resolved_entities": {"type": ["object", "null"]},
                    },
                    "required": ["path"],
                    "additionalProperties": False,
                },
            },
            {
                "type": "function",
                "name": "run_oracle_rest",
                "description": "Execute an Oracle ERP Cloud REST request.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "method": {"type": "string"},
                        "path": {"type": "string"},
                        "params": {"type": ["object", "null"]},
                        "body": {"type": ["object", "null"]},
                    },
                    "required": ["method", "path"],
                    "additionalProperties": False,
                },
            },
            {
                "type": "function",
                "name": "run_guarded_shell",
                "description": "Inspect local Oracle docs, schemas, and examples using an allowlisted shell.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "command": {"type": "string"},
                    },
                    "required": ["command"],
                    "additionalProperties": False,
                },
            },
            {
                "type": "function",
                "name": "search_interaction_memory",
                "description": "Search previous successful endpoint usage patterns.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "text": {"type": "string"},
                        "limit": {"type": "integer", "minimum": 1, "maximum": 10},
                    },
                    "required": ["text"],
                    "additionalProperties": False,
                },
            },
        ]

    def _invoke_tool(self, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        if name == "search_question_library":
            return self.question_library.search(
                query=arguments["query"],
                module_hint=arguments.get("module_hint"),
                limit=arguments.get("limit", 5),
            )

        if name == "search_oracle_catalog":
            result = self.catalog.search(
                query=arguments["query"],
                module_hint=arguments.get("module_hint"),
                limit=arguments.get("limit", 8),
            )
            return result.model_dump()

        if name == "search_openapi_registry":
            return self.openapi.search(
                query=arguments["query"],
                module_hint=arguments.get("module_hint"),
                limit=arguments.get("limit", 8),
            )

        if name == "get_openapi_endpoint_details":
            return self.openapi.endpoint_details(
                path=arguments["path"],
                method=arguments.get("method", "GET"),
            )

        if name == "suggest_openapi_filters":
            return self.openapi.suggest_filters(
                module_hint=arguments.get("module_hint"),
                path=arguments.get("path"),
                method=arguments.get("method", "GET"),
                entity_keys=arguments.get("entity_keys") or [],
                limit=arguments.get("limit", 10),
            )

        if name == "build_mapped_oracle_query":
            return self._build_mapped_query(
                module_hint=arguments.get("module_hint"),
                path=arguments["path"],
                method=arguments.get("method", "GET"),
                resolved_entities=arguments.get("resolved_entities") or {},
            )

        if name == "run_oracle_rest":
            return self.oracle.call(
                method=arguments["method"],
                path=arguments["path"],
                params=arguments.get("params"),
                body=arguments.get("body"),
            )

        if name == "run_guarded_shell":
            return self.shell.run(arguments["command"])

        if name == "search_interaction_memory":
            return {
                "matches": self.memory_store.search_recent_patterns(
                    arguments["text"], arguments.get("limit", 5)
                )
            }

        return {"error": f"Unknown tool: {name}"}

    def _parse_envelope(self, question: str) -> Dict[str, Any]:
        try:
            payload = json.loads(question)
            if isinstance(payload, dict):
                return payload
        except Exception:
            pass
        return {"question": question}

    def _run_deterministic_plan(self, payload: Dict[str, Any]) -> Dict[str, Any] | None:
        detected = self.intent_classifier.classify(payload)
        if not detected:
            return None

        plan = self.plan_registry.get(str(detected.get("plan_id") or ""))
        if not plan:
            return self._structured_partial_response(
                answer="I recognized the intent, but there is no registered deterministic plan for it yet.",
                module=str(detected.get("module") or payload.get("module_hint") or "UNKNOWN").upper(),
                intent_id=detected.get("intent_id"),
                plan_id=detected.get("plan_id"),
                resolved_entities=detected.get("resolved_entities") or {},
                warnings=["missing_execution_plan"],
                confidence=float(detected.get("confidence") or 0.4),
                status="error",
            )

        capability = self.capability_index.get(plan.get("plan_id"))
        self.plan_executor.oracle = self.oracle
        resolution = self.entity_resolvers.resolve(str(detected.get("module") or plan.get("module") or ""), detected.get("resolved_entities") or {})
        detected = {**detected, "resolved_entities": resolution.get("resolved_entities") or {}, "resolution_metadata": resolution}
        if not capability:
            return self._structured_partial_response(
                answer="I found the deterministic plan, but its capability profile has not been built yet.",
                module=str(detected.get("module") or plan.get("module") or "UNKNOWN").upper(),
                intent_id=detected.get("intent_id"),
                plan_id=plan.get("plan_id"),
                resolved_entities=detected.get("resolved_entities") or {},
                warnings=["missing_capability_profile"],
                confidence=float(detected.get("confidence") or 0.4),
                status="error",
                data={"plan": plan},
            )

        return self.plan_executor.execute(detected=detected, plan=plan, capability=capability)

    def _build_mapped_query(
        self,
        *,
        module_hint: str | None,
        path: str,
        method: str,
        resolved_entities: Dict[str, Any],
    ) -> Dict[str, Any]:
        endpoint_profile = self.openapi.endpoint_profile(
            path=path,
            method=method,
            module_hint=module_hint,
        )
        mapping_result = self.query_mapper.build_query(
            module_hint=module_hint or endpoint_profile.get("module"),
            path=path,
            method=method,
            resolved_entities=resolved_entities,
            endpoint_profile=endpoint_profile,
        )
        mapping_result.setdefault("candidate_endpoint", endpoint_profile.get("path") or path)
        mapping_result.setdefault("operation_id", endpoint_profile.get("operation_id"))
        mapping_result.setdefault("supported_query_params", endpoint_profile.get("supported_query_params", []))
        mapping_result.setdefault("query_capabilities", endpoint_profile.get("query_capabilities", {}))
        mapping_result.setdefault("queryable_fields", endpoint_profile.get("queryable_fields", []))
        mapping_result.setdefault("finders", endpoint_profile.get("finders", []))
        mapping_result.setdefault("tags", endpoint_profile.get("tags", []))
        mapping_result.setdefault("response_schema_refs", endpoint_profile.get("response_schema_refs", []))
        mapping_result.setdefault("response_fields", endpoint_profile.get("response_fields", []))
        return mapping_result

    @staticmethod
    def _extract_records(payload: Dict[str, Any]) -> List[Dict[str, Any]]:
        items = payload.get("items")
        if isinstance(items, list):
            return [item for item in items if isinstance(item, dict)]
        return []

    def _execute_oracle_attempts(
        self,
        *,
        attempts: List[Dict[str, Any]],
    ) -> tuple[Dict[str, Any] | None, List[Dict[str, Any]]]:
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
                successful = {
                    "attempt": attempt,
                    "result": result,
                }
                break
            if attempt.get("stop_on_timeout") and result.get("status_code") == 504:
                break
        return successful, history

    def _structured_partial_response(
        self,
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

    def _detect_gl_journal_period_source_intent(self, payload: Dict[str, Any]) -> Dict[str, Any] | None:
        q_raw = str(payload.get("question", ""))
        q = q_raw.lower()
        module_hint = str(payload.get("module_hint", "")).upper()
        if module_hint and module_hint != "GL":
            return None
        if not any(w in q for w in ["journal", "journals", "journal batch", "journal batches"]):
            return None

        period_match = re.search(r"\b((?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)-\d{2})\b", q, re.IGNORECASE)
        period_name = period_match.group(1).upper() if period_match else None

        source_name = None
        m = re.search(r"(?:source|journal source)\s+([A-Za-z0-9 _\-/]+)", q_raw, re.IGNORECASE)
        if m:
            source_name = m.group(1).strip().rstrip(".")
        if not source_name and "sap concur" in q:
            source_name = "SAP Concur"

        user_context = payload.get("user_context", {}) or {}
        default_values = payload.get("default_values", {}) or {}
        ledger_name = user_context.get("ledger") or default_values.get("ledger")

        return {
            "module": "GL",
            "intent_id": "gl_journal_by_period_and_source_lookup",
            "plan_id": "GL_JOURNAL_BATCH_001",
            "resolved_entities": {
                **({"period_name": period_name} if period_name else {}),
                **({"journal_source": source_name} if source_name else {}),
                **({"ledger_name": ledger_name} if ledger_name else {}),
            },
        }

    def _gl_fast_path(self, payload: Dict[str, Any], detected: Dict[str, Any]) -> Dict[str, Any]:
        resolved = detected.get("resolved_entities", {}) or {}
        mapping = self._build_mapped_query(
            module_hint="GL",
            path="/fscmRestApi/resources/latest/journalBatches",
            method="GET",
            resolved_entities=resolved,
        )

        endpoint_calls = [{
            "step": 1,
            "resource": "journalBatches",
            "path": mapping.get("candidate_endpoint", "/journalBatches"),
            "purpose": "find GL journal batches by period/source/ledger using OpenAPI-backed metadata and tenant mappings",
            "status_code": None,
        }]

        if not resolved.get("period_name") and not resolved.get("journal_source"):
            return self._structured_partial_response(
                answer="I identified this as a GL journal lookup, but I need at least an accounting period or journal source to build a safe Oracle query.",
                module="GL",
                intent_id=detected.get("intent_id"),
                plan_id=detected.get("plan_id"),
                resolved_entities=resolved,
                filters_applied=resolved,
                endpoint_calls=endpoint_calls,
                warnings=["incomplete_filter_context"],
                confidence=0.72,
                status="needs_clarification",
                data=mapping,
            )

        if mapping.get("status") != "ready":
            return self._structured_partial_response(
                answer="I identified the GL journal batch endpoint using the OpenAPI registry, but I still need a tenant filter mapping for one or more of the requested business fields before I can call Oracle ERP safely.",
                module="GL",
                intent_id=detected.get("intent_id"),
                plan_id=detected.get("plan_id"),
                resolved_entities=resolved,
                filters_applied=mapping.get("applied_entities", {}),
                endpoint_calls=endpoint_calls,
                warnings=mapping.get("warnings", []) or ["tenant_filter_mapping_required"],
                confidence=0.8,
                status="needs_clarification",
                data=mapping,
            )

        attempts = [
            {
                "name": attempt.get("name", "mapped_primary"),
                "path": mapping.get("candidate_endpoint", "/journalBatches"),
                "method": "GET",
                "params": dict(attempt.get("params") or {}),
                "stop_on_timeout": attempt.get("name", "").startswith("finder:"),
            }
            for attempt in (mapping.get("attempts") or [])
            if attempt.get("params")
        ]
        if not attempts:
            attempts = [{
                "name": "mapped_primary",
                "path": mapping.get("candidate_endpoint", "/journalBatches"),
                "method": "GET",
                "params": dict(mapping.get("params") or {}),
            }]

        primary_params = dict(mapping.get("params") or {})
        if primary_params.get("finder") and primary_params.get("q"):
            finder_only = {k: v for k, v in primary_params.items() if k != "q"}
            attempts.append({
                "name": "finder_only_fallback",
                "path": mapping.get("candidate_endpoint", "/journalBatches"),
                "method": "GET",
                "params": finder_only,
                "stop_on_timeout": True,
            })

        safe_q_parts: List[str] = []
        if resolved.get("period_name"):
            safe_q_parts.append(
                f"AccountedPeriodType='{str(resolved['period_name']).replace(chr(39), chr(39) * 2)}'"
            )
        if safe_q_parts:
            safe_q_params = {
                "onlyData": True,
                "limit": 200,
                "q": ';'.join(safe_q_parts),
            }
            if safe_q_params != primary_params:
                attempts.append({
                    "name": "safe_q_fallback",
                    "path": mapping.get("candidate_endpoint", "/journalBatches"),
                    "method": "GET",
                    "params": safe_q_params,
                    "stop_on_timeout": False,
                })

        successful_attempt, attempt_history = self._execute_oracle_attempts(attempts=attempts)
        if attempt_history:
            endpoint_calls[0]["status_code"] = attempt_history[-1].get("status_code")
        if successful_attempt is not None:
            endpoint_calls[0]["status_code"] = successful_attempt["result"].get("status_code")
            records = self._extract_records(successful_attempt["result"].get("payload", {}))
            answer = f"I queried Oracle ERP journal batches using the configured tenant filter mapping and found {len(records)} matching records."
            return self._structured_partial_response(
                answer=answer,
                module="GL",
                intent_id=detected.get("intent_id"),
                plan_id=detected.get("plan_id"),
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
                },
            )

        last_result = attempt_history[-1] if attempt_history else {}
        return self._structured_partial_response(
            answer="I built the tenant-specific Oracle query, but the Oracle ERP request did not succeed.",
            module="GL",
            intent_id=detected.get("intent_id"),
            plan_id=detected.get("plan_id"),
            resolved_entities=resolved,
            filters_applied=primary_params,
            endpoint_calls=endpoint_calls,
            warnings=mapping.get("warnings", []) + ["oracle_request_failed"],
            confidence=0.55,
            status="error",
            data={
                **mapping,
                "oracle_result": last_result,
                "attempt_history": attempt_history,
            },
        )

    def ask(self, question: str) -> str | Dict[str, Any]:
        payload = self._parse_envelope(question)
        deterministic = self._run_deterministic_plan(payload)
        if deterministic is not None:
            return deterministic

        conversation: List[Dict[str, Any]] = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": question},
        ]

        for _ in range(8):
            response = self.client.responses.create(
                model=self.config.azure.deployment_gpt54,
                input=conversation,
                tools=self.tools(),
            )

            items = getattr(response, "output", []) or []
            tool_calls = [item for item in items if getattr(item, "type", None) == "function_call"]

            if not tool_calls:
                text = getattr(response, "output_text", "")
                if text:
                    return text
                return self._structured_partial_response(
                    answer="No final text was produced.",
                    module=str(payload.get("module_hint") or "UNKNOWN").upper(),
                    confidence=0.3,
                    status="error",
                    warnings=["no_final_text"],
                )

            for call in tool_calls:
                args = json.loads(call.arguments)
                result = self._invoke_tool(call.name, args)
                conversation.append(
                    {
                        "type": "function_call",
                        "call_id": call.call_id,
                        "name": call.name,
                        "arguments": call.arguments,
                    }
                )
                conversation.append(
                    {
                        "type": "function_call_output",
                        "call_id": call.call_id,
                        "output": json.dumps(result),
                    }
                )

                if call.name == "run_oracle_rest" and result.get("status_code") == 200:
                    module = self._resolve_learning_module(payload, args["path"], args["method"])
                    self.learner.capture_success(
                        question=question,
                        module=module,
                        endpoint_path=args["path"],
                        method=args["method"],
                        params=args.get("params") or {},
                        outcome_summary=f"Successful Oracle REST call during agent run for module {module}.",
                    )

        return self._structured_partial_response(
            answer="Stopped after reaching the tool iteration limit.",
            module=str(payload.get("module_hint") or "UNKNOWN").upper(),
            confidence=0.3,
            status="error",
            warnings=["tool_iteration_limit"],
        )
