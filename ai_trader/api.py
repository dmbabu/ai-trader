"""IBKR jobs: connection check, account sync, historical backfill.

These run synchronously for short calls and as background jobs for backfill.
Every connection is read-only and goes through the paper-only guard.
"""
from __future__ import annotations

import asyncio
import logging

import frappe
from frappe.utils import now_datetime

from ai_trader.engine.broker.connection import connect
from ai_trader.engine.data.backfill import BackfillSpec, backfill_instrument
from ai_trader.engine.data.store import BarStore
from ai_trader.engine.settings import SafetyError
from ai_trader.trading import bars_dir, get_instruments, get_settings

log = logging.getLogger(__name__)


def _read_only() -> bool:
    return bool(frappe.db.get_single_value("Trading Settings", "read_only_api"))


def _run(coro):
    try:
        return asyncio.run(coro)
    except SafetyError as e:
        frappe.throw(str(e), title="Safety check")
    except (ConnectionRefusedError, OSError, TimeoutError, asyncio.TimeoutError) as e:
        s = get_settings()
        frappe.throw(f"Could not reach IB Gateway at {s.host}:{s.port}. Is it running and logged in? ({e})",
                     title="IB Gateway not reachable")


@frappe.whitelist()
def connection_check() -> dict:
    frappe.only_for("System Manager")
    settings = get_settings()

    async def go():
        ib = await connect(settings, readonly=_read_only())
        try:
            rows = await ib.accountSummaryAsync()
            wanted = {"NetLiquidation", "AvailableFunds", "BuyingPower", "GrossPositionValue"}
            return {
                "mode": settings.mode,
                "accounts": ib.managedAccounts(),
                "summary": [{"tag": r.tag, "value": r.value, "currency": r.currency}
                            for r in rows if r.tag in wanted],
            }
        finally:
            ib.disconnect()

    return _run(go())


@frappe.whitelist()
def sync_account() -> dict:
    """Pull net liquidation into Trading Settings; track day start and peak equity."""
    frappe.only_for("System Manager")
    settings = get_settings()

    async def go():
        ib = await connect(settings, readonly=_read_only())
        try:
            rows = await ib.accountSummaryAsync()
            nl = [r for r in rows if r.tag == "NetLiquidation"]
            if not nl:
                frappe.throw("IBKR returned no NetLiquidation value.")
            return ib.managedAccounts()[0], float(nl[0].value), nl[0].currency
        finally:
            ib.disconnect()

    account, equity, currency = _run(go())
    ts = frappe.get_doc("Trading Settings")
    now = now_datetime()
    new_day = not ts.last_synced or frappe.utils.get_datetime(ts.last_synced).date() != now.date()
    values = {
        "account_id": account,
        "net_liquidation": equity,
        "peak_equity": max(float(ts.peak_equity or 0), equity),
        "last_synced": now,
    }
    if new_day or not ts.day_start_equity:
        values["day_start_equity"] = equity
    frappe.db.set_single_value("Trading Settings", values)
    frappe.clear_document_cache("Trading Settings", "Trading Settings")
    return {"account": account, "net_liquidation": equity, "currency": currency}


@frappe.whitelist()
def start_backfill(keys: str | list | None = None) -> str:
    frappe.only_for("System Manager")
    if isinstance(keys, str):
        keys = frappe.parse_json(keys) if keys.startswith("[") else [k.strip() for k in keys.split(",") if k.strip()]
    get_settings()  # fail fast on the safety check before queueing
    job = frappe.enqueue("ai_trader.api.run_backfill", queue="long", timeout=4 * 3600,
                         keys=keys or None, job_id="ai_trader_backfill", deduplicate=True)
    return getattr(job, "id", "queued") if job else "already running"


def run_backfill(keys: list[str] | None = None) -> None:
    settings = get_settings()
    ts = frappe.get_cached_doc("Trading Settings")
    instruments = get_instruments()
    selected = [instruments[k] for k in (keys or instruments) if k in instruments]
    specs = [BackfillSpec("1 day", int(ts.daily_years or 5), "1 Y"),
             BackfillSpec("1 hour", int(ts.hourly_years or 1), "1 M")]
    store = BarStore(bars_dir())
    pacing = float(ts.pacing_seconds or 10)

    async def go():
        ib = await connect(settings, readonly=True)
        try:
            for inst in selected:
                for spec in specs:
                    try:
                        await backfill_instrument(ib, store, inst, spec, pacing_seconds=pacing)
                    except Exception:
                        frappe.log_error(f"Backfill failed for {inst.key} {spec.bar_size}")
        finally:
            ib.disconnect()

    _run(go())
    frappe.publish_realtime("msgprint", {"message": f"Backfill finished for {len(selected)} instruments",
                                         "title": "AI Trader"}, user=frappe.session.user)


@frappe.whitelist()
def bar_summary() -> list[dict]:
    frappe.only_for("System Manager")
    return BarStore(bars_dir()).summary()
