# ai-trader

AI-assisted trading on Interactive Brokers for FX, futures (including gold) and US stocks.
Paper trading first. Plan: https://claude.ai/artifact/REVDRzMrkqcdQvRUGzLpAa

This first milestone does **not place orders**. It covers:

- A connection to IB Gateway that is read-only and refuses to run against a live account
  unless you opt in explicitly.
- Historical bar download into local Parquet files, queryable with DuckDB.
- The risk gate and position sizer that every future trade must pass, with tests.

## Setup

1. In IBKR Client Portal, create the paper trading account and share market data with it.
2. Install [IB Gateway](https://www.interactivebrokers.com/en/trading/ibgateway-stable.php),
   log in with your **paper** username, and under Configure > Settings > API > Settings:
   enable ActiveX and Socket Clients, port `4002`, allow localhost only, tick Read-Only API.
3. Install the project (Python 3.11+):

   ```bash
   python -m venv .venv && source .venv/bin/activate
   pip install -e '.[dev]'
   cp config/settings.env.example config/settings.env
   ```

4. Check the plumbing, then download history:

   ```bash
   python scripts/connect_check.py
   python scripts/backfill.py              # all instruments, takes a while because of IBKR pacing
   python scripts/backfill.py EURUSD MGC   # or just a few
   ```

5. Run the tests: `pytest -q`

## Safety rules built in

| Guard | Where |
| --- | --- |
| Paper mode refuses live ports 4001 and 7496 | `trader/settings.py` |
| Live mode needs `TRADER_MODE=live` plus an exact confirmation phrase | `trader/settings.py` |
| Paper mode disconnects if the Gateway is logged in to a non-paper account (ids not starting with `DU`) | `trader/broker/connection.py` |
| Connections are read-only by default | `trader/broker/connection.py` |
| Risk limits are only read from `config/risk.yaml`, with sanity bounds | `trader/risk/limits.py` |
| The risk package may not import AI, signal or broker code (enforced by a test) | `tests/test_risk_isolation.py` |

## Risk gate

`RiskGate.evaluate(proposal, account)` approves a trade and sizes it, or rejects it with reasons.
It checks: instrument allow-list, stop and target on the right side of entry, minimum reward to
risk, daily loss limit, drawdown halt, duplicate positions, open position and per-asset-class
limits, gross leverage, and whether even one unit fits the per-trade risk budget.

## Layout

```
config/          instruments.yaml, risk.yaml, settings.env.example
trader/
  settings.py    environment settings and the paper/live guard
  instruments.py instrument definitions and USD value per point
  broker/        IB Gateway connection and contracts (ib_async)
  data/          historical backfill and the Parquet/DuckDB bar store
  risk/          limits, sizing, risk gate (no AI imports allowed)
scripts/         connect_check.py, backfill.py
tests/
```

Next milestones: backtester with costs and walk-forward, strategy families, risk-profile
questionnaire, AI strategy designer and signal cards, then the paper trading loop.

## Notes

- Continuous futures (`ContFuture`) only allow one request ending now, so hourly futures
  history is limited to one chunk for now. Daily history covers the full period.
- Market data: the US Securities Snapshot and Futures Value Bundle covers stocks and CME group
  futures; FX quotes are free. Historical bars through the API need matching subscriptions.
