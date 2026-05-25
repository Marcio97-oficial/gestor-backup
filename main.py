from __future__ import annotations

import logging
import threading
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import customtkinter as ctk

from app.core.backup_service import BackupService
from app.core.disk_service import DiskService
from app.core.log_parser import LogParser
from app.core.robocopy_service import RobocopyService
from app.core.scheduler_service import SchedulerService
from app.core.telegram_service import TelegramService
from app.core.validation_service import ValidationService
from app.database.database import DatabaseManager
from app.database.repositories import AlertRepository, BackupExecutionRepository, ConfigRepository
from app.ui.backup_view import BackupView
from app.ui.dashboard import DashboardView
from app.ui.history_view import HistoryView
from app.ui.logs_view import LogsView
from app.ui.reports_view import ReportsView
from app.ui.schedule_view import ScheduleView
from app.ui.settings import SettingsView
from app.ui.telegram_view import TelegramView
from app.utils.constants import APP_NAME, APP_VERSION, BACKUP_DAILY, BACKUP_WEEKLY
from app.utils.helpers import open_in_explorer
from app.utils.paths import APP_LOG_PATH, DATABASE_PATH, LOGS_DIR, ensure_runtime_directories


def configure_logging() -> None:
    ensure_runtime_directories()
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        handlers=[
            logging.FileHandler(APP_LOG_PATH, encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )


class JFBackupManagerApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        configure_logging()
        ensure_runtime_directories()
        self.title(f"{APP_NAME} {APP_VERSION}")
        self.geometry("1480x920")
        self.minsize(1320, 820)

        ctk.set_default_color_theme("blue")
        self._configure_ttk_theme()

        database = DatabaseManager(DATABASE_PATH)
        config_repository = ConfigRepository(database)
        execution_repository = BackupExecutionRepository(database)
        alert_repository = AlertRepository(database)

        self.backup_service = BackupService(
            config_repository=config_repository,
            execution_repository=execution_repository,
            alert_repository=alert_repository,
            robocopy_service=RobocopyService(),
            scheduler_service=SchedulerService(),
            telegram_service=TelegramService(),
            disk_service=DiskService(),
            validation_service=ValidationService(DiskService()),
            log_parser=LogParser(),
        )

        self.current_view_name = "Dashboard"
        self.views: dict[str, ctk.CTkFrame] = {}

        config = self.backup_service.get_config()
        ctk.set_appearance_mode(config.get("tema_aparencia", "System"))
        reconciled = self.backup_service.reconcile_stale_executions()

        self._build_layout()
        self.refresh_views()
        if reconciled:
            self.after(
                250,
                lambda: self.notify_warning(
                    f"{reconciled} execução(ões) anterior(es) estavam com status preso em andamento e foram marcadas como interrompidas."
                ),
            )
        self.after(15000, self._auto_refresh)

    def _configure_ttk_theme(self) -> None:
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("Treeview", rowheight=28, font=("Segoe UI", 10))
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))

    def _build_layout(self) -> None:
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        sidebar = ctk.CTkFrame(self, width=260, corner_radius=0)
        sidebar.grid(row=0, column=0, sticky="nsw")
        sidebar.grid_rowconfigure(11, weight=1)

        ctk.CTkLabel(sidebar, text=APP_NAME, font=ctk.CTkFont(size=24, weight="bold")).grid(
            row=0, column=0, padx=20, pady=(24, 8), sticky="w"
        )
        ctk.CTkLabel(
            sidebar,
            text="Gestão de backups locais com Robocopy e Agendador do Windows.",
            wraplength=220,
            justify="left",
        ).grid(row=1, column=0, padx=20, pady=(0, 20), sticky="w")

        menu_items = [
            "Dashboard",
            "Backup Diário",
            "Backup Semanal",
            "Histórico",
            "Logs",
            "Agendamentos",
            "Telegram",
            "Relatórios",
            "Configurações",
        ]
        for index, item in enumerate(menu_items, start=2):
            ctk.CTkButton(
                sidebar,
                text=item,
                anchor="w",
                height=42,
                command=lambda name=item: self.show_view(name),
            ).grid(row=index, column=0, padx=16, pady=6, sticky="ew")

        self.theme_switch = ctk.CTkOptionMenu(
            sidebar,
            values=["System", "Light", "Dark"],
            command=self.change_theme,
        )
        self.theme_switch.grid(row=12, column=0, padx=16, pady=(10, 8), sticky="ew")
        self.theme_switch.set(self.backup_service.get_config().get("tema_aparencia", "System"))

        self.status_bar = ctk.CTkLabel(sidebar, text="Pronto", wraplength=220, justify="left")
        self.status_bar.grid(row=13, column=0, padx=16, pady=(0, 20), sticky="sw")

        self.content = ctk.CTkFrame(self, fg_color="transparent")
        self.content.grid(row=0, column=1, sticky="nsew")
        self.content.grid_rowconfigure(0, weight=1)
        self.content.grid_columnconfigure(0, weight=1)

        self.views = {
            "Dashboard": DashboardView(self.content, self),
            "Backup Diário": BackupView(self.content, self, BACKUP_DAILY, "Backup Diário", "destino_diario"),
            "Backup Semanal": BackupView(self.content, self, BACKUP_WEEKLY, "Backup Semanal Dropbox", "destino_semanal"),
            "Histórico": HistoryView(self.content, self),
            "Logs": LogsView(self.content, self),
            "Agendamentos": ScheduleView(self.content, self),
            "Telegram": TelegramView(self.content, self),
            "Relatórios": ReportsView(self.content, self),
            "Configurações": SettingsView(self.content, self),
        }
        for view in self.views.values():
            view.grid(row=0, column=0, sticky="nsew")
            view.grid_remove()
        self.show_view(self.current_view_name)

    def show_view(self, name: str) -> None:
        for view_name, view in self.views.items():
            if view_name == name:
                view.grid()
            else:
                view.grid_remove()
        self.current_view_name = name
        self.status_bar.configure(text=f"Tela atual: {name}")

    def refresh_views(self) -> None:
        snapshot = self.backup_service.get_dashboard_snapshot()
        config = snapshot["config"]
        report = self.backup_service.build_report()

        dashboard: DashboardView = self.views["Dashboard"]  # type: ignore[assignment]
        dashboard.refresh(snapshot, self.backup_service.list_alerts(10))

        daily_view: BackupView = self.views["Backup Diário"]  # type: ignore[assignment]
        weekly_view: BackupView = self.views["Backup Semanal"]  # type: ignore[assignment]
        daily_view.refresh(config, snapshot.get("daily"))
        weekly_view.refresh(config, snapshot.get("weekly"))

        history_view: HistoryView = self.views["Histórico"]  # type: ignore[assignment]
        history_view.refresh(self.backup_service.list_history(200))

        logs_view: LogsView = self.views["Logs"]  # type: ignore[assignment]
        logs_view.refresh(self.backup_service.get_logs_listing())

        telegram_view: TelegramView = self.views["Telegram"]  # type: ignore[assignment]
        telegram_view.set_values(config)

        reports_view: ReportsView = self.views["Relatórios"]  # type: ignore[assignment]
        reports_view.refresh(report)

        settings_view: SettingsView = self.views["Configurações"]  # type: ignore[assignment]
        settings_view.set_values(config)

        self.theme_switch.set(config.get("tema_aparencia", "System"))

    def _auto_refresh(self) -> None:
        self.refresh_views()
        self.after(15000, self._auto_refresh)

    def change_theme(self, theme: str) -> None:
        ctk.set_appearance_mode(theme)
        self.backup_service.save_config({"tema_aparencia": theme})

    def save_settings(self, payload: dict) -> None:
        try:
            self.backup_service.save_config(payload)
            self.backup_service.generate_all_scripts()
        except Exception as exc:
            self.notify_error(f"Falha ao salvar configurações: {exc}")
            return
        settings_view: SettingsView = self.views["Configurações"]  # type: ignore[assignment]
        settings_view.set_feedback("Configurações salvas e scripts .bat atualizados.", success=True)
        self.refresh_views()

    def validate_settings(self, payload: dict) -> None:
        errors = []
        errors.extend(
            self.backup_service.validation_service.validate_paths(
                payload.get("origem"),
                payload.get("destino_diario"),
                payload.get("espaco_minimo_gb", 0),
            )
        )
        errors.extend(
            self.backup_service.validation_service.validate_paths(
                payload.get("origem"),
                payload.get("destino_semanal"),
                payload.get("espaco_minimo_gb", 0),
            )
        )
        settings_view: SettingsView = self.views["Configurações"]  # type: ignore[assignment]
        if errors:
            settings_view.set_feedback("\n".join(dict.fromkeys(errors)), success=False)
            return
        settings_view.set_feedback("Validação concluída com sucesso para os dois destinos.", success=True)

    def test_settings_permissions(self, payload: dict) -> None:
        self.validate_settings(payload)

    def open_configured_folder(self, config_key: str) -> None:
        config = self.backup_service.get_config()
        path = config.get(config_key)
        if not path:
            self.notify_warning("Nenhum caminho configurado para abrir.")
            return
        self.open_file_path(path)

    def open_file_path(self, path: str) -> None:
        try:
            open_in_explorer(path)
        except OSError as exc:
            self.notify_error(f"Não foi possível abrir o caminho: {exc}")

    def execute_backup(self, backup_type: str) -> None:
        if self.backup_service.robocopy_service.is_running():
            self.notify_warning(
                "Já existe uma rotina de backup em andamento. Aguarde a finalização antes de iniciar outra."
            )
            return
        worker = threading.Thread(target=self._run_backup_worker, args=(backup_type,), daemon=True)
        worker.start()
        self.status_bar.configure(text=f"Executando backup {backup_type}...")

    def _run_backup_worker(self, backup_type: str) -> None:
        result = self.backup_service.run_backup(backup_type)
        self.after(0, lambda: self._handle_backup_result(result))

    def _handle_backup_result(self, result: dict) -> None:
        self.refresh_views()
        if result.get("status") == "ATENCAO":
            self.notify_warning(result.get("message", "Backup concluído com alertas."))
        elif result.get("success"):
            self.notify_info(result.get("message", "Backup concluído."))
        else:
            self.notify_error(result.get("message", "Falha ao executar backup."))
        self.status_bar.configure(text=result.get("message", "Pronto"))

    def stop_current_backup(self) -> None:
        result = self.backup_service.stop_current_backup()
        if result["success"]:
            self.notify_info(result["message"])
        else:
            self.notify_warning(result["message"])
        self.status_bar.configure(text=result["message"])

    def open_last_log(self, backup_type: str | None = None) -> None:
        path = self.backup_service.get_last_log_path(backup_type)
        if not path:
            self.notify_warning("Nenhum log disponível ainda.")
            return
        self.open_file_path(path)

    def send_status_telegram(self, backup_type: str | None = None) -> None:
        if backup_type is None:
            history = self.backup_service.list_history(1)
            execution = history[0] if history else None
        else:
            snapshot = self.backup_service.get_dashboard_snapshot()
            execution = snapshot.get("daily" if backup_type == BACKUP_DAILY else "weekly")
        if not execution:
            self.notify_warning("Nenhum histórico disponível para enviar.")
            return
        message = (
            f"{APP_NAME}\n\n"
            f"Status manual solicitado.\n"
            f"Tipo: {execution.get('tipo_backup')}\n"
            f"Status: {execution.get('status')}\n"
            f"Início: {execution.get('data_inicio')}\n"
            f"Falhas: {execution.get('falhas', 0)}"
        )
        result = self.backup_service.send_telegram_message(message)
        if result["success"]:
            self.notify_info(result["message"])
        else:
            self.notify_warning(result["message"])

    def save_telegram(self, payload: dict) -> None:
        self.backup_service.save_config(payload)
        telegram_view: TelegramView = self.views["Telegram"]  # type: ignore[assignment]
        telegram_view.set_feedback("Configurações do Telegram salvas.", success=True)
        self.refresh_views()

    def send_test_telegram(self) -> None:
        result = self.backup_service.send_test_telegram()
        telegram_view: TelegramView = self.views["Telegram"]  # type: ignore[assignment]
        telegram_view.set_feedback(result["message"], success=result["success"])
        if result["success"]:
            self.notify_info(result["message"])
        else:
            self.notify_warning(result["message"])

    def create_schedules(self) -> None:
        results = self.backup_service.schedule_backups()
        self._show_schedule_output(results)

    def remove_schedules(self) -> None:
        results = self.backup_service.remove_schedules()
        self._show_schedule_output(results)

    def check_schedules(self) -> None:
        results = self.backup_service.get_schedule_status()
        self._show_schedule_output(results)

    def generate_scripts_only(self) -> None:
        scripts = self.backup_service.generate_all_scripts()
        self._show_schedule_output(
            [
                {
                    "success": True,
                    "command": "Gerar scripts",
                    "output": "\n".join(str(path) for path in scripts),
                }
            ]
        )

    def _show_schedule_output(self, results: list[dict]) -> None:
        lines = []
        overall_success = True
        for result in results:
            overall_success = overall_success and result["success"]
            lines.extend(
                [
                    f"Comando: {result['command']}",
                    f"Sucesso: {'Sim' if result['success'] else 'Não'}",
                    f"Saída: {result['output']}",
                    "",
                ]
            )
        schedule_view: ScheduleView = self.views["Agendamentos"]  # type: ignore[assignment]
        schedule_view.set_output("\n".join(lines))
        if overall_success:
            self.notify_info("Operação de agendamento concluída.")
        else:
            self.notify_warning("Uma ou mais operações de agendamento retornaram alerta.")

    def cleanup_logs(self) -> None:
        removed = self.backup_service.delete_old_logs()
        self.refresh_views()
        self.notify_info(f"{removed} arquivo(s) de log removido(s) conforme retenção configurada.")

    def generate_report(self, filters: dict) -> None:
        report = self.backup_service.build_report(
            filters.get("date_start") or None,
            filters.get("date_end") or None,
            filters.get("backup_type") or None,
            filters.get("status") or None,
        )
        reports_view: ReportsView = self.views["Relatórios"]  # type: ignore[assignment]
        reports_view.refresh(report)

    def export_report(self, filters: dict) -> None:
        output = filedialog.asksaveasfilename(
            title="Exportar relatório CSV",
            defaultextension=".csv",
            filetypes=[("Arquivo CSV", "*.csv")],
            initialdir=str(Path(LOGS_DIR).parent),
            initialfile="relatorio_backup.csv",
        )
        if not output:
            return
        self.backup_service.export_report_csv(
            Path(output),
            filters.get("date_start") or None,
            filters.get("date_end") or None,
            filters.get("backup_type") or None,
            filters.get("status") or None,
        )
        self.notify_info("Relatório exportado com sucesso.")

    def notify_info(self, message: str) -> None:
        messagebox.showinfo(APP_NAME, message)

    def notify_warning(self, message: str) -> None:
        messagebox.showwarning(APP_NAME, message)

    def notify_error(self, message: str) -> None:
        messagebox.showerror(APP_NAME, message)


if __name__ == "__main__":
    app = JFBackupManagerApp()
    app.mainloop()
