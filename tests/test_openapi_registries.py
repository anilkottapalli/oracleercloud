from app.tools.openapi_registry import OpenAPIRegistry


def build_registry():
    return OpenAPIRegistry(
        'data/contracts/oracle_openapi_endpoint_registry.json',
        'data/contracts/oracle_openapi_filter_registry.json',
        'data/contracts/oracle_openapi_module_index.json',
        'data/contracts/oracle_openapi_schema_registry.json',
    )


def test_openapi_registry_normalizes_oracle_rest_prefix():
    registry = build_registry()

    endpoint = registry.endpoint_details('/fscmRestApi/resources/latest/journalBatches', 'GET')
    assert endpoint['path'] == '/journalBatches'
    assert endpoint['operation_id'] == 'getall_journalBatches'

    filters = registry.suggest_filters(
        module_hint='GL',
        path='/fscmRestApi/resources/latest/journalBatches',
        method='GET',
        entity_keys=['ledger_name', 'period_name'],
        limit=1,
    )
    assert filters['matches']
    assert filters['matches'][0]['path'] == '/journalBatches'


def test_openapi_registry_endpoint_profile_exposes_query_and_response_fields():
    registry = build_registry()
    profile = registry.endpoint_profile('/journalBatches', 'GET', module_hint='GL')

    assert profile['path'] == '/journalBatches'
    assert profile['operation_id'] == 'getall_journalBatches'
    assert profile['query_capabilities']['supports_finder'] is True
    assert any(finder['name'] == 'JournalsFinder' for finder in profile['finders'])
    assert 'AccountedPeriodType' in profile['queryable_fields']
    assert 'BatchName' in profile['response_fields']
