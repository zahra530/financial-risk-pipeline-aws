"""Glue stage: validate the schema, clean the columns, write the curated table."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

REQUIRED = ["LIMIT_BAL", "AGE", "BILL_AMT1", "PAY_AMT1", "default payment next month"]
RENAME = {"default payment next month": "defaulted"}


class SchemaError(ValueError):
    """Raised when the source file does not look like the table we expect."""


def validate(frame: pd.DataFrame) -> None:
    missing = [column for column in REQUIRED if column not in frame.columns]
    if missing:
        raise SchemaError(f"missing columns: {missing}")
    if not frame["default payment next month"].isin([0, 1]).all():
        raise SchemaError("default flag must be 0 or 1")
    if (frame["LIMIT_BAL"] <= 0).any():
        raise SchemaError("credit limits must be positive")
    if not frame["AGE"].between(18, 100).all():
        raise SchemaError("ages outside 18-100 suggest a bad load")
    # Bill amounts may be negative: that is a credit balance, not an error.


def clean(frame: pd.DataFrame) -> pd.DataFrame:
    out = frame.rename(columns=RENAME).copy()
    out = out.drop(columns=[c for c in ["ID"] if c in out.columns])
    out["exposure"] = out["BILL_AMT1"].clip(lower=0)
    out["credit_utilisation"] = (out["exposure"] / out["LIMIT_BAL"]).clip(0, 1)
    return out


def curate(frame: pd.DataFrame, curated_dir: Path) -> Path:
    validate(frame)
    cleaned = clean(frame)
    curated_dir.mkdir(parents=True, exist_ok=True)
    target = curated_dir / "credit_default.csv"
    cleaned.to_csv(target, index=False)
    return target
