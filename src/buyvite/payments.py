"""Sandbox payment-intent state machine; deliberately has no live provider calls."""

from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum
from uuid import uuid4


class PaymentStatus(StrEnum):
    CREATED = "created"
    RESERVED = "reserved"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


class PaymentError(ValueError):
    pass


@dataclass
class PaymentIntent:
    customer_id: str
    amount: Decimal
    currency: str = "XAF"
    payment_id: str = ""
    status: PaymentStatus = PaymentStatus.CREATED

    def __post_init__(self) -> None:
        if not self.payment_id:
            self.payment_id = str(uuid4())
        if not self.customer_id.strip():
            raise PaymentError("customer_id is required")
        if not self.amount.is_finite() or self.amount <= 0:
            raise PaymentError("amount must be a positive finite value")
        if self.currency != "XAF":
            raise PaymentError("only XAF is enabled in this initial sandbox")

    def reserve(self) -> None:
        if self.status is not PaymentStatus.CREATED:
            raise PaymentError("only a created payment can be reserved")
        self.status = PaymentStatus.RESERVED

    def succeed(self) -> None:
        if self.status is not PaymentStatus.RESERVED:
            raise PaymentError("only a reserved payment can succeed")
        self.status = PaymentStatus.SUCCEEDED

    def fail(self) -> None:
        if self.status is not PaymentStatus.RESERVED:
            raise PaymentError("only a reserved payment can fail")
        self.status = PaymentStatus.FAILED

    def cancel(self) -> None:
        if self.status not in (PaymentStatus.CREATED, PaymentStatus.RESERVED):
            raise PaymentError("payment cannot be cancelled from its current state")
        self.status = PaymentStatus.CANCELLED
