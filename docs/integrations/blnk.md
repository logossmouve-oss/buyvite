# Blnk Core integration

## Why Blnk

Blnk's self-hosted Open-source Core is licensed under Apache-2.0 and includes ledgers, balances, transactions, reconciliation and identities. Enterprise Core features such as RBAC, alerts, audit-log UI and the dashboard require an Enterprise license; BuyVite must not depend on them.

- Source: https://github.com/blnkfinance/blnk
- Documentation: https://docs.blnkfinance.com/
- Self-hosted deployment: https://docs.blnkfinance.com/deploy/open-source
- License: https://github.com/blnkfinance/blnk/blob/main/LICENSE

The official deployment guide currently identifies 0.15.6 as its release at the time this evaluation was written. Re-check and pin a tested version before implementation.

## Local evaluation

The official local quick start requires Docker and Docker Compose:

```bash
git clone https://github.com/blnkfinance/blnk
cd blnk
docker compose up
```

The local instance listens on `http://localhost:5001`. This is the upstream project's development stack. Do not expose it publicly.

For a standalone deployment, the official guide requires PostgreSQL, Redis, a Blnk configuration and a secret key; the server and worker are separate processes. Use only locally generated development credentials. Never commit `.env`, `blnk.json` containing secrets, or production credentials.

## BuyVite integration shape

The FastAPI application will call Blnk through a small adapter boundary:

- `LedgerPort`: BuyVite-owned interface for create-balance, post, reserve, commit, void, read-balance and reconcile.
- `BlnkLedgerAdapter`: HTTP client implementation for Blnk Core.
- `InMemoryLedgerFake`: test double only; never a production ledger.
- `CustomerWalletService`: maps authenticated BuyVite customer IDs to Blnk identity and balance references.
- `PaymentService`: owns payment-intent state and calls the ledger adapter; the ledger remains the source of truth for monetary postings.

Never accept a customer ID, balance ID, amount, currency or ledger reference from an untrusted client without authorization and server-side validation. The API must derive the authenticated customer identity from its session/token.

## XAF precision

Blnk uses integer precise amounts and an explicit precision value. BuyVite must define one canonical XAF precision policy and validate it at the API boundary. Do not mix decimal floats with monetary values. Store/transport amounts as integers in the smallest supported unit under the agreed XAF policy.

## Required proof before adopting

Run the acceptance suite in ADR-0001 against a real local Blnk instance. Include customer isolation, concurrent reservations, duplicate references, commit/void, worker recovery, and reconciliation. Until that suite passes, Blnk is an integration candidate, not an approved production dependency.

## Scope not provided by Blnk

Blnk does not provide BuyVite's local Mobile Money merchant agreements, card-issuer sponsorship, consumer checkout UX, customer support, KYC/AML program or legal authorization to hold customer funds. These remain BuyVite responsibilities and partner/regulatory dependencies.
