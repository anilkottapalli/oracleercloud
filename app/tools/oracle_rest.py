from __future__ import annotations

from typing import Any, Dict, Optional

import httpx

from app.config import OracleConfig, load_config
from app.tools.oracle_auth import build_oracle_headers


class OracleRestClient:
    def __init__(self, config: OracleConfig):
        self.config = config

    @staticmethod
    def _runtime_path(path: str) -> str:
        normalized = (path or '').strip()
        if not normalized:
            return '/'
        if normalized.startswith('/fscmRestApi/resources/latest'):
            return normalized
        if normalized.startswith('fscmRestApi/resources/latest'):
            return f'/{normalized}'
        if not normalized.startswith('/'):
            normalized = f'/{normalized}'
        return f'/fscmRestApi/resources/latest{normalized}'

    def call(
        self,
        *,
        method: str,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        body: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        if not self.config.base_url:
            return {
                "status_code": 500,
                "url": path,
                "payload": {},
                "error": {
                    "type": "config_error",
                    "message": "ORACLE_ERP_BASE_URL is not configured.",
                },
            }

        runtime_path = self._runtime_path(path)
        url = f"{self.config.base_url.rstrip('/')}/{runtime_path.lstrip('/')}"
        try:
            headers = build_oracle_headers(self.config)
        except ValueError as exc:
            return {
                "status_code": 401,
                "url": url,
                "payload": {},
                "error": {
                    "type": "auth_config_error",
                    "message": str(exc),
                },
            }

        try:
            with httpx.Client(timeout=self.config.timeout_seconds) as client:
                response = client.request(
                    method=method.upper(),
                    url=url,
                    headers=headers,
                    params=params or {},
                    json=body,
                )
        except httpx.TimeoutException:
            return {
                "status_code": 504,
                "url": url,
                "payload": {},
                "error": {
                    "type": "timeout",
                    "message": f"Oracle request timed out after {self.config.timeout_seconds} seconds.",
                },
            }
        except httpx.RequestError as exc:
            return {
                "status_code": 503,
                "url": url,
                "payload": {},
                "error": {
                    "type": "request_error",
                    "message": str(exc),
                },
            }

        content_type = response.headers.get("content-type", "")
        try:
            payload: Any = response.json() if "json" in content_type else {"text": response.text}
        except Exception:
            payload = {"text": response.text}

        result = {
            "status_code": response.status_code,
            "url": str(response.request.url),
            "payload": payload,
        }
        if response.status_code >= 400:
            result["error"] = {
                "type": "oracle_http_error",
                "message": f"Oracle returned HTTP {response.status_code}.",
            }
        return result


def execute_oracle_rest(path: str, q: str | None = None) -> Dict[str, Any]:
    """Function-tool wrapper for GET requests to Oracle ERP REST endpoints."""
    config = load_config()
    client = OracleRestClient(config.oracle)
    params = {"q": q} if q else None
    response = client.call(method="GET", path=path, params=params)
    payload = response.get("payload")
    if isinstance(payload, dict):
        items = payload.get("items")
        if isinstance(items, list):
            return {"items": items, "status_code": response.get("status_code"), "url": response.get("url")}
    if response.get("error"):
        return {"error": response["error"], "status_code": response.get("status_code"), "url": response.get("url")}
    return {"items": [], "status_code": response.get("status_code"), "url": response.get("url")}
