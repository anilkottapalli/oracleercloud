from __future__ import annotations

import base64
from typing import Dict

from app.config import OracleConfig


def build_oracle_headers(config: OracleConfig) -> Dict[str, str]:
    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
    }

    auth_type = (config.auth_type or "bearer").lower().strip()
    if auth_type == "basic":
        if not config.username or not config.password:
            raise ValueError("Oracle basic auth requires both username and password.")
        raw = f"{config.username}:{config.password}".encode("utf-8")
        encoded = base64.b64encode(raw).decode("utf-8")
        headers["Authorization"] = f"Basic {encoded}"
        return headers

    if auth_type == "bearer":
        if not config.bearer_token:
            raise ValueError("Oracle bearer auth requires ORACLE_ERP_BEARER_TOKEN.")
        headers["Authorization"] = f"Bearer {config.bearer_token}"
        return headers

    raise ValueError(f"Unsupported ORACLE_AUTH_TYPE: {config.auth_type}")
