# AI Trader

A Frappe app for AI-assisted trading on Interactive Brokers: FX, futures (including gold) and US stocks.
Paper trading first. Plan: https://claude.ai/artifact/REVDRzMrkqcdQvRUGzLpAa

This milestone **places no orders**. It gives you:

- **Trading Settings**: IB Gateway connection with a paper-only guard, plus buttons to test the
  connection, sync account equity, download history and see what is stored.
- **Risk Profile**: the questionnaire and the hard limits the risk gate enforces, with a button that
  sets limits from your answers, and a halt switch.
- **Trading Instrument**: the allow-list (8 starting instruments are created on install).
- **Trading Strategy**: strategy definitions with backtest results; only Approved strategies can
  have approved signals.
- **Trade Signal**: entry, stop and target. Every save runs the risk gate, which sizes the trade or
  rejects it with reasons. A signal can only be approved if it passes.

## Install

```bash
cd ~/frappe-bench
bench get-app https://github.com/dmbabu/ai-trader
bench --site aitrader.local install-app ai_trader
```

Then open **Trading Settings**, **Risk Profile** and **Trade Signal** from the awesome bar.

## IB Gateway

1. In IBKR Client Portal, create the paper trading account and share market data with it.
2. Install IB Gateway, log in with your **paper** username, and under Configure > Settings > API:
   enable socket clients, port `4002`, allow localhost, tick Read-Only API.
3. In Trading Settings, click IBKR > Test Connection, then Sync Account, then Download History.
   History runs on the `long` queue, so a bench worker must be running.

Bars are saved as Parquet under `sites/<site>/private/ai_trader/bars/`.

## Safety rules built in

| Guard | Where |
| --- | --- |
| Paper mode refuses live ports 4001 and 7496 | `engine/settings.py`, Trading Settings validation |
| Live mode needs Live selected plus an exact confirmation phrase | same |
| Paper mode disconnects if the Gateway is logged in to a non-paper account (ids not starting with `DU`) | `engine/broker/connection.py` |
| Connections are read-only by default | Trading Settings |
| Risk limits have sanity bounds and a drawdown halt | `engine/risk/`, Risk Profile |
| The risk engine may not import AI code, the API layer or frappe (enforced by a test) | `tests/test_risk_isolation.py` |

## Layout

```
ai_trader/
  engine/          pure Python, no frappe: settings guard, instruments, IBKR connection,
                   backfill + Parquet/DuckDB store, risk limits, sizer, gate
  trading.py       builds engine objects from DocTypes
  api.py           whitelisted IBKR calls and the backfill job
  install.py       creates default instruments and settings
  ai_trader/doctype/  Trading Settings, Risk Profile, Trading Instrument,
                      Trading Strategy (+ Strategy Instrument), Trade Signal
tests/             plain pytest for the engine and app structure
```

Run the engine tests without a site: `pip install pytest && PYTHONPATH=. pytest -q`

## Next milestones

Backtester with costs and walk-forward, strategy families, AI strategy designer that fills
Trading Strategy, AI analyst that proposes Trade Signals, then the paper order loop.

## Notes

- Continuous futures only allow a request ending now, so hourly futures history is one chunk
  (about 1 month). Daily covers the full period.
- Until order placement exists, Approved signals count as open positions for the risk gate.
