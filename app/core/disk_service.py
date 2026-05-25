from __future__ import annotations

import shutil
from pathlib import Path


class DiskService:
    @staticmethod
    def get_usage(path: str | Path) -> dict[str, float]:
        usage = shutil.disk_usage(str(path))
        gb = 1024 ** 3
        return {
            "total_gb": usage.total / gb,
            "used_gb": usage.used / gb,
            "free_gb": usage.free / gb,
        }
