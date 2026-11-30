"""Check the plumbing: connect to the paper Gateway, show the account, pull a few bars.

    python scripts/connect_check.py
"""
import asyncio
import logging

from ib_async import Forex, util

from trader.broker.connection import connect
from trader.settings import load_settings


async def main() -> None:
    settings = load_settings()
    ib = await connect(settings, readonly=True)
    try:
        print(f"Connected in {settings.mode} mode. Accounts: {ib.managedAccounts()}")
        summary = await ib.accountSummaryAsync()
        wanted = {"NetLiquidation", "AvailableFunds", "BuyingPower", "GrossPositionValue"}
        for row in summary:
            if row.tag in wanted:
                print(f"  {row.tag:20} {row.value:>15} {row.currency}")

        contract = Forex("EURUSD")
        await ib.qualifyContractsAsync(contract)
        bars = await ib.reqHistoricalDataAsync(
            contract, endDateTime="", durationStr="1 D", barSizeSetting="1 hour",
            whatToShow="MIDPOINT", useRTH=False, formatDate=2,
        )
        df = util.df(bars)
        print(f"\nEUR.USD last day, {len(df)} hourly bars:")
        print(df.tail(5).to_string(index=False) if df is not None else "  none returned")
    finally:
        ib.disconnect()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    asyncio.run(main())
