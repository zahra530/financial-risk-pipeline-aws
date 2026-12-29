"""Landing stage: get the source file into the pipeline, unchanged."""

from __future__ import annotations

import shutil
from pathlib import Path


def land(source: Path, landing_dir: Path) -> Path:
    """Copy the raw file into the landing directory untouched.

    On AWS this step is an upload to the landing prefix of the bucket. Keeping
    the raw bytes is the point: every later table can be rebuilt from it.
    """
    landing_dir.mkdir(parents=True, exist_ok=True)
    target = landing_dir / source.name
    shutil.copy2(source, target)
    return target
