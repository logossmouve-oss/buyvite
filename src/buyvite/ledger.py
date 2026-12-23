"""Small in-memory double-entry ledger for deterministic sandbox tests.

This is a domain prototype, not a production custody ledger. Persistence,
concurrency control, reconciliation and operational controls are still required.
"""

from dataclasses import dataclass
from decimal import Decimal
from threading import RLock
from uuid import uuid4


class LedgerError(ValueError):
    """Raised when a journal entry violates ledger invariants."""


@dataclass(frozen=True)
class Posting:
    account: str
    amount: Decimal


@dataclass(frozen=True)
class JournalEntry:
    entry_id: str
    reference: str
    postings: tuple[Posting, ...]


class InMemoryLedger:
    def __init__(self) -> None:
        self._entries: list[JournalEntry] = []
        self._references: set[str] = set()
        self._lock = RLock()

    @property
    def entries(self) -> tuple[JournalEntry, ...]:
        with self._lock:
            return tuple(self._entries)

    def post(self, reference: str, postings: list[Posting]) -> JournalEntry:
        if not reference.strip():
            raise LedgerError("reference is required")
        if len(postings) < 2:
            raise LedgerError("at least two postings are required")
        if any(not p.account.strip() for p in postings):
            raise LedgerError("account is required for every posting")
        if any(not p.amount.is_finite() or p.amount == 0 for p in postings):
            raise LedgerError("posting amounts must be finite and non-zero")
        if sum((p.amount for p in postings), Decimal("0")) != Decimal("0"):
            raise LedgerError("journal entry must balance to zero")

        with self._lock:
            if reference in self._references:
                raise LedgerError("duplicate reference")
            entry = JournalEntry(str(uuid4()), reference, tuple(postings))
            self._entries.append(entry)
            self._references.add(reference)
            return entry

    def balance(self, account: str) -> Decimal:
        with self._lock:
            return sum(
                (p.amount for entry in self._entries for p in entry.postings if p.account == account),
                Decimal("0"),
            )
