from __future__ import annotations

import json
from pathlib import Path

SEED = [
    {
        "module": "AP",
        "method": "GET",
        "path": "/fscmRestApi/resources/latest/invoices",
        "business_object": "Payables Invoices",
        "description": "Supplier invoice headers and related child resources.",
        "likely_filters": ["Supplier", "InvoiceNumber", "CreationDate", "InvoiceStatus"],
        "child_resources": ["invoiceLines", "invoiceInstallments", "attachments"],
        "source_ref": "oracle-financials-payables-invoices",
    },
    {
        "module": "GL",
        "method": "GET",
        "path": "/fscmRestApi/resources/latest/journalBatches",
        "business_object": "General Ledger Journal Batches",
        "description": "Journal batch headers and related journals.",
        "likely_filters": ["Ledger", "AccountingPeriod", "BatchStatus"],
        "child_resources": ["journals"],
        "source_ref": "oracle-financials-gl-journal-batches",
    },
    {
        "module": "FA",
        "method": "GET",
        "path": "/fscmRestApi/resources/latest/erpIntegrationAssets",
        "business_object": "Fixed Assets Integration Assets",
        "description": "Assets integration and asset-related data retrieval.",
        "likely_filters": ["AssetNumber", "Book", "AssetType"],
        "child_resources": [],
        "source_ref": "oracle-financials-assets",
    },
    {
        "module": "CM",
        "method": "GET",
        "path": "/fscmRestApi/resources/latest/cashBankAccounts",
        "business_object": "Cash Management Bank Accounts",
        "description": "Bank account data and related payment document resources.",
        "likely_filters": ["BankAccountName", "BankBranch", "CurrencyCode"],
        "child_resources": ["bankAccountPaymentDocuments"],
        "source_ref": "oracle-financials-cash-bank-accounts",
    },
    {
        "module": "PO",
        "method": "GET",
        "path": "/fscmRestApi/resources/latest/purchaseOrders",
        "business_object": "Purchase Orders",
        "description": "Purchase order headers, lines, schedules, and distributions.",
        "likely_filters": ["OrderNumber", "Supplier", "ProcurementBU", "Status"],
        "child_resources": ["lines", "schedules", "distributions"],
        "source_ref": "oracle-procurement-purchase-orders",
    },
]


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    data_dir = root / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    out = data_dir / "oracle_catalog_seed.json"
    out.write_text(json.dumps(SEED, indent=2), encoding="utf-8")
    print(f"Wrote catalog seed to {out}")


if __name__ == "__main__":
    main()
