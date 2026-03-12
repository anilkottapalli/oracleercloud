from __future__ import annotations

import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class AzureOpenAIConfig:
    api_key: str
    endpoint: str
    api_version: str
    deployment_gpt54: str


@dataclass(frozen=True)
class OracleConfig:
    base_url: str
    auth_type: str = "bearer"
    bearer_token: str = ""
    username: str = ""
    password: str = ""
    timeout_seconds: int = 60


@dataclass(frozen=True)
class PathConfig:
    agent_memory_db: str
    oracle_catalog_db: str
    oracle_catalog_json: str
    question_library_json: str
    oracle_docs_root: str
    openapi_endpoint_registry_json: str
    openapi_filter_registry_json: str
    openapi_module_index_json: str
    openapi_schema_registry_json: str
    tenant_filter_mappings_json: str
    business_field_aliases_json: str
    intent_registry_json: str
    execution_plans_json: str
    capability_index_json: str
    entity_resolver_registry_json: str


@dataclass(frozen=True)
class AppConfig:
    azure: AzureOpenAIConfig
    oracle: OracleConfig
    paths: PathConfig


def load_config() -> AppConfig:
    return AppConfig(
        azure=AzureOpenAIConfig(
            api_key=os.environ.get("AZURE_OPENAI_API_KEY", ""),
            endpoint=os.environ.get("AZURE_OPENAI_ENDPOINT", ""),
            api_version=os.environ.get("AZURE_OPENAI_API_VERSION", "2025-03-01-preview"),
            deployment_gpt54=os.environ.get("AZURE_OPENAI_DEPLOYMENT_GPT54", "gpt-5-4-prod"),
        ),
        oracle=OracleConfig(
            base_url=os.environ.get("ORACLE_ERP_BASE_URL", ""),
            auth_type=os.environ.get("ORACLE_AUTH_TYPE", "bearer"),
            bearer_token=os.environ.get("ORACLE_ERP_BEARER_TOKEN", ""),
            username=os.environ.get("ORACLE_ERP_USERNAME", ""),
            password=os.environ.get("ORACLE_ERP_PASSWORD", ""),
            timeout_seconds=int(os.environ.get("ORACLE_ERP_TIMEOUT_SECONDS", "60")),
        ),
        paths=PathConfig(
            agent_memory_db=os.environ.get("AGENT_MEMORY_DB", "./data/agent_memory.db"),
            oracle_catalog_db=os.environ.get("ORACLE_CATALOG_DB", "./data/oracle_catalog.db"),
            oracle_catalog_json=os.environ.get("ORACLE_CATALOG_JSON", "./data/oracle_catalog_seed.json"),
            question_library_json=os.environ.get("QUESTION_LIBRARY_JSON", "./data/questions/common_questions_library_500.json"),
            oracle_docs_root=os.environ.get("ORACLE_DOCS_ROOT", "./data/oracle_docs"),
            openapi_endpoint_registry_json=os.environ.get("OPENAPI_ENDPOINT_REGISTRY_JSON", "./data/contracts/oracle_openapi_endpoint_registry.json"),
            openapi_filter_registry_json=os.environ.get("OPENAPI_FILTER_REGISTRY_JSON", "./data/contracts/oracle_openapi_filter_registry.json"),
            openapi_module_index_json=os.environ.get("OPENAPI_MODULE_INDEX_JSON", "./data/contracts/oracle_openapi_module_index.json"),
            openapi_schema_registry_json=os.environ.get("OPENAPI_SCHEMA_REGISTRY_JSON", "./data/contracts/oracle_openapi_schema_registry.json"),
            tenant_filter_mappings_json=os.environ.get("TENANT_FILTER_MAPPINGS_JSON", "./data/contracts/oracle_filter_mappings.json"),
            business_field_aliases_json=os.environ.get("BUSINESS_FIELD_ALIASES_JSON", "./data/contracts/oracle_business_aliases.json"),
            intent_registry_json=os.environ.get("INTENT_REGISTRY_JSON", "./data/contracts/intent_registry.json"),
            execution_plans_json=os.environ.get("EXECUTION_PLANS_JSON", "./data/contracts/execution_plans.json"),
            capability_index_json=os.environ.get("CAPABILITY_INDEX_JSON", "./data/contracts/capability_index.json"),
            entity_resolver_registry_json=os.environ.get("ENTITY_RESOLVER_REGISTRY_JSON", "./data/contracts/entity_resolver_registry.json"),
        ),
    )
