"""Small, typed HTTP adapter for the self-hosted Blnk Open-source Core.

The adapter deliberately exposes BuyVite concepts and keeps Blnk HTTP details
inside this module. It does not perform customer authentication or KYC.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Self
from urllib.parse import quote

import httpx


class BlnkError(RuntimeError):
    """Blnk request failed or returned an invalid response."""


@dataclass(frozen=True)
class BlnkConfig:
    base_url: str
    api_key: str
    timeout_seconds: float = 10.0

    def __post_init__(self) -> None:
        if not self.base_url.startswith(("http://", "https://")):
            raise ValueError("Blnk base_url must be an HTTP(S) URL")
        if not self.api_key.strip():
            raise ValueError("Blnk API key is required")
        if self.timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive")


class BlnkClient:
    """BuyVite-facing adapter for the Blnk Core REST API."""

    # XAF has no fractional minor unit in ISO 4217; precise amounts are whole XAF.
    XAF_PRECISION = 1

    def __init__(self, config: BlnkConfig, client: httpx.Client | None = None) -> None:
        self._config = config
        self._client = client or httpx.Client(timeout=config.timeout_seconds)
        self._owns_client = client is None

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def _request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        url = f"{self._config.base_url.rstrip('/')}/{path.lstrip('/')}"
        try:
            response = self._client.request(
                method,
                url,
                headers={"X-blnk-key": self._config.api_key, "Accept": "application/json"},
                json=payload,
            )
        except httpx.HTTPError as exc:
            raise BlnkError(f"Blnk transport error: {exc}") from exc
        if response.is_error:
            detail = response.text[:500]
            raise BlnkError(f"Blnk returned HTTP {response.status_code}: {detail}")
        if not response.content:
            return {}
        try:
            data = response.json()
        except ValueError as exc:
            raise BlnkError("Blnk returned a non-JSON response") from exc
        if not isinstance(data, dict):
            raise BlnkError("Blnk returned an unexpected response shape")
        return data

    def create_ledger(self, name: str, metadata: dict[str, Any] | None = None) -> dict[str, Any]:
        if not name.strip():
            raise ValueError("ledger name is required")
        payload: dict[str, Any] = {"name": name}
        if metadata:
            payload["meta_data"] = metadata
        return self._request("POST", "/ledgers", payload)

    def create_customer_identity(
        self,
        customer_id: str,
        *,
        first_name: str | None = None,
        last_name: str | None = None,
        email_address: str | None = None,
        phone_number: str | None = None,
    ) -> dict[str, Any]:
        if not customer_id.strip():
            raise ValueError("customer_id is required")
        payload: dict[str, Any] = {
            "identity_type": "individual",
            "meta_data": {"buyvite_customer_id": customer_id},
        }
        optional = {
            "first_name": first_name,
            "last_name": last_name,
            "email_address": email_address,
            "phone_number": phone_number,
        }
        payload.update({key: value for key, value in optional.items() if value})
        return self._request("POST", "/identities", payload)

    def create_customer_wallet(
        self, ledger_id: str, identity_id: str, customer_id: str, currency: str = "XAF"
    ) -> dict[str, Any]:
        if currency != "XAF":
            raise ValueError("only XAF wallets are enabled in this BuyVite integration")
        required_ids = (ledger_id, identity_id, customer_id)
        if not all(value.strip() for value in required_ids):
            raise ValueError("ledger_id, identity_id and customer_id are required")
        return self._request(
            "POST",
            "/balances",
            {
                "ledger_id": ledger_id,
                "identity_id": identity_id,
                "currency": currency,
                "meta_data": {"buyvite_customer_id": customer_id, "wallet_type": "customer"},
            },
        )

    def transfer_xaf(
        self,
        *,
        source_balance_id: str,
        destination_balance_id: str,
        amount_xaf: int,
        reference: str,
        description: str,
        inflight: bool = False,
    ) -> dict[str, Any]:
        if not source_balance_id.strip() or not destination_balance_id.strip():
            raise ValueError("source and destination balances are required")
        if source_balance_id == destination_balance_id:
            raise ValueError("source and destination balances must differ")
        if isinstance(amount_xaf, bool) or not isinstance(amount_xaf, int) or amount_xaf <= 0:
            raise ValueError("amount_xaf must be a positive whole-XAF integer")
        if not reference.strip():
            raise ValueError("a unique idempotency reference is required")
        if not description.strip():
            raise ValueError("description is required")
        return self._request(
            "POST",
            "/transactions",
            {
                "precise_amount": amount_xaf,
                "precision": self.XAF_PRECISION,
                "reference": reference,
                "currency": "XAF",
                "source": source_balance_id,
                "destination": destination_balance_id,
                "description": description,
                "inflight": inflight,
                "skip_queue": True,
                "allow_overdraft": False,
            },
        )

    def update_inflight(self, transaction_id: str, action: str) -> dict[str, Any]:
        if not transaction_id.strip():
            raise ValueError("transaction_id is required")
        if action not in {"commit", "void"}:
            raise ValueError("action must be 'commit' or 'void'")
        return self._request(
            "PUT",
            f"/transactions/inflight/{quote(transaction_id, safe='')}",
            {"status": action, "skip_queue": True},
        )

    def get_balance(self, balance_id: str) -> dict[str, Any]:
        if not balance_id.strip():
            raise ValueError("balance_id is required")
        return self._request("GET", f"/balances/{quote(balance_id, safe='')}")
