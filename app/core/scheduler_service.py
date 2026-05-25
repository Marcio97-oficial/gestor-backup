from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path

from app.utils.constants import WEEKDAY_MAP


@dataclass(slots=True)
class SchedulerCommandResult:
    success: bool
    command: str
    output: str


class SchedulerService:
    def _run(self, command: list[str]) -> SchedulerCommandResult:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        output = "\n".join(
            text for text in (completed.stdout.strip(), completed.stderr.strip()) if text
        )
        return SchedulerCommandResult(
            success=completed.returncode == 0,
            command=" ".join(command),
            output=output or "Comando executado sem saída.",
        )

    def create_daily_schedule(self, task_name: str, batch_path: Path, start_time: str) -> SchedulerCommandResult:
        return self._run(
            [
                "schtasks",
                "/create",
                "/tn",
                task_name,
                "/tr",
                str(batch_path),
                "/sc",
                "daily",
                "/st",
                start_time,
                "/f",
            ]
        )

    def create_weekly_schedule(
        self,
        task_name: str,
        batch_path: Path,
        weekday_ptbr: str,
        start_time: str,
    ) -> SchedulerCommandResult:
        weekday = WEEKDAY_MAP.get(weekday_ptbr.upper(), "SUN")
        return self._run(
            [
                "schtasks",
                "/create",
                "/tn",
                task_name,
                "/tr",
                str(batch_path),
                "/sc",
                "weekly",
                "/d",
                weekday,
                "/st",
                start_time,
                "/f",
            ]
        )

    def delete_schedule(self, task_name: str) -> SchedulerCommandResult:
        return self._run(["schtasks", "/delete", "/tn", task_name, "/f"])

    def query_schedule(self, task_name: str) -> SchedulerCommandResult:
        return self._run(["schtasks", "/query", "/tn", task_name])
