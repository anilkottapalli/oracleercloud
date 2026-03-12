from __future__ import annotations

from app.config import load_config
from app.orchestration import OracleAgentRuntime


def build_runtime() -> OracleAgentRuntime:
    config = load_config()
    return OracleAgentRuntime(config)
