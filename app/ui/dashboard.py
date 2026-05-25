from __future__ import annotations

import customtkinter as ctk
from tkinter import ttk

from app.utils.constants import (
    BACKUP_DAILY,
    BACKUP_WEEKLY,
    STATUS_COLORS,
    STATUS_LABELS,
    STATUS_NOT_CONFIGURED,
)
from app.utils.helpers import format_datetime, format_duration, format_gb, format_number


class DashboardView(ctk.CTkFrame):
    def __init__(self, master, controller) -> None:
        super().__init__(master, fg_color="transparent")
        self.controller = controller
        self.status_cards: dict[str, dict[str, ctk.CTkLabel]] = {}
        self.disk_labels: dict[str, ctk.CTkLabel] = {}
        self._build()

    def _build(self) -> None:
        self.grid_columnconfigure((0, 1), weight=1)
        self.grid_rowconfigure(3, weight=1)

        header = ctk.CTkFrame(self, corner_radius=18)
        header.grid(row=0, column=0, columnspan=2, sticky="ew", padx=12, pady=(12, 8))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header,
            text="Dashboard",
            font=ctk.CTkFont(size=24, weight="bold"),
        ).grid(row=0, column=0, sticky="w", padx=18, pady=(16, 4))
        ctk.CTkLabel(
            header,
            text="Visão rápida das rotinas, armazenamento e últimos alertas.",
            text_color=("gray25", "gray80"),
        ).grid(row=1, column=0, sticky="w", padx=18, pady=(0, 16))

        action_bar = ctk.CTkFrame(header, fg_color="transparent")
        action_bar.grid(row=0, column=1, rowspan=2, sticky="e", padx=18)
        buttons = [
            ("Executar Diário", lambda: self.controller.execute_backup(BACKUP_DAILY)),
            ("Executar Semanal", lambda: self.controller.execute_backup(BACKUP_WEEKLY)),
            ("Parar Execução", self.controller.stop_current_backup),
            ("Abrir Último Log", self.controller.open_last_log),
            ("Enviar Status Telegram", self.controller.send_status_telegram),
        ]
        for index, (text, command) in enumerate(buttons):
            ctk.CTkButton(
                action_bar,
                text=text,
                command=command,
                width=150,
                height=38,
            ).grid(row=0, column=index, padx=4, pady=4)

        self._build_status_card("diario", "Backup Diário", 1, 0)
        self._build_status_card("semanal", "Backup Semanal", 1, 1)
        self._build_storage_card()
        self._build_alerts_card()

    def _build_status_card(self, key: str, title: str, row: int, column: int) -> None:
        card = ctk.CTkFrame(self, corner_radius=18)
        card.grid(row=row, column=column, sticky="nsew", padx=12, pady=8)
        card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(card, text=title, font=ctk.CTkFont(size=20, weight="bold")).grid(
            row=0, column=0, sticky="w", padx=18, pady=(16, 4)
        )
        status = ctk.CTkLabel(
            card,
            text=STATUS_LABELS[STATUS_NOT_CONFIGURED],
            fg_color=STATUS_COLORS[STATUS_NOT_CONFIGURED],
            corner_radius=8,
            width=120,
            height=30,
        )
        status.grid(row=0, column=1, sticky="e", padx=18, pady=(16, 4))

        labels: dict[str, ctk.CTkLabel] = {"status": status}
        fields = [
            ("Última execução", "ultima_execucao"),
            ("Arquivos copiados", "arquivos_copiados"),
            ("Arquivos ignorados", "arquivos_ignorados"),
            ("Falhas", "falhas"),
            ("Duração", "duracao"),
            ("Log", "log"),
        ]
        for idx, (label, name) in enumerate(fields, start=1):
            ctk.CTkLabel(card, text=label, text_color=("gray30", "gray75")).grid(
                row=idx, column=0, sticky="w", padx=18, pady=4
            )
            value_label = ctk.CTkLabel(card, text="-", anchor="e")
            value_label.grid(row=idx, column=1, sticky="e", padx=18, pady=4)
            labels[name] = value_label

        self.status_cards[key] = labels

    def _build_storage_card(self) -> None:
        card = ctk.CTkFrame(self, corner_radius=18)
        card.grid(row=2, column=0, sticky="nsew", padx=12, pady=8)
        card.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(card, text="Armazenamento", font=ctk.CTkFont(size=20, weight="bold")).grid(
            row=0, column=0, columnspan=2, sticky="w", padx=18, pady=(16, 12)
        )
        for row, (label, key) in enumerate(
            [
                ("Origem (HD 1)", "origem"),
                ("Destino Diário (HD 2)", "destino_diario"),
                ("Destino Semanal (HD 3)", "destino_semanal"),
            ],
            start=1,
        ):
            ctk.CTkLabel(card, text=label).grid(row=row, column=0, sticky="w", padx=18, pady=4)
            value = ctk.CTkLabel(card, text="-")
            value.grid(row=row, column=1, sticky="e", padx=18, pady=4)
            self.disk_labels[key] = value

    def _build_alerts_card(self) -> None:
        card = ctk.CTkFrame(self, corner_radius=18)
        card.grid(row=2, column=1, rowspan=2, sticky="nsew", padx=12, pady=8)
        card.grid_columnconfigure(0, weight=1)
        card.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(card, text="Últimos Alertas", font=ctk.CTkFont(size=20, weight="bold")).grid(
            row=0, column=0, sticky="w", padx=18, pady=(16, 12)
        )
        columns = ("data_hora", "tipo", "mensagem")
        self.alerts_table = ttk.Treeview(card, columns=columns, show="headings", height=8)
        for column, width in (("data_hora", 140), ("tipo", 110), ("mensagem", 420)):
            self.alerts_table.heading(column, text=column.replace("_", " ").title())
            self.alerts_table.column(column, width=width, anchor="w")
        self.alerts_table.grid(row=1, column=0, sticky="nsew", padx=18, pady=(0, 18))

    def refresh(self, snapshot: dict, alerts: list[dict]) -> None:
        self._populate_card("diario", snapshot.get("daily"))
        self._populate_card("semanal", snapshot.get("weekly"))
        for key, label in self.disk_labels.items():
            usage = snapshot.get("disks", {}).get(key)
            label.configure(text=f"Livre {format_gb(usage['free_gb'])}" if usage else "Indisponível")
        for item in self.alerts_table.get_children():
            self.alerts_table.delete(item)
        for alert in alerts[:10]:
            self.alerts_table.insert(
                "",
                "end",
                values=(
                    format_datetime(alert.get("data_hora")),
                    alert.get("tipo", "-"),
                    alert.get("mensagem", "-"),
                ),
            )

    def _populate_card(self, key: str, execution: dict | None) -> None:
        labels = self.status_cards[key]
        if not execution:
            labels["status"].configure(
                text=STATUS_LABELS[STATUS_NOT_CONFIGURED],
                fg_color=STATUS_COLORS[STATUS_NOT_CONFIGURED],
            )
            for field in ("ultima_execucao", "arquivos_copiados", "arquivos_ignorados", "falhas", "duracao", "log"):
                labels[field].configure(text="-")
            return
        status = execution.get("status", STATUS_NOT_CONFIGURED)
        labels["status"].configure(
            text=STATUS_LABELS.get(status, status),
            fg_color=STATUS_COLORS.get(status, STATUS_COLORS[STATUS_NOT_CONFIGURED]),
        )
        labels["ultima_execucao"].configure(text=format_datetime(execution.get("data_inicio")))
        labels["arquivos_copiados"].configure(text=format_number(execution.get("arquivos_copiados")))
        labels["arquivos_ignorados"].configure(text=format_number(execution.get("arquivos_ignorados")))
        labels["falhas"].configure(text=format_number(execution.get("falhas")))
        labels["duracao"].configure(text=format_duration(execution.get("duracao")))
        labels["log"].configure(text=execution.get("caminho_log", "-"))
