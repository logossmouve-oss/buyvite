from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from buyvite.ledger import InMemoryLedger, LedgerError, Posting
from buyvite.main import app
from buyvite.payments import PaymentError, PaymentIntent, PaymentStatus


def test_health_is_simulation_mode() -> None:
    response = TestClient(app).get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "mode": "simulation"}


def test_ledger_accepts_balanced_entry_and_calculates_balance() -> None:
    ledger = InMemoryLedger()
    ledger.post("sandbox-001", [
        Posting("customer:demo", Decimal("5000")),
        Posting("platform:clearing", Decimal("-5000")),
    ])
    assert ledger.balance("customer:demo") == Decimal("5000")
    assert ledger.balance("platform:clearing") == Decimal("-5000")


def test_ledger_rejects_unbalanced_and_duplicate_entries() -> None:
    ledger = InMemoryLedger()
    with pytest.raises(LedgerError, match="balance"):
        ledger.post("bad", [Posting("a", Decimal("10")), Posting("b", Decimal("-9"))])
    valid = [Posting("a", Decimal("10")), Posting("b", Decimal("-10"))]
    ledger.post("same-ref", valid)
    with pytest.raises(LedgerError, match="duplicate"):
        ledger.post("same-ref", valid)


def test_payment_lifecycle() -> None:
    payment = PaymentIntent(customer_id="demo-customer", amount=Decimal("2500"))
    payment.reserve()
    assert payment.status is PaymentStatus.RESERVED
    payment.succeed()
    assert payment.status is PaymentStatus.SUCCEEDED
    with pytest.raises(PaymentError):
        payment.fail()


def test_payment_rejects_non_positive_amount() -> None:
    with pytest.raises(PaymentError, match="positive"):
        PaymentIntent(customer_id="demo-customer", amount=Decimal("0"))
