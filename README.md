# BuyVite

BuyVite is a centralized checkout and payment-access platform designed to simplify online subscriptions and purchases, with an initial focus on Gabon and a path toward broader African markets.

## Product direction

- One customer account and an internal wallet/ledger view.
- Funding through supported local payment methods (initially simulated; provider integrations are gated).
- Checkout for online subscriptions, digital goods and physical goods.
- Issuer-agnostic virtual-card orchestration, initially simulated.
- Separate customer balances and strict transaction-level authorization.
- Human-reviewed operations, auditability and reconciliation.

## Important launch boundary

The repository is a development scaffold. It does not accept real funds, issue real cards, or execute live payments. Production use requires appropriate regulated partners, issuer/provider approval, legal review, operational controls and compliance with applicable KYC/AML requirements. BuyVite will not bypass identity or anti-money-laundering obligations.

## Architecture

The initial implementation is a modular monolith:

- **API** — FastAPI HTTP boundary and health endpoints.
- **Wallet & ledger** — customer balances represented by immutable, balanced journal entries.
- **Payments** — payment intents, reservations and state transitions.
- **Providers** — sandbox/simulation adapters; real integrations remain disabled until approved.
- **Cards** — issuer-neutral simulated card lifecycle; no PAN/CVV storage.
- **Risk & controls** — limits, idempotency, audit trail and reconciliation hooks.

PostgreSQL is the intended application store. For financial accounting, BuyVite follows an open-source-first policy: evaluate and adapt existing projects before writing custom infrastructure. Blnk Core is the first ledger integration candidate (Apache-2.0, self-hosted); Formance Ledger remains the alternative benchmark. See [ADR-0001](docs/architecture/adr-0001-ledger-engine.md) and the [Blnk integration guide](docs/integrations/blnk.md). The current in-memory ledger is only a temporary test double, not the intended source of truth.

## Development

Requirements: Python 3.11+.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
pytest
uvicorn buyvite.main:app --reload
```

API docs: http://127.0.0.1:8000/docs

## Security

- Never commit secrets, access tokens, real customer data or payment credentials.
- Never store raw card numbers or CVV. Use provider token references only.
- All money movements must be idempotent and auditable.
- Customer funds must never be treated as platform revenue or mixed across customer ledgers.
- Live payment/card integrations are intentionally out of scope for this scaffold.
