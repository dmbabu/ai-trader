from datetime import datetime, timezone

import pandas as pd

from ai_trader.engine.data.backfill import BackfillSpec, chunk_days, plan_chunks
from ai_trader.engine.data.store import BarStore
from ai_trader.engine.instruments import DEFAULT_INSTRUMENTS


def test_default_universe():
    keys = {i.key for i in DEFAULT_INSTRUMENTS}
    assert {"EURUSD", "MGC", "MES", "M6E", "AAPL"} <= keys and len(keys) == len(DEFAULT_INSTRUMENTS)


def test_chunk_plan():
    assert chunk_days("1 M") == 30 and chunk_days("1 Y") == 365
    now = datetime(2026, 11, 30, tzinfo=timezone.utc)
    ends = plan_chunks(BackfillSpec("1 hour", 1, "1 M"), now)
    assert len(ends) == 13 and ends[0] == now and ends[1] < ends[0]


def _bars(start, n):
    dates = pd.date_range(start, periods=n, freq="D", tz="UTC")
    return pd.DataFrame({"date": dates, "open": 1.0, "high": 1.0, "low": 1.0,
                         "close": range(n), "volume": 0})


def test_store_merges_and_dedupes(tmp_path):
    store = BarStore(tmp_path)
    assert store.write("EURUSD", "1 day", _bars("2026-01-01", 5)) == 5
    assert store.write("EURUSD", "1 day", _bars("2026-01-04", 5)) == 8  # 2 overlap
    df = store.read("EURUSD", "1 day")
    assert df["date"].is_monotonic_increasing and df["date"].is_unique


def test_store_query_and_summary(tmp_path):
    store = BarStore(tmp_path)
    store.write("EURUSD", "1 day", _bars("2026-01-01", 3))
    store.write("MGC", "1 day", _bars("2026-01-01", 4))
    out = store.query("SELECT key, count(*) AS n FROM bars GROUP BY key ORDER BY key")
    assert out.to_dict("records") == [{"key": "EURUSD", "n": 3}, {"key": "MGC", "n": 4}]
    assert [(s["key"], s["rows"]) for s in store.summary()] == [("EURUSD", 3), ("MGC", 4)]
