import json

import httpx
import pytest

from buyvite.blnk import BlnkClient, BlnkError
from buyvite.blnk.client import BlnkConfig


def make_client(handler):
    transport = httpx.MockTransport(handler)
    http = httpx.Client(transport=transport)
    return BlnkClient(BlnkConfig("http://blnk.test", "test-secret"), http)


def test_creates_xaf_wallet_with_customer_identity_and_header():
    def handler(request):
        assert request.method == "POST"
        assert request.url.path == "/balances"
        assert request.headers["X-blnk-key"] == "test-secret"
        payload = json.loads(request.content)
        assert payload["currency"] == "XAF"
        assert payload["identity_id"] == "idt_customer_1"
        assert payload["meta_data"]["buyvite_customer_id"] == "customer-1"
        return httpx.Response(201, json={"balance_id": "bln_wallet_1"})

    with make_client(handler) as blnk:
        result = blnk.create_customer_wallet("ldg_customers", "idt_customer_1", "customer-1")
    assert result["balance_id"] == "bln_wallet_1"


def test_xaf_transfer_uses_whole_units_and_disables_overdraft():
    def handler(request):
        payload = json.loads(request.content)
        assert request.url.path == "/transactions"
        assert payload["precise_amount"] == 12500
        assert payload["precision"] == 1
        assert payload["allow_overdraft"] is False
        assert payload["skip_queue"] is True
        assert payload["inflight"] is False
        return httpx.Response(201, json={"transaction_id": "txn_1", "status": "APPLIED"})

    with make_client(handler) as blnk:
        result = blnk.transfer_xaf(
            source_balance_id="bln_a", destination_balance_id="bln_b",
            amount_xaf=12500, reference="buyvite:payment:123",
            description="Sandbox checkout",
        )
    assert result["status"] == "APPLIED"


def test_xaf_transfer_can_create_an_inflight_reservation():
    def handler(request):
        payload = json.loads(request.content)
        assert request.method == "POST"
        assert request.url.path == "/transactions"
        assert payload["precise_amount"] == 3000
        assert payload["precision"] == 1
        assert payload["currency"] == "XAF"
        assert payload["inflight"] is True
        assert payload["allow_overdraft"] is False
        assert payload["skip_queue"] is True
        return httpx.Response(
            201,
            json={"transaction_id": "txn_hold", "status": "INFLIGHT", "inflight": True},
        )

    with make_client(handler) as blnk:
        result = blnk.transfer_xaf(
            source_balance_id="bln_customer_a",
            destination_balance_id="bln_merchant",
            amount_xaf=3000,
            reference="buyvite:payment:hold-123",
            description="Sandbox payment reservation",
            inflight=True,
        )
    assert result["transaction_id"] == "txn_hold"
    assert result["status"] == "INFLIGHT"


@pytest.mark.parametrize(
    ("action", "expected_status"),
    [("commit", "APPLIED"), ("void", "VOID")],
)
def test_inflight_commit_and_void_are_synchronous(action, expected_status):
    seen = []

    def handler(request):
        seen.append((request.method, request.url.path, json.loads(request.content)))
        return httpx.Response(
            200,
            json={"transaction_id": "txn_child", "status": expected_status},
        )

    with make_client(handler) as blnk:
        result = blnk.update_inflight("txn_hold", action)

    assert seen == [(
        "PUT",
        "/transactions/inflight/txn_hold",
        {"status": action, "skip_queue": True},
    )]
    assert result["status"] == expected_status


def test_rejects_invalid_inflight_action_before_http():
    with (
        make_client(lambda _: pytest.fail("HTTP must not be called")) as blnk,
        pytest.raises(ValueError, match="commit"),
    ):
        blnk.update_inflight("txn_hold", "refund")


def test_rejects_fractional_or_non_positive_xaf_amounts_before_http():
    with make_client(lambda _: pytest.fail("HTTP must not be called")) as blnk:
        with pytest.raises(ValueError, match="whole-XAF"):
            blnk.transfer_xaf(
                source_balance_id="a", destination_balance_id="b", amount_xaf=1.5,
                reference="ref", description="test",
            )
        with pytest.raises(ValueError, match="positive"):
            blnk.transfer_xaf(
                source_balance_id="a", destination_balance_id="b", amount_xaf=0,
                reference="ref", description="test",
            )


def test_surfaces_blnk_http_errors_without_exposing_secret():
    def handler(_request):
        return httpx.Response(400, text="TXN_INSUFFICIENT_FUNDS")

    with make_client(handler), pytest.raises(BlnkError, match="400") as exc:
        blnk = make_client(handler)
        blnk.get_balance("bln_missing")
    assert "test-secret" not in str(exc.value)
