# Blnk local evaluation — BuyVite

## Version pin

The integration spike targets Blnk Core `0.15.9`, not `latest`. Review the release notes and migration notes before changing the pin.

## Start locally (Windows PowerShell)

1. Install Docker Desktop and ensure its Linux container engine is running.
2. From the BuyVite repository root:

```powershell
Copy-Item .env.blnk.example .env.blnk
# Edit .env.blnk and replace both placeholder values with long random local-only secrets.
docker compose --env-file .env.blnk -f docker-compose.blnk.yml up -d
docker compose --env-file .env.blnk -f docker-compose.blnk.yml ps
Invoke-RestMethod http://127.0.0.1:5001/health
```

The Core API is bound to localhost only. Do not expose port 5001 to the public internet. Postgres and Redis are not published to the host.

To inspect logs:

```powershell
docker compose --env-file .env.blnk -f docker-compose.blnk.yml logs -f blnk-core blnk-worker
```

To stop without deleting ledger data:

```powershell
docker compose --env-file .env.blnk -f docker-compose.blnk.yml down
```

Do not use `down -v` unless you intentionally want to erase the local evaluation database.

## Configure BuyVite API

The BuyVite adapter reads its endpoint and key from runtime configuration. Keep these values outside Git:

- `BUYVITE_BLNK_BASE_URL=http://127.0.0.1:5001`
- `BUYVITE_BLNK_API_KEY=<same local Blnk server secret>`

The adapter accepts an injected HTTPX client for deterministic tests. Application dependency wiring and customer authentication remain separate work.

## Inflight payment lifecycle

Blnk inflight transactions reserve the source amount in the inflight debit fields; they do not reduce the main balance until committed. The available amount must therefore be calculated as main balance minus inflight debit balance. A successful provider confirmation commits the hold; a failed or cancelled payment voids it.

The adapter sends `skip_queue: true` for commit and void so the API response represents the synchronous result rather than an accepted background job. The caller must still verify the returned status:

- Commit must finish as `APPLIED`.
- Void must finish as `VOID`.
- A response that remains `INFLIGHT` is not a completed settlement.

A void is not a refund: it releases an unsettled hold. If a payment was already committed, use a separate, explicitly idempotent refund flow.

## Evaluation checklist

- [x] Docker reports Postgres, Redis, Core and worker healthy/running.
- [x] `GET /health` succeeds.
- [x] Create a dedicated BuyVite customer wallets ledger.
- [x] Create two synthetic customer identities and XAF balances.
- [x] Fund customer A with a synthetic XAF transaction and verify customer B remains unchanged.
- [ ] Reserve 3,000 XAF from customer A; verify its available amount falls to 7,000 XAF and customer B remains at zero.
- [ ] Commit one hold and void another; verify resulting balances and zero remaining inflight amounts.
- [ ] Reject an over-limit reservation and prove no overdraft is possible.
- [ ] Replay a transaction reference and verify no duplicate posting.
- [ ] Restart Core and worker; verify transaction history and holds remain consistent.
- [ ] Reconcile the synthetic provider settlement file against ledger entries.

Do not use real customer data, actual Mobile Money credentials or live funds in this evaluation.
