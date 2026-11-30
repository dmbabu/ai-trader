"""Connection settings and the paper/live guard."""
from __future__ import annotations

from dataclasses import dataclass

PAPER_PORTS = {4002, 7497}
LIVE_PORTS = {4001, 7496}
LIVE_CONFIRM_PHRASE = "I understand real money is at risk"


class SafetyError(RuntimeError):
    """Raised when a setting would expose real money without explicit consent."""


@dataclass(frozen=True)
class Settings:
    host: str = "127.0.0.1"
    port: int = 4002
    client_id: int = 17
    mode: str = "paper"  # "paper" or "live"

    @property
    def is_live(self) -> bool:
        return self.mode == "live"


def check_mode(settings: Settings, live_confirm: str = "") -> None:
    """Refuse any combination that could reach a live account by accident."""
    if settings.mode not in {"paper", "live"}:
        raise SafetyError(f"Trading mode must be 'paper' or 'live', got {settings.mode!r}")
    if settings.mode == "paper" and settings.port in LIVE_PORTS:
        raise SafetyError(
            f"Port {settings.port} is a live trading port but the mode is Paper. "
            "Use 4002 (IB Gateway) or 7497 (TWS) for paper."
        )
    if settings.mode == "live":
        if (live_confirm or "").strip() != LIVE_CONFIRM_PHRASE:
            raise SafetyError(f"Live mode needs the confirmation phrase: {LIVE_CONFIRM_PHRASE!r}")
        if settings.port in PAPER_PORTS:
            raise SafetyError(f"Port {settings.port} is a paper port but the mode is Live.")
