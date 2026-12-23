# Blnk local evaluation — BuyVite

## Version pin

The integration spike targets Blnk Core `0.15.9`, not `latest`. The official changelog lists 0.15.9 as the current release at the time this spike was prepared. Review the release notes and migration notes before changing the pin.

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

The current adapter accepts an injected HTTPX client for deterministic tests. Application dependency wiring and customer authentication are intentionally separate follow-up work.

## Evaluation checklist

- [ ] Docker reports Postgres, Redis, Core and worker healthy/running.
- [ ] `GET /health` succeeds.
- [ ] Create a dedicated `BuyVite Customer Wallets` ledger.
- [ ] Create two synthetic customer identities and XAF balances.
- [ ] Fund each test wallet using explicit sandbox clearing balances.
- [ ] Reserve from customer A; confirm customer B's available balance is unchanged.
- [ ] Reject an over-limit reservation and prove no overdraft is possible.
- [ ] Commit one hold and void another; verify resulting balances.
- [ ] Replay a transaction reference and verify no duplicate posting.
- [ ] Restart Core and worker; verify transaction history and holds remain consistent.
- [ ] Reconcile the synthetic provider settlement file against ledger entries.

Do not use real customer data, actual Mobile Money credentials or live funds in this evaluation.
