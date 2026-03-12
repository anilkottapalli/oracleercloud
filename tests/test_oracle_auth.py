import base64

import pytest

from app.config import OracleConfig
from app.tools.oracle_auth import build_oracle_headers


def test_build_oracle_headers_basic():
    headers = build_oracle_headers(
        OracleConfig(
            base_url="https://example.oraclecloud.com",
            auth_type="basic",
            username="user1",
            password="pass1",
        )
    )
    expected = base64.b64encode(b"user1:pass1").decode("utf-8")
    assert headers["Authorization"] == f"Basic {expected}"


def test_build_oracle_headers_bearer():
    headers = build_oracle_headers(
        OracleConfig(
            base_url="https://example.oraclecloud.com",
            auth_type="bearer",
            bearer_token="abc123",
        )
    )
    assert headers["Authorization"] == "Bearer abc123"


def test_build_oracle_headers_rejects_empty_bearer_token():
    with pytest.raises(ValueError, match="ORACLE_ERP_BEARER_TOKEN"):
        build_oracle_headers(
            OracleConfig(
                base_url="https://example.oraclecloud.com",
                auth_type="bearer",
                bearer_token="",
            )
        )
