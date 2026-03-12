from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List


class DeterministicIntentClassifier:
    def __init__(self, registry_path: str) -> None:
        payload = json.loads(Path(registry_path).read_text(encoding="utf-8"))
        self.intents: List[Dict[str, Any]] = payload.get("intents", []) if isinstance(payload, dict) else []
        self._by_extractor = {item.get("extractor"): item for item in self.intents if item.get("extractor")}

    def classify(self, payload: Dict[str, Any]) -> Dict[str, Any] | None:
        for extractor_name in ["gl_journal", "invoice_id", "standard_receipt_id"]:
            extractor = getattr(self, f"_extract_{extractor_name}")
            detected = extractor(payload)
            if detected is None:
                continue
            intent = self._by_extractor.get(extractor_name)
            if not intent:
                continue
            result = dict(detected)
            result.setdefault("module", intent.get("module"))
            result.setdefault("intent_id", intent.get("intent_id"))
            result.setdefault("plan_id", intent.get("plan_id"))
            required = intent.get("required_entities", []) or []
            resolved = result.get("resolved_entities", {}) or {}
            result["missing_required_entities"] = [name for name in required if not resolved.get(name)]
            return result
        return None

    @staticmethod
    def _payload_entities(payload: Dict[str, Any]) -> Dict[str, Any]:
        entities = payload.get("resolved_entities")
        return entities if isinstance(entities, dict) else {}

    def _extract_gl_journal(self, payload: Dict[str, Any]) -> Dict[str, Any] | None:
        question_raw = str(payload.get("question", ""))
        question = question_raw.lower()
        module_hint = str(payload.get("module_hint", "")).upper()
        if module_hint and module_hint != "GL":
            return None
        if not any(word in question for word in ["journal", "journals", "journal batch", "journal batches"]):
            return None

        entities = self._payload_entities(payload)
        period_match = re.search(r"\b((?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[- /]?\d{2})\b", question, re.IGNORECASE)
        period_name = entities.get("period_name") or (period_match.group(1).upper() if period_match else None)

        source_name = entities.get("journal_source")
        if not source_name:
            match = re.search(r"(?:source|journal source)\s+([A-Za-z0-9 _\-/]+)", question_raw, re.IGNORECASE)
            if match:
                source_name = match.group(1).strip().rstrip('.')
            elif "sap concur" in question:
                source_name = "SAP Concur"

        user_context = payload.get("user_context", {}) or {}
        default_values = payload.get("default_values", {}) or {}
        ledger_name = entities.get("ledger_name")
        if not ledger_name:
            ledger_match = re.search(r"(?:ledger|ledger name)\s+([A-Za-z0-9 _\-/]+?)(?=\s+and\s+|,|\.|$)", question_raw, re.IGNORECASE)
            if ledger_match:
                ledger_name = ledger_match.group(1).strip().rstrip('.')
        ledger_name = ledger_name or user_context.get("ledger") or default_values.get("ledger")

        return {
            "module": "GL",
            "resolved_entities": {
                **({"period_name": period_name} if period_name else {}),
                **({"journal_source": source_name} if source_name else {}),
                **({"ledger_name": ledger_name} if ledger_name else {}),
            },
            "confidence": 0.84 if period_name else 0.72,
        }

    def _extract_invoice_id(self, payload: Dict[str, Any]) -> Dict[str, Any] | None:
        question_raw = str(payload.get("question", ""))
        question = question_raw.lower()
        module_hint = str(payload.get("module_hint", "")).upper()
        if module_hint and module_hint != "AP":
            return None
        entities = self._payload_entities(payload)
        invoice_id = entities.get("invoice_id")
        if not invoice_id:
            match = re.search(r"invoice(?:\s+id)?\s*[#:=-]?\s*(\d+)", question, re.IGNORECASE)
            if match:
                invoice_id = match.group(1)
        if not invoice_id:
            return None
        return {
            "module": "AP",
            "resolved_entities": {"invoice_id": str(invoice_id)},
            "confidence": 0.9,
        }

    def _extract_standard_receipt_id(self, payload: Dict[str, Any]) -> Dict[str, Any] | None:
        question_raw = str(payload.get("question", ""))
        question = question_raw.lower()
        module_hint = str(payload.get("module_hint", "")).upper()
        if module_hint and module_hint != "PO":
            return None
        entities = self._payload_entities(payload)
        receipt_id = entities.get("standard_receipt_id")
        if not receipt_id:
            match = re.search(r"standard receipt(?:\s+id)?\s*[#:=-]?\s*(\d+)", question, re.IGNORECASE)
            if match:
                receipt_id = match.group(1)
        if not receipt_id:
            return None
        return {
            "module": "PO",
            "resolved_entities": {"standard_receipt_id": str(receipt_id)},
            "confidence": 0.9,
        }
