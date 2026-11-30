"""Local bar store: one Parquet file per instrument and bar size, queried with DuckDB."""
from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

BAR_COLUMNS = ["date", "open", "high", "low", "close", "volume"]


def _slug(bar_size: str) -> str:
    return bar_size.replace(" ", "")


class BarStore:
    def __init__(self, root: Path):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def path(self, key: str, bar_size: str) -> Path:
        return self.root / f"{key}_{_slug(bar_size)}.parquet"

    def read(self, key: str, bar_size: str) -> pd.DataFrame:
        p = self.path(key, bar_size)
        if not p.exists():
            return pd.DataFrame(columns=BAR_COLUMNS)
        return pd.read_parquet(p)

    def write(self, key: str, bar_size: str, bars: pd.DataFrame) -> int:
        """Merge new bars with what is stored, dropping duplicates. Returns total rows."""
        if bars is None or bars.empty:
            return len(self.read(key, bar_size))
        new = bars[BAR_COLUMNS].copy()
        new["date"] = pd.to_datetime(new["date"], utc=True)
        old = self.read(key, bar_size)
        merged = pd.concat([old, new], ignore_index=True) if not old.empty else new
        merged["date"] = pd.to_datetime(merged["date"], utc=True)
        merged = (merged.drop_duplicates(subset="date", keep="last")
                        .sort_values("date").reset_index(drop=True))
        merged.to_parquet(self.path(key, bar_size), index=False)
        return len(merged)

    def summary(self) -> list[dict]:
        """One row per stored file: key, bar size, rows, first and last bar."""
        out = []
        for p in sorted(self.root.glob("*.parquet")):
            key, size = p.stem.split("_", 1)
            df = pd.read_parquet(p, columns=["date"])
            out.append({"key": key, "bar_size": size, "rows": len(df),
                        "first": str(df["date"].min()) if len(df) else None,
                        "last": str(df["date"].max()) if len(df) else None})
        return out

    def query(self, sql: str) -> pd.DataFrame:
        """Run SQL over all stored bars, exposed as the view `bars` with extra
        columns `key` and `bar_size` taken from the file name."""
        if not list(self.root.glob("*.parquet")):
            raise FileNotFoundError("No bars stored yet. Run the backfill first.")
        con = duckdb.connect()
        pattern = str(self.root / "*.parquet")
        con.execute(f"""
            CREATE VIEW bars AS
            SELECT *,
                   split_part(regexp_extract(filename, '[^/]+$'), '_', 1) AS key,
                   replace(split_part(regexp_extract(filename, '[^/]+$'), '_', 2), '.parquet', '') AS bar_size
            FROM read_parquet('{pattern}', filename = true)
        """)
        return con.execute(sql).df()
