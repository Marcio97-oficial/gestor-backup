from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path
from typing import Any

from app.core.disk_service import DiskService
from app.core.log_parser import LogParser
from app.core.robocopy_service import RobocopyService
from app.core.scheduler_service import SchedulerService
from app.core.telegram_service import TelegramService
from app.core.validation_service import ValidationService
from app.database.repositories import AlertRepository, BackupExecutionRepository, ConfigRepository
from app.utils.constants import (
    APP_NAME,
    BACKUP_DAILY,
    BACKUP_WEEKLY,
    STATUS_ERROR,
    STATUS_LABELS,
    STATUS_NOT_CONFIGURED,
    STATUS_OK,
    STATUS_RUNNING,
    STATUS_WARNING,
)
from app.utils.helpers import export_rows_to_csv, format_duration, now_local
from app.utils.paths import DAILY_SCRIPT_PATH, LOGS_DIR, WEEKLY_SCRIPT_PATH


LOGGER = logging.getLogger(__name__)


class BackupService:
    def __init__(
        self,
        config_repository: ConfigRepository,
        execution_repository: BackupExecutionRepository,
        alert_repository: AlertRepository,
        robocopy_service: RobocopyService,
        scheduler_service: SchedulerService,
        telegram_service: TelegramService,
        disk_service: DiskService,
        validation_service: ValidationService,
        log_parser: LogParser,
    ) -> None:
        self.config_repository = config_repository
        self.execution_repository = execution_repository
        self.alert_repository = alert_repository
        self.robocopy_service = robocopy_service
        self.scheduler_service = scheduler_service
        self.telegram_service = telegram_service
        self.disk_service = disk_service
        self.validation_service = validation_service
        self.log_parser = log_parser

    def get_config(self) -> dict[str, Any]:
        config = self.config_repository.get()
        if not config.get("pasta_logs"):
            config["pasta_logs"] = str(LOGS_DIR)
        return config

    def reconcile_stale_executions(self) -> int:
        if self.robocopy_service.is_system_process_running():
            return 0
        stale_items = self.execution_repository.list_by_status(STATUS_RUNNING)
        updated = 0
        for execution in stale_items:
            started_at_raw = execution.get("data_inicio")
            try:
                started_at = datetime.fromisoformat(str(started_at_raw))
            except ValueError:
                started_at = now_local()
            ended_at = now_local()
            self.execution_repository.update(
                int(execution["id"]),
                {
                    "data_fim": ended_at.isoformat(timespec="seconds"),
                    "duracao": max(int((ended_at - started_at).total_seconds()), 0),
                    "status": "INTERROMPIDO",
                    "mensagem": "Execução anterior não foi finalizada corretamente e foi encerrada na inicialização do aplicativo.",
                },
            )
            updated += 1
        return updated

    def save_config(self, payload: dict[str, Any]) -> None:
        if not payload.get("pasta_logs"):
            payload["pasta_logs"] = str(LOGS_DIR)
        self.config_repository.update(payload)

    def _get_destination_for_type(self, config: dict[str, Any], backup_type: str) -> str:
        return config["destino_diario"] if backup_type == BACKUP_DAILY else config["destino_semanal"]

    def _build_log_path(self, config: dict[str, Any], backup_type: str) -> Path:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        logs_base = Path(config.get("pasta_logs") or LOGS_DIR)
        return logs_base / backup_type / f"{backup_type}_{stamp}.log"

    def _batch_path_for_type(self, backup_type: str) -> Path:
        return DAILY_SCRIPT_PATH if backup_type == BACKUP_DAILY else WEEKLY_SCRIPT_PATH

    def generate_backup_script(self, backup_type: str, config: dict[str, Any] | None = None) -> Path:
        config = config or self.get_config()
        log_path = self._build_log_path(config, backup_type)
        destination = self._get_destination_for_type(config, backup_type)
        batch_path = self._batch_path_for_type(backup_type)
        self.robocopy_service.write_batch_file(
            batch_path=batch_path,
            source=config.get("origem", ""),
            destination=destination,
            log_path=log_path,
            mirror_mode=bool(config.get("modo_espelho")),
        )
        return batch_path

    def generate_all_scripts(self, config: dict[str, Any] | None = None) -> list[Path]:
        config = config or self.get_config()
        return [
            self.generate_backup_script(BACKUP_DAILY, config),
            self.generate_backup_script(BACKUP_WEEKLY, config),
        ]

    def create_alert(self, alert_type: str, message: str, send_telegram: bool = False) -> dict[str, Any]:
        alert_id = self.alert_repository.create(
            {
                "data_hora": now_local().isoformat(timespec="seconds"),
                "tipo": alert_type,
                "mensagem": message,
                "enviado_telegram": 0,
                "status_envio": "PENDENTE",
            }
        )
        alert = {
            "id": alert_id,
            "tipo": alert_type,
            "mensagem": message,
        }
        if send_telegram:
            telegram_result = self.send_telegram_message(message)
            self.alert_repository.update(
                alert_id,
                {
                    "enviado_telegram": 1 if telegram_result["success"] else 0,
                    "status_envio": telegram_result["message"],
                },
            )
            alert["telegram"] = telegram_result
        return alert

    def send_telegram_message(self, message: str) -> dict[str, Any]:
        config = self.get_config()
        if not int(config.get("telegram_ativo", 0)):
            return {"success": False, "message": "Alertas Telegram desativados."}
        # TODO: substituir armazenamento simples do token por solução com criptografia local.
        result = self.telegram_service.send_message(
            config.get("telegram_token", ""),
            config.get("telegram_chat_id", ""),
            message,
        )
        return {"success": result.success, "message": result.message}

    def send_test_telegram(self) -> dict[str, Any]:
        message = f"{APP_NAME}\n\nMensagem de teste enviada com sucesso."
        return self.send_telegram_message(message)

    def run_backup(self, backup_type: str) -> dict[str, Any]:
        config = self.get_config()
        validation_errors = self.validation_service.validate_for_backup(
            config,
            backup_type,
            self.robocopy_service.is_running() or self.robocopy_service.is_system_process_running(),
        )
        if validation_errors:
            message = "\n".join(validation_errors)
            self.create_alert("validacao", message, send_telegram=True)
            return {"success": False, "message": message}

        started_at = now_local()
        log_path = self._build_log_path(config, backup_type)
        destination = self._get_destination_for_type(config, backup_type)
        start_message = (
            f"{APP_NAME}\n\nBackup {backup_type} iniciado.\n"
            f"Origem: {config.get('origem')}\nDestino: {destination}\n"
            f"Data: {started_at.strftime('%d/%m/%Y %H:%M')}"
        )
        self.send_telegram_message(start_message)

        execution_id = self.execution_repository.create(
            {
                "tipo_backup": backup_type,
                "data_inicio": started_at.isoformat(timespec="seconds"),
                "status": STATUS_RUNNING,
                "caminho_log": str(log_path),
                "comando_executado": "",
                "codigo_saida": None,
                "mensagem": "Backup em andamento",
            }
        )

        try:
            robocopy_result = self.robocopy_service.run(
                source=config.get("origem", ""),
                destination=destination,
                log_path=log_path,
                mirror_mode=bool(config.get("modo_espelho")),
            )
        except OSError as exc:
            LOGGER.exception("Erro ao executar o Robocopy")
            ended_at = now_local()
            message = f"Falha ao executar Robocopy: {exc}"
            self.execution_repository.update(
                execution_id,
                {
                    "data_fim": ended_at.isoformat(timespec="seconds"),
                    "duracao": int((ended_at - started_at).total_seconds()),
                    "status": STATUS_ERROR,
                    "falhas": 1,
                    "mensagem": message,
                },
            )
            self.create_alert("robocopy", message, send_telegram=True)
            return {"success": False, "message": message}
        except Exception as exc:
            LOGGER.exception("Erro inesperado durante a execução do backup")
            ended_at = now_local()
            message = f"Erro inesperado durante o backup: {exc}"
            self.execution_repository.update(
                execution_id,
                {
                    "data_fim": ended_at.isoformat(timespec="seconds"),
                    "duracao": int((ended_at - started_at).total_seconds()),
                    "status": STATUS_ERROR,
                    "falhas": 1,
                    "mensagem": message,
                },
            )
            self.create_alert("backup", message, send_telegram=True)
            return {"success": False, "message": message}

        ended_at = now_local()
        summary = self.log_parser.parse_log(log_path)
        exit_result = self.log_parser.parse_exit_code(robocopy_result.exit_code)
        final_message = exit_result["message"]
        duration_seconds = int((ended_at - started_at).total_seconds())

        payload = {
            "data_fim": ended_at.isoformat(timespec="seconds"),
            "duracao": duration_seconds,
            "status": exit_result["status"],
            "arquivos_copiados": summary["arquivos_copiados"],
            "arquivos_ignorados": summary["arquivos_ignorados"],
            "falhas": summary["falhas"],
            "comando_executado": robocopy_result.command,
            "codigo_saida": robocopy_result.exit_code,
            "mensagem": str(final_message),
        }
        self.execution_repository.update(execution_id, payload)

        telegram_message = "\n".join(
            [
                APP_NAME,
                "",
                f"Backup {backup_type} concluído.",
                f"Origem: {config.get('origem')}",
                f"Destino: {destination}",
                f"Data: {ended_at.strftime('%d/%m/%Y %H:%M')}",
                f"Status: {STATUS_LABELS.get(payload['status'], payload['status'])}",
                f"Falhas: {payload['falhas']}",
                f"Duração: {format_duration(duration_seconds)}",
            ]
        )
        self.send_telegram_message(telegram_message)

        if payload["status"] != STATUS_OK:
            self.create_alert("backup", telegram_message, send_telegram=False)

        return {
            "success": payload["status"] != STATUS_ERROR,
            "message": str(final_message),
            "execution_id": execution_id,
            "status": payload["status"],
            "log_path": str(log_path),
        }

    def stop_current_backup(self) -> dict[str, Any]:
        stopped = self.robocopy_service.stop()
        if not stopped:
            return {"success": False, "message": "Nenhuma execução ativa para interromper."}
        self.create_alert("backup", "Execução atual interrompida manualmente.")
        return {"success": True, "message": "Solicitação de parada enviada ao Robocopy."}

    def get_dashboard_snapshot(self) -> dict[str, Any]:
        config = self.get_config()
        daily = self.execution_repository.last_by_type(BACKUP_DAILY)
        weekly = self.execution_repository.last_by_type(BACKUP_WEEKLY)

        disks: dict[str, dict[str, float] | None] = {}
        for key, path in {
            "origem": config.get("origem"),
            "destino_diario": config.get("destino_diario"),
            "destino_semanal": config.get("destino_semanal"),
        }.items():
            try:
                disks[key] = self.disk_service.get_usage(path) if path else None
            except OSError:
                disks[key] = None

        return {
            "config": config,
            "daily": daily,
            "weekly": weekly,
            "disks": disks,
            "is_running": self.robocopy_service.is_running(),
        }

    def list_history(self, limit: int = 100) -> list[dict[str, Any]]:
        return self.execution_repository.list_recent(limit)

    def list_alerts(self, limit: int = 100) -> list[dict[str, Any]]:
        return self.alert_repository.list_recent(limit)

    def get_logs_listing(self, limit: int = 200) -> list[dict[str, Any]]:
        config = self.get_config()
        log_root = Path(config.get("pasta_logs") or LOGS_DIR)
        if not log_root.exists():
            return []
        items: list[dict[str, Any]] = []
        for path in sorted(log_root.rglob("*.log"), key=lambda value: value.stat().st_mtime, reverse=True):
            items.append(
                {
                    "nome": path.name,
                    "caminho": str(path),
                    "alterado_em": datetime.fromtimestamp(path.stat().st_mtime).isoformat(timespec="seconds"),
                    "tamanho_kb": round(path.stat().st_size / 1024, 2),
                }
            )
            if len(items) >= limit:
                break
        return items

    def delete_old_logs(self) -> int:
        config = self.get_config()
        retention = int(config.get("retencao_logs_dias", 30))
        log_root = Path(config.get("pasta_logs") or LOGS_DIR)
        if not log_root.exists():
            return 0
        removed = 0
        threshold = now_local().timestamp() - (retention * 86400)
        for path in log_root.rglob("*.log"):
            if path.stat().st_mtime < threshold:
                path.unlink(missing_ok=True)
                removed += 1
        return removed

    def schedule_backups(self) -> list[dict[str, Any]]:
        config = self.get_config()
        validation_errors: list[str] = []
        validation_errors.extend(
            self.validation_service.validate_paths(
                config.get("origem", ""),
                config.get("destino_diario", ""),
                config.get("espaco_minimo_gb", 0),
            )
        )
        validation_errors.extend(
            self.validation_service.validate_paths(
                config.get("origem", ""),
                config.get("destino_semanal", ""),
                config.get("espaco_minimo_gb", 0),
            )
        )
        if validation_errors:
            message = "\n".join(dict.fromkeys(validation_errors))
            self.create_alert("agendamento", message, send_telegram=True)
            return [{"success": False, "command": "Validação de agendamento", "output": message}]
        generated_scripts = self.generate_all_scripts(config)
        results = [
            self.scheduler_service.create_daily_schedule(
                "JF Backup Diario",
                generated_scripts[0],
                config.get("horario_diario", "19:00"),
            ),
            self.scheduler_service.create_weekly_schedule(
                "JF Backup Semanal Dropbox",
                generated_scripts[1],
                config.get("dia_semana", "DOM"),
                config.get("horario_semanal", "09:00"),
            ),
        ]
        payload: list[dict[str, Any]] = []
        for result in results:
            payload.append(
                {
                    "success": result.success,
                    "command": result.command,
                    "output": result.output,
                }
            )
            if not result.success:
                self.create_alert("agendamento", result.output, send_telegram=True)
        return payload

    def remove_schedules(self) -> list[dict[str, Any]]:
        results = [
            self.scheduler_service.delete_schedule("JF Backup Diario"),
            self.scheduler_service.delete_schedule("JF Backup Semanal Dropbox"),
        ]
        return [
            {"success": item.success, "command": item.command, "output": item.output}
            for item in results
        ]

    def get_schedule_status(self) -> list[dict[str, Any]]:
        results = [
            self.scheduler_service.query_schedule("JF Backup Diario"),
            self.scheduler_service.query_schedule("JF Backup Semanal Dropbox"),
        ]
        return [
            {"success": item.success, "command": item.command, "output": item.output}
            for item in results
        ]

    def build_report(
        self,
        date_start: str | None = None,
        date_end: str | None = None,
        backup_type: str | None = None,
        status: str | None = None,
    ) -> dict[str, Any]:
        rows = self.execution_repository.filtered(date_start, date_end, backup_type, status)
        total = len(rows)
        total_success = len([row for row in rows if row["status"] == STATUS_OK])
        total_failures = len([row for row in rows if row["status"] == STATUS_ERROR])
        average_duration = int(sum(row.get("duracao") or 0 for row in rows) / total) if total else 0
        return {
            "rows": rows,
            "summary": {
                "total_execucoes": total,
                "total_sucessos": total_success,
                "total_falhas": total_failures,
                "ultima_execucao": rows[0]["data_inicio"] if rows else None,
                "tempo_medio_execucao": format_duration(average_duration),
            },
        }

    def export_report_csv(
        self,
        output_path: Path,
        date_start: str | None = None,
        date_end: str | None = None,
        backup_type: str | None = None,
        status: str | None = None,
    ) -> Path:
        report = self.build_report(date_start, date_end, backup_type, status)
        rows = report["rows"]
        export_rows_to_csv(
            output_path,
            headers=[
                "ID",
                "Tipo Backup",
                "Inicio",
                "Fim",
                "Duracao (s)",
                "Status",
                "Copiados",
                "Ignorados",
                "Falhas",
                "Log",
            ],
            rows=[
                [
                    row["id"],
                    row["tipo_backup"],
                    row["data_inicio"],
                    row["data_fim"],
                    row["duracao"],
                    row["status"],
                    row["arquivos_copiados"],
                    row["arquivos_ignorados"],
                    row["falhas"],
                    row["caminho_log"],
                ]
                for row in rows
            ],
        )
        return output_path

    def get_last_log_path(self, backup_type: str | None = None) -> str | None:
        execution = (
            self.execution_repository.last_by_type(backup_type)
            if backup_type
            else next(iter(self.execution_repository.list_recent(1)), None)
        )
        if execution is None:
            return None
        return execution.get("caminho_log")

    def get_last_status_label(self, backup_type: str) -> str:
        execution = self.execution_repository.last_by_type(backup_type)
        if execution is None:
            return STATUS_LABELS[STATUS_NOT_CONFIGURED]
        return STATUS_LABELS.get(execution["status"], execution["status"])
