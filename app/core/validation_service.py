from __future__ import annotations

import tempfile
from pathlib import Path

from app.core.disk_service import DiskService
from app.utils.constants import BACKUP_DAILY, BACKUP_WEEKLY


class ValidationService:
    def __init__(self, disk_service: DiskService) -> None:
        self.disk_service = disk_service

    def validate_paths(self, origem: str, destino: str, espaco_minimo_gb: int | float) -> list[str]:
        errors: list[str] = []
        origem_path = Path(origem) if origem else None
        destino_path = Path(destino) if destino else None

        if not origem or not origem_path or not origem_path.exists():
            errors.append("A origem configurada não existe.")
        elif not origem_path.is_dir():
            errors.append("A origem configurada não é uma pasta válida.")

        if not destino or not destino_path or not destino_path.exists():
            errors.append("O destino configurado não existe.")
        elif not destino_path.is_dir():
            errors.append("O destino configurado não é uma pasta válida.")

        if errors:
            return errors

        try:
            next(origem_path.iterdir(), None)
        except PermissionError:
            errors.append("Sem permissão de leitura na origem.")
        except OSError as exc:
            errors.append(f"Não foi possível acessar a origem: {exc}")

        try:
            with tempfile.NamedTemporaryFile(dir=destino_path, delete=True):
                pass
        except PermissionError:
            errors.append("Sem permissão de escrita no destino.")
        except OSError as exc:
            errors.append(f"Não foi possível gravar no destino: {exc}")

        try:
            usage = self.disk_service.get_usage(destino_path)
            if usage["free_gb"] < float(espaco_minimo_gb):
                errors.append(
                    f"Espaço livre insuficiente no destino. Livre: {usage['free_gb']:.2f} GB."
                )
        except OSError as exc:
            errors.append(f"Não foi possível consultar espaço livre do destino: {exc}")

        return errors

    def validate_for_backup(self, config: dict, backup_type: str, backup_running: bool) -> list[str]:
        if backup_running:
            return [
                "Já existe uma rotina de backup em andamento. Aguarde a finalização antes de iniciar outra."
            ]
        origem = config.get("origem", "")
        destino = (
            config.get("destino_diario", "")
            if backup_type == BACKUP_DAILY
            else config.get("destino_semanal", "")
        )
        espaco_minimo_gb = config.get("espaco_minimo_gb", 0)
        return self.validate_paths(origem, destino, espaco_minimo_gb)
