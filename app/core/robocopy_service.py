from __future__ import annotations

import subprocess
import threading
from dataclasses import dataclass
from pathlib import Path

from app.utils.constants import ROBOCOPY_BASE_FLAGS
from app.utils.helpers import ensure_parent


@dataclass(slots=True)
class RobocopyResult:
    exit_code: int
    command: str
    log_path: str


class RobocopyService:
    def __init__(self) -> None:
        self._process: subprocess.Popen[str] | None = None
        self._lock = threading.Lock()

    def is_running(self) -> bool:
        with self._lock:
            return self._process is not None and self._process.poll() is None

    def is_system_process_running(self) -> bool:
        try:
            completed = subprocess.run(
                ["tasklist", "/FI", "IMAGENAME eq robocopy.exe"],
                capture_output=True,
                text=True,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except OSError:
            return False
        output = f"{completed.stdout}\n{completed.stderr}".lower()
        return "robocopy.exe" in output

    def stop(self) -> bool:
        with self._lock:
            if self._process is None or self._process.poll() is not None:
                return False
            self._process.terminate()
            return True

    @staticmethod
    def _quote_argument(value: str) -> str:
        if value.startswith("/LOG+:"):
            log_target = value.split(":", 1)[1]
            return f'/LOG+:"{log_target}"'
        if " " in value:
            return f'"{value}"'
        return value

    def build_command(
        self,
        source: str,
        destination: str,
        log_path: Path,
        mirror_mode: bool = False,
    ) -> tuple[list[str], str]:
        ensure_parent(log_path)
        command = [
            "robocopy",
            source,
            destination,
            *ROBOCOPY_BASE_FLAGS,
            f"/LOG+:{log_path}",
        ]
        if mirror_mode:
            command.insert(3, "/MIR")
        command_string = " ".join([self._quote_argument(value) for value in command])
        return command, command_string

    def build_batch_content(
        self,
        source: str,
        destination: str,
        log_path: Path,
        mirror_mode: bool = False,
    ) -> str:
        flags = [*ROBOCOPY_BASE_FLAGS]
        if mirror_mode:
            flags.insert(0, "/MIR")
        log_dir = str(log_path.parent)
        log_prefix = log_path.stem.split("_")[0]
        flag_string = " ".join(flags)
        return "\n".join(
            [
                "@echo off",
                "setlocal EnableExtensions",
                "chcp 65001 >nul",
                f'set "SOURCE={source}"',
                f'set "DESTINATION={destination}"',
                f'set "LOG_DIR={log_dir}"',
                'if not exist "%LOG_DIR%" mkdir "%LOG_DIR%"',
                'for /f %%i in (\'powershell -NoProfile -Command "Get-Date -Format yyyyMMdd_HHmmss"\') do set "STAMP=%%i"',
                f'set "LOG_FILE=%LOG_DIR%\\{log_prefix}_%STAMP%.log"',
                "echo [%DATE% %TIME%] Iniciando rotina JF Backup Manager",
                f'robocopy "%SOURCE%" "%DESTINATION%" {flag_string} /LOG+:"%LOG_FILE%"',
                "exit /b %ERRORLEVEL%",
            ]
        )

    def write_batch_file(
        self,
        batch_path: Path,
        source: str,
        destination: str,
        log_path: Path,
        mirror_mode: bool = False,
    ) -> None:
        ensure_parent(batch_path)
        batch_path.write_text(
            self.build_batch_content(source, destination, log_path, mirror_mode),
            encoding="utf-8",
        )

    def run(
        self,
        source: str,
        destination: str,
        log_path: Path,
        mirror_mode: bool = False,
    ) -> RobocopyResult:
        command, command_string = self.build_command(source, destination, log_path, mirror_mode)
        with self._lock:
            self._process = subprocess.Popen(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            process = self._process

        if process.stdout:
            for _line in process.stdout:
                pass
        exit_code = process.wait()
        with self._lock:
            self._process = None
        return RobocopyResult(exit_code=exit_code, command=command_string, log_path=str(log_path))
