# ADR-0001: Open-source financial ledger

- Status: Blnk selected for the first integration spike; production adoption is conditional.
- Date: 2026-12-23
- Decision owners: BuyVite project

## Context

BuyVite needs a reliable financial ledger for customer-specific balances, deposits, payment reservations, card authorizations, refunds and reconciliation. We must avoid implementing accounting primitives from scratch and avoid paid infrastructure as a development prerequisite.

## Candidates

| Candidate | License / self-hosting | Relevant capabilities | Assessment |
|---|---|---|---|
| Blnk Core | Apache-2.0; free self-hosted core | Double-entry ledger, balances, transactions, inflight transactions, identities, reconciliation | Best first integration spike for wallet and payment flows |
| Formance Ledger | MIT; self-hosted | Atomic double-entry postings, programmable transactions (Numscript), multi-asset ledger | Strong alternative; keep as a benchmark |
| Hyperswitch | Apache-2.0; self-hostable | Payment orchestration and processor connectors | Not a ledger replacement; evaluate later at the payment-provider boundary |

## Decision

Use Blnk Core as the first ledger integration candidate, pinned to a tested release (initial evaluation target: 0.15.6). Integrate it behind a BuyVite-owned ledger port/adapter so the product is not coupled to Blnk-specific API shapes.

This is a conditional technical selection, not a claim that Blnk is already production-ready for BuyVite. Before accepting it, prove the workflows and operational properties listed below. If it fails a mandatory requirement, run the same contract suite against Formance Ledger.

## BuyVite-specific model

- One Blnk identity per BuyVite customer; never expose internal ledger identifiers as authentication.
- Separate customer balances by customer ID and currency (initial currency: XAF).
- Maintain distinct ledger accounts for customer liabilities, platform settlement/clearing, provider clearing, fees and reserves.
- Customer balances are liabilities, not platform revenue.
- Central bank/issuer funding does not permit one customer's balance to fund another customer's payment.
- Use inflight transactions for authorization holds; commit only after confirmed settlement, and void/release on decline, timeout or cancellation.
- Every provider event and client request must be idempotent.
- Store provider references and masked metadata only; never store PAN or CVV.

## Mandatory acceptance tests

1. Two customers cannot debit or reserve against each other's balances.
2. Concurrent reservations cannot overspend one customer balance.
3. Repeating the same idempotency reference cannot duplicate a posting.
4. A hold reduces available balance but remains distinguishable from settled balance.
5. Commit, partial commit (if used), void, expiry and refund behavior are deterministic.
6. Every transaction is balanced and queryable historically.
7. Reconciliation can match provider settlement records to ledger transactions.
8. Restart/recovery does not lose accepted transactions or leave silent reservations.
9. All required functionality is available in the free self-hosted core.
10. Backup, restore, monitoring and key rotation can be operated without paid Blnk Cloud.

## Deployment boundary

Development and tests use local Docker Compose with self-hosted open-source components. Do not depend on Blnk Cloud, Enterprise Core, paid support, or a paid database/Redis service. Pin image versions; do not use `latest` in reproducible environments.

## Consequences

- The existing Python in-memory ledger is a temporary test double only. Keep it until the Blnk adapter passes the contract suite; then remove it from production paths.
- BuyVite retains ownership of customer, merchant, payment-intent, card-program, risk, compliance and provider orchestration domains.
- Blnk is an accounting engine, not a bank, e-money institution, card issuer, Mobile Money provider or compliance approval.
- Real-money launch remains blocked on qualified partners, regulatory review, provider/issuer approvals and operational controls.
