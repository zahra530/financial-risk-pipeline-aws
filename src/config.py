"""Where the pipeline reads and writes.

On AWS these are the S3 landing and curated prefixes and the Athena database.
Locally they are directories and a SQLite file, so the same code runs without
an account.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Config:
    landing: Path = Path("data/landing")
    curated: Path = Path("data/curated")
    database: Path = Path("data/risk.db")
    bucket: str = "risk-pipeline"
    landing_prefix: str = "landing/credit_default/"
    curated_prefix: str = "curated/credit_default/"
    athena_database: str = "risk"


CONFIG = Config()
