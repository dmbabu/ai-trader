"""Connect to IB Gateway / TWS with a paper-only guard.

The connection is read-only unless explicitly requested, and in paper mode
every managed account must be a paper account (IBKR paper ids start with "DU").
"""
from __future__ import annotations

import logging

from ib_async import IB

from ai_trader.engine.settings import SafetyError, Settings

log = logging.getLogger(__name__)

PAPER_ACCOUNT_PREFIX = "DU"


def verify_accounts(settings: Settings, accounts: list[str]) -> None:
    if not accounts:
        raise SafetyError("Gateway reported no managed accounts.")
    if not settings.is_live:
        live = [a for a in accounts if not a.startswith(PAPER_ACCOUNT_PREFIX)]
        if live:
            raise SafetyError(
                f"Paper mode, but the Gateway is logged in to non-paper account(s) {live}. "
                "Log in to IB Gateway with your paper username."
            )


async def connect(settings: Settings, readonly: bool = True, timeout: float = 15) -> IB:
    ib = IB()
    await ib.connectAsync(
        settings.host, settings.port, clientId=settings.client_id,
        readonly=readonly, timeout=timeout,
    )
    try:
        verify_accounts(settings, ib.managedAccounts())
    except SafetyError:
        ib.disconnect()
        raise
    log.info("Connected to %s:%s as %s (%s, readonly=%s)",
             settings.host, settings.port, ib.managedAccounts(), settings.mode, readonly)
    return ib
