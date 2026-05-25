from __future__ import annotations

import re
from pathlib import Path

from app.utils.constants import STATUS_ERROR, STATUS_OK, STATUS_RUNNING, STATUS_WARNING


class LogParser:
    FILE_SUMMARY_REGEX = re.compile(
        r"^\s*Files\s*:\s*(?P<total>\d+)\s+(?P<copied>\d+)\s+(?P<skipped>\d+)\s+(?P<mismatch>\d+)\s+(?P<failed>\d+)\s+(?P<extras>\d+)",
        re.IGNORECASE,
    )

    @staticmethod
    def parse_exit_code(exit_code: int | None) -> dict[str, str | int]:
        if exit_code is None:
            return {"status": STATUS_RUNNING, "message": "Backup em andamento"}
        if exit_code == 0:
            return {"status": STATUS_OK, "message": "Nenhum arquivo precisou ser copiado"}
        if exit_code == 1:
            return {"status": STATUS_OK, "message": "Arquivos copiados com sucesso"}
        if exit_code in (2, 3):
            return {"status": STATUS_WARNING, "message": "Arquivos extras detectados no destino"}
        if exit_code >= 8:
            return {"status": STATUS_ERROR, "message": "Falha crítica durante o Robocopy"}
        return {"status": STATUS_WARNING, "message": "Backup concluído com alertas"}

    def parse_log(self, log_path: str | Path) -> dict[str, int]:
        parsed = {"arquivos_copiados": 0, "arquivos_ignorados": 0, "falhas": 0}
        path = Path(log_path)
        if not path.exists():
            return parsed
        try:
            with path.open("r", encoding="utf-8", errors="ignore") as file_handle:
                for line in file_handle:
                    match = self.FILE_SUMMARY_REGEX.search(line)
                    if match:
                        parsed["arquivos_copiados"] = int(match.group("copied"))
                        parsed["arquivos_ignorados"] = int(match.group("skipped"))
                        parsed["falhas"] = int(match.group("failed"))
        except OSError:
            return parsed
        return parsed
