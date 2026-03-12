from app.tools.openapi_registry import OpenAPIRegistry
from app.tools.query_mapper import OracleQueryMapper


def build_registry():
    return OpenAPIRegistry(
        'data/contracts/oracle_openapi_endpoint_registry.json',
        'data/contracts/oracle_openapi_filter_registry.json',
        'data/contracts/oracle_openapi_module_index.json',
        'data/contracts/oracle_openapi_schema_registry.json',
    )


def test_query_mapper_builds_gl_query_from_registry_profile():
    registry = build_registry()
    profile = registry.endpoint_profile(
        path='/journalBatches',
        method='GET',
        module_hint='GL',
    )
    mapper = OracleQueryMapper(
        'data/contracts/oracle_filter_mappings.json',
        'data/contracts/oracle_business_aliases.json',
    )

    result = mapper.build_query(
        module_hint='GL',
        path='/fscmRestApi/resources/latest/journalBatches',
        method='GET',
        resolved_entities={
            'period_name': 'DEC-25',
            'ledger_name': 'HOOPP Ledger',
        },
        endpoint_profile=profile,
    )

    assert result['status'] == 'ready'
    assert result['path'] == '/journalBatches'
    assert result['params']['finder'] == 'JournalsFinder;AccountingPeriod=DEC-25'
    assert result['planner'] == 'registry_aliases'
    assert result['attempts'][0]['name'] == 'finder:JournalsFinder'
    assert 'missing_target_field:ledger_name' in result['warnings']
    assert result['params']['onlyData'] is True
    assert result['params']['limit'] == 200
