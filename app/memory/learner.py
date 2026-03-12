from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

from app.memory.store import MemoryStore


@dataclass
class InteractionLearner:
    store: MemoryStore

    def capture_success(
        self,
        *,
        question: str,
        module: str,
        endpoint_path: str,
        method: str,
        params: Dict[str, object],
        outcome_summary: str,
        aliases: List[str] | None = None,
    ) -> None:
        self.store.record_success_pattern(
            question_pattern=question,
            module=module,
            endpoint_path=endpoint_path,
            method=method,
            params=params,
            outcome_summary=outcome_summary,
        )
        self.store.write_memory(
            question=question,
            module=module,
            learned_type="successful_call",
            payload={
                "endpoint_path": endpoint_path,
                "method": method,
                "params": params,
                "outcome_summary": outcome_summary,
                "aliases": aliases or [],
            },
            confidence=0.8,
            promoted=False,
        )

    def capture_failure(
        self,
        *,
        question: str,
        module: str,
        attempted_path: str,
        reason: str,
    ) -> None:
        self.store.write_memory(
            question=question,
            module=module,
            learned_type="failed_attempt",
            payload={
                "attempted_path": attempted_path,
                "reason": reason,
            },
            confidence=0.6,
            promoted=False,
        )

    def capture_observation(
        self,
        *,
        question: str,
        module_hint: str | None,
        session_id: str | None,
        user_id: str | None,
        details: Dict[str, object],
    ) -> None:
        self.store.record_question_observation(
            question=question,
            module_hint=module_hint,
            session_id=session_id,
            user_id=user_id,
            details=details,
        )
