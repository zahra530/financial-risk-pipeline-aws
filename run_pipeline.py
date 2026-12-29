"""Run the pipeline end to end on the public UCI credit default dataset.

    python3 run_pipeline.py

Land the raw file, validate and clean it, load it into SQLite (the local stand-in
for Athena), then run the risk queries: default rate by segment, portfolio
expected loss, and a historical Value at Risk on the loss distribution.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

from src.config import CONFIG
from src.ingest import land
from src.transform import curate

RAW = Path("data/raw/credit_default.csv")
LGD = 0.45          # loss given default: an assumption, not a measurement
CONFIDENCE = 0.99


def load(curated: Path, database: Path) -> sqlite3.Connection:
    database.parent.mkdir(parents=True, exist_ok=True)
    frame = pd.read_csv(curated)
    connection = sqlite3.connect(database)
    frame.to_sql("credit_default", connection, if_exists="replace", index=False)
    return connection


def main() -> None:
    landed = land(RAW, CONFIG.landing)
    print(f"landed  {landed}")
    curated = curate(pd.read_csv(landed), CONFIG.curated)
    print(f"curated {curated}")

    connection = load(curated, CONFIG.database)

    print("\nDefault rate by credit limit band")
    for band, rate, count in connection.execute(Path("sql/default_rate_by_band.sql").read_text()):
        print(f"  {band:12s} {rate:6.2f}%  of {count:,} clients")

    frame = pd.read_csv(curated)
    losses = frame["exposure"] * LGD * frame["defaulted"]
    print("\nPortfolio loss")
    print(f"  exposure        {frame['exposure'].sum():,.0f}")
    print(f"  expected loss   {losses.sum():,.0f}  (LGD assumed {LGD:.0%})")
    print(f"  {CONFIDENCE:.0%} percentile  {losses.quantile(CONFIDENCE):,.0f}  (single-client loss, realised defaults)")
    print("  Portfolio VaR needs a distribution over default counts, not a quantile of one client's loss; see the README.")
    connection.close()


if __name__ == "__main__":
    main()
