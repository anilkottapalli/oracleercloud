from app.capabilities.index import CapabilityIndex
from app.intent.classifier import DeterministicIntentClassifier
from app.plans.registry import ExecutionPlanRegistry


def test_intent_classifier_detects_gl_plan_and_entities():
    classifier = DeterministicIntentClassifier('data/contracts/intent_registry.json')

    detected = classifier.classify({
        'question': 'Show journal batches for ledger HOOPP Ledger and accounting period DEC-25.',
        'default_values': {'ledger': 'HOOPP Ledger'},
    })

    assert detected is not None
    assert detected['intent_id'] == 'gl_journal_by_period_and_source_lookup'
    assert detected['plan_id'] == 'GL_JOURNAL_BATCH_001'
    assert detected['resolved_entities']['period_name'] == 'DEC-25'
    assert detected['resolved_entities']['ledger_name'] == 'HOOPP Ledger'


def test_plan_registry_and_capability_index_align_for_phase_one_plans():
    plan_registry = ExecutionPlanRegistry('data/contracts/execution_plans.json')
    capability_index = CapabilityIndex('data/contracts/capability_index.json')

    ap_plan = plan_registry.get('AP_INVOICE_PK_001')
    ap_capability = capability_index.get('AP_INVOICE_PK_001')
    po_capability = capability_index.get('PO_STANDARD_RECEIPT_PK_001')

    assert ap_plan['path'] == '/invoices'
    assert ap_capability['operation_id'] == 'getall_invoices'
    assert ap_capability['finders'][0]['variables'] == ['InvoiceId']
    assert po_capability['finders'][0]['variables'] == ['StandardReceiptId']


def test_capability_and_resolver_contracts_exist_for_phase_two():
    from app.resolvers.registry import EntityResolverService

    service = EntityResolverService('data/contracts/entity_resolver_registry.json')
    result = service.resolve('GL', {'ledger_name': 'hoopp'})

    assert result['resolved_entities']['ledger_name'] == 'HOOPP Ledger'
