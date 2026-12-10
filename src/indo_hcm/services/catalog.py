"""Application facts the pages show: versions and database location."""

from __future__ import annotations

import indo_hcm
from indo_hcm.refdata.ch08_registry import REFDATA_VERSION as CH8_VERSION
from indo_hcm.refdata.registry import REFDATA_VERSION
from indo_hcm.storage.db import default_path


def about() -> dict[str, str]:
    return {"engine_version": indo_hcm.__version__, "data_version": REFDATA_VERSION, "data_version_ch8": CH8_VERSION,
            "db_path": default_path()}
