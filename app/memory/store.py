from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List


@dataclass
class MemoryStore:
    db_path: str

    def __post_init__(self) -> None:
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS interaction_memory (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    question TEXT NOT NULL,
                    module TEXT,
                    learned_type TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    confidence REAL NOT NULL DEFAULT 0.0,
                    promoted INTEGER NOT NULL DEFAULT 0
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS question_observations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    question TEXT NOT NULL,
                    module_hint TEXT,
                    session_id TEXT,
                    user_id TEXT,
                    status TEXT NOT NULL DEFAULT 'observed',
                    details_json TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS endpoint_success_patterns (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    question_pattern TEXT NOT NULL,
                    module TEXT NOT NULL,
                    endpoint_path TEXT NOT NULL,
                    method TEXT NOT NULL,
                    params_json TEXT NOT NULL,
                    outcome_summary TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def write_memory(
        self,
        *,
        question: str,
        module: str,
        learned_type: str,
        payload: Dict[str, Any],
        confidence: float,
        promoted: bool = False,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO interaction_memory
                (created_at, question, module, learned_type, payload_json, confidence, promoted)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    datetime.now(timezone.utc).isoformat(),
                    question,
                    module,
                    learned_type,
                    json.dumps(payload, ensure_ascii=False),
                    confidence,
                    int(promoted),
                ),
            )
            conn.commit()

    def record_success_pattern(
        self,
        *,
        question_pattern: str,
        module: str,
        endpoint_path: str,
        method: str,
        params: Dict[str, Any],
        outcome_summary: str,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO endpoint_success_patterns
                (created_at, question_pattern, module, endpoint_path, method, params_json, outcome_summary)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    datetime.now(timezone.utc).isoformat(),
                    question_pattern,
                    module,
                    endpoint_path,
                    method,
                    json.dumps(params, ensure_ascii=False),
                    outcome_summary,
                ),
            )
            conn.commit()

    def record_question_observation(
        self,
        *,
        question: str,
        module_hint: str | None,
        session_id: str | None,
        user_id: str | None,
        details: Dict[str, Any],
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO question_observations
                (created_at, question, module_hint, session_id, user_id, status, details_json)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    datetime.now(timezone.utc).isoformat(),
                    question,
                    module_hint,
                    session_id,
                    user_id,
                    'observed',
                    json.dumps(details, ensure_ascii=False),
                ),
            )
            conn.commit()

    def search_recent_patterns(self, text: str, limit: int = 5) -> List[Dict[str, Any]]:
        like_value = f"%{text.lower()}%"
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT question_pattern, module, endpoint_path, method, params_json, outcome_summary
                FROM endpoint_success_patterns
                WHERE lower(question_pattern) LIKE ? OR lower(outcome_summary) LIKE ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (like_value, like_value, limit),
            ).fetchall()
        return [
            {
                'question_pattern': r[0],
                'module': r[1],
                'endpoint_path': r[2],
                'method': r[3],
                'params': json.loads(r[4]),
                'outcome_summary': r[5],
            }
            for r in rows
        ]
