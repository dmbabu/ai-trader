"""Runtime settings from environment variables (and config/settings.env)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = ROOT / "config"

PAPER_PORTS = {4002, 7497}
LIVE_PORTS = {4001, 7496}
LIVE_CONFIRM_PHRASE = "I understand real money is at risk"


class SafetyError(RuntimeError):
    """Raised when a setting would expose real money without explicit consent."""


@dataclass(frozen=True)
class Settings:
    host: str
    port: int
    client_id: int
    mode: str  # "paper" or "live"
    data_dir: Path

    @property
    def is_live(self) -> bool:
        return self.mode == "live"


def load_settings(env: dict[str, str] | None = None) -> Settings:
    if env is None:
        load_dotenv(CONFIG_DIR / "settings.env")
        env = dict(os.environ)

    mode = env.get("TRADER_MODE", "paper").strip().lower()
    port = int(env.get("IB_PORT", "4002"))
    settings = Settings(
        host=env.get("IB_HOST", "127.0.0.1"),
        port=port,
        client_id=int(env.get("IB_CLIENT_ID", "17")),
        mode=mode,
        data_dir=(ROOT / env.get("DATA_DIR", "data")).resolve(),
    )
    check_mode(settings, env.get("TRADER_LIVE_CONFIRM", ""))
    return settings


def check_mode(settings: Settings, live_confirm: str) -> None:
    """Refuse any combination that could reach a live account by accident."""
    if settings.mode not in {"paper", "live"}:
        raise SafetyError(f"TRADER_MODE must be 'paper' or 'live', got {settings.mode!r}")
    if settings.mode == "paper" and settings.port in LIVE_PORTS:
        raise SafetyError(
            f"Port {settings.port} is a live trading port but TRADER_MODE is paper. "
            f"Use 4002 (Gateway) or 7497 (TWS) for paper."
        )
    if settings.mode == "live":
        if live_confirm.strip() != LIVE_CONFIRM_PHRASE:
            raise SafetyError(
                "Live mode needs TRADER_LIVE_CONFIRM set to the exact phrase: "
                f"{LIVE_CONFIRM_PHRASE!r}"
            )
        if settings.port in PAPER_PORTS:
            raise SafetyError(f"Port {settings.port} is a paper port but TRADER_MODE is live.")
