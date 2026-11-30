"""Download history for the configured instruments into data/bars/*.parquet.

    python scripts/backfill.py                  # everything in config/instruments.yaml
    python scripts/backfill.py EURUSD MGC       # only these keys
"""
import argparse
import asyncio
import logging

from trader.broker.connection import connect
from trader.data.backfill import backfill_instrument
from trader.data.store import BarStore
from trader.instruments import load_backfill_specs, load_instruments
from trader.settings import load_settings


async def main(keys: list[str], pacing: float) -> None:
    settings = load_settings()
    instruments = load_instruments()
    specs = load_backfill_specs()
    unknown = set(keys) - set(instruments)
    if unknown:
        raise SystemExit(f"Unknown instrument keys: {sorted(unknown)}")
    selected = [instruments[k] for k in (keys or instruments)]

    store = BarStore(settings.data_dir)
    ib = await connect(settings, readonly=True)
    try:
        for inst in selected:
            for spec in specs:
                await backfill_instrument(ib, store, inst, spec, pacing_seconds=pacing)
    finally:
        ib.disconnect()
    print(f"Done. Bars are in {store.root}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    p = argparse.ArgumentParser()
    p.add_argument("keys", nargs="*", help="instrument keys, default all")
    p.add_argument("--pacing", type=float, default=10.0, help="seconds between requests")
    args = p.parse_args()
    asyncio.run(main(args.keys, args.pacing))
