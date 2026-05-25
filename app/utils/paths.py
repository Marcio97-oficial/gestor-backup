from __future__ import annotations

import sys
from pathlib import Path


def get_app_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


APP_ROOT = get_app_root()
APP_DIR = APP_ROOT / "app"
DATA_DIR = APP_ROOT / "data"
LOGS_DIR = APP_ROOT / "logs"
SCRIPTS_DIR = APP_ROOT / "scripts"
DATABASE_PATH = DATA_DIR / "backup_manager.db"
APP_LOG_PATH = LOGS_DIR / "application.log"
DAILY_SCRIPT_PATH = SCRIPTS_DIR / "backup_diario.bat"
WEEKLY_SCRIPT_PATH = SCRIPTS_DIR / "backup_semanal_dropbox.bat"


def ensure_runtime_directories() -> None:
    for path in (DATA_DIR, LOGS_DIR, SCRIPTS_DIR):
        path.mkdir(parents=True, exist_ok=True)
