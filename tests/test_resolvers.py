from app.resolvers.registry import EntityResolverService


def test_gl_resolver_normalizes_period_and_ledger_alias():
    service = EntityResolverService('data/contracts/entity_resolver_registry.json')

    result = service.resolve('GL', {'period_name': 'dec 25', 'ledger_name': 'hoopp', 'journal_source': 'concur'})

    assert result['resolved_entities']['period_name'] == 'DEC-25'
    assert result['resolved_entities']['ledger_name'] == 'HOOPP Ledger'
    assert result['resolved_entities']['journal_source'] == 'SAP Concur'
    assert len(result['applied']) == 3
    assert result['metadata']['ledger']['ledger_name'] == 'HOOPP Ledger'


def test_ap_resolver_strips_invoice_id_noise():
    service = EntityResolverService('data/contracts/entity_resolver_registry.json')

    result = service.resolve('AP', {'invoice_id': 'INV-300100123456789'})

    assert result['resolved_entities']['invoice_id'] == '300100123456789'
    assert result['applied'][0]['strategy'] == 'numeric_normalization'


def test_po_resolver_strips_standard_receipt_noise():
    service = EntityResolverService('data/contracts/entity_resolver_registry.json')

    result = service.resolve('PO', {'standard_receipt_id': 'SR-9001'})

    assert result['resolved_entities']['standard_receipt_id'] == '9001'
    assert result['applied'][0]['strategy'] == 'numeric_normalization'
