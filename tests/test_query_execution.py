from app.config import AppConfig, AzureOpenAIConfig, OracleConfig, PathConfig
from app.orchestration import OracleAgentRuntime


class DeterministicOracleClient:
    def __init__(self):
        self.calls = []

    def call(self, *, method, path, params=None, body=None):
        self.calls.append({'method': method, 'path': path, 'params': params})
        assert method == 'GET'
        if path == '/journalBatches' and params.get('finder') == 'JournalsFinder;AccountingPeriod=DEC-25':
            return {
                'status_code': 200,
                'url': 'https://oracle.example/journalBatches',
                'payload': {
                    'items': [
                        {'BatchName': 'DEC-25-001'},
                        {'BatchName': 'DEC-25-002'},
                    ]
                },
            }
        if path == '/invoices' and params.get('finder') == 'PrimaryKey;InvoiceId=300100123456789':
            return {
                'status_code': 200,
                'url': 'https://oracle.example/invoices',
                'payload': {
                    'items': [
                        {'InvoiceId': 300100123456789, 'InvoiceNumber': 'INV-001'}
                    ]
                },
            }
        if path == '/standardReceipts' and params.get('finder') == 'PrimaryKey;StandardReceiptId=9001':
            return {
                'status_code': 200,
                'url': 'https://oracle.example/standardReceipts',
                'payload': {
                    'items': [
                        {'StandardReceiptId': 9001, 'ReceiptNumber': 'RCPT-9001'}
                    ]
                },
            }
        raise AssertionError(f'Unexpected params: {path} {params}')


class TimeoutOracleClient:
    def __init__(self):
        self.calls = []

    def call(self, *, method, path, params=None, body=None):
        self.calls.append({'method': method, 'path': path, 'params': params})
        if path == '/journalBatches' and params.get('finder') == 'JournalsFinder;AccountingPeriod=DEC-25':
            return {
                'status_code': 504,
                'url': 'https://oracle.example/journalBatches',
                'payload': {'text': 'timeout'},
                'error': {'type': 'oracle_http_error', 'message': 'Oracle returned HTTP 504.'},
            }
        raise AssertionError(f'Unexpected fallback execution: {params}')


def build_runtime(repo_tmp_path):
    config = AppConfig(
        azure=AzureOpenAIConfig(
            api_key='test-key',
            endpoint='https://example.openai.azure.com',
            api_version='2025-03-01-preview',
            deployment_gpt54='gpt-5-4-prod',
        ),
        oracle=OracleConfig(
            base_url='https://oracle.example',
            auth_type='bearer',
            bearer_token='token',
        ),
        paths=PathConfig(
            agent_memory_db=str(repo_tmp_path / 'agent_memory.db'),
            oracle_catalog_db=str(repo_tmp_path / 'oracle_catalog.db'),
            oracle_catalog_json='data/oracle_catalog_seed.json',
            question_library_json='data/questions/common_questions_library_500.json',
            oracle_docs_root='data/oracle_docs',
            openapi_endpoint_registry_json='data/contracts/oracle_openapi_endpoint_registry.json',
            openapi_filter_registry_json='data/contracts/oracle_openapi_filter_registry.json',
            openapi_module_index_json='data/contracts/oracle_openapi_module_index.json',
            openapi_schema_registry_json='data/contracts/oracle_openapi_schema_registry.json',
            tenant_filter_mappings_json='data/contracts/oracle_filter_mappings.json',
            business_field_aliases_json='data/contracts/oracle_business_aliases.json',
            intent_registry_json='data/contracts/intent_registry.json',
            execution_plans_json='data/contracts/execution_plans.json',
            capability_index_json='data/contracts/capability_index.json',
            entity_resolver_registry_json='data/contracts/entity_resolver_registry.json',
        ),
    )
    return OracleAgentRuntime(config)


def test_gl_deterministic_path_executes_oracle_without_unsupported_ledger_filter(repo_tmp_path):
    runtime = build_runtime(repo_tmp_path)
    runtime.oracle = DeterministicOracleClient()
    runtime.plan_executor.oracle = runtime.oracle

    result = runtime.ask('Show journal batches for accounting period DEC 25.')

    assert result['status'] == 'success'
    assert result['module'] == 'GL'
    assert result['endpoint_calls'][0]['status_code'] == 200
    assert result['data']['record_count'] == 2
    assert result['data']['candidate_endpoint'] == '/journalBatches'
    assert result['data']['selected_attempt'] == 'finder:JournalsFinder'
    assert 'BatchName' in result['data']['response_fields']
    assert result['resolved_entities']['period_name'] == 'DEC-25'
    assert result['data']['entity_resolution']['applied'][0]['strategy'] == 'period_normalization'


def test_gl_deterministic_path_stops_early_for_unsupported_ledger_filter(repo_tmp_path):
    runtime = build_runtime(repo_tmp_path)
    runtime.oracle = DeterministicOracleClient()
    runtime.plan_executor.oracle = runtime.oracle

    result = runtime.ask('Show journal batches for ledger HOOPP and accounting period DEC 25.')

    assert result['status'] == 'needs_clarification'
    assert result['module'] == 'GL'
    assert result['endpoint_calls'][0]['status_code'] is None
    assert 'ledger_filter_not_supported_for_endpoint' in result['warnings']
    assert result['resolved_entities']['ledger_name'] == 'HOOPP Ledger'
    assert result['data']['plan_stage'] == 'ledger_resolution'
    assert runtime.oracle.calls == []


def test_gl_deterministic_timeout_stops_after_diagnostic_attempt(repo_tmp_path):
    runtime = build_runtime(repo_tmp_path)
    runtime.oracle = TimeoutOracleClient()
    runtime.plan_executor.oracle = runtime.oracle

    result = runtime.ask('Show journal batches for accounting period DEC-25.')

    assert result['status'] == 'error'
    assert result['endpoint_calls'][0]['status_code'] == 504
    assert len(result['data']['attempt_history']) == 1
    assert result['data']['attempt_history'][0]['name'] == 'finder:JournalsFinder'


def test_ap_primary_key_lookup_uses_deterministic_plan(repo_tmp_path):
    runtime = build_runtime(repo_tmp_path)
    runtime.oracle = DeterministicOracleClient()
    runtime.plan_executor.oracle = runtime.oracle

    result = runtime.ask('Get invoice #300100123456789')

    assert result['status'] == 'success'
    assert result['module'] == 'AP'
    assert result['data']['selected_attempt'] == 'finder:PrimaryKey'
    assert result['filters_applied']['finder'] == 'PrimaryKey;InvoiceId=300100123456789'
    assert result['data']['record_count'] == 1
    assert result['data']['records'][0]['InvoiceNumber'] == 'INV-001'
    assert result['resolved_entities']['invoice_id'] == '300100123456789'


def test_po_primary_key_lookup_uses_deterministic_plan(repo_tmp_path):
    runtime = build_runtime(repo_tmp_path)
    runtime.oracle = DeterministicOracleClient()
    runtime.plan_executor.oracle = runtime.oracle

    result = runtime.ask('Find standard receipt #9001')

    assert result['status'] == 'success'
    assert result['module'] == 'PO'
    assert result['data']['selected_attempt'] == 'finder:PrimaryKey'
    assert result['filters_applied']['finder'] == 'PrimaryKey;StandardReceiptId=9001'
    assert result['data']['records'][0]['ReceiptNumber'] == 'RCPT-9001'
    assert result['resolved_entities']['standard_receipt_id'] == '9001'
